"""Fixed preprocessing shared by training and inference."""
from math import gcd
import numpy as np
from scipy import signal
from scipy.io import wavfile

BANDS, FRAMES, RATE = 32, 48, 4000
BOUNDS = {"heart": (20, 600), "lung": (80, 1950)}


def load(path):
    rate, samples = wavfile.read(path)
    if samples.dtype.kind == "i":
        samples = samples.astype(np.float32) / (-float(np.iinfo(samples.dtype).min))
    elif samples.dtype == np.uint8:
        samples = (samples.astype(np.float32) - 128) / 128
    else:
        samples = samples.astype(np.float32)
    if samples.ndim == 2:
        samples = samples.mean(axis=1)
    return samples, rate


def image_for(mode, samples, rate):
    signal_in = np.asarray(samples, dtype=np.float32)
    if (mode not in BOUNDS or not 4000 <= rate <= 192000 or signal_in.ndim != 1
            or len(signal_in) < rate // 4 or not np.isfinite(signal_in).all()
            or np.max(np.abs(signal_in)) > 1.001 or np.std(signal_in) < 1e-6):
        raise ValueError("Incompatible waveform")
    divisor = gcd(int(rate), RATE)
    pcm = signal.resample_poly(signal_in - signal_in.mean(), RATE // divisor, int(rate) // divisor)
    # Antialias, remove offset and extract in-band STFT bins. No train/test statistics here.
    low, high = BOUNDS[mode]
    frequencies, _, power = signal.spectrogram(pcm, RATE, window="hann", nperseg=256, noverlap=192, detrend=False)
    edges = np.geomspace(low, high, BANDS + 1)
    bands = []
    for left, right in zip(edges[:-1], edges[1:]):
        idx = np.flatnonzero((frequencies >= left) & (frequencies < right))
        if len(idx):
            bands.append(power[idx].mean(axis=0))
        else:
            bands.append(power[np.abs(frequencies - (left + right) / 2).argmin()])
    spectrum = np.log10(np.maximum(np.stack(bands), 1e-14))
    # Duration-normalized respiratory cycles. For heart recordings, integrate segment images
    # over disjoint ~2-second blocks, including the last block weighted by its duration.
    width = 125 if mode == "heart" else spectrum.shape[1]
    total = np.zeros((BANDS, FRAMES), dtype=np.float64)
    for start in range(0, spectrum.shape[1], width):
        block = spectrum[:, start:start + width]
        positions = np.linspace(0, block.shape[1] - 1, FRAMES)
        left = positions.astype(int)
        frac = positions - left
        image = block[:, left] * (1 - frac) + block[:, np.minimum(left + 1, block.shape[1] - 1)] * frac
        total += image * block.shape[1]
    return (total / spectrum.shape[1]).astype(np.float32)


def descriptors(images):
    return np.concatenate([images.mean(-1), images.std(-1), np.abs(np.diff(images, axis=-1)).mean(-1)], axis=1)
