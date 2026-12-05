# Acceptance traceability
|ID|Scope|Implementation|Evidence|Status|
|---|---|---|---|---|
|R1|Authentication, consent, assignments and audit|backend/main.py, service.py, schema/|tests/test_service.py, browser role journeys|COMPLETE for local demo|
|R2|Stable device binding, hashes, offline queue, retry and duplicate handling|simulator/device.py, backend/jobs.py, service.py|tests/test_live.py, tests/test_faults.py, tests/test_service.py|COMPLETE for software transport|
|R3|Bilingual guide, patient history, reviewer audio/plots, feedback and export|frontend/src, versioned API|frontend/tests/components.test.tsx, tests/browser/workspace.spec.ts|COMPLETE for automated scope|
|R4|PCM validation, resampling, filtering, quality first, pulse and previews|dsp/audio.py, simulator/device.py, backend/jobs.py|tests/test_signals.py, tests/test_service.py, ml/reports/heart-field-audit.json|COMPLETE for exploratory implementation|
|R5|Authorized datasets, hashes, split isolation and annotations|ml/acquire.py, prepare.py, features.py|ml/tests/test_research.py, ml/DATASETS.md|PARTIAL. ICBHI split and overlap correction verified. Archive and cycle checks passed. One equipment-suffix discrepancy remains BLOCKED.|
|R6|Baseline/CNN selection, evaluation, artifacts and abstention|ml/train.py, runtime.py, inference.py, evaluate.py|ml/reports, ml/MODEL_CARDS.md, tests/test_trained.py|PARTIAL; cardiac COMPLETE, real respiratory training BLOCKED|
|R7|Auth, streamed I/O, sensors, storage, retries and state machine on ESP32|firmware/src, include, platformio.ini, diagram.json|firmware/VERIFICATION.md, firmware/tests/native.cpp|PARTIAL; both builds COMPLETE, interactive/physical runs NOT TESTED|
|R8|Hardware BOM, compatibility, calibration, enclosure and bench procedure|firmware/HARDWARE.md, cad/|Rendered meshes, hardware verification record|COMPLETE for preliminary handoff; physical fit NOT TESTED|
|R9|Install, startup, CI, backup and safe restore|scripts, config, .github/workflows/check.yml|clean install, real browser rehearsal, tests/test_live.py|COMPLETE locally; hosted CI NOT TESTED|
|R10|Research scope, privacy, retention and release evidence|docs/security.md, user-manual.md, release.md|Protected-output tests and role-specific UI review|COMPLETE for prototype documentation|
