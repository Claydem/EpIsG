"""Hero Sector V Building 2/5: 'Герметичный вход' (sealedEntrance, 1x1 tile — Pure Neon AAA 2K PBR)
Floodproof Naval-Bulkhead Subterranean Hatch Bunker — Exact 1:1 Match to assets/concepts/sealedEntrance-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic symbols — pure 1920s Nautical Engineering Noir & Lovecraftian basalt craft:
- A. Breakout 03: Battered cyclopean weathered-granite foundation terrace (X, Y in [-0.95, +0.95], Z=0..0.24)
     with recessed cast-bronze storm drainage grate & coastal barnacle clusters along wet plinth corners
- B. Inward-battered 5-course cyclopean granite storm bunker (Z=0.24..1.44) with flat flagstone roof deck,
     beveled parapet coping & front lintel frieze carved with central 3D Ammonite spiral + curling wave scrolls
- C. Breakout 01: Recessed oval watertight naval ship-steel bulkhead hatch door studded with perimeter rivets,
     heavy forged strap hinges, brass dog-clamp levers & prominent 6-spoked tarnished-bronze locking handwheel
- D. Breakout 02: Brass marine pressure gauge (left of hatch), flanged verdigris-copper snorkel vent pipe with
     4-spoked brass valve wheel (right of hatch) & warm glowing caged marine bulkhead lamp on right pier
- E. Unified BVHTree 3D Weathering: coastal ivy on left bunker wall, 3D fern tufts, sea moss pads & stone cracks
- 2K Cycles procedural PBR bake -> 1 draw call sealed-entrance.babylon + icon-sealedEntrance.png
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
# 1. Procedural Cycles PBR Shader Factory (Naval Concrete/Granite & Bronze)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.44, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Weathered coastal granite bunker ashlar, carved frieze stone, wet flagstone plinth
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_bunker", (0.078, 0.082, 0.078), (0.185, 0.188, 0.178), (0.295, 0.296, 0.280), True,  0.80, 0.54),
        ("granite_plinth", (0.064, 0.070, 0.068), (0.162, 0.168, 0.158), (0.268, 0.272, 0.255), True,  0.74, 0.56),
        ("granite_carved", (0.105, 0.106, 0.098), (0.232, 0.230, 0.212), (0.352, 0.346, 0.320), False, 0.76, 0.44),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.5, detail=9.0, rough=0.70, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.74)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 4.4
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
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.04, (0.20, 0.36, 0.16)), (0.42, (1.0, 1.0, 1.0))])
            _, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.72
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.015)

    # Riveted Naval Ship Steel (dark gunmetal with warm maritime salt-rust streaking!)
    m, nt, nodes, links, bsdf, tc = make_base("ship_steel")
    ns = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=8.0, rough=0.68, dist=0.32)
    rs = add_ramp(nodes, links, ns.outputs['Fac'], [
        (0.18, (0.042, 0.048, 0.055)),
        (0.55, (0.105, 0.112, 0.122)),
        (0.78, (0.175, 0.118, 0.082)),  # subtle salt-rust patina
        (0.92, (0.235, 0.122, 0.062)),
    ])
    links.new(rs.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.86
    bsdf.inputs['Roughness'].default_value = 0.50
    add_bump(nodes, links, ns.outputs['Fac'], bsdf, strength=0.26, dist=0.008)

    # Heavy dark forged iron (hatch frame, drain trough, bolts, gauge needle)
    m, nt, nodes, links, bsdf, tc = make_base("iron_dark")
    ni = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=7.0, rough=0.64)
    ri = add_ramp(nodes, links, ni.outputs['Fac'], [
        (0.20, (0.028, 0.030, 0.034)),
        (0.60, (0.068, 0.070, 0.075)),
        (0.88, (0.135, 0.092, 0.066)),
    ])
    links.new(ri.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.84
    bsdf.inputs['Roughness'].default_value = 0.54
    add_bump(nodes, links, ni.outputs['Fac'], bsdf, strength=0.22, dist=0.007)

    # Oxidized Verdigris Naval Copper Pipe (signature teal-green patina with copper edges!)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_pipe")
    nv = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.68, dist=0.36)
    rv = add_ramp(nodes, links, nv.outputs['Fac'], [
        (0.18, (0.048, 0.155, 0.128)),
        (0.55, (0.118, 0.305, 0.252)),
        (0.84, (0.225, 0.395, 0.322)),
        (0.95, (0.315, 0.210, 0.115)),
    ])
    links.new(rv.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.72
    bsdf.inputs['Roughness'].default_value = 0.46
    add_bump(nodes, links, nv.outputs['Fac'], bsdf, strength=0.28, dist=0.008)

    # Tarnished Naval Brass / Bronze (6-spoked locking wheel, dog clamps, grate, pressure gauge bezel)
    m, nt, nodes, links, bsdf, tc = make_base("brass_naval")
    nb2 = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=6.0, rough=0.58)
    rb2 = add_ramp(nodes, links, nb2.outputs['Fac'], [
        (0.18, (0.185, 0.130, 0.048)),
        (0.55, (0.395, 0.282, 0.105)),
        (0.88, (0.585, 0.438, 0.178)),
    ])
    links.new(rb2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.90
    bsdf.inputs['Roughness'].default_value = 0.34
    add_bump(nodes, links, nb2.outputs['Fac'], bsdf, strength=0.14, dist=0.005)

    # Pressure Gauge Cream Dial, Drain Void, Barnacles, Warm Bulkhead Lamp & Coastal Ferns
    m, nt, nodes, links, bsdf, tc = make_base("gauge_dial")
    bsdf.inputs['Base Color'].default_value = (0.76, 0.72, 0.60, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.36

    m, nt, nodes, links, bsdf, tc = make_base("drain_void")
    bsdf.inputs['Base Color'].default_value = (0.008, 0.010, 0.012, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.98

    m, nt, nodes, links, bsdf, tc = make_base("barnacle")
    nb3 = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=6.0, rough=0.72)
    rb3 = add_ramp(nodes, links, nb3.outputs['Fac'], [(0.2, (0.28, 0.27, 0.24)), (0.85, (0.64, 0.62, 0.56))])
    links.new(rb3.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.86

    m, nt, nodes, links, bsdf, tc = make_base("lamp_amber")
    bsdf.inputs['Base Color'].default_value = (0.96, 0.60, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.52, 0.10, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.8

    m, nt, nodes, links, bsdf, tc = make_base("fern_green")
    nf2 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=6.0, rough=0.62)
    rf2 = add_ramp(nodes, links, nf2.outputs['Fac'], [(0.2, (0.042, 0.118, 0.032)), (0.85, (0.145, 0.285, 0.075))])
    links.new(rf2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.60

    return mats


# ---------------------------------------------------------------------------
# 2. Architectural & Mechanical Naval-Bunker Builder
# ---------------------------------------------------------------------------
class SealedEntranceBuilder:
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, segs=2, smooth=False):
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), smooth=True):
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

    def tube(self, mk, pts, radius=0.025, segs=10, closed=False, smooth=True):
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

    def oval_plate(self, mk, cx, cy, cz, rx, rz, depth, segs=28, dome=0.0):
        """Extruded stadium/oval watertight naval bulkhead hatch slab facing -Y."""
        b2 = bmesh.new()
        straight_h = max(0.02, rz - rx)
        pts_2d = []
        half_s = segs // 2
        for k in range(half_s + 1):
            a = math.pi * (k / half_s)
            pts_2d.append((math.cos(a) * rx, straight_h + math.sin(a) * rx))
        for k in range(half_s + 1):
            a = math.pi + math.pi * (k / half_s)
            pts_2d.append((math.cos(a) * rx, -straight_h + math.sin(a) * rx))
        f_ring = [b2.verts.new((cx + px, cy - depth * 0.5, cz + pz)) for px, pz in pts_2d]
        b_ring = [b2.verts.new((cx + px, cy + depth * 0.5, cz + pz)) for px, pz in pts_2d]
        n = len(pts_2d)
        for i in range(n):
            ni = (i + 1) % n
            b2.faces.new((f_ring[i], f_ring[ni], b_ring[ni], b_ring[i]))
        if dome > 0.0:
            c_f = b2.verts.new((cx, cy - depth * 0.5 - dome, cz))
            for i in range(n):
                ni = (i + 1) % n
                b2.faces.new((c_f, f_ring[ni], f_ring[i]))
        else:
            b2.faces.new(tuple(reversed(f_ring)))
        b2.faces.new(tuple(b_ring))
        self._add(b2, mk, smooth=True)

    def handwheel(self, mk, cx, cy, cz, rad=0.145, spokes=6, tube_r=0.015):
        """Naval spoked bronze locking handwheel facing -Y."""
        rim = [(cx + math.cos(2 * math.pi * k / 24.0) * rad, cy, cz + math.sin(2 * math.pi * k / 24.0) * rad) for k in range(24)]
        self.tube(mk, rim, radius=tube_r, segs=8, closed=True)
        # Inner ring brace & central boss hub
        if spokes >= 6:
            in_rim = [(cx + math.cos(2 * math.pi * k / 18.0) * (rad * 0.42), cy, cz + math.sin(2 * math.pi * k / 18.0) * (rad * 0.42)) for k in range(18)]
            self.tube(mk, in_rim, radius=tube_r * 0.65, segs=6, closed=True)
        self.cyl(mk, cx, cy + 0.02, cz, tube_r * 2.2, tube_r * 1.8, 0.085, segs=12, rot=(math.pi * 0.5, 0, 0))
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            self.tube(mk, [(cx, cy, cz), (cx + math.cos(a) * rad, cy, cz + math.sin(a) * rad)],
                      radius=tube_r * 0.72, segs=6)

    def barnacle_cluster(self, cx, cy, cz, count=5, scale=1.0, seed=1):
        rng = random.Random(seed)
        for _ in range(count):
            ox, oy, oz = rng.uniform(-0.07, 0.07) * scale, rng.uniform(-0.07, 0.07) * scale, rng.uniform(-0.02, 0.03) * scale
            r = rng.uniform(0.016, 0.032) * scale
            self.cyl("barnacle", cx + ox, cy + oy, cz + oz, r, r * 0.42, r * 1.1, segs=6,
                     rot=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 0), smooth=False)

    def fern_tuft(self, fx, fy, fz, scale=0.8, seed=30):
        rng = random.Random(seed)
        for i in range(6):
            ang = 2 * math.pi * i / 6.0 + rng.uniform(-0.3, 0.3)
            flen = rng.uniform(0.18, 0.26) * scale
            rise = rng.uniform(0.12, 0.18) * scale
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy, dx
            stem = [(fx + dx * flen * (s / 4.0), fy + dy * flen * (s / 4.0),
                     fz + math.sin((s / 4.0) * math.pi * 0.8) * rise) for s in range(5)]
            self.tube("fern_green", stem, radius=0.005 * scale, segs=4)
            b2 = bmesh.new()
            for s in range(1, 4):
                t = s / 4.0
                base = Vector(stem[s])
                lw = 0.055 * scale
                lh = 0.026 * scale
                for side in (-1.0, 1.0):
                    v0 = b2.verts.new(base)
                    v1 = b2.verts.new(base + Vector((dx * lh + px * side * lw, dy * lh + py * side * lw, 0.01 * scale)))
                    v2 = b2.verts.new(base + Vector((dx * lh * 1.4 + px * side * lw * 0.8, dy * lh * 1.4 + py * side * lw * 0.8, -0.008 * scale)))
                    try:
                        b2.faces.new((v0, v1, v2))
                    except ValueError:
                        pass
            self._add(b2, "fern_green", smooth=False)

    # ------------------------------------------------------------------
    # Build Complete Floodproof Naval Bulkhead Bunker (1x1 Tile, Faces -Y!)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(520)

        # === A. BREAKOUT 03: CYCLOPEAN GRANITE PLINTH, DRAINAGE GRATE & BARNACLES (Z = 0..0.24) ===
        self.box("granite_plinth", 0.0, 0.0, 0.11, 1.84, 1.84, 0.22, bevel=0.016)
        # Perimeter dressed granite curb flagstones around the terrace apron!
        for ix in range(5):
            bx = -0.74 + ix * 0.37
            self.box("granite_plinth", bx, -0.76, 0.12 + rng.uniform(-0.006, 0.006), 0.35, 0.34, 0.24, bevel=0.014)
            self.box("granite_plinth", bx,  0.76, 0.12 + rng.uniform(-0.006, 0.006), 0.35, 0.34, 0.24, bevel=0.014)
        for iy in range(1, 4):
            by = -0.74 + iy * 0.37
            self.box("granite_plinth", -0.76, by, 0.12 + rng.uniform(-0.006, 0.006), 0.34, 0.35, 0.24, bevel=0.014)
            self.box("granite_plinth",  0.76, by, 0.12 + rng.uniform(-0.006, 0.006), 0.34, 0.35, 0.24, bevel=0.014)

        # Recessed Bronze Storm Drainage Grate centered in front of the hatch threshold (Y = -0.68)!
        self.box("drain_void",  -0.04, -0.68, 0.232, 0.62, 0.26, 0.025, bevel=0.0)
        self.box("brass_naval", -0.04, -0.82, 0.246, 0.68, 0.036, 0.024, bevel=0.005)
        self.box("brass_naval", -0.04, -0.54, 0.246, 0.68, 0.036, 0.024, bevel=0.005)
        self.box("brass_naval", -0.36, -0.68, 0.246, 0.036, 0.28, 0.024, bevel=0.005)
        self.box("brass_naval",  0.28, -0.68, 0.246, 0.036, 0.28, 0.024, bevel=0.005)
        for i_g in range(13):
            gx = -0.31 + i_g * 0.045
            self.box("brass_naval", gx, -0.68, 0.245, 0.016, 0.24, 0.018, bevel=0.002)
        self.box("brass_naval", -0.04, -0.68, 0.242, 0.62, 0.018, 0.014, bevel=0.002)

        # === B. BATTERED CYCLOPEAN GRANITE STORM BUNKER BODY (Z = 0.24..1.44) ===
        # Core dark bunker shell recessed slightly at front so front piers & lintel create deep shadow relief!
        self.box("granite_bunker", 0.0, 0.22, 0.80, 1.32, 1.18, 1.12, bevel=0.016)
        # 5 stacked battered courses of cyclopean beveled granite blocks wrapping Left (-X), Rear (+Y), Right (+X)!
        for c_i in range(5):
            cz = 0.34 + c_i * 0.215
            inset = c_i * 0.028  # authentic battered fortification wall taper!
            half_w = 0.72 - inset
            half_d_rear = 0.78 - inset
            # Left (-X) & Right (+X) battered courses
            for sgn_x in (-1.0, 1.0):
                for seg_y in range(4):
                    off_y = 0.08 if (c_i % 2 == 1) else 0.0
                    by_b = -0.30 + seg_y * 0.34 + off_y * (0.5 if seg_y < 3 else -0.4)
                    by_b = max(-0.34, min(half_d_rear - 0.14, by_b))
                    self.box("granite_bunker", sgn_x * (half_w - 0.08), by_b, cz,
                             0.20, 0.32, 0.202, bevel=0.013)
            # Rear (+Y) battered courses
            for seg_x in range(4):
                bx_b = -half_w + 0.18 + seg_x * ((2 * half_w - 0.36) / 3.0)
                self.box("granite_bunker", bx_b, half_d_rear - 0.08, cz, 0.36, 0.20, 0.202, bevel=0.013)

        # Heavy Front Flanking Granite Corner Buttress Piers framing the recessed naval bulkhead alcove!
        for sgn_x in (-1.0, 1.0):
            px_p = sgn_x * 0.62
            for c_i in range(5):
                cz = 0.34 + c_i * 0.215
                self.box("granite_bunker", px_p, -0.42 + c_i * 0.012, cz, 0.26 - c_i * 0.012, 0.26, 0.205, bevel=0.013)

        # Flat Flagstone Bunker Roof Deck & Stepped Beveled Parapet Coping (Z = 1.36..1.48)
        self.box("granite_plinth", 0.0, 0.18, 1.38, 1.24, 1.18, 0.10, bevel=0.012)
        for ix in range(3):
            for iy in range(3):
                self.box("granite_plinth", -0.34 + ix * 0.34, -0.14 + iy * 0.34, 1.435, 0.31, 0.31, 0.04, bevel=0.008)
        # Raised parapet coping rim around left, rear, right roof edges
        self.box("granite_carved", -0.58,  0.16, 1.44, 0.18, 1.26, 0.12, bevel=0.014)
        self.box("granite_carved",  0.58,  0.16, 1.44, 0.18, 1.26, 0.12, bevel=0.014)
        self.box("granite_carved",  0.00,  0.70, 1.44, 1.26, 0.18, 0.12, bevel=0.014)

        # Front Sculpted Lintel Cornice with Central AMMONITE SPIRAL & Curling Ocean Wave Frieze (Z = 1.26..1.48)!
        self.box("granite_carved", 0.0, -0.39, 1.34, 1.28, 0.24, 0.22, bevel=0.014)
        self.box("granite_carved", 0.0, -0.40, 1.46, 1.36, 0.28, 0.07, bevel=0.012)
        # Central raised Ammonite fossil keystone medallion (ZERO eyes!)
        self.box("granite_carved", 0.0, -0.49, 1.35, 0.22, 0.10, 0.22, bevel=0.012)
        amm = [(math.cos(2.7 * math.pi * (k / 26.0)) * (0.010 + 0.072 * (k / 26.0)),
                -0.548 - 0.012 * (1.0 - k / 26.0),
                1.35 + math.sin(2.7 * math.pi * (k / 26.0)) * (0.010 + 0.072 * (k / 26.0))) for k in range(27)]
        self.tube("granite_carved", amm, radius=lambda u: 0.009 + 0.012 * u, segs=7)
        # Twin recessed wave-scroll frieze panels flanking the Ammonite medallion!
        for sgn_x in (-1.0, 1.0):
            self.box("granite_plinth", sgn_x * 0.30, -0.505, 1.34, 0.34, 0.03, 0.13, bevel=0.004)
            w_f = [(sgn_x * (0.16 + 0.28 * (k / 16.0)), -0.525, 1.34 + math.sin(k * 0.95) * 0.032) for k in range(17)]
            self.tube("granite_carved", w_f, radius=0.012, segs=6)

        # === C. BREAKOUT 01: RIVETED OVAL NAVAL BULKHEAD HATCH DOOR & 6-SPOKED BRONZE WHEEL ===
        hx, hy, hz = -0.06, -0.39, 0.72
        # Heavy recessed iron bulkhead coaming/threshold sill & oval perimeter steel flange!
        self.box("iron_dark", hx, hy + 0.03, 0.28, 0.66, 0.14, 0.08, bevel=0.008)
        self.oval_plate("iron_dark",  hx, hy,       hz, rx=0.315, rz=0.455, depth=0.09, segs=28, dome=0.0)
        self.oval_plate("ship_steel", hx, hy - 0.045, hz, rx=0.275, rz=0.415, depth=0.05, segs=28, dome=0.025)
        # Oval perimeter ring of 20 raised steel rivets around the bulkhead door!
        straight_r = 0.415 - 0.275
        for k_r in range(20):
            a = 2.0 * math.pi * k_r / 20.0
            rx_p = math.cos(a) * 0.235
            rz_p = math.sin(a) * 0.235 + (straight_r if math.sin(a) >= 0 else -straight_r) * abs(math.sin(a)) ** 0.45
            self.sphere("iron_dark", hx + rx_p, hy - 0.075, hz + rz_p, 0.013, sx=1.0, sy=0.65, sz=1.0, segs=7, rings=5)
        # Horizontal reinforced bulkhead ribs + 2 heavy forged strap hinges (+X side) + 2 brass dog clamps (-X side)!
        for dz_h in (-0.18, 0.18):
            self.box("iron_dark",   hx + 0.16, hy - 0.082, hz + dz_h, 0.24, 0.032, 0.056, bevel=0.006)
            self.cyl("brass_naval", hx + 0.275, hy - 0.078, hz + dz_h, 0.024, 0.024, 0.095, segs=10)
            # Brass wedge dog-clamp latch & handle on left (-X) rim!
            self.box("brass_naval", hx - 0.255, hy - 0.085, hz + dz_h, 0.095, 0.038, 0.042, bevel=0.005)
            self.cyl("iron_dark",   hx - 0.285, hy - 0.100, hz + dz_h, 0.015, 0.015, 0.075, segs=8, rot=(0, 0.25, 0))
        # Prominent 6-SPOKED TARNISHED-BRONZE LOCKING HANDWHEEL dead center on the hatch!
        self.handwheel("brass_naval", hx, hy - 0.135, hz, rad=0.145, spokes=6, tube_r=0.016)
        self.cyl("iron_dark", hx, hy - 0.095, hz, 0.038, 0.038, 0.08, segs=12, rot=(math.pi * 0.5, 0, 0))

        # === D. BREAKOUT 02: BRASS PRESSURE GAUGE, VERDIGRIS SNORKEL VENT & CAGED BULKHEAD LAMP ===
        # 1. Antique Brass Naval Pressure Gauge mounted left of hatch (X = -0.44, Y = -0.45, Z = 0.78)!
        gx, gy, gz = -0.44, -0.44, 0.78
        self.tube("verdigris_pipe", [(gx, gy + 0.08, gz - 0.14), (gx, gy + 0.02, gz - 0.14), (gx, gy + 0.02, gz - 0.06)], radius=0.018, segs=8)
        self.cyl("brass_naval", gx, gy, gz, 0.082, 0.082, 0.048, segs=18, rot=(math.pi * 0.5, 0, 0))
        self.cyl("gauge_dial",  gx, gy - 0.022, gz, 0.066, 0.066, 0.014, segs=18, rot=(math.pi * 0.5, 0, 0))
        self.box("iron_dark",   gx + 0.016, gy - 0.031, gz + 0.018, 0.048, 0.008, 0.009, rot=(0, -0.75, 0), bevel=0.0)
        self.sphere("brass_naval", gx, gy - 0.032, gz, 0.014, segs=8, rings=6)

        # 2. Verdigris-Oxidized Copper Naval Snorkel Vent Pipe & 4-Spoked Brass Valve Wheel (X = +0.34)!
        vx = 0.34
        pipe_pts = [
            (vx, -0.32, 1.02),
            (vx, -0.46, 1.02),
            (vx, -0.49, 0.96),
            (vx, -0.49, 0.24),
        ]
        self.tube("verdigris_pipe", pipe_pts, radius=0.052, segs=14)
        # Flanged bolted bronze pipe collars along vertical run & floor base flange!
        for fz in (0.26, 0.54, 0.84):
            self.cyl("brass_naval", vx, -0.49, fz, 0.072, 0.072, 0.038, segs=14)
        self.cyl("brass_naval", vx, -0.37, 1.02, 0.072, 0.072, 0.036, segs=14, rot=(math.pi * 0.5, 0, 0))
        # 4-Spoked Brass Shutoff Valve Wheel mounted on front of snorkel pipe at Z = 0.68!
        self.cyl("brass_naval", vx, -0.55, 0.68, 0.022, 0.022, 0.09, segs=10, rot=(math.pi * 0.5, 0, 0))
        self.handwheel("brass_naval", vx, -0.59, 0.68, rad=0.075, spokes=4, tube_r=0.011)

        # 3. Warm Glowing Caged Marine Bulkhead Lamp on Right Front Granite Pier (X = +0.62, Y = -0.54, Z = 0.92)!
        lx, ly, lz = 0.60, -0.56, 0.92
        self.tube("brass_naval", [(lx, ly + 0.14, lz + 0.10), (lx, ly + 0.04, lz + 0.12), (lx, ly, lz + 0.09)], radius=0.014, segs=8)
        self.cyl("brass_naval", lx, ly, lz + 0.085, 0.068, 0.038, 0.048, segs=12)
        self.cyl("lamp_amber",  lx, ly, lz - 0.005, 0.048, 0.052, 0.135, segs=12)
        self.cyl("brass_naval", lx, ly, lz - 0.082, 0.056, 0.022, 0.032, segs=12)
        for k_c in range(4):
            a = k_c * (math.pi * 0.5) + 0.4
            self.tube("iron_dark", [(lx + math.cos(a) * 0.058, ly + math.sin(a) * 0.058, lz + 0.065),
                                    (lx + math.cos(a) * 0.054, ly + math.sin(a) * 0.054, lz - 0.072)], radius=0.006, segs=5)
        self.tube("iron_dark", [(lx + math.cos(2 * math.pi * k / 14.0) * 0.058, ly + math.sin(2 * math.pi * k / 14.0) * 0.058, lz - 0.005) for k in range(14)],
                  radius=0.006, segs=5, closed=True)

        # === E. COASTAL BARNACLES & FERN TUFTS (Breakout 03!) ===
        for bc_p, sd_b in (
            ((-0.82, -0.84, 0.06), 701), ((0.80, -0.82, 0.06), 702),
            ((-0.44, -0.88, 0.05), 703), ((0.42, -0.88, 0.05), 704),
            (( 0.86, -0.42, 0.06), 705), ((-0.86, -0.40, 0.06), 706),
        ):
            self.barnacle_cluster(bc_p[0], bc_p[1], bc_p[2], count=5, scale=1.05, seed=sd_b)
        self.fern_tuft(-0.78, -0.52, 0.24, scale=0.82, seed=711)
        self.fern_tuft(-0.78,  0.34, 0.24, scale=0.76, seed=712)
        self.fern_tuft( 0.78, -0.24, 0.24, scale=0.72, seed=713)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("SealedEntranceMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("SealedEntrance", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED BVHTree 3D WEATHERING: COASTAL IVY, SEA MOSS PADS & MASONRY CRACKS ===
        upgrade_materials_with_cracks_and_moss(mats, moss_height=0.42, crack_strength=0.60, warm_lights=False)
        dec = WeatheringDecorator(obj, mats)
        dec.snapped_ivy_vine(
            [(-0.62, -0.18, 1.38), (-0.68, -0.26, 1.04), (-0.72, -0.34, 0.66), (-0.76, -0.44, 0.30)],
            normal_hint=(-0.85, -0.5, 0.1), leaf_scale=0.76, leaf_density=4, seed=551
        )
        dec.snapped_ivy_vine(
            [(-0.56, 0.38, 1.38), (-0.66, 0.42, 0.96), (-0.72, 0.48, 0.54), (-0.76, 0.46, 0.26)],
            normal_hint=(-0.95, 0.1, 0.1), leaf_scale=0.74, leaf_density=3, seed=552
        )
        dec.snapped_ivy_vine(
            [(0.58, -0.10, 1.38), (0.68, -0.16, 0.96), (0.74, -0.22, 0.52), (0.78, -0.28, 0.26)],
            normal_hint=(0.9, -0.3, 0.1), leaf_scale=0.72, leaf_density=3, seed=553
        )
        for mp_pt, mr, mnh, msd in (
            ((-0.78, -0.78, 0.25), 0.14, (0, 0, 1), 561),
            (( 0.74, -0.76, 0.25), 0.14, (0, 0, 1), 562),
            ((-0.44, -0.56, 0.25), 0.11, (0, 0, 1), 563),
            (( 0.48, -0.56, 0.25), 0.11, (0, 0, 1), 564),
            ((-0.52,  0.48, 1.46), 0.14, (0, 0, 1), 565),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-0.34, -0.92, 0.21), (0.04, -0.92, 0.04), (0, -1, 0), 0.011, 571),
            (( 0.28, -0.92, 0.20), (0.62, -0.92, 0.05), (0, -1, 0), 0.011, 572),
            ((-0.72, -0.02, 1.12), (-0.74, 0.24, 0.52), (-1, 0, 0), 0.010, 573),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, sealed-entrance.babylon Export & icon-sealedEntrance.png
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
        an.inputs['Distance'].default_value = 0.72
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

    pa = sw(alb, "sealed-entrance-albedo.webp",   90, half=False)
    pn = sw(nrm, "sealed-entrance-normal.webp",   92, half=False)
    ps = sw(spc, "sealed-entrance-spec.webp",     86, half=True)
    pe = sw(emi, "sealed-entrance-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("SealedEntrance_Baked_2K_PBR")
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
    b.inputs['Emission Strength'].default_value = 1.85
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
            "name": "sealed_entrance_baked_hero", "id": "sealed_entrance_baked_hero", "uniqueId": 7511,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 46, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("sealed-entrance-albedo.webp"),
            "bumpTexture": ts("sealed-entrance-normal.webp", 0.90),
            "specularTexture": ts("sealed-entrance-spec.webp"),
            "emissiveTexture": ts("sealed-entrance-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "sealed_entrance_hero_baked", "id": "sealed_entrance_hero_baked", "uniqueId": 7512, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "sealed_entrance_baked_hero", "materialUniqueId": 7511,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "sealed-entrance.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=5.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun",  'SUN',  3.5, (1.0, 0.91, 0.80), (5, -6, 8), (48, 12, 34))
    add_l("Fill", 'AREA', 340, (0.64, 0.80, 0.96), (-6, -4, 6), (58, 0, -64), 6.0)
    add_l("Rim",  'AREA', 240, (0.98, 0.82, 0.62), (3, 7, 6), (118, 0, 15), 5.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.07, 0.10, 0.14, 1)
        bg.inputs[1].default_value = 0.72

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 3.15
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 0.76))
    cp = ic + Vector((-3.8, -5.0, 3.3)).normalized() * 10.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-sealedEntrance.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 42
    co.location = Vector((-2.4, -3.1, 2.0))
    co.rotation_euler = (Vector((0.0, -0.05, 0.72)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "sealed_entrance_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((-0.55, -2.05, 0.90))
    co.rotation_euler = (Vector((0.02, -0.44, 0.78)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "sealed_entrance_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "sealed_entrance.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[SEALED ENTRANCE 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    b = SealedEntranceBuilder()
    b.build_all()
    obj = b.to_object(mats)
    bake_and_export(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
