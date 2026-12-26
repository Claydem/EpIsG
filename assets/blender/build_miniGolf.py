"""Resort Mini-Golf Course (miniGolf -> mini-golf, 2x2 tiles) - Sector III Thrill Bay."""
import sys, math
sys.path.insert(0, r"d:\Володимир Воловик\EpIslG\assets\blender")
from _lib import reset_scene, Builder, finish_and_export

reset_scene()
b = Builder()

# 1. Weathered Granite Curb Border & Manicured Green Putting Course (2x2: [-1.92, 1.92])
b.plinth_2x2(hw=1.90, hd=1.90, h=0.26, wet_h=0.06)
b.box("turf_green", 0.0, 0.0, 0.31, 3.56, 3.56, 0.06)
# Raised stone coping walls framing the mini-golf course (leaving front tee entry open)
b.box("granite_light", -1.78, 0.0, 0.39, 0.18, 3.66, 0.16)
b.box("granite_light",  1.78, 0.0, 0.39, 0.18, 3.66, 0.16)
b.box("granite_light",  0.0,  1.78, 0.39, 3.66, 0.18, 0.16)
b.box("granite_light", -1.08, -1.78, 0.39, 1.48, 0.18, 0.16)
b.box("granite_light",  1.08, -1.78, 0.39, 1.48, 0.18, 0.16)
# Curved wooden fairway divider rails + sand bunker trap + stone stepping path
b.box("varnished_teak", -0.25, -0.30, 0.37, 0.12, 1.85, 0.12)
b.box("varnished_teak",  0.55,  0.42, 0.37, 1.42, 0.12, 0.12)
b.cyl("sand_beach", -1.02, -0.78, 0.345, 0.46, 0.42, 0.025, segs=10)
b.cyl("water_turquoise", 1.06, -0.88, 0.345, 0.48, 0.48, 0.025, segs=10)
# Little timber bridge over water hazard
b.box("teak_warm", 1.06, -0.88, 0.40, 0.44, 1.02, 0.05)

# 2. Iconic Miniature Colonial Windmill Obstacle with Rotating Timber Sails (center-back X=-0.42, Y=0.72)
wx, wy = -0.42, 0.72
b.cyl("granite_mid",    wx, wy, 0.46, 0.46, 0.42, 0.24, segs=8)
b.cyl("whitewash",      wx, wy, 1.02, 0.40, 0.28, 0.90, segs=8)
b.box("obsidian_stone", wx, wy - 0.36, 0.44, 0.22, 0.10, 0.22)  # ball tunnel archway
b.cyl("verdigris_copper", wx, wy, 1.62, 0.34, 0.04, 0.36, segs=8)
b.sphere("tarnished_brass", wx, wy, 1.82, 0.048, subdiv=1)
# 4 Windmill timber sail blades with canvas panels on front hub
b.cyl("tarnished_brass", wx, wy - 0.36, 1.24, 0.06, 0.06, 0.16, segs=8, rot=(math.pi/2, 0, 0))
for k in range(4):
    ang = k * math.pi / 2.0 + 0.38
    dx, dz = math.cos(ang), math.sin(ang)
    b.box("varnished_teak", wx + dx*0.36, wy - 0.42, 1.24 + dz*0.36, 0.72, 0.03, 0.05, rot=(0, -ang, 0))
    b.box("cream_canvas",   wx + dx*0.42 - dz*0.08, wy - 0.43, 1.24 + dz*0.42 + dx*0.08, 0.48, 0.02, 0.14, rot=(0, -ang, 0))

# 3. Subtle Dark-Obsidian & Brass Miniature Occult Obelisk Hole Marker (X = 1.18, Y = 1.06)
ox, oy = 1.18, 1.06
b.box("granite_light",  ox, oy, 0.42, 0.42, 0.42, 0.18)
b.cyl("obsidian_stone", ox, oy, 0.88, 0.16, 0.09, 0.78, segs=4, rot=(0, 0, math.pi/4))
b.cyl("gold_accent",    ox, oy, 1.38, 0.092, 0.006, 0.22, segs=4, rot=(0, 0, math.pi/4))

# 4. Putting Holes with Brass Flagpoles, Crimson Pennants, Golf Balls & Club Rack
for hx, hy in ((-1.10, 1.08), (0.98, 0.05), (-0.98, -1.24)):
    b.cyl("obsidian_stone", hx, hy, 0.345, 0.09, 0.09, 0.015, segs=8)
    b.cyl("tarnished_brass", hx, hy, 0.84, 0.016, 0.014, 0.98, segs=6)
    b.box("velvet_red", hx + 0.14, hy, 1.22, 0.28, 0.02, 0.17)
b.sphere("linen_white", 0.02, -1.32, 0.37, 0.05, subdiv=1)
b.sphere("linen_white", -0.40, 0.12, 0.37, 0.05, subdiv=1)
# Corner brass lamps & tropical shrubs
b.lamp_head(-1.76, -1.76, 0.48, scale=0.85)
b.lamp_head( 1.76, -1.76, 0.48, scale=0.85)
b.ivy_cluster([(-1.52, 1.52, 0.50, 0.22), (1.52, 1.52, 0.50, 0.22), (-1.52, 0.08, 0.46, 0.16)])

finish_and_export(b, "miniGolf", babylon_name="mini-golf", icon_kind="miniGolf", mat_id_base=5400, ortho_scale=5.8)
