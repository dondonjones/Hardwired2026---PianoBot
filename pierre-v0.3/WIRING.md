# Wiring and power, v0.3 boards

## 12 V supply

**J1 takes 12 V DC only.** Never connect the 19 V Toshiba charger to a board. Its surge protector would overheat, and the coils would give off about 2.5 times their normal heat.

Buy a **regulated 12 V DC supply rated 10 A or more**. That is enough for 8 coils at full power, at about 1 A each.

- The firmware is already set for this supply: `MAX_COILS_TOTAL` is 8. With a smaller one, lower that number to match before you connect it.
- Fit a **10 A fuse** in F1, never a larger one.
- Put a **12 V off switch rated for at least 10 A DC** within reach while you play. It is the only thing that stops a coil if its MOSFET fails on.
- To play more than 8 notes at once across several boards, you need a bigger supply and a higher limit, at about 1 A for each extra coil. Size it by notes played together, not by all 88 keys.

## Each board

| Terminal | Wire |
|---|---|
| J1 "+12V" | Its own wire from the 12 V + |
| J1 "GND -" | Its own wire from the 12 V − |
| J5 to J20 | One coil each. The number and note are printed beside the terminal |

- Use at least 1.5 mm² (16 AWG) for J1. Tighten it, then tug it.
- **Every board needs its own ground wire to the supply.** Without it, coil current goes back through the thin ribbon cable, which can overheat.
- Twist each coil's two wires together, and insulate the joints. A shorted coil wire will probably destroy that channel's MOSFET.
- Metal M3 screws are safe on v0.3. On a v0.2 board, use nylon.

## Arduino Uno to J3 of the first board

| Uno | J3 pin | Signal |
|---|---|---|
| D11 | 3 | Data |
| D13 | 5 | Clock |
| D10 | 7 | Latch |
| D9 | 9 | Enable, **high = on** |
| GND | 2, 4, 6, 8 or 10 | Ground |

Then run a ribbon cable from J4 to J3 of the next board. Connect it with the power off, and keep it short.

- **Leave JP1 open whenever the Uno is on USB.** Only close it, on one board at most, to run the Uno from the board's 5 V with no USB connected.
- **Never mix v0.2 and v0.3 boards in one chain.** Their enable signals are opposite.
- **Don't run the old song sketches with these boards.** They switch D9, D10 and D11 directly, so they can set off coils unpredictably.

## First power-up

1. Upload the v0.3 firmware (`pio run -e v03 -t upload`) before 12 V is ever connected.
2. Fit the 10 A fuse. Connect 12 V with no coils: the power light comes on. Measure 12 V and 5 V at the test points.
3. Connect one coil to terminal 1 and play it.
4. Unplug the Uno's USB while a note is held. The coil must drop at once.
5. Then connect the other coils.
