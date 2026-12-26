"""Hero Sector IV Building 2/8: 'Водоснабжение' (water, 1x1 tile, v2 — Pure Neon AAA 2K PBR)
Coastal Water Tower & Stone Cistern — Exact 1:1 Match to assets/concepts/water-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Industrial Noir + subtle maritime craft:
- A. Weathered 1x1 granite flagstone plinth (X, Y in [-0.95, +0.95], Z=0..0.18) with rusticated blocks & mossy seams
- B. Breakout 01: Chamfered octagonal-square rusticated granite cistern vault (Z=0.18..0.94) with arched riveted iron
     inspection door & radiating stone voussoirs, brass pressure gauge dial, warm Victorian wall sconce, and sculpted
     coiled Ammonite-Shell overflow spout pouring shimmering turquoise water into a carved stone catch basin
- C. Breakout 03: 4 battered granite corner piers with forged-iron X-bracing, 4 bronze tentacle-scroll corbel brackets,
     thick curved copper/brass main riser standpipe with flanges & spoked tarnished-brass shutoff valve wheel,
     and full-height riveted iron side access ladder
- D. Breakout 02: Forged-iron perimeter maintenance catwalk & railing, cylindrical riveted oxidized-verdigris copper
     water drum banded with 3 tarnished-brass hoops, conical standing-seam verdigris roof & brass spire lightning finial
- E. Unified BVHTree 3D Weathering: creeping green coastal ivy vines, stone cracks, moss pads & fern tufts
- 2K Cycles procedural PBR bake (water-{albedo,normal,spec,emissive}.webp) -> 1 draw call water.babylon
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

    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.120, 0.116, 0.102), (0.252, 0.244, 0.214), (0.376, 0.364, 0.322), True,  0.86, 0.54),
        ("granite_paving", (0.114, 0.110, 0.096), (0.232, 0.224, 0.196), (0.350, 0.338, 0.300), False, 0.84, 0.44),
        ("granite_carved", (0.155, 0.148, 0.130), (0.312, 0.298, 0.262), (0.455, 0.436, 0.386), False, 0.78, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.5, detail=9.0, rough=0.68, dist=0.25)
        nf = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 4.2
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.30, 0.30, 0.30)), (0.025, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.64
        links.new(rp.outputs['Color'], mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.03, (0.22, 0.35, 0.17)), (0.30, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.66
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.015)

    # Oxidized Verdigris Copper Tank & Conical Roof (rich sea-green patina with warm bronze rust streaks!)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=9.0, rough=0.70, dist=0.38)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.74)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.38
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.16, (0.048, 0.122, 0.106)),
        (0.42, (0.118, 0.268, 0.228)),
        (0.70, (0.205, 0.392, 0.326)),
        (0.88, (0.285, 0.220, 0.135)),  # subtle aged bronze corrosion streak!
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.62
    bsdf.inputs['Roughness'].default_value = 0.38
    add_bump(nodes, links, mco, bsdf, strength=0.30, dist=0.012)

    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.036, 0.040, 0.046), (0.105, 0.112, 0.122), 0.84, 0.48, 0.34),
        ("bronze_aged",  (0.148, 0.096, 0.048), (0.345, 0.232, 0.122), 0.84, 0.34, 0.28),
        ("brass_aged",   (0.245, 0.178, 0.068), (0.535, 0.402, 0.165), 0.88, 0.28, 0.22),
        ("brass_bright", (0.380, 0.285, 0.115), (0.760, 0.595, 0.265), 0.90, 0.22, 0.14),
        ("copper_pipe",  (0.225, 0.118, 0.064), (0.465, 0.258, 0.138), 0.84, 0.34, 0.26),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Clear Turquoise Basin Water & Shimmering Overflow Jet
    m, nt, nodes, links, bsdf, tc = make_base("basin_water")
    nw = add_noise(nodes, links, tc.outputs['Object'], 7.0, detail=7.0, rough=0.60, dist=0.45)
    wr = add_ramp(nodes, links, nw.outputs['Fac'], [(0.20, (0.045, 0.220, 0.265)), (0.65, (0.145, 0.460, 0.510)), (0.90, (0.68, 0.88, 0.92))])
    links.new(wr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.08
    bsdf.inputs['Emission Color'].default_value = (0.08, 0.28, 0.34, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.25

    m, nt, nodes, links, bsdf, tc = make_base("water_stream")
    bsdf.inputs['Base Color'].default_value = (0.74, 0.90, 0.96, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (0.48, 0.78, 0.88, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.36

    m, nt, nodes, links, bsdf, tc = make_base("dial_face")
    bsdf.inputs['Base Color'].default_value = (0.86, 0.82, 0.72, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.24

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
    bsdf.inputs['Base Color'].default_value = (0.012, 0.014, 0.018, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Water Tower Builder
# ---------------------------------------------------------------------------
class TowerBuilder:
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.010, smooth=False):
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1, sy=1, sz=1, segs=12, rings=8, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def strut(self, mk, p0, p1, radius=0.025, segs=8):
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

    def tube(self, mk, pts, radius=0.03, segs=10, closed=False, smooth=True):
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

    def catmull_open(self, ctrl, subdiv=5):
        raw = [Vector(p) for p in ctrl]
        if len(raw) < 2:
            return raw
        ext = [raw[0] - (raw[1] - raw[0])] + raw + [raw[-1] + (raw[-1] - raw[-2])]
        out = []
        for i in range(len(raw) - 1):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            for s in range(subdiv):
                t = s / float(subdiv)
                t2, t3 = t * t, t * t * t
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                                  (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                                  (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        out.append(raw[-1])
        return out

    def chamfered_prism(self, mk, cx, cy, z0, h, half_w, chamf, bevel=0.012):
        """Crisp 8-sided chamfered square granite block matching water-spec.png cistern base!"""
        s, c = half_w, half_w - chamf
        ring = [(-c, -s), (c, -s), (s, -c), (s, c), (c, s), (-c, s), (-s, c), (-s, -c)]
        b2 = bmesh.new()
        bot = [b2.verts.new((cx + x, cy + y, z0)) for x, y in ring]
        top = [b2.verts.new((cx + x, cy + y, z0 + h)) for x, y in ring]
        n = len(ring)
        for i in range(n):
            ni = (i + 1) % n
            b2.faces.new((bot[i], bot[ni], top[ni], top[i]))
        b2.faces.new(tuple(reversed(bot)))
        b2.faces.new(tuple(top))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(b2, geom=list(b2.edges), offset=min(bevel, h * 0.25), segments=2, affect='EDGES', clamp_overlap=True)
        self._add(b2, mk, smooth=False)


# ---------------------------------------------------------------------------
# 3. Assemble Coastal Water Tower & Cistern (water, 1x1)
# ---------------------------------------------------------------------------
def build_water(mats):
    hb = TowerBuilder(mats)
    Z0 = 0.22

    # =========================================================================
    # A. 1x1 WEATHERED GRANITE FLAGSTONE PLINTH (X, Y in [-0.95, +0.95])
    # =========================================================================
    hb.box("granite_plinth", 0.0, 0.0, 0.10, 1.84, 1.84, 0.20, bevel=0.018)
    # Individual dressed perimeter curbstone coping blocks!
    for i in range(5):
        p = -0.74 + i * 0.37
        hb.box("granite_carved", p, -0.89, 0.205, 0.35, 0.16, 0.055, bevel=0.009)
        hb.box("granite_carved", p,  0.89, 0.205, 0.35, 0.16, 0.055, bevel=0.009)
        hb.box("granite_carved", -0.89, p, 0.205, 0.16, 0.35, 0.055, bevel=0.009)
        hb.box("granite_carved",  0.89, p, 0.205, 0.16, 0.35, 0.055, bevel=0.009)
    # Inlaid flagstone paving slabs
    for gx in range(4):
        for gy in range(4):
            sx_p = -0.60 + gx * 0.40
            sy_p = -0.60 + gy * 0.40
            hb.box("granite_paving", sx_p, sy_p, 0.21 + (0.005 if (gx + gy) % 2 == 0 else -0.003), 0.37, 0.37, 0.036, bevel=0.006)

    # =========================================================================
    # B. BREAKOUT 01: CHAMFERED GRANITE CISTERN VAULT, IRON DOOR, SCONCE & AMMONITE BASIN!
    # =========================================================================
    Z_CIST_TOP = 0.92
    hb.chamfered_prism("granite_plinth", 0.0, 0.0, Z0, 0.62, half_w=0.60, chamf=0.14, bevel=0.014)
    hb.chamfered_prism("granite_carved", 0.0, 0.0, Z0 + 0.62, 0.08, half_w=0.65, chamf=0.15, bevel=0.012)
    hb.chamfered_prism("granite_carved", 0.0, 0.0, Z0, 0.10, half_w=0.63, chamf=0.14, bevel=0.010)

    # Front (-Y) Arched Riveted Cast-Iron Inspection Door + Radiating Stone Voussoirs + Pressure Gauge!
    dy = -0.60
    hb.box("void_dark",   -0.08, dy - 0.005, Z0 + 0.27, 0.34, 0.05, 0.50, bevel=0.0)
    hb.box("iron_forged", -0.08, dy - 0.02,  Z0 + 0.24, 0.30, 0.04, 0.44, bevel=0.006)
    hb.cyl("iron_forged", -0.08, dy - 0.02,  Z0 + 0.44, 0.15, 0.15, 0.04, segs=12, rot=(math.pi * 0.5, 0, 0))
    for sz_d in (Z0 + 0.16, Z0 + 0.34):
        hb.box("bronze_aged", -0.08, dy - 0.045, sz_d, 0.28, 0.016, 0.030, bevel=0.003)
    hb.sphere("brass_bright", 0.02, dy - 0.055, Z0 + 0.28, 0.022, segs=6, rings=5)
    for k in range(7):
        a = math.pi * (k + 0.5) / 7.0
        hb.box("granite_carved", -0.08 + math.cos(a) * 0.19, dy - 0.03, Z0 + 0.44 + math.sin(a) * 0.19,
               0.075, 0.085, 0.068, rot=(0, a - math.pi * 0.5, 0), bevel=0.006)
    # Brass Pressure Dial Gauge right beside the door!
    hb.cyl("brass_aged", 0.26, dy - 0.03, Z0 + 0.36, 0.072, 0.072, 0.045, segs=12, rot=(math.pi * 0.5, 0, 0))
    hb.cyl("dial_face",  0.26, dy - 0.052, Z0 + 0.36, 0.052, 0.052, 0.012, segs=12, rot=(math.pi * 0.5, 0, 0))
    hb.box("iron_forged", 0.27, dy - 0.060, Z0 + 0.37, 0.042, 0.008, 0.010, rot=(0, 0.55, 0), bevel=0.001)

    # Warm Glowing Victorian Wall Sconce mounted on the front-right chamfered face!
    sx_l, sy_l = 0.56, -0.56
    hb.box("iron_forged", sx_l, sy_l, Z0 + 0.44, 0.06, 0.06, 0.10, rot=(0, 0, math.pi * 0.25), bevel=0.006)
    lx_l, ly_l = sx_l + 0.07, sy_l - 0.07
    hb.strut("iron_forged", (sx_l, sy_l, Z0 + 0.46), (lx_l, ly_l, Z0 + 0.46), radius=0.014)
    hb.cyl("lantern_glow", lx_l, ly_l, Z0 + 0.39, 0.042, 0.052, 0.11, segs=6)
    hb.cyl("verdigris_copper", lx_l, ly_l, Z0 + 0.47, 0.072, 0.016, 0.055, segs=6)
    hb.cyl("iron_forged", lx_l, ly_l, Z0 + 0.32, 0.036, 0.048, 0.022, segs=6)

    # Right Wall (+X): SCULPTED AMMONITE-SHELL OVERFLOW SPOUT & SEMICIRCULAR WET STONE CATCH BASIN!
    bx_a, by_a = 0.62, 0.02
    # Coiled carved stone/bronze ammonite relief plaque on +X cistern wall
    a_pts = []
    for k in range(28):
        t = k / 27.0
        ang = t * math.pi * 4.2
        r = 0.014 + 0.088 * (t ** 1.15)
        a_pts.append((bx_a + 0.015, by_a + math.cos(ang) * r, Z0 + 0.44 + math.sin(ang) * r))
    hb.tube("bronze_aged", a_pts, radius=lambda t: 0.014 + 0.020 * t, segs=6)
    hb.cyl("bronze_aged", bx_a + 0.05, by_a, Z0 + 0.41, 0.038, 0.030, 0.10, segs=8, rot=(0, math.pi * 0.5, 0))
    # Shimmering curved overflow water jet pouring down into semicircular stone catch basin!
    hb.tube("water_stream", hb.catmull_open([
        (bx_a + 0.09, by_a, Z0 + 0.40),
        (bx_a + 0.16, by_a, Z0 + 0.34),
        (bx_a + 0.19, by_a, Z0 + 0.16),
    ], 4), radius=0.022, segs=8)
    # Semicircular carved stone catch basin resting on plinth!
    hb.cyl("granite_carved", bx_a + 0.14, by_a, Z0 + 0.09, 0.20, 0.24, 0.18, segs=16)
    hb.cyl("basin_water",    bx_a + 0.14, by_a, Z0 + 0.175, 0.18, 0.18, 0.025, segs=14)
    hb.sphere("water_stream", bx_a + 0.19, by_a, Z0 + 0.19, 0.048, sx=1.2, sy=1.2, sz=0.35, segs=8, rings=5)

    # =========================================================================
    # C. BREAKOUT 03: 4 BATTERED GRANITE PIERS, IRON X-BRACES, BRONZE TENTACLE BRACKETS & COPPER STANDPIPE!
    # =========================================================================
    Z_DECK = 1.72
    pier_corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    pier_tops = []
    pier_bots = []
    for sx_p, sy_p in pier_corners:
        p_bot = Vector((sx_p * 0.42, sy_p * 0.42, Z_CIST_TOP))
        p_top = Vector((sx_p * 0.35, sy_p * 0.35, Z_DECK))
        pier_bots.append(p_bot)
        pier_tops.append(p_top)
        # Battered granite pier + stone foot plinth + stone capital block!
        hb.box("granite_carved", p_bot.x, p_bot.y, Z_CIST_TOP + 0.05, 0.22, 0.22, 0.10, bevel=0.010)
        hb.strut("granite_plinth", p_bot, p_top, radius=0.092, segs=4)  # square stone pier
        hb.box("granite_carved", p_top.x, p_top.y, Z_DECK - 0.04, 0.21, 0.21, 0.09, bevel=0.010)
        # Subtle sculpted bronze tentacle-scroll corbel bracket flaring outward beneath catwalk!
        ang = math.atan2(sy_p, sx_p)
        ca, sa = math.cos(ang), math.sin(ang)
        hb.tube("bronze_aged", hb.catmull_open([
            (p_top.x + ca * 0.06, p_top.y + sa * 0.06, Z_DECK - 0.24),
            (p_top.x + ca * 0.18, p_top.y + sa * 0.18, Z_DECK - 0.14),
            (p_top.x + ca * 0.22, p_top.y + sa * 0.22, Z_DECK - 0.02),
            (p_top.x + ca * 0.12, p_top.y + sa * 0.12, Z_DECK - 0.06),
        ], 4), radius=lambda t: 0.024 * (1.0 - 0.42 * t), segs=6)

    # Forged-Iron Diagonal X-Bracing between all 4 battered piers!
    for i in range(4):
        ni = (i + 1) % 4
        hb.strut("iron_forged", pier_bots[i] + Vector((0, 0, 0.12)), pier_tops[ni] - Vector((0, 0, 0.12)), radius=0.020, segs=6)
        hb.strut("iron_forged", pier_bots[ni] + Vector((0, 0, 0.12)), pier_tops[i] - Vector((0, 0, 0.12)), radius=0.020, segs=6)
        hb.strut("iron_forged", pier_bots[i].lerp(pier_tops[i], 0.5), pier_bots[ni].lerp(pier_tops[ni], 0.5), radius=0.022, segs=6)

    # BREAKOUT 03 HERO: Thick Curved Verdigris-Copper & Brass Main Standpipe + Spoked Brass Hand-Wheel Valve!
    sp_pts = hb.catmull_open([
        (0.0,   0.0,  Z_DECK + 0.04),
        (-0.08, -0.14, Z_DECK - 0.16),
        (-0.18, -0.26, Z_CIST_TOP + 0.44),
        (-0.18, -0.26, Z_CIST_TOP + 0.02),
    ], subdiv=5)
    hb.tube("copper_pipe", sp_pts, radius=0.072, segs=12)
    hb.cyl("brass_aged", -0.18, -0.26, Z_CIST_TOP + 0.08, 0.105, 0.105, 0.055, segs=12)
    hb.cyl("brass_aged", -0.18, -0.26, Z_CIST_TOP + 0.36, 0.098, 0.098, 0.045, segs=12)
    # Prominent Tarnished-Brass Spoked Shutoff Valve Wheel protruding front-left (-Y)!
    vx, vy, vz = -0.18, -0.40, Z_CIST_TOP + 0.24
    hb.strut("iron_forged", (-0.18, -0.26, vz), (vx, vy, vz), radius=0.018)
    vw_pts = [(vx + math.cos(2 * math.pi * k / 14) * 0.11, vy, vz + math.sin(2 * math.pi * k / 14) * 0.11) for k in range(14)]
    hb.tube("brass_bright", vw_pts, radius=0.017, segs=6, closed=True)
    for k in range(4):
        a = k * math.pi * 0.5
        hb.strut("brass_aged", (vx, vy, vz), (vx + math.cos(a) * 0.11, vy, vz + math.sin(a) * 0.11), radius=0.011, segs=5)
    hb.sphere("brass_bright", vx, vy, vz, 0.025, segs=6, rings=5)

    # =========================================================================
    # D. BREAKOUT 02: CATWALK RAILING, RIVETED VERDIGRIS WATER DRUM, LADDER & CONICAL ROOF!
    # =========================================================================
    # Perimeter Forged-Iron Maintenance Catwalk Deck & Handrail (Z = 1.72..2.02)
    hb.chamfered_prism("iron_forged", 0.0, 0.0, Z_DECK, 0.055, half_w=0.62, chamf=0.18, bevel=0.006)
    s_r, c_r = 0.60, 0.60 - 0.18
    rail_ring = [(-c_r, -s_r), (c_r, -s_r), (s_r, -c_r), (s_r, c_r), (c_r, s_r), (-c_r, s_r), (-s_r, c_r), (-s_r, -c_r)]
    for z_rl in (Z_DECK + 0.16, Z_DECK + 0.30):
        hb.tube("iron_forged", [(x, y, z_rl) for x, y in rail_ring], radius=0.014, segs=6, closed=True)
    for x, y in rail_ring:
        hb.strut("iron_forged", (x, y, Z_DECK + 0.04), (x, y, Z_DECK + 0.31), radius=0.015, segs=6)
    for i in range(8):
        p0, p1 = rail_ring[i], rail_ring[(i + 1) % 8]
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        hb.strut("iron_forged", (mx, my, Z_DECK + 0.04), (mx, my, Z_DECK + 0.30), radius=0.010, segs=5)

    # Riveted Oxidized-Verdigris Copper Cylindrical Water Drum banded with 3 Tarnished-Brass Hoops!
    Z_TANK_BOT = Z_DECK + 0.04
    Z_TANK_TOP = Z_TANK_BOT + 0.72  # 2.48
    R_TANK = 0.45
    hb.cyl("verdigris_copper", 0.0, 0.0, 0.5 * (Z_TANK_BOT + Z_TANK_TOP), R_TANK, R_TANK, 0.72, segs=24)
    # 3 Heavy Tarnished-Brass Compression Bands + Vertical Rivet Plate Seams!
    for zb_t in (Z_TANK_BOT + 0.08, Z_TANK_BOT + 0.36, Z_TANK_TOP - 0.08):
        hb.cyl("brass_aged", 0.0, 0.0, zb_t, R_TANK + 0.022, R_TANK + 0.022, 0.042, segs=24)
    for k in range(8):
        a = 2 * math.pi * k / 8.0
        hb.strut("bronze_aged", (math.cos(a) * R_TANK, math.sin(a) * R_TANK, Z_TANK_BOT),
                 (math.cos(a) * R_TANK, math.sin(a) * R_TANK, Z_TANK_TOP), radius=0.012, segs=5)

    # Vertical Riveted Forged-Iron Access Ladder climbing up right-front flank (Z_CIST_TOP -> Z_TANK_TOP)!
    lx_a, ly_a = 0.54, -0.22
    for dy_l in (-0.09, 0.09):
        hb.strut("iron_forged", (lx_a, ly_a + dy_l, Z_CIST_TOP), (lx_a, ly_a + dy_l, Z_TANK_TOP + 0.08), radius=0.014, segs=6)
    for ri in range(10):
        zr = Z_CIST_TOP + 0.14 + ri * 0.15
        hb.strut("iron_forged", (lx_a, ly_a - 0.09, zr), (lx_a, ly_a + 0.09, zr), radius=0.010, segs=5)

    # Conical Standing-Seam Verdigris-Copper Roof + Bronze Ribs + Brass Spire Lightning Finial!
    Z_APEX = Z_TANK_TOP + 0.44  # 2.92
    hb.cyl("verdigris_copper", 0.0, 0.0, Z_TANK_TOP + 0.22, R_TANK + 0.09, 0.03, 0.44, segs=24)
    hb.cyl("bronze_aged", 0.0, 0.0, Z_TANK_TOP + 0.01, R_TANK + 0.095, R_TANK + 0.095, 0.032, segs=24)
    for k in range(12):
        a = 2 * math.pi * k / 12.0
        hb.strut("bronze_aged", (math.cos(a) * (R_TANK + 0.09), math.sin(a) * (R_TANK + 0.09), Z_TANK_TOP + 0.01),
                 (0.0, 0.0, Z_APEX + 0.01), radius=0.012, segs=5)
    hb.cyl("brass_aged",   0.0, 0.0, Z_APEX + 0.05, 0.085, 0.045, 0.10, segs=12)
    hb.sphere("brass_bright", 0.0, 0.0, Z_APEX + 0.12, 0.052, segs=10, rings=7)
    hb.cyl("brass_bright", 0.0, 0.0, Z_APEX + 0.26, 0.022, 0.005, 0.24, segs=8)

    # Materialize base mesh FIRST so BVHTree weathering snaps directly to granite cistern & plinth!
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    mesh = bpy.data.meshes.new("Water_Hero_Mesh")
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Water_Hero", mesh)
    bpy.context.collection.objects.link(obj)

    # =========================================================================
    # E. UNIFIED WEATHERING: CREEPING COASTAL IVY, STONE CRACKS, MOSS & FERNS!
    # =========================================================================
    dec = WeatheringDecorator(obj, mats)
    for pts_v, nh, sc_v, sd_v in (
        ([( 0.56, -0.45, 0.24), ( 0.60, -0.25, 0.58), ( 0.60, 0.15, 0.85)], ( 1, -0.3, 0.2), 0.78, 501),
        ([(-0.58, -0.38, 0.24), (-0.60,  0.05, 0.55), (-0.56, 0.42, 0.82)], (-1,  0.0, 0.2), 0.75, 502),
        ([(-0.42,  0.60, 0.24), ( 0.05,  0.60, 0.62), ( 0.45, 0.58, 0.86)], ( 0,  1.0, 0.2), 0.75, 503),
        ([(-0.88, -0.65, 0.05), (-0.45, -0.89, 0.14), ( 0.15, -0.89, 0.20)], (0, -1.0, 0.2), 0.70, 504),
    ):
        dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

    for pa_c, pb_c, nh_c, w_c, sd_c in (
        ((-0.65, -0.90, 0.18), (-0.25, -0.90, 0.05), ( 0, -1, 0), 0.011, 521),
        (( 0.90, -0.48, 0.18), ( 0.90,  0.22, 0.06), ( 1,  0, 0), 0.011, 522),
        ((-0.52, -0.52, 0.78), (-0.52, -0.18, 0.34), (-1,  0, 0), 0.010, 523),
    ):
        dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

    for mp_pt, mr, mnh, msd in (
        (( 0.74, -0.74, 0.22), 0.11, (0, 0, 1), 531),
        ((-0.74, -0.74, 0.22), 0.11, (0, 0, 1), 532),
        (( 0.74,  0.74, 0.22), 0.11, (0, 0, 1), 533),
        ((-0.74,  0.74, 0.22), 0.11, (0, 0, 1), 534),
    ):
        dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

    for fx_f, fy_f, fsc, fsd in (
        ( 0.78, -0.76, 0.65, 541),
        (-0.78,  0.76, 0.65, 542),
        ( 0.78,  0.76, 0.62, 543),
    ):
        dec.fern_tuft(fx_f, fy_f, cz=Z0, scale=fsc, seed=fsd)
    dec.commit()

    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Beauty Renders & Single-Mesh .babylon Export
# ---------------------------------------------------------------------------
def bake_and_export_water(obj, mats, tex_size=2048):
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
    it = bpy.data.images.new("Wat2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Wat512AO", ao_size,  ao_size,  alpha=False, float_buffer=True)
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

    pa = sw(alb, "water-albedo.webp",   90, half=False)
    pn = sw(nrm, "water-normal.webp",   92, half=False)
    ps = sw(spc, "water-spec.webp",     86, half=True)
    pe = sw(emi, "water-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Water_Baked_2K_PBR")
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
            "name": "water_baked_hero", "id": "water_baked_hero", "uniqueId": 7201,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("water-albedo.webp"),
            "bumpTexture": ts("water-normal.webp", 0.90),
            "specularTexture": ts("water-spec.webp"),
            "emissiveTexture": ts("water-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "water_hero_baked", "id": "water_hero_baked", "uniqueId": 7202, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "water_baked_hero", "materialUniqueId": 7201,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "water.babylon"), 'w', encoding='utf-8') as f:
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
    cd.ortho_scale = 3.85
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.45))
    cp = ic + Vector((4.5, -5.2, 3.6)).normalized() * 11.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-water.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 42
    co.location = Vector((3.2, -3.7, 2.75))
    co.rotation_euler = (Vector((0.0, 0.0, 1.38)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "water_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((1.7, -2.5, 1.45))
    co.rotation_euler = (Vector((0.15, -0.1, 0.85)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "water_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "water.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[WATER v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_water(mats)
    bake_and_export_water(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
