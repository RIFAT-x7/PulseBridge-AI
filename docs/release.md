# Local software release report

## December 11, 2026

Software maintenance and hosted verification are COMPLETE. Both GitHub Actions jobs passed for the SSID validation and Linux restart fixes. [Verification record](verification.md)

The contest-derived respiratory CNN is available for local reviewer-selected cycles. Held-out macro F1 was 0.2488. All 2,755 eligible cycles scored below the fixed 0.60 threshold. The synthetic HTTPS rehearsal scored 0.3029 and abstained. The strict official importer still rejects the source-name discrepancy. Physical sensor performance remains NOT TESTED. [Current project status](PROJECT_STATUS.md)

## December 8, 2026 release snapshot
**Version 0.1.0, development release.** The hardware-free patient-to-reviewer workflow is operational on Windows. Overall V1.0 acceptance is **PARTIAL**. No project files were published. The project target dates remain December 20 for the candidate and December 31 for delivery.

|Deliverable|Status|Evidence or remaining work|
|---|---|---|
|Workstation, planning, version control and traceability|COMPLETE|Local main history, AGENTS.md, PLANS.md, REQUIREMENTS.md, TASKS.md and RISK_REGISTER.md|
|Local startup and lightweight demo|COMPLETE|Fresh source export with empty Python/Node environments installed from locks, built the UI and seeded fresh credentials. Both live browser journeys passed there without datasets or model weights.|
|Accounts, consent, patient and reviewer workflows|COMPLETE for local demo|English/Bangla, placement guidance, three durations, source selection, history, recording quality, review and repeat requests. Reviewer-only audio, plots, experimental results and JSON export tested.|
|Device protocol, storage, analysis and recovery|COMPLETE for software path|Autonomous CLI, public-data replay, synthetic faults, durable local queue, SHA-256 verification, duplicate handling, database migrations, persistent analysis jobs and backup/restore tests.|
|Signal processing|COMPLETE for exploratory research|16 kHz validated PCM, mode-specific bands, preserved originals, plots, quality and abstention, experimental acoustic rate and simulated PPG. See docs/signals.md.|
|Cardiac training, evaluation and inference|COMPLETE for research|Real CirCor site/encounter candidates, held-out reports, saved weights, CPU inference, checksum verification and end-to-end replay.|
|Respiratory preparation and training|PARTIAL / BLOCKED|The verified Harvard ZIP and organizer split are local. The importer stops on one disputed recording before extraction. Respiratory metrics await creator reconciliation, preparation and training.|
|ESP32 software and hardware handoff|COMPLETE for builds and documentation|Two compiled images, full Wokwi image, native assertions, BOM, compatibility and bench procedures. Parametric CAD and three locally verified meshes. Optional IR upload and reviewer display passed a synthetic transport test. Physical sensor and SD operation remain untested.|
|Interactive Wokwi|NOT TESTED|The user chose local and pending. Native firmware tests and the genuine Python device transfer are the local alternatives.|
|Physical, clinical and human usability acceptance|NOT TESTED|Exact board, wiring, power, sensor acquisition, acoustic coupling, clinical validity, human screen-reader and native-speaker acceptance require future validation.|
|Operational docs and automated suites|COMPLETE locally|Release records, schema, privacy, user manual, troubleshooting and test entry points are included. CI is configured locally. Hosted CI execution is NOT TESTED.|

## Research results
|Task|Held-out population|Selected model|Accuracy|Balanced accuracy|Macro F1|
|---|---|---|---:|---:|---:|
|Cardiac recording site|571 recordings, 160 linked patient groups|CNN|0.7811|0.7121|0.6862|
|Cardiac encounter|192 encounters, 175 linked patient groups|Logistic regression|0.5833|0.5465|0.4984|
|Respiratory annotated cycle|Real archive verified, split identity unresolved|Unavailable|—|—|—|

The site model found 66 of 110 annotated Present recordings (60.0% sensitivity) and correctly classified 380 of 461 Absent recordings (82.4% specificity). The separate encounter model scored 0.5670 on challenge-weighted accuracy using a local held-out partition. Both tasks split patients before fitting. The largest residual uncertainty is performance on recordings from a future Bangladesh device and population. [Cardiac model cards and metrics](../ml/MODEL_CARDS.md)

## Demonstration and handoff
**Human testing package — COMPLETE for preparation. Human acceptance — NOT TESTED.** Start the isolated local demo in the walkthrough. The facilitator has ten cases, exact English/Bangla controls, a repeatable unsaved recording failure, a reviewer-to-patient feedback scenario and a private results form. The next release decision requires observations from a Bangla speaker and a screen-reader user. [Walkthrough](human-acceptance.md) · [Blank record](human-acceptance-record.md)

The December 8 rehearsal passed through failure, retry, offline save, upload and feedback in Edge. A bounded shutdown now releases local storage after a browser disconnect. Device CLI recovery, release-profile checks and the firmware image hashes were verified locally. Interactive Wokwi requires offline tooling that is absent here. Hosted CI and physical ESP32 Wi-Fi/TLS remain NOT TESTED. Respiratory extraction and training remain BLOCKED. [Verification](verification.md) · [Firmware prerequisites](../firmware/README.md#wokwi) · [Dataset decision](../ml/DATASETS.md)

Open http://127.0.0.1:8765 after running the start command in README.md. Use the synthetic patient and reviewer accounts in .runtime/demo/demo-accounts.json. The user manual contains a five-step walkthrough and a second offline scenario. The project uses no paid runtime services. [User manual](user-manual.md)

**December 5 continuation.** The complete secondary Harvard V1 ZIP matches the repository checksum. The organizer split and its patient overlap were audited. One equipment suffix requires reconciliation. Reviewer-marked lung intervals now persist even while lung weights are unavailable. Optional ESP32 infrared upload and reviewer display are implemented and tested with a synthetic payload. Both firmware variants compile. Physical validation remains pending. [Current status](../PROJECT_STATUS.md) · [Dataset recovery instructions](../ml/DATASETS.md)

**December 6 software milestone — COMPLETE.** The sign-in error now follows the selected language immediately. Keyboard-only recovery, three Edge journeys and an actual Windows Narrator Speech Recap check passed. The importer rejects incomplete recording reconciliation before it writes audio. The original archive and saved cardiac models remain in private storage. Next is a human walkthrough of language and accessibility using synthetic accounts. [Verification evidence](verification.md) · [Dataset decision](../ml/DATASETS.md)

Physical purchasing is deferred. When authorized, confirm the exact ESP32-S3 board variant, codec/microphone, MAX30102 breakout logic levels, SD module and power design before fixing pin assignments. The hardware manual contains the BOM, block diagram, substitution sequence and calibration/bench acceptance checklist. [Hardware handoff](../firmware/HARDWARE.md)

## Audit trail
Use `git log --oneline --reverse` to see the local milestones, including planning (6a9cc1a), trained cardiac models (5196db9), service and virtual device (becf385), bilingual frontend (10f7308) and firmware/CAD (27f4ee8), followed by hardening and release evidence. [Executed verification](verification.md)
