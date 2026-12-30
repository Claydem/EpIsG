"""
Immaculate Island — Cycles 3D HUD v2 Sculpted Brass Ornaments Baker (Blender 5.3+)
Renders 5 museum-grade transparent-alpha 3D metallic UI ornaments matching the
Civ VI x Frostpunk x Cult of the Lamb HUD & Modal Redesign concepts:
  1. hud-astrolabe-bezel.png   (512x512) — 24h Sun/Moon astrolabe dial & 8-point compass rose
  2. hud-compass-bezel.png     (512x512) — Hollow circular nautical compass bezel for TacticalMinimap
  3. hud-medallion-ring.png    (256x256) — Hollow beveled brass medallion ring for KPIs & buttons
  4. hud-filigree-scroll.png   (384x160) — Delicate 3D tapered brass Victorian/Frostpunk scroll wing
  5. hud-daily-wax-medallion.png (256x256) — Brass-rimmed cream parchment disc + 3D crimson wax seal

Outputs PNGs (then converted to WebP) into: game/public/art/ui/
Run headless:
  "D:\\Blender Foundation\\Blender 5.3\\blender.exe" --background -t 4 --python assets/blender/bake_hud_v2_ornaments.py
"""
import math
import os
import sys
import time
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bake_ui_kit as kit

ROOT_DIR = r"d:\Володимир Воловик\EpIslG"
OUT_DIR = os.path.join(ROOT_DIR, "game", "public", "art", "ui")
os.makedirs(OUT_DIR, exist_ok=True)


def make_parchment_material():
    mat = bpy.data.materials.new("WarmParchmentDisc")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')

    # Subtle radial warm vignette + fine paper grain
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'QUADRATIC_SPHERE'
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.15, 1.15, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 26.0
    noise.inputs['Detail'].default_value = 8.0
    noise.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])

    mix_val = nt.nodes.new('ShaderNodeMath')
    mix_val.operation = 'MULTIPLY_ADD'
    mix_val.inputs[1].default_value = 0.16
    nt.links.new(noise.outputs['Fac'], mix_val.inputs[0])
    nt.links.new(grad.outputs['Fac'], mix_val.inputs[2])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.10
    ramp.color_ramp.elements[0].color = (0.58, 0.48, 0.34, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (0.86, 0.78, 0.62, 1.0)
    nt.links.new(mix_val.outputs['Value'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.78

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.045
    bump.inputs['Distance'].default_value = 0.002
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_cobalt_enamel_material():
    return kit.make_metal_material(
        "CobaltEnamel", (0.014, 0.036, 0.068), (0.036, 0.075, 0.125),
        metallic=0.35, rough_min=0.16, rough_max=0.28,
        brush_scale=(12.0, 12.0, 12.0), bump_strength=0.012, coat=0.82,
    )


def add_annulus(name, r_in, r_out, z0, z1, mat, segs=96, bevel=0.008, bevel_segs=3):
    """Crisp circular hollow 3D ring."""
    bm = bmesh.new()
    ob, ib, ot, it = [], [], [], []
    for i in range(segs):
        a = (i / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new((ca * r_out, sa * r_out, z0)))
        ib.append(bm.verts.new((ca * r_in, sa * r_in, z0)))
        ot.append(bm.verts.new((ca * r_out, sa * r_out, z1)))
        it.append(bm.verts.new((ca * r_in, sa * r_in, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([ot[i], ot[j], it[j], it[i]])
        bm.faces.new([ob[j], ob[i], ib[i], ib[j]])
        bm.faces.new([ob[i], ob[j], ot[j], ot[i]])
        bm.faces.new([ib[j], ib[i], it[i], it[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.link_mesh_obj(name, bm, mat, smooth=True, bevel_width=bevel, bevel_segs=bevel_segs)


def add_disc(name, r, z0, z1, mat, segs=96, bevel=0.005):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r, radius2=r, depth=z1 - z0,
    )
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0.0, 0.0, (z0 + z1) * 0.5))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.link_mesh_obj(name, bm, mat, smooth=True, bevel_width=bevel, bevel_segs=2)


def add_radial_ticks(name, count, r0, r1, w_minor, w_major, major_step, z0, z1, mat):
    bm = bmesh.new()
    for i in range(count):
        a = (i / count) * math.tau
        is_major = (i % major_step == 0)
        w = w_major if is_major else w_minor
        ri = (r0 - 0.025) if is_major else r0
        ro = r1
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa * w * 0.5, ca * w * 0.5
        pts = [
            (ca * ri - nx, sa * ri - ny),
            (ca * ro - nx, sa * ro - ny),
            (ca * ro + nx, sa * ro + ny),
            (ca * ri + nx, sa * ri + ny),
        ]
        bot = [bm.verts.new((x, y, z0)) for (x, y) in pts]
        top = [bm.verts.new((x, y, z1)) for (x, y) in pts]
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([bot[k], bot[kn], top[kn], top[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.link_mesh_obj(name, bm, mat, smooth=False, bevel_width=0.0025, bevel_segs=2)


def add_compass_star(name, r_major, r_minor, r_inner, z_base, z_peak, mat_a, mat_b):
    """Faceted 3D 8-point nautical compass rose with contrasting metallic halves."""
    # Build two separate meshes for alternating bright/dark facets (authentic nautical engraving!)
    bm_a = bmesh.new()
    bm_b = bmesh.new()
    for i in range(8):
        a_tip = (i / 8.0) * math.tau + math.pi * 0.5
        a_prev = a_tip - math.pi / 8.0
        a_next = a_tip + math.pi / 8.0
        rt = r_major if i % 2 == 0 else r_minor
        tip = Vector((math.cos(a_tip) * rt, math.sin(a_tip) * rt, z_base + 0.006))
        p_l = Vector((math.cos(a_prev) * r_inner, math.sin(a_prev) * r_inner, z_base + 0.004))
        p_r = Vector((math.cos(a_next) * r_inner, math.sin(a_next) * r_inner, z_base + 0.004))
        ctr = Vector((0.0, 0.0, z_peak if i % 2 == 0 else z_peak * 0.85))
        # Left facet -> bright brass
        va = [bm_a.verts.new(ctr), bm_a.verts.new(p_l), bm_a.verts.new(tip)]
        bm_a.faces.new(va)
        # Right facet -> aged dark brass
        vb = [bm_b.verts.new(ctr), bm_b.verts.new(tip), bm_b.verts.new(p_r)]
        bm_b.faces.new(vb)
    bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    kit.link_mesh_obj(name + "_Bright", bm_a, mat_a, smooth=False)
    kit.link_mesh_obj(name + "_Dark", bm_b, mat_b, smooth=False)


def add_diamond_lug(name, cx, cy, angle, sx, sy, z0, z1, mat):
    ca, sa = math.cos(angle), math.sin(angle)
    local = [(0, sy), (sx, 0), (0, -sy), (-sx, 0)]
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in local]
    return kit.add_extruded_poly(name, pts, z0, z1, mat, bevel=0.004, segs=2)


def add_tube_curve(name, points_3d, radii, mat, radial_segs=14):
    """Smooth tapered 3D sculpted brass filigree tube along a list of 3D points."""
    bm = bmesh.new()
    rings = []
    n = len(points_3d)
    for i, (pt, rad) in enumerate(zip(points_3d, radii)):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points_3d[1]) - p).normalized()
        elif i == n - 1:
            tangent = (p - Vector(points_3d[n - 2])).normalized()
        else:
            tangent = (Vector(points_3d[i + 1]) - Vector(points_3d[i - 1])).normalized()
        # Local frame in XY + Z
        up = Vector((0.0, 0.0, 1.0))
        side = tangent.cross(up)
        if side.length < 1e-5:
            side = Vector((1.0, 0.0, 0.0))
        else:
            side.normalize()
        normal = side.cross(tangent).normalized()
        ring = []
        for s in range(radial_segs):
            ang = (s / radial_segs) * math.tau
            # Slight vertical flattening (1.0 horizontal, 0.72 vertical) for engraved relief look
            offset = side * (math.cos(ang) * rad) + normal * (math.sin(ang) * rad * 0.72)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])
    # Cap ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.link_mesh_obj(name, bm, mat, smooth=True)


def render_asset(scene, cam, filename, res_x, res_y, ortho_scale=2.0):
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    cam.data.ortho_scale = ortho_scale
    out_path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[OK] {filename} ({res_x}x{res_y}) in {time.time() - t0:.1f}s")


# ---------------------------------------------------------------------------
# Asset 1: hud-astrolabe-bezel.png (512x512)
# ---------------------------------------------------------------------------
def bake_astrolabe():
    kit.clear_scene()
    scene, cam = kit.setup_cycles_scene(samples=36)
    mats = kit.build_materials()
    cobalt = make_cobalt_enamel_material()

    # Recessed cobalt enamel dial backplate
    add_disc("DialFace", 0.84, 0.0, 0.025, cobalt, segs=96, bevel=0.002)
    # Subtle warm gold-tinted day upper arc & dark indigo night lower arc inlay ring
    add_annulus("OuterBezelMain", 0.80, 0.94, 0.0, 0.075, mats['brass_main'], segs=96, bevel=0.011, bevel_segs=3)
    add_annulus("OuterBezelGroove", 0.845, 0.895, 0.052, 0.082, mats['brass_dark'], segs=96, bevel=0.004, bevel_segs=2)
    add_annulus("OuterRimBright", 0.915, 0.955, 0.015, 0.068, mats['brass_bright'], segs=96, bevel=0.008, bevel_segs=3)
    add_annulus("InnerLip", 0.765, 0.805, 0.015, 0.058, mats['brass_bright'], segs=96, bevel=0.006, bevel_segs=2)

    # Inner astrolabe graduation ring + delicate concentric orbit circle
    add_annulus("InnerTrack", 0.56, 0.585, 0.022, 0.042, mats['brass_main'], segs=96, bevel=0.003, bevel_segs=2)
    add_annulus("InnerMicroRing", 0.36, 0.374, 0.022, 0.036, mats['brass_dark'], segs=72, bevel=0.002, bevel_segs=2)

    # 24h metallic ticks around outer dial track
    add_radial_ticks("Ticks24", 24, 0.65, 0.755, 0.014, 0.026, 6, 0.024, 0.046, mats['brass_bright'])
    # 48 micro graduation marks on outer bevel
    add_radial_ticks("MicroTicks", 48, 0.812, 0.842, 0.009, 0.016, 4, 0.068, 0.084, mats['brass_bright'])

    # Faceted 3D 8-point nautical compass rose at center
    add_compass_star("CompassRose", 0.52, 0.34, 0.135, 0.025, 0.088, mats['brass_bright'], mats['brass_dark'])
    # Center boss rivet
    kit.add_rivet("CenterBoss", 0.0, 0.0, 0.060, 0.072, 0.040, mats['brass_bright'])

    # 4 cardinal diamond lugs + rivets on outer bezel
    for i in range(4):
        a = i * math.pi * 0.5
        cx, cy = math.cos(a) * 0.905, math.sin(a) * 0.905
        add_diamond_lug(f"CardinalLug_{i}", cx, cy, a, 0.036, 0.056, 0.050, 0.095, mats['brass_bright'])
        kit.add_rivet(f"CardinalRivet_{i}", math.cos(a + math.pi/4) * 0.872, math.sin(a + math.pi/4) * 0.872, 0.065, 0.024, 0.018, mats['brass_bright'])

    render_asset(scene, cam, "hud-astrolabe-bezel.png", 512, 512, ortho_scale=2.04)


# ---------------------------------------------------------------------------
# Asset 2: hud-compass-bezel.png (512x512, hollow center r < 0.76)
# ---------------------------------------------------------------------------
def bake_compass_bezel():
    kit.clear_scene()
    scene, cam = kit.setup_cycles_scene(samples=36)
    mats = kit.build_materials()

    # Main stepped hollow brass ring (transparent center for live minimap canvas!)
    add_annulus("CompassBase", 0.765, 0.935, 0.0, 0.072, mats['brass_main'], segs=96, bevel=0.010, bevel_segs=3)
    add_annulus("CompassDarkChannel", 0.815, 0.885, 0.052, 0.076, mats['gunmetal_trim'], segs=96, bevel=0.004, bevel_segs=2)
    add_annulus("CompassOuterLip", 0.895, 0.948, 0.012, 0.082, mats['brass_bright'], segs=96, bevel=0.008, bevel_segs=3)
    add_annulus("CompassInnerLip", 0.760, 0.808, 0.015, 0.084, mats['brass_bright'], segs=96, bevel=0.007, bevel_segs=3)

    # 36 compass degree ticks along the dark channel
    add_radial_ticks("CompassTicks", 36, 0.812, 0.888, 0.010, 0.020, 9, 0.068, 0.088, mats['brass_bright'])

    # 4 cardinal raised arrow/diamond lugs protruding gently inward & outward
    for i in range(4):
        a = i * math.pi * 0.5
        cx, cy = math.cos(a) * 0.855, math.sin(a) * 0.855
        add_diamond_lug(f"CompCard_{i}", cx, cy, a, 0.044, 0.072, 0.055, 0.105, mats['brass_bright'])
        # Diagonal rivets
        da = a + math.pi * 0.25
        kit.add_rivet(f"CompRiv_{i}", math.cos(da) * 0.850, math.sin(da) * 0.850, 0.070, 0.025, 0.020, mats['brass_bright'])

    render_asset(scene, cam, "hud-compass-bezel.png", 512, 512, ortho_scale=2.04)


# ---------------------------------------------------------------------------
# Asset 3: hud-medallion-ring.png (256x256, hollow center r < 0.73)
# ---------------------------------------------------------------------------
def bake_medallion_ring():
    kit.clear_scene()
    scene, cam = kit.setup_cycles_scene(samples=32)
    mats = kit.build_materials()

    add_annulus("MedOuter", 0.74, 0.94, 0.0, 0.078, mats['brass_main'], segs=80, bevel=0.012, bevel_segs=3)
    add_annulus("MedGroove", 0.805, 0.875, 0.055, 0.080, mats['brass_dark'], segs=80, bevel=0.004, bevel_segs=2)
    add_annulus("MedInnerLip", 0.735, 0.795, 0.015, 0.090, mats['brass_bright'], segs=80, bevel=0.008, bevel_segs=3)
    add_annulus("MedOuterRim", 0.895, 0.952, 0.015, 0.086, mats['brass_bright'], segs=80, bevel=0.008, bevel_segs=3)

    # 4 delicate cardinal micro-studs
    for i in range(4):
        a = i * math.pi * 0.5
        add_diamond_lug(f"MedStud_{i}", math.cos(a) * 0.842, math.sin(a) * 0.842, a, 0.032, 0.048, 0.065, 0.105, mats['brass_bright'])

    render_asset(scene, cam, "hud-medallion-ring.png", 256, 256, ortho_scale=2.04)


# ---------------------------------------------------------------------------
# Asset 4: hud-filigree-scroll.png (384x160, Victorian/Frostpunk brass flourish)
# ---------------------------------------------------------------------------
def bake_filigree_scroll():
    kit.clear_scene()
    scene, cam = kit.setup_cycles_scene(samples=36)
    mats = kit.build_materials()

    # Right-pointing delicate tapered S-scroll + upper spiral tendril + lower curl
    # Fits within X in [-0.95, +0.95], Y in [-0.38, +0.38] (aspect 2.4:1 -> 384x160)
    def sample_spiral(cx, cy, r_start, r_end, a_start, a_end, steps, rad_start, rad_end, z_base=0.03):
        pts, rads = [], []
        for i in range(steps):
            t = i / (steps - 1)
            a = a_start + (a_end - a_start) * t
            r = r_start + (r_end - r_start) * t
            z = z_base + 0.012 * math.sin(t * math.pi)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r, z))
            rads.append(rad_start + (rad_end - rad_start) * t)
        return pts, rads

    # Main sweeping spine (left anchor -> graceful double S-curve tapering to right tip)
    spine_pts, spine_r = [], []
    steps = 56
    for i in range(steps):
        t = i / (steps - 1)
        x = -0.88 + 1.72 * t
        y = 0.05 * math.sin(t * math.tau) - 0.08 * (1.0 - t) * math.sin(t * math.pi)
        z = 0.032 + 0.014 * (1.0 - t)
        r = 0.034 * (1.0 - 0.68 * t) + 0.008 * math.sin(t * math.pi)
        spine_pts.append((x, y, z))
        spine_r.append(r)
    add_tube_curve("MainSpine", spine_pts, spine_r, mats['brass_bright'], radial_segs=14)

    # Upper sweeping curl spiraling inward (compact vertical fit inside 384x160 frame)
    up_pts, up_r = sample_spiral(
        cx=-0.28, cy=0.06, r_start=0.28, r_end=0.040,
        a_start=math.radians(190), a_end=math.radians(-165),
        steps=44, rad_start=0.025, rad_end=0.010, z_base=0.028,
    )
    add_tube_curve("UpperScroll", up_pts, up_r, mats['brass_main'], radial_segs=12)

    # Lower delicate counter-curl
    lo_pts, lo_r = sample_spiral(
        cx=0.18, cy=-0.07, r_start=0.25, r_end=0.036,
        a_start=math.radians(150), a_end=math.radians(480),
        steps=40, rad_start=0.022, rad_end=0.009, z_base=0.026,
    )
    add_tube_curve("LowerScroll", lo_pts, lo_r, mats['brass_bright'], radial_segs=12)

    # Right tip fleur curl
    tip_pts, tip_r = sample_spiral(
        cx=0.66, cy=0.05, r_start=0.16, r_end=0.028,
        a_start=math.radians(-145), a_end=math.radians(155),
        steps=32, rad_start=0.019, rad_end=0.008, z_base=0.025,
    )
    add_tube_curve("TipScroll", tip_pts, tip_r, mats['brass_main'], radial_segs=12)

    # Left anchor diamond clasp + pearl rivet
    add_diamond_lug("AnchorClasp", -0.82, 0.0, 0.0, 0.10, 0.078, 0.010, 0.068, mats['brass_bright'])
    kit.add_rivet("AnchorPearl", -0.82, 0.0, 0.055, 0.036, 0.026, mats['brass_bright'])
    kit.add_rivet("MidPearl", -0.28, 0.06, 0.026, 0.025, 0.020, mats['brass_bright'])

    render_asset(scene, cam, "hud-filigree-scroll.png", 384, 160, ortho_scale=2.24)


# ---------------------------------------------------------------------------
# Asset 5: hud-daily-wax-medallion.png (256x256, Parchment + 3D Crimson Wax Seal)
# ---------------------------------------------------------------------------
def bake_daily_wax_medallion():
    kit.clear_scene()
    scene, cam = kit.setup_cycles_scene(samples=36)
    mats = kit.build_materials()
    parch = make_parchment_material()

    # Warm cream parchment disc inside beveled antique brass rim
    add_disc("ParchmentDisc", 0.78, 0.0, 0.032, parch, segs=80, bevel=0.003)
    add_annulus("DailyBrassOuter", 0.76, 0.94, 0.0, 0.082, mats['brass_main'], segs=80, bevel=0.012, bevel_segs=3)
    add_annulus("DailyBrassGroove", 0.82, 0.88, 0.056, 0.084, mats['brass_dark'], segs=80, bevel=0.004, bevel_segs=2)
    add_annulus("DailyBrassInner", 0.755, 0.808, 0.020, 0.094, mats['brass_bright'], segs=80, bevel=0.007, bevel_segs=3)
    add_annulus("DailyBrassOuterRim", 0.895, 0.952, 0.018, 0.088, mats['brass_bright'], segs=80, bevel=0.007, bevel_segs=3)

    # Physical 3D Crimson Wax Seal sitting at upper parchment crest (y = +0.44)
    # Organic scalloped outer wax rim
    bm = bmesh.new()
    segs = 48
    wax_cx, wax_cy = 0.0, 0.44
    pts = []
    for i in range(segs):
        a = (i / segs) * math.tau
        wobble = 1.0 + 0.075 * math.sin(a * 5.0 + 0.4) + 0.045 * math.cos(a * 9.0 - 0.8)
        r = 0.215 * wobble
        pts.append((wax_cx + math.cos(a) * r, wax_cy + math.sin(a) * r))
    kit.add_extruded_poly("WaxBlobOuter", pts, 0.028, 0.085, mats['crimson_wax'], bevel=0.022, segs=4)

    # Raised inner stamp torus ring
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.145, minor_radius=0.022,
        major_segments=48, minor_segments=14,
        location=(wax_cx, wax_cy, 0.086),
    )
    tor = bpy.context.active_object
    tor.data.materials.append(mats['crimson_wax'])
    for p in tor.data.polygons:
        p.use_smooth = True
    # Tiny wax star/crest emboss at center of seal
    add_diamond_lug("WaxEmboss", wax_cx, wax_cy, 0.0, 0.055, 0.078, 0.072, 0.104, mats['crimson_wax'])

    render_asset(scene, cam, "hud-daily-wax-medallion.png", 256, 256, ortho_scale=2.04)


def main():
    t_all = time.time()
    bake_astrolabe()
    bake_compass_bezel()
    bake_medallion_ring()
    bake_filigree_scroll()
    bake_daily_wax_medallion()
    print(f"[DONE] All 5 HUD v2 Cycles ornaments baked in {time.time() - t_all:.1f}s")


if __name__ == "__main__":
    main()
