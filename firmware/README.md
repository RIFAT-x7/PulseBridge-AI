# PulseBridge ESP32-S3 bench firmware

## Build and run

From the repository root, use a 64-bit CPython 3.12 interpreter and a GNU-style C++ compiler on PATH.

```powershell
.\firmware\build.ps1 -Install -Python 'C:\path\to\python.exe'
.\firmware\build.ps1
```

The first command installs the pinned PlatformIO Python environment and downloads toolchains into this project's ignored `.tools` directory. Both commands run the native checks, build the two board images and assemble the full Wokwi image. Build output stays under `firmware/.pio/build`. Linux/macOS users can create a Python venv, install `firmware/requirements-pio.txt`, export `PLATFORMIO_CORE_DIR="$PWD/.tools/platformio"` and run the following with that venv active.

```sh
python firmware/check_native.py
python -m platformio run -d firmware -e simulation -e hardware -j 4
python firmware/merge_image.py
```

The `simulation` target uses synthetic sound and infrared waveforms. The `hardware` target contains I²S, I²C, Wi-Fi and microSD adapters. It expects a serial-provisioned, verified pin map at runtime. Its board definition assumes 16 MB quad flash and 8 MB octal PSRAM. The unmodified PlatformIO board definition is the N8 variant. Confirm the exact physical module and PCB revision before applying power or flashing. [PlatformIO board definition](https://docs.platformio.org/en/latest/boards/espressif32/esp32-s3-devkitc-1.html)

## Firmware behavior

- A button edge starts one assigned 20, 30 or 60 second capture. The solid LED indicates recording or transmission. Slow blinking indicates a locally queued recording. Rapid blinking indicates a fault. Read the 115200-baud serial console for fault codes and reset reason.
- The device writes 256-frame blocks to `/queue/<exam UUID>_<recording UUID>.part`. It computes the expected SHA-256 as audio arrives. It saves that digest, closes the files and renames the completed recording to `.wav`. The reader recomputes the digest before upload. Interrupted writes stay outside the send queue. Each capture has a random UUIDv4.
- The device caches the last confirmed assignment in NVS. It can finish that assignment during a Wi-Fi outage and retry after a restart. A new offline assignment cannot be created at the board. Bound retries range from 1 to 60 seconds. The watchdog can reset a blocked task. A reset during a send preserves the queued bytes and stable ID.
- A complete matching acknowledgment changes the suffix to `.done` and retains the WAV bytes for reconciliation. A mismatched hash, conflicting ID or permanent server rejection retains the recording as `.held`. An authentication failure keeps the recording queued for review and device reprovisioning. Keep raw SD files and credentials physically private. Review available space before starting another session.
- Optional infrared output uses private little-endian unsigned 32-bit samples, nominally 100 Hz. Capture-time hashing creates an `.irsha` alongside the finalized `.ir`. After the WAV is acknowledged, the firmware verifies the trace digest and sends the bytes to the recording's `/infrared` resource. A matching acknowledgment retains `.irdone` on SD. Permanent rejection or a digest mismatch retains `.irheld`. Older local-only traces lack a capture-time digest and stay on SD. A sensor fault can truncate a trace. Review actual sample counts and serial faults. The assigned reviewer sees a raw-count graph with the registered source. Physical timing and sensor performance await bench testing.
- `GET /api/v1/device/assignment` uses the provisioned bearer token. It returns an examination containing id, mode, duration and site or a null examination. The firmware sends `PUT /api/v1/exams/{exam}/recordings/{recording}` using that token, a raw binary `audio/wav` body and `X-Content-SHA256`. HTTP 200/201 must carry `status=accepted`, the original recording UUID and the original digest. Idle or untrusted clocks prevent TLS transmission.
- Keep device type accurate when registering via `POST /api/v1/devices`. Use `wokwi` for a simulator, `hardware` for the bench instrument and `virtual` for the Python device. The server binds a token to its registered source and owner. Physical setup requires a private TLS endpoint with a trusted CA, matching host name and an accessible trusted time source.

## Wokwi

Interactive Wokwi remains **NOT TESTED** on December 8, 2026. VS Code is installed. Its extension list contained no Wokwi extension, the default Wokwi extension storage was absent and the CLI was unavailable. The diagram, scenario, simulation ELF and merged firmware image are present. The recorded hashes of both ESP32 applications and the merged image match.

For a run confined to the workstation, Wokwi documents offline support with a Pro entitlement and a previously cached simulation engine, or a vendor-provided offline installation. A local project folder alone does not establish offline operation. [Wokwi offline prerequisites](https://docs.wokwi.com/vscode/offline-mode)

1. Once a licensed offline installation is available, disconnect its test environment from the network before opening the project. Open the `firmware` folder in VS Code so `wokwi.toml` is at the workspace root. Use an empty simulated SD and the merged image already referenced by the configuration.
2. Choose **Wokwi: Start Simulator**. Check for the **Wokwi Simulator (Offline)** title and engine date. If startup requests online setup, keep interactive verification pending. Record the engine date, firmware SHA-256 and commit in ignored local evidence.
3. Wait for `SIMULATED offline exercise; press RECORD`. Press and release RECORD. Observe the solid LED and `state capturing`, followed by `state queued` and slow blinking. Press RECORD again on that assignment and check for a second capture or overwrite. Record actual serial events and LED behavior, then stop the simulator.

The provided diagram contains an ESP32-S3, pushbutton, LED, resistor and SPI microSD. Leave the simulated SD free of provisioning secrets. On startup the offline simulation supplies a fixed synthetic 20-second heart assignment. Press RECORD once. Observe `state capturing` followed by `state queued`. A second press for that assignment must leave the first recording intact. Simulated audio and infrared values exercise storage and controls. Wokwi's ESP32-S3 peripheral matrix lists I²S as unsupported. Its simulated microSD supports SPI and defaults to a temporary FAT filesystem. [ESP32 support matrix](https://docs.wokwi.com/guides/esp32) · [microSD behavior](https://docs.wokwi.com/parts/wokwi-microsd-card)

The configured full image is `.pio/build/simulation/wokwi.bin`. An authorized Wokwi CLI environment can run `wokwi-cli firmware --scenario firmware/wokwi-test.yaml --timeout 90000` from the repository root. An authorized browser demonstration can use Wokwi's custom firmware template, replace its diagram with this project's diagram, then choose **Upload Firmware and Start Simulation** from the command palette. Use a fresh empty simulated SD. Either path transfers firmware to a third-party service. The simulator needs no connection to the local API. The public gateway cannot reach the local network. Use the Python virtual device to test private localhost transport. [Custom firmware workflow](https://docs.wokwi.com/guides/esp32) · [Gateway restrictions](https://docs.wokwi.com/guides/esp32-wifi) · [CLI automation](https://docs.wokwi.com/wokwi-ci/automation-scenarios)

See [hardware integration](HARDWARE.md) for a bill of materials, electrical review, mechanical assumptions and bench acceptance. See [verification](VERIFICATION.md) for actual build results and outstanding tests.
