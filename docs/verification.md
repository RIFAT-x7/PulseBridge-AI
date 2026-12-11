# Verification record

## December 11, 2026 — software maintenance

**COMPLETE.** The focused restart regression passed first on Windows. The complete local application suite then passed 47 tests, and the research suite passed 22. On Ubuntu, both `workflow` and `research-smoke` passed for maintenance commit `405e447`, including the application, native firmware and browser end-to-end steps. [Hosted verification](https://github.com/RIFAT-x7/PulseBridge-AI/actions/runs/48775736523)

Provisioning checks SSID length in UTF-8 bytes before registration. The POSIX loopback startup probe now permits reuse of a port with closed connections in TIME_WAIT. The original restart, lost-ACK, retry and snapshot test remains in the suite.

The recorded synthetic HTTPS rehearsal used the contest-derived respiratory model and produced a 0.3029 abstention. Its held-out macro F1 was 0.2488 and all 2,755 eligible cycles scored below 0.60. The strict official importer's source-name discrepancy remains unresolved. The native checks, hardware build and host transport checks are software evidence. Physical capture and ESP32 wireless transfer remain NOT TESTED. [Firmware evidence](../firmware/VERIFICATION.md)

## December 8, 2026 — local human-testing rehearsal

December 8 resumed on local `main` at `b373fe0` with two untracked acceptance documents, unstaged service tests and an ignored rehearsal helper. The release security and device CLI regressions are in `a2a0ce3`, the shutdown fix in `6e75dce`, the human test package in `94ac873` and the organizer split cross-check in `aa24be4`.

|Check|State|Observed result|
|---|---|---|
|Synthetic API, device, DSP and security regressions|COMPLETE|39 passed. Two release-profile regressions checked the HTTPS/provisioning requirements, absence of demo accounts, secure session cookie flags and private response headers with an in-process HTTPS client. The separate live HTTP test obtained a device assignment, captured using the synthetic CLI, interrupted an upload, restarted the server and retried a lost ACK from another CLI process. The ACK matched the stable recording UUID and SHA-256. Backup/restore and authorized reviewer audio checks also passed. The suite emitted one Starlette TestClient deprecation warning.|
|Frontend and two-role rehearsal|COMPLETE for automation|Production type check/build, 11 component tests and all 3 existing Edge journeys passed. In another Edge 158.0.4370.61 scenario, an isolated queue marker produced an unsaved failure. Retry on the same session produced an offline recording, reload retained the reconnect action, and upload reached recording quality. The reviewer found the session in the Bangla queue and requested a repeat. The patient saw the authored feedback once after switching language and reloading, and reopened it from history.|
|Local stop after Edge disconnects|COMPLETE for the observed regression|The first rehearsal stalled in server shutdown after a Windows socket reset. The disposable worker was identified by its exact command, directory and instance and stopped. With a 15-second graceful shutdown limit, the repeat hit that limit with zero running request tasks, completed application shutdown, released the store lock and returned `Stopped`. The synthetic pytest suite also passed after the change.|
|ESP32 build artifacts and protocol|COMPLETE for local checks|39 C++ assertions passed. The December 5 hardware and simulation binaries and merged Wokwi image matched all three recorded SHA-256 values. The simulation ELF exists. Six button, LED and SD signal connections match the configured pins. The button scenario waits for capture and queue serial states. ESP32 compilation evidence remains dated December 5. [Build fingerprints](../firmware/VERIFICATION.md)|
|Interactive Wokwi and ESP32 radio transport|NOT TESTED|VS Code reported zero installed Wokwi extensions. No CLI was found on PATH or default Wokwi extension storage on this host. The local demo exercised Python device transport over loopback. A licensed offline engine is needed for private interactive simulation. Physical ESP32 Wi-Fi/TLS, sensors and power are outside this milestone. [Offline test procedure](../firmware/README.md#wokwi)|
|Hosted CI|NOT TESTED|Static review found two Linux jobs, read-only repository contents, pinned pnpm matching the frontend, locked inputs, software and research test commands, and demo shutdown under `always()`. No Git remote is configured. After authorization for a hosted run, retain its commit, run URL and both job outcomes. [Workflow](../.github/workflows/check.yml)|
|Human language and accessibility|NOT TESTED|The guide and blank form are ready. No human speech, pronunciation, comprehension, focus or usability verdicts were collected. The December 6 Narrator evidence below covers the sign-in alert. [Manual cases](human-acceptance.md) · [Blank form](human-acceptance-record.md)|

For the 39-case synthetic run from the repository root, use a new ignored test directory every time:

```powershell
New-Item -ItemType Directory -Path .runtime -Force | Out-Null
$caseRoot = Join-Path (Resolve-Path .runtime).Path ('api-acceptance-' + [guid]::NewGuid().ToString('N'))
& .\.venv\Scripts\python.exe -m pytest -q tests --ignore=tests/test_trained.py -p no:cacheprovider --basetemp $caseRoot
& .\.venv\Scripts\python.exe firmware/check_native.py
pnpm.cmd --dir frontend run build
pnpm.cmd --dir frontend run test
```

The excluded test replays private CirCor audio and has earlier separate evidence. For the three browser journeys, start a disposable service with the guide, use a separate store from the human session, release the temporary queue marker, and set `$env:PULSE_BROWSER_URL = "http://127.0.0.1:$port"` and `$env:PULSE_BROWSER_ACCOUNTS = Join-Path $run 'demo-accounts.json'` in the same shell before running `pnpm.cmd --dir frontend run test:e2e`. Stop it with the guide's command. Private evidence includes `.runtime/acceptance-final-dec08.xml`, `acceptance-build-dec08.log`, `acceptance-components-dec08.log`, `acceptance-native-dec08.log` and `acceptance-firmware-dec08.log` under `.runtime`. The rehearsed instance retains `rehearsal.log`, `journeys.log` and `service.log` in its ignored acceptance directory.

## December 6, 2026 — import validation and bilingual sign-in

|Check|State|Evidence|
|---|---|---|
|Importer and partition|COMPLETE for refusal and isolation|21 ML tests passed with the fixture that fits a model deselected. The real ZIP preflight returned one archive-only stem, one split-only stem and zero duplicate stems. The existing overlap rule retained all 381 test recordings (49 codes) and 526 development recordings (77 codes). The two sets of patient codes are disjoint.|
|Read-only identity comparison|BLOCKED for release of respiratory data to training|Recomputed Harvard V1 length, MD5 and SHA-256. Compared the pinned split, organizer file index, correction list and detailed events. The disputed waveform matched none of the 381 test PCM payloads. The nine event times agree with all eleven cycle flags. The correction lists omit the disputed name. [Reproduce the comparison](../ml/DATASETS.md)|
|Frontend regression|COMPLETE|The earlier Edge run reproduced a stale English error after switching to Bangla. Following the fix, the production type check/build, 11 component tests and all 3 Edge journeys passed. Both languages exposed the correct text under an assertive alert in Edge's accessibility tree.|
|Windows Narrator with Edge|COMPLETE for the sign-in alert|Edge 158.0.4370.45 and Narrator 10.0.26100.8972 were used on the local demo. Speech Recap showed the complete English and Bangla errors, including the Bangla text after changing language. It also showed the required password field with masked input. The temporary tab, Narrator session and verified test server were closed. [Walkthrough](../frontend/README.md#reproduce-the-bilingual-sign-in-accessibility-check)|
|Human usability and spoken-language quality|NOT TESTED|Speech Recap verifies the strings Narrator announced. A human listener still needs to assess pronunciation, translation and ease of completing the workflows.|

The release build and component logs are `.runtime/frontend-build-dec06.log` and `.runtime/frontend-components-dec06.log`. The three journeys are in `.runtime/edge-dec06.log`. ML evidence is in `.runtime/ml-dec06.xml`, `.runtime/icbhi-identity-dec06.json` and `.runtime/icbhi-partition-dec06.log`. The December 5 CRC, cycle-count and matched-recording PCM results below apply to the same archive SHA-256. No respiratory recordings were extracted and no model fitting ran on December 6. Firmware build and native execution evidence remains dated December 5. Interactive Wokwi and hosted CI are NOT TESTED.

## December 5, 2026 continuation

|Area|State|Fresh local evidence|
|---|---|---|
|API, DSP, virtual device and storage|COMPLETE|38 pytest cases passed, including real cardiac replay, recovery, backup/restore, protected cycle annotations and optional infrared upload. A 20-second timed synthetic capture took 20.05 seconds, exposed a partial before finalization and yielded 320,000 frames with matching SHA-256.|
|Historical store upgrade|COMPLETE|An isolated SQLite backup of the schema-4 clean rehearsal migrated to schema 6 twice. Counts for 2 users, 2 examinations, 2 recordings, 2 analyses and 1 review were preserved. The foreign-key check returned no violations.|
|Cardiac data and models|COMPLETE for saved artifacts|The official CirCor inventory rehashed 10,434 files. Both candidate formats loaded for both tasks. Each six-tensor CNN checkpoint matched its saved CNN export. The two installed winners reproduced all stored held-out metrics (571 site recordings and 192 encounters). A fresh field audit wrote its report to private scratch storage and reproduced all deterministic fields. CPU model-call median and p95 were 12.59 and 15.16 ms.|
|ML pipeline|COMPLETE for available inputs|17 fixture tests passed. A historical 16-case recovery XML had one missing-import failure. Its provenance test passed in the current run, including wrong archive length, wrong MD5 and conflicting bundled split. Synthetic lung fitting used private test output only.|
|Web client|COMPLETE for automated scope|TypeScript, Vite production build, 11 component tests and 2 headless Edge journeys passed. The mobile offline/reconnect journey also checked patient visibility, reviewer cycle input validation, save and reload.|
|Native firmware, board builds and CAD|COMPLETE for these checks|39 native checks passed. Hardware and simulation targets linked separately and the merged image was generated. All three earlier firmware fingerprints matched before changes. The 3 tracked CAD meshes passed binary length, triangle-area and edge-incidence checks. [New build fingerprints](../firmware/VERIFICATION.md)|
|ICBHI split|COMPLETE for split text|920 unique names, 126 people, 2 overlapping patients. Excluding their 13 development recordings preserves 381 test recordings. The separate archive inspection below covers decoded PCM comparisons and the cycle annotations. [Provenance](../ml/DATASETS.md)|
|Clean install from 2b159c6|COMPLETE|New Python environment and frontend dependency directory installed 36 locked Python distributions and 109 frontend packages offline. Production build, dependency check and both browser journeys passed. A fresh schema-6 store contained two sessions and one marked cycle with unavailable weights. The isolated server stopped.|
|Real respiratory input and model|PARTIAL / BLOCKED|Read-only verification matched the Harvard archive length, MD5 and all entry CRCs, paired 920 WAVs and verified 6,898 real cycle annotations. One recording-name discrepancy prevents full reconciliation with the pinned split. Disk extraction and training await that result. [Archive findings](../ml/DATASETS.md)|
|Interactive simulation, bench and human acceptance|NOT TESTED|Wokwi remains pending. No physical instrumentation, human translation/accessibility acceptance, clinical validation or hosted CI execution.|

The combined suite ran in an isolated loopback demo. The Windows sandbox blocked asyncio socket-pair initialization and compiler subprocesses. The approved local runs used the existing environments and toolchain. All four project Python environments passed `pip check`. Ignored evidence logs are `.runtime/verify-dec05-final.log` and `.runtime/firmware-dec05-final.log`.

## December 4, 2026 release evidence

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
The combined local entry point is `.\scripts\pulse.ps1 test` after installing the ML environment. It runs pytest, the ML fixture suite, production frontend build, component tests, native assertions and the three live browser scenarios in an isolated demo. The December 6 checks used the individual entry points and selected `-k "not training_export_and_reviewer_inference"` for ML to omit fixture fitting. Use `.\.venv\Scripts\python -m scripts.verify --firmware` to include board compilation. Individual checks follow.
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
