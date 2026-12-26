"""Hero VIP Bungalow 'Бунгало с видом' (bungalow, 2x2 tiles, v2) — Exact 1:1 Match to assets/concepts/bungalow-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector II · Elite Residency):
- Weathered granite ashlar terrace plinth (2x2 footprint: X, Y in [-1.96, +1.96], Z = 0..0.52)
  with damp mossy skirt, beveled ashlar courses, clean front-left corner stair notch housing an
  OPEN 5-step granite staircase with sloped wrought-iron handrail (ZERO plinth clipping!),
  rich varnished-teak planked sun deck, carved granite piers & forged wrought-iron scrollwork railing
- Breakout 03 (Carved Garden Obelisk):
  * Dark basalt tapered obelisk standing at the stair foot (-1.90, -1.90) with stepped plinth,
    embossed tarnished-brass occult All-Seeing Eye / glyph panels & gleaming brass pyramidion cap
- Mediterranean Stucco Villa & Open Lit Lounge:
  * Warm antique-cream stucco walls with granite base/quoins & lush 3D climbing coastal ivy
  * Wide OPEN double varnished-teak French doors swung outward onto the teak sun deck, revealing
    a cozy warmly lit lounge interior (rug, cream sofa, coffee table, warm sconce glow!)
  * Flanking glazed French doors/windows, twin warm wall carriage lanterns + brass deck floor lantern
- Breakout 01 (Sun Deck & Loungers):
  * 2 sculpted reclined teak sun loungers with cream cushions, slatted frames & side table with candle
  * 4 potted layered-frond coastal palms in ribbed granite urn planters (angled fronds, zero spheres!)
- Breakout 02 (Thatch & Terracotta Roof):
  * Main pitched roof + intersecting projecting front gable porch roof constructed from 6 stepped
    overlapping golden thatch shingle courses, directional straw ribs & frayed overhanging eaves
  * Crowned by aged Mediterranean terracotta half-round ridge tiles, dark teak lattice gable truss,
    and a carved verdigris-brass occult keystone plaque!
- 2K Cycles procedural PBR bake (bungalow-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Old-Money Moody Coastal Villa)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.016):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Weathered Antique-Cream Villa Stucco Plaster
    m, nt, nodes, links, bsdf, tc = make_base("stucco_villa")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=10.0, rough=0.68, dist=0.25)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
    mf = nodes.new('ShaderNodeMix')
    mf.data_type = 'FLOAT'
    mf.inputs['Factor'].default_value = 0.34
    links.new(n1.outputs['Fac'], mf.inputs['A'])
    links.new(n2.outputs['Fac'], mf.inputs['B'])
    rp = add_ramp(nodes, links, mf.outputs['Result'], [
        (0.20, (0.20, 0.180, 0.145)),
        (0.52, (0.40, 0.365, 0.295)),
        (0.84, (0.55, 0.505, 0.420)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.86
    add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=0.40, dist=0.015)

    # 2. Weathered Coastal Granite, Carved Trim, Dark Basalt Obelisk & Damp Moss Skirt
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.125, 0.122, 0.104), (0.255, 0.246, 0.206), (0.385, 0.370, 0.315), True,  0.56),
        ("granite_carved", (0.175, 0.170, 0.146), (0.335, 0.322, 0.274), (0.475, 0.455, 0.390), False, 0.42),
        ("granite_moss",   (0.046, 0.070, 0.040), (0.105, 0.136, 0.080), (0.180, 0.202, 0.132), True,  0.60),
        ("basalt_obelisk", (0.036, 0.042, 0.048), (0.068, 0.076, 0.084), (0.115, 0.122, 0.128), False, 0.36),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=10.0, rough=0.68, dist=0.22)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 11.0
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
            mrm.inputs['From Max'].default_value = 0.20
            mrm.inputs['To Min'].default_value = 0.68
            mrm.inputs['To Max'].default_value = 0.0
            links.new(sz.outputs['Z'], mrm.inputs['Value'])
            wm = nodes.new('ShaderNodeMix')
            wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.044, 0.068, 0.038, 1.0)
            links.new(mrm.outputs['Result'], wm.inputs['Factor'])
            links.new(col_out, wm.inputs['A'])
            col_out = wm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.82 if vname != "basalt_obelisk" else 0.62
        bm = nodes.new('ShaderNodeMath')
        bm.operation = 'MULTIPLY_ADD'
        bm.inputs[1].default_value = 0.72
        links.new(mf.outputs['Result'], bm.inputs[0])
        links.new(vr.outputs['Distance'], bm.inputs[2])
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.017)

    # 3. Golden Weathered Thatch (2 alternating straw shades with strong directional fiber!)
    for tname, c0, c1, c2 in (
        ("thatch_gold", (0.14, 0.098, 0.042), (0.31, 0.225, 0.098), (0.48, 0.365, 0.172)),
        ("thatch_dark", (0.095, 0.064, 0.028), (0.22, 0.155, 0.068), (0.35, 0.258, 0.118)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(tname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (14.0, 2.5, 14.0)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ns = add_noise(nodes, links, mp.outputs['Vector'], 5.8, detail=10.0, rough=0.76, dist=0.45)
        rp = add_ramp(nodes, links, ns.outputs['Fac'], [(0.18, c0), (0.52, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.90
        add_bump(nodes, links, ns.outputs['Fac'], bsdf, strength=0.68, dist=0.024)

    # 4. Terracotta Ridge Tiles, Teak Deck/Doors/Loungers, Cushion Cream, Rug Burgundy
    for wname, c0, c1, c2, rough, sc_xyz in (
        ("terracotta_ridge", (0.16, 0.062, 0.032), (0.33, 0.135, 0.068), (0.47, 0.205, 0.105), 0.78, (5.0, 5.0, 5.0)),
        ("teak_deck",        (0.088, 0.044, 0.020), (0.195, 0.102, 0.046), (0.305, 0.168, 0.078), 0.56, (2.2, 10.0, 5.0)),
        ("teak_dark",        (0.052, 0.025, 0.012), (0.125, 0.060, 0.028), (0.205, 0.102, 0.048), 0.44, (7.0, 3.0, 7.0)),
        ("linen_cream",      (0.32, 0.295, 0.240), (0.49, 0.455, 0.375), (0.62, 0.580, 0.488), 0.88, (12.0, 12.0, 12.0)),
        ("rug_wine",         (0.14, 0.036, 0.034), (0.26, 0.068, 0.058), (0.36, 0.105, 0.084), 0.92, (14.0, 14.0, 14.0)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = sc_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ng = add_noise(nodes, links, mp.outputs['Vector'], 4.5, detail=9.0, rough=0.68, dist=0.62)
        rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=0.38, dist=0.011)

    # 5. Metals: Forged Wrought Iron, Tarnished Antique Brass, Oxidized Verdigris Accent
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("iron_forged",      [(0.24, (0.024,0.028,0.036)), (0.56, (0.048,0.054,0.064)), (0.82, (0.125,0.072,0.042))], 0.82, 0.34, 0.60, 0.36),
        ("brass_aged",       [(0.22, (0.28, 0.195, 0.06)), (0.54, (0.60, 0.445, 0.16)), (0.84, (0.82, 0.640, 0.25))], 0.88, 0.18, 0.38, 0.20),
        ("verdigris_copper", [(0.22, (0.062,0.138,0.118)), (0.52, (0.145,0.310,0.265)), (0.82, (0.245,0.445,0.375))], 0.56, 0.36, 0.66, 0.36),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 9.0, detail=9.0, rough=0.70, dist=0.25)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 6. Coastal Palms, Ivy & Void Dark
    for fname, c0, c1, c2, rough in (
        ("palm_leaf", (0.042, 0.105, 0.032), (0.092, 0.198, 0.056), (0.165, 0.295, 0.088), 0.58),
        ("ivy_leaf",  (0.032, 0.082, 0.026), (0.074, 0.162, 0.046), (0.138, 0.245, 0.072), 0.54),
        ("bark_dark", (0.052, 0.036, 0.024), (0.105, 0.074, 0.048), (0.168, 0.118, 0.076), 0.88),
        ("void_dark", (0.008, 0.010, 0.014), (0.014, 0.018, 0.022), (0.022, 0.026, 0.032), 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.009)

    # 7. Warm Amber Lanterns, Candle & Cozy Lit Lounge Glazing
    for ename, base_c, em_c, em_s in (
        ("window_warm",   (0.80, 0.48, 0.14), (0.98, 0.56, 0.16), 2.1),
        ("interior_glow", (0.64, 0.38, 0.14), (0.86, 0.50, 0.16), 1.45),
        ("lantern_glow",  (0.98, 0.64, 0.18), (1.00, 0.66, 0.18), 3.0),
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=12, rot=(0, 0, 0), cap=True, smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, segs=10, rings=7, rot=(0, 0, 0), smooth=True):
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

    def tube(self, mk, pts, radius=0.018, segs=6, smooth=True, closed=False):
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

    # --- Reusable Bungalow Components ---
    def stone_pier(self, x, y, z_base, w=0.22, h=0.46):
        self.box("granite_plinth", x, y, z_base + h*0.46, w, w, h*0.92, bevel=0.008)
        self.box("granite_carved", x, y, z_base + 0.04, w + 0.04, w + 0.04, 0.08, bevel=0.006)
        self.box("granite_carved", x, y, z_base + h - 0.02, w + 0.055, w + 0.055, 0.06, bevel=0.008)

    def wrought_iron_rail(self, x0, y0, x1, y1, z_base, h=0.38):
        p0, p1 = Vector((x0, y0, z_base)), Vector((x1, y1, z_base))
        dv = p1 - p0
        length = dv.length
        if length < 0.12:
            return
        mid = (p0 + p1) * 0.5
        ang = math.atan2(dv.y, dv.x)
        dvec = dv.normalized()
        self.box("iron_forged", mid.x, mid.y, z_base + 0.05, length, 0.032, 0.024, rot=(0, 0, ang), bevel=0.002)
        self.box("iron_forged", mid.x, mid.y, z_base + h - 0.02, length, 0.044, 0.030, rot=(0, 0, ang), bevel=0.003)
        n_panels = max(2, int(round(length / 0.24)))
        for i in range(n_panels):
            t0 = i / n_panels
            t1 = (i + 1) / n_panels
            tm = 0.5 * (t0 + t1)
            cp = p0.lerp(p1, tm)
            pw = length / n_panels
            # Vertical picket + forged scrollwork S-ring inside each bay!
            vp = p0.lerp(p1, t0)
            if i > 0:
                self.tube("iron_forged", [(vp.x, vp.y, z_base + 0.05), (vp.x, vp.y, z_base + h - 0.02)], radius=0.008, segs=5)
            ring = [
                (cp.x + dvec.x * math.cos(2*math.pi*k/10)*pw*0.32,
                 cp.y + dvec.y * math.cos(2*math.pi*k/10)*pw*0.32,
                 z_base + h*0.52 + math.sin(2*math.pi*k/10)*h*0.30)
                for k in range(10)
            ]
            self.tube("iron_forged", ring, radius=0.0065, segs=4, closed=True)
            # Inner vertical curl
            self.tube("iron_forged", [(cp.x, cp.y, z_base + 0.06), (cp.x, cp.y, z_base + h - 0.03)], radius=0.006, segs=4)

    def wall_lantern(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir[0]*0.06, out_dir[1]*0.06
        self.box("iron_forged", x, y, z, 0.04, 0.03, 0.10, bevel=0.003)
        lx, ly = x + ox, y + oy
        self.cyl("lantern_glow", lx, ly, z - 0.02, 0.032, 0.040, 0.095, segs=6, smooth=False)
        self.cyl("iron_forged",  lx, ly, z + 0.04, 0.050, 0.012, 0.036, segs=6, smooth=False)
        self.cyl("brass_aged",   lx, ly, z - 0.08, 0.032, 0.010, 0.026, segs=6, smooth=False)

    def floor_lantern(self, x, y, z_base):
        self.box("brass_aged", x, y, z_base + 0.02, 0.14, 0.14, 0.04, bevel=0.004)
        self.cyl("lantern_glow", x, y, z_base + 0.13, 0.048, 0.056, 0.18, segs=6, smooth=False)
        for i in range(4):
            a = i*math.pi*0.5 + math.pi*0.25
            self.tube("brass_aged", [(x + math.cos(a)*0.064, y + math.sin(a)*0.064, z_base + 0.04),
                                     (x + math.cos(a)*0.068, y + math.sin(a)*0.068, z_base + 0.22)], radius=0.006, segs=4)
        self.cyl("brass_aged", x, y, z_base + 0.25, 0.082, 0.016, 0.065, segs=6, smooth=False)

    def ivy_leaf(self, cx, cy, cz, scale=0.040, rot=(0, 0, 0), mk="ivy_leaf"):
        b2 = bmesh.new()
        s = scale
        pts = [(0, -s*0.45, 0.004), (-s*0.56, -s*0.05, 0.007), (-s*0.34, s*0.45, 0.003),
               (0,  s*0.92, -0.008), ( s*0.34,  s*0.45, 0.003), ( s*0.56, -s*0.05, 0.007)]
        vt = [b2.verts.new(p) for p in pts]
        vb = [b2.verts.new((p[0], p[1], p[2] - 0.006)) for p in pts]
        b2.faces.new(vt); b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)):
            ni = (i + 1) % len(vt)
            b2.faces.new((vt[i], vb[i], vb[ni], vt[ni]))
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)

    def ivy_vine(self, pts, leaves_per_seg=7, leaf_scale=0.040, seed=11):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.008*(1.0 - 0.38*t), segs=5)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t) + Vector((rng.uniform(-0.032, 0.032), rng.uniform(-0.032, 0.032), rng.uniform(-0.025, 0.025)))
                self.ivy_leaf(*p, scale=leaf_scale*rng.uniform(0.75, 1.28),
                              rot=(rng.uniform(-0.7, 0.8), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28)))

    def potted_palm(self, cx, cy, z_base, scale=1.0, seed=21):
        """Ribbed granite planter urn with layered arching tropical palm fronds (ZERO spheres!)."""
        s = scale
        rng = random.Random(seed)
        prof = [(0.11*s, 0.0), (0.145*s, 0.09*s), (0.155*s, 0.19*s), (0.135*s, 0.25*s), (0.155*s, 0.29*s)]
        self.lathe("granite_carved", cx, cy, z_base, prof, segs=12, smooth=True)
        self.cyl("bark_dark", cx, cy, z_base + 0.26*s, 0.125*s, 0.125*s, 0.02, segs=10)
        # 10 arching pinnate palm fronds fanning outward in 2 tiers
        for tier, (n_f, elev, flen) in enumerate(((5, 0.72, 0.36*s), (6, 0.36, 0.44*s))):
            for i in range(n_f):
                yaw = (2.0 * math.pi * i / n_f) + tier * 0.52 + rng.uniform(-0.18, 0.18)
                ca, sa = math.cos(yaw), math.sin(yaw)
                pts = []
                for k in range(5):
                    t = k / 4.0
                    r_d = t * flen
                    z_d = 0.28*s + t * flen * elev - t*t * 0.20*s
                    pts.append((cx + ca*r_d, cy + sa*r_d, z_base + z_d))
                self.tube("palm_leaf", pts, radius=lambda t: 0.009*s*(1.0 - 0.55*t), segs=4)
                # Angled leaflet blades along each frond stem
                for k in (1, 2, 3, 4):
                    p = Vector(pts[k])
                    for sgn in (-1.0, 1.0):
                        lp = p + Vector((-sa*sgn*0.032*s, ca*sgn*0.032*s, -0.01*s))
                        self.ivy_leaf(*lp, scale=0.056*s*(1.12 - 0.16*k),
                                      rot=(0.45*sgn, 0.28, yaw + sgn*1.15), mk="palm_leaf")

    def sun_lounger(self, cx, cy, z_base, yaw=0.0):
        """Breakout 01: Sculpted reclined varnished-teak sun lounger with plump cream cushions!"""
        c, s = math.cos(yaw), math.sin(yaw)
        def loc(lx, ly, lz):
            return (cx + lx*c - ly*s, cy + lx*s + ly*c, z_base + lz)
        # 4 legs + side rails + wheels
        for sx in (-0.16, 0.16):
            self.box("teak_dark", *loc(sx,  0.00, 0.14), 0.034, 0.78, 0.042, rot=(0, 0, yaw), bevel=0.004)
            self.box("teak_dark", *loc(sx, -0.32, 0.075), 0.034, 0.034, 0.15, rot=(0, 0, yaw), bevel=0.003)
            self.box("teak_dark", *loc(sx,  0.30, 0.085), 0.034, 0.034, 0.13, rot=(0, 0, yaw), bevel=0.003)
            self.cyl("teak_dark", *loc(sx*1.15, 0.30, 0.058), 0.056, 0.056, 0.022, segs=10, rot=(0, math.pi*0.5, yaw))
        # Plump antique-cream cushion seat pad + reclined angled backrest pad (hinged seamlessly!)
        self.box("linen_cream", *loc(0, -0.09, 0.195), 0.34, 0.54, 0.055, rot=(0, 0, yaw), bevel=0.016, segs=2, smooth=True)
        self.box("teak_dark",   *loc(0,  0.29, 0.258), 0.32, 0.36, 0.032, rot=(0.56, 0, yaw), bevel=0.004)
        self.box("linen_cream", *loc(0,  0.27, 0.292), 0.34, 0.36, 0.055, rot=(0.56, 0, yaw), bevel=0.016, segs=2, smooth=True)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 VIP Bungalow Architecture (2x2 Tile Footprint!)
# ---------------------------------------------------------------------------
def build_bungalow_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1924)

    # =========================================================================
    # A. STONE TERRACE PLINTH (2x2: X, Y in [-1.96, +1.96], Z = 0..0.52)
    # Clean front-left corner stair cutout (X in [-1.96, -1.16], Y in [-1.96, -1.18])
    # leaves ALL 5 granite stairs 100% OPEN!
    # =========================================================================
    # Rear main slab (Y in [-1.18, +1.96])
    hb.box("granite_moss",   0.0,  0.39, 0.06, 3.92, 3.14, 0.12, bevel=0.014)
    hb.box("granite_plinth", 0.0,  0.39, 0.29, 3.84, 3.06, 0.38, bevel=0.014)
    hb.box("granite_carved", 0.0,  0.39, 0.50, 3.90, 3.12, 0.05, bevel=0.010)
    # Front-right wing (X in [-1.16, +1.96], Y in [-1.96, -1.18])
    hb.box("granite_moss",   0.40, -1.57, 0.06, 3.12, 0.78, 0.12, bevel=0.012)
    hb.box("granite_plinth", 0.40, -1.57, 0.29, 3.06, 0.74, 0.38, bevel=0.012)
    hb.box("granite_carved", 0.40, -1.57, 0.50, 3.10, 0.76, 0.05, bevel=0.008)

    # Staggered beveled ashlar blocks around exposed terrace walls
    def ashlar_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(3, int(round(length / 0.42)))
        bl = length / n
        for row in (0, 1):
            rz = 0.18 + row * 0.19
            for i in range(n):
                tm = (i + 0.5) / n
                bump = rng.uniform(-0.008, 0.014)
                mk = "granite_carved" if (i + row) % 3 == 0 else "granite_plinth"
                if axis == 'X':
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, rz, bl - 0.014, 0.072, 0.175, bevel=0.008)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), rz, 0.072, bl - 0.014, 0.175, bevel=0.008)

    ashlar_run(-1.12, -1.90,  1.90, -1.90, 'X', -1.0)
    ashlar_run(-1.90,  1.90,  1.90,  1.90, 'X', +1.0)
    ashlar_run(-1.90, -1.12, -1.90,  1.90, 'Y', -1.0)
    ashlar_run( 1.90, -1.90,  1.90,  1.90, 'Y', +1.0)

    # Open 5-Step Front-Left Granite Staircase (X in [-1.86, -1.16], Y = -1.96..-1.18, Z = 0 -> 0.52!)
    n_steps = 5
    sy0, sy1 = -1.96, -1.18
    dy_s = (sy1 - sy0) / n_steps
    dz_s = 0.52 / n_steps
    for s in range(n_steps):
        sy = sy0 + (s + 0.5) * dy_s
        sh = (s + 1) * dz_s
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth",
               -1.51, sy, sh * 0.5, 0.70, dy_s + 0.018, sh, bevel=0.007)
    # Sloped forged wrought-iron stair handrail descending outer left edge (-1.88) to Obelisk!
    hb.tube("iron_forged", [(-1.86, -1.18, 0.90), (-1.86, -1.92, 0.48)], radius=0.016, segs=6)
    for k_p in (0.15, 0.45, 0.75):
        py_p = -1.18 + k_p * (-1.92 + 1.18)
        pz_lo = 0.52 * (1.0 - k_p)
        pz_hi = 0.90 * (1.0 - k_p) + 0.48 * k_p
        hb.tube("iron_forged", [(-1.86, py_p, pz_lo), (-1.86, py_p, pz_hi)], radius=0.009, segs=5)

    # BREAKOUT 03: CARVED DARK BASALT GARDEN OBELISK WITH BRASS PYRAMIDION & OCCULT EYE PANELS!
    ox, oy = -1.88, -1.90
    hb.box("granite_plinth", ox, oy, 0.06, 0.28, 0.28, 0.12, bevel=0.008)
    hb.box("basalt_obelisk", ox, oy, 0.20, 0.22, 0.22, 0.18, bevel=0.008)
    # Tapered basalt shaft
    bm_ob = bmesh.new()
    vb = [bm_ob.verts.new((ox + sx*0.095, oy + sy*0.095, 0.29)) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    vt = [bm_ob.verts.new((ox + sx*0.062, oy + sy*0.062, 0.78)) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    bm_ob.faces.new(tuple(reversed(vb)))
    for i in range(4):
        ni = (i + 1) % 4
        bm_ob.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
    vp = bm_ob.verts.new((ox, oy, 0.94))
    bmesh.ops.recalc_face_normals(bm_ob, faces=bm_ob.faces[:])
    hb._add(bm_ob, "basalt_obelisk", smooth=False)
    # Gleaming tarnished-brass pyramidion cap crowning obelisk!
    bm_py = bmesh.new()
    vb_p = [bm_py.verts.new((ox + sx*0.064, oy + sy*0.064, 0.78)) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    vp_p = bm_py.verts.new((ox, oy, 0.95))
    bm_py.faces.new(tuple(reversed(vb_p)))
    for i in range(4):
        bm_py.faces.new((vb_p[i], vb_p[(i+1)%4], vp_p))
    bmesh.ops.recalc_face_normals(bm_py, faces=bm_py.faces[:])
    hb._add(bm_py, "brass_aged", smooth=False)
    # Embossed brass occult Eye medallion + vertical rune trim on front/left faces of obelisk!
    for zb_o in (0.31, 0.77):
        s_o = 0.195 if zb_o < 0.5 else 0.136
        hb.box("brass_aged", ox, oy, zb_o, s_o, s_o, 0.022, bevel=0.003)
    for rot_o in (0.0, -math.pi*0.5):
        c, sn = math.cos(rot_o), math.sin(rot_o)
        hb.box("brass_aged", ox + 0.080*sn, oy - 0.080*c, 0.54, 0.085, 0.012, 0.18, rot=(0, 0, rot_o), bevel=0.002)
        hb.box("basalt_obelisk", ox + 0.083*sn, oy - 0.083*c, 0.54, 0.070, 0.012, 0.155, rot=(0, 0, rot_o), bevel=0.002)
        hb.sphere("brass_aged", ox + 0.090*sn, oy - 0.090*c, 0.54, 0.024, sx=1.25, sy=0.42, sz=0.72, segs=8, rings=6, rot=(0, 0, rot_o))
        hb.sphere("void_dark",  ox + 0.097*sn, oy - 0.097*c, 0.54, 0.011, sy=0.55, segs=8, rings=5, rot=(0, 0, rot_o))

    # Rich Varnished-Teak Planked Sun Deck across terrace top (Z = 0.525, skipping stair cutout!)
    for iy_p in range(20):
        py_d = -1.84 + iy_p * 0.19
        if py_d < -1.16:
            # Front-right wing only
            hb.box("teak_deck", 0.40, py_d, 0.530, 3.02, 0.172, 0.022, bevel=0.004)
        else:
            hb.box("teak_deck", 0.00, py_d, 0.530, 3.74, 0.172, 0.022, bevel=0.004)

    # Carved Granite Railing Piers & Forged Wrought-Iron Scrollwork Balustrades wrapping Sun Deck!
    rz_t = 0.52
    pier_pts = [
        (-1.14, -1.86), (0.0, -1.86), (1.02, -1.86), (1.86, -1.86),
        (1.86, -0.56), (1.86, 0.68), (1.86, 1.86),
        (0.62, 1.86), (-0.62, 1.86), (-1.86, 1.86),
        (-1.86, 0.68), (-1.86, -0.44), (-1.86, -1.16),
    ]
    for (px_r, py_r) in pier_pts:
        hb.stone_pier(px_r, py_r, rz_t, w=0.22, h=0.45)
    for (x0, y0), (x1, y1) in (
        ((-1.14, -1.86), (0.0, -1.86)), ((0.0, -1.86), (1.02, -1.86)), ((1.02, -1.86), (1.86, -1.86)),
        ((1.86, -1.86), (1.86, -0.56)), ((1.86, -0.56), (1.86, 0.68)), ((1.86, 0.68), (1.86, 1.86)),
        ((1.86, 1.86), (0.62, 1.86)), ((0.62, 1.86), (-0.62, 1.86)), ((-0.62, 1.86), (-1.86, 1.86)),
        ((-1.86, 1.86), (-1.86, 0.68)), ((-1.86, 0.68), (-1.86, -0.44)), ((-1.86, -0.44), (-1.86, -1.16)),
    ):
        hb.wrought_iron_rail(x0, y0, x1, y1, rz_t, h=0.39)

    # =========================================================================
    # B. MEDITERRANEAN STUCCO VILLA, OPEN FRENCH DOORS & LIT LOUNGE (Z = 0.54..1.72)
    # =========================================================================
    vx0, vx1 = -1.36, 1.56  # width = 2.92, center X = +0.10
    vy0, vy1 = -0.42, 1.52  # depth = 1.94, center Y = +0.55
    vcx, vcy = 0.5*(vx0+vx1), 0.5*(vy0+vy1)
    # Build walls around wide OPEN central lounge doorway (X in [-0.42, +0.62], Z = 0.54..1.48)!
    hb.box("stucco_villa", -0.89, vy0 + 0.11, 1.12, 0.94, 0.22, 1.18, bevel=0.012)  # front-left wall
    hb.box("stucco_villa",  1.09, vy0 + 0.11, 1.12, 0.94, 0.22, 1.18, bevel=0.012)  # front-right wall
    hb.box("stucco_villa",  0.10, vy0 + 0.11, 1.60, 1.10, 0.22, 0.24, bevel=0.010)  # front doorway header
    hb.box("stucco_villa", vx0 + 0.11, vcy, 1.12, 0.22, 1.94, 1.18, bevel=0.012)    # left wall
    hb.box("stucco_villa", vx1 - 0.11, vcy, 1.12, 0.22, 1.94, 1.18, bevel=0.012)    # right wall
    hb.box("stucco_villa", vcx, vy1 - 0.11, 1.12, 2.92, 0.22, 1.18, bevel=0.012)    # rear wall
    # Granite lower base band (split clear of open French doorway!) & corner quoins
    hb.box("granite_plinth", -0.92, vy0 + 0.11, 0.60, 0.94, 0.24, 0.14, bevel=0.008)
    hb.box("granite_plinth",  1.10, vy0 + 0.11, 0.60, 0.96, 0.24, 0.14, bevel=0.008)
    hb.box("granite_plinth", vx0 + 0.11, vcy, 0.60, 0.24, 2.00, 0.14, bevel=0.008)
    hb.box("granite_plinth", vx1 - 0.11, vcy, 0.60, 0.24, 2.00, 0.14, bevel=0.008)
    for xq in (vx0, vx1):
        for yq in (vy0, vy1):
            for rq in range(4):
                hb.box("granite_carved", xq + (-0.06 if xq > 0 else 0.06), yq + (-0.06 if yq > 0 else 0.06),
                       0.76 + rq*0.22, 0.16, 0.16, 0.19, bevel=0.006)

    # Cozy Warmly Lit Interior Lounge visible right through the wide OPEN French doors!
    hb.box("stucco_villa",  0.10, 0.92, 1.08, 2.68, 0.08, 1.12, bevel=0.006)
    hb.box("teak_dark",     0.10, 0.24, 0.542, 2.60, 1.38, 0.02, bevel=0.002)
    hb.box("rug_wine",      0.10, 0.22, 0.556, 1.10, 0.92, 0.014, bevel=0.004)
    # Interior Sofa + Cushions + Low Teak Coffee Table + Warm Sconce Lamp!
    hb.box("teak_dark",     0.10, 0.62, 0.68, 0.88, 0.34, 0.22, bevel=0.010)
    hb.box("linen_cream",   0.10, 0.59, 0.78, 0.82, 0.28, 0.10, bevel=0.018, segs=2, smooth=True)
    hb.box("linen_cream",   0.10, 0.73, 0.92, 0.82, 0.10, 0.24, bevel=0.016, segs=2, smooth=True)
    hb.box("teak_dark",     0.10, 0.16, 0.66, 0.44, 0.26, 0.12, bevel=0.008)
    hb.cyl("lantern_glow",  0.10, 0.22, 0.77, 0.040, 0.048, 0.10, segs=8)
    hb.wall_lantern(0.10, 0.86, 1.24, out_dir=(0, -1))

    # Wide Swung-Open Double Varnished-Teak French Doors flanking central opening!
    for sgn, x_hinge, ang_d in ((-1.0, -0.44, 1.08), (1.0, 0.64, -1.08)):
        c, s = math.cos(ang_d), math.sin(ang_d)
        dw = 0.46
        px_d = x_hinge + sgn * dw * 0.5 * c
        py_d = vy0 - 0.02 - dw * 0.5 * abs(s)
        hb.box("teak_dark",   px_d, py_d, 1.00, dw, 0.042, 0.92, rot=(0, 0, ang_d), bevel=0.004)
        hb.box("window_warm", px_d, py_d, 1.06, dw*0.72, 0.048, 0.62, rot=(0, 0, ang_d), bevel=0.0)
        hb.box("teak_dark",   px_d, py_d, 1.06, dw*0.74, 0.056, 0.022, rot=(0, 0, ang_d), bevel=0.002)
        hb.box("teak_dark",   px_d, py_d, 1.06, 0.022, 0.056, 0.62, rot=(0, 0, ang_d), bevel=0.002)

    # Flanking Glazed Windows/Doors (glass pushed proudly OUTSIDE dark teak frame -> warm visible light!)
    hb.box("teak_dark",   1.10, vy0 - 0.015, 1.02, 0.52, 0.048, 0.94, bevel=0.005)
    hb.box("window_warm", 1.10, vy0 - 0.036, 1.08, 0.40, 0.018, 0.66, bevel=0.0)
    hb.box("teak_dark",   1.10, vy0 - 0.046, 1.08, 0.022, 0.018, 0.66, bevel=0.002)
    hb.box("teak_dark",   1.10, vy0 - 0.046, 1.08, 0.42, 0.018, 0.022, bevel=0.002)
    # Left wall wide warm window + left glazed door
    hb.box("teak_dark",   vx0 - 0.015, 0.84, 1.14, 0.048, 0.68, 0.56, bevel=0.005)
    hb.box("window_warm", vx0 - 0.036, 0.84, 1.14, 0.018, 0.56, 0.44, bevel=0.0)
    hb.box("teak_dark",   vx0 - 0.046, 0.84, 1.14, 0.018, 0.022, 0.44, bevel=0.002)
    hb.box("teak_dark",   vx0 - 0.046, 0.84, 1.14, 0.018, 0.56, 0.022, bevel=0.002)
    hb.box("teak_dark",   vx0 - 0.015, -0.02, 1.02, 0.048, 0.52, 0.94, bevel=0.005)
    hb.box("window_warm", vx0 - 0.036, -0.02, 1.08, 0.018, 0.40, 0.66, bevel=0.0)
    hb.box("teak_dark",   vx0 - 0.046, -0.02, 1.08, 0.018, 0.022, 0.66, bevel=0.002)
    hb.box("teak_dark",   vx0 - 0.046, -0.02, 1.08, 0.018, 0.40, 0.022, bevel=0.002)

    # Twin Warm Wall Carriage Lanterns + Standing Brass Deck Floor Lantern!
    hb.wall_lantern(-0.68, vy0 - 0.01, 1.24, out_dir=(0, -1))
    hb.wall_lantern( 0.84, vy0 - 0.01, 1.24, out_dir=(0, -1))
    hb.floor_lantern(-0.88, -0.64, 0.54)

    # Lush 3D Botanical Climbing Ivy on Villa Corners
    hb.ivy_vine([(-1.38, -0.40, 0.58), (-1.40, -0.36, 1.12), (-1.38, -0.18, 1.56)], leaves_per_seg=8, seed=31)
    hb.ivy_vine([( 1.58, -0.38, 0.62), ( 1.60, -0.22, 1.22), ( 1.58,  0.12, 1.58)], leaves_per_seg=8, seed=32)

    # =========================================================================
    # C. BREAKOUT 01: SUN DECK LOUNGERS, SIDE TABLE & 4 POTTED COASTAL PALMS!
    # =========================================================================
    hb.sun_lounger(-0.18, -1.16, 0.54, yaw=0.0)
    hb.sun_lounger( 0.64, -1.16, 0.54, yaw=0.0)
    # Teak side table with warm amber candle lantern between loungers
    hb.box("teak_dark", 0.23, -1.14, 0.72, 0.28, 0.28, 0.03, bevel=0.004)
    for sx_t in (-0.11, 0.11):
        for sy_t in (-0.11, 0.11):
            hb.box("teak_dark", 0.23 + sx_t, -1.14 + sy_t, 0.63, 0.028, 0.028, 0.18, bevel=0.002)
    hb.cyl("lantern_glow", 0.23, -1.14, 0.785, 0.032, 0.036, 0.085, segs=8)
    hb.cyl("brass_aged",   0.23, -1.14, 0.742, 0.044, 0.044, 0.018, segs=8)
    # 4 Potted Layered-Frond Coastal Palms (ZERO spheres!)
    hb.potted_palm(-1.58, -0.78, 0.54, scale=0.88, seed=41)
    hb.potted_palm(-1.58,  0.34, 0.54, scale=0.92, seed=42)
    hb.potted_palm( 1.56, -0.74, 0.54, scale=0.95, seed=43)
    hb.potted_palm( 1.56, -1.52, 0.54, scale=0.85, seed=44)

    # =========================================================================
    # D. BREAKOUT 02: MULTI-TIER GOLDEN THATCH & TERRACOTTA RIDGE ROOF!
    # =========================================================================
    # Main pitched roof (ridge along X-axis at Y = 0.55, Z = 2.94)
    rx0, rx1 = -1.66, 1.86
    rcx = 0.5*(rx0 + rx1)
    rw_x = rx1 - rx0
    ry_c = 0.55
    r_hd = 1.24
    z_eave, z_ridge = 1.62, 2.94
    # Solid dark gable ends under main thatch roof
    hb.tri_prism("stucco_villa", (ry_c - r_hd + 0.24, z_eave), (ry_c + r_hd - 0.24, z_eave), (ry_c, z_ridge - 0.10), depth=2.92, center=rcx, axis='X')
    hb.box("teak_dark", rcx, ry_c, z_eave + 0.02, 3.04, 2.02, 0.08, bevel=0.006)
    # 6 stepped overlapping beveled golden thatch courses on front & back main slopes!
    n_tiers = 6
    for sy_s in (-1.0, 1.0):
        pitch_t = -sy_s * math.atan2(z_ridge - z_eave, r_hd)  # POSITIVE +X rot lifts +Y on front (-Y) slope!
        for tier in range(n_tiers):
            t0 = tier / n_tiers
            t1 = (tier + 1) / n_tiers
            tm = 0.5 * (t0 + t1)
            cy_t = ry_c + sy_s * r_hd * (1.0 - tm)
            cz_t = z_eave + (z_ridge - z_eave) * tm + 0.04 + (tier * 0.006)
            mk_t = "thatch_gold" if tier % 2 == 0 else "thatch_dark"
            # Thick stepped thatch bundle flushing cleanly down the slope!
            hb.box(mk_t, rcx, cy_t, cz_t, rw_x + 0.06, (r_hd / n_tiers) * 1.92, 0.095, rot=(pitch_t, 0, 0), bevel=0.024, segs=1, smooth=False)
        # Directional straw rib bundles nestled along main slopes for lush raking texture!
        n_ribs = 20
        for ir in range(n_ribs):
            rx_b = rx0 + 0.08 + ir * ((rw_x - 0.16) / (n_ribs - 1))
            if sy_s < 0 and -0.68 <= rx_b <= 0.88:
                continue  # clear projecting front gable!
            p0 = (rx_b, ry_c + sy_s * r_hd, z_eave + 0.04)
            p1 = (rx_b, ry_c, z_ridge + 0.04)
            hb.tube("thatch_gold" if ir % 2 == 0 else "thatch_dark", [p0, p1], radius=0.020, segs=5)
    # Aged Mediterranean terracotta half-round barrel ridge cap along main ridge!
    for irg in range(14):
        gx_r = rx0 + 0.14 + irg * ((rw_x - 0.28) / 13.0)
        hb.cyl("terracotta_ridge", gx_r, ry_c, z_ridge + 0.10, 0.068, 0.062, 0.28, segs=8, rot=(0, math.pi*0.5, 0))

    # Intersecting Projecting Front Gable Porch Roof (centered X = +0.10, Y = -0.94..+0.55)
    gx_c = 0.10
    g_hw = 0.90
    gy_f, gy_b = -0.92, 0.56
    gz_e, gz_r = 1.66, 2.66
    # Dark teak lattice gable truss + subtle occult verdigris-brass keystone!
    hb.tri_prism("teak_dark", (-g_hw + 0.14, gz_e + 0.02), (g_hw - 0.14, gz_e + 0.02), (0.0, gz_r - 0.08), depth=0.14, center=gy_f + 0.16, axis='Y')
    # Crossed teak diagonal lattice bars
    for i_l in range(-3, 4):
        lx_l = gx_c + i_l * 0.16
        h_l = (gz_r - gz_e - 0.14) * max(0.05, 1.0 - abs(i_l*0.16)/(g_hw - 0.16))
        hb.box("teak_deck", lx_l, gy_f + 0.075, gz_e + 0.08 + h_l*0.46, 0.024, 0.024, h_l*0.92, rot=(0, 0.55, 0), bevel=0.002)
        hb.box("teak_deck", lx_l, gy_f + 0.075, gz_e + 0.08 + h_l*0.46, 0.024, 0.024, h_l*0.92, rot=(0, -0.55, 0), bevel=0.002)
    # Subtle verdigris-brass occult Eye keystone below gable lattice
    hb.box("verdigris_copper", gx_c, gy_f + 0.06, gz_e + 0.04, 0.16, 0.05, 0.14, bevel=0.005)
    hb.sphere("brass_aged", gx_c, gy_f + 0.028, gz_e + 0.04, 0.028, sx=1.35, sy=0.45, sz=0.72, segs=8, rings=6)
    hb.sphere("void_dark",  gx_c, gy_f + 0.018, gz_e + 0.04, 0.012, sy=0.5, segs=8, rings=5)
    # Stepped golden thatch courses along both left/right porch gable slopes
    for sx_g in (-1.0, 1.0):
        for tier in range(5):
            t0 = tier / 5.0
            t1 = (tier + 1) / 5.0
            tm = 0.5 * (t0 + t1)
            cx_g = gx_c + sx_g * g_hw * (1.0 - tm)
            cz_g = gz_e + (gz_r - gz_e) * tm + 0.04 + (tier * 0.005)
            ang_g = sx_g * math.atan2(gz_r - gz_e, g_hw)
            hb.box("thatch_gold" if tier % 2 == 0 else "thatch_dark",
                   cx_g, 0.5*(gy_f+gy_b), cz_g, (g_hw / 5.0)*1.50, (gy_b - gy_f) + 0.08, 0.09, rot=(0, ang_g, 0), bevel=0.022)
        # Bargeboard timber trim along front edge of porch gable
        slen_g = math.hypot(g_hw, gz_r - gz_e)
        hb.box("teak_dark", gx_c + sx_g*g_hw*0.5, gy_f - 0.02, 0.5*(gz_e+gz_r) + 0.02,
               slen_g + 0.08, 0.06, 0.11, rot=(0, sx_g*math.atan2(gz_r - gz_e, g_hw), 0), bevel=0.005)
    # Terracotta ridge tiles crowning projecting front porch gable!
    for irp in range(6):
        yp_r = gy_f + 0.12 + irp * ((gy_b - gy_f - 0.18) / 5.0)
        hb.cyl("terracotta_ridge", gx_c, yp_r, gz_r + 0.09, 0.062, 0.058, 0.28, segs=8, rot=(math.pi*0.5, 0, 0))

    mesh = bpy.data.meshes.new("Bungalow_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Bungalow_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_bungalow(obj, mats, tex_size=2048):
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
    print(f"Bungalow UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("BungalowBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("BungalowBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
        ao_n.inputs['Distance'].default_value = 0.95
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

    p_albedo = save_clean_webp(albedo_out, "bungalow-albedo.webp",   quality=92)
    p_normal = save_clean_webp(norm_out,   "bungalow-normal.webp",   quality=96)
    p_spec   = save_clean_webp(spec_out,   "bungalow-spec.webp",     quality=88)
    p_emiss  = save_clean_webp(em_out,     "bungalow-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    baked_mat = bpy.data.materials.new("Bungalow_Baked_PBR")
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

    add_l("Studio_Sun",  'SUN',  3.5, (1.00, 0.93, 0.82), (6.5, -7.5, 8.5), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 240.0, (0.70, 0.82, 0.95), (-6.8, -4.2, 5.5), (60, 0, -64), size=6.0)
    add_l("Studio_Rim",  'AREA', 190.0, (1.00, 0.84, 0.64), (2.8, 6.5, 4.8),  (118, 0, 15), size=5.0)
    world = bpy.data.worlds.new("MoodyCoastalStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1.0)
        bg.inputs[1].default_value = 0.68

    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cam_data = bpy.data.cameras.new("BungalowCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 5.50
    cam_obj = bpy.data.objects.new("BungalowCam", cam_data)
    col.objects.link(cam_obj)
    icon_center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.46))
    cam_pos = icon_center + Vector((-6.0, -7.2, 5.0)).normalized() * 12.0
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (icon_center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    render_ov = {"scene": scene}
    if win:
        render_ov["window"] = win

    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    icon_path = os.path.join(ICONS_DIR, "icon-bungalow.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.type = 'PERSP'
    cam_data.lens = 38.0
    cam_obj.location = Vector((-4.85, -5.65, 3.85))
    cam_obj.rotation_euler = (Vector((0.0, 0.08, 1.32)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "bungalow_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 42.0
    cam_obj.location = Vector((-0.85, -3.55, 1.95))
    cam_obj.rotation_euler = (Vector((0.18, -0.82, 0.85)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "bungalow_deck_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 46.0
    cam_obj.location = Vector((-2.15, -3.15, 2.85))
    cam_obj.rotation_euler = (Vector((0.10, -0.35, 2.15)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "bungalow_thatch_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 48.0
    cam_obj.location = Vector((-3.15, -3.35, 1.10))
    cam_obj.rotation_euler = (Vector((-1.72, -1.72, 0.52)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "bungalow_obelisk_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "bungalow.blend")
    glb_path   = os.path.join(BLENDER_DIR, "bungalow.glb")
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
            "name": "bungalow_baked_hero", "id": "bungalow_baked_hero", "uniqueId": 4901,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.74, 0.72, 0.70],
            "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 0.88, 0.72],
            "specularPower": 36,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("bungalow-albedo.webp",   level=1.0),
            "bumpTexture":     tex_slot("bungalow-normal.webp",   level=0.90),
            "specularTexture": tex_slot("bungalow-spec.webp",     level=1.0),
            "emissiveTexture": tex_slot("bungalow-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "bungalow_hero_baked", "id": "bungalow_hero_baked", "uniqueId": 4902, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "bungalow_baked_hero", "materialUniqueId": 4901,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "bungalow.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO BUNGALOW v2 (1:1 Concept) -> bungalow.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_bungalow_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "bungalow")
    bake_and_export_bungalow(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
