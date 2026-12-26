"""
Immaculate Island — Seamless Cycles PBR Surface Terrain & Road Baker (Blender 5.3+)
Bakes 4 mathematically seamless 1024x1024 tileable PBR texture sets from real 3D
periodically-wrapped relief geometry using Cycles selected-to-active baking:
  1. meadow-{albedo,normal}.webp — Sun-warmed Mediterranean olive coastal grass,
     clover & dry-straw tufts over warm earth with real 3D blade clusters & AO.
  2. cliff-{albedo,normal}.webp  — Layered weathered Mediterranean limestone & basalt
     coastal cliff strata with deep fractured crevices & moss pockets.
  3. sand-{albedo,normal}.webp   — Natural wind-rippled Mediterranean cove sand
     with subtle coastal pebble/shell scatter & soft trough relief.
  4. road-{albedo,normal}.webp   — Hand-laid weathered Mediterranean limestone
     resort flagstone promenade with warm sandy-earth mortar joints & beveled edges.

Outputs directly into game/public/art/surface/.
"""
import os
import math
import random
import time
import bpy
import bmesh
import numpy as np
from mathutils import Matrix

ROOT_DIR = r"d:\Володимир Воловик\EpIslG"
OUT_DIR = os.path.join(ROOT_DIR, "game", "public", "art", "surface")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_organic_material(name, base_col, dark_col, rough_base=0.78, noise_scale=12.0, bump_strength=0.22, distort=0.55):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = noise_scale * 0.65
    n1.inputs["Detail"].default_value = 10.0
    n1.inputs["Roughness"].default_value = 0.65
    n1.inputs["Distortion"].default_value = distort

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = noise_scale * 3.4
    n2.inputs["Detail"].default_value = 8.0
    n2.inputs["Roughness"].default_value = 0.74

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = 'FLOAT'
    mix_f.inputs["Factor"].default_value = 0.42

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = 'RGBA'
    col_mix.inputs[6].default_value = (*dark_col, 1.0)
    col_mix.inputs[7].default_value = (*base_col, 1.0)

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = max(0.25, rough_base - 0.16)
    r_map.inputs["To Max"].default_value = min(0.98, rough_base + 0.14)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015

    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mix_f.inputs[2])
    nt.links.new(n2.outputs["Fac"], mix_f.inputs[3])
    nt.links.new(mix_f.outputs[0], col_mix.inputs["Factor"])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(n1.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(mix_f.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def wrap_shifts(cx, cy, margin=0.22):
    sx = [0.0]
    sy = [0.0]
    if cx < -1.0 + margin:
        sx.append(2.0)
    if cx > 1.0 - margin:
        sx.append(-2.0)
    if cy < -1.0 + margin:
        sy.append(2.0)
    if cy > 1.0 - margin:
        sy.append(-2.0)
    return [(dx, dy) for dx in sx for dy in sy]


def append_bmesh(dst, sub, mat_idx, smooth=True):
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
    vmap = {v.index: dst.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        nf = dst.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = smooth


def add_wrapped_slab(bm, cx, cy, sx, sy, sz, z_top, mat_idx, bevel_w=0.014, rng=None, noise_amp=0.008):
    shifts = wrap_shifts(cx, cy, max(sx, sy) * 0.5 + 0.1)
    seed_base = rng.randint(1, 99999) if rng else 42
    for dx, dy in shifts:
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts)
        if bevel_w > 0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel_w, segments=2,
                affect='EDGES', clamp_overlap=True,
            )
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=1, use_grid_fill=True)
        lrng = random.Random(seed_base)
        for v in sub.verts:
            if v.co.z > sz * 0.15:
                v.co.z += lrng.uniform(-1.0, 1.0) * noise_amp
        bmesh.ops.translate(sub, vec=(cx + dx, cy + dy, z_top - sz * 0.5), verts=sub.verts)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        sub.normal_update()
        top_nz = sum(f.normal.z for f in sub.faces if f.calc_center_median().z > z_top - sz * 0.25)
        if top_nz < 0.0:
            bmesh.ops.reverse_faces(sub, faces=sub.faces[:])
        append_bmesh(bm, sub, mat_idx, smooth=True)
        sub.free()


def create_bake_plane(size=2.0):
    bm = bmesh.new()
    h = size * 0.5
    v0 = bm.verts.new((-h, -h, 0.0))
    v1 = bm.verts.new((h, -h, 0.0))
    v2 = bm.verts.new((h, h, 0.0))
    v3 = bm.verts.new((-h, h, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    me = bpy.data.meshes.new("BakeTarget")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("BakeTarget", me)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("BakeTargetMat")
    mat.use_nodes = True
    obj.data.materials.append(mat)
    return obj, mat


def img_to_numpy(img):
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape((h, w, 4))


def save_array_webp(arr_rgba, path, is_srgb=True, quality=92):
    h, w, _ = arr_rgba.shape
    img = bpy.data.images.new("TempOut", width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
    flat = np.clip(arr_rgba, 0.0, 1.0).astype(np.float32).ravel()
    img.pixels.foreach_set(flat)
    img.pack()
    scene = bpy.context.scene
    scene.render.image_settings.file_format = 'WEBP'
    scene.render.image_settings.quality = quality
    scene.render.image_settings.color_mode = 'RGB'
    img.save_render(path, scene=scene)
    bpy.data.images.remove(img)


def bake_pass(high_obj, target_obj, target_mat, pass_type, tex_size=1024, samples=8, is_color=True):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0

    img = bpy.data.images.new(f"Bake_{pass_type}", width=tex_size, height=tex_size, alpha=False)
    img.colorspace_settings.name = 'sRGB' if is_color else 'Non-Color'

    nt = target_mat.node_tree
    nt.nodes.clear()
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    nt.nodes.active = tex_node

    for o in scene.objects:
        o.select_set(False)
    high_obj.select_set(True)
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj

    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = 0.28
    scene.render.bake.max_ray_distance = 0.72
    scene.render.bake.margin = 4
    scene.render.bake.use_clear = True
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    if pass_type == 'NORMAL':
        scene.render.bake.normal_space = 'TANGENT'
        scene.render.bake.normal_r = 'POS_X'
        scene.render.bake.normal_g = 'POS_Y'
        scene.render.bake.normal_b = 'POS_Z'

    bpy.ops.object.bake(type=pass_type)
    arr = img_to_numpy(img)
    bpy.data.images.remove(img)
    return arr


def build_periodic_height_grid(bm, res, height_fn, mat_idx=0):
    """Build a subdivided seamless terrain relief mesh covering [-1.25, +1.25] periodically."""
    span = 2.5
    half = span * 0.5
    verts = []
    for iy in range(res + 1):
        y = -half + (iy / res) * span
        row = []
        for ix in range(res + 1):
            x = -half + (ix / res) * span
            # Wrap x, y into periodic angle [0, 2pi) over domain period 2.0
            z = height_fn(x, y)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(res):
        for ix in range(res):
            f = bm.faces.new((
                verts[iy][ix],
                verts[iy][ix + 1],
                verts[iy + 1][ix + 1],
                verts[iy + 1][ix],
            ))
            f.material_index = mat_idx
            f.smooth = True


# ---------------------------------------------------------------------------
# 1. Mediterranean Sun-Warmed Coastal Meadow Grass (meadow)
# ---------------------------------------------------------------------------
def build_meadow_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(701)

    mats = [
        # Natural Mediterranean olive-earth base (ZERO cartoon neon green!)
        make_organic_material("soil_moss",   (0.24, 0.25, 0.14), (0.14, 0.14, 0.08), rough_base=0.88, noise_scale=16.0, bump_strength=0.28),
        make_organic_material("olive_grass", (0.29, 0.37, 0.15), (0.17, 0.24, 0.09), rough_base=0.80, noise_scale=20.0, bump_strength=0.22),
        make_organic_material("sage_turf",   (0.35, 0.43, 0.19), (0.21, 0.29, 0.12), rough_base=0.78, noise_scale=18.0, bump_strength=0.20),
        make_organic_material("warm_straw",  (0.45, 0.44, 0.22), (0.28, 0.28, 0.14), rough_base=0.82, noise_scale=22.0, bump_strength=0.24),
        make_organic_material("limestone_p", (0.50, 0.47, 0.39), (0.32, 0.30, 0.24), rough_base=0.84, noise_scale=24.0, bump_strength=0.26),
    ]

    bm = bmesh.new()

    def meadow_h(x, y):
        px = x * math.pi
        py = y * math.pi
        h = (
            0.016 * math.sin(px * 2.0 + 0.5) * math.cos(py * 2.0 - 0.3)
            + 0.012 * math.sin(px * 3.0 - py * 2.0 + 1.1)
            + 0.008 * math.cos(px * 5.0 + py * 4.0)
            + 0.005 * math.sin(px * 7.0 - py * 6.0 + 0.4)
        )
        return h - 0.01

    build_periodic_height_grid(bm, 72, meadow_h, mat_idx=0)

    # Scatter 460 toroidally-wrapped sculpted coastal grass & thyme tufts
    for _ in range(460):
        cx = rng.uniform(-1.0, 1.0)
        cy = rng.uniform(-1.0, 1.0)
        mat_idx = rng.choices([1, 2, 3, 4], weights=[44, 34, 17, 5])[0]
        rad = rng.uniform(0.055, 0.145) if mat_idx != 4 else rng.uniform(0.024, 0.052)
        h_z = rng.uniform(0.025, 0.068) if mat_idx != 4 else rng.uniform(0.018, 0.038)
        rot_z = rng.uniform(0.0, math.tau)
        tilt = rng.uniform(0.05, 0.24)
        for dx, dy in wrap_shifts(cx, cy, rad + 0.06):
            sub = bmesh.new()
            if mat_idx == 4:
                bmesh.ops.create_icosphere(sub, subdivisions=1, radius=rad)
                bmesh.ops.scale(sub, vec=(1.2, 0.85, 0.52), verts=sub.verts)
            else:
                # 3-blade rosette clump (flattened organic tuft)
                bmesh.ops.create_icosphere(sub, subdivisions=1, radius=rad)
                bmesh.ops.scale(sub, vec=(1.35, 0.72, h_z / max(0.01, rad)), verts=sub.verts)
            bmesh.ops.rotate(
                sub, cent=(0, 0, 0),
                matrix=Matrix.Rotation(rot_z, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'X'),
                verts=sub.verts,
            )
            bz = meadow_h(cx, cy) + h_z * 0.28
            bmesh.ops.translate(sub, vec=(cx + dx, cy + dy, bz), verts=sub.verts)
            append_bmesh(bm, sub, mat_idx, smooth=True)
            sub.free()

    me = bpy.data.meshes.new("MeadowHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("MeadowHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=8, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)

    ao_factor = 0.54 + 0.46 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.18)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "meadow-albedo.webp"), is_srgb=True, quality=91)
    save_array_webp(normal,       os.path.join(OUT_DIR, "meadow-normal.webp"), is_srgb=False, quality=93)
    print(f"[SURFACE BAKE 1/4] meadow (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# 2. Weathered Mediterranean Coastal Limestone Cliff Strata (cliff)
# ---------------------------------------------------------------------------
def build_cliff_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(702)

    mats = [
        make_organic_material("cliff_crevice",  (0.18, 0.16, 0.13), (0.09, 0.08, 0.06), rough_base=0.92, noise_scale=18.0, bump_strength=0.35),
        make_organic_material("limestone_warm", (0.50, 0.46, 0.37), (0.31, 0.28, 0.22), rough_base=0.78, noise_scale=10.0, bump_strength=0.32),
        make_organic_material("limestone_grey", (0.42, 0.41, 0.36), (0.25, 0.24, 0.21), rough_base=0.74, noise_scale=12.0, bump_strength=0.34),
        make_organic_material("ochre_strata",   (0.56, 0.48, 0.35), (0.35, 0.29, 0.21), rough_base=0.80, noise_scale=9.0,  bump_strength=0.30),
        make_organic_material("coastal_moss",   (0.27, 0.32, 0.17), (0.15, 0.19, 0.10), rough_base=0.86, noise_scale=16.0, bump_strength=0.28),
    ]

    bm = bmesh.new()
    # Continuous dark crevice bed
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=(2.6, 2.6, 0.08), verts=sub.verts)
    bmesh.ops.translate(sub, vec=(0.0, 0.0, -0.06), verts=sub.verts)
    append_bmesh(bm, sub, 0, smooth=False)
    sub.free()

    # 5 jagged horizontal limestone strata tiers wrapped toroidally
    for r in range(5):
        yc = -1.0 + (r + 0.5) * 0.40
        patterns = [
            [0.62, 0.48, 0.52, 0.38],
            [0.44, 0.58, 0.42, 0.56],
            [0.54, 0.40, 0.60, 0.46],
            [0.42, 0.52, 0.48, 0.58],
            [0.56, 0.46, 0.44, 0.54],
        ]
        x_cur = -1.0 + (r * 0.29) % 0.5
        for w in patterns[r]:
            xc = ((x_cur + w * 0.5 + 1.0) % 2.0) - 1.0
            mat_idx = rng.choices([1, 2, 3, 4], weights=[40, 32, 20, 8])[0]
            z_top = 0.062 + rng.uniform(-0.016, 0.022)
            add_wrapped_slab(
                bm, xc, yc, w - 0.016, 0.384, 0.11, z_top,
                mat_idx=mat_idx, bevel_w=0.028, rng=rng, noise_amp=0.024,
            )
            x_cur += w

    me = bpy.data.meshes.new("CliffHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("CliffHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=8, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)

    ao_factor = 0.42 + 0.58 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.32)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "cliff-albedo.webp"), is_srgb=True, quality=91)
    save_array_webp(normal,       os.path.join(OUT_DIR, "cliff-normal.webp"), is_srgb=False, quality=93)
    print(f"[SURFACE BAKE 2/4] cliff (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# 3. Wind-Rippled Mediterranean Cove Sand (sand)
# ---------------------------------------------------------------------------
def build_sand_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(703)

    mats = [
        make_organic_material("sand_warm",   (0.76, 0.67, 0.49), (0.60, 0.51, 0.35), rough_base=0.84, noise_scale=28.0, bump_strength=0.16, distort=0.35),
        make_organic_material("pebble_pale", (0.66, 0.60, 0.48), (0.45, 0.40, 0.31), rough_base=0.76, noise_scale=18.0, bump_strength=0.22),
        make_organic_material("pebble_dark", (0.46, 0.42, 0.35), (0.28, 0.25, 0.20), rough_base=0.72, noise_scale=20.0, bump_strength=0.24),
    ]

    bm = bmesh.new()

    def sand_h(x, y):
        px = x * math.pi
        py = y * math.pi
        # Organic wind-blown sand ripples (periodic on 2.0)
        warp = 0.55 * math.sin(px * 2.0 + py * 1.0) + 0.35 * math.cos(py * 2.0 - px * 1.0)
        ripple = 0.018 * math.sin((px * 5.0 + py * 2.0) + warp)
        sub_rip = 0.008 * math.sin((px * 10.0 - py * 3.0) - warp * 0.7)
        dune = 0.014 * math.sin(px * 1.0 - 0.4) * math.cos(py * 1.0 + 0.6)
        return ripple + sub_rip + dune

    build_periodic_height_grid(bm, 84, sand_h, mat_idx=0)

    # Scatter subtle small coastal shells & sea-worn pebbles
    for _ in range(95):
        cx = rng.uniform(-1.0, 1.0)
        cy = rng.uniform(-1.0, 1.0)
        r = rng.uniform(0.014, 0.036)
        mat_idx = rng.choice([1, 1, 2])
        for dx, dy in wrap_shifts(cx, cy, 0.06):
            sub = bmesh.new()
            bmesh.ops.create_icosphere(sub, subdivisions=1, radius=r)
            bmesh.ops.scale(sub, vec=(1.25, 0.9, 0.45), verts=sub.verts)
            bmesh.ops.translate(sub, vec=(cx + dx, cy + dy, sand_h(cx, cy) + r * 0.18), verts=sub.verts)
            append_bmesh(bm, sub, mat_idx, smooth=True)
            sub.free()

    me = bpy.data.meshes.new("SandHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("SandHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=8, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)

    ao_factor = 0.66 + 0.34 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.15)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "sand-albedo.webp"), is_srgb=True, quality=91)
    save_array_webp(normal,       os.path.join(OUT_DIR, "sand-normal.webp"), is_srgb=False, quality=93)
    print(f"[SURFACE BAKE 3/4] sand (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# 4. Hand-Laid Mediterranean Limestone Resort Flagstone Road (road)
# ---------------------------------------------------------------------------
def build_road_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(704)

    mats = [
        # Warm sandy-earth mortar joints (replaces chalky cream tape!)
        make_organic_material("road_mortar", (0.28, 0.25, 0.18), (0.17, 0.15, 0.10), rough_base=0.92, noise_scale=24.0, bump_strength=0.30),
        make_organic_material("slab_light",  (0.56, 0.51, 0.41), (0.41, 0.37, 0.29), rough_base=0.72, noise_scale=12.0, bump_strength=0.22),
        make_organic_material("slab_warm",   (0.50, 0.45, 0.35), (0.35, 0.31, 0.24), rough_base=0.76, noise_scale=14.0, bump_strength=0.24),
        make_organic_material("slab_cool",   (0.45, 0.43, 0.37), (0.31, 0.29, 0.25), rough_base=0.70, noise_scale=13.0, bump_strength=0.24),
        make_organic_material("slab_mossy",  (0.42, 0.42, 0.31), (0.27, 0.28, 0.19), rough_base=0.80, noise_scale=16.0, bump_strength=0.26),
    ]

    bm = bmesh.new()
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=(2.6, 2.6, 0.08), verts=sub.verts)
    bmesh.ops.translate(sub, vec=(0.0, 0.0, -0.055), verts=sub.verts)
    append_bmesh(bm, sub, 0, smooth=False)
    sub.free()

    # 8 staggered ashlar Mediterranean flagstone courses summing to EXACTLY 2.0 per row
    row_h = 2.0 / 8.0
    patterns = [
        [0.40, 0.28, 0.36, 0.30, 0.34, 0.32],
        [0.32, 0.38, 0.26, 0.40, 0.30, 0.34],
        [0.36, 0.30, 0.38, 0.32, 0.28, 0.36],
        [0.28, 0.36, 0.34, 0.38, 0.32, 0.32],
    ]
    for r in range(8):
        yc = -1.0 + (r + 0.5) * row_h
        widths = patterns[r % len(patterns)]
        x_cur = -1.0 + ((r * 0.23) % 0.48)
        for w in widths:
            xc = ((x_cur + w * 0.5 + 1.0) % 2.0) - 1.0
            gap = 0.022
            mat_idx = rng.choices([1, 2, 3, 4], weights=[36, 32, 22, 10])[0]
            z_top = 0.046 + rng.uniform(-0.005, 0.006)
            add_wrapped_slab(
                bm, xc, yc, w - gap, row_h - gap, 0.072, z_top,
                mat_idx=mat_idx, bevel_w=0.015, rng=rng, noise_amp=0.005,
            )
            x_cur += w

    me = bpy.data.meshes.new("RoadHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("RoadHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=8, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)

    ao_factor = 0.48 + 0.52 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.28)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "road-albedo.webp"), is_srgb=True, quality=92)
    save_array_webp(normal,       os.path.join(OUT_DIR, "road-normal.webp"), is_srgb=False, quality=93)
    print(f"[SURFACE BAKE 4/4] road (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


def main():
    t_all = time.time()
    build_meadow_set(1024)
    build_cliff_set(1024)
    build_sand_set(1024)
    build_road_set(1024)
    print(f"[ALL SURFACE MEDITERRANEAN PBR TEXTURES COMPLETE in {time.time() - t_all:.1f}s]")


if __name__ == "__main__":
    main()
