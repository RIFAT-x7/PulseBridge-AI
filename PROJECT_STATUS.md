# PulseBridge AI · December 5, 2026
**0.1.0 local development release — PARTIAL for the V1.0 directive.** The hardware-free demo, including a real cardiac classifier, works on this workstation. See [release report](docs/release.md) and [test evidence](docs/verification.md).

|Checkpoint|State|Evidence|
|---|---|---|
|Application and virtual device|COMPLETE for local demo|38 API/DSP/device tests passed. A copy of the previous clean-install database migrated from schema 4 to 6, preserving every examination, recording, analysis and review. New coverage includes reviewer-marked cycles and optional infrared uploads.|
|Frontend|COMPLETE for automated scope|Production build, 11 component tests and 2 Edge journeys passed. The mobile journey marked a lung cycle and verified it persisted after reload. Human accessibility and translation acceptance remain NOT TESTED.|
|Clean installation|COMPLETE on this host on December 5|A fresh export of 2b159c6 installed both locks from local caches and built the UI. Both Edge journeys passed without datasets or weights. Its schema-6 database had two examinations and one marked cycle with the expected unavailable model state.|
|Cardiac models|COMPLETE for research|10,434 extracted files and the archive matched their recorded checksums. All six tensors of each saved CNN checkpoint matched its candidate export. Both frozen winners reproduced every held-out report field. Seventeen ML tests passed.|
|Respiratory real-data work|PARTIAL for input verification. Extraction and training BLOCKED|The complete Harvard V1 ZIP is at the canonical path. Size, V1 MD5, ZIP CRCs, all 920 WAV/annotation pairs and all 6,898 cycle flags and intervals checked in place. One development recording differs from the pinned split in its equipment suffix. The archive's correction list accounts for 91 names and omits this pair. There are no identical PCM signals across the matched retained development/test records. Full recording-to-split reconciliation remains open.|
|ESP32 builds and native execution|COMPLETE|Both targets linked and the full simulation image was assembled. 39 native checks passed. The optional trace now follows the acknowledged WAV and is visible to the assigned reviewer. Its transport was tested with synthetic bytes against the API.|
|Interactive Wokwi / physical validation|NOT TESTED|Keep Wokwi local and pending. Physical construction and patient use are out of scope. The handoff has a BOM, board checks, bench sequence and three rendered CAD meshes.|

## Resume without repeating completed work
1. Keep .data, .runtime and .tools private. Launch the current software with `.\scripts\pulse.ps1 start`. Use the generated patient and reviewer passwords in .runtime/demo/demo-accounts.json.
2. The two cardiac winners are in .data/models/{heart,heart-patient}; the private cohort, split manifests and training checkpoints are in .data/ml. Reuse them. The checked-in aggregate reports are under ml/reports.
3. The existing ZIP is `C:\Projects\PulseBridge-AI\.data\ml\downloads\icbhi.zip`. Keep it in place. Reconcile the single outstanding equipment-suffix difference with creator provenance before extraction or training. Then confirm complete recording coverage and content-group isolation, preserving all 381 test recordings and excluding the 13 train-side recordings from overlapping patients. [Dataset provenance and commands](ml/DATASETS.md)
4. Keep Wokwi execution pending until the user changes scope. Use the native tests and Python device locally. Defer physical power, flash, electrical, acoustic and clinical work.
5. Inspect `git status --short --branch` and `git log --oneline --reverse` before extending the project. The delivered source and acceptance evidence are local.

## Environment
On resumption, a Codex runtime update had removed the CPython installation referenced by the four project-local virtual environments. Standard CPython was still 3.12.16. Repairing each environment with the current interpreter's `-m venv --upgrade --without-pip` preserved its installed packages. All four passed `pip check`, including the CPU-only ML environment. Cardiac weights and firmware images were preserved.

The December 4 clean-copy rehearsal used schema 4 with two successful Edge journeys. The December 5 migration rehearsal used a private copy of that database. All four existing Python environments passed dependency checks.

Windows with standard CPython 3.12.16 in the project virtual environments, Node 24.22.3, pnpm 11.25.0, Git 2.55.0, g++ and a project-local PlatformIO installation. The MSYS2 Python on PATH lacks pip. The 8 GiB RTX 2060-series card was visible to the driver but the installed PyTorch 2.8.0 build was CPU-only. No CUDA inference or training is claimed.
