"""Executable virtual device. Queue files survive process and network interruptions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
import tempfile
from urllib.parse import urlparse
import uuid
import wave

import httpx
import numpy as np
from scipy import signal
from backend.store import atomic
from backend.lock import exclusive
from dsp.audio import RATE, encode, ppg_rate, resample


def endpoint(base):
    url = urlparse(base)
    if url.scheme != "https" and not (url.scheme == "http" and url.hostname in {"127.0.0.1","::1","localhost"}):
        raise ValueError("Device transport requires verified HTTPS or loopback HTTP")
    if url.username or url.password or url.query or url.fragment:
        raise ValueError("Invalid device endpoint")
    return base.rstrip("/")


def synthesize(mode, duration, seed=42, bpm=72, fault=None):
    if mode not in {"heart","lung"} or duration not in {20,30,60} or not 40 <= bpm <= 160:
        raise ValueError("Unsupported recording settings")
    if fault == "disconnected":
        raise OSError("Sensor disconnected")
    t = np.arange(RATE * duration) / RATE
    rng = np.random.default_rng(seed)
    if mode == "heart":
        phase = t % (60 / bpm)
        values = np.zeros_like(t)
        for delay, hz, amp in [(0.08, 68, 0.42), (0.34, 92, 0.25)]:
            values += amp * np.exp(-((phase-delay)/0.035)**2) * np.sin(2*np.pi*hz*t)
        values += rng.normal(0, 0.001, len(t))
    else:
        band = signal.butter(3, [120, 1150], fs=RATE, btype="bandpass", output="sos")
        values = signal.sosfilt(band, rng.normal(0, 0.5, len(t))) * (0.10 + 0.85*np.sin(np.pi*t/3.5)**2)
    if fault == "silence":
        values[:] = 0
    elif fault == "clipping":
        values = np.sign(values)
    elif fault == "noise":
        values = rng.normal(0, 0.25, len(t))
    audio = encode(values.clip(-1, 1))
    if fault == "corrupt":
        audio = b"FAIL" + audio[4:]
    if fault == "incomplete":
        audio = audio[:-256]
    return audio


def replay_pcm(path, duration):
    """Read a bounded excerpt of an authorized PCM16 source and loop short clips."""
    with wave.open(str(path), "rb") as original:
        rate = original.getframerate()
        channels = original.getnchannels()
        if not 100 <= rate <= 192000 or channels not in (1, 2) or original.getsampwidth() != 2:
            raise ValueError("Replay supports mono or stereo 16-bit PCM")
        count = min(original.getnframes(), duration * rate)
        data = original.readframes(count)
        if not count or len(data) != count * 2 * channels:
            raise ValueError("Empty or truncated replay source")
    pcm = np.frombuffer(data, dtype="<i2").reshape(-1,channels).mean(axis=1) / 32768
    converted = resample(pcm, rate)
    return encode(np.resize(converted, duration * RATE))


def persist_capture(path, audio, realtime, duration):
    if not realtime:
        atomic(path,audio)
        return
    # A recording becomes eligible for upload only after the final sample interval.
    with tempfile.NamedTemporaryFile(dir=path.parent,suffix=".part",delete=False) as stream:
        part = Path(stream.name)
        try:
            start = time.monotonic()
            for offset in range(0,len(audio),RATE//2):
                block = audio[offset:offset+RATE//2]
                deadline = start + duration * (offset+len(block)) / len(audio)
                time.sleep(max(0,deadline-time.monotonic()))
                stream.write(block)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(part,path)
        finally:
            stream.close()
            part.unlink(missing_ok=True)


def capture(queue, exam, mode, duration, *, device, bpm=72, fault=None, replay=None, realtime=False):
    exam, device = str(uuid.UUID(exam)), str(uuid.UUID(device))
    rec = str(uuid.uuid5(uuid.UUID(device), exam))
    folder = Path(queue) / device / rec
    folder.mkdir(parents=True, exist_ok=True)
    with exclusive(folder/"capture.lock"):
        if (folder / "pending.json").exists() or (folder / "ack.json").exists():
            return folder
        if fault == "full":
            raise OSError("Simulated storage full")
        audio = replay_pcm(replay, duration) if replay else synthesize(mode, duration, bpm=bpm, fault=fault)
        rate = 50
        t = np.arange(duration * rate) / rate
        pulse = np.sin(2*np.pi*bpm/60*t)
        persist_capture(folder / "original.wav",audio,realtime,duration)
        meta = {"exam_id":exam,"recording_id":rec,"device_id":device,"sha256":hashlib.sha256(audio).hexdigest(),
                "simulated":True,"source":"replay" if replay else "synthetic","simulated_ppg_bpm":ppg_rate(pulse,rate)}
        atomic(folder / "pending.json", json.dumps(meta).encode())
    return folder


def upload(folder, base, key, *, lost_ack=False, timeout=15):
    folder = Path(folder)
    path = folder / "pending.json"
    if not path.exists():
        return json.loads((folder / "ack.json").read_text())
    meta = json.loads(path.read_text())
    data = (folder / "original.wav").read_bytes()
    if hashlib.sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError("Queued file checksum mismatch")
    url = f"{endpoint(base)}/api/v1/exams/{meta['exam_id']}/recordings/{meta['recording_id']}"
    response = httpx.put(url, content=data, headers={"Authorization":f"Bearer {key}","Content-Type":"audio/wav",
                         "X-Content-SHA256":meta["sha256"],"X-Simulated-PPG-BPM":str(meta["simulated_ppg_bpm"])}, timeout=timeout,trust_env=False)
    response.raise_for_status()
    ack = response.json()
    if lost_ack:
        raise TimeoutError("Simulated acknowledgment loss")
    if any(ack.get(k) != meta[k] for k in ("recording_id","sha256")) or ack.get("status") != "accepted":
        raise ValueError("Invalid acknowledgment")
    atomic(folder / "ack.json", json.dumps(ack).encode())
    path.unlink(missing_ok=True)
    return ack


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["capture","sync","run"])
    p.add_argument("--url",default="http://127.0.0.1:8765")
    p.add_argument("--queue",type=Path,default=Path(".runtime/demo/queue"))
    p.add_argument("--device",required=True)
    p.add_argument("--key-file",type=Path,default=Path(".runtime/demo/device-keys.json"))
    p.add_argument("--bpm",type=int,default=72)
    p.add_argument("--wav",type=Path)
    p.add_argument("--real-time",action="store_true")
    p.add_argument("--fault",choices=["noise","silence","clipping","disconnected","full","corrupt","incomplete","offline","lost-ack"])
    p.add_argument("--attempts",type=int,choices=range(1,9),default=1)
    args = p.parse_args()
    device = str(uuid.UUID(args.device))
    key = json.loads(args.key_file.read_text())[device]
    base = endpoint(args.url)
    if args.action != "sync":
        response = httpx.get(base+"/api/v1/device/assignment",headers={"Authorization":f"Bearer {key}"},trust_env=False)
        response.raise_for_status()
        exam = response.json()["exam"]
        if not exam:
            p.exit(message="No assigned examination.\n")
        capture(args.queue,exam["id"],exam["mode"],exam["duration"],device=device,bpm=args.bpm,
                fault=args.fault,replay=args.wav,realtime=args.real_time)
    if args.action != "capture" and args.fault != "offline":
        for path in sorted((args.queue / device).glob("*/pending.json")):
            for attempt in range(args.attempts):
                try:
                    print(upload(path.parent,base,key,lost_ack=args.fault=="lost-ack" and attempt==0))
                    break
                except (httpx.TransportError,TimeoutError):
                    if attempt+1 == args.attempts:
                        raise
                    time.sleep(min(30,2**attempt))
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code < 500 or attempt+1 == args.attempts:
                        raise
                    time.sleep(min(30,2**attempt))


if __name__ == "__main__":
    main()
