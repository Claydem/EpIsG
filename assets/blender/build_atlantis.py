"""Megaproject #2: 'Лагуна Атлантиды' (atlantis, 6x6 tiles, v2 — Pure Neon AAA 4K Rebuild)
Mythic Sunken Aquatic Palace, Terraced Turquoise Lagoon Pools, Bronze Octopus on Celestial Globe,
Twin Poseidon/Triton Statues, Floating Mossy Rock Islets & Twin Spiral Verdigris Water Slides.
Exact 1:1 Sculptural Match to assets/concepts/atlantis-spec-v2.jpg!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Noir + Mythic Atlantean grandeur!
Shared 4K Cycles PBR Atlas (atlantis-{albedo,normal,spec,emissive}.webp) driving:
  1. atlantis.babylon          (Static 6x6 Palace, Temple, Tritons, Octopus on Globe, Pools & Spiral Slides)
  2. atlantis-islet-0.babylon  (Main Floating Mossy Rock Islet with Carved Moai Idol Head, local 0,0,0)
  3. atlantis-islet-1.babylon  (Companion Floating Mossy Rock Islet with Brass Astrolabe, local 0,0,0)
  4. atlantis-islet-2.babylon  (Small Orbiting Floating Mossy Rock Shard, local 0,0,0)
  + atlantis_anim_meta.json    (Exact coords for 3 levitating islets, 2 spiral slide chutes & waterfalls!)
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator
from _organic_sculpt import sculpt_classical_poseidon, sculpt_bronze_octopus

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Atlantean Travertine + Bronze + Turquoise)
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

    # Warm weathered Atlantean limestone/granite, statue stone, coastal basalt & moss
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.142, 0.134, 0.114), (0.288, 0.272, 0.232), (0.422, 0.402, 0.348), True,  0.86, 0.54),
        ("granite_paving", (0.134, 0.126, 0.108), (0.268, 0.252, 0.216), (0.396, 0.376, 0.326), False, 0.82, 0.44),
        ("granite_carved", (0.175, 0.165, 0.142), (0.348, 0.328, 0.282), (0.502, 0.478, 0.415), False, 0.76, 0.40),
        ("statue_stone",   (0.088, 0.094, 0.092), (0.195, 0.206, 0.198), (0.312, 0.322, 0.305), True,  0.74, 0.48),
        ("basalt_wet",     (0.038, 0.046, 0.044), (0.096, 0.108, 0.104), (0.178, 0.190, 0.180), True,  0.38, 0.62),
        ("granite_moss",   (0.046, 0.078, 0.038), (0.108, 0.162, 0.074), (0.192, 0.242, 0.118), True,  0.88, 0.56),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 1.8, detail=9.0, rough=0.68, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 10.5, detail=6.0, rough=0.72)
        nw = add_noise(nodes, links, tc.outputs['Object'], 2.5, detail=5.0, rough=0.62)
        vw, vf, va, vb, vo = _make_mix(nodes, 'VECTOR')
        vf.default_value = 0.26
        links.new(tc.outputs['Object'], va)
        links.new(nw.outputs['Color'], vb)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 1.7
        links.new(vo, vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.30, 0.30, 0.30)), (0.020, (1.0, 1.0, 1.0))])

        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.36
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        col_out = rp.outputs['Color']

        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.68
        links.new(col_out, mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco

        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.18, (0.24, 0.38, 0.18)), (1.15, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.64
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
        add_bump(nodes, links, mbo, bsdf, strength=b_str, dist=0.018)

    # Luminous Turquoise Lagoon Water & Foaming Waterfall/Slide Water
    m, nt, nodes, links, bsdf, tc = make_base("lagoon_water")
    nw1 = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=8.0, rough=0.58, dist=0.55)
    nw2 = add_noise(nodes, links, tc.outputs['Object'], 9.5, detail=5.0, rough=0.62, dist=0.35)
    mw, mwf, mwa, mwb, mwo = _make_mix(nodes, 'FLOAT')
    mwf.default_value = 0.35
    links.new(nw1.outputs['Fac'], mwa)
    links.new(nw2.outputs['Fac'], mwb)
    wr = add_ramp(nodes, links, mwo, [
        (0.16, (0.042, 0.215, 0.255)),
        (0.48, (0.095, 0.385, 0.425)),
        (0.78, (0.210, 0.565, 0.580)),
        (0.92, (0.580, 0.840, 0.850)),
    ])
    links.new(wr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.08
    bsdf.inputs['Emission Color'].default_value = (0.06, 0.24, 0.28, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.22
    add_bump(nodes, links, mwo, bsdf, strength=0.22, dist=0.014)

    m, nt, nodes, links, bsdf, tc = make_base("water_foam")
    nf_w = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=7.0, rough=0.65, dist=0.4)
    fr = add_ramp(nodes, links, nf_w.outputs['Fac'], [
        (0.25, (0.36, 0.68, 0.72)),
        (0.60, (0.76, 0.90, 0.93)),
        (0.88, (0.94, 0.98, 1.00)),
    ])
    links.new(fr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.24
    bsdf.inputs['Emission Color'].default_value = (0.55, 0.80, 0.86, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.32
    add_bump(nodes, links, nf_w.outputs['Fac'], bsdf, strength=0.25, dist=0.012)

    # Oxidized Verdigris Copper (Temple Dome, Spiral Water Slides & Globe Oceans!)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 2.6, detail=9.0, rough=0.68, dist=0.34)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 13.0, detail=5.0, rough=0.72)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.38
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.18, (0.048, 0.135, 0.125)),
        (0.48, (0.118, 0.285, 0.258)),
        (0.76, (0.205, 0.415, 0.368)),
        (0.92, (0.275, 0.485, 0.422)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.58
    bsdf.inputs['Roughness'].default_value = 0.36
    add_bump(nodes, links, mco, bsdf, strength=0.26, dist=0.012)

    # Celestial Globe Surface: Crisp Procedural Engraved Golden Continents on Deep Verdigris Ocean!
    m, nt, nodes, links, bsdf, tc = make_base("globe_ocean")
    nc_g = add_noise(nodes, links, tc.outputs['Object'], 1.75, detail=9.0, rough=0.62, dist=0.38)
    nf_g = add_noise(nodes, links, tc.outputs['Object'], 9.0,  detail=5.0, rough=0.68)
    # Sharp continent coastline mask!
    mask_r = add_ramp(nodes, links, nc_g.outputs['Fac'], [
        (0.47, (0.0, 0.0, 0.0)),
        (0.51, (1.0, 1.0, 1.0)),
    ])
    ocean_r = add_ramp(nodes, links, nf_g.outputs['Fac'], [
        (0.20, (0.038, 0.138, 0.172)),
        (0.60, (0.088, 0.268, 0.298)),
        (0.90, (0.155, 0.375, 0.388)),
    ])
    land_r = add_ramp(nodes, links, nf_g.outputs['Fac'], [
        (0.20, (0.285, 0.215, 0.092)),
        (0.58, (0.485, 0.372, 0.168)),
        (0.88, (0.660, 0.520, 0.245)),
    ])
    gm, gmf, gma, gmb, gmo = _make_mix(nodes, 'RGBA')
    links.new(mask_r.outputs['Color'], gmf)
    links.new(ocean_r.outputs['Color'], gma)
    links.new(land_r.outputs['Color'], gmb)
    links.new(gmo, bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.62
    bsdf.inputs['Roughness'].default_value = 0.30
    add_bump(nodes, links, mask_r.outputs['Color'], bsdf, strength=0.35, dist=0.018)

    # Colossal Museum-Grade Cast-Bronze Octopus (AO-driven Verdigris Patina in Crevices + Burnished Gold-Bronze Ridges!)
    m, nt, nodes, links, bsdf, tc = make_base("octopus_bronze")
    no1 = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=10.0, rough=0.72, dist=0.40)
    no2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=7.0, rough=0.76)
    mo, mof, moa, mob, moo = _make_mix(nodes, 'FLOAT')
    mof.default_value = 0.40
    links.new(no1.outputs['Fac'], moa)
    links.new(no2.outputs['Fac'], mob)
    # Rich dark-antique bronze metal base (espresso shadow -> warm burnished copper-gold highlight!)
    orp = add_ramp(nodes, links, moo, [
        (0.14, (0.042, 0.030, 0.020)),
        (0.42, (0.145, 0.095, 0.048)),
        (0.72, (0.295, 0.205, 0.098)),
        (0.90, (0.465, 0.345, 0.168)),
    ])
    # Oxidized sea-green verdigris patina pooling naturally inside deep crevices, brow folds & tentacle grooves!
    ao_pat = nodes.new('ShaderNodeAmbientOcclusion')
    ao_pat.samples = 8
    ao_pat.only_local = True
    ao_pat.inputs['Distance'].default_value = 0.72
    pat_mask = add_ramp(nodes, links, ao_pat.outputs['AO'], [
        (0.28, (1.0, 1.0, 1.0)),  # deep crevice -> full sea-green verdigris patina!
        (0.68, (0.18, 0.18, 0.18)),
        (0.86, (0.0, 0.0, 0.0)),  # exposed ridge -> pure rubbed antique gold-bronze!
    ])
    pat_col = add_ramp(nodes, links, no1.outputs['Fac'], [
        (0.20, (0.028, 0.088, 0.078)),
        (0.58, (0.085, 0.225, 0.195)),
        (0.88, (0.155, 0.345, 0.290)),
    ])
    mp_c, mp_f, mp_a, mp_b, mp_o = _make_mix(nodes, 'RGBA')
    links.new(pat_mask.outputs['Color'], mp_f)
    links.new(orp.outputs['Color'], mp_a)
    links.new(pat_col.outputs['Color'], mp_b)
    links.new(mp_o, bsdf.inputs['Base Color'])

    # Patina crevices stay matte (0.62) while rubbed bronze crests gleam metallically (0.22)!
    mp_r, mpr_f, mpr_a, mpr_b, mpr_o = _make_mix(nodes, 'FLOAT')
    links.new(pat_mask.outputs['Color'], mpr_f)
    mpr_a.default_value = 0.22
    mpr_b.default_value = 0.64
    links.new(mpr_o, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.86
    add_bump(nodes, links, moo, bsdf, strength=0.46, dist=0.016)

    # Varnished teak (1920s slide towers, loungers) & metals
    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.088, 0.048, 0.024), (0.205, 0.118, 0.058), (0.320, 0.188, 0.095), 0.46),
        ("teak_roof",      (0.105, 0.048, 0.028), (0.228, 0.108, 0.058), (0.345, 0.172, 0.094), 0.54),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.5, 9.0, 1.8)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 4.5, detail=8.0, rough=0.68, dist=0.48)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.34, dist=0.012)

    for mname, c0, c1, met, rough, b_str in (
        ("bronze_aged",  (0.165, 0.112, 0.056), (0.385, 0.272, 0.145), 0.82, 0.36, 0.28),
        ("brass_aged",   (0.280, 0.205, 0.078), (0.585, 0.445, 0.188), 0.88, 0.30, 0.20),
        ("brass_bright", (0.400, 0.305, 0.125), (0.780, 0.615, 0.280), 0.90, 0.22, 0.14),
        ("iron_forged",  (0.038, 0.042, 0.048), (0.102, 0.106, 0.116), 0.84, 0.46, 0.32),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.68, dist=0.16)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    for fname, c0, c1, rough, b_str in (
        ("cypress_foliage", (0.032, 0.082, 0.034), (0.108, 0.198, 0.072), 0.76, 0.42),
        ("wf_ivy_leaf",     (0.044, 0.128, 0.036), (0.142, 0.285, 0.075), 0.62, 0.26),
        ("wf_fern_blade",   (0.054, 0.145, 0.040), (0.162, 0.318, 0.088), 0.64, 0.24),
        ("wf_ivy_stem",     (0.055, 0.042, 0.024), (0.112, 0.086, 0.048), 0.84, 0.34),
        ("wf_moss_pad",     (0.048, 0.122, 0.036), (0.132, 0.252, 0.070), 0.90, 0.50),
        ("wf_crack_dark",   (0.024, 0.022, 0.020), (0.052, 0.048, 0.042), 0.94, 0.40),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.015, 0.016, 0.018, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Builder (Tritons, Octopus, Celestial Globe, U-Trough Slides!)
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

    def rock(self, mk, cx, cy, cz, rx, ry, rz, seed=1, pointy_bottom=False):
        r = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
        for v in b2.verts:
            p = v.co
            n = 0.78 + 0.24 * math.sin(p.x * 3.3 + seed) * math.cos(p.y * 2.9 - seed * 0.7) + 0.14 * r.uniform(-1, 1)
            if pointy_bottom and p.z < 0.0:
                taper = max(0.18, 1.0 + p.z * 0.85)
                v.co = Vector((p.x * rx * n * taper, p.y * ry * n * taper, p.z * rz * 1.45))
            else:
                v.co = Vector((p.x * rx * n, p.y * ry * n, p.z * rz * (n if p.z > -0.2 else 0.65)))
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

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

    def iron_railing(self, p0, p1, z0, h=0.44):
        v0, v1 = Vector((p0[0], p0[1], z0)), Vector((p1[0], p1[1], z0))
        d = v1 - v0
        L = d.length
        if L < 0.12:
            return
        self.strut("iron_forged", (p0[0], p0[1], z0 + h), (p1[0], p1[1], z0 + h), radius=0.024, segs=5)
        self.strut("iron_forged", (p0[0], p0[1], z0 + 0.08), (p1[0], p1[1], z0 + 0.08), radius=0.018, segs=5)
        nb = max(2, int(L / 0.22))
        for i in range(nb + 1):
            t = i / nb
            bp = v0.lerp(v1, t)
            self.strut("iron_forged", (bp.x, bp.y, z0), (bp.x, bp.y, z0 + h), radius=0.014, segs=4)

    def staircase(self, x0, y0, z0, x1, y1, z1, width=1.15, steps=8):
        horiz = Vector((x1 - x0, y1 - y0, 0.0))
        L = horiz.length
        yaw = math.atan2(horiz.y, horiz.x)
        right = Vector((-horiz.y, horiz.x, 0.0)).normalized()
        dz = (z1 - z0) / steps
        dl = L / steps
        for i in range(steps):
            t = (i + 0.5) / steps
            sp = Vector((x0 + horiz.x * t, y0 + horiz.y * t, z0))
            hc = (i + 1) * dz + 0.10
            self.box("granite_paving" if i % 2 == 0 else "granite_carved",
                     sp.x, sp.y, z0 + hc * 0.5 - 0.04, dl + 0.05, width, hc, rot=(0, 0, yaw), bevel=0.010)
        pitch = math.atan2(z1 - z0, L)
        diag = math.hypot(L, z1 - z0)
        mid = Vector((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))
        for sgn in (-1.0, 1.0):
            off = right * (sgn * (width * 0.5 + 0.10))
            for i in range(steps):
                t = (i + 0.5) / steps
                cp = Vector((x0 + horiz.x * t, y0 + horiz.y * t, z0)) + off
                ch = (i + 1) * dz + 0.24
                self.box("granite_plinth", cp.x, cp.y, z0 + ch * 0.5, dl + 0.04, 0.16, ch, rot=(0, 0, yaw), bevel=0.010)
            rm_p = mid + off + Vector((0, 0, 0.36))
            self.box("granite_carved", rm_p.x, rm_p.y, rm_p.z, diag + 0.15, 0.20, 0.08, rot=(0, -pitch, yaw), bevel=0.012)

    def sun_lounger(self, cx, cy, z0, yaw=0.0):
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def bx(mk, lx, ly, lz, sx, sy, sz, rot_l=(0, 0, 0)):
            wp = Vector((cx, cy, z0)) + rm @ Vector((lx, ly, lz))
            self.box(mk, wp.x, wp.y, wp.z, sx, sy, sz, rot=(rot_l[0], rot_l[1], rot_l[2] + yaw), bevel=0.008)
        bx("varnished_teak", 0, 0.0, 0.18, 0.44, 0.98, 0.05)
        bx("varnished_teak", 0, 0.42, 0.34, 0.42, 0.42, 0.05, rot_l=(-0.55, 0, 0))
        for sx in (-0.18, 0.18):
            for sy in (-0.38, 0.34):
                bx("varnished_teak", sx, sy, 0.09, 0.04, 0.04, 0.18)

    def park_lantern(self, cx, cy, z_base):
        self.lathe("iron_forged", cx, cy, z_base, [(0.085, 0.0), (0.045, 0.22), (0.032, 0.88), (0.054, 0.94)], segs=8)
        self.cyl("lantern_glow", cx, cy, z_base + 1.07, 0.062, 0.080, 0.22, segs=6)
        self.cyl("verdigris_copper", cx, cy, z_base + 1.23, 0.12, 0.015, 0.12, segs=6)

    def armillary_astrolabe(self, cx, cy, z0, scale=1.0):
        """Ornate tarnished-brass armillary celestial astrolabe on carved pedestal (seen in Breakout 01 & left terrace!)."""
        self.box("granite_carved", cx, cy, z0 + 0.18 * scale, 0.46 * scale, 0.46 * scale, 0.36 * scale, bevel=0.014)
        self.cyl("brass_aged", cx, cy, z0 + 0.42 * scale, 0.14 * scale, 0.06 * scale, 0.18 * scale, segs=10)
        rc = z0 + 0.78 * scale
        r_a = 0.28 * scale
        for rot_r in ((0, 0, 0), (math.pi * 0.5, 0, 0), (math.pi * 0.5, 0, math.pi * 0.5), (0.65, 0.42, 0)):
            rm = Euler(rot_r, 'XYZ').to_matrix()
            pts = [Vector((cx, cy, rc)) + rm @ Vector((math.cos(2 * math.pi * i / 20) * r_a, math.sin(2 * math.pi * i / 20) * r_a, 0)) for i in range(20)]
            self.tube("brass_bright", pts, radius=0.022 * scale, segs=6, closed=True)
        self.sphere("brass_bright", cx, cy, rc, 0.075 * scale, segs=8, rings=6)

    def sculpt_triton_statue(self, cx, cy, z0, yaw=0.0, trident_side=1.0, scale=1.0):
        """Towering Carved Stone Poseidon/Triton Merman Statue holding a tall Bronze Trident (Breakout 01!)."""
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))
        def sp(mk, lx, ly, lz, rad, sx=1, sy=1, sz=1, rx=0, ry=0, rz=0):
            p = tp(lx, ly, lz)
            self.sphere(mk, p.x, p.y, p.z, rad * scale, sx=sx, sy=sy, sz=sz, segs=12, rings=8, rot=(rx, ry, rz + yaw))
        # Stepped plinth pedestal
        self.box("granite_plinth", cx, cy, z0 + 0.34 * scale, 1.24 * scale, 1.24 * scale, 0.68 * scale, rot=(0, 0, yaw), bevel=0.025)
        self.box("granite_carved", cx, cy, z0 + 0.74 * scale, 1.06 * scale, 1.06 * scale, 0.16 * scale, rot=(0, 0, yaw), bevel=0.018)
        # Sculpted coiled merman scaly tail base (Z_local = 0.82..1.72)
        tail_pts = [tp(0.32 * trident_side, 0.25, 0.90), tp(0.45 * trident_side, -0.05, 1.02),
                    tp(0.18 * trident_side, -0.28, 1.16), tp(-0.18 * trident_side, -0.10, 1.38),
                    tp(0.0, 0.02, 1.72)]
        self.tube("statue_stone", tail_pts, radius=lambda t: (0.14 + 0.18 * t) * scale, segs=10)
        # Flaring tail fluke fin
        sp("statue_stone", 0.38 * trident_side, 0.35, 0.95, 0.24, sx=1.2, sy=0.45, sz=0.95)
        # Muscular humanoid Sea-God torso, broad shoulders, sea-cloak & bearded crowned head!
        sp("statue_stone",  0.00, 0.00, 1.98, 0.30, sx=1.12, sy=0.78, sz=1.22)  # abdomen/hips
        sp("statue_stone",  0.00, 0.02, 2.34, 0.38, sx=1.26, sy=0.84, sz=1.08)  # heroic broad chest
        sp("statue_stone", -0.34 * trident_side, 0.06, 2.36, 0.20, sx=0.9, sy=1.1, sz=1.35)  # draped sea-cloak shoulder
        sp("statue_stone",  0.00, 0.00, 2.86, 0.22, sx=0.92, sy=1.02, sz=1.15)  # head
        sp("statue_stone",  0.00, -0.14, 2.68, 0.16, sx=0.95, sy=0.75, sz=1.32) # flowing stone beard!
        # Sea-crown horns/crest
        for sgn in (-1.0, 1.0):
            self.tube("statue_stone", [tp(sgn * 0.12, 0.0, 3.00), tp(sgn * 0.24, 0.02, 3.24)], radius=lambda t: (0.048 * (1 - 0.65 * t)) * scale, segs=6)
        # Raised arm gripping Trident + opposite commanding arm
        s_t = trident_side
        hand_p = tp(s_t * 0.62, -0.16, 2.52)
        self.tube("statue_stone", [tp(s_t * 0.36, 0.0, 2.48), tp(s_t * 0.56, -0.05, 2.32), hand_p], radius=0.115 * scale, segs=8)
        self.tube("statue_stone", [tp(-s_t * 0.36, 0.0, 2.46), tp(-s_t * 0.44, -0.14, 2.15), tp(-s_t * 0.26, -0.26, 1.98)], radius=0.11 * scale, segs=8)
        # Tall Tarnished-Bronze 3-Pronged Poseidon Trident!
        tr_bot = tp(s_t * 0.62, -0.16, 0.88)
        tr_top = tp(s_t * 0.62, -0.16, 3.55)
        self.strut("brass_aged", tr_bot, tr_top, radius=0.042 * scale, segs=8)
        self.strut("brass_bright", tp(s_t * 0.62 - 0.26, -0.16, 3.52), tp(s_t * 0.62 + 0.26, -0.16, 3.52), radius=0.036 * scale, segs=6)
        for dx_p, dh_p in ((-0.26, 0.58), (0.0, 0.72), (0.26, 0.58)):
            self.tube("brass_bright", [tp(s_t * 0.62 + dx_p, -0.16, 3.52), tp(s_t * 0.62 + dx_p * 1.12, -0.16, 3.52 + dh_p)],
                      radius=lambda t: (0.036 * (1.0 - 0.82 * t)) * scale, segs=6)

    def spiral_water_slide(self, cx, cy, z_top, z_bot, r_helix, a_start, a_turns, clockwise=True):
        """Sweeping U-shaped open trough Oxidized-Verdigris Copper Spiral Water Slide (Breakout 03!)."""
        n_s = 72
        sgn = -1.0 if clockwise else 1.0
        spine = []
        for i in range(n_s):
            t = i / (n_s - 1)
            a = a_start + sgn * t * a_turns * 2.0 * math.pi
            # Smooth gentle launch -> steady spiral -> dramatic flared splash exit!
            z = z_top - (z_top - z_bot) * (t ** 1.05)
            r = r_helix * (1.0 + 0.18 * (t ** 3))
            spine.append(Vector((cx + math.cos(a) * r, cy + math.sin(a) * r, z)))
        # Extend final straight splash-out runout chute by 0.65m into lower lagoon!
        end_dir = (spine[-1] - spine[-2])
        end_dir.z = -0.15
        end_dir.normalize()
        for k in range(1, 7):
            spine.append(spine[-1] + end_dir * 0.14)

        # Build open semicircular U-shaped copper trough + turquoise inner water lining + brass rolled lips!
        u_segs = 9
        w_rad = 0.44
        b_copper = bmesh.new()
        b_water  = bmesh.new()
        outer_rings, inner_rings, water_rings = [], [], []
        lip_l, lip_r = [], []
        for i, p in enumerate(spine):
            tang = (spine[min(len(spine) - 1, i + 1)] - spine[max(0, i - 1)]).normalized()
            side = tang.cross(Vector((0, 0, 1)))
            side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
            up = side.cross(tang).normalized()
            o_ring, i_ring, w_ring = [], [], []
            for k in range(u_segs):
                # Semicircle from -pi*0.92 to -pi*0.08 (open at top!)
                phi = -math.pi * (0.06 + 0.88 * (k / (u_segs - 1)))
                cs, sn = math.cos(phi), math.sin(phi)
                o_pt = p + side * (cs * (w_rad + 0.065)) + up * (sn * (w_rad + 0.065))
                i_pt = p + side * (cs * w_rad)           + up * (sn * w_rad)
                o_ring.append(b_copper.verts.new(o_pt))
                i_ring.append(b_copper.verts.new(i_pt))
                if 1 <= k <= u_segs - 2:
                    w_ring.append(b_water.verts.new(p + side * (cs * (w_rad - 0.02)) + up * (sn * (w_rad - 0.02) + 0.03)))
                if k == 0:
                    lip_r.append(o_pt)
                if k == u_segs - 1:
                    lip_l.append(o_pt)
            outer_rings.append(o_ring)
            inner_rings.append(i_ring)
            water_rings.append(w_ring)

        for i in range(len(spine) - 1):
            for k in range(u_segs - 1):
                b_copper.faces.new((outer_rings[i][k], outer_rings[i + 1][k], outer_rings[i + 1][k + 1], outer_rings[i][k + 1]))
                b_copper.faces.new((inner_rings[i][k + 1], inner_rings[i + 1][k + 1], inner_rings[i + 1][k], inner_rings[i][k]))
            # Cap top rim walls
            b_copper.faces.new((outer_rings[i][0], inner_rings[i][0], inner_rings[i + 1][0], outer_rings[i + 1][0]))
            b_copper.faces.new((inner_rings[i][-1], outer_rings[i][-1], outer_rings[i + 1][-1], inner_rings[i + 1][-1]))
            for k in range(len(water_rings[i]) - 1):
                b_water.faces.new((water_rings[i][k + 1], water_rings[i + 1][k + 1], water_rings[i + 1][k], water_rings[i][k]))

        bmesh.ops.recalc_face_normals(b_copper, faces=b_copper.faces[:])
        bmesh.ops.recalc_face_normals(b_water,  faces=b_water.faces[:])
        self._add(b_copper, "verdigris_copper", smooth=True)
        self._add(b_water,  "lagoon_water",     smooth=True)
        # Rolled tarnished-brass rim rails along BOTH edges of the copper chute!
        self.tube("brass_aged", lip_l, radius=0.042, segs=6)
        self.tube("brass_aged", lip_r, radius=0.042, segs=6)
        # Structural forged-iron support brackets anchoring spiral turns to central stone column & lagoon floor!
        for i in range(8, len(spine) - 8, 12):
            sp = spine[i]
            self.strut("iron_forged", (cx, cy, sp.z - 0.45), (sp.x, sp.y, sp.z - 0.42), radius=0.048, segs=6)
            self.strut("iron_forged", (sp.x, sp.y, sp.z - 0.45), (sp.x, sp.y, 0.85), radius=0.042, segs=6)
        return spine


# ---------------------------------------------------------------------------
# 3. Build Complete Atlantis v2 Scene (Static Palace + 3 Floating Islet Actors)
# ---------------------------------------------------------------------------
ISLET_POSITIONS = [
    (3.75, 2.75, 5.15),  # Main Moai floating mossy rock islet
    (2.55, 1.95, 4.45),  # Companion brass astrolabe floating islet
    (4.65, 1.85, 5.65),  # Small orbiting mossy rock shard
]


def build_atlantis_actors(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1926)

    Z_LOWER_WATER = 0.92
    Z_PROM        = 1.26
    Z_UPPER_WATER = 2.52
    Z_UPPER_DECK  = 2.68
    Z_TEMPLE      = 3.18

    # =========================================================================
    # A. TIERED COASTAL BASALT CLIFF & GRANITE LAGOON FOUNDATION (X,Y in [-5.88, +5.88])
    # =========================================================================
    # Submerged basalt & mossy base slab + REAR granite plinth (LEAVING FRONT LOWER LAGOON 100% OPEN WATER!)
    hb.box("basalt_wet",     0.0,  0.0,  0.22, 11.76, 11.76, 0.44, bevel=0.04)
    hb.box("granite_plinth", 0.0,  2.05, 0.78, 11.44,  7.20, 0.86, bevel=0.04)
    # Wide OPEN Lower Turquoise Lagoon Splash Pool right under waterfall & BOTH spiral water slides!
    hb.box("lagoon_water",   0.55, -3.25, Z_LOWER_WATER, 6.85, 3.85, 0.22, bevel=0.01)

    # Lower Perimeter Promenade Walkways framing the OPEN Lower Turquoise Splash Lagoon
    hb.box("granite_paving",  0.55, -5.42, 0.86, 8.85, 0.76, 0.78, bevel=0.025)  # Front seawall walkway
    hb.box("granite_paving", -4.35, -3.05, 0.86, 2.85, 5.45, 0.78, bevel=0.025)  # Left cliff promenade
    hb.box("granite_paving",  4.85, -2.85, 0.86, 1.98, 5.85, 0.78, bevel=0.025)  # Right boardwalk terrace

    # Grand Front-Right Entrance Stone Staircase descending from front promenade!
    for si in range(4):
        hb.box("granite_carved", 1.35, -5.78 - si * 0.16, 1.05 - si * 0.22, 2.65 + si * 0.18, 0.26, 0.24, bevel=0.012)

    # Dramatic Weathered Coastal Basalt Cliff Outcrops hugging Left, Rear & Right edges!
    for cx_r, cy_r, cz_r, rx, ry, rz, sd in (
        (-5.72, -5.15, 0.75, 1.15, 1.25, 0.95, 101), (-5.85, -1.85, 1.15, 1.05, 1.65, 1.35, 102),
        (-5.78,  2.15, 1.55, 1.18, 1.85, 1.65, 103), (-5.55,  5.45, 1.65, 1.35, 1.25, 1.75, 104),
        (-2.25, -5.65, 0.65, 1.35, 0.85, 0.78, 105), ( 5.55, -4.95, 0.72, 1.15, 1.15, 0.85, 106),
        ( 5.82, -0.85, 1.10, 1.02, 1.75, 1.25, 107), ( 5.65,  3.45, 1.45, 1.25, 1.65, 1.55, 108),
        ( 1.85,  5.72, 1.55, 2.25, 0.95, 1.65, 109), (-1.85,  5.72, 1.75, 2.35, 0.95, 1.85, 110),
    ):
        hb.rock("basalt_wet",   cx_r, cy_r, cz_r, rx, ry, rz, seed=sd)
        hb.rock("granite_moss", cx_r * 0.97, cy_r * 0.97, cz_r + rz * 0.42, rx * 0.72, ry * 0.72, rz * 0.34, seed=sd + 30)

    # Upper Raised Lagoon & Palace Terrace Deck (Z = 2.68, spanning rear half Y in [-1.5, +5.6])
    hb.box("granite_plinth", -0.15, 2.05, 1.82, 10.65, 6.85, 1.62, bevel=0.03)
    hb.box("granite_paving", -0.15, 2.05, Z_UPPER_DECK - 0.04, 10.85, 7.05, 0.12, bevel=0.02)

    # Curved Circular Upper Turquoise Infinity Lagoon Pool (center (-0.25, -0.05), R = 2.55, Z_water = 2.52!)
    px_u, py_u = -0.25, -0.05
    hb.cyl("granite_carved", px_u, py_u, 2.62, 2.86, 2.86, 0.32, segs=36)
    hb.cyl("lagoon_water",   px_u, py_u, Z_UPPER_WATER + 0.24, 2.56, 2.56, 0.08, segs=36)
    # Molded upper pool coping ring with wide front-center WEIR WATERFALL notch!
    for i in range(32):
        a = 2 * math.pi * i / 32.0
        # Leave front-center waterfall weir opening facing toward lower lagoon (around a = -1.25 rad!)
        if -1.55 < a < -0.95 or (2 * math.pi - 1.55 < a < 2 * math.pi - 0.95):
            continue
        rx_p = px_u + math.cos(a) * 2.72
        ry_p = py_u + math.sin(a) * 2.72
        hb.box("granite_carved", rx_p, ry_p, 2.86, 0.32, 0.56, 0.28, rot=(0, 0, a), bevel=0.016)

    # WIDE CENTRAL WEIR WATERFALL STONE FLUME & CURVED MULTI-STREAM FOAMING CURTAIN!
    wf_x, wf_y = 0.65, -2.25
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", wf_x + sgn * 0.72, wf_y + 0.12, 1.98, 0.34, 0.82, 1.75, rot=(0, 0, 0.28), bevel=0.018)
    hb.box("lagoon_water", wf_x, wf_y + 0.18, 2.62, 1.18, 0.62, 0.14, rot=(0, 0, 0.28), bevel=0.01)
    # Sculpted curved cascading waterfall ribbons + churning foam splash plume in lower lagoon!
    wf_rm = Euler((0, 0, 0.28), 'XYZ').to_matrix()
    for si in range(7):
        lx_s = -0.46 + si * (0.92 / 6.0)
        arc_wf = []
        for k in range(10):
            t = k / 9.0
            lp = Vector((lx_s, 0.08 - t * 0.42 - 0.12 * math.sin(t * math.pi), 2.66 - (2.66 - Z_LOWER_WATER) * (t ** 1.35)))
            arc_wf.append(Vector((wf_x, wf_y, 0.0)) + wf_rm @ lp)
        hb.tube("water_foam" if si % 2 == 0 else "lagoon_water", arc_wf, radius=lambda t: 0.085 + 0.035 * t, segs=6)
    for fi in range(5):
        fp = Vector((wf_x, wf_y, 0.0)) + wf_rm @ Vector((-0.44 + fi * 0.22, -0.38, Z_LOWER_WATER + 0.12))
        hb.sphere("water_foam", fp.x, fp.y, fp.z, 0.26, sx=1.1, sy=1.1, sz=0.55, segs=9, rings=6)

    # Sweeping Grand Left Terraced Staircase + Mid-Level Lounger Terrace!
    hb.box("granite_plinth", -3.95, -1.65, 1.55, 2.55, 2.45, 0.88, bevel=0.025)
    hb.box("granite_paving", -3.95, -1.65, 2.02, 2.68, 2.58, 0.08, bevel=0.018)
    hb.staircase(-3.85, -4.45, Z_PROM, -3.85, -2.85, 2.02, width=1.25, steps=6)
    hb.staircase(-3.25,  0.35, 2.02,   -2.45,  1.25, Z_TEMPLE, width=1.18, steps=7)
    # Right side walkway stairs up to right slide terrace
    hb.staircase( 4.65, -4.35, Z_PROM,  4.65, -2.15, Z_UPPER_DECK, width=1.12, steps=8)

    # 1920s Resort Wrought-Iron Perimeter Railings (strictly grounded on actual deck elevation!)
    hb.iron_railing((-5.45, -5.25), (-2.65, -5.25), Z_PROM, h=0.44)
    hb.iron_railing(( 2.95, -5.25), ( 5.45, -5.25), Z_PROM, h=0.44)
    hb.iron_railing((-5.25, -2.85), (-5.25, -0.45), 2.04, h=0.44)
    hb.iron_railing(( 5.45, -2.10), ( 5.45,  2.15), Z_UPPER_DECK, h=0.44)
    hb.iron_railing(( 5.45, -5.25), ( 5.45, -4.25), Z_PROM, h=0.44)
    hb.iron_railing(( 1.65,  1.95), ( 4.35,  0.85), Z_UPPER_DECK, h=0.44)

    for lx_l, ly_l, lz_l, yw_l in (
        (-4.55, -1.15, 2.06, 0.35), (-3.85, -1.55, 2.06, 0.35), (-3.25, -1.95, 2.06, 0.35),
        ( 2.35,  1.25, Z_UPPER_DECK, -0.45), ( 3.05,  0.88, Z_UPPER_DECK, -0.45), ( 3.72,  0.52, Z_UPPER_DECK, -0.45),
    ):
        hb.sun_lounger(lx_l, ly_l, lz_l, yaw=yw_l)

    for lx_p, ly_p, lz_p in (
        (-2.65, -5.18, Z_PROM), ( 0.15, -5.18, Z_PROM), ( 2.85, -5.18, Z_PROM),
        (-4.85, -2.55, 2.04),   ( 5.25, -2.15, Z_UPPER_DECK), ( 4.85, 0.95, Z_UPPER_DECK),
        (-3.65,  0.85, Z_UPPER_DECK), ( 1.55, 2.25, Z_UPPER_DECK),
    ):
        hb.park_lantern(lx_p, ly_p, lz_p)

    # Classic Brass Armillary Astrolabe overlooking the upper lagoon on the left!
    hb.armillary_astrolabe(-3.05, -0.45, Z_UPPER_DECK, scale=0.95)

    # =========================================================================
    # B. BREAKOUT 01: ANCIENT ATLANTEAN TEMPLE & TWIN POSEIDON/TRITON STATUES!
    # =========================================================================
    tx, ty, tz, t_yaw = -2.15, 3.25, Z_TEMPLE, -0.18
    t_rm = Euler((0, 0, t_yaw), 'XYZ').to_matrix()
    def tp_t(lx, ly, lz):
        return Vector((tx, ty, tz)) + t_rm @ Vector((lx, ly, lz))

    # Stepped 3-tier Classical Limestone Stylobate Platform
    for ti, (sw, sd, sh) in enumerate(((4.85, 3.65, 0.26), (4.45, 3.25, 0.24), (4.10, 2.90, 0.22))):
        p = tp_t(0, 0, ti * 0.23 + 0.12)
        hb.box("granite_carved" if ti == 2 else "granite_plinth", p.x, p.y, p.z, sw, sd, sh, rot=(0, 0, t_yaw), bevel=0.018)
    z_col_base = 0.70

    # Inner Sanctuary Cella Walls with Deep Warm Glowing Temple Doorway!
    pc = tp_t(0, 0.15, z_col_base + 1.05)
    hb.box("granite_plinth", pc.x, pc.y, pc.z, 2.55, 1.65, 2.10, rot=(0, 0, t_yaw), bevel=0.020)
    pd = tp_t(0, -0.68, z_col_base + 0.82)
    hb.box("void_dark",      pd.x, pd.y, pd.z, 0.92, 0.14, 1.62, rot=(0, 0, t_yaw), bevel=0.0)
    pg = tp_t(0, -0.64, z_col_base + 0.86)
    hb.box("lantern_glow",   pg.x, pg.y, pg.z, 0.56, 0.08, 1.25, rot=(0, 0, t_yaw), bevel=0.0)

    # 16 Fluted Classical Limestone Columns around Temple Peristyle!
    col_coords = []
    for ix in range(6):
        cx_l = -1.78 + ix * (3.56 / 5.0)
        col_coords.append((cx_l, -1.20))
        col_coords.append((cx_l,  1.20))
    for iy in (-0.42, 0.42):
        col_coords.append((-1.78, iy))
        col_coords.append(( 1.78, iy))
    for clx, cly in col_coords:
        cb = tp_t(clx, cly, z_col_base)
        hb.box("granite_carved", cb.x, cb.y, cb.z + 0.06, 0.34, 0.34, 0.12, rot=(0, 0, t_yaw), bevel=0.010)
        hb.cyl("granite_carved", cb.x, cb.y, cb.z + 1.12, 0.145, 0.122, 2.02, segs=12)
        hb.box("granite_carved", cb.x, cb.y, cb.z + 2.16, 0.36, 0.36, 0.12, rot=(0, 0, t_yaw), bevel=0.012)

    # Classical Architrave Entablature, Carved Frieze & Sculpted Triangular Pediment!
    pe = tp_t(0, 0, z_col_base + 2.38)
    hb.box("granite_carved", pe.x, pe.y, pe.z, 4.18, 2.86, 0.34, rot=(0, 0, t_yaw), bevel=0.018)
    # Sculpted Front & Rear Pediment Gables + Oxidized Verdigris Copper Roof!
    for sy_p in (-1.38, 1.38):
        for sgn in (-1.0, 1.0):
            pr = tp_t(sgn * 1.05, sy_p, z_col_base + 2.84)
            hb.box("granite_carved", pr.x, pr.y, pr.z, 2.25, 0.24, 0.16, rot=(0, sgn * 0.26, t_yaw), bevel=0.012)
    # Recessed tympanum + carved oceanic wave & trident pediment relief!
    pt_t = tp_t(0, -1.32, z_col_base + 2.72)
    hb.box("granite_plinth", pt_t.x, pt_t.y, pt_t.z, 3.15, 0.14, 0.42, rot=(0, 0, t_yaw), bevel=0.010)
    for sgn in (-1.0, 1.0):
        w_pts = [tp_t(0.0, -1.42, z_col_base + 2.82), tp_t(sgn * 0.55, -1.44, z_col_base + 2.74), tp_t(sgn * 1.15, -1.42, z_col_base + 2.66)]
        hb.tube("granite_carved", w_pts, radius=lambda t: 0.068 * (1 - 0.5 * t), segs=7)
    # Verdigris Copper Pitched Temple Roof + Grand Ribbed Oxidized-Verdigris Dome!
    for sgn in (-1.0, 1.0):
        pr_f = tp_t(sgn * 1.02, 0.0, z_col_base + 2.82)
        hb.box("verdigris_copper", pr_f.x, pr_f.y, pr_f.z, 2.24, 2.72, 0.12, rot=(0, sgn * 0.26, t_yaw), bevel=0.010)
    dp = tp_t(0.0, 0.05, z_col_base + 2.85)
    hb.cyl("granite_carved", dp.x, dp.y, dp.z + 0.18, 1.28, 1.24, 0.36, segs=20)
    dome_prof = [(1.28, 0.0), (1.24, 0.22), (1.08, 0.54), (0.82, 0.84), (0.46, 1.06), (0.14, 1.18), (0.04, 1.22)]
    hb.lathe("verdigris_copper", dp.x, dp.y, dp.z + 0.36, dome_prof, segs=20)
    for k in range(12):
        a = 2 * math.pi * k / 12.0
        hb.tube("bronze_aged", [(dp.x + math.cos(a) * (rr + 0.02), dp.y + math.sin(a) * (rr + 0.02), dp.z + 0.36 + dz) for rr, dz in dome_prof], radius=0.024, segs=5)
    hb.cyl("brass_bright", dp.x, dp.y, dp.z + 1.72, 0.10, 0.02, 0.38, segs=8)
    # Feeder waterfall spilling from temple forecourt into the upper circular lagoon!
    hb.box("water_foam", -1.95, 1.48, 2.88, 0.72, 0.22, 0.72, rot=(0.24, 0, -0.35), bevel=0.02)

    # TWIN MONUMENTAL VOXEL-SCULPTED GRECO-ROMAN POSEIDON / TRITON SENTINEL STATUES (Breakout 01!)
    sculpt_classical_poseidon(hb, -4.85, 1.55, 2.38, yaw= 0.32, trident_side= 1.0, scale=1.20)
    sculpt_classical_poseidon(hb,  1.95, 3.65, 2.68, yaw=-0.38, trident_side=-1.0, scale=1.20)

    # =========================================================================
    # C. BREAKOUT 02 HERO: COLOSSAL BRONZE OCTOPUS PERCHED ON CELESTIAL GLOBE!
    #    Center at (px_u = -0.25, py_u = -0.05), Globe center Z = 4.68, R = 1.38!
    # =========================================================================
    gx_o, gy_o, gz_o = px_u, py_u, 4.68
    R_globe = 1.38

    # Stepped circular wet stone fountain plinth & brass fluted chalice cradle beneath the globe
    hb.cyl("granite_carved", gx_o, gy_o, 2.78, 1.45, 1.25, 0.56, segs=24)
    hb.cyl("bronze_aged",    gx_o, gy_o, 3.22, 0.96, 1.18, 0.42, segs=20)
    # Preview foaming waterfall veil pouring radially off the globe cradle into upper pool!
    for k in range(10):
        a = 2 * math.pi * k / 10.0
        hb.tube("water_foam", [
            (gx_o + math.cos(a) * 1.02, gy_o + math.sin(a) * 1.02, 3.36),
            (gx_o + math.cos(a) * 1.24, gy_o + math.sin(a) * 1.24, 2.98),
            (gx_o + math.cos(a) * 1.36, gy_o + math.sin(a) * 1.36, 2.66),
        ], radius=0.046, segs=6)
    hb.cyl("water_foam", gx_o, gy_o, 2.68, 1.56, 1.42, 0.05, segs=24)

    # CELESTIAL WORLD GLOBE: Procedural Engraved Golden Continents + Verdigris Ocean + Brass Meridian Hoops!
    hb.sphere("globe_ocean", gx_o, gy_o, gz_o, R_globe, segs=36, rings=24)
    # Engraved brass celestial equator & 4 meridian latitude/longitude hoops!
    for m_ang in (0.0, math.pi * 0.25, math.pi * 0.5, math.pi * 0.75):
        pts_m = [(gx_o + math.cos(m_ang) * math.cos(2 * math.pi * i / 36) * (R_globe + 0.028),
                  gy_o + math.sin(m_ang) * math.cos(2 * math.pi * i / 36) * (R_globe + 0.028),
                  gz_o + math.sin(2 * math.pi * i / 36) * (R_globe + 0.028)) for i in range(36)]
        hb.tube("brass_bright", pts_m, radius=0.024, segs=6, closed=True)
    pts_eq = [(gx_o + math.cos(2 * math.pi * i / 36) * (R_globe + 0.032),
               gy_o + math.sin(2 * math.pi * i / 36) * (R_globe + 0.032), gz_o) for i in range(36)]
    hb.tube("brass_bright", pts_eq, radius=0.030, segs=6, closed=True)

    # COLOSSAL VOXEL-SCULPTED BRONZE OCTOPUS PERCHED ATOP THE CELESTIAL GLOBE (Breakout 02!)
    sculpt_bronze_octopus(hb, gx_o, gy_o, gz_o, R_globe)

    # =========================================================================
    # D. BREAKOUT 03: TWIN 1920s RESORT LAUNCH PAVILIONS & SPIRAL WATER SLIDES!
    # =========================================================================
    def build_launch_pavilion(px, py, z_fl, z_deck):
        # Heavy rusticated stone masonry base pier + corner buttresses
        hb.box("granite_plinth", px, py, 0.5 * (z_fl + z_deck), 1.48, 1.48, z_deck - z_fl, bevel=0.025)
        hb.box("granite_carved", px, py, z_deck + 0.06, 1.62, 1.62, 0.14, bevel=0.016)
        # 4 Varnished-Teak Corner Posts + Diagonal Knee Braces + Teak Guardrail!
        for sx in (-0.64, 0.64):
            for sy in (-0.64, 0.64):
                hb.cyl("varnished_teak", px + sx, py + sy, z_deck + 0.82, 0.062, 0.056, 1.45, segs=8)
                hb.strut("varnished_teak", (px + sx, py + sy, z_deck + 1.24), (px + sx * 0.55, py + sy * 0.55, z_deck + 1.52), radius=0.032)
        for p_a, p_b in (((px - 0.64, py - 0.64), (px + 0.64, py - 0.64)),
                         ((px - 0.64, py + 0.64), (px + 0.64, py + 0.64)),
                         ((px - 0.64, py - 0.64), (px - 0.64, py + 0.64)),
                         ((px + 0.64, py - 0.64), (px + 0.64, py + 0.64))):
            hb.iron_railing(p_a, p_b, z_deck + 0.12, h=0.46)
        # Flared 1920s Resort Hipped Teak/Terracotta Pagoda Roof + Brass Spire!
        roof_prof = [(1.18, 0.0), (0.86, 0.24), (0.48, 0.52), (0.14, 0.78), (0.04, 0.84)]
        hb.lathe("teak_roof", px, py, z_deck + 1.52, roof_prof, segs=4, rot=(0, 0, math.pi * 0.25), smooth=False)
        hb.cyl("brass_aged", px, py, z_deck + 2.48, 0.05, 0.01, 0.28, segs=6)
        hb.sphere("lantern_glow", px, py, z_deck + 1.28, 0.10, segs=8, rings=6)

    # Left Launch Tower & Left Spiral Oxidized-Verdigris Copper Water Slide!
    build_launch_pavilion(-2.35, -2.95, Z_PROM - 0.35, 2.58)
    # Central stone aqueduct core pillar for left spiral slide
    hb.cyl("granite_plinth", -1.45, -3.55, 1.85, 0.38, 0.34, 2.45, segs=12)
    slide_left = hb.spiral_water_slide(-1.45, -3.55, z_top=2.92, z_bot=1.18, r_helix=0.98, a_start=2.45, a_turns=1.42, clockwise=True)

    # Right Launch Tower & Right Spiral Oxidized-Verdigris Copper Water Slide!
    build_launch_pavilion( 3.85, -0.85, Z_PROM - 0.35, 2.85)
    hb.cyl("granite_plinth",  2.95, -2.35, 1.85, 0.38, 0.34, 2.55, segs=12)
    slide_right = hb.spiral_water_slide( 2.95, -2.35, z_top=3.18, z_bot=1.18, r_helix=0.96, a_start=1.15, a_turns=1.28, clockwise=False)

    # Splash foam plumes at both slide exits in lower lagoon!
    for sl_end in (slide_left[-1], slide_right[-1]):
        hb.cyl("water_foam", sl_end.x, sl_end.y, Z_LOWER_WATER + 0.10, 0.56, 0.28, 0.12, segs=14)

    # Materialize Static Palace Mesh FIRST & apply BVHTree Weathering (Ivy, Cracks, Moss, Ferns)!
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    static_mesh = bpy.data.meshes.new("Atlantis_Static_Mesh")
    hb.bm.to_mesh(static_mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        static_mesh.materials.append(mats[mk])
    static_obj = bpy.data.objects.new("Atlantis_Static", static_mesh)
    bpy.context.collection.objects.link(static_obj)

    dec = WeatheringDecorator(static_obj, mats)
    for pts_v, nh, sc_v, sd_v in (
        ([(-5.65, -4.45, 0.45), (-5.55, -2.85, 1.35), (-5.25, -1.45, 2.02)], (-1, 0, 0.25), 1.25, 801),
        ([(-5.55,  0.45, 0.85), (-5.25,  1.65, 1.85), (-4.65,  2.35, 2.45)], (-1, 0, 0.25), 1.22, 802),
        ([(-2.85, -5.45, 0.35), (-1.45, -5.45, 0.88), (-0.45, -5.32, 1.26)], ( 0,-1, 0.25), 1.20, 803),
        ([( 3.45, -5.45, 0.35), ( 4.65, -5.42, 0.95), ( 5.35, -4.85, 1.28)], ( 0,-1, 0.25), 1.20, 804),
        ([( 5.65, -3.55, 0.45), ( 5.58, -1.65, 1.55), ( 5.38,  0.25, 2.65)], ( 1, 0, 0.25), 1.25, 805),
        ([(-3.15, -3.05, 1.28), (-3.12, -2.95, 1.98), (-2.95, -2.55, 2.55)], (-0.7,-0.7, 0.2), 1.12, 806),
        ([(-4.15,  2.45, 2.75), (-3.95,  2.65, 3.35), (-3.55,  2.85, 3.85)], (-0.7,-0.7, 0.2), 1.15, 807),
        ([( 1.25,  2.65, 2.72), ( 1.45,  3.15, 3.25), ( 1.65,  3.45, 3.65)], ( 0.7,-0.7, 0.2), 1.12, 808),
    ):
        dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)
    for pa_c, pb_c, nh_c, w_c, sd_c in (
        ((-4.15, -5.35, 1.18), (-2.85, -5.35, 0.45), ( 0,-1, 0), 0.024, 821),
        (( 3.35, -5.35, 1.15), ( 4.85, -5.35, 0.48), ( 0,-1, 0), 0.024, 822),
        ((-5.25, -2.45, 1.92), (-5.25, -0.95, 1.15), (-1, 0, 0), 0.022, 823),
        (( 5.45, -1.85, 2.45), ( 5.45, -0.25, 1.45), ( 1, 0, 0), 0.022, 824),
    ):
        dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
    for mp_pt, mr, mnh, msd in (
        ((-5.15, -4.95, 1.26), 0.20, (0, 0, 1), 831), (( 5.15, -4.95, 1.26), 0.20, (0, 0, 1), 832),
        ((-4.45, -0.45, 2.02), 0.20, (0, 0, 1), 833), (( 4.95,  0.45, Z_UPPER_DECK), 0.20, (0, 0, 1), 834),
    ):
        dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
    for fx_f, fy_f, fz_f, fsc in (
        (-5.25, -4.85, 1.26, 1.25), (5.25, -4.85, 1.26, 1.25), (-4.75, 0.65, 2.38, 1.20),
        ( 2.65,  3.55, Z_UPPER_DECK, 1.25), (-0.45, 4.45, Z_TEMPLE, 1.20),
    ):
        dec.fern_tuft(fx_f, fy_f, cz=fz_f, scale=fsc, seed=int(abs(fx_f * 17 + fy_f * 9)) + 2)
    dec.commit()

    # =========================================================================
    # E. ANIMATED SUB-ACTORS: 3 MAGICAL LEVITATING MOSSY ROCK ISLETS!
    #    Each centered at local (0,0,0) so Babylon.js bobs & gently turns each one!
    # =========================================================================
    islet_objs = []
    # Islet 0: Main Floating Mossy Rock Island crowned with Carved Atlantean Moai Idol Head!
    i0 = HeroBuilder(mats)
    i0.rock("basalt_wet",   0.0, 0.0, -0.25, 0.72, 0.68, 0.62, seed=901, pointy_bottom=True)
    i0.rock("granite_moss", 0.0, 0.0,  0.14, 0.68, 0.64, 0.22, seed=902)
    # Carved ancient mossy stone Moai / Tiki-Atlantean Idol Head atop the floating islet!
    i0.box("statue_stone", 0.0, 0.0, 0.56, 0.44, 0.42, 0.68, bevel=0.055)
    i0.box("statue_stone", 0.0, -0.20, 0.68, 0.36, 0.14, 0.12, bevel=0.025)  # heavy brow ridge
    i0.box("statue_stone", 0.0, -0.22, 0.54, 0.11, 0.14, 0.24, bevel=0.020)  # long carved nose
    i0.box("void_dark",   -0.11, -0.21, 0.61, 0.08, 0.04, 0.07, bevel=0.0)
    i0.box("void_dark",    0.11, -0.21, 0.61, 0.08, 0.04, 0.07, bevel=0.0)
    i0.box("granite_moss", 0.0, 0.0, 0.90, 0.42, 0.40, 0.10, bevel=0.025)
    bmesh.ops.recalc_face_normals(i0.bm, faces=i0.bm.faces[:])
    m0 = bpy.data.meshes.new("Atlantis_Islet0_Mesh")
    i0.bm.to_mesh(m0); i0.bm.free()
    for mk in i0.mat_list: m0.materials.append(mats[mk])
    o0 = bpy.data.objects.new("Atlantis_Islet0", m0)
    bpy.context.collection.objects.link(o0)
    islet_objs.append(o0)

    # Islet 1: Companion Floating Mossy Spire topped with Delicate Brass Astrolabe!
    i1 = HeroBuilder(mats)
    i1.rock("basalt_wet",   0.0, 0.0, -0.20, 0.52, 0.48, 0.48, seed=911, pointy_bottom=True)
    i1.rock("granite_moss", 0.0, 0.0,  0.10, 0.48, 0.44, 0.18, seed=912)
    i1.armillary_astrolabe(0.0, 0.0, 0.18, scale=0.65)
    bmesh.ops.recalc_face_normals(i1.bm, faces=i1.bm.faces[:])
    m1 = bpy.data.meshes.new("Atlantis_Islet1_Mesh")
    i1.bm.to_mesh(m1); i1.bm.free()
    for mk in i1.mat_list: m1.materials.append(mats[mk])
    o1 = bpy.data.objects.new("Atlantis_Islet1", m1)
    bpy.context.collection.objects.link(o1)
    islet_objs.append(o1)

    # Islet 2: Small Orbiting Mossy Rock Shard!
    i2 = HeroBuilder(mats)
    i2.rock("basalt_wet",   0.0, 0.0, -0.10, 0.34, 0.32, 0.36, seed=921, pointy_bottom=True)
    i2.rock("granite_moss", 0.0, 0.0,  0.08, 0.30, 0.28, 0.12, seed=922)
    bmesh.ops.recalc_face_normals(i2.bm, faces=i2.bm.faces[:])
    m2 = bpy.data.meshes.new("Atlantis_Islet2_Mesh")
    i2.bm.to_mesh(m2); i2.bm.free()
    for mk in i2.mat_list: m2.materials.append(mats[mk])
    o2 = bpy.data.objects.new("Atlantis_Islet2", m2)
    bpy.context.collection.objects.link(o2)
    islet_objs.append(o2)

    anim_meta = {
        "islets": [list(p) for p in ISLET_POSITIONS],
        "slideLeft":  [[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in slide_left],
        "slideRight": [[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in slide_right],
        "weirWaterfall": {"top": [wf_x, wf_y + 0.05, 2.66], "bottom": [wf_x + 0.16, wf_y - 0.30, Z_LOWER_WATER + 0.06], "width": 1.15},
        "globeCenter": [gx_o, gy_o, 3.36, 2.62],
        "upperPool": [px_u, py_u, Z_UPPER_WATER + 0.28],
        "lowerPool": [0.55, -3.15, Z_LOWER_WATER + 0.08],
    }
    with open(os.path.join(BLENDER_DIR, "atlantis_anim_meta.json"), "w", encoding="utf-8") as mf:
        json.dump(anim_meta, mf, separators=(',', ':'))

    return static_obj, islet_objs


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
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts(f"{tex_prefix}-albedo.webp"),
            "bumpTexture": ts(f"{tex_prefix}-normal.webp", 0.90),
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


def bake_and_export_atlantis(static_obj, islet_objs, mats, tex_size=4096):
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

    bake_objs = [static_obj] + islet_objs
    for idx, o in enumerate(islet_objs):
        o.location = (22.0 + idx * 5.0, 0.0, 0.0)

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
    print(f"[ATLANTIS v2] Multi-object 4K Smart UV unwrap done in {time.time() - t0:.2f}s (static_polys={len(static_obj.data.polygons)})")

    ao_size = 1024
    it = bpy.data.images.new("Atl4KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Atl1KAO",  ao_size,  ao_size,  alpha=False, float_buffer=True)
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
        an.inputs['Distance'].default_value = 1.75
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
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.24 + 0.76 * np.power(aov, 1.40)), 0, 1), 1 / 2.05) * 0.90, 0, 0.90)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.06, 1.0), 1.75)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.42 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.38 + 0.62 * gl) * mc_a) * (0.35 + 0.65 * aov), 0, 0.94)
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

    pa = sw(alb, "atlantis-albedo.webp", 90, half=False)
    pn = sw(nrm, "atlantis-normal.webp", 92, half=False)
    ps = sw(spc, "atlantis-spec.webp",   86, half=True)
    pe = sw(emi, "atlantis-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Atlantis_Baked_4K_PBR")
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
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(bm_m)

    # Export static palace + 3 local-origin floating islets!
    for o in islet_objs:
        o.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    vs, ts_n = export_single_babylon(static_obj, os.path.join(MODELS_DIR, "atlantis.babylon"), "atlantis_baked_hero", 6401, "atlantis")
    for idx, o in enumerate(islet_objs):
        export_single_babylon(o, os.path.join(MODELS_DIR, f"atlantis-islet-{idx}.babylon"), f"atlantis_islet_{idx}", 6411 + idx * 10, "atlantis")

    # Place floating islets in hovering sky positions for beauty renders & icon!
    for o, pos in zip(islet_objs, ISLET_POSITIONS):
        o.location = pos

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
    add_l("Sun",  'SUN',  3.5, (1.0, 0.94, 0.84), (13, -15, 17), (46, 12, 34))
    add_l("Fill", 'AREA', 920, (0.66, 0.86, 0.98), (-14, -9, 13), (58, 0, -64), 14.0)
    add_l("Rim",  'AREA', 680, (1.0, 0.85, 0.68), (8, 15, 12), (118, 0, 15), 12.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.07, 0.12, 0.16, 1)
        bg.inputs[1].default_value = 0.72

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 17.8
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 3.0))
    cp = ic + Vector((-14.5, -16.5, 11.2)).normalized() * 34.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-atlantis.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 36
    co.location = Vector((-11.8, -14.8, 9.8))
    co.rotation_euler = (Vector((0.0, 0.0, 2.9)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "atlantis_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 1: Full Colossal Baroque Bronze Octopus on Celestial Globe (head-to-equator unobstructed!)
    cd.lens = 42
    co.location = Vector((-4.5, -6.2, 6.8))
    co.rotation_euler = (Vector((-0.25, -0.05, 5.45)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "atlantis_octopus_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 2: Ancient Temple, Poseidon Statues & Floating Islets!
    cd.lens = 42
    co.location = Vector((-4.8, -4.2, 6.8))
    co.rotation_euler = (Vector((-0.4, 3.0, 4.6)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "atlantis_temple_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 2B: Full Head-to-Plinth Hero Greco-Roman Poseidon Statue Close-Up!
    cd.lens = 42
    co.location = Vector((-7.4, -3.4, 5.2))
    co.rotation_euler = (Vector((-4.85, 1.55, 4.75)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "atlantis_statue_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Close-up 3: Twin Spiral Water Slides & Splash Lagoon!
    co.location = Vector((-0.8, -9.8, 4.9))
    co.rotation_euler = (Vector((0.7, -2.8, 1.9)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "atlantis_slides_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "atlantis.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[ATLANTIS v2 4K COMPLETE in {time.time() - t_start:.1f}s] static=({vs}v,{ts_n}t) + 3 floating islets")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    static_obj, islet_objs = build_atlantis_actors(mats)
    bake_and_export_atlantis(static_obj, islet_objs, mats, tex_size=4096)


if __name__ == "__main__":
    main()
