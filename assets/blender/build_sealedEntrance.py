"""Floodproof Sealed Bunker Entrance (sealedEntrance -> sealed-entrance, 1x1 tile) - Sector V."""
import sys, math
sys.path.insert(0, r"d:\Володимир Воловик\EpIslG\assets\blender")
from _lib import reset_scene, Builder, finish_and_export

reset_scene()
b = Builder()

# 1. Raised Floodproof Concrete & Granite Storm Embankment Berm (1x1: [-0.95, 0.95])
b.box("granite_wet",   0.0, 0.0, 0.06, 1.90, 1.90, 0.12)
b.box("concrete_aged", 0.0, 0.0, 0.24, 1.82, 1.82, 0.28)
b.box("granite_light", 0.0, 0.0, 0.40, 1.88, 1.88, 0.06)
# Perimeter storm curb lip + recessed iron drainage grates around bunker apron
for sx in (-0.86, 0.86):
    b.box("concrete_aged", sx, 0.0, 0.50, 0.14, 1.84, 0.16)
b.box("concrete_aged", 0.0, 0.86, 0.50, 1.84, 0.14, 0.16)
b.box("iron_dark", 0.0, -0.78, 0.435, 1.12, 0.20, 0.03)
for ix in range(5):
    b.box("steel_weathered", -0.44 + ix*0.22, -0.78, 0.45, 0.04, 0.20, 0.02)

# 2. Sloped Armored Concrete-and-Navy-Steel Sluice Bunker Shell (Z = 0.42 .. 1.56)
b.box("concrete_aged",  0.0, 0.14, 0.92, 1.44, 1.28, 0.98)
b.box("navy_steel",     0.0, 0.14, 1.46, 1.52, 1.36, 0.16)
b.box("verdigris_copper", 0.0, 0.14, 1.58, 1.24, 1.08, 0.12)
# Heavy side concrete storm buttresses
for sx in (-0.76, 0.76):
    b.box("granite_mid", sx, 0.14, 0.84, 0.22, 1.02, 0.82, rot=(0, sx*0.18, 0))

# 3. Massive Circular Riveted Bulkhead Blast Door, Brass Locking Wheel & Violet Rune Seal!
b.cyl("navy_steel",      0.0, -0.50, 0.92, 0.44, 0.44, 0.12, segs=12, rot=(math.pi/2, 0, 0))
b.torus("steel_weathered", 0.0, -0.56, 0.92, 0.42, 0.045, maj=12, min_s=4, rot=(math.pi/2, 0, 0))
# Tarnished brass heavy handwheel lock in center of pressure door
b.torus("tarnished_brass", 0.0, -0.60, 0.92, 0.22, 0.028, maj=10, min_s=4, rot=(math.pi/2, 0, 0))
b.box("tarnished_brass",   0.0, -0.60, 0.92, 0.42, 0.025, 0.03)
b.box("tarnished_brass",   0.0, -0.60, 0.92, 0.03, 0.025, 0.42)
b.sphere("rune_violet",    0.0, -0.62, 0.92, 0.065, subdiv=1)  # subtle glowing violet lock core!

# Rooftop Steel Snorkel Ventilation Pipe, Pressure Gauge & Amber Storm Warning Light
b.cyl("steel_weathered", -0.42, 0.36, 1.82, 0.10, 0.10, 0.46, segs=8)
b.cyl("iron_dark",       -0.42, 0.26, 2.04, 0.12, 0.12, 0.24, segs=8, rot=(math.pi/2, 0, 0))
b.cyl("iron_dark",        0.44, -0.22, 1.72, 0.06, 0.04, 0.24, segs=6)
b.sphere("lantern_glow",  0.44, -0.22, 1.88, 0.09, subdiv=1)
b.box("rune_violet",      0.0, -0.52, 1.46, 0.42, 0.04, 0.06)

finish_and_export(b, "sealedEntrance", babylon_name="sealed-entrance", icon_kind="sealedEntrance", mat_id_base=7200, ortho_scale=3.25)
