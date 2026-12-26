"""Coastal Flora & Geology Pack (nature-pack.babylon — 15 Hardware-Instanced Prototypes, 1 Shared 2K Cycles Atlas!)
Exact 1:1 Match to assets/concepts/nature-spec.png!

Exports 15 cleanly grounded local-origin prototypes inside game/public/art/challenge/models/nature-pack.babylon,
all sharing ONE single 2048x2048 Cycles-baked PBR material (nature-albedo/normal/spec/emissive.webp):
  1-3. nature-proto-palm-0..2     (Curved ringed-bark coconut palms with arched pinnate leaflet fronds & coconuts)
  4-5. nature-proto-cypress-0..1  (Sculptural dark Mediterranean flame cypress & twin coastal cypress)
    6. nature-proto-banyan-0      (Gnarled ancient Mediterranean olive/banyan tree with spreading mossy roots)
  7-8. nature-proto-bush-0..1     (Spiky coastal agave/rosemary & muted-blossom Mediterranean oleander shrub)
 9-11. nature-proto-rock-0..2     (Stratified damp tidal basalt headlands; rock-2 includes Breakout 03 Ancient Mossy Eye Monolith!)
   12. nature-proto-driftwood-0   (Gnarled salt-bleached coastal driftwood log with twisting branches)
13-15. nature-proto-beach-0..2    (Old-money Mediterranean striped beach umbrella + varnished teak loungers + brass table)

All geometry uses CW left-handed winding (pos === 0, sideOrientation === 1) and moody coastal calibration.
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Deep Moody Coastal Mediterranean Palette!)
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

    def add_noise(nodes, links, vec_out, scale, detail=9.0, rough=0.68, dist=0.0):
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.45, dist=0.022):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Weathered Ringed Palm Bark, Gnarled Olive/Cypress Bark & Salt-Bleached Driftwood
    for bname, c0, c1, c2, wave_dir, wave_sc, rough, b_str in (
        ("palm_bark",      (0.068, 0.052, 0.036), (0.165, 0.128, 0.088), (0.270, 0.215, 0.150), 'Z', 10.0, 0.88, 0.58),
        ("olive_bark",     (0.048, 0.044, 0.036), (0.118, 0.106, 0.086), (0.205, 0.185, 0.150), 'X',  5.5, 0.90, 0.62),
        ("driftwood_pale", (0.135, 0.125, 0.105), (0.265, 0.245, 0.205), (0.400, 0.370, 0.315), 'X',  8.0, 0.86, 0.54),
        ("coconut_shell",  (0.045, 0.024, 0.011), (0.115, 0.062, 0.028), (0.195, 0.110, 0.052), 'Z',  4.0, 0.78, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(bname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 5.5, detail=9.0, rough=0.72, dist=0.35)
        wav = nodes.new('ShaderNodeTexWave')
        wav.wave_type = 'BANDS'
        wav.bands_direction = wave_dir
        wav.inputs['Scale'].default_value = wave_sc
        wav.inputs['Distortion'].default_value = 4.5
        wav.inputs['Detail'].default_value = 5.0
        links.new(tc.outputs['Object'], wav.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.42
        links.new(n1.outputs['Fac'], mf.inputs['A'])
        links.new(wav.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=b_str, dist=0.024)

    # 2. Deep Moody Mediterranean Coastal Foliage (ZERO neon bright lime plastic!)
    for fname, c0, c1, c2, rough, b_str in (
        ("palm_frond_dark", (0.026, 0.062, 0.022), (0.062, 0.128, 0.040), (0.118, 0.198, 0.062), 0.62, 0.36),
        ("palm_frond_mid",  (0.036, 0.078, 0.025), (0.088, 0.162, 0.048), (0.165, 0.242, 0.078), 0.58, 0.34),
        ("cypress_deep",    (0.016, 0.042, 0.020), (0.036, 0.082, 0.034), (0.068, 0.130, 0.052), 0.80, 0.52),
        ("cypress_mid",     (0.024, 0.056, 0.024), (0.052, 0.106, 0.042), (0.095, 0.162, 0.064), 0.78, 0.48),
        ("olive_sage",      (0.044, 0.074, 0.044), (0.098, 0.145, 0.085), (0.168, 0.215, 0.132), 0.74, 0.46),
        ("olive_dark",      (0.026, 0.052, 0.028), (0.064, 0.108, 0.054), (0.118, 0.165, 0.088), 0.76, 0.46),
        ("agave_bluegreen", (0.032, 0.076, 0.062), (0.074, 0.148, 0.116), (0.138, 0.222, 0.174), 0.56, 0.30),
        ("shrub_leaf",      (0.026, 0.062, 0.026), (0.062, 0.122, 0.046), (0.115, 0.185, 0.072), 0.70, 0.42),
        ("bloom_ivory",     (0.320, 0.295, 0.240), (0.500, 0.465, 0.385), (0.640, 0.595, 0.500), 0.72, 0.24),
        ("bloom_coral",     (0.240, 0.090, 0.078), (0.420, 0.165, 0.135), (0.560, 0.245, 0.195), 0.70, 0.24),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=9.0, rough=0.70, dist=0.25)
        n2 = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=5.0, rough=0.72)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.35
        links.new(n1.outputs['Fac'], mf.inputs['A'])
        links.new(n2.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.22, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=b_str, dist=0.018)

    # 3. Damp Tidal Basalt, Weathered Mossy Limestone & Carved Ancient Monolith Stone (Breakout 03!)
    for rname, c0, c1, c2, mossy_h, b_str in (
        ("basalt_damp",    (0.055, 0.058, 0.056), (0.128, 0.132, 0.122), (0.225, 0.225, 0.205), 0.42, 0.68),
        ("limestone_rock", (0.105, 0.102, 0.086), (0.235, 0.222, 0.184), (0.370, 0.348, 0.290), 0.38, 0.60),
        ("monolith_stone", (0.115, 0.122, 0.095), (0.245, 0.248, 0.195), (0.375, 0.370, 0.295), 0.48, 0.54),
        ("carved_glyph",   (0.025, 0.036, 0.024), (0.048, 0.068, 0.042), (0.082, 0.102, 0.065), 0.00, 0.50),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(rname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=10.0, rough=0.72, dist=0.35)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 6.5
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.32
        links.new(nb.outputs['Fac'], mf.inputs['A'])
        links.new(vr.outputs['Distance'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.54, c1), (0.86, c2)])
        col_out = rp.outputs['Color']
        if mossy_h > 0.0:
            sz = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sz.inputs['Vector'])
            mrm = nodes.new('ShaderNodeMapRange')
            mrm.clamp = True
            mrm.inputs['From Min'].default_value = 0.00
            mrm.inputs['From Max'].default_value = mossy_h
            mrm.inputs['To Min'].default_value = 0.72
            mrm.inputs['To Max'].default_value = 0.0
            links.new(sz.outputs['Z'], mrm.inputs['Value'])
            wm = nodes.new('ShaderNodeMix')
            wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.038, 0.065, 0.032, 1.0)
            links.new(mrm.outputs['Result'], wm.inputs['Factor'])
            links.new(col_out, wm.inputs['A'])
            col_out = wm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.76
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=b_str, dist=0.026)

    # 4. Old-Money Mediterranean Beach Umbrella & Teak Lounger Materials (matching pier/cafe/house!)
    for mname, c0, c1, c2, rough, met in (
        ("teak_lounger",    (0.075, 0.038, 0.018), (0.165, 0.088, 0.042), (0.265, 0.148, 0.072), 0.48, 0.0),
        ("canvas_cream",    (0.320, 0.305, 0.260), (0.500, 0.478, 0.415), (0.630, 0.600, 0.530), 0.86, 0.0),
        ("canvas_navy",     (0.035, 0.068, 0.128), (0.072, 0.130, 0.228), (0.120, 0.198, 0.320), 0.86, 0.0),
        ("canvas_terra",    (0.180, 0.062, 0.038), (0.350, 0.128, 0.076), (0.480, 0.195, 0.118), 0.86, 0.0),
        ("canvas_emerald",  (0.028, 0.095, 0.078), (0.065, 0.185, 0.150), (0.115, 0.265, 0.215), 0.86, 0.0),
        ("brass_aged",      (0.240, 0.160, 0.050), (0.560, 0.400, 0.140), (0.760, 0.580, 0.220), 0.28, 0.88),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.66)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.28, dist=0.010)

    return mats


# ---------------------------------------------------------------------------
# 2. Sculpted Botanical & Geological BMesh Builder
# ---------------------------------------------------------------------------
class NatureBuilder:
    def __init__(self, mats):
        self.mats = mats
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.bm = bmesh.new()

    def _add(self, b2, mat_key, smooth=True):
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            lim = min(bevel, sx * 0.28, sy * 0.28, sz * 0.28)
            if lim > 1e-4:
                bmesh.ops.bevel(b2, geom=b2.edges[:], offset=lim, segments=1, affect='EDGES', clamp_overlap=True)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=10, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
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

    def tube(self, mk, pts, radius=0.04, segs=7, smooth=True, closed=False):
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

    def pointed_blade(self, mk, p_base, dir_vec, side_vec, up_vec, length=0.55, width=0.11, droop=0.14, thick=0.014):
        """Sculpted pointed botanical leaflet / agave blade with true 3D V-rib thickness (double-sided solid!)."""
        d = Vector(dir_vec).normalized()
        s = Vector(side_vec).normalized()
        u = Vector(up_vec).normalized()
        b = Vector(p_base)
        p1 = b + d * (length * 0.36) + u * (droop * 0.22)
        p2 = b + d * (length * 0.72) - u * (droop * 0.18)
        pt = b + d * length - u * droop

        b2 = bmesh.new()
        # Top diamond-ribbed blade + slightly thinner underside -> solid closed leaflet, never invisible from below!
        def ring_at(p, hw, dz_center):
            return [
                b2.verts.new(p - s * hw),
                b2.verts.new(p + u * dz_center),
                b2.verts.new(p + s * hw),
                b2.verts.new(p - u * (thick * 0.55)),
            ]
        vb = b2.verts.new(b)
        r1 = ring_at(p1, width * 0.52, thick)
        r2 = ring_at(p2, width * 0.38, thick * 0.8)
        vt = b2.verts.new(pt)
        for k in range(4):
            nk = (k + 1) % 4
            b2.faces.new((vb, r1[nk], r1[k]))
            b2.faces.new((r1[k], r1[nk], r2[nk], r2[k]))
            b2.faces.new((r2[k], r2[nk], vt))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)

    def foliage_tuft(self, mk, cx, cy, cz, rad=0.35, sx=1.0, sy=1.0, sz=1.0, seed=1, subdiv=2):
        """Organic displaced jagged botanical foliage cluster (never a smooth bowling-ball sphere!)."""
        rng = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=subdiv, radius=rad)
        for v in b2.verts:
            p = v.co
            n = math.sin(p.x * 9.0 + seed) * math.cos(p.y * 8.5 - seed * 0.7) * math.sin(p.z * 7.5 + seed * 1.3)
            disp = 1.0 + 0.24 * n + rng.uniform(-0.10, 0.10)
            v.co = Vector((p.x * sx * disp, p.y * sy * disp, p.z * sz * disp)) + Vector((cx, cy, cz))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)

    def craggy_rock(self, mk, cx, cy, cz, sx=1.0, sy=0.85, sz=0.65, rot=(0, 0, 0), seed=7):
        """High-detail stratified angular coastal basalt / limestone rock outcrop with crisp geological strata ledges!"""
        rng = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=3, radius=0.62)
        rot_m = Euler(rot, 'XYZ').to_matrix()
        for v in b2.verts:
            p = v.co.copy()
            # Multi-scale stratified horizontal geological ledges + chiseled volcanic fracture planes
            step_z = math.floor(p.z * 7.5 + 0.5) / 7.5
            strata = 0.14 * math.sin(step_z * 16.0 + seed) + 0.06 * math.cos(p.z * 24.0 - seed)
            fract = 0.16 * math.cos(p.x * 4.8 + p.y * 4.1 + seed) + 0.08 * math.sin(p.x * 9.5 - p.y * 8.2 + seed)
            crag = rng.uniform(-0.035, 0.035)
            z_mod = p.z * (0.38 if p.z < 0 else 1.06)
            q = Vector((p.x * (1.0 + fract + strata + crag) * sx,
                        p.y * (1.0 + fract - strata * 0.6 + crag) * sy,
                        z_mod * (1.0 + fract * 0.55) * sz))
            v.co = (rot_m @ q) + Vector((cx, cy, cz))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def leaf_spray(self, mk, cx, cy, cz, radius=0.45, n_leaves=9, leaf_len=0.28, leaf_w=0.11, seed=11):
        """Airy Mediterranean 3D layered botanical leaf spray (real angled pointed leaves — zero bowling-ball blobs!)."""
        rng = random.Random(seed)
        # Compact shaded inner foliage core tucked inside the spray
        self.foliage_tuft(mk, cx, cy, cz, rad=radius * 0.42, sx=1.15, sy=1.12, sz=0.72, seed=seed, subdiv=1)
        for k in range(n_leaves):
            a = 2.0 * math.pi * k / n_leaves + rng.uniform(-0.28, 0.28)
            elev = rng.uniform(-0.18, 0.62)
            r_off = radius * rng.uniform(0.18, 0.52)
            p_b = Vector((cx + math.cos(a)*r_off, cy + math.sin(a)*r_off, cz + elev*radius*0.42))
            d = Vector((math.cos(a), math.sin(a), elev + 0.15)).normalized()
            s = Vector((-math.sin(a), math.cos(a), 0.0))
            u = s.cross(d).normalized()
            self.pointed_blade(mk, p_b, d, s, u,
                               length=leaf_len * rng.uniform(0.80, 1.25),
                               width=leaf_w * rng.uniform(0.82, 1.20),
                               droop=0.07, thick=0.014)

    def finalize_object(self, name, world_loc=(0, 0, 0)):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mk in self.mat_list:
            mesh.materials.append(self.mats[mk])
        obj = bpy.data.objects.new(name, mesh)
        obj.location = world_loc
        bpy.context.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# 3. Sculpt All 15 Coastal Nature Prototypes (1:1 Match to nature-spec.png!)
# ---------------------------------------------------------------------------
def build_palm(mats, name, height, curve_x, curve_y, n_fronds, seed, world_loc):
    """Breakout 01: Curved Ringed-Bark Coconut Palm with Flared Roots, Coconuts & Arched Pinnate Fronds!"""
    nb = NatureBuilder(mats)
    rng = random.Random(seed)
    n_seg = 12
    pts = []
    for i in range(n_seg + 1):
        t = i / n_seg
        x = math.sin(t * math.pi * 0.78) * curve_x
        y = math.sin(t * math.pi * 0.78) * curve_y
        z = -0.10 + t * (height + 0.10)
        pts.append((x, y, z))

    # Ringed fibrous tapered palm trunk with stepped botanical growth rings!
    def palm_rad(t):
        base_flare = 0.25 * math.exp(-t * 9.0)
        taper = 0.175 - t * 0.072
        ring_ridge = 0.015 * math.sin(t * math.pi * 24.0)
        return max(0.085, taper + base_flare + ring_ridge)
    nb.tube("palm_bark", pts, radius=palm_rad, segs=10, smooth=True)

    # Flared spreading coastal root buttresses gripping ground (Breakout 01!)
    for k in range(7):
        ra = 2.0 * math.pi * k / 7.0 + rng.uniform(-0.22, 0.22)
        r_pts = [
            (math.cos(ra) * 0.12, math.sin(ra) * 0.12, 0.28),
            (math.cos(ra) * 0.30, math.sin(ra) * 0.30, 0.06),
            (math.cos(ra) * 0.48, math.sin(ra) * 0.48, -0.10),
        ]
        nb.tube("palm_bark", r_pts, radius=lambda t: 0.055 * (1.0 - 0.55 * t), segs=6)

    top = Vector(pts[-1])
    # Fibrous palm crownshaft bulb
    nb.sphere("palm_bark", top.x, top.y, top.z - 0.06, 0.16, sx=1.0, sy=1.0, sz=1.25, segs=10, rings=7)

    # Cluster of 6 hanging weathered coconuts tucked right beneath the crown!
    for c in range(6):
        ca = 2.0 * math.pi * c / 6.0 + seed * 0.4
        cr = 0.18 + (c % 2) * 0.04
        nb.sphere("coconut_shell", top.x + math.cos(ca)*cr, top.y + math.sin(ca)*cr, top.z - 0.14 - (c % 2)*0.07,
                  0.105, sx=0.88, sy=0.88, sz=1.18, segs=9, rings=6, rot=(0.25*math.sin(ca), -0.25*math.cos(ca), ca))

    # Graceful Arching Pinnate Palm Fronds (curved rachis + 14 individual pointed leaflets per frond!)
    for k in range(n_fronds):
        tier = 0 if k < (n_fronds * 2) // 3 else 1
        a = (2.0 * math.pi * k / n_fronds) + tier * 0.32 + rng.uniform(-0.12, 0.12)
        reach = (1.72 if tier == 0 else 1.32) * rng.uniform(0.92, 1.08)
        lift = (0.48 if tier == 0 else 0.78) * rng.uniform(0.92, 1.08)
        droop_end = -0.58 if tier == 0 else -0.16
        radial = Vector((math.cos(a), math.sin(a), 0.0))
        tangent = Vector((-math.sin(a), math.cos(a), 0.0))

        # 6-point gracefully arching central frond rachis
        r_pts = []
        for s in range(6):
            u = s / 5.0
            hz = math.sin(u * math.pi * 0.72) * lift + (u ** 2.1) * droop_end
            r_pts.append(top + radial * (u * reach) + Vector((0, 0, hz)))
        nb.tube("palm_frond_dark", r_pts, radius=lambda t: 0.032 * (1.0 - 0.72 * t), segs=5)

        # Paired angled pinnate palm leaflets sweeping outward & drooping downward along the rachis!
        n_pairs = 6 if tier == 0 else 5
        for ip in range(n_pairs):
            u = 0.22 + (ip / (n_pairs - 0.4)) * 0.72
            idx_f = u * 5.0
            i0 = min(4, int(idx_f))
            frac = idx_f - i0
            base_p = r_pts[i0].lerp(r_pts[i0 + 1], frac)
            f_dir = (r_pts[i0 + 1] - r_pts[i0]).normalized()
            f_up = tangent.cross(f_dir).normalized()
            if f_up.z < 0:
                f_up = -f_up
            env = math.sin(u * math.pi * 0.92)
            l_len = (0.46 + 0.16 * env) * (1.0 if tier == 0 else 0.82)
            l_w = 0.115 * (0.75 + 0.35 * env)
            mk_l = "palm_frond_dark" if u < 0.48 else "palm_frond_mid"
            for sgn in (-1.0, 1.0):
                leaf_dir = (tangent * sgn * 0.80 + f_dir * 0.48 - Vector((0, 0, 0.35))).normalized()
                nb.pointed_blade(mk_l, base_p, leaf_dir, f_dir, f_up, length=l_len, width=l_w, droop=0.18, thick=0.012)
        # Terminal spear leaflet at frond tip
        tip_dir = (r_pts[-1] - r_pts[-2]).normalized()
        nb.pointed_blade("palm_frond_mid", r_pts[-1], tip_dir, tangent, Vector((0, 0, 1)), length=0.34, width=0.085, droop=0.12, thick=0.010)

    return nb.finalize_object(name, world_loc)


def build_cypress(mats, name, height, twin, seed, world_loc):
    """Breakout 02: Tall Lush Dark Mediterranean Tuscan Flame Cypress with dense overlapping cypress boughs!"""
    nb = NatureBuilder(mats)
    rng = random.Random(seed)
    stems = [(0.0, 0.0, height, 0.44, 0.04)] if not twin else [
        (-0.20, -0.06, height, 0.38, 0.05),
        ( 0.25,  0.12, height * 0.80, 0.32, -0.06),
    ]
    for sx, sy, sh, max_r, lean in stems:
        nb.tube("olive_bark", [(sx, sy, -0.10), (sx + lean*0.3, sy, sh*0.26), (sx + lean*0.6, sy, sh*0.52)],
                radius=lambda t: (0.14 - 0.07*t), segs=7)
        for k in range(5):
            a = 2.0 * math.pi * k / 5.0 + seed
            nb.tube("olive_bark", [(sx, sy, 0.14), (sx + math.cos(a)*0.28, sy + math.sin(a)*0.28, -0.08)],
                    radius=lambda t: 0.048*(1.0 - 0.5*t), segs=5)
        n_tiers = 14
        for it in range(n_tiers):
            t = it / (n_tiers - 1)
            z = sh * (0.15 + 0.81 * t)
            # Full plush velvety Mediterranean cypress flame silhouette (no pinched gaps near spire!)
            env = math.pow(math.sin(math.pow(t, 0.62) * math.pi * 0.92), 0.72) + 0.16 * (1.0 - t)
            tr = max_r * max(0.18, env)
            n_cl = 5 if t < 0.78 else 3
            for k in range(n_cl):
                a = 2.0 * math.pi * k / n_cl + it * 0.78 + rng.uniform(-0.20, 0.20)
                off_r = tr * rng.uniform(0.24, 0.54) * (1.0 - t * 0.40)
                tx = sx + lean * (t ** 1.6) * 2.0 + math.cos(a) * off_r
                ty = sy + math.sin(a) * off_r
                mk = "cypress_deep" if (it + k) % 2 == 0 else "cypress_mid"
                nb.foliage_tuft(mk, tx, ty, z + rng.uniform(-0.03, 0.03),
                                rad=tr * rng.uniform(0.58, 0.80), sx=0.84, sy=0.84, sz=1.55,
                                seed=seed * 31 + it * 7 + k, subdiv=1)
        nb.foliage_tuft("cypress_mid", sx + lean * 2.1, sy, sh * 0.98, rad=max_r * 0.24, sx=0.64, sy=0.64, sz=1.85, seed=seed+99, subdiv=1)
    return nb.finalize_object(name, world_loc)


def build_gnarled_olive(mats, name, seed, world_loc):
    """Breakout 02: Gnarled Ancient Mediterranean Coastal Olive Tree with Spreading Mossy Roots & Airy Leafy Crown!"""
    nb = NatureBuilder(mats)
    rng = random.Random(seed)
    # Twisted gnarled olive main trunk
    nb.tube("olive_bark", [
        (0.0, 0.0, -0.10), (0.06, -0.04, 0.48), (-0.05, 0.08, 1.05), (0.02, 0.04, 1.58)
    ], radius=lambda t: 0.34 * (1.0 - 0.38 * t) + 0.03 * math.sin(t * 14.0), segs=9)
    # 6 Heavy twisted surface roots sprawling across rock/earth (Breakout 02!)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0 + rng.uniform(-0.25, 0.25)
        r_pts = [
            (math.cos(a)*0.16, math.sin(a)*0.16, 0.44),
            (math.cos(a+0.15)*0.48, math.sin(a+0.15)*0.48, 0.14),
            (math.cos(a+0.05)*0.88, math.sin(a+0.05)*0.88, -0.08),
        ]
        nb.tube("olive_bark", r_pts, radius=lambda t: 0.105 * (1.0 - 0.65 * t), segs=6)
    # 6 Sweeping gnarled canopy boughs + airy layered silvery-sage & deep olive botanical leaf sprays!
    boughs = [
        ((0.02, 0.04, 1.44), ( 0.82,  0.46, 2.04), ( 1.24,  0.64, 2.26)),
        ((0.02, 0.04, 1.48), (-0.80,  0.40, 2.00), (-1.18,  0.56, 2.22)),
        ((0.02, 0.04, 1.50), ( 0.28, -0.78, 2.04), ( 0.46, -1.14, 2.24)),
        ((0.02, 0.04, 1.46), (-0.56, -0.62, 1.94), (-0.88, -0.92, 2.14)),
        ((0.02, 0.04, 1.52), ( 0.48,  0.76, 2.16), ( 0.68,  1.05, 2.38)),
        ((0.02, 0.04, 1.54), ( 0.06,  0.14, 2.24), (-0.08,  0.08, 2.62)),
    ]
    for ib, (p0, p1, p2) in enumerate(boughs):
        nb.tube("olive_bark", [p0, p1, p2], radius=lambda t: 0.132 * (1.0 - 0.64 * t), segs=6)
        # Forked secondary woody twigs + airy 3D leaf sprays (zero giant blobby spheres!)
        for sub in range(3):
            ox = rng.uniform(-0.38, 0.38)
            oy = rng.uniform(-0.38, 0.38)
            oz = rng.uniform(-0.12, 0.26)
            tip = (p2[0] + ox, p2[1] + oy, p2[2] + oz)
            nb.tube("olive_bark", [p1, tip], radius=lambda t: 0.042*(1.0 - 0.6*t), segs=4)
            mk = "olive_sage" if (ib + sub) % 2 == 0 else "olive_dark"
            nb.leaf_spray(mk, tip[0], tip[1], tip[2], radius=0.46, n_leaves=9, leaf_len=0.34, leaf_w=0.14,
                          seed=seed * 17 + ib * 7 + sub)
    nb.leaf_spray("olive_sage", 0.0, 0.05, 2.68, radius=0.56, n_leaves=11, leaf_len=0.38, leaf_w=0.15, seed=seed+401)
    return nb.finalize_object(name, world_loc)


def build_bush_agave(mats, name, seed, world_loc):
    """Coastal Spiky Blue-Green Agave Rosette + Airy Woody Rosemary Sprigs + Mossy Base Stone!"""
    nb = NatureBuilder(mats)
    rng = random.Random(seed)
    nb.craggy_rock("basalt_damp", -0.22, 0.18, 0.12, sx=0.52, sy=0.46, sz=0.34, seed=seed+3)
    # Layered 3D pointed spiky agave rosette blades (2 whorls!)
    for whorl, n_bl, z_up, bl_len in ((0, 10, 0.22, 0.72), (1, 7, 0.58, 0.56)):
        for k in range(n_bl):
            a = 2.0 * math.pi * k / n_bl + whorl * 0.38 + rng.uniform(-0.12, 0.12)
            d = Vector((math.cos(a), math.sin(a), z_up)).normalized()
            s = Vector((-math.sin(a), math.cos(a), 0.0))
            u = s.cross(d).normalized()
            nb.pointed_blade("agave_bluegreen", (0.08, -0.05, 0.06), d, s, u,
                             length=bl_len * rng.uniform(0.88, 1.12), width=0.145, droop=0.14, thick=0.022)
    # Airy coastal rosemary leaf sprays (NO smooth green lumps!)
    for ix, (cx, cy, r) in enumerate(((-0.36, -0.22, 0.36), (0.38, 0.26, 0.34), (-0.18, 0.36, 0.30))):
        nb.leaf_spray("shrub_leaf", cx, cy, 0.22, radius=r, n_leaves=8, leaf_len=0.28, leaf_w=0.10, seed=seed + ix*13)
    return nb.finalize_object(name, world_loc)


def build_bush_oleander(mats, name, seed, world_loc):
    """Mediterranean Woody Oleander Shrub with Airy Layered Leaves & Subtle Antique-Ivory / Dusky-Coral Blossoms!"""
    nb = NatureBuilder(mats)
    rng = random.Random(seed)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0 + rng.uniform(-0.2, 0.2)
        tip = (math.cos(a)*0.36, math.sin(a)*0.36, 0.34 + (k % 2)*0.10)
        nb.tube("olive_bark", [(0, 0, -0.05), tip], radius=lambda t: 0.035*(1.0 - 0.5*t), segs=5)
        mk = "shrub_leaf" if k % 2 == 0 else "olive_dark"
        nb.leaf_spray(mk, tip[0], tip[1], tip[2], radius=0.34, n_leaves=8, leaf_len=0.28, leaf_w=0.11, seed=seed + k*9)
        bl_mk = "bloom_ivory" if k % 3 != 0 else "bloom_coral"
        for fb in range(2):
            ba = a + (fb - 0.5) * 0.45
            nb.sphere(bl_mk, math.cos(ba)*0.48, math.sin(ba)*0.48, 0.48 + fb*0.09, 0.065, segs=7, rings=5)
    nb.leaf_spray("shrub_leaf", 0.0, 0.0, 0.44, radius=0.40, n_leaves=10, leaf_len=0.32, leaf_w=0.12, seed=seed+88)
    nb.sphere("bloom_ivory", 0.06, -0.06, 0.68, 0.072, segs=7, rings=5)
    return nb.finalize_object(name, world_loc)


def build_rock_cluster(mats, name, spec, monolith, seed, world_loc):
    """Breakout 03: Stratified Damp Tidal Basalt & Mossy Limestone Outcrop (+ Optional Ancient Mossy Eye Monolith!)"""
    nb = NatureBuilder(mats)
    for i, (mk, rx, ry, rz, sx, sy, sz, rot) in enumerate(spec):
        nb.craggy_rock(mk, rx, ry, rz, sx=sx, sy=sy, sz=sz, rot=rot, seed=seed + i * 19)
    if monolith:
        # BREAKOUT 03 SIGNATURE DETAIL: Tilted Ancient Mossy Standing Stone with Carved All-Seeing Eye & Spiral Glyph!
        mx, my, mz = 0.04, -0.05, 0.52
        tilt = (0.14, -0.22, -0.35)
        rot_m = Euler(tilt, 'XYZ').to_matrix()
        def mloc(lx, ly, lz):
            return tuple((rot_m @ Vector((lx, ly, lz))) + Vector((mx, my, mz)))
        # Tapered weathered granite obelisk slab
        nb.box("monolith_stone", mx, my, mz, 0.46, 0.24, 1.06, rot=tilt, bevel=0.045)
        # Recessed carved dark moss-filled glyph tablet on front face (-Y local)
        nb.box("carved_glyph", *mloc(0.0, -0.115, 0.14), 0.30, 0.024, 0.44, rot=tilt, bevel=0.004)
        # Sculpted All-Seeing Eye carved into the standing stone!
        up_e = [mloc(-0.11 + 0.22*i/8.0, -0.132, 0.22 + math.sin(math.pi*i/8.0)*0.058) for i in range(9)]
        lo_e = [mloc(-0.11 + 0.22*i/8.0, -0.132, 0.22 - math.sin(math.pi*i/8.0)*0.052) for i in range(9)]
        nb.tube("monolith_stone", up_e, radius=0.014, segs=6)
        nb.tube("monolith_stone", lo_e, radius=0.013, segs=6)
        iris = [mloc(math.cos(2*math.pi*i/10)*0.036, -0.134, 0.22 + math.sin(2*math.pi*i/10)*0.036) for i in range(10)]
        nb.tube("monolith_stone", iris, radius=0.011, segs=5, closed=True)
        # Carved ancient spiral & compass chevrons below the Eye!
        sp_pts = [mloc(math.cos(i*0.65)*(0.015 + i*0.009), -0.132, 0.03 + math.sin(i*0.65)*(0.015 + i*0.009)) for i in range(11)]
        nb.tube("monolith_stone", sp_pts, radius=0.010, segs=5)
        # Moss tufts hugging base of ancient monolith
        nb.foliage_tuft("shrub_leaf", -0.26, -0.14, 0.14, rad=0.18, sx=1.2, sy=1.0, sz=0.65, seed=seed+71, subdiv=1)
    return nb.finalize_object(name, world_loc)


def build_driftwood(mats, name, seed, world_loc):
    """Breakout 03: Gnarled Salt-Bleached Coastal Driftwood Trunk with Twisting Dead Branches!"""
    nb = NatureBuilder(mats)
    nb.tube("driftwood_pale", [
        (-1.05, -0.14, 0.08), (-0.42, 0.06, 0.15), (0.28, -0.05, 0.13), (0.98, 0.16, 0.11)
    ], radius=lambda t: 0.125 * (1.0 - 0.35 * abs(t - 0.35)), segs=8)
    nb.tube("driftwood_pale", [
        (-0.22, 0.04, 0.15), (0.08, 0.36, 0.30), (0.34, 0.56, 0.38)
    ], radius=lambda t: 0.068 * (1.0 - 0.65 * t), segs=6)
    nb.tube("driftwood_pale", [
        (0.45, 0.02, 0.13), (0.72, -0.28, 0.24), (0.95, -0.44, 0.28)
    ], radius=lambda t: 0.055 * (1.0 - 0.65 * t), segs=6)
    nb.tube("driftwood_pale", [
        (-0.88, -0.10, 0.10), (-1.18, 0.16, 0.22)
    ], radius=lambda t: 0.052 * (1.0 - 0.55 * t), segs=6)
    return nb.finalize_object(name, world_loc)


def build_beach_set(mats, name, stripe_mk, world_loc):
    """Old-Money Mediterranean Striped Resort Umbrella + Twin Varnished Teak Loungers + Brass Side Table!"""
    nb = NatureBuilder(mats)
    # Turned varnished teak pole + brass collar & ball finial
    nb.cyl("teak_lounger", 0.0, 0.0, 1.18, 0.048, 0.040, 2.38, segs=10)
    nb.cyl("brass_aged",   0.0, 0.0, 2.40, 0.055, 0.025, 0.10, segs=10)
    nb.sphere("brass_aged",0.0, 0.0, 2.48, 0.055, segs=10, rings=7)
    # Seamless Octagonal Sculpted Parasol Canopy (exact triangular wedges + flush hanging valance, ZERO air gap!)
    r_can = 1.24
    z_apex = 2.38
    z_rim = 2.02
    for s in range(8):
        a0 = 2.0 * math.pi * s / 8.0
        a1 = 2.0 * math.pi * (s + 1) / 8.0
        mk = stripe_mk if s % 2 == 0 else "canvas_cream"
        b2 = bmesh.new()
        p_top = Vector((0.0, 0.0, z_apex))
        p_0 = Vector((math.cos(a0) * r_can, math.sin(a0) * r_can, z_rim))
        p_1 = Vector((math.cos(a1) * r_can, math.sin(a1) * r_can, z_rim))
        p_0b = Vector((math.cos(a0) * r_can, math.sin(a0) * r_can, z_rim - 0.14))
        p_1b = Vector((math.cos(a1) * r_can, math.sin(a1) * r_can, z_rim - 0.14))
        t_in = Vector((0.0, 0.0, -0.045))
        # Outer solid canopy wedge + seamless downward hanging valance flap
        vt = b2.verts.new(p_top); v0 = b2.verts.new(p_0); v1 = b2.verts.new(p_1)
        vb0 = b2.verts.new(p_0b); vb1 = b2.verts.new(p_1b)
        vti = b2.verts.new(p_top + t_in); v0i = b2.verts.new(p_0 * 0.97 + t_in); v1i = b2.verts.new(p_1 * 0.97 + t_in)
        vb0i = b2.verts.new(p_0b * 0.97 + Vector((0, 0, 0.005))); vb1i = b2.verts.new(p_1b * 0.97 + Vector((0, 0, 0.005)))
        b2.faces.new((vt, v0, v1))
        b2.faces.new((vti, v1i, v0i))
        b2.faces.new((v0, vb0, vb1, v1))
        b2.faces.new((v1i, vb1i, vb0i, v0i))
        b2.faces.new((vb0, vb0i, vb1i, vb1))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        nb._add(b2, mk, smooth=False)
    # Pair of varnished teak resort sun-loungers with reclined backrest, bolster pillow & folded towel
    for off_x in (-0.92, 0.92):
        nb.box("teak_lounger", off_x, 0.28, 0.16, 0.78, 1.76, 0.09, bevel=0.012)
        for lx in (-0.32, 0.32):
            for ly in (-0.42, 0.96):
                nb.cyl("teak_lounger", off_x + lx, ly, 0.08, 0.032, 0.028, 0.16, segs=6)
        nb.box("teak_lounger", off_x, -0.44, 0.34, 0.76, 0.62, 0.08, rot=(0.52, 0, 0), bevel=0.010)
        nb.box("canvas_cream" if off_x > 0 else stripe_mk, off_x, 0.30, 0.22, 0.66, 1.44, 0.045, bevel=0.010)
        nb.cyl("canvas_cream", off_x, -0.48, 0.46, 0.095, 0.095, 0.56, segs=10, rot=(0, math.pi/2, 0))
    # Turned teak & brass cocktail table with brass tray
    nb.cyl("teak_lounger", 0.0, 0.86, 0.21, 0.048, 0.040, 0.42, segs=10)
    nb.cyl("teak_lounger", 0.0, 0.86, 0.43, 0.28,  0.28,  0.045, segs=14)
    nb.cyl("brass_aged",   0.0, 0.86, 0.47, 0.16,  0.17,  0.024, segs=12)
    nb.cyl("brass_aged",   0.04,0.84, 0.56, 0.045, 0.032, 0.16, segs=10)
    return nb.finalize_object(name, world_loc)


# ---------------------------------------------------------------------------
# 4. Assemble All 15 Prototypes, Shared 2K Cycles Bake & Multi-Mesh .babylon Export!
# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()

    # Arrange all 15 prototypes cleanly spaced apart (for zero cross-shadowing & gorgeous showcase render!)
    # When exporting .babylon, we use LOCAL mesh coordinates (v.co) so every prototype sits at (0,0,0)!
    objs = [
        build_palm(mats,    "nature-proto-palm-0",      height=3.85, curve_x= 0.55, curve_y= 0.20, n_fronds=9,  seed=101, world_loc=(-5.5,  2.2, 0.0)),
        build_palm(mats,    "nature-proto-palm-1",      height=4.55, curve_x=-0.46, curve_y= 0.34, n_fronds=10, seed=102, world_loc=(-3.0,  2.8, 0.0)),
        build_palm(mats,    "nature-proto-palm-2",      height=3.20, curve_x= 0.34, curve_y=-0.42, n_fronds=8,  seed=103, world_loc=(-0.6,  2.4, 0.0)),
        build_cypress(mats, "nature-proto-cypress-0",   height=4.35, twin=False, seed=201, world_loc=( 2.0,  2.8, 0.0)),
        build_cypress(mats, "nature-proto-cypress-1",   height=3.65, twin=True,  seed=202, world_loc=( 3.8,  2.4, 0.0)),
        build_gnarled_olive(mats, "nature-proto-banyan-0", seed=301, world_loc=( 6.5,  2.2, 0.0)),
        build_bush_agave(mats,    "nature-proto-bush-0",   seed=401, world_loc=(-4.2, -0.8, 0.0)),
        build_bush_oleander(mats, "nature-proto-bush-1",   seed=402, world_loc=(-2.0, -0.8, 0.0)),
        build_rock_cluster(mats, "nature-proto-rock-0", [
            ("basalt_damp",    0.00,  0.00, 0.28, 1.32, 1.05, 0.72, (0.06, -0.08, 0.2)),
            ("limestone_rock", 0.62,  0.34, 0.16, 0.85, 0.75, 0.48, (-0.1,  0.12, 1.1)),
            ("basalt_damp",   -0.58, -0.24, 0.14, 0.74, 0.68, 0.42, (0.12,  0.05, 2.3)),
        ], monolith=False, seed=501, world_loc=( 0.4, -1.0, 0.0)),
        build_rock_cluster(mats, "nature-proto-rock-1", [
            ("basalt_damp",    0.00,  0.00, 0.42, 1.48, 1.14, 0.96, (-0.08, 0.10, 0.5)),
            ("limestone_rock",-0.66,  0.42, 0.22, 0.96, 0.86, 0.58, ( 0.10,-0.08, 1.8)),
            ("basalt_damp",    0.54, -0.44, 0.15, 0.72, 0.74, 0.38, ( 0.05, 0.14, 2.7)),
        ], monolith=False, seed=502, world_loc=( 3.2, -1.0, 0.0)),
        build_rock_cluster(mats, "nature-proto-rock-2", [
            ("basalt_damp",   -0.36,  0.22, 0.22, 1.02, 0.92, 0.58, (0.04, -0.10, 0.4)),
            ("limestone_rock", 0.48,  0.18, 0.14, 0.72, 0.66, 0.40, (-0.08, 0.08, 1.5)),
            ("basalt_damp",   -0.06, -0.42, 0.10, 0.64, 0.54, 0.28, (0.06,  0.04, 2.1)),
        ], monolith=True, seed=503, world_loc=( 6.0, -1.0, 0.0)),
        build_driftwood(mats, "nature-proto-driftwood-0", seed=601, world_loc=( 1.6, -3.2, 0.0)),
        build_beach_set(mats, "nature-proto-beach-0", "canvas_navy",    world_loc=(-5.2, -4.4, 0.0)),
        build_beach_set(mats, "nature-proto-beach-1", "canvas_terra",   world_loc=(-1.6, -4.4, 0.0)),
        build_beach_set(mats, "nature-proto-beach-2", "canvas_emerald", world_loc=( 4.8, -4.4, 0.0)),
    ]

    # Shared Multi-Object Smart UV Unwrap -> ZERO overlap across all 15 prototypes in 1 single 2K atlas!
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0

    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None) if win else None
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"active_object": objs[0], "selected_objects": objs, "edit_object": objs[0], "selected_editable_objects": objs}
    if win:
        ov["window"] = win
    if area and region:
        ov.update({"area": area, "region": region})

    t0 = time.time()
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0020, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    tot_p = sum(len(o.data.polygons) for o in objs)
    print(f"Nature Pack shared UV done in {time.time()-t0:.2f}s (15 protos, total_polys={tot_p})")

    tex_size = 2048
    ao_size = 1024
    img_target = bpy.data.images.new("NatureBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("NatureBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
            bpy.ops.object.bake(type=btype, margin=5 if t_img.size[0] >= 2048 else 3, use_clear=True)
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

    rough_lin = bake_pass('ROUGHNESS', samples=1)

    saved_em = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_em[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT', samples=1)

    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL', samples=1)

    # Local Raytraced Cycles AO (only_local=True -> pure self-occlusion per prototype!)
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

    # Deep moody coastal foliage & basalt calibration!
    ao_curve = 0.22 + 0.78 * np.power(ao_val, 1.45)
    albedo_lin = np.clip(base_lin[:, :, :3] * ao_curve, 0.0, 1.0)
    albedo_srgb = np.clip(np.power(albedo_lin, 1.0 / 2.02) * 0.85, 0.0, 0.86)
    albedo_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    albedo_out[:, :, :3] = albedo_srgb

    r_ch = np.clip(rough_lin[:, :, 0:1], 0.08, 1.0)
    m_ch = np.clip(metal_lin[:, :, 0:1], 0.0, 1.0)
    gloss = np.power(1.0 - r_ch, 1.75)
    dielectric_spec = gloss * 0.28
    metal_spec = np.power(np.clip(base_lin[:, :, :3], 0.0, 1.0), 1.0 / 2.2) * (0.35 + 0.65 * gloss)
    spec_rgb = np.clip((dielectric_spec * (1.0 - m_ch) + metal_spec * m_ch) * (0.35 + 0.65 * ao_val), 0.0, 0.90)
    spec_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spec_out[:, :, :3] = spec_rgb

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

    p_albedo = save_clean_webp(albedo_out, "nature-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "nature-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "nature-spec.webp",   quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    # Apply single shared baked material to all 15 prototypes for showcase render & .blend/.glb archive
    baked_mat = bpy.data.materials.new("Nature_Pack_Baked_PBR")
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
    links.new(t_alb.outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.92
    links.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    inv = nodes.new('ShaderNodeInvert')
    links.new(t_spc.outputs['Color'], inv.inputs['Color'])
    links.new(inv.outputs['Color'], bsdf.inputs['Roughness'])
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(baked_mat)

    # Render showcase diorama & close-up of Ancient Mossy Eye Monolith + Palm Crown!
    col = bpy.context.collection
    def add_l(name, ltype, energy, color, loc, rot_deg, size=8.0):
        ld = bpy.data.lights.new(name=name, type=ltype)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, 'size') and ltype == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)

    add_l("Studio_Sun",  'SUN',  3.7, (1.00, 0.94, 0.84), (8.0, -9.0, 10.0), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 160.0, (0.64, 0.80, 0.96), (-9.0, -6.0, 6.5), (58, 0, -52), size=8.0)
    add_l("Studio_Rim",  'AREA', 160.0, (1.00, 0.86, 0.68), (4.0, 9.0, 6.0),   (118, 0, 15), size=6.0)
    world = bpy.data.worlds.new("NatureStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.12, 0.16, 1.0)
        bg.inputs[1].default_value = 0.72

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cam_data = bpy.data.cameras.new("NatureCam")
    cam_data.type = 'PERSP'
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("NatureCam", cam_data)
    col.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    render_ov = {"scene": scene}
    if win:
        render_ov["window"] = win

    # 1. Full 15-Asset Nature Pack Showcase Render
    cam_obj.location = Vector((-1.0, -14.8, 7.6))
    cam_obj.rotation_euler = (Vector((0.6, -0.4, 1.25)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = os.path.join(BLENDER_DIR, "nature_pack_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 2. Macro Close-Up of Breakout 03 Ancient Mossy Eye Monolith + Gnarled Olive!
    cam_data.lens = 56.0
    cam_obj.location = Vector((5.1, -3.1, 1.25))
    cam_obj.rotation_euler = (Vector((6.0, -1.0, 0.58)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(BLENDER_DIR, "nature_monolith_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "nature-pack.blend")
    glb_path   = os.path.join(BLENDER_DIR, "nature-pack.glb")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', use_selection=False)

    # Export ALL 15 prototypes at clean LOCAL origin (0,0,0) sharing ONE single Cycles-baked material!
    depsgraph = bpy.context.evaluated_depsgraph_get()
    babylon_meshes = []
    tot_verts = 0
    tot_tris = 0

    for idx_o, o in enumerate(objs):
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        uv_layer = me.uv_layers.active.data
        has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)

        positions, normals, uvs, indices = [], [], [], []
        vert_map = {}

        for tri in me.loop_triangles:
            r_pts, r_nrm, r_uvs = [], [], []
            for li in (tri.loops[0], tri.loops[1], tri.loops[2]):
                loop = me.loops[li]
                v = me.vertices[loop.vertex_index]
                # LOCAL coordinates (v.co) -> every prototype sits cleanly grounded at (0, 0, 0)!
                wp = v.co
                px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
                rn = me.corner_normals[li].vector if has_cn else v.normal
                wn = rn.normalized() if rn.length > 1e-8 else Vector((0.0, 0.0, 1.0))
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

        tot_verts += len(positions) // 3
        tot_tris += len(indices) // 3
        babylon_meshes.append({
            "name": o.name, "id": o.name, "uniqueId": 4510 + idx_o, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": False, "pickable": False, "receiveShadows": True, "visibility": 1,
            "materialId": "nature_baked_pack", "materialUniqueId": 4501,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        })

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
            "name": "nature_baked_pack", "id": "nature_baked_pack", "uniqueId": 4501,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.76, 0.75, 0.72],
            "specular": [0.55, 0.55, 0.52],
            "emissive": [0.015, 0.020, 0.014],
            "specularPower": 32,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("nature-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("nature-normal.webp", level=0.86),
            "specularTexture": tex_slot("nature-spec.webp",   level=1.0),
        }],
        "meshes": babylon_meshes,
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "nature-pack.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[NATURE PACK (15 Prototypes, 1 Shared 2K Atlas) -> nature-pack.babylon] "
          f"meshes={len(babylon_meshes)}, verts={tot_verts}, tris={tot_tris}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B")


if __name__ == "__main__":
    main()
