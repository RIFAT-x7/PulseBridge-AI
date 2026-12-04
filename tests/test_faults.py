"""Local failure injection for durable recording acknowledgments."""
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import uuid
import time

import httpx
import pytest

from simulator.device import capture, synthesize, upload
from tests.test_service import P, app, patient_exam, uploader


def test_no_offline_claim_on_capture_storage_failure(app,monkeypatch):
    c,device,eid,_ = patient_exam(app)
    path = P+"/exams/"+eid
    def no_space(*args,**kwargs):
        raise OSError(errno.ENOSPC,"Test volume full")
    with monkeypatch.context() as scoped:
        scoped.setattr("backend.jobs.capture",no_space)
        c.post(path+"/simulate",json={"offline":True}).raise_for_status()
        assert app.state.worker.capture_once()
        assert c.get(path).json()["status"]=="capture_failed"
        assert c.post(path+"/sync").status_code==409
    c.post(path+"/simulate",json={"offline":True}).raise_for_status()
    assert app.state.worker.capture_once()
    assert c.get(path).json()["status"]=="offline"


def test_receiver_disk_full_can_retry(app,monkeypatch):
    c,d,eid,_ = patient_exam(app)
    data=synthesize("heart",20)
    path,headers=uploader(app,d,eid,data)
    def full(*args):
        raise OSError(errno.ENOSPC,"Test volume full")
    with monkeypatch.context() as scoped:
        scoped.setattr("backend.service.atomic",full)
        assert c.put(path,content=data,headers=headers).status_code==507
    assert c.get(P+"/exams/"+eid).json()["recording_id"] is None
    assert c.put(path,content=data,headers=headers).status_code==200


def test_device_heartbeat_expires(app):
    c,_,_,_ = patient_exam(app)
    reg=c.post(P+"/devices",json={"name":"Bench","source":"hardware"}).json()
    def state():
        return next(d["connection"] for d in c.get(P+"/devices").json() if d["id"]==reg["id"])
    assert state()=="offline"
    c.get(P+"/device/assignment",headers={"Authorization":"Bearer "+reg["token"]}).raise_for_status()
    assert state()=="recent"
    with app.state.store.transaction(True) as db:
        db.exec_driver_sql("UPDATE devices SET last_seen=? WHERE id=?",(int(time.time())-60,reg["id"]))
    assert state()=="offline"
    c.delete(P+"/devices/"+reg["id"]).raise_for_status()
    assert state()=="revoked"


def test_real_read_timeout_preserves_queued_bytes(tmp_path):
    received=threading.Event()
    finish=threading.Event()
    class DelayedAck(BaseHTTPRequestHandler):
        def do_PUT(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            received.set()
            finish.wait(3)
        def log_message(self,*args):
            pass
    folder=capture(tmp_path,str(uuid.uuid4()),"heart",20,device=str(uuid.uuid4()))
    with ThreadingHTTPServer(("127.0.0.1",0),DelayedAck) as server:
        runner=threading.Thread(target=server.serve_forever,daemon=True)
        runner.start()
        try:
            with pytest.raises(httpx.ReadTimeout):
                upload(folder,f"http://127.0.0.1:{server.server_port}","synthetic-test-token",timeout=.4)
            assert received.is_set()
            assert (folder/"original.wav").is_file() and (folder/"pending.json").is_file()
            assert not (folder/"ack.json").exists()
        finally:
            finish.set()
            server.shutdown()
            runner.join()
