# Giving the demonstration
1. Open the local app and choose English or বাংলা. Sign in as the synthetic patient with the password generated for this installation. Accept research consent.
2. Select **New examination**, a mode, the marked placement, a duration and a managed virtual stethoscope. Select **Create examination**, then **Start simulated capture**. Wait for **Ready for review**.
3. Open a private browser window and sign in as the reviewer. Open the assigned session. Switch between original and filtered audio, press Play, inspect the waveform and spectrogram, and check the quality flags. The optional research output applies to the recording site.
4. Submit written feedback, optionally select **Request a repeat recording**, and export the research summary. Return to the patient window and read the feedback in History.
5. For the offline demonstration, select **Simulate an offline capture** before starting a new session. Reload at **Saved offline**. Select **Reconnect and upload**. The receiver acknowledges the same recording UUID and checksum.

A manual import accepts an authorized 16 kHz mono PCM16 WAV matching the selected duration exactly. Choose the manual device before creating the examination. The virtual device can instead replay 16-bit PCM sources at other rates. It resamples, downmixes stereo and repeats a short clip to the requested length. Replays and synthetic sounds are marked simulated.

## Standalone virtual device
Leave an examination at awaiting upload. Select its device UUID from the private device-key file. The standalone client discovers the assignment using the matching bearer token. Replace DEVICE_UUID with the selected device's identifier.

```powershell
.\.venv\Scripts\python -m simulator.device capture --device DEVICE_UUID --real-time --bpm 76
.\.venv\Scripts\python -m simulator.device sync --device DEVICE_UUID --attempts 3
```

Use `run` to combine capture and sync. Add `--wav path-to-authorized.wav` to replay a dataset sample, or `--fault offline` to leave a queued file. The default local spool is .runtime/demo/queue. The client removes the pending marker only after checking all acknowledgment fields.

## Reviewer measurements
For a review-ready lung recording, the assigned reviewer can mark a complete breath using the playback position or enter start and end times in seconds. Choose **Analyze cycle** to save the interval and its result. With no lung weights installed, the interval still saves and the result displays **Model unavailable** if signal quality passes. Poor signal quality produces an abstention. The patient view omits the cycle results.

When an assigned device supplies infrared samples, its reviewer sees the raw count range, sample count, nominal sampling rate and trace. Wokwi traces carry a simulation label.

## Private backup and recovery procedure
Stop the service before taking a snapshot. Snapshots contain media, credentials, sessions and text. Restrict access to them and keep separate authorized copies of private datasets and model weights. Restore to a new directory. The archive manifest is verified before finalization.

```powershell
.\scripts\pulse.ps1 stop
.\.venv\Scripts\python -m scripts.manage backup --archive .runtime/demo-backup.zip
.\.venv\Scripts\python -m scripts.manage restore --archive .runtime/demo-backup.zip --data .runtime/restored-demo
.\.venv\Scripts\python -m scripts.manage start --data .runtime/restored-demo --port 8766
.\.venv\Scripts\python -m scripts.manage stop --data .runtime/restored-demo
```
