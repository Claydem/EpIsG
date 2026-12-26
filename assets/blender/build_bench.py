"""Hero Promenade Bench 'Скамья' (bench, 1x1 tile, v2) — Exact 1:1 Match to assets/concepts/bench-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector II · Elite Residency):
- Breakout 02 (Granite Flagstone Pad):
  * Chamfered weathered granite curb stone frame (1x1 footprint: X, Y in [-0.94, +0.94], Z = 0..0.14)
  * Damp mossy lower skirt, recessed beveled irregular flagstones, 3 carved stepped corner stone
    bollards (front-left, front-right, back-right matching bench-spec.jpg!), and trailing 3D coastal ivy
- Breakout 01 & 03 (Teak Slat Seat, Forged Cast-Iron Scrollwork & Brass Lion-Paw Armrests):
  * 2 ornate forged cast-iron scrollwork side frames with cabriole curved legs, back sweep,
    graceful S/C-scroll volutes & inner iron rosettes
  * 9 contoured varnished-teak seat & backrest slats secured with tarnished-brass carriage bolts
  * Sculpted tarnished-brass lion-paw armrest grip caps terminating both curved armrests!
- 2K Cycles procedural PBR bake (bench-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.125, 0.122, 0.104), (0.258, 0.248, 0.210), (0.395, 0.378, 0.322), True,  0.54),
        ("granite_carved", (0.170, 0.165, 0.140), (0.328, 0.315, 0.268), (0.468, 0.448, 0.385), False, 0.42),
        ("granite_paving", (0.118, 0.114, 0.098), (0.228, 0.220, 0.186), (0.345, 0.330, 0.282), False, 0.48),
        ("granite_moss",   (0.044, 0.068, 0.038), (0.102, 0.132, 0.078), (0.178, 0.198, 0.130), True,  0.60),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=10.0, rough=0.68, dist=0.22)
        nf = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 11.5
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
            mrm.inputs['From Max'].default_value = 0.09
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
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.015)

    # Varnished Teak Slats
    m, nt, nodes, links, bsdf, tc = make_base("varnished_teak")
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.6, 11.0, 7.0)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ng = add_noise(nodes, links, mp.outputs['Vector'], 5.2, detail=9.0, rough=0.66, dist=0.72)
    rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.20, (0.062,0.028,0.012)), (0.52, (0.165,0.078,0.032)), (0.84, (0.285,0.145,0.062))])
    links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.34
    add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=0.38, dist=0.010)

    # Forged Cast Iron & Tarnished Brass Lion-Paw Armrests
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("iron_forged", [(0.24, (0.022,0.026,0.034)), (0.56, (0.048,0.056,0.066)), (0.84, (0.115,0.072,0.044))], 0.84, 0.30, 0.56, 0.34),
        ("brass_aged",  [(0.22, (0.30, 0.21, 0.065)), (0.54, (0.62, 0.46, 0.165)), (0.84, (0.86, 0.68, 0.275))], 0.90, 0.16, 0.36, 0.18),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=9.0, rough=0.70, dist=0.24)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    for fname, c0, c1, c2, rough in (
        ("ivy_leaf",  (0.036, 0.092, 0.028), (0.082, 0.180, 0.052), (0.150, 0.268, 0.078), 0.54),
        ("bark_dark", (0.050, 0.036, 0.024), (0.102, 0.072, 0.048), (0.162, 0.114, 0.074), 0.88),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.009)

    return mats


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

    def sphere(self, mk, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, segs=10, rings=7, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.018, segs=7, smooth=True, closed=False):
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

    def ivy_vine(self, pts, leaves_per_seg=8, seed=11):
        rng = random.Random(seed)
        self.tube("bark_dark", pts, radius=lambda t: 0.008*(1.0 - 0.35*t), segs=5)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t) + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(-0.015, 0.018)))
                self.ivy_leaf(*p, scale=0.044*rng.uniform(0.75, 1.32),
                              rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, 6.28)))


def build_bench_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1918)

    # =========================================================================
    # A. BREAKOUT 02: GRANITE FLAGSTONE PAD, CORNER BOLLARDS & TRAILING IVY!
    # =========================================================================
    hb.box("granite_moss",   0.0, 0.0, 0.035, 1.84, 1.68, 0.07, bevel=0.012)
    hb.box("granite_plinth", 0.0, 0.0, 0.095, 1.76, 1.60, 0.09, bevel=0.010)
    # Beveled ashlar perimeter curb stones
    for sgn in (-1.0, 1.0):
        for i in range(5):
            cx_k = -0.68 + i * 0.34
            hb.box("granite_carved" if i % 2 == 0 else "granite_plinth",
                   cx_k, sgn*0.76, 0.115, 0.322, 0.13, 0.095, bevel=0.008)
        for j in range(4):
            cy_k = -0.52 + j * 0.345
            hb.box("granite_carved" if j % 2 == 0 else "granite_plinth",
                   sgn*0.84, cy_k, 0.115, 0.13, 0.328, 0.095, bevel=0.008)
    # Flagstone paving tiles recessed cleanly inside curb
    for ix in range(4):
        for iy in range(4):
            fx = -0.56 + ix * 0.375 + rng.uniform(-0.012, 0.012)
            fy = -0.49 + iy * 0.325 + rng.uniform(-0.010, 0.010)
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.142, 0.348, 0.302, 0.030, bevel=0.008)
    # 3 Carved Stepped Corner Stone Bollards matching bench-spec.jpg!
    for bx_c, by_c in ((-0.84, -0.76), (0.84, -0.76), (0.84, 0.76)):
        hb.box("granite_plinth", bx_c, by_c, 0.16, 0.18, 0.18, 0.08, bevel=0.008)
        hb.box("granite_carved", bx_c, by_c, 0.27, 0.135, 0.135, 0.16, bevel=0.008)
        hb.box("granite_carved", bx_c, by_c, 0.365, 0.165, 0.165, 0.045, bevel=0.008)
        hb.box("granite_carved", bx_c, by_c, 0.405, 0.11, 0.11, 0.045, bevel=0.010)
    # Trailing 3D coastal ivy vines hugging corners!
    hb.ivy_vine([(0.44, -0.72, 0.16), (0.64, -0.68, 0.17), (0.80, -0.56, 0.17)], leaves_per_seg=8, seed=11)
    hb.ivy_vine([(0.82,  0.34, 0.16), (0.72,  0.56, 0.17), (0.54,  0.70, 0.17)], leaves_per_seg=8, seed=12)

    # =========================================================================
    # B. BREAKOUT 01 & 03: CAST-IRON SCROLLWORK BENCH, TEAK SLATS & BRASS PAWS!
    # =========================================================================
    z0 = 0.155
    for sx in (-0.64, 0.64):
        # Front cabriole curved leg + ground foot pad
        f_leg = [(sx, -0.24, z0), (sx, -0.20, z0 + 0.10), (sx, -0.23, z0 + 0.24), (sx, -0.18, z0 + 0.36), (sx, -0.22, z0 + 0.56)]
        hb.tube("iron_forged", f_leg, radius=0.024, segs=7)
        hb.sphere("iron_forged", sx, -0.24, z0 + 0.018, 0.036, sz=0.6, segs=8, rings=5)
        # Rear swept curved leg rising smoothly into curved backrest spine!
        r_leg = [(sx, 0.28, z0), (sx, 0.22, z0 + 0.14), (sx, 0.20, z0 + 0.34), (sx, 0.26, z0 + 0.56), (sx, 0.34, z0 + 0.80), (sx, 0.37, z0 + 0.90)]
        hb.tube("iron_forged", r_leg, radius=0.024, segs=7)
        hb.sphere("iron_forged", sx, 0.28, z0 + 0.018, 0.036, sz=0.6, segs=8, rings=5)
        hb.sphere("iron_forged", sx, 0.37, z0 + 0.905, 0.030, segs=8, rings=6)
        # Seat cradle rail
        seat_rail = [(sx, -0.26, z0 + 0.35), (sx, -0.14, z0 + 0.38), (sx, 0.04, z0 + 0.36), (sx, 0.20, z0 + 0.34)]
        hb.tube("iron_forged", seat_rail, radius=0.020, segs=6)
        # Flowing forged armrest arch + ornate C/S-scroll filigree under arm & between legs!
        arm_pts = [(sx, 0.27, z0 + 0.59), (sx, 0.06, z0 + 0.62), (sx, -0.14, z0 + 0.60), (sx, -0.25, z0 + 0.56)]
        hb.tube("iron_forged", arm_pts, radius=0.021, segs=7)
        # Ornate lower side filigree scrollwork rings
        for cy_sc, cz_sc, rr_sc in ((0.0, z0 + 0.20, 0.11), (-0.09, z0 + 0.48, 0.068), (0.09, z0 + 0.47, 0.068)):
            ring = [(sx, cy_sc + math.cos(2*math.pi*i/14)*rr_sc, cz_sc + math.sin(2*math.pi*i/14)*rr_sc) for i in range(14)]
            hb.tube("iron_forged", ring, radius=0.011, segs=5, closed=True)
        # Forged cross stretcher bar tying left & right legs? (Add once outside loop below!)
        # BREAKOUT 03: Sculpted Tarnished-Brass Lion-Paw Armrest Grip Caps!
        hb.tube("brass_aged", [(sx, -0.06, z0 + 0.618), (sx, -0.18, z0 + 0.596), (sx, -0.265, z0 + 0.562)],
                radius=lambda t: 0.026 + 0.014 * t, segs=8)
        hb.sphere("brass_aged", sx, -0.275, z0 + 0.556, 0.038, sx=1.18, sy=1.22, sz=0.88, segs=10, rings=7)
        for toe_x in (-0.022, 0.0, 0.022):
            hb.sphere("brass_aged", sx + toe_x, -0.308, z0 + 0.546, 0.012, sy=1.3, segs=7, rings=5)

    # Under-seat cast-iron tie rod & diagonal braces
    hb.tube("iron_forged", [(-0.64, 0.0, z0 + 0.19), (0.64, 0.0, z0 + 0.19)], radius=0.016, segs=6)
    for sgn in (-1.0, 1.0):
        hb.tube("iron_forged", [(sgn*0.64, 0.0, z0 + 0.19), (sgn*0.30, 0.0, z0 + 0.35)], radius=0.012, segs=5)

    # 9 Contoured Varnished-Teak Seat (5) & Backrest (4) Slats with Tarnished-Brass Carriage Bolts!
    slat_len = 1.40
    seat_slats = [
        (-0.24, z0 + 0.375, -0.32),
        (-0.14, z0 + 0.398,  0.04),
        (-0.04, z0 + 0.392,  0.12),
        ( 0.06, z0 + 0.378,  0.12),
        ( 0.16, z0 + 0.362,  0.06),
    ]
    for (sy_s, sz_s, pitch_s) in seat_slats:
        hb.box("varnished_teak", 0.0, sy_s, sz_s, slat_len, 0.084, 0.028, rot=(pitch_s, 0, 0), bevel=0.006, segs=1, smooth=True)
        for bx_b in (-0.64, 0.64):
            hb.sphere("brass_aged", bx_b, sy_s, sz_s + 0.016, 0.011, sz=0.55, segs=7, rings=5)
    back_slats = [
        (0.24, z0 + 0.51, -1.26),
        (0.27, z0 + 0.63, -1.26),
        (0.30, z0 + 0.75, -1.26),
        (0.34, z0 + 0.87, -1.22),
    ]
    for (sy_b, sz_b, pitch_b) in back_slats:
        hb.box("varnished_teak", 0.0, sy_b, sz_b, slat_len, 0.095, 0.028, rot=(pitch_b, 0, 0), bevel=0.006, segs=1, smooth=True)
        for bx_b in (-0.64, 0.64):
            hb.sphere("brass_aged", bx_b, sy_b - 0.016, sz_b, 0.011, sy=0.55, segs=7, rings=5)

    mesh = bpy.data.meshes.new("Bench_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Bench_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


def bake_and_export_bench(obj, mats, tex_size=2048):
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

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0024, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("BenchBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("BenchBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=btype, margin=6 if t_img.size[0] >= 2048 else 4, use_clear=True)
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

    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT', samples=1)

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
        ao_n.inputs['Distance'].default_value = 0.65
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
        bsdf.inputs['Emission Strength'].default_value = 0.0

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

    em_out = np.zeros((tex_size, tex_size, 4), dtype=np.float32)
    em_out[:, :, 3] = 1.0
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
        return out_path

    p_albedo = save_clean_webp(albedo_out, "bench-albedo.webp",   quality=92)
    p_normal = save_clean_webp(norm_out,   "bench-normal.webp",   quality=96)
    p_spec   = save_clean_webp(spec_out,   "bench-spec.webp",     quality=88)
    save_clean_webp(em_out, "bench-emissive.webp", quality=85)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    baked_mat = bpy.data.materials.new("Bench_Baked_PBR")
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
    t_alb = load_tex(p_albedo, False)
    t_nrm = load_tex(p_normal, True)
    t_spc = load_tex(p_spec,   True)
    links.new(t_alb.outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.95
    links.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    inv = nodes.new('ShaderNodeInvert')
    links.new(t_spc.outputs['Color'], inv.inputs['Color'])
    links.new(inv.outputs['Color'], bsdf.inputs['Roughness'])
    obj.data.materials.clear()
    obj.data.materials.append(baked_mat)

    col = bpy.context.collection
    def add_l(name, ltype, energy, color, loc, rot_deg, size=4.0):
        ld = bpy.data.lights.new(name=name, type=ltype)
        ld.energy = energy; ld.color = color
        if hasattr(ld, 'size') and ltype == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)
    add_l("Studio_Sun",  'SUN',  3.5, (1.00, 0.93, 0.82), (4.0, -5.0, 6.0), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 90.0, (0.70, 0.82, 0.95), (-4.2, -2.8, 3.6), (60, 0, -64), size=4.5)
    add_l("Studio_Rim",  'AREA', 85.0, (1.00, 0.84, 0.64), (1.8, 4.5, 3.2),  (118, 0, 15), size=3.8)
    world = bpy.data.worlds.new("MoodyCoastalStudio")
    scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1.0)
        bg.inputs[1].default_value = 0.68

    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cam_data = bpy.data.cameras.new("BenchCam")
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = 2.65
    cam_obj = bpy.data.objects.new("BenchCam", cam_data)
    col.objects.link(cam_obj)
    icon_center = Vector((0.0, 0.0, 0.48))
    cam_pos = icon_center + Vector((-4.5, -5.2, 3.6)).normalized() * 8.0
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (icon_center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    render_ov = {"scene": scene}
    if win:
        render_ov["window"] = win

    scene.render.resolution_x = 320; scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
    icon_path = os.path.join(ICONS_DIR, "icon-bench.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.type = 'PERSP'; cam_data.lens = 42.0
    cam_obj.location = Vector((-2.45, -2.95, 1.95))
    cam_obj.rotation_euler = (Vector((0.0, 0.0, 0.48)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024; scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "bench_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_data.lens = 50.0
    cam_obj.location = Vector((-1.55, -1.25, 0.92))
    cam_obj.rotation_euler = (Vector((-0.58, -0.10, 0.62)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768; scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "bench_scrolls_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    cam_obj.location = Vector((1.85, -1.65, 1.05))
    cam_obj.rotation_euler = (Vector((0.45, -0.35, 0.22)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "bench_pad_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "bench.blend")
    glb_path   = os.path.join(BLENDER_DIR, "bench.glb")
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
    me = ev.to_mesh(); me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uv_layer = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)

    positions, normals, uvs, indices = [], [], [], []
    vert_map = {}
    for tri in me.loop_triangles:
        r_pts, r_nrm, r_uvs = [], [], []
        for li in (tri.loops[0], tri.loops[1], tri.loops[2]):
            loop = me.loops[li]; v = me.vertices[loop.vertex_index]
            wp = mw @ v.co
            px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
            rn = me.corner_normals[li].vector if has_cn else v.normal
            wn = nmat @ rn; wn = wn.normalized() if wn.length > 1e-8 else Vector((0.0, 0.0, 1.0))
            nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uv_layer[li].uv.x), 4), round(float(uv_layer[li].uv.y), 4)
            r_pts.append((px, py, pz)); r_nrm.append((nx, ny, nz)); r_uvs.append((u, vv))
        v_out = []
        for k in (0, 1, 2):
            px, py, pz = r_pts[k]; nx, ny, nz = r_nrm[k]; u, vv = r_uvs[k]
            key = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vert_map.get(key)
            if idx is None:
                idx = len(positions) // 3; vert_map[key] = idx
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
            "name": "bench_baked_hero", "id": "bench_baked_hero", "uniqueId": 5201,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.74, 0.72, 0.70],
            "specular": [0.85, 0.85, 0.85],
            "emissive": [0.0, 0.0, 0.0],
            "specularPower": 38,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("bench-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("bench-normal.webp", level=0.90),
            "specularTexture": tex_slot("bench-spec.webp",   level=1.0),
        }],
        "meshes": [{
            "name": "bench_hero_baked", "id": "bench_hero_baked", "uniqueId": 5202, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "bench_baked_hero", "materialUniqueId": 5201,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "bench.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO BENCH v2 (1:1 Concept) -> bench.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_bench_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "bench")
    bake_and_export_bench(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
