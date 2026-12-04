"""Optional acceptance check against the installed real model and verified private corpus."""
import hashlib
import json
import subprocess
import sys
import uuid

import httpx
import pytest

from backend.store import ROOT
from scripts.manage import start, stop
from tests.test_live import wait_status


def test_verified_circor_replay_through_cli_and_reviewer(tmp_path):
    import socket
    model = ROOT/".data/models/heart/model.json"
    manifest = ROOT/".data/ml/prepared/heart/manifest.json"
    if not model.is_file() or not manifest.is_file():
        pytest.skip("Real cardiac acceptance requires local CirCor preparation and weights")
    # First training example in the saved manifest. No test-set search or tuning.
    example = next(r for r in json.loads(manifest.read_text()) if r["split"]=="train")
    wav = next((ROOT/".data/ml/circor").rglob(example["recording"]+".wav"))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port=probe.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    root=tmp_path/"demodata"
    start(root,port)
    try:
        with httpx.Client(base_url=url+"/api/v1/",trust_env=False) as user:
            creds=json.loads((root/"demo-accounts.json").read_text())
            user.post("auth/login",json=creds["patient"]).raise_for_status()
            user.post("consent",json={"accepted":True}).raise_for_status()
            device=next(d for d in user.get("devices").json() if d["managed"])
            exam=user.post("exams",json={"mode":"heart","site":example["site"],"duration":20,"device_id":device["id"]})
            exam.raise_for_status()
            eid=exam.json()["id"]
            subprocess.run([sys.executable,"-m","simulator.device","run","--url",url,"--queue",str(root/"queue"),
                            "--key-file",str(root/"device-keys.json"),"--device",device["id"],"--wav",str(wav)],
                           cwd=ROOT,check=True,capture_output=True,timeout=30)
            detail=wait_status(user,"exams/"+eid,"ready")
            assert "inference" not in detail["analysis"]
            user.post("auth/logout")
            user.post("auth/login",json=creds["reviewer"]).raise_for_status()
            final=user.get("exams/"+eid).json()
            decision=final["analysis"]["inference"]
            assert final["analysis"]["quality"]["usable"]
            assert decision["status"] in ("available","abstained")
            assert decision["model_id"]==json.loads(model.read_text())["checksum"][:12]
            assert 0<=decision["score"]<=1
            user.post("exams/"+eid+"/reviews",json={"text":"Research replay reviewed.","repeat":False}).raise_for_status()
    finally:
        stop(root)
