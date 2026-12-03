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
