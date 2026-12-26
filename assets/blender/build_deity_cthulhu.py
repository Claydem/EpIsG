"""Hero Sector V Statue 1/3: 'Статуя Ктулху' (deity-cthulhu.babylon, 2x2 tiles Underground — Pure Neon Voxel Sculpt + 2K PBR)
Monolithic Sculpted Basalt Idol of Cthulhu — Exact 1:1 Match to assets/concepts/deity-cthulhu-spec.png!

ORIENTATION: Faces +Y in Blender (+Z in Babylon) because challenge-models.ts applies visual.rotation.y = Math.PI
so every underground statue faces the player camera (-Z in Babylon) dead-on!
ZERO All-Seeing Eyes, ZERO Masonic symbols — pure monumental Lovecraftian basalt sculpture:
- A. Two-tiered weathered cyclopean basalt altar plinth (2x2) with staggered ashlar stones, front emerald-jade
     R'lyeh rune inlay step, 4 corner clawed-tripod bronze votive braziers with glowing jade embers & sea barnacles
- B. Carved Cyclopean Basalt Throne with spiral Ammonite side medallions, vertical glowing emerald rune front
     armrest panels & monolithic stone backrest
- C. Blender 5.3 Voxel-Remeshed Organic Sculpture (_organic_sculpt.py, voxel_size=0.017, smooth_iters=2):
     * Seated colossal humanoid-abyssal body: sculpted heroic chest/ribs, draped stone mantle folds, muscular arms
       & 5-clawed stone hands gripping the throne armrests, powerful thighs/calves & 4-taloned feet gripping the dais
     * Breakout 01: Bulbous furrowed cephalopod cranium, heavy overhanging brow ridges, narrow recessed glowing
       emerald-jade eyes, 10 thick writhing tapered organic beard tentacles with carved suction nodules curling over
       chest & shoulders
     * Breakout 02: Monumental arched bat-dragon folded stone wings (4 radiating carved bone ribs + thick scalloped
       stone membrane panels + sharp upper wing-thumb claws) & Fractured Tarnished-Bronze Astrolabe Halo behind head
- D. Unified BVHTree 3D Weathering: damp subterranean moss pads & fine masonry fracture cracks
- 2K Cycles procedural PBR bake (deity-cthulhu-{albedo,normal,spec,emissive}.webp) -> 1 draw call deity-cthulhu.babylon
  + 512x512 transparent WebP portrait game/public/art/challenge/effigy-cthulhu.webp!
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
# 1. Procedural Cycles PBR Shader Factory (Weathered Sea-Basalt, Obsidian, Bronze & Jade Glow)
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

    # 1. Sculpted Weathered Sea-Basalt Idol (pure noise-free procedural coastal basalt; smooth AO pass carves crevices!)
    m, nt, nodes, links, bsdf, tc = make_base("basalt_idol")
    nb = add_noise(nodes, links, tc.outputs['Object'], 4.8, detail=10.0, rough=0.70, dist=0.30)
    nf = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
    mf, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
    ff.default_value = 0.34
    links.new(nb.outputs['Fac'], fa)
    links.new(nf.outputs['Fac'], fb)
    rp_stone = add_ramp(nodes, links, fo, [
        (0.16, (0.042, 0.064, 0.058)),
        (0.50, (0.108, 0.146, 0.132)),
        (0.84, (0.195, 0.242, 0.218)),
    ])
    links.new(rp_stone.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.12
    bsdf.inputs['Roughness'].default_value = 0.58
    add_bump(nodes, links, fo, bsdf, strength=0.40, dist=0.014)

    # 2. Darker Obsidian Wing Membranes & Claws
    m, nt, nodes, links, bsdf, tc = make_base("obsidian_dark")
    no = add_noise(nodes, links, tc.outputs['Object'], 7.5, detail=9.0, rough=0.68, dist=0.25)
    rp_o = add_ramp(nodes, links, no.outputs['Fac'], [
        (0.20, (0.028, 0.042, 0.040)),
        (0.60, (0.078, 0.108, 0.102)),
        (0.88, (0.145, 0.185, 0.172)),
    ])
    links.new(rp_o.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.16
    bsdf.inputs['Roughness'].default_value = 0.48
    add_bump(nodes, links, no.outputs['Fac'], bsdf, strength=0.38, dist=0.012)

    # 3. Cyclopean Basalt Throne & Plinth Masonry (with damp mossy base gradient!)
    for vname, c0, c1, c2, mossy, rough, b_str in (
        ("plinth_basalt", (0.045, 0.056, 0.052), (0.115, 0.138, 0.128), (0.205, 0.232, 0.214), True,  0.84, 0.56),
        ("throne_carved", (0.062, 0.074, 0.068), (0.148, 0.172, 0.158), (0.248, 0.278, 0.256), False, 0.76, 0.46),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.0, detail=9.0, rough=0.68, dist=0.28)
        nf = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 3.4
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr_r = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.26, 0.26, 0.26)), (0.028, (1.0, 1.0, 1.0))])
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
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.05, (0.14, 0.28, 0.14)), (0.42, (1.0, 1.0, 1.0))])
            mm, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.68
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # 4. Patinated Ancient Bronze (Fractured Astrolabe Halo & Votive Braziers) + Sea Barnacles
    for mname, c0, c1, met, rough, b_str in (
        ("bronze_patina", (0.145, 0.112, 0.058), (0.385, 0.305, 0.145), 0.86, 0.36, 0.30),
        ("brass_aged",    (0.240, 0.188, 0.078), (0.520, 0.415, 0.185), 0.88, 0.28, 0.22),
        ("barnacle",      (0.285, 0.295, 0.268), (0.485, 0.495, 0.455), 0.00, 0.86, 0.44),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.68, dist=0.22)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.22, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    # 5. Subterranean Moss & Crack Materials (wf_*)
    for fname, c0, c1, rough, b_str in (
        ("wf_ivy_leaf",   (0.030, 0.105, 0.036), (0.102, 0.225, 0.068), 0.68, 0.26),
        ("wf_fern_blade", (0.036, 0.115, 0.042), (0.112, 0.245, 0.075), 0.68, 0.24),
        ("wf_ivy_stem",   (0.042, 0.036, 0.024), (0.092, 0.078, 0.048), 0.86, 0.34),
        ("wf_moss_pad",   (0.032, 0.108, 0.038), (0.105, 0.225, 0.068), 0.92, 0.52),
        ("wf_crack_dark", (0.014, 0.016, 0.016), (0.036, 0.040, 0.038), 0.96, 0.42),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=7.0, rough=0.70)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.010)

    m, nt, nodes, links, bsdf, tc = make_base("void_dark")
    bsdf.inputs['Base Color'].default_value = (0.008, 0.012, 0.012, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.96

    # 6. Rich Saturated Eldritch Emerald-Jade Glowing Eyes, Carved R'lyeh Rune Inlays & Brazier Embers (stays green under AgX!)
    m, nt, nodes, links, bsdf, tc = make_base("emerald_eye")
    bsdf.inputs['Base Color'].default_value = (0.05, 0.95, 0.48, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.10
    bsdf.inputs['Emission Color'].default_value = (0.04, 0.98, 0.45, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.6

    m, nt, nodes, links, bsdf, tc = make_base("emerald_rune")
    bsdf.inputs['Base Color'].default_value = (0.03, 0.78, 0.38, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (0.03, 0.86, 0.42, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 1.9

    return mats


# ---------------------------------------------------------------------------
# 2. Monolithic Sculptural Cthulhu Idol Builder (Faces +Y in Blender!)
# ---------------------------------------------------------------------------
class CthulhuBuilder:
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

    def votive_brazier(self, bx, by, z_base):
        """Breakout 03: Clawed tripod patinated bronze votive brazier glowing with jade-emerald embers."""
        self.cyl("throne_carved", bx, by, z_base + 0.04, 0.20, 0.17, 0.08, segs=8, smooth=False)
        for k in range(3):
            a = 2 * math.pi * k / 3.0 + 0.4
            self.strut("bronze_patina",
                       (bx + math.cos(a) * 0.14, by + math.sin(a) * 0.14, z_base + 0.07),
                       (bx + math.cos(a) * 0.10, by + math.sin(a) * 0.10, z_base + 0.36),
                       radius=0.024, segs=6)
            self.sphere("bronze_patina", bx + math.cos(a) * 0.14, by + math.sin(a) * 0.14, z_base + 0.08, 0.032, segs=7, rings=5)
        self.cyl("bronze_patina", bx, by, z_base + 0.36, 0.12, 0.21, 0.14, segs=16)
        self.cyl("brass_aged",    bx, by, z_base + 0.44, 0.23, 0.23, 0.038, segs=16)
        self.cyl("void_dark",     bx, by, z_base + 0.45, 0.17, 0.17, 0.02, segs=14)
        # Sculpted glowing emerald-jade eldritch coal mound!
        self.sphere("emerald_rune", bx, by, z_base + 0.45, 0.135, sx=1.0, sy=1.0, sz=0.52, segs=10, rings=7)
        self.sphere("emerald_eye",  bx, by, z_base + 0.48, 0.072, sx=1.0, sy=1.0, sz=0.55, segs=8, rings=6)

    def wing_membrane_panel(self, mk, p_root, p_top0, p_top1, p_bot0, p_bot1, thick=0.055):
        """Thick sculptural scalloped stone wing membrane spanning between two curved bone ribs."""
        b2 = bmesh.new()
        # Subdivided curved scalloped quad from root to scalloped bottom edge
        r_v = Vector(p_root)
        t0, t1 = Vector(p_top0), Vector(p_top1)
        b0, b1 = Vector(p_bot0), Vector(p_bot1)
        # Scallop inward curve at bottom edge midpoint!
        b_mid = 0.5 * (b0 + b1) + (r_v - 0.5 * (b0 + b1)).normalized() * 0.16
        t_mid = 0.5 * (t0 + t1)
        n_dir = (t1 - t0).cross(b0 - t0)
        n_dir = n_dir.normalized() if n_dir.length > 1e-6 else Vector((0, 1, 0))
        half = n_dir * (thick * 0.5)
        pts_grid = [
            [r_v, t0, t_mid, t1],
            [r_v.lerp(b0, 0.55), t0.lerp(b0, 0.55), t_mid.lerp(b_mid, 0.55), t1.lerp(b1, 0.55)],
            [b0, b0.lerp(b_mid, 0.5), b_mid, b1],
        ]
        front, back = [], []
        for row in pts_grid:
            f_row, k_row = [], []
            for p in row:
                f_row.append(b2.verts.new(p + half))
                k_row.append(b2.verts.new(p - half))
            front.append(f_row)
            back.append(k_row)
        for ir in range(2):
            for ic in range(3):
                b2.faces.new((front[ir][ic], front[ir][ic + 1], front[ir + 1][ic + 1], front[ir + 1][ic]))
                b2.faces.new((back[ir][ic], back[ir + 1][ic], back[ir + 1][ic + 1], back[ir][ic + 1]))
        # Stitch outer rim edges
        for ic in range(3):
            b2.faces.new((front[0][ic], back[0][ic], back[0][ic + 1], front[0][ic + 1]))
            b2.faces.new((front[2][ic], front[2][ic + 1], back[2][ic + 1], back[2][ic]))
        for ir in range(2):
            b2.faces.new((front[ir][0], front[ir + 1][0], back[ir + 1][0], back[ir][0]))
            b2.faces.new((front[ir][3], back[ir][3], back[ir + 1][3], front[ir + 1][3]))
        self._add(b2, mk, smooth=True)

    # ------------------------------------------------------------------
    # Build Complete Monolithic Cthulhu Statue (Faces +Y!)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(501)

        # === A. TWO-TIER CYCLOPEAN BASALT ALTAR PLINTH (2x2 TILES, Z=0..0.52) ===
        # Tier 1 foundation core + staggered cyclopean beveled basalt blocks around perimeter
        self.box("plinth_basalt", 0.0, 0.0, 0.13, 3.64, 3.64, 0.26, bevel=0.016)
        for ix in range(6):
            for iy in range(6):
                if 1 <= ix <= 4 and 1 <= iy <= 4:
                    continue
                bx = -1.55 + ix * 0.62
                by = -1.55 + iy * 0.62
                hj = rng.uniform(-0.010, 0.010)
                self.box("plinth_basalt", bx, by, 0.14 + hj, 0.58, 0.58, 0.28, bevel=0.016)
        # Tier 2 upper basalt altar dais (Z = 0.26..0.52)
        self.box("plinth_basalt", 0.0, -0.02, 0.39, 2.62, 2.58, 0.26, bevel=0.018)
        for ix in range(4):
            for sgn in (-1.0, 1.0):
                bx = -0.96 + ix * 0.64
                self.box("throne_carved", bx, sgn * 1.24, 0.40, 0.59, 0.24, 0.26, bevel=0.014)
        # Projecting front R'lyeh rune riser step (+Y front!) with recessed glowing emerald glyphs!
        self.box("throne_carved", 0.0, 1.44, 0.36, 1.56, 0.30, 0.22, bevel=0.014)
        self.box("void_dark",     0.0, 1.59, 0.36, 1.26, 0.03, 0.11, bevel=0.0)
        # Crisp angular R'lyeh rune strokes gleaming emerald-jade along the front riser
        for k in range(9):
            rx = -0.54 + k * 0.135
            self.box("emerald_rune", rx, 1.602, 0.36, 0.024, 0.018, 0.088, rot=(0, (0.35 if k % 2 else -0.25), 0), bevel=0.002)
            if k % 2 == 0:
                self.box("emerald_rune", rx + 0.04, 1.602, 0.39, 0.062, 0.018, 0.020, bevel=0.002)
            else:
                self.box("emerald_rune", rx - 0.03, 1.602, 0.33, 0.058, 0.018, 0.020, bevel=0.002)
        # 4 Corner Bronze Votive Braziers with jade embers!
        for sx in (-1.52, 1.52):
            for sy in (-1.52, 1.52):
                self.votive_brazier(sx, sy, 0.26)
        # Calcified sea barnacles clinging near damp plinth edges
        for bx_b, by_b, bz_b, br_b in (
            (-1.76,  1.22, 0.28, 0.042), (-1.68,  1.34, 0.29, 0.035), (1.74,  1.18, 0.28, 0.040),
            ( 1.66,  1.30, 0.29, 0.032), (-1.75, -1.10, 0.28, 0.038), (1.76, -1.16, 0.28, 0.036),
        ):
            self.cyl("barnacle", bx_b, by_b, bz_b, br_b, br_b * 0.45, br_b * 1.15, segs=7)

        # === B. CARVED CYCLOPEAN BASALT THRONE (Z = 0.52..2.22, Faces +Y!) ===
        # Main monolithic throne seat block
        self.box("throne_carved", 0.0, -0.18, 0.90, 1.72, 1.38, 0.76, bevel=0.020)
        # Heavy carved side armrests with spiral Ammonite outer reliefs & glowing emerald front rune strips!
        for sgn in (-1.0, 1.0):
            ax = sgn * 0.92
            self.box("throne_carved", ax, -0.14, 1.12, 0.38, 1.48, 1.20, bevel=0.020)
            self.box("throne_carved", ax, -0.14, 1.74, 0.44, 1.56, 0.14, bevel=0.016)  # armrest top slab
            # Carved spiral Ammonite relief on outer flank of each armrest!
            sp_pts = []
            for k in range(22):
                t = k / 21.0
                a = t * 2.45 * math.pi
                r = 0.03 + 0.25 * t
                sp_pts.append((ax + sgn * (0.19 + 0.015 * t), -0.14 + math.cos(a) * r, 1.12 + math.sin(a) * r))
            self.tube("throne_carved", sp_pts, radius=lambda u: 0.018 + 0.022 * u, segs=6)
            # Glowing emerald rune strip carved into front (+Y) vertical face of each armrest pillar!
            self.box("void_dark", ax, 0.60, 1.12, 0.16, 0.03, 0.88, bevel=0.0)
            for ir in range(5):
                rz = 0.78 + ir * 0.17
                self.box("emerald_rune", ax, 0.616, rz, 0.085, 0.018, 0.024, rot=(0, 0.38 * sgn, 0), bevel=0.002)
                self.box("emerald_rune", ax + sgn * 0.02, 0.616, rz + 0.045, 0.022, 0.018, 0.075, bevel=0.002)
        # High carved monolithic stone throne backrest behind shoulders
        self.box("throne_carved", 0.0, -0.80, 1.44, 1.98, 0.32, 1.84, bevel=0.022)
        self.box("throne_carved", 0.0, -0.80, 2.38, 2.08, 0.38, 0.14, bevel=0.016)

        # === C. VOXEL-SCULPTED COLOSSAL SEATED CTHULHU IDOL (ClayArmature -> Voxel Remesh!) ===
        clay = ClayArmature()

        # 1. Broad Seated Torso, Pelvis, Pectorals, Ribcage & Traps
        torso_pts = [(0.0, -0.22, 1.32), (0.0, -0.16, 1.72), (0.0, -0.10, 2.15), (0.0, -0.06, 2.52), (0.0, -0.02, 2.74)]
        clay.loft_tube(torso_pts, lambda f: 0.50 + 0.12 * math.sin(f * math.pi) - 0.18 * (f ** 3), segs=16, ellip=(1.22, 0.82))
        # Sculpted heroic pectoral plates, deltoid caps & sternal furrow
        for sgn in (-1.0, 1.0):
            clay.metablob((sgn * 0.30, 0.24, 2.36), 0.24, sx=1.15, sy=0.82, sz=0.95)
            clay.metablob((sgn * 0.56, 0.04, 2.48), 0.26, sx=1.05, sy=0.98, sz=1.05)  # massive deltoids
            clay.metablob((sgn * 0.32, -0.12, 2.66), 0.24, sx=1.18, sy=0.95, sz=0.82) # heavy traps
            # Sculpted lateral rib ridges
            for ir in range(3):
                clay.metablob((sgn * 0.36, 0.18, 2.04 - ir * 0.15), 0.13, sx=1.35, sy=0.72, sz=0.55)

        # 2. Draped Carved Stone Ceremonial Loin-Cloth / Mantle across Lap & Knees
        clay.metablob((0.0, 0.22, 1.56), 0.42, sx=1.35, sy=0.92, sz=0.52)
        for fold_x, fold_y, z_end, r_f in (
            ( 0.00, 0.56, 0.72, 0.13), (-0.18, 0.54, 0.78, 0.11), (0.18, 0.54, 0.78, 0.11),
            (-0.32, 0.50, 0.88, 0.09), ( 0.32, 0.50, 0.88, 0.09),
        ):
            f_pts = clay.catmull_open([(fold_x * 0.7, 0.32, 1.58), (fold_x, fold_y, 1.24), (fold_x * 1.05, fold_y + 0.04, z_end)], subdiv=4)
            clay.loft_tube(f_pts, lambda f, rf=r_f: rf * (1.15 - 0.38 * f), segs=10)

        # 3. Muscular Seated Thighs, Knees, Shins & 4-Taloned Feet Gripping Front Plinth!
        for sgn in (-1.0, 1.0):
            thigh = clay.catmull_open([(sgn * 0.38, -0.04, 1.44), (sgn * 0.46, 0.36, 1.42), (sgn * 0.50, 0.72, 1.36)], subdiv=4)
            clay.loft_tube(thigh, lambda f: 0.26 - 0.04 * f, segs=14)
            clay.metablob((sgn * 0.50, 0.78, 1.34), 0.21, sx=0.95, sy=1.05, sz=1.02)  # sculpted knee
            shin = clay.catmull_open([(sgn * 0.50, 0.76, 1.32), (sgn * 0.52, 0.72, 0.94), (sgn * 0.50, 0.78, 0.58)], subdiv=4)
            clay.loft_tube(shin, lambda f: 0.20 - 0.04 * f + 0.03 * math.sin(f * math.pi), segs=12)
            # Foot arch & 4 splayed muscular toes gripping the stone dais!
            clay.metablob((sgn * 0.50, 0.90, 0.58), 0.16, sx=1.25, sy=1.45, sz=0.58)
            for it in range(4):
                tx_off = sgn * (0.34 + it * 0.11)
                toe_pts = [(sgn * 0.48 + (tx_off - sgn * 0.48) * 0.3, 0.94, 0.58),
                           (tx_off, 1.12, 0.57), (tx_off * 1.03, 1.24, 0.53)]
                clay.loft_tube(toe_pts, lambda f: 0.052 * (1.0 - 0.52 * f), segs=8)

        # 4. Massive Arms, Forearms & 5-Clawed Hands Resting on Stone Throne Armrests!
        for sgn in (-1.0, 1.0):
            arm_pts = clay.catmull_open([
                (sgn * 0.62,  0.00, 2.44),
                (sgn * 0.84, -0.14, 2.10),
                (sgn * 0.90, -0.14, 1.84),
                (sgn * 0.90,  0.16, 1.84),
                (sgn * 0.88,  0.50, 1.84),
            ], subdiv=5)
            clay.loft_tube(arm_pts, lambda f: 0.21 - 0.05 * f, segs=12)
            # Broad palm resting atop front armrest corner + 4 curling stone fingers gripping down over the edge!
            clay.metablob((sgn * 0.88, 0.56, 1.84), 0.145, sx=1.18, sy=1.25, sz=0.68)
            for ifg in range(4):
                fx_f = sgn * (0.76 + ifg * 0.082)
                f_pts = [(fx_f, 0.62, 1.84), (fx_f, 0.72, 1.79), (fx_f, 0.75, 1.66)]
                clay.loft_tube(f_pts, lambda f: 0.038 * (1.0 - 0.48 * f), segs=7)

        # 5. Breakout 01: Smooth Majestic Bulbous Cephalopod Cranium & Angry Overhanging Brow Arches!
        # Deep muscular neck + majestic rounded domed octopus skull (no cone-tip nub!)
        clay.loft_tube([(0.0, -0.02, 2.64), (0.0, 0.05, 2.94), (0.0, 0.02, 3.24)],
                       lambda f: 0.28 + 0.09 * math.sin(f * math.pi), segs=18, ellip=(1.05, 1.18))
        clay.metablob((0.0, -0.02, 3.28), 0.36, sx=1.08, sy=1.28, sz=1.18)  # broad majestic domed cranium
        clay.metablob((0.0, -0.14, 3.38), 0.28, sx=0.96, sy=1.18, sz=1.05)  # swept-back occipital dome
        for sgn in (-1.0, 1.0):
            # Subtle temporal brain-lobe ridges framing the bulbous dome
            clay.metablob((sgn * 0.24, 0.02, 3.32), 0.20, sx=0.82, sy=1.25, sz=1.12)
            # Dramatic heavy angry overhanging brow ridge & cheek ridge carving out deep orbital shadow!
            brow = clay.catmull_open([
                (sgn * 0.03, 0.42, 3.09),
                (sgn * 0.19, 0.46, 3.19),
                (sgn * 0.35, 0.34, 3.16),
                (sgn * 0.40, 0.12, 3.04),
            ], subdiv=4)
            clay.loft_tube(brow, lambda f: 0.072 + 0.022 * math.sin(f * math.pi), segs=10)
            clay.metablob((sgn * 0.24, 0.34, 2.93), 0.105, sx=1.18, sy=0.82, sz=0.58)
        # Central nose/oral bridge where beard tentacles emerge
        clay.metablob((0.0, 0.36, 2.94), 0.18, sx=1.25, sy=1.05, sz=0.88)

        # Fuse entire seated Cthulhu organic body + cephalopod head into ONE seamless carved basalt statue!
        voxel_fuse_into_builder(
            clay, self, "basalt_idol",
            voxel_size=0.017, smooth_iters=2, smooth_factor=0.50, decimate_ratio=0.34,
            displace={"type": 'CLOUDS', "scale": 0.11, "depth": 3, "strength": 0.007},
        )

        # === CRISP SEPARATE SCULPTED TENTACLE BEARD (11 distinct twisting tapered tentacles + suction nodules!) ===
        tentacle_specs = [
            # Long central braided pair sweeping down the chest
            [(-0.06, 0.39, 2.91), (-0.11, 0.56, 2.66), (-0.05, 0.60, 2.34), (-0.15, 0.56, 2.00), (-0.07, 0.50, 1.72)],
            [( 0.06, 0.39, 2.91), ( 0.12, 0.56, 2.68), ( 0.07, 0.60, 2.36), ( 0.17, 0.54, 2.02), ( 0.09, 0.48, 1.74)],
            # Inner flanking curling tendrils
            [(-0.17, 0.36, 2.90), (-0.30, 0.50, 2.64), (-0.38, 0.48, 2.32), (-0.28, 0.48, 2.04), (-0.40, 0.44, 1.84)],
            [( 0.17, 0.36, 2.90), ( 0.30, 0.50, 2.64), ( 0.38, 0.48, 2.32), ( 0.28, 0.48, 2.04), ( 0.40, 0.44, 1.84)],
            # Dramatic moustache tentacles sweeping & curling over clavicles & shoulders!
            [(-0.24, 0.32, 2.93), (-0.46, 0.40, 2.76), (-0.66, 0.34, 2.58), (-0.74, 0.24, 2.38), (-0.60, 0.30, 2.24)],
            [( 0.24, 0.32, 2.93), ( 0.46, 0.40, 2.76), ( 0.66, 0.34, 2.58), ( 0.74, 0.24, 2.38), ( 0.60, 0.30, 2.24)],
            # Front proud central crest tentacle + flanking inner tendrils for rich 3D depth!
            [( 0.00, 0.44, 2.88), ( 0.01, 0.64, 2.62), (-0.04, 0.68, 2.34), ( 0.04, 0.64, 2.08), (-0.02, 0.58, 1.90)],
            [(-0.13, 0.41, 2.86), (-0.23, 0.60, 2.58), (-0.19, 0.62, 2.28), (-0.30, 0.56, 2.06)],
            [( 0.13, 0.41, 2.86), ( 0.23, 0.60, 2.58), ( 0.19, 0.62, 2.28), ( 0.30, 0.56, 2.06)],
            # Swept-back outer jaw tendrils framing the neck
            [(-0.29, 0.22, 2.94), (-0.54, 0.18, 2.78), (-0.76, 0.08, 2.60), (-0.84, -0.04, 2.44)],
            [( 0.29, 0.22, 2.94), ( 0.54, 0.18, 2.78), ( 0.76, 0.08, 2.60), ( 0.84, -0.04, 2.44)],
        ]
        # Helper catmull for crisp tubes
        def cat_pts(ctrl, subdiv=5):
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
        for ti, ctrl in enumerate(tentacle_specs):
            tpts = cat_pts(ctrl, subdiv=5)
            r_root = 0.082 if ti < 4 else 0.068
            self.tube("basalt_idol", tpts, radius=lambda u, rr=r_root: rr * (1.0 - 0.78 * (u ** 1.15)), segs=12)
            # Subtle sculpted stone suction-cup beads along the curling mid-tips of major tentacles!
            if ti < 6:
                for k_s in range(4, len(tpts) - 3, 3):
                    sp_v = tpts[k_s]
                    u_s = k_s / float(len(tpts) - 1)
                    r_sc = max(0.014, r_root * (1.0 - 0.75 * u_s) * 0.45)
                    self.sphere("obsidian_dark", sp_v.x, sp_v.y + r_sc * 1.1, sp_v.z, r_sc, segs=7, rings=5)

        # === CRISP NON-REMESHED ACCENTS: PIERCING RECESSED EMERALD EYES, CLAWS, SMOOTH BAT-WINGS & ASTROLABE HALO! ===
        # Piercing narrow almond-slit glowing emerald-jade eyes clearly visible beneath overhanging angry stone brow ridges!
        for sgn in (-1.0, 1.0):
            # Dark recessed shadow socket
            self.sphere("void_dark",   sgn * 0.165, 0.415, 3.05, 0.072, sx=1.42, sy=0.62, sz=0.58, rot=(0, -0.22 * sgn, -0.24 * sgn), segs=10, rings=7)
            # Glowing piercing emerald almond slit eye right inside the shadowed orbital recess!
            self.sphere("emerald_eye", sgn * 0.165, 0.448, 3.05, 0.044, sx=1.65, sy=0.52, sz=0.38, rot=(0, -0.24 * sgn, -0.26 * sgn), segs=10, rings=7)
        # Sharp obsidian stone claws on hands & feet!
        for sgn in (-1.0, 1.0):
            for ifg in range(4):
                fx_f = sgn * (0.76 + ifg * 0.082)
                self.cyl("obsidian_dark", fx_f, 0.755, 1.61, 0.020, 0.004, 0.095, segs=7, rot=(0.25, 0, 0))
            for it in range(4):
                tx_off = sgn * (0.34 + it * 0.11)
                self.cyl("obsidian_dark", tx_off * 1.04, 1.28, 0.51, 0.026, 0.005, 0.11, segs=7, rot=(1.35, 0, 0))

        # Breakout 02: Monumental Sweeping Curved Bat-Dragon Stone Wings (smooth Catmull arches, zero z-fighting!)
        for sgn in (-1.0, 1.0):
            w_root = Vector((sgn * 0.42, -0.34, 2.52))
            w_apex = Vector((sgn * 1.38, -0.58, 3.82))
            # Smooth sweeping curved leading wing-arm bone hugging the outer membrane edge cleanly!
            arm_ctrl = [
                w_root,
                Vector((sgn * 0.88, -0.56, 3.24)),
                w_apex,
                Vector((sgn * 1.50, -0.44, 3.04)),
                Vector((sgn * 1.50, -0.32, 2.18)),
                Vector((sgn * 1.44, -0.22, 1.34)),
            ]
            self.tube("basalt_idol", cat_pts(arm_ctrl, subdiv=5), radius=lambda u: 0.112 * (1.0 - 0.50 * u), segs=10)
            # Sharp curved obsidian wing-thumb spur at the wing apex!
            self.cyl("obsidian_dark", w_apex.x - sgn * 0.02, w_apex.y + 0.08, w_apex.z + 0.13, 0.048, 0.006, 0.26,
                     segs=8, rot=(0.35, -0.25 * sgn, 0))
            # 3 Graceful Curved Radiating Wing Finger-Ribs standing proud of the obsidian membrane!
            rib_tips = [
                Vector((sgn * 1.44, -0.22, 1.34)),
                Vector((sgn * 1.22, -0.42, 1.54)),
                Vector((sgn * 0.94, -0.54, 1.76)),
                Vector((sgn * 0.62, -0.58, 2.02)),
            ]
            for rt in rib_tips[1:]:
                r_mid = w_apex.lerp(rt, 0.5) + Vector((sgn * 0.06, -0.04, 0.08))
                self.tube("basalt_idol", cat_pts([w_apex, r_mid, rt], subdiv=4), radius=lambda u: 0.072 * (1.0 - 0.54 * u), segs=8)
            # Clean obsidian wing membrane panels embedded smoothly into the curved leading bone & inner ribs (ZERO daylight slit!)
            for idx_m in range(len(rib_tips) - 1):
                off_b = Vector((0, -0.018, 0))
                p_t0 = w_apex.lerp(rib_tips[idx_m], 0.04) + off_b
                p_t1 = w_apex.lerp(rib_tips[idx_m + 1], 0.04) + off_b
                b_out = rib_tips[idx_m] + Vector((sgn * 0.04, 0, 0)) if idx_m == 0 else rib_tips[idx_m]
                self.wing_membrane_panel("obsidian_dark", w_root + off_b, p_t0, p_t1,
                                         b_out + off_b, rib_tips[idx_m + 1] + off_b, thick=0.048)

        # Breakout 02: Fractured Patinated-Bronze Astrolabe Halo behind Cthulhu's Cranium!
        halo_c = Vector((0.0, -0.44, 3.38))
        halo_r = 0.74
        # 3 broken/fractured weathered bronze arc segments (leaving jagged gaps just like concept!)
        for a_deg0, a_deg1 in ((-52, 58), (74, 166), (186, 232)):
            arc_pts = []
            for k in range(18):
                a = math.radians(a_deg0 + (a_deg1 - a_deg0) * (k / 17.0))
                arc_pts.append((halo_c.x + math.cos(a) * halo_r, halo_c.y, halo_c.z + math.sin(a) * halo_r))
            self.tube("bronze_patina", arc_pts, radius=0.056, segs=10)
            # Inner thin brass astrolabe gauge track
            in_pts = []
            for k in range(16):
                a = math.radians(a_deg0 + (a_deg1 - a_deg0) * (k / 15.0))
                in_pts.append((halo_c.x + math.cos(a) * (halo_r - 0.095), halo_c.y, halo_c.z + math.sin(a) * (halo_r - 0.095)))
            self.tube("brass_aged", in_pts, radius=0.020, segs=6)
            # Radial celestial astrolabe pointer spikes along outer ring!
            for deg_sp in range(a_deg0 + 14, a_deg1 - 10, 26):
                a = math.radians(deg_sp)
                p_base = (halo_c.x + math.cos(a) * (halo_r + 0.03), halo_c.y, halo_c.z + math.sin(a) * (halo_r + 0.03))
                p_tip  = (halo_c.x + math.cos(a) * (halo_r + 0.17), halo_c.y, halo_c.z + math.sin(a) * (halo_r + 0.17))
                self.strut("brass_aged", p_base, p_tip, radius=0.020, segs=6)

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("DeityCthulhuMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("DeityCthulhu", me)
        bpy.context.collection.objects.link(obj)

        # === D. UNIFIED 3D WEATHERING: DAMP SUBTERRANEAN MOSS PADS & STONE CRACKS ===
        dec = WeatheringDecorator(obj, mats)
        for mp_pt, mr, mnh, msd in (
            ((-1.58,  1.22, 0.28), 0.18, (0, 0, 1), 901),
            (( 1.56,  1.18, 0.28), 0.17, (0, 0, 1), 902),
            ((-1.15,  1.42, 0.28), 0.16, (0, 0, 1), 903),
            (( 1.18,  1.38, 0.28), 0.16, (0, 0, 1), 904),
            ((-1.52, -1.24, 0.28), 0.18, (0, 0, 1), 905),
            (( 1.52, -1.24, 0.28), 0.18, (0, 0, 1), 906),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-1.22,  1.82, 0.22), (-0.82,  1.82, 0.05), (0,  1, 0), 0.014, 921),
            (( 0.86,  1.82, 0.22), ( 1.24,  1.82, 0.06), (0,  1, 0), 0.014, 922),
            ((-1.82,  0.48, 0.22), (-1.82,  0.94, 0.06), (-1, 0, 0), 0.014, 923),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, deity-cthulhu.babylon Export & effigy-cthulhu.webp!
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = build_procedural_materials()
    cb = CthulhuBuilder(mats)
    cb.build_all()
    obj = cb.to_object(mats)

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
    it = bpy.data.images.new("Cth2KScr", tex_size, tex_size, alpha=False, float_buffer=True)
    ia = bpy.data.images.new("Cth512AO", ao_size, ao_size, alpha=False, float_buffer=True)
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
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.32 + 0.68 * aov), 0, 0.90)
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

    pa = sw(alb, "deity-cthulhu-albedo.webp",   90, half=False)
    pn = sw(nrm, "deity-cthulhu-normal.webp",   92, half=False)
    ps = sw(spc, "deity-cthulhu-spec.webp",     86, half=True)
    pe = sw(emi, "deity-cthulhu-emissive.webp", 88, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("DeityCthulhu_Baked_2K_PBR")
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
    b.inputs['Emission Strength'].default_value = 1.95
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

    # Export single-mesh deity-cthulhu.babylon!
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
        "autoClear": True, "clearColor": [0.06, 0.09, 0.11, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "deity_cthulhu_baked_hero", "id": "deity_cthulhu_baked_hero", "uniqueId": 8101,
            "ambient": [0, 0, 0], "diffuse": [0.84, 0.86, 0.85], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 48, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("deity-cthulhu-albedo.webp"),
            "bumpTexture": ts("deity-cthulhu-normal.webp", 0.94),
            "specularTexture": ts("deity-cthulhu-spec.webp"),
            "emissiveTexture": ts("deity-cthulhu-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "deity_cthulhu_hero_baked", "id": "deity_cthulhu_hero_baked", "uniqueId": 8102, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "deity_cthulhu_baked_hero", "materialUniqueId": 8101,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "deity-cthulhu.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    # Dramatic Subterranean Studio Lighting (lit cleanly from +Y front side where Cthulhu faces!)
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
    add_l("Key",  'AREA', 780, (0.94, 0.98, 0.95), (-4.5,  6.2, 6.8), (52, 0, -145), 6.0)
    add_l("Fill", 'AREA', 460, (0.48, 0.85, 0.76), ( 5.8,  4.8, 4.2), (62, 0,  132), 7.0)
    add_l("Rim",  'AREA', 520, (0.72, 0.94, 0.86), ( 0.0, -6.5, 6.2), (55, 0,    0), 7.0)
    w = bpy.data.worlds.new("SanctumStudio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.06, 0.07, 1)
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

    # 1. 512x512 Transparent WebP Portrait -> game/public/art/challenge/effigy-cthulhu.webp!
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'WEBP'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.quality = 92
    scene.render.filepath = os.path.join(ICONS_DIR, "effigy-cthulhu.webp")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 2. 1280x960 Hero Preview PNG (full statue + plinth + halo framing!)
    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((-4.8, 6.2, 4.2))
    co.rotation_euler = (Vector((0.0, 0.0, 2.02)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(BLENDER_DIR, "deity_cthulhu_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 3. 800x600 Face & Tentacle Beard Close-Up PNG
    cd.lens = 54
    co.location = Vector((-1.15, 3.15, 3.15))
    co.rotation_euler = (Vector((0.0, 0.12, 2.86)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "deity_cthulhu_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "deity_cthulhu.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[DEITY CTHULHU 2K SCULPT COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


if __name__ == "__main__":
    main()
