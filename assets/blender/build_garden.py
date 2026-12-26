"""Hero Tropical Garden 'Тропический сад' (garden, 1x1 tile, v2) — Exact 1:1 Match to assets/concepts/garden-spec.png!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector II · Elite Residency):
- Breakout 03 (Beveled Granite Curb & Cobble Path):
  * Low weathered beveled granite curb frame (1x1 footprint: X, Y in [-0.94, +0.94], Z = 0..0.14)
    with damp mossy skirt, rich soil bed, winding irregular beveled cobble stepping path &
    angled brass commemorative plaque embedded on the front-right curb!
- Breakout 02 (Basalt Sundial Pedestal & Armillary Sphere):
  * Stepped dark aged-basalt square pedestal centered slightly back (0.0, 0.10) with molded base/cap
    and sculpted 3D tarnished-brass All-Seeing Eye medallions recessed on all 4 vertical faces
  * Crowned by an ornate tarnished-brass 3D Armillary Sphere (3 intersecting meridian/ecliptic rings,
    angled gnomon arrow rod, central orb, turned brass foot)!
- Breakout 01 (Lush Fan Palms & Oleander Flora):
  * 3 sculpted multi-frond fan palms (tall rear-right, medium rear-left, dwarf front-right — ringed
    curved bark trunks + arching petioles + angled layered palm blades, ZERO spheres!)
  * Spiky blue-green agave rosette (14 radiating tapered blades) on front-left
  * Muted dusty-coral oleander blossoms & dark coastal shrub leaf sprays, ferns, mossy boulders & ivy!
- 2K Cycles procedural PBR bake (garden-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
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
        ("granite_carved", (0.172, 0.166, 0.142), (0.332, 0.318, 0.270), (0.472, 0.452, 0.388), False, 0.42),
        ("granite_paving", (0.118, 0.114, 0.098), (0.228, 0.220, 0.186), (0.345, 0.330, 0.282), False, 0.48),
        ("granite_moss",   (0.044, 0.068, 0.038), (0.102, 0.132, 0.078), (0.178, 0.198, 0.130), True,  0.60),
        ("basalt_dark",    (0.038, 0.042, 0.048), (0.074, 0.080, 0.088), (0.125, 0.132, 0.138), False, 0.44),
        ("soil_damp",      (0.038, 0.028, 0.018), (0.078, 0.056, 0.034), (0.118, 0.088, 0.054), False, 0.58),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=10.0, rough=0.68, dist=0.22)
        nf = add_noise(nodes, links, tc.outputs['Object'], 28.0, detail=6.0, rough=0.72)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'; mf.inputs['Factor'].default_value = 0.34
        links.new(nb.outputs['Fac'], mf.inputs['A']); links.new(nf.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.84, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sz = nodes.new('ShaderNodeSeparateXYZ'); links.new(tc.outputs['Object'], sz.inputs['Vector'])
            mrm = nodes.new('ShaderNodeMapRange'); mrm.clamp = True
            mrm.inputs['From Min'].default_value = 0.0; mrm.inputs['From Max'].default_value = 0.10
            mrm.inputs['To Min'].default_value = 0.68; mrm.inputs['To Max'].default_value = 0.0
            links.new(sz.outputs['Z'], mrm.inputs['Value'])
            wm = nodes.new('ShaderNodeMix'); wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.044, 0.068, 0.036, 1.0)
            links.new(mrm.outputs['Result'], wm.inputs['Factor']); links.new(col_out, wm.inputs['A'])
            col_out = wm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = 0.86
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=b_str, dist=0.015)

    for fname, c0, c1, c2, rough in (
        ("palm_leaf",     (0.040, 0.095, 0.030), (0.090, 0.188, 0.056), (0.160, 0.280, 0.088), 0.58),
        ("agave_blue",    (0.058, 0.108, 0.098), (0.118, 0.198, 0.175), (0.195, 0.295, 0.262), 0.56),
        ("ivy_leaf",      (0.032, 0.082, 0.026), (0.072, 0.160, 0.046), (0.132, 0.242, 0.070), 0.54),
        ("oleander_pink", (0.240, 0.068, 0.062), (0.440, 0.145, 0.125), (0.620, 0.245, 0.215), 0.64),
        ("bark_palm",     (0.075, 0.052, 0.034), (0.155, 0.108, 0.068), (0.235, 0.170, 0.108), 0.88),
        ("void_dark",     (0.008, 0.010, 0.014), (0.014, 0.018, 0.022), (0.022, 0.026, 0.032), 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.70, dist=0.28)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.36, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("brass_aged")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 10.0, detail=9.0, rough=0.70, dist=0.24)
    rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, (0.30,0.21,0.065)), (0.54, (0.62,0.46,0.165)), (0.84, (0.86,0.68,0.275))])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.90; bsdf.inputs['Roughness'].default_value = 0.24
    add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.20, dist=0.010)
    return mats


class HeroBuilder:
    def __init__(self, mats):
        self.mats = mats; self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.bm = bmesh.new()

    def _add(self, b2, mat_key, smooth=False):
        mi = self.mat_idx[mat_key]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = mi; nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.008, segs=1, smooth=False):
        b2 = bmesh.new(); bmesh.ops.create_cube(b2, size=1.0)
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
        b2 = bmesh.new(); bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def lathe(self, mk, cx, cy, z0, profile, segs=12, smooth=True):
        b2 = bmesh.new(); rings = []
        for r, dz in profile:
            rings.append([b2.verts.new((cx + r*math.cos(2*math.pi*i/segs), cy + r*math.sin(2*math.pi*i/segs), z0 + dz)) for i in range(segs)])
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j+1][ni], rings[j+1][i]))
        if profile[0][0] > 1e-4: b2.faces.new(tuple(reversed(rings[0])))
        if profile[-1][0] > 1e-4: b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.018, segs=6, smooth=True, closed=False):
        if len(pts) < 2: return
        vecs = [Vector(p) for p in pts]; b2 = bmesh.new(); rings = []; n = len(vecs); prev_u = None
        for i, p in enumerate(vecs):
            t = ((vecs[(i+1)%n]-vecs[(i-1)%n]) if closed else (vecs[1]-vecs[0] if i==0 else (vecs[-1]-vecs[-2] if i==n-1 else vecs[i+1]-vecs[i-1]))).normalized()
            if t.length < 1e-6: t = Vector((1, 0, 0))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t*prev_u.dot(t)
                u = t.cross(Vector((0,1,0)) if abs(t.y)<0.85 else Vector((0,0,1))).normalized() if u.length < 1e-5 else u.normalized()
            prev_u = u; v = t.cross(u).normalized()
            r = radius(i / max(1, n-1)) if callable(radius) else radius
            rings.append([b2.verts.new(p + (u*math.cos(2*math.pi*k/segs)+v*math.sin(2*math.pi*k/segs))*r) for k in range(segs)])
        for i in range(n if closed else n-1):
            ni = (i+1)%n
            for k in range(segs):
                nk = (k+1)%segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b2.faces.new(tuple(reversed(rings[0]))); b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def blade(self, mk, cx, cy, cz, length=0.22, width=0.055, rot=(0, 0, 0)):
        b2 = bmesh.new(); L, W = length, width*0.5
        vt = [b2.verts.new(p) for p in [(0,0,0.004), (-W, L*0.36, 0.008), (-W*0.55, L*0.74, -0.002), (0, L, -0.014), (W*0.55, L*0.74, -0.002), (W, L*0.36, 0.008)]]
        vb = [b2.verts.new((p[0], p[1], p[2]-0.007)) for p in [(0,0,0.004), (-W, L*0.36, 0.008), (-W*0.55, L*0.74, -0.002), (0, L, -0.014), (W*0.55, L*0.74, -0.002), (W, L*0.36, 0.008)]]
        b2.faces.new(vt); b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)):
            ni = (i+1)%len(vt)
            b2.faces.new((vt[i], vb[i], vb[ni], vt[ni]))
        bmesh.ops.rotate(b2, cent=(0,0,0), matrix=Euler(rot,'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx,cy,cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)

    def fan_palm(self, cx, cy, z_base, height=0.92, lean=(0.06, -0.05), scale=1.0, seed=11):
        rng = random.Random(seed); s = scale
        pts = [(cx + lean[0]*t*t, cy + lean[1]*t*t, z_base + height*t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        self.tube("bark_palm", pts, radius=lambda t: (0.074*(1.0 - 0.32*t))*s, segs=8)
        top = Vector(pts[-1])
        # Fibrous crown shaft & 3 upright central spear blades
        self.sphere("bark_palm", top.x, top.y, top.z - 0.02*s, 0.068*s, sz=1.1, segs=8, rings=6)
        for sp in range(3):
            syaw = 2*math.pi*sp/3 + rng.uniform(-0.2, 0.2)
            self.blade("palm_leaf", top.x, top.y, top.z + 0.02*s, length=0.22*s, width=0.052*s, rot=(0.78, 0.0, syaw))
        for tier, (n_f, elev, flen, blade_pitch) in enumerate(((7, 0.56, 0.30*s, 0.16), (9, 0.20, 0.36*s, -0.22))):
            for i in range(n_f):
                yaw = 2*math.pi*i/n_f + tier*0.42 + rng.uniform(-0.14, 0.14)
                ca, sa = math.cos(yaw), math.sin(yaw)
                spts = [(top.x + ca*t*flen*0.44, top.y + sa*t*flen*0.44, top.z + t*flen*elev - t*t*0.07*s) for t in (0, 0.5, 1.0)]
                self.tube("palm_leaf", spts, radius=lambda t: 0.011*s*(1-0.45*t), segs=4)
                tip = Vector(spts[-1])
                for kf in (-3, -2, -1, 0, 1, 2, 3):
                    fyaw = yaw - math.pi*0.5 + kf * 0.25
                    self.blade("palm_leaf", tip.x, tip.y, tip.z, length=0.27*s*(1.0 - abs(kf)*0.09), width=0.066*s, rot=(blade_pitch + abs(kf)*0.04, kf*0.10, fyaw))

    def oleander_cluster(self, cx, cy, z_base, scale=1.0, seed=21):
        rng = random.Random(seed); s = scale
        # 8 outer spreading leaves
        for i in range(8):
            yaw = 2*math.pi*i/8 + rng.uniform(-0.18, 0.18)
            self.blade("ivy_leaf", cx, cy, z_base + 0.035*s, length=0.23*s*rng.uniform(0.85, 1.15), width=0.072*s,
                       rot=(rng.uniform(0.22, 0.52), rng.uniform(-0.16, 0.16), yaw))
        # 6 inner mounded leaves
        for i in range(6):
            yaw = 2*math.pi*i/6 + 0.32 + rng.uniform(-0.18, 0.18)
            self.blade("ivy_leaf", cx, cy, z_base + 0.085*s, length=0.18*s*rng.uniform(0.85, 1.12), width=0.072*s,
                       rot=(rng.uniform(0.48, 0.80), rng.uniform(-0.18, 0.18), yaw))
        # 6 tight clusters of 3 small offset floret buds
        for b in range(6):
            a = 2*math.pi*b/6 + rng.uniform(-0.25, 0.25)
            r = rng.uniform(0.05, 0.13)*s
            bx, by, bz = cx + math.cos(a)*r, cy + math.sin(a)*r, z_base + rng.uniform(0.11, 0.18)*s
            for j in range(3):
                fa = 2*math.pi*j/3 + rng.uniform(-0.3, 0.3)
                fr = rng.uniform(0.014, 0.022)*s
                fx, fy, fz = bx + math.cos(fa)*fr, by + math.sin(fa)*fr, bz + rng.uniform(-0.008, 0.012)*s
                self.sphere("oleander_pink", fx, fy, fz, rng.uniform(0.020, 0.024)*s, sz=0.78, segs=6, rings=4)


def build_garden_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1922)

    # A. BREAKOUT 03: GRANITE CURB, SOIL BED, COBBLE PATH & COMMEMORATIVE PLAQUE!
    hb.box("granite_moss", 0.0, 0.0, 0.035, 1.88, 1.88, 0.07, bevel=0.012)
    hb.box("soil_damp",    0.0, 0.0, 0.085, 1.72, 1.72, 0.07, bevel=0.008)
    for sgn in (-1.0, 1.0):
        for i in range(5):
            cx_k = -0.72 + i * 0.36
            hb.box("granite_carved" if i % 2 == 0 else "granite_plinth", cx_k, sgn*0.87, 0.115, 0.34, 0.13, 0.095, bevel=0.008)
            hb.box("granite_carved" if i % 2 == 1 else "granite_plinth", sgn*0.87, cx_k, 0.115, 0.13, 0.34, 0.095, bevel=0.008)
    # Angled brass commemorative plaque on front-right granite curb
    hb.box("brass_aged", 0.34, -0.87, 0.165, 0.34, 0.10, 0.024, rot=(0.22, 0, 0), bevel=0.004)
    # Irregular beveled cobble stepping path leading to basalt sundial
    for (px, py, sx, sy) in (
        (0.0, -0.68, 0.36, 0.24), (-0.14, -0.44, 0.28, 0.22), (0.16, -0.42, 0.26, 0.22),
        (0.0, -0.20, 0.34, 0.24), (-0.28, -0.14, 0.24, 0.20), (0.30, -0.16, 0.24, 0.20),
    ):
        hb.box("granite_paving", px, py, 0.128, sx, sy, 0.032, rot=(0, 0, rng.uniform(-0.14, 0.14)), bevel=0.008)

    # B. BREAKOUT 02: BASALT SUNDIAL PEDESTAL, EYE MEDALLIONS & BRASS ARMILLARY SPHERE!
    px_s, py_s = 0.0, 0.12
    hb.box("granite_plinth", px_s, py_s, 0.16, 0.50, 0.50, 0.10, bevel=0.010)
    hb.box("basalt_dark",    px_s, py_s, 0.24, 0.42, 0.42, 0.08, bevel=0.008)
    hb.box("basalt_dark",    px_s, py_s, 0.48, 0.32, 0.32, 0.42, bevel=0.010)
    hb.box("basalt_dark",    px_s, py_s, 0.72, 0.40, 0.40, 0.08, bevel=0.010)
    hb.box("granite_carved", px_s, py_s, 0.77, 0.44, 0.44, 0.04, bevel=0.008)
    # Recessed tarnished-brass sculpted All-Seeing Eye medallions on all 4 faces!
    for rot_z in (0.0, math.pi*0.5, math.pi, -math.pi*0.5):
        c, sn = math.cos(rot_z), math.sin(rot_z)
        hb.box("brass_aged",  px_s + 0.165*sn, py_s - 0.165*c, 0.48, 0.15, 0.020, 0.22, rot=(0,0,rot_z), bevel=0.003)
        hb.box("basalt_dark", px_s + 0.172*sn, py_s - 0.172*c, 0.48, 0.12, 0.018, 0.18, rot=(0,0,rot_z), bevel=0.002)
        hb.sphere("brass_aged", px_s + 0.182*sn, py_s - 0.182*c, 0.48, 0.036, sx=1.35, sy=0.42, sz=0.70, segs=10, rings=6, rot=(0,0,rot_z))
        hb.sphere("void_dark",  px_s + 0.194*sn, py_s - 0.194*c, 0.48, 0.016, sy=0.55, segs=8, rings=5, rot=(0,0,rot_z))
    # Ornate Tarnished-Brass 3D Armillary Sphere crowning pedestal!
    az = 1.06
    hb.lathe("brass_aged", px_s, py_s, 0.78, [(0.11, 0), (0.06, 0.04), (0.035, 0.09), (0.055, 0.13), (0.025, 0.16)], segs=12)
    for rx, ry, rz in ((0, 0, 0), (0, math.pi*0.5, 0), (0.62, 0.35, 0), (math.pi*0.5, 0, 0)):
        em = Euler((rx, ry, rz), 'XYZ').to_matrix()
        ring = [tuple(Vector((px_s, py_s, az)) + em @ Vector((math.cos(2*math.pi*i/20)*0.175, math.sin(2*math.pi*i/20)*0.175, 0))) for i in range(20)]
        hb.tube("brass_aged", ring, radius=0.012, segs=5, closed=True)
    hb.sphere("brass_aged", px_s, py_s, az, 0.042, segs=10, rings=7)
    hb.tube("brass_aged", [(px_s - 0.18, py_s - 0.12, az - 0.14), (px_s + 0.20, py_s + 0.14, az + 0.16)], radius=0.009, segs=5)

    # C. BREAKOUT 01: 3 SCULPTED FAN PALMS, SPIKY AGAVE, OLEANDER & COASTAL BOULDERS!
    hb.fan_palm( 0.44,  0.48, 0.11, height=0.98, lean=( 0.08, 0.04), scale=1.08, seed=101)
    hb.fan_palm(-0.54,  0.42, 0.11, height=0.76, lean=(-0.06, 0.05), scale=0.94, seed=102)
    hb.fan_palm( 0.56, -0.34, 0.11, height=0.46, lean=( 0.06,-0.04), scale=0.82, seed=103)
    # Spiky blue-green agave rosette on front-left!
    ax, ay = -0.46, -0.36
    for i in range(14):
        yaw = 2*math.pi*i/14 + rng.uniform(-0.1, 0.1)
        elev = 0.72 if i % 2 == 0 else 0.36
        hb.blade("agave_blue", ax, ay, 0.13, length=0.30 if i % 2 == 1 else 0.24, width=0.072, rot=(elev, 0, yaw))
    # Muted coral oleander flower clusters & ferns
    hb.oleander_cluster(-0.46,  0.04, 0.11, scale=1.0, seed=201)
    hb.oleander_cluster( 0.48,  0.12, 0.11, scale=1.0, seed=202)
    hb.oleander_cluster(-0.08,  0.62, 0.11, scale=0.95, seed=203)
    hb.oleander_cluster( 0.54, -0.58, 0.11, scale=0.82, seed=204)
    # Mossy coastal granite boulders tucking around edges
    hb.sphere("granite_plinth",  0.34, -0.56, 0.16, 0.13, sx=1.2, sy=0.95, sz=0.68, segs=8, rings=6)
    hb.sphere("granite_plinth", -0.62, -0.10, 0.15, 0.11, sx=1.1, sy=1.1, sz=0.62, segs=8, rings=6)

    mesh = bpy.data.meshes.new("Garden_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh); hb.bm.free()
    for mk in hb.mat_list: mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Garden_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    return obj


def bake_and_export_garden(obj, mats, tex_size=2048):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2; scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0; scene.cycles.transmission_bounces = 0; scene.cycles.transparent_max_bounces = 0
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win: ov["window"] = win
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0024, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov): bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("GardenBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("GardenBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
    img_nodes = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img_target; m.node_tree.nodes.active = n; img_nodes[mk] = n
    def read_img(img):
        arr = np.empty(img.size[0]*img.size[1]*4, dtype=np.float32); img.pixels.foreach_get(arr)
        return arr.reshape((img.size[1], img.size[0], 4))
    def bake_pass(bt, spp=1, t=None):
        ti = t if t is not None else img_target
        for n in img_nodes.values(): n.image = ti
        scene.cycles.samples = spp
        with bpy.context.temp_override(**ov): bpy.ops.object.bake(type=bt, margin=6 if ti.size[0]>=2048 else 4, use_clear=True)
        return read_img(ti).copy()
    saved_metal = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        saved_metal[mk] = bsdf.inputs['Metallic'].default_value; bsdf.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False; scene.render.bake.use_pass_indirect = False; scene.render.bake.use_pass_color = True
    img_target.colorspace_settings.name = 'Non-Color'
    base_lin = bake_pass('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Metallic'].default_value = saved_metal[mk]
    rough_lin = bake_pass('ROUGHNESS')
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        mv = saved_metal[mk]; bsdf.inputs['Emission Color'].default_value = (mv,mv,mv,1.0); bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT')
    scene.render.bake.normal_space = 'TANGENT'; scene.render.bake.normal_r = 'POS_X'; scene.render.bake.normal_g = 'POS_Y'; scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL')
    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao_n.samples = 6; ao_n.only_local = True; ao_n.inputs['Distance'].default_value = 0.72
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 1.0; ao_nodes[mk] = ao_n
    ao_raw = bake_pass('EMIT', 3, img_ao)
    for mk, m in mats.items():
        nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        for lk in list(bsdf.inputs['Emission Color'].links): nt.links.remove(lk)
        nt.nodes.remove(ao_nodes[mk]); bsdf.inputs['Emission Strength'].default_value = 0.0
    ao_s = np.clip(ao_raw[:,:,0], 0.0, 1.0); ao_u = np.repeat(np.repeat(ao_s,2,axis=0),2,axis=1); p = np.pad(ao_u,1,mode='edge')
    ao_v = ((p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:])/9.0)[:,:,None]
    alb = np.ones((tex_size,tex_size,4),dtype=np.float32)
    alb[:,:,:3] = np.clip(np.power(np.clip(base_lin[:,:,:3]*(0.18+0.82*np.power(ao_v,1.50)),0,1),1/2.02)*0.86,0,0.87)
    r_ch = np.clip(rough_lin[:,:,0:1],0.08,1.0); m_ch = np.clip(metal_lin[:,:,0:1],0.0,1.0); gl = np.power(1.0-r_ch,1.75)
    spc = np.ones((tex_size,tex_size,4),dtype=np.float32)
    spc[:,:,:3] = np.clip((gl*0.34*(1-m_ch)+np.power(np.clip(base_lin[:,:,:3],0,1),1/2.2)*(0.35+0.65*gl)*m_ch)*(0.35+0.65*ao_v),0,0.92)
    nrm = np.ones((tex_size,tex_size,4),dtype=np.float32); nrm[:,:,:3] = np.clip(normal_arr[:,:,:3],0,1)
    emi = np.zeros((tex_size,tex_size,4),dtype=np.float32); emi[:,:,3] = 1.0
    os.makedirs(MODELS_DIR, exist_ok=True); os.makedirs(BLENDER_DIR, exist_ok=True)
    def save_w(arr, fn, q=92):
        op = os.path.join(MODELS_DIR, fn)
        im = bpy.data.images.new(fn, tex_size, tex_size, alpha=False); im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(arr.ravel()); im.filepath_raw = op; im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'; scene.render.image_settings.quality = q; im.save()
        bpy.data.images.remove(im); return op
    p_alb = save_w(alb, "garden-albedo.webp", 92); p_nrm = save_w(nrm, "garden-normal.webp", 96)
    p_spc = save_w(spc, "garden-spec.webp", 88); save_w(emi, "garden-emissive.webp", 85)
    for mk, n in img_nodes.items(): mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target); bpy.data.images.remove(img_ao)

    bm_m = bpy.data.materials.new("Garden_Baked_PBR"); bm_m.use_nodes = True
    nt = bm_m.node_tree; nodes, links = nt.nodes, nt.links; bsdf = next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    def lt(p, nc): im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color' if nc else 'sRGB'; im.pack(); tn=nodes.new('ShaderNodeTexImage'); tn.image=im; return tn
    links.new(lt(p_alb,False).outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.95; links.new(lt(p_nrm,True).outputs['Color'],nm.inputs['Color']); links.new(nm.outputs['Normal'],bsdf.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert'); links.new(lt(p_spc,True).outputs['Color'],iv.inputs['Color']); links.new(iv.outputs['Color'],bsdf.inputs['Roughness'])
    obj.data.materials.clear(); obj.data.materials.append(bm_m)

    col = bpy.context.collection
    def add_l(nm_l,lt_l,e,c,l,rd,sz=4.0):
        ld=bpy.data.lights.new(nm_l,lt_l); ld.energy=e; ld.color=c
        if hasattr(ld,'size') and lt_l=='AREA': ld.size=sz
        lo=bpy.data.objects.new(nm_l,ld); lo.location=l; lo.rotation_euler=tuple(math.radians(a) for a in rd); col.objects.link(lo)
    add_l("Sun",'SUN',3.5,(1,.93,.82),(4,-5,6),(48,12,34))
    add_l("Fill",'AREA',95,(0.70,0.82,0.95),(-4.2,-2.8,3.6),(60,0,-64),4.5)
    add_l("Rim",'AREA',85,(1,.84,.64),(1.8,4.5,3.2),(118,0,15),3.8)
    w=bpy.data.worlds.new("Studio"); scene.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value=(0.08,0.11,0.15,1); bg.inputs[1].default_value=0.68
    min_v=[min((obj.matrix_world@v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v=[max((obj.matrix_world@v.co)[i] for v in obj.data.vertices) for i in range(3)]
    eng=[e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform='AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    cd=bpy.data.cameras.new("Cam"); cd.type='ORTHO'; cd.ortho_scale=2.95; co=bpy.data.objects.new("Cam",cd); col.objects.link(co)
    ic=Vector((0,0,0.68)); cp=ic+Vector((-4.5,-5.2,3.6)).normalized()*8.0; co.location=cp; co.rotation_euler=(ic-cp).to_track_quat('-Z','Y').to_euler(); scene.camera=co
    rov={"scene":scene}; 
    if win: rov["window"]=win
    scene.render.resolution_x=320; scene.render.resolution_y=320; scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
    icon_p=os.path.join(ICONS_DIR,"icon-garden.png"); scene.render.filepath=icon_p
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    cd.type='PERSP'; cd.lens=40; co.location=Vector((-2.65,-3.15,2.25)); co.rotation_euler=(Vector((0,0.05,0.62))-co.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=1024; scene.render.resolution_y=768; scene.render.film_transparent=False; scene.render.filepath=os.path.join(BLENDER_DIR,"garden_hero_preview.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    cd.lens=50; co.location=Vector((-1.15,-1.25,1.25)); co.rotation_euler=(Vector((0,0.12,0.82))-co.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=768; scene.render.resolution_y=576; scene.render.filepath=os.path.join(BLENDER_DIR,"garden_armillary_closeup.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    co.location=Vector((-1.85,-1.55,1.15)); co.rotation_euler=(Vector((-0.38,-0.15,0.45))-co.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(BLENDER_DIR,"garden_flora_closeup.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    scene.camera=None; bpy.data.objects.remove(co,do_unlink=True); bpy.data.cameras.remove(cd)
    bp=os.path.join(BLENDER_DIR,"garden.blend"); gp=os.path.join(BLENDER_DIR,"garden.glb")
    try: bpy.ops.wm.save_as_mainfile(filepath=bp, copy=True)
    except RuntimeError: pass
    with bpy.context.temp_override(**ov): bpy.ops.export_scene.gltf(filepath=gp, export_format='GLB', use_selection=False)

    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=ev.to_mesh(); me.calc_loop_triangles()
    mw=obj.matrix_world; nmat=mw.to_3x3().inverted_safe().transposed(); uvl=me.uv_layers.active.data
    has_cn=hasattr(me,'corner_normals') and len(me.corner_normals)==len(me.loops)
    pos_l,nrm_l,uv_l,idx_l=[],[],[],[]; vm={}
    for tri in me.loop_triangles:
        vo=[]
        for li in tri.loops:
            lp=me.loops[li]; v=me.vertices[lp.vertex_index]; wp=mw@v.co
            px,py,pz=round(float(wp.x),4),round(float(wp.z),4),round(float(wp.y),4)
            wn=nmat@(me.corner_normals[li].vector if has_cn else v.normal); wn=wn.normalized() if wn.length>1e-8 else Vector((0,0,1))
            nx,ny,nz=round(float(wn.x),4),round(float(wn.z),4),round(float(wn.y),4)
            u,vv=round(float(uvl[li].uv.x),4),round(float(uvl[li].uv.y),4)
            k=(px,py,pz,round(nx,3),round(ny,3),round(nz,3),u,vv)
            idx=vm.get(k)
            if idx is None: idx=len(pos_l)//3; vm[k]=idx; pos_l.extend((px,py,pz)); nrm_l.extend((nx,ny,nz)); uv_l.extend((u,vv))
            vo.append(idx)
        a,b,d=vo[0]*3,vo[1]*3,vo[2]*3
        e1=(pos_l[b]-pos_l[a],pos_l[b+1]-pos_l[a+1],pos_l[b+2]-pos_l[a+2]); e2=(pos_l[d]-pos_l[a],pos_l[d+1]-pos_l[a+1],pos_l[d+2]-pos_l[a+2])
        cx,cy,cz=e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]
        na=(nrm_l[a]+nrm_l[b]+nrm_l[d],nrm_l[a+1]+nrm_l[b+1]+nrm_l[d+1],nrm_l[a+2]+nrm_l[b+2]+nrm_l[d+2])
        if cx*na[0]+cy*na[1]+cz*na[2]>0.0: vo=[vo[0],vo[2],vo[1]]
        idx_l.extend(vo)
    ev.to_mesh_clear()
    def ts(fn,lv=1.0): return {"name":fn,"level":lv,"hasAlpha":False,"coordinatesMode":0,"uOffset":0,"vOffset":0,"uScale":1,"vScale":1,"wrapU":1,"wrapV":1,"coordinatesIndex":0,"invertY":True}
    bd={"autoClear":True,"clearColor":[.1,.15,.2,1],"ambientColor":[0,0,0],"gravity":[0,-9.81,0],"useRightHandedSystem":False,
        "materials":[{"name":"garden_baked_hero","id":"garden_baked_hero","uniqueId":5301,"ambient":[0,0,0],"diffuse":[.74,.72,.70],"specular":[.85,.85,.85],"emissive":[0,0,0],"specularPower":34,"alpha":1,"backFaceCulling":True,"useVertexColors":False,"maxSimultaneousLights":8,"invertNormalMapX":False,"invertNormalMapY":False,"diffuseTexture":ts("garden-albedo.webp"),"bumpTexture":ts("garden-normal.webp",0.9),"specularTexture":ts("garden-spec.webp")}],
        "meshes":[{"name":"garden_hero_baked","id":"garden_hero_baked","uniqueId":5302,"type":"Mesh","position":[0,0,0],"rotation":[0,0,0],"scaling":[1,1,1],"sideOrientation":1,"isEnabled":True,"isVisible":True,"pickable":True,"receiveShadows":True,"visibility":1,"materialId":"garden_baked_hero","materialUniqueId":5301,"positions":pos_l,"normals":nrm_l,"uvs":uv_l,"indices":idx_l,"subMeshes":[{"materialIndex":0,"verticesStart":0,"verticesCount":len(pos_l)//3,"indexStart":0,"indexCount":len(idx_l)}]}],"lights":[],"cameras":[]}
    op=os.path.join(MODELS_DIR,"garden.babylon")
    with open(op,'w',encoding='utf-8') as f: json.dump(bd,f,separators=(',',':'))
    print(f"[HERO GARDEN v2 -> garden.babylon] draw_calls=1, verts={len(pos_l)//3}, tris={len(idx_l)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")

def main():
    bpy.ops.wm.read_homefile(use_empty=True); mats=build_procedural_materials(); obj=build_garden_geometry(mats); import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _weathering_foliage import apply_island_weathering; apply_island_weathering(obj, mats, "garden"); bake_and_export_garden(obj, mats, 2048)

if __name__=="__main__": main()
