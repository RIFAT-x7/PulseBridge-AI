"""Numerical inference from locally generated non-pickle weights."""
import hashlib
import json
import os
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from .features import descriptors

CLASSES = {"heart": ["Absent", "Present"], "heart-patient": ["Absent", "Unknown", "Present"],
           "lung": ["Neither", "Wheezes", "Crackles", "Both"]}


def conv(x, weight, bias, stride):
    half = weight.shape[-1] // 2
    x = np.pad(x, ((0, 0), (0, 0), (half, half), (half, half)))
    patches = sliding_window_view(x, weight.shape[-2:], axis=(-2, -1))[:, :, ::stride, ::stride]
    return np.maximum(0, np.einsum("nchwkl,ockl->nohw", patches, weight, optimize=True) + bias[None, :, None, None])


def probabilities(images, model):
    x = np.asarray(images, dtype=np.float32)
    if "coef" in model:
        x = (descriptors(x) - model["center"]) / model["scale"]
        scores = x @ model["coef"].T + model["intercept"]
    else:
        x = ((x - model["center"]) / model["scale"])[:, None, :, :]
        x = conv(x, model["w1"], model["b1"], 2)
        n, c, h, w = x.shape
        x = x.reshape(n, c, h//2, 2, w//2, 2).mean((3, 5))
        x = conv(x, model["w2"], model["b2"], 1)
        n, c, h, w = x.shape
        pooled = x.reshape(n, c, 2, h//2, 3, w//3).mean((3, 5)).reshape(n, -1)
        scores = pooled @ model["head"].T + model["bias"]
    values = np.exp(scores - scores.max(1, keepdims=True))
    return values / values.sum(1, keepdims=True)


def save_artifact(folder, task, name, model, *, source=None):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    temporary = folder / "weights.pending.npz"
    np.savez_compressed(temporary, **model)
    fingerprint = hashlib.sha256(temporary.read_bytes()).hexdigest()
    weights = folder / (fingerprint[:24] + ".npz")
    os.replace(temporary, weights)
    meta = dict(schema=1, task=task, classes=CLASSES[task], architecture=name, checksum=fingerprint,
                threshold=0.60, preprocessing="32x48-bandlog-v1",
                source=source or ("CirCor 1.0.3" if task.startswith("heart") else "ICBHI 2017"))
    tmp = folder / "model.pending.json"
    tmp.write_text(json.dumps(meta, indent=2), encoding="utf8")
    os.replace(tmp, folder / "model.json")
    return weights.stat().st_size


def load_artifact(folder, task):
    meta = json.loads((Path(folder) / "model.json").read_text(encoding="utf8"))
    h = meta["checksum"]
    if (len(h) != 64 or any(v not in "0123456789abcdef" for v in h) or meta["schema"] != 1
            or meta["task"] != task or meta["classes"] != CLASSES[task]
            or meta["preprocessing"] != "32x48-bandlog-v1" or meta["threshold"] != 0.60):
        raise ValueError("Incompatible model metadata")
    weights = Path(folder) / (h[:24] + ".npz")
    if hashlib.sha256(weights.read_bytes()).hexdigest() != h:
        raise ValueError("Model integrity failure")
    with np.load(weights, allow_pickle=False) as archive:
        model = {key: archive[key] for key in archive.files}
    return meta, model
