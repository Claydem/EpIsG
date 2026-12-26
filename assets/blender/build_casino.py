"""Hero Grand Casino 'Золотой прилив' (casino, 3x3 tiles, v2) — Exact 1:1 Match to assets/concepts/casino-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md:
- Elevated weathered granite ashlar terrace plinth (3x3 footprint: X, Y in [-2.94, +2.94], Z = 0..0.60)
  with damp mossy skirt, beveled ashlar curbing, flagstone courtyard paving, full classical granite
  balustrade wrapping all 4 edges, wide 7-step grand front staircase, manicured dark boxwood hedge troughs,
  and 4 Victorian triple-globe wrought-iron terrace street lamps on corner/stair piers.
- Two-story deep charcoal-emerald Nero Marquina veined-marble palace (pw=4.64, pd=3.44, Z=0.60..3.22)
  framed by fluted tarnished-brass pilasters, classical cornice, and two tiers of warm-glowing arched
  palace windows (semidisc arches so zero geometry pokes downward) with radial brass fanlight tracery.
- Breakout 01 (Grand Portico & Red Carpet):
  * Recessed varnished-teak & brass double palace doors with glowing upper transoms & arched transom fanlight
  * Projecting forged-iron & tarnished-brass marquee supported by 4 fluted columns, ornate wrought-iron
    roof cresting, coffered underside with twin hanging brass carriage lanterns & warm soffit lights
  * True sculpted 3D glowing 'CASINO' block lettering along the marquee frieze
  * Crimson velvet red carpet with brass edging cascading cleanly over all 7 stair treads & risers
  * Turned brass stanchions + draped crimson-velvet catenary ropes flanking the carpet
  * Grand triangular classical front pediment with sculpted 3D All-Seeing Eye medallion & brass scrollwork
- Breakout 02 (Pyramidal Roof Lantern):
  * Roofline granite parapet balustrade pausing behind the front pediment
  * Curved lofted oxidized verdigris-copper mansard roof with raised standing-seam ribs & ridge caps
  * Illuminated amber stained-glass pyramidal lantern framed in brass mullions & hip ribs
  * Solid tarnished-brass upper capstone housing sculpted 3D All-Seeing Eye + sunburst rays on all 4 sloped faces
- Breakout 03 (Art Deco Occult Relief):
  * Framed tarnished-brass relief frieze featuring sculpted 3D almond All-Seeing Eye + radiating Art Deco
    sunburst rays flanked by twin warm glowing brass wall sconces — mounted cleanly on left, right, and rear
    elevations with zero overlap against windows or belt courses!
- 2K Cycles procedural PBR bake (casino-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Old-Money Moody Coastal Noir)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.36, dist=0.016):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Dark Charcoal-Emerald Nero Marquina Veined Marble (crisp diagonal ivory veins!)
    m, nt, nodes, links, bsdf, tc = make_base("marble_dark")
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.42, 0.30, 0.58)
    mp.inputs['Scale'].default_value = (1.35, 1.35, 1.15)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wave = nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.wave_profile = 'SIN'
    wave.inputs['Scale'].default_value = 1.9
    wave.inputs['Distortion'].default_value = 4.6
    wave.inputs['Detail'].default_value = 7.0
    wave.inputs['Detail Scale'].default_value = 1.9
    links.new(mp.outputs['Vector'], wave.inputs['Vector'])
    n_base = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=8.0, rough=0.65, dist=0.35)
    # Crisp pale ivory-sage marble veins across deep charcoal-emerald stone
    r_vein = add_ramp(nodes, links, wave.outputs['Fac'], [
        (0.00, (0.042, 0.058, 0.062)),
        (0.70, (0.068, 0.090, 0.094)),
        (0.84, (0.195, 0.215, 0.205)),
        (0.93, (0.420, 0.425, 0.375)),
        (1.00, (0.540, 0.535, 0.465)),
    ])
    r_mott = add_ramp(nodes, links, n_base.outputs['Fac'], [
        (0.20, (0.032, 0.046, 0.050)),
        (0.55, (0.072, 0.094, 0.096)),
        (0.85, (0.135, 0.160, 0.156)),
    ])
    mix_m = nodes.new('ShaderNodeMix')
    mix_m.data_type = 'RGBA'
    mix_m.inputs['Factor'].default_value = 0.72
    links.new(r_mott.outputs['Color'], mix_m.inputs['A'])
    links.new(r_vein.outputs['Color'], mix_m.inputs['B'])
    links.new(mix_m.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    rr_m = add_ramp(nodes, links, wave.outputs['Fac'], [(0.0, (0.28,)*3), (0.86, (0.20,)*3), (1.0, (0.40,)*3)])
    links.new(rr_m.outputs['Color'], bsdf.inputs['Roughness'])
    add_bump(nodes, links, wave.outputs['Fac'], bsdf, strength=0.14, dist=0.006)

    # 2. Weathered Coastal Granite (Plinth, Carved Trim, Flagstone Paving, Damp Moss Skirt)
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.13, 0.125, 0.105), (0.27, 0.258, 0.215), (0.40, 0.382, 0.320), True,  0.54),
        ("granite_carved", (0.18, 0.172, 0.145), (0.35, 0.334, 0.280), (0.49, 0.468, 0.398), False, 0.38),
        ("granite_paving", (0.11, 0.108, 0.094), (0.22, 0.214, 0.184), (0.33, 0.318, 0.275), False, 0.48),
        ("granite_moss",   (0.048,0.072, 0.042), (0.108,0.138, 0.082), (0.185,0.205, 0.135), True,  0.60),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=10.0, rough=0.68, dist=0.22)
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
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.84, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sz = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sz.inputs['Vector'])
            mrm = nodes.new('ShaderNodeMapRange')
            mrm.clamp = True
            mrm.inputs['From Min'].default_value = 0.00
            mrm.inputs['From Max'].default_value = 0.24
            mrm.inputs['To Min'].default_value = 0.68
            mrm.inputs['To Max'].default_value = 0.0
            links.new(sz.outputs['Z'], mrm.inputs['Value'])
            wm = nodes.new('ShaderNodeMix')
            wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.044, 0.068, 0.036, 1.0)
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

    # 3. Metals: Oxidized Verdigris Copper (Mansard), Tarnished Antique Brass, Forged Cast Iron
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("verdigris_copper", [
            (0.18, (0.048, 0.115, 0.105)),
            (0.46, (0.112, 0.258, 0.232)),
            (0.74, (0.195, 0.378, 0.335)),
            (0.90, (0.215, 0.175, 0.105)),
        ], 0.56, 0.36, 0.68, 0.36),
        ("brass_aged", [
            (0.22, (0.30, 0.21, 0.065)),
            (0.54, (0.62, 0.46, 0.165)),
            (0.84, (0.84, 0.66, 0.265)),
        ], 0.88, 0.18, 0.38, 0.20),
        ("iron_forged", [
            (0.24, (0.024, 0.028, 0.036)),
            (0.58, (0.048, 0.056, 0.068)),
            (0.84, (0.115, 0.072, 0.046)),
        ], 0.82, 0.34, 0.60, 0.38),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=9.0, rough=0.70, dist=0.26)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.011)

    # 4. Crimson Velvet (Carpet & Ropes), Varnished Teak (Doors), Dark Boxwood Hedge, Relief Recess, Eye, Void
    for fname, c0, c1, c2, rough, met, b_str in (
        ("crimson_velvet", (0.16, 0.018, 0.026), (0.34, 0.040, 0.052), (0.48, 0.068, 0.078), 0.86, 0.0, 0.24),
        ("varnished_teak", (0.052,0.022, 0.010), (0.132,0.060, 0.025), (0.215,0.105, 0.046), 0.38, 0.0, 0.32),
        ("hedge_dark",     (0.026,0.064, 0.024), (0.062,0.132, 0.044), (0.118,0.205, 0.068), 0.72, 0.0, 0.44),
        ("carved_recess",  (0.026,0.028, 0.026), (0.054,0.056, 0.050), (0.088,0.086, 0.076), 0.90, 0.0, 0.38),
        ("eye_sclera",     (0.30, 0.28,  0.22),  (0.45, 0.42,  0.34),  (0.55, 0.51,  0.42),  0.58, 0.0, 0.16),
        ("void_dark",      (0.008,0.010, 0.014), (0.014,0.018, 0.022), (0.022,0.026, 0.032), 0.96, 0.0, 0.12),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0 if fname != "varnished_teak" else 6.0, detail=8.0, rough=0.70, dist=0.28)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 5. Warm Emissive Stained Glass, Pyramidal Lantern, Glowing 'CASINO' Sign & Victorian Globes
    for ename, base_c, em_c, em_s in (
        ("window_warm",   (0.82, 0.46, 0.12), (1.00, 0.52, 0.12), 2.1),
        ("pyramid_glass", (0.94, 0.58, 0.16), (1.00, 0.62, 0.16), 2.6),
        ("marquee_gold",  (0.98, 0.72, 0.22), (1.00, 0.74, 0.22), 3.1),
        ("lantern_glow",  (0.98, 0.64, 0.18), (1.00, 0.66, 0.18), 3.0),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(ename)
        bsdf.inputs['Base Color'].default_value = (*base_c, 1.0)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.16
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.010, segs=1, smooth=False):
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

    def quad_pyramid_frustum(self, mk, cx, cy, z0, z1, hx0, hy0, hx1, hy1, smooth=False):
        b2 = bmesh.new()
        vb = [
            b2.verts.new((cx - hx0, cy - hy0, z0)),
            b2.verts.new((cx + hx0, cy - hy0, z0)),
            b2.verts.new((cx + hx0, cy + hy0, z0)),
            b2.verts.new((cx - hx0, cy + hy0, z0)),
        ]
        if hx1 < 1e-4 or hy1 < 1e-4:
            vt = b2.verts.new((cx, cy, z1))
            for i in range(4):
                b2.faces.new((vb[i], vb[(i+1)%4], vt))
        else:
            vt = [
                b2.verts.new((cx - hx1, cy - hy1, z1)),
                b2.verts.new((cx + hx1, cy - hy1, z1)),
                b2.verts.new((cx + hx1, cy + hy1, z1)),
                b2.verts.new((cx - hx1, cy + hy1, z1)),
            ]
            for i in range(4):
                ni = (i+1)%4
                b2.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
            b2.faces.new(tuple(vt))
        b2.faces.new(tuple(reversed(vb)))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    # --- Reusable Palace Components ---
    def balustrade_run(self, x0, y0, x1, y1, z_base, height=0.36, spacing=0.145, with_end_piers=False):
        p0, p1 = Vector((x0, y0, z_base)), Vector((x1, y1, z_base))
        dv = p1 - p0
        length = dv.length
        if length < 0.08:
            return
        mid = (p0 + p1) * 0.5
        ang = math.atan2(dv.y, dv.x)
        # Base rail + chamfered top coping rail
        self.box("granite_carved", mid.x, mid.y, z_base + 0.045, length, 0.115, 0.09, rot=(0, 0, ang), bevel=0.008)
        self.box("granite_carved", mid.x, mid.y, z_base + height - 0.032, length + 0.02, 0.14, 0.064, rot=(0, 0, ang), bevel=0.010)
        # Hourglass turned granite balusters
        n = max(1, int(round((length - 0.10) / spacing)))
        bal_h = height - 0.145
        prof = [
            (0.036, 0.00), (0.024, bal_h*0.18), (0.040, bal_h*0.44),
            (0.038, bal_h*0.58), (0.021, bal_h*0.80), (0.035, bal_h),
        ]
        for i in range(n):
            t = (i + 0.5) / n
            bp = p0.lerp(p1, t)
            self.lathe("granite_carved", bp.x, bp.y, z_base + 0.088, prof, segs=6, smooth=True)
        if with_end_piers:
            for ep in (p0, p1):
                self.balustrade_pier(ep.x, ep.y, z_base, height=height + 0.05)

    def balustrade_pier(self, x, y, z_base, width=0.26, height=0.42):
        self.box("granite_plinth", x, y, z_base + height*0.46, width, width, height*0.92, bevel=0.010)
        self.box("granite_carved", x, y, z_base + 0.045, width + 0.04, width + 0.04, 0.09, bevel=0.008)
        self.box("granite_carved", x, y, z_base + height - 0.025, width + 0.06, width + 0.06, 0.065, bevel=0.010)

    def fluted_pilaster(self, x, y, z0, z1, rot_z=0.0, width=0.22, depth=0.075, n_flutes=4):
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (x + lx*c - ly*s, y + lx*s + ly*c, lz)
        h = z1 - z0
        # Stepped base + brass shaft + Corinthian capital
        self.box("granite_carved", *loc(0, -depth*0.35, z0 + 0.08), width + 0.08, depth + 0.06, 0.16, rot=(0, 0, rot_z), bevel=0.008)
        self.box("brass_aged",     *loc(0, -depth*0.30, z0 + 0.19), width + 0.04, depth + 0.04, 0.06, rot=(0, 0, rot_z), bevel=0.005)
        self.box("brass_aged",     *loc(0, -depth*0.18, (z0 + z1)*0.5), width, depth, h - 0.34, rot=(0, 0, rot_z), bevel=0.006)
        # Fluted vertical channels
        for fi in range(n_flutes):
            fx = -width*0.36 + fi * (width*0.72 / max(1, n_flutes - 1))
            self.box("carved_recess", *loc(fx, -depth*0.58, (z0 + z1)*0.5), width*0.11, 0.018, h - 0.44, rot=(0, 0, rot_z), bevel=0.002)
        # Capital
        self.box("brass_aged",     *loc(0, -depth*0.42, z1 - 0.14), width + 0.06, depth + 0.05, 0.11, rot=(0, 0, rot_z), bevel=0.006)
        self.box("granite_carved", *loc(0, -depth*0.52, z1 - 0.05), width + 0.11, depth + 0.08, 0.09, rot=(0, 0, rot_z), bevel=0.008)

    def arched_window(self, wx, wy, z_sill, width=0.52, rect_h=0.58, rot_z=0.0, arch_mat="granite_carved"):
        """Tall warm-glowing arched palace window using semidisc (0..pi only!) so zero glass pokes downward."""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, lz)
        rad = width * 0.5
        z_spring = z_sill + rect_h
        # Sill + jambs + proud archivolts
        self.box("granite_carved", *loc(0, -0.055, z_sill - 0.025), width + 0.22, 0.12, 0.055, rot=(0, 0, rot_z), bevel=0.006)
        for sgn in (-1.0, 1.0):
            self.box(arch_mat, *loc(sgn*(rad + 0.042), -0.036, z_sill + rect_h*0.5), 0.082, 0.08, rect_h, rot=(0, 0, rot_z), bevel=0.006)
        arch_pts = [loc(math.cos(math.pi*i/12.0)*(rad + 0.040), -0.045, z_spring + math.sin(math.pi*i/12.0)*(rad + 0.040)) for i in range(13)]
        self.tube(arch_mat, arch_pts, radius=0.044, segs=7)
        # Carved keystone at top of arch
        self.box("brass_aged", *loc(0, -0.062, z_spring + rad + 0.055), 0.11, 0.065, 0.12, rot=(0, 0, rot_z), bevel=0.006)
        # Recessed glowing glass pushed slightly proud of dark marble wall (-0.018) to guarantee 0 z-fighting!
        self.box("window_warm", *loc(0, -0.020, z_sill + rect_h*0.5), width*0.92, 0.020, rect_h, rot=(0, 0, rot_z), bevel=0.0)
        self.semidisc("window_warm", *loc(0, -0.020, z_spring), rad*0.92, 0.020, rot_z=rot_z, segs=12)
        # Fine tarnished-brass mullions & radial fanlight spokes
        self.box("brass_aged", *loc(0, -0.036, z_sill + rect_h*0.5), 0.024, 0.020, rect_h, rot=(0, 0, rot_z), bevel=0.002)
        self.box("brass_aged", *loc(0, -0.036, z_spring), width*0.96, 0.022, 0.026, rot=(0, 0, rot_z), bevel=0.002)
        for hz in (z_sill + rect_h*0.33, z_sill + rect_h*0.67):
            self.box("brass_aged", *loc(0, -0.036, hz), width*0.92, 0.018, 0.020, rot=(0, 0, rot_z), bevel=0.002)
        for sp_a in (math.pi*0.25, math.pi*0.5, math.pi*0.75):
            self.tube("brass_aged", [loc(0, -0.038, z_spring), loc(math.cos(sp_a)*rad*0.90, -0.038, z_spring + math.sin(sp_a)*rad*0.90)], radius=0.011, segs=5)

    def wall_sconce(self, x, y, z, rot_z=0.0):
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (x + lx*c - ly*s, y + lx*s + ly*c, z + lz)
        self.box("brass_aged",   *loc(0, -0.025, 0), 0.065, 0.036, 0.14, rot=(0, 0, rot_z), bevel=0.004)
        self.cyl("lantern_glow", *loc(0, -0.068, 0), 0.034, 0.048, 0.135, segs=6, smooth=False)
        self.cyl("iron_forged",  *loc(0, -0.068, 0.082), 0.056, 0.010, 0.045, segs=6, smooth=False)
        self.cyl("brass_aged",   *loc(0, -0.068, -0.078), 0.038, 0.012, 0.032, segs=6, smooth=False)

    def victorian_lamp(self, x, y, z_base, height_scale=1.0):
        """Tall wrought-iron Victorian triple-globe terrace street lamp."""
        hs = height_scale
        prof = [
            (0.095, 0.00), (0.088, 0.12*hs), (0.058, 0.24*hs), (0.068, 0.30*hs),
            (0.040, 0.44*hs), (0.028, 0.98*hs), (0.044, 1.04*hs), (0.022, 1.12*hs),
        ]
        self.lathe("iron_forged", x, y, z_base, prof, segs=8, smooth=True)
        # Center upright globe
        self.cyl("lantern_glow", x, y, z_base + 1.24*hs, 0.046, 0.068, 0.145, segs=8, smooth=True)
        self.cyl("iron_forged",  x, y, z_base + 1.24*hs + 0.09, 0.080, 0.012, 0.065, segs=8, smooth=True)
        # Two flanking scrolled lamp arms + globes
        for sgn in (-1.0, 1.0):
            arm_pts = [
                (x, y, z_base + 1.02*hs),
                (x + sgn*0.10, y, z_base + 1.08*hs),
                (x + sgn*0.17, y, z_base + 1.14*hs),
            ]
            self.tube("iron_forged", arm_pts, radius=0.011, segs=5)
            gx = x + sgn*0.17
            self.cyl("brass_aged",   gx, y, z_base + 1.14*hs + 0.01, 0.028, 0.040, 0.035, segs=7)
            self.cyl("lantern_glow", gx, y, z_base + 1.14*hs + 0.09, 0.042, 0.060, 0.125, segs=7, smooth=True)
            self.cyl("iron_forged",  gx, y, z_base + 1.14*hs + 0.17, 0.072, 0.010, 0.055, segs=7, smooth=True)

    def sculpted_eye_sunburst(self, cx, cy, cz, scale=1.0, rot_z=0.0, rot_x=0.0, n_rays=16, ray_len=0.22):
        """Hero 3D Almond All-Seeing Eye (eyelids, sclera, iris ring, pupil) + radiating Art Deco brass sunburst rays!"""
        r_mat = Euler((rot_x, 0.0, rot_z), 'XYZ').to_matrix()
        def loc(lx, ly, lz):
            v = r_mat @ Vector((lx * scale, ly * scale, lz * scale))
            return (cx + v.x, cy + v.y, cz + v.z)
        # Radiating sharp Art Deco sunburst rays
        for i in range(n_rays):
            a = 2.0 * math.pi * i / n_rays
            rl = ray_len * (1.15 if i % 2 == 0 else 0.72)
            # Suppress slightly shorter along bottom/top if horizontal plaque
            p_in = loc(math.cos(a)*0.11, -0.008, math.sin(a)*0.072)
            p_out = loc(math.cos(a)*(0.11 + rl), -0.012, math.sin(a)*(0.072 + rl*0.65))
            self.tube("brass_aged", [p_in, p_out], radius=(0.011 if i % 2 == 0 else 0.007)*scale, segs=5)
        # Sclera almond dome
        b_s = bmesh.new()
        bmesh.ops.create_uvsphere(b_s, u_segments=12, v_segments=8, radius=0.078*scale)
        bmesh.ops.scale(b_s, vec=(1.42, 0.44, 0.72), verts=b_s.verts)
        bmesh.ops.rotate(b_s, cent=(0,0,0), matrix=r_mat, verts=b_s.verts)
        bmesh.ops.translate(b_s, vec=loc(0, -0.012, 0), verts=b_s.verts)
        self._add(b_s, "eye_sclera", smooth=True)
        # Upper & Lower sculpted brass eyelids
        up = [loc(-0.125 + 0.250*i/10.0, -0.026 - math.sin(math.pi*i/10.0)*0.018,  math.sin(math.pi*i/10.0)*0.068) for i in range(11)]
        lo = [loc(-0.125 + 0.250*i/10.0, -0.022 - math.sin(math.pi*i/10.0)*0.014, -math.sin(math.pi*i/10.0)*0.060) for i in range(11)]
        self.tube("brass_aged", up, radius=0.014*scale, segs=6)
        self.tube("brass_aged", lo, radius=0.013*scale, segs=6)
        # Brass iris ring & dark recessed pupil
        iris = [loc(math.cos(2*math.pi*i/12)*0.036, -0.044, math.sin(2*math.pi*i/12)*0.036) for i in range(12)]
        self.tube("brass_aged", iris, radius=0.009*scale, segs=5, closed=True)
        b_p = bmesh.new()
        bmesh.ops.create_uvsphere(b_p, u_segments=10, v_segments=6, radius=0.024*scale)
        bmesh.ops.scale(b_p, vec=(1.0, 0.55, 1.0), verts=b_p.verts)
        bmesh.ops.rotate(b_p, cent=(0,0,0), matrix=r_mat, verts=b_p.verts)
        bmesh.ops.translate(b_p, vec=loc(0, -0.048, 0), verts=b_p.verts)
        self._add(b_p, "void_dark", smooth=True)

    def occult_relief_plaque(self, cx, cy, cz, width=1.18, height=0.40, rot_z=0.0, sconce_gap=0.14):
        """Breakout 03: Framed Art Deco tarnished-brass occult relief frieze with twin glowing brass wall sconces!"""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (cx + lx*c - ly*s, cy + lx*s + ly*c, cz + lz)
        # Granite surround frame + dark recessed panel + tarnished-brass border
        self.box("granite_carved", *loc(0, -0.026, 0), width + 0.12, 0.065, height + 0.09, rot=(0, 0, rot_z), bevel=0.008)
        self.box("brass_aged",     *loc(0, -0.048, 0), width + 0.04, 0.030, height + 0.02, rot=(0, 0, rot_z), bevel=0.005)
        self.box("carved_recess",  *loc(0, -0.056, 0), width - 0.04, 0.024, height - 0.05, rot=(0, 0, rot_z), bevel=0.003)
        # Art Deco stepped horizontal rays flanking the Eye!
        for sgn in (-1.0, 1.0):
            for ri, ry_z in enumerate((-0.095, -0.048, 0.0, 0.048, 0.095)):
                r_len = (width * 0.42) - abs(ri - 2) * 0.045
                if r_len > 0.05:
                    self.box("brass_aged", *loc(sgn * (0.11 + r_len*0.5), -0.070, ry_z), r_len, 0.018, 0.018, rot=(0, 0, rot_z), bevel=0.002)
        # Hero sculpted 3D All-Seeing Eye + sunburst rays in the center of the plaque!
        eye_sc = 0.92 if width < 0.85 else 1.08
        self.sculpted_eye_sunburst(*loc(0, -0.062, 0), scale=eye_sc, rot_z=rot_z, n_rays=14, ray_len=0.16 if width < 0.85 else 0.22)
        # Twin glowing brass carriage wall sconces flanking the frieze (safely clear of pilasters!)
        for sgn in (-1.0, 1.0):
            self.wall_sconce(*loc(sgn * (width*0.5 + sconce_gap), -0.010, 0.0), rot_z=rot_z)

    def casino_letters_3d(self, cx, cy, cz, height=0.20, depth=0.045):
        """True readable 3D glowing 'CASINO' block lettering along the front marquee frieze!"""
        t = 0.030  # stroke thickness
        lw = 0.145
        step = 0.205
        def bar(x, z, sx, sz):
            self.box("marquee_gold", x, cy, z, sx, depth, sz, bevel=0.004)
        def letter_C(ox):
            bar(ox - lw*0.38, cz, t, height)
            bar(ox, cz + height*0.42, lw, t)
            bar(ox, cz - height*0.42, lw, t)
        def letter_A(ox):
            self.box("marquee_gold", ox - lw*0.24, cy, cz, t, depth, height*1.02, rot=(0,  0.22, 0), bevel=0.004)
            self.box("marquee_gold", ox + lw*0.24, cy, cz, t, depth, height*1.02, rot=(0, -0.22, 0), bevel=0.004)
            bar(ox, cz - height*0.08, lw*0.64, t)
        def letter_S(ox):
            bar(ox, cz + height*0.42, lw, t)
            bar(ox, cz, lw, t)
            bar(ox, cz - height*0.42, lw, t)
            bar(ox - lw*0.38, cz + height*0.21, t, height*0.42)
            bar(ox + lw*0.38, cz - height*0.21, t, height*0.42)
        def letter_I(ox):
            bar(ox, cz, t*1.12, height)
            bar(ox, cz + height*0.42, lw*0.62, t*0.85)
            bar(ox, cz - height*0.42, lw*0.62, t*0.85)
        def letter_N(ox):
            bar(ox - lw*0.38, cz, t, height)
            bar(ox + lw*0.38, cz, t, height)
            self.box("marquee_gold", ox, cy, cz, t, depth, height*1.12, rot=(0, -0.52, 0), bevel=0.004)
        def letter_O(ox):
            bar(ox - lw*0.38, cz, t, height*0.92)
            bar(ox + lw*0.38, cz, t, height*0.92)
            bar(ox, cz + height*0.42, lw*0.90, t)
            bar(ox, cz - height*0.42, lw*0.90, t)

        funcs = (letter_C, letter_A, letter_S, letter_I, letter_N, letter_O)
        start_x = cx - step * 2.5
        for i, fn in enumerate(funcs):
            fn(start_x + i * step)

    def hedge_trough(self, cx, cy, z_base, sx, sy, seed=11):
        rng = random.Random(seed)
        self.box("granite_plinth", cx, cy, z_base + 0.08, sx, sy, 0.16, bevel=0.010)
        self.box("granite_carved", cx, cy, z_base + 0.175, sx + 0.04, sy + 0.04, 0.04, bevel=0.006)
        n_b = max(2, int(round(max(sx, sy) / 0.28)))
        for i in range(n_b):
            t = (i + 0.5) / n_b - 0.5
            bx = cx + (t * (sx - 0.18) if sx >= sy else 0.0)
            by = cy + (t * (sy - 0.18) if sy > sx else 0.0)
            # Layered sculpted dark boxwood shrub clusters (clipped hedge silhouette!)
            self.box("hedge_dark", bx, by, z_base + 0.255, min(0.28, sx*0.86), min(0.28, sy*0.86), 0.16, bevel=0.042, segs=2, smooth=True)
            for k in range(3):
                ox = rng.uniform(-0.065, 0.065)
                oy = rng.uniform(-0.065, 0.065)
                oz = rng.uniform(-0.02, 0.03)
                r = rng.uniform(0.085, 0.125)
                self.sphere("hedge_dark", bx + ox, by + oy, z_base + 0.275 + oz, r,
                            sx=rng.uniform(0.95, 1.2), sy=rng.uniform(0.95, 1.2), sz=rng.uniform(0.75, 1.0),
                            segs=8, rings=5, smooth=True)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Grand Casino Architecture (3x3 Tile Footprint!)
# ---------------------------------------------------------------------------
def build_casino_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1928)

    # =========================================================================
    # A. ELEVATED GRANITE ASHLAR TERRACE PLINTH & OPEN 7-STEP GRAND STAIRS (Z = 0..0.60)
    # 3x3 footprint: X, Y in [-2.94, +2.94] — clean U-shaped notch leaves front stairs 100% OPEN!
    # =========================================================================
    # Rear main slab (Y in [-2.02, +2.94])
    hb.box("granite_moss",   0.0,  0.46, 0.06, 5.88, 4.96, 0.12, bevel=0.015)
    hb.box("granite_plinth", 0.0,  0.46, 0.30, 5.76, 4.84, 0.44, bevel=0.018)
    hb.box("granite_carved", 0.0,  0.46, 0.56, 5.86, 4.94, 0.08, bevel=0.014)
    # Front-left & front-right flanking wings (Y in [-2.94, -2.02], leaving X in [-0.90, +0.90] open for stairs!)
    for sgn in (-1.0, 1.0):
        wx_wing = sgn * 1.92  # spans [0.90..2.94] -> width 2.04
        hb.box("granite_moss",   wx_wing, -2.48, 0.06, 2.04, 0.92, 0.12, bevel=0.012)
        hb.box("granite_plinth", wx_wing, -2.48, 0.30, 1.98, 0.88, 0.44, bevel=0.014)
        hb.box("granite_carved", wx_wing, -2.48, 0.56, 2.02, 0.90, 0.08, bevel=0.012)

    # Beveled ashlar courses wrapping plinth sides (subtle depth variation for rich AO crevices!)
    def ashlar_edge(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(4, int(round(length / 0.52)))
        bl = length / n
        for row in (0, 1):
            rz = 0.21 + row * 0.20
            for i in range(n):
                tm = (i + 0.5) / n
                bump = rng.uniform(-0.008, 0.014)
                mk = "granite_carved" if (i + row) % 3 == 0 else "granite_plinth"
                if axis == 'X':
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, rz, bl - 0.018, 0.075, 0.185, bevel=0.010)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), rz, 0.075, bl - 0.018, 0.185, bevel=0.010)

    ashlar_edge(-2.86, -2.86, -1.04, -2.86, 'X', -1.0)
    ashlar_edge( 1.04, -2.86,  2.86, -2.86, 'X', -1.0)
    ashlar_edge(-2.86,  2.86,  2.86,  2.86, 'X', +1.0)
    ashlar_edge(-2.86, -2.86, -2.86,  2.86, 'Y', -1.0)
    ashlar_edge( 2.86, -2.86,  2.86,  2.86, 'Y', +1.0)

    # Courtyard Granite Flagstone Paving Grid (Z = 0.60, skipping open stair well!)
    for ix in range(10):
        for iy in range(10):
            fx = -2.475 + ix * 0.55
            fy = -2.475 + iy * 0.55
            if abs(fx) < 1.02 and fy < -2.02:
                continue
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.602, 0.525, 0.525, 0.022, bevel=0.006)

    # Grand 7-Step Front Entrance Staircase (X in [-0.90, +0.90], Y from -2.94 up to -2.02!)
    n_steps = 7
    stair_y0, stair_y1 = -2.94, -2.02
    dy_s = (stair_y1 - stair_y0) / n_steps
    dz_s = 0.60 / n_steps
    for s in range(n_steps):
        sy = stair_y0 + (s + 0.5) * dy_s
        sh = (s + 1) * dz_s
        hb.box("granite_carved" if s % 2 == 0 else "granite_plinth",
               0.0, sy, sh * 0.5, 1.80, dy_s + 0.015, sh, bevel=0.007)
    # Thick stepped cheek walls flanking the grand stairs + bottom/top square piers
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn * 1.00, -2.48, 0.34, 0.22, 1.00, 0.68, bevel=0.012)
        hb.box("granite_carved", sgn * 1.00, -2.48, 0.70, 0.26, 1.04, 0.06, bevel=0.010)
        hb.balustrade_pier(sgn * 1.00, -2.94, 0.0, width=0.28, height=0.72)
        hb.balustrade_pier(sgn * 1.00, -2.00, 0.60, width=0.28, height=0.46)

    # Classical Granite Balustrade Wrapping All 4 Terrace Edges (pausing cleanly for front stairs!)
    bz = 0.60
    # Front left & right runs (set slightly back from curb edge so hedge troughs sit nicely outside!)
    hb.balustrade_run(-2.78, -2.76, -1.04, -2.76, bz, height=0.38)
    hb.balustrade_run( 1.04, -2.76,  2.78, -2.76, bz, height=0.38)
    # Rear run + intermediate piers
    hb.balustrade_run(-2.78,  2.76, -0.92,  2.76, bz, height=0.38)
    hb.balustrade_run(-0.92,  2.76,  0.92,  2.76, bz, height=0.38)
    hb.balustrade_run( 0.92,  2.76,  2.78,  2.76, bz, height=0.38)
    # Left & Right runs + intermediate piers
    for sx_b in (-2.78, 2.78):
        hb.balustrade_run(sx_b, -2.76, sx_b, -0.92, bz, height=0.38)
        hb.balustrade_run(sx_b, -0.92, sx_b,  0.92, bz, height=0.38)
        hb.balustrade_run(sx_b,  0.92, sx_b,  2.76, bz, height=0.38)
        hb.balustrade_pier(sx_b, -0.92, bz, width=0.26, height=0.44)
        hb.balustrade_pier(sx_b,  0.92, bz, width=0.26, height=0.44)
    for px_c in (-2.78, 2.78):
        for py_c in (-2.76, 2.76):
            hb.balustrade_pier(px_c, py_c, bz, width=0.30, height=0.46)
    for px_r in (-0.92, 0.92):
        hb.balustrade_pier(px_r,  2.76, bz, width=0.26, height=0.44)
    for px_f in (-1.04, 1.04):
        hb.balustrade_pier(px_f, -2.76, bz, width=0.28, height=0.46)

    # Manicured Dark Boxwood Hedge Troughs framing front corners & sides (matching casino-spec.jpg!)
    hb.hedge_trough(-1.90, -2.52, 0.60, 1.24, 0.34, seed=101)
    hb.hedge_trough( 1.90, -2.52, 0.60, 1.24, 0.34, seed=102)
    hb.hedge_trough(-2.50, -0.20, 0.60, 0.34, 1.24, seed=103)
    hb.hedge_trough( 2.50, -0.20, 0.60, 0.34, 1.24, seed=104)

    # 4 Victorian Triple-Globe Terrace Street Lamps on Front Outer Corners & Bottom Stair Piers (ZERO marquee clip!)
    hb.victorian_lamp(-2.78, -2.76, 1.06, height_scale=1.00)
    hb.victorian_lamp( 2.78, -2.76, 1.06, height_scale=1.00)
    hb.victorian_lamp(-1.00, -2.94, 0.72, height_scale=0.86)
    hb.victorian_lamp( 1.00, -2.94, 0.72, height_scale=0.86)

    # =========================================================================
    # B. TWO-STORY DARK VEINED-MARBLE PALACE (pw=4.64, pd=3.44, Z=0.60..3.22)
    # =========================================================================
    by_c = 0.28  # Y in [-1.44, +2.00] -> spacious front terrace for portico & red carpet!
    pw, pd, ph = 4.64, 3.44, 2.52
    fy, ry = by_c - pd * 0.5, by_c + pd * 0.5   # fy = -1.44, ry = +2.00
    lx, rx = -pw * 0.5, pw * 0.5                 # lx = -2.32, rx = +2.32

    hb.box("marble_dark",    0.0, by_c, 0.60 + ph * 0.5, pw, pd, ph, bevel=0.018)
    # Lower granite plinth belt + subtle mid belt course (skipping where Breakout 03 sits!) + entablature cornice
    hb.box("granite_plinth", 0.0, by_c, 0.76, pw + 0.14, pd + 0.14, 0.32, bevel=0.014)
    hb.box("granite_carved", 0.0, by_c, 0.94, pw + 0.20, pd + 0.20, 0.06, bevel=0.008)
    hb.box("brass_aged",     0.0, by_c, 2.02, pw + 0.16, pd + 0.16, 0.055, bevel=0.006)
    hb.box("granite_carved", 0.0, by_c, 2.98, pw + 0.18, pd + 0.18, 0.12, bevel=0.010)
    hb.box("marble_dark",    0.0, by_c, 3.10, pw + 0.22, pd + 0.22, 0.14, bevel=0.012)
    hb.box("granite_carved", 0.0, by_c, 3.20, pw + 0.36, pd + 0.36, 0.10, bevel=0.012)

    # Fluted Tarnished-Brass Pilasters framing all 4 elevations!
    for px_f in (-2.16, -1.10, 1.10, 2.16):
        hb.fluted_pilaster(px_f, fy, 0.92, 2.98, rot_z=0.0, width=0.22, depth=0.085)
        hb.fluted_pilaster(px_f, ry, 0.92, 2.98, rot_z=math.pi, width=0.22, depth=0.085)
    for py_s in (-1.28, -0.34, 0.90, 1.84):
        hb.fluted_pilaster(lx, py_s, 0.92, 2.98, rot_z=-math.pi*0.5, width=0.22, depth=0.085)
        hb.fluted_pilaster(rx, py_s, 0.92, 2.98, rot_z= math.pi*0.5, width=0.22, depth=0.085)

    # Two Tiers of Tall Warm-Glowing Arched Palace Windows:
    # Front Facade (Y = -1.44): left & right outer bays (2 tiers) + grand Palladian upper center window!
    for wx_f in (-1.63, 1.63):
        hb.arched_window(wx_f, fy, 1.04, width=0.50, rect_h=0.54, rot_z=0.0)
        hb.arched_window(wx_f, fy, 2.16, width=0.46, rect_h=0.38, rot_z=0.0)
    # Grand Upper Center Window above marquee!
    hb.arched_window(0.0, fy, 2.14, width=0.84, rect_h=0.36, rot_z=0.0, arch_mat="brass_aged")

    # Left (-X) & Right (+X) Flanks: outer bays get 2 tiers of glowing arched windows;
    # center bay gets upper glowing window + UNOBSTRUCTED lower Breakout 03 Art Deco Occult Relief!
    for sx_w, rot_w in ((lx, -math.pi*0.5), (rx, math.pi*0.5)):
        for wy_s in (-0.81, 1.37):
            hb.arched_window(sx_w, wy_s, 1.04, width=0.46, rect_h=0.54, rot_z=rot_w)
            hb.arched_window(sx_w, wy_s, 2.16, width=0.44, rect_h=0.38, rot_z=rot_w)
        # Center bay upper arched window + clean framed Breakout 03 relief at Z = 1.48 (clear of pilasters & belt!)
        hb.arched_window(sx_w, by_c, 2.16, width=0.48, rect_h=0.38, rot_z=rot_w)
        hb.occult_relief_plaque(sx_w, by_c, 1.48, width=0.58, height=0.36, rot_z=rot_w, sconce_gap=0.11)

    # Rear Facade (+Y = +2.00): outer bays get 2 tiers of glowing windows + massive hero center Breakout 03 relief!
    for wx_r in (-1.63, 1.63):
        hb.arched_window(wx_r, ry, 1.04, width=0.50, rect_h=0.54, rot_z=math.pi)
        hb.arched_window(wx_r, ry, 2.16, width=0.46, rect_h=0.38, rot_z=math.pi)
    hb.arched_window(0.0, ry, 2.16, width=0.68, rect_h=0.38, rot_z=math.pi)
    hb.occult_relief_plaque(0.0, ry, 1.48, width=1.42, height=0.42, rot_z=math.pi)

    # =========================================================================
    # C. BREAKOUT 01: GRAND PORTICO, MARQUEE, 'CASINO' SIGN, RED CARPET & STANCHIONS!
    # =========================================================================
    # Twin pairs of grand fluted brass portico columns framing the central entrance
    for cx_p in (-0.98, -0.72, 0.72, 0.98):
        hb.box("granite_plinth", cx_p, fy - 0.14, 0.70, 0.22, 0.22, 0.20, bevel=0.008)
        hb.cyl("brass_aged",     cx_p, fy - 0.14, 1.84, 0.088, 0.078, 2.08, segs=12)
        hb.box("granite_carved", cx_p, fy - 0.14, 2.94, 0.24, 0.24, 0.14, bevel=0.008)

    # Recessed Varnished-Teak & Brass Double Palace Entrance Doors + Warm Arched Transoms
    hb.box("granite_carved", 0.0, fy - 0.05, 1.72, 1.08, 0.12, 0.09, bevel=0.008)
    for sgn in (-1.0, 1.0):
        hb.box("varnished_teak", sgn * 0.24, fy - 0.025, 1.16, 0.44, 0.05, 1.08, bevel=0.006)
        hb.box("window_warm",    sgn * 0.24, fy - 0.050, 1.32, 0.26, 0.018, 0.46, bevel=0.0)
        hb.box("brass_aged",     sgn * 0.24, fy - 0.060, 1.32, 0.018, 0.016, 0.46, bevel=0.002)
        hb.box("brass_aged",     sgn * 0.24, fy - 0.060, 1.32, 0.26, 0.016, 0.018, bevel=0.002)
        hb.box("brass_aged",     sgn * 0.08, fy - 0.068, 1.08, 0.024, 0.026, 0.18, bevel=0.003)  # brass door pull!

    # Projecting Forged-Iron & Tarnished-Brass Marquee Canopy + 4 Slender Columns + Wrought-Iron Cresting!
    mq_y0, mq_y1 = fy, fy - 0.90  # extends from -1.44 to -2.34! Wait: stop cleanly above top of stairs (-2.02)!
    mq_y1 = -2.06
    mq_yc = 0.5 * (mq_y0 + mq_y1)
    mq_d = abs(mq_y1 - mq_y0)
    mq_w = 2.02
    hb.box("iron_forged",    0.0, mq_yc, 1.88, mq_w, mq_d, 0.14, bevel=0.010)
    hb.box("brass_aged",     0.0, mq_yc, 1.97, mq_w + 0.06, mq_d + 0.06, 0.055, bevel=0.006)
    hb.box("brass_aged",     0.0, mq_yc, 1.80, mq_w + 0.04, mq_d + 0.04, 0.038, bevel=0.005)
    # Ornate wrought-iron roof cresting spikes clearly crowning ABOVE the CASINO marquee sign!
    for ix_cr in range(13):
        xc = -mq_w*0.46 + ix_cr * (mq_w*0.92 / 12.0)
        z_cr = 2.22 if abs(xc) < 0.78 else 2.07
        hb.cyl("iron_forged", xc, mq_y1 - 0.015, z_cr, 0.010, 0.004, 0.14, segs=5)
        if ix_cr % 2 == 0:
            hb.sphere("brass_aged", xc, mq_y1 - 0.015, z_cr + 0.075, 0.016, segs=7, rings=5)
    # Recessed warm soffit downlights under marquee
    for sx_d in (-0.52, 0.0, 0.52):
        hb.sphere("lantern_glow", sx_d, mq_yc - 0.05, 1.785, 0.038, sz=0.55, segs=10, rings=6)
    # 4 Slender Fluted Iron/Brass Marquee Support Columns
    for sx_c in (-0.88, -0.44, 0.44, 0.88):
        cy_col = mq_y1 + 0.08
        if abs(sx_c) > 0.6:
            hb.box("granite_plinth", sx_c, cy_col, 0.68, 0.15, 0.15, 0.16, bevel=0.006)
            hb.cyl("iron_forged",    sx_c, cy_col, 1.28, 0.042, 0.038, 1.06, segs=10)
            hb.cyl("brass_aged",     sx_c, cy_col, 1.76, 0.058, 0.042, 0.09, segs=10)
    # Twin Hanging Warm Brass Carriage Lanterns under Portico!
    hb.wall_sconce(-0.62, fy - 0.08, 1.38, rot_z=0.0)
    hb.wall_sconce( 0.62, fy - 0.08, 1.38, rot_z=0.0)

    # HERO GLOWING 3D 'CASINO' BLOCK LETTERING across front marquee fascia!
    hb.box("iron_forged", 0.0, mq_y1 - 0.02, 2.02, 1.48, 0.06, 0.27, bevel=0.006)
    hb.box("brass_aged",  0.0, mq_y1 - 0.035, 2.15, 1.52, 0.075, 0.032, bevel=0.004)
    hb.box("brass_aged",  0.0, mq_y1 - 0.035, 1.89, 1.52, 0.075, 0.032, bevel=0.004)
    hb.casino_letters_3d(0.0, mq_y1 - 0.062, 2.02, height=0.19, depth=0.045)

    # Crimson Velvet Red Carpet with Brass Trim Cascading down ALL 7 Stair Treads & Risers!
    cw = 0.72
    # Portico flat apron from door (-1.44) to top stair (-2.02)
    hb.box("crimson_velvet", 0.0, -1.73, 0.616, cw, 0.60, 0.018, bevel=0.004)
    for sgn in (-1.0, 1.0):
        hb.box("brass_aged", sgn * (cw*0.5 - 0.018), -1.73, 0.618, 0.032, 0.60, 0.020, bevel=0.003)
    # Cascading stair carpet steps matching exact stair geometry
    for s in range(n_steps):
        sy = stair_y0 + (s + 0.5) * dy_s
        z_top_s = (s + 1) * dz_s
        z_prev = s * dz_s
        # Tread strip
        hb.box("crimson_velvet", 0.0, sy, z_top_s + 0.009, cw, dy_s + 0.022, 0.018, bevel=0.003)
        # Riser strip
        hb.box("crimson_velvet", 0.0, sy - dy_s*0.5 - 0.006, 0.5*(z_top_s + z_prev), cw, 0.018, dz_s + 0.012, bevel=0.002)
        for sgn in (-1.0, 1.0):
            hb.box("brass_aged", sgn * (cw*0.5 - 0.016), sy, z_top_s + 0.011, 0.028, dy_s + 0.022, 0.018, bevel=0.002)

    # Turned Brass Stanchions + Draped Crimson-Velvet Catenary Ropes flanking Red Carpet down open stairs!
    stanchion_pts = [(-0.46, -1.56, 0.61), (-0.46, -1.96, 0.61), (-0.46, -2.42, 0.343), (-0.46, -2.84, 0.086)]
    for sgn in (-1.0, 1.0):
        pts_s = [(sgn * abs(x), y, z) for (x, y, z) in stanchion_pts]
        for (sx_st, sy_st, sz_st) in pts_s:
            hb.lathe("brass_aged", sx_st, sy_st, sz_st, [(0.052, 0.0), (0.044, 0.025), (0.016, 0.055), (0.016, 0.255), (0.028, 0.285)], segs=8)
        for i_r in range(len(pts_s) - 1):
            a = Vector(pts_s[i_r]) + Vector((0, 0, 0.24))
            b = Vector(pts_s[i_r + 1]) + Vector((0, 0, 0.24))
            rope = [a.lerp(b, k / 8.0) - Vector((0, 0, 0.075 * math.sin(math.pi * k / 8.0))) for k in range(9)]
            hb.tube("crimson_velvet", rope, radius=0.014, segs=6)

    # Grand Triangular Classical Front Pediment (Z = 3.22..4.10) with Sculpted All-Seeing Eye Medallion!
    ped_hw, ped_z0, ped_z1 = 1.48, 3.22, 4.08
    hb.tri_prism("marble_dark", (-ped_hw, ped_z0), (ped_hw, ped_z0), (0.0, ped_z1), depth=0.38, center=fy - 0.08, axis='Y')
    hb.tri_prism("carved_recess", (-ped_hw*0.80, ped_z0 + 0.07), (ped_hw*0.80, ped_z0 + 0.07), (0.0, ped_z1 - 0.14), depth=0.40, center=fy - 0.09, axis='Y')
    # Molded raking stone cornices
    rake_len = math.hypot(ped_hw + 0.10, ped_z1 - ped_z0 + 0.04)
    rake_ang = math.atan2(ped_z1 - ped_z0, ped_hw)
    hb.box("granite_carved", 0.0, fy - 0.14, ped_z0 + 0.02, ped_hw*2.18, 0.36, 0.11, bevel=0.010)
    hb.box("granite_carved", -ped_hw*0.51, fy - 0.14, 0.5*(ped_z0+ped_z1) + 0.02, rake_len, 0.38, 0.12, rot=(0, -rake_ang, 0), bevel=0.010)
    hb.box("granite_carved",  ped_hw*0.51, fy - 0.14, 0.5*(ped_z0+ped_z1) + 0.02, rake_len, 0.38, 0.12, rot=(0,  rake_ang, 0), bevel=0.010)
    # Sculpted 3D All-Seeing Eye + brass scrollwork inside pediment tympanum!
    hb.sculpted_eye_sunburst(0.0, fy - 0.295, ped_z0 + 0.34, scale=1.35, rot_z=0.0, n_rays=16, ray_len=0.20)
    for sgn in (-1.0, 1.0):
        scroll = [(sgn*(0.32 + 0.56*k/8.0), fy - 0.295, ped_z0 + 0.20 + 0.10*math.sin(k*math.pi*0.35)) for k in range(9)]
        hb.tube("brass_aged", scroll, radius=0.016, segs=6)

    # =========================================================================
    # D. ROOFLINE PARAPET BALUSTRADE + BREAKOUT 02: VERDIGRIS MANSARD & PYRAMID LANTERN!
    # =========================================================================
    rz_p = 3.24
    # Front parapet pauses behind grand pediment (|X| > 1.48)
    hb.balustrade_run(-2.34, fy - 0.06, -1.48, fy - 0.06, rz_p, height=0.28, spacing=0.14)
    hb.balustrade_run( 1.48, fy - 0.06,  2.34, fy - 0.06, rz_p, height=0.28, spacing=0.14)
    hb.balustrade_run(-2.34, ry + 0.06,  2.34, ry + 0.06, rz_p, height=0.28, spacing=0.15)
    hb.balustrade_run(lx - 0.06, fy - 0.06, lx - 0.06, ry + 0.06, rz_p, height=0.28, spacing=0.15)
    hb.balustrade_run(rx + 0.06, fy - 0.06, rx + 0.06, ry + 0.06, rz_p, height=0.28, spacing=0.15)
    for cx_rp in (-2.34, 2.34):
        for cy_rp in (fy - 0.06, ry + 0.06):
            hb.balustrade_pier(cx_rp, cy_rp, rz_p, width=0.24, height=0.34)

    # Curved Lofted Oxidized Verdigris-Copper Mansard Roof (Z = 3.24..3.96)
    mansard_rings = [
        (3.24, 2.26, 1.66),
        (3.48, 2.16, 1.56),
        (3.74, 1.98, 1.38),
        (3.96, 1.62, 1.12),
    ]
    for i in range(len(mansard_rings) - 1):
        z0_m, hx0, hy0 = mansard_rings[i]
        z1_m, hx1, hy1 = mansard_rings[i + 1]
        hb.quad_pyramid_frustum("verdigris_copper", 0.0, by_c, z0_m, z1_m, hx0, hy0, hx1, hy1, smooth=False)
    # Flat upper copper deck collar
    hb.box("verdigris_copper", 0.0, by_c, 3.96, 3.24, 2.24, 0.05, bevel=0.010)
    # Raised standing-seam copper ribs down front/back & side mansard slopes (skip outermost to prevent double hip edge!)
    for ix_r in range(1, 10):
        u = -0.92 + ix_r * (1.84 / 10.0)
        for sy_r in (-1.0, 1.0):
            pts_r = [(u * hx, by_c + sy_r * hy, z_r + 0.025) for (z_r, hx, hy) in mansard_rings]
            hb.tube("brass_aged" if ix_r == 5 else "verdigris_copper", pts_r, radius=0.016, segs=5)
    for iy_r in range(1, 6):
        v = -0.84 + iy_r * (1.68 / 6.0)
        for sx_r in (-1.0, 1.0):
            pts_r = [(sx_r * hx, by_c + v * hy, z_r + 0.025) for (z_r, hx, hy) in mansard_rings]
            hb.tube("brass_aged" if iy_r == 3 else "verdigris_copper", pts_r, radius=0.016, segs=5)
    # Diagonal heavy corner hip ridges on mansard
    for sx_h in (-1.0, 1.0):
        for sy_h in (-1.0, 1.0):
            pts_h = [(sx_h * hx, by_c + sy_h * hy, z_r + 0.032) for (z_r, hx, hy) in mansard_rings]
            hb.tube("brass_aged", pts_h, radius=0.030, segs=7)

    # HERO BREAKOUT 02: ILLUMINATED AMBER PYRAMIDAL ROOF LANTERN + 3D ALL-SEEING EYE CAPSTONE!
    pz0 = 3.96
    p_hw = 0.88
    # Stepped tarnished-brass base collar
    hb.box("brass_aged", 0.0, by_c, pz0 + 0.06, p_hw*2.18, p_hw*2.18, 0.12, bevel=0.012)
    hb.box("brass_aged", 0.0, by_c, pz0 + 0.15, p_hw*2.02, p_hw*2.02, 0.07, bevel=0.008)
    # Illuminated Amber Stained-Glass Lower Frustum (Z = 4.14..4.58)
    gz0_p, gz1_p = pz0 + 0.18, pz0 + 0.62
    hw0_p, hw1_p = p_hw * 0.96, p_hw * 0.50
    hb.quad_pyramid_frustum("pyramid_glass", 0.0, by_c, gz0_p, gz1_p, hw0_p, hw0_p, hw1_p, hw1_p, smooth=False)
    # Tarnished-Brass Hip Ribs & Fine Stained-Glass Mullion Lattice across all 4 sloped faces!
    for sx_p in (-1.0, 1.0):
        for sy_p in (-1.0, 1.0):
            hb.tube("brass_aged", [
                (sx_p*hw0_p, by_c + sy_p*hw0_p, gz0_p),
                (sx_p*hw1_p, by_c + sy_p*hw1_p, gz1_p),
            ], radius=0.026, segs=6)
    for frac in (0.33, 0.66):
        z_m = gz0_p + (gz1_p - gz0_p) * frac
        hw_m = hw0_p + (hw1_p - hw0_p) * frac + 0.010
        hb.tube("brass_aged", [
            (-hw_m, by_c - hw_m, z_m), ( hw_m, by_c - hw_m, z_m),
            ( hw_m, by_c + hw_m, z_m), (-hw_m, by_c + hw_m, z_m),
        ], radius=0.013, segs=5, closed=True)
    for m_u in (-0.50, 0.0, 0.50):
        for rot_i in range(4):
            ang = rot_i * math.pi * 0.5
            c, sn = math.cos(ang), math.sin(ang)
            def pl(lx_l, ly_l, lz_l):
                return (lx_l*c - ly_l*sn, by_c + lx_l*sn + ly_l*c, lz_l)
            hb.tube("brass_aged", [pl(m_u*hw0_p, -hw0_p - 0.008, gz0_p), pl(m_u*hw1_p, -hw1_p - 0.008, gz1_p)], radius=0.012, segs=5)
    # Solid Tarnished-Brass Upper Capstone Pyramid (Z = 4.58..5.04) with 3D Sculpted All-Seeing Eye on ALL 4 Sloped Faces!
    cz0_p, cz1_p = gz1_p, gz1_p + 0.44
    hb.box("brass_aged", 0.0, by_c, cz0_p, hw1_p*2.14, hw1_p*2.14, 0.045, bevel=0.006)
    hb.quad_pyramid_frustum("brass_aged", 0.0, by_c, cz0_p, cz1_p, hw1_p*1.04, hw1_p*1.04, 0.0, 0.0, smooth=False)
    # Negative rotation around +X tilts the -Y face UPWARD so the Eye lies 100% flush facing outward & skyward!
    slope_tilt = -math.atan2(hw1_p*1.04, cz1_p - cz0_p)
    for rot_i in range(4):
        ang = rot_i * math.pi * 0.5
        c, sn = math.cos(ang), math.sin(ang)
        # Eye sits halfway up the sloped brass capstone face, slightly proud along the outward face normal!
        frac_h = 0.38
        r_face = hw1_p * 1.04 * (1.0 - frac_h) + 0.018
        ex = 0.0*c - (-r_face)*sn
        ey = by_c + 0.0*sn + (-r_face)*c
        ez = cz0_p + (cz1_p - cz0_p) * frac_h + 0.012
        hb.sculpted_eye_sunburst(ex, ey, ez, scale=0.88, rot_z=ang, rot_x=slope_tilt, n_rays=12, ray_len=0.14)

    mesh = bpy.data.meshes.new("Casino_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Casino_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_casino(obj, mats, tex_size=2048):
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
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0020, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"Casino UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("CasinoBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("CasinoBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
        ao_n.inputs['Distance'].default_value = 1.15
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
    dielectric_spec = gloss * 0.36
    metal_spec = np.power(np.clip(base_lin[:, :, :3], 0.0, 1.0), 1.0 / 2.2) * (0.35 + 0.65 * gloss)
    spec_rgb = np.clip((dielectric_spec * (1.0 - m_ch) + metal_spec * m_ch) * (0.35 + 0.65 * ao_val), 0.0, 0.94)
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

    p_albedo = save_clean_webp(albedo_out, "casino-albedo.webp",   quality=92)
    p_normal = save_clean_webp(norm_out,   "casino-normal.webp",   quality=96)
    p_spec   = save_clean_webp(spec_out,   "casino-spec.webp",     quality=88)
    p_emiss  = save_clean_webp(em_out,     "casino-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    # Apply baked material & render transparent icon + hero preview + 3 macro breakout close-ups!
    baked_mat = bpy.data.materials.new("Casino_Baked_PBR")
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
    bsdf.inputs['Emission Strength'].default_value = 2.6
    obj.data.materials.clear()
    obj.data.materials.append(baked_mat)

    col = bpy.context.collection
    def add_l(name, ltype, energy, color, loc, rot_deg, size=6.0):
        ld = bpy.data.lights.new(name=name, type=ltype)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, 'size') and ltype == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)

    add_l("Studio_Sun",  'SUN',  3.5, (1.00, 0.93, 0.82), (8.0, -9.5, 11.0), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 380.0, (0.72, 0.84, 0.96), (-9.0, -4.5, 7.0), (62, 0, -68), size=8.0)
    add_l("Studio_Rim",  'AREA', 280.0, (1.00, 0.84, 0.64), (3.5, 9.0, 6.5),  (118, 0, 15), size=6.0)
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

    cam_data = bpy.data.cameras.new("CasinoCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 8.40
    cam_obj = bpy.data.objects.new("CasinoCam", cam_data)
    col.objects.link(cam_obj)
    icon_center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.46))
    cam_pos = icon_center + Vector((-6.2, -7.2, 5.2)).normalized() * 16.0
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
    icon_path = os.path.join(ICONS_DIR, "icon-casino.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 2. Hero 3/4 Preview matching casino-spec.jpg angle!
    cam_data.type = 'PERSP'
    cam_data.lens = 38.0
    cam_obj.location = Vector((-6.65, -7.85, 5.65))
    cam_obj.rotation_euler = (Vector((0.0, 0.15, 2.05)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "casino_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 3. Breakout 01 Macro Close-Up (Grand Portico, 'CASINO' Marquee, Open 7-Step Stairs, Red Carpet & Stanchions!)
    cam_data.lens = 40.0
    cam_obj.location = Vector((-2.15, -5.85, 2.25))
    cam_obj.rotation_euler = (Vector((0.0, -2.05, 1.15)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "casino_portico_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 4. Breakout 02 Macro Close-Up (Pyramidal Roof Lantern & 3D Eye Capstone!)
    cam_data.lens = 50.0
    cam_obj.location = Vector((-2.45, -2.55, 5.35))
    cam_obj.rotation_euler = (Vector((0.0, 0.28, 4.48)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "casino_pyramid_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 5. Breakout 03 Macro Close-Up (Art Deco Occult Relief on Left Flank!)
    cam_data.lens = 48.0
    cam_obj.location = Vector((-4.85, -0.45, 1.85))
    cam_obj.rotation_euler = (Vector((-2.32, 0.28, 1.48)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "casino_relief_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "casino.blend")
    glb_path   = os.path.join(BLENDER_DIR, "casino.glb")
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
            "name": "casino_baked_hero", "id": "casino_baked_hero", "uniqueId": 4701,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.76, 0.74, 0.72],
            "specular": [0.90, 0.90, 0.90],
            "emissive": [1.0, 0.90, 0.74],
            "specularPower": 42,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("casino-albedo.webp",   level=1.0),
            "bumpTexture":     tex_slot("casino-normal.webp",   level=0.90),
            "specularTexture": tex_slot("casino-spec.webp",     level=1.0),
            "emissiveTexture": tex_slot("casino-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "casino_hero_baked", "id": "casino_hero_baked", "uniqueId": 4702, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "casino_baked_hero", "materialUniqueId": 4701,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "casino.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO CASINO v2 (1:1 Concept) -> casino.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_casino_geometry(mats)
    apply_island_weathering(obj, mats, "casino")
    bake_and_export_casino(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
