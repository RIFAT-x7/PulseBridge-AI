# Firmware verification

## December 11 contest bench readiness

|Check|Status|Observed evidence|
|---|---|---|
|Native firmware logic|COMPLETE|39 checks passed with `firmware/check_native.py`. Covers WAV headers, queue eligibility, state transitions, retry and matching ACK rules.|
|Pin profile parser|COMPLETE on host|11 cases against the parser extracted from `board.cpp` and the pinned ArduinoJson headers. The audio-only map passed. Missing, false and mistyped verification flags, duplicate or reserved GPIOs and an unpaired pulse pin were rejected. NVS and serial provisioning remain physically untested.|
|Hardware compilation|COMPLETE|The project-local PlatformIO 6.1.19 build linked the hardware target with Espressif32 6.12.0, Arduino 2.0.17 and ArduinoJson 7.4.2. Flash usage 996,737 bytes, static RAM 47,892 bytes. The bootloader header identifies ESP32-S3 and 16 MB flash. Application SHA-256 `d427a76a13f66cabba7c3ba9cb9e10b1a3cb9ebc28830372852ea3b3fec83c29`.|
|Synthetic hardware API over HTTPS|COMPLETE in software|A dedicated loopback release service used an explicitly seeded synthetic patient and reviewer, a seven-day localhost certificate and a client-scoped CA. After consent, the helper registered one hardware source and preserved its existing config on a second attempt. The client polled the assignment, PUT a simulator-generated lung WAV with the firmware headers, then replayed it. Both ACKs matched the UUID, SHA-256 and accepted status. The database contained one recording, one job, one analysis and one cycle.|
|Reviewer and model|COMPLETE in software|The assigned reviewer fetched the byte-identical original (320,000 frames, 640,044 bytes), 480 waveform points and a 160 × 65 spectrogram. The stored 0–3.5 s cycle returned model `844ab1a1c35e`, score 0.3029 and `low_model_score` abstention at the existing 0.60 threshold. The built frontend entry page was served. Reviewer actions used the API. Six focused release, assignment, upload and cycle regression cases passed.|
|Integrated bench|PARTIAL|Software preparation is complete. Physical wiring, flashing, quiet/tone microphone readings, card capture and recovery, chamber fit, power and ESP32 Wi-Fi/TLS remain NOT TESTED. Interactive Wokwi was outside this run.|

The source review traced the USB `pins` command through validation and NVS. The parser now requires literal JSON Boolean true because the installed ArduinoJson conversion also accepts strings and nonzero numbers. The profile rejects duplicate or disallowed GPIOs and permits a matched pair of disabled pulse pins. The main loop services `mic-test` before the storage-ready check. It requests one second of audio without an assignment or network session. The installed I²S API supports standard left-only 32-bit RX. The adapter checks the DMA byte count and shifts signed words right by 16 for PCM16.

The installed Preferences implementation returns the stored string length, SPI preserves an already initialized bus, and the FAT configuration supports 255-character filenames. The firmware mounts the configured SPI card at 4 MHz and uses the basename returned by `File::name()` to recognize `/queue/<exam_uuid>_<recording_uuid>.wav`. It finalizes `.sha` before renaming `.part` to `.wav`, rehashes before upload, and renames the retained audio to `.done` after a matching ACK. Digest failures and permanent upload rejections move it to `.held`. A transient failure or an incomplete ACK leaves the WAV eligible for retry. These are code and framework checks. Power-loss behavior and card performance need the physical bench.

## December 5 optical transport checkpoint

The previous simulation, hardware and merged-image hashes reproduced before rebuilding. The new build passed 39 native checks, including eight checks for identifying queued infrared and audio files and excluding unfinished or acknowledged traces. Both ESP32-S3 images linked with the installed toolchain. The API fixture verified device/recording binding, little-endian counts, matching digests, idempotent acknowledgments, size/range checks, conflicting data, revocation and assigned-reviewer visibility. The browser component rendered the synthetic and device trace labels.

|Build output|Flash / static RAM in bytes|SHA-256|
|---|---|---|
|Simulation application|957,957 / 46,204|`b50d1a2b5ff9cd1085a93c7b0d31d18c718a70410fc7e44526f37b12ec41111b`|
|Hardware application|996,217 / 47,892|`897646d7b7f84f91c1990533560664f765d970576776e779afedae73d4a96c47`|
|Merged simulation image|Bootloader, partitions, initializer and application|`ff702d1e4a519498dacb40526506ec2714aeb2c9fd63cf52cad84ffd90030efd`|

**COMPLETE** for local native checks, compilation and synthetic API transport. **NOT TESTED** for interactive Wokwi, the physical board, optical timing and real Wi-Fi/TLS transfer.

## December 4 release evidence

Verified on the Windows development machine on December 4, 2026. All inputs were synthetic.

|Deliverable|Status|Evidence|
|---|---|---|
|Host protocol/state tests|COMPLETE|31 C++ checks passed via `python firmware/check_native.py`. Checks cover supported durations, exact PCM header fields, identifier syntax, legal transitions, rollover, bounded retries and refusal of incomplete/mismatched ACKs.|
|Simulation firmware build|COMPLETE|PlatformIO 6.1.19, Espressif32 6.12.0, Arduino framework 2.0.17 and ArduinoJson 7.4.2. Linked ESP32-S3 image uses 957,165 flash bytes and 46,204 static RAM bytes.|
|Hardware firmware build|COMPLETE|Runtime pin provisioning leaves the hardware path linked. Image uses 995,393 flash bytes and 47,892 static RAM bytes. Physical memory detection and peak heap remain unmeasured.|
|Full Wokwi image|COMPLETE|esptool 4.9.0 merged bootloader, partition table, OTA initializer and application. SHA-256 of this build's `wokwi.bin` was `2144fdb9a7bdc8747d474fc793c623e877cea35816bc977efc26c5a64b266ac4`.|
|Wokwi runtime|BLOCKED|The user chose to keep Wokwi local and pending. Offline diagram, synthetic inputs, full image and button scenario are present. No Wokwi CLI token was available. Automatic approval review rejected the anonymous browser run because transferring the private firmware and diagram to a public third-party Wokwi project would require explicit publication authorization. No project was transmitted. No Wokwi serial output or runtime pass was observed.|
|Firmware-to-server transport over actual ESP32 Wi-Fi/TLS, FAT power-loss behavior, watchdog resets|NOT TESTED|Requires the future private bench deployment or authorized instrumented simulator. The local native suite validates protocol logic.|
|Physical sensor performance and enclosure|NOT TESTED|Board, breakouts, acoustic response, optical waveform, dimensions and printed fit require the physical handoff procedure.|
|Bench CAD exports|COMPLETE|OpenSCAD 2021.01 rendered the chamber, tray and lid as simple solids. Generated STL meshes contain 2,240, 44 and 28 nondegenerate triangles respectively. Each undirected edge had two incident triangles. The three binary exports are under `cad/`.|
|Physical pulse transport|PARTIAL|Adapter reads MAX30102 IR data to the private SD. Physical PPG traces have no upload or reviewer visualization path in this firmware version.|

The application image SHA-256 values from this build were `57d21fe1b0eddc62ffa235991d7e1b1ef72e353c8e2cc7817009613d5c507086` (simulation) and `a7a2ba93b2eba978768ffbe86b657c4083d2f3f9da57a17e4c73a98273927987` (hardware). Toolchain metadata can vary between builds. Compiler output is retained locally at `.tools/firmware-build.log`. A sandbox-only compiler run produced a Windows DLL relocation error; the approved project-local compiler run outside the sandbox linked both targets successfully.
