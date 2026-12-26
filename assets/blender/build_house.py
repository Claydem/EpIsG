"""Hero Manager's Manor (house, 2x2 tiles) — Exact 1:1 Match to assets/concepts/house-spec.png!

Built strictly per .agents/rules/3d_art_pipeline.md:
- High weathered sandy-granite courtyard terrace plinth with staggered beveled ashlar masonry,
  damp mossy skirt, classical carved stone balustrade railing, corner pedestals & wide 6-step front stairs
- Two-story weathered cream-sandstone colonial-Mediterranean estate with alternating granite corner quoins,
  molded belt course, tall warm-glowing study windows with hinged oxidized-green louvered wooden shutters
- Breakout 01 (Front Veranda & Study Entrance):
  * Full two-story varnished dark-teak wrap veranda with 6 columns, turned wooden balusters & sloped tile roof
  * Sculpted weathered-stone portal pediment with HERO 3D All-Seeing Eye + Masonic Compass crest
  * Recessed varnished dark-teak double study doors with forged bronze hinges & brass ring knockers
  * Twin warm Victorian wall lanterns, discreet modern brass intercom pad, subtle CCTV under cornice,
    and colonial teak/wicker veranda armchairs & side tables
- Breakout 02 (Rear Terrace & Secret Cellar Vault):
  * Heavy rusted forged-iron sloped bulkhead cellar doors with rivets, strap hinges & brass padlock
    set into the granite terrace wall + deeply chiseled Masonic compass-and-square masonry relief
  * Lush 3D botanical coastal ivy creeping up rear/side walls + dark Mediterranean cypresses & potted palms
- Breakout 03 (Rooftop Belvedere, Chimney & Masonry):
  * Heavy multi-tone aged terracotta barrel-tile hipped roof with 3D barrel ribs & ridge caps
  * Tapered stone & aged-brick manor chimney with stepped cornice & twin terracotta chimney pots
  * Octagonal oxidized verdigris-copper rooftop belvedere cupola with warm arched windows, standing copper
    ribs, sculpted 3D tarnished-brass OWL WEATHERVANE at apex, and a miniature brass astronomical telescope!
- 2K Cycles procedural PBR bake (house-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Gritty Old-Money Colonial-Mediterranean!)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.020):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Weathered Cream-Sandstone Manor Stucco Plaster (warm antique ochre-cream with damp stains & stone flecks!)
    m, nt, nodes, links, bsdf, tc = make_base("stucco_manor")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=10.0, rough=0.70, dist=0.25)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
    vor = nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 9.5
    links.new(tc.outputs['Object'], vor.inputs['Vector'])
    mw = nodes.new('ShaderNodeMix')
    mw.data_type = 'FLOAT'
    mw.inputs['Factor'].default_value = 0.34
    links.new(n1.outputs['Fac'], mw.inputs['A'])
    links.new(n2.outputs['Fac'], mw.inputs['B'])
    rw = add_ramp(nodes, links, mw.outputs['Result'], [
        (0.22, (0.20, 0.17, 0.12)),
        (0.50, (0.42, 0.37, 0.28)),
        (0.80, (0.56, 0.50, 0.39)),
        (0.94, (0.62, 0.56, 0.45)),
    ])
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    dmr = nodes.new('ShaderNodeMapRange')
    dmr.clamp = True
    dmr.inputs['From Min'].default_value = 0.42
    dmr.inputs['From Max'].default_value = 0.90
    dmr.inputs['To Min'].default_value = 0.46
    dmr.inputs['To Max'].default_value = 0.0
    links.new(sep.outputs['Z'], dmr.inputs['Value'])
    mdamp = nodes.new('ShaderNodeMix')
    mdamp.data_type = 'RGBA'
    mdamp.inputs['B'].default_value = (0.10, 0.12, 0.075, 1.0)
    links.new(dmr.outputs['Result'], mdamp.inputs['Factor'])
    links.new(rw.outputs['Color'], mdamp.inputs['A'])
    links.new(mdamp.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.84
    bmix = nodes.new('ShaderNodeMath')
    bmix.operation = 'MULTIPLY_ADD'
    bmix.inputs[1].default_value = 0.78
    links.new(mw.outputs['Result'], bmix.inputs[0])
    links.new(vor.outputs['Distance'], bmix.inputs[2])
    add_bump(nodes, links, bmix.outputs['Value'], bsdf, strength=0.42, dist=0.018)

    # 2. Warm Sandy-Gray Weathered Granite Plinth, Balustrade, Quoins & Chimney Stone
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.13, 0.12, 0.095), (0.29, 0.26, 0.20), (0.43, 0.39, 0.31), True,  0.56),
        ("granite_carved", (0.17, 0.16, 0.13),  (0.35, 0.32, 0.25), (0.50, 0.46, 0.37), False, 0.40),
        ("granite_moss",   (0.055,0.075,0.045), (0.12, 0.15, 0.09), (0.21, 0.22, 0.15), True,  0.62),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.5, detail=10.0, rough=0.68, dist=0.24)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 10.0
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

    # 3. Aged Mediterranean Terracotta Barrel Roof Tiles (3 rich weathered clay shades with soot/moss variation!)
    for tname, c0, c1, c2 in (
        ("terracotta_a", (0.16, 0.062, 0.032), (0.34, 0.135, 0.068), (0.48, 0.215, 0.115)),
        ("terracotta_b", (0.12, 0.048, 0.026), (0.26, 0.105, 0.055), (0.39, 0.168, 0.090)),
        ("terracotta_c", (0.20, 0.082, 0.042), (0.40, 0.175, 0.088), (0.54, 0.255, 0.135)),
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

    # 4. Varnished Dark Teak Veranda & Wicker Furniture + Oxidized Green Wooden Louvered Shutters
    for wname, c0, c1, c2, rough, scale_xyz in (
        ("varnished_teak", (0.055, 0.026, 0.012), (0.135, 0.066, 0.030), (0.225, 0.115, 0.054), 0.42, (8.0, 2.0, 6.0)),
        ("teak_deck",      (0.095, 0.052, 0.026), (0.190, 0.110, 0.056), (0.290, 0.175, 0.092), 0.60, (2.0, 10.0, 6.0)),
        ("wicker_warm",    (0.18,  0.12,  0.06),  (0.34,  0.24,  0.12),  (0.46,  0.34,  0.18),  0.82, (16.0, 16.0, 16.0)),
        ("shutter_green",  (0.032, 0.092, 0.072), (0.072, 0.185, 0.145), (0.135, 0.285, 0.225), 0.66, (6.0, 6.0, 12.0)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ng = add_noise(nodes, links, mp.outputs['Vector'], 4.0, detail=9.0, rough=0.66, dist=0.75)
        rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=0.38, dist=0.012)

    # 5. Oxidized Verdigris Copper Belvedere, Antique Tarnished Brass, Forged Cast Iron
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("verdigris_copper", [(0.22, (0.068, 0.145, 0.115)), (0.50, (0.140, 0.320, 0.265)), (0.76, (0.235, 0.455, 0.375)), (0.90, (0.28, 0.21, 0.12))], 0.58, 0.34, 0.66, 0.38),
        ("brass_aged",       [(0.24, (0.22, 0.15, 0.05)), (0.56, (0.52, 0.37, 0.13)), (0.84, (0.72, 0.54, 0.20))], 0.88, 0.20, 0.42, 0.20),
        ("iron_forged",      [(0.26, (0.032, 0.035, 0.040)), (0.58, (0.055, 0.058, 0.065)), (0.80, (0.18, 0.082, 0.040))], 0.78, 0.36, 0.64, 0.44),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 9.5, detail=9.0, rough=0.70, dist=0.24)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.8, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 6. Foliage, Relief Recesses, Sclera, CCTV White
    for fname, c0, c1, c2, rough, met in (
        ("cypress_foliage", (0.024, 0.058, 0.024), (0.052, 0.115, 0.044), (0.095, 0.175, 0.065), 0.78, 0.0),
        ("ivy_leaf",        (0.040, 0.095, 0.032), (0.088, 0.180, 0.054), (0.155, 0.270, 0.080), 0.54, 0.0),
        ("bark_dark",       (0.045, 0.032, 0.022), (0.095, 0.068, 0.045), (0.155, 0.110, 0.072), 0.88, 0.0),
        ("carved_recess",   (0.042, 0.040, 0.034), (0.078, 0.072, 0.060), (0.115, 0.105, 0.088), 0.92, 0.0),
        ("eye_sclera",      (0.32,  0.30,  0.24),  (0.46,  0.43,  0.35),  (0.56,  0.52,  0.43),  0.62, 0.0),
        ("void_dark",       (0.008, 0.010, 0.014), (0.016, 0.020, 0.024), (0.025, 0.028, 0.034), 0.96, 0.0),
        ("cctv_white",      (0.44,  0.45,  0.46),  (0.56,  0.57,  0.58),  (0.66,  0.67,  0.68),  0.38, 0.15),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.010)

    # 7. Warm Glowing Study Windows & Lanterns + Subtle Intercom LED
    for ename, base_c, em_c, em_s in (
        ("window_warm",  (0.72, 0.46, 0.17), (0.92, 0.58, 0.21), 2.2),
        ("lantern_glow", (0.96, 0.74, 0.28), (1.00, 0.76, 0.30), 3.8),
        ("keypad_led",   (0.15, 0.52, 0.78), (0.18, 0.68, 0.96), 2.4),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(ename)
        bsdf.inputs['Base Color'].default_value = (*base_c, 1.0)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.18
        bsdf.inputs['Emission Color'].default_value = (*em_c, 1.0)
        bsdf.inputs['Emission Strength'].default_value = em_s

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculpted BMesh Builder (with Parallel-Transport Tube!)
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

    def lathe(self, mk, cx, cy, z0, profile, segs=16, phase=0.0, smooth=True, cap_bottom=True, cap_top=True):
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

    def ivy_leaf(self, cx, cy, cz, scale=0.065, rot=(0, 0, 0)):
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

    def ivy_vine(self, pts, leaves_per_seg=10, leaf_scale=0.068, seed=42):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.014 * (1.0 - 0.40 * t), segs=5, smooth=True)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t)
                off = Vector((rng.uniform(-0.065, 0.065), rng.uniform(-0.065, 0.065), rng.uniform(-0.045, 0.045)))
                sc = leaf_scale * rng.uniform(0.72, 1.32)
                rot = (rng.uniform(-0.75, 0.85), rng.uniform(-0.65, 0.65), rng.uniform(0, 2 * math.pi))
                self.ivy_leaf(*(p + off), scale=sc, rot=rot)

    def cypress_tree(self, cx, cy, z0, height=1.45, radius=0.19, seed=7):
        rng = random.Random(seed)
        self.cyl("bark_dark", cx, cy, z0 + height * 0.16, radius * 0.28, radius * 0.16, height * 0.34, segs=8)
        n_tiers = 9
        for i in range(n_tiers):
            t = i / (n_tiers - 1)
            z = z0 + height * (0.18 + 0.78 * t)
            env = math.sin(math.pow(t, 0.72) * math.pi * 0.92) + 0.15 * (1.0 - t)
            tier_r = radius * max(0.16, env)
            n_tufts = 5 if t < 0.72 else 3
            for k in range(n_tufts):
                ang = (2.0 * math.pi * k / n_tufts) + i * 0.75 + rng.uniform(-0.22, 0.22)
                off_r = tier_r * rng.uniform(0.24, 0.56) * (1.0 - t * 0.55)
                tx = cx + math.cos(ang) * off_r + (0.03 * t**2)
                ty = cy + math.sin(ang) * off_r
                tuft_s = tier_r * rng.uniform(0.55, 0.78)
                self.sphere("cypress_foliage", tx, ty, z + rng.uniform(-0.025, 0.03),
                            tuft_s, sx=0.88, sy=0.88, sz=1.50, segs=8, rings=6,
                            rot=(rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16), ang), smooth=True)
        self.sphere("cypress_foliage", cx + 0.03, cy, z0 + height * 0.97, radius * 0.22, sx=0.65, sy=0.65, sz=1.80, segs=8, rings=6, smooth=True)

    def potted_palm(self, cx, cy, z0, scale=1.0):
        """Classical stone garden urn planter with arched tropical palm fronds on terrace corners."""
        s = scale
        self.lathe("granite_carved", cx, cy, z0, [
            (0.11*s, 0.0), (0.13*s, 0.05*s), (0.10*s, 0.10*s), (0.16*s, 0.20*s), (0.18*s, 0.28*s), (0.15*s, 0.30*s)
        ], segs=12, smooth=True)
        self.cyl("bark_dark", cx, cy, z0 + 0.29*s, 0.14*s, 0.14*s, 0.04*s, segs=10)
        for k in range(7):
            a = 2.0 * math.pi * k / 7.0 + 0.25
            pts = [
                (cx + math.cos(a)*0.03*s, cy + math.sin(a)*0.03*s, z0 + 0.30*s),
                (cx + math.cos(a)*0.16*s, cy + math.sin(a)*0.16*s, z0 + 0.56*s),
                (cx + math.cos(a)*0.29*s, cy + math.sin(a)*0.29*s, z0 + 0.44*s),
            ]
            self.tube("ivy_leaf", pts, radius=lambda t: (0.024 - 0.012*t)*s, segs=5)
            # Paired leaflets along frond
            for tf in (0.45, 0.72, 0.94):
                p = Vector(pts[0]).lerp(Vector(pts[1]), min(1.0, tf*1.5)) if tf < 0.65 else Vector(pts[1]).lerp(Vector(pts[2]), (tf-0.5)*2.0)
                self.ivy_leaf(p.x, p.y, p.z, scale=0.075*s, rot=(0.45, 0.0, a - math.pi*0.5))

    def shuttered_window(self, wx, wy, wz, rot_z=0.0, width=0.38, height=0.66, shutters=True):
        """Tall recessed colonial study window with warm interior glow, wooden muntins & hinged oxidized-green louvered shutters!"""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, wz + lz)
        # Beveled stone sill & arched/molded stone lintel header
        self.box("granite_carved", *loc(0, -0.04, -height*0.50), width + 0.14, 0.11, 0.055, rot=(0, 0, rot_z), bevel=0.008)
        self.box("granite_carved", *loc(0, -0.04,  height*0.52), width + 0.16, 0.11, 0.085, rot=(0, 0, rot_z), bevel=0.010)
        self.box("granite_carved", *loc(-width*0.50, -0.02, 0), 0.065, 0.08, height, rot=(0, 0, rot_z), bevel=0.006)
        self.box("granite_carved", *loc( width*0.50, -0.02, 0), 0.065, 0.08, height, rot=(0, 0, rot_z), bevel=0.006)
        # Recessed warm glowing study glass + dark teak window mullions (pushed cleanly outside wall bevel -> 0 z-fighting!)
        self.box("window_warm",    *loc(0, -0.014, 0), width*0.86, 0.022, height*0.92, rot=(0, 0, rot_z), bevel=0.0)
        self.box("varnished_teak", *loc(0, -0.028, 0), 0.024, 0.026, height*0.92, rot=(0, 0, rot_z), bevel=0.002)
        for hz in (-height*0.16, height*0.16):
            self.box("varnished_teak", *loc(0, -0.028, hz), width*0.88, 0.026, 0.024, rot=(0, 0, rot_z), bevel=0.002)
        if shutters:
            sw = width * 0.46
            for sgn in (-1.0, 1.0):
                sx_sh = sgn * (width * 0.54 + sw * 0.48)
                self.box("shutter_green", *loc(sx_sh, -0.036, 0), sw, 0.036, height * 0.96, rot=(0, 0, rot_z), bevel=0.005)
                for sl in range(5):
                    sl_z = -height*0.36 + sl * (height*0.72 / 4.0)
                    self.box("carved_recess", *loc(sx_sh, -0.056, sl_z), sw*0.78, 0.012, 0.018, rot=(0, 0, rot_z), bevel=0.002)
                for hz_h in (-height*0.32, height*0.32):
                    self.box("iron_forged", *loc(sgn*(width*0.52), -0.052, hz_h), 0.07, 0.016, 0.022, rot=(0, 0, rot_z), bevel=0.002)

    def stone_balustrade(self, p0, p1, z_base, h=0.34):
        """Classical carved granite balustrade with bottom rail, turned stone balusters & heavy beveled coping."""
        x0, y0 = p0; x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 0.22:
            return
        ang = math.atan2(dy, dx)
        mx, my = 0.5*(x0+x1), 0.5*(y0+y1)
        self.box("granite_plinth", mx, my, z_base + 0.04, dist, 0.14, 0.08, rot=(0, 0, ang), bevel=0.008)
        self.box("granite_carved", mx, my, z_base + h,    dist + 0.02, 0.17, 0.075, rot=(0, 0, ang), bevel=0.010)
        n_bal = max(2, int(round((dist - 0.18) / 0.17)))
        for i in range(n_bal):
            t = (i + 0.5) / n_bal
            bx, by = x0 + dx * t, y0 + dy * t
            self.lathe("granite_carved", bx, by, z_base + 0.08, [
                (0.042, 0.0), (0.026, 0.05), (0.046, 0.11), (0.024, 0.18), (0.040, 0.23)
            ], segs=8, smooth=True)

    def teak_railing(self, p0, p1, z_base, h=0.40):
        """Carved dark varnished-teak colonial veranda balustrade with slender vertical spindles."""
        x0, y0 = p0; x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 0.18:
            return
        ang = math.atan2(dy, dx)
        mx, my = 0.5*(x0+x1), 0.5*(y0+y1)
        self.box("varnished_teak", mx, my, z_base + 0.05, dist, 0.055, 0.05, rot=(0, 0, ang), bevel=0.006)
        self.box("varnished_teak", mx, my, z_base + h,    dist, 0.075, 0.055, rot=(0, 0, ang), bevel=0.008)
        n_sp = max(2, int(round((dist - 0.08) / 0.10)))
        for i in range(n_sp):
            t = (i + 0.5) / n_sp
            self.box("varnished_teak", x0 + dx*t, y0 + dy*t, z_base + h*0.52, 0.026, 0.026, h - 0.08, bevel=0.004)

    def hip_barrel_roof(self, cx, cy, hw, hd, z_base, z_top, col_step=0.145):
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
        # Front & Back slopes barrel-tile ribs
        n_fb = max(6, int(round((2 * hw - 0.16) / col_step)))
        for sy in (-1.0, 1.0):
            for ic in range(n_fb + 1):
                px = -hw + 0.08 + ic * ((2 * hw - 0.16) / n_fb)
                t_max = 1.0 if abs(px) <= rx else max(0.0, (hw - abs(px)) / max(0.05, hd))
                if t_max < 0.12:
                    continue
                p0 = (cx + px, cy + sy * hd, z_base + 0.025)
                p1 = (cx + px, cy + sy * hd * (1.0 - t_max), z_base + (z_top - z_base) * t_max + 0.028)
                self.tube(mats_t[ic % 3], [p0, p1], radius=0.036, segs=6)
        # Left & Right slopes barrel-tile ribs
        n_lr = max(5, int(round((2 * hd - 0.16) / col_step)))
        for sx in (-1.0, 1.0):
            for ic in range(n_lr + 1):
                py = -hd + 0.08 + ic * ((2 * hd - 0.16) / n_lr)
                t_max = max(0.0, 1.0 - abs(py) / max(0.05, hd))
                if t_max < 0.12:
                    continue
                p0 = (cx + sx * hw, cy + py, z_base + 0.025)
                p1 = (cx + sx * (hw - hd * t_max), cy + py * (1.0 - t_max), z_base + (z_top - z_base) * t_max + 0.028)
                self.tube(mats_t[(ic + 1) % 3], [p0, p1], radius=0.034, segs=6)
        # Bold Terracotta Hip & Ridge Cap Tiles
        for p0, p1 in (
            ((cx - hw, cy - hd, z_base + 0.035), (cx - rx, cy, z_top + 0.035)),
            ((cx + hw, cy - hd, z_base + 0.035), (cx + rx, cy, z_top + 0.035)),
            ((cx - hw, cy + hd, z_base + 0.035), (cx - rx, cy, z_top + 0.035)),
            ((cx + hw, cy + hd, z_base + 0.035), (cx + rx, cy, z_top + 0.035)),
        ):
            self.tube("terracotta_c", [p0, p1], radius=0.048, segs=8)
        if rx > 0.04:
            self.tube("terracotta_c", [(cx - rx - 0.03, cy, z_top + 0.042), (cx + rx + 0.03, cy, z_top + 0.042)], radius=0.054, segs=8)

    def wall_lantern(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir[0] * 0.10, out_dir[1] * 0.10
        self.box("iron_forged", x, y, z, 0.05, 0.035, 0.12, bevel=0.004)
        self.tube("iron_forged", [(x, y, z + 0.035), (x + ox, y + oy, z + 0.05), (x + ox, y + oy, z - 0.02)], radius=0.010, segs=6)
        lx, ly = x + ox, y + oy
        self.cyl("lantern_glow", lx, ly, z - 0.09, 0.038, 0.052, 0.11, segs=6, smooth=False)
        self.cyl("iron_forged",  lx, ly, z - 0.02, 0.064, 0.010, 0.050, segs=6, smooth=False)
        self.cyl("brass_aged",   lx, ly, z - 0.155, 0.038, 0.014, 0.036, segs=6, smooth=False)

    def wicker_chair(self, cx, cy, z0, yaw=0.0):
        """Colonial veranda wicker armchair & cushion (Breakout 01!)."""
        c, s = math.cos(yaw), math.sin(yaw)
        def loc(lx, ly, lz):
            return (cx + lx*c - ly*s, cy + lx*s + ly*c, z0 + lz)
        self.box("wicker_warm", *loc(0, 0, 0.14), 0.24, 0.24, 0.04, rot=(0, 0, yaw), bevel=0.006)
        self.box("wicker_warm", *loc(0, 0.11, 0.28), 0.24, 0.04, 0.28, rot=(-0.15, 0, yaw), bevel=0.006)
        for sgn in (-1.0, 1.0):
            self.box("wicker_warm", *loc(sgn*0.11, 0.01, 0.21), 0.035, 0.22, 0.035, rot=(0, 0, yaw), bevel=0.004)
            for ly_l in (-0.09, 0.09):
                self.cyl("varnished_teak", *loc(sgn*0.095, ly_l, 0.07), 0.015, 0.015, 0.14, segs=6)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Manager's Manor Architecture (Breakouts 01, 02, 03!)
# ---------------------------------------------------------------------------
def build_house_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1887)

    # =========================================================================
    # A. HIGH WEATHERED GRANITE TERRACE PLINTH, BALUSTRADE & 6-STEP FRONT STAIRS (Z = 0..0.52)
    # 2x2 footprint: X, Y in [-1.94, +1.94]. Front is -Y; Rear + Secret Cellar is +Y / -X!
    # =========================================================================
    hb.box("granite_moss",   0.0, 0.16, 0.06, 3.88, 3.54, 0.12, bevel=0.014)
    hb.box("granite_plinth", 0.0, 0.16, 0.28, 3.74, 3.36, 0.36, bevel=0.012)

    def ashlar_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        for r in range(2):
            z = 0.12 + (r + 0.5) * 0.165
            n = max(2, int(round(length / 0.38)))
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
                bump = rng.uniform(-0.008, 0.012)
                if axis == 'X':
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, z, seg_l - 0.016, 0.08, 0.148, bevel=0.012)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), z, 0.08, seg_l - 0.016, 0.148, bevel=0.012)

    ashlar_run(-1.86, -1.52, -0.76, -1.52, 'X', -1.0)
    ashlar_run( 0.76, -1.52,  1.86, -1.52, 'X', -1.0)
    ashlar_run(-1.88, -1.48, -1.88,  1.82, 'Y', -1.0)
    ashlar_run( 1.88, -1.48,  1.88,  1.82, 'Y', +1.0)
    ashlar_run(-1.86,  1.84,  1.86,  1.84, 'X', +1.0)

    # Heavy beveled flagstone courtyard terrace deck (Z = 0.46..0.52)
    hb.box("granite_carved", 0.0, 0.16, 0.475, 3.84, 3.44, 0.06, bevel=0.014)
    # Classical stone terrace corner newel pedestals & balustrades (matching house-spec.png!)
    newels = [(-1.82, -1.50), (-0.74, -1.50), (0.74, -1.50), (1.82, -1.50), (-1.82, 1.78), (1.82, 1.78)]
    for nx, ny in newels:
        hb.box("granite_plinth", nx, ny, 0.67, 0.25, 0.25, 0.34, bevel=0.012)
        hb.box("granite_carved", nx, ny, 0.86, 0.30, 0.30, 0.055, bevel=0.010)
    # Stone finial orbs on rear & outer terrace corner piers; warm pillar lanterns on front stair piers!
    for nx, ny in ((-1.82, -1.50), (1.82, -1.50), (-1.82, 1.78), (1.82, 1.78)):
        hb.sphere("granite_carved", nx, ny, 0.94, 0.075, segs=12, rings=8)
    for sx_l in (-0.74, 0.74):
        hb.cyl("iron_forged",  sx_l, -1.50, 0.94, 0.045, 0.036, 0.10, segs=8)
        hb.cyl("lantern_glow", sx_l, -1.50, 1.05, 0.048, 0.068, 0.14, segs=6, smooth=False)
        hb.cyl("iron_forged",  sx_l, -1.50, 1.15, 0.082, 0.012, 0.065, segs=6, smooth=False)

    hb.stone_balustrade((-1.70, -1.50), (-0.86, -1.50), 0.50, h=0.33)
    hb.stone_balustrade(( 0.86, -1.50), ( 1.70, -1.50), 0.50, h=0.33)
    # Leave clean opening in left stone balustrade at Y in [0.10, 0.94] for secret iron cellar bulkhead!
    hb.stone_balustrade((-1.82, -1.38), (-1.82,  0.04), 0.50, h=0.33)
    hb.stone_balustrade((-1.82,  1.00), (-1.82,  1.66), 0.50, h=0.33)
    hb.stone_balustrade(( 1.82, -1.38), ( 1.82,  1.66), 0.50, h=0.33)
    hb.stone_balustrade((-1.70,  1.78), ( 1.70,  1.78), 0.50, h=0.33)

    # Grand 6-Step Front Stone Staircase (Y in [-1.96, -1.42], X in [-0.66, +0.66])
    for s in range(6):
        sy = -1.92 + s * 0.088
        sh = (s + 1) * 0.080
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth", 0.0, sy, sh * 0.5, 1.32, 0.11, sh, bevel=0.009)
    # Stepped granite stair cheek-walls & front bottom newel posts
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn * 0.74, -1.74, 0.25, 0.18, 0.44, 0.50, bevel=0.012)
        hb.box("granite_carved", sgn * 0.74, -1.74, 0.52, 0.22, 0.48, 0.055, bevel=0.010)
        hb.box("granite_carved", sgn * 0.74, -1.91, 0.36, 0.20, 0.20, 0.42, bevel=0.010)

    # =========================================================================
    # B. BREAKOUT 02: SECRET IRON BULKHEAD CELLAR VAULT (Left-Rear Terrace Flank!) & MASONIC RELIEF
    # Placed unobstructed on left flank (X = -1.78, Y = +0.52) matching house-spec.png main 3/4 view!
    # =========================================================================
    vx_c, vy_c = -1.78, 0.52
    # Stepped granite vault cheek walls flanking the sloped iron cellar hatch
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", vx_c + 0.04, vy_c + sgn * 0.42, 0.28, 0.48, 0.14, 0.56, bevel=0.012)
        hb.box("granite_carved", vx_c + 0.04, vy_c + sgn * 0.42, 0.58, 0.52, 0.18, 0.055, bevel=0.010)
    hb.box("void_dark", vx_c + 0.08, vy_c, 0.24, 0.40, 0.68, 0.42, bevel=0.0)
    # Heavy rusted forged-iron sloped double bulkhead vault doors + rivets + tarnished-brass padlock!
    for sgn in (-1.0, 1.0):
        hb.box("iron_forged", vx_c - 0.02, vy_c + sgn * 0.17, 0.34, 0.54, 0.32, 0.04, rot=(0, -0.62, 0), bevel=0.006)
        for hx_b in (-0.14, 0.14):
            hb.box("iron_forged", vx_c - 0.02 + hx_b*0.8, vy_c + sgn * 0.24, 0.36 + hx_b*0.56, 0.04, 0.14, 0.022, rot=(0, -0.62, 0), bevel=0.003)
    hb.box("iron_forged", vx_c - 0.02, vy_c, 0.36, 0.56, 0.036, 0.025, rot=(0, -0.62, 0), bevel=0.003)
    hb.box("brass_aged",  vx_c - 0.22, vy_c, 0.22, 0.068, 0.088, 0.075, bevel=0.008)  # heavy brass padlock!
    # Deeply Chiseled 3D Masonic Compass-and-Square + Eye Masonry Relief on Left Granite Plinth Wall!
    mx_r, my_r, mz_r = -1.91, -0.66, 0.29
    hb.box("granite_carved", mx_r, my_r, mz_r, 0.050, 0.38, 0.26, bevel=0.008)
    hb.box("carved_recess",  mx_r - 0.020, my_r, mz_r, 0.018, 0.30, 0.19, bevel=0.003)
    hb.box("granite_carved", mx_r - 0.028, my_r - 0.042, mz_r + 0.020, 0.018, 0.125, 0.018, rot=( 0.98, 0, 0), bevel=0.002)
    hb.box("granite_carved", mx_r - 0.028, my_r + 0.042, mz_r + 0.020, 0.018, 0.125, 0.018, rot=(-0.98, 0, 0), bevel=0.002)
    hb.box("granite_carved", mx_r - 0.028, my_r - 0.042, mz_r - 0.026, 0.018, 0.115, 0.018, rot=(-0.78, 0, 0), bevel=0.002)
    hb.box("granite_carved", mx_r - 0.028, my_r + 0.042, mz_r - 0.026, 0.018, 0.115, 0.018, rot=( 0.78, 0, 0), bevel=0.002)
    hb.sphere("brass_aged",  mx_r - 0.032, my_r,         mz_r + 0.002, 0.016, sx=0.5, sy=1.2, sz=0.75)

    # =========================================================================
    # C. TWO-STORY COLONIAL-MEDITERRANEAN MANOR BODY, QUOINS & SHUTTERED WINDOWS (Z = 0.50..2.74)
    # =========================================================================
    my_c = 0.36  # manor main body center Y (Y in [-0.46, +1.18], leaving front veranda Y in [-1.22, -0.46]!)
    hb.box("stucco_manor",   0.0, my_c, 1.62, 2.72, 1.64, 2.24, bevel=0.018)
    # Molded horizontal stone string-course between 1st & 2nd floors + roof eaves cornice!
    hb.box("granite_carved", 0.0, my_c, 1.64, 2.80, 1.72, 0.085, bevel=0.010)
    hb.box("granite_carved", 0.0, my_c, 2.72, 2.86, 1.78, 0.10,  bevel=0.012)
    hb.box("varnished_teak", 0.0, my_c, 2.66, 2.94, 1.86, 0.06,  bevel=0.008)

    # Heavy Alternating Weathered Granite Corner Quoins on all 4 vertical manor corners!
    for sx in (-1.0, 1.0):
        for sy_c in (-0.46, 1.18):
            sy_dir = -1.0 if sy_c < 0 else 1.0
            for r_q in range(8):
                qz = 0.64 + r_q * 0.255
                qx = 0.24 if r_q % 2 == 0 else 0.16
                qy = 0.16 if r_q % 2 == 0 else 0.24
                hb.box("granite_plinth", sx*(1.36 - qx*0.35), sy_c - sy_dir*qy*0.35, qz, qx, qy, 0.19, bevel=0.010)

    # Tall Warm Glowing Shuttered Study Windows on Left (-X), Right (+X), Rear (+Y) & Front Veranda (-Y)!
    # Left & Right flanks (2 windows on ground floor, 2 windows on 2nd floor)
    for sgn in (-1.0, 1.0):
        for wy in (-0.02, 0.74):
            hb.shuttered_window(sgn * 1.36, wy, 1.08, rot_z=sgn * math.pi * 0.5, width=0.34, height=0.64, shutters=True)
            hb.shuttered_window(sgn * 1.36, wy, 2.18, rot_z=sgn * math.pi * 0.5, width=0.34, height=0.62, shutters=True)
    # Rear Facade (+Y, Breakout 02 — 3 warm glowing study windows with green louvered shutters!)
    for wx_r in (-0.82, 0.0, 0.82):
        hb.shuttered_window(wx_r, 1.18, 1.08, rot_z=math.pi, width=0.36, height=0.66, shutters=True)
        hb.shuttered_window(wx_r, 1.18, 2.18, rot_z=math.pi, width=0.36, height=0.62, shutters=True)
    # Front Facade behind Veranda (-Y = -0.46): 2 ground-floor windows flanking portal + 3 upper balcony doors/windows!
    for wx_f in (-0.86, 0.86):
        hb.shuttered_window(wx_f, -0.46, 1.08, rot_z=0.0, width=0.38, height=0.68, shutters=True)
    for wx_u in (-0.86, 0.0, 0.86):
        hb.shuttered_window(wx_u, -0.46, 2.16, rot_z=0.0, width=0.38, height=0.68, shutters=True)

    # =========================================================================
    # D. BREAKOUT 01: TWO-STORY VARNISHED-TEAK FRONT VERANDA, ALL-SEEING EYE PORTAL & FURNITURE!
    # =========================================================================
    vy_front = -1.18
    # Planked dark-teak ground veranda deck & upper balcony deck
    hb.box("teak_deck",      0.0, -0.84, 0.52, 2.74, 0.76, 0.05, bevel=0.008)
    hb.box("varnished_teak", 0.0, -0.84, 1.62, 2.82, 0.82, 0.09, bevel=0.010)
    # 6 Carved Varnished-Teak Structural Veranda Columns (ground + upper gallery) + corner knee braces!
    col_xs = (-1.30, -0.78, -0.42, 0.42, 0.78, 1.30)
    for cx_v in col_xs:
        # Ground floor column
        hb.box("granite_carved", cx_v, vy_front, 0.57, 0.13, 0.13, 0.10, bevel=0.008)
        hb.box("varnished_teak", cx_v, vy_front, 1.09, 0.085, 0.085, 0.98, bevel=0.008)
        hb.box("varnished_teak", cx_v, vy_front, 1.56, 0.13, 0.13, 0.06, bevel=0.006)
        # Upper balcony column
        hb.box("varnished_teak", cx_v, vy_front, 2.12, 0.078, 0.078, 0.94, bevel=0.008)
        hb.box("varnished_teak", cx_v, vy_front, 2.57, 0.12, 0.12, 0.055, bevel=0.006)
        # Decorative carved timber bracket braces at column tops
        hb.box("varnished_teak", cx_v, vy_front + 0.09, 2.48, 0.04, 0.16, 0.04, rot=(0.72, 0, 0), bevel=0.004)
    # Veranda beams & sloped terracotta barrel-tile awning roof over 2nd-floor balcony!
    hb.box("varnished_teak", 0.0, vy_front, 2.61, 2.76, 0.10, 0.09, bevel=0.008)
    hb.box("terracotta_b",   0.0, -0.84, 2.74, 2.94, 0.94, 0.06, rot=(0.24, 0, 0), bevel=0.008)
    for i_v in range(19):
        rx_v = -1.38 + i_v * (2.76 / 18.0)
        hb.tube("terracotta_a" if i_v % 2 == 0 else "terracotta_c",
                [(rx_v, -0.42, 2.86), (rx_v, -1.28, 2.66)], radius=0.030, segs=6)

    # Lower & Upper Carved Dark-Teak Veranda Balustrades!
    # Ground floor (open center between -0.42 and +0.42 for grand steps!)
    hb.teak_railing((-1.26, vy_front), (-0.46, vy_front), 0.54, h=0.38)
    hb.teak_railing(( 0.46, vy_front), ( 1.26, vy_front), 0.54, h=0.38)
    hb.teak_railing((-1.30, -0.50),    (-1.30, vy_front), 0.54, h=0.38)
    hb.teak_railing(( 1.30, -0.50),    ( 1.30, vy_front), 0.54, h=0.38)
    # Upper floor full wrap balustrade
    hb.teak_railing((-1.26, vy_front), ( 1.26, vy_front), 1.66, h=0.40)
    hb.teak_railing((-1.30, -0.50),    (-1.30, vy_front), 1.66, h=0.40)
    hb.teak_railing(( 1.30, -0.50),    ( 1.30, vy_front), 1.66, h=0.40)

    # HERO BREAKOUT 01: STUDY PORTAL, DOUBLE TEAK DOORS & CARVED ALL-SEEING EYE + COMPASS PEDIMENT!
    dy_h = -0.46
    # Stone doorway pilasters
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", sgn * 0.36, dy_h - 0.03, 0.96, 0.11, 0.11, 0.88, bevel=0.008)
    # Recessed paneled dark varnished-teak double doors + brass knockers + strap hinges
    hb.box("varnished_teak", -0.155, dy_h + 0.01, 0.96, 0.29, 0.07, 0.88, bevel=0.006)
    hb.box("varnished_teak",  0.155, dy_h + 0.01, 0.96, 0.29, 0.07, 0.88, bevel=0.006)
    hb.box("carved_recess",   0.000, dy_h - 0.02, 0.96, 0.016, 0.03, 0.86, bevel=0.0)
    for sgn in (-1.0, 1.0):
        hb.box("teak_deck",  sgn * 0.155, dy_h - 0.024, 1.12, 0.19, 0.02, 0.28, bevel=0.004)
        hb.box("teak_deck",  sgn * 0.155, dy_h - 0.024, 0.78, 0.19, 0.02, 0.24, bevel=0.004)
        hb.cyl("brass_aged", sgn * 0.075, dy_h - 0.032, 0.96, 0.028, 0.028, 0.012, segs=10, rot=(math.pi/2, 0, 0))
        kn = [(sgn*0.075 + math.cos(2*math.pi*i/12)*0.028, dy_h - 0.038, 0.93 + math.sin(2*math.pi*i/12)*0.028) for i in range(12)]
        hb.tube("brass_aged", kn, radius=0.007, segs=6, closed=True)
    # Carved Stone Triangular Portal Pediment over Study Doors (Z = 1.38 .. 1.62)
    hb.box("granite_carved", 0.0, dy_h - 0.04, 1.40, 0.86, 0.14, 0.075, bevel=0.008)
    hb.tri_prism("carved_recess", (-0.40, 1.43), (0.40, 1.43), (0.0, 1.66), depth=0.10, center=dy_h - 0.04, axis='Y')
    hb.box("granite_carved", -0.22, dy_h - 0.05, 1.56, 0.49, 0.14, 0.055, rot=(0, -0.52, 0), bevel=0.008)
    hb.box("granite_carved",  0.22, dy_h - 0.05, 1.56, 0.49, 0.14, 0.055, rot=(0,  0.52, 0), bevel=0.008)
    # HERO SCULPTED ALL-SEEING EYE + MASONIC COMPASS RIGHT IN THE PORTAL PEDIMENT (Breakout 01!)
    ey_h = dy_h - 0.092
    ez_h = 1.525
    # Compass legs framing the Eye
    hb.box("granite_carved", -0.055, ey_h, ez_h - 0.005, 0.16, 0.018, 0.018, rot=(0,  1.05, 0), bevel=0.003)
    hb.box("granite_carved",  0.055, ey_h, ez_h - 0.005, 0.16, 0.018, 0.018, rot=(0, -1.05, 0), bevel=0.003)
    # Almond All-Seeing Eye with carved eyelids, brass iris ring & piercing dark pupil!
    hb.sphere("eye_sclera", 0.0, ey_h - 0.008, ez_h, 0.048, sx=1.32, sy=0.45, sz=0.68, segs=14, rings=8)
    up_he = [(-0.085 + 0.170*i/12.0, ey_h - 0.018 - math.sin(math.pi*i/12.0)*0.010, ez_h + math.sin(math.pi*i/12.0)*0.046) for i in range(13)]
    lo_he = [(-0.085 + 0.170*i/12.0, ey_h - 0.016 - math.sin(math.pi*i/12.0)*0.008, ez_h - math.sin(math.pi*i/12.0)*0.038) for i in range(13)]
    hb.tube("granite_carved", up_he, radius=0.010, segs=8)
    hb.tube("granite_carved", lo_he, radius=0.009, segs=8)
    iris_h = [(math.cos(2*math.pi*i/14)*0.025, ey_h - 0.026, ez_h + math.sin(2*math.pi*i/14)*0.025) for i in range(14)]
    hb.tube("brass_aged", iris_h, radius=0.008, segs=6, closed=True)
    hb.sphere("void_dark", 0.0, ey_h - 0.031, ez_h, 0.017, sy=0.55, segs=10, rings=6)

    # Twin Warm Wall Lanterns + Discreet Modern Brass Keypad/Intercom + Subtle CCTV under Veranda Eave!
    hb.wall_lantern(-0.48, dy_h - 0.02, 1.24, out_dir=(0, -1))
    hb.wall_lantern( 0.48, dy_h - 0.02, 1.24, out_dir=(0, -1))
    hb.box("iron_forged", 0.44, dy_h - 0.025, 0.96, 0.08, 0.035, 0.13, bevel=0.004)
    hb.box("keypad_led",  0.44, dy_h - 0.044, 0.99, 0.045, 0.010, 0.032, bevel=0.001)
    hb.box("brass_aged",  0.44, dy_h - 0.044, 0.94, 0.045, 0.010, 0.048, bevel=0.001)
    # Discreet white surveillance camera tucked right under front veranda ceiling corner
    hb.cyl("cctv_white",  -1.18, -1.06, 1.54, 0.030, 0.026, 0.085, segs=10, rot=(1.15, 0, -0.48))
    hb.cyl("iron_forged", -1.21, -1.09, 1.52, 0.018, 0.018, 0.015, segs=8,  rot=(1.15, 0, -0.48))

    # Colonial Wicker Armchairs & Small Round Side Tables on Left & Right Front Veranda (Breakout 01!)
    hb.wicker_chair(-1.02, -0.84, 0.54, yaw=0.35)
    hb.wicker_chair( 1.02, -0.84, 0.54, yaw=-0.35)
    for sx_t in (-0.70, 0.70):
        hb.cyl("varnished_teak", sx_t, -0.86, 0.65, 0.025, 0.025, 0.22, segs=8)
        hb.cyl("varnished_teak", sx_t, -0.86, 0.77, 0.11,  0.11,  0.024, segs=12)

    # =========================================================================
    # E. BREAKOUT 03: TERRACOTTA HIPPED ROOF, STONE CHIMNEY & VERDIGRIS BELVEDERE CUPOLA!
    # =========================================================================
    hb.hip_barrel_roof(0.0, my_c, hw=1.54, hd=0.98, z_base=2.72, z_top=3.54, col_step=0.145)

    # Tapered Weathered Stone Manor Chimney with Stepped Cornice & Twin Terracotta Pots (X=+0.82, Y=+0.52)
    ch_x, ch_y = 0.84, 0.50
    hb.box("granite_plinth", ch_x, ch_y, 3.36, 0.36, 0.36, 0.92, bevel=0.014)
    hb.box("granite_carved", ch_x, ch_y, 3.84, 0.44, 0.44, 0.08, bevel=0.012)
    hb.box("granite_plinth", ch_x, ch_y, 3.91, 0.34, 0.34, 0.08, bevel=0.010)
    for ox_p in (-0.08, 0.08):
        hb.lathe("terracotta_a", ch_x + ox_p, ch_y, 3.94, [
            (0.058, 0.0), (0.048, 0.12), (0.062, 0.16), (0.044, 0.19)
        ], segs=10, smooth=True)

    # HERO BREAKOUT 03: OCTAGONAL OXIDIZED VERDIGRIS-COPPER BELVEDERE CUPOLA WITH OWL WEATHERVANE & TELESCOPE!
    bx_c, by_c = -0.22, my_c
    # Molded wooden/copper octagonal belvedere plinth & glazed watch lantern (Z = 3.38 .. 3.96)
    hb.cyl("varnished_teak",   bx_c, by_c, 3.52, 0.42, 0.40, 0.24, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    hb.cyl("verdigris_copper", bx_c, by_c, 3.65, 0.44, 0.44, 0.05, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    hb.cyl("window_warm",      bx_c, by_c, 3.82, 0.34, 0.34, 0.30, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    for i in range(8):
        a = math.pi * i / 4.0 + math.pi / 8.0
        hb.cyl("verdigris_copper", bx_c + math.cos(a)*0.37, by_c + math.sin(a)*0.37, 3.82, 0.026, 0.026, 0.34, segs=6)
    # Flared Ogee Oxidized Verdigris-Copper Cupola Dome with 8 Standing Copper Ribs (Z = 3.96 .. 4.38)
    cup_prof = [(0.48, 0.00), (0.46, 0.03), (0.38, 0.09), (0.28, 0.17), (0.18, 0.27), (0.10, 0.36), (0.06, 0.40)]
    hb.lathe("verdigris_copper", bx_c, by_c, 3.96, cup_prof, segs=8, phase=math.pi/8, smooth=False)
    for i in range(8):
        a = math.pi * i / 4.0 + math.pi / 8.0
        rpts = [(bx_c + math.cos(a)*(r + 0.012), by_c + math.sin(a)*(r + 0.012), 3.96 + dz + 0.008) for r, dz in cup_prof]
        hb.tube("brass_aged" if i % 2 == 0 else "verdigris_copper", rpts, radius=0.014, segs=6)
    # Turned Tarnished-Brass Spire + SCULPTED 3D BRASS OWL WEATHERVANE (Breakout 03!)
    hb.lathe("brass_aged", bx_c, by_c, 4.35, [(0.085, 0.0), (0.055, 0.05), (0.070, 0.09), (0.020, 0.14)], segs=12, smooth=True)
    hb.cyl("brass_aged", bx_c, by_c, 4.62, 0.014, 0.011, 0.28, segs=8)
    # Weathervane cardinal arrows crossbar
    hb.cyl("brass_aged", bx_c, by_c, 4.62, 0.008, 0.008, 0.34, segs=8, rot=(0, math.pi/2, 0.35))
    hb.cyl("brass_aged", bx_c, by_c, 4.62, 0.008, 0.008, 0.28, segs=8, rot=(math.pi/2, 0, 0.35))
    # Sculpted Tarnished-Brass Perched Owl Silhouette crowning the Weathervane!
    oz = 4.77
    hb.sphere("brass_aged", bx_c, by_c, oz,        0.055, sx=0.82, sy=0.78, sz=1.22, segs=12, rings=8)  # owl body
    hb.sphere("brass_aged", bx_c, by_c, oz + 0.072, 0.042, sx=0.95, sy=0.88, sz=0.88, segs=10, rings=8) # owl head
    # Iconic pointed owl ear tufts + folded wing ridges + beak
    hb.cyl("brass_aged", bx_c - 0.026, by_c, oz + 0.112, 0.014, 0.002, 0.036, segs=6, rot=(0, -0.35, 0))
    hb.cyl("brass_aged", bx_c + 0.026, by_c, oz + 0.112, 0.014, 0.002, 0.036, segs=6, rot=(0,  0.35, 0))
    hb.sphere("brass_aged", bx_c - 0.045, by_c, oz - 0.005, 0.034, sx=0.55, sy=0.90, sz=1.35, segs=8, rings=6)
    hb.sphere("brass_aged", bx_c + 0.045, by_c, oz - 0.005, 0.034, sx=0.55, sy=0.90, sz=1.35, segs=8, rings=6)
    hb.cyl("brass_aged", bx_c, by_c - 0.040, oz + 0.068, 0.012, 0.002, 0.028, segs=6, rot=(math.pi/2, 0, 0))

    # MINIATURE TARNISHED-BRASS ASTRONOMICAL TELESCOPE on Rooftop Deck Beside Cupola (Exact Breakout 03 Detail!)
    tx_t, ty_t, tz_t = 0.36, 0.28, 3.55
    # Brass tripod legs + swivel fork
    for k in range(3):
        a = 2.0 * math.pi * k / 3.0 + 0.4
        hb.tube("iron_forged", [(tx_t + math.cos(a)*0.11, ty_t + math.sin(a)*0.11, tz_t - 0.08), (tx_t, ty_t, tz_t + 0.14)], radius=0.011, segs=6)
    hb.sphere("brass_aged", tx_t, ty_t, tz_t + 0.16, 0.028, segs=8, rings=6)
    # Tapered polished-brass spyglass telescope tube angled smoothly skyward/seaward!
    hb.cyl("brass_aged", tx_t + 0.04, ty_t - 0.08, tz_t + 0.24, 0.022, 0.044, 0.40, segs=12, rot=(1.12, 0.0, -0.35))
    hb.cyl("iron_forged", tx_t + 0.11, ty_t - 0.24, tz_t + 0.32, 0.048, 0.048, 0.04, segs=12, rot=(1.12, 0.0, -0.35))

    # =========================================================================
    # F. MEDITERRANEAN CYPRESSES, POTTED TERRACE PALMS & LUSH CLIMBING IVY
    # =========================================================================
    hb.cypress_tree(-1.58,  1.22, 0.50, height=1.55, radius=0.19, seed=81)
    hb.cypress_tree( 1.58, -0.68, 0.50, height=1.42, radius=0.18, seed=82)
    hb.potted_palm(-1.56, -1.16, 0.50, scale=0.95)
    hb.potted_palm( 1.56,  1.28, 0.50, scale=0.90)
    # Lush trailing botanical coastal ivy climbing rear & left sandstone manor walls (Breakout 02!)
    hb.ivy_vine([(-1.38,  0.42, 0.56), (-1.38,  0.76, 1.12), (-1.36,  1.16, 1.68), (-1.18,  1.20, 2.22)],
                leaves_per_seg=12, leaf_scale=0.072, seed=311)
    hb.ivy_vine([( 0.52,  1.20, 0.58), ( 0.78,  1.20, 1.18), ( 1.08,  1.20, 1.78), ( 1.24,  1.18, 2.34)],
                leaves_per_seg=11, leaf_scale=0.070, seed=312)
    hb.ivy_vine([(-0.46,  1.20, 0.56), (-0.26,  1.20, 1.06), (-0.42,  1.20, 1.58)],
                leaves_per_seg=10, leaf_scale=0.066, seed=313)

    # Materialize single merged hero mesh
    hb.bm.normal_update()
    mesh_data = bpy.data.meshes.new("House_Hero_Mesh")
    hb.bm.to_mesh(mesh_data)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh_data.materials.append(mats[mk])
    obj = bpy.data.objects.new("House_Hero", mesh_data)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Cycles 2K Baking
# ---------------------------------------------------------------------------
def bake_cycles_textures(obj, mats, tex_size=2048, ao_samples=12):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"window": win, "scene": scene, "active_object": obj, "selected_objects": [obj], "object": obj}
    if area and region:
        ov.update({"area": area, "region": region})

    t0 = time.time()
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
    with bpy.context.temp_override(**ov, edit_object=obj, selected_editable_objects=[obj]):
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2 if tex_size >= 2048 else tex_size
    img_target = bpy.data.images.new("HouseBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("HouseBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    # Pass 1: Pure BaseColor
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

    # Pass 6: Local Raytraced Cycles AO
    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 8
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 1.25
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_lin_raw = bake_pass('EMIT', samples=max(5, ao_samples // 2), target_img=img_ao)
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

    p_albedo = save_clean_webp(albedo_out, "house-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "house-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "house-spec.webp",   quality=88)
    p_emiss  = save_clean_webp(em_out,     "house-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)
    return p_albedo, p_normal, p_spec, p_emiss


# ---------------------------------------------------------------------------
# 5. Render EEVEE Icon + Beauty + Macro Close-Ups & Export Single-Draw-Call .babylon
# ---------------------------------------------------------------------------
def export_baked_house(obj, tex_paths):
    scene = bpy.context.scene
    col = bpy.context.collection
    p_albedo, p_normal, p_spec, p_emiss = tex_paths

    baked_mat = bpy.data.materials.new("House_Baked_PBR")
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
    cam_data.ortho_scale = 6.55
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
    icon_path = os.path.join(ICONS_DIR, "icon-house.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 2. High-res 1024x768 beauty preview matching concept 3/4 view (full belvedere owl framed!)
    cam_data.type = 'PERSP'
    cam_data.lens = 42.0
    cam_obj.location = Vector((-4.9, -5.8, 4.35))
    cam_obj.rotation_euler = (Vector((0.0, 0.15, 2.00)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "house_hero_preview.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 3. Dedicated Macro Close-Up of Breakout 01 (Front Veranda Entrance + All-Seeing Eye Compass Pediment!)
    cam_data.lens = 58.0
    cam_obj.location = Vector((-0.22, -2.55, 1.38))
    cam_obj.rotation_euler = (Vector((0.0, -0.46, 1.30)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "house_crest_closeup.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 4. Left-Rear Flank Close-Up showing Secret Iron Bulkhead Cellar Vault, Shuttered Windows & Ivy!
    cam_data.lens = 45.0
    cam_obj.location = Vector((-4.6, 2.6, 2.35))
    cam_obj.rotation_euler = (Vector((-1.15, 0.55, 1.15)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "house_rear_closeup.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "house.blend")
    glb_path   = os.path.join(BLENDER_DIR, "house.glb")
    for stale in (blend_path + "1", blend_path + "@"):
        if os.path.exists(stale):
            try:
                os.remove(stale)
            except OSError:
                pass
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "house_hero.blend"), copy=True)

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
            "name": "house_baked_hero", "id": "house_baked_hero", "uniqueId": 4201,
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
            "diffuseTexture":  tex_slot("house-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("house-normal.webp", level=0.88),
            "specularTexture": tex_slot("house-spec.webp",   level=1.0),
            "emissiveTexture": tex_slot("house-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "house_hero_baked", "id": "house_hero_baked", "uniqueId": 4202, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "house_baked_hero", "materialUniqueId": 4201,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "house.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO HOUSE v2 (1:1 Concept) -> house.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_house_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "house")
    tex_paths = bake_cycles_textures(obj, mats, tex_size=2048, ao_samples=10)
    export_baked_house(obj, tex_paths)


if __name__ == "__main__":
    main()
