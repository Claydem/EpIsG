"""Hero Sector IV Building 7/8: 'Пресс-центр' (pressCenter -> press-center.babylon, 2x2 tiles, v2 — Pure Neon AAA 2K PBR)
Coastal Press Briefing & Wireless Dispatch Pavilion — Exact 1:1 Match to assets/concepts/pressCenter-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Civic Noir + subtle maritime-Lovecraftian craft:
- A. Weathered 2x2 granite ashlar plinth (X, Y in [-1.92, +1.92], Z=0..0.34) with flagstone briefing plaza & wide
     recessed front-right granite entrance stairs
- B. Aged coastal brick & rusticated granite-quoin Press Hall (rear-left massing) with tall honey-amber arched
     windows, granite cornice entablature, standing-seam oxidized verdigris-copper hip roof & bronze seam battens
- C. Breakout 01: Colonnaded Classical Press Portico (4 fluted granite columns on stepped stylobate, brass frieze
     plaque, arched dark-oak double doors with flanking amber sconces, triangular granite pediment with carved
     stone Nautilus/Ammonite Spiral & curling sea-wave tympanum relief — NO eyes!)
- D. Breakout 02: Rooftop Open-Truss Steel Lattice Radio-Telegraph Mast rising from the hip ridge with X-bracing,
     4 tensioned copper guy-wires anchored to white ribbed porcelain roof insulators, twin brass dipole whips &
     glowing amber-glass brass radio beacon pinnacle
- E. Breakout 03: Briefing Plaza Props — carved granite outdoor Briefing Lectern with twin vintage 1920s brass
     broadcast microphones, Illuminated Granite-Framed Official Dispatch Bulletin Board, Antique Wooden-Tripod
     Press Camera with brass lens, Brass Stanchions with draped burgundy velvet ropes & Twin Forged Street Lamps
- F. Unified BVHTree 3D Weathering: creeping green coastal ivy vines, stone cracks, moss pads & fern tufts
- 2K Cycles procedural PBR bake (press-center-{albedo,normal,spec,emissive}.webp) -> 1 draw call press-center.babylon + icon-pressCenter.png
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

    # Weathered coastal granite plinth, paving & carved classical stonework
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.118, 0.114, 0.098), (0.248, 0.238, 0.206), (0.372, 0.356, 0.312), True,  0.86, 0.54),
        ("granite_paving", (0.114, 0.110, 0.096), (0.236, 0.226, 0.198), (0.358, 0.342, 0.302), False, 0.84, 0.44),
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

    # Oxidized Verdigris Copper Hip Roof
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

    # Dark Mahogany / Varnished Oak (Doors, Camera Body, Bulletin Frame) & Burgundy Velvet Rope
    for wname, c0, c1, rough in (
        ("wood_dark",       (0.068, 0.038, 0.022), (0.168, 0.098, 0.054), 0.64),
        ("velvet_burgundy", (0.145, 0.018, 0.024), (0.315, 0.038, 0.048), 0.88),
        ("paper_parchment", (0.580, 0.535, 0.435), (0.760, 0.715, 0.605), 0.82),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        nw = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.20)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.24, dist=0.009)

    # Metals (Forged Iron, Steel Mast, Aged Bronze, Tarnished Brass, Bright Brass, Copper Wire)
    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.036, 0.040, 0.046), (0.108, 0.114, 0.124), 0.84, 0.48, 0.34),
        ("steel_mast",   (0.105, 0.118, 0.128), (0.235, 0.258, 0.275), 0.82, 0.40, 0.26),
        ("bronze_aged",  (0.146, 0.096, 0.048), (0.342, 0.232, 0.120), 0.84, 0.34, 0.28),
        ("brass_aged",   (0.248, 0.180, 0.068), (0.542, 0.408, 0.168), 0.88, 0.26, 0.20),
        ("brass_bright", (0.390, 0.295, 0.118), (0.775, 0.608, 0.270), 0.90, 0.20, 0.14),
        ("copper_wire",  (0.255, 0.122, 0.055), (0.525, 0.265, 0.122), 0.88, 0.28, 0.20),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Glazed Porcelain Insulators
    m, nt, nodes, links, bsdf, tc = make_base("ceramic_white")
    bsdf.inputs['Base Color'].default_value = (0.80, 0.78, 0.74, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16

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

    # Warm Honey-Amber Windows, Street Lamps, Radio Beacon & Lit Dispatch Board
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.64, 0.20, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.58, 0.16, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    m, nt, nodes, links, bsdf, tc = make_base("board_glow")
    bsdf.inputs['Base Color'].default_value = (0.94, 0.78, 0.46, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.76, 0.36, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 1.8

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Coastal Press Pavilion Builder
# ---------------------------------------------------------------------------
class PressBuilder:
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

    def tube(self, mk, pts, radius=0.025, segs=10, closed=False, smooth=True):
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

    def hip_roof_prism(self, mk, cx, cy, z_bot, z_top, bw, bl, ridge_len):
        """Clean 4-sided pitched hip roof frustum with ridge along Y axis."""
        b2 = bmesh.new()
        hw, hl = bw * 0.5, bl * 0.5
        hr = ridge_len * 0.5
        v0 = b2.verts.new((cx - hw, cy - hl, z_bot))
        v1 = b2.verts.new((cx + hw, cy - hl, z_bot))
        v2 = b2.verts.new((cx + hw, cy + hl, z_bot))
        v3 = b2.verts.new((cx - hw, cy + hl, z_bot))
        r0 = b2.verts.new((cx, cy - hr, z_top))
        r1 = b2.verts.new((cx, cy + hr, z_top))
        b2.faces.new((v0, v1, r0))
        b2.faces.new((v1, v2, r1, r0))
        b2.faces.new((v2, v3, r1))
        b2.faces.new((v3, v0, r0, r1))
        b2.faces.new((v3, v2, v1, v0))
        self._add(b2, mk, smooth=False)

    def prism_gable_x(self, mk, x0, x1, cy, z_bot, z_top, width_y):
        """Triangular pediment/gable prism extruding along X from x0 to x1."""
        b2 = bmesh.new()
        hy = width_y * 0.5
        a0 = b2.verts.new((x0, cy - hy, z_bot))
        a1 = b2.verts.new((x0, cy + hy, z_bot))
        a2 = b2.verts.new((x0, cy,      z_top))
        b0 = b2.verts.new((x1, cy - hy, z_bot))
        b1 = b2.verts.new((x1, cy + hy, z_bot))
        b2v = b2.verts.new((x1, cy,     z_top))
        b2.faces.new((a0, a2, a1))
        b2.faces.new((b0, b1, b2v))
        b2.faces.new((a0, b0, b2v, a2))
        b2.faces.new((a2, b2v, b1, a1))
        b2.faces.new((a0, a1, b1, b0))
        self._add(b2, mk, smooth=False)

    def fluted_column(self, cx, cy, z_bot, h=1.22):
        """Classical fluted granite column with square plinth, torus base, fluted shaft & Ionic capital."""
        self.box("granite_carved", cx, cy, z_bot + 0.055, 0.24, 0.24, 0.11, bevel=0.010)
        self.cyl("granite_carved", cx, cy, z_bot + 0.135, 0.108, 0.095, 0.06, segs=16)
        shaft_h = h - 0.28
        shaft_z = z_bot + 0.16 + shaft_h * 0.5
        self.cyl("granite_carved", cx, cy, shaft_z, 0.092, 0.080, shaft_h, segs=14, smooth=False)
        # Capital necking, echinus & square abacus
        z_cap = z_bot + h - 0.12
        self.cyl("granite_carved", cx, cy, z_cap + 0.02, 0.084, 0.112, 0.075, segs=16)
        self.box("granite_carved", cx, cy, z_cap + 0.085, 0.24, 0.24, 0.065, bevel=0.008)

    def arched_window(self, wx, wy, wz_bot, w=0.46, h=0.86, face='Y-'):
        arch_r = w * 0.5
        rect_h = h - arch_r
        z_spring = wz_bot + rect_h
        if face in ('Y-', 'Y+'):
            s = 1.0 if face == 'Y+' else -1.0
            self.box("granite_carved", wx, wy + s * 0.045, wz_bot - 0.04, w + 0.15, 0.15, 0.08, bevel=0.009)
            for dx in (-w * 0.5 - 0.042, w * 0.5 + 0.042):
                self.box("granite_carved", wx + dx, wy + s * 0.028, wz_bot + rect_h * 0.5, 0.085, 0.10, rect_h, bevel=0.008)
            for i in range(7):
                a = math.pi * (i + 0.5) / 7.0
                self.box("granite_carved", wx + math.cos(a) * (arch_r + 0.05), wy + s * 0.032,
                         z_spring + math.sin(a) * (arch_r + 0.05), 0.08, 0.10, 0.11,
                         rot=(0, math.pi * 0.5 - a, 0), bevel=0.007)
            self.box("lantern_glow", wx, wy + s * 0.006, wz_bot + rect_h * 0.5, w - 0.03, 0.035, rect_h, bevel=0.0)
            self.cyl("lantern_glow", wx, wy + s * 0.006, z_spring, arch_r - 0.015, arch_r - 0.015, 0.035,
                     segs=14, rot=(math.pi * 0.5, 0, 0), smooth=False)
            for dx in (-w * 0.16, w * 0.16):
                self.box("iron_forged", wx + dx, wy + s * 0.028, wz_bot + (h - 0.04) * 0.5, 0.022, 0.022, h - 0.05, bevel=0.003)
            for dz in (0.24, 0.48, rect_h):
                self.box("iron_forged", wx, wy + s * 0.028, wz_bot + dz, w - 0.02, 0.022, 0.022, bevel=0.003)
        else:
            s = 1.0 if face == 'X+' else -1.0
            self.box("granite_carved", wx + s * 0.045, wy, wz_bot - 0.04, 0.15, w + 0.15, 0.08, bevel=0.009)
            for dy in (-w * 0.5 - 0.042, w * 0.5 + 0.042):
                self.box("granite_carved", wx + s * 0.028, wy + dy, wz_bot + rect_h * 0.5, 0.10, 0.085, rect_h, bevel=0.008)
            for i in range(7):
                a = math.pi * (i + 0.5) / 7.0
                self.box("granite_carved", wx + s * 0.032, wy + math.cos(a) * (arch_r + 0.05),
                         z_spring + math.sin(a) * (arch_r + 0.05), 0.10, 0.08, 0.11,
                         rot=(a - math.pi * 0.5, 0, 0), bevel=0.007)
            self.box("lantern_glow", wx + s * 0.006, wy, wz_bot + rect_h * 0.5, 0.035, w - 0.03, rect_h, bevel=0.0)
            self.cyl("lantern_glow", wx + s * 0.006, wy, z_spring, arch_r - 0.015, arch_r - 0.015, 0.035,
                     segs=14, rot=(0, math.pi * 0.5, 0), smooth=False)
            for dy in (-w * 0.16, w * 0.16):
                self.box("iron_forged", wx + s * 0.028, wy + dy, wz_bot + (h - 0.04) * 0.5, 0.022, 0.022, h - 0.05, bevel=0.003)
            for dz in (0.24, 0.48, rect_h):
                self.box("iron_forged", wx + s * 0.028, wy, wz_bot + dz, 0.022, w - 0.02, 0.022, bevel=0.003)

    def wall_sconce(self, wx, wy, wz, normal_dir=(1, 0)):
        nx, ny = normal_dir
        self.box("iron_forged", wx, wy, wz, 0.075, 0.075, 0.13, bevel=0.008)
        lx, ly = wx + nx * 0.13, wy + ny * 0.13
        self.strut("iron_forged", (wx, wy, wz + 0.025), (lx, ly, wz + 0.025), radius=0.012, segs=6)
        self.cyl("verdigris_copper", lx, ly, wz + 0.052, 0.074, 0.018, 0.065, segs=6, smooth=False)
        self.cyl("lantern_glow", lx, ly, wz - 0.028, 0.042, 0.056, 0.105, segs=6, smooth=False)
        self.cyl("iron_forged", lx, ly, wz - 0.088, 0.020, 0.044, 0.030, segs=6, smooth=False)

    def street_lamp(self, lx, ly, z_base):
        """Tall forged-iron Victorian coastal street lamp with warm amber lantern."""
        self.cyl("iron_forged", lx, ly, z_base + 0.12, 0.095, 0.062, 0.24, segs=8, smooth=False)
        self.cyl("iron_forged", lx, ly, z_base + 0.58, 0.036, 0.024, 0.78, segs=10)
        self.cyl("brass_aged",  lx, ly, z_base + 0.96, 0.052, 0.042, 0.06, segs=8)
        self.cyl("lantern_glow", lx, ly, z_base + 1.11, 0.064, 0.088, 0.22, segs=6, smooth=False)
        self.cyl("verdigris_copper", lx, ly, z_base + 1.27, 0.128, 0.022, 0.11, segs=6, smooth=False)
        self.sphere("brass_bright", lx, ly, z_base + 1.35, 0.028, segs=7, rings=5)
        for k in range(6):
            a = k * math.pi / 3.0
            self.strut("iron_forged", (lx + math.cos(a) * 0.064, ly + math.sin(a) * 0.064, z_base + 1.00),
                       (lx + math.cos(a) * 0.088, ly + math.sin(a) * 0.088, z_base + 1.22), radius=0.008, segs=5)

    def porcelain_insulator(self, ix, iy, iz):
        """Ribbed white glazed ceramic roof insulator terminal."""
        self.cyl("iron_forged", ix, iy, iz + 0.04, 0.055, 0.045, 0.08, segs=10)
        for ir in range(3):
            self.cyl("ceramic_white", ix, iy, iz + 0.09 + ir * 0.048, 0.056 - ir * 0.006, 0.038 - ir * 0.004, 0.034, segs=12)
        self.sphere("brass_bright", ix, iy, iz + 0.23, 0.026, segs=8, rings=6)

    def stanchion_rope(self, p0, p1, z_base):
        """Twin brass velvet-rope stanchions connected by a catenary burgundy velvet rope."""
        for px, py in (p0, p1):
            self.cyl("brass_aged", px, py, z_base + 0.025, 0.085, 0.068, 0.05, segs=12)
            self.cyl("brass_bright", px, py, z_base + 0.24, 0.018, 0.016, 0.42, segs=8)
            self.sphere("brass_bright", px, py, z_base + 0.47, 0.034, segs=8, rings=6)
        pts = []
        for k in range(11):
            t = k / 10.0
            rx = p0[0] + (p1[0] - p0[0]) * t
            ry = p0[1] + (p1[1] - p0[1]) * t
            sag = math.sin(t * math.pi) * 0.13
            pts.append((rx, ry, z_base + 0.41 - sag))
        self.tube("velvet_burgundy", pts, radius=0.020, segs=7)

    # ------------------------------------------------------------------
    # Build Complete Coastal Press Briefing & Dispatch Pavilion (2x2 Tiles)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(407)
        Z0 = 0.34

        # === A. 2x2 WEATHERED GRANITE PLINTH WITH RECESSED FRONT-RIGHT APPROACH STAIRS ===
        # Wide 3-step entrance stair recessed into +X edge at Y in [-0.56, +0.56], X in [1.46, 1.92]
        self.box("granite_plinth", -0.23,  0.00, Z0 * 0.5, 3.38, 3.84, Z0, bevel=0.014)
        self.box("granite_plinth",  1.69, -1.24, Z0 * 0.5, 0.46, 1.36, Z0, bevel=0.014)
        self.box("granite_plinth",  1.69,  1.24, Z0 * 0.5, 0.46, 1.36, Z0, bevel=0.014)
        for ist in range(3):
            sz_s = (ist + 1) * (Z0 / 3.0)
            sx_s = 1.86 - ist * 0.15
            self.box("granite_carved", sx_s, 0.0, sz_s * 0.5, 0.17, 1.12, sz_s, bevel=0.008)
        for sy_c in (-0.62, 0.62):
            self.box("granite_carved", 1.69, sy_c, Z0 * 0.5 + 0.06, 0.50, 0.13, Z0 + 0.12, bevel=0.010)

        # Rusticated perimeter granite ashlar & coping stones around all 4 edges (skipping stair cutout!)
        for i in range(8):
            x_b = -1.68 + i * 0.48
            for y_edge in (-1.92, 1.92):
                self.box("granite_carved", x_b, y_edge, Z0 + 0.022 + rng.uniform(-0.005, 0.005), 0.44, 0.15, 0.066, bevel=0.010)
                self.box("granite_plinth", x_b, y_edge * 0.992, Z0 * 0.5, 0.45, 0.08, Z0 - 0.10, bevel=0.010)
        for j in range(7):
            y_b = -1.44 + j * 0.48
            for x_edge in (-1.92, 1.92):
                if x_edge > 0 and -0.62 < y_b < 0.62:
                    continue
                self.box("granite_carved", x_edge, y_b, Z0 + 0.022 + rng.uniform(-0.005, 0.005), 0.15, 0.44, 0.066, bevel=0.010)
                self.box("granite_plinth", x_edge * 0.992, y_b, Z0 * 0.5, 0.08, 0.45, Z0 - 0.10, bevel=0.010)

        # Flagstone plaza paving across terrace
        for ix in range(7):
            for iy in range(7):
                fx = -1.56 + ix * 0.52
                fy = -1.56 + iy * 0.52
                if fx > 1.38 and -0.64 < fy < 0.64:
                    continue
                self.box("granite_paving", fx, fy, Z0 + 0.012 + rng.uniform(-0.004, 0.004), 0.47, 0.47, 0.032, bevel=0.007)

        # === B. AGED BRICK & GRANITE PRESS PAVILION HALL (Rear-Left Massing) ===
        # Hall footprint: X in [-1.54, +0.26] (center -0.64, depth 1.80), Y in [-1.42, +1.42] (center 0.0, width 2.84)
        hx, hy = -0.64, 0.0
        hd_x, hw_y = 1.80, 2.84
        z_eave = Z0 + 1.50  # 1.84
        z_ridge = Z0 + 2.26 # 2.60

        self.box("granite_carved", hx, hy, Z0 + 0.13, hd_x + 0.10, hw_y + 0.10, 0.26, bevel=0.014)
        self.box("brick_aged", hx, hy, Z0 + 0.88, hd_x, hw_y, 1.30, bevel=0.008)
        # Rusticated granite corner quoins at all 4 pavilion corners
        for cx_q in (hx - hd_x * 0.5, hx + hd_x * 0.5):
            for cy_q in (hy - hw_y * 0.5, hy + hw_y * 0.5):
                for iz in range(6):
                    qz = Z0 + 0.30 + iz * 0.22
                    long_x = (iz % 2 == 0)
                    self.box("granite_carved", cx_q + (-0.02 if cx_q < hx else 0.02),
                             cy_q + (-0.02 if cy_q < hy else 0.02), qz,
                             0.22 if long_x else 0.14, 0.14 if long_x else 0.22, 0.19, bevel=0.010)
        # Classical Granite Entablature & Projecting Eaves Cornice wrapping all 4 walls
        self.box("granite_carved", hx, hy, z_eave - 0.08, hd_x + 0.12, hw_y + 0.12, 0.12, bevel=0.010)
        self.box("granite_carved", hx, hy, z_eave + 0.04, hd_x + 0.24, hw_y + 0.24, 0.11, bevel=0.012)

        # Tall Glowing Arched Windows on Side Flanks (-Y front-left, +Y rear-right, -X rear)
        self.arched_window(hx - 0.44, hy - hw_y * 0.5, Z0 + 0.42, w=0.46, h=0.90, face='Y-')
        self.arched_window(hx + 0.44, hy - hw_y * 0.5, Z0 + 0.42, w=0.46, h=0.90, face='Y-')
        self.arched_window(hx - 0.44, hy + hw_y * 0.5, Z0 + 0.42, w=0.46, h=0.90, face='Y+')
        self.arched_window(hx + 0.44, hy + hw_y * 0.5, Z0 + 0.42, w=0.46, h=0.90, face='Y+')
        for wy_b in (-0.84, 0.0, 0.84):
            self.arched_window(hx - hd_x * 0.5, wy_b, Z0 + 0.42, w=0.46, h=0.90, face='X-')

        # Standing-Seam Oxidized Verdigris-Copper 4-Sided Hip Roof + Bronze Hip Ridges & Seam Battens!
        self.hip_roof_prism("verdigris_copper", hx, hy, z_eave + 0.08, z_ridge, hd_x + 0.24, hw_y + 0.24, 1.12)
        # Raised bronze ridge beam + 4 hip edge battens
        self.box("bronze_aged", hx, hy, z_ridge + 0.025, 0.12, 1.18, 0.07, bevel=0.008)
        for sx_h in (-1.0, 1.0):
            for sy_h in (-1.0, 1.0):
                p_eave = (hx + sx_h * (hd_x * 0.5 + 0.11), hy + sy_h * (hw_y * 0.5 + 0.11), z_eave + 0.09)
                p_top  = (hx, hy + sy_h * 0.56, z_ridge + 0.02)
                self.strut("bronze_aged", p_eave, p_top, radius=0.032, segs=6)
        # Subtle standing-seam copper ribs running down front-left (-Y) & main slopes
        for ib in range(5):
            yb = -0.52 + ib * 0.26
            for sx_h in (-1.0, 1.0):
                self.strut("bronze_aged", (hx + sx_h * (hd_x * 0.5 + 0.08), yb, z_eave + 0.11),
                           (hx + sx_h * 0.04, yb, z_ridge + 0.01), radius=0.014, segs=5)
        for ib in range(3):
            xb = hx - 0.36 + ib * 0.36
            for sy_h in (-1.0, 1.0):
                self.strut("bronze_aged", (xb, hy + sy_h * (hw_y * 0.5 + 0.08), z_eave + 0.11),
                           (hx + (xb - hx) * 0.12, hy + sy_h * 0.56, z_ridge + 0.01), radius=0.014, segs=5)

        # === C. BREAKOUT 01: COLONNADED CLASSICAL PRESS PORTICO & NAUTILUS PEDIMENT (+X Facade!) ===
        # Stepped granite portico stylobate & 3 front steps descending into briefing plaza!
        z_port = Z0 + 0.20  # 0.54
        self.box("granite_carved", 0.54, 0.0, Z0 + 0.10, 0.62, 2.28, 0.20, bevel=0.012)
        for ist in range(3):
            self.box("granite_carved", 0.88 + ist * 0.11, 0.0, Z0 + (3 - ist) * 0.033, 0.12, 1.56 + ist * 0.10, (3 - ist) * 0.066, bevel=0.007)

        # 4 Fluted Classical Granite Columns along X = +0.72!
        for col_y in (-0.94, -0.34, 0.34, 0.94):
            self.fluted_column(0.72, col_y, z_port, h=1.22)

        # Portico Entablature Architrave, Brass 'PRESS' Frieze Plaque & Projecting Triangular Pediment!
        self.box("granite_carved", 0.54, 0.0, z_eave - 0.04, 0.66, 2.30, 0.22, bevel=0.012)
        # Tarnished-brass relief plaque centered on the frieze ('PRESS' bar details!)
        self.box("brass_aged", 0.885, 0.0, z_eave - 0.04, 0.036, 0.84, 0.135, bevel=0.006)
        self.box("bronze_aged", 0.895, 0.0, z_eave - 0.04, 0.018, 0.78, 0.095, bevel=0.004)
        for il_p in range(5):
            ly_p = -0.28 + il_p * 0.14
            self.box("brass_bright", 0.908, ly_p, z_eave - 0.04, 0.018, 0.075, 0.068, bevel=0.003)

        # Triangular Classical Pediment & Intersecting Verdigris Gable Roof
        ped_z0 = z_eave + 0.08
        ped_z1 = z_eave + 0.62
        self.prism_gable_x("granite_carved", 0.22, 0.86, 0.0, ped_z0, ped_z1, 2.34)
        self.prism_gable_x("verdigris_copper", -0.36, 0.78, 0.0, ped_z0 + 0.03, ped_z1 + 0.05, 2.26)
        # Recessed tympanum face + Crisp Moulded Granite Pediment Rake Cornices
        self.box("granite_carved", 0.87, 0.0, ped_z0, 0.14, 2.48, 0.08, bevel=0.010)
        ped_dy = 1.24
        ped_dz = ped_z1 - ped_z0 + 0.04
        ped_sl = math.hypot(ped_dy, ped_dz)
        ped_ang = math.atan2(ped_dz, ped_dy)
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", 0.86, sgn * ped_dy * 0.5, ped_z0 + ped_dz * 0.5 + 0.02,
                     0.18, ped_sl + 0.08, 0.10, rot=(-sgn * ped_ang, 0, 0), bevel=0.010)
        # Breakout 01: Sculpted Stone Nautilus/Ammonite Spiral & Curling Wave Scroll in Pediment Tympanum (NO eyes!)
        naut_pts = []
        for k in range(24):
            t = k / 23.0
            a = t * 2.55 * math.pi + 0.3
            r = 0.025 + 0.145 * t
            naut_pts.append((0.88 + 0.016 * t, math.cos(a) * r, ped_z0 + 0.24 + math.sin(a) * r))
        self.tube("granite_carved", naut_pts, radius=lambda u: 0.014 + 0.024 * u, segs=7)
        for sgn in (-1.0, 1.0):
            scroll = [(0.875, sgn * (0.20 + 0.095 * k),
                       ped_z0 + 0.16 + math.sin(k * 1.15) * 0.055 * (1.0 - 0.10 * k)) for k in range(7)]
            self.tube("granite_carved", scroll, radius=lambda u: 0.022 * (1.0 - 0.35 * u), segs=6)

        # Recessed Portico Entry Doorway (dark varnished oak double doors + arched transom + flanking windows & sconces)
        dx_p = hx + hd_x * 0.5  # +0.26
        self.box("granite_carved", dx_p + 0.03, 0.0, z_port + 0.52, 0.12, 0.84, 1.04, bevel=0.010)
        self.box("wood_dark", dx_p + 0.01, 0.0, z_port + 0.48, 0.06, 0.64, 0.94, bevel=0.005)
        self.box("void_dark", dx_p + 0.045, 0.0, z_port + 0.48, 0.016, 0.018, 0.92, bevel=0.0)
        for sgn in (-1.0, 1.0):
            self.sphere("brass_bright", dx_p + 0.058, sgn * 0.065, z_port + 0.44, 0.024, segs=7, rings=5)
        self.box("lantern_glow", dx_p + 0.02, 0.0, z_port + 1.05, 0.04, 0.64, 0.18, bevel=0.0)
        self.wall_sconce(dx_p + 0.02, -0.56, z_port + 0.72, normal_dir=(1, 0))
        self.wall_sconce(dx_p + 0.02,  0.56, z_port + 0.72, normal_dir=(1, 0))
        # Flanking narrow glowing lobby windows beside portico columns
        self.arched_window(dx_p, -1.06, Z0 + 0.48, w=0.34, h=0.78, face='X+')
        self.arched_window(dx_p,  1.06, Z0 + 0.48, w=0.34, h=0.78, face='X+')

        # === D. BREAKOUT 02: ROOFTOP OPEN-TRUSS RADIO-TELEGRAPH MAST, INSULATORS & GLOWING BEACON! ===
        mx, my = hx, 0.0
        mz_bot = z_ridge - 0.14  # 2.46 anchored cleanly into hip ridge
        mz_top = 3.74
        w_bot, w_top = 0.26, 0.095
        # Steel roof mounting base pad
        self.box("iron_forged", mx, my, z_ridge + 0.04, 0.60, 0.60, 0.10, bevel=0.010)
        # 4 Tapered Steel Lattice Legs + 5 Cross-Braced X-Truss Tiers
        for ci in range(4):
            sx_l = -1.0 if ci in (0, 3) else 1.0
            sy_l = -1.0 if ci in (0, 1) else 1.0
            self.strut("steel_mast", (mx + sx_l * w_bot, my + sy_l * w_bot, mz_bot),
                       (mx + sx_l * w_top, my + sy_l * w_top, mz_top), radius=0.022, segs=6)
        n_tiers = 5
        for it in range(n_tiers):
            t0, t1 = it / float(n_tiers), (it + 1) / float(n_tiers)
            z0_t = mz_bot + (mz_top - mz_bot) * t0
            z1_t = mz_bot + (mz_top - mz_bot) * t1
            w0_t = w_bot + (w_top - w_bot) * t0
            w1_t = w_bot + (w_top - w_bot) * t1
            c0 = [(mx - w0_t, my - w0_t, z0_t), (mx + w0_t, my - w0_t, z0_t),
                  (mx + w0_t, my + w0_t, z0_t), (mx - w0_t, my + w0_t, z0_t)]
            c1 = [(mx - w1_t, my - w1_t, z1_t), (mx + w1_t, my - w1_t, z1_t),
                  (mx + w1_t, my + w1_t, z1_t), (mx - w1_t, my + w1_t, z1_t)]
            for s in range(4):
                ns = (s + 1) % 4
                self.strut("steel_mast", c1[s], c1[ns], radius=0.013, segs=5)
                self.strut("steel_mast", c0[s], c1[ns], radius=0.010, segs=5)
                self.strut("steel_mast", c0[ns], c1[s], radius=0.010, segs=5)

        # Upper Radio Transmitter Crossbar, Twin Brass Dipole Whips & Glowing Amber Radio Beacon Pinnacle!
        self.cyl("iron_forged", mx, my, mz_top + 0.04, 0.24, 0.22, 0.07, segs=8, smooth=False)
        # Cross-arm with flanking vertical dipole aerial rods + porcelain finials
        self.strut("iron_forged", (mx, my - 0.34, mz_top + 0.08), (mx, my + 0.34, mz_top + 0.08), radius=0.015, segs=6)
        for sgn in (-1.0, 1.0):
            self.strut("brass_aged", (mx, my + sgn * 0.32, mz_top - 0.14), (mx, my + sgn * 0.32, mz_top + 0.36), radius=0.012, segs=6)
            self.sphere("ceramic_white", mx, my + sgn * 0.32, mz_top + 0.37, 0.026, segs=7, rings=5)
        # Glowing warm amber glass brass radio beacon lantern at summit (Z = 3.78..4.18)
        self.cyl("brass_aged",   mx, my, mz_top + 0.11, 0.125, 0.115, 0.07, segs=12)
        self.cyl("lantern_glow", mx, my, mz_top + 0.25, 0.095, 0.105, 0.22, segs=10)
        for k in range(4):
            a = k * math.pi * 0.5 + 0.4
            self.strut("iron_forged", (mx + math.cos(a) * 0.105, my + math.sin(a) * 0.105, mz_top + 0.14),
                       (mx + math.cos(a) * 0.112, my + math.sin(a) * 0.112, mz_top + 0.36), radius=0.010, segs=5)
        self.cyl("verdigris_copper", mx, my, mz_top + 0.41, 0.145, 0.022, 0.11, segs=12)
        self.cyl("brass_bright",     mx, my, mz_top + 0.56, 0.014, 0.005, 0.22, segs=6)

        # 4 Ribbed White Porcelain Roof Insulators + Tensioned Copper Radio Guy-Wires!
        ins_pts = [
            (hx - 0.56, -0.96, z_eave + 0.42),
            (hx + 0.46, -0.96, z_eave + 0.42),
            (hx - 0.56,  0.96, z_eave + 0.42),
            (hx + 0.46,  0.96, z_eave + 0.42),
        ]
        for ix, iy, iz in ins_pts:
            self.porcelain_insulator(ix, iy, iz)
            self.strut("copper_wire", (ix, iy, iz + 0.23), (mx, my, mz_top - 0.22), radius=0.008, segs=5)

        # === E. BREAKOUT 03: BRIEFING PLAZA PROPS (LECTERN, MICS, DISPATCH BOARD, TRIPOD CAMERA & LAMPS!) ===
        # 1. Carved Granite Outdoor Briefing Lectern + Twin Vintage 1920s Brass Microphones (center plaza!)
        lx_p, ly_p = 1.28, 0.0
        self.box("granite_carved", lx_p, ly_p, Z0 + 0.06, 0.44, 0.44, 0.12, bevel=0.010)
        self.box("granite_plinth", lx_p, ly_p, Z0 + 0.36, 0.30, 0.32, 0.48, bevel=0.010)
        self.box("granite_carved", lx_p, ly_p, Z0 + 0.64, 0.42, 0.46, 0.10, rot=(0, -0.22, 0), bevel=0.010)
        # Cream official briefing notes paper resting on lectern + Twin Vintage 1920s Brass Spring-Ring Microphones!
        self.box("paper_parchment", lx_p - 0.02, ly_p, Z0 + 0.70, 0.22, 0.28, 0.014, rot=(0, -0.22, 0), bevel=0.002)
        for sgn in (-1.0, 1.0):
            my_m = ly_p + sgn * 0.12
            self.cyl("brass_aged", lx_p + 0.08, my_m, Z0 + 0.71, 0.032, 0.024, 0.025, segs=10)
            self.strut("brass_bright", (lx_p + 0.08, my_m, Z0 + 0.72), (lx_p + 0.02, my_m, Z0 + 0.90), radius=0.009, segs=5)
            # Iconic 1920s round spring-mounted carbon broadcast microphone ring!
            m_ring = [(lx_p + 0.02, my_m + math.cos(2 * math.pi * k / 12) * 0.044,
                       Z0 + 0.94 + math.sin(2 * math.pi * k / 12) * 0.044) for k in range(12)]
            self.tube("brass_bright", m_ring, radius=0.009, segs=5, closed=True)
            self.cyl("iron_forged", lx_p + 0.02, my_m, Z0 + 0.94, 0.026, 0.026, 0.028, segs=10, rot=(0, math.pi * 0.5, 0))

        # 2. Illuminated Granite-Framed Official Bulletin / Dispatch Board (rear-right plaza, angled slightly!)
        bx_d, by_d = 1.24, 1.30
        b_rot = -0.35  # angled toward center plaza so front camera clearly reads the lit bulletin sheets!
        cb, sb = math.cos(b_rot), math.sin(b_rot)
        for sgn in (-0.42, 0.42):
            px_b = bx_d + cb * sgn
            py_b = by_d + sb * sgn
            self.box("granite_carved", px_b, py_b, Z0 + 0.48, 0.14, 0.14, 0.96, rot=(0, 0, b_rot), bevel=0.010)
            self.box("granite_carved", px_b, py_b, Z0 + 0.98, 0.19, 0.19, 0.08, rot=(0, 0, b_rot), bevel=0.008)
        self.box("wood_dark", bx_d, by_d, Z0 + 0.62, 0.78, 0.10, 0.58, rot=(0, 0, b_rot), bevel=0.008)
        self.box("board_glow", bx_d - sb * 0.045, by_d - cb * 0.045, Z0 + 0.62, 0.68, 0.03, 0.48, rot=(0, 0, b_rot), bevel=0.003)
        # Pinned cream official dispatch sheets + overhanging verdigris hood light!
        for off_p, dz_p in ((-0.20, 0.06), (0.02, 0.08), (0.21, 0.04), (-0.12, -0.11), (0.14, -0.10)):
            self.box("paper_parchment", bx_d + cb * off_p - sb * 0.058, by_d + sb * off_p - cb * 0.058,
                     Z0 + 0.62 + dz_p, 0.15, 0.012, 0.18, rot=(0, 0, b_rot), bevel=0.001)
        self.box("verdigris_copper", bx_d - sb * 0.06, by_d - cb * 0.06, Z0 + 0.94, 0.88, 0.24, 0.07,
                 rot=(0.18, 0, b_rot), bevel=0.008)

        # 3. Antique 1920s Reporter Wooden-Tripod Press Camera aimed at the Lectern (front-right corner of plaza!)
        cx_c, cy_c = 1.50, 0.86
        cam_z = Z0 + 0.68
        for k in range(3):
            a = 2 * math.pi * k / 3.0 + 0.4
            self.strut("wood_dark", (cx_c + math.cos(a) * 0.18, cy_c + math.sin(a) * 0.18, Z0 + 0.02),
                       (cx_c, cy_c, cam_z - 0.04), radius=0.014, segs=6)
        self.cyl("brass_aged", cx_c, cy_c, cam_z - 0.02, 0.052, 0.052, 0.05, segs=10)
        # Mahogany bellows camera body aimed toward lectern (-0.22, -0.86) -> yaw ~ -1.82 rad
        yaw_c = math.atan2(ly_p - cy_c, lx_p - cx_c)
        self.box("wood_dark", cx_c, cy_c, cam_z + 0.08, 0.22, 0.18, 0.18, rot=(0, 0, yaw_c), bevel=0.010)
        # Protruding gleaming brass lens barrel + vintage flash-powder bar!
        lx_cam = cx_c + math.cos(yaw_c) * 0.13
        ly_cam = cy_c + math.sin(yaw_c) * 0.13
        self.cyl("brass_bright", lx_cam, ly_cam, cam_z + 0.08, 0.046, 0.038, 0.09, segs=12, rot=(0, math.pi * 0.5, yaw_c))
        self.cyl("void_dark", cx_c + math.cos(yaw_c) * 0.175, cy_c + math.sin(yaw_c) * 0.175, cam_z + 0.08,
                 0.030, 0.030, 0.015, segs=10, rot=(0, math.pi * 0.5, yaw_c))

        # 4. Brass Rope Stanchions with Draped Burgundy Velvet Ropes + Twin Forged Street Lamps!
        self.stanchion_rope((1.22, -1.42), (1.56, -0.82), Z0)
        self.stanchion_rope((0.88, -1.56), (1.22, -1.42), Z0)
        self.street_lamp(1.66, -1.62, Z0)
        self.street_lamp(1.66,  1.62, Z0)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("PressCenterMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("PressCenter", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED 3D WEATHERING & COASTAL FOLIAGE (BVHTree Ivy, Cracks, Moss & Ferns!) ===
        Z0 = 0.34
        dec = WeatheringDecorator(obj, mats)
        for pts_v, nh, sc_v, sd_v in (
            # Creeping coastal ivy along front-left brick corner, portico base & plinth walls
            ([( 0.28, -1.43, 0.38), ( 0.28, -1.36, 0.86), ( 0.28, -1.24, 1.34)], ( 1,  0, 0.15), 1.00, 701),
            ([(-1.54, -1.43, 0.38), (-1.28, -1.44, 0.82), (-0.98, -1.43, 1.18)], ( 0, -1, 0.15), 0.96, 702),
            ([( 1.24, -1.92, 0.36), ( 1.56, -1.93, 0.22), ( 1.84, -1.82, 0.08)], ( 0, -1, 0.20), 0.98, 703),
            ([(-1.72, -1.92, 0.36), (-1.40, -1.93, 0.20), (-1.05, -1.91, 0.08)], ( 0, -1, 0.20), 0.95, 704),
            ([( 1.92,  1.28, 0.36), ( 1.93,  1.56, 0.20), ( 1.88,  1.84, 0.08)], ( 1,  0, 0.20), 0.94, 705),
        ):
            dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-0.68, -1.92, 0.26), (-0.24, -1.92, 0.08), ( 0, -1, 0), 0.014, 721),
            (( 1.92, -1.36, 0.26), ( 1.92, -0.92, 0.08), ( 1,  0, 0), 0.014, 722),
            ((-1.92,  0.22, 0.26), (-1.92,  0.68, 0.08), (-1,  0, 0), 0.014, 723),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

        for mp_pt, mr, mnh, msd in (
            ((-1.72, -1.72, Z0 + 0.02), 0.16, (0, 0, 1), 731),
            (( 0.36, -1.68, Z0 + 0.02), 0.15, (0, 0, 1), 732),
            ((-1.72,  1.70, Z0 + 0.02), 0.15, (0, 0, 1), 733),
            (( 1.72,  1.72, Z0 + 0.02), 0.14, (0, 0, 1), 734),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

        for fx_f, fy_f, fsc, fsd in (
            (-1.74, -1.70, 0.86, 741),
            ( 0.42, -1.72, 0.84, 742),
            (-1.74,  1.68, 0.88, 743),
        ):
            dec.fern_tuft(fx_f, fy_f, cz=Z0, scale=fsc, seed=fsd)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, Single-Mesh press-center.babylon Export & Renders
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    pb = PressBuilder(mats)
    pb.build_all()
    obj = pb.to_object(mats)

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
    it = bpy.data.images.new("Prs2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Prs512AO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    pa = sw(alb, "press-center-albedo.webp",   90, half=False)
    pn = sw(nrm, "press-center-normal.webp",   92, half=False)
    ps = sw(spc, "press-center-spec.webp",     86, half=True)
    pe = sw(emi, "press-center-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("PressCenter_Baked_2K_PBR")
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

    # Export single-mesh press-center.babylon!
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
            "name": "press_center_baked_hero", "id": "press_center_baked_hero", "uniqueId": 7701,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("press-center-albedo.webp"),
            "bumpTexture": ts("press-center-normal.webp", 0.90),
            "specularTexture": ts("press-center-spec.webp"),
            "emissiveTexture": ts("press-center-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "press_center_hero_baked", "id": "press_center_hero_baked", "uniqueId": 7702, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "press_center_baked_hero", "materialUniqueId": 7701,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "press-center.babylon"), 'w', encoding='utf-8') as f:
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
    cd.ortho_scale = 6.4
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.95))
    cp = ic + Vector((5.8, -5.8, 4.4)).normalized() * 14.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-pressCenter.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((5.8, -5.8, 4.5))
    co.rotation_euler = (Vector((-0.02, 0.02, 1.92)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "pressCenter_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((3.8, -2.5, 2.25))
    co.rotation_euler = (Vector((0.85, 0.10, 1.25)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "pressCenter_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "pressCenter.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[PRESS CENTER v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
