# PulseBridge AI
A bilingual research prototype for recording, transferring and reviewing heart and lung sounds. A virtual stethoscope persists a WAV and sends it to an assigned examination. A reviewer can play original and filtered audio, inspect signal quality, view protected experimental results and return feedback. All runtime processing stays on the local workstation.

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

Use synthetic identities and authorized research recordings. The cardiac site model has local research evaluation. A fresh install without private weights shows an unavailable model state. Real respiratory training awaits a verified authorized dataset. Physical integration and clinical validation are deferred. Seek immediate emergency care for urgent symptoms.

|Task|Documentation|
|---|---|
|Give the demo, use an independent device, back up or restore|[User manual](docs/user-manual.md)|
|Understand the implementation|[Architecture](docs/architecture.md), [API](docs/api.md), [database](docs/database.md), [DSP](docs/signals.md), [security](docs/security.md)|
|Acquire authorized data, train or inspect metrics|[ML guide](ml/README.md), [dataset provenance](ml/DATASETS.md), [model cards](ml/MODEL_CARDS.md)|
|Use the frontend or prepare hardware|[Frontend](frontend/README.md), [firmware](firmware/README.md), [physical handoff and BOM](firmware/HARDWARE.md)|
|Assess readiness and reproduce checks|[Release report](docs/release.md), [verification](docs/verification.md), [firmware evidence](firmware/VERIFICATION.md), [troubleshooting](docs/troubleshooting.md)|

The supported demo uses a loopback development profile. The stricter release profile requires a trusted HTTPS endpoint, secure cookies and explicitly provisioned accounts. [Licensing guidance](LICENSE.md)
