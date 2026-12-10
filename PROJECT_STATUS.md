# PulseBridge AI · December 10, 2026

**Hult Prize software milestone — COMPLETE. Physical capture — NOT TESTED.** The opt-in contest dataset produced a deployed four-class respiratory CNN. It abstained on all 2,755 eligible held-out examples at the frozen 0.60 threshold. Edge verified that a reviewer can mark a real replay cycle and retrieve its stored score and abstention after reload. The ESP32-S3 hardware target compiled with a USB microphone probe. Next, connect the board and INMP441 and capture a fixture sound. The original official-import gate still applies. [Contest model card](ml/MODEL_CARDS.md#hult-prize-respiratory-cycle-model) · [Bench instructions](firmware/CONTEST_BENCH.md)

## December 8 release checkpoint
**0.1.0 local development release — PARTIAL for the V1.0 directive.** The hardware-free demo, including a real cardiac classifier, works on this workstation. See [release report](docs/release.md) and [test evidence](docs/verification.md).

|Checkpoint|State|Evidence|
|---|---|---|
|Application and virtual device|COMPLETE for local demo|39 synthetic service, device and DSP cases passed on December 8. Separate device CLI processes captured and synchronized a queued recording after a lost acknowledgment. Release-profile checks covered provisioning, cookie flags and private responses. The earlier 38-case run included real cardiac replay and the historical schema migration was checked separately.|
|Frontend|COMPLETE for the tested keyboard and Narrator sign-in flow|Production build, 11 component tests and 3 Edge journeys passed December 6. Both existing workflows passed. The new journey recovered from invalid credentials using the keyboard after a language change. Windows Narrator Speech Recap showed the complete alert in both languages. Human accessibility and translation acceptance remain NOT TESTED.|
|Human testing package|COMPLETE for preparation, human results NOT TESTED|The ten-case walkthrough and blank record cover both roles. The December 8 Edge rehearsal exercised the disposable capture failure, recovery, Bangla feedback, history and shutdown. A separate run of the three existing journeys passed. [Start the human walkthrough](docs/human-acceptance.md)|
|Clean installation|COMPLETE on this host on December 5|A fresh export of 2b159c6 installed both locks from local caches and built the UI. Both Edge journeys passed without datasets or weights. Its schema-6 database had two examinations and one marked cycle with the expected unavailable model state.|
|Cardiac models|COMPLETE for research|10,434 extracted files and the archive matched their recorded checksums. All six tensors of each saved CNN checkpoint matched its candidate export. Both frozen winners reproduced every held-out report field. Seventeen ML tests passed.|
|Respiratory real-data work|PARTIAL for verification. Extraction and training BLOCKED|The pinned archive has 920 pairs and 6,898 cycles. The organizer index and split disagree on one equipment suffix. Nine organizer events reproduce all eleven cycle labels under the other name. The importer stops before extraction. The private input directory contains only the split. [Evidence and resolution options](ml/DATASETS.md)|
|ESP32 builds and native execution|COMPLETE|Both targets linked and the full simulation image was assembled. 39 native checks passed. The optional trace now follows the acknowledged WAV and is visible to the assigned reviewer. Its transport was tested with synthetic bytes against the API.|
|Interactive Wokwi / physical validation|NOT TESTED|Keep Wokwi local and pending. Physical construction and patient use are out of scope. The handoff has a BOM, board checks, bench sequence and three rendered CAD meshes.|

## Resume without repeating completed work

The acceptance preparation continued from clean local commit `b373fe0`, which includes `14a2540` (import validation) and `33c48dd` (bilingual sign-in). The next milestone belongs to the testers. Run A1–A10 with a Bangla speaker and a screen-reader user, score both dimensions and record defects and retests in the private results copy. Hosted CI and interactive Wokwi are pending. [Walkthrough](docs/human-acceptance.md) · [Blank record](docs/human-acceptance-record.md)

1. Keep .data, .runtime and .tools private. Launch the current software with `.\scripts\pulse.ps1 start`. Use the generated patient and reviewer passwords in .runtime/demo/demo-accounts.json.
2. The two cardiac winners are in .data/models/{heart,heart-patient}; the private cohort, split manifests and training checkpoints are in .data/ml. Reuse them. The checked-in aggregate reports are under ml/reports.
3. The existing ZIP is `C:\Projects\PulseBridge-AI\.data\ml\downloads\icbhi.zip`. Keep it in place. Reconcile the single outstanding equipment-suffix difference with creator provenance before extraction or training. Then confirm complete recording coverage and content-group isolation, preserving all 381 test recordings and excluding the 13 train-side recordings from overlapping patients. [Dataset provenance and commands](ml/DATASETS.md)
4. Interactive Wokwi requires provisioned offline tooling for a private local run. This host currently lacks the extension. Native logic and loopback transport are verified independently. Physical work is outside the milestone. [Wokwi prerequisites](firmware/README.md#wokwi)
5. Inspect `git status --short --branch` and `git log --oneline --reverse` before extending the project. The delivered source and acceptance evidence are local.

## Environment
The service environment used for the December 8 rehearsal runs standard CPython 3.12.14. Its previous base path had expired. An in-place `venv --upgrade --without-pip` restored the service interpreter and `pip check` passed. Both installed cardiac winners still match their respective model manifests and both saved CNN checkpoints are present.

On December 6 another runtime replacement invalidated the base interpreter path in the service and ML environments. Both were repaired in place with the matching CPython 3.12.16 and `venv --upgrade --without-pip`. Both passed `pip check`. Both installed cardiac winners matched their manifest SHA-256 and both saved CNN checkpoints were present.

On December 5 a Codex runtime update had removed the CPython installation referenced by four project-local virtual environments. Repairing each with the then-current interpreter preserved its installed packages. All four passed `pip check` at that checkpoint.

The December 4 clean-copy rehearsal used schema 4 with two successful Edge journeys. The December 5 migration rehearsal used a private copy of that database. All four existing Python environments passed dependency checks.

The earlier workstation inventory recorded standard CPython 3.12.16, Node 24.22.3, pnpm 11.25.0, Git 2.55.0, g++ and project-local PlatformIO. The MSYS2 Python on PATH lacked pip. The 8 GiB RTX 2060-series card was visible to the driver and the installed PyTorch 2.8.0 build was CPU-only.
