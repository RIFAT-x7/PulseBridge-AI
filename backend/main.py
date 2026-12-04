"""Run one local API process per storage directory via scripts/manage.py."""
from contextlib import asynccontextmanager
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import secrets
import struct
import time
import uuid
from typing import Literal

from fastapi import FastAPI, Request, Response, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool

from backend import contracts as dto
from backend.jobs import Worker
from backend.lock import exclusive
from backend.service import (CONSENT_VERSION, COOKIE, accept, device_identity, exam_for,
                             fail, identity, login, presentation)
from backend.store import ROOT, Store, audit, digest, many, one, uid, utc
from dsp.audio import MAX_WAV, RATE, analyze, read_pcm
from ml.inference import predict_cycle

WAV_BODY = {"required":True,"content":{"audio/wav":{"schema":{"type":"string","format":"binary"}}}}
CHECKSUM_HEADER = {"name":"X-Content-SHA256","in":"header","required":True,
                   "schema":{"type":"string","pattern":"^[A-Fa-f0-9]{64}$"}}
IR_BODY = {"required":True,"content":{"application/octet-stream":{"schema":{"type":"string","format":"binary"}}}}


def create_app(root=None, base=None, *, demo=False, background=True):
    store = Store(root or os.environ.get("PULSE_DATA",ROOT/".runtime"))
    base = base or os.environ.get("PULSE_ORIGIN","http://127.0.0.1:8765")
    models = Path(os.environ.get("PULSE_MODELS",ROOT/".data/models"))
    worker = Worker(store,base,models)
    secure = os.environ.get("PULSE_PROFILE","development") == "release"
    if secure and (demo or not base.startswith("https://")):
        raise ValueError("Release profile requires HTTPS and explicitly provisioned accounts")

    @asynccontextmanager
    async def lifespan(app):
        with exclusive(store.root / "service.lock"):
            store.migrate()
            if demo:
                store.seed()
            if background:
                worker.recover()
                worker.thread.start()
            try:
                yield
            finally:
                if background:
                    worker.stop.set()
                    worker.wake.set()
                    await run_in_threadpool(worker.thread.join)
                store.engine.dispose()

    app = FastAPI(title="PulseBridge AI Research API",version="0.1.0",lifespan=lifespan,
                  docs_url=None,redoc_url=None,openapi_url=None if secure else "/openapi.json")
    from urllib.parse import urlsplit
    host = urlsplit(base).hostname
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=list({host,"localhost","127.0.0.1","[::1]"}))
    app.state.store, app.state.worker = store, worker

    @app.middleware("http")
    async def browser_security(request,call_next):
        if request.method not in {"GET","HEAD","OPTIONS"}:
            origin = request.headers.get("origin")
            # Same-origin Vite development proxy uses 5173.
            allowed = {base}
            if not secure:
                allowed.update({"http://127.0.0.1:5173","http://localhost:5173"})
                if host in {"127.0.0.1","localhost"}:
                    port = urlsplit(base).port or 80
                    allowed.update({f"http://localhost:{port}",f"http://127.0.0.1:{port}"})
            if origin and origin not in allowed:
                return JSONResponse({"detail":"Origin rejected"},403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail":"Cross-site request rejected"},403)
            limit = MAX_WAV if request.method == "PUT" else 16384
            length = request.headers.get("content-length")
            if length and (not length.isdecimal() or len(length)>10 or int(length)>limit):
                return JSONResponse({"detail":"Request too large"},413)
            if request.method == "POST" and not length and request.headers.get("transfer-encoding"):
                return JSONResponse({"detail":"Length required"},411)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["X-Frame-Options"]="DENY"
        response.headers["Cache-Control"]="no-store" if request.url.path.startswith("/api") else "no-cache"
        if request.url.path not in {"/docs","/openapi.json"}:
            response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return response

    p = "/api/v1"

    if not secure:
        @app.get("/docs",include_in_schema=False,response_class=HTMLResponse)
        def offline_reference():
            rows = []
            for path, operations in app.openapi()["paths"].items():
                for method, details in operations.items():
                    rows.append(f"<tr><td>{escape(method.upper())}</td><td><code>{escape(path)}</code></td>"
                                f"<td>{escape(details.get('summary',''))}</td></tr>")
            return ("<!doctype html><html lang='en'><meta charset='utf-8'><title>PulseBridge API</title>"
                    "<main><h1>PulseBridge local API</h1><p><a href='/openapi.json'>OpenAPI schema</a></p>"
                    "<table><thead><tr><th>Method</th><th>Route</th><th>Operation</th></tr></thead><tbody>"
                    + "".join(rows) + "</tbody></table></main></html>")

    @app.get(p+"/health")
    def health():
        with store.transaction() as c:
            schema = c.exec_driver_sql("SELECT MAX(version) FROM migrations").scalar()
        return {"status":"ok","version":"0.1.0","schema":schema,"instance":os.environ.get("PULSE_INSTANCE","development")}

    @app.post(p+"/auth/login")
    def signin(body:dto.Login,request:Request,response:Response):
        token = login(store,request.client.host if request.client else "local",body)
        response.set_cookie(COOKIE,token,httponly=True,secure=secure,samesite="strict",max_age=28800,path="/")
        return {"status":"signed_in"}

    @app.post(p+"/auth/logout")
    def logout(request:Request,response:Response):
        with store.transaction(True) as c:
            c.exec_driver_sql("DELETE FROM sessions WHERE token=?",(digest(request.cookies.get(COOKIE,"")),))
        response.delete_cookie(COOKIE,path="/")
        return {"status":"signed_out"}

    @app.get(p+"/me")
    def me(request:Request):
        with store.transaction() as c:
            return identity(c,request)

    @app.post(p+"/consent")
    def consent(body:dto.Consent,request:Request):
        with store.transaction(True) as c:
            user = identity(c,request,"patient")
            c.exec_driver_sql("INSERT OR IGNORE INTO consents VALUES(?,?,?)",(user["id"],CONSENT_VERSION,utc()))
            return identity(c,request)

    @app.get(p+"/devices")
    def devices(request:Request):
        with store.transaction() as c:
            user = identity(c,request,"patient")
            rows = many(c,"SELECT id,name,source,active,managed,last_seen FROM devices WHERE owner=? ORDER BY name",(user["id"],))
            for row in rows:
                row["active"] = bool(row["active"])
                row["managed"] = bool(row["managed"])
                if not row["active"]:
                    row["connection"] = "revoked"
                elif row["managed"] or row["source"] == "manual":
                    row["connection"] = "local"
                elif row["last_seen"] and time.time() - row["last_seen"] < 30:
                    row["connection"] = "recent"
                else:
                    row["connection"] = "offline"
            return rows

    @app.post(p+"/devices",status_code=201)
    def register(body:dto.Device,request:Request):
        with store.transaction(True) as c:
            user = identity(c,request,"patient")
            if not user["consented"]:
                fail(403,"Provide research consent first")
            key, device = secrets.token_urlsafe(32), uid()
            c.exec_driver_sql("INSERT INTO devices(id,owner,name,source,token) VALUES(?,?,?,?,?)",(device,user["id"],body.name,body.source,digest(key)))
            audit(c,None,user["id"],"device_registered")
            return {"id":device,"token":key,"source":body.source}

    @app.delete(p+"/devices/{device_id}")
    def revoke(device_id:uuid.UUID,request:Request):
        with store.transaction(True) as c:
            user = identity(c,request,"patient")
            if not c.exec_driver_sql("UPDATE devices SET active=0 WHERE id=? AND owner=?",(str(device_id),user["id"])).rowcount:
                fail(404,"Device unavailable")
            c.exec_driver_sql("UPDATE captures SET state='cancelled' WHERE exam_id IN (SELECT id FROM exams WHERE device_id=?)",(str(device_id),))
            c.exec_driver_sql("UPDATE exams SET status='cancelled' WHERE device_id=? AND status IN ('capturing','awaiting_upload','offline','capture_failed')",(str(device_id),))
            audit(c,None,user["id"],"device_revoked")
            return {"status":"revoked"}

    @app.get(p+"/device/assignment")
    def assignment(request:Request):
        with store.transaction(True) as c:
            device = device_identity(c,request)
            c.exec_driver_sql("UPDATE devices SET last_seen=? WHERE id=?",(int(time.time()),device["id"]))
            return {"exam":one(c,"""SELECT id,mode,duration,site FROM exams WHERE device_id=?
                AND status IN ('awaiting_upload','capturing','offline')""",(device["id"],))}

    @app.post(p+"/exams",status_code=201)
    def new_exam(body:dto.Examination,request:Request):
        with store.transaction(True) as c:
            user = identity(c,request,"patient")
            if not user["consented"]:
                fail(403,"Provide research consent first")
            device = one(c,"SELECT id FROM devices WHERE id=? AND owner=? AND active=1",(str(body.device_id),user["id"]))
            if not device:
                fail(404,"Device unavailable")
            reviewer = one(c,"SELECT id FROM users WHERE role='reviewer' ORDER BY username LIMIT 1")
            if not reviewer:
                fail(409,"No reviewer is available")
            eid = uid()
            try:
                c.exec_driver_sql("INSERT INTO exams VALUES(?,?,?,?,?,?,?,'awaiting_upload',?)",
                                  (eid,user["id"],reviewer["id"],device["id"],body.mode,body.site,body.duration,utc()))
            except IntegrityError:
                fail(409,"This device already has an open examination")
            audit(c,eid,user["id"],"exam_created")
            return presentation(c,user,exam_for(c,user,eid))

    @app.get(p+"/exams")
    def history(request:Request):
        with store.transaction() as c:
            user = identity(c,request)
            col = "reviewer_id" if user["role"]=="reviewer" else "patient_id"
            ids = many(c,f"SELECT id FROM exams WHERE {col}=? ORDER BY created_at DESC",(user["id"],))
            return [presentation(c,user,exam_for(c,user,e["id"]),False) for e in ids]

    @app.get(p+"/exams/{eid}")
    def detail(eid:uuid.UUID,request:Request):
        with store.transaction() as c:
            user = identity(c,request)
            return presentation(c,user,exam_for(c,user,eid))

    @app.post(p+"/exams/{eid}/simulate",status_code=202)
    def simulate(eid:uuid.UUID,body:dto.Simulation,request:Request):
        with store.transaction(True) as c:
            user = identity(c,request,"patient")
            exam = exam_for(c,user,eid)
            keys = store.root / "device-keys.json"
            managed = keys.is_file() and exam["device_id"] in json.loads(keys.read_text())
            if not demo or exam["source"]!="virtual" or not managed or exam["status"] not in {"awaiting_upload","capture_failed"}:
                fail(409,"Capture is unavailable for this device or exam")
            c.exec_driver_sql("""INSERT INTO captures(exam_id,offline,state) VALUES(?,?,'pending')
                ON CONFLICT(exam_id) DO UPDATE SET offline=excluded.offline,state='pending',attempts=0,next_try=0""",(str(eid),int(body.offline)))
            c.exec_driver_sql("UPDATE exams SET status='capturing' WHERE id=?",(str(eid),))
            audit(c,str(eid),user["id"],"capture_started")
        worker.wake.set()
        return {"status":"capturing"}

    @app.post(p+"/exams/{eid}/sync",status_code=202)
    def sync(eid:uuid.UUID,request:Request):
        with store.transaction(True) as c:
            user = identity(c,request,"patient")
            exam = exam_for(c,user,eid)
            if exam["status"]!="offline" or not c.exec_driver_sql("""UPDATE captures SET offline=0,state='pending',
                next_try=0,attempts=0 WHERE exam_id=? AND state IN ('offline','pending')""",(str(eid),)).rowcount:
                fail(409,"No saved capture is available to retry")
            c.exec_driver_sql("UPDATE exams SET status='capturing' WHERE id=?",(str(eid),))
            audit(c,str(eid),user["id"],"sync_requested")
        worker.wake.set()
        return {"status":"capturing"}

    async def wav_body(request):
        if request.headers.get("content-type","").split(";")[0].strip().lower() not in {"audio/wav","audio/wave","audio/x-wav"}:
            fail(415,"Expected audio/wav")
        data = bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>MAX_WAV:
                fail(413,"Recording exceeds size limit")
            data.extend(chunk)
        return bytes(data)

    @app.put(p+"/exams/{eid}/recordings/{rid}",openapi_extra={"requestBody":WAV_BODY,"parameters":[CHECKSUM_HEADER]})
    async def put(eid:uuid.UUID,rid:uuid.UUID,request:Request):
        with store.transaction() as c:
            device_identity(c,request)
        checksum = request.headers.get("x-content-sha256","")
        if not re.fullmatch("[a-fA-F0-9]{64}",checksum):
            fail(422,"Expected SHA-256 header")
        pulse = request.headers.get("x-simulated-ppg-bpm")
        try:
            pulse = float(pulse) if pulse else None
        except ValueError:
            fail(422,"Invalid pulse")
        data = await wav_body(request)
        def commit():
            with store.transaction(True) as c:
                return accept(store,c,device_identity(c,request),eid,rid,data,checksum.lower(),pulse)
        ack = await run_in_threadpool(commit)
        worker.wake.set()
        return ack

    def infrared_recording(c, request, eid, rid):
        device = device_identity(c,request)
        row = one(c,"""SELECT e.duration FROM recordings r JOIN exams e ON r.exam_id=e.id
                       WHERE r.id=? AND e.id=? AND e.device_id=? AND e.patient_id=?""",
                  (str(rid),str(eid),device["id"],device["owner"]))
        if not row or device["source"] not in {"hardware","wokwi"}:
            fail(404,"No matching optical recording")
        return device, row["duration"]

    @app.put(p+"/exams/{eid}/recordings/{rid}/infrared",
             openapi_extra={"requestBody":IR_BODY,"parameters":[CHECKSUM_HEADER]})
    async def infrared(eid:uuid.UUID,rid:uuid.UUID,request:Request):
        with store.transaction() as c:
            _, duration = infrared_recording(c,request,eid,rid)
        if request.headers.get("content-type","").split(";")[0].strip().lower() != "application/octet-stream":
            fail(415,"Expected application/octet-stream")
        data = bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk) > 4*100*(duration+1):
                fail(413,"Infrared trace exceeds duration limit")
            data.extend(chunk)
        if not data or len(data)%4 or any(n > 0x3ffff for n, in struct.iter_unpack("<I",data)):
            fail(422,"Expected a sequence of 18-bit infrared counts")
        actual = hashlib.sha256(data).hexdigest()
        if request.headers.get("x-content-sha256","").lower() != actual:
            fail(422,"Infrared checksum mismatch")
        with store.transaction(True) as c:
            device, _ = infrared_recording(c,request,eid,rid)
            previous = one(c,"SELECT sha256 FROM infrared_traces WHERE recording_id=?",(str(rid),))
            if previous and previous["sha256"] != actual:
                fail(409,"Infrared trace conflicts with an existing upload")
            if not previous:
                c.exec_driver_sql("INSERT INTO infrared_traces VALUES(?,?,?,?)",(str(rid),actual,bytes(data),utc()))
                audit(c,str(eid),device["id"],"infrared_accepted")
        return {"recording_id":str(rid),"sha256":actual,"status":"accepted"}

    @app.put(p+"/exams/{eid}/import",openapi_extra={"requestBody":WAV_BODY})
    async def manual_import(eid:uuid.UUID,request:Request):
        with store.transaction() as c:
            user = identity(c,request,"patient")
            exam = exam_for(c,user,eid)
            if exam["source"]!="manual":
                fail(409,"Select a manual import examination")
        data = await wav_body(request)
        def commit():
            with store.transaction(True) as c:
                actor = identity(c,request,"patient")
                device = one(c,"SELECT * FROM devices WHERE id=? AND owner=? AND active=1",(exam["device_id"],actor["id"]))
                if not device:
                    fail(404,"Device unavailable")
                return accept(store,c,device,eid,uuid.uuid5(eid,"manual"),data,hashlib.sha256(data).hexdigest())
        ack = await run_in_threadpool(commit)
        worker.wake.set()
        return ack

    @app.get(p+"/exams/{eid}/audio")
    def audio(eid:uuid.UUID,request:Request,kind:Literal["original","processed"]=Query("original")):
        with store.transaction() as c:
            user = identity(c,request,"reviewer")
            exam = exam_for(c,user,eid)
            if not exam["recording_id"]:
                fail(404,"Recording pending")
            path = store.media(exam["recording_id"],kind)
            if not path.is_file():
                fail(404,"Audio unavailable")
            return FileResponse(path,media_type="audio/wav")

    @app.post(p+"/exams/{eid}/cycles")
    def annotate_cycle(eid:uuid.UUID,body:dto.Cycle,request:Request):
        exam_id = str(eid)
        start_frame, end_frame = round(body.start_s * RATE), round(body.end_s * RATE)
        with store.transaction() as c:
            actor = identity(c,request,"reviewer")
            exam = exam_for(c,actor,eid)
            if exam["mode"] != "lung" or exam["status"] not in {"ready","reviewed","repeat_requested"}:
                fail(409,"Choose an analyzed respiratory recording")
            if body.end_s > exam["duration"]:
                fail(422,"Cycle ends outside the recording")
            session = one(c,"SELECT json_extract(result,'$.quality.usable') AS usable FROM analyses WHERE exam_id=?",(exam_id,))
        samples = read_pcm(store.media(exam["recording_id"],"original").read_bytes(),exam["duration"])
        cycle_pcm = samples[start_frame:end_frame]
        preview, _ = analyze(cycle_pcm,"lung")
        quality = preview["quality"]
        if not session or not session["usable"] or not quality["usable"]:
            inference = {"status":"abstained","scope":"annotated_cycle","reason":"poor_quality"}
        else:
            inference = predict_cycle(cycle_pcm,RATE,models)
        key = inference.get("model_id") or inference.get("reason") or inference["status"]
        stamp = utc()
        result = dict(start_s=start_frame/RATE,end_s=end_frame/RATE,quality=quality,inference=inference,created_at=stamp)
        with store.transaction(True) as c:
            actor = identity(c,request,"reviewer")
            exam_for(c,actor,eid)
            args = (exam_id,start_frame,end_frame,key)
            existing = one(c,"SELECT result FROM respiratory_cycles WHERE exam_id=? AND start_frame=? AND end_frame=? AND model_key=?",args)
            if existing:
                return json.loads(existing["result"])
            c.exec_driver_sql("""INSERT INTO respiratory_cycles(exam_id,reviewer_id,start_frame,end_frame,model_key,result,created_at)
                VALUES(?,?,?,?,?,?,?)""",(exam_id,actor["id"],start_frame,end_frame,key,json.dumps(result,allow_nan=False),stamp))
            audit(c,exam_id,actor["id"],"respiratory_cycle_analyzed")
        return result

    @app.post(p+"/exams/{eid}/reviews",status_code=201)
    def review(eid:uuid.UUID,body:dto.Review,request:Request):
        with store.transaction(True) as c:
            actor = identity(c,request,"reviewer")
            exam = exam_for(c,actor,eid)
            if exam["status"] not in {"ready","reviewed","repeat_requested"}:
                fail(409,"Wait for analysis before reviewing")
            c.exec_driver_sql("INSERT INTO reviews(exam_id,author,text,repeat,created_at) VALUES(?,?,?,?,?)",
                              (str(eid),actor["id"],body.text,int(body.repeat),utc()))
            status = "repeat_requested" if body.repeat else "reviewed"
            c.exec_driver_sql("UPDATE exams SET status=? WHERE id=?",(status,str(eid)))
            audit(c,str(eid),actor["id"],status)
            return presentation(c,actor,exam_for(c,actor,eid))

    @app.get(p+"/exams/{eid}/summary")
    def summary(eid:uuid.UUID,request:Request):
        with store.transaction() as c:
            actor = identity(c,request,"reviewer")
            result = presentation(c,actor,exam_for(c,actor,eid))
            if "infrared" in result:
                result["infrared"].pop("samples")
            if result["analysis"]:
                for key in ("waveform","spectrogram"):
                    result["analysis"].pop(key,None)
            result["research_use_only"]=True
            return JSONResponse(result,headers={"Content-Disposition":f'attachment; filename="research-{eid}.json"'})

    dist = ROOT/"frontend/dist"
    if (dist/"index.html").is_file():
        app.mount("/",StaticFiles(directory=dist,html=True),name="application")
    schema = app.openapi()
    schema["components"]["securitySchemes"] = {
        "browserSession":{"type":"apiKey","in":"cookie","name":COOKIE},
        "deviceToken":{"type":"http","scheme":"bearer"},
    }
    schema["security"] = [{"browserSession":[]}]
    for path, method in [(p+"/auth/login","post"),(p+"/health","get")]:
        schema["paths"][path][method]["security"] = []
    for path, method in [(p+"/device/assignment","get"),(p+"/exams/{eid}/recordings/{rid}","put"),
                         (p+"/exams/{eid}/recordings/{rid}/infrared","put")]:
        schema["paths"][path][method]["security"] = [{"deviceToken":[]}]
    return app


def application():
    return create_app(demo=os.environ.get("PULSE_DEMO")=="1")
