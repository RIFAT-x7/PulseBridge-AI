# Milestones and remaining work
|Phase|State|Completion evidence or next input|
|---|---|---|
|0 · Inspection and planning|COMPLETE|Workstation and tools inspected, main initialized; architecture, requirements and risks recorded.|
|1 · Backend|COMPLETE for local scope|Persistent SQLite transactions, role and assignment checks, private audio, consent, audit and health.|
|2 · Virtual stethoscope|COMPLETE|Executable Python capture and real HTTP upload, multiple devices, simulated/replay signals, durable retries and restart tests.|
|3 · Patient and reviewer interface|COMPLETE for automated scope|Production build, 11 component tests and 2 browser journeys including persistent reviewer-marked cycles. Human language/accessibility acceptance NOT TESTED.|
|4 · Datasets and DSP|PARTIAL|Cardiac corpus and DSP verified. The Harvard V1 archive passed checksum and cycle checks. One recording name needs reconciliation.|
|5 · Real model training|PARTIAL|Both cardiac winners and their checkpoints reverified. Respiratory split audited. Training awaits resolution of one archive/split equipment discrepancy.|
|6 · Local inference|COMPLETE for available models|Assigned reviewers can mark a lung cycle, retrieve its quality and persist an unavailable or abstained result. Respiratory real-model acceptance awaits training.|
|7 · Firmware|PARTIAL|Both ESP32 targets and native logic verified. Wokwi interactive execution held local and pending. Physical tests deferred.|
|8 · Fault and integration testing|COMPLETE for executed software scope|See docs/verification.md, frontend/README.md and firmware/VERIFICATION.md for counts and boundaries.|
|9 · Operations and evidence|COMPLETE for local workstation|Setup, start/stop, clean install, private backup/restore, troubleshooting, model cards and threat model. Hosted CI NOT TESTED.|
|10 · Release and handoff|PARTIAL|Local development release and physical handoff delivered; outstanding dataset and simulation gates listed in PROJECT_STATUS.md.|
