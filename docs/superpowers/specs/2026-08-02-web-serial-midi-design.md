# Web Serial MIDI streaming for PIERRE

Date: 2026-08-02

## Problem

`index.html` is a static mockup of the PIERRE piano UI (song library list, LOAD/PLAY/STOP buttons) with no real behavior. Separately, `python/main.py` + `python/midi_parser.py` already implement the real thing from the command line: parse a `.mid` file with `mido`, and stream `[solenoid_index, state]` byte pairs over serial at 115200 baud, timed to real playback, to `firmware/piano_bot/src/main.cpp` (which just writes each pair straight to a solenoid pin).

Goal: port that Python behavior into the browser using the Web Serial API, wired into the existing mockup UI, so playing a song is "open `index.html`, pick a song, hit play" instead of running a Python script by hand. MIDI files live in the user's Downloads folder.

## Non-goals

- No visual redesign — the current `index.html` already matches the reference screenshot.
- No changes to `firmware/piano_bot/src/main.cpp` or its wire protocol.
- No Firefox/Safari support — Web Serial is Chromium-only, same constraint the project already has.
- No build step or external project structure — stays a single `index.html`.

## Design

### Dependencies

- `@tonejs/midi` via CDN script tag (same pattern as the existing Tailwind CDN include). Parses `.mid` binary into tempo-aware note events (`time`/`duration` in seconds, already accounting for tempo-change meta events), removing the need to hand-roll MIDI tick/tempo math in JS.

### Downloads folder access

- The first user interaction that needs a file (clicking a song row, or LOAD) triggers `window.showDirectoryPicker({ startIn: 'downloads' })` if we don't already have a granted directory handle.
- The `FileSystemDirectoryHandle` is cached in IndexedDB (single fixed key) so page reloads don't require re-picking. On load, silently `queryPermission({mode:'read'})` the stored handle; if still `'granted'`, reuse it without prompting. If not, wait for the next user gesture to re-request.
- Once we have folder access, scan it once for `.mid`/`.midi` files and build a normalized-name → `FileSystemFileHandle` map. Normalization: lowercase, strip diacritics and punctuation, collapse whitespace. This lets "Für Elise" in the song list match `Fur Elise.mid`, `für_elise.mid`, etc.

### Song selection

- Clicking a song row: keeps existing highlight behavior, and additionally looks up a matching file via the normalized-name map.
  - Found → read file, parse with `@tonejs/midi`, set `roll-status` text to `ROLL LOADED`.
  - Not found → `roll-status` text to `SONG NOT FOUND`.
- LOAD button: manual override. Opens a one-off `showOpenFilePicker({ startIn: 'downloads', types: [...midi] })` so any `.mid` file can be loaded regardless of whether its name matches a library entry.

### Note → solenoid mapping

Carried over exactly from `python/midi_parser.py`:

```
MIDI note 60 (C4) .. 72 (C5)  ->  solenoid index 0..12
```

Notes outside that range are dropped (matches existing Python behavior — no error, no transposition).

### Event list construction

From the parsed `@tonejs/midi` `Midi` object, flatten `tracks[].notes[]` (merging all tracks, matching how `mido`'s `for msg in mid` interleaves tracks by absolute time) into `{time, solenoid, state}` pairs:

- Each `Note` (with `.time`, `.duration`, `.midi`) in range produces a `state: 1` event at `time` and a `state: 0` event at `time + duration`.
- Sort ascending by `time`; ties broken with `state: 0` (note-off) before `state: 1` (note-on) for the same solenoid, to avoid relay chatter/overlap on simultaneous events.

### Playback (PLAY button)

- Lazy serial connect: if no port is open yet, first try `navigator.serial.getPorts()` (returns previously user-authorized ports without a prompt) and reuse one if found; otherwise `navigator.serial.requestPort()` to prompt. Either way, `port.open({ baudRate: 115200 })` follows. `roll-status` shows `CONNECTING...` during this step.
- The opened port + writer are kept alive for the rest of the page session (not reopened per play) — avoids re-triggering the Arduino's DTR-driven reset on every song.
- Steps through the sorted event list using `setTimeout`, writing each `[solenoid, state]` as a 2-byte `Uint8Array` via the writer — identical wire format to `python/main.py` and `firmware/piano_bot/src/main.cpp`.
- `roll-status` shows `PLAYING` during playback, reverts to `ROLL LOADED` when the song ends naturally.

### STOP button

- Cancels the pending `setTimeout` chain.
- Writes all-off (`[i, 0]` for `i` in 0..12) to the serial port, matching the Python script's end-of-song cleanup.

### Error handling

All error/status states reuse the existing `roll-status` text element (no new UI chrome, per the CLAUDE.md rule against adding elements not present in the reference photo):

| State | Text |
|---|---|
| Nothing loaded | `NO ROLL LOADED` |
| File loaded, ready | `ROLL LOADED` |
| Song clicked, no matching file in Downloads | `SONG NOT FOUND` |
| Serial handshake in progress | `CONNECTING...` |
| Streaming | `PLAYING` |
| Serial connect/write failure | `SERIAL ERROR` |
| Directory picker denied/cancelled | `NO ROLL LOADED` (unchanged; user can retry via LOAD or another song click) |

### Testing

No existing test harness for the frontend. Verification is manual, against real hardware:

1. Load `index.html` in Chrome, grant Downloads folder access, confirm song list auto-matches at least one real `.mid` file present in Downloads.
2. Click PLAY, confirm the native "select a serial port" dialog appears, select the Arduino, confirm `roll-status` transitions `CONNECTING...` → `PLAYING`.
3. Confirm solenoids fire audibly/visibly in time with the loaded song.
4. Click STOP mid-song, confirm playback halts and all solenoids de-energize.
5. Reload the page, confirm the Downloads folder permission is remembered (no re-prompt) and the previously-connected serial port can be reused via a fresh PLAY click.
