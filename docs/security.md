# Threat model and research boundary
This local demonstration accepts synthetic data and authorized research recordings. An account with physical access to the workstation, its environment or its private files is inside the trust boundary. An ordinary browser user, a device and an imported WAV are outside it.

|Threat|Implemented control|Residual limitation|
|---|---|---|
|Account guessing or stolen browser session|Argon2id, random credentials per installation, persisted rate window, HttpOnly SameSite cookie, logout and expiry|Demo credential and device-key files are available to the owning OS account|
|Cross-user access or wrong assignment|Check role, patient, reviewer and device per object; bind before upload; validate consent|Provisioning a real clinical team is outside the local demo|
|Cross-site changes or unexpected host|Origin checks, fetch metadata, trusted hosts, same-origin assets, CSP and no public media directory|Local workstation and trusted TLS terminator require separate administration|
|Interrupted or conflicting transfer|Bounded request, strict PCM contract, stable recording ID and SHA-256, transactional record and job, private atomic write|An unreferenced file after a hard crash can require offline reconciliation|
|Invalid recordings or misleading model output|Exploratory quality gate, label scope, score threshold, reviewer permissions and explicit unavailable state|Scores and thresholds lack clinical validation; device and population shift remain open|
|Model corruption|Version, class and preprocessing compatibility checks, hashes, NumPy non-pickle archive|Install only trusted, locally produced weights|
|Loss of source data or credentials|Stopped-service snapshot, manifest checks and restore to a new directory|Backups, research exports, and model folders require separate access and retention controls|

Do not enter personal health information in names, free text, filenames, recordings or log messages. Access logs are off in the local launcher. Audit events carry system IDs and timestamps. The prototype records application events; it provides no tamper-evident regulatory audit facility. Establish retention by data category, permitted access, revocation, breach handling and deletion of backups with the research institution before any participant enrollment.

For a future Bangladesh study, obtain a determination from the responsible ethics body, prepare a participant information sheet and consent in the languages used by participants, validate placement and usability, and determine the current privacy, hosting and intended-use requirements with local specialists. Obtain an appropriate regulatory determination before medical-device claims or distribution. The published DGDA registration guidance addresses intended purpose, software and clinical evaluation. [BMRC ethics guidance](https://www.bmrcbd.org/application_form/EthicalGideline/files/basic-html/page12.html) · [DGDA medical-device guidance](https://dgda.gov.bd/sites/default/files/files/dgda.portal.gov.bd/policies/802ec167_9ba7_4f1b_adde_88871d797f08/2024-02-15-08-52-970321e5d385df48394bdd2d06110efa.pdf)

The local UI provides emergency-care guidance. Anyone experiencing an emergency should seek immediate care. Bangladesh Police lists 999 for emergency services. [Bangladesh Police hotline directory](https://www.police.gov.bd/en/hot_line_number)
