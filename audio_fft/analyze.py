"""Download a YouTube video's audio and extract the dominant notes being played.

Usage:
    python audio_fft/analyze.py <youtube_url> [--method simple|library] [--top-n 3]
"""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from download import download_audio
from pitch_extract import extract

OUTPUT_DIR = Path(__file__).parent / "output"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("--method", choices=["simple", "library"], default="simple")
    parser.add_argument("--top-n", type=int, default=3, help="Max simultaneous notes per time window")
    return parser.parse_args()


def print_events(events):
    by_time = {}
    for e in events:
        by_time.setdefault(round(e["time"], 3), []).append(e)

    for time in sorted(by_time):
        notes = ", ".join(f"{e['note']} ({e['freq']:.1f}Hz)" for e in by_time[time])
        print(f"t={time:7.3f}s  {notes}")


def write_csv(events, path):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["time", "freq", "note", "magnitude"])
        writer.writeheader()
        writer.writerows(events)


def plot_spectrogram(audio_path, events, path, sr=22050):
    import librosa
    import librosa.display

    y, sr = librosa.load(str(audio_path), sr=sr, mono=True)
    D = librosa.amplitude_to_db(np.abs(librosa.stft(y)), ref=np.max)

    fig, ax = plt.subplots(figsize=(12, 6))
    librosa.display.specshow(D, sr=sr, x_axis="time", y_axis="log", ax=ax)

    times = [e["time"] for e in events]
    freqs = [e["freq"] for e in events]
    ax.scatter(times, freqs, s=8, c="red", marker="x", label="detected notes")

    ax.set_title(f"Spectrogram with detected notes ({audio_path.name})")
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    args = parse_args()
    OUTPUT_DIR.mkdir(exist_ok=True)

    print(f"Downloading audio from {args.url} ...")
    audio_path = download_audio(args.url)
    print(f"Downloaded: {audio_path}")

    print(f"Extracting notes (method={args.method}) ...")
    events = extract(audio_path, method=args.method, top_n=args.top_n)
    print(f"Found {len(events)} note events.\n")

    print_events(events)

    stem = f"{audio_path.stem}_{args.method}"
    csv_path = OUTPUT_DIR / f"{stem}.csv"
    plot_path = OUTPUT_DIR / f"{stem}_spectrogram.png"

    write_csv(events, csv_path)
    print(f"\nWrote CSV: {csv_path}")

    plot_spectrogram(audio_path, events, plot_path)
    print(f"Wrote spectrogram: {plot_path}")


if __name__ == "__main__":
    main()
