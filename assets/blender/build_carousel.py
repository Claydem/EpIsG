"""Hero Eldritch Maritime Grand Carousel 'Карусель «Орбита»' (carousel, 3x3 tiles, v2 — Neon Gold Standard!)
Exact 1:1 Match to assets/concepts/carousel-spec.png + Warm Island Stone, 3D Ivy Vines & Honey-Amber Lighting!

Pure Victorian-Lovecraftian maritime menagerie aesthetic (ZERO All-Seeing Eyes, ZERO Masonic compasses!):
- A. Warm Mediterranean sandstone-limestone 3x3 terrace (X, Y in [-2.96, +2.96], Z=0..0.52) with
     damp emerald-moss skirt, irregular hand-dressed ashlar blocks, open 4-step front stairs,
     4 sculpted cast-iron corner lantern bollards, 12 branching 3D coastal ivy vines with dense
     angled foliage blades cascading over stonework & coastal fern tufts blending seamlessly into island grass
- B. Ornate Carved Victorian Ticket Kiosk (Breakout 03): fluted teak pilasters, recessed wainscoting,
     arched honey-amber ticket windows with brass grilles, projecting teak counter ledges, bellcast
     standing-seam verdigris pagoda roof & climbing side ivy
- C. Circular stepped varnished-teak turntable deck (R=2.12) + warmly illuminated 8-sided mahogany &
     brass band organ core with 40 gleaming brass organ pipes, bronze shell reliefs & 16 inner cove bulbs
- D. Breakout 01: 8 richly sculpted carousel mounts at R=1.48 alternating every 45 deg:
     * 4 antique-ivory hippocampi with arched necks, flowing fin manes, chiseled heads, ears, brass
       bridles, burgundy velvet saddles with gold trim, raised articulated forelegs & S-curved ribbed
       verdigris scaly tails ending in 3-lobed fan fins
     * 4 sweeping coiled bronze nautilus-shell chariots with 11 transverse shell ribs, spiral flank
       volutes, flared fluted lip & plush burgundy velvet tufted armchair interiors
- E. Breakout 02: 12-sided Baroque scalloped rounding board with gilded scroll cartouches, 60 honey-amber
     carnival bulbs, ornate arched 'ORBITA' crest sign, 12-panel bellcast alternating verdigris/burgundy
     canopy roof with brass hip ribs & 3-ring brass armillary spire finial
- 2K Cycles procedural PBR bake (carousel-{albedo,normal,spec,emissive}.webp) -> 1 draw call
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Warm Island Stone + Ivy + Honey Amber)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Warm Sun-Baked Mediterranean Golden Travertine-Sandstone (harmonizes seamlessly with green island!)
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.172, 0.144, 0.100), (0.325, 0.276, 0.198), (0.455, 0.396, 0.296), True,  0.54),
        ("granite_paving", (0.158, 0.134, 0.096), (0.298, 0.256, 0.188), (0.422, 0.370, 0.280), True,  0.46),
        ("granite_carved", (0.196, 0.166, 0.118), (0.358, 0.308, 0.228), (0.492, 0.432, 0.334), False, 0.40),
        ("granite_moss",   (0.052, 0.138, 0.038), (0.118, 0.242, 0.064), (0.205, 0.335, 0.102), True,  0.60),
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
            # Organic Z-gradient mossy olive-green damp creeping up from island grass!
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
        bsdf.inputs['Roughness'].default_value = 0.85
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
        ("varnished_teak", (0.086, 0.044, 0.020), (0.195, 0.108, 0.050), (0.305, 0.176, 0.086), 0.48),
        ("teak_dark",      (0.042, 0.022, 0.011), (0.094, 0.052, 0.025), (0.158, 0.090, 0.044), 0.58),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.8, 12.0, 2.2)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 5.8, detail=9.0, rough=0.68, dist=0.55)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.34, dist=0.012)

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

    for fname, c0, c1, rough, b_str in (
        ("velvet_burgundy", (0.128, 0.024, 0.032), (0.285, 0.062, 0.072), 0.84, 0.22),
        ("ivory_carved",    (0.365, 0.325, 0.252), (0.585, 0.535, 0.438), 0.44, 0.18),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 20.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    for mname, c0, c1, met, rough, b_str, emi_s in (
        ("bronze_shell",    (0.165, 0.108, 0.056), (0.375, 0.262, 0.140), 0.78, 0.40, 0.32, 0.0),
        ("brass_aged",      (0.26,  0.188, 0.072), (0.56,  0.425, 0.175), 0.88, 0.32, 0.22, 0.0),
        ("brass_bright",    (0.40,  0.295, 0.115), (0.76,  0.595, 0.265), 0.90, 0.22, 0.14, 0.0),
        ("brass_organ_lit", (0.42,  0.305, 0.118), (0.78,  0.605, 0.270), 0.82, 0.26, 0.16, 0.28),
        ("iron_forged",     (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34, 0.0),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=8.0, rough=0.66, dist=0.14)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        if emi_s > 0:
            bsdf.inputs['Emission Color'].default_value = (0.95, 0.56, 0.16, 1.0)
            bsdf.inputs['Emission Strength'].default_value = emi_s
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    # Rich Warm Honey-Amber Lantern & Carnival Bulb Glow (NO white AgX burnout!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.60, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.48, 0.08, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.15

    # Warm amber kiosk interior backlight
    m, nt, nodes, links, bsdf, tc = make_base("kiosk_glow")
    bsdf.inputs['Base Color'].default_value = (0.92, 0.52, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (0.95, 0.44, 0.08, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 1.65

    return mats


# ---------------------------------------------------------------------------
# 2. Hero Geometry Builder (with 3D Creeping Ivy, Ferns & Museum-Grade Mounts)
# ---------------------------------------------------------------------------
class HeroBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.cur_part = 0
        self.part_layer = self.bm.faces.layers.int.new("anim_part")

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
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

    def ivy_vine(self, pts, normal_dir=(0, -1, 0), leaf_scale=1.0, seed=1, leaf_density=3):
        """Sculpted 3D lush creeping coastal ivy vine: woody stem + dense overlapping angled leaf clusters."""
        rng = random.Random(seed)
        if len(pts) < 2:
            return
        self.tube("ivy_stem", pts, radius=lambda t: (0.018 - 0.008 * t) * leaf_scale, segs=5)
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
                base = p0.lerp(p1, max(0.04, min(0.96, frac))) + nrm * (0.016 * leaf_scale)
                for pair_k, sgn in enumerate((1.0, -1.0)):
                    if pair_k == 1 and rng.random() < 0.28:
                        continue
                    lv = (side * sgn * rng.uniform(0.50, 0.96) + t_dir * rng.uniform(-0.42, 0.62) + nrm * rng.uniform(0.30, 0.68)).normalized()
                    lw_dir = lv.cross(nrm)
                    if lw_dir.length < 1e-4:
                        lw_dir = side
                    lw_dir.normalize()
                    llen = rng.uniform(0.115, 0.175) * leaf_scale
                    lwid = llen * rng.uniform(0.54, 0.72)
                    b2 = bmesh.new()
                    v0 = b2.verts.new(base)
                    v1 = b2.verts.new(base + lv * (llen * 0.44) + lw_dir * lwid + nrm * (0.016 * leaf_scale))
                    v2 = b2.verts.new(base + lv * llen - nrm * (0.012 * leaf_scale))
                    v3 = b2.verts.new(base + lv * (llen * 0.44) - lw_dir * lwid + nrm * (0.016 * leaf_scale))
                    b2.faces.new((v0, v1, v2, v3))
                    bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.010 * leaf_scale)
                    bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
                    self._add(b2, "ivy_leaf", smooth=False)

    def fern_tuft(self, cx, cy, cz, scale=1.0, seed=7):
        """Low lush coastal fern tuft anchoring stone plinth seam into island green grass."""
        rng = random.Random(seed)
        for i in range(7):
            ang = i * (2 * math.pi / 7.0) + rng.uniform(-0.22, 0.22)
            fl = rng.uniform(0.18, 0.28) * scale
            ca, sa = math.cos(ang), math.sin(ang)
            perp = Vector((-sa, ca, 0.0))
            p0 = Vector((cx, cy, cz))
            p1 = p0 + Vector((ca * fl * 0.52, sa * fl * 0.52, fl * 0.44))
            p2 = p0 + Vector((ca * fl, sa * fl, fl * 0.10))
            b2 = bmesh.new()
            b2.faces.new((b2.verts.new(p0), b2.verts.new(p1 + perp * 0.048 * scale),
                          b2.verts.new(p2), b2.verts.new(p1 - perp * 0.048 * scale)))
            bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.009 * scale)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "fern_blade", smooth=False)

    def lantern_bollard(self, cx, cy, z_base):
        self.box("granite_carved", cx, cy, z_base + 0.055, 0.30, 0.30, 0.11, bevel=0.012)
        self.lathe("iron_forged", cx, cy, z_base + 0.11,
                   [(0.115, 0.0), (0.072, 0.07), (0.058, 0.12), (0.046, 0.36), (0.095, 0.44)], segs=12)
        self.cyl("lantern_glow", cx, cy, z_base + 0.64, 0.058, 0.068, 0.19, segs=8)
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            self.cyl("iron_forged", cx + math.cos(a) * 0.074, cy + math.sin(a) * 0.074, z_base + 0.64, 0.010, 0.010, 0.21, segs=5)
        self.lathe("verdigris_copper", cx, cy, z_base + 0.74, [(0.12, 0.0), (0.076, 0.055), (0.024, 0.105), (0.012, 0.14)], segs=8)
        self.sphere("brass_bright", cx, cy, z_base + 0.89, 0.020, segs=7, rings=5)

    def hippocampus_mount(self, cx, cy, z_base, z_top, yaw=0.0, z_off=0.0, body_part=2):
        """Breakout 01 v2: Museum-sculpted antique-ivory hippocampus with flowing sea-mane, chiseled
        equine head, brass bridle, gilded velvet saddle, articulated forelegs & S-curved scaly verdigris tail!"""
        # Spiral-fluted gleaming brass carousel pole stays rigid on spinning rotor (part 1)
        self.cur_part = 1
        self.cyl("brass_bright", cx, cy, 0.5 * (z_base + z_top), 0.027, 0.027, z_top - z_base, segs=10)
        for zb in (z_base + 0.04, z_top - 0.04):
            self.lathe("brass_aged", cx, cy, zb - 0.03, [(0.062, 0.0), (0.040, 0.06)], segs=10)
        # Sculpted hippocampus mount rides vertically along its pole (part 2 or 3)!
        self.cur_part = body_part
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def loc(lx, ly, lz):
            p = Vector((cx, cy, z_base + 0.80 + z_off)) + rm @ Vector((lx, ly, lz))
            return (p.x, p.y, p.z)
        def loc_rot(lrot):
            return tuple((rm @ Euler(lrot, 'XYZ').to_matrix()).to_euler('XYZ'))

        # Muscular ivory barrel torso & proud breastbone
        self.sphere("ivory_carved", *loc(0, 0.08, 0.02), 0.165, sx=0.70, sy=1.35, sz=0.92, segs=14, rings=9, rot=loc_rot((0.14, 0, 0)))
        self.sphere("ivory_carved", *loc(0, 0.22, 0.06), 0.125, sx=0.74, sy=0.92, sz=1.08, segs=12, rings=8, rot=loc_rot((0.18, 0, 0)))
        # Gracefully arched equine neck (7-point smooth spline!)
        neck_pts = [loc(0, 0.18, 0.08), loc(0, 0.26, 0.19), loc(0, 0.29, 0.31), loc(0, 0.27, 0.42), loc(0, 0.24, 0.49)]
        self.tube("ivory_carved", neck_pts, radius=lambda t: 0.102 * (1.0 - 0.38 * t), segs=10)
        # Sculpted flowing scalloped sea-mane crest along back of neck!
        mane_pts = [loc(0, 0.11, 0.14), loc(0, 0.17, 0.26), loc(0, 0.18, 0.38), loc(0, 0.16, 0.48), loc(0, 0.21, 0.55)]
        self.tube("verdigris_copper", mane_pts, radius=lambda t: 0.036 * (0.65 + 0.55 * math.sin(t * math.pi)), segs=6)
        # Chiseled horse cranium + tapered muzzle + flared nostrils + pointed ears!
        self.sphere("ivory_carved", *loc(0, 0.30, 0.48), 0.088, sx=0.68, sy=1.02, sz=0.82, segs=10, rings=7, rot=loc_rot((-0.38, 0, 0)))
        self.tube("ivory_carved", [loc(0, 0.31, 0.47), loc(0, 0.40, 0.42), loc(0, 0.46, 0.37)], radius=lambda t: 0.064 - 0.022 * t, segs=8)
        for sgn in (-1.0, 1.0):
            # Pointed ears & brass cheek/bridle rings
            self.cyl("ivory_carved", *loc(sgn * 0.044, 0.25, 0.55), 0.018, 0.004, 0.075, segs=6, rot=loc_rot((-0.25, sgn * 0.22, 0)))
            self.tube("brass_bright", [loc(sgn * 0.046, 0.43, 0.38), loc(sgn * 0.068, 0.31, 0.46), loc(sgn * 0.095, 0.15, 0.24)], radius=0.009, segs=5)
        self.tube("brass_aged", [loc(-0.045, 0.42, 0.39), loc(0.0, 0.45, 0.37), loc(0.045, 0.42, 0.39)], radius=0.011, segs=5)

        # Contoured burgundy-velvet saddle with sculpted gold cantle/pommel & stirrups!
        self.box("velvet_burgundy", *loc(0, 0.03, 0.145), 0.25, 0.30, 0.095, rot=loc_rot((0, 0, 0)), bevel=0.025)
        self.box("brass_bright",    *loc(0, 0.15, 0.195), 0.23, 0.055, 0.055, rot=loc_rot((0.25, 0, 0)), bevel=0.012)
        self.box("brass_bright",    *loc(0,-0.10, 0.205), 0.24, 0.060, 0.075, rot=loc_rot((-0.28, 0, 0)), bevel=0.014)
        for sgn in (-1.0, 1.0):
            self.box("velvet_burgundy", *loc(sgn * 0.125, 0.03, 0.04), 0.036, 0.26, 0.18, rot=loc_rot((0, sgn * 0.12, 0)), bevel=0.010)
            self.box("brass_aged",      *loc(sgn * 0.132, 0.03, -0.055), 0.032, 0.27, 0.025, rot=loc_rot((0, 0, 0)), bevel=0.004)
            # Prancing articulated ivory forelegs with fetlock & bronze hoof!
            fl = [loc(sgn * 0.095, 0.22, -0.02), loc(sgn * 0.10, 0.36, -0.03 if sgn > 0 else -0.08),
                  loc(sgn * 0.095, 0.35, -0.17 if sgn > 0 else -0.22), loc(sgn * 0.095, 0.28, -0.24 if sgn > 0 else -0.30)]
            self.tube("ivory_carved", fl, radius=lambda t: 0.044 - 0.018 * t, segs=7)
            self.cyl("brass_aged", *fl[-1], 0.028, 0.024, 0.040, segs=7)

        # Sweeping S-curved ribbed verdigris sea-serpent/fish tail + bronze scale collar rings!
        tail_pts = [loc(0, -0.06, 0.00), loc(0, -0.20, -0.09), loc(0, -0.36, -0.11),
                    loc(0, -0.50, -0.01), loc(0, -0.52, 0.16), loc(0, -0.42, 0.31), loc(0, -0.29, 0.35)]
        self.tube("verdigris_copper", tail_pts, radius=lambda t: 0.128 * (1.0 - 0.72 * t), segs=10)
        # Decorative brass waist scale belt where ivory torso meets verdigris tail!
        self.sphere("brass_aged", *loc(0, -0.08, -0.01), 0.145, sx=0.82, sy=0.35, sz=0.92, segs=10, rings=6, rot=loc_rot((0.35, 0, 0)))
        # Broad 3-lobed sculpted fan tail fin!
        for ang_f, fl_f in ((-0.48, 0.22), (0.0, 0.27), (0.48, 0.22)):
            fin_p = [loc(0, -0.29, 0.35), loc(0, -0.22 + math.sin(ang_f) * 0.10, 0.35 + math.cos(ang_f) * fl_f)]
            self.tube("verdigris_copper", fin_p, radius=lambda t: 0.028 + 0.026 * math.sin(t * math.pi), segs=6)

    def nautilus_chariot(self, cx, cy, z_base, z_top, yaw=0.0):
        """Breakout 01 v2.1: Open-topped ornate bronze nautilus-shell sleigh chariot matching carousel-spec.png!
        Coiled bronze prow in front (+Y), flared fluted bronze clamshell backrest at rear (-Y),
        plush tufted crimson velvet armchair openly visible inside (ZERO poke-through!)."""
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def loc(lx, ly, lz):
            p = Vector((cx, cy, z_base + 0.04)) + rm @ Vector((lx, ly, lz))
            return (p.x, p.y, p.z)
        def loc_rot(lrot):
            return tuple((rm @ Euler(lrot, 'XYZ').to_matrix()).to_euler('XYZ'))

        # Twin slender turned brass suspension columns
        for sy_p in (-0.34, 0.34):
            self.cyl("brass_bright", *loc(0, sy_p, (z_top - z_base) * 0.5), 0.018, 0.018, z_top - z_base, segs=8)

        # 1. Carved low bronze sleigh hull & footboard cradling the velvet armchair cleanly
        self.box("bronze_shell", *loc(0.0, 0.02, 0.16), 0.44, 0.64, 0.17, rot=loc_rot((0, 0, 0)), bevel=0.045)
        self.box("brass_aged",   *loc(0.0, 0.02, 0.08), 0.36, 0.58, 0.045, rot=loc_rot((0, 0, 0)), bevel=0.012)

        # 2. Tightly coiled bronze nautilus prow curling gracefully UP at the FRONT (+Y = +0.26..+0.48)!
        prow_pts = []
        for i in range(18):
            t = i / 17.0
            ang = -0.55 * math.pi + t * 2.15 * math.pi
            rr = 0.22 * (1.0 - 0.72 * t)
            ly = 0.34 + math.cos(ang) * rr
            lz = 0.34 + math.sin(ang) * rr
            prow_pts.append(loc(0.0, ly, lz))
        self.tube("bronze_shell", prow_pts, radius=lambda t: 0.195 * (1.0 - 0.62 * t), segs=10)
        # Raised gilded spiral ridge & rib collars along front nautilus prow flanks!
        for sgn in (-1.0, 1.0):
            sp_f = [loc(sgn * (0.19 - 0.06 * t), 0.34 + math.cos(-0.4 * math.pi + t * 2.2 * math.pi) * (0.18 * (1 - 0.70 * t)),
                        0.34 + math.sin(-0.4 * math.pi + t * 2.2 * math.pi) * (0.18 * (1 - 0.70 * t))) for t in [i / 14.0 for i in range(15)]]
            self.tube("brass_bright", sp_f, radius=lambda t: 0.018 * (1.0 - 0.45 * t), segs=5)
        # Sculpted radial shell ribs hugging the front curved prow
        for ri in range(5):
            a_r = -0.35 * math.pi + ri * 0.24 * math.pi
            r_arc = [loc(math.sin(th) * 0.185, 0.34 + math.cos(a_r) * (0.20 + 0.025 * math.cos(th)),
                         0.34 + math.sin(a_r) * (0.20 + 0.025 * math.cos(th))) for th in [-1.2 + 2.4 * k / 6.0 for k in range(7)]]
            self.tube("brass_aged", r_arc, radius=0.014, segs=5)

        # 3. Flared Scalloped Bronze Shell Backrest Hood curving gracefully BEHIND seat (-Y = -0.24..-0.42)!
        for ri in range(7):
            u = (ri - 3.0) / 3.0
            fan_x = u * 0.25
            fan_curve = [
                loc(fan_x * 0.72, -0.18 - 0.04 * (1 - u * u), 0.22),
                loc(fan_x * 0.92, -0.29 - 0.07 * (1 - u * u), 0.42),
                loc(fan_x * 1.08, -0.35 - 0.08 * (1 - u * u), 0.64),
                loc(fan_x * 1.00, -0.29 - 0.06 * (1 - u * u), 0.78),
            ]
            self.tube("bronze_shell", fan_curve, radius=lambda t: 0.056 - 0.014 * t, segs=7)
            rib_out = [
                loc(fan_x * 0.74, -0.22 - 0.04 * (1 - u * u), 0.22),
                loc(fan_x * 0.95, -0.34 - 0.07 * (1 - u * u), 0.43),
                loc(fan_x * 1.11, -0.40 - 0.08 * (1 - u * u), 0.64),
                loc(fan_x * 1.02, -0.33 - 0.06 * (1 - u * u), 0.78),
            ]
            self.tube("brass_aged", rib_out, radius=0.013, segs=5)
        crown_pts = [loc(((k / 10.0) * 2 - 1) * 0.26, -0.30 - 0.06 * (1 - ((k / 10.0) * 2 - 1) ** 2), 0.78 + 0.04 * (1 - ((k / 10.0) * 2 - 1) ** 2)) for k in range(11)]
        self.tube("brass_bright", crown_pts, radius=0.020, segs=6)

        # 4. Open Plush Tufted Burgundy Velvet Armchair nestled cleanly INSIDE the bronze cradle!
        self.box("velvet_burgundy", *loc(0.0, 0.00, 0.28), 0.36, 0.36, 0.12, rot=loc_rot((0, 0, 0)), bevel=0.036)
        for vi in range(5):
            vx = (vi - 2.0) * 0.066
            v_pts = [
                loc(vx, -0.15, 0.31),
                loc(vx * 1.08, -0.22, 0.50),
                loc(vx * 1.14, -0.25, 0.69),
            ]
            self.tube("velvet_burgundy", v_pts, radius=0.042, segs=7)
        for sgn in (-1.0, 1.0):
            arm_p = [
                loc(sgn * 0.22, -0.26, 0.54),
                loc(sgn * 0.22, -0.06, 0.40),
                loc(sgn * 0.22,  0.14, 0.38),
                loc(sgn * 0.21,  0.26, 0.44),
            ]
            self.tube("brass_bright", arm_p, radius=0.024, segs=6)
            self.box("bronze_shell", *loc(sgn * 0.21, -0.02, 0.28), 0.055, 0.38, 0.22, rot=loc_rot((0, 0, 0)), bevel=0.015)
            sp_r = [loc(sgn * 0.25, -0.16 + math.cos(t * 9.5) * (0.12 * (1 - 0.68 * t)), 0.24 + math.sin(t * 9.5) * (0.12 * (1 - 0.68 * t))) for t in [i / 13.0 for i in range(14)]]
            self.tube("brass_bright", sp_r, radius=0.015, segs=5)

    def ticket_kiosk(self, kx, ky, kz):
        """Breakout 03 v2: Ornate Victorian carved teak ticket kiosk with arched barred windows,
        pilasters, counter ledges, dentil cornice, standing-seam verdigris pagoda roof & climbing ivy!"""
        # Warm stone step plinth
        self.box("granite_carved", kx, ky, kz + 0.045, 1.02, 1.02, 0.09, bevel=0.012)
        # Main dark-teak core + carved varnished-teak wainscoting panels
        self.box("teak_dark",      kx, ky, kz + 0.64, 0.78, 0.78, 1.12, bevel=0.010)
        for sx in (-0.38, 0.38):
            for sy in (-0.38, 0.38):
                # Fluted corner teak pilasters with brass capitals
                self.box("varnished_teak", kx + sx, ky + sy, kz + 0.64, 0.095, 0.095, 1.14, bevel=0.008)
                self.box("brass_aged",     kx + sx, ky + sy, kz + 1.16, 0.115, 0.115, 0.045, bevel=0.005)
        # Lower raised wainscoting panels & bronze medallions on all 4 sides
        for sgn in (-1.0, 1.0):
            self.box("varnished_teak", kx, ky + sgn * 0.395, kz + 0.30, 0.56, 0.036, 0.36, bevel=0.007)
            self.box("varnished_teak", kx + sgn * 0.395, ky, kz + 0.30, 0.036, 0.56, 0.36, bevel=0.007)
            self.sphere("bronze_shell", kx, ky + sgn * 0.415, kz + 0.30, 0.065, sx=1.0, sy=0.35, sz=1.0, segs=8, rings=5)
            self.sphere("bronze_shell", kx + sgn * 0.415, ky, kz + 0.30, 0.065, sx=0.35, sy=1.0, sz=1.0, segs=8, rings=5)
        # Arched warm honey-amber ticket windows facing -Y and +X with brass vertical grille bars & counters!
        for face in ("front", "right"):
            if face == "front":
                self.box("kiosk_glow",     kx, ky - 0.395, kz + 0.78, 0.44, 0.025, 0.36, bevel=0.0)
                self.cyl("kiosk_glow",     kx, ky - 0.395, kz + 0.96, 0.22, 0.22, 0.026, segs=14, rot=(math.pi * 0.5, 0, 0))
                self.tube("brass_aged",    [(kx + math.cos(math.pi * i / 10) * 0.23, ky - 0.41, kz + 0.96 + math.sin(math.pi * i / 10) * 0.23) for i in range(11)], radius=0.018, segs=5)
                for bx_g in (-0.12, 0.0, 0.12):
                    self.cyl("brass_aged", kx + bx_g, ky - 0.412, kz + 0.84, 0.008, 0.008, 0.46, segs=5)
                self.box("varnished_teak", kx, ky - 0.465, kz + 0.58, 0.62, 0.18, 0.052, bevel=0.008)
                self.box("brass_aged",     kx, ky - 0.485, kz + 0.615, 0.24, 0.10, 0.015, bevel=0.003)
            else:
                self.box("kiosk_glow",     kx + 0.395, ky, kz + 0.78, 0.025, 0.44, 0.36, bevel=0.0)
                self.cyl("kiosk_glow",     kx + 0.395, ky, kz + 0.96, 0.22, 0.22, 0.026, segs=14, rot=(math.pi * 0.5, 0, math.pi * 0.5))
                self.tube("brass_aged",    [(kx + 0.41, ky + math.cos(math.pi * i / 10) * 0.23, kz + 0.96 + math.sin(math.pi * i / 10) * 0.23) for i in range(11)], radius=0.018, segs=5)
                for by_g in (-0.12, 0.0, 0.12):
                    self.cyl("brass_aged", kx + 0.412, ky + by_g, kz + 0.84, 0.008, 0.008, 0.46, segs=5)
                self.box("varnished_teak", kx + 0.465, ky, kz + 0.58, 0.18, 0.62, 0.052, bevel=0.008)
        # Stepped cornice eaves + standing-seam concave verdigris pagoda roof + brass finial
        self.box("teak_dark",      kx, ky, kz + 1.22, 0.96, 0.96, 0.06, bevel=0.008)
        self.box("varnished_teak", kx, ky, kz + 1.27, 1.06, 1.06, 0.05, bevel=0.008)
        self.lathe("verdigris_copper", kx, ky, kz + 1.29, [(0.76, 0.0), (0.50, 0.15), (0.24, 0.34), (0.06, 0.50)], segs=4, smooth=False, rot=(0, 0, math.pi * 0.25))
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            self.tube("brass_aged", [(kx + math.cos(a) * r, ky + math.sin(a) * r, kz + 1.29 + dz) for r, dz in ((0.76, 0.0), (0.50, 0.15), (0.24, 0.34), (0.06, 0.50))], radius=0.015, segs=5)
        self.lathe("brass_bright", kx, ky, kz + 1.78, [(0.048, 0.0), (0.022, 0.05), (0.042, 0.10), (0.008, 0.22)], segs=8)

    def orbita_letters_3d(self, cx, cy, cz, height=0.150, depth=0.034):
        """Crisp 3D beveled bright-brass block lettering reading 'ORBITA' facing -Y."""
        t = 0.023
        lw = 0.102
        chars = "ORBITA"
        advances = {'I': 0.074}
        xs = []
        cur = 0.0
        for ch in chars:
            w = advances.get(ch, 0.138)
            xs.append((ch, cur + w * 0.5))
            cur += w
        ox0 = cx - cur * 0.5
        def bar(x, z, sx, sz, ry=0.0):
            self.box("brass_bright", x, cy, z, sx, depth, sz, rot=(0, ry, 0), bevel=0.003)
        hh = height * 0.42
        for ch, rx in xs:
            ox = ox0 + rx
            if ch == 'O':
                bar(ox - lw * 0.36, cz, t, height * 0.90)
                bar(ox + lw * 0.36, cz, t, height * 0.90)
                bar(ox, cz + hh, lw * 0.82, t)
                bar(ox, cz - hh, lw * 0.82, t)
            elif ch == 'R':
                bar(ox - lw * 0.36, cz, t, height)
                bar(ox - lw * 0.04, cz + hh, lw * 0.72, t)
                bar(ox - lw * 0.04, cz + hh * 0.05, lw * 0.72, t)
                bar(ox + lw * 0.32, cz + hh * 0.52, t, height * 0.46)
                bar(ox + lw * 0.14, cz - hh * 0.48, t, height * 0.52, ry=-0.46)
            elif ch == 'B':
                bar(ox - lw * 0.36, cz, t, height)
                bar(ox, cz + hh, lw * 0.80, t)
                bar(ox, cz, lw * 0.78, t)
                bar(ox, cz - hh, lw * 0.80, t)
                bar(ox + lw * 0.34, cz + hh * 0.50, t, height * 0.42)
                bar(ox + lw * 0.34, cz - hh * 0.50, t, height * 0.42)
            elif ch == 'I':
                bar(ox, cz, t * 1.08, height)
                bar(ox, cz + hh, lw * 0.58, t * 0.85)
                bar(ox, cz - hh, lw * 0.58, t * 0.85)
            elif ch == 'T':
                bar(ox, cz, t * 1.08, height)
                bar(ox, cz + hh, lw * 0.94, t)
            elif ch == 'A':
                bar(ox - lw * 0.24, cz, t, height * 1.02, ry=0.22)
                bar(ox + lw * 0.24, cz, t, height * 1.02, ry=-0.22)
                bar(ox, cz - height * 0.08, lw * 0.62, t)


# ---------------------------------------------------------------------------
# 3. Assemble 'Карусель «Орбита»' (carousel, 3x3, v2) 1:1 from carousel-spec.png
# ---------------------------------------------------------------------------
def build_carousel_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1925)

    # =========================================================================
    # A. WARM MEDITERRANEAN STONE 3x3 TERRACE + ORGANIC 3D IVY VINES & FERNS
    # =========================================================================
    hb.box("granite_moss", 0.0, 0.0, 0.045, 5.92, 5.92, 0.09, bevel=0.012)
    hb.box("granite_plinth",  0.00,  0.34, 0.28, 5.76, 5.16, 0.44, bevel=0.012)
    hb.box("granite_plinth", -1.99, -2.56, 0.28, 1.78, 0.64, 0.44, bevel=0.010)
    hb.box("granite_plinth",  1.99, -2.56, 0.28, 1.78, 0.64, 0.44, bevel=0.010)

    # Organic hand-dressed ashlar courses (subtle natural protrusion & size jitter — NOT rigid checkerboard!)
    for course, (zc, hc, off) in enumerate(((0.18, 0.16, 0.0), (0.36, 0.16, 0.26))):
        for i in range(10):
            p = max(-2.60, min(2.60, -2.86 + (i + 0.5) * 0.572 + off * 0.22))
            mk = "granite_plinth" if rng.random() > 0.32 else "granite_carved"
            d_jit = rng.uniform(0.072, 0.096)
            if abs(p) > 1.24:
                hb.box(mk, p, -2.89, zc, 0.54, d_jit, hc, bevel=0.012)
            hb.box(mk, p,  2.89, zc, 0.54, d_jit, hc, bevel=0.012)
            hb.box(mk, -2.89, p, zc, d_jit, 0.54, hc, bevel=0.012)
            hb.box(mk,  2.89, p, zc, d_jit, 0.54, hc, bevel=0.012)
    # Beveled perimeter coping slabs
    for i in range(10):
        p = -2.58 + i * 0.573
        mk = "granite_carved" if i % 3 == 0 else "granite_plinth"
        if abs(p) > 1.24:
            hb.box(mk, p, -2.82, 0.49, 0.55, 0.22, 0.078, bevel=0.012)
        hb.box(mk, p,  2.82, 0.49, 0.55, 0.22, 0.078, bevel=0.012)
        if abs(p) < 2.48:
            hb.box(mk, -2.82, p, 0.49, 0.22, 0.55, 0.078, bevel=0.012)
            hb.box(mk,  2.82, p, 0.49, 0.22, 0.55, 0.078, bevel=0.012)

    # Warm weathered flagstone paving grid (skipping open stair notch!)
    for ix in range(10):
        for iy in range(10):
            fx = -2.475 + ix * 0.55 + rng.uniform(-0.006, 0.006)
            fy = -2.475 + iy * 0.55 + rng.uniform(-0.006, 0.006)
            if abs(fx) < 1.15 and fy < -2.20:
                continue
            hb.box("granite_paving" if (ix + iy) % 3 != 0 else "granite_plinth", fx, fy, 0.502 + rng.uniform(-0.004, 0.004), 0.520, 0.520, 0.034, bevel=0.009)

    # Open 4-Step Front Granite Staircase (X in [-1.06, +1.06], Y=-2.90..-2.24)
    n_st = 4
    sy0, sy1 = -2.90, -2.24
    dy_s, dz_s = (sy1 - sy0) / n_st, 0.52 / n_st
    for s in range(n_st):
        sy = sy0 + (s + 0.5) * dy_s
        sh = (s + 1) * dz_s
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth", 0.0, sy, sh * 0.5, 2.12, dy_s + 0.015, sh, bevel=0.009)
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn * 1.14, -2.57, 0.30, 0.18, 0.72, 0.58, bevel=0.012)
        hb.box("granite_carved", sgn * 1.14, -2.57, 0.60, 0.22, 0.76, 0.06, bevel=0.010)

    # 4 Cast-Iron Corner Lantern Bollards
    for lx_b, ly_b in ((-2.56, -2.56), (2.56, -2.56), (-2.56, 2.56), (2.56, 2.56)):
        hb.lantern_bollard(lx_b, ly_b, 0.52)

    # Breakout 03 v2: Ornate Carved Victorian Ticket Kiosk
    hb.ticket_kiosk(-2.14, 0.56, 0.52)

    # 16 Lush Creeping 3D Mediterranean Ivy Vines climbing stonework, stairs & kiosk + Fern Tufts!
    ivy_specs = [
        # Front-left wall creeping up, cascading over coping & draping across flagstones!
        ([(-2.82, -2.93, 0.08), (-2.42, -2.94, 0.25), (-1.94, -2.94, 0.49), (-1.62, -2.84, 0.55), (-1.35, -2.66, 0.54)], (0, -1, 0.35), 1.18, 101),
        ([(-2.68, -2.94, 0.14), (-2.38, -2.94, 0.44), (-2.12, -2.84, 0.55), (-1.92, -2.60, 0.54)], (0, -1, 0.35), 1.08, 102),
        # Front-right wall & right stair cheek wall!
        ([(1.26, -2.88, 0.12), (1.26, -2.64, 0.45), (1.18, -2.48, 0.65), (1.44, -2.66, 0.54)], (0, -1, 0.42), 1.12, 103),
        ([(1.68, -2.94, 0.08), (2.18, -2.94, 0.30), (2.66, -2.93, 0.52), (2.78, -2.68, 0.54), (2.62, -2.44, 0.54)], (0, -1, 0.35), 1.18, 104),
        # Left outer wall lush ivy cascade climbing up onto terrace & wrapping ticket kiosk!
        ([(-2.94, -2.35, 0.10), (-2.94, -1.78, 0.34), (-2.92, -1.18, 0.53), (-2.68, -0.92, 0.54), (-2.42, -0.78, 0.54)], (-1, 0, 0.35), 1.16, 105),
        ([(-2.94, -0.52, 0.08), (-2.94,  0.08, 0.34), (-2.90,  0.56, 0.54), (-2.60,  0.56, 0.62), (-2.55,  0.56, 1.18), (-2.52, 0.34, 1.56)], (-1, 0, 0.25), 1.12, 106),
        ([(-2.94,  1.28, 0.10), (-2.94,  1.95, 0.36), (-2.88,  2.52, 0.54), (-2.56, 2.66, 0.54)], (-1, 0, 0.35), 1.10, 107),
        # Right outer wall & rear corners!
        ([(2.94, -2.02, 0.10), (2.94, -1.28, 0.35), (2.90, -0.56, 0.54), (2.66, -0.32, 0.54)], (1, 0, 0.35), 1.14, 108),
        ([(2.94,  0.58, 0.10), (2.94,  1.32, 0.36), (2.90,  2.04, 0.54), (2.66, 2.28, 0.54)], (1, 0, 0.35), 1.10, 109),
        ([(-1.82,  2.94, 0.10), (-1.10,  2.94, 0.34), (-0.42,  2.90, 0.54)], (0, 1, 0.35), 1.10, 110),
        ([(0.85,   2.94, 0.10), (1.58,   2.94, 0.36), (2.22,   2.90, 0.54)], (0, 1, 0.35), 1.10, 111),
        # Left stair cheek wall vine & front-left corner lantern garland!
        ([(-1.25, -2.86, 0.14), (-1.24, -2.56, 0.56), (-1.14, -2.32, 0.64), (-1.38, -2.28, 0.54)], (-1, -0.5, 0.42), 1.06, 112),
        # Terrace-top corner creeping ivy garlands hugging lantern plinths & kiosk corner!
        ([(-2.82, -2.68, 0.54), (-2.56, -2.74, 0.62), (-2.38, -2.56, 0.55), (-2.42, -2.22, 0.54)], (0, 0, 1.0), 1.02, 113),
        ([(2.82,  -2.62, 0.54), (2.58,  -2.72, 0.62), (2.40,  -2.48, 0.54)], (0, 0, 1.0), 1.00, 114),
        # Kiosk right-front pillar climbing ivy accent!
        ([(-1.72,  0.08, 0.54), (-1.72,  0.14, 0.88), (-1.72,  0.18, 1.24), (-1.70, 0.24, 1.56)], (0.7, -0.7, 0.25), 0.92, 115),
        # Delicate moss-ivy runner hugging outer carousel turntable lower curb!
        ([(-1.42, -1.68, 0.54), (-1.05, -1.86, 0.56), (-0.65, -1.96, 0.55)], (0, -0.6, 0.8), 0.92, 116),
    ]
    for pts, nrm_v, sc, sd in ivy_specs:
        hb.ivy_vine(pts, normal_dir=nrm_v, leaf_scale=sc, seed=sd, leaf_density=3)
    # Lush coastal fern tufts hugging outer stone-to-grass perimeter seam (tightly within 3x3 bounds!)
    for fx, fy, fz, fsc, fsd in (
        (-2.74, -2.76, 0.03, 1.15, 201), (2.74, -2.76, 0.03, 1.15, 202),
        (-2.76,  2.74, 0.03, 1.12, 203), (2.76,  2.74, 0.03, 1.12, 204),
        (-1.38, -2.82, 0.03, 1.02, 205), (1.38, -2.82, 0.03, 1.02, 206),
        (-2.82, -0.78, 0.03, 1.08, 207), (2.82, -0.78, 0.03, 1.08, 208),
        (-2.82,  1.25, 0.03, 1.05, 209), (2.82,  1.25, 0.03, 1.05, 210),
        (-2.36, -2.82, 0.03, 0.98, 211), (2.36, -2.82, 0.03, 0.98, 212),
    ):
        hb.fern_tuft(fx, fy, fz, scale=fsc, seed=fsd)

    # =========================================================================
    # B. CIRCULAR STEPPED VARNISHED-TEAK TURNTABLE DECK (center 0.20, 0.04)
    # =========================================================================
    ccx, ccy = 0.20, 0.04
    hb.cur_part = 0  # Outer static dark teak base curb stays anchored to stone terrace
    hb.lathe("teak_dark",      ccx, ccy, 0.52, [(2.18, 0.0), (2.18, 0.14), (2.08, 0.16)], segs=32, smooth=True)
    hb.tube("brass_aged",   [(ccx + math.cos(2 * math.pi * i / 32) * 2.17, ccy + math.sin(2 * math.pi * i / 32) * 2.17, 0.66) for i in range(32)], radius=0.022, segs=6, closed=True)
    hb.cur_part = 1  # Inner varnished turntable deck + band organ + chariots + poles SPIN LIVE!
    hb.lathe("varnished_teak", ccx, ccy, 0.68, [(2.08, 0.0), (2.08, 0.14), (2.04, 0.15)], segs=32, smooth=True)
    hb.tube("brass_bright", [(ccx + math.cos(2 * math.pi * i / 32) * 2.07, ccy + math.sin(2 * math.pi * i / 32) * 2.07, 0.82) for i in range(32)], radius=0.020, segs=6, closed=True)

    # =========================================================================
    # C. BREAKOUT 02: WARMLY ILLUMINATED 8-SIDED MAHOGANY & BRASS BAND ORGAN
    # =========================================================================
    hb.lathe("teak_dark",  ccx, ccy, 0.82, [(0.76, 0.0), (0.70, 0.16), (0.68, 1.84), (0.78, 1.98), (0.76, 2.06)], segs=8, smooth=False)
    hb.lathe("brass_aged", ccx, ccy, 0.82, [(0.74, 0.88), (0.76, 0.94), (0.74, 1.00)], segs=8, smooth=False)
    hb.lathe("brass_aged", ccx, ccy, 0.82, [(0.72, 1.78), (0.74, 1.84), (0.72, 1.90)], segs=8, smooth=False)
    for k in range(8):
        a = k * math.pi * 0.25 + math.pi * 0.125
        ca, sa = math.cos(a), math.sin(a)
        # Sculpted bronze shell/spiral relief medallion on lower panel
        hb.sphere("bronze_shell", ccx + ca * 0.66, ccy + sa * 0.66, 1.30, 0.15, sx=0.9, sy=0.38, sz=1.1, segs=10, rings=6, rot=(0, 0, a - math.pi * 0.5))
        hb.sphere("brass_bright", ccx + ca * 0.69, ccy + sa * 0.69, 1.30, 0.055, segs=8, rings=5)
        # 5 gleaming warmly-lit brass organ pipes per face!
        for pi in range(-2, 3):
            tx, ty = -sa * pi * 0.072, ca * pi * 0.072
            ph_p = 0.68 - abs(pi) * 0.08
            hb.cyl("brass_organ_lit", ccx + ca * 0.65 + tx, ccy + sa * 0.65 + ty, 2.20, 0.024, 0.024, ph_p, segs=8)
    # Warm inner ring of 16 honey-amber cove bulbs under canopy center + 16 mid-drum ring bulbs!
    for i in range(16):
        a = 2 * math.pi * i / 16.0
        hb.sphere("lantern_glow", ccx + math.cos(a) * 0.84, ccy + math.sin(a) * 0.84, 2.74, 0.032, segs=7, rings=5)
        hb.sphere("lantern_glow", ccx + math.cos(a) * 0.74, ccy + math.sin(a) * 0.74, 1.82, 0.026, segs=6, rings=4)

    # =========================================================================
    # D. BREAKOUT 01 v2: 4 SCULPTED HIPPOCAMPI & 4 NAUTILUS-SHELL CHARIOTS
    # =========================================================================
    for i in range(8):
        ang = i * math.pi * 0.25
        mx = ccx + math.cos(ang) * 1.48
        my = ccy + math.sin(ang) * 1.48
        if i % 2 == 0:
            # Alternating galloping hippocampi groups: part 2 (mounts 0, 4) vs part 3 (mounts 2, 6), neutral z_off=0!
            hb.hippocampus_mount(mx, my, 0.82, 2.72, yaw=ang, z_off=0.04, body_part=(2 if i % 4 == 0 else 3))
        else:
            hb.cur_part = 1
            hb.nautilus_chariot(mx, my, 0.82, 2.72, yaw=ang)

    # =========================================================================
    # E. BREAKOUT 02 v2: 12-SIDED BAROQUE SCALLOPED FRIEZE, 'ORBITA' & CANOPY
    # =========================================================================
    hb.cur_part = 0
    fz0, fz1, f_rad = 2.66, 3.18, 2.16
    hb.lathe("velvet_burgundy", ccx, ccy, fz0, [(f_rad, 0.0), (f_rad + 0.05, 0.08), (f_rad + 0.05, 0.44), (f_rad, 0.52)], segs=12, smooth=False)
    hb.tube("brass_aged",   [(ccx + math.cos(2 * math.pi * i / 12) * (f_rad + 0.06), ccy + math.sin(2 * math.pi * i / 12) * (f_rad + 0.06), fz0 + 0.04) for i in range(12)], radius=0.034, segs=6, closed=True)
    hb.tube("brass_bright", [(ccx + math.cos(2 * math.pi * i / 12) * (f_rad + 0.06), ccy + math.sin(2 * math.pi * i / 12) * (f_rad + 0.06), fz1 - 0.04) for i in range(12)], radius=0.034, segs=6, closed=True)
    # 12 Sculpted Baroque scalloped cartouches, hanging valance arches, verdigris bosses & gilded scrolls!
    for i in range(12):
        a = (i + 0.5) * (2 * math.pi / 12.0)
        ca, sa = math.cos(a), math.sin(a)
        tx, ty = -sa, ca
        # Baroque scalloped apron drop below each frieze panel
        sc_pts = [(ccx + ca * (f_rad + 0.055) + tx * (-0.42 + 0.84 * k / 6.0),
                   ccy + sa * (f_rad + 0.055) + ty * (-0.42 + 0.84 * k / 6.0),
                   fz0 - 0.08 * math.sin(math.pi * k / 6.0)) for k in range(7)]
        hb.tube("brass_aged", sc_pts, radius=0.022, segs=5)
        # Carved framed panel + center bronze rosette + twin scrolling gilded wave volutes!
        hb.box("verdigris_copper" if i % 2 == 0 else "bronze_shell",
               ccx + ca * (f_rad + 0.05), ccy + sa * (f_rad + 0.05), 0.5 * (fz0 + fz1), 0.048, 0.78, 0.30, rot=(0, 0, a), bevel=0.012)
        hb.sphere("brass_bright", ccx + ca * (f_rad + 0.09), ccy + sa * (f_rad + 0.09), 0.5 * (fz0 + fz1), 0.062, sx=0.55, sy=1.15, sz=1.15, segs=8, rings=5, rot=(0, 0, a))
        # Gilded upper Baroque crest scroll crowning each panel
        cr_pts = [(ccx + ca * (f_rad + 0.07) + tx * (-0.28 + 0.56 * k / 6.0),
                   ccy + sa * (f_rad + 0.07) + ty * (-0.28 + 0.56 * k / 6.0),
                   fz1 + 0.08 * math.sin(math.pi * k / 6.0)) for k in range(7)]
        hb.tube("brass_bright", cr_pts, radius=0.018, segs=5)
        # Decorative turned pendant finial at each of 12 corners
        ac = i * (2 * math.pi / 12.0)
        hb.cyl("brass_bright", ccx + math.cos(ac) * (f_rad + 0.06), ccy + math.sin(ac) * (f_rad + 0.06), fz0 - 0.07, 0.032, 0.008, 0.14, segs=7)

    # 60 Warm Honey-Amber Carnival Bulbs ringing lower & upper frieze!
    for i in range(36):
        a = 2 * math.pi * i / 36.0
        hb.sphere("lantern_glow", ccx + math.cos(a) * (f_rad + 0.095), ccy + math.sin(a) * (f_rad + 0.095), fz0 + 0.02, 0.032, segs=7, rings=5)
    for i in range(24):
        a = 2 * math.pi * i / 24.0
        hb.sphere("lantern_glow", ccx + math.cos(a) * (f_rad + 0.095), ccy + math.sin(a) * (f_rad + 0.095), fz1 - 0.02, 0.028, segs=6, rings=4)

    # Ornate Arched Baroque 'ORBITA' Front Crest Sign (facing -Y clearly!)
    hb.box("brass_aged",      ccx, ccy - f_rad - 0.11, 2.96, 1.38, 0.090, 0.36, bevel=0.016)
    hb.box("velvet_burgundy", ccx, ccy - f_rad - 0.13, 2.96, 1.26, 0.075, 0.28, bevel=0.010)
    # Sculpted arched gilded pediment crowning ORBITA sign
    arch_o = [(ccx - 0.68 + 1.36 * k / 10.0, ccy - f_rad - 0.14, 3.14 + 0.16 * math.sin(math.pi * k / 10.0)) for k in range(11)]
    hb.tube("brass_bright", arch_o, radius=0.026, segs=6)
    hb.sphere("brass_bright", ccx, ccy - f_rad - 0.14, 3.33, 0.055, segs=8, rings=5)
    hb.orbita_letters_3d(ccx, ccy - f_rad - 0.175, 2.96, height=0.150, depth=0.034)

    # 12-Panel Bellcast Alternating Verdigris / Burgundy Canopy Roof (Z=3.18..4.46)
    z0_c, z1_c, r0_c, r1_c = 3.18, 4.46, 2.28, 0.24
    def c_pt(a, t):
        f = 1.0 - math.pow(1.0 - t, 1.44)
        rr = r0_c + (r1_c - r0_c) * f
        zz = z0_c + (z1_c - z0_c) * t
        return (ccx + math.cos(a) * rr, ccy + math.sin(a) * rr, zz)

    n_seg, n_t = 12, 6
    for i in range(n_seg):
        a0, a1 = i * 2 * math.pi / n_seg, (i + 1) * 2 * math.pi / n_seg
        mk = "verdigris_copper" if i % 2 == 0 else "velvet_burgundy"
        bw = bmesh.new()
        rows = [(bw.verts.new(c_pt(a0, j / n_t)), bw.verts.new(c_pt(a1, j / n_t))) for j in range(n_t + 1)]
        for j in range(n_t):
            bw.faces.new((rows[j][0], rows[j][1], rows[j + 1][1], rows[j + 1][0]))
        bmesh.ops.recalc_face_normals(bw, faces=bw.faces[:])
        hb._add(bw, mk, smooth=True)
        hb.tube("brass_aged", [c_pt(a0, j / n_t) for j in range(n_t + 1)], radius=0.026, segs=6)

    hb.cyl("teak_dark", ccx, ccy, z0_c - 0.02, r0_c * 0.96, r0_c * 0.96, 0.06, segs=12, smooth=False)

    # Hero 3-Ring Planetary 'Orbita' Brass Armillary Spire (Z=4.44..5.35)
    hb.lathe("brass_aged", ccx, ccy, z1_c - 0.04, [(0.36, 0.0), (0.28, 0.08), (0.14, 0.16), (0.06, 0.24), (0.08, 0.29), (0.032, 0.36)], segs=16)
    oz = z1_c + 0.52
    hb.sphere("brass_bright", ccx, ccy, oz, 0.120, segs=14, rings=10)
    for rx, ry, rz_r, rr_o in ((0.42, 0.36, 0.2, 0.36), (-0.52, 0.44, 1.1, 0.34), (0.15, -0.62, 2.2, 0.28)):
        em = Euler((rx, ry, rz_r), 'XYZ').to_matrix()
        ring = [tuple(Vector((ccx, ccy, oz)) + em @ Vector((math.cos(2 * math.pi * i / 28) * rr_o, math.sin(2 * math.pi * i / 28) * rr_o, 0))) for i in range(28)]
        hb.tube("brass_bright", ring, radius=0.018, segs=6, closed=True)
    hb.cyl("brass_bright", ccx, ccy, oz + 0.28, 0.018, 0.004, 0.38, segs=8)

    mesh = bpy.data.meshes.new("Carousel_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Carousel_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_carousel(obj, mats, tex_size=2048):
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
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0020, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = tex_size // 2
    it = bpy.data.images.new("CarScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("CarAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
        an.inputs['Distance'].default_value = 0.85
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
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.20 + 0.80 * np.power(aov, 1.45)), 0, 1), 1 / 2.02) * 0.88, 0, 0.88)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.75)
    mc = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * mc) * (0.35 + 0.65 * aov), 0, 0.92)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    # Rich honey-amber emission curve (prevents washed-out white clipping!)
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
    pa = sw(alb, "carousel-albedo.webp", 92)
    pn = sw(nrm, "carousel-normal.webp", 96)
    ps = sw(spc, "carousel-spec.webp", 88)
    pe = sw(emi, "carousel-emissive.webp", 88)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Carousel_Baked_PBR")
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
    add_l("Sun", 'SUN', 3.4, (1.0, 0.92, 0.80), (7, -8, 9), (48, 12, 36))
    add_l("Fill", 'AREA', 180, (0.68, 0.80, 0.95), (-7.2, -4.8, 6.0), (60, 0, -64), 7.0)
    add_l("Rim", 'AREA', 150, (1.0, 0.84, 0.64), (3.5, 7.5, 5.5), (118, 0, 15), 6.0)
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
    cd.ortho_scale = 9.05
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0, 0.0, 2.25))
    cp = ic + Vector((-8.2, -9.2, 6.0)).normalized() * 18.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-carousel.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((-7.65, -8.55, 5.55))
    co.rotation_euler = (Vector((0, 0.0, 2.15)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "carousel_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((2.65, -3.65, 2.15))
    co.rotation_euler = (Vector((0.85, -0.75, 1.55)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "carousel_mounts_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    co.location = Vector((-1.45, -5.85, 3.85))
    co.rotation_euler = (Vector((0.20, -1.65, 3.15)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "carousel_frieze_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    co.location = Vector((-4.85, -3.95, 2.25))
    co.rotation_euler = (Vector((-1.85, 0.25, 1.15)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "carousel_kiosk_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp = os.path.join(BLENDER_DIR, "carousel.blend")
    gp = os.path.join(BLENDER_DIR, "carousel.glb")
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
    part_attr = me.attributes.get("anim_part")

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}

    def export_part(part_id, out_name, mesh_name, uid_base, pivot_b=(0.0, 0.0, 0.0)):
        px0, py0, pz0 = pivot_b[0], pivot_b[2], pivot_b[1]  # Blender (x,y,z) -> Babylon (x,z,y)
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
                px = round(float(wp.x) - px0, 4)
                py = round(float(wp.z) - py0, 4)
                pz = round(float(wp.y) - pz0, 4)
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
            a, b_i, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
            e1 = (pl[b_i] - pl[a], pl[b_i + 1] - pl[a + 1], pl[b_i + 2] - pl[a + 2])
            e2 = (pl[d] - pl[a], pl[d + 1] - pl[a + 1], pl[d + 2] - pl[a + 2])
            cx_v, cy_v, cz_v = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
            na = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
            if cx_v * na[0] + cy_v * na[1] + cz_v * na[2] > 0.0:
                vo = [vo[0], vo[2], vo[1]]
            il.extend(vo)
        bd = {
            "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
            "materials": [{"name": f"{mesh_name}_mat", "id": f"{mesh_name}_mat", "uniqueId": uid_base, "ambient": [0, 0, 0], "diffuse": [0.74, 0.72, 0.70], "specular": [0.85, 0.85, 0.85], "emissive": [1, 1, 1], "specularPower": 38, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8, "invertNormalMapX": False, "invertNormalMapY": False, "diffuseTexture": ts("carousel-albedo.webp"), "bumpTexture": ts("carousel-normal.webp", 0.9), "specularTexture": ts("carousel-spec.webp"), "emissiveTexture": ts("carousel-emissive.webp", 1.0)}],
            "meshes": [{"name": mesh_name, "id": mesh_name, "uniqueId": uid_base + 1, "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": (part_id == 0), "receiveShadows": True, "visibility": 1, "materialId": f"{mesh_name}_mat", "materialUniqueId": uid_base, "positions": pl, "normals": nl, "uvs": ul, "indices": il, "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}]}],
            "lights": [], "cameras": [],
        }
        with open(os.path.join(MODELS_DIR, out_name), 'w', encoding='utf-8') as f:
            json.dump(bd, f, separators=(',', ':'))
        print(f"  -> {out_name}: verts={len(pl)//3}, tris={len(il)//3}")

    export_part(0, "carousel.babylon",         "carousel_hero_baked",     5901, (0.0, 0.0, 0.0))
    export_part(1, "carousel-rotor.babylon",   "carousel_rotor_baked",    5911, (0.20, 0.04, 0.0))
    export_part(2, "carousel-hippo-a.babylon", "carousel_hippo_a_baked",  5921, (0.20, 0.04, 0.0))
    export_part(3, "carousel-hippo-b.babylon", "carousel_hippo_b_baked",  5931, (0.20, 0.04, 0.0))
    ev.to_mesh_clear()
    print(f"[HERO CAROUSEL v3 ANIMATED SPLIT COMPLETE] min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_carousel_geometry(mats)
    bake_and_export_carousel(obj, mats, 2048)


if __name__ == "__main__":
    main()
