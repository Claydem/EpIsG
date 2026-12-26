"""Hero Sector V Building 3/5: 'Зал собраний' (hall, 3x3 tiles — Pure Neon AAA 2K PBR)
Subterranean Ritual Assembly Hall (Open-Top Cutaway) — Exact 1:1 Match to assets/concepts/hall-spec.png!

Orientation: Built for EpIslG isometric underground camera at (+X, -Y, +Z) Blender -> (+X, +Y, -Z) Babylon:
- TALL GOTHIC WALLS along Back-Right (+Y, grand apse wall) & Back-Left (-X, blind arcade wall)
- STEPPED-LOW CUTAWAY WALLS along Front-Left (-Y) & Front-Right (+X) so interior is 100% unobstructed!

ZERO All-Seeing Eyes, ZERO Masonic symbols, ZERO pentagrams — pure Lovecraftian Gothic subterranean architecture:
- A. Heavy damp basalt flagstone chamber slab (X, Y in [-2.92, +2.92], Z=0..0.26) with recessed octagonal
     dark-obsidian ritual pit inlaid with raised tarnished-bronze abyssal spiral & wave rings (Breakout 02)
- B. Breakout 01: Tall Rear-Right (+Y) Gothic Apse Wall with monumental pointed stone arch, sculpted 3D Kraken /
     Octopus-tentacle relief medallion inside the arch, curling sea-serpent spandrels, hanging forged-iron
     dungeon chains/manacles on iron wall rings, tattered burgundy velvet banners & carved ceremonial lectern/altar
     with glowing 3-branch brass candelabrum
- C. Breakout 03: Tall Rear-Left (-X) Gothic Blind-Arcade Wall with 3 pointed molded stone bays, fluted Gothic
     pilasters topped with sculpted crouching gargoyle capitals, twin warm glowing wrought-iron torch sconces,
     and 4 carved dark-oak monastic pews facing the altar & sunken spiral floor
- D. Stepped-low cutaway front basalt masonry walls, 4 glowing bronze corner fire braziers, recessed iron floor
     drainage grates, scattered votive wax candle clusters & unified BVHTree 3D subterranean moss + cracks
- 2K Cycles procedural PBR bake -> 1 draw call hall.babylon + icon-hall.png
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator, upgrade_materials_with_cracks_and_moss

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Dark Subterranean Basalt Gothic)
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.44, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Dark wet basalt flags, carved gothic ashlar, relief sculpture stone & glossy carved obsidian floor
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("basalt_wall",   (0.056, 0.062, 0.065), (0.145, 0.152, 0.152), (0.242, 0.248, 0.242), True,  0.78, 0.56),
        ("basalt_floor",  (0.048, 0.054, 0.056), (0.128, 0.136, 0.136), (0.218, 0.224, 0.218), True,  0.66, 0.48),
        ("basalt_carved", (0.088, 0.092, 0.090), (0.202, 0.206, 0.198), (0.312, 0.316, 0.302), False, 0.72, 0.44),
        ("obsidian_pit",  (0.016, 0.020, 0.026), (0.042, 0.048, 0.060), (0.082, 0.090, 0.108), False, 0.26, 0.24),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=9.0, rough=0.70, dist=0.30)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.74)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.2
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.22, 0.22, 0.22)), (0.024, (1.0, 1.0, 1.0))])
        _, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        _, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.65
        links.new(rp.outputs['Color'], mca)
        links.new(cr.outputs['Color'], mcb)
        col_out = mco
        if mossy:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.08, (0.18, 0.34, 0.14)), (0.58, (1.0, 1.0, 1.0))])
            _, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.65
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.015)

    # Carved Dark Oak (monastic pews, altar panel)
    m, nt, nodes, links, bsdf, tc = make_base("oak_dark")
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.5, 8.0, 1.5)
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nw = add_noise(nodes, links, mp.outputs['Vector'], 5.5, detail=8.0, rough=0.72, dist=0.42)
    rw = add_ramp(nodes, links, nw.outputs['Fac'], [
        (0.18, (0.042, 0.022, 0.012)),
        (0.54, (0.112, 0.058, 0.030)),
        (0.88, (0.185, 0.102, 0.052)),
    ])
    links.new(rw.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.56
    add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.30, dist=0.010)

    # Tattered Crimson-Burgundy Ritual Velvet Banners
    m, nt, nodes, links, bsdf, tc = make_base("velvet_burgundy")
    nv = add_noise(nodes, links, tc.outputs['Object'], 9.0, detail=7.0, rough=0.72, dist=0.25)
    rv = add_ramp(nodes, links, nv.outputs['Fac'], [
        (0.18, (0.135, 0.018, 0.024)),
        (0.56, (0.285, 0.038, 0.048)),
        (0.88, (0.425, 0.068, 0.072)),
    ])
    links.new(rv.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.88
    add_bump(nodes, links, nv.outputs['Fac'], bsdf, strength=0.24, dist=0.008)

    # Oxidized Forged Iron (chains, manacles, floor grates, torch sconces)
    m, nt, nodes, links, bsdf, tc = make_base("iron_dungeon")
    ni = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.66)
    ri = add_ramp(nodes, links, ni.outputs['Fac'], [
        (0.20, (0.026, 0.028, 0.032)),
        (0.58, (0.064, 0.066, 0.072)),
        (0.88, (0.145, 0.095, 0.068)),
    ])
    links.new(ri.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.86
    bsdf.inputs['Roughness'].default_value = 0.52
    add_bump(nodes, links, ni.outputs['Fac'], bsdf, strength=0.24, dist=0.008)

    # Tarnished Aged Bronze / Gold Inlay (spiral floor rings, candelabra, braziers, banner rods)
    m, nt, nodes, links, bsdf, tc = make_base("bronze_ritual")
    nb2 = add_noise(nodes, links, tc.outputs['Object'], 12.0, detail=6.0, rough=0.58)
    rb2 = add_ramp(nodes, links, nb2.outputs['Fac'], [
        (0.18, (0.195, 0.135, 0.048)),
        (0.54, (0.425, 0.302, 0.112)),
        (0.88, (0.645, 0.478, 0.195)),
    ])
    links.new(rb2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.90
    bsdf.inputs['Roughness'].default_value = 0.34
    add_bump(nodes, links, nb2.outputs['Fac'], bsdf, strength=0.14, dist=0.005)

    # Melted Votive Candle Wax, Pitch-Dark Void & Fiery Warm Amber Torch/Brazier Flame!
    m, nt, nodes, links, bsdf, tc = make_base("candle_wax")
    bsdf.inputs['Base Color'].default_value = (0.76, 0.70, 0.54, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.52

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.006, 0.007, 0.010, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.98

    m, nt, nodes, links, bsdf, tc = make_base("flame_amber")
    bsdf.inputs['Base Color'].default_value = (0.94, 0.24, 0.02, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (0.98, 0.13, 0.008, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. Subterranean Gothic Cutaway Hall Builder (3x3 = [-2.92, +2.92])
# ---------------------------------------------------------------------------
class HallBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.mat_idx = {}
        self.mat_list = []

    def mi(self, k):
        if k not in self.mat_idx:
            self.mat_idx[k] = len(self.mat_list)
            self.mat_list.append(k)
        return self.mat_idx[k]

    def _add(self, b2, mk, smooth=False):
        idx = self.mi(mk)
        vm = {}
        for v in b2.verts:
            vm[v] = self.bm.verts.new(v.co)
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vm[v] for v in f.verts])
                nf.material_index = idx
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.014, segs=2, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(b2, geom=list(b2.edges), offset=min(bevel, min(sx, sy, sz) * 0.34),
                            segments=segs, affect='EDGES', clamp_overlap=True)
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=12, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, r, sx=1.0, sy=1.0, sz=1.0, segs=12, rings=8):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=r)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=True)

    def tube(self, mk, pts, radius=0.03, segs=8, closed=False, smooth=True):
        pts_v = [Vector(p) for p in pts]
        n = len(pts_v)
        if n < 2:
            return
        b2 = bmesh.new()
        rings = []
        prev_u = None
        for i, p in enumerate(pts_v):
            if i == 0:
                t = (pts_v[1] - pts_v[0]).normalized()
            elif i == n - 1:
                t = (pts_v[-1] - pts_v[-2]).normalized()
            else:
                t = (pts_v[i + 1] - pts_v[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0, 0, 1))
            if prev_u is None:
                up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                u = t.cross(up).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                u = u.normalized() if u.length > 1e-6 else t.cross(Vector((0, 0, 1))).normalized()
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

    def pointed_arch_rib(self, mk, cx, cy, z_spring, half_w, arch_h, axis='Y', r=0.055):
        """Crisp Gothic pointed lancet arch rib facing -Y (axis='Y') or +X (axis='X')."""
        pts = []
        # Left arc rising to pointed apex
        for k in range(9):
            t = k / 8.0
            u = -half_w + half_w * t
            z = z_spring + math.sin(t * math.pi * 0.5) * arch_h * (0.85 + 0.15 * t)
            pts.append((cx + u, cy, z) if axis == 'Y' else (cx, cy + u, z))
        # Right arc descending from pointed apex
        for k in range(1, 9):
            t = 1.0 - k / 8.0
            u = half_w - half_w * t
            z = z_spring + math.sin(t * math.pi * 0.5) * arch_h * (0.85 + 0.15 * t)
            pts.append((cx + u, cy, z) if axis == 'Y' else (cx, cy + u, z))
        self.tube(mk, pts, radius=r, segs=8)

    def gothic_pillar(self, px, py, z_bot, z_top, facing='Y', with_gargoyle=True):
        """Fluted Gothic wall pilaster with molded plinth, capital & optional crouching stone gargoyle corbel."""
        h = z_top - z_bot
        self.box("basalt_carved", px, py, z_bot + 0.14, 0.34, 0.34, 0.28, bevel=0.015)
        self.box("basalt_carved", px, py, z_bot + 0.31, 0.28, 0.28, 0.08, bevel=0.012)
        self.box("basalt_wall",   px, py, z_bot + h * 0.5, 0.22, 0.22, h - 0.56, bevel=0.012)
        # Engaged half-shafts
        for ox, oy in ((-0.10, -0.08), (0.10, -0.08), (-0.10, 0.08), (0.10, 0.08)):
            self.cyl("basalt_carved", px + ox, py + oy, z_bot + h * 0.5, 0.042, 0.042, h - 0.52, segs=8)
        self.box("basalt_carved", px, py, z_top - 0.22, 0.32, 0.32, 0.14, bevel=0.014)
        self.box("basalt_carved", px, py, z_top - 0.08, 0.38, 0.38, 0.14, bevel=0.014)
        if with_gargoyle:
            # Crouching Lovecraftian sea-gargoyle perched on stone corbel protruding inward!
            dx, dy = (0.0, -0.22) if facing == 'Y' else (0.22, 0.0)
            gx, gy, gz = px + dx, py + dy, z_top - 0.42
            self.box("basalt_carved", gx, gy, gz - 0.10, 0.18, 0.18, 0.12, bevel=0.010)
            self.sphere("basalt_carved", gx, gy, gz + 0.04, 0.095, sx=0.95, sy=1.15, sz=1.10, segs=8, rings=6)
            self.sphere("basalt_carved", gx + dx * 0.32, gy + dy * 0.32, gz + 0.12, 0.068, segs=8, rings=6)  # horned head
            for sgn in (-1.0, 1.0):
                wx = gx + (sgn * 0.11 if facing == 'Y' else -0.06)
                wy = gy + (0.06 if facing == 'Y' else sgn * 0.11)
                self.box("basalt_carved", wx, wy, gz + 0.14, 0.05, 0.14, 0.18,
                         rot=(0.35 if facing == 'Y' else 0, 0 if facing == 'Y' else -0.35, sgn * 0.35), bevel=0.006)

    def torch_sconce(self, tx, ty, tz, facing='Y'):
        """Breakout 03: Forged-iron dungeon wall torch sconce burning warm amber flame."""
        dx, dy = (0.0, -1.0) if facing == 'Y' else (1.0, 0.0)
        self.box("iron_dungeon", tx + dx * 0.02, ty + dy * 0.02, tz, 0.06 if facing == 'Y' else 0.02,
                 0.02 if facing == 'Y' else 0.06, 0.24, bevel=0.004)
        self.tube("iron_dungeon", [
            (tx + dx * 0.03, ty + dy * 0.03, tz - 0.06),
            (tx + dx * 0.14, ty + dy * 0.14, tz + 0.04),
            (tx + dx * 0.18, ty + dy * 0.18, tz + 0.16),
        ], radius=0.015, segs=6)
        fx, fy = tx + dx * 0.19, ty + dy * 0.19
        self.cyl("iron_dungeon", fx, fy, tz + 0.16, 0.042, 0.072, 0.11, segs=8, smooth=False)
        self.sphere("flame_amber", fx, fy, tz + 0.26, 0.058, sx=0.85, sy=0.85, sz=1.45, segs=8, rings=6)

    def corner_brazier(self, bx, by, zb):
        """Heavy dark-bronze subterranean tripod fire brazier with glowing embers."""
        self.cyl("basalt_carved", bx, by, zb + 0.04, 0.24, 0.21, 0.08, segs=8, smooth=False)
        for k in range(3):
            a = 2 * math.pi * k / 3.0 + 0.35
            self.tube("iron_dungeon", [
                (bx + math.cos(a) * 0.17, by + math.sin(a) * 0.17, zb + 0.07),
                (bx + math.cos(a) * 0.13, by + math.sin(a) * 0.13, zb + 0.44),
            ], radius=0.024, segs=6)
        self.cyl("bronze_ritual", bx, by, zb + 0.44, 0.14, 0.25, 0.15, segs=14)
        self.cyl("iron_dungeon",  bx, by, zb + 0.52, 0.27, 0.27, 0.035, segs=14)
        self.sphere("flame_amber", bx, by, zb + 0.57, 0.15, sx=1.0, sy=1.0, sz=0.95, segs=10, rings=7)

    def monastic_pew(self, px, py, zb, rot_z=0.0, length=1.24):
        """Breakout 03: Heavy carved dark-oak monastic ritual bench/pew with gothic scrolled armrests."""
        b2 = bmesh.new()
        def add_sub(mk, lx, ly, lz, sx, sy, sz, rot=(0, 0, 0), bev=0.008):
            m_rot = Euler((0, 0, rot_z), 'XYZ').to_matrix()
            p_w = m_rot @ Vector((lx, ly, lz)) + Vector((px, py, zb))
            r_w = (rot[0], rot[1], rot[2] + rot_z)
            self.box(mk, p_w.x, p_w.y, p_w.z, sx, sy, sz, rot=r_w, bevel=bev)
        b2.free()
        # Seat plank, angled backrest, recessed front modesty panel & twin carved gothic end-cheeks!
        add_sub("oak_dark", 0.0,  0.00, 0.34, length, 0.36, 0.065)
        add_sub("oak_dark", 0.0, -0.17, 0.64, length, 0.065, 0.54, rot=(0.10, 0, 0))
        add_sub("oak_dark", 0.0, -0.18, 0.90, length + 0.04, 0.095, 0.07)  # carved top crest rail
        add_sub("oak_dark", 0.0,  0.14, 0.22, length - 0.06, 0.045, 0.22)
        for sgn in (-1.0, 1.0):
            ex = sgn * (length * 0.5 - 0.04)
            add_sub("oak_dark",      ex, -0.02, 0.44, 0.09, 0.48, 0.88, bev=0.012)
            add_sub("bronze_ritual", ex,  0.14, 0.54, 0.11, 0.10, 0.04, bev=0.005)
            add_sub("bronze_ritual", ex, -0.18, 0.92, 0.10, 0.10, 0.08, bev=0.006)  # bronze end finial

    def velvet_banner(self, bx, by, z_top, facing='Y'):
        """Tall crimson-burgundy ritual banner hanging from a brass rod with forked tattered hem."""
        dx, dy = (0.0, -0.08) if facing == 'Y' else (0.08, 0.0)
        cx, cy = bx + dx, by + dy
        if facing == 'Y':
            self.cyl("bronze_ritual", cx, cy, z_top, 0.022, 0.022, 0.68, segs=10, rot=(0, math.pi * 0.5, 0))
            for sgn in (-1.0, 1.0):
                self.sphere("bronze_ritual", cx + sgn * 0.36, cy, z_top, 0.038, segs=8, rings=6)
            self.box("velvet_burgundy", cx, cy - 0.01, z_top - 0.68, 0.54, 0.032, 1.32, bevel=0.005)
            self.box("bronze_ritual",   cx, cy - 0.028, z_top - 0.12, 0.48, 0.012, 0.045, bevel=0.003)
            self.box("bronze_ritual",   cx, cy - 0.028, z_top - 1.24, 0.48, 0.012, 0.045, bevel=0.003)
        else:
            self.cyl("bronze_ritual", cx, cy, z_top, 0.022, 0.022, 0.68, segs=10, rot=(math.pi * 0.5, 0, 0))
            for sgn in (-1.0, 1.0):
                self.sphere("bronze_ritual", cx, cy + sgn * 0.36, z_top, 0.038, segs=8, rings=6)
            self.box("velvet_burgundy", cx + 0.01, cy, z_top - 0.68, 0.032, 0.54, 1.32, bevel=0.005)
            self.box("bronze_ritual",   cx + 0.028, cy, z_top - 0.12, 0.012, 0.48, 0.045, bevel=0.003)
            self.box("bronze_ritual",   cx + 0.028, cy, z_top - 1.24, 0.012, 0.48, 0.045, bevel=0.003)

    def candle_cluster(self, cx, cy, zb, seed=1):
        rng = random.Random(seed)
        for k in range(3):
            ox, oy = rng.uniform(-0.07, 0.07), rng.uniform(-0.07, 0.07)
            ch = rng.uniform(0.08, 0.18)
            self.cyl("candle_wax", cx + ox, cy + oy, zb + ch * 0.5, 0.024, 0.020, ch, segs=8)
            self.sphere("flame_amber", cx + ox, cy + oy, zb + ch + 0.025, 0.020, sx=0.8, sy=0.8, sz=1.4, segs=6, rings=5)

    # ------------------------------------------------------------------
    # Build Complete 3x3 Subterranean Ritual Assembly Hall!
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(530)

        # === A. HEAVY WET BASALT FLOOR SLAB & BREAKOUT 02 SUNKEN OCTAGONAL OBSIDIAN SPIRAL PIT ===
        self.box("basalt_floor", 0.0, 0.0, 0.10, 5.76, 5.76, 0.20, bevel=0.018)
        # Individual beveled dark basalt floor paving slabs surrounding the central octagonal pit!
        for ix in range(8):
            for iy in range(8):
                fx = -2.45 + ix * 0.70
                fy = -2.45 + iy * 0.70
                if abs(fx) < 1.15 and abs(fy) < 1.15:
                    continue  # leave center open for recessed octagonal obsidian mosaic pit!
                self.box("basalt_floor", fx, fy, 0.21 + rng.uniform(-0.006, 0.007), 0.66, 0.66, 0.08, bevel=0.012)

        # Sunken Octagonal Obsidian Ritual Floor Pit (centered at X=0.0, Y=-0.12, Z=0.20..0.28)!
        ox_p, oy_p = 0.0, -0.10
        self.cyl("obsidian_pit", ox_p, oy_p, 0.215, 1.48, 1.48, 0.05, segs=8, rot=(0, 0, math.pi / 8.0), smooth=False)
        # Beveled octagonal stone curb ring framing the sunken obsidian ritual floor!
        for k in range(8):
            a0 = (k + 0.5) * (math.pi / 4.0)
            a1 = (k + 1.5) * (math.pi / 4.0)
            p0 = Vector((ox_p + math.cos(a0) * 1.54, oy_p + math.sin(a0) * 1.54, 0.255))
            p1 = Vector((ox_p + math.cos(a1) * 1.54, oy_p + math.sin(a1) * 1.54, 0.255))
            mid = (p0 + p1) * 0.5
            ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
            self.box("basalt_carved", mid.x, mid.y, mid.z, (p1 - p0).length + 0.08, 0.22, 0.11, rot=(0, 0, ang), bevel=0.012)
        # Raised Tarnished-Bronze Concentric Ritual Rings & Triple Abyssal Spiral Inlay (ZERO pentagrams/eyes!)
        for r_ring, tr in ((1.34, 0.022), (1.14, 0.015), (0.88, 0.018)):
            ring_pts = [(ox_p + math.cos(2 * math.pi * k / 32.0) * r_ring,
                         oy_p + math.sin(2 * math.pi * k / 32.0) * r_ring, 0.244) for k in range(32)]
            self.tube("bronze_ritual", ring_pts, radius=tr, segs=6, closed=True)
        # 3-Arm Logarithmic Abyssal Sea-Spiral radiating gracefully from center of obsidian floor!
        for arm in range(3):
            base_a = arm * (2.0 * math.pi / 3.0)
            sp = []
            for k in range(28):
                t = k / 27.0
                a = base_a + t * 2.15 * math.pi
                r = 0.06 + 0.78 * t
                sp.append((ox_p + math.cos(a) * r, oy_p + math.sin(a) * r, 0.246))
            self.tube("bronze_ritual", sp, radius=lambda u: 0.014 + 0.010 * (1.0 - u), segs=6)
        self.cyl("bronze_ritual", ox_p, oy_p, 0.246, 0.09, 0.09, 0.022, segs=14)

        # Iron Floor Drainage Grates tucked in front-left & front-right floor bays!
        for gx, gy in ((0.40, -1.96), (-1.92, 0.42)):
            self.box("void_dark",    gx, gy, 0.235, 0.54, 0.34, 0.03, bevel=0.0)
            self.box("iron_dungeon", gx, gy - 0.17, 0.252, 0.58, 0.035, 0.025, bevel=0.004)
            self.box("iron_dungeon", gx, gy + 0.17, 0.252, 0.58, 0.035, 0.025, bevel=0.004)
            for k_g in range(8):
                self.box("iron_dungeon", gx - 0.24 + k_g * 0.068, gy, 0.252, 0.018, 0.32, 0.020, bevel=0.002)

        # === B. TALL BACK-RIGHT (+Y) GRAND APSE WALL (Breakout 01 — FACES CAMERA DIRECTLY!) ===
        wy = 2.62
        wt = 0.44
        wh = 2.75
        self.box("basalt_wall", 0.0, wy, 0.24 + wh * 0.5, 5.68, wt, wh, bevel=0.018)
        # Top stepped crenellated cutaway wall coping cap
        self.box("basalt_carved", 0.0, wy, 0.24 + wh + 0.07, 5.76, wt + 0.10, 0.14, bevel=0.015)
        # 4 Tall Fluted Gothic Wall Pillars dividing Back-Right wall into 3 grand bays (with gargoyles!)
        for px_w in (-2.62, -1.05, 1.05, 2.62):
            self.gothic_pillar(px_w, wy - 0.22, 0.24, 0.24 + wh, facing='Y', with_gargoyle=(abs(px_w) < 2.0))

        # GRAND CENTRAL POINTED GOTHIC APSE ARCH (X in [-1.05, +1.05]) + SCULPTED KRAKEN TENTACLE RELIEF!
        self.box("void_dark", 0.0, wy - 0.18, 1.48, 1.66, 0.10, 2.10, bevel=0.0)
        self.box("basalt_wall", 0.0, wy - 0.13, 1.48, 1.62, 0.08, 2.06, bevel=0.01)
        # Triple concentric Gothic pointed arch ribs framing the central apse!
        self.pointed_arch_rib("basalt_carved", 0.0, wy - 0.22, 1.56, 0.94, 1.18, axis='Y', r=0.072)
        self.pointed_arch_rib("basalt_carved", 0.0, wy - 0.24, 1.56, 0.80, 1.02, axis='Y', r=0.052)
        self.pointed_arch_rib("basalt_carved", 0.0, wy - 0.25, 1.56, 0.66, 0.86, axis='Y', r=0.036)
        # Monumental Sculpted 3D KRAKEN / OCTOPUS-TENTACLE RELIEF inside the Apse Arch (Breakout 01!)
        # Domed carved abyssal cephalopod mantle + 8 silky Catmull-curved curling stone tentacles!
        self.sphere("basalt_carved", 0.0, wy - 0.24, 2.02, 0.21, sx=0.86, sy=0.60, sz=1.26, segs=18, rings=12)
        self.sphere("basalt_carved", 0.0, wy - 0.27, 1.80, 0.14, sx=1.08, sy=0.65, sz=0.70, segs=14, rings=10)
        for sgn in (-1.0, 1.0):
            t_paths = [
                [(sgn * 0.05, wy - 0.26, 1.74), (sgn * 0.16, wy - 0.28, 1.48), (sgn * 0.08, wy - 0.27, 1.24), (sgn * 0.20, wy - 0.27, 1.04), (sgn * 0.12, wy - 0.26, 0.96)],
                [(sgn * 0.10, wy - 0.26, 1.76), (sgn * 0.32, wy - 0.28, 1.56), (sgn * 0.46, wy - 0.28, 1.30), (sgn * 0.34, wy - 0.27, 1.12), (sgn * 0.42, wy - 0.26, 1.04)],
                [(sgn * 0.14, wy - 0.26, 1.82), (sgn * 0.42, wy - 0.28, 1.78), (sgn * 0.62, wy - 0.28, 1.58), (sgn * 0.56, wy - 0.27, 1.38), (sgn * 0.44, wy - 0.26, 1.44)],
                [(sgn * 0.12, wy - 0.25, 1.92), (sgn * 0.34, wy - 0.28, 2.06), (sgn * 0.56, wy - 0.28, 1.96), (sgn * 0.52, wy - 0.27, 1.78), (sgn * 0.42, wy - 0.26, 1.84)],
            ]
            for tp in t_paths:
                self.tube("basalt_carved", self.cat_pts(tp, subdiv=5), radius=lambda u: 0.052 * (1.0 - 0.66 * u), segs=8)
            # Smooth curling sea-serpent spandrel scrolls flanking the outer upper corners of the pointed arch!
            sp_c = [(sgn * 0.54, wy - 0.25, 2.66), (sgn * 0.80, wy - 0.27, 2.58), (sgn * 0.92, wy - 0.27, 2.34), (sgn * 0.78, wy - 0.26, 2.22), (sgn * 0.68, wy - 0.25, 2.34)]
            self.tube("basalt_carved", self.cat_pts(sp_c, subdiv=5), radius=lambda u: 0.042 * (1.0 - 0.40 * u), segs=8)

        # Hanging Forged-Iron Dungeon Chains & Manacles anchored boldly beside the apse!
        for sgn in (-1.0, 1.0):
            cx_ch = sgn * 0.86
            ring_ch = [(cx_ch + math.cos(2 * math.pi * k / 12.0) * 0.062, wy - 0.30, 1.82 + math.sin(2 * math.pi * k / 12.0) * 0.062) for k in range(12)]
            self.tube("iron_dungeon", ring_ch, radius=0.016, segs=6, closed=True)
            for lnk in range(8):
                self.box("iron_dungeon", cx_ch + math.sin(lnk * 0.6) * 0.015, wy - 0.31, 1.72 - lnk * 0.092,
                         0.044 if lnk % 2 == 0 else 0.022, 0.022 if lnk % 2 == 0 else 0.044, 0.074, bevel=0.004)
            cuff = [(cx_ch + math.cos(2 * math.pi * k / 12.0) * 0.072, wy - 0.31, 0.96 + math.sin(2 * math.pi * k / 12.0) * 0.072) for k in range(12)]
            self.tube("iron_dungeon", cuff, radius=0.018, segs=6, closed=True)

        # Twin Tattered Crimson-Burgundy Ritual Banners & Warm Torch Sconces in Left/Right Apse Side Bays!
        for sx_b in (-1.84, 1.84):
            self.pointed_arch_rib("basalt_carved", sx_b, wy - 0.22, 1.56, 0.64, 0.88, axis='Y', r=0.048)
            self.velvet_banner(sx_b, wy - 0.22, 2.52, facing='Y')
        for tx_s in (-1.28, 1.28):
            self.torch_sconce(tx_s, wy - 0.23, 1.48, facing='Y')

        # Ceremonial Basalt Ritual Lectern / Altar Dais & 3-Branch Glowing Brass Candelabrum in Front of Apse (Breakout 02!)
        ax_a, ay_a = 0.0, 1.72
        self.box("basalt_carved", ax_a, ay_a, 0.30, 1.44, 0.88, 0.14, bevel=0.014)  # raised altar step dais
        self.box("basalt_carved", ax_a, ay_a, 0.66, 0.78, 0.52, 0.58, bevel=0.015)  # carved altar pedestal
        self.box("oak_dark",      ax_a, ay_a - 0.27, 0.66, 0.56, 0.04, 0.40, bevel=0.006)  # inlaid dark oak front panel
        self.box("basalt_carved", ax_a, ay_a, 0.98, 0.92, 0.62, 0.09, bevel=0.012)  # projecting altar tabletop
        # Open ancient tome & bronze clasp resting atop the altar
        self.box("velvet_burgundy", ax_a, ay_a - 0.02, 1.045, 0.34, 0.24, 0.04, bevel=0.005)
        self.box("candle_wax",      ax_a, ay_a - 0.02, 1.068, 0.30, 0.21, 0.015, bevel=0.003)
        # Tall Ornate 3-Branch Tarnished-Bronze Ritual Candelabrum standing right of the altar!
        cx_c, cy_c = 0.66, 1.66
        self.cyl("bronze_ritual", cx_c, cy_c, 0.42, 0.16, 0.06, 0.12, segs=12)
        self.cyl("bronze_ritual", cx_c, cy_c, 0.82, 0.032, 0.024, 0.72, segs=10)
        for sgn_c in (-1.0, 0.0, 1.0):
            if sgn_c != 0:
                self.tube("bronze_ritual", [
                    (cx_c, cy_c, 1.08),
                    (cx_c + sgn_c * 0.12, cy_c, 1.12),
                    (cx_c + sgn_c * 0.16, cy_c, 1.24),
                ], radius=0.014, segs=6)
            bx_c = cx_c + sgn_c * 0.16
            bz_c = 1.24 if sgn_c != 0 else 1.28
            self.cyl("bronze_ritual", bx_c, cy_c, bz_c, 0.045, 0.038, 0.035, segs=10)
            self.cyl("candle_wax",    bx_c, cy_c, bz_c + 0.09, 0.020, 0.018, 0.16, segs=8)
            self.sphere("flame_amber", bx_c, cy_c, bz_c + 0.20, 0.024, sx=0.8, sy=0.8, sz=1.5, segs=7, rings=5)

        # === C. TALL BACK-LEFT (-X) GOTHIC BLIND-ARCADE WALL (Breakout 03 — FACES CAMERA!) ===
        wx = -2.62
        self.box("basalt_wall",   wx, 0.0, 0.24 + wh * 0.5, wt, 5.68, wh, bevel=0.018)
        self.box("basalt_carved", wx, 0.0, 0.24 + wh + 0.07, wt + 0.10, 5.76, 0.14, bevel=0.015)
        for py_w in (-2.62, -0.88, 0.88, 2.62):
            self.gothic_pillar(wx + 0.22, py_w, 0.24, 0.24 + wh, facing='X', with_gargoyle=(abs(py_w) < 2.0))
        # 3 Pointed Gothic Blind Arcade Bays with molded ribs, banner & glowing iron wall torches!
        for by_a in (-1.75, 0.0, 1.75):
            self.pointed_arch_rib("basalt_carved", wx + 0.22, by_a, 1.56, 0.72, 0.94, axis='X', r=0.056)
            self.pointed_arch_rib("basalt_carved", wx + 0.24, by_a, 1.56, 0.56, 0.76, axis='X', r=0.036)
        self.velvet_banner(wx + 0.22, 1.75, 2.48, facing='X')
        self.torch_sconce(wx + 0.23, -1.75, 1.48, facing='X')
        self.torch_sconce(wx + 0.23,  0.00, 1.48, facing='X')

        # === D. STEPPED-LOW CUTAWAY FRONT WALLS (-Y & +X) — COMPLETELY OPEN VIEW INSIDE! ===
        # Front-Left (-Y = -2.64) low ruined cutaway stone blocks stepping down from left corner toward front center!
        front_y_blocks = [
            (-2.12, -2.64, 0.72, 0.92, 0.42, 0.96),
            (-1.26, -2.64, 0.48, 0.76, 0.40, 0.48),
            (-0.48, -2.64, 0.36, 0.74, 0.38, 0.24),
            # Leave open threshold walkway around X = +0.45..+1.35!
            ( 1.96, -2.64, 0.44, 0.96, 0.40, 0.40),
            ( 2.62, -2.64, 0.58, 0.46, 0.46, 0.68),
        ]
        for bx, by, bz, sx, sy, sz in front_y_blocks:
            self.box("basalt_wall", bx, by, bz, sx, sy, sz, bevel=0.016)
        # Front-Right (+X = +2.64) low cutaway blocks stepping down from back-right apse toward front corner!
        front_x_blocks = [
            (2.64,  2.04, 0.92, 0.44, 0.98, 1.36),
            (2.64,  1.12, 0.54, 0.42, 0.82, 0.60),
            (2.64,  0.22, 0.42, 0.40, 0.84, 0.36),
            (2.64, -1.56, 0.46, 0.40, 0.92, 0.44),
        ]
        for bx, by, bz, sx, sy, sz in front_x_blocks:
            self.box("basalt_wall", bx, by, bz, sx, sy, sz, bevel=0.016)

        # === E. BREAKOUT 03: CARVED DARK-OAK MONASTIC PEWS, CORNER BRAZIERS & CANDLE CLUSTERS ===
        # 2 rows of heavy carved dark-oak pews facing the Grand Apse (+Y) across the sunken obsidian pit!
        self.monastic_pew(-1.12, -1.94, 0.24, rot_z=0.0, length=1.22)
        self.monastic_pew( 0.84, -1.94, 0.24, rot_z=0.0, length=1.22)
        self.monastic_pew(-1.88, -0.82, 0.24, rot_z=-math.pi * 0.5, length=1.18)
        self.monastic_pew(-1.88,  0.72, 0.24, rot_z=-math.pi * 0.5, length=1.18)

        # 4 Heavy Bronze Corner Fire Braziers lighting all 4 quadrants of the ritual hall!
        for bx_b, by_b in ((-2.06, -2.06), (2.06, -2.06), (-2.06, 2.02), (2.06, 2.02)):
            self.corner_brazier(bx_b, by_b, 0.24)

        # Scattered Melted Wax Votive Candle Clusters around the ritual pit & altar steps!
        for c_pt, sd_c in (
            ((-0.92, 1.32), 601), ((0.95, 1.24), 602),
            (( 1.48, -0.88), 603), ((-1.38, 1.36), 604), ((0.22, -1.48), 605),
        ):
            self.candle_cluster(c_pt[0], c_pt[1], 0.24, seed=sd_c)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("HallMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("Hall", me)
        bpy.context.collection.objects.link(obj)

        # === F. UNIFIED BVHTree 3D WEATHERING: DAMP SUBTERRANEAN MOSS PADS & BASALT CRACKS ===
        upgrade_materials_with_cracks_and_moss(mats, moss_height=0.44, crack_strength=0.55, warm_lights=False)
        dec = WeatheringDecorator(obj, mats)
        for mp_pt, mr, mnh, msd in (
            ((-2.28, -2.30, 0.26), 0.22, (0, 0, 1), 611),
            (( 2.24, -2.26, 0.26), 0.20, (0, 0, 1), 612),
            ((-2.28,  2.26, 0.26), 0.22, (0, 0, 1), 613),
            (( 2.26,  2.24, 0.26), 0.20, (0, 0, 1), 614),
            ((-1.52, -2.62, 0.74), 0.16, (0, 0, 1), 615),
            (( 2.62,  1.24, 0.84), 0.16, (0, 0, 1), 616),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.80, 2.38, 2.22), (-1.45, 2.38, 1.35), (0, -1, 0), 0.015, 621),
            (( 1.65, 2.38, 2.18), ( 1.98, 2.38, 1.24), (0, -1, 0), 0.015, 622),
            ((-2.38, -0.42, 2.20), (-2.38, 0.18, 1.28), (1, 0, 0), 0.015, 623),
            ((-1.60, -2.86, 0.22), (-0.85, -2.86, 0.05), (0, -1, 0), 0.016, 624),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, hall.babylon Export & icon-hall.png
# ---------------------------------------------------------------------------
def bake_and_export(obj, mats, tex_size=2048):
    t_start = time.time()
    scene = bpy.context.scene
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov = {"scene": scene, "active_object": obj, "object": obj, "selected_objects": [obj], "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.008)
        bpy.ops.object.mode_set(mode='OBJECT')

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 4
    scene.render.bake.use_clear = True

    it = bpy.data.images.new("BakeTmp", tex_size, tex_size, alpha=False, float_buffer=True)
    ao_size = 512
    ia = bpy.data.images.new("AOTmp", ao_size, ao_size, alpha=False, float_buffer=True)
    ins = {}
    for mk, m in mats.items():
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = it
        nt.nodes.active = n
        ins[mk] = n

    def bp(bt, sp=1, img=it):
        scene.cycles.samples = sp
        for n in ins.values():
            n.image = img
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt)
        sz = img.size[0]
        return np.array(img.pixels[:], dtype=np.float32).reshape((sz, sz, 4))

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
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.24 + 0.76 * np.power(aov, 1.38)), 0, 1), 1 / 2.12) * 0.90, 0, 0.95)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.8)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.30 + 0.70 * aov), 0, 0.90)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.75, 0, 1), 1 / 2.2), 0, 1.0)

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

    pa = sw(alb, "hall-albedo.webp",   90, half=False)
    pn = sw(nrm, "hall-normal.webp",   92, half=False)
    ps = sw(spc, "hall-spec.webp",     86, half=True)
    pe = sw(emi, "hall-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Hall_Baked_2K_PBR")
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
    b.inputs['Emission Strength'].default_value = 2.0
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
            "name": "hall_baked_hero", "id": "hall_baked_hero", "uniqueId": 7521,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("hall-albedo.webp"),
            "bumpTexture": ts("hall-normal.webp", 0.90),
            "specularTexture": ts("hall-spec.webp"),
            "emissiveTexture": ts("hall-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "hall_hero_baked", "id": "hall_hero_baked", "uniqueId": 7522, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "hall_baked_hero", "materialUniqueId": 7521,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "hall.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=8.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun",  'SUN',  3.0, (1.0, 0.86, 0.70), (6, -7, 10), (46, 12, 34))
    add_l("Fill", 'AREA', 460, (0.58, 0.72, 0.92), (-4, -6, 8), (52, 0, -40), 8.0)
    add_l("Warm", 'POINT', 220, (1.0, 0.58, 0.24), (0.0, 0.6, 2.2), (0, 0, 0))
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.06, 0.08, 0.12, 1)
        bg.inputs[1].default_value = 0.68

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 8.4
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.15))
    cp = ic + Vector((6.2, -6.8, 6.2)).normalized() * 18.0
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
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-hall.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((6.4, -6.9, 5.8))
    co.rotation_euler = (Vector((-0.15, 0.15, 1.05)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "hall_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 46
    co.location = Vector((1.8, -3.2, 2.7))
    co.rotation_euler = (Vector((0.0, 1.85, 1.38)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "hall_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "hall.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[HALL 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    b = HallBuilder()
    b.build_all()
    obj = b.to_object(mats)
    bake_and_export(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
