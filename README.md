# PulseBridge AI
A bilingual Hult Prize research prototype for recording, transferring and reviewing heart and lung sounds. A virtual stethoscope persists a WAV and sends it to an assigned examination. A reviewer can play original and filtered audio, inspect signal quality, view protected experimental results and return feedback. The development demo runs on a local workstation.

## How the project fits together

|Directory|Responsibility|
|---|---|
|`frontend/`|React and TypeScript patient and reviewer workspaces, built with Vite|
|`backend/`|FastAPI service, role and consent checks, device upload, SQLite migrations and durable analysis jobs|
|`dsp/`, `ml/`|Audio validation and signal quality, feature extraction, research training and local NumPy inference|
|`simulator/`|Synthetic capture, local WAV queue and authenticated replay and upload|
|`firmware/`, `cad/`|ESP32-S3 firmware, bench wiring guidance and printable acoustic enclosure designs|
|`scripts/`, `tests/`, `docs/`|Local lifecycle commands, focused verification and development handoff|

The physical design pairs an ESP32-S3 N16R8 with an INMP441 I²S microphone and a 3.3 V SPI microSD breakout. The firmware records mono 16 kHz PCM16 WAV, queues to a FAT card and uses the existing authenticated private HTTPS upload path. The hardware firmware builds. Physical capture and Wi-Fi transfer are pending. [Hardware bring-up](docs/HARDWARE_BRINGUP.md)

## Run on Windows
From the repository root, use 64-bit CPython 3.12, Node 24 and pnpm 11.25.0. If Python on PATH is an MSYS2 interpreter, set PULSE_PYTHON to the absolute path of standard CPython 3.12.

```powershell
.\scripts\pulse.ps1 setup
.\scripts\pulse.ps1 start
```

Open [PulseBridge locally](http://127.0.0.1:8765). Sign in as **patient** or **reviewer** with the randomly generated passwords in `.runtime/demo/demo-accounts.json`. Keep that file and the device keys private. Subsequent launches need only the start command. Stop with `.\scripts\pulse.ps1 stop`. The [API specification](http://127.0.0.1:8765/openapi.json) and [health endpoint](http://127.0.0.1:8765/api/v1/health) are available on the same origin.

For the friends-and-facilitator acceptance session, use the disposable local instance and generated patient and reviewer accounts described in the [ten-case human walkthrough](docs/human-acceptance.md). Copy the [blank results form](docs/human-acceptance-record.md) into that instance before testing.

## Linux and WSL commands
```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r config/requirements.lock
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend run build
python -m scripts.manage start
python -m scripts.manage stop
```

Use synthetic identities and authorized research recordings. The cardiac site and contest respiratory models have local research evaluations. Respiratory inference scores reviewer-marked cycles and can abstain. A fresh checkout can run the software demo and shows an unavailable model state until compatible private weights are installed. This prototype is for research demonstrations. Its acoustic results have no validated clinical use.

|Task|Documentation|
|---|---|
|Give the demo, use an independent device, back up or restore|[User manual](docs/user-manual.md)|
|Understand the implementation|[Architecture](docs/architecture.md), [API](docs/api.md), [database](docs/database.md), [DSP](docs/signals.md), [security](docs/security.md)|
|Acquire authorized data, train or inspect metrics|[ML guide](ml/README.md), [dataset provenance](ml/DATASETS.md), [model cards](ml/MODEL_CARDS.md)|
|Use the frontend or prepare hardware|[Frontend](frontend/README.md), [firmware](firmware/README.md), [physical handoff and BOM](firmware/HARDWARE.md)|
|Resume development|[Project status](docs/PROJECT_STATUS.md), [development log](docs/DEVELOPMENT_LOG.md)|
|Assess readiness and reproduce checks|[Release report](docs/release.md), [verification](docs/verification.md), [firmware evidence](firmware/VERIFICATION.md), [troubleshooting](docs/troubleshooting.md)|

The supported demo uses a loopback development profile. The stricter release profile requires a trusted HTTPS endpoint, secure cookies and explicitly provisioned accounts. [Licensing guidance](LICENSE.md)
