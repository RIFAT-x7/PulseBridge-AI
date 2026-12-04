from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import tempfile
import uuid

from argon2 import PasswordHasher
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
HASHER = PasswordHasher()


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def uid():
    return str(uuid.uuid4())


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def atomic(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".pb-", suffix=".tmp")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def one(conn, sql, args=()):
    row = conn.exec_driver_sql(sql, args).mappings().first()
    return dict(row) if row else None


def many(conn, sql, args=()):
    return [dict(row) for row in conn.exec_driver_sql(sql, args).mappings()]


def audit(conn, exam, actor, action):
    conn.exec_driver_sql("INSERT INTO audit(exam_id,actor,event,created_at) VALUES(?,?,?,?)", (exam, actor, action, utc()))


class Store:
    def __init__(self, path):
        self.root = Path(path).resolve()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.engine = create_engine(URL.create("sqlite", database=str(self.root / "research.sqlite3")),
                                    connect_args={"check_same_thread": False, "timeout": 20})

        @event.listens_for(self.engine, "connect")
        def configure(db, _):
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA busy_timeout=20000")

    @contextmanager
    def transaction(self, write=False):
        with self.engine.connect() as conn:
            conn.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield conn
                conn.commit()
            except BaseException:
                conn.rollback()
                raise

    def migrate(self):
        with self.engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        with self.transaction(True) as c:
            c.exec_driver_sql("CREATE TABLE IF NOT EXISTS migrations(version INTEGER PRIMARY KEY)")
            current = c.exec_driver_sql("SELECT COALESCE(MAX(version),0) FROM migrations").scalar()
            migrations = sorted((ROOT / "backend/schema").glob("*.sql"))
            if current > int(migrations[-1].name[:3]):
                raise RuntimeError("Database schema is newer than this application")
            for path in migrations:
                version = int(path.name[:3])
                if version <= current:
                    continue
                for statement in path.read_text().split(";"):
                    if statement.strip():
                        c.exec_driver_sql(statement.strip())
                c.exec_driver_sql("INSERT INTO migrations VALUES(?)", (version,))

    def seed(self):
        self.migrate()
        with self.transaction(True) as c:
            if one(c, "SELECT id FROM users LIMIT 1"):
                keys = self.root / "device-keys.json"
                if keys.is_file():
                    for device, key in json.loads(keys.read_text()).items():
                        c.exec_driver_sql("UPDATE devices SET managed=1 WHERE id=? AND token=? AND source='virtual'",(device,digest(key)))
                return
            accounts = {}
            for name, role in (("patient","patient"),("reviewer","reviewer")):
                password = secrets.token_urlsafe(16)
                accounts[name] = {"username": name, "password": password}
                c.exec_driver_sql("INSERT INTO users VALUES(?,?,?,?)", (uid(), name, HASHER.hash(password), role))
            patient = one(c, "SELECT id FROM users WHERE role='patient'")["id"]
            devices = {}
            for name, source in (("Virtual stethoscope A","virtual"),("Virtual stethoscope B","virtual"),("Research WAV import","manual")):
                device, key = uid(), secrets.token_urlsafe(32)
                c.exec_driver_sql("INSERT INTO devices(id,owner,name,source,token,active,managed) VALUES(?,?,?,?,?,1,?)", (device, patient, name, source, digest(key),int(source=="virtual")))
                devices[device] = key
            atomic(self.root / "device-keys.json", json.dumps(devices).encode())
            atomic(self.root / "demo-accounts.json", json.dumps(accounts, indent=2).encode())

    def media(self, recording_id, kind):
        if kind not in {"original", "processed"}:
            raise ValueError("Unsupported recording type")
        return self.root / "audio" / f"{uuid.UUID(recording_id)}.{kind}.wav"
