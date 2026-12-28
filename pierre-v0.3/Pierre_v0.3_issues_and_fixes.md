# Pierre v0.3: issues and fixes

28 December 2026. Covers both reviews: 30 board issues and 17 firmware issues. Issue numbers match the review files.

**Don't order yet: test one solenoid on a real key first** (board issue 7). Nothing here has been built. The results come from design checks and simulations.

## Power supply

v0.3 is a 12 V board, to go with the regulated **12 V, 10 A supply** you are buying. That covers 8 coils at full power. The firmware is already set to 8 coils in total.

**Never connect the 19 V Toshiba charger to a board.** "12V DC ONLY" is now printed beside J1.

## Board: 30 issues

| Result | Issues |
|---|---|
| Fixed on the board or in the order files | 1 to 6, 8 to 10, 12, 13, 15, 17 to 19, 22 to 27, 29, 30 |
| Can't be fully fixed on the board, so covered in the wiring guide | 11, 14, 16, 21 |
| Not changed, with the reason | 20, 28 |
| Needs you | 7 |

### P1 Critical

| # | Issue | What was done | Check |
|---|---|---|---|
| 1 | Coils can turn on when the controller has no power | Enable is now active-high with a pull-down on every board. No power, or no cable, means off | Traced in the netlist |
| 2 | Coils can turn on at random at power-up | Added a timer chip (U3, 74HC123). Outputs work only while the Uno keeps sending updates, and go off about 1.5 ms after it stops. The firmware also resends every coil state about every 0.26 ms | Firmware simulated with this timer: 400 random startups, no coil came on |
| 3 | Mounting screws can short 12 V to ground | No copper near the holes, on either side | Nearest copper is 4.34 mm from each hole centre (the review asked for 4 mm) |
| 4 | 20 parts have the wrong rotation in the placement file | All 20 corrected with the review's angles. The new U3 follows the same rule as the other logic chips | Checked in JLC's preview. Q17 and U5, both new parts, were 180° out in the first v0.3 file, then 1.8 mm too far left. Both are corrected, and a fresh preview shows them on their pads |
| 5 | The 15 A fuse doesn't protect the board | Now 10 A at most, and the board's label says so. The firmware allows 8 coils per board | A 10 A fuse can also carry a little over 10 A for a long time, so the 8-coil limit matters |
| 6 | No ground vias | 263 ground vias, and the bottom layer is now almost all ground | With 8 coils on in one row, the ground voltage drop falls from about 80 mV to 8 mV (calculated) |

### P2 High

| # | Issue | What was done | Check |
|---|---|---|---|
| 7 | The solenoid is unproven | **Needs you.** Steps are below | Not tested |
| 8 | No 12 V capacitors near the MOSFETs | A 10 µF 25 V capacitor beside every MOSFET (16 in all) | 3.6 mm away. It was 15 to 70 mm |
| 9 | No reverse-polarity protection, J1 has no + or − | "+12V" and "GND -" are printed beside J1. A P-channel MOSFET (Q17, AOD403) blocks a swapped supply | Simulated at −12 V: no voltage reached the board |
| 10 | The 5 V regulator can see too much voltage | CJ78M05, rated to 35 V. The surge protector limits spikes to 24.4 V | Its maker tests it with a small output capacitor, so the tantalum one isn't needed. Stability is still to be measured |
| 11 | Nothing can cut the power if a MOSFET fails on | **Partly.** An off switch is specified in `WIRING.md`. There is no automatic cutoff on the board | See "Not changed" below |
| 12 | Gate resistor values are wrong for dimming | Now 470R in series and 10k pull-down | Simulated MOSFET loss when dimming: 176 mW on v0.2 (through `/OE`), 2.5 mW on v0.3 (through the data, as the firmware does) |

### P3 Medium

| # | Issue | What was done |
|---|---|---|
| 13 | 12 V squeezes through a 0.62 mm strip | Confirmed on v0.2, and gone. 12 V now runs in wide copper straight to both rows. J1's ground goes straight to the bottom layer |
| 14 | Coil current can return through the chain cable | No board change can stop this if a ground wire comes off. `WIRING.md` requires a separate ground wire for each board |
| 15 | Two MOSFET gate tracks take long detours | All 16 gate tracks are now 3.4 mm. They were 9.8 to 56.7 mm |
| 16 | Jumper JP1 can join two 5 V supplies | "JP1 5V OUT, OPEN IF USB" is printed beside it, and the rule is in the guide |
| 17 | J1's holes are slightly small | 1.4 mm |
| 18 | Coil terminals aren't labelled by channel | Channel number and note printed at every terminal, such as "1 C" |
| 19 | The main capacitor is small | 1000 µF 25 V, low-resistance type, same footprint |
| 20 | No protection against a shorted coil wire | **Not added.** See below |
| 21 | No power supply size is given | Regulated 12 V, 10 A or more |
| 22 | KiCad's checks are partly off | Real pin types set, and JLC-safe limits saved in the project |
| 23 | Copper thickness is inconsistent | 1 oz everywhere |

### P4 Low

| # | Issue | What was done |
|---|---|---|
| 24 | Chain inputs have no protection | 100R in series with all four inputs. This helps against small static shocks. It is not full protection |
| 25 | No test points | Eight: 12 V, 5 V, ground, data, clock, latch, enable and `/OE` |
| 26 | Printed labels are small | Main labels are 1.0 to 1.5 mm. Small part numbers stay at 0.8 mm because larger ones don't fit |
| 27 | Connectors sit close to the edge | Every connector and the fuse are now at least 1.0 mm in |
| 28 | Coils release slightly slowly | **Not changed.** See below |
| 29 | Mistakes in the ordering guide | Rewritten, with a new wiring guide. The build script now makes the board you have |
| 30 | Leftover cosmetic warnings | None left |

## Not changed, and why

- **11, automatic cutoff:** it would need a second large MOSFET plus a circuit that can tell which coil is stuck. The off switch handles the same fault with much less to go wrong. Add a cutoff before you ever leave the piano running unattended.
- **20, resettable fuse per coil:** it wouldn't do what the review hopes. These fuses heat up slowly, and a dead short would probably destroy the small MOSFET first. They would limit the damage afterwards, but cost 16 parts and some coil power. Insulating the wires matters more.
- **28, slower release:** simulated release is 2.6 ms, against the 40 ms the firmware allows for a key to lift. It isn't worth giving up the MOSFETs' protection.

## Where the board review was incomplete

- **Issue 2:** it blames the reset pins being tied to 5 V. Wiring them up wouldn't have helped, because reset on a 74HC595 doesn't clear its outputs. That is why v0.3 uses a timer.
- **Issue 2, remaining gap:** if the enable line is already high at the moment 12 V arrives, the timer could allow one burst of up to about 1.5 ms, too short to move a key. The firmware only raises enable while a note is playing.

## What the firmware work changed on the board

| Firmware finding | Board response |
|---|---|
| The latch pulses about every 0.26 ms | The board timer runs from the latch and switches the coils off after about 1.5 ms without one. A later review found the first timing parts (100k and 1 µF) needed updates at least 4.8 ms apart, outside the chip's datasheet. R62 is now 33k and C24 is 100 nF, which need only 0.2 ms. Firmware 0.3.4 always leaves at least 0.24 ms between updates; earlier versions could send some 0.14 ms apart, so use 0.3.4 or later on this board. All 30 firmware tests pass with the new timing |
| Enable is on only while a note plays, and is never used for dimming | Suits the timer. **Don't dim through enable**, because each off pulse stops the outputs until the next latch |
| Held notes are dimmed to 37.5 % at about 480 Hz | Simulated on v0.3. Coil heat falls from about 12 W to 1.7 W, assuming a 12 Ω, 15 mH coil |
| The whole piano may draw as much as 8 coils at full power, and a dimmed coil counts as 6/16 | Matches the 12 V, 10 A supply. Each board still allows at most 8 coils, to suit its 10 A fuse |
| At most 7 boards | Matches one board per octave for 88 keys |
| The Uno restarts whenever a program connects | The pull-down on every board holds the coils off during the restart |
| The old song sketches drive pins 9 to 11 | **The board can't block this.** The timer only shortens each burst. The warning is in `WIRING.md` |
| The message format changed | The complete v0.3 zip carries the matching firmware and Python files |

## What you need to do: test one solenoid (issue 7)

You need one solenoid, the 12 V supply, a multimeter and the real keyboard.

1. Measure the coil's resistance cold. The design assumes 12 Ω.
2. Mount it over a key and switch it straight across 12 V for less than half a second. It must press the key fully, on a white key and a black key.
3. Hold it on for 2 seconds, let it cool, and feel the body. Stop if it is too hot to touch.
4. Tell me the resistance and whether the key went down.

| Result | What happens |
|---|---|
| Presses firmly, 8 Ω or more | v0.3 is suitable. Lower than 12 Ω means fewer coils at once |
| Too weak, or under 6 Ω | You need another solenoid, and the fuse, tracks and MOSFETs must be rechecked before you order |

Between 6 and 8 Ω, ask me first.

## How the board was checked

- **KiCad 7 layout check:** 0 errors, 0 warnings and 0 unconnected pads, with the saved JLC-safe limits.
- **Schematic against board:** all 430 pins match.
- **Electrical check:** KiCad 7 can only run its own from the window, so I ran the same kind of checks with a script. No errors. Click Inspect > Electrical Rules Checker once before ordering.
- **Current flow:** calculated over the real copper shapes for 8 coils at 1 A each. The 12 V drop falls from about 75 mV to 22 mV.
- **New parts:** ratings and pin order for the regulator and Q17 come from their makers' datasheets.

**Not checked:** real temperatures, real electrical noise, 5 V stability, and whether every part is in stock on the day you order.

---

## Firmware: 17 issues (firmware 0.3.4)

All 17 issues have been addressed. Three of them (8, 9 and 11) only take effect on v0.3 boards, because they need the v0.3 noise fixes.

**Not proven yet:** nothing has run on a real Uno or a real solenoid. The heat, timing and power settings are starting points until one solenoid is tested on a real key.

### Fixes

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

### Where the review was incomplete or different

- **Issue 10:** `python/main.py` already waited 2 seconds after connecting, so lost first notes were less likely than the review feared. Waiting for `READY` is still safer.
- **Issue 3 had a second way around it.** The Uno restarts whenever a program connects, which would have wiped any heat record. The count now survives a restart. After a power cut it assumes the coils are half hot.
- **Issue 11:** the review estimated 16 power levels. The Uno switches in 8 steps and alternates between two of them to make 16. Only the top 8 are used for strikes.

### Found while fixing these

- **The old song sketches must not be run on these boards.** They drive pins 9, 10 and 11 directly, which are now the enable, latch and data lines. This is not fixed, only written in `SETUP.md`.
- **Overlapping notes were cut short.** When two parts of a song held the same key, the first release lifted it. `midi_parser.py` now waits for the last one.

### What the limits do to real songs

These runs used your own MIDI files on one octave, with the starting heat settings:

| Song | `MAX_COILS_TOTAL` | v0.2: notes skipped | v0.3: notes skipped |
|---|---|---|---|
| `ode_to_joy_one_octave.mid` (61 notes) | 2 | 15 | 0 |
| `ode_to_joy_one_octave.mid` (61 notes) | 8 | 15 | 0 |
| `ode_to_joy.mid` (337 notes in range) | 2 | 149 | 17 |
| `ode_to_joy.mid` (337 notes in range) | 8 | 147 | 21 |

The setting is 8, for a 12 V, 10 A supply. Skipping fewer notes at 2 than at 8 was measured, not a typing mistake. It is probably because some strikes wait up to 0.1 s for power, which changes when the heat limit is reached. Your 19 V Toshiba adapter must not be connected straight to a board; `SETUP.md` explains why.

The heat limit is strict on purpose, because sellers disagree about what this solenoid can take. If the heat test goes well, raise `CONTINUOUS_SIXTEENTHS` in `config.h` and fewer notes will be refused.

### Matching the board

- `BOARD_REV` picks the enable polarity: 3 for v0.3 (high is on), 2 for v0.2 (low is on). Never mix the two in one chain.
- v0.3's timer needs a latch pulse at least every 1 ms. The firmware sends one about every 0.26 ms. Pulses must also be about 0.2 ms apart to count for certain. Firmware 0.3.4 leaves at least 0.24 ms, even after a slow moment. Earlier versions could send some 0.14 ms apart.

### How it was tested

- 30 automatic tests ran the real firmware against simulated boards, for both board versions. All passed.
- It was compiled for the Uno's chip (ATmega328P) and run on a simulated one. It used about 4.5 KB of 32 KB of program space and 1.4 KB of 2 KB of memory. With 56 coils on and the serial line about 90 % full, updates stayed 0.24 to 0.52 ms apart.

### Not checked

- A real Uno, real timing on a piano, coil temperature and loudness.
- A build with PlatformIO and the official Arduino library. The chip test used a small stand-in for that library.
- `main.py` with the real `mido` and `pyserial` packages, which were not installed. Stand-ins were used.
