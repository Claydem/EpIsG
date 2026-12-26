"""Hero Vintage Coastal Amphitheater & Acoustic Bandstand 'Открытая сцена' (stage, 2x2 tiles, v2 — Pure Neon Gold Standard)
Exact 1:1 Match to assets/concepts/stage-spec.png + Organic Green-Island Integration!

Pure 1920s Mediterranean Noir + Art Deco + Lovecraftian coastal craft
(ZERO All-Seeing Eyes, ZERO Masonic compasses!):
- A. Warm sun-baked Mediterranean coastal limestone/sandstone two-tier amphitheater terrace
     (X, Y in [-1.94, +1.94]) with noisy emerald-moss Z-gradient climbing up from island grass,
     randomized hand-laid ashlar masonry, coping rims, beveled flagstones, open 4-step front
     staircase, twin flanking 4-step stage wing stairs, 12 branching 3D creeping coastal ivy
     vines (woody stems + angled 3D diamond leaf blades) & 10 coastal fern tufts anchoring the
     base seam seamlessly into the green island!
- B. Breakout 01 & 03: Paired fluted classical limestone proscenium columns with ornate capitals,
     coursed-ashlar semicircular apse interior with 6 pilasters & stepped cove cornice, 3D spiral
     ammonite frieze (11 exterior + 13 proscenium arch reliefs!), deeply stepped proscenium arch
     crowned by monumental baroque cast-bronze marine lyre & muscular coiling kraken-wave scrolls,
     deeply scalloped & coffered 9-flute verdigris acoustic clamshell dome with warm golden cove
     uplight bounce, 10 bronze meridian ribs + 2 curved coffer ribs & 5 hooded recessed amber uplights!
- C. Breakout 02: Semicircular planked varnished-teak thrust stage (individual beveled deck planks!)
     with brass pilaster apron, 9 fluted hooded brass clamshell footlights (warm honey-amber!),
     plush draped burgundy velvet side wing curtains with brass rod, scalloped pelmet & tassels,
     ornate 1920s Art Deco brass broadcast microphone & 2 brass music stands with parchment scores!
- D. Breakout 02 & 03: Sculpted inlaid bronze abyssal wave-spiral floor medallion in carved bezel +
     6 genuinely curved arc-segment amphitheater benches (3 clearly separated rows left & right)
     on scrolled stone pedestals!
- 2K Cycles procedural PBR bake (open-air-stage-{albedo,normal,spec,emissive}.webp) -> 1 draw call
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Warm Limestone, Moss, Ivy, Amber)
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

    # Warm Sun-Baked Mediterranean Golden Travertine-Sandstone (harmonizes seamlessly with green island!)
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.172, 0.144, 0.100), (0.325, 0.276, 0.198), (0.455, 0.396, 0.296), True,  0.86, 0.54),
        ("granite_paving", (0.158, 0.134, 0.096), (0.298, 0.256, 0.188), (0.422, 0.370, 0.280), True,  0.84, 0.46),
        ("granite_carved", (0.196, 0.166, 0.118), (0.358, 0.308, 0.228), (0.492, 0.432, 0.334), False, 0.78, 0.40),
        ("granite_moss",   (0.052, 0.138, 0.038), (0.118, 0.242, 0.064), (0.205, 0.335, 0.102), True,  0.88, 0.60),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=10.0, rough=0.68, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 9.5
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.34
        links.new(nb.outputs['Fac'], mf.inputs['A'])
        links.new(nf.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.85, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            # Organic noisy olive-emerald moss gradient creeping up from island grass!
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
                (0.08, (0.048, 0.115, 0.036)),
                (0.24, (0.115, 0.178, 0.072)),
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

    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.086, 0.044, 0.020), (0.198, 0.110, 0.052), (0.312, 0.180, 0.088), 0.46),
        ("teak_dark",      (0.040, 0.020, 0.010), (0.090, 0.050, 0.024), (0.152, 0.086, 0.042), 0.58),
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
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 5.0, detail=10.0, rough=0.68, dist=0.32)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
    mc = nodes.new('ShaderNodeMix')
    mc.data_type = 'FLOAT'
    mc.inputs['Factor'].default_value = 0.36
    links.new(nc1.outputs['Fac'], mc.inputs['A'])
    links.new(nc2.outputs['Fac'], mc.inputs['B'])
    rp = add_ramp(nodes, links, mc.outputs['Result'], [
        (0.20, (0.046, 0.112, 0.096)),
        (0.50, (0.112, 0.246, 0.208)),
        (0.78, (0.184, 0.362, 0.302)),
        (0.92, (0.238, 0.412, 0.342)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.42
    add_bump(nodes, links, mc.outputs['Result'], bsdf, strength=0.28, dist=0.011)

    # Interior Coffered Verdigris Acoustic Vault with Warm Golden Cove Uplight Gradient!
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_vault")
    nv = add_noise(nodes, links, tc.outputs['Object'], 6.2, detail=9.0, rough=0.66, dist=0.28)
    rpv = add_ramp(nodes, links, nv.outputs['Fac'], [
        (0.18, (0.068, 0.172, 0.146)),
        (0.52, (0.132, 0.278, 0.230)),
        (0.86, (0.205, 0.372, 0.306)),
    ])
    sep_v = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep_v.inputs['Vector'])
    # Warm golden bounce near lower cornice (Z=2.04..2.52), cooling to verdigris zenith (Z=3.20)
    z_col = add_ramp(nodes, links, sep_v.outputs['Z'], [
        (0.0,  (0.42, 0.34, 0.16)),
        (0.75, (0.20, 0.32, 0.25)),
        (1.0,  (0.10, 0.24, 0.20)),
    ])
    map_z = nodes.new('ShaderNodeMapRange')
    map_z.inputs['From Min'].default_value = 2.02
    map_z.inputs['From Max'].default_value = 3.18
    map_z.clamp = True
    links.new(sep_v.outputs['Z'], map_z.inputs['Value'])
    links.new(map_z.outputs['Result'], z_col.inputs['Fac'])
    mv = nodes.new('ShaderNodeMix')
    mv.data_type = 'RGBA'
    mv.inputs['Factor'].default_value = 0.42
    links.new(rpv.outputs['Color'], mv.inputs['A'])
    links.new(z_col.outputs['Color'], mv.inputs['B'])
    links.new(mv.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.38
    bsdf.inputs['Roughness'].default_value = 0.48
    # Golden cove uplight emission fades smoothly upward from cornice
    z_emi = add_ramp(nodes, links, map_z.outputs['Result'], [
        (0.0,  (0.88, 0.56, 0.18)),
        (0.32, (0.34, 0.28, 0.14)),
        (0.78, (0.05, 0.08, 0.06)),
    ])
    links.new(z_emi.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 0.55
    add_bump(nodes, links, nv.outputs['Fac'], bsdf, strength=0.28, dist=0.011)

    for fname, c0, c1, rough, b_str in (
        ("velvet_burgundy", (0.118, 0.020, 0.028), (0.268, 0.056, 0.066), 0.86, 0.24),
        ("parchment_sheet", (0.390, 0.350, 0.272), (0.575, 0.525, 0.425), 0.84, 0.14),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 20.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    for mname, c0, c1, met, rough, b_str in (
        ("bronze_aged",  (0.155, 0.104, 0.052), (0.365, 0.256, 0.136), 0.82, 0.38, 0.30),
        ("brass_aged",   (0.26,  0.188, 0.072), (0.56,  0.425, 0.175), 0.88, 0.32, 0.22),
        ("brass_bright", (0.40,  0.295, 0.115), (0.76,  0.595, 0.265), 0.90, 0.22, 0.14),
        ("iron_forged",  (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=8.0, rough=0.68, dist=0.16)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Rich Warm Honey-Amber Lantern & Footlight Glow (NO white AgX burnout!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.60, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.48, 0.08, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.05

    return mats


# ---------------------------------------------------------------------------
# 2. Hero Geometry Builder (with 3D Creeping Ivy, Ferns, Baroque Crest & Arc Benches)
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

    def torus(self, mk, cx, cy, cz, R, r, seg_maj=20, seg_min=8, rot=(0, 0, 0)):
        rm = Euler(rot, 'XYZ').to_matrix()
        pts = [tuple(Vector((cx, cy, cz)) + rm @ Vector((math.cos(2 * math.pi * i / seg_maj) * R, math.sin(2 * math.pi * i / seg_maj) * R, 0.0))) for i in range(seg_maj)]
        self.tube(mk, pts, radius=r, segs=seg_min, smooth=True, closed=True)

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
            fl = rng.uniform(0.16, 0.25) * scale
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

    def lantern_post(self, cx, cy, z_base):
        self.box("granite_carved", cx, cy, z_base + 0.035, 0.19, 0.19, 0.07, bevel=0.009)
        self.lathe("iron_forged", cx, cy, z_base + 0.07,
                   [(0.074, 0.0), (0.046, 0.07), (0.030, 0.14), (0.024, 0.54), (0.056, 0.61)], segs=10)
        self.cyl("lantern_glow", cx, cy, z_base + 0.76, 0.044, 0.054, 0.16, segs=8)
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            self.cyl("iron_forged", cx + math.cos(a) * 0.060, cy + math.sin(a) * 0.060, z_base + 0.76, 0.008, 0.008, 0.18, segs=5)
        self.lathe("verdigris_copper", cx, cy, z_base + 0.84, [(0.095, 0.0), (0.056, 0.05), (0.014, 0.11)], segs=8)
        self.sphere("brass_bright", cx, cy, z_base + 0.96, 0.016, segs=6, rings=5)

    def fluted_column(self, cx, cy, z0, z1, r=0.105):
        self.box("granite_plinth", cx, cy, z0 + 0.08, r * 2.60, r * 2.60, 0.16, bevel=0.010)
        self.lathe("granite_carved", cx, cy, z0 + 0.16,
                   [(r * 1.28, 0.0), (r * 1.06, 0.05), (r * 1.16, 0.09), (r * 1.01, 0.13)], segs=16)
        h_s = (z1 - 0.16) - (z0 + 0.29)
        n_seg = 24
        b2 = bmesh.new()
        rings = []
        for iz in (0.0, h_s * 0.35, h_s):
            entasis = 1.0 if iz == 0.0 else (0.985 if iz < h_s else 0.89)
            rr = r * entasis
            row = []
            for i in range(n_seg):
                a = 2 * math.pi * i / n_seg
                rf = rr * (0.87 if i % 2 == 1 else 1.0)
                row.append(b2.verts.new((cx + math.cos(a) * rf, cy + math.sin(a) * rf, z0 + 0.29 + iz)))
            rings.append(row)
        for j in range(len(rings) - 1):
            for i in range(n_seg):
                ni = (i + 1) % n_seg
                b2.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "granite_carved", smooth=True)
        # Necking astragal + sculpted Doric/Ionic echinus & abacus
        self.lathe("granite_carved", cx, cy, z1 - 0.16,
                   [(r * 0.89, 0.0), (r * 0.99, 0.025), (r * 0.92, 0.045), (r * 1.22, 0.10), (r * 1.32, 0.13)], segs=16)
        self.box("granite_plinth", cx, cy, z1 - 0.02, r * 2.75, r * 2.75, 0.065, bevel=0.008)

    def ammonite_medallion(self, cx, cy, cz, normal_vec, radius=0.072):
        """Breakout 03 v2: High-relief sculpted 3D spiral ammonite stone medallion with recessed dish."""
        n = Vector(normal_vec).normalized()
        up_ref = Vector((0, 0, 1)) if abs(n.z) < 0.85 else Vector((1, 0, 0))
        u = up_ref.cross(n).normalized()
        v = n.cross(u).normalized()
        base = Vector((cx, cy, cz))
        # Dark recessed backing disc
        b2 = bmesh.new()
        c_v = b2.verts.new(base + n * (radius * 0.04))
        rim_v = [b2.verts.new(base + n * (radius * 0.06) + (u * math.cos(2 * math.pi * i / 12) + v * math.sin(2 * math.pi * i / 12)) * (radius * 0.92)) for i in range(12)]
        for i in range(12):
            b2.faces.new((c_v, rim_v[i], rim_v[(i + 1) % 12]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "granite_plinth", smooth=False)
        # Proud outer molded stone ring frame
        ring = [tuple(base + n * (radius * 0.12) + (u * math.cos(2 * math.pi * i / 14) + v * math.sin(2 * math.pi * i / 14)) * radius) for i in range(14)]
        self.tube("granite_carved", ring, radius=radius * 0.19, segs=6, closed=True)
        # Bold ribbed logarithmic ammonite coil proud inside medallion!
        sp = []
        for i in range(17):
            t = i / 16.0
            a = t * 3.55 * math.pi
            rr = radius * 0.72 * (0.12 + 0.88 * t)
            sp.append(tuple(base + n * (radius * 0.22 + radius * 0.06 * t) + (u * math.cos(a) + v * math.sin(a)) * rr))
        self.tube("granite_carved", sp, radius=lambda t: radius * (0.11 + 0.11 * t), segs=6)

    def lyre_tentacle_crest(self, cx, cy, cz):
        """Breakout 01 v2: Monumental baroque cast-bronze marine lyre & muscular curling kraken scrolls (ZERO Eyes!)."""
        # Carved limestone baroque keystone bracket seated cleanly onto arch apex
        self.box("granite_carved", cx, cy + 0.03, cz - 0.02, 0.42, 0.30, 0.16, bevel=0.014)
        self.box("granite_plinth", cx, cy + 0.02, cz + 0.07, 0.36, 0.24, 0.07, bevel=0.010)
        # Cast-bronze scalloped soundbox base
        self.sphere("bronze_aged", cx, cy - 0.04, cz + 0.15, 0.145, sx=1.18, sy=0.58, sz=0.72, segs=14, rings=8)
        self.box("brass_aged", cx, cy - 0.05, cz + 0.10, 0.28, 0.10, 0.065, bevel=0.008)
        for rk in range(-2, 3):
            self.cyl("brass_bright", cx + rk * 0.044, cy - 0.105, cz + 0.15, 0.011, 0.009, 0.10, segs=6, rot=(0.0, rk * 0.14, 0.0))

        # Thick S-scrolled bronze lyre horns curling into volute tips
        for sgn in (-1.0, 1.0):
            pts = [
                (cx + sgn * 0.09, cy - 0.05, cz + 0.16),
                (cx + sgn * 0.22, cy - 0.05, cz + 0.24),
                (cx + sgn * 0.26, cy - 0.05, cz + 0.36),
                (cx + sgn * 0.20, cy - 0.05, cz + 0.49),
                (cx + sgn * 0.25, cy - 0.05, cz + 0.56),
                (cx + sgn * 0.31, cy - 0.05, cz + 0.54),
                (cx + sgn * 0.30, cy - 0.05, cz + 0.48),
            ]
            self.tube("bronze_aged", pts, radius=lambda t: 0.038 - 0.018 * t, segs=8)
            self.sphere("brass_bright", cx + sgn * 0.285, cy - 0.05, cz + 0.51, 0.028, segs=8, rings=6)

        # Ornate bronze crossbar + central gilded palmette crown + 5 gleaming brass strings
        self.tube("bronze_aged", [
            (cx - 0.27, cy - 0.05, cz + 0.46),
            (cx - 0.12, cy - 0.05, cz + 0.48),
            (cx,        cy - 0.05, cz + 0.49),
            (cx + 0.12, cy - 0.05, cz + 0.48),
            (cx + 0.27, cy - 0.05, cz + 0.46),
        ], radius=0.022, segs=7)
        self.sphere("brass_bright", cx, cy - 0.05, cz + 0.535, 0.044, sx=0.78, sy=0.55, sz=1.25, segs=10, rings=7)
        for si in range(-2, 3):
            sx = cx + si * 0.044
            self.cyl("brass_bright", sx, cy - 0.05, cz + 0.315, 0.007, 0.007, 0.33, segs=6)

        # Monumental muscular curling bronze kraken-wave baroque scrolls flanking both arch shoulders!
        for sgn in (-1.0, 1.0):
            # Primary thick sweeping outer scroll hugging the arch extrados downward
            p1 = []
            for i in range(18):
                t = i / 17.0
                ang = 0.06 + t * 0.58  # sweeps along outer arch shoulder
                r_sc = 1.38 + 0.09 * math.sin(t * math.pi * 1.4) - 0.04 * t
                tx = cx + sgn * (0.14 + 0.68 * t - 0.09 * math.sin(t * math.pi * 2.2))
                tz = (cz - 1.32) + math.cos(ang) * r_sc + 0.06 * math.sin(t * math.pi * 2.0)
                ty = cy - 0.055 - 0.025 * math.sin(t * math.pi)
                p1.append((tx, ty, tz))
            self.tube("bronze_aged", p1, radius=lambda t: 0.054 * (1.0 - 0.58 * t), segs=8)
            # Curled inner spiral volute tip at outer end of primary arm
            end_x, end_y, end_z = p1[-1]
            vol = []
            for i in range(10):
                t = i / 9.0
                a = t * 1.75 * math.pi
                rv = 0.075 * (1.0 - 0.62 * t)
                vol.append((end_x - sgn * (0.04 - math.cos(a) * rv), end_y - 0.005, end_z + 0.05 + math.sin(a) * rv))
            self.tube("brass_aged", vol, radius=lambda t: 0.026 * (1.0 - 0.55 * t), segs=7)

            # Secondary lush tightly coiled baroque sea-wave volute nestled cleanly beside lyre base!
            p2 = []
            for i in range(16):
                t = i / 15.0
                a_v = -0.35 * math.pi + t * 1.95 * math.pi
                rv = 0.145 * (1.0 - 0.62 * t)
                tx = cx + sgn * (0.29 + math.cos(a_v) * rv)
                tz = cz + 0.15 + math.sin(a_v) * rv
                ty = cy - 0.050 - 0.012 * math.sin(t * math.pi)
                p2.append((tx, ty, tz))
            self.tube("brass_aged", p2, radius=lambda t: 0.036 * (1.0 - 0.55 * t), segs=7)
            self.sphere("brass_bright", cx + sgn * 0.29, cy - 0.065, cz + 0.15, 0.024, segs=7, rings=5)

            # Subtle raised bronze sucker-bosses along underside of primary arm
            for bi in range(4, 15, 2):
                bx, by, bz = p1[bi]
                self.sphere("brass_bright", bx, by - 0.018, bz - 0.022, 0.016 * (1.0 - 0.03 * bi), segs=6, rings=5)

    def velvet_curtain(self, side_sgn, x_outer, y_curt, z0, z1):
        """Breakout 02 v2: Richly pleated burgundy velvet wing curtain + brass rod + tasseled tie-back."""
        # Brass mounting finial & upper curtain rod arm
        self.cyl("brass_aged", x_outer - side_sgn * 0.22, y_curt - 0.02, z1 - 0.02, 0.016, 0.016, 0.52, segs=8, rot=(0, math.pi * 0.5, 0))
        self.sphere("brass_bright", x_outer - side_sgn * 0.48, y_curt - 0.02, z1 - 0.02, 0.028, segs=8, rings=6)
        # 6 deep sculpted undulating velvet drapery folds cinched gracefully at waist
        for pi in range(6):
            frac = pi / 5.0
            x_top = x_outer - side_sgn * (0.03 + frac * 0.38)
            pts = []
            for j in range(11):
                t = j / 10.0
                zz = z0 + (z1 - z0) * t
                cinch = math.exp(-((zz - 1.34) / 0.30) ** 2)
                flare = 0.05 * (1.0 - t) ** 1.6
                xx = x_top + side_sgn * (cinch * frac * 0.28 - flare * frac)
                yy = y_curt + 0.036 * math.sin(pi * 2.3) + 0.018 * math.cos(t * math.pi * 2.0)
                pts.append((xx, yy, zz))
            self.tube("velvet_burgundy", pts, radius=0.044, segs=8)
        # Gold braided rope tie-back & sculpted hanging tassel
        self.torus("brass_bright", x_outer - side_sgn * 0.08, y_curt - 0.01, 1.34, 0.135, 0.016, seg_maj=16, seg_min=6, rot=(0.18, 0, 0))
        self.sphere("brass_bright", x_outer - side_sgn * 0.21, y_curt - 0.03, 1.30, 0.024, segs=7, rings=5)
        self.cyl("brass_bright", x_outer - side_sgn * 0.21, y_curt - 0.03, 1.22, 0.026, 0.014, 0.11, segs=8)

    def curved_amphitheater_bench(self, cx_arc, cy_arc, radius, a_start, a_end, z_base):
        """Breakout 02 v2: True gracefully curved arc-segment bench with scrolled stone pedestals & 3 teak slats."""
        n_seg = 7
        # 2 sculpted classical stone pedestal legs seated cleanly on courtyard paving
        for frac in (0.18, 0.82):
            ang = a_start + (a_end - a_start) * frac
            lx = cx_arc + math.cos(ang) * radius
            ly = cy_arc + math.sin(ang) * radius
            # Tangential orientation: local X along tangent, local Y radial
            yaw = ang + math.pi * 0.5
            self.box("granite_plinth", lx, ly, z_base + 0.025, 0.14, 0.30, 0.05, rot=(0, 0, yaw), bevel=0.007)
            self.box("granite_carved", lx, ly, z_base + 0.105, 0.10, 0.24, 0.13, rot=(0, 0, yaw), bevel=0.009)
            self.box("granite_carved", lx, ly, z_base + 0.175, 0.13, 0.27, 0.035, rot=(0, 0, yaw), bevel=0.006)
        # 3 genuinely curved parallel beveled varnished-teak seat slats!
        for r_off in (-0.082, 0.0, 0.082):
            rr = radius + r_off
            b2 = bmesh.new()
            rings = []
            hw, hh = 0.034, 0.017
            zc = z_base + 0.205
            for i in range(n_seg + 1):
                a = a_start + (a_end - a_start) * (i / n_seg)
                ca, sa = math.cos(a), math.sin(a)
                # Cross section in radial (ca, sa) and Z
                r_in_s, r_out_s = rr - hw, rr + hw
                rings.append([
                    b2.verts.new((cx_arc + ca * r_in_s,  cy_arc + sa * r_in_s,  zc - hh)),
                    b2.verts.new((cx_arc + ca * r_out_s, cy_arc + sa * r_out_s, zc - hh)),
                    b2.verts.new((cx_arc + ca * r_out_s, cy_arc + sa * r_out_s, zc + hh)),
                    b2.verts.new((cx_arc + ca * r_in_s,  cy_arc + sa * r_in_s,  zc + hh)),
                ])
            for i in range(n_seg):
                for k in range(4):
                    nk = (k + 1) % 4
                    b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
            b2.faces.new(tuple(reversed(rings[0])))
            b2.faces.new(tuple(rings[-1]))
            bmesh.ops.bevel(b2, geom=list(b2.edges), offset=0.004, segments=1, affect='EDGES', clamp_overlap=True)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "varnished_teak", smooth=False)

    def clamshell_footlight(self, fx, fy, z_deck, aim_ang):
        """Breakout 02 v2: True fluted hooded brass clamshell footlight glowing warm amber onto stage."""
        # Aim direction faces INWARD toward stage center; hood backs OUTWARD toward audience
        rm = Euler((0, 0, aim_ang), 'XYZ').to_matrix()
        base = Vector((fx, fy, z_deck))
        # Cast brass mounting base plate
        self.cyl("brass_aged", fx, fy, z_deck + 0.012, 0.068, 0.060, 0.024, segs=12)
        # Fluted curved clamshell hood (open toward -Y in local space -> inward toward stage!)
        n_ribs = 7
        n_arc = 6
        b2 = bmesh.new()
        grid = []
        for ir in range(n_arc + 1):
            # sweeps from back deck rim (phi=0) over top hood (phi=pi*0.62)
            phi = math.pi * 0.64 * (ir / n_arc)
            row = []
            for ik in range(n_ribs * 2 + 1):
                u = ik / (n_ribs * 2)
                theta = -math.pi * 0.46 + math.pi * 0.92 * u  # left-to-right arc
                flute = 1.0 + 0.09 * math.sin(u * n_ribs * math.pi)
                r_s = 0.072 * flute
                lx = math.sin(theta) * r_s * (0.45 + 0.55 * math.sin(phi + 0.35))
                ly = math.cos(theta) * r_s * math.cos(phi)  # +Y faces outward (audience side!)
                lz = 0.014 + r_s * math.sin(phi) * 1.05
                wp = base + rm @ Vector((lx, ly, lz))
                row.append(b2.verts.new(wp))
            grid.append(row)
        for ir in range(n_arc):
            for ik in range(n_ribs * 2):
                b2.faces.new((grid[ir][ik], grid[ir][ik + 1], grid[ir + 1][ik + 1], grid[ir + 1][ik]))
        bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.008)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "brass_aged", smooth=True)
        # Warm honey-amber bulb nestled inside the open clamshell mouth (facing stage!)
        bp = base + rm @ Vector((0.0, -0.022, 0.044))
        self.sphere("lantern_glow", bp.x, bp.y, bp.z, 0.026, sx=1.0, sy=0.85, sz=0.95, segs=8, rings=6)

    def music_stand(self, cx, cy, z_base, yaw=0.0):
        self.lathe("iron_forged", cx, cy, z_base, [(0.11, 0.0), (0.045, 0.035), (0.018, 0.07)], segs=10)
        self.cyl("brass_aged", cx, cy, z_base + 0.31, 0.012, 0.010, 0.52, segs=8)
        rm = Euler((0.52, 0, yaw), 'XYZ').to_matrix()
        desk = Vector((cx, cy, z_base + 0.57))
        self.box("varnished_teak", desk.x, desk.y, desk.z, 0.26, 0.020, 0.19, rot=tuple(rm.to_euler('XYZ')), bevel=0.004)
        # Brass ledge lip at bottom of desk
        lip = desk + rm @ Vector((0.0, -0.020, -0.090))
        self.box("brass_aged", lip.x, lip.y, lip.z, 0.27, 0.026, 0.016, rot=tuple(rm.to_euler('XYZ')), bevel=0.002)
        p_off = desk + rm @ Vector((0.0, -0.014, 0.005))
        self.box("parchment_sheet", p_off.x, p_off.y, p_off.z, 0.20, 0.008, 0.15, rot=tuple(rm.to_euler('XYZ')), bevel=0.001)


# ---------------------------------------------------------------------------
# 3. Assemble 'Открытая сцена' (stage, 2x2) 1:1 from stage-spec.png (v2!)
# ---------------------------------------------------------------------------
def build_stage_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1928)

    # =========================================================================
    # A. WARM MEDITERRANEAN TWO-TIER AMPHITHEATER TERRACE (X, Y in [-1.94, +1.94])
    # =========================================================================
    hb.box("granite_moss", 0.0, 0.0, 0.045, 3.88, 3.88, 0.09, bevel=0.012)
    # Lower courtyard plinth built cleanly AROUND front stair well (X in [-0.62, +0.62], Y < -1.42)
    hb.box("granite_plinth",  0.00,  0.25, 0.26, 3.82, 3.34, 0.36, bevel=0.012)
    hb.box("granite_plinth", -1.27, -1.66, 0.26, 1.28, 0.48, 0.36, bevel=0.010)
    hb.box("granite_plinth",  1.27, -1.66, 0.26, 1.28, 0.48, 0.36, bevel=0.010)

    # Hand-laid organic weathered ashlar wall courses on lower courtyard sides (randomized variation!)
    for course, (zc, hc, off) in enumerate(((0.17, 0.145, 0.0), (0.33, 0.145, 0.18))):
        for i in range(9):
            p = max(-1.72, min(1.72, -1.86 + (i + 0.5) * 0.413 + off * 0.16))
            for side_idx in range(4):
                r_v = rng.random()
                mk = "granite_carved" if r_v < 0.36 else ("granite_moss" if (course == 0 and r_v > 0.80) else "granite_plinth")
                jit = rng.uniform(-0.008, 0.010)
                if side_idx == 0 and abs(p) > 0.72:
                    hb.box(mk, p, -1.91 - jit, zc, 0.39, 0.080, hc, bevel=0.010)
                elif side_idx == 1:
                    hb.box(mk, p,  1.91 + jit, zc, 0.39, 0.080, hc, bevel=0.010)
                elif side_idx == 2:
                    hb.box(mk, -1.91 - jit, p, zc, 0.080, 0.39, hc, bevel=0.010)
                elif side_idx == 3:
                    hb.box(mk,  1.91 + jit, p, zc, 0.080, 0.39, hc, bevel=0.010)

    # Courtyard weathered coping border (skipping stair well)
    hb.box("granite_carved", -1.27, -1.86, 0.425, 1.32, 0.19, 0.072, bevel=0.010)
    hb.box("granite_carved",  1.27, -1.86, 0.425, 1.32, 0.19, 0.072, bevel=0.010)
    hb.box("granite_carved", -1.86, -0.82, 0.425, 0.19, 2.18, 0.072, bevel=0.010)
    hb.box("granite_carved",  1.86, -0.82, 0.425, 0.19, 2.18, 0.072, bevel=0.010)

    # Organic weathered courtyard flagstone paving grid (skipping stair notch)
    for ix in range(9):
        for iy in range(5):
            fx = -1.60 + ix * 0.40 + rng.uniform(-0.005, 0.005)
            fy = -1.72 + iy * 0.42 + rng.uniform(-0.005, 0.005)
            if abs(fx) < 0.68 and fy < -1.36:
                continue
            r_p = rng.random()
            mk = "granite_carved" if r_p < 0.25 else ("granite_paving" if r_p < 0.72 else "granite_plinth")
            hb.box(mk, fx, fy, 0.428 + rng.uniform(-0.003, 0.003), 0.376, 0.396, 0.036, bevel=0.009)

    # Open 4-Step Front Central Limestone Staircase (X in [-0.60, +0.60], Y=-1.92..-1.40)
    for s in range(4):
        sy = -1.92 + (s + 0.5) * 0.13
        sh = (s + 1) * 0.11
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth", 0.0, sy, sh * 0.5, 1.20, 0.145, sh, bevel=0.009)
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn * 0.68, -1.66, 0.25, 0.16, 0.56, 0.48, bevel=0.010)
        hb.box("granite_carved", sgn * 0.68, -1.66, 0.50, 0.20, 0.60, 0.055, bevel=0.008)

    # Upper Rear Stage Terrace (Y in [+0.24, +1.92], Z=0.44..0.86)
    hb.box("granite_plinth", 0.0, 1.08, 0.65, 3.80, 1.68, 0.42, bevel=0.012)
    hb.box("granite_carved", 0.0, 1.08, 0.85, 3.86, 1.72, 0.058, bevel=0.010)
    for course, (zc, hc) in enumerate(((0.56, 0.14), (0.72, 0.14))):
        for i in range(4):
            py = 0.46 + i * 0.42
            for sgn in (-1.0, 1.0):
                mk = "granite_carved" if rng.random() < 0.42 else "granite_plinth"
                hb.box(mk, sgn * (1.90 + rng.uniform(-0.006, 0.008)), py, zc, 0.078, 0.39, hc, bevel=0.009)
        for i in range(9):
            px = -1.68 + i * 0.42
            mk = "granite_carved" if rng.random() < 0.42 else "granite_plinth"
            hb.box(mk, px, 1.91 + rng.uniform(-0.006, 0.008), zc, 0.39, 0.078, hc, bevel=0.009)

    # Twin Flanking 4-Step Stone Staircases ascending from courtyard to stage wings!
    for sgn in (-1.0, 1.0):
        stx = sgn * 1.48
        for s in range(4):
            sy = -0.18 + (s + 0.5) * 0.115
            sh = (s + 1) * 0.105
            hb.box("granite_carved" if s % 2 == 0 else "granite_plinth", stx, sy, 0.44 + sh * 0.5, 0.54, 0.125, sh, bevel=0.009)
        hb.box("granite_plinth", sgn * 1.80, 0.05, 0.66, 0.14, 0.48, 0.44, bevel=0.009)
        hb.box("granite_carved", sgn * 1.80, 0.05, 0.89, 0.18, 0.52, 0.045, bevel=0.007)

    # 4 Cast-Iron Corner Lantern Posts (warm honey-amber!)
    for lx, ly, lz in ((-1.74, -1.74, 0.44), (1.74, -1.74, 0.44), (-1.74, 0.36, 0.86), (1.74, 0.36, 0.86)):
        hb.lantern_post(lx, ly, lz)

    # =========================================================================
    # B. CLASSICAL COLUMNS, ASHLAR APSE, AMMONITE FRIEZE, COFFERED SHELL & LYRE
    # =========================================================================
    # Paired fluted classical limestone proscenium columns with ornate capitals
    for sgn in (-1.0, 1.0):
        hb.fluted_column(sgn * 1.18, 0.38, 0.86, 2.02, r=0.106)
        hb.fluted_column(sgn * 1.38, 0.62, 0.86, 2.02, r=0.096)
        hb.box("granite_carved", sgn * 1.28, 0.50, 2.08, 0.58, 0.60, 0.13, bevel=0.012)
        hb.box("granite_plinth", sgn * 1.28, 0.50, 2.16, 0.62, 0.64, 0.045, bevel=0.008)

    # Semicircular Curved Limestone Apse Wall (center (0.0, 0.46), R_in=1.06, R_out=1.24, Z=0.86..2.06)
    ax, ay = 0.0, 0.46
    r_in, r_out = 1.06, 1.24
    n_arc = 24
    aw = bmesh.new()
    rings_w = []
    for zz in (0.86, 2.06):
        ri_v = [aw.verts.new((ax + math.cos(math.pi * i / n_arc) * r_in,  ay + math.sin(math.pi * i / n_arc) * r_in,  zz)) for i in range(n_arc + 1)]
        ro_v = [aw.verts.new((ax + math.cos(math.pi * i / n_arc) * r_out, ay + math.sin(math.pi * i / n_arc) * r_out, zz)) for i in range(n_arc + 1)]
        rings_w.append((ri_v, ro_v))
    for i in range(n_arc):
        aw.faces.new((rings_w[0][0][i + 1], rings_w[0][0][i], rings_w[1][0][i], rings_w[1][0][i + 1]))
        aw.faces.new((rings_w[0][1][i], rings_w[0][1][i + 1], rings_w[1][1][i + 1], rings_w[1][1][i]))
        aw.faces.new((rings_w[1][0][i], rings_w[1][0][i + 1], rings_w[1][1][i + 1], rings_w[1][1][i]))
    aw.faces.new((rings_w[0][0][0], rings_w[0][1][0], rings_w[1][1][0], rings_w[1][0][0]))
    aw.faces.new((rings_w[0][1][-1], rings_w[0][0][-1], rings_w[1][0][-1], rings_w[1][1][-1]))
    bmesh.ops.recalc_face_normals(aw, faces=aw.faces[:])
    hb._add(aw, "granite_plinth", smooth=False)

    # Interior Coursed Ashlar Stone Blocks inside Semicircular Apse Wall (Breakout 01!)
    for c_idx in range(6):
        zc = 0.96 + c_idx * 0.18
        n_blk = 10
        a_off = 0.04 if c_idx % 2 == 1 else 0.0
        for bi in range(n_blk):
            a = math.pi * (0.08 + 0.84 * (bi + 0.5) / n_blk) + a_off
            if a > math.pi * 0.94:
                continue
            mk = "granite_carved" if rng.random() < 0.45 else "granite_plinth"
            hb.box(mk, ax + math.cos(a) * 1.048, ay + math.sin(a) * 1.048, zc, 0.25, 0.036, 0.162, rot=(0, 0, a - math.pi * 0.5), bevel=0.007)

    # Curved apse exterior & interior cornice moldings + 6 classical interior pilasters
    for zc, rr_c, rad_t in ((1.92, 1.26, 0.048), (2.10, 1.30, 0.058), (2.02, 1.015, 0.050), (0.94, 1.03, 0.044)):
        pts = [(ax + math.cos(math.pi * i / 22) * rr_c, ay + math.sin(math.pi * i / 22) * rr_c, zc) for i in range(23)]
        hb.tube("granite_carved", pts, radius=rad_t, segs=6)
    for k in range(6):
        a = math.pi * (0.12 + 0.76 * k / 5.0)
        ca, sa = math.cos(a), math.sin(a)
        rot_p = (0, 0, a - math.pi * 0.5)
        hb.box("granite_carved", ax + ca * 1.025, ay + sa * 1.025, 1.46, 0.13, 0.075, 1.06, rot=rot_p, bevel=0.008)
        hb.box("granite_plinth", ax + ca * 1.015, ay + sa * 1.015, 0.94, 0.16, 0.095, 0.10, rot=rot_p, bevel=0.007)
        hb.box("granite_plinth", ax + ca * 1.015, ay + sa * 1.015, 1.98, 0.16, 0.095, 0.08, rot=rot_p, bevel=0.007)

    # Breakout 03: 11 Exterior High-Relief Ammonite Spiral Medallions wrapping around curved apse frieze!
    for i in range(11):
        a = math.pi * (0.06 + 0.88 * i / 10.0)
        ca, sa = math.cos(a), math.sin(a)
        hb.ammonite_medallion(ax + ca * 1.255, ay + sa * 1.255, 2.01, (ca, sa, 0.0), radius=0.074)

    # Grand Stepped Classical Semicircular Proscenium Arch (center (0.0, 0.36, 2.06))
    arch_y, arch_z = 0.36, 2.06
    for rr_a, rad_t, dy, mk in (
        (1.01, 0.052, -0.02, "granite_carved"),
        (1.07, 0.068,  0.00, "granite_plinth"),
        (1.18, 0.112,  0.03, "granite_plinth"),
        (1.31, 0.074, -0.02, "granite_carved"),
        (1.37, 0.056, -0.04, "granite_carved"),
    ):
        pts = [(math.cos(math.pi * i / 28) * rr_a, arch_y + dy, arch_z + math.sin(math.pi * i / 28) * rr_a) for i in range(29)]
        hb.tube(mk, pts, radius=rad_t, segs=7)

    # 13 High-Relief Sculpted 3D Ammonite Spiral Medallions crowning the front proscenium arch band!
    for i in range(13):
        a = math.pi * (0.05 + 0.90 * i / 12.0)
        hb.ammonite_medallion(math.cos(a) * 1.18, arch_y - 0.088, arch_z + math.sin(a) * 1.18, (0.0, -1.0, 0.0), radius=0.068)

    # Monumental Baroque Cast-Bronze Marine Lyre & Coiling Kraken-Wave Crest (ZERO Eyes!)
    hb.lyre_tentacle_crest(0.0, arch_y - 0.06, arch_z + 1.34)

    # Deeply Scalloped & Coffered 9-Flute Verdigris Copper Quarter-Sphere Acoustic Clamshell Dome!
    n_fl = 9
    n_el = 10
    n_sub = 4
    sb = bmesh.new()
    verts_grid = []
    for ie in range(n_el + 1):
        phi = (math.pi * 0.5) * (ie / n_el)
        cp, sp = math.cos(phi), math.sin(phi)
        row = []
        for ia in range(n_fl * n_sub + 1):
            u = ia / (n_fl * n_sub)
            ang = math.pi * u
            flute_phase = (ia % n_sub) / n_sub
            # Deeper scalloped acoustic shell channels!
            scallop = -0.078 * math.sin(math.pi * flute_phase) * (1.0 - 0.55 * (ie / n_el))
            r_sh = 1.18 + scallop
            if ie == 0:
                px = math.cos(ang) * r_sh
                py = ay - 0.05 * (0.25 + 0.75 * math.sin(ang))
            else:
                px = math.cos(ang) * r_sh
                py = ay + math.sin(ang) * r_sh * sp
            pz = arch_z + math.sin(ang) * r_sh * cp
            row.append(sb.verts.new((px, py, pz)))
        verts_grid.append(row)
    for ie in range(n_el):
        for ia in range(n_fl * n_sub):
            sb.faces.new((verts_grid[ie][ia], verts_grid[ie][ia + 1], verts_grid[ie + 1][ia + 1], verts_grid[ie + 1][ia]))
    bmesh.ops.solidify(sb, geom=list(sb.faces), thickness=0.065)
    bmesh.ops.recalc_face_normals(sb, faces=sb.faces[:])
    hb._add(sb, "verdigris_vault", smooth=True)

    # 10 Bold Raised Bronze Meridian Standing Ribs (exterior + interior!)
    for ri in range(n_fl + 1):
        ang = math.pi * ri / n_fl
        r_pts = []
        r_in_pts = []
        for ie in range(n_el + 1):
            phi = (math.pi * 0.5) * (ie / n_el)
            cp, sp = math.cos(phi), math.sin(phi)
            r_pts.append((math.cos(ang) * 1.22, ay + math.sin(ang) * 1.22 * sp, arch_z + math.sin(ang) * 1.22 * cp))
            r_in_pts.append((math.cos(ang) * 1.09, ay + math.sin(ang) * 1.09 * sp, arch_z + math.sin(ang) * 1.09 * cp))
        hb.tube("bronze_aged", r_pts, radius=0.026, segs=7)
        hb.tube("brass_aged", r_in_pts, radius=0.021, segs=6)

    # 2 Concentric Curved Horizontal Acoustic Coffer Band Ribs sweeping across interior & exterior vault!
    for phi_f in (0.34, 0.66):
        phi = (math.pi * 0.5) * phi_f
        cp, sp = math.cos(phi), math.sin(phi)
        ext_band = [(math.cos(math.pi * k / 24) * 1.21, ay + math.sin(math.pi * k / 24) * 1.21 * sp, arch_z + math.sin(math.pi * k / 24) * 1.21 * cp) for k in range(25)]
        int_band = [(math.cos(math.pi * k / 24) * 1.095, ay + math.sin(math.pi * k / 24) * 1.095 * sp, arch_z + math.sin(math.pi * k / 24) * 1.095 * cp) for k in range(25)]
        hb.tube("bronze_aged", ext_band, radius=0.018, segs=6)
        hb.tube("brass_aged",  int_band, radius=0.016, segs=6)

    # 5 Hooded Recessed Warm Amber Cove Uplights tucked cleanly along inner apse cornice lip!
    for li in range(5):
        a = math.pi * (0.16 + 0.68 * li / 4.0)
        ux, uy = ax + math.cos(a) * 0.99, ay + math.sin(a) * 0.99
        hb.box("brass_aged", ux, uy, 2.04, 0.12, 0.06, 0.045, rot=(0, 0, a - math.pi * 0.5), bevel=0.005)
        hb.sphere("lantern_glow", ux + math.cos(a) * 0.01, uy + math.sin(a) * 0.01, 2.075, 0.032, sx=1.25, sy=0.85, sz=0.65, segs=8, rings=5, rot=(0, 0, a - math.pi * 0.5))

    # =========================================================================
    # C. SEMICIRCULAR PLANKED TEAK THRUST STAGE, CLAMSHELL FOOTLIGHTS & VELVET
    # =========================================================================
    st_cx, st_cy, st_r = 0.0, 0.34, 1.12
    def semi_ring(mk, z0, z1, r_v, segs=28, smooth=True):
        b2 = bmesh.new()
        bot, top = [], []
        for i in range(segs + 1):
            a = -math.pi * i / segs
            px, py = st_cx + math.cos(a) * r_v, st_cy + math.sin(a) * r_v
            bot.append(b2.verts.new((px, py, z0)))
            top.append(b2.verts.new((px, py, z1)))
        for i in range(segs):
            b2.faces.new((bot[i + 1], bot[i], top[i], top[i + 1]))
        b2.faces.new(tuple(top))
        b2.faces.new(tuple(reversed(bot)))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        hb._add(b2, mk, smooth=smooth)

    semi_ring("granite_carved", 0.44, 0.52, st_r + 0.045)
    semi_ring("teak_dark",      0.52, 0.80, st_r)
    semi_ring("varnished_teak", 0.80, 0.885, st_r + 0.035)
    hb.cyl("teak_dark", ax, ay, 0.872, 1.07, 1.07, 0.024, segs=26, smooth=True)

    # Individual Beveled Varnished-Teak Stage Deck Planks across front thrust & inner apse!
    for py_i in range(18):
        py_c = -0.72 + py_i * 0.118
        # Chord length within semicircular thrust (front) or apse (rear)
        dy_f = py_c - st_cy
        if py_c <= st_cy:
            if abs(dy_f) >= st_r - 0.05:
                continue
            half_w = math.sqrt(max(0.01, (st_r - 0.03) ** 2 - dy_f * dy_f))
        else:
            dy_r = py_c - ay
            if abs(dy_r) >= 1.03:
                continue
            half_w = math.sqrt(max(0.01, 1.02 ** 2 - dy_r * dy_r))
        if half_w > 0.12:
            hb.box("varnished_teak" if py_i % 3 != 0 else "teak_dark", 0.0, py_c, 0.892, half_w * 2.0, 0.106, 0.020, bevel=0.005)
    # Curved brass nosing strip trimming the outer thrust deck rim
    rim_pts = [(st_cx + math.cos(-math.pi * i / 28) * (st_r + 0.028), st_cy + math.sin(-math.pi * i / 28) * (st_r + 0.028), 0.892) for i in range(29)]
    hb.tube("brass_aged", rim_pts, radius=0.015, segs=6)

    # 13 brass pilaster trim strips along curved stage apron
    for i in range(13):
        a = -math.pi * (0.06 + 0.88 * i / 12.0)
        hb.box("brass_aged", st_cx + math.cos(a) * (st_r + 0.012), st_cy + math.sin(a) * (st_r + 0.012), 0.66, 0.028, 0.022, 0.25, rot=(0, 0, a + math.pi * 0.5), bevel=0.003)

    # 9 True Fluted Hooded Brass Clamshell Footlights around curved thrust stage front!
    for i in range(9):
        a = -math.pi * (0.14 + 0.72 * i / 8.0)
        fx, fy = st_cx + math.cos(a) * (st_r - 0.095), st_cy + math.sin(a) * (st_r - 0.095)
        # aim_ang rotates local +Y to point radially outward (cos a, sin a)
        hb.clamshell_footlight(fx, fy, 0.902, a - math.pi * 0.5)

    # Plush Draped Burgundy Velvet Side Wing Curtains + Brass Rods & Tassels
    hb.velvet_curtain(-1.0, -1.04, 0.42, 0.88, 2.02)
    hb.velvet_curtain( 1.0,  1.04, 0.42, 0.88, 2.02)

    # Ornate Vintage 1920s Art Deco Brass Broadcast Microphone (center-front)
    mx, my = 0.0, -0.30
    hb.lathe("iron_forged", mx, my, 0.902, [(0.115, 0.0), (0.088, 0.02), (0.048, 0.045), (0.020, 0.075)], segs=12)
    hb.cyl("brass_aged", mx, my, 1.23, 0.013, 0.011, 0.58, segs=8)
    hb.torus("brass_bright", mx, my, 1.56, 0.062, 0.010, seg_maj=16, seg_min=6, rot=(math.pi * 0.5, 0, 0))
    hb.sphere("brass_aged", mx, my, 1.56, 0.035, sx=0.85, sy=0.72, sz=1.18, segs=10, rings=7)
    for k in range(4):
        sa = k * math.pi * 0.5 + math.pi * 0.25
        hb.tube("brass_bright", [
            (mx + math.cos(sa) * 0.032, my, 1.56 + math.sin(sa) * 0.032),
            (mx + math.cos(sa) * 0.058, my, 1.56 + math.sin(sa) * 0.058),
        ], radius=0.004, segs=4)

    # 2 Slanted Orchestra Music Stands with cream parchment scores
    hb.music_stand(-0.56, -0.04, 0.902, yaw=0.35)
    hb.music_stand( 0.56, -0.04, 0.902, yaw=-0.35)

    # =========================================================================
    # D. INLAID BRONZE ABYSSAL MEDALLION & 6 TRUE CURVED AMPHITHEATER BENCHES
    # =========================================================================
    med_x, med_y, med_z = 0.0, -1.08, 0.448
    # Carved circular stone surround bezel
    hb.torus("granite_carved", med_x, med_y, med_z + 0.006, 0.345, 0.024, seg_maj=28, seg_min=6)
    hb.cyl("bronze_aged", med_x, med_y, med_z, 0.325, 0.325, 0.018, segs=28)
    hb.torus("brass_aged", med_x, med_y, med_z + 0.011, 0.315, 0.018, seg_maj=28, seg_min=6)
    hb.torus("brass_aged", med_x, med_y, med_z + 0.011, 0.225, 0.012, seg_maj=24, seg_min=5)
    # 3 bold interlocking logarithmic raised brass spiral waves + central boss (ZERO Eyes!)
    hb.sphere("brass_bright", med_x, med_y, med_z + 0.012, 0.032, sx=1.0, sy=1.0, sz=0.45, segs=10, rings=5)
    for arm in range(3):
        a0 = arm * (2 * math.pi / 3.0)
        pts = [(med_x + math.cos(a0 + t * 4.4) * (0.025 + 0.245 * t), med_y + math.sin(a0 + t * 4.4) * (0.025 + 0.245 * t), med_z + 0.016) for t in [i / 16.0 for i in range(17)]]
        hb.tube("brass_bright", pts, radius=lambda t: 0.016 * (1.0 - 0.32 * t), segs=6)
    # 12 outer wave-scroll border bosses between rings
    for wi in range(12):
        wa = wi * (2 * math.pi / 12.0)
        hb.sphere("brass_aged", med_x + math.cos(wa) * 0.270, med_y + math.sin(wa) * 0.270, med_z + 0.013, 0.018, sx=1.2, sy=0.7, sz=0.45, segs=7, rings=5, rot=(0, 0, wa))

    # 6 True Gracefully Curved Amphitheater Benches (3 clearly separated rows left, 3 rows right!)
    # Centered around stage focus (0.0, 0.28) so benches curve organically around the thrust stage!
    arc_cx, arc_cy = 0.0, 0.28
    for row_i, r_row in enumerate((1.38, 1.72, 2.06)):
        # Left arc block (facing stage from -X, -Y quadrant)
        a_l0 = -math.pi * 0.80 + row_i * 0.025
        a_l1 = -math.pi * 0.63 - row_i * 0.012
        hb.curved_amphitheater_bench(arc_cx, arc_cy, r_row, a_l0, a_l1, 0.44)
        # Right arc block (symmetric across X=0)
        a_r0 = -math.pi * 0.37 + row_i * 0.012
        a_r1 = -math.pi * 0.20 - row_i * 0.025
        hb.curved_amphitheater_bench(arc_cx, arc_cy, r_row, a_r0, a_r1, 0.44)

    # =========================================================================
    # E. ORGANIC ISLAND INTEGRATION: 12 BRANCHING 3D IVY VINES & 10 FERN TUFTS
    # =========================================================================
    # 1-2. Left lower retaining wall climbing & spilling over coping
    hb.ivy_vine([
        (-1.95, -1.42, 0.05), (-1.96, -1.26, 0.16), (-1.96, -1.04, 0.30),
        (-1.95, -0.84, 0.42), (-1.86, -0.70, 0.47), (-1.75, -0.58, 0.46),
    ], normal_dir=(-1, 0, 0.25), leaf_scale=1.08, seed=301, leaf_density=3)
    hb.ivy_vine([
        (-1.95, -0.45, 0.06), (-1.96, -0.28, 0.20), (-1.95, -0.10, 0.36),
        (-1.94,  0.10, 0.54), (-1.94,  0.34, 0.72), (-1.86,  0.50, 0.87),
    ], normal_dir=(-1, 0, 0.22), leaf_scale=1.02, seed=302, leaf_density=3)

    # 3-4. Right lower retaining wall & wing wall climbing onto upper terrace
    hb.ivy_vine([
        (1.95, -1.35, 0.05), (1.96, -1.16, 0.19), (1.96, -0.94, 0.33),
        (1.95, -0.74, 0.43), (1.85, -0.60, 0.47), (1.74, -0.48, 0.46),
    ], normal_dir=(1, 0, 0.25), leaf_scale=1.06, seed=303, leaf_density=3)
    hb.ivy_vine([
        (1.95, -0.30, 0.06), (1.96, -0.06, 0.24), (1.95, 0.18, 0.46),
        (1.95,  0.46, 0.68), (1.93,  0.72, 0.84), (1.82, 0.88, 0.88),
    ], normal_dir=(1, 0, 0.22), leaf_scale=1.00, seed=304, leaf_density=3)

    # 5-6. Front left & right masonry returns flanking the front stairs (cleanly outside stair coping!)
    hb.ivy_vine([
        (-1.60, -1.94, 0.07), (-1.40, -1.95, 0.19), (-1.16, -1.95, 0.33),
        (-0.92, -1.94, 0.43), (-0.82, -1.86, 0.48), (-0.88, -1.70, 0.47),
    ], normal_dir=(0, -1, 0.28), leaf_scale=1.08, seed=305, leaf_density=3)
    hb.ivy_vine([
        (1.58, -1.94, 0.07), (1.36, -1.95, 0.20), (1.12, -1.95, 0.34),
        (0.90, -1.94, 0.43), (0.82, -1.86, 0.48), (0.90, -1.70, 0.47),
    ], normal_dir=(0, -1, 0.28), leaf_scale=1.08, seed=306, leaf_density=3)

    # 7-8. Lush vines climbing proscenium column flanks & cascading from entablature corners!
    hb.ivy_vine([
        (-1.54, 0.62, 0.88), (-1.49, 0.68, 1.12), (-1.44, 0.72, 1.38),
        (-1.38, 0.76, 1.66), (-1.34, 0.66, 1.94), (-1.42, 0.46, 2.16), (-1.50, 0.30, 1.92),
    ], normal_dir=(-0.82, -0.45, 0.22), leaf_scale=0.98, seed=307, leaf_density=3)
    hb.ivy_vine([
        (1.54, 0.62, 0.88), (1.49, 0.68, 1.12), (1.44, 0.74, 1.40),
        (1.36, 0.78, 1.68), (1.34, 0.66, 1.96), (1.42, 0.46, 2.16), (1.50, 0.30, 1.92),
    ], normal_dir=(0.82, -0.45, 0.22), leaf_scale=0.98, seed=308, leaf_density=3)

    # 9-10. Upper rear apse cornice runners + terrace-top corner ivy garlands!
    hb.ivy_vine([
        (-1.26, 0.86, 2.08), (-1.12, 1.14, 2.04), (-0.88, 1.42, 1.98),
        (-0.56, 1.62, 1.94),
    ], normal_dir=(-0.55, 0.82, 0.15), leaf_scale=0.90, seed=309, leaf_density=3)
    hb.ivy_vine([
        (1.26, 0.86, 2.08), (1.12, 1.14, 2.04), (0.88, 1.42, 1.98),
        (0.56, 1.62, 1.94),
    ], normal_dir=(0.55, 0.82, 0.15), leaf_scale=0.90, seed=310, leaf_density=3)

    # 11-12. Rear upper retaining wall vines (rich 360-degree silhouette!)
    hb.ivy_vine([
        (-1.38, 1.94, 0.08), (-1.18, 1.95, 0.28), (-0.94, 1.95, 0.52),
        (-0.68, 1.94, 0.74), (-0.46, 1.84, 0.88),
    ], normal_dir=(0, 1, 0.24), leaf_scale=1.06, seed=311, leaf_density=3)
    hb.ivy_vine([
        (1.34, 1.94, 0.08), (1.14, 1.95, 0.28), (0.88, 1.95, 0.54),
        (0.62, 1.94, 0.76), (0.40, 1.84, 0.88),
    ], normal_dir=(0, 1, 0.24), leaf_scale=1.06, seed=312, leaf_density=3)

    # 13-14. Upper side terrace coping lush ivy garlands beside corner lanterns!
    hb.ivy_vine([
        (-1.82, 0.55, 0.89), (-1.78, 0.92, 0.89), (-1.72, 1.32, 0.89),
    ], normal_dir=(-0.35, 0, 0.94), leaf_scale=0.96, seed=313, leaf_density=3)
    hb.ivy_vine([
        (1.82, 0.55, 0.89), (1.78, 0.92, 0.89), (1.72, 1.32, 0.89),
    ], normal_dir=(0.35, 0, 0.94), leaf_scale=0.96, seed=314, leaf_density=3)

    # 10 Low Coastal Fern Tufts softening the stone-to-grass base seam (Z >= 0.03, tightly inside 2x2 bounds!)
    for fi, (fx, fy, sc) in enumerate((
        (-1.76, -1.76, 1.04), (-0.82, -1.84, 0.88), (0.82, -1.84, 0.88), (1.76, -1.76, 1.04),
        (-1.84, -0.82, 0.96), (-1.84,  0.42, 1.00), (1.84, -0.78, 0.96), (1.84,  0.46, 1.00),
        (-1.76,  1.76, 1.02), ( 1.76,  1.76, 1.02),
    )):
        hb.fern_tuft(fx, fy, 0.04, scale=sc, seed=400 + fi)

    mesh = bpy.data.meshes.new("Open_Air_Stage_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Open_Air_Stage_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_stage(obj, mats, tex_size=2048):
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
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = tex_size // 2
    it = bpy.data.images.new("StageScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("StageAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    # Save emission links & values safely (verdigris_vault has a linked Z-gradient Emission Color!)
    se = {}
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ec_links = [(lk.from_socket, lk.to_socket) for lk in b.inputs['Emission Color'].links]
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), b.inputs['Emission Strength'].default_value, ec_links)
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
        mv = sm[mk]
        b.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        b.inputs['Emission Strength'].default_value = 1.0
    ml = bp('EMIT')

    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = se[mk][0]
        b.inputs['Emission Strength'].default_value = se[mk][1]
        for fs, ts_s in se[mk][2]:
            nt.links.new(fs, ts_s)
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
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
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
        b.inputs['Emission Color'].default_value = se[mk][0]
        b.inputs['Emission Strength'].default_value = se[mk][1]
        for fs, ts_s in se[mk][2]:
            nt.links.new(fs, ts_s)

    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    aou = np.repeat(np.repeat(aos, 2, axis=0), 2, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]
    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.22 + 0.78 * np.power(aov, 1.44)), 0, 1), 1 / 2.04) * 0.88, 0, 0.88)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.75)
    mc = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * mc) * (0.35 + 0.65 * aov), 0, 0.92)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    # Warm honey-amber emissive clamp (NO white AgX burnout!)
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
    pa = sw(alb, "open-air-stage-albedo.webp", 92)
    pn = sw(nrm, "open-air-stage-normal.webp", 96)
    ps = sw(spc, "open-air-stage-spec.webp", 88)
    pe = sw(emi, "open-air-stage-emissive.webp", 88)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Open_Air_Stage_Baked_PBR")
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
    add_l("Sun", 'SUN', 3.4, (1.0, 0.92, 0.80), (6, -7, 8), (48, 12, 36))
    add_l("Fill", 'AREA', 165, (0.68, 0.80, 0.95), (-6.2, -4.4, 5.2), (60, 0, -64), 6.0)
    add_l("Rim", 'AREA', 140, (1.0, 0.84, 0.64), (3.0, 6.4, 5.0), (118, 0, 15), 5.0)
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
    cd.ortho_scale = 6.45
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.50))
    cp = ic + Vector((-6.2, -7.2, 4.8)).normalized() * 14.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-stage.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((-5.65, -6.45, 4.15))
    co.rotation_euler = (Vector((0.0, 0.0, 1.44)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "stage_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout close-up 01: Coffered Acoustic Clamshell, Ammonite Arch & Baroque Bronze Lyre Crest
    cd.lens = 46
    co.location = Vector((-1.95, -2.55, 3.30))
    co.rotation_euler = (Vector((0.0, 0.35, 2.75)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "stage_shell_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout close-up 02: Fluted Clamshell Footlights, Planked Stage, Velvet Wings & Vintage Mic
    co.location = Vector((-2.15, -2.45, 1.95))
    co.rotation_euler = (Vector((0.0, 0.0, 1.15)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "stage_footlights_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout close-up 03: Bronze Abyssal Medallion, Curved Arc Benches & Ivy Stonework
    co.location = Vector((-1.55, -2.85, 1.80))
    co.rotation_euler = (Vector((0.0, -1.00, 0.48)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "stage_medallion_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp_f = os.path.join(BLENDER_DIR, "open-air-stage.blend")
    gp_f = os.path.join(BLENDER_DIR, "open-air-stage.glb")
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
        "materials": [{"name": "open_air_stage_baked_hero", "id": "open_air_stage_baked_hero", "uniqueId": 6101, "ambient": [0, 0, 0], "diffuse": [0.76, 0.74, 0.70], "specular": [0.85, 0.85, 0.85], "emissive": [1, 1, 1], "specularPower": 38, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8, "invertNormalMapX": False, "invertNormalMapY": False, "diffuseTexture": ts("open-air-stage-albedo.webp"), "bumpTexture": ts("open-air-stage-normal.webp", 0.9), "specularTexture": ts("open-air-stage-spec.webp"), "emissiveTexture": ts("open-air-stage-emissive.webp", 1.0)}],
        "meshes": [{"name": "open_air_stage_hero_baked", "id": "open_air_stage_hero_baked", "uniqueId": 6102, "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1, "materialId": "open_air_stage_baked_hero", "materialUniqueId": 6101, "positions": pl, "normals": nl, "uvs": ul, "indices": il, "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}]}],
        "lights": [], "cameras": [],
    }
    op = os.path.join(MODELS_DIR, "open-air-stage.babylon")
    with open(op, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    print(f"[HERO STAGE v2 -> open-air-stage.babylon] draw_calls=1, verts={len(pl)//3}, tris={len(il)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_stage_geometry(mats)
    bake_and_export_stage(obj, mats, 2048)


if __name__ == "__main__":
    main()
