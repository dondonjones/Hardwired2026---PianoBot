# Ordering the v0.3 board from JLCPCB

**Test one solenoid on a real key before you pay** (steps are in `Pierre_v0.3_issues_and_fixes.md`, board issue 7). If it needs a stronger solenoid, the board changes.

| Upload | File |
|---|---|
| Gerbers | `Pierre_v0.3_Gerbers.zip` |
| BOM | `Pierre_v0.3_BOM_JLC.csv` |
| Placement (CPL) | `Pierre_v0.3_CPL_JLC.csv` |

The BOM and CPL cover every part, so nothing is left to solder. Don't mix them with any v0.2 file.

## Board options

| Option | Choose |
|---|---|
| Layers, size | 2 layers, 100 x 100 mm (detected from the Gerbers) |
| Thickness | 1.6 mm |
| Outer copper | **1 oz** |
| Quantity | 5 for a first test |
| PCB Assembly | Economic, top side. If it refuses the through-hole parts, use Standard |
| Edge rails | Not needed. If JLC insists on them, choose "added by JLCPCB" |
| Confirm parts placement | Yes |

Five boards give 80 channels. A full 88-key piano needs **7 boards** at one octave each, or 6 if you share boards across octaves. Test one board before you buy the rest.

## Check in the placement preview

The placement was checked against JLC's own preview on 28 December 2026. In the earlier files Q17 and U5 were 180° out, then 1.8 mm too far left. Both are corrected in this file, but the new position has not been seen in the preview yet. If you nudged either part by hand, upload this file afresh instead of adding to the nudge. Check these before you pay:

1. Q17 and U5: the wide metal tab sits on the large pad and faces **left**, towards J1, and both small legs end on the two small pads. The correct Mid X is 29.1 mm for Q17 and 17.8 mm for U5.
2. U1 to U4: the pin 1 dot matches the small triangle on the board.
3. Q1 to Q16: the single leg points towards the coil terminal.
4. D1 to D16, D17 and D35: the stripe matches the bar on the board drawing.
5. C1: the + leg faces right, towards the board's middle.
6. J3 and J4: the notch faces the **bottom** edge. J1's wire holes face the left edge. J5 to J20's wire holes face the nearest board edge.

## Buy separately

- One **10 A** ATO blade fuse (red) for each board. Not 15 A.
- A regulated 12 V, 10 A supply, an off switch and wire: see `WIRING.md`.

## Cost

I haven't got a new quote. Compared with the v0.2 option where JLC fits everything (about AUD 162), v0.3 adds up to four part types with a loading fee of about US$3.07 each, plus roughly US$1 of parts per board. JLC's cart shows the real price.
