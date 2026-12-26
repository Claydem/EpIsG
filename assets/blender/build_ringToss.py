"""Ring Toss Fairground Stall (ringToss -> ring-toss, 2x2 tiles) - Sector III Thrill Bay."""
import sys, math
sys.path.insert(0, r"d:\Володимир Воловик\EpIslG\assets\blender")
from _lib import reset_scene, Builder, finish_and_export

reset_scene()
b = Builder()

# 1. Weathered Granite & Timber Boardwalk Plinth (2x2: [-1.92, 1.92])
b.plinth_2x2(hw=1.90, hd=1.90, h=0.28, wet_h=0.06)
for ix in range(14):
    b.box("teak_warm" if ix % 2 == 0 else "timber_weathered", -1.62 + ix*0.25, 0.0, 0.325, 0.23, 3.48, 0.03)
# Crimson fairground runner carpet in front of throwing counter
b.box("velvet_red", 0.0, -0.78, 0.348, 2.40, 1.48, 0.02)
b.box("gold_accent", 0.0, -1.52, 0.352, 2.42, 0.06, 0.022)

# 2. Colonial Fairground Timber Booth & Striped Crimson-and-Cream Marquee Awning (Y in [0.15, 1.56])
b.box("varnished_teak", 0.0, 1.42, 1.24, 3.16, 0.14, 1.84)  # back prize wall
for sx in (-1.52, 1.52):
    b.box("varnished_teak", sx, 0.78, 1.24, 0.14, 1.32, 1.84)  # side booth walls
    b.cyl("varnished_teak", sx, -0.22, 1.24, 0.07, 0.07, 1.84, segs=8)  # front awning posts
# Serving & Throwing Counter (Y = 0.08, Z = 0.34 .. 1.06)
b.box("crimson_awning", 0.0, 0.10, 0.68, 3.04, 0.56, 0.68)
b.box("teak_warm",      0.0, 0.10, 1.05, 3.18, 0.68, 0.07)
b.box("tarnished_brass", 0.0, -0.22, 0.72, 3.06, 0.03, 0.06)

# Target Pegs, Bottles & Throwing Rings on the Counter + Prize Shelves on Back Wall!
for ix in range(6):
    px = -1.10 + ix * 0.44
    b.cyl("cream_canvas", px, 0.12, 1.22, 0.055, 0.032, 0.28, segs=8)
    b.cyl("crimson_awning", px, 0.12, 1.32, 0.038, 0.035, 0.06, segs=8)
for ix in range(5):
    b.torus("tarnished_brass" if ix % 2 == 0 else "velvet_red", -0.88 + ix*0.44, -0.06, 1.11, 0.12, 0.022, maj=10, min_s=4)
# Back prize display shelves laden with plush/golden trinket globes & miniature idols
for sz in (1.10, 1.54):
    b.box("teak_warm", 0.0, 1.26, sz, 2.94, 0.26, 0.04)
    for ix in range(7):
        px = -1.20 + ix * 0.40
        if (ix + int(sz*10)) % 3 == 0:
            b.sphere("gold_accent", px, 1.24, sz + 0.14, 0.11, subdiv=1)
        elif (ix + int(sz*10)) % 3 == 1:
            b.cyl("verdigris_copper", px, 1.24, sz + 0.15, 0.07, 0.04, 0.24, segs=6)
        else:
            b.sphere("navy_canvas", px, 1.24, sz + 0.13, 0.10, subdiv=1)

# 3. Pitched Striped Fairground Tent Roof & Warm Carnival Bulb Garland
n_stripes = 15
for i in range(n_stripes):
    sx = -1.62 + (i + 0.5) * (3.24 / n_stripes)
    mk = "crimson_awning" if i % 2 == 0 else "cream_canvas"
    b.box(mk, sx, 0.12, 2.34, 3.24/n_stripes + 0.002, 1.46, 0.06, rot=(0.36, 0, 0))
    b.box(mk, sx, 1.22, 2.40, 3.24/n_stripes + 0.002, 0.98, 0.06, rot=(-0.38, 0, 0))
    # Scalloped front valance
    b.box(mk, sx, -0.58, 2.00, 3.24/n_stripes + 0.002, 0.03, 0.18)
# Ornate Signboard Crest + Brass Finial + String of Warm Carnival Bulbs
b.box("varnished_teak", 0.0, -0.58, 2.32, 2.24, 0.08, 0.34)
b.box("tarnished_brass", 0.0, -0.63, 2.32, 2.12, 0.02, 0.24)
b.torus("gold_accent", 0.0, -0.63, 2.58, 0.16, 0.028, maj=10, min_s=4, rot=(math.pi/2, 0, 0))
for i in range(9):
    b.sphere("lantern_glow", -1.44 + i * 0.36, -0.60, 2.10, 0.048, subdiv=1)
# Front perimeter rope posts & barrels
for sx in (-1.56, 1.56):
    b.barrel(sx, -1.28, 0.34, r=0.15, h=0.38)
    b.lamp_head(sx, -1.62, 0.34, scale=1.0)

finish_and_export(b, "ringToss", babylon_name="ring-toss", icon_kind="ringToss", mat_id_base=5300, ortho_scale=6.0)
