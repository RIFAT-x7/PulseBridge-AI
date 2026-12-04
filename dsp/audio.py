"""Bounded PCM interchange and exploratory signal analysis."""
import io
import math
import struct
import wave

import numpy as np
from scipy import signal

RATE = 16000
MAX_WAV = RATE * 2 * 60 + 4096
BANDS = {"heart": (20, 600), "lung": (80, 2000)}


def read_pcm(data, duration=None):
    if not 44 <= len(data) <= MAX_WAV:
        raise ValueError("WAV size outside supported range")
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE" or int.from_bytes(data[4:8], "little") != len(data) - 8:
        raise ValueError("Incomplete or invalid RIFF container")
    try:
        with wave.open(io.BytesIO(data), "rb") as src:
            frames = src.getnframes()
            if (src.getnchannels(), src.getsampwidth(), src.getframerate(), src.getcomptype()) != (1, 2, RATE, "NONE"):
                raise ValueError("Expected 16 kHz mono PCM16")
            if not 1 <= frames <= 60 * RATE or (duration and frames != RATE * duration):
                raise ValueError("Recording length does not match examination")
            pcm = src.readframes(frames)
            if len(pcm) != frames * 2:
                raise ValueError("Incomplete PCM samples")
            return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
    except (wave.Error, EOFError, struct.error) as exc:
        raise ValueError("Invalid WAV format") from exc


def finite_samples(samples):
    values = np.asarray(samples, dtype=np.float64)
    if values.ndim != 1 or not values.size or not np.isfinite(values).all() or np.max(np.abs(values)) > 1.001:
        raise ValueError("Expected finite normalized mono samples")
    return values


def encode(samples, rate=RATE):
    values = finite_samples(samples)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes(np.rint(values.clip(-1, 32767/32768) * 32768).astype("<i2").tobytes())
    return buf.getvalue()


def resample(samples, source_rate, target_rate=RATE):
    values = finite_samples(samples)
    if not all(isinstance(r, int) and 100 <= r <= 192000 for r in (source_rate, target_rate)):
        raise ValueError("Unsupported sample rate")
    common = math.gcd(source_rate, target_rate)
    return signal.resample_poly(values, target_rate // common, source_rate // common).clip(-1, 1)


def ppg_rate(values, rate):
    values = finite_samples(values)
    if rate < 10 or rate > 1000 or values.size < 5 * rate or np.std(values) < 0.001:
        return None
    peaks, _ = signal.find_peaks(values, distance=max(1, int(0.3 * rate)), prominence=np.ptp(values) * 0.25)
    intervals = np.diff(peaks) / rate
    if intervals.size < 3 or np.std(intervals) > 0.18 * np.mean(intervals):
        return None
    bpm = 60 / np.median(intervals)
    return round(float(bpm), 1) if 35 <= bpm <= 190 else None


def analyze(samples, mode):
    values = finite_samples(samples)
    if mode not in BANDS or values.size < RATE // 4:
        raise ValueError("Unsupported mode or insufficient samples")
    centered = values - values.mean()
    low, high = BANDS[mode]
    filt = signal.butter(4, [low, high], btype="bandpass", fs=RATE, output="sos")
    filtered = signal.sosfiltfilt(filt, centered)
    rms = float(np.sqrt(np.mean(centered**2)))
    peak = float(np.max(np.abs(values)))
    clipping = float(np.mean(np.abs(values) >= 0.995))
    frequency, power = signal.welch(centered, RATE, nperseg=1024)
    total = float(power.sum())
    selection = (frequency >= low) & (frequency <= high)
    in_band = float(power[selection].sum() / max(total, 1e-20))
    transient = float(np.max(np.abs(np.diff(centered))))
    flags = []
    if rms < 0.004:
        flags.append("silence")
    if clipping > 0.005:
        flags.append("clipping")
    if total and in_band < 0.30:
        flags.append("noise")
    if transient > 1.5:
        flags.append("transients")
    score = max(0, 100 - 60 * len(flags))
    usable = not flags
    # Signed extrema retain brief sounds in the preview.
    chunks = np.array_split(filtered, min(len(filtered), 480))
    waveform = [round(float(c[np.argmax(np.abs(c))]), 5) for c in chunks]
    freq, _, spectrum = signal.stft(filtered, RATE, nperseg=512, noverlap=256)
    db = 20 * np.log10(np.maximum(np.abs(spectrum[freq <= high]), 1e-8))
    columns = np.array_split(db, min(160, db.shape[1]), axis=1)
    spectrogram = np.round(np.stack([np.mean(c, axis=1) for c in columns]), 1)
    reference = max(-65.0, float(spectrogram.max()))
    spectrogram = np.clip((spectrogram - reference + 55) / 55, 0, 1).round(3)
    bpm = None
    if mode == "heart" and usable and len(values) >= RATE * 5:
        envelope = np.abs(filtered[:len(filtered)//160*160]).reshape(-1, 160).mean(axis=1)
        envelope -= envelope.mean()
        corr = signal.correlate(envelope, envelope, mode="full", method="fft")[len(envelope)-1:]
        peaks, _ = signal.find_peaks(corr[:151])
        candidates = peaks[(peaks >= 35) & (peaks <= 150)]
        if candidates.size and corr[0] > 0:
            lag = candidates[np.argmax(corr[candidates])]
            if corr[lag] / corr[0] > 0.55:
                bpm = round(6000 / float(lag), 1)
    result = {"quality": {"score": score, "usable": usable, "flags": flags, "rms": round(rms, 6),
              "peak": round(peak, 6), "clipped_fraction": round(clipping, 6), "in_band_fraction": round(in_band, 4),
              "max_sample_step": round(transient, 4), "dc_offset": round(float(values.mean()), 6)},
              "waveform": waveform, "spectrogram": spectrogram.tolist(), "max_frequency_hz": float(freq[freq <= high][-1]),
              "pulse_bpm": bpm, "pulse_method": "experimental_acoustic_periodicity"}
    return result, encode(filtered.clip(-1, 1))
