"""Call after session DSP quality acceptance. Returns reviewer-only research evidence."""
from pathlib import Path
import numpy as np
from dsp.audio import RATE, analyze, resample
from .features import image_for
from .runtime import load_artifact, probabilities


def _predict(mode, samples, sample_rate, model_dir, cycle):
    if mode not in ("heart", "lung"):
        return {"status": "abstained", "reason": "unsupported_mode"}
    scope = "recording_site" if mode == "heart" else "annotated_cycle"
    try:
        metadata, model = load_artifact(Path(model_dir) / mode, mode)
    except (OSError, ValueError, KeyError, TypeError):
        return {"status": "unavailable", "scope": scope, "reason": "missing_or_incompatible_weights"}
    if mode == "lung" and not cycle:
        return {"status": "abstained", "scope": scope, "reason": "annotated_cycle_required"}
    try:
        pcm = np.asarray(samples, dtype=np.float32)
        if (pcm.ndim != 1 or not pcm.size or np.mean(np.abs(pcm) >= 0.999) > 0.01
                or np.std(pcm) < 0.0001 or not isinstance(sample_rate, (int, np.integer))):
            raise ValueError("Incompatible audio")
        if cycle:
            if not 4000 <= sample_rate <= 192000 or len(pcm) > 60 * sample_rate:
                raise ValueError("Unsupported cycle duration or sampling rate")
            quality_pcm = pcm if sample_rate == RATE else resample(pcm, int(sample_rate))
            assessment, _ = analyze(quality_pcm, "lung")
            quality = assessment["quality"]
            if not quality["usable"]:
                return {"status": "abstained", "scope": scope, "reason": "poor_quality",
                        "quality_flags": quality["flags"]}
        image = image_for(mode, pcm, sample_rate)
    except (TypeError, ValueError, FloatingPointError, OverflowError):
        return {"status": "abstained", "scope": scope, "reason": "incompatible_signal"}
    try:
        scores = probabilities(image[None], model)[0]
        if scores.shape != (len(metadata["classes"]),) or not np.isfinite(scores).all():
            raise ValueError("Invalid score array")
    except (ValueError, KeyError, IndexError, FloatingPointError):
        return {"status": "unavailable", "scope": scope, "reason": "invalid_weights"}
    best = int(np.argmax(scores))
    result = {"scope": scope, "model_id": metadata["checksum"][:12], "score": round(float(scores[best]), 4)}
    if scores[best] < metadata["threshold"]:
        return dict(result, status="abstained", reason="low_model_score")
    return dict(result, status="available", label=metadata["classes"][best])


def predict(mode, samples, sample_rate, model_dir):
    return _predict(mode, samples, sample_rate, model_dir, False)


def predict_cycle(samples, sample_rate, model_dir):
    """The caller supplies one externally annotated complete respiratory cycle."""
    return _predict("lung", samples, sample_rate, model_dir, True)
