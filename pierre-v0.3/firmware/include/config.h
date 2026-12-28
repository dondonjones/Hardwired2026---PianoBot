// Pierre firmware settings. This is the only file you should need to edit.
#pragma once

// ---- Board -----------------------------------------------------------------
// Which boards are in the chain. NEVER mix v0.2 and v0.3 boards in one chain:
// their enable signals are opposite, so "off" for one is "on" for the other.
//   2 = v0.2 (also the simple DIY board): D9 LOW  turns the coils on
//   3 = v0.3:                             D9 HIGH turns the coils on
// platformio.ini sets this for you when you choose v02 or v03.
#ifndef BOARD_REV
#define BOARD_REV 3
#endif

// Leave at 7 even with fewer boards connected. Setting it LOWER than the number
// of connected boards leaves the extra boards uncontrolled.
#ifndef NUM_BOARDS
#define NUM_BOARDS 7
#endif

// ---- Current limits --------------------------------------------------------
// Extra notes are refused and reported.
#ifndef MAX_COILS_PER_BOARD
#define MAX_COILS_PER_BOARD 8      // v0.3 has a 10 A fuse; assumes 1 A per coil
#endif
#ifndef MAX_COILS_TOTAL
#define MAX_COILS_TOTAL 8          // whole piano, counted as coils at full power.
                                   // 8 needs a 12 V, 10 A supply: LOWER it for a smaller
                                   // one (see "Your 12 V supply" in SETUP.md).
                                   // A held note on v0.3 counts as only 6/16 of a coil.
#endif

// ---- Coil heat -------------------------------------------------------------
// Heat is counted in milliseconds of full power. A cold coil may run at full
// power for MAX_FULL_POWER_MS, then is cut off until it has cooled to half.
// These are starting points: set them from a test of your real solenoid.
#define MAX_FULL_POWER_MS   2000
// Average power the coil can take for ever, in sixteenths of full power.
#define CONTINUOUS_SIXTEENTHS 2    // 2/16 = 12.5 %

// ---- Key timing (ms) -------------------------------------------------------
#define MIN_PRESS_MS     40        // shortest press, so a quick note still sounds
#define MIN_RELEASE_MS   40        // key lift time between repeats of one note
#define STRIKE_MS        50        // strike power lasts this long, then hold power
#define MAX_WAIT_MS     100        // a strike that has waited longer is dropped

// ---- Power levels, in sixteenths of full power ------------------------------
// Dimming needs the v0.3 board fixes (capacitors, gate resistors, ground vias),
// so it is off for v0.2, where every note runs at full power.
#ifndef DIMMING
#define DIMMING (BOARD_REV >= 3)
#endif
#define HOLD_LEVEL        6        // 6/16 = 37.5 %
#define STRIKE_LEVEL_MIN  9        // quietest note; must still press the key

// ---- Link to the computer ---------------------------------------------------
#define BAUD            115200UL
#define LINK_TIMEOUT_MS 500        // release every key after this much silence
