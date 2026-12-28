# Pierre firmware 0.3.3: setup

> **Upload the firmware before the 12 V supply is ever connected, and keep a 12 V off switch within reach.**
> **Never connect the 19 V Toshiba adapter (ADP-30JH) straight to a board.** The boards and coils need 12 V. See "Your 12 V supply" below.
> The heat limits are starting points. Test one solenoid on one key before connecting the rest.

## What is here

| Path | What it is |
|---|---|
| `include/config.h` | Every setting |
| `src/main.cpp` | The firmware for the Arduino Uno |
| `platformio.ini` | The project file for building it |
| `python/main.py` | Plays a MIDI file |
| `python/pierre_link.py` | Sends notes to the Uno; use it in your own programs |
| `test/` | Tests that run without an Uno |

Firmware 0.3.x and these Python files go together. The old `main.py` does nothing with the new firmware, and the new one does nothing with the old firmware.

## 1. Wire the Uno to J3 on the first board

| Uno pin | J3 pin | Signal |
|---|---|---|
| D11 | 3 | Data |
| D13 | 5 | Clock |
| D10 | 7 | Latch |
| D9 | 9 | Enable |
| GND | 2, 4, 6, 8 or 10 | Ground |

## 2. Upload the firmware

Install [PlatformIO](https://platformio.org/), open this folder, then run the line that matches your boards:

```
pio run -e v03 -t upload     # v0.3 boards
pio run -e v02 -t upload     # v0.2 boards, or the simple DIY board
```

**Choose carefully:** the enable signal is opposite on the two versions. Never put v0.2 and v0.3 boards in one chain.

## 3. Check the settings in `config.h`

| Setting | Starting value | When to change it |
|---|---|---|
| `NUM_BOARDS` | 7 | Leave it at 7, even with one board connected |
| `MAX_COILS_PER_BOARD` | 8 | Only if the board's fuse changes |
| `MAX_COILS_TOTAL` | 8 | **Lower it if your supply is smaller than 12 V, 10 A.** See the next section |
| `MAX_FULL_POWER_MS` | 2000 | After the solenoid heat test |
| `CONTINUOUS_SIXTEENTHS` | 2 (12.5 %) | After the solenoid heat test |
| `HOLD_LEVEL` | 6 (37.5 %) | Raise it if held keys lift, lower it if coils get hot |
| `STRIKE_LEVEL_MIN` | 9 (56.25 %) | Raise it if quiet notes don't sound |
| `MIN_RELEASE_MS` | 40 | Raise it if repeated notes blur, lower it for faster repeats |

## 4. Your 12 V supply

**The firmware is set for a regulated 12 V, 10 A supply.** With anything smaller, lower `MAX_COILS_TOTAL` first.

Read the output line on the supply's label before connecting it. It must say 12 V DC. At 19 V:

- each coil would draw about 1.58333 A instead of 1 A, and give off about 2.50694 times the heat (assuming 12 ohm coils)
- the 5 V regulator on v0.2 would be over its 15 V limit
- the surge protector (SMBJ15A) on v0.2 would start to conduct and overheat, because it is made for 15 V

`MAX_COILS_TOTAL` is how many coils may run at full power at once across the whole piano. Allow about 1 A for each, plus some margin. On v0.3, a held note uses less power, so up to twice this many keys can be down together:

| Supply | `MAX_COILS_TOTAL` |
|---|---|
| 12 V, 3 A | 2 |
| 12 V, 5 A | 4 |
| 12 V, 10 A | 8 (already set) |

Change the number in `include/config.h` and upload the firmware again. Notes over the limit are skipped, and the Uno reports `REFUSED full`. The limit of 8 per board stays in place whatever you set here.

## 5. Play

```
pip install -r python/requirements.txt
python python/pierre_link.py COM3 0                 # press the first key once
python python/main.py python/songs/ode_to_joy_one_octave.mid COM3
```

Replace `COM3` with your port. For more than one octave, set `LOWEST_NOTE` and `BOARDS` in `python/midi_parser.py`.

## What the Uno reports

| Message | Meaning |
|---|---|
| `READY ...` | It has started. Shows the version and settings |
| `HOT 5` | Channel 5 was cut off to cool |
| `REFUSED hot 5` | Channel 5 was asked to play but is still cooling |
| `REFUSED full 5` | Too many coils were already on |
| `BAD 3` | A damaged message; 3 so far |
| `LINK lost 0` | Nothing heard for 0.5 s, so every key was released |
| `LATE 12` | It fell 1.2 ms behind. This should never appear |

## Do not run the old song sketches on these boards

The sketches in `song_sketches/` drive pins 2 to 12 and A0 to A1 directly, for the relay modules. On these boards, pins 9, 10 and 11 are the enable, latch and data lines, so a sketch would switch coils unpredictably and without any heat limit.

## Tests

`python test/test_firmware.py` needs Python and `g++`, and takes about 20 seconds.
