# Pierre v0.3: one-octave solenoid board and firmware

A 16-channel MOSFET board that replaces the relay modules. One board plays one octave, and up to 7 can be chained from one Arduino Uno.

**Nothing here has been built or run on real hardware yet.** Test one solenoid on a real key before ordering boards.

| Start here | For |
|---|---|
| [firmware/SETUP.md](firmware/SETUP.md) | Uploading the firmware and playing a song |
| [WIRING.md](WIRING.md) | Power supply, coils, Uno and first power-up |
| [manufacturing/ORDERING.md](manufacturing/ORDERING.md) | Ordering from JLCPCB |
| [kicad/](kicad/) | The board design. Open `pierre_octave.kicad_pro` |
| [Pierre_v0.3_issues_and_fixes.md](Pierre_v0.3_issues_and_fixes.md) | What changed since v0.2 and what is still untested |

- **Use the Python programs in this folder with this firmware.** The message format changed, so the ones in the main `python/` folder won't work with it. The relay prototype still uses those.
- **Don't run `song_sketches/` with these boards.** They drive pins 9, 10 and 11 directly, which are now the enable, latch and data lines.
- **Use a regulated 12 V, 10 A supply.** Never connect the 19 V charger to a board.
- The fuse holder's 3D model isn't included, because its licence is unknown. KiCad's 3D view shows the board without that part. Nothing else is affected.
