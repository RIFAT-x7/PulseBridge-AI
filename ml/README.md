# Reproducing local research models

Run commands from the repository root in a CPython 3.12 virtual environment. The Windows lock records versions actually installed; the web service needs only NumPy and SciPy for inference. The recorded PyTorch wheel is CPU-only on this Windows host. CUDA training is permitted only after a real convolution and backward pass succeeds on the available device. A GPU out-of-memory error retries on CPU with a smaller batch.

```powershell
python -m venv .venv-ml
.venv-ml/Scripts/python -m pip install -r ml/requirements-windows-py312.lock
.venv-ml/Scripts/python -m ml.acquire heart
.venv-ml/Scripts/python -m ml.prepare heart
.venv-ml/Scripts/python -m ml.train heart
.venv-ml/Scripts/python -m ml.train heart-patient
.venv-ml/Scripts/python -m ml.evaluate heart
.venv-ml/Scripts/python -m ml.evaluate heart-patient
.venv-ml/Scripts/python -m ml.field_audit
.venv-ml/Scripts/python -m pytest -q ml/tests --basetemp .data/ml/pytest
```

On Linux use the virtual environment's `bin/python`. Install the corresponding platform wheels for NumPy 2.2.6, SciPy 1.15.3, scikit-learn 1.7.2, torch 2.8.0, threadpoolctl and pytest. For lungs, substitute `lung` in acquire, prepare, train and evaluate once authenticated organizer data and the official split are available. Preparation validates annotation boundaries and patient independence and fails if any class is missing from a split. [Data access and import](DATASETS.md)

### Prediction units

- **Heart site.** One recording is a supervised example only when the patient has an Absent annotation, or the recording's site is explicitly among the person's recorded murmur locations. Other recordings from Present and Unknown encounters have no site-level supervision. The returned Absent or Present label refers only to site-level acoustic evidence.
- **Heart encounter.** A separate exploratory model learns three encounter labels, including the original Unknown annotation. Each recording averages power images from successive two-second intervals, weighted by their frame counts. Every recording with a valid feature image then contributes equally to its encounter image. A grouped benchmark uses the original annotation per visit, including repeat visits. The browser's single recording uses the site model.
- **Lung.** Each four-way label describes one annotated respiratory cycle. A whole-session call returns `annotated_cycle_required` when trained lung weights are installed. Assigned reviewers can mark a cycle against the original recording. Follow the provenance-aware import and overlap exclusions in [the dataset guide](DATASETS.md).

### Fitting and selection

Both cardiac tasks share one partition of the publisher's encounters. Additional ID links and identical WAV files share a patient group before five deterministic stratified group folds are assigned. Fold zero is held out; fold one validates; the other three train. Respiratory evaluation preserves the official test assignments; a group shuffle splits off one fifth of the organizer's training patients for validation. No group, recording or augmentation crosses partitions.

Features use 4 kHz audio and a 256-sample Hann STFT. A 32-band representation covers 20–600 Hz for heart and 80–1950 Hz for lung. The lower respiratory cutoff ceiling fits the 4 kHz model rate. These are engineering choices; clinical or optimal filter settings have not been established. Each heart segment or complete lung cycle is resized in time to 48 frames. The logistic baseline learns from band means, standard deviations and temporal changes. The small two-convolution PyTorch model learns from the full image. Only training examples fit normalization, class weights and model parameters. Only CNN training images receive small log-energy perturbations. The default run caps training at 12 epochs and stops after four epochs without validation macro-F1 improvement.

Validation macro F1 selects the model. A tie favors the smaller weights file. The exported NumPy CNN is checked against PyTorch on validation images before selection. On deployment, the DSP quality gate runs first, followed by artifact integrity, format and score checks. The predeclared score cutoff is 0.60. Reliability bins, Brier score, conventional metrics and score-threshold coverage are reported for held-out evaluation. Under class weighting the raw score can be particularly misleading as a personal risk estimate.

All weights stay in ignored local storage. The running model is identified by its SHA-256 digest. A missing artifact, failed integrity check, unsupported input or low score produces a structured state. Model updates take effect by atomically replacing the metadata pointer after verifying the new weights. The public reports include aggregate statistics. The synthetic waveform tests exercise fitting, serialization, export and abstention only.
