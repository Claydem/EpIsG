"""Hero Vintage Riviera Bathing Cove & Cabana 'Пляжная зона' (beach, 2x2 tiles, v1)
Exact 1:1 Match to assets/concepts/beach-spec.png!

Pure 1920s Mediterranean Noir + Lovecraftian coastal horror aesthetic
(ZERO All-Seeing Eyes, ZERO Masonic compasses!):
- A. L-shaped weathered granite promenade (X, Y in [-1.94, +1.94], Z=0..0.72) with
     damp mossy skirt, staggered ashlar retaining walls, coping rim, granite flagstones,
     individual weathered boardwalk timber planks on right wing, wrought-iron railings & piers
- B. Sculpted sloping damp ochre sand cove (28x24 grid, sealed cutaway diorama walls down to Z=0)
     meeting deep abyssal coastal teal-emerald tidewater (26x14 grid, shore-to-deep gradient,
     gentle ripples, sealed cutaway walls) & organic frothy seafoam ribbons
- C. Breakout 01: Vintage dark-teak bathing cabana with paneled sides, twin louvered slatted doors,
     recessed arched vestibule with inner lifebuoy, faded navy/cream striped awning with scalloped
     valance & gussets, standing-seam verdigris copper bellcast hipped roof with brass cresting
     & urn finials, hanging brass ship's bell, side lifebuoy & warm flanking lanterns
- D. Breakout 02: 4 pitched varnished-teak loungers seated flush on sand_z(x,y) with cream
     mattresses & head bolsters, 2 teak side tables with tumblers, and 2 tilted octagonal
     8-gore striped parasols (navy/cream & burgundy/cream) with ribs & brass finials
- E. Breakout 03: Half-buried tilted carved eldritch granite stele with 3D kraken/cephalopod
     bas-relief & 6 curling suction-cup tentacles, giant ribbed spiral nautilus shell,
     craggy wet basalt boulders, barnacled rusted iron anchor with 22+ barnacles & 14-link chain
- F. Back-right mossy rockery with 5 coastal fern rosettes & 2 sculpted leaning fan palms
     (ringed tapered trunks, 12 arched V-creased fronds each & coconuts)
- 2K Cycles procedural PBR bake (beach-zone-{albedo,normal,spec,emissive}.webp) -> 1 draw call
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 0. Terrain & Shoreline Height Functions (shared across ALL props!)
# ---------------------------------------------------------------------------
def shore_y(x):
    return -0.80 + 0.14 * math.sin(x * 1.45) - 0.06 * math.cos(x * 2.3)


def sand_z(x, y):
    ys = shore_y(x)
    # Gentle natural beach slope from retaining wall down into shallow seabed
    if y >= ys:
        t = max(0.0, min(1.0, (y - ys) / max(0.25, 0.18 - ys)))
        z = 0.255 + 0.185 * (t ** 0.90)
    else:
        t = max(0.0, min(1.0, (ys - y) / max(0.25, ys + 1.94)))
        z = 0.255 - 0.175 * (t ** 0.78)
    # Subtle natural micro-undulation across sand
    z += 0.012 * math.sin(x * 3.1 + 0.6) * math.cos(y * 2.7 - 0.3)
    return z


def water_z(x, y):
    return 0.272 + 0.012 * math.sin(x * 4.2 + y * 5.0) + 0.008 * math.cos(x * 6.5 - y * 3.8)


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
        tc.location = (-1300, 0)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.36, dist=0.014):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Warm Mediterranean Golden Travertine-Sandstone & Coastal Stone Variants
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("granite_plinth", (0.172, 0.144, 0.100), (0.325, 0.276, 0.198), (0.455, 0.396, 0.296), True,  0.86, 0.54),
        ("granite_paving", (0.158, 0.134, 0.096), (0.298, 0.256, 0.188), (0.422, 0.370, 0.280), True,  0.84, 0.46),
        ("granite_carved", (0.196, 0.166, 0.118), (0.358, 0.308, 0.228), (0.492, 0.432, 0.334), False, 0.80, 0.40),
        ("basalt_wet",     (0.068, 0.066, 0.056), (0.145, 0.140, 0.118), (0.238, 0.226, 0.190), True,  0.42, 0.62),
        ("granite_moss",   (0.052, 0.138, 0.038), (0.118, 0.242, 0.064), (0.205, 0.335, 0.102), True,  0.88, 0.60),
        ("stele_stone",    (0.092, 0.118, 0.088), (0.188, 0.218, 0.168), (0.285, 0.306, 0.246), True,  0.76, 0.56),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=10.0, rough=0.68, dist=0.26)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 10.0
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.34
        links.new(nb.outputs['Fac'], mf.inputs['A'])
        links.new(nf.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.85, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            nm_z = add_noise(nodes, links, tc.outputs['Object'], 5.2, detail=6.0, rough=0.65)
            zadd = nodes.new('ShaderNodeMath')
            zadd.operation = 'ADD'
            links.new(sep.outputs['Z'], zadd.inputs[0])
            zmul = nodes.new('ShaderNodeMath')
            zmul.operation = 'MULTIPLY'
            zmul.inputs[1].default_value = 0.22
            links.new(nm_z.outputs['Fac'], zmul.inputs[0])
            links.new(zmul.outputs['Value'], zadd.inputs[1])
            zr = add_ramp(nodes, links, zadd.outputs['Value'], [
                (0.08, (0.048, 0.118, 0.036)),
                (0.28, (0.118, 0.184, 0.072)),
                (0.52, (1.0, 1.0, 1.0)),
            ])
            mm = nodes.new('ShaderNodeMix')
            mm.data_type = 'RGBA'
            mm.blend_type = 'MULTIPLY'
            mm.inputs['Factor'].default_value = 0.76
            links.new(col_out, mm.inputs['A'])
            links.new(zr.outputs['Color'], mm.inputs['B'])
            col_out = mm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        mb = nodes.new('ShaderNodeMix')
        mb.data_type = 'FLOAT'
        mb.inputs['Factor'].default_value = 0.28
        links.new(mf.outputs['Result'], mb.inputs['A'])
        links.new(vr.outputs['Distance'], mb.inputs['B'])
        add_bump(nodes, links, mb.outputs['Result'], bsdf, strength=b_str, dist=0.015)

    # Lush Mediterranean Emerald Coastal Ivy Foliage, Woody Vine Stems & Fern Tufts
    for fname, c0, c1, c2, rough, b_str in (
        ("ivy_leaf",   (0.058, 0.168, 0.042), (0.138, 0.312, 0.076), (0.238, 0.422, 0.118), 0.50, 0.28),
        ("fern_blade", (0.066, 0.188, 0.045), (0.158, 0.342, 0.082), (0.268, 0.452, 0.128), 0.56, 0.32),
        ("ivy_stem",   (0.058, 0.046, 0.026), (0.112, 0.090, 0.050), (0.168, 0.135, 0.076), 0.84, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=8.0, rough=0.68, dist=0.22)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.18, c0), (0.55, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Coastal Sand (dry warm ochre vs wet dark tide-line)
    for sname, c0, c1, c2, rough, b_str in (
        ("sand_dry", (0.280, 0.228, 0.148), (0.398, 0.332, 0.224), (0.495, 0.422, 0.296), 0.90, 0.28),
        ("sand_wet", (0.145, 0.118, 0.078), (0.228, 0.188, 0.126), (0.305, 0.252, 0.172), 0.48, 0.24),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(sname)
        ns = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=10.0, rough=0.75, dist=0.18)
        nw = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=5.0, rough=0.60, dist=0.35)
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.45
        links.new(ns.outputs['Fac'], mf.inputs['A'])
        links.new(nw.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, mf.outputs['Result'], bsdf, strength=b_str, dist=0.010)

    # Abyssal Cove Water (shore-to-deep teal-emerald gradient, glossy low roughness)
    m, nt, nodes, links, bsdf, tc = make_base("cove_water")
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    # Y in [-1.94, -0.70]: deep abyssal slate-teal in front -> muted seafoam turquoise at shore
    yr = add_ramp(nodes, links, sep.outputs['Y'], [
        (0.0,   (0.024, 0.095, 0.118)),
        (0.45,  (0.048, 0.155, 0.178)),
    ])
    # Map Y directly via MapRange [-1.94..-0.68] -> [0..1]
    mr = nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1.94
    mr.inputs['From Max'].default_value = -0.68
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0
    mr.clamp = True
    links.new(sep.outputs['Y'], mr.inputs['Value'])
    nw = add_noise(nodes, links, tc.outputs['Object'], 7.5, detail=8.0, rough=0.62, dist=0.45)
    mw = nodes.new('ShaderNodeMix')
    mw.data_type = 'FLOAT'
    mw.inputs['Factor'].default_value = 0.22
    links.new(mr.outputs['Result'], mw.inputs['A'])
    links.new(nw.outputs['Fac'], mw.inputs['B'])
    wr = add_ramp(nodes, links, mw.outputs['Result'], [
        (0.08, (0.020, 0.072, 0.095)),
        (0.42, (0.036, 0.132, 0.156)),
        (0.76, (0.088, 0.238, 0.244)),
        (0.95, (0.245, 0.378, 0.362)),
    ])
    links.new(wr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.10
    bsdf.inputs['Metallic'].default_value = 0.0
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.26, dist=0.014)

    m, nt, nodes, links, bsdf, tc = make_base("water_foam")
    nf = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=9.0, rough=0.72, dist=0.40)
    rp = add_ramp(nodes, links, nf.outputs['Fac'], [
        (0.22, (0.28, 0.40, 0.40)),
        (0.65, (0.56, 0.64, 0.63)),
        (0.90, (0.72, 0.77, 0.76)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.36
    add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=0.22, dist=0.008)

    # Woods
    for wname, c0, c1, c2, rough, sc in (
        ("varnished_teak",  (0.074, 0.038, 0.019), (0.168, 0.094, 0.046), (0.268, 0.156, 0.078), 0.50, (1.8, 12.0, 2.2)),
        ("teak_dark",       (0.034, 0.018, 0.010), (0.078, 0.044, 0.022), (0.132, 0.076, 0.038), 0.60, (2.0, 12.0, 2.0)),
        ("boardwalk_plank", (0.105, 0.086, 0.062), (0.198, 0.166, 0.122), (0.292, 0.246, 0.184), 0.80, (12.0, 1.8, 2.0)),
        ("palm_trunk",      (0.082, 0.058, 0.038), (0.156, 0.114, 0.076), (0.232, 0.172, 0.118), 0.88, (2.0, 2.0, 14.0)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = sc
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 5.8, detail=9.0, rough=0.68, dist=0.55)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.36, dist=0.012)

    # Oxidized Verdigris Copper Roof
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    nc1 = add_noise(nodes, links, tc.outputs['Object'], 5.0, detail=10.0, rough=0.68, dist=0.32)
    nc2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
    mc = nodes.new('ShaderNodeMix')
    mc.data_type = 'FLOAT'
    mc.inputs['Factor'].default_value = 0.36
    links.new(nc1.outputs['Fac'], mc.inputs['A'])
    links.new(nc2.outputs['Fac'], mc.inputs['B'])
    rp = add_ramp(nodes, links, mc.outputs['Result'], [
        (0.20, (0.048, 0.105, 0.092)),
        (0.50, (0.112, 0.238, 0.204)),
        (0.78, (0.184, 0.352, 0.296)),
        (0.92, (0.238, 0.402, 0.336)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    bsdf.inputs['Roughness'].default_value = 0.44
    add_bump(nodes, links, mc.outputs['Result'], bsdf, strength=0.28, dist=0.011)

    # Fabrics & Natural Details (muted 1920s Noir)
    for fname, c0, c1, rough, b_str in (
        ("canvas_navy",     (0.038, 0.068, 0.118), (0.088, 0.132, 0.204), 0.86, 0.20),
        ("canvas_cream",    (0.355, 0.322, 0.258), (0.515, 0.478, 0.398), 0.86, 0.20),
        ("canvas_burgundy", (0.145, 0.042, 0.050), (0.285, 0.092, 0.102), 0.86, 0.20),
        ("palm_frond",      (0.056, 0.148, 0.040), (0.195, 0.335, 0.095), 0.62, 0.32),
        ("barnacle_pale",   (0.220, 0.214, 0.190), (0.415, 0.402, 0.356), 0.84, 0.48),
        ("shell_nautilus",  (0.235, 0.172, 0.114), (0.478, 0.382, 0.272), 0.46, 0.38),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.009)

    # Metals
    for mname, c0, c1, met, rough, b_str in (
        ("brass_aged",   (0.24, 0.175, 0.068), (0.52, 0.395, 0.165), 0.88, 0.34, 0.22),
        ("brass_bright", (0.36, 0.270, 0.110), (0.70, 0.545, 0.245), 0.90, 0.24, 0.14),
        ("iron_forged",  (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34),
        ("iron_rusted",  (0.088, 0.038, 0.022), (0.245, 0.098, 0.044), 0.56, 0.72, 0.56),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=9.0, rough=0.70, dist=0.20)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # Warm Honey-Amber Cabana Bulkhead Lantern Core (NO white AgX burnout!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.60, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.48, 0.08, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.15

    return mats


# ---------------------------------------------------------------------------
# 2. Hero Geometry Builder
# ---------------------------------------------------------------------------
class HeroBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.008, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.28)
            if bw > 1e-4:
                bmesh.ops.bevel(b2, geom=list(b2.edges), offset=bw, segments=1, affect='EDGES', clamp_overlap=True)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, depth, segs=16, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, radius, sx=1.0, sy=1.0, sz=1.0, segs=12, rings=8, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=radius)
        if sx != 1.0 or sy != 1.0 or sz != 1.0:
            bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def rock(self, mk, cx, cy, cz, rx, ry, rz, seed=1, subdiv=2):
        """Angular craggy beveled coastal boulder — never a smooth blob."""
        r = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=subdiv, radius=1.0)
        for v in b2.verts:
            p = v.co
            n = 0.78 + 0.24 * math.sin(p.x * 3.1 + seed) * math.cos(p.y * 2.9 - seed * 0.7) + 0.14 * r.uniform(-1, 1)
            v.co = Vector((p.x * rx * n, p.y * ry * n, p.z * rz * (n if p.z > -0.2 else 0.65)))
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def lathe(self, mk, cx, cy, z0, profile, segs=16, smooth=True, rot=(0, 0, 0)):
        b2 = bmesh.new()
        rings = []
        for r, dz in profile:
            rings.append([b2.verts.new((r * math.cos(2 * math.pi * i / segs),
                                        r * math.sin(2 * math.pi * i / segs), dz)) for i in range(segs)])
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
        if profile[0][0] > 1e-4:
            b2.faces.new(tuple(reversed(rings[0])))
        if profile[-1][0] > 1e-4:
            b2.faces.new(tuple(rings[-1]))
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, z0), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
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
            t = ((vecs[(i + 1) % n] - vecs[(i - 1) % n]) if closed else
                 (vecs[1] - vecs[0] if i == 0 else (vecs[-1] - vecs[-2] if i == n - 1 else vecs[i + 1] - vecs[i - 1])))
            t = t.normalized() if t.length > 1e-6 else Vector((1, 0, 0))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                u = (t.cross(Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1)))).normalized() if u.length < 1e-5 else u.normalized()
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
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def torus(self, mk, cx, cy, cz, R, r, seg_maj=20, seg_min=8, rot=(0, 0, 0), arc=2 * math.pi):
        pts = [(math.cos(arc * i / seg_maj) * R, math.sin(arc * i / seg_maj) * R, 0.0) for i in range(seg_maj if arc >= 6.2 else seg_maj + 1)]
        rm = Euler(rot, 'XYZ').to_matrix()
        wpts = [tuple(Vector((cx, cy, cz)) + rm @ Vector(p)) for p in pts]
        self.tube(mk, wpts, radius=r, segs=seg_min, smooth=True, closed=(arc >= 6.2))

    def railing_span(self, p0, p1, z_base, height=0.38):
        v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
        d = v1 - v0
        ln = d.length
        if ln < 0.08:
            return
        # Top & bottom horizontal forged-iron rails
        for zh, rr in ((height, 0.015), (0.075, 0.011)):
            self.tube("iron_forged", [(p0[0], p0[1], z_base + zh), (p1[0], p1[1], z_base + zh)], radius=rr, segs=6)
        n = max(2, int(ln / 0.115))
        for i in range(1, n):
            t = i / n
            px = p0[0] + (p1[0] - p0[0]) * t
            py = p0[1] + (p1[1] - p0[1]) * t
            self.cyl("iron_forged", px, py, z_base + height * 0.5, 0.008, 0.008, height, segs=5)

    def stone_pier(self, cx, cy, z_base, h=0.46):
        self.box("granite_plinth", cx, cy, z_base + h * 0.5, 0.145, 0.145, h, bevel=0.010)
        self.box("granite_carved", cx, cy, z_base + h + 0.025, 0.18, 0.18, 0.05, bevel=0.008)
        self.lathe("granite_carved", cx, cy, z_base + h + 0.05, [(0.088, 0.0), (0.012, 0.058)], segs=4, smooth=False, rot=(0, 0, math.pi * 0.25))

    def lifebuoy(self, cx, cy, cz, R=0.14, r=0.040, rot=(math.pi * 0.5, 0, 0)):
        rm = Euler(rot, 'XYZ').to_matrix()
        segs = 20
        for q in range(4):
            mk = "canvas_cream" if q % 2 == 0 else "canvas_burgundy"
            a0 = q * math.pi * 0.5
            pts = [tuple(Vector((cx, cy, cz)) + rm @ Vector((math.cos(a0 + math.pi * 0.5 * i / 5) * R, math.sin(a0 + math.pi * 0.5 * i / 5) * R, 0))) for i in range(6)]
            self.tube(mk, pts, radius=r, segs=7, smooth=True)
            # Dark canvas lash band
            ca, sa = math.cos(a0), math.sin(a0)
            p_b = Vector((cx, cy, cz)) + rm @ Vector((ca * R, sa * R, 0))
            self.sphere("iron_forged", p_b.x, p_b.y, p_b.z, r * 1.09, segs=7, rings=5)

    def wall_lantern(self, cx, cy, cz, dir_y=-1.0):
        # Bracket from cabana wall
        self.box("iron_forged", cx, cy - dir_y * 0.06, cz + 0.10, 0.025, 0.12, 0.025, bevel=0.004)
        self.cyl("lantern_glow", cx, cy, cz, 0.044, 0.052, 0.12, segs=8)
        self.lathe("verdigris_copper", cx, cy, cz + 0.06, [(0.082, 0.0), (0.045, 0.045), (0.012, 0.085)], segs=8)
        self.lathe("iron_forged", cx, cy, cz - 0.08, [(0.022, 0.0), (0.054, 0.025)], segs=8)

    def lounger(self, cx, cy, yaw=0.0):
        """Breakout 02: Teak resort lounger pitched flush on local sloping beach sand."""
        z_front = sand_z(cx + math.sin(yaw) * 0.28, cy - math.cos(yaw) * 0.28)
        z_back  = sand_z(cx - math.sin(yaw) * 0.28, cy + math.cos(yaw) * 0.28)
        pitch = math.atan2(z_back - z_front, 0.56)
        zc = 0.5 * (z_front + z_back) + 0.14
        rm = Euler((pitch, 0.0, yaw), 'XYZ').to_matrix()
        def add_loc(fn, mk, lx, ly, lz, *args, lrot=(0, 0, 0), **kwargs):
            wp = Vector((cx, cy, zc)) + rm @ Vector((lx, ly, lz))
            wm = rm @ Euler(lrot, 'XYZ').to_matrix()
            we = tuple(wm.to_euler('XYZ'))
            fn(mk, wp.x, wp.y, wp.z, *args, rot=we, **kwargs)
        # Side teak rails & end rails
        for sx in (-0.175, 0.175):
            add_loc(self.box, "varnished_teak", sx, 0.0, 0.0, 0.036, 0.72, 0.036, bevel=0.005)
        for sy in (-0.34, 0.34):
            add_loc(self.box, "varnished_teak", 0.0, sy, 0.0, 0.37, 0.036, 0.036, bevel=0.005)
        # 4 tapered legs buried slightly into sand so ZERO floating!
        for sx in (-0.165, 0.165):
            for sy in (-0.30, 0.30):
                add_loc(self.box, "teak_dark", sx, sy, -0.09, 0.030, 0.030, 0.20, bevel=0.004)
        # Reclined backrest frame (+Y side is toward cabana/behind)
        add_loc(self.box, "varnished_teak", 0.0, 0.22, 0.125, 0.35, 0.32, 0.030, lrot=(0.62, 0, 0), bevel=0.006)
        add_loc(self.box, "teak_dark",     -0.12, 0.28, 0.055, 0.020, 0.16, 0.020, lrot=(-0.65, 0, 0), bevel=0.003)
        add_loc(self.box, "teak_dark",      0.12, 0.28, 0.055, 0.020, 0.16, 0.020, lrot=(-0.65, 0, 0), bevel=0.003)
        # Tufted cream mattress pad + inclined backrest cushion + head bolster
        add_loc(self.box, "canvas_cream",   0.0, -0.08, 0.038, 0.32, 0.46, 0.052, bevel=0.015)
        add_loc(self.box, "canvas_cream",   0.0,  0.22, 0.155, 0.32, 0.30, 0.050, lrot=(0.62, 0, 0), bevel=0.015)
        add_loc(self.cyl, "canvas_cream",   0.0,  0.30, 0.255, 0.044, 0.044, 0.26, segs=10, lrot=(0, math.pi * 0.5, 0))

    def side_table(self, cx, cy):
        zb = sand_z(cx, cy) - 0.02
        self.box("varnished_teak", cx, cy, zb + 0.18, 0.20, 0.20, 0.028, bevel=0.005)
        for sx in (-0.075, 0.075):
            for sy in (-0.075, 0.075):
                self.box("teak_dark", cx + sx, cy + sy, zb + 0.09, 0.024, 0.024, 0.18, bevel=0.003)
        # Miniature brass tumbler
        self.cyl("brass_bright", cx + 0.035, cy - 0.025, zb + 0.225, 0.022, 0.028, 0.068, segs=8)

    def parasol(self, cx, cy, stripe_mat="canvas_navy", tilt=(0.11, -0.06, 0.0), radius=0.58, height=1.22):
        """Breakout 02: 8-gore domed striped resort parasol with scalloped valance & wooden ribs."""
        zb = sand_z(cx, cy) - 0.04
        rm = Euler(tilt, 'XYZ').to_matrix()
        base = Vector((cx, cy, zb))
        def lp(x, y, z):
            return tuple(base + rm @ Vector((x, y, z)))
        # Teak pole & brass ferrule
        self.tube("varnished_teak", [lp(0, 0, 0.0), lp(0, 0, height + 0.02)], radius=0.022, segs=8)
        self.tube("brass_aged",     [lp(0, 0, 0.54), lp(0, 0, 0.62)], radius=0.028, segs=8)
        # 8-panel gently domed striped canopy + valance flaps
        n_g = 8
        n_t = 4
        def dome_pt(a, t):
            rr = radius * t
            zz = height - 0.20 * (t ** 1.65)
            return lp(math.cos(a) * rr, math.sin(a) * rr, zz)
        for i in range(n_g):
            a0 = i * 2 * math.pi / n_g
            a1 = (i + 1) * 2 * math.pi / n_g
            mk = stripe_mat if i % 2 == 0 else "canvas_cream"
            bw = bmesh.new()
            rows = []
            for j in range(n_t + 1):
                t = j / n_t
                rows.append((bw.verts.new(dome_pt(a0, max(0.03, t))), bw.verts.new(dome_pt(a1, max(0.03, t)))))
            for j in range(n_t):
                bw.faces.new((rows[j][0], rows[j][1], rows[j + 1][1], rows[j + 1][0]))
            # Scalloped hanging valance rim
            v0b = bw.verts.new(Vector(dome_pt(a0, 1.0)) + rm @ Vector((0, 0, -0.075)))
            v1b = bw.verts.new(Vector(dome_pt(a1, 1.0)) + rm @ Vector((0, 0, -0.075)))
            bw.faces.new((rows[-1][0], rows[-1][1], v1b, v0b))
            bmesh.ops.recalc_face_normals(bw, faces=bw.faces[:])
            self._add(bw, mk, smooth=True)
            # Internal wooden rib
            self.tube("teak_dark", [lp(0, 0, height - 0.26), dome_pt(a0, 0.96)], radius=0.010, segs=5)
        # Turned brass apex finial
        self.tube("brass_bright", [lp(0, 0, height), lp(0, 0, height + 0.085)], radius=lambda t: 0.042 * (1.0 - 0.72 * t), segs=8)

    def eldritch_stele(self, cx, cy, cz, rot=(-0.62, 0.18, -0.38)):
        """Breakout 03: Half-buried mossy carved stele with 3D Kraken/Cephalopod relief (ZERO Eyes!).
        Negative X rotation tilts the top backward so the carved -Y front face looks UP toward the sky/camera!"""
        rm = Euler(rot, 'XYZ').to_matrix()
        base = Vector((cx, cy, cz))
        def add_loc(fn, mk, lx, ly, lz, *args, lrot=(0, 0, 0), **kwargs):
            wp = base + rm @ Vector((lx, ly, lz))
            wm = rm @ Euler(lrot, 'XYZ').to_matrix()
            we = tuple(wm.to_euler('XYZ'))
            fn(mk, wp.x, wp.y, wp.z, *args, rot=we, **kwargs)
        # Thick weathered arched granite slab (base kept >= Z=0.02)
        add_loc(self.box, "stele_stone", 0.0, 0.0, 0.08, 0.56, 0.18, 0.66, bevel=0.024)
        add_loc(self.cyl, "stele_stone", 0.0, 0.0, 0.40, 0.28, 0.28, 0.18, segs=20, lrot=(math.pi * 0.5, 0, 0))
        # Recessed raised carved mossy stone border frame framing the relief
        for sx in (-0.23, 0.23):
            add_loc(self.box, "stele_stone", sx, -0.095, 0.08, 0.052, 0.042, 0.56, bevel=0.008)
        # Sculpted arched rim crowning top of relief
        arc_pts = [tuple(base + rm @ Vector((math.cos(a) * 0.23, -0.098, 0.39 + math.sin(a) * 0.23)))
                   for a in [math.pi * i / 12.0 for i in range(13)]]
        self.tube("stele_stone", arc_pts, radius=0.024, segs=6)
        # Prominent 3D Kraken / Cephalopod mantle & brow ridges facing -Y local
        add_loc(self.sphere, "stele_stone", 0.0, -0.105, 0.31, 0.135, sx=0.90, sy=0.52, sz=1.28, segs=12, rings=8)
        add_loc(self.sphere, "granite_carved", 0.0, -0.125, 0.14, 0.115, sx=1.10, sy=0.50, sz=0.74, segs=10, rings=7)
        # Stylized brow ridge arches (ancient carving, ZERO All-Seeing Eye!)
        for sgn in (-1.0, 1.0):
            add_loc(self.box, "granite_carved", sgn * 0.062, -0.150, 0.16, 0.072, 0.036, 0.030, lrot=(0, sgn * 0.28, 0), bevel=0.006)
        # 6 sinuous sculpted kraken tentacles curling dramatically outward with suction nodes!
        for ti, (x_off, flare, curl_z) in enumerate(((-0.085, -0.14, -0.10), (-0.042, -0.09, -0.17), (-0.012, -0.03, -0.22),
                                                      (0.012,  0.03, -0.22), (0.042,  0.09, -0.17), (0.085,  0.14, -0.10))):
            pts_l = [
                (x_off,                -0.125,  0.09),
                (x_off + flare * 0.52, -0.145, -0.01),
                (x_off + flare,        -0.136,  curl_z * 0.72),
                (x_off + flare * 0.78, -0.128,  curl_z),
            ]
            wpts = [tuple(base + rm @ Vector(p)) for p in pts_l]
            self.tube("granite_carved", wpts, radius=lambda t: 0.028 * (1.0 - 0.48 * t), segs=7)
            for sp in pts_l[1:3]:
                wp = base + rm @ Vector((sp[0], sp[1] - 0.020, sp[2]))
                self.sphere("stele_stone", wp.x, wp.y, wp.z, 0.013, segs=6, rings=4)

    def barnacled_anchor(self, cx, cy, cz, rot=(-0.48, -0.32, 0.44)):
        """Breakout 03: Rusted iron anchor prominently perched on right boulder + continuous chain."""
        rm = Euler(rot, 'XYZ').to_matrix()
        base = Vector((cx, cy, cz))
        def lp(x, y, z):
            return tuple(base + rm @ Vector((x, y, z)))
        # Main heavy shank
        self.tube("iron_rusted", [lp(0, 0, -0.22), lp(0, 0, 0.46)], radius=lambda t: 0.044 - 0.010 * t, segs=8)
        # Top mooring ring
        ring_c = Vector(lp(0, 0, 0.53))
        ring_pts = [tuple(ring_c + rm @ Vector((math.cos(2 * math.pi * i / 14) * 0.078, 0, math.sin(2 * math.pi * i / 14) * 0.078))) for i in range(14)]
        self.tube("iron_rusted", ring_pts, radius=0.016, segs=6, closed=True)
        # Perpendicular stock crossbar
        self.tube("iron_rusted", [lp(-0.29, 0, 0.35), lp(0.29, 0, 0.35)], radius=0.023, segs=7)
        for sx in (-0.29, 0.29):
            self.sphere("iron_rusted", *lp(sx, 0, 0.35), 0.038, segs=7, rings=5)
        # Sweeping U-curved twin fluke arms (clearly visible above waterline!)
        arm_pts = [lp(math.sin(t) * 0.29, 0, 0.04 - math.cos(t) * 0.26) for t in [(-1.32 + 2.64 * i / 14.0) for i in range(15)]]
        self.tube("iron_rusted", arm_pts, radius=0.036, segs=8)
        # Sharp barbed triangular flukes
        for sgn in (-1.0, 1.0):
            fp = lp(sgn * 0.285, 0, 0.00)
            wm = rm @ Euler((0, -sgn * 0.55, 0), 'XYZ').to_matrix()
            self.cyl("iron_rusted", fp[0], fp[1], fp[2], 0.068, 0.009, 0.145, segs=4, rot=tuple(wm.to_euler('XYZ')), smooth=False)
        # 24 conical pale-grey barnacles encrusted along anchor!
        rng = random.Random(42)
        for _ in range(24):
            bx = rng.uniform(-0.23, 0.23)
            bz = rng.uniform(-0.18, 0.22) if abs(bx) > 0.06 else rng.uniform(-0.18, 0.38)
            if abs(bx) > 0.06:
                bz = 0.04 - math.cos(math.asin(max(-1, min(1, bx / 0.29)))) * 0.26 + rng.uniform(-0.02, 0.03)
            by = rng.choice((-0.034, 0.034))
            p_b = lp(bx, by, bz)
            self.cyl("barnacle_pale", p_b[0], p_b[1], p_b[2], rng.uniform(0.017, 0.027), 0.006, 0.028, segs=6, rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0), smooth=False)
        # 16-link continuous rusted iron chain curving across shoreline & into shallow water!
        chain_pts = []
        p_start = ring_c + Vector((-0.04, -0.02, -0.04))
        for i in range(16):
            t = i / 15.0
            lx = p_start.x - t * 0.92 + math.sin(t * 3.8) * 0.12
            ly = p_start.y - t * 0.58 - 0.08 * math.sin(t * 3.14)
            # Smoothly drape from anchor ring down onto visible wet sand/water surface
            z_surf = max(sand_z(lx, ly), water_z(lx, ly)) + 0.026
            lz = z_surf + (p_start.z - z_surf) * ((1.0 - t) ** 2.6)
            chain_pts.append(Vector((lx, ly, lz)))
        for i, cp in enumerate(chain_pts):
            nxt = chain_pts[min(len(chain_pts) - 1, i + 1)]
            prv = chain_pts[max(0, i - 1)]
            dv = (nxt - prv)
            yaw_c = math.atan2(dv.y, dv.x) if dv.length > 1e-4 else -0.6
            pitch_c = -math.atan2(dv.z, math.hypot(dv.x, dv.y)) if dv.length > 1e-4 else 0.0
            lrot = (0.0 if i % 2 == 0 else math.pi * 0.45, pitch_c, yaw_c)
            self.torus("iron_rusted", cp.x, cp.y, cp.z, 0.042, 0.013, seg_maj=10, seg_min=5, rot=lrot)

    def flat_foam_ribbon(self, pts, half_w=0.045, thickness=0.010):
        """Flat, wavy, organic surf foam ribbon resting flush on tidewater (never a thick rubber pipe!)."""
        n = len(pts)
        if n < 2:
            return
        b2 = bmesh.new()
        rows = []
        for i, p in enumerate(pts):
            t = i / (n - 1)
            pv = Vector(p)
            tv = (Vector(pts[min(n - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
            perp = Vector((-tv.y, tv.x, 0.0)).normalized()
            w = (half_w(t) if callable(half_w) else half_w) * math.sin(math.pi * max(0.06, min(0.94, t)))
            vl = b2.verts.new(pv - perp * w)
            vr = b2.verts.new(pv + perp * w)
            rows.append((vl, vr))
        for i in range(n - 1):
            b2.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=thickness)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "water_foam", smooth=True)

    def nautilus_shell(self, cx, cy, cz, scale=1.0, yaw=0.6):
        """Logarithmic spiral ribbed nautilus/ammonite shell resting half in damp sand."""
        rm = Euler((0.28, -0.18, yaw), 'XYZ').to_matrix()
        base = Vector((cx, cy, cz))
        pts = []
        for i in range(28):
            t = i / 27.0
            ang = t * 4.2 * math.pi
            rad = (0.018 + 0.135 * (t ** 1.42)) * scale
            pts.append(tuple(base + rm @ Vector((math.cos(ang) * rad, math.sin(ang) * rad, 0.02 * t * scale))))
        self.tube("shell_nautilus", pts, radius=lambda t: (0.012 + 0.058 * (t ** 1.25)) * scale, segs=8)

    def coastal_palm(self, x0, y0, z0, x1, y1, z1, n_fronds=12, scale=1.0, seed=7):
        """Sculpted leaning coastal fan palm with ringed trunk, coconuts & arched V-creased fronds."""
        rng = random.Random(seed)
        mid = Vector((0.5 * (x0 + x1) + (x1 - x0) * 0.18, 0.5 * (y0 + y1) + (y1 - y0) * 0.18, 0.5 * (z0 + z1) + 0.12))
        pts = []
        n_s = 11
        for i in range(n_s):
            t = i / (n_s - 1)
            p = (1 - t) ** 2 * Vector((x0, y0, z0)) + 2 * (1 - t) * t * mid + t ** 2 * Vector((x1, y1, z1))
            pts.append(tuple(p))
        # Subtle bark-ring diameter modulation along curved trunk
        def tr(t):
            base_r = (0.092 - 0.044 * t) * scale
            return base_r * (1.0 + 0.12 * math.sin(t * 28.0))
        self.tube("palm_trunk", pts, radius=tr, segs=9)
        crown = Vector((x1, y1, z1))
        # 3 coconuts nestled under crown
        for ci in range(3):
            ca = ci * 2 * math.pi / 3.0 + rng.uniform(-0.3, 0.3)
            self.sphere("teak_dark", crown.x + math.cos(ca) * 0.065 * scale, crown.y + math.sin(ca) * 0.065 * scale, crown.z - 0.06 * scale, 0.046 * scale, segs=7, rings=5)
        # Layered arched V-creased palm fronds (never spheres!)
        for fi in range(n_fronds):
            ang = fi * (2 * math.pi / n_fronds) + rng.uniform(-0.14, 0.14)
            elev = 0.52 if fi % 2 == 0 else 0.18
            flen = (0.68 if fi % 2 == 0 else 0.78) * scale
            ca, sa = math.cos(ang), math.sin(ang)
            b2 = bmesh.new()
            segs_f = 6
            rows = []
            for j in range(segs_f + 1):
                t = j / segs_f
                r_dist = flen * t
                z_off = flen * (elev * t - 0.62 * (t ** 2.0))
                w = flen * 0.22 * math.sin(math.pi * max(0.05, min(0.98, t)))
                pc = crown + Vector((ca * r_dist, sa * r_dist, z_off))
                perp = Vector((-sa, ca, 0.0))
                vl = b2.verts.new(pc - perp * w + Vector((0, 0, -w * 0.32)))
                vm = b2.verts.new(pc + Vector((0, 0, w * 0.12)))
                vr = b2.verts.new(pc + perp * w + Vector((0, 0, -w * 0.32)))
                rows.append((vl, vm, vr))
            for j in range(segs_f):
                b2.faces.new((rows[j][0], rows[j][1], rows[j + 1][1], rows[j + 1][0]))
                b2.faces.new((rows[j][1], rows[j][2], rows[j + 1][2], rows[j + 1][1]))
            bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.014 * scale)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "palm_frond", smooth=False)

    def ivy_vine(self, pts, normal_dir=(0, -1, 0), leaf_scale=1.0, seed=1, leaf_density=3):
        """Sculpted 3D lush creeping coastal ivy vine: woody stem + dense overlapping angled leaf clusters."""
        rng = random.Random(seed)
        if len(pts) < 2:
            return
        self.tube("ivy_stem", pts, radius=lambda t: (0.016 - 0.007 * t) * leaf_scale, segs=5)
        nrm = Vector(normal_dir).normalized()
        n = len(pts)
        for i in range(n - 1):
            p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
            seg_t = (p1 - p0)
            seg_len = seg_t.length
            if seg_len < 1e-4:
                continue
            t_dir = seg_t / seg_len
            side = t_dir.cross(nrm)
            if side.length < 1e-4:
                side = t_dir.cross(Vector((0, 0, 1)))
            side.normalize()
            for sub in range(leaf_density):
                frac = (sub + 0.32 + rng.uniform(-0.16, 0.16)) / leaf_density
                base = p0.lerp(p1, max(0.04, min(0.96, frac))) + nrm * (0.015 * leaf_scale)
                for pair_k, sgn in enumerate((1.0, -1.0)):
                    if pair_k == 1 and rng.random() < 0.28:
                        continue
                    lv = (side * sgn * rng.uniform(0.50, 0.96) + t_dir * rng.uniform(-0.42, 0.62) + nrm * rng.uniform(0.30, 0.66)).normalized()
                    lw_dir = lv.cross(nrm)
                    if lw_dir.length < 1e-4:
                        lw_dir = side
                    lw_dir.normalize()
                    llen = rng.uniform(0.098, 0.148) * leaf_scale
                    lwid = llen * rng.uniform(0.54, 0.72)
                    b2 = bmesh.new()
                    v0 = b2.verts.new(base)
                    v1 = b2.verts.new(base + lv * (llen * 0.44) + lw_dir * lwid + nrm * (0.014 * leaf_scale))
                    v2 = b2.verts.new(base + lv * llen - nrm * (0.010 * leaf_scale))
                    v3 = b2.verts.new(base + lv * (llen * 0.44) - lw_dir * lwid + nrm * (0.014 * leaf_scale))
                    b2.faces.new((v0, v1, v2, v3))
                    bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.009 * leaf_scale)
                    bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
                    self._add(b2, "ivy_leaf", smooth=False)

    def fern_rosette(self, cx, cy, cz, scale=1.0, seed=11):
        rng = random.Random(seed)
        for i in range(8):
            ang = i * math.pi * 0.25 + rng.uniform(-0.2, 0.2)
            fl = rng.uniform(0.22, 0.34) * scale
            b2 = bmesh.new()
            ca, sa = math.cos(ang), math.sin(ang)
            perp = Vector((-sa, ca, 0.0))
            p0 = Vector((cx, cy, cz))
            p1 = p0 + Vector((ca * fl * 0.55, sa * fl * 0.55, fl * 0.42))
            p2 = p0 + Vector((ca * fl, sa * fl, fl * 0.14))
            v0 = b2.verts.new(p0)
            v1l = b2.verts.new(p1 - perp * 0.055 * scale)
            v1r = b2.verts.new(p1 + perp * 0.055 * scale)
            v2 = b2.verts.new(p2)
            b2.faces.new((v0, v1r, v2, v1l))
            bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.012 * scale)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "palm_frond", smooth=False)


# ---------------------------------------------------------------------------
# 3. Assemble 'Пляжная зона' (beach, 2x2) 1:1 from beach-spec.png
# ---------------------------------------------------------------------------
def build_beach_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1926)

    # =========================================================================
    # A. L-SHAPED WEATHERED GRANITE PROMENADE (Z=0..0.72)
    # =========================================================================
    # Core structural masonry volumes
    hb.box("granite_moss",   0.00,  1.05, 0.08, 3.88, 1.78, 0.16, bevel=0.010)
    hb.box("granite_plinth", 0.00,  1.05, 0.42, 3.84, 1.76, 0.52, bevel=0.012)
    # Left retaining stub wing wrapping loungers
    hb.box("granite_moss",  -1.59, -0.10, 0.08, 0.70, 0.54, 0.16, bevel=0.010)
    hb.box("granite_plinth",-1.59, -0.10, 0.42, 0.68, 0.52, 0.52, bevel=0.012)
    # Right boardwalk quay wing
    hb.box("granite_moss",   1.53, -0.23, 0.08, 0.82, 0.80, 0.16, bevel=0.010)
    hb.box("granite_plinth", 1.53, -0.23, 0.42, 0.80, 0.78, 0.52, bevel=0.012)

    # Staggered beveled ashlar stones along exposed promenade faces
    for course, (zc, hc, off) in enumerate(((0.25, 0.16, 0.0), (0.43, 0.16, 0.18), (0.60, 0.15, 0.08))):
        # Front face behind loungers (X in [-1.24, +1.12], Y=+0.17)
        for i in range(6):
            px = -1.04 + i * 0.40 + (off * 0.12 if i < 5 else 0.0)
            if px > 1.06:
                continue
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", px, 0.155, zc, 0.37, 0.075, hc, bevel=0.009)
        # Left outer wall (X=-1.92, Y in [-0.34, +1.90])
        for i in range(6):
            py = -0.16 + i * 0.38
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", -1.92, py, zc, 0.075, 0.35, hc, bevel=0.009)
        # Right outer wall (X=+1.92, Y in [-0.58, +1.90])
        for i in range(7):
            py = -0.40 + i * 0.36
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", 1.92, py, zc, 0.075, 0.33, hc, bevel=0.009)
        # Right wing front face (Y=-0.62, X in [1.14, 1.90])
        for i in range(2):
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", 1.33 + i * 0.38, -0.615, zc, 0.35, 0.075, hc, bevel=0.009)
        # Left wing front face (Y=-0.36, X in [-1.92, -1.26])
        for i in range(2):
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", -1.75 + i * 0.34, -0.355, zc, 0.31, 0.075, hc, bevel=0.009)
        # Back wall (Y=+1.92)
        for i in range(9):
            hb.box("granite_carved" if (i + course) % 2 == 0 else "granite_plinth", -1.68 + i * 0.42, 1.92, zc, 0.39, 0.075, hc, bevel=0.009)

    # Coping stones capping terrace rim
    hb.box("granite_carved",  0.00,  0.17, 0.70, 2.52, 0.16, 0.068, bevel=0.010)
    hb.box("granite_carved", -1.59, -0.34, 0.70, 0.74, 0.16, 0.068, bevel=0.010)
    hb.box("granite_carved", -1.90,  0.79, 0.70, 0.16, 2.30, 0.068, bevel=0.010)
    hb.box("granite_carved",  1.53, -0.60, 0.70, 0.86, 0.16, 0.068, bevel=0.010)
    hb.box("granite_carved",  1.15, -0.23, 0.70, 0.16, 0.82, 0.068, bevel=0.010)
    hb.box("granite_carved",  1.90,  0.66, 0.70, 0.16, 2.56, 0.068, bevel=0.010)
    hb.box("granite_carved",  0.00,  1.90, 0.70, 3.88, 0.16, 0.068, bevel=0.010)

    # Weathered granite flagstones (back-left terrace)
    for ix in range(6):
        for iy in range(4):
            fx = -1.64 + ix * 0.38
            fy = 0.38 + iy * 0.41
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth", fx, fy, 0.712, 0.355, 0.385, 0.042, bevel=0.008)

    # Individual chamfered weathered boardwalk planks on right terrace wing
    for pi in range(11):
        px = 0.56 + pi * 0.122
        y_min = -0.52 if px >= 1.18 else 0.22
        y_len = 0.64 - y_min
        yc = 0.5 * (y_min + 0.64)
        hb.box("boardwalk_plank" if pi % 2 == 0 else "varnished_teak", px, yc, 0.728, 0.112, y_len, 0.036, bevel=0.006)

    # Wrought-iron railings & square chamfered stone piers
    piers = [(-1.86, -0.32), (-1.86, 0.78), (-1.86, 1.84), (-1.28, -0.32),
             (1.86, -0.56), (1.86, 0.44), (1.20, -0.56)]
    for px, py in piers:
        hb.stone_pier(px, py, 0.72, 0.42)
    hb.railing_span((-1.86, -0.32), (-1.86, 0.78), 0.72)
    hb.railing_span((-1.86, 0.78),  (-1.86, 1.84), 0.72)
    hb.railing_span((-1.86, -0.32), (-1.28, -0.32), 0.72)
    hb.railing_span((1.20, -0.56),  (1.86, -0.56), 0.72)
    hb.railing_span((1.86, -0.56),  (1.86, 0.44),  0.72)

    # =========================================================================
    # B. SCULPTED SLOPING DAMP SAND COVE & ABYSSAL TIDEWATER DIORAMA
    # =========================================================================
    nx, ny = 28, 24
    xs = [-1.94 + 3.88 * i / (nx - 1) for i in range(nx)]
    ys = [-1.94 + 2.12 * j / (ny - 1) for j in range(ny)]
    sand_bm = bmesh.new()
    top_v = [[sand_bm.verts.new((xs[i], ys[j], sand_z(xs[i], ys[j]))) for j in range(ny)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(ny - 1):
            xm = 0.5 * (xs[i] + xs[i + 1])
            ym = 0.5 * (ys[j] + ys[j + 1])
            f = sand_bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            f.material_index = hb.mat_idx["sand_dry" if ym > shore_y(xm) + 0.16 else "sand_wet"]
            f.smooth = True
    # Sealed vertical cutaway diorama skirt walls down to Z=0.00 (front, left, right)
    bot_front = [sand_bm.verts.new((xs[i], ys[0], 0.0)) for i in range(nx)]
    for i in range(nx - 1):
        f = sand_bm.faces.new((bot_front[i], bot_front[i + 1], top_v[i + 1][0], top_v[i][0]))
        f.material_index = hb.mat_idx["sand_wet"]
        f.smooth = False
    bot_left = [sand_bm.verts.new((xs[0], ys[j], 0.0)) for j in range(ny)]
    for j in range(ny - 1):
        f = sand_bm.faces.new((bot_left[j + 1], bot_left[j], top_v[0][j], top_v[0][j + 1]))
        f.material_index = hb.mat_idx["sand_wet"] if ys[j] < shore_y(xs[0]) + 0.14 else hb.mat_idx["sand_dry"]
        f.smooth = False
    bot_right = [sand_bm.verts.new((xs[-1], ys[j], 0.0)) for j in range(ny)]
    for j in range(ny - 1):
        f = sand_bm.faces.new((bot_right[j], bot_right[j + 1], top_v[-1][j + 1], top_v[-1][j]))
        f.material_index = hb.mat_idx["sand_wet"] if ys[j] < shore_y(xs[-1]) + 0.14 else hb.mat_idx["sand_dry"]
        f.smooth = False
    bmesh.ops.recalc_face_normals(sand_bm, faces=sand_bm.faces[:])
    # Transfer preserving per-face material_index
    vmap = {v: hb.bm.verts.new(v.co) for v in sand_bm.verts}
    for f in sand_bm.faces:
        try:
            nf = hb.bm.faces.new(tuple(vmap[v] for v in f.verts))
            nf.material_index = f.material_index
            nf.smooth = f.smooth
        except ValueError:
            pass
    sand_bm.free()

    # Abyssal Cove Water Block (sealed vertical front & side cutaway planes)
    wnx, wny = 26, 14
    wxs = [-1.94 + 3.88 * i / (wnx - 1) for i in range(wnx)]
    w_bm = bmesh.new()
    wv = []
    for i in range(wnx):
        y_end = shore_y(wxs[i]) + 0.08
        col = []
        for j in range(wny):
            wy = -1.94 + (y_end + 1.94) * j / (wny - 1)
            col.append(w_bm.verts.new((wxs[i], wy, water_z(wxs[i], wy))))
        wv.append(col)
    for i in range(wnx - 1):
        for j in range(wny - 1):
            w_bm.faces.new((wv[i][j], wv[i + 1][j], wv[i + 1][j + 1], wv[i][j + 1]))
    # Sealed vertical water walls (front, left, right down to seabed Z=0.05)
    wbf = [w_bm.verts.new((wxs[i], -1.94, 0.05)) for i in range(wnx)]
    for i in range(wnx - 1):
        w_bm.faces.new((wbf[i], wbf[i + 1], wv[i + 1][0], wv[i][0]))
    wbl = [w_bm.verts.new((-1.94, wv[0][j].co.y, 0.06)) for j in range(wny)]
    for j in range(wny - 1):
        w_bm.faces.new((wbl[j + 1], wbl[j], wv[0][j], wv[0][j + 1]))
    wbr = [w_bm.verts.new((1.94, wv[-1][j].co.y, 0.06)) for j in range(wny)]
    for j in range(wny - 1):
        w_bm.faces.new((wbr[j], wbr[j + 1], wv[-1][j + 1], wv[-1][j]))
    bmesh.ops.recalc_face_normals(w_bm, faces=w_bm.faces[:])
    hb._add(w_bm, "cove_water", smooth=True)

    # Flat organic frothy seafoam ribbons hugging the sinuous shoreline!
    foam_pts1 = [(x, shore_y(x) + 0.02 + 0.02 * math.sin(x * 5.2), water_z(x, shore_y(x)) + 0.012)
                 for x in [-1.86 + 3.72 * i / 30.0 for i in range(31)]]
    hb.flat_foam_ribbon(foam_pts1, half_w=lambda t: 0.065 + 0.030 * math.sin(t * 21.0), thickness=0.009)
    foam_pts2 = [(x, shore_y(x) - 0.20 + 0.04 * math.cos(x * 4.4), water_z(x, shore_y(x) - 0.20) + 0.010)
                 for x in [-1.62 + 2.80 * i / 20.0 for i in range(21)]]
    hb.flat_foam_ribbon(foam_pts2, half_w=lambda t: 0.038 + 0.022 * math.cos(t * 17.0), thickness=0.007)

    # =========================================================================
    # C. BREAKOUT 01 — VINTAGE TEAK BATHING CABANA (cx=-0.62, cy=+1.10)
    # =========================================================================
    cx_c, cy_c, cz_c = -0.62, 1.10, 0.72
    W_c, D_c, H_c = 1.72, 0.96, 1.18
    # Base plinth skirt & interior dark floor
    hb.box("teak_dark", cx_c, cy_c, cz_c + 0.05, W_c + 0.06, D_c + 0.06, 0.10, bevel=0.010)
    # Rear & side walls + front left/right wall piers framing recessed center vestibule!
    hb.box("varnished_teak", cx_c, cy_c + D_c * 0.5 - 0.06, cz_c + 0.62, W_c, 0.12, 1.08, bevel=0.008)
    for sgn in (-1.0, 1.0):
        hb.box("varnished_teak", cx_c + sgn * (W_c * 0.5 - 0.06), cy_c, cz_c + 0.62, 0.12, D_c, 1.08, bevel=0.008)
        # Side wainscoting molding panels
        hb.box("teak_dark", cx_c + sgn * (W_c * 0.5 + 0.008), cy_c, cz_c + 0.60, 0.022, 0.74, 0.88, bevel=0.006)
    # Recessed dark center vestibule interior back wall + inner lifebuoy
    hb.box("teak_dark", cx_c, cy_c + 0.12, cz_c + 0.62, 0.56, 0.44, 1.04, bevel=0.006)
    hb.lifebuoy(cx_c, cy_c - 0.09, cz_c + 0.66, R=0.10, r=0.028, rot=(math.pi * 0.5, 0, 0))
    # Front bay framing pilasters & top lintel
    for px in (cx_c - 0.84, cx_c - 0.28, cx_c + 0.28, cx_c + 0.84):
        hb.box("teak_dark", px, cy_c - D_c * 0.5 + 0.02, cz_c + 0.62, 0.085, 0.09, 1.08, bevel=0.008)
    hb.box("teak_dark", cx_c, cy_c - D_c * 0.5 + 0.02, cz_c + 1.08, W_c + 0.04, 0.10, 0.16, bevel=0.008)

    # Twin Louvered Slatted Teak Doors (left & right bays!)
    for dcx in (cx_c - 0.56, cx_c + 0.56):
        dy = cy_c - D_c * 0.5 + 0.015
        hb.box("teak_dark",      dcx, dy, cz_c + 0.54, 0.48, 0.045, 0.94, bevel=0.006)
        # Lower raised wood wainscoting panel
        hb.box("varnished_teak", dcx, dy - 0.018, cz_c + 0.26, 0.38, 0.032, 0.32, bevel=0.006)
        # Upper louvered slats (8 angled individual slats per door!)
        for si in range(8):
            hb.box("varnished_teak", dcx, dy - 0.020, cz_c + 0.50 + si * 0.056, 0.38, 0.034, 0.026, rot=(0.42, 0, 0), bevel=0.003)
        # Tiny brass doorknob
        hb.sphere("brass_bright", dcx + (0.19 if dcx < cx_c else -0.19), dy - 0.045, cz_c + 0.46, 0.018, segs=7, rings=5)

    # Faded Navy & Cream Striped Canvas Awning (14 alternating strips + scalloped valance!)
    aw_x0, aw_x1 = cx_c - 0.44, cx_c + 0.88
    aw_y0, aw_y1 = cy_c - D_c * 0.5, cy_c - D_c * 0.5 - 0.48
    aw_z0, aw_z1 = cz_c + 1.04, cz_c + 0.72
    n_str = 14
    sw = (aw_x1 - aw_x0) / n_str
    slope_ang = math.atan2(aw_z0 - aw_z1, aw_y0 - aw_y1)
    aw_len = math.hypot(aw_y0 - aw_y1, aw_z0 - aw_z1)
    for i in range(n_str):
        sx = aw_x0 + (i + 0.5) * sw
        mk = "canvas_navy" if i % 2 == 0 else "canvas_cream"
        hb.box(mk, sx, 0.5 * (aw_y0 + aw_y1), 0.5 * (aw_z0 + aw_z1), sw + 0.003, aw_len, 0.028, rot=(slope_ang, 0, 0), bevel=0.004)
        # Scalloped valance flap along front edge
        hb.box(mk, sx, aw_y1, aw_z1 - 0.058, sw + 0.002, 0.024, 0.115, bevel=0.005)
        hb.cyl(mk, sx, aw_y1, aw_z1 - 0.112, sw * 0.48, sw * 0.48, 0.024, segs=8, rot=(math.pi * 0.5, 0, 0))
    # Triangular side fabric gussets closing awning ends
    for sx in (aw_x0 + 0.015, aw_x1 - 0.015):
        bw = bmesh.new()
        v0 = bw.verts.new((sx, aw_y0, aw_z0))
        v1 = bw.verts.new((sx, aw_y1, aw_z1))
        v2 = bw.verts.new((sx, aw_y0, aw_z1))
        bw.faces.new((v0, v1, v2))
        bmesh.ops.solidify(bw, geom=list(bw.faces), thickness=0.018)
        bmesh.ops.recalc_face_normals(bw, faces=bw.faces[:])
        hb._add(bw, "canvas_navy", smooth=False)

    # Multi-tier teak cornice eaves (Z=1.88..1.96)
    hb.box("teak_dark",      cx_c, cy_c, cz_c + 1.18, W_c + 0.16, D_c + 0.16, 0.06, bevel=0.008)
    hb.box("varnished_teak", cx_c, cy_c, cz_c + 1.23, W_c + 0.24, D_c + 0.24, 0.055, bevel=0.008)

    # Standing-Seam Verdigris Copper Bellcast Hipped Roof (Z=1.96..2.50)
    rz0, rz1 = cz_c + 1.25, cz_c + 1.78
    hx0, hy0 = W_c * 0.5 + 0.14, D_c * 0.5 + 0.14
    hx1 = 0.44  # ridge half-length
    rb = bmesh.new()
    rings_r = []
    n_rt = 6
    for j in range(n_rt + 1):
        t = j / n_rt
        f = 1.0 - math.pow(1.0 - t, 1.48)  # subtle concave bellcast curve
        cx_h = hx0 + (hx1 - hx0) * f
        cy_h = hy0 * (1.0 - f) + 0.025 * f
        zz = rz0 + (rz1 - rz0) * t
        rings_r.append([
            rb.verts.new((cx_c - cx_h, cy_c - cy_h, zz)),
            rb.verts.new((cx_c + cx_h, cy_c - cy_h, zz)),
            rb.verts.new((cx_c + cx_h, cy_c + cy_h, zz)),
            rb.verts.new((cx_c - cx_h, cy_c + cy_h, zz)),
        ])
    for j in range(n_rt):
        for k in range(4):
            nk = (k + 1) % 4
            rb.faces.new((rings_r[j][k], rings_r[j][nk], rings_r[j + 1][nk], rings_r[j + 1][k]))
    rb.faces.new(tuple(rings_r[-1]))
    bmesh.ops.recalc_face_normals(rb, faces=rb.faces[:])
    hb._add(rb, "verdigris_copper", smooth=True)

    # Raised standing copper ribs along front & back slopes
    for ri in range(7):
        u = -0.82 + ri * 0.273
        for sy_s in (-1.0, 1.0):
            rib_pts = []
            for j in range(n_rt + 1):
                t = j / n_rt
                f = 1.0 - math.pow(1.0 - t, 1.48)
                rx = cx_c + u * (hx0 + (hx1 - hx0) * f)
                ry = cy_c + sy_s * (hy0 * (1.0 - f) + 0.025 * f)
                rz = rz0 + (rz1 - rz0) * t + 0.012
                rib_pts.append((rx, ry, rz))
            hb.tube("verdigris_copper", rib_pts, radius=0.013, segs=5)
    # Bronze hip ribs & brass ridge bar + pierced cresting + 2 turned urn finials!
    for sx in (-1.0, 1.0):
        for sy_s in (-1.0, 1.0):
            hip = []
            for j in range(n_rt + 1):
                t = j / n_rt
                f = 1.0 - math.pow(1.0 - t, 1.48)
                hip.append((cx_c + sx * (hx0 + (hx1 - hx0) * f), cy_c + sy_s * (hy0 * (1.0 - f) + 0.025 * f), rz0 + (rz1 - rz0) * t + 0.014))
            hb.tube("brass_aged", hip, radius=0.018, segs=6)
    hb.tube("brass_aged", [(cx_c - hx1, cy_c, rz1 + 0.02), (cx_c + hx1, cy_c, rz1 + 0.02)], radius=0.026, segs=7)
    for fi_x in (-hx1, hx1):
        hb.lathe("brass_bright", cx_c + fi_x, cy_c, rz1 + 0.02, [(0.045, 0.0), (0.022, 0.04), (0.048, 0.09), (0.020, 0.14), (0.008, 0.21)], segs=10)
    for cx_p in range(7):
        px = cx_c - hx1 + 0.12 + cx_p * 0.106
        hb.cyl("brass_aged", px, cy_c, rz1 + 0.075, 0.010, 0.006, 0.085, segs=6)

    # Hero Cabana Props: Side Lifebuoy, Hanging Brass Ship's Bell & 2 Warm Lanterns
    hb.lifebuoy(cx_c - W_c * 0.5 - 0.045, cy_c - 0.02, cz_c + 0.62, R=0.14, r=0.040, rot=(0, math.pi * 0.5, 0))
    # Brass Ship's Bell on scroll bracket (front-left corner, clear of lantern!)
    bx_l, by_l, bz_l = cx_c - W_c * 0.5 - 0.06, cy_c - D_c * 0.5 - 0.10, cz_c + 0.98
    hb.box("iron_forged", bx_l + 0.02, by_l + 0.06, bz_l + 0.06, 0.10, 0.14, 0.024, bevel=0.004)
    hb.lathe("brass_aged", bx_l - 0.02, by_l - 0.02, bz_l - 0.09, [(0.068, 0.0), (0.052, 0.03), (0.036, 0.08), (0.022, 0.12)], segs=12)
    hb.sphere("brass_aged", bx_l - 0.02, by_l - 0.02, bz_l - 0.10, 0.016, segs=6, rings=5)
    # Flanking warm wall lanterns (clear of awning & bell!)
    hb.wall_lantern(cx_c - 0.72, cy_c - D_c * 0.5 - 0.13, cz_c + 0.66, dir_y=-1.0)
    hb.wall_lantern(cx_c + 0.76, cy_c - D_c * 0.5 - 0.13, cz_c + 0.66, dir_y=-1.0)

    # =========================================================================
    # D. BREAKOUT 02 — 4 TEAK LOUNGERS, 2 SIDE TABLES & 2 STRIPED PARASOLS
    # =========================================================================
    for lx, ly, lyaw in ((-0.98, -0.36, 0.04), (-0.46, -0.34, 0.02), (0.20, -0.32, -0.02), (0.74, -0.34, -0.04)):
        hb.lounger(lx, ly, yaw=lyaw)
    hb.side_table(-0.72, -0.35)
    hb.side_table( 0.47, -0.33)
    # 2 Muted Striped 8-Gore Parasols (navy/cream & burgundy/cream — cleanly forward & clear of awning!)
    hb.parasol(-0.72, -0.22, stripe_mat="canvas_navy",     tilt=(0.14, -0.06, 0.2), radius=0.52, height=1.16)
    hb.parasol( 0.47, -0.18, stripe_mat="canvas_burgundy", tilt=(0.12,  0.06, 0.5), radius=0.52, height=1.14)

    # =========================================================================
    # E. BREAKOUT 03 — HALF-BURIED RECLINING ELDRITCH STELE, SHELL & ANCHOR
    # =========================================================================
    # Half-buried mossy carved Kraken stele reclining organically in wet sand & surf (matching beach-spec.png!)
    hb.eldritch_stele(-0.68, -1.06, 0.20, rot=(-1.04, 0.22, -0.44))
    # Washed-up ribbed nautilus shell on wet sand
    hb.nautilus_shell(0.24, -0.82, sand_z(0.24, -0.82) + 0.02, scale=1.10, yaw=0.72)

    # Craggy wet basalt boulders emerging from right-side cove & surf
    boulders = [
        (1.42, -0.96, 0.28, 0.34, 0.28, 0.24, 101),
        (1.18, -0.78, 0.26, 0.22, 0.20, 0.16, 102),
        (1.64, -0.74, 0.34, 0.24, 0.22, 0.20, 103),
        (1.52, -1.32, 0.22, 0.26, 0.22, 0.16, 104),
        (-1.58,-1.08, 0.22, 0.24, 0.20, 0.15, 105),
    ]
    for bx, by, bz, rx, ry, rz, sd in boulders:
        hb.rock("basalt_wet", bx, by, bz, rx, ry, rz, seed=sd, subdiv=2)
    # Soft flat organic foam curls lapping reclining stele & hero boulder
    hb.flat_foam_ribbon([(-0.68 + math.cos(a) * 0.40, -1.06 + math.sin(a) * 0.34, 0.282) for a in [math.pi * (-0.95 + 1.15 * i / 12.0) for i in range(13)]], half_w=0.052, thickness=0.008)
    hb.flat_foam_ribbon([(1.42 + math.cos(a) * 0.38, -0.96 + math.sin(a) * 0.34, 0.282) for a in [math.pi * (0.2 + 1.6 * i / 14.0) for i in range(15)]], half_w=0.048, thickness=0.008)

    # Barnacled Rusted Iron Anchor perched prominently against right boulder + 16-link chain
    hb.barnacled_anchor(1.14, -1.06, 0.56, rot=(-0.54, -0.34, 0.48))

    # =========================================================================
    # F. BACK-RIGHT MOSSY ROCKERY, FERN ROSETTES & 2 LEANING COASTAL PALMS
    # =========================================================================
    rockery = [
        (0.92, 1.38, 0.90, 0.44, 0.38, 0.28, 201),
        (1.36, 1.12, 0.88, 0.40, 0.36, 0.24, 202),
        (1.14, 0.86, 0.82, 0.30, 0.28, 0.18, 203),
        (0.66, 1.62, 0.84, 0.32, 0.26, 0.20, 204),
    ]
    for bx, by, bz, rx, ry, rz, sd in rockery:
        hb.rock("basalt_wet" if sd % 2 == 1 else "granite_moss", bx, by, bz, rx, ry, rz, seed=sd, subdiv=2)
    for fx, fy, fz, fsc, fsd in (
        (0.76, 1.18, 0.78, 1.05, 301),
        (1.20, 1.48, 0.84, 1.10, 302),
        (1.52, 0.84, 0.78, 0.92, 303),
        (0.98, 0.74, 0.74, 0.88, 304),
        (0.56, 1.38, 0.76, 0.94, 305),
    ):
        hb.fern_rosette(fx, fy, fz, scale=fsc, seed=fsd)

    # 2 Sculpted Leaning Coastal Fan Palms rooted solidly inside rockery
    hb.coastal_palm(0.96, 1.42, 0.90, 0.80, 1.18, 2.74, n_fronds=12, scale=1.08, seed=71)
    hb.coastal_palm(1.30, 1.08, 0.86, 1.40, 0.90, 2.28, n_fronds=11, scale=0.88, seed=89)

    # =========================================================================
    # G. ORGANIC ISLAND INTEGRATION: 10 LUSH 3D IVY VINES & BASE FERN TUFTS
    # =========================================================================
    ivy_specs = [
        # Left retaining wall & balustrade corner creeping up from island grass!
        ([(-1.95, -0.20, 0.08), (-1.96, 0.28, 0.36), (-1.94, 0.78, 0.68), (-1.86, 1.12, 0.82)], (-1, 0, 0.25), 1.06, 701),
        ([(-1.95,  1.05, 0.08), (-1.96, 1.45, 0.42), (-1.90, 1.80, 0.74), (-1.62, 1.84, 0.78)], (-1, 0, 0.25), 1.04, 702),
        # Left wing front corner spilling down toward sand!
        ([(-1.82, -0.38, 0.72), (-1.62, -0.39, 0.56), (-1.38, -0.38, 0.42)], (0, -1, 0.20), 0.94, 703),
        # Front promenade retaining wall trailing moss-ivy behind the loungers!
        ([(-1.12,  0.14, 0.72), (-0.72,  0.13, 0.56), (-0.32,  0.14, 0.46)], (0, -1, 0.15), 0.90, 704),
        ([(0.24,   0.14, 0.72), (0.64,   0.13, 0.58), (0.98,   0.14, 0.46)], (0, -1, 0.15), 0.90, 705),
        # Right boardwalk quay outer wall & rockery ivy!
        ([(1.95,  -0.42, 0.08), (1.96,  0.04, 0.38), (1.94,  0.54, 0.70), (1.82,  0.84, 0.78)], (1, 0, 0.25), 1.04, 706),
        ([(1.95,   0.86, 0.08), (1.96,  1.34, 0.42), (1.88,  1.76, 0.74)], (1, 0, 0.25), 1.02, 707),
        ([(1.32,  -0.63, 0.72), (1.58, -0.64, 0.54), (1.82, -0.62, 0.38)], (0, -1, 0.18), 0.92, 708),
        # Rear masonry retaining wall lush ivy!
        ([(-1.32,  1.95, 0.08), (-0.72,  1.96, 0.40), (-0.12,  1.92, 0.72)], (0, 1, 0.25), 1.04, 709),
        ([(0.48,   1.95, 0.08), (1.06,   1.96, 0.42), (1.58,   1.90, 0.76)], (0, 1, 0.25), 1.04, 710),
    ]
    for pts, nrm_v, sc, sd in ivy_specs:
        hb.ivy_vine(pts, normal_dir=nrm_v, leaf_scale=sc, seed=sd, leaf_density=3)
    # Low coastal fern rosettes softening back/side stone-to-grass base seam!
    for fx, fy, fz, fsc, fsd in (
        (-1.84, 0.12, 0.04, 0.96, 751), (-1.84, 1.32, 0.04, 1.02, 752),
        ( 1.84, 0.18, 0.04, 0.96, 753), ( 1.84, 1.38, 0.04, 1.02, 754),
        (-1.20, 1.84, 0.04, 0.98, 755), ( 0.35, 1.84, 0.04, 0.98, 756),
    ):
        hb.fern_rosette(fx, fy, fz, scale=fsc, seed=fsd)

    mesh = bpy.data.meshes.new("Beach_Zone_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Beach_Zone_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_beach(obj, mats, tex_size=2048):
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
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0024, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    ao_size = tex_size // 2
    it = bpy.data.images.new("BeachScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("BeachAO", ao_size, ao_size, alpha=False, float_buffer=True)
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
            bpy.ops.object.bake(type=bt, margin=6 if ti.size[0] >= 2048 else 4, use_clear=True)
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
        an.samples = 6
        an.only_local = True
        an.inputs['Distance'].default_value = 0.75
        nt.links.new(an.outputs['AO'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.0
        ans[mk] = an
    ar = bp('EMIT', 3, ia)
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ans[mk])
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]

    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    aou = np.repeat(np.repeat(aos, 2, axis=0), 2, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]
    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.22 + 0.78 * np.power(aov, 1.44)), 0, 1), 1 / 2.04) * 0.88, 0, 0.88)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.06, 1.0), 1.75)
    mc = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.42 * (1 - mc) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * mc) * (0.35 + 0.65 * aov), 0, 0.94)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.56, 0, 1), 1 / 2.05), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    def sw(arr, fn, q=92):
        op = os.path.join(MODELS_DIR, fn)
        im = bpy.data.images.new(fn, tex_size, tex_size, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(arr.ravel())
        im.filepath_raw = op
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = q
        im.save()
        bpy.data.images.remove(im)
        return op
    pa = sw(alb, "beach-zone-albedo.webp", 92)
    pn = sw(nrm, "beach-zone-normal.webp", 96)
    ps = sw(spc, "beach-zone-spec.webp", 88)
    pe = sw(emi, "beach-zone-emissive.webp", 88)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Beach_Zone_Baked_PBR")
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
    nm.inputs['Strength'].default_value = 0.95
    links.new(lt(pn, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], b.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(ps, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], b.inputs['Roughness'])
    links.new(lt(pe, False).outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.45
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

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
    add_l("Sun", 'SUN', 3.4, (1.0, 0.92, 0.80), (6, -7, 8), (48, 12, 36))
    add_l("Fill", 'AREA', 165, (0.68, 0.82, 0.95), (-6.2, -4.4, 5.2), (60, 0, -64), 6.0)
    add_l("Rim", 'AREA', 135, (1.0, 0.84, 0.64), (3.0, 6.2, 4.8), (118, 0, 15), 5.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1)
        bg.inputs[1].default_value = 0.66
    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 6.25
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.08))
    cp = ic + Vector((-6.2, -7.2, 4.8)).normalized() * 14.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-beach.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 38
    co.location = Vector((-5.65, -6.25, 4.05))
    co.rotation_euler = (Vector((0.0, 0.05, 1.00)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "beach_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout close-up 01: Vintage Teak Bathing Cabana
    cd.lens = 46
    co.location = Vector((-2.45, -1.65, 2.35))
    co.rotation_euler = (Vector((-0.55, 0.88, 1.48)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "beach_cabana_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout close-up 02: Teak Loungers & Striped Parasols
    co.location = Vector((-2.15, -2.55, 1.85))
    co.rotation_euler = (Vector((-0.10, -0.18, 0.65)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "beach_loungers_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout close-up 03: Eldritch Stele, Nautilus Shell & Barnacled Anchor
    co.location = Vector((-0.85, -3.55, 1.75))
    co.rotation_euler = (Vector((0.35, -1.02, 0.28)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "beach_stele_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp_f = os.path.join(BLENDER_DIR, "beach-zone.blend")
    gp_f = os.path.join(BLENDER_DIR, "beach-zone.glb")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=bp_f, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=gp_f, export_format='GLB', use_selection=False)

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
        cx_v, cy_v, cz_v = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
        na_v = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
        if cx_v * na_v[0] + cy_v * na_v[1] + cz_v * na_v[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}
    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{"name": "beach_zone_baked_hero", "id": "beach_zone_baked_hero", "uniqueId": 6001, "ambient": [0, 0, 0], "diffuse": [0.74, 0.72, 0.70], "specular": [0.85, 0.85, 0.85], "emissive": [1, 1, 1], "specularPower": 42, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8, "invertNormalMapX": False, "invertNormalMapY": False, "diffuseTexture": ts("beach-zone-albedo.webp"), "bumpTexture": ts("beach-zone-normal.webp", 0.9), "specularTexture": ts("beach-zone-spec.webp"), "emissiveTexture": ts("beach-zone-emissive.webp", 1.0)}],
        "meshes": [{"name": "beach_zone_hero_baked", "id": "beach_zone_hero_baked", "uniqueId": 6002, "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1, "materialId": "beach_zone_baked_hero", "materialUniqueId": 6001, "positions": pl, "normals": nl, "uvs": ul, "indices": il, "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}]}],
        "lights": [], "cameras": [],
    }
    op = os.path.join(MODELS_DIR, "beach-zone.babylon")
    with open(op, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    print(f"[HERO BEACH v1 -> beach-zone.babylon] draw_calls=1, verts={len(pl)//3}, tris={len(il)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_beach_geometry(mats)
    bake_and_export_beach(obj, mats, 2048)


if __name__ == "__main__":
    main()
