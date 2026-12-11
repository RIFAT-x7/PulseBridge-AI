# Development log

|Milestone|Checkpoint|Outcome|
|---|---|---|
|Local software foundation|`becf385`, `10f7308`|Private examination service, synthetic device transfer, signal analysis and bilingual patient and reviewer workflows.|
|Cardiac research baseline|`5196db9`|Patient-independent CirCor research pipelines with local model evaluation.|
|ESP32 and mechanical preparation|`27f4ee8`|Firmware builds, preliminary enclosure CAD and physical integration plan.|
|Local release rehearsal|`426e4ff`|Synthetic transport and security regressions, Edge journeys and the blank human acceptance package.|
|Contest respiratory inference|`9b149f8`|Explicit ICBHI-derived cohort, patient-disjoint partitions, validation-selected CNN, private deployable weights and a reviewer-cycle replay. All eligible held-out scores fell below the fixed deployment threshold.|
|INMP441 bench preparation|`8cfa351`|ESP32-S3 hardware build with a USB microphone probe and a private authenticated transfer procedure.|
|GitHub continuity|Repository setup|Sanitized source handoff, scoped ignore rules and a private synchronization workflow.|
|Physical bench readiness, December 11, 2026|From `d9ccb89`|COMPLETE in software. Enforced a Boolean pin-verification flag, rebuilt the hardware target, passed 39 native checks and six focused service regressions. Verified the private provisioning helper, SHA-256 replay and reviewer-cycle abstention over loopback HTTPS. Physical bring-up remains NOT TESTED. [Evidence](../firmware/VERIFICATION.md#december-11-contest-bench-readiness)|

The reserved-IP bench update passed a host HTTPS handshake for 192.168.0.107 and rejected a different IP. Disposable-store checks covered new provisioning, DNS-only leaf replacement, retained keys and database, and migration of a device configuration into a separate file. All 39 native firmware checks passed and the hardware target linked. The pinned TLS stack checks the textual SAN, and the updated firmware additionally matches the leaf's four IP SAN bytes before sending credentials.

The next checkpoint is the first physical microphone capture, microSD recording and private Wi-Fi transfer into the reviewer workflow. [Current status](PROJECT_STATUS.md) · [Hardware bring-up](HARDWARE_BRINGUP.md)

December 11 software maintenance corrected the private bench SSID while retaining the existing registration, added pre-registration SSID byte-length checks and aligned the POSIX loopback port probe with the server's restart behavior. [Software verification](verification.md)
