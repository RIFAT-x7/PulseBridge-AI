# Research model cards · December 4, 2026

## Recording-site cardiac classifier — COMPLETE for local research inference

This model estimates one auscultation site's annotated murmur class. The supervised unit is a whole recording. The browser can show its result only to an assigned reviewer after recording quality passes. This model has no validated diagnostic, triage, or treatment use.

The official CirCor 1.0.3 archive (471,283,852 bytes) passed checks on all 10,434 entries in the publisher's manifest. Its SHA-256 is `8c8126c36f3b566b898a4d16f78e2370790fe2eec85a0ac30f7cb2109b23616d`. Across 942 labeled visits there were 695 Absent, 179 Present and 68 Unknown annotations. There were 3,163 recordings. All contributed to encounter representations. The site task excluded 273 recordings without an explicit site target.

|Partition|Grouped people|Absent site recordings|Present site recordings|
|---|---:|---:|---:|
|Training|494|1,427|310|
|Validation|162|503|79|
|Held out|160|461|110|

The site CNN achieved validation macro F1 of 0.6804, compared with 0.6409 for logistic regression. Epoch three was retained. PyTorch 2.8.0+cpu trained both CNNs on this host with batch size 32. Its CUDA build field was empty and `cuda.is_available()` was false. The site model's compressed weights occupy 6,404 bytes. Its NumPy CPU scorer took a median 0.748 ms over 32 precomputed validation images. The baseline used 1,640 bytes and 0.072 ms. This timing excludes feature calculation, storage, DSP and transport.

**Held-out site recordings.** Accuracy 0.7811, balanced accuracy 0.7121, macro F1 0.6862. With actual labels as rows, the confusion matrix in Absent, Present order was `[[380, 81], [44, 66]]`. Of 110 annotated Present recordings, the classifier missed 44.

|Class|Precision|Sensitivity / recall|Specificity|
|---|---:|---:|---:|
|Absent|0.8962|0.8243|0.6000|
|Present|0.4490|0.6000|0.8243|

On full-length, eligible site recordings before session DSP gating, 458 of 571 met the fixed 0.60 model-score threshold. Accuracy in that subset was 0.8319. Ten-bin expected calibration error was 0.0880 and multiclass Brier score was 0.3309. The scores are uncalibrated outputs. [Full metrics, per-bin counts and training trace](reports/heart.json)

**Twenty-second deployment replay.** We used the first 20 seconds of held-out recordings with at least 20 seconds of natural audio. Of 571, 192 were too short. Of the 379 eligible excerpts, the application's DSP gate rejected nine. Of the 370 model calls, 318 returned labels and 52 abstained. Accuracy among those 318 was 0.8616. This selective result depends on duration, quality and confidence and cannot replace the full-cohort benchmark. The model call including feature extraction and weight loading took a median 12.20 ms and p95 17.74 ms on CPU, excluding the preceding DSP stage. In the 1,737 site-labeled training recordings, the 20–600 Hz band retained a median 82.0% of Welch power (10th–90th percentiles 54.0–93.1%). The band discards appreciable energy for some recordings; these observations do not establish clinical suitability. Reproduce this audit with `python -m ml.field_audit`. [Aggregate audit](reports/heart-field-audit.json)

## Cardiac encounter classifier — COMPLETE for offline research evaluation

The separate encounter model pools site recordings and predicts the expert encounter annotation. Unknown is a genuine dataset label. Operational abstention is a separate outcome. The recording UI has only one site per exam and uses the recording-site classifier.

|Partition|Grouped people|Absent encounters|Unknown encounters|Present encounters|
|---|---:|---:|---:|---:|
|Training|525|418|34|116|
|Validation|172|145|12|25|
|Held out|175|132|22|38|

Of 942 encounters, 140 had an Additional ID linking to another encounter. After grouping links and identical WAV checksums, 872 patient groups appeared in exactly one split each. Both cardiac tasks use the same visit assignments. Per-encounter evaluation weights each observed visit once. Within-person repeated visits remain correlated within a partition.

The selected logistic regression reached validation macro F1 0.5004, versus 0.4644 for the CNN. Compressed weights consumed 2,194 versus 6,682 bytes. Median scorers took 0.052 versus 0.443 ms on 32 precomputed images. The held-out encounter results were accuracy 0.5833, balanced accuracy 0.5465, macro F1 0.4984 and PhysioNet murmur-weighted accuracy 0.5670. These figures come from a patient-independent partition of the public data. Official challenge leaderboard evaluation uses a separate hidden cohort.

|Class|Precision|Sensitivity / recall|Specificity|
|---|---:|---:|---:|
|Absent|0.8247|0.6061|0.7167|
|Unknown|0.2326|0.4545|0.8059|
|Present|0.4231|0.5789|0.8052|

The confusion matrix in Absent, Unknown, Present order was `[[80, 27, 25], [7, 10, 5], [10, 6, 22]]`. The raw score met 0.60 for 98 of 192 encounters, with accuracy 0.5918 in that subset. Ten-bin expected calibration error was 0.1090 and multiclass Brier score was 0.5750. [Full metrics, per-bin counts and training trace](reports/heart-patient.json)

**Limits for both cardiac models.** The public dataset reflects the CirCor acquisition equipment, population and recording practice. The model has not been validated on Bangladesh recordings, a physical PulseBridge device, or emergency presentations. Unknown recall and precision were low. Single-site predictions cannot exclude murmurs at another site. Equal pooling may obscure a brief or highly localized sound. Synthetic replay only demonstrates software function. Original consent, data access, labeling and local-use assumptions are documented in [dataset records](DATASETS.md).

## Hult Prize respiratory cycle model

**December 11, 2026 deployment check.** The installed contest-derived model scored a synthetic 3.5-second cycle at 0.3029 and abstained at 0.60. The held-out evaluation below covers the derived cohort. The strict official importer still stops at the disputed source name. Performance on physical PulseBridge microphone recordings remains NOT TESTED.

**COMPLETE for local research inference, NOT TESTED on custom hardware.** The opt-in `python -m ml.contest_lung prepare` and `python -m ml.contest_lung train` commands use a distinct derived cohort under `.data/ml/contest-lung-v1`. The archive and organizer split remain pinned. The unmatched equipment names and the 13 overlapping train-side recordings are listed in the private exclusions receipt. Three short annotations are retained in that receipt. The strict importer continues to reject the unresolved official pair.

|Partition|People|Recordings|Annotated / eligible cycles|
|---|---:|---:|---:|
|Train|61|431|3,291 / 3,289|
|Validation|16|94|723 / 723|
|Held out|49|381|2,756 / 2,755|

Group intersections are empty. Validation macro F1 was 0.3514 for logistic regression and 0.3735 for the CNN. The validation-selected CNN reached held-out macro F1 0.2488, balanced accuracy 0.2932 and ICBHI-style score 0.2939 on eligible cycles. All 2,755 eligible examples scored below 0.60. The prototype can demonstrate a genuine finite score and abstention. No positive acoustic classifications were observed at the deployment threshold on this evaluation. No disease-detection or clinical accuracy claim follows.

The deployed model ID is `844ab1a1c35e`. Its manifest and NumPy weights are private under `.data/models/lung`. The four labels in runtime order are Neither, Wheezes, Crackles and Both. The deployed UI handles complete reviewer-marked cycles. Use `python -m ml.contest_replay` in the service environment to reproduce the private research replay.

## Historical official-dataset gate

The four acoustic targets are Neither, Wheezes, Crackles and Both. They describe one manually annotated respiratory cycle. The parser, patient-disjoint official split validation, four-class classical/CNN training, safe serialization and abstention were exercised with synthetic fixtures. Both candidates trained only within a disposable test directory for that smoke test. Real respiratory model metrics, filter coverage, generalization and inference latency are **NOT TESTED**.

On December 5 the recovered split was verified. Keeping the 381 published test recordings excludes 13 development recordings from two overlapping patients. Read-only inspection of the complete Harvard replication ZIP verified 920 annotated recordings and all 6,898 cycles. One equipment field differs between the archive and split. Full reconciliation, grouped validation and real model evaluation remain pending. [Access evidence and manual recovery](DATASETS.md)
