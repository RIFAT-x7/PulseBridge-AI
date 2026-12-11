# Project status

The Hult Prize software milestone spans `9b149f8` (respiratory training and replay) and `8cfa351` (INMP441 firmware and bench handoff).

|Area|State|Handoff|
|---|---|---|
|Frontend|COMPLETE for the local demo|English and Bangla patient and reviewer flows cover consent, examination setup, capture status, audio playback, respiratory cycle marking, and reviewer feedback.|
|Backend|COMPLETE for the local demo|FastAPI enforces roles, consent and device assignment. SQLite persists examinations and results. Upload verifies WAV format and SHA-256. The virtual device supports a durable queue and retries.|
|Respiratory ML|COMPLETE for local research inference|The CNN runs on a reviewer-selected cycle. An Edge replay verified that the genuine model score and low-score abstention persisted after reload.|
|Firmware|COMPLETE for the hardware build|The ESP32-S3 N16R8 hardware target compiled with the USB `mic-test` command. 39 native firmware checks passed.|
|Bench protocol rehearsal, December 11|COMPLETE in software|A release-profile loopback HTTPS client registered as hardware, uploaded and replayed one synthetic 20-second lung WAV. The assigned reviewer retrieved the original, waveform, spectrogram and saved cycle. The private CNN scored 0.3029 and abstained.|
|Physical testing|NOT TESTED|The team still needs to measure I²S capture, verify microSD storage and complete the private Wi-Fi upload from the actual board.|

## Contest-derived ICBHI cohort

The opt-in workflow pins the Harvard Dataverse archive and the organizer split by SHA-256. It excludes the unresolved archive/split naming pair and removes the 13 training recordings that share subjects with the organizer's test partition. It retains all 381 test recordings. Three annotated cycles fall below the feature minimum and remain recorded as exclusions. The resulting train, validation and test groups share zero patients. The official importer retains its strict identity check.

|Partition|Subjects|Recordings|Annotated cycles|Eligible cycles|
|---|---:|---:|---:|---:|
|Train|61|431|3,291|3,289|
|Validation|16|94|723|723|
|Held out|49|381|2,756|2,755|

The CNN scored **0.3735 validation macro F1**, compared with **0.3514** for logistic regression. The selected CNN scored **0.2488 held-out macro F1** across the 2,755 eligible cycles. At the frozen **0.60** threshold, **zero** held-out cycles qualified for a label. The app can demonstrate a real score and a correctly stored abstention. Clinical use and generalization to the custom microphone remain unevaluated.

The service loads the private schema-1 model manifest and checksum-matched NumPy weights from `.data/models/lung/` by default. The deployed artifact uses `32x48-bandlog-v1` and the class order Neither, Wheezes, Crackles, Both. Keep weights, source data and case-level evidence in ignored storage. [Model card](../ml/MODEL_CARDS.md#hult-prize-respiratory-cycle-model)

## Next milestone

December 11 software maintenance is COMPLETE. The local application and research suites passed, and both private GitHub Actions jobs passed for the maintenance changes. [Verification record](verification.md)

Private bench HTTPS now uses the reserved Ethernet endpoint `https://192.168.0.107:8443`. Certificate and provisioning checks are COMPLETE in software. The ESP32-to-PC handshake remains NOT TESTED on hardware.

Connect the actual ESP32-S3 N16R8 and INMP441. Verify the board pin map, flash the hardware target, run quiet and tone USB tests, and record one 20-second fixture WAV to microSD. Complete an authenticated upload on private Wi-Fi and confirm that an assigned reviewer can play the recording and save a marked-cycle result. [Bench steps](HARDWARE_BRINGUP.md)
