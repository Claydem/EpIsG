"""Hero Sector V Statue 3/3: 'Статуя Дагона' (deity-dagon.babylon, 2x2 tiles Underground — Pure Neon Voxel Sculpt + 2K PBR)
Monolithic Abyssal Sea-Stone Idol of Dagon — Exact 1:1 Match to assets/concepts/deity-dagon-spec.png!

ORIENTATION: Faces +Y in Blender (+Z in Babylon) so challenge-models.ts visual.rotation.y = Math.PI aims dead-on at camera!
ZERO All-Seeing Eyes, ZERO Masonic symbols — pure monumental deep-sea Lovecraftian basalt & verdigris bronze sculpture:
- A. Two-tiered wave-carved wet marine-basalt plinth (2x2) with front bioluminescent sinusoidal tidal wave
     inlays, carved crashing-wave offering bowl pedestal, 4 corner coral/barnacle-crusted bronze braziers with
     cold bioluminescent cyan fire & damp subterranean sea-moss
- B. Blender 5.3 Voxel-Remeshed Organic Abyssal Fish-Deity (_organic_sculpt.py, voxel_size=0.017, smooth_iters=2):
     * Breakout 01: Sculpted predatory pelagic fish-leviathan cranium, gaping fanged abyssal maw (14 sharp ivory
       conical fangs), piercing cold bioluminescent cyan-turquoise eyes, high serrated dorsal fin crest (5 bone
       spines + slate fin webbing), and 3 tiered pairs of sweeping flared gill-frill fins behind both jaws
     * Breakout 02: Muscular sea-stone torso draped in diagonal barnacle-encrusted ceremonial stone robes & braided
       bronze sash, right hand (+X, viewer left) gripping a towering Patinated-Bronze & Verdigris Abyssal Trident
       with barbed outer prongs & glowing abyssal collar gem, left webbed hand (-X, viewer right) outstretched in
       deep-sea benediction over the wide hammered bronze Offering Bowl
- C. Unified BVHTree 3D Weathering: wet marine moss pads & cyclopean stone fractures
- 2K Cycles procedural PBR bake (deity-dagon-{albedo,normal,spec,emissive}.webp) -> 1 draw call deity-dagon.babylon
  + 512x512 transparent WebP portrait game/public/art/challenge/effigy-dagon.webp!
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator
from _organic_sculpt import ClayArmature, voxel_fuse_into_builder

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Wet Marine Basalt, Verdigris Bronze, Barnacles & Bioluminescent Cyan)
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
        tc.location = (-1400, 0)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Sculpted Wet Marine Sea-Basalt Idol Body (deep slate blue-teal coastal stone, noise-free!)
    m, nt, nodes, links, bsdf, tc = make_base("sea_basalt_idol")
    nb = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=10.0, rough=0.70, dist=0.30)
    nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
    mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
    ff.default_value = 0.34
    links.new(nb.outputs['Fac'], fa)
    links.new(nf.outputs['Fac'], fb)
    rp_s = add_ramp(nodes, links, fo, [
        (0.16, (0.036, 0.068, 0.076)),
        (0.50, (0.095, 0.156, 0.168)),
        (0.84, (0.175, 0.252, 0.264)),
    ])
    links.new(rp_s.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.12
    bsdf.inputs['Roughness'].default_value = 0.48
    add_bump(nodes, links, fo, bsdf, strength=0.40, dist=0.014)

    # 2. Darker Abyssal Shale Fins & Robe Folds
    m, nt, nodes, links, bsdf, tc = make_base("abyssal_shale")
    ns = add_noise(nodes, links, tc.outputs['Object'], 7.2, detail=9.0, rough=0.68, dist=0.25)
    rp_a = add_ramp(nodes, links, ns.outputs['Fac'], [
        (0.20, (0.024, 0.044, 0.052)),
        (0.58, (0.068, 0.112, 0.124)),
        (0.88, (0.132, 0.190, 0.202)),
    ])
    links.new(rp_a.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.14
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, ns.outputs['Fac'], bsdf, strength=0.36, dist=0.012)

    # 3. Cyclopean Wave-Carved Plinth & Sunken-Temple Throne Stone
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("plinth_marine", (0.040, 0.058, 0.062), (0.105, 0.138, 0.144), (0.188, 0.228, 0.232), True,  0.82, 0.56),
        ("throne_marine", (0.055, 0.074, 0.078), (0.138, 0.172, 0.178), (0.232, 0.272, 0.276), False, 0.74, 0.46),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=9.0, rough=0.68, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.4
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.25, 0.25, 0.25)), (0.028, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.68
        links.new(rp.outputs['Color'], mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.05, (0.12, 0.28, 0.18)), (0.42, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.68
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # 4. Verdigris-Patinated Bronze Trident, Offering Bowl, Braided Sash, Barnacles & Bone Fangs
    for mname, c0, c1, met, rough, b_str in (
        ("bronze_verdigris", (0.075, 0.145, 0.118), (0.285, 0.278, 0.155), 0.84, 0.36, 0.30),
        ("bronze_aged",      (0.165, 0.125, 0.062), (0.415, 0.315, 0.155), 0.88, 0.28, 0.24),
        ("barnacle_ivory",   (0.320, 0.315, 0.275), (0.565, 0.550, 0.485), 0.00, 0.82, 0.40),
        ("fang_bone",        (0.580, 0.545, 0.455), (0.820, 0.785, 0.685), 0.00, 0.28, 0.16),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.68, dist=0.22)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.22, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 5. Weathering Kelp/Moss & Cracks (wf_*)
    for fname, c0, c1, rough, b_str in (
        ("wf_ivy_leaf",   (0.025, 0.095, 0.052), (0.085, 0.205, 0.112), 0.64, 0.26),
        ("wf_fern_blade", (0.028, 0.105, 0.058), (0.095, 0.225, 0.125), 0.64, 0.24),
        ("wf_ivy_stem",   (0.036, 0.044, 0.032), (0.078, 0.092, 0.068), 0.86, 0.34),
        ("wf_moss_pad",   (0.025, 0.098, 0.060), (0.088, 0.215, 0.125), 0.90, 0.52),
        ("wf_crack_dark", (0.012, 0.016, 0.018), (0.032, 0.040, 0.044), 0.96, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.008, 0.012, 0.016, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    # 6. Cold Saturated Bioluminescent Cyan-Turquoise Eyes, Tidal Wave Inlays & Deep-Sea Brazier Glow (AgX-safe!)
    m, nt, nodes, links, bsdf, tc = make_base("cyan_eye")
    bsdf.inputs['Base Color'].default_value = (0.04, 0.88, 1.00, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.10
    bsdf.inputs['Emission Color'].default_value = (0.02, 0.86, 1.00, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.8

    m, nt, nodes, links, bsdf, tc = make_base("cyan_rune")
    bsdf.inputs['Base Color'].default_value = (0.02, 0.72, 0.92, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (0.02, 0.78, 0.96, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.0

    return mats


# ---------------------------------------------------------------------------
# 2. Monolithic Abyssal Sea-Stone Dagon Idol Builder (Faces +Y!)
# ---------------------------------------------------------------------------
class DagonBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.014, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.34)
            if bw > 1e-4:
                bmesh.ops.bevel(b2, geom=list(b2.edges), offset=bw, segments=2, affect='EDGES', clamp_overlap=True)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1, sy=1, sz=1, segs=14, rings=10, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def strut(self, mk, p0, p1, radius=0.026, segs=7):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-5:
            return
        mid = (v0 + v1) * 0.5
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=L)
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=q.to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=mid, verts=b2.verts)
        self._add(b2, mk, smooth=True)

    def tube(self, mk, pts, radius=0.03, segs=10, closed=False, smooth=True):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        n = len(vecs)
        b2 = bmesh.new()
        rings = []
        prev_u = None
        for i, p in enumerate(vecs):
            if closed:
                t = vecs[(i + 1) % n] - vecs[(i - 1) % n]
            elif i == 0:
                t = vecs[1] - vecs[0]
            elif i == n - 1:
                t = vecs[-1] - vecs[-2]
            else:
                t = vecs[i + 1] - vecs[i - 1]
            t = t.normalized() if t.length > 1e-6 else Vector((0, 0, 1))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                    u = t.cross(ref).normalized()
                else:
                    u.normalize()
            prev_u = u
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            rings.append([b2.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r) for k in range(segs)])
        for i in range(n if closed else n - 1):
            ni = (i + 1) % n
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b2.faces.new(tuple(reversed(rings[0])))
            b2.faces.new(rings[-1])
        self._add(b2, mk, smooth=smooth)

    def cat_pts(self, ctrl, subdiv=5):
        raw = [Vector(p) for p in ctrl]
        ext = [raw[0] - (raw[1] - raw[0])] + raw + [raw[-1] + (raw[-1] - raw[-2])]
        out = []
        for i in range(len(raw) - 1):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            for s in range(subdiv):
                t = s / float(subdiv)
                t2, t3 = t * t, t * t * t
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        out.append(raw[-1])
        return out

    def hollow_bowl(self, mk, cx, cy, cz, r_bot, r_top, h, wall=0.045, segs=22):
        b2 = bmesh.new()
        profile = [
            (r_bot, 0.0), (r_top * 0.82, h * 0.45), (r_top, h),
            (r_top - wall, h), (r_top * 0.78 - wall, h * 0.45), (r_bot * 0.76, wall * 1.1),
        ]
        rings = [[b2.verts.new((cx + math.cos(2 * math.pi * k / segs) * r,
                                cy + math.sin(2 * math.pi * k / segs) * r,
                                cz + dz)) for k in range(segs)] for r, dz in profile]
        for i in range(len(rings) - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        b2.faces.new(tuple(reversed(rings[0])))
        b2.faces.new(tuple(rings[-1]))
        self._add(b2, mk, smooth=True)

    def fin_web(self, mk, p_root, p_tip0, p_tip1, thick=0.018, scallop=0.14):
        """Sculptural curved fin membrane with deep scalloped concave trailing edge between spines."""
        b2 = bmesh.new()
        r, t0, t1 = Vector(p_root), Vector(p_tip0), Vector(p_tip1)
        mid_tip = 0.5 * (t0 + t1)
        tm = mid_tip + (r - mid_tip).normalized() * scallop
        q0 = t0.lerp(tm, 0.5) + (r - mid_tip).normalized() * (scallop * 0.25)
        q1 = tm.lerp(t1, 0.5) + (r - mid_tip).normalized() * (scallop * 0.25)
        n = (t0 - r).cross(t1 - r)
        n = n.normalized() if n.length > 1e-6 else Vector((1, 0, 0))
        h = n * (thick * 0.5)
        pts = (r, t0, q0, tm, q1, t1)
        f_v = [b2.verts.new(p + h) for p in pts]
        b_v = [b2.verts.new(p - h) for p in pts]
        for i in range(1, len(pts) - 1):
            b2.faces.new((f_v[0], f_v[i], f_v[i + 1]))
            b2.faces.new((b_v[0], b_v[i + 1], b_v[i]))
        for i in range(len(pts)):
            ni = (i + 1) % len(pts)
            b2.faces.new((f_v[i], f_v[ni], b_v[ni], b_v[i]))
        self._add(b2, mk, smooth=True)

    def coral_brazier(self, bx, by, z_base):
        """Breakout 03: Barnacle-crusted bronze tripod brazier glowing with cold bioluminescent cyan sea-fire."""
        self.cyl("throne_marine", bx, by, z_base + 0.04, 0.20, 0.17, 0.08, segs=8, smooth=False)
        for k in range(3):
            a = 2 * math.pi * k / 3.0 + 0.4
            self.strut("bronze_verdigris",
                       (bx + math.cos(a) * 0.14, by + math.sin(a) * 0.14, z_base + 0.07),
                       (bx + math.cos(a) * 0.10, by + math.sin(a) * 0.10, z_base + 0.36),
                       radius=0.025, segs=6)
        self.cyl("bronze_verdigris", bx, by, z_base + 0.36, 0.12, 0.22, 0.14, segs=16)
        self.cyl("bronze_aged",      bx, by, z_base + 0.44, 0.24, 0.24, 0.038, segs=16)
        # Tiny barnacles clinging to the bowl rim!
        for k in range(4):
            a = k * 1.55 + 0.2
            self.cyl("barnacle_ivory", bx + math.cos(a) * 0.21, by + math.sin(a) * 0.21, z_base + 0.40, 0.032, 0.014, 0.036, segs=6)
        self.sphere("cyan_rune", bx, by, z_base + 0.45, 0.150, sx=1.0, sy=1.0, sz=0.55, segs=10, rings=7)
        self.sphere("cyan_eye",  bx, by, z_base + 0.48, 0.082, sx=1.0, sy=1.0, sz=0.52, segs=8, rings=6)

    def barnacle_cluster(self, cx, cy, cz, count=4, scale=1.0, rng=None):
        r = rng or random.Random(int((cx + cy + cz) * 100))
        for _ in range(count):
            ox, oy, oz = r.uniform(-0.08, 0.08) * scale, r.uniform(-0.08, 0.08) * scale, r.uniform(-0.05, 0.05) * scale
            rad = r.uniform(0.024, 0.044) * scale
            self.cyl("barnacle_ivory", cx + ox, cy + oy, cz + oz, rad, rad * 0.45, rad * 1.15, segs=7,
                     rot=(r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), 0))

    # ------------------------------------------------------------------
    # Build Complete Monolithic Abyssal Dagon Idol (Faces +Y!)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(503)

        # === A. TWO-TIER WAVE-CARVED CYCLOPEAN MARINE-BASALT PLINTH (2x2 TILES, Z=0..0.52) ===
        self.box("plinth_marine", 0.0, 0.0, 0.13, 3.64, 3.64, 0.26, bevel=0.016)
        for ix in range(6):
            for iy in range(6):
                if 1 <= ix <= 4 and 1 <= iy <= 4:
                    continue
                bx = -1.55 + ix * 0.62
                by = -1.55 + iy * 0.62
                self.box("plinth_marine", bx, by, 0.14 + rng.uniform(-0.009, 0.009), 0.58, 0.58, 0.28, bevel=0.016)
        # Tier 2 upper basalt altar dais (Z = 0.26..0.52)
        self.box("plinth_marine", 0.0, -0.02, 0.39, 2.64, 2.60, 0.26, bevel=0.018)
        # Front projecting tidal-wave rune riser (+Y front!) with twin glowing cyan sinusoidal wave inlays!
        self.box("throne_marine", 0.0, 1.44, 0.37, 1.66, 0.32, 0.24, bevel=0.014)
        self.box("void_dark",     0.0, 1.60, 0.37, 1.38, 0.03, 0.15, bevel=0.0)
        for wz in (0.33, 0.41):
            w_pts = [(-0.62 + 1.24 * (k / 24.0), 1.616, wz + math.sin(k * 0.85) * 0.024) for k in range(25)]
            self.tube("cyan_rune", w_pts, radius=0.016, segs=6)
        # 4 Corner Coral/Barnacle-Crusted Bronze Votive Braziers!
        for sx in (-1.52, 1.52):
            for sy in (-1.52, 1.52):
                self.coral_brazier(sx, sy, 0.26)

        # === B. WAVE-CARVED SUNKEN-TEMPLE THRONE & FRONT OFFERING BOWL PEDESTAL ===
        self.box("throne_marine", 0.0, -0.22, 0.96, 1.72, 1.30, 0.88, bevel=0.020)
        for sgn in (-1.0, 1.0):
            ax = sgn * 0.94
            self.box("throne_marine", ax, -0.14, 1.10, 0.36, 1.46, 1.16, bevel=0.020)
            self.box("throne_marine", ax, -0.14, 1.70, 0.42, 1.54, 0.14, bevel=0.016)
            # Carved marine spiral scrolls on outer flanks & glowing vertical tidal lines on front posts
            sp_pts = [(ax + sgn * (0.18 + 0.014 * (k / 19.0)), -0.14 + math.cos(k * 0.38) * (0.03 + 0.24 * (k / 19.0)),
                       1.10 + math.sin(k * 0.38) * (0.03 + 0.24 * (k / 19.0))) for k in range(20)]
            self.tube("throne_marine", sp_pts, radius=lambda u: 0.018 + 0.020 * u, segs=6)
            w_post = [(ax + math.sin(k * 0.9) * 0.042, 0.61, 0.72 + k * 0.088) for k in range(10)]
            self.tube("cyan_rune", w_post, radius=0.016, segs=6)
        # Carved crashing-wave central pedestal rising right in front of the throne supporting the Offering Bowl!
        self.box("throne_marine", 0.0, 0.76, 0.94, 1.04, 0.76, 0.84, bevel=0.020)
        self.box("throne_marine", 0.0, 0.76, 1.38, 1.14, 0.84, 0.12, bevel=0.016)
        # Sculpted double curling ocean wave volutes on the front face of the offering pedestal!
        for sgn in (-1.0, 1.0):
            vol = []
            for k in range(20):
                t = k / 19.0
                a = t * 2.15 * math.pi
                r = 0.04 + 0.22 * (1.0 - 0.75 * t)
                vol.append((sgn * (0.28 - math.cos(a) * r * 0.85), 1.16 + 0.025 * (1.0 - t), 0.94 + math.sin(a) * r))
            self.tube("throne_marine", vol, radius=lambda u: 0.048 * (1.0 - 0.45 * u), segs=8)
        # Wide Hammered Patinated-Bronze & Verdigris Offering Bowl resting atop the wave pedestal!
        self.hollow_bowl("bronze_verdigris", 0.0, 0.80, 1.44, r_bot=0.22, r_top=0.45, h=0.25, wall=0.044, segs=24)
        self.cyl("bronze_aged", 0.0, 0.80, 1.68, 0.46, 0.46, 0.032, segs=24)

        # === C. VOXEL-SCULPTED MONOLITHIC ABYSSAL FISH-DEITY BODY & HEAD (ClayArmature -> Voxel Remesh!) ===
        clay = ClayArmature()

        # 1. Broad Muscular Marine Torso & Draped Ceremonial Stone Robes rising from Throne
        torso_pts = [(0.0, -0.22, 1.26), (0.0, -0.16, 1.72), (0.0, -0.10, 2.22), (0.0, -0.04, 2.66)]
        clay.loft_tube(torso_pts, lambda f: 0.56 + 0.12 * math.sin(f * math.pi) - 0.16 * (f ** 3), segs=16, ellip=(1.22, 0.86))
        # Sculpted pectoral plates & massive shoulders
        for sgn in (-1.0, 1.0):
            clay.metablob((sgn * 0.30, 0.24, 2.38), 0.24, sx=1.15, sy=0.82, sz=0.92)
            clay.metablob((sgn * 0.60, 0.02, 2.50), 0.28, sx=1.08, sy=1.02, sz=1.05)
            clay.metablob((sgn * 0.32, -0.12, 2.70), 0.25, sx=1.18, sy=0.98, sz=0.88)
        # Diagonal Sculpted Ceremonial Sea-Stone Robe / Cloak draping over LEFT shoulder (-X) across chest to RIGHT hip (+X)!
        for i_f in range(5):
            off_z = -0.14 + i_f * 0.075
            drape = clay.catmull_open([
                (-0.62, -0.10, 2.64 + off_z * 0.5),
                (-0.42,  0.34, 2.46 + off_z),
                ( 0.00,  0.38, 2.12 + off_z),
                ( 0.38,  0.34, 1.78 + off_z),
                ( 0.56,  0.10, 1.52 + off_z * 0.6),
            ], subdiv=5)
            clay.loft_tube(drape, lambda f: 0.088 + 0.022 * math.sin(f * math.pi), segs=10)
        # Cascading vertical robe mantle folds flowing down into throne seat
        for rx_r in (-0.42, -0.22, 0.0, 0.22, 0.42):
            clay.loft_tube([(rx_r, 0.26, 1.80), (rx_r * 1.1, 0.34, 1.48), (rx_r * 1.15, 0.36, 1.16)],
                           lambda f: 0.115, segs=9)

        # 2. Arms: RIGHT ARM (+X, viewer left!) gripping Towering Abyssal Trident | LEFT ARM (-X, viewer right!) sweeping OUTWARD in silhouette!
        # Right arm (+X): shoulder -> elbow -> strong clenched hand wrapped around vertical trident shaft at (0.98, 0.52, 2.12)
        r_arm = clay.catmull_open([
            (0.62,  0.02, 2.48),
            (0.88, -0.06, 2.16),
            (0.98,  0.14, 1.98),
            (0.98,  0.48, 2.12),
        ], subdiv=5)
        clay.loft_tube(r_arm, lambda f: 0.20 - 0.05 * f, segs=12)
        clay.metablob((0.98, 0.54, 2.14), 0.145, sx=1.08, sy=1.18, sz=1.08)  # clenched fist around trident!

        # Left arm (-X): reaches laterally OUTWARD to (-1.56, 0.24, 1.96) perpendicular to the camera so the open clawed palm reads crisply!
        l_arm = clay.catmull_open([
            (-0.62,  0.02, 2.48),
            (-0.92, -0.06, 2.12),
            (-1.14,  0.02, 1.88),
            (-1.38,  0.14, 1.92),
            (-1.54,  0.22, 1.96),
        ], subdiv=5)
        clay.loft_tube(l_arm, lambda f: 0.20 - 0.06 * f, segs=12)
        clay.metablob((-1.58, 0.24, 1.97), 0.125, sx=1.22, sy=1.05, sz=0.52)
        for ifg in range(4):
            fa = -0.52 + ifg * 0.34
            dx_f = -math.cos(fa) * 0.20
            dy_f =  math.sin(fa) * 0.20
            clay.loft_tube([
                (-1.60, 0.24, 1.97),
                (-1.62 + dx_f * 0.55, 0.24 + dy_f * 0.55, 1.99),
                (-1.62 + dx_f,        0.24 + dy_f,        2.06),
            ], lambda f: 0.032 * (1.0 - 0.52 * f), segs=7)

        # 3. Breakout 01: Gaunt, Angular Predatory Abyssal Fish-Monarch Head (ZERO bulbous cheek/chin blobs!)
        # Muscular webbed amphibian neck tapering forward into predatory skull
        clay.loft_tube([(0.0, -0.06, 2.64), (0.0, 0.04, 2.94), (0.0, 0.04, 3.22)],
                       lambda f: 0.32 - 0.04 * f, segs=16, ellip=(1.04, 1.10))
        # Swept-back angular piscine cranium (tapered forehead ridge + sleek parietal slope)
        clay.metablob((0.0, 0.02, 3.30), 0.31, sx=0.92, sy=1.26, sz=1.04)
        clay.loft_tube([(0.0, 0.08, 3.44), (0.0, 0.26, 3.32), (0.0, 0.44, 3.16)],
                       lambda f: 0.16 * (1.0 - 0.42 * f), segs=12, ellip=(1.05, 0.65))  # sharp nasal bridge ridge!
        # Wide curved angular predatory UPPER JAW arching around the gaping maw (slimmer ferocious snarl!)
        u_jaw = clay.catmull_open([
            (-0.29, 0.22, 3.00),
            (-0.21, 0.44, 3.05),
            ( 0.00, 0.57, 3.09),
            ( 0.21, 0.44, 3.05),
            ( 0.29, 0.22, 3.00),
        ], subdiv=4)
        clay.loft_tube(u_jaw, lambda f: 0.058 + 0.012 * math.sin(f * math.pi), segs=12, ellip=(1.0, 0.65))
        # Wide curved angular LOWER JAW dropped fiercely open in a roaring abyssal snarl!
        l_jaw = clay.catmull_open([
            (-0.26, 0.20, 2.86),
            (-0.19, 0.41, 2.76),
            ( 0.00, 0.52, 2.71),
            ( 0.19, 0.41, 2.76),
            ( 0.26, 0.20, 2.86),
        ], subdiv=4)
        clay.loft_tube(l_jaw, lambda f: 0.056 + 0.010 * math.sin(f * math.pi), segs=12, ellip=(1.0, 0.65))
        # Sharp V-angled predatory supraorbital brow crests & swept bony cheek/gill ridges (NO puffed spheres!)
        for sgn in (-1.0, 1.0):
            brow_d = clay.catmull_open([
                (sgn * 0.04, 0.40, 3.24),
                (sgn * 0.20, 0.40, 3.30),
                (sgn * 0.34, 0.22, 3.26),
            ], subdiv=4)
            clay.loft_tube(brow_d, lambda f: 0.048 * (1.0 - 0.28 * f), segs=9)
            # Swept angular cheekbone & 2 carved gill-plate ribs sweeping back into side fins
            for g_i, (gz0, gz1) in enumerate(((3.06, 3.02), (2.92, 2.86))):
                g_rib = clay.catmull_open([
                    (sgn * 0.22, 0.36, gz0),
                    (sgn * 0.34, 0.20, (gz0 + gz1) * 0.5),
                    (sgn * 0.36, 0.04, gz1),
                ], subdiv=4)
                clay.loft_tube(g_rib, lambda f: 0.042 * (1.0 - 0.20 * f), segs=8)

        # Fuse entire sea-stone Dagon body + predatory fish-deity head into ONE seamless sculpture!
        voxel_fuse_into_builder(
            clay, self, "sea_basalt_idol",
            voxel_size=0.015, smooth_iters=2, smooth_factor=0.45, decimate_ratio=0.34,
            displace={"type": 'VORONOI', "scale": 0.085, "depth": 2, "strength": 0.007},
        )

        # === CRISP NON-REMESHED HERO ACCENTS ===
        # 1. Breakout 01: Deep Recessed Gaping Maw + 16 Prominent Needle-Sharp Abyssal Fangs + Piercing Cyan Eyes!
        self.sphere("void_dark", 0.0, 0.36, 2.90, 0.21, sx=1.10, sy=0.80, sz=0.68, segs=12, rings=8)
        # 9 upper fangs jutting boldly from under the snarling upper lip (longer ferocious canines at i=2, 6!)
        for i_t in range(9):
            a = -1.16 + i_t * (2.32 / 8.0)
            fx = math.sin(a) * 0.235
            fy = 0.405 + math.cos(a) * 0.175
            flen = 0.145 if i_t in (2, 6) else (0.105 if i_t in (3, 4, 5) else 0.092)
            self.cyl("fang_bone", fx, fy, 3.035 - flen * 0.42, 0.020, 0.002, flen, segs=6, rot=(math.pi - 0.14, 0, 0))
        # 7 lower fangs jutting boldly upward from the roaring lower jaw!
        for i_t in range(7):
            a = -1.04 + i_t * (2.08 / 6.0)
            fx = math.sin(a) * 0.215
            fy = 0.395 + math.cos(a) * 0.155
            flen = 0.132 if i_t in (1, 5) else 0.092
            self.cyl("fang_bone", fx, fy, 2.755 + flen * 0.42, 0.018, 0.002, flen, segs=6, rot=(0.16, 0, 0))
        # Nostril slits & Fierce Recessed Glowing Bioluminescent Cyan Fish-God Eyes!
        for sgn in (-1.0, 1.0):
            self.sphere("void_dark", sgn * 0.075, 0.51, 3.15, 0.022, sx=0.75, sy=1.1, sz=0.65, segs=6, rings=5)
            self.sphere("void_dark", sgn * 0.205, 0.36, 3.18, 0.074, sx=1.22, sy=0.64, sz=0.76, rot=(0, -0.22 * sgn, -0.34 * sgn), segs=10, rings=7)
            self.sphere("cyan_eye",  sgn * 0.215, 0.398, 3.18, 0.052, sx=1.28, sy=0.52, sz=0.58, rot=(0, -0.22 * sgn, -0.34 * sgn), segs=10, rings=7)

        # 2. Breakout 01: Sweeping 7-Spine Serrated Dorsal Crest + 5-Spine Flared Scalloped Gill-Frill Fans!
        dorsal_roots = [
            (0.0, 0.22, 3.44), (0.0, 0.08, 3.55), (0.0, -0.08, 3.56),
            (0.0, -0.24, 3.48), (0.0, -0.34, 3.30), (0.0, -0.36, 3.06), (0.0, -0.34, 2.82),
        ]
        dorsal_tips = [
            (0.0, 0.18, 3.84), (0.0, -0.06, 4.08), (0.0, -0.34, 4.12),
            (0.0, -0.58, 3.94), (0.0, -0.72, 3.64), (0.0, -0.70, 3.26), (0.0, -0.58, 2.92),
        ]
        for r_p, t_p in zip(dorsal_roots, dorsal_tips):
            self.tube("sea_basalt_idol", [r_p, Vector(r_p).lerp(Vector(t_p), 0.5) + Vector((0, 0.02, 0.05)), t_p],
                      radius=lambda u: 0.028 * (1.0 - 0.78 * u), segs=7)
        for i_d in range(len(dorsal_roots) - 1):
            self.fin_web("abyssal_shale", dorsal_roots[i_d], dorsal_tips[i_d], dorsal_tips[i_d + 1], thick=0.018, scallop=0.14)
        # 5-Spine Wide-Flaring Scalloped Gill-Frill Cheek Fans behind both jaws!
        for sgn in (-1.0, 1.0):
            gill_roots = [
                (sgn * 0.30, 0.10, 3.36), (sgn * 0.34, 0.12, 3.20), (sgn * 0.35, 0.12, 3.04),
                (sgn * 0.33, 0.10, 2.88), (sgn * 0.28, 0.06, 2.74),
            ]
            gill_tips = [
                (sgn * 0.80, -0.16, 3.62), (sgn * 0.94, -0.22, 3.36), (sgn * 0.96, -0.22, 3.06),
                (sgn * 0.86, -0.18, 2.80), (sgn * 0.66, -0.12, 2.58),
            ]
            for r_p, t_p in zip(gill_roots, gill_tips):
                self.tube("sea_basalt_idol", [r_p, Vector(r_p).lerp(Vector(t_p), 0.5) + Vector((0, 0.04, 0.03)), t_p],
                          radius=lambda u: 0.026 * (1.0 - 0.76 * u), segs=7)
            for i_g in range(len(gill_roots) - 1):
                self.fin_web("abyssal_shale", gill_roots[i_g], gill_tips[i_g], gill_tips[i_g + 1], thick=0.016, scallop=0.12)

        # 3. Breakout 02: Prominent Proud Double-Braided Patinated-Bronze Robe Sash Hem + Medallions & Barnacles!
        sash_ctrl = [(-0.56, 0.06, 2.66), (-0.36, 0.48, 2.48), (0.04, 0.52, 2.14), (0.42, 0.46, 1.80), (0.58, 0.18, 1.54)]
        sash_pts = self.cat_pts(sash_ctrl, subdiv=5)
        self.tube("bronze_aged", sash_pts, radius=0.044, segs=9)
        sash_pts2 = [p + Vector((0.0, -0.015, -0.105)) for p in sash_pts]
        self.tube("bronze_verdigris", sash_pts2, radius=0.032, segs=8)
        for i_m in range(2, len(sash_pts) - 2, 2):
            pm = sash_pts[i_m] + Vector((0.0, 0.022, -0.052))
            self.sphere("bronze_aged", pm.x, pm.y, pm.z, 0.036, sx=1.0, sy=0.55, sz=1.0, segs=8, rings=6)
        for p_cl in ((0.64, 0.18, 2.64), (-0.58, 0.16, 2.62), (0.28, 0.46, 1.98), (-0.30, 0.48, 2.38),
                     (-1.72, 1.18, 0.28), (1.72, 1.18, 0.28)):
            self.barnacle_cluster(p_cl[0], p_cl[1], p_cl[2], count=5, scale=1.05, rng=rng)

        # 4. Breakout 02: TOWERING PATINATED-BRONZE & VERDIGRIS ABYSSAL TRIDENT IN RIGHT HAND (+X, viewer left!)
        tx, ty = 0.98, 0.56
        # Long vertical ribbed bronze shaft resting on plinth (Z = 0.52) rising past Dagon's fist to Z = 3.55
        self.cyl("bronze_verdigris", tx, ty, 2.04, 0.056, 0.052, 3.04, segs=14)
        self.cyl("bronze_aged",      tx, ty, 0.56, 0.088, 0.062, 0.12, segs=12)  # shaft butt ferrule
        for z_ring in (1.42, 2.58, 3.38):
            self.cyl("bronze_aged", tx, ty, z_ring, 0.078, 0.078, 0.065, segs=14)
        # Ornate flared trident crossguard collar + glowing bioluminescent cyan abyssal orb inlaid in center!
        self.sphere("bronze_verdigris", tx, ty, 3.56, 0.155, sx=1.40, sy=0.88, sz=0.95, segs=14, rings=10)
        self.sphere("cyan_eye",         tx, ty + 0.105, 3.56, 0.066, segs=10, rings=7)
        # Tall central broad barbed abyssal spearhead prong (Z = 3.64 -> 4.46)
        self.cyl("bronze_verdigris", tx, ty, 4.02, 0.084, 0.006, 0.86, segs=4, smooth=False)
        for sgn_b in (-1.0, 1.0):
            self.cyl("bronze_aged", tx + sgn_b * 0.095, ty, 3.90, 0.042, 0.006, 0.24, segs=6, rot=(0, -sgn_b * 0.68, 0))
        # Twin sweeping curved barbed outer trident prongs curving out & up!
        for sgn_p in (-1.0, 1.0):
            pr_ctrl = [
                (tx + sgn_p * 0.13, ty, 3.54),
                (tx + sgn_p * 0.40, ty, 3.66),
                (tx + sgn_p * 0.47, ty, 3.96),
                (tx + sgn_p * 0.36, ty, 4.26),
            ]
            self.tube("bronze_verdigris", self.cat_pts(pr_ctrl, subdiv=5),
                      radius=lambda u: 0.058 * (1.0 - 0.82 * (u ** 1.15)) + 0.008, segs=10)
            # Outer barb spur on each curved prong
            self.cyl("bronze_aged", tx + sgn_p * 0.48, ty, 3.98, 0.032, 0.005, 0.18, segs=6, rot=(0, sgn_p * 0.85, 0))

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("DeityDagonMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("DeityDagon", me)
        bpy.context.collection.objects.link(obj)

        # === D. UNIFIED 3D WEATHERING: WET SUBTERRANEAN MARINE MOSS & CRACKS ===
        dec = WeatheringDecorator(obj, mats)
        for mp_pt, mr, mnh, msd in (
            ((-1.56,  1.20, 0.28), 0.18, (0, 0, 1), 981),
            (( 1.56,  1.18, 0.28), 0.18, (0, 0, 1), 982),
            ((-1.14,  1.42, 0.28), 0.16, (0, 0, 1), 983),
            (( 1.16,  1.40, 0.28), 0.16, (0, 0, 1), 984),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.22,  1.82, 0.22), (-0.82,  1.82, 0.05), (0,  1, 0), 0.014, 991),
            (( 0.86,  1.82, 0.22), ( 1.24,  1.82, 0.06), (0,  1, 0), 0.014, 992),
            ((-1.82,  0.46, 0.22), (-1.82,  0.90, 0.06), (-1, 0, 0), 0.014, 993),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, deity-dagon.babylon Export & effigy-dagon.webp!
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    db = DagonBuilder(mats)
    db.build_all()
    obj = db.to_object(mats)

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov = {"active_object": obj, "object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0

    tex_size = 2048
    ao_size = 512
    it = bpy.data.images.new("Dag2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Dag512AO", ao_size, ao_size, alpha=False, float_buffer=True)
    it.colorspace_settings.name = 'Non-Color'
    ia.colorspace_settings.name = 'Non-Color'
    ins = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = it
        m.node_tree.nodes.active = n
        ins[mk] = n

    def ri(im):
        a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        return a.reshape((im.size[1], im.size[0], 4))

    def bp(bt, spp=1, t=None):
        ti = t if t is not None else it
        for n in ins.values():
            n.image = ti
        scene.cycles.samples = spp
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt, margin=4 if ti.size[0] >= 2048 else 2, use_clear=True)
        return ri(ti).copy()

    sm = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        sm[mk] = float(b.inputs['Metallic'].default_value)
        b.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bl = bp('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = sm[mk]

    rl = bp('ROUGHNESS')
    se = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), float(b.inputs['Emission Strength'].default_value))
        mv = sm[mk]
        b.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        b.inputs['Emission Strength'].default_value = 1.0
    ml = bp('EMIT')
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]
    el = bp('EMIT')
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    na = bp('NORMAL')

    ans = {}
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        an = nt.nodes.new('ShaderNodeAmbientOcclusion')
        an.samples = 6
        an.only_local = True
        an.inputs['Distance'].default_value = 1.05
        nt.links.new(an.outputs['AO'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.0
        ans[mk] = an
    ar = bp('EMIT', 2, ia)
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ans[mk])
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]

    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    up_fac = tex_size // ao_size
    aou = np.repeat(np.repeat(aos, up_fac, axis=0), up_fac, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]

    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.24 + 0.76 * np.power(aov, 1.35)), 0, 1), 1 / 2.10) * 0.94, 0, 0.96)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.8)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.38 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.32 + 0.68 * aov), 0, 0.92)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.85, 0, 1), 1 / 2.2), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    def sw(arr, fn, q=88, half=False):
        op = os.path.join(MODELS_DIR, fn)
        data = arr[::2, ::2, :] if half else arr
        h_s, w_s = data.shape[0], data.shape[1]
        im = bpy.data.images.new(fn, w_s, h_s, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(data.ravel())
        im.filepath_raw = op
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = q
        im.save()
        bpy.data.images.remove(im)
        return op

    pa = sw(alb, "deity-dagon-albedo.webp",   90, half=False)
    pn = sw(nrm, "deity-dagon-normal.webp",   92, half=False)
    ps = sw(spc, "deity-dagon-spec.webp",     86, half=True)
    pe = sw(emi, "deity-dagon-emissive.webp", 88, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("DeityDagon_Baked_2K_PBR")
    bm_m.use_nodes = True
    nt = bm_m.node_tree
    nodes, links = nt.nodes, nt.links
    b = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    def lt(p_path, nc):
        im = bpy.data.images.load(p_path)
        im.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn
    links.new(lt(pa, False).outputs['Color'], b.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.94
    links.new(lt(pn, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], b.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(ps, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], b.inputs['Roughness'])
    links.new(lt(pe, False).outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 2.0
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

    # Export single-mesh deity-dagon.babylon!
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    pl, nl, ul, il = [], [], [], []
    vm = {}
    for tri in me.loop_triangles:
        vo = []
        for li in tri.loops:
            lp = me.loops[li]
            v = me.vertices[lp.vertex_index]
            wp = mw @ v.co
            px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
            wn = nmat @ (me.corner_normals[li].vector if has_cn else v.normal)
            wn = wn.normalized() if wn.length > 1e-8 else Vector((0, 0, 1))
            nx_v, ny_v, nz_v = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
            k = (px, py, pz, round(nx_v, 3), round(ny_v, 3), round(nz_v, 3), u, vv)
            idx = vm.get(k)
            if idx is None:
                idx = len(pl) // 3
                vm[k] = idx
                pl.extend((px, py, pz))
                nl.extend((nx_v, ny_v, nz_v))
                ul.extend((u, vv))
            vo.append(idx)
        a, b_i, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
        e1 = (pl[b_i] - pl[a], pl[b_i + 1] - pl[a + 1], pl[b_i + 2] - pl[a + 2])
        e2 = (pl[d] - pl[a], pl[d + 1] - pl[a + 1], pl[d + 2] - pl[a + 2])
        cx_v = e1[1] * e2[2] - e1[2] * e2[1]
        cy_v = e1[2] * e2[0] - e1[0] * e2[2]
        cz_v = e1[0] * e2[1] - e1[1] * e2[0]
        na_v = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
        if cx_v * na_v[0] + cy_v * na_v[1] + cz_v * na_v[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}
    bd = {
        "autoClear": True, "clearColor": [0.04, 0.07, 0.10, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "deity_dagon_baked_hero", "id": "deity_dagon_baked_hero", "uniqueId": 8301,
            "ambient": [0, 0, 0], "diffuse": [0.84, 0.87, 0.88], "specular": [0.90, 0.90, 0.90], "emissive": [1, 1, 1],
            "specularPower": 52, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("deity-dagon-albedo.webp"),
            "bumpTexture": ts("deity-dagon-normal.webp", 0.94),
            "specularTexture": ts("deity-dagon-spec.webp"),
            "emissiveTexture": ts("deity-dagon-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "deity_dagon_hero_baked", "id": "deity_dagon_hero_baked", "uniqueId": 8302, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "deity_dagon_baked_hero", "materialUniqueId": 8301,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "deity-dagon.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    # Dramatic Abyssal Deep-Sea Studio Lighting (lit cleanly from +Y front side!)
    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=6.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Key",  'AREA', 800, (0.90, 0.96, 1.00), (-4.5,  6.2, 6.8), (52, 0, -145), 6.0)
    add_l("Fill", 'AREA', 480, (0.36, 0.84, 0.96), ( 5.8,  4.8, 4.2), (62, 0,  132), 7.0)
    add_l("Rim",  'AREA', 520, (0.68, 0.90, 1.00), ( 0.0, -6.5, 6.2), (55, 0,    0), 7.0)
    w = bpy.data.worlds.new("AbyssStudio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.06, 0.08, 1)
        bg.inputs[1].default_value = 0.65

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 5.6
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 2.08))
    cp = ic + Vector((-3.8, 5.2, 3.0)).normalized() * 14.0
    co.location = cp
    co.rotation_euler = (ic - cp).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    rov = {"scene": scene}
    if win:
        rov["window"] = win

    # 1. 512x512 Transparent WebP Portrait -> game/public/art/challenge/effigy-dagon.webp!
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'WEBP'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.quality = 92
    scene.render.filepath = os.path.join(ICONS_DIR, "effigy-dagon.webp")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 2. 1280x960 Hero Preview PNG
    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((-4.8, 6.2, 4.3))
    co.rotation_euler = (Vector((0.0, 0.0, 2.08)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(BLENDER_DIR, "deity_dagon_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 3. 800x600 Abyssal Head, Fangs & Gill Frills Close-Up PNG
    cd.lens = 50
    co.location = Vector((-1.25, 3.55, 3.35))
    co.rotation_euler = (Vector((0.05, 0.25, 3.06)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "deity_dagon_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "deity_dagon.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[DEITY DAGON 2K SCULPT COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
