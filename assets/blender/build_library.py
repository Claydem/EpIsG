"""Hero Sector V Building 4/5: 'Оккультный архив' (library, 2x2 tiles — Pure Neon AAA 2K PBR)
Subterranean Esoteric Scriptorium & Archive (Open-Top Cutaway) — Exact 1:1 Match to assets/concepts/library-spec.png!

Orientation: Built for EpIslG isometric underground camera at (+X, -Y, +Z) Blender -> (+X, +Y, -Z) Babylon:
- TALL GOTHIC WALLS along Back-Left (-X) & Back-Right (+Y) housing the L-shaped towering bookcases
- STEPPED-LOW BROKEN CUTAWAY WALLS along Front-Left (-Y) & Front-Right (+X) leaving interior 100% open!

ZERO All-Seeing Eyes, ZERO Masonic symbols, ZERO pentagrams — pure 1920s Lovecraftian gothic library craft:
- A. Wet dark-basalt flagstone 2x2 chamber floor (X, Y in [-1.92, +1.92], Z=0..0.24) with beveled joints
- B. Tall rear pointed-arch Gothic basalt walls stepping down smoothly along cutaway sides, warm amber wall torches
- C. Breakout 01: Towering L-shaped carved dark-oak Gothic bookcases packed with 100+ angled leather grimoires,
     rolled vellum scroll cubbies, glass specimen jars, iron upper track & leaning patinated-bronze rolling ladder
- D. Breakout 02: Centerpiece carved dark-oak scriptorium reading table with unrolled parchment sea-chart,
     3-ring bronze Armillary celestial sphere, open illuminated folio on lectern, glowing emerald-green glass
     banker's desk lamp, stacked tomes & scholar's stool
- E. Breakout 03: Sculpted 3D Ammonite-Spiral basalt wall corbel on right Gothic arch pier, domed iron-bound
     forbidden-tome chest tucked in right corner & unified BVHTree 3D subterranean moss + stone cracks
- 2K Cycles procedural PBR bake -> 1 draw call library.babylon + icon-library.png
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
# 1. Procedural Cycles PBR Shader Factory (Subterranean Gothic Scriptorium)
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

    # Wet basalt Gothic masonry walls, damp floor flags & carved stone corbels
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("basalt_wall",   (0.058, 0.064, 0.068), (0.148, 0.158, 0.160), (0.245, 0.256, 0.256), True,  0.78, 0.56),
        ("basalt_floor",  (0.048, 0.056, 0.060), (0.128, 0.140, 0.144), (0.220, 0.232, 0.234), True,  0.66, 0.48),
        ("basalt_carved", (0.090, 0.096, 0.098), (0.205, 0.214, 0.212), (0.318, 0.328, 0.322), False, 0.72, 0.44),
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

    # Carved Dark Oak (bookcases, reading table, chest planks, ladder rails)
    for wname, c0, c1, c2, rough in (
        ("oak_dark",   (0.044, 0.022, 0.011), (0.118, 0.062, 0.030), (0.195, 0.108, 0.052), 0.52),
        ("oak_warm",   (0.082, 0.044, 0.020), (0.185, 0.105, 0.048), (0.285, 0.168, 0.078), 0.48),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.5, 8.0, 1.5)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 5.5, detail=8.0, rough=0.72, dist=0.40)
        rw = add_ramp(nodes, links, nw.outputs['Fac'], [(0.18, c0), (0.54, c1), (0.88, c2)])
        links.new(rw.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.28, dist=0.009)

    # Multi-colored Antique Leather Tomes + Aged Parchment / Vellum Sea-Charts!
    for bname, c0, c1, rough in (
        ("book_crimson", (0.165, 0.024, 0.024), (0.345, 0.056, 0.048), 0.68),
        ("book_emerald", (0.028, 0.118, 0.052), (0.068, 0.228, 0.105), 0.68),
        ("book_navy",    (0.026, 0.048, 0.125), (0.064, 0.108, 0.238), 0.68),
        ("book_ochre",   (0.195, 0.112, 0.036), (0.375, 0.238, 0.082), 0.68),
        ("parchment",    (0.465, 0.395, 0.265), (0.725, 0.642, 0.465), 0.84),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(bname)
        nb3 = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=6.0, rough=0.68)
        rb3 = add_ramp(nodes, links, nb3.outputs['Fac'], [(0.2, c0), (0.85, c1)])
        links.new(rb3.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nb3.outputs['Fac'], bsdf, strength=0.18, dist=0.005)

    # Oxidized Iron (chest straps, ladder rail, torch sconces) & Patinated Bronze (armillary sphere, clasps, lamp base)
    m, nt, nodes, links, bsdf, tc = make_base("iron_forged")
    ni = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=7.0, rough=0.64)
    ri = add_ramp(nodes, links, ni.outputs['Fac'], [(0.2, (0.028, 0.030, 0.035)), (0.85, (0.115, 0.088, 0.072))])
    links.new(ri.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.86
    bsdf.inputs['Roughness'].default_value = 0.52

    m, nt, nodes, links, bsdf, tc = make_base("bronze_aged")
    nb2 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=6.0, rough=0.58)
    rb2 = add_ramp(nodes, links, nb2.outputs['Fac'], [
        (0.18, (0.195, 0.138, 0.048)),
        (0.55, (0.435, 0.312, 0.118)),
        (0.88, (0.645, 0.488, 0.205)),
    ])
    links.new(rb2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.90
    bsdf.inputs['Roughness'].default_value = 0.32

    # Signature Glowing EMERALD-GREEN Banker's Desk Lamp Glass (Breakout 02!) + Fiery Amber Wall Torches!
    m, nt, nodes, links, bsdf, tc = make_base("emerald_lamp")
    bsdf.inputs['Base Color'].default_value = (0.04, 0.85, 0.32, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (0.02, 0.92, 0.26, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.8

    m, nt, nodes, links, bsdf, tc = make_base("flame_amber")
    bsdf.inputs['Base Color'].default_value = (0.94, 0.24, 0.02, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (0.98, 0.13, 0.008, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    m, nt, nodes, links, bsdf, tc = make_base("jar_glass")
    bsdf.inputs['Base Color'].default_value = (0.16, 0.44, 0.34, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Emission Color'].default_value = (0.08, 0.38, 0.24, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.45

    return mats


# ---------------------------------------------------------------------------
# 2. Subterranean Scriptorium Cutaway Builder (2x2 = [-1.92, +1.92])
# ---------------------------------------------------------------------------
class LibraryBuilder:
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

    def pointed_arch_rib(self, mk, cx, cy, z_spring, half_w, arch_h, axis='Y', r=0.045):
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

    def torch_sconce(self, tx, ty, tz, facing='Y'):
        dx, dy = (0.0, -1.0) if facing == 'Y' else (1.0, 0.0)
        self.box("iron_forged", tx + dx * 0.02, ty + dy * 0.02, tz,
                 0.05 if facing == 'Y' else 0.02, 0.02 if facing == 'Y' else 0.05, 0.20, bevel=0.004)
        self.tube("iron_forged", [
            (tx + dx * 0.03, ty + dy * 0.03, tz - 0.05),
            (tx + dx * 0.12, ty + dy * 0.12, tz + 0.03),
            (tx + dx * 0.15, ty + dy * 0.15, tz + 0.13),
        ], radius=0.013, segs=6)
        fx, fy = tx + dx * 0.16, ty + dy * 0.16
        self.cyl("iron_forged", fx, fy, tz + 0.14, 0.036, 0.060, 0.095, segs=8, smooth=False)
        self.sphere("flame_amber", fx, fy, tz + 0.22, 0.048, sx=0.85, sy=0.85, sz=1.45, segs=8, rings=6)

    def bookcase(self, cx, cy, zb, length, axis='X', seed=10):
        """Breakout 01: Towering carved dark-oak Gothic bookcase filled with multi-colored leather tomes & scrolls."""
        rng = random.Random(seed)
        h = 1.82
        d = 0.36
        book_mats = ("book_crimson", "book_emerald", "book_navy", "book_ochre", "oak_warm")
        if axis == 'Y':
            # Backed against +Y wall, facing -Y!
            self.box("oak_dark", cx, cy + d * 0.42, zb + h * 0.5, length, 0.06, h, bevel=0.008)
            self.box("oak_dark", cx, cy, zb + 0.06, length + 0.06, d + 0.04, 0.12, bevel=0.010)
            self.box("oak_dark", cx, cy, zb + h - 0.05, length + 0.10, d + 0.08, 0.10, bevel=0.012)
            # Vertical Gothic side cheeks & central stiles
            n_bays = max(2, int(round(length / 0.65)))
            for ib in range(n_bays + 1):
                sx_s = cx - length * 0.5 + ib * (length / n_bays)
                self.box("oak_dark", sx_s, cy, zb + h * 0.5, 0.055, d, h - 0.12, bevel=0.006)
            # 5 horizontal oak shelves packed with angled grimoires, scroll cubbies & glowing specimen jars!
            for sh in range(5):
                sz = zb + 0.14 + sh * 0.32
                self.box("oak_dark", cx, cy + 0.02, sz, length - 0.04, d - 0.04, 0.036, bevel=0.004)
                x_cur = cx - length * 0.47
                while x_cur < cx + length * 0.45:
                    if sh == 4 and rng.random() < 0.28:
                        # Specimen jar on top shelf!
                        self.cyl("jar_glass", x_cur + 0.04, cy - 0.02, sz + 0.095, 0.034, 0.030, 0.14, segs=10)
                        self.cyl("bronze_aged", x_cur + 0.04, cy - 0.02, sz + 0.17, 0.032, 0.026, 0.024, segs=10)
                        x_cur += 0.12
                    elif sh == 1 and rng.random() < 0.26:
                        # Stacked rolled vellum parchment scrolls!
                        for rk in range(3):
                            self.cyl("parchment", x_cur + 0.045, cy - 0.02, sz + 0.042 + rk * 0.042, 0.020, 0.020, 0.24, segs=8, rot=(math.pi * 0.5, 0, 0))
                        x_cur += 0.13
                    else:
                        bw = rng.uniform(0.034, 0.056)
                        bh = rng.uniform(0.18, 0.26)
                        bd = rng.uniform(0.20, 0.26)
                        tilt = rng.uniform(-0.14, 0.14) if rng.random() < 0.22 else 0.0
                        self.box(rng.choice(book_mats), x_cur + bw * 0.5, cy + 0.02, sz + 0.02 + bh * 0.5,
                                 bw, bd, bh, rot=(0, tilt, 0), bevel=0.004)
                        x_cur += bw + rng.uniform(0.006, 0.022)
        else:
            # Backed against -X wall, facing +X!
            self.box("oak_dark", cx - d * 0.42, cy, zb + h * 0.5, 0.06, length, h, bevel=0.008)
            self.box("oak_dark", cx, cy, zb + 0.06, d + 0.04, length + 0.06, 0.12, bevel=0.010)
            self.box("oak_dark", cx, cy, zb + h - 0.05, d + 0.08, length + 0.10, 0.10, bevel=0.012)
            n_bays = max(2, int(round(length / 0.65)))
            for ib in range(n_bays + 1):
                sy_s = cy - length * 0.5 + ib * (length / n_bays)
                self.box("oak_dark", cx, sy_s, zb + h * 0.5, d, 0.055, h - 0.12, bevel=0.006)
            for sh in range(5):
                sz = zb + 0.14 + sh * 0.32
                self.box("oak_dark", cx - 0.02, cy, sz, d - 0.04, length - 0.04, 0.036, bevel=0.004)
                y_cur = cy - length * 0.47
                while y_cur < cy + length * 0.45:
                    if sh == 4 and rng.random() < 0.28:
                        self.cyl("jar_glass", cx + 0.02, y_cur + 0.04, sz + 0.095, 0.034, 0.030, 0.14, segs=10)
                        self.cyl("bronze_aged", cx + 0.02, y_cur + 0.04, sz + 0.17, 0.032, 0.026, 0.024, segs=10)
                        y_cur += 0.12
                    elif sh == 2 and rng.random() < 0.26:
                        for rk in range(3):
                            self.cyl("parchment", cx + 0.02, y_cur + 0.045, sz + 0.042 + rk * 0.042, 0.020, 0.020, 0.24, segs=8, rot=(0, math.pi * 0.5, 0))
                        y_cur += 0.13
                    else:
                        bw = rng.uniform(0.034, 0.056)
                        bh = rng.uniform(0.18, 0.26)
                        bd = rng.uniform(0.20, 0.26)
                        tilt = rng.uniform(-0.14, 0.14) if rng.random() < 0.22 else 0.0
                        self.box(rng.choice(book_mats), cx - 0.02, y_cur + bw * 0.5, sz + 0.02 + bh * 0.5,
                                 bd, bw, bh, rot=(tilt, 0, 0), bevel=0.004)
                        y_cur += bw + rng.uniform(0.006, 0.022)

    # ------------------------------------------------------------------
    # Build Complete 2x2 Subterranean Occult Scriptorium!
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(540)

        # === A. WET DARK-BASALT FLAGSTONE FLOOR SLAB (2x2 TILES, X/Y in [-1.92, +1.92]) ===
        self.box("basalt_floor", 0.0, 0.0, 0.10, 3.80, 3.80, 0.20, bevel=0.016)
        for ix in range(6):
            for iy in range(6):
                fx = -1.55 + ix * 0.62
                fy = -1.55 + iy * 0.62
                self.box("basalt_floor", fx, fy, 0.21 + rng.uniform(-0.005, 0.006), 0.58, 0.58, 0.07, bevel=0.010)

        # === B. TALL REAR GOTHIC WALLS (-X & +Y) + STEPPED-LOW FRONT CUTAWAY WALLS (-Y & +X) ===
        wh = 2.16
        wt = 0.34
        # Back-Left Wall (-X = -1.72) & Back-Right Wall (+Y = +1.72)
        self.box("basalt_wall",   -1.72,  0.00, 0.24 + wh * 0.5, wt, 3.74, wh, bevel=0.015)
        self.box("basalt_wall",    0.00,  1.72, 0.24 + wh * 0.5, 3.74, wt, wh, bevel=0.015)
        self.box("basalt_carved", -1.72,  0.00, 0.24 + wh + 0.06, wt + 0.08, 3.82, 0.12, bevel=0.014)
        self.box("basalt_carved",  0.00,  1.72, 0.24 + wh + 0.06, 3.82, wt + 0.08, 0.12, bevel=0.014)
        # Fluted Gothic wall pilasters & pointed blind arches framing the library bays!
        for py_p in (-1.68, -0.58, 1.68):
            self.box("basalt_carved", -1.54, py_p, 0.24 + wh * 0.5, 0.24, 0.24, wh, bevel=0.012)
        for px_p in (-1.68, 0.58, 1.68):
            self.box("basalt_carved", px_p, 1.54, 0.24 + wh * 0.5, 0.24, 0.24, wh, bevel=0.012)
        # Pointed Gothic blind arches above bookcases & outer wall bays!
        self.pointed_arch_rib("basalt_carved", -1.54, -1.14, 1.32, 0.48, 0.72, axis='X', r=0.044)
        self.pointed_arch_rib("basalt_carved", -1.54,  0.54, 1.38, 0.96, 0.88, axis='X', r=0.048)
        self.pointed_arch_rib("basalt_carved", -0.54,  1.54, 1.38, 0.96, 0.88, axis='Y', r=0.048)
        self.pointed_arch_rib("basalt_carved",  1.14,  1.54, 1.32, 0.48, 0.72, axis='Y', r=0.044)

        # Stepped-Down Broken Cutaway Front Walls along -Y (-1.72) & +X (+1.72)!
        cut_blocks = [
            # Front-Left (-Y) descending cleanly from -X corner
            (-1.26, -1.72, 0.74, 0.68, 0.34, 1.00),
            (-0.62, -1.72, 0.48, 0.58, 0.32, 0.48),
            # Front-Right (+X) descending cleanly from +Y corner
            ( 1.72,  1.26, 0.78, 0.34, 0.68, 1.08),
            ( 1.72,  0.62, 0.50, 0.32, 0.58, 0.52),
            ( 1.72, -1.48, 0.40, 0.32, 0.56, 0.32),
        ]
        for bx, by, bz, sx, sy, sz in cut_blocks:
            self.box("basalt_wall", bx, by, bz, sx, sy, sz, bevel=0.014)

        # Warm Glowing Wrought-Iron Wall Torch Sconces in both outer Gothic bays!
        self.torch_sconce(-1.54, -1.14, 1.32, facing='X')
        self.torch_sconce( 1.14,  1.54, 1.32, facing='Y')

        # === C. BREAKOUT 01: TOWERING L-SHAPED GOTHIC BOOKCASES & ROLLING BRONZE LADDER ===
        # Back-Left bookcase (-X wall) & Back-Right bookcase (+Y wall) meeting tightly in the back corner!
        self.bookcase(-1.34,  0.42, 0.24, length=1.96, axis='X', seed=541)
        self.bookcase(-0.24,  1.34, 0.24, length=1.80, axis='Y', seed=542)
        # Forged-iron upper ladder rail spanning across the left bookcase + Leaning Patinated-Bronze Rolling Ladder!
        self.cyl("iron_forged", -1.12, 0.42, 1.94, 0.014, 0.014, 1.92, segs=8, rot=(math.pi * 0.5, 0, 0))
        lx_bot, lx_top = -0.78, -1.11
        for ly_r in (-0.18, 0.22):
            self.tube("oak_warm", [(lx_bot, ly_r, 0.24), (lx_top, ly_r, 1.96)], radius=0.022, segs=7)
            self.tube("bronze_aged", [(lx_top, ly_r, 1.96), (lx_top - 0.05, ly_r, 2.00), (lx_top - 0.07, ly_r, 1.93)], radius=0.012, segs=6)
        for r_i in range(8):
            f = (r_i + 0.7) / 8.5
            rx_l = lx_bot + (lx_top - lx_bot) * f
            rz_l = 0.24 + (1.96 - 0.24) * f
            self.cyl("bronze_aged", rx_l, 0.02, rz_l, 0.013, 0.013, 0.42, segs=8, rot=(math.pi * 0.5, 0, 0))

        # === D. BREAKOUT 02: CARVED DARK-OAK SCRIPTORIUM TABLE, ARMILLARY SPHERE & EMERALD BANKER LAMP ===
        tx, ty, tz = 0.14, -0.22, 0.24
        # Heavy carved dark-oak trestle reading table (1.36 x 0.82 x 0.74)!
        self.box("oak_dark", tx, ty, tz + 0.72, 1.38, 0.84, 0.075, bevel=0.012)  # thick tabletop
        self.box("oak_dark", tx, ty, tz + 0.65, 1.24, 0.70, 0.075, bevel=0.008)  # under-apron
        for sgn_l in (-1.0, 1.0):
            lx_t = tx + sgn_l * 0.50
            self.box("oak_dark", lx_t, ty, tz + 0.34, 0.11, 0.58, 0.58, bevel=0.012)  # trestle leg slab
            self.box("oak_dark", lx_t, ty, tz + 0.06, 0.16, 0.74, 0.10, bevel=0.012)  # carved claw foot
        self.box("oak_dark", tx, ty, tz + 0.22, 1.04, 0.10, 0.085, bevel=0.008)  # lower stretcher beam
        # Carved dark-oak scholar's stool tucked in front of reading table!
        self.box("oak_warm", tx - 0.06, ty - 0.68, tz + 0.44, 0.40, 0.34, 0.055, bevel=0.008)
        for ox_s in (-0.14, 0.14):
            for oy_s in (-0.11, 0.11):
                self.cyl("oak_dark", tx - 0.06 + ox_s, ty - 0.68 + oy_s, tz + 0.21, 0.026, 0.022, 0.42, segs=8)

        top_z = tz + 0.76
        # 1. Unrolled Ancient Parchment Sea-Chart centered on table with rolled scroll cylinders!
        self.box("parchment", tx + 0.02, ty - 0.08, top_z + 0.008, 0.52, 0.40, 0.014, rot=(0, 0, 0.06), bevel=0.003)
        for sgn_r in (-1.0, 1.0):
            self.cyl("parchment", tx + 0.02 + sgn_r * 0.27, ty - 0.08, top_z + 0.024, 0.024, 0.024, 0.42, segs=10, rot=(math.pi * 0.5, 0, 0.06))
        # 2. Patinated-Bronze Armillary Celestial Sphere (left side of reading table)!
        ax_s, ay_s, az_s = tx - 0.42, ty + 0.06, top_z
        self.cyl("bronze_aged", ax_s, ay_s, az_s + 0.04, 0.10, 0.05, 0.08, segs=12)
        self.cyl("bronze_aged", ax_s, ay_s, az_s + 0.14, 0.018, 0.018, 0.14, segs=8)
        sc_z = az_s + 0.32
        for ring_pts in (
            [(ax_s + math.cos(2 * math.pi * k / 20.0) * 0.155, ay_s + math.sin(2 * math.pi * k / 20.0) * 0.155, sc_z) for k in range(20)],
            [(ax_s + math.cos(2 * math.pi * k / 20.0) * 0.162, ay_s, sc_z + math.sin(2 * math.pi * k / 20.0) * 0.162) for k in range(20)],
            [(ax_s + math.cos(2 * math.pi * k / 20.0) * 0.112, ay_s + math.cos(2 * math.pi * k / 20.0) * 0.112, sc_z + math.sin(2 * math.pi * k / 20.0) * 0.152) for k in range(20)],
        ):
            self.tube("bronze_aged", ring_pts, radius=0.011, segs=6, closed=True)
        self.sphere("bronze_aged", ax_s, ay_s, sc_z, 0.036, segs=10, rings=7)
        # 3. Signature Glowing EMERALD-GREEN Glass Banker's Desk Lamp (back-right of table)!
        lx_b, ly_b = tx + 0.22, ty + 0.22
        self.cyl("bronze_aged", lx_b, ly_b, top_z + 0.025, 0.082, 0.068, 0.045, segs=12)
        self.tube("bronze_aged", [
            (lx_b, ly_b, top_z + 0.04),
            (lx_b, ly_b + 0.04, top_z + 0.24),
            (lx_b, ly_b - 0.02, top_z + 0.34),
        ], radius=0.014, segs=8)
        # Iconic arched glowing green banker shade!
        self.cyl("emerald_lamp", lx_b, ly_b - 0.03, top_z + 0.32, 0.072, 0.072, 0.22, segs=12, rot=(0, math.pi * 0.5, 0.15))
        self.box("bronze_aged",  lx_b, ly_b - 0.03, top_z + 0.38, 0.23, 0.035, 0.022, rot=(0, 0, 0.15), bevel=0.004)
        # 4. Open Illuminated Grimoire on a small carved wooden lectern + stacked leather tomes (right end of table)!
        self.box("oak_warm",     tx + 0.44, ty - 0.06, top_z + 0.06, 0.24, 0.20, 0.10, rot=(0.24, 0, -0.20), bevel=0.006)
        self.box("book_crimson", tx + 0.44, ty - 0.06, top_z + 0.115, 0.28, 0.22, 0.028, rot=(0.24, 0, -0.20), bevel=0.004)
        self.box("parchment",    tx + 0.44, ty - 0.06, top_z + 0.132, 0.25, 0.19, 0.016, rot=(0.24, 0, -0.20), bevel=0.002)
        # Stacked books on front-left table corner
        self.box("book_navy",    tx - 0.44, ty - 0.24, top_z + 0.024, 0.22, 0.16, 0.044, rot=(0, 0, 0.18), bevel=0.005)
        self.box("book_crimson", tx - 0.43, ty - 0.23, top_z + 0.066, 0.19, 0.14, 0.038, rot=(0, 0, -0.12), bevel=0.005)

        # === E. BREAKOUT 03: SCULPTED AMMONITE-SPIRAL CORBEL & IRON-BOUND FORBIDDEN CHEST ===
        # 1. Sculpted 3D Ammonite-Spiral Basalt Corbel mounted on right Gothic pier ((0.64, 1.48, 1.82))!
        cx_a, cy_a, cz_a = 0.60, 1.48, 1.82
        self.box("basalt_carved", cx_a, cy_a - 0.04, cz_a + 0.08, 0.34, 0.24, 0.10, bevel=0.012)
        self.box("basalt_carved", cx_a, cy_a - 0.02, cz_a - 0.08, 0.26, 0.20, 0.24, bevel=0.012)
        amm = [(cx_a + math.cos(2.7 * math.pi * k / 24.0) * (0.012 + 0.088 * k / 24.0),
                cy_a - 0.135 - 0.014 * (1.0 - k / 24.0),
                cz_a - 0.08 + math.sin(2.7 * math.pi * k / 24.0) * (0.012 + 0.088 * k / 24.0)) for k in range(25)]
        self.tube("basalt_carved", amm, radius=lambda u: 0.010 + 0.015 * u, segs=7)

        # 2. Heavy Iron-Bound Domed Forbidden-Tome Chest tucked in front-right Gothic bay ((1.14, 1.02, 0.24))!
        chx, chy, chz = 1.14, 1.02, 0.24
        self.box("oak_dark",    chx, chy, chz + 0.19, 0.72, 0.44, 0.38, bevel=0.010)
        self.cyl("oak_dark",    chx, chy, chz + 0.38, 0.22, 0.22, 0.72, segs=14, rot=(0, math.pi * 0.5, 0))
        for bx_c in (-0.28, 0.0, 0.28):
            self.box("iron_forged", chx + bx_c, chy, chz + 0.20, 0.055, 0.47, 0.40, bevel=0.005)
            self.cyl("iron_forged", chx + bx_c, chy, chz + 0.38, 0.235, 0.235, 0.055, segs=14, rot=(0, math.pi * 0.5, 0))
        self.box("bronze_aged", chx, chy - 0.24, chz + 0.34, 0.11, 0.04, 0.13, bevel=0.006)  # ornate brass lock plate

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("LibraryMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("Library", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED BVHTree 3D WEATHERING: DAMP SUBTERRANEAN MOSS PADS & BASALT CRACKS ===
        upgrade_materials_with_cracks_and_moss(mats, moss_height=0.40, crack_strength=0.55, warm_lights=False)
        dec = WeatheringDecorator(obj, mats)
        for mp_pt, mr, mnh, msd in (
            ((-1.42, -1.42, 0.25), 0.16, (0, 0, 1), 651),
            (( 1.46, -1.42, 0.25), 0.15, (0, 0, 1), 652),
            (( 1.48,  1.42, 0.25), 0.16, (0, 0, 1), 653),
            ((-0.92, -1.72, 1.24), 0.12, (0, 0, 1), 654),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-0.92, -1.90, 0.21), (-0.34, -1.90, 0.05), (0, -1, 0), 0.013, 661),
            (( 0.44, -1.90, 0.20), ( 1.02, -1.90, 0.06), (0, -1, 0), 0.013, 662),
            (( 1.54,  1.24, 1.80), ( 1.54,  0.88, 1.05), (0, -1, 0), 0.012, 663),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, library.babylon Export & icon-library.png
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

    pa = sw(alb, "library-albedo.webp",   90, half=False)
    pn = sw(nrm, "library-normal.webp",   92, half=False)
    ps = sw(spc, "library-spec.webp",     86, half=True)
    pe = sw(emi, "library-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Library_Baked_2K_PBR")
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
            "name": "library_baked_hero", "id": "library_baked_hero", "uniqueId": 7531,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("library-albedo.webp"),
            "bumpTexture": ts("library-normal.webp", 0.90),
            "specularTexture": ts("library-spec.webp"),
            "emissiveTexture": ts("library-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "library_hero_baked", "id": "library_hero_baked", "uniqueId": 7532, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "library_baked_hero", "materialUniqueId": 7531,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "library.babylon"), 'w', encoding='utf-8') as f:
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
    add_l("Desk", 'POINT', 95, (0.35, 0.95, 0.55), (0.35, 0.0, 1.55), (0, 0, 0))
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
    ic = Vector((0.0, 0.0, 1.05))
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-library.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((4.6, -5.0, 4.2))
    co.rotation_euler = (Vector((-0.10, 0.10, 0.96)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "library_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((1.65, -2.25, 2.05))
    co.rotation_euler = (Vector((0.05, 0.05, 1.02)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "library_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "library.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[LIBRARY 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    b = LibraryBuilder()
    b.build_all()
    obj = b.to_object(mats)
    bake_and_export(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
