# Physical integration handoff

This package supports a synthetic-signal bench investigation. Physical purchases, patient contact, enclosure fit, power safety, acoustic performance and optical performance remain unverified. The candidate assembly is a DevKitC-1 with an ESP32-S3-WROOM-1-N16R8 module. The board definition, revision, silkscreen, regulator, exposed pins and module marking must all agree before wiring. Obtain the seller's schematic and breakout photos. Record those with part numbers in your bench log. [Espressif board guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html)

```mermaid
flowchart LR
    fixture[Speaker and sealed reference coupler] --> chamber[Diaphragm and acoustic chamber]
    chamber --> mic[I²S microphone board]
    optical[Modulated light fixture] --> ppg[MAX30102 breakout]
    mic -->|BCLK, WS, data| esp[ESP32-S3]
    ppg -->|I²C| esp
    button[Record button] --> esp
    esp --> led[LED with resistor]
    esp -->|SPI| sd[Private microSD]
    esp -->|Verified HTTPS on private LAN| api[PulseBridge API]
```

## Bill of materials and compatibility checks

For this contest sprint, follow the [INMP441 bench parts list and pin map](CONTEST_BENCH.md#buy-and-wire). Use the N16R8, digital microphone, SPI card, button, LED, printed acoustic chamber and USB or power-bank supply. The comparison parts and optical tests below belong to the broader research handoff. Leave both pulse pins at `-1` for the contest build.

|Quantity|Candidate part|Electrical and mechanical checks before selection|
|---|---|---|
|1|ESP32-S3 DevKitC-1 N16R8-class board and USB data cable|Confirm quad flash, octal PSRAM, header spacing, USB/UART path and regulator. Reserve strap, flash/PSRAM, USB and serial pins. Confirm 16 MB flash and 8 MB detected PSRAM at startup on the actual board.|
|1|Left-slot 3.3 V logic digital I²S microphone breakout, for example ICS-43434 if obtainable|Firmware acts as clock master and captures the left slot as 32-bit words. Confirm port direction, L/R select, power level, 16 kHz operation and slot alignment. The example microphone supports 16 kHz in low-power mode and its published response begins at 60 Hz. Characterize the missing low-frequency range against a reference microphone before drawing cardiac conclusions. [TDK datasheet](https://invensense.tdk.com/wp-content/uploads/2016/02/DS-000069-ICS-43434-v1.2.pdf)|
|Optional alternative|Analog capsule, low-noise preamplifier and I²S ADC/codec|Verify microphone bias, headroom, gain, anti-alias filtering, DC blocking and clocking. PCM1808 is one comparison device with 5 V analog supply, 3.3 V digital supply and a system clock. The supplied adapter generates BCLK/WS and does not generate a separate MCLK. Provide a clock-compatible design and adapt firmware before purchasing this path. [TI PCM1808](https://www.ti.com/product/PCM1808)|
|1 optional|MAX30102 I²C breakout with regulator and level adaptation documented by its maker|The bare sensor uses a 1.8 V core and a separate LED rail. Confirm board supply input and pull-ups at the ESP side. The adapter expects I²C address 0x57, matching part ID, IR FIFO data and a 100 Hz sample rate. Test with an optical fixture. [Analog Devices datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX30102.pdf)|
|1 each|3.3 V-compatible SPI microSD breakout, FAT-formatted card, card reader|Verify logic levels, CS polarity, regulator and pull-ups; avoid unknown 5 V outputs. Use a dedicated empty card. A 60-second WAV is 1,920,044 bytes; budget extra space for raw infrared counts, retained recordings and incomplete captures.|
|1 each|Momentary normally open button, LED, current-limiting resistor|Input uses internal pull-up to a switch to ground. Size the LED resistor for its forward voltage and GPIO current limit. The simulator uses 330 ohms.|
|1 set|Current-limited bench supply or board-rated USB supply, wiring, decoupling and strain relief|Choose one permitted board supply path. Check the schematic for backfeed paths. Budget Wi-Fi peaks, SD writes and optical LED pulses together. Espressif recommends at least 500 mA for a single 3.3 V chip supply; measure total assembly current and rail transients under load. [Espressif power guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)|
|1 set|Replaceable diaphragm, gasket, short tube, microphone seal and printable test housing|Measure actual diaphragm OD, gasket compression, port position, connector access and antenna clearance before generating production geometry.|

No purchase is necessary for the software demo. Local availability and exact module price need supplier quotations.

## Replace the virtual adapters

1. Verify the known-good Python virtual transfer using a synthetic account. Keep its device identity for comparison. Create a separate device with `source=hardware` under the synthetic patient. Record the one-time bearer token privately.
2. Verify the exact board module and all supply/logic voltages against component schematics. With power off, draw a project-specific pin map. Every active signal needs a unique GPIO. Exclude flash/PSRAM, strap, USB, UART, onboard LED and reserved pins. The firmware enforces a conservative subset as an additional check. Confirm actual routing on the board.
3. Bring up board power and serial first. The owner selects the verified COM port, flashes the hardware target with the project-local PlatformIO toolchain and opens the UART at 115200 baud. [PowerShell commands](CONTEST_BENCH.md#flash-and-check-the-microphone)
4. After checking the provisional pin map against the actual board and wiring, send the `pins` line from the contest runbook with the verified assignments. Use literal JSON Boolean true for `board_verified` and integer GPIO values. Set both pulse pins to −1 for audio-only testing. The device saves the verified map in NVS and reboots.
5. Initialize the microSD interface, add audio hardware, and then add optional pulse hardware. Break out clock and data test points. Verify each stage independently with a logic analyzer. A disconnected I²S data pin can still clock zeros or noise. Inspect the signal-quality result and independently verify sensor presence on the bench.
6. Configure an explicitly authorized private HTTPS endpoint whose certificate includes the reserved IP 192.168.0.107 as an IP SAN and chains to the provisioned CA. Keep the software demo loopback-only until that private infrastructure exists. Copy a UTF-8 `device.json` to the private card root with string fields `url` (HTTPS origin without trailing slash), `ca_pem` (PEM trust anchor), `token`, `ssid`, `wifi_password` and `ntp` (reachable private time host). Protect the card as a credential. Revoking the device invalidates a lost card's bearer token; rotate Wi-Fi credentials if necessary. Avoid putting these files or real data into Wokwi.
7. Create a 20-second bench exam for the physical device while connected. Assignment polling caches the mode, site, duration and exam UUID. Apply a repeatable test sound and press RECORD. Verify the captured WAV, quality, playback and audit event. Repeat with Wi-Fi disconnected after assignment, reset after local capture and restore Wi-Fi. Verify the same recording ID is acknowledged once.
8. Proceed to 30- and 60-second captures, optical fixture trials and enclosure fitting after basic transport and power checks pass. Retain measurements with board, firmware, source amplitude, fixture geometry, gain and ambient conditions.

## Acoustic, optical and mechanical bench tests

|Test|Procedure|Evidence to retain|
|---|---|---|
|Digital alignment|Measure 16 kHz WS, I²S frame length, left-slot selection and signed sample polarity with known digital or acoustic tones.|Logic trace, 20/30/60-second frame counts and WAV checksums.|
|Acoustic transfer|Place the reference speaker and a characterized reference microphone in a sealed repeatable coupler. Drive stepped tones from 20–2,000 Hz and a broadband sweep. Hold drive level, geometry and clamp pressure fixed. Repeat after gasket/port changes.|Per-frequency relative amplitude, phase/delay if measured, clipping onset, repeatability, raw reference and captured WAV. Calibrated SPL requires a calibrated reference chain.|
|Noise and motion|Record quiet fixture, broadband excitation, taps, cable rubbing, intentionally poor sealing, and gradual input gain increases.|Noise floor, peak, clipping proportion, dropouts and DSP quality states. Distinguish software thresholds from measured instrument response.|
|Optical FIFO|Use controlled modulation and a stable optical path at known frequencies. Read raw IR counts, compare frequency, measure FIFO gaps and repeat at different ambient light levels. Disconnect the optional sensor.|Actual sample rate, missing samples, saturation and fault codes. No SpO2 calibration is implemented.|
|Supply integrity|Scope 3.3 V at the MCU and SD during capture, Wi-Fi transmission and optical LED operation. Verify reset reasons after controlled power loss.|Peak current, minimum rail voltage, brownout behavior and queue recovery.|
|Storage and acknowledgment|Exercise a full sacrificial card, reset mid-capture, reset after WAV finalization and interrupt receipt of an ACK. Introduce a corrupt copy on a dedicated card.|Incomplete files stay outside the send queue. A verified transfer produces one server row. A digest mismatch remains held for review.|
|Mechanical fit|Measure PCB, SD module, antenna, plugs, tube, diaphragm seat and gasket. Print geometry coupons before the complete assembly. Check acoustic sealing and cable strain.|Measured dimensions, printer settings, fit changes and repeated frequency sweep.|
|Subsequent readiness|Review thermal behavior, material suitability, sanitation, electrical isolation, local ethics, clinical study design and applicable regulatory requirements before any human study.|Qualified institutional and clinical review; these gates are outstanding.|

Parametric models `cad/bench_chamber.scad` and `cad/bench_case.scad` describe a chamber with a gasket seat and tube socket, plus a separate electronics tray and slip-on lid. All dimensions are starting assumptions in millimetres. The tray has no board-specific screw bosses. Set `part="lid"` to export the lid. Select build orientation and supports in the slicer after dimensional review. These are bench fixtures.
