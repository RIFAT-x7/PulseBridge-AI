# PulseBridge AI · December 4, 2026
**0.1.0 local development release — PARTIAL for the V1.0 directive.** The hardware-free demo, including a real cardiac classifier, works on this workstation. See [release report](docs/release.md) and [test evidence](docs/verification.md).

|Checkpoint|State|Evidence|
|---|---|---|
|Application and virtual device|COMPLETE for local demo|35 API/DSP/device tests passed, including real HTTP, offline recovery, client timeout, sensor/storage failures, Windows backup/restore and real cardiac replay. Four schema migrations are installed.|
|Frontend|COMPLETE for automated scope|Production build, 10 component tests and 2 Edge journeys passed. Human accessibility and translation acceptance remain untested.|
|Clean installation|COMPLETE on this host|An isolated export of committed source installed from both lockfiles, built, seeded new accounts, launched and completed both live browser journeys with no private dataset or weights.|
|Cardiac models|COMPLETE for research|10,434 official CirCor files verified. Site CNN and encounter logistic model trained on CPU; saved artifact digests and held-out reports reproduced. Separate CNN checkpoints remain under .data/ml/runs. Fourteen ML tests passed.|
|Respiratory real-data work|BLOCKED|Verified HTTPS to the official archive still returns SEC_E_CERT_EXPIRED. No verified local copy found in the expected import directories. No respiratory weights or real model scores.|
|ESP32 builds and native execution|COMPLETE|Hardware and simulation images linked, 31 native assertions passed, bootable simulation image assembled.|
|Interactive Wokwi / physical validation|NOT TESTED|Keep Wokwi local and pending. Physical construction and patient use are out of scope. The handoff has a BOM, board checks, bench sequence and three rendered CAD meshes.|

## Resume without repeating completed work
1. Keep .data, .runtime and .tools private. Launch the current software with `.\scripts\pulse.ps1 start`. Use the generated patient and reviewer passwords in .runtime/demo/demo-accounts.json.
2. The two cardiac winners are in .data/models/{heart,heart-patient}; the private cohort, split manifests and training checkpoints are in .data/ml. Reuse them. The checked-in aggregate reports are under ml/reports.
3. For the respiratory branch only, supply an authorized corrected ICBHI ZIP at .data/ml/downloads/icbhi.zip and its official split at .data/ml/icbhi/ICBHI_challenge_train_test.txt. Run acquire, prepare, train and evaluate for lung in the ML environment as documented in [dataset provenance](ml/DATASETS.md). Retain patient disjointness and cycle scope. Record real metrics and test the installed result before changing its status.
4. Keep Wokwi execution pending until the user changes scope. Use the native tests and Python device locally. Defer physical power, flash, electrical, acoustic and clinical work.
5. Inspect `git status --short --branch` and `git log --oneline --reverse` before extending the project. The delivered source and acceptance evidence are local.

## Environment
On resumption, a Codex runtime update had removed the CPython installation referenced by the four project-local virtual environments. Standard CPython was still 3.12.16. Repairing each environment with the current interpreter's `-m venv --upgrade --without-pip` preserved its installed packages. All four passed `pip check`, including the CPU-only ML environment. Cardiac weights and firmware images were preserved.

The final clean-copy rehearsal used schema 4 with two successful Edge journeys; its database confirms both examinations reported unavailable model weights as intended. Harvard Dataverse V1 was identified as a secondary ICBHI deposit. The guest download requires the owner's agreement and the separate split source still needs validation. See ml/DATASETS.md before continuing acquisition.

Windows with standard CPython 3.12.16 in the project virtual environments, Node 24.22.3, pnpm 11.25.0, Git 2.55.0, g++ and a project-local PlatformIO installation. The MSYS2 Python on PATH lacks pip. The 8 GiB RTX 2060-series card was visible to the driver but the installed PyTorch 2.8.0 build was CPU-only. No CUDA inference or training is claimed.
