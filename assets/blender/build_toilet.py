"""Hero Victorian Coastal Conveniences Pavilion 'Туалет' (toilet, 1x1 tile, v1)
Exact 1:1 Match to assets/concepts/toilet-spec.png!

Pure 1920s Victorian-Mediterranean Noir + subtle Lovecraftian marine accents
(ZERO All-Seeing Eyes, ZERO Masonic compasses!):
- A. Weathered 1x1 granite sidewalk plinth (X, Y in [-0.95, +0.95], Z=0..0.16) with
     damp mossy skirt, perimeter curbstones, flagstone paving, 2 low entry steps,
     Breakout 03 riveted bronze drainage grate over recessed dark trough, low forged-iron
     side railings & fluted cast-iron litter bin
- B. Victorian pavilion (1.18 x 0.94, Z=0.16..1.32): ashlar granite dado, aged dark-cream
     Mediterranean stucco walls, alternating rusticated granite corner quoins
- C. Breakout 02: Twin paneled varnished-teak doors with brass handles, antique brass plaques
     ('LADIES' / 'GENTS'), arched warm amber transoms with bronze muntins, carved ammonite
     spiral keystones & central wrought-iron wall lantern
- D. Breakout 01: Steep concave-flared standing-seam verdigris copper hipped roof with
     bronze hip ridges, louvered ventilation cupola & brass spire finial
- E. Breakout 03: Corner copper rainwater downspouts terminating in sculpted miniature
     bronze sea-serpent gargoyle spouts over granite splash channels
- 2K Cycles procedural PBR bake (toilet-{albedo,normal,spec,emissive}.webp) -> 1 draw call
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler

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
        tc.location = (-1300, 0)
        mats[name] = m
        return m, nt, nodes, links, bsdf, tc

    def add_noise(nodes, links, vec_out, scale, detail=9.0, rough=0.66, dist=0.0):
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.36, dist=0.014):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.118, 0.114, 0.100), (0.244, 0.236, 0.206), (0.362, 0.350, 0.310), True,  0.86, 0.52),
        ("granite_paving", (0.112, 0.108, 0.095), (0.220, 0.212, 0.186), (0.332, 0.320, 0.282), False, 0.84, 0.44),
        ("granite_carved", (0.145, 0.140, 0.124), (0.288, 0.278, 0.244), (0.420, 0.404, 0.358), False, 0.78, 0.40),
        ("granite_moss",   (0.044, 0.068, 0.036), (0.098, 0.132, 0.070), (0.168, 0.194, 0.112), True,  0.88, 0.58),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=10.0, rough=0.68, dist=0.25)
        nf = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 12.0
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.34
        links.new(nb.outputs['Fac'], mf.inputs['A'])
        links.new(nf.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.85, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.04, (0.34, 0.44, 0.32)), (0.24, (1.0, 1.0, 1.0))])
            mm = nodes.new('ShaderNodeMix')
            mm.data_type = 'RGBA'
            mm.blend_type = 'MULTIPLY'
            mm.inputs['Factor'].default_value = 0.65
            links.new(col_out, mm.inputs['A'])
            links.new(zr.outputs['Color'], mm.inputs['B'])
            col_out = mm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        mb = nodes.new('ShaderNodeMix')
        mb.data_type = 'FLOAT'
        mb.inputs['Factor'].default_value = 0.28
        links.new(mf.outputs['Result'], mb.inputs['A'])
        links.new(vr.outputs['Distance'], mb.inputs['B'])
        add_bump(nodes, links, mb.outputs['Result'], bsdf, strength=b_str, dist=0.015)

    # Weathered dark-cream Mediterranean stucco plaster
    m, nt, nodes, links, bsdf, tc = make_base("stucco_aged")
    ns1 = add_noise(nodes, links, tc.outputs['Object'], 4.8, detail=10.0, rough=0.72, dist=0.22)
    ns2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=7.0, rough=0.76)
    ms = nodes.new('ShaderNodeMix')
    ms.data_type = 'FLOAT'
    ms.inputs['Factor'].default_value = 0.38
    links.new(ns1.outputs['Fac'], ms.inputs['A'])
    links.new(ns2.outputs['Fac'], ms.inputs['B'])
    rps = add_ramp(nodes, links, ms.outputs['Result'], [
        (0.20, (0.245, 0.214, 0.168)),
        (0.55, (0.378, 0.342, 0.278)),
        (0.86, (0.482, 0.442, 0.368)),
    ])
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.48, (0.62, 0.58, 0.52)), (0.78, (1.0, 1.0, 1.0))])
    mm = nodes.new('ShaderNodeMix')
    mm.data_type = 'RGBA'
    mm.blend_type = 'MULTIPLY'
    mm.inputs['Factor'].default_value = 0.55
    links.new(rps.outputs['Color'], mm.inputs['A'])
    links.new(zr.outputs['Color'], mm.inputs['B'])
    links.new(mm.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.88
    add_bump(nodes, links, ms.outputs['Result'], bsdf, strength=0.40, dist=0.012)

    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.076, 0.040, 0.020), (0.174, 0.098, 0.048), (0.278, 0.162, 0.082), 0.48),
        ("teak_dark",      (0.034, 0.018, 0.010), (0.078, 0.044, 0.022), (0.132, 0.076, 0.038), 0.60),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.8, 12.0, 2.2)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 5.8, detail=9.0, rough=0.68, dist=0.55)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.35, dist=0.012)

    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 5.8, detail=10.0, rough=0.68, dist=0.32)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
    mc = nodes.new('ShaderNodeMix')
    mc.data_type = 'FLOAT'
    mc.inputs['Factor'].default_value = 0.36
    links.new(nc1.outputs['Fac'], mc.inputs['A'])
    links.new(nc2.outputs['Fac'], mc.inputs['B'])
    rp = add_ramp(nodes, links, mc.outputs['Result'], [
        (0.20, (0.046, 0.104, 0.092)),
        (0.50, (0.112, 0.238, 0.204)),
        (0.78, (0.184, 0.352, 0.296)),
        (0.92, (0.238, 0.402, 0.336)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, mc.outputs['Result'], bsdf, strength=0.28, dist=0.011)

    for mname, c0, c1, met, rough, b_str in (
        ("copper_aged",  (0.140, 0.068, 0.036), (0.310, 0.165, 0.090), 0.78, 0.44, 0.28),
        ("bronze_aged",  (0.145, 0.098, 0.050), (0.345, 0.240, 0.128), 0.82, 0.40, 0.30),
        ("brass_aged",   (0.24,  0.175, 0.068), (0.52,  0.395, 0.165), 0.88, 0.34, 0.22),
        ("brass_bright", (0.36,  0.270, 0.110), (0.72,  0.560, 0.255), 0.90, 0.24, 0.14),
        ("iron_forged",  (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=8.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.015, 0.016, 0.018, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.95

    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.76, 0.36, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.70, 0.28, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.8

    return mats


# ---------------------------------------------------------------------------
# 2. Hero Geometry Builder
# ---------------------------------------------------------------------------
class HeroBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.008, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.28)
            if bw > 1e-4:
                bmesh.ops.bevel(b2, geom=list(b2.edges), offset=bw, segments=1, affect='EDGES', clamp_overlap=True)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, depth, segs=16, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, radius, sx=1.0, sy=1.0, sz=1.0, segs=12, rings=8, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=radius)
        if sx != 1.0 or sy != 1.0 or sz != 1.0:
            bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def lathe(self, mk, cx, cy, z0, profile, segs=16, smooth=True, rot=(0, 0, 0)):
        b2 = bmesh.new()
        rings = []
        for r, dz in profile:
            rings.append([b2.verts.new((r * math.cos(2 * math.pi * i / segs),
                                        r * math.sin(2 * math.pi * i / segs), dz)) for i in range(segs)])
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
        if profile[0][0] > 1e-4:
            b2.faces.new(tuple(reversed(rings[0])))
        if profile[-1][0] > 1e-4:
            b2.faces.new(tuple(rings[-1]))
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, z0), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.018, segs=7, smooth=True, closed=False):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
        prev_u = None
        for i, p in enumerate(vecs):
            t = ((vecs[(i + 1) % n] - vecs[(i - 1) % n]) if closed else
                 (vecs[1] - vecs[0] if i == 0 else (vecs[-1] - vecs[-2] if i == n - 1 else vecs[i + 1] - vecs[i - 1])))
            t = t.normalized() if t.length > 1e-6 else Vector((1, 0, 0))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                u = (t.cross(Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1)))).normalized() if u.length < 1e-5 else u.normalized()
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
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def railing_span(self, p0, p1, z_base, height=0.34):
        d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0.0))
        ln = d.length
        if ln < 0.08:
            return
        for px, py in (p0, p1):
            self.cyl("iron_forged", px, py, z_base + height * 0.5 + 0.01, 0.016, 0.014, height + 0.02, segs=6)
            self.sphere("iron_forged", px, py, z_base + height + 0.025, 0.020, segs=6, rings=5)
        for zh in (height, 0.06):
            self.tube("iron_forged", [(p0[0], p0[1], z_base + zh), (p1[0], p1[1], z_base + zh)], radius=0.011, segs=5)
        n = max(2, int(ln / 0.085))
        for i in range(1, n):
            t = i / n
            self.cyl("iron_forged", p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, z_base + height * 0.5, 0.006, 0.006, height, segs=5)

    def ammonite_keystone(self, cx, cy, cz):
        """Miniature sculpted 3D spiral ammonite keystone crowning each entry door."""
        self.box("granite_carved", cx, cy, cz, 0.11, 0.07, 0.13, bevel=0.010)
        sp = [(cx + math.cos(t * 3.4 * math.pi) * (0.008 + 0.032 * t),
               cy - 0.042,
               cz + math.sin(t * 3.4 * math.pi) * (0.008 + 0.032 * t)) for t in [i / 12.0 for i in range(13)]]
        self.tube("granite_moss", sp, radius=lambda t: 0.006 + 0.005 * t, segs=5)

    def sea_serpent_spout(self, cx, cy, z_top=1.24, z_bot=0.28):
        """Breakout 03: Copper downspout ending in sculpted bronze sea-serpent gargoyle spout."""
        # Vertical copper downpipe + 3 brass wall clamps
        self.cyl("copper_aged", cx, cy, 0.5 * (z_top + z_bot + 0.08), 0.026, 0.026, z_top - z_bot - 0.08, segs=10)
        for zb in (0.48, 0.78, 1.08):
            self.cyl("brass_aged", cx, cy, zb, 0.034, 0.034, 0.035, segs=10)
        # Curved S-neck sculpted bronze sea-serpent head projecting forward (-Y)!
        neck = [(cx, cy, z_bot + 0.10), (cx, cy - 0.04, z_bot + 0.04), (cx, cy - 0.11, z_bot + 0.02), (cx, cy - 0.17, z_bot + 0.005)]
        self.tube("bronze_aged", neck, radius=lambda t: 0.034 * (1.0 - 0.25 * t), segs=8)
        # Serpent head crest & ear fins + dark spout mouth
        self.sphere("bronze_aged", cx, cy - 0.15, z_bot + 0.02, 0.038, sx=0.88, sy=1.22, sz=0.78, segs=9, rings=6)
        for sgn in (-1.0, 1.0):
            self.box("brass_aged", cx + sgn * 0.034, cy - 0.12, z_bot + 0.04, 0.014, 0.048, 0.022, rot=(0.25, 0, sgn * 0.35), bevel=0.003)
        self.cyl("void_dark", cx, cy - 0.195, z_bot + 0.01, 0.017, 0.017, 0.016, segs=7, rot=(math.pi * 0.5, 0, 0))
        # Granite splash channel block directly under spout mouth
        self.box("granite_moss", cx, cy - 0.19, 0.172, 0.14, 0.20, 0.034, bevel=0.006)
        self.box("void_dark",    cx, cy - 0.19, 0.186, 0.065, 0.13, 0.012, bevel=0.0)


# ---------------------------------------------------------------------------
# 3. Assemble 'Туалет' (toilet, 1x1) 1:1 from toilet-spec.png
# ---------------------------------------------------------------------------
def build_toilet_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1929)

    # =========================================================================
    # A. WEATHERED 1x1 GRANITE SIDEWALK PLINTH, STEPS, GRATE, RAILINGS & BIN
    # =========================================================================
    hb.box("granite_moss",   0.0, 0.0, 0.024, 1.90, 1.90, 0.048, bevel=0.008)
    hb.box("granite_plinth", 0.0, 0.0, 0.098, 1.86, 1.86, 0.104, bevel=0.010)
    # Perimeter beveled curbstones
    for i in range(6):
        p = -0.76 + i * 0.304
        mk = "granite_carved" if i % 2 == 0 else "granite_plinth"
        hb.box(mk, p, -0.89, 0.150, 0.292, 0.12, 0.046, bevel=0.007)
        hb.box(mk, p,  0.89, 0.150, 0.292, 0.12, 0.046, bevel=0.007)
        if abs(p) < 0.72:
            hb.box(mk, -0.89, p, 0.150, 0.12, 0.292, 0.046, bevel=0.007)
            hb.box(mk,  0.89, p, 0.150, 0.12, 0.292, 0.046, bevel=0.007)
    # Weathered flagstone paving grid (skipping drainage grate slot)
    for ix in range(5):
        for iy in range(5):
            fx = -0.64 + ix * 0.32 + rng.uniform(-0.003, 0.003)
            fy = -0.64 + iy * 0.32 + rng.uniform(-0.003, 0.003)
            if abs(fx) < 0.22 and -0.82 < fy < -0.58:
                continue
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth", fx, fy, 0.150, 0.302, 0.302, 0.030, bevel=0.006)

    # 2 Low Beveled Granite Entry Steps in front of twin doors
    hb.box("granite_carved", 0.0, -0.49, 0.192, 0.96, 0.28, 0.064, bevel=0.008)
    hb.box("granite_carved", 0.0, -0.42, 0.252, 0.92, 0.16, 0.060, bevel=0.008)

    # Breakout 03: Riveted Bronze Street Drainage Grate (front-center)
    gx, gy, gz = 0.0, -0.71, 0.148
    hb.box("void_dark",   gx, gy, gz + 0.002, 0.38, 0.19, 0.022, bevel=0.0)
    # Outer riveted bronze border frame
    for sy_b in (-0.095, 0.095):
        hb.box("bronze_aged", gx, gy + sy_b, gz + 0.015, 0.42, 0.028, 0.018, bevel=0.004)
    for sx_b in (-0.198, 0.198):
        hb.box("bronze_aged", gx + sx_b, gy, gz + 0.015, 0.028, 0.215, 0.018, bevel=0.004)
    # 9 bronze drainage slats + center spine + 8 rivets
    for si in range(9):
        hb.box("bronze_aged", gx - 0.156 + si * 0.039, gy, gz + 0.014, 0.018, 0.175, 0.014, bevel=0.003)
    hb.box("bronze_aged", gx, gy, gz + 0.015, 0.38, 0.018, 0.014, bevel=0.002)
    for rx in (-0.175, -0.06, 0.06, 0.175):
        for ry in (-0.095, 0.095):
            hb.sphere("brass_bright", gx + rx, gy + ry, gz + 0.024, 0.007, segs=6, rings=4)

    # Low Wrought-Iron Side Railings & Fluted Cast-Iron Litter Bin
    hb.railing_span((-0.82,  0.14), (-0.82,  0.78), 0.16)
    hb.railing_span(( 0.82, -0.34), ( 0.82,  0.58), 0.16)
    hb.railing_span(( 0.62, -0.34), ( 0.82, -0.34), 0.16)
    # Fluted cast-iron litter bin at front-right corner
    bx_b, by_b = 0.70, -0.45
    hb.lathe("iron_forged", bx_b, by_b, 0.16, [(0.068, 0.0), (0.062, 0.04), (0.088, 0.31), (0.096, 0.34)], segs=12)
    hb.cyl("void_dark", bx_b, by_b, 0.49, 0.078, 0.078, 0.022, segs=10)

    # =========================================================================
    # B. VICTORIAN-MEDITERRANEAN PAVILION BODY (cx=0.0, cy=+0.12, 1.18 x 0.94)
    # =========================================================================
    pcx, pcy = 0.0, 0.12
    pw, pd = 1.18, 0.94
    # Lower ashlar granite dado (Z=0.16..0.48) + water-table ledge recessed clear of front doors!
    hb.box("granite_plinth", pcx, pcy, 0.32, pw + 0.04, pd + 0.04, 0.32, bevel=0.010)
    hb.box("granite_carved", pcx, pcy + 0.045, 0.49, pw + 0.09, pd, 0.048, bevel=0.008)
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", pcx + sgn * 0.545, pcy - pd * 0.5 - 0.02, 0.49, 0.17, 0.06, 0.048, bevel=0.008)
    for course, zc in enumerate((0.24, 0.38)):
        for i in range(4):
            px = pcx - 0.44 + i * 0.293
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", px, pcy + pd * 0.5 + 0.02, zc, 0.275, 0.035, 0.12, bevel=0.006)
        for i in range(3):
            py = pcy - 0.30 + i * 0.30
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", pcx - pw * 0.5 - 0.02, py, zc, 0.035, 0.28, 0.12, bevel=0.006)
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", pcx + pw * 0.5 + 0.02, py, zc, 0.035, 0.28, 0.12, bevel=0.006)

    # Upper aged dark-cream Mediterranean stucco walls (Z=0.51..1.24)
    hb.box("stucco_aged", pcx, pcy, 0.875, pw, pd, 0.73, bevel=0.010)

    # Alternating long/short rusticated granite corner quoins on all 4 vertical corners!
    for qi in range(7):
        qz = 0.555 + qi * 0.102
        ql = 0.135 if qi % 2 == 0 else 0.092
        qs = 0.092 if qi % 2 == 0 else 0.135
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                hb.box("granite_carved" if qi % 2 == 0 else "granite_plinth",
                       pcx + sx * (pw * 0.5 - 0.015), pcy + sy * (pd * 0.5 - 0.015), qz,
                       ql, qs, 0.088, bevel=0.008)

    # =========================================================================
    # C. BREAKOUT 02: TWIN TEAK DOORS, PLAQUES, TRANSOMS, KEYSTONES & LANTERN
    # =========================================================================
    fy_d = pcy - pd * 0.5  # -0.35
    for dcx in (-0.255, 0.255):
        # Molded beveled granite door jambs & arched lintel
        for sx in (-0.205, 0.205):
            hb.box("granite_carved", dcx + sx, fy_d - 0.02, 0.69, 0.068, 0.065, 0.82, bevel=0.008)
        hb.box("granite_carved", dcx, fy_d - 0.02, 1.11, 0.48, 0.068, 0.075, bevel=0.008)
        # Carved ammonite spiral keystone crowning each door!
        hb.ammonite_keystone(dcx, fy_d - 0.048, 1.135)

        # Recessed varnished teak paneled door extending cleanly up to transom sill (Z=0.28..0.93)
        hb.box("teak_dark",      dcx, fy_d - 0.005, 0.605, 0.35, 0.042, 0.65, bevel=0.006)
        hb.box("varnished_teak", dcx, fy_d - 0.020, 0.45, 0.25, 0.026, 0.22, bevel=0.005)
        hb.box("varnished_teak", dcx, fy_d - 0.020, 0.74, 0.25, 0.026, 0.22, bevel=0.005)
        # Antique brass plaque ('LADIES' / 'GENTS') + bright brass doorknob
        hb.box("brass_aged", dcx, fy_d - 0.036, 0.74, 0.145, 0.012, 0.042, bevel=0.003)
        hb.sphere("brass_bright", dcx + (0.125 if dcx < 0 else -0.125), fy_d - 0.040, 0.56, 0.015, segs=7, rings=5)

        # Crisp upper half-arch warm glowing amber transom fanlight (strictly above Z=0.94!)
        hb.box("teak_dark",    dcx, fy_d - 0.024, 0.935, 0.36, 0.038, 0.034, bevel=0.004)
        bm_t = bmesh.new()
        v_ctr = bm_t.verts.new((dcx, fy_d - 0.016, 0.950))
        arc_v = [bm_t.verts.new((dcx + math.cos(math.pi * i / 14.0) * 0.155, fy_d - 0.016, 0.950 + math.sin(math.pi * i / 14.0) * 0.132)) for i in range(15)]
        for i in range(14):
            bm_t.faces.new((v_ctr, arc_v[i], arc_v[i + 1]))
        bmesh.ops.solidify(bm_t, geom=list(bm_t.faces), thickness=0.022)
        bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces[:])
        hb._add(bm_t, "lantern_glow", smooth=False)
        for mx_m in (-0.06, 0.06):
            hb.box("bronze_aged", dcx + mx_m, fy_d - 0.030, 1.00, 0.012, 0.018, 0.10, bevel=0.002)

    # Central wrought-iron amber wall lantern between the doors!
    hb.box("iron_forged", 0.0, fy_d - 0.05, 0.90, 0.024, 0.11, 0.024, bevel=0.004)
    hb.cyl("lantern_glow", 0.0, fy_d - 0.095, 0.80, 0.042, 0.048, 0.11, segs=8)
    hb.lathe("verdigris_copper", 0.0, fy_d - 0.095, 0.855, [(0.078, 0.0), (0.042, 0.040), (0.012, 0.076)], segs=8)
    hb.lathe("iron_forged", 0.0, fy_d - 0.095, 0.725, [(0.020, 0.0), (0.048, 0.022)], segs=8)

    # =========================================================================
    # D. BREAKOUT 01: VERDIGRIS COPPER ROOF & LOUVERED VENTILATION CUPOLA
    # =========================================================================
    # Stepped cornice eaves
    hb.box("granite_carved", pcx, pcy, 1.255, pw + 0.14, pd + 0.14, 0.058, bevel=0.009)
    hb.box("teak_dark",      pcx, pcy, 1.298, pw + 0.22, pd + 0.22, 0.046, bevel=0.008)

    # Concave-flared 4-sided standing-seam verdigris copper hipped roof (Z=1.31..1.80)
    rz0, rz1 = 1.31, 1.80
    hx0, hy0 = (pw + 0.22) * 0.5, (pd + 0.22) * 0.5
    hx1, hy1 = 0.19, 0.19
    n_rt = 6
    rb = bmesh.new()
    rings_r = []
    for j in range(n_rt + 1):
        t = j / n_rt
        f = 1.0 - math.pow(1.0 - t, 1.42)
        cx_h = hx0 + (hx1 - hx0) * f
        cy_h = hy0 + (hy1 - hy0) * f
        zz = rz0 + (rz1 - rz0) * t
        rings_r.append([
            rb.verts.new((pcx - cx_h, pcy - cy_h, zz)),
            rb.verts.new((pcx + cx_h, pcy - cy_h, zz)),
            rb.verts.new((pcx + cx_h, pcy + cy_h, zz)),
            rb.verts.new((pcx - cx_h, pcy + cy_h, zz)),
        ])
    for j in range(n_rt):
        for k in range(4):
            nk = (k + 1) % 4
            rb.faces.new((rings_r[j][k], rings_r[j][nk], rings_r[j + 1][nk], rings_r[j + 1][k]))
    rb.faces.new(tuple(rings_r[-1]))
    bmesh.ops.recalc_face_normals(rb, faces=rb.faces[:])
    hb._add(rb, "verdigris_copper", smooth=True)

    # Raised standing copper seams on all 4 slopes + 4 bronze hip ridges
    for ri in range(5):
        u = -0.66 + ri * 0.33
        for sy_s in (-1.0, 1.0):
            pts = [(pcx + u * (hx0 + (hx1 - hx0) * (1.0 - math.pow(1.0 - j / n_rt, 1.42))),
                    pcy + sy_s * (hy0 + (hy1 - hy0) * (1.0 - math.pow(1.0 - j / n_rt, 1.42))),
                    rz0 + (rz1 - rz0) * (j / n_rt) + 0.010) for j in range(n_rt + 1)]
            hb.tube("verdigris_copper", pts, radius=0.010, segs=5)
        for sx_s in (-1.0, 1.0):
            pts = [(pcx + sx_s * (hx0 + (hx1 - hx0) * (1.0 - math.pow(1.0 - j / n_rt, 1.42))),
                    pcy + u * (hy0 + (hy1 - hy0) * (1.0 - math.pow(1.0 - j / n_rt, 1.42))),
                    rz0 + (rz1 - rz0) * (j / n_rt) + 0.010) for j in range(n_rt + 1)]
            hb.tube("verdigris_copper", pts, radius=0.010, segs=5)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            hip = [(pcx + sx * (hx0 + (hx1 - hx0) * (1.0 - math.pow(1.0 - j / n_rt, 1.42))),
                    pcy + sy * (hy0 + (hy1 - hy0) * (1.0 - math.pow(1.0 - j / n_rt, 1.42))),
                    rz0 + (rz1 - rz0) * (j / n_rt) + 0.012) for j in range(n_rt + 1)]
            hb.tube("bronze_aged", hip, radius=0.016, segs=6)

    # Louvered Ventilation Cupola (Z=1.76..2.36)
    hb.box("verdigris_copper", pcx, pcy, 1.80, 0.40, 0.40, 0.08, bevel=0.008)
    hb.box("teak_dark",        pcx, pcy, 1.94, 0.30, 0.30, 0.22, bevel=0.004)
    for sx in (-0.165, 0.165):
        for sy in (-0.165, 0.165):
            hb.box("verdigris_copper", pcx + sx, pcy + sy, 1.94, 0.050, 0.050, 0.24, bevel=0.005)
    # 4 slanted horizontal ventilation louvers on every face of cupola!
    for li in range(4):
        lz = 1.87 + li * 0.044
        for sy in (-0.17, 0.17):
            hb.box("verdigris_copper", pcx, pcy + sy, lz, 0.29, 0.028, 0.018, rot=(0.45 if sy < 0 else -0.45, 0, 0), bevel=0.003)
        for sx in (-0.17, 0.17):
            hb.box("verdigris_copper", pcx + sx, pcy, lz, 0.028, 0.29, 0.018, rot=(0, -0.45 if sx < 0 else 0.45, 0), bevel=0.003)
    # Cupola cornice, steep pyramid copper cap & bright brass spire finial!
    hb.box("bronze_aged", pcx, pcy, 2.065, 0.46, 0.46, 0.042, bevel=0.006)
    hb.lathe("verdigris_copper", pcx, pcy, 2.085, [(0.31, 0.0), (0.19, 0.075), (0.04, 0.155)], segs=4, smooth=False, rot=(0, 0, math.pi * 0.25))
    hb.lathe("brass_bright", pcx, pcy, 2.24, [(0.032, 0.0), (0.018, 0.04), (0.026, 0.065), (0.006, 0.135)], segs=10)

    # =========================================================================
    # E. BREAKOUT 03: CORNER COPPER DOWNSPOUTS & BRONZE SEA-SERPENT SPOUTS
    # =========================================================================
    hb.sea_serpent_spout(pcx - pw * 0.5 - 0.055, pcy - pd * 0.5 - 0.055, z_top=1.24, z_bot=0.28)
    hb.sea_serpent_spout(pcx + pw * 0.5 + 0.055, pcy - pd * 0.5 - 0.055, z_top=1.24, z_bot=0.28)

    mesh = bpy.data.meshes.new("Toilet_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Toilet_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_toilet(obj, mats, tex_size=2048):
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
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0024, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = tex_size // 2
    it = bpy.data.images.new("ToiletScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("ToiletAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
            bpy.ops.object.bake(type=bt, margin=6 if ti.size[0] >= 2048 else 4, use_clear=True)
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
        an.samples = 6
        an.only_local = True
        an.inputs['Distance'].default_value = 0.65
        nt.links.new(an.outputs['AO'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.0
        ans[mk] = an
    ar = bp('EMIT', 3, ia)
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ans[mk])
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]

    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    aou = np.repeat(np.repeat(aos, 2, axis=0), 2, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]
    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.20 + 0.80 * np.power(aov, 1.48)), 0, 1), 1 / 2.04) * 0.87, 0, 0.87)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.75)
    mc = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * mc) * (0.35 + 0.65 * aov), 0, 0.92)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.64, 0, 1), 1 / 2.2), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    def sw(arr, fn, q=92):
        op = os.path.join(MODELS_DIR, fn)
        im = bpy.data.images.new(fn, tex_size, tex_size, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(arr.ravel())
        im.filepath_raw = op
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = q
        im.save()
        bpy.data.images.remove(im)
        return op
    pa = sw(alb, "toilet-albedo.webp", 92)
    pn = sw(nrm, "toilet-normal.webp", 96)
    ps = sw(spc, "toilet-spec.webp", 88)
    pe = sw(emi, "toilet-emissive.webp", 88)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Toilet_Baked_PBR")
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
    nm.inputs['Strength'].default_value = 0.95
    links.new(lt(pn, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], b.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(ps, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], b.inputs['Roughness'])
    links.new(lt(pe, False).outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.6
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=4.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun", 'SUN', 3.4, (1.0, 0.92, 0.80), (4, -5, 6), (48, 12, 36))
    add_l("Fill", 'AREA', 110, (0.68, 0.80, 0.95), (-4.2, -3.2, 3.8), (60, 0, -64), 4.0)
    add_l("Rim", 'AREA', 95, (1.0, 0.84, 0.64), (2.2, 4.4, 3.6), (118, 0, 15), 3.5)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1)
        bg.inputs[1].default_value = 0.66
    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 3.25
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 0.96))
    cp = ic + Vector((-3.6, -4.2, 2.8)).normalized() * 9.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-toilet.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((-3.15, -3.55, 2.35))
    co.rotation_euler = (Vector((0.0, 0.04, 0.92)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "toilet_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((-1.45, -1.65, 2.25))
    co.rotation_euler = (Vector((0.0, 0.12, 1.85)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "toilet_cupola_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    co.location = Vector((-0.65, -2.05, 1.05))
    co.rotation_euler = (Vector((0.0, -0.35, 0.78)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "toilet_doors_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    co.location = Vector((-1.35, -1.65, 0.72))
    co.rotation_euler = (Vector((-0.32, -0.58, 0.22)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "toilet_drain_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp_f = os.path.join(BLENDER_DIR, "toilet.blend")
    gp_f = os.path.join(BLENDER_DIR, "toilet.glb")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=bp_f, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=gp_f, export_format='GLB', use_selection=False)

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
        cx_v, cy_v, cz_v = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
        na_v = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
        if cx_v * na_v[0] + cy_v * na_v[1] + cz_v * na_v[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}
    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{"name": "toilet_baked_hero", "id": "toilet_baked_hero", "uniqueId": 6201, "ambient": [0, 0, 0], "diffuse": [0.74, 0.72, 0.70], "specular": [0.85, 0.85, 0.85], "emissive": [1, 1, 1], "specularPower": 38, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8, "invertNormalMapX": False, "invertNormalMapY": False, "diffuseTexture": ts("toilet-albedo.webp"), "bumpTexture": ts("toilet-normal.webp", 0.9), "specularTexture": ts("toilet-spec.webp"), "emissiveTexture": ts("toilet-emissive.webp", 1.0)}],
        "meshes": [{"name": "toilet_hero_baked", "id": "toilet_hero_baked", "uniqueId": 6202, "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1, "materialId": "toilet_baked_hero", "materialUniqueId": 6201, "positions": pl, "normals": nl, "uvs": ul, "indices": il, "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}]}],
        "lights": [], "cameras": [],
    }
    op = os.path.join(MODELS_DIR, "toilet.babylon")
    with open(op, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    print(f"[HERO TOILET v1 -> toilet.babylon] draw_calls=1, verts={len(pl)//3}, tris={len(il)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_toilet_geometry(mats)
    apply_island_weathering(obj, mats, "toilet")
    bake_and_export_toilet(obj, mats, 2048)


if __name__ == "__main__":
    main()
