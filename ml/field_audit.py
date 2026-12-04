"""Audit preset filter coverage and locked-model runtime on CirCor, without fitting."""
import json
import time
from collections import Counter
from pathlib import Path
import numpy as np
from scipy import signal
from threadpoolctl import threadpool_limits
from dsp.audio import analyze, resample
from .acquire import DATA
from .features import load
from .inference import predict


def audit():
    rows = json.loads((DATA/"prepared/heart/manifest.json").read_text(encoding="utf8"))
    folder = next((DATA/"circor").rglob("training_data.csv")).parent/"training_data"
    energy, latency, diagnostics = [], [], Counter()
    labels, correctness = Counter(), []
    for row in rows:
        samples, rate = load(folder / (row["recording"]+".wav"))
        if row["split"] == "train":
            freq, power = signal.welch(samples-samples.mean(), rate, nperseg=256)
            energy.append(float(power[(freq>=20)&(freq<=600)].sum()/max(1e-20,power.sum())))
        elif row["split"] == "test":
            # Restrict this deployment check to naturally available twenty-second inputs.
            if len(samples) < 20*rate:
                diagnostics["shorter_than_twenty_seconds"] += 1
                continue
            pcm = resample(samples[:20*rate], int(rate))
            study, _ = analyze(pcm, "heart")
            if not study["quality"]["usable"]:
                diagnostics["quality_abstained"] += 1
                continue
            start = time.perf_counter_ns()
            result = predict("heart", pcm, 16000, Path(".data/models"))
            latency.append((time.perf_counter_ns()-start)/1e6)
            diagnostics[result["status"]] += 1
            if result["status"] == "available":
                labels[row["label"]] += 1
                correctness.append(result["label"] == row["label"])
    report = dict(train_recordings=len(energy), train_20_600_hz_power_quantiles_p10_p50_p90=np.quantile(energy,[.1,.5,.9]).tolist(),
                  test_site_recordings=sum(diagnostics.values()), status_counts=dict(diagnostics), accepted_truth_counts=dict(labels),
                  accepted_accuracy=float(np.mean(correctness)) if correctness else None,
                  model_call_including_preprocessing_samples=len(latency), median_ms=float(np.median(latency)) if latency else None,
                  p95_ms=float(np.percentile(latency,95)) if latency else None)
    (DATA/"runs/heart/field-audit.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        audit()
