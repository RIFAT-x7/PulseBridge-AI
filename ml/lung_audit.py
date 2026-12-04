"""Audit one frozen respiratory model using externally annotated held-out cycles."""
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import signal
from threadpoolctl import threadpool_limits

from .acquire import DATA, digest
from .features import load
from .inference import predict_cycle
from .prepare import read_cycles, validate_disjoint
from .runtime import load_artifact


def audit():
    originals = DATA / "icbhi"
    manifest_path = DATA / "prepared/lung/manifest.json"
    training = json.loads((DATA / "runs/lung/report.json").read_text(encoding="utf8"))
    metadata, _ = load_artifact(Path(".data/models/lung"), "lung")
    if digest(manifest_path) != training["manifest_sha256"] or metadata["checksum"] != training["model_sha256"]:
        raise ValueError("Field audit requires the frozen training manifest and selected artifact")
    manifest = json.loads(manifest_path.read_text(encoding="utf8"))
    validate_disjoint(manifest)
    by_recording = defaultdict(list)
    for row in manifest:
        by_recording[row["recording"]].append(row)
    raw_labels, rates, statuses, flags = Counter(), Counter(), Counter(), Counter()
    accepted_by_class, correct_by_class = Counter(), Counter()
    band_fractions, latencies = [], []
    count = 0
    for path in sorted(originals.rglob("*.wav")):
        samples, rate = load(path)
        rates[rate] += 1
        count += 1
        # Count all source annotations independently of exclusions during preparation.
        raw_labels.update(label for _, _, label in read_cycles(path.with_suffix(".txt"),len(samples)/rate))
        for row in by_recording[path.stem]:
            pcm = samples[round(row["start"]*rate):round(row["end"]*rate)]
            if row["split"] == "train":
                freq, power = signal.welch(pcm - pcm.mean(), rate, nperseg=min(len(pcm), round(rate*0.064)))
                band_fractions.append(float(power[(freq >= 80) & (freq <= 1950)].sum() / max(1e-20, power.sum())))
            elif row["split"] == "test":
                start = time.perf_counter_ns()
                result = predict_cycle(pcm, rate, Path(".data/models"))
                latencies.append((time.perf_counter_ns() - start)/1e6)
                statuses[result.get("reason", result["status"])] += 1
                flags.update(result.get("quality_flags", []))
                if result["status"] == "available":
                    accepted_by_class[row["label"]] += 1
                    correct_by_class[row["label"]] += int(result["label"] == row["label"])
    accepted = sum(accepted_by_class.values())
    report = {
        "source_recordings": count, "source_cycle_annotations": dict(raw_labels),
        "source_sampling_rates_hz": dict(rates),
        "training_cycles": len(band_fractions),
        "train_80_1950_hz_power_fraction_p10_p50_p90": np.quantile(band_fractions, [.1,.5,.9]).tolist(),
        "eligible_heldout_cycles": sum(statuses.values()), "outcomes": dict(statuses),
        "quality_flag_occurrences": dict(flags),
        "accepted_truth_counts": dict(accepted_by_class), "accepted_correct_by_class": dict(correct_by_class),
        "accepted_accuracy": sum(correct_by_class.values())/accepted if accepted else None,
        "runtime_including_quality_features_weights_score_cpu_ms": {
            "median": float(np.median(latencies)), "p95": float(np.percentile(latencies,95))},
    }
    path = DATA / "runs/lung/field-audit.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        audit()
