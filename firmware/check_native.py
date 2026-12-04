"""Build and execute the device contract tests with any available GNU-style C++ compiler."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="pulsebridge-firmware-") as work:
    binary = Path(work) / ("test.exe" if os.name == "nt" else "test")
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++11", "-Wall", "-Wextra",
                    "-Werror", "-I", str(root / "include"), str(root / "tests" / "native.cpp"),
                    "-o", str(binary)], check=True)
    sys.exit(subprocess.run([str(binary)]).returncode)
