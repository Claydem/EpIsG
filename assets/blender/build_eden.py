"""Megaproject #3: 'Биосфера «Эдем»' (eden, 6x6 tiles, v2 — Pure Neon AAA 4K Rebuild)
Open-Air Enchanted Winter Botanical Arboretum: Snow-Blanketed Tiered Granite Terraces,
Vaulted Stone Grottoes, Frosted Pines & Silver Birches, Classic Snowmen,
Carved Stone Bear Statue Fountain with Icy Pond, plus Live Animated Wildlife (Bears, Wolves, Hares, Bullfinches).
Exact 1:1 Sculptural Match to assets/concepts/eden-spec-v2.jpg!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure enchanting Winter Alpine Sanctuary!
Shared 4K Cycles PBR Atlas (eden-{albedo,normal,spec,emissive}.webp) driving:
  1. eden.babylon         (Static 6x6 Winter Arboretum: Terraces, Grottoes, Pines, Birches, Snowmen & Bear Fountain)
  + eden_anim_meta.json   (Exact patrol paths for Bears, Wolves, Hares, Bullfinches, Bear Fountain jets & Snow volume!)
  Note: Wildlife & falling snowflakes are rendered in Blender beauty shots/icons, while omitted from static
  eden.babylon so live articulated Babylon.js animals & falling snow run with ZERO frozen duplicates!
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix
from _organic_sculpt import (
    sculpt_organic_bear_mesh,
    sculpt_organic_bear_leg,
    sculpt_organic_wolf_mesh,
    sculpt_organic_wolf_leg,
    sculpt_organic_hare,
    sculpt_organic_bullfinch,
)

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Frosted Winter Granite, Crisp Snow, Birch & Wildlife)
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

    # Cool-weathered alpine winter granite, carved stone balustrades & carved bear statue stone
    for vname, c0, c1, c2, rough, b_str in (
        ("granite_cliff",  (0.115, 0.122, 0.130), (0.245, 0.254, 0.264), (0.395, 0.405, 0.415), 0.88, 0.60),
        ("granite_wall",   (0.148, 0.152, 0.155), (0.295, 0.298, 0.300), (0.455, 0.458, 0.455), 0.84, 0.48),
        ("granite_carved", (0.185, 0.190, 0.195), (0.355, 0.362, 0.368), (0.535, 0.542, 0.548), 0.78, 0.40),
        ("bear_statue",    (0.165, 0.158, 0.148), (0.335, 0.324, 0.305), (0.515, 0.502, 0.478), 0.72, 0.46),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 2.2, detail=9.0, rough=0.68, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 2.0
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.34, 0.34, 0.38)), (0.022, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.36
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.62
        links.new(rp.outputs['Color'], mca)
        links.new(cr.outputs['Color'], mcb)
        links.new(mco, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.018)

    # Crisp Sparkling Alpine Snow (bright cool-white with delicate ice-blue shadow variation!)
    m, nt, nodes, links, bsdf, tc = make_base("snow_crisp")
    ns1 = add_noise(nodes, links, tc.outputs['Object'], 1.6, detail=7.0, rough=0.58, dist=0.25)
    ns2 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=5.0, rough=0.72)
    ms, msf, msa, msb, mso = _make_mix(nodes, 'FLOAT')
    msf.default_value = 0.30
    links.new(ns1.outputs['Fac'], msa)
    links.new(ns2.outputs['Fac'], msb)
    sr = add_ramp(nodes, links, mso, [
        (0.15, (0.54, 0.62, 0.74)),
        (0.45, (0.76, 0.82, 0.90)),
        (0.80, (0.92, 0.95, 0.99)),
    ])
    links.new(sr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.42
    add_bump(nodes, links, mso, bsdf, strength=0.22, dist=0.012)

    # Icy Winter Pond Water & Translucent Hanging Icicles
    m, nt, nodes, links, bsdf, tc = make_base("icy_pond")
    nw = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=8.0, rough=0.60, dist=0.45)
    ir = add_ramp(nodes, links, nw.outputs['Fac'], [
        (0.18, (0.095, 0.215, 0.285)),
        (0.52, (0.210, 0.395, 0.485)),
        (0.84, (0.580, 0.740, 0.840)),
    ])
    links.new(ir.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.08
    bsdf.inputs['Emission Color'].default_value = (0.14, 0.28, 0.36, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.16
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.18, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("icicle_ice")
    bsdf.inputs['Base Color'].default_value = (0.70, 0.86, 0.96, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.10
    bsdf.inputs['Emission Color'].default_value = (0.45, 0.68, 0.82, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.28

    # Evergreen Spruce/Pine Foliage (deep frosty boreal pine green)
    m, nt, nodes, links, bsdf, tc = make_base("pine_foliage")
    npn = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.72)
    pr = add_ramp(nodes, links, npn.outputs['Fac'], [
        (0.18, (0.025, 0.068, 0.048)),
        (0.55, (0.056, 0.135, 0.088)),
        (0.85, (0.135, 0.235, 0.165)),
    ])
    links.new(pr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.80
    add_bump(nodes, links, npn.outputs['Fac'], bsdf, strength=0.45, dist=0.014)

    # White Silver Birch Bark with authentic horizontal dark lenticel bands!
    m, nt, nodes, links, bsdf, tc = make_base("birch_bark")
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.2, 1.2, 14.0)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nb_b = add_noise(nodes, links, mp.outputs['Vector'], 4.5, detail=7.0, rough=0.68, dist=0.25)
    br = add_ramp(nodes, links, nb_b.outputs['Fac'], [
        (0.28, (0.055, 0.052, 0.050)),
        (0.42, (0.580, 0.595, 0.610)),
        (0.75, (0.820, 0.835, 0.855)),
    ])
    links.new(br.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.72
    add_bump(nodes, links, nb_b.outputs['Fac'], bsdf, strength=0.35, dist=0.012)

    # Frosted Pine Bark & Bench Wood
    for wname, c0, c1, c2, rough in (
        ("pine_bark",      (0.055, 0.036, 0.024), (0.135, 0.088, 0.056), (0.225, 0.155, 0.105), 0.84),
        ("varnished_teak", (0.080, 0.044, 0.022), (0.185, 0.106, 0.052), (0.290, 0.170, 0.086), 0.54),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        nw_w = add_noise(nodes, links, tc.outputs['Object'], 6.5, detail=8.0, rough=0.72, dist=0.35)
        wr = add_ramp(nodes, links, nw_w.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(wr.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw_w.outputs['Fac'], bsdf, strength=0.40, dist=0.014)

    # Procedural textured shaggy fur shaders for Sculpted Wildlife (high contrast on crisp alpine snow!)
    for fname, c0, c1, c2, rough, sc_f in (
        ("bear_fur",  (0.072, 0.036, 0.015), (0.168, 0.088, 0.040), (0.268, 0.148, 0.072), 0.88, 18.0),
        ("wolf_dark", (0.068, 0.065, 0.066), (0.142, 0.134, 0.128), (0.245, 0.232, 0.218), 0.84, 20.0),
        ("wolf_fur",  (0.420, 0.388, 0.345), (0.585, 0.548, 0.495), (0.745, 0.710, 0.655), 0.82, 20.0),
        ("hare_fur",  (0.545, 0.495, 0.445), (0.715, 0.668, 0.618), (0.855, 0.820, 0.785), 0.80, 24.0),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf_a = add_noise(nodes, links, tc.outputs['Object'], sc_f, detail=9.0, rough=0.72, dist=0.28)
        rp = add_ramp(nodes, links, nf_a.outputs['Fac'], [(0.20, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf_a.outputs['Fac'], bsdf, strength=0.42, dist=0.012)

    # Frosted Silver-White Twigs, Iron, Accents & Vivid Crimson Bullfinch Plumage
    for cname, col, met, rough in (
        ("frost_twigs",    (0.68, 0.74, 0.82), 0.0, 0.68),
        ("iron_forged",    (0.05, 0.055, 0.062), 0.84, 0.46),
        ("carrot_orange",  (0.86, 0.34, 0.05), 0.0, 0.60),
        ("scarf_red",      (0.58, 0.07, 0.09), 0.0, 0.82),
        ("bullfinch_red",  (0.82, 0.07, 0.08), 0.0, 0.58),
        ("void_dark",      (0.015, 0.016, 0.020), 0.0, 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        bsdf.inputs['Base Color'].default_value = (*col, 1.0)
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough

    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.4

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Winter Arboretum Sculptural Builder
# ---------------------------------------------------------------------------
class WinterBuilder:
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

    def sphere(self, mk, cx, cy, cz, radius, sx=1.0, sy=1.0, sz=1.0, segs=10, rings=7, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=radius)
        if sx != 1.0 or sy != 1.0 or sz != 1.0:
            bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def rock(self, mk, cx, cy, cz, rx, ry, rz, seed=1, smooth=False):
        r = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
        for v in b2.verts:
            p = v.co
            n = 0.78 + 0.24 * math.sin(p.x * 3.1 + seed) * math.cos(p.y * 2.8 - seed * 0.7) + 0.14 * r.uniform(-1, 1)
            v.co = Vector((p.x * rx * n, p.y * ry * n, p.z * rz * (n if p.z > -0.2 else 0.62)))
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def lathe(self, mk, cx, cy, z0, profile, segs=12, smooth=True, rot=(0, 0, 0)):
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

    def tube(self, mk, pts, radius=0.04, segs=7, smooth=True):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
        prev_u = None
        for i, p in enumerate(vecs):
            t = (vecs[1] - vecs[0] if i == 0 else (vecs[-1] - vecs[-2] if i == n - 1 else vecs[i + 1] - vecs[i - 1]))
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
        for i in range(n - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        b2.faces.new(tuple(reversed(rings[0])))
        b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def snow_balustrade(self, p0, p1, z0, h=0.48):
        v0, v1 = Vector((p0[0], p0[1], z0)), Vector((p1[0], p1[1], z0))
        d = v1 - v0
        L = d.length
        if L < 0.14:
            return
        mid = (v0 + v1) * 0.5
        yaw = math.atan2(d.y, d.x)
        self.box("granite_carved", mid.x, mid.y, z0 + 0.05, L, 0.16, 0.10, rot=(0, 0, yaw), bevel=0.012)
        self.box("granite_carved", mid.x, mid.y, z0 + h,    L + 0.04, 0.20, 0.08, rot=(0, 0, yaw), bevel=0.014)
        # Crisp snow cap resting softly along the top balustrade coping!
        self.box("snow_crisp", mid.x, mid.y, z0 + h + 0.055, L + 0.02, 0.18, 0.055, rot=(0, 0, yaw), bevel=0.022, smooth=True)
        nb = max(2, int(L / 0.22))
        for i in range(nb):
            bp = v0.lerp(v1, (i + 0.5) / nb)
            self.lathe("granite_carved", bp.x, bp.y, z0 + 0.09,
                       [(0.046, 0.0), (0.030, 0.08), (0.050, 0.18), (0.028, 0.28), (0.044, 0.36)], segs=8)

    def snow_staircase(self, x0, y0, z0, x1, y1, z1, width=1.18, steps=8):
        horiz = Vector((x1 - x0, y1 - y0, 0.0))
        L = horiz.length
        yaw = math.atan2(horiz.y, horiz.x)
        right = Vector((-horiz.y, horiz.x, 0.0)).normalized()
        dz = (z1 - z0) / steps
        dl = L / steps
        for i in range(steps):
            t = (i + 0.5) / steps
            sp = Vector((x0 + horiz.x * t, y0 + horiz.y * t, z0))
            hc = (i + 1) * dz + 0.08
            self.box("granite_wall" if i % 2 == 0 else "granite_carved",
                     sp.x, sp.y, z0 + hc * 0.5 - 0.04, dl + 0.05, width, hc, rot=(0, 0, yaw), bevel=0.010)
            # Soft snowy drift patches on outer sides of each step!
            for sgn_s in (-0.34, 0.34):
                p_sn = sp + right * (sgn_s * width)
                self.box("snow_crisp", p_sn.x, p_sn.y, z0 + hc - 0.015, dl * 0.85, width * 0.28, 0.045, rot=(0, 0, yaw), bevel=0.016, smooth=True)
        pitch = math.atan2(z1 - z0, L)
        diag = math.hypot(L, z1 - z0)
        mid = Vector((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))
        for sgn in (-1.0, 1.0):
            off = right * (sgn * (width * 0.5 + 0.10))
            for i in range(steps):
                t = (i + 0.5) / steps
                cp = Vector((x0 + horiz.x * t, y0 + horiz.y * t, z0)) + off
                ch = (i + 1) * dz + 0.26
                self.box("granite_wall", cp.x, cp.y, z0 + ch * 0.5, dl + 0.04, 0.18, ch, rot=(0, 0, yaw), bevel=0.010)
            rm_p = mid + off + Vector((0, 0, 0.38))
            self.box("granite_carved", rm_p.x, rm_p.y, rm_p.z, diag + 0.15, 0.20, 0.08, rot=(0, -pitch, yaw), bevel=0.012)
            self.box("snow_crisp", rm_p.x, rm_p.y, rm_p.z + 0.055, diag + 0.10, 0.17, 0.05, rot=(0, -pitch, yaw), bevel=0.018, smooth=True)

    def frosted_pine(self, cx, cy, z0, h=3.6, r=1.15, seed=1):
        """Organic multi-bough drooping snow-blanketed Alpine Spruce/Pine tree (Breakout 02!)."""
        rng = random.Random(seed)
        self.cyl("pine_bark", cx, cy, z0 + h * 0.36, r * 0.14, r * 0.045, h * 0.72, segs=8)
        n_tiers = 7
        for i in range(n_tiers):
            t = i / (n_tiers - 1)
            tz = z0 + h * (0.20 + 0.72 * t)
            tr = r * (1.06 - 0.78 * (t ** 1.05))
            n_b = 7 if t < 0.65 else 5
            for k in range(n_b):
                a = 2 * math.pi * k / n_b + i * 0.68 + rng.uniform(-0.18, 0.18)
                blen = tr * rng.uniform(0.84, 1.12)
                ca, sa = math.cos(a), math.sin(a)
                p0 = Vector((cx, cy, tz + 0.08))
                p1 = Vector((cx + ca * blen * 0.55, cy + sa * blen * 0.55, tz - 0.06 * blen))
                p2 = Vector((cx + ca * blen,        cy + sa * blen,        tz - 0.24 * blen))
                # Drooping layered evergreen bough + scalloped crisp snow cushion hugging its upper surface!
                self.tube("pine_foliage", [p0, p1, p2], radius=lambda u, bl=blen: bl * (0.24 - 0.17 * u), segs=6, smooth=False)
                self.tube("snow_crisp",   [p0 + Vector((0, 0, 0.07)), p1 + Vector((0, 0, 0.09)), p2 + Vector((0, 0, 0.05))],
                          radius=lambda u, bl=blen: bl * (0.20 - 0.14 * u), segs=6, smooth=True)
        # Sculpted snowy spire tip!
        self.cyl("pine_foliage", cx, cy, z0 + h * 0.94, r * 0.22, 0.03, h * 0.18, segs=7, smooth=False)
        self.cyl("snow_crisp",   cx, cy, z0 + h * 0.97, r * 0.18, 0.02, h * 0.16, segs=7, smooth=True)

    def silver_birch(self, cx, cy, z0, h=3.2, seed=1, bare_winter=False):
        """Delicate lacy white-barked silver birch with fine frosted sub-twigs & weeping rime sprigs!"""
        rng = random.Random(seed)
        trunk = [(cx, cy, z0),
                 (cx + rng.uniform(-0.10, 0.10), cy + rng.uniform(-0.10, 0.10), z0 + h * 0.42),
                 (cx + rng.uniform(-0.15, 0.15), cy + rng.uniform(-0.15, 0.15), z0 + h * 0.86)]
        self.tube("birch_bark", trunk, radius=lambda t: 0.115 * (1.0 - 0.62 * t), segs=8)
        top = Vector(trunk[-1])
        branch_tips = []
        for k in range(7):
            a = 2 * math.pi * k / 7.0 + rng.uniform(-0.22, 0.22)
            b0 = Vector(trunk[1]).lerp(top, rng.uniform(0.32, 0.95))
            b1 = b0 + Vector((math.cos(a) * 0.56, math.sin(a) * 0.56, rng.uniform(0.42, 0.82)))
            b2 = b1 + Vector((math.cos(a + 0.25) * 0.44, math.sin(a + 0.25) * 0.44, rng.uniform(0.18, 0.48)))
            self.tube("birch_bark" if k < 3 else "frost_twigs", [b0, b1, b2], radius=lambda t: 0.038 * (1.0 - 0.72 * t), segs=5)
            branch_tips.append(b1.lerp(b2, 0.55))
            if not bare_winter:
                # Fine lacy weeping rime-frosted birch twigs (NO solid white cotton-ball spheres!)
                for sub in range(3):
                    sa = a + (sub - 1) * 0.65 + rng.uniform(-0.2, 0.2)
                    sb0 = b1.lerp(b2, 0.35 + sub * 0.28)
                    sb1 = sb0 + Vector((math.cos(sa) * 0.34, math.sin(sa) * 0.34, 0.14))
                    sb2 = sb1 + Vector((math.cos(sa) * 0.26, math.sin(sa) * 0.26, -0.22))
                    self.tube("frost_twigs" if sub % 2 == 0 else "snow_crisp", [sb0, sb1, sb2],
                              radius=lambda u: 0.022 * (1.0 - 0.62 * u), segs=4)
        return branch_tips

    def snowman(self, cx, cy, z0, yaw=0.0, scale=1.0):
        """Classic charming 3-ball Snowman with carrot nose, coal eyes, top hat, red scarf & twig arms (Breakout 02!)."""
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))
        self.sphere("snow_crisp", *tp(0, 0, 0.22), 0.26 * scale, sz=0.88, segs=12, rings=8)
        self.sphere("snow_crisp", *tp(0, 0, 0.52), 0.19 * scale, sz=0.92, segs=12, rings=8)
        self.sphere("snow_crisp", *tp(0, 0, 0.77), 0.135 * scale, segs=10, rings=8)
        # Cozy crimson scarf wrapped around neck + trailing tail!
        self.cyl("scarf_red", *tp(0, 0, 0.65), 0.155 * scale, 0.145 * scale, 0.065 * scale, segs=12)
        self.box("scarf_red", *tp(0.08, -0.14, 0.56), 0.07 * scale, 0.04 * scale, 0.18 * scale, rot=(0.15, 0, yaw - 0.2))
        # Orange carrot nose & coal eyes/buttons!
        self.cyl("carrot_orange", *tp(0, -0.16, 0.77), 0.028 * scale, 0.004 * scale, 0.12 * scale, segs=7, rot=(math.pi * 0.5, 0, yaw))
        for ex in (-0.048, 0.048):
            self.sphere("void_dark", *tp(ex, -0.118, 0.81), 0.018 * scale, segs=6, rings=5)
        for bz in (0.46, 0.54, 0.60):
            self.sphere("void_dark", *tp(0, -0.18, bz), 0.018 * scale, segs=6, rings=5)
        # Miniature Victorian black top hat!
        self.cyl("iron_forged", *tp(0, 0, 0.89), 0.155 * scale, 0.155 * scale, 0.022 * scale, segs=12)
        self.cyl("iron_forged", *tp(0, 0, 0.98), 0.095 * scale, 0.105 * scale, 0.16 * scale, segs=12)
        # Twig arms
        for sgn in (-1.0, 1.0):
            self.tube("pine_bark", [tp(sgn * 0.16, 0, 0.54), tp(sgn * 0.36, -0.04, 0.66)], radius=0.014 * scale, segs=5)

    def park_bench(self, cx, cy, z0, yaw=0.0):
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def bx(mk, lx, ly, lz, sx, sy, sz, rot_l=(0, 0, 0)):
            wp = Vector((cx, cy, z0)) + rm @ Vector((lx, ly, lz))
            self.box(mk, wp.x, wp.y, wp.z, sx, sy, sz, rot=(rot_l[0], rot_l[1], rot_l[2] + yaw), bevel=0.008)
        for sx in (-0.34, 0.34):
            bx("iron_forged", sx, 0.0, 0.16, 0.04, 0.32, 0.32)
            bx("iron_forged", sx, 0.14, 0.36, 0.04, 0.04, 0.34, rot_l=(-0.18, 0, 0))
        for sy in (-0.10, 0.0, 0.10):
            bx("varnished_teak", 0, sy, 0.28, 0.82, 0.08, 0.032)
        for sz in (0.37, 0.47, 0.56):
            bx("varnished_teak", 0, 0.13 + (sz - 0.37) * 0.22, sz, 0.82, 0.032, 0.072, rot_l=(-0.18, 0, 0))
        # Dusting of crisp snow on bench seat & top rail!
        bx("snow_crisp", 0, -0.02, 0.31, 0.72, 0.20, 0.035)

    def winter_lantern(self, cx, cy, z_base):
        self.lathe("iron_forged", cx, cy, z_base, [(0.082, 0.0), (0.042, 0.20), (0.030, 0.80), (0.052, 0.86)], segs=8)
        self.cyl("lantern_glow", cx, cy, z_base + 0.98, 0.062, 0.080, 0.22, segs=6)
        self.cyl("iron_forged",  cx, cy, z_base + 1.13, 0.115, 0.015, 0.11, segs=6)
        self.sphere("snow_crisp", cx, cy, z_base + 1.19, 0.075, sx=1.2, sy=1.2, sz=0.55, segs=8, rings=5)

    def sculpt_bear(self, mk, cx, cy, z0, yaw=0.0, scale=1.0, snow_dusted=False):
        """Heroic Sculpted Grizzly Bear (used for Carved Stone Bear Statue AND Preview Wildlife!)."""
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))
        def sp(m_k, lx, ly, lz, rad, sx=1, sy=1, sz=1, rx=0, ry=0, rz=0):
            p = tp(lx, ly, lz)
            self.sphere(m_k, p.x, p.y, p.z, rad * scale, sx=sx, sy=sy, sz=sz, segs=12, rings=8, rot=(rx, ry, rz + yaw))
        # Muscular grizzly barrel torso, iconic shoulder hump, rump & tail
        sp(mk, 0.0,  0.00, 0.56, 0.32, sx=0.88, sy=1.42, sz=0.98)
        sp(mk, 0.0, -0.22, 0.68, 0.28, sx=0.92, sy=0.98, sz=0.92)  # grizzly shoulder hump!
        sp(mk, 0.0,  0.34, 0.54, 0.25, sx=0.90, sy=0.95, sz=0.92)  # haunches
        sp(mk, 0.0,  0.56, 0.52, 0.07)                              # short bear tail
        # Thick neck, broad bear head, muzzle, round ears & dark nose
        sp(mk, 0.0, -0.44, 0.66, 0.21, sx=0.92, sy=1.05, sz=0.94)
        sp(mk, 0.0, -0.60, 0.66, 0.18, sx=0.96, sy=1.08, sz=0.92)
        sp(mk, 0.0, -0.76, 0.61, 0.095, sx=0.88, sy=1.25, sz=0.82)  # snout
        sp("void_dark", 0.0, -0.86, 0.62, 0.036)
        for sgn in (-1.0, 1.0):
            sp(mk, sgn * 0.13, -0.55, 0.80, 0.055)  # round bear ears
            # 4 Sturdy planted bear legs + wide paws!
            for ly_l in (-0.28, 0.28):
                self.tube(mk, [tp(sgn * 0.18, ly_l, 0.48), tp(sgn * 0.19, ly_l - 0.03, 0.22), tp(sgn * 0.19, ly_l - 0.05, 0.06)],
                          radius=lambda t: (0.115 * (1.0 - 0.22 * t)) * scale, segs=8)
                sp(mk, sgn * 0.19, ly_l - 0.09, 0.055, 0.095, sx=0.95, sy=1.35, sz=0.55)
        if snow_dusted:
            sp("snow_crisp", 0.0, -0.14, 0.84, 0.22, sx=0.90, sy=1.35, sz=0.32)

    def sculpt_wolf(self, cx, cy, z0, yaw=0.0, scale=1.0):
        """Sleek Silver-Gray Timber Wolf (rendered in Blender beauty preview; animated in Babylon.js!)."""
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))
        def sp(m_k, lx, ly, lz, rad, sx=1, sy=1, sz=1):
            p = tp(lx, ly, lz)
            self.sphere(m_k, p.x, p.y, p.z, rad * scale, sx=sx, sy=sy, sz=sz, segs=9, rings=6, rot=(0, 0, yaw))
        sp("wolf_fur", 0.0,  0.00, 0.38, 0.17, sx=0.78, sy=1.68, sz=0.88)
        sp("wolf_fur", 0.0, -0.32, 0.50, 0.12, sx=0.82, sy=1.18, sz=0.92)
        sp("wolf_fur", 0.0, -0.46, 0.48, 0.065, sx=0.72, sy=1.55, sz=0.72)  # pointed wolf muzzle
        for sgn in (-1.0, 1.0):
            self.cyl("wolf_fur", *tp(sgn * 0.068, -0.30, 0.62), 0.032 * scale, 0.005 * scale, 0.09 * scale, segs=5)
            for ly_l in (-0.18, 0.18):
                self.tube("wolf_fur", [tp(sgn * 0.09, ly_l, 0.34), tp(sgn * 0.09, ly_l, 0.03)], radius=0.042 * scale, segs=6)
        self.tube("wolf_fur", [tp(0, 0.26, 0.40), tp(0, 0.44, 0.32), tp(0, 0.54, 0.24)], radius=lambda t: (0.062 * (1 - 0.55 * t)) * scale, segs=6)

    def sculpt_hare(self, cx, cy, z0, yaw=0.0, scale=1.0):
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))
        self.sphere("hare_fur", *tp(0, 0, 0.12), 0.11 * scale, sx=0.85, sy=1.32, sz=0.95, rot=(0, 0, yaw))
        self.sphere("hare_fur", *tp(0, -0.14, 0.21), 0.072 * scale, rot=(0, 0, yaw))
        self.sphere("hare_fur", *tp(0,  0.14, 0.12), 0.048 * scale)
        for sgn in (-1.0, 1.0):
            self.cyl("hare_fur", *tp(sgn * 0.035, -0.12, 0.32), 0.018 * scale, 0.010 * scale, 0.12 * scale, segs=5, rot=(0.25, sgn * 0.15, yaw))

    def sculpt_bullfinch(self, cx, cy, z0, yaw=0.0, scale=1.0):
        self.sphere("bullfinch_red", cx, cy, z0 + 0.05 * scale, 0.065 * scale, sx=0.85, sy=1.25, sz=0.92, rot=(0, 0, yaw))
        self.sphere("void_dark",     cx, cy - 0.06 * scale, z0 + 0.08 * scale, 0.042 * scale)
        self.sphere("wolf_fur",      cx, cy + 0.03 * scale, z0 + 0.07 * scale, 0.052 * scale, sx=0.95, sy=1.15, sz=0.65)


# ---------------------------------------------------------------------------
# 3. Build Complete Eden v2 Winter Arboretum (Static + Preview-Only Wildlife)
# ---------------------------------------------------------------------------
def build_eden_actors(mats):
    hb = WinterBuilder(mats)
    rng = random.Random(1928)

    Z_T1 = 1.24  # Front Bear Fountain Plaza
    Z_T2 = 2.48  # Middle Snow Terrace (Vaulted Grotto #1)
    Z_T3 = 3.62  # Upper Snow Terrace (Vaulted Grotto #2)

    # =========================================================================
    # A. RUGGED COASTAL GRANITE CLIFF BASE & THICK OVERHANGING SNOWDRIFT BLANKET!
    # =========================================================================
    hb.box("granite_cliff", 0.0, 0.0, 0.58, 11.48, 11.48, 1.16, bevel=0.06)
    # Organic faceted coastal granite cliff perimeter boulders
    for i in range(28):
        a = 2 * math.pi * i / 28.0
        # Square-clamped perimeter coordinates for 6x6 footprint
        ca, sa = math.cos(a), math.sin(a)
        m_inv = 1.0 / max(abs(ca), abs(sa))
        px_r = ca * m_inv * 5.62
        py_r = sa * m_inv * 5.62
        hb.rock("granite_cliff", px_r, py_r, 0.62, 0.92, 0.92, 0.78, seed=300 + i)
    # Thick sculpted snow blanket covering entire Tier 1 platform!
    hb.box("snow_crisp", 0.0, 0.0, Z_T1 - 0.02, 11.62, 11.62, 0.22, bevel=0.08, smooth=True)

    # =========================================================================
    # B. BREAKOUT 03 HERO: CARVED STONE BEAR STATUE FOUNTAIN & ICY WINTER POND!
    #    Centered at front courtyard (cx = 0.0, cy = -3.25, Z = 1.24)
    # =========================================================================
    fx, fy, fz = 0.0, -3.25, Z_T1
    # Circular carved granite basin wall + glistening icy rim + hanging translucent icicles!
    n_seg = 28
    for i in range(n_seg):
        a = 2 * math.pi * i / n_seg
        bx_f = fx + math.cos(a) * 1.56
        by_f = fy + math.sin(a) * 1.56
        hb.box("granite_carved", bx_f, by_f, fz + 0.22, 0.28, 0.38, 0.42, rot=(0, 0, a), bevel=0.016)
        hb.box("snow_crisp",     bx_f, by_f, fz + 0.44, 0.26, 0.36, 0.08, rot=(0, 0, a), bevel=0.022, smooth=True)
        # Hanging glistening icicles around the frozen fountain basin rim!
        if i % 2 == 0:
            ic_len = rng.uniform(0.14, 0.28)
            hb.cyl("icicle_ice", fx + math.cos(a) * 1.72, fy + math.sin(a) * 1.72, fz + 0.36 - ic_len * 0.5,
                   0.005, 0.032, ic_len, segs=6)
    # Frozen-edged icy winter pond surface + snow frost border
    hb.cyl("icy_pond", fx, fy, fz + 0.30, 1.44, 1.44, 0.08, segs=32)
    # Rugged central icy rock cascade mound + Heroic Carved Stone Grizzly Bear Statue!
    hb.rock("granite_cliff", fx, fy, fz + 0.56, 0.88, 0.78, 0.42, seed=401)
    hb.rock("snow_crisp",    fx, fy, fz + 0.78, 0.74, 0.64, 0.16, seed=402, smooth=True)
    # Preview icy water cascades pouring off the stone bear's pedestal rocks
    for k in range(6):
        a = 2 * math.pi * k / 6.0
        hb.tube("icicle_ice", [
            (fx + math.cos(a) * 0.42, fy + math.sin(a) * 0.42, fz + 0.72),
            (fx + math.cos(a) * 0.68, fy + math.sin(a) * 0.68, fz + 0.52),
            (fx + math.cos(a) * 0.84, fy + math.sin(a) * 0.84, fz + 0.32),
        ], radius=0.042, segs=6)
    sculpt_organic_bear_mesh(hb, "bear_statue", fx, fy, fz + 0.86, yaw=-0.45, scale=1.24, include_legs=True, snow_cap=True)

    # =========================================================================
    # C. BREAKOUT 01: TIERED SNOWY GRANITE AMPHITHEATER TERRACES, VAULTED GROTTOES & STAIRS!
    # =========================================================================
    # TIER 2 MIDDLE TERRACE (Y in [-0.65, +5.55], Z = 2.48)
    hb.box("granite_wall", 0.0, 2.45, 1.84, 10.65, 6.15, 1.24, bevel=0.03)
    hb.box("snow_crisp",   0.0, 2.45, Z_T2 - 0.01, 10.85, 6.32, 0.18, bevel=0.06, smooth=True)
    # Vaulted Stone Grotto Archway #1 centered in Tier 2 wall (OPEN DARK ARCHWAY, NEVER BRICKED UP!)
    hb.box("granite_carved", -0.74, -0.68, 1.86, 0.38, 0.34, 1.24, bevel=0.016)
    hb.box("granite_carved",  0.74, -0.68, 1.86, 0.38, 0.34, 1.24, bevel=0.016)
    hb.box("granite_carved",  0.00, -0.68, 2.34, 1.86, 0.34, 0.28, bevel=0.016)
    hb.box("void_dark",       0.00, -0.74, 1.72, 1.06, 0.16, 0.96, bevel=0.0)
    hb.cyl("void_dark",       0.00, -0.74, 1.98, 0.52, 0.52, 0.16, segs=14, rot=(math.pi * 0.5, 0, 0))
    for k in range(9):
        a = math.pi * (k + 0.5) / 9.0
        hb.box("granite_carved", math.cos(a) * 0.58, -0.82, 1.76 + math.sin(a) * 0.48, 0.15, 0.22, 0.16, rot=(0, a - math.pi * 0.5, 0), bevel=0.010)
    # Twin Flanking Tier 1 -> Tier 2 Snow-Dusted Stone Staircases + Balustrades!
    hb.snow_staircase(-2.75, -1.95, Z_T1, -2.75, -0.65, Z_T2, width=1.22, steps=7)
    hb.snow_staircase( 2.75, -1.95, Z_T1,  2.75, -0.65, Z_T2, width=1.22, steps=7)
    hb.snow_balustrade((-1.95, -0.64), ( 1.95, -0.64), Z_T2, h=0.46)
    hb.snow_balustrade((-5.25, -0.64), (-3.55, -0.64), Z_T2, h=0.46)
    hb.snow_balustrade(( 3.55, -0.64), ( 5.25, -0.64), Z_T2, h=0.46)

    # TIER 3 UPPER TERRACE (Y in [+1.75, +5.55], Z = 3.62)
    hb.box("granite_wall", 0.0, 3.65, 3.04, 9.25, 3.75, 1.16, bevel=0.03)
    hb.box("snow_crisp",   0.0, 3.65, Z_T3 - 0.01, 9.42, 3.92, 0.18, bevel=0.06, smooth=True)
    # Vaulted Stone Grotto Archway #2 centered in Tier 3 wall (OPEN DARK ARCHWAY!)
    hb.box("granite_carved", -0.70, 1.72, 3.04, 0.36, 0.34, 1.16, bevel=0.016)
    hb.box("granite_carved",  0.70, 1.72, 3.04, 0.36, 0.34, 1.16, bevel=0.016)
    hb.box("granite_carved",  0.00, 1.72, 3.50, 1.78, 0.34, 0.26, bevel=0.016)
    hb.box("void_dark",       0.00, 1.66, 2.92, 0.98, 0.16, 0.90, bevel=0.0)
    hb.cyl("void_dark",       0.00, 1.66, 3.16, 0.48, 0.48, 0.16, segs=14, rot=(math.pi * 0.5, 0, 0))
    for k in range(9):
        a = math.pi * (k + 0.5) / 9.0
        hb.box("granite_carved", math.cos(a) * 0.54, 1.58, 2.96 + math.sin(a) * 0.44, 0.14, 0.20, 0.15, rot=(0, a - math.pi * 0.5, 0), bevel=0.010)
    # Twin Flanking Tier 2 -> Tier 3 Snow-Dusted Stone Staircases + Balustrades!
    hb.snow_staircase(-2.35, 0.45, Z_T2, -2.35, 1.75, Z_T3, width=1.15, steps=7)
    hb.snow_staircase( 2.35, 0.45, Z_T2,  2.35, 1.75, Z_T3, width=1.15, steps=7)
    hb.snow_balustrade((-1.62, 1.76), ( 1.62, 1.76), Z_T3, h=0.46)
    hb.snow_balustrade((-4.55, 1.76), (-3.10, 1.76), Z_T3, h=0.46)
    hb.snow_balustrade(( 3.10, 1.76), ( 4.55, 1.76), Z_T3, h=0.46)

    # SCULPTED UPPER SNOWY ALPINE KNOLL with flat snowy summit plateau at Z = 4.42 (clean bear footing!)
    hb.rock("snow_crisp",  0.00, 3.95, 3.96, 3.65, 1.75, 0.58, seed=411, smooth=True)
    hb.box("snow_crisp",   0.00, 3.45, 4.22, 3.25, 1.45, 0.36, bevel=0.14, smooth=True)
    hb.rock("snow_crisp", -2.35, 4.25, 3.92, 2.15, 1.45, 0.56, seed=412, smooth=True)
    hb.rock("snow_crisp",  2.35, 4.25, 3.92, 2.15, 1.45, 0.56, seed=413, smooth=True)

    # =========================================================================
    # D. BREAKOUT 02: FROSTED EVERGREEN PINES, SILVER BIRCHES, SNOWMEN, BENCHES & LANTERNS!
    # =========================================================================
    # 14 Snow-Laden Alpine Spruce & Pine Trees framing the Amphitheater!
    pine_specs = [
        # Towering Hero Pine crowning the upper snowy knoll!
        ( 0.05,  4.45, 4.68, 4.65, 1.48, 501),
        (-2.65,  4.15, 4.12, 4.15, 1.32, 502), ( 2.75,  4.05, 4.08, 4.05, 1.28, 503),
        (-4.35,  3.15, Z_T3, 3.85, 1.22, 504), ( 4.35,  3.15, Z_T3, 3.75, 1.18, 505),
        (-4.85,  1.25, Z_T2, 3.55, 1.12, 506), ( 4.85,  1.15, Z_T2, 3.45, 1.10, 507),
        (-4.95, -1.65, Z_T1, 3.35, 1.08, 508), ( 4.95, -1.75, Z_T1, 3.25, 1.05, 509),
        (-4.25, -3.55, Z_T1, 2.85, 0.94, 510), ( 4.45, -3.45, Z_T1, 2.75, 0.92, 511),
        (-1.65,  4.75, 4.25, 3.65, 1.15, 512), ( 1.65,  4.75, 4.25, 3.55, 1.12, 513),
        (-3.65,  0.45, Z_T2, 2.65, 0.88, 514),
    ]
    for px_t, py_t, pz_t, ht, rd, sd in pine_specs:
        hb.frosted_pine(px_t, py_t, pz_t, h=ht, r=rd, seed=sd)

    # 6 Silver Birches + 1 Bare Frosted Right-Side Winter Birch hosting Crimson Bullfinches!
    for bx_t, by_t, bz_t, ht, sd in (
        (-1.45, 3.85, 4.25, 3.45, 521), ( 1.75, 3.65, 4.15, 3.25, 522),
        (-3.65, 2.35, Z_T3, 3.05, 523), ( 3.75, 2.25, Z_T3, 3.15, 524),
        (-3.85, -2.15, Z_T1, 2.75, 525),
    ):
        hb.silver_birch(bx_t, by_t, bz_t, h=ht, seed=sd, bare_winter=False)
    bullfinch_perches = hb.silver_birch(4.15, -2.55, Z_T1, h=2.95, seed=526, bare_winter=True)

    # 3 Charming Classic Snowmen flanking the Bear Fountain & Lower Terrace (Breakout 02 & 03!)
    hb.snowman(-2.35, -3.55, Z_T1, yaw=-0.35, scale=1.08)
    hb.snowman( 2.35, -3.55, Z_T1, yaw= 0.35, scale=1.02)
    hb.snowman(-0.88, -1.35, Z_T1, yaw=-0.15, scale=0.82)

    # Snow-dusted Wooden Park Benches & Warm Glowing Frost-Capped Victorian Lanterns!
    hb.park_bench(-1.52, -1.25, Z_T1, yaw= 0.0)
    hb.park_bench( 1.52, -1.25, Z_T1, yaw= 0.0)
    hb.park_bench(-0.95,  1.25, Z_T2, yaw= 0.0)
    hb.park_bench( 0.95,  1.25, Z_T2, yaw= 0.0)
    for lx_p, ly_p, lz_p in (
        (-2.15, -2.05, Z_T1), ( 2.15, -2.05, Z_T1),
        (-3.45, -0.68, Z_T2), ( 3.45, -0.68, Z_T2),
        (-1.65,  1.72, Z_T3), ( 1.65,  1.72, Z_T3),
        (-3.45, -4.45, Z_T1), ( 3.45, -4.45, Z_T1),
    ):
        hb.winter_lantern(lx_p, ly_p, lz_p)

    # Materialize STATIC Winter Arboretum Mesh FIRST (1 draw call for runtime!)
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    static_mesh = bpy.data.meshes.new("Eden_Static_Mesh")
    hb.bm.to_mesh(static_mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        static_mesh.materials.append(mats[mk])
    static_obj = bpy.data.objects.new("Eden_Static", static_mesh)
    bpy.context.collection.objects.link(static_obj)

    # =========================================================================
    # E. VOXEL-SCULPTED ANIMATED WILDLIFE PROTOTYPES (Shared 4K Atlas + Exported to Babylon.js!)
    #    Built centered at local origin facing +Y (yaw=math.pi -> +Z forward in Babylon.js!)
    # =========================================================================
    def make_proto(obj_name, build_fn):
        pb = WinterBuilder(mats)
        build_fn(pb)
        bmesh.ops.recalc_face_normals(pb.bm, faces=pb.bm.faces[:])
        pm = bpy.data.meshes.new(obj_name + "_Mesh")
        pb.bm.to_mesh(pm)
        pb.bm.free()
        for mk in pb.mat_list:
            pm.materials.append(mats[mk])
        po = bpy.data.objects.new(obj_name, pm)
        bpy.context.collection.objects.link(po)
        return po

    anim_wildlife_protos = [
        ("eden-bear-body", make_proto("Eden_BearBody", lambda b: sculpt_organic_bear_mesh(b, "bear_fur", 0, 0, 0, yaw=math.pi, scale=1.0, include_legs=False))),
        ("eden-bear-leg",  make_proto("Eden_BearLeg",  lambda b: sculpt_organic_bear_leg(b, "bear_fur", scale=1.0, yaw=math.pi))),
        ("eden-wolf-body", make_proto("Eden_WolfBody", lambda b: sculpt_organic_wolf_mesh(b, 0, 0, 0, yaw=math.pi, scale=1.0, include_legs=False))),
        ("eden-wolf-leg",  make_proto("Eden_WolfLeg",  lambda b: sculpt_organic_wolf_leg(b, scale=1.0, yaw=math.pi))),
        ("eden-hare",      make_proto("Eden_Hare",     lambda b: sculpt_organic_hare(b, 0, 0, 0, yaw=math.pi, scale=1.0))),
        ("eden-bullfinch", make_proto("Eden_Bullfinch",lambda b: sculpt_organic_bullfinch(b, 0, 0, 0, yaw=math.pi, scale=1.0))),
    ]

    # =========================================================================
    # F. PREVIEW-ONLY VOXEL-SCULPTED WILDLIFE (Rendered in Blender hero previews/icon/PDF;
    #    omitted from static eden.babylon because Babylon.js spawns LIVE ARTICULATED prototypes!)
    # =========================================================================
    wp = WinterBuilder(mats)
    # 2 Voxel-Sculpted Brown Grizzly Bears standing proudly ON TOP of the snow plateau & Tier 2 terrace!
    sculpt_organic_bear_mesh(wp, "bear_fur",  0.25,  3.35, 4.44,       yaw=-0.42, scale=0.92, include_legs=True)
    sculpt_organic_bear_mesh(wp, "bear_fur", -1.65,  0.25, Z_T2 + 0.08, yaw= 0.85, scale=0.90, include_legs=True)
    # 4 High-Contrast Sculpted Timber Wolves (Charcoal-Slate back + Silver-Cream belly, ZERO collisions!)
    sculpt_organic_wolf_mesh(wp,  2.75, -4.65, Z_T1 + 0.06, yaw=-0.55, scale=1.18, include_legs=True)
    sculpt_organic_wolf_mesh(wp,  1.15,  0.15, Z_T2 + 0.08, yaw=-0.55, scale=1.18, include_legs=True)
    sculpt_organic_wolf_mesh(wp, -0.65,  2.25, Z_T3 + 0.08, yaw=-0.45, scale=1.16, include_legs=True)
    sculpt_organic_wolf_mesh(wp,  0.75,  2.30, Z_T3 + 0.08, yaw= 0.55, scale=1.16, include_legs=True)
    # 3 Sculpted Alpine Hares placed cleanly on OPEN snow (ZERO fountain rim clipping!)
    sculpt_organic_hare(wp,  2.45, -2.15, Z_T1 + 0.05, yaw=-0.65, scale=1.22)
    sculpt_organic_hare(wp, -2.75, -2.25, Z_T1 + 0.05, yaw= 0.45, scale=1.20)
    sculpt_organic_hare(wp,  0.05,  0.35, Z_T2 + 0.08, yaw=-0.25, scale=1.18)
    # 4 Vivid Crimson Bullfinches perched at realistic charming songbird scale in the frosted birch & bench!
    perch_list = list(bullfinch_perches[:3]) + [Vector((1.88, -1.25, Z_T1 + 0.42))]
    for bi, bp in enumerate(perch_list):
        sculpt_organic_bullfinch(wp, bp.x, bp.y, bp.z + 0.04, yaw=-0.6 + bi * 0.55, scale=0.68)

    bmesh.ops.recalc_face_normals(wp.bm, faces=wp.bm.faces[:])
    wild_mesh = bpy.data.meshes.new("Eden_PreviewWildlife_Mesh")
    wp.bm.to_mesh(wild_mesh)
    wp.bm.free()
    for mk in wp.mat_list:
        wild_mesh.materials.append(mats[mk])
    wild_obj = bpy.data.objects.new("Eden_PreviewWildlife", wild_mesh)
    bpy.context.collection.objects.link(wild_obj)

    # Save exact patrol & animation metadata for Babylon.js live sculpted wildlife + snowfall + icy fountain!
    anim_meta = {
        "bearPatrols": [
            # Upper snow plateau patrol (cleanly ON TOP of Z=4.44 plateau!)
            [[-1.15, 3.25, 4.44], [0.25, 3.42, 4.44], [1.25, 3.25, 4.44], [0.15, 3.02, 4.44]],
            # Tier 2 middle stone terrace patrol
            [[-2.05, 0.20, Z_T2 + 0.08], [-0.55, -0.05, Z_T2 + 0.08], [0.65, 0.25, Z_T2 + 0.08], [-0.85, 0.65, Z_T2 + 0.08]],
        ],
        "wolfPatrols": [
            # Front-right open snowy plaza wolf (always prominently visible, clear of snowman & fountain!)
            [[ 1.85, -4.75, Z_T1 + 0.06], [ 2.95, -4.65, Z_T1 + 0.06], [ 3.35, -3.95, Z_T1 + 0.06], [ 2.35, -4.25, Z_T1 + 0.06]],
            # Tier 2 right-center snowy terrace wolf
            [[ 0.55, 0.35, Z_T2 + 0.08], [ 1.85, 0.15, Z_T2 + 0.08], [ 1.35, -0.22, Z_T2 + 0.08], [ 0.35, 0.05, Z_T2 + 0.08]],
            # Tier 3 pack wolves patrolling above the grotto archway
            [[-1.45, 2.25, Z_T3 + 0.08], [-0.15, 2.12, Z_T3 + 0.08], [ 0.45, 2.35, Z_T3 + 0.08], [-0.85, 2.55, Z_T3 + 0.08]],
            [[ 0.25, 2.42, Z_T3 + 0.08], [ 1.55, 2.30, Z_T3 + 0.08], [ 1.05, 2.08, Z_T3 + 0.08], [-0.25, 2.20, Z_T3 + 0.08]],
        ],
        "hareLoops": [
            [[ 2.15, -2.15, Z_T1 + 0.05], [ 2.75, -2.35, Z_T1 + 0.05], [ 2.85, -1.75, Z_T1 + 0.05], [ 2.15, -1.65, Z_T1 + 0.05]],
            [[-2.25, -2.25, Z_T1 + 0.05], [-2.95, -2.45, Z_T1 + 0.05], [-2.85, -1.85, Z_T1 + 0.05], [-2.15, -1.75, Z_T1 + 0.05]],
            [[-0.25,  0.35, Z_T2 + 0.08], [ 0.65,  0.45, Z_T2 + 0.08], [ 0.35, -0.15, Z_T2 + 0.08], [-0.45, -0.10, Z_T2 + 0.08]],
        ],
        "bullfinchPerches": [[round(p.x, 4), round(p.y, 4), round(p.z + 0.06, 4)] for p in perch_list],
        "fountainCenter": [fx, fy, fz + 0.32, fz + 0.78],
        "snowBounds": {"halfSpan": 5.5, "zMin": 1.35, "zMax": 8.8},
    }
    with open(os.path.join(BLENDER_DIR, "eden_anim_meta.json"), "w", encoding="utf-8") as mf:
        json.dump(anim_meta, mf, separators=(',', ':'))

    return static_obj, wild_obj, anim_wildlife_protos


# ---------------------------------------------------------------------------
# 4. Shared 4K Cycles Bake, Beauty Renders & Multi-Asset .babylon Export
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
            "ambient": [0, 0, 0], "diffuse": [0.84, 0.86, 0.88], "specular": [0.85, 0.88, 0.90], "emissive": [1, 1, 1],
            "specularPower": 42, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts(f"{tex_prefix}-albedo.webp"),
            "bumpTexture": ts(f"{tex_prefix}-normal.webp", 0.88),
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


def bake_and_export_eden(static_obj, wild_obj, anim_wildlife_protos, mats, tex_size=4096):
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

    wild_obj.hide_render = True
    wild_obj.hide_viewport = True

    proto_objs = [po for _, po in anim_wildlife_protos]
    bake_objs = [static_obj] + proto_objs
    for idx, po in enumerate(proto_objs):
        po.location = (22.0 + idx * 4.0, 0.0, 0.0)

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
    print(f"[EDEN v2] Multi-object 4K Smart UV unwrap done in {time.time() - t0:.2f}s (static_polys={len(static_obj.data.polygons)} + 6 wildlife protos)")

    ao_size = 1024
    it = bpy.data.images.new("Eden4KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Eden1KAO",  ao_size,  ao_size,  alpha=False, float_buffer=True)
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
        an.inputs['Distance'].default_value = 1.65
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

    # Winter snow keeps crisp luminous whites while preserving rich AO crevices!
    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.28 + 0.72 * np.power(aov, 1.32)), 0, 1), 1 / 2.08) * 0.94, 0, 0.96)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.06, 1.0), 1.75)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.42 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.35 + 0.65 * aov), 0, 0.92)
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

    pa = sw(alb, "eden-albedo.webp", 90, half=False)
    pn = sw(nrm, "eden-normal.webp", 92, half=False)
    ps = sw(spc, "eden-spec.webp",   86, half=True)
    pe = sw(emi, "eden-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Eden_Baked_4K_PBR")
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
    nm.inputs['Strength'].default_value = 0.90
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

    # Reset 6 animated wildlife prototypes to local origin (0,0,0) and export static + all 6 sculpted prototypes!
    for po in proto_objs:
        po.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    vs, ts_n = export_single_babylon(static_obj, os.path.join(MODELS_DIR, "eden.babylon"), "eden_baked_hero", 6501, "eden")
    for idx, (slug, po) in enumerate(anim_wildlife_protos):
        vp, tp = export_single_babylon(po, os.path.join(MODELS_DIR, f"{slug}.babylon"), slug.replace("-", "_"), 6511 + idx * 10, "eden")
        print(f"  Exported sculpted wildlife {slug}.babylon: ({vp}v,{tp}t)")
        po.hide_render = True
        po.hide_viewport = True

    # Show preview wildlife (voxel-sculpted bears, wolves, hares, bullfinches) for beauty renders & shop icon!
    wild_obj.hide_render = False
    wild_obj.hide_viewport = False

    col = bpy.context.collection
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
    add_l("Sun",  'SUN',  3.4, (0.98, 0.96, 1.00), (13, -15, 17), (46, 12, 34))
    add_l("Fill", 'AREA', 980, (0.76, 0.88, 1.00), (-14, -9, 13), (58, 0, -64), 14.0)
    add_l("Rim",  'AREA', 680, (1.00, 0.92, 0.82), (8, 15, 12), (118, 0, 15), 12.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.09, 0.13, 0.17, 1)
        bg.inputs[1].default_value = 0.78

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 18.2
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 3.0))
    cp = ic + Vector((-14.0, -16.5, 11.2)).normalized() * 34.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-eden.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 36
    co.location = Vector((-11.8, -14.8, 10.2))
    co.rotation_euler = (Vector((0.0, 0.0, 3.0)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "eden_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 1: Carved Stone Bear Statue Fountain & Snowmen!
    cd.lens = 48
    co.location = Vector((-3.2, -7.8, 3.8))
    co.rotation_euler = (Vector((0.0, -3.1, 1.95)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "eden_fountain_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 2: Snowy Terraces, Vaulted Grottoes, Bears & Wolves!
    cd.lens = 42
    co.location = Vector((-4.5, -5.8, 6.2))
    co.rotation_euler = (Vector((0.0, 1.6, 3.3)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "eden_wildlife_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 3: Frosted Pines, Silver Birch, Snowman, Front Wolf & Bullfinches!
    co.location = Vector((1.0, -7.2, 4.2))
    co.rotation_euler = (Vector((3.2, -2.8, 2.3)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "eden_trees_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 4: Dedicated Sculpted Wildlife Close-Up (Bear, Timber Wolf & Alpine Hare!)
    cd.lens = 52
    co.location = Vector((-1.4, -3.4, 4.2))
    co.rotation_euler = (Vector((0.1, 0.35, 2.95)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "eden_animals_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "eden.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[EDEN v2 4K COMPLETE in {time.time() - t_start:.1f}s] static=({vs}v,{ts_n}t) + 6 sculpted wildlife protos")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    static_obj, wild_obj, anim_wildlife_protos = build_eden_actors(mats)
    bake_and_export_eden(static_obj, wild_obj, anim_wildlife_protos, mats, tex_size=4096)


if __name__ == "__main__":
    main()
