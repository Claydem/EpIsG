"""
Immaculate Island — Sculpted Underground Cavern & Sanctum 3D Kit Builder (Blender 5.3+)
Builds 8 museum-grade instanced subterranean environment prototypes sharing ONE single
2K Cycles-baked WebP PBR atlas (underground-pack-{albedo,normal,spec,emissive}.webp)
exported to game/public/art/challenge/models/underground-pack.babylon:

  1. ug-proto-cliff-0      — Sculpted volcanic basalt cliff outcrop with faceted amethyst geode veins
  2. ug-proto-cliff-1      — Stepped basalt cavern buttress & twin stalagmite spires with emerald-violet veins
  3. ug-proto-stalagmite-0 — Clustered craggy cavern stalagmites & fallen carved temple column drum
  4. ug-proto-arch-0       — Sunken cyclopean Lovecraftian gothic archway with curling bronze wave keystone
  5. ug-proto-brazier-0    — Carved obsidian & oxidized-bronze standing subterranean brazier pillar
  6. ug-proto-crystal-0    — Multi-shard glowing amethyst crystal outcrop on fractured dark rock
  7. ug-proto-stairwell    — Grand carved-stone descent stairwell & arched iron entry portal (for syncEntries)
  8. ug-proto-lift         — Victorian-Gothic wrought-iron & tarnished-brass cage lift platform (for syncDungeon)

Zero AI plastic look: uses Voxel/Displacement basalt sculpting, beveled masonry, hand-carved bronze
curves, Metallic=0 Cycles Albedo + AO baking, Tangent Normal, Specular & Emissive passes.
"""
import os
import sys
import math
import json
import time
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

ROOT_DIR = r"d:\Володимир Воловик\EpIslG"
BLENDER_DIR = os.path.join(ROOT_DIR, "assets", "blender")
MODELS_DIR = os.path.join(ROOT_DIR, "game", "public", "art", "challenge", "models")
os.makedirs(MODELS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# 1. Procedural Cycles Materials (Metallic=0 for Albedo + true Roughness/Emissive)
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def make_mat(name, base_c, dark_c, rough=0.72, spec_val=0.35, emit_c=None, emit_s=0.0, scale=9.0, bump_s=0.25):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_val

        tc = nt.nodes.new("ShaderNodeTexCoord")
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale
        n1.inputs["Detail"].default_value = 8.0
        n1.inputs["Roughness"].default_value = 0.65

        cm = nt.nodes.new("ShaderNodeMix")
        cm.data_type = 'RGBA'
        cm.inputs[6].default_value = (*dark_c, 1.0)
        cm.inputs[7].default_value = (*base_c, 1.0)

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_s
        bmp.inputs["Distance"].default_value = 0.02

        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
        nt.links.new(n1.outputs["Fac"], cm.inputs["Factor"])
        nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(n1.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

        if emit_c is not None and emit_s > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emit_c, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_s

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats[name] = m

    make_mat("basalt_dark",    (0.155, 0.148, 0.185), (0.068, 0.064, 0.088), rough=0.72, spec_val=0.32, scale=6.5, bump_s=0.35)
    make_mat("basalt_wet",     (0.115, 0.112, 0.145), (0.045, 0.044, 0.064), rough=0.36, spec_val=0.68, scale=8.0, bump_s=0.28)
    make_mat("granite_carved", (0.285, 0.272, 0.295), (0.165, 0.155, 0.180), rough=0.66, spec_val=0.36, scale=10.0, bump_s=0.24)
    make_mat("granite_moss",   (0.165, 0.195, 0.170), (0.085, 0.110, 0.095), rough=0.80, spec_val=0.20, scale=11.0, bump_s=0.32)
    make_mat("bronze_aged",    (0.360, 0.290, 0.185), (0.165, 0.155, 0.115), rough=0.40, spec_val=0.74, scale=14.0, bump_s=0.14)
    make_mat("brass_bright",   (0.620, 0.495, 0.245), (0.340, 0.265, 0.135), rough=0.28, spec_val=0.88, scale=16.0, bump_s=0.10)
    make_mat("verdigris",      (0.175, 0.340, 0.310), (0.085, 0.190, 0.175), rough=0.58, spec_val=0.42, scale=12.0, bump_s=0.20)
    make_mat("iron_forged",    (0.135, 0.138, 0.155), (0.055, 0.056, 0.068), rough=0.44, spec_val=0.66, scale=18.0, bump_s=0.18)
    make_mat("void_dark",      (0.025, 0.022, 0.036), (0.012, 0.010, 0.018), rough=0.92, spec_val=0.08, scale=8.0, bump_s=0.12)
    make_mat("amethyst_glow",  (0.680, 0.320, 0.960), (0.360, 0.140, 0.680), rough=0.22, spec_val=0.92, emit_c=(0.76, 0.36, 1.00), emit_s=1.45, scale=10.0, bump_s=0.12)
    make_mat("cyan_crystal",   (0.240, 0.840, 0.920), (0.100, 0.460, 0.580), rough=0.24, spec_val=0.90, emit_c=(0.24, 0.88, 0.96), emit_s=1.35, scale=10.0, bump_s=0.12)
    make_mat("ember_glow",     (0.950, 0.440, 0.120), (0.620, 0.180, 0.050), rough=0.42, spec_val=0.45, emit_c=(1.00, 0.50, 0.14), emit_s=1.55, scale=14.0, bump_s=0.18)
    make_mat("lantern_amber",  (0.980, 0.780, 0.420), (0.820, 0.520, 0.180), rough=0.25, spec_val=0.75, emit_c=(1.00, 0.78, 0.38), emit_s=1.55, scale=12.0, bump_s=0.06)
    return mats


# ---------------------------------------------------------------------------
# 2. Compact Geometry Builder Helper
# ---------------------------------------------------------------------------
class KitBuilder:
    def __init__(self, mats):
        self.mats = mats
        self.mat_list = []
        self.mat_map = {}
        self.bm = bmesh.new()

    def midx(self, key):
        if key not in self.mat_map:
            self.mat_map[key] = len(self.mat_list)
            self.mat_list.append(key)
        return self.mat_map[key]

    def _add(self, sub, key, smooth=True):
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        mi = self.midx(key)
        vmap = {v.index: self.bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        sub.free()

    def box(self, key, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, smooth=False):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0)
        bmesh.ops.scale(b, vec=(sx, sy, sz), verts=b.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
        if any(rot):
            bmesh.ops.rotate(b, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b.verts)
        bmesh.ops.translate(b, vec=(cx, cy, cz), verts=b.verts)
        self._add(b, key, smooth=smooth)

    def cyl(self, key, cx, cy, cz, r1, r2, h, segs=12, rot=(0, 0, 0), smooth=True):
        b = bmesh.new()
        bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(rot):
            bmesh.ops.rotate(b, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b.verts)
        bmesh.ops.translate(b, vec=(cx, cy, cz), verts=b.verts)
        self._add(b, key, smooth=smooth)

    def rock_spire(self, key, cx, cy, z0, r_bot, r_top, h, segs=10, rings=7, seed=1, lean=(0.0, 0.0), twist=0.35):
        """Sculpted craggy volcanic basalt spire with layered horizontal rock strata & organic facets."""
        rng = random.Random(seed)
        b = bmesh.new()
        grid = []
        for ir in range(rings + 1):
            t = ir / float(rings)
            z = z0 + h * t
            # Layered stepped basalt strata profile
            strata = 1.0 + 0.14 * math.sin(t * math.pi * 4.2 + seed) + 0.07 * math.cos(t * math.pi * 9.0)
            rad = (r_bot * (1.0 - t) + r_top * t) * (1.0 - 0.15 * t * t) * strata
            row = []
            for ik in range(segs):
                a = 2.0 * math.pi * ik / segs + t * twist
                crag = 0.78 + 0.38 * (0.5 + 0.5 * math.sin(a * 3.0 + seed * 1.7 + t * 2.5))
                crag += rng.uniform(-0.10, 0.10) * (1.0 - 0.4 * t)
                rr = max(0.03, rad * crag)
                px = cx + lean[0] * t * h + math.cos(a) * rr
                py = cy + lean[1] * t * h + math.sin(a) * rr
                pz = z + (0.0 if ir == 0 else rng.uniform(-0.04, 0.04) * h * 0.15)
                row.append(b.verts.new((px, py, pz)))
            grid.append(row)
        for ir in range(rings):
            for ik in range(segs):
                nk = (ik + 1) % segs
                b.faces.new((grid[ir][ik], grid[ir][nk], grid[ir + 1][nk], grid[ir + 1][ik]))
        # Cap bottom & pointed craggy crown
        b.faces.new(list(reversed(grid[0])))
        apex = b.verts.new((cx + lean[0] * h, cy + lean[1] * h, z0 + h + max(0.05, r_top * 0.6)))
        for ik in range(segs):
            b.faces.new((grid[-1][ik], grid[-1][(ik + 1) % segs], apex))
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        self._add(b, key, smooth=False)

    def crystal_shard(self, key, base, dir_vec, length, radius, sides=6):
        """Sharp faceted hexagonal luminous mineral crystal prism with beveled pyramidal tip."""
        d = Vector(dir_vec).normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        u = up.cross(d).normalized()
        v = d.cross(u).normalized()
        o = Vector(base)
        b = bmesh.new()
        r_bot, r_mid = [], []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            off = u * math.cos(a) + v * math.sin(a)
            r_bot.append(b.verts.new(o + off * (radius * 0.92)))
            r_mid.append(b.verts.new(o + d * (length * 0.76) + off * (radius * 0.78)))
        tip = b.verts.new(o + d * length)
        for k in range(sides):
            nk = (k + 1) % sides
            b.faces.new((r_bot[k], r_bot[nk], r_mid[nk], r_mid[k]))
            b.faces.new((r_mid[k], r_mid[nk], tip))
        b.faces.new(list(reversed(r_bot)))
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        self._add(b, key, smooth=False)

    def tube(self, key, pts, radius=0.03, segs=7, closed=False):
        if len(pts) < 2:
            return
        b = bmesh.new()
        vecs = [Vector(p) for p in pts]
        n = len(vecs)
        rings = []
        for i, p in enumerate(vecs):
            if closed:
                t = (vecs[(i + 1) % n] - vecs[(i - 1) % n]).normalized()
            elif i == 0:
                t = (vecs[1] - vecs[0]).normalized()
            elif i == n - 1:
                t = (vecs[-1] - vecs[-2]).normalized()
            else:
                t = (vecs[i + 1] - vecs[i - 1]).normalized()
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = ref.cross(t).normalized()
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            ring = [b.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r) for k in range(segs)]
            rings.append(ring)
        cnt = n if closed else n - 1
        for i in range(cnt):
            ni = (i + 1) % n
            for k in range(segs):
                nk = (k + 1) % segs
                b.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b.faces.new(list(reversed(rings[0])))
            b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        self._add(b, key, smooth=True)

    def strut(self, key, p0, p1, radius=0.02, segs=6):
        self.tube(key, [p0, p1], radius=radius, segs=segs, closed=False)

    def finalize(self, name, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(self.mats[mk])
        obj = bpy.data.objects.new(name, me)
        obj.location = loc
        bpy.context.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# 3. Build All 8 Museum-Grade Subterranean Environment Prototypes
# ---------------------------------------------------------------------------
def build_cliff_0(mats, loc):
    """Sculpted volcanic basalt cavern cliff outcrop with faceted glowing amethyst geode cluster."""
    kb = KitBuilder(mats)
    kb.rock_spire("basalt_dark",  0.00,  0.00, 0.0, 1.45, 0.34, 4.45, segs=12, rings=8, seed=11, lean=(0.06, -0.05))
    kb.rock_spire("basalt_wet",  -0.88, -0.35, 0.0, 0.96, 0.24, 2.75, segs=10, rings=6, seed=12, lean=(-0.09, -0.04))
    kb.rock_spire("basalt_dark",  0.86,  0.30, 0.0, 1.04, 0.28, 3.15, segs=10, rings=6, seed=13, lean=(0.08, 0.05))
    kb.rock_spire("granite_moss", 0.18, -0.92, 0.0, 0.78, 0.22, 1.38, segs=9,  rings=5, seed=14, lean=(0.02, -0.08))
    # Hero faceted glowing amethyst crystal geode erupting from front cleft!
    for base, dvec, ln, rd in (
        ((0.28, -0.78, 0.55), ( 0.24, -0.68, 0.78), 1.48, 0.17),
        ((0.06, -0.84, 0.42), (-0.18, -0.74, 0.72), 1.12, 0.13),
        ((0.52, -0.62, 0.48), ( 0.48, -0.52, 0.74), 0.96, 0.12),
        ((-0.44,-0.74, 0.36), (-0.36, -0.64, 0.68), 0.84, 0.10),
        ((0.18, -0.72, 1.05), ( 0.12, -0.58, 0.84), 0.76, 0.09),
    ):
        kb.crystal_shard("amethyst_glow", base, dvec, ln, rd, sides=6)
    return kb.finalize("ug-proto-cliff-0", loc)


def build_cliff_1(mats, loc):
    """Broad stepped subterranean basalt buttress & twin spires with abyssal cyan-violet crystals."""
    kb = KitBuilder(mats)
    kb.rock_spire("basalt_wet",   0.00,  0.12, 0.0, 1.62, 0.45, 3.85, segs=12, rings=8, seed=21, lean=(-0.04, 0.04))
    kb.rock_spire("basalt_dark", -1.05,  0.02, 0.0, 0.92, 0.22, 2.95, segs=10, rings=6, seed=22, lean=(-0.10, -0.02))
    kb.rock_spire("basalt_dark",  0.98, -0.22, 0.0, 1.02, 0.26, 2.35, segs=10, rings=6, seed=23, lean=(0.11, -0.05))
    kb.rock_spire("granite_moss",-0.42, -0.96, 0.0, 0.85, 0.30, 1.12, segs=9,  rings=4, seed=24, lean=(-0.03, -0.06))
    for base, dvec, ln, rd, ck in (
        ((-0.26, -0.82, 0.48), (-0.22, -0.70, 0.72), 1.32, 0.15, "cyan_crystal"),
        (( 0.08, -0.86, 0.42), ( 0.18, -0.76, 0.68), 1.04, 0.12, "amethyst_glow"),
        ((-0.54, -0.68, 0.40), (-0.52, -0.52, 0.70), 0.88, 0.11, "cyan_crystal"),
        (( 0.46, -0.72, 0.36), ( 0.42, -0.62, 0.66), 0.78, 0.10, "amethyst_glow"),
    ):
        kb.crystal_shard(ck, base, dvec, ln, rd, sides=6)
    return kb.finalize("ug-proto-cliff-1", loc)


def build_stalagmite_0(mats, loc):
    """Clustered subterranean basalt stalagmite spires + fallen ancient fluted granite drum."""
    kb = KitBuilder(mats)
    kb.rock_spire("basalt_dark",  0.00,  0.00, 0.0, 0.88, 0.16, 3.65, segs=10, rings=7, seed=31, lean=(0.04, -0.03))
    kb.rock_spire("basalt_wet",   0.62, -0.28, 0.0, 0.56, 0.11, 2.25, segs=9,  rings=6, seed=32, lean=(0.08, -0.04))
    kb.rock_spire("basalt_dark", -0.54,  0.34, 0.0, 0.52, 0.10, 1.85, segs=8,  rings=5, seed=33, lean=(-0.07, 0.06))
    # Fallen mossy ancient temple column drum resting beside the stalagmites
    kb.cyl("granite_carved", -0.62, -0.58, 0.28, 0.32, 0.30, 0.86, segs=12, rot=(1.38, 0.15, 0.65), smooth=False)
    kb.crystal_shard("amethyst_glow", (0.22, -0.42, 0.26), (0.32, -0.64, 0.72), 0.82, 0.10)
    return kb.finalize("ug-proto-stalagmite-0", loc)


def build_ruin_arch_0(mats, loc):
    """Monumental sunken Lovecraftian cyclopean archway & monolith pillars with bronze wave relief."""
    kb = KitBuilder(mats)
    # Stepped weathered basalt & granite dais plinths under both piers
    for sgn in (-1.0, 1.0):
        px = sgn * 1.48
        kb.box("basalt_dark",    px, 0.0, 0.18, 1.18, 1.14, 0.36, bevel=0.022)
        kb.box("granite_carved", px, 0.0, 0.44, 0.98, 0.96, 0.18, bevel=0.016)
        # Rusticated ashlar column pier courses
        for ci in range(5):
            w_c = 0.78 if ci % 2 == 0 else 0.74
            mk = "granite_carved" if ci % 2 == 0 else "basalt_wet"
            kb.box(mk, px, 0.0, 0.72 + ci * 0.42, w_c, w_c, 0.38, bevel=0.016)
        # Recessed glowing amethyst rune strip inset into front face of each pier!
        kb.box("amethyst_glow", px, -0.39, 1.56, 0.08, 0.04, 1.24, bevel=0.004)
        kb.box("bronze_aged",   px, -0.38, 0.90, 0.22, 0.06, 0.08, bevel=0.006)
        kb.box("bronze_aged",   px, -0.38, 2.22, 0.22, 0.06, 0.08, bevel=0.006)
        # Stepped monolith capital cornice
        kb.box("granite_carved", px, 0.0, 2.74, 1.04, 1.02, 0.22, bevel=0.016)
        kb.box("granite_moss",   px, 0.0, 2.94, 1.16, 1.12, 0.16, bevel=0.016)

    # Grand pointed/semicircular cyclopean stone arch voussoirs spanning X in [-1.48, +1.48]
    n_v = 11
    arch_z = 2.74
    arch_r = 1.46
    for i in range(n_v):
        a = math.pi * (i + 0.5) / n_v
        vx = math.cos(a) * arch_r
        vz = arch_z + math.sin(a) * arch_r
        is_key = (i == n_v // 2)
        mk = "granite_carved" if (i % 2 == 0 or is_key) else "basalt_dark"
        kb.box(mk, vx, 0.0, vz, 0.44 if is_key else 0.38, 0.92 if is_key else 0.80, 0.58 if is_key else 0.46,
               rot=(0, a - math.pi * 0.5, 0), bevel=0.018)

    # Sculpted curling tarnished-bronze marine/kraken baroque scroll crowning the keystone!
    for sgn in (-1.0, 1.0):
        pts = [
            (sgn * (0.04 + 0.12 * k), -0.46 - 0.02 * math.sin(k * 0.9),
             arch_z + arch_r + 0.04 - 0.05 * k + 0.08 * math.sin(k * 1.15))
            for k in range(8)
        ]
        kb.tube("bronze_aged", pts, radius=lambda t: 0.062 * (1.0 - 0.45 * t), segs=7)
    kb.cyl("amethyst_glow", 0.0, -0.47, arch_z + arch_r + 0.05, 0.14, 0.14, 0.08, segs=8, rot=(math.pi * 0.5, 0, 0), smooth=False)

    # Hanging wrought-iron chains draping cleanly inside upper arch shoulders!
    for sgn in (-1.0, 1.0):
        c_pts = [(sgn * (0.68 + 0.42 * (k / 8.0)), 0.0, 3.68 - math.sin((k / 8.0) * math.pi) * 0.58 - 0.24 * (k / 8.0)) for k in range(9)]
        kb.tube("iron_forged", c_pts, radius=0.032, segs=6)

    # Flanking mossy basalt rocks grounding the ruin into the cavern edge
    kb.rock_spire("basalt_wet", -2.18, 0.22, 0.0, 0.68, 0.22, 1.45, segs=9, rings=5, seed=41)
    kb.rock_spire("basalt_wet",  2.22, 0.15, 0.0, 0.72, 0.20, 1.62, segs=9, rings=5, seed=42)
    return kb.finalize("ug-proto-arch-0", loc)


def build_brazier_0(mats, loc):
    """Ornate carved obsidian & oxidized-bronze subterranean standing brazier obelisk."""
    kb = KitBuilder(mats)
    kb.cyl("basalt_dark",    0.0, 0.0, 0.12, 0.64, 0.56, 0.24, segs=8, smooth=False)
    kb.cyl("granite_carved", 0.0, 0.0, 0.34, 0.50, 0.42, 0.22, segs=8, smooth=False)
    kb.cyl("basalt_wet",     0.0, 0.0, 1.02, 0.34, 0.28, 1.18, segs=8, smooth=False)
    # 4 vertical oxidized-bronze corner ribs with small glowing rune notches
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        kb.box("bronze_aged", math.cos(a) * 0.32, math.sin(a) * 0.32, 1.02, 0.08, 0.08, 1.16, rot=(0, 0, a), bevel=0.008)
    kb.cyl("granite_carved", 0.0, 0.0, 1.68, 0.44, 0.52, 0.18, segs=8, smooth=False)
    # Riveted forged-iron & oxidized-bronze fire cauldron bowl (rim at Z = 2.08)
    kb.cyl("iron_forged",    0.0, 0.0, 1.88, 0.34, 0.54, 0.32, segs=12, smooth=True)
    kb.cyl("bronze_aged",    0.0, 0.0, 2.05, 0.56, 0.54, 0.07, segs=12, smooth=True)
    # Glowing molten ember heap nestled inside the bowl
    kb.cyl("ember_glow",     0.0, 0.0, 2.00, 0.44, 0.32, 0.12, segs=10, smooth=True)
    return kb.finalize("ug-proto-brazier-0", loc)


def build_crystal_0(mats, loc):
    """Standalone multi-shard glowing amethyst & abyssal crystal cluster on dark basalt."""
    kb = KitBuilder(mats)
    kb.rock_spire("basalt_wet", 0.0, 0.0, 0.0, 0.72, 0.42, 0.48, segs=9, rings=4, seed=51)
    for base, dvec, ln, rd, ck in (
        (( 0.00,  0.00, 0.32), ( 0.08, -0.10, 0.98), 1.48, 0.18, "amethyst_glow"),
        ((-0.24, -0.14, 0.26), (-0.42, -0.34, 0.84), 1.06, 0.13, "amethyst_glow"),
        (( 0.26, -0.12, 0.26), ( 0.46, -0.28, 0.82), 0.98, 0.12, "cyan_crystal"),
        (( 0.06,  0.22, 0.28), ( 0.14,  0.44, 0.86), 0.88, 0.11, "amethyst_glow"),
        ((-0.18,  0.20, 0.24), (-0.36,  0.38, 0.82), 0.74, 0.09, "cyan_crystal"),
    ):
        kb.crystal_shard(ck, base, dvec, ln, rd, sides=6)
    return kb.finalize("ug-proto-crystal-0", loc)


def build_stairwell(mats, loc):
    """Grand carved-stone subterranean descent stairwell & gothic iron archway (1x1 tile, ~1.88m)."""
    kb = KitBuilder(mats)
    # Heavy dressed basalt perimeter foundation pad
    kb.box("basalt_dark",    0.0,  0.0,  0.10, 1.88, 1.88, 0.20, bevel=0.016)
    kb.box("granite_carved", 0.0, -0.66, 0.24, 1.80, 0.52, 0.12, bevel=0.012)

    # 5 wide beveled stone steps ascending cleanly toward the arched rear entry shaft (+Y)
    for i in range(5):
        sh = 0.14 + i * 0.14
        sy = -0.34 + i * 0.24
        mk = "granite_carved" if i % 2 == 0 else "basalt_wet"
        kb.box(mk, 0.0, sy, 0.18 + sh * 0.5, 1.24, 0.26, sh, bevel=0.010)
    # Dark shadowed upper landing vault opening behind the stone arch
    kb.box("void_dark", 0.0, 0.78, 0.92, 1.26, 0.22, 1.38, bevel=0.0)

    # Flanking stepped granite stairwell parapet walls + wrought-iron handrail posts
    for sgn in (-1.0, 1.0):
        wx = sgn * 0.76
        kb.box("granite_carved", wx,  0.14, 0.58, 0.30, 1.48, 0.78, bevel=0.014)
        kb.box("granite_carved", wx, -0.66, 0.42, 0.34, 0.34, 0.46, bevel=0.012)
        kb.box("bronze_aged",    wx, -0.66, 0.68, 0.38, 0.38, 0.06, bevel=0.008)
        # Rear gothic portal piers framing the stairs
        kb.box("granite_carved", wx,  0.74, 1.08, 0.34, 0.36, 1.78, bevel=0.014)
        kb.box("bronze_aged",    wx,  0.74, 1.98, 0.40, 0.42, 0.08, bevel=0.008)
        # Forged-iron handrail sloping along steps
        kb.strut("iron_forged", (wx, -0.64, 0.76), (wx, 0.58, 1.38), radius=0.022)
        # Glowing bronze wall lantern on front parapet pier!
        kb.box("iron_forged",    wx, -0.66, 0.80, 0.12, 0.12, 0.14, bevel=0.006)
        kb.cyl("lantern_amber",  wx, -0.66, 0.94, 0.085, 0.095, 0.18, segs=6, smooth=False)
        kb.cyl("verdigris",      wx, -0.66, 1.08, 0.13, 0.02, 0.10, segs=6, smooth=False)

    # Carved gothic stone arch lintel crowning the stairwell portal
    for i in range(7):
        a = math.pi * (i + 0.5) / 7.0
        kb.box("granite_carved", math.cos(a) * 0.76, 0.74, 1.88 + math.sin(a) * 0.62,
               0.26, 0.38, 0.28, rot=(0, a - math.pi * 0.5, 0), bevel=0.012)
    kb.cyl("bronze_aged", 0.0, 0.54, 2.50, 0.12, 0.12, 0.08, segs=10, rot=(math.pi * 0.5, 0, 0))
    return kb.finalize("ug-proto-stairwell", loc)


def build_lift(mats, loc):
    """Ornate Victorian-Gothic wrought-iron & brass subterranean cage lift platform (1x1 tile, ~1.84m)."""
    kb = KitBuilder(mats)
    # Octagonal riveted cast-iron deck with tarnished-brass trim & glowing compass centerpiece
    kb.cyl("basalt_dark",  0.0, 0.0, 0.08, 0.96, 0.92, 0.16, segs=8, smooth=False)
    kb.cyl("iron_forged",  0.0, 0.0, 0.20, 0.88, 0.88, 0.10, segs=8, smooth=False)
    kb.cyl("bronze_aged",  0.0, 0.0, 0.26, 0.90, 0.90, 0.035, segs=8, smooth=False)
    kb.cyl("amethyst_glow",0.0, 0.0, 0.265, 0.28, 0.26, 0.025, segs=8, smooth=False)

    # 4 corner wrought-iron lattice cage pillars + brass finials + open front (-Y) boarding side
    corners = [(-0.72, -0.72), (0.72, -0.72), (0.72, 0.72), (-0.72, 0.72)]
    for cx, cy in corners:
        kb.box("iron_forged",  cx, cy, 1.18, 0.085, 0.085, 1.88, bevel=0.008)
        kb.cyl("brass_bright", cx, cy, 2.16, 0.065, 0.020, 0.14, segs=8)
    # Rear & side Victorian lattice railings (leaving front -Y open for followers!)
    for (p0, p1) in (((-0.72, 0.72), (0.72, 0.72)), ((-0.72, -0.72), (-0.72, 0.72)), ((0.72, -0.72), (0.72, 0.72))):
        for hz in (0.64, 1.02, 2.08):
            kb.strut("bronze_aged" if hz == 1.02 else "iron_forged", (p0[0], p0[1], hz), (p1[0], p1[1], hz), radius=0.022)
        # Vertical picket bars
        for k in range(1, 5):
            t = k / 5.0
            bx = p0[0] + (p1[0] - p0[0]) * t
            by = p0[1] + (p1[1] - p0[1]) * t
            kb.strut("iron_forged", (bx, by, 0.24), (bx, by, 1.02), radius=0.014)
    # Front arched header beam
    kb.strut("bronze_aged", (-0.72, -0.72, 2.08), (0.72, -0.72, 2.08), radius=0.028)

    # Arched diagonal crown ribs meeting central brass winch pulley & glowing crystal beacon!
    for cx, cy in corners:
        pts = [(cx, cy, 2.08), (cx * 0.55, cy * 0.55, 2.46), (0.0, 0.0, 2.62)]
        kb.tube("iron_forged", pts, radius=0.024, segs=6)
    kb.cyl("brass_bright", 0.0, 0.0, 2.66, 0.18, 0.18, 0.10, segs=12, rot=(math.pi * 0.5, 0, 0))
    kb.cyl("amethyst_glow",0.0, 0.0, 2.38, 0.11, 0.11, 0.22, segs=8, smooth=False)
    kb.cyl("verdigris",    0.0, 0.0, 2.52, 0.16, 0.04, 0.10, segs=8, smooth=False)
    # Overhead cable rising cleanly into the cavern ceiling
    kb.strut("iron_forged", (0.0, 0.0, 2.72), (0.0, 0.0, 4.40), radius=0.022)
    return kb.finalize("ug-proto-lift", loc)


# ---------------------------------------------------------------------------
# 4. Unified 2K Cycles Multi-Object Atlas Bake & Single-Atlas .babylon Export
# ---------------------------------------------------------------------------
def bake_and_export_pack(objs, tex_size=2048):
    t_start = time.time()
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0

    for o in scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    ov = {
        "active_object": objs[0],
        "selected_objects": list(objs),
        "edit_object": objs[0],
        "selected_editable_objects": list(objs),
    }
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    if win:
        ov["window"] = win

    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(
            angle_limit=1.15, island_margin=0.0025,
            area_weight=0.0, correct_aspect=True, scale_to_bounds=False,
        )
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')

    def run_bake(pass_type, samples, is_color):
        scene.cycles.samples = samples
        img = bpy.data.images.new(f"UG_{pass_type}", width=tex_size, height=tex_size, alpha=False)
        img.colorspace_settings.name = 'sRGB' if is_color else 'Non-Color'
        added = []
        used_mats = set()
        for o in objs:
            for m in o.data.materials:
                if m and m not in used_mats:
                    used_mats.add(m)
        for m in used_mats:
            nt = m.node_tree
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img
            nt.nodes.active = tn
            added.append((nt, tn))

        scene.render.bake.use_selected_to_active = False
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

        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=pass_type)

        buf = np.empty(tex_size * tex_size * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape((tex_size, tex_size, 4))
        for nt, tn in added:
            nt.nodes.remove(tn)
        bpy.data.images.remove(img)
        return arr

    albedo = run_bake('DIFFUSE',   samples=6,  is_color=True)
    ao     = run_bake('AO',        samples=16, is_color=False)
    normal = run_bake('NORMAL',    samples=6,  is_color=False)
    rough  = run_bake('ROUGHNESS', samples=6,  is_color=False)
    emit   = run_bake('EMIT',      samples=6,  is_color=True)

    # Fold AO into albedo & convert roughness -> specular intensity
    ao_f = 0.42 + 0.58 * np.power(np.clip(ao[:, :, :3], 0.0, 1.0), 1.35)
    albedo[:, :, :3] = np.clip(albedo[:, :, :3] * ao_f, 0.0, 1.0)
    spec = np.ones_like(rough)
    spec[:, :, :3] = np.clip(1.0 - rough[:, :, :3], 0.08, 0.92) * 0.72

    def save_webp(arr, fname, is_srgb=True, quality=90):
        img = bpy.data.images.new("Out_" + fname, width=tex_size, height=tex_size, alpha=False)
        img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
        img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
        img.pack()
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = quality
        scene.render.image_settings.color_mode = 'RGB'
        img.save_render(os.path.join(MODELS_DIR, fname), scene=scene)
        bpy.data.images.remove(img)

    save_webp(albedo, "underground-pack-albedo.webp",   is_srgb=True,  quality=91)
    save_webp(normal, "underground-pack-normal.webp",   is_srgb=False, quality=92)
    save_webp(spec,   "underground-pack-spec.webp",     is_srgb=False, quality=88)
    save_webp(emit,   "underground-pack-emissive.webp", is_srgb=True,  quality=90)

    # Export all 8 prototypes at clean LOCAL (0,0,0) sharing 1 baked material!
    depsgraph = bpy.context.evaluated_depsgraph_get()
    babylon_meshes = []
    tot_v, tot_t = 0, 0

    for idx_o, o in enumerate(objs):
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        uvl = me.uv_layers.active.data
        has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)

        pl, nl, ul, il = [], [], [], []
        vm = {}
        for tri in me.loop_triangles:
            vo = []
            for li in tri.loops:
                lp = me.loops[li]
                v = me.vertices[lp.vertex_index]
                wp = v.co
                px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
                rn = me.corner_normals[li].vector if has_cn else v.normal
                wn = rn.normalized() if rn.length > 1e-8 else Vector((0.0, 0.0, 1.0))
                nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
                u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
                k = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
                idx = vm.get(k)
                if idx is None:
                    idx = len(pl) // 3
                    vm[k] = idx
                    pl.extend((px, py, pz)); nl.extend((nx, ny, nz)); ul.extend((u, vv))
                vo.append(idx)
            a, b_i, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
            e1 = (pl[b_i] - pl[a], pl[b_i + 1] - pl[a + 1], pl[b_i + 2] - pl[a + 2])
            e2 = (pl[d] - pl[a], pl[d + 1] - pl[a + 1], pl[d + 2] - pl[a + 2])
            cx = e1[1] * e2[2] - e1[2] * e2[1]
            cy = e1[2] * e2[0] - e1[0] * e2[2]
            cz = e1[0] * e2[1] - e1[1] * e2[0]
            na = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
            if cx * na[0] + cy * na[1] + cz * na[2] > 0.0:
                vo = [vo[0], vo[2], vo[1]]
            il.extend(vo)
        ev.to_mesh_clear()

        tot_v += len(pl) // 3
        tot_t += len(il) // 3
        babylon_meshes.append({
            "name": o.name, "id": o.name, "uniqueId": 8810 + idx_o, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": False, "pickable": False, "receiveShadows": True, "visibility": 1,
            "materialId": "underground_pack_baked", "materialUniqueId": 8801,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        })

    def ts(fn, lv=1.0):
        return {
            "name": fn, "level": lv, "hasAlpha": False,
            "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1,
            "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True,
        }

    bd = {
        "autoClear": True, "clearColor": [0.02, 0.015, 0.03, 1], "ambientColor": [0, 0, 0],
        "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "underground_pack_baked", "id": "underground_pack_baked", "uniqueId": 8801,
            "ambient": [0, 0, 0], "diffuse": [0.82, 0.80, 0.84],
            "specular": [0.85, 0.85, 0.88], "emissive": [1, 1, 1],
            "specularPower": 42, "alpha": 1, "backFaceCulling": True,
            "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture":  ts("underground-pack-albedo.webp",   1.0),
            "bumpTexture":     ts("underground-pack-normal.webp",   0.92),
            "specularTexture": ts("underground-pack-spec.webp",     1.0),
            "emissiveTexture": ts("underground-pack-emissive.webp", 1.0),
        }],
        "meshes": babylon_meshes,
        "lights": [], "cameras": [],
    }
    out_path = os.path.join(MODELS_DIR, "underground-pack.babylon")
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    # Save showcase preview render
    col = bpy.context.collection
    for nm, lt, en, cl, lc, rt in (
        ("Key",  'SUN',  2.6, (0.86, 0.78, 1.00), (6, -8, 10), (52, 8, 28)),
        ("Fill", 'AREA', 520, (0.95, 0.68, 0.44), (-7, -6, 6), (64, 0, -54)),
        ("Rim",  'AREA', 480, (0.42, 0.82, 0.96), (0, 9, 7),   (118, 0, 0)),
    ):
        ld = bpy.data.lights.new(nm, lt)
        ld.energy = en
        ld.color = cl
        if lt == 'AREA':
            ld.size = 7.0
        lo = bpy.data.objects.new(nm, ld)
        lo.location = lc
        lo.rotation_euler = tuple(math.radians(a) for a in rt)
        col.objects.link(lo)
    w = bpy.data.worlds.new("UGStudio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.015, 0.012, 0.026, 1)
        bg.inputs[1].default_value = 0.65

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    cd = bpy.data.cameras.new("Cam")
    cd.lens = 36
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    co.location = Vector((0.0, -13.5, 6.2))
    co.rotation_euler = (Vector((0.0, 0.5, 1.5)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = os.path.join(BLENDER_DIR, "underground_pack_preview.png")
    rov = {"scene": scene}
    if win:
        rov["window"] = win
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "underground-pack.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[UNDERGROUND PACK (8 Prototypes, 1 Shared 2K Atlas) COMPLETE in {time.time() - t_start:.1f}s] "
          f"meshes={len(babylon_meshes)}, verts={tot_v}, tris={tot_t}, size={os.path.getsize(out_path)}B")


def main():
    clear_scene()
    mats = build_materials()
    # Lay out cleanly spaced so AO bake has zero cross-object shadows!
    objs = [
        build_cliff_0(mats,      (-6.5,  3.5, 0.0)),
        build_cliff_1(mats,      (-2.2,  3.5, 0.0)),
        build_stalagmite_0(mats, ( 2.2,  3.5, 0.0)),
        build_crystal_0(mats,    ( 5.8,  3.5, 0.0)),
        build_ruin_arch_0(mats,  (-4.5, -2.5, 0.0)),
        build_brazier_0(mats,    ( 0.2, -2.5, 0.0)),
        build_stairwell(mats,    ( 3.2, -2.5, 0.0)),
        build_lift(mats,         ( 6.4, -2.5, 0.0)),
    ]
    bake_and_export_pack(objs, tex_size=2048)


if __name__ == "__main__":
    main()
