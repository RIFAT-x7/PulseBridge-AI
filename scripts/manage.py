"""Project-local lifecycle and offline snapshot tools."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import zipfile

import httpx
import uvicorn
from backend.lock import exclusive
from backend.logging_config import CONFIG
from backend.store import ROOT, Store, atomic


def health(port):
    try:
        r = httpx.get(f"http://127.0.0.1:{port}/api/v1/health",timeout=1,trust_env=False)
        return r.json() if r.is_success else {}
    except (ValueError,httpx.HTTPError):
        return {}


def meta(root):
    path = root / "service.json"
    return json.loads(path.read_text()) if path.exists() else {}


def run(root,port,instance):
    os.environ.update(PULSE_DATA=str(root),PULSE_ORIGIN=f"http://127.0.0.1:{port}",PULSE_INSTANCE=instance,PULSE_DEMO="1")
    server = uvicorn.Server(uvicorn.Config("backend.main:application",factory=True,host="127.0.0.1",port=port,
                                           log_config=CONFIG,log_level="info",access_log=False,proxy_headers=False,
                                           timeout_graceful_shutdown=15))
    flag = root / f"stop-{uuid.UUID(instance)}"
    def watch():
        while not server.should_exit:
            if flag.exists():
                server.should_exit = True
                break
            time.sleep(0.25)
    threading.Thread(target=watch,daemon=True).start()
    try:
        server.run()
    finally:
        flag.unlink(missing_ok=True)


def start(root,port):
    entry = meta(root)
    if entry and health(entry["port"]).get("instance")==entry["instance"]:
        print(f"Already running at http://127.0.0.1:{entry['port']}")
        return
    with socket.socket() as check:
        # Match the POSIX server's reuse policy for connections in TIME_WAIT.
        if os.name == "posix":
            check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        check.bind(("127.0.0.1",port))
    instance = str(uuid.uuid4())
    root.mkdir(parents=True,exist_ok=True)
    with (root/"service.log").open("ab") as log:
        proc = subprocess.Popen([sys.executable,"-m","scripts.manage","serve","--data",str(root),"--port",str(port),
                                 "--instance",instance],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),start_new_session=os.name!="nt")
    for _ in range(120):
        if health(port).get("instance")==instance:
            atomic(root/"service.json",json.dumps({"port":port,"instance":instance}).encode())
            print(f"Running at http://127.0.0.1:{port} | credentials in {root/'demo-accounts.json'}")
            return
        if proc.poll() is not None:
            break
        time.sleep(0.25)
    atomic(root/f"stop-{instance}",b"stop")
    raise SystemExit(f"Startup failed. Inspect {root/'service.log'}")


def stop(root):
    entry = meta(root)
    if not entry or health(entry["port"]).get("instance") != entry["instance"]:
        print("No verified running instance for this directory")
        return
    flag = root / f"stop-{uuid.UUID(entry['instance'])}"
    atomic(flag,b"stop")
    for _ in range(120):
        if health(entry["port"]).get("instance") != entry["instance"]:
            # Wait until the worker has also relinquished the operating-system lock.
            try:
                with exclusive(root/"service.lock"):
                    pass
            except OSError:
                time.sleep(.25)
                continue
            (root/"service.json").unlink(missing_ok=True)
            print("Stopped")
            return
        time.sleep(.25)
    raise SystemExit("Shutdown is still pending; inspect service.log")


def backup(root, dest):
    if not (root/"research.sqlite3").is_file():
        raise ValueError("Missing research database")
    if dest.resolve().is_relative_to(root):
        raise ValueError("Choose an archive location outside the active data directory")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with exclusive(root/"service.lock"), zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as archive:
        hashes = {}
        excluded = {"service.json","service.lock","service.log"}
        for path in sorted(root.rglob("*")):
            if path.is_symlink() or getattr(path,"is_junction",lambda:False)():
                raise ValueError("Backup refuses linked storage")
            if not path.is_file() or path.name in excluded or path.name.startswith("stop-") or path.suffix==".tmp":
                continue
            name = path.relative_to(root).as_posix()
            data = path.read_bytes()
            hashes[name] = hashlib.sha256(data).hexdigest()
            archive.writestr(name,data)
        archive.writestr("_manifest.json",json.dumps(hashes))
    print(dest)


def restore(root, src):
    if root.exists():
        raise ValueError("Restore destination must be a new directory")
    root.parent.mkdir(parents=True,exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".pb-restore-", dir=root.parent))
    try:
        with zipfile.ZipFile(src) as archive:
            manifest = json.loads(archive.read("_manifest.json"))
            names = archive.namelist()
            if len(names)!=len(set(names)) or set(names)!=set(manifest)|{"_manifest.json"} or "research.sqlite3" not in manifest:
                raise ValueError("Invalid snapshot manifest")
            for name, checksum in manifest.items():
                path = (stage/name).resolve()
                if not path.is_relative_to(stage) or ":" in name or "\\" in name or ".." in Path(name).parts:
                    raise ValueError("Invalid snapshot member")
                data = archive.read(name)
                if hashlib.sha256(data).hexdigest()!=checksum:
                    raise ValueError("Snapshot integrity check failed")
                atomic(path,data)
        stage.rename(root)
    finally:
        if stage.exists() and stage.resolve().parent==root.parent:
            shutil.rmtree(stage)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=["start","serve","stop","seed","backup","restore"])
    ap.add_argument("--data",type=Path,default=ROOT/".runtime/demo")
    ap.add_argument("--port",type=int,default=8765)
    ap.add_argument("--instance",default=str(uuid.uuid4()))
    ap.add_argument("--archive",type=Path)
    args = ap.parse_args()
    root = args.data.resolve()
    if args.action=="start":
        start(root,args.port)
    elif args.action=="serve":
        run(root,args.port,args.instance)
    elif args.action=="stop":
        stop(root)
    elif args.action=="seed":
        Store(root).seed()
    elif args.action=="backup":
        path = args.archive or ROOT/".runtime/backups"/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+".zip")
        backup(root,path)
    elif args.action=="restore" and args.archive:
        restore(root,args.archive)
    else:
        ap.error("restore requires --archive")


if __name__=="__main__":
    main()
