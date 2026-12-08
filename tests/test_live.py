"""Real HTTP with a separate server process and a durable virtual-device queue."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx
import pytest

from scripts.manage import backup, restore, start, stop
from simulator.device import upload


def wait_status(client,path,want):
    deadline = time.monotonic()+30
    while time.monotonic()<deadline:
        data=client.get(path).json()
        if data.get("status")==want:
            return data
        time.sleep(.15)
    pytest.fail(f"Timed out waiting for {want}; last state {data.get('status')}")


def test_device_restart_lost_ack_network_recovery_and_snapshot(tmp_path):
    root = tmp_path/"demo"
    with closing(socket.socket()) as probe:
        probe.bind(("127.0.0.1",0))
        port=probe.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    start(root,port)
    try:
        with httpx.Client(base_url=url+"/api/v1/",trust_env=False) as patient:
            accounts=json.loads((root/"demo-accounts.json").read_text())
            assert patient.post("auth/login",json=accounts["patient"]).is_success
            patient.post("consent",json={"accepted":True}).raise_for_status()
            device=next(d["id"] for d in patient.get("devices").json() if d["source"]=="virtual")
            key=json.loads((root/"device-keys.json").read_text())[device]
            spec={"device_id":device,"mode":"heart","site":"MV","duration":20}
            eid=patient.post("exams",json=spec).json()["id"]
            queue = tmp_path / "virtual"
            device_args = ["--url", url, "--queue", str(queue), "--device", device,
                           "--key-file", str(root / "device-keys.json")]
            subprocess.run([sys.executable, "-m", "simulator.device", "capture", *device_args],
                           check=True, capture_output=True, timeout=30)
            pending_file, = (queue / device).glob("*/pending.json")
            folder = pending_file.parent
            pending = json.loads(pending_file.read_text())
            assert pending["exam_id"] == eid and pending["source"] == "synthetic"
            def interrupted():
                yield (folder/"original.wav").read_bytes()[:8192]
                time.sleep(.1)
                raise OSError("Test client cancelled its recording transfer")
            headers={"Authorization":"Bearer "+key,"Content-Type":"audio/wav","X-Content-SHA256":pending["sha256"]}
            with pytest.raises(OSError,match="cancelled"):
                patient.put(f"exams/{eid}/recordings/{pending['recording_id']}",content=interrupted(),headers=headers)
            assert patient.get("exams/"+eid).json()["recording_id"] is None
            stop(root)
            with pytest.raises(httpx.TransportError):
                upload(folder,url,key)
            assert (folder/"pending.json").exists()
            start(root,port)
            with pytest.raises(TimeoutError):
                upload(folder,url,key,lost_ack=True)
            meta=json.loads((folder/"pending.json").read_text())
            assert meta == pending
            subprocess.run([sys.executable, "-m", "simulator.device", "sync", *device_args],
                           check=True, capture_output=True, timeout=30)
            result = json.loads((folder / "ack.json").read_text())
            assert result["status"] == "accepted" and result["recording_id"] == meta["recording_id"]
            assert result["sha256"] == meta["sha256"]
            assert not (folder/"pending.json").exists() and (folder/"original.wav").exists()
            assert wait_status(patient,"exams/"+eid,"ready")["analysis"]["quality"]["usable"]
            second=patient.post("exams",json=dict(spec,mode="lung",site="posterior-left")).json()["id"]
            endpoint="exams/"+second
            patient.post(endpoint+"/simulate",json={"offline":True}).raise_for_status()
            assert not wait_status(patient,endpoint,"offline")["recording_id"]
            stop(root)
            start(root,port)
            patient.post(endpoint+"/sync").raise_for_status()
            assert wait_status(patient,endpoint,"ready")["recording_id"]
            with httpx.Client(base_url=url+"/api/v1/",trust_env=False) as reviewer:
                reviewer.post("auth/login",json=accounts["reviewer"]).raise_for_status()
                assert hashlib.sha256(reviewer.get("exams/"+eid+"/audio").content).hexdigest()==meta["sha256"]
                reviewer.post(endpoint+"/reviews",json={"text":"Repeat from the marked position.","repeat":True}).raise_for_status()
            assert patient.get(endpoint).json()["reviews"][-1]["repeat"]
    finally:
        stop(root)
    archive=tmp_path/"snapshot.zip"
    backup(root,archive)
    recovered=tmp_path/"restored"
    restore(recovered,archive)
    assert (root/"research.sqlite3").read_bytes()==(recovered/"research.sqlite3").read_bytes()
    with pytest.raises(ValueError):
        restore(recovered,archive)
    start(recovered,port)
    try:
        with httpx.Client(base_url=url+"/api/v1/",trust_env=False) as restored:
            restored.post("auth/login",json=accounts["reviewer"]).raise_for_status()
            assert restored.get("exams/"+second).json()["status"]=="repeat_requested"
    finally:
        stop(recovered)
