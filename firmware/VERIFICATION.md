# Firmware verification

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
