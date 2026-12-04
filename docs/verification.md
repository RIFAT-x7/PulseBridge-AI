# Verification record · December 4, 2026
|Area|Status|Executed result|
|---|---|---|
|API, DSP, device, storage and operations|COMPLETE|35 pytest cases passed in the combined local run. These cover real HTTP, lost ACK, timeout, device heartbeat, corrupt files, concurrent requests, simulated disk exhaustion and restore to a fresh directory. A Windows restore path-length defect was corrected using short temporary names. An extended live test also verified client cancellation mid-upload and a later successful retry. The dependency warning concerns the TestClient HTTP transport.|
|Real-time capture|COMPLETE|A 20-second capture took 20.05 seconds. A partial file existed before the finalization marker. The finalized WAV contained 320,000 samples.|
|Verified cardiac artifact integration|COMPLETE|Included in the 35 cases. A separate virtual-device CLI process replayed verified CirCor audio through the API. The assigned reviewer obtained a result with the installed model digest and the patient received no inference object.|
|Dataset, ML and serialization|COMPLETE for available inputs|14 pytest cases passed. Verified patient groups, site and cycle semantics, corruption handling and local numerical inference. Respiratory fixtures are synthetic. Held-out cardiac evaluation used real data.|
|Frontend|COMPLETE|Production type check and Vite build passed. Ten component tests passed, including saved versus unsaved capture and device heartbeat states. Two actual headless Edge journeys passed using the local service. Desktop covered capture, waveform, spectrogram, progressing filtered playback, export, repeat request and patient feedback. A 360 px mobile journey covered offline lung capture, reload, reconnect and Bangla.|
|Clean Windows install|COMPLETE|A source archive of commit 27f4ee8 in a new directory installed the Python lock and 109 frontend packages, compiled production assets, seeded fresh accounts and passed pip check. The newly launched instance passed both Edge journeys without private weights or datasets and stopped cleanly. Later fault-recovery changes passed the combined suite in the primary workspace.|
|Final source in the isolated environment|COMPLETE|Updated to 3466bcd with the same dependency locks and a fresh data directory. Browser evidence records a pass, both stored examinations returned unavailable model weights, schema 4 was installed and the separate loopback instance shut down cleanly.|
|Firmware native logic|COMPLETE|31 C++ assertions passed. See firmware/VERIFICATION.md for toolchain and binary fingerprints.|
|ESP32 builds|COMPLETE|Both hardware and simulation images linked. The Wokwi bootable image was assembled.|
|Mechanical handoff|COMPLETE for preliminary design|Three meshes rendered and passed edge-incidence checks. Physical fit and acoustic performance are untested.|
|Wokwi interactive|NOT TESTED|Local and pending by user instruction. No publication.|
|Physical hardware, end-user accessibility and clinical validation|NOT TESTED|Bench acquisition, power-loss testing, clinical evaluation, native-speaker and human screen-reader acceptance require separate work.|
|Respiratory real-data training|BLOCKED|Official download failed verified TLS. See ml/DATASETS.md.|

## Reproduce
The combined local entry point is `.\scripts\pulse.ps1 test` after installing the ML environment. It runs pytest, the ML fixture suite, production frontend build, component tests, native assertions and both live browser scenarios in an isolated demo. Use `.\.venv\Scripts\python -m scripts.verify --firmware` to include board compilation. Individual checks follow.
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
