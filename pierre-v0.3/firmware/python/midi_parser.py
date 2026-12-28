import mido

# The octaves that are fitted. LOWEST_NOTE is the C that board 1, coil 1 plays.
LOWEST_NOTE = 60   # C4
BOARDS      = 1    # boards that have solenoids, one octave each


def note_to_channel(note):
    """Coil channel for a MIDI note, or None if no solenoid plays it.

    Each board plays C to B on coils 1 to 12. The last board also plays the C
    above on coil 13, so one board covers C4 to C5 (60 to 72).
    """
    octave, semitone = divmod(note - LOWEST_NOTE, 12)
    if 0 <= octave < BOARDS:
        return octave * 16 + semitone
    if octave == BOARDS and semitone == 0:
        return (BOARDS - 1) * 16 + 12
    return None


def parse_midi(filepath):
    """List of {'time': seconds, 'solenoid': channel, 'loudness': 0 (release) to 127}."""
    events = []
    current_time = 0.0
    holding = {}   # channel -> how many parts of the music hold that key

    for msg in mido.MidiFile(filepath):
        current_time += msg.time  # mido already converts ticks to seconds here

        if msg.type not in ('note_on', 'note_off'):
            continue
        channel = note_to_channel(msg.note)
        if channel is None:
            continue

        loudness = msg.velocity if msg.type == 'note_on' else 0
        count = holding.get(channel, 0) + (1 if loudness else -1)
        holding[channel] = max(count, 0)
        if not loudness and count > 0:
            continue   # another part of the music still holds this key

        events.append({'time': current_time, 'solenoid': channel, 'loudness': loudness})

    return events
