"""Resynthesize FFT-extracted notes as piano audio via a GM soundfont (fluidsynth).

Every note is triggered at the same fixed velocity (on/off only, no dynamics)
to match how the physical solenoid-driven piano bot will actually play.

Usage:
    python audio_fft/play_notes.py <csv_path> [--start 0] [--duration 20] [--velocity 100] [--play]
"""

import argparse
import csv
import math
import subprocess
from pathlib import Path

import fluidsynth
import numpy as np
from scipy.io import wavfile

SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SAMPLE_RATE = 44100

# Must match the hop_size/sr defaults in pitch_extract.py, since the CSV's
# time column advances in these steps.
HOP_DURATION = 1024 / 22050
GAP_THRESHOLD = HOP_DURATION * 1.5
MIN_SEGMENT_DURATION = HOP_DURATION * 2

OUTPUT_DIR = Path(__file__).parent / "output"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="CSV produced by analyze.py")
    parser.add_argument("--start", type=float, default=0.0, help="Start offset into the CSV, in seconds")
    parser.add_argument("--duration", type=float, default=20.0, help="Seconds to resynthesize (0 = all)")
    parser.add_argument("--velocity", type=int, default=100, help="Fixed MIDI velocity for every note")
    parser.add_argument(
        "--program", type=int, default=4,
        help="GM soundfont program number (0=Acoustic Grand Piano, 4=Electric Piano 1, "
             "5=Electric Piano 2, 2=Electric Grand Piano, 6=Harpsichord, 7=Clavinet)",
    )
    parser.add_argument("--play", action="store_true", help="Play the rendered WAV after rendering")
    return parser.parse_args()


def load_events(csv_path, start, duration):
    events = []
    with open(csv_path) as f:
        for row in csv.DictReader(f):
            t = float(row["time"])
            if t < start:
                continue
            if duration and t > start + duration:
                break
            events.append({"time": t - start, "freq": float(row["freq"])})
    return events


def build_segments(events):
    """Collapse per-frame pitch detections into (midi, onset, offset) note segments."""
    by_midi = {}
    for e in events:
        midi = round(69 + 12 * math.log2(e["freq"] / 440.0))
        by_midi.setdefault(midi, []).append(e["time"])

    segments = []
    for midi, times in by_midi.items():
        times = sorted(times)
        seg_start = prev = times[0]
        for t in times[1:]:
            if t - prev > GAP_THRESHOLD:
                if prev - seg_start >= MIN_SEGMENT_DURATION:
                    segments.append((midi, seg_start, prev + HOP_DURATION))
                seg_start = t
            prev = t
        if prev - seg_start >= MIN_SEGMENT_DURATION:
            segments.append((midi, seg_start, prev + HOP_DURATION))
    return segments


def render(segments, velocity, program):
    fs = fluidsynth.Synth(samplerate=SAMPLE_RATE)
    sfid = fs.sfload(SOUNDFONT)
    fs.program_select(0, sfid, 0, program)

    note_events = []
    for midi, on_t, off_t in segments:
        note_events.append((on_t, "on", midi))
        note_events.append((off_t, "off", midi))
    note_events.sort(key=lambda e: (e[0], e[1] == "on"))  # offs before ons at the same instant

    chunks = []
    current_sample = 0
    for t, kind, midi in note_events:
        target_sample = int(t * SAMPLE_RATE)
        if target_sample > current_sample:
            chunks.append(fs.get_samples(target_sample - current_sample))
            current_sample = target_sample
        if kind == "on":
            fs.noteon(0, midi, velocity)
        else:
            fs.noteoff(0, midi)

    chunks.append(fs.get_samples(int(2 * SAMPLE_RATE)))  # tail for release/reverb
    fs.delete()

    return np.concatenate(chunks).reshape(-1, 2)


def main():
    args = parse_args()
    csv_path = Path(args.csv_path)
    duration = None if args.duration == 0 else args.duration

    events = load_events(csv_path, args.start, duration)
    print(f"Loaded {len(events)} raw detections")

    segments = build_segments(events)
    print(f"Built {len(segments)} note segments")

    audio = render(segments, args.velocity, args.program)

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / f"{csv_path.stem}_resynth.wav"
    wavfile.write(out_path, SAMPLE_RATE, audio.astype(np.int16))
    print(f"Wrote {out_path}")

    if args.play:
        subprocess.run(["ffplay", "-nodisp", "-autoexit", str(out_path)])


if __name__ == "__main__":
    main()
