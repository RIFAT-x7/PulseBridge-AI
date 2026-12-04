# PulseBridge AI · December 5, 2026
**0.1.0 local development release — PARTIAL for the V1.0 directive.** The hardware-free demo, including a real cardiac classifier, works on this workstation. See [release report](docs/release.md) and [test evidence](docs/verification.md).

|Checkpoint|State|Evidence|
|---|---|---|
|Application and virtual device|COMPLETE for local demo|38 API/DSP/device tests passed. A copy of the previous clean-install database migrated from schema 4 to 6, preserving every examination, recording, analysis and review. New coverage includes reviewer-marked cycles and optional infrared uploads.|
|Frontend|COMPLETE for automated scope|Production build, 11 component tests and 2 Edge journeys passed. The mobile journey marked a lung cycle and verified it persisted after reload. Human accessibility and translation acceptance remain NOT TESTED.|
|Clean installation|COMPLETE on this host on December 4|The earlier locked clean installation passed both browser journeys without private weights. The December 5 suites used existing dependencies, a fresh synthetic database and the current source.|
|Cardiac models|COMPLETE for research|10,434 extracted files and the archive matched their recorded checksums. All six tensors of each saved CNN checkpoint matched its candidate export. Both frozen winners reproduced every held-out report field. Seventeen ML tests passed.|
|Respiratory real-data work|BLOCKED on complete ZIP|The owner will obtain the Harvard V1 archive through its official file page. Only a 61,362,587-byte partial ZIP was present. The archived organizer split passes its pinned SHA-256. Removing 13 overlapping training recordings leaves 526 development and 381 test recordings across disjoint patient IDs. Real audio, corrected names, WAV/annotation pairing, duplicate-content groups and lung model performance still need verification.|
|ESP32 builds and native execution|COMPLETE|Both targets linked and the full simulation image was assembled. 39 native checks passed. The optional trace now follows the acknowledged WAV and is visible to the assigned reviewer. Its transport was tested with synthetic bytes against the API.|
|Interactive Wokwi / physical validation|NOT TESTED|Keep Wokwi local and pending. Physical construction and patient use are out of scope. The handoff has a BOM, board checks, bench sequence and three rendered CAD meshes.|

## Resume without repeating completed work
1. Keep .data, .runtime and .tools private. Launch the current software with `.\scripts\pulse.ps1 start`. Use the generated patient and reviewer passwords in .runtime/demo/demo-accounts.json.
2. The two cardiac winners are in .data/models/{heart,heart-patient}; the private cohort, split manifests and training checkpoints are in .data/ml. Reuse them. The checked-in aggregate reports are under ml/reports.
3. Once the owner confirms the Harvard ZIP at `.data/ml/downloads/icbhi.zip`, use the local import command in the dataset guide with the actual archive and split sources. Verify the V1 size and MD5, file inventory, correction, source annotations and disjoint groups before lung training. Evaluate and audit the selected artifact, then run a protected reviewer replay. [Dataset provenance and commands](ml/DATASETS.md)
4. Keep Wokwi execution pending until the user changes scope. Use the native tests and Python device locally. Defer physical power, flash, electrical, acoustic and clinical work.
5. Inspect `git status --short --branch` and `git log --oneline --reverse` before extending the project. The delivered source and acceptance evidence are local.

## Environment
On resumption, a Codex runtime update had removed the CPython installation referenced by the four project-local virtual environments. Standard CPython was still 3.12.16. Repairing each environment with the current interpreter's `-m venv --upgrade --without-pip` preserved its installed packages. All four passed `pip check`, including the CPU-only ML environment. Cardiac weights and firmware images were preserved.

The December 4 clean-copy rehearsal used schema 4 with two successful Edge journeys. The December 5 migration rehearsal used a private copy of that database. All four existing Python environments passed dependency checks.

Windows with standard CPython 3.12.16 in the project virtual environments, Node 24.22.3, pnpm 11.25.0, Git 2.55.0, g++ and a project-local PlatformIO installation. The MSYS2 Python on PATH lacks pip. The 8 GiB RTX 2060-series card was visible to the driver but the installed PyTorch 2.8.0 build was CPU-only. No CUDA inference or training is claimed.
