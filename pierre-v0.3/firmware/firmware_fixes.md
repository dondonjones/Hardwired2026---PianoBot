# Firmware issues and fixes (firmware 0.3.4)

All 17 issues have been addressed. Three of them (8, 9 and 11) only take effect on v0.3 boards, because they need the v0.3 noise fixes.

**Not proven yet:** nothing has run on a real Uno or a real solenoid. The heat, timing and power settings are starting points until one solenoid is tested on a real key.

## Fixes

| # | Priority | Issue | What was done | Test result |
|---|---|---|---|---|
| 1 | P1 | Coils that come on at random are never corrected | Every coil's state is resent about every 0.26 ms. The enable line is on only while a note plays | 400 random startups with 12 V applied last: no coil came on. Noise during a note was cleared within 1 ms |
| 2 | P1 | Extra boards run uncontrolled | `NUM_BOARDS` is now 7 | Correct with 1, 2 and 7 boards connected |
| 3 | P1 | The 2-second cutoff can be bypassed | Each coil has a heat count that rises with power and falls slowly. At the limit it is cut off until it has cooled to half | One key repeated 4 times a second for 60 s: powered 15.2 % of the time on v0.2 and 14.2 % on v0.3. The review measured 99.9 % before |
| 4 | P1 | Nothing restarts the Uno if it freezes | The watchdog restarts it after 250 ms. It is only reset once every coil has been checked | Simulated Uno chip restarted 255 ms after a freeze. On v0.3 the board's own timer should cut the coils sooner, after about 1.5 ms |
| 5 | P1 | No limit on how many coils are on at once | At most 8 coils on per board. Across the piano, at most the power of 8 full coils, to suit a 12 V, 10 A supply. A held note on v0.3 counts as 37.5 % of a coil. Extra notes are refused and reported | Never went over the set power. With the limit at 2, a loud 4-note chord played 2 notes on v0.2 and 3 on v0.3 |
| 6 | P2 | One lost or extra byte breaks later notes | New 4-byte message with a start marker and a check value. If a message is damaged, the computer resends every release | 300 damaged messages: the next note always played, and no wrong key did |
| 7 | P2 | Fast repeated notes never release the key | At least 40 ms pressed and 40 ms released. The next strike waits if needed | Release was 38 to 46 ms |
| 8 | P2 | Held notes run at full power | Full strike for 50 ms, then 37.5 % power. **v0.3 only** | 37.5 % measured |
| 9 | P3 | Notes longer than 2 seconds are cut off | The heat count decides the length. **v0.3 only** | 6.9 s from cold on v0.3. Still 2.0 s on v0.2 |
| 10 | P3 | Notes sent just after connecting can be lost | The Uno says `READY`, and the computer waits for it | Works whether or not the Uno restarts on connecting |
| 11 | P3 | Every note is equally loud | Loudness from the MIDI file sets the strike power, in 8 steps from 56.25 % to 100 %. **v0.3 only** | Power rises with loudness. The effect on sound is untested |
| 12 | P3 | No "stop everything" or lost-connection check | Added a stop message. All keys are released after 0.5 s of silence | Both work |
| 13 | P3 | The Uno never reports problems | It reports cutoffs, refused notes, damaged messages and lost connections, plus its version and settings at startup | Works, and never delays the coils |
| 14 | P3 | Files and setup instructions are missing | Added the project file, the Python programs, two songs and `SETUP.md` | See "Not checked" below |
| 15 | P4 | All coils in a chord switch at the same instant | Strikes start at least 0.25 ms apart | 8-note chord on v0.2: one coil switched at a time. On v0.3, two at most because of dimming |
| 16 | P4 | Outputs switch on for an instant at startup | The pin is set to "off" before it becomes an output | 100 startups: no coil came on |
| 17 | P4 | The code freezes with 16 or more boards | More than 7 boards now stops the build with a clear message, instead of only changing the counter. The Uno has not been checked beyond 7, and 7 cover 88 keys | 16 boards no longer builds |

## Where the review was incomplete or different

- **Issue 10:** `python/main.py` already waited 2 seconds after connecting, so lost first notes were less likely than the review feared. Waiting for `READY` is still safer.
- **Issue 3 had a second way around it.** The Uno restarts whenever a program connects, which would have wiped any heat record. The count now survives a restart. After a power cut it assumes the coils are half hot.
- **Issue 11:** the review estimated 16 power levels. The Uno switches in 8 steps and alternates between two of them to make 16. Only the top 8 are used for strikes.

## Found while fixing these

- **The old song sketches must not be run on these boards.** They drive pins 9, 10 and 11 directly, which are now the enable, latch and data lines. This is not fixed, only written in `SETUP.md`.
- **Overlapping notes were cut short.** When two parts of a song held the same key, the first release lifted it. `midi_parser.py` now waits for the last one.

## What the limits do to real songs

These runs used your own MIDI files on one octave, with the starting heat settings:

| Song | `MAX_COILS_TOTAL` | v0.2: notes skipped | v0.3: notes skipped |
|---|---|---|---|
| `ode_to_joy_one_octave.mid` (61 notes) | 2 | 15 | 0 |
| `ode_to_joy_one_octave.mid` (61 notes) | 8 | 15 | 0 |
| `ode_to_joy.mid` (337 notes in range) | 2 | 149 | 17 |
| `ode_to_joy.mid` (337 notes in range) | 8 | 147 | 21 |

The setting is 8, for a 12 V, 10 A supply. Skipping fewer notes at 2 than at 8 was measured, not a typing mistake. It is probably because some strikes wait up to 0.1 s for power, which changes when the heat limit is reached. Your 19 V Toshiba adapter must not be connected straight to a board; `SETUP.md` explains why.

The heat limit is strict on purpose, because sellers disagree about what this solenoid can take. If the heat test goes well, raise `CONTINUOUS_SIXTEENTHS` in `config.h` and fewer notes will be refused.

## Matching the board

- `BOARD_REV` picks the enable polarity: 3 for v0.3 (high is on), 2 for v0.2 (low is on). Never mix the two in one chain.
- v0.3's timer needs a latch pulse at least every 1 ms. The firmware sends one about every 0.26 ms. Pulses must also be about 0.2 ms apart to count for certain. Firmware 0.3.4 leaves at least 0.24 ms, even after a slow moment. Earlier versions could send some 0.14 ms apart.

## How it was tested

- 30 automatic tests ran the real firmware against simulated boards, for both board versions. All passed.
- It was compiled for the Uno's chip (ATmega328P) and run on a simulated one. It used about 4.5 KB of 32 KB of program space and 1.4 KB of 2 KB of memory. With 56 coils on and the serial line about 90 % full, updates stayed 0.24 to 0.52 ms apart.

## Not checked

- A real Uno, real timing on a piano, coil temperature and loudness.
- A build with PlatformIO and the official Arduino library. The chip test used a small stand-in for that library.
- `main.py` with the real `mido` and `pyserial` packages, which were not installed. Stand-ins were used.
