import sys
import time
from pathlib import Path

from midi_parser import parse_midi
from pierre_link import PierreLink

SERIAL_PORT = '/dev/ttyACM0'  # Windows: 'COM3' | Mac: '/dev/cu.usbmodem...'
MIDI_FILE   = Path(__file__).parent / 'songs' / 'ode_to_joy_one_octave.mid'


def play_song(filepath, port=SERIAL_PORT):
    print(f"Parsing {filepath}...")
    events = parse_midi(filepath)
    print(f"Found {len(events)} events, connecting to {port}...")

    # Waits for the Uno to say it is ready. Leaving this block for any reason,
    # including Ctrl+C or an error, releases every key.
    with PierreLink(port) as piano:
        print(f"Connected to {piano.info}. Playing...")
        song_start = time.monotonic()

        for event in events:
            wait = song_start + event['time'] - time.monotonic()
            if wait > 0:
                time.sleep(wait)

            if event['loudness']:
                piano.note_on(event['solenoid'], event['loudness'])
            else:
                piano.note_off(event['solenoid'])

        time.sleep(0.3)  # let the last notes finish

    print("Done.")


if __name__ == '__main__':
    # python main.py [song.mid] [port]
    play_song(sys.argv[1] if len(sys.argv) > 1 else MIDI_FILE,
              sys.argv[2] if len(sys.argv) > 2 else SERIAL_PORT)
