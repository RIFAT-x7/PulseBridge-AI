"""Start the private contest bench or provision its synthetic patient's card config."""
import argparse
from getpass import getpass
from ipaddress import IPv4Address, IPv4Network
import json
import os
import ssl
import subprocess
import sys

import httpx
import uvicorn

from backend.store import ROOT, Store

BENCH = ROOT / ".runtime" / "contest-bench"
HOST = "pulsebench.home.arpa"
ORIGIN = f"https://{HOST}:8443"


def prepare(root, hostname):
    """Seed once and issue a seven-day server certificate for the bench hostname."""
    def openssl(*args):
        subprocess.run(["openssl", *args], cwd=root, check=True)

    if not root.exists():
        root.mkdir(mode=0o700, parents=True)
        Store(root).seed()
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "14",
                "-keyout", "ca.key", "-out", "ca.pem", "-subj", "/CN=PulseBridge bench CA",
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        openssl("req", "-new", "-newkey", "rsa:2048", "-nodes", "-keyout", "server.key",
                "-out", "server.csr", "-subj", f"/CN={hostname}")
        (root / "leaf.ext").write_text(
            f"subjectAltName=DNS:{hostname}\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\n",
            encoding="ascii")
        openssl("x509", "-req", "-in", "server.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
                "-CAcreateserial", "-days", "7", "-sha256", "-extfile", "leaf.ext", "-out", "server.pem")
    openssl("verify", "-purpose", "sslserver", "-CAfile", "ca.pem", "-verify_hostname", hostname, "server.pem")


def provision(root, origin, ssid, password, ntp):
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
    actions.add_parser("serve").add_argument("address", type=IPv4Address, help="PC's private lab IPv4")
    actions.add_parser("provision")
    args = parser.parse_args()
    if args.action == "serve":
        if not any(args.address in IPv4Network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            parser.error("Choose the PC's address on the private lab network.")
        prepare(BENCH, HOST)
        os.environ.update(PULSE_DATA=str(BENCH), PULSE_ORIGIN=ORIGIN, PULSE_PROFILE="release", PULSE_DEMO="0")
        uvicorn.run("backend.main:application", factory=True, host=str(args.address), port=8443,
                    ssl_keyfile=str(BENCH / "server.key"), ssl_certfile=str(BENCH / "server.pem"),
                    access_log=False)
    else:
        if (BENCH / "device.json").exists():
            parser.exit(1, "Reuse the existing private device.json.\n")
        if not sys.stdin.isatty():
            parser.error("Run provisioning in an interactive terminal for hidden credential entry.")
        ssid = getpass("Lab SSID: ")
        password = getpass("Lab Wi-Fi password: ")
        ntp = input("Reachable NTP hostname or IP: ").strip()
        if not ssid or not password or not ntp:
            parser.error("Supply the private network settings.")
        provision(BENCH, ORIGIN, ssid, password, ntp)
        print("Saved .runtime/contest-bench/device.json for the private FAT card.")


if __name__ == "__main__":
    main()
