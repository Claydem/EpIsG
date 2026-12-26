"""Hero Café «Прилив» (cafe, 2x2 tiles) — Exact 1:1 Match to assets/concepts/cafe-spec.png!

Built strictly per .agents/rules/3d_art_pipeline.md:
- Raised weathered granite masonry terrace platform (2x2 tiles) with staggered beveled ashlar blocks,
  damp coastal moss skirt, recessed 6-step front-left stone staircase with wrought-iron handrail,
  carved corner granite piers with stone ball finials, and ornate forged wrought-iron filigree railings
- One-story weathered antique-cream Mediterranean stucco bistro building with alternating granite
  corner quoins, stone cornice, tall arched warm-glowing wood-mullioned windows, and 3D climbing ivy
- Breakout 01 (Bistro Terrace & Marquee):
  * Sloped navy-and-cream striped scalloped canvas marquee awning with cast-iron frame & posts
  * 4 stone-patio bistro tables draped in folded white linen tablecloths with warm glowing brass
    tabletop candle lanterns + 8 curved bentwood/iron Parisian bistro chairs
  * Recessed double teak French glass doors (slightly ajar showing glowing interior bistro bar!),
    twin warm brass carriage wall lanterns, wooden A-frame chalkboard menu sign, potted terracotta shrub
- Breakout 02 (Brass Owl Weathervane):
  * Multi-tone aged Mediterranean terracotta hipped barrel-tile roof with 3D barrel ribs & ridge caps
  * Hero-sculpted tarnished-brass perched OWL WEATHERVANE with tufted ears, facial discs, hooked beak,
    folded feathered wings, arrow & N/S/E/W cardinal crossarms crowning the roof ridge!
- Breakout 03 (Occult Keystone & Ironwork):
  * Grand carved-stone arched doorway topped by a sculpted 3D OWL-HEAD KEYSTONE and a deeply recessed
    Masonic Triangle + 3D All-Seeing Eye (carved eyelids, sclera, brass iris ring, pupil) + sunburst rays!
  * Intricate forged wrought-iron scrollwork filigree balustrade with occult diamond/eye medallions!
- 2K Cycles procedural PBR bake (cafe-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Gritty Moody Mediterranean Bistro!)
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

    # 1. Weathered Antique-Cream Mediterranean Bistro Stucco Plaster (warm aged stone-cream with damp stains!)
    m, nt, nodes, links, bsdf, tc = make_base("stucco_bistro")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 3.4, detail=10.0, rough=0.70, dist=0.26)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
    vor = nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 9.0
    links.new(tc.outputs['Object'], vor.inputs['Vector'])
    mw = nodes.new('ShaderNodeMix')
    mw.data_type = 'FLOAT'
    mw.inputs['Factor'].default_value = 0.34
    links.new(n1.outputs['Fac'], mw.inputs['A'])
    links.new(n2.outputs['Fac'], mw.inputs['B'])
    rw = add_ramp(nodes, links, mw.outputs['Result'], [
        (0.22, (0.20, 0.175, 0.135)),
        (0.50, (0.41, 0.370, 0.295)),
        (0.80, (0.55, 0.505, 0.415)),
        (0.94, (0.61, 0.565, 0.470)),
    ])
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    dmr = nodes.new('ShaderNodeMapRange')
    dmr.clamp = True
    dmr.inputs['From Min'].default_value = 0.44
    dmr.inputs['From Max'].default_value = 0.88
    dmr.inputs['To Min'].default_value = 0.44
    dmr.inputs['To Max'].default_value = 0.0
    links.new(sep.outputs['Z'], dmr.inputs['Value'])
    mdamp = nodes.new('ShaderNodeMix')
    mdamp.data_type = 'RGBA'
    mdamp.inputs['B'].default_value = (0.10, 0.115, 0.075, 1.0)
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
    add_bump(nodes, links, bmix.outputs['Value'], bsdf, strength=0.42, dist=0.018)

    # 2. Weathered Coastal Granite Masonry Plinth, Carved Arch Surround & Damp Moss Skirt
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.13, 0.125, 0.100), (0.28, 0.265, 0.215), (0.42, 0.395, 0.325), True,  0.56),
        ("granite_carved", (0.17, 0.165, 0.138), (0.35, 0.330, 0.270), (0.50, 0.470, 0.390), False, 0.40),
        ("granite_paving", (0.12, 0.115, 0.095), (0.24, 0.225, 0.185), (0.36, 0.340, 0.280), False, 0.50),
        ("granite_moss",   (0.052,0.075, 0.044), (0.115,0.145, 0.088), (0.20, 0.215, 0.145), True,  0.62),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.6, detail=10.0, rough=0.68, dist=0.24)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 10.5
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
            mrm.inputs['From Min'].default_value = 0.02
            mrm.inputs['From Max'].default_value = 0.28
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
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.020)

    # 3. Aged Mediterranean Terracotta Barrel Roof Tiles & Planter Clay (3 weathered clay tones!)
    for tname, c0, c1, c2 in (
        ("terracotta_a", (0.17, 0.064, 0.032), (0.35, 0.140, 0.068), (0.50, 0.220, 0.115)),
        ("terracotta_b", (0.12, 0.048, 0.026), (0.27, 0.108, 0.056), (0.40, 0.172, 0.090)),
        ("terracotta_c", (0.21, 0.084, 0.042), (0.42, 0.180, 0.090), (0.56, 0.260, 0.138)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(tname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 5.8, detail=9.0, rough=0.70, dist=0.25)
        n2 = add_noise(nodes, links, tc.outputs['Object'], 26.0, detail=5.0, rough=0.74)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.35
        links.new(n1.outputs['Fac'], mf.inputs['A'])
        links.new(n2.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.22, c0), (0.54, c1), (0.84, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.78
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=0.45, dist=0.016)

    # 4. Marquee Awning Canvas (Slate-Navy & Aged Cream Stripes) + Draped White Linen Tablecloths!
    for cname, c0, c1, c2, rough in (
        ("awning_navy",      (0.038, 0.072, 0.130), (0.075, 0.135, 0.235), (0.125, 0.205, 0.330), 0.86),
        ("awning_cream",     (0.320, 0.305, 0.265), (0.500, 0.480, 0.425), (0.630, 0.605, 0.540), 0.88),
        ("tablecloth_linen", (0.380, 0.372, 0.345), (0.580, 0.568, 0.530), (0.720, 0.705, 0.665), 0.84),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70)
        n2 = add_noise(nodes, links, tc.outputs['Object'], 48.0, detail=4.0, rough=0.72)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.35
        links.new(n1.outputs['Fac'], mf.inputs['A'])
        links.new(n2.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=0.30, dist=0.008)

    # 5. Varnished Dark Teak Bistro Doors, Window Frames, Interior Bar & Bentwood Chairs
    for wname, c0, c1, c2, rough, scale_xyz in (
        ("varnished_teak", (0.055, 0.026, 0.012), (0.135, 0.066, 0.030), (0.225, 0.115, 0.054), 0.42, (8.0, 2.0, 6.0)),
        ("bistro_wood",    (0.085, 0.044, 0.020), (0.175, 0.095, 0.045), (0.275, 0.155, 0.078), 0.52, (4.0, 8.0, 6.0)),
        ("chalkboard_slate",(0.018, 0.022, 0.026),(0.035, 0.040, 0.046), (0.062, 0.068, 0.075), 0.90, (10.0,10.0,10.0)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ng = add_noise(nodes, links, mp.outputs['Vector'], 4.2, detail=9.0, rough=0.66, dist=0.72)
        rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=0.36, dist=0.012)

    # 6. Tarnished Antique Brass (Owl Weathervane, Lanterns, Espresso Urn), Forged Iron (Filigree Railings!), Verdigris
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("brass_aged",       [(0.24, (0.24, 0.16, 0.05)), (0.56, (0.56, 0.40, 0.14)), (0.84, (0.76, 0.58, 0.22))], 0.88, 0.18, 0.40, 0.22),
        ("iron_forged",      [(0.26, (0.028,0.032,0.038)),(0.58, (0.052,0.056,0.064)),(0.82, (0.14, 0.072,0.038))], 0.80, 0.34, 0.62, 0.42),
        ("verdigris_copper", [(0.22, (0.068,0.145,0.115)),(0.50, (0.140,0.320,0.265)),(0.76, (0.235,0.455,0.375))], 0.58, 0.34, 0.66, 0.38),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 9.5, detail=9.0, rough=0.70, dist=0.24)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.8, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 7. Foliage, Carved Relief Recesses, Eye Sclera & Void Dark
    for fname, c0, c1, c2, rough, met in (
        ("ivy_leaf",      (0.038, 0.092, 0.030), (0.085, 0.178, 0.052), (0.152, 0.265, 0.078), 0.54, 0.0),
        ("shrub_foliage", (0.028, 0.068, 0.025), (0.060, 0.130, 0.045), (0.110, 0.205, 0.068), 0.72, 0.0),
        ("bark_dark",     (0.045, 0.032, 0.022), (0.095, 0.068, 0.045), (0.155, 0.110, 0.072), 0.88, 0.0),
        ("carved_recess", (0.042, 0.038, 0.032), (0.076, 0.070, 0.058), (0.115, 0.105, 0.086), 0.92, 0.0),
        ("eye_sclera",    (0.32,  0.30,  0.24),  (0.46,  0.43,  0.35),  (0.56,  0.52,  0.43),  0.62, 0.0),
        ("void_dark",     (0.008, 0.010, 0.014), (0.016, 0.020, 0.024), (0.025, 0.028, 0.034), 0.96, 0.0),
        ("chalk_text",    (0.56,  0.55,  0.50),  (0.72,  0.70,  0.64),  (0.84,  0.82,  0.76),  0.86, 0.0),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.010)

    # 8. Warm Glowing Bistro Interior Windows, Tabletop Candles & Wall Carriage Lanterns
    for ename, base_c, em_c, em_s in (
        ("window_warm",   (0.74, 0.46, 0.16), (0.94, 0.58, 0.20), 2.3),
        ("interior_warm", (0.48, 0.28, 0.11), (0.62, 0.36, 0.13), 1.25),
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
# 2. High-Detail Sculpted BMesh Builder (Parallel-Transport Tube + Bistro Props!)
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, segs=1, smooth=False):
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), cap=True, smooth=True, bevel_caps=0.0):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if bevel_caps > 0.0 and cap:
            cap_edges = [e for e in b2.edges if any(len(f.verts) > 4 for f in e.link_faces)]
            if cap_edges:
                bmesh.ops.bevel(b2, geom=cap_edges, offset=min(bevel_caps, r1*0.3, r2*0.3, h*0.25), segments=1, affect='EDGES', clamp_overlap=True)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, segs=14, rings=10, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def lathe(self, mk, cx, cy, z0, profile, segs=14, phase=0.0, smooth=True, cap_bottom=True, cap_top=True):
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

    def tube(self, mk, pts, radius=0.025, segs=8, smooth=True, closed=False):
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

    def ivy_leaf(self, cx, cy, cz, scale=0.062, rot=(0, 0, 0)):
        b2 = bmesh.new()
        s = scale
        pts_top = [
            (0.0, -s * 0.45, 0.008), (-s * 0.58, -s * 0.05, 0.012), (-s * 0.36, s * 0.45, 0.004),
            (0.0,  s * 0.92, -0.012), ( s * 0.36,  s * 0.45, 0.004), ( s * 0.58, -s * 0.05, 0.012),
        ]
        vt = [b2.verts.new(p) for p in pts_top]
        vb = [b2.verts.new((p[0], p[1], p[2] - 0.010)) for p in pts_top]
        b2.faces.new(vt)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)):
            ni = (i + 1) % len(vt)
            b2.faces.new((vt[i], vb[i], vb[ni], vt[ni]))
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "ivy_leaf", smooth=True)

    def ivy_vine(self, pts, leaves_per_seg=9, leaf_scale=0.062, seed=42):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.013 * (1.0 - 0.40 * t), segs=5, smooth=True)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t)
                off = Vector((rng.uniform(-0.055, 0.055), rng.uniform(-0.055, 0.055), rng.uniform(-0.042, 0.042)))
                sc = leaf_scale * rng.uniform(0.72, 1.32)
                rot = (rng.uniform(-0.75, 0.85), rng.uniform(-0.65, 0.65), rng.uniform(0, 2 * math.pi))
                self.ivy_leaf(*(p + off), scale=sc, rot=rot)

    def semidisc(self, mk, cx, cy, cz, radius, depth, rot_z=0.0, segs=16, smooth=False):
        """Upper semicircular arch disc (0..pi only) so fanlights & tympanums never protrude downward into doorways."""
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

    def arched_window(self, wx, wy, wz, rot_z=0.0, width=0.46, height=0.82):
        """Tall Mediterranean arched bistro window with carved limestone arch surround, warm interior glow & teak mullions."""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, wz + lz)
        hw = width * 0.5
        rect_h = height - hw
        z_bot = -height * 0.5
        z_spring = z_bot + rect_h

        # Beveled limestone sill & side pilasters
        self.box("granite_carved", *loc(0, -0.042, z_bot - 0.025), width + 0.16, 0.12, 0.060, rot=(0, 0, rot_z), bevel=0.008)
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", *loc(sgn*(hw + 0.036), -0.024, z_bot + rect_h*0.5), 0.072, 0.085, rect_h, rot=(0, 0, rot_z), bevel=0.007)
            self.box("granite_carved", *loc(sgn*(hw + 0.042), -0.034, z_spring), 0.095, 0.105, 0.042, rot=(0, 0, rot_z), bevel=0.005)
        # Sculpted semi-circular stone arch surround + small trapezoidal keystone!
        arch_pts = [loc(math.cos(math.pi * i / 12.0) * (hw + 0.036), -0.030, z_spring + math.sin(math.pi * i / 12.0) * (hw + 0.036)) for i in range(13)]
        self.tube("granite_carved", arch_pts, radius=0.042, segs=8)
        self.box("granite_carved", *loc(0, -0.046, z_spring + hw + 0.045), 0.078, 0.078, 0.095, rot=(0, 0, rot_z), bevel=0.008)

        # Warm glowing arched window glass (upper semidisc + lower rect -> ZERO overlap & ZERO z-fighting!)
        self.box("window_warm", *loc(0, -0.015, z_bot + rect_h*0.5), width*0.92, 0.024, rect_h, rot=(0, 0, rot_z), bevel=0.0)
        self.semidisc("window_warm", *loc(0, -0.015, z_spring), hw*0.92, 0.024, rot_z=rot_z, segs=14, smooth=False)
        # Varnished teak sash mullions + arched fanlight spokes
        self.box("varnished_teak", *loc(0, -0.030, z_bot + rect_h*0.5), 0.024, 0.028, rect_h, rot=(0, 0, rot_z), bevel=0.002)
        self.box("varnished_teak", *loc(0, -0.030, z_spring), width*0.94, 0.028, 0.028, rot=(0, 0, rot_z), bevel=0.002)
        self.box("varnished_teak", *loc(0, -0.030, z_bot + rect_h*0.48), width*0.92, 0.026, 0.022, rot=(0, 0, rot_z), bevel=0.002)
        for ang_deg in (45, 90, 135):
            a = math.radians(ang_deg)
            p0 = loc(0, -0.032, z_spring)
            p1 = loc(math.cos(a)*hw*0.92, -0.032, z_spring + math.sin(a)*hw*0.92)
            self.tube("varnished_teak", [p0, p1], radius=0.010, segs=6)
        inner_arch = [loc(math.cos(math.pi * i / 12.0) * (hw * 0.90), -0.032, z_spring + math.sin(math.pi * i / 12.0) * (hw * 0.90)) for i in range(13)]
        self.tube("varnished_teak", inner_arch, radius=0.014, segs=6)

    def filigree_railing(self, p0, p1, z_base, h=0.38):
        """Breakout 03: Ornate forged wrought-iron filigree balustrade with C-scrolls & occult eye-diamond medallions!"""
        x0, y0 = p0; x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 0.22:
            return
        ang = math.atan2(dy, dx)
        ux, uy = dx / dist, dy / dist
        mx, my = 0.5*(x0+x1), 0.5*(y0+y1)
        # Low beveled weathered granite plinth curb beneath the ironwork
        self.box("granite_plinth", mx, my, z_base + 0.075, dist, 0.145, 0.15, rot=(0, 0, ang), bevel=0.010)
        self.box("granite_carved", mx, my, z_base + 0.165, dist + 0.02, 0.175, 0.040, rot=(0, 0, ang), bevel=0.008)

        z_lo = z_base + 0.21
        z_hi = z_base + 0.18 + h
        z_mid = 0.5 * (z_lo + z_hi)
        span_h = z_hi - z_lo
        # Top molded iron handrail + bottom bar + sub-rail
        self.tube("iron_forged", [(x0, y0, z_hi), (x1, y1, z_hi)], radius=0.020, segs=8)
        self.tube("iron_forged", [(x0, y0, z_hi - 0.048), (x1, y1, z_hi - 0.048)], radius=0.010, segs=6)
        self.tube("iron_forged", [(x0, y0, z_lo), (x1, y1, z_lo)], radius=0.013, segs=6)

        # Repeating ornamental wrought-iron bays with vertical spears, paired C-scrolls & central occult diamond/eye ring!
        n_bays = max(1, int(round((dist - 0.08) / 0.44)))
        bay_w = (dist - 0.06) / n_bays
        for b in range(n_bays):
            t_c = 0.03 + (b + 0.5) * bay_w
            cx_b, cy_b = x0 + ux * t_c, y0 + uy * t_c
            # Vertical framing stanchions
            for s_end in (-0.48, 0.48):
                tx = cx_b + ux * (s_end * bay_w)
                ty = cy_b + uy * (s_end * bay_w)
                self.tube("iron_forged", [(tx, ty, z_lo), (tx, ty, z_hi)], radius=0.011, segs=6)
            # Central subtle occult diamond/almond medallion with small brass stud!
            rh = span_h * 0.30
            rw = min(bay_w * 0.19, 0.095)
            d_pts = [
                (cx_b, cy_b, z_mid + rh),
                (cx_b + ux * rw, cy_b + uy * rw, z_mid),
                (cx_b, cy_b, z_mid - rh),
                (cx_b - ux * rw, cy_b - uy * rw, z_mid),
            ]
            self.tube("iron_forged", d_pts, radius=0.009, segs=6, closed=True)
            self.sphere("brass_aged", cx_b, cy_b, z_mid, 0.017, segs=8, rings=6)
            # Symmetrical forged C-scroll volutes flanking the medallion!
            for sgn in (-1.0, 1.0):
                sc_pts = []
                for k in range(9):
                    u = k / 8.0
                    a = -0.35 * math.pi + u * 1.65 * math.pi
                    r_sc = (0.048 + 0.036 * math.sin(u * math.pi)) * min(1.0, bay_w / 0.42)
                    off_l = sgn * (rw + 0.055 + math.cos(a) * r_sc)
                    off_z = math.sin(a) * (span_h * 0.34)
                    sc_pts.append((cx_b + ux * off_l, cy_b + uy * off_l, z_mid + off_z))
                self.tube("iron_forged", sc_pts, radius=0.0085, segs=6)

    def wall_lantern(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir[0] * 0.11, out_dir[1] * 0.11
        self.box("iron_forged", x, y, z, 0.052, 0.036, 0.13, bevel=0.004)
        self.tube("iron_forged", [(x, y, z + 0.04), (x + ox, y + oy, z + 0.055), (x + ox, y + oy, z - 0.015)], radius=0.010, segs=6)
        lx, ly = x + ox, y + oy
        self.cyl("lantern_glow", lx, ly, z - 0.095, 0.040, 0.056, 0.125, segs=6, smooth=False)
        self.cyl("iron_forged",  lx, ly, z - 0.020, 0.070, 0.012, 0.055, segs=6, smooth=False)
        self.cyl("brass_aged",   lx, ly, z - 0.165, 0.042, 0.015, 0.038, segs=6, smooth=False)

    def bistro_table_set(self, tx, ty, z0, yaw=0.0):
        """Breakout 01: Draped white-linen bistro table with glowing brass candle lantern & 2 Parisian chairs!"""
        c, s = math.cos(yaw), math.sin(yaw)
        def loc(lx, ly, lz):
            return (tx + lx*c - ly*s, ty + lx*s + ly*c, z0 + lz)

        # Forged iron pedestal & tripod feet
        self.cyl("iron_forged", *loc(0, 0, 0.17), 0.024, 0.022, 0.34, segs=8)
        for k in range(3):
            a = yaw + 2.0 * math.pi * k / 3.0
            self.tube("iron_forged", [(tx, ty, z0 + 0.08), (tx + math.cos(a)*0.15, ty + math.sin(a)*0.15, z0 + 0.015)], radius=0.013, segs=6)

        # Sculpted draped white-linen square tablecloth (tapered tabletop + drooping ruffled corners!)
        b2 = bmesh.new()
        hw = 0.205
        # Top tabletop rim & drooping scalloped hem rings
        z_top = 0.355
        z_drop = 0.175
        ring_top = [
            b2.verts.new((-hw, -hw, z_top)), b2.verts.new((0, -hw, z_top)), b2.verts.new((hw, -hw, z_top)),
            b2.verts.new((hw, 0, z_top)), b2.verts.new((hw, hw, z_top)), b2.verts.new((0, hw, z_top)),
            b2.verts.new((-hw, hw, z_top)), b2.verts.new((-hw, 0, z_top)),
        ]
        ring_mid = [
            b2.verts.new((-hw*1.06, -hw*1.06, z_top - 0.07)), b2.verts.new((0, -hw*1.02, z_top - 0.07)),
            b2.verts.new((hw*1.06, -hw*1.06, z_top - 0.07)), b2.verts.new((hw*1.02, 0, z_top - 0.07)),
            b2.verts.new((hw*1.06, hw*1.06, z_top - 0.07)), b2.verts.new((0, hw*1.02, z_top - 0.07)),
            b2.verts.new((-hw*1.06, hw*1.06, z_top - 0.07)), b2.verts.new((-hw*1.02, 0, z_top - 0.07)),
        ]
        # Corners hang noticeably lower like a real draped square linen cloth!
        ring_bot = [
            b2.verts.new((-hw*1.12, -hw*1.12, z_drop - 0.045)), b2.verts.new((0, -hw*1.03, z_drop + 0.035)),
            b2.verts.new((hw*1.12, -hw*1.12, z_drop - 0.045)), b2.verts.new((hw*1.03, 0, z_drop + 0.035)),
            b2.verts.new((hw*1.12, hw*1.12, z_drop - 0.045)), b2.verts.new((0, hw*1.03, z_drop + 0.035)),
            b2.verts.new((-hw*1.12, hw*1.12, z_drop - 0.045)), b2.verts.new((-hw*1.03, 0, z_drop + 0.035)),
        ]
        vc_top = b2.verts.new((0, 0, z_top + 0.008))
        vc_bot = b2.verts.new((0, 0, z_drop + 0.05))
        for i in range(8):
            ni = (i + 1) % 8
            b2.faces.new((vc_top, ring_top[i], ring_top[ni]))
            b2.faces.new((ring_top[i], ring_mid[i], ring_mid[ni], ring_top[ni]))
            b2.faces.new((ring_mid[i], ring_bot[i], ring_bot[ni], ring_mid[ni]))
            b2.faces.new((ring_bot[ni], ring_bot[i], vc_bot))
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler((0, 0, yaw), 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(tx, ty, z0), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "tablecloth_linen", smooth=True)

        # Glowing tabletop brass hurricane candle lantern + miniature ceramic saucers!
        self.cyl("brass_aged",   *loc(0, 0, 0.375), 0.036, 0.030, 0.028, segs=10)
        self.cyl("lantern_glow", *loc(0, 0, 0.425), 0.028, 0.032, 0.075, segs=8, smooth=True)
        self.cyl("brass_aged",   *loc(0, 0, 0.472), 0.038, 0.010, 0.028, segs=10)
        for sx_c in (-0.11, 0.11):
            self.cyl("tablecloth_linen", *loc(sx_c, 0.04*sx_c*4, 0.368), 0.032, 0.038, 0.012, segs=10)
            self.cyl("tablecloth_linen", *loc(sx_c, 0.04*sx_c*4, 0.384), 0.018, 0.022, 0.024, segs=8)

        # 2 Curved Parisian Bentwood / Iron Bistro Chairs opposite each other!
        for sgn, ch_off in ((-1.0, 0.16), (1.0, -0.14)):
            ch_yaw = yaw + (0.0 if sgn < 0 else math.pi) + ch_off
            cc, ss = math.cos(ch_yaw), math.sin(ch_yaw)
            cx_ch, cy_ch, _ = loc(sgn * 0.285, 0.0, 0.0)
            def cloc(lx, ly, lz):
                return (cx_ch + lx*cc - ly*ss, cy_ch + lx*ss + ly*cc, z0 + lz)
            # Round bentwood seat
            self.cyl("bistro_wood", *cloc(0, 0, 0.215), 0.105, 0.105, 0.024, segs=12)
            # 4 slender splayed dark-wood/iron chair legs
            for k in range(4):
                la = math.pi * 0.25 + k * math.pi * 0.5
                p_top = cloc(math.cos(la)*0.078, math.sin(la)*0.078, 0.21)
                p_bot = cloc(math.cos(la)*0.098, math.sin(la)*0.098, 0.0)
                self.tube("varnished_teak", [p_top, p_bot], radius=0.010, segs=5)
            # Iconic curved Parisian bistro hoop backrest!
            hoop = [cloc(-0.088 - math.sin(math.pi*i/8)*0.020, -0.090 + 0.180*i/8.0, 0.22 + math.sin(math.pi*i/8)*0.22) for i in range(9)]
            self.tube("varnished_teak", hoop, radius=0.011, segs=6)
            inner_h = [cloc(-0.092, -0.045 + 0.090*i/6.0, 0.22 + math.sin(math.pi*i/6)*0.155) for i in range(7)]
            self.tube("varnished_teak", inner_h, radius=0.008, segs=5)

    def terracotta_potted_shrub(self, cx, cy, z0, scale=1.0, seed=19):
        """Weathered terracotta Mediterranean planter pot with layered woody dark-green shrub."""
        rng = random.Random(seed)
        s = scale
        self.lathe("terracotta_a", cx, cy, z0, [
            (0.085*s, 0.0), (0.125*s, 0.18*s), (0.145*s, 0.22*s), (0.145*s, 0.26*s), (0.118*s, 0.26*s)
        ], segs=12, smooth=True)
        self.cyl("bark_dark", cx, cy, z0 + 0.25*s, 0.11*s, 0.11*s, 0.03*s, segs=10)
        for i in range(9):
            a = 2.0 * math.pi * i / 9.0 + rng.uniform(-0.2, 0.2)
            r = (0.04 + 0.075 * (i % 2)) * s
            hz = (0.31 + 0.12 * ((i % 3) / 2.0)) * s
            self.sphere("shrub_foliage", cx + math.cos(a)*r, cy + math.sin(a)*r, z0 + hz,
                        0.095*s*rng.uniform(0.8, 1.15), sx=0.95, sy=0.95, sz=1.18, segs=8, rings=6, smooth=True)
        self.sphere("shrub_foliage", cx, cy, z0 + 0.45*s, 0.105*s, sx=0.92, sy=0.92, sz=1.22, segs=8, rings=6, smooth=True)

    def hip_barrel_roof(self, cx, cy, hw, hd, z_base, z_top, col_step=0.140):
        """Mediterranean weathered terracotta barrel-tile hipped roof with solid underlay + 3D barrel ribs & ridge caps."""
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
        n_fb = max(6, int(round((2 * hw - 0.16) / col_step)))
        for sy in (-1.0, 1.0):
            for ic in range(n_fb + 1):
                px = -hw + 0.08 + ic * ((2 * hw - 0.16) / n_fb)
                t_max = 1.0 if abs(px) <= rx else max(0.0, (hw - abs(px)) / max(0.05, hd))
                if t_max < 0.12:
                    continue
                p0 = (cx + px, cy + sy * hd, z_base + 0.026)
                p1 = (cx + px, cy + sy * hd * (1.0 - t_max), z_base + (z_top - z_base) * t_max + 0.030)
                self.tube(mats_t[ic % 3], [p0, p1], radius=0.038, segs=6)
        n_lr = max(5, int(round((2 * hd - 0.16) / col_step)))
        for sx in (-1.0, 1.0):
            for ic in range(n_lr + 1):
                py = -hd + 0.08 + ic * ((2 * hd - 0.16) / n_lr)
                t_max = max(0.0, 1.0 - abs(py) / max(0.05, hd))
                if t_max < 0.12:
                    continue
                p0 = (cx + sx * hw, cy + py, z_base + 0.026)
                p1 = (cx + sx * (hw - hd * t_max), cy + py * (1.0 - t_max), z_base + (z_top - z_base) * t_max + 0.030)
                self.tube(mats_t[(ic + 1) % 3], [p0, p1], radius=0.036, segs=6)
        for p0, p1 in (
            ((cx - hw, cy - hd, z_base + 0.038), (cx - rx, cy, z_top + 0.038)),
            ((cx + hw, cy - hd, z_base + 0.038), (cx + rx, cy, z_top + 0.038)),
            ((cx - hw, cy + hd, z_base + 0.038), (cx - rx, cy, z_top + 0.038)),
            ((cx + hw, cy + hd, z_base + 0.038), (cx + rx, cy, z_top + 0.038)),
        ):
            self.tube("terracotta_c", [p0, p1], radius=0.050, segs=8)
        if rx > 0.04:
            self.tube("terracotta_c", [(cx - rx - 0.03, cy, z_top + 0.046), (cx + rx + 0.03, cy, z_top + 0.046)], radius=0.056, segs=8)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Café «Прилив» Architecture (Breakouts 01, 02, 03!)
# ---------------------------------------------------------------------------
def build_cafe_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1924)

    # =========================================================================
    # A. RAISED WEATHERED GRANITE TERRACE PLINTH, STAIRCASE & IRONWORK BALUSTRADE (Z = 0..0.52)
    # 2x2 footprint: X, Y in [-1.92, +1.92].
    # Viewing from (-X, -Y, +Z):
    # -Y face runs up-right: long dining terrace + wrought-iron filigree railing + striped marquee!
    # -X face runs up-left: 6-step stone stair near bottom corner + 2 tall arched side windows + ivy!
    # =========================================================================
    # Damp mossy base skirt & weathered granite foundation (split around front-left stair recess!)
    hb.box("granite_moss",   0.04,  0.00, 0.06, 3.68, 3.74, 0.12, bevel=0.014)
    # Main solid plinth block excluding the recessed stair pocket (X in [-1.84, -1.24], Y in [-1.62, -0.84])
    hb.box("granite_plinth", 0.30,  0.00, 0.28, 3.12, 3.66, 0.36, bevel=0.012)
    hb.box("granite_plinth",-1.54,  0.50, 0.28, 0.58, 2.66, 0.36, bevel=0.012)
    hb.box("granite_plinth",-1.54, -1.72, 0.28, 0.58, 0.24, 0.36, bevel=0.012)

    # Staggered individual beveled granite ashlar stone blocks along all exposed quay/terrace sides!
    def ashlar_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        for r in range(2):
            z = 0.12 + (r + 0.5) * 0.172
            n = max(2, int(round(length / 0.36)))
            bl = length / n
            off = (bl * 0.35) if r % 2 == 1 else 0.0
            for i in range(n):
                t0 = max(0.0, (i * bl - off) / length)
                t1 = min(1.0, ((i + 1) * bl - off) / length)
                if t1 - t0 < 0.08:
                    continue
                seg_l = (t1 - t0) * length
                tm = 0.5 * (t0 + t1)
                mk = "granite_carved" if (i + r) % 3 == 0 else "granite_plinth"
                bump = rng.uniform(-0.009, 0.012)
                if axis == 'X':
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, z, seg_l - 0.016, 0.085, 0.155, bevel=0.012)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), z, 0.085, seg_l - 0.016, 0.155, bevel=0.012)

    ashlar_run(-1.82, -1.84,  1.86, -1.84, 'X', -1.0)  # Front-right terrace face (-Y)
    ashlar_run(-1.82, -0.82, -1.82,  1.84, 'Y', -1.0)  # Left face behind stairs (-X)
    ashlar_run( 1.86, -1.82,  1.86,  1.84, 'Y', +1.0)  # Right face (+X)
    ashlar_run(-1.82,  1.84,  1.86,  1.84, 'X', +1.0)  # Rear face (+Y)

    # Heavy Beveled Granite Coping Band & Flagstone Patio Deck (Z = 0.46 .. 0.52)
    hb.box("granite_carved", 0.30,  0.00, 0.485, 3.18, 3.74, 0.07, bevel=0.014)
    hb.box("granite_carved",-1.54,  0.52, 0.485, 0.64, 2.70, 0.07, bevel=0.014)
    hb.box("granite_carved",-1.54, -1.73, 0.485, 0.64, 0.28, 0.07, bevel=0.014)
    # Recessed weathered stone flagstone patio inlay grid along front dining terrace!
    for ix in range(6):
        for iy in range(3):
            px = -1.08 + ix * 0.54
            py = -1.56 + iy * 0.52
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   px, py, 0.520, 0.51, 0.49, 0.018, bevel=0.006)

    # 6-Step Recessed Granite Entrance Staircase on Front-Left (-X) Corner (X = -1.92..-1.26, Y = -1.58..-0.86)
    for s in range(6):
        sx = -1.88 + s * 0.112
        sh = (s + 1) * 0.084
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth",
               sx, -1.22, sh * 0.5, 0.135, 0.72, sh, bevel=0.009)
    # Bottom stair newel plinth + Forged Wrought-Iron Sloping Stair Handrails on BOTH stair sides!
    hb.box("granite_plinth", -1.82, -0.82, 0.30, 0.22, 0.22, 0.56, bevel=0.012)
    hb.box("granite_carved", -1.82, -0.82, 0.60, 0.26, 0.26, 0.05, bevel=0.009)
    for sy_r in (-1.60, -0.84):
        hb.tube("iron_forged", [(-1.90, sy_r, 0.42), (-1.28, sy_r, 0.90)], radius=0.018, segs=8)
        for k_st in range(5):
            t_s = k_st / 4.0
            rx_s = -1.88 + t_s * 0.58
            rz_b = 0.08 + t_s * 0.44
            rz_t = 0.42 + t_s * 0.48
            hb.tube("iron_forged", [(rx_s, sy_r, rz_b), (rx_s, sy_r, rz_t)], radius=0.010, segs=6)

    # Carved Weathered Granite Balustrade Piers with Stone Ball Finials + Breakout 03 Forged Filigree Railings!
    piers = [
        (-1.78, -1.78), (-0.60, -1.78), ( 0.62, -1.78), ( 1.80, -1.78),
        ( 1.80, -0.58), ( 1.80,  0.62), ( 1.80,  1.78),
        (-1.78, -0.78), (-1.78,  0.50), (-1.78,  1.78),
        ( 0.00,  1.78),
    ]
    for px_p, py_p in piers:
        hb.box("granite_plinth", px_p, py_p, 0.78, 0.22, 0.22, 0.52, bevel=0.012)
        hb.box("granite_carved", px_p, py_p, 1.06, 0.27, 0.27, 0.055, bevel=0.010)
        hb.cyl("granite_carved", px_p, py_p, 1.11, 0.068, 0.048, 0.045, segs=10)
        hb.sphere("granite_carved", px_p, py_p, 1.175, 0.064, segs=12, rings=8)

    # Front-right (-Y) 3 ornate forged filigree bays (Breakout 03!)
    hb.filigree_railing((-1.66, -1.78), (-0.72, -1.78), 0.52, h=0.38)
    hb.filigree_railing((-0.48, -1.78), ( 0.50, -1.78), 0.52, h=0.38)
    hb.filigree_railing(( 0.74, -1.78), ( 1.68, -1.78), 0.52, h=0.38)
    # Right (+X) 3 bays
    hb.filigree_railing(( 1.80, -1.66), ( 1.80, -0.70), 0.52, h=0.38)
    hb.filigree_railing(( 1.80, -0.46), ( 1.80,  0.50), 0.52, h=0.38)
    hb.filigree_railing(( 1.80,  0.74), ( 1.80,  1.66), 0.52, h=0.38)
    # Left (-X) 2 bays behind stairs
    hb.filigree_railing((-1.78, -0.66), (-1.78,  0.38), 0.52, h=0.38)
    hb.filigree_railing((-1.78,  0.62), (-1.78,  1.66), 0.52, h=0.38)
    # Rear (+Y) 2 bays
    hb.filigree_railing((-1.66,  1.78), (-0.12,  1.78), 0.52, h=0.38)
    hb.filigree_railing(( 0.12,  1.78), ( 1.68,  1.78), 0.52, h=0.38)

    # Subtle chiseled occult masonry mark on front-right granite terrace corner stone (matching pier/house!)
    hb.box("granite_carved", -1.44, -1.875, 0.30, 0.30, 0.042, 0.22, bevel=0.006)
    hb.box("carved_recess",  -1.44, -1.894, 0.30, 0.22, 0.014, 0.15, bevel=0.002)
    hb.box("granite_carved", -1.48, -1.900, 0.31, 0.10, 0.014, 0.015, rot=(0,  1.02, 0), bevel=0.002)
    hb.box("granite_carved", -1.40, -1.900, 0.31, 0.10, 0.014, 0.015, rot=(0, -1.02, 0), bevel=0.002)
    hb.sphere("brass_aged",  -1.44, -1.903, 0.295, 0.015, sx=1.1, sy=0.5, sz=0.75)

    # =========================================================================
    # B. ONE-STORY MEDITERRANEAN STUCCO BISTRO BUILDING, QUOINS & ARCHED WINDOWS (Z = 0.52..2.12)
    # Sits on rear half: X in [-1.46, +1.52], Y in [-0.08, +1.52] -> leaves spacious patio Y in [-1.78, -0.08]!
    # =========================================================================
    bx_c, by_c = 0.03, 0.72
    bw, bd, bh = 2.98, 1.60, 1.56
    # Main stucco walls (solid rear/right/left, plus front wall split cleanly around recessed open doorway!)
    # Recessed bistro interior alcove behind front portal (X in [-1.06, -0.34], Y in [-0.08, +0.46])
    hb.box("stucco_bistro",  0.03,  0.96, 1.30, bw,    1.12, bh, bevel=0.016)  # Rear half solid
    hb.box("stucco_bistro", -1.26,  0.16, 1.30, 0.40,  0.48, bh, bevel=0.014)  # Front-left wall pier
    hb.box("stucco_bistro",  0.59,  0.16, 1.30, 1.86,  0.48, bh, bevel=0.016)  # Front-right wall under awning
    hb.box("stucco_bistro", -0.70,  0.16, 1.88, 0.76,  0.48, 0.40, bevel=0.012)# Header wall above portal recess

    # Molded Weathered Granite Base Plinth Band & Classical Roof Eaves Cornice + Wooden Corbels!
    hb.box("granite_plinth", bx_c, by_c, 0.62, bw + 0.08, bd + 0.08, 0.20, bevel=0.010)
    hb.box("granite_carved", bx_c, by_c, 2.04, bw + 0.14, bd + 0.14, 0.11, bevel=0.012)
    hb.box("varnished_teak", bx_c, by_c, 1.98, bw + 0.20, bd + 0.20, 0.055, bevel=0.007)

    # Alternating Weathered Granite Corner Quoins on all 4 corners!
    for sx_q, x_edge in ((-1.0, -1.46), (1.0, 1.52)):
        for sy_q, y_edge in ((-1.0, -0.08), (1.0, 1.52)):
            for rq in range(6):
                qz = 0.78 + rq * 0.22
                qx = 0.22 if rq % 2 == 0 else 0.14
                qy = 0.14 if rq % 2 == 0 else 0.22
                hb.box("granite_plinth", x_edge - sx_q*qx*0.35, y_edge - sy_q*qy*0.35, qz, qx, qy, 0.175, bevel=0.010)

    # Tall Arched Warm-Glowing Bistro Windows on ALL facades!
    # Left (-X = -1.46) facade — 2 tall arched wood-mullioned windows matching cafe-spec.png!
    hb.arched_window(-1.46, 0.30, 1.24, rot_z=-math.pi*0.5, width=0.46, height=0.84)
    hb.arched_window(-1.46, 1.06, 1.24, rot_z=-math.pi*0.5, width=0.46, height=0.84)
    # Front-right (-Y = -0.08) under awning — 2 wide warm arched cafe windows looking onto patio!
    hb.arched_window( 0.28, -0.08, 1.22, rot_z=0.0, width=0.52, height=0.80)
    hb.arched_window( 1.06, -0.08, 1.22, rot_z=0.0, width=0.52, height=0.80)
    # Right (+X = +1.52) & Rear (+Y = +1.52) facades
    hb.arched_window( 1.52, 0.72, 1.24, rot_z= math.pi*0.5, width=0.48, height=0.82)
    hb.arched_window(-0.62, 1.52, 1.24, rot_z= math.pi,     width=0.46, height=0.80)
    hb.arched_window( 0.62, 1.52, 1.24, rot_z= math.pi,     width=0.46, height=0.80)

    # =========================================================================
    # C. HERO BREAKOUT 01 & 03: GRAND ARCHED BISTRO PORTAL, INTERIOR BAR,
    #    CARVED OWL-HEAD KEYSTONE & MASONIC ALL-SEEING EYE TYMPANUM!
    # =========================================================================
    px_d, py_d = -0.70, -0.08
    # Warm glowing recessed bistro interior bar visible through open French doors!
    hb.box("interior_warm",  px_d, py_d + 0.44, 1.15, 0.70, 0.06, 1.24, bevel=0.0)
    hb.box("bistro_wood",    px_d, py_d + 0.24, 0.80, 0.62, 0.22, 0.56, bevel=0.008)   # wooden café counter!
    hb.box("granite_carved", px_d, py_d + 0.24, 1.10, 0.66, 0.26, 0.045, bevel=0.006)  # marble bar countertop!
    hb.cyl("brass_aged",     px_d - 0.12, py_d + 0.24, 1.24, 0.055, 0.048, 0.22, segs=12) # brass espresso urn!
    hb.sphere("brass_aged",  px_d - 0.12, py_d + 0.36, 1.35, 0.045, segs=10, rings=8)
    hb.box("bistro_wood",    px_d + 0.06, py_d + 0.38, 1.38, 0.44, 0.08, 0.03, bevel=0.003) # back bar bottle shelf!
    for bk in range(4):
        hb.cyl("verdigris_copper" if bk % 2 == 0 else "brass_aged",
               px_d - 0.08 + bk*0.095, py_d + 0.38, 1.46, 0.024, 0.012, 0.13, segs=8)

    # Slightly Ajar Double Varnished-Teak French Bistro Glass Doors!
    for sgn, swing in ((-1.0, 0.26), (1.0, -0.32)):
        hinge_x = px_d + sgn * 0.30
        dw = 0.285
        dc, ds = math.cos(swing), math.sin(swing)
        # Door leaf center offset inward from hinge
        cx_l = hinge_x - sgn * (dw * 0.5) * dc
        cy_l = py_d + 0.02 + abs(ds) * (dw * 0.5)
        hb.box("varnished_teak", cx_l, cy_l, 0.72, dw, 0.042, 0.38, rot=(0, 0, swing), bevel=0.005) # lower solid wood panel
        hb.box("varnished_teak", cx_l, cy_l, 1.44, dw, 0.042, 0.06, rot=(0, 0, swing), bevel=0.004) # top rail
        for sd_x in (-dw*0.44, dw*0.44):
            hb.box("varnished_teak", cx_l + sd_x*dc, cy_l + sd_x*ds, 1.16, 0.044, 0.042, 0.58, rot=(0, 0, swing), bevel=0.004)
        hb.box("window_warm", cx_l, cy_l, 1.16, dw*0.72, 0.018, 0.50, rot=(0, 0, swing), bevel=0.0)
        hb.box("varnished_teak", cx_l, cy_l, 1.16, dw*0.76, 0.028, 0.022, rot=(0, 0, swing), bevel=0.002)
        hb.sphere("brass_aged", cx_l - sgn*dw*0.34*dc, cy_l - 0.03, 0.94, 0.016, segs=8, rings=6)

    # Carved Limestone Doorway Pilasters, Transom Lintel & Molded Semi-Circular Arch Surround!
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", px_d + sgn*0.36, py_d - 0.035, 1.00, 0.115, 0.12, 0.94, bevel=0.009)
        hb.box("granite_carved", px_d + sgn*0.36, py_d - 0.045, 1.48, 0.145, 0.14, 0.055, bevel=0.008)
    hb.box("granite_carved", px_d, py_d - 0.040, 1.48, 0.86, 0.13, 0.065, bevel=0.008)

    # Semi-circular Arch Voussoirs & Recessed Tympanum Backing (Z = 1.48 .. 1.90)
    arch_r = 0.38
    z_sp = 1.48
    # Dark recessed upper semicircular stone tympanum backing (0..pi only -> doorway below stays 100% open!)
    hb.semidisc("carved_recess", px_d, py_d - 0.030, z_sp, arch_r - 0.02, 0.045, rot_z=0.0, segs=20, smooth=False)
    # Sculpted molded outer arch ring + subtle radial voussoir stone block ribs (Breakout 03!)
    outer_arch = [(px_d + math.cos(math.pi * i / 16.0) * arch_r, py_d - 0.052, z_sp + math.sin(math.pi * i / 16.0) * arch_r) for i in range(17)]
    hb.tube("granite_carved", outer_arch, radius=0.052, segs=10)
    for iv in range(1, 8):
        if iv == 4:
            continue  # crown is the sculpted Owl-Head Keystone!
        av = math.pi * iv / 8.0
        hb.box("granite_plinth",
               px_d + math.cos(av) * arch_r, py_d - 0.056, z_sp + math.sin(av) * arch_r,
               0.115, 0.105, 0.018, rot=(0, -av, 0), bevel=0.004)
    inner_mould = [(px_d + math.cos(math.pi * i / 14.0) * (arch_r - 0.058), py_d - 0.050, z_sp + math.sin(math.pi * i / 14.0) * (arch_r - 0.058)) for i in range(15)]
    hb.tube("granite_plinth", inner_mould, radius=0.022, segs=6)

    # HERO BREAKOUT 03: MASONIC TRIANGLE + 3D ALL-SEEING EYE + RADIATING SUNBURST RAYS IN TYMPANUM!
    ey_c = py_d - 0.062
    ez_c = z_sp + 0.145
    # Radiating carved stone sunbeams fanning behind the triangle!
    for k_ray in range(9):
        ang_r = math.radians(18.0 + k_ray * 18.0)
        p0 = (px_d + math.cos(ang_r)*0.11, ey_c + 0.012, ez_c - 0.01 + math.sin(ang_r)*0.09)
        p1 = (px_d + math.cos(ang_r)*0.29, ey_c + 0.012, ez_c - 0.01 + math.sin(ang_r)*0.24)
        hb.tube("granite_carved", [p0, p1], radius=0.010, segs=5)
    # Crisp pinch-free carved stone equilateral Masonic Triangle (3 beveled bars + corner caps!)
    v_tl = Vector((px_d - 0.195, ey_c - 0.006, z_sp + 0.055))
    v_tr = Vector((px_d + 0.195, ey_c - 0.006, z_sp + 0.055))
    v_tp = Vector((px_d,         ey_c - 0.006, z_sp + 0.295))
    for pa, pb in ((v_tl, v_tr), (v_tr, v_tp), (v_tp, v_tl)):
        mid = (pa + pb) * 0.5
        dv = pb - pa
        seg_l = dv.length
        ang_y = -math.atan2(dv.z, dv.x)
        hb.box("granite_carved", mid.x, mid.y, mid.z, seg_l + 0.016, 0.032, 0.026, rot=(0, ang_y, 0), bevel=0.005)
        hb.sphere("granite_carved", pa.x, pa.y, pa.z, 0.017, segs=8, rings=6)
    # HERO SCULPTED 3D ALMOND ALL-SEEING EYE (true sculpted upper/lower eyelids, sclera, brass iris ring & pupil!)
    hb.sphere("eye_sclera", px_d, ey_c - 0.006, ez_c, 0.052, sx=1.35, sy=0.45, sz=0.68, segs=14, rings=8)
    up_lid = [(px_d - 0.095 + 0.190*i/12.0, ey_c - 0.016 - math.sin(math.pi*i/12.0)*0.010, ez_c + math.sin(math.pi*i/12.0)*0.048) for i in range(13)]
    lo_lid = [(px_d - 0.095 + 0.190*i/12.0, ey_c - 0.014 - math.sin(math.pi*i/12.0)*0.008, ez_c - math.sin(math.pi*i/12.0)*0.040) for i in range(13)]
    hb.tube("granite_carved", up_lid, radius=0.011, segs=8)
    hb.tube("granite_carved", lo_lid, radius=0.010, segs=8)
    iris_r = [(px_d + math.cos(2*math.pi*i/14)*0.027, ey_c - 0.024, ez_c + math.sin(2*math.pi*i/14)*0.027) for i in range(14)]
    hb.tube("brass_aged", iris_r, radius=0.0085, segs=6, closed=True)
    hb.sphere("void_dark", px_d, ey_c - 0.029, ez_c, 0.018, sy=0.55, segs=10, rings=6)

    # HERO BREAKOUT 03: CARVED STONE OWL-HEAD KEYSTONE CROWNING THE ARCH APEX!
    kz_o = z_sp + arch_r + 0.018
    ky_o = py_d - 0.088
    # Trapezoidal carved stone keystone shield backing
    hb.box("granite_carved", px_d, ky_o + 0.022, kz_o, 0.135, 0.085, 0.155, bevel=0.010)
    # Sculpted 3D Owl Head protruding from the keystone!
    hb.sphere("granite_carved", px_d, ky_o - 0.012, kz_o + 0.005, 0.056, sx=1.05, sy=0.72, sz=1.05, segs=12, rings=8)
    # Pointed owl ear tufts!
    hb.cyl("granite_carved", px_d - 0.038, ky_o - 0.015, kz_o + 0.062, 0.018, 0.004, 0.048, segs=6, rot=(0, -0.40, 0))
    hb.cyl("granite_carved", px_d + 0.038, ky_o - 0.015, kz_o + 0.062, 0.018, 0.004, 0.048, segs=6, rot=(0,  0.40, 0))
    # Deeply carved circular owl eyes (recessed brow rims + dark stone eye pupils) & hooked stone beak!
    for sgn in (-1.0, 1.0):
        o_ring = [(px_d + sgn*0.024 + math.cos(2*math.pi*i/10)*0.018, ky_o - 0.046, kz_o + 0.014 + math.sin(2*math.pi*i/10)*0.018) for i in range(10)]
        hb.tube("granite_carved", o_ring, radius=0.006, segs=5, closed=True)
        hb.sphere("void_dark", px_d + sgn*0.024, ky_o - 0.048, kz_o + 0.014, 0.011, sy=0.6, segs=8, rings=6)
    hb.cyl("granite_carved", px_d, ky_o - 0.056, kz_o - 0.014, 0.014, 0.003, 0.032, segs=6, rot=(math.pi*0.62, 0, 0))

    # Twin Warm Brass Wall Carriage Lanterns flanking the Bistro Entrance!
    hb.wall_lantern(px_d - 0.54, py_d - 0.01, 1.40, out_dir=(0, -1))
    hb.wall_lantern(px_d + 0.54, py_d - 0.01, 1.40, out_dir=(0, -1))

    # Wooden A-Frame Chalkboard Menu Sign standing outside left of doorway + Terracotta Potted Shrub on right!
    ax_s, ay_s, az_s = -1.24, -0.34, 0.52
    ayaw = 0.28
    ac_s, as_s = math.cos(ayaw), math.sin(ayaw)
    def aloc(lx, ly, lz):
        return (ax_s + lx*ac_s - ly*as_s, ay_s + lx*as_s + ly*ac_s, az_s + lz)
    # Two sloped dark-wood A-frame legs with flush recessed slate chalkboard face & chalk menu text
    hb.box("varnished_teak",   *aloc(0, -0.055, 0.19), 0.23, 0.024, 0.36, rot=(-0.18, 0, ayaw), bevel=0.004)
    hb.box("chalkboard_slate", *aloc(0, -0.068, 0.20), 0.18, 0.010, 0.27, rot=(-0.18, 0, ayaw), bevel=0.001)
    for ln in range(3):
        hb.box("chalk_text",   *aloc(0, -0.064 - ln*0.010, 0.26 - ln*0.055), 0.12 - ln*0.015, 0.006, 0.014, rot=(-0.18, 0, ayaw), bevel=0.0)
    hb.box("varnished_teak",   *aloc(0,  0.055, 0.19), 0.23, 0.024, 0.36, rot=( 0.18, 0, ayaw), bevel=0.004)
    hb.terracotta_potted_shrub(-0.22, -0.30, 0.52, scale=0.98, seed=31)
    hb.terracotta_potted_shrub(-1.58,  1.42, 0.52, scale=1.08, seed=37)

    # =========================================================================
    # D. BREAKOUT 01: BLUE-AND-CREAM STRIPED SCALLOPED MARQUEE AWNING & 4 BISTRO TABLES!
    # =========================================================================
    aw_x0, aw_x1 = -0.10, 1.68
    aw_y0, aw_y1 = -0.10, -1.36
    aw_z0, aw_z1 =  1.98,  1.54
    n_stripes = 15
    stripe_w = (aw_x1 - aw_x0) / n_stripes
    aw_len = math.hypot(aw_y1 - aw_y0, aw_z1 - aw_z0)
    aw_pitch = math.atan2(aw_z0 - aw_z1, aw_y0 - aw_y1)  # slope downward toward -Y!

    # Alternating 3D sculpted navy-slate-blue & weathered antique-cream striped canvas canopy + scalloped valance!
    for i_s in range(n_stripes):
        mk_s = "awning_navy" if i_s % 2 == 0 else "awning_cream"
        sx_c = aw_x0 + (i_s + 0.5) * stripe_w
        # Slight upward camber rib per stripe so canvas reads as tactile sewn fabric!
        hb.box(mk_s, sx_c, 0.5*(aw_y0 + aw_y1), 0.5*(aw_z0 + aw_z1),
               stripe_w + 0.004, aw_len, 0.036, rot=(aw_pitch, 0, 0), bevel=0.008)
        # Hanging front scalloped valance flap at Y = aw_y1!
        hb.box(mk_s, sx_c, aw_y1 - 0.01, aw_z1 - 0.070, stripe_w + 0.004, 0.026, 0.125, bevel=0.004)
        hb.cyl(mk_s, sx_c, aw_y1 - 0.01, aw_z1 - 0.130, stripe_w*0.50, stripe_w*0.50, 0.026,
               segs=10, rot=(math.pi/2, 0, 0), smooth=True)

    # Awning triangular side canvas skirts (left & right ends) + forged dark-iron support frame & corner posts!
    for end_x in (aw_x0 + 0.01, aw_x1 - 0.01):
        b2 = bmesh.new()
        v0 = b2.verts.new((end_x - 0.012, aw_y0, aw_z0))
        v1 = b2.verts.new((end_x - 0.012, aw_y1, aw_z1))
        v2 = b2.verts.new((end_x - 0.012, aw_y0, aw_z1 - 0.06))
        v3 = b2.verts.new((end_x + 0.012, aw_y0, aw_z0))
        v4 = b2.verts.new((end_x + 0.012, aw_y1, aw_z1))
        v5 = b2.verts.new((end_x + 0.012, aw_y0, aw_z1 - 0.06))
        b2.faces.new((v0, v1, v2)); b2.faces.new((v5, v4, v3))
        b2.faces.new((v0, v3, v4, v1)); b2.faces.new((v1, v4, v5, v2)); b2.faces.new((v2, v5, v3, v0))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        hb._add(b2, "awning_navy", smooth=False)
        # Iron diagonal support struts + slender turned cast-iron front awning posts down to patio deck!
        hb.tube("iron_forged", [(end_x, aw_y0, aw_z1 - 0.16), (end_x, aw_y1 + 0.04, aw_z1 - 0.02)], radius=0.014, segs=6)
        hb.cyl("iron_forged", end_x, aw_y1 + 0.05, 0.96, 0.024, 0.018, 0.88, segs=10)
        hb.cyl("iron_forged", end_x, aw_y1 + 0.05, 0.56, 0.042, 0.028, 0.09, segs=10)
    # Crossbar rail under front valance
    hb.tube("iron_forged", [(aw_x0, aw_y1 + 0.05, aw_z1 - 0.02), (aw_x1, aw_y1 + 0.05, aw_z1 - 0.02)], radius=0.015, segs=8)

    # 4 White-Linen Draped Bistro Tables + Glowing Brass Candle Lanterns + 8 Parisian Chairs (Breakout 01!)
    hb.bistro_table_set(-0.08, -1.24, 0.52, yaw= 0.18)
    hb.bistro_table_set( 0.72, -1.24, 0.52, yaw=-0.12)
    hb.bistro_table_set( 0.58, -0.58, 0.52, yaw= 0.25)
    hb.bistro_table_set( 1.36, -0.92, 0.52, yaw=-0.28)

    # =========================================================================
    # E. MEDITERRANEAN TERRACOTTA HIPPED ROOF, KITCHEN CHIMNEY &
    #    HERO BREAKOUT 02: SCULPTED BRASS OWL WEATHERVANE!
    # =========================================================================
    hb.hip_barrel_roof(bx_c, by_c, hw=1.68, hd=0.98, z_base=2.04, z_top=2.92, col_step=0.140)

    # Low weathered stone & terracotta kitchen steam chimney on rear slope (aligns with ambient-effects steam!)
    hb.box("granite_plinth", -0.55, 1.06, 2.76, 0.26, 0.26, 0.44, bevel=0.012)
    hb.box("granite_carved", -0.55, 1.06, 3.00, 0.32, 0.32, 0.055, bevel=0.008)
    hb.lathe("terracotta_a", -0.55, 1.06, 3.02, [(0.062, 0.0), (0.050, 0.11), (0.066, 0.15), (0.048, 0.18)], segs=10, smooth=True)

    # HERO BREAKOUT 02: SCULPTED TARNISHED-BRASS OWL WEATHERVANE CROWNING THE ROOF RIDGE!
    ox_w, oy_w, oz_w = 0.52, by_c, 2.94
    # Oxidized verdigris-copper & brass mounting finial orb on roof ridge
    hb.lathe("verdigris_copper", ox_w, oy_w, oz_w, [
        (0.082, 0.00), (0.068, 0.03), (0.045, 0.06), (0.056, 0.11), (0.022, 0.16)
    ], segs=12, smooth=True)
    # Vertical tarnished-brass mast
    hb.cyl("brass_aged", ox_w, oy_w, oz_w + 0.32, 0.016, 0.013, 0.38, segs=10)
    # Cardinal N/S/E/W compass crossbars with tiny brass finial arrowheads!
    hb.cyl("brass_aged", ox_w, oy_w, oz_w + 0.26, 0.009, 0.009, 0.36, segs=8, rot=(0, math.pi/2, 0.22))
    hb.cyl("brass_aged", ox_w, oy_w, oz_w + 0.26, 0.009, 0.009, 0.36, segs=8, rot=(math.pi/2, 0, 0.22))
    for k_c in range(4):
        ac = 0.22 + k_c * math.pi * 0.5
        hb.sphere("brass_aged", ox_w + math.cos(ac)*0.185, oy_w + math.sin(ac)*0.185, oz_w + 0.26, 0.016, segs=8, rings=6)
    # Weathervane Directional Arrow Bar (rotated nicely toward camera-left so full silhouette reads at 3/4 view!)
    ay_w = -0.35
    ca, sa = math.cos(ay_w), math.sin(ay_w)
    def wloc(lx, ly, lz):
        return (ox_w + lx*ca - ly*sa, oy_w + lx*sa + ly*ca, oz_w + 0.44 + lz)
    hb.tube("brass_aged", [wloc(-0.26, 0, 0), wloc(0.28, 0, 0)], radius=0.011, segs=8)
    # Pointed barbed arrow head at -X end & scrolled tail vane fletching at +X end!
    hb.cyl("brass_aged", *wloc(-0.29, 0, 0), 0.034, 0.003, 0.095, segs=4, rot=(0, -math.pi/2, ay_w), smooth=False)
    hb.box("brass_aged", *wloc( 0.24, 0, 0.012), 0.11, 0.010, 0.068, rot=(0, -0.18, ay_w), bevel=0.003)

    # HERO SCULPTED PERCHED TARNISHED-BRASS OWL (Breakout 02 centerpiece!)
    # Facing front-left toward viewer so face, ear tufts, breast & folded wings read crisply at close-up!
    oyaw = -0.58
    oc, os_ = math.cos(oyaw), math.sin(oyaw)
    def oloc(lx, ly, lz):
        return (ox_w + lx*oc - ly*os_, oy_w + lx*os_ + ly*oc, oz_w + 0.44 + lz)
    # Talons gripping the brass arrow rod
    for sgn in (-1.0, 1.0):
        hb.cyl("brass_aged", *oloc(sgn*0.032, -0.010, 0.015), 0.012, 0.010, 0.042, segs=6)
        hb.sphere("brass_aged", *oloc(sgn*0.032, -0.022, 0.006), 0.014, segs=6, rings=5)
    # Plump tapered owl torso & rear tail fan
    hb.sphere("brass_aged", *oloc(0, 0.005, 0.125), 0.088, sx=0.88, sy=0.84, sz=1.32, segs=14, rings=10)
    hb.box("brass_aged",    *oloc(0, 0.072, 0.042), 0.075, 0.028, 0.135, rot=(0.48, 0, oyaw), bevel=0.008)
    # Layered sculpted folded wings flanking torso
    for sgn in (-1.0, 1.0):
        hb.sphere("brass_aged", *oloc(sgn*0.068, 0.016, 0.120), 0.056, sx=0.52, sy=0.92, sz=1.52, segs=10, rings=8, rot=(0.12, sgn*0.14, oyaw))
        hb.sphere("brass_aged", *oloc(sgn*0.058, 0.044, 0.068), 0.040, sx=0.45, sy=0.85, sz=1.35, segs=8, rings=6, rot=(0.24, sgn*0.18, oyaw))
    # Proud round owl head + iconic pointed ear tufts + sculpted V-brow + deep-set eye discs + hooked brass beak!
    hb.sphere("brass_aged", *oloc(0, -0.006, 0.258), 0.066, sx=1.02, sy=0.94, sz=0.92, segs=18, rings=14)
    for sgn in (-1.0, 1.0):
        hb.cyl("brass_aged", *oloc(sgn*0.044, -0.005, 0.328), 0.020, 0.003, 0.062, segs=8, rot=(0.08, sgn*0.42, oyaw))
        # Sculpted horned-owl V-brow feather crest bridging ear tufts to nose bridge
        hb.tube("brass_aged", [oloc(0.0, -0.058, 0.258), oloc(sgn*0.032, -0.056, 0.286), oloc(sgn*0.052, -0.030, 0.305)], radius=0.010, segs=6)
        # Facial disc orbital ring + dark recessed owl eye pupil!
        er = [oloc(sgn*0.028 + math.cos(2*math.pi*i/12)*0.020, -0.058, 0.260 + math.sin(2*math.pi*i/12)*0.020) for i in range(12)]
        hb.tube("brass_aged", er, radius=0.0065, segs=6, closed=True)
        hb.sphere("void_dark", *oloc(sgn*0.028, -0.061, 0.260), 0.012, sy=0.55, segs=8, rings=6)
    # Hooked curved owl beak
    hb.cyl("brass_aged", *oloc(0, -0.068, 0.236), 0.018, 0.003, 0.042, segs=8, rot=(math.pi*0.64, 0, oyaw))

    # =========================================================================
    # F. LUSH 3D BOTANICAL CLIMBING IVY ON LEFT STUCCO FACADE, CORNER QUOINS & ARCH!
    # =========================================================================
    hb.ivy_vine([(-1.49, 1.48, 0.56), (-1.50, 1.38, 1.15), (-1.49, 1.24, 1.72), (-1.49, 0.78, 1.94)], leaves_per_seg=10, leaf_scale=0.062, seed=11)
    hb.ivy_vine([(-1.49, 0.70, 0.58), (-1.50, 0.68, 1.25), (-1.49, 0.62, 1.78)], leaves_per_seg=9, leaf_scale=0.058, seed=12)
    hb.ivy_vine([(-1.49, -0.06, 1.92), (-1.28, -0.10, 1.96), (-1.04, -0.11, 1.88), (-0.88, -0.11, 1.78)], leaves_per_seg=10, leaf_scale=0.054, seed=13)
    hb.ivy_vine([(-1.50, -0.10, 1.24), (-1.50, -0.08, 1.66), (-1.42, -0.10, 1.92)], leaves_per_seg=9, leaf_scale=0.056, seed=15)
    hb.ivy_vine([( 1.54,  1.42, 0.60), ( 1.55,  1.24, 1.30), ( 1.54,  0.96, 1.88)], leaves_per_seg=9, leaf_scale=0.056, seed=14)

    # Finalize single unified mesh object
    mesh = bpy.data.meshes.new("Cafe_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()

    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Cafe_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast Crisp 2K Cycles PBR Bake (6 passes -> < 2 mins!)
# ---------------------------------------------------------------------------
def bake_cycles_textures(obj, mats, tex_size=2048):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0

    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"window": win, "active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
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
    print(f"UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2 if tex_size >= 2048 else tex_size
    img_target = bpy.data.images.new("CafeBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("CafeBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    # Pass 1: Pure BaseColor (temporarily zero Metallic so brass/iron never bake black!)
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

    # Pass 2: Roughness
    rough_lin = bake_pass('ROUGHNESS', samples=1)

    # Pass 3: Metallic
    saved_em = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_em[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT', samples=1)

    # Pass 4: Real Emissive
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es
    emissive_lin = bake_pass('EMIT', samples=1)

    # Pass 5: Tangent-Space Normal Map
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL', samples=1)

    # Pass 6: Local Raytraced Cycles AO (6 internal x 3 spp = 18 smooth local rays/px + 3x3 upsample -> ~50s!)
    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 6
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 1.25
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

    if ao_lin_raw.shape[0] != tex_size:
        ao_small = np.clip(ao_lin_raw[:, :, 0], 0.0, 1.0)
        ao_up = np.repeat(np.repeat(ao_small, 2, axis=0), 2, axis=1)
        p = np.pad(ao_up, 1, mode='edge')
        ao_val = ((p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:]) / 9.0)[:, :, None]
    else:
        ao_val = np.clip(ao_lin_raw[:, :, 0:1], 0.0, 1.0)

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

    p_albedo = save_clean_webp(albedo_out, "cafe-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "cafe-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "cafe-spec.webp",   quality=88)
    p_emiss  = save_clean_webp(em_out,     "cafe-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)
    return p_albedo, p_normal, p_spec, p_emiss


# ---------------------------------------------------------------------------
# 5. Render EEVEE Icon + Beauty + Macro Close-Ups & Export Single-Draw-Call .babylon
# ---------------------------------------------------------------------------
def export_baked_cafe(obj, tex_paths):
    scene = bpy.context.scene
    col = bpy.context.collection
    p_albedo, p_normal, p_spec, p_emiss = tex_paths

    baked_mat = bpy.data.materials.new("Cafe_Baked_PBR")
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

    def add_l(name, ltype, energy, color, loc, rot_deg, size=5.0):
        ld = bpy.data.lights.new(name=name, type=ltype)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, 'size') and ltype == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)

    add_l("Studio_Sun",  'SUN',  3.7, (1.00, 0.93, 0.82), (6.5, -7.5, 8.5),  (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 115.0, (0.66, 0.80, 0.95), (-6.5, -4.5, 5.5), (58, 0, -52), size=6.0)
    add_l("Studio_Rim",  'AREA', 135.0, (1.00, 0.84, 0.64), (2.5, 6.8, 5.2),   (118, 0, 15), size=4.5)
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

    win = bpy.context.window_manager.windows[0]
    cam_data = bpy.data.cameras.new("Studio_IconCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 5.95
    cam_obj = bpy.data.objects.new("Studio_IconCam", cam_data)
    col.objects.link(cam_obj)
    cam_pos = center + Vector((-6.2, -7.2, 5.1)).normalized() * 14.0
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    # 1. Transparent 320x320 catalog icon
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    icon_path = os.path.join(ICONS_DIR, "icon-cafe.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 2. High-res 1024x768 Hero 3/4 Preview matching cafe-spec.png angle!
    cam_data.type = 'PERSP'
    cam_data.lens = 42.0
    cam_obj.location = Vector((-4.6, -5.4, 3.85))
    cam_obj.rotation_euler = (Vector((0.05, -0.05, 1.55)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "cafe_hero_preview.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 3. Dedicated Macro Close-Up of Breakout 03 (Arched Portal + Owl-Head Keystone + All-Seeing Eye Tympanum!)
    cam_data.lens = 58.0
    cam_obj.location = Vector((-0.88, -2.05, 1.62))
    cam_obj.rotation_euler = (Vector((-0.70, -0.08, 1.58)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "cafe_keystone_closeup.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 4. Dedicated Macro Close-Up of Breakout 02 (Brass Owl Weathervane + Bistro Terrace & Awning!)
    cam_data.lens = 64.0
    cam_obj.location = Vector((-0.48, -0.92, 3.68))
    cam_obj.rotation_euler = (Vector((0.52, 0.72, 3.52)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "cafe_owl_closeup.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "cafe.blend")
    glb_path   = os.path.join(BLENDER_DIR, "cafe.glb")
    for stale in (blend_path + "1", blend_path + "@"):
        if os.path.exists(stale):
            try:
                os.remove(stale)
            except OSError:
                pass
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "cafe_hero.blend"), copy=True)

    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"window": win, "active_object": obj, "selected_objects": [obj]}
    if area and region:
        ov.update({"area": area, "region": region})
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', use_selection=False)

    # Export single-draw-call UV-textured .babylon with strict post-dedup CW winding!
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
            r_pts.append((px, py, pz))
            r_nrm.append((nx, ny, nz))
            r_uvs.append((u, vv))

        v_out = []
        for k in (0, 1, 2):
            px, py, pz = r_pts[k]; nx, ny, nz = r_nrm[k]; u, vv = r_uvs[k]
            key = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vert_map.get(key)
            if idx is None:
                idx = len(positions) // 3
                vert_map[key] = idx
                positions.extend((px, py, pz))
                normals.extend((nx, ny, nz))
                uvs.extend((u, vv))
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
            "name": "cafe_baked_hero", "id": "cafe_baked_hero", "uniqueId": 4301,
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
            "diffuseTexture":  tex_slot("cafe-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("cafe-normal.webp", level=0.88),
            "specularTexture": tex_slot("cafe-spec.webp",   level=1.0),
            "emissiveTexture": tex_slot("cafe-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "cafe_hero_baked", "id": "cafe_hero_baked", "uniqueId": 4302, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "cafe_baked_hero", "materialUniqueId": 4301,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "cafe.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO CAFE v2 (1:1 Concept) -> cafe.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_cafe_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "cafe")
    tex_paths = bake_cycles_textures(obj, mats, tex_size=2048)
    export_baked_cafe(obj, tex_paths)


if __name__ == "__main__":
    main()
