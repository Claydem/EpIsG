"""Hero Sector IV Building 1/8: 'Энергостанция' (generator, 2x2 tiles, v2 — Pure Neon AAA 2K PBR)
Coastal Steam-Dynamo Power Station — Exact 1:1 Match to assets/concepts/generator-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Industrial Noir + subtle maritime-Lovecraftian craft:
- A. Weathered 2x2 granite flagstone plinth (X, Y in [-1.92, +1.92], Z=0..0.34) with rusticated stone blocks,
     damp mossy waterline skirt, perimeter curbstones, paving joints & front entry step
- B. Aged coastal brick & rusticated granite-quoin Turbine Hall (X in [-1.60, +0.26], Y in [-1.32, +1.50])
     with sloped standing-seam oxidized verdigris-copper gable roof, stepped granite end parapets,
     front gable round oculus vent, Breakout 03 glowing honey-amber clerestory monitor skylight,
     and tall arched iron-mullioned glowing industrial windows on both flanks
- C. Breakout 01: Front arched riveted iron double entrance doors framed by radiating granite voussoirs,
     carved stone Ammonite-Spiral keystone, twin warm Victorian wall sconces & curling bronze tentacle-scroll cable brackets
- D. Breakout 03 Rear Boiler Annex & Twin Towering Tapered Riveted Iron/Verdigris Smokestacks banded with brass collars
- E. Breakout 02 Exterior Dynamo Yard: tarnished-brass vertical electromagnetic dynamo induction coil on stone/steel pad,
     3 tall white ribbed porcelain insulators with copper bus-bars, horizontal riveted brass fuel tank on stone cradles,
     thick curved verdigris-copper steam conduits with brass flanges & bronze valve wheels, and steel switchgear cabinet
- F. Unified BVHTree 3D Weathering: creeping green coastal ivy vines, stone cracks, moss pads & fern tufts
- 2K Cycles procedural PBR bake (generator-{albedo,normal,spec,emissive}.webp) -> 1 draw call generator.babylon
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
# 1. Procedural Cycles PBR Shader Factory (Coastal Brick, Granite, Verdigris & Brass)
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

    # Weathered coastal granite plinth, paving, carved stone quoins & mossy masonry
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.120, 0.114, 0.098), (0.252, 0.240, 0.208), (0.376, 0.360, 0.316), True,  0.86, 0.54),
        ("granite_paving", (0.114, 0.108, 0.094), (0.232, 0.220, 0.192), (0.352, 0.336, 0.296), False, 0.84, 0.44),
        ("granite_carved", (0.152, 0.144, 0.126), (0.305, 0.290, 0.254), (0.448, 0.428, 0.378), False, 0.78, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=9.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.2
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
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.04, (0.24, 0.36, 0.18)), (0.36, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.66
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # Salt-Weathered Aged Coastal Brick (true 3D Brick Texture + grime/soot variation!)
    m, nt, nodes, links, bsdf, tc = make_base("brick_aged")
    # Tri-planar-like combined XY + Z mapping so bricks wrap cleanly on ALL 4 walls!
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
    brk.inputs['Color1'].default_value = (0.215, 0.088, 0.056, 1.0)
    brk.inputs['Color2'].default_value = (0.118, 0.052, 0.036, 1.0)
    brk.inputs['Mortar'].default_value = (0.175, 0.165, 0.145, 1.0)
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

    # Oxidized Verdigris Copper (Roof, Clerestory, Steam Conduits & Smokestack Patina!)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=9.0, rough=0.68, dist=0.35)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=6.0, rough=0.72)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.36
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.18, (0.044, 0.118, 0.102)),
        (0.48, (0.112, 0.258, 0.220)),
        (0.76, (0.195, 0.375, 0.312)),
        (0.92, (0.255, 0.435, 0.362)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.58
    bsdf.inputs['Roughness'].default_value = 0.40
    add_bump(nodes, links, mco, bsdf, strength=0.28, dist=0.012)

    # Patinated Smokestack Iron-Verdigris & Metals (Cast Iron, Tarnished Brass, Bright Brass, Bronze, Steel Cabinet)
    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",    (0.036, 0.040, 0.046), (0.105, 0.112, 0.122), 0.84, 0.48, 0.34),
        ("stack_metal",    (0.052, 0.062, 0.064), (0.142, 0.168, 0.158), 0.78, 0.50, 0.38),
        ("steel_cabinet",  (0.095, 0.115, 0.126), (0.195, 0.228, 0.242), 0.72, 0.42, 0.24),
        ("bronze_aged",    (0.148, 0.096, 0.048), (0.345, 0.232, 0.122), 0.84, 0.34, 0.28),
        ("brass_aged",     (0.245, 0.178, 0.068), (0.535, 0.402, 0.165), 0.88, 0.28, 0.22),
        ("brass_bright",   (0.380, 0.285, 0.115), (0.760, 0.595, 0.265), 0.90, 0.22, 0.14),
        ("copper_coil",    (0.265, 0.122, 0.052), (0.565, 0.285, 0.128), 0.88, 0.28, 0.24),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Ribbed Glazed Porcelain Ceramic Insulators (crisp off-white ivory glaze!)
    m, nt, nodes, links, bsdf, tc = make_base("ceramic_white")
    bsdf.inputs['Base Color'].default_value = (0.78, 0.76, 0.72, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16

    # Weathering Foliage Materials (wf_* standardized for WeatheringDecorator!)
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

    # Warm Honey-Amber Clerestory, Industrial Windows, Wall Sconces & Switchgear Lamp
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Industrial Builder
# ---------------------------------------------------------------------------
class PowerBuilder:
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

    def strut(self, mk, p0, p1, radius=0.03, segs=8):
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

    def tube(self, mk, pts, radius=0.04, segs=10, closed=False, smooth=True):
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

    def catmull_open(self, ctrl, subdiv=5):
        raw = [Vector(p) for p in ctrl]
        if len(raw) < 2:
            return raw
        ext = [raw[0] - (raw[1] - raw[0])] + raw + [raw[-1] + (raw[-1] - raw[-2])]
        out = []
        for i in range(len(raw) - 1):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            for s in range(subdiv):
                t = s / float(subdiv)
                t2, t3 = t * t, t * t * t
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                                  (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                                  (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        out.append(raw[-1])
        return out

    def valve_wheel(self, cx, cy, cz, axis='X', r=0.11):
        """Detailed bronze industrial hand-wheel valve with spokes & stem."""
        rot = (0, math.pi * 0.5, 0) if axis == 'X' else (math.pi * 0.5, 0, 0) if axis == 'Y' else (0, 0, 0)
        rm = Euler(rot, 'XYZ').to_matrix()
        pts = [Vector((cx, cy, cz)) + rm @ Vector((math.cos(2 * math.pi * k / 14) * r, math.sin(2 * math.pi * k / 14) * r, 0)) for k in range(14)]
        self.tube("bronze_aged", pts, radius=0.018, segs=6, closed=True)
        for k in range(4):
            a = k * math.pi * 0.5
            p_end = Vector((cx, cy, cz)) + rm @ Vector((math.cos(a) * r, math.sin(a) * r, 0))
            self.strut("brass_aged", (cx, cy, cz), p_end, radius=0.012, segs=5)
        self.sphere("brass_bright", cx, cy, cz, 0.028, segs=7, rings=5)

    def wall_sconce(self, wx, wy, wz, normal_dir=(0, -1)):
        nx, ny = normal_dir
        self.box("iron_forged", wx, wy, wz, 0.08, 0.08, 0.14, bevel=0.008)
        lx, ly = wx + nx * 0.14, wy + ny * 0.14
        self.strut("iron_forged", (wx, wy, wz + 0.02), (lx, ly, wz + 0.02), radius=0.018)
        self.cyl("lantern_glow", lx, ly, wz - 0.06, 0.052, 0.064, 0.13, segs=6)
        self.cyl("verdigris_copper", lx, ly, wz + 0.03, 0.088, 0.022, 0.065, segs=6)
        self.cyl("iron_forged", lx, ly, wz - 0.13, 0.045, 0.058, 0.025, segs=6)

    def tentacle_scroll_bracket(self, wx, wy, wz, sgn_x=1.0):
        """Breakout 01: Coiled bronze tentacle-scroll cable bracket flanking entrance facade!"""
        self.box("iron_forged", wx, wy, wz, 0.07, 0.06, 0.24, bevel=0.008)
        ctrl = [
            (wx,                  wy - 0.02, wz + 0.06),
            (wx + sgn_x * 0.14,   wy - 0.05, wz + 0.14),
            (wx + sgn_x * 0.26,   wy - 0.06, wz + 0.06),
            (wx + sgn_x * 0.24,   wy - 0.06, wz - 0.08),
            (wx + sgn_x * 0.13,   wy - 0.05, wz - 0.06),
            (wx + sgn_x * 0.16,   wy - 0.05, wz + 0.01),
        ]
        pts = self.catmull_open(ctrl, subdiv=4)
        self.tube("bronze_aged", pts, radius=lambda t: 0.026 * (1.0 - 0.45 * t), segs=7)
        # Hanging braided iron power loop below the bracket!
        cable = self.catmull_open([
            (wx + sgn_x * 0.20, wy - 0.06, wz - 0.07),
            (wx + sgn_x * 0.18, wy - 0.08, wz - 0.34),
            (wx + sgn_x * 0.04, wy - 0.04, wz - 0.46),
        ], subdiv=4)
        self.tube("iron_forged", cable, radius=0.014, segs=6)

    def ammonite_keystone(self, cx, cy, cz):
        """Breakout 01: Carved stone Ammonite-Spiral keystone crowning the arched entrance!"""
        self.box("granite_carved", cx, cy, cz, 0.26, 0.16, 0.28, bevel=0.018)
        # Sculpted logarithmic ammonite spiral carved proud on front face (-Y)!
        s_pts = []
        for k in range(28):
            t = k / 27.0
            a = t * math.pi * 4.2
            r = 0.015 + 0.078 * (t ** 1.15)
            s_pts.append((cx + math.cos(a) * r, cy - 0.085, cz + math.sin(a) * r))
        self.tube("granite_carved", s_pts, radius=lambda t: 0.012 + 0.018 * t, segs=6)

    def arched_industrial_window(self, wx, wy, wz, w=0.52, h=0.88, facing='X+'):
        """Glowing warm honey-amber arched industrial turbine hall window with stone voussoirs & iron muntins!"""
        yaw = math.pi * 0.5 if facing == 'X+' else -math.pi * 0.5 if facing == 'X-' else 0.0
        rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def wp(lx, ly, lz):
            return Vector((wx, wy, wz)) + rm @ Vector((lx, ly, lz))

        # Carved stone sill + flanking jambs
        self.box("granite_carved", *wp(0, -0.04, -h * 0.5 - 0.04), w + 0.16, 0.16, 0.08, rot=(0, 0, yaw), bevel=0.010)
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", *wp(sgn * (w * 0.5 + 0.04), -0.02, -0.08), 0.09, 0.12, h - 0.16, rot=(0, 0, yaw), bevel=0.008)
        # Glowing amber rectangular lower pane + arched semicircular top glass!
        rect_h = h - w * 0.5
        self.box("lantern_glow", *wp(0, 0.02, -h * 0.5 + rect_h * 0.5), w - 0.04, 0.06, rect_h, rot=(0, 0, yaw), bevel=0.0)
        arch_z = -h * 0.5 + rect_h
        self.cyl("lantern_glow", *wp(0, 0.02, arch_z), w * 0.48, w * 0.48, 0.06, segs=12, rot=(math.pi * 0.5, 0, yaw))
        # Crisp forged-iron industrial grid muntins!
        for mx in (-w * 0.24, 0.0, w * 0.24):
            self.box("iron_forged", *wp(mx, -0.02, 0.0), 0.022, 0.04, h - 0.04, rot=(0, 0, yaw), bevel=0.003)
        for mz in (-h * 0.26, 0.0, arch_z):
            self.box("iron_forged", *wp(0, -0.02, mz), w - 0.02, 0.04, 0.022, rot=(0, 0, yaw), bevel=0.003)
        # Radiating stone arch voussoirs!
        for k in range(7):
            a = math.pi * (k + 0.5) / 7.0
            vp = wp(math.cos(a) * (w * 0.5 + 0.04), -0.03, arch_z + math.sin(a) * (w * 0.5 + 0.04))
            self.box("granite_carved", vp.x, vp.y, vp.z, 0.10, 0.13, 0.09, rot=(0, a - math.pi * 0.5, yaw), bevel=0.008)


# ---------------------------------------------------------------------------
# 3. Assemble Coastal Steam-Dynamo Power Station (generator, 2x2)
# ---------------------------------------------------------------------------
def build_generator(mats):
    hb = PowerBuilder(mats)
    Z0 = 0.34

    # =========================================================================
    # A. 2x2 RUSTICATED GRANITE PLATFORM PLINTH & PAVING (X, Y in [-1.92, +1.92])
    # =========================================================================
    hb.box("granite_plinth", 0.0, 0.0, 0.16, 3.76, 3.76, 0.32, bevel=0.025)
    # Individual dressed perimeter curbstone coping blocks around all 4 sides!
    n_curb = 7
    for i in range(n_curb):
        p = -1.60 + i * (3.20 / (n_curb - 1))
        hb.box("granite_carved", p, -1.84, 0.32, 0.48, 0.22, 0.08, bevel=0.012)
        hb.box("granite_carved", p,  1.84, 0.32, 0.48, 0.22, 0.08, bevel=0.012)
        hb.box("granite_carved", -1.84, p, 0.32, 0.22, 0.48, 0.08, bevel=0.012)
        hb.box("granite_carved",  1.84, p, 0.32, 0.22, 0.48, 0.08, bevel=0.012)
    # Recessed flagstone slab grid across yard & entry apron
    for gx in range(6):
        for gy in range(6):
            sx_p = -1.48 + gx * 0.59
            sy_p = -1.48 + gy * 0.59
            dz = (0.008 if (gx + gy) % 2 == 0 else -0.004)
            hb.box("granite_paving", sx_p, sy_p, 0.325 + dz, 0.55, 0.55, 0.05, bevel=0.008)
    # Entry threshold granite step in front of double iron doors
    hb.box("granite_carved", -0.68, -1.56, 0.39, 1.06, 0.38, 0.10, bevel=0.014)

    # =========================================================================
    # B. AGED COASTAL BRICK TURBINE HALL + GRANITE QUOINS + VERDIGRIS ROOF!
    #    Centered at X = -0.68, Y = +0.08, W = 1.84 (X in [-1.60, +0.24]), L = 2.82 (Y in [-1.33, +1.49])
    # =========================================================================
    hx, hy = -0.68, 0.08
    hw, hl = 1.84, 2.82
    Z_WALL_TOP = Z0 + 1.88  # 2.22

    # Rusticated granite base dado + main aged coastal brick hall walls
    hb.box("granite_plinth", hx, hy, Z0 + 0.22, hw + 0.08, hl + 0.08, 0.44, bevel=0.018)
    hb.box("brick_aged",     hx, hy, Z0 + 1.14, hw,        hl,        1.52, bevel=0.016)
    # Brick gable triangles cleanly tucked inside sloped verdigris roof & granite rake coping!
    for gy_g in (hy - hl * 0.5 + 0.10, hy + hl * 0.5 - 0.10):
        for tier in range(6):
            frac = tier / 6.0
            tw = max(0.20, hw * (1.0 - frac * 0.94) - 0.18)
            hb.box("brick_aged", hx, gy_g, Z_WALL_TOP + 0.04 + tier * 0.118, tw, 0.14, 0.125, bevel=0.005)
    # Alternating rusticated granite corner quoins & pilaster buttresses!
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            qx = hx + sx_c * (hw * 0.5 + 0.02)
            qy = hy + sy_c * (hl * 0.5 + 0.02)
            for qi in range(7):
                q_long = 0.26 if qi % 2 == 0 else 0.18
                q_short = 0.18 if qi % 2 == 0 else 0.26
                hb.box("granite_carved", qx, qy, Z0 + 0.30 + qi * 0.27, q_long, q_short, 0.23, bevel=0.014)
        # Mid-wall granite brick pilasters between arched side windows
        hb.box("granite_carved", hx + sx_c * (hw * 0.5 + 0.03), hy + 0.08, Z0 + 1.10, 0.14, 0.22, 1.66, bevel=0.012)

    # Projecting Carved Granite Stepped End-Gable Parapet Coping (front & rear, exact concept match!)
    for sy_g in (-1.0, 1.0):
        py_g = hy + sy_g * (hl * 0.5 + 0.03)
        for sgn_x in (-1.0, 1.0):
            # Angled granite rake coping following roof pitch (~36 deg)
            hb.box("granite_carved", hx + sgn_x * 0.50, py_g, Z_WALL_TOP + 0.36, 1.18, 0.18, 0.14,
                   rot=(0, sgn_x * 0.64, 0), bevel=0.012)
        hb.box("granite_carved", hx, py_g, Z_WALL_TOP + 0.78, 0.44, 0.20, 0.14, bevel=0.014)
    # Front gable round granite oculus bullseye vent window!
    hb.cyl("granite_carved", hx, hy - hl * 0.5 - 0.03, Z_WALL_TOP + 0.32, 0.23, 0.23, 0.14, segs=16, rot=(math.pi * 0.5, 0, 0))
    hb.cyl("void_dark",      hx, hy - hl * 0.5 - 0.05, Z_WALL_TOP + 0.32, 0.14, 0.14, 0.12, segs=14, rot=(math.pi * 0.5, 0, 0))
    hb.cyl("iron_forged",    hx, hy - hl * 0.5 - 0.07, Z_WALL_TOP + 0.32, 0.04, 0.04, 0.06, segs=8,  rot=(math.pi * 0.5, 0, 0))

    # Sloped Standing-Seam Oxidized Verdigris-Copper Gable Roof!
    roof_pitch = 0.64
    for sgn_x in (-1.0, 1.0):
        hb.box("verdigris_copper", hx + sgn_x * 0.50, hy, Z_WALL_TOP + 0.34, 1.24, hl - 0.08, 0.09,
               rot=(0, sgn_x * roof_pitch, 0), bevel=0.010)
        # Raised standing-seam copper ribs running down both roof slopes!
        for ri in range(9):
            ry = hy - hl * 0.44 + ri * (hl * 0.88 / 8.0)
            hb.box("bronze_aged", hx + sgn_x * 0.50, ry, Z_WALL_TOP + 0.39, 1.22, 0.028, 0.035,
                   rot=(0, sgn_x * roof_pitch, 0), bevel=0.004)
        # Eaves cornice stone ledge & copper rainwater gutter!
        hb.box("granite_carved", hx + sgn_x * (hw * 0.5 + 0.06), hy, Z_WALL_TOP - 0.04, 0.16, hl + 0.08, 0.10, bevel=0.010)

    # BREAKOUT 03: RAISED WARM HONEY-AMBER CLERESTORY MONITOR SKYLIGHT ON ROOF RIDGE!
    cz_m = Z_WALL_TOP + 0.72
    ml_m = hl * 0.72
    hb.box("iron_forged",  hx, hy, cz_m,        0.64, ml_m + 0.06, 0.08, bevel=0.008)
    hb.box("lantern_glow", hx, hy, cz_m + 0.22, 0.56, ml_m - 0.04, 0.36, bevel=0.0)
    # 7 forged-iron vertical skylight mullions along both long sides!
    for mi in range(8):
        my = hy - ml_m * 0.46 + mi * (ml_m * 0.92 / 7.0)
        for sgn_x in (-1.0, 1.0):
            hb.box("iron_forged", hx + sgn_x * 0.29, my, cz_m + 0.22, 0.035, 0.035, 0.38, bevel=0.004)
    # Mini pitched verdigris-copper monitor roof cap!
    for sgn_x in (-1.0, 1.0):
        hb.box("verdigris_copper", hx + sgn_x * 0.19, hy, cz_m + 0.48, 0.44, ml_m + 0.14, 0.055,
               rot=(0, sgn_x * 0.45, 0), bevel=0.008)
    hb.box("bronze_aged", hx, hy, cz_m + 0.57, 0.06, ml_m + 0.16, 0.05, bevel=0.006)

    # 2 Tall Glowing Arched Industrial Windows on Right Wall (+X) + 2 on Left Wall (-X)!
    for wy_w in (hy - 0.62, hy + 0.62):
        hb.arched_industrial_window(hx + hw * 0.5, wy_w, Z0 + 1.08, w=0.52, h=0.92, facing='X+')
        hb.arched_industrial_window(hx - hw * 0.5, wy_w, Z0 + 1.08, w=0.52, h=0.92, facing='X-')

    # =========================================================================
    # C. BREAKOUT 01: ARCHED RIVETED IRON DOUBLE DOORS, AMMONITE KEYSTONE & SCROLL BRACKETS!
    # =========================================================================
    dy = hy - hl * 0.5  # -1.33
    # Deep recessed arched iron double doors
    hb.box("void_dark",   hx, dy - 0.01, Z0 + 0.56, 0.88, 0.10, 1.12, bevel=0.0)
    hb.box("iron_forged", hx - 0.21, dy - 0.03, Z0 + 0.52, 0.40, 0.07, 1.02, bevel=0.008)
    hb.box("iron_forged", hx + 0.21, dy - 0.03, Z0 + 0.52, 0.40, 0.07, 1.02, bevel=0.008)
    hb.cyl("iron_forged", hx, dy - 0.03, Z0 + 0.96, 0.41, 0.41, 0.07, segs=14, rot=(math.pi * 0.5, 0, 0))
    # Riveted horizontal iron door straps, vertical center stile & brass door ring handles!
    for sz_d in (Z0 + 0.26, Z0 + 0.64, Z0 + 0.94):
        hb.box("bronze_aged", hx, dy - 0.075, sz_d, 0.80, 0.025, 0.048, bevel=0.005)
    hb.box("iron_forged", hx, dy - 0.078, Z0 + 0.62, 0.036, 0.030, 1.16, bevel=0.004)
    for sgn_h in (-1.0, 1.0):
        hb.sphere("brass_aged", hx + sgn_h * 0.08, dy - 0.095, Z0 + 0.56, 0.032, segs=7, rings=5)
    # Flanking rusticated granite door jambs + radiating arch voussoirs + CARVED AMMONITE KEYSTONE!
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", hx + sgn * 0.49, dy - 0.04, Z0 + 0.48, 0.16, 0.18, 0.96, bevel=0.012)
    for k in range(9):
        if k == 4:
            continue  # reserve top center for sculpted Ammonite Keystone!
        a = math.pi * (k + 0.5) / 9.0
        hb.box("granite_carved", hx + math.cos(a) * 0.49, dy - 0.05, Z0 + 0.96 + math.sin(a) * 0.49,
               0.14, 0.18, 0.14, rot=(0, a - math.pi * 0.5, 0), bevel=0.010)
    hb.ammonite_keystone(hx, dy - 0.06, Z0 + 1.48)
    # Twin Victorian Wall Sconces + Twin Coiled Bronze Tentacle-Scroll Cable Brackets!
    hb.wall_sconce(hx - 0.66, dy - 0.02, Z0 + 0.98, normal_dir=(0, -1))
    hb.wall_sconce(hx + 0.66, dy - 0.02, Z0 + 0.98, normal_dir=(0, -1))
    hb.tentacle_scroll_bracket(hx - 0.88, dy - 0.02, Z0 + 1.32, sgn_x=-1.0)
    hb.tentacle_scroll_bracket(hx + 0.88, dy - 0.02, Z0 + 1.32, sgn_x= 1.0)

    # =========================================================================
    # D. BREAKOUT 03: REAR BOILER ANNEX & TWIN TOWERING RIVETED SMOKESTACKS!
    # =========================================================================
    ax, ay = 0.82, 0.96
    hb.box("granite_plinth", ax, ay, Z0 + 0.18, 1.24, 1.06, 0.36, bevel=0.016)
    hb.box("brick_aged",     ax, ay, Z0 + 0.72, 1.18, 1.00, 0.82, bevel=0.014)
    hb.box("granite_carved", ax, ay, Z0 + 1.16, 1.28, 1.10, 0.12, bevel=0.014)
    # Twin Tall Tapered Riveted Smokestacks banded with tarnished brass collars!
    for sx_s, sy_s, h_s in ((0.58, 1.16, 2.82), (1.08, 0.76, 2.58)):
        z_base = Z0 + 1.22
        hb.cyl("granite_carved", sx_s, sy_s, z_base + 0.12, 0.30, 0.27, 0.24, segs=12)
        hb.cyl("stack_metal",    sx_s, sy_s, z_base + h_s * 0.5, 0.23, 0.165, h_s, segs=16)
        # 4 Tarnished-Brass Riveted Reinforcement Bands + Flared Cast-Iron Rim Cap + Soot Throat!
        for bi, frac in enumerate((0.20, 0.48, 0.74, 0.94)):
            rr = 0.23 * (1.0 - frac) + 0.165 * frac + 0.016
            hb.cyl("brass_aged", sx_s, sy_s, z_base + h_s * frac, rr, rr, 0.075, segs=16)
        hb.cyl("iron_forged", sx_s, sy_s, z_base + h_s + 0.04, 0.195, 0.215, 0.10, segs=16)
        hb.cyl("void_dark",   sx_s, sy_s, z_base + h_s + 0.06, 0.145, 0.145, 0.08, segs=14)
    # Iron diagonal bracing bar linking the twin smokestacks + vertical service ladder on annex!
    hb.strut("iron_forged", (0.58, 1.16, Z0 + 2.85), (1.08, 0.76, Z0 + 2.85), radius=0.022)
    hb.strut("iron_forged", (0.58, 1.16, Z0 + 2.15), (1.08, 0.76, Z0 + 2.15), radius=0.022)
    for lx_l in (1.42, 1.42):
        pass
    for sy_l in (0.82, 1.08):
        hb.strut("iron_forged", (1.45, sy_l, Z0), (1.45, sy_l, Z0 + 1.32), radius=0.016)
    for ri in range(6):
        hb.strut("iron_forged", (1.45, 0.82, Z0 + 0.18 + ri * 0.20), (1.45, 1.08, Z0 + 0.18 + ri * 0.20), radius=0.012)

    # =========================================================================
    # E. BREAKOUT 02: EXTERIOR DYNAMO COIL, 3 PORCELAIN INSULATORS, BRASS FUEL TANK,
    #    CURVED VERDIGRIS COPPER CONDUITS & STEEL SWITCHGEAR CABINET!
    # =========================================================================
    # 1. Front-Right Electromagnetic Brass Dynamo Induction Coil + 3 Ribbed Ceramic Insulators!
    dx, dy_c = 0.72, -1.04
    hb.box("granite_carved", dx + 0.14, dy_c, Z0 + 0.09, 0.92, 0.68, 0.18, bevel=0.012)
    hb.box("iron_forged",    dx + 0.14, dy_c, Z0 + 0.19, 0.82, 0.58, 0.06, bevel=0.006)
    # Main vertical copper-wound Dynamo Drum with stacked brass cooling fins & domed top cap!
    hb.cyl("brass_aged",  dx - 0.08, dy_c - 0.02, Z0 + 0.54, 0.22, 0.22, 0.62, segs=18)
    for ci in range(7):
        hb.cyl("copper_coil", dx - 0.08, dy_c - 0.02, Z0 + 0.28 + ci * 0.082, 0.245, 0.245, 0.042, segs=18)
    hb.cyl("brass_bright", dx - 0.08, dy_c - 0.02, Z0 + 0.87, 0.25, 0.19, 0.08, segs=16)
    hb.cyl("brass_aged",   dx - 0.08, dy_c - 0.02, Z0 + 0.98, 0.06, 0.04, 0.16, segs=10)
    # 3 Tall White Ribbed Porcelain High-Voltage Insulators next to dynamo coil!
    for ii, (ix, iy) in enumerate(((dx + 0.26, dy_c - 0.14), (dx + 0.42, dy_c - 0.02), (dx + 0.28, dy_c + 0.14))):
        hb.cyl("iron_forged", ix, iy, Z0 + 0.26, 0.075, 0.075, 0.10, segs=10)
        hb.cyl("ceramic_white", ix, iy, Z0 + 0.48, 0.048, 0.042, 0.38, segs=12)
        for ri in range(5):
            hb.cyl("ceramic_white", ix, iy, Z0 + 0.34 + ri * 0.068, 0.076, 0.068, 0.028, segs=12)
        hb.sphere("brass_bright", ix, iy, Z0 + 0.69, 0.036, segs=8, rings=6)
        # Curved brass high-voltage bus-bar arcing from dynamo crown to each insulator!
        hb.tube("brass_aged", hb.catmull_open([
            (dx - 0.08, dy_c - 0.02, Z0 + 0.96),
            (0.5 * (dx - 0.08 + ix), 0.5 * (dy_c + iy), Z0 + 0.90),
            (ix, iy, Z0 + 0.70),
        ], 4), radius=0.015, segs=6)
    # Twin copper feed conduits curving from dynamo base into stone plinth!
    for cy_f in (dy_c - 0.14, dy_c + 0.06):
        hb.tube("copper_coil", hb.catmull_open([(dx + 0.54, cy_f, Z0 + 0.18), (dx + 0.64, cy_f, Z0 + 0.14), (dx + 0.66, cy_f, Z0 + 0.02)], 3), radius=0.032, segs=7)

    # 2. Horizontal Riveted Tarnished-Brass Fuel / Steam Reservoir Tank on Twin Stone Cradles!
    tx, ty, tz = 1.06, -0.06, Z0 + 0.46
    for sy_cr in (-0.30, 0.30):
        hb.box("granite_carved", tx, ty + sy_cr, Z0 + 0.16, 0.56, 0.14, 0.32, bevel=0.012)
    hb.cyl("brass_aged", tx, ty, tz, 0.29, 0.29, 0.96, segs=20, rot=(math.pi * 0.5, 0, 0))
    hb.sphere("brass_aged", tx, ty - 0.48, tz, 0.29, sx=1.0, sy=0.58, sz=1.0, segs=16, rings=10)
    hb.sphere("brass_aged", tx, ty + 0.48, tz, 0.29, sx=1.0, sy=0.58, sz=1.0, segs=16, rings=10)
    for by_t in (-0.32, 0.0, 0.32):
        hb.cyl("bronze_aged", tx, ty + by_t, tz, 0.308, 0.308, 0.045, segs=20, rot=(math.pi * 0.5, 0, 0))
    # Top pressure dome, brass dial gauge & curved intake pipe!
    hb.cyl("brass_bright", tx, ty - 0.12, tz + 0.32, 0.085, 0.072, 0.14, segs=12)
    hb.cyl("brass_bright", tx + 0.22, ty - 0.24, tz + 0.16, 0.065, 0.065, 0.035, segs=10, rot=(0, math.pi * 0.5, 0))
    hb.tube("copper_coil", hb.catmull_open([
        (tx, ty - 0.56, tz - 0.08),
        (tx, ty - 0.72, tz - 0.14),
        (tx, ty - 0.74, Z0 + 0.02),
    ], 3), radius=0.042, segs=8)

    # 3. Thick Curved Verdigris-Copper Overhead Steam Conduits + Flanges + Bronze Valve Wheels!
    pipe1 = hb.catmull_open([
        (hx + hw * 0.5 - 0.04, -0.05, Z0 + 1.08),
        (0.56, -0.05, Z0 + 1.08),
        (0.76, -0.05, Z0 + 0.96),
        (tx,   ty + 0.12, tz + 0.26),
    ], subdiv=4)
    hb.tube("verdigris_copper", pipe1, radius=0.072, segs=10)
    hb.cyl("brass_aged", 0.54, -0.05, Z0 + 1.08, 0.105, 0.105, 0.05, segs=12, rot=(0, math.pi * 0.5, 0))
    hb.valve_wheel(0.54, -0.20, Z0 + 1.08, axis='Y', r=0.11)
    hb.strut("iron_forged", (0.54, -0.05, Z0 + 1.08), (0.54, -0.20, Z0 + 1.08), radius=0.018)

    pipe2 = hb.catmull_open([
        (hx + hw * 0.5 - 0.04, 0.42, Z0 + 1.24),
        (0.62, 0.42, Z0 + 1.24),
        (0.82, 0.52, Z0 + 1.06),
        (0.82, 0.52, Z0 + 0.62),
    ], subdiv=4)
    hb.tube("verdigris_copper", pipe2, radius=0.064, segs=10)
    hb.cyl("brass_aged", 0.56, 0.42, Z0 + 1.24, 0.095, 0.095, 0.048, segs=12, rot=(0, math.pi * 0.5, 0))
    hb.valve_wheel(0.56, 0.28, Z0 + 1.24, axis='Y', r=0.10)
    hb.strut("iron_forged", (0.56, 0.42, Z0 + 1.24), (0.56, 0.28, Z0 + 1.24), radius=0.016)

    # 4. Steel Switchgear Control Cabinet on Far-Right Yard (Breakout 02!)
    cx_s, cy_s = 1.54, 0.62
    hb.box("granite_carved", cx_s, cy_s, Z0 + 0.06, 0.44, 0.54, 0.12, bevel=0.010)
    hb.box("steel_cabinet",  cx_s, cy_s, Z0 + 0.46, 0.36, 0.48, 0.68, bevel=0.014)
    hb.box("iron_forged",    cx_s, cy_s, Z0 + 0.82, 0.40, 0.52, 0.06, bevel=0.008)
    # Recessed gauge dial + warm glowing amber pilot lamp on front (+X) panel!
    hb.cyl("brass_aged",   cx_s + 0.18, cy_s - 0.08, Z0 + 0.60, 0.055, 0.055, 0.03, segs=10, rot=(0, math.pi * 0.5, 0))
    hb.sphere("lantern_glow", cx_s + 0.19, cy_s + 0.10, Z0 + 0.64, 0.038, segs=8, rings=6)
    hb.box("iron_forged",  cx_s + 0.18, cy_s,        Z0 + 0.40, 0.025, 0.32, 0.025, bevel=0.004)
    # Heavy black insulated feeder cables curving from switchgear into stone yard!
    for ky in (-0.12, 0.08):
        hb.tube("iron_forged", hb.catmull_open([(cx_s, cy_s + ky, Z0 + 0.20), (cx_s - 0.18, cy_s + ky - 0.12, Z0 + 0.08), (tx + 0.22, ty + 0.35 + ky, Z0 + 0.04)], 4), radius=0.020, segs=6)

    # Materialize base mesh FIRST so BVHTree weathering snaps directly to masonry & brick!
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    mesh = bpy.data.meshes.new("Generator_Hero_Mesh")
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Generator_Hero", mesh)
    bpy.context.collection.objects.link(obj)

    # =========================================================================
    # F. UNIFIED WEATHERING: 3D CREEPING COASTAL IVY, STONE CRACKS, MOSS & FERNS!
    # =========================================================================
    dec = WeatheringDecorator(obj, mats)
    for pts_v, nh, sc_v, sd_v in (
        # Iconic creeping green coastal ivy cascading over front-right brick & quoin (Breakout 01!)
        ([(0.24, -1.33, 0.38), (0.18, -1.35, 1.05), (-0.08, -1.35, 1.56), (-0.34, -1.35, 1.72)], (0, -1, 0.2), 1.05, 401),
        ([(0.26, -1.25, 0.38), (0.28, -0.82, 0.92), (0.26, -0.35, 1.38)], (1, 0, 0.2), 0.98, 402),
        # Left weathered stone quoin & lower wall creeping ivy!
        ([(-1.60, -1.28, 0.38), (-1.62, -0.68, 0.88), (-1.62, -0.10, 1.28)], (-1, 0, 0.2), 1.02, 403),
        ([(-1.58,  1.45, 0.38), (-1.20,  1.52, 0.95), (-0.65,  1.52, 1.35)], (0, 1, 0.2), 0.98, 404),
        # Plinth front-left & front-right draping sea-wall vines
        ([(-1.82, -1.84, 0.08), (-1.25, -1.86, 0.22), (-0.75, -1.86, 0.32)], (0, -1, 0.25), 0.92, 405),
        ([( 1.84, -1.45, 0.08), ( 1.86, -0.75, 0.22), ( 1.86, -0.15, 0.32)], (1,  0, 0.25), 0.92, 406),
    ):
        dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

    for pa_c, pb_c, nh_c, w_c, sd_c in (
        ((-1.45, -1.86, 0.28), (-0.95, -1.86, 0.08), (0, -1, 0), 0.015, 421),
        (( 0.45, -1.86, 0.28), ( 1.15, -1.86, 0.09), (0, -1, 0), 0.015, 422),
        (( 1.86, -1.10, 0.28), ( 1.86, -0.35, 0.09), (1,  0, 0), 0.015, 423),
        ((-1.62,  0.35, 1.45), (-1.62,  0.95, 0.72), (-1, 0, 0), 0.014, 424),
    ):
        dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

    for mp_pt, mr, mnh, msd in (
        ((-1.65, -1.65, 0.34), 0.16, (0, 0, 1), 431),
        (( 1.62, -1.62, 0.34), 0.16, (0, 0, 1), 432),
        (( 1.62,  1.58, 0.34), 0.16, (0, 0, 1), 433),
        ((-1.65,  1.62, 0.34), 0.16, (0, 0, 1), 434),
    ):
        dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

    for fx_f, fy_f, fsc, fsd in (
        (-1.68, -1.62, 0.95, 441),
        ( 1.68, -1.62, 0.90, 442),
        ( 1.68,  1.55, 0.95, 443),
        (-1.68,  1.58, 0.92, 444),
    ):
        dec.fern_tuft(fx_f, fy_f, cz=Z0, scale=fsc, seed=fsd)
    dec.commit()

    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Beauty Renders & Single-Mesh .babylon Export
# ---------------------------------------------------------------------------
def bake_and_export_generator(obj, mats, tex_size=2048):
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
    it = bpy.data.images.new("Gen2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Gen512AO", ao_size,  ao_size,  alpha=False, float_buffer=True)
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

    pa = sw(alb, "generator-albedo.webp",   90, half=False)
    pn = sw(nrm, "generator-normal.webp",   92, half=False)
    ps = sw(spc, "generator-spec.webp",     86, half=True)
    pe = sw(emi, "generator-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Generator_Baked_2K_PBR")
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

    # Export single-mesh generator.babylon!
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
            "name": "generator_baked_hero", "id": "generator_baked_hero", "uniqueId": 7101,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("generator-albedo.webp"),
            "bumpTexture": ts("generator-normal.webp", 0.90),
            "specularTexture": ts("generator-spec.webp"),
            "emissiveTexture": ts("generator-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "generator_hero_baked", "id": "generator_hero_baked", "uniqueId": 7102, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "generator_baked_hero", "materialUniqueId": 7101,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "generator.babylon"), 'w', encoding='utf-8') as f:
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
    cd.ortho_scale = 6.2
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.85))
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-generator.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((5.4, -6.2, 4.5))
    co.rotation_euler = (Vector((0.0, 0.0, 2.05)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "generator_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((2.6, -4.1, 2.2))
    co.rotation_euler = (Vector((0.15, -0.55, 1.05)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "generator_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "generator.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[GENERATOR v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_generator(mats)
    bake_and_export_generator(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
