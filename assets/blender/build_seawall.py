"""Hero Sector IV Building 4/8: 'Береговая дамба' (seawall, 1x1 tile, v2 — Pure Neon AAA 2K PBR)
Cyclopean Coastal Breakwater & Storm Seawall — Exact 1:1 Match to assets/concepts/seawall-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Coastal Defense Noir + cyclopean maritime masonry:
- A. Wet coastal granite & basalt toe apron (X, Y in [-0.95, +0.95], Z=0..0.16) with barnacle clusters & mossy waterline
- B. Battered sloped cyclopean basalt/granite bastion wall (Z=0.16..1.16) dressed with 3D projecting ashlar stone courses,
     designed to tile cleanly side-by-side along the shoreline
- C. Breakout 01: Projecting overhanging granite wave-deflector parapet cornice (Z=1.16..1.48) with carved 3D oceanic
     wave-scroll frieze & central sculpted stone Ammonite-Spiral medallion
- D. Breakout 02: Recessed arched iron-barred storm sluice drain gate framed by granite voussoirs, twin angled
     iron-strapped timber storm bumper pilings, and a heavy tarnished-brass mooring ring on a bolted iron eye-plate
- E. Breakout 03: Top granite flagstone patrol deck with stubby cast-iron bollard, coiled hemp hawser rope,
     low forged-iron rear safety railing & warm glowing hooded brass storm lantern post
- F. Unified BVHTree 3D Weathering: cascading green coastal ivy on upper-right corner, stone cracks & moss pads
- 2K Cycles procedural PBR bake (seawall-{albedo,normal,spec,emissive}.webp) -> 1 draw call seawall.babylon
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Wet coastal basalt cyclopean blocks, weathered granite parapet & paving
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("basalt_wet",     (0.056, 0.062, 0.064), (0.148, 0.156, 0.152), (0.255, 0.262, 0.250), True,  0.58, 0.62),
        ("granite_plinth", (0.105, 0.104, 0.095), (0.228, 0.224, 0.202), (0.348, 0.340, 0.308), True,  0.80, 0.54),
        ("granite_carved", (0.148, 0.144, 0.128), (0.302, 0.292, 0.260), (0.445, 0.430, 0.385), False, 0.76, 0.44),
        ("granite_paving", (0.118, 0.115, 0.102), (0.242, 0.234, 0.208), (0.362, 0.350, 0.314), False, 0.82, 0.44),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=9.0, rough=0.70, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.74)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 4.6
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.26, 0.26, 0.26)), (0.025, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.68
        links.new(rp.outputs['Color'], mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.05, (0.20, 0.34, 0.16)), (0.48, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.72
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    for wname, c0, c1, c2, rough in (
        ("timber_wet", (0.048, 0.028, 0.016), (0.118, 0.072, 0.038), (0.195, 0.122, 0.064), 0.70),
        ("hemp_rope",  (0.185, 0.148, 0.092), (0.345, 0.282, 0.178), (0.465, 0.392, 0.255), 0.90),
        ("barnacle",   (0.280, 0.272, 0.242), (0.520, 0.505, 0.455), (0.720, 0.700, 0.640), 0.88),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        nw = add_noise(nodes, links, tc.outputs['Object'], 9.0, detail=8.0, rough=0.72, dist=0.38)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.40, dist=0.012)

    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.036, 0.040, 0.046), (0.105, 0.112, 0.122), 0.84, 0.48, 0.34),
        ("bronze_aged",  (0.148, 0.096, 0.048), (0.345, 0.232, 0.122), 0.84, 0.34, 0.28),
        ("brass_aged",   (0.245, 0.178, 0.068), (0.535, 0.402, 0.165), 0.88, 0.28, 0.22),
        ("brass_bright", (0.380, 0.285, 0.115), (0.760, 0.595, 0.265), 0.90, 0.22, 0.14),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    for fname, c0, c1, rough, b_str in (
        ("wf_ivy_leaf",   (0.042, 0.125, 0.034), (0.142, 0.282, 0.074), 0.62, 0.26),
        ("wf_fern_blade", (0.052, 0.142, 0.038), (0.160, 0.315, 0.086), 0.65, 0.24),
        ("wf_ivy_stem",   (0.055, 0.042, 0.024), (0.112, 0.086, 0.048), 0.84, 0.34),
        ("wf_moss_pad",   (0.045, 0.118, 0.034), (0.128, 0.248, 0.068), 0.90, 0.50),
        ("wf_crack_dark", (0.024, 0.022, 0.020), (0.052, 0.048, 0.042), 0.94, 0.40),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.010, 0.012, 0.016, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Cyclopean Seawall Builder
# ---------------------------------------------------------------------------
class WallBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.34)
            if bw > 1e-4:
                bmesh.ops.bevel(b2, geom=list(b2.edges), offset=bw, segments=2, affect='EDGES', clamp_overlap=True)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=14, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1, sy=1, sz=1, segs=10, rings=7, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def strut(self, mk, p0, p1, radius=0.02, segs=8):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-5:
            return
        mid = (v0 + v1) * 0.5
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=L)
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=q.to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=mid, verts=b2.verts)
        self._add(b2, mk, smooth=True)

    def tube(self, mk, pts, radius=0.025, segs=8, closed=False, smooth=True):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        n = len(vecs)
        b2 = bmesh.new()
        rings = []
        prev_u = None
        for i, p in enumerate(vecs):
            if closed:
                t = vecs[(i + 1) % n] - vecs[(i - 1) % n]
            elif i == 0:
                t = vecs[1] - vecs[0]
            elif i == n - 1:
                t = vecs[-1] - vecs[-2]
            else:
                t = vecs[i + 1] - vecs[i - 1]
            t = t.normalized() if t.length > 1e-6 else Vector((0, 0, 1))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                    u = t.cross(ref).normalized()
                else:
                    u.normalize()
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

    def battered_wall(self, mk, x0, x1, y_front_bot, y_front_top, y_back, z0, z1):
        """Solid sloped cyclopean seawall trapezoidal prism."""
        b2 = bmesh.new()
        v = [
            b2.verts.new((x0, y_front_bot, z0)),
            b2.verts.new((x1, y_front_bot, z0)),
            b2.verts.new((x1, y_back,      z0)),
            b2.verts.new((x0, y_back,      z0)),
            b2.verts.new((x0, y_front_top, z1)),
            b2.verts.new((x1, y_front_top, z1)),
            b2.verts.new((x1, y_back,      z1)),
            b2.verts.new((x0, y_back,      z1)),
        ]
        b2.faces.new((v[0], v[1], v[5], v[4]))
        b2.faces.new((v[1], v[2], v[6], v[5]))
        b2.faces.new((v[2], v[3], v[7], v[6]))
        b2.faces.new((v[3], v[0], v[4], v[7]))
        b2.faces.new((v[4], v[5], v[6], v[7]))
        b2.faces.new((v[3], v[2], v[1], v[0]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        bmesh.ops.bevel(b2, geom=list(b2.edges), offset=0.015, segments=2, affect='EDGES', clamp_overlap=True)
        self._add(b2, mk, smooth=False)


# ---------------------------------------------------------------------------
# 3. Assemble Cyclopean Coastal Breakwater & Storm Seawall (seawall, 1x1)
# ---------------------------------------------------------------------------
def build_seawall(mats):
    hb = WallBuilder(mats)
    rng = random.Random(404)
    Z0 = 0.16

    # =========================================================================
    # A. WET COASTAL BASALT & GRANITE TOE APRON (X, Y in [-0.95, +0.95], Z=0..0.16)
    # =========================================================================
    hb.box("granite_plinth", 0.0, 0.0, 0.075, 1.88, 1.88, 0.15, bevel=0.018)
    # Individual dressed seaward wave-apron stone slabs along front (-Y)!
    for i in range(4):
        hb.box("granite_paving", -0.68 + i * 0.45, -0.78, 0.155 + (0.008 if i % 2 == 0 else -0.004), 0.43, 0.34, 0.06, bevel=0.012)

    # =========================================================================
    # B. BATTERED CYCLOPEAN BASALT/GRANITE BASTION WALL (Z=0.16..1.16)
    # =========================================================================
    Y_BOT, Y_TOP, Y_BACK = -0.62, -0.26, 0.90
    Z_WALL_TOP = 1.16
    slope_ang = math.atan2(Y_TOP - Y_BOT, Z_WALL_TOP - Z0)  # ~0.345 rad backward lean!

    hb.battered_wall("basalt_wet", -0.92, 0.92, Y_BOT, Y_TOP, Y_BACK, Z0, Z_WALL_TOP)

    # 3D Projecting Cyclopean Interlocking Ashlar Courses across sloped seaward face & sides!
    n_rows = 5
    row_h = (Z_WALL_TOP - Z0) / n_rows
    for r in range(n_rows):
        zc = Z0 + (r + 0.5) * row_h
        frac = (zc - Z0) / (Z_WALL_TOP - Z0)
        yf = Y_BOT + frac * (Y_TOP - Y_BOT)
        n_cols = 5 if r % 2 == 0 else 6
        cw = 1.84 / n_cols
        for c in range(n_cols):
            xc = -0.92 + (c + 0.5) * cw
            # Skip recessed arched storm sluice opening center!
            if abs(xc) < 0.28 and zc < 0.62:
                continue
            mk_b = "basalt_wet" if (r < 2 or rng.random() < 0.45) else "granite_plinth"
            hb.box(mk_b, xc, yf - 0.015, zc, cw - 0.022, 0.11 + rng.uniform(0.0, 0.025), row_h - 0.018,
                   rot=(-slope_ang, 0, 0), bevel=0.014)
        # Matching dressed ashlar side blocks on left/right flanks (-X, +X)
        for sx in (-0.91, 0.91):
            for c_s in range(3):
                ys = yf + 0.18 + c_s * ((Y_BACK - yf - 0.18) / 3.0)
                mk_b = "basalt_wet" if r < 2 else "granite_plinth"
                hb.box(mk_b, sx, ys, zc, 0.08, 0.34, row_h - 0.018, bevel=0.012)

    # =========================================================================
    # C. BREAKOUT 01: OVERHANGING WAVE-DEFLECTOR PARAPET CORNICE & CARVED AMMONITE-WAVE FRIEZE!
    # =========================================================================
    Z_DECK = 1.48
    # Carved sculpted frieze panel band (Z = 1.16..1.38)
    hb.box("granite_carved", 0.0, 0.30, 1.27, 1.88, 1.24, 0.22, bevel=0.014)
    # Bold projecting seaward wave-deflector cornice overhang (Z = 1.38..1.48)
    hb.box("granite_carved", 0.0, 0.26, 1.43, 1.92, 1.34, 0.10, bevel=0.016)
    hb.box("granite_carved", 0.0, 0.29, 1.16, 1.90, 1.28, 0.06, bevel=0.010)
    # Central Carved Stone Ammonite-Spiral Medallion + Flanking Sculpted Oceanic Wave-Scroll Reliefs!
    fy_fr = -0.335
    am_pts = [(math.cos(k / 24.0 * math.pi * 4.0) * (0.012 + 0.072 * (k / 24.0)),
               fy_fr,
               1.27 + math.sin(k / 24.0 * math.pi * 4.0) * (0.012 + 0.072 * (k / 24.0))) for k in range(25)]
    hb.tube("granite_carved", am_pts, radius=lambda t: 0.010 + 0.015 * t, segs=6)
    for sgn_x in (-1.0, 1.0):
        # Sweeping stylized wave-scroll relief curls left & right of central medallion!
        for wi, (x_s, x_e) in enumerate(((0.18, 0.56), (0.56, 0.86))):
            w_pts = [(sgn_x * (x_s + (x_e - x_s) * (k / 14.0)),
                      fy_fr,
                      1.27 + math.sin(k / 14.0 * math.pi * 2.2) * 0.055) for k in range(15)]
            hb.tube("granite_carved", w_pts, radius=0.020, segs=6)

    # =========================================================================
    # D. BREAKOUT 02: RECESSED IRON SLUICE DRAIN, TIMBER BUMPER PILINGS, MOORING RING & BARNACLES!
    # =========================================================================
    # Flat dark culvert backing plate hugging the battered wall BEHIND the proud forged-iron storm grating!
    hb.box("void_dark", 0.0, Y_BOT + 0.14, 0.32, 0.42, 0.06, 0.30, rot=(-slope_ang, 0, 0), bevel=0.0)
    hb.cyl("void_dark", 0.0, Y_BOT + 0.11, 0.44, 0.21, 0.21, 0.06, segs=14, rot=(math.pi * 0.5 - slope_ang, 0, 0))
    # Forged-iron arched culvert rim + full-height vertical & horizontal storm sluice grating bars proudly in front!
    sluice_rim = []
    for k in range(13):
        a = math.pi * k / 12.0
        rz = 0.44 + math.sin(a) * 0.23
        ry = Y_BOT + ((rz - Z0) / (Z_WALL_TOP - Z0)) * (Y_TOP - Y_BOT) - 0.062
        sluice_rim.append((math.cos(a) * 0.23, ry, rz))
    hb.tube("iron_forged", sluice_rim, radius=0.025, segs=7)
    for bx_g in (-0.15, -0.075, 0.0, 0.075, 0.15):
        z_top_bar = 0.44 + math.sqrt(max(0.01, 0.225 ** 2 - bx_g ** 2))
        y_top_bar = Y_BOT + ((z_top_bar - Z0) / (Z_WALL_TOP - Z0)) * (Y_TOP - Y_BOT) - 0.058
        hb.strut("iron_forged", (bx_g, Y_BOT - 0.058, Z0 + 0.01), (bx_g, y_top_bar, z_top_bar), radius=0.017, segs=7)
    for bz_g in (0.30, 0.46):
        yb_g = Y_BOT + ((bz_g - Z0) / (Z_WALL_TOP - Z0)) * (Y_TOP - Y_BOT) - 0.066
        hb.strut("iron_forged", (-0.23, yb_g, bz_g), (0.23, yb_g, bz_g), radius=0.018, segs=7)
    # Radiating granite arch voussoirs framing the sluice opening!
    for k in range(7):
        a = math.pi * (k + 0.5) / 7.0
        az = 0.45 + math.sin(a) * 0.285
        ay = Y_BOT + ((az - Z0) / (Z_WALL_TOP - Z0)) * (Y_TOP - Y_BOT) - 0.035
        hb.box("granite_carved", math.cos(a) * 0.285, ay, az, 0.10, 0.12, 0.095,
               rot=(-slope_ang, a - math.pi * 0.5, 0), bevel=0.008)

    # Twin Heavy Iron-Strapped Timber Storm Bumper Pilings bolted along the battered wall!
    for sgn_t in (-1.0, 1.0):
        px_t = sgn_t * 0.44
        p_bot = Vector((px_t, Y_BOT - 0.06, Z0 + 0.02))
        p_top = Vector((px_t, Y_BOT + 0.72 * (Y_TOP - Y_BOT) - 0.06, Z0 + 0.76))
        mid_t = 0.5 * (p_bot + p_top)
        hb.box("timber_wet", mid_t.x, mid_t.y, mid_t.z, 0.16, 0.13, (p_top - p_bot).length,
               rot=(-slope_ang, 0, 0), bevel=0.014)
        for frac in (0.18, 0.50, 0.82):
            sp = p_bot.lerp(p_top, frac)
            hb.box("iron_forged", sp.x, sp.y - 0.02, sp.z, 0.22, 0.13, 0.048, rot=(-slope_ang, 0, 0), bevel=0.005)
            hb.sphere("brass_aged", sp.x, sp.y - 0.088, sp.z, 0.018, segs=6, rings=4)

    # Heavy Tarnished-Brass Mooring Ring anchored flush into iron eye-plate on right battered face!
    mx_r, mz_r = 0.72, 0.64
    my_r = Y_BOT + ((mz_r - Z0) / (Z_WALL_TOP - Z0)) * (Y_TOP - Y_BOT) - 0.03
    hb.box("iron_forged", mx_r, my_r, mz_r + 0.03, 0.14, 0.08, 0.14, rot=(-slope_ang, 0, 0), bevel=0.008)
    hb.cyl("iron_forged", mx_r, my_r - 0.045, mz_r + 0.03, 0.036, 0.030, 0.06, segs=10, rot=(math.pi * 0.5 - slope_ang, 0, 0))
    ring_pts = []
    for k in range(16):
        a = 2 * math.pi * k / 16.0
        rz = mz_r - 0.055 + math.sin(a) * 0.095
        ry = Y_BOT + ((rz - Z0) / (Z_WALL_TOP - Z0)) * (Y_TOP - Y_BOT) - 0.072
        ring_pts.append((mx_r + math.cos(a) * 0.095, ry, rz))
    hb.tube("brass_aged", ring_pts, radius=0.022, segs=7, closed=True)

    # Sculpted Calcified Sea-Barnacle Clusters clinging to wet lower corners!
    for bx_b, by_b, bz_b, br_b in (
        ( 0.68, -0.66, 0.20, 0.045), ( 0.78, -0.64, 0.24, 0.038), ( 0.60, -0.68, 0.19, 0.035),
        ( 0.84, -0.58, 0.30, 0.040), ( 0.72, -0.62, 0.32, 0.032), (-0.74, -0.66, 0.20, 0.042),
        (-0.82, -0.62, 0.26, 0.036), (-0.66, -0.68, 0.18, 0.030),
    ):
        hb.cyl("barnacle", bx_b, by_b, bz_b, br_b, br_b * 0.45, br_b * 1.15, segs=7,
               rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0))

    # =========================================================================
    # E. BREAKOUT 03: TOP FLAGSTONE PATROL DECK, CAST-IRON BOLLARD, ROPE, RAILING & STORM LANTERN!
    # =========================================================================
    for gx in range(4):
        for gy in range(3):
            hb.box("granite_paving", -0.68 + gx * 0.45, -0.14 + gy * 0.42, Z_DECK + 0.015, 0.42, 0.39, 0.036, bevel=0.008)

    # Stubby Flanged Cast-Iron Mooring Bollard (top-left)
    hb.cyl("iron_forged", -0.46, 0.14, Z_DECK + 0.05, 0.14, 0.13, 0.06, segs=12)
    hb.cyl("iron_forged", -0.46, 0.14, Z_DECK + 0.18, 0.095, 0.088, 0.22, segs=14)
    hb.cyl("iron_forged", -0.46, 0.14, Z_DECK + 0.30, 0.125, 0.115, 0.05, segs=14)
    hb.sphere("iron_forged", -0.46, 0.14, Z_DECK + 0.33, 0.085, sx=1.0, sy=1.0, sz=0.45, segs=10, rings=6)

    # 3-Tier Coiled Thick Hemp Hawser Rope beside Bollard!
    for layer in range(3):
        pts_r = [(-0.04 + math.cos(2 * math.pi * k / 16) * (0.16 - layer * 0.025),
                   0.18 + math.sin(2 * math.pi * k / 16) * (0.16 - layer * 0.025),
                   Z_DECK + 0.04 + layer * 0.038) for k in range(16)]
        hb.tube("hemp_rope", pts_r, radius=0.024, segs=6, closed=True)

    # Low Forged-Iron Rear Safety Railing along Y = +0.84!
    for zr in (Z_DECK + 0.18, Z_DECK + 0.34):
        hb.strut("iron_forged", (-0.86, 0.84, zr), (0.86, 0.84, zr), radius=0.015, segs=6)
    for px_r in (-0.84, -0.42, 0.0, 0.42, 0.84):
        hb.strut("iron_forged", (px_r, 0.84, Z_DECK + 0.02), (px_r, 0.84, Z_DECK + 0.36), radius=0.018, segs=6)
        hb.sphere("brass_aged", px_r, 0.84, Z_DECK + 0.37, 0.022, segs=6, rings=5)

    # Weather-Hardened Hooded Brass Storm Lantern Post on Rear-Right Corner!
    lx_s, ly_s = 0.70, 0.56
    hb.cyl("iron_forged", lx_s, ly_s, Z_DECK + 0.08, 0.072, 0.048, 0.12, segs=8)
    hb.cyl("iron_forged", lx_s, ly_s, Z_DECK + 0.28, 0.032, 0.026, 0.34, segs=8)
    hb.cyl("lantern_glow", lx_s, ly_s, Z_DECK + 0.51, 0.056, 0.068, 0.14, segs=6)
    hb.cyl("brass_aged",  lx_s, ly_s, Z_DECK + 0.61, 0.098, 0.022, 0.075, segs=6)
    hb.sphere("brass_bright", lx_s, ly_s, Z_DECK + 0.66, 0.024, segs=6, rings=5)
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        hb.strut("iron_forged", (lx_s + math.cos(a) * 0.064, ly_s + math.sin(a) * 0.064, Z_DECK + 0.44),
                 (lx_s + math.cos(a) * 0.072, ly_s + math.sin(a) * 0.072, Z_DECK + 0.58), radius=0.009, segs=5)

    # Materialize base mesh FIRST so BVHTree weathering snaps directly to cyclopean stone!
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    mesh = bpy.data.meshes.new("Seawall_Hero_Mesh")
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Seawall_Hero", mesh)
    bpy.context.collection.objects.link(obj)

    # =========================================================================
    # F. UNIFIED WEATHERING: CASCADING COASTAL IVY, STONE CRACKS & MOSS PADS!
    # =========================================================================
    dec = WeatheringDecorator(obj, mats)
    for pts_v, nh, sc_v, sd_v in (
        # Cascading green coastal ivy draping down right upper parapet corner (exact concept match!)
        ([(0.92, -0.18, 1.44), (0.93, 0.15, 1.08), (0.93, 0.42, 0.62)], (1, 0, 0.1), 0.78, 701),
        ([(0.88, -0.32, 1.44), (0.92, -0.05, 1.32), (0.93, 0.28, 0.92)], (1, 0, 0.1), 0.72, 702),
        ([(-0.92, 0.22, 1.42), (-0.93, 0.48, 0.95), (-0.93, 0.65, 0.55)], (-1, 0, 0.1), 0.72, 703),
    ):
        dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

    for pa_c, pb_c, nh_c, w_c, sd_c in (
        ((-0.68, -0.45, 1.02), (-0.52, -0.58, 0.35), (0, -1, 0.2), 0.012, 721),
        (( 0.55, -0.42, 1.05), ( 0.72, -0.56, 0.42), (0, -1, 0.2), 0.012, 722),
        (( 0.92,  0.48, 1.05), ( 0.92,  0.72, 0.32), (1,  0, 0.0), 0.012, 723),
    ):
        dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

    for mp_pt, mr, mnh, msd in (
        ((-0.78, -0.78, 0.16), 0.12, (0, 0, 1), 731),
        (( 0.76, -0.78, 0.16), 0.12, (0, 0, 1), 732),
        (( 0.78,  0.02, 1.48), 0.11, (0, 0, 1), 733),
    ):
        dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
    dec.commit()

    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Beauty Renders & Single-Mesh .babylon Export
# ---------------------------------------------------------------------------
def bake_and_export_seawall(obj, mats, tex_size=2048):
    t_start = time.time()
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0

    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    for o in bpy.context.scene.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = 512
    it = bpy.data.images.new("Sea2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Sea512AO", ao_size,  ao_size,  alpha=False, float_buffer=True)
    ins = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = it
        m.node_tree.nodes.active = n
        ins[mk] = n

    def ri(im):
        a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        return a.reshape((im.size[1], im.size[0], 4))

    def bp(bt, spp=1, t=None):
        ti = t if t is not None else it
        for n in ins.values():
            n.image = ti
        scene.cycles.samples = spp
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt, margin=4 if ti.size[0] >= 2048 else 2, use_clear=True)
        return ri(ti).copy()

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
        an.inputs['Distance'].default_value = 0.85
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
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.26 + 0.74 * np.power(aov, 1.38)), 0, 1), 1 / 2.12) * 0.90, 0, 0.95)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.8)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.32 + 0.68 * aov), 0, 0.90)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.72, 0, 1), 1 / 2.2), 0, 1.0)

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

    pa = sw(alb, "seawall-albedo.webp",   90, half=False)
    pn = sw(nrm, "seawall-normal.webp",   92, half=False)
    ps = sw(spc, "seawall-spec.webp",     86, half=True)
    pe = sw(emi, "seawall-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Seawall_Baked_2K_PBR")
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
    b.inputs['Emission Strength'].default_value = 1.65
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
            "name": "seawall_baked_hero", "id": "seawall_baked_hero", "uniqueId": 7401,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("seawall-albedo.webp"),
            "bumpTexture": ts("seawall-normal.webp", 0.90),
            "specularTexture": ts("seawall-spec.webp"),
            "emissiveTexture": ts("seawall-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "seawall_hero_baked", "id": "seawall_hero_baked", "uniqueId": 7402, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "seawall_baked_hero", "materialUniqueId": 7401,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "seawall.babylon"), 'w', encoding='utf-8') as f:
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
    add_l("Sun",  'SUN',  3.5, (1.0, 0.92, 0.80), (5, -6, 8), (48, 12, 34))
    add_l("Fill", 'AREA', 340, (0.68, 0.82, 0.96), (-6, -4, 6), (58, 0, -64), 6.0)
    add_l("Rim",  'AREA', 260, (1.0, 0.84, 0.64), (3, 7, 6), (118, 0, 15), 5.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1)
        bg.inputs[1].default_value = 0.72

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 3.2
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 0.88))
    cp = ic + Vector((4.2, -5.0, 3.2)).normalized() * 10.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-seawall.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 42
    co.location = Vector((2.6, -3.1, 2.2))
    co.rotation_euler = (Vector((0.0, 0.0, 0.85)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "seawall_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((1.5, -2.2, 1.1))
    co.rotation_euler = (Vector((0.05, -0.35, 0.65)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "seawall_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "seawall.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[SEAWALL v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_seawall(mats)
    bake_and_export_seawall(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
