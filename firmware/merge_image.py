"""Produce a credential-free full-flash image for the offline S3 simulation."""
import os
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
core = Path(os.environ["PLATFORMIO_CORE_DIR"])
tools = core / "packages"
build = here / ".pio" / "build" / "simulation"
staging = build / "wokwi.tmp.bin"
subprocess.run([
    sys.executable, str(tools / "tool-esptoolpy" / "esptool.py"), "--chip", "esp32s3",
    "merge_bin", "-o", str(staging), "--flash_size", "8MB",
    "0x0000", str(build / "bootloader.bin"), "0x8000", str(build / "partitions.bin"),
    "0xe000", str(tools / "framework-arduinoespressif32" / "tools" / "partitions" / "boot_app0.bin"),
    "0x10000", str(build / "firmware.bin")
], check=True)
staging.replace(build / "wokwi.bin")
