"""Restartable retrieval from the official publisher, with strict TLS verification."""
import argparse
import hashlib
import json
import os
import re
import shutil
import ssl
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

DATA = Path(".data/ml")
CIRCOR = "https://physionet.org/files/circor-heart-sound/1.0.3/"
HEART_ZIP = "https://physionet.org/content/circor-heart-sound/get-zip/1.0.3/"
ICBHI = "https://bhichallenge.med.auth.gr/sites/default/files/"
LUNG_ZIP = ICBHI + "ICBHI_final_database/ICBHI_final_database.zip"
LUNG_SPLIT = ICBHI + "ICBHI_final_database/ICBHI_challenge_train_test.txt"
CIRCOR_SUMS_HASH = "9724d3f0fc2fb65edfa29fe22ea7a9f3aceda96d5fd94b649ff8e52b53b2e50c"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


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


def unpack(archive, root):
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


def acquire(mode):
    folder = DATA / "downloads"
    folder.mkdir(parents=True, exist_ok=True)
    name, url = ("circor", HEART_ZIP) if mode == "heart" else ("icbhi", LUNG_ZIP)
    archive = folder / (name + ".zip")
    partial = folder / (name + ".zip.part")
    if not archive.exists() and partial.exists() and zipfile.is_zipfile(partial):
        os.replace(partial, archive)
    download(url, archive)
    destination = DATA / name
    unpack(archive, destination)
    if mode == "heart":
        checks = folder / "circor-SHA256SUMS.txt"
        download(CIRCOR + "SHA256SUMS.txt", checks)
        files = verify_circor(destination, checks)
        integrity = "publisher-sha256"
    else:
        download(LUNG_SPLIT, destination / "ICBHI_challenge_train_test.txt")
        files = {f.relative_to(destination).as_posix(): digest(f) for f in destination.rglob("*") if f.is_file()}
        integrity = "zip-crc-and-local-sha256; no publisher hash advertised"
    record = {"source": url, "archive_sha256": digest(archive), "integrity": integrity, "files": files}
    (DATA / (name + "-integrity.json")).write_text(json.dumps(record), encoding="utf8")
    print(f"Verified {len(files)} files ({integrity}) in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["heart", "lung"])
    acquire(parser.parse_args().mode)
