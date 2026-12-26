"""Hero Sector IV Building 8/8: 'Редакционный корпус' (newsOffice -> news-office.babylon, 2x2 tiles, v2 — Pure Neon AAA 2K PBR)
Island Daily Editorial Headquarters & Rotary Printing House — Exact 1:1 Match to assets/concepts/newsOffice-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Beaux-Arts Noir + subtle maritime-Lovecraftian craft:
- A. Weathered 2x2 granite ashlar plinth (X, Y in [-1.92, +1.92], Z=0..0.34) with wide 4-step front granite
     editorial stairs, flagstone sidewalk paving & elevated right-flank granite printing-house loading dock
- B. Two-Story Aged-Brick & Rusticated-Granite Editorial Block with granite belt course, corner quoins, carved
     Ammonite-scroll cornice brackets, arched dark-oak double entrance doors with twin amber sconces & Ammonite
     medallion, wide segmental-arched pressroom window, and rows of warm honey-amber arched editorial windows
- C. Breakout 01: Projecting Square Brick-and-Granite Clock Tower with Large Illuminated Amber-Cream Brass Street
     Clock (tick marks & clock hands), Flared Bell-Shaped Oxidized Verdigris-Copper Spire Roof with brass finial,
     Steep Verdigris Mansard Roof with glowing Dormer Windows, Brick Chimney & Forged-Iron Roof Cresting Railing
- D. Breakout 02: Ground-Floor Street Newspaper Kiosk — brass 'ISLAND DAILY' signboard, Burgundy-and-Cream Striped
     Canvas Awning, warm open counter, Stacked Twine-Tied Newspaper Bundles & Illuminated Front-Page Showcase Board
- E. Breakout 03: Printing House Loading Ramp (right flank) with wrought-iron railings, stone stairs, Three Giant
     Cylindrical Cream Newsprint Paper Rolls on wooden pallets, Iron Hand-Truck Dolly, Printing-Ink Crates &
     Curved Riveted Iron Rotary-Press Ventilation Duct
- F. Unified BVHTree 3D Weathering: creeping green coastal ivy vines, stone cracks, moss pads & fern tufts
- 2K Cycles procedural PBR bake (news-office-{albedo,normal,spec,emissive}.webp) -> 1 draw call news-office.babylon + icon-newsOffice.png
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler, Matrix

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

    # Weathered coastal granite plinth, paving & carved stonework
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.118, 0.114, 0.098), (0.248, 0.238, 0.206), (0.372, 0.356, 0.312), True,  0.86, 0.54),
        ("granite_paving", (0.112, 0.108, 0.094), (0.234, 0.224, 0.196), (0.356, 0.340, 0.300), False, 0.84, 0.44),
        ("granite_carved", (0.156, 0.148, 0.130), (0.312, 0.298, 0.262), (0.456, 0.436, 0.386), False, 0.78, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=9.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.2
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.28, 0.28, 0.28)), (0.025, (1.0, 1.0, 1.0))])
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
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.04, (0.22, 0.35, 0.17)), (0.34, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.64
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # Aged Coastal Brick
    m, nt, nodes, links, bsdf, tc = make_base("brick_aged")
    sep_b = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep_b.inputs['Vector'])
    add_xy = nodes.new('ShaderNodeMath')
    add_xy.operation = 'ADD'
    links.new(sep_b.outputs['X'], add_xy.inputs[0])
    links.new(sep_b.outputs['Y'], add_xy.inputs[1])
    comb = nodes.new('ShaderNodeCombineXYZ')
    links.new(add_xy.outputs['Value'], comb.inputs['X'])
    links.new(sep_b.outputs['Z'], comb.inputs['Y'])
    brk = nodes.new('ShaderNodeTexBrick')
    brk.offset = 0.5
    brk.inputs['Scale'].default_value = 6.2
    brk.inputs['Mortar Size'].default_value = 0.022
    brk.inputs['Mortar Smooth'].default_value = 0.25
    brk.inputs['Brick Width'].default_value = 0.55
    brk.inputs['Row Height'].default_value = 0.24
    brk.inputs['Color1'].default_value = (0.212, 0.090, 0.056, 1.0)
    brk.inputs['Color2'].default_value = (0.116, 0.052, 0.036, 1.0)
    brk.inputs['Mortar'].default_value = (0.178, 0.168, 0.148, 1.0)
    links.new(comb.outputs['Vector'], brk.inputs['Vector'])
    ng = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=8.0, rough=0.72, dist=0.32)
    gr = add_ramp(nodes, links, ng.outputs['Fac'], [(0.18, (0.58, 0.54, 0.50)), (0.55, (0.94, 0.90, 0.86)), (0.88, (1.12, 1.08, 1.02))])
    mb_c, mbf, mba, mbb, mbo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
    mbf.default_value = 0.82
    links.new(brk.outputs['Color'], mba)
    links.new(gr.outputs['Color'], mbb)
    links.new(mbo, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    add_bump(nodes, links, brk.outputs['Fac'], bsdf, strength=0.48, dist=0.014)

    # Oxidized Verdigris Copper (Mansard Roof, Dormers & Clock Tower Bell Dome)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 3.4, detail=9.0, rough=0.68, dist=0.35)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=6.0, rough=0.72)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.36
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.18, (0.044, 0.124, 0.106)),
        (0.48, (0.116, 0.268, 0.226)),
        (0.76, (0.200, 0.382, 0.318)),
        (0.92, (0.262, 0.445, 0.368)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.38
    add_bump(nodes, links, mco, bsdf, strength=0.28, dist=0.012)

    # Slate-Zinc Flat Upper Mansard Deck
    m, nt, nodes, links, bsdf, tc = make_base("zinc_roof")
    nz = add_noise(nodes, links, tc.outputs['Object'], 8.0, detail=7.0, rough=0.68)
    rp = add_ramp(nodes, links, nz.outputs['Fac'], [(0.22, (0.088, 0.106, 0.114)), (0.78, (0.185, 0.214, 0.224))])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.62
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, nz.outputs['Fac'], bsdf, strength=0.22, dist=0.010)

    # Wood, Crate Timber, Burgundy Awning, Cream Canvas & Cream Newsprint Paper Rolls!
    for wname, c0, c1, rough in (
        ("wood_dark",       (0.068, 0.038, 0.022), (0.168, 0.098, 0.054), 0.66),
        ("wood_crate",      (0.165, 0.108, 0.056), (0.315, 0.215, 0.118), 0.80),
        ("awning_burgundy", (0.178, 0.024, 0.028), (0.328, 0.048, 0.054), 0.86),
        ("awning_cream",    (0.545, 0.498, 0.408), (0.725, 0.675, 0.570), 0.84),
        ("newsprint_paper", (0.580, 0.548, 0.470), (0.785, 0.748, 0.655), 0.82),
        ("twine_brown",     (0.185, 0.125, 0.062), (0.310, 0.220, 0.118), 0.90),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        nw = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.20)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.22, dist=0.009)

    # Metals (Forged Iron, Aged Bronze, Tarnished Brass, Bright Brass, Chimney Terracotta)
    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.036, 0.040, 0.046), (0.108, 0.114, 0.124), 0.84, 0.48, 0.34),
        ("duct_iron",    (0.072, 0.078, 0.084), (0.175, 0.186, 0.196), 0.80, 0.46, 0.32),
        ("bronze_aged",  (0.146, 0.096, 0.048), (0.342, 0.232, 0.120), 0.84, 0.34, 0.28),
        ("brass_aged",   (0.248, 0.180, 0.068), (0.542, 0.408, 0.168), 0.88, 0.26, 0.20),
        ("brass_bright", (0.390, 0.295, 0.118), (0.775, 0.608, 0.270), 0.90, 0.20, 0.14),
        ("terracotta",   (0.225, 0.082, 0.045), (0.415, 0.165, 0.090), 0.00, 0.84, 0.34),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Weathering Foliage Materials (wf_*)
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
    bsdf.inputs['Base Color'].default_value = (0.010, 0.012, 0.016, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    # Warm Honey-Amber Windows, Illuminated Editorial Clock & Front-Page Showcase Glow
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.64, 0.20, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.58, 0.16, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    m, nt, nodes, links, bsdf, tc = make_base("clock_glow")
    bsdf.inputs['Base Color'].default_value = (0.98, 0.84, 0.48, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.78, 0.34, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.4

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Editorial & Printing House Builder
# ---------------------------------------------------------------------------
class NewsOfficeBuilder:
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, smooth=False):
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

    def strut(self, mk, p0, p1, radius=0.022, segs=7):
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

    def mansard_frustum(self, mk, cx, cy, z_bot, z_top, bw0, bl0, bw1, bl1):
        """Beaux-Arts truncated pyramid mansard roof block."""
        b2 = bmesh.new()
        hw0, hl0 = bw0 * 0.5, bl0 * 0.5
        hw1, hl1 = bw1 * 0.5, bl1 * 0.5
        b0 = b2.verts.new((cx - hw0, cy - hl0, z_bot))
        b1 = b2.verts.new((cx + hw0, cy - hl0, z_bot))
        b2v = b2.verts.new((cx + hw0, cy + hl0, z_bot))
        b3 = b2.verts.new((cx - hw0, cy + hl0, z_bot))
        t0 = b2.verts.new((cx - hw1, cy - hl1, z_top))
        t1 = b2.verts.new((cx + hw1, cy - hl1, z_top))
        t2 = b2.verts.new((cx + hw1, cy + hl1, z_top))
        t3 = b2.verts.new((cx - hw1, cy + hl1, z_top))
        b2.faces.new((b0, b1, t1, t0))
        b2.faces.new((b1, b2v, t2, t1))
        b2.faces.new((b2v, b3, t3, t2))
        b2.faces.new((b3, b0, t0, t3))
        b2.faces.new((t0, t1, t2, t3))
        b2.faces.new((b3, b2v, b1, b0))
        self._add(b2, mk, smooth=False)

    def bell_tower_roof(self, mk, cx, cy, z_bot, z_top, base_w, levels=7):
        """Flared concave-curve Beaux-Arts square verdigris copper dome roof."""
        b2 = bmesh.new()
        rings = []
        for i in range(levels):
            t = i / float(levels - 1)
            # Concave sweeping bell taper from base_w to 0.08
            w = base_w * (0.06 + 0.94 * ((1.0 - t) ** 1.65))
            hw = w * 0.5
            z = z_bot + (z_top - z_bot) * t
            rings.append([
                b2.verts.new((cx - hw, cy - hw, z)),
                b2.verts.new((cx + hw, cy - hw, z)),
                b2.verts.new((cx + hw, cy + hw, z)),
                b2.verts.new((cx - hw, cy + hw, z)),
            ])
        for i in range(levels - 1):
            for k in range(4):
                nk = (k + 1) % 4
                b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        b2.faces.new(tuple(rings[-1]))
        b2.faces.new(tuple(reversed(rings[0])))
        self._add(b2, mk, smooth=False)

    def dormer(self, dx, dy, dz_bot, face='Y-'):
        """Gabled verdigris copper mansard dormer window with warm glowing arched glass."""
        dw, dd, dh = 0.38, 0.34, 0.44
        if face in ('Y-', 'Y+'):
            s = 1.0 if face == 'Y+' else -1.0
            self.box("verdigris_copper", dx, dy, dz_bot + dh * 0.5, dw, dd, dh, bevel=0.008)
            self.box("lantern_glow", dx, dy + s * (dd * 0.5 - 0.01), dz_bot + dh * 0.46, dw - 0.12, 0.04, dh - 0.14, bevel=0.0)
            self.box("iron_forged", dx, dy + s * (dd * 0.5 + 0.015), dz_bot + dh * 0.46, 0.02, 0.02, dh - 0.14, bevel=0.002)
            self.box("iron_forged", dx, dy + s * (dd * 0.5 + 0.015), dz_bot + dh * 0.46, dw - 0.11, 0.02, 0.02, bevel=0.002)
            for sgn in (-1.0, 1.0):
                self.box("verdigris_copper", dx + sgn * 0.12, dy + s * 0.02, dz_bot + dh + 0.07,
                         0.28, dd + 0.10, 0.045, rot=(0, sgn * 0.58, 0), bevel=0.005)
            self.box("bronze_aged", dx, dy + s * 0.02, dz_bot + dh + 0.16, 0.06, dd + 0.10, 0.04, bevel=0.004)
        else:
            s = 1.0 if face == 'X+' else -1.0
            self.box("verdigris_copper", dx, dy, dz_bot + dh * 0.5, dd, dw, dh, bevel=0.008)
            self.box("lantern_glow", dx + s * (dd * 0.5 - 0.01), dy, dz_bot + dh * 0.46, 0.04, dw - 0.12, dh - 0.14, bevel=0.0)
            self.box("iron_forged", dx + s * (dd * 0.5 + 0.015), dy, dz_bot + dh * 0.46, 0.02, 0.02, dh - 0.14, bevel=0.002)
            self.box("iron_forged", dx + s * (dd * 0.5 + 0.015), dy, dz_bot + dh * 0.46, 0.02, dw - 0.11, 0.02, bevel=0.002)
            for sgn in (-1.0, 1.0):
                self.box("verdigris_copper", dx + s * 0.02, dy + sgn * 0.12, dz_bot + dh + 0.07,
                         dd + 0.10, 0.28, 0.045, rot=(-sgn * 0.58, 0, 0), bevel=0.005)
            self.box("bronze_aged", dx + s * 0.02, dy, dz_bot + dh + 0.16, dd + 0.10, 0.06, 0.04, bevel=0.004)

    def arched_window(self, wx, wy, wz_bot, w=0.38, h=0.68, face='Y-'):
        arch_r = w * 0.5
        rect_h = h - arch_r
        z_spring = wz_bot + rect_h
        if face in ('Y-', 'Y+'):
            s = 1.0 if face == 'Y+' else -1.0
            self.box("granite_carved", wx, wy + s * 0.04, wz_bot - 0.035, w + 0.12, 0.13, 0.07, bevel=0.008)
            for dx in (-w * 0.5 - 0.035, w * 0.5 + 0.035):
                self.box("granite_carved", wx + dx, wy + s * 0.025, wz_bot + rect_h * 0.5, 0.07, 0.09, rect_h, bevel=0.007)
            for i in range(5):
                a = math.pi * (i + 0.5) / 5.0
                self.box("granite_carved", wx + math.cos(a) * (arch_r + 0.045), wy + s * 0.030,
                         z_spring + math.sin(a) * (arch_r + 0.045), 0.075, 0.09, 0.095,
                         rot=(0, math.pi * 0.5 - a, 0), bevel=0.006)
            self.box("lantern_glow", wx, wy + s * 0.006, wz_bot + rect_h * 0.5, w - 0.03, 0.035, rect_h, bevel=0.0)
            self.cyl("lantern_glow", wx, wy + s * 0.006, z_spring, arch_r - 0.015, arch_r - 0.015, 0.035,
                     segs=12, rot=(math.pi * 0.5, 0, 0), smooth=False)
            self.box("iron_forged", wx, wy + s * 0.026, wz_bot + (h - 0.04) * 0.5, 0.020, 0.020, h - 0.05, bevel=0.002)
            for dz in (0.22, rect_h):
                self.box("iron_forged", wx, wy + s * 0.026, wz_bot + dz, w - 0.02, 0.020, 0.020, bevel=0.002)
        else:
            s = 1.0 if face == 'X+' else -1.0
            self.box("granite_carved", wx + s * 0.04, wy, wz_bot - 0.035, 0.13, w + 0.12, 0.07, bevel=0.008)
            for dy in (-w * 0.5 - 0.035, w * 0.5 + 0.035):
                self.box("granite_carved", wx + s * 0.025, wy + dy, wz_bot + rect_h * 0.5, 0.09, 0.07, rect_h, bevel=0.007)
            for i in range(5):
                a = math.pi * (i + 0.5) / 5.0
                self.box("granite_carved", wx + s * 0.030, wy + math.cos(a) * (arch_r + 0.045),
                         z_spring + math.sin(a) * (arch_r + 0.045), 0.09, 0.075, 0.095,
                         rot=(a - math.pi * 0.5, 0, 0), bevel=0.006)
            self.box("lantern_glow", wx + s * 0.006, wy, wz_bot + rect_h * 0.5, 0.035, w - 0.03, rect_h, bevel=0.0)
            self.cyl("lantern_glow", wx + s * 0.006, wy, z_spring, arch_r - 0.015, arch_r - 0.015, 0.035,
                     segs=12, rot=(0, math.pi * 0.5, 0), smooth=False)
            self.box("iron_forged", wx + s * 0.026, wy, wz_bot + (h - 0.04) * 0.5, 0.020, 0.020, h - 0.05, bevel=0.002)
            for dz in (0.22, rect_h):
                self.box("iron_forged", wx + s * 0.026, wy, wz_bot + dz, 0.020, w - 0.02, 0.020, bevel=0.002)

    def wall_sconce(self, wx, wy, wz, normal_dir=(0, -1)):
        nx, ny = normal_dir
        self.box("iron_forged", wx, wy, wz, 0.07, 0.07, 0.12, bevel=0.007)
        lx, ly = wx + nx * 0.12, wy + ny * 0.12
        self.strut("iron_forged", (wx, wy, wz + 0.025), (lx, ly, wz + 0.025), radius=0.012, segs=6)
        self.cyl("verdigris_copper", lx, ly, wz + 0.05, 0.07, 0.018, 0.06, segs=6, smooth=False)
        self.cyl("lantern_glow", lx, ly, wz - 0.026, 0.04, 0.052, 0.10, segs=6, smooth=False)
        self.cyl("iron_forged", lx, ly, wz - 0.082, 0.018, 0.042, 0.028, segs=6, smooth=False)

    def newspaper_bundle(self, bx, by, bz, yaw=0.0, stack_n=2):
        """Twine-tied stack of fresh cream newspapers (Breakout 02!)."""
        for i in range(stack_n):
            z = bz + 0.048 + i * 0.095
            y_jit = yaw + (0.08 if i % 2 else -0.05)
            self.box("newsprint_paper", bx, by, z, 0.24, 0.18, 0.088, rot=(0, 0, y_jit), bevel=0.008)
            self.box("twine_brown", bx, by, z, 0.25, 0.018, 0.094, rot=(0, 0, y_jit), bevel=0.002)
            self.box("twine_brown", bx, by, z, 0.018, 0.19, 0.094, rot=(0, 0, y_jit), bevel=0.002)

    def newsprint_roll(self, rx, ry, rz, axis='Y', r=0.20, length=0.52, yaw=0.0):
        """Giant cylindrical rotary-press cream newsprint paper roll with dark hollow cardboard core (Breakout 03!)."""
        if axis == 'Z':
            rot = (0, 0, yaw)
            self.cyl("newsprint_paper", rx, ry, rz + length * 0.5, r, r, length, segs=20, rot=rot)
            self.cyl("void_dark", rx, ry, rz + length + 0.004, r * 0.28, r * 0.28, 0.015, segs=12)
            self.cyl("twine_brown", rx, ry, rz + length * 0.5, r + 0.006, r + 0.006, 0.025, segs=20)
        else:
            rot = (math.pi * 0.5, 0, yaw)
            self.cyl("newsprint_paper", rx, ry, rz + r, r, r, length, segs=20, rot=rot)
            # Dark inner cardboard tube ends on both flat faces
            dx = -math.sin(yaw) * (length * 0.5 + 0.004)
            dy =  math.cos(yaw) * (length * 0.5 + 0.004)
            self.cyl("void_dark", rx + dx, ry + dy, rz + r, r * 0.28, r * 0.28, 0.015, segs=12, rot=rot)
            self.cyl("void_dark", rx - dx, ry - dy, rz + r, r * 0.28, r * 0.28, 0.015, segs=12, rot=rot)

    def ammonite_corbel(self, cx, cy, cz, normal='Y-'):
        """Subtle carved stone Ammonite spiral corbel bracket under eaves cornice (NO eyes!)."""
        pts = []
        for k in range(14):
            t = k / 13.0
            a = t * 2.1 * math.pi
            r = 0.015 + 0.048 * t
            if normal == 'Y-':
                pts.append((cx, cy - 0.02 - math.cos(a) * r, cz - 0.05 + math.sin(a) * r))
            else:
                pts.append((cx + 0.02 + math.cos(a) * r, cy, cz - 0.05 + math.sin(a) * r))
        self.tube("granite_carved", pts, radius=0.018, segs=6)

    # ------------------------------------------------------------------
    # Build Complete Island Daily Editorial & Rotary Printing House (2x2 Tiles)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(408)
        Z0 = 0.34

        # === A. 2x2 WEATHERED GRANITE PLINTH WITH FRONT 4-STEP EDITORIAL STAIRS ===
        # Recessed front stairs centered under entrance at X in [-0.88, +0.06], Y in [-1.92, -1.40]
        self.box("granite_plinth",  0.00,  0.26, Z0 * 0.5, 3.84, 3.32, Z0, bevel=0.014)
        self.box("granite_plinth", -1.40, -1.66, Z0 * 0.5, 1.04, 0.52, Z0, bevel=0.014)
        self.box("granite_plinth",  0.99, -1.66, Z0 * 0.5, 1.86, 0.52, Z0, bevel=0.014)
        st_cx = -0.41
        for ist in range(4):
            sz_s = (ist + 1) * (Z0 / 4.0)
            sy_s = -1.87 + ist * 0.135
            self.box("granite_carved", st_cx, sy_s, sz_s * 0.5, 0.94, 0.15, sz_s, bevel=0.008)
        for sx_c in (-0.92, 0.10):
            self.box("granite_carved", sx_c, -1.66, Z0 * 0.5 + 0.06, 0.12, 0.56, Z0 + 0.12, bevel=0.010)

        # Perimeter ashlar blocks & coping curbstones
        for i in range(8):
            x_b = -1.68 + i * 0.48
            for y_edge in (-1.92, 1.92):
                if y_edge < 0 and -0.94 < x_b < 0.14:
                    continue
                self.box("granite_carved", x_b, y_edge, Z0 + 0.022 + rng.uniform(-0.004, 0.004), 0.44, 0.15, 0.066, bevel=0.010)
                self.box("granite_plinth", x_b, y_edge * 0.992, Z0 * 0.5, 0.45, 0.08, Z0 - 0.10, bevel=0.010)
        for j in range(7):
            y_b = -1.44 + j * 0.48
            for x_edge in (-1.92, 1.92):
                self.box("granite_carved", x_edge, y_b, Z0 + 0.022 + rng.uniform(-0.004, 0.004), 0.15, 0.44, 0.066, bevel=0.010)
                self.box("granite_plinth", x_edge * 0.992, y_b, Z0 * 0.5, 0.08, 0.45, Z0 - 0.10, bevel=0.010)

        # Sidewalk flagstone paving
        for ix in range(7):
            for iy in range(7):
                fx = -1.56 + ix * 0.52
                fy = -1.56 + iy * 0.52
                if -0.96 < fx < 0.16 and fy < -1.32:
                    continue
                self.box("granite_paving", fx, fy, Z0 + 0.012 + rng.uniform(-0.004, 0.004), 0.47, 0.47, 0.032, bevel=0.007)

        # === B. TWO-STORY AGED-BRICK & GRANITE EDITORIAL BUILDING ===
        # Main editorial block: X in [-1.52, +0.92] (center -0.30, width 2.44), Y in [-1.08, +1.52] (center +0.22, depth 2.60)
        # Leaves generous front-left sidewalk (-Y) for stairs/kiosk AND right flank (+X = 0.92..1.84) for loading ramp & rolls!
        bx, by = -0.30, 0.22
        bw_x, bd_y = 2.44, 2.60
        z_f2 = Z0 + 1.14   # 1.48 belt course
        z_corn = Z0 + 2.04 # 2.38 main roof cornice

        # Granite ground water-table plinth skirt + Floor 1 & Floor 2 aged brick body
        self.box("granite_carved", bx, by, Z0 + 0.12, bw_x + 0.08, bd_y + 0.08, 0.24, bevel=0.012)
        self.box("brick_aged", bx, by, Z0 + 1.08, bw_x, bd_y, 1.92, bevel=0.008)
        # Horizontal granite belt course dividing Ground & Second Story + Deep Projecting Top Cornice!
        self.box("granite_carved", bx, by, z_f2, bw_x + 0.14, bd_y + 0.14, 0.11, bevel=0.010)
        self.box("granite_carved", bx, by, z_corn - 0.04, bw_x + 0.14, bd_y + 0.14, 0.10, bevel=0.010)
        self.box("granite_carved", bx, by, z_corn + 0.06, bw_x + 0.28, bd_y + 0.28, 0.11, bevel=0.012)

        # Rusticated alternating granite corner quoins on all 4 corners + vertical masonry pilasters
        for cx_q in (bx - bw_x * 0.5, bx + bw_x * 0.5):
            for cy_q in (by - bd_y * 0.5, by + bd_y * 0.5):
                for iz in range(9):
                    qz = Z0 + 0.26 + iz * 0.22
                    long_x = (iz % 2 == 0)
                    self.box("granite_carved", cx_q + (-0.02 if cx_q < bx else 0.02),
                             cy_q + (-0.02 if cy_q < by else 0.02), qz,
                             0.20 if long_x else 0.13, 0.13 if long_x else 0.20, 0.18, bevel=0.009)
        # Carved Ammonite-Scroll Cornice Corbel Brackets along front (-Y) and right (+X) eaves (Breakout 03!)
        for kx in (-1.22, -0.78, 0.06, 0.48):
            self.ammonite_corbel(kx, by - bd_y * 0.5 - 0.02, z_corn - 0.04, normal='Y-')
        for ky in (-0.72, -0.10, 0.52, 1.14):
            self.ammonite_corbel(bx + bw_x * 0.5 + 0.02, ky, z_corn - 0.04, normal='X+')

        # --- Front -Y Ground-Floor Composition (Left: Wide Pressroom Window | Center: Portal | Right: Kiosk!) ---
        y_front = by - bd_y * 0.5  # -1.08
        # 1. Wide Segmental-Arched Rotary Pressroom Window (left of entrance)
        self.arched_window(-1.08, y_front, Z0 + 0.24, w=0.58, h=0.88, face='Y-')
        # 2. Central Arched Editorial Entrance Portal (aligned directly with front 4-step granite stairs!)
        dx_e = -0.41
        # Left & right carved granite portal jamb piers + molded lintel cap (hollow portal opening, NOT solid slab!)
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", dx_e + sgn * 0.32, y_front - 0.04, Z0 + 0.50, 0.13, 0.14, 1.00, bevel=0.010)
        self.box("granite_carved", dx_e, y_front - 0.045, Z0 + 1.03, 0.80, 0.16, 0.11, bevel=0.010)
        # Proud recessed dark-oak paneled double entrance doors with warm upper glazing & brass handles!
        self.box("wood_dark", dx_e, y_front - 0.015, Z0 + 0.42, 0.54, 0.06, 0.82, bevel=0.005)
        for sgn in (-1.0, 1.0):
            self.box("lantern_glow", dx_e + sgn * 0.13, y_front - 0.042, Z0 + 0.56, 0.16, 0.02, 0.28, bevel=0.0)
            self.box("bronze_aged",  dx_e + sgn * 0.13, y_front - 0.048, Z0 + 0.24, 0.18, 0.018, 0.24, bevel=0.004)
            self.sphere("brass_bright", dx_e + sgn * 0.042, y_front - 0.056, Z0 + 0.40, 0.022, segs=7, rings=5)
        self.box("void_dark", dx_e, y_front - 0.048, Z0 + 0.42, 0.018, 0.018, 0.80, bevel=0.0)
        # Warm glowing fanlight/transom bar directly above double doors
        self.box("lantern_glow", dx_e, y_front - 0.025, Z0 + 0.90, 0.52, 0.04, 0.14, bevel=0.0)
        for tx_m in (-0.17, 0.0, 0.17):
            self.box("iron_forged", dx_e + tx_m, y_front - 0.048, Z0 + 0.90, 0.020, 0.018, 0.14, bevel=0.002)
        # Carved Stone Ammonite Spiral Medallion centered on portal lintel (NO eyes!)
        am_pts = [(dx_e + math.cos(t * 2.4 * math.pi) * (0.018 + 0.070 * t), y_front - 0.125 - 0.008 * t,
                   Z0 + 1.04 + math.sin(t * 2.4 * math.pi) * (0.018 + 0.070 * t)) for t in [k / 16.0 for k in range(17)]]
        self.tube("granite_carved", am_pts, radius=0.016, segs=6)
        self.wall_sconce(dx_e - 0.44, y_front - 0.01, Z0 + 0.72, normal_dir=(0, -1))
        self.wall_sconce(dx_e + 0.44, y_front - 0.01, Z0 + 0.72, normal_dir=(0, -1))

        # 3. BREAKOUT 02: GROUND-FLOOR NEWSPAPER KIOSK, STRIPED AWNING & TIED NEWSPAPER BUNDLES (front-right bay!)
        kx = 0.44
        kw = 0.86
        # Recessed dark-oak kiosk stall & glowing newsstand counter window
        self.box("wood_dark", kx, y_front - 0.04, Z0 + 0.48, kw, 0.16, 0.94, bevel=0.008)
        self.box("lantern_glow", kx, y_front - 0.09, Z0 + 0.58, kw - 0.14, 0.04, 0.42, bevel=0.0)
        self.box("wood_dark", kx, y_front - 0.18, Z0 + 0.34, kw + 0.06, 0.24, 0.07, bevel=0.008)  # counter shelf
        # Brass 'ISLAND DAILY' Signboard above the kiosk awning!
        self.box("bronze_aged", kx, y_front - 0.08, Z0 + 1.04, kw + 0.08, 0.07, 0.18, bevel=0.008)
        self.box("brass_aged",  kx, y_front - 0.11, Z0 + 1.04, kw + 0.02, 0.03, 0.13, bevel=0.004)
        for il in range(7):
            self.box("brass_bright", kx - 0.30 + il * 0.10, y_front - 0.125, Z0 + 1.04, 0.048, 0.016, 0.062, bevel=0.002)
        # Iconic Burgundy-and-Cream Striped Canvas Awning sloping forward over the kiosk!
        n_stripes = 7
        sw_st = (kw + 0.06) / n_stripes
        for i_s in range(n_stripes):
            mk_s = "awning_burgundy" if i_s % 2 == 0 else "awning_cream"
            sx_s = (kx - (kw + 0.06) * 0.5) + (i_s + 0.5) * sw_st
            self.box(mk_s, sx_s, y_front - 0.26, Z0 + 0.86, sw_st - 0.002, 0.44, 0.045, rot=(0.44, 0, 0), bevel=0.004)
            # Scalloped front valance drop flap!
            self.box(mk_s, sx_s, y_front - 0.46, Z0 + 0.72, sw_st - 0.002, 0.032, 0.11, bevel=0.004)
        # Forged-iron awning support brackets
        for sgn in (-1.0, 1.0):
            self.strut("iron_forged", (kx + sgn * 0.42, y_front - 0.04, Z0 + 0.56),
                       (kx + sgn * 0.42, y_front - 0.44, Z0 + 0.76), radius=0.013, segs=5)
        # Stacked Twine-Tied Fresh Newspaper Bundles on Kiosk Counter & Sidewalk!
        self.newspaper_bundle(kx - 0.20, y_front - 0.21, Z0 + 0.37, yaw=0.06, stack_n=2)
        self.newspaper_bundle(kx + 0.18, y_front - 0.21, Z0 + 0.37, yaw=-0.10, stack_n=2)
        self.newspaper_bundle(0.06,  y_front - 0.32, Z0 + 0.02, yaw=0.14, stack_n=3)
        self.newspaper_bundle(-1.05, y_front - 0.36, Z0 + 0.02, yaw=-0.18, stack_n=2)
        # Illuminated Brass Front-Page Showcase Display Board facing front-right corner!
        sh_x, sh_y = 0.98, y_front - 0.30
        sh_yaw = 0.42  # faces toward (+X, -Y) hero camera!
        cs, ss = math.cos(sh_yaw), math.sin(sh_yaw)
        self.box("granite_carved", sh_x, sh_y, Z0 + 0.06, 0.36, 0.16, 0.12, rot=(0, 0, sh_yaw), bevel=0.008)
        self.box("bronze_aged",    sh_x, sh_y, Z0 + 0.38, 0.34, 0.09, 0.54, rot=(0, 0, sh_yaw), bevel=0.008)
        self.box("clock_glow",     sh_x + ss * 0.048, sh_y - cs * 0.048, Z0 + 0.40, 0.26, 0.025, 0.38, rot=(0, 0, sh_yaw), bevel=0.003)
        self.box("newsprint_paper", sh_x + ss * 0.062, sh_y - cs * 0.062, Z0 + 0.40, 0.20, 0.012, 0.30, rot=(0, 0, sh_yaw), bevel=0.001)
        self.box("verdigris_copper", sh_x + ss * 0.03, sh_y - cs * 0.03, Z0 + 0.67, 0.40, 0.18, 0.055, rot=(0.18, 0, sh_yaw), bevel=0.006)

        # --- Second-Story Glowing Editorial Windows (Front -Y, Right +X, Left -X, Back +Y) ---
        for wx2 in (-1.14, -0.68, 0.14, 0.58):
            self.arched_window(wx2, y_front, z_f2 + 0.14, w=0.34, h=0.62, face='Y-')
        for wy2 in (-0.64, 0.18, 0.98):
            self.arched_window(bx + bw_x * 0.5, wy2, z_f2 + 0.14, w=0.38, h=0.64, face='X+')
            self.arched_window(bx - bw_x * 0.5, wy2, z_f2 + 0.14, w=0.38, h=0.64, face='X-')
        for wx2 in (-0.98, -0.30, 0.38):
            self.arched_window(wx2, by + bd_y * 0.5, z_f2 + 0.14, w=0.38, h=0.64, face='Y+')
        # Ground-floor wide pressroom window on front-right (+X) & left (-X)
        self.arched_window(bx + bw_x * 0.5, -0.58, Z0 + 0.24, w=0.56, h=0.86, face='X+')
        self.arched_window(bx - bw_x * 0.5, -0.45, Z0 + 0.24, w=0.52, h=0.84, face='X-')
        self.arched_window(bx - bw_x * 0.5,  0.65, Z0 + 0.24, w=0.52, h=0.84, face='X-')

        # === C. BREAKOUT 01: MANSARD VERDIGRIS ROOF, DORMERS, ROOF CRESTING & CLOCK TOWER! ===
        z_mbot = z_corn + 0.10  # 2.48
        z_mtop = z_corn + 0.84  # 3.22
        self.mansard_frustum("verdigris_copper", bx, by, z_mbot, z_mtop, bw_x + 0.18, bd_y + 0.18, bw_x - 0.58, bd_y - 0.58)
        self.box("zinc_roof", bx, by, z_mtop + 0.015, bw_x - 0.60, bd_y - 0.60, 0.04, bevel=0.005)
        # Raised bronze corner hip ribs on mansard roof
        for sx_h in (-1.0, 1.0):
            for sy_h in (-1.0, 1.0):
                self.strut("bronze_aged",
                           (bx + sx_h * (bw_x * 0.5 + 0.08), by + sy_h * (bd_y * 0.5 + 0.08), z_mbot),
                           (bx + sx_h * (bw_x * 0.5 - 0.29), by + sy_h * (bd_y * 0.5 - 0.29), z_mtop),
                           radius=0.028, segs=6)
        # Decorative Forged-Iron Beaux-Arts Roof Cresting Railing ringing the upper mansard deck!
        cr_hx, cr_hy = bw_x * 0.5 - 0.30, bd_y * 0.5 - 0.30
        cr_c = [(bx - cr_hx, by - cr_hy), (bx + cr_hx, by - cr_hy),
                (bx + cr_hx, by + cr_hy), (bx - cr_hx, by + cr_hy)]
        for i in range(4):
            p0, p1 = cr_c[i], cr_c[(i + 1) % 4]
            self.strut("iron_forged", (p0[0], p0[1], z_mtop + 0.24), (p1[0], p1[1], z_mtop + 0.24), radius=0.014, segs=6)
            self.strut("iron_forged", (p0[0], p0[1], z_mtop + 0.06), (p1[0], p1[1], z_mtop + 0.06), radius=0.012, segs=5)
            for k in range(9):
                t = k / 8.0
                px = p0[0] + (p1[0] - p0[0]) * t
                py = p0[1] + (p1[1] - p0[1]) * t
                self.cyl("iron_forged", px, py, z_mtop + 0.14, 0.009, 0.007, 0.28, segs=5)
                if k % 2 == 0:
                    self.sphere("brass_aged", px, py, z_mtop + 0.29, 0.020, segs=6, rings=5)

        # Glowing Verdigris Mansard Dormer Windows around the roof slopes!
        self.dormer(-1.08, by - bd_y * 0.5 + 0.16, z_mbot + 0.04, face='Y-')
        self.dormer( 0.46, by - bd_y * 0.5 + 0.16, z_mbot + 0.04, face='Y-')
        self.dormer(bx + bw_x * 0.5 - 0.16, -0.52, z_mbot + 0.04, face='X+')
        self.dormer(bx + bw_x * 0.5 - 0.16,  0.76, z_mbot + 0.04, face='X+')
        self.dormer(bx - bw_x * 0.5 + 0.16,  0.22, z_mbot + 0.04, face='X-')
        self.dormer(-0.30, by + bd_y * 0.5 - 0.16, z_mbot + 0.04, face='Y+')

        # Projecting Editorial Clock Tower rising proudly over the front entrance bay (Breakout 01!)
        cl_x, cl_y = -0.36, -0.78
        cl_w = 0.94
        z_clk_bot = z_corn + 0.06  # 2.44
        z_clk_top = z_corn + 0.96  # 3.34
        self.box("brick_aged", cl_x, cl_y, 0.5 * (z_clk_bot + z_clk_top), cl_w, cl_w, z_clk_top - z_clk_bot, bevel=0.010)
        # Rusticated granite tower corner pilasters & cornice crown
        for sx_t in (-1.0, 1.0):
            for sy_t in (-1.0, 1.0):
                self.box("granite_carved", cl_x + sx_t * (cl_w * 0.5), cl_y + sy_t * (cl_w * 0.5),
                         0.5 * (z_clk_bot + z_clk_top), 0.16, 0.16, z_clk_top - z_clk_bot, bevel=0.010)
        self.box("granite_carved", cl_x, cl_y, z_clk_top + 0.05, cl_w + 0.18, cl_w + 0.18, 0.12, bevel=0.012)
        # Flared Concave Beaux-Arts Square Verdigris Copper Dome + Gleaming Brass Spire Finial!
        self.bell_tower_roof("verdigris_copper", cl_x, cl_y, z_clk_top + 0.11, z_clk_top + 0.96, cl_w + 0.16, levels=8)
        self.cyl("brass_aged",   cl_x, cl_y, z_clk_top + 1.02, 0.09, 0.05, 0.14, segs=12)
        self.sphere("brass_bright", cl_x, cl_y, z_clk_top + 1.12, 0.068, segs=10, rings=7)
        self.cyl("brass_bright", cl_x, cl_y, z_clk_top + 1.28, 0.022, 0.005, 0.28, segs=8)

        # LARGE ILLUMINATED AMBER-CREAM EDITORIAL STREET CLOCK on front (-Y) face of Clock Tower!
        ck_r = 0.35
        ck_y = cl_y - cl_w * 0.5 - 0.03
        ck_z = 0.5 * (z_clk_bot + z_clk_top) + 0.02
        self.cyl("bronze_aged", cl_x, ck_y - 0.01, ck_z, ck_r + 0.06, ck_r + 0.04, 0.11, segs=24, rot=(math.pi * 0.5, 0, 0))
        ck_bezel = [(cl_x + math.cos(2 * math.pi * k / 24) * (ck_r + 0.025), ck_y - 0.065,
                     ck_z + math.sin(2 * math.pi * k / 24) * (ck_r + 0.025)) for k in range(24)]
        self.tube("brass_bright", ck_bezel, radius=0.030, segs=8, closed=True)
        self.cyl("clock_glow", cl_x, ck_y - 0.058, ck_z, ck_r - 0.01, ck_r - 0.01, 0.02, segs=24, rot=(math.pi * 0.5, 0, 0))
        # 12 Crisp Dark Clock Hour Tick Marks + Hour & Minute Hands (pointing ~10:10 iconic editorial pose!)
        for k in range(12):
            a = 2 * math.pi * k / 12.0
            r0 = ck_r * (0.70 if k % 3 == 0 else 0.80)
            r1 = ck_r * 0.92
            self.strut("iron_forged",
                       (cl_x + math.cos(a) * r0, ck_y - 0.072, ck_z + math.sin(a) * r0),
                       (cl_x + math.cos(a) * r1, ck_y - 0.072, ck_z + math.sin(a) * r1),
                       radius=0.011 if k % 3 == 0 else 0.007, segs=5)
        # Note: live animated 3D editorial clock hands are mounted dynamically in Babylon.js!
        self.sphere("brass_bright", cl_x, ck_y - 0.084, ck_z, 0.036, segs=8, rings=6)

        # Tall Brick & Granite Editorial Chimney with Twin Terracotta Pots on Rear-Right Roof!
        ch_x, ch_y = 0.62, 0.56
        self.box("brick_aged", ch_x, ch_y, z_mbot + 0.62, 0.36, 0.54, 1.32, bevel=0.010)
        self.box("granite_carved", ch_x, ch_y, z_mbot + 1.30, 0.44, 0.62, 0.10, bevel=0.010)
        for dy_p in (-0.13, 0.13):
            self.cyl("terracotta", ch_x, ch_y + dy_p, z_mbot + 1.44, 0.072, 0.056, 0.22, segs=10)

        # === D. BREAKOUT 03: PRINTING HOUSE LOADING RAMP, GIANT NEWSPRINT ROLLS & VENT DUCT (+X Flank!) ===
        z_dock = Z0 + 0.38  # 0.72 elevated freight dock deck
        # Elevated Granite Loading Dock Platform (X in [0.92, 1.78], Y in [0.16, 1.56])
        self.box("granite_plinth", 1.35, 0.86, Z0 + 0.19, 0.86, 1.40, 0.38, bevel=0.012)
        self.box("granite_carved", 1.35, 0.86, z_dock - 0.03, 0.90, 1.44, 0.07, bevel=0.010)
        # 4 Stone Loading Ramp Steps descending forward (-Y) from Y = +0.16 down to Y = -0.32
        for ist in range(4):
            sz_s = (4 - ist) * (0.38 / 4.0)
            sy_s = 0.10 - ist * 0.12
            self.box("granite_carved", 1.32, sy_s, Z0 + sz_s * 0.5, 0.74, 0.13, sz_s, bevel=0.007)
        # Forged-Iron Industrial Loading Dock Railings along outer +X = 1.75 & stair side!
        rh = 0.44
        for ry in (0.18, 0.64, 1.10, 1.54):
            self.cyl("iron_forged", 1.75, ry, z_dock + rh * 0.5, 0.018, 0.018, rh, segs=6)
        for zr in (z_dock + rh, z_dock + rh * 0.50):
            self.strut("iron_forged", (1.75, 0.18, zr), (1.75, 1.54, zr), radius=0.014, segs=6)
            self.strut("iron_forged", (1.75, 0.18, zr), (1.75, -0.30, zr - 0.38), radius=0.014, segs=6)
        self.cyl("iron_forged", 1.75, -0.30, Z0 + rh * 0.5, 0.018, 0.018, rh, segs=6)
        # Freight Rear Loading Double Door on +X wall opening onto the dock!
        self.box("granite_carved", 0.94, 0.72, z_dock + 0.44, 0.10, 0.72, 0.88, bevel=0.008)
        self.box("wood_dark",      0.95, 0.72, z_dock + 0.42, 0.05, 0.58, 0.80, bevel=0.004)
        self.wall_sconce(0.94, 0.30, z_dock + 0.72, normal_dir=(1, 0))

        # THREE GIANT CYLINDRICAL CREAM NEWSPRINT PAPER ROLLS on Wooden Pallets (Breakout 03!)
        self.box("wood_crate", 1.38, 1.14, z_dock + 0.03, 0.64, 0.66, 0.06, bevel=0.005)
        self.newsprint_roll(1.26, 1.18, z_dock + 0.06, axis='Y', r=0.19, length=0.52, yaw=0.14)
        self.newsprint_roll(1.52, 0.80, z_dock + 0.06, axis='Z', r=0.18, length=0.46, yaw=0.0)
        self.newsprint_roll(1.48, 1.32, z_dock + 0.06, axis='Z', r=0.17, length=0.42, yaw=0.0)
        # Wooden Printing-Ink Crates stacked at foot of loading steps & on dock!
        self.box("wood_crate", 1.24, -0.62, Z0 + 0.16, 0.32, 0.30, 0.28, rot=(0, 0, 0.22), bevel=0.008)
        self.box("wood_crate", 1.24, -0.62, Z0 + 0.40, 0.24, 0.24, 0.20, rot=(0, 0, -0.15), bevel=0.007)
        # Forged-Iron 2-Wheel Hand-Truck Dolly resting near freight door!
        self.strut("iron_forged", (1.10, 0.34, z_dock + 0.06), (1.04, 0.34, z_dock + 0.66), radius=0.014, segs=5)
        self.strut("iron_forged", (1.10, 0.54, z_dock + 0.06), (1.04, 0.54, z_dock + 0.66), radius=0.014, segs=5)
        self.box("iron_forged", 1.16, 0.44, z_dock + 0.04, 0.16, 0.22, 0.02, bevel=0.003)
        for wy_w in (0.30, 0.58):
            self.cyl("iron_forged", 1.07, wy_w, z_dock + 0.08, 0.075, 0.075, 0.03, segs=12, rot=(math.pi * 0.5, 0, 0))
        # Curved Riveted Iron Rotary-Press Exhaust Ventilation Duct Pipe along +X Wall!
        duct_pts = [(0.92, 0.22, z_dock + 0.58), (1.10, 0.22, z_dock + 0.62), (1.14, 0.22, z_dock + 0.78),
                    (1.14, 0.22, z_corn - 0.12), (1.02, 0.22, z_corn + 0.02)]
        self.tube("duct_iron", duct_pts, radius=0.072, segs=12)
        for dz_b in (z_dock + 0.96, z_dock + 1.34):
            self.cyl("iron_forged", 1.14, 0.22, dz_b, 0.086, 0.086, 0.035, segs=12)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("NewsOfficeMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("NewsOffice", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED 3D WEATHERING & COASTAL FOLIAGE (BVHTree Ivy, Cracks, Moss & Ferns!) ===
        Z0 = 0.34
        dec = WeatheringDecorator(obj, mats)
        for pts_v, nh, sc_v, sd_v in (
            # Creeping green coastal ivy spilling down front-right plinth corner & climbing left editorial masonry
            ([( 0.56, -1.92, 0.36), ( 0.92, -1.93, 0.22), ( 1.38, -1.91, 0.09)], ( 0, -1, 0.20), 1.02, 801),
            ([(-1.53, -1.06, 0.38), (-1.54, -0.84, 0.88), (-1.53, -0.58, 1.38)], (-1,  0, 0.15), 1.00, 802),
            ([(-1.72, -1.92, 0.36), (-1.42, -1.93, 0.20), (-1.12, -1.91, 0.08)], ( 0, -1, 0.20), 0.96, 803),
            ([( 1.92, -1.32, 0.36), ( 1.93, -0.96, 0.20), ( 1.92, -0.62, 0.09)], ( 1,  0, 0.20), 0.95, 804),
            ([( 0.93,  1.42, 0.74), ( 0.94,  1.50, 1.24), ( 0.93,  1.48, 1.78)], ( 1,  0, 0.15), 0.92, 805),
        ):
            dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.52, -1.92, 0.26), (-1.14, -1.92, 0.08), ( 0, -1, 0), 0.014, 821),
            (( 1.92, -1.52, 0.26), ( 1.92, -1.10, 0.08), ( 1,  0, 0), 0.014, 822),
            ((-1.92,  0.34, 0.26), (-1.92,  0.78, 0.08), (-1,  0, 0), 0.014, 823),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

        for mp_pt, mr, mnh, msd in (
            ((-1.72, -1.68, Z0 + 0.02), 0.16, (0, 0, 1), 831),
            (( 1.72, -1.70, Z0 + 0.02), 0.16, (0, 0, 1), 832),
            ((-1.72,  1.70, Z0 + 0.02), 0.15, (0, 0, 1), 833),
            (( 1.72,  1.72, Z0 + 0.02), 0.14, (0, 0, 1), 834),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

        for fx_f, fy_f, fsc, fsd in (
            (-1.74, -1.66, 0.86, 841),
            ( 1.74, -1.70, 0.86, 842),
            (-1.74,  1.68, 0.88, 843),
        ):
            dec.fern_tuft(fx_f, fy_f, cz=Z0, scale=fsc, seed=fsd)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, Single-Mesh news-office.babylon Export & Renders
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    nb = NewsOfficeBuilder(mats)
    nb.build_all()
    obj = nb.to_object(mats)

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
    it = bpy.data.images.new("Nws2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Nws512AO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    pa = sw(alb, "news-office-albedo.webp",   90, half=False)
    pn = sw(nrm, "news-office-normal.webp",   92, half=False)
    ps = sw(spc, "news-office-spec.webp",     86, half=True)
    pe = sw(emi, "news-office-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("NewsOffice_Baked_2K_PBR")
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

    # Export single-mesh news-office.babylon!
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
            "name": "news_office_baked_hero", "id": "news_office_baked_hero", "uniqueId": 7801,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("news-office-albedo.webp"),
            "bumpTexture": ts("news-office-normal.webp", 0.90),
            "specularTexture": ts("news-office-spec.webp"),
            "emissiveTexture": ts("news-office-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "news_office_hero_baked", "id": "news_office_hero_baked", "uniqueId": 7802, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "news_office_baked_hero", "materialUniqueId": 7801,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "news-office.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    # Studio Lighting & Beauty Renders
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
    cd.ortho_scale = 6.6
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 2.08))
    cp = ic + Vector((5.5, -6.5, 4.4)).normalized() * 14.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-newsOffice.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((5.6, -6.4, 4.6))
    co.rotation_euler = (Vector((0.0, 0.0, 2.05)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "newsOffice_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((2.6, -3.9, 2.15))
    co.rotation_euler = (Vector((0.35, -0.70, 1.35)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "newsOffice_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "newsOffice.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[NEWS OFFICE v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
