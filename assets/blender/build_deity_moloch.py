"""Hero Sector V Statue 2/3: 'Статуя Молоха' (deity-moloch.babylon, 2x2 tiles Underground — Pure Neon Voxel Sculpt + 2K PBR)
Monolithic Bronze & Basalt Furnace Idol of Moloch — Exact 1:1 Match to assets/concepts/deity-moloch-spec.png!

ORIENTATION: Faces +Y in Blender (+Z in Babylon) so challenge-models.ts visual.rotation.y = Math.PI aims dead-on at camera!
ZERO All-Seeing Eyes, ZERO Masonic symbols — pure dark-bronze & charred-basalt furnace monument:
- A. Two-tiered charred black-basalt furnace altar plinth (2x2) with glowing recessed iron-grate hearth channels
     along the risers, 4 corner tripod bronze fire braziers with molten embers & ash-weathered cracks
- B. Carved Charred-Basalt Altar Throne with spiral side relief medallions, tall stepped monolithic backrest,
     and Twin Sweeping Riveted Cast-Bronze Furnace Chimney Pipes rising behind the shoulders with glowing mouths
- C. Blender 5.3 Voxel-Remeshed Organic Bronze Sculpture (_organic_sculpt.py, voxel_size=0.017, smooth_iters=2):
     * Breakout 01: Sculpted horned bull/minotaur cranium, heavy angular snout & flared nostrils, ears, deep hollow
       charred eye sockets with piercing molten red-orange ember eyes, and colossal wide-sweeping striated bull horns
     * Breakout 02: Massive armored bronze bull-chest with recessed arched iron-framed Furnace Cavity barred by 6
       forged-iron grate ribs exposing a seething molten-orange kiln core; muscular bronze arms outstretched forward
       with open upturned palms cradling a wide hammered bronze Offering Bowl across the lap; seated bronze legs & claws
- D. Unified BVHTree 3D Weathering: fine basalt fractures & damp subterranean crevice grime
- 2K Cycles procedural PBR bake (deity-moloch-{albedo,normal,spec,emissive}.webp) -> 1 draw call deity-moloch.babylon
  + 512x512 transparent WebP portrait game/public/art/challenge/effigy-moloch.webp!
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
# 1. Procedural Cycles PBR Shader Factory (Charred Basalt, Cast Bronze, Forged Iron & Molten Furnace Fire)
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

    # 1. Charred Black-Basalt Plinth & Throne Masonry (noise-free procedural stone with ash crevices!)
    for vname, c0, c1, c2, rough, b_str in (
        ("basalt_charred", (0.032, 0.030, 0.030), (0.095, 0.090, 0.088), (0.175, 0.168, 0.162), 0.84, 0.56),
        ("throne_stone",   (0.046, 0.044, 0.044), (0.128, 0.122, 0.118), (0.220, 0.212, 0.204), 0.78, 0.46),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=9.0, rough=0.70, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.4
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.24, 0.24, 0.24)), (0.028, (1.0, 1.0, 1.0))])
        mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.18, c0), (0.52, c1), (0.86, c2)])
        mc, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.68
        links.new(rp.outputs['Color'], mca)
        links.new(cr_r.outputs['Color'], mcb)
        links.new(mco, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # 2. Tarnished Cast-Bronze Idol Body, Striated Bull Horns, Offering Bowl & Forged Furnace Iron!
    for mname, c0, c1, met, rough, b_str in (
        ("bronze_idol",  (0.118, 0.082, 0.044), (0.355, 0.245, 0.118), 0.84, 0.38, 0.32),
        ("bronze_horn",  (0.165, 0.115, 0.056), (0.445, 0.315, 0.148), 0.80, 0.34, 0.36),
        ("bronze_bowl",  (0.185, 0.125, 0.054), (0.465, 0.325, 0.142), 0.88, 0.28, 0.24),
        ("iron_forged",  (0.028, 0.028, 0.032), (0.092, 0.094, 0.102), 0.86, 0.46, 0.36),
        ("brass_rivet",  (0.285, 0.205, 0.082), (0.595, 0.445, 0.190), 0.90, 0.24, 0.18),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 9.0, detail=8.0, rough=0.68, dist=0.24)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.20, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.011)

    # 3. Weathering Materials (wf_* for cracks & subtle subterranean ash/moss)
    for fname, c0, c1, rough, b_str in (
        ("wf_ivy_leaf",   (0.032, 0.078, 0.028), (0.092, 0.168, 0.052), 0.72, 0.26),
        ("wf_fern_blade", (0.036, 0.082, 0.030), (0.098, 0.175, 0.056), 0.72, 0.24),
        ("wf_ivy_stem",   (0.042, 0.034, 0.024), (0.088, 0.072, 0.048), 0.86, 0.34),
        ("wf_moss_pad",   (0.038, 0.072, 0.032), (0.095, 0.145, 0.056), 0.92, 0.50),
        ("wf_crack_dark", (0.012, 0.010, 0.010), (0.032, 0.028, 0.026), 0.96, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.008, 0.006, 0.006, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    # 4. Rich Deep Fiery Molten Furnace Orange-Red (calibrated for 1/2.2 bake gamma + AgX -> true seething magma orange!)
    m, nt, nodes, links, bsdf, tc = make_base("ember_core")
    ne = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=7.0, rough=0.65, dist=0.35)
    rp_e = add_ramp(nodes, links, ne.outputs['Fac'], [
        (0.20, (0.72, 0.015, 0.001)),
        (0.58, (0.98, 0.065, 0.002)),
        (0.88, (1.00, 0.195, 0.006)),
    ])
    links.new(rp_e.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(rp_e.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Roughness'].default_value = 0.24
    bsdf.inputs['Emission Strength'].default_value = 2.4

    m, nt, nodes, links, bsdf, tc = make_base("ember_eye")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.05, 0.002, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.10
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.06, 0.002, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.8

    return mats


# ---------------------------------------------------------------------------
# 2. Monolithic Bronze & Basalt Moloch Furnace Idol Builder (Faces +Y!)
# ---------------------------------------------------------------------------
class MolochBuilder:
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
        """True concave hammered cast-bronze Ceremonial Offering Bowl (NOT a solid plug!)."""
        b2 = bmesh.new()
        profile = [
            (r_bot, 0.0),
            (r_top * 0.82, h * 0.45),
            (r_top, h),
            (r_top - wall, h),
            (r_top * 0.78 - wall, h * 0.45),
            (r_bot * 0.76, wall * 1.1),
        ]
        rings = []
        for r, dz in profile:
            rings.append([b2.verts.new((cx + math.cos(2 * math.pi * k / segs) * r,
                                        cy + math.sin(2 * math.pi * k / segs) * r,
                                        cz + dz)) for k in range(segs)])
        for i in range(len(rings) - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        b2.faces.new(tuple(reversed(rings[0])))
        b2.faces.new(tuple(rings[-1]))
        self._add(b2, mk, smooth=True)

    def fire_brazier(self, bx, by, z_base):
        """Breakout 03: Tripod cast-bronze furnace brazier brimming with glowing molten embers."""
        self.cyl("throne_stone", bx, by, z_base + 0.04, 0.20, 0.17, 0.08, segs=8, smooth=False)
        for k in range(3):
            a = 2 * math.pi * k / 3.0 + 0.4
            self.strut("iron_forged",
                       (bx + math.cos(a) * 0.14, by + math.sin(a) * 0.14, z_base + 0.07),
                       (bx + math.cos(a) * 0.10, by + math.sin(a) * 0.10, z_base + 0.36),
                       radius=0.025, segs=6)
        self.cyl("bronze_idol", bx, by, z_base + 0.36, 0.12, 0.22, 0.14, segs=16)
        self.cyl("iron_forged", bx, by, z_base + 0.44, 0.24, 0.24, 0.038, segs=16)
        self.sphere("ember_core", bx, by, z_base + 0.45, 0.155, sx=1.0, sy=1.0, sz=0.58, segs=10, rings=7)
        # Chunky glowing coal nuggets crowning the fire bowl
        for k in range(4):
            a = k * 1.6 + 0.3
            self.sphere("ember_eye", bx + math.cos(a) * 0.06, by + math.sin(a) * 0.06, z_base + 0.50, 0.045, segs=6, rings=5)

    def hearth_grate_strip(self, cx, cy, cz, length, axis='X', normal_sign=1.0, n_bars=6):
        """Breakout 03: Recessed glowing molten hearth channel barred by forged iron grate strips."""
        if axis == 'X':
            self.box("ember_core", cx, cy + normal_sign * 0.008, cz, length, 0.03, 0.11, bevel=0.0)
            self.box("iron_forged", cx, cy + normal_sign * 0.026, cz + 0.062, length + 0.06, 0.035, 0.026, bevel=0.003)
            self.box("iron_forged", cx, cy + normal_sign * 0.026, cz - 0.062, length + 0.06, 0.035, 0.026, bevel=0.003)
            for i in range(n_bars):
                bx = (cx - length * 0.46) + length * 0.92 * (i / max(1, n_bars - 1))
                self.box("iron_forged", bx, cy + normal_sign * 0.030, cz, 0.026, 0.030, 0.13, bevel=0.003)
        else:
            self.box("ember_core", cx + normal_sign * 0.008, cy, cz, 0.03, length, 0.11, bevel=0.0)
            self.box("iron_forged", cx + normal_sign * 0.026, cy, cz + 0.062, 0.035, length + 0.06, 0.026, bevel=0.003)
            self.box("iron_forged", cx + normal_sign * 0.026, cy, cz - 0.062, 0.035, length + 0.06, 0.026, bevel=0.003)
            for i in range(n_bars):
                by = (cy - length * 0.46) + length * 0.92 * (i / max(1, n_bars - 1))
                self.box("iron_forged", cx + normal_sign * 0.030, by, cz, 0.030, 0.026, 0.13, bevel=0.003)

    # ------------------------------------------------------------------
    # Build Complete Monolithic Moloch Furnace Idol (Faces +Y!)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(502)

        # === A. TWO-TIER CHARRED BASALT FURNACE PLINTH (2x2 TILES, Z=0..0.52) ===
        self.box("basalt_charred", 0.0, 0.0, 0.13, 3.64, 3.64, 0.26, bevel=0.016)
        for ix in range(6):
            for iy in range(6):
                if 1 <= ix <= 4 and 1 <= iy <= 4:
                    continue
                bx = -1.55 + ix * 0.62
                by = -1.55 + iy * 0.62
                self.box("basalt_charred", bx, by, 0.14 + rng.uniform(-0.008, 0.008), 0.58, 0.58, 0.28, bevel=0.016)
        # Tier 2 upper basalt hearth dais (Z = 0.26..0.52)
        self.box("basalt_charred", 0.0, -0.02, 0.39, 2.66, 2.62, 0.26, bevel=0.018)
        # Breakout 03: Recessed glowing molten grate channels along Front (+Y) and Side (±X) upper dais risers!
        self.hearth_grate_strip( 0.00,  1.30, 0.39, 1.48, axis='X', normal_sign= 1.0, n_bars=9)
        self.hearth_grate_strip(-1.33,  0.15, 0.39, 1.38, axis='Y', normal_sign=-1.0, n_bars=8)
        self.hearth_grate_strip( 1.33,  0.15, 0.39, 1.38, axis='Y', normal_sign= 1.0, n_bars=8)
        # 4 Corner Tripod Bronze Fire Braziers!
        for sx in (-1.52, 1.52):
            for sy in (-1.52, 1.52):
                self.fire_brazier(sx, sy, 0.26)

        # === B. CARVED CHARRED-BASALT THRONE & TWIN BRONZE CHIMNEY-HORNS! ===
        self.box("throne_stone", 0.0, -0.18, 0.90, 1.72, 1.38, 0.76, bevel=0.020)
        for sgn in (-1.0, 1.0):
            ax = sgn * 0.92
            self.box("throne_stone", ax, -0.14, 1.12, 0.38, 1.48, 1.20, bevel=0.020)
            self.box("throne_stone", ax, -0.14, 1.74, 0.44, 1.56, 0.14, bevel=0.016)
            # Riveted iron corner plates & carved spiral medallion on outer armrests
            self.box("iron_forged", ax, 0.60, 1.12, 0.24, 0.04, 0.92, bevel=0.006)
            for iz in range(4):
                self.sphere("brass_rivet", ax - 0.07, 0.625, 0.80 + iz * 0.22, 0.018, segs=6, rings=4)
                self.sphere("brass_rivet", ax + 0.07, 0.625, 0.80 + iz * 0.22, 0.018, segs=6, rings=4)
            sp_pts = []
            for k in range(20):
                t = k / 19.0
                a = t * 2.35 * math.pi
                r = 0.03 + 0.24 * t
                sp_pts.append((ax + sgn * (0.19 + 0.014 * t), -0.14 + math.cos(a) * r, 1.12 + math.sin(a) * r))
            self.tube("throne_stone", sp_pts, radius=lambda u: 0.018 + 0.020 * u, segs=6)

        # Tall Stepped Monolithic Basalt Throne Backrest (matches concept!)
        self.box("throne_stone", 0.0, -0.82, 1.62, 1.98, 0.32, 2.20, bevel=0.022)
        self.box("throne_stone", 0.0, -0.82, 2.86, 1.46, 0.30, 0.44, bevel=0.020)
        self.box("throne_stone", 0.0, -0.82, 3.22, 0.92, 0.28, 0.34, bevel=0.018)

        # Twin Towering Sweeping Riveted Cast-Bronze Furnace Chimney-Pipes behind Shoulders!
        for sgn in (-1.0, 1.0):
            ch_ctrl = [
                (sgn * 0.72, -0.58, 1.85),
                (sgn * 1.16, -0.62, 2.18),
                (sgn * 1.24, -0.64, 2.75),
                (sgn * 1.14, -0.60, 3.38),
                (sgn * 1.04, -0.56, 3.68),
            ]
            ch_pts = self.cat_pts(ch_ctrl, subdiv=5)
            self.tube("bronze_idol", ch_pts, radius=lambda u: 0.145 - 0.022 * u, segs=14)
            # Riveted iron flange collars banding each chimney stack!
            for idx_r in (5, 11, 16):
                cp = ch_pts[idx_r]
                ct = (ch_pts[min(len(ch_pts) - 1, idx_r + 1)] - ch_pts[max(0, idx_r - 1)]).normalized()
                q = Vector((0, 0, 1)).rotation_difference(ct)
                b2 = bmesh.new()
                bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=14, radius1=0.165, radius2=0.165, depth=0.065)
                bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=q.to_matrix(), verts=b2.verts)
                bmesh.ops.translate(b2, vec=cp, verts=b2.verts)
                self._add(b2, "iron_forged", smooth=True)
            # Flared bronze chimney lip + glowing orange furnace exhaust ember inside mouth!
            top_p = ch_pts[-1]
            self.cyl("bronze_bowl", top_p.x, top_p.y, top_p.z + 0.02, 0.135, 0.178, 0.11, segs=14, rot=(0.12, -0.22 * sgn, 0))
            self.sphere("ember_core", top_p.x, top_p.y, top_p.z + 0.05, 0.115, sx=1.0, sy=1.0, sz=0.45, segs=10, rings=7)

        # === C. VOXEL-SCULPTED CAST-BRONZE MINOTAUR FURNACE IDOL (ClayArmature -> Voxel Remesh!) ===
        clay = ClayArmature()

        # 1. Massive Armored Bull-Chested Torso, Flattened Chest Front for Furnace Cavity & Heavy Pauldrons
        torso_pts = [(0.0, -0.22, 1.32), (0.0, -0.18, 1.72), (0.0, -0.16, 2.22), (0.0, -0.08, 2.66)]
        clay.loft_tube(torso_pts, lambda f: 0.52 + 0.10 * math.sin(f * math.pi) - 0.12 * (f ** 3), segs=16, ellip=(1.28, 0.72))
        for sgn in (-1.0, 1.0):
            clay.metablob((sgn * 0.62, 0.00, 2.50), 0.29, sx=1.12, sy=0.98, sz=1.06)   # massive bronze deltoid pauldrons
            clay.metablob((sgn * 0.32, -0.12, 2.74), 0.26, sx=1.20, sy=0.98, sz=0.88)  # bull-neck hump & traps

        # 2. Seated Muscular Bronze Legs, Draped Apron & 4-Clawed Minotaur Feet!
        clay.metablob((0.0, 0.24, 1.54), 0.42, sx=1.28, sy=0.88, sz=0.48)
        for fx_ap in (-0.12, 0.0, 0.12):
            clay.loft_tube([(fx_ap, 0.40, 1.54), (fx_ap, 0.52, 1.15), (fx_ap, 0.54, 0.78)],
                           lambda f: 0.105 * (1.0 - 0.25 * f), segs=9)
        for sgn in (-1.0, 1.0):
            thigh = clay.catmull_open([(sgn * 0.38, -0.04, 1.44), (sgn * 0.46, 0.36, 1.42), (sgn * 0.50, 0.72, 1.36)], subdiv=4)
            clay.loft_tube(thigh, lambda f: 0.26 - 0.04 * f, segs=14)
            clay.metablob((sgn * 0.50, 0.78, 1.34), 0.21, sx=0.98, sy=1.06, sz=1.02)
            shin = clay.catmull_open([(sgn * 0.50, 0.76, 1.32), (sgn * 0.52, 0.72, 0.94), (sgn * 0.50, 0.78, 0.58)], subdiv=4)
            clay.loft_tube(shin, lambda f: 0.21 - 0.04 * f + 0.03 * math.sin(f * math.pi), segs=12)
            clay.metablob((sgn * 0.50, 0.90, 0.58), 0.16, sx=1.25, sy=1.42, sz=0.58)
            for it in range(4):
                tx_off = sgn * (0.34 + it * 0.11)
                clay.loft_tube([(sgn * 0.48 + (tx_off - sgn * 0.48) * 0.3, 0.94, 0.58),
                                (tx_off, 1.12, 0.57), (tx_off * 1.03, 1.24, 0.53)],
                               lambda f: 0.052 * (1.0 - 0.50 * f), segs=8)

        # 3. Breakout 02: Outstretched Bronze Offering Arms & Open Upturned Palms Flanking the Offering Bowl Cleanly!
        for sgn in (-1.0, 1.0):
            arm_pts = clay.catmull_open([
                (sgn * 0.66,  0.00, 2.46),
                (sgn * 0.90, -0.06, 2.08),
                (sgn * 0.94,  0.10, 1.84),
                (sgn * 0.90,  0.52, 1.82),
                (sgn * 0.84,  0.90, 1.84),
            ], subdiv=5)
            clay.loft_tube(arm_pts, lambda f: 0.21 - 0.055 * f, segs=12)
            clay.metablob((sgn * 0.84, 0.98, 1.83), 0.135, sx=1.15, sy=1.24, sz=0.54)
            for ifg in range(4):
                fa = -0.32 + ifg * 0.22
                fx_0 = sgn * 0.84 + math.sin(fa) * 0.05 * sgn
                fx_1 = fx_0 + math.sin(fa) * 0.14 * sgn
                clay.loft_tube([(fx_0, 1.05, 1.82), (fx_1, 1.19, 1.85), (fx_1 * 1.02, 1.27, 1.91)],
                               lambda f: 0.034 * (1.0 - 0.45 * f), segs=7)
            clay.loft_tube([(sgn * 0.74, 0.98, 1.84), (sgn * 0.64, 1.05, 1.88)], lambda f: 0.036 * (1.0 - 0.4 * f), segs=7)

        # 4. Breakout 01: Fierce Chiseled Angular Bull-Skull / Minotaur Head (lean angular snout, NO puffy cheeks!)
        clay.loft_tube([(0.0, -0.06, 2.66), (0.0, 0.08, 2.94), (0.0, 0.12, 3.22)],
                       lambda f: 0.32 - 0.04 * f, segs=16, ellip=(1.04, 1.02))
        clay.metablob((0.0, 0.10, 3.28), 0.30, sx=1.16, sy=1.10, sz=0.92)
        # Lean chiseled tapering bovine skull snout & jaw
        snout_pts = [(0.0, 0.20, 3.20), (0.0, 0.44, 3.04), (0.0, 0.66, 2.86)]
        clay.loft_tube(snout_pts, lambda f: 0.22 - 0.075 * f, segs=14, ellip=(0.86, 0.82))
        clay.metablob((0.0, 0.67, 2.84), 0.155, sx=1.16, sy=0.82, sz=0.66)
        clay.metablob((0.0, 0.44, 2.77), 0.145, sx=0.88, sy=1.18, sz=0.62)
        for sgn in (-1.0, 1.0):
            # Sharp heavy furrowed angular bull brow ridge scowling downward!
            brow_m = clay.catmull_open([
                (sgn * 0.04, 0.42, 3.16),
                (sgn * 0.20, 0.40, 3.27),
                (sgn * 0.38, 0.24, 3.24),
            ], subdiv=4)
            clay.loft_tube(brow_m, lambda f: 0.078, segs=9)
            # Swept-back fierce bull ears tucked beneath horn roots
            ear = clay.catmull_open([(sgn * 0.30, 0.08, 3.16), (sgn * 0.50, 0.04, 3.12), (sgn * 0.60, 0.06, 3.06)], subdiv=3)
            clay.loft_tube(ear, lambda f: 0.066 * (1.0 - 0.62 * f), segs=8, ellip=(0.55, 1.0))

        # Fuse entire cast-bronze Moloch body + bull head into ONE seamless metallic sculpture!
        voxel_fuse_into_builder(
            clay, self, "bronze_idol",
            voxel_size=0.017, smooth_iters=2, smooth_factor=0.50, decimate_ratio=0.34,
            displace={"type": 'CLOUDS', "scale": 0.12, "depth": 3, "strength": 0.006},
        )

        # === CRISP NON-REMESHED HERO ACCENTS ===
        # 1. Breakout 01: COLOSSAL WIDE-SWEEPING STRIATED CURVED BULL HORNS!
        for sgn in (-1.0, 1.0):
            horn_ctrl = [
                (sgn * 0.26, 0.10, 3.30),
                (sgn * 0.64, 0.16, 3.32),
                (sgn * 0.98, 0.34, 3.48),
                (sgn * 1.12, 0.48, 3.80),
                (sgn * 0.94, 0.54, 4.08),
            ]
            hpts = self.cat_pts(horn_ctrl, subdiv=5)
            self.tube("bronze_horn", hpts, radius=lambda u: 0.145 * ((1.0 - u) ** 0.78) + 0.012, segs=14)
            # 8 Sculpted horizontal bronze horn-growth rings along the basal 65% of each horn!
            for ir in range(2, 13, 2):
                hp = hpts[ir]
                ht = (hpts[ir + 1] - hpts[ir - 1]).normalized()
                u_h = ir / float(len(hpts) - 1)
                rh = 0.145 * ((1.0 - u_h) ** 0.78) + 0.024
                q = Vector((0, 0, 1)).rotation_difference(ht)
                b2 = bmesh.new()
                bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=14, radius1=rh, radius2=rh, depth=0.036)
                bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=q.to_matrix(), verts=b2.verts)
                bmesh.ops.translate(b2, vec=hp, verts=b2.verts)
                self._add(b2, "bronze_horn", smooth=True)
            # Deep hollow charred eye sockets & piercing molten red-orange ember eyes!
            self.sphere("void_dark", sgn * 0.21, 0.34, 3.12, 0.078, sx=1.22, sy=0.72, sz=0.74, rot=(0, -0.22 * sgn, -0.28 * sgn), segs=10, rings=7)
            self.sphere("ember_eye", sgn * 0.22, 0.38, 3.12, 0.048, sx=1.35, sy=0.58, sz=0.52, rot=(0, -0.24 * sgn, -0.28 * sgn), segs=10, rings=7)
            # Dark nostril cavities & sharp iron-bronze toe claws
            self.sphere("void_dark", sgn * 0.10, 0.78, 2.80, 0.038, sx=0.85, sy=0.65, sz=1.15, segs=8, rings=6)
            for it in range(4):
                tx_off = sgn * (0.34 + it * 0.11)
                self.cyl("iron_forged", tx_off * 1.04, 1.28, 0.51, 0.025, 0.005, 0.11, segs=7, rot=(1.35, 0, 0))
            # Riveted iron pauldron collar straps across shoulders!
            self.tube("iron_forged", [(sgn * 0.28, 0.26, 2.66), (sgn * 0.58, 0.18, 2.68), (sgn * 0.74, -0.02, 2.54)], radius=0.042, segs=8)

        # 2. Breakout 02: PROUD RIBBED FORGED-IRON FURNACE CHEST CAVITY WITH FULL GLOWING MOLTEN ORANGE KILN!
        fc_y = 0.35
        fc_z = 2.15
        # Heavy riveted iron kiln surround housing standing proud on front torso (ZERO belly clipping!)
        self.box("iron_forged", 0.0, fc_y - 0.04, fc_z + 0.02, 0.78, 0.24, 0.64, bevel=0.012)
        self.box("iron_forged", 0.0, fc_y + 0.06, fc_z - 0.28, 0.80, 0.16, 0.09, bevel=0.010)
        for sgn in (-1.0, 1.0):
            self.box("iron_forged", sgn * 0.36, fc_y + 0.06, fc_z, 0.095, 0.16, 0.54, bevel=0.008)
            # Riveted cast-iron rib plates sweeping across flanks of armored furnace chest!
            for ir_c in range(3):
                rz_c = fc_z - 0.16 + ir_c * 0.16
                self.tube("iron_forged", [(sgn * 0.38, fc_y + 0.04, rz_c), (sgn * 0.56, fc_y - 0.12, rz_c + 0.04),
                                          (sgn * 0.62, fc_y - 0.32, rz_c + 0.06)], radius=0.032, segs=7)
        arch_fc = [(math.cos(math.pi * k / 12) * 0.36, fc_y + 0.10, fc_z + 0.22 + math.sin(math.pi * k / 12) * 0.24) for k in range(13)]
        self.tube("iron_forged", arch_fc, radius=0.056, segs=8)
        # Seething molten orange furnace fire core glowing brightly across the ENTIRE cavity height!
        self.box("ember_core", 0.0, fc_y + 0.075, fc_z + 0.02, 0.60, 0.06, 0.48, bevel=0.006)
        self.cyl("ember_core", 0.0, fc_y + 0.075, fc_z + 0.22, 0.30, 0.30, 0.06, segs=14, rot=(math.pi * 0.5, 0, 0))
        # 6 Stout vertical forged-iron furnace grate bars standing cleanly in front of the glowing kiln core!
        for ig in range(6):
            gx = -0.25 + ig * 0.10
            z_top_g = fc_z + 0.22 + math.sqrt(max(0.01, 0.33 ** 2 - gx ** 2)) * 0.72
            self.strut("iron_forged", (gx, fc_y + 0.135, fc_z - 0.26), (gx, fc_y + 0.135, z_top_g), radius=0.023, segs=7)
        # Rivet studs along the furnace arch & sill
        for k in range(7):
            a = math.pi * (k + 0.5) / 7.0
            self.sphere("brass_rivet", math.cos(a) * 0.36, fc_y + 0.14, fc_z + 0.22 + math.sin(a) * 0.24, 0.019, segs=6, rings=4)
        for rx_r in (-0.28, -0.10, 0.10, 0.28):
            self.sphere("brass_rivet", rx_r, fc_y + 0.145, fc_z - 0.28, 0.018, segs=6, rings=4)

        # 3. Breakout 02: WIDE HAMMERED CAST-BRONZE CEREMONIAL OFFERING BOWL CLEANLY BETWEEN OUTSTRETCHED HANDS!
        self.hollow_bowl("bronze_bowl", 0.0, 0.86, 1.56, r_bot=0.22, r_top=0.44, h=0.24, wall=0.042, segs=24)
        self.cyl("iron_forged", 0.0, 0.86, 1.53, 0.18, 0.22, 0.08, segs=16)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("DeityMolochMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("DeityMoloch", me)
        bpy.context.collection.objects.link(obj)

        # === D. UNIFIED 3D WEATHERING: FINE BASALT CRACKS & SUBTLE SUBTERRANEAN MOSS ===
        dec = WeatheringDecorator(obj, mats)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.26,  1.82, 0.22), (-0.82,  1.82, 0.06), (0,  1, 0), 0.014, 951),
            (( 0.84,  1.82, 0.22), ( 1.28,  1.82, 0.05), (0,  1, 0), 0.014, 952),
            ((-1.82,  0.42, 0.22), (-1.82,  0.88, 0.06), (-1, 0, 0), 0.014, 953),
            (( 1.82,  0.42, 0.22), ( 1.82,  0.88, 0.06), ( 1, 0, 0), 0.014, 954),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        for mp_pt, mr, mnh, msd in (
            ((-1.62,  1.12, 0.28), 0.14, (0, 0, 1), 961),
            (( 1.60,  1.10, 0.28), 0.14, (0, 0, 1), 962),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, deity-moloch.babylon Export & effigy-moloch.webp!
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    mb = MolochBuilder(mats)
    mb.build_all()
    obj = mb.to_object(mats)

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
    it = bpy.data.images.new("Mol2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Mol512AO", ao_size, ao_size, alpha=False, float_buffer=True)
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
        em_links = list(b.inputs['Emission Color'].links)
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), float(b.inputs['Emission Strength'].default_value),
                  [(lk.from_socket, lk.to_socket) for lk in em_links])
        for lk in em_links:
            m.node_tree.links.remove(lk)
        mv = sm[mk]
        b.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        b.inputs['Emission Strength'].default_value = 1.0
    ml = bp('EMIT')
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value, saved_lks = se[mk]
        for fs, ts in saved_lks:
            m.node_tree.links.new(fs, ts)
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
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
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
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value, saved_lks = se[mk]
        for fs, ts in saved_lks:
            nt.links.new(fs, ts)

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
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.32 + 0.68 * aov), 0, 0.92)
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

    pa = sw(alb, "deity-moloch-albedo.webp",   90, half=False)
    pn = sw(nrm, "deity-moloch-normal.webp",   92, half=False)
    ps = sw(spc, "deity-moloch-spec.webp",     86, half=True)
    pe = sw(emi, "deity-moloch-emissive.webp", 88, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("DeityMoloch_Baked_2K_PBR")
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

    # Export single-mesh deity-moloch.babylon!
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
        "autoClear": True, "clearColor": [0.06, 0.05, 0.05, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "deity_moloch_baked_hero", "id": "deity_moloch_baked_hero", "uniqueId": 8201,
            "ambient": [0, 0, 0], "diffuse": [0.85, 0.83, 0.80], "specular": [0.90, 0.88, 0.86], "emissive": [1, 1, 1],
            "specularPower": 50, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("deity-moloch-albedo.webp"),
            "bumpTexture": ts("deity-moloch-normal.webp", 0.94),
            "specularTexture": ts("deity-moloch-spec.webp"),
            "emissiveTexture": ts("deity-moloch-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "deity_moloch_hero_baked", "id": "deity_moloch_hero_baked", "uniqueId": 8202, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "deity_moloch_baked_hero", "materialUniqueId": 8201,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "deity-moloch.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    # Dramatic Warm-Forge Subterranean Studio Lighting (lit cleanly from +Y front side!)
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
    add_l("Key",  'AREA', 820, (1.00, 0.90, 0.78), (-4.5,  6.2, 6.8), (52, 0, -145), 6.0)
    add_l("Fill", 'AREA', 460, (1.00, 0.62, 0.36), ( 5.8,  4.8, 4.2), (62, 0,  132), 7.0)
    add_l("Rim",  'AREA', 520, (0.76, 0.84, 0.96), ( 0.0, -6.5, 6.2), (55, 0,    0), 7.0)
    w = bpy.data.worlds.new("ForgeStudio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1)
        bg.inputs[1].default_value = 0.65

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 5.4
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 1.98))
    cp = ic + Vector((-3.8, 5.2, 3.0)).normalized() * 14.0
    co.location = cp
    co.rotation_euler = (ic - cp).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    rov = {"scene": scene}
    if win:
        rov["window"] = win

    # 1. 512x512 Transparent WebP Portrait -> game/public/art/challenge/effigy-moloch.webp!
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'WEBP'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.quality = 92
    scene.render.filepath = os.path.join(ICONS_DIR, "effigy-moloch.webp")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 2. 1280x960 Hero Preview PNG
    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((-4.8, 6.2, 4.2))
    co.rotation_euler = (Vector((0.0, 0.0, 1.98)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(BLENDER_DIR, "deity_moloch_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 3. 800x600 Bull Skull & Furnace Grate Close-Up PNG
    cd.lens = 50
    co.location = Vector((-1.25, 3.65, 2.95))
    co.rotation_euler = (Vector((0.0, 0.25, 2.62)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "deity_moloch_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "deity_moloch.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[DEITY MOLOCH 2K SCULPT COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
