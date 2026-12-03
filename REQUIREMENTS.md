# Acceptance and traceability
|ID|Requirement|Implementation destination|Verification|
|---|---|---|---|
|R1|Authenticated synthetic users, consent, object ownership, audit|backend|Service role and cross-user tests|
|R2|Stable device identity, SHA-256, one recording per examination, durable ACK|backend, simulator, firmware|Upload, conflict and recovery tests|
|R3|Bilingual guided patient and reviewer workflow, audio, charts, feedback and export|frontend, backend|Components and browser journey|
|R4|Validated originals, exploratory filtering, quality before inference, optional pulse|dsp, backend|Numerical fixtures and job recovery|
|R5|Authorized data, integrity manifests, patient-disjoint splits|ml|Parser and split tests|
|R6|Independent models, weights, actual benchmark metrics and abstention|ml|Train and evaluate on real held-out examples|
|R7|ESP32-S3 simulation and hardware firmware|firmware|Host tests, both builds, Wokwi run separately|
|R8|Physical handoff, calibration, preliminary CAD|firmware, cad, docs|Document review; physical tests deferred|
|R9|Local setup, service lifecycle, CI, backup and restore|scripts, config, .github|Install, launch and recover a disposable instance|
|R10|Research scope, privacy, data retention and release evidence|docs|Reconcile test, training and hardware records|
