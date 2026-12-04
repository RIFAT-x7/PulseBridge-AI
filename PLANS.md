# Execution plan
The release candidate target is December 20, 2026. The project deadline is December 31. Evidence determines readiness.
The December 4 acceptance results for each phase are in TASKS.md. PROJECT_STATUS.md holds the continuation instructions for the blocked respiratory work. The interactive Wokwi check stays local and pending at the user's direction.
|Phase|Dependency|Work and acceptance|Fallback|
|---|---|---|---|
|0 Foundation|Empty workspace|Inspect runtimes, initialize main, record risks, architecture, ownership and traceability.|Use project-local Python and npm tooling.|
|1 Service|0|Migrate SQLite, seed synthetic accounts, enforce sessions, consent, assignment, device ownership and protected storage. Verify permissions and idempotency.|Single local API with serialized writes.|
|2 Devices|1 protocol|Capture deterministic PCM into an offline spool. Retry using stable IDs and validate acknowledgments. Exercise over localhost.|Accelerated capture for tests.|
|3 Interface|1 API|Patient completes consent, guided capture and history. Reviewer plays audio, inspects plots and sends feedback. Build and run browser tests.|Display analysis and connection states while waiting.|
|4 Signals and datasets|0|Validate PCM, extract filtered audio, plots and quality. Verify official dataset provenance, hashes, patient labels and splits.|Restartable acquisition and documented manual import.|
|5 Models|4|Train independent classical and CNN candidates, select on validation, report disjoint held-out results, size and latency.|CPU or unavailable models with precise evidence.|
|6 Inference|1,4,5|Gate protected inference on quality, compatibility and uncertainty. Test artifact loading.|Explicit unavailable state.|
|7 Embedded|2 contract|Build simulated and hardware ESP32 targets, run native logic tests, document simulated peripherals and prepare physical handoff.|Native tests and virtual transport when Wokwi cannot run.|
|8 Integration|1–7|Test successful and interrupted transfers, authorization, numerical faults, bilingual browser use, recovery and reviews.|Record unexecuted cases individually.|
|9 Operations|8|Provide setup, backup, restore, troubleshooting, security and release evidence. Validate fresh start.|Record reproducible continuation steps.|
|10 Release gate|9|Reconcile every requirement, unresolved defects, model metrics and hardware evidence before declaring readiness.|Deliver a development checkpoint if gates remain open.|
