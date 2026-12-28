#!/usr/bin/env python3
"""Generate the Pierre one-octave solenoid driver schematic (KiCad 7+ format).

Label-based flat schematic: every pin gets a short wire stub and a net label,
so the netlist is exact and readable without hand-routed wires.
"""
import sys
import uuid

OUT = sys.argv[1] if len(sys.argv) > 1 else "pierre_octave.kicad_sch"
PROJECT = "pierre_octave"
ROOT = str(uuid.uuid4())
G = 1.27  # grid


def U():
    return str(uuid.uuid4())


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) hide)"

# ---------------------------------------------------------------- symbols
# pin: (number, name, x, y, angle, length)
SYMS = {}


def sym(name, ref, pins, graphics, show_pin_names=True, show_numbers=True):
    SYMS[name] = dict(ref=ref, pins=pins, graphics=graphics,
                      names=show_pin_names, numbers=show_numbers)


def rect(x1, y1, x2, y2, fill="background"):
    return (f"(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) "
            f"(stroke (width 0.254) (type default)) (fill (type {fill})))")


def poly(pts, fill="none", w=0.254):
    p = " ".join(f"(xy {f(x)} {f(y)})" for x, y in pts)
    return f"(polyline (pts {p}) (stroke (width {w}) (type default)) (fill (type {fill})))"


def circle(x, y, r, fill="none"):
    return (f"(circle (center {f(x)} {f(y)}) (radius {f(r)}) "
            f"(stroke (width 0.254) (type default)) (fill (type {fill})))")


# Resistor (vertical)
sym("R", "R", [("1", "~", 0, 3.81, 270, 1.27), ("2", "~", 0, -3.81, 90, 1.27)],
    [rect(-1.016, -2.54, 1.016, 2.54, "none")], False, False)
# Capacitor (vertical)
sym("C", "C", [("1", "~", 0, 3.81, 270, 2.794), ("2", "~", 0, -3.81, 90, 2.794)],
    [poly([(-2.032, 0.762), (2.032, 0.762)], w=0.508),
     poly([(-2.032, -0.762), (2.032, -0.762)], w=0.508)], False, False)
# Polarised cap
sym("CP", "C", [("1", "+", 0, 3.81, 270, 2.794), ("2", "-", 0, -3.81, 90, 2.794)],
    [rect(-2.286, 0.508, 2.286, 1.016, "none"), rect(-2.286, -1.016, 2.286, -0.508, "outline"),
     poly([(-1.778, 2.286), (-0.762, 2.286)]), poly([(-1.27, 2.794), (-1.27, 1.778)])], False, False)
# Diode family (horizontal, K right / A left)
DIODE_G = [poly([(1.27, 1.27), (1.27, -1.27)]),
           poly([(1.27, 0), (-1.27, 1.27), (-1.27, -1.27), (1.27, 0)], "none")]
sym("D_Schottky", "D", [("1", "K", 3.81, 0, 180, 2.54), ("2", "A", -3.81, 0, 0, 2.54)],
    DIODE_G + [poly([(1.27, 1.27), (1.778, 1.27), (1.778, 0.762)]),
               poly([(1.27, -1.27), (0.762, -1.27), (0.762, -0.762)])], False, True)
sym("D_TVS", "D", [("1", "K", 3.81, 0, 180, 2.54), ("2", "A", -3.81, 0, 0, 2.54)],
    DIODE_G + [poly([(1.27, 1.27), (0.762, 1.778)]), poly([(1.27, -1.27), (1.778, -1.778)])], False, True)
sym("LED", "D", [("1", "K", 3.81, 0, 180, 2.54), ("2", "A", -3.81, 0, 0, 2.54)],
    DIODE_G + [poly([(-0.508, 1.778), (0.762, 3.048)]), poly([(0.508, 1.778), (1.778, 3.048)])], False, True)
# N-MOSFET: G left, D top, S bottom
sym("NMOS", "Q", [("1", "G", -5.08, 0, 0, 2.54), ("3", "D", 2.54, 5.08, 270, 2.54),
                  ("2", "S", 2.54, -5.08, 90, 2.54)],
    [circle(0.762, 0, 3.302, "background"),
     poly([(-2.54, 0), (-1.27, 0)]), poly([(-1.27, 1.905), (-1.27, -1.905)]),
     poly([(-0.508, 2.286), (-0.508, 1.27)]), poly([(-0.508, 0.635), (-0.508, -0.635)]),
     poly([(-0.508, -1.27), (-0.508, -2.286)]),
     poly([(-0.508, 1.778), (2.54, 1.778), (2.54, 2.54)]),
     poly([(-0.508, -1.778), (2.54, -1.778), (2.54, -2.54)]),
     poly([(-0.508, 0), (2.54, 0), (2.54, -1.778)]),
     poly([(-0.254, 0), (0.762, 0.381), (0.762, -0.381), (-0.254, 0)], "outline")], False, True)
# P-MOSFET (reverse-polarity): 1 G, 2 D (tab), 3 S
sym("PMOS", "Q", [("1", "G", -5.08, 0, 0, 2.54), ("2", "D", 2.54, 5.08, 270, 2.54),
                  ("3", "S", 2.54, -5.08, 90, 2.54)],
    [circle(0.762, 0, 3.302, "background"),
     poly([(-2.54, 0), (-1.27, 0)]), poly([(-1.27, 1.905), (-1.27, -1.905)]),
     poly([(-0.508, 2.286), (-0.508, 1.27)]), poly([(-0.508, 0.635), (-0.508, -0.635)]),
     poly([(-0.508, -1.27), (-0.508, -2.286)]),
     poly([(-0.508, 1.778), (2.54, 1.778), (2.54, 2.54)]),
     poly([(-0.508, -1.778), (2.54, -1.778), (2.54, -2.54)]),
     poly([(-0.508, 0), (2.54, 0), (2.54, -1.778)]),
     poly([(1.27, 0), (0.254, 0.381), (0.254, -0.381), (1.27, 0)], "outline")], False, True)
sym("D_Zener", "D", [("1", "K", 3.81, 0, 180, 2.54), ("2", "A", -3.81, 0, 0, 2.54)],
    DIODE_G + [poly([(1.27, 1.27), (0.762, 1.27)]), poly([(1.27, -1.27), (1.778, -1.27)])], False, True)
sym("TestPoint", "TP", [("1", "1", 0, 0, 90, 2.54)], [circle(0, 3.302, 0.762, "none")], False, False)
sym("PWR_FLAG", "#FLG", [("1", "pwr", 0, 0, 90, 0)], [poly([(0, 0), (0, 1.27), (-1.016, 1.905), (0, 2.54), (1.016, 1.905), (0, 1.27)])], False, False)
# Fuse (horizontal)
sym("Fuse", "F", [("1", "~", -3.81, 0, 0, 1.27), ("2", "~", 3.81, 0, 180, 1.27)],
    [rect(-2.54, -0.762, 2.54, 0.762, "none"), poly([(-2.54, 0), (2.54, 0)])], False, False)
# Solder jumper (horizontal)
sym("SolderJumper", "JP", [("1", "A", -3.81, 0, 0, 2.54), ("2", "B", 3.81, 0, 180, 2.54)],
    [poly([(-1.27, 0.762), (-0.254, 0.762), (-0.254, -0.762), (-1.27, -0.762), (-1.27, 0.762)], "outline"),
     poly([(1.27, 0.762), (0.254, 0.762), (0.254, -0.762), (1.27, -0.762), (1.27, 0.762)], "outline")], False, False)
# 2-pin terminal
sym("Conn2", "J", [("1", "Pin_1", -5.08, 1.27, 0, 3.81), ("2", "Pin_2", -5.08, -1.27, 0, 3.81)],
    [rect(-1.27, 2.54, 1.27, -2.54)], False, True)
# 2x5 IDC header
idc = []
for i in range(5):
    y = 5.08 - i * 2.54
    idc.append((str(2 * i + 1), f"P{2*i+1}", -7.62, y, 0, 3.81))
    idc.append((str(2 * i + 2), f"P{2*i+2}", 7.62, y, 180, 3.81))
sym("Conn2x5", "J", idc, [rect(-3.81, 7.62, 3.81, -7.62)], False, True)


def ic(name, ref, left, right, w=7.62):
    pins = []
    n = max(len(left), len(right))
    top = (n - 1) * 2.54 / 2
    top = round(top / 1.27) * 1.27
    for i, p in enumerate(left):
        if p:
            pins.append((p[0], p[1], -w - 5.08, top - i * 2.54, 0, 5.08))
    for i, p in enumerate(right):
        if p:
            pins.append((p[0], p[1], w + 5.08, top - i * 2.54, 180, 5.08))
    h = top + 2.54
    sym(name, ref, pins, [rect(-w, h, w, -h - 0 if n % 2 else -h)])


# Electrical pin types, so that KiCad's ERC can find real mistakes (everything else is passive)
PINTYPE = {
    "74HC595": {**{p: "input" for p in ("14", "11", "12", "10", "13")}, "16": "power_in", "8": "power_in",
                **{p: "tri_state" for p in ("15", "1", "2", "3", "4", "5", "6", "7")}, "9": "output"},
    "74HC125": {**{p: "input" for p in ("2", "1", "5", "4", "9", "10", "12", "13")}, "14": "power_in",
                "7": "power_in", **{p: "tri_state" for p in ("3", "6", "8", "11")}},
    "74HC123": {**{p: "input" for p in ("1", "2", "3", "9", "10", "11")}, "16": "power_in", "8": "power_in",
                **{p: "output" for p in ("13", "4", "5", "12")}},
    "78M05": {"1": "power_in", "2": "power_in", "3": "power_out"},
    "NMOS": {"1": "input"}, "PMOS": {"1": "input"}, "PWR_FLAG": {"1": "power_out"},
}

ic("74HC595", "U",
   [("14", "DS"), ("11", "SHCP"), ("12", "STCP"), ("10", "~{MR}"), ("13", "~{OE}"), None,
    ("16", "VCC"), ("8", "GND")],
   [("15", "Q0"), ("1", "Q1"), ("2", "Q2"), ("3", "Q3"), ("4", "Q4"), ("5", "Q5"),
    ("6", "Q6"), ("7", "Q7"), ("9", "Q7S")])
ic("74HC125", "U",
   [("2", "1A"), ("1", "~{1OE}"), ("5", "2A"), ("4", "~{2OE}"), ("9", "3A"), ("10", "~{3OE}"),
    ("12", "4A"), ("13", "~{4OE}"), ("14", "VCC"), ("7", "GND")],
   [("3", "1Y"), None, ("6", "2Y"), None, ("8", "3Y"), None, ("11", "4Y")])
ic("78M05", "U", [("1", "VIN"), ("2", "GND")], [("3", "VOUT"), None])
ic("74HC123", "U",
   [("1", "~{1A}"), ("2", "1B"), ("3", "~{1RD}"), ("14", "1CEXT"), ("15", "1REXT/CEXT"), ("9", "~{2A}"),
    ("10", "2B"), ("11", "~{2RD}"), ("16", "VCC"), ("8", "GND")],
   [("13", "1Q"), ("4", "~{1Q}"), None, None, None, ("6", "2CEXT"), ("7", "2REXT/CEXT"), ("5", "2Q"), ("12", "~{2Q}")], w=10.16)
sym("MountingHole", "H", [], [circle(0, 0, 1.27, "none")], False, False)

# ---------------------------------------------------------------- placement
RESERVED = {"C1", "C2", "C3", "C4"}
items = []        # s-expressions for the sheet body
placed = []       # symbol instances
refcount = {}


USED = set()


def nextref(prefix):
    while True:
        refcount[prefix] = refcount.get(prefix, 0) + 1
        r = f"{prefix}{refcount[prefix]}"
        if r not in USED and r not in RESERVED:
            return r


def label(x, y, net, ang):
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[ang]
    items.append(f'(label "{net}" (at {f(x)} {f(y)} {ang}) '
                 f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {U()}))')


def wire(x1, y1, x2, y2):
    items.append(f"(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) "
                 f"(stroke (width 0) (type default)) (uuid {U()}))")


def nc(x, y):
    items.append(f"(no_connect (at {f(x)} {f(y)}) (uuid {U()}))")


def junction(x, y):
    items.append(f"(junction (at {f(x)} {f(y)}) (diameter 0) (color 0 0 0 0) (uuid {U()}))")


def text(x, y, s, size=1.27):
    s = s.replace('"', "'")
    items.append(f'(text "{s}" (at {f(x)} {f(y)} 0) '
                 f'(effects (font (size {size} {size})) (justify left top)) (uuid {U()}))')


def place(symname, x, y, nets, value, footprint="", lcsc="", ref=None, prefix=None, stub=2.54):
    """nets: dict pin_number -> net name, or None for no-connect."""
    s = SYMS[symname]
    ref = ref or nextref(prefix or s["ref"])
    if ref in USED:
        raise SystemExit(f"duplicate {ref}")
    USED.add(ref)
    pin_xml = []
    for (num, name, px, py, ang, ln) in s["pins"]:
        sx, sy = x + px, y - py
        out = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]
        lang = {0: 180, 180: 0, 90: 270, 270: 90}[ang]
        net = nets.get(num, "__MISSING__")
        if net == "__MISSING__":
            raise SystemExit(f"{ref} pin {num} ({name}) unassigned")
        if net == "":
            pass
        elif net is None:
            nc(sx, sy)
        else:
            ex, ey = sx + out[0] * stub, sy + out[1] * stub
            wire(sx, sy, ex, ey)
            label(ex, ey, net, lang)
        pin_xml.append(f'(pin "{num}" (uuid {U()}))')
    props = [("Reference", ref, x + 2.54, y - 6.35, False),
             ("Value", value, x + 2.54, y + 6.35, False),
             ("Footprint", footprint, x, y + 8.89, True),
             ("Datasheet", "", x, y, True),
             ("LCSC", lcsc, x, y + 10.16, True)]
    if symname in ("R", "C", "CP"):
        props[0] = ("Reference", ref, x + 2.54, y - 1.27, False)
        props[1] = ("Value", value, x + 2.54, y + 1.27, False)
    if symname in ("D_Schottky", "D_TVS", "D_Zener", "LED", "Fuse", "SolderJumper"):
        props[0] = ("Reference", ref, x, y - 3.81, False)
        props[1] = ("Value", value, x, y + 3.81, False)
    if symname in ("74HC595", "74HC125", "78M05", "74HC123"):
        hh = max(abs(pp[3]) for pp in s["pins"]) + 2.54
        props[0] = ("Reference", ref, x, y - hh - 1.27, False)
        props[1] = ("Value", value, x, y + hh + 2.54, False)
    if symname == "Conn2x5":
        props[1] = ("Value", value, x, y + 10.16, False)
        props[0] = ("Reference", ref, x, y - 10.16, False)
    if symname in ("TestPoint", "PWR_FLAG"):
        props[0] = ("Reference", ref, x + 1.27, y - 5.08, symname == "PWR_FLAG")
        props[1] = ("Value", value, x + 1.27, y - 2.54, False)
    if symname in ("NMOS", "PMOS"):
        props[0] = ("Reference", ref, x + 5.08, y - 1.27, False)
        props[1] = ("Value", value, x + 5.08, y + 1.27, False)
    pxml = []
    for k, v, px, py, hidden in props:
        just = "(justify left)" if symname in ("R", "C", "CP", "NMOS", "PMOS", "TestPoint") and k in ("Reference", "Value") else ""
        eff = f"(effects (font (size 1.27 1.27)) {just} {'hide' if hidden else ''})"
        pxml.append(f'(property "{k}" "{v}" (at {f(px)} {f(py)} 0) {eff})')
    placed.append(
        f'(symbol (lib_id "pierre:{symname}") (at {f(x)} {f(y)} 0) (unit 1) '
        f"(in_bom {'no' if symname in ('TestPoint', 'PWR_FLAG') else 'yes'}) (on_board {'no' if symname == 'PWR_FLAG' else 'yes'}) (dnp no) (uuid {U()}) "
        + " ".join(pxml) + " " + " ".join(pin_xml)
        + f' (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    return ref


# Footprints / LCSC
FP = dict(
    R="Resistor_SMD:R_0603_1608Metric", C="Capacitor_SMD:C_0603_1608Metric",
    C0805="Capacitor_SMD:C_0805_2012Metric", CP="Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
    SOT23="Package_TO_SOT_SMD:SOT-23", SMA="Diode_SMD:D_SMA", SMB="Diode_SMD:D_SMB",
    LED="LED_SMD:LED_0603_1608Metric", SO16="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
    SO14="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", DPAK="Package_TO_SOT_SMD:TO-252-2", SOD123="Diode_SMD:D_SOD-123",
    TP="TestPoint:TestPoint_Pad_D1.5mm",
    TB="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal",
    TBP="pierre:TerminalBlock_KF128-5.08-2P_1.4mm",
    IDC="Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical",
    FUSE="pierre:Fuseholder_Blade_ATO_XFCN_XF-507P",  # v0.2: LCSC C668119, JLC wave-solders it
    JP="Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    MH="MountingHole:MountingHole_3.2mm_M3")
LC = dict(R100="C22775", R33="C23140", R10k="C25804", R100k="C25803", R4k7="C23162", R1k="C21190",
          C100n="C14663", C10u="C15850", Q="C20917", SS34="C8678", TVS="C83846", LED="C2286",
          HC595="C5947", HC125="C5598", HC123="C5597", REG="C9070", PFET="C28969", ZEN="C43491",
          R470="C23179", C1u="C15849", C1000u="C439892", J1="C474952", IDC="C5665", JC="C474892", F1="C668119")

# ---------------------------------------------------------------- control / power section
text(15.24, 15.24, "PIERRE  -  ONE-OCTAVE SOLENOID DRIVER  (16 ch, chainable)", 2.54)
text(15.24, 20.32,
     "v0.3: 8 coils on at once per board (firmware limit), 10 A fuse F1, 1 oz copper. Wire 12 V AND ground from the supply to each board directly.\\n"
     "Low-side N-MOSFET per coil (AO3400A, Vgs 4.8 V from 74HC595), SS34 flyback, 470R gate / 10k pull-down, 10 uF at every channel.\\n"
     "2x 74HC595 = 16 outputs: CH1-CH12 = C..B of one octave, CH13 = next C (current 13-key build), CH14-16 spare\\n"
     "(edge boards use them: A0-B0 on the lowest board, C8 on the top one -> 7 boards cover 88 keys).\\n"
     "Chain: J3 IN -> 595s -> J4 OUT. CLK, LATCH, ENABLE and DOUT are re-driven by U4 (74HC125) on every board.\\n"
     "ENABLE is ACTIVE HIGH (v0.2 was active low: never mix v0.2 and v0.3 in one chain). Low, open or unpowered controller = all coils off.\\n"
     "U3 (74HC123): each LATCH pulse holds the outputs on for about 45 ms. If the pulses stop, this board turns its coils off. ENABLE must not be PWMed.\\n"
     "Uno wiring: D11(MOSI)=DATA, D13(SCK)=CLK, D10=LATCH, D9=ENABLE. Dim held coils through the shift-register data.")

x0, y0 = 30.48, 50.8
# Power entry
place("Conn2", x0, y0, {"1": "+12V_BUS", "2": "GND"}, "PWR IN 12V 10A", FP["TBP"], LC["J1"], ref="J1")
place("Fuse", x0 + 25.4, y0, {"1": "+12V_BUS", "2": "+12V_FUSED"}, "10A ATO blade", FP["FUSE"], lcsc="C668119", ref="F1")
place("D_TVS", x0 + 25.4, y0 + 17.78, {"1": "+12V", "2": "GND"}, "SMBJ15A", FP["SMB"], LC["TVS"], ref="D17")
place("CP", x0 + 50.8, y0 + 2.54, {"1": "+12V", "2": "GND"}, "1000uF 25V", FP["CP"], LC["C1000u"], ref="C1")
place("C", x0 + 68.58, y0 + 2.54, {"1": "+12V", "2": "GND"}, "100nF", FP["C"], LC["C100n"], ref="C2")

# 5 V logic regulator
y1 = y0 + 30.48
place("78M05", x0 + 25.4, y1, {"1": "+12V", "2": "GND", "3": "+5V"}, "CJ78M05", FP["DPAK"], LC["REG"], ref="U5")
place("C", x0 + 50.8, y1, {"1": "+12V", "2": "GND"}, "10uF 25V", FP["C0805"], LC["C10u"], ref="C3")
place("C", x0 + 68.58, y1, {"1": "+5V", "2": "GND"}, "10uF", FP["C0805"], LC["C10u"], ref="C4")
place("R", x0 + 50.8, y1 + 27.94, {"1": "+5V", "2": "PWR_LED"}, "1k", FP["R"], LC["R1k"])
place("LED", x0 + 68.58, y1 + 33.02, {"2": "PWR_LED", "1": "GND"}, "PWR (red)", FP["LED"], LC["LED"], ref="D18")
place("SolderJumper", x0 + 25.4, y1 + 20.32, {"1": "+5V", "2": "+5V_CHAIN"}, "5V to chain: LEAVE OPEN with USB", FP["JP"], ref="JP1")

# Chain connectors
y2 = y1 + 53.34
place("Conn2x5", x0, y2, {"1": "+5V_CHAIN", "2": "GND", "3": "DIN_J", "4": "GND", "5": "CLK_J",
                          "6": "GND", "7": "LATCH_J", "8": "GND", "9": "EN_J", "10": "GND"},
      "CHAIN IN", FP["IDC"], LC["IDC"], ref="J3")
place("Conn2x5", x0 + 40.64, y2, {"1": "+5V_CHAIN", "2": "GND", "3": "DOUT", "4": "GND", "5": "CLK_OUT",
                                  "6": "GND", "7": "LATCH_OUT", "8": "GND", "9": "EN_OUT", "10": "GND"},
      "CHAIN OUT", FP["IDC"], LC["IDC"], ref="J4")
# Input pull resistors
y3 = y2 + 27.94
for i, (net, to, val, lc) in enumerate([("~{OE}", "+5V", "10k", "R10k"), ("DIN", "GND", "10k", "R10k"),
                                         ("CLK_IN", "GND", "10k", "R10k"), ("LATCH_IN", "GND", "10k", "R10k")]):
    pins = {"1": to, "2": net} if to == "+5V" else {"1": net, "2": to}
    place("R", x0 - 5.08 + i * 15.24, y3, pins, val, FP["R"], LC[lc])

# Shift registers
y4 = y3 + 25.4
place("74HC595", x0 + 12.7, y4, {"14": "DIN", "11": "CLK_IN", "12": "LATCH_IN", "10": "+5V",
                                 "13": "~{OE}", "16": "+5V", "8": "GND",
                                 **{p: f"CH{i+1}_IN" for i, p in enumerate(["15", "1", "2", "3", "4", "5", "6", "7"])},
                                 "9": "U1_Q7S"}, "74HC595D", FP["SO16"], LC["HC595"], ref="U1")
place("74HC595", x0 + 12.7, y4 + 33.02, {"14": "U1_Q7S", "11": "CLK_IN", "12": "LATCH_IN", "10": "+5V",
                                         "13": "~{OE}", "16": "+5V", "8": "GND",
                                         **{p: f"CH{i+9}_IN" for i, p in enumerate(["15", "1", "2", "3", "4", "5", "6", "7"])},
                                         "9": "U2_Q7S"}, "74HC595D", FP["SO16"], LC["HC595"], ref="U2")
# Chain re-driver
y5 = y4 + 66.04
place("74HC125", x0 + 12.7, y5, {"2": "CLK_IN", "1": "GND", "5": "LATCH_IN", "4": "GND",
                                 "9": "EN_IN", "10": "GND", "12": "U2_Q7S", "13": "GND",
                                 "14": "+5V", "7": "GND", "3": "CLK_BUF", "6": "LATCH_BUF",
                                 "8": "EN_BUF", "11": "DOUT_BUF"}, "74HC125D", FP["SO14"], LC["HC125"], ref="U4")
for i, (a, b) in enumerate([("CLK_BUF", "CLK_OUT"), ("LATCH_BUF", "LATCH_OUT"),
                            ("EN_BUF", "EN_OUT"), ("DOUT_BUF", "DOUT")]):
    place("R", x0 + 45.72 + i * 15.24, y5 + 22.86, {"1": a, "2": b}, "33R", FP["R"], LC["R33"])
# Decoupling
for i in range(3):
    place("C", x0 + 45.72 + i * 15.24, y4 - 10.16, {"1": "+5V", "2": "GND"}, "100nF", FP["C"], LC["C100n"])
text(x0 + 40.64, y4 + 5.08, "C5-C7: one 100nF at each of U1, U2, U4 VCC")
# Mounting holes
for i in range(4):
    place("MountingHole", x0 + 45.72 + i * 10.16, y5 + 50.8, {}, "M3", FP["MH"], ref=f"H{i+1}")

# ---------------------------------------------------------------- 16 channels
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B", "C (next)", "spare", "spare", "spare"]
cx0, cy0, dx, dy = 139.7, 38.1, 68.58, 62.23
for n in range(16):
    col, row = n % 4, n // 4
    ox, oy = cx0 + col * dx, cy0 + row * dy
    ch = n + 1
    text(ox, oy - 3.81, f"CH{ch}  ({NOTES[n]})", 1.524)
    place("R", ox + 7.62, oy + 15.24, {"1": f"CH{ch}_IN", "2": ""}, "470R", FP["R"], LC["R470"])
    place("R", ox + 15.24, oy + 30.48, {"1": "", "2": "GND"}, "10k", FP["R"], LC["R10k"])
    place("NMOS", ox + 25.4, oy + 22.86, {"1": "", "3": f"CH{ch}_D", "2": "GND"},
          "AO3400A", FP["SOT23"], LC["Q"], ref=f"Q{ch}")
    wire(ox + 7.62, oy + 19.05, ox + 7.62, oy + 22.86)
    wire(ox + 7.62, oy + 22.86, ox + 15.24, oy + 22.86)
    wire(ox + 15.24, oy + 22.86, ox + 20.32, oy + 22.86)
    wire(ox + 15.24, oy + 26.67, ox + 15.24, oy + 22.86)
    junction(ox + 15.24, oy + 22.86)
    place("D_Schottky", ox + 49.53, oy + 8.89, {"1": "+12V", "2": f"CH{ch}_D"}, "SS34", FP["SMA"], LC["SS34"], ref=f"D{ch}")
    place("Conn2", ox + 53.34, oy + 22.86, {"1": "+12V", "2": f"CH{ch}_D"}, f"COIL {ch}", FP["TB"], LC["JC"], ref=f"J{ch+4}")
    place("R", ox + 40.64, oy + 36.83, {"1": "+12V", "2": ""}, "4.7k", FP["R"], LC["R4k7"])
    place("LED", ox + 48.26, oy + 44.45, {"2": "", "1": f"CH{ch}_D"}, "red", FP["LED"], LC["LED"], ref=f"D{ch+18}")
    wire(ox + 40.64, oy + 40.64, ox + 40.64, oy + 44.45)
    wire(ox + 40.64, oy + 44.45, ox + 44.45, oy + 44.45)

# ---------------------------------------------------------------- v0.3 additions (below the channels)
yb = 317.5
text(139.7, yb - 16.51, "REVERSE-POLARITY PROTECTION", 1.524)
place("PMOS", 157.48, yb + 7.62, {"1": "RP_G", "2": "+12V_FUSED", "3": "+12V"}, "AOD403", FP["DPAK"], LC["PFET"], ref="Q17")
place("D_Zener", 177.8, yb + 7.62, {"1": "+12V", "2": "RP_G"}, "BZT52C12", FP["SOD123"], LC["ZEN"], ref="D35")
place("R", 198.12, yb + 7.62, {"1": "RP_G", "2": "GND"}, "10k", FP["R"], LC["R10k"], ref="R63")

text(220.98, yb - 16.51, "ENABLE + 45 ms TIMEOUT  (t = 0.45 x R62 x C24; coils go off if LATCH pulses stop)", 1.524)
place("74HC123", 254.0, yb + 10.16, {"1": "GND", "2": "LATCH_IN", "3": "EN_IN", "14": "T_C", "15": "T_RC", "9": "+5V",
                                    "10": "GND", "11": "GND", "16": "+5V", "8": "GND", "13": None, "4": "~{OE}",
                                    "6": None, "7": None, "5": None, "12": None}, "74HC123D", FP["SO16"], LC["HC123"], ref="U3")
place("R", 287.02, yb + 2.54, {"1": "+5V", "2": "T_RC"}, "100k", FP["R"], LC["R100k"], ref="R62")
place("C", 299.72, yb + 2.54, {"1": "T_RC", "2": "T_C"}, "1uF", FP["C"], LC["C1u"], ref="C24")
place("C", 312.42, yb + 2.54, {"1": "+5V", "2": "GND"}, "100nF", FP["C"], LC["C100n"], ref="C25")
place("R", 325.12, yb + 2.54, {"1": "EN_IN", "2": "GND"}, "10k", FP["R"], LC["R10k"], ref="R64")

text(345.44, yb - 16.51, "CHAIN INPUT SERIES RESISTORS", 1.524)
for i, (a, b) in enumerate([("DIN_J", "DIN"), ("CLK_J", "CLK_IN"), ("LATCH_J", "LATCH_IN"), ("EN_J", "EN_IN")]):
    place("R", 350.52 + i * 15.24, yb + 2.54, {"1": a, "2": b}, "100R", FP["R"], LC["R100"], ref=f"R{58+i}")

text(139.7, yb + 30.48, "LOCAL 12 V CAPACITORS  (one beside each MOSFET, C8 = CH1 ... C23 = CH16)", 1.524)
for i in range(16):
    place("C", 144.78 + i * 15.24, yb + 45.72, {"1": "+12V", "2": "GND"}, "10uF 25V", FP["C0805"], LC["C10u"], ref=f"C{8+i}")

text(431.8, 34.29, "TEST POINTS", 1.524)
for i, n in enumerate(["+12V", "+5V", "GND", "DIN", "CLK_IN", "LATCH_IN", "EN_IN", "~{OE}"]):
    place("TestPoint", 436.88, 45.72 + i * 12.7, {"1": n}, n.replace("~{OE}", "/OE"), FP["TP"], ref=f"TP{i+1}")
text(464.82, 34.29, "Power flags for ERC", 1.524)
for i, n in enumerate(["+12V", "+12V_BUS", "GND"]):
    place("PWR_FLAG", 469.9, 45.72 + i * 12.7, {"1": n}, "PWR_FLAG", ref=f"#FLG0{i+1}")

# ---------------------------------------------------------------- write
def lib_symbol(name, s):
    pins = []
    types = PINTYPE.get(name, {})
    for (num, pname, px, py, ang, ln) in s["pins"]:
        pins.append(f'(pin {types.get(num, "passive")} line (at {f(px)} {f(py)} {ang}) (length {f(ln)}) '
                    f'(name "{pname}" {FONT}) (number "{num}" {FONT}))')
    hide_names = "" if s["names"] else "(pin_names (offset 0) hide)"
    if s["names"]:
        hide_names = "(pin_names (offset 1.016))"
    hide_nums = "" if s["numbers"] else "(pin_numbers hide)"
    power = "(power)" if name == "PWR_FLAG" else ""
    return (f'(symbol "pierre:{name}" {power} {hide_nums} {hide_names} (in_bom yes) (on_board yes) '
            f'(property "Reference" "{s["ref"]}" (at 0 0 0) {FONT}) '
            f'(property "Value" "{name}" (at 0 0 0) {HIDE}) '
            f'(property "Footprint" "" (at 0 0 0) {HIDE}) '
            f'(property "Datasheet" "" (at 0 0 0) {HIDE}) '
            f'(symbol "{name}_0_1" {" ".join(s["graphics"])}) '
            f'(symbol "{name}_1_1" {" ".join(pins)}))')


doc = [f'(kicad_sch (version 20230121) (generator eeschema) (uuid {ROOT}) (paper "A2") '
       '(title_block (title "Pierre one-octave solenoid driver") (date "2026-12-28") (rev "0.3") '
       '(comment 1 "16-ch low-side MOSFET driver, 74HC595 daisy chain, 12 V JF-0530B solenoids") '
       '(comment 2 "v0.3: ENABLE active high, latch timeout, reverse-polarity FET, 10 A fuse, 1 oz copper")) ',
       "(lib_symbols " + " ".join(lib_symbol(k, v) for k, v in SYMS.items()) + ")"]
doc += items
doc += placed
doc.append(f'(sheet_instances (path "/" (page "1")))')
doc.append(")")
open(OUT, "w").write("\n".join(doc) + "\n")

# also emit a sym-lib for reuse
lib = ["(kicad_symbol_lib (version 20220914) (generator pierre_gen)"]
for k, v in SYMS.items():
    lib.append(lib_symbol(k, v).replace(f'"pierre:{k}"', f'"{k}"', 1))
lib.append(")")
open(OUT.replace(".kicad_sch", ".kicad_sym").replace(PROJECT, "pierre"), "w").write("\n".join(lib) + "\n")
print("ok", len(placed), "symbols")
