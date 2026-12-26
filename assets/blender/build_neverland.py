"""Megaproject #1: 'Неверленд' (neverland, 7x7 tiles, v2 — Pure Neon AAA 4K Rebuild)
Victorian-Gothic Coastal Pleasure Citadel: Castle, 5-Headed Bronze Hydra Fountain,
Wooden Trestle Roller Coaster & Spoked Victorian Ferris Wheel.
Exact 1:1 Sculptural Match to assets/concepts/neverland-spec-v2.jpg & neverland-fountain-closeup.jpg!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Victorian-Gothic + Sea-Serpent/Hydra grandeur!
Shared 4K Cycles PBR Atlas (neverland-{albedo,normal,spec,emissive}.webp) driving:
  1. neverland.babylon             (Static 7x7 Citadel, Castle, 5-Headed Hydra, Coaster Track, Ferris A-Frame)
  2. neverland-wheel.babylon       (Rotating Spoked Ferris Wheel Rotor, centered at local axle 0,0,0)
  3. neverland-gondola.babylon     (Victorian Teak & Brass Gondola, centered at top pivot yoke 0,0,0)
  4. neverland-coaster-car.babylon (Vintage Burgundy & Brass Coaster Carriage, centered at wheel-base 0,0,0)
  + neverland_anim_meta.json       (Exact Blender->Babylon coords for wheel, 160-pt coaster spline & 9 Hydra water jets)
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator
from _organic_sculpt import sculpt_5headed_hydra, sculpt_gargoyle_spout

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Warm Weathered Granite + Cracks + Moss)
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

    def add_noise(nodes, links, vec_out, scale, detail=8.0, rough=0.66, dist=0.0):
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.016):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Warm weathered coastal granite, ashlar, paving, wet cliff basalt & velvety moss
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.140, 0.132, 0.112), (0.282, 0.266, 0.228), (0.415, 0.394, 0.342), True,  0.86, 0.54),
        ("granite_paving", (0.128, 0.120, 0.104), (0.254, 0.240, 0.208), (0.376, 0.358, 0.312), False, 0.84, 0.44),
        ("granite_carved", (0.168, 0.158, 0.136), (0.330, 0.312, 0.268), (0.478, 0.454, 0.396), False, 0.78, 0.42),
        ("basalt_wet",     (0.040, 0.046, 0.044), (0.098, 0.106, 0.102), (0.178, 0.186, 0.178), True,  0.40, 0.62),
        ("granite_moss",   (0.046, 0.074, 0.038), (0.106, 0.152, 0.074), (0.186, 0.232, 0.118), True,  0.88, 0.56),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 1.8, detail=9.0, rough=0.68, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 10.5, detail=6.0, rough=0.72)
        # Distorted organic Voronoi cracks
        nw = add_noise(nodes, links, tc.outputs['Object'], 2.6, detail=5.0, rough=0.62)
        vw, vf, va, vb, vo = _make_mix(nodes, 'VECTOR')
        vf.default_value = 0.26
        links.new(tc.outputs['Object'], va)
        links.new(nw.outputs['Color'], vb)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 1.65
        links.new(vo, vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.28, 0.28, 0.28)), (0.022, (1.0, 1.0, 1.0))])

        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.36
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        col_out = rp.outputs['Color']

        # Multiply hairline organic stone cracks into base color
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.72
        links.new(col_out, mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco

        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.15, (0.22, 0.34, 0.16)), (1.15, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.68
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo

        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        mb, mbf, mba, mbb, mbo = _make_mix(nodes, 'FLOAT')
        mbf.default_value = 0.32
        links.new(fo, mba)
        links.new(vr.outputs['Distance'], mbb)
        add_bump(nodes, links, mbo, bsdf, strength=b_str, dist=0.020)

    # Fountain basin water & shimmering jet spray (for Blender preview)
    m, nt, nodes, links, bsdf, tc = make_base("cove_water")
    nw = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=7.0, rough=0.58, dist=0.42)
    wr = add_ramp(nodes, links, nw.outputs['Fac'], [
        (0.18, (0.032, 0.125, 0.152)),
        (0.55, (0.070, 0.228, 0.245)),
        (0.88, (0.185, 0.385, 0.390)),
    ])
    links.new(wr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.09
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.22, dist=0.012)

    m, nt, nodes, links, bsdf, tc = make_base("water_foam")
    bsdf.inputs['Base Color'].default_value = (0.76, 0.90, 0.94, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (0.55, 0.78, 0.85, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.35

    # Varnished teak (coaster trestles, gondolas, benches, castle loggia) & dark timber
    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.082, 0.044, 0.022), (0.188, 0.108, 0.052), (0.296, 0.174, 0.088), 0.48),
        ("teak_dark",      (0.040, 0.022, 0.012), (0.092, 0.052, 0.026), (0.152, 0.088, 0.044), 0.62),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.5, 9.0, 1.8)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 4.5, detail=8.0, rough=0.68, dist=0.50)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.34, dist=0.012)

    # Oxidized verdigris copper (castle roofs & spires)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 2.4, detail=9.0, rough=0.68, dist=0.32)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=5.0, rough=0.72)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.36
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.18, (0.052, 0.125, 0.108)),
        (0.48, (0.125, 0.268, 0.228)),
        (0.76, (0.202, 0.382, 0.320)),
        (0.92, (0.258, 0.432, 0.358)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.42
    add_bump(nodes, links, mco, bsdf, strength=0.28, dist=0.012)

    # Patinated sea-green bronze for the 5-Headed Hydra Sculpture (exact match to neverland-fountain-closeup.jpg!)
    m, nt, nodes, links, bsdf, tc = make_base("hydra_bronze")
    nh1 = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=9.0, rough=0.68, dist=0.35)
    nh2 = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
    mh, mhf, mha, mhb, mho = _make_mix(nodes, 'FLOAT')
    mhf.default_value = 0.40
    links.new(nh1.outputs['Fac'], mha)
    links.new(nh2.outputs['Fac'], mhb)
    rp = add_ramp(nodes, links, mho, [
        (0.18, (0.042, 0.088, 0.072)),
        (0.46, (0.092, 0.175, 0.138)),
        (0.72, (0.168, 0.278, 0.212)),
        (0.90, (0.265, 0.238, 0.145)),  # rubbed golden-bronze highlights on scales!
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.72
    bsdf.inputs['Roughness'].default_value = 0.34
    add_bump(nodes, links, mho, bsdf, strength=0.42, dist=0.014)

    # Fabrics & foliage (including wf_* standardized weathering materials)
    for fname, c0, c1, rough, b_str in (
        ("velvet_burgundy", (0.125, 0.024, 0.032), (0.285, 0.062, 0.074), 0.82, 0.22),
        ("cypress_foliage", (0.032, 0.076, 0.032), (0.104, 0.184, 0.068), 0.78, 0.42),
        ("wf_ivy_leaf",     (0.042, 0.125, 0.034), (0.138, 0.278, 0.072), 0.62, 0.26),
        ("wf_fern_blade",   (0.052, 0.142, 0.038), (0.158, 0.312, 0.084), 0.65, 0.24),
        ("wf_ivy_stem",     (0.055, 0.042, 0.024), (0.112, 0.086, 0.048), 0.84, 0.34),
        ("wf_moss_pad",     (0.045, 0.118, 0.034), (0.126, 0.245, 0.068), 0.90, 0.50),
        ("wf_crack_dark",   (0.024, 0.022, 0.020), (0.052, 0.048, 0.042), 0.94, 0.40),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # Metals
    for mname, c0, c1, met, rough, b_str in (
        ("bronze_aged",  (0.155, 0.105, 0.054), (0.365, 0.255, 0.136), 0.82, 0.38, 0.30),
        ("brass_aged",   (0.255, 0.188, 0.072), (0.545, 0.415, 0.175), 0.88, 0.32, 0.22),
        ("brass_bright", (0.380, 0.285, 0.118), (0.750, 0.585, 0.268), 0.90, 0.22, 0.14),
        ("iron_forged",  (0.038, 0.042, 0.048), (0.102, 0.106, 0.116), 0.84, 0.46, 0.34),
        ("steel_rail",   (0.240, 0.245, 0.255), (0.520, 0.530, 0.545), 0.92, 0.24, 0.14),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.68, dist=0.16)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.014, 0.015, 0.018, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    # Warm honey-amber lantern & Gothic lancet window glow (rich golden warmth under AgX!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. Spline & High-Detail Sculptural Builder
# ---------------------------------------------------------------------------
def catmull_rom_closed(ctrl, samples_per_seg=10):
    n = len(ctrl)
    pts = []
    for i in range(n):
        p0 = Vector(ctrl[(i - 1) % n])
        p1 = Vector(ctrl[i])
        p2 = Vector(ctrl[(i + 1) % n])
        p3 = Vector(ctrl[(i + 2) % n])
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            p = 0.5 * ((2 * p1) + (-p0 + p2) * t +
                       (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            pts.append(p)
    return pts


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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.015, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.25)
            if bw > 1e-4:
                bmesh.ops.bevel(b2, geom=list(b2.edges), offset=bw, segments=1, affect='EDGES', clamp_overlap=True)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, depth, segs=12, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, radius, sx=1.0, sy=1.0, sz=1.0, segs=10, rings=6, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=radius)
        if sx != 1.0 or sy != 1.0 or sz != 1.0:
            bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def rock(self, mk, cx, cy, cz, rx, ry, rz, seed=1):
        r = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
        for v in b2.verts:
            p = v.co
            n = 0.76 + 0.25 * math.sin(p.x * 3.3 + seed) * math.cos(p.y * 2.9 - seed * 0.7) + 0.14 * r.uniform(-1, 1)
            v.co = Vector((p.x * rx * n, p.y * ry * n, p.z * rz * (n if p.z > -0.2 else 0.62)))
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def lathe(self, mk, cx, cy, z0, profile, segs=14, smooth=True, rot=(0, 0, 0)):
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

    def tube(self, mk, pts, radius=0.04, segs=8, smooth=True, closed=False):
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

    def strut(self, mk, p0, p1, radius=0.04, segs=6):
        self.tube(mk, [p0, p1], radius=radius, segs=segs, smooth=False)

    def balustrade(self, p0, p1, z0, h=0.46):
        """Carved classical stone balustrade with bottom plinth, turned balusters & top coping."""
        v0, v1 = Vector((p0[0], p0[1], z0)), Vector((p1[0], p1[1], z0))
        d = v1 - v0
        L = d.length
        if L < 0.15:
            return
        mid = (v0 + v1) * 0.5
        yaw = math.atan2(d.y, d.x)
        self.box("granite_carved", mid.x, mid.y, z0 + 0.055, L, 0.16, 0.11, rot=(0, 0, yaw), bevel=0.012)
        self.box("granite_carved", mid.x, mid.y, z0 + h,     L + 0.04, 0.20, 0.09, rot=(0, 0, yaw), bevel=0.015)
        nb = max(2, int(L / 0.22))
        for i in range(nb):
            t = (i + 0.5) / nb
            bp = v0.lerp(v1, t)
            self.lathe("granite_carved", bp.x, bp.y, z0 + 0.10,
                       [(0.048, 0.0), (0.032, 0.08), (0.052, 0.17), (0.030, 0.27), (0.046, 0.34)], segs=8)

    def staircase(self, x0, y0, z0, x1, y1, z1, width=1.25, steps=9):
        """Granite flight of stairs with stepped cheek walls, carved balustrades & newel piers."""
        v0, v1 = Vector((x0, y0, z0)), Vector((x1, y1, z1))
        horiz = Vector((x1 - x0, y1 - y0, 0.0))
        L = horiz.length
        yaw = math.atan2(horiz.y, horiz.x)
        right = Vector((-horiz.y, horiz.x, 0.0)).normalized()
        dz = (z1 - z0) / steps
        dl = L / steps
        for i in range(steps):
            t = (i + 0.5) / steps
            sp = Vector((x0 + horiz.x * t, y0 + horiz.y * t, z0 + (i + 0.5) * dz))
            h_col = (i + 1) * dz + 0.08
            self.box("granite_paving" if i % 2 == 0 else "granite_carved",
                     sp.x, sp.y, z0 + h_col * 0.5 - 0.04, dl + 0.05, width, h_col, rot=(0, 0, yaw), bevel=0.010)
        # Flanking sloping stone cheek balustrades + top/bottom newel piers
        pitch = math.atan2(z1 - z0, L)
        diag = math.hypot(L, z1 - z0)
        mid = (v0 + v1) * 0.5
        for sgn in (-1.0, 1.0):
            off = right * (sgn * (width * 0.5 + 0.11))
            # Solid stone stringer wall beneath rail
            for i in range(steps):
                t = (i + 0.5) / steps
                cp = Vector((x0 + horiz.x * t, y0 + horiz.y * t, z0)) + off
                ch = (i + 1) * dz + 0.26
                self.box("granite_plinth", cp.x, cp.y, z0 + ch * 0.5, dl + 0.04, 0.18, ch, rot=(0, 0, yaw), bevel=0.010)
            # Sloped coping rail
            rm_pt = mid + off + Vector((0, 0, 0.42))
            self.box("granite_carved", rm_pt.x, rm_pt.y, rm_pt.z, diag + 0.18, 0.22, 0.09,
                     rot=(0, -pitch, yaw), bevel=0.014)
            # Bottom & top newel piers
            for ep in (v0 + off, v1 + off):
                self.box("granite_carved", ep.x, ep.y, ep.z + 0.30, 0.28, 0.28, 0.62, rot=(0, 0, yaw), bevel=0.014)
                self.box("granite_carved", ep.x, ep.y, ep.z + 0.64, 0.34, 0.34, 0.08, rot=(0, 0, yaw), bevel=0.012)

    def gable_roof(self, mk, cx, cy, z0, w, d, h, along_x=True):
        hw, hd = w * 0.5, d * 0.5
        b2 = bmesh.new()
        if along_x:
            v = [
                b2.verts.new((cx - hw, cy - hd, z0)),
                b2.verts.new((cx + hw, cy - hd, z0)),
                b2.verts.new((cx + hw, cy,      z0 + h)),
                b2.verts.new((cx - hw, cy,      z0 + h)),
                b2.verts.new((cx + hw, cy + hd, z0)),
                b2.verts.new((cx - hw, cy + hd, z0)),
            ]
            b2.faces.new((v[0], v[1], v[2], v[3]))
            b2.faces.new((v[1], v[4], v[2]))
            b2.faces.new((v[4], v[5], v[3], v[2]))
            b2.faces.new((v[5], v[0], v[3]))
            b2.faces.new((v[5], v[4], v[1], v[0]))
            self.strut("bronze_aged", (cx - hw - 0.04, cy, z0 + h + 0.04), (cx + hw + 0.04, cy, z0 + h + 0.04), radius=0.048, segs=6)
            # Standing-seam roof ribs
            n_rib = max(4, int(w / 0.34))
            for i in range(n_rib + 1):
                rx = cx - hw + i * (w / n_rib)
                self.strut("bronze_aged", (rx, cy, z0 + h + 0.02), (rx, cy - hd, z0 + 0.02), radius=0.016, segs=4)
                self.strut("bronze_aged", (rx, cy, z0 + h + 0.02), (rx, cy + hd, z0 + 0.02), radius=0.016, segs=4)
        else:
            v = [
                b2.verts.new((cx - hw, cy - hd, z0)),
                b2.verts.new((cx,      cy - hd, z0 + h)),
                b2.verts.new((cx,      cy + hd, z0 + h)),
                b2.verts.new((cx - hw, cy + hd, z0)),
                b2.verts.new((cx + hw, cy - hd, z0)),
                b2.verts.new((cx + hw, cy + hd, z0)),
            ]
            b2.faces.new((v[0], v[4], v[1]))
            b2.faces.new((v[4], v[5], v[2], v[1]))
            b2.faces.new((v[5], v[3], v[2]))
            b2.faces.new((v[3], v[0], v[1], v[2]))
            b2.faces.new((v[3], v[5], v[4], v[0]))
            self.strut("bronze_aged", (cx, cy - hd - 0.04, z0 + h + 0.04), (cx, cy + hd + 0.04, z0 + h + 0.04), radius=0.048, segs=6)
            n_rib = max(4, int(d / 0.34))
            for i in range(n_rib + 1):
                ry = cy - hd + i * (d / n_rib)
                self.strut("bronze_aged", (cx, ry, z0 + h + 0.02), (cx - hw, ry, z0 + 0.02), radius=0.016, segs=4)
                self.strut("bronze_aged", (cx, ry, z0 + h + 0.02), (cx + hw, ry, z0 + 0.02), radius=0.016, segs=4)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def gothic_turret(self, cx, cy, z0, z_eave, z_tip, r=0.52, pennant=True, dormer=False):
        """Detailed Gothic cylindrical turret with machicolations, glowing lancets & steep ribbed verdigris spire."""
        h = z_eave - z0
        self.cyl("granite_plinth", cx, cy, z0 + h * 0.5, r * 1.07, r * 0.96, h, segs=16)
        # Molded stringcourse rings
        self.cyl("granite_carved", cx, cy, z0 + h * 0.45, r * 1.04, r * 1.04, 0.12, segs=16)
        # Corbeled machicolation collar + individual stone corbel brackets!
        self.lathe("granite_carved", cx, cy, z_eave - 0.34, [(r * 0.96, 0.0), (r * 1.16, 0.16), (r * 1.24, 0.34)], segs=16)
        for k in range(10):
            a = 2 * math.pi * k / 10.0
            self.box("granite_carved", cx + math.cos(a) * r * 1.06, cy + math.sin(a) * r * 1.06, z_eave - 0.24,
                     0.10, 0.14, 0.22, rot=(0, 0, a), bevel=0.008)
        # Glowing Gothic lancet windows around upper turret drum
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            wx = cx + math.cos(a) * (r * 0.96)
            wy = cy + math.sin(a) * (r * 0.96)
            self.box("granite_carved", wx, wy, z_eave - 0.85, 0.09, 0.26, 0.56, rot=(0, 0, a), bevel=0.008)
            self.box("lantern_glow",   cx + math.cos(a) * (r * 0.99), cy + math.sin(a) * (r * 0.99), z_eave - 0.85,
                     0.04, 0.16, 0.44, rot=(0, 0, a), bevel=0.0)
        # Steep concave verdigris copper conical spire with bronze hip ribs
        sh = z_tip - z_eave
        prof = [(r * 1.32, 0.0), (r * 0.86, sh * 0.24), (r * 0.46, sh * 0.54), (r * 0.18, sh * 0.82), (0.035, sh)]
        self.lathe("verdigris_copper", cx, cy, z_eave, prof, segs=16)
        for k in range(8):
            a = 2 * math.pi * k / 8.0
            pts_r = [(cx + math.cos(a) * (rr + 0.012), cy + math.sin(a) * (rr + 0.012), z_eave + dz) for rr, dz in prof]
            self.tube("bronze_aged", pts_r, radius=0.018, segs=5)
        if dormer:
            for a_d in (-math.pi * 0.5, -math.pi * 0.85, -math.pi * 0.15):
                dx = cx + math.cos(a_d) * (r * 0.88)
                dy = cy + math.sin(a_d) * (r * 0.88)
                self.box("granite_carved", dx, dy, z_eave + 0.32, 0.28, 0.26, 0.46, rot=(0, 0, a_d), bevel=0.008)
                self.box("lantern_glow", dx + math.cos(a_d) * 0.13, dy + math.sin(a_d) * 0.13, z_eave + 0.30,
                         0.04, 0.14, 0.28, rot=(0, 0, a_d), bevel=0.0)
                self.cyl("verdigris_copper", dx, dy, z_eave + 0.72, 0.22, 0.02, 0.38, segs=6)
        # Ornate brass finial spire + fluttering burgundy pennant
        self.sphere("brass_bright", cx, cy, z_tip + 0.06, 0.082, segs=10, rings=6)
        self.cyl("brass_bright", cx, cy, z_tip + 0.32, 0.034, 0.008, 0.62, segs=8)
        if pennant:
            self.box("velvet_burgundy", cx + 0.26, cy, z_tip + 0.44, 0.50, 0.026, 0.18, rot=(0.0, 0.05, -0.18), bevel=0.004)

    def gothic_window(self, cx, cy, cz, w=0.34, h=0.86, yaw=0.0):
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def bx(mk, lx, ly, lz, sx, sy, sz, rot_l=(0, 0, 0)):
            wp = Vector((cx, cy, cz)) + rm @ Vector((lx, ly, lz))
            self.box(mk, wp.x, wp.y, wp.z, sx, sy, sz, rot=(rot_l[0], rot_l[1], rot_l[2] + yaw), bevel=0.008)
        bx("granite_carved", 0, 0.00, 0, w + 0.12, 0.12, h + 0.10)
        bx("lantern_glow",   0, -0.055, 0, w, 0.04, h)
        # Pointed gothic ^ arch cap & tracery mullions
        bx("iron_forged", 0, -0.072, 0, 0.028, 0.025, h)
        bx("iron_forged", 0, -0.072, h * 0.12, w, 0.025, 0.028)
        bx("iron_forged", 0, -0.072, -h * 0.18, w, 0.025, 0.028)
        bx("granite_carved", -w * 0.24, -0.02, h * 0.55, w * 0.60, 0.14, 0.09, rot_l=(0, -0.56, 0))
        bx("granite_carved",  w * 0.24, -0.02, h * 0.55, w * 0.60, 0.14, 0.09, rot_l=(0,  0.56, 0))
        bx("granite_carved", 0, -0.04, -h * 0.54, w + 0.22, 0.18, 0.08)

    def wall_sconce(self, cx, cy, cz, out_vec=(0, -1)):
        ov = Vector((out_vec[0], out_vec[1], 0)).normalized()
        lp = Vector((cx, cy, cz)) + ov * 0.14
        self.strut("iron_forged", (cx, cy, cz + 0.08), (lp.x, lp.y, cz + 0.08), radius=0.016, segs=5)
        self.cyl("iron_forged", lp.x, lp.y, cz + 0.07, 0.075, 0.016, 0.08, segs=6)
        self.cyl("lantern_glow", lp.x, lp.y, cz - 0.03, 0.054, 0.066, 0.14, segs=6)
        self.cyl("iron_forged", lp.x, lp.y, cz - 0.12, 0.020, 0.056, 0.05, segs=6)

    def park_lantern(self, cx, cy, z_base):
        self.lathe("iron_forged", cx, cy, z_base, [
            (0.10, 0.0), (0.085, 0.14), (0.046, 0.28), (0.034, 0.92), (0.058, 0.98)
        ], segs=8)
        self.cyl("lantern_glow", cx, cy, z_base + 1.12, 0.068, 0.088, 0.24, segs=6)
        self.cyl("verdigris_copper", cx, cy, z_base + 1.29, 0.13, 0.016, 0.13, segs=6)

    def park_bench(self, cx, cy, z_base, yaw=0.0):
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def bx(mk, lx, ly, lz, sx, sy, sz, rot_l=(0, 0, 0)):
            wp = Vector((cx, cy, z_base)) + rm @ Vector((lx, ly, lz))
            self.box(mk, wp.x, wp.y, wp.z, sx, sy, sz, rot=(rot_l[0], rot_l[1], rot_l[2] + yaw), bevel=0.008)
        for sx in (-0.36, 0.36):
            bx("iron_forged", sx, 0.0, 0.16, 0.04, 0.34, 0.32)
            bx("iron_forged", sx, 0.15, 0.38, 0.04, 0.04, 0.36, rot_l=(-0.18, 0, 0))
        for sy in (-0.11, 0.0, 0.11):
            bx("varnished_teak", 0, sy, 0.29, 0.88, 0.085, 0.035)
        for sz in (0.38, 0.48, 0.58):
            bx("varnished_teak", 0, 0.14 + (sz - 0.38) * 0.22, sz, 0.88, 0.035, 0.078, rot_l=(-0.18, 0, 0))

    def cypress_tree(self, cx, cy, z_base, h=2.5, r=0.38, seed=1):
        rng = random.Random(seed)
        self.cyl("teak_dark", cx, cy, z_base + 0.28, 0.085, 0.055, 0.56, segs=7)
        for i in range(8):
            t = i / 7.0
            tz = z_base + 0.42 + t * (h - 0.58)
            tr = r * (1.02 - 0.76 * (t ** 1.18))
            self.cyl("cypress_foliage", cx + rng.uniform(-0.025, 0.025), cy + rng.uniform(-0.025, 0.025), tz,
                     tr, tr * 0.34, (h - 0.46) * 0.30, segs=8, smooth=False)

    def sculpt_hydra_head(self, base_pt, head_pt, look_dir, neck_ctrl, scale=1.0):
        """Smoothly curved sinuous patinated-bronze Sea-Hydra neck, horned dragon crest, roaring jaws & dorsal spikes."""
        # Smooth Catmull-Rom open interpolation along neck control points (eliminates polyline kinks!)
        raw = [Vector(p) for p in neck_ctrl]
        ext = [raw[0] - (raw[1] - raw[0])] + raw + [raw[-1] + (raw[-1] - raw[-2])]
        pts = []
        for i in range(len(raw) - 1):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            for s in range(6):
                t = s / 6.0
                t2, t3 = t * t, t * t * t
                pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        pts.append(raw[-1])
        self.tube("hydra_bronze", pts, radius=lambda t: (0.148 * (1.0 - 0.42 * t)) * scale, segs=12, smooth=True)
        # Sculpted dorsal ridge fin plates along the smooth curving neck!
        for i in range(2, len(pts) - 1, 2):
            sp = pts[i]
            tang = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            up_n = Vector((0, 0, 1)) - tang * tang.z
            if up_n.length < 0.1:
                up_n = Vector((0, 1, 0))
            up_n.normalize()
            self.cyl("hydra_bronze", *(sp + up_n * 0.085 * scale), 0.032 * scale, 0.004 * scale, 0.11 * scale, segs=5)

        # Oriented Fierce Sea-Dragon / Hydra Head at head_pt looking along look_dir
        hp = Vector(head_pt)
        fwd = Vector(look_dir).normalized()
        right = fwd.cross(Vector((0, 0, 1)))
        if right.length < 0.05:
            right = Vector((1, 0, 0))
        right.normalize()
        up = right.cross(fwd).normalized()
        rm = Matrix((right, fwd, up)).transposed().to_euler('XYZ')

        def h_sphere(mk, lx, ly, lz, rad, sx=1.0, sy=1.0, sz=1.0):
            wp = hp + right * (lx * scale) + fwd * (ly * scale) + up * (lz * scale)
            self.sphere(mk, wp.x, wp.y, wp.z, rad * scale, sx=sx, sy=sy, sz=sz, segs=10, rings=7, rot=rm)

        # Angular sculpted dragon skull, ridged brow, flared snout & open roaring lower jaw
        h_sphere("hydra_bronze",  0.00,  0.00,  0.02, 0.125, sx=0.84, sy=1.28, sz=0.86)
        h_sphere("hydra_bronze",  0.00,  0.16,  0.045, 0.084, sx=0.72, sy=1.45, sz=0.58)  # elongated upper snout
        h_sphere("hydra_bronze",  0.00,  0.14, -0.068, 0.068, sx=0.66, sy=1.35, sz=0.40) # roaring open lower jaw
        h_sphere("void_dark",     0.00,  0.15, -0.01, 0.056, sx=0.64, sy=0.95, sz=0.52)
        for sgn in (-1.0, 1.0):
            h0 = hp + right * (sgn * 0.062 * scale) + fwd * (-0.01 * scale) + up * (0.075 * scale)
            h1 = h0 + right * (sgn * 0.072 * scale) - fwd * (0.11 * scale) + up * (0.095 * scale)
            h2 = h1 + right * (sgn * 0.035 * scale) - fwd * (0.10 * scale) + up * (0.055 * scale)
            self.tube("hydra_bronze", [h0, h1, h2], radius=lambda t: (0.028 * (1.0 - 0.74 * t)) * scale, segs=6)
            # Swept aquatic gill fins on cheeks
            c0 = hp + right * (sgn * 0.082 * scale) - fwd * (0.02 * scale)
            c1 = c0 + right * (sgn * 0.095 * scale) - fwd * (0.12 * scale) - up * (0.02 * scale)
            self.tube("hydra_bronze", [c0, c1], radius=lambda t: (0.024 * (1.0 - 0.72 * t)) * scale, segs=5)
            h_sphere("brass_aged", sgn * 0.068, 0.072, 0.056, 0.022)
            fp = hp + right * (sgn * 0.036 * scale) + fwd * (0.22 * scale) + up * (0.010 * scale)
            self.cyl("brass_aged", fp.x, fp.y, fp.z, 0.011 * scale, 0.002 * scale, 0.052 * scale, segs=5)

        mouth_origin = hp + fwd * (0.21 * scale)
        return mouth_origin, fwd


# ---------------------------------------------------------------------------
# 3. Exact Coaster Spline & Ferris Wheel Constants (Shared with Babylon.js!)
# ---------------------------------------------------------------------------
COASTER_CTRL = [
    (-5.65, -4.75, 2.35),  # Front-left coastal banked curve entry
    (-5.82, -2.25, 3.05),  # Climb up left outer lift hill
    (-5.78,  0.85, 4.75),  # High lift hill flank beside castle loggia
    (-5.42,  3.85, 5.95),  # High rear-left crest!
    (-3.35,  5.68, 5.55),  # Sweeping behind castle keep
    (-0.25,  5.82, 6.25),  # Rear high peak behind tall turret!
    ( 2.45,  5.45, 5.15),  # Diving past rear-right behind Ferris Wheel
    ( 2.85,  3.25, 3.65),  # Swooping down between Castle & Ferris terrace
    ( 1.95,  1.25, 3.85),  # Elevated hill crest beside castle east flank
    ( 0.85, -0.35, 3.55),  # Wait — keep clear of castle stairs! Let's route cleanly around rear-left!
]

# Carefully verified NON-INTERSECTING closed coaster loop wrapping LEFT, REAR & FRONT-LEFT!
# Castle sits in X in [-3.4, +1.2], Y in [0.1, +4.4] (terrace Z=3.05).
# Ferris Wheel sits at center (+3.95, +0.95), radius 3.45, yaw = 0.42 rad -> X in [+1.8..+6.1], Y in [-1.8..+3.8].
# Courtyard & Hydra Fountain sit in X in [-1.6..+3.2], Y in [-5.6..-1.0] (Z=1.56).
# So the coaster wraps cleanly around:
#   - Front-left coastal curve: (-1.45, -5.55) -> (-5.45, -5.35) -> (-5.95, -2.45)
#   - Steep left outer lift hill: (-5.95, -2.45) -> (-5.85, +1.55) -> (-5.45, +4.65)
#   - High rear viaduct behind castle: (-3.25, +5.95) -> (0.45, +5.95) -> (+3.55, +5.65)
#   - Rear-right sweeping helix turn cleanly behind Ferris Wheel: (+5.65, +4.65) -> (+5.45, +3.65) -> (+2.15, +4.85)
#   - Wait: an even cleaner oval figure along the concept (matching neverland-spec-v2.jpg 1:1!!):
#   Look at neverland-spec-v2.jpg:
#     * Outer sweep climbs HIGH along the LEFT side (`X = -5.85`, `Z = 2.4 -> 5.6`) & behind the Castle (`Y = +5.75`, `Z = 5.4 -> 4.2`) to the rear-right behind the Ferris Wheel (`X = +2.8, Y = +5.2`),
#     * Then loops cleanly back INSIDE along the rear-left cliff (`(-1.5, +4.85) -> (-4.45, +3.65) -> (-4.75, +0.55) -> (-4.55, -2.85) -> (-1.65, -4.65) -> (-4.85, -5.25)`)!
#   Let's check every single point's clearance from Castle `[-3.4..+1.3, +0.1..+4.3]` & Hydra `(0.65, -3.45)` & Ferris `(3.95, 0.95)`:
COASTER_LOOP_CTRL = [
    (-5.78, -4.95, 2.35),  # 0: Front-left outer curve (Z=2.35 above 1.56 sea-wall)
    (-5.95, -1.95, 3.65),  # 1: Left lift hill climbing smoothly
    (-5.88,  1.65, 5.45),  # 2: Left outer crest beside castle
    (-5.25,  4.85, 5.85),  # 3: High rear-left peak!
    (-2.25,  5.98, 5.20),  # 4: Rear castle viaduct
    ( 1.25,  5.92, 5.75),  # 5: Rear-right tall camelback peak (clearly behind castle & Ferris!)
    ( 3.95,  5.48, 4.55),  # 6: High turn behind Ferris Wheel
    ( 2.65,  4.58, 3.85),  # 7: Inner return behind east turret (Y=4.58 > castle max Y=4.15!)
    (-0.85,  4.92, 4.35),  # 8: Inner camelback behind castle keep
    (-4.15,  4.25, 4.15),  # 9: Swooping down inside left cliff
    (-4.58,  1.25, 3.45),  # 10: Mid-left drop parallel to lift hill (1.30m clear of outer track!)
    (-4.48, -2.15, 2.55),  # 11: Low fast sweep past west castle cliff
    (-2.45, -4.35, 2.25),  # 12: Diving past courtyard west flank (generous clearance from Hydra!)
    (-2.15, -5.55, 2.52),  # 13: Dramatic banked front-center-left coastal horseshoe!
    (-4.15, -5.68, 2.20),  # 14: Sweeping back along front-left sea-wall!
]

FERRIS_CENTER = (4.10, 0.55, 6.88)   # (x, y, axle_z) -> bottom gondola cleanly clears boarding deck!
FERRIS_YAW    = 0.44                 # angled photogenically facing the courtyard & camera!
FERRIS_RADIUS = 3.12
FERRIS_GONDOLAS = 14


# ---------------------------------------------------------------------------
# 4. Build Complete Neverland v2 Scene (Static Citadel + Animated Sub-Actors)
# ---------------------------------------------------------------------------
def build_neverland_actors(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1924)

    # =========================================================================
    # A. MONUMENTAL 7x7 COASTAL GRANITE & BASALT CITADEL BASTION (X,Y in [-6.86, +6.86])
    # =========================================================================
    Z_COURT = 1.56
    Z_CASTLE = 3.05
    Z_FERRIS = 2.38

    # Base submerged mossy granite footing & main sea-wall plinth
    hb.box("granite_moss",   0.0, 0.0, 0.22, 13.72, 13.72, 0.44, bevel=0.04)
    hb.box("granite_plinth", 0.0, 0.0, 0.94, 13.44, 13.44, 1.12, bevel=0.04)
    hb.box("granite_paving", 0.0, 0.0, 1.52, 13.64, 13.64, 0.12, bevel=0.025)

    # Individually staggered ashlar wall stones + vertical buttress pilasters around ALL 4 sea-walls!
    def build_seawall_run(x0, y0, x1, y1, axis, n_sign, z_bot=0.38, z_top=1.52):
        L = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        rows = 3
        rh = (z_top - z_bot) / rows
        n_blk = max(6, int(L / 0.82))
        bl = L / n_blk
        for r in range(rows):
            rz = z_bot + (r + 0.5) * rh
            for i in range(n_blk):
                tm = (i + 0.5) / n_blk
                bump = rng.uniform(-0.015, 0.028)
                mk = "granite_carved" if (i + r) % 3 == 0 else "granite_plinth"
                if axis == 'X':
                    hb.box(mk, x0 + tm * (x1 - x0), y0 + n_sign * bump, rz, bl - 0.03, 0.16, rh - 0.025, bevel=0.018)
                else:
                    hb.box(mk, x0 + n_sign * bump, y0 + tm * (y1 - y0), rz, 0.16, bl - 0.03, rh - 0.025, bevel=0.018)
        # Vertical projecting fortress buttresses
        nb = max(3, int(L / 1.95))
        for i in range(nb + 1):
            t = i / nb
            if axis == 'X':
                bx = x0 + t * (x1 - x0)
                if abs(bx - 2.35) < 1.1 and y0 < -6.0:
                    continue  # leave clear for front-right gatehouse!
                hb.box("granite_carved", bx, y0 + n_sign * 0.14, 0.90, 0.42, 0.36, 1.38, bevel=0.022)
                hb.box("granite_carved", bx, y0 + n_sign * 0.14, 1.62, 0.48, 0.42, 0.10, bevel=0.016)
            else:
                by = y0 + t * (y1 - y0)
                hb.box("granite_carved", x0 + n_sign * 0.14, by, 0.90, 0.36, 0.42, 1.38, bevel=0.022)
                hb.box("granite_carved", x0 + n_sign * 0.14, by, 1.62, 0.42, 0.48, 0.10, bevel=0.016)

    build_seawall_run(-6.70, -6.72,  6.70, -6.72, 'X', -1.0)
    build_seawall_run(-6.70,  6.72,  6.70,  6.72, 'X', +1.0)
    build_seawall_run(-6.72, -6.70, -6.72,  6.70, 'Y', -1.0)
    build_seawall_run( 6.72, -6.70,  6.72,  6.70, 'Y', +1.0)

    # Organic weathered coastal basalt cliff outcrops hugging sea-wall corners & waterlines!
    cliff_specs = [
        (-6.85, -6.75, 0.55, 0.95, 0.90, 0.68, 11), (-6.95, -3.45, 0.46, 0.72, 1.15, 0.55, 12),
        (-6.90,  0.45, 0.52, 0.78, 1.25, 0.62, 13), (-6.85,  5.95, 0.62, 1.05, 1.05, 0.75, 14),
        (-2.65, -6.92, 0.48, 1.15, 0.68, 0.55, 15), ( 5.95, -6.82, 0.56, 1.02, 0.88, 0.66, 16),
        ( 6.88, -2.55, 0.52, 0.78, 1.22, 0.62, 17), ( 6.92,  2.85, 0.58, 0.85, 1.35, 0.70, 18),
        ( 6.75,  6.72, 0.62, 1.05, 1.02, 0.76, 19), ( 0.45,  6.92, 0.52, 1.35, 0.75, 0.60, 20),
    ]
    for cx_r, cy_r, cz_r, rx, ry, rz, sd in cliff_specs:
        hb.rock("basalt_wet", cx_r, cy_r, cz_r, rx, ry, rz, seed=sd)
        hb.rock("granite_moss", cx_r * 0.98, cy_r * 0.98, cz_r + rz * 0.45, rx * 0.72, ry * 0.72, rz * 0.35, seed=sd + 50)

    # Low stone perimeter parapet walls + carved coping around courtyard & promenade
    hb.box("granite_carved", -2.95, -6.68, 1.84, 7.60, 0.28, 0.56, bevel=0.018)
    hb.box("granite_carved",  5.18, -6.68, 1.84, 3.25, 0.28, 0.56, bevel=0.018)
    hb.box("granite_carved", -6.68,  0.00, 1.84, 0.28, 13.30, 0.56, bevel=0.018)
    hb.box("granite_carved",  6.68, -4.45, 1.84, 0.28, 4.45, 0.56, bevel=0.018)
    hb.box("granite_carved",  0.00,  6.68, 1.84, 13.30, 0.28, 0.56, bevel=0.018)

    # FRONT-RIGHT GRAND COASTAL GOTHIC GATEHOUSE (cx = +2.35, cy = -6.68, matching neverland-spec-v2.jpg!)
    gx, gy = 2.35, -6.65
    # Entry stone steps descending cleanly in front
    for si in range(4):
        hb.box("granite_paving", gx, gy - 0.38 - si * 0.16, 1.36 - si * 0.22, 1.65 + si * 0.14, 0.24, 0.24, bevel=0.012)
    # Flanking heavy crenellated stone gatehouse piers + pointed Gothic portal gable!
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", gx + sgn * 1.12, gy, 2.35, 0.66, 0.72, 1.68, bevel=0.020)
        hb.box("granite_carved", gx + sgn * 1.12, gy, 3.24, 0.76, 0.82, 0.14, bevel=0.016)
        hb.box("granite_carved", gx + sgn * 1.12, gy, 3.44, 0.56, 0.62, 0.26, bevel=0.014)
        hb.wall_sconce(gx + sgn * 0.92, gy - 0.38, 2.45, out_vec=(0, -1))
    # Pointed Gothic gatehouse arch wall, gable pediment & bronze finial
    hb.box("granite_carved", gx, gy, 3.22, 1.72, 0.54, 0.72, bevel=0.018)
    hb.box("granite_carved", gx - 0.45, gy, 3.74, 1.12, 0.58, 0.18, rot=(0,  0.52, 0), bevel=0.014)
    hb.box("granite_carved", gx + 0.45, gy, 3.74, 1.12, 0.58, 0.18, rot=(0, -0.52, 0), bevel=0.014)
    hb.cyl("brass_aged", gx, gy, 4.18, 0.04, 0.01, 0.45, segs=6)
    # Recessed dark archway + radiating stone voussoirs + wrought-iron spiked portcullis gate!
    hb.box("void_dark", gx, gy + 0.06, 2.28, 1.38, 0.36, 1.44, bevel=0.0)
    for k in range(11):
        a = math.pi * (k + 0.5) / 11.0
        vx = gx + math.cos(a) * 0.76
        vz = 2.34 + math.sin(a) * 0.64
        hb.box("granite_carved", vx, gy - 0.22, vz, 0.16, 0.24, 0.18, rot=(0, a - math.pi * 0.5, 0), bevel=0.012)
    for bi in range(7):
        bx_g = gx - 0.54 + bi * 0.18
        hb.cyl("iron_forged", bx_g, gy - 0.04, 2.26, 0.018, 0.018, 1.38, segs=6)
    for bz_g in (1.88, 2.34, 2.74):
        hb.box("iron_forged", gx, gy - 0.04, bz_g, 1.28, 0.03, 0.035, bevel=0.004)
    # Stone courtyard obelisk flanking right of gatehouse (seen in Breakout 02!)
    hb.box("granite_carved", 4.35, -5.65, 1.92, 0.62, 0.62, 0.72, bevel=0.018)
    hb.cyl("granite_carved", 4.35, -5.65, 2.95, 0.24, 0.05, 1.42, segs=4, rot=(0, 0, math.pi * 0.25), smooth=False)

    # =========================================================================
    # B. RAISED UPPER CASTLE TERRACE (Z=3.05), RIGHT FERRIS TERRACE (Z=2.38),
    #    VAULTED STONE GROTTO ARCHWAY & TWIN GRAND SYMMETRICAL STAIRCASES!
    # =========================================================================
    # Upper Castle Terrace (X in [-4.0, +1.8], Y in [-0.7, +4.4], Z = 1.56..3.05)
    hb.box("granite_plinth", -1.10, 1.85, 2.28, 5.75, 5.05, 1.48, bevel=0.03)
    hb.box("granite_paving", -1.10, 1.85, 3.03, 5.90, 5.20, 0.10, bevel=0.02)
    # Organic rocky cliff buttresses hugging the castle's left-west cliff beneath coaster drop!
    for rx_c, ry_c, rz_c, s_r in ((-4.15, 0.15, 2.25, 31), (-4.25, 2.45, 2.35, 32), (-3.85, -0.85, 2.15, 33)):
        hb.rock("basalt_wet", rx_c, ry_c, rz_c, 0.78, 0.95, 0.85, seed=s_r)
        hb.rock("granite_moss", rx_c, ry_c, rz_c + 0.52, 0.58, 0.72, 0.38, seed=s_r + 10)

    # Right Raised Ferris Wheel Terrace (X in [+2.4, +6.65], Y in [-2.4, +4.0], Z = 1.56..2.38)
    hb.box("granite_plinth", 4.52, 0.80, 1.94, 4.25, 6.40, 0.82, bevel=0.03)
    hb.box("granite_paving", 4.52, 0.80, 2.36, 4.38, 6.52, 0.08, bevel=0.02)
    hb.balustrade((2.40, -2.42), (3.35, -2.42), Z_FERRIS, h=0.46)
    hb.balustrade((5.25, -2.42), (6.60, -2.42), Z_FERRIS, h=0.46)
    hb.balustrade((6.60, -2.42), (6.60,  3.95), Z_FERRIS, h=0.46)
    # Grand East Staircase ascending from Courtyard (Z=1.56) to Ferris Terrace (Z=2.38)!
    hb.staircase(4.25, -3.55, Z_COURT, 4.25, -2.42, Z_FERRIS, width=1.65, steps=6)

    # Central Vaulted Stone Grotto Archway in the Castle Terrace Retaining Wall (cx=-0.55, cy=-0.72)!
    vx_g, vy_g = -0.55, -0.72
    hb.box("granite_carved", vx_g, vy_g, 2.30, 1.95, 0.36, 1.48, bevel=0.018)
    hb.box("void_dark",      vx_g, vy_g + 0.08, 2.18, 1.18, 0.42, 1.24, bevel=0.0)
    for k in range(9):
        a = math.pi * (k + 0.5) / 9.0
        ax = vx_g + math.cos(a) * 0.64
        az = 2.24 + math.sin(a) * 0.54
        hb.box("granite_carved", ax, vy_g - 0.14, az, 0.16, 0.24, 0.17, rot=(0, a - math.pi * 0.5, 0), bevel=0.010)
    hb.wall_sconce(vx_g - 0.85, vy_g - 0.18, 2.38, out_vec=(0, -1))
    hb.wall_sconce(vx_g + 0.85, vy_g - 0.18, 2.38, out_vec=(0, -1))

    # TWIN SYMMETRICAL GRAND STONE STAIRCASES ascending from Courtyard (Z=1.56) to Castle Terrace (Z=3.05)!
    hb.staircase(-2.35, -2.35, Z_COURT, -2.35, -0.72, Z_CASTLE, width=1.35, steps=9)
    hb.staircase( 1.25, -2.35, Z_COURT,  1.25, -0.72, Z_CASTLE, width=1.35, steps=9)
    # Upper terrace front balustrade spanning over the grotto archway between the twin stairs!
    hb.balustrade((-1.52, -0.70), (0.42, -0.70), Z_CASTLE, h=0.48)
    hb.balustrade((-3.95, -0.70), (-3.15, -0.70), Z_CASTLE, h=0.48)

    # =========================================================================
    # C. BREAKOUT 02 + CLOSE-UP: 5-HEADED BRONZE HYDRA FOUNTAIN & COURTYARD!
    #    Center at (cx = +0.55, cy = -3.85, Z = 1.56)
    # =========================================================================
    fx, fy, fz = 0.55, -3.85, Z_COURT
    # Concentric inlaid stone plaza ring & outer recessed circular drainage gutter
    hb.cyl("granite_carved", fx, fy, fz + 0.025, 2.38, 2.32, 0.05, segs=36)
    hb.cyl("granite_paving", fx, fy, fz + 0.035, 2.08, 2.05, 0.05, segs=36)
    hb.cyl("basalt_wet",     fx, fy, fz + 0.038, 1.78, 1.78, 0.04, segs=36)  # dark drainage channel
    # Sculpted circular molded fountain basin wall (R_outer = 1.54, R_inner = 1.26, Z = 1.56..2.06)
    n_seg = 28
    for i in range(n_seg):
        a = 2 * math.pi * i / n_seg
        bx_f = fx + math.cos(a) * 1.40
        by_f = fy + math.sin(a) * 1.40
        hb.box("granite_plinth", bx_f, by_f, fz + 0.24, 0.26, 0.34, 0.44, rot=(0, 0, a), bevel=0.016)
        hb.box("granite_carved", bx_f, by_f, fz + 0.48, 0.34, 0.36, 0.11, rot=(0, 0, a), bevel=0.016)
    # Turquoise-teal fountain pool water disk
    hb.cyl("cove_water", fx, fy, fz + 0.36, 1.28, 1.28, 0.06, segs=32)

    # 4 Voxel-Sculpted Carved Stone Gargoyle / Sea-Demon Mask Water Spouts at N/S/E/W rim!
    gargoyle_spouts = []
    for k in range(4):
        a = k * math.pi * 0.5 - math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        gx_s, gy_s = fx + ca * 1.54, fy + sa * 1.54
        sculpt_gargoyle_spout(hb, gx_s, gy_s, fz + 0.28, yaw=a, scale=1.0)
        gargoyle_spouts.append(([round(gx_s + ca * 0.26, 4), round(gy_s + sa * 0.26, 4), round(fz + 0.29, 4)],
                                [round(ca, 4), round(sa, 4), -0.35]))

    # HERO SCULPTURE: VOXEL-SCULPTED 5-HEADED PATINATED BRONZE SEA-HYDRA (ZERO BALL SEAMS!)
    hb.cyl("basalt_wet", fx, fy, fz + 0.26, 0.72, 0.62, 0.48, segs=16)
    hydra_jets = sculpt_5headed_hydra(hb, fx, fy, fz)

    # Courtyard Victorian park benches, warm glowing street lamps & slender Mediterranean cypresses
    hb.park_bench(-1.95, -4.95, Z_COURT, yaw= 0.75)
    hb.park_bench( 3.15, -4.85, Z_COURT, yaw=-0.75)
    hb.park_bench(-1.15, -1.65, Z_COURT, yaw= 0.0)
    hb.park_bench( 2.35, -1.65, Z_COURT, yaw= 0.0)
    for lx_p, ly_p, lz_p in (
        (-1.45, -5.85, Z_COURT), ( 0.85, -6.05, Z_COURT), ( 3.75, -5.85, Z_COURT),
        (-1.38, -2.55, Z_COURT), ( 2.45, -2.55, Z_COURT), ( 5.75, -4.25, Z_COURT),
        ( 2.85, -2.15, Z_FERRIS), ( 6.25, -2.15, Z_FERRIS), ( 6.25,  3.55, Z_FERRIS),
        (-3.55, -0.45, Z_CASTLE), ( 1.45, -0.45, Z_CASTLE),
    ):
        hb.park_lantern(lx_p, ly_p, lz_p)
    for cx_t, cy_t, cz_t, ht_t, sd_t in (
        (-1.15, -6.05, Z_COURT,  2.55, 41), ( 5.65, -5.55, Z_COURT,  2.45, 42),
        (-3.45, -1.25, Z_COURT,  2.85, 43), ( 2.55, -1.15, Z_COURT,  2.55, 44),
        (-3.55,  0.45, Z_CASTLE, 2.35, 45), (-3.55,  3.45, Z_CASTLE, 2.65, 46),
        ( 1.45,  3.75, Z_CASTLE, 2.55, 47), ( 5.95,  3.65, Z_FERRIS, 2.45, 48),
    ):
        hb.cypress_tree(cx_t, cy_t, cz_t, h=ht_t, r=0.38, seed=sd_t)

    # =========================================================================
    # D. BREAKOUT 01: VICTORIAN-GOTHIC COASTAL PLEASURE CASTLE (base Z=3.05, spire to Z=10.7!)
    #    Centered at (-1.05, +1.85), X in [-3.45, +1.35], Y in [+0.20, +4.15]
    # =========================================================================
    cx_c, cy_c, cz_c = -1.05, 2.05, Z_CASTLE

    # Main Great Keep Hall & Cross-Gabled Wing Halls
    hb.box("granite_plinth", cx_c,        cy_c,        cz_c + 1.58, 3.65, 2.55, 3.16, bevel=0.03)
    hb.box("granite_carved", cx_c,        cy_c,        cz_c + 3.18, 3.85, 2.75, 0.16, bevel=0.02)
    hb.gable_roof("verdigris_copper", cx_c, cy_c,      cz_c + 3.24, 3.95, 2.85, 1.95, along_x=True)

    # Projecting Front Central Gabled Hall Wing (over the Grand Portal!)
    hb.box("granite_plinth", cx_c + 0.35, cy_c - 1.15, cz_c + 1.42, 2.15, 1.45, 2.84, bevel=0.025)
    hb.box("granite_carved", cx_c + 0.35, cy_c - 1.15, cz_c + 2.86, 2.30, 1.60, 0.14, bevel=0.02)
    hb.gable_roof("verdigris_copper", cx_c + 0.35, cy_c - 1.15, cz_c + 2.92, 2.38, 1.70, 1.55, along_x=False)

    # Crenellated curtain walls & battlements framing castle flanks
    for sgn_x in (-1.0, 1.0):
        for bi in range(5):
            hb.box("granite_carved", cx_c + sgn_x * 1.92, cy_c - 1.05 + bi * 0.52, cz_c + 3.34, 0.24, 0.30, 0.24, bevel=0.012)

    # BREAKOUT 01 HERO: GRAND ARCHED ENTRYWAY & SEA-SERPENT / TENTACLE-SCROLL PORTAL!
    px, py = cx_c + 0.35, cy_c - 1.88
    # Flanking twin round portal gate towers with crenellated corbels!
    for sgn in (-1.0, 1.0):
        hb.cyl("granite_plinth", px + sgn * 1.06, py + 0.08, cz_c + 1.45, 0.44, 0.40, 2.90, segs=14)
        hb.lathe("granite_carved", px + sgn * 1.06, py + 0.08, cz_c + 2.82, [(0.40, 0.0), (0.50, 0.14), (0.52, 0.26)], segs=14)
        hb.wall_sconce(px + sgn * 0.72, py - 0.14, cz_c + 1.05, out_vec=(0, -1))
    # Deep OPEN recessed Gothic archway: flanking jamb piers + top lintel ABOVE arch (NOT blocking opening!)
    hb.box("granite_carved", px - 0.68, py, cz_c + 1.05, 0.28, 0.38, 2.10, bevel=0.018)
    hb.box("granite_carved", px + 0.68, py, cz_c + 1.05, 0.28, 0.38, 2.10, bevel=0.018)
    hb.box("granite_carved", px, py, cz_c + 1.94, 1.62, 0.38, 0.38, bevel=0.018)
    hb.box("void_dark",      px, py - 0.08, cz_c + 0.88, 1.12, 0.22, 1.72, bevel=0.0)
    hb.box("teak_dark",      px, py - 0.02, cz_c + 0.84, 1.02, 0.08, 1.62, bevel=0.008)
    for bi in range(6):
        hb.cyl("iron_forged", px - 0.45 + bi * 0.18, py - 0.19, cz_c + 1.38, 0.016, 0.016, 0.72, segs=5)
    for bz in (cz_c + 1.12, cz_c + 1.34, cz_c + 1.56):
        hb.box("iron_forged", px, py - 0.19, bz, 1.04, 0.025, 0.028, bevel=0.003)
    # Radiating Gothic stone arch voussoirs
    for k in range(11):
        a = math.pi * (k + 0.5) / 11.0
        hb.box("granite_carved", px + math.cos(a) * 0.64, py - 0.16, cz_c + 1.18 + math.sin(a) * 0.58,
               0.14, 0.20, 0.16, rot=(0, a - math.pi * 0.5, 0), bevel=0.010)
    # SCULPTED BAROQUE SEA-SERPENT / TENTACLE-SCROLL STONE PORTAL CREST (Breakout 01!)
    for sgn in (-1.0, 1.0):
        scroll = [
            (px, py - 0.22, cz_c + 2.08),
            (px + sgn * 0.28, py - 0.25, cz_c + 2.18),
            (px + sgn * 0.62, py - 0.24, cz_c + 1.98),
            (px + sgn * 0.78, py - 0.22, cz_c + 1.72),
            (px + sgn * 0.64, py - 0.24, cz_c + 1.58),
        ]
        hb.tube("granite_carved", scroll, radius=lambda t: 0.092 * (1.0 - 0.42 * t), segs=8)
        coil_lo = [
            (px + sgn * 0.20, py - 0.24, cz_c + 1.96),
            (px + sgn * 0.46, py - 0.26, cz_c + 1.84),
            (px + sgn * 0.52, py - 0.25, cz_c + 1.66),
        ]
        hb.tube("granite_carved", coil_lo, radius=lambda t: 0.058 * (1.0 - 0.35 * t), segs=7)
    hb.sphere("granite_carved", px, py - 0.25, cz_c + 2.04, 0.16, sx=1.1, sy=0.72, sz=1.15)

    # Glowing Gothic Lancet Windows across castle front, gable & flanks!
    hb.gothic_window(px - 0.32, py - 0.06, cz_c + 2.82, w=0.30, h=0.78, yaw=0.0)
    hb.gothic_window(px + 0.32, py - 0.06, cz_c + 2.82, w=0.30, h=0.78, yaw=0.0)
    hb.gothic_window(px,        py - 0.06, cz_c + 3.68, w=0.28, h=0.64, yaw=0.0)
    hb.gothic_window(cx_c - 1.18, cy_c - 1.28, cz_c + 1.95, w=0.34, h=0.88, yaw=0.0)
    hb.gothic_window(cx_c - 1.18, cy_c - 1.28, cz_c + 0.92, w=0.30, h=0.74, yaw=0.0)
    hb.gothic_window(cx_c + 1.82, cy_c - 0.45, cz_c + 1.92, w=0.32, h=0.84, yaw=math.pi * 0.5)
    hb.gothic_window(cx_c + 1.82, cy_c + 0.55, cz_c + 1.92, w=0.32, h=0.84, yaw=math.pi * 0.5)

    # Ornate Varnished-Teak West Wing Balcony Loggia (visible on left side of castle in concept!)
    bx_w, by_w, bz_w = cx_c - 2.15, cy_c - 0.25, cz_c + 1.48
    hb.box("teak_dark",      bx_w, by_w, bz_w,        0.78, 1.72, 0.14, bevel=0.012)
    hb.box("varnished_teak", bx_w - 0.32, by_w, bz_w + 0.42, 0.10, 1.70, 0.08, bevel=0.010)
    for ki in range(4):
        ky = by_w - 0.72 + ki * 0.48
        hb.cyl("varnished_teak", bx_w - 0.32, ky, bz_w + 0.65, 0.048, 0.044, 1.26, segs=8)
        hb.strut("teak_dark", (bx_w + 0.22, ky, bz_w - 0.48), (bx_w - 0.32, ky, bz_w - 0.04), radius=0.045)
    hb.gable_roof("verdigris_copper", bx_w - 0.04, by_w, bz_w + 1.26, 0.92, 1.84, 0.52, along_x=False)
    hb.gothic_window(cx_c - 1.82, by_w - 0.32, bz_w + 0.62, w=0.32, h=0.86, yaw=-math.pi * 0.5)
    hb.gothic_window(cx_c - 1.82, by_w + 0.36, bz_w + 0.62, w=0.32, h=0.86, yaw=-math.pi * 0.5)

    # 7 MULTI-HEIGHT GOTHIC CYLINDRICAL TURRETS WITH VERDIGRIS SPIRES & PENNANTS!
    # Main Grand Keep Belfry Tower (tallest peak Z = 10.65!)
    hb.gothic_turret(cx_c + 1.55, cy_c + 1.05, cz_c, cz_c + 4.95, cz_c + 7.55, r=0.84, pennant=True, dormer=True)
    # Front-Left & Front-Right Portal Flanking Turrets
    hb.gothic_turret(cx_c - 1.72, cy_c - 1.18, cz_c, cz_c + 3.45, cz_c + 5.35, r=0.52, pennant=True)
    hb.gothic_turret(cx_c + 1.58, cy_c - 1.15, cz_c, cz_c + 2.85, cz_c + 4.45, r=0.46, pennant=False)
    # Rear-Left Tall Corner Turret
    hb.gothic_turret(cx_c - 1.78, cy_c + 1.18, cz_c, cz_c + 3.85, cz_c + 5.95, r=0.58, pennant=True)
    # Mid-West & Far-East Accent Spire Turrets
    hb.gothic_turret(cx_c - 2.48, cy_c + 0.85, cz_c, cz_c + 2.45, cz_c + 3.95, r=0.42, pennant=False)
    hb.gothic_turret(cx_c + 2.15, cy_c + 0.15, cz_c, cz_c + 2.75, cz_c + 4.35, r=0.44, pennant=True)
    # Central roof ridge lantern spirelet
    hb.gothic_turret(cx_c - 0.18, cy_c + 0.05, cz_c + 4.55, cz_c + 5.45, cz_c + 6.95, r=0.32, pennant=True)

    # =========================================================================
    # E. BREAKOUT 03 LEFT: WOODEN LATTICE TRESTLE ROLLER COASTER (TRACK + TRESTLES!)
    # =========================================================================
    track_pts = catmull_rom_closed(COASTER_LOOP_CTRL, samples_per_seg=11)  # 165 smooth points!
    n_t = len(track_pts)
    left_rail, right_rail = [], []
    left_beam, right_beam = [], []
    left_hand, right_hand = [], []
    gauge = 0.25

    def terrain_floor_z(x, y):
        if -4.05 <= x <= 1.85 and -0.75 <= y <= 4.45:
            return Z_CASTLE
        if 2.35 <= x <= 6.65 and -2.45 <= y <= 4.05:
            return Z_FERRIS
        return Z_COURT

    for i in range(n_t):
        p = track_pts[i]
        tang = (track_pts[(i + 1) % n_t] - track_pts[(i - 1) % n_t]).normalized()
        side = tang.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
        up = side.cross(tang).normalized()
        left_rail.append(p - side * gauge + up * 0.08)
        right_rail.append(p + side * gauge + up * 0.08)
        left_beam.append(p - side * (gauge + 0.06) - up * 0.05)
        right_beam.append(p + side * (gauge + 0.06) - up * 0.05)
        left_hand.append(p - side * (gauge + 0.20) + up * 0.34)
        right_hand.append(p + side * (gauge + 0.20) + up * 0.34)

    # Dual steel running rails, laminated wooden spine beams & safety catwalk handrails!
    hb.tube("steel_rail",     left_rail,  radius=0.032, segs=6, closed=True)
    hb.tube("steel_rail",     right_rail, radius=0.032, segs=6, closed=True)
    hb.tube("varnished_teak", left_beam,  radius=0.058, segs=6, closed=True)
    hb.tube("varnished_teak", right_beam, radius=0.058, segs=6, closed=True)
    hb.tube("teak_dark",      left_hand,  radius=0.022, segs=5, closed=True)
    hb.tube("teak_dark",      right_hand, radius=0.022, segs=5, closed=True)

    # 165 Timber Cross-Ties + Safety Handrail Posts!
    for i in range(n_t):
        p = track_pts[i]
        tang = (track_pts[(i + 1) % n_t] - track_pts[(i - 1) % n_t]).normalized()
        side = tang.cross(Vector((0, 0, 1))).normalized()
        yaw = math.atan2(tang.y, tang.x)
        pitch = -math.asin(max(-0.98, min(0.98, tang.z)))
        hb.box("varnished_teak", p.x, p.y, p.z, 0.095, gauge * 2.0 + 0.42, 0.055, rot=(0, pitch, yaw), bevel=0.008)
        if i % 3 == 0:
            for sgn in (-1.0, 1.0):
                sp = p + side * (sgn * (gauge + 0.20))
                hb.strut("teak_dark", sp, sp + Vector((0, 0, 0.34)), radius=0.018, segs=5)

    # 41 Grounded Multi-Tier X-Braced Wooden Lattice Trestle Bents (exact Breakout 03 look!)
    bent_indices = list(range(0, n_t, 4))
    prev_legs = None
    for idx_b, i in enumerate(bent_indices):
        p = track_pts[i]
        tang = (track_pts[(i + 1) % n_t] - track_pts[(i - 1) % n_t]).normalized()
        side = tang.cross(Vector((0, 0, 1))).normalized()
        z_fl = terrain_floor_z(p.x, p.y)
        h_bent = p.z - z_fl
        if h_bent < 0.35:
            prev_legs = None
            continue
        top_w = gauge + 0.14
        bot_w = top_w + min(0.55, h_bent * 0.12)
        tl = Vector((p.x - side.x * top_w, p.y - side.y * top_w, p.z - 0.05))
        tr = Vector((p.x + side.x * top_w, p.y + side.y * top_w, p.z - 0.05))
        bl = Vector((p.x - side.x * bot_w, p.y - side.y * bot_w, z_fl - 0.04))
        br = Vector((p.x + side.x * bot_w, p.y + side.y * bot_w, z_fl - 0.04))
        # Twin battered wooden trestle legs + concrete/granite footings
        hb.strut("varnished_teak", bl, tl, radius=0.048, segs=6)
        hb.strut("varnished_teak", br, tr, radius=0.048, segs=6)
        hb.box("granite_carved", bl.x, bl.y, z_fl + 0.06, 0.22, 0.22, 0.16, bevel=0.012)
        hb.box("granite_carved", br.x, br.y, z_fl + 0.06, 0.22, 0.22, 0.16, bevel=0.012)
        # Horizontal ledgers & diagonal X-bracing between legs
        tiers = max(1, int(h_bent / 1.10))
        for ti in range(tiers):
            f0 = ti / tiers
            f1 = (ti + 1) / tiers
            l0, r0 = bl.lerp(tl, f0), br.lerp(tr, f0)
            l1, r1 = bl.lerp(tl, f1), br.lerp(tr, f1)
            hb.strut("teak_dark", l1, r1, radius=0.030, segs=5)
            hb.strut("teak_dark", l0, r1, radius=0.024, segs=5)
            hb.strut("teak_dark", r0, l1, radius=0.024, segs=5)
        # Longitudinal X-bracing connecting to previous bent!
        if prev_legs is not None:
            ptl, ptr, pbl, pbr = prev_legs
            if (tl - ptl).length < 2.2:
                for (a0, a1, b0, b1) in ((pbl, ptl, bl, tl), (pbr, ptr, br, tr)):
                    m_a = a0.lerp(a1, 0.55)
                    m_b = b0.lerp(b1, 0.55)
                    hb.strut("teak_dark", m_a, m_b, radius=0.026, segs=5)
                    hb.strut("teak_dark", a0.lerp(a1, 0.15), b0.lerp(b1, 0.85), radius=0.020, segs=4)
                    hb.strut("teak_dark", a0.lerp(a1, 0.85), b0.lerp(b1, 0.15), radius=0.020, segs=4)
        prev_legs = (tl, tr, bl, br)

    # =========================================================================
    # F. BREAKOUT 03 RIGHT: FERRIS WHEEL STATIC A-FRAME SUPPORT TOWERS & BOARDING DECK!
    # =========================================================================
    fx_w, fy_w, fz_w = FERRIS_CENTER
    f_rm = Euler((0, 0, FERRIS_YAW), 'XYZ').to_matrix()
    def fw_pt(lx, ly, lz):
        v = f_rm @ Vector((lx, ly, lz))
        return Vector((fx_w + v.x, fy_w + v.y, fz_w + v.z))

    # Raised timber boarding platform beneath the wheel
    bp_c = fw_pt(0.0, 0.0, -(fz_w - Z_FERRIS) + 0.18)
    hb.box("varnished_teak", bp_c.x, bp_c.y, Z_FERRIS + 0.16, 2.85, 2.25, 0.28, rot=(0, 0, FERRIS_YAW), bevel=0.016)
    # Heavy Riveted Forged-Iron Twin A-Frame Support Legs + Cross Struts + Axle Bearings!
    for sy_a in (-0.62, 0.62):
        hub_p = fw_pt(0.0, sy_a, 0.0)
        leg_f = fw_pt(-1.55, sy_a * 1.48, -(fz_w - Z_FERRIS))
        leg_b = fw_pt( 1.55, sy_a * 1.48, -(fz_w - Z_FERRIS))
        hb.strut("iron_forged", leg_f, hub_p, radius=0.115, segs=8)
        hb.strut("iron_forged", leg_b, hub_p, radius=0.115, segs=8)
        # Concrete/Granite anchor pedestals
        hb.box("granite_carved", leg_f.x, leg_f.y, Z_FERRIS + 0.18, 0.56, 0.56, 0.36, rot=(0, 0, FERRIS_YAW), bevel=0.018)
        hb.box("granite_carved", leg_b.x, leg_b.y, Z_FERRIS + 0.18, 0.56, 0.56, 0.36, rot=(0, 0, FERRIS_YAW), bevel=0.018)
        # Mid-height horizontal & X-bracing inside each A-frame
        for frac in (0.35, 0.65):
            hb.strut("iron_forged", leg_f.lerp(hub_p, frac), leg_b.lerp(hub_p, frac), radius=0.055, segs=6)
        hb.strut("iron_forged", leg_f.lerp(hub_p, 0.35), leg_b.lerp(hub_p, 0.65), radius=0.036, segs=5)
        hb.strut("iron_forged", leg_b.lerp(hub_p, 0.35), leg_f.lerp(hub_p, 0.65), radius=0.036, segs=5)
        # Brass pillow-block axle journal bearing
        hb.cyl("brass_aged", hub_p.x, hub_p.y, hub_p.z, 0.24, 0.24, 0.24, segs=12, rot=(math.pi * 0.5, 0, FERRIS_YAW))
    # Main steel axle shaft bridging both A-frame bearings
    hb.strut("iron_forged", fw_pt(0.0, -0.78, 0.0), fw_pt(0.0, 0.78, 0.0), radius=0.125, segs=12)

    # Materialize Static Base Mesh FIRST so BVHTree weathering snaps directly to it!
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    static_mesh = bpy.data.meshes.new("Neverland_Static_Mesh")
    hb.bm.to_mesh(static_mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        static_mesh.materials.append(mats[mk])
    static_obj = bpy.data.objects.new("Neverland_Static", static_mesh)
    bpy.context.collection.objects.link(static_obj)

    # =========================================================================
    # G. UNIFIED WEATHERING: 3D CREEPING IVY VINES, STONE CRACKS, MOSS & FERNS!
    # =========================================================================
    dec = WeatheringDecorator(static_obj, mats)
    vines = [
        # Sea-wall draping coastal ivy vines
        ([(-6.75, -5.85, 0.35), (-6.75, -4.15, 0.92), (-6.70, -2.55, 1.56)], (-1, 0, 0.25), 1.35, 701),
        ([(-6.75,  0.25, 0.35), (-6.75,  2.15, 1.05), (-6.68,  3.85, 1.56)], (-1, 0, 0.25), 1.35, 702),
        ([(-5.25, -6.75, 0.35), (-3.55, -6.75, 0.95), (-1.95, -6.68, 1.56)], ( 0,-1, 0.25), 1.35, 703),
        ([( 4.65, -6.75, 0.35), ( 5.75, -6.75, 1.02), ( 6.45, -6.55, 1.58)], ( 0,-1, 0.25), 1.35, 704),
        ([( 6.75, -4.85, 0.35), ( 6.75, -2.65, 1.05), ( 6.68, -0.85, 2.25)], ( 1, 0, 0.25), 1.35, 705),
        # Gatehouse stone piers draping ivy
        ([( 1.25, -6.75, 1.58), ( 1.22, -6.82, 2.38), ( 1.35, -6.82, 3.12)], ( 0,-1, 0.2),  1.15, 706),
        ([( 3.45, -6.75, 1.58), ( 3.48, -6.82, 2.32), ( 3.35, -6.82, 3.05)], ( 0,-1, 0.2),  1.15, 707),
        # Grotto archway & castle retaining wall creeping ivy
        ([(-1.35, -0.78, 1.58), (-1.28, -0.80, 2.35), (-0.85, -0.78, 2.96)], ( 0,-1, 0.2),  1.18, 708),
        ([( 0.28, -0.78, 1.58), ( 0.22, -0.80, 2.38), (-0.15, -0.78, 2.98)], ( 0,-1, 0.2),  1.18, 709),
        # Castle front corner turret & keep creeping ivy!
        ([(-2.82,  0.82, 3.08), (-2.84,  0.80, 4.35), (-2.72,  0.86, 5.55)], (-0.7,-0.7, 0.2), 1.12, 710),
        ([( 0.55,  0.85, 3.08), ( 0.58,  0.88, 4.25), ( 0.48,  0.96, 5.25)], ( 0.7,-0.7, 0.2), 1.10, 711),
    ]
    for pts_v, nh, sc_v, sd_v in vines:
        dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)
    for pa_c, pb_c, nh_c, w_c, sd_c in (
        ((-6.74, -4.85, 1.38), (-6.74, -3.55, 0.55), (-1, 0, 0), 0.026, 721),
        ((-3.95, -6.74, 1.38), (-2.45, -6.74, 0.52), ( 0,-1, 0), 0.026, 722),
        (( 4.85, -6.74, 1.35), ( 6.15, -6.74, 0.55), ( 0,-1, 0), 0.026, 723),
        ((-1.42, -0.75, 2.85), (-1.18, -0.75, 1.85), ( 0,-1, 0), 0.022, 724),
        (( 3.45, -2.42, 2.25), ( 4.65, -2.42, 1.72), ( 0,-1, 0), 0.022, 725),
    ):
        dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
    for mp_pt, mr, mnh, msd in (
        ((-6.25, -6.25, 1.56), 0.22, (0, 0, 1), 731), (( 6.25, -6.25, 1.56), 0.22, (0, 0, 1), 732),
        ((-3.55, -0.55, 3.05), 0.20, (0, 0, 1), 733), (( 2.65, -2.15, 2.38), 0.20, (0, 0, 1), 734),
        (( 6.25,  3.65, 2.38), 0.22, (0, 0, 1), 735),
    ):
        dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
    for fx_f, fy_f, fz_f, fsc in (
        (-6.55, -6.55, 1.56, 1.35), (6.55, -6.55, 1.56, 1.35), (-3.85, -0.62, 3.05, 1.20),
        ( 1.55, -0.62, 3.05, 1.15), (2.55, -2.35, 2.38, 1.15), (6.45, -2.35, 2.38, 1.25),
    ):
        dec.fern_tuft(fx_f, fy_f, cz=fz_f, scale=fsc, seed=int(abs(fx_f * 13 + fy_f * 7)) + 1)
    dec.commit()

    # =========================================================================
    # H. ANIMATED SUB-ACTOR #1: FERRIS WHEEL SPOKED ROTOR (centered at local 0,0,0!)
    #    Plane of wheel is Local X-Z, axle along Local Y!
    # =========================================================================
    wh = HeroBuilder(mats)
    R_out = FERRIS_RADIUS
    R_in  = FERRIS_RADIUS - 0.44
    n_rim = 42
    for sy_r in (-0.36, 0.36):
        pts_o = [(math.cos(2 * math.pi * i / n_rim) * R_out, sy_r, math.sin(2 * math.pi * i / n_rim) * R_out) for i in range(n_rim)]
        pts_i = [(math.cos(2 * math.pi * i / n_rim) * R_in,  sy_r, math.sin(2 * math.pi * i / n_rim) * R_in)  for i in range(n_rim)]
        wh.tube("iron_forged", pts_o, radius=0.056, segs=7, closed=True)
        wh.tube("iron_forged", pts_i, radius=0.044, segs=6, closed=True)
        # Decorative brass inner filigree ring
        pts_m = [(math.cos(2 * math.pi * i / n_rim) * (R_in * 0.56), sy_r * 0.86, math.sin(2 * math.pi * i / n_rim) * (R_in * 0.56)) for i in range(n_rim)]
        wh.tube("brass_aged", pts_m, radius=0.026, segs=6, closed=True)
    # 14 Twin Tension Spokes + Perimeter Rim Truss + Gondola Cross-Axle Pins!
    for gi in range(FERRIS_GONDOLAS):
        a0 = 2 * math.pi * gi / FERRIS_GONDOLAS
        a1 = 2 * math.pi * (gi + 0.5) / FERRIS_GONDOLAS
        co, so = math.cos(a0), math.sin(a0)
        cm, sm = math.cos(a1), math.sin(a1)
        for sy_r in (-0.36, 0.36):
            wh.strut("iron_forged", (0, sy_r * 0.72, 0), (co * R_out, sy_r, so * R_out), radius=0.032, segs=5)
            # Truss diagonals between inner & outer rims
            wh.strut("iron_forged", (co * R_in, sy_r, so * R_in), (cm * R_out, sy_r, sm * R_out), radius=0.022, segs=5)
            wh.strut("iron_forged", (cm * R_out, sy_r, sm * R_out), (math.cos(2 * math.pi * (gi + 1) / FERRIS_GONDOLAS) * R_in, sy_r, math.sin(2 * math.pi * (gi + 1) / FERRIS_GONDOLAS) * R_in), radius=0.022, segs=5)
        # Cross-pin holding each hanging gondola at outer rim
        wh.strut("brass_aged", (co * R_out, -0.38, so * R_out), (co * R_out, 0.38, so * R_out), radius=0.034, segs=6)
        wh.strut("iron_forged", (co * R_in, -0.36, so * R_in), (co * R_in, 0.36, so * R_in), radius=0.026, segs=5)
    # Ornate gilded brass hub medallion
    wh.cyl("brass_aged",   0, 0, 0, 0.44, 0.44, 0.84, segs=16, rot=(math.pi * 0.5, 0, 0))
    wh.cyl("brass_bright", 0, 0, 0, 0.28, 0.28, 0.94, segs=12, rot=(math.pi * 0.5, 0, 0))

    bmesh.ops.recalc_face_normals(wh.bm, faces=wh.bm.faces[:])
    wheel_mesh = bpy.data.meshes.new("Neverland_Wheel_Mesh")
    wh.bm.to_mesh(wheel_mesh)
    wh.bm.free()
    for mk in wh.mat_list:
        wheel_mesh.materials.append(mats[mk])
    wheel_obj = bpy.data.objects.new("Neverland_Wheel", wheel_mesh)
    bpy.context.collection.objects.link(wheel_obj)

    # =========================================================================
    # I. ANIMATED SUB-ACTOR #2: VICTORIAN TEAK & BRASS GONDOLA (pivot yoke at 0,0,0!)
    # =========================================================================
    gd = HeroBuilder(mats)
    # Hanger yoke descending from (0,0,0) pin to gondola roof at Z = -0.26
    gd.cyl("brass_aged", 0, 0, 0, 0.055, 0.055, 0.14, segs=8, rot=(math.pi * 0.5, 0, 0))
    gd.strut("iron_forged", (0, -0.14, 0), (0, -0.18, -0.26), radius=0.024, segs=5)
    gd.strut("iron_forged", (0,  0.14, 0), (0,  0.18, -0.26), radius=0.024, segs=5)
    # Faceted octagonal Victorian teak observation cabin with warm glowing lantern windows!
    gd.lathe("verdigris_copper", 0, 0, -0.36, [(0.36, 0.0), (0.28, 0.08), (0.14, 0.14)], segs=8)
    gd.cyl("brass_aged", 0, 0, -0.37, 0.36, 0.36, 0.04, segs=8)
    gd.cyl("lantern_glow", 0, 0, -0.56, 0.27, 0.29, 0.34, segs=8)
    # 8 corner teak mullions around glowing cabin windows
    for k in range(8):
        a = 2 * math.pi * k / 8.0 + math.pi / 8.0
        gd.cyl("varnished_teak", math.cos(a) * 0.30, math.sin(a) * 0.30, -0.56, 0.026, 0.026, 0.36, segs=5)
    # Lower paneled varnished-teak gondola hull + brass bottom trim!
    gd.lathe("varnished_teak", 0, 0, -0.96, [(0.16, 0.0), (0.29, 0.08), (0.33, 0.26), (0.31, 0.32)], segs=8)
    gd.cyl("brass_bright", 0, 0, -0.71, 0.335, 0.335, 0.035, segs=8)

    bmesh.ops.recalc_face_normals(gd.bm, faces=gd.bm.faces[:])
    gondola_mesh = bpy.data.meshes.new("Neverland_Gondola_Mesh")
    gd.bm.to_mesh(gondola_mesh)
    gd.bm.free()
    for mk in gd.mat_list:
        gondola_mesh.materials.append(mats[mk])
    gondola_obj = bpy.data.objects.new("Neverland_Gondola", gondola_mesh)
    bpy.context.collection.objects.link(gondola_obj)

    # =========================================================================
    # J. ANIMATED SUB-ACTOR #3: VINTAGE BURGUNDY & BRASS COASTER CAR (centered at 0,0,0, +Y = forward!)
    # =========================================================================
    cc = HeroBuilder(mats)
    # Undercarriage chassis + 4 flanged iron bogie wheels riding on gauge = 0.25 rails!
    cc.box("iron_forged", 0, 0, 0.07, 0.56, 0.68, 0.08, bevel=0.010)
    for wx in (-0.25, 0.25):
        for wy in (-0.24, 0.24):
            cc.cyl("brass_aged", wx, wy, 0.05, 0.075, 0.075, 0.05, segs=10, rot=(0, math.pi * 0.5, 0))
    # Sculpted curved Victorian burgundy & varnished teak carriage body with plush seat & brass safety lap-bar!
    cc.box("velvet_burgundy", 0, 0.0,  0.22, 0.62, 0.78, 0.24, bevel=0.024)
    cc.box("varnished_teak",  0, -0.26, 0.38, 0.60, 0.14, 0.26, bevel=0.018)  # high curved seatback
    cc.box("velvet_burgundy", 0,  0.34, 0.28, 0.58, 0.14, 0.26, bevel=0.020)  # ornate front cowl
    cc.box("brass_bright",   -0.31, 0.0, 0.35, 0.045, 0.78, 0.045, bevel=0.008)
    cc.box("brass_bright",    0.31, 0.0, 0.35, 0.045, 0.78, 0.045, bevel=0.008)
    cc.box("brass_bright",    0.0, 0.14, 0.34, 0.54, 0.04, 0.04, bevel=0.008)   # lap safety bar
    # Warm glowing brass locomotive headlamp on front nose!
    cc.cyl("brass_bright", 0, 0.42, 0.30, 0.078, 0.068, 0.08, segs=10, rot=(math.pi * 0.5, 0, 0))
    cc.sphere("lantern_glow", 0, 0.45, 0.30, 0.058, segs=8, rings=6)

    bmesh.ops.recalc_face_normals(cc.bm, faces=cc.bm.faces[:])
    car_mesh = bpy.data.meshes.new("Neverland_CoasterCar_Mesh")
    cc.bm.to_mesh(car_mesh)
    cc.bm.free()
    for mk in cc.mat_list:
        car_mesh.materials.append(mats[mk])
    car_obj = bpy.data.objects.new("Neverland_CoasterCar", car_mesh)
    bpy.context.collection.objects.link(car_obj)

    # =========================================================================
    # K. PREVIEW-ONLY WATER JETS (Targeted cleanly INSIDE circular fountain pool!)
    # =========================================================================
    wj = HeroBuilder(mats)
    for (orig, dvec) in hydra_jets:
        p0 = Vector(orig)
        # Aim cleanly toward pool water radius ~0.92m from fountain center (NEVER spilling outside rim!)
        rad_out = Vector((dvec[0], dvec[1], 0.0))
        rad_out = rad_out.normalized() if rad_out.length > 0.05 else Vector((0, -1, 0))
        p_land = Vector((fx + rad_out.x * 0.92, fy + rad_out.y * 0.92, fz + 0.38))
        arc = []
        for s in range(14):
            t = s / 13.0
            pt = p0.lerp(p_land, t)
            pt.z += math.sin(t * math.pi) * 0.34
            arc.append(pt)
        wj.tube("water_foam", arc, radius=lambda t: 0.016 + 0.018 * t, segs=6)
        wj.cyl("water_foam", p_land.x, p_land.y, fz + 0.39, 0.16, 0.07, 0.035, segs=10)
    for (orig, dvec) in gargoyle_spouts:
        p0 = Vector(orig)
        arc = [p0 + Vector((dvec[0] * 0.20 * (s / 8.0), dvec[1] * 0.20 * (s / 8.0), -0.28 * (s / 8.0) ** 2)) for s in range(9)]
        wj.tube("water_foam", arc, radius=0.016, segs=5)
    bmesh.ops.recalc_face_normals(wj.bm, faces=wj.bm.faces[:])
    jets_mesh = bpy.data.meshes.new("Neverland_PreviewJets_Mesh")
    wj.bm.to_mesh(jets_mesh)
    wj.bm.free()
    for mk in wj.mat_list:
        jets_mesh.materials.append(mats[mk])
    jets_obj = bpy.data.objects.new("Neverland_PreviewJets", jets_mesh)
    bpy.context.collection.objects.link(jets_obj)

    # Save exact animation metadata JSON (in Blender coordinates; Babylon converts (x, y, z) -> (x, z, y)!)
    anim_meta = {
        "ferris": {
            "center": list(FERRIS_CENTER),
            "yaw": FERRIS_YAW,
            "radius": FERRIS_RADIUS,
            "gondolas": FERRIS_GONDOLAS,
        },
        "coasterSpline": [[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in track_pts],
        "hydraJets": hydra_jets,
        "gargoyleSpouts": gargoyle_spouts,
        "fountainCenter": [fx, fy, fz + 0.38],
    }
    with open(os.path.join(BLENDER_DIR, "neverland_anim_meta.json"), "w", encoding="utf-8") as mf:
        json.dump(anim_meta, mf, separators=(',', ':'))

    return static_obj, wheel_obj, gondola_obj, car_obj, jets_obj, track_pts


# ---------------------------------------------------------------------------
# 5. Shared 4K Cycles Bake, Beauty Renders & Multi-Asset .babylon Export
# ---------------------------------------------------------------------------
def export_single_babylon(obj, filepath, mat_name, uid_base, tex_prefix):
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
            "name": mat_name, "id": mat_name, "uniqueId": uid_base,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.76, 0.74], "specular": [0.85, 0.85, 0.85], "emissive": [1, 1, 1],
            "specularPower": 40, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts(f"{tex_prefix}-albedo.webp"),
            "bumpTexture": ts(f"{tex_prefix}-normal.webp", 0.92),
            "specularTexture": ts(f"{tex_prefix}-spec.webp"),
            "emissiveTexture": ts(f"{tex_prefix}-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": mat_name + "_mesh", "id": mat_name + "_mesh", "uniqueId": uid_base + 1, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": mat_name, "materialUniqueId": uid_base,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    return len(pl) // 3, len(il) // 3


def bake_and_export_neverland(static_obj, wheel_obj, gondola_obj, car_obj, jets_obj, track_pts, mats, tex_size=4096):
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

    bake_objs = [static_obj, wheel_obj, gondola_obj, car_obj]
    # Park animated prototypes far away ONLY during AO bake so they don't shadow the static plaza!
    wheel_obj.location   = (25.0, 0.0, 0.0)
    gondola_obj.location = (35.0, 0.0, 0.0)
    car_obj.location     = (42.0, 0.0, 0.0)
    jets_obj.hide_render = True
    jets_obj.hide_viewport = True

    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in bake_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = static_obj
    ov = {"active_object": static_obj, "selected_objects": bake_objs, "edit_object": static_obj, "selected_editable_objects": bake_objs}
    if win:
        ov["window"] = win

    t0 = time.time()
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0014, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"[NEVERLAND v2] Multi-object 4K Smart UV unwrap done in {time.time() - t0:.2f}s "
          f"(static_polys={len(static_obj.data.polygons)}, wheel={len(wheel_obj.data.polygons)}, "
          f"gondola={len(gondola_obj.data.polygons)}, car={len(car_obj.data.polygons)})")

    ao_size = 1024
    it = bpy.data.images.new("Nev4KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Nev1KAO",  ao_size,  ao_size,  alpha=False, float_buffer=True)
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
        t1 = time.time()
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt, margin=6 if ti.size[0] >= 4096 else 3, use_clear=True)
        print(f"  Baked {bt} ({ti.size[0]}x{ti.size[1]}, {spp} spp) in {time.time() - t1:.1f}s")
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
        an.inputs['Distance'].default_value = 1.85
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

    # Upscale 1K AO smoothly to 4K (4x repeat + 3x3 box blur)
    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    up_fac = tex_size // ao_size
    aou = np.repeat(np.repeat(aos, up_fac, axis=0), up_fac, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]

    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.22 + 0.78 * np.power(aov, 1.42)), 0, 1), 1 / 2.05) * 0.89, 0, 0.89)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.75)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * mc_a) * (0.35 + 0.65 * aov), 0, 0.92)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.68, 0, 1), 1 / 2.2), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    def sw(arr, fn, q=90, half=False):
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
        print(f"  Saved {fn} ({w_s}x{h_s}): {os.path.getsize(op)} bytes")
        return op

    pa = sw(alb, "neverland-albedo.webp", 90, half=False)  # full 4K albedo!
    pn = sw(nrm, "neverland-normal.webp", 92, half=False)  # full 4K normal!
    ps = sw(spc, "neverland-spec.webp",   86, half=True)   # 2K specular (lean GPU memory!)
    pe = sw(emi, "neverland-emissive.webp", 86, half=True) # 2K emissive!
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    # Bind single shared baked 4K PBR material to ALL 4 hero meshes!
    bm_m = bpy.data.materials.new("Neverland_Baked_4K_PBR")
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
    b.inputs['Emission Strength'].default_value = 1.65
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(bm_m)

    # Reset animated prototypes cleanly to local (0,0,0) and EXPORT all 4 .babylon files!
    wheel_obj.location   = (0.0, 0.0, 0.0)
    gondola_obj.location = (0.0, 0.0, 0.0)
    car_obj.location     = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    vs, ts_n = export_single_babylon(static_obj,  os.path.join(MODELS_DIR, "neverland.babylon"),             "neverland_baked_hero", 6301, "neverland")
    vw, tw_n = export_single_babylon(wheel_obj,   os.path.join(MODELS_DIR, "neverland-wheel.babylon"),       "neverland_wheel_hero", 6311, "neverland")
    vg, tg_n = export_single_babylon(gondola_obj, os.path.join(MODELS_DIR, "neverland-gondola.babylon"),     "neverland_gondola_hero", 6321, "neverland")
    vc, tc_n = export_single_babylon(car_obj,     os.path.join(MODELS_DIR, "neverland-coaster-car.babylon"), "neverland_car_hero", 6331, "neverland")

    # =========================================================================
    # ASSEMBLE FULL LIVE SCENE FOR BEAUTY RENDERS, SHOP ICON & PDF REPORT!
    # =========================================================================
    col = bpy.context.collection
    jets_obj.hide_render = False
    jets_obj.hide_viewport = False
    # Place Ferris Wheel rotor at exact axle + spawn 14 upright gondolas around rim!
    wheel_obj.location = FERRIS_CENTER
    wheel_obj.rotation_euler = (0.0, 0.0, FERRIS_YAW)
    f_rm = Euler((0, 0, FERRIS_YAW), 'XYZ').to_matrix()
    gondola_obj.hide_render = True
    preview_dups = []
    for gi in range(FERRIS_GONDOLAS):
        a = 2 * math.pi * gi / FERRIS_GONDOLAS
        gp = Vector(FERRIS_CENTER) + f_rm @ Vector((math.cos(a) * FERRIS_RADIUS, 0.0, math.sin(a) * FERRIS_RADIUS))
        go = bpy.data.objects.new(f"PrevGondola_{gi}", gondola_obj.data)
        go.location = gp
        go.rotation_euler = (0.0, 0.0, FERRIS_YAW)
        col.objects.link(go)
        preview_dups.append(go)
    # Place 5-car vintage train on the front-left panoramic coaster drop for hero visibility!
    car_obj.hide_render = True
    n_t = len(track_pts)
    for ci in range(5):
        idx = (138 + ci * 2) % n_t
        p = track_pts[idx]
        nxt = track_pts[(idx + 1) % n_t]
        fwd = (nxt - p).normalized()
        yaw = math.atan2(fwd.y, fwd.x) - math.pi * 0.5
        pitch = math.asin(max(-0.95, min(0.95, fwd.z)))
        co_car = bpy.data.objects.new(f"PrevCar_{ci}", car_obj.data)
        co_car.location = p + Vector((0, 0, 0.05))
        co_car.rotation_euler = (pitch, 0.0, yaw)
        col.objects.link(co_car)
        preview_dups.append(co_car)

    # Studio Lighting & Cameras
    def add_l(nm_l, lt_l, e, c, l, rd, sz=10.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun",  'SUN',  3.5, (1.0, 0.92, 0.80), (14, -16, 18), (48, 12, 36))
    add_l("Fill", 'AREA', 900, (0.68, 0.82, 0.96), (-15, -10, 14), (58, 0, -64), 14.0)
    add_l("Rim",  'AREA', 700, (1.0, 0.84, 0.64), (8, 16, 13), (118, 0, 15), 12.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1)
        bg.inputs[1].default_value = 0.70

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 20.8
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 3.8))
    cp = ic + Vector((-16.0, -18.5, 12.2)).normalized() * 38.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-neverland.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 36
    co.location = Vector((-13.8, -16.8, 11.2))
    co.rotation_euler = (Vector((0.0, 0.0, 3.5)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "neverland_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 1: Full 5-Headed Bronze Hydra Fountain + Rim Gargoyles (unobstructed front-3/4 view!)
    cd.lens = 42
    co.location = Vector((-0.45, -8.35, 4.45))
    co.rotation_euler = (Vector((0.55, -3.85, 2.95)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "neverland_hydra_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 2: Gothic Castle & Sea-Serpent Portal!
    cd.lens = 42
    co.location = Vector((-4.8, -6.8, 6.8))
    co.rotation_euler = (Vector((-0.85, 1.45, 5.25)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "neverland_castle_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 3: Ferris Wheel & Timber Roller Coaster!
    co.location = Vector((0.2, -9.2, 6.4))
    co.rotation_euler = (Vector((3.9, 0.6, 5.6)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "neverland_ferris_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "neverland.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[NEVERLAND v2 4K COMPLETE in {time.time() - t_start:.1f}s] "
          f"static=({vs}v,{ts_n}t) wheel=({vw}v,{tw_n}t) gondola=({vg}v,{tg_n}t) car=({vc}v,{tc_n}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    static_obj, wheel_obj, gondola_obj, car_obj, jets_obj, track_pts = build_neverland_actors(mats)
    bake_and_export_neverland(static_obj, wheel_obj, gondola_obj, car_obj, jets_obj, track_pts, mats, tex_size=4096)


if __name__ == "__main__":
    main()
