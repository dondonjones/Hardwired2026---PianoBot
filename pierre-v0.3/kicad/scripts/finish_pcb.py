#!/usr/bin/env python3
"""Step 3: ground vias (issue 6), zone fill. Usage: finish_pcb.py <in> <out>"""
import sys, pcbnew
mm, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu
b = pcbnew.LoadBoard(sys.argv[1]); gnd = b.GetNetcodeFromNetname('GND')
pads = list(b.GetPads()); tracks = list(b.GetTracks())
foreign = [(i.GetEffectiveShape(l), i.GetBoundingBox()) for i in pads + tracks for l in (F, B) if i.IsOnLayer(l) and i.GetNetCode() != gnd]
for _, bb in foreign: bb.Inflate(mm(0.52))
holes = [(p.GetPosition(), p.GetDrillSize().x / 2) for p in pads if p.GetDrillSize().x] + \
        [(t.GetPosition(), t.GetDrill() / 2) for t in tracks if t.GetClass() == 'PCB_VIA']
smd = [p for p in pads if not p.GetDrillSize().x]
power = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname().startswith('+12V')]
rules = [z for z in b.Zones() if z.GetIsRuleArea()]
def ok(x, y, avoid_power=True, in_pad=False):
    p = V(x, y)
    if not (0.9 < x < 99.1 and 0.9 < y < 99.1): return False
    if any(z.Outline().Collide(p, mm(0.3)) for z in rules): return False
    if avoid_power and any(z.Outline().Collide(p, mm(0.65)) for z in power): return False
    if any((h - p).EuclideanNorm() < r + mm(0.15 + 0.52) for h, r in holes): return False
    if not in_pad and any(q.GetEffectiveShape(F).Collide(p, mm(0.36)) for q in smd if q.GetNetCode() == gnd): return False   # no solder theft
    m = mm(0.52)
    return not any(s.Collide(p, m) for s, bb in foreign if bb.Contains(p))
def seg_ok(a, c, w=0.3):
    s = pcbnew.SHAPE_SEGMENT(V(*a), V(*c), mm(w))
    return not any(p.GetEffectiveShape(F).Collide(s, mm(0.2)) for p in pads if p.IsOnLayer(F) and p.GetNetCode() != gnd) and \
           not any(t.GetEffectiveShape(F).Collide(s, mm(0.2)) for t in tracks if t.IsOnLayer(F) and t.GetNetCode() != gnd)
n = [0, 0, 0]
def via(x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetLayerPair(F, B); v.SetNetCode(gnd); b.Add(v)
    holes.append((V(x, y), mm(0.15)))
def near(x, y, rad):
    return any((h - V(x, y)).EuclideanNorm() < mm(rad) for h, r in holes[len0:])
len0 = len(holes)
import math
# a via beside every ground SMD pad outside the channel cells (those have their own)
for p in smd:
    if p.GetNetCode() != gnd or not p.IsOnLayer(F): continue
    x, y = T(p.GetPosition().x), T(p.GetPosition().y)
    if y < 26 or y > 74: continue
    cand = sorted(((r, a) for r in (0.8, 1.0, 1.2, 1.4, 1.7, 2.0, 2.4) for a in range(0, 360, 15)))
    for r, a in cand:
        c = (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)))
        if ok(*c) and seg_ok((x, y), c):
            via(*c); t = pcbnew.PCB_TRACK(b); t.SetStart(V(x, y)); t.SetEnd(V(*c)); t.SetWidth(mm(0.3)); t.SetLayer(F); t.SetNetCode(gnd); b.Add(t); n[0] += 1; break
    else: print('no via near', round(x, 2), round(y, 2))
# J1 ground: ring of vias so all the coil current reaches the bottom plane on both faces
for a in range(0, 360, 30):
    c = (6.6 + 2.3 * math.cos(math.radians(a)), 52.54 + 2.3 * math.sin(math.radians(a)))
    if ok(*c): via(*c); n[1] += 1
# stitching grid over the rest of the ground pour
y = 33.5
while y < 67:
    x = 1.5
    while x < 99:
        for dx, dy in [(0, 0), (.6, 0), (-.6, 0), (0, .6), (0, -.6), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
            if near(x, y, 2.2): break
            if ok(x + dx, y + dy): via(x + dx, y + dy); n[2] += 1; break
        x += 4
    y += 4
print('ground vias: beside pads %d, around J1 %d, stitching %d' % tuple(n))
b.Save(sys.argv[2])
b = pcbnew.LoadBoard(sys.argv[2]); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
