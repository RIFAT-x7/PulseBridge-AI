# ESP32-S3 hardware bring-up

The December 11 hardware build and loopback HTTPS rehearsal are **COMPLETE**. Physical bring-up is **NOT TESTED**. The contest setup uses an ESP32-S3 N16R8, INMP441, 3.3 V-compatible SPI microSD breakout with a FAT card, record button, status LED with a 330 Ω resistor, and a 3D-printed acoustic chamber. Use USB data and power for initial bring-up, then a power bank for the fixture demonstration. MAX30102, analog microphones, external ADCs and custom PCBs are outside this sprint.

## Wiring and pin profile

The firmware loads GPIO assignments from a serial-provisioned profile in NVS. The bench map below matches that profile's fields and allowed pins. Confirm the routing against the actual board before powering it.

|Connection|Board pin or supply|
|---|---|
|INMP441 VDD, GND, L/R|3V3, common GND, GND for the left I²S slot|
|INMP441 SCK, WS, SD|GPIO4 bit clock, GPIO5 word select, GPIO6 data input|
|MicroSD CS, DI/MOSI, CLK, DO/MISO|GPIO10, GPIO11, GPIO12, GPIO13|
|MicroSD power and ground|3.3 V-compatible supply and common GND|
|RECORD switch, status LED|GPIO7 switched to GND, GPIO8 through 330 Ω to LED anode|

Use a 100 kΩ microphone SD pull-down and 100 nF local supply decoupling if the breakout lacks them. The adapter receives the signed sample in a 32-bit left slot. Verify 16 kHz WS and approximately 1.024 MHz BCLK on the board. Fit the printed diaphragm and seal the coupler to the bottom microphone port. [Detailed wiring and parts](../firmware/CONTEST_BENCH.md#buy-and-wire)

## Build, flash and check the microphone

Install the pinned PlatformIO environment through `firmware/build.ps1 -Install` with 64-bit standard CPython 3.12 when the project-local toolchain is absent. From repository-root PowerShell, use the verified board's serial port:

```powershell
$env:PLATFORMIO_CORE_DIR = (Resolve-Path .tools/platformio).Path
$env:PLATFORMIO_SETTING_ENABLE_TELEMETRY = 'false'
$pio = (Resolve-Path .tools/pio-venv/Scripts/python.exe).Path
& $pio -m platformio run -d firmware -e hardware
& $pio -m platformio device list
$port = Read-Host 'Verified ESP32-S3 COM port'
& $pio -m platformio run -d firmware -e hardware -t upload --upload-port $port
& $pio -m platformio device monitor --port $port --baud 115200 --eol LF
```

After confirming the wiring, send this serial line and wait for the board to restart:

```text
pins {"board_verified":true,"button":7,"led":8,"sd_cs":10,"sd_mosi":11,"sd_clk":12,"sd_miso":13,"i2s_bclk":4,"i2s_ws":5,"i2s_data":6,"sda":-1,"scl":-1}
```

Send `mic-test` with the fixture quiet, then repeat with a tone. Expect **16,000 frames** and a peak that responds to the stimulus. Record missed frames, a flat signal or sustained clipping before attempting upload.

## Private Wi-Fi and backend ingestion

1. Bring up a private 2.4 GHz network with reserved Ethernet IP 192.168.0.107, reachable NTP and an HTTPS origin trusted by the ESP32. Follow the private bench server and TLS steps in the detailed runbook. [Private Wi-Fi setup](../firmware/CONTEST_BENCH.md#private-wi-fi-bench)
2. Confirm research consent with the seeded synthetic patient. Run `.\.venv\Scripts\python.exe -m scripts.contest_bench provision` and copy only the generated `device.json` to the FAT card root. The config contains the device token and private Wi-Fi credentials.
3. Assign a 20-second lung examination to the registered device, wait for assignment polling and press RECORD once. Expect mono PCM16 at 16 kHz, **320,000 frames** and 640,044 bytes. The board calculates SHA-256 and keeps the queued recording on SD.
4. Verify an authenticated `PUT /api/v1/exams/{exam}/recordings/{recording}` with `Content-Type: audio/wav`, the bearer token and `X-Content-SHA256`. The firmware expects an accepted response with the original UUID and digest. The assigned reviewer should be able to play the original audio and mark a complete respiratory cycle.
