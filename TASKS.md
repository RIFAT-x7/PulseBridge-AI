# Milestones and remaining work
|Phase|State|Completion evidence or next input|
|---|---|---|
|0 · Inspection and planning|COMPLETE|Workstation and tools inspected, main initialized; architecture, requirements and risks recorded.|
|1 · Backend|COMPLETE for local scope|Persistent SQLite transactions, role and assignment checks, private audio, consent, audit and health.|
|2 · Virtual stethoscope|COMPLETE|Executable Python capture and real HTTP upload, multiple devices, simulated/replay signals, durable retries and restart tests.|
|3 · Patient and reviewer interface|COMPLETE for tested software scope|11 component tests and 3 Edge journeys passed. Keyboard recovery and Windows Narrator announcements verified in English and Bangla. Next independent release task is a human language/accessibility walkthrough using synthetic accounts.|
|4 · Datasets and DSP|PARTIAL|Cardiac corpus and DSP previously verified. The importer rejects the real ICBHI suffix mismatch before extraction. Authoritative recording and equipment reconciliation remains BLOCKED.|
|5 · Real model training|PARTIAL|Both cardiac winners and their checkpoints reverified. Respiratory split audited. Training awaits resolution of one archive/split equipment discrepancy.|
|6 · Local inference|COMPLETE for available models|Assigned reviewers can mark a lung cycle, retrieve its quality and persist an unavailable or abstained result. Respiratory real-model acceptance awaits training.|
|7 · Firmware|PARTIAL|Both ESP32 targets and native logic verified. Wokwi interactive execution held local and pending. Physical tests deferred.|
|8 · Fault and integration testing|COMPLETE for executed software scope|See docs/verification.md, frontend/README.md and firmware/VERIFICATION.md for counts and boundaries.|
|9 · Operations and evidence|COMPLETE for local workstation|Setup, start/stop, clean install, private backup/restore, troubleshooting, model cards and threat model. Hosted CI NOT TESTED.|
|10 · Release and handoff|PARTIAL|December 6 software checkpoints recorded. Human usability, creator reconciliation, interactive Wokwi and hosted CI remain open. Physical work is outside the local milestone.|

## December 8 handoff

|Work|State|Owner and next action|
|---|---|---|
|Synthetic device, release security and local shutdown|COMPLETE for tested software|39 synthetic pytest cases, 39 native assertions, 11 frontend component tests and 3 Edge journeys passed. The two-role rehearsal reached patient history and stopped cleanly. [Evidence](docs/verification.md)|
|Human acceptance package|COMPLETE for preparation|Facilitator starts a disposable instance. Bangla speaker and screen-reader user run A1–A10 and record each dimension separately. [Guide](docs/human-acceptance.md) · [Results form](docs/human-acceptance-record.md)|
|Human acceptance decision|NOT TESTED|Testers record wording, actual speech, focus, severity and any assistance. Engineering triages observed failures and returns the affected cases for human retest.|
|Local Wokwi interaction and hosted CI|NOT TESTED|Use a provisioned offline simulator for serial and LED evidence. A hosted run requires authorization and a target repository. No Git remote is configured.|
|ICBHI identity|BLOCKED|Historical organizer splits agree on the published row. A creator-issued mapping or equivalent reference recording evidence is still needed before extraction or training. [Dataset evidence](ml/DATASETS.md)|
