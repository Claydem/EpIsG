"""Shared Blender 5.3 Organic Digital Sculpting Engine (_organic_sculpt.py)
Replaces primitive overlapping balls with true continuous, watertight organic sculptures via:
  1. High-resolution anatomical bmesh clay armature (lofted limbs, torsos, drapery, webbing, jaws)
  2. Native Blender VOXEL REMESH (fuses every anatomical volume into one seamless continuous mesh!)
  3. Laplacian/taubin SMOOTH passes (melts joints into natural muscle, fur, cloak & scale contours)
  4. Optional 3D procedural DISPLACE (dragon scales, shaggy fur, weathered stone drapery, cephalopod skin)
  5. Clean DECIMATE pass (keeps hero sculptures razor-crisp yet game-ready)
  6. Crisp non-remeshed hard accents (horns, fangs, tridents, claws, suction cup rings, eyes)
"""
import bpy, bmesh, math, random
from mathutils import Vector, Euler, Matrix


class ClayArmature:
    """Builds a raw overlapping organic clay bmesh ready for Blender Voxel Remesh fusion."""
    def __init__(self):
        self.bm = bmesh.new()

    def _merge(self, b2):
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                self.bm.faces.new(tuple(vmap[v] for v in f.verts))
            except ValueError:
                pass
        b2.free()

    def metablob(self, p, rad, sx=1.0, sy=1.0, sz=1.0, rot=(0, 0, 0), segs=14, rings=10):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=Vector(p), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._merge(b2)

    def block(self, p, sx, sy, sz, rot=(0, 0, 0), bevel=0.0):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.35)
            if bw > 1e-4:
                bmesh.ops.bevel(b2, geom=list(b2.edges), offset=bw, segments=2, affect='EDGES', clamp_overlap=True)
        if any(abs(a) > 1e-6 for a in rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=Vector(p), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._merge(b2)

    def loft_tube(self, pts, radius_fn, segs=12, ellip=(1.0, 1.0), closed=False):
        """Smooth organic lofted limb/neck/torso/tail with elliptical cross-section & rounded endcaps."""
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
            f = i / max(1, n - 1)
            r = radius_fn(f) if callable(radius_fn) else radius_fn
            ex, ey = ellip(f) if callable(ellip) else ellip
            rings.append([
                b2.verts.new(p + (u * (math.cos(2 * math.pi * k / segs) * ex) +
                                  v * (math.sin(2 * math.pi * k / segs) * ey)) * r)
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
        self._merge(b2)
        if not closed:
            r0 = radius_fn(0.0) if callable(radius_fn) else radius_fn
            r1 = radius_fn(1.0) if callable(radius_fn) else radius_fn
            if r0 > 1e-3:
                self.metablob(vecs[0], r0 * 0.96, segs=10, rings=6)
            if r1 > 1e-3:
                self.metablob(vecs[-1], r1 * 0.96, segs=10, rings=6)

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


def voxel_fuse_into_builder(
    clay: ClayArmature,
    builder,
    mat_key: str,
    voxel_size: float = 0.028,
    smooth_iters: int = 8,
    smooth_factor: float = 0.65,
    decimate_ratio: float = 0.28,
    displace: dict | None = None,
    mat_override_fn=None,
):
    """Fuses ClayArmature via Blender 5.3 Voxel Remesh -> Smooth -> optional Displace -> Decimate,
    then appends the clean continuous sculpted mesh directly into `builder.bm`!
    `mat_override_fn(face_center_vec) -> mat_key` optionally paints vertex/face regions (e.g. wolf saddle vs belly!).
    """
    bmesh.ops.recalc_face_normals(clay.bm, faces=clay.bm.faces[:])
    tmp_mesh = bpy.data.meshes.new("_SculptTmpMesh")
    clay.bm.to_mesh(tmp_mesh)
    clay.bm.free()
    tmp_obj = bpy.data.objects.new("_SculptTmpObj", tmp_mesh)
    bpy.context.collection.objects.link(tmp_obj)

    # 1. Voxel Remesh fuses EVERY anatomical volume into ONE seamless organic sculpture!
    rm = tmp_obj.modifiers.new("VoxRemesh", 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = voxel_size
    rm.adaptivity = voxel_size * 0.15
    rm.use_smooth_shade = True

    # 2. Smooth melts clay seams into organic anatomical transitions!
    if smooth_iters > 0:
        sm = tmp_obj.modifiers.new("ClaySmooth", 'SMOOTH')
        sm.factor = smooth_factor
        sm.iterations = smooth_iters

    # 3. Optional procedural sculptural surface carving (scales, fur tufts, chiseled marble)
    tex_tmp = None
    if displace:
        tex_tmp = bpy.data.textures.new("_SculptTex", type=displace.get("type", 'CLOUDS'))
        if hasattr(tex_tmp, "noise_scale"):
            tex_tmp.noise_scale = displace.get("scale", 0.12)
        if hasattr(tex_tmp, "noise_depth"):
            tex_tmp.noise_depth = displace.get("depth", 3)
        dp = tmp_obj.modifiers.new("SculptDisplace", 'DISPLACE')
        dp.texture = tex_tmp
        dp.texture_coords = 'LOCAL'
        dp.strength = displace.get("strength", 0.015)
        dp.mid_level = 0.5

    # 4. Decimate preserves silhouette & detail cleanly with lean game-ready triangle count!
    if 0.02 < decimate_ratio < 0.99:
        dc = tmp_obj.modifiers.new("SculptDecimate", 'DECIMATE')
        dc.decimate_type = 'COLLAPSE'
        dc.ratio = decimate_ratio

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = tmp_obj.evaluated_get(dg)
    ev_mesh = ev.to_mesh()

    b2 = bmesh.new()
    b2.from_mesh(ev_mesh)
    bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
    ev.to_mesh_clear()

    # Clean up temporary Blender data immediately
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(tmp_mesh, do_unlink=True)
    if tex_tmp is not None:
        bpy.data.textures.remove(tex_tmp, do_unlink=True)

    # Copy fused continuous sculpture into target HeroBuilder bmesh!
    vmap = {v: builder.bm.verts.new(v.co) for v in b2.verts}
    default_mi = builder.mat_idx[mat_key]
    for f in b2.faces:
        try:
            nf = builder.bm.faces.new(tuple(vmap[v] for v in f.verts))
            if mat_override_fn is not None:
                mk = mat_override_fn(f.calc_center_median())
                nf.material_index = builder.mat_idx.get(mk, default_mi)
            else:
                nf.material_index = default_mi
            nf.smooth = True
        except ValueError:
            pass
    b2.free()


# ===========================================================================
# HERO SCULPTURE 1: CLASSICAL GRECO-ROMAN POSEIDON / TRITON STATUE (ATLANTIS!)
# ===========================================================================
def sculpt_classical_poseidon(builder, cx, cy, z0, yaw=0.0, trident_side=1.0, scale=1.0):
    """Museum-grade sharp Greco-Roman Poseidon / Merman Triton Statue matching atlantis-spec-v2.jpg Breakout 01:
    clean anatomical silhouette with wide negative space under raised arms, V-tapered muscular torso
    (pecs, 6-pack abs, deltoids), slim columnar neck, sharp bearded classical face, flowing sea-god hair,
    acanthus hip-fin skirt, coiled merman tail with fluted bilobed flukes, & crisp bronze crown/bracers/Trident!
    """
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    s_t = float(trident_side)
    def tp(lx, ly, lz):
        return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))

    # Carved stepped architectural granite plinth (crisp edges, NOT voxel-remeshed)
    builder.box("granite_plinth", cx, cy, z0 + 0.34 * scale, 1.32 * scale, 1.32 * scale, 0.68 * scale, rot=(0, 0, yaw), bevel=0.025)
    builder.box("granite_carved", cx, cy, z0 + 0.72 * scale, 1.16 * scale, 1.16 * scale, 0.14 * scale, rot=(0, 0, yaw), bevel=0.018)
    builder.box("granite_carved", cx, cy, z0 + 0.83 * scale, 0.98 * scale, 0.98 * scale, 0.10 * scale, rot=(0, 0, yaw), bevel=0.014)

    # --- SHARP ANATOMICAL VOXEL CLAY ARMATURE (CLEAN SILHOUETTE, ZERO BLOB FUSION!) ---
    clay = ClayArmature()

    # 1. Sleek Powerful Coiled Merman Serpent Tail wrapping base pedestal + upright bilobed flukes!
    tail_ctrl = [
        tp( 0.42 * s_t,  0.34, 0.96),
        tp( 0.50 * s_t, -0.06, 0.98),
        tp( 0.18 * s_t, -0.36, 1.05),
        tp(-0.24 * s_t, -0.22, 1.18),
        tp(-0.18 * s_t,  0.10, 1.42),
        tp( 0.00,        0.02, 1.68),
        tp( 0.00,        0.00, 1.88),
    ]
    tail_pts = clay.catmull_open(tail_ctrl, subdiv=5)
    clay.loft_tube(tail_pts, lambda t: (0.095 + 0.145 * (t ** 0.85)) * scale, segs=12, ellip=(1.05, 0.92))
    # Flared carved bilobed caudal tail fluke fins sweeping upward cleanly!
    for f_sgn in (-1.0, 1.0):
        fluke = [tp(0.42 * s_t, 0.34, 0.96),
                 tp((0.46 + 0.18 * f_sgn) * s_t, 0.50, 1.14 + 0.08 * f_sgn),
                 tp((0.40 + 0.28 * f_sgn) * s_t, 0.64, 1.38 + 0.10 * f_sgn)]
        clay.loft_tube(fluke, lambda t: (0.105 * (1.0 - 0.72 * t)) * scale, segs=8, ellip=(0.38, 1.35))
    # Crisp carved acanthus-leaf aquatic hip-fin girdle flaring neatly around waist Z=1.80!
    for k in range(10):
        a = 2 * math.pi * k / 10.0
        p_h0 = tp(math.cos(a) * 0.20, math.sin(a) * 0.15, 1.86)
        p_h1 = tp(math.cos(a) * 0.32, math.sin(a) * 0.24, 1.62)
        clay.loft_tube([p_h0, p_h1], lambda t: (0.068 * (1.0 - 0.74 * t)) * scale, segs=6, ellip=(0.8, 0.5))

    # 2. Heroic V-Tapered Greco-Roman Anatomical Torso (cleanly tapered at collarbone so neck is 100% BARE!)
    spine = clay.catmull_open([
        tp(0,  0.01, 1.76),  # narrow waist
        tp(0,  0.00, 2.04),  # sculpted abs/obliques
        tp(0, -0.01, 2.34),  # broad heroic ribcage
        tp(0,  0.00, 2.50),  # shoulder line
        tp(0,  0.01, 2.60),  # collarbone taper (r=0.09, ZERO giant dome burying the neck!)
    ], subdiv=4)
    def torso_rad(t):
        if t < 0.55: return (0.155 + 0.105 * (t / 0.55)) * scale
        if t < 0.78: return (0.260 - 0.035 * ((t - 0.55) / 0.23)) * scale
        return (0.225 - 0.135 * ((t - 0.78) / 0.22)) * scale
    clay.loft_tube(spine, torso_rad, segs=14, ellip=(1.28, 0.72))
    # Symmetrical sculpted heroic pectoral plates, lats, deltoid shoulder caps & crisp 6-pack abdominal pads!
    for sx in (-1.0, 1.0):
        clay.metablob(tp(sx * 0.155, -0.155, 2.37), 0.138 * scale, sx=1.20, sy=0.68, sz=0.88, rot=(0, 0, yaw))
        clay.metablob(tp(sx * 0.35, -0.01, 2.46), 0.132 * scale, sx=1.02, sy=0.95, sz=1.05, rot=(0, 0, yaw))  # crisp deltoid
        clay.metablob(tp(sx * 0.16,  0.10, 2.34), 0.125 * scale, sx=1.12, sy=0.70, sz=1.18, rot=(0, 0, yaw))  # back lats/scapula
        for az, aw in ((2.19, 0.102), (2.06, 0.095), (1.94, 0.088)):
            clay.metablob(tp(sx * 0.072, -0.150, az), aw * 0.56 * scale, sx=1.18, sy=0.68, sz=0.92, rot=(0, 0, yaw))
    # Classical muscular trapezius slope & authentic heroic Greek neck (Z = 2.52..2.75, ZERO giraffe stretch!)
    clay.loft_tube([tp(-0.26, 0.02, 2.50), tp(0.0, 0.02, 2.58), tp(0.26, 0.02, 2.50)], lambda t: 0.075 * scale, segs=8)
    clay.loft_tube([tp(0, 0.01, 2.52), tp(0, 0.00, 2.75)], lambda t: (0.104 - 0.008 * t) * scale, segs=12)

    # 3. Heroic Proportioned Classical Bearded Poseidon Head (authentic 7.5-heads Greco-Roman statue, Z = 2.72..3.06!)
    clay.metablob(tp(0,  0.00, 2.89), 0.162 * scale, sx=0.88, sy=1.00, sz=1.14, rot=(0, 0, yaw))  # heroic classical cranium
    clay.block(tp(0, -0.148, 2.935), 0.195 * scale, 0.064 * scale, 0.048 * scale, rot=(0, 0, yaw), bevel=0.014 * scale)  # noble brow ridge
    clay.block(tp(0, -0.172, 2.860), 0.042 * scale, 0.082 * scale, 0.108 * scale, rot=(0.14, 0, yaw), bevel=0.010 * scale)  # straight Greek nose
    # Cheekbones, strong jaw, sculpted mustache & majestic flowing Greek beard framing chin (Z = 2.76..2.58!)
    for sx in (-1.0, 1.0):
        clay.metablob(tp(sx * 0.084, -0.125, 2.845), 0.056 * scale)  # cheekbone
        clay.loft_tube([tp(0, -0.165, 2.795), tp(sx * 0.075, -0.158, 2.775), tp(sx * 0.115, -0.122, 2.725)],
                       lambda t: (0.034 * (1 - 0.38 * t)) * scale, segs=6)  # sculpted mustache
    for bx, blen in ((-0.068, 0.14), (-0.028, 0.175), (0.028, 0.175), (0.068, 0.14)):
        clay.loft_tube([tp(bx, -0.132, 2.775), tp(bx * 1.05, -0.168, 2.775 - blen * 0.52), tp(bx * 0.65, -0.148, 2.775 - blen)],
                       lambda t: (0.044 * (1 - 0.65 * t)) * scale, segs=7)
    # Lush wavy Greek sea-god hair framing back & behind ears (ly >= +0.02, NEVER blocking face!)
    for ha_deg in (-80, -52, -24, 0, 24, 52, 80):
        ha = math.radians(ha_deg)
        sx_h = math.sin(ha)
        sy_h = math.cos(ha)
        clay.loft_tube([tp(sx_h * 0.132, sy_h * 0.132 + 0.01, 2.94),
                        tp(sx_h * 0.185, sy_h * 0.185 + 0.03, 2.80),
                        tp(sx_h * 0.195, sy_h * 0.195 + 0.05, 2.64)],
                       lambda t: (0.048 * (1 - 0.52 * t)) * scale, segs=6)

    # 4. HEROIC SEPARATED MUSCULAR ARMS (WIDE OPEN ARMPITS — ZERO BLOB FUSION WITH TORSO!)
    hand_p = tp(s_t * 0.68, -0.14, 2.60)
    arm_r = clay.catmull_open([
        tp(s_t * 0.35,  0.00, 2.48),  # shoulder deltoid
        tp(s_t * 0.56,  0.04, 2.22),  # elbow clearly out to the side!
        tp(s_t * 0.66, -0.06, 2.40),  # muscular forearm
        hand_p,
    ], subdiv=4)
    clay.loft_tube(arm_r, lambda t: (0.095 - 0.026 * t + 0.014 * math.sin(t * math.pi * 2)) * scale, segs=10)
    clay.metablob(hand_p, 0.072 * scale, sx=0.95, sy=1.12, sz=0.95)  # gripping fist

    hand_l = tp(-s_t * 0.52, -0.26, 2.06)
    arm_l = clay.catmull_open([
        tp(-s_t * 0.35,  0.00, 2.48),  # shoulder deltoid
        tp(-s_t * 0.56,  0.04, 2.16),  # commanding outward elbow!
        tp(-s_t * 0.55, -0.12, 2.04),  # forearm sweeping forward
        hand_l,
    ], subdiv=4)
    clay.loft_tube(arm_l, lambda t: (0.092 - 0.026 * t + 0.012 * math.sin(t * math.pi * 2)) * scale, segs=10)
    clay.metablob(hand_l, 0.068 * scale)

    # HIGH-RES VOXEL REMESH + LIGHT 2-PASS SMOOTH = RAZOR-CRISP GRECO-ROMAN STATUE!!
    voxel_fuse_into_builder(
        clay, builder, "statue_stone",
        voxel_size=0.019 * scale,
        smooth_iters=2,
        smooth_factor=0.45,
        decimate_ratio=0.22,
        displace={"type": 'CLOUDS', "scale": 0.12, "depth": 3, "strength": 0.007 * scale},
    )

    # --- CRISP NON-REMESHED BRONZE SEA-CROWN, WRIST BRACERS, EYE RECESSES & TRIDENT! ---
    # Deeply recessed shadow eyes under sharp carved brow ridge
    for sx in (-1.0, 1.0):
        builder.sphere("void_dark", *tp(sx * 0.058, -0.152, 2.895), 0.023 * scale, segs=6, rings=4)
    # Ornate Tarnished-Bronze Sea-King Crown with 5 sharp radiating crown spikes!
    crown_pts = [tp(math.cos(2 * math.pi * k / 16) * 0.162, math.sin(2 * math.pi * k / 16) * 0.174 - 0.005, 2.99) for k in range(16)]
    builder.tube("brass_aged", crown_pts, radius=0.024 * scale, segs=6, closed=True)
    for k in range(5):
        a = -math.pi * 0.85 + k * (math.pi * 0.70 / 4.0)
        builder.tube("brass_bright", [tp(math.cos(a) * 0.160, math.sin(a) * 0.172 - 0.005, 2.99),
                                      tp(math.cos(a) * 0.192, math.sin(a) * 0.204 - 0.005, 3.22 + (0.08 if k == 2 else 0.0))],
                     radius=lambda t: (0.026 * (1 - 0.82 * t)) * scale, segs=6)
    # Bronze wrist bracers + commanding shell-orb in free hand
    builder.cyl("brass_aged", *tp(s_t * 0.66, -0.10, 2.50), 0.072 * scale, 0.072 * scale, 0.08 * scale, segs=10)
    builder.cyl("brass_aged", *tp(-s_t * 0.54, -0.20, 2.05), 0.068 * scale, 0.068 * scale, 0.08 * scale, segs=10)
    builder.sphere("brass_aged", *tp(-s_t * 0.52, -0.32, 2.08), 0.085 * scale, segs=10, rings=8)

    # Tall Tarnished-Bronze & Bright-Brass Trident held firmly in raised gripping fist!
    tr_bot = tp(s_t * 0.68, -0.14, 0.88)
    tr_top = tp(s_t * 0.68, -0.14, 3.68)
    builder.strut("brass_aged", tr_bot, tr_top, radius=0.038 * scale, segs=8)
    bar_pts = [tp(s_t * 0.68 - 0.28, -0.14, 3.74), tp(s_t * 0.68 - 0.14, -0.14, 3.64),
               tp(s_t * 0.68,        -0.14, 3.62), tp(s_t * 0.68 + 0.14, -0.14, 3.64),
               tp(s_t * 0.68 + 0.28, -0.14, 3.74)]
    builder.tube("brass_bright", bar_pts, radius=0.032 * scale, segs=7)
    for dx_p, z_b, dh_p in ((-0.28, 3.74, 0.58), (0.0, 3.64, 0.80), (0.28, 3.74, 0.58)):
        builder.tube("brass_bright", [tp(s_t * 0.68 + dx_p, -0.14, z_b), tp(s_t * 0.68 + dx_p * 1.08, -0.14, z_b + dh_p)],
                     radius=lambda t: (0.036 * (1.0 - 0.85 * t)) * scale, segs=7)


# ===========================================================================
# HERO SCULPTURE 2: COLOSSAL BAROQUE CAST-BRONZE OCTOPUS ON CELESTIAL GLOBE!
# ===========================================================================
def sculpt_bronze_octopus(builder, gx, gy, gz, R_globe):
    """Museum-grade Baroque Cast-Bronze Octopus gripping the Celestial Globe (matching atlantis-spec-v2.jpg
    Breakout 02): fluted muscular mantle sac, fierce hooded bronze eye sockets with horizontal cephalopod
    slit pupils (ZERO cartoon googly eyes!), scalloped velum umbrella webbing, 8 hand-choreographed
    asymmetric S-curving & high-rearing Baroque spiral tentacles, & dense double-row concave suction rings!
    """
    clay = ClayArmature()
    # Face front-3/4 directly toward hero & close-up camera (-0.55, -0.835, 0)
    face_yaw = math.atan2(-0.55, 0.835)
    f_rm = Euler((0, 0, face_yaw), 'XYZ').to_matrix()
    globe_c = Vector((gx, gy, gz))

    def op(lx, ly, lz):
        """Local coords centered at North Pole of Celestial Globe, -Y = facing viewer."""
        return Vector((gx, gy, gz + R_globe)) + f_rm @ Vector((lx, ly, lz))

    def gp(lx, ly, lz):
        """Local coords centered at Globe center (gx, gy, gz), -Y = facing viewer."""
        return globe_c + f_rm @ Vector((lx, ly, lz))

    # 1. Fluted Bulbous Muscular Mantle Sac (sweeping gracefully up & back-left with gill collar!)
    mantle_pts = clay.catmull_open([
        op( 0.00, -0.04, 0.02),
        op(-0.02,  0.08, 0.34),  # muscular neck/gill collar pinch
        op(-0.08,  0.24, 0.78),  # broad bulbous muscular sac
        op(-0.14,  0.42, 1.24),  # sweeping rear dome
        op(-0.18,  0.54, 1.56),  # graceful tapered apex!
    ], subdiv=6)
    def mantle_rad(t):
        if t < 0.22: return 0.48 - 0.06 * math.sin(t * math.pi / 0.22)  # slight anatomical collar
        return 0.44 + 0.35 * math.sin(((t - 0.22) / 0.78) * math.pi * 0.86) - 0.28 * (((t - 0.22) / 0.78) ** 2.6)
    clay.loft_tube(mantle_pts, mantle_rad, segs=18, ellip=(0.94, 1.06))

    # 5 Sweeping Baroque Anatomical Cranial Flutes / Dorsal Muscle Ribs across the mantle hood!
    for f_ang in (-0.85, -0.42, 0.0, 0.42, 0.85):
        rib = clay.catmull_open([
            op(math.sin(f_ang) * 0.34, -0.26 + abs(f_ang) * 0.24, 0.46),
            op(math.sin(f_ang) * 0.56 - 0.05, 0.08 + abs(f_ang) * 0.14, 0.88),
            op(math.sin(f_ang) * 0.44 - 0.12, 0.36 + abs(f_ang) * 0.08, 1.28),
            op(math.sin(f_ang) * 0.16 - 0.17, 0.52, 1.52),
        ], subdiv=4)
        clay.loft_tube(rib, lambda t: 0.095 * math.sin(0.18 + t * 2.55), segs=8)

    # Fierce Sculpted Heavy Hooded Cephalopod Brow Arches & Lower Orbital Eyelid Rims (100% Cast Bronze!)
    for sgn in (-1.0, 1.0):
        # Sweeping aggressive scowling upper brow ridge dipping toward center bridge!
        brow = clay.catmull_open([
            op(sgn * 0.14, -0.42, 0.40),
            op(sgn * 0.34, -0.44, 0.52),
            op(sgn * 0.50, -0.26, 0.48),
            op(sgn * 0.54, -0.02, 0.42),
        ], subdiv=4)
        clay.loft_tube(brow, lambda t: 0.115 * (0.72 + 0.35 * math.sin(t * math.pi)), segs=9)
        # Sculpted lower orbital cheek fold framing the recessed eye socket!
        lid_lo = clay.catmull_open([
            op(sgn * 0.18, -0.40, 0.25),
            op(sgn * 0.36, -0.42, 0.24),
            op(sgn * 0.48, -0.24, 0.28),
        ], subdiv=4)
        clay.loft_tube(lid_lo, lambda t: 0.082 * (0.75 + 0.25 * math.sin(t * math.pi)), segs=8)
    # Lateral sculpted cephalopod siphon funnel tucked under right gill collar!
    clay.loft_tube([op(0.42, 0.06, 0.30), op(0.58, 0.04, 0.28), op(0.68, -0.02, 0.26)],
                   lambda t: 0.11 * (1.0 - 0.32 * t), segs=9)

    # 2. Scalloped Muscular Webbed Velum Skirt fusing all 8 arm shoulders around the North Pole!
    web_pts = [op(math.cos(2 * math.pi * k / 32) * (0.74 + 0.09 * math.cos(k * 8.0 * math.pi / 16.0)),
                  math.sin(2 * math.pi * k / 32) * (0.74 + 0.09 * math.cos(k * 8.0 * math.pi / 16.0)),
                  -0.02 + 0.06 * math.cos(k * 8.0 * math.pi / 16.0)) for k in range(32)]
    clay.loft_tube(web_pts, 0.175, segs=10, closed=True)

    # 3. 8 HAND-CHOREOGRAPHED ASYMMETRIC BAROQUE TENTACLES (Breakout 02 exact energy & flow!)
    # Helper: convert spherical (azimuth_deg from -Y front, elev_deg from equator, radial_offset) -> world point
    def sph(az_deg, elev_deg, dr=0.14):
        az = math.radians(az_deg)
        el = math.radians(elev_deg)
        R = R_globe + dr
        # az=0 => -Y (front toward viewer), az=+90 => +X (viewer's right), az=-90 => -X (viewer's left)
        lx = math.sin(az) * math.cos(el) * R
        ly = -math.cos(az) * math.cos(el) * R
        lz = math.sin(el) * R
        return gp(lx, ly, lz)

    # Each tentacle: (control_points_in_world, base_rad, tip_rad, cup_start_frac, twist_dir)
    tentacle_specs = [
        # T0: Front-Center Hero S-Curve sweeping down across golden continents & curling right-upward!
        ([sph(-8, 76, 0.16), sph(-16, 48, 0.15), sph(-6, 18, 0.14), sph(12, -12, 0.15),
          sph(24, -34, 0.24), sph(32, -26, 0.56), sph(24, -10, 0.62), sph(15, -16, 0.46)], 0.255, 0.036, 0.48, 1.0),
        # T1: Front-Left Sweeping Coil wrapping front-left hemisphere & curling dramatically outward-up!
        ([sph(-42, 74, 0.16), sph(-48, 44, 0.15), sph(-56, 14, 0.15), sph(-48, -16, 0.18),
          sph(-56, -34, 0.36), sph(-70, -24, 0.68), sph(-68, -4, 0.68), sph(-56, -8, 0.48)], 0.250, 0.036, 0.45, -1.0),
        # T2: Front-Right Sweeping Coil arching diagonally across front-right & curling up-outward!
        ([sph(34, 74, 0.16), sph(42, 46, 0.15), sph(50, 16, 0.15), sph(46, -14, 0.18),
          sph(58, -32, 0.36), sph(72, -20, 0.68), sph(68, 0, 0.66), sph(56, -5, 0.46)], 0.250, 0.036, 0.45, 1.0),
        # T3: HERO LEFT REARING BAROQUE SPIRAL (sweeps out-left & arches HIGH UP beside mantle, Breakout 02!)
        ([sph(-84, 72, 0.16), sph(-94, 48, 0.16), sph(-104, 24, 0.26), sph(-106, 18, 0.64),
          sph(-100, 36, 0.94), sph(-86, 56, 0.92), sph(-76, 62, 0.66), sph(-82, 50, 0.54)], 0.240, 0.034, 0.38, -1.0),
        # T4: HERO RIGHT REARING BAROQUE SPIRAL (sweeps out-right & arches HIGH UP beside mantle, Breakout 02!)
        ([sph(78, 72, 0.16), sph(88, 46, 0.16), sph(98, 22, 0.28), sph(102, 16, 0.68),
          sph(96, 36, 0.98), sph(82, 58, 0.94), sph(72, 64, 0.68), sph(78, 52, 0.55)], 0.240, 0.034, 0.38, 1.0),
        # T5: Mid-Back-Left Tight Globe-Gripper curling forward along lower-left rim!
        ([sph(-126, 74, 0.16), sph(-134, 44, 0.15), sph(-128, 12, 0.15), sph(-118, -18, 0.16),
          sph(-106, -34, 0.28), sph(-98, -22, 0.52), sph(-106, -8, 0.48)], 0.235, 0.035, 0.52, -1.0),
        # T6: Mid-Back-Right Tight Globe-Gripper curling forward along lower-right rim!
        ([sph(124, 74, 0.16), sph(132, 44, 0.15), sph(126, 12, 0.15), sph(116, -18, 0.16),
          sph(104, -34, 0.28), sph(96, -22, 0.52), sph(104, -8, 0.48)], 0.235, 0.035, 0.52, 1.0),
        # T7: Rear Anchor Tentacle gripping northern/southern rear meridian cleanly!
        ([sph(174, 74, 0.16), sph(178, 44, 0.15), sph(-172, 12, 0.15), sph(-166, -18, 0.16),
          sph(-176, -34, 0.30), sph(172, -20, 0.52), sph(166, -8, 0.42)], 0.235, 0.035, 0.52, 1.0),
    ]

    all_tentacles = []
    for ctrl, r0, r1, cup_start, twist_sgn in tentacle_specs:
        t_pts = clay.catmull_open(ctrl, subdiv=5)
        clay.loft_tube(t_pts, lambda t, a=r0, b=r1: b + (a - b) * ((1.0 - t) ** 1.15), segs=12, ellip=(1.06, 0.90))
        all_tentacles.append((t_pts, r0, r1, cup_start, twist_sgn))

    # FUSE ENTIRE BAROQUE OCTOPUS VIA HIGH-RES VOXEL REMESH + CRISP 2-PASS SMOOTH!
    voxel_fuse_into_builder(
        clay, builder, "octopus_bronze",
        voxel_size=0.024,
        smooth_iters=2,
        smooth_factor=0.45,
        decimate_ratio=0.24,
        displace={"type": 'CLOUDS', "scale": 0.14, "depth": 3, "strength": 0.011},
    )

    # SCULPTED CAST-BRONZE RECESSED EYES WITH HORIZONTAL CEPHALOPOD SLIT PUPILS (ZERO GOOGLY CARTOON EYES!)
    for sgn in (-1.0, 1.0):
        e_pos = op(sgn * 0.34, -0.37, 0.36)
        slit_p = op(sgn * 0.35, -0.455, 0.355)
        # Metallic burnished bronze eyeball nestled deep inside shadowed hooded brow socket
        builder.sphere("bronze_aged", e_pos.x, e_pos.y, e_pos.z, 0.105, sx=1.12, sy=0.92, sz=0.86,
                       rot=(0, 0, face_yaw - sgn * 0.32), segs=12, rings=8)
        # Authentic horizontal carved cephalopod slit pupil (dark metallic shadow groove!)
        builder.box("void_dark", slit_p.x, slit_p.y, slit_p.z, 0.088, 0.032, 0.022,
                    rot=(0, 0, face_yaw - sgn * 0.32), bevel=0.005)

    # DENSE DOUBLE-ROW CONCAVE BRONZE SUCTION-CUP RINGS STRICTLY ON THE TRUE UNDERSIDE OF CURLED/TWISTED TIPS!
    def add_suction_cup(center_p, normal_v, radius):
        n = normal_v.normalized()
        ref = Vector((0, 0, 1)) if abs(n.z) < 0.88 else Vector((1, 0, 0))
        u = n.cross(ref).normalized()
        v = n.cross(u).normalized()
        # Concave sculpted bronze cup rim ring + dark recessed suction dimple!
        ring_pts = [center_p + (u * math.cos(2 * math.pi * j / 8) + v * math.sin(2 * math.pi * j / 8)) * (radius * 0.78)
                    + n * (radius * 0.25) for j in range(8)]
        builder.tube("bronze_aged", ring_pts, radius=radius * 0.32, segs=5, closed=True)
        d_p = center_p + n * (radius * 0.14)
        builder.sphere("void_dark", d_p.x, d_p.y, d_p.z, radius * 0.46, segs=6, rings=4)

    for t_pts, r0, r1, cup_start, twist_sgn in all_tentacles:
        n_pts = len(t_pts)
        i_start = max(4, int(n_pts * cup_start))
        for i in range(i_start, n_pts - 2, 2):
            f = i / float(n_pts - 1)
            p = t_pts[i]
            tang = (t_pts[i + 1] - t_pts[i - 1]).normalized()
            # Compute true inward/ventral direction pointing toward globe center (exposes underside on curled tips!)
            to_globe = (globe_c - p).normalized()
            ventral = to_globe - tang * to_globe.dot(tang)
            if ventral.length < 0.08:
                ventral = Vector((0, 0, -1))
            else:
                ventral.normalize()
            side = tang.cross(ventral).normalized()
            # Gently twist exposed suction face outward on the dramatic curled tips so viewer sees authentic cup rows!
            curl_f = max(0.0, (f - cup_start) / max(0.01, 1.0 - cup_start))
            cup_n = (ventral * (1.0 - 0.45 * curl_f) + side * (twist_sgn * 0.55 * curl_f)).normalized()
            cup_side = tang.cross(cup_n).normalized()
            r_tent = r1 + (r0 - r1) * ((1.0 - f) ** 1.15)
            rc = max(0.022, r_tent * 0.48)
            for sgn_c in (-1.0, 1.0):
                cp = p + cup_n * (r_tent * 0.86) + cup_side * (sgn_c * r_tent * 0.38)
                # Never embed suction cups inside the Celestial Globe!
                if (cp - globe_c).length > R_globe + 0.03:
                    add_suction_cup(cp, cup_n, rc)


# ===========================================================================
# HERO SCULPTURE 3: 5-HEADED PATINATED BRONZE SEA-HYDRA FOUNTAIN (NEVERLAND!)
# ===========================================================================
def sculpt_5headed_hydra(builder, fx, fy, fz):
    """Museum-grade continuous voxel-sculpted 5-Headed Bronze Sea-Hydra matching
    neverland-fountain-closeup.jpg 1:1: braided serpentine body coils, 5 muscled S-curving necks,
    fierce angular horned dragon skulls with roaring hinged jaws, serrated dorsal fins & fangs!
    Returns list of (mouth_origin, look_dir) for all 5 water jets.
    """
    clay = ClayArmature()

    # 1. Thick Braided Serpentine Coiled Tail Knot resting in circular fountain basin!
    for r_c, z_c, ph, rad_c in ((0.64, fz + 0.44, 0.0, 0.175), (0.52, fz + 0.68, 1.9, 0.155), (0.38, fz + 0.90, 3.8, 0.135)):
        coil_pts = []
        for si in range(32):
            t = si / 31.0
            ang = ph + t * math.pi * 2.2
            coil_pts.append((fx + math.cos(ang) * (r_c + 0.07 * math.sin(t * 9.0)),
                             fy + math.sin(ang) * (r_c + 0.07 * math.cos(t * 7.0)),
                             z_c + 0.08 * math.sin(t * math.pi * 3.0)))
        clay.loft_tube(coil_pts, lambda t, rc=rad_c: rc * (0.85 + 0.24 * math.sin(t * math.pi)), segs=10)
    # Central braided torso hub fusing all 5 neck roots seamlessly!
    clay.metablob((fx, fy + 0.04, fz + 0.86), 0.36, sx=1.15, sy=1.10, sz=0.95)

    # 2. Five Dramatic Staggered S-Curving Serpentine Necks & Fierce Angular Dragon Skulls!
    hydra_specs = [
        # Central commanding Alpha Hydra (arching powerfully forward!)
        ([(fx + 0.04, fy + 0.04, fz + 0.82), (fx - 0.14, fy + 0.14, fz + 1.44),
          (fx - 0.06, fy - 0.10, fz + 2.02), (fx + 0.06, fy - 0.34, fz + 2.24)], (0.24, -0.94, -0.24), 1.14),
        # High Rear-Left Hydra
        ([(fx - 0.10, fy + 0.14, fz + 0.82), (fx - 0.24, fy + 0.30, fz + 1.62),
          (fx - 0.30, fy + 0.22, fz + 2.30), (fx - 0.40, fy + 0.04, fz + 2.54)], (-0.78, -0.58, -0.24), 0.98),
        # High Rear-Right Hydra
        ([(fx + 0.12, fy + 0.14, fz + 0.82), (fx + 0.26, fy + 0.28, fz + 1.58),
          (fx + 0.28, fy + 0.18, fz + 2.26), (fx + 0.36, fy + 0.02, fz + 2.50)], (0.76, -0.60, -0.24), 0.98),
        # Mid-Left Flaring Aggressive Hydra
        ([(fx - 0.22, fy - 0.04, fz + 0.76), (fx - 0.46, fy - 0.12, fz + 1.24),
          (fx - 0.64, fy - 0.22, fz + 1.60), (fx - 0.80, fy - 0.32, fz + 1.70)], (-0.90, -0.38, -0.22), 1.04),
        # Mid-Right Flaring Aggressive Hydra
        ([(fx + 0.22, fy - 0.04, fz + 0.76), (fx + 0.48, fy - 0.12, fz + 1.22),
          (fx + 0.68, fy - 0.20, fz + 1.56), (fx + 0.84, fy - 0.30, fz + 1.66)], (0.90, -0.38, -0.22), 1.04),
    ]

    head_details = []
    hydra_jets = []
    for ctrl, l_dir, sc in hydra_specs:
        neck_pts = clay.catmull_open(ctrl, subdiv=6)
        clay.loft_tube(neck_pts, lambda t, s=sc: (0.155 * (1.0 - 0.42 * t) + 0.018 * math.sin(t * math.pi * 6)) * s,
                       segs=12, ellip=(0.94, 1.08))
        hp = Vector(ctrl[-1])
        fwd = Vector(l_dir).normalized()
        right = fwd.cross(Vector((0, 0, 1)))
        right = right.normalized() if right.length > 0.05 else Vector((1, 0, 0))
        up = right.cross(fwd).normalized()
        rm = Matrix((right, fwd, up)).transposed().to_euler('XYZ')

        def wp(lx, ly, lz):
            return hp + right * (lx * sc) + fwd * (ly * sc) + up * (lz * sc)

        # Angular fierce dragon skull: broad cheek-jowls, ridged brow, long narrow upper jaw + hinged open lower jaw!
        clay.metablob(wp(0.0,  0.00,  0.03), 0.128 * sc, sx=0.88, sy=1.22, sz=0.82, rot=rm)
        # Prominent twin bony dragon brow crests
        for sgn in (-1.0, 1.0):
            clay.loft_tube([wp(sgn * 0.06, -0.04, 0.09), wp(sgn * 0.05, 0.14, 0.075)], lambda t: (0.042 * (1 - 0.35 * t)) * sc, segs=7)
            clay.metablob(wp(sgn * 0.09, -0.02, -0.02), 0.068 * sc, sx=0.75, sy=1.15, sz=0.85, rot=rm)  # jaw muscle jowls
        # Tapered reptilian upper snout & flared nostril ridge
        clay.loft_tube([wp(0, 0.06, 0.055), wp(0, 0.24, 0.042), wp(0, 0.34, 0.035)],
                       lambda t: (0.088 * (1.0 - 0.48 * t)) * sc, segs=10, ellip=(1.15, 0.68))
        # Hinged open roaring lower mandible!
        clay.loft_tube([wp(0, 0.02, -0.04), wp(0, 0.18, -0.095), wp(0, 0.30, -0.115)],
                       lambda t: (0.068 * (1.0 - 0.52 * t)) * sc, segs=8, ellip=(1.05, 0.58))

        head_details.append((neck_pts, hp, fwd, right, up, sc))
        m_orig = wp(0.0, 0.28, -0.02)
        hydra_jets.append(([round(m_orig.x, 4), round(m_orig.y, 4), round(m_orig.z, 4)],
                           [round(fwd.x, 4), round(fwd.y, 4), round(fwd.z, 4)]))

    # FUSE ENTIRE 5-HEADED HYDRA VIA VOXEL REMESH + SHARP SCALY BRONZE DISPLACEMENT!
    voxel_fuse_into_builder(
        clay, builder, "hydra_bronze",
        voxel_size=0.023,
        smooth_iters=3,
        smooth_factor=0.52,
        decimate_ratio=0.26,
        displace={"type": 'VORONOI', "scale": 0.065, "depth": 2, "strength": 0.018},
    )

    # Crisp non-remeshed dragon horns, serrated dorsal fin spines, roaring fangs & dark maws!
    for neck_pts, hp, fwd, right, up, sc in head_details:
        def wp(lx, ly, lz):
            return hp + right * (lx * sc) + fwd * (ly * sc) + up * (lz * sc)
        # Serrated dorsal crest spikes running up the back of each sinuous neck!
        for i in range(2, len(neck_pts) - 1, 2):
            sp = neck_pts[i]
            tang = (neck_pts[min(len(neck_pts) - 1, i + 1)] - neck_pts[max(0, i - 1)]).normalized()
            up_n = (Vector((0, 0, 1)) - tang * tang.z)
            up_n = up_n.normalized() if up_n.length > 0.1 else Vector((0, 1, 0))
            builder.tube("hydra_bronze", [sp + up_n * (0.06 * sc), sp + up_n * (0.17 * sc) - tang * (0.04 * sc)],
                         radius=lambda t: (0.032 * (1 - 0.85 * t)) * sc, segs=5)
        # Swept-back curved twin dragon horns, cheek spines, golden eyes & needle fangs!
        for sgn in (-1.0, 1.0):
            builder.tube("hydra_bronze", [wp(sgn * 0.06, -0.02, 0.09), wp(sgn * 0.14, -0.14, 0.20), wp(sgn * 0.18, -0.26, 0.25)],
                         radius=lambda t: (0.030 * (1 - 0.82 * t)) * sc, segs=6)
            builder.tube("hydra_bronze", [wp(sgn * 0.09, -0.02, 0.01), wp(sgn * 0.19, -0.15, -0.02)],
                         radius=lambda t: (0.024 * (1 - 0.80 * t)) * sc, segs=5)
            builder.sphere("brass_bright", *wp(sgn * 0.072, 0.08, 0.065), 0.022 * sc, segs=7, rings=5)
            # Upper & lower razor fangs!
            for fy_l in (0.19, 0.27):
                builder.tube("brass_aged", [wp(sgn * 0.044, fy_l, 0.025), wp(sgn * 0.040, fy_l + 0.01, -0.030)],
                             radius=lambda t: (0.011 * (1 - 0.85 * t)) * sc, segs=4)
                builder.tube("brass_aged", [wp(sgn * 0.038, fy_l - 0.02, -0.088), wp(sgn * 0.036, fy_l - 0.01, -0.045)],
                             radius=lambda t: (0.009 * (1 - 0.85 * t)) * sc, segs=4)

    return hydra_jets


def sculpt_gargoyle_spout(builder, gx, gy, gz, yaw=0.0, scale=1.0):
    """Sculpted carved-stone roaring sea-gargoyle water spout for Neverland fountain rim."""
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    def tp(lx, ly, lz):
        return Vector((gx, gy, gz)) + rm @ Vector((lx * scale, ly * scale, lz * scale))

    # Molded architectural keystone mount block
    builder.box("granite_carved", gx, gy, gz, 0.34 * scale, 0.36 * scale, 0.54 * scale, rot=(0, 0, yaw), bevel=0.018)
    clay = ClayArmature()
    # Fierce snarling sea-demon skull projecting radially outward along +X local!
    clay.metablob(tp(0.14, 0.0, 0.08), 0.145 * scale, sx=0.95, sy=1.18, sz=1.15, rot=(0, 0, yaw))
    # Heavy horned brow ridges & snarling cheekbones
    for sgn in (-1.0, 1.0):
        clay.loft_tube([tp(0.10, sgn * 0.07, 0.18), tp(0.16, sgn * 0.14, 0.25), tp(0.08, sgn * 0.18, 0.30)],
                       lambda t: (0.044 * (1 - 0.65 * t)) * scale, segs=6)
        clay.metablob(tp(0.18, sgn * 0.10, 0.04), 0.068 * scale)
        # Flanking carved stone scroll fins
        clay.loft_tube([tp(0.06, sgn * 0.16, 0.14), tp(0.12, sgn * 0.20, 0.02), tp(0.08, sgn * 0.16, -0.10)],
                       lambda t: 0.042 * scale, segs=6)
    # Flared upper snout + gaping lower chin framing water spout orifice
    clay.metablob(tp(0.24, 0.0, 0.08), 0.075 * scale, sx=0.9, sy=1.1, sz=0.62, rot=(0, 0, yaw))
    clay.metablob(tp(0.22, 0.0, -0.07), 0.068 * scale, sx=0.95, sy=0.95, sz=0.60, rot=(0, 0, yaw))
    voxel_fuse_into_builder(clay, builder, "granite_carved", voxel_size=0.018 * scale, smooth_iters=5, decimate_ratio=0.35)
    # Recessed dark roaring water spout throat & small stone fangs
    builder.cyl("void_dark", *tp(0.24, 0.0, 0.01), 0.058 * scale, 0.058 * scale, 0.10 * scale, segs=8, rot=(0, math.pi * 0.5, yaw))
    for sgn in (-1.0, 1.0):
        builder.sphere("void_dark", *tp(0.24, sgn * 0.062, 0.115), 0.022 * scale, segs=6, rings=4)


# ===========================================================================
# HERO SCULPTURES 4: ORGANIC VOXEL-SCULPTED WINTER WILDLIFE (EDEN!)
# (Zero primitive balls! Seamless sculpted Bear Statue + Articulated Bears, Wolves, Hares & Bullfinches!)
# ===========================================================================
def sculpt_organic_bear_mesh(builder, mk, cx, cy, z0, yaw=0.0, scale=1.0, include_legs=True, snow_cap=False):
    """True continuous voxel-remeshed Grizzly Bear sculpture (ZERO ball seams!).
    When `include_legs=False`, exports seamless bear torso+neck+head+ears centered at local origin for live walking!
    """
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    def tp(lx, ly, lz):
        return Vector((cx, cy, z0)) + rm @ Vector((lx * scale, ly * scale, lz * scale))

    clay = ClayArmature()
    # Continuous arched spinal torso loft (rump -> barrel ribcage -> iconic grizzly shoulder hump -> thick neck -> wedge skull!)
    spine = clay.catmull_open([
        tp(0,  0.46, 0.56),  # rounded rump
        tp(0,  0.14, 0.58),  # deep lumbar
        tp(0, -0.18, 0.68),  # high grizzly shoulder hump!
        tp(0, -0.44, 0.65),  # thick muscular neck
        tp(0, -0.62, 0.66),  # broad cranial brow
        tp(0, -0.82, 0.59),  # tapered grizzly muzzle!
    ], subdiv=5)
    def bear_rad(t):
        if t < 0.25: return (0.24 + 0.34 * t) * scale
        if t < 0.55: return (0.33 + 0.04 * math.sin((t - 0.25) * math.pi / 0.30)) * scale
        if t < 0.78: return (0.31 - 0.42 * (t - 0.55)) * scale
        return max(0.068, 0.21 - 0.56 * (t - 0.78)) * scale
    clay.loft_tube(spine, bear_rad, segs=14, ellip=(0.90, 1.05))
    # Deep hanging belly chest & sculpted cheek jowls + prominent round grizzly ears + stub tail!
    clay.metablob(tp(0, -0.06, 0.48), 0.28 * scale, sx=0.90, sy=1.32, sz=0.76, rot=(0, 0, yaw))
    clay.metablob(tp(0, -0.60, 0.62), 0.165 * scale, sx=1.18, sy=0.95, sz=0.82, rot=(0, 0, yaw))  # broad grizzly skull/cheeks
    clay.metablob(tp(0, -0.78, 0.62), 0.105 * scale, sx=0.88, sy=1.18, sz=0.78, rot=(0, 0, yaw))  # defined grizzly muzzle bridge
    clay.metablob(tp(0, -0.74, 0.52), 0.082 * scale, sx=0.85, sy=1.10, sz=0.62, rot=(0, 0, yaw))  # lower jaw
    clay.metablob(tp(0,  0.54, 0.53), 0.068 * scale)
    for sgn in (-1.0, 1.0):
        # Prominent proud rounded grizzly ears (NEVER melted away!)
        clay.metablob(tp(sgn * 0.145, -0.57, 0.83), 0.078 * scale, sx=0.95, sy=0.62, sz=1.02, rot=(0, 0, yaw))
        # Defined brow ridge above eyes
        clay.metablob(tp(sgn * 0.075, -0.68, 0.72), 0.052 * scale, sx=1.1, sy=0.85, sz=0.68, rot=(0, 0, yaw))

    if include_legs:
        for sgn in (-1.0, 1.0):
            # Anatomically bent heavy forelegs (shoulder -> elbow -> wrist -> wide clawed paw)
            fl = clay.catmull_open([tp(sgn * 0.21, -0.24, 0.58), tp(sgn * 0.20, -0.22, 0.34),
                                    tp(sgn * 0.20, -0.26, 0.14), tp(sgn * 0.20, -0.34, 0.06)], subdiv=4)
            clay.loft_tube(fl, lambda t: (0.142 - 0.042 * t) * scale, segs=10)
            # Muscular bent hind legs (hip -> knee -> angled hock -> planted paw)
            hl = clay.catmull_open([tp(sgn * 0.20, 0.34, 0.56), tp(sgn * 0.21, 0.28, 0.32),
                                    tp(sgn * 0.20, 0.38, 0.16), tp(sgn * 0.20, 0.30, 0.06)], subdiv=4)
            clay.loft_tube(hl, lambda t: (0.155 - 0.052 * t) * scale, segs=10)

    voxel_fuse_into_builder(
        clay, builder, mk,
        voxel_size=0.019 * scale,
        smooth_iters=2,
        smooth_factor=0.48,
        decimate_ratio=0.25,
        displace={"type": 'DISTORTED_NOISE', "scale": 0.085, "depth": 2, "strength": 0.011 * scale},
    )
    # Crisp dark nose tip & clearly visible glossy dark eyes!
    builder.sphere("void_dark", *tp(0.0, -0.90, 0.61), 0.044 * scale, segs=8, rings=6)
    for sgn in (-1.0, 1.0):
        builder.sphere("void_dark", *tp(sgn * 0.095, -0.74, 0.69), 0.028 * scale, segs=7, rings=5)
    if snow_cap:
        # Soft FLAT snow dusting resting horizontally across the bear statue's broad shoulders (ZERO shark fin!)
        snow_clay = ClayArmature()
        snow_clay.metablob(tp(0.0, -0.14, 0.88), 0.24 * scale, sx=0.98, sy=1.65, sz=0.20, rot=(0, 0, yaw))
        snow_clay.metablob(tp(0.0,  0.18, 0.81), 0.21 * scale, sx=0.92, sy=1.18, sz=0.18, rot=(0, 0, yaw))
        voxel_fuse_into_builder(snow_clay, builder, "snow_crisp", voxel_size=0.022 * scale, smooth_iters=3, decimate_ratio=0.35)


def sculpt_organic_bear_leg(builder, mk, scale=1.0, yaw=0.0):
    """Single voxel-sculpted heavy furry bear leg with hip pivot at (0,0,0), extending down to Z=-0.43."""
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    def tp(x, y, z):
        return rm @ Vector((x * scale, y * scale, z * scale))
    clay = ClayArmature()
    pts = clay.catmull_open([tp(0, 0, 0.02), tp(0, 0.02, -0.18), tp(0, -0.02, -0.36), tp(0, -0.10, -0.43)], subdiv=4)
    clay.loft_tube(pts, lambda t: (0.138 - 0.038 * t) * scale, segs=10)
    voxel_fuse_into_builder(clay, builder, mk, voxel_size=0.020 * scale, smooth_iters=5, decimate_ratio=0.32)


def sculpt_organic_wolf_mesh(builder, cx, cy, z0, yaw=0.0, scale=1.0, include_legs=True):
    """True continuous voxel-sculpted Athletic Silver-Charcoal Timber Wolf (ZERO balls!)
    with high-contrast dark slate dorsal saddle & pale cream-silver belly/muzzle so it pops on snow!
    """
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    rm_inv = rm.inverted()
    origin = Vector((cx, cy, z0))
    def tp(lx, ly, lz):
        return origin + rm @ Vector((lx * scale, ly * scale, lz * scale))

    clay = ClayArmature()
    # Sleek athletic canine spine: tucked agile waist -> deep chest -> proud arching neck -> sharp wolf muzzle!
    spine = clay.catmull_open([
        tp(0,  0.34, 0.44),  # lean haunches
        tp(0,  0.10, 0.43),  # tucked athletic waist
        tp(0, -0.16, 0.48),  # deep wolf ribcage & mane ruff
        tp(0, -0.34, 0.58),  # proud neck
        tp(0, -0.46, 0.62),  # angular cranium
        tp(0, -0.66, 0.56),  # long narrow pointed wolf snout!
    ], subdiv=5)
    def wolf_rad(t):
        if t < 0.28: return (0.145 - 0.02 * t) * scale
        if t < 0.55: return (0.135 + 0.055 * math.sin((t - 0.28) * math.pi / 0.27)) * scale
        if t < 0.78: return (0.145 - 0.14 * (t - 0.55)) * scale
        return max(0.038, 0.115 - 0.36 * (t - 0.78)) * scale
    clay.loft_tube(spine, wolf_rad, segs=12, ellip=(0.82, 1.08))
    # Fluffy wolf cheek ruff, full sculptural alert pointed ears & lush sweeping plumed tail!
    clay.metablob(tp(0, -0.26, 0.50), 0.155 * scale, sx=0.98, sy=1.12, sz=1.05, rot=(0, 0, yaw))
    for sgn in (-1.0, 1.0):
        clay.loft_tube([tp(sgn * 0.068, -0.44, 0.68), tp(sgn * 0.092, -0.45, 0.84)], lambda t: (0.048 * (1 - 0.68 * t)) * scale, segs=8)
    tail = clay.catmull_open([tp(0, 0.34, 0.46), tp(0, 0.52, 0.42), tp(0, 0.68, 0.32), tp(0, 0.78, 0.24)], subdiv=4)
    clay.loft_tube(tail, lambda t: (0.045 + 0.055 * math.sin(t * math.pi * 0.85) - 0.03 * t) * scale, segs=9)

    if include_legs:
        for sgn in (-1.0, 1.0):
            fl = clay.catmull_open([tp(sgn * 0.10, -0.20, 0.44), tp(sgn * 0.10, -0.18, 0.24),
                                    tp(sgn * 0.10, -0.21, 0.08), tp(sgn * 0.10, -0.26, 0.03)], subdiv=4)
            clay.loft_tube(fl, lambda t: (0.065 - 0.025 * t) * scale, segs=8)
            hl = clay.catmull_open([tp(sgn * 0.10, 0.30, 0.44), tp(sgn * 0.10, 0.24, 0.26),
                                    tp(sgn * 0.10, 0.34, 0.12), tp(sgn * 0.10, 0.28, 0.03)], subdiv=4)
            clay.loft_tube(hl, lambda t: (0.078 - 0.035 * t) * scale, segs=8)

    # Paint realistic high-contrast wolf coat: dark charcoal-slate back/ears/tail tip vs silver-cream belly/cheeks!
    def wolf_coat(world_c):
        loc = (rm_inv @ (world_c - origin)) / scale
        if loc.z > 0.46 or loc.y > 0.55:
            return "wolf_dark"
        return "wolf_fur"

    voxel_fuse_into_builder(
        clay, builder, "wolf_dark",
        voxel_size=0.016 * scale,
        smooth_iters=2,
        smooth_factor=0.46,
        decimate_ratio=0.26,
        displace={"type": 'DISTORTED_NOISE', "scale": 0.08, "depth": 2, "strength": 0.007 * scale},
        mat_override_fn=wolf_coat,
    )
    builder.sphere("void_dark", *tp(0.0, -0.69, 0.56), 0.028 * scale, segs=7, rings=5)
    for sgn in (-1.0, 1.0):
        builder.sphere("void_dark", *tp(sgn * 0.062, -0.52, 0.65), 0.018 * scale, segs=6, rings=4)


def sculpt_organic_wolf_leg(builder, scale=1.0, yaw=0.0):
    """Single voxel-sculpted slender canine wolf leg with pivot at (0,0,0), extending down to Z=-0.40."""
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    def tp(x, y, z):
        return rm @ Vector((x * scale, y * scale, z * scale))
    clay = ClayArmature()
    pts = clay.catmull_open([tp(0, 0, 0.02), tp(0, 0.02, -0.18), tp(0, -0.02, -0.34), tp(0, -0.07, -0.40)], subdiv=4)
    clay.loft_tube(pts, lambda t: (0.064 - 0.024 * t) * scale, segs=8)
    voxel_fuse_into_builder(clay, builder, "wolf_fur", voxel_size=0.016 * scale, smooth_iters=5, decimate_ratio=0.34)


def sculpt_organic_hare(builder, cx, cy, z0, yaw=0.0, scale=1.0):
    """Continuous voxel-sculpted Alpine Snow Hare with arched back, muscular tucked haunches & black-tipped ears!"""
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    rm_inv = rm.inverted()
    origin = Vector((cx, cy, z0))
    def tp(lx, ly, lz):
        return origin + rm @ Vector((lx * scale, ly * scale, lz * scale))

    clay = ClayArmature()
    # Graceful crouched/alert hare spine with distinct head-neck curve + muscular tucked haunches + full sculpted rabbit ears!
    spine = clay.catmull_open([tp(0, 0.18, 0.14), tp(0, 0.04, 0.22), tp(0, -0.09, 0.20), tp(0, -0.17, 0.24), tp(0, -0.24, 0.29), tp(0, -0.32, 0.27)], subdiv=4)
    def hare_rad(t):
        if t < 0.45: return (0.095 + 0.035 * math.sin(t * math.pi / 0.45)) * scale
        if t < 0.65: return (0.078 - 0.018 * math.sin((t - 0.45) * math.pi / 0.20)) * scale  # slender neck!
        return (0.084 * (1.0 - 0.48 * (t - 0.65) / 0.35)) * scale
    clay.loft_tube(spine, hare_rad, segs=10, ellip=(0.82, 1.02))
    clay.metablob(tp(0, 0.22, 0.14), 0.056 * scale)  # fluffy cotton tail
    for sgn in (-1.0, 1.0):
        # Muscular crouched hind haunch & long foot
        clay.loft_tube([tp(sgn * 0.075, 0.10, 0.16), tp(sgn * 0.085, 0.14, 0.05), tp(sgn * 0.080, 0.00, 0.03)],
                       lambda t: (0.068 - 0.032 * t) * scale, segs=8)
        # Slender forepaws
        clay.loft_tube([tp(sgn * 0.052, -0.12, 0.16), tp(sgn * 0.052, -0.16, 0.03)], lambda t: (0.032 - 0.010 * t) * scale, segs=6)
        # Full sculpted upright-swept arctic hare ears (NEVER needle-thin!)
        clay.loft_tube([tp(sgn * 0.042, -0.20, 0.33), tp(sgn * 0.068, -0.13, 0.45), tp(sgn * 0.082, -0.07, 0.53)],
                       lambda t: (0.038 * (1 - 0.42 * t)) * scale, segs=8, ellip=(0.65, 1.25))

    def hare_coat(world_c):
        loc = (rm_inv @ (world_c - origin)) / scale
        if loc.z > 0.465:
            return "void_dark"    # crisp black arctic hare ear tips!
        if loc.y > 0.165:
            return "snow_crisp"   # fluffy white cotton tail!
        return "hare_fur"         # warm alpine winter coat contrasting cleanly with blue-white snow!

    voxel_fuse_into_builder(clay, builder, "hare_fur", voxel_size=0.012 * scale, smooth_iters=2, smooth_factor=0.45, decimate_ratio=0.30, mat_override_fn=hare_coat)
    builder.sphere("void_dark", *tp(0.0, -0.35, 0.27), 0.016 * scale, segs=5, rings=4)
    for sgn in (-1.0, 1.0):
        builder.sphere("void_dark", *tp(sgn * 0.056, -0.26, 0.30), 0.019 * scale, segs=6, rings=4)


def sculpt_organic_bullfinch(builder, cx, cy, z0, yaw=0.0, scale=1.0):
    """Continuous sculpted plump Crimson Bullfinch (снігур) with black head cap, crimson breast & grey mantle!"""
    rm = Euler((0, 0, yaw), 'XYZ').to_matrix()
    rm_inv = rm.inverted()
    origin = Vector((cx, cy, z0))
    def tp(lx, ly, lz):
        return origin + rm @ Vector((lx * scale, ly * scale, lz * scale))

    clay = ClayArmature()
    body = clay.catmull_open([tp(0, 0.14, 0.04), tp(0, 0.02, 0.08), tp(0, -0.07, 0.10), tp(0, -0.13, 0.12)], subdiv=4)
    clay.loft_tube(body, lambda t: (0.045 + 0.044 * math.sin(t * math.pi * 0.92)) * scale, segs=10)
    # Conical finch beak + slender tail feathers
    clay.loft_tube([tp(0, -0.12, 0.12), tp(0, -0.19, 0.11)], lambda t: (0.026 * (1 - 0.85 * t)) * scale, segs=6)
    clay.loft_tube([tp(0, 0.12, 0.05), tp(0, 0.26, 0.01)], lambda t: (0.026 * (1 - 0.45 * t)) * scale, segs=6, ellip=(1.4, 0.35))

    def bird_plumage(world_c):
        loc = (rm_inv @ (world_c - origin)) / scale
        if (loc.y < -0.08 and loc.z > 0.105) or loc.y < -0.13 or loc.y > 0.12:
            return "void_dark"      # black crown cap, beak & black tail!
        if loc.z > 0.095:
            return "wolf_fur"       # crisp silver-grey winter mantle!
        return "bullfinch_red"      # bright crimson breast & throat!

    voxel_fuse_into_builder(clay, builder, "bullfinch_red", voxel_size=0.010 * scale, smooth_iters=2, smooth_factor=0.45, decimate_ratio=0.35, mat_override_fn=bird_plumage)
