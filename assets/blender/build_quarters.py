"""Hero Sector V Building 5/5: 'Покои последователей' (quarters, 2x2 tiles — Pure Neon AAA 2K PBR)
Subterranean Monastic Acolyte Dormitory (Open-Top Cutaway) — Exact 1:1 Match to assets/concepts/quarters-spec.png!

Orientation & Alignment:
- Built for EpIslG isometric underground camera at (+X, -Y, +Z) Blender -> (+X, +Y, -Z) Babylon:
  TALL GOTHIC WALLS on Back-Left (-X) & Back-Right (+Y); STEPPED-LOW CUTAWAY WALLS on Front-Left (-Y) & Front-Right (+X).
- ALL 6 carved dark-oak monastic beds are EXACTLY aligned to `quartersSlots(6)` in `community-layout.ts`:
  X = ±1.14, Y = -1.20, -0.07, +1.06 (scaled 0.9792 -> in-game X = ±1.12, Z = -1.20, -0.07, +1.06)!

ZERO All-Seeing Eyes, ZERO Masonic symbols, ZERO pentagrams — pure dark monastic subterranean craft:
- A. Wet dark-basalt 2x2 flagstone floor slab (X, Y in [-1.92, +1.92], Z=0..0.24) with worn burgundy central
     woven runner carpet trimmed in antique gold braid
- B. Breakout 01: Six carved dark-oak monastic sleeping cots in 2 symmetrical rows of 3 with cream woven linen
     mattresses, plump pillows, folded deep-burgundy wool blankets, turned oak posts & iron-bound footlockers
- C. Breakout 02: Tall rear (+Y) pointed Gothic stone alcoves featuring a carved oak washbasin & ceramic pitcher
     cabinet with glowing votive candles, plus wooden wall pegs holding sculpted draped hooded charcoal cloaks
- D. Breakout 03: Tall back-left (-X) Gothic blind-arcade wall crowned with a sculpted 3D Ammonite-Spiral keystone
     relief, warm glowing forged-iron wall lantern sconces, stepped-low cutaway front walls & unified 3D moss/cracks
- 2K Cycles procedural PBR bake -> 1 draw call quarters.babylon + icon-quarters.png
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator, upgrade_materials_with_cracks_and_moss

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Monastic Stone & Burgundy Wool)
# ---------------------------------------------------------------------------
def build_procedural_materials():
    mats = {}

    def make_base(name):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        nt = m.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        tc = nodes.new('ShaderNodeTexCoord')
        tc.location = (-1400, 0)
        mats[name] = m
        return m, nt, nodes, links, bsdf, tc

    def add_noise(nodes, links, vec_out, scale, detail=9.0, rough=0.68, dist=0.0):
        n = nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        links.new(vec_out, n.inputs['Vector'])
        return n

    def add_ramp(nodes, links, fac_out, stops):
        r = nodes.new('ShaderNodeValToRGB')
        elts = r.color_ramp.elements
        while len(elts) > 2:
            elts.remove(elts[-1])
        elts[0].position, elts[0].color = stops[0][0], (*stops[0][1], 1.0)
        elts[1].position, elts[1].color = stops[-1][0], (*stops[-1][1], 1.0)
        for pos, col in stops[1:-1]:
            e = elts.new(pos)
            e.color = (*col, 1.0)
        links.new(fac_out, r.inputs['Fac'])
        return r

    def add_bump(nodes, links, height_out, bsdf, strength=0.44, dist=0.014):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Wet basalt Gothic masonry walls, damp floor flags & carved stone moldings
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("basalt_wall",   (0.058, 0.064, 0.068), (0.148, 0.156, 0.158), (0.246, 0.254, 0.254), True,  0.78, 0.56),
        ("basalt_floor",  (0.048, 0.055, 0.060), (0.128, 0.138, 0.142), (0.220, 0.230, 0.232), True,  0.66, 0.48),
        ("basalt_carved", (0.092, 0.096, 0.098), (0.208, 0.214, 0.212), (0.320, 0.326, 0.320), False, 0.72, 0.44),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=9.0, rough=0.70, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 20.0, detail=6.0, rough=0.74)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.8
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.24, 0.24, 0.24)), (0.025, (1.0, 1.0, 1.0))])
        _, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        _, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.65
        links.new(rp.outputs['Color'], mca)
        links.new(cr.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.08, (0.18, 0.34, 0.14)), (0.54, (1.0, 1.0, 1.0))])
            _, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.65
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.015)

    # Carved Dark Oak (bedframes, footlockers, washbasin cabinet, wall peg rail)
    m, nt, nodes, links, bsdf, tc = make_base("oak_dark")
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.5, 8.0, 1.5)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nw = add_noise(nodes, links, mp.outputs['Vector'], 5.5, detail=8.0, rough=0.72, dist=0.40)
    rw = add_ramp(nodes, links, nw.outputs['Fac'], [
        (0.18, (0.044, 0.022, 0.011)),
        (0.54, (0.118, 0.062, 0.030)),
        (0.88, (0.195, 0.108, 0.052)),
    ])
    links.new(rw.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.54
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.28, dist=0.009)

    # Worn Cream Linen (mattresses, pillows), Deep Burgundy Wool (blankets, runner rug), Dark Charcoal Cloaks!
    for fname, c0, c1, c2, rough, b_str in (
        ("linen_cream",   (0.385, 0.348, 0.275), (0.585, 0.535, 0.435), (0.745, 0.692, 0.575), 0.90, 0.24),
        ("wool_burgundy", (0.145, 0.020, 0.028), (0.295, 0.042, 0.055), (0.435, 0.072, 0.084), 0.92, 0.28),
        ("cloak_dark",    (0.024, 0.026, 0.034), (0.054, 0.058, 0.072), (0.092, 0.098, 0.118), 0.90, 0.26),
        ("ceramic_ivory", (0.465, 0.445, 0.395), (0.685, 0.658, 0.595), (0.820, 0.795, 0.735), 0.30, 0.08),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf2 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.72, dist=0.20)
        rf2 = add_ramp(nodes, links, nf2.outputs['Fac'], [(0.18, c0), (0.55, c1), (0.88, c2)])
        links.new(rf2.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf2.outputs['Fac'], bsdf, strength=b_str, dist=0.006)

    # Oxidized Forged Iron, Tarnished Gold Trim, Candle Wax & Fiery Amber Lantern Glow!
    m, nt, nodes, links, bsdf, tc = make_base("iron_forged")
    ni = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=7.0, rough=0.64)
    ri = add_ramp(nodes, links, ni.outputs['Fac'], [(0.2, (0.028, 0.030, 0.034)), (0.85, (0.115, 0.088, 0.072))])
    links.new(ri.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.86
    bsdf.inputs['Roughness'].default_value = 0.52

    m, nt, nodes, links, bsdf, tc = make_base("bronze_trim")
    nb2 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=6.0, rough=0.58)
    rb2 = add_ramp(nodes, links, nb2.outputs['Fac'], [(0.2, (0.24, 0.17, 0.06)), (0.85, (0.58, 0.43, 0.16))])
    links.new(rb2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.88
    bsdf.inputs['Roughness'].default_value = 0.36

    m, nt, nodes, links, bsdf, tc = make_base("candle_wax")
    bsdf.inputs['Base Color'].default_value = (0.78, 0.72, 0.56, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.50

    m, nt, nodes, links, bsdf, tc = make_base("lantern_amber")
    bsdf.inputs['Base Color'].default_value = (0.96, 0.44, 0.08, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.28, 0.025, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.0

    return mats


# ---------------------------------------------------------------------------
# 2. Subterranean Monastic Dormitory Builder (2x2 = [-1.92, +1.92])
# ---------------------------------------------------------------------------
class QuartersBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.mat_idx = {}
        self.mat_list = []

    def mi(self, k):
        if k not in self.mat_idx:
            self.mat_idx[k] = len(self.mat_list)
            self.mat_list.append(k)
        return self.mat_idx[k]

    def _add(self, b2, mk, smooth=False):
        idx = self.mi(mk)
        vm = {}
        for v in b2.verts:
            vm[v] = self.bm.verts.new(v.co)
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vm[v] for v in f.verts])
                nf.material_index = idx
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.010, segs=2, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(b2, geom=list(b2.edges), offset=min(bevel, min(sx, sy, sz) * 0.34),
                            segments=segs, affect='EDGES', clamp_overlap=True)
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=12, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, r, sx=1.0, sy=1.0, sz=1.0, segs=12, rings=8):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=r)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=True)

    def tube(self, mk, pts, radius=0.02, segs=8, closed=False, smooth=True):
        pts_v = [Vector(p) for p in pts]
        n = len(pts_v)
        if n < 2:
            return
        b2 = bmesh.new()
        rings = []
        prev_u = None
        for i, p in enumerate(pts_v):
            if i == 0:
                t = (pts_v[1] - pts_v[0]).normalized()
            elif i == n - 1:
                t = (pts_v[-1] - pts_v[-2]).normalized()
            else:
                t = (pts_v[i + 1] - pts_v[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0, 0, 1))
            if prev_u is None:
                up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                u = t.cross(up).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                u = u.normalized() if u.length > 1e-6 else t.cross(Vector((0, 0, 1))).normalized()
            prev_u = u
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            rings.append([b2.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r) for k in range(segs)])
        for i in range(n if closed else n - 1):
            ni = (i + 1) % n
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b2.faces.new(tuple(reversed(rings[0])))
            b2.faces.new(rings[-1])
        self._add(b2, mk, smooth=smooth)

    def pointed_arch_rib(self, mk, cx, cy, z_spring, half_w, arch_h, axis='Y', r=0.044):
        pts = []
        for k in range(8):
            t = k / 7.0
            u = -half_w + half_w * t
            z = z_spring + math.sin(t * math.pi * 0.5) * arch_h * (0.85 + 0.15 * t)
            pts.append((cx + u, cy, z) if axis == 'Y' else (cx, cy + u, z))
        for k in range(1, 8):
            t = 1.0 - k / 7.0
            u = half_w - half_w * t
            z = z_spring + math.sin(t * math.pi * 0.5) * arch_h * (0.85 + 0.15 * t)
            pts.append((cx + u, cy, z) if axis == 'Y' else (cx, cy + u, z))
        self.tube(mk, pts, radius=r, segs=8)

    def wall_lantern(self, lx, ly, lz, facing='Y'):
        """Breakout 03: Forged-iron Gothic wall bracket & warm glowing amber lantern."""
        dx, dy = (0.0, -1.0) if facing == 'Y' else (1.0, 0.0)
        self.box("iron_forged", lx + dx * 0.02, ly + dy * 0.02, lz + 0.04,
                 0.05 if facing == 'Y' else 0.02, 0.02 if facing == 'Y' else 0.05, 0.18, bevel=0.004)
        self.tube("iron_forged", [
            (lx + dx * 0.02, ly + dy * 0.02, lz + 0.09),
            (lx + dx * 0.12, ly + dy * 0.12, lz + 0.13),
            (lx + dx * 0.16, ly + dy * 0.16, lz + 0.09),
        ], radius=0.011, segs=6)
        fx, fy = lx + dx * 0.16, ly + dy * 0.16
        self.cyl("iron_forged",   fx, fy, lz + 0.075, 0.056, 0.012, 0.055, segs=6, smooth=False)
        self.cyl("lantern_amber", fx, fy, lz - 0.015, 0.036, 0.044, 0.125, segs=6, smooth=False)
        for k in range(6):
            a = k * (math.pi / 3.0)
            self.tube("iron_forged", [
                (fx + math.cos(a) * 0.048, fy + math.sin(a) * 0.048, lz + 0.05),
                (fx + math.cos(a) * 0.040, fy + math.sin(a) * 0.040, lz - 0.078),
            ], radius=0.005, segs=4)
        self.cyl("iron_forged", fx, fy, lz - 0.09, 0.044, 0.014, 0.036, segs=6, smooth=False)

    def monastic_bed(self, bx, by, zb, side_sgn):
        """Breakout 01: Carved dark-oak monastic bed aligned to quartersSlots(6), facing inward toward central aisle!
        side_sgn = -1.0 -> headboard near -X wall, foot toward center (+X)
        side_sgn = +1.0 -> headboard near +X cutaway wall, foot toward center (-X)
        """
        bed_len = 0.88
        bed_wid = 0.56
        head_x = bx + side_sgn * (bed_len * 0.48)
        foot_x = bx - side_sgn * (bed_len * 0.48)

        # Dark-oak slatted bed base frame & 4 turned corner posts!
        self.box("oak_dark", bx, by, zb + 0.18, bed_len, bed_wid, 0.12, bevel=0.008)
        for sx_p, ph in ((head_x, 0.58), (foot_x, 0.36)):
            for sy_p in (-bed_wid * 0.47, bed_wid * 0.47):
                self.box("oak_dark", sx_p, by + sy_p, zb + ph * 0.5, 0.065, 0.065, ph, bevel=0.008)
                self.sphere("oak_dark", sx_p, by + sy_p, zb + ph + 0.025, 0.036, segs=8, rings=6)
        # Carved arched Gothic oak headboard & low footboard panel
        self.box("oak_dark", head_x, by, zb + 0.36, 0.055, bed_wid - 0.06, 0.38, bevel=0.008)
        self.box("oak_dark", head_x, by, zb + 0.56, 0.065, bed_wid * 0.65, 0.08, bevel=0.010)
        self.box("oak_dark", foot_x, by, zb + 0.24, 0.050, bed_wid - 0.06, 0.18, bevel=0.006)

        # Woven cream linen mattress + plump linen pillow at headboard end!
        self.box("linen_cream", bx, by, zb + 0.275, bed_len - 0.08, bed_wid - 0.07, 0.11, bevel=0.028, segs=3, smooth=True)
        self.box("linen_cream", bx + side_sgn * 0.27, by, zb + 0.355, 0.20, 0.38, 0.085, bevel=0.032, segs=3, smooth=True)

        # Folded Deep-Burgundy Wool Blanket draped neatly across lower 65% of the bed!
        bl_x = bx - side_sgn * 0.13
        self.box("wool_burgundy", bl_x, by, zb + 0.295, bed_len * 0.60, bed_wid - 0.03, 0.115, bevel=0.024, segs=3, smooth=True)
        # Folded thick blanket turnover lip
        self.box("wool_burgundy", bx + side_sgn * 0.12, by, zb + 0.352, 0.095, bed_wid - 0.03, 0.042, bevel=0.014, segs=2, smooth=True)

        # Small Iron-Bound Dark-Oak Footlocker tucked neatly at the foot of the bed beside the aisle!
        fx_l = bx - side_sgn * (bed_len * 0.5 + 0.15)
        self.box("oak_dark",    fx_l, by, zb + 0.105, 0.22, 0.38, 0.21, bevel=0.008)
        self.box("iron_forged", fx_l, by - 0.13, zb + 0.11, 0.235, 0.028, 0.22, bevel=0.003)
        self.box("iron_forged", fx_l, by + 0.13, zb + 0.11, 0.235, 0.028, 0.22, bevel=0.003)
        self.box("bronze_trim", fx_l - side_sgn * 0.115, by, zb + 0.16, 0.018, 0.055, 0.055, bevel=0.003)

    # ------------------------------------------------------------------
    # Build Complete 2x2 Subterranean Monastic Acolyte Quarters!
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(550)

        # === A. WET DARK-BASALT FLAGSTONE FLOOR SLAB (2x2 TILES, X/Y in [-1.92, +1.92]) ===
        self.box("basalt_floor", 0.0, 0.0, 0.10, 3.80, 3.80, 0.20, bevel=0.016)
        for ix in range(6):
            for iy in range(6):
                fx = -1.55 + ix * 0.62
                fy = -1.55 + iy * 0.62
                self.box("basalt_floor", fx, fy, 0.21 + rng.uniform(-0.005, 0.006), 0.58, 0.58, 0.07, bevel=0.010)

        # Central Worn Deep-Burgundy Woven Runner Carpet trimmed in antique gold down the middle aisle!
        self.box("wool_burgundy", 0.0, -0.10, 0.252, 0.72, 2.74, 0.018, bevel=0.005)
        self.box("bronze_trim",  -0.31, -0.10, 0.256, 0.032, 2.66, 0.012, bevel=0.002)
        self.box("bronze_trim",   0.31, -0.10, 0.256, 0.032, 2.66, 0.012, bevel=0.002)
        self.box("bronze_trim",   0.00, -1.42, 0.256, 0.66, 0.032, 0.012, bevel=0.002)
        self.box("bronze_trim",   0.00,  1.22, 0.256, 0.66, 0.032, 0.012, bevel=0.002)

        # === B. TALL REAR GOTHIC WALLS (-X & +Y) + STEPPED-LOW FRONT CUTAWAY WALLS (+X & -Y) ===
        wh = 2.08
        wt = 0.30
        # Back-Left Wall (-X = -1.75) & Back-Right Rear Alcove Wall (+Y = +1.75)
        self.box("basalt_wall",   -1.75,  0.00, 0.24 + wh * 0.5, wt, 3.76, wh, bevel=0.015)
        self.box("basalt_wall",    0.00,  1.75, 0.24 + wh * 0.5, 3.76, wt, wh, bevel=0.015)
        self.box("basalt_carved", -1.75,  0.00, 0.24 + wh + 0.06, wt + 0.08, 3.84, 0.12, bevel=0.014)
        self.box("basalt_carved",  0.00,  1.75, 0.24 + wh + 0.06, 3.84, wt + 0.08, 0.12, bevel=0.014)

        # Gothic Pilasters & 3 Pointed Blind Arches on Back-Left (-X) Wall!
        for py_p in (-1.70, -0.60, 0.52, 1.70):
            self.box("basalt_carved", -1.58, py_p, 0.24 + wh * 0.5, 0.20, 0.20, wh, bevel=0.012)
        for ay_a in (-1.15, -0.04, 1.11):
            self.pointed_arch_rib("basalt_carved", -1.58, ay_a, 1.24, 0.48, 0.68, axis='X', r=0.042)
        # Breakout 03: Sculpted 3D AMMONITE-SPIRAL KEYSTONE MEDALLION on center-left arch (-1.56, -0.04, 1.62)!
        self.box("basalt_carved", -1.56, -0.04, 1.62, 0.12, 0.28, 0.28, bevel=0.012)
        amm = [(-1.495 + 0.014 * (1.0 - k / 24.0),
                -0.04 + math.cos(2.7 * math.pi * k / 24.0) * (0.012 + 0.088 * k / 24.0),
                1.62 + math.sin(2.7 * math.pi * k / 24.0) * (0.012 + 0.088 * k / 24.0)) for k in range(25)]
        self.tube("basalt_carved", amm, radius=lambda u: 0.010 + 0.014 * u, segs=7)

        # Warm Glowing Wrought-Iron Wall Lantern Sconces!
        self.wall_lantern(-1.58, -1.15, 1.44, facing='X')
        self.wall_lantern(-1.58,  1.11, 1.44, facing='X')
        self.wall_lantern( 1.14,  1.58, 1.44, facing='Y')

        # Gothic Pilasters & 3 Pointed Arches on Back-Right (+Y) Wall!
        for px_p in (-1.70, -0.56, 0.56, 1.70):
            self.box("basalt_carved", px_p, 1.58, 0.24 + wh * 0.5, 0.20, 0.20, wh, bevel=0.012)
        for ax_a in (-1.13, 0.00, 1.13):
            self.pointed_arch_rib("basalt_carved", ax_a, 1.58, 1.24, 0.48, 0.68, axis='Y', r=0.042)

        # === C. BREAKOUT 02: REAR STONE ALCOVE — WASHBASIN CABINET, CANDLES & HANGING HOODED CLOAKS ===
        # 1. Central Rear Alcove (X = 0.0, Y = 1.40): Dark-Oak Washbasin Stand + Ceramic Basin & Pitcher + Candles!
        self.box("oak_dark", 0.0, 1.38, 0.56, 0.66, 0.40, 0.64, bevel=0.010)
        self.box("oak_dark", 0.0, 1.38, 0.90, 0.72, 0.44, 0.06, bevel=0.008)
        self.box("bronze_trim", -0.14, 1.17, 0.66, 0.05, 0.02, 0.03, bevel=0.002)
        self.box("bronze_trim",  0.14, 1.17, 0.66, 0.05, 0.02, 0.03, bevel=0.002)
        # Ceramic washbasin bowl & slender water pitcher!
        self.cyl("ceramic_ivory", -0.06, 1.36, 0.98, 0.11, 0.17, 0.11, segs=16)
        self.cyl("ceramic_ivory",  0.18, 1.38, 1.04, 0.065, 0.042, 0.22, segs=14)
        self.tube("ceramic_ivory", [(0.23, 1.38, 1.10), (0.28, 1.38, 1.05), (0.24, 1.38, 0.97)], radius=0.012, segs=6)
        # Carved recessed stone wall shelf above washbasin holding 3 glowing votive wax candles!
        self.box("basalt_carved", 0.0, 1.52, 1.34, 0.76, 0.16, 0.06, bevel=0.008)
        for cx_v, ch_v in ((-0.22, 0.14), (0.04, 0.18), (0.20, 0.11)):
            self.cyl("candle_wax", cx_v, 1.50, 1.37 + ch_v * 0.5, 0.024, 0.020, ch_v, segs=8)
            self.sphere("lantern_amber", cx_v, 1.50, 1.37 + ch_v + 0.025, 0.022, sx=0.8, sy=0.8, sz=1.4, segs=6, rings=5)

        # 2. Left Rear Alcove (X = -1.04, Y = 1.56): Wooden Wall Peg Rail Holding 2 Sculpted Hooded Dark Cloaks!
        self.box("oak_dark", -1.04, 1.57, 1.48, 0.68, 0.05, 0.09, bevel=0.006)
        for cl_x in (-1.20, -0.88):
            self.cyl("oak_dark", cl_x, 1.52, 1.48, 0.016, 0.014, 0.08, segs=8, rot=(math.pi * 0.5, 0, 0))
            # Draped folded hooded woolen cloak hanging gracefully down from the peg!
            self.sphere("cloak_dark", cl_x, 1.50, 1.46, 0.075, sx=1.1, sy=0.75, sz=1.05, segs=10, rings=7)  # hood
            self.cyl("cloak_dark",    cl_x, 1.51, 1.12, 0.135, 0.085, 0.66, segs=10)                       # draped body folds
            self.box("cloak_dark",    cl_x - 0.05, 1.46, 1.12, 0.055, 0.06, 0.62, bevel=0.018)
            self.box("cloak_dark",    cl_x + 0.05, 1.46, 1.14, 0.055, 0.06, 0.58, bevel=0.018)

        # === D. STEPPED-LOW CUTAWAY FRONT WALLS (+X & -Y) — ALL 6 BEDS 100% VISIBLE! ===
        cut_blocks = [
            # Front-Right (+X = +1.76) stepped low behind the 3 right beds so every bed & sleeper is clearly visible!
            ( 1.76,  1.28, 0.72, 0.28, 0.78, 0.96),
            ( 1.76,  0.34, 0.46, 0.26, 1.02, 0.44),
            ( 1.76, -0.78, 0.44, 0.26, 1.12, 0.40),
            ( 1.76, -1.62, 0.52, 0.30, 0.52, 0.56),
            # Front-Left (-Y = -1.76) stepped low flanking the central walkway entrance!
            (-1.26, -1.76, 0.64, 0.88, 0.28, 0.80),
            ( 1.24, -1.76, 0.44, 0.78, 0.26, 0.40),
        ]
        for bx, by, bz, sx, sy, sz in cut_blocks:
            self.box("basalt_wall", bx, by, bz, sx, sy, sz, bevel=0.014)

        # === E. BREAKOUT 01: SIX CARVED MONASTIC BEDS EXACTLY ALIGNED TO `quartersSlots(6)`! ===
        for by_bed in (-1.20, -0.07, 1.06):
            self.monastic_bed(-1.14, by_bed, 0.24, side_sgn=-1.0)
            self.monastic_bed( 1.14, by_bed, 0.24, side_sgn= 1.0)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("QuartersMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("Quarters", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED BVHTree 3D WEATHERING: DAMP SUBTERRANEAN MOSS PADS & BASALT CRACKS ===
        upgrade_materials_with_cracks_and_moss(mats, moss_height=0.40, crack_strength=0.55, warm_lights=False)
        dec = WeatheringDecorator(obj, mats)
        for mp_pt, mr, mnh, msd in (
            ((-1.52, -1.68, 0.25), 0.14, (0, 0, 1), 671),
            (( 1.54, -1.68, 0.25), 0.14, (0, 0, 1), 672),
            ((-0.56, -1.66, 0.25), 0.12, (0, 0, 1), 673),
            (( 0.56, -1.66, 0.25), 0.12, (0, 0, 1), 674),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-0.90, -1.90, 0.21), (-0.30, -1.90, 0.05), (0, -1, 0), 0.013, 681),
            (( 0.42, -1.90, 0.20), ( 0.96, -1.90, 0.06), (0, -1, 0), 0.013, 682),
            ((-1.58,  0.52, 1.75), (-1.58,  0.14, 1.05), (1, 0, 0), 0.012, 683),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, quarters.babylon Export & icon-quarters.png
# ---------------------------------------------------------------------------
def bake_and_export(obj, mats, tex_size=2048):
    t_start = time.time()
    scene = bpy.context.scene
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov = {"scene": scene, "active_object": obj, "object": obj, "selected_objects": [obj], "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.008)
        bpy.ops.object.mode_set(mode='OBJECT')

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 4
    scene.render.bake.use_clear = True

    it = bpy.data.images.new("BakeTmp", tex_size, tex_size, alpha=False, float_buffer=True)
    ao_size = 512
    ia = bpy.data.images.new("AOTmp", ao_size, ao_size, alpha=False, float_buffer=True)
    ins = {}
    for mk, m in mats.items():
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = it
        nt.nodes.active = n
        ins[mk] = n

    def bp(bt, sp=1, img=it):
        scene.cycles.samples = sp
        for n in ins.values():
            n.image = img
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt)
        sz = img.size[0]
        return np.array(img.pixels[:], dtype=np.float32).reshape((sz, sz, 4))

    sm = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        sm[mk] = b.inputs['Metallic'].default_value
        b.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    it.colorspace_settings.name = 'Non-Color'
    bl = bp('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = sm[mk]
    rl = bp('ROUGHNESS')

    se = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), b.inputs['Emission Strength'].default_value)
        mv = sm[mk]
        b.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        b.inputs['Emission Strength'].default_value = 1.0
    ml = bp('EMIT')
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]
    el = bp('EMIT')
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    na = bp('NORMAL')

    ans = {}
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        an = nt.nodes.new('ShaderNodeAmbientOcclusion')
        an.samples = 5
        an.only_local = True
        an.inputs['Distance'].default_value = 0.90
        nt.links.new(an.outputs['AO'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.0
        ans[mk] = an
    ar = bp('EMIT', 2, ia)
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ans[mk])
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]

    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    up_fac = tex_size // ao_size
    aou = np.repeat(np.repeat(aos, up_fac, axis=0), up_fac, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]

    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.24 + 0.76 * np.power(aov, 1.38)), 0, 1), 1 / 2.12) * 0.90, 0, 0.95)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.8)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.30 + 0.70 * aov), 0, 0.90)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.75, 0, 1), 1 / 2.2), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    def sw(arr, fn, q=88, half=False):
        op = os.path.join(MODELS_DIR, fn)
        data = arr[::2, ::2, :] if half else arr
        h_s, w_s = data.shape[0], data.shape[1]
        im = bpy.data.images.new(fn, w_s, h_s, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(data.ravel())
        im.filepath_raw = op
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = q
        im.save()
        bpy.data.images.remove(im)
        return op

    pa = sw(alb, "quarters-albedo.webp",   90, half=False)
    pn = sw(nrm, "quarters-normal.webp",   92, half=False)
    ps = sw(spc, "quarters-spec.webp",     86, half=True)
    pe = sw(emi, "quarters-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Quarters_Baked_2K_PBR")
    bm_m.use_nodes = True
    nt = bm_m.node_tree
    nodes, links = nt.nodes, nt.links
    b = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    def lt(p_path, nc):
        im = bpy.data.images.load(p_path)
        im.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn
    links.new(lt(pa, False).outputs['Color'], b.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.92
    links.new(lt(pn, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], b.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(ps, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], b.inputs['Roughness'])
    links.new(lt(pe, False).outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 2.0
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    pl, nl, ul, il = [], [], [], []
    vm = {}
    for tri in me.loop_triangles:
        vo = []
        for li in tri.loops:
            lp = me.loops[li]
            v = me.vertices[lp.vertex_index]
            wp = mw @ v.co
            px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
            wn = nmat @ (me.corner_normals[li].vector if has_cn else v.normal)
            wn = wn.normalized() if wn.length > 1e-8 else Vector((0, 0, 1))
            nx_v, ny_v, nz_v = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
            k = (px, py, pz, round(nx_v, 3), round(ny_v, 3), round(nz_v, 3), u, vv)
            idx = vm.get(k)
            if idx is None:
                idx = len(pl) // 3
                vm[k] = idx
                pl.extend((px, py, pz))
                nl.extend((nx_v, ny_v, nz_v))
                ul.extend((u, vv))
            vo.append(idx)
        a, b_i, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
        e1 = (pl[b_i] - pl[a], pl[b_i + 1] - pl[a + 1], pl[b_i + 2] - pl[a + 2])
        e2 = (pl[d] - pl[a], pl[d + 1] - pl[a + 1], pl[d + 2] - pl[a + 2])
        cx_v = e1[1] * e2[2] - e1[2] * e2[1]
        cy_v = e1[2] * e2[0] - e1[0] * e2[2]
        cz_v = e1[0] * e2[1] - e1[1] * e2[0]
        na_v = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
        if cx_v * na_v[0] + cy_v * na_v[1] + cz_v * na_v[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}
    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "quarters_baked_hero", "id": "quarters_baked_hero", "uniqueId": 7541,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("quarters-albedo.webp"),
            "bumpTexture": ts("quarters-normal.webp", 0.90),
            "specularTexture": ts("quarters-spec.webp"),
            "emissiveTexture": ts("quarters-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "quarters_hero_baked", "id": "quarters_hero_baked", "uniqueId": 7542, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "quarters_baked_hero", "materialUniqueId": 7541,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "quarters.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=6.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun",  'SUN',  3.1, (1.0, 0.88, 0.72), (5, -6, 9), (46, 12, 34))
    add_l("Fill", 'AREA', 400, (0.58, 0.74, 0.94), (-4, -5, 7), (52, 0, -40), 7.0)
    add_l("Warm", 'POINT', 140, (1.0, 0.62, 0.28), (0.0, 0.4, 1.8), (0, 0, 0))
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.06, 0.08, 0.12, 1)
        bg.inputs[1].default_value = 0.68

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 5.75
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.00))
    cp = ic + Vector((5.2, -5.8, 5.2)).normalized() * 14.0
    co.location = cp
    co.rotation_euler = (ic - cp).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    rov = {"scene": scene}
    if win:
        rov["window"] = win

    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-quarters.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((4.6, -5.0, 4.2))
    co.rotation_euler = (Vector((-0.08, 0.08, 0.92)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "quarters_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((1.65, -2.15, 2.05))
    co.rotation_euler = (Vector((-0.10, 0.65, 0.95)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "quarters_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "quarters.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[QUARTERS 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    b = QuartersBuilder()
    b.build_all()
    obj = b.to_object(mats)
    bake_and_export(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
