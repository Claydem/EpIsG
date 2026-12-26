"""
Immaculate Island — Mathematically Seamless 1024x1024 Mediterranean Surface PBR Synthesizer
Generates crisp, organic, non-blobby, non-bricky 1024x1024 tileable PBR texture sets
(Albedo + Tangent-Space Normal) using periodic multi-octave gradient/ridged/Voronoi noise
and Sobel micro-height normal synthesis:
  1. meadow-{albedo,normal}.webp — Fine Mediterranean olive-sage grass blades, warm soil
     micro-texture & sunlit dry coastal meadow variation (ZERO chunky pebbles!).
  2. cliff-{albedo,normal}.webp  — Craggy fractured Mediterranean coastal limestone strata
     with ridged fissures, weathered ochre-grey rock faces & crevice moss (ZERO bricks!).
  3. sand-{albedo,normal}.webp   — Warm golden-ivory wind-rippled cove sand with fine grain
     and crisp directional dune-ripple normals (ZERO grey polka dots!).
  4. road-{albedo,normal}.webp   — Organic hand-laid Mediterranean resort limestone flagstones
     with irregular beveled slabs, warm sandy mortar joints & worn footpath patina.

Runs inside Blender 5.3 Python (`blender --background --python synth_surface_pbr.py`) in ~10s.
"""
import os
import math
import time
import bpy
import numpy as np

ROOT_DIR = r"d:\Володимир Воловик\EpIslG"
OUT_DIR = os.path.join(ROOT_DIR, "game", "public", "art", "surface")
os.makedirs(OUT_DIR, exist_ok=True)

SIZE = 1024


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a * (1.0 - t) + b * t


def periodic_value_noise(u, v, period_x, period_y, seed):
    """Exact tileable 2D value noise on [0, 1) x [0, 1) with integer periods."""
    rng = np.random.default_rng(seed)
    grid = rng.random((period_y, period_x), dtype=np.float32)

    fx = (u * period_x) % period_x
    fy = (v * period_y) % period_y
    ix0 = np.floor(fx).astype(np.int32) % period_x
    iy0 = np.floor(fy).astype(np.int32) % period_y
    ix1 = (ix0 + 1) % period_x
    iy1 = (iy0 + 1) % period_y

    tx = fx - np.floor(fx)
    ty = fy - np.floor(fy)
    tx = tx * tx * (3.0 - 2.0 * tx)
    ty = ty * ty * (3.0 - 2.0 * ty)

    c00 = grid[iy0, ix0]
    c10 = grid[iy0, ix1]
    c01 = grid[iy1, ix0]
    c11 = grid[iy1, ix1]
    return (c00 * (1.0 - tx) + c10 * tx) * (1.0 - ty) + (c01 * (1.0 - tx) + c11 * tx) * ty


def periodic_fbm(u, v, base_px, base_py, octaves=5, seed=100, gain=0.52):
    total = np.zeros_like(u, dtype=np.float32)
    amp = 1.0
    norm = 0.0
    px, py = base_px, base_py
    for i in range(octaves):
        total += periodic_value_noise(u, v, px, py, seed + i * 37) * amp
        norm += amp
        amp *= gain
        px *= 2
        py *= 2
    return total / norm


def periodic_ridged(u, v, base_px, base_py, octaves=5, seed=200, gain=0.52):
    total = np.zeros_like(u, dtype=np.float32)
    amp = 1.0
    norm = 0.0
    px, py = base_px, base_py
    for i in range(octaves):
        n = periodic_value_noise(u, v, px, py, seed + i * 53)
        r = 1.0 - np.abs(n * 2.0 - 1.0)
        r = r * r
        total += r * amp
        norm += amp
        amp *= gain
        px *= 2
        py *= 2
    return total / norm


def periodic_worley(u, v, cells_x, cells_y, seed=300, jitter=0.82):
    """Exact tileable Worley Voronoi (returns F1, F2-F1 edge distance, and cell ID)."""
    rng = np.random.default_rng(seed)
    px = rng.uniform(0.5 - jitter * 0.5, 0.5 + jitter * 0.5, (cells_y, cells_x)).astype(np.float32)
    py = rng.uniform(0.5 - jitter * 0.5, 0.5 + jitter * 0.5, (cells_y, cells_x)).astype(np.float32)
    cell_val = rng.random((cells_y, cells_x), dtype=np.float32)

    gx = u * cells_x
    gy = v * cells_y
    ix = np.floor(gx).astype(np.int32)
    iy = np.floor(gy).astype(np.int32)
    fx = gx - ix
    fy = gy - iy

    f1 = np.full_like(u, 1e6, dtype=np.float32)
    f2 = np.full_like(u, 1e6, dtype=np.float32)
    best_id = np.zeros_like(u, dtype=np.float32)

    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nx = (ix + dx) % cells_x
            ny = (iy + dy) % cells_y
            rx = dx + px[ny, nx] - fx
            ry = dy + py[ny, nx] - fy
            d = np.sqrt(rx * rx + ry * ry)
            closer1 = d < f1
            closer2 = (~closer1) & (d < f2)
            f2 = np.where(closer1, f1, np.where(closer2, d, f2))
            f1 = np.where(closer1, d, f1)
            best_id = np.where(closer1, cell_val[ny, nx], best_id)

    return f1, (f2 - f1), best_id


def height_to_normal(height, strength=3.0):
    """Sobel 3x3 periodic tangent-space normal map from scalar heightfield [0..1]."""
    tl = np.roll(np.roll(height,  1, axis=0),  1, axis=1)
    t  = np.roll(height,  1, axis=0)
    tr = np.roll(np.roll(height,  1, axis=0), -1, axis=1)
    l  = np.roll(height,  1, axis=1)
    r  = np.roll(height, -1, axis=1)
    bl = np.roll(np.roll(height, -1, axis=0),  1, axis=1)
    b  = np.roll(height, -1, axis=0)
    br = np.roll(np.roll(height, -1, axis=0), -1, axis=1)

    dx = (tr + 2.0 * r + br - (tl + 2.0 * l + bl)) * strength
    dy = (bl + 2.0 * b + br - (tl + 2.0 * t + tr)) * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.empty((height.shape[0], height.shape[1], 3), dtype=np.float32)
    nrm[:, :, 0] = nx * inv_len * 0.5 + 0.5
    nrm[:, :, 1] = ny * inv_len * 0.5 + 0.5
    nrm[:, :, 2] = nz * inv_len * 0.5 + 0.5
    return np.clip(nrm, 0.0, 1.0)


def save_webp(rgb, path, is_srgb=True, quality=92):
    h, w, _ = rgb.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb, 0.0, 1.0)
    img = bpy.data.images.new("TempOut", width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    scene = bpy.context.scene
    scene.render.image_settings.file_format = 'WEBP'
    scene.render.image_settings.quality = quality
    scene.render.image_settings.color_mode = 'RGB'
    img.save_render(path, scene=scene)
    bpy.data.images.remove(img)


def make_uv(size=SIZE):
    lin = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    u, v = np.meshgrid(lin, lin)
    return u, v


# ---------------------------------------------------------------------------
# 1. MEDITERRANEAN COASTAL MEADOW (fine natural grass blades + sunlit herbs + earth)
# ---------------------------------------------------------------------------
def synth_meadow(u, v):
    t0 = time.time()
    # Broad natural biome patches (lush olive turf vs sun-warmed dry Mediterranean grass)
    broad = periodic_fbm(u, v, 4, 4, octaves=4, seed=101, gain=0.52)
    mid = periodic_fbm(u, v, 10, 10, octaves=4, seed=131, gain=0.54)

    # Anisotropic crossed fine grass blade layers (directional high-frequency turf!)
    warp_u = (periodic_fbm(u, v, 8, 8, octaves=3, seed=151) - 0.5) * 0.035
    warp_v = (periodic_fbm(u, v, 8, 8, octaves=3, seed=167) - 0.5) * 0.035
    u1 = (u + warp_u) % 1.0
    v1 = (v + warp_v) % 1.0

    blades_a = periodic_fbm(u1, v1, 96, 28, octaves=3, seed=181, gain=0.55)
    blades_b = periodic_fbm(u1, v1, 32, 96, octaves=3, seed=197, gain=0.55)
    fine_grain = periodic_value_noise(u, v, 256, 256, seed=211)
    tuft_mask = smoothstep(0.32, 0.74, periodic_fbm(u, v, 24, 24, octaves=3, seed=223))

    blades = np.maximum(blades_a, blades_b * 0.94)
    blade_sharp = smoothstep(0.28, 0.78, blades * 0.75 + fine_grain * 0.25)

    # Natural earthy soil & dry Mediterranean olive/sage/straw palette (sRGB)
    soil_col   = np.array([0.33, 0.30, 0.20], dtype=np.float32)
    deep_olive = np.array([0.27, 0.36, 0.17], dtype=np.float32)
    med_olive  = np.array([0.38, 0.46, 0.23], dtype=np.float32)
    sun_sage   = np.array([0.49, 0.53, 0.29], dtype=np.float32)
    dry_straw  = np.array([0.59, 0.55, 0.34], dtype=np.float32)

    turf_col = lerp(deep_olive, med_olive, smoothstep(0.25, 0.75, broad)[..., None])
    turf_col = lerp(turf_col, sun_sage, smoothstep(0.45, 0.85, mid * 0.65 + tuft_mask * 0.35)[..., None] * 0.65)
    turf_col = lerp(turf_col, dry_straw, smoothstep(0.62, 0.90, broad * 0.55 + mid * 0.45)[..., None] * 0.42)

    # Blend visible warm coastal earth micro-crevices beneath grass blades
    grass_cover = smoothstep(0.18, 0.55, blade_sharp * 0.78 + tuft_mask * 0.22)
    col = lerp(soil_col, turf_col, grass_cover[..., None])
    # Highlight sunlit blade tips and darken crevices slightly
    col *= (0.84 + 0.30 * blade_sharp)[..., None]
    # Subtle fine wild chamomile / limestone dust flecks (tiny, natural)
    speck = smoothstep(0.965, 0.992, periodic_value_noise(u, v, 128, 128, seed=241))
    col = lerp(col, np.array([0.74, 0.71, 0.56], dtype=np.float32), speck[..., None] * 0.35)

    height = np.clip(blade_sharp * 0.58 + tuft_mask * 0.24 + mid * 0.18, 0.0, 1.0)
    normal = height_to_normal(height, strength=2.6)

    save_webp(col, os.path.join(OUT_DIR, "meadow-albedo.webp"), is_srgb=True, quality=91)
    save_webp(normal, os.path.join(OUT_DIR, "meadow-normal.webp"), is_srgb=False, quality=92)
    print(f"[SYNTH 1/4] meadow finished in {time.time() - t0:.2f}s", flush=True)


# ---------------------------------------------------------------------------
# 2. MEDITERRANEAN COASTAL LIMESTONE CLIFF ROCK (fractured crags & geological strata)
# ---------------------------------------------------------------------------
def synth_cliff(u, v):
    t0 = time.time()
    # Domain warp for organic geological strata & jagged limestone fractures
    wu = (periodic_fbm(u, v, 6, 6, octaves=4, seed=307) - 0.5) * 0.14
    wv = (periodic_fbm(u, v, 6, 6, octaves=4, seed=317) - 0.5) * 0.10
    uw = (u + wu) % 1.0
    vw = (v + wv) % 1.0

    # Stratified rock bands + sharp ridged fractures + multi-scale Voronoi crag facets
    strata = periodic_ridged(uw, vw, 4, 12, octaves=5, seed=331, gain=0.54)
    crag = periodic_ridged(uw, vw, 10, 10, octaves=5, seed=349, gain=0.52)
    _, edge_big, cell_big = periodic_worley(uw, vw, 7, 5, seed=367, jitter=0.90)
    _, edge_small, _ = periodic_worley(uw, vw, 18, 14, seed=383, jitter=0.88)
    grit = periodic_fbm(u, v, 48, 48, octaves=3, seed=397)

    # Deep natural rock crevices along Voronoi fracture joints & ridge valleys
    crack_big = smoothstep(0.0, 0.095, edge_big)
    crack_sm = smoothstep(0.0, 0.075, edge_small)
    crevice = np.minimum(crack_big, 0.35 + 0.65 * crack_sm)

    # Geological heightfield
    height = np.clip(
        (strata * 0.42 + crag * 0.36 + grit * 0.22) * (0.28 + 0.72 * crevice),
        0.0,
        1.0,
    )

    # Mediterranean warm coastal limestone & weathered slate colors (sRGB)
    dark_fissure = np.array([0.19, 0.18, 0.15], dtype=np.float32)
    slate_rock   = np.array([0.44, 0.43, 0.39], dtype=np.float32)
    warm_lime    = np.array([0.60, 0.56, 0.47], dtype=np.float32)
    pale_ridge   = np.array([0.74, 0.70, 0.60], dtype=np.float32)
    ochre_vein   = np.array([0.62, 0.52, 0.37], dtype=np.float32)
    moss_col     = np.array([0.33, 0.40, 0.21], dtype=np.float32)

    base = lerp(slate_rock, warm_lime, smoothstep(0.20, 0.80, cell_big * 0.5 + strata * 0.5)[..., None])
    base = lerp(base, ochre_vein, smoothstep(0.52, 0.85, periodic_fbm(uw, vw, 5, 10, octaves=3, seed=409))[..., None] * 0.45)
    base = lerp(base, pale_ridge, smoothstep(0.62, 0.92, height)[..., None] * 0.65)
    # Darken crevices strongly for crisp 3D cliff readability
    col = lerp(dark_fissure, base, smoothstep(0.06, 0.48, crevice)[..., None])
    # Subtle coastal lichen/moss tucked ONLY in crevices & damper horizontal seams
    moss_mask = (1.0 - smoothstep(0.08, 0.42, crevice)) * smoothstep(0.55, 0.85, periodic_fbm(u, v, 8, 8, octaves=3, seed=421))
    col = lerp(col, moss_col, moss_mask[..., None] * 0.52)
    col *= (0.88 + 0.22 * grit)[..., None]

    normal = height_to_normal(height, strength=4.2)

    save_webp(col, os.path.join(OUT_DIR, "cliff-albedo.webp"), is_srgb=True, quality=92)
    save_webp(normal, os.path.join(OUT_DIR, "cliff-normal.webp"), is_srgb=False, quality=93)
    print(f"[SYNTH 2/4] cliff finished in {time.time() - t0:.2f}s", flush=True)


# ---------------------------------------------------------------------------
# 3. WARM SUNLIT WIND-RIPPLED MEDITERRANEAN BEACH SAND (sand)
# ---------------------------------------------------------------------------
def synth_sand(u, v):
    t0 = time.time()
    # Organic domain-warped wind ripples across warm Mediterranean beach sand
    warp = periodic_fbm(u, v, 4, 4, octaves=4, seed=503) * 0.14
    phase_a = (u * 8.0 + v * 3.0 + warp * 5.2) * math.tau
    phase_b = (u * 16.0 - v * 4.0 - warp * 3.5) * math.tau
    ripple_a = 0.5 + 0.5 * np.sin(phase_a)
    ripple_b = 0.5 + 0.5 * np.sin(phase_b)
    # Sharpened natural asymmetric sand-ripple crests
    ripples = np.power(ripple_a, 1.35) * 0.72 + ripple_b * 0.28

    broad = periodic_fbm(u, v, 4, 4, octaves=3, seed=521)
    fine_sand = periodic_value_noise(u, v, 256, 256, seed=541)
    mid_grain = periodic_fbm(u, v, 64, 64, octaves=2, seed=557)

    # Warm golden-ivory Mediterranean beach sand palette (sRGB — NEVER dull grey!)
    trough_sand = np.array([0.69, 0.59, 0.41], dtype=np.float32)
    mid_sand    = np.array([0.81, 0.72, 0.53], dtype=np.float32)
    crest_sand  = np.array([0.90, 0.83, 0.65], dtype=np.float32)

    col = lerp(trough_sand, mid_sand, smoothstep(0.15, 0.75, ripples * 0.7 + broad * 0.3)[..., None])
    col = lerp(col, crest_sand, smoothstep(0.58, 0.94, ripples)[..., None] * 0.65)
    # Fine warm quartz/shell sparkle & sand micro-grain
    col *= (0.93 + 0.13 * (fine_sand * 0.6 + mid_grain * 0.4))[..., None]
    sparkle = smoothstep(0.975, 0.996, fine_sand)
    col = lerp(col, np.array([0.97, 0.94, 0.85], dtype=np.float32), sparkle[..., None] * 0.45)

    height = np.clip(ripples * 0.68 + broad * 0.18 + fine_sand * 0.14, 0.0, 1.0)
    normal = height_to_normal(height, strength=2.2)

    save_webp(col, os.path.join(OUT_DIR, "sand-albedo.webp"), is_srgb=True, quality=91)
    save_webp(normal, os.path.join(OUT_DIR, "sand-normal.webp"), is_srgb=False, quality=92)
    print(f"[SYNTH 3/4] sand finished in {time.time() - t0:.2f}s", flush=True)


# ---------------------------------------------------------------------------
# 4. HAND-LAID MEDITERRANEAN LIMESTONE RESORT FLAGSTONE ROAD (road)
# ---------------------------------------------------------------------------
def synth_road(u, v):
    t0 = time.time()
    # Irregular hand-laid Mediterranean limestone cobblestones / flagstones (Voronoi + slight ashlar order)
    # Slight organic warp on joints so stones look hand-cut & weathered rather than rigid Excel grid
    wu = (periodic_fbm(u, v, 14, 14, octaves=3, seed=601) - 0.5) * 0.016
    wv = (periodic_fbm(u, v, 14, 14, octaves=3, seed=613) - 0.5) * 0.016
    uw = (u + wu) % 1.0
    vw = (v + wv) % 1.0

    # 8x6 running-bond staggered flagstone layout with organic hand-cut mortar & beveled slabs
    rows = 8
    ry_f = vw * rows
    row_idx = np.floor(ry_f).astype(np.int32) % rows
    ry = ry_f - np.floor(ry_f)

    # Row-staggered columns (6 stones per row) with subtle per-row offset
    cols = 6
    row_shift = ((row_idx % 2) * 0.5 + (row_idx * 0.17) % 0.35).astype(np.float32)
    rx_f = (uw * cols + row_shift) % cols
    col_idx = np.floor(rx_f).astype(np.int32) % cols
    rx = rx_f - np.floor(rx_f)

    # Deterministic per-stone tone & height hash
    rng = np.random.default_rng(641)
    stone_tone = rng.random((rows, cols), dtype=np.float32)[row_idx, col_idx]
    stone_warm = rng.random((rows, cols), dtype=np.float32)[row_idx, col_idx]
    stone_h    = rng.uniform(0.84, 1.0, (rows, cols)).astype(np.float32)[row_idx, col_idx]

    # Rounded beveled stone edges with warm sandy mortar seams
    dx = np.minimum(rx, 1.0 - rx)
    dy = np.minimum(ry, 1.0 - ry)
    # Soft corner rounding (kills sharp notched corners!)
    corner_r = 0.09
    cx = np.maximum(0.0, corner_r - dx)
    cy = np.maximum(0.0, corner_r - dy)
    edge_dist = np.minimum(dx, dy) - (np.sqrt(cx * cx + cy * cy) - np.maximum(cx, cy)) * 0.55

    mortar_w = 0.045
    bevel = smoothstep(mortar_w, mortar_w + 0.075, edge_dist)
    slab_mask = smoothstep(mortar_w - 0.012, mortar_w + 0.025, edge_dist)

    surf_grain = periodic_fbm(u, v, 24, 24, octaves=4, seed=653)
    fine_grit = periodic_value_noise(u, v, 192, 192, seed=661)
    wear = periodic_fbm(u, v, 6, 6, octaves=3, seed=673)

    # Warm sun-bleached Mediterranean limestone resort cobble palette (sRGB)
    mortar_col = np.array([0.36, 0.32, 0.23], dtype=np.float32)
    moss_seam  = np.array([0.31, 0.35, 0.21], dtype=np.float32)
    slab_pale  = np.array([0.74, 0.69, 0.58], dtype=np.float32)
    slab_warm  = np.array([0.66, 0.59, 0.47], dtype=np.float32)
    slab_cool  = np.array([0.58, 0.56, 0.49], dtype=np.float32)

    slab_col = lerp(slab_cool, slab_warm, stone_tone[..., None])
    slab_col = lerp(slab_col, slab_pale, smoothstep(0.35, 0.85, stone_warm)[..., None] * 0.65)
    slab_col *= (0.86 + 0.22 * surf_grain + 0.06 * fine_grit)[..., None]
    # Subtle dusty sunlit wear in center & weathered bevel AO near seams
    slab_col *= (0.78 + 0.22 * bevel)[..., None]

    seam_col = lerp(mortar_col, moss_seam, smoothstep(0.55, 0.85, wear)[..., None] * 0.45)
    col = lerp(seam_col, slab_col, slab_mask[..., None])

    height = np.clip(
        lerp(0.18 + 0.12 * surf_grain, stone_h * (0.68 + 0.22 * bevel + 0.10 * surf_grain), slab_mask),
        0.0,
        1.0,
    )
    normal = height_to_normal(height, strength=3.4)

    save_webp(col, os.path.join(OUT_DIR, "road-albedo.webp"), is_srgb=True, quality=92)
    save_webp(normal, os.path.join(OUT_DIR, "road-normal.webp"), is_srgb=False, quality=93)
    print(f"[SYNTH 4/4] road finished in {time.time() - t0:.2f}s", flush=True)


def main():
    t_all = time.time()
    u, v = make_uv(SIZE)
    synth_meadow(u, v)
    synth_cliff(u, v)
    synth_sand(u, v)
    synth_road(u, v)
    print(f"[ALL 4 SEAMLESS MEDITERRANEAN PBR SETS COMPLETE in {time.time() - t_all:.2f}s]")


if __name__ == "__main__":
    main()
