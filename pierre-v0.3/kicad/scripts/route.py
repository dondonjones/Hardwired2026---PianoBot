#!/usr/bin/env python3
"""Step 2: route the logic nets with router.cpp (power, coil and gate copper is already drawn by gen_pcb.py).
Usage: route.py <board in> <board out> <router binary>"""
import math, re, subprocess, sys, pcbnew
mm, T = pcbnew.FromMM, pcbnew.ToMM
DRAWN = re.compile(r'GND$|\+12V|RP_G$|CH\d+_D$|Net-\(')
b = pcbnew.LoadBoard(sys.argv[1]); L = []
F, B = pcbnew.F_Cu, pcbnew.B_Cu
names = {}
for p in b.GetPads():
    n = p.GetNetCode(); c = p.GetPosition(); s = p.GetSize(); l = f'{int(p.IsOnLayer(F))} {int(p.IsOnLayer(B))}'
    if l == '0 0': continue
    n = n if n > 0 else 100000 + len(L)
    if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
        L.append(f'cap {n} {l} {T(c.x)} {T(c.y)} {T(c.x)} {T(c.y)} {T(s.x)/2}')
        if not p.GetDrillSize().x: L.append(f'novia {n} {l} {T(c.x)} {T(c.y)} {T(s.x)/2} {T(s.y)/2} 0')
    else:
        sz = (max(T(s.x), 1.0), max(T(s.y), 1.5)) if p.GetShape() == pcbnew.PAD_SHAPE_CUSTOM else (T(s.x), T(s.y))
        L.append(f'rect {n} {l} {T(c.x)} {T(c.y)} {sz[0]/2} {sz[1]/2} {-math.radians(p.GetOrientationDegrees())}')
        if not p.GetDrillSize().x: L.append(L[-1].replace('rect', 'novia', 1))
    if n < 100000 and not DRAWN.match(p.GetNetname()):
        names[n] = p.GetNetname(); L.append(f'pin {n} {T(c.x)} {T(c.y)} {l}')
for t in b.GetTracks():
    s, e, n = t.GetStart(), t.GetEnd(), t.GetNetCode(); via = t.GetClass() == 'PCB_VIA'
    l = '1 1' if via else ('1 0' if t.GetLayer() == F else '0 1')
    L.append(f'cap {n} {l} {T(s.x)} {T(s.y)} {T(e.x)} {T(e.y)} {T(t.GetWidth())/2}')
    if via and re.match(r'CH\d+_IN', t.GetNetname()): L.append(f'pin {n} {T(s.x)} {T(s.y)} 0 1')
for z in b.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox(); c = bb.GetCenter()
        L.append(f'keep -2 {int(z.IsOnLayer(F))} {int(z.IsOnLayer(B))} {T(c.x)} {T(c.y)} {T(bb.GetWidth())/2} {T(bb.GetHeight())/2} 0')
for n, nm in names.items(): L.append(f'net {n} {0.5 if nm.startswith("+5V") else 0.25}')
# the resistor pad and its drawn via are already joined: route to the via only
done = {re.search(r'\d+', nm).group(): n for n, nm in names.items() if re.match(r'CH\d+_IN', nm)}
for ch, n in done.items():
    pins = [i for i, x in enumerate(L) if x.startswith(f'pin {n} ')]
    pad = [i for i in pins if abs(float(L[i].split()[3]) - 24.7) < .01 or abs(float(L[i].split()[3]) - 75.3) < .01]
    for i in pad: L[i] = ''
r = subprocess.run([sys.argv[3]], input='\n'.join(x for x in L if x), text=True, capture_output=True)
print(r.stderr[-400:]); nt = nv = 0
for ln in r.stdout.splitlines():
    k, n, *a = ln.split(); a = list(map(float, a))
    if k == 'via':
        t = pcbnew.PCB_VIA(b); t.SetPosition(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetWidth(mm(0.6)); t.SetDrill(mm(0.3)); t.SetLayerPair(F, B); nv += 1
    else:
        t = pcbnew.PCB_TRACK(b); t.SetLayer(B if a[0] else F); t.SetWidth(mm(a[1])); nt += 1
        t.SetStart(pcbnew.VECTOR2I(mm(a[2]), mm(a[3]))); t.SetEnd(pcbnew.VECTOR2I(mm(a[4]), mm(a[5])))
    t.SetNetCode(int(n)); b.Add(t)
for z in [z for z in b.Zones() if z.GetZoneName() == 'TMP']: b.Remove(z)
b.Save(sys.argv[2]); print('added', nt, 'tracks', nv, 'vias')
