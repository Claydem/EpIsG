"""Hero Abyssal Coastal Observatory & Lookout 'Смотровая площадка' (lookout, 2x2 tiles, v1) — Exact 1:1 Match to assets/concepts/lookout-spec.png!

Pure Lovecraftian sunken-city / Deep One coastal aesthetic (ZERO All-Seeing Eyes, ZERO Masonic compasses!):
- A. Two-tier weathered granite & cyclopean basalt belvedere plinth (X, Y in [-1.96, +1.96], Z=0..1.08):
  * Damp mossy base skirt, lower front-left flagstone landing (Z=0..0.34), OPEN 6-step granite
    staircase ascending cleanly from front-left (X in [-1.62, -0.82]) up to elevated terrace (Z=1.08)
  * Elevated rear rectangular deck + projecting semicircular front-right bastion balcony
    (center (0.58, -0.78), R=1.06) with staggered beveled ashlar masonry & coping rim
  * Breakout 03: Recessed iron-barred sea grotto centered under the front balcony (X=0.58, Y=-1.76)
    with dark cavern recess, 9 wedged voussoirs, 7 vertical forged-iron bars, barnacles & twin
    curling verdigris kraken tentacles with suction cups
- B. Wrought-iron balcony railings with curved scroll rings & 7 stone/verdigris newel posts topped
  by sculpted coiled bronze tentacle / nautilus finials
- C. Breakout 03: Inlaid circular bronze Kraken / Leviathan floor medallion (X=0.28, Y=-0.56, Z=1.096)
  with 8 sinuous radiating bronze tentacles & raised runic border
- D. Breakout 01: Large brass coastal telescope on a carved basalt star-glyph pedestal with geared
  azimuth yoke & angled bronze horizon reef-map plaque
- E. Breakout 02: Rear varnished-teak viewing pavilion with tripartite arched fascia, interior bench,
  twin warm amber hanging lanterns, flared bellcast verdigris-copper roof with standing seams,
  corner spikes & sculpted 3D brass celestial astrolabe / armillary finial
- 2K Cycles procedural PBR bake (lookout-albedo/normal/spec/emissive.webp) -> 1 draw call (.babylon)
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Abyssal Coastal Observatory)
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

    # 1. Warm Mediterranean Golden Travertine-Sandstone & Weathered Coastal Limestone (blends naturally with green island!)
    for vname, c0, c1, c2, mossy, b_str, rough in (
        ("granite_plinth",   (0.172, 0.144, 0.100), (0.325, 0.276, 0.198), (0.455, 0.396, 0.296), True,  0.54, 0.86),
        ("granite_paving",   (0.158, 0.134, 0.096), (0.298, 0.256, 0.188), (0.422, 0.370, 0.280), True,  0.46, 0.84),
        ("granite_carved",   (0.196, 0.166, 0.118), (0.358, 0.308, 0.228), (0.492, 0.432, 0.334), False, 0.40, 0.80),
        ("granite_moss",     (0.052, 0.138, 0.038), (0.118, 0.242, 0.064), (0.205, 0.335, 0.102), True,  0.60, 0.88),
        ("basalt_cyclopean", (0.098, 0.094, 0.076), (0.202, 0.190, 0.152), (0.312, 0.292, 0.236), True,  0.58, 0.80),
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
                (0.28, (0.118, 0.184, 0.072)),
                (0.52, (1.0, 1.0, 1.0)),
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
        add_bump(nodes, links, mb.outputs['Result'], bsdf, strength=b_str, dist=0.015)

    # Lush Mediterranean Emerald Coastal Ivy Foliage, Woody Vine Stems & Fern Tufts
    for fname, c0, c1, c2, rough, b_str in (
        ("ivy_leaf",   (0.058, 0.168, 0.042), (0.138, 0.312, 0.076), (0.238, 0.422, 0.118), 0.50, 0.28),
        ("fern_blade", (0.066, 0.188, 0.045), (0.158, 0.342, 0.082), (0.268, 0.452, 0.128), 0.56, 0.32),
        ("ivy_stem",   (0.058, 0.046, 0.026), (0.112, 0.090, 0.050), (0.168, 0.135, 0.076), 0.84, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.68, dist=0.22)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.18, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # 2. Oxidized Verdigris Copper & Barnacle/Sucker Accent
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=10.0, rough=0.68, dist=0.32)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
    mc = nodes.new('ShaderNodeMix')
    mc.data_type = 'FLOAT'
    mc.inputs['Factor'].default_value = 0.36
    links.new(nc1.outputs['Fac'], mc.inputs['A'])
    links.new(nc2.outputs['Fac'], mc.inputs['B'])
    rp = add_ramp(nodes, links, mc.outputs['Result'], [
        (0.20, (0.042, 0.092, 0.082)),
        (0.48, (0.092, 0.205, 0.178)),
        (0.76, (0.158, 0.315, 0.268)),
        (0.92, (0.210, 0.365, 0.308)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.62
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, mc.outputs['Result'], bsdf, strength=0.30, dist=0.012)

    m, nt, nodes, links, bsdf, tc = make_base("tentacle_sucker")
    ns = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=7.0, rough=0.70)
    rp = add_ramp(nodes, links, ns.outputs['Fac'], [(0.22, (0.19, 0.21, 0.18)), (0.80, (0.35, 0.36, 0.31))])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.12
    bsdf.inputs['Roughness'].default_value = 0.72
    add_bump(nodes, links, ns.outputs['Fac'], bsdf, strength=0.30, dist=0.010)

    # 3. Varnished Teak & Dark Teak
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

    # 4. Tarnished Brass, Bright Brass, Forged Iron & Void Dark
    for mname, c0, c1, met, rough, b_str in (
        ("brass_aged",   (0.24, 0.175, 0.068), (0.52, 0.395, 0.165), 0.88, 0.36, 0.24),
        ("brass_bright", (0.34, 0.255, 0.105), (0.68, 0.530, 0.235), 0.90, 0.26, 0.16),
        ("iron_forged",  (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=8.0, rough=0.66, dist=0.14)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.010, 0.012, 0.014, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.94

    # Rich Warm Honey-Amber Hanging Pavilion Lantern Glow (NO white AgX burnout!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.60, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.48, 0.08, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.10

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

    def tentacle_with_suckers(self, pts, r_start=0.062, r_end=0.014, sucker_dir=Vector((0, -1, 0)), n_suckers=8):
        self.tube("verdigris_copper", pts, radius=lambda t: r_start * math.pow(1.0 - t, 0.78) + r_end * t, segs=8)
        vecs = [Vector(p) for p in pts]
        for i in range(n_suckers):
            t = 0.14 + 0.74 * (i / max(1, n_suckers - 1))
            fi = t * (len(vecs) - 1)
            i0 = min(len(vecs) - 2, int(fi))
            p = vecs[i0].lerp(vecs[i0 + 1], fi - i0)
            tang = (vecs[i0 + 1] - vecs[i0]).normalized()
            rl = r_start * math.pow(1.0 - t, 0.78) + r_end * t
            sd = sucker_dir - tang * sucker_dir.dot(tang)
            sd = sd.normalized() if sd.length > 1e-4 else Vector((0, -1, 0))
            sp = p + sd * (rl * 0.90)
            self.sphere("tentacle_sucker", sp.x, sp.y, sp.z, max(0.010, rl * 0.42), sz=0.72, segs=6, rings=5)

    def newel_post_tentacle(self, cx, cy, z_base, height=0.52, yaw=0.0):
        self.box("granite_plinth", cx, cy, z_base + 0.04, 0.19, 0.19, 0.08, bevel=0.008)
        self.box("verdigris_copper", cx, cy, z_base + height * 0.50, 0.14, 0.14, height * 0.84, bevel=0.009)
        self.box("granite_carved", cx, cy, z_base + height - 0.02, 0.19, 0.19, 0.06, bevel=0.008)
        # Coiled bronze nautilus / tentacle finial crowning each railing newel!
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        pts = []
        for i in range(14):
            t = i / 13.0
            ang = t * 1.65 * 2.0 * math.pi
            rad = 0.072 * (1.0 - 0.70 * t)
            lp = Vector((math.cos(ang) * rad, 0.0, 0.08 + math.sin(ang) * rad))
            wp = Vector((cx, cy, z_base + height + 0.01)) + rm @ lp
            pts.append((wp.x, wp.y, wp.z))
        self.tube("verdigris_copper", pts, radius=lambda t: 0.032 * (1.0 - 0.62 * t), segs=6)

    def iron_railing_run(self, p0, p1, z_base, h=0.48, step=0.145):
        v0, v1 = Vector((p0[0], p0[1], z_base)), Vector((p1[0], p1[1], z_base))
        length = (v1 - v0).length
        if length < 0.08:
            return
        self.tube("iron_forged", [v0 + Vector((0, 0, 0.06)), v1 + Vector((0, 0, 0.06))], radius=0.014, segs=5)
        self.tube("iron_forged", [v0 + Vector((0, 0, h)), v1 + Vector((0, 0, h))], radius=0.020, segs=6)
        n = max(1, int(round(length / step)))
        for i in range(1, n):
            bp = v0.lerp(v1, i / n)
            self.cyl("iron_forged", bp.x, bp.y, z_base + h * 0.52, 0.009, 0.009, h - 0.06, segs=5)
            if i % 2 == 1:
                self.sphere("iron_forged", bp.x, bp.y, z_base + h * 0.52, 0.028, sx=0.6, sy=0.6, sz=1.5, segs=7, rings=5)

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

    def hanging_lantern(self, bx, by, bz):
        self.cyl("iron_forged", bx, by, bz + 0.14, 0.009, 0.009, 0.18, segs=6)
        self.lathe("brass_aged", bx, by, bz + 0.03, [(0.085, 0.0), (0.068, 0.030), (0.028, 0.056), (0.014, 0.070)], segs=8)
        self.lathe("brass_aged", bx, by, bz - 0.12, [(0.038, 0.0), (0.066, 0.022), (0.076, 0.032)], segs=8)
        self.cyl("lantern_glow", bx, by, bz - 0.025, 0.050, 0.056, 0.12, segs=8)
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            self.cyl("iron_forged", bx + math.cos(a) * 0.062, by + math.sin(a) * 0.062, bz - 0.025, 0.008, 0.008, 0.14, segs=5)


# ---------------------------------------------------------------------------
# 3. Assemble 'Смотровая площадка' (lookout, 2x2) 1:1 from lookout-spec.png
# ---------------------------------------------------------------------------
def build_lookout_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1924)

    # =========================================================================
    # A. TWO-TIER GRANITE/BASALT BELVEDERE PLINTH (2x2: X, Y in [-1.96, +1.96])
    # =========================================================================
    hb.box("granite_moss", 0.0, 0.0, 0.048, 3.92, 3.92, 0.096, bevel=0.012)
    # Lower front-left landing pad (X in [-1.90, -0.25], Y in [-1.90, -0.92], Z=0..0.34)
    hb.box("granite_plinth", -1.075, -1.41, 0.19, 1.65, 0.98, 0.28, bevel=0.010)
    # Main upper terrace rear block (X in [-1.88, +1.88], Y in [-0.36, +1.88], Z=0..1.08)
    hb.box("granite_plinth", 0.0, 0.76, 0.58, 3.76, 2.24, 0.98, bevel=0.012)
    # Front-right upper terrace supporting semicircular balcony (X in [-0.58, +1.78], Y in [-0.95, -0.36])
    hb.box("granite_plinth", 0.60, -0.66, 0.58, 2.36, 0.60, 0.98, bevel=0.012)
    # Semicircular projecting front-right bastion balcony (center (0.58, -0.78), R=1.06, Z=0.08..1.08)
    bcx, bcy, b_rad = 0.58, -0.78, 1.06
    hb.cyl("basalt_cyclopean", bcx, bcy, 0.58, b_rad, b_rad, 0.98, segs=26, smooth=False)
    # Staggered organic weathered stone ashlar bands around curved bastion exterior
    for course, (zc, hc, off) in enumerate(((0.24, 0.22, 0.0), (0.52, 0.24, 0.14), (0.82, 0.24, 0.07))):
        for i in range(14):
            a = -math.pi + (i + 0.5) / 14.0 * math.pi + off * 0.2
            bx = bcx + math.cos(a) * (b_rad + 0.01 + rng.uniform(-0.008, 0.010))
            by = bcy + math.sin(a) * (b_rad + 0.01 + rng.uniform(-0.008, 0.010))
            if abs(bx - bcx) < 0.36 and zc < 0.78:
                continue  # Keep recessed grotto opening clean!
            rv = rng.random()
            mk = "granite_carved" if rv < 0.34 else ("basalt_cyclopean" if rv > 0.72 else "granite_plinth")
            hb.box(mk, bx, by, zc, 0.095, 0.26, hc, rot=(0, 0, a), bevel=0.010)
    # Overhanging semicircular coping rim + upper flagstones
    hb.lathe("granite_carved", bcx, bcy, 1.00, [(b_rad + 0.02, 0.0), (b_rad + 0.08, 0.04), (b_rad + 0.08, 0.09), (b_rad - 0.04, 0.11)], segs=26, smooth=False)
    hb.cyl("granite_paving", bcx, bcy, 1.06, b_rad - 0.02, b_rad - 0.02, 0.06, segs=26, smooth=False)

    # Outer organic hand-laid ashlar stone perimeter on left/rear/right vertical walls
    for course, (zc, hc, off) in enumerate(((0.26, 0.24, 0.0), (0.56, 0.26, 0.22), (0.86, 0.24, 0.11))):
        for i in range(8):
            p = max(-1.68, min(1.68, -1.86 + (i + 0.5) * 0.465 + off * 0.18))
            for s_idx in range(3):
                rv = rng.random()
                mk = "granite_carved" if rv < 0.38 else ("basalt_cyclopean" if rv > 0.76 else "granite_plinth")
                jit = rng.uniform(-0.008, 0.010)
                if s_idx == 0 and p > -0.32:
                    hb.box(mk, -1.88 - jit, p, zc, 0.095, 0.44, hc, bevel=0.010)
                elif s_idx == 1 and p > -0.32:
                    hb.box(mk,  1.88 + jit, p, zc, 0.095, 0.44, hc, bevel=0.010)
                elif s_idx == 2:
                    hb.box(mk, p, 1.88 + jit, zc, 0.44, 0.095, hc, bevel=0.010)
    # Upper rectangular coping trim & beveled flagstone paving
    for i in range(8):
        p = -1.64 + i * 0.468
        hb.box("granite_carved", p, 1.84, 1.06, 0.44, 0.18, 0.085, bevel=0.010)
        if p > -0.30:
            hb.box("granite_carved", -1.84, p, 1.06, 0.18, 0.44, 0.085, bevel=0.010)
            hb.box("granite_carved",  1.84, p, 1.06, 0.18, 0.44, 0.085, bevel=0.010)
    for ix in range(8):
        for iy in range(8):
            fx = -1.52 + ix * 0.434 + rng.uniform(-0.005, 0.005)
            fy = -1.52 + iy * 0.434 + rng.uniform(-0.005, 0.005)
            if fy > -0.32:
                hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth", fx, fy, 1.076, 0.408, 0.408, 0.036, bevel=0.008)
            elif fx < -0.34 and fy < -0.98:
                hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth", fx, fy, 0.335, 0.408, 0.408, 0.036, bevel=0.008)

    # Open 6-Step Granite Staircase on Front-Left (X in [-1.58, -0.78], Y from -1.54 up to -0.34!)
    n_st = 6
    sy0, sy1 = -1.54, -0.34
    dy_s = (sy1 - sy0) / n_st
    dz_s = (1.08 - 0.34) / n_st
    for s in range(n_st):
        sy = sy0 + (s + 0.5) * dy_s
        sh = 0.34 + (s + 1) * dz_s
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth", -1.18, sy, sh * 0.5, 0.80, dy_s + 0.015, sh, bevel=0.008)
    # Stepped cheek walls flanking stairs
    for sx_c in (-1.66, -0.70):
        hb.box("granite_plinth", sx_c, -0.94, 0.48, 0.16, 1.24, 0.94, bevel=0.012)
        hb.box("granite_carved", sx_c, -0.94, 0.90, 0.20, 1.28, 0.075, rot=(0.54, 0, 0), bevel=0.010)
    # Bottom stair corner bollards
    hb.box("granite_plinth", -1.66, -1.58, 0.48, 0.24, 0.24, 0.32, bevel=0.010)
    hb.box("granite_plinth", -0.70, -1.58, 0.48, 0.24, 0.24, 0.32, bevel=0.010)

    # Breakout 03: Recessed Iron-Barred Sea Grotto under Front Balcony (X=0.58, Y=-1.80)
    gx_g, gy_g = bcx, bcy - b_rad
    # Dark cavern recess pushed cleanly BEHIND the iron bars!
    hb.box("void_dark", gx_g, gy_g + 0.14, 0.42, 0.64, 0.14, 0.68, bevel=0.0)
    hb.box("granite_moss", gx_g, gy_g - 0.02, 0.10, 0.78, 0.18, 0.08, bevel=0.008)
    # 9 Wedged basalt voussoir arch stones framing grotto opening
    for i in range(9):
        ang = math.pi * (i + 0.5) / 9.0
        hb.box("basalt_cyclopean" if i % 2 == 0 else "granite_carved",
               gx_g + math.cos(ang) * 0.38, gy_g - 0.02, 0.42 + math.sin(ang) * 0.38,
               0.18, 0.18, 0.18, rot=(0, -(ang - math.pi * 0.5), 0), bevel=0.012)
    # Forged-iron vertical bars + crossbars clearly visible IN FRONT of dark recess!
    for bi in range(7):
        bx_i = gx_g - 0.24 + bi * 0.08
        bh_i = 0.34 + 0.30 * math.sqrt(max(0.0, 1.0 - ((bx_i - gx_g) / 0.32) ** 2))
        hb.cyl("iron_forged", bx_i, gy_g - 0.015, 0.12 + bh_i * 0.5, 0.015, 0.015, bh_i, segs=6)
    hb.box("iron_forged", gx_g, gy_g - 0.015, 0.28, 0.60, 0.032, 0.032, bevel=0.004)
    hb.box("iron_forged", gx_g, gy_g - 0.015, 0.46, 0.58, 0.032, 0.032, bevel=0.004)
    # Twin curling verdigris kraken tentacles flanking the iron-barred grotto!
    gt_l = [(gx_g - 0.44 - 0.08 * math.sin(t * 3.8), gy_g - 0.06 - 0.05 * math.sin(t * math.pi), 0.10 + t * 0.66) for t in [i / 10.0 for i in range(11)]]
    gt_r = [(gx_g + 0.44 + 0.08 * math.sin(t * 3.8), gy_g - 0.06 - 0.05 * math.sin(t * math.pi), 0.10 + t * 0.64) for t in [i / 10.0 for i in range(11)]]
    hb.tentacle_with_suckers(gt_l, r_start=0.060, r_end=0.014, sucker_dir=Vector((0, -1, 0)), n_suckers=7)
    hb.tentacle_with_suckers(gt_r, r_start=0.060, r_end=0.014, sucker_dir=Vector((0, -1, 0)), n_suckers=7)
    # Clustered pale barnacles near damp grotto sill
    for (bx_b, bz_b, br_b) in ((-0.34, 0.15, 0.028), (-0.28, 0.21, 0.022), (0.34, 0.16, 0.030), (0.29, 0.22, 0.022)):
        hb.cyl("tentacle_sucker", gx_g + bx_b, gy_g - 0.06, bz_b, br_b, br_b * 0.42, br_b * 0.9, segs=7, rot=(math.pi * 0.45, 0, 0), smooth=False)

    # =========================================================================
    # B. WROUGHT-IRON BALCONY RAILINGS & VERDIGRIS TENTACLE NEWELS (Z=1.08..1.60)
    # =========================================================================
    rz = 1.09
    hb.iron_railing_run((-1.80, -0.32), (-1.80, 1.80), rz)
    hb.iron_railing_run((-1.80,  1.80), ( 1.80, 1.80), rz)
    # Also fix back-right balustrade post sitting slightly inside corner
    hb.iron_railing_run(( 1.80,  1.80), ( 1.80, -0.36), rz)
    # Semicircular front-right balcony railing curve (pausing cleanly at stair top!)
    arc_pts = [(bcx + math.cos(a) * (b_rad - 0.03), bcy + math.sin(a) * (b_rad - 0.03))
               for a in [-math.pi + i * math.pi / 12.0 for i in range(13)]]
    for i in range(len(arc_pts) - 1):
        hb.iron_railing_run(arc_pts[i], arc_pts[i + 1], rz, step=0.16)
    # 7 Stone & Verdigris Newel Posts crowned with coiled tentacle/nautilus finials
    for nx, ny, nyaw in (
        (-1.80, -0.32, 0.0), (-1.80, 1.80, 0.8), (1.80, 1.80, 2.4), (1.80, -0.36, -0.4),
        (arc_pts[0][0], arc_pts[0][1], -0.4), (arc_pts[4][0], arc_pts[4][1], -0.8), (arc_pts[8][0], arc_pts[8][1], -0.1),
    ):
        hb.newel_post_tentacle(nx, ny, rz, height=0.50, yaw=nyaw)

    # =========================================================================
    # C. BREAKOUT 03: INLAID BRONZE KRAKEN / LEVIATHAN FLOOR SEAL (X=0.28, Y=-0.56)
    # =========================================================================
    mx, my, mz = 0.28, -0.56, 1.096
    hb.cyl("brass_aged", mx, my, mz, 0.56, 0.56, 0.018, segs=28)
    hb.cyl("basalt_cyclopean", mx, my, mz + 0.005, 0.48, 0.48, 0.016, segs=28)
    hb.tube("brass_bright", [(mx + math.cos(2 * math.pi * i / 28) * 0.51, my + math.sin(2 * math.pi * i / 28) * 0.51, mz + 0.016) for i in range(28)], radius=0.018, segs=5, closed=True)
    # Sculpted domed Kraken mantle & 8 sinuous bronze tentacles radiating to the rim (ZERO Eyes!)
    hb.sphere("brass_aged", mx, my, mz + 0.018, 0.14, sx=0.88, sy=1.12, sz=0.22, segs=12, rings=6)
    for k in range(8):
        ang0 = k * math.pi * 0.25
        t_pts = [(mx + math.cos(ang0 + 0.35 * math.sin(t * math.pi)) * (0.10 + 0.36 * t),
                  my + math.sin(ang0 + 0.35 * math.sin(t * math.pi)) * (0.10 + 0.36 * t),
                  mz + 0.020) for t in [i / 8.0 for i in range(9)]]
        hb.tube("brass_bright", t_pts, radius=lambda t: 0.024 * (1.0 - 0.65 * t), segs=5)

    # =========================================================================
    # D. BREAKOUT 01: BRASS COASTAL TELESCOPE & REEF-MAP PLAQUE
    # =========================================================================
    tx, ty, tz = 0.78, -1.24, 1.09
    tyaw = -0.58
    hb.box("granite_carved", tx, ty, tz + 0.05, 0.40, 0.40, 0.10, rot=(0, 0, tyaw), bevel=0.010)
    hb.box("basalt_cyclopean", tx, ty, tz + 0.34, 0.28, 0.28, 0.48, rot=(0, 0, tyaw), bevel=0.012)
    hb.box("granite_carved", tx, ty, tz + 0.60, 0.34, 0.34, 0.06, rot=(0, 0, tyaw), bevel=0.008)
    # Raised brass star-constellation glyphs on pedestal faces
    for fz in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        cf, sf = math.cos(fz + tyaw), math.sin(fz + tyaw)
        gx_p, gy_p = tx + 0.145 * sf, ty - 0.145 * cf
        hb.sphere("brass_bright", gx_p, gy_p, tz + 0.40, 0.018, segs=6, rings=4)
        hb.tube("brass_aged", [(gx_p - 0.06 * cf, gy_p - 0.06 * sf, tz + 0.28), (gx_p, gy_p, tz + 0.40), (gx_p + 0.06 * cf, gy_p + 0.06 * sf, tz + 0.32)], radius=0.006, segs=4)
    # Geared azimuth yoke & long crisp stepped naval brass spyglass barrel (Breakout 01 v2!)
    hb.lathe("brass_aged", tx, ty, tz + 0.63, [(0.135, 0.0), (0.092, 0.05), (0.058, 0.14), (0.084, 0.19)], segs=16)
    for sgn in (-1.0, 1.0):
        hb.box("brass_aged", tx + sgn * 0.085 * math.cos(tyaw), ty + sgn * 0.085 * math.sin(tyaw), tz + 0.88, 0.028, 0.052, 0.22, rot=(0, 0, tyaw), bevel=0.004)
    # Stepped brass telescope tube pointing gracefully forward-right toward horizon (with eyepiece, collars & dew-shield!)
    scope_rot = (math.pi * 0.41, 0.0, tyaw)
    scope_prof = [
        (0.022, -0.44), (0.032, -0.42), (0.030, -0.34), (0.044, -0.31),
        (0.046, -0.14), (0.058, -0.12), (0.062,  0.16), (0.072,  0.18),
        (0.076,  0.40), (0.084,  0.42), (0.084,  0.50), (0.072,  0.50),
    ]
    hb.lathe("brass_bright", tx, ty, tz + 0.96, scope_prof, segs=18, rot=scope_rot)
    # Dark optical objective glass inset + brass focusing wheel & finder tube!
    sc_m = Euler(scope_rot, 'XYZ').to_matrix()
    p_lens = Vector((tx, ty, tz + 0.96)) + sc_m @ Vector((0, 0, 0.485))
    hb.cyl("void_dark", p_lens.x, p_lens.y, p_lens.z, 0.068, 0.068, 0.018, segs=16, rot=scope_rot)
    p_find = Vector((tx, ty, tz + 0.96)) + sc_m @ Vector((0.0, 0.088, 0.08))
    hb.cyl("brass_aged", p_find.x, p_find.y, p_find.z, 0.016, 0.022, 0.34, segs=10, rot=scope_rot)
    p_knob = Vector((tx, ty, tz + 0.96)) + sc_m @ Vector((0.075, 0.0, -0.26))
    hb.sphere("brass_bright", p_knob.x, p_knob.y, p_knob.z, 0.024, segs=8, rings=6)

    # Angled Bronze Horizon Reef-Map Plaque (X=1.32, Y=-1.10)
    px_m, py_m, pyaw = 1.32, -1.10, -0.82
    rm_m = Euler((0, 0, pyaw), 'XYZ').to_matrix()
    def mloc(lx, ly, lz):
        p = Vector((px_m, py_m, tz)) + rm_m @ Vector((lx, ly, lz))
        return (p.x, p.y, p.z)
    for sgn in (-1.0, 1.0):
        hb.cyl("iron_forged", *mloc(sgn * 0.16, 0, 0.18), 0.020, 0.016, 0.36, segs=6)
    hb.box("brass_aged", *mloc(0, 0, 0.38), 0.46, 0.28, 0.034, rot=(-0.58, 0, pyaw), bevel=0.006)
    hb.box("basalt_cyclopean", *mloc(0, 0, 0.392), 0.38, 0.20, 0.024, rot=(-0.58, 0, pyaw), bevel=0.004)
    # Raised brass reef contour ridge on plaque
    hb.tube("brass_bright", [mloc(-0.14 + 0.28 * t, -0.02 + 0.05 * math.sin(t * math.pi * 2.2), 0.415) for t in [i / 8.0 for i in range(9)]], radius=0.007, segs=4)

    # =========================================================================
    # E. BREAKOUT 02: REAR TEAK VIEWING PAVILION, VERDIGRIS ROOF & ASTROLABE
    # =========================================================================
    pcx, pcy = -0.10, 0.88
    pw, pd = 2.28, 1.24
    p_cols = [
        (pcx - pw * 0.5, pcy - pd * 0.5), (pcx - 0.42, pcy - pd * 0.5),
        (pcx + 0.42, pcy - pd * 0.5),     (pcx + pw * 0.5, pcy - pd * 0.5),
        (pcx - pw * 0.5, pcy + pd * 0.5), (pcx + pw * 0.5, pcy + pd * 0.5),
    ]
    for cx_p, cy_p in p_cols:
        hb.box("granite_carved", cx_p, cy_p, tz + 0.08, 0.20, 0.20, 0.16, bevel=0.008)
        hb.box("varnished_teak", cx_p, cy_p, tz + 0.72, 0.14, 0.14, 1.22, bevel=0.009)
        hb.box("brass_aged",     cx_p, cy_p, tz + 1.28, 0.175, 0.175, 0.048, bevel=0.005)
    # Rear & outer flank low wainscoting + slatted teak bench inside pavilion
    hb.box("teak_dark",      pcx, pcy + pd * 0.5, tz + 0.34, pw, 0.08, 0.58, bevel=0.008)
    hb.box("varnished_teak", pcx, pcy + pd * 0.5, tz + 0.64, pw + 0.04, 0.12, 0.06, bevel=0.006)
    for sgn in (-1.0, 1.0):
        hb.box("teak_dark", pcx + sgn * pw * 0.5, pcy, tz + 0.34, 0.08, pd, 0.58, bevel=0.008)
        hb.box("varnished_teak", pcx + sgn * pw * 0.5, pcy, tz + 0.64, 0.12, pd + 0.04, 0.06, bevel=0.006)
    # Interior lookout bench
    hb.box("varnished_teak", pcx, pcy + 0.38, tz + 0.30, 1.88, 0.32, 0.055, bevel=0.006)
    for bx_l in (-0.82, 0.0, 0.82):
        hb.box("teak_dark", pcx + bx_l, pcy + 0.38, tz + 0.15, 0.06, 0.28, 0.28, bevel=0.004)
    # Tripartite arched teak front fascia + twin warm glowing hanging lanterns!
    for (x0, x1, arch_h) in ((pcx - pw * 0.5, pcx - 0.42, 0.22), (pcx - 0.42, pcx + 0.42, 0.32), (pcx + 0.42, pcx + pw * 0.5, 0.22)):
        pts_a = [(x0 + (x1 - x0) * i / 10.0, pcy - pd * 0.5, tz + 1.06 + arch_h * math.sin(math.pi * i / 10.0)) for i in range(11)]
        hb.tube("varnished_teak", pts_a, radius=0.042, segs=6)
    hb.hanging_lantern(pcx - 0.78, pcy - pd * 0.5 + 0.06, tz + 0.96)
    hb.hanging_lantern(pcx + 0.78, pcy - pd * 0.5 + 0.06, tz + 0.96)

    # Flared Bellcast Oxidized Verdigris-Copper Roof (Z = 2.42..2.98)
    z0_r, z1_r, hx0, hy0, hx1, hy1 = 2.42, 2.98, 1.38, 0.88, 0.48, 0.14
    def rpt(t):
        f = 1.0 - math.pow(1.0 - t, 1.50)
        return hx0 + (hx1 - hx0) * f, hy0 + (hy1 - hy0) * f, z0_r + (z1_r - z0_r) * t
    b2 = bmesh.new()
    rings = []
    for i in range(9):
        hx, hy, zz = rpt(i / 8.0)
        rings.append([b2.verts.new(p) for p in (
            (pcx - hx, pcy - hy, zz), (pcx, pcy - hy, zz), (pcx + hx, pcy - hy, zz), (pcx + hx, pcy, zz),
            (pcx + hx, pcy + hy, zz), (pcx, pcy + hy, zz), (pcx - hx, pcy + hy, zz), (pcx - hx, pcy, zz),
        )])
    for i in range(8):
        for k in range(8):
            nk = (k + 1) % 8
            b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    b2.faces.new(tuple(reversed(rings[0])))
    b2.faces.new(tuple(rings[-1]))
    bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
    hb._add(b2, "verdigris_copper", smooth=True)
    # Raised standing-seam copper ribs hugging exact roof curve
    for sx_h in (-1.0, 1.0):
        for sy_h in (-1.0, 1.0):
            hb.tube("brass_aged", [(pcx + sx_h * rpt(i / 8.0)[0], pcy + sy_h * rpt(i / 8.0)[1], rpt(i / 8.0)[2] + 0.012) for i in range(9)], radius=0.016, segs=5)
    for u in (-0.60, -0.25, 0.25, 0.60):
        hb.tube("verdigris_copper", [(pcx + u * rpt(i / 8.0)[0], pcy - rpt(i / 8.0)[1], rpt(i / 8.0)[2] + 0.012) for i in range(9)], radius=0.013, segs=5)
        hb.tube("verdigris_copper", [(pcx + u * rpt(i / 8.0)[0], pcy + rpt(i / 8.0)[1], rpt(i / 8.0)[2] + 0.012) for i in range(9)], radius=0.013, segs=5)
    # Brass ridge cap + twin corner roof finials
    hb.box("brass_aged", pcx, pcy, z1_r + 0.03, hx1 * 2.1, hy1 * 2.1, 0.06, bevel=0.010)
    for sgn in (-1.0, 1.0):
        hb.cyl("brass_aged", pcx + sgn * hx1, pcy, z1_r + 0.14, 0.022, 0.004, 0.18, segs=8)

    # Hero Sculpted 3D Brass Celestial Astrolabe / Armillary Finial (Z = 3.00..3.52)
    az = z1_r + 0.28
    hb.lathe("brass_aged", pcx, pcy, z1_r + 0.04, [(0.085, 0.0), (0.046, 0.04), (0.028, 0.08), (0.042, 0.11)], segs=12)
    for rx, ry, rz_a in ((0, 0, 0), (0, math.pi * 0.5, 0), (0.58, 0.36, 0), (math.pi * 0.5, 0, 0)):
        em = Euler((rx, ry, rz_a), 'XYZ').to_matrix()
        ring = [tuple(Vector((pcx, pcy, az)) + em @ Vector((math.cos(2 * math.pi * i / 20) * 0.165, math.sin(2 * math.pi * i / 20) * 0.165, 0))) for i in range(20)]
        hb.tube("brass_bright", ring, radius=0.012, segs=5, closed=True)
    hb.sphere("brass_bright", pcx, pcy, az, 0.038, segs=10, rings=7)
    hb.tube("brass_aged", [(pcx - 0.18, pcy - 0.12, az - 0.16), (pcx + 0.20, pcy + 0.14, az + 0.18)], radius=0.009, segs=5)

    # =========================================================================
    # F. ORGANIC ISLAND INTEGRATION: 14 LUSH 3D IVY VINES & 10 FERN TUFTS
    # =========================================================================
    ivy_specs = [
        # Left masonry retaining wall climbing from grass up & weaving over balustrade!
        ([(-1.93, -0.10, 0.08), (-1.94, 0.28, 0.42), (-1.94, 0.68, 0.80), (-1.86, 1.02, 1.12), (-1.78, 1.24, 1.38)], (-1, 0, 0.25), 1.08, 501),
        ([(-1.93,  0.96, 0.10), (-1.94, 1.34, 0.50), (-1.92, 1.66, 0.94), (-1.78, 1.78, 1.14)], (-1, 0, 0.25), 1.02, 502),
        # Lower front-left landing & outer stair cheek wall ivy!
        ([(-1.92, -1.62, 0.06), (-1.92, -1.26, 0.24), (-1.80, -1.04, 0.37), (-1.74, -0.78, 0.68), (-1.70, -0.52, 0.98)], (-1, -0.35, 0.25), 1.05, 503),
        ([(-0.62, -1.48, 0.36), (-0.60, -1.16, 0.62), (-0.58, -0.82, 0.92), (-0.64, -0.48, 1.10)], (0.85, -0.45, 0.25), 0.96, 504),
        # Curved semicircular bastion wall & sea-grotto hanging ivy garlands!
        ([(0.02, -1.72, 0.14), (-0.08, -1.56, 0.46), (-0.16, -1.36, 0.80), (-0.14, -1.18, 1.10)], (-0.65, -0.75, 0.22), 1.04, 505),
        ([(1.12, -1.70, 0.14), (1.30, -1.54, 0.48), (1.46, -1.30, 0.84), (1.52, -1.04, 1.12)], (0.65, -0.75, 0.22), 1.06, 506),
        ([(0.12, -1.80, 1.08), (0.38, -1.85, 0.94), (0.68, -1.86, 0.84), (0.94, -1.80, 0.96)], (0, -1, 0.15), 0.88, 507),
        # Right retaining wall & rear terrace corner vines!
        ([(1.93, -0.18, 0.08), (1.94, 0.24, 0.46), (1.94, 0.72, 0.86), (1.84, 1.08, 1.14)], (1, 0, 0.25), 1.04, 508),
        ([(1.93,  0.98, 0.10), (1.94, 1.42, 0.56), (1.88, 1.74, 1.06)], (1, 0, 0.25), 1.00, 509),
        ([(-1.24, 1.93, 0.08), (-0.72, 1.94, 0.50), (-0.22, 1.93, 0.94), (0.14, 1.84, 1.12)], (0, 1, 0.25), 1.04, 510),
        ([(0.68,  1.93, 0.08), (1.16,  1.94, 0.54), (1.54,  1.88, 1.06)], (0, 1, 0.25), 1.02, 511),
        # Delicate climbing ivy wrapping left & right front teak pavilion posts!
        ([(pcx - pw * 0.5 - 0.06, pcy - pd * 0.5 - 0.04, tz + 0.08), (pcx - pw * 0.5 - 0.07, pcy - pd * 0.5 + 0.04, tz + 0.56),
          (pcx - pw * 0.5 - 0.04, pcy - pd * 0.5 - 0.04, tz + 1.04), (pcx - pw * 0.5 + 0.12, pcy - pd * 0.5 - 0.06, tz + 1.24)], (-0.7, -0.7, 0.2), 0.86, 512),
        ([(pcx + pw * 0.5 + 0.06, pcy - pd * 0.5 - 0.04, tz + 0.08), (pcx + pw * 0.5 + 0.07, pcy - pd * 0.5 + 0.04, tz + 0.58),
          (pcx + pw * 0.5 + 0.04, pcy - pd * 0.5 - 0.04, tz + 1.06)], (0.7, -0.7, 0.2), 0.84, 513),
        # Front-left lower landing coping moss-ivy accent!
        ([(-1.74, -1.88, 0.06), (-1.40, -1.90, 0.24), (-1.04, -1.86, 0.36)], (0, -1, 0.35), 0.96, 514),
    ]
    for pts, nrm_v, sc, sd in ivy_specs:
        hb.ivy_vine(pts, normal_dir=nrm_v, leaf_scale=sc, seed=sd, leaf_density=3)
    for fi, (fx, fy, sc) in enumerate((
        (-1.82, -1.82, 1.02), (-0.42, -1.82, 0.94), (1.76, -1.68, 1.00), (1.82, -0.52, 0.96),
        (-1.84, -0.52, 0.98), (-1.84,  0.66, 1.00), (1.84,  0.66, 0.98),
        (-1.82,  1.82, 1.02), ( 1.82,  1.82, 1.02), (0.04,  1.84, 0.92),
    )):
        hb.fern_tuft(fx, fy, 0.04, scale=sc, seed=550 + fi)

    mesh = bpy.data.meshes.new("Lookout_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Lookout_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_lookout(obj, mats, tex_size=2048):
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
    it = bpy.data.images.new("LookoutScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("LookoutAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
        an.inputs['Distance'].default_value = 0.78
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
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.22 + 0.78 * np.power(aov, 1.44)), 0, 1), 1 / 2.04) * 0.88, 0, 0.88)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.75)
    mc = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.34 * (1 - mc) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * mc) * (0.35 + 0.65 * aov), 0, 0.92)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.56, 0, 1), 1 / 2.05), 0, 1.0)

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
    pa = sw(alb, "lookout-albedo.webp", 92)
    pn = sw(nrm, "lookout-normal.webp", 96)
    ps = sw(spc, "lookout-spec.webp", 88)
    pe = sw(emi, "lookout-emissive.webp", 88)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Lookout_Baked_PBR")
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
    b.inputs['Emission Strength'].default_value = 1.45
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
    add_l("Sun", 'SUN', 3.4, (1.0, 0.93, 0.82), (5, -6, 7), (48, 12, 36))
    add_l("Fill", 'AREA', 125, (0.68, 0.80, 0.95), (-5.2, -3.5, 4.4), (60, 0, -64), 5.5)
    add_l("Rim", 'AREA', 110, (1.0, 0.84, 0.64), (2.5, 5.5, 4.0), (118, 0, 15), 4.8)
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
    cd.ortho_scale = 6.05
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0, 0.0, 1.48))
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-lookout.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((-5.15, -5.85, 3.85))
    co.rotation_euler = (Vector((0, 0.05, 1.42)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "lookout_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((1.75, -2.95, 2.35))
    co.rotation_euler = (Vector((0.88, -1.16, 1.72)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "lookout_telescope_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    co.location = Vector((-2.45, -2.35, 2.75))
    co.rotation_euler = (Vector((-0.10, 0.88, 2.48)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "lookout_pavilion_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    co.location = Vector((0.35, -3.55, 1.15))
    co.rotation_euler = (Vector((0.52, -1.32, 0.58)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "lookout_grotto_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp = os.path.join(BLENDER_DIR, "lookout.blend")
    gp = os.path.join(BLENDER_DIR, "lookout.glb")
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
            nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
            k = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vm.get(k)
            if idx is None:
                idx = len(pl) // 3
                vm[k] = idx
                pl.extend((px, py, pz))
                nl.extend((nx, ny, nz))
                ul.extend((u, vv))
            vo.append(idx)
        a, b, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
        e1 = (pl[b] - pl[a], pl[b + 1] - pl[a + 1], pl[b + 2] - pl[a + 2])
        e2 = (pl[d] - pl[a], pl[d + 1] - pl[a + 1], pl[d + 2] - pl[a + 2])
        cx, cy, cz = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
        na = (nl[a] + nl[b] + nl[d], nl[a + 1] + nl[b + 1] + nl[d + 1], nl[a + 2] + nl[b + 2] + nl[d + 2])
        if cx * na[0] + cy * na[1] + cz * na[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}
    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{"name": "lookout_baked_hero", "id": "lookout_baked_hero", "uniqueId": 5801, "ambient": [0, 0, 0], "diffuse": [0.74, 0.72, 0.70], "specular": [0.85, 0.85, 0.85], "emissive": [1, 1, 1], "specularPower": 36, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8, "invertNormalMapX": False, "invertNormalMapY": False, "diffuseTexture": ts("lookout-albedo.webp"), "bumpTexture": ts("lookout-normal.webp", 0.9), "specularTexture": ts("lookout-spec.webp"), "emissiveTexture": ts("lookout-emissive.webp", 1.0)}],
        "meshes": [{"name": "lookout_hero_baked", "id": "lookout_hero_baked", "uniqueId": 5802, "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1, "materialId": "lookout_baked_hero", "materialUniqueId": 5801, "positions": pl, "normals": nl, "uvs": ul, "indices": il, "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}]}],
        "lights": [], "cameras": [],
    }
    op = os.path.join(MODELS_DIR, "lookout.babylon")
    with open(op, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    print(f"[HERO LOOKOUT v1 -> lookout.babylon] draw_calls=1, verts={len(pl)//3}, tris={len(il)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_lookout_geometry(mats)
    bake_and_export_lookout(obj, mats, 2048)


if __name__ == "__main__":
    main()
