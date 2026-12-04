"""Run the local acceptance suites without downloading research data."""
from contextlib import closing
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

from backend.store import ROOT
from scripts.manage import start, stop


def run(args, **kwargs):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True, **kwargs)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    default_ml = ROOT/(".venv-ml/Scripts/python.exe" if os.name=="nt" else ".venv-ml/bin/python")
    ap.add_argument("--ml-python",type=Path,default=default_ml)
    ap.add_argument("--firmware",action="store_true",help="Also compile both ESP32 targets using the installed project toolchain")
    args = ap.parse_args()
    if not args.ml_python.is_file():
        ap.error("Install the optional ML environment from ml/README.md or supply --ml-python.")
    # Direct, separately documented commands allow subsets without this full toolchain.
    pnpm = shutil.which("pnpm.cmd" if os.name=="nt" else "pnpm")
    if not pnpm:
        ap.error("pnpm is required for the complete verification suite")
    runtime = ROOT/".runtime"
    runtime.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="checks-",dir=runtime) as directory:
        private = Path(directory)
        run([sys.executable,"-m","pytest","-q","tests","--basetemp",private/"api"])
        run([args.ml_python,"-m","pytest","-q","ml/tests","--basetemp",private/"ml"])
        run([pnpm,"--dir","frontend","run","build"])
        run([pnpm,"--dir","frontend","run","test"])
        run([sys.executable,"firmware/check_native.py"])
        with closing(socket.socket()) as probe:
            probe.bind(("127.0.0.1",0))
            port = probe.getsockname()[1]
        demo = private/"demo"
        start(demo,port)
        try:
            env = dict(os.environ,PULSE_BROWSER_URL=f"http://127.0.0.1:{port}",
                       PULSE_BROWSER_ACCOUNTS=str(demo/"demo-accounts.json"))
            run([pnpm,"--dir","frontend","run","test:e2e"],env=env)
        finally:
            stop(demo)
    if args.firmware:
        if os.name=="nt":
            run(["powershell","-NoProfile","-File",ROOT/"firmware/build.ps1"])
        else:
            core = ROOT/".tools/platformio"
            pio = ROOT/".tools/pio-venv/bin/python"
            env = dict(os.environ,PLATFORMIO_CORE_DIR=str(core))
            run([pio,"-m","platformio","run","-d","firmware","-e","simulation","-e","hardware","-j","4"],env=env)
            run([pio,"firmware/merge_image.py"],env=env)


if __name__=="__main__":
    main()
