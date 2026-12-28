#!/usr/bin/env python3
"""Pierre octave board v0.3, step 1: place parts and draw the power, coil and gate copper.
Usage: gen_pcb.py <netlist> <out.kicad_pcb>     (KiCad 7 pcbnew API)"""
import os, re, sys, math, pcbnew

NET, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
FPLIB = "/usr/share/kicad/footprints/"
W = H = 100.0
F, B = pcbnew.F_Cu, pcbnew.B_Cu
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B", "C+", "", "", ""]

t = open(NET).read()
comps, tstamp, pinnet = {}, {}, {}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', t):
    comps[m.group(1)] = (m.group(2), m.group(3))
for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(tstamps "([0-9a-f-]{36})"\)', t, re.S):
    tstamp[m.group(1)] = m.group(2)
for blk in re.split(r"\(net \(code", t)[1:]:
    name = re.search(r'\(name "([^"]+)"\)', blk).group(1).lstrip("/")
    for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', blk):
        pinnet[(r, p)] = name

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
nets = {}
def net(name):
    if name not in nets:
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])
    return nets[name]

fps = {}
for ref, (val, fpid) in comps.items():
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(HERE, "..", "pierre.pretty") if lib == "pierre" else FPLIB + lib + ".pretty", name)
    if fp is None:
        raise SystemExit(f"missing footprint {fpid}")
    fp.SetReference(ref); fp.SetValue(val); fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetPath(pcbnew.KIID_PATH("/" + tstamp[ref]))
    board.Add(fp)
    for pad in fp.Pads():
        if (ref, pad.GetNumber()) in pinnet:
            pad.SetNet(net(pinnet[(ref, pad.GetNumber())]))
    fps[ref] = fp

placed = set()
def place(ref, x, y, rot=0):
    fps[ref].SetPosition(V(x, y)); fps[ref].SetOrientationDegrees(rot); placed.add(ref)

def part_on(netname, pin, prefix):
    return next(r for (r, p), n in pinnet.items() if n == netname and p == pin and r.startswith(prefix))

def track(pts, netname, w, layer=F):
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_TRACK(board); s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(mm(w))
        s.SetLayer(layer); s.SetNet(net(netname)); s.SetLocked(True); board.Add(s)

def via(x, y, netname, d=0.6, h=0.3):
    v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h))
    v.SetLayerPair(F, B); v.SetNet(net(netname)); v.SetLocked(True); board.Add(v)

def zone(name, netname, layer, pts, prio, full=False):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(net(netname)); z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(mm(x), mm(y))
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.3)); z.SetAssignedPriority(prio)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if full else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.6))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)

def keepout(name, layers, pts, tracks=True, vias=True, pour=False):
    k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetZoneName(name)
    k.SetDoNotAllowTracks(tracks); k.SetDoNotAllowVias(vias); k.SetDoNotAllowCopperPour(pour)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(l)
    k.SetLayerSet(ls); o = k.Outline(); o.NewOutline()
    for x, y in pts: o.Append(mm(x), mm(y))
    board.Add(k)

def silk(x, y, s, size=1.0, rot=0):
    x_ = pcbnew.PCB_TEXT(board); x_.SetText(s); x_.SetPosition(V(x, y)); x_.SetLayer(pcbnew.F_SilkS)
    x_.SetTextSize(V(size, size)); x_.SetTextThickness(mm(size * 0.15)); x_.SetTextAngleDegrees(rot); board.Add(x_)

def refpos(r, x, y, rot=0, size=0.8):
    q_ = fps[r].Reference(); q_.SetPosition(V(x, y)); q_.SetTextAngleDegrees(rot - fps[r].GetOrientationDegrees()); q_.SetKeepUpright(True)
    q_.SetTextSize(V(size, size)); q_.SetTextThickness(mm(0.12 if size < 1 else 0.15))

# ---------------------------------------------------------------- 16 identical channel cells
PITCH, X0 = 11.0, 11.5
for ch in range(1, 17):
    top = ch <= 8
    xc = X0 + ((ch - 1) % 8) * PITCH
    T = (lambda dx, y: (xc + dx, y)) if top else (lambda dx, y: (xc - dx, H - y))
    def P(ref, dx, y, rot): place(ref, *T(dx, y), rot if top else (rot + 180) % 360)
    q = f"Q{ch}"; gate = pinnet[(q, "1")]; drain = f"CH{ch}_D"
    led = f"D{ch + 18}"; ledn = pinnet[(led, "2")]
    P(f"J{ch + 4}", 1.75, 5.6, 180)               # wire entry faces the board edge
    P(f"D{ch}", -3.0, 15.0, 270)                  # flyback, cathode (+12 V) nearest the terminal
    P(part_on(ledn, "2", "R"), 3.2, 12.6, 270)
    P(led, 3.2, 16.8, 90)
    P(q, 0.0, 21.6, 90)                           # drain faces the coil, gate and source face the logic
    P(part_on(gate, "1", "R"), -3.2, 22.8, 180)   # 10k pull-down
    P(part_on(gate, "2", "R"), -3.2, 24.7, 0)     # 470R series
    P(f"C{ch + 7}", 3.5, 22.54, 180)              # local 10 uF: GND pad beside the MOSFET source
    track([T(0, 20.66), T(0, 17.6), T(-0.5, 17.0), T(-0.5, 7.6), T(-1.75, 5.6)], drain, 1.2)
    track([T(-3.0, 17.0), T(-0.5, 17.0)], drain, 1.2)
    track([T(3.2, 17.59), T(0, 17.59)], drain, 0.3)
    track([T(3.2, 13.42), T(3.2, 16.01)], ledn, 0.3)
    track([T(-2.38, 24.7), T(-2.38, 22.8), T(-1.2, 22.8), T(-0.95, 22.54)], gate, 0.3)
    track([T(-4.02, 24.7), T(-4.0, 25.9)], f"CH{ch}_IN", 0.25); via(*T(-4.0, 25.9), f"CH{ch}_IN")
    track([T(-4.02, 22.8), T(-4.02, 21.5)], "GND", 0.4); via(*T(-4.02, 21.5), "GND")
    for dx, y in [(0.95, 24.0), (1.9, 24.0), (2.85, 24.0), (1.9, 25.0), (2.25, 21.2)]:
        via(*T(dx, y), "GND")
    zone(f"GND_CH{ch}", "GND", F, [T(0.45, 20.8), T(3.0, 20.8), T(3.3, 24.5), T(2.4, 25.6), T(0.45, 25.6)], 10, True)
    lab = f"{ch} {NOTES[ch - 1]}".strip()
    silk(xc, 10.4 if top else H - 10.4, lab, 1.1)

# ---------------------------------------------------------------- power input (left)
place("J1", 6.6, 47.46, 270)
place("F1", 4.0, 36.6, 0)          # pins at x 4/9 (+12V_BUS) and 13.1/18.1 (+12V_FUSED)
place("Q17", 27.3, 37.6, 180)      # tab = drain = fused input, source at (32.3, 35.3)
place("D35", 41.0, 40.0, 270); place("R63", 41.0, 44.2, 270)
place("D17", 23.5, 44.0, 180)
place("C1", 26.5, 51.7, 180)
place("C2", 38.4, 49.0, 0)
place("U5", 16.0, 62.7, 180); place("C3", 24.4, 62.6, 90); place("C4", 20.0, 58.1, 180)
place(part_on("PWR_LED", "2", "R"), 5.5, 60.0, 0); place("D18", 5.5, 62.6, 180)

# ---------------------------------------------------------------- logic
place("U1", 50.0, 43.5, 270); place("C5", 57.6, 46.0, 90)
place("U2", 50.0, 57.5, 90);  place("C6", 42.4, 55.0, 90)
place("U3", 67.5, 41.5, 0);   place("C25", 73.6, 35.6, 0)
place("C24", 73.6, 38.9, 270); place("R62", 76.0, 38.2, 270)
place("U4", 67.5, 57.5, 0);   place("C7", 73.6, 53.7, 270)
place("R2", 60.0, 50.6, 0);   place("JP1", 78.0, 51.0, 90)
place("J3", 83.0, 39.5, 90);  place("J4", 83.0, 65.5, 90)
for k, (s, p, o) in enumerate([("R58", "R3", "R9"), ("R59", "R4", "R6"), ("R60", "R5", "R7"), ("R61", "R64", "R8")]):
    x = 85.54 + 2.54 * k
    place(s, x, 45.0, 270); place(p, x, 48.2, 270); place(o, x, 57.0, 270)
    place(f"TP{4 + k}", x, 52.3)
place("TP8", 60.0, 53.6); place("TP1", 32.0, 60.0); place("TP2", 42.4, 63.6); place("TP3", 39.8, 63.6)
HOLES = [(3.5, 3.5), (96.5, 3.5), (3.5, 96.5), (96.5, 96.5)]
for k, (x, y) in enumerate(HOLES):
    place(f"H{k + 1}", x, y)
assert placed == set(fps), set(fps) - placed

track([(73.6, 54.48), (74.8, 54.48)], "GND", 0.4); via(74.8, 54.48, "GND")      # C7 ground
# G of Q17 crosses under the +12 V column on the bottom layer
track([(32.34, 39.88), (32.34, 41.3)], "RP_G", 0.4); via(32.34, 41.3, "RP_G")
track([(32.34, 41.3), (39.4, 41.65)], "RP_G", 0.3, B); via(39.4, 41.65, "RP_G")
track([(39.4, 41.65), (41.0, 41.65), (41.0, 43.38)], "RP_G", 0.3)

# ---------------------------------------------------------------- outline, zones, keepouts
for (x1, y1, x2, y2) in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]:
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
e = 0.5
zone("GND_BOTTOM", "GND", B, [(e, e), (W - e, e), (W - e, H - e), (e, H - e)], 0)
zone("GND_TOP", "GND", F, [(e, e), (W - e, e), (W - e, H - e), (e, H - e)], 0)
zone("+12V", "+12V", F, [(e, e), (W - e, e), (W - e, 32.2), (41.8, 32.2), (41.8, 39.4), (39.6, 39.9), (38.2, 42.0), (38.2, 67.8),
                         (W - e, 67.8), (W - e, H - e), (e, H - e), (e, 67.8), (19.6, 67.8), (19.6, 63.4), (25.0, 62.9),
                         (25.0, 43.4), (30.0, 42.2), (30.0, 32.2), (e, 32.2)], 2)
zone("12V_UNFUSED", "+12V_BUS", F, [(0.8, 33.0), (11.0, 33.0), (11.0, 49.6), (0.8, 49.6)], 3, True)
zone("12V_FUSED", "+12V_FUSED", F, [(11.3, 33.0), (29.7, 33.0), (29.7, 41.8), (11.3, 41.8)], 3, True)
for k, (x, y) in enumerate(HOLES):         # issue 3: no copper within 4 mm of any screw
    keepout(f"SCREW{k + 1}", (F, B), [(x + 4.35 * math.cos(a * math.pi / 24), y + 4.35 * math.sin(a * math.pi / 24)) for a in range(48)], pour=True)
for ref in ["J1", "F1", "C1", "D17", "Q17"] + [f"J{k}" for k in range(5, 21)] + [f"D{k}" for k in range(1, 17)]:
    fps[ref].SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
for ref in ("J3", "J4"):
    for pd in fps[ref].Pads(): pd.SetThermalGap(mm(0.2)); pd.SetThermalSpokeWidth(mm(0.5))
fps["D35"].SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL); fps["U5"].SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
# routing guides: keep signals out of the power areas (removed again after routing)
for n, ls, r in [("TMP", (F,), (e, 26.6, W - e, 32.6)), ("TMP", (F,), (e, 67.4, W - e, 73.4)), ("TMP", (F,), (e, 32.6, 38.5, 57.0)), ("TMP", (F,), (22.2, 57.0, 38.5, 67.4)),
                 ("TMP", (B,), (e, e, W - e, 25.4)), ("TMP", (B,), (e, 74.6, W - e, H - e)), ("TMP", (B,), (e, 32.8, 28.0, 56.0)), ("TMP", (F,), (e, e, W - e, 26.6)), ("TMP", (F,), (e, 73.4, W - e, H - e))]:
    x1, y1, x2, y2 = r
    keepout(n, ls, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)])

# ---------------------------------------------------------------- silkscreen
silk(46.6, 51.0, "Pierre the Piano v0.3", 1.3)
silk(15.8, 46.4, "+12V", 1.5); silk(16.4, 55.6, "GND -", 1.5)
silk(6.3, 57.0, "12V DC ONLY", 1.0)
silk(12.5, 32.3, "F1: 10A ATO FUSE", 1.2)
silk(88, 32.6, "CHAIN IN  EN=HIGH", 1.0); silk(88, 71.0, "CHAIN OUT", 1.0)
silk(78.0, 46.2, "JP1 5V OUT", 1.0); silk(78.0, 47.8, "OPEN IF USB", 1.0); refpos("JP1", 75.6, 51.0); refpos("J3", 80.0, 44.0, 0, 1.0); refpos("J4", 79.4, 70.2, 0, 1.0)
for x, s in zip((85.54, 88.08, 90.62, 93.16), ("DAT", "CLK", "LAT", "EN")): silk(x, 54.3, s, 0.8)
silk(60, 55.5, "/OE", 0.8); silk(32.0, 61.8, "12V", 0.8); silk(42.4, 65.4, "5V", 0.8); silk(39.8, 65.4, "GND", 0.8)
for r, fp in fps.items():
    x_ = fp.Reference(); small = comps[r][1].split(":")[1].startswith(("R_0603", "C_0603", "LED"))
    sz = 0.8 if small else 1.0
    x_.SetTextSize(V(sz, sz)); x_.SetTextThickness(mm(0.15 if sz == 1.0 else 0.12))
    if r[0] == "H" or r.startswith("TP"): x_.SetVisible(False)
for ch in range(1, 17):
    xc = X0 + ((ch - 1) % 8) * PITCH; tp = ch <= 8
    T = (lambda dx, y: (xc + dx, y)) if tp else (lambda dx, y: (xc - dx, H - y))
    gate = pinnet[(f"Q{ch}", "1")]; led = f"D{ch + 18}"
    refpos(f"J{ch + 4}", *T(0, 3.2)); refpos(f"Q{ch}", *T(1.7, 19.5)); refpos(f"C{ch + 7}", *T(4.2, 21.1))
    refpos(part_on(gate, "1", "R"), *T(-2.95, 21.3)); refpos(part_on(gate, "2", "R"), *T(-2.1, 26.1))
    refpos(led, *T(4.7, 16.8), 90); refpos(part_on(pinnet[(led, "2")], "2", "R"), *T(4.7, 12.6), 90)
    refpos(f"D{ch}", *T(-5.3, 15.0), 90)
for r, *a in [("Q17", 36.0, 35.3), ("D17", 18.2, 44.0), ("C4", 17.4, 58.1), ("R62", 76.5, 34.0), ("C24", 73.6, 41.2), ("C3", 24.4, 60.1)]: refpos(r, *a)
fps["F1"].Reference().SetVisible(False)
board.GetDesignSettings().SetCopperLayerCount(2)
board.Save(OUT)
print("placed", len(fps))
