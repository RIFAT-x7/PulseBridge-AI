# Dataset provenance and recovery

## CirCor DigiScope

Oliveira J, Renna F, Costa P, Nogueira M, Oliveira AC, Elola A, Ferreira C, Jorge A, Rad AB, Reyna M, Sameni R, Clifford G, Coimbra M (2022). The CirCor DigiScope Phonocardiogram Dataset, version 1.0.3, PhysioNet, DOI 10.13026/tshs-mw03. The publisher designates this version open access under the Open Data Commons Attribution License 1.0. Cite the data and its authors when reporting results. The archive includes LICENSE.txt. [Publisher and license](https://physionet.org/content/circor-heart-sound/1.0.3/)

The downloader retrieves the official ZIP and a separate publisher checksum inventory. It pins the hash of that inventory and verifies all archive entries against it. It retains the ZIP, file inventory, acquisition digest, and private case-level metadata under `.data/ml/`. Interrupted downloads use a Range request when supported. The extractor uses temporary files and checks ZIP entry paths. After an integrity failure, inspect the named input, replace the affected local archive from the publisher, and rerun acquisition.

The comparison benchmark is Reyna et al. (2023), Heart Murmur Detection from Phonocardiogram Recordings, PhysioNet Challenge 2022, version 1.0.0, DOI 10.13026/t49p-5v35. Its challenge package uses CC BY 4.0. The hidden organizer test set is unavailable to this prototype. The local encounter score implements the published 5/3/1 murmur weighting. Challenge 2016 v1.0.0 uses Open Data Commons Attribution 1.0 and a different task; its recordings were excluded. [2022 resources](https://physionet.org/content/challenge-2022/1.0.0/) · [Scoring](https://moody-challenge.physionet.org/2022/) · [2016 resources](https://physionet.org/content/challenge-2016/1.0.0/)

## ICBHI 2017

Rocha BM et al. (2019), An open access database for the evaluation of respiratory sound classification algorithms, Physiological Measurement 40, 035001. The organizers offer the corrected archive for research use and request attribution. No standalone redistribution license was verified. Retain the files locally. Their database includes cycle boundaries and separate crackle and wheeze flags. [Organizer](https://bhichallenge.med.auth.gr/) · [Inventory](https://bhichallenge.med.auth.gr/node/51)

On December 4, the Windows TLS client reported `SEC_E_CERT_EXPIRED` for the organizer's homepage and exact archive endpoint. The network-enabled request reached the host. A usable authenticated alternative from the creators was not identified. Real respiratory acquisition, training, performance estimates and deployment remain **BLOCKED** until the endpoint is repaired or the project receives an authorized copy.

For manual import, obtain the corrected `ICBHI_final_database.zip` and `ICBHI_challenge_train_test.txt` through the organizer using verified HTTPS or an authorized offline transfer. Keep the ZIP at `.data/ml/downloads/icbhi.zip` and the official split at `.data/ml/icbhi/ICBHI_challenge_train_test.txt`. Run `python -m ml.acquire lung`, `python -m ml.prepare lung` and `python -m ml.train lung`. With both files in those places acquisition uses them locally. The extractor reads ZIP CRCs and saves SHA-256 digests of all files at import. Local hashes detect later changes; they do not establish publisher authenticity. Confirm offline source and version before importing.

```text
.data/ml/
  downloads/{circor.zip,circor-SHA256SUMS.txt,icbhi.zip}
  circor/<publisher-directory>/training_data.csv
  circor/<publisher-directory>/training_data/*.wav
  icbhi/ICBHI_challenge_train_test.txt
  icbhi/<archive-directory>/*.{wav,txt}
  {circor,icbhi}-integrity.json
  prepared/<task>/{features.npy,manifest.json,dataset.json}
  runs/<task>/{report.json,cnn-best.pt}
.data/models/<task>/{model.json,<digest-prefix>.npz}
```

Each private manifest retains recording, visit and grouped patient keys, split, label, and a site or annotated cycle interval when applicable. Aggregate results can be included in reports. Keep all row-level files and embeddings in ignored storage.
