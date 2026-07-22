import mido

# MIDI note number to solenoid index (0-12)
# Covers one octave: C4 (60) to C5 (72)
NOTE_TO_SOLENOID = {
    60: 0,   # C4
    61: 1,   # C#4
    62: 2,   # D4
    63: 3,   # D#4
    64: 4,   # E4
    65: 5,   # F4
    66: 6,   # F#4
    67: 7,   # G4
    68: 8,   # G#4
    69: 9,   # A4
    70: 10,  # A#4
    71: 11,  # B4
    72: 12,  # C5
}

def parse_midi(filepath):
    mid = mido.MidiFile(filepath)
    events = []
    current_time = 0.0
    tempo = 500000  # default 120 BPM

    for msg in mid:
        delta_seconds = mido.tick2second(msg.time, mid.ticks_per_beat, tempo)
        current_time += delta_seconds

        if msg.type == 'set_tempo':
            tempo = msg.tempo
            continue

        if msg.type in ('note_on', 'note_off'):
            if msg.note in NOTE_TO_SOLENOID:
                state = 1 if (msg.type == 'note_on' and msg.velocity > 0) else 0
                events.append({
                    'time': current_time,
                    'solenoid': NOTE_TO_SOLENOID[msg.note],
                    'state': state
                })

    return events

