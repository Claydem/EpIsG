"""
Immaculate Island — Seamless Cycles PBR Underground Texture Baker (Blender 5.3+)
Bakes 3 mathematically seamless 1024x1024 tileable PBR texture sets from real 3D
periodically-wrapped stone relief geometry using Cycles selected-to-active baking:
  1. cavern-floor-{albedo,normal,roughness}.webp  — Carved dark volcanic basalt & obsidian
     sanctuary flagstones with chiseled bevels, weathered cracks & damp mineral joints.
  2. cavern-rock-{albedo,normal}.webp             — Fractured subterranean volcanic basalt
     cliff strata with damp dark seams & subtle moss/lichen pockets.
  3. chamber-floor-{albedo,normal}.webp           — Carved octagonal occult crypt paving
     with tarnished antique-bronze corner diamond studs & chiseled ashlar mortar.

Outputs directly into game/public/art/underground/.
"""
import os
import math
import random
import time
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT_DIR = r"d:\Володимир Воловик\EpIslG"
OUT_DIR = os.path.join(ROOT_DIR, "game", "public", "art", "underground")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_stone_material(name, base_col, dark_col, rough_base=0.68, metal=0.0, noise_scale=12.0, bump_strength=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metal

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Multi-scale 3D organic chiseled basalt grain + fine mineral pitting (NO uniform Voronoi grid!)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = noise_scale * 0.65
    n1.inputs["Detail"].default_value = 10.0
    n1.inputs["Roughness"].default_value = 0.62
    n1.inputs["Distortion"].default_value = 0.55

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = noise_scale * 3.8
    n2.inputs["Detail"].default_value = 8.0
    n2.inputs["Roughness"].default_value = 0.76

    # Subtle anisotropic stone chisel striations + mineral flecks
    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = 'FLOAT'
    mix_f.inputs["Factor"].default_value = 0.42

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = 'RGBA'
    col_mix.inputs[6].default_value = (*dark_col, 1.0)
    col_mix.inputs[7].default_value = (*base_col, 1.0)

    # Roughness variation (damp dark mineral sheen vs dry chiseled slate)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.24
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = max(0.20, rough_base - 0.24)
    r_map.inputs["To Max"].default_value = min(0.95, rough_base + 0.16)

    # Micro surface chisel bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.014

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


def add_wrapped_slab(bm, cx, cy, sx, sy, sz, z_top, mat_idx, bevel_w=0.016, rng=None, noise_amp=0.008):
    """Add a beveled chiseled stone block wrapped seamlessly across the [-1, 1] x [-1, 1] tile domain."""
    # Check which toroidal shifts overlap [-1.25, +1.25]
    shifts_x = [0.0]
    shifts_y = [0.0]
    if cx - sx * 0.5 < -0.92:
        shifts_x.append(2.0)
    if cx + sx * 0.5 > 0.92:
        shifts_x.append(-2.0)
    if cy - sy * 0.5 < -0.92:
        shifts_y.append(2.0)
    if cy + sy * 0.5 > 0.92:
        shifts_y.append(-2.0)

    seed_base = rng.randint(1, 99999) if rng else 42
    for dx in shifts_x:
        for dy in shifts_y:
            sub = bmesh.new()
            bmesh.ops.create_cube(sub, size=1.0)
            bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts)
            # Bevel ONLY the 12 crisp outer box edges FIRST (before any top-face subdivision!)
            if bevel_w > 0:
                bmesh.ops.bevel(
                    sub, geom=sub.edges[:], offset=bevel_w, segments=2,
                    affect='EDGES', clamp_overlap=True,
                )
            bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=1, use_grid_fill=True)
            # Subtle hand-chiseled organic stone unevenness (deterministic per block!)
            lrng = random.Random(seed_base)
            for v in sub.verts:
                if v.co.z > sz * 0.15:
                    v.co.z += lrng.uniform(-1.0, 1.0) * noise_amp
            bmesh.ops.translate(sub, vec=(cx + dx, cy + dy, z_top - sz * 0.5), verts=sub.verts)
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
            sub.normal_update()
            # Mathematical guarantee: top face normals MUST point +Z (never flipped!)
            top_nz = sum(f.normal.z for f in sub.faces if f.calc_center_median().z > z_top - sz * 0.25)
            if top_nz < 0.0:
                bmesh.ops.reverse_faces(sub, faces=sub.faces[:])
            # Copy into target bmesh
            vmap = {}
            for v in sub.verts:
                vmap[v.index] = bm.verts.new(v.co)
            for f in sub.faces:
                nf = bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = mat_idx
                nf.smooth = True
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
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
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


def img_to_numpy(img):
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape((h, w, 4))


def bake_pass(high_obj, target_obj, target_mat, pass_type, tex_size=1024, samples=16, is_color=True):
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
    scene.render.bake.cage_extrusion = 0.24
    scene.render.bake.max_ray_distance = 0.65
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


# ---------------------------------------------------------------------------
# Tile 1: Main Cavern Sanctuary Flagstones (cavern-floor)
# ---------------------------------------------------------------------------
def build_cavern_floor_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(501)

    mats = [
        make_stone_material("mortar",       (0.055, 0.052, 0.072), (0.025, 0.022, 0.036), rough_base=0.86, noise_scale=22.0, bump_strength=0.30),
        make_stone_material("basalt_a",     (0.195, 0.185, 0.222), (0.115, 0.108, 0.138), rough_base=0.58, noise_scale=11.0, bump_strength=0.28),
        make_stone_material("basalt_b",     (0.162, 0.156, 0.190), (0.092, 0.088, 0.115), rough_base=0.50, noise_scale=13.0, bump_strength=0.30),
        make_stone_material("slate_warm",   (0.225, 0.205, 0.215), (0.135, 0.122, 0.134), rough_base=0.64, noise_scale=10.0, bump_strength=0.26),
        make_stone_material("obsidian_wet", (0.138, 0.132, 0.168), (0.078, 0.074, 0.102), rough_base=0.34, noise_scale=15.0, bump_strength=0.22),
    ]

    bm = bmesh.new()
    # Continuous recessed dark mortar bed across [-1.3, 1.3]
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=(2.6, 2.6, 0.08), verts=sub.verts)
    bmesh.ops.translate(sub, vec=(0.0, 0.0, -0.055), verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
    vmap = {v.index: bm.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = 0
    sub.free()

    # 6 staggered ashlar flagstone rows spanning Y in [-1, +1] (exact 2.0 period!)
    row_h = 2.0 / 6.0
    for r in range(6):
        yc = -1.0 + (r + 0.5) * row_h
        # Variable stone widths summing to EXACTLY 2.0 per row -> 100% periodic seamless tiling!
        patterns = [
            [0.52, 0.34, 0.44, 0.38, 0.32],
            [0.36, 0.48, 0.32, 0.46, 0.38],
            [0.44, 0.38, 0.50, 0.34, 0.34],
            [0.32, 0.44, 0.38, 0.52, 0.34],
            [0.48, 0.34, 0.42, 0.36, 0.40],
            [0.38, 0.46, 0.34, 0.44, 0.38],
        ]
        widths = patterns[r]
        x_cur = -1.0 + ((r * 0.27) % 0.55)
        for w in widths:
            xc = ((x_cur + w * 0.5 + 1.0) % 2.0) - 1.0
            gap = 0.022
            mat_idx = rng.choice([1, 1, 2, 2, 3, 4])
            z_top = 0.048 + rng.uniform(-0.007, 0.009)
            add_wrapped_slab(
                bm, xc, yc, w - gap, row_h - gap, 0.075, z_top,
                mat_idx=mat_idx, bevel_w=0.016, rng=rng, noise_amp=0.006,
            )
            x_cur += w

    me = bpy.data.meshes.new("CavernFloorHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("CavernFloorHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=10, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)
    rough = bake_pass(high, target, target_mat, 'ROUGHNESS', tex_size, samples=4, is_color=False)

    # Fold raytraced AO directly into albedo crevices for crisp museum-grade stone relief!
    ao_factor = 0.42 + 0.58 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.30)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "cavern-floor-albedo.webp"), is_srgb=True, quality=92)
    save_array_webp(normal,       os.path.join(OUT_DIR, "cavern-floor-normal.webp"), is_srgb=False, quality=94)
    save_array_webp(rough,        os.path.join(OUT_DIR, "cavern-floor-roughness.webp"), is_srgb=False, quality=90)
    print(f"[BAKE 1/3] cavern-floor (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Tile 2: Fractured Subterranean Volcanic Basalt Rock Wall (cavern-rock)
# ---------------------------------------------------------------------------
def build_cavern_rock_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(502)

    mats = [
        make_stone_material("crevice",    (0.042, 0.040, 0.056), (0.018, 0.016, 0.026), rough_base=0.90, noise_scale=18.0, bump_strength=0.35),
        make_stone_material("volcanic_a", (0.145, 0.138, 0.168), (0.072, 0.068, 0.088), rough_base=0.66, noise_scale=9.0,  bump_strength=0.34),
        make_stone_material("volcanic_b", (0.120, 0.122, 0.145), (0.058, 0.060, 0.075), rough_base=0.56, noise_scale=12.0, bump_strength=0.36),
        make_stone_material("damp_moss",  (0.115, 0.138, 0.125), (0.055, 0.072, 0.062), rough_base=0.72, noise_scale=14.0, bump_strength=0.32),
    ]

    bm = bmesh.new()
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=(2.6, 2.6, 0.08), verts=sub.verts)
    bmesh.ops.translate(sub, vec=(0.0, 0.0, -0.06), verts=sub.verts)
    vmap = {v.index: bm.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = 0
    sub.free()

    # Horizontal fractured volcanic strata courses (5 rough courses wrapped periodically)
    for r in range(5):
        yc = -1.0 + (r + 0.5) * 0.40
        n_blk = 4
        x_cur = -1.0 + (r % 2) * 0.25
        for bi in range(n_blk):
            w = 0.50
            xc = ((x_cur + w * 0.5 + 1.0) % 2.0) - 1.0
            mat_idx = rng.choice([1, 1, 2, 2, 3])
            z_top = 0.055 + rng.uniform(-0.014, 0.018)
            add_wrapped_slab(
                bm, xc, yc, w - 0.018, 0.382, 0.095, z_top,
                mat_idx=mat_idx, bevel_w=0.024, rng=rng, noise_amp=0.018,
            )
            x_cur += w

    me = bpy.data.meshes.new("CavernRockHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("CavernRockHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=10, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)

    ao_factor = 0.38 + 0.62 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.35)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "cavern-rock-albedo.webp"), is_srgb=True, quality=92)
    save_array_webp(normal,       os.path.join(OUT_DIR, "cavern-rock-normal.webp"), is_srgb=False, quality=94)
    print(f"[BAKE 2/3] cavern-rock (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------------------
# Tile 3: Purchased Crypt Chamber Carved Paving with Bronze Studs (chamber-floor)
# ---------------------------------------------------------------------------
def build_chamber_floor_set(tex_size=1024):
    t0 = time.time()
    clear_scene()
    rng = random.Random(503)

    mats = [
        make_stone_material("crypt_mortar", (0.048, 0.042, 0.062), (0.022, 0.018, 0.032), rough_base=0.88, noise_scale=20.0, bump_strength=0.26),
        make_stone_material("crypt_slate",  (0.215, 0.198, 0.238), (0.125, 0.114, 0.142), rough_base=0.52, noise_scale=12.0, bump_strength=0.22),
        make_stone_material("crypt_border", (0.175, 0.162, 0.198), (0.098, 0.090, 0.116), rough_base=0.56, noise_scale=14.0, bump_strength=0.24),
        make_stone_material("bronze_inlay", (0.480, 0.375, 0.210), (0.240, 0.195, 0.115), rough_base=0.38, metal=0.0, noise_scale=18.0, bump_strength=0.14),
    ]

    bm = bmesh.new()
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=(2.6, 2.6, 0.08), verts=sub.verts)
    bmesh.ops.translate(sub, vec=(0.0, 0.0, -0.055), verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
    vmap = {v.index: bm.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = 0
    sub.free()

    # 4x4 carved square-octagon crypt slabs with diamond bronze corner studs!
    step = 0.50
    for iy in range(4):
        for ix in range(4):
            xc = -1.0 + (ix + 0.5) * step
            yc = -1.0 + (iy + 0.5) * step
            mat_idx = 1 if (ix + iy) % 2 == 0 else 2
            add_wrapped_slab(
                bm, xc, yc, step - 0.026, step - 0.026, 0.072, 0.048 + rng.uniform(-0.004, 0.005),
                mat_idx=mat_idx, bevel_w=0.020, rng=rng, noise_amp=0.004,
            )
            # Small raised antique-bronze diamond stud at tile intersections
            sx_d = -1.0 + ix * step
            sy_d = -1.0 + iy * step
            for dx in (0.0, 2.0 if sx_d < -0.9 else 0.0):
                for dy in (0.0, 2.0 if sy_d < -0.9 else 0.0):
                    if dx > 0 and sx_d >= -0.9:
                        continue
                    if dy > 0 and sy_d >= -0.9:
                        continue
                    dsub = bmesh.new()
                    bmesh.ops.create_cube(dsub, size=0.095)
                    bmesh.ops.scale(dsub, vec=(1.0, 1.0, 0.55), verts=dsub.verts)
                    bmesh.ops.rotate(dsub, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.25, 3, 'Z'), verts=dsub.verts)
                    bmesh.ops.bevel(dsub, geom=dsub.edges[:], offset=0.012, segments=2, affect='EDGES', clamp_overlap=True)
                    bmesh.ops.translate(dsub, vec=(sx_d + dx, sy_d + dy, 0.036), verts=dsub.verts)
                    bmesh.ops.recalc_face_normals(dsub, faces=dsub.faces[:])
                    dm = {v.index: bm.verts.new(v.co) for v in dsub.verts}
                    for f in dsub.faces:
                        nf = bm.faces.new([dm[v.index] for v in f.verts])
                        nf.material_index = 3
                        nf.smooth = True
                    dsub.free()

    me = bpy.data.meshes.new("ChamberFloorHigh")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    high = bpy.data.objects.new("ChamberFloorHigh", me)
    bpy.context.collection.objects.link(high)

    target, target_mat = create_bake_plane(2.0)
    albedo = bake_pass(high, target, target_mat, 'DIFFUSE', tex_size, samples=4, is_color=True)
    ao = bake_pass(high, target, target_mat, 'AO', tex_size, samples=10, is_color=False)
    normal = bake_pass(high, target, target_mat, 'NORMAL', tex_size, samples=4, is_color=False)

    ao_factor = 0.42 + 0.58 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.30)
    albedo_baked = albedo.copy()
    albedo_baked[:, :, :3] = np.clip(albedo[:, :, :3] * ao_factor, 0.0, 1.0)

    save_array_webp(albedo_baked, os.path.join(OUT_DIR, "chamber-floor-albedo.webp"), is_srgb=True, quality=92)
    save_array_webp(normal,       os.path.join(OUT_DIR, "chamber-floor-normal.webp"), is_srgb=False, quality=94)
    print(f"[BAKE 3/3] chamber-floor (1024x1024) finished in {time.time() - t0:.1f}s", flush=True)


def main():
    t_all = time.time()
    build_cavern_floor_set(1024)
    build_cavern_rock_set(1024)
    build_chamber_floor_set(1024)
    print(f"[ALL UNDERGROUND SEAMLESS PBR TEXTURES COMPLETE in {time.time() - t_all:.1f}s]")


if __name__ == "__main__":
    main()
