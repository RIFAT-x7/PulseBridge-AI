import hashlib
import errno
import json
import math
import secrets
import struct
import time
import uuid

from argon2.exceptions import VerificationError
from fastapi import HTTPException

from backend.store import HASHER, atomic, audit, digest, many, one, utc
from dsp.audio import read_pcm

COOKIE = "pulsebridge_session"
CONSENT_VERSION = "research-1"
DUMMY_HASH = HASHER.hash(secrets.token_urlsafe(16))


def fail(code, message):
    raise HTTPException(code, message)


def login(store, ip, body):
    now = int(time.time())
    with store.transaction(True) as c:
        c.exec_driver_sql("DELETE FROM login_limits WHERE started<?",(now-300,))
        c.exec_driver_sql("DELETE FROM sessions WHERE expires<=?",(now,))
        counts = one(c,"SELECT attempts FROM login_limits WHERE ip=?",(ip,))
        if counts and counts["attempts"] >= 12:
            fail(429,"Too many login attempts. Try again in five minutes.")
        c.exec_driver_sql("""INSERT INTO login_limits VALUES(?,?,1)
            ON CONFLICT(ip) DO UPDATE SET attempts=attempts+1""",(ip,now))
        user = one(c,"SELECT * FROM users WHERE username=?",(body.username,))
    try:
        HASHER.verify(user["password_hash"] if user else DUMMY_HASH,body.password)
    except VerificationError:
        fail(401,"Invalid username or password")
    if not user:
        fail(401,"Invalid username or password")
    token = secrets.token_urlsafe(32)
    with store.transaction(True) as c:
        c.exec_driver_sql("INSERT INTO sessions VALUES(?,?,?)",(digest(token),user["id"],now+8*3600))
        c.exec_driver_sql("DELETE FROM login_limits WHERE ip=?",(ip,))
        audit(c,None,user["id"],"signed_in")
    return token


def identity(c, request, role=None):
    token = request.cookies.get(COOKIE,"")
    user = one(c,"""SELECT u.id,u.username,u.role, EXISTS(SELECT 1 FROM consents
        WHERE user_id=u.id AND version=?) AS consented FROM users u JOIN sessions s ON s.user_id=u.id
        WHERE s.token=? AND s.expires>?""",(CONSENT_VERSION,digest(token),int(time.time())))
    if not user:
        fail(401,"Sign in required")
    if role and user["role"] != role:
        fail(403,"Insufficient permissions")
    user["consented"] = bool(user["consented"])
    return user


def device_identity(c, request):
    scheme, _, token = request.headers.get("authorization","").partition(" ")
    device = one(c,"SELECT id,owner,source FROM devices WHERE token=? AND active=1",(digest(token),)) if scheme.lower()=="bearer" else None
    if not device:
        fail(401,"Invalid device credentials")
    return device


def exam_for(c, user, eid):
    owner_column = "patient_id" if user["role"]=="patient" else "reviewer_id"
    row = one(c,f"""SELECT e.*,u.username AS patient,d.source,d.managed,r.id AS recording_id FROM exams e
        JOIN users u ON u.id=e.patient_id JOIN devices d ON d.id=e.device_id
        LEFT JOIN recordings r ON r.exam_id=e.id WHERE e.id=? AND e.{owner_column}=?""",(str(eid),user["id"]))
    if not row:
        fail(404,"Examination unavailable")
    return row


def presentation(c, user, row, detailed=True):
    eid = row["id"]
    result = dict(row)
    result["managed"] = bool(result["managed"])
    result.pop("reviewer_id",None)
    result.pop("patient_id",None)
    fields = []
    if not detailed or user["role"] != "reviewer":
        fields.extend(["$.waveform","$.spectrogram"])
    if user["role"] != "reviewer":
        fields.extend(["$.inference","$.pulse_bpm","$.pulse_method","$.simulated_ppg_bpm"])
    expr = "result" if not fields else "json_remove(result," + ",".join("?" for _ in fields) + ")"
    analysis = one(c,f"SELECT {expr} AS result FROM analyses WHERE exam_id=?",(*fields,eid))
    result["analysis"] = json.loads(analysis["result"]) if analysis else None
    result["reviews"] = many(c,"SELECT text,repeat,created_at FROM reviews WHERE exam_id=? ORDER BY id",(eid,))
    for review in result["reviews"]:
        review["repeat"] = bool(review["repeat"])
    result["audit"] = many(c,"SELECT event,created_at FROM audit WHERE exam_id=? ORDER BY id",(eid,)) if detailed and user["role"]=="reviewer" else []
    if detailed and user["role"]=="reviewer" and row["mode"]=="lung":
        result["cycles"] = [json.loads(r["result"]) for r in
                            many(c,"SELECT result FROM respiratory_cycles WHERE exam_id=? ORDER BY id",(eid,))]
    if detailed and user["role"]=="reviewer" and row["source"] in {"hardware","wokwi"}:
        trace = one(c,"SELECT samples FROM infrared_traces WHERE recording_id=?",(row["recording_id"],))
        if trace:
            samples = [n for n, in struct.iter_unpack("<I",trace["samples"])]
            result["infrared"] = dict(samples=samples,sample_count=len(samples),nominal_hz=100,source=row["source"])
    return result


def accept(store,c,device,eid,rid,data,checksum,ppg=None):
    eid, rid = str(eid), str(rid)
    exam = one(c,"SELECT * FROM exams WHERE id=? AND device_id=? AND patient_id=?",(eid,device["id"],device["owner"]))
    if not exam:
        fail(404,"No matching assignment")
    actual = hashlib.sha256(data).hexdigest()
    if not secrets.compare_digest(actual,checksum):
        fail(422,"Recording checksum mismatch")
    existing = one(c,"SELECT * FROM recordings WHERE id=? OR exam_id=?",(rid,eid))
    if existing:
        if (existing["id"],existing["exam_id"],existing["sha256"]) != (rid,eid,actual):
            fail(409,"Recording conflicts with an existing upload")
    else:
        if exam["status"] not in {"awaiting_upload","capturing","offline"}:
            fail(409,"Examination is closed")
        try:
            read_pcm(data,exam["duration"])
        except ValueError as exc:
            fail(422,str(exc))
        if ppg is not None and (device["source"]!="virtual" or not math.isfinite(ppg) or not 35 <= ppg <= 190):
            fail(422,"Unsupported simulated pulse measurement")
        try:
            atomic(store.media(rid,"original"),data)
        except OSError as exc:
            if exc.errno == errno.ENOSPC:
                fail(507,"Insufficient space to store this recording")
            raise
        c.exec_driver_sql("INSERT INTO recordings(id,exam_id,sha256,created_at,bytes,simulated_ppg_bpm) VALUES(?,?,?,?,?,?)",
                          (rid,eid,actual,utc(),len(data),ppg))
        c.exec_driver_sql("INSERT INTO jobs(exam_id,state) VALUES(?,'pending')",(eid,))
        c.exec_driver_sql("UPDATE exams SET status='analyzing' WHERE id=?",(eid,))
        audit(c,eid,device["id"],"recording_accepted")
    return {"recording_id":rid,"sha256":actual,"status":"accepted"}
