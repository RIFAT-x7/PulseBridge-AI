"""Verify and prepare patient-independent local examples and private manifests."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold, GroupShuffleSplit
from .acquire import DATA, SPLIT_SHA256, digest, verify_circor
from .features import load, image_for
from .runtime import CLASSES

SEED = 20261204


class Groups:
    def __init__(self):
        self.parents = {}

    def find(self, item):
        root = self.parents.setdefault(item, item)
        if root != item:
            self.parents[item] = self.find(root)
        return self.parents[item]

    def join(self, a, b):
        first, second = sorted([self.find(a), self.find(b)])
        self.parents[second] = first


def validate_disjoint(rows):
    for key in ("group", "recording"):
        memberships = defaultdict(set)
        for row in rows:
            memberships[row[key]].add(row["split"])
        if any(len(parts) > 1 for parts in memberships.values()):
            raise ValueError(f"{key} appears in more than one split")


def site_label(patient_label, site, observed):
    if patient_label == "Absent":
        return "Absent"
    if patient_label == "Present" and site in observed:
        return "Present"
    return None


def cardiac_splits(metadata, groups):
    visits = [row["Patient ID"] for row in metadata]
    labels = [row["Murmur"] for row in metadata]
    folds = list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(
        visits, labels, [groups.find(v) for v in visits]))
    assignments = dict.fromkeys(visits, "train")
    for part, (_, indices) in zip(["test", "validation"], folds):
        for i in indices:
            assignments[visits[i]] = part
    return assignments


def prepare_heart(root, inventory):
    table = next(root.rglob("training_data.csv"))
    with table.open(encoding="utf-8-sig", newline="") as f:
        metadata = list(csv.DictReader(f))
    groups, content_groups = Groups(), {}
    paths = defaultdict(list)
    for path in sorted(table.parent.joinpath("training_data").glob("*.wav")):
        visit, _ = path.stem.split("_", 1)
        paths[visit].append(path)
        checksum = inventory[path.relative_to(root).as_posix()]
        groups.join(visit, content_groups.setdefault(checksum, visit))
    records = {r["Patient ID"] for r in metadata}
    if records != set(paths) or len(records) != len(metadata):
        raise ValueError("Patient table and waveform inventory disagree")
    for record in metadata:
        visit, alias = record["Patient ID"], record["Additional ID"]
        if alias and alias.lower() != "nan":
            groups.join(visit, alias)
    assignments = cardiac_splits(metadata, groups)
    examples = defaultdict(list)
    excluded = []
    for row in metadata:
        visit, label = row["Patient ID"], row["Murmur"]
        if label not in CLASSES["heart-patient"]:
            raise ValueError("Unexpected murmur annotation")
        bag = []
        base = dict(patient=visit, group=groups.find(visit), split=assignments[visit])
        for path in paths[visit]:
            site = path.stem.split("_")[1]
            try:
                image = image_for("heart", *load(path))
            except ValueError as err:
                excluded.append(dict(recording=path.stem, reason=str(err)))
                continue
            bag.append(image)
            target = site_label(label, site, row["Murmur locations"].split("+"))
            if target is None:
                excluded.append(dict(recording=path.stem, reason="No explicit site target", unit="site_only"))
            else:
                examples["heart"].append((dict(**base, recording=path.stem, site=site, label=target), image))
        if bag:
            examples["heart-patient"].append((dict(**base, recording=visit, label=label), np.mean(bag, axis=0)))
    return examples, excluded


def read_cycles(path, duration):
    rows = []
    previous_end = 0.0
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        start, end, crackles, wheezes = line.split()
        start, end = float(start), float(end)
        if not (0 <= start < min(end,duration) and end <= duration + 0.02 and start >= previous_end - 0.02
                and crackles in ("0", "1") and wheezes in ("0", "1")):
            raise ValueError("Invalid cycle annotation")
        previous_end = end
        rows.append((start, min(end, duration), CLASSES["lung"][2 * int(crackles) + int(wheezes)]))
    if not rows:
        raise ValueError("Empty cycle annotation")
    return rows


def separate_official_overlap(rows):
    """Keep every official test recording; exclude development visits by test patients."""
    test_patients = {r["patient"] for r in rows if r["split"]=="test"}
    excluded = [dict(r,reason="official training recording belongs to a held-out patient")
                for r in rows if r["split"]=="train" and r["patient"] in test_patients]
    retained = [r for r in rows if r["split"]=="test" or r["patient"] not in test_patients]
    return retained, excluded


def prepare_lung(root, inventory):
    assignments = {}
    split_path = root / "ICBHI_challenge_train_test.txt"
    for line in split_path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        recording, part = line.split()
        recording = Path(recording).stem
        if part.lower() not in ("train", "test") or recording in assignments:
            raise ValueError("Unrecognized or duplicated official split entry")
        assignments[recording] = part.lower()
    paths = sorted(root.rglob("*.wav"))
    if {p.stem for p in paths} != set(assignments) or len(paths) != len(assignments):
        raise ValueError("Recording inventory differs from official split")
    groups, hashes = Groups(), {}
    for path in paths:
        patient = path.stem.split("_")[0]
        h = inventory[path.relative_to(root).as_posix()]
        groups.join(patient, hashes.setdefault(h, patient))
    rows = [dict(recording=p.stem, patient=p.stem.split("_")[0], group=groups.find(p.stem.split("_")[0]),
                 split=assignments[p.stem]) for p in paths]
    excluded = []
    official = digest(split_path) == SPLIT_SHA256
    if official:
        rows, excluded = separate_official_overlap(rows)
        if len(excluded)!=13 or len({r["patient"] for r in excluded})!=2:
            raise ValueError("Organizer overlap counts differ from the audited partition")
    validate_disjoint(rows)
    train = [r for r in rows if r["split"] == "train"]
    _, val = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED).split(
        train, groups=[r["group"] for r in train]))
    for i in val:
        train[i]["split"] = "validation"
    examples = defaultdict(list)
    by_recording = {r["recording"]:r for r in rows}
    source_labels = Counter()
    for path in paths:
        samples, rate = load(path)
        cycles = read_cycles(path.with_suffix(".txt"), len(samples) / rate)
        source_labels.update(label for _, _, label in cycles)
        record = by_recording.get(path.stem)
        if record is None:
            continue
        for start, end, label in cycles:
            base = dict(**record, start=start, end=end, label=label)
            try:
                image = image_for("lung", samples[round(start*rate):round(end*rate)], rate)
            except ValueError as err:
                excluded.append(dict(**base, reason=str(err)))
                continue
            examples["lung"].append((base, image))
    if official and source_labels != {"Neither":3642,"Crackles":1864,"Wheezes":886,"Both":506}:
        raise ValueError("Cycle annotation counts differ from the organizer inventory")
    return examples, excluded


def prepare(mode):
    name = "circor" if mode == "heart" else "icbhi"
    root = DATA / name
    provenance = json.loads((DATA / (name + "-integrity.json")).read_text(encoding="utf8"))
    if mode == "heart":
        inventory = verify_circor(root, DATA / "downloads/circor-SHA256SUMS.txt")
        examples, excluded = prepare_heart(root, inventory)
    else:
        if provenance.get("split_sha256") != SPLIT_SHA256 or digest(root/"ICBHI_challenge_train_test.txt") != SPLIT_SHA256:
            raise ValueError("Verify the organizer split before respiratory preparation")
        inventory = provenance["files"]
        actual = {p.relative_to(root).as_posix(): digest(p) for p in root.rglob("*") if p.is_file()}
        if inventory != actual:
            raise ValueError("Respiratory inventory differs from acquisition manifest")
        examples, excluded = prepare_lung(root, inventory)
    for task, values in examples.items():
        work = DATA / "prepared" / task
        work.mkdir(parents=True, exist_ok=True)
        records, images = zip(*values)
        validate_disjoint(records)
        for part in ("train", "validation", "test"):
            labels = {r["label"] for r in records if r["split"] == part}
            if set(CLASSES[task]) != labels:
                raise ValueError(f"{task} {part} is missing classes")
        stats = {part: {"examples": dict(Counter(r["label"] for r in records if r["split"] == part)),
                        "unique_patients": len({r["group"] for r in records if r["split"] == part})}
                 for part in ("train", "validation", "test")}
        np.save(work / "features.npy", np.stack(images), allow_pickle=False)
        (work / "manifest.json").write_text(json.dumps(records), encoding="utf8")
        dataset = dict(task=task, seed=SEED, source=provenance["source"],
                       archive_sha256=provenance["archive_sha256"], splits=stats)
        if task == "lung":
            dataset.update(split_sha256=SPLIT_SHA256, manifest_sha256=digest(work/"manifest.json"),
                           features_sha256=digest(work/"features.npy"), integrity_sha256=digest(DATA/"icbhi-integrity.json"))
        (work / "dataset.json").write_text(json.dumps(dataset, indent=2), encoding="utf8")
        print(task, stats)
    (DATA / (name + "-exclusions.json")).write_text(json.dumps(excluded), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["heart", "lung"])
    prepare(parser.parse_args().mode)
