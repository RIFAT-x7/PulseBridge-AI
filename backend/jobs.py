"""A single consumer per database. State is persisted before replying to clients."""
import json
import logging
import threading
import time

from backend.store import atomic, audit, one
from dsp.audio import RATE, analyze, read_pcm
from simulator.device import capture, upload

log = logging.getLogger("pulsebridge.jobs")


def research_result(mode, samples, models, usable):
    if not usable:
        return {"status":"abstained","reason":"poor_quality"}
    try:
        from ml.inference import predict
    except ImportError:
        return {"status":"unavailable","reason":"model_runtime_unavailable"}
    return predict(mode, samples, RATE, models)


class Worker:
    def __init__(self, store, base, models):
        self.store, self.base, self.models = store, base, models
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.thread = threading.Thread(target=self.run, name="pulsebridge-worker", daemon=True)

    def recover(self):
        with self.store.transaction(True) as c:
            c.exec_driver_sql("UPDATE jobs SET state='pending' WHERE state='running'")
            c.exec_driver_sql("UPDATE captures SET state='pending' WHERE state='running'")

    def run(self):
        while not self.stop.is_set():
            try:
                if self.analysis_once() or self.capture_once():
                    continue
            except Exception:
                log.exception("worker_iteration_failed")
            self.wake.wait(0.4)
            self.wake.clear()

    def analysis_once(self):
        with self.store.transaction(True) as c:
            row = one(c, """SELECT e.id,e.mode,r.id AS recording,r.simulated_ppg_bpm,j.attempts FROM jobs j
                JOIN exams e ON e.id=j.exam_id JOIN recordings r ON r.exam_id=e.id
                WHERE j.state='pending' ORDER BY e.created_at LIMIT 1""")
            if not row:
                return False
            c.exec_driver_sql("UPDATE jobs SET state='running',attempts=attempts+1 WHERE exam_id=?", (row["id"],))
        exam = row["id"]
        try:
            samples = read_pcm(self.store.media(row["recording"],"original").read_bytes())
            result, filtered = analyze(samples,row["mode"])
            result["simulated_ppg_bpm"] = row["simulated_ppg_bpm"]
            try:
                result["inference"] = research_result(row["mode"],samples,self.models,result["quality"]["usable"])
            except Exception:
                log.exception("inference_failed")
                result["inference"] = {"status":"unavailable","reason":"model_execution_failed"}
            atomic(self.store.media(row["recording"],"processed"), filtered)
            with self.store.transaction(True) as c:
                c.exec_driver_sql("INSERT OR REPLACE INTO analyses VALUES(?,?)",(exam,json.dumps(result,allow_nan=False)))
                c.exec_driver_sql("UPDATE jobs SET state='done',error=NULL WHERE exam_id=?",(exam,))
                c.exec_driver_sql("UPDATE exams SET status='ready' WHERE id=?",(exam,))
                audit(c,exam,"worker","analysis_completed")
        except Exception as exc:
            log.exception("analysis_failed")
            retry = row["attempts"] < 2
            with self.store.transaction(True) as c:
                c.exec_driver_sql("UPDATE jobs SET state=?,error=? WHERE exam_id=?",("pending" if retry else "failed",type(exc).__name__,exam))
                if not retry:
                    c.exec_driver_sql("UPDATE exams SET status='analysis_failed' WHERE id=?",(exam,))
                    audit(c,exam,"worker","analysis_failed")
        return True

    def capture_once(self):
        with self.store.transaction(True) as c:
            row = one(c, """SELECT e.*,q.offline,q.attempts FROM captures q JOIN exams e ON e.id=q.exam_id
                WHERE q.state='pending' AND q.next_try<=? ORDER BY e.created_at LIMIT 1""",(int(time.time()),))
            if not row:
                return False
            c.exec_driver_sql("UPDATE captures SET state='running' WHERE exam_id=?",(row["id"],))
        exam = row["id"]
        folder = None
        try:
            folder = capture(self.store.root/"queue",exam,row["mode"],row["duration"],device=row["device_id"])
            if not row["offline"]:
                key = json.loads((self.store.root/"device-keys.json").read_text())[row["device_id"]]
                upload(folder,self.base,key)
            with self.store.transaction(True) as c:
                c.exec_driver_sql("UPDATE captures SET state=? WHERE exam_id=?",("offline" if row["offline"] else "done",exam))
                if row["offline"]:
                    c.exec_driver_sql("UPDATE exams SET status='offline' WHERE id=? AND status='capturing'",(exam,))
                    audit(c,exam,"simulator","saved_offline")
        except Exception as exc:
            log.warning("capture_retry type=%s",type(exc).__name__)
            with self.store.transaction(True) as c:
                if folder is None:
                    c.exec_driver_sql("UPDATE captures SET state='failed' WHERE exam_id=? AND state='running'",(exam,))
                    c.exec_driver_sql("UPDATE exams SET status='capture_failed' WHERE id=? AND status='capturing'",(exam,))
                    audit(c,exam,"simulator","capture_failed")
                    return True
                tries = row["attempts"] + 1
                c.exec_driver_sql("UPDATE captures SET state=?,attempts=?,next_try=? WHERE exam_id=?",
                                  ("pending" if tries < 6 else "offline",tries,int(time.time())+min(60,2**tries),exam))
                c.exec_driver_sql("UPDATE exams SET status='offline' WHERE id=? AND status IN ('capturing','awaiting_upload')",(exam,))
                audit(c,exam,"simulator","capture_retry_pending")
        return True
