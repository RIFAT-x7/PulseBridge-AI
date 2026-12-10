"""Prepare one private, time-aligned held-out replay for the contest demo."""
from collections import defaultdict
import io
import json
from pathlib import Path
import zipfile

from dsp.audio import RATE, analyze, encode, read_pcm, resample
from .features import load
from .inference import predict_cycle


def main():
    prepared = Path(".data/ml/contest-lung-v1/prepared")
    by_recording = defaultdict(list)
    for row in json.loads((prepared/"manifest.json").read_text()):
        if row["split"] == "test" and row["end"] <= 20:
            by_recording[row["recording"]].append(row)
    sites = {"Pl":"posterior-left", "Pr":"posterior-right"}
    with zipfile.ZipFile(".data/ml/downloads/icbhi.zip") as archive:
        for stem, rows in sorted(by_recording.items()):
            site = sites.get(stem.split("_")[2])
            if not site:
                continue
            samples, rate = load(io.BytesIO(archive.read("ICBHI_final_database/"+stem+".wav")))
            if len(samples) < rate * 20:
                continue
            audio = encode(resample(samples[:rate*20], rate))
            pcm = read_pcm(audio, 20)
            session, _ = analyze(pcm, "lung")
            if not session["quality"]["usable"]:
                continue
            for row in rows:
                start, end = row["start"], row["end"]
                cycle = pcm[round(start*RATE):round(end*RATE)]
                assessment, _ = analyze(cycle, "lung")
                if not assessment["quality"]["usable"]:
                    continue
                # Choose by timestamp, placement and quality before inspecting the score.
                selection = dict(row, site=site, duration=20,
                    source_inference=predict_cycle(samples[round(start*rate):round(end*rate)],
                                                   rate, Path(".data/models")),
                    replay_inference=predict_cycle(cycle, RATE, Path(".data/models")))
                out = Path(".runtime/contest-replay")
                out.mkdir(parents=True, exist_ok=True)
                (out/"heldout.wav").write_bytes(audio)
                (out/"selection.json").write_text(json.dumps(selection, indent=2))
                print("Ready in", out, "at", start, "to", end, "seconds", selection["replay_inference"])
                return
    raise ValueError("No quality-eligible posterior replay found")


if __name__ == "__main__":
    main()
