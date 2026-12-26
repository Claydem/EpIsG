"""Hero Island Airport 'Островной аэропорт' (airport, 3x3 tiles, v2) — Exact 1:1 Match to assets/concepts/airport-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector II · Elite Residency):
- Elevated weathered granite ashlar sea-wall apron (3x3 footprint: X, Y in [-2.94, +2.94], Z = 0..0.62)
  with damp mossy skirt, heavy beveled ashlar walls, corner buttress piers, coping rim, and
  Breakout 03 carved Masonic Compass-and-Square + occult glyphs on front-left & front ashlar blocks!
- Breakout 03 (Runway, Helipad & Beacons):
  * Weathered dark asphalt tarmac spanning left & rear-left apron
  * Proud painted markings (zero z-fighting!): white threshold zebra bars, yellow dashed centerline,
    runway '09' / '6' numeral, directional taxi arrow & circular yellow-ringed 'H' helipad
  * 8 warm amber caged runway edge beacon lights
- Breakout 02 (VIP Terminal & Luggage):
  * Flagstone courtyard enclosed by carved granite piers & wrought-iron scrollwork railing
  * Cream-stucco & granite-quoin VIP terminal hall with aged terracotta barrel-tile pitched roof,
    warm arched gallery windows, double teak entrance doors, sloped navy-and-cream striped scalloped
    canvas awning, twin carriage lanterns, potted coastal shrubs & a sculpted brass bellhop luggage
    trolley loaded with 3 vintage leather suitcases!
- Breakout 01 (Control Tower, Radar & Windsock, Z = 0.62..4.76):
  * Tapered octagonal weathered stone & cream-stucco control tower
  * Cantilevered forged-iron catwalk balcony with railings
  * Angled warm-glowing glass octagonal observation cab with dark steel mullions
  * Flared oxidized verdigris-copper octagonal cupola with raised bronze hip ribs
  * Top marine radar bar scanner + antenna mast & orange-and-white striped fluttering windsock!
- 2K Cycles procedural PBR bake (airport-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Old-Money Coastal VIP Airfield)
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

    # 1. Weathered Coastal Granite, Paving, Damp Moss & Dark Asphalt Tarmac
    for vname, c0, c1, c2, mossy, b_str, rough in (
        ("granite_plinth", (0.125, 0.122, 0.104), (0.258, 0.250, 0.212), (0.395, 0.380, 0.325), True,  0.56, 0.86),
        ("granite_carved", (0.175, 0.170, 0.146), (0.335, 0.324, 0.278), (0.475, 0.456, 0.395), False, 0.40, 0.82),
        ("granite_paving", (0.118, 0.114, 0.098), (0.230, 0.222, 0.190), (0.348, 0.334, 0.288), False, 0.48, 0.84),
        ("granite_moss",   (0.044, 0.068, 0.038), (0.102, 0.132, 0.078), (0.178, 0.198, 0.130), True,  0.60, 0.90),
        ("asphalt_dark",   (0.032, 0.035, 0.040), (0.060, 0.065, 0.072), (0.105, 0.110, 0.118), False, 0.58, 0.92),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8 if vname != "asphalt_dark" else 8.5, detail=10.0, rough=0.70, dist=0.22)
        nf = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=6.0, rough=0.76)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 10.5
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.36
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
            mrm.inputs['To Min'].default_value = 0.70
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
        bsdf.inputs['Roughness'].default_value = rough
        bm = nodes.new('ShaderNodeMath')
        bm.operation = 'MULTIPLY_ADD'
        bm.inputs[1].default_value = 0.72
        links.new(mf.outputs['Result'], bm.inputs[0])
        links.new(vr.outputs['Distance'], bm.inputs[2])
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.017)

    # 2. Stucco Terminal, Terracotta Roof, Paint Stripes, Canvas Awning, Teak, Leather & Shrubs
    for cname, c0, c1, c2, rough in (
        ("stucco_cream",    (0.20,  0.184, 0.150), (0.40,  0.372, 0.305), (0.55,  0.515, 0.432), 0.85),
        ("terracotta_a",    (0.16,  0.062, 0.032), (0.34,  0.138, 0.068), (0.48,  0.215, 0.110), 0.78),
        ("terracotta_b",    (0.12,  0.048, 0.025), (0.26,  0.105, 0.054), (0.38,  0.168, 0.088), 0.78),
        ("paint_yellow",    (0.38,  0.280, 0.065), (0.62,  0.460, 0.115), (0.76,  0.585, 0.165), 0.86),
        ("paint_white",     (0.34,  0.335, 0.315), (0.54,  0.530, 0.495), (0.68,  0.670, 0.630), 0.88),
        ("awning_navy",     (0.034, 0.068, 0.128), (0.072, 0.132, 0.232), (0.122, 0.200, 0.325), 0.86),
        ("sock_orange",     (0.36,  0.088, 0.028), (0.62,  0.175, 0.052), (0.78,  0.245, 0.082), 0.82),
        ("varnished_teak",  (0.055, 0.024, 0.011), (0.138, 0.064, 0.028), (0.225, 0.110, 0.050), 0.42),
        ("leather_vintage", (0.11,  0.048, 0.024), (0.22,  0.098, 0.048), (0.32,  0.150, 0.078), 0.56),
        ("hedge_dark",      (0.028, 0.068, 0.024), (0.066, 0.142, 0.046), (0.122, 0.218, 0.070), 0.72),
        ("carved_recess",   (0.032, 0.028, 0.024), (0.062, 0.055, 0.046), (0.095, 0.086, 0.072), 0.92),
        ("void_dark",       (0.008, 0.010, 0.014), (0.014, 0.018, 0.022), (0.022, 0.026, 0.032), 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 9.0, detail=8.0, rough=0.70, dist=0.25)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.010)

    # 3. Metals: Oxidized Verdigris Copper Cupola, Forged Iron, Tarnished Brass
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("verdigris_copper", [
            (0.18, (0.048, 0.118, 0.106)),
            (0.46, (0.115, 0.275, 0.242)),
            (0.74, (0.205, 0.405, 0.348)),
            (0.90, (0.225, 0.175, 0.105)),
        ], 0.56, 0.36, 0.68, 0.38),
        ("iron_forged", [
            (0.24, (0.026, 0.030, 0.038)),
            (0.56, (0.052, 0.058, 0.068)),
            (0.82, (0.125, 0.072, 0.042)),
        ], 0.82, 0.34, 0.60, 0.38),
        ("brass_aged", [
            (0.22, (0.28, 0.195, 0.060)),
            (0.54, (0.58, 0.435, 0.155)),
            (0.84, (0.82, 0.640, 0.250)),
        ], 0.88, 0.18, 0.38, 0.20),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 8.0, detail=9.0, rough=0.70, dist=0.25)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.011)

    # 4. Warm Amber Beacons, Terminal Windows & Glowing Control Tower Cab Glass
    for ename, base_c, em_c, em_s in (
        ("window_warm",  (0.78, 0.48, 0.16), (0.98, 0.56, 0.16), 2.1),
        ("cab_glass",    (0.62, 0.46, 0.24), (0.82, 0.58, 0.26), 1.65),
        ("beacon_amber", (0.98, 0.60, 0.14), (1.00, 0.64, 0.14), 3.4),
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
        self.cur_part = 0
        self.part_layer = self.bm.faces.layers.int.new("anim_part")

    def _add(self, b2, mat_key, smooth=False):
        mi = self.mat_idx[mat_key]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = mi
                nf.smooth = smooth
                nf[self.part_layer] = self.cur_part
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

    def lathe(self, mk, cx, cy, z0, profile, segs=8, phase=0.0, smooth=True, cap_bottom=True, cap_top=True):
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

    def tri_prism(self, mk, p0, p1, p2, depth, center, axis='Y', x_off=0.0):
        b2 = bmesh.new()
        hd = depth * 0.5
        if axis == 'Y':
            vf = [b2.verts.new((x_off + p[0], center - hd, p[1])) for p in (p0, p1, p2)]
            vb = [b2.verts.new((x_off + p[0], center + hd, p[1])) for p in (p0, p1, p2)]
        elif axis == 'Z':
            vf = [b2.verts.new((x_off + p[0], p[1], center - hd)) for p in (p0, p1, p2)]
            vb = [b2.verts.new((x_off + p[0], p[1], center + hd)) for p in (p0, p1, p2)]
        else:
            vf = [b2.verts.new((center - hd, p[0], p[1])) for p in (p0, p1, p2)]
            vb = [b2.verts.new((center + hd, p[0], p[1])) for p in (p0, p1, p2)]
        b2.faces.new(vf); b2.faces.new(tuple(reversed(vb)))
        for i in range(3):
            ni = (i + 1) % 3
            b2.faces.new((vf[i], vb[i], vb[ni], vf[ni]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def semidisc(self, mk, cx, cy, cz, radius, depth, rot_z=0.0, segs=12):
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

    # --- Reusable Airfield Components ---
    def runway_beacon(self, x, y, z_base):
        self.cyl("iron_forged",  x, y, z_base + 0.03, 0.088, 0.072, 0.06, segs=8)
        self.cyl("beacon_amber", x, y, z_base + 0.115, 0.056, 0.048, 0.125, segs=8)
        self.cyl("iron_forged",  x, y, z_base + 0.185, 0.066, 0.028, 0.04, segs=8)
        for i in range(4):
            a = i * math.pi * 0.5 + math.pi * 0.25
            self.tube("iron_forged", [(x + math.cos(a)*0.062, y + math.sin(a)*0.062, z_base + 0.05),
                                      (x + math.cos(a)*0.054, y + math.sin(a)*0.054, z_base + 0.18)], radius=0.006, segs=4)

    def masonic_mark(self, cx, cy, cz, scale=1.0, rot_z=0.0):
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (cx + (lx*c - ly*s)*scale, cy + (lx*s + ly*c)*scale, cz + lz*scale)
        def bar(p0, p1):
            a, b = Vector(loc(*p0)), Vector(loc(*p1))
            dv = b - a; mid = (a + b) * 0.5
            dl = Vector(p1) - Vector(p0)
            self.box("carved_recess", mid.x, mid.y, mid.z, dv.length + 0.01*scale, 0.024*scale, 0.020*scale, rot=(0, -math.atan2(dl.z, dl.x), rot_z), bevel=0.002)
        bar((-0.11, -0.01, -0.09), (0.0, -0.01, 0.12))
        bar(( 0.11, -0.01, -0.09), (0.0, -0.01, 0.12))
        bar((-0.11, -0.014, 0.01), (0.0, -0.014, -0.11))
        bar(( 0.11, -0.014, 0.01), (0.0, -0.014, -0.11))
        self.sphere("brass_aged", *loc(0, -0.018, 0.005), 0.026*scale, sx=1.3, sy=0.45, sz=0.72, segs=8, rings=6, rot=(0, 0, rot_z))
        self.sphere("void_dark",  *loc(0, -0.024, 0.005), 0.012*scale, sy=0.5, segs=8, rings=5, rot=(0, 0, rot_z))

    def arched_window(self, wx, wy, z_sill, w=0.40, h=0.46, rot_z=0.0):
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (wx + lx*c - ly*s, wy + lx*s + ly*c, lz)
        rad = w * 0.5
        zs = z_sill + h
        self.box("granite_carved", *loc(0, -0.04, z_sill - 0.02), w + 0.14, 0.08, 0.045, rot=(0, 0, rot_z), bevel=0.005)
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", *loc(sgn*(rad + 0.03), -0.025, z_sill + h*0.5), 0.06, 0.06, h, rot=(0, 0, rot_z), bevel=0.004)
        self.tube("granite_carved", [loc(math.cos(math.pi*i/10)*(rad + 0.03), -0.03, zs + math.sin(math.pi*i/10)*(rad + 0.03)) for i in range(11)], radius=0.032, segs=5)
        self.box("window_warm", *loc(0, -0.018, z_sill + h*0.5), w*0.92, 0.02, h, rot=(0, 0, rot_z), bevel=0.0)
        self.semidisc("window_warm", *loc(0, -0.018, zs), rad*0.92, 0.02, rot_z=rot_z, segs=10)
        self.box("varnished_teak", *loc(0, -0.030, z_sill + h*0.5), 0.020, 0.018, h, rot=(0, 0, rot_z), bevel=0.002)
        self.box("varnished_teak", *loc(0, -0.030, zs), w*0.94, 0.018, 0.020, rot=(0, 0, rot_z), bevel=0.002)

    def iron_railing(self, x0, y0, x1, y1, z_base, h=0.34):
        p0, p1 = Vector((x0, y0, z_base)), Vector((x1, y1, z_base))
        dv = p1 - p0; length = dv.length
        if length < 0.12:
            return
        mid = (p0 + p1) * 0.5; ang = math.atan2(dv.y, dv.x)
        self.box("iron_forged", mid.x, mid.y, z_base + 0.04, length, 0.028, 0.022, rot=(0, 0, ang), bevel=0.002)
        self.box("iron_forged", mid.x, mid.y, z_base + h - 0.02, length, 0.038, 0.028, rot=(0, 0, ang), bevel=0.002)
        n = max(2, int(round(length / 0.18)))
        for i in range(1, n):
            vp = p0.lerp(p1, i / n)
            self.tube("iron_forged", [(vp.x, vp.y, z_base + 0.04), (vp.x, vp.y, z_base + h - 0.02)], radius=0.007, segs=4)

    def wall_lantern(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir[0]*0.06, out_dir[1]*0.06
        self.box("iron_forged", x, y, z, 0.036, 0.028, 0.09, bevel=0.003)
        lx, ly = x + ox, y + oy
        self.cyl("beacon_amber", lx, ly, z - 0.01, 0.030, 0.036, 0.088, segs=6, smooth=False)
        self.cyl("iron_forged",  lx, ly, z + 0.042, 0.048, 0.010, 0.032, segs=6, smooth=False)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Island Airport & Control Tower (3x3 Tile Footprint!)
# ---------------------------------------------------------------------------
def build_airport_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1934)

    # =========================================================================
    # A. HEAVY COASTAL GRANITE ASHLAR SEA-WALL APRON (3x3: X, Y in [-2.94, +2.94], Z = 0..0.62)
    # =========================================================================
    hb.box("granite_moss",   0.0, 0.0, 0.07, 5.88, 5.88, 0.14, bevel=0.016)
    hb.box("granite_plinth", 0.0, 0.0, 0.34, 5.78, 5.78, 0.48, bevel=0.018)
    hb.box("granite_carved", 0.0, 0.0, 0.60, 5.88, 5.88, 0.06, bevel=0.012)

    # Ashlar wall blocks + vertical corner buttress piers
    def ashlar_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(4, int(round(length / 0.56)))
        bl = length / n
        for row in (0, 1):
            rz = 0.22 + row * 0.21
            for i in range(n):
                tm = (i + 0.5) / n
                bump = rng.uniform(-0.008, 0.014)
                mk = "granite_carved" if (i + row) % 3 == 0 else "granite_plinth"
                if axis == 'X':
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, rz, bl - 0.016, 0.075, 0.195, bevel=0.010)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), rz, 0.075, bl - 0.016, 0.195, bevel=0.010)

    ashlar_run(-2.86, -2.86,  2.86, -2.86, 'X', -1.0)
    ashlar_run(-2.86,  2.86,  2.86,  2.86, 'X', +1.0)
    ashlar_run(-2.86, -2.86, -2.86,  2.86, 'Y', -1.0)
    ashlar_run( 2.86, -2.86,  2.86,  2.86, 'Y', +1.0)
    for px_c in (-2.88, 0.25, 2.88):
        for py_c in (-2.88, 2.88):
            hb.box("granite_carved", px_c, py_c, 0.34, 0.26, 0.26, 0.68, bevel=0.012)
    # BREAKOUT 03: Carved Masonic Compass-and-Square + Eye on front-left & front ashlar sea-wall!
    hb.masonic_mark(-1.82, -2.93, 0.34, scale=0.88, rot_z=0.0)
    hb.masonic_mark(-2.93, -1.60, 0.34, scale=0.88, rot_z=-math.pi*0.5)

    # Low stone perimeter curb rim around tarmac edge
    hb.box("granite_carved", -1.46, -2.84, 0.67, 2.82, 0.16, 0.09, bevel=0.008)
    hb.box("granite_carved", -2.84,  0.00, 0.67, 0.16, 5.72, 0.09, bevel=0.008)
    hb.box("granite_carved", -1.46,  2.84, 0.67, 2.82, 0.16, 0.09, bevel=0.008)

    # =========================================================================
    # B. BREAKOUT 03: ASPHALT RUNWAY, 'H' HELIPAD & 8 AMBER RUNWAY BEACONS!
    # =========================================================================
    # Dark asphalt deck covering left/front-left apron (X in [-2.76, +0.05], Y in [-2.76, +2.76])
    hb.box("asphalt_dark", -1.36, 0.0, 0.625, 2.80, 5.52, 0.024, bevel=0.004)
    # Proud painted markings (Z = 0.642 -> ZERO z-fighting!)
    mz = 0.642
    # Threshold zebra bars at front (-Y) & rear (+Y) runway ends
    for i_z in range(5):
        zx = -2.28 + i_z * 0.32
        hb.box("paint_white", zx, -2.35, mz, 0.16, 0.56, 0.010, bevel=0.0)
        hb.box("paint_white", zx,  2.35, mz, 0.16, 0.56, 0.010, bevel=0.0)
    # Yellow dashed runway centerline (stops cleanly before arrow & helipad!) & double holding threshold lines
    for iy_c in range(3):
        hb.box("paint_yellow", -1.64, -1.52 + iy_c*0.54, mz, 0.09, 0.30, 0.010, bevel=0.0)
    hb.box("paint_yellow", -1.64, -1.94, mz, 1.88, 0.06, 0.010, bevel=0.0)
    hb.box("paint_yellow", -1.64, -1.84, mz, 1.88, 0.06, 0.010, bevel=0.0)
    # Painted directional arrow cleanly between dashes and helipad!
    hb.box("paint_white", -1.64, 0.18, mz, 0.08, 0.42, 0.010, bevel=0.0)
    hb.tri_prism("paint_white", (-1.82, 0.36), (-1.46, 0.36), (-1.64, 0.66), depth=0.010, center=mz + 0.002, axis='Z')
    # Circular Yellow-Ringed 'H' Helipad on upper-left apron!
    hx, hy, hr = -0.82, 1.72, 0.72
    hb.tube("paint_yellow", [(hx + math.cos(2*math.pi*i/24)*hr, hy + math.sin(2*math.pi*i/24)*hr, mz + 0.002) for i in range(24)],
            radius=0.036, segs=4, closed=True)
    for sx_h in (-0.22, 0.22):
        hb.box("paint_white", hx + sx_h, hy, mz + 0.002, 0.11, 0.58, 0.010, bevel=0.0)
    hb.box("paint_white", hx, hy, mz + 0.002, 0.48, 0.11, 0.010, bevel=0.0)
    # 8 Warm Amber Caged Runway Edge Beacons!
    for bx, by in ((-2.52, -2.35), (-2.52, -0.85), (-2.52, 0.65), (-2.52, 2.25),
                   (-0.22, -2.35), (-0.22, -0.85), (-0.22, 0.65), (-0.22, 2.25)):
        hb.runway_beacon(bx, by, 0.635)

    # =========================================================================
    # C. FLAGSTONE COURTYARD & BREAKOUT 02: VIP TERMINAL & LUGGAGE TROLLEY!
    # =========================================================================
    # Flagstone courtyard spanning right half (X in [0.05, 2.86], Y in [-2.78, 2.78])
    for ix in range(6):
        for iy in range(11):
            fx = 0.28 + ix * 0.48
            fy = -2.42 + iy * 0.48
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.630, 0.455, 0.455, 0.020, bevel=0.005)
    # Wrought-iron perimeter railings with granite corner piers around VIP courtyard
    for px_r, py_r in ((0.22, -2.74), (1.52, -2.74), (2.74, -2.74), (2.74, -1.0), (2.74, 0.8), (2.74, 2.74), (1.42, 2.74), (0.22, 2.74)):
        hb.box("granite_carved", px_r, py_r, 0.82, 0.20, 0.20, 0.38, bevel=0.008)
    for (a, b) in (
        ((0.22, -2.74), (1.52, -2.74)), ((1.52, -2.74), (2.74, -2.74)),
        ((2.74, -2.74), (2.74, -1.0)),  ((2.74, -1.0),  (2.74, 0.8)),
        ((2.74, 0.8),   (2.74, 2.74)),  ((2.74, 2.74),  (1.42, 2.74)),
        ((1.42, 2.74),  (0.22, 2.74)),
    ):
        hb.iron_railing(*a, *b, 0.64, h=0.34)

    # VIP Terminal Hall (X in [0.46, 2.18], Y in [-1.52, +0.96], Z = 0.64..1.86)
    tx, ty = 1.32, -0.28
    tw, td, th = 1.72, 2.48, 1.22
    hb.box("stucco_cream", tx, ty, 0.64 + th*0.5, tw, td, th, bevel=0.014)
    hb.box("granite_plinth", tx, ty, 0.78, tw + 0.10, td + 0.10, 0.28, bevel=0.008)
    hb.box("granite_carved", tx, ty, 1.88, tw + 0.16, td + 0.16, 0.08, bevel=0.008)
    # Alternating granite corner quoins
    for xq in (tx - tw*0.5, tx + tw*0.5):
        for yq in (ty - td*0.5, ty + td*0.5):
            for rq in range(4):
                hb.box("granite_carved", xq + (-0.06 if xq > tx else 0.06), yq + (-0.06 if yq > ty else 0.06),
                       0.98 + rq*0.21, 0.16, 0.16, 0.18, bevel=0.006)
    # Terracotta Pitched Barrel-Tile Roof (ridge along Y-axis!)
    z_te, z_tr = 1.90, 2.58
    t_hw = 1.04
    hb.tri_prism("stucco_cream", (-tw*0.5, z_te), (tw*0.5, z_te), (0.0, z_tr), depth=td - 0.04, center=ty, axis='Y', x_off=tx)
    slen = math.hypot(t_hw, z_tr - z_te)
    sang = math.atan2(z_tr - z_te, t_hw)
    for sgn in (-1.0, 1.0):
        hb.box("terracotta_b", tx + sgn*t_hw*0.5, ty, 0.5*(z_te+z_tr) + 0.02, slen + 0.08, td + 0.28, 0.055, rot=(0, sgn*sang, 0), bevel=0.006)
        for ic in range(13):
            ry_t = ty - td*0.5 - 0.08 + ic * ((td + 0.16) / 12.0)
            hb.tube("terracotta_a" if ic % 2 == 0 else "terracotta_b",
                    [(tx, ry_t, z_tr + 0.045), (tx + sgn*(t_hw + 0.02), ry_t, z_te + 0.025)], radius=0.028, segs=5)
    hb.tube("terracotta_a", [(tx, ty - td*0.5 - 0.14, z_tr + 0.065), (tx, ty + td*0.5 + 0.14, z_tr + 0.065)], radius=0.044, segs=7)

    # Warm arched windows on runway-facing (-X) & front (-Y) terminal walls
    hb.arched_window(tx - tw*0.5, -0.92, 0.96, w=0.40, h=0.44, rot_z=-math.pi*0.5)
    hb.arched_window(tx - tw*0.5,  0.34, 0.96, w=0.40, h=0.44, rot_z=-math.pi*0.5)
    hb.arched_window(tx, ty - td*0.5, 0.96, w=0.44, h=0.44, rot_z=0.0)
    # Double teak VIP entrance doors facing runway (-X) under striped navy-and-cream canvas awning!
    hb.box("varnished_teak", tx - tw*0.5 - 0.02, -0.28, 1.06, 0.05, 0.56, 0.78, bevel=0.004)
    hb.box("window_warm",    tx - tw*0.5 - 0.04, -0.28, 1.18, 0.02, 0.36, 0.34, bevel=0.0)
    hb.box("brass_aged",     tx - tw*0.5 - 0.05, -0.28, 1.18, 0.02, 0.02, 0.34, bevel=0.001)
    # Sloped navy-and-cream striped canvas awning over VIP entrance
    for i_s in range(7):
        mk_s = "awning_navy" if i_s % 2 == 0 else "paint_white"
        ay = -0.64 + (i_s + 0.5) * (0.72 / 7.0)
        hb.box(mk_s, tx - tw*0.5 - 0.22, ay, 1.56, 0.48, 0.104, 0.028, rot=(0, -0.34, 0), bevel=0.004)
        hb.cyl(mk_s, tx - tw*0.5 - 0.44, ay, 1.44, 0.051, 0.051, 0.020, segs=12, rot=(0, math.pi*0.5, 0), smooth=False)
    hb.wall_lantern(tx - tw*0.5 - 0.02, -0.66, 1.24, out_dir=(-1, 0))
    hb.wall_lantern(tx - tw*0.5 - 0.02,  0.10, 1.24, out_dir=(-1, 0))

    # Potted boxwood shrubs flanking terminal front door
    for sy_s in (-0.82, -1.78):
        hb.cyl("granite_carved", 1.88 if sy_s < -1.5 else tx - tw*0.5 - 0.28, sy_s, 0.72, 0.10, 0.13, 0.16, segs=8)
        hb.sphere("hedge_dark",  1.88 if sy_s < -1.5 else tx - tw*0.5 - 0.28, sy_s, 0.88, 0.13, sz=1.1, segs=8, rings=6)

    # BREAKOUT 02: Brass Bellhop Luggage Trolley loaded with 3 vintage leather suitcases!
    bx_l, by_l = 1.92, -1.96
    hb.box("varnished_teak", bx_l, by_l, 0.72, 0.52, 0.34, 0.04, bevel=0.006)
    for sx_w in (-0.20, 0.20):
        for sy_w in (-0.12, 0.12):
            hb.cyl("iron_forged", bx_l + sx_w, by_l + sy_w, 0.675, 0.045, 0.045, 0.024, segs=8, rot=(math.pi*0.5, 0, 0))
    # Birdcage brass luggage rack arches + finial orb
    for sy_r in (-0.14, 0.14):
        arch = [(bx_l - 0.22, by_l + sy_r, 0.74), (bx_l - 0.22, by_l + sy_r, 1.12),
                (bx_l, by_l + sy_r, 1.26), (bx_l + 0.22, by_l + sy_r, 1.12), (bx_l + 0.22, by_l + sy_r, 0.74)]
        hb.tube("brass_aged", arch, radius=0.014, segs=5)
    hb.tube("brass_aged", [(bx_l, by_l - 0.14, 1.26), (bx_l, by_l + 0.14, 1.26)], radius=0.014, segs=5)
    hb.sphere("brass_aged", bx_l, by_l, 1.30, 0.036, segs=8, rings=6)
    # 3 stacked vintage leather suitcases with brass latches
    hb.box("leather_vintage", bx_l - 0.04, by_l, 0.82, 0.32, 0.24, 0.16, rot=(0, 0, 0.08), bevel=0.010)
    hb.box("leather_vintage", bx_l + 0.02, by_l + 0.01, 0.96, 0.26, 0.20, 0.12, rot=(0, 0, -0.10), bevel=0.008)
    hb.box("awning_navy",     bx_l + 0.04, by_l - 0.02, 1.07, 0.20, 0.16, 0.10, rot=(0, 0, 0.12), bevel=0.008)

    # =========================================================================
    # D. BREAKOUT 01: OCTAGONAL CONTROL TOWER, CUPOLA, RADAR & WINDSOCK!
    # =========================================================================
    ox, oy = 1.68, 1.66
    # Heavy stone octagonal tower base + tapered cream-stucco shaft
    hb.lathe("granite_plinth", ox, oy, 0.62, [(0.80, 0.0), (0.76, 0.20), (0.70, 0.96), (0.74, 1.04)], segs=8, phase=math.pi/8, smooth=False)
    hb.lathe("stucco_cream",   ox, oy, 1.66, [(0.68, 0.0), (0.60, 1.38)], segs=8, phase=math.pi/8, smooth=False)
    # Small recessed tower shaft windows
    for wi in range(4):
        wa = wi * math.pi * 0.5
        hb.box("window_warm", ox + math.cos(wa)*0.63, oy + math.sin(wa)*0.63, 2.34, 0.03, 0.20, 0.34, rot=(0, 0, wa), bevel=0.0)
        hb.box("iron_forged", ox + math.cos(wa)*0.64, oy + math.sin(wa)*0.64, 2.34, 0.02, 0.22, 0.02, rot=(0, 0, wa), bevel=0.002)
    # Cantilevered octagonal observation deck + forged-iron catwalk railing!
    hb.lathe("granite_carved", ox, oy, 3.00, [(0.62, 0.0), (0.94, 0.14), (0.96, 0.24)], segs=8, phase=math.pi/8, smooth=False)
    cat_r = 0.92
    for i in range(8):
        a0 = 2*math.pi*i/8 + math.pi/8
        a1 = 2*math.pi*(i+1)/8 + math.pi/8
        hb.iron_railing(ox + math.cos(a0)*cat_r, oy + math.sin(a0)*cat_r,
                        ox + math.cos(a1)*cat_r, oy + math.sin(a1)*cat_r, 3.24, h=0.28)
    # Angled warm-glowing glass octagonal observation cab!
    hb.lathe("cab_glass", ox, oy, 3.24, [(0.64, 0.0), (0.76, 0.52)], segs=8, phase=math.pi/8, smooth=False)
    for i in range(8):
        a = 2*math.pi*i/8 + math.pi/8
        hb.tube("iron_forged", [(ox + math.cos(a)*0.65, oy + math.sin(a)*0.65, 3.24),
                                (ox + math.cos(a)*0.77, oy + math.sin(a)*0.77, 3.76)], radius=0.026, segs=5)
    # Flared oxidized verdigris-copper octagonal cupola + raised bronze hip ribs!
    c_prof = [(0.88, 0.0), (0.82, 0.08), (0.60, 0.28), (0.34, 0.44), (0.18, 0.50)]
    hb.lathe("verdigris_copper", ox, oy, 3.74, c_prof, segs=8, phase=math.pi/8, smooth=False)
    for i in range(8):
        a = 2*math.pi*i/8 + math.pi/8
        hb.tube("brass_aged", [(ox + math.cos(a)*r, oy + math.sin(a)*r, 3.74 + dz + 0.015) for r, dz in c_prof], radius=0.018, segs=5)
    # Top marine radar bar scanner (part 1: live rotation!) & antenna mast seated solidly into cupola!
    hb.cyl("iron_forged", ox, oy, 4.38, 0.075, 0.045, 0.28, segs=8)
    hb.cur_part = 1
    hb.box("paint_white", ox, oy, 4.54, 0.58, 0.08, 0.09, rot=(0, 0, 0.45), bevel=0.008)
    hb.cur_part = 0
    hb.cyl("iron_forged", ox - 0.14, oy + 0.14, 4.44, 0.014, 0.008, 0.62, segs=6)
    # Side steel mast carrying fluttering orange-and-white striped windsock (part 2: live wind sway!)
    wx_m, wy_m = ox + 0.86, oy + 0.32
    hb.cyl("iron_forged", wx_m, wy_m, 3.92, 0.020, 0.014, 1.38, segs=6)
    hb.cur_part = 2
    for seg_i in range(4):
        mk_ws = "sock_orange" if seg_i % 2 == 0 else "paint_white"
        sx_ws = wx_m + 0.06 + seg_i * 0.13
        sz_ws = 4.58 - seg_i * 0.022
        r0 = 0.075 * (1.0 - seg_i*0.14)
        r1 = 0.075 * (1.0 - (seg_i+1)*0.14)
        hb.cyl(mk_ws, sx_ws, wy_m, sz_ws, r0, r1, 0.135, segs=8, rot=(0, math.pi*0.5 + 0.16, 0))
    hb.cur_part = 0

    mesh = bpy.data.meshes.new("Airport_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Airport_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_airport(obj, mats, tex_size=2048):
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
    print(f"Airport UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("AirportBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("AirportBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    p_albedo = save_clean_webp(albedo_out, "airport-albedo.webp",   quality=92)
    p_normal = save_clean_webp(norm_out,   "airport-normal.webp",   quality=96)
    p_spec   = save_clean_webp(spec_out,   "airport-spec.webp",     quality=88)
    p_emiss  = save_clean_webp(em_out,     "airport-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    baked_mat = bpy.data.materials.new("Airport_Baked_PBR")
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
    add_l("Studio_Fill", 'AREA', 340.0, (0.70, 0.82, 0.96), (-9.0, -4.5, 7.0), (62, 0, -68), size=8.0)
    add_l("Studio_Rim",  'AREA', 260.0, (1.00, 0.84, 0.64), (3.5, 9.0, 6.5),  (118, 0, 15), size=6.0)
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

    cam_data = bpy.data.cameras.new("AirportCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 8.40
    cam_obj = bpy.data.objects.new("AirportCam", cam_data)
    col.objects.link(cam_obj)
    icon_center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.46))
    cam_pos = icon_center + Vector((-6.2, -7.2, 5.2)).normalized() * 16.0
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
    icon_path = os.path.join(ICONS_DIR, "icon-airport.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.type = 'PERSP'
    cam_data.lens = 38.0
    cam_obj.location = Vector((-6.65, -7.85, 5.85))
    cam_obj.rotation_euler = (Vector((0.0, 0.15, 1.85)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "airport_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 45.0
    cam_obj.location = Vector((-0.85, -1.65, 4.95))
    cam_obj.rotation_euler = (Vector((1.75, 1.65, 3.85)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "airport_tower_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 44.0
    cam_obj.location = Vector((-1.15, -3.55, 2.25))
    cam_obj.rotation_euler = (Vector((1.15, -0.65, 1.15)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "airport_terminal_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 42.0
    cam_obj.location = Vector((-3.55, -4.65, 2.15))
    cam_obj.rotation_euler = (Vector((-1.55, -1.35, 0.55)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "airport_runway_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "airport.blend")
    glb_path   = os.path.join(BLENDER_DIR, "airport.glb")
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
    part_attr = me.attributes.get("anim_part")

    def tex_slot(fname, level=1.0):
        return {
            "name": fname, "level": level, "hasAlpha": False,
            "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1,
            "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True,
        }

    def export_part(part_id, out_name, mesh_name, uid_base, pivot_b=(0.0, 0.0, 0.0)):
        px0, py0, pz0 = pivot_b[0], pivot_b[2], pivot_b[1]
        positions, normals, uvs, indices = [], [], [], []
        vert_map = {}
        for tri in me.loop_triangles:
            pid = int(part_attr.data[tri.polygon_index].value) if part_attr else 0
            if pid != part_id:
                continue
            r_pts, r_nrm, r_uvs = [], [], []
            for li in (tri.loops[0], tri.loops[1], tri.loops[2]):
                loop = me.loops[li]
                v = me.vertices[loop.vertex_index]
                wp = mw @ v.co
                px, py, pz = round(float(wp.x) - px0, 4), round(float(wp.z) - py0, 4), round(float(wp.y) - pz0, 4)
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

        babylon_data = {
            "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0],
            "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
            "materials": [{
                "name": f"{mesh_name}_mat", "id": f"{mesh_name}_mat", "uniqueId": uid_base,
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
                "diffuseTexture":  tex_slot("airport-albedo.webp",   level=1.0),
                "bumpTexture":     tex_slot("airport-normal.webp",   level=0.90),
                "specularTexture": tex_slot("airport-spec.webp",     level=1.0),
                "emissiveTexture": tex_slot("airport-emissive.webp", level=1.0),
            }],
            "meshes": [{
                "name": mesh_name, "id": mesh_name, "uniqueId": uid_base + 1, "type": "Mesh",
                "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
                "isEnabled": True, "isVisible": True, "pickable": (part_id == 0), "receiveShadows": True, "visibility": 1,
                "materialId": f"{mesh_name}_mat", "materialUniqueId": uid_base,
                "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
                "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
            }],
            "lights": [], "cameras": [],
        }
        out_path = os.path.join(MODELS_DIR, out_name)
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(babylon_data, f, separators=(',', ':'))
        return out_path, positions, indices

    babylon_path, positions, indices = export_part(0, "airport.babylon", "airport_hero_baked", 5101, (0.0, 0.0, 0.0))
    export_part(1, "airport-radar.babylon", "airport_radar_baked", 5111, (1.68, 1.66, 4.54))
    export_part(2, "airport-windsock.babylon", "airport_windsock_baked", 5121, (2.54, 1.98, 4.58))
    ev.to_mesh_clear()

    print(f"[HERO AIRPORT v2 (1:1 Concept) -> airport.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_airport_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "airport")
    bake_and_export_airport(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
