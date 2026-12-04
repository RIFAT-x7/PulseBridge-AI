# Troubleshooting
|Symptom|Action|
|---|---|
|Shell Python lacks pip|Use standard 64-bit CPython 3.12. Set PULSE_PYTHON to its executable before running setup.|
|Frontend build missing|Install Node 24 and pnpm 11.25.0 and run setup. After building assets, restart the local service so FastAPI mounts them.|
|Port 8765 busy|Inspect the owning process. Start a separate instance using python -m scripts.manage start --data .runtime/another --port 8766. The stop command uses the data directory to identify its instance.|
|Sign-in fails|Use the current installation's private demo-accounts.json. After twelve failures in five minutes, wait until the login window expires.|
|Device busy|Finish the pending examination from History or select a different device. Each device supports one open examination.|
|Transfer interrupted|Preserve the WAV and pending sidecar. Restore connectivity and retry via Reconnect or CLI sync. Reprovision revoked credentials.|
|Analysis pending|Inspect the private service.log. Restart to recover interrupted work. After three analysis failures the original remains available for inspection.|
|Heart model unavailable|Check .data/models/heart/model.json and its digest-named .npz file. See the ML guide for verification.|
|Lung model unavailable|Real training requires the authorized ICBHI source and official split described in ml/DATASETS.md.|
|Windows tests hang before startup|The asyncio runtime needs loopback sockets, including for the FastAPI test client. Run in an environment with local socket access.|
|Board status uncertain|Consult firmware/VERIFICATION.md and firmware/HARDWARE.md. Use the Python virtual device for a local demonstration.|
