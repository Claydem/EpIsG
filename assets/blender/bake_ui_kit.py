"""
Immaculate Island — Cycles 3D Orthographic Metallic & Brass UI Kit Baker (Blender 5.3+)
Renders museum-grade physical 3D beveled antique-brass, gunmetal-slate, crimson wax,
and maritime heraldic UI assets under an orthographic Cycles camera with transparent alpha,
plus mathematically seamless brushed dark gunmetal & 1920s rag newsprint background tiles.

Outputs to: d:\\Володимир Воловик\\EpIslG\\game\\public\\art\\ui\\
Run headless:
  "D:\\Blender Foundation\\Blender 5.3\\blender.exe" --background --python assets/blender/bake_ui_kit.py
"""
import math
import os
import time
import bpy
import bmesh
import numpy as np
from mathutils import Vector

ROOT_DIR = r"d:\Володимир Воловик\EpIslG"
OUT_DIR = os.path.join(ROOT_DIR, "game", "public", "art", "ui")
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Scene & Cycles Studio Rig
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles_scene(samples=32):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 15

    # Cinematic metallic color management (warm brass catchlights without neon clipping)
    try:
        scene.view_settings.view_transform = 'AgX'
        for look in ('AgX - Medium High Contrast', 'AgX - Punchy', 'None'):
            try:
                scene.view_settings.look = look
                break
            except Exception:
                pass
    except Exception:
        scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = -0.35
    scene.view_settings.gamma = 1.0

    # Procedural Studio Reflection Environment (dark moody studio with crisp warm overhead grazing strip!)
    world = bpy.data.worlds.new("UIStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.85

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    # Diagonal studio softbox band across upper-left -> lower-right for crisp bevel speculars
    add_xy = nt.nodes.new('ShaderNodeMath')
    add_xy.operation = 'MULTIPLY_ADD'
    add_xy.inputs[1].default_value = -0.55
    add_z = nt.nodes.new('ShaderNodeMath')
    add_z.operation = 'ADD'

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    elts = ramp.color_ramp.elements
    elts[0].position = 0.0
    elts[0].color = (0.012, 0.024, 0.042, 1.0)
    elts[1].position = 0.58
    elts[1].color = (0.14, 0.15, 0.16, 1.0)
    e2 = ramp.color_ramp.elements.new(0.80)
    e2.color = (0.85, 0.72, 0.48, 1.0)
    e3 = ramp.color_ramp.elements.new(0.96)
    e3.color = (1.35, 1.18, 0.82, 1.0)

    nt.links.new(tex_coord.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['X'], add_xy.inputs[0])
    nt.links.new(sep.outputs['Y'], add_xy.inputs[2])
    nt.links.new(add_xy.outputs['Value'], add_z.inputs[0])
    nt.links.new(sep.outputs['Z'], add_z.inputs[1])
    nt.links.new(add_z.outputs['Value'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Studio Lights: Top-Left Warm Key, Top Grazing Rim, Bottom-Right Cool Slate Fill
    def add_area(name, loc, rot_deg, energy, color, size_x, size_y):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.shape = 'RECTANGLE'
        ld.size = size_x
        ld.size_y = size_y
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    add_area("KeyTopLeft", (-1.9, 1.7, 3.3), (-24, -28, 0), 68.0, (1.0, 0.90, 0.70), 2.5, 2.0)
    add_area("RimTop", (0.0, 2.9, 1.25), (-66, 0, 0), 65.0, (1.0, 0.92, 0.74), 4.0, 0.55)
    add_area("FillBottomRight", (2.2, -2.0, 2.2), (34, 34, 0), 14.0, (0.38, 0.56, 0.76), 2.8, 2.4)

    # Orthographic top-down camera
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 2.0
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.clip_start = 0.05
    cam_data.clip_end = 20.0
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, 0.0, 4.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = cam_obj
    return scene, cam_obj


# ---------------------------------------------------------------------------
# 2. Procedural Metallic, Wax & Enamel PBR Materials
# ---------------------------------------------------------------------------

def make_metal_material(
    name,
    color_a,
    color_b,
    metallic=0.92,
    rough_min=0.22,
    rough_max=0.38,
    brush_scale=(6.0, 85.0, 6.0),
    bump_strength=0.035,
    coat=0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = brush_scale

    noise_brush = nt.nodes.new('ShaderNodeTexNoise')
    noise_brush.inputs['Scale'].default_value = 3.5
    noise_brush.inputs['Detail'].default_value = 8.0
    noise_brush.inputs['Roughness'].default_value = 0.62

    noise_patina = nt.nodes.new('ShaderNodeTexNoise')
    noise_patina.inputs['Scale'].default_value = 4.2
    noise_patina.inputs['Detail'].default_value = 6.0
    noise_patina.inputs['Roughness'].default_value = 0.58

    # Mix brushed color + antique patina variation
    mix_f = nt.nodes.new('ShaderNodeMath')
    mix_f.operation = 'MULTIPLY_ADD'
    mix_f.inputs[1].default_value = 0.55

    col_ramp = nt.nodes.new('ShaderNodeValToRGB')
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = (*color_a, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = (*color_b, 1.0)

    r_map = nt.nodes.new('ShaderNodeMapRange')
    r_map.inputs['From Min'].default_value = 0.2
    r_map.inputs['From Max'].default_value = 0.8
    r_map.inputs['To Min'].default_value = rough_min
    r_map.inputs['To Max'].default_value = rough_max

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_strength
    bump.inputs['Distance'].default_value = 0.002

    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], noise_brush.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], noise_patina.inputs['Vector'])

    nt.links.new(noise_patina.outputs['Fac'], mix_f.inputs[0])
    nt.links.new(noise_brush.outputs['Fac'], mix_f.inputs[2])
    nt.links.new(mix_f.outputs['Value'], col_ramp.inputs['Fac'])
    nt.links.new(col_ramp.outputs['Color'], bsdf.inputs['Base Color'])

    nt.links.new(noise_brush.outputs['Fac'], r_map.inputs['Value'])
    nt.links.new(r_map.outputs['Result'], bsdf.inputs['Roughness'])

    nt.links.new(noise_brush.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    bsdf.inputs['Metallic'].default_value = metallic
    if coat > 0.0 and 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.14
    return mat


def build_materials():
    return {
        'brass_main': make_metal_material(
            "BrassMain", (0.36, 0.24, 0.085), (0.68, 0.49, 0.185),
            metallic=0.95, rough_min=0.22, rough_max=0.36,
            brush_scale=(14.0, 52.0, 14.0), bump_strength=0.036,
        ),
        'brass_bright': make_metal_material(
            "BrassBright", (0.48, 0.34, 0.12), (0.82, 0.62, 0.25),
            metallic=0.96, rough_min=0.18, rough_max=0.30,
            brush_scale=(18.0, 34.0, 18.0), bump_strength=0.025,
        ),
        'brass_button': make_metal_material(
            "BrassButton", (0.34, 0.23, 0.085), (0.56, 0.40, 0.155),
            metallic=0.88, rough_min=0.30, rough_max=0.44,
            brush_scale=(3.0, 75.0, 3.0), bump_strength=0.032,
        ),
        'brass_dark': make_metal_material(
            "BrassDark", (0.18, 0.12, 0.045), (0.32, 0.22, 0.085),
            metallic=0.92, rough_min=0.34, rough_max=0.48,
            brush_scale=(12.0, 45.0, 12.0), bump_strength=0.040,
        ),
        'gunmetal_dark': make_metal_material(
            "GunmetalDark", (0.011, 0.022, 0.032), (0.024, 0.044, 0.060),
            metallic=0.58, rough_min=0.40, rough_max=0.54,
            brush_scale=(3.5, 68.0, 3.5), bump_strength=0.028,
        ),
        'gunmetal_trim': make_metal_material(
            "GunmetalTrim", (0.020, 0.036, 0.052), (0.045, 0.072, 0.095),
            metallic=0.76, rough_min=0.30, rough_max=0.44,
            brush_scale=(10.0, 44.0, 10.0), bump_strength=0.032,
        ),
        'iron_shadow': make_metal_material(
            "IronShadow", (0.006, 0.012, 0.018), (0.016, 0.026, 0.036),
            metallic=0.72, rough_min=0.48, rough_max=0.64,
            brush_scale=(18.0, 18.0, 18.0), bump_strength=0.042,
        ),
        'obsidian': make_metal_material(
            "ObsidianEnamel", (0.006, 0.015, 0.026), (0.016, 0.034, 0.052),
            metallic=0.25, rough_min=0.18, rough_max=0.28,
            brush_scale=(8.0, 8.0, 8.0), bump_strength=0.014, coat=0.75,
        ),
        'crimson_wax': make_metal_material(
            "CrimsonWax", (0.115, 0.005, 0.005), (0.245, 0.014, 0.010),
            metallic=0.0, rough_min=0.18, rough_max=0.30,
            brush_scale=(14.0, 14.0, 14.0), bump_strength=0.042, coat=0.82,
        ),
    }


# ---------------------------------------------------------------------------
# 3. Precision Mesh Builders (Beveled Bars, Chamfered Plates, Rivets, Spirals)
# ---------------------------------------------------------------------------

def link_mesh_obj(name, bm, mat, smooth=False, bevel_width=0.0, bevel_segs=2):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    if bevel_width > 0.0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel_width
        mod.segments = bevel_segs
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(32)
        mod.use_clamp_overlap = True
    return obj


def add_extruded_poly(name, pts_2d, z0, z1, mat, bevel=0.008, segs=3):
    """Create a crisp 3D beveled slab from a counter-clockwise 2D polygon."""
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
    face = bm.faces.new(verts)
    bm.normal_update()
    if face.normal.z < 0:
        face.normal_flip()
    res = bmesh.ops.extrude_face_region(bm, geom=[face])
    top_verts = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top_verts, vec=(0.0, 0.0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh_obj(name, bm, mat, smooth=False, bevel_width=bevel, bevel_segs=segs)


def add_box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.006, segs=2):
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return add_extruded_poly(name, pts, z0, z1, mat, bevel=bevel, segs=segs)


def add_hollow_rect_frame(name, outer_x, outer_y, inner_x, inner_y, z0, z1, mat, bevel=0.006, segs=3):
    """True mitered hollow rectangular frame (4 mitered trapezoidal bars joined cleanly)."""
    bm = bmesh.new()
    ox, oy = outer_x, outer_y
    ix, iy = inner_x, inner_y
    # 4 outer corners, 4 inner corners (bottom ring)
    ob = [bm.verts.new((-ox, -oy, z0)), bm.verts.new((ox, -oy, z0)),
          bm.verts.new((ox, oy, z0)), bm.verts.new((-ox, oy, z0))]
    ib = [bm.verts.new((-ix, -iy, z0)), bm.verts.new((ix, -iy, z0)),
          bm.verts.new((ix, iy, z0)), bm.verts.new((-ix, iy, z0))]
    ot = [bm.verts.new((-ox, -oy, z1)), bm.verts.new((ox, -oy, z1)),
          bm.verts.new((ox, oy, z1)), bm.verts.new((-ox, oy, z1))]
    it = [bm.verts.new((-ix, -iy, z1)), bm.verts.new((ix, -iy, z1)),
          bm.verts.new((ix, iy, z1)), bm.verts.new((-ix, iy, z1))]

    for i in range(4):
        j = (i + 1) % 4
        # Top face
        bm.faces.new([ot[i], ot[j], it[j], it[i]])
        # Bottom face
        bm.faces.new([ob[j], ob[i], ib[i], ib[j]])
        # Outer wall
        bm.faces.new([ob[i], ob[j], ot[j], ot[i]])
        # Inner wall
        bm.faces.new([ib[j], ib[i], it[i], it[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh_obj(name, bm, mat, smooth=False, bevel_width=bevel, bevel_segs=segs)


def add_rivet(name, cx, cy, z_base, radius, height, mat):
    """Physical 3D domed brass rivet with tiny washer collar."""
    bm = bmesh.new()
    # Washer collar
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=20,
        radius1=radius * 1.18, radius2=radius * 1.04, depth=height * 0.35,
    )
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(cx, cy, z_base + height * 0.175))
    # Domed cap
    res = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=radius)
    for v in res['verts']:
        v.co.z = max(0.0, v.co.z) * (height / radius)
        v.co.x += cx
        v.co.y += cy
        v.co.z += z_base + height * 0.22
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh_obj(name, bm, mat, smooth=True)


def chamfered_rect_pts(hw, hh, c_top, c_bot=None):
    if c_bot is None:
        c_bot = c_top
    pts = [
        (-hw + c_bot, -hh),
        (hw - c_bot, -hh),
        (hw, -hh + c_bot),
        (hw, hh - c_top),
        (hw - c_top, hh),
        (-hw + c_top, hh),
        (-hw, hh - c_top),
        (-hw, -hh + c_bot),
    ]
    # Remove duplicate points if c_bot == 0
    cleaned = []
    for p in pts:
        if not cleaned or (abs(p[0] - cleaned[-1][0]) > 1e-6 or abs(p[1] - cleaned[-1][1]) > 1e-6):
            cleaned.append(p)
    if len(cleaned) > 1 and abs(cleaned[0][0] - cleaned[-1][0]) < 1e-6 and abs(cleaned[0][1] - cleaned[-1][1]) < 1e-6:
        cleaned.pop()
    return cleaned


def add_chamfered_ring(name, hw_out, hh_out, c_top_out, c_bot_out, inset, z0, z1, mat, bevel=0.006, segs=3):
    """Hollow chamfered frame ring (supports octagonal banners and top-chamfered tabs)."""
    outer = chamfered_rect_pts(hw_out, hh_out, c_top_out, c_bot_out)
    c_top_in = max(0.0, c_top_out - inset * 0.414) if c_top_out > 0 else 0.0
    c_bot_in = max(0.0, c_bot_out - inset * 0.414) if c_bot_out > 0 else 0.0
    inner = chamfered_rect_pts(hw_out - inset, hh_out - inset, c_top_in, c_bot_in)

    # Match vertex counts cleanly (both 8 if chamfered, or 6 if c_bot==0)
    if len(outer) != len(inner):
        return add_extruded_poly(name, outer, z0, z1, mat, bevel=bevel, segs=segs)

    bm = bmesh.new()
    n = len(outer)
    ob = [bm.verts.new((x, y, z0)) for (x, y) in outer]
    ib = [bm.verts.new((x, y, z0)) for (x, y) in inner]
    ot = [bm.verts.new((x, y, z1)) for (x, y) in outer]
    it = [bm.verts.new((x, y, z1)) for (x, y) in inner]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([ot[i], ot[j], it[j], it[i]])
        bm.faces.new([ob[j], ob[i], ib[i], ib[j]])
        bm.faces.new([ob[i], ob[j], ot[j], ot[i]])
        bm.faces.new([ib[j], ib[i], it[i], it[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh_obj(name, bm, mat, smooth=False, bevel_width=bevel, bevel_segs=segs)


def add_corner_l_bracket(name, sx, sy, outer_edge, arm_len, arm_w, inner_step, z0, z1, mat, bevel=0.005):
    """Sculpted Art Deco stepped brass corner gusset bracket."""
    e = outer_edge
    # Build in (+1, +1) quadrant then mirror by (sx, sy)
    pts = [
        (e, e),
        (e - arm_len, e),
        (e - arm_len, e - arm_w),
        (e - inner_step, e - arm_w),
        (e - arm_w, e - inner_step),
        (e - arm_w, e - arm_len),
        (e, e - arm_len),
    ]
    mapped = [(sx * x, sy * y) for (x, y) in pts]
    if sx * sy < 0:
        mapped.reverse()
    return add_extruded_poly(name, mapped, z0, z1, mat, bevel=bevel, segs=2)


def clear_asset_objects():
    for obj in list(bpy.context.scene.collection.objects):
        if obj.type == 'MESH':
            bpy.data.objects.remove(obj, do_unlink=True)


def render_asset(scene, cam_obj, filename, width, height, ortho_scale=2.0):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    cam_obj.data.ortho_scale = ortho_scale
    path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"  [OK] Rendered {filename} ({width}x{height})")


# ---------------------------------------------------------------------------
# 4. Individual 3D UI Asset Builders
# ---------------------------------------------------------------------------

def build_frame_modal_9slice(mats):
    """512x512 hollow sculpted modal frame (CSS border-image-slice: 68)."""
    clear_asset_objects()
    # 1. Outer forged dark-iron shadow lip (keeps edges crisp over bright sunlit 3D water)
    add_hollow_rect_frame("OuterIron", 0.996, 0.996, 0.966, 0.966, 0.000, 0.022, mats['iron_shadow'], bevel=0.004, segs=2)
    # 2. Primary raised 45-deg beveled antique-brass molding rail
    add_hollow_rect_frame("MainBrass", 0.986, 0.986, 0.946, 0.946, 0.010, 0.056, mats['brass_main'], bevel=0.011, segs=3)
    # 3. Recessed dark gunmetal bevel channel
    add_hollow_rect_frame("DarkChannel", 0.948, 0.948, 0.908, 0.908, 0.004, 0.026, mats['gunmetal_dark'], bevel=0.004, segs=2)
    # 4. Inner fine gilded brass hairline fillet
    add_hollow_rect_frame("InnerFillet", 0.910, 0.910, 0.892, 0.892, 0.008, 0.042, mats['brass_bright'], bevel=0.005, segs=2)

    # 5. Four sculpted Art Deco stepped corner gusset brackets + 3D domed rivets
    # Keep strictly inside |x| or |y| > 0.745 so middle 9-slice region [-0.73..+0.73] stretches cleanly!
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = f"{sx}_{sy}"
            # Outer stepped brass L-bracket sitting proud above the frame corner
            add_corner_l_bracket(
                f"CornerBracket_{tag}", sx, sy,
                outer_edge=0.996, arm_len=0.225, arm_w=0.068, inner_step=0.118,
                z0=0.022, z1=0.072, mat=mats['brass_main'], bevel=0.008,
            )
            # Inner Art Deco stepped triangle corner accent
            tri = [
                (sx * 0.908, sy * 0.908),
                (sx * 0.822, sy * 0.908),
                (sx * 0.908, sy * 0.822),
            ]
            if sx * sy < 0:
                tri.reverse()
            add_extruded_poly(f"CornerInset_{tag}", tri, 0.012, 0.036, mats['gunmetal_trim'], bevel=0.004, segs=2)
            # Corner diagonal filigree diamond stud
            add_rivet(f"RivetMain_{tag}", sx * 0.952, sy * 0.952, 0.068, 0.022, 0.018, mats['brass_bright'])
            add_rivet(f"RivetArmX_{tag}", sx * 0.818, sy * 0.964, 0.068, 0.013, 0.011, mats['brass_bright'])
            add_rivet(f"RivetArmY_{tag}", sx * 0.964, sy * 0.818, 0.068, 0.013, 0.011, mats['brass_bright'])


def build_frame_card_9slice(mats):
    """256x256 hollow sleek card frame (CSS border-image-slice: 36)."""
    clear_asset_objects()
    add_hollow_rect_frame("CardIron", 0.995, 0.995, 0.960, 0.960, 0.000, 0.018, mats['iron_shadow'], bevel=0.004, segs=2)
    add_hollow_rect_frame("CardBrass", 0.985, 0.985, 0.935, 0.935, 0.008, 0.048, mats['brass_main'], bevel=0.010, segs=3)
    add_hollow_rect_frame("CardChannel", 0.936, 0.936, 0.905, 0.905, 0.004, 0.022, mats['gunmetal_dark'], bevel=0.003, segs=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = f"{sx}_{sy}"
            add_corner_l_bracket(
                f"CardCorner_{tag}", sx, sy,
                outer_edge=0.994, arm_len=0.22, arm_w=0.072, inner_step=0.115,
                z0=0.020, z1=0.060, mat=mats['brass_bright'], bevel=0.007,
            )
            add_rivet(f"CardRivet_{tag}", sx * 0.952, sy * 0.952, 0.056, 0.022, 0.016, mats['brass_bright'])


def build_header_banner(mats):
    """768x128 sculpted chamfered octagonal/trapezoidal brass command nameplate."""
    clear_asset_objects()
    # Aspect ratio 768x128 => X in [-1, 1], Y in [-0.1667, +0.1667]
    # Decorative side mounting wings extending to +-0.975
    wing_pts = chamfered_rect_pts(0.978, 0.078, 0.032, 0.032)
    add_extruded_poly("WingsBack", wing_pts, 0.000, 0.024, mats['gunmetal_trim'], bevel=0.005, segs=2)
    add_chamfered_ring("WingsTrim", 0.978, 0.078, 0.032, 0.032, 0.016, 0.016, 0.038, mats['brass_main'], bevel=0.005, segs=2)
    add_rivet("WingRivetL", -0.928, 0.0, 0.034, 0.018, 0.014, mats['brass_bright'])
    add_rivet("WingRivetR", 0.928, 0.0, 0.034, 0.018, 0.014, mats['brass_bright'])

    # Main central chamfered banner plate
    outer_pts = chamfered_rect_pts(0.892, 0.152, 0.054, 0.054)
    add_extruded_poly("BannerBase", outer_pts, 0.000, 0.032, mats['iron_shadow'], bevel=0.005, segs=2)
    # Recessed dark gunmetal interior plaque
    core_pts = chamfered_rect_pts(0.864, 0.128, 0.044, 0.044)
    add_extruded_poly("BannerCore", core_pts, 0.020, 0.044, mats['gunmetal_dark'], bevel=0.004, segs=2)
    # Raised 45-deg beveled antique-brass outer molding frame
    add_chamfered_ring("BannerBrass", 0.888, 0.148, 0.052, 0.052, 0.026, 0.024, 0.068, mats['brass_main'], bevel=0.008, segs=3)
    # Crisp inner gilded fillet pinstripe
    add_chamfered_ring("BannerInnerFillet", 0.848, 0.114, 0.038, 0.038, 0.009, 0.038, 0.054, mats['brass_bright'], bevel=0.003, segs=2)

    # 4 corner mounting rivets inside the chamfered shoulders
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_rivet(f"BannerRivet_{sx}_{sy}", sx * 0.832, sy * 0.098, 0.050, 0.013, 0.011, mats['brass_bright'])


def build_button_9slice(mats, variant='brass'):
    """256x96 stamped metallic 9-slice button (CSS slice: 24 32 24 32 fill)."""
    clear_asset_objects()
    # Aspect 256x96 => X in [-1, 1], Y in [-0.375, +0.375]
    hw, hh = 0.985, 0.355
    cham = 0.075
    # Outer forged dark iron drop lip
    add_extruded_poly("BtnLip", chamfered_rect_pts(hw, hh, cham, cham), 0.000, 0.026, mats['iron_shadow'], bevel=0.008, segs=2)
    # Main recessed face
    face_mat = mats['brass_button'] if variant == 'brass' else mats['gunmetal_dark']
    trim_mat = mats['brass_bright'] if variant == 'brass' else mats['brass_main']
    add_extruded_poly("BtnFace", chamfered_rect_pts(hw - 0.042, hh - 0.042, cham * 0.72, cham * 0.72), 0.018, 0.052, face_mat, bevel=0.008, segs=2)
    # Raised 45-deg beveled antique-brass rim around entire button
    add_chamfered_ring("BtnRim", hw - 0.012, hh - 0.012, cham * 0.92, cham * 0.92, 0.046, 0.022, 0.074, trim_mat, bevel=0.012, segs=3)
    # Subtle inner recessed hairline channel
    add_chamfered_ring("BtnInnerLine", hw - 0.068, hh - 0.068, cham * 0.55, cham * 0.55, 0.014, 0.048, 0.060, mats['brass_dark'] if variant == 'brass' else mats['gunmetal_trim'], bevel=0.004, segs=2)
    # 4 corner micro-rivets tucked inside the 32px left/right unstretched corner zones (|x| > 0.78)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_rivet(f"BtnRivet_{sx}_{sy}", sx * 0.865, sy * 0.228, 0.050, 0.022, 0.015, mats['brass_bright'])


def build_tab_9slice(mats, active=True):
    """256x84 top-chamfered Art Deco metallic folder tab (CSS slice: 24 34 8 34 fill)."""
    clear_asset_objects()
    # Aspect 256x84 => X in [-1, 1], Y in [-0.328, +0.328]
    hw, hh = 0.985, 0.318
    c_top = 0.135
    face_mat = mats['brass_button'] if active else mats['gunmetal_dark']
    rim_mat = mats['brass_bright'] if active else mats['brass_main']

    # Base forged shadow shell flush to bottom
    outer = chamfered_rect_pts(hw, hh, c_top, 0.0)
    add_extruded_poly("TabShadow", outer, 0.000, 0.022, mats['iron_shadow'], bevel=0.006, segs=2)
    # Main tab face
    inner = [
        (-hw + 0.042, -hh),
        (hw - 0.042, -hh),
        (hw - 0.042, hh - c_top - 0.018),
        (hw - c_top - 0.018, hh - 0.042),
        (-hw + c_top + 0.018, hh - 0.042),
        (-hw + 0.042, hh - c_top - 0.018),
    ]
    add_extruded_poly("TabFace", inner, 0.016, 0.048, face_mat, bevel=0.006, segs=2)

    # Raised U-shaped chamfered top+side brass arch rim (open at bottom so active tab merges cleanly!)
    bm = bmesh.new()
    o_pts = [
        (-hw + 0.010, -hh),
        (-hw + 0.010, hh - c_top),
        (-hw + c_top, hh - 0.010),
        (hw - c_top, hh - 0.010),
        (hw - 0.010, hh - c_top),
        (hw - 0.010, -hh),
    ]
    i_pts = [
        (-hw + 0.056, -hh),
        (-hw + 0.056, hh - c_top - 0.020),
        (-hw + c_top + 0.020, hh - 0.056),
        (hw - c_top - 0.020, hh - 0.056),
        (hw - 0.056, hh - c_top - 0.020),
        (hw - 0.056, -hh),
    ]
    z0, z1 = 0.020, 0.068
    ob = [bm.verts.new((x, y, z0)) for (x, y) in o_pts]
    ib = [bm.verts.new((x, y, z0)) for (x, y) in i_pts]
    ot = [bm.verts.new((x, y, z1)) for (x, y) in o_pts]
    it = [bm.verts.new((x, y, z1)) for (x, y) in i_pts]
    for k in range(len(o_pts) - 1):
        bm.faces.new([ot[k], ot[k + 1], it[k + 1], it[k]])
        bm.faces.new([ob[k + 1], ob[k], ib[k], ib[k + 1]])
        bm.faces.new([ob[k], ob[k + 1], ot[k + 1], ot[k]])
        bm.faces.new([ib[k + 1], ib[k], it[k], it[k + 1]])
    # Cap bottom ends
    bm.faces.new([ob[0], ot[0], it[0], ib[0]])
    bm.faces.new([ib[-1], it[-1], ot[-1], ob[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link_mesh_obj("TabRim", bm, rim_mat, smooth=False, bevel_width=0.010, bevel_segs=3)

    # Small side shoulder rivets inside unstretched corner zone (|x| > 0.82)
    for sx in (-1, 1):
        add_rivet(f"TabRivet_{sx}", sx * 0.875, -0.02, 0.048, 0.020, 0.014, mats['brass_bright'] if active else mats['brass_main'])


def build_wax_seal(mats):
    """192x192 organic pressed crimson sealing wax medallion with embossed spiral crest."""
    clear_asset_objects()
    bm = bmesh.new()
    rings = 28
    segs = 88

    ring_verts = []
    for r_idx in range(rings + 1):
        t = r_idx / rings  # 0 at center, 1 at irregular outer lip
        row = []
        for s_idx in range(segs):
            ang = 2.0 * math.pi * s_idx / segs
            # Organic molten wax perimeter wobble
            wobble = (
                1.0
                + 0.062 * math.sin(3.0 * ang + 0.4)
                + 0.036 * math.cos(5.0 * ang - 1.1)
                + 0.022 * math.sin(7.0 * ang + 2.0)
                + 0.012 * math.cos(11.0 * ang + 0.7)
            )
            r_max = 0.82 * wobble
            r = t * r_max

            # Profile height: recessed center stamp dish + thick pillowed melted rim
            if t < 0.62:
                # Stamp cavity floor with subtle pressed dip
                z_top = 0.055 + 0.008 * math.cos(t * math.pi * 1.4)
            elif t < 0.90:
                # Thick squished wax outer pillow rim
                u = (t - 0.62) / 0.28
                z_top = 0.055 + 0.088 * math.sin(u * math.pi)
                z_top += 0.010 * math.sin(4.0 * ang + 1.2) * math.sin(u * math.pi)
            else:
                # Rounded molten overhang curving down to parchment
                u = (t - 0.90) / 0.10
                z_top = 0.055 * math.sqrt(max(0.0, 1.0 - u * u))
            row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z_top)))
        ring_verts.append(row)

    # Stitch surface quads
    for r_idx in range(rings):
        for s_idx in range(segs):
            s_next = (s_idx + 1) % segs
            v00 = ring_verts[r_idx][s_idx]
            v01 = ring_verts[r_idx][s_next]
            v11 = ring_verts[r_idx + 1][s_next]
            v10 = ring_verts[r_idx + 1][s_idx]
            bm.faces.new([v00, v01, v11, v10])

    # Cap center & bottom
    c_top = bm.verts.new((0.0, 0.0, 0.063))
    for s_idx in range(segs):
        s_next = (s_idx + 1) % segs
        bm.faces.new([c_top, ring_verts[0][s_next], ring_verts[0][s_idx]])
    c_bot = bm.verts.new((0.0, 0.0, 0.0))
    for s_idx in range(segs):
        s_next = (s_idx + 1) % segs
        bm.faces.new([c_bot, ring_verts[rings][s_idx], ring_verts[rings][s_next]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link_mesh_obj("WaxBody", bm, mats['crimson_wax'], smooth=True)

    # Embossed circular stamp ring inside the dish
    bm_ring = bmesh.new()
    bmesh.ops.create_cone(bm_ring, cap_ends=False, segments=64, radius1=0.47, radius2=0.47, depth=0.01)
    bm_ring.free()
    # Create clean torus-like embossed wax border ring
    bm_emb = bmesh.new()
    n_seg = 64
    r_maj = 0.455
    r_min = 0.022
    tube = []
    for i in range(n_seg):
        a = 2.0 * math.pi * i / n_seg
        cx, cy = r_maj * math.cos(a), r_maj * math.sin(a)
        sub = []
        for j in range(12):
            b = 2.0 * math.pi * j / 12
            rr = r_maj + r_min * math.cos(b)
            zz = 0.060 + r_min * 0.85 * math.sin(b)
            sub.append(bm_emb.verts.new((rr * math.cos(a), rr * math.sin(a), zz)))
        tube.append(sub)
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        for j in range(12):
            nj = (j + 1) % 12
            bm_emb.faces.new([tube[i][j], tube[ni][j], tube[ni][nj], tube[i][nj]])
    bmesh.ops.recalc_face_normals(bm_emb, faces=bm_emb.faces)
    link_mesh_obj("WaxInnerRing", bm_emb, mats['crimson_wax'], smooth=True)

    # Embossed Ammonite / Maritime Spiral sigil pressed into the center of the wax!
    build_spiral_tube("WaxSpiralCrest", r_start=0.032, r_end=0.33, turns=2.15,
                      rad_start=0.016, rad_end=0.044, z_base=0.062, mat=mats['crimson_wax'], rib_amp=0.14)


def build_spiral_tube(name, r_start, r_end, turns, rad_start, rad_end, z_base, mat, rib_amp=0.22):
    """True 3D sculpted ribbed logarithmic Ammonite/Nautilus spiral tube."""
    bm = bmesh.new()
    steps = 110
    ring_segs = 14
    rings = []

    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi - 0.55
        # Exponential logarithmic growth
        r = r_start * ((r_end / r_start) ** t)
        cx, cy = r * math.cos(ang), r * math.sin(ang)

        # Tangent vector in XY plane
        dt = 0.002
        t2 = min(1.0, t + dt)
        ang2 = t2 * turns * 2.0 * math.pi - 0.55
        r2 = r_start * ((r_end / r_start) ** t2)
        tx, ty = r2 * math.cos(ang2) - cx, r2 * math.sin(ang2) - cy
        tlen = max(1e-6, math.hypot(tx, ty))
        tx, ty = tx / tlen, ty / tlen
        nx, ny = -ty, tx  # radial normal in XY

        # Sculpted ammonite shell chamber ribs!
        rib = 1.0 + rib_amp * (0.5 + 0.5 * math.sin(t * 28.0 * math.pi))
        tube_r = (rad_start + (rad_end - rad_start) * (t ** 1.15)) * rib
        # Taper cleanly at outer mouth and inner tip
        if t < 0.06:
            tube_r *= (0.4 + 0.6 * t / 0.06)
        if t > 0.96:
            tube_r *= (1.0 - 0.35 * (t - 0.96) / 0.04)

        ring = []
        for j in range(ring_segs):
            phi = 2.0 * math.pi * j / ring_segs
            ca, sa = math.cos(phi), math.sin(phi)
            px = cx + nx * (tube_r * ca)
            py = cy + ny * (tube_r * ca)
            pz = z_base + tube_r * 0.72 * sa + tube_r * 0.38
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)

    for i in range(steps):
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            bm.faces.new([rings[i][j], rings[i + 1][j], rings[i + 1][nj], rings[i][nj]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_mesh_obj(name, bm, mat, smooth=True)


def build_ammonite_medallion(mats):
    """256x256 circular antique-brass & obsidian Nautilus/Ammonite medallion (replaces purple Eye!)."""
    clear_asset_objects()

    # 1. Outer dark iron shadow disc
    bm_sh = bmesh.new()
    bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=64, radius1=0.955, radius2=0.945, depth=0.032)
    bmesh.ops.translate(bm_sh, verts=bm_sh.verts[:], vec=(0, 0, 0.016))
    link_mesh_obj("MedallionShadow", bm_sh, mats['iron_shadow'], smooth=True)

    # 2. Recessed dark abyssal obsidian-enamel circular cavity
    bm_ob = bmesh.new()
    bmesh.ops.create_cone(bm_ob, cap_ends=True, segments=64, radius1=0.79, radius2=0.79, depth=0.040)
    bmesh.ops.translate(bm_ob, verts=bm_ob.verts[:], vec=(0, 0, 0.024))
    link_mesh_obj("MedallionObsidian", bm_ob, mats['obsidian'], smooth=True)

    # 3. Sculpted beveled outer antique-brass compass ring (toroidal octagonal profile)
    bm_ring = bmesh.new()
    segs = 72
    profile = [
        (0.942, 0.020), (0.942, 0.056), (0.916, 0.088), (0.818, 0.088),
        (0.778, 0.054), (0.778, 0.020),
    ]
    rings = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm_ring.verts.new((r * ca, r * sa, z)) for (r, z) in profile])
    np_len = len(profile)
    for i in range(segs):
        ni = (i + 1) % segs
        for j in range(np_len):
            nj = (j + 1) % np_len
            bm_ring.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]])
    bmesh.ops.recalc_face_normals(bm_ring, faces=bm_ring.faces)
    link_mesh_obj("MedallionBezel", bm_ring, mats['brass_main'], smooth=True)

    # 4. Inner fine gilded filigree ring
    bm_in = bmesh.new()
    prof_in = [(0.742, 0.042), (0.742, 0.062), (0.718, 0.062), (0.718, 0.042)]
    rings_in = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings_in.append([bm_in.verts.new((r * ca, r * sa, z)) for (r, z) in prof_in])
    for i in range(segs):
        ni = (i + 1) % segs
        for j in range(4):
            nj = (j + 1) % 4
            bm_in.faces.new([rings_in[i][j], rings_in[ni][j], rings_in[ni][nj], rings_in[i][nj]])
    bmesh.ops.recalc_face_normals(bm_in, faces=bm_in.faces)
    link_mesh_obj("MedallionInnerFillet", bm_in, mats['brass_bright'], smooth=True)

    # 5. Eight compass brass rivets around the bezel + subtle compass rays inside cavity
    for k in range(8):
        a = k * (math.pi / 4.0)
        is_cardinal = (k % 2 == 0)
        add_rivet(
            f"MedRivet_{k}", 0.866 * math.cos(a), 0.866 * math.sin(a),
            0.084, 0.036 if is_cardinal else 0.025, 0.028 if is_cardinal else 0.018,
            mats['brass_bright'],
        )

    # 6. Centerpiece: Precision Sculpted 3D Relief Nautilus/Ammonite Fossil Shell!
    # Tighter 2.85-turn logarithmic coil optically centered in the obsidian disc (offset +0.03, +0.09)
    bm_shell = bmesh.new()
    steps = 180
    turns = 2.85
    r0, r1 = 0.030, 0.455
    ox_c, oy_c = 0.04, 0.095
    sec_u = [-1.0, -0.82, -0.45, 0.0, 0.45, 0.82, 1.0, 0.0]
    sec_z = [0.0,  0.52,  0.88,  1.0, 0.88, 0.52, 0.0, -0.08]
    n_sec = len(sec_u)
    s_rings = []
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi - 0.35
        r = r0 * ((r1 / r0) ** t)
        ca, sa = math.cos(ang), math.sin(ang)
        hw = (0.015 + 0.132 * (t ** 1.62))
        rib_phase = math.sin(t * 52.0 * math.pi)
        ridge_h = (0.018 + 0.046 * (t ** 1.25)) * (1.0 + 0.18 * max(0.0, rib_phase))
        ring = []
        for k in range(n_sec):
            rr = r + sec_u[k] * hw
            zz = 0.044 + sec_z[k] * ridge_h
            ring.append(bm_shell.verts.new((ox_c + rr * ca, oy_c + rr * sa, zz)))
        s_rings.append(ring)
    for i in range(steps):
        for k in range(n_sec):
            nk = (k + 1) % n_sec
            bm_shell.faces.new([s_rings[i][k], s_rings[i + 1][k], s_rings[i + 1][nk], s_rings[i][nk]])
    bm_shell.faces.new(list(reversed(s_rings[0])))
    bm_shell.faces.new(s_rings[-1])
    bmesh.ops.recalc_face_normals(bm_shell, faces=bm_shell.faces)
    link_mesh_obj("AmmoniteFossil", bm_shell, mats['brass_main'], smooth=True)

    # Raised bright golden suture ribs every 8 steps along outer whorl for sharp museum contrast!
    for i in range(66, steps - 2, 8):
        t = i / steps
        ang = t * turns * 2.0 * math.pi - 0.35
        r = r0 * ((r1 / r0) ** t)
        hw = 0.015 + 0.132 * (t ** 1.62)
        h_rib = 0.044 + (0.018 + 0.046 * (t ** 1.25)) * 1.12
        ca, sa = math.cos(ang), math.sin(ang)
        p_in = (ox_c + (r - hw * 0.72) * ca, oy_c + (r - hw * 0.72) * sa)
        p_out = (ox_c + (r + hw * 0.78) * ca, oy_c + (r + hw * 0.78) * sa)
        dx, dy = p_out[0] - p_in[0], p_out[1] - p_in[1]
        L = max(1e-5, math.hypot(dx, dy))
        nx, ny = -dy / L * 0.008, dx / L * 0.008
        pts = [
            (p_in[0] - nx, p_in[1] - ny),
            (p_out[0] - nx * 1.25, p_out[1] - ny * 1.25),
            (p_out[0] + nx * 1.25, p_out[1] + ny * 1.25),
            (p_in[0] + nx, p_in[1] + ny),
        ]
        add_extruded_poly(f"AmmoniteRib_{i}", pts, 0.056, h_rib + 0.011, mats['brass_bright'], bevel=0.003, segs=2)

    # Central sculpted antique-gold spiral boss
    add_rivet("AmmoniteOrigin", ox_c, oy_c, 0.050, 0.044, 0.034, mats['brass_bright'])


def build_crest_menu(mats):
    """256x256 sculpted heraldic antique-brass shield crest with 3D Roman numerals 'II'."""
    clear_asset_objects()

    def shield_pts(scale=1.0):
        # Classic Art Deco maritime heraldic shield (symmetric, crisp silhouette)
        raw = [
            (0.00, 0.92),
            (0.32, 0.87),
            (0.68, 0.78),
            (0.75, 0.68),
            (0.74, 0.14),
            (0.64, -0.28),
            (0.42, -0.62),
            (0.16, -0.82),
            (0.00, -0.92),
            (-0.16, -0.82),
            (-0.42, -0.62),
            (-0.64, -0.28),
            (-0.74, 0.14),
            (-0.75, 0.68),
            (-0.68, 0.78),
            (-0.32, 0.87),
        ]
        # Reverse to CCW for clean upward normal
        return [(x * scale, y * scale) for (x, y) in reversed(raw)]

    # 1. Outer iron shadow base
    add_extruded_poly("ShieldShadow", shield_pts(1.00), 0.000, 0.028, mats['iron_shadow'], bevel=0.010, segs=2)
    # 2. Recessed dark marine-enamel shield body
    add_extruded_poly("ShieldCore", shield_pts(0.88), 0.020, 0.052, mats['obsidian'], bevel=0.008, segs=2)

    # 3. Sculpted beveled antique-brass heraldic shield frame ring
    outer = shield_pts(0.98)
    inner = shield_pts(0.84)
    bm = bmesh.new()
    n = len(outer)
    ob = [bm.verts.new((x, y, 0.022)) for (x, y) in outer]
    ib = [bm.verts.new((x, y, 0.022)) for (x, y) in inner]
    ot = [bm.verts.new((x, y, 0.088)) for (x, y) in outer]
    it = [bm.verts.new((x, y, 0.088)) for (x, y) in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([ot[i], ot[j], it[j], it[i]])
        bm.faces.new([ob[j], ob[i], ib[i], ib[j]])
        bm.faces.new([ob[i], ob[j], ot[j], ot[i]])
        bm.faces.new([ib[j], ib[i], it[i], it[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link_mesh_obj("ShieldBrassRim", bm, mats['brass_main'], smooth=False, bevel_width=0.014, bevel_segs=3)

    # 4. Inner fine brass pinstripe shield border
    o2 = shield_pts(0.79)
    i2 = shield_pts(0.75)
    bm2 = bmesh.new()
    ob2 = [bm2.verts.new((x, y, 0.046)) for (x, y) in o2]
    ib2 = [bm2.verts.new((x, y, 0.046)) for (x, y) in i2]
    ot2 = [bm2.verts.new((x, y, 0.068)) for (x, y) in o2]
    it2 = [bm2.verts.new((x, y, 0.068)) for (x, y) in i2]
    for i in range(n):
        j = (i + 1) % n
        bm2.faces.new([ot2[i], ot2[j], it2[j], it2[i]])
        bm2.faces.new([ob2[j], ob2[i], ib2[i], ib2[j]])
        bm2.faces.new([ob2[i], ob2[j], ot2[j], ot2[i]])
        bm2.faces.new([ib2[j], ib2[i], it2[i], it2[j]])
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    link_mesh_obj("ShieldInnerLine", bm2, mats['brass_bright'], smooth=False, bevel_width=0.005, bevel_segs=2)

    # 5. Sculpted 3D Beveled Golden Roman Numerals "I I" with classical serifs
    for idx, cx in enumerate((-0.185, 0.185)):
        # Vertical fluted pillar shaft
        add_box(f"NumeralShaft_{idx}", cx - 0.072, cx + 0.072, -0.34, 0.42, 0.048, 0.118, mats['brass_bright'], bevel=0.014, segs=3)
        # Top classical serif bar
        add_box(f"NumeralCapTop_{idx}", cx - 0.145, cx + 0.145, 0.35, 0.445, 0.048, 0.114, mats['brass_bright'], bevel=0.012, segs=3)
        # Bottom classical serif bar
        add_box(f"NumeralCapBot_{idx}", cx - 0.145, cx + 0.145, -0.365, -0.27, 0.048, 0.114, mats['brass_bright'], bevel=0.012, segs=3)

    # Decorative maritime chevron / wave bar beneath "II" + top crown finial rivet
    add_box("CrestDivider", -0.36, 0.36, -0.495, -0.445, 0.048, 0.088, mats['brass_main'], bevel=0.008, segs=2)
    add_rivet("CrestTopJewel", 0.0, 0.85, 0.084, 0.048, 0.036, mats['brass_bright'])
    add_rivet("CrestLeftRivet", -0.64, 0.69, 0.084, 0.032, 0.024, mats['brass_bright'])
    add_rivet("CrestRightRivet", 0.64, 0.69, 0.084, 0.032, 0.024, mats['brass_bright'])
    add_rivet("CrestBotJewel", 0.0, -0.64, 0.052, 0.036, 0.028, mats['brass_bright'])


# ---------------------------------------------------------------------------
# 5. Seamless Tile Synthesizer (Brushed Gunmetal Slate + 1920s Rag Newsprint)
# ---------------------------------------------------------------------------

def periodic_noise(u, v, px, py, seed):
    rng = np.random.default_rng(seed)
    grid = rng.random((py, px), dtype=np.float32)
    fx = (u * px) % px
    fy = (v * py) % py
    ix0 = np.floor(fx).astype(np.int32) % px
    iy0 = np.floor(fy).astype(np.int32) % py
    ix1 = (ix0 + 1) % px
    iy1 = (iy0 + 1) % py
    tx = fx - np.floor(fx)
    ty = fy - np.floor(fy)
    tx = tx * tx * (3.0 - 2.0 * tx)
    ty = ty * ty * (3.0 - 2.0 * ty)
    c00 = grid[iy0, ix0]
    c10 = grid[iy0, ix1]
    c01 = grid[iy1, ix0]
    c11 = grid[iy1, ix1]
    return (c00 * (1.0 - tx) + c10 * tx) * (1.0 - ty) + (c01 * (1.0 - tx) + c11 * tx) * ty


def save_webp_rgb(rgb_f32, filename):
    h, w, _ = rgb_f32.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb_f32, 0.0, 1.0)
    # Blender stores image pixels bottom-to-top
    flat = np.flipud(rgba).ravel()
    img = bpy.data.images.new(filename, width=w, height=h, alpha=False, float_buffer=False)
    img.pixels.foreach_set(flat)
    img.filepath_raw = os.path.join(OUT_DIR, filename)
    img.file_format = 'WEBP'
    bpy.context.scene.render.image_settings.quality = 88
    img.save()
    bpy.data.images.remove(img)
    print(f"  [OK] Synthesized seamless {filename} ({w}x{h})")


def synthesize_seamless_tiles():
    size = 512
    lin = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    u, v = np.meshgrid(lin, lin)

    # 1. Brushed dark gunmetal-slate metal plate tile (refined, subtle, high text legibility!)
    brush_h = (
        0.55 * periodic_noise(u, v, 8, 96, 101)
        + 0.30 * periodic_noise(u, v, 16, 192, 102)
        + 0.15 * periodic_noise(u, v, 32, 256, 103)
    )
    patina = (
        0.60 * periodic_noise(u, v, 4, 4, 201)
        + 0.40 * periodic_noise(u, v, 12, 12, 202)
    )
    micro = periodic_noise(u, v, 128, 128, 203)
    shade = 0.50 * (brush_h - 0.5) + 0.35 * (patina - 0.5) + 0.15 * (micro - 0.5)
    base_slate = np.array([0.068, 0.106, 0.138], dtype=np.float32)  # #111b23 gunmetal
    slate_rgb = base_slate[None, None, :] + shade[:, :, None] * np.array([0.022, 0.028, 0.032], dtype=np.float32)
    save_webp_rgb(slate_rgb, "slate-metal-tile.webp")

    # 2. Authentic 1920s cotton-rag newsprint parchment tile (warm cream, fine linen fibers & faint foxing)
    broad = (
        0.55 * periodic_noise(u, v, 4, 4, 301)
        + 0.30 * periodic_noise(u, v, 10, 10, 302)
        + 0.15 * periodic_noise(u, v, 24, 24, 303)
    )
    fiber_x = periodic_noise(u, v, 16, 160, 304)
    fiber_y = periodic_noise(u, v, 160, 16, 305)
    speck = periodic_noise(u, v, 96, 96, 306)
    foxing = np.clip((speck - 0.86) * 4.2, 0.0, 1.0) * 0.14

    base_paper = np.array([0.878, 0.820, 0.678], dtype=np.float32)  # #e0d1ad aged cream rag
    paper_rgb = (
        base_paper[None, None, :]
        + (broad - 0.5)[:, :, None] * np.array([0.055, 0.052, 0.058], dtype=np.float32)
        + ((fiber_x + fiber_y) * 0.5 - 0.5)[:, :, None] * np.array([0.034, 0.032, 0.030], dtype=np.float32)
        - foxing[:, :, None] * np.array([0.22, 0.28, 0.36], dtype=np.float32)
    )
    save_webp_rgb(paper_rgb, "parchment-tile.webp")


# ---------------------------------------------------------------------------
# 6. Main Entry
# ---------------------------------------------------------------------------

def main():
    t0 = time.time()
    print("=== Immaculate Island: Baking Cycles 3D Metallic UI Kit ===")
    clear_scene()
    scene, cam_obj = setup_cycles_scene(samples=32)
    mats = build_materials()

    build_frame_modal_9slice(mats)
    render_asset(scene, cam_obj, "frame-modal-9slice.png", 512, 512, ortho_scale=2.0)

    build_frame_card_9slice(mats)
    render_asset(scene, cam_obj, "frame-card-9slice.png", 256, 256, ortho_scale=2.0)

    build_header_banner(mats)
    render_asset(scene, cam_obj, "header-banner.png", 768, 128, ortho_scale=2.0)

    build_button_9slice(mats, variant='brass')
    render_asset(scene, cam_obj, "btn-brass-9slice.png", 256, 96, ortho_scale=2.0)

    build_button_9slice(mats, variant='slate')
    render_asset(scene, cam_obj, "btn-slate-9slice.png", 256, 96, ortho_scale=2.0)

    build_tab_9slice(mats, active=True)
    render_asset(scene, cam_obj, "tab-active-9slice.png", 256, 84, ortho_scale=2.0)

    build_tab_9slice(mats, active=False)
    render_asset(scene, cam_obj, "tab-idle-9slice.png", 256, 84, ortho_scale=2.0)

    build_wax_seal(mats)
    render_asset(scene, cam_obj, "wax-seal.png", 192, 192, ortho_scale=2.0)

    build_ammonite_medallion(mats)
    render_asset(scene, cam_obj, "ammonite-medallion.png", 256, 256, ortho_scale=2.0)

    build_crest_menu(mats)
    render_asset(scene, cam_obj, "crest-menu.png", 256, 256, ortho_scale=2.0)

    synthesize_seamless_tiles()
    print(f"=== UI Kit Bake Finished in {time.time() - t0:.1f}s -> {OUT_DIR} ===")


if __name__ == "__main__":
    main()
