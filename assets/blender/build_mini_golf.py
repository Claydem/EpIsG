"""Hero Eldritch Coastal Mini-Golf 'Мини-гольф' (miniGolf, 2x2 tiles, v1) — Exact 1:1 Match to assets/concepts/mini-golf-spec.png!

Pure Lovecraftian sunken-city / Deep One / R'lyeh maritime aesthetic (ZERO All-Seeing Eyes, ZERO Masonic compasses!):
- A. Weathered granite 2x2 plinth (X, Y in [-1.96, +1.96], Z=0..0.38) with genuinely recessed
  front-right abyssal tide-pool basin (X in [0.04, 1.70], Y in [-1.62, 0.26], water at Z=0.27)
  * Front-left starter zone: teak putter rack with 4 vintage brass-headed putters, angled
    'COURSE IX / PAR 3' slate chalkboard easel, low iron/brass coastal lantern, tee pad & 2 golf balls
- B. Winding deep-emerald coastal putting fairway (explicit smooth curved loft + granite curbing)
  & elevated upper-left cyclopean basalt bastion (center (-0.68, 0.84), Z=0.37..1.33) with draping 3D ivy
  * Breakout 03: Raised circular finishing green, brass cup, 2.2-turn carved stone spiral, brass flagstick,
    coiled bronze nautilus finial & wavy burgundy triangular pennant bearing cream ammonite spiral emblem
- C. Breakout 01: Cyclopean battered basalt archway-tunnel (open ball tunnel!) with 9 wedged voussoirs,
  4 carved ammonite spiral reliefs & 4 coiling verdigris kraken tentacles studded with suction cups
- D. Breakout 02: Graceful arched teak & brass ball-bridge spanning the dark tide-pool, 2 emerging
  sucker-studded kraken tentacles rising from the water, and barnacled half-submerged Deep-One / Cthulhu
  idol stele bearing a sculpted tentacle-bearded head relief
- E. Gently canted (~3.5 deg non-Euclidean lean!) cyclopean basalt coastal lighthouse-obelisk with
  coiling lower tentacles, iron gallery rail, warm amber beacon lantern, curved verdigris cupola & spire
- 2K Cycles procedural PBR bake (mini-golf-albedo/normal/spec/emissive.webp) -> 1 draw call (.babylon)
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler, Matrix

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Dark Moody Lovecraftian Coast)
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
        tc.location = (-1250, 0)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Warm Sun-Baked Mediterranean Golden Travertine-Sandstone & Mossy Coastal Limestone
    for vname, c0, c1, c2, mossy, b_str, rough in (
        ("granite_plinth",   (0.172, 0.144, 0.100), (0.325, 0.276, 0.198), (0.455, 0.396, 0.296), True,  0.54, 0.86),
        ("granite_paving",   (0.158, 0.134, 0.096), (0.298, 0.256, 0.188), (0.422, 0.370, 0.280), True,  0.46, 0.84),
        ("granite_carved",   (0.196, 0.166, 0.118), (0.358, 0.308, 0.228), (0.492, 0.432, 0.334), False, 0.40, 0.80),
        ("granite_moss",     (0.052, 0.138, 0.038), (0.118, 0.242, 0.064), (0.205, 0.335, 0.102), True,  0.60, 0.88),
        ("basalt_cyclopean", (0.102, 0.098, 0.078), (0.208, 0.196, 0.156), (0.318, 0.296, 0.238), True,  0.60, 0.80),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=10.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 10.0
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
            nm_z = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=6.0, rough=0.65)
            zadd = nodes.new('ShaderNodeMath')
            zadd.operation = 'ADD'
            links.new(sep.outputs['Z'], zadd.inputs[0])
            zmul = nodes.new('ShaderNodeMath')
            zmul.operation = 'MULTIPLY'
            zmul.inputs[1].default_value = 0.22
            links.new(nm_z.outputs['Fac'], zmul.inputs[0])
            links.new(zmul.outputs['Value'], zadd.inputs[1])
            zr = add_ramp(nodes, links, zadd.outputs['Value'], [
                (0.08, (0.048, 0.118, 0.036)),
                (0.24, (0.118, 0.184, 0.072)),
                (0.46, (1.0, 1.0, 1.0)),
            ])
            mm = nodes.new('ShaderNodeMix')
            mm.data_type = 'RGBA'
            mm.blend_type = 'MULTIPLY'
            mm.inputs['Factor'].default_value = 0.78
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
        add_bump(nodes, links, mb.outputs['Result'], bsdf, strength=b_str, dist=0.016)

    # 2. Lush Sunlit Coastal Putting Turf (rich natural Mediterranean golf-green emerald!)
    m, nt, nodes, links, bsdf, tc = make_base("turf_coastal")
    nt1 = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=9.0, rough=0.72, dist=0.18)
    nt2 = add_noise(nodes, links, tc.outputs['Object'], 48.0, detail=6.0, rough=0.80)
    mt = nodes.new('ShaderNodeMix')
    mt.data_type = 'FLOAT'
    mt.inputs['Factor'].default_value = 0.42
    links.new(nt1.outputs['Fac'], mt.inputs['A'])
    links.new(nt2.outputs['Fac'], mt.inputs['B'])
    rp = add_ramp(nodes, links, mt.outputs['Result'], [
        (0.20, (0.048, 0.132, 0.042)),
        (0.54, (0.096, 0.228, 0.070)),
        (0.86, (0.156, 0.304, 0.098)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.90
    add_bump(nodes, links, mt.outputs['Result'], bsdf, strength=0.34, dist=0.010)

    # 3. Abyssal Tide-Pool Water (glossy dark teal-black with procedural wave ripples)
    m, nt, nodes, links, bsdf, tc = make_base("water_abyss")
    nw = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.58, dist=0.42)
    rp = add_ramp(nodes, links, nw.outputs['Fac'], [
        (0.20, (0.010, 0.036, 0.044)),
        (0.58, (0.020, 0.068, 0.080)),
        (0.90, (0.038, 0.118, 0.128)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.08
    bsdf.inputs['Roughness'].default_value = 0.12
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.22, dist=0.010)

    # 4. Oxidized Verdigris Tentacle Bronze & Pale Sucker / Barnacle Rim
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_tentacle")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 6.0, detail=10.0, rough=0.68, dist=0.34)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 26.0, detail=6.0, rough=0.72)
    mc = nodes.new('ShaderNodeMix')
    mc.data_type = 'FLOAT'
    mc.inputs['Factor'].default_value = 0.36
    links.new(nc1.outputs['Fac'], mc.inputs['A'])
    links.new(nc2.outputs['Fac'], mc.inputs['B'])
    rp = add_ramp(nodes, links, mc.outputs['Result'], [
        (0.20, (0.038, 0.084, 0.074)),
        (0.48, (0.086, 0.186, 0.158)),
        (0.76, (0.148, 0.285, 0.236)),
        (0.92, (0.198, 0.335, 0.278)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.52
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, mc.outputs['Result'], bsdf, strength=0.34, dist=0.012)

    m, nt, nodes, links, bsdf, tc = make_base("tentacle_sucker")
    ns = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=7.0, rough=0.70)
    rp = add_ramp(nodes, links, ns.outputs['Fac'], [(0.22, (0.185, 0.205, 0.175)), (0.80, (0.345, 0.352, 0.305))])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.12
    bsdf.inputs['Roughness'].default_value = 0.72
    add_bump(nodes, links, ns.outputs['Fac'], bsdf, strength=0.30, dist=0.010)

    # 5. Varnished Teak & Dark Teak (stretched wood grain)
    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.068, 0.036, 0.018), (0.158, 0.090, 0.044), (0.252, 0.148, 0.074), 0.54),
        ("teak_dark",      (0.032, 0.018, 0.010), (0.072, 0.042, 0.022), (0.126, 0.074, 0.038), 0.64),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.8, 12.0, 2.2)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 5.8, detail=9.0, rough=0.68, dist=0.55)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.34, dist=0.012)

    # 6. Metals: Aged Brass, Bright Brass, Forged Cast Iron
    for mname, c0, c1, met, rough, b_str in (
        ("brass_aged",   (0.24, 0.175, 0.068), (0.52, 0.395, 0.165), 0.88, 0.36, 0.24),
        ("brass_bright", (0.34, 0.255, 0.105), (0.66, 0.515, 0.225), 0.90, 0.28, 0.18),
        ("iron_forged",  (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=8.0, rough=0.66, dist=0.14)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    # 7. Pennant Velvet, Cream Accent, Lush Emerald Ivy Foliage, Fern Blades & Stems
    for fname, c0, c1, rough, sc_v, b_str in (
        ("velvet_burgundy", (0.125, 0.022, 0.028), (0.268, 0.052, 0.062), 0.86, 24.0, 0.22),
        ("canvas_cream",    (0.350, 0.318, 0.256), (0.515, 0.476, 0.394), 0.86, 28.0, 0.20),
        ("ivy_leaf",        (0.058, 0.168, 0.042), (0.225, 0.405, 0.112), 0.52, 14.0, 0.28),
        ("fern_blade",      (0.066, 0.188, 0.045), (0.255, 0.440, 0.122), 0.56, 14.0, 0.32),
        ("ivy_stem",        (0.058, 0.046, 0.026), (0.165, 0.132, 0.074), 0.84, 16.0, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], sc_v, detail=8.0, rough=0.72)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    for gname, col, met, rough in (
        ("golf_white",  (0.62, 0.60, 0.54), 0.0, 0.32),
        ("slate_chalk", (0.030, 0.034, 0.040), 0.0, 0.88),
        ("void_dark",   (0.010, 0.012, 0.014), 0.0, 0.94),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(gname)
        bsdf.inputs['Base Color'].default_value = (*col, 1.0)
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough

    # 8. Rich Warm Honey-Amber Lighthouse Beacon & Starter Lantern Emitter (NO white burnout!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.60, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.48, 0.08, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.15

    return mats


# ---------------------------------------------------------------------------
# 2. Hero Geometry Builder (Beveled, Smooth-Shaded, Lovecraftian Primitives)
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

    def lathe(self, mk, cx, cy, z0, profile, segs=14, smooth=True, tilt=(0, 0, 0)):
        b2 = bmesh.new()
        rings = []
        for r, dz in profile:
            rings.append([
                b2.verts.new((r * math.cos(2 * math.pi * i / segs),
                              r * math.sin(2 * math.pi * i / segs), dz))
                for i in range(segs)
            ])
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
        if profile[0][0] > 1e-4:
            b2.faces.new(tuple(reversed(rings[0])))
        if profile[-1][0] > 1e-4:
            b2.faces.new(tuple(rings[-1]))
        if any(abs(a) > 1e-6 for a in tilt):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(tilt, 'XYZ').to_matrix(), verts=b2.verts)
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
            if closed:
                t = vecs[(i + 1) % n] - vecs[(i - 1) % n]
            elif i == 0:
                t = vecs[1] - vecs[0]
            elif i == n - 1:
                t = vecs[-1] - vecs[-2]
            else:
                t = vecs[i + 1] - vecs[i - 1]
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
            rings.append([
                b2.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r)
                for k in range(segs)
            ])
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

    def blade(self, mk, cx, cy, cz, length=0.16, width=0.055, rot=(0, 0, 0)):
        b2 = bmesh.new()
        L, W = length, width * 0.5
        vt = [b2.verts.new(p) for p in [(0, 0, 0.004), (-W, L * 0.36, 0.008), (-W * 0.55, L * 0.74, -0.002), (0, L, -0.012), (W * 0.55, L * 0.74, -0.002), (W, L * 0.36, 0.008)]]
        vb = [b2.verts.new((p[0], p[1], p[2] - 0.006)) for p in [(0, 0, 0.004), (-W, L * 0.36, 0.008), (-W * 0.55, L * 0.74, -0.002), (0, L, -0.012), (W * 0.55, L * 0.74, -0.002), (W, L * 0.36, 0.008)]]
        b2.faces.new(vt)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)):
            ni = (i + 1) % len(vt)
            b2.faces.new((vt[i], vb[i], vb[ni], vt[ni]))
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)

    # --- Sculpted Lovecraftian Helpers ---
    def tentacle_with_suckers(self, pts, r_start=0.068, r_end=0.014, sucker_dir=Vector((0, -1, 0)), n_suckers=8, segs=8):
        """Tapered sinuous oxidized-bronze kraken tentacle lined with sculpted suction-cup bumps."""
        self.tube("verdigris_tentacle", pts, radius=lambda t: r_start * math.pow(1.0 - t, 0.78) + r_end * t, segs=segs)
        if n_suckers <= 0 or len(pts) < 3:
            return
        vecs = [Vector(p) for p in pts]
        for i in range(n_suckers):
            t = 0.14 + 0.74 * (i / max(1, n_suckers - 1))
            fidx = t * (len(vecs) - 1)
            i0 = min(len(vecs) - 2, int(fidx))
            alpha = fidx - i0
            p = vecs[i0].lerp(vecs[i0 + 1], alpha)
            tang = (vecs[i0 + 1] - vecs[i0]).normalized()
            r_loc = r_start * math.pow(1.0 - t, 0.78) + r_end * t
            sd = sucker_dir - tang * sucker_dir.dot(tang)
            sd = sd.normalized() if sd.length > 1e-4 else Vector((0, -1, 0))
            sp = p + sd * (r_loc * 0.92)
            # Outer suction cup collar + subtle darker recessed core
            sr = max(0.011, r_loc * 0.44)
            self.sphere("tentacle_sucker", sp.x, sp.y, sp.z, sr, sx=1.0, sy=1.0, sz=0.72, segs=7, rings=5)

    def ammonite_spiral(self, cx, cy, cz, r_outer=0.105, r_inner=0.016, turns=2.0, tube_r=0.012, rot=(0, 0, 0), mk="granite_carved"):
        """Carved Lovecraftian ammonite fossil spiral relief (flat disk orientation -> normal +Z before rot)."""
        rm = Euler(rot, 'XYZ').to_matrix()
        n = 28
        pts = []
        for i in range(n):
            t = i / (n - 1)
            ang = t * turns * 2.0 * math.pi
            rad = r_inner + (r_outer - r_inner) * t
            lp = Vector((math.cos(ang) * rad, math.sin(ang) * rad, 0.0))
            wp = Vector((cx, cy, cz)) + rm @ lp
            pts.append((wp.x, wp.y, wp.z))
        self.tube(mk, pts, radius=lambda t: tube_r * (0.55 + 0.65 * t), segs=5)

    def ribbon_strip(self, center_pts, half_w, z_bot, z_top, mk, curb_h=0.055, curb_w=0.068, curb_mk="granite_carved"):
        """Smooth swept curved putting fairway turf ribbon + raised beveled stone curbing on both sides."""
        vecs = [Vector(p) for p in center_pts]
        n = len(vecs)
        bt = bmesh.new()
        l_bot, r_bot, l_top, r_top = [], [], [], []
        side_dirs = []
        for i, p in enumerate(vecs):
            t_vec = (vecs[min(n - 1, i + 1)] - vecs[max(0, i - 1)])
            t_vec.z = 0.0
            t_vec = t_vec.normalized() if t_vec.length > 1e-6 else Vector((1, 0, 0))
            side = Vector((-t_vec.y, t_vec.x, 0.0)).normalized()
            side_dirs.append(side)
            pl = p - side * half_w
            pr = p + side * half_w
            l_bot.append(bt.verts.new((pl.x, pl.y, z_bot)))
            r_bot.append(bt.verts.new((pr.x, pr.y, z_bot)))
            l_top.append(bt.verts.new((pl.x, pl.y, z_top)))
            r_top.append(bt.verts.new((pr.x, pr.y, z_top)))
        for i in range(n - 1):
            bt.faces.new((l_top[i], r_top[i], r_top[i + 1], l_top[i + 1]))
            bt.faces.new((l_bot[i], l_bot[i + 1], r_bot[i + 1], r_bot[i]))
            bt.faces.new((l_bot[i], l_top[i], l_top[i + 1], l_bot[i + 1]))
            bt.faces.new((r_bot[i], r_bot[i + 1], r_top[i + 1], r_top[i]))
        bt.faces.new((l_bot[0], r_bot[0], r_top[0], l_top[0]))
        bt.faces.new((l_bot[-1], l_top[-1], r_top[-1], r_bot[-1]))
        bmesh.ops.recalc_face_normals(bt, faces=bt.faces[:])
        self._add(bt, mk, smooth=True)

        if curb_mk:
            for sgn in (-1.0, 1.0):
                pts_c = []
                for i in range(n):
                    cp = vecs[i] + side_dirs[i] * (sgn * (half_w + curb_w * 0.46))
                    pts_c.append((cp.x, cp.y, z_top + curb_h * 0.25))
                self.tube(curb_mk, pts_c, radius=curb_w * 0.62, segs=6, smooth=False)

    def ivy_drape(self, cx, cy, z_top, n_leaves=9, drop=0.38, spread=0.22, out_yaw=0.0, seed=7):
        rng = random.Random(seed)
        r_mat = Euler((0, 0, out_yaw), 'XYZ').to_matrix()
        for i in range(n_leaves):
            lx = rng.uniform(-spread, spread)
            lz = -rng.uniform(0.0, drop)
            ly = rng.uniform(0.0, 0.05)
            p = Vector((cx, cy, z_top)) + r_mat @ Vector((lx, ly, lz))
            self.blade("ivy_leaf", p.x, p.y, p.z, length=rng.uniform(0.11, 0.17), width=rng.uniform(0.058, 0.085),
                       rot=(rng.uniform(-1.15, -0.55), rng.uniform(-0.35, 0.35), out_yaw + rng.uniform(-0.45, 0.45)))

    def ivy_vine(self, pts, normal_dir=(0, -1, 0), leaf_scale=1.0, seed=1, leaf_density=3):
        """Sculpted 3D lush creeping coastal ivy vine: woody stem + dense overlapping angled leaf clusters."""
        rng = random.Random(seed)
        if len(pts) < 2:
            return
        self.tube("ivy_stem", pts, radius=lambda t: (0.016 - 0.007 * t) * leaf_scale, segs=5)
        nrm = Vector(normal_dir).normalized()
        n = len(pts)
        for i in range(n - 1):
            p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
            seg_t = (p1 - p0)
            seg_len = seg_t.length
            if seg_len < 1e-4:
                continue
            t_dir = seg_t / seg_len
            side = t_dir.cross(nrm)
            if side.length < 1e-4:
                side = t_dir.cross(Vector((0, 0, 1)))
            side.normalize()
            for sub in range(leaf_density):
                frac = (sub + 0.32 + rng.uniform(-0.16, 0.16)) / leaf_density
                base = p0.lerp(p1, max(0.04, min(0.96, frac))) + nrm * (0.015 * leaf_scale)
                for pair_k, sgn in enumerate((1.0, -1.0)):
                    if pair_k == 1 and rng.random() < 0.28:
                        continue
                    lv = (side * sgn * rng.uniform(0.50, 0.96) + t_dir * rng.uniform(-0.42, 0.62) + nrm * rng.uniform(0.30, 0.66)).normalized()
                    lw_dir = lv.cross(nrm)
                    if lw_dir.length < 1e-4:
                        lw_dir = side
                    lw_dir.normalize()
                    llen = rng.uniform(0.098, 0.148) * leaf_scale
                    lwid = llen * rng.uniform(0.54, 0.72)
                    b2 = bmesh.new()
                    v0 = b2.verts.new(base)
                    v1 = b2.verts.new(base + lv * (llen * 0.44) + lw_dir * lwid + nrm * (0.014 * leaf_scale))
                    v2 = b2.verts.new(base + lv * llen - nrm * (0.010 * leaf_scale))
                    v3 = b2.verts.new(base + lv * (llen * 0.44) - lw_dir * lwid + nrm * (0.014 * leaf_scale))
                    b2.faces.new((v0, v1, v2, v3))
                    bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.009 * leaf_scale)
                    bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
                    self._add(b2, "ivy_leaf", smooth=False)

    def fern_tuft(self, cx, cy, cz, scale=1.0, seed=7):
        """Low lush coastal fern tuft anchoring stone plinth seam into island green grass."""
        rng = random.Random(seed)
        for i in range(7):
            ang = i * (2 * math.pi / 7.0) + rng.uniform(-0.22, 0.22)
            fl = rng.uniform(0.16, 0.24) * scale
            ca, sa = math.cos(ang), math.sin(ang)
            perp = Vector((-sa, ca, 0.0))
            p0 = Vector((cx, cy, cz))
            p1 = p0 + Vector((ca * fl * 0.52, sa * fl * 0.52, fl * 0.44))
            p2 = p0 + Vector((ca * fl, sa * fl, fl * 0.10))
            b2 = bmesh.new()
            b2.faces.new((b2.verts.new(p0), b2.verts.new(p1 + perp * 0.044 * scale),
                          b2.verts.new(p2), b2.verts.new(p1 - perp * 0.044 * scale)))
            bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.008 * scale)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "fern_blade", smooth=False)

    def barnacle(self, cx, cy, cz, r_base=0.028, h=0.026, rot=(0, 0, 0)):
        self.cyl("tentacle_sucker", cx, cy, cz, r_base, r_base * 0.42, h, segs=7, rot=rot, smooth=False)


# ---------------------------------------------------------------------------
# 3. Assemble 'Мини-гольф' (miniGolf, 2x2) 1:1 from mini-golf-spec.png
# ---------------------------------------------------------------------------
def build_mini_golf_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1928)

    # =========================================================================
    # A. WEATHERED GRANITE 2x2 PLINTH WITH RECESSED ABYSSAL TIDE-POOL BASIN
    # =========================================================================
    hb.box("granite_moss", 0.0, 0.0, 0.048, 3.92, 3.92, 0.096, bevel=0.012)
    # Submerged basalt basin slab covering full interior
    hb.box("basalt_cyclopean", 0.0, 0.0, 0.11, 3.80, 3.80, 0.07, bevel=0.006)
    # Solid plinth body built cleanly AROUND the recessed front-right tide-pool (X>0.04, Y in [-1.62, 0.26])!
    # Left full slab (X in [-1.90, +0.04], Y in [-1.90, +1.90])
    hb.box("granite_plinth", -0.93,  0.00, 0.235, 1.94, 3.80, 0.25, bevel=0.010)
    # Right rear slab behind pool (X in [+0.04, +1.90], Y in [+0.26, +1.90])
    hb.box("granite_plinth",  0.97,  1.08, 0.235, 1.86, 1.64, 0.25, bevel=0.010)
    # Right front rim slab in front of pool (X in [+0.04, +1.90], Y in [-1.90, -1.62])
    hb.box("granite_plinth",  0.97, -1.76, 0.235, 1.86, 0.28, 0.25, bevel=0.010)
    # Right outer rim slab east of pool (X in [+1.70, +1.90], Y in [-1.62, +0.26])
    hb.box("granite_plinth",  1.80, -0.68, 0.235, 0.20, 1.88, 0.25, bevel=0.010)

    # Abyssal dark tide-pool water surface at Z = 0.275!
    hb.box("water_abyss", 0.87, -0.68, 0.265, 1.68, 1.90, 0.024, bevel=0.0)
    # Subtle damp basalt rocks edging the inside of the pool
    for rx, ry, rs in ((0.18, 0.14, 0.14), (1.52, -1.48, 0.16), (1.54, 0.12, 0.13), (0.16, -1.48, 0.12)):
        hb.sphere("basalt_cyclopean", rx, ry, 0.25, rs, sx=1.2, sy=1.0, sz=0.65, segs=9, rings=6)

    # Staggered beveled ashlar outer perimeter walls (2 courses) + coping stones
    for course, (zc, hc, off) in enumerate(((0.14, 0.115, 0.0), (0.26, 0.115, 0.22))):
        n_b = 8
        step = 3.84 / n_b
        for i in range(n_b):
            p = max(-1.72, min(1.72, -1.92 + (i + 0.5) * step + (off if i < n_b - 1 else 0.0) * 0.25))
            bl = step - 0.025
            mk = "granite_carved" if (i + course) % 2 == 0 else "granite_plinth"
            hb.box(mk, p, -1.915, zc, bl, 0.08, hc, bevel=0.009)
            hb.box(mk, p,  1.915, zc, bl, 0.08, hc, bevel=0.009)
            hb.box(mk, -1.915, p, zc, 0.08, bl, hc, bevel=0.009)
            hb.box(mk,  1.915, p, zc, 0.08, bl, hc, bevel=0.009)
    for i in range(8):
        p = -1.68 + i * 0.48
        mk = "granite_carved" if i % 2 == 0 else "granite_plinth"
        hb.box(mk, p, -1.86, 0.35, 0.455, 0.22, 0.072, bevel=0.010)
        hb.box(mk, p,  1.86, 0.35, 0.455, 0.22, 0.072, bevel=0.010)
        if abs(p) < 1.56:
            hb.box(mk, -1.86, p, 0.35, 0.22, 0.455, 0.072, bevel=0.010)
            hb.box(mk,  1.86, p, 0.35, 0.22, 0.455, 0.072, bevel=0.010)

    # Beveled flagstone paving (skipping recessed tide-pool basin!)
    for ix in range(8):
        for iy in range(8):
            fx = -1.52 + ix * 0.434 + rng.uniform(-0.005, 0.005)
            fy = -1.52 + iy * 0.434 + rng.uniform(-0.005, 0.005)
            if fx > -0.02 and fy < 0.34:
                continue
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.356, 0.408, 0.408, 0.036, bevel=0.008)

    # Front-Left Starter Zone Props (Breakout 03)
    # 1. Teak A-Frame Putter Stand with 4 Vintage Putters!
    px_r, py_r, rz_r = -1.48, -0.34, 0.372
    yaw_r = -0.32
    rm_r = Euler((0, 0, yaw_r), 'XYZ').to_matrix()
    def rloc(lx, ly, lz):
        p = Vector((px_r, py_r, rz_r)) + rm_r @ Vector((lx, ly, lz))
        return (p.x, p.y, p.z)
    hb.box("varnished_teak", *rloc(0, 0, 0.025), 0.56, 0.16, 0.05, rot=(0, 0, yaw_r), bevel=0.006)
    for sgn in (-1.0, 1.0):
        hb.box("varnished_teak", *rloc(sgn * 0.26, 0, 0.26), 0.04, 0.12, 0.48, rot=(0, 0, yaw_r), bevel=0.005)
    hb.box("varnished_teak", *rloc(0, 0, 0.46), 0.56, 0.08, 0.045, rot=(0, 0, yaw_r), bevel=0.005)
    hb.box("brass_aged",     *rloc(0, 0, 0.28), 0.54, 0.05, 0.024, rot=(0, 0, yaw_r), bevel=0.003)
    for pi in range(4):
        lx = -0.17 + pi * 0.113
        hb.cyl("teak_dark",    *rloc(lx, 0, 0.34), 0.009, 0.009, 0.58, segs=6, rot=(0.06, 0, yaw_r))
        hb.cyl("velvet_burgundy", *rloc(lx, 0.015, 0.62), 0.013, 0.012, 0.10, segs=6, rot=(0.06, 0, yaw_r))
        hb.box("brass_bright", *rloc(lx + 0.026, -0.022, 0.062), 0.062, 0.022, 0.032, rot=(0, 0, yaw_r), bevel=0.004)

    # 2. Prominent Chalkboard Scoreboard Easel ('COURSE IX · PAR 3') clearly visible next to putter stand!
    ex, ey, ez = -1.04, -0.34, 0.372
    eyaw = -0.38
    hb.box("varnished_teak", ex, ey, ez + 0.25, 0.32, 0.032, 0.40, rot=(-0.22, 0, eyaw), bevel=0.005)
    hb.box("slate_chalk",    ex - 0.008, ey - 0.018, ez + 0.254, 0.26, 0.012, 0.32, rot=(-0.22, 0, eyaw), bevel=0.002)
    hb.box("varnished_teak", ex + 0.030, ey + 0.11, ez + 0.20, 0.14, 0.024, 0.40, rot=(0.28, 0, eyaw), bevel=0.004)
    for r_z, r_w in ((0.35, 0.18), (0.28, 0.10), (0.22, 0.14), (0.15, 0.11)):
        hb.box("canvas_cream", ex - 0.014, ey - 0.030, ez + r_z, r_w, 0.008, 0.018, rot=(-0.22, 0, eyaw), bevel=0.001)

    # 3. Low Starter Coastal Lantern (warm amber glow!)
    lx_s, ly_s = -1.16, -1.32
    hb.box("granite_carved", lx_s, ly_s, 0.405, 0.22, 0.22, 0.068, bevel=0.008)
    hb.lathe("iron_forged",  lx_s, ly_s, 0.44, [(0.088, 0.0), (0.072, 0.035), (0.082, 0.055)], segs=8)
    hb.cyl("lantern_glow",   lx_s, ly_s, 0.59, 0.058, 0.064, 0.20, segs=8)
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        hb.cyl("iron_forged", lx_s + math.cos(a) * 0.072, ly_s + math.sin(a) * 0.072, 0.59, 0.010, 0.010, 0.22, segs=5)
    hb.lathe("brass_aged", lx_s, ly_s, 0.69, [(0.105, 0.0), (0.082, 0.042), (0.034, 0.085), (0.016, 0.12)], segs=8)

    # 4. Timber Tee Pad & 2 Crisp Ivory Golf Balls + 3rd Ball near Bridge!
    hb.box("varnished_teak", -1.18, -0.86, 0.382, 0.44, 0.28, 0.024, rot=(0, 0, -0.18), bevel=0.005)
    hb.sphere("golf_white", -1.24, -0.82, 0.422, 0.036, segs=12, rings=8)
    hb.sphere("golf_white", -1.12, -0.90, 0.422, 0.036, segs=12, rings=8)

    # =========================================================================
    # B. WINDING EMERALD FAIRWAY & ELEVATED UPPER-LEFT BASALT SPIRAL GREEN
    # =========================================================================
    fairway_pts = [
        (-1.02, -0.82, 0.37),
        (-0.88, -1.12, 0.37),
        (-0.62, -1.32, 0.37),
        (-0.30, -1.30, 0.37),
        (-0.04, -1.16, 0.37),
    ]
    hb.ribbon_strip(fairway_pts, half_w=0.29, z_bot=0.36, z_top=0.43, mk="turf_coastal", curb_h=0.055, curb_w=0.072)
    hb.sphere("golf_white", -0.34, -1.26, 0.464, 0.036, segs=12, rings=8)

    # Elevated Upper-Left Cyclopean Basalt Bastion (center -0.68, +0.84, Z=0.37..1.33)
    gx, gy = -0.68, 0.84
    hb.cyl("basalt_cyclopean", gx, gy, 0.84, 0.86, 0.84, 0.94, segs=22, smooth=False)
    for course, (zc, hc, r_c, off) in enumerate(((0.52, 0.24, 0.87, 0.0), (0.80, 0.26, 0.86, 0.16), (1.08, 0.24, 0.85, 0.08))):
        nb = 18
        for i in range(nb):
            a = 2 * math.pi * i / nb + off
            bx = gx + math.cos(a) * r_c
            by = gy + math.sin(a) * r_c
            hb.box("basalt_cyclopean" if (i + course) % 2 == 0 else "granite_plinth",
                   bx, by, zc, 0.12, 0.28, hc, rot=(0, 0, a + rng.uniform(-0.04, 0.04)), bevel=0.012)
    # Overhanging circular stone coping rim & deep emerald circular putting green!
    hb.lathe("granite_carved", gx, gy, 1.24, [(0.86, 0.0), (0.91, 0.045), (0.91, 0.11), (0.82, 0.135), (0.78, 0.10)], segs=24, smooth=False)
    hb.cyl("turf_coastal", gx, gy, 1.32, 0.80, 0.80, 0.06, segs=24, smooth=True)
    # Draping 3D coastal ivy vines down the front-left damp bastion wall
    for ang_iv, sd in ((-2.45, 11), (-1.92, 12), (-1.45, 13), (-2.95, 14)):
        hb.ivy_drape(gx + math.cos(ang_iv) * 0.90, gy + math.sin(ang_iv) * 0.90, 1.26, n_leaves=9, drop=0.42, spread=0.18, out_yaw=ang_iv - math.pi * 0.5, seed=sd)

    # Breakout 03: Concentric Carved Stone Spiral + Brass Cup + Eldritch Pennant!
    hb.cyl("void_dark",    gx, gy, 1.344, 0.066, 0.066, 0.025, segs=16)
    hb.cyl("brass_bright", gx, gy, 1.348, 0.078, 0.078, 0.018, segs=16)
    sp_pts = []
    for i in range(44):
        t = i / 43.0
        ang = t * 2.25 * 2.0 * math.pi
        rad = 0.62 - 0.45 * t
        sp_pts.append((gx + math.cos(ang) * rad, gy + math.sin(ang) * rad, 1.356))
    hb.tube("granite_carved", sp_pts, radius=0.026, segs=6)
    # Slender brass flagstick + coiled nautilus bronze finial + wavy burgundy pennant!
    hb.cyl("brass_aged", gx, gy, 1.90, 0.014, 0.012, 1.12, segs=10)
    # Coiled bronze nautilus shell finial crowning the flagstick
    naut_pts = []
    for i in range(20):
        t = i / 19.0
        ang = t * 1.75 * 2.0 * math.pi
        rad = 0.010 + 0.036 * t
        naut_pts.append((gx + math.cos(ang) * rad, gy, 2.49 + math.sin(ang) * rad))
    hb.tube("brass_bright", naut_pts, radius=lambda t: 0.008 + 0.014 * t, segs=6)
    # Sculpted wavy burgundy triangular pennant (facing toward front-right)
    bp = bmesh.new()
    n_p = 8
    top_f, bot_f, top_b, bot_b = [], [], [], []
    for i in range(n_p + 1):
        t = i / n_p
        px = gx + 0.016 + t * 0.48
        wave = 0.034 * math.sin(t * math.pi * 1.45)
        hh = 0.165 * (1.0 - t)
        zt, zb = 2.38 + hh * 0.42, 2.38 - hh * 1.15
        top_f.append(bp.verts.new((px, gy + wave - 0.008, zt)))
        bot_f.append(bp.verts.new((px, gy + wave - 0.008, zb)))
        top_b.append(bp.verts.new((px, gy + wave + 0.008, zt)))
        bot_b.append(bp.verts.new((px, gy + wave + 0.008, zb)))
    for i in range(n_p):
        bp.faces.new((top_f[i], top_f[i + 1], bot_f[i + 1], bot_f[i]))
        bp.faces.new((top_b[i], bot_b[i], bot_b[i + 1], top_b[i + 1]))
        bp.faces.new((top_f[i], top_b[i], top_b[i + 1], top_f[i + 1]))
        bp.faces.new((bot_f[i], bot_f[i + 1], bot_b[i + 1], bot_b[i]))
    bp.faces.new((top_f[0], bot_f[0], bot_b[0], top_b[0]))
    bp.faces.new((top_f[-1], top_b[-1], bot_b[-1], bot_f[-1]))
    bmesh.ops.recalc_face_normals(bp, faces=bp.faces[:])
    hb._add(bp, "velvet_burgundy", smooth=True)
    # Raised cream ammonite spiral emblem on both sides of pennant
    hb.ammonite_spiral(gx + 0.15, gy + 0.010, 2.34, r_outer=0.056, r_inner=0.009, turns=1.8, tube_r=0.008, rot=(math.pi * 0.5, 0, 0), mk="canvas_cream")
    hb.ammonite_spiral(gx + 0.15, gy + 0.036, 2.34, r_outer=0.056, r_inner=0.009, turns=1.8, tube_r=0.008, rot=(math.pi * 0.5, 0, 0), mk="canvas_cream")

    # =========================================================================
    # C. BREAKOUT 01: CYCLOPEAN TENTACLE ARCHWAY & OPEN BALL TUNNEL
    # =========================================================================
    ax_c, ay_c, az_c = 0.08, -0.02, 0.37
    arot = -0.46
    arm = Euler((0, 0, arot), 'XYZ').to_matrix()
    def aloc(lx, ly, lz):
        p = Vector((ax_c, ay_c, az_c)) + arm @ Vector((lx, ly, lz))
        return (p.x, p.y, p.z)
    # Mossy turf floor running cleanly underneath the open ball tunnel!
    hb.box("turf_coastal", *aloc(0, 0, 0.03), 0.54, 0.92, 0.06, rot=(0, 0, arot), bevel=0.006)
    # Battered inward-leaning side piers (built from individual beveled cyclopean basalt blocks)
    for sgn in (-1.0, 1.0):
        for tier, (lz, bw, bd, bh, lean_in) in enumerate((
            (0.16, 0.48, 0.62, 0.32, 0.00),
            (0.46, 0.44, 0.58, 0.30, 0.05),
            (0.76, 0.38, 0.54, 0.30, 0.11),
        )):
            hb.box("basalt_cyclopean" if tier % 2 == 0 else "granite_plinth",
                   *aloc(sgn * (0.50 - lean_in), 0.0, lz), bw, bd, bh,
                   rot=(0, sgn * -0.14, arot), bevel=0.016)
    # 9 Wedged Voussoir Arch Stones framing the OPEN dark ball tunnel!
    n_v = 9
    for i in range(n_v):
        ang = math.pi * (i + 0.5) / n_v
        vr = 0.46
        vx = math.cos(ang) * vr
        vz = 0.56 + math.sin(ang) * vr
        mk = "basalt_cyclopean" if i % 2 == 0 else "granite_carved"
        hb.box(mk, *aloc(vx, 0.0, vz), 0.24, 0.60, 0.22,
               rot=(0, -(ang - math.pi * 0.5), arot), bevel=0.015)
    # Heavy cyclopean lintel cap over keystone (slightly set back so tentacles grip OVER the front face!)
    hb.box("basalt_cyclopean", *aloc(0.0, 0.03, 1.24), 0.90, 0.52, 0.19, rot=(0, 0, arot), bevel=0.016)
    # Carved Ammonite Spiral Reliefs on 4 front basalt blocks!
    for (lx, ly, lz, sc_r) in ((-0.46, -0.31, 0.48, 0.095), (0.46, -0.31, 0.48, 0.095),
                               (-0.34, -0.30, 0.96, 0.082), (0.34, -0.30, 0.96, 0.082)):
        hb.ammonite_spiral(*aloc(lx, ly, lz), r_outer=sc_r, r_inner=0.014, turns=2.0, tube_r=0.011,
                           rot=(math.pi * 0.5, 0, arot), mk="granite_carved")
    # 4 Organically Coiling Kraken Tentacles gripping tight along the front piers & arching OVER the lintel!
    t_left = [
        aloc(-0.72 + 0.14 * t + 0.08 * math.sin(t * math.pi * 2.2),
             -0.33 - 0.04 * math.sin(t * math.pi * 1.5),
             0.04 + t * 1.08)
        for t in [i / 14.0 for i in range(15)]
    ]
    t_right = [
        aloc(0.72 - 0.14 * t - 0.08 * math.sin(t * math.pi * 2.2),
             -0.33 - 0.04 * math.sin(t * math.pi * 1.5),
             0.04 + t * 1.06)
        for t in [i / 14.0 for i in range(15)]
    ]
    t_top_l = [
        aloc(-0.62 + t * 0.72,
             -0.28 - 0.06 * math.sin(t * math.pi * 1.4),
             1.02 + 0.34 * math.sin(t * math.pi * 0.78) + 0.05 * math.sin(t * math.pi * 2.4))
        for t in [i / 14.0 for i in range(15)]
    ]
    t_top_r = [
        aloc(0.62 - t * 0.68,
             -0.27 - 0.06 * math.sin(t * math.pi * 1.3),
             0.96 + 0.38 * math.sin(t * math.pi * 0.80) - 0.04 * math.cos(t * math.pi * 2.2))
        for t in [i / 14.0 for i in range(15)]
    ]
    out_front = arm @ Vector((0, -1, 0))
    hb.tentacle_with_suckers(t_left,  r_start=0.072, r_end=0.018, sucker_dir=out_front, n_suckers=9)
    hb.tentacle_with_suckers(t_right, r_start=0.072, r_end=0.018, sucker_dir=out_front, n_suckers=9)
    hb.tentacle_with_suckers(t_top_l, r_start=0.058, r_end=0.016, sucker_dir=out_front, n_suckers=7)
    hb.tentacle_with_suckers(t_top_r, r_start=0.056, r_end=0.015, sucker_dir=out_front, n_suckers=7)
    hb.ivy_drape(*aloc(-0.26, -0.27, 1.24), n_leaves=7, drop=0.22, spread=0.20, out_yaw=arot, seed=31)

    # =========================================================================
    # D. BREAKOUT 02: CURVED BALL-BRIDGE, WATER TENTACLES & DEEP-ONE STELE
    # =========================================================================
    b_p0 = Vector((-0.02, -1.16, 0.42))
    b_p1 = Vector(( 1.06, -0.28, 0.54))
    b_dir = (b_p1 - b_p0)
    b_len = math.hypot(b_dir.x, b_dir.y)
    b_ang = math.atan2(b_dir.y, b_dir.x)
    b_side = Vector((-math.sin(b_ang), math.cos(b_ang), 0.0))

    def bridge_pt(t):
        p = b_p0.lerp(b_p1, t)
        p.z += 0.28 * math.sin(math.pi * t)
        return p

    # Graceful arched teak stringers + double curved brass ball-guide handrails!
    for sgn in (-1.0, 1.0):
        st_pts = [tuple(bridge_pt(i / 16.0) + b_side * (sgn * 0.20) - Vector((0, 0, 0.03))) for i in range(17)]
        rl_pts = [tuple(bridge_pt(i / 16.0) + b_side * (sgn * 0.22) + Vector((0, 0, 0.175))) for i in range(17)]
        rm_pts = [tuple(bridge_pt(i / 16.0) + b_side * (sgn * 0.22) + Vector((0, 0, 0.095))) for i in range(17)]
        hb.tube("teak_dark",  st_pts, radius=0.028, segs=6)
        hb.tube("brass_bright", rl_pts, radius=0.017, segs=6)
        hb.tube("brass_aged",   rm_pts, radius=0.011, segs=5)
        for pi in (0.06, 0.28, 0.50, 0.72, 0.94):
            bp = bridge_pt(pi) + b_side * (sgn * 0.22)
            hb.box("varnished_teak", bp.x, bp.y, bp.z + 0.088, 0.034, 0.034, 0.19, rot=(0, 0, b_ang), bevel=0.004)
            if pi in (0.28, 0.72):
                hb.cyl("teak_dark", bp.x, bp.y, 0.5 * (bp.z + 0.12), 0.032, 0.036, bp.z - 0.12, segs=8)
    # 15 Beveled Transverse Teak Deck Planks + Golf Ball cresting the arch!
    for i in range(15):
        t = (i + 0.5) / 15.0
        p = bridge_pt(t)
        slope = -0.28 * math.pi * math.cos(math.pi * t) / b_len
        hb.box("varnished_teak" if i % 2 == 0 else "teak_dark",
               p.x, p.y, p.z, b_len / 15.0 - 0.012, 0.44, 0.034,
               rot=(0, slope, b_ang), bevel=0.005)
    crest_p = bridge_pt(0.46)
    hb.sphere("golf_white", crest_p.x, crest_p.y, crest_p.z + 0.052, 0.036, segs=12, rings=8)
    # Landing stone bank connecting bridge exit cleanly into the right side of the tunnel/green
    hb.box("granite_carved", 1.12, -0.22, 0.40, 0.42, 0.42, 0.24, rot=(0, 0, arot), bevel=0.012)
    hb.box("turf_coastal",   1.12, -0.22, 0.53, 0.36, 0.36, 0.04, rot=(0, 0, arot), bevel=0.005)

    # 2 Emerging Kraken Tentacles bursting ominously from water_abyss!
    wt1 = [(0.82 + 0.09 * math.sin(t * 4.5), -0.98 + 0.08 * math.cos(t * 3.8), 0.16 + t * 0.84) for t in [i / 12.0 for i in range(13)]]
    wt2 = [(0.34 - 0.08 * math.sin(t * 4.0), -1.32 + 0.07 * math.cos(t * 3.5), 0.16 + t * 0.56) for t in [i / 11.0 for i in range(12)]]
    hb.tentacle_with_suckers(wt1, r_start=0.072, r_end=0.014, sucker_dir=Vector((-0.8, -0.6, 0)), n_suckers=9)
    hb.tentacle_with_suckers(wt2, r_start=0.056, r_end=0.012, sucker_dir=Vector((-0.5, -0.8, 0)), n_suckers=7)

    # Barnacled Half-Submerged Deep-One / Cthulhu Idol Stele (X=+1.46, Y=-0.72, facing hero camera!)
    sx_i, sy_i, syaw = 1.46, -0.72, -0.68
    rm_s = Euler((0, 0, syaw), 'XYZ').to_matrix()
    def sloc(lx, ly, lz):
        p = Vector((sx_i, sy_i, 0.16)) + rm_s @ Vector((lx, ly, lz))
        return (p.x, p.y, p.z)
    # Tapered arched basalt tablet (seamless vertical tombstone arch matching front face!)
    hb.box("basalt_cyclopean", *sloc(0, 0, 0.34), 0.44, 0.18, 0.62, rot=(0, 0, syaw), bevel=0.016)
    hb.cyl("basalt_cyclopean", *sloc(0, 0, 0.64), 0.22, 0.22, 0.18, segs=18, rot=(math.pi * 0.5, 0, syaw), smooth=True)
    # Sculpted 3D Lovecraftian Deep-One / Cthulhu bearded-tentacle head relief!
    hb.sphere("granite_carved", *sloc(0, -0.095, 0.54), 0.115, sx=0.92, sy=0.55, sz=1.12, segs=12, rings=8, rot=(0, 0, syaw))
    # Heavy brow ridge & deep recessed eye sockets (NO All-Seeing Eye!)
    hb.box("basalt_cyclopean", *sloc(0, -0.145, 0.585), 0.16, 0.045, 0.036, rot=(0, 0, syaw), bevel=0.008)
    for sgn in (-1.0, 1.0):
        hb.sphere("void_dark", *sloc(sgn * 0.044, -0.148, 0.552), 0.022, sx=1.1, sy=0.45, sz=0.72, segs=8, rings=5, rot=(0, 0, syaw))
    # 5 Fanning sculpted facial beard tentacles curling down tablet face
    for fi in range(-2, 3):
        f_pts = [sloc(fi * 0.030 + 0.018 * math.sin(t * 4.2 + fi), -0.135 - 0.018 * math.sin(t * math.pi), 0.49 - t * 0.22)
                 for t in [j / 7.0 for j in range(8)]]
        hb.tube("verdigris_tentacle", f_pts, radius=lambda t: 0.022 * (1.0 - 0.62 * t), segs=5)
    # Clustered coastal barnacles around waterline!
    for (lx, ly, lz, br) in ((-0.16, -0.10, 0.18, 0.034), (-0.11, -0.11, 0.24, 0.026), (0.14, -0.10, 0.19, 0.036),
                             (0.18, -0.09, 0.27, 0.024), (0.04, -0.11, 0.15, 0.030), (-0.21, -0.06, 0.22, 0.028)):
        hb.barnacle(*sloc(lx, ly, lz), r_base=br, h=br * 0.95, rot=(math.pi * 0.45, rng.uniform(-0.2, 0.2), syaw))

    # =========================================================================
    # E. TILTED CYCLOPEAN COASTAL LIGHTHOUSE-OBELISK (X=+0.58, Y=+0.86)
    # =========================================================================
    lx_t, ly_t = 0.58, 0.86
    tilt_l = (0.045, -0.062, 0.0)  # Subtle non-Euclidean ~3.5° Lovecraftian lean!
    # Broad mossy stepped basalt plinth rising behind the archway
    hb.box("basalt_cyclopean", lx_t, ly_t, 0.72, 1.32, 1.24, 0.72, bevel=0.022)
    hb.box("granite_plinth",   lx_t, ly_t, 1.12, 1.12, 1.06, 0.20, bevel=0.018)
    # Tapered gently tilted octagonal cyclopean tower shaft (Z = 1.20..2.40)
    tower_prof = [
        (0.46, 0.0), (0.44, 0.28), (0.39, 0.30), (0.36, 0.62),
        (0.32, 0.64), (0.29, 0.96), (0.26, 0.98), (0.24, 1.20),
    ]
    hb.lathe("basalt_cyclopean", lx_t, ly_t, 1.20, tower_prof, segs=8, smooth=False, tilt=tilt_l)
    # 2 Coiling verdigris tentacles hugging the lower lighthouse shaft!
    lt1 = [(lx_t + math.cos(t * 5.2) * (0.47 - 0.14 * t), ly_t + math.sin(t * 5.2) * (0.47 - 0.14 * t), 1.02 + t * 0.86)
           for t in [i / 14.0 for i in range(15)]]
    lt2 = [(lx_t + math.cos(t * 4.8 + math.pi) * (0.48 - 0.16 * t), ly_t + math.sin(t * 4.8 + math.pi) * (0.48 - 0.16 * t), 0.96 + t * 0.76)
           for t in [i / 12.0 for i in range(13)]]
    hb.tentacle_with_suckers(lt1, r_start=0.058, r_end=0.014, sucker_dir=Vector((-0.6, -0.8, 0)), n_suckers=8)
    hb.tentacle_with_suckers(lt2, r_start=0.052, r_end=0.013, sucker_dir=Vector((0.6, -0.8, 0)), n_suckers=7)
    hb.ivy_drape(lx_t - 0.48, ly_t - 0.42, 1.22, n_leaves=9, drop=0.34, spread=0.22, out_yaw=-0.6, seed=41)
    hb.ivy_drape(lx_t + 0.18, ly_t - 0.54, 1.18, n_leaves=7, drop=0.28, spread=0.18, out_yaw=0.1, seed=42)

    # Gallery deck, iron railing, warm amber beacon room & curved verdigris cupola!
    rm_l = Euler(tilt_l, 'XYZ').to_matrix()
    def tloc(lx, ly, lz):
        p = Vector((lx_t, ly_t, 1.20)) + rm_l @ Vector((lx, ly, lz))
        return (p.x, p.y, p.z)
    hb.lathe("granite_carved", lx_t, ly_t, 1.20, [(0.24, 1.14), (0.35, 1.20), (0.36, 1.28), (0.33, 1.30)], segs=8, smooth=False, tilt=tilt_l)
    # Iron gallery ring + 8 vertical balusters
    gal_r = [tloc(math.cos(2 * math.pi * i / 16) * 0.335, math.sin(2 * math.pi * i / 16) * 0.335, 1.43) for i in range(16)]
    hb.tube("iron_forged", gal_r, radius=0.011, segs=5, closed=True)
    for k in range(8):
        a = k * math.pi * 0.25
        hb.cyl("iron_forged", *tloc(math.cos(a) * 0.335, math.sin(a) * 0.335, 1.365), 0.009, 0.009, 0.14, segs=5, rot=tilt_l)
        # Lantern room iron mullions
        hb.cyl("iron_forged", *tloc(math.cos(a) * 0.215, math.sin(a) * 0.215, 1.44), 0.012, 0.012, 0.30, segs=5, rot=tilt_l)
    # Warm glowing amber lighthouse beacon core!
    hb.cyl("lantern_glow", *tloc(0, 0, 1.44), 0.175, 0.175, 0.27, segs=8, rot=tilt_l)
    # Smooth curved verdigris copper cupola dome + brass finial spire
    cup_prof = [(0.28, 1.58), (0.26, 1.63), (0.20, 1.72), (0.11, 1.79), (0.04, 1.83)]
    hb.lathe("verdigris_tentacle", lx_t, ly_t, 1.20, cup_prof, segs=16, smooth=True, tilt=tilt_l)
    hb.sphere("brass_aged", *tloc(0, 0, 1.84), 0.042, segs=10, rings=7)
    hb.cyl("brass_bright",  *tloc(0, 0, 1.94), 0.012, 0.003, 0.18, segs=6, rot=tilt_l)

    # =========================================================================
    # F. ORGANIC ISLAND INTEGRATION: 14 LUSH 3D IVY VINES & 10 FERN TUFTS
    # =========================================================================
    ivy_specs = [
        # Outer front-left & front-right plinth retaining wall vines spilling over coping!
        ([(-1.93, -1.45, 0.06), (-1.94, -0.95, 0.24), (-1.92, -0.45, 0.39), (-1.78, -0.18, 0.40)], (-1, 0, 0.30), 1.06, 601),
        ([(-1.62, -1.93, 0.06), (-1.18, -1.94, 0.24), (-0.72, -1.92, 0.39), (-0.52, -1.78, 0.40)], (0, -1, 0.30), 1.08, 602),
        ([(0.24,  -1.93, 0.06), (0.76,  -1.94, 0.24), (1.28,  -1.92, 0.39), (1.56,  -1.80, 0.40)], (0, -1, 0.30), 1.06, 603),
        ([(1.93,  -1.35, 0.06), (1.94,  -0.78, 0.24), (1.92,  -0.22, 0.39), (1.78,   0.04, 0.40)], (1, 0, 0.30), 1.06, 604),
        ([(-1.93,  0.42, 0.06), (-1.94,  1.05, 0.26), (-1.88,  1.58, 0.39)], (-1, 0, 0.30), 1.04, 605),
        ([(1.93,   0.52, 0.06), (1.94,   1.18, 0.26), (1.88,   1.68, 0.39)], (1, 0, 0.30), 1.04, 606),
        ([(-1.25,  1.93, 0.06), (-0.55,  1.94, 0.26), (0.12,   1.90, 0.39)], (0, 1, 0.30), 1.04, 607),
        ([(0.72,   1.93, 0.06), (1.35,   1.94, 0.26), (1.72,   1.84, 0.39)], (0, 1, 0.30), 1.02, 608),
        # Cascading emerald ivy wrapping cylindrical upper putting green bastion!
        ([(-1.54,  0.54, 0.42), (-1.56,  0.72, 0.78), (-1.52,  0.96, 1.14), (-1.38,  1.18, 1.32)], (-0.95, -0.30, 0.20), 1.02, 609),
        ([(-1.26,  0.14, 0.42), (-1.12,  0.04, 0.78), (-0.94,  0.02, 1.16), (-0.72,  0.06, 1.32)], (-0.55, -0.82, 0.20), 1.00, 610),
        ([(-0.46,  0.02, 0.42), (-0.26,  0.14, 0.80), (-0.08,  0.34, 1.16)], (0.45, -0.85, 0.20), 0.94, 611),
        # Creeping coastal ivy climbing lighthouse base & wrapping cyclopean archway shoulders!
        ([(0.10,   0.38, 0.44), (0.14,   0.46, 0.86), (0.24,   0.56, 1.24), (0.34,   0.64, 1.62)], (-0.7, -0.7, 0.22), 0.94, 612),
        ([(1.12,   0.34, 0.44), (1.06,   0.52, 0.86), (0.94,   0.68, 1.28), (0.82,   0.78, 1.68)], (0.75, -0.65, 0.22), 0.94, 613),
        # Lush corner moss-ivy spilling onto front-left starter plaza!
        ([(-1.82, -1.78, 0.39), (-1.58, -1.66, 0.40), (-1.42, -1.48, 0.40)], (0, 0, 1.0), 0.96, 614),
    ]
    for pts, nrm_v, sc, sd in ivy_specs:
        hb.ivy_vine(pts, normal_dir=nrm_v, leaf_scale=sc, seed=sd, leaf_density=3)
    for fi, (fx, fy, sc) in enumerate((
        (-1.82, -1.82, 1.02), (0.04, -1.84, 0.94), (1.82, -1.82, 1.02),
        (-1.84, -0.58, 0.96), (-1.84, 0.72, 0.98), (1.84, -0.52, 0.96), (1.84, 0.74, 0.98),
        (-1.82,  1.82, 1.02), (1.82,  1.82, 1.02), (0.04,  1.84, 0.94),
    )):
        hb.fern_tuft(fx, fy, 0.04, scale=sc, seed=650 + fi)

    mesh = bpy.data.meshes.new("MiniGolf_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("MiniGolf_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_mini_golf(obj, mats, tex_size=2048):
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
    img_target = bpy.data.images.new("MiniGolfBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao     = bpy.data.images.new("MiniGolfBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
    img_nodes  = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = img_target
        m.node_tree.nodes.active = n
        img_nodes[mk] = n

    def read_img(img):
        arr = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        return arr.reshape((img.size[1], img.size[0], 4))

    def bake_pass(bt, spp=1, t=None):
        ti = t if t is not None else img_target
        for n in img_nodes.values():
            n.image = ti
        scene.cycles.samples = spp
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt, margin=6 if ti.size[0] >= 2048 else 4, use_clear=True)
        return read_img(ti).copy()

    saved_metal = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_metal[mk] = bsdf.inputs['Metallic'].default_value
        bsdf.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    img_target.colorspace_settings.name = 'Non-Color'
    base_lin = bake_pass('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = saved_metal[mk]

    rough_lin = bake_pass('ROUGHNESS')

    saved_emit = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_emit[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT')

    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        col, strg = saved_emit[mk]
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = strg
    emit_lin = bake_pass('EMIT')

    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL')

    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 6
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 0.78
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_raw = bake_pass('EMIT', 3, img_ao)
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ao_nodes[mk])
        col, strg = saved_emit[mk]
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = strg

    ao_s = np.clip(ao_raw[:, :, 0], 0.0, 1.0)
    ao_u = np.repeat(np.repeat(ao_s, 2, axis=0), 2, axis=1)
    p = np.pad(ao_u, 1, mode='edge')
    ao_v = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] +
             p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] +
             p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]

    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(base_lin[:, :, :3] * (0.22 + 0.78 * np.power(ao_v, 1.44)), 0, 1), 1 / 2.04) * 0.88, 0, 0.88)

    r_ch = np.clip(rough_lin[:, :, 0:1], 0.08, 1.0)
    m_ch = np.clip(metal_lin[:, :, 0:1], 0.0, 1.0)
    gl = np.power(1.0 - r_ch, 1.75)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.34 * (1 - m_ch) + np.power(np.clip(base_lin[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * m_ch) * (0.35 + 0.65 * ao_v), 0, 0.92)

    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(normal_arr[:, :, :3], 0, 1)

    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(emit_lin[:, :, :3] * 0.56, 0, 1), 1 / 2.05), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)

    def save_w(arr, fn, q=92):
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

    p_alb = save_w(alb, "mini-golf-albedo.webp", 92)
    p_nrm = save_w(nrm, "mini-golf-normal.webp", 96)
    p_spc = save_w(spc, "mini-golf-spec.webp", 88)
    p_emi = save_w(emi, "mini-golf-emissive.webp", 88)
    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    bm_m = bpy.data.materials.new("MiniGolf_Baked_PBR")
    bm_m.use_nodes = True
    nt = bm_m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    def lt(p_path, nc):
        im = bpy.data.images.load(p_path)
        im.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn
    links.new(lt(p_alb, False).outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.95
    links.new(lt(p_nrm, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(p_spc, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], bsdf.inputs['Roughness'])
    links.new(lt(p_emi, False).outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.45
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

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
    add_l("Sun",  'SUN',  3.4, (1.0, 0.93, 0.82), (5, -6, 7), (48, 12, 36))
    add_l("Fill", 'AREA', 125, (0.66, 0.80, 0.96), (-5.2, -3.5, 4.4), (60, 0, -64), 5.5)
    add_l("Rim",  'AREA', 110, (1.0, 0.84, 0.64), (2.5, 5.5, 4.0), (118, 0, 15), 4.8)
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
    cd.ortho_scale = 5.95
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0, 0.0, 1.34))
    cp = ic + Vector((-5.6, -6.2, 4.2)).normalized() * 12.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-miniGolf.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 3/4 Hero Preview
    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((-5.15, -5.85, 3.85))
    co.rotation_euler = (Vector((0, 0.05, 1.28)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "mini_golf_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout 01: Cyclopean Tentacle Archway & Ball Tunnel
    cd.lens = 46
    co.location = Vector((-1.65, -2.55, 1.55))
    co.rotation_euler = (Vector((0.08, 0.0, 0.96)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "mini_golf_arch_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout 02: Abyssal Tide-Pool, Bridge, Tentacles & Deep-One Stele
    co.location = Vector((0.35, -3.15, 1.65))
    co.rotation_euler = (Vector((0.88, -0.76, 0.48)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "mini_golf_pool_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout 03: Putter Rack, Scoreboard, Spiral Green, Pennant & Lighthouse
    co.location = Vector((-3.55, -2.65, 2.55))
    co.rotation_euler = (Vector((-0.42, 0.42, 1.32)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "mini_golf_green_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp = os.path.join(BLENDER_DIR, "mini-golf.blend")
    gp = os.path.join(BLENDER_DIR, "mini-golf.glb")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=bp, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=gp, export_format='GLB', use_selection=False)

    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    pos_l, nrm_l, uv_l, idx_l = [], [], [], []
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
            nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
            k = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vm.get(k)
            if idx is None:
                idx = len(pos_l) // 3
                vm[k] = idx
                pos_l.extend((px, py, pz))
                nrm_l.extend((nx, ny, nz))
                uv_l.extend((u, vv))
            vo.append(idx)
        a, b, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
        e1 = (pos_l[b] - pos_l[a], pos_l[b + 1] - pos_l[a + 1], pos_l[b + 2] - pos_l[a + 2])
        e2 = (pos_l[d] - pos_l[a], pos_l[d + 1] - pos_l[a + 1], pos_l[d + 2] - pos_l[a + 2])
        cx, cy, cz = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
        na = (nrm_l[a] + nrm_l[b] + nrm_l[d], nrm_l[a + 1] + nrm_l[b + 1] + nrm_l[d + 1], nrm_l[a + 2] + nrm_l[b + 2] + nrm_l[d + 2])
        if cx * na[0] + cy * na[1] + cz * na[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        idx_l.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {
            "name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0,
            "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1,
            "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True,
        }

    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1],
        "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "mini_golf_baked_hero", "id": "mini_golf_baked_hero", "uniqueId": 5701,
            "ambient": [0, 0, 0], "diffuse": [0.74, 0.72, 0.70], "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 1.0, 1.0], "specularPower": 36, "alpha": 1, "backFaceCulling": True,
            "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("mini-golf-albedo.webp"),
            "bumpTexture": ts("mini-golf-normal.webp", 0.9),
            "specularTexture": ts("mini-golf-spec.webp"),
            "emissiveTexture": ts("mini-golf-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "mini_golf_hero_baked", "id": "mini_golf_hero_baked", "uniqueId": 5702,
            "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1],
            "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": True,
            "receiveShadows": True, "visibility": 1,
            "materialId": "mini_golf_baked_hero", "materialUniqueId": 5701,
            "positions": pos_l, "normals": nrm_l, "uvs": uv_l, "indices": idx_l,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pos_l) // 3, "indexStart": 0, "indexCount": len(idx_l)}],
        }],
        "lights": [], "cameras": [],
    }
    op = os.path.join(MODELS_DIR, "mini-golf.babylon")
    with open(op, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    print(f"[HERO MINI-GOLF v1 -> mini-golf.babylon] draw_calls=1, verts={len(pos_l)//3}, tris={len(idx_l)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_mini_golf_geometry(mats)
    bake_and_export_mini_golf(obj, mats, 2048)


if __name__ == "__main__":
    main()
