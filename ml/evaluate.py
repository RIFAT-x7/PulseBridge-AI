"""Reproduce the frozen held-out report with the selected serialized artifact."""
import argparse
import json
from pathlib import Path
import numpy as np
from threadpoolctl import threadpool_limits
from .acquire import DATA, digest
from .metrics import evaluate
from .prepare import validate_disjoint
from .runtime import CLASSES, load_artifact, probabilities


def evaluate_saved(task):
    base = DATA / "prepared" / task
    report = json.loads((DATA/"runs"/task/"report.json").read_text(encoding="utf8"))
    if digest(base/"manifest.json") != report["manifest_sha256"]:
        raise ValueError("Prepared split differs from training record")
    records = json.loads((base/"manifest.json").read_text(encoding="utf8"))
    validate_disjoint(records)
    ids = [i for i,r in enumerate(records) if r["split"]=="test"]
    features = np.load(base/"features.npy", allow_pickle=False, mmap_mode="r")
    truth = np.array([CLASSES[task].index(records[i]["label"]) for i in ids])
    metadata, model = load_artifact(Path(".data/models")/task, task)
    if metadata["architecture"] != report["selected"] or metadata["checksum"] != report["model_sha256"]:
        raise ValueError("Loaded model differs from selected artifact")
    scores = np.vstack([probabilities(features[ids[i:i+16]], model) for i in range(0, len(ids), 16)])
    result = evaluate(task, truth, scores, CLASSES[task])
    if result["confusion_actual_rows"] != report["heldout"]["confusion_actual_rows"]:
        raise ValueError("Held-out confusion matrix differs from training report")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=list(CLASSES))
    with threadpool_limits(limits=2):
        evaluate_saved(parser.parse_args().task)
