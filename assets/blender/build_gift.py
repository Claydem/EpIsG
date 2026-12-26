"""Hero Gift Shop 'Сувенирная лавка' (gift, 1x1 tile) — Exact 1:1 Match to assets/concepts/gift-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md:
- Low weathered granite ashlar paving plinth (1x1 footprint: X, Y in [-0.98, +1.02]) with damp mossy skirt,
  staggered beveled curb stones, flagstone grid, and a 3-step front stone entrance staircase
- One-story weathered antique-cream Mediterranean stucco shop with alternating granite corner quoins,
  oxidized verdigris copper corner rainwater downspout, classical cornice & lush 3D climbing coastal ivy
- Breakout 01 (Storefront Display & Curios):
  * Twin projecting varnished mahogany & glass bay display vitrines flanking the recessed shop door,
    warmly lit inside with 3D sculpted curios (brass globes, spiral conch shells, glass bottles, candlesticks)
  * Asymmetric twin canopies matching gift-spec.jpg 1:1: sloped navy-and-cream striped scalloped canvas awning
    over left vitrine + doorway, and faceted hipped oxidized verdigris-copper roof over right vitrine!
  * Recessed varnished-teak shop door with glowing upper pane, coir doormat, carved Eye doorway keystone,
    twin warm brass carriage lanterns, wooden shell crates, curved mahogany 'СУВЕНИРНАЯ ЛАВКА' signboard,
    and HERO triangular gable pediment housing a sculpted 3D Ship's-Wheel + All-Seeing Eye crest!
- Breakout 02 (Hanging Sign & Roof Finial):
  * Forged wrought-iron scrolled wall bracket on front-right corner holding a double-sided mahogany 'CURIOS' sign
  * Aged Mediterranean terracotta hipped barrel-tile roof crowned by a square oxidized verdigris-copper cupola
    and a sculpted tarnished-brass perched OWL FINIAL!
- Breakout 03 (Occult Masonry & Shutter Details):
  * Two warm-glowing side windows on left flank (-X) with hinged oxidized sea-green wooden louvered shutters
  * Rear arched stone lintel with deeply carved granite keystone bearing a Masonic Triangle + All-Seeing Eye!
- 2K Cycles procedural PBR bake (gift-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Gritty Moody Old-Money Coastal Shop!)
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
        tc.location = (-1200, 0)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.018):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Weathered Antique-Cream Mediterranean Stucco Plaster (with damp coastal staining near plinth)
    m, nt, nodes, links, bsdf, tc = make_base("stucco_shop")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=10.0, rough=0.70, dist=0.28)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 26.0, detail=6.0, rough=0.72)
    vor = nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 11.0
    links.new(tc.outputs['Object'], vor.inputs['Vector'])
    mw = nodes.new('ShaderNodeMix')
    mw.data_type = 'FLOAT'
    mw.inputs['Factor'].default_value = 0.34
    links.new(n1.outputs['Fac'], mw.inputs['A'])
    links.new(n2.outputs['Fac'], mw.inputs['B'])
    rw = add_ramp(nodes, links, mw.outputs['Result'], [
        (0.22, (0.20, 0.175, 0.130)),
        (0.50, (0.42, 0.375, 0.295)),
        (0.80, (0.56, 0.510, 0.415)),
        (0.94, (0.62, 0.570, 0.475)),
    ])
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    dmr = nodes.new('ShaderNodeMapRange')
    dmr.clamp = True
    dmr.inputs['From Min'].default_value = 0.22
    dmr.inputs['From Max'].default_value = 0.62
    dmr.inputs['To Min'].default_value = 0.44
    dmr.inputs['To Max'].default_value = 0.0
    links.new(sep.outputs['Z'], dmr.inputs['Value'])
    mdamp = nodes.new('ShaderNodeMix')
    mdamp.data_type = 'RGBA'
    mdamp.inputs['B'].default_value = (0.095, 0.115, 0.072, 1.0)
    links.new(dmr.outputs['Result'], mdamp.inputs['Factor'])
    links.new(rw.outputs['Color'], mdamp.inputs['A'])
    links.new(mdamp.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.85
    bmix = nodes.new('ShaderNodeMath')
    bmix.operation = 'MULTIPLY_ADD'
    bmix.inputs[1].default_value = 0.76
    links.new(mw.outputs['Result'], bmix.inputs[0])
    links.new(vor.outputs['Distance'], bmix.inputs[2])
    add_bump(nodes, links, bmix.outputs['Value'], bsdf, strength=0.42, dist=0.016)

    # 2. Weathered Coastal Granite Plinth, Carved Masonry Quoins, Paving & Damp Moss Skirt
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.13, 0.125, 0.100), (0.28, 0.265, 0.215), (0.42, 0.395, 0.325), True,  0.56),
        ("granite_carved", (0.17, 0.165, 0.138), (0.35, 0.330, 0.270), (0.50, 0.470, 0.390), False, 0.40),
        ("granite_paving", (0.12, 0.115, 0.095), (0.24, 0.228, 0.188), (0.37, 0.348, 0.288), False, 0.50),
        ("granite_moss",   (0.052,0.075, 0.044), (0.115,0.145, 0.088), (0.20, 0.215, 0.145), True,  0.62),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=10.0, rough=0.68, dist=0.24)
        nf = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 12.0
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.32
        links.new(nb.outputs['Fac'], mf.inputs['A'])
        links.new(nf.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.84, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sz = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sz.inputs['Vector'])
            mrm = nodes.new('ShaderNodeMapRange')
            mrm.clamp = True
            mrm.inputs['From Min'].default_value = 0.00
            mrm.inputs['From Max'].default_value = 0.16
            mrm.inputs['To Min'].default_value = 0.72
            mrm.inputs['To Max'].default_value = 0.0
            links.new(sz.outputs['Z'], mrm.inputs['Value'])
            wm = nodes.new('ShaderNodeMix')
            wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.045, 0.068, 0.038, 1.0)
            links.new(mrm.outputs['Result'], wm.inputs['Factor'])
            links.new(col_out, wm.inputs['A'])
            col_out = wm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.84
        bm = nodes.new('ShaderNodeMath')
        bm.operation = 'MULTIPLY_ADD'
        bm.inputs[1].default_value = 0.72
        links.new(mf.outputs['Result'], bm.inputs[0])
        links.new(vr.outputs['Distance'], bm.inputs[2])
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.018)

    # 3. Aged Mediterranean Terracotta Barrel Roof Tiles (3 rich weathered clay shades)
    for tname, c0, c1, c2 in (
        ("terracotta_a", (0.17, 0.064, 0.032), (0.35, 0.140, 0.068), (0.50, 0.220, 0.115)),
        ("terracotta_b", (0.12, 0.048, 0.026), (0.27, 0.108, 0.056), (0.40, 0.172, 0.090)),
        ("terracotta_c", (0.21, 0.084, 0.042), (0.42, 0.180, 0.090), (0.56, 0.260, 0.138)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(tname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 6.5, detail=9.0, rough=0.70, dist=0.25)
        n2 = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=5.0, rough=0.74)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.35
        links.new(n1.outputs['Fac'], mf.inputs['A'])
        links.new(n2.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.22, c0), (0.54, c1), (0.84, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.78
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=0.45, dist=0.014)

    # 4. Awning Canvas (Navy & Antique Cream), Shells & Coir Doormat
    for cname, c0, c1, c2, rough in (
        ("awning_navy",  (0.035, 0.068, 0.128), (0.072, 0.132, 0.232), (0.122, 0.200, 0.325), 0.86),
        ("awning_cream", (0.320, 0.305, 0.265), (0.500, 0.480, 0.425), (0.630, 0.605, 0.540), 0.88),
        ("shell_cream",  (0.360, 0.310, 0.255), (0.560, 0.485, 0.405), (0.700, 0.620, 0.530), 0.55),
        ("wicker_mat",   (0.160, 0.110, 0.055), (0.300, 0.215, 0.110), (0.420, 0.310, 0.165), 0.92),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.32, dist=0.008)

    # 5. Varnished Mahogany/Teak Vitrines & Signboards + Crate Wood + Oxidized Sea-Green Louvered Shutters
    for wname, c0, c1, c2, rough, sc_xyz in (
        ("varnished_teak", (0.055, 0.024, 0.011), (0.138, 0.064, 0.028), (0.230, 0.114, 0.052), 0.38, (8.0, 2.0, 6.0)),
        ("crate_wood",     (0.110, 0.068, 0.034), (0.220, 0.140, 0.072), (0.330, 0.215, 0.115), 0.78, (4.0, 10.0, 6.0)),
        ("shutter_green",  (0.032, 0.095, 0.078), (0.072, 0.190, 0.155), (0.135, 0.295, 0.238), 0.66, (6.0, 6.0, 14.0)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = sc_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ng = add_noise(nodes, links, mp.outputs['Vector'], 4.5, detail=9.0, rough=0.66, dist=0.72)
        rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=0.36, dist=0.010)

    # 6. Oxidized Verdigris Copper (Bay Roof, Cupola, Downspout), Tarnished Brass (Owl, Eye, Curios), Forged Iron
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("verdigris_copper", [(0.22, (0.068, 0.145, 0.118)), (0.50, (0.145, 0.330, 0.275)), (0.76, (0.240, 0.465, 0.385)), (0.90, (0.26, 0.20, 0.11))], 0.58, 0.34, 0.66, 0.38),
        ("brass_aged",       [(0.24, (0.24, 0.16, 0.05)), (0.56, (0.56, 0.40, 0.14)), (0.84, (0.76, 0.58, 0.22))], 0.88, 0.18, 0.40, 0.22),
        ("iron_forged",      [(0.26, (0.028,0.032,0.038)),(0.58, (0.052,0.056,0.064)),(0.82, (0.14, 0.072,0.038))], 0.80, 0.34, 0.62, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=9.0, rough=0.70, dist=0.24)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.8, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 7. Foliage, Carved Recesses, Eye Sclera & Void Dark
    for fname, c0, c1, c2, rough, met in (
        ("ivy_leaf",      (0.038, 0.092, 0.030), (0.085, 0.178, 0.052), (0.152, 0.265, 0.078), 0.54, 0.0),
        ("bark_dark",     (0.045, 0.032, 0.022), (0.095, 0.068, 0.045), (0.155, 0.110, 0.072), 0.88, 0.0),
        ("carved_recess", (0.042, 0.038, 0.032), (0.076, 0.070, 0.058), (0.115, 0.105, 0.086), 0.92, 0.0),
        ("eye_sclera",    (0.32,  0.30,  0.24),  (0.46,  0.43,  0.35),  (0.56,  0.52,  0.43),  0.62, 0.0),
        ("void_dark",     (0.008, 0.010, 0.014), (0.016, 0.020, 0.024), (0.025, 0.028, 0.034), 0.96, 0.0),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.009)

    # 8. Warm Glowing Vitrine Interiors, Shop Windows & Carriage Lanterns
    for ename, base_c, em_c, em_s in (
        ("window_warm",   (0.74, 0.46, 0.16), (0.94, 0.58, 0.20), 2.3),
        ("interior_warm", (0.54, 0.32, 0.12), (0.72, 0.42, 0.15), 1.5),
        ("lantern_glow",  (0.98, 0.76, 0.28), (1.00, 0.78, 0.32), 4.2),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(ename)
        bsdf.inputs['Base Color'].default_value = (*base_c, 1.0)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.18
        bsdf.inputs['Emission Color'].default_value = (*em_c, 1.0)
        bsdf.inputs['Emission Strength'].default_value = em_s

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculpted BMesh Builder
# ---------------------------------------------------------------------------
class HeroBuilder:
    def __init__(self, mats):
        self.mats = mats
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.bm = bmesh.new()

    def _add(self, b2, mat_key, smooth=False):
        mi = self.mat_idx[mat_key]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.008, segs=1, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            lim = min(bevel, sx * 0.28, sy * 0.28, sz * 0.28)
            if lim > 1e-4:
                bmesh.ops.bevel(b2, geom=b2.edges[:], offset=lim, segments=segs, affect='EDGES', clamp_overlap=True)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=14, rot=(0, 0, 0), cap=True, smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, segs=12, rings=8, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def lathe(self, mk, cx, cy, z0, profile, segs=12, phase=0.0, smooth=True, cap_bottom=True, cap_top=True):
        b2 = bmesh.new()
        rings = []
        for r, dz in profile:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs + phase
                ring.append(b2.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z0 + dz)))
            rings.append(ring)
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j+1][ni], rings[j+1][i]))
        if cap_bottom and profile[0][0] > 1e-4:
            b2.faces.new(tuple(reversed(rings[0])))
        if cap_top and profile[-1][0] > 1e-4:
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def tri_prism(self, mk, p0, p1, p2, depth, center, axis='Y'):
        b2 = bmesh.new()
        hd = depth * 0.5
        if axis == 'Y':
            vf = [b2.verts.new((p[0], center - hd, p[1])) for p in (p0, p1, p2)]
            vb = [b2.verts.new((p[0], center + hd, p[1])) for p in (p0, p1, p2)]
        else:
            vf = [b2.verts.new((center - hd, p[0], p[1])) for p in (p0, p1, p2)]
            vb = [b2.verts.new((center + hd, p[0], p[1])) for p in (p0, p1, p2)]
        b2.faces.new(vf)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(3):
            ni = (i + 1) % 3
            b2.faces.new((vf[i], vb[i], vb[ni], vf[ni]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def semidisc(self, mk, cx, cy, cz, radius, depth, rot_z=0.0, segs=14, smooth=False):
        b2 = bmesh.new()
        hd = depth * 0.5
        vf = [b2.verts.new((math.cos(math.pi * i / segs) * radius, -hd, math.sin(math.pi * i / segs) * radius)) for i in range(segs + 1)]
        vb = [b2.verts.new((math.cos(math.pi * i / segs) * radius,  hd, math.sin(math.pi * i / segs) * radius)) for i in range(segs + 1)]
        b2.faces.new(vf)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(segs):
            b2.faces.new((vf[i], vb[i], vb[i + 1], vf[i + 1]))
        b2.faces.new((vf[-1], vb[-1], vb[0], vf[0]))
        if rot_z != 0.0:
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler((0, 0, rot_z), 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.018, segs=8, smooth=True, closed=False):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
        prev_u = None
        for i, p in enumerate(vecs):
            if closed:
                t = (vecs[(i + 1) % n] - vecs[(i - 1) % n]).normalized()
            elif i == 0:
                t = (vecs[1] - vecs[0]).normalized()
            elif i == n - 1:
                t = (vecs[-1] - vecs[-2]).normalized()
            else:
                t = (vecs[i + 1] - vecs[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((1, 0, 0))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                    u = t.cross(ref).normalized()
                else:
                    u.normalize()
            prev_u = u
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                ring.append(b2.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r))
            rings.append(ring)
        span = n if closed else n - 1
        for i in range(span):
            ni = (i + 1) % n
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b2.faces.new(tuple(reversed(rings[0])))
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def ivy_leaf(self, cx, cy, cz, scale=0.042, rot=(0, 0, 0)):
        b2 = bmesh.new()
        s = scale
        pts_top = [
            (0.0, -s * 0.45, 0.005), (-s * 0.58, -s * 0.05, 0.008), (-s * 0.36, s * 0.45, 0.003),
            (0.0,  s * 0.92, -0.008), ( s * 0.36,  s * 0.45, 0.003), ( s * 0.58, -s * 0.05, 0.008),
        ]
        vt = [b2.verts.new(p) for p in pts_top]
        vb = [b2.verts.new((p[0], p[1], p[2] - 0.007)) for p in pts_top]
        b2.faces.new(vt)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)):
            ni = (i + 1) % len(vt)
            b2.faces.new((vt[i], vb[i], vb[ni], vt[ni]))
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "ivy_leaf", smooth=True)

    def ivy_vine(self, pts, leaves_per_seg=8, leaf_scale=0.042, seed=42):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.009 * (1.0 - 0.40 * t), segs=5, smooth=True)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t)
                off = Vector((rng.uniform(-0.036, 0.036), rng.uniform(-0.036, 0.036), rng.uniform(-0.028, 0.028)))
                sc = leaf_scale * rng.uniform(0.72, 1.32)
                rot = (rng.uniform(-0.75, 0.85), rng.uniform(-0.65, 0.65), rng.uniform(0, 2 * math.pi))
                self.ivy_leaf(*(p + off), scale=sc, rot=rot)

    def shuttered_window(self, wx, wy, wz, rot_z=0.0, width=0.25, height=0.46):
        """Breakout 03: Recessed warm shop window with hinged oxidized sea-green louvered shutters & iron hinges!"""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, wz + lz)
        self.box("granite_carved", *loc(0, -0.028, -height*0.50), width + 0.09, 0.08, 0.040, rot=(0, 0, rot_z), bevel=0.005)
        self.box("granite_carved", *loc(0, -0.028,  height*0.52), width + 0.11, 0.08, 0.055, rot=(0, 0, rot_z), bevel=0.006)
        self.box("granite_carved", *loc(-width*0.50, -0.015, 0), 0.045, 0.06, height, rot=(0, 0, rot_z), bevel=0.004)
        self.box("granite_carved", *loc( width*0.50, -0.015, 0), 0.045, 0.06, height, rot=(0, 0, rot_z), bevel=0.004)
        # Flush glowing warm glass + dark teak cross muntins (pushed outside wall -> 0 z-fighting!)
        self.box("window_warm",    *loc(0, -0.012, 0), width*0.86, 0.018, height*0.92, rot=(0, 0, rot_z), bevel=0.0)
        self.box("varnished_teak", *loc(0, -0.024, 0), 0.018, 0.020, height*0.92, rot=(0, 0, rot_z), bevel=0.002)
        for hz in (-height*0.17, height*0.17):
            self.box("varnished_teak", *loc(0, -0.024, hz), width*0.88, 0.020, 0.018, rot=(0, 0, rot_z), bevel=0.002)
        # Hinged oxidized sea-green wooden louvered shutters with forged iron strap hinges!
        sw = width * 0.48
        for sgn in (-1.0, 1.0):
            sx_sh = sgn * (width * 0.54 + sw * 0.48)
            self.box("shutter_green", *loc(sx_sh, -0.026, 0), sw, 0.026, height * 0.96, rot=(0, 0, rot_z), bevel=0.004)
            for sl in range(5):
                sl_z = -height*0.35 + sl * (height*0.70 / 4.0)
                self.box("carved_recess", *loc(sx_sh, -0.042, sl_z), sw*0.76, 0.009, 0.014, rot=(0, 0, rot_z), bevel=0.001)
            for hz_h in (-height*0.30, height*0.30):
                self.box("iron_forged", *loc(sgn*(width*0.52), -0.039, hz_h), 0.052, 0.012, 0.016, rot=(0, 0, rot_z), bevel=0.002)

    def wall_lantern(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir[0] * 0.075, out_dir[1] * 0.075
        self.box("iron_forged", x, y, z, 0.036, 0.026, 0.09, bevel=0.003)
        self.tube("iron_forged", [(x, y, z + 0.026), (x + ox, y + oy, z + 0.038), (x + ox, y + oy, z - 0.012)], radius=0.007, segs=6)
        lx, ly = x + ox, y + oy
        self.cyl("lantern_glow", lx, ly, z - 0.068, 0.028, 0.040, 0.088, segs=6, smooth=False)
        self.cyl("iron_forged",  lx, ly, z - 0.016, 0.048, 0.008, 0.038, segs=6, smooth=False)
        self.cyl("brass_aged",   lx, ly, z - 0.118, 0.030, 0.010, 0.026, segs=6, smooth=False)

    def conch_shell(self, cx, cy, cz, scale=1.0, yaw=0.0):
        s = scale
        c, sn = math.cos(yaw), math.sin(yaw)
        pts = [
            (cx + (0.04*t)*c - (0.01*math.sin(t*5))*sn,
             cy + (0.04*t)*sn + (0.01*math.sin(t*5))*c,
             cz + 0.022*s*math.sin(t*math.pi))
            for t in (0.0, 0.25, 0.5, 0.75, 1.0)
        ]
        self.tube("shell_cream", pts, radius=lambda t: (0.028*(1.0 - 0.78*t) + 0.008)*s, segs=7)

    def hip_barrel_roof(self, cx, cy, hw, hd, z_base, z_top, col_step=0.092, front_dormer_hw=0.35):
        bm = bmesh.new()
        rx = max(0.0, hw - hd)
        v_fl = bm.verts.new((cx - hw, cy - hd, z_base))
        v_fr = bm.verts.new((cx + hw, cy - hd, z_base))
        v_br = bm.verts.new((cx + hw, cy + hd, z_base))
        v_bl = bm.verts.new((cx - hw, cy + hd, z_base))
        v_rl = bm.verts.new((cx - rx, cy, z_top))
        v_rr = bm.verts.new((cx + rx, cy, z_top))
        bm.faces.new((v_fl, v_fr, v_rr, v_rl))
        bm.faces.new((v_fr, v_br, v_rr))
        bm.faces.new((v_br, v_bl, v_rl, v_rr))
        bm.faces.new((v_bl, v_fl, v_rl))
        bm.faces.new((v_bl, v_br, v_fr, v_fl))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        self._add(bm, "terracotta_b", smooth=False)

        mats_t = ("terracotta_a", "terracotta_b", "terracotta_c")
        n_fb = max(6, int(round((2 * hw - 0.10) / col_step)))
        for sy in (-1.0, 1.0):
            for ic in range(n_fb + 1):
                px = -hw + 0.05 + ic * ((2 * hw - 0.10) / n_fb)
                t_max = 1.0 if abs(px) <= rx else max(0.0, (hw - abs(px)) / max(0.04, hd))
                if t_max < 0.12:
                    continue
                t_start = 0.0
                # On front slope (-Y), start barrel tiles cleanly behind the projecting dormer gable so zero tiles clip it!
                if sy < 0.0 and front_dormer_hw > 0.0 and abs(px) < front_dormer_hw:
                    t_start = min(t_max - 0.05, 0.58 * (1.0 - abs(px) / (front_dormer_hw + 0.06)) + 0.08)
                if t_max - t_start < 0.10:
                    continue
                p0 = (cx + px, cy + sy * hd * (1.0 - t_start), z_base + (z_top - z_base) * t_start + 0.018)
                p1 = (cx + px, cy + sy * hd * (1.0 - t_max),   z_base + (z_top - z_base) * t_max   + 0.020)
                self.tube(mats_t[ic % 3], [p0, p1], radius=0.025, segs=6)
        # Left & Right hip slopes: keep py CONSTANT so barrel tiles run strictly parallel up to the 45-deg hip line!
        n_lr = max(5, int(round((2 * hd - 0.10) / col_step)))
        for sx in (-1.0, 1.0):
            for ic in range(n_lr + 1):
                py = -hd + 0.05 + ic * ((2 * hd - 0.10) / n_lr)
                t_max = max(0.0, 1.0 - abs(py) / max(0.04, hd))
                if t_max < 0.12:
                    continue
                p0 = (cx + sx * hw, cy + py, z_base + 0.018)
                p1 = (cx + sx * (hw - hd * t_max), cy + py, z_base + (z_top - z_base) * t_max + 0.020)
                self.tube(mats_t[(ic + 1) % 3], [p0, p1], radius=0.024, segs=6)
        for p0, p1 in (
            ((cx - hw, cy - hd, z_base + 0.026), (cx - rx, cy, z_top + 0.026)),
            ((cx + hw, cy - hd, z_base + 0.026), (cx + rx, cy, z_top + 0.026)),
            ((cx - hw, cy + hd, z_base + 0.026), (cx - rx, cy, z_top + 0.026)),
            ((cx + hw, cy + hd, z_base + 0.026), (cx + rx, cy, z_top + 0.026)),
        ):
            self.tube("terracotta_c", [p0, p1], radius=0.034, segs=8)
        if rx > 0.03:
            self.tube("terracotta_c", [(cx - rx - 0.02, cy, z_top + 0.030), (cx + rx + 0.02, cy, z_top + 0.030)], radius=0.038, segs=8)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Gift Shop Architecture (1x1 Tile Footprint!)
# ---------------------------------------------------------------------------
def build_gift_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1914)

    # =========================================================================
    # A. WEATHERED GRANITE PAVING PLINTH & 3-STEP ENTRANCE STAIRCASE (Z = 0..0.24)
    # 1x1 footprint: X in [-0.98, +1.00], Y in [-1.02, +0.96] -> exact match to lemonade/gift span!
    # =========================================================================
    hb.box("granite_moss",   0.0,  0.00, 0.035, 1.94, 1.90, 0.07, bevel=0.010)
    hb.box("granite_plinth", 0.0,  0.00, 0.130, 1.88, 1.84, 0.16, bevel=0.010)
    hb.box("granite_carved", 0.0,  0.00, 0.220, 1.92, 1.88, 0.045, bevel=0.008)

    # Staggered weathered ashlar curb stones around plinth edges
    def curb_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(3, int(round(length / 0.28)))
        bl = length / n
        for i in range(n):
            tm = (i + 0.5) / n
            mk = "granite_carved" if i % 3 == 0 else "granite_plinth"
            bump = rng.uniform(-0.005, 0.008)
            if axis == 'X':
                hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, 0.135, bl - 0.012, 0.055, 0.145, bevel=0.008)
            else:
                hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), 0.135, 0.055, bl - 0.012, 0.145, bevel=0.008)

    curb_run(-0.92, -0.92, -0.36, -0.92, 'X', -1.0)
    curb_run( 0.36, -0.92,  0.92, -0.92, 'X', -1.0)
    curb_run(-0.94, -0.90, -0.94,  0.90, 'Y', -1.0)
    curb_run( 0.94, -0.90,  0.94,  0.90, 'Y', +1.0)
    curb_run(-0.92,  0.92,  0.92,  0.92, 'X', +1.0)

    # Recessed beveled granite flagstone sidewalk paving tiles across plinth top (Z = 0.24)
    for ix in range(6):
        for iy in range(6):
            fx = -0.78 + ix * 0.312
            fy = -0.78 + iy * 0.312
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.242, 0.295, 0.295, 0.014, bevel=0.004)

    # 3-Step Weathered Granite Front Entrance Staircase (Y in [-1.04, -0.82], X in [-0.34, +0.34])
    for s in range(3):
        sy = -1.00 + s * 0.075
        sh = (s + 1) * 0.078
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth",
               0.0, sy, sh * 0.5, 0.66, 0.095, sh, bevel=0.006)
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn * 0.38, -0.93, 0.125, 0.10, 0.24, 0.25, bevel=0.008)
        hb.box("granite_carved", sgn * 0.38, -0.93, 0.260, 0.12, 0.26, 0.032, bevel=0.006)

    # =========================================================================
    # B. ONE-STORY MEDITERRANEAN STUCCO SHOP BODY, QUOINS, CORNICE & DOWNSPOUT (Z = 0.24..1.56)
    # =========================================================================
    by_c = 0.08  # Y in [-0.54, +0.70], X in [-0.74, +0.74] -> generous front showcase sidewalk!
    bw, bd, bh = 1.48, 1.24, 1.30
    hb.box("stucco_shop",    0.0, by_c, 0.89, bw, bd, bh, bevel=0.012)
    hb.box("granite_plinth", 0.0, by_c, 0.32, bw + 0.05, bd + 0.05, 0.16, bevel=0.008)
    hb.box("granite_carved", 0.0, by_c, 1.52, bw + 0.10, bd + 0.10, 0.08, bevel=0.009)
    hb.box("varnished_teak", 0.0, by_c, 1.47, bw + 0.14, bd + 0.14, 0.04, bevel=0.005)

    # Alternating Weathered Granite Corner Quoins on all 4 vertical shop corners!
    for sx_q, x_e in ((-1.0, -0.74), (1.0, 0.74)):
        for sy_q, y_e in ((-1.0, -0.54), (1.0, 0.70)):
            for rq in range(6):
                qz = 0.44 + rq * 0.19
                qx = 0.14 if rq % 2 == 0 else 0.09
                qy = 0.09 if rq % 2 == 0 else 0.14
                hb.box("granite_plinth", x_e - sx_q*qx*0.32, y_e - sy_q*qy*0.32, qz, qx, qy, 0.15, bevel=0.007)

    # Oxidized Verdigris-Copper Rainwater Downspout hugging front-left corner (-X, -Y)
    hb.cyl("verdigris_copper", -0.765, -0.555, 0.88, 0.024, 0.024, 1.24, segs=10)
    hb.cyl("verdigris_copper", -0.765, -0.555, 1.48, 0.042, 0.026, 0.07, segs=10)
    for zb_d in (0.48, 0.92, 1.32):
        hb.box("iron_forged", -0.755, -0.555, zb_d, 0.048, 0.048, 0.020, bevel=0.002)

    # =========================================================================
    # C. BREAKOUT 01: STOREFRONT VITRINES, CURIOS, ASYMMETRIC CANOPIES, SIGNBOARD & GABLE CREST!
    # =========================================================================
    fy = -0.54  # Front facade plane
    # 1. Recessed Varnished-Teak Entrance Doorway + Woven Coir Doormat + Carved Eye Keystone!
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", sgn * 0.185, fy - 0.018, 0.68, 0.055, 0.06, 0.86, bevel=0.005)
    hb.box("granite_carved", 0.0, fy - 0.022, 1.13, 0.44, 0.07, 0.07, bevel=0.006)
    # Recessed Door Leaf with Warm Glowing Glass Upper Pane & Brass Handle
    hb.box("varnished_teak", 0.0, fy - 0.004, 0.67, 0.31, 0.036, 0.84, bevel=0.004)
    hb.box("window_warm",    0.0, fy - 0.024, 0.84, 0.21, 0.014, 0.34, bevel=0.0)
    hb.box("varnished_teak", 0.0, fy - 0.032, 0.84, 0.014, 0.014, 0.34, bevel=0.001)
    hb.box("varnished_teak", 0.0, fy - 0.032, 0.84, 0.21, 0.014, 0.014, bevel=0.001)
    hb.box("crate_wood",     0.0, fy - 0.024, 0.45, 0.20, 0.016, 0.24, bevel=0.003)
    hb.sphere("brass_aged",  0.10, fy - 0.032, 0.64, 0.014, segs=8, rings=6)
    hb.box("wicker_mat",     0.0, fy - 0.13, 0.252, 0.34, 0.18, 0.016, bevel=0.003)  # doormat!
    # Carved Stone All-Seeing Eye Keystone right above the shop door lintel (Breakout 01!)
    hb.box("granite_carved", 0.0, fy - 0.040, 1.15, 0.16, 0.045, 0.095, bevel=0.005)
    hb.box("carved_recess",  0.0, fy - 0.060, 1.15, 0.12, 0.012, 0.065, bevel=0.002)
    hb.sphere("brass_aged",  0.0, fy - 0.066, 1.15, 0.020, sx=1.35, sy=0.45, sz=0.72, segs=10, rings=6)
    hb.sphere("void_dark",   0.0, fy - 0.072, 1.15, 0.009, sy=0.6, segs=8, rings=5)

    # 2. Twin Projecting Varnished-Mahogany & Glass Bay Display Vitrines with 3D Sculpted Curios!
    for sgn, vx in ((-1.0, -0.45), (1.0, 0.45)):
        vw, vd = 0.46, 0.22
        vc_y = fy - vd * 0.50
        # Molded lower mahogany cabinet base + recessed decorative wooden panels
        hb.box("varnished_teak", vx, vc_y, 0.40, vw, vd, 0.32, bevel=0.007)
        hb.box("varnished_teak", vx, vc_y, 0.565, vw + 0.04, vd + 0.035, 0.032, bevel=0.005)  # display sill ledge!
        hb.box("crate_wood",     vx - 0.10, fy - vd - 0.004, 0.40, 0.16, 0.014, 0.20, bevel=0.003)
        hb.box("crate_wood",     vx + 0.10, fy - vd - 0.004, 0.40, 0.16, 0.014, 0.20, bevel=0.003)
        # Warm glowing vitrine showcase box interior + 2 wooden display shelves
        hb.box("interior_warm",  vx, fy - 0.022, 0.84, vw - 0.06, 0.025, 0.50, bevel=0.0)
        for sz_sh in (0.74, 0.92):
            hb.box("varnished_teak", vx, fy - 0.095, sz_sh, vw - 0.06, 0.14, 0.016, bevel=0.002)
        # Sculpted 3D Curios sitting on the lit shelves (brass globes, shells, verdigris jars, candlesticks!)
        curio_xs = (vx - 0.13, vx, vx + 0.13)
        for ic, cx_c in enumerate(curio_xs):
            # Lower shelf curios (Z = 0.58..0.72)
            if (ic + (0 if sgn < 0 else 1)) % 2 == 0:
                hb.cyl("brass_aged", cx_c, fy - 0.11, 0.62, 0.026, 0.020, 0.06, segs=8)
                hb.sphere("brass_aged", cx_c, fy - 0.11, 0.675, 0.034, segs=10, rings=7)  # brass curio globe!
            else:
                hb.cyl("verdigris_copper" if ic == 1 else "awning_navy", cx_c, fy - 0.11, 0.64, 0.026, 0.012, 0.11, segs=8)
            # Mid shelf curios (Z = 0.75..0.90)
            if ic == 1:
                hb.conch_shell(cx_c - 0.02, fy - 0.11, 0.77, scale=1.15, yaw=0.4 * sgn)
            else:
                hb.cyl("brass_aged", cx_c, fy - 0.11, 0.82, 0.018, 0.028, 0.11, segs=8)
            # Top shelf curios (Z = 0.93..1.05)
            hb.sphere("shell_cream" if ic != 1 else "brass_aged", cx_c, fy - 0.11, 0.975, 0.032, sx=1.1, sy=0.9, sz=1.15, segs=9, rings=6)

        # Slender Varnished-Teak Showcase Frame Mullions & Top Cornice Box
        hb.box("varnished_teak", vx, vc_y, 1.115, vw + 0.04, vd + 0.035, 0.045, bevel=0.006)
        for mx_f in (-vw*0.47, -vw*0.16, vw*0.16, vw*0.47):
            hb.box("varnished_teak", vx + mx_f, fy - vd - 0.002, 0.84, 0.026, 0.026, 0.54, bevel=0.003)
        for my_f in (fy - 0.02, fy - vd * 0.5):
            hb.box("varnished_teak", vx + sgn*vw*0.47, my_f, 0.84, 0.026, 0.026, 0.54, bevel=0.003)
        # Subtle cross muntin bar across showcase glass
        hb.box("varnished_teak", vx, fy - vd - 0.002, 0.84, vw, 0.016, 0.018, bevel=0.002)

    # 3. Asymmetric Twin Storefront Canopies (EXACT 1:1 Match to gift-spec.jpg!)
    # Left Vitrine + Center Doorway: Sloped Navy-and-Cream Striped Scalloped Canvas Awning (9 stripes!)
    aw_x0, aw_x1 = -0.71, 0.21
    aw_y0, aw_y1 = fy, fy - 0.30
    aw_z0, aw_z1 = 1.32, 1.13
    n_st = 9
    st_w = (aw_x1 - aw_x0) / n_st
    aw_len = math.hypot(aw_y1 - aw_y0, aw_z1 - aw_z0)
    aw_pitch = math.atan2(aw_z0 - aw_z1, aw_y0 - aw_y1)
    for i_s in range(n_st):
        mk_s = "awning_navy" if i_s % 2 == 0 else "awning_cream"
        sx_c = aw_x0 + (i_s + 0.5) * st_w
        hb.box(mk_s, sx_c, 0.5*(aw_y0+aw_y1), 0.5*(aw_z0+aw_z1), st_w + 0.003, aw_len, 0.024, rot=(aw_pitch, 0, 0), bevel=0.005)
        hb.box(mk_s, sx_c, aw_y1 - 0.005, aw_z1 - 0.044, st_w + 0.003, 0.018, 0.072, bevel=0.003)
        hb.cyl(mk_s, sx_c, aw_y1 - 0.005, aw_z1 - 0.078, st_w*0.495, st_w*0.495, 0.016, segs=16, rot=(math.pi/2, 0, 0), smooth=False)
    # Right Vitrine: Faceted Hipped Oxidized Verdigris-Copper Bay Canopy Roof!
    b_cr = bmesh.new()
    rx0, rx1, ry0, ry1 = 0.20, 0.71, fy, fy - 0.26
    z0_c, z1_c = 1.135, 1.305
    v0 = b_cr.verts.new((rx0, ry0, z0_c)); v1 = b_cr.verts.new((rx1, ry0, z0_c))
    v2 = b_cr.verts.new((rx1, ry1, z0_c)); v3 = b_cr.verts.new((rx0, ry1, z0_c))
    vt0 = b_cr.verts.new((rx0 + 0.08, ry0, z1_c)); vt1 = b_cr.verts.new((rx1 - 0.08, ry0, z1_c))
    b_cr.faces.new((v3, v2, vt1, vt0)); b_cr.faces.new((v2, v1, vt1)); b_cr.faces.new((v0, v3, vt0))
    b_cr.faces.new((v0, v1, v2, v3)); b_cr.faces.new((v1, v0, vt0, vt1))
    bmesh.ops.recalc_face_normals(b_cr, faces=b_cr.faces[:])
    hb._add(b_cr, "verdigris_copper", smooth=False)
    for px_s in (0.28, 0.39, 0.51, 0.63):
        hb.tube("brass_aged", [(px_s, ry0, z1_c), (px_s, ry1, z0_c + 0.01)], radius=0.007, segs=5)

    # 4. Curved Mahogany Shop Fascia Signboard ('СУВЕНИРНАЯ ЛАВКА') + Twin Warm Carriage Lanterns + Crates/Shells!
    hb.box("varnished_teak", 0.0, fy - 0.036, 1.40, 0.88, 0.042, 0.135, bevel=0.008)
    hb.box("brass_aged",     0.0, fy - 0.056, 1.40, 0.82, 0.012, 0.100, bevel=0.003)
    hb.box("varnished_teak", 0.0, fy - 0.060, 1.40, 0.78, 0.012, 0.084, bevel=0.002)
    # Embossed antique-gold fascia letter blocks suggesting Cyrillic shop title!
    for il in range(11):
        lx = -0.32 + il * 0.064
        if il == 5:
            continue
        hb.box("brass_aged", lx, fy - 0.068, 1.40, 0.034, 0.010, 0.046, bevel=0.001)

    hb.wall_lantern(-0.72, fy - 0.01, 1.06, out_dir=(0, -1))
    hb.wall_lantern( 0.72, fy - 0.01, 1.06, out_dir=(0, -1))

    # Wooden shell curio crates & decorative coastal conch shells outside vitrines (Breakout 01!)
    hb.box("crate_wood", -0.76, -0.74, 0.31, 0.17, 0.16, 0.13, rot=(0, 0, 0.18), bevel=0.006)
    hb.conch_shell(-0.77, -0.74, 0.39, scale=1.35, yaw=0.6)
    hb.box("crate_wood",  0.76, -0.68, 0.31, 0.16, 0.15, 0.13, rot=(0, 0, -0.22), bevel=0.006)
    hb.conch_shell( 0.44, -0.82, 0.27, scale=1.45, yaw=-0.3)
    hb.conch_shell( 0.56, -0.80, 0.27, scale=1.15, yaw=0.8)

    # 5. HERO PROJECTING FRONT GABLE DORMER + SCULPTED 3D SHIP'S-WHEEL ALL-SEEING EYE CREST (ZERO ROOF CLIPPING!)
    # Front face sits proudly at gy_f = -0.665 (forward of main roof slope!) with its own pitched terracotta dormer cap!
    gy_f = -0.665
    gy_b = -0.18
    gz_0, gz_1 = 1.54, 1.94
    hb.tri_prism("stucco_shop", (-0.36, gz_0), (0.36, gz_0), (0.0, gz_1), depth=(gy_b - gy_f), center=0.5*(gy_f + gy_b), axis='Y')
    # Molded horizontal base sill + raking stone cornice moldings proud of the stucco gable face
    hb.box("granite_carved", 0.0, gy_f - 0.018, gz_0, 0.78, 0.08, 0.042, bevel=0.005)
    hb.box("granite_carved", -0.195, gy_f - 0.018, 1.755, 0.56, 0.085, 0.048, rot=(0, -0.83, 0), bevel=0.006)
    hb.box("granite_carved",  0.195, gy_f - 0.018, 1.755, 0.56, 0.085, 0.048, rot=(0,  0.83, 0), bevel=0.006)
    # Pitched terracotta dormer roof cap bridging cleanly back into the main hip roof!
    for sgn in (-1.0, 1.0):
        hb.box("terracotta_a", sgn * 0.21, 0.5*(gy_f + gy_b) + 0.02, 1.765, 0.56, (gy_b - gy_f) + 0.06, 0.042, rot=(0, sgn * 0.83, 0), bevel=0.005)
    hb.tube("terracotta_c", [(0.0, gy_f - 0.03, gz_1 + 0.035), (0.0, gy_b + 0.02, gz_1 + 0.035)], radius=0.032, segs=8)

    # Recessed dark carved circular niche + Ship's-Wheel Brass Ring + 8 Spokes + 3D Almond All-Seeing Eye (100% UNOBSTRUCTED!)
    ey_g, ez_g = gy_f - 0.024, 1.695
    hb.cyl("carved_recess", 0.0, ey_g + 0.010, ez_g, 0.118, 0.118, 0.028, segs=16, rot=(math.pi/2, 0, 0))
    wheel_ring = [(math.cos(2*math.pi*i/16)*0.100, ey_g - 0.006, ez_g + math.sin(2*math.pi*i/16)*0.100) for i in range(16)]
    hb.tube("brass_aged", wheel_ring, radius=0.011, segs=6, closed=True)
    for k_sp in range(8):
        a_sp = k_sp * math.pi * 0.25
        hb.tube("brass_aged", [
            (math.cos(a_sp)*0.068, ey_g - 0.006, ez_g + math.sin(a_sp)*0.068),
            (math.cos(a_sp)*0.135, ey_g - 0.006, ez_g + math.sin(a_sp)*0.135),
        ], radius=0.0075, segs=5)
    hb.sphere("eye_sclera", 0.0, ey_g - 0.008, ez_g, 0.048, sx=1.35, sy=0.45, sz=0.68, segs=12, rings=8)
    up_ge = [(-0.082 + 0.164*i/10.0, ey_g - 0.016 - math.sin(math.pi*i/10.0)*0.008, ez_g + math.sin(math.pi*i/10.0)*0.044) for i in range(11)]
    lo_ge = [(-0.082 + 0.164*i/10.0, ey_g - 0.014 - math.sin(math.pi*i/10.0)*0.006, ez_g - math.sin(math.pi*i/10.0)*0.038) for i in range(11)]
    hb.tube("brass_aged", up_ge, radius=0.009, segs=6)
    hb.tube("brass_aged", lo_ge, radius=0.008, segs=6)
    iris_g = [(math.cos(2*math.pi*i/12)*0.025, ey_g - 0.023, ez_g + math.sin(2*math.pi*i/12)*0.025) for i in range(12)]
    hb.tube("brass_aged", iris_g, radius=0.007, segs=5, closed=True)
    hb.sphere("void_dark", 0.0, ey_g - 0.028, ez_g, 0.015, sy=0.55, segs=8, rings=6)

    # =========================================================================
    # D. BREAKOUT 02: FORGED IRON HANGING 'CURIOS' SIGN + TERRACOTTA ROOF + COPPER OWL CUPOLA!
    # =========================================================================
    # Forged wrought-iron scrolled wall bracket projecting from front-right corner (+X = +0.74 -> +1.01, flush with front!)
    sy_h = -0.52
    hb.box("iron_forged", 0.745, sy_h, 1.32, 0.024, 0.045, 0.28, bevel=0.003)
    hb.tube("iron_forged", [(0.745, sy_h, 1.42), (1.01, sy_h, 1.42)], radius=0.011, segs=6)
    sc_pts = [(0.75 + 0.23*(k/8.0), sy_h, 1.24 + 0.18*math.sin((k/8.0)*math.pi*0.75)) for k in range(9)]
    hb.tube("iron_forged", sc_pts, radius=0.008, segs=5)
    for hx_c in (0.81, 0.96):
        hb.tube("iron_forged", [(hx_c, sy_h, 1.42), (hx_c, sy_h, 1.26)], radius=0.006, segs=5)
    hb.box("varnished_teak", 0.885, sy_h, 1.15, 0.20, 0.032, 0.22, bevel=0.006)
    hb.box("brass_aged",     0.885, sy_h, 1.15, 0.165, 0.038, 0.175, bevel=0.002)
    hb.box("varnished_teak", 0.885, sy_h, 1.15, 0.145, 0.042, 0.155, bevel=0.001)
    for tz_s in (1.18, 1.12):
        hb.box("brass_aged", 0.885, sy_h, tz_s, 0.10, 0.046, 0.018, bevel=0.001)

    # Multi-tone Weathered Mediterranean Terracotta Hipped Barrel-Tile Roof (Z = 1.54 .. 2.16)
    hb.hip_barrel_roof(0.0, by_c, hw=0.88, hd=0.76, z_base=1.54, z_top=2.16, col_step=0.092)

    # HERO BREAKOUT 02: OXIDIZED VERDIGRIS-COPPER ROOF CUPOLA & SCULPTED BRASS OWL FINIAL!
    cx_k, cy_k, cz_k = 0.0, by_c, 2.12
    hb.box("verdigris_copper", cx_k, cy_k, cz_k + 0.05, 0.34, 0.34, 0.14, bevel=0.010)
    hb.box("verdigris_copper", cx_k, cy_k, cz_k + 0.13, 0.38, 0.38, 0.035, bevel=0.006)
    # Dark interior cupola lantern core + 4 square copper corner pillars & arched openings
    hb.box("carved_recess", cx_k, cy_k, cz_k + 0.25, 0.22, 0.22, 0.21, bevel=0.004)
    for sx_c in (-0.125, 0.125):
        for sy_c in (-0.125, 0.125):
            hb.box("verdigris_copper", cx_k + sx_c, cy_k + sy_c, cz_k + 0.25, 0.055, 0.055, 0.22, bevel=0.005)
    hb.box("verdigris_copper", cx_k, cy_k, cz_k + 0.365, 0.38, 0.38, 0.038, bevel=0.006)
    # Flared Ogee Oxidized Verdigris-Copper Cupola Cap (4-sided curved pyramid profile!)
    cap_prof = [(0.24, 0.00), (0.21, 0.03), (0.14, 0.08), (0.075, 0.14), (0.045, 0.18)]
    hb.lathe("verdigris_copper", cx_k, cy_k, cz_k + 0.38, cap_prof, segs=4, phase=math.pi*0.25, smooth=False)
    # Turned Brass Spire Orb, Cardinal Crossbars & HERO SCULPTED PERCHED BRASS OWL!
    oz_k = cz_k + 0.56
    hb.lathe("brass_aged", cx_k, cy_k, oz_k - 0.01, [(0.052, 0.0), (0.032, 0.03), (0.042, 0.055), (0.015, 0.085)], segs=10)
    hb.cyl("brass_aged", cx_k, cy_k, oz_k + 0.13, 0.010, 0.008, 0.14, segs=8)
    hb.cyl("brass_aged", cx_k, cy_k, oz_k + 0.12, 0.006, 0.006, 0.20, segs=6, rot=(0, math.pi/2, 0.35))
    hb.cyl("brass_aged", cx_k, cy_k, oz_k + 0.12, 0.006, 0.006, 0.20, segs=6, rot=(math.pi/2, 0, 0.35))
    oyaw = -0.62
    oc, os_ = math.cos(oyaw), math.sin(oyaw)
    def oloc(lx, ly, lz):
        return (cx_k + lx*oc - ly*os_, cy_k + lx*os_ + ly*oc, oz_k + 0.185 + lz)
    hb.sphere("brass_aged", *oloc(0, 0.004, 0.070), 0.052, sx=0.88, sy=0.84, sz=1.32, segs=12, rings=8)
    for sgn in (-1.0, 1.0):
        hb.sphere("brass_aged", *oloc(sgn*0.042, 0.010, 0.068), 0.034, sx=0.52, sy=0.90, sz=1.45, segs=8, rings=6, rot=(0.1, sgn*0.14, oyaw))
    hb.sphere("brass_aged", *oloc(0, -0.004, 0.148), 0.040, sx=1.02, sy=0.94, sz=0.92, segs=14, rings=10)
    for sgn in (-1.0, 1.0):
        hb.cyl("brass_aged", *oloc(sgn*0.026, -0.003, 0.188), 0.013, 0.002, 0.040, segs=6, rot=(0.08, sgn*0.42, oyaw))
        er = [oloc(sgn*0.017 + math.cos(2*math.pi*i/10)*0.012, -0.036, 0.150 + math.sin(2*math.pi*i/10)*0.012) for i in range(10)]
        hb.tube("brass_aged", er, radius=0.0045, segs=5, closed=True)
        hb.sphere("void_dark", *oloc(sgn*0.017, -0.038, 0.150), 0.007, sy=0.55, segs=8, rings=6)
    hb.cyl("brass_aged", *oloc(0, -0.042, 0.134), 0.011, 0.002, 0.026, segs=6, rot=(math.pi*0.64, 0, oyaw))

    # =========================================================================
    # E. BREAKOUT 03: SHUTTERED SIDE WINDOWS, REAR MASONIC EYE KEYSTONE & CLIMBING IVY!
    # =========================================================================
    # Left Flank (-X = -0.74): 2 warm-glowing windows with hinged oxidized sea-green louvered shutters!
    hb.shuttered_window(-0.74, -0.15, 0.88, rot_z=-math.pi*0.5, width=0.23, height=0.44)
    hb.shuttered_window(-0.74,  0.34, 0.88, rot_z=-math.pi*0.5, width=0.23, height=0.44)
    # Right Flank (+X = +0.74): 1 shuttered warm window behind the hanging sign
    hb.shuttered_window( 0.74,  0.22, 0.88, rot_z= math.pi*0.5, width=0.25, height=0.46)

    # Rear Facade (+Y = +0.70): Arched Stone Masonry Niche + HERO Breakout 03 MASONIC TRIANGLE EYE KEYSTONE!
    ry = 0.70
    hb.semidisc("carved_recess", 0.0, ry + 0.015, 0.90, 0.25, 0.035, rot_z=math.pi, segs=14)
    rear_arch = [(math.cos(math.pi*i/12.0)*0.27, ry + 0.030, 0.90 + math.sin(math.pi*i/12.0)*0.27) for i in range(13)]
    hb.tube("granite_carved", rear_arch, radius=0.036, segs=8)
    # Carved Keystone Stone Block crowning rear arch with raised Masonic Triangle & All-Seeing Eye!
    hb.box("granite_carved", 0.0, ry + 0.045, 1.19, 0.18, 0.065, 0.19, bevel=0.008)
    v_rl = Vector((-0.062, ry + 0.080, 1.135))
    v_rr = Vector(( 0.062, ry + 0.080, 1.135))
    v_rt = Vector(( 0.000, ry + 0.080, 1.245))
    for pa, pb in ((v_rl, v_rr), (v_rr, v_rt), (v_rt, v_rl)):
        mid = (pa + pb) * 0.5
        dv = pb - pa
        hb.box("granite_carved", mid.x, mid.y, mid.z, dv.length + 0.01, 0.016, 0.014, rot=(0, -math.atan2(dv.z, dv.x), 0), bevel=0.003)
    hb.sphere("brass_aged", 0.0, ry + 0.084, 1.175, 0.022, sx=1.3, sy=0.45, sz=0.7, segs=10, rings=6)
    hb.sphere("void_dark",  0.0, ry + 0.090, 1.175, 0.010, sy=0.5, segs=8, rings=5)
    hb.box("varnished_teak", 0.0, ry + 0.010, 0.56, 0.46, 0.04, 0.64, bevel=0.006)

    # Lush 3D Botanical Climbing Ivy on Left-Rear Wall & Front-Right Eave (matching gift-spec.jpg!)
    hb.ivy_vine([(-0.76,  0.66, 0.28), (-0.77, 0.58, 0.78), (-0.76, 0.46, 1.32), (-0.75, 0.04, 1.44)], leaves_per_seg=9, leaf_scale=0.042, seed=51)
    hb.ivy_vine([( 0.76, -0.52, 1.46), ( 0.56, -0.56, 1.48), ( 0.36, -0.56, 1.38)], leaves_per_seg=8, leaf_scale=0.038, seed=52)
    hb.ivy_vine([( 0.76,  0.58, 0.30), ( 0.77, 0.46, 0.92), ( 0.76, 0.32, 1.42)], leaves_per_seg=8, leaf_scale=0.040, seed=53)

    mesh = bpy.data.meshes.new("Gift_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Gift_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_gift(obj, mats, tex_size=2048):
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
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None) if win else None
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win
    if area and region:
        ov.update({"area": area, "region": region})

    t0 = time.time()
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"Gift UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("GiftBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("GiftBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
    img_nodes = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = img_target
        n.location = (450, 0)
        m.node_tree.nodes.active = n
        img_nodes[mk] = n

    def read_img_array(img):
        arr = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        return arr.reshape((img.size[1], img.size[0], 4))

    def bake_pass(btype, samples=1, target_img=None):
        t_img = target_img if target_img is not None else img_target
        for n in img_nodes.values():
            n.image = t_img
        scene.cycles.samples = samples
        t = time.time()
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=btype, margin=6 if t_img.size[0] >= 2048 else 4, use_clear=True)
        print(f"  Baked {btype} ({t_img.size[0]}x{t_img.size[1]}, {samples} spp) in {time.time()-t:.2f}s")
        return read_img_array(t_img).copy()

    saved_metal = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_metal[mk] = bsdf.inputs['Metallic'].default_value
        bsdf.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    img_target.colorspace_settings.name = 'Non-Color'
    base_lin = bake_pass('DIFFUSE', samples=1)
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Metallic'].default_value = saved_metal[mk]

    rough_lin = bake_pass('ROUGHNESS', samples=1)

    saved_em = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_em[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT', samples=1)

    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es
    emissive_lin = bake_pass('EMIT', samples=1)

    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL', samples=1)

    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 6
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 0.85
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_lin_raw = bake_pass('EMIT', samples=3, target_img=img_ao)
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ao_nodes[mk])
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es

    ao_small = np.clip(ao_lin_raw[:, :, 0], 0.0, 1.0)
    ao_up = np.repeat(np.repeat(ao_small, 2, axis=0), 2, axis=1)
    p = np.pad(ao_up, 1, mode='edge')
    ao_val = ((p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:]) / 9.0)[:, :, None]

    ao_curve = 0.18 + 0.82 * np.power(ao_val, 1.50)
    albedo_lin = np.clip(base_lin[:, :, :3] * ao_curve, 0.0, 1.0)
    albedo_srgb = np.clip(np.power(albedo_lin, 1.0 / 2.02) * 0.86, 0.0, 0.87)
    albedo_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    albedo_out[:, :, :3] = albedo_srgb

    r_ch = np.clip(rough_lin[:, :, 0:1], 0.08, 1.0)
    m_ch = np.clip(metal_lin[:, :, 0:1], 0.0, 1.0)
    gloss = np.power(1.0 - r_ch, 1.75)
    dielectric_spec = gloss * 0.34
    metal_spec = np.power(np.clip(base_lin[:, :, :3], 0.0, 1.0), 1.0 / 2.2) * (0.35 + 0.65 * gloss)
    spec_rgb = np.clip((dielectric_spec * (1.0 - m_ch) + metal_spec * m_ch) * (0.35 + 0.65 * ao_val), 0.0, 0.92)
    spec_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spec_out[:, :, :3] = spec_rgb

    em_srgb = np.clip(np.power(np.clip(emissive_lin[:, :, :3] * 0.45, 0.0, 1.0), 1.0 / 2.2), 0.0, 1.0)
    em_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    em_out[:, :, :3] = em_srgb

    norm_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    norm_out[:, :, :3] = np.clip(normal_arr[:, :, :3], 0.0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)

    def save_clean_webp(arr, filename, quality=92):
        out_path = os.path.join(MODELS_DIR, filename)
        im = bpy.data.images.new(filename, tex_size, tex_size, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(arr.ravel())
        im.filepath_raw = out_path
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = quality
        im.save()
        bpy.data.images.remove(im)
        print(f"  Saved {filename}: {os.path.getsize(out_path)} bytes")
        return out_path

    p_albedo = save_clean_webp(albedo_out, "gift-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "gift-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "gift-spec.webp",   quality=88)
    p_emiss  = save_clean_webp(em_out,     "gift-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    # Apply baked material & render transparent icon + hero preview + 2 macro close-ups
    baked_mat = bpy.data.materials.new("Gift_Baked_PBR")
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')

    def load_tex(path, non_color=False):
        im = bpy.data.images.load(path)
        im.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn

    t_alb = load_tex(p_albedo, non_color=False)
    t_nrm = load_tex(p_normal, non_color=True)
    t_spc = load_tex(p_spec,   non_color=True)
    t_emi = load_tex(p_emiss,  non_color=False)
    links.new(t_alb.outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.95
    links.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    inv = nodes.new('ShaderNodeInvert')
    links.new(t_spc.outputs['Color'], inv.inputs['Color'])
    links.new(inv.outputs['Color'], bsdf.inputs['Roughness'])
    links.new(t_emi.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 2.4
    obj.data.materials.clear()
    obj.data.materials.append(baked_mat)

    col = bpy.context.collection
    def add_l(name, ltype, energy, color, loc, rot_deg, size=4.0):
        ld = bpy.data.lights.new(name=name, type=ltype)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, 'size') and ltype == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)

    add_l("Studio_Sun",  'SUN',  3.7, (1.00, 0.93, 0.82), (4.5, -5.5, 6.5), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 85.0, (0.66, 0.80, 0.95), (-4.5, -3.5, 4.0), (58, 0, -52), size=4.5)
    add_l("Studio_Rim",  'AREA', 95.0, (1.00, 0.84, 0.64), (2.0, 5.0, 3.8),  (118, 0, 15), size=3.5)
    world = bpy.data.worlds.new("MoodyCoastalStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.09, 0.13, 0.17, 1.0)
        bg.inputs[1].default_value = 0.72

    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.46))

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cam_data = bpy.data.cameras.new("GiftCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 3.80
    cam_obj = bpy.data.objects.new("GiftCam", cam_data)
    col.objects.link(cam_obj)
    icon_center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.49))
    cam_pos = icon_center + Vector((-5.8, -6.8, 4.8)).normalized() * 10.0
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (icon_center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    render_ov = {"scene": scene}
    if win:
        render_ov["window"] = win

    # 1. Transparent 320x320 catalog icon
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    icon_path = os.path.join(ICONS_DIR, "icon-gift.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 2. Hero 3/4 Preview matching gift-spec.jpg angle (FULL Owl Finial + Hanging Sign framed!)
    cam_data.type = 'PERSP'
    cam_data.lens = 40.0
    cam_obj.location = Vector((-3.35, -4.15, 2.95))
    cam_obj.rotation_euler = (Vector((0.06, -0.02, 1.42)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "gift_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 3. Macro Close-Up of Breakout 01 (Vitrines, Smooth Scalloped Awning, Signboard & Unobstructed Gable Eye Crest!)
    cam_data.lens = 48.0
    cam_obj.location = Vector((-0.52, -2.55, 1.38))
    cam_obj.rotation_euler = (Vector((0.0, -0.58, 1.18)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "gift_vitrines_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 4. Macro Close-Up of Breakout 02 (FULL Copper Cupola + Brass Owl Finial + Hanging Wrought-Iron CURIOS Sign!)
    cam_data.lens = 42.0
    cam_obj.location = Vector((2.65, -2.65, 2.45))
    cam_obj.rotation_euler = (Vector((0.28, -0.10, 2.02)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "gift_roof_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "gift.blend")
    glb_path   = os.path.join(BLENDER_DIR, "gift.glb")
    for stale in (blend_path + "1", blend_path + "@"):
        if os.path.exists(stale):
            try:
                os.remove(stale)
            except OSError:
                pass
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', use_selection=False)

    # Export single-draw-call UV-textured .babylon with strict post-dedup CW winding (pos === 0)!
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uv_layer = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)

    positions, normals, uvs, indices = [], [], [], []
    vert_map = {}

    for tri in me.loop_triangles:
        r_pts, r_nrm, r_uvs = [], [], []
        for li in (tri.loops[0], tri.loops[1], tri.loops[2]):
            loop = me.loops[li]
            v = me.vertices[loop.vertex_index]
            wp = mw @ v.co
            px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
            rn = me.corner_normals[li].vector if has_cn else v.normal
            wn = nmat @ rn
            wn = wn.normalized() if wn.length > 1e-8 else Vector((0.0, 0.0, 1.0))
            nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uv_layer[li].uv.x), 4), round(float(uv_layer[li].uv.y), 4)
            r_pts.append((px, py, pz)); r_nrm.append((nx, ny, nz)); r_uvs.append((u, vv))

        v_out = []
        for k in (0, 1, 2):
            px, py, pz = r_pts[k]; nx, ny, nz = r_nrm[k]; u, vv = r_uvs[k]
            key = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vert_map.get(key)
            if idx is None:
                idx = len(positions) // 3
                vert_map[key] = idx
                positions.extend((px, py, pz)); normals.extend((nx, ny, nz)); uvs.extend((u, vv))
            v_out.append(idx)

        a, b_i, d = v_out[0]*3, v_out[1]*3, v_out[2]*3
        e1 = (positions[b_i]-positions[a], positions[b_i+1]-positions[a+1], positions[b_i+2]-positions[a+2])
        e2 = (positions[d]-positions[a],   positions[d+1]-positions[a+1],   positions[d+2]-positions[a+2])
        cx, cy, cz = e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0]
        navg = (normals[a]+normals[b_i]+normals[d], normals[a+1]+normals[b_i+1]+normals[d+1], normals[a+2]+normals[b_i+2]+normals[d+2])
        if cx*navg[0] + cy*navg[1] + cz*navg[2] > 0.0:
            v_out = [v_out[0], v_out[2], v_out[1]]
        indices.extend(v_out)
    ev.to_mesh_clear()

    def tex_slot(fname, level=1.0):
        return {
            "name": fname, "level": level, "hasAlpha": False,
            "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1,
            "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True,
        }

    babylon_data = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0],
        "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "gift_baked_hero", "id": "gift_baked_hero", "uniqueId": 4601,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.74, 0.72, 0.70],
            "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 0.90, 0.76],
            "specularPower": 40,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("gift-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("gift-normal.webp", level=0.88),
            "specularTexture": tex_slot("gift-spec.webp",   level=1.0),
            "emissiveTexture": tex_slot("gift-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "gift_hero_baked", "id": "gift_hero_baked", "uniqueId": 4602, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "gift_baked_hero", "materialUniqueId": 4601,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "gift.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO GIFT v2 (1:1 Concept) -> gift.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_gift_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "gift")
    bake_and_export_gift(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
