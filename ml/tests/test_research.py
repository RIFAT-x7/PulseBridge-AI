import zipfile
import numpy as np
import pytest
from scipy.io import wavfile
from threadpoolctl import threadpool_limits

from ml.acquire import digest, unpack
from ml.features import image_for
from ml.inference import predict, predict_cycle
from ml.metrics import evaluate
from ml.prepare import Groups, cardiac_splits, prepare_lung, read_cycles, site_label, validate_disjoint
from ml.runtime import CLASSES, load_artifact, probabilities
from ml.train import fit


def test_official_site_semantics():
    assert site_label("Unknown", "AV", ["AV"]) is None
    assert site_label("Present", "MV", ["AV"]) is None
    assert site_label("Present", "AV", ["AV"]) == "Present"
    assert site_label("Absent", "MV", []) == "Absent"


def test_alias_group_split_is_stable():
    rows = [{"Patient ID": str(i), "Murmur": ("Absent","Present","Unknown")[i%3]} for i in range(60)]
    groups = Groups()
    groups.join("11", "39")
    groups.join("39", "49")
    splits = cardiac_splits(rows, groups)
    assert splits["11"] == splits["39"] == splits["49"]
    assert splits == cardiac_splits(rows, groups)


@pytest.mark.parametrize("field", ["recording", "group"])
def test_leakage_guard(field):
    rows = [{"group": str(i), "recording": str(i), "split": part} for i,part in enumerate(("train","test"))]
    rows[1][field] = rows[0][field]
    with pytest.raises(ValueError):
        validate_disjoint(rows)


def test_icbhi_flags_and_timestamps(tmp_path):
    path = tmp_path / "cycles.txt"
    path.write_text("0 1 0 0\n1 2 0 1\n2 3 1 0\n3 4 1 1")
    assert [r[2] for r in read_cycles(path, 4)] == CLASSES["lung"]
    path.write_text("0 5 0 1")
    with pytest.raises(ValueError):
        read_cycles(path, 4)


def test_archive_rejects_unexpected_paths(tmp_path):
    archive = tmp_path/"download.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../outside", "example")
    with pytest.raises(ValueError):
        unpack(archive, tmp_path/"raw")


def test_benchmark_metrics_have_correct_orientation():
    truth = np.array([0,0,1,2])
    scores = np.eye(3)[[0,1,1,0]]
    metrics = evaluate("heart-patient", truth, scores, CLASSES["heart-patient"])
    assert metrics["challenge_weighted_accuracy"] == (1+3)/(2+3+5)
    assert metrics["confusion_actual_rows"] == [[1,1,0],[0,1,0],[1,0,0]]
    assert metrics["multiclass_brier"] == 1


@pytest.mark.parametrize("bad", [np.zeros(1000), np.ones(1), np.full(4000, np.nan), np.ones((4000,2))])
def test_feature_rejects_invalid_audio(bad):
    with pytest.raises(ValueError):
        image_for("heart", bad, 4000)


def test_missing_weights(tmp_path):
    assert predict("heart", [], 16000, tmp_path)["status"] == "unavailable"


def test_training_export_and_reviewer_inference(tmp_path):
    # Disposable waveforms and fixtures exercise plumbing only, outside the deployment model directory.
    samples = np.arange(8000, dtype=np.float32) / 4000
    x, y, parts = [], [], []
    for part in ("train", "validation", "test"):
        for target in range(4):
            s = 0.15 * np.sin(2*np.pi*(200+100*target)*samples)
            x.append(image_for("lung", s, 4000))
            y.append(target)
            parts.append(part)
    with threadpool_limits(limits=2):
        report = fit("lung", np.stack(x), np.array(y), np.array(parts), 1, tmp_path/"models",
                     tmp_path/"work", {"source":"synthetic test"}, "fixture")
    assert report["heldout"]["examples"] == 4
    assert set(report["validation"]) == {"logistic","cnn"}
    assert predict("lung", s, 4000, tmp_path/"models")["reason"] == "annotated_cycle_required"
    result = predict_cycle(s, 4000, tmp_path/"models")
    assert result["status"] in ("available","abstained")
    assert result["scope"] == "annotated_cycle"
    assert predict_cycle(np.zeros_like(s), 4000, tmp_path/"models")["status"] == "abstained"
    meta, model = load_artifact(tmp_path/"models/lung", "lung")
    scores = probabilities(np.stack(x[:1]), model)
    assert scores.sum() == pytest.approx(1)
    (tmp_path/"models/lung"/(meta["checksum"][:24]+".npz")).write_bytes(b"damaged")
    assert predict_cycle(s, 4000, tmp_path/"models")["status"] == "unavailable"


def test_lung_parser_preserves_official_test_and_detects_cross_split_copy(tmp_path):
    partlines, inventory = [], {}
    for i in range(8):
        path = tmp_path / f"{i}_synthetic.wav"
        samples = np.sin(2*np.pi*(200+i)*np.arange(16000)/4000)*16000
        wavfile.write(path, 4000, samples.astype(np.int16))
        path.with_suffix(".txt").write_text("0 1 0 0\n1 2 1 0\n2 3 0 1\n3 4 1 1")
        inventory[path.name] = digest(path)
        partlines.append(f"{path.stem} {'test' if i==7 else 'train'}")
    (tmp_path/"ICBHI_challenge_train_test.txt").write_text("\n".join(partlines))
    examples, rejected = prepare_lung(tmp_path, inventory)
    assert not rejected
    records = [row for row,_ in examples["lung"]]
    validate_disjoint(records)
    assert {r["patient"] for r in records if r["split"]=="test"} == {"7"}
    assert len(records)==32
    inventory["7_synthetic.wav"] = inventory["1_synthetic.wav"]
    with pytest.raises(ValueError, match="more than one split"):
        prepare_lung(tmp_path, inventory)
