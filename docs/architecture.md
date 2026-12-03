# Architecture and decisions
```mermaid
flowchart LR
  Browser --> API[FastAPI on loopback]
  Virtual[Python virtual device] -->|WAV + device token + checksum| API
  ESP[ESP32 adapter] -->|same upload contract| API
  API --> DB[(SQLite)]
  API --> Store[Private recording store]
  Worker[Persistent analysis worker] --> DB
  Worker --> Store
  Worker --> DSP
  Worker --> ML[Local research model]
```
One installation runs one API process and one background consumer. Store recordings under generated UUIDs, correlate by examination and assigned device, and commit the acknowledgment only after validated bytes reach durable storage. Keep original and processed audio separate. For demo operation issue random per-install credentials to local files and seed synthetic identities. Distribute browser assets on the API origin. Keep all research work offline after authorized downloads. Device timestamps are advisory; server times determine receipt and review order.
