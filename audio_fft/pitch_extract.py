"""Extract the dominant frequencies/notes being played from an audio file.

Two interchangeable methods:
  - "simple":  manual STFT + peak-picking (numpy/scipy only)
  - "library": librosa.piptrack polyphonic pitch detection
"""

import math

import librosa
import numpy as np
from scipy.signal import find_peaks
from scipy.signal.windows import hann

PIANO_FMIN = 27.5    # A0
PIANO_FMAX = 4186.0  # C8

_NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def freq_to_note(freq: float) -> str:
    """Map a frequency in Hz to the nearest 12-TET note name (A4 = 440Hz)."""
    midi = round(69 + 12 * math.log2(freq / 440.0))
    name = _NOTE_NAMES[midi % 12]
    octave = midi // 12 - 1
    return f"{name}{octave}"


def extract(
    audio_path,
    method="simple",
    top_n=3,
    window_size=4096,
    hop_size=1024,
    mag_threshold_ratio=0.15,
    sr=22050,
    fmin=PIANO_FMIN,
    fmax=PIANO_FMAX,
):
    """Return a list of {time, freq, note, magnitude} dicts, ordered by time."""
    y, sr = librosa.load(str(audio_path), sr=sr, mono=True)

    if method == "simple":
        return _extract_simple(y, sr, window_size, hop_size, top_n, mag_threshold_ratio, fmin, fmax)
    if method == "library":
        return _extract_library(y, sr, window_size, hop_size, top_n, mag_threshold_ratio, fmin, fmax)
    raise ValueError(f"Unknown method: {method!r} (expected 'simple' or 'library')")


def _extract_simple(y, sr, window_size, hop_size, top_n, mag_threshold_ratio, fmin, fmax):
    window = hann(window_size)
    freqs = np.fft.rfftfreq(window_size, d=1 / sr)
    band = (freqs >= fmin) & (freqs <= fmax)
    freqs_band = freqs[band]

    events = []
    n_frames = 1 + max(0, (len(y) - window_size) // hop_size)
    for i in range(n_frames):
        start = i * hop_size
        frame = y[start:start + window_size]
        if len(frame) < window_size:
            break

        spec_band = np.abs(np.fft.rfft(frame * window))[band]
        if spec_band.size == 0:
            continue

        peak_idx, _ = find_peaks(spec_band)
        if peak_idx.size == 0:
            continue

        peak_mags = spec_band[peak_idx]
        max_mag = peak_mags.max()
        if max_mag <= 0:
            continue

        keep = peak_idx[peak_mags >= mag_threshold_ratio * max_mag]
        order = np.argsort(spec_band[keep])[::-1][:top_n]
        top_idx = keep[order]

        time = start / sr
        for idx in top_idx:
            freq = freqs_band[idx]
            events.append({
                "time": time,
                "freq": float(freq),
                "note": freq_to_note(freq),
                "magnitude": float(spec_band[idx]),
            })
    return events


def _extract_library(y, sr, window_size, hop_size, top_n, mag_threshold_ratio, fmin, fmax):
    pitches, magnitudes = librosa.piptrack(
        y=y, sr=sr, n_fft=window_size, hop_length=hop_size, fmin=fmin, fmax=fmax,
    )

    events = []
    n_frames = pitches.shape[1]
    for t in range(n_frames):
        mags_col = magnitudes[:, t]
        max_mag = mags_col.max()
        if max_mag <= 0:
            continue

        threshold = mag_threshold_ratio * max_mag
        idx_sorted = np.argsort(mags_col)[::-1]

        time = float(librosa.frames_to_time(t, sr=sr, hop_length=hop_size))
        count = 0
        for idx in idx_sorted:
            if count >= top_n:
                break
            mag = mags_col[idx]
            if mag < threshold:
                break
            freq = pitches[idx, t]
            if freq <= 0:
                continue
            events.append({
                "time": time,
                "freq": float(freq),
                "note": freq_to_note(freq),
                "magnitude": float(mag),
            })
            count += 1
    return events
