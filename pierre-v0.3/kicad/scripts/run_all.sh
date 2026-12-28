#!/bin/sh
# Rebuild the v0.3 board from the scripts (KiCad 7.0.11, Linux). This OVERWRITES pierre_octave.kicad_pcb:
# once you start editing the board by hand in KiCad, don't run it again.
set -e
cd "$(dirname "$0")/.."
W=$(mktemp -d)
g++ -O2 -std=c++17 -o "$W/router" scripts/router.cpp
kicad-cli sch export netlist pierre_octave.kicad_sch -o "$W/pierre.net"
cp pierre_octave.kicad_pro "$W/layout.kicad_pro"; cp pierre_octave.kicad_pro "$W/routed.kicad_pro"
python3 scripts/gen_pcb.py "$W/pierre.net" "$W/layout.kicad_pcb"
python3 scripts/route.py "$W/layout.kicad_pcb" "$W/routed.kicad_pcb" "$W/router"
python3 scripts/finish_pcb.py "$W/routed.kicad_pcb" pierre_octave.kicad_pcb
