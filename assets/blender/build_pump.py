"""Hero Sector IV Building 5/8: 'Насосная станция' (pump -> pump-station.babylon, 2x2 tiles, v2 — Pure Neon AAA 2K PBR)
Coastal Flood Drainage & Sump Pump Station — Exact 1:1 Match to assets/concepts/pump-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic compasses — pure 1920s Mediterranean Industrial Noir + subtle maritime-Lovecraftian craft:
- A. Weathered 2x2 granite ashlar plinth (X, Y in [-1.92, +1.92], Z=0..0.34) carved around a recessed
     Sunken Drainage Sump Pit (Breakout 02) lined with damp mossy granite, dark shimmering turquoise water,
     beveled granite coping curb & heavy cast-bronze recessed drainage grate
- B. Aged coastal brick & rusticated granite-quoin Pump Hall (X in [-1.62, +0.04], Y in [-1.22, +1.56])
     with standing-seam oxidized verdigris-copper gable roof, louvered ridge roof monitor, iron roof vent stack,
     granite stepped gable coping, carved stone Ammonite spiral gable medallion (Breakout 03),
     wide granite arched portal with riveted dark-iron double doors & radiating transom, twin amber wall sconces
     with bronze tentacle-scroll brackets, and tall arched honey-amber mullioned factory windows
- C. Colossal Exposed Machinery Deck (Breakout 01): massive tarnished-brass & forged-iron 6-spoke Flywheel
     mounted on pillow-block drive shaft, Twin Vertical Cast-Copper/Brass Piston Pump Cylinders with riveted rings,
     bolted dome caps, pressure gauges & overhead articulated crank/walking-beam linkage, thick curved
     verdigris-copper suction & discharge manifold pipes with brass flanges plunging straight into the sump pit,
     3 spoked bronze gate-valve handwheels, steel access stairs & wrought-iron safety catwalk railings
- D. Unified BVHTree 3D Weathering: creeping green coastal ivy vines spilling over granite coping & sump walls,
     stone cracks, damp moss pads & coastal fern tufts
- 2K Cycles procedural PBR bake (pump-station-{albedo,normal,spec,emissive}.webp) -> 1 draw call pump-station.babylon + icon-pump.png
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

    # Weathered coastal granite plinth, paving, damp sump stone & carved trim
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.116, 0.112, 0.096), (0.246, 0.236, 0.204), (0.370, 0.354, 0.310), True,  0.86, 0.54),
        ("granite_paving", (0.110, 0.106, 0.092), (0.228, 0.218, 0.190), (0.348, 0.332, 0.292), False, 0.84, 0.44),
        ("granite_carved", (0.150, 0.142, 0.124), (0.300, 0.286, 0.250), (0.442, 0.422, 0.372), False, 0.78, 0.42),
        ("granite_wet",    (0.062, 0.072, 0.066), (0.132, 0.145, 0.130), (0.205, 0.218, 0.195), True,  0.54, 0.52),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=9.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.2
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.28, 0.28, 0.28)), (0.026, (1.0, 1.0, 1.0))])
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
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.05, (0.22, 0.35, 0.17)), (0.34, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.66
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # Aged Coastal Brick (tri-planar XY+Z Brick Texture with salt/soot weathering)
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
    brk.inputs['Color1'].default_value = (0.210, 0.092, 0.058, 1.0)
    brk.inputs['Color2'].default_value = (0.115, 0.054, 0.038, 1.0)
    brk.inputs['Mortar'].default_value = (0.178, 0.168, 0.148, 1.0)
    links.new(comb.outputs['Vector'], brk.inputs['Vector'])
    ng = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=8.0, rough=0.72, dist=0.32)
    gr = add_ramp(nodes, links, ng.outputs['Fac'], [(0.18, (0.56, 0.52, 0.48)), (0.55, (0.94, 0.90, 0.86)), (0.88, (1.12, 1.08, 1.02))])
    mb_c, mbf, mba, mbb, mbo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
    mbf.default_value = 0.82
    links.new(brk.outputs['Color'], mba)
    links.new(gr.outputs['Color'], mbb)
    links.new(mbo, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    add_bump(nodes, links, brk.outputs['Fac'], bsdf, strength=0.48, dist=0.014)

    # Oxidized Verdigris Copper (Roof, Roof Monitor & Suction/Discharge Pipe Manifolds)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=9.0, rough=0.68, dist=0.35)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=6.0, rough=0.72)
    mc, mcf, mca, mcb, mco = _make_mix(nodes, 'FLOAT')
    mcf.default_value = 0.36
    links.new(nc1.outputs['Fac'], mca)
    links.new(nc2.outputs['Fac'], mcb)
    rp = add_ramp(nodes, links, mco, [
        (0.18, (0.044, 0.122, 0.104)),
        (0.48, (0.114, 0.262, 0.222)),
        (0.76, (0.198, 0.378, 0.314)),
        (0.92, (0.258, 0.438, 0.364)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.40
    add_bump(nodes, links, mco, bsdf, strength=0.28, dist=0.012)

    # Aged Cast-Copper Cylinders (rich warm weathered copper with subtle green verdigris patina)
    m, nt, nodes, links, bsdf, tc = make_base("copper_aged")
    nc = add_noise(nodes, links, tc.outputs['Object'], 5.8, detail=8.0, rough=0.66, dist=0.28)
    rp = add_ramp(nodes, links, nc.outputs['Fac'], [
        (0.18, (0.145, 0.088, 0.052)),
        (0.50, (0.315, 0.158, 0.072)),
        (0.78, (0.465, 0.242, 0.112)),
        (0.92, (0.145, 0.245, 0.195)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.84
    bsdf.inputs['Roughness'].default_value = 0.34
    add_bump(nodes, links, nc.outputs['Fac'], bsdf, strength=0.26, dist=0.010)

    # Metals (Forged Cast Iron, Tarnished Brass, Bright Brass, Bronze, Brushed Steel Piston Rods)
    for mname, c0, c1, met, rough, b_str in (
        ("iron_forged",  (0.034, 0.038, 0.044), (0.102, 0.108, 0.118), 0.84, 0.48, 0.34),
        ("bronze_aged",  (0.142, 0.094, 0.046), (0.338, 0.228, 0.118), 0.84, 0.35, 0.28),
        ("brass_aged",   (0.242, 0.175, 0.066), (0.528, 0.396, 0.162), 0.88, 0.28, 0.22),
        ("brass_bright", (0.385, 0.288, 0.116), (0.765, 0.598, 0.265), 0.90, 0.22, 0.14),
        ("steel_piston", (0.280, 0.295, 0.312), (0.585, 0.605, 0.630), 0.92, 0.20, 0.10),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=7.0, rough=0.68, dist=0.18)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Shimmering Dark Turquoise Sump Drainage Water (deep murky coastal sump water)
    m, nt, nodes, links, bsdf, tc = make_base("sump_water")
    nw = add_noise(nodes, links, tc.outputs['Object'], 10.0, detail=7.0, rough=0.58, dist=0.42)
    rp = add_ramp(nodes, links, nw.outputs['Fac'], [
        (0.20, (0.014, 0.072, 0.088)),
        (0.55, (0.032, 0.155, 0.178)),
        (0.86, (0.078, 0.248, 0.268)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.08
    bsdf.inputs['Roughness'].default_value = 0.10
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.22, dist=0.008)

    # Cream Gauge Dial Face
    m, nt, nodes, links, bsdf, tc = make_base("dial_cream")
    bsdf.inputs['Base Color'].default_value = (0.76, 0.71, 0.58, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.24

    # Weathering Foliage Materials (wf_* standardized for WeatheringDecorator)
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

    # Warm Honey-Amber Lanterns, Arched Windows & Transom Glass
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculptural Industrial Pump Builder
# ---------------------------------------------------------------------------
class PumpBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.cur_part = 0
        self.part_layer = self.bm.faces.layers.int.new("anim_part")

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
                nf[self.part_layer] = self.cur_part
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

    def tube(self, mk, pts, radius=0.04, segs=12, closed=False, smooth=True):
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

    def catmull_open(self, ctrl, subdiv=6):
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

    def flange_ring(self, mk, center, tangent, r_pipe, thick=0.055, rim_extra=0.036, segs=14):
        """Bolted cast-brass pipe flange collar perpendicular to pipe tangent."""
        t = Vector(tangent).normalized()
        q = Vector((0, 0, 1)).rotation_difference(t)
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs,
                              radius1=r_pipe + rim_extra, radius2=r_pipe + rim_extra, depth=thick)
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=q.to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=Vector(center), verts=b2.verts)
        self._add(b2, mk, smooth=True)
        # Rivet bolt heads around flange perimeter
        ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        v = t.cross(u).normalized()
        for k in range(6):
            a = 2 * math.pi * k / 6.0
            bp = Vector(center) + (u * math.cos(a) + v * math.sin(a)) * (r_pipe + rim_extra * 0.65)
            self.sphere("iron_forged", bp.x, bp.y, bp.z, 0.014, segs=6, rings=4)

    def valve_wheel(self, cx, cy, cz, axis='Z', r=0.135, stem_h=0.14):
        """Spoked bronze industrial gate-valve handwheel with bonnet & vertical stem."""
        if axis == 'Z':
            self.cyl("brass_aged", cx, cy, cz - stem_h * 0.5, 0.044, 0.032, stem_h, segs=10)
            self.cyl("iron_forged", cx, cy, cz - stem_h * 0.82, 0.068, 0.058, 0.05, segs=10)
            rot = (0, 0, 0)
        elif axis == 'X':
            rot = (0, math.pi * 0.5, 0)
        else:
            rot = (math.pi * 0.5, 0, 0)
        rm = Euler(rot, 'XYZ').to_matrix()
        pts = [Vector((cx, cy, cz)) + rm @ Vector((math.cos(2 * math.pi * k / 16) * r,
                                                   math.sin(2 * math.pi * k / 16) * r, 0)) for k in range(16)]
        self.tube("bronze_aged", pts, radius=0.020, segs=7, closed=True)
        for k in range(5):
            a = 2 * math.pi * k / 5.0
            p_end = Vector((cx, cy, cz)) + rm @ Vector((math.cos(a) * r, math.sin(a) * r, 0))
            self.strut("brass_aged", (cx, cy, cz), p_end, radius=0.013, segs=6)
        self.sphere("brass_bright", cx, cy, cz, 0.032, segs=8, rings=6)

    def wall_sconce(self, wx, wy, wz, normal_dir=(0, -1)):
        nx, ny = normal_dir
        self.box("iron_forged", wx, wy, wz, 0.08, 0.08, 0.14, bevel=0.008)
        # Subtle bronze tentacle-scroll bracket curling under lantern
        scroll = []
        for k in range(9):
            t = k / 8.0
            rad_s = 0.045 * (1.0 - 0.55 * t)
            ang = t * 1.45 * math.pi
            scroll.append((wx + nx * (0.04 + t * 0.11 + math.sin(ang) * rad_s * 0.4),
                           wy + ny * (0.04 + t * 0.11 + math.sin(ang) * rad_s * 0.4),
                           wz - 0.06 - math.cos(ang) * rad_s * 0.6))
        self.tube("bronze_aged", scroll, radius=0.012, segs=6)
        lx, ly = wx + nx * 0.15, wy + ny * 0.15
        self.strut("iron_forged", (wx, wy, wz + 0.03), (lx, ly, wz + 0.03), radius=0.014, segs=6)
        self.cyl("verdigris_copper", lx, ly, wz + 0.06, 0.085, 0.020, 0.075, segs=6, smooth=False)
        self.cyl("lantern_glow", lx, ly, wz - 0.035, 0.050, 0.066, 0.125, segs=6, smooth=False)
        self.cyl("iron_forged", lx, ly, wz - 0.105, 0.024, 0.052, 0.035, segs=6, smooth=False)

    def ammonite_medallion(self, cx, cy, cz, normal_axis='Y', sign=-1.0, radius=0.22):
        """Carved stone circular Ammonite Spiral medallion (NO eyes, NO masonic symbols)."""
        if normal_axis == 'Y':
            rot = (math.pi * 0.5, 0, 0)
            self.cyl("granite_carved", cx, cy + sign * 0.02, cz, radius * 1.18, radius * 1.12, 0.09, segs=18, rot=rot)
            self.cyl("granite_wet", cx, cy + sign * 0.045, cz, radius * 0.90, radius * 0.90, 0.05, segs=18, rot=rot)
            pts = []
            for k in range(28):
                t = k / 27.0
                ang = t * 2.65 * math.pi + 0.4
                r = radius * (0.14 + 0.74 * t)
                pts.append((cx + math.cos(ang) * r, cy + sign * (0.065 + 0.018 * t), cz + math.sin(ang) * r))
            self.tube("granite_carved", pts, radius=lambda u: 0.014 + 0.032 * u, segs=7)
            # Subtle radial ammonite sutures
            for k in range(8):
                a = 0.5 + k * 0.72
                r0, r1 = radius * 0.35, radius * 0.76
                self.strut("granite_carved",
                           (cx + math.cos(a) * r0, cy + sign * 0.074, cz + math.sin(a) * r0),
                           (cx + math.cos(a) * r1, cy + sign * 0.074, cz + math.sin(a) * r1),
                           radius=0.011, segs=5)

    def arched_window(self, wx, wy, wz_bot, w=0.52, h=0.92, face='X+'):
        """Tall arched industrial window with granite voussoirs, sill, glowing glass & iron mullions."""
        arch_r = w * 0.5
        rect_h = h - arch_r
        z_spring = wz_bot + rect_h
        if face in ('X+', 'X-'):
            s = 1.0 if face == 'X+' else -1.0
            # Granite sill & jamb blocks
            self.box("granite_carved", wx + s * 0.05, wy, wz_bot - 0.045, 0.16, w + 0.16, 0.085, bevel=0.010)
            for dy in (-w * 0.5 - 0.045, w * 0.5 + 0.045):
                self.box("granite_carved", wx + s * 0.03, wy + dy, wz_bot + rect_h * 0.5, 0.11, 0.09, rect_h, bevel=0.009)
            # Radiating granite arch voussoirs
            n_v = 7
            for i in range(n_v):
                a = math.pi * (i + 0.5) / n_v
                vy = wy + math.cos(a) * (arch_r + 0.055)
                vz = z_spring + math.sin(a) * (arch_r + 0.055)
                is_key = (i == n_v // 2)
                self.box("granite_carved", wx + s * (0.042 if is_key else 0.03), vy, vz,
                         0.12 if is_key else 0.10, 0.10 if is_key else 0.085, 0.13 if is_key else 0.105,
                         rot=(a - math.pi * 0.5, 0, 0), bevel=0.008)
            # Glowing honey-amber glass recess (rect + arched fan)
            self.box("lantern_glow", wx + s * 0.006, wy, wz_bot + rect_h * 0.5, 0.04, w - 0.04, rect_h - 0.01, bevel=0.0)
            self.cyl("lantern_glow", wx + s * 0.006, wy, z_spring, arch_r - 0.02, arch_r - 0.02, 0.04,
                     segs=14, rot=(0, math.pi * 0.5, 0), smooth=False)
            # Dark iron mullion grid
            for dy in (-w * 0.17, w * 0.17):
                self.box("iron_forged", wx + s * 0.034, wy + dy, wz_bot + (h - 0.05) * 0.5, 0.024, 0.024, h - 0.06, bevel=0.003)
            for dz in (0.24, 0.50, rect_h):
                self.box("iron_forged", wx + s * 0.034, wy, wz_bot + dz, 0.024, w - 0.02, 0.024, bevel=0.003)
            # Iron arch rim
            apts = [(wx + s * 0.036, wy + math.cos(math.pi * k / 10) * (arch_r - 0.01),
                     z_spring + math.sin(math.pi * k / 10) * (arch_r - 0.01)) for k in range(11)]
            self.tube("iron_forged", apts, radius=0.015, segs=6)
        else:
            s = 1.0 if face == 'Y+' else -1.0
            self.box("granite_carved", wx, wy + s * 0.05, wz_bot - 0.045, w + 0.16, 0.16, 0.085, bevel=0.010)
            for dx in (-w * 0.5 - 0.045, w * 0.5 + 0.045):
                self.box("granite_carved", wx + dx, wy + s * 0.03, wz_bot + rect_h * 0.5, 0.09, 0.11, rect_h, bevel=0.009)
            n_v = 7
            for i in range(n_v):
                a = math.pi * (i + 0.5) / n_v
                vx = wx + math.cos(a) * (arch_r + 0.055)
                vz = z_spring + math.sin(a) * (arch_r + 0.055)
                is_key = (i == n_v // 2)
                self.box("granite_carved", vx, wy + s * (0.042 if is_key else 0.03), vz,
                         0.10 if is_key else 0.085, 0.12 if is_key else 0.10, 0.13 if is_key else 0.105,
                         rot=(0, math.pi * 0.5 - a, 0), bevel=0.008)
            self.box("lantern_glow", wx, wy + s * 0.006, wz_bot + rect_h * 0.5, w - 0.04, 0.04, rect_h - 0.01, bevel=0.0)
            self.cyl("lantern_glow", wx, wy + s * 0.006, z_spring, arch_r - 0.02, arch_r - 0.02, 0.04,
                     segs=14, rot=(math.pi * 0.5, 0, 0), smooth=False)
            for dx in (-w * 0.17, w * 0.17):
                self.box("iron_forged", wx + dx, wy + s * 0.034, wz_bot + (h - 0.05) * 0.5, 0.024, 0.024, h - 0.06, bevel=0.003)
            for dz in (0.24, 0.50, rect_h):
                self.box("iron_forged", wx, wy + s * 0.034, wz_bot + dz, w - 0.02, 0.024, 0.024, bevel=0.003)

    # ------------------------------------------------------------------
    # Build Complete Pump Station (2x2 Tiles)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(405)
        Z0 = 0.34

        # === A. 2x2 WEATHERED GRANITE PLINTH WITH SUNKEN SUMP PIT (Breakout 02!) ===
        # Sump pit hole sits in front-center/front-right: X in [0.06, 1.30], Y in [-1.66, -0.52]
        # Build surrounding masonry foundation in 4 solid segments around the recessed basin!
        # Left slab (X in [-1.92, 0.06], Y in [-1.92, 1.92])
        self.box("granite_plinth", -0.93, 0.0, 0.17, 1.98, 3.84, 0.34, bevel=0.014)
        # Rear-right slab behind pit (X in [0.06, 1.92], Y in [-0.52, 1.92])
        self.box("granite_plinth", 0.99, 0.70, 0.17, 1.86, 2.44, 0.34, bevel=0.014)
        # Right flank beside pit (X in [1.30, 1.92], Y in [-1.92, -0.52])
        self.box("granite_plinth", 1.61, -1.22, 0.17, 0.62, 1.40, 0.34, bevel=0.014)
        # Front lip ahead of pit (X in [0.06, 1.30], Y in [-1.92, -1.66])
        self.box("granite_plinth", 0.68, -1.79, 0.17, 1.24, 0.26, 0.34, bevel=0.014)

        # Sunken Sump Pit Interior: recessed wet stone floor, damp mossy pit walls, dark turquoise water & cast-bronze grate!
        pit_cx, pit_cy = 0.68, -1.09
        pit_w, pit_d = 1.24, 1.14
        self.box("granite_wet", pit_cx, pit_cy, 0.035, pit_w + 0.04, pit_d + 0.04, 0.07, bevel=0.004)
        # Damp mossy inner pit liner walls
        self.box("granite_wet", 0.08, pit_cy, 0.20, 0.06, pit_d, 0.30, bevel=0.005)
        self.box("granite_wet", 1.28, pit_cy, 0.20, 0.06, pit_d, 0.30, bevel=0.005)
        self.box("granite_wet", pit_cx, -0.54, 0.20, pit_w, 0.06, 0.30, bevel=0.005)
        self.box("granite_wet", pit_cx, -1.64, 0.20, pit_w, 0.06, 0.30, bevel=0.005)
        # Shimmering dark turquoise drainage water deep inside the sump basin!
        self.box("sump_water", pit_cx, pit_cy, 0.155, pit_w - 0.06, pit_d - 0.06, 0.03, bevel=0.0)
        # Raised beveled granite curb framing the sump pit (Breakout 02!)
        curb_z = Z0 + 0.055
        for bx, by, sx, sy in (
            (pit_cx, -1.69, pit_w + 0.22, 0.14),
            (pit_cx, -0.49, pit_w + 0.22, 0.14),
            (0.01,   pit_cy, 0.14, pit_d + 0.10),
            (1.35,   pit_cy, 0.14, pit_d + 0.10),
        ):
            self.box("granite_carved", bx, by, curb_z, sx, sy, 0.11, bevel=0.012)
        # Heavy recessed cast-bronze / dark-iron rectangular drainage grate (stout grid bars!)
        gz = Z0 + 0.04
        gw, gd = pit_w - 0.10, pit_d - 0.10
        # Outer grate frame
        self.box("bronze_aged", pit_cx, pit_cy - gd * 0.5 + 0.025, gz, gw, 0.052, 0.048, bevel=0.005)
        self.box("bronze_aged", pit_cx, pit_cy + gd * 0.5 - 0.025, gz, gw, 0.052, 0.048, bevel=0.005)
        self.box("bronze_aged", pit_cx - gw * 0.5 + 0.025, pit_cy, gz, 0.052, gd, 0.048, bevel=0.005)
        self.box("bronze_aged", pit_cx + gw * 0.5 - 0.025, pit_cy, gz, 0.052, gd, 0.048, bevel=0.005)
        # Intersecting stout grate bars (5 longitudinal + 4 transverse so water clearly gleams through!)
        for i in range(1, 6):
            gx = (pit_cx - gw * 0.5) + gw * (i / 6.0)
            self.box("iron_forged", gx, pit_cy, gz, 0.032, gd - 0.04, 0.042, bevel=0.004)
        for j in range(1, 5):
            gy = (pit_cy - gd * 0.5) + gd * (j / 5.0)
            self.box("iron_forged", pit_cx, gy, gz, gw - 0.04, 0.032, 0.042, bevel=0.004)

        # Rusticated granite perimeter ashlar blocks & curbstones around all 4 outer sides
        for i in range(8):
            x_b = -1.68 + i * 0.48
            for y_edge in (-1.92, 1.92):
                h_j = rng.uniform(-0.006, 0.006)
                self.box("granite_carved", x_b, y_edge, Z0 + 0.022 + h_j, 0.44, 0.15, 0.068, bevel=0.010)
                self.box("granite_plinth", x_b + rng.uniform(-0.01, 0.01), y_edge * 0.992, 0.17, 0.45, 0.08, 0.25, bevel=0.010)
        for j in range(7):
            y_b = -1.44 + j * 0.48
            for x_edge in (-1.92, 1.92):
                h_j = rng.uniform(-0.006, 0.006)
                self.box("granite_carved", x_edge, y_b, Z0 + 0.022 + h_j, 0.15, 0.44, 0.068, bevel=0.010)
                self.box("granite_plinth", x_edge * 0.992, y_b + rng.uniform(-0.01, 0.01), 0.17, 0.08, 0.45, 0.25, bevel=0.010)

        # Flagstone paving tiles across the front-left apron & right deck edge (skip sump pit!)
        for ix in range(7):
            for iy in range(7):
                fx = -1.56 + ix * 0.52
                fy = -1.56 + iy * 0.52
                if -0.10 < fx < 1.44 and -1.80 < fy < -0.36:
                    continue
                self.box("granite_paving", fx, fy, Z0 + 0.012 + rng.uniform(-0.004, 0.004),
                         0.47, 0.47, 0.032, bevel=0.007)

        # === B. AGED BRICK & GRANITE PUMP HALL (Rear-Left Massing) ===
        # Hall footprint: X in [-1.62, +0.02] (center -0.80, width 1.64), Y in [-1.22, +1.56] (center +0.17, length 2.78)
        hx, hy = -0.80, 0.17
        hw, hl = 1.64, 2.78
        z_eave = Z0 + 1.50   # 1.84
        z_ridge = Z0 + 2.22  # 2.56

        # Granite water-table plinth skirt around hall base
        self.box("granite_carved", hx, hy, Z0 + 0.13, hw + 0.08, hl + 0.08, 0.26, bevel=0.014)
        # Main aged brick hall body
        self.box("brick_aged", hx, hy, Z0 + 0.86, hw, hl, 1.30, bevel=0.008)

        # Stepped brick gable fill tucked cleanly inside granite rake coping (front Y=-1.22 & rear Y=+1.56)
        n_gb = 9
        for k in range(n_gb):
            f0 = k / float(n_gb)
            f1 = (k + 1) / float(n_gb)
            zc = z_eave + (z_ridge - z_eave) * ((f0 + f1) * 0.5) - 0.04
            sh = (z_ridge - z_eave) / n_gb + 0.015
            sw = hw * (1.0 - f1) * 0.90
            if sw > 0.08:
                self.box("brick_aged", hx, hy, zc, sw, hl - 0.04, sh, bevel=0.004)

        # Rusticated alternating granite corner quoins at all 4 hall corners
        for cx_q in (hx - hw * 0.5, hx + hw * 0.5):
            for cy_q in (hy - hl * 0.5, hy + hl * 0.5):
                for iz in range(7):
                    qz = Z0 + 0.30 + iz * 0.21
                    long_x = (iz % 2 == 0)
                    sx_q = 0.22 if long_x else 0.14
                    sy_q = 0.14 if long_x else 0.22
                    ox = -0.02 if cx_q < hx else 0.02
                    oy = -0.02 if cy_q < hy else 0.02
                    self.box("granite_carved", cx_q + ox, cy_q + oy, qz, sx_q, sy_q, 0.18, bevel=0.010)

        # Granite eaves cornice bands on both flanks
        for sx_e in (-1.0, 1.0):
            self.box("granite_carved", hx + sx_e * (hw * 0.5 + 0.04), hy, z_eave - 0.02, 0.14, hl + 0.14, 0.10, bevel=0.010)

        # Stepped Granite Gable Rake Coping on Front (-Y) and Rear (+Y) Gables
        roof_half_x = hw * 0.5 + 0.12
        roof_dx = roof_half_x
        roof_dz = z_ridge - z_eave + 0.06
        slope_len = math.hypot(roof_dx, roof_dz)
        slope_ang = math.atan2(roof_dz, roof_dx)
        for gy_p in (hy - hl * 0.5 - 0.02, hy + hl * 0.5 + 0.02):
            for sgn in (-1.0, 1.0):
                rx = hx + sgn * roof_dx * 0.5
                rz = z_eave + roof_dz * 0.5 - 0.02
                self.box("granite_carved", rx, gy_p, rz, slope_len + 0.08, 0.18, 0.13,
                         rot=(0, sgn * slope_ang, 0), bevel=0.012)
            # Peak granite cap block
            self.box("granite_carved", hx, gy_p, z_ridge + 0.05, 0.24, 0.20, 0.16, bevel=0.012)

        # Standing-Seam Oxidized Verdigris Copper Pitched Roof + Raised Battens
        roof_len_y = hl + 0.10
        for sgn in (-1.0, 1.0):
            rx = hx + sgn * (roof_dx * 0.5)
            rz = z_eave + roof_dz * 0.5 + 0.01
            self.box("verdigris_copper", rx, hy, rz, slope_len + 0.04, roof_len_y, 0.075,
                     rot=(0, sgn * slope_ang, 0), bevel=0.008)
            # Standing copper seam battens running down the roof slope
            for ib in range(9):
                by_s = hy - hl * 0.45 + ib * (hl * 0.90 / 8.0)
                self.box("bronze_aged", rx, by_s, rz + 0.036, slope_len, 0.028, 0.034,
                         rot=(0, sgn * slope_ang, 0), bevel=0.004)
        # Ridge cap bar
        self.box("verdigris_copper", hx, hy, z_ridge + 0.04, 0.16, roof_len_y, 0.08, bevel=0.008)

        # Raised Louvered Verdigris Roof Monitor / Ventilator (Breakout 03!)
        mon_y0, mon_y1 = -0.68, 1.02
        mon_cy = 0.5 * (mon_y0 + mon_y1)
        mon_len = mon_y1 - mon_y0
        mon_w = 0.62
        mon_zb = z_ridge - 0.10
        mon_zt = z_ridge + 0.36
        # Dark vent core + granite/iron corner posts
        self.box("void_dark", hx, mon_cy, 0.5 * (mon_zb + mon_zt), mon_w - 0.06, mon_len - 0.06, mon_zt - mon_zb, bevel=0.0)
        for sx_p in (-1.0, 1.0):
            for ip in range(5):
                py_p = mon_y0 + ip * (mon_len / 4.0)
                self.box("iron_forged", hx + sx_p * (mon_w * 0.5), py_p, 0.5 * (mon_zb + mon_zt),
                         0.045, 0.045, mon_zt - mon_zb, bevel=0.005)
            # Angled bronze/verdigris ventilation louver slats along both monitor flanks
            for il in range(5):
                lz = mon_zb + 0.08 + il * 0.065
                self.box("bronze_aged", hx + sx_p * (mon_w * 0.5 + 0.01), mon_cy, lz,
                         0.055, mon_len - 0.04, 0.022, rot=(0, sx_p * 0.45, 0), bevel=0.003)
        # End walls of monitor
        for ey in (mon_y0, mon_y1):
            self.box("verdigris_copper", hx, ey, 0.5 * (mon_zb + mon_zt), mon_w + 0.02, 0.05, mon_zt - mon_zb, bevel=0.006)
        # Monitor pitched verdigris roof
        for sgn in (-1.0, 1.0):
            self.box("verdigris_copper", hx + sgn * 0.21, mon_cy, mon_zt + 0.06,
                     0.46, mon_len + 0.16, 0.052, rot=(0, sgn * 0.34, 0), bevel=0.006)
        self.box("bronze_aged", hx, mon_cy, mon_zt + 0.13, 0.09, mon_len + 0.16, 0.05, bevel=0.006)

        # Small cylindrical riveted iron exhaust vent pipe with rain-cap on right rear roof slope (matches concept!)
        vx_s, vy_s = hx + 0.52, 1.10
        self.cyl("iron_forged", vx_s, vy_s, z_eave + 0.52, 0.075, 0.068, 0.62, segs=12)
        self.cyl("brass_aged", vx_s, vy_s, z_eave + 0.72, 0.084, 0.084, 0.04, segs=12)
        self.cyl("verdigris_copper", vx_s, vy_s, z_eave + 0.88, 0.135, 0.022, 0.085, segs=12)

        # === FRONT-LEFT GABLE ENTRANCE (Breakout 03: Granite Arch, Riveted Iron Doors, Ammonite Medallion & Sconces) ===
        door_x, door_y = hx, hy - hl * 0.5  # (-0.80, -1.22)
        door_w, door_h_rect = 0.72, 0.74
        arch_r = door_w * 0.5
        z_spring = Z0 + 0.08 + door_h_rect
        # Entry threshold stone step
        self.box("granite_carved", door_x, door_y - 0.14, Z0 + 0.04, door_w + 0.38, 0.30, 0.08, bevel=0.010)
        # Granite portal jamb piers
        for sgn in (-1.0, 1.0):
            self.box("granite_carved", door_x + sgn * (door_w * 0.5 + 0.075), door_y - 0.04,
                     Z0 + 0.08 + door_h_rect * 0.5, 0.15, 0.16, door_h_rect, bevel=0.012)
        # Radiating granite arch voussoirs + projecting nautilus/keystone crown
        n_dv = 9
        for i in range(n_dv):
            a = math.pi * (i + 0.5) / n_dv
            vx = door_x + math.cos(a) * (arch_r + 0.075)
            vz = z_spring + math.sin(a) * (arch_r + 0.075)
            is_key = (i == n_dv // 2)
            self.box("granite_carved", vx, door_y - (0.055 if is_key else 0.04), vz,
                     0.13 if is_key else 0.105, 0.17 if is_key else 0.14, 0.18 if is_key else 0.14,
                     rot=(0, math.pi * 0.5 - a, 0), bevel=0.010)
        # Recessed riveted dark-iron double doors (proud of transom plane so fanlight ONLY glows above z_spring!)
        self.box("iron_forged", door_x, door_y - 0.012, Z0 + 0.08 + door_h_rect * 0.5, door_w, 0.075, door_h_rect, bevel=0.005)
        # Vertical door seam, bolted straps & twin brass ring handles
        self.box("void_dark", door_x, door_y - 0.052, Z0 + 0.08 + door_h_rect * 0.5, 0.022, 0.018, door_h_rect - 0.02, bevel=0.0)
        for hz in (Z0 + 0.24, Z0 + 0.54, Z0 + 0.78):
            self.box("bronze_aged", door_x, door_y - 0.054, hz, door_w - 0.06, 0.026, 0.042, bevel=0.004)
        for sgn in (-1.0, 1.0):
            self.sphere("brass_bright", door_x + sgn * 0.075, door_y - 0.070, Z0 + 0.48, 0.028, segs=8, rings=6)
        # Glowing arched fanlight transom strictly above z_spring with radiating iron bars
        self.cyl("lantern_glow", door_x, door_y + 0.028, z_spring, arch_r - 0.02, arch_r - 0.02, 0.036,
                 segs=16, rot=(math.pi * 0.5, 0, 0), smooth=False)
        self.box("iron_forged", door_x, door_y - 0.028, z_spring, door_w + 0.04, 0.06, 0.046, bevel=0.005)
        for k in range(1, 5):
            a = math.pi * k / 5.0
            self.strut("iron_forged", (door_x, door_y - 0.012, z_spring),
                       (door_x + math.cos(a) * (arch_r - 0.01), door_y - 0.012, z_spring + math.sin(a) * (arch_r - 0.01)),
                       radius=0.014, segs=5)
        # Carved Stone Ammonite Spiral Medallion in brick gable above arch (Breakout 03 — NO eyes!)
        self.ammonite_medallion(door_x, door_y, z_eave + 0.16, normal_axis='Y', sign=-1.0, radius=0.18)
        # Twin flanking amber wall sconces with bronze tentacle-scroll brackets
        self.wall_sconce(door_x - 0.60, door_y - 0.01, Z0 + 0.88, normal_dir=(0, -1))
        self.wall_sconce(door_x + 0.60, door_y - 0.01, Z0 + 0.88, normal_dir=(0, -1))

        # === ARCHED GLOWING INDUSTRIAL WINDOWS ON HALL WALLS ===
        # +X side wall facing machinery deck: two tall arched windows flanking the giant flywheel!
        self.arched_window(hx + hw * 0.5, -0.78, Z0 + 0.42, w=0.46, h=0.92, face='X+')
        self.arched_window(hx + hw * 0.5,  1.06, Z0 + 0.42, w=0.46, h=0.92, face='X+')
        # -X outer brick wall: two arched windows so left side looks rich in 360° orbit
        self.arched_window(hx - hw * 0.5, -0.52, Z0 + 0.42, w=0.48, h=0.92, face='X-')
        self.arched_window(hx - hw * 0.5,  0.86, Z0 + 0.42, w=0.48, h=0.92, face='X-')
        # +Y rear wall: central arched window
        self.arched_window(hx, hy + hl * 0.5, Z0 + 0.48, w=0.52, h=0.88, face='Y+')

        # === C. COLOSSAL EXPOSED MACHINERY DECK (Breakout 01!) ===
        # Raised granite machinery plinth platform on right half (X in [0.06, 1.72], Y in [-0.22, 1.54], top Z = 0.56)
        deck_z = Z0 + 0.22  # 0.56
        self.box("granite_carved", 0.90, 0.66, Z0 + 0.11, 1.66, 1.76, 0.22, bevel=0.014)
        # Cast-iron machinery bedplate under flywheel & cylinders
        self.box("iron_forged", 0.84, 0.52, deck_z + 0.028, 1.38, 1.44, 0.056, bevel=0.008)

        # 1. COLOSSAL EXPOSED TARNISHED-BRASS / CAST-IRON SPOKED FLYWHEEL (mounted right next to +X wall!)
        fw_x, fw_y, fw_z = 0.25, 0.18, 1.24
        fw_r = 0.72
        # Recessed iron flywheel guard trough at base (static part 0)
        self.cur_part = 0
        self.box("iron_forged", fw_x, fw_y, deck_z + 0.08, 0.28, 1.10, 0.16, bevel=0.008)
        # Spinning Flywheel Assembly (part 1 -> pump-flywheel.babylon pivoted at (0.25, 0.18, 1.24)!)
        self.cur_part = 1
        rim_pts = [(fw_x, fw_y + math.cos(2 * math.pi * k / 32) * fw_r,
                    fw_z + math.sin(2 * math.pi * k / 32) * fw_r) for k in range(32)]
        self.tube("brass_aged", rim_pts, radius=0.082, segs=12, closed=True)
        rim_in = [(fw_x, fw_y + math.cos(2 * math.pi * k / 32) * (fw_r - 0.075),
                   fw_z + math.sin(2 * math.pi * k / 32) * (fw_r - 0.075)) for k in range(32)]
        self.tube("iron_forged", rim_in, radius=0.042, segs=8, closed=True)
        for k in range(6):
            a = 2 * math.pi * k / 6.0 + 0.26
            p_in = (fw_x, fw_y + math.cos(a) * 0.15, fw_z + math.sin(a) * 0.15)
            p_out = (fw_x, fw_y + math.cos(a) * (fw_r - 0.07), fw_z + math.sin(a) * (fw_r - 0.07))
            self.strut("iron_forged", p_in, p_out, radius=0.044, segs=8)
            p_mid = (fw_x, fw_y + math.cos(a) * 0.42, fw_z + math.sin(a) * 0.42)
            self.sphere("brass_aged", p_mid[0], p_mid[1], p_mid[2], 0.048, sx=1.1, sy=0.8, sz=0.8, segs=8, rings=6)
        self.cyl("bronze_aged", fw_x, fw_y, fw_z, 0.19, 0.19, 0.22, segs=18, rot=(0, math.pi * 0.5, 0))
        self.cyl("brass_bright", fw_x + 0.11, fw_y, fw_z, 0.11, 0.09, 0.06, segs=14, rot=(0, math.pi * 0.5, 0))
        self.cur_part = 0
        # Drive shaft spanning from brick wall (X=0.02) through flywheel to outer pillow-block bearing (X=0.54)
        self.cyl("steel_piston", 0.28, fw_y, fw_z, 0.058, 0.058, 0.58, segs=14, rot=(0, math.pi * 0.5, 0))
        # Heavy cast-iron A-frame pillow-block pedestal supporting the outer shaft end
        self.box("iron_forged", 0.52, fw_y, deck_z + 0.34, 0.16, 0.28, 0.68, bevel=0.010)
        self.cyl("bronze_aged", 0.52, fw_y, fw_z, 0.10, 0.10, 0.18, segs=12, rot=(0, math.pi * 0.5, 0))

        # 2. TWIN VERTICAL CAST-COPPER / TARNISHED-BRASS PISTON PUMP CYLINDERS (Breakout 01!)
        # Positioned along the open right deck at Y = +0.02 and Y = +0.86 (both X = 0.94) so BOTH shine clearly!
        cyl_coords = [(0.92, 0.04), (0.98, 0.88)]
        piston_top_z = deck_z + 1.32  # 1.88
        for idx_c, (cx_p, cy_p) in enumerate(cyl_coords):
            r_cyl = 0.245
            # Heavy cast-iron octagonal base pedestal + flange
            self.cyl("iron_forged", cx_p, cy_p, deck_z + 0.10, r_cyl + 0.085, r_cyl + 0.055, 0.16, segs=8, smooth=False)
            self.cyl("brass_aged",  cx_p, cy_p, deck_z + 0.20, r_cyl + 0.048, r_cyl + 0.048, 0.05, segs=18)
            # Main vertical riveted cast-copper pressure cylinder casing
            self.cyl("copper_aged", cx_p, cy_p, deck_z + 0.60, r_cyl, r_cyl, 0.78, segs=22)
            # Riveted bronze clamping bands & bolt heads around cylinder
            for bz in (deck_z + 0.34, deck_z + 0.60, deck_z + 0.86, deck_z + 0.99):
                self.cyl("brass_aged", cx_p, cy_p, bz, r_cyl + 0.024, r_cyl + 0.024, 0.044, segs=20)
                for kb in range(8):
                    ba = 2 * math.pi * kb / 8.0
                    self.sphere("iron_forged", cx_p + math.cos(ba) * (r_cyl + 0.028),
                                cy_p + math.sin(ba) * (r_cyl + 0.028), bz, 0.014, segs=6, rings=4)
            # Domed bronze cylinder head + upper brass stuffing-box gland
            self.sphere("bronze_aged", cx_p, cy_p, deck_z + 1.00, r_cyl * 0.96, sx=1, sy=1, sz=0.48, segs=18, rings=10)
            self.cyl("brass_bright", cx_p, cy_p, deck_z + 1.15, 0.092, 0.072, 0.14, segs=14)
            # Gleaming vertical steel piston rod rising to overhead crosshead!
            rod_top = piston_top_z - (0.08 if idx_c == 0 else -0.06)
            self.cyl("steel_piston", cx_p, cy_p, 0.5 * (deck_z + 1.18 + rod_top), 0.036, 0.036, rod_top - (deck_z + 1.18), segs=12)
            self.box("bronze_aged", cx_p, cy_p, rod_top, 0.14, 0.14, 0.11, bevel=0.010)
            # Side-mounted brass pressure dial gauge (facing +X / -Y so visible in close-up!)
            gx_d = cx_p + 0.25
            gy_d = cy_p - 0.14
            gz_d = deck_z + 0.76
            self.strut("brass_aged", (cx_p + 0.18, cy_p - 0.08, gz_d), (gx_d, gy_d, gz_d), radius=0.018, segs=6)
            self.cyl("brass_bright", gx_d, gy_d, gz_d, 0.072, 0.072, 0.038, segs=14, rot=(math.pi * 0.5, 0, -0.55))
            self.cyl("dial_cream", gx_d + 0.012, gy_d - 0.018, gz_d, 0.056, 0.056, 0.018, segs=14, rot=(math.pi * 0.5, 0, -0.55))
            # Thin copper oil-bypass tube looping along cylinder flank
            oil_pts = self.catmull_open([
                (cx_p - 0.24, cy_p - 0.08, deck_z + 0.34),
                (cx_p - 0.32, cy_p - 0.12, deck_z + 0.62),
                (cx_p - 0.22, cy_p - 0.08, deck_z + 0.92),
            ], subdiv=4)
            self.tube("brass_aged", oil_pts, radius=0.016, segs=6)

        # Overhead Articulated Walking-Beam / Crank-Rocker Linkage (connecting flywheel to twin piston crossheads!)
        st_x, st_y = 0.62, 0.46
        st_top = deck_z + 1.46
        # Cast-iron twin A-frame stanchion legs
        self.strut("iron_forged", (st_x - 0.08, st_y - 0.32, deck_z + 0.05), (st_x, st_y, st_top), radius=0.044, segs=8)
        self.strut("iron_forged", (st_x - 0.08, st_y + 0.32, deck_z + 0.05), (st_x, st_y, st_top), radius=0.044, segs=8)
        self.strut("iron_forged", (st_x + 0.10, st_y, deck_z + 0.05), (st_x, st_y, st_top), radius=0.038, segs=8)
        self.cyl("brass_aged", st_x, st_y, st_top, 0.085, 0.085, 0.22, segs=12, rot=(0, math.pi * 0.5, 0))
        # Overhead bronze/iron walking rocker beam spanning between cylinder 1 & cylinder 2 crossheads
        c1_top = (cyl_coords[0][0], cyl_coords[0][1], piston_top_z - 0.08)
        c2_top = (cyl_coords[1][0], cyl_coords[1][1], piston_top_z + 0.06)
        self.strut("iron_forged", c1_top, c2_top, radius=0.052, segs=8)
        self.strut("brass_aged", (st_x, st_y, st_top), (0.95, 0.46, piston_top_z - 0.01), radius=0.046, segs=8)
        # Diagonal drive brace anchored from outer pillow-block bearing to rocker stanchion (clears spinning flywheel!)
        self.strut("steel_piston", (0.52, fw_y, fw_z), (st_x, st_y, st_top), radius=0.032, segs=8)
        self.sphere("brass_bright", 0.52, fw_y, fw_z, 0.055, segs=8, rings=6)

        # 3. CURVED VERDIGRIS-COPPER SUCTION & DISCHARGE PIPE MANIFOLDS + SPOKED VALVE WHEELS!
        r_pipe = 0.102

        # Front Suction Pipe 1: Sweeps forward from Cylinder 1 base straight down into the Sunken Sump Pit!
        suct1_ctrl = [
            (0.92, -0.18, deck_z + 0.26),
            (0.84, -0.52, deck_z + 0.28),
            (0.76, -0.74, deck_z + 0.06),
            (0.76, -0.78, 0.12),
        ]
        suct1_pts = self.catmull_open(suct1_ctrl, subdiv=6)
        self.tube("verdigris_copper", suct1_pts, radius=r_pipe, segs=14)
        self.flange_ring("brass_aged", (0.92, -0.22, deck_z + 0.26), (0, -1, 0), r_pipe)
        self.flange_ring("brass_aged", (0.82, -0.56, deck_z + 0.24), (0, -0.9, -0.45), r_pipe)
        self.valve_wheel(0.86, -0.42, deck_z + 0.56, axis='Z', r=0.145, stem_h=0.18)

        # Front Suction Pipe 2: Sweeps forward-left around Cylinder 1 from Cylinder 2 into the Sump Pit!
        suct2_ctrl = [
            (0.76,  0.76, deck_z + 0.24),
            (0.56,  0.34, deck_z + 0.22),
            (0.52, -0.28, deck_z + 0.24),
            (0.46, -0.66, deck_z + 0.04),
            (0.46, -0.72, 0.12),
        ]
        suct2_pts = self.catmull_open(suct2_ctrl, subdiv=5)
        self.tube("verdigris_copper", suct2_pts, radius=r_pipe * 0.92, segs=12)
        self.flange_ring("brass_aged", (0.52, -0.26, deck_z + 0.24), (0, -1, 0), r_pipe * 0.92)
        self.valve_wheel(0.52, -0.22, deck_z + 0.52, axis='Z', r=0.130, stem_h=0.16)

        # Right Discharge Manifold Elbow 1 (from Cylinder 1 curving +X into bolted deck sump flange!)
        dis1_ctrl = [
            (1.14, 0.04, deck_z + 0.26),
            (1.44, 0.04, deck_z + 0.26),
            (1.56, 0.04, deck_z + 0.12),
            (1.56, 0.04, deck_z - 0.02),
        ]
        self.tube("verdigris_copper", self.catmull_open(dis1_ctrl, subdiv=5), radius=r_pipe, segs=14)
        self.flange_ring("brass_aged", (1.24, 0.04, deck_z + 0.26), (1, 0, 0), r_pipe)
        self.flange_ring("iron_forged", (1.56, 0.04, deck_z + 0.02), (0, 0, 1), r_pipe, thick=0.07, rim_extra=0.05)

        # Right Discharge Manifold Elbow 2 (from Cylinder 2 curving +X into bolted deck sump flange!)
        dis2_ctrl = [
            (1.20, 0.88, deck_z + 0.26),
            (1.48, 0.88, deck_z + 0.26),
            (1.58, 0.88, deck_z + 0.12),
            (1.58, 0.88, deck_z - 0.02),
        ]
        self.tube("verdigris_copper", self.catmull_open(dis2_ctrl, subdiv=5), radius=r_pipe, segs=14)
        self.flange_ring("brass_aged", (1.30, 0.88, deck_z + 0.26), (1, 0, 0), r_pipe)
        self.flange_ring("iron_forged", (1.58, 0.88, deck_z + 0.02), (0, 0, 1), r_pipe, thick=0.07, rim_extra=0.05)
        self.valve_wheel(1.36, 0.88, deck_z + 0.56, axis='Z', r=0.140, stem_h=0.18)

        # Twin cross-connecting brass equalizer pipe between the two cylinders!
        self.cyl("verdigris_copper", 0.95, 0.46, deck_z + 0.28, 0.088, 0.088, 0.54, segs=12, rot=(math.pi * 0.5, 0, 0))
        self.flange_ring("brass_aged", (0.95, 0.46, deck_z + 0.28), (0, 1, 0), 0.088)

        # 4. WROUGHT-IRON CATWALK RAILINGS & STEEL MAINTENANCE STAIRS (matches pump-spec.png!)
        rail_h = 0.52
        # Right perimeter safety railing along X = +1.74 (Y from -0.20 to +1.52)
        rail_posts_r = [(1.74, -0.18), (1.74, 0.36), (1.74, 0.94), (1.74, 1.52)]
        for rx, ry in rail_posts_r:
            self.cyl("iron_forged", rx, ry, deck_z + rail_h * 0.5, 0.022, 0.022, rail_h, segs=6)
            self.sphere("brass_aged", rx, ry, deck_z + rail_h + 0.015, 0.030, segs=7, rings=5)
        for rz_off in (rail_h, rail_h * 0.52):
            self.strut("iron_forged", (1.74, -0.18, deck_z + rz_off), (1.74, 1.52, deck_z + rz_off), radius=0.018, segs=6)
        # Rear perimeter safety railing along Y = +1.52 (X from 0.22 to 1.74)
        for rx in (0.24, 0.74, 1.24):
            self.cyl("iron_forged", rx, 1.52, deck_z + rail_h * 0.5, 0.022, 0.022, rail_h, segs=6)
            self.sphere("brass_aged", rx, 1.52, deck_z + rail_h + 0.015, 0.030, segs=7, rings=5)
        for rz_off in (rail_h, rail_h * 0.52):
            self.strut("iron_forged", (0.24, 1.52, deck_z + rz_off), (1.74, 1.52, deck_z + rz_off), radius=0.018, segs=6)
        # Front-right short railing return alongside sump pit edge (X from 1.44 to 1.74 at Y = -0.18)
        self.cyl("iron_forged", 1.44, -0.18, deck_z + rail_h * 0.5, 0.022, 0.022, rail_h, segs=6)
        self.sphere("brass_aged", 1.44, -0.18, deck_z + rail_h + 0.015, 0.030, segs=7, rings=5)
        for rz_off in (rail_h, rail_h * 0.52):
            self.strut("iron_forged", (1.44, -0.18, deck_z + rz_off), (1.74, -0.18, deck_z + rz_off), radius=0.018, segs=6)

        # Short riveted steel maintenance step-stairs stepping up to the flywheel deck on the front-left of machinery!
        for ist in range(3):
            sz_t = Z0 + 0.07 + ist * 0.072
            sy_t = -0.44 + ist * 0.11
            self.box("iron_forged", 0.22, sy_t, sz_t, 0.34, 0.11, 0.032, bevel=0.004)
        for sx_st in (0.06, 0.38):
            self.strut("iron_forged", (sx_st, -0.48, Z0 + 0.02), (sx_st, -0.18, deck_z + 0.02), radius=0.022, segs=6)
            self.strut("iron_forged", (sx_st, -0.48, Z0 + 0.44), (sx_st, -0.18, deck_z + 0.44), radius=0.016, segs=6)
            self.cyl("iron_forged", sx_st, -0.48, Z0 + 0.23, 0.016, 0.016, 0.42, segs=6)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("PumpStationMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("PumpStation", me)
        bpy.context.collection.objects.link(obj)

        # === D. UNIFIED 3D WEATHERING & COASTAL FOLIAGE (BVHTree Ivy, Cracks, Moss & Ferns!) ===
        Z0 = 0.34
        dec = WeatheringDecorator(obj, mats)
        for pts_v, nh, sc_v, sd_v in (
            # Creeping coastal ivy spilling down front-right granite corner by sump pit & front-left stone corner
            ([(1.92, -1.32, 0.35), (1.93, -1.05, 0.22), (1.92, -0.72, 0.08)], (1, 0, 0.2), 1.05, 501),
            ([(1.42, -1.92, 0.35), (1.68, -1.93, 0.22), (1.88, -1.86, 0.09)], (0, -1, 0.2), 1.00, 502),
            ([(-1.74, -1.92, 0.35), (-1.45, -1.93, 0.20), (-1.18, -1.91, 0.08)], (0, -1, 0.2), 0.96, 503),
            # Ivy climbing the brick corner between the entrance wall and machinery deck
            ([(0.03, -1.16, 0.38), (0.04, -1.04, 0.78), (0.04, -0.92, 1.18), (0.03, -0.78, 1.48)], (1, 0, 0.15), 0.96, 504),
            ([(-1.63, 0.38, 0.38), (-1.64, 0.54, 0.82), (-1.63, 0.72, 1.24)], (-1, 0, 0.15), 0.92, 505),
        ):
            dec.snapped_ivy_vine(pts_v, normal_hint=nh, leaf_scale=sc_v, seed=sd_v)

        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.92, -0.58, 0.26), (-1.92, -0.26, 0.08), (-1, 0, 0), 0.014, 521),
            (( 1.92, -1.48, 0.26), ( 1.92, -1.14, 0.08), ( 1, 0, 0), 0.014, 522),
            (( 0.38, -1.92, 0.26), ( 0.72, -1.92, 0.08), ( 0,-1, 0), 0.014, 523),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)

        for mp_pt, mr, mnh, msd in (
            (( 1.35, -1.68, Z0 + 0.10), 0.15, (0, 0, 1), 531),
            (( 0.01, -1.66, Z0 + 0.10), 0.14, (0, 0, 1), 532),
            (( 1.35, -0.50, Z0 + 0.10), 0.13, (0, 0, 1), 533),
            ((-1.72, -1.65, Z0 + 0.02), 0.16, (0, 0, 1), 534),
            (( 1.72,  1.65, Z0 + 0.02), 0.15, (0, 0, 1), 535),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)

        for fx_f, fy_f, fsc, fsd in (
            (-1.74, -1.72, 0.86, 541),
            ( 1.72, -1.72, 0.84, 542),
            (-1.74,  1.72, 0.88, 543),
        ):
            dec.fern_tuft(fx_f, fy_f, cz=Z0, scale=fsc, seed=fsd)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, Single-Mesh pump-station.babylon Export & Renders
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    pb = PumpBuilder(mats)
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
    it = bpy.data.images.new("Pump2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Pump512AO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    # Zero Metallic temporarily during DIFFUSE bake so brass/copper/iron retain rich metallic albedo!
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

    # AO pass baked at 512 with 5 local samples + 3x3 blur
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

    pa = sw(alb, "pump-station-albedo.webp",   90, half=False)
    pn = sw(nrm, "pump-station-normal.webp",   92, half=False)
    ps = sw(spc, "pump-station-spec.webp",     86, half=True)
    pe = sw(emi, "pump-station-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("PumpStation_Baked_2K_PBR")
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

    # Export static pump-station.babylon (part 0) + live spinning pump-flywheel.babylon (part 1)!
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    part_attr = me.attributes.get("anim_part")

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}

    def export_part(part_id, out_name, mesh_name, uid_base, pivot_b=(0.0, 0.0, 0.0)):
        px0, py0, pz0 = pivot_b[0], pivot_b[2], pivot_b[1]
        pl, nl, ul, il = [], [], [], []
        vm = {}
        for tri in me.loop_triangles:
            pid = int(part_attr.data[tri.polygon_index].value) if part_attr else 0
            if pid != part_id:
                continue
            vo = []
            for li in tri.loops:
                lp = me.loops[li]
                v = me.vertices[lp.vertex_index]
                wp = mw @ v.co
                px, py, pz = round(float(wp.x) - px0, 4), round(float(wp.z) - py0, 4), round(float(wp.y) - pz0, 4)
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
        bd = {
            "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
            "materials": [{
                "name": f"{mesh_name}_mat", "id": f"{mesh_name}_mat", "uniqueId": uid_base,
                "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
                "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
                "invertNormalMapX": False, "invertNormalMapY": False,
                "diffuseTexture": ts("pump-station-albedo.webp"),
                "bumpTexture": ts("pump-station-normal.webp", 0.90),
                "specularTexture": ts("pump-station-spec.webp"),
                "emissiveTexture": ts("pump-station-emissive.webp", 1.0),
            }],
            "meshes": [{
                "name": mesh_name, "id": mesh_name, "uniqueId": uid_base + 1, "type": "Mesh",
                "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
                "isEnabled": True, "isVisible": True, "pickable": (part_id == 0), "receiveShadows": True, "visibility": 1,
                "materialId": f"{mesh_name}_mat", "materialUniqueId": uid_base,
                "positions": pl, "normals": nl, "uvs": ul, "indices": il,
                "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
            }],
            "lights": [], "cameras": [],
        }
        with open(os.path.join(MODELS_DIR, out_name), 'w', encoding='utf-8') as f:
            json.dump(bd, f, separators=(',', ':'))
        return pl, il

    pl, il = export_part(0, "pump-station.babylon",  "pump_station_hero_baked", 7501, (0.0, 0.0, 0.0))
    export_part(1, "pump-flywheel.babylon", "pump_flywheel_baked",     7511, (0.25, 0.18, 1.24))
    ev.to_mesh_clear()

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
    cd.ortho_scale = 5.6
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.38))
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-pump.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((4.8, -5.4, 3.8))
    co.rotation_euler = (Vector((0.02, -0.05, 1.25)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "pump_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((3.1, -3.4, 2.35))
    co.rotation_euler = (Vector((0.72, -0.15, 0.92)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "pump_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "pump.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[PUMP v2 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
