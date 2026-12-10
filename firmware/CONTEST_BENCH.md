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

1. From the repo root, create demo accounts offline and a short-lived bench CA and server certificate. Use an unused bench directory the first time. Keep both private keys on the PC. For later starts, reuse the same files.

```powershell
$bench = Join-Path (Resolve-Path .runtime).Path 'contest-bench'
if (Test-Path $bench) { throw 'For an existing bench, reuse its keys and skip first-time setup.' }
& .\.venv\Scripts\python.exe -m scripts.manage seed --data $bench
Push-Location $bench
openssl req -x509 -newkey rsa:2048 -nodes -days 14 -keyout ca.key -out ca.pem -subj '/CN=PulseBridge bench CA' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign'
openssl req -new -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj '/CN=pulsebench.home.arpa'
@('subjectAltName=DNS:pulsebench.home.arpa','extendedKeyUsage=serverAuth','basicConstraints=CA:FALSE') | Set-Content -Encoding ascii leaf.ext
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 7 -sha256 -extfile leaf.ext -out server.pem
openssl verify -CAfile ca.pem -verify_hostname pulsebench.home.arpa server.pem
Pop-Location
```

2. On each bench start, bind the service only to the PC's verified private adapter address. Trust the generated CA in the dedicated bench browser profile/OS user trust store for the test and remove that trust afterward. Sign in at the HTTPS origin using the generated patient account and confirm research consent. Leave the service terminal open.

```powershell
$bench = (Resolve-Path .runtime/contest-bench).Path
$ip = Read-Host 'IPv4 address of the PC on the private lab network'
$env:PULSE_DATA = $bench
$env:PULSE_ORIGIN = 'https://pulsebench.home.arpa:8443'
$env:PULSE_PROFILE = 'release'
$env:PULSE_DEMO = '0'
& .\.venv\Scripts\python.exe -m uvicorn backend.main:application --factory --host $ip --port 8443 --ssl-keyfile "$bench/server.key" --ssl-certfile "$bench/server.pem" --no-access-log
```

3. Open a second PowerShell in the repo root. Save the following Python block as `.runtime/provision_contest.py` and run `.\.venv\Scripts\python.exe .runtime/provision_contest.py`. It logs in as the consenting synthetic patient, registers a **hardware** source and writes its one-time token to a private card config. The API enforces consent on registration. Copy only `device.json` into the root of the FAT card. Insert it with power off and reboot.

```python
from getpass import getpass
import json
from pathlib import Path
import ssl
import httpx

root = Path(".runtime/contest-bench")
dest = root / "device.json"
if dest.exists():
    raise SystemExit("Reuse existing device.json for this device.")
url = "https://pulsebench.home.arpa:8443"
ssid = input("Lab SSID: ")
password = getpass("Lab Wi-Fi password: ")
ntp = input("Reachable NTP hostname or IP: ")
ca = root / "ca.pem"
with httpx.Client(base_url=url, verify=ssl.create_default_context(cafile=str(ca)), trust_env=False) as c:
    patient = json.loads((root/"demo-accounts.json").read_text())["patient"]
    c.post("/api/v1/auth/login", json=patient).raise_for_status()
    device = c.post("/api/v1/devices", json={"name":"Contest INMP441", "source":"hardware"})
    device.raise_for_status()
    config = dict(url=url, ca_pem=ca.read_text(), token=device.json()["token"],
                  ssid=ssid, wifi_password=password, ntp=ntp)
    with dest.open("x", encoding="utf8") as out:
        json.dump(config, out)
```

4. In the patient UI create a **20-second lung examination** for **Contest INMP441**. With the device online, wait for recent device contact and at least one five-second assignment poll. Apply the fixture sound and press RECORD once. Observe capturing, queued and send/ACK over serial. The firmware writes the original mono PCM16 WAV to SD and computes SHA-256. It fetches `GET /api/v1/device/assignment` and uploads to `PUT /api/v1/exams/{exam}/recordings/{recording}` using the device bearer token and `X-Content-SHA256`. The WAV is retained as `.done` only after a matching accepted status, UUID and digest. With optional pulse pins disabled an optical-unavailable log can occur during audio-only capture.
5. Sign in as the assigned reviewer. Verify source **Hardware device**, playback, timing and quality. A 20-second WAV should contain 320,000 frames and 640,044 bytes with this writer. Use a bench stimulus with an identifiable complete breath for cycle selection. Record the displayed score, label or abstention and model ID. Save serial evidence and the local WAV/ACK in ignored storage. Repeat after powering from the bank. Leave clinical and human-subject use outside this bench test.

If Wi-Fi fails, check DNS, NTP, SSID, certificate chain/hostname, port/firewall and the registered token. If capture already completed, preserve the card and stable recording ID for retry. USB mic-test alone does not verify WAV storage or transfer. End the private server with Ctrl+C.
