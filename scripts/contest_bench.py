"""Start the private contest bench or provision its synthetic patient's card config."""
import argparse
from getpass import getpass
import json
import os
import ssl
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import uvicorn

from backend.store import ROOT, Store

BENCH = ROOT / ".runtime" / "contest-bench"
HOST = "192.168.0.107"
ORIGIN = f"https://{HOST}:8443"


def prepare(root):
    """Keep existing accounts and keys. Verify the replacement before installing it."""
    def openssl(*args):
        subprocess.run(["openssl", *args], cwd=root, check=True)

    if not root.exists():
        root.mkdir(mode=0o700, parents=True)
        Store(root).seed()
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "14",
                "-keyout", "ca.key", "-out", "ca.pem", "-subj", "/CN=PulseBridge bench CA",
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        openssl("genrsa", "-out", "server.key", "2048")
    verify = ["openssl", "verify", "-purpose", "sslserver", "-CAfile", "ca.pem", "-verify_ip", HOST]
    if (root / "server.pem").exists():
        if subprocess.run([*verify, "server.pem"], cwd=root, capture_output=True).returncode == 0:
            openssl("verify", "-purpose", "sslserver", "-CAfile", "ca.pem", "-verify_hostname", HOST, "server.pem")
            return
    with TemporaryDirectory(dir=root) as folder:
        tmp = Path(folder).resolve()
        openssl("req", "-new", "-key", "server.key", "-out", tmp / "server.csr", "-subj", f"/CN={HOST}")
        (tmp / "leaf.ext").write_text(
            f"subjectAltName=IP:{HOST},DNS:{HOST}\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\n",
            encoding="ascii")
        leaf = tmp / "server.pem"
        openssl("x509", "-req", "-in", tmp / "server.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
                "-set_serial", str(int.from_bytes(os.urandom(16), "big") or 1),
                "-days", "7", "-sha256", "-extfile", tmp / "leaf.ext", "-out", leaf)
        subprocess.run([*verify, leaf], cwd=root, check=True)
        openssl("verify", "-purpose", "sslserver", "-CAfile", "ca.pem", "-verify_hostname", HOST, leaf)
        os.replace(leaf, root / "server.pem")


def validate_ssid(ssid):
    if not 1 <= len(ssid.encode("utf-8")) <= 32:
        raise ValueError("SSID must contain 1 to 32 UTF-8 bytes.")


def provision(root, origin, ssid, password, ntp):
    validate_ssid(ssid)
    dest = root / "device.json"
    accounts = json.loads((root / "demo-accounts.json").read_text())
    ca = root / "ca.pem"
    with httpx.Client(base_url=origin, verify=ssl.create_default_context(cafile=str(ca)),
                      trust_env=False) as client:
        client.post("/api/v1/auth/login", json=accounts["patient"]).raise_for_status()
        # Reserve the name before requesting a one-time token, including on concurrent runs.
        with dest.open("x", encoding="utf8") as out:
            try:
                device = client.post("/api/v1/devices", json={"name": "Contest INMP441", "source": "hardware"})
                device.raise_for_status()
                json.dump(dict(url=origin, ca_pem=ca.read_text(), token=device.json()["token"],
                               ssid=ssid, wifi_password=password, ntp=ntp), out)
                out.flush()
            except Exception:
                out.close()
                dest.unlink()
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("serve").add_argument("address", nargs="?", choices=[HOST], default=HOST)
    actions.add_parser("provision")
    args = parser.parse_args()
    if args.action == "serve":
        prepare(BENCH)
        os.environ.update(PULSE_DATA=str(BENCH), PULSE_ORIGIN=ORIGIN, PULSE_PROFILE="release", PULSE_DEMO="0")
        uvicorn.run("backend.main:application", factory=True, host=str(args.address), port=8443,
                    ssl_keyfile=str(BENCH / "server.key"), ssl_certfile=str(BENCH / "server.pem"),
                    access_log=False)
    else:
        if (BENCH / "device.json").exists():
            cfg = json.loads((BENCH / "device.json").read_text())
            if cfg["ca_pem"] != (BENCH / "ca.pem").read_text():
                parser.error("Existing device configuration trusts a different CA. Review before migration.")
            if cfg["url"] == ORIGIN:
                parser.exit(0, "Reuse .runtime/contest-bench/device.json.\n")
            cfg["url"] = ORIGIN
            folder = BENCH / "ip-card"
            folder.mkdir(exist_ok=True)
            migrated = folder / "device.json"
            if migrated.exists():
                if json.loads(migrated.read_text()) == cfg:
                    parser.exit(0, "Reuse .runtime/contest-bench/ip-card/device.json.\n")
                parser.error("A different migrated config exists. Review the two configs privately.")
            with migrated.open("x", encoding="utf8") as out:
                json.dump(cfg, out)
            parser.exit(0, "Use .runtime/contest-bench/ip-card/device.json for the existing registration.\n")
        if not sys.stdin.isatty():
            parser.error("Run provisioning in an interactive terminal for hidden credential entry.")
        ssid = getpass("Lab SSID: ")
        try:
            validate_ssid(ssid)
        except ValueError as exc:
            parser.error(str(exc))
        password = getpass("Lab Wi-Fi password: ")
        ntp = input("Reachable NTP hostname or IP: ").strip()
        if not ssid or not password or not ntp:
            parser.error("Supply the private network settings.")
        provision(BENCH, ORIGIN, ssid, password, ntp)
        print("Saved .runtime/contest-bench/device.json for the private FAT card.")


if __name__ == "__main__":
    main()
