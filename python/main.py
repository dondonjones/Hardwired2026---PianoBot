import serial
import time
from midi_parser import parse_midi

# ── Config ────────────────────────────────────────────────
SERIAL_PORT = 'COM3'       # Windows: 'COM3' | Mac/Linux: '/dev/ttyUSB0'
BAUD_RATE   = 115200
MIDI_FILE   = 'python/songs/ode_to_joy.mid'
# ─────────────────────────────────────────────────────────

def play_song(filepath):
    print(f"Parsing {filepath}...")
    events = parse_midi(filepath)
    print(f"Found {len(events)} events, connecting to {SERIAL_PORT}...")

    with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
        time.sleep(2)  # wait for Arduino to finish resetting
        print("Connected. Playing...")

        song_start = time.time()

        for idx, event in enumerate(events):
            print(f"Event {idx}: {event}", flush=True)

            target_time = song_start + event['time']
            now = time.time()
            if target_time > now:
                sleep_time = target_time - now
                print(f"Sleeping for {sleep_time:.3f}s", flush=True)
                time.sleep(sleep_time)

            ser.write(bytes([event['solenoid'], event['state']]))

        # All solenoids off when song finishes
        print("Song finished, releasing all solenoids...")
        for i in range(13):
            ser.write(bytes([i, 0]))

    print("Done.")

if __name__ == '__main__':
    play_song(MIDI_FILE)

    #debug note: if need to test events are wotking plug into platformIO terminal 'python python/main.py' and check 
    # the output of the events.