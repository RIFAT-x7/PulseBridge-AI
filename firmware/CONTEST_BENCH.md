# First physical capture with the INMP441

**Hardware status — NOT TESTED.** Start with a speaker or repeatable test tone, a synthetic patient account and the hardware firmware. The microphone test works over USB serial before SD or Wi-Fi is available. The examination workflow requires a microSD card, a reachable private HTTPS server and a valid device assignment.

## Buy and wire

Bring an ESP32-S3 development board carrying the **N16R8** module, an INMP441 breakout, a USB data cable, a 3.3 V SPI microSD breakout and FAT card with reader, a normally open button, an LED with a 330 Ω series resistor, short wires, a diaphragm, gasket and power bank. Check the board revision, schematic and pin labels before applying power. The provisional map below assumes the listed pins are available on that board. Pin selection is stored in NVS. [ESP32-S3-DevKitC-1 guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html)

|Connection|Provisional board connection|
|---|---|
|INMP441 VDD, GND, L/R|3V3, common GND, GND for left slot. Tie CHIPEN high if brought out.|
|INMP441 SCK, WS, SD (data **out**)|GPIO4 BCLK, GPIO5 WS, GPIO6 data **in**. Fit 100 kΩ SD-to-GND and 100 nF VDD-to-GND close to the microphone if absent on the breakout.|
|SPI card CS, MOSI/DI, CLK, MISO/DO|GPIO10, 11, 12, 13 respectively. Use compatible 3.3 V supply and logic, with common GND.|
|RECORD button and status LED|GPIO7 through button to ground. GPIO8 through 330 Ω to LED anode, cathode to ground.|

The microphone needs standard I²S with a one-clock data delay, signed 24-bit samples and 64 bit clocks per stereo frame. The existing RX adapter takes the left slot in a 32-bit word and shifts the signed value right by 16 to retain the high 16 sample bits. Expected WS is 16 kHz and BCLK is 1.024 MHz. Confirm both on the delivered board. [TDK INMP441 datasheet](https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf)

Measure the diaphragm and microphone port before printing. Match the recess and outlet in `cad/bench_chamber.scad`, print the cup, fit the replaceable diaphragm and gasket, and seal the outlet to the breakout's **bottom acoustic port**. Keep adhesive out of the opening and provide cable strain relief. Compare the same speaker signal with the microphone open and coupled. Use one USB supply path at a time. Switch to the bank after USB bring-up.

## Flash and check the microphone

From repository-root PowerShell, identify the newly attached board and use its USB-to-UART data port.

```powershell
$env:PLATFORMIO_CORE_DIR = (Resolve-Path .tools/platformio).Path
$pio = (Resolve-Path .tools/pio-venv/Scripts/python.exe).Path
& $pio -m platformio device list
$port = Read-Host 'COM port for the verified ESP32-S3'
& $pio -m platformio run -d firmware -e hardware -t upload --upload-port $port
& $pio -m platformio device monitor --port $port --baud 115200 --eol LF
```

After confirming the actual wiring, send the single line below. The board saves the map and reboots. Send `mic-test` on its own line, first in quiet conditions and again with a tone. Expect 16,000 frames per test and a peak that responds to sound. A zero peak, sustained 32767/32768, incomplete count or driver fault needs investigation before the examination. This command prints a peak only. Examine actual audio through the SD/Wi-Fi workflow below.

```text
pins {"board_verified":true,"button":7,"led":8,"sd_cs":10,"sd_mosi":11,"sd_clk":12,"sd_miso":13,"i2s_bclk":4,"i2s_ws":5,"i2s_data":6,"sda":-1,"scl":-1}
```

## Private Wi-Fi bench

Use a lab-owned 2.4 GHz AP with client-to-PC access, a stable private PC address, working DNS and reachable NTP. Set a local DNS record for `pulsebench.home.arpa` pointing to the PC. Restrict inbound TCP 8443 to the test network on the Private firewall profile. Leave router port forwarding off. The normal demonstration runs on loopback. The following is a separate, synthetic-only bench store.

1. In repository-root PowerShell, start the bench on the PC's private lab IPv4 address. The first run uses the installed OpenSSL CLI to create a 14-day CA, a seven-day server certificate and an explicitly seeded synthetic patient and reviewer under `.runtime/contest-bench`. Later starts reuse those files and verify the server hostname and certificate validity. If a certificate expires, preserve the old bench in ignored storage before starting a fresh bench and provisioning its new card config.

```powershell
$ip = Read-Host 'PC IPv4 on the private lab network'
& .\.venv\Scripts\python.exe -m scripts.contest_bench serve $ip
```

2. Keep the server terminal open. In a dedicated browser profile with its own certificate store, trust the bench's `ca.pem` for this session. Open [the bench](https://pulsebench.home.arpa:8443), sign in with the synthetic patient credentials from `.runtime/contest-bench/demo-accounts.json`, and confirm research consent. Keep the two private keys on the PC.

3. Open a second PowerShell at the repository root. The provisioning command prompts privately for Wi-Fi credentials, logs in as the seeded patient over verified HTTPS and registers the device. If `device.json` already exists, reuse it. After an interrupted registration, check the patient device list and revoke any registration whose token was lost. Confirm the FAT card's drive letter before copying. The copy refuses an existing destination. Eject the card and insert it with the board powered off.

```powershell
& .\.venv\Scripts\python.exe -m scripts.contest_bench provision
$card = Read-Host 'Verified FAT card root (for example E:\)'
[IO.File]::Copy((Resolve-Path .runtime/contest-bench/device.json).Path, (Join-Path $card 'device.json'), $false)
```

4. In the patient UI create a **20-second lung examination** for **Contest INMP441**. With the device online, wait for recent device contact and at least one five-second assignment poll. Apply the fixture sound and press RECORD once. Observe capturing, queued and send/ACK over serial. The firmware writes the original mono PCM16 WAV to SD and computes SHA-256. It fetches `GET /api/v1/device/assignment` and uploads to `PUT /api/v1/exams/{exam}/recordings/{recording}` using the device bearer token and `X-Content-SHA256`. The WAV is retained as `.done` only after a matching accepted status, UUID and digest. With optional pulse pins disabled an optical-unavailable log can occur during audio-only capture.
5. Sign in as the assigned reviewer. Verify source **Hardware device**, playback, timing and quality. A 20-second WAV should contain 320,000 frames and 640,044 bytes with this writer. Use a bench stimulus with an identifiable complete breath for cycle selection. Record the displayed score, label or abstention and model ID. Save serial evidence and the local WAV/ACK in ignored storage. Repeat after powering from the bank. Leave clinical and human-subject use outside this bench test.

If Wi-Fi fails, check DNS, NTP, SSID, certificate chain/hostname, port/firewall and the registered token. If capture already completed, preserve the card and stable recording ID for retry. USB mic-test alone does not verify WAV storage or transfer. End the private server with Ctrl+C.
