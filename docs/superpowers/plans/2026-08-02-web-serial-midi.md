# Web Serial MIDI Streaming Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `index.html`'s PLAY/STOP/LOAD/song-list controls actually stream `.mid` files from the user's Downloads folder to the Arduino over Web Serial, replacing the manual `python/main.py` workflow.

**Architecture:** Everything lives inside the existing single `<script>` block in `index.html`. `@tonejs/midi` (CDN) parses `.mid` binaries into tempo-aware note events. The File System Access API grants one-time Downloads-folder access (cached in IndexedDB across reloads) and matches song names to files. `navigator.serial` opens a persistent port and streams 2-byte `[solenoid, state]` pairs timed against the parsed note events — the same wire format `firmware/piano_bot/src/main.cpp` and `python/main.py` already use.

**Tech Stack:** Vanilla JS in `index.html`, Tailwind CDN (already present), `@tonejs/midi` CDN, browser File System Access API, browser Web Serial API, IndexedDB.

## Global Constraints

- Deliverable stays a single `index.html` file — no new `.js`/`.css` files, no build step (per CLAUDE.md).
- No new UI elements beyond what's already in `index.html` — all status feedback reuses the existing `#roll-status` text element (per CLAUDE.md's "don't add content not in the reference photo").
- Wire protocol is fixed and must not change: open serial at baud `115200`, write exactly 2 bytes per event — `[solenoid_index (0-12), state (0 or 1)]` — matching `firmware/piano_bot/src/main.cpp:18-23`.
- Note-to-solenoid mapping is fixed: MIDI note 60 (C4) → solenoid 0, through MIDI note 72 (C5) → solenoid 12. Notes outside 60-72 are silently dropped (matches `python/midi_parser.py:5-19`).
- Chromium-only is an accepted limitation (Web Serial requirement) — no fallback needed for Firefox/Safari.
- `@tonejs/midi` is loaded from `https://cdn.jsdelivr.net/npm/@tonejs/midi/build/Midi.js`, which registers a global `Midi` class (verified: the UMD bundle's `exports.Midi` is assigned onto `window` when loaded via a plain `<script>` tag).

---

### Task 1: Pure helper functions — name normalization, note mapping, event list construction

**Files:**
- Modify: `index.html` (add a `<script src="https://cdn.jsdelivr.net/npm/@tonejs/midi/build/Midi.js"></script>` tag in `<head>`, and add three functions inside the existing inline `<script>` block, after the `countEl.textContent = songs.length;` line)
- Scratch (not committed): `$CLAUDE_JOB_DIR/tmp/test-helpers.mjs`

**Interfaces:**
- Produces:
  - `normalizeSongName(name: string) => string` — lowercased, diacritics-stripped, punctuation-stripped, whitespace-collapsed.
  - `midiToSolenoid(noteNumber: number) => number | null` — maps MIDI note 60-72 to solenoid 0-12, else `null`.
  - `buildEventList(tracks: Array<{notes: Array<{midi: number, time: number, duration: number}>}>) => Array<{time: number, solenoid: number, state: 0|1}>` — flattened, time-sorted (ties: state 0 before state 1).
- Consumes: nothing (pure functions, first task).

- [ ] **Step 1: Write the scratch test file (expected to fail — functions don't exist yet)**

Create `$CLAUDE_JOB_DIR/tmp/test-helpers.mjs`:

```js
import assert from 'node:assert/strict';

assert.equal(normalizeSongName("Für Elise"), "fur elise");
assert.equal(normalizeSongName("Mission: Impossible"), "mission impossible");
assert.equal(normalizeSongName("  Don't   Stop Me Now  "), "don t stop me now");

assert.equal(midiToSolenoid(60), 0);
assert.equal(midiToSolenoid(72), 12);
assert.equal(midiToSolenoid(66), 6);
assert.equal(midiToSolenoid(59), null);
assert.equal(midiToSolenoid(73), null);

const events = buildEventList([
  { notes: [
    { midi: 60, time: 1.0, duration: 0.5 },
    { midi: 61, time: 1.0, duration: 0.2 },
    { midi: 80, time: 0.5, duration: 0.1 }, // out of range, must be dropped
  ]},
  { notes: [
    { midi: 62, time: 1.2, duration: 0.3 },
  ]},
]);
assert.equal(events.length, 6, `expected 6 events (3 valid notes x on+off; out-of-range note drops both its events), got ${events.length}`);
assert.deepEqual(events[0], { time: 1.0, solenoid: 0, state: 1 });
assert.deepEqual(events[1], { time: 1.0, solenoid: 1, state: 1 });
// note off at 1.2 (61's end) and note on at 1.2 (62's start) tie — off must sort first
assert.deepEqual(events[2], { time: 1.2, solenoid: 1, state: 0 });
assert.deepEqual(events[3], { time: 1.2, solenoid: 2, state: 1 });
// two note-offs tie at 1.5 (60's end, 62's end) — stable sort keeps push order: solenoid 0 before solenoid 2
assert.deepEqual(events[4], { time: 1.5, solenoid: 0, state: 0 });
assert.deepEqual(events[5], { time: 1.5, solenoid: 2, state: 0 });

console.log('ALL PASS');
```

- [ ] **Step 2: Run it to confirm it fails**

Run: `node $CLAUDE_JOB_DIR/tmp/test-helpers.mjs`
Expected: `ReferenceError: normalizeSongName is not defined`

- [ ] **Step 3: Add the function implementations to the top of the scratch file** (above the assertions), run again, iterate until it prints `ALL PASS`:

```js
function normalizeSongName(name) {
  return name
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
}

function midiToSolenoid(noteNumber) {
  const solenoid = noteNumber - 60;
  return (solenoid >= 0 && solenoid <= 12) ? solenoid : null;
}

function buildEventList(tracks) {
  const events = [];
  tracks.forEach(track => {
    track.notes.forEach(note => {
      const solenoid = midiToSolenoid(note.midi);
      if (solenoid === null) return;
      events.push({ time: note.time, solenoid, state: 1 });
      events.push({ time: note.time + note.duration, solenoid, state: 0 });
    });
  });
  events.sort((a, b) => {
    if (a.time !== b.time) return a.time - b.time;
    return a.state - b.state;
  });
  return events;
}
```

Run: `node $CLAUDE_JOB_DIR/tmp/test-helpers.mjs`
Expected: `ALL PASS`

- [ ] **Step 4: Transcribe the verified functions into `index.html`**

In `<head>`, right after the existing Tailwind script tag (`index.html:7`), add:

```html
<script src="https://cdn.jsdelivr.net/npm/@tonejs/midi/build/Midi.js"></script>
```

Inside the existing inline `<script>` block, immediately after `countEl.textContent = songs.length;` (`index.html:97`), insert the three verified functions from Step 3 verbatim (same bodies, no changes).

- [ ] **Step 5: Sanity-check the page still loads**

Run: `python3 -m http.server 8000 --directory /media/joshua/storage/code/Hardwired2026---PianoBot/.claude/worktrees/web-serial-midi` (background), then open `http://localhost:8000/index.html` in Chrome and confirm the page renders exactly as before (song list, PIERRE panel) with no console errors — the new functions aren't wired to any UI yet, so behavior is unchanged.

- [ ] **Step 6: Commit**

```bash
git add index.html
git commit -m "Add MIDI-to-solenoid helper functions and @tonejs/midi CDN include"
```

---

### Task 2: Downloads-folder access, MIDI file scanning, and song-click auto-load

**Files:**
- Modify: `index.html` (inline `<script>` block)

**Interfaces:**
- Consumes: `normalizeSongName` (Task 1).
- Produces:
  - `getDownloadsDirHandle() => Promise<FileSystemDirectoryHandle>` — returns a cached, permission-checked handle or prompts via `showDirectoryPicker`.
  - `scanMidiFiles(dirHandle: FileSystemDirectoryHandle) => Promise<Map<string, FileSystemFileHandle>>` — normalized filename → file handle.
  - `loadMidiFile(file: File, displayName: string) => Promise<void>` — parses the file, sets module-level `currentEvents`, updates `#active-song` and `#roll-status`.
  - Module-level state: `let midiFileMap = null;`, `let currentEvents = [];` — later tasks (3, 4) read `currentEvents` and call `loadMidiFile`.
- This task also replaces the existing `select(index)` function's body (`index.html:124-128`) with an async version that auto-loads a matching file.

- [ ] **Step 1: Add IndexedDB helpers and Downloads-folder access, inside the existing inline `<script>` block, after the functions added in Task 1**

```js
const IDB_NAME = 'pierre-fs';
const IDB_STORE = 'handles';
const DOWNLOADS_KEY = 'downloadsDir';

function idbOpen() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(IDB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(IDB_STORE);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function idbGet(key) {
  const db = await idbOpen();
  return new Promise((resolve, reject) => {
    const req = db.transaction(IDB_STORE, 'readonly').objectStore(IDB_STORE).get(key);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function idbSet(key, value) {
  const db = await idbOpen();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, 'readwrite');
    tx.objectStore(IDB_STORE).put(value, key);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function getDownloadsDirHandle() {
  const stored = await idbGet(DOWNLOADS_KEY);
  if (stored) {
    if (await stored.queryPermission({ mode: 'read' }) === 'granted') return stored;
    if (await stored.requestPermission({ mode: 'read' }) === 'granted') return stored;
  }
  const handle = await window.showDirectoryPicker({ startIn: 'downloads' });
  await idbSet(DOWNLOADS_KEY, handle);
  return handle;
}

async function scanMidiFiles(dirHandle) {
  const map = new Map();
  for await (const [name, handle] of dirHandle.entries()) {
    if (handle.kind === 'file' && /\.(mid|midi)$/i.test(name)) {
      map.set(normalizeSongName(name.replace(/\.(mid|midi)$/i, '')), handle);
    }
  }
  return map;
}

let midiFileMap = null;
let currentEvents = [];

async function loadMidiFile(file, displayName) {
  try {
    const buffer = await file.arrayBuffer();
    const midi = new Midi(buffer);
    currentEvents = buildEventList(midi.tracks);
    activeSongEl.textContent = displayName;
    rollStatusEl.textContent = 'ROLL LOADED';
  } catch (err) {
    console.error(err);
    currentEvents = [];
    rollStatusEl.textContent = 'NO ROLL LOADED';
  }
}
```

- [ ] **Step 2: Replace the `select` function body to auto-load a matching file**

Find in `index.html` (originally lines 124-128):

```js
  function select(index) {
    activeSongEl.textContent = songs[index];
    rollStatusEl.textContent = 'NO ROLL LOADED';
    render(index);
  }
```

Replace with:

```js
  async function select(index) {
    activeSongEl.textContent = songs[index];
    rollStatusEl.textContent = 'NO ROLL LOADED';
    currentEvents = [];
    render(index);

    try {
      if (!midiFileMap) {
        const dirHandle = await getDownloadsDirHandle();
        midiFileMap = await scanMidiFiles(dirHandle);
      }
      const match = midiFileMap.get(normalizeSongName(songs[index]));
      if (!match) {
        rollStatusEl.textContent = 'SONG NOT FOUND';
        return;
      }
      const file = await match.getFile();
      await loadMidiFile(file, songs[index]);
    } catch (err) {
      console.error(err);
      // Directory picker denied/cancelled, or permission not granted yet —
      // leave status as NO ROLL LOADED, set above.
    }
  }
```

(`select` is already called from `row.addEventListener('click', () => select(i));` and `select(DEFAULT_INDEX);` — no call-site changes needed since the name and arity are unchanged.)

- [ ] **Step 3: Manual browser verification**

Prerequisite: place at least one `.mid` file in your real Downloads folder named to match one of the `songs` array entries (e.g. copy `python/songs/ode_to_joy_one_octave.mid` to `~/Downloads/Ode To Joy.mid` and temporarily note its name — matching against the actual list entries isn't required for this check, just that the picker and scan work).

1. Serve the page (`python3 -m http.server 8000 --directory /media/joshua/storage/code/Hardwired2026---PianoBot/.claude/worktrees/web-serial-midi`) and open `http://localhost:8000/index.html` in Chrome.
2. Click any song row. Confirm the native folder picker opens, defaulting to Downloads.
3. Select your Downloads folder. Confirm `#roll-status` shows either `ROLL LOADED` (if a matching filename was found) or `SONG NOT FOUND` (if not) — not stuck on `NO ROLL LOADED` with a silent console error.
4. Reload the page and click a different song row. Confirm the folder picker does **not** reappear (permission remembered via IndexedDB) and the status resolves immediately.

- [ ] **Step 4: Commit**

```bash
git add index.html
git commit -m "Auto-match song list clicks to Downloads-folder MIDI files"
```

---

### Task 3: LOAD button — manual file picker fallback

**Files:**
- Modify: `index.html` (inline `<script>` block)

**Interfaces:**
- Consumes: `loadMidiFile` (Task 2).
- Produces: click handler on `#load-btn`; no new exports for later tasks.

- [ ] **Step 1: Add the LOAD button handler**, after the `select(DEFAULT_INDEX);` call at the bottom of the inline `<script>` block:

```js
  const loadBtn = document.getElementById('load-btn');
  loadBtn.addEventListener('click', async () => {
    try {
      const [handle] = await window.showOpenFilePicker({
        startIn: 'downloads',
        types: [{ description: 'MIDI files', accept: { 'audio/midi': ['.mid', '.midi'] } }],
      });
      const file = await handle.getFile();
      const displayName = file.name.replace(/\.(mid|midi)$/i, '');
      await loadMidiFile(file, displayName);
    } catch (err) {
      console.error(err);
      // user cancelled the picker — leave current state as-is
    }
  });
```

- [ ] **Step 2: Manual browser verification**

1. Reload the page, click LOAD. Confirm the native file picker opens defaulting to Downloads and is filtered to `.mid`/`.midi`.
2. Pick a `.mid` file that does **not** match any song list entry. Confirm `#active-song` updates to the file's name (extension stripped) and `#roll-status` shows `ROLL LOADED`.
3. Click LOAD again and cancel the picker (Esc). Confirm no error is thrown to the user and the previously loaded state is untouched.

- [ ] **Step 3: Commit**

```bash
git add index.html
git commit -m "Wire LOAD button to a manual Downloads-folder file picker"
```

---

### Task 4: Serial connect and PLAY streaming playback

**Files:**
- Modify: `index.html` (inline `<script>` block)

**Interfaces:**
- Consumes: `currentEvents` (Task 2, populated by `loadMidiFile`).
- Produces:
  - Module-level state: `let serialPort = null;`, `let serialWriter = null;`, `let playbackTimer = null;`, `let playbackActive = false;` — Task 5 (STOP) reads and mutates these.
  - `writeSolenoid(solenoid: number, state: 0|1) => Promise<void>` — used by Task 5's all-off cleanup.
  - `allOff() => Promise<void>` — used by Task 5.

- [ ] **Step 1: Add serial connection and playback-scheduling code**, after the LOAD button handler from Task 3:

```js
  let serialPort = null;
  let serialWriter = null;
  let playbackTimer = null;
  let playbackActive = false;

  async function getSerialPort() {
    if (serialPort) return serialPort;
    const existing = await navigator.serial.getPorts();
    const port = existing[0] || await navigator.serial.requestPort();
    try {
      await port.open({ baudRate: 115200 });
      serialPort = port;
      serialWriter = serialPort.writable.getWriter();
      return serialPort;
    } catch (err) {
      // Don't leave a half-opened port cached — a later PLAY click must
      // retry the full open sequence instead of short-circuiting on a
      // stale, unusable serialPort/serialWriter pair.
      serialPort = null;
      serialWriter = null;
      throw err;
    }
  }

  async function writeSolenoid(solenoid, state) {
    await serialWriter.write(new Uint8Array([solenoid, state]));
  }

  async function allOff() {
    for (let i = 0; i < 13; i++) {
      await writeSolenoid(i, 0);
    }
  }

  function schedulePlayback(events, onDone) {
    const startTime = performance.now();
    let index = 0;

    function step() {
      if (!playbackActive) return;
      if (index >= events.length) {
        onDone();
        return;
      }
      const event = events[index];
      const elapsedMs = performance.now() - startTime;
      const targetMs = event.time * 1000;
      if (elapsedMs >= targetMs) {
        writeSolenoid(event.solenoid, event.state);
        index++;
        step();
      } else {
        playbackTimer = setTimeout(step, targetMs - elapsedMs);
      }
    }

    step();
  }

  const playBtn = document.getElementById('play-btn');
  playBtn.addEventListener('click', async () => {
    if (playbackActive || currentEvents.length === 0) return;
    // Set synchronously, before any await, so a second click dispatched
    // while this handler is still awaiting the serial connection sees
    // playbackActive === true immediately and is rejected by the guard
    // above rather than starting a second concurrent playback loop.
    playbackActive = true;
    try {
      rollStatusEl.textContent = 'CONNECTING...';
      await getSerialPort();
      rollStatusEl.textContent = 'PLAYING';
      schedulePlayback(currentEvents, () => {
        playbackActive = false;
        rollStatusEl.textContent = 'ROLL LOADED';
      });
    } catch (err) {
      console.error(err);
      playbackActive = false;
      rollStatusEl.textContent = 'SERIAL ERROR';
    }
  });
```

- [ ] **Step 2: Manual hardware verification**

Prerequisite: Arduino flashed with `firmware/piano_bot/src/main.cpp`, connected via USB, and a `.mid` file loaded (via Task 2 or 3's flow).

1. Click PLAY. Confirm the native "select a serial port" dialog appears (first time only), `#roll-status` shows `CONNECTING...` then `PLAYING`.
2. Confirm solenoids fire audibly/visibly in time with the loaded song.
3. Let the song finish naturally. Confirm `#roll-status` returns to `ROLL LOADED`.
4. Click PLAY again on the same loaded song. Confirm no new port-selection dialog appears (port reused) and playback restarts correctly.

- [ ] **Step 3: Commit**

```bash
git add index.html
git commit -m "Wire PLAY button to Web Serial connection and event-timed playback"
```

---

### Task 5: STOP button — cancel playback and de-energize solenoids

**Files:**
- Modify: `index.html` (inline `<script>` block)

**Interfaces:**
- Consumes: `playbackActive`, `playbackTimer`, `serialWriter`, `allOff`, `currentEvents` (Task 4).
- Produces: click handler on `#stop-btn`; nothing consumed by later tasks.

- [ ] **Step 1: Add the STOP button handler**, after the PLAY button handler from Task 4:

```js
  const stopBtn = document.getElementById('stop-btn');
  stopBtn.addEventListener('click', async () => {
    playbackActive = false;
    if (playbackTimer) {
      clearTimeout(playbackTimer);
      playbackTimer = null;
    }
    if (serialWriter) {
      try {
        await allOff();
      } catch (err) {
        console.error(err);
      }
    }
    if (currentEvents.length > 0) {
      rollStatusEl.textContent = 'ROLL LOADED';
    }
  });
```

- [ ] **Step 2: Manual hardware verification**

1. With a song loaded and the Arduino connected, click PLAY, then click STOP mid-song. Confirm playback halts immediately (no further solenoid activity) and any currently-energized solenoids de-energize.
2. Confirm `#roll-status` reads `ROLL LOADED` after STOP (song is still loaded, just not playing).
3. Click PLAY again after STOP. Confirm playback restarts from the beginning correctly.

- [ ] **Step 3: Commit**

```bash
git add index.html
git commit -m "Wire STOP button to cancel playback and de-energize all solenoids"
```

---

### Task 6: End-to-end verification against the spec

**Files:** none (verification only; fix forward in the relevant task's file if something fails)

- [ ] **Step 1: Run the full spec Testing checklist** (from `docs/superpowers/specs/2026-08-02-web-serial-midi-design.md`) against real hardware:
  1. Load `index.html` in Chrome, grant Downloads folder access, confirm the song list auto-matches at least one real `.mid` file present in Downloads.
  2. Click PLAY, confirm the native "select a serial port" dialog appears, select the Arduino, confirm `#roll-status` transitions `CONNECTING...` → `PLAYING`.
  3. Confirm solenoids fire audibly/visibly in time with the loaded song.
  4. Click STOP mid-song, confirm playback halts and all solenoids de-energize.
  5. Reload the page, confirm the Downloads folder permission is remembered (no re-prompt) and the previously-connected serial port can be reused via a fresh PLAY click.

- [ ] **Step 2: If any step fails, fix it in the owning task's code in `index.html`, re-verify, then commit the fix**

```bash
git add index.html
git commit -m "Fix <specific issue found during end-to-end verification>"
```

- [ ] **Step 3: Once all 5 steps pass, this feature is complete.** No further commit needed for this step alone.
