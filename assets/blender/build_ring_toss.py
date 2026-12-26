"""Hero Coastal Ring-Toss Pavilion 'Кольцеброс' (ringToss, 2x2 tiles, v1) — Exact 1:1 Match to assets/concepts/ring-toss-spec.png!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector III · Wonder Bay):
- A. Weathered granite quay plinth (2x2 footprint: X, Y in [-1.96, +1.96], Z = 0.0..0.36):
  * Damp mossy base skirt, 2 staggered beveled ashlar courses, overhanging perimeter coping
  * 8x8 beveled flagstone terrace paving
  * 4 turned cast-iron front bollards + 1 left return bollard linked by sagging tarred hemp ropes
  * Breakout 03: Recessed riveted antique bronze side inspection hatch (X=-1.58, Y=-0.26)
    with 12 perimeter rivets, hinges, padlock hasp, circular occult ring & sculpted Eye seal
- B. Dark varnished-teak pavilion (X in [-1.32, +1.32], Y in [-0.76, +1.24], Z = 0.36..2.26):
  * 4 chamfered corner posts with stone bases, brass corner L-brackets, capitals & curved corbels
  * Front throwing counter with 3 recessed wainscoting panels, brass studs & tubular foot rail
  * Breakout 03: Central tarnished-brass medallion with Masonic compass-and-square & true 3D Eye
  * Open side alcoves (front half) with 6 lathe-turned teak balusters per side + paneled back half
  * Twin hanging brass nautical lanterns with forged-iron brackets & warm amber glass cores
  * Counter props: twin stacks of hemp throwing rings, brass call bell, slate chalkboard easel
- C. Breakout 01: Scalloped 13-stripe faded navy/cream canvas awning (explicit loft, zero tilt error)
  with semicircular scalloped valance flaps, side gussets, iron support rods & carved teak/brass
  arch sign with readable 3D 'RING TOSS' lettering + sculpted Eye & nautical compass crest
- D. Breakout 01 & 02: 3-tier burgundy-velvet target stage with 18 turned sea-green/amber glass
  bottles & wooden/brass pegs, 6 tossed hemp rings, bronze kraken-tentacle bottle stand,
  and 3-tier interior curio shelves holding miniature brass owls, glass fishing floats, bottled
  miniature ships, tarnished silver/brass goblets & waxed keepsake boxes
- E. Bellcast oxidized verdigris-copper hipped roof (10-ring smooth loft) with raised standing seams,
  brass ridge saddle & sculpted 3D perched brass owl weathervane on cardinal compass arms
- 2K Cycles procedural PBR bake (ring-toss-albedo/normal/spec/emissive.webp) -> 1 draw call (.babylon)
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler, Matrix

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Moody Old-Money Coastal Fairground)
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
        tc.location = (-1250, 0)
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

    # 1. Weathered Coastal Granite Family (with vertical Z-gradient damp algae near ground)
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.125, 0.120, 0.104), (0.255, 0.244, 0.212), (0.375, 0.360, 0.318), True,  0.52),
        ("granite_paving", (0.112, 0.108, 0.094), (0.220, 0.210, 0.184), (0.330, 0.316, 0.278), False, 0.44),
        ("granite_carved", (0.145, 0.138, 0.120), (0.285, 0.272, 0.238), (0.415, 0.398, 0.352), False, 0.38),
        ("granite_moss",   (0.044, 0.068, 0.038), (0.098, 0.128, 0.074), (0.168, 0.192, 0.122), True,  0.58),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.2, detail=10.0, rough=0.68, dist=0.22)
        nf = add_noise(nodes, links, tc.outputs['Object'], 26.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 11.5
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
            zr = add_ramp(nodes, links, sep.outputs['Z'], [(0.02, (0.36, 0.38, 0.36)), (0.16, (1.0, 1.0, 1.0))])
            mm = nodes.new('ShaderNodeMix')
            mm.data_type = 'RGBA'
            mm.blend_type = 'MULTIPLY'
            mm.inputs['Factor'].default_value = 0.72
            links.new(col_out, mm.inputs['A'])
            links.new(zr.outputs['Color'], mm.inputs['B'])
            col_out = mm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.86
        mb = nodes.new('ShaderNodeMix')
        mb.data_type = 'FLOAT'
        mb.inputs['Factor'].default_value = 0.25
        links.new(mf.outputs['Result'], mb.inputs['A'])
        links.new(vr.outputs['Distance'], mb.inputs['B'])
        add_bump(nodes, links, mb.outputs['Result'], bsdf, strength=b_str, dist=0.015)

    # 2. Varnished Teak & Dark Interior Teak (stretched wood grain)
    for wname, c0, c1, c2, rough in (
        ("varnished_teak", (0.068, 0.036, 0.018), (0.155, 0.088, 0.044), (0.245, 0.145, 0.072), 0.56),
        ("teak_dark",      (0.032, 0.018, 0.010), (0.072, 0.042, 0.022), (0.125, 0.074, 0.038), 0.64),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.8, 12.0, 2.2)
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nw = add_noise(nodes, links, mp.outputs['Vector'], 5.8, detail=9.0, rough=0.68, dist=0.55)
        rp = add_ramp(nodes, links, nw.outputs['Fac'], [(0.22, c0), (0.54, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nw.outputs['Fac'], bsdf, strength=0.34, dist=0.012)

    # 3. Oxidized Verdigris Copper (mottled antique bronze crevices + sea-green patina ridges)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    n_c1 = add_noise(nodes, links, tc.outputs['Object'], 5.0, detail=10.0, rough=0.68, dist=0.32)
    n_c2 = add_noise(nodes, links, tc.outputs['Object'], 22.0, detail=6.0, rough=0.72)
    mc = nodes.new('ShaderNodeMix')
    mc.data_type = 'FLOAT'
    mc.inputs['Factor'].default_value = 0.35
    links.new(n_c1.outputs['Fac'], mc.inputs['A'])
    links.new(n_c2.outputs['Fac'], mc.inputs['B'])
    rp = add_ramp(nodes, links, mc.outputs['Result'], [
        (0.22, (0.048, 0.095, 0.088)),
        (0.48, (0.095, 0.215, 0.192)),
        (0.76, (0.165, 0.325, 0.278)),
        (0.92, (0.215, 0.370, 0.315)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.68
    bsdf.inputs['Roughness'].default_value = 0.46
    add_bump(nodes, links, mc.outputs['Result'], bsdf, strength=0.28, dist=0.010)

    # 4. Metals: Aged Brass, Bright Brass, Riveted Bronze Hatch, Forged Cast Iron, Tarnished Silver
    for mname, c0, c1, met, rough, b_str in (
        ("brass_aged",   (0.24, 0.175, 0.068), (0.52, 0.395, 0.165), 0.88, 0.36, 0.24),
        ("brass_bright", (0.34, 0.255, 0.105), (0.66, 0.515, 0.225), 0.90, 0.28, 0.18),
        ("bronze_hatch", (0.115, 0.082, 0.048), (0.265, 0.195, 0.112), 0.82, 0.44, 0.38),
        ("iron_forged",  (0.036, 0.040, 0.046), (0.095, 0.098, 0.108), 0.84, 0.48, 0.34),
        ("silver_aged",  (0.28, 0.295, 0.310), (0.58, 0.595, 0.610), 0.90, 0.30, 0.18),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        nm = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=8.0, rough=0.66, dist=0.14)
        rp = add_ramp(nodes, links, nm.outputs['Fac'], [(0.24, c0), (0.78, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nm.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    # 5. Fabrics, Rope & Velvet (faded coastal canvas, tarred hemp, deep oxblood velvet)
    for fname, c0, c1, rough, sc_v, b_str in (
        ("canvas_navy",     (0.032, 0.056, 0.098), (0.068, 0.108, 0.175), 0.88, 28.0, 0.22),
        ("canvas_cream",    (0.320, 0.290, 0.232), (0.480, 0.442, 0.365), 0.88, 28.0, 0.20),
        ("hemp_rope",       (0.165, 0.128, 0.082), (0.315, 0.252, 0.168), 0.92, 42.0, 0.48),
        ("velvet_burgundy", (0.105, 0.018, 0.024), (0.215, 0.042, 0.052), 0.90, 22.0, 0.24),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        nf = add_noise(nodes, links, tc.outputs['Object'], sc_v, detail=8.0, rough=0.72)
        rp = add_ramp(nodes, links, nf.outputs['Fac'], [(0.22, c0), (0.80, c1)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, nf.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    # 6. Vintage Bottle Glass, Chalkboard Slate & Deep Dark Recess
    for gname, col, met, rough in (
        ("glass_seagreen", (0.065, 0.235, 0.205), 0.08, 0.14),
        ("glass_amber",    (0.330, 0.155, 0.036), 0.08, 0.16),
        ("slate_chalk",    (0.032, 0.036, 0.042), 0.00, 0.88),
        ("void_dark",      (0.012, 0.012, 0.014), 0.00, 0.94),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(gname)
        bsdf.inputs['Base Color'].default_value = (*col, 1.0)
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough

    # 7. Warm Amber Lantern Emitter (strictly on lantern cores + tiny tucked interior bulbs)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (1.0, 0.72, 0.32, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.18
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.66, 0.24, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.2

    return mats


# ---------------------------------------------------------------------------
# 2. Hero Geometry Builder (Beveled, Smooth-Shaded, Single Combined Mesh)
# ---------------------------------------------------------------------------
class HeroBuilder:
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[mk]
        vmap = {}
        for v in b2.verts:
            vmap[v] = self.bm.verts.new(v.co)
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

    def lathe(self, mk, cx, cy, z0, profile, segs=14, smooth=True):
        b2 = bmesh.new()
        rings = []
        for r, dz in profile:
            rings.append([
                b2.verts.new((cx + r * math.cos(2 * math.pi * i / segs),
                              cy + r * math.sin(2 * math.pi * i / segs),
                              z0 + dz))
                for i in range(segs)
            ])
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
        if profile[0][0] > 1e-4:
            b2.faces.new(tuple(reversed(rings[0])))
        if profile[-1][0] > 1e-4:
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.018, segs=6, smooth=True, closed=False):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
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
            rings.append([
                b2.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r)
                for k in range(segs)
            ])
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

    def torus(self, mk, cx, cy, cz, major_r=0.075, minor_r=0.014, major_segs=18, minor_segs=6, rot=(0, 0, 0)):
        em = Euler(rot, 'XYZ').to_matrix()
        pts = [tuple(Vector((cx, cy, cz)) + em @ Vector((math.cos(2 * math.pi * i / major_segs) * major_r,
                                                          math.sin(2 * math.pi * i / major_segs) * major_r, 0.0)))
               for i in range(major_segs)]
        self.tube(mk, pts, radius=minor_r, segs=minor_segs, smooth=True, closed=True)

    # --- Sculpted Signature Components ---
    def sculpted_eye_medallion(self, cx, cy, cz, radius=0.19, rot_z=0.0, with_compass=True, with_ring=True, plate_mat="teak_dark"):
        """Breakout 03: True 3D almond All-Seeing Eye (upper/lower eyelid arcs, recessed socket, iris, pupil) + Masonic compass."""
        c, s = math.cos(rot_z), math.sin(rot_z)
        r_mat = Euler((0, 0, rot_z), 'XYZ').to_matrix()
        def loc(lx, ly, lz):
            return (cx + lx * c - ly * s, cy + lx * s + ly * c, cz + lz)
        if with_ring:
            self.cyl("brass_aged", *loc(0, -0.008, 0), radius, radius, 0.026, segs=24, rot=(math.pi * 0.5, 0, rot_z))
            self.cyl(plate_mat, *loc(0, -0.018, 0), radius * 0.82, radius * 0.82, 0.022, segs=24, rot=(math.pi * 0.5, 0, rot_z))
            ring_pts = [loc(math.cos(2 * math.pi * i / 24) * radius * 0.91, -0.024, math.sin(2 * math.pi * i / 24) * radius * 0.91) for i in range(24)]
            self.tube("brass_bright", ring_pts, radius=radius * 0.06, segs=5, closed=True)
        sc = radius / 0.19
        # Masonic compass & square framing the Eye
        if with_compass:
            self.box("brass_aged", *loc(-0.042 * sc, -0.030, -0.012 * sc), 0.014 * sc, 0.014 * sc, 0.14 * sc, rot=(0,  0.42, rot_z), bevel=0.002)
            self.box("brass_aged", *loc( 0.042 * sc, -0.030, -0.012 * sc), 0.014 * sc, 0.014 * sc, 0.14 * sc, rot=(0, -0.42, rot_z), bevel=0.002)
            self.box("brass_aged", *loc(-0.038 * sc, -0.028, -0.056 * sc), 0.012 * sc, 0.012 * sc, 0.105 * sc, rot=(0, -0.78, rot_z), bevel=0.002)
            self.box("brass_aged", *loc( 0.038 * sc, -0.028, -0.056 * sc), 0.012 * sc, 0.012 * sc, 0.105 * sc, rot=(0,  0.78, rot_z), bevel=0.002)
        # Almond eyelids (sculpted upper & lower tube arcs)
        eyew = 0.082 * sc
        eyeh = 0.042 * sc
        upper = [loc(-eyew + 2 * eyew * i / 10, -0.032,  eyeh * math.sin(math.pi * i / 10)) for i in range(11)]
        lower = [loc(-eyew + 2 * eyew * i / 10, -0.032, -eyeh * math.sin(math.pi * i / 10)) for i in range(11)]
        self.tube("brass_bright", upper, radius=0.009 * sc, segs=5)
        self.tube("brass_bright", lower, radius=0.009 * sc, segs=5)
        # Recessed socket + sculpted eyeball + iris ring + dark pupil
        self.sphere("void_dark",    *loc(0, -0.028, 0), 0.040 * sc, sx=1.65, sy=0.35, sz=0.78, segs=12, rings=6, rot=(0, 0, rot_z))
        self.sphere("brass_aged",   *loc(0, -0.034, 0), 0.030 * sc, sx=1.0,  sy=0.48, sz=0.98, segs=12, rings=6, rot=(0, 0, rot_z))
        iris = [loc(math.cos(2 * math.pi * i / 12) * 0.024 * sc, -0.044, math.sin(2 * math.pi * i / 12) * 0.024 * sc) for i in range(12)]
        self.tube("brass_bright", iris, radius=0.004 * sc, segs=4, closed=True)
        self.sphere("void_dark",    *loc(0, -0.046, 0), 0.015 * sc, sx=1.0,  sy=0.52, sz=1.0, segs=10, rings=5, rot=(0, 0, rot_z))

    def ring_toss_letters_3d(self, cx, cy, cz, height=0.145, depth=0.032):
        """Crisp 3D beveled tarnished-brass block lettering reading 'RING TOSS' facing -Y."""
        t = 0.022
        lw = 0.095
        chars = "RING TOSS"
        advances = {' ': 0.068, 'I': 0.072}
        xs = []
        cur = 0.0
        for ch in chars:
            w = advances.get(ch, 0.132)
            xs.append((ch, cur + w * 0.5))
            cur += w
        ox0 = cx - cur * 0.5
        def bar(x, z, sx, sz, ry=0.0):
            self.box("brass_bright", x, cy, z, sx, depth, sz, rot=(0, ry, 0), bevel=0.003)
        hh = height * 0.42
        for ch, rx in xs:
            ox = ox0 + rx
            if ch == 'R':
                bar(ox - lw * 0.36, cz, t, height)
                bar(ox - lw * 0.04, cz + hh, lw * 0.72, t)
                bar(ox - lw * 0.04, cz + hh * 0.05, lw * 0.72, t)
                bar(ox + lw * 0.32, cz + hh * 0.52, t, height * 0.46)
                bar(ox + lw * 0.14, cz - hh * 0.48, t, height * 0.52, ry=-0.46)
            elif ch == 'I':
                bar(ox, cz, t * 1.05, height)
                bar(ox, cz + hh, lw * 0.58, t * 0.85)
                bar(ox, cz - hh, lw * 0.58, t * 0.85)
            elif ch == 'N':
                bar(ox - lw * 0.36, cz, t, height)
                bar(ox + lw * 0.36, cz, t, height)
                bar(ox, cz, t * 0.92, height * 1.08, ry=-0.50)
            elif ch == 'G':
                bar(ox - lw * 0.36, cz, t, height * 0.94)
                bar(ox, cz + hh, lw * 0.86, t)
                bar(ox, cz - hh, lw * 0.86, t)
                bar(ox + lw * 0.36, cz - hh * 0.45, t, height * 0.48)
                bar(ox + lw * 0.18, cz, lw * 0.44, t)
            elif ch == 'T':
                bar(ox, cz, t * 1.05, height)
                bar(ox, cz + hh, lw * 0.96, t)
            elif ch == 'O':
                bar(ox - lw * 0.36, cz, t, height * 0.90)
                bar(ox + lw * 0.36, cz, t, height * 0.90)
                bar(ox, cz + hh, lw * 0.82, t)
                bar(ox, cz - hh, lw * 0.82, t)
            elif ch == 'S':
                bar(ox, cz + hh, lw * 0.88, t)
                bar(ox, cz, lw * 0.82, t)
                bar(ox, cz - hh, lw * 0.88, t)
                bar(ox - lw * 0.35, cz + hh * 0.50, t, height * 0.44)
                bar(ox + lw * 0.35, cz - hh * 0.50, t, height * 0.44)

    def hanging_lantern(self, bx, by, bz, arm_dx=0.0, arm_dy=-0.16):
        """Twin wrought-iron bracket nautical lanterns with brass cage & warm amber emitter."""
        arm_pts = [(bx, by, bz + 0.14), (bx + arm_dx * 0.65, by + arm_dy * 0.65, bz + 0.16), (bx + arm_dx, by + arm_dy, bz + 0.10)]
        self.tube("iron_forged", arm_pts, radius=0.015, segs=6)
        self.box("iron_forged", bx, by, bz + 0.10, 0.06, 0.06, 0.14, bevel=0.005)
        lx, ly, lz = bx + arm_dx, by + arm_dy, bz - 0.04
        self.cyl("iron_forged", lx, ly, lz + 0.11, 0.010, 0.010, 0.08, segs=6)
        self.lathe("brass_aged", lx, ly, lz + 0.05, [(0.088, 0.0), (0.072, 0.028), (0.030, 0.055), (0.016, 0.070)], segs=8)
        self.lathe("brass_aged", lx, ly, lz - 0.11, [(0.042, 0.0), (0.068, 0.020), (0.078, 0.030)], segs=8)
        self.cyl("lantern_glow", lx, ly, lz - 0.015, 0.052, 0.058, 0.125, segs=8)
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            self.cyl("iron_forged", lx + math.cos(a) * 0.064, ly + math.sin(a) * 0.064, lz - 0.015, 0.008, 0.008, 0.145, segs=5)

    def bollard(self, cx, cy, z_base, height=0.42):
        prof = [
            (0.088, 0.0), (0.086, 0.04), (0.062, 0.065), (0.048, 0.10),
            (0.044, height - 0.13), (0.058, height - 0.10), (0.042, height - 0.07),
            (0.056, height - 0.04), (0.042, height - 0.01), (0.018, height),
        ]
        self.lathe("iron_forged", cx, cy, z_base, prof, segs=14, smooth=True)
        # Tiny tarnished-brass collar ring for coastal polish
        self.torus("brass_aged", cx, cy, z_base + height - 0.10, major_r=0.056, minor_r=0.007, major_segs=14, minor_segs=5)

    def bottle(self, mk, cx, cy, z_base, scale=1.0):
        s = scale
        prof = [
            (0.038 * s, 0.0), (0.042 * s, 0.03 * s), (0.041 * s, 0.11 * s),
            (0.034 * s, 0.14 * s), (0.016 * s, 0.175 * s), (0.014 * s, 0.225 * s),
            (0.019 * s, 0.235 * s), (0.013 * s, 0.245 * s),
        ]
        self.lathe(mk, cx, cy, z_base, prof, segs=12, smooth=True)

    def wooden_peg(self, mk, cx, cy, z_base, scale=1.0):
        s = scale
        prof = [
            (0.034 * s, 0.0), (0.030 * s, 0.04 * s), (0.022 * s, 0.12 * s),
            (0.018 * s, 0.18 * s), (0.025 * s, 0.205 * s), (0.014 * s, 0.225 * s),
        ]
        self.lathe(mk, cx, cy, z_base, prof, segs=10, smooth=True)

    def mini_owl(self, cx, cy, z_base, scale=1.0, yaw=0.0):
        s = scale
        r_mat = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def loc(lx, ly, lz):
            p = Vector((cx, cy, z_base)) + r_mat @ Vector((lx * s, ly * s, lz * s))
            return (p.x, p.y, p.z)
        self.cyl("brass_aged", *loc(0, 0, 0.016), 0.048 * s, 0.042 * s, 0.032 * s, segs=10)
        self.sphere("brass_aged", *loc(0, 0, 0.072), 0.042 * s, sx=0.92, sy=0.84, sz=1.22, segs=10, rings=7, rot=(0, 0, yaw))
        self.sphere("brass_bright", *loc(0, 0, 0.132), 0.031 * s, sx=1.05, sy=0.92, sz=0.88, segs=10, rings=7, rot=(0, 0, yaw))
        for sgn in (-1.0, 1.0):
            self.cyl("brass_aged", *loc(sgn * 0.022, 0.0, 0.158), 0.011 * s, 0.003 * s, 0.026 * s, segs=6, rot=(0, sgn * 0.35, yaw))
            self.sphere("void_dark", *loc(sgn * 0.012, -0.026, 0.136), 0.006 * s, segs=6, rings=4)
        self.cyl("brass_bright", *loc(0, -0.034, 0.126), 0.007 * s, 0.002 * s, 0.018 * s, segs=5, rot=(math.pi * 0.62, 0, yaw))

    def kraken_bottle_stand(self, cx, cy, z_base, scale=1.0):
        """Breakout 02: Verdigris-bronze kraken tentacles curling around a tall sea-green bottle."""
        s = scale
        self.lathe("bronze_hatch", cx, cy, z_base, [(0.088 * s, 0.0), (0.078 * s, 0.025 * s), (0.056 * s, 0.045 * s)], segs=14)
        self.bottle("glass_seagreen", cx, cy, z_base + 0.025 * s, scale=1.18 * s)
        for k in range(4):
            ang0 = k * math.pi * 0.5 + 0.35
            pts = []
            for j in range(10):
                t = j / 9.0
                ang = ang0 + t * 1.15
                rad = (0.068 - 0.024 * t + 0.016 * math.sin(t * math.pi)) * s
                zz = z_base + (0.030 + t * 0.220) * s
                pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, zz))
            self.tube("verdigris_copper", pts, radius=lambda t: (0.015 * (1.0 - 0.68 * t)) * s, segs=6)

    def awning_stripe_panel(self, x0, x1, y_top, y_bot, z_top, z_bot, mk, thick=0.020):
        """Explicit lofted curved awning stripe + semicircular scalloped valance flap (zero Euler tilt bugs!)."""
        b2 = bmesh.new()
        n_s = 6
        rows_top, rows_bot = [], []
        for i in range(n_s + 1):
            t = i / n_s
            yy = y_top + (y_bot - y_top) * t
            # Gentle concave coastal bell curve
            zz = z_top + (z_bot - z_top) * t - 0.048 * math.sin(math.pi * t)
            rows_top.append((b2.verts.new((x0, yy, zz + thick * 0.5)), b2.verts.new((x1, yy, zz + thick * 0.5))))
            rows_bot.append((b2.verts.new((x0, yy, zz - thick * 0.5)), b2.verts.new((x1, yy, zz - thick * 0.5))))
        for i in range(n_s):
            t00, t01 = rows_top[i]
            t10, t11 = rows_top[i + 1]
            b00, b01 = rows_bot[i]
            b10, b11 = rows_bot[i + 1]
            b2.faces.new((t00, t01, t11, t10))
            b2.faces.new((b00, b10, b11, b01))
            b2.faces.new((t00, t10, b10, b00))
            b2.faces.new((t01, b01, b11, t11))
        b2.faces.new((rows_top[0][0], rows_bot[0][0], rows_bot[0][1], rows_top[0][1]))
        b2.faces.new((rows_top[-1][0], rows_top[-1][1], rows_bot[-1][1], rows_bot[-1][0]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)

        # Semicircular scalloped vertical valance flap hanging at y_bot
        bv = bmesh.new()
        xm = 0.5 * (x0 + x1)
        hw = 0.5 * (x1 - x0)
        v_top_f = [bv.verts.new((xm - hw + (2 * hw) * i / 8, y_bot - thick * 0.5, z_bot + 0.008)) for i in range(9)]
        v_bot_f = [bv.verts.new((xm - hw + (2 * hw) * i / 8, y_bot - thick * 0.5, z_bot - 0.045 - 0.072 * math.sin(math.pi * i / 8))) for i in range(9)]
        v_top_b = [bv.verts.new((v.co.x, y_bot + thick * 0.5, v.co.z)) for v in v_top_f]
        v_bot_b = [bv.verts.new((v.co.x, y_bot + thick * 0.5, v.co.z)) for v in v_bot_f]
        for i in range(8):
            bv.faces.new((v_top_f[i], v_top_f[i + 1], v_bot_f[i + 1], v_bot_f[i]))
            bv.faces.new((v_top_b[i], v_bot_b[i], v_bot_b[i + 1], v_top_b[i + 1]))
            bv.faces.new((v_top_f[i], v_top_b[i], v_top_b[i + 1], v_top_f[i + 1]))
            bv.faces.new((v_bot_f[i], v_bot_f[i + 1], v_bot_b[i + 1], v_bot_b[i]))
        bv.faces.new((v_top_f[0], v_bot_f[0], v_bot_b[0], v_top_b[0]))
        bv.faces.new((v_top_f[-1], v_top_b[-1], v_bot_b[-1], v_bot_f[-1]))
        bmesh.ops.recalc_face_normals(bv, faces=bv.faces[:])
        self._add(bv, mk, smooth=True)

    def bellcast_roof_point(self, cx, cy, z0, z1, hx0, hy0, hx1, hy1, t):
        """Shared parametric bellcast curve so roof loft and standing-seam ribs align 100%."""
        # Bellcast profile: flares outward gently near eaves (concave curve -> steep upper ridge)
        f = 1.0 - math.pow(1.0 - t, 1.55)
        hx = hx0 + (hx1 - hx0) * f
        hy = hy0 + (hy1 - hy0) * f
        zz = z0 + (z1 - z0) * (t * 0.90 + 0.10 * math.sin(math.pi * 0.5 * t))
        return hx, hy, zz

    def bellcast_hip_roof(self, mk, cx, cy, z0, z1, hx0, hy0, hx1, hy1, steps=10):
        b2 = bmesh.new()
        rings = []
        for i in range(steps + 1):
            t = i / steps
            hx, hy, zz = self.bellcast_roof_point(cx, cy, z0, z1, hx0, hy0, hx1, hy1, t)
            # Slightly rounded hipped edges (8 points around perimeter for softer shoulder)
            r_pts = [
                (cx - hx, cy - hy, zz),
                (cx,      cy - hy, zz),
                (cx + hx, cy - hy, zz),
                (cx + hx, cy,      zz),
                (cx + hx, cy + hy, zz),
                (cx,      cy + hy, zz),
                (cx - hx, cy + hy, zz),
                (cx - hx, cy,      zz),
            ]
            rings.append([b2.verts.new(p) for p in r_pts])
        for i in range(steps):
            for k in range(8):
                nk = (k + 1) % 8
                b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        b2.faces.new(tuple(reversed(rings[0])))
        b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=True)


# ---------------------------------------------------------------------------
# 3. Assemble 'Кольцеброс' (ringToss, 2x2) 1:1 from ring-toss-spec.png
# ---------------------------------------------------------------------------
def build_ring_toss_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1926)

    # =========================================================================
    # A. WEATHERED GRANITE QUAY PLINTH (2x2: X, Y in [-1.96, +1.96], Z=0..0.36)
    # =========================================================================
    hb.box("granite_moss",   0.0, 0.0, 0.045, 3.92, 3.92, 0.09, bevel=0.012)
    hb.box("granite_plinth", 0.0, 0.0, 0.205, 3.82, 3.82, 0.27, bevel=0.010)

    # Staggered beveled ashlar wall courses around all 4 sides
    for course, (zc, h_c, off) in enumerate(((0.135, 0.115, 0.0), (0.255, 0.115, 0.22))):
        n_b = 8
        step = 3.84 / n_b
        for i in range(n_b):
            p = -1.92 + (i + 0.5) * step + (off if i < n_b - 1 else 0.0) * 0.25
            p = max(-1.72, min(1.72, p))
            bl = step - 0.025
            mk = "granite_carved" if (i + course) % 2 == 0 else "granite_plinth"
            hb.box(mk, p, -1.915, zc, bl, 0.08, h_c, bevel=0.009)
            hb.box(mk, p,  1.915, zc, bl, 0.08, h_c, bevel=0.009)
            hb.box(mk, -1.915, p, zc, 0.08, bl, h_c, bevel=0.009)
            hb.box(mk,  1.915, p, zc, 0.08, bl, h_c, bevel=0.009)

    # Overhanging beveled perimeter coping stones
    for i in range(8):
        p = -1.68 + i * 0.48
        mk = "granite_carved" if i % 2 == 0 else "granite_plinth"
        hb.box(mk, p, -1.86, 0.34, 0.455, 0.22, 0.068, bevel=0.010)
        hb.box(mk, p,  1.86, 0.34, 0.455, 0.22, 0.068, bevel=0.010)
        if abs(p) < 1.56:
            hb.box(mk, -1.86, p, 0.34, 0.22, 0.455, 0.068, bevel=0.010)
            hb.box(mk,  1.86, p, 0.34, 0.22, 0.455, 0.068, bevel=0.010)

    # 8x8 beveled flagstone terrace grid (Z_top = 0.365)
    for ix in range(8):
        for iy in range(8):
            fx = -1.52 + ix * 0.434 + rng.uniform(-0.006, 0.006)
            fy = -1.52 + iy * 0.434 + rng.uniform(-0.006, 0.006)
            # Leave recessed pocket for Breakout 03 riveted bronze hatch on left apron
            if -1.78 < fx < -1.35 and -0.60 < fy < 0.08:
                continue
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.348, 0.410, 0.410, 0.036, bevel=0.008)

    # Queue bollards & sagging catenary hemp ropes along front apron
    front_bollards = [(-1.62, -1.72), (-0.56, -1.72), (0.56, -1.72), (1.62, -1.72)]
    for bx, by in front_bollards:
        hb.bollard(bx, by, 0.365, height=0.42)
    hb.bollard(-1.72, -1.16, 0.365, height=0.38)
    rope_spans = [
        ((-1.72, -1.16, 0.66), (-1.62, -1.72, 0.68)),
        ((-1.62, -1.72, 0.68), (-0.56, -1.72, 0.68)),
        ((-0.56, -1.72, 0.68), ( 0.56, -1.72, 0.68)),
        (( 0.56, -1.72, 0.68), ( 1.62, -1.72, 0.68)),
    ]
    for p0, p1 in rope_spans:
        v0, v1 = Vector(p0), Vector(p1)
        pts = [v0.lerp(v1, k / 10.0) - Vector((0, 0, 0.11 * math.sin(math.pi * k / 10.0))) for k in range(11)]
        hb.tube("hemp_rope", pts, radius=0.022, segs=6)

    # Breakout 03: Riveted Antique Bronze Side Inspection Hatch (left granite deck)
    hx_h, hy_h, hz_h = -1.58, -0.26, 0.362
    hb.box("granite_carved", hx_h, hy_h, hz_h - 0.004, 0.54, 0.70, 0.036, bevel=0.008)
    hb.box("bronze_hatch",   hx_h, hy_h, hz_h + 0.016, 0.44, 0.60, 0.024, bevel=0.006)
    hb.box("iron_forged",    hx_h, hy_h, hz_h + 0.026, 0.36, 0.50, 0.010, bevel=0.003)
    hb.box("bronze_hatch",   hx_h, hy_h, hz_h + 0.030, 0.33, 0.47, 0.010, bevel=0.003)
    # 12 raised perimeter rivets
    for rx_r in (-0.19, 0.19):
        for ry_r in (-0.25, -0.08, 0.08, 0.25):
            hb.sphere("iron_forged", hx_h + rx_r, hy_h + ry_r, hz_h + 0.032, 0.011, sz=0.65, segs=6, rings=4)
    for rx_r in (-0.07, 0.07):
        for ry_r in (-0.25, 0.25):
            hb.sphere("iron_forged", hx_h + rx_r, hy_h + ry_r, hz_h + 0.032, 0.011, sz=0.65, segs=6, rings=4)
    # Twin hinges on inner edge + padlock hasp on outer edge
    for ry_h in (-0.17, 0.17):
        hb.cyl("iron_forged", hx_h + 0.22, hy_h + ry_h, hz_h + 0.026, 0.016, 0.016, 0.09, segs=8, rot=(math.pi * 0.5, 0, 0))
    hb.box("iron_forged", hx_h - 0.19, hy_h, hz_h + 0.034, 0.07, 0.05, 0.018, bevel=0.003)
    hb.box("brass_aged",  hx_h - 0.21, hy_h, hz_h + 0.044, 0.045, 0.042, 0.024, bevel=0.004)
    # Embossed circular occult seal on hatch face
    seal_ring = [(hx_h + math.cos(2 * math.pi * i / 18) * 0.11, hy_h + math.sin(2 * math.pi * i / 18) * 0.11, hz_h + 0.037) for i in range(18)]
    hb.tube("brass_aged", seal_ring, radius=0.008, segs=5, closed=True)
    hb.sphere("brass_aged", hx_h, hy_h, hz_h + 0.038, 0.034, sx=1.25, sy=0.72, sz=0.35, segs=10, rings=5)
    hb.sphere("void_dark",  hx_h, hy_h, hz_h + 0.046, 0.014, sx=1.0, sy=0.85, sz=0.40, segs=8, rings=4)

    # =========================================================================
    # B. DARK VARNISHED-TEAK PAVILION FRAME, COUNTER & OPEN SIDE ALCOVES
    # =========================================================================
    # Interior raised dark timber floor
    # Interior raised dark timber floor + front header beam under awning
    hb.box("teak_dark",  0.0,  0.24, 0.39, 2.62, 1.98, 0.06, bevel=0.008)
    hb.box("teak_dark",  0.0, -0.90, 2.15, 2.74, 0.22, 0.06, bevel=0.006)

    # 4 Stout Chamfered Corner Posts + Stone Bases + Brass Brackets + Capitals
    for px_c in (-1.28, 1.28):
        for py_c in (-0.72, 1.20):
            hb.box("granite_carved", px_c, py_c, 0.44, 0.22, 0.22, 0.16, bevel=0.010)
            hb.box("varnished_teak", px_c, py_c, 1.32, 0.16, 0.16, 1.72, bevel=0.010)
            hb.box("brass_aged",     px_c, py_c, 0.56, 0.185, 0.185, 0.045, bevel=0.005)
            hb.box("brass_aged",     px_c, py_c, 2.12, 0.195, 0.195, 0.055, bevel=0.006)
            hb.box("varnished_teak", px_c, py_c, 2.18, 0.23, 0.23, 0.08, bevel=0.008)

    # Intermediate side pilasters dividing open front alcove from closed rear panel
    for sx_p in (-1.28, 1.28):
        hb.box("varnished_teak", sx_p, 0.24, 1.32, 0.14, 0.14, 1.76, bevel=0.009)
        hb.box("brass_aged",     sx_p, 0.24, 2.12, 0.165, 0.165, 0.045, bevel=0.005)

    # Curved teak corner arch corbels across wide front opening & open side alcoves
    for sgn in (-1.0, 1.0):
        c_pts = [(sgn * (1.22 - 0.34 * t), -0.72, 1.80 + 0.34 * math.sin(math.pi * 0.5 * t)) for t in [i / 8.0 for i in range(9)]]
        hb.tube("varnished_teak", c_pts, radius=0.036, segs=6)
        # Side open alcove arch corbels (Y in [-0.66..+0.18])
        for sy_d in (-1.0, 1.0):
            y_anc = -0.66 if sy_d < 0 else 0.18
            s_pts = [(sgn * 1.28, y_anc - sy_d * 0.26 * t, 1.82 + 0.28 * math.sin(math.pi * 0.5 * t)) for t in [i / 7.0 for i in range(8)]]
            hb.tube("varnished_teak", s_pts, radius=0.030, segs=6)

    # Closed Back Wall (Y = +1.20) + Rear Side Walls (Y in [+0.24, +1.20])
    hb.box("teak_dark", 0.0, 1.20, 1.28, 2.52, 0.09, 1.82, bevel=0.008)
    for rx_p in (-0.82, 0.0, 0.82):
        hb.box("varnished_teak", rx_p, 1.15, 1.28, 0.09, 0.04, 1.78, bevel=0.005)
    hb.box("varnished_teak", 0.0, 1.15, 1.08, 2.46, 0.04, 0.07, bevel=0.005)
    for sx_w in (-1.28, 1.28):
        hb.box("teak_dark",      sx_w, 0.72, 1.28, 0.09, 0.96, 1.82, bevel=0.008)
        hb.box("varnished_teak", sx_w - (0.045 if sx_w > 0 else -0.045), 0.72, 1.32, 0.04, 0.72, 0.62, bevel=0.006)
        hb.box("varnished_teak", sx_w + (0.045 if sx_w > 0 else -0.045), 0.72, 0.76, 0.035, 0.68, 0.44, bevel=0.006)
        hb.box("varnished_teak", sx_w + (0.045 if sx_w > 0 else -0.045), 0.72, 1.56, 0.035, 0.68, 0.68, bevel=0.006)
        # Front half lower turned teak balustrade (matching Breakout 03!)
        hb.box("varnished_teak", sx_w, -0.24, 0.44, 0.12, 0.92, 0.10, bevel=0.008)
        hb.box("varnished_teak", sx_w, -0.24, 1.12, 0.16, 0.96, 0.08, bevel=0.008)
        b_prof = [(0.032, 0.0), (0.022, 0.10), (0.038, 0.28), (0.020, 0.46), (0.032, 0.58)]
        for bi in range(6):
            by_b = -0.60 + bi * 0.144
            hb.lathe("varnished_teak", sx_w, by_b, 0.49, b_prof, segs=10, smooth=True)

    # Front Throwing Counter (Y = -0.74, Z = 0.36..1.23)
    hb.box("teak_dark",      0.0, -0.72, 0.78, 2.48, 0.16, 0.80, bevel=0.008)
    hb.box("varnished_teak", 0.0, -0.74, 0.43, 2.52, 0.22, 0.10, bevel=0.008)
    hb.box("varnished_teak", 0.0, -0.74, 1.10, 2.52, 0.22, 0.08, bevel=0.008)
    # 3 recessed wainscoting panels + brass corner studs
    for px_w, pw in ((-0.78, 0.68), (0.0, 0.66), (0.78, 0.68)):
        hb.box("varnished_teak", px_w, -0.79, 0.77, pw, 0.04, 0.50, bevel=0.006)
        hb.box("teak_dark",      px_w, -0.802, 0.77, pw - 0.10, 0.028, 0.38, bevel=0.004)
        for sx_s in (-1.0, 1.0):
            for sz_s in (-1.0, 1.0):
                hb.sphere("brass_aged", px_w + sx_s * (pw * 0.5 - 0.035), -0.812, 0.77 + sz_s * 0.215, 0.012, segs=6, rings=4)
    # Breakout 03: Central Tarnished-Brass Occult Medallion under Counter!
    hb.sculpted_eye_medallion(0.0, -0.808, 0.77, radius=0.185, rot_z=0.0, with_compass=True, with_ring=True, plate_mat="teak_dark")

    # Overhanging polished teak counter top + brass foot rail
    hb.box("varnished_teak", 0.0, -0.66, 1.19, 2.70, 0.42, 0.075, bevel=0.012)
    hb.box("brass_aged",     0.0, -0.865, 1.19, 2.66, 0.022, 0.032, bevel=0.004)
    hb.tube("brass_aged", [(-1.12, -0.92, 0.48), (1.12, -0.92, 0.48)], radius=0.018, segs=8)
    for bx_f in (-0.98, -0.34, 0.34, 0.98):
        hb.tube("brass_aged", [(bx_f, -0.92, 0.48), (bx_f, -0.80, 0.48), (bx_f, -0.80, 0.42)], radius=0.012, segs=5)

    # Counter Props (Breakout 01 & 02)
    # Left: 2 stacks of hemp throwing rings + 2 lying flat
    for stack_i, (rx_s, ry_s, count) in enumerate(((-0.92, -0.68, 5), (-0.68, -0.62, 3))):
        for k in range(count):
            hb.torus("hemp_rope", rx_s + rng.uniform(-0.008, 0.008), ry_s + rng.uniform(-0.008, 0.008),
                     1.242 + k * 0.025, major_r=0.074, minor_r=0.014, major_segs=18, minor_segs=6)
            hb.cyl("brass_aged", rx_s + 0.074, ry_s, 1.242 + k * 0.025, 0.016, 0.016, 0.024, segs=6, rot=(math.pi * 0.5, 0, 0))
    hb.torus("hemp_rope", -0.46, -0.68, 1.242, major_r=0.074, minor_r=0.014, major_segs=18, minor_segs=6)
    hb.torus("hemp_rope", -0.30, -0.64, 1.268, major_r=0.074, minor_r=0.014, major_segs=18, minor_segs=6, rot=(0.24, 0.14, 0.3))
    # Center-right: Turned brass call bell
    bell_prof = [(0.068, 0.0), (0.066, 0.014), (0.056, 0.020), (0.052, 0.052), (0.028, 0.076), (0.012, 0.088), (0.016, 0.098)]
    hb.lathe("brass_bright", 0.44, -0.72, 1.228, bell_prof, segs=14, smooth=True)
    # Right: Small slate chalkboard signboard on teak A-frame easel ('RING TOSS · $6')
    ex, ey, ez = 0.94, -0.65, 1.228
    hb.box("varnished_teak", ex, ey, ez + 0.175, 0.28, 0.028, 0.34, rot=(-0.22, 0, -0.18), bevel=0.004)
    hb.box("slate_chalk",    ex - 0.006, ey - 0.016, ez + 0.178, 0.22, 0.012, 0.26, rot=(-0.22, 0, -0.18), bevel=0.002)
    hb.box("varnished_teak", ex + 0.014, ey + 0.085, ez + 0.14, 0.16, 0.022, 0.28, rot=(0.28, 0, -0.18), bevel=0.004)
    for row_z, rw in ((0.24, 0.14), (0.19, 0.11), (0.12, 0.08)):
        hb.box("canvas_cream", ex - 0.014, ey - 0.026, ez + row_z, rw, 0.008, 0.018, rot=(-0.22, 0, -0.18), bevel=0.001)

    # Twin Hanging Brass Nautical Lanterns flanking front corners!
    hb.hanging_lantern(-1.32, -0.78, 1.78, arm_dx=-0.06, arm_dy=-0.16)
    hb.hanging_lantern( 1.32, -0.78, 1.78, arm_dx= 0.06, arm_dy=-0.16)

    # =========================================================================
    # C. BREAKOUT 01: SCALLOPED 13-STRIPE AWNING & CARVED 'RING TOSS' SIGN
    # =========================================================================
    n_stripes = 13
    aw_x0, aw_x1 = -1.36, 1.36
    aw_dx = (aw_x1 - aw_x0) / n_stripes
    for i in range(n_stripes):
        sx0 = aw_x0 + i * aw_dx
        sx1 = sx0 + aw_dx - 0.002
        mk = "canvas_navy" if i % 2 == 0 else "canvas_cream"
        hb.awning_stripe_panel(sx0, sx1, -0.76, -1.38, 2.16, 1.86, mk, thick=0.022)
    # Slender forged-iron diagonal support struts under awning
    for sgn in (-1.0, 1.0):
        hb.tube("iron_forged", [(sgn * 1.24, -0.76, 1.62), (sgn * 1.24, -1.32, 1.86)], radius=0.014, segs=6)
        # Side canvas gusset triangles
        bg = bmesh.new()
        xs = sgn * 1.355
        v0 = bg.verts.new((xs, -0.76, 2.16))
        v1 = bg.verts.new((xs, -1.36, 1.86))
        v2 = bg.verts.new((xs, -0.76, 1.86))
        bg.faces.new((v0, v1, v2) if sgn > 0 else (v0, v2, v1))
        hb._add(bg, "canvas_navy", smooth=False)

    # Carved Teak & Brass 'RING TOSS' Arch Sign mounted CLEANLY in front of front eaves/cornice!
    hb.box("teak_dark",  0.0, -1.035, 2.38, 1.80, 0.12, 0.36, bevel=0.012)
    hb.box("brass_aged", 0.0, -1.050, 2.38, 1.86, 0.082, 0.40, bevel=0.010)
    hb.box("teak_dark",  0.0, -1.064, 2.38, 1.74, 0.072, 0.30, bevel=0.008)
    # Raised central arched crest CLEAR ABOVE letters (bottom of inner disc at Z=2.50 > letter top 2.45!)
    hb.cyl("brass_aged", 0.0, -1.055, 2.66, 0.21, 0.21, 0.085, segs=22, rot=(math.pi * 0.5, 0, 0))
    hb.cyl("teak_dark",  0.0, -1.068, 2.66, 0.175, 0.175, 0.080, segs=22, rot=(math.pi * 0.5, 0, 0))
    hb.sculpted_eye_medallion(0.0, -1.090, 2.67, radius=0.108, rot_z=0.0, with_compass=True, with_ring=False, plate_mat="teak_dark")
    # Crisp 3D brass 'RING TOSS' stroke lettering (100% clear of roof AND crest!)
    hb.ring_toss_letters_3d(0.0, -1.108, 2.375, height=0.148, depth=0.036)
    # Solid teak mounting gussets tying sign cleanly back to roof eaves
    for sgn in (-1.0, 1.0):
        hb.box("teak_dark", sgn * 0.72, -0.92, 2.34, 0.12, 0.24, 0.22, bevel=0.006)
        sc_pts = [(sgn * (0.22 + 0.58 * k / 8.0), -1.080, 2.58 - 0.025 * k / 8.0 + 0.028 * math.sin(math.pi * k / 4.0)) for k in range(9)]
        hb.tube("brass_aged", sc_pts, radius=0.014, segs=5)

    # =========================================================================
    # D. BREAKOUT 01 & 02: BURGUNDY TARGET STAGE & CURIO PRIZE SHELVES
    # =========================================================================
    # 3-tier burgundy-velvet draped target stage (X in [-0.84, +0.84], Y in [-0.30, +0.46])
    for tier, (yc, z_top) in enumerate(((-0.20, 1.16), (0.06, 1.32), (0.32, 1.48))):
        h_step = z_top - 0.42
        hb.box("teak_dark",       0.0, yc, 0.42 + h_step * 0.5, 1.66, 0.26, h_step, bevel=0.008)
        hb.box("velvet_burgundy", 0.0, yc, z_top - 0.015, 1.70, 0.29, 0.042, bevel=0.008)
        hb.box("velvet_burgundy", 0.0, yc - 0.142, z_top - 0.095, 1.70, 0.024, 0.17, bevel=0.005)
        # Gold trim tassel cord along draped velvet front lip
        hb.tube("brass_aged", [(-0.84, yc - 0.156, z_top - 0.175), (0.84, yc - 0.156, z_top - 0.175)], radius=0.009, segs=5)

    # 18 Sculpted bottles & turned pegs across the 3 velvet tiers + tossed rings
    bottle_coords = [
        # Tier 1 (Z = 1.16)
        (-0.68, -0.20, 1.16, "glass_seagreen", True),
        (-0.46, -0.22, 1.16, "glass_amber",    True),
        (-0.22, -0.19, 1.16, "brass_aged",     False),
        ( 0.02, -0.21, 1.16, "glass_seagreen", True),
        ( 0.26, -0.20, 1.16, "glass_amber",    True),
        # Tier 2 (Z = 1.32)
        (-0.62,  0.06, 1.32, "glass_amber",    True),
        (-0.36,  0.05, 1.32, "glass_seagreen", True),
        (-0.12,  0.07, 1.32, "varnished_teak", False),
        ( 0.14,  0.06, 1.32, "glass_seagreen", True),
        ( 0.38,  0.05, 1.32, "glass_amber",    True),
        ( 0.62,  0.06, 1.32, "brass_aged",     False),
        # Tier 3 (Z = 1.48)
        (-0.66,  0.32, 1.48, "glass_seagreen", True),
        (-0.40,  0.31, 1.48, "glass_amber",    True),
        (-0.14,  0.33, 1.48, "glass_seagreen", True),
        ( 0.12,  0.32, 1.48, "brass_aged",     False),
        ( 0.38,  0.31, 1.48, "glass_seagreen", True),
        ( 0.64,  0.33, 1.48, "glass_amber",    True),
    ]
    for bx, by, bz, mk, is_bot in bottle_coords:
        sc = rng.uniform(0.92, 1.10)
        if is_bot:
            hb.bottle(mk, bx, by, bz, scale=sc)
        else:
            hb.wooden_peg(mk, bx, by, bz, scale=sc)
    # Hero verdigris-bronze kraken-tentacle bottle stand on front-right of tier 1!
    hb.kraken_bottle_stand(0.58, -0.22, 1.16, scale=1.08)
    # 6 tossed hemp rings caught around bottle necks / lying on velvet
    for rx, ry, rz, rt in (
        (-0.46, -0.22, 1.29, (0.14, -0.10, 0.2)),
        ( 0.02, -0.21, 1.31, (-0.12, 0.14, 0.0)),
        (-0.36,  0.05, 1.46, (0.10, 0.16, 0.4)),
        ( 0.38,  0.05, 1.45, (-0.14, -0.10, 0.1)),
        (-0.14,  0.33, 1.62, (0.08, 0.12, 0.0)),
        (-0.28, -0.24, 1.175, (0.0, 0.0, 0.0)),
    ):
        hb.torus("hemp_rope", rx, ry, rz, major_r=0.068, minor_r=0.012, major_segs=16, minor_segs=5, rot=rt)

    # Interior Curio Prize Shelves (back wall Y=+1.00 + left/right side return racks)
    for sz in (1.28, 1.58, 1.88):
        hb.box("varnished_teak", 0.0, 1.00, sz, 2.38, 0.28, 0.042, bevel=0.006)
        hb.box("brass_aged",     0.0, 0.86, sz, 2.36, 0.016, 0.022, bevel=0.003)
    for dx_s in (-0.62, 0.0, 0.62):
        hb.box("teak_dark", dx_s, 1.00, 1.58, 0.042, 0.26, 0.64, bevel=0.004)
    # Left & right side return racks (visible cleanly through open side alcoves!)
    for sgn in (-1.0, 1.0):
        for sz in (1.30, 1.60):
            hb.box("varnished_teak", sgn * 1.10, 0.72, sz, 0.24, 0.86, 0.038, bevel=0.005)
    # Curio keepsakes populating back shelves
    # 3 miniature brass owls
    hb.mini_owl(-0.92, 0.98, 1.30, scale=1.05, yaw=0.25)
    hb.mini_owl( 0.28, 0.98, 1.60, scale=1.10, yaw=-0.18)
    hb.mini_owl( 0.90, 0.98, 1.90, scale=0.95, yaw=-0.32)
    # 3 sea-green glass fishing floats in hemp cradles
    for fx, fy, fz in ((-0.32, 0.98, 1.67), (0.90, 0.98, 1.37), (-0.90, 0.98, 1.97)):
        hb.torus("hemp_rope", fx, fy, fz - 0.06, major_r=0.052, minor_r=0.011, major_segs=14, minor_segs=5)
        hb.sphere("glass_seagreen", fx, fy, fz, 0.072, segs=12, rings=8)
    # 2 horizontal bottled miniature ships on teak cradles
    for sx_b, sz_b in ((-0.28, 1.36), (0.34, 1.96)):
        hb.box("teak_dark", sx_b, 0.98, sz_b - 0.048, 0.16, 0.08, 0.025, bevel=0.003)
        hb.cyl("glass_seagreen", sx_b, 0.98, sz_b, 0.052, 0.052, 0.22, segs=12, rot=(0, math.pi * 0.5, 0))
        hb.cyl("glass_seagreen", sx_b + 0.13, 0.98, sz_b, 0.020, 0.052, 0.05, segs=10, rot=(0, math.pi * 0.5, 0))
        hb.box("varnished_teak", sx_b - 0.01, 0.98, sz_b - 0.015, 0.11, 0.024, 0.022, bevel=0.002)
        hb.cyl("canvas_cream",   sx_b - 0.01, 0.98, sz_b + 0.015, 0.006, 0.006, 0.048, segs=6)
    # 4 lathe-turned silver/brass goblets
    gob_prof = [(0.036, 0.0), (0.012, 0.025), (0.010, 0.075), (0.042, 0.115), (0.046, 0.155), (0.038, 0.155)]
    for gx, gy, gz, gmk in ((0.30, 0.98, 1.30, "silver_aged"), (0.44, 0.98, 1.30, "brass_bright"),
                            (-0.88, 0.98, 1.60, "silver_aged"), (0.94, 0.98, 1.60, "brass_aged")):
        hb.lathe(gmk, gx, gy, gz, gob_prof, segs=12, smooth=True)
    # 3 dark-teak waxed keepsake boxes + burgundy wax seals
    for bx_k, bz_k in ((-0.32, 1.90), (0.62, 1.60), (-1.08, 1.32)):
        hb.box("varnished_teak", bx_k, 0.96 if abs(bx_k) < 1.0 else 0.72, bz_k + 0.045, 0.16, 0.12, 0.09, bevel=0.006)
        hb.cyl("velvet_burgundy", bx_k, (0.90 if abs(bx_k) < 1.0 else 0.66), bz_k + 0.055, 0.022, 0.022, 0.012, segs=10, rot=(math.pi * 0.5, 0, 0))
    # Secondary small kraken-tentacle display on right side return shelf!
    hb.kraken_bottle_stand(1.08, 0.70, 1.32, scale=0.82)
    # 2 tiny tucked warm interior soffit bulbs (softly illuminating curio shelves)
    hb.sphere("lantern_glow", -0.68, 0.62, 2.08, 0.032, segs=10, rings=6)
    hb.sphere("lantern_glow",  0.68, 0.62, 2.08, 0.032, segs=10, rings=6)

    # =========================================================================
    # E. BELLCAST OXIDIZED VERDIGRIS-COPPER ROOF & BRASS OWL WEATHERVANE
    # =========================================================================
    rcx, rcy = 0.0, 0.24
    # Overhanging dark-teak cornice with dentil blocks
    hb.box("teak_dark",      rcx, rcy, 2.22, 3.16, 2.52, 0.09, bevel=0.012)
    hb.box("varnished_teak", rcx, rcy, 2.26, 3.24, 2.60, 0.055, bevel=0.010)
    for ix_d in range(15):
        dx = -1.48 + ix_d * (2.96 / 14.0)
        hb.box("varnished_teak", dx, -1.03, 2.165, 0.065, 0.06, 0.055, bevel=0.004)
        hb.box("varnished_teak", dx,  1.51, 2.165, 0.065, 0.06, 0.055, bevel=0.004)

    # Smooth Bellcast Hipped Verdigris-Copper Roof (Z = 2.27..3.08)
    z0_r, z1_r, hx0, hy0, hx1, hy1 = 2.27, 3.08, 1.56, 1.24, 0.36, 0.12
    hb.bellcast_hip_roof("verdigris_copper", rcx, rcy, z0_r, z1_r, hx0, hy0, hx1, hy1, steps=10)

    # Raised Standing-Seam Ribs hugging exact bellcast curve!
    def seam_pts(ux, uy):
        pts = []
        for i in range(11):
            t = i / 10.0
            hx, hy, zz = hb.bellcast_roof_point(rcx, rcy, z0_r, z1_r, hx0, hy0, hx1, hy1, t)
            pts.append((rcx + ux * hx, rcy + uy * hy, zz + 0.012))
        return pts

    # 4 corner hip seams
    for sx_h in (-1.0, 1.0):
        for sy_h in (-1.0, 1.0):
            hb.tube("brass_aged", seam_pts(sx_h, sy_h), radius=0.018, segs=6)
    # 5 intermediate standing seams front & back
    for u in (-0.68, -0.34, 0.0, 0.34, 0.68):
        hb.tube("verdigris_copper", seam_pts(u, -1.0), radius=0.014, segs=5)
        hb.tube("verdigris_copper", seam_pts(u,  1.0), radius=0.014, segs=5)
    # 3 intermediate standing seams left & right
    for u in (-0.52, 0.0, 0.52):
        hb.tube("verdigris_copper", seam_pts(-1.0, u), radius=0.014, segs=5)
        hb.tube("verdigris_copper", seam_pts( 1.0, u), radius=0.014, segs=5)

    # Tarnished-brass ridge saddle cap
    hb.box("brass_aged", rcx, rcy, z1_r + 0.03, hx1 * 2.08, hy1 * 2.08, 0.065, bevel=0.012)
    hb.box("brass_bright", rcx, rcy, z1_r + 0.072, hx1 * 2.20, 0.055, 0.042, bevel=0.008)

    # Sculpted 3D Brass Owl Weathervane (Z = 3.09..3.80)
    wx, wy = rcx, rcy
    hb.lathe("brass_aged", wx, wy, z1_r + 0.06, [(0.092, 0.0), (0.058, 0.045), (0.038, 0.085), (0.048, 0.115), (0.018, 0.15)], segs=14)
    hb.cyl("brass_aged", wx, wy, z1_r + 0.34, 0.014, 0.010, 0.36, segs=10)
    # Crossed cardinal compass bars
    for ang_c in (0.0, math.pi * 0.5):
        c_dir = Vector((math.cos(ang_c), math.sin(ang_c), 0.0))
        hb.tube("brass_aged", [Vector((wx, wy, z1_r + 0.30)) - c_dir * 0.24, Vector((wx, wy, z1_r + 0.30)) + c_dir * 0.24], radius=0.009, segs=5)
        for sgn in (-1.0, 1.0):
            ep = Vector((wx, wy, z1_r + 0.30)) + c_dir * (sgn * 0.25)
            hb.sphere("brass_bright", ep.x, ep.y, ep.z, 0.016, segs=7, rings=5)
    # Horizontal weathervane arrow
    az = z1_r + 0.44
    hb.tube("brass_bright", [(wx - 0.28, wy - 0.08, az), (wx + 0.26, wy + 0.08, az)], radius=0.010, segs=6)
    hb.cyl("brass_bright", wx - 0.29, wy - 0.085, az, 0.026, 0.002, 0.085, segs=6, rot=(0, -math.pi * 0.5, 0.28))
    hb.box("brass_aged", wx + 0.24, wy + 0.075, az, 0.12, 0.012, 0.09, rot=(0, 0, 0.28), bevel=0.003)

    # Sculpted Perched Brass Owl facing front-left toward hero camera!
    oz = z1_r + 0.46
    owl_yaw = -0.58
    rm = Euler((0, 0, owl_yaw), 'XYZ').to_matrix()
    def oloc(lx, ly, lz):
        p = Vector((wx, wy, oz)) + rm @ Vector((lx, ly, lz))
        return (p.x, p.y, p.z)
    # Torso, folded wings, tail feathers
    hb.sphere("brass_aged",   *oloc(0, 0, 0.125), 0.086, sx=0.88, sy=0.78, sz=1.28, segs=14, rings=10, rot=(0.14, 0, owl_yaw))
    hb.box("brass_aged",      *oloc(0, 0.068, 0.055), 0.082, 0.024, 0.115, rot=(-0.38, 0, owl_yaw), bevel=0.008)
    for sgn in (-1.0, 1.0):
        hb.sphere("brass_bright", *oloc(sgn * 0.068, 0.012, 0.120), 0.044, sx=0.48, sy=0.92, sz=1.55, segs=10, rings=7, rot=(0.18, sgn * 0.18, owl_yaw))
        # Talons gripping arrow
        hb.cyl("brass_aged", *oloc(sgn * 0.028, -0.012, 0.015), 0.011, 0.008, 0.038, segs=6)
    # Head, ear tufts, eye rings & hooked beak
    hb.sphere("brass_bright", *oloc(0, -0.010, 0.245), 0.064, sx=1.08, sy=0.94, sz=0.88, segs=14, rings=9, rot=(0, 0, owl_yaw))
    for sgn in (-1.0, 1.0):
        hb.cyl("brass_aged", *oloc(sgn * 0.048, -0.004, 0.302), 0.020, 0.004, 0.058, segs=6, rot=(0, sgn * 0.42, owl_yaw))
        hb.torus("brass_aged", *oloc(sgn * 0.025, -0.058, 0.252), major_r=0.019, minor_r=0.005, major_segs=10, minor_segs=4, rot=(math.pi * 0.5, 0, owl_yaw))
        hb.sphere("void_dark", *oloc(sgn * 0.025, -0.062, 0.252), 0.011, segs=8, rings=5)
    hb.cyl("brass_aged", *oloc(0, -0.072, 0.232), 0.014, 0.003, 0.038, segs=6, rot=(math.pi * 0.65, 0, owl_yaw))

    mesh = bpy.data.meshes.new("RingToss_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("RingToss_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. 2K Cycles Bake, Verification Renders, .blend/.glb & Single-Mesh .babylon
# ---------------------------------------------------------------------------
def bake_and_export_ring_toss(obj, mats, tex_size=2048):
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
    img_target = bpy.data.images.new("RingTossBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao     = bpy.data.images.new("RingTossBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
    img_nodes  = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = img_target
        m.node_tree.nodes.active = n
        img_nodes[mk] = n

    def read_img(img):
        arr = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        return arr.reshape((img.size[1], img.size[0], 4))

    def bake_pass(bt, spp=1, t=None):
        ti = t if t is not None else img_target
        for n in img_nodes.values():
            n.image = ti
        scene.cycles.samples = spp
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt, margin=6 if ti.size[0] >= 2048 else 4, use_clear=True)
        return read_img(ti).copy()

    # Pass 1: Base Color (temporarily Metallic=0 so metals never bake black)
    saved_metal = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_metal[mk] = bsdf.inputs['Metallic'].default_value
        bsdf.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    img_target.colorspace_settings.name = 'Non-Color'
    base_lin = bake_pass('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = saved_metal[mk]

    # Pass 2: Roughness
    rough_lin = bake_pass('ROUGHNESS')

    # Pass 3: Metallic via EMIT
    saved_emit = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_emit[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT')

    # Pass 4: Real Emissive (lantern cores + tiny tucked interior bulbs)
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        col, strg = saved_emit[mk]
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = strg
    emit_lin = bake_pass('EMIT')

    # Pass 5: Tangent-space Normal
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL')

    # Pass 6: Raytraced Cycles Ambient Occlusion (1K -> 2K smoothed)
    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 6
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 0.78
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_raw = bake_pass('EMIT', 3, img_ao)
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ao_nodes[mk])
        col, strg = saved_emit[mk]
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = strg

    # Compose calibrated moody coastal 2K WebP textures (NO artificial gamma lift!)
    ao_s = np.clip(ao_raw[:, :, 0], 0.0, 1.0)
    ao_u = np.repeat(np.repeat(ao_s, 2, axis=0), 2, axis=1)
    p = np.pad(ao_u, 1, mode='edge')
    ao_v = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] +
             p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] +
             p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]

    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(base_lin[:, :, :3] * (0.18 + 0.82 * np.power(ao_v, 1.50)), 0, 1), 1 / 2.02) * 0.86, 0, 0.87)

    r_ch = np.clip(rough_lin[:, :, 0:1], 0.08, 1.0)
    m_ch = np.clip(metal_lin[:, :, 0:1], 0.0, 1.0)
    gl = np.power(1.0 - r_ch, 1.75)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.34 * (1 - m_ch) + np.power(np.clip(base_lin[:, :, :3], 0, 1), 1 / 2.2) * (0.35 + 0.65 * gl) * m_ch) * (0.35 + 0.65 * ao_v), 0, 0.92)

    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(normal_arr[:, :, :3], 0, 1)

    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(emit_lin[:, :, :3] * 0.62, 0, 1), 1 / 2.2), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)

    def save_w(arr, fn, q=92):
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

    p_alb = save_w(alb, "ring-toss-albedo.webp", 92)
    p_nrm = save_w(nrm, "ring-toss-normal.webp", 96)
    p_spc = save_w(spc, "ring-toss-spec.webp", 88)
    p_emi = save_w(emi, "ring-toss-emissive.webp", 88)
    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    # Bind single baked PBR material for EEVEE renders & GLB archive
    bm_m = bpy.data.materials.new("RingToss_Baked_PBR")
    bm_m.use_nodes = True
    nt = bm_m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    def lt(p_path, nc):
        im = bpy.data.images.load(p_path)
        im.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn
    links.new(lt(p_alb, False).outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.95
    links.new(lt(p_nrm, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(p_spc, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], bsdf.inputs['Roughness'])
    links.new(lt(p_emi, False).outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.6
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

    # Studio lighting & renders (icon + hero + 3 breakout close-ups)
    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=5.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun",  'SUN',  3.4, (1.0, 0.92, 0.80), (5, -6, 7), (48, 12, 36))
    add_l("Fill", 'AREA', 125, (0.68, 0.80, 0.94), (-5.2, -3.5, 4.4), (60, 0, -64), 5.5)
    add_l("Rim",  'AREA', 110, (1.0, 0.84, 0.64), (2.5, 5.5, 4.0), (118, 0, 15), 4.8)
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

    # Slightly move awning top beam forward to meet cornice cleanly beneath sign
    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 6.08
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0, 0.05, 1.56))
    cp = ic + Vector((-5.6, -6.2, 4.1)).normalized() * 12.0
    co.location = cp
    co.rotation_euler = (ic - cp).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    rov = {"scene": scene}
    if win:
        rov["window"] = win

    # Transparent 320x320 catalog icon
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-ringToss.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # 3/4 Hero Preview
    cd.type = 'PERSP'
    cd.lens = 40
    co.location = Vector((-5.15, -5.85, 3.85))
    co.rotation_euler = (Vector((0, 0.05, 1.56)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "ring_toss_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout 01: Front Counter, Sign, Awning & Target Stage
    cd.lens = 42
    co.location = Vector((0.35, -4.75, 2.25))
    co.rotation_euler = (Vector((0.0, -0.45, 1.78)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "ring_toss_counter_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout 02: Curio Prize Shelves & Kraken Bottle Stand
    cd.lens = 50
    co.location = Vector((1.55, -2.55, 1.62))
    co.rotation_euler = (Vector((0.18, 0.35, 1.48)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "ring_toss_curios_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    # Breakout 03: Brass Eye Medallion, Bollards/Ropes, Side Balustrade & Bronze Hatch
    cd.lens = 46
    co.location = Vector((-2.95, -2.45, 1.42))
    co.rotation_euler = (Vector((-0.82, -0.52, 0.62)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "ring_toss_apron_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)

    bp = os.path.join(BLENDER_DIR, "ring-toss.blend")
    gp = os.path.join(BLENDER_DIR, "ring-toss.glb")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=bp, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=gp, export_format='GLB', use_selection=False)

    # Export single-mesh LH-wound Babylon.js asset
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    pos_l, nrm_l, uv_l, idx_l = [], [], [], []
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
            nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
            k = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vm.get(k)
            if idx is None:
                idx = len(pos_l) // 3
                vm[k] = idx
                pos_l.extend((px, py, pz))
                nrm_l.extend((nx, ny, nz))
                uv_l.extend((u, vv))
            vo.append(idx)
        a, b, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
        e1 = (pos_l[b] - pos_l[a], pos_l[b + 1] - pos_l[a + 1], pos_l[b + 2] - pos_l[a + 2])
        e2 = (pos_l[d] - pos_l[a], pos_l[d + 1] - pos_l[a + 1], pos_l[d + 2] - pos_l[a + 2])
        cx, cy, cz = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
        na = (nrm_l[a] + nrm_l[b] + nrm_l[d], nrm_l[a + 1] + nrm_l[b + 1] + nrm_l[d + 1], nrm_l[a + 2] + nrm_l[b + 2] + nrm_l[d + 2])
        if cx * na[0] + cy * na[1] + cz * na[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        idx_l.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {
            "name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0,
            "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1,
            "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True,
        }

    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1],
        "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "ring_toss_baked_hero", "id": "ring_toss_baked_hero", "uniqueId": 5601,
            "ambient": [0, 0, 0], "diffuse": [0.74, 0.72, 0.70], "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 1.0, 1.0], "specularPower": 36, "alpha": 1, "backFaceCulling": True,
            "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("ring-toss-albedo.webp"),
            "bumpTexture": ts("ring-toss-normal.webp", 0.9),
            "specularTexture": ts("ring-toss-spec.webp"),
            "emissiveTexture": ts("ring-toss-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "ring_toss_hero_baked", "id": "ring_toss_hero_baked", "uniqueId": 5602,
            "type": "Mesh", "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1],
            "sideOrientation": 1, "isEnabled": True, "isVisible": True, "pickable": True,
            "receiveShadows": True, "visibility": 1,
            "materialId": "ring_toss_baked_hero", "materialUniqueId": 5601,
            "positions": pos_l, "normals": nrm_l, "uvs": uv_l, "indices": idx_l,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pos_l) // 3, "indexStart": 0, "indexCount": len(idx_l)}],
        }],
        "lights": [], "cameras": [],
    }
    op = os.path.join(MODELS_DIR, "ring-toss.babylon")
    with open(op, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))
    print(f"[HERO RING TOSS v1 -> ring-toss.babylon] draw_calls=1, verts={len(pos_l)//3}, tris={len(idx_l)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_ring_toss_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "ring_toss")
    bake_and_export_ring_toss(obj, mats, 2048)


if __name__ == "__main__":
    main()
