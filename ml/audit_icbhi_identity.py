"""Replay the disputed ICBHI identifier comparison against archived organizer metadata."""
import argparse
from collections import Counter
import gzip
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path, PurePosixPath
import wave
import zipfile

from .acquire import DATA, DATAVERSE_MD5, DATAVERSE_SIZE, SPLIT_SHA256, parse_lung_split


SNAPSHOTS = {
    "split": SPLIT_SHA256,
    "corrections": "03858b6215b772ee4ab4de6902e11afe02d18230d74921c7ad0453b50121198e",
    "listing": "1022910d512f3f570b7017561cc1268ba7a3ad3869aaa86e3c92c8dba5390d56",
    "events": "d13b5efdcf36635e09731607664f3eea4185b25b2606a742d01be398829d15e5",
}


def snapshot(root, key):
    data = (root / f"icbhi-creator-{key}.bin").read_bytes()
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    if hashlib.sha256(data).hexdigest() != SNAPSHOTS[key]:
        raise ValueError(f"Unexpected organizer snapshot for {key}")
    return data


class FileListing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.names = set()

    def handle_data(self, data):
        name = data.strip()
        if name.endswith((".wav", ".txt")):
            self.names.add(name)


def pcm_digest(bundle, name):
    with bundle.open(name) as stream, wave.open(stream) as audio:
        samples = audio.readframes(audio.getnframes())
        if len(samples) != audio.getnframes() * audio.getnchannels() * audio.getsampwidth():
            raise ValueError("Incomplete PCM frames")
        return hashlib.sha256(samples).digest()


def compare_events(cycles, details):
    flags = [set() for _ in cycles]
    contained = 0
    for start, end, kind in details:
        matches = [i for i, (lo, hi, _, _) in enumerate(cycles)
                   if float(lo) <= float(start) < float(end) <= float(hi)]
        if len(matches) == 1:
            contained += 1
            flags[matches[0]].add(kind)
    expected = [{kind for value, kind in zip(row[2:], ("crackle", "wheeze")) if value == "1"}
                for row in cycles]
    return dict(events=len(details), cycles=len(cycles), uniquely_contained=contained,
                all_cycle_flags_reproduced=(flags == expected and contained == len(details)))


def audit(root):
    split = snapshot(root, "split")
    if split != (DATA / "icbhi/ICBHI_challenge_train_test.txt").read_bytes():
        raise ValueError("Local split differs from organizer snapshot")
    assignments = parse_lung_split(split.decode())
    listing = FileListing()
    listing.feed(snapshot(root, "listing").decode())
    corrections = snapshot(root, "corrections")
    archive = DATA / "downloads/icbhi.zip"
    md5, sha256 = hashlib.md5(), hashlib.sha256()
    with archive.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            md5.update(chunk)
            sha256.update(chunk)
    if archive.stat().st_size != DATAVERSE_SIZE or md5.hexdigest() != DATAVERSE_MD5:
        raise ValueError("Archive differs from Harvard V1")
    with zipfile.ZipFile(archive) as bundle:
        members = {i.filename for i in bundle.infolist() if not i.is_dir()}
        wavs = {PurePosixPath(n).stem: n for n in members if n.endswith(".wav")}
        archive_only, = wavs.keys() - assignments.keys()
        split_only, = assignments.keys() - wavs.keys()
        prefix = archive_only.rsplit("_", 1)[0]
        def prefix_matches(names):
            return sum(n.rsplit("_", 1)[0] == prefix for n in names)

        patient = archive_only.split("_")[0]
        tests = {n for n, part in assignments.items() if part == "test"}
        train = assignments.keys() - tests
        test_patients = {n.split("_")[0] for n in tests}
        train_patients = {n.split("_")[0] for n in train}
        archive_wav = PurePosixPath(wavs[archive_only])
        bundled_list = bundle.read(str(archive_wav.with_name("filename_differences.txt")))
        cycles = bundle.read(str(archive_wav.with_suffix(".txt"))).decode().splitlines()
        with zipfile.ZipFile(io.BytesIO(snapshot(root, "events"))) as events:
            event_rows = events.read(f"events/{split_only}_events.txt").decode().splitlines()
        disputed_pcm = pcm_digest(bundle, str(archive_wav))
        same_pcm = sum(pcm_digest(bundle, wavs[n]) == disputed_pcm for n in tests)
        listed_wavs = {s[:-4] for s in listing.names if s.endswith(".wav")}
        return dict(
            archive_bytes=archive.stat().st_size, md5=md5.hexdigest(), sha256=sha256.hexdigest(),
            file_entries=len(members), exact_split_matches=len(wavs.keys() & assignments.keys()),
            wav_annotation_pairs=sum(str(PurePosixPath(n).with_suffix(".txt")) in members for n in wavs.values()),
            archive_equipment=archive_only.rsplit("_", 1)[1], split_equipment=split_only.rsplit("_", 1)[1],
            same_four_fields=prefix == split_only.rsplit("_", 1)[0],
            prefix_occurrences=[prefix_matches(wavs), prefix_matches(assignments)],
            archive_pair_in_listing=all(archive_only + ext in listing.names for ext in (".wav", ".txt")),
            split_stem_in_listing=split_only in listed_wavs, listing_zip_exact_matches=len(listed_wavs & wavs.keys()),
            correction_rows=len(corrections.splitlines()), identical_correction_file=corrections == bundled_list,
            disputed_prefix_in_corrections=prefix.encode() in corrections,
            event_comparison=compare_events([r.split() for r in cycles], [r.split() for r in event_rows]),
            split_recordings=dict(Counter(assignments.values())), disputed_split=assignments[split_only],
            overlapping_patient_codes=len(test_patients & train_patients), test_patients=len(test_patients),
            development_patients=len(train_patients - test_patients),
            overlapping_train_recordings=sum(n.split("_")[0] in test_patients for n in train),
            disputed_patient_in_test=patient in test_patients, disputed_pcm_matches_in_test=same_pcm,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshots", type=Path, default=Path(".runtime"))
    print(json.dumps(audit(parser.parse_args().snapshots), indent=2))
