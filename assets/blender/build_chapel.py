"""Hero Sanctuary Chapel (chapel, 2x2 tiles) — Exact 1:1 Match to assets/concepts/chapel-spec.png!

Built strictly per .agents/rules/3d_art_pipeline.md:
- High weathered sandy-granite stylobate terrace with staggered beveled ashlar blocks, stone parapet curb,
  4 corner plinth bollards, wide front 5-step staircase flanked by cheek walls, and flagstone courtyard
- Cruciform Greek-Cycladic weathered antique-whitewash sanctuary body (nave + left/right projecting transepts)
  with exposed ashlar quoins, dark mossy seams, peeling lime plaster texture, and trailing 3D botanical ivy
- Aged Cobalt-Blue ribbed barrel-tile pitched roofs on portico & transepts
- Breakout 01 (Front Portico & Pediment):
  * 4 classical fluted columns with plinths, torus bases, and capitals
  * Deep recessed triangular pediment with HERO carved All-Seeing Eye (upper/lower almond eyelids, raised
    eyeball, brass iris, dark pupil) flanked by swirling waves/tentacles and sun rays
  * Recessed arched dark varnished-teak double sanctuary doors with forged bronze hinges, rivets & knockers
  * Twin wrought-iron & brass Victorian wall lanterns glowing warm amber
- Breakout 02 (Rear Apse & Hidden Crypt Access):
  * Semicircular rear apse with 3 narrow arched glowing stained-glass windows & ribbed cobalt half-dome
  * Sunken rear-left granite crypt stair alcove with heavy rusted forged-iron barred crypt grate,
    riveted iron cellar trapdoor hatch, and deeply chiseled Masonic/eldritch stone masonry glyphs
- Breakout 03 (Dome Finial, Belfry & Masonry):
  * Octagonal whitewashed drum with 8 corner pilasters & warm arched clerestory windows
  * Smooth-shaded 16-seg aged cobalt-blue dome with 8 curved tarnished-brass ribs & brass collar
  * Gilded tarnished-brass astrolabe/armillary All-Seeing Eye spire finial (NO ordinary cross!)
  * Freestanding whitewashed stone bell-gable belfry on right roof parapet with oxidized verdigris bronze bell
- Layered organic dark Mediterranean cypress trees flanking courtyard
- 2K Cycles procedural PBR bake (chapel-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Dark Weathered Coastal Cycladic!)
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

    # 1. Weathered Antique Lime Whitewash Plaster (warm aged ivory with salt stains, peeling stone patches & damp base!)
    m, nt, nodes, links, bsdf, tc = make_base("weathered_whitewash")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 3.0, detail=10.0, rough=0.70, dist=0.28)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.74)
    vor = nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 9.0
    links.new(tc.outputs['Object'], vor.inputs['Vector'])
    mix_w = nodes.new('ShaderNodeMix')
    mix_w.data_type = 'FLOAT'
    mix_w.inputs['Factor'].default_value = 0.34
    links.new(n1.outputs['Fac'], mix_w.inputs['A'])
    links.new(n2.outputs['Fac'], mix_w.inputs['B'])
    ramp_w = add_ramp(nodes, links, mix_w.outputs['Result'], [
        (0.22, (0.20, 0.18, 0.14)),   # weathered damp plaster patch / exposed stone
        (0.48, (0.44, 0.41, 0.34)),   # aged antique lime wash
        (0.76, (0.58, 0.54, 0.46)),   # sunlit worn cream plaster (NEVER pure harsh white!)
        (0.92, (0.64, 0.60, 0.52)),
    ])
    # Damp mossy darkening near courtyard plinth (Z < 0.72)
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    damp_mr = nodes.new('ShaderNodeMapRange')
    damp_mr.clamp = True
    damp_mr.inputs['From Min'].default_value = 0.36
    damp_mr.inputs['From Max'].default_value = 0.85
    damp_mr.inputs['To Min'].default_value = 0.48
    damp_mr.inputs['To Max'].default_value = 0.0
    links.new(sep.outputs['Z'], damp_mr.inputs['Value'])
    mix_damp = nodes.new('ShaderNodeMix')
    mix_damp.data_type = 'RGBA'
    mix_damp.inputs['B'].default_value = (0.10, 0.12, 0.08, 1.0)
    links.new(damp_mr.outputs['Result'], mix_damp.inputs['Factor'])
    links.new(ramp_w.outputs['Color'], mix_damp.inputs['A'])
    links.new(mix_damp.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.84
    bmix = nodes.new('ShaderNodeMath')
    bmix.operation = 'MULTIPLY_ADD'
    bmix.inputs[1].default_value = 0.78
    links.new(mix_w.outputs['Result'], bmix.inputs[0])
    links.new(vor.outputs['Distance'], bmix.inputs[2])
    add_bump(nodes, links, bmix.outputs['Value'], bsdf, strength=0.44, dist=0.018)

    # 2. Warm Sandy-Gray Weathered Granite Plinth, Steps, Columns & Carved Reliefs (matches pier-spec!)
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.13, 0.12, 0.095), (0.29, 0.26, 0.20), (0.43, 0.39, 0.31), True,  0.56),
        ("granite_carved", (0.17, 0.16, 0.13),  (0.35, 0.32, 0.26), (0.50, 0.46, 0.38), False, 0.40),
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
            sep_z = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep_z.inputs['Vector'])
            mr_m = nodes.new('ShaderNodeMapRange')
            mr_m.clamp = True
            mr_m.inputs['From Min'].default_value = 0.02
            mr_m.inputs['From Max'].default_value = 0.28
            mr_m.inputs['To Min'].default_value = 0.72
            mr_m.inputs['To Max'].default_value = 0.0
            links.new(sep_z.outputs['Z'], mr_m.inputs['Value'])
            wm = nodes.new('ShaderNodeMix')
            wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.045, 0.068, 0.038, 1.0)
            links.new(mr_m.outputs['Result'], wm.inputs['Factor'])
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

    # 3. Aged Weathered Cobalt-Blue Dome & Barrel Roof Tile (rich moody slate-cobalt, NOT neon blue!)
    for cname, c0, c1, c2, met, r_lo, r_hi in (
        ("cobalt_dome", (0.032, 0.068, 0.145), (0.075, 0.155, 0.300), (0.145, 0.245, 0.415), 0.18, 0.42, 0.74),
        ("cobalt_tile", (0.040, 0.078, 0.155), (0.088, 0.165, 0.305), (0.165, 0.255, 0.400), 0.10, 0.56, 0.82),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=9.0, rough=0.68, dist=0.28)
        n2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.36
        links.new(n1.outputs['Fac'], mf.inputs['A'])
        links.new(n2.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [
            (0.22, c0), (0.54, c1), (0.82, c2), (0.94, (0.24, 0.29, 0.33))  # subtle salt-weathered stone highlight
        ])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, mf.outputs['Result'], [(0.2, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=0.42, dist=0.014)

    # 4. Varnished Dark Teak Sanctuary Doors
    m, nt, nodes, links, bsdf, tc = make_base("varnished_teak")
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (10.0, 6.0, 2.0)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ng = add_noise(nodes, links, mp.outputs['Vector'], 4.2, detail=10.0, rough=0.65, dist=0.85)
    rt = add_ramp(nodes, links, ng.outputs['Fac'], [
        (0.22, (0.055, 0.026, 0.012)), (0.55, (0.125, 0.062, 0.028)), (0.84, (0.205, 0.110, 0.050))
    ])
    links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=0.34, dist=0.012)

    # 5. Tarnished Aged Brass (dome ribs, astrolabe Eye spire, door knockers, iris ring), Verdigris Bell, Forged Iron
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("brass_aged", [(0.24, (0.22, 0.15, 0.05)), (0.56, (0.52, 0.37, 0.13)), (0.84, (0.72, 0.54, 0.20))], 0.88, 0.20, 0.42, 0.20),
        ("verdigris_bell", [(0.22, (0.06, 0.13, 0.10)), (0.50, (0.13, 0.29, 0.24)), (0.78, (0.24, 0.42, 0.34)), (0.92, (0.30, 0.22, 0.12))], 0.68, 0.34, 0.64, 0.36),
        ("iron_forged", [(0.26, (0.032, 0.035, 0.040)), (0.58, (0.052, 0.055, 0.062)), (0.80, (0.17, 0.078, 0.038))], 0.78, 0.36, 0.64, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 10.0, detail=9.0, rough=0.70, dist=0.22)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.8, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 6. Botanical Dark Cypress & Coastal Ivy + Dark Carved Recess / Sclera / Void
    for fname, c0, c1, c2, rough in (
        ("cypress_foliage", (0.024, 0.058, 0.024), (0.052, 0.115, 0.044), (0.095, 0.175, 0.065), 0.78),
        ("ivy_leaf",        (0.040, 0.092, 0.030), (0.088, 0.175, 0.052), (0.155, 0.265, 0.078), 0.54),
        ("bark_dark",       (0.045, 0.032, 0.022), (0.095, 0.068, 0.045), (0.155, 0.110, 0.072), 0.88),
        ("carved_recess",   (0.042, 0.040, 0.034), (0.078, 0.072, 0.060), (0.115, 0.105, 0.088), 0.92),
        ("eye_sclera",      (0.32,  0.30,  0.24),  (0.46,  0.43,  0.35),  (0.56,  0.52,  0.43),  0.62),
        ("crypt_void",      (0.008, 0.010, 0.014), (0.016, 0.020, 0.024), (0.025, 0.028, 0.034), 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.36, dist=0.010)

    # 7. Warm Glowing Amber Wall Lanterns & Stained-Glass Clerestory/Apse Windows
    for ename, base_c, em_c, em_s in (
        ("window_warm",  (0.68, 0.44, 0.16), (0.90, 0.56, 0.20), 2.1),
        ("stained_amber",(0.48, 0.30, 0.14), (0.68, 0.42, 0.16), 1.4),
        ("lantern_glow", (0.96, 0.74, 0.28), (1.00, 0.76, 0.30), 3.8),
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
        """Clean triangular prism extruded along axis ('Y' or 'X') for crisp classical pediments/gables."""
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
        """Pinch-free parallel-transport swept circular tube along 3D points."""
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

    def ivy_vine(self, pts, leaves_per_seg=8, leaf_scale=0.064, seed=42):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.015 * (1.0 - 0.42 * t), segs=5, smooth=True)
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

    def cypress_tree(self, cx, cy, z0, height=1.75, radius=0.25, seed=7):
        """Sculpted layered dark Mediterranean cypress spire (organic tufted silhouette, NOT a smooth cone!)."""
        rng = random.Random(seed)
        self.cyl("bark_dark", cx, cy, z0 + height * 0.16, radius * 0.28, radius * 0.16, height * 0.34, segs=8)
        n_tiers = 11
        for i in range(n_tiers):
            t = i / (n_tiers - 1)
            z = z0 + height * (0.18 + 0.78 * t)
            # Flame-shaped cypress envelope: swells around t=0.28, tapers to windswept spire tip
            env = math.sin(math.pow(t, 0.72) * math.pi * 0.92) + 0.15 * (1.0 - t)
            tier_r = radius * max(0.16, env)
            n_tufts = 5 if t < 0.72 else 3
            for k in range(n_tufts):
                ang = (2.0 * math.pi * k / n_tufts) + i * 0.75 + rng.uniform(-0.22, 0.22)
                off_r = tier_r * rng.uniform(0.24, 0.56) * (1.0 - t * 0.55)
                tx = cx + math.cos(ang) * off_r + (0.04 * t**2)
                ty = cy + math.sin(ang) * off_r
                tuft_s = tier_r * rng.uniform(0.55, 0.78)
                self.sphere("cypress_foliage", tx, ty, z + rng.uniform(-0.03, 0.04),
                            tuft_s, sx=0.88, sy=0.88, sz=1.55, segs=8, rings=6,
                            rot=(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), ang), smooth=True)
        # Crown tip tuft
        self.sphere("cypress_foliage", cx + 0.04, cy, z0 + height * 0.97, radius * 0.24, sx=0.65, sy=0.65, sz=1.85, segs=8, rings=6, smooth=True)

    def ribbed_pitched_roof(self, cx, cy, hw, hd, z_base, z_top, axis='Y', n_ribs=9):
        """Weathered aged cobalt-blue pitched barrel-tile roof with stone gable coping & ridge cap."""
        if axis == 'Y':
            # Ridge runs along Y (front-back); slopes drop left (-X) and right (+X)
            slope_len = math.hypot(hw, z_top - z_base)
            pitch = math.atan2(z_top - z_base, hw)
            for sx in (-1.0, 1.0):
                self.box("cobalt_tile", cx + sx * hw * 0.5, cy, 0.5 * (z_base + z_top),
                         slope_len + 0.06, hd * 2.02, 0.065, rot=(0, sx * pitch, 0), bevel=0.008)
                # 3D Barrel-tile ribs running down each slope
                for i in range(n_ribs):
                    ry = cy - hd + 0.06 + i * ((2 * hd - 0.12) / max(1, n_ribs - 1))
                    p_top = (cx + sx * 0.04, ry, z_top + 0.035)
                    p_bot = (cx + sx * (hw + 0.02), ry, z_base + 0.025)
                    self.tube("cobalt_tile", [p_top, p_bot], radius=0.030, segs=6)
            # Heavy ridge tile cap
            self.tube("granite_carved", [(cx, cy - hd - 0.03, z_top + 0.045), (cx, cy + hd + 0.03, z_top + 0.045)], radius=0.046, segs=8)
        else:
            # Ridge runs along X (left-right); slopes drop front (-Y) and back (+Y)
            slope_len = math.hypot(hd, z_top - z_base)
            pitch = math.atan2(z_top - z_base, hd)
            for sy in (-1.0, 1.0):
                self.box("cobalt_tile", cx, cy + sy * hd * 0.5, 0.5 * (z_base + z_top),
                         hw * 2.02, slope_len + 0.06, 0.065, rot=(-sy * pitch, 0, 0), bevel=0.008)
                for i in range(n_ribs):
                    rx = cx - hw + 0.06 + i * ((2 * hw - 0.12) / max(1, n_ribs - 1))
                    p_top = (rx, cy + sy * 0.04, z_top + 0.035)
                    p_bot = (rx, cy + sy * (hd + 0.02), z_base + 0.025)
                    self.tube("cobalt_tile", [p_top, p_bot], radius=0.030, segs=6)
            self.tube("granite_carved", [(cx - hw - 0.03, cy, z_top + 0.045), (cx + hw + 0.03, cy, z_top + 0.045)], radius=0.046, segs=8)

    def recessed_arched_window(self, wx, wy, wz, rot_z=0.0, width=0.28, height=0.58, glass_mat="stained_amber"):
        """Deeply recessed weathered stone arched sanctuary window with dark mullion cross."""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, wz + lz)
        # Beveled stone sill & outer stone reveal jambs
        self.box("granite_carved", *loc(0, -0.04, -height*0.5), width + 0.12, 0.10, 0.06, rot=(0, 0, rot_z), bevel=0.008)
        self.box("granite_carved", *loc(-width*0.50, -0.02, 0), 0.075, 0.08, height, rot=(0, 0, rot_z), bevel=0.008)
        self.box("granite_carved", *loc( width*0.50, -0.02, 0), 0.075, 0.08, height, rot=(0, 0, rot_z), bevel=0.008)
        # Arch voussoirs
        r_a = width * 0.50
        for k in range(7):
            a = math.pi * (k + 0.5) / 7.0
            self.box("granite_carved", *loc(math.cos(a)*(r_a + 0.025), -0.025, height*0.32 + math.sin(a)*(r_a + 0.025)),
                     0.075, 0.085, 0.085, rot=(0, a - math.pi/2, rot_z), bevel=0.006)
        # Recessed glowing glass + wrought-iron cross mullions
        self.box(glass_mat,     *loc(0, 0.015, 0.02), width*0.82, 0.03, height*0.92, rot=(0, 0, rot_z), bevel=0.0)
        self.box("iron_forged", *loc(0, -0.005, 0.02), 0.022, 0.03, height*0.90, rot=(0, 0, rot_z), bevel=0.002)
        self.box("iron_forged", *loc(0, -0.005, 0.04), width*0.84, 0.03, 0.022, rot=(0, 0, rot_z), bevel=0.002)

    def wall_lantern(self, x, y, z, out_dir=(0, -1)):
        """Victorian forged-iron & warm glowing amber wall sconce lantern."""
        ox, oy = out_dir[0] * 0.11, out_dir[1] * 0.11
        self.box("iron_forged", x, y, z, 0.06, 0.04, 0.14, bevel=0.004)
        self.tube("iron_forged", [(x, y, z + 0.04), (x + ox, y + oy, z + 0.06), (x + ox, y + oy, z - 0.02)], radius=0.011, segs=6)
        lx, ly = x + ox, y + oy
        self.cyl("lantern_glow", lx, ly, z - 0.10, 0.042, 0.058, 0.12, segs=6, smooth=False)
        self.cyl("iron_forged",  lx, ly, z - 0.02, 0.070, 0.012, 0.055, segs=6, smooth=False)
        self.cyl("brass_aged",   lx, ly, z - 0.17, 0.042, 0.016, 0.04, segs=6, smooth=False)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Sanctuary Chapel Architecture (Breakouts 01, 02, 03!)
# ---------------------------------------------------------------------------
def build_chapel_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1928)

    # =========================================================================
    # A. HIGH WEATHERED GRANITE COURTYARD STYLOBATE, STEPS & HIDDEN CRYPT RECESS (Z = 0..0.48)
    # 2x2 footprint: X, Y in [-1.94, +1.94]. Front is -Y; Rear Apse + Crypt Access is +Y!
    # =========================================================================
    # Damp mossy granite footing skirt
    hb.box("granite_moss",   0.0, 0.10, 0.06, 3.88, 3.68, 0.12, bevel=0.014)
    # Main granite terrace core (leaving front stair recess at Y < -1.28, X in [-0.88, +0.88],
    # and leaving hidden rear-left crypt stairwell alcove at X in [-0.95, -0.35], Y in [+1.36, +1.92]!)
    hb.box("granite_plinth", 0.0, 0.12, 0.27, 3.74, 3.44, 0.34, bevel=0.012)
    # Staggered individually beveled weathered ashlar courses around plinth walls!
    def ashlar_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        for r in range(2):
            z = 0.12 + (r + 0.5) * 0.155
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
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, z, seg_l - 0.016, 0.08, 0.140, bevel=0.012)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), z, 0.08, seg_l - 0.016, 0.140, bevel=0.012)

    ashlar_run(-1.86, -1.62, -0.84, -1.62, 'X', -1.0)  # front left
    ashlar_run( 0.84, -1.62,  1.86, -1.62, 'X', -1.0)  # front right
    ashlar_run(-1.88, -1.58, -1.88,  1.82, 'Y', -1.0)  # left flank
    ashlar_run( 1.88, -1.58,  1.88,  1.82, 'Y', +1.0)  # right flank
    ashlar_run(-1.86,  1.84, -0.96,  1.84, 'X', +1.0)  # rear left of crypt alcove
    ashlar_run( 0.08,  1.84,  1.86,  1.84, 'X', +1.0)  # rear right of crypt alcove

    # Beveled weathered courtyard flagstone coping slabs & low perimeter terrace curb
    hb.box("granite_carved", 0.0, 0.12, 0.445, 3.84, 3.52, 0.06, bevel=0.014)
    # Flagstone paving joints across exposed front/side courtyard
    for fx in (-1.56, -1.12, -0.68, -0.22, 0.22, 0.68, 1.12, 1.56):
        hb.box("granite_plinth", fx, -1.36, 0.478, 0.41, 0.44, 0.016, bevel=0.005)
    # Low beveled courtyard parapet curbs + 4 sturdy corner stone pedestals (matching chapel-spec.jpg!)
    hb.box("granite_carved", -1.84,  0.12, 0.54, 0.16, 3.42, 0.14, bevel=0.012)
    hb.box("granite_carved",  1.84,  0.12, 0.54, 0.16, 3.42, 0.14, bevel=0.012)
    hb.box("granite_carved", -1.36, -1.58, 0.54, 0.92, 0.16, 0.14, bevel=0.012)
    hb.box("granite_carved",  1.36, -1.58, 0.54, 0.92, 0.16, 0.14, bevel=0.012)
    hb.box("granite_carved",  0.96,  1.80, 0.54, 1.72, 0.16, 0.14, bevel=0.012)
    hb.box("granite_carved", -1.42,  1.80, 0.54, 0.82, 0.16, 0.14, bevel=0.012)
    for bx_p, by_p in ((-1.82, -1.58), (1.82, -1.58), (-1.82, 1.78), (1.82, 1.78), (-0.88, -1.58), (0.88, -1.58)):
        hb.box("granite_plinth", bx_p, by_p, 0.59, 0.26, 0.26, 0.24, bevel=0.012)
        hb.box("granite_carved", bx_p, by_p, 0.725, 0.31, 0.31, 0.055, bevel=0.010)

    # Wide 5-Step Classical Front Entrance Staircase (Y in [-1.96, -1.48], X in [-0.76, +0.76])
    for s in range(5):
        sy = -1.91 + s * 0.095
        sh = (s + 1) * 0.088
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth", 0.0, sy, sh * 0.5, 1.54, 0.12, sh, bevel=0.010)
    # Flanking stepped granite cheek-walls alongside stairs
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn * 0.84, -1.76, 0.24, 0.18, 0.42, 0.48, bevel=0.012)
        hb.box("granite_carved", sgn * 0.84, -1.76, 0.50, 0.22, 0.46, 0.055, bevel=0.010)

    # =========================================================================
    # B. BREAKOUT 02: HIDDEN SUBTERRANEAN CRYPT STAIR ALCOVE, IRON GRATE & MASONIC GLYPHS (+Y Rear!)
    # Positioned cleanly on rear terrace wall (X = -0.44, Y = +1.82) — matches Breakout 02!
    # =========================================================================
    cx_cr = -0.44
    # Recessed dark crypt vault opening under rear-left terrace
    hb.box("crypt_void",     cx_cr, 1.72, 0.26, 0.74, 0.26, 0.42, bevel=0.0)
    hb.box("granite_carved", cx_cr, 1.88, 0.48, 0.90, 0.14, 0.08, bevel=0.010)  # heavy lintel stone
    # Stepped narrow sunken stairs descending to the rear crypt grate
    for s in range(3):
        hb.box("granite_plinth", cx_cr, 1.94 - s*0.055, 0.04 + s*0.035, 0.74, 0.08, 0.07, bevel=0.006)
    # Heavy rusted forged-iron barred subterranean crypt gate/ventilation grate!
    for gx in (-0.28, -0.18, -0.09, 0.0, 0.09, 0.18, 0.28):
        hb.cyl("iron_forged", cx_cr + gx, 1.84, 0.26, 0.014, 0.014, 0.40, segs=8)
    for gz in (0.14, 0.28, 0.40):
        hb.box("iron_forged", cx_cr, 1.84, gz, 0.68, 0.024, 0.022, bevel=0.003)
    # Heavy riveted dark-iron cellar trapdoor hatch flush on rear-right courtyard slab (Breakout 02!)
    hx_c, hy_c, hz_c = 1.24, 1.38, 0.485
    hb.box("iron_forged", hx_c, hy_c, hz_c, 0.48, 0.48, 0.024, bevel=0.006)
    hb.box("iron_forged", hx_c, hy_c, hz_c + 0.016, 0.42, 0.030, 0.012, bevel=0.002)
    hb.box("iron_forged", hx_c, hy_c, hz_c + 0.016, 0.030, 0.42, 0.012, bevel=0.002)
    hb.cyl("brass_aged",  hx_c, hy_c, hz_c + 0.018, 0.065, 0.065, 0.010, segs=12)
    for rx in (-0.17, 0.17):
        for ry in (-0.17, 0.17):
            hb.sphere("iron_forged", hx_c + rx, hy_c + ry, hz_c + 0.018, 0.011, sz=0.6, segs=6, rings=4)
    # Chiseled Abyssal Ammonite-Spiral relief glyph carved into rear granite masonry block!
    mx_r, my_r, mz_r = -1.36, 1.885, 0.28
    hb.box("granite_carved", mx_r, my_r, mz_r, 0.34, 0.045, 0.24, bevel=0.008)
    hb.box("carved_recess",  mx_r, my_r + 0.018, mz_r, 0.27, 0.016, 0.18, bevel=0.003)
    rear_sp = [(mx_r + math.cos(2.6 * math.pi * k / 20.0) * (0.010 + 0.062 * k / 20.0),
                my_r + 0.028, mz_r + math.sin(2.6 * math.pi * k / 20.0) * (0.010 + 0.062 * k / 20.0)) for k in range(21)]
    hb.tube("granite_carved", rear_sp, radius=lambda u: 0.008 + 0.009 * u, segs=6)

    # =========================================================================
    # C. CRUCIFORM GREEK-CYCLADIC SANCTUARY BODY, TRANSEPT GABLES & REAR APSE (Z = 0.47..2.38)
    # =========================================================================
    sc_y = 0.16  # sanctuary center Y
    # Central square sanctuary nave core (X in [-0.96, +0.96], Y in [-0.66, +0.98], Z = 0.47..2.12)
    hb.box("weathered_whitewash", 0.0, sc_y, 1.30, 1.92, 1.64, 1.64, bevel=0.018)
    # Weathered cobalt-blue horizontal stone frieze bands (signature blue-and-white sanctuary!)
    hb.box("cobalt_tile", 0.0, sc_y, 0.62, 1.98, 1.70, 0.09, bevel=0.008)
    hb.box("cobalt_tile", 0.0, sc_y, 2.02, 2.00, 1.72, 0.08, bevel=0.008)
    hb.box("granite_carved", 0.0, sc_y, 2.13, 2.08, 1.80, 0.10, bevel=0.012)

    # Left & Right Projecting Cruciform Transept Wings (X in [-1.42, +1.42], Y in [-0.36, +0.68])
    hb.box("weathered_whitewash", 0.0, sc_y, 1.22, 2.78, 1.04, 1.48, bevel=0.018)
    hb.box("cobalt_tile",         0.0, sc_y, 0.60, 2.84, 1.10, 0.085, bevel=0.008)
    hb.box("granite_carved",      0.0, sc_y, 1.96, 2.88, 1.14, 0.09, bevel=0.012)
    # Transept gable triangles + ribbed cobalt pitched roofs along X!
    hb.tri_prism("weathered_whitewash", (sc_y - 0.54, 1.98), (sc_y + 0.54, 1.98), (sc_y, 2.48), depth=2.76, center=0.0, axis='X')
    hb.ribbed_pitched_roof(-1.04, sc_y, hw=0.42, hd=0.58, z_base=1.98, z_top=2.50, axis='X', n_ribs=5)
    hb.ribbed_pitched_roof( 1.04, sc_y, hw=0.42, hd=0.58, z_base=1.98, z_top=2.50, axis='X', n_ribs=5)
    # Molded stone gable coping beams on outer left & right transept faces
    for sgn in (-1.0, 1.0):
        tx_g = sgn * 1.40
        hb.box("granite_carved", tx_g, sc_y - 0.30, 2.24, 0.10, 0.76, 0.09, rot=( 0.74, 0, 0), bevel=0.010)
        hb.box("granite_carved", tx_g, sc_y + 0.30, 2.24, 0.10, 0.76, 0.09, rot=(-0.74, 0, 0), bevel=0.010)
        # Exposed weathered stone corner quoins on transept walls
        for r_q in range(5):
            hb.box("granite_plinth", tx_g, sc_y - 0.48, 0.72 + r_q*0.26, 0.12, 0.16 if r_q%2==0 else 0.11, 0.18, bevel=0.010)
            hb.box("granite_plinth", tx_g, sc_y + 0.48, 0.72 + r_q*0.26, 0.12, 0.16 if r_q%2==0 else 0.11, 0.18, bevel=0.010)
        # Twin recessed arched sanctuary windows + small upper oculus on each transept face!
        hb.recessed_arched_window(tx_g, sc_y - 0.24, 1.24, rot_z=sgn * math.pi * 0.5, width=0.26, height=0.56, glass_mat="stained_amber")
        hb.recessed_arched_window(tx_g, sc_y + 0.24, 1.24, rot_z=sgn * math.pi * 0.5, width=0.26, height=0.56, glass_mat="stained_amber")
        hb.cyl("granite_carved", tx_g + sgn*0.02, sc_y, 2.18, 0.12, 0.12, 0.06, segs=12, rot=(0, math.pi/2, 0))
        hb.cyl("window_warm",    tx_g + sgn*0.03, sc_y, 2.18, 0.08, 0.08, 0.04, segs=10, rot=(0, math.pi/2, 0))

    # Central sanctuary pitched roof running front-to-back between dome & front portico
    hb.ribbed_pitched_roof(0.0, sc_y, hw=0.82, hd=0.92, z_base=2.14, z_top=2.52, axis='Y', n_ribs=7)

    # Semicircular Rear Apse (Breakout 02 — Y = +0.98..+1.64, tucked cleanly inside 2x2 terrace!)
    ay_ap = 0.96
    hb.cyl("weathered_whitewash", 0.0, ay_ap, 1.20, 0.68, 0.66, 1.46, segs=18, smooth=True)
    hb.cyl("cobalt_tile",         0.0, ay_ap, 0.60, 0.71, 0.71, 0.08, segs=18, smooth=True)
    hb.cyl("granite_carved",      0.0, ay_ap, 1.94, 0.73, 0.71, 0.09, segs=18, smooth=True)
    # Ribbed cobalt-blue half-dome over rear apse with bronze ribs
    apse_prof = [(0.72 * math.cos(math.pi*0.5*i/6), 0.44 * math.sin(math.pi*0.5*i/6)) for i in range(7)]
    hb.lathe("cobalt_dome", 0.0, ay_ap, 1.96, apse_prof, segs=16, smooth=True)
    for k in range(5):
        ang = math.radians(20 + k * 35.0)
        rpts = [(math.cos(ang)*(r + 0.015), ay_ap + math.sin(ang)*(r + 0.015), 1.96 + dz + 0.012) for r, dz in apse_prof]
        hb.tube("brass_aged", rpts, radius=0.014, segs=6)
    # 3 Narrow Arched Apse Stained-Glass Windows radiating cleanly outside curved apse radius (Breakout 02!)
    for ang_deg in (45.0, 90.0, 135.0):
        ra = math.radians(ang_deg)
        wx_a = math.cos(ra) * 0.695
        wy_a = ay_ap + math.sin(ra) * 0.695
        hb.recessed_arched_window(wx_a, wy_a, 1.24, rot_z=ra + math.pi*0.5, width=0.20, height=0.52, glass_mat="stained_amber")

    # =========================================================================
    # D. BREAKOUT 01: CLASSICAL 4-COLUMN FRONT PORTICO, HERO ALL-SEEING EYE PEDIMENT & TEAK DOORS!
    # =========================================================================
    py_col = -1.16
    # Raised portico floor platform
    hb.box("granite_carved", 0.0, -0.94, 0.50, 1.88, 0.66, 0.08, bevel=0.012)
    # 4 Classical Fluted Columns (2 left, 2 right leaving wide clear approach to arched doors!)
    for cx_c in (-0.80, -0.44, 0.44, 0.80):
        # Square base plinth + lathed torus molding
        hb.box("granite_carved", cx_c, py_col, 0.585, 0.21, 0.21, 0.09, bevel=0.010)
        hb.lathe("granite_carved", cx_c, py_col, 0.63, [(0.095, 0.0), (0.092, 0.03), (0.078, 0.06)], segs=14, smooth=True)
        # Fluted classical column shaft (14-seg smooth slightly entasis-tapered shaft!)
        hb.cyl("granite_carved", cx_c, py_col, 1.32, 0.076, 0.068, 1.26, segs=14, smooth=True)
        # Classical Doric/Ionic capital & abacus
        hb.lathe("granite_carved", cx_c, py_col, 1.94, [(0.068, 0.0), (0.096, 0.055), (0.105, 0.085)], segs=14, smooth=True)
        hb.box("granite_carved", cx_c, py_col, 2.05, 0.22, 0.22, 0.06, bevel=0.008)

    # Molded Entablature Architrave & Cobalt-Blue Frieze Band spanning portico
    hb.box("granite_carved", 0.0, -0.96, 2.13, 1.96, 0.68, 0.11, bevel=0.012)
    hb.box("cobalt_tile",    0.0, -0.96, 2.21, 1.92, 0.64, 0.06, bevel=0.006)
    hb.box("granite_carved", 0.0, -0.96, 2.27, 2.04, 0.74, 0.08, bevel=0.012)

    # Classical Triangular Portico Pediment + Ribbed Cobalt Portico Roof (Y = -1.32 .. -0.62)
    hb.tri_prism("carved_recess", (-0.92, 2.30), (0.92, 2.30), (0.0, 2.86), depth=0.60, center=-0.98, axis='Y')
    hb.tri_prism("granite_plinth",(-0.95, 2.29), (0.95, 2.29), (0.0, 2.88), depth=0.56, center=-0.94, axis='Y')
    hb.ribbed_pitched_roof(0.0, -0.96, hw=1.02, hd=0.38, z_base=2.28, z_top=2.92, axis='Y', n_ribs=5)
    # Heavy molded stone raking pediment cornice beams + apex acroterion block
    hb.box("granite_carved", -0.52, -1.30, 2.60, 1.18, 0.14, 0.095, rot=(0, -0.52, 0), bevel=0.012)
    hb.box("granite_carved",  0.52, -1.30, 2.60, 1.18, 0.14, 0.095, rot=(0,  0.52, 0), bevel=0.012)
    hb.box("granite_carved",  0.00, -1.30, 2.94, 0.18, 0.16, 0.11, bevel=0.012)

    # === HERO BREAKOUT 01: CARVED LOVECRAFTIAN AMMONITE NAUTILUS SEAL + SWIRLING ABYSSAL WAVE SCROLLS IN PEDIMENT! ===
    ey_p = -1.29
    ez_p = 2.54
    # Deep dark recessed medallion disc framed by tarnished-brass nautical collar ring
    hb.cyl("carved_recess", 0.0, ey_p - 0.008, ez_p, 0.145, 0.145, 0.024, segs=20, rot=(math.pi / 2, 0, 0))
    med_ring = [(math.cos(2 * math.pi * i / 24) * 0.142, ey_p - 0.024, ez_p + math.sin(2 * math.pi * i / 24) * 0.142) for i in range(24)]
    hb.tube("brass_aged", med_ring, radius=0.014, segs=8, closed=True)
    # Sculpted 3D Nautilus / Ammonite Fossil Spiral coiled cleanly inside the pediment medallion (ZERO eyes!)
    amm_c = []
    for k in range(32):
        t = k / 31.0
        a = t * 2.85 * math.pi + 0.35
        r = 0.012 + 0.105 * t
        amm_c.append((math.cos(a) * r, ey_p - 0.036 - 0.016 * (1.0 - t), ez_p + math.sin(a) * r))
    hb.tube("granite_carved", amm_c, radius=lambda u: 0.010 + 0.017 * u, segs=8)
    # Radiating sculpted stone oceanic crest rays crowning the Ammonite medallion!
    for r_i in range(9):
        ra = math.radians(22 + r_i * 17.0)
        hb.tube("granite_carved", [
            (math.cos(ra) * 0.155, ey_p - 0.016, ez_p + math.sin(ra) * 0.135),
            (math.cos(ra) * 0.245, ey_p - 0.012, ez_p + math.sin(ra) * 0.215),
        ], radius=0.009, segs=6)
    # Swirling Carved Sea-Wave / Lovecraftian Tentacle Scrolls filling left & right pediment triangles!
    for sgn in (-1.0, 1.0):
        wave_a = [
            (sgn * 0.18, ey_p - 0.018, ez_p - 0.03),
            (sgn * 0.34, ey_p - 0.024, ez_p + 0.02),
            (sgn * 0.50, ey_p - 0.024, ez_p - 0.07),
            (sgn * 0.66, ey_p - 0.022, ez_p - 0.12),
            (sgn * 0.76, ey_p - 0.018, ez_p - 0.15),
        ]
        hb.tube("granite_carved", wave_a, radius=lambda t: 0.024 * (1.0 - 0.42 * t), segs=8)
        curl_b = [
            (sgn * (0.34 + math.cos(t * 4.5) * 0.075 * (1 - t * 0.45)), ey_p - 0.024, ez_p - 0.11 + math.sin(t * 4.5) * 0.055 * (1 - t * 0.45))
            for t in [i / 10.0 for i in range(11)]
        ]
        hb.tube("granite_carved", curl_b, radius=0.016, segs=6)

    # Recessed Arched Heavy Varnished-Teak Double Sanctuary Doors with Forged Hinges & Brass Knockers!
    dy_f = -0.66
    # Arched stone doorway surround & keystone
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", sgn * 0.38, dy_f - 0.02, 1.04, 0.11, 0.10, 1.02, bevel=0.010)
    for k in range(11):
        a = math.pi * (k + 0.5) / 11.0
        hb.box("granite_carved", math.cos(a)*0.36, dy_f - 0.025, 1.48 + math.sin(a)*0.30,
               0.095, 0.11, 0.10, rot=(0, a - math.pi/2, 0), bevel=0.008)
    # Recessed dark planked double teak door leaves
    hb.box("varnished_teak", -0.165, dy_f + 0.02, 1.18, 0.31, 0.07, 1.24, bevel=0.006)
    hb.box("varnished_teak",  0.165, dy_f + 0.02, 1.18, 0.31, 0.07, 1.24, bevel=0.006)
    hb.box("carved_recess",   0.000, dy_f - 0.01, 1.18, 0.018, 0.03, 1.22, bevel=0.0)  # center split seam
    # Forged bronze strap hinges, iron studs & twin Masonic tarnished-brass ring door-knockers!
    for sgn in (-1.0, 1.0):
        for hz_d in (0.76, 1.32):
            hb.box("iron_forged", sgn * 0.23, dy_f - 0.016, hz_d, 0.18, 0.016, 0.034, bevel=0.003)
        kn_x = sgn * 0.09
        hb.cyl("brass_aged", kn_x, dy_f - 0.020, 1.12, 0.034, 0.034, 0.014, segs=10, rot=(math.pi/2, 0, 0))
        kn_ring = [(kn_x + math.cos(2*math.pi*i/12)*0.036, dy_f - 0.028, 1.08 + math.sin(2*math.pi*i/12)*0.036) for i in range(12)]
        hb.tube("brass_aged", kn_ring, radius=0.008, segs=6, closed=True)
    # Twin warm amber Victorian wall lanterns flanking the front sanctuary facade!
    hb.wall_lantern(-0.88, dy_f - 0.03, 1.48, out_dir=(0, -1))
    hb.wall_lantern( 0.88, dy_f - 0.03, 1.48, out_dir=(0, -1))

    # =========================================================================
    # E. BREAKOUT 03: OCTAGONAL DRUM, RIBBED COBALT DOME, ASTROLABE ALL-SEEING EYE SPIRE & BELFRY!
    # =========================================================================
    # 1. Octagonal Weathered Whitewashed Sanctuary Drum (Z = 2.12 .. 2.74)
    hb.cyl("granite_carved",      0.0, sc_y, 2.22, 0.82, 0.78, 0.16, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    hb.cyl("weathered_whitewash", 0.0, sc_y, 2.52, 0.74, 0.74, 0.46, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    hb.cyl("cobalt_tile",         0.0, sc_y, 2.76, 0.77, 0.77, 0.055, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    hb.cyl("granite_carved",      0.0, sc_y, 2.82, 0.81, 0.80, 0.075, segs=8, rot=(0, 0, math.pi/8), smooth=False)
    # 8 Corner pilasters & 8 recessed warm glowing clerestory arched drum windows!
    for i in range(8):
        a_cor = math.pi * i / 4.0 + math.pi / 8.0
        hb.box("granite_carved", math.cos(a_cor)*0.74, sc_y + math.sin(a_cor)*0.74, 2.52, 0.08, 0.08, 0.46, rot=(0, 0, a_cor), bevel=0.006)
        a_win = math.pi * i / 4.0
        wx_d, wy_d = math.cos(a_win)*0.70, sc_y + math.sin(a_win)*0.70
        hb.recessed_arched_window(wx_d, wy_d, 2.52, rot_z=a_win + math.pi*0.5, width=0.19, height=0.28, glass_mat="window_warm")

    # 2. Smooth-Shaded Aged Cobalt-Blue Dome with 8 Sweeping Tarnished-Brass Structural Ribs (Z = 2.84 .. 3.62)
    dome_prof = []
    for iv in range(9):
        phi = (math.pi * 0.5) * (iv / 8.0)
        # Slightly elevated Byzantine dome curve
        r = 0.76 * math.cos(phi)
        dz = 0.76 * math.pow(math.sin(phi), 0.90)
        dome_prof.append((max(0.06, r), dz))
    hb.lathe("cobalt_dome", 0.0, sc_y, 2.84, dome_prof, segs=24, smooth=True)
    # 8 Curved tarnished-brass structural meridian ribs sweeping smoothly from drum cornice to brass collar!
    for i in range(8):
        a = math.pi * i / 4.0
        rib_pts = [(math.cos(a)*(r + 0.016), sc_y + math.sin(a)*(r + 0.016), 2.84 + dz + 0.010) for r, dz in dome_prof]
        hb.tube("brass_aged", rib_pts, radius=0.018, segs=8)

    # 3. HERO CROWNPIECE (Breakout 03): GILDED BRASS ASTROLABE / ALL-SEEING EYE FINIAL (Z = 3.58 .. 4.34)!
    hb.lathe("brass_aged", 0.0, sc_y, 3.56, [
        (0.18, 0.00), (0.16, 0.04), (0.10, 0.09), (0.12, 0.13), (0.045, 0.18), (0.022, 0.24)
    ], segs=16, smooth=True)
    hb.cyl("brass_aged", 0.0, sc_y, 3.92, 0.018, 0.014, 0.34, segs=10)
    # Interlocking golden astrolabe/armillary rings centered at Z = 4.02!
    cz_f = 4.02
    ring_xy = [(math.cos(2*math.pi*i/20)*0.155, sc_y + math.sin(2*math.pi*i/20)*0.155, cz_f) for i in range(20)]
    ring_xz = [(math.cos(2*math.pi*i/20)*0.165, sc_y, cz_f + math.sin(2*math.pi*i/20)*0.165) for i in range(20)]
    ring_dg = [(math.cos(2*math.pi*i/20)*0.135*0.707, sc_y + math.cos(2*math.pi*i/20)*0.135*0.707, cz_f + math.sin(2*math.pi*i/20)*0.135) for i in range(20)]
    hb.tube("brass_aged", ring_xy, radius=0.012, segs=8, closed=True)
    hb.tube("brass_aged", ring_xz, radius=0.014, segs=8, closed=True)
    hb.tube("brass_aged", ring_dg, radius=0.010, segs=6, closed=True)
    # Sculpted Gilded Armillary Sea-Compass Core suspended inside the Astrolabe (ZERO eyes!)
    hb.sphere("brass_aged", 0.0, sc_y, cz_f, 0.044, segs=12, rings=8)
    hb.cyl("brass_aged", 0.0, sc_y, cz_f, 0.014, 0.004, 0.24, segs=8, rot=(0, math.pi * 0.5, 0))
    # Crown trident-spire finial atop astrolabe ring
    hb.cyl("brass_aged", 0.0, sc_y, 4.26, 0.016, 0.002, 0.16, segs=8)

    # 4. Freestanding Classical Stone Bell-Gable Belfry with Oxidized Verdigris Bronze Bell (Breakout 03!)
    # Positioned on right-front roof parapet (X = +1.08, Y = -0.34, Z = 2.02 .. 3.36)
    bx_f, by_f = 1.06, -0.34
    hb.box("weathered_whitewash", bx_f, by_f, 2.24, 0.64, 0.24, 0.42, bevel=0.012)  # belfry base wall
    hb.box("granite_carved",      bx_f, by_f, 2.46, 0.70, 0.28, 0.06, bevel=0.010)
    # Twin belfry piers flanking arched bell opening
    for sgn in (-1.0, 1.0):
        hb.box("weathered_whitewash", bx_f + sgn*0.23, by_f, 2.74, 0.16, 0.24, 0.52, bevel=0.010)
        hb.box("granite_carved",      bx_f + sgn*0.23, by_f, 3.01, 0.20, 0.28, 0.05, bevel=0.008)
    # Arched lintel + triangular classical belfry pediment + brass finial orb
    for k in range(7):
        a = math.pi * (k + 0.5) / 7.0
        hb.box("granite_carved", bx_f + math.cos(a)*0.18, by_f, 2.86 + math.sin(a)*0.14,
               0.07, 0.24, 0.08, rot=(0, a - math.pi/2, 0), bevel=0.006)
    hb.tri_prism("weathered_whitewash", (bx_f - 0.34, 3.02), (bx_f + 0.34, 3.02), (bx_f, 3.28), depth=0.22, center=by_f, axis='Y')
    hb.box("granite_carved", bx_f - 0.18, by_f, 3.16, 0.44, 0.28, 0.055, rot=(0, -0.64, 0), bevel=0.008)
    hb.box("granite_carved", bx_f + 0.18, by_f, 3.16, 0.44, 0.28, 0.055, rot=(0,  0.64, 0), bevel=0.008)
    hb.sphere("brass_aged",  bx_f, by_f, 3.34, 0.036, segs=10, rings=8)
    # Hanging Sculpted Oxidized Verdigris-Bronze Chapel Bell on Forged-Iron Yoke!
    hb.cyl("iron_forged", bx_f, by_f, 2.94, 0.016, 0.016, 0.36, segs=8, rot=(0, math.pi/2, 0))
    hb.lathe("verdigris_bell", bx_f, by_f, 2.66, [
        (0.115, 0.00), (0.092, 0.04), (0.068, 0.12), (0.055, 0.20), (0.036, 0.24), (0.022, 0.27)
    ], segs=16, smooth=True)
    hb.sphere("brass_aged", bx_f, by_f, 2.64, 0.024, segs=8, rings=6)  # bell clapper

    # =========================================================================
    # F. SCULPTED DARK MEDITERRANEAN CYPRESSES & TRAILING BOTANICAL COASTAL IVY
    # =========================================================================
    hb.cypress_tree(-1.54,  0.98, 0.48, height=1.95, radius=0.24, seed=71)
    hb.cypress_tree( 1.54, -0.78, 0.48, height=1.68, radius=0.22, seed=72)
    # Lush trailing coastal ivy creeping up left front sanctuary corner, gable & rear crypt alcove!
    hb.ivy_vine([(-1.02, -0.68, 0.56), (-1.06, -0.68, 1.05), (-1.18, -0.58, 1.52),
                 (-1.38, -0.44, 1.94), (-1.38, -0.18, 2.24)], leaves_per_seg=14, leaf_scale=0.078, seed=101)
    hb.ivy_vine([(-1.00, -0.69, 0.72), (-1.14, -0.68, 1.26), (-1.28, -0.56, 1.72)],
                leaves_per_seg=11, leaf_scale=0.072, seed=105)
    hb.ivy_vine([(-1.42,  0.34, 0.54), (-1.42,  0.54, 1.08), (-1.36,  0.66, 1.62)],
                leaves_per_seg=10, leaf_scale=0.070, seed=202)
    hb.ivy_vine([(-0.88,  1.86, 0.56), (-0.72,  1.88, 0.42), (-0.12,  1.88, 0.52), (0.14, 1.86, 0.36)],
                leaves_per_seg=9, leaf_scale=0.064, seed=303)
    hb.ivy_vine([( 0.94, -0.68, 0.54), ( 1.06, -0.62, 0.98), ( 1.18, -0.52, 1.38)],
                leaves_per_seg=9, leaf_scale=0.066, seed=404)

    # Materialize single merged hero mesh
    hb.bm.normal_update()
    mesh_data = bpy.data.meshes.new("Chapel_Hero_Mesh")
    hb.bm.to_mesh(mesh_data)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh_data.materials.append(mats[mk])
    obj = bpy.data.objects.new("Chapel_Hero", mesh_data)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Cycles 2K Baking (Albedo*AO, Tangent Normal, Spec, Emissive)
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
    img_target = bpy.data.images.new("ChapelBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("ChapelBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    # Pass 1: Pure BaseColor (Metallic=0 temporarily)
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
        ao_n.samples = 12
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 1.25
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_lin_raw = bake_pass('EMIT', samples=max(6, ao_samples // 2), target_img=img_ao)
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
    # Dark moody antique calibration (keeps weathered whitewash antique & textured under Babylon noon sun!)
    albedo_srgb = np.clip(np.power(albedo_lin, 1.0 / 2.02) * 0.85, 0.0, 0.86)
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

    p_albedo = save_clean_webp(albedo_out, "chapel-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "chapel-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "chapel-spec.webp",   quality=88)
    p_emiss  = save_clean_webp(em_out,     "chapel-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)
    return p_albedo, p_normal, p_spec, p_emiss


# ---------------------------------------------------------------------------
# 5. Render EEVEE Icon + Beauty + Macro Close-Ups & Export Single-Draw-Call .babylon
# ---------------------------------------------------------------------------
def export_baked_chapel(obj, tex_paths):
    scene = bpy.context.scene
    col = bpy.context.collection
    p_albedo, p_normal, p_spec, p_emiss = tex_paths

    baked_mat = bpy.data.materials.new("Chapel_Baked_PBR")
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
    cam_data.ortho_scale = 6.35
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
    icon_path = os.path.join(ICONS_DIR, "icon-chapel.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 2. High-res 1024x768 beauty preview matching concept 3/4 view (full spire framed cleanly!)
    cam_data.type = 'PERSP'
    cam_data.lens = 42.0
    cam_obj.location = Vector((-4.8, -5.7, 4.15))
    cam_obj.rotation_euler = (Vector((0.0, 0.12, 1.85)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "chapel_hero_preview.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 3. Dedicated Macro Close-Up of Front Portico All-Seeing Eye + Astrolabe Spire + Belfry (Breakouts 01 & 03!)
    cam_data.lens = 58.0
    cam_obj.location = Vector((-0.35, -3.55, 2.85))
    cam_obj.rotation_euler = (Vector((0.10, -0.60, 2.72)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "chapel_crest_closeup.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 4. Rear Apse & Hidden Subterranean Crypt Access Preview (Breakout 02!)
    cam_data.lens = 46.0
    cam_obj.location = Vector((-3.3, 4.4, 2.55))
    cam_obj.rotation_euler = (Vector((-0.15, 1.20, 0.95)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "chapel_rear_closeup.png")
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "chapel.blend")
    glb_path   = os.path.join(BLENDER_DIR, "chapel.glb")
    for stale in (blend_path + "1", blend_path + "@"):
        if os.path.exists(stale):
            try:
                os.remove(stale)
            except OSError:
                pass
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "chapel_hero.blend"), copy=True)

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
            "name": "chapel_baked_hero", "id": "chapel_baked_hero", "uniqueId": 7001,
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
            "diffuseTexture":  tex_slot("chapel-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("chapel-normal.webp", level=0.88),
            "specularTexture": tex_slot("chapel-spec.webp",   level=1.0),
            "emissiveTexture": tex_slot("chapel-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "chapel_hero_baked", "id": "chapel_hero_baked", "uniqueId": 7002, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "chapel_baked_hero", "materialUniqueId": 7001,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "chapel.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO CHAPEL v2 (1:1 Concept) -> chapel.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_chapel_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "chapel")
    tex_paths = bake_cycles_textures(obj, mats, tex_size=2048, ao_samples=12)
    export_baked_chapel(obj, tex_paths)


if __name__ == "__main__":
    main()
