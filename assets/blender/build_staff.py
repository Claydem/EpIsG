"""Hero Sector IV Building 3/8: 'Бытовой корпус' (staff, 2x2 tiles, v2 — Pure Neon AAA 2K PBR)
Coastal Staff Quarters & Crew Lodge — Exact 1:1 Match to assets/concepts/staff-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Coastal Noir + subtle marine craft:
- A. Weathered 2x2 granite flagstone plinth (X, Y in [-1.92, +1.92], Z=0..0.34) with rusticated blocks,
     mossy seams, curbstone coping, flagstone paving grid & stone cracks
- B. Aged cream-stone stucco & rusticated granite-quoin 2-story Coastal Lodge (X in [-1.52, +0.44], Y in [-0.70, +1.48])
     with steep hipped weathered dark-slate roof, oxidized verdigris-copper hip ridges & twin brass spire finials,
     Breakout 03 glowing gabled roof dormer window, tall rusticated stone hearth chimney with twin clay pots,
     and arched warm-amber multipane windows flanked by weathered dark-teal wooden louver shutters
- C. Breakout 01: Covered varnished-teak front porch veranda with turned timber columns, bronze tentacle-scroll
     knee brackets, timber balustrade, front entry steps, paneled teak door crowned by a carved stone Nautilus-Shell
     relief lintel, gleaming brass ship's watch bell & twin warm Victorian wall sconces
- D. Breakout 02: Side service yard enclosed by wrought-iron picket fence on stone posts, 3 stacked wooden supply
     crates, oak & brass-hooped water barrel, resting crew park bench, coiled hemp mooring rope & potted ferns
- E. Unified BVHTree 3D Weathering: creeping green coastal ivy vines, stone cracks, moss pads & fern tufts
- 2K Cycles procedural PBR bake (staff-{albedo,normal,spec,emissive}.webp) -> 1 draw call staff.babylon
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory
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

    # Weathered coastal granite plinth, paving & carved quoins/lintels
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.125, 0.118, 0.102), (0.258, 0.244, 0.212), (0.382, 0.364, 0.318), True,  0.86, 0.54),
        ("granite_paving", (0.118, 0.112, 0.096), (0.238, 0.226, 0.196), (0.356, 0.340, 0.298), False, 0.84, 0.44),
        ("granite_carved", (0.155, 0.146, 0.126), (0.312, 0.296, 0.258), (0.455, 0.434, 0.382), False, 0.78, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=9.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.5
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.30, 0.30, 0.30)), (0.025, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.65
        links.new(rp.outputs['Color'], mca)
        links.new(cr_r.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.04, (0.24, 0.36, 0.18)), (0.35, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.66
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # Aged Mediterranean Cream-Limestone Stucco Plaster
    m, nt, nodes, links, bsdf, tc = make_base("stucco_aged")
    ns1 = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=9.0, rough=0.72, dist=0.25)
    ns2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.74)
    ms, msf, msa, msb, mso = _make_mix(nodes, 'FLOAT')
    msf.default_value = 0.32
    links.new(ns1.outputs['Fac'], msa)
    links.new(ns2.outputs['Fac'], msb)
    sr = add_ramp(nodes, links, mso, [
        (0.16, (0.225, 0.200, 0.162)),
        (0.52, (0.415, 0.378, 0.312)),
        (0.86, (0.565, 0.522, 0.440)),
    ])
    links.new(sr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.86
    add_bump(nodes, links, mso, bsdf, strength=0.34, dist=0.014)

    # Weathered Coastal Dark-Slate Shingle Roof (true shingle course grid + sea-salt moss patina!)
    m, nt, nodes, links, bsdf, tc = make_base("slate_roof")
    sep_s = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep_s.inputs['Vector'])
    add_xy = nodes.new('ShaderNodeMath')
    add_xy.operation = 'ADD'
    links.new(sep_s.outputs['X'], add_xy.inputs[0])
    links.new(sep_s.outputs['Y'], add_xy.inputs[1])
    comb = nodes.new('ShaderNodeCombineXYZ')
    links.new(add_xy.outputs['Value'], comb.inputs['X'])
    links.new(sep_s.outputs['Z'], comb.inputs['Y'])
    brk = nodes.new('ShaderNodeTexBrick')
    brk.offset = 0.5
    brk.inputs['Scale'].default_value = 9.0
    brk.inputs['Mortar Size'].default_value = 0.025
    brk.inputs['Brick Width'].default_value = 0.45
    brk.inputs['Row Height'].default_value = 0.26
    brk.inputs['Color1'].default_value = (0.062, 0.082, 0.094, 1.0)
    brk.inputs['Color2'].default_value = (0.118, 0.145, 0.158, 1.0)
    brk.inputs['Mortar'].default_value = (0.028, 0.036, 0.042, 1.0)
    links.new(comb.outputs['Vector'], brk.inputs['Vector'])
    links.new(brk.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.68
    add_bump(nodes, links, brk.outputs['Fac'], bsdf, strength=0.44, dist=0.014)

    # Oxidized Verdigris Copper Trim & Weathered Dark-Teal Louver Shutters
    for cname, s0, s1, s2, met, rough in (
        ("verdigris_copper", (0.046, 0.125, 0.108), (0.122, 0.275, 0.232), (0.215, 0.405, 0.338), 0.56, 0.40),
        ("teal_shutter",     (0.036, 0.092, 0.088), (0.082, 0.188, 0.175), (0.145, 0.278, 0.258), 0.0,  0.74),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        nc = add_noise(nodes, links, tc.outputs['Object'], 5.5, detail=8.0, rough=0.68, dist=0.30)
        rp = add_ramp(nodes, links, nc.outputs['Fac'], [(0.18, s0), (0.55, s1), (0.88, s2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nc.outputs['Fac'], bsdf, strength=0.28, dist=0.010)

    # Varnished Teak, Crate Timber, Clay Terracotta & Hemp Rope
    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.080, 0.042, 0.020), (0.188, 0.106, 0.050), (0.295, 0.172, 0.084), 0.50),
        ("crate_wood",     (0.118, 0.072, 0.036), (0.235, 0.152, 0.078), (0.345, 0.232, 0.125), 0.72),
        ("terracotta",     (0.195, 0.072, 0.040), (0.365, 0.148, 0.078), (0.485, 0.215, 0.115), 0.78),
        ("hemp_rope",      (0.185, 0.148, 0.092), (0.345, 0.282, 0.178), (0.465, 0.392, 0.255), 0.90),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        nw = add_noise(nodes, links, tc.outputs['Object'], 7.5, detail=8.0, rough=0.70, dist=0.38)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.38, dist=0.012)

    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.036, 0.040, 0.046), (0.105, 0.112, 0.122), 0.84, 0.48, 0.32),
        ("bronze_aged",  (0.148, 0.096, 0.048), (0.345, 0.232, 0.122), 0.84, 0.34, 0.26),
        ("brass_aged",   (0.245, 0.178, 0.068), (0.535, 0.402, 0.165), 0.88, 0.28, 0.20),
        ("brass_bright", (0.380, 0.285, 0.115), (0.760, 0.595, 0.265), 0.90, 0.22, 0.14),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    for fname, c0, c1, rough, b_str in (
        ("wf_ivy_leaf",   (0.042, 0.125, 0.034), (0.142, 0.282, 0.074), 0.62, 0.26),
        ("wf_fern_blade", (0.052, 0.142, 0.038), (0.160, 0.315, 0.086), 0.65, 0.24),
        ("wf_ivy_stem",   (0.055, 0.042, 0.024), (0.112, 0.086, 0.048), 0.84, 0.34),
        ("wf_moss_pad",   (0.045, 0.118, 0.034), (0.128, 0.248, 0.068), 0.90, 0.50),
        ("wf_crack_dark", (0.024, 0.022, 0.020), (0.052, 0.048, 0.042), 0.94, 0.40),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.012, 0.014, 0.018, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Coastal Lodge Builder
# ---------------------------------------------------------------------------
class LodgeBuilder:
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.010, smooth=False):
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=14, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1, sy=1, sz=1, segs=12, rings=8, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def strut(self, mk, p0, p1, radius=0.025, segs=8):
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

    def tube(self, mk, pts, radius=0.03, segs=8, closed=False, smooth=True):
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

    def hipped_roof(self, mk, cx, cy, z0, w, l, h, ridge_l=0.95):
        """True 4-slope Mediterranean hipped roof mesh + crisp verdigris hip ridges!"""
        hw, hl = w * 0.5, l * 0.5
        hr = min(hl * 0.85, ridge_l * 0.5)
        b2 = bmesh.new()
        v0 = b2.verts.new((cx - hw, cy - hl, z0))
        v1 = b2.verts.new((cx + hw, cy - hl, z0))
        v2 = b2.verts.new((cx + hw, cy + hl, z0))
        v3 = b2.verts.new((cx - hw, cy + hl, z0))
        r0 = b2.verts.new((cx, cy - hr, z0 + h))
        r1 = b2.verts.new((cx, cy + hr, z0 + h))
        b2.faces.new((v0, v1, r0))
        b2.faces.new((v1, v2, r1, r0))
        b2.faces.new((v2, v3, r1))
        b2.faces.new((v3, v0, r0, r1))
        b2.faces.new((v3, v2, v1, v0))
        self._add(b2, mk, smooth=False)
        # Oxidized verdigris-copper hip ridges & top ridge cap + twin brass finials!
        for p_a, p_b in (((cx - hw, cy - hl, z0), (cx, cy - hr, z0 + h)),
                         ((cx + hw, cy - hl, z0), (cx, cy - hr, z0 + h)),
                         ((cx + hw, cy + hl, z0), (cx, cy + hr, z0 + h)),
                         ((cx - hw, cy + hl, z0), (cx, cy + hr, z0 + h)),
                         ((cx, cy - hr, z0 + h), (cx, cy + hr, z0 + h))):
            self.strut("verdigris_copper", p_a, p_b, radius=0.042, segs=6)
        for ry_f in (cy - hr, cy + hr):
            self.cyl("brass_aged", cx, ry_f, z0 + h + 0.14, 0.036, 0.008, 0.28, segs=8)
            self.sphere("brass_bright", cx, ry_f, z0 + h + 0.06, 0.042, segs=8, rings=6)

    def shuttered_window(self, wx, wy, wz, w=0.44, h=0.68, facing='X+'):
        yaw = math.pi * 0.5 if facing == 'X+' else -math.pi * 0.5 if facing == 'X-' else 0.0
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def wp(lx, ly, lz):
            return Vector((wx, wy, wz)) + rm @ Vector((lx, ly, lz))

        # Stone sill, glowing amber arched pane & teak muntins
        self.box("granite_carved", *wp(0, -0.04, -h * 0.5 - 0.035), w + 0.16, 0.14, 0.07, rot=(0, 0, yaw), bevel=0.008)
        rect_h = h - w * 0.48
        self.box("lantern_glow", *wp(0, 0.01, -h * 0.5 + rect_h * 0.5), w - 0.04, 0.05, rect_h, rot=(0, 0, yaw), bevel=0.0)
        arch_z = -h * 0.5 + rect_h
        self.cyl("lantern_glow", *wp(0, 0.01, arch_z), w * 0.46, w * 0.46, 0.05, segs=12, rot=(math.pi * 0.5, 0, yaw))
        self.box("varnished_teak", *wp(0, -0.02, 0.0), 0.025, 0.04, h - 0.04, rot=(0, 0, yaw), bevel=0.003)
        self.box("varnished_teak", *wp(0, -0.02, -0.04), w - 0.02, 0.04, 0.025, rot=(0, 0, yaw), bevel=0.003)
        self.box("varnished_teak", *wp(0, -0.02, arch_z), w - 0.02, 0.04, 0.025, rot=(0, 0, yaw), bevel=0.003)
        # Weathered dark-teal wooden louver shutters hinged open on both sides!
        for sgn in (-1.0, 1.0):
            self.box("teal_shutter", *wp(sgn * (w * 0.5 + 0.11), -0.03, 0.0), 0.18, 0.045, h - 0.04, rot=(0, 0, yaw), bevel=0.006)
            for si in range(5):
                self.box("iron_forged", *wp(sgn * (w * 0.5 + 0.11), -0.052, -h * 0.34 + si * (h * 0.68 / 4.0)), 0.14, 0.012, 0.014, rot=(0, 0, yaw), bevel=0.002)

    def wall_sconce(self, wx, wy, wz, normal_dir=(0, -1)):
        nx, ny = normal_dir
        self.box("iron_forged", wx, wy, wz, 0.06, 0.06, 0.12, bevel=0.006)
        lx, ly = wx + nx * 0.11, wy + ny * 0.11
        self.strut("iron_forged", (wx, wy, wz + 0.02), (lx, ly, wz + 0.02), radius=0.014)
        self.cyl("lantern_glow", lx, ly, wz - 0.05, 0.045, 0.055, 0.11, segs=6)
        self.cyl("brass_aged",   lx, ly, wz + 0.03, 0.075, 0.020, 0.055, segs=6)
        self.cyl("iron_forged",  lx, ly, wz - 0.11, 0.038, 0.050, 0.020, segs=6)

    def crate(self, cx, cy, z0, sz=0.38, yaw=0.0):
        self.box("crate_wood", cx, cy, z0 + sz * 0.5, sz, sz, sz, rot=(0, 0, yaw), bevel=0.012)
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        # Raised perimeter frame battens + diagonal cross brace!
        for sgn in (-1.0, 1.0):
            p = Vector((cx, cy, z0 + sz * 0.5)) + rm @ Vector((0, sgn * (sz * 0.5 + 0.008), 0))
            self.box("varnished_teak", p.x, p.y, p.z, sz * 0.96, 0.022, 0.05, rot=(0, 0.78, yaw), bevel=0.004)
            p2 = Vector((cx, cy, z0 + sz * 0.5)) + rm @ Vector((sgn * (sz * 0.5 + 0.008), 0, 0))
            self.box("varnished_teak", p2.x, p2.y, p2.z, 0.022, sz * 0.96, 0.05, rot=(0.78, 0, yaw), bevel=0.004)

    def barrel(self, cx, cy, z0, r=0.18, h=0.48):
        self.cyl("varnished_teak", cx, cy, z0 + h * 0.25, r * 0.86, r, h * 0.5, segs=14)
        self.cyl("varnished_teak", cx, cy, z0 + h * 0.75, r, r * 0.86, h * 0.5, segs=14)
        for zh, rh in ((0.10, r * 0.94), (0.24, r * 1.02), (0.38, r * 0.94)):
            self.cyl("brass_aged", cx, cy, z0 + zh, rh, rh, 0.028, segs=14)

    def park_bench(self, cx, cy, z0, yaw=0.0):
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            return Vector((cx, cy, z0)) + rm @ Vector((lx, ly, lz))
        for sx in (-0.36, 0.36):
            self.box("iron_forged", *tp(sx, -0.14, 0.16), 0.04, 0.04, 0.32, rot=(0, 0, yaw), bevel=0.004)
            self.box("iron_forged", *tp(sx,  0.14, 0.26), 0.04, 0.04, 0.52, rot=(0.14, 0, yaw), bevel=0.004)
            self.box("iron_forged", *tp(sx,  0.00, 0.22), 0.04, 0.32, 0.035, rot=(0, 0, yaw), bevel=0.004)
        for sy_s in (-0.11, 0.0, 0.11):
            self.box("varnished_teak", *tp(0, sy_s, 0.26), 0.86, 0.08, 0.032, rot=(0, 0, yaw), bevel=0.005)
        for sz_b in (0.39, 0.50):
            self.box("varnished_teak", *tp(0, 0.14, sz_b), 0.86, 0.032, 0.085, rot=(0.16, 0, yaw), bevel=0.005)


# ---------------------------------------------------------------------------
# 3. Assemble Coastal Staff Quarters & Crew Lodge (staff, 2x2)
# ---------------------------------------------------------------------------
def build_staff(mats):
    hb = LodgeBuilder(mats)
    Z0 = 0.34

    # =========================================================================
    # A. 2x2 WEATHERED GRANITE FLAGSTONE PLINTH (X, Y in [-1.92, +1.92])
    # =========================================================================
    hb.box("granite_plinth", 0.0, 0.0, 0.16, 3.76, 3.76, 0.32, bevel=0.025)
    for i in range(7):
        p = -1.60 + i * (3.20 / 6.0)
        hb.box("granite_carved", p, -1.84, 0.32, 0.48, 0.22, 0.08, bevel=0.012)
        hb.box("granite_carved", p,  1.84, 0.32, 0.48, 0.22, 0.08, bevel=0.012)
        hb.box("granite_carved", -1.84, p, 0.32, 0.22, 0.48, 0.08, bevel=0.012)
        hb.box("granite_carved",  1.84, p, 0.32, 0.22, 0.48, 0.08, bevel=0.012)
    for gx in range(6):
        for gy in range(6):
            sx_p, sy_p = -1.48 + gx * 0.59, -1.48 + gy * 0.59
            hb.box("granite_paving", sx_p, sy_p, 0.325 + (0.007 if (gx + gy) % 2 == 0 else -0.004), 0.55, 0.55, 0.05, bevel=0.008)

    # =========================================================================
    # B. AGED STUCCO & GRANITE-QUOIN LODGE + HIPPED SLATE ROOF + DORMER + CHIMNEY!
    #    Centered at hx = -0.48, hy = +0.36, W = 1.96 (X in [-1.46, +0.50]), L = 2.16 (Y in [-0.72, +1.44])
    # =========================================================================
    hx, hy = -0.48, 0.36
    hw, hl = 1.96, 2.16
    Z_EAVES = Z0 + 1.56  # 1.90

    hb.box("granite_plinth", hx, hy, Z0 + 0.20, hw + 0.08, hl + 0.08, 0.40, bevel=0.016)
    hb.box("stucco_aged",    hx, hy, Z0 + 0.96, hw,        hl,        1.20, bevel=0.014)
    hb.box("granite_carved", hx, hy, Z_EAVES - 0.04, hw + 0.14, hl + 0.14, 0.10, bevel=0.010)
    # Alternating rusticated granite corner quoins!
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            qx, qy = hx + sx_c * (hw * 0.5 + 0.02), hy + sy_c * (hl * 0.5 + 0.02)
            for qi in range(5):
                ql = 0.24 if qi % 2 == 0 else 0.16
                qs = 0.16 if qi % 2 == 0 else 0.24
                hb.box("granite_carved", qx, qy, Z0 + 0.34 + qi * 0.28, ql, qs, 0.24, bevel=0.012)

    # Steep Hipped Dark-Slate Roof covering BOTH Main Lodge & Front Porch Veranda!
    roof_y = hy - 0.34  # extends forward cleanly over veranda!
    roof_l = hl + 0.88
    hb.hipped_roof("slate_roof", hx, roof_y, Z_EAVES, hw + 0.34, roof_l, 1.18, ridge_l=1.12)
    # Oxidized Verdigris-Copper Perimeter Rainwater Eaves Cornice!
    hb.box("verdigris_copper", hx, roof_y, Z_EAVES + 0.02, hw + 0.38, roof_l + 0.04, 0.06, bevel=0.008)

    # BREAKOUT 03: UPPER GABLED ROOF DORMER WINDOW (right slope +X) & TALL STONE HEARTH CHIMNEY!
    dx_d, dy_d, dz_d = hx + 0.62, hy + 0.12, Z_EAVES + 0.42
    hb.box("stucco_aged", dx_d, dy_d, dz_d, 0.58, 0.56, 0.48, bevel=0.010)
    hb.box("lantern_glow", dx_d + 0.29, dy_d, dz_d, 0.05, 0.32, 0.32, bevel=0.0)
    hb.box("varnished_teak", dx_d + 0.31, dy_d, dz_d, 0.03, 0.03, 0.34, bevel=0.003)
    hb.box("varnished_teak", dx_d + 0.31, dy_d, dz_d, 0.03, 0.34, 0.03, bevel=0.003)
    for sgn_y in (-1.0, 1.0):
        hb.box("verdigris_copper", dx_d + 0.02, dy_d + sgn_y * 0.18, dz_d + 0.32, 0.68, 0.38, 0.055,
               rot=(-sgn_y * 0.62, 0, 0), bevel=0.008)
    # Matching smaller rear-left dormer for 360-degree richness!
    hb.box("stucco_aged", hx - 0.62, hy + 0.12, dz_d, 0.56, 0.52, 0.44, bevel=0.010)
    hb.box("lantern_glow", hx - 0.90, hy + 0.12, dz_d, 0.05, 0.28, 0.28, bevel=0.0)
    for sgn_y in (-1.0, 1.0):
        hb.box("verdigris_copper", hx - 0.64, hy + 0.12 + sgn_y * 0.17, dz_d + 0.30, 0.64, 0.36, 0.05,
               rot=(-sgn_y * 0.62, 0, 0), bevel=0.008)

    # Tall Rusticated Granite Hearth Chimney rising cleanly through rear-right roof slope!
    chx, chy = hx + 0.42, hy + 0.96
    hb.box("granite_plinth", chx, chy, Z_EAVES + 0.92, 0.46, 0.44, 1.72, bevel=0.016)
    hb.box("granite_carved", chx, chy, Z_EAVES + 1.56, 0.54, 0.52, 0.10, bevel=0.012)
    hb.box("granite_carved", chx, chy, Z_EAVES + 1.80, 0.56, 0.54, 0.12, bevel=0.012)
    for p_dx in (-0.11, 0.11):
        hb.cyl("terracotta", chx + p_dx, chy, Z_EAVES + 1.98, 0.075, 0.062, 0.24, segs=10)
        hb.cyl("void_dark",  chx + p_dx, chy, Z_EAVES + 2.09, 0.045, 0.045, 0.04, segs=8)

    # Glowing Shuttered Arched Windows on Right Yard Wall (+X) & Left Wall (-X)!
    for wy_w in (hy - 0.36, hy + 0.52):
        hb.shuttered_window(hx + hw * 0.5, wy_w, Z0 + 0.92, w=0.44, h=0.68, facing='X+')
        hb.shuttered_window(hx - hw * 0.5, wy_w, Z0 + 0.92, w=0.44, h=0.68, facing='X-')

    # =========================================================================
    # C. BREAKOUT 01: COVERED VARNISHED-TEAK FRONT VERANDA, NAUTILUS LINTEL & SHIP'S BELL!
    #    Y in [-1.46, -0.72], X in [-1.46, +0.50]
    # =========================================================================
    Z_PORCH = Z0 + 0.24  # 0.58
    hb.box("granite_plinth", hx, -1.09, Z0 + 0.10, hw + 0.04, 0.76, 0.20, bevel=0.012)
    hb.box("varnished_teak", hx, -1.09, Z_PORCH - 0.03, hw + 0.06, 0.78, 0.08, bevel=0.010)
    # 3 Timber Entry Steps leading up to center of front porch!
    for si in range(3):
        hb.box("varnished_teak", hx, -1.52 - si * 0.14, Z_PORCH - 0.06 - si * 0.08, 0.76, 0.16, 0.075, bevel=0.008)
    # 4 Turned Varnished-Teak Porch Columns + Sculpted Bronze Tentacle-Scroll Knee Brackets!
    col_xs = [hx - hw * 0.46, hx - 0.38, hx + 0.38, hx + hw * 0.46]
    for cx_p in col_xs:
        hb.box("granite_carved", cx_p, -1.42, Z_PORCH + 0.06, 0.14, 0.14, 0.12, bevel=0.008)
        hb.cyl("varnished_teak", cx_p, -1.42, 0.5 * (Z_PORCH + Z_EAVES), 0.056, 0.048, Z_EAVES - Z_PORCH, segs=10)
        for sgn_b in (-1.0, 1.0):
            if (cx_p == col_xs[0] and sgn_b < 0) or (cx_p == col_xs[-1] and sgn_b > 0):
                continue
            hb.tube("bronze_aged", [
                (cx_p, -1.42, Z_EAVES - 0.24),
                (cx_p + sgn_b * 0.14, -1.42, Z_EAVES - 0.14),
                (cx_p + sgn_b * 0.18, -1.42, Z_EAVES - 0.04),
            ], radius=lambda t: 0.022 * (1 - 0.4 * t), segs=6)
    hb.box("varnished_teak", hx, -1.42, Z_EAVES - 0.05, hw + 0.06, 0.12, 0.10, bevel=0.008)
    # Wooden Porch Balustrade Railings (left front, right front & both sides!)
    for p_a, p_b in (((col_xs[0], -1.42), (col_xs[1], -1.42)),
                     ((col_xs[2], -1.42), (col_xs[3], -1.42)),
                     ((col_xs[0], -1.42), (col_xs[0], -0.72)),
                     ((col_xs[3], -1.42), (col_xs[3], -0.72))):
        v0, v1 = Vector((*p_a, Z_PORCH)), Vector((*p_b, Z_PORCH))
        hb.strut("varnished_teak", v0 + Vector((0, 0, 0.44)), v1 + Vector((0, 0, 0.44)), radius=0.032, segs=6)
        hb.strut("varnished_teak", v0 + Vector((0, 0, 0.08)), v1 + Vector((0, 0, 0.08)), radius=0.024, segs=6)
        n_b = max(3, int((v1 - v0).length / 0.14))
        for bi in range(1, n_b):
            bp = v0.lerp(v1, bi / n_b)
            hb.strut("varnished_teak", bp + Vector((0, 0, 0.08)), bp + Vector((0, 0, 0.44)), radius=0.016, segs=5)

    # Recessed Paneled Teak Front Door + Carved Stone NAUTILUS-SHELL Lintel + Glowing Windows + Brass Ship's Bell!
    dy_f = hy - hl * 0.5  # -0.72
    hb.box("varnished_teak", hx, dy_f - 0.02, Z_PORCH + 0.50, 0.56, 0.08, 0.98, bevel=0.008)
    hb.box("bronze_aged",    hx, dy_f - 0.06, Z_PORCH + 0.50, 0.42, 0.02, 0.84, bevel=0.005)
    hb.sphere("brass_bright", hx + 0.16, dy_f - 0.08, Z_PORCH + 0.48, 0.025, segs=6, rings=5)
    # Carved Stone Nautilus-Shell Lintel Crest crowning the door!
    hb.box("granite_carved", hx, dy_f - 0.04, Z_PORCH + 1.04, 0.72, 0.14, 0.18, bevel=0.012)
    naut_pts = [(hx + math.cos(k / 24.0 * math.pi * 3.8) * (0.012 + 0.065 * (k / 24.0)),
                 dy_f - 0.115,
                 Z_PORCH + 1.04 + math.sin(k / 24.0 * math.pi * 3.8) * (0.012 + 0.065 * (k / 24.0))) for k in range(25)]
    hb.tube("granite_carved", naut_pts, radius=lambda t: 0.010 + 0.016 * t, segs=6)
    # Twin porch front windows + warm Victorian brass sconces!
    for sgn in (-1.0, 1.0):
        hb.box("lantern_glow",   hx + sgn * 0.62, dy_f - 0.01, Z_PORCH + 0.62, 0.34, 0.05, 0.52, bevel=0.0)
        hb.box("varnished_teak", hx + sgn * 0.62, dy_f - 0.04, Z_PORCH + 0.62, 0.025, 0.03, 0.52, bevel=0.003)
        hb.box("varnished_teak", hx + sgn * 0.62, dy_f - 0.04, Z_PORCH + 0.62, 0.34, 0.03, 0.025, bevel=0.003)
        hb.wall_sconce(hx + sgn * 0.38, dy_f - 0.02, Z_PORCH + 0.78, normal_dir=(0, -1))
    # Gleaming Tarnished-Brass Ship's Watch Bell hanging beside right porch post!
    bx_b, by_b, bz_b = hx + 0.28, -1.36, Z_EAVES - 0.32
    hb.strut("iron_forged", (hx + 0.38, -1.42, bz_b + 0.08), (bx_b, by_b, bz_b + 0.08), radius=0.014)
    hb.cyl("brass_bright", bx_b, by_b, bz_b, 0.085, 0.036, 0.13, segs=12)
    hb.sphere("brass_aged", bx_b, by_b, bz_b - 0.07, 0.022, segs=6, rings=5)

    # =========================================================================
    # D. BREAKOUT 02: SIDE SERVICE YARD (CRATES, OAK BARREL, BENCH, ROPE & IRON FENCE!)
    # =========================================================================
    # Wrought-Iron Perimeter Yard Fence on Stone Corner Posts!
    fence_segs = [
        ((0.92, -1.62), (1.68, -1.62)),
        ((1.68, -1.62), (1.68,  1.58)),
        ((1.68,  1.58), (0.52,  1.58)),
    ]
    for fx_p, fy_p in ((0.92, -1.62), (1.68, -1.62), (1.68, 0.0), (1.68, 1.58)):
        hb.box("granite_carved", fx_p, fy_p, Z0 + 0.28, 0.16, 0.16, 0.56, bevel=0.010)
        hb.sphere("granite_carved", fx_p, fy_p, Z0 + 0.60, 0.075, segs=8, rings=6)
    for p_a, p_b in fence_segs:
        v0, v1 = Vector((*p_a, Z0)), Vector((*p_b, Z0))
        hb.strut("iron_forged", v0 + Vector((0, 0, 0.48)), v1 + Vector((0, 0, 0.48)), radius=0.016, segs=6)
        hb.strut("iron_forged", v0 + Vector((0, 0, 0.10)), v1 + Vector((0, 0, 0.10)), radius=0.014, segs=6)
        n_pk = max(3, int((v1 - v0).length / 0.12))
        for pi in range(1, n_pk):
            pp = v0.lerp(v1, pi / n_pk)
            hb.strut("iron_forged", pp + Vector((0, 0, 0.04)), pp + Vector((0, 0, 0.54)), radius=0.009, segs=5)

    # 3 Stacked Wooden Resort Supply Crates + Brass-Hooped Oak Barrel beside side wall!
    hb.crate(0.82, -0.35, Z0, sz=0.38, yaw= 0.08)
    hb.crate(0.84,  0.08, Z0, sz=0.36, yaw=-0.12)
    hb.crate(0.82, -0.14, Z0 + 0.38, sz=0.34, yaw=0.22)
    hb.barrel(0.88, 0.52, Z0, r=0.18, h=0.48)

    # Resting Crew Varnished-Teak & Iron Park Bench along right yard fence!
    hb.park_bench(1.38, 0.42, Z0, yaw=math.pi * 0.5)

    # Coiled Thick Hemp Mooring Rope beside front-right stone fence post!
    for layer in range(3):
        pts_r = [(1.18 + math.cos(2 * math.pi * k / 16) * (0.16 - layer * 0.025),
                  -1.26 + math.sin(2 * math.pi * k / 16) * (0.16 - layer * 0.025),
                  Z0 + 0.03 + layer * 0.042) for k in range(16)]
        hb.tube("hemp_rope", pts_r, radius=0.026, segs=6, closed=True)

    # 2 Terracotta Planter Pots flanking the side yard!
    for tx_p, ty_p in ((0.72, -0.82), (0.86, 1.15)):
        hb.cyl("terracotta", tx_p, ty_p, Z0 + 0.13, 0.10, 0.15, 0.26, segs=12)

    # Materialize base mesh FIRST so BVHTree weathering snaps directly to granite & stucco!
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    mesh = bpy.data.meshes.new("Staff_Hero_Mesh")
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Staff_Hero", mesh)
    bpy.context.collection.objects.link(obj)

    # =========================================================================
    # E. UNIFIED WEATHERING: CREEPING COASTAL IVY, STONE CRACKS, MOSS & FERNS!
    # =========================================================================
    dec = WeatheringDecorator(obj, mats)
    for pts_v, nh, sc_v, sd_v in (
        ([( 0.50,  1.38, 0.38), ( 0.52,  0.98, 1.05), ( 0.50,  0.55, 1.62)], ( 1,  0, 0.2), 0.98, 601),
        ([(-1.46, -0.58, 0.38), (-1.48,  0.10, 0.96), (-1.46,  0.75, 1.50)], (-1,  0, 0.2), 1.02, 602),
        ([(-1.42,  1.44, 0.38), (-0.85,  1.46, 1.08), (-0.25,  1.46, 1.55)], ( 0,  1, 0.2), 0.98, 603),
        ([(-1.82, -1.84, 0.08), (-1.20, -1.86, 0.22), (-0.65, -1.86, 0.32)], ( 0, -1, 0.2), 0.90, 604),
    ):
        dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

    for pa_c, pb_c, nh_c, w_c, sd_c in (
        ((-1.45, -1.86, 0.28), (-0.90, -1.86, 0.08), (0, -1, 0), 0.015, 621),
        (( 0.65, -1.86, 0.28), ( 1.35, -1.86, 0.09), (0, -1, 0), 0.015, 622),
        (( 1.86, -0.85, 0.28), ( 1.86,  0.10, 0.09), (1,  0, 0), 0.015, 623),
    ):
        dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

    for mp_pt, mr, mnh, msd in (
        ((-1.65, -1.65, 0.34), 0.16, (0, 0, 1), 631),
        (( 1.62, -1.62, 0.34), 0.14, (0, 0, 1), 632),
        ((-1.65,  1.62, 0.34), 0.16, (0, 0, 1), 633),
    ):
        dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

    # Lush Coastal Ferns inside the 2 terracotta pots + yard corners!
    for fx_f, fy_f, fz_f, fsc, fsd in (
        ( 0.72, -0.82, Z0 + 0.24, 0.72, 641),
        ( 0.86,  1.15, Z0 + 0.24, 0.75, 642),
        (-1.68, -1.65, Z0,        0.88, 643),
        (-1.68,  1.62, Z0,        0.92, 644),
    ):
        dec.fern_tuft(fx_f, fy_f, cz=fz_f, scale=fsc, seed=fsd)
    dec.commit()

    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Beauty Renders & Single-Mesh .babylon Export
# ---------------------------------------------------------------------------
def bake_and_export_staff(obj, mats, tex_size=2048):
    t_start = time.time()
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
    for o in bpy.context.scene.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = 512
    it = bpy.data.images.new("Stf2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Stf512AO", ao_size,  ao_size,  alpha=False, float_buffer=True)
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
        sm[mk] = b.inputs['Metallic'].default_value
        b.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    it.colorspace_settings.name = 'Non-Color'
    bl = bp('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = sm[mk]
    rl = bp('ROUGHNESS')
    se = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), b.inputs['Emission Strength'].default_value)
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
        an.samples = 5
        an.only_local = True
        an.inputs['Distance'].default_value = 1.15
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
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.26 + 0.74 * np.power(aov, 1.38)), 0, 1), 1 / 2.12) * 0.90, 0, 0.95)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.8)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.32 + 0.68 * aov), 0, 0.90)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.72, 0, 1), 1 / 2.2), 0, 1.0)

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

    pa = sw(alb, "staff-albedo.webp",   90, half=False)
    pn = sw(nrm, "staff-normal.webp",   92, half=False)
    ps = sw(spc, "staff-spec.webp",     86, half=True)
    pe = sw(emi, "staff-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Staff_Baked_2K_PBR")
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
    nm.inputs['Strength'].default_value = 0.92
    links.new(lt(pn, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], b.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(ps, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], b.inputs['Roughness'])
    links.new(lt(pe, False).outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.65
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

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
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "staff_baked_hero", "id": "staff_baked_hero", "uniqueId": 7301,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("staff-albedo.webp"),
            "bumpTexture": ts("staff-normal.webp", 0.90),
            "specularTexture": ts("staff-spec.webp"),
            "emissiveTexture": ts("staff-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "staff_hero_baked", "id": "staff_hero_baked", "uniqueId": 7302, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "staff_baked_hero", "materialUniqueId": 7301,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "staff.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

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
    add_l("Sun",  'SUN',  3.5, (1.0, 0.92, 0.80), (6, -7, 9), (48, 12, 34))
    add_l("Fill", 'AREA', 420, (0.68, 0.82, 0.96), (-7, -5, 7), (58, 0, -64), 8.0)
    add_l("Rim",  'AREA', 320, (1.0, 0.84, 0.64), (4, 8, 7), (118, 0, 15), 7.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1)
        bg.inputs[1].default_value = 0.72

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 5.9
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.55))
    cp = ic + Vector((5.4, -6.2, 4.2)).normalized() * 14.0
    co.location = cp
    co.rotation_euler = (ic - cp).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    rov = {"scene": scene}
    if win:
        rov["window"] = win

    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-staff.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((4.8, -5.6, 3.85))
    co.rotation_euler = (Vector((0.0, 0.0, 1.45)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "staff_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((2.6, -4.1, 2.0))
    co.rotation_euler = (Vector((0.1, -0.45, 0.95)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "staff_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "staff.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[STAFF v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_staff(mats)
    bake_and_export_staff(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
