"""Hero Island Museum 'Островной музей' (museum, 2x2 tiles, v2) — Exact 1:1 Match to assets/concepts/museum-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector II · Elite Residency):
- Weathered granite ashlar plinth (2x2 footprint: X, Y in [-1.96, +1.96], Z = 0..0.56)
  with damp mossy skirt, beveled ashlar courses, flagstone terrace deck, U-shaped front notch
  housing an OPEN 7-step granite staircase (ZERO plinth clipping!), and twin tarnished-brass
  classical urn bollards flanking the stair cheeks
- Neoclassical Cream-Marble Gallery Hall (X in [-1.58, +1.58], Y in [-0.90, +1.58], Z = 0.56..2.26):
  * Weathered antique cream limestone/marble walls, fluted pilasters, entablature cornice,
    roofline stone parapet balustrade & lush 3D climbing coastal ivy
  * Tall warm-glowing arched gallery windows (semidisc arches -> 0 downward poke!) with bronze radial mullions
- Breakout 01 (Colonnade & Pediment):
  * 4 tall fluted cream-marble Ionic columns with scrolled capitals framing the open portico vestibule
  * Triangular classical front pediment with acroteria, dark recessed tympanum, large sculpted 3D
    stone All-Seeing Eye & carved laurel volute reliefs!
- Breakout 02 (Glass Relic Showcase):
  * Open portico vestibule in front of dark bronze museum doors housing a dark marble/brass pedestal
    & brass-framed vitrine displaying a sculpted 3D Golden Eldritch Astrolabe / Sun-Disk Relic!
- Breakout 03 (Verdigris Roof Skylight Dome):
  * Low hipped oxidized verdigris-copper side wing roofs with raised seams
  * Square stone drum supporting a smooth hemispherical (segs=24) oxidized verdigris-copper dome
    wrapped in 12 raised tarnished-brass meridian ribs, collar ring, lantern cap & spire finial!
- 2K Cycles procedural PBR bake (museum-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Neoclassical Coastal Heritage)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Weathered Antique Cream Marble / Limestone (with subtle mineral veins!)
    m, nt, nodes, links, bsdf, tc = make_base("marble_cream")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 3.6, detail=10.0, rough=0.66, dist=0.38)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.70)
    mf = nodes.new('ShaderNodeMix')
    mf.data_type = 'FLOAT'
    mf.inputs['Factor'].default_value = 0.32
    links.new(n1.outputs['Fac'], mf.inputs['A'])
    links.new(n2.outputs['Fac'], mf.inputs['B'])
    rp = add_ramp(nodes, links, mf.outputs['Result'], [
        (0.20, (0.21, 0.198, 0.172)),
        (0.50, (0.41, 0.388, 0.336)),
        (0.80, (0.56, 0.532, 0.468)),
        (0.95, (0.62, 0.592, 0.525)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.68
    add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=0.30, dist=0.012)

    # 2. Weathered Coastal Granite Plinth, Flagstone, Slate Pedestal & Damp Moss Skirt
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.135, 0.130, 0.112), (0.275, 0.264, 0.228), (0.410, 0.395, 0.345), True,  0.54),
        ("granite_paving", (0.120, 0.116, 0.100), (0.235, 0.226, 0.195), (0.355, 0.342, 0.296), False, 0.46),
        ("granite_moss",   (0.048, 0.072, 0.042), (0.108, 0.138, 0.082), (0.185, 0.208, 0.136), True,  0.60),
        ("slate_dark",     (0.028, 0.034, 0.042), (0.056, 0.066, 0.078), (0.098, 0.108, 0.120), False, 0.30),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=10.0, rough=0.68, dist=0.22)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 11.0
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
            mrm.inputs['From Max'].default_value = 0.20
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
        bsdf.inputs['Roughness'].default_value = 0.84 if vname != "slate_dark" else 0.42
        bm = nodes.new('ShaderNodeMath')
        bm.operation = 'MULTIPLY_ADD'
        bm.inputs[1].default_value = 0.72
        links.new(mf.outputs['Result'], bm.inputs[0])
        links.new(vr.outputs['Distance'], bm.inputs[2])
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.017)

    # 3. Oxidized Verdigris Copper Dome & Roofs, Tarnished Brass, Dark Bronze Doors/Mullions
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("verdigris_copper", [
            (0.18, (0.055, 0.125, 0.112)),
            (0.46, (0.128, 0.295, 0.258)),
            (0.74, (0.225, 0.435, 0.372)),
            (0.90, (0.235, 0.188, 0.115)),
        ], 0.56, 0.34, 0.64, 0.36),
        ("brass_aged", [
            (0.22, (0.30, 0.21, 0.065)),
            (0.54, (0.62, 0.46, 0.165)),
            (0.84, (0.86, 0.68, 0.275)),
        ], 0.90, 0.16, 0.36, 0.18),
        ("bronze_dark", [
            (0.24, (0.042, 0.034, 0.026)),
            (0.58, (0.095, 0.076, 0.054)),
            (0.84, (0.185, 0.145, 0.095)),
        ], 0.80, 0.30, 0.56, 0.30),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 7.5, detail=9.0, rough=0.70, dist=0.26)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.011)

    # 4. Velvet Cloth (Relic Cushion), Ivy, Carved Recess, Eye Sclera & Void Dark
    for fname, c0, c1, c2, rough in (
        ("velvet_royal",  (0.065, 0.042, 0.115), (0.125, 0.082, 0.205), (0.185, 0.128, 0.285), 0.88),
        ("ivy_leaf",      (0.034, 0.086, 0.028), (0.076, 0.168, 0.048), (0.142, 0.252, 0.076), 0.54),
        ("bark_dark",     (0.050, 0.036, 0.024), (0.102, 0.072, 0.048), (0.162, 0.114, 0.074), 0.88),
        ("carved_recess", (0.145, 0.136, 0.116), (0.235, 0.220, 0.188), (0.315, 0.296, 0.254), 0.88),
        ("eye_sclera",    (0.32,  0.30,  0.25),  (0.47,  0.44,  0.36),  (0.58,  0.54,  0.45),  0.58),
        ("void_dark",     (0.008, 0.010, 0.014), (0.014, 0.018, 0.022), (0.022, 0.026, 0.032), 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.32, dist=0.009)

    # 5. Warm Gallery Windows & Relic Showcase Amber Spotlight
    for ename, base_c, em_c, em_s in (
        ("window_warm", (0.82, 0.48, 0.14), (1.00, 0.56, 0.16), 2.1),
        ("relic_glow",  (0.98, 0.72, 0.24), (1.00, 0.76, 0.26), 3.2),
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
        b2.faces.new(vf); b2.faces.new(tuple(reversed(vb)))
        for i in range(3):
            ni = (i + 1) % 3
            b2.faces.new((vf[i], vb[i], vb[ni], vf[ni]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def semidisc(self, mk, cx, cy, cz, radius, depth, rot_z=0.0, segs=14, smooth=False):
        b2 = bmesh.new()
        hd = depth * 0.5
        vf = [b2.verts.new((math.cos(math.pi*i/segs)*radius, -hd, math.sin(math.pi*i/segs)*radius)) for i in range(segs + 1)]
        vb = [b2.verts.new((math.cos(math.pi*i/segs)*radius,  hd, math.sin(math.pi*i/segs)*radius)) for i in range(segs + 1)]
        b2.faces.new(vf); b2.faces.new(tuple(reversed(vb)))
        for i in range(segs):
            b2.faces.new((vf[i], vb[i], vb[i+1], vf[i+1]))
        b2.faces.new((vf[-1], vb[-1], vb[0], vf[0]))
        if rot_z != 0.0:
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler((0, 0, rot_z), 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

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

    # --- Reusable Neoclassical Components ---
    def balustrade_run(self, x0, y0, x1, y1, z_base, height=0.26, spacing=0.14):
        p0, p1 = Vector((x0, y0, z_base)), Vector((x1, y1, z_base))
        dv = p1 - p0
        length = dv.length
        if length < 0.08:
            return
        mid = (p0 + p1) * 0.5
        ang = math.atan2(dv.y, dv.x)
        self.box("marble_cream", mid.x, mid.y, z_base + 0.032, length, 0.105, 0.064, rot=(0, 0, ang), bevel=0.006)
        self.box("marble_cream", mid.x, mid.y, z_base + height - 0.025, length + 0.02, 0.125, 0.052, rot=(0, 0, ang), bevel=0.008)
        n = max(1, int(round((length - 0.08) / spacing)))
        bal_h = height - 0.115
        prof = [(0.028, 0), (0.019, bal_h*0.22), (0.032, bal_h*0.50), (0.018, bal_h*0.80), (0.028, bal_h)]
        for i in range(n):
            bp = p0.lerp(p1, (i + 0.5) / n)
            self.lathe("marble_cream", bp.x, bp.y, z_base + 0.062, prof, segs=6, smooth=True)

    def ionic_column(self, x, y, z0, z1):
        h = z1 - z0
        self.box("marble_cream", x, y, z0 + 0.07, 0.24, 0.24, 0.14, bevel=0.008)
        self.lathe("marble_cream", x, y, z0 + 0.14, [(0.11, 0), (0.095, 0.04), (0.085, 0.08)], segs=12)
        self.cyl("marble_cream", x, y, z0 + 0.22 + (h - 0.42)*0.5, 0.082, 0.072, h - 0.42, segs=14)
        # Fluted vertical ribs around shaft
        for i in range(8):
            a = 2*math.pi*i/8
            self.box("carved_recess", x + math.cos(a)*0.078, y + math.sin(a)*0.078, z0 + 0.22 + (h - 0.42)*0.5, 0.016, 0.016, h - 0.48, rot=(0, 0, a), bevel=0.001)
        # Scrolled Ionic capital
        self.box("marble_cream", x, y, z1 - 0.14, 0.22, 0.19, 0.08, bevel=0.008)
        for sgn in (-1.0, 1.0):
            self.cyl("marble_cream", x + sgn*0.105, y, z1 - 0.14, 0.048, 0.048, 0.20, segs=10, rot=(math.pi*0.5, 0, 0))
        self.box("marble_cream", x, y, z1 - 0.05, 0.25, 0.25, 0.08, bevel=0.008)

    def arched_window(self, wx, wy, z_sill, width=0.46, rect_h=0.66, rot_z=0.0):
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, lz)
        rad = width * 0.5
        z_spring = z_sill + rect_h
        self.box("marble_cream", *loc(0, -0.05, z_sill - 0.024), width + 0.18, 0.10, 0.05, rot=(0, 0, rot_z), bevel=0.006)
        for sgn in (-1.0, 1.0):
            self.box("marble_cream", *loc(sgn*(rad + 0.036), -0.032, z_sill + rect_h*0.5), 0.072, 0.07, rect_h, rot=(0, 0, rot_z), bevel=0.005)
        arch_pts = [loc(math.cos(math.pi*i/12)*(rad + 0.034), -0.040, z_spring + math.sin(math.pi*i/12)*(rad + 0.034)) for i in range(13)]
        self.tube("marble_cream", arch_pts, radius=0.038, segs=6)
        self.box("marble_cream", *loc(0, -0.052, z_spring + rad + 0.046), 0.095, 0.055, 0.11, rot=(0, 0, rot_z), bevel=0.005)
        self.box("window_warm", *loc(0, -0.018, z_sill + rect_h*0.5), width*0.92, 0.020, rect_h, rot=(0, 0, rot_z), bevel=0.0)
        self.semidisc("window_warm", *loc(0, -0.018, z_spring), rad*0.92, 0.020, rot_z=rot_z, segs=12)
        # Dark bronze cross-mullions & radial fanlight spokes
        self.box("bronze_dark", *loc(0, -0.032, z_sill + rect_h*0.5), 0.022, 0.018, rect_h, rot=(0, 0, rot_z), bevel=0.002)
        self.box("bronze_dark", *loc(0, -0.032, z_spring), width*0.94, 0.020, 0.024, rot=(0, 0, rot_z), bevel=0.002)
        for hz in (z_sill + rect_h*0.33, z_sill + rect_h*0.67):
            self.box("bronze_dark", *loc(0, -0.032, hz), width*0.92, 0.018, 0.018, rot=(0, 0, rot_z), bevel=0.002)
        for sp_a in (math.pi*0.25, math.pi*0.5, math.pi*0.75):
            self.tube("bronze_dark", [loc(0, -0.034, z_spring), loc(math.cos(sp_a)*rad*0.90, -0.034, z_spring + math.sin(sp_a)*rad*0.90)], radius=0.010, segs=4)

    def ivy_leaf(self, cx, cy, cz, scale=0.038, rot=(0, 0, 0)):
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
        self._add(b2, "ivy_leaf", smooth=True)

    def ivy_vine(self, pts, leaves_per_seg=8, seed=71):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.008*(1.0 - 0.35*t), segs=5)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t) + Vector((rng.uniform(-0.030, 0.030), rng.uniform(-0.030, 0.030), rng.uniform(-0.025, 0.025)))
                self.ivy_leaf(*p, scale=0.038*rng.uniform(0.75, 1.30),
                              rot=(rng.uniform(-0.7, 0.8), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28)))


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Neoclassical Island Museum (2x2 Tile Footprint!)
# ---------------------------------------------------------------------------
def build_museum_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1898)

    # =========================================================================
    # A. GRANITE PLINTH & OPEN 7-STEP STAIRCASE (2x2: X, Y in [-1.96, +1.96], Z = 0..0.56)
    # =========================================================================
    # Rear main slab (Y in [-1.24, +1.96])
    hb.box("granite_moss",   0.0,  0.36, 0.06, 3.92, 3.20, 0.12, bevel=0.014)
    hb.box("granite_plinth", 0.0,  0.36, 0.31, 3.84, 3.12, 0.42, bevel=0.014)
    hb.box("granite_paving", 0.0,  0.36, 0.54, 3.90, 3.18, 0.05, bevel=0.010)
    # Front-left & front-right flanking wings (leaving X in [-0.74, +0.74] wide OPEN for 7 steps!)
    for sgn in (-1.0, 1.0):
        wx_w = sgn * 1.35  # width 1.22 -> spans [0.74..1.96]
        hb.box("granite_moss",   wx_w, -1.60, 0.06, 1.22, 0.72, 0.12, bevel=0.012)
        hb.box("granite_plinth", wx_w, -1.60, 0.31, 1.18, 0.68, 0.42, bevel=0.012)
        hb.box("granite_paving", wx_w, -1.60, 0.54, 1.20, 0.70, 0.05, bevel=0.008)

    # Beveled ashlar courses & flagstones
    for ix in range(10):
        for iy in range(10):
            fx = -1.71 + ix * 0.38
            fy = -1.71 + iy * 0.38
            if abs(fx) < 0.80 and fy < -1.20:
                continue
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.562, 0.358, 0.358, 0.018, bevel=0.005)

    # Open 7-Step Front Entrance Staircase (X in [-0.74, +0.74], Y = -1.96..-1.24, Z = 0 -> 0.56!)
    n_steps = 7
    sy0, sy1 = -1.96, -1.24
    dy_s = (sy1 - sy0) / n_steps
    dz_s = 0.56 / n_steps
    for s in range(n_steps):
        sy = sy0 + (s + 0.5) * dy_s
        sh = (s + 1) * dz_s
        hb.box("marble_cream" if s % 2 == 0 else "granite_plinth",
               0.0, sy, sh * 0.5, 1.48, dy_s + 0.015, sh, bevel=0.006)
    # Cheek walls & Twin Tarnished-Brass Classical Bollard Urns flanking the stairs!
    for sgn in (-1.0, 1.0):
        hb.box("granite_plinth", sgn*0.84, -1.60, 0.30, 0.20, 0.72, 0.60, bevel=0.010)
        hb.box("marble_cream",   sgn*0.84, -1.60, 0.62, 0.24, 0.76, 0.055, bevel=0.008)
        hb.lathe("brass_aged", sgn*0.84, -1.86, 0.64, [(0.075, 0), (0.045, 0.04), (0.036, 0.22), (0.068, 0.28), (0.035, 0.34), (0.012, 0.38)], segs=10)

    # =========================================================================
    # B. NEOCLASSICAL CREAM-MARBLE GALLERY HALL (X in [-1.58, +1.58], Y in [-0.82, +1.58])
    # =========================================================================
    by_c = 0.38
    pw, pd = 3.16, 2.40
    fy, ry = by_c - pd*0.5, by_c + pd*0.5  # fy = -0.82, ry = +1.58
    lx, rx = -pw*0.5, pw*0.5                # lx = -1.58, rx = +1.58
    hb.box("marble_cream", 0.0, by_c, 1.38, pw, pd, 1.64, bevel=0.014)
    hb.box("granite_plinth", 0.0, by_c, 0.66, pw + 0.12, pd + 0.12, 0.22, bevel=0.010)
    hb.box("marble_cream", 0.0, by_c, 0.80, pw + 0.18, pd + 0.18, 0.05, bevel=0.006)
    # Entablature & projecting cornice spanning hall + front portico!
    hb.box("marble_cream", 0.0, 0.14, 2.12, pw + 0.16, 2.94, 0.14, bevel=0.010)
    hb.box("marble_cream", 0.0, 0.14, 2.24, pw + 0.32, 3.10, 0.09, bevel=0.012)

    # Pilasters framing all 4 gallery facades
    for py_p in (-0.68, 0.02, 0.74, 1.44):
        hb.box("marble_cream", lx - 0.03, py_p, 1.44, 0.08, 0.18, 1.24, bevel=0.006)
        hb.box("marble_cream", rx + 0.03, py_p, 1.44, 0.08, 0.18, 1.24, bevel=0.006)
    for px_f in (-1.42, 1.42):
        hb.box("marble_cream", px_f, fy - 0.03, 1.44, 0.18, 0.08, 1.24, bevel=0.006)
        hb.box("marble_cream", px_f, ry + 0.03, 1.44, 0.18, 0.08, 1.24, bevel=0.006)

    # Tall Warm-Glowing Arched Gallery Windows (3 left, 3 right, 2 rear, 2 front flanks!)
    for sx_w, rot_w in ((lx, -math.pi*0.5), (rx, math.pi*0.5)):
        for wy_w in (-0.33, 0.38, 1.09):
            hb.arched_window(sx_w, wy_w, 0.90, width=0.40, rect_h=0.62, rot_z=rot_w)
    for wx_f in (-1.18, 1.18):
        hb.arched_window(wx_f, fy, 0.90, width=0.38, rect_h=0.62, rot_z=0.0)
        hb.arched_window(wx_f, ry, 0.90, width=0.42, rect_h=0.62, rot_z=math.pi)
    hb.arched_window(0.0, ry, 0.90, width=0.52, rect_h=0.68, rot_z=math.pi)

    # Lush 3D climbing coastal ivy on front-left corner & rear flanks
    hb.ivy_vine([(-1.60, -0.78, 0.62), (-1.62, -0.68, 1.18), (-1.60, -0.45, 1.56)], leaves_per_seg=8, seed=81)
    hb.ivy_vine([( 1.60, -0.74, 0.64), ( 1.62, -0.62, 1.24), ( 1.60, -0.38, 1.52)], leaves_per_seg=7, seed=82)

    # Roofline Stone Parapet Balustrade (pausing cleanly behind the front pediment!)
    rz_b = 2.28
    hb.balustrade_run(-1.64, -0.92, -1.06, -0.92, rz_b)
    hb.balustrade_run( 1.06, -0.92,  1.64, -0.92, rz_b)
    hb.balustrade_run(-1.64,  1.62,  1.64,  1.62, rz_b)
    hb.balustrade_run(-1.64, -0.92, -1.64,  1.62, rz_b)
    hb.balustrade_run( 1.64, -0.92,  1.64,  1.62, rz_b)
    for cx_p in (-1.64, 1.64):
        for cy_p in (-0.92, 1.62):
            hb.box("marble_cream", cx_p, cy_p, rz_b + 0.16, 0.22, 0.22, 0.34, bevel=0.008)

    # =========================================================================
    # C. BREAKOUT 01: IONIC COLONNADE & PEDIMENT WITH 3D ALL-SEEING EYE!
    # =========================================================================
    # Open Portico Floor Apron extending forward to Y = -1.32
    hb.box("granite_paving", 0.0, -1.08, 0.55, 2.24, 0.54, 0.04, bevel=0.008)
    # 4 Tall Fluted Cream-Marble Ionic Columns
    for cx_col in (-0.94, -0.44, 0.44, 0.94):
        hb.ionic_column(cx_col, -1.24, 0.56, 2.08)
    # Dark Bronze Double Museum Doors recessed inside vestibule
    hb.box("marble_cream", 0.0, fy - 0.04, 1.56, 0.98, 0.10, 0.09, bevel=0.006)
    for sgn in (-1.0, 1.0):
        hb.box("bronze_dark", sgn*0.20, fy - 0.02, 1.06, 0.36, 0.045, 0.96, bevel=0.005)
        hb.box("brass_aged",  sgn*0.07, fy - 0.052, 1.02, 0.022, 0.026, 0.16, bevel=0.003)

    # Grand Triangular Classical Front Pediment (Z = 2.26..2.88, X in [-1.14, +1.14])
    ped_hw, pz0, pz1 = 1.14, 2.26, 2.86
    hb.tri_prism("marble_cream", (-ped_hw, pz0), (ped_hw, pz0), (0.0, pz1), depth=0.30, center=-1.24, axis='Y')
    hb.tri_prism("carved_recess", (-ped_hw*0.78, pz0 + 0.06), (ped_hw*0.78, pz0 + 0.06), (0.0, pz1 - 0.12), depth=0.32, center=-1.24, axis='Y')
    rlen = math.hypot(ped_hw + 0.08, pz1 - pz0 + 0.02)
    rang = math.atan2(pz1 - pz0, ped_hw)
    hb.box("marble_cream", 0.0, -1.28, pz0 + 0.02, ped_hw*2.16, 0.32, 0.09, bevel=0.008)
    hb.box("marble_cream", -ped_hw*0.51, -1.28, 0.5*(pz0+pz1) + 0.02, rlen, 0.34, 0.10, rot=(0, -rang, 0), bevel=0.008)
    hb.box("marble_cream",  ped_hw*0.51, -1.28, 0.5*(pz0+pz1) + 0.02, rlen, 0.34, 0.10, rot=(0,  rang, 0), bevel=0.008)
    # Apex & corner acroteria finials
    hb.box("marble_cream", 0.0, -1.28, pz1 + 0.07, 0.14, 0.14, 0.12, bevel=0.012)
    for sgn in (-1.0, 1.0):
        hb.box("marble_cream", sgn*(ped_hw + 0.06), -1.28, pz0 + 0.09, 0.12, 0.12, 0.10, bevel=0.010)
    # Sculpted 3D All-Seeing Eye + Laurel Volute Reliefs inside Pediment Tympanum!
    ey_p, ez_p = -1.40, pz0 + 0.23
    hb.sphere("eye_sclera", 0.0, ey_p, ez_p, 0.076, sx=1.45, sy=0.45, sz=0.72, segs=12, rings=8)
    up_e = [(-0.12 + 0.24*i/10, ey_p - 0.018 - math.sin(math.pi*i/10)*0.014, ez_p + math.sin(math.pi*i/10)*0.064) for i in range(11)]
    lo_e = [(-0.12 + 0.24*i/10, ey_p - 0.015 - math.sin(math.pi*i/10)*0.012, ez_p - math.sin(math.pi*i/10)*0.056) for i in range(11)]
    hb.tube("marble_cream", up_e, radius=0.015, segs=6)
    hb.tube("marble_cream", lo_e, radius=0.014, segs=6)
    hb.tube("marble_cream", [(math.cos(2*math.pi*i/12)*0.036, ey_p - 0.032, ez_p + math.sin(2*math.pi*i/12)*0.036) for i in range(12)], radius=0.008, segs=5, closed=True)
    hb.sphere("void_dark", 0.0, ey_p - 0.036, ez_p, 0.022, sy=0.55, segs=8, rings=6)
    for sgn in (-1.0, 1.0):
        # Smooth classical S-scroll laurel volute curves flanking the All-Seeing Eye
        vol = [(sgn*(0.20 + 0.46*(k/18.0)), ey_p + 0.005, pz0 + 0.135 + 0.085*(0.5 - 0.5*math.cos(2.0*math.pi*k/18.0))) for k in range(19)]
        hb.tube("marble_cream", vol, radius=0.016, segs=6)
        vol_lo = [(sgn*(0.22 + 0.40*(k/14.0)), ey_p + 0.005, pz0 + 0.11 + 0.045*math.sin(math.pi*k/14.0)) for k in range(15)]
        hb.tube("brass_aged", vol_lo, radius=0.009, segs=5)

    # =========================================================================
    # D. BREAKOUT 02: GLASS RELIC SHOWCASE & GOLDEN ASTROLABE INSIDE PORTICO!
    # =========================================================================
    rx_v, ry_v = 0.0, -1.04
    hb.box("slate_dark",   rx_v, ry_v, 0.72, 0.34, 0.28, 0.32, bevel=0.008)
    hb.box("brass_aged",   rx_v, ry_v, 0.88, 0.36, 0.30, 0.03, bevel=0.004)
    hb.box("velvet_royal", rx_v, ry_v, 0.91, 0.28, 0.22, 0.04, bevel=0.008)
    hb.box("brass_aged",   rx_v, ry_v - 0.148, 0.74, 0.12, 0.012, 0.05, bevel=0.002)  # brass plaque!
    # Brass-framed vitrine corner struts + top cap
    for sx_v in (-0.16, 0.16):
        for sy_v in (-0.13, 0.13):
            hb.box("brass_aged", rx_v + sx_v, ry_v + sy_v, 1.12, 0.016, 0.016, 0.46, bevel=0.002)
    hb.box("brass_aged", rx_v, ry_v, 1.355, 0.36, 0.30, 0.024, bevel=0.004)
    # Sculpted 3D Golden Eldritch Astrolabe / Sun-Disk Relic glowing warmly inside vitrine!
    rz_rel = 1.12
    hb.cyl("brass_aged", rx_v, ry_v, 0.97, 0.036, 0.020, 0.09, segs=8)
    outer_r = [(rx_v + math.cos(2*math.pi*i/16)*0.115, ry_v, rz_rel + math.sin(2*math.pi*i/16)*0.115) for i in range(16)]
    inner_r = [(rx_v + math.cos(2*math.pi*i/12)*0.072, ry_v + math.sin(2*math.pi*i/12)*0.03, rz_rel + math.sin(2*math.pi*i/12)*0.072) for i in range(12)]
    hb.tube("brass_aged", outer_r, radius=0.014, segs=6, closed=True)
    hb.tube("brass_aged", inner_r, radius=0.010, segs=5, closed=True)
    for k_sp in range(8):
        a = k_sp * math.pi * 0.25
        hb.tube("brass_aged", [(rx_v + math.cos(a)*0.055, ry_v, rz_rel + math.sin(a)*0.055),
                               (rx_v + math.cos(a)*0.145, ry_v, rz_rel + math.sin(a)*0.145)], radius=0.007, segs=4)
    hb.sphere("relic_glow", rx_v, ry_v, rz_rel, 0.044, sy=0.7, segs=10, rings=7)

    # =========================================================================
    # E. BREAKOUT 03: VERDIGRIS ROOF SKYLIGHT DOME WITH 12 BRASS RIBS & SPIRE!
    # =========================================================================
    # Low hipped oxidized verdigris-copper wing roofs
    hb.box("verdigris_copper", 0.0, by_c, 2.34, 3.06, 2.32, 0.14, bevel=0.028)
    # Raised standing-seam wing roof ribs
    for ix_w in (-1.32, -1.04, 1.04, 1.32):
        hb.tube("brass_aged", [(ix_w, by_c - 1.12, 2.41), (ix_w, by_c + 1.12, 2.41)], radius=0.014, segs=5)
    # Square stone/verdigris drum base supporting dome
    hb.box("marble_cream",     0.0, by_c, 2.48, 2.08, 2.08, 0.22, bevel=0.014)
    hb.box("verdigris_copper", 0.0, by_c, 2.61, 2.16, 2.16, 0.05, bevel=0.010)
    # Smooth Hemispherical (segs=24) Oxidized Verdigris-Copper Dome!
    d_rad, d_h, dz0 = 0.96, 0.78, 2.62
    d_prof = []
    for k in range(11):
        th = (k / 10.0) * (math.pi * 0.49)
        d_prof.append((max(0.08, d_rad * math.cos(th)), d_h * math.sin(th)))
    hb.lathe("verdigris_copper", 0.0, by_c, dz0, d_prof, segs=24, smooth=True, cap_bottom=True, cap_top=True)
    # 12 Raised Tarnished-Brass Meridian Ribs wrapping the dome!
    for i_m in range(12):
        ang = 2.0 * math.pi * i_m / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        rib_pts = [(ca*(d_rad*math.cos(th) + 0.018), by_c + sa*(d_rad*math.cos(th) + 0.018), dz0 + d_h*math.sin(th) + 0.012)
                   for th in [(k / 10.0)*(math.pi*0.48) for k in range(11)]]
        hb.tube("brass_aged", rib_pts, radius=0.016, segs=5)
    # Horizontal brass collar rings around dome + top lantern cap & slender brass spire finial!
    for th_r in (0.04, 0.55, 1.05):
        rr = d_rad * math.cos(th_r) + 0.020
        zr = dz0 + d_h * math.sin(th_r)
        hb.tube("brass_aged", [(math.cos(2*math.pi*i/24)*rr, by_c + math.sin(2*math.pi*i/24)*rr, zr) for i in range(24)],
                radius=0.016, segs=5, closed=True)
    hb.lathe("brass_aged", 0.0, by_c, dz0 + d_h - 0.01,
             [(0.18, 0.0), (0.14, 0.05), (0.075, 0.09), (0.095, 0.13), (0.028, 0.18), (0.008, 0.34)], segs=12)

    mesh = bpy.data.meshes.new("Museum_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Museum_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_museum(obj, mats, tex_size=2048):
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
    print(f"Museum UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("MuseumBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("MuseumBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    p_albedo = save_clean_webp(albedo_out, "museum-albedo.webp",   quality=92)
    p_normal = save_clean_webp(norm_out,   "museum-normal.webp",   quality=96)
    p_spec   = save_clean_webp(spec_out,   "museum-spec.webp",     quality=88)
    p_emiss  = save_clean_webp(em_out,     "museum-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    baked_mat = bpy.data.materials.new("Museum_Baked_PBR")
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

    add_l("Studio_Sun",  'SUN',  3.4, (1.00, 0.93, 0.82), (6.5, -7.5, 8.5), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 230.0, (0.70, 0.82, 0.95), (-6.8, -4.2, 5.5), (60, 0, -64), size=6.0)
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

    cam_data = bpy.data.cameras.new("MuseumCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 5.65
    cam_obj = bpy.data.objects.new("MuseumCam", cam_data)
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
    icon_path = os.path.join(ICONS_DIR, "icon-museum.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.type = 'PERSP'
    cam_data.lens = 38.0
    cam_obj.location = Vector((-4.95, -5.85, 4.10))
    cam_obj.rotation_euler = (Vector((0.0, 0.12, 1.55)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "museum_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 46.0
    cam_obj.location = Vector((-1.35, -3.55, 2.75))
    cam_obj.rotation_euler = (Vector((0.0, -1.28, 2.48)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "museum_pediment_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 48.0
    cam_obj.location = Vector((-1.05, -2.65, 1.35))
    cam_obj.rotation_euler = (Vector((0.0, -1.04, 1.05)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "museum_relic_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 44.0
    cam_obj.location = Vector((-2.65, -2.45, 4.15))
    cam_obj.rotation_euler = (Vector((0.0, 0.38, 2.95)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "museum_dome_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "museum.blend")
    glb_path   = os.path.join(BLENDER_DIR, "museum.glb")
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
            "name": "museum_baked_hero", "id": "museum_baked_hero", "uniqueId": 5001,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.74, 0.72, 0.70],
            "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 0.88, 0.72],
            "specularPower": 38,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("museum-albedo.webp",   level=1.0),
            "bumpTexture":     tex_slot("museum-normal.webp",   level=0.90),
            "specularTexture": tex_slot("museum-spec.webp",     level=1.0),
            "emissiveTexture": tex_slot("museum-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "museum_hero_baked", "id": "museum_hero_baked", "uniqueId": 5002, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "museum_baked_hero", "materialUniqueId": 5001,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "museum.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO MUSEUM v2 (1:1 Concept) -> museum.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_museum_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "museum")
    bake_and_export_museum(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
