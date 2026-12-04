# Verification record · December 4, 2026
|Area|Status|Executed result|
|---|---|---|
|API, DSP, device, storage and operations|COMPLETE|31 pytest cases passed in 40.05 seconds, including actual local HTTP after server restart, lost ACK, protected media, concurrent requests and restore to a fresh directory. A first pass found a Windows restore path-length error. Short temporary paths corrected it. One dependency deprecation warning concerns the TestClient HTTP transport.|
|Verified cardiac artifact integration|COMPLETE|Included in those 31 cases. A separate virtual-device CLI process replayed verified CirCor audio through the API. The assigned reviewer obtained a result with the installed model digest and the patient received no inference object.|
|Dataset, ML and serialization|COMPLETE for available inputs|14 pytest cases passed. Verified patient groups, site and cycle semantics, corruption handling and local numerical inference. Respiratory fixtures are synthetic. Held-out cardiac evaluation used real data.|
|Frontend|COMPLETE|Production type check and Vite build passed. Eight component tests passed. Two actual headless Edge journeys passed using the local service. Desktop covered capture, waveform, spectrogram, progressing filtered playback, export, repeat request and patient feedback. A 360 px mobile journey covered offline lung capture, reload, reconnect and Bangla.|
|Firmware native logic|COMPLETE|31 C++ assertions passed. See firmware/VERIFICATION.md for toolchain and binary fingerprints.|
|ESP32 builds|COMPLETE|Both hardware and simulation images linked. The Wokwi bootable image was assembled.|
|Mechanical handoff|COMPLETE for preliminary design|Three meshes rendered and passed edge-incidence checks. Physical fit and acoustic performance are untested.|
|Wokwi interactive|NOT TESTED|Local and pending by user instruction. No publication.|
|Physical hardware, end-user accessibility and clinical validation|NOT TESTED|Bench acquisition, power-loss testing, clinical evaluation, native-speaker and human screen-reader acceptance require separate work.|
|Respiratory real-data training|BLOCKED|Official download failed verified TLS. See ml/DATASETS.md.|

## Reproduce
Run the following from the repository root in an environment with loopback access. The live cases create separate disposable data directories. The optional real cardiac check skips when private weights or the prepared corpus are absent. The ML environment and installation instructions are in ml/README.md.

```powershell
.\.venv\Scripts\python -m pytest -q tests
.\.venv-ml\Scripts\python -m pytest -q ml/tests
pnpm --dir frontend run build
pnpm --dir frontend run test
.\scripts\pulse.ps1 start
pnpm --dir frontend run test:e2e
.\.venv\Scripts\python firmware/check_native.py
.\firmware\build.ps1
```

Browser journeys create synthetic exam history in the selected demo instance. Use a separate data root and provide PULSE_BROWSER_URL and PULSE_BROWSER_ACCOUNTS to isolate them. Actual compiler output and JUnit output remain in ignored storage. The committed CI definition can run without private data or GPU training. CI execution on GitHub is pending because the repository remains local.
