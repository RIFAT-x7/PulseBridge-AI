# Dataset provenance and recovery

## CirCor DigiScope

Oliveira J, Renna F, Costa P, Nogueira M, Oliveira AC, Elola A, Ferreira C, Jorge A, Rad AB, Reyna M, Sameni R, Clifford G, Coimbra M (2022). The CirCor DigiScope Phonocardiogram Dataset, version 1.0.3, PhysioNet, DOI 10.13026/tshs-mw03. The publisher designates this version open access under the Open Data Commons Attribution License 1.0. Cite the data and its authors when reporting results. The archive includes LICENSE.txt. [Publisher and license](https://physionet.org/content/circor-heart-sound/1.0.3/)

The downloader retrieves the official ZIP and a separate publisher checksum inventory. It pins the hash of that inventory and verifies all archive entries against it. It retains the ZIP, file inventory, acquisition digest, and private case-level metadata under `.data/ml/`. Interrupted downloads use a Range request when supported. The extractor uses temporary files and checks ZIP entry paths. After an integrity failure, inspect the named input, replace the affected local archive from the publisher, and rerun acquisition.

The comparison benchmark is Reyna et al. (2023), Heart Murmur Detection from Phonocardiogram Recordings, PhysioNet Challenge 2022, version 1.0.0, DOI 10.13026/t49p-5v35. Its challenge package uses CC BY 4.0. The hidden organizer test set is unavailable to this prototype. The local encounter score implements the published 5/3/1 murmur weighting. Challenge 2016 v1.0.0 uses Open Data Commons Attribution 1.0 and a different task; its recordings were excluded. [2022 resources](https://physionet.org/content/challenge-2022/1.0.0/) · [Scoring](https://moody-challenge.physionet.org/2022/) · [2016 resources](https://physionet.org/content/challenge-2016/1.0.0/)

## ICBHI 2017

Rocha BM et al. (2019), An open access database for the evaluation of respiratory sound classification algorithms, Physiological Measurement 40, 035001. The organizers offer the corrected archive for research use and request attribution. No standalone redistribution license was verified. Retain the files locally. Their database includes cycle boundaries and separate crackle and wheeze flags. [Organizer](https://bhichallenge.med.auth.gr/) · [Inventory](https://bhichallenge.med.auth.gr/node/51)

On December 4, the Windows TLS client repeatedly returned `SEC_E_CERT_EXPIRED` for the official archive. The University of Coimbra AI4U page offers an institutional alternative and states that download requires login. A direct TLS connection to that site also timed out on this workstation. The authors' release announcement points to the AUTH organizer. [Coimbra catalog](https://ai4eu.dei.uc.pt/respiratory-sounds-dataset/) · [Rocha's announcement](https://www.auditory.org/mhonarc/2018/msg00007.html)

Harvard Dataverse has a secondary deposit by Zhiqiang Sun. Wang and Sun's replication paper explicitly identifies their copy of the raw archive. The public API returned release V1, a CC0 1.0 record, one unrestricted file named ICBHI_final_database.zip, 1,978,998,275 bytes, file ID 7127117 and repository MD5 f6a5d0ea40bbcd25e17754f9d5ddae48. There was no separate split file in the record listing. A repository checksum verifies transfer against that deposit; it does not authenticate equivalence to the original corrected release. The deposit's CC0 field is the secondary depositor's statement. Preserve the creators' research-use scope and attribution. [Dataverse record](https://doi.org/10.7910/DVN/HT6PKI) · [Depositors' paper](https://doi.org/10.1186/s13634-024-01148-w)

On December 5 the owner confirmed they will obtain the ZIP through Harvard. Prior authorization covers local research. The previous automated download was rejected by security review. An earlier attempt left a separate 61,362,587-byte partial file under ignored storage. Leave it separate from the import. The current Dataverse guide directs a guest to open the V1 record, select the ZIP in **Files** and choose **Access File → Download**. Harvard requires guests to agree to the applicable dataset terms and acknowledge its community norms. The owner handles any guest agreement or guestbook displayed there. The live record presented a JavaScript verification page to the documentation reader. File size, ID, license and MD5 above come from the previous V1 metadata inspection. [Download guide](https://guides.dataverse.org/en/latest/user/find-use-data.html#download-files) · [Harvard terms](https://support.dataverse.harvard.edu/harvard-dataverse-general-terms-use) · [Community norms](https://dataverse.org/best-practices/dataverse-community-norms)

The previous session recovered the organizer split from its September 15, 2026 archived snapshot. Its 27,219 local bytes match pinned SHA-256 `5afa11096c3988d8aaefa5164c053c873f718e730fbb286d482f516b01f05c52`. An independent recount found 920 unique recording names and 126 people. The publisher assigns 539 recordings to training and 381 to test. Two people appear on both sides. Preserve all 381 test recordings from 49 people and exclude the overlapping 13 development recordings. This leaves 526 development recordings from 77 people before grouped validation and cycle eligibility checks. Identical waveform file digests also link groups. Any remaining cross-split group stops preparation. Keep case-level exclusions in ignored storage. [Organizer and correction notice](https://bhichallenge.med.auth.gr/) · [Split listing](https://bhichallenge.med.auth.gr/node/51)

The owner reports obtaining the archive via Harvard. On December 5 the complete ZIP was found at `.data/ml/downloads/icbhi.zip`. Both the length and V1 MD5 above match. SHA-256 is `e34e9913c43ee9da62af4faa7335d8eda7ce9883c315b69b07cfcbde28650e4c`. An in-place read checked the CRCs of all 1,843 file entries, paired every WAV with its annotations and verified the four class totals and all cycle intervals within the parser's 20 ms tolerance.

**Recording reconciliation is BLOCKED.** Exactly 919 of 920 recording stems match the pinned split. The remaining training entry shares the same patient, recording index, site and acquisition mode, but the ZIP specifies `LittC2SE` and the split specifies `Meditron`. Both inventories contain the corrected forms of all 91 names in the ZIP's correction list. The discrepancy is outside that list. Its patient is absent from the test cohort. A decoded-PCM duplicate check found zero cross-split matches among the retained recordings with exact names. Resolve the unmatched entry with creator evidence before writing out audio or fitting a model. The acquire command below extracts files and is pending that reconciliation.

```powershell
.venv-ml/Scripts/python -m ml.acquire lung --archive-origin https://doi.org/10.7910/DVN/HT6PKI --split-origin https://web.archive.org/web/20260915113036id_/https://bhichallenge.med.auth.gr/sites/default/files/ICBHI_final_database/ICBHI_challenge_train_test.txt
.venv-ml/Scripts/python -m ml.prepare lung
```

Acquisition checks the Harvard byte count and MD5 before extraction, reads ZIP CRCs, and records SHA-256 for the archive and imported files. Preparation compares the recording names with the recovered split, reads the paired annotations, checks cycle bounds and verifies the organizer's class totals across all 6,898 cycles. The expected counts are 3,642 neither, 1,864 crackles, 886 wheezes and 506 both. Reconcile any differences against the organizer's list of 92 corrected equipment filenames before proceeding. The depositor's checksum alone cannot establish equivalence of every sample to the original release. [Organizer description](https://bhichallenge.med.auth.gr/)

After provenance, annotation and split checks pass, run `python -m ml.train lung`, `python -m ml.evaluate lung` and `python -m ml.lung_audit` in the ML environment. Training checks the prepared manifest, features, split and acquisition record against the preparation digests. Preserve the source and evaluation receipts with the private checkpoints. As of December 5 the remaining dataset check is the equipment-suffix discrepancy above. There are no real respiratory model results.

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
