"""Opt-in Hult Prize subset. Strict official acquisition remains a separate workflow."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path, PurePosixPath
import tempfile
import zipfile

import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from threadpoolctl import threadpool_limits

from .acquire import DATA, SPLIT_SHA256, digest, parse_lung_split
from .features import image_for, load
from .prepare import SEED, parse_cycles, separate_official_overlap, validate_disjoint
from .runtime import CLASSES

ARCHIVE = DATA / "downloads/icbhi.zip"
SPLIT = DATA / "icbhi/ICBHI_challenge_train_test.txt"
ARCHIVE_SHA = "e34e9913c43ee9da62af4faa7335d8eda7ce9883c315b69b07cfcbde28650e4c"
ROOT = DATA / "contest-lung-v1"
SOURCE = "ICBHI 2017 / Harvard Dataverse V1 / PulseBridge Hult Prize subset v1"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf8")


def prepare():
    if (ROOT/"prepared").exists():
        raise SystemExit("Contest preparation already exists. Use the train command to verify and reuse it.")
    if digest(ARCHIVE) != ARCHIVE_SHA or digest(SPLIT) != SPLIT_SHA256:
        raise ValueError("Contest subset requires the audited archive and published split")
    parts = parse_lung_split(SPLIT.read_text(encoding="utf-8-sig"))
    with zipfile.ZipFile(ARCHIVE) as bundle:
        wavs = {PurePosixPath(n).stem: n for n in bundle.namelist() if n.endswith(".wav")}
        # These two immutable inputs contain exactly one unmatched stem on each side.
        archive_only, = wavs.keys() - parts.keys()
        split_only, = parts.keys() - wavs.keys()
        excluded = [dict(recording=s, reason="unresolved equipment identity", inventory=which)
                    for s, which in [(archive_only, "archive"), (split_only, "published split")]]
        rows = []
        for stem in sorted(wavs.keys() & parts.keys()):
            patient = stem.split("_")[0]
            rows.append(dict(recording=stem, patient=patient, group=patient, split=parts[stem]))
        rows, overlap = separate_official_overlap(rows)
        excluded.extend(overlap)
        if len(overlap) != 13 or Counter(r["split"] for r in rows) != {"train":525, "test":381}:
            raise ValueError("Unexpected contest partition")
        dev = [r for r in rows if r["split"] == "train"]
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
        _, validation = next(splitter.split(dev, groups=[r["group"] for r in dev]))
        for i in validation:
            dev[i]["split"] = "validation"
        validate_disjoint(rows)
        manifest, images = [], []
        totals = Counter()
        for row in rows:
            name = wavs[row["recording"]]
            samples, rate = load(io.BytesIO(bundle.read(name)))
            annotations = bundle.read(name[:-4] + ".txt").decode("utf-8-sig")
            for start, end, label in parse_cycles(annotations, len(samples)/rate):
                totals[row["split"]] += 1
                item = dict(**row, start=start, end=end, label=label)
                cycle = samples[round(start*rate):round(end*rate)]
                if len(cycle) < rate//4:
                    excluded.append(dict(**item, reason="shorter than feature minimum of 250 ms"))
                    continue
                images.append(image_for("lung", cycle, rate))
                manifest.append(item)
    counts = Counter(r["split"] for r in manifest)
    if (sum(totals.values()), totals["test"], len(images), counts["test"]) != (6770,2756,6767,2755):
        raise ValueError("Unexpected cycle eligibility")
    stats = {}
    for part in ("train", "validation", "test"):
        selected = [r for r in rows if r["split"] == part]
        labels = Counter(r["label"] for r in manifest if r["split"] == part)
        if set(labels) != set(CLASSES["lung"]):
            raise ValueError("Missing class in " + part)
        stats[part] = dict(recordings=len(selected), patients=len({r["patient"] for r in selected}),
                           annotated=totals[part], eligible=counts[part], labels=labels)
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
        prepared = Path(scratch)/"prepared"
        prepared.mkdir()
        for name, value in [("manifest", manifest), ("partition", rows), ("exclusions", excluded)]:
            write_json(prepared/(name+".json"), value)
        np.save(prepared/"features.npy", np.stack(images), allow_pickle=False)
        hashes = {p.name:digest(p) for p in prepared.iterdir()}
        write_json(prepared/"dataset.json", dict(derived_source=SOURCE, archive_sha256=ARCHIVE_SHA,
                   source_doi="10.7910/DVN/HT6PKI", split_sha256=SPLIT_SHA256, seed=SEED,
                   splits=stats, hashes=hashes))
        prepared.rename(ROOT/"prepared")
    print(json.dumps(stats))


def train():
    from .train import fit
    base = ROOT/"prepared"
    dataset = json.loads((base/"dataset.json").read_text())
    if (dataset["archive_sha256"] != ARCHIVE_SHA or dataset["split_sha256"] != SPLIT_SHA256
            or dataset["derived_source"] != SOURCE):
        raise ValueError("Unexpected contest dataset")
    for name in ("manifest.json", "partition.json", "exclusions.json", "features.npy"):
        if digest(base/name) != dataset["hashes"][name]:
            raise ValueError("Changed contest input: " + name)
    records = json.loads((base/"manifest.json").read_text())
    validate_disjoint(records)
    images = np.load(base/"features.npy", allow_pickle=False)
    if images.shape != (len(records),32,48) or not np.isfinite(images).all():
        raise ValueError("Invalid contest features")
    labels = np.array([CLASSES["lung"].index(r["label"]) for r in records])
    parts = np.array([r["split"] for r in records])
    fit("lung", images, labels, parts, 12, Path(".data/models"), ROOT/"run",
        dataset, dataset["hashes"]["manifest.json"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare","train"])
    with threadpool_limits(limits=2):
        (prepare if parser.parse_args().action == "prepare" else train)()
