# Risk register
|Risk|Control|Acceptance evidence required|
|---|---|---|
|Mistaken clinical interpretation|Research banner, emergency guidance, protected results and abstention|Inspect patient and reviewer flows|
|Wrong patient or duplicate upload|Preassigned device and session, stable UUID, SHA-256 and serialized finalization|Concurrent and retry tests|
|Leaked private data|Loopback server, private storage, no tracked identifiers, role and assignment enforcement|Access tests and staged-file inspection|
|Dataset access, licensing or corruption|Official sources and provenance, restartable acquisition, checksums|Verified files or specific blocker|
|Leakage and domain shift|Patient grouping before fitting; preserve site/cycle annotations|Split integrity and model cards|
|Simulator overclaim|Separate compilation, native execution, Wokwi and physical evidence|Build logs and handoff|
|Resource exhaustion or interruption|Bounded recording duration, persistent spool/jobs, CPU fallback|Fault tests and recovery|
|Unverified board or clinical deployment|Defer physical GPIO and patient contact until hardware and clinical review|Explicit handoff gates|

## Residual risks at the local release
- Real respiratory training awaits reconciliation of one equipment suffix in the verified Harvard V1 ZIP. The previous automatic download was rejected. The archived organizer split contains two patients on both sides. Preserve the 381 test recordings and exclude the 13 overlapping development recordings. The archive and annotation checks passed in place. [Dataset record](ml/DATASETS.md)
- A managed device can fail before saving its WAV. The software records capture_failed, permits a new capture and avoids showing a saved-offline state. Distinct backend and UI regression checks passed.
- Timeouts and missing acknowledgments retain queued bytes. Real socket tests exercised cancellation and retry. Physical ESP32 transport and FAT power-loss behavior remain untested.
- Native-speaker review, human accessibility testing, physical calibration and external clinical validation remain open. There is no verified Bangladesh deployment result.
