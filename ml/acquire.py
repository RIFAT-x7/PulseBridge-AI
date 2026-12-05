"""Restartable retrieval from the official publisher, with strict TLS verification."""
import argparse
import hashlib
import json
import os
import re
import shutil
import ssl
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

DATA = Path(".data/ml")
CIRCOR = "https://physionet.org/files/circor-heart-sound/1.0.3/"
HEART_ZIP = "https://physionet.org/content/circor-heart-sound/get-zip/1.0.3/"
ICBHI = "https://bhichallenge.med.auth.gr/sites/default/files/"
LUNG_ZIP = ICBHI + "ICBHI_final_database/ICBHI_final_database.zip"
LUNG_SPLIT = ICBHI + "ICBHI_final_database/ICBHI_challenge_train_test.txt"
SPLIT_SHA256 = "5afa11096c3988d8aaefa5164c053c873f718e730fbb286d482f516b01f05c52"
DATAVERSE_DOI = "10.7910/DVN/HT6PKI"
DATAVERSE_SIZE = 1978998275
DATAVERSE_MD5 = "f6a5d0ea40bbcd25e17754f9d5ddae48"
CIRCOR_SUMS_HASH = "9724d3f0fc2fb65edfa29fe22ea7a9f3aceda96d5fd94b649ff8e52b53b2e50c"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def parse_lung_split(text):
    assignments = {}
    for line in text.splitlines():
        if line.strip():
            recording, part = line.split()
            stem = PurePosixPath(recording).stem
            if part.lower() not in ("train", "test") or stem in assignments:
                raise ValueError("Unrecognized or duplicated official split entry")
            assignments[stem] = part.lower()
    if not assignments:
        raise ValueError("Empty respiratory split")
    return assignments


def preflight_lung_import(archive, split):
    """Check the pinned split, exact WAV stems and companion paths before unpacking."""
    with zipfile.ZipFile(archive) as bundle:
        files = [PurePosixPath(i.filename) for i in bundle.infolist() if not i.is_dir()]
        if len(files) != len(set(files)):
            raise ValueError("Duplicated respiratory archive member")
        names = set(files)
        bundled = PurePosixPath(split.name)
        if bundled in names:
            split_bytes = bundle.read(str(bundled))
            split_source = "bundled, matched organizer snapshot"
            if hashlib.sha256(split_bytes).hexdigest() != SPLIT_SHA256:
                raise ValueError("Archive split disagrees with the separate organizer split")
        if split.exists() or bundled not in names:
            split_source = "locally supplied, matched organizer snapshot"
            if not split.exists():
                split.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=split.parent) as directory:
                    candidate = Path(directory) / split.name
                    download(LUNG_SPLIT, candidate)
                    if digest(candidate) != SPLIT_SHA256:
                        raise ValueError("Downloaded split differs from the verified organizer snapshot")
                    os.replace(candidate, split)
                split_source = LUNG_SPLIT
            split_bytes = split.read_bytes()
        if hashlib.sha256(split_bytes).hexdigest() != SPLIT_SHA256:
            raise ValueError("Existing split differs from the verified organizer snapshot; reconcile before import")
        assignments = parse_lung_split(split_bytes.decode("utf-8-sig"))
        wavs = [p for p in files if p.suffix.lower() == ".wav"]
        stems = {p.stem for p in wavs}
        if len(wavs) != len(stems) or stems != assignments.keys():
            raise ValueError(f"Recording inventory differs from official split before extraction "
                             f"({len(stems - assignments.keys())} archive-only, "
                             f"{len(assignments.keys() - stems)} split-only, "
                             f"{len(wavs) - len(stems)} duplicate stems)")
        if any(p.with_suffix(".txt") not in names for p in wavs):
            raise ValueError("Missing sibling cycle annotation before extraction")
        return split_source


def download(url, path):
    if path.is_file():
        return
    partial = path.with_suffix(path.suffix + ".part")
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    request = urllib.request.Request(url, headers=headers)
    # A completed partial is verified and adopted by acquire() before getting here.
    with urllib.request.urlopen(request, context=ssl.create_default_context(), timeout=90) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Secure download requires HTTPS")
        append = offset > 0 and response.status == 206
        if append and not response.headers.get("Content-Range", "").startswith(f"bytes {offset}-"):
            raise ValueError("Publisher returned a different byte range")
        start = offset if append else 0
        with partial.open("ab" if append else "wb") as target:
            shutil.copyfileobj(response, target, 1024 * 1024)
        size = response.headers.get("Content-Length")
        if size and partial.stat().st_size != start + int(size):
            raise ValueError("Incomplete download, rerun to resume")
    os.replace(partial, path)


def unpack(archive, root, *, external_split=None):
    root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            name = PurePosixPath(info.filename)
            if (name.is_absolute() or ".." in name.parts or "\\" in str(name)
                    or ":" in str(name) or info.file_size > 128 * 1024**2):
                raise ValueError("Unexpected archive entry")
            if info.is_dir():
                continue
            target = root.joinpath(*name.parts)
            if external_split is not None and target.resolve() == external_split.resolve():
                with bundle.open(info) as src:
                    if hashlib.file_digest(src,"sha256").hexdigest() != SPLIT_SHA256:
                        raise ValueError("Archive split disagrees with the separate organizer split")
                if external_split.exists():
                    continue
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = target.with_suffix(target.suffix + ".part")
            with bundle.open(info) as src, temp.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            os.replace(temp, target)


def verify_circor(root, sums):
    root = root.resolve()
    if digest(sums) != CIRCOR_SUMS_HASH:
        raise ValueError("Publisher checksum inventory differs from verified CirCor 1.0.3")
    subjects = list(root.rglob("training_data.csv"))
    if len(subjects) != 1:
        raise ValueError("Expected one CirCor directory with training_data.csv")
    base = subjects[0].parent
    verified = {}
    for line in sums.read_text(encoding="utf8").splitlines():
        checksum, relative = line.split(maxsplit=1)
        relative = relative.lstrip("*")
        path = (base / relative).resolve()
        if not path.is_relative_to(base.resolve()) or not re.fullmatch(r"[0-9a-f]{64}", checksum):
            raise ValueError("Unexpected publisher manifest entry")
        if digest(path) != checksum:
            raise ValueError(f"Checksum mismatch for {relative}")
        verified[path.relative_to(root).as_posix()] = checksum
    files = {f.relative_to(root).as_posix() for f in base.rglob("*") if f.is_file() and f.name != "SHA256SUMS.txt"}
    if files != set(verified):
        raise ValueError("Extracted dataset differs from publisher inventory")
    return verified


def acquire(mode, archive_origin=None, split_origin=None):
    folder = DATA / "downloads"
    folder.mkdir(parents=True, exist_ok=True)
    name, url = ("circor", HEART_ZIP) if mode == "heart" else ("icbhi", LUNG_ZIP)
    archive = folder / (name + ".zip")
    previous = DATA / (name + "-integrity.json")
    saved = json.loads(previous.read_text(encoding="utf8")) if previous.is_file() else {}
    partial = folder / (name + ".zip.part")
    if mode == "heart" and not archive.exists() and partial.exists() and zipfile.is_zipfile(partial):
        os.replace(partial, archive)
    local_archive = archive.is_file()
    if archive_origin and not local_archive:
        raise ValueError("Place the authorized local archive before specifying its origin")
    download(url, archive)
    archive_hash = digest(archive)
    origin = url
    destination = DATA / name
    split = destination / "ICBHI_challenge_train_test.txt"
    if mode == "lung":
        receipt_path = folder / "icbhi-origin.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf8")) if receipt_path.is_file() else saved
        if local_archive:
            if not archive_origin and receipt.get("archive_sha256") == archive_hash:
                archive_origin = receipt.get("source")
            if not archive_origin:
                raise ValueError("Specify --archive-origin with the actual source of this local archive")
            origin = archive_origin
        if DATAVERSE_DOI.lower() in origin.lower() or "dataverse.harvard.edu" in origin.lower():
            if archive.stat().st_size != DATAVERSE_SIZE:
                raise ValueError("Archive size differs from Harvard Dataverse V1")
            with archive.open("rb") as stream:
                if hashlib.file_digest(stream,"md5").hexdigest() != DATAVERSE_MD5:
                    raise ValueError("Archive checksum differs from Harvard Dataverse V1")
        verified_split_source = preflight_lung_import(archive, split)
        tmp = receipt_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"source":origin,"archive_sha256":archive_hash}),encoding="utf8")
        os.replace(tmp,receipt_path)
    unpack(archive, destination, external_split=split if mode=="lung" else None)
    if mode == "heart":
        checks = folder / "circor-SHA256SUMS.txt"
        download(CIRCOR + "SHA256SUMS.txt", checks)
        files = verify_circor(destination, checks)
        integrity = "publisher-sha256"
    else:
        split_hash = digest(split)
        if split_hash != SPLIT_SHA256:
            raise ValueError("Split bytes differ from the verified organizer snapshot; reconcile before training")
        if not split_origin:
            split_origin = saved.get("split_source") if saved.get("split_sha256")==split_hash else None
        split_origin = split_origin or verified_split_source
        with zipfile.ZipFile(archive) as bundle:
            members = {PurePosixPath(i.filename).as_posix() for i in bundle.infolist() if not i.is_dir()}
        files = {f.relative_to(destination).as_posix(): digest(f) for f in destination.rglob("*") if f.is_file()}
        if set(files) != members | {split.name}:
            raise ValueError("Respiratory import directory contains files outside this archive and split")
        integrity = "zip-crc-and-local-sha256; no publisher hash advertised"
    record = {"source": origin, "archive_sha256": archive_hash, "integrity": integrity, "files": files}
    if mode == "lung":
        record.update(split_source=split_origin,split_sha256=split_hash,original_dataset=ICBHI)
    tmp = previous.with_suffix(".tmp")
    tmp.write_text(json.dumps(record), encoding="utf8")
    os.replace(tmp, previous)
    print(f"Verified {len(files)} files ({integrity}) in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["heart", "lung"])
    parser.add_argument("--archive-origin", help="Actual source of an authorized, locally supplied ICBHI archive")
    parser.add_argument("--split-origin", help="Actual source of the verified ICBHI split")
    args = parser.parse_args()
    acquire(args.mode,args.archive_origin,args.split_origin)
