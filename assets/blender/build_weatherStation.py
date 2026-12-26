"""Hero Sector IV Building 6/8: 'Метеостанция' (weatherStation -> weather-station.babylon, 2x2 tiles, v2 — Pure Neon AAA 2K PBR)
Coastal Meteorological Observatory & Barometer Tower — Exact 1:1 Match to assets/concepts/weatherStation-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Coastal Noir + subtle maritime-Lovecraftian craft:
- A. Weathered 2x2 granite ashlar plinth (X, Y in [-1.92, +1.92], Z=0..0.34) with recessed wide front granite
     entry steps, flagstone courtyard paving & forged wrought-iron safety fence around the instrument terrace
- B. Two-Story Coastal Observatory Tower (rear-left): lower rusticated granite masonry story banded by a carved
     Ammonite / Wave-Scroll stone frieze (Breakout 03), cantilevered stone-corbelled observation balcony with
     wrought-iron railing, brick-and-granite upper observatory drum, and a ribbed Oxidized Verdigris-Copper
     Observatory Dome with bronze meridian ribs & recessed arched sliding telescope shutter (Breakout 01)
- C. Breakout 02 Illuminated Brass Wall-Mounted Barometer Dial (glowing warm backlit dial, tick marks & pointer needle)
     + Cream Wooden Louvered Stevenson Screen Box on braced legs, Flared Copper Rain Gauge & Courtyard Instrument Tripods
- D. Attached Aged-Brick Barometry Laboratory Wing (front-right): granite quoins, stepped granite gable rake,
     standing-seam verdigris copper pitched roof, stone rear chimney, arched timber-and-iron doorway with radiating
     voussoirs & twin warm wall sconces, glowing arched mullioned windows & slender copper lightning arrestor spire
- E. Breakout 01 Tall Tapered Steel Lattice Meteorological Mast rising behind the roof ridge with cross-bracing,
     sensor cabinet, brass N/E/S/W compass arms, stylized sea-serpent/arrow weathervane & 3-cup brass anemometer
- F. Unified BVHTree 3D Weathering: creeping green coastal ivy vines, stone cracks, moss pads & fern tufts
- 2K Cycles procedural PBR bake (weather-station-{albedo,normal,spec,emissive}.webp) -> 1 draw call weather-station.babylon + icon-weatherStation.png
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler, Matrix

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

    # Weathered coastal granite plinth, tower ashlar, paving & carved trim
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.118, 0.114, 0.098), (0.248, 0.238, 0.206), (0.372, 0.356, 0.312), True,  0.86, 0.54),
        ("granite_paving", (0.112, 0.108, 0.094), (0.232, 0.222, 0.194), (0.354, 0.338, 0.298), False, 0.84, 0.44),
        ("granite_carved", (0.152, 0.144, 0.126), (0.304, 0.290, 0.254), (0.448, 0.428, 0.378), False, 0.78, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=9.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.2
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.28, 0.28, 0.28)), (0.025, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.65
        links.new(rp.outputs['Color'], mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.04, (0.22, 0.35, 0.17)), (0.34, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.64
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # Aged Coastal Brick (Lab Wing & Upper Observatory Drum)
    m, nt, nodes, links, bsdf, tc = make_base("brick_aged")
    sep_b = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep_b.inputs['Vector'])
    add_xy = nodes.new('ShaderNodeMath')
    add_xy.operation = 'ADD'
    links.new(sep_b.outputs['X'], add_xy.inputs[0])
    links.new(sep_b.outputs['Y'], add_xy.inputs[1])
    comb = nodes.new('ShaderNodeCombineXYZ')
    links.new(add_xy.outputs['Value'], comb.inputs['X'])
    links.new(sep_b.outputs['Z'], comb.inputs['Y'])
    brk = nodes.new('ShaderNodeTexBrick')
    brk.offset = 0.5
    brk.inputs['Scale'].default_value = 6.2
    brk.inputs['Mortar Size'].default_value = 0.022
    brk.inputs['Mortar Smooth'].default_value = 0.25
    brk.inputs['Brick Width'].default_value = 0.55
    brk.inputs['Row Height'].default_value = 0.24
    brk.inputs['Color1'].default_value = (0.210, 0.090, 0.056, 1.0)
    brk.inputs['Color2'].default_value = (0.116, 0.052, 0.036, 1.0)
    brk.inputs['Mortar'].default_value = (0.178, 0.168, 0.148, 1.0)
    links.new(comb.outputs['Vector'], brk.inputs['Vector'])
    ng = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=8.0, rough=0.72, dist=0.32)
    gr = add_ramp(nodes, links, ng.outputs['Fac'], [(0.18, (0.58, 0.54, 0.50)), (0.55, (0.94, 0.90, 0.86)), (0.88, (1.12, 1.08, 1.02))])
    mb_c, mbf, mba, mbb, mbo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
    mbf.default_value = 0.82
    links.new(brk.outputs['Color'], mba)
    links.new(gr.outputs['Color'], mbb)
    links.new(mbo, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    add_bump(nodes, links, brk.outputs['Fac'], bsdf, strength=0.48, dist=0.014)

    # Oxidized Verdigris Copper (Observatory Dome & Lab Roof)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 3.4, detail=9.0, rough=0.68, dist=0.35)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=6.0, rough=0.72)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.36
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.18, (0.044, 0.124, 0.106)),
        (0.48, (0.116, 0.268, 0.226)),
        (0.76, (0.200, 0.382, 0.318)),
        (0.92, (0.262, 0.445, 0.368)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.38
    add_bump(nodes, links, mco, bsdf, strength=0.28, dist=0.012)

    # Cream Painted Louvered Wood (Stevenson Screen Box) & Weathered Dark Timber (Door & Stand)
    for wname, c0, c1, rough in (
        ("wood_cream", (0.485, 0.460, 0.405), (0.720, 0.692, 0.625), 0.72),
        ("wood_dark",  (0.068, 0.042, 0.024), (0.155, 0.102, 0.058), 0.76),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        nw = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.20)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.26, dist=0.010)

    # Metals (Forged Iron, Steel Mast, Aged Bronze, Tarnished Brass, Bright Brass, Copper)
    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.036, 0.040, 0.046), (0.108, 0.114, 0.124), 0.84, 0.48, 0.34),
        ("steel_mast",   (0.115, 0.128, 0.138), (0.245, 0.268, 0.285), 0.82, 0.40, 0.26),
        ("bronze_aged",  (0.146, 0.096, 0.048), (0.342, 0.232, 0.120), 0.84, 0.34, 0.28),
        ("brass_aged",   (0.248, 0.180, 0.068), (0.542, 0.408, 0.168), 0.88, 0.26, 0.20),
        ("brass_bright", (0.390, 0.295, 0.118), (0.775, 0.608, 0.270), 0.90, 0.20, 0.14),
        ("copper_aged",  (0.245, 0.115, 0.052), (0.520, 0.258, 0.118), 0.86, 0.30, 0.24),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Glass Orb for Sunshine Recorder
    m, nt, nodes, links, bsdf, tc = make_base("crystal_orb")
    bsdf.inputs['Base Color'].default_value = (0.58, 0.78, 0.86, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.08
    bsdf.inputs['Metallic'].default_value = 0.20

    # Weathering Foliage Materials (wf_*)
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

    # Warm Honey-Amber Windows, Sconces & Illuminated Barometer Dial
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.64, 0.20, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.58, 0.16, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    m, nt, nodes, links, bsdf, tc = make_base("barometer_glow")
    bsdf.inputs['Base Color'].default_value = (0.98, 0.80, 0.42, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.72, 0.28, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.4

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Meteorological Observatory Builder
# ---------------------------------------------------------------------------
class WeatherBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.cur_part = 0
        self.part_layer = self.bm.faces.layers.int.new("anim_part")

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
                nf[self.part_layer] = self.cur_part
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1, sy=1, sz=1, segs=16, rings=12, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def dome_hemi(self, mk, cx, cy, cz, rad, segs=24, rings=12):
        """Clean hemispherical dome (upper half of UV sphere) with closed bottom."""
        b2 = bmesh.new()
        ring_verts = []
        for ir in range(rings):
            phi = (math.pi * 0.5) * (ir / float(rings))
            r_ring = rad * math.cos(phi)
            z_ring = cz + rad * math.sin(phi)
            ring_verts.append([b2.verts.new((cx + math.cos(2 * math.pi * k / segs) * r_ring,
                                             cy + math.sin(2 * math.pi * k / segs) * r_ring,
                                             z_ring)) for k in range(segs)])
        top_v = b2.verts.new((cx, cy, cz + rad))
        for ir in range(rings - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((ring_verts[ir][k], ring_verts[ir][nk], ring_verts[ir + 1][nk], ring_verts[ir + 1][k]))
        for k in range(segs):
            nk = (k + 1) % segs
            b2.faces.new((ring_verts[-1][k], ring_verts[-1][nk], top_v))
        b2.faces.new(tuple(reversed(ring_verts[0])))
        self._add(b2, mk, smooth=True)

    def strut(self, mk, p0, p1, radius=0.024, segs=7):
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

    def wall_sconce(self, wx, wy, wz, normal_dir=(0, -1)):
        nx, ny = normal_dir
        self.box("iron_forged", wx, wy, wz, 0.075, 0.075, 0.13, bevel=0.008)
        lx, ly = wx + nx * 0.14, wy + ny * 0.14
        self.strut("iron_forged", (wx, wy, wz + 0.03), (lx, ly, wz + 0.03), radius=0.013, segs=6)
        self.cyl("verdigris_copper", lx, ly, wz + 0.055, 0.080, 0.018, 0.070, segs=6, smooth=False)
        self.cyl("lantern_glow", lx, ly, wz - 0.032, 0.046, 0.062, 0.115, segs=6, smooth=False)
        self.cyl("iron_forged", lx, ly, wz - 0.095, 0.022, 0.048, 0.032, segs=6, smooth=False)

    def ammonite_frieze_band(self, x0, x1, y_face, z_mid, normal_sign=-1.0):
        """Breakout 03: Carved stone wave-scroll & ammonite spiral relief along tower frieze (NO eyes!)."""
        span = x1 - x0
        n_spirals = max(2, int(span / 0.42))
        for i in range(n_spirals):
            cx = x0 + (i + 0.5) * (span / n_spirals)
            pts = []
            for k in range(18):
                t = k / 17.0
                ang = t * 2.35 * math.pi
                r = 0.02 + 0.068 * t
                pts.append((cx + math.cos(ang) * r, y_face + normal_sign * (0.018 + 0.014 * t), z_mid + math.sin(ang) * r))
            self.tube("granite_carved", pts, radius=0.018, segs=6)
            if i < n_spirals - 1:
                cx_next = x0 + (i + 1.5) * (span / n_spirals)
                wave = [(cx + 0.08 + (cx_next - cx - 0.16) * (k / 8.0),
                         y_face + normal_sign * 0.022,
                         z_mid + math.sin(math.pi * 2.0 * (k / 8.0)) * 0.035) for k in range(9)]
                self.tube("granite_carved", wave, radius=0.015, segs=5)

    def arched_window(self, wx, wy, wz_bot, w=0.42, h=0.76, face='X+'):
        arch_r = w * 0.5
        rect_h = h - arch_r
        z_spring = wz_bot + rect_h
        if face in ('X+', 'X-'):
            s = 1.0 if face == 'X+' else -1.0
            self.box("granite_carved", wx + s * 0.045, wy, wz_bot - 0.04, 0.14, w + 0.14, 0.075, bevel=0.008)
            for dy in (-w * 0.5 - 0.04, w * 0.5 + 0.04):
                self.box("granite_carved", wx + s * 0.028, wy + dy, wz_bot + rect_h * 0.5, 0.10, 0.08, rect_h, bevel=0.008)
            for i in range(7):
                a = math.pi * (i + 0.5) / 7.0
                self.box("granite_carved", wx + s * 0.032, wy + math.cos(a) * (arch_r + 0.048),
                         z_spring + math.sin(a) * (arch_r + 0.048), 0.10, 0.075, 0.10,
                         rot=(a - math.pi * 0.5, 0, 0), bevel=0.007)
            self.box("lantern_glow", wx + s * 0.006, wy, wz_bot + rect_h * 0.5, 0.035, w - 0.03, rect_h, bevel=0.0)
            self.cyl("lantern_glow", wx + s * 0.006, wy, z_spring, arch_r - 0.015, arch_r - 0.015, 0.035,
                     segs=14, rot=(0, math.pi * 0.5, 0), smooth=False)
            self.box("iron_forged", wx + s * 0.028, wy, wz_bot + (h - 0.04) * 0.5, 0.022, 0.022, h - 0.05, bevel=0.003)
            for dz in (0.24, rect_h):
                self.box("iron_forged", wx + s * 0.028, wy, wz_bot + dz, 0.022, w - 0.02, 0.022, bevel=0.003)
        else:
            s = 1.0 if face == 'Y+' else -1.0
            self.box("granite_carved", wx, wy + s * 0.045, wz_bot - 0.04, w + 0.14, 0.14, 0.075, bevel=0.008)
            for dx in (-w * 0.5 - 0.04, w * 0.5 + 0.04):
                self.box("granite_carved", wx + dx, wy + s * 0.028, wz_bot + rect_h * 0.5, 0.08, 0.10, rect_h, bevel=0.008)
            for i in range(7):
                a = math.pi * (i + 0.5) / 7.0
                self.box("granite_carved", wx + math.cos(a) * (arch_r + 0.048), wy + s * 0.032,
                         z_spring + math.sin(a) * (arch_r + 0.048), 0.075, 0.10, 0.10,
                         rot=(0, math.pi * 0.5 - a, 0), bevel=0.007)
            self.box("lantern_glow", wx, wy + s * 0.006, wz_bot + rect_h * 0.5, w - 0.03, 0.035, rect_h, bevel=0.0)
            self.cyl("lantern_glow", wx, wy + s * 0.006, z_spring, arch_r - 0.015, arch_r - 0.015, 0.035,
                     segs=14, rot=(math.pi * 0.5, 0, 0), smooth=False)
            self.box("iron_forged", wx, wy + s * 0.028, wz_bot + (h - 0.04) * 0.5, 0.022, 0.022, h - 0.05, bevel=0.003)
            for dz in (0.24, rect_h):
                self.box("iron_forged", wx, wy + s * 0.028, wz_bot + dz, w - 0.02, 0.022, 0.022, bevel=0.003)

    # ------------------------------------------------------------------
    # Build Complete Coastal Meteorological Observatory (2x2 Tiles)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(406)
        Z0 = 0.38

        # === A. 2x2 WEATHERED GRANITE PLINTH WITH RECESSED FRONT ENTRY STAIRS ===
        # Main rear & left slab + front-right flank around stair cutout (cutout at X in [0.16, 1.04], Y in [-1.92, -1.36])
        self.box("granite_plinth", -0.88,  0.00, Z0 * 0.5, 2.08, 3.84, Z0, bevel=0.014)
        self.box("granite_plinth",  1.04,  0.28, Z0 * 0.5, 1.76, 3.28, Z0, bevel=0.014)
        self.box("granite_plinth",  1.48, -1.64, Z0 * 0.5, 0.88, 0.56, Z0, bevel=0.014)
        # Wide recessed 4-step granite entry stair leading up into the courtyard!
        st_cx = 0.60
        for ist in range(4):
            sz_step = (ist + 1) * (Z0 / 4.0)
            sy_step = -1.86 + ist * 0.145
            self.box("granite_carved", st_cx, sy_step, sz_step * 0.5, 0.88, 0.16, sz_step, bevel=0.008)
        # Flanking low granite stair cheek-walls
        for sx_c in (0.12, 1.08):
            self.box("granite_carved", sx_c, -1.62, Z0 * 0.5 + 0.08, 0.14, 0.62, Z0 + 0.16, bevel=0.012)

        # Rusticated perimeter granite ashlar & coping stones around all 4 edges (skipping stair gap!)
        for i in range(8):
            x_b = -1.68 + i * 0.48
            for y_edge in (-1.92, 1.92):
                if y_edge < 0 and 0.08 < x_b < 1.12:
                    continue
                self.box("granite_carved", x_b, y_edge, Z0 + 0.025 + rng.uniform(-0.005, 0.005), 0.44, 0.15, 0.068, bevel=0.010)
                self.box("granite_plinth", x_b, y_edge * 0.992, Z0 * 0.5, 0.45, 0.08, Z0 - 0.10, bevel=0.010)
        for j in range(7):
            y_b = -1.44 + j * 0.48
            for x_edge in (-1.92, 1.92):
                self.box("granite_carved", x_edge, y_b, Z0 + 0.025 + rng.uniform(-0.005, 0.005), 0.15, 0.44, 0.068, bevel=0.010)
                self.box("granite_plinth", x_edge * 0.992, y_b, Z0 * 0.5, 0.08, 0.45, Z0 - 0.10, bevel=0.010)

        # Courtyard flagstone paving tiles
        for ix in range(7):
            for iy in range(7):
                fx = -1.56 + ix * 0.52
                fy = -1.56 + iy * 0.52
                if 0.05 < fx < 1.15 and fy < -1.30:
                    continue
                self.box("granite_paving", fx, fy, Z0 + 0.012 + rng.uniform(-0.004, 0.004), 0.47, 0.47, 0.032, bevel=0.007)

        # Wrought-Iron Safety Fence framing the Front-Left Scientific Instrument Terrace!
        fh = 0.46
        # Left edge along X = -1.80 (Y from -1.80 to +0.55)
        for py in (-1.80, -1.20, -0.60, 0.00, 0.55):
            self.box("granite_carved", -1.80, py, Z0 + 0.09, 0.13, 0.13, 0.18, bevel=0.010)
            self.cyl("iron_forged", -1.80, py, Z0 + 0.18 + (fh - 0.12) * 0.5, 0.022, 0.022, fh - 0.12, segs=6)
            self.sphere("brass_aged", -1.80, py, Z0 + fh + 0.07, 0.028, segs=7, rings=5)
        for zr in (Z0 + 0.18, Z0 + fh + 0.04):
            self.strut("iron_forged", (-1.80, -1.80, zr), (-1.80, 0.55, zr), radius=0.016, segs=6)
        for k in range(18):
            py_p = -1.72 + k * 0.128
            self.cyl("iron_forged", -1.80, py_p, Z0 + 0.34, 0.010, 0.010, 0.34, segs=5)
        # Front edge along Y = -1.80 (X from -1.80 to +0.08, stopping cleanly at stair cheek-wall!)
        for px in (-1.20, -0.60, 0.02):
            self.box("granite_carved", px, -1.80, Z0 + 0.09, 0.13, 0.13, 0.18, bevel=0.010)
            self.cyl("iron_forged", px, -1.80, Z0 + 0.18 + (fh - 0.12) * 0.5, 0.022, 0.022, fh - 0.12, segs=6)
            self.sphere("brass_aged", px, -1.80, Z0 + fh + 0.07, 0.028, segs=7, rings=5)
        for zr in (Z0 + 0.18, Z0 + fh + 0.04):
            self.strut("iron_forged", (-1.80, -1.80, zr), (0.04, -1.80, zr), radius=0.016, segs=6)
        for k in range(14):
            px_p = -1.72 + k * 0.128
            self.cyl("iron_forged", px_p, -1.80, Z0 + 0.34, 0.010, 0.010, 0.34, segs=5)

        # === B. TWO-STORY OBSERVATORY TOWER & VERDIGRIS DOME (Rear-Left, Breakout 01 & 03!) ===
        tx, ty = -0.64, 0.62
        tw = 1.54   # square rusticated granite lower tower (X in [-1.41, +0.13], Y in [-0.15, +1.39])
        z_balc = Z0 + 1.54  # 1.92
        z_dome = z_balc + 0.78  # 2.70

        # Lower Rusticated Granite Tower Body + Base Skirt
        self.box("granite_carved", tx, ty, Z0 + 0.14, tw + 0.12, tw + 0.12, 0.28, bevel=0.014)
        self.box("granite_plinth", tx, ty, Z0 + 0.86, tw, tw, 1.24, bevel=0.012)
        # Rusticated granite corner quoins on all 4 tower corners
        for sx_q in (-1.0, 1.0):
            for sy_q in (-1.0, 1.0):
                for iz in range(5):
                    qz = Z0 + 0.36 + iz * 0.24
                    long_x = (iz % 2 == 0)
                    self.box("granite_carved", tx + sx_q * (tw * 0.5 + 0.015), ty + sy_q * (tw * 0.5 + 0.015), qz,
                             0.22 if long_x else 0.15, 0.15 if long_x else 0.22, 0.20, bevel=0.010)
        # Breakout 03: Carved Granite Frieze Band with Ammonite / Wave-Scroll Relief under Balcony!
        self.box("granite_carved", tx, ty, z_balc - 0.18, tw + 0.10, tw + 0.10, 0.22, bevel=0.010)
        self.ammonite_frieze_band(tx - tw * 0.44, tx + tw * 0.44, ty - tw * 0.5 - 0.05, z_balc - 0.18, normal_sign=-1.0)
        # Side ammonite frieze on -X face
        for k in range(3):
            fy_s = ty - 0.45 + k * 0.45
            pts = []
            for j in range(16):
                t = j / 15.0
                ang = t * 2.3 * math.pi
                r = 0.02 + 0.065 * t
                pts.append((tx - tw * 0.5 - 0.068 - 0.012 * t, fy_s + math.cos(ang) * r, z_balc - 0.18 + math.sin(ang) * r))
            self.tube("granite_carved", pts, radius=0.017, segs=6)

        # Cantilevered Observation Balcony Slab + Carved Stone Corbel Brackets + Wrought-Iron Railing!
        bw = tw + 0.42
        self.box("granite_carved", tx, ty, z_balc, bw, bw, 0.12, bevel=0.012)
        # Corbels under all 4 balcony sides
        for sgn in (-1.0, 1.0):
            for off in (-0.52, -0.18, 0.18, 0.52):
                self.box("granite_carved", tx + off, ty + sgn * (tw * 0.5 + 0.08), z_balc - 0.11, 0.10, 0.18, 0.14, bevel=0.008)
                self.box("granite_carved", tx + sgn * (tw * 0.5 + 0.08), ty + off, z_balc - 0.11, 0.18, 0.10, 0.14, bevel=0.008)
        # Balcony wrought-iron perimeter railing
        rb_h = 0.40
        rb_half = bw * 0.5 - 0.05
        balc_corners = [(tx - rb_half, ty - rb_half), (tx + rb_half, ty - rb_half),
                        (tx + rb_half, ty + rb_half), (tx - rb_half, ty + rb_half)]
        for i in range(4):
            p0, p1 = balc_corners[i], balc_corners[(i + 1) % 4]
            self.cyl("iron_forged", p0[0], p0[1], z_balc + 0.06 + rb_h * 0.5, 0.020, 0.020, rb_h, segs=6)
            self.sphere("brass_aged", p0[0], p0[1], z_balc + 0.06 + rb_h + 0.015, 0.026, segs=6, rings=5)
            for zr in (z_balc + 0.06 + rb_h, z_balc + 0.06 + rb_h * 0.48):
                self.strut("iron_forged", (p0[0], p0[1], zr), (p1[0], p1[1], zr), radius=0.014, segs=6)
            for k in range(1, 9):
                t = k / 9.0
                px = p0[0] + (p1[0] - p0[0]) * t
                py = p0[1] + (p1[1] - p0[1]) * t
                self.cyl("iron_forged", px, py, z_balc + 0.06 + rb_h * 0.5, 0.009, 0.009, rb_h, segs=5)

        # Upper Octagonal Brick & Granite Observatory Drum (between balcony & copper dome)
        r_drum = 0.78
        self.cyl("brick_aged", tx, ty, z_balc + 0.40, r_drum, r_drum, 0.68, segs=8, rot=(0, 0, math.pi / 8.0), smooth=False)
        # 8 Granite vertical corner pilasters & arched drum recesses around octagon
        for k in range(8):
            a = k * (math.pi / 4.0) + math.pi / 8.0
            self.box("granite_carved", tx + math.cos(a) * (r_drum - 0.02), ty + math.sin(a) * (r_drum - 0.02),
                     z_balc + 0.40, 0.14, 0.14, 0.70, rot=(0, 0, a), bevel=0.008)
            # Glowing observation slit windows on front/right drum faces
            a_face = k * (math.pi / 4.0)
            if k in (0, 5, 6, 7):
                fx_w = tx + math.cos(a_face) * (r_drum * 0.94)
                fy_w = ty + math.sin(a_face) * (r_drum * 0.94)
                self.box("lantern_glow", fx_w, fy_w, z_balc + 0.42, 0.05, 0.24, 0.34, rot=(0, 0, a_face), bevel=0.003)
                self.box("iron_forged", fx_w + math.cos(a_face) * 0.024, fy_w + math.sin(a_face) * 0.024,
                         z_balc + 0.42, 0.02, 0.26, 0.025, rot=(0, 0, a_face), bevel=0.002)
        # Heavy molded granite & brass dome-track ring cornice
        self.cyl("granite_carved", tx, ty, z_dome - 0.04, r_drum + 0.09, r_drum + 0.06, 0.14, segs=16)
        self.cyl("bronze_aged",    tx, ty, z_dome + 0.04, r_drum + 0.04, r_drum + 0.04, 0.06, segs=24)

        # Breakout 01: Ribbed Oxidized Verdigris-Copper Observatory Dome + Recessed Brass Sliding Telescope Shutter!
        r_dome = 0.74
        self.dome_hemi("verdigris_copper", tx, ty, z_dome + 0.04, r_dome, segs=28, rings=14)
        # 8 Raised oxidized-bronze meridian ribs curving cleanly over dome
        for k in range(8):
            a = k * (math.pi / 4.0) + math.pi / 8.0
            rib_pts = [(tx + math.cos(a) * (r_dome + 0.015) * math.cos(phi),
                        ty + math.sin(a) * (r_dome + 0.015) * math.cos(phi),
                        z_dome + 0.04 + (r_dome + 0.015) * math.sin(phi))
                       for phi in [math.pi * 0.5 * (j / 10.0) for j in range(11)]]
            self.tube("bronze_aged", rib_pts, radius=0.022, segs=6)
        # Prominent Arched Brass Telescope Shutter Arch spanning front-to-back across dome apex (aligned toward front-left!)
        sh_ang = -math.pi * 0.35
        ca, sa = math.cos(sh_ang), math.sin(sh_ang)
        pa_x, pa_y = -sa, ca  # perpendicular offset for twin shutter rails
        for side_s in (-0.17, 0.17):
            arch_pts = []
            for j in range(19):
                th = -math.pi * 0.46 + (math.pi * 0.92) * (j / 18.0)
                rr = r_dome + 0.038
                lx = math.sin(th) * rr
                lz = math.cos(th) * rr
                arch_pts.append((tx + ca * lx + pa_x * side_s, ty + sa * lx + pa_y * side_s, z_dome + 0.04 + lz))
            self.tube("brass_aged", arch_pts, radius=0.036, segs=8)
        # Dark recessed telescope slit cavity + brass shutter cross-slats curving inside the arch!
        slit_pts = []
        for j in range(15):
            th = -math.pi * 0.42 + (math.pi * 0.84) * (j / 14.0)
            rr = r_dome + 0.018
            slit_pts.append((tx + ca * math.sin(th) * rr, ty + sa * math.sin(th) * rr, z_dome + 0.04 + math.cos(th) * rr))
        self.tube("void_dark", slit_pts, radius=0.115, segs=8)
        for j in range(5):
            th = -math.pi * 0.36 + (math.pi * 0.72) * (j / 4.0)
            rr = r_dome + 0.045
            cx_s = tx + ca * math.sin(th) * rr
            cy_s = ty + sa * math.sin(th) * rr
            cz_s = z_dome + 0.04 + math.cos(th) * rr
            self.strut("bronze_aged", (cx_s - pa_x * 0.17, cy_s - pa_y * 0.17, cz_s),
                       (cx_s + pa_x * 0.17, cy_s + pa_y * 0.17, cz_s), radius=0.022, segs=6)
        # Small brass ventilator finial atop dome
        self.cyl("brass_bright", tx, ty, z_dome + r_dome + 0.11, 0.055, 0.018, 0.12, segs=10)

        # === BREAKOUT 02: LARGE ILLUMINATED BRASS WALL-MOUNTED BAROMETER DIAL (Front Face of Tower!) ===
        bar_x, bar_y, bar_z = tx + 0.04, ty - tw * 0.5 - 0.04, Z0 + 0.74
        bar_r = 0.34
        # Heavy flanged brass case + outer riveted ring bezel
        self.cyl("bronze_aged", bar_x, bar_y - 0.02, bar_z, bar_r + 0.06, bar_r + 0.04, 0.11, segs=24, rot=(math.pi * 0.5, 0, 0))
        bezel_pts = [(bar_x + math.cos(2 * math.pi * k / 24) * (bar_r + 0.025), bar_y - 0.075,
                      bar_z + math.sin(2 * math.pi * k / 24) * (bar_r + 0.025)) for k in range(24)]
        self.tube("brass_bright", bezel_pts, radius=0.032, segs=8, closed=True)
        # Warm glowing illuminated barometer dial face!
        self.cyl("barometer_glow", bar_x, bar_y - 0.068, bar_z, bar_r - 0.01, bar_r - 0.01, 0.02, segs=24, rot=(math.pi * 0.5, 0, 0))
        # Dark etched dial tick marks around circumference + indicator pointer needle & brass boss!
        for k in range(12):
            a = 2 * math.pi * k / 12.0
            r0 = bar_r * (0.72 if k % 3 == 0 else 0.80)
            r1 = bar_r * 0.92
            self.strut("iron_forged",
                       (bar_x + math.cos(a) * r0, bar_y - 0.082, bar_z + math.sin(a) * r0),
                       (bar_x + math.cos(a) * r1, bar_y - 0.082, bar_z + math.sin(a) * r1),
                       radius=0.010 if k % 3 == 0 else 0.007, segs=5)
        # Note: live animated 3D clock hour/minute hands & barometric pressure needle
        # are mounted dynamically in Babylon.js (building-animations.ts) right on this boss!
        self.sphere("brass_bright", bar_x, bar_y - 0.090, bar_z, 0.042, segs=8, rings=6)
        # Lower tower arched window on left (-X) flank
        self.arched_window(tx - tw * 0.5, ty - 0.06, Z0 + 0.42, w=0.40, h=0.72, face='X-')
        self.arched_window(tx, ty + tw * 0.5, Z0 + 0.42, w=0.44, h=0.76, face='Y+')

        # === C. ATTACHED AGED-BRICK BAROMETRY LABORATORY WING (Front-Right!) ===
        # Spans X in [0.04, 1.54] (center 0.79, len 1.50), Y in [-0.66, 0.92] (center 0.13, width 1.58)
        lx, ly = 0.79, 0.13
        lw_x, ld_y = 1.50, 1.58
        z_leav = Z0 + 1.18  # 1.56
        z_lrig = Z0 + 1.76  # 2.14

        self.box("granite_carved", lx, ly, Z0 + 0.12, lw_x + 0.08, ld_y + 0.08, 0.24, bevel=0.012)
        self.box("brick_aged", lx, ly, Z0 + 0.68, lw_x, ld_y, 1.00, bevel=0.008)
        # Stepped brick gable fill facing +X (tucked neatly inside granite gable rake!)
        for k in range(7):
            f0, f1 = k / 7.0, (k + 1) / 7.0
            zc = z_leav + (z_lrig - z_leav) * (0.5 * (f0 + f1)) - 0.04
            sh = (z_lrig - z_leav) / 7.0 + 0.015
            sy_g = ld_y * (1.0 - f1) * 0.90
            if sy_g > 0.08:
                self.box("brick_aged", lx, ly, zc, lw_x - 0.04, sy_g, sh, bevel=0.004)
        # Rusticated granite corner quoins on outer +X lab corners
        for cy_q in (ly - ld_y * 0.5, ly + ld_y * 0.5):
            for iz in range(5):
                qz = Z0 + 0.28 + iz * 0.22
                long_x = (iz % 2 == 0)
                self.box("granite_carved", lx + lw_x * 0.5 + 0.015, cy_q + (-0.02 if cy_q < ly else 0.02), qz,
                         0.20 if long_x else 0.13, 0.13 if long_x else 0.20, 0.18, bevel=0.010)
        # Granite eaves cornice + +X stepped granite gable rake coping
        for sy_e in (-1.0, 1.0):
            self.box("granite_carved", lx, ly + sy_e * (ld_y * 0.5 + 0.04), z_leav - 0.02, lw_x + 0.12, 0.13, 0.09, bevel=0.010)
        r_dy = ld_y * 0.5 + 0.12
        r_dz = z_lrig - z_leav + 0.05
        sl_l = math.hypot(r_dy, r_dz)
        sl_a = math.atan2(r_dz, r_dy)
        for sgn in (-1.0, 1.0):
            # +X granite gable rake
            self.box("granite_carved", lx + lw_x * 0.5 + 0.02, ly + sgn * r_dy * 0.5, z_leav + r_dz * 0.5 - 0.02,
                     0.16, sl_l + 0.06, 0.12, rot=(-sgn * sl_a, 0, 0), bevel=0.010)
            # Standing-seam verdigris copper lab roof slope
            self.box("verdigris_copper", lx, ly + sgn * r_dy * 0.5, z_leav + r_dz * 0.5 + 0.01,
                     lw_x + 0.06, sl_l + 0.04, 0.070, rot=(-sgn * sl_a, 0, 0), bevel=0.008)
            for ib in range(6):
                bx_s = lx - lw_x * 0.42 + ib * (lw_x * 0.84 / 5.0)
                self.box("bronze_aged", bx_s, ly + sgn * r_dy * 0.5, z_leav + r_dz * 0.5 + 0.036,
                         0.026, sl_l, 0.030, rot=(-sgn * sl_a, 0, 0), bevel=0.004)
        self.box("granite_carved", lx + lw_x * 0.5 + 0.02, ly, z_lrig + 0.04, 0.18, 0.22, 0.14, bevel=0.010)
        self.box("verdigris_copper", lx, ly, z_lrig + 0.035, lw_x + 0.08, 0.14, 0.07, bevel=0.008)

        # Stone Masonry Chimney at Rear-Right Lab Corner + Slender Copper Lightning Arrestor Spire!
        self.box("granite_carved", 1.38, 0.86, z_leav + 0.42, 0.34, 0.34, 0.92, bevel=0.012)
        self.box("granite_carved", 1.38, 0.86, z_leav + 0.90, 0.42, 0.42, 0.09, bevel=0.010)
        self.cyl("copper_aged", 1.38, 0.86, z_leav + 1.02, 0.08, 0.07, 0.16, segs=10)
        # Tall slender copper lightning arrestor rod mounted at rear-right gable!
        self.cyl("bronze_aged", 1.44, 0.13, z_lrig + 0.16, 0.045, 0.030, 0.24, segs=8)
        self.cyl("copper_aged", 1.44, 0.13, z_lrig + 0.72, 0.022, 0.007, 1.05, segs=8)
        self.sphere("brass_bright", 1.44, 0.13, z_lrig + 0.92, 0.042, segs=8, rings=6)

        # Arched Lab Entrance Doorway (facing -Y courtyard right above the entry stairs!)
        dx_d, dy_d = 0.62, ly - ld_y * 0.5  # (0.62, -0.66)
        dw_d, dh_d = 0.56, 0.62
        ar_d = dw_d * 0.5
        zs_d = Z0 + 0.06 + dh_d
        self.box("granite_carved", dx_d, dy_d - 0.10, Z0 + 0.03, dw_d + 0.30, 0.22, 0.06, bevel=0.008)
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", dx_d + sgn * (dw_d * 0.5 + 0.06), dy_d - 0.03, Z0 + 0.06 + dh_d * 0.5,
                     0.12, 0.14, dh_d, bevel=0.010)
        for i in range(7):
            a = math.pi * (i + 0.5) / 7.0
            is_k = (i == 3)
            self.box("granite_carved", dx_d + math.cos(a) * (ar_d + 0.065), dy_d - (0.045 if is_k else 0.032),
                     zs_d + math.sin(a) * (ar_d + 0.065), 0.11 if is_k else 0.09, 0.14, 0.14 if is_k else 0.11,
                     rot=(0, math.pi * 0.5 - a, 0), bevel=0.008)
        self.box("wood_dark", dx_d, dy_d + 0.02, Z0 + 0.06 + dh_d * 0.5, dw_d - 0.02, 0.05, dh_d, bevel=0.004)
        self.cyl("wood_dark", dx_d, dy_d + 0.02, zs_d, ar_d - 0.01, ar_d - 0.01, 0.05, segs=14, rot=(math.pi * 0.5, 0, 0), smooth=False)
        for hz in (Z0 + 0.22, Z0 + 0.52):
            self.box("iron_forged", dx_d, dy_d - 0.012, hz, dw_d - 0.06, 0.022, 0.034, bevel=0.003)
        self.sphere("brass_bright", dx_d + 0.14, dy_d - 0.028, Z0 + 0.40, 0.026, segs=7, rings=5)
        self.wall_sconce(dx_d - 0.44, dy_d - 0.01, Z0 + 0.72, normal_dir=(0, -1))
        self.wall_sconce(dx_d + 0.44, dy_d - 0.01, Z0 + 0.72, normal_dir=(0, -1))
        # Twin glowing arched laboratory windows on +X gable wall!
        self.arched_window(lx + lw_x * 0.5, ly - 0.36, Z0 + 0.34, w=0.36, h=0.68, face='X+')
        self.arched_window(lx + lw_x * 0.5, ly + 0.36, Z0 + 0.34, w=0.36, h=0.68, face='X+')

        # === D. BREAKOUT 01: TALL TAPERED STEEL LATTICE METEOROLOGICAL MAST + ANEMOMETER & WEATHERVANE! ===
        mx, my = 0.56, 0.64
        mz_bot = z_lrig - 0.24  # 1.90 anchored squarely into lab roof truss
        mz_top = 3.58
        # 4 Tapered Steel Lattice Legs + 5 Horizontal Tiers + X-Cross Bracing!
        w_bot, w_top = 0.24, 0.075
        n_tiers = 5
        for c_i in range(4):
            sx_l = -1.0 if c_i in (0, 3) else 1.0
            sy_l = -1.0 if c_i in (0, 1) else 1.0
            self.strut("steel_mast", (mx + sx_l * w_bot, my + sy_l * w_bot, mz_bot),
                       (mx + sx_l * w_top, my + sy_l * w_top, mz_top), radius=0.020, segs=6)
        for it in range(n_tiers):
            t0 = it / float(n_tiers)
            t1 = (it + 1) / float(n_tiers)
            z0_t = mz_bot + (mz_top - mz_bot) * t0
            z1_t = mz_bot + (mz_top - mz_bot) * t1
            w0_t = w_bot + (w_top - w_bot) * t0
            w1_t = w_bot + (w_top - w_bot) * t1
            c0 = [(mx - w0_t, my - w0_t, z0_t), (mx + w0_t, my - w0_t, z0_t),
                  (mx + w0_t, my + w0_t, z0_t), (mx - w0_t, my + w0_t, z0_t)]
            c1 = [(mx - w1_t, my - w1_t, z1_t), (mx + w1_t, my - w1_t, z1_t),
                  (mx + w1_t, my + w1_t, z1_t), (mx - w1_t, my + w1_t, z1_t)]
            for s in range(4):
                ns = (s + 1) % 4
                self.strut("steel_mast", c1[s], c1[ns], radius=0.013, segs=5)
                self.strut("steel_mast", c0[s], c1[ns], radius=0.010, segs=5)
                self.strut("steel_mast", c0[ns], c1[s], radius=0.010, segs=5)
        # Side barograph / telemetry box clipped halfway up lattice mast
        self.box("steel_mast", mx + 0.22, my - 0.04, mz_bot + 0.92, 0.16, 0.18, 0.22, bevel=0.008)
        self.strut("iron_forged", (mx + 0.12, my - 0.04, mz_bot + 0.92), (mx + 0.22, my - 0.04, mz_bot + 0.92), radius=0.014, segs=5)

        # Central Brass Instrument Mast Spire rising from lattice top (Z = 3.58 -> 4.30)
        self.cyl("brass_aged", mx, my, mz_top + 0.36, 0.026, 0.018, 0.76, segs=10)
        self.sphere("brass_bright", mx, my, mz_top + 0.04, 0.062, segs=10, rings=7)
        # 4-Axis Brass N/E/S/W Cardinal Cross-Arms (Z = 3.82)
        z_card = mz_top + 0.24
        self.strut("brass_aged", (mx - 0.30, my, z_card), (mx + 0.30, my, z_card), radius=0.013, segs=6)
        self.strut("brass_aged", (mx, my - 0.30, z_card), (mx, my + 0.30, z_card), radius=0.013, segs=6)
        for dx_c, dy_c in ((0.31, 0), (-0.31, 0), (0, 0.31), (0, -0.31)):
            self.sphere("brass_bright", mx + dx_c, my + dy_c, z_card, 0.032, segs=7, rings=5)
        # Stylized Brass Sea-Serpent / Arrow Weathervane (Z = 4.04) -> part 2 (live wind sway!)
        self.cur_part = 2
        z_vane = mz_top + 0.46
        vane_ang = 0.52
        vx_d, vy_d = math.cos(vane_ang), math.sin(vane_ang)
        self.strut("brass_bright", (mx - vx_d * 0.34, my - vy_d * 0.34, z_vane),
                   (mx + vx_d * 0.34, my + vy_d * 0.34, z_vane), radius=0.014, segs=6)
        self.cyl("brass_bright", mx + vx_d * 0.36, my + vy_d * 0.36, z_vane, 0.048, 0.004, 0.14,
                 segs=6, rot=(0, math.pi * 0.5, vane_ang))
        tail_pts = [(mx - vx_d * (0.14 + 0.08 * k), my - vy_d * (0.14 + 0.08 * k),
                     z_vane + math.sin(k * 1.4) * 0.055) for k in range(5)]
        self.tube("brass_aged", tail_pts, radius=lambda u: 0.036 * (1.0 - 0.4 * u), segs=6)
        # 3-Cup Rotating Brass Anemometer at Very Top Pinnacle (Z = 4.28) -> part 1 (live spin!)
        self.cur_part = 1
        z_anem = mz_top + 0.70
        self.sphere("brass_bright", mx, my, z_anem, 0.042, segs=8, rings=6)
        for k in range(3):
            a = 2 * math.pi * k / 3.0 + 0.4
            ex = mx + math.cos(a) * 0.24
            ey = my + math.sin(a) * 0.24
            self.strut("brass_aged", (mx, my, z_anem), (ex, ey, z_anem + 0.03), radius=0.011, segs=5)
            self.sphere("copper_aged", ex, ey, z_anem + 0.04, 0.068, sx=1.0, sy=0.72, sz=1.0,
                        segs=10, rings=7, rot=(0, 0, a))
            self.sphere("brass_bright", ex, ey, z_anem + 0.04, 0.052, segs=8, rings=5)
        self.cur_part = 0

        # === E. BREAKOUT 02: FRONT-LEFT SCIENTIFIC INSTRUMENT TERRACE ===
        # 1. Cream Wooden Louvered Stevenson Screen Box on Braced Stand (X = -1.36, Y = -0.78)
        sx_s, sy_s = -1.36, -0.78
        sb_h = 0.56  # stand height
        bw_s = 0.42
        # 4 splayed weathered timber/brass legs + cross-braces
        leg_b = [(-0.22, -0.22), (0.22, -0.22), (0.22, 0.22), (-0.22, 0.22)]
        leg_t = [(-0.17, -0.17), (0.17, -0.17), (0.17, 0.17), (-0.17, 0.17)]
        for i in range(4):
            self.strut("wood_dark", (sx_s + leg_b[i][0], sy_s + leg_b[i][1], Z0 + 0.02),
                       (sx_s + leg_t[i][0], sy_s + leg_t[i][1], Z0 + sb_h), radius=0.020, segs=6)
            ni = (i + 1) % 4
            self.strut("wood_dark", (sx_s + leg_b[i][0] * 0.9, sy_s + leg_b[i][1] * 0.9, Z0 + 0.16),
                       (sx_s + leg_t[ni][0] * 1.0, sy_s + leg_t[ni][1] * 1.0, Z0 + sb_h - 0.08), radius=0.012, segs=5)
        # Cream louvered Stevenson instrument housing
        box_z = Z0 + sb_h + 0.22
        self.box("wood_cream", sx_s, sy_s, box_z, bw_s, bw_s, 0.42, bevel=0.010)
        # Crisp horizontal ventilation louver slats on all 4 sides!
        for il in range(5):
            lz = Z0 + sb_h + 0.08 + il * 0.072
            self.box("wood_cream", sx_s, sy_s, lz, bw_s + 0.036, bw_s + 0.036, 0.024, bevel=0.004)
        # Double-pitched overhanging shelter roof cap
        for sgn in (-1.0, 1.0):
            self.box("wood_cream", sx_s + sgn * 0.14, sy_s, box_z + 0.25, 0.30, bw_s + 0.12, 0.036,
                     rot=(0, sgn * 0.30, 0), bevel=0.005)
        self.box("verdigris_copper", sx_s, sy_s, box_z + 0.30, 0.06, bw_s + 0.12, 0.03, bevel=0.004)

        # 2. Flared Copper & Brass Rain Gauge on Low Stone Pedestal (X = -1.32, Y = -1.42)
        rx_g, ry_g = -1.32, -1.42
        self.box("granite_carved", rx_g, ry_g, Z0 + 0.07, 0.26, 0.26, 0.14, bevel=0.010)
        self.cyl("copper_aged",  rx_g, ry_g, Z0 + 0.32, 0.092, 0.086, 0.38, segs=16)
        self.cyl("brass_aged",   rx_g, ry_g, Z0 + 0.54, 0.092, 0.138, 0.11, segs=16)
        self.cyl("void_dark",    rx_g, ry_g, Z0 + 0.59, 0.115, 0.115, 0.02, segs=16)

        # 3. Courtyard Scientific Instrument Tripods (Sunshine Recorder Glass Orb + Mini Wind Vane!)
        for tx_i, ty_i, kind_i in ((-0.74, -1.42, 'orb'), (-0.34, -1.48, 'vane')):
            for k in range(3):
                a = 2 * math.pi * k / 3.0 + 0.3
                self.strut("brass_aged", (tx_i + math.cos(a) * 0.12, ty_i + math.sin(a) * 0.12, Z0 + 0.02),
                           (tx_i, ty_i, Z0 + 0.36), radius=0.012, segs=5)
            self.cyl("brass_aged", tx_i, ty_i, Z0 + 0.44, 0.022, 0.018, 0.18, segs=8)
            if kind_i == 'orb':
                self.cyl("brass_bright", tx_i, ty_i, Z0 + 0.52, 0.068, 0.048, 0.04, segs=12)
                self.sphere("crystal_orb", tx_i, ty_i, Z0 + 0.59, 0.072, segs=12, rings=8)
            else:
                self.strut("brass_bright", (tx_i - 0.12, ty_i, Z0 + 0.54), (tx_i + 0.12, ty_i, Z0 + 0.54), radius=0.009, segs=5)
                self.sphere("copper_aged", tx_i - 0.12, ty_i, Z0 + 0.54, 0.028, segs=7, rings=5)
                self.sphere("copper_aged", tx_i + 0.12, ty_i, Z0 + 0.54, 0.028, segs=7, rings=5)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("WeatherStationMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("WeatherStation", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED 3D WEATHERING & COASTAL FOLIAGE (BVHTree Ivy, Cracks, Moss & Ferns!) ===
        Z0 = 0.38
        dec = WeatheringDecorator(obj, mats)
        for pts_v, nh, sc_v, sd_v in (
            # Creeping coastal ivy cascading over front stone stair cheek & front-left terrace wall
            ([(-0.08, -1.92, 0.42), (-0.36, -1.93, 0.28), (-0.78, -1.92, 0.14)], (0, -1, 0.2), 1.02, 601),
            ([(-1.72, -1.92, 0.40), (-1.90, -1.78, 0.24), (-1.92, -1.42, 0.10)], (-1, 0, 0.2), 1.00, 602),
            ([( 1.28, -1.92, 0.40), ( 1.62, -1.93, 0.24), ( 1.88, -1.75, 0.12)], (0, -1, 0.2), 0.96, 603),
            # Ivy climbing the granite tower corner next to the barometer & rear masonry
            ([(-1.42, -0.04, 0.42), (-1.43,  0.14, 0.88), (-1.42,  0.34, 1.38)], (-1, 0, 0.15), 0.96, 604),
            ([( 1.56,  0.52, 0.42), ( 1.57,  0.68, 0.88), ( 1.56,  0.82, 1.28)], ( 1, 0, 0.15), 0.92, 605),
        ):
            dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.55, -1.92, 0.30), (-1.12, -1.92, 0.08), ( 0, -1, 0), 0.014, 621),
            (( 1.92, -1.18, 0.30), ( 1.92, -0.72, 0.08), ( 1,  0, 0), 0.014, 622),
            ((-1.92,  0.35, 0.30), (-1.92,  0.82, 0.08), (-1,  0, 0), 0.014, 623),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

        for mp_pt, mr, mnh, msd in (
            ((-1.72, -1.72, Z0 + 0.02), 0.16, (0, 0, 1), 631),
            (( 1.72, -1.72, Z0 + 0.02), 0.16, (0, 0, 1), 632),
            (( 1.72,  1.68, Z0 + 0.02), 0.15, (0, 0, 1), 633),
            ((-1.72,  1.68, Z0 + 0.02), 0.15, (0, 0, 1), 634),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

        for fx_f, fy_f, fsc, fsd in (
            (-1.74, -1.68, 0.86, 641),
            ( 1.74, -1.68, 0.88, 642),
            ( 1.74,  1.64, 0.86, 643),
            (-1.74,  1.66, 0.84, 644),
        ):
            dec.fern_tuft(fx_f, fy_f, cz=Z0, scale=fsc, seed=fsd)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, Single-Mesh weather-station.babylon Export & Renders
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    wb = WeatherBuilder(mats)
    wb.build_all()
    obj = wb.to_object(mats)

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov = {"active_object": obj, "object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0

    tex_size = 2048
    ao_size = 512
    it = bpy.data.images.new("Wea2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Wea512AO", ao_size, ao_size, alpha=False, float_buffer=True)
    it.colorspace_settings.name = 'Non-Color'
    ia.colorspace_settings.name = 'Non-Color'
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
        sm[mk] = float(b.inputs['Metallic'].default_value)
        b.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bl = bp('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = sm[mk]

    rl = bp('ROUGHNESS')
    se = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), float(b.inputs['Emission Strength'].default_value))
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
        an.inputs['Distance'].default_value = 1.15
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

    pa = sw(alb, "weather-station-albedo.webp",   90, half=False)
    pn = sw(nrm, "weather-station-normal.webp",   92, half=False)
    ps = sw(spc, "weather-station-spec.webp",     86, half=True)
    pe = sw(emi, "weather-station-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("WeatherStation_Baked_2K_PBR")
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

    # Export static weather-station.babylon (part 0) + live weather-anemometer (1) + weather-vane (2)!
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    part_attr = me.attributes.get("anim_part")

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}

    def export_part(part_id, out_name, mesh_name, uid_base, pivot_b=(0.0, 0.0, 0.0)):
        px0, py0, pz0 = pivot_b[0], pivot_b[2], pivot_b[1]
        pl, nl, ul, il = [], [], [], []
        vm = {}
        for tri in me.loop_triangles:
            pid = int(part_attr.data[tri.polygon_index].value) if part_attr else 0
            if pid != part_id:
                continue
            vo = []
            for li in tri.loops:
                lp = me.loops[li]
                v = me.vertices[lp.vertex_index]
                wp = mw @ v.co
                px, py, pz = round(float(wp.x) - px0, 4), round(float(wp.z) - py0, 4), round(float(wp.y) - pz0, 4)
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
        bd = {
            "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
            "materials": [{
                "name": f"{mesh_name}_mat", "id": f"{mesh_name}_mat", "uniqueId": uid_base,
                "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
                "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
                "invertNormalMapX": False, "invertNormalMapY": False,
                "diffuseTexture": ts("weather-station-albedo.webp"),
                "bumpTexture": ts("weather-station-normal.webp", 0.90),
                "specularTexture": ts("weather-station-spec.webp"),
                "emissiveTexture": ts("weather-station-emissive.webp", 1.0),
            }],
            "meshes": [{
                "name": mesh_name, "id": mesh_name, "uniqueId": uid_base + 1, "type": "Mesh",
                "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
                "isEnabled": True, "isVisible": True, "pickable": (part_id == 0), "receiveShadows": True, "visibility": 1,
                "materialId": f"{mesh_name}_mat", "materialUniqueId": uid_base,
                "positions": pl, "normals": nl, "uvs": ul, "indices": il,
                "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
            }],
            "lights": [], "cameras": [],
        }
        with open(os.path.join(MODELS_DIR, out_name), 'w', encoding='utf-8') as f:
            json.dump(bd, f, separators=(',', ':'))
        return pl, il

    pl, il = export_part(0, "weather-station.babylon",    "weather_station_hero_baked", 7601, (0.0, 0.0, 0.0))
    export_part(1, "weather-anemometer.babylon", "weather_anemometer_baked",   7611, (0.56, 0.64, 4.28))
    export_part(2, "weather-vane.babylon",       "weather_vane_baked",         7621, (0.56, 0.64, 4.04))
    ev.to_mesh_clear()

    # Studio Lighting & Beauty Renders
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
    add_l("Sun",  'SUN',  3.5, (1.0, 0.92, 0.80), (6, -7, 9), (48, 12, 34))
    add_l("Fill", 'AREA', 420, (0.68, 0.82, 0.96), (-7, -5, 7), (58, 0, -64), 8.0)
    add_l("Rim",  'AREA', 320, (1.0, 0.84, 0.64), (4, 8, 7), (118, 0, 15), 7.0)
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
    cd.ortho_scale = 6.5
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 2.02))
    cp = ic + Vector((5.5, -6.5, 4.4)).normalized() * 14.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-weatherStation.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((5.6, -6.4, 4.6))
    co.rotation_euler = (Vector((-0.05, 0.05, 1.98)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "weatherStation_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((-1.9, -4.1, 2.2))
    co.rotation_euler = (Vector((-0.55, -0.25, 1.15)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "weatherStation_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "weatherStation.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[WEATHER STATION v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
