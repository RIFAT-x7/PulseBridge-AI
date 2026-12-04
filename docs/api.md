# Local API and device protocol
The version prefix is /api/v1. Development serves the machine-readable OpenAPI schema at /openapi.json and an offline reference at /docs. A snapshot is included in [openapi.json](openapi.json). The browser uses an expiring HttpOnly cookie. A device uses a revocable bearer token.

|Resource|Operations|Access|
|---|---|---|
|/auth/login, /auth/logout, /me|POST credentials, POST logout, GET current identity|Browser|
|/consent|POST accepted=true|Patient|
|/devices, /devices/{id}|GET list, POST register, DELETE revoke|Owner|
|/exams|POST device, mode, site, duration; GET history or assigned queue|Patient creates, both roles read|
|/exams/{id}|GET metadata, status, reviews, quality, previews, pulse, inference and audit filtered by role|Owner or assigned reviewer|
|/device/assignment|GET exam object or null|Active device|
|/exams/{id}/recordings/{uuid}|PUT raw WAV and SHA-256|Assigned active device|
|/exams/{id}/import|PUT approved exact-duration audio/wav|Patient with manual device|
|/exams/{id}/simulate and /sync|POST accelerated managed capture with offline flag, POST retry|Owner|
|/exams/{id}/audio|GET with kind=original or processed|Assigned reviewer|
|/exams/{id}/reviews|POST text and repeat boolean|Assigned reviewer|
|/exams/{id}/summary|GET private JSON download|Assigned reviewer|
|/health|GET schema, version and instance marker|Local monitor|

An assignment contains id, mode, site and duration. The device records under a stable UUID and sends Authorization: Bearer, Content-Type: audio/wav and X-Content-SHA256 headers. A virtual device can supply X-Simulated-PPG-BPM. The server calculates its own SHA-256 and checks the PCM contract and expected duration. An acknowledgment has status=accepted, recording_id and sha256. A retry with identical identifiers and bytes returns the same acknowledgment. A mismatch returns 409, an unknown assignment 404, invalid bytes or checksum 422, and invalid credentials 401. Keep the pending WAV until the acknowledgment matches.

Quality is available after analysis. Only detailed assigned-reviewer responses contain signal arrays, experimental pulse and an inference object. Inference status is available, abstained or unavailable. The encounter classifier is evaluated offline on a collection of sites. A single recording uses the site classifier.

The devices endpoint reports local for a managed virtual device or manual importer, recent for an authenticated external device poll within 30 seconds, offline after the heartbeat expires and revoked for an inactive credential. An unsaved capture enters capture_failed and can be retried. An offline capture has a durable file ready to sync.
