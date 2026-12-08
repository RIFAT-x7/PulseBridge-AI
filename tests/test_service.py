"""API, object permissions and transaction regressions in disposable SQLite stores."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import time
import uuid

from fastapi.testclient import TestClient
import pytest

from backend.main import create_app
from backend.service import COOKIE
from backend.store import HASHER, uid
from simulator.device import synthesize

P = "/api/v1"
BASE = "http://127.0.0.1:8765"


@pytest.fixture
def app(tmp_path):
    service = create_app(tmp_path/"private",BASE,demo=True,background=False)
    with TestClient(service,base_url=BASE):
        yield service


def account(app, name):
    accounts = json.loads((app.state.store.root/"demo-accounts.json").read_text())
    c = TestClient(app,base_url=BASE)
    r = c.post(P+"/auth/login",json=accounts[name])
    assert r.status_code==200, r.text
    return c


def patient_exam(app,source="virtual"):
    c = account(app,"patient")
    assert c.post(P+"/consent",json={"accepted":True}).is_success
    device = next(d for d in c.get(P+"/devices").json() if d["source"]==source)
    spec = dict(device_id=device["id"],mode="heart",site="MV",duration=20)
    e = c.post(P+"/exams",json=spec)
    assert e.status_code==201,e.text
    return c, device, e.json()["id"], spec


def uploader(app, device, eid, data, rid=None):
    keys = json.loads((app.state.store.root/"device-keys.json").read_text())
    return (P+f"/exams/{eid}/recordings/{rid or uid()}",{"Content-Type":"audio/wav",
            "Authorization":"Bearer "+keys[device["id"]],"X-Content-SHA256":hashlib.sha256(data).hexdigest()})


def test_roles_consent_and_session_expiry(app):
    c = TestClient(app,base_url=BASE)
    assert c.get(P+"/exams").status_code==401
    c = account(app,"patient")
    d = c.get(P+"/devices").json()[0]["id"]
    assert c.post(P+"/exams",json=dict(device_id=d,mode="heart",site="MV",duration=20)).status_code==403
    assert c.post(P+"/consent",json={"accepted":False}).status_code==422
    assert c.post(P+"/consent",json={"accepted":True},headers={"Origin":"https://foreign.invalid"}).status_code==403
    assert "HttpOnly" in c.post(P+"/auth/login",json=json.loads((app.state.store.root/"demo-accounts.json").read_text())["patient"]).headers["set-cookie"]
    with app.state.store.transaction(True) as db:
        db.exec_driver_sql("UPDATE sessions SET expires=0")
    assert c.get(P+"/me").status_code==401
    r = account(app,"reviewer")
    assert r.get(P+"/devices").status_code==403
    r.post(P+"/auth/logout")
    assert r.get(P+"/me").status_code==401


def test_rate_limit(app):
    c = TestClient(app,base_url=BASE)
    for _ in range(12):
        assert c.post(P+"/auth/login",json={"username":"test","password":"incorrect"}).status_code==401
    assert c.post(P+"/auth/login",json={"username":"test","password":"incorrect"}).status_code==429


def test_release_requires_https_and_explicit_provisioning(tmp_path, monkeypatch):
    monkeypatch.setenv("PULSE_PROFILE", "release")
    root = tmp_path / "release"
    with pytest.raises(ValueError, match="requires HTTPS"):
        create_app(root, BASE, demo=False, background=False)
    with pytest.raises(ValueError, match="explicitly provisioned"):
        create_app(root, "https://localhost", demo=True, background=False)
    assert not (root / "demo-accounts.json").exists()


def test_release_session_cookie_and_private_response_headers(tmp_path, monkeypatch):
    from http.cookies import SimpleCookie

    monkeypatch.setenv("PULSE_PROFILE", "release")
    origin = "https://localhost"
    service = create_app(tmp_path / "release", origin, background=False)
    with TestClient(service, base_url=origin) as client:
        store = service.state.store
        assert not (store.root / "demo-accounts.json").exists()
        with store.transaction(True) as db:
            db.exec_driver_sql("INSERT INTO users VALUES(?,?,?,?)",
                               (uid(), "synthetic", HASHER.hash("fixture-password"), "reviewer"))
        response = client.post(P + "/auth/login", json={"username": "synthetic", "password": "fixture-password"})
        assert response.status_code == 200
        cookie = SimpleCookie(response.headers["set-cookie"])[COOKIE]
        assert cookie["secure"] and cookie["httponly"] and cookie["samesite"].lower() == "strict"
        profile = client.get(P + "/me")
        assert profile.status_code == 200 and profile.json()["role"] == "reviewer"
        assert profile.headers["cache-control"] == "no-store"
        assert profile.headers["x-frame-options"] == "DENY"
        assert profile.headers["referrer-policy"] == "no-referrer"


def test_assignment_and_device_revocation(app):
    c, device, eid, spec = patient_exam(app)
    reg = c.post(P+"/devices",json={"source":"hardware","name":"Bench only"}).json()
    assert c.get(P+"/device/assignment",headers={"Authorization":"Bearer "+reg["token"]}).json()=={"exam":None}
    data = synthesize("heart",20)
    path, headers = uploader(app,device,eid,data)
    wrong = dict(headers,Authorization="Bearer "+reg["token"])
    assert c.put(path,headers=wrong,content=data).status_code==404
    assert c.delete(P+"/devices/"+reg["id"]).status_code==200
    assert c.get(P+"/device/assignment",headers=wrong).status_code==401
    assert c.put(path,headers=dict(headers,Authorization="Bearer bad"),content=data).status_code==401
    assert c.get(P+"/device/assignment",headers=headers).json()["exam"]["id"]==eid
    assert c.post(P+"/exams",json=spec).status_code==409
    assert c.delete(P+"/devices/"+device["id"]).status_code==200
    assert c.get(P+"/exams/"+eid).json()["status"]=="cancelled"


def test_concurrent_creation(app):
    c,device,eid,spec = patient_exam(app)
    spec["device_id"]=next(d["id"] for d in c.get(P+"/devices").json() if d["id"]!=device["id"] and d["source"]=="virtual")
    with ThreadPoolExecutor(2) as pool:
        requests = list(pool.map(lambda _:c.post(P+"/exams",json=spec),range(2)))
    assert sorted(r.status_code for r in requests)==[201,409]


def test_other_patient_and_reviewer(app):
    first,device,eid,_ = patient_exam(app)
    for role in ("patient","reviewer"):
        name = "another"+role
        with app.state.store.transaction(True) as db:
            db.exec_driver_sql("INSERT INTO users VALUES(?,?,?,?)",(uid(),name,HASHER.hash(name),role))
        other = TestClient(app,base_url=BASE)
        assert other.post(P+"/auth/login",json={"username":name,"password":name}).is_success
        assert other.get(P+"/exams").json()==[]
        path = P+"/exams/"+eid
        assert other.get(path).status_code==404
        assert other.get(path+"/audio").status_code in {403,404}
        assert other.get(path+"/summary").status_code in {403,404}
        assert other.post(path+"/reviews",json={"text":"test","repeat":False}).status_code in {403,404}
        assert other.post(path+"/cycles",json={"start_s":0,"end_s":1}).status_code in {403,404}


@pytest.mark.parametrize("fault", [None, "silence"])
def test_reviewer_cycle_retries_bounds_and_quality(app, monkeypatch, fault):
    patient = account(app,"patient")
    patient.post(P+"/consent",json={"accepted":True}).raise_for_status()
    device = next(d for d in patient.get(P+"/devices").json() if d["source"]=="virtual")
    spec = dict(device_id=device["id"],mode="lung",site="posterior-left",duration=20)
    path = P+"/exams/"+patient.post(P+"/exams",json=spec).json()["id"]
    reviewer = account(app,"reviewer")
    interval = {"start_s":0.3,"end_s":1.3}
    assert reviewer.post(path+"/cycles",json=interval).status_code==409
    audio = synthesize("lung",20,fault=fault)
    url, headers = uploader(app,device,path.split("/")[-1],audio)
    patient.put(url,headers=headers,content=audio).raise_for_status()
    assert app.state.worker.analysis_once()
    assert patient.post(path+"/cycles",json=interval).status_code==403
    for bad in ({"start_s":1,"end_s":1.2},{"start_s":18,"end_s":21}):
        assert reviewer.post(path+"/cycles",json=bad).status_code==422
    calls = []
    def fixture_model(pcm,rate,models):
        calls.append(len(pcm))
        return dict(status="unavailable",scope="annotated_cycle",reason="missing_or_incompatible_weights")
    monkeypatch.setattr("backend.main.predict_cycle",fixture_model)
    results = [reviewer.post(path+"/cycles",json=interval).json() for _ in range(2)]
    assert results[0]==results[1]
    assert results[0]["inference"]["reason"]==("poor_quality" if fault else "missing_or_incompatible_weights")
    assert calls==([] if fault else [16000,16000])
    assert reviewer.get(path+"/summary").json()["cycles"]==[results[0]]
    assert "cycles" not in patient.get(path).json()
    assert "cycles" not in reviewer.get(P+"/exams").json()[0]


def test_infrared_trace_binding_retry_and_visibility(app):
    import struct
    patient = account(app,"patient")
    patient.post(P+"/consent",json={"accepted":True}).raise_for_status()
    device = patient.post(P+"/devices",json={"source":"hardware","name":"Synthetic optical fixture"}).json()
    spec = dict(device_id=device["id"],mode="heart",site="MV",duration=20)
    eid = patient.post(P+"/exams",json=spec).json()["id"]
    detail = P+"/exams/"+eid
    path = detail+"/recordings/"+uid()
    data = synthesize("heart",20)
    token = {"Authorization":"Bearer "+device["token"]}
    def upload(raw, **overrides):
        headers = dict(token,**{"Content-Type":"application/octet-stream","X-Content-SHA256":hashlib.sha256(raw).hexdigest()})
        return patient.put(path+"/infrared",content=raw,headers=dict(headers,**overrides))
    raw = struct.pack("<3I",40002,260000,73)
    assert upload(raw).status_code==404
    patient.put(path,content=data,headers=dict(token,**{"Content-Type":"audio/wav",
        "X-Content-SHA256":hashlib.sha256(data).hexdigest()})).raise_for_status()
    other = patient.post(P+"/devices",json={"source":"hardware","name":"Other fixture"}).json()
    assert upload(raw,Authorization="Bearer "+other["token"]).status_code==404
    assert upload(raw,**{"X-Content-SHA256":"0"*64}).status_code==422
    assert upload(raw,**{"Content-Type":"audio/wav"}).status_code==415
    for invalid in (b"",raw[:-1],struct.pack("<I",262144)):
        assert upload(invalid).status_code==422
    assert upload(bytes(8404)).status_code==413
    ack = upload(raw)
    assert ack.is_success and upload(raw).json()==ack.json()
    assert ack.json()["sha256"]==hashlib.sha256(raw).hexdigest()
    assert upload(raw[:4]).status_code==409
    reviewer = account(app,"reviewer")
    assert reviewer.get(detail).json()["infrared"]["samples"]==[40002,260000,73]
    summary = reviewer.get(detail+"/summary").json()
    assert summary["infrared"]==dict(source="hardware",sample_count=3,nominal_hz=100)
    assert [r["event"] for r in summary["audit"]].count("infrared_accepted")==1
    assert "infrared" not in patient.get(detail).json()
    assert "infrared" not in reviewer.get(P+"/exams").json()[0]
    patient.delete(P+"/devices/"+device["id"]).raise_for_status()
    assert upload(raw).status_code==401


def test_upload_integrity_idempotency_permissions_and_recovery(app,monkeypatch):
    c,device,eid,_ = patient_exam(app)
    data = synthesize("heart",20)
    rid = uid()
    path,headers = uploader(app,device,eid,data,rid)
    assert c.put(path,headers=dict(headers,**{"X-Content-SHA256":"0"*64}),content=data).status_code==422
    assert c.put(path,headers=dict(headers,**{"Content-Type":"application/octet-stream"}),content=data).status_code==415
    bad = data[:-64]
    assert c.put(path,headers=dict(headers,**{"X-Content-SHA256":hashlib.sha256(bad).hexdigest()}),content=bad).status_code==422
    assert c.get(P+"/exams/"+eid).json()["recording_id"] is None
    with ThreadPoolExecutor(2) as pool:
        a,b = pool.map(lambda _:c.put(path,headers=headers,content=data),range(2))
    assert a.status_code==b.status_code==200 and a.json()==b.json()
    assert c.put(path.replace(rid,uid()),headers=headers,content=data).status_code==409
    with app.state.store.transaction(True) as db:
        assert db.exec_driver_sql("SELECT COUNT(*) FROM recordings").scalar()==1
        db.exec_driver_sql("UPDATE jobs SET state='running'")
    app.state.worker.recover()
    monkeypatch.setattr(app.state.worker,"models",app.state.store.root/"no-weights")
    assert app.state.worker.analysis_once()
    path = P+"/exams/"+eid
    patient = c.get(path).json()
    assert patient["analysis"]["quality"]["usable"] and "inference" not in patient["analysis"]
    assert c.get(path+"/audio").status_code==403 and c.get(path+"/summary").status_code==403
    assert c.post(path+"/reviews",json={"text":"demo","repeat":True}).status_code==403
    r = account(app,"reviewer")
    full = r.get(path).json()
    assert full["analysis"]["inference"]["status"]=="unavailable"
    assert full["analysis"]["spectrogram"] and full["analysis"]["waveform"]
    assert r.get(path+"/audio").content==data
    assert r.get(path+"/audio?kind=processed").content!=data
    assert r.get(path+"/audio?kind=other").status_code==422
    review = r.post(path+"/reviews",json={"text":"Please repeat the research recording.","repeat":True})
    assert review.status_code==201
    assert c.get(path).json()["reviews"][0]["repeat"]
    assert r.get(path+"/summary").json()["audit"][-1]["event"]=="repeat_requested"


def test_manual_import_and_quality_first(app,monkeypatch):
    c,d,eid,_ = patient_exam(app,"manual")
    silence = synthesize("heart",20,fault="silence")
    path = P+"/exams/"+eid+"/import"
    assert c.put(path,content=silence,headers={"Content-Type":"audio/wav","Content-Disposition":'attachment; filename="unused-name.wav"'}).is_success
    def forbidden(*args):
        raise AssertionError("classifier called on poor quality")
    monkeypatch.setattr("ml.inference.predict",forbidden)
    assert app.state.worker.analysis_once()
    r = account(app,"reviewer")
    assert r.get(P+"/exams/"+eid).json()["analysis"]["inference"]=={"status":"abstained","reason":"poor_quality"}
    assert not (app.state.store.root/"audio"/"unused-name.wav").exists()
    with pytest.raises(ValueError):
        app.state.store.media("../outside","original")


def test_size_and_mode_validation(app):
    c,d,eid,spec = patient_exam(app)
    assert c.post(P+"/exams",json=dict(spec,mode="lung")).status_code==422
    path,headers = uploader(app,d,eid,b"")
    assert c.put(path,headers=dict(headers,**{"Content-Length":"3000000"}),content=b"").status_code==413
    assert c.get(P+"/health",headers={"Host":"untrusted.invalid"}).status_code==400
