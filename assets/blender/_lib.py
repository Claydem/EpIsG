"""Shared Blender 5.3.0 architectural modeling, studio icon, GLB, and Babylon.js export library."""
import bpy, bmesh, math, os, json
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"

# Master art-direction material palette (Blender linear Principled BSDF RGB)
PALETTE_SPECS = {
    "granite_wet":      ((0.23, 0.25, 0.21), 0.00, 0.88, None, 0.0, 1.0),
    "granite_mid":      ((0.45, 0.43, 0.38), 0.00, 0.82, None, 0.0, 1.0),
    "granite_light":    ((0.60, 0.57, 0.50), 0.00, 0.78, None, 0.0, 1.0),
    "flagstone":        ((0.53, 0.50, 0.44), 0.00, 0.80, None, 0.0, 1.0),
    "stucco_cream":     ((0.76, 0.71, 0.61), 0.00, 0.76, None, 0.0, 1.0),
    "stucco_warm":      ((0.70, 0.63, 0.51), 0.00, 0.78, None, 0.0, 1.0),
    "whitewash":        ((0.86, 0.84, 0.79), 0.00, 0.74, None, 0.0, 1.0),
    "terracotta_a":     ((0.56, 0.24, 0.14), 0.00, 0.72, None, 0.0, 1.0),
    "terracotta_b":     ((0.48, 0.20, 0.12), 0.00, 0.75, None, 0.0, 1.0),
    "terracotta_c":     ((0.64, 0.31, 0.18), 0.00, 0.70, None, 0.0, 1.0),
    "brick_aged":       ((0.44, 0.18, 0.13), 0.00, 0.80, None, 0.0, 1.0),
    "varnished_teak":   ((0.28, 0.15, 0.08), 0.00, 0.42, None, 0.0, 1.0),
    "teak_warm":        ((0.40, 0.24, 0.13), 0.00, 0.48, None, 0.0, 1.0),
    "timber_weathered": ((0.33, 0.23, 0.15), 0.00, 0.74, None, 0.0, 1.0),
    "thatch_gold":      ((0.60, 0.47, 0.24), 0.00, 0.86, None, 0.0, 1.0),
    "thatch_dark":      ((0.46, 0.35, 0.18), 0.00, 0.88, None, 0.0, 1.0),
    "navy_canvas":      ((0.08, 0.15, 0.28), 0.00, 0.82, None, 0.0, 1.0),
    "navy_steel":       ((0.10, 0.16, 0.24), 0.65, 0.44, None, 0.0, 1.0),
    "cobalt_dome":      ((0.11, 0.27, 0.56), 0.15, 0.42, None, 0.0, 1.0),
    "turquoise_door":   ((0.14, 0.44, 0.46), 0.00, 0.55, None, 0.0, 1.0),
    "cream_canvas":     ((0.84, 0.80, 0.71), 0.00, 0.82, None, 0.0, 1.0),
    "linen_white":      ((0.88, 0.85, 0.78), 0.00, 0.78, None, 0.0, 1.0),
    "velvet_red":       ((0.46, 0.07, 0.09), 0.00, 0.72, None, 0.0, 1.0),
    "crimson_awning":   ((0.54, 0.12, 0.12), 0.00, 0.78, None, 0.0, 1.0),
    "iron_dark":        ((0.10, 0.11, 0.13), 0.72, 0.46, None, 0.0, 1.0),
    "steel_weathered":  ((0.30, 0.33, 0.36), 0.75, 0.42, None, 0.0, 1.0),
    "zinc_roof":        ((0.35, 0.38, 0.41), 0.62, 0.46, None, 0.0, 1.0),
    "tarnished_brass":  ((0.72, 0.54, 0.21), 0.86, 0.30, None, 0.0, 1.0),
    "gold_accent":      ((0.84, 0.66, 0.24), 0.90, 0.24, None, 0.0, 1.0),
    "copper_warm":      ((0.64, 0.34, 0.19), 0.82, 0.36, None, 0.0, 1.0),
    "verdigris_copper": ((0.24, 0.48, 0.40), 0.55, 0.52, None, 0.0, 1.0),
    "marble_dark":      ((0.11, 0.12, 0.14), 0.10, 0.26, None, 0.0, 1.0),
    "marble_cream":     ((0.80, 0.77, 0.70), 0.05, 0.32, None, 0.0, 1.0),
    "concrete_aged":    ((0.48, 0.48, 0.45), 0.00, 0.84, None, 0.0, 1.0),
    "asphalt_runway":   ((0.17, 0.18, 0.19), 0.00, 0.88, None, 0.0, 1.0),
    "slate_roof":       ((0.18, 0.21, 0.26), 0.15, 0.58, None, 0.0, 1.0),
    "hemp_rope":        ((0.55, 0.45, 0.30), 0.00, 0.88, None, 0.0, 1.0),
    "sand_beach":       ((0.78, 0.69, 0.49), 0.00, 0.88, None, 0.0, 1.0),
    "turf_green":       ((0.18, 0.42, 0.15), 0.00, 0.84, None, 0.0, 1.0),
    "water_turquoise":  ((0.12, 0.52, 0.58), 0.08, 0.16, None, 0.0, 0.92),
    "glass_teal":       ((0.36, 0.62, 0.66), 0.10, 0.12, None, 0.0, 0.72),
    "window_warm":      ((0.92, 0.68, 0.30), 0.00, 0.18, (0.95, 0.65, 0.25), 1.6, 1.0),
    "lantern_glow":     ((0.98, 0.80, 0.38), 0.00, 0.15, (1.00, 0.76, 0.30), 2.5, 1.0),
    "beacon_red":       ((0.92, 0.16, 0.12), 0.00, 0.18, (0.95, 0.18, 0.12), 2.2, 1.0),
    "ivy_green":        ((0.12, 0.24, 0.10), 0.00, 0.78, None, 0.0, 1.0),
    "ivy_moss":         ((0.18, 0.31, 0.13), 0.00, 0.75, None, 0.0, 1.0),
    "palm_frond":       ((0.15, 0.34, 0.12), 0.00, 0.74, None, 0.0, 1.0),
    "chalkboard":       ((0.07, 0.08, 0.08), 0.00, 0.86, None, 0.0, 1.0),
    "obsidian_stone":   ((0.14, 0.12, 0.18), 0.15, 0.52, None, 0.0, 1.0),
    "crypt_stone":      ((0.26, 0.24, 0.30), 0.00, 0.80, None, 0.0, 1.0),
    "rune_violet":      ((0.58, 0.28, 0.92), 0.00, 0.20, (0.64, 0.30, 0.98), 2.6, 1.0),
    "amber_flame":      ((1.00, 0.52, 0.12), 0.00, 0.18, (1.00, 0.50, 0.10), 2.8, 1.0),
    "book_crimson":     ((0.45, 0.11, 0.13), 0.00, 0.70, None, 0.0, 1.0),
    "book_indigo":      ((0.13, 0.18, 0.38), 0.00, 0.70, None, 0.0, 1.0),
    "book_emerald":     ((0.11, 0.30, 0.20), 0.00, 0.70, None, 0.0, 1.0),
    "parchment":        ((0.79, 0.71, 0.53), 0.00, 0.78, None, 0.0, 1.0),
    "lifebuoy_red":     ((0.68, 0.14, 0.11), 0.00, 0.65, None, 0.0, 1.0),
}


def reset_scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    return bpy.context.scene, bpy.context.collection


class Builder:
    """Multi-material bmesh builder for crisp low-poly architectural Blender dioramas."""

    def __init__(self):
        self.mats = {}
        self.parts = {}

    def mat(self, key, custom_rgb=None, metallic=0.0, roughness=0.6, emission_rgb=None, emission_strength=0.0, alpha=1.0):
        if key in self.mats:
            return self.mats[key]
        if key in PALETTE_SPECS and custom_rgb is None:
            rgb, metallic, roughness, emission_rgb, emission_strength, alpha = PALETTE_SPECS[key]
        else:
            rgb = custom_rgb if custom_rgb is not None else (0.6, 0.58, 0.52)
        m = bpy.data.materials.new(name=key)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
        bsdf.inputs['Metallic'].default_value = metallic
        bsdf.inputs['Roughness'].default_value = roughness
        if 'Emission Color' in bsdf.inputs and emission_rgb:
            bsdf.inputs['Emission Color'].default_value = (*emission_rgb, 1.0)
        if 'Emission Strength' in bsdf.inputs and emission_strength > 0:
            bsdf.inputs['Emission Strength'].default_value = emission_strength
        if 'Alpha' in bsdf.inputs and alpha < 1.0:
            bsdf.inputs['Alpha'].default_value = alpha
        m.diffuse_color = (*rgb, alpha)
        self.mats[key] = m
        return m

    def bm(self, mat_key):
        if mat_key not in self.parts:
            self.parts[mat_key] = (bmesh.new(), self.mat(mat_key))
        return self.parts[mat_key][0]

    def _copy(self, src, dst):
        vmap = {v: dst.verts.new(v.co) for v in src.verts}
        for f in src.faces:
            try:
                dst.faces.new([vmap[v] for v in f.verts])
            except ValueError:
                pass
        src.free()

    def box(self, mat_key, cx, cy, cz, sx, sy, sz, rot=(0.0, 0.0, 0.0), bevel=0.0):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(b2, geom=b2.edges[:], offset=min(bevel, sx*0.24, sy*0.24, sz*0.24), segments=1, affect='EDGES')
        if rot != (0.0, 0.0, 0.0):
            bmesh.ops.rotate(b2, cent=(0,0,0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._copy(b2, self.bm(mat_key))

    def cyl(self, mat_key, cx, cy, cz, r1, r2, h, segs=8, rot=(0.0, 0.0, 0.0), cap=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if rot != (0.0, 0.0, 0.0):
            bmesh.ops.rotate(b2, cent=(0,0,0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._copy(b2, self.bm(mat_key))

    def sphere(self, mat_key, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, subdiv=1, rot=(0.0, 0.0, 0.0)):
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=subdiv, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0.0, 0.0, 0.0):
            bmesh.ops.rotate(b2, cent=(0,0,0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._copy(b2, self.bm(mat_key))

    def dome(self, mat_key, cx, cy, cz, rx, ry, rz, u_segs=10, v_segs=5):
        """Hemispherical / bell dome centered at base (cx, cy, cz)."""
        b2 = bmesh.new()
        rings = []
        for iv in range(v_segs):
            phi = (math.pi * 0.5) * (iv / v_segs)
            cp, sp = math.cos(phi), math.sin(phi)
            ring = []
            for iu in range(u_segs):
                th = 2.0 * math.pi * iu / u_segs
                ring.append(b2.verts.new((cx + rx * cp * math.cos(th), cy + ry * cp * math.sin(th), cz + rz * sp)))
            rings.append(ring)
        apex = b2.verts.new((cx, cy, cz + rz))
        for iv in range(v_segs - 1):
            for iu in range(u_segs):
                ni = (iu + 1) % u_segs
                b2.faces.new((rings[iv][iu], rings[iv][ni], rings[iv+1][ni], rings[iv+1][iu]))
        for iu in range(u_segs):
            ni = (iu + 1) % u_segs
            b2.faces.new((rings[-1][iu], rings[-1][ni], apex))
        b2.faces.new(tuple(reversed(rings[0])))
        self._copy(b2, self.bm(mat_key))

    def torus(self, mat_key, cx, cy, cz, R, r, maj=10, min_s=4, rot=(0.0, 0.0, 0.0)):
        b2 = bmesh.new()
        rings = []
        for i in range(maj):
            th = 2.0 * math.pi * i / maj
            ct, st = math.cos(th), math.sin(th)
            ring = []
            for j in range(min_s):
                ph = 2.0 * math.pi * j / min_s
                cp, sp = math.cos(ph), math.sin(ph)
                ring.append(b2.verts.new(((R + r * cp) * ct, (R + r * cp) * st, r * sp)))
            rings.append(ring)
        for i in range(maj):
            ni = (i + 1) % maj
            for j in range(min_s):
                nj = (j + 1) % min_s
                b2.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
        if rot != (0.0, 0.0, 0.0):
            bmesh.ops.rotate(b2, cent=(0,0,0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._copy(b2, self.bm(mat_key))

    def barrel_rib(self, mat_key, p0, p1, radius=0.05, up_bias=0.012):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 0.05:
            return
        u = d.normalized()
        side = u.cross(Vector((0, 0, 1)))
        if side.length < 1e-4:
            side = Vector((1, 0, 0))
        side.normalize()
        up = side.cross(u).normalized()
        prof = [
            side * (-radius) + up * (-0.01),
            side * (-radius * 0.65) + up * (radius * 0.80 + up_bias),
            up * (radius * 1.05 + up_bias),
            side * (radius * 0.65) + up * (radius * 0.80 + up_bias),
            side * (radius) + up * (-0.01),
        ]
        bm = self.bm(mat_key)
        r0 = [bm.verts.new(p0 + off) for off in prof]
        r1 = [bm.verts.new(p1 + off) for off in prof]
        for j in range(len(prof) - 1):
            bm.faces.new((r0[j], r0[j+1], r1[j+1], r1[j]))
        bm.faces.new(tuple(reversed(r0)))
        bm.faces.new(tuple(r1))

    def hip_roof(self, cx, cy, hw, hd, z_base, z_top, mats=("terracotta_a", "terracotta_b", "terracotta_c"), col_step=0.16, courses=3):
        """Mediterranean hipped roof with solid underlay + 3D clipped barrel-tile ribs & ridge caps."""
        bm_u = self.bm(mats[1])
        ridge_x = max(0.0, hw - hd)
        ridge_y = max(0.0, hd - hw)
        v_fl = bm_u.verts.new((cx - hw, cy - hd, z_base))
        v_fr = bm_u.verts.new((cx + hw, cy - hd, z_base))
        v_br = bm_u.verts.new((cx + hw, cy + hd, z_base))
        v_bl = bm_u.verts.new((cx - hw, cy + hd, z_base))
        if ridge_x >= ridge_y:
            v_rl = bm_u.verts.new((cx - ridge_x, cy, z_top))
            v_rr = bm_u.verts.new((cx + ridge_x, cy, z_top))
            bm_u.faces.new((v_fl, v_fr, v_rr, v_rl))
            bm_u.faces.new((v_fr, v_br, v_rr))
            bm_u.faces.new((v_br, v_bl, v_rl, v_rr))
            bm_u.faces.new((v_bl, v_fl, v_rl))
            bm_u.faces.new((v_bl, v_br, v_fr, v_fl))
            # Ribs front/back
            n_fb = max(4, int(round((2 * hw - 0.14) / col_step)))
            for sy in (-1.0, 1.0):
                for ic in range(n_fb + 1):
                    px = -hw + 0.07 + ic * ((2 * hw - 0.14) / n_fb)
                    t_max = 1.0 if abs(px) <= ridge_x else max(0.0, (hw - abs(px)) / max(0.05, hd))
                    if t_max < 0.1:
                        continue
                    nc = max(1, int(round(t_max * courses)))
                    for k in range(nc):
                        t0 = (k / courses) * min(1.0, t_max)
                        t1 = min(t_max, ((k + 1) / courses) * min(1.0, t_max))
                        if t1 - t0 < 0.06:
                            continue
                        p0 = (cx + px, cy + sy * hd * (1.0 - t0), z_base + (z_top - z_base) * t0 + 0.01)
                        p1 = (cx + px, cy + sy * hd * (1.0 - t1), z_base + (z_top - z_base) * t1 + 0.025)
                        self.barrel_rib(mats[(ic + k) % len(mats)], p0, p1, radius=min(0.055, col_step * 0.34))
            # Ribs left/right
            n_lr = max(3, int(round((2 * hd - 0.14) / col_step)))
            for sx in (-1.0, 1.0):
                for ic in range(n_lr + 1):
                    py = -hd + 0.08 + ic * ((2 * hd - 0.16) / n_lr)
                    t_max = max(0.0, 1.0 - abs(py) / max(0.05, hd))
                    if t_max < 0.1:
                        continue
                    nc = max(1, int(round(t_max * courses)))
                    for k in range(nc):
                        t0 = (k / courses) * t_max
                        t1 = min(t_max, ((k + 1) / courses) * t_max)
                        if t1 - t0 < 0.06:
                            continue
                        p0 = (cx + sx * (hw - hd * t0), cy + py * (1.0 - t0), z_base + (z_top - z_base) * t0 + 0.01)
                        p1 = (cx + sx * (hw - hd * t1), cy + py * (1.0 - t1), z_base + (z_top - z_base) * t1 + 0.025)
                        self.barrel_rib(mats[(ic + k + 1) % len(mats)], p0, p1, radius=min(0.052, col_step * 0.32))
            # Hips & ridge
            for p0, p1 in (
                ((cx - hw, cy - hd, z_base+0.02), (cx - ridge_x, cy, z_top+0.02)),
                ((cx + hw, cy - hd, z_base+0.02), (cx + ridge_x, cy, z_top+0.02)),
                ((cx - hw, cy + hd, z_base+0.02), (cx - ridge_x, cy, z_top+0.02)),
                ((cx + hw, cy + hd, z_base+0.02), (cx + ridge_x, cy, z_top+0.02)),
            ):
                self.barrel_rib(mats[-1], p0, p1, radius=0.062, up_bias=0.018)
            if ridge_x > 0.04:
                self.barrel_rib(mats[-1], (cx - ridge_x - 0.03, cy, z_top+0.025), (cx + ridge_x + 0.03, cy, z_top+0.025), radius=0.068, up_bias=0.02)
        else:
            # Pyramid/ridge along Y
            v_rf = bm_u.verts.new((cx, cy - ridge_y, z_top))
            v_rb = bm_u.verts.new((cx, cy + ridge_y, z_top))
            bm_u.faces.new((v_fl, v_fr, v_rf))
            bm_u.faces.new((v_fr, v_br, v_rb, v_rf))
            bm_u.faces.new((v_br, v_bl, v_rb))
            bm_u.faces.new((v_bl, v_fl, v_rf, v_rb))
            bm_u.faces.new((v_bl, v_br, v_fr, v_fl))
            for p0, p1 in (
                ((cx - hw, cy - hd, z_base+0.02), (cx, cy - ridge_y, z_top+0.02)),
                ((cx + hw, cy - hd, z_base+0.02), (cx, cy - ridge_y, z_top+0.02)),
                ((cx - hw, cy + hd, z_base+0.02), (cx, cy + ridge_y, z_top+0.02)),
                ((cx + hw, cy + hd, z_base+0.02), (cx, cy + ridge_y, z_top+0.02)),
            ):
                self.barrel_rib(mats[-1], p0, p1, radius=0.062, up_bias=0.018)
            if ridge_y > 0.04:
                self.barrel_rib(mats[-1], (cx, cy - ridge_y - 0.03, z_top+0.025), (cx, cy + ridge_y + 0.03, z_top+0.025), radius=0.068, up_bias=0.02)

    def gable_roof(self, cx, cy, hw, hd, z_base, z_top, roof_mat="slate_roof", gable_mat="stucco_cream", ridge_mat="iron_dark", axis='X'):
        """Clean pitched gable roof with timber eaves fascia."""
        bm_r = self.bm(roof_mat)
        bm_g = self.bm(gable_mat)
        if axis == 'X':
            slope_len = math.hypot(hd, z_top - z_base)
            pitch = math.atan2(z_top - z_base, hd)
            for sy in (-1.0, 1.0):
                self.box(roof_mat, cx, cy + sy * hd * 0.5, 0.5 * (z_base + z_top), hw * 2.04, slope_len + 0.08, 0.07, rot=(-sy * pitch, 0, 0))
            self.box(ridge_mat, cx, cy, z_top + 0.03, hw * 2.08, 0.11, 0.09)
            # Gable end triangles
            for sx in (-1.0, 1.0):
                x = cx + sx * (hw - 0.06)
                v1 = bm_g.verts.new((x, cy - hd + 0.04, z_base))
                v2 = bm_g.verts.new((x, cy + hd - 0.04, z_base))
                v3 = bm_g.verts.new((x, cy, z_top - 0.02))
                bm_g.faces.new((v1, v2, v3) if sx > 0 else (v2, v1, v3))
        else:
            slope_len = math.hypot(hw, z_top - z_base)
            pitch = math.atan2(z_top - z_base, hw)
            for sx in (-1.0, 1.0):
                self.box(roof_mat, cx + sx * hw * 0.5, cy, 0.5 * (z_base + z_top), slope_len + 0.08, hd * 2.04, 0.07, rot=(0, sx * pitch, 0))
            self.box(ridge_mat, cx, cy, z_top + 0.03, 0.11, hd * 2.08, 0.09)
            for sy in (-1.0, 1.0):
                y = cy + sy * (hd - 0.06)
                v1 = bm_g.verts.new((cx - hw + 0.04, y, z_base))
                v2 = bm_g.verts.new((cx + hw - 0.04, y, z_base))
                v3 = bm_g.verts.new((cx, y, z_top - 0.02))
                bm_g.faces.new((v2, v1, v3) if sy > 0 else (v1, v2, v3))

    def ashlar_strip(self, x0, y0, x1, y1, z_base, rows=2, row_h=0.14, block_len=0.42, axis='X', mat_a="granite_light", mat_b="granite_mid"):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(1, int(round(length / block_len)))
        bl = length / n
        bh = row_h * 0.88
        for r in range(rows):
            z = z_base + (r + 0.5) * row_h
            for i in range(n):
                t = (i + 0.5) / n
                m = mat_a if (i + r) % 3 == 0 else mat_b
                if axis == 'X':
                    self.box(m, x0 + t * (x1 - x0), y0, z, bl - 0.025, 0.055, bh)
                else:
                    self.box(m, x0, y0 + t * (y1 - y0), z, 0.055, bl - 0.025, bh)

    def plinth_2x2(self, hw=1.92, hd=1.92, h=0.38, wet_h=0.07):
        self.box("granite_wet", 0, 0, wet_h * 0.5, hw * 2.02, hd * 2.02, wet_h)
        self.box("granite_mid", 0, 0, wet_h + (h - wet_h) * 0.5, hw * 1.98, hd * 1.98, h - wet_h)
        self.box("granite_light", 0, 0, h + 0.03, hw * 2.04, hd * 2.04, 0.06)
        self.ashlar_strip(-hw, -hd, hw, -hd, wet_h, rows=2, row_h=(h-wet_h)/2, axis='X')
        self.ashlar_strip(-hw,  hd, hw,  hd, wet_h, rows=2, row_h=(h-wet_h)/2, axis='X')
        self.ashlar_strip(-hw, -hd, -hw, hd, wet_h, rows=2, row_h=(h-wet_h)/2, axis='Y')
        self.ashlar_strip( hw, -hd,  hw, hd, wet_h, rows=2, row_h=(h-wet_h)/2, axis='Y')

    def arched_window(self, wx, wy, wz, rot_z=0.0, width=0.48, height=0.78, frame_mat="varnished_teak", glass_mat="window_warm", trim_mat="granite_light"):
        c, s = math.cos(rot_z), math.sin(rot_z)
        def place(mk, lx, ly, lz, sx, sy, sz, le=(0,0,0)):
            self.box(mk, wx + lx*c - ly*s, wy + lx*s + ly*c, wz + lz, sx, sy, sz, rot=(le[0], le[1], le[2]+rot_z))
        place(trim_mat, 0, -0.04, -height*0.5, width+0.12, 0.10, 0.065)
        place(frame_mat, -width*0.46, -0.01, 0, 0.055, 0.07, height)
        place(frame_mat,  width*0.46, -0.01, 0, 0.055, 0.07, height)
        place(frame_mat, 0, -0.01, -height*0.45, width, 0.07, 0.055)
        r_arch = width * 0.49
        for k in range(7):
            a = math.pi * (k + 0.5) / 7
            place(trim_mat, math.cos(a)*(r_arch+0.04), -0.025, height*0.28 + math.sin(a)*(r_arch+0.04), 0.095, 0.085, 0.10, le=(0, a - math.pi/2, 0))
        place(glass_mat, 0, 0.01, 0.04, width*0.84, 0.03, height*0.88)
        place(frame_mat, 0, -0.015, 0.02, 0.026, 0.04, height*0.86)
        for mh in (-0.14, 0.12):
            place(frame_mat, 0, -0.015, mh, width*0.86, 0.04, 0.024)

    def railing_span(self, p1, p2, z_base, height=0.40, mat_key="iron_dark", scrolls=True):
        x1, y1 = p1; x2, y2 = p2
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 0.16:
            return
        ang = math.atan2(dy, dx)
        mx, my = 0.5*(x1+x2), 0.5*(y1+y2)
        span = max(0.08, dist - 0.16)
        self.box(mat_key, mx, my, z_base + 0.05, span, 0.03, 0.03, rot=(0,0,ang))
        self.box(mat_key, mx, my, z_base + height, span, 0.032, 0.032, rot=(0,0,ang))
        n_bars = max(3, int(round(span / 0.18)))
        ux, uy = dx/dist, dy/dist
        for i in range(n_bars):
            t = -span*0.44 + (span*0.88) * (i / max(1, n_bars-1))
            self.box(mat_key, mx + ux*t, my + uy*t, z_base + height*0.52, 0.018, 0.018, height - 0.06)
        if scrolls and span >= 0.42:
            self.torus(mat_key, mx, my, z_base + height*0.52, min(0.11, height*0.28), 0.013, maj=8, min_s=3, rot=(math.pi/2, 0, ang))

    def lamp_head(self, x, y, z, scale=1.0):
        self.cyl("iron_dark", x, y, z + 0.04*scale, 0.048*scale, 0.04*scale, 0.08*scale, segs=6)
        self.cyl("lantern_glow", x, y, z + 0.13*scale, 0.055*scale, 0.075*scale, 0.12*scale, segs=6)
        self.cyl("tarnished_brass", x, y, z + 0.22*scale, 0.095*scale, 0.01*scale, 0.07*scale, segs=6)
        self.sphere("tarnished_brass", x, y, z + 0.27*scale, 0.025*scale, subdiv=1)

    def palm_tree(self, x, y, z, height=1.2, lean=(0.08, -0.06), fronds=6):
        segs = 4
        px, py, pz = x, y, z
        for i in range(segs):
            nx = x + lean[0] * ((i + 1) / segs) ** 1.4
            ny = y + lean[1] * ((i + 1) / segs) ** 1.4
            nz = z + height * ((i + 1) / segs)
            mx, my, mz = 0.5*(px+nx), 0.5*(py+ny), 0.5*(pz+nz)
            r1 = 0.075 * (1.0 - 0.45 * (i / segs))
            r2 = 0.075 * (1.0 - 0.45 * ((i+1) / segs))
            self.cyl("timber_weathered", mx, my, mz, r1, r2, height/segs + 0.03, segs=6)
            px, py, pz = nx, ny, nz
        for k in range(fronds):
            ang = 2.0 * math.pi * k / fronds + 0.3
            fx = px + math.cos(ang) * 0.28 * (height/1.2)
            fy = py + math.sin(ang) * 0.28 * (height/1.2)
            self.box("palm_frond" if k % 2 == 0 else "ivy_moss", fx, fy, pz + 0.02, 0.52 * (height/1.2), 0.14 * (height/1.2), 0.03, rot=(0, 0.32, ang))
            fx2 = px + math.cos(ang) * 0.50 * (height/1.2)
            fy2 = py + math.sin(ang) * 0.50 * (height/1.2)
            self.box("ivy_green", fx2, fy2, pz - 0.10, 0.30 * (height/1.2), 0.10 * (height/1.2), 0.025, rot=(0, 0.78, ang))

    def ivy_cluster(self, pts):
        for i, (ix, iy, iz, ir) in enumerate(pts):
            self.sphere("ivy_green" if i % 2 == 0 else "ivy_moss", ix, iy, iz, ir, sx=1.1, sy=0.88, sz=1.2, subdiv=1)

    def crate(self, x, y, z, s=0.30, rot_z=0.0):
        self.box("timber_weathered", x, y, z + s*0.5, s, s, s, rot=(0, 0, rot_z))
        self.box("varnished_teak", x, y, z + s*0.5, s*1.04, s*0.18, s*1.04, rot=(0, 0, rot_z))
        self.box("varnished_teak", x, y, z + s*0.5, s*0.18, s*1.04, s*1.04, rot=(0, 0, rot_z))

    def barrel(self, x, y, z, r=0.14, h=0.34):
        self.cyl("teak_warm", x, y, z + h*0.25, r*0.86, r, h*0.5, segs=8)
        self.cyl("teak_warm", x, y, z + h*0.75, r, r*0.86, h*0.5, segs=8)
        for hz in (z + h*0.22, z + h*0.78):
            self.cyl("iron_dark", x, y, hz, r*0.97, r*0.97, 0.025, segs=8)

    def materialize(self, col):
        objs = []
        for name, (bm, mat) in self.parts.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bm.normal_update()
            md = bpy.data.meshes.new(name)
            bm.to_mesh(md)
            bm.free()
            o = bpy.data.objects.new(name, md)
            o.data.materials.append(mat)
            col.objects.link(o)
            objs.append(o)
        return objs


def _add_studio_lights(scene, col, dark_world=False):
    def add_l(name, ltype, energy, color, loc, rot_deg, size=5.0):
        ld = bpy.data.lights.new(name=name, type=ltype)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, 'size') and ltype == 'AREA':
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)

    add_l("Studio_Sun",  'SUN',  3.4 if not dark_world else 2.4, (1.0, 0.96, 0.88), (6.0, -7.0, 9.0),  (48, 14, 32))
    add_l("Studio_Fill", 'AREA', 150.0, (0.76, 0.88, 1.0), (-6.0, -4.0, 5.5), (58, 0, -52), size=6.0)
    add_l("Studio_Rim",  'AREA', 120.0, (1.0, 0.88, 0.72), (2.5, 6.5, 5.0),   (118, 0, 15), size=4.5)
    world = bpy.data.worlds.new("Studio_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.09, 0.08, 0.14, 1.0) if dark_world else (0.14, 0.18, 0.22, 1.0)
        bg.inputs[1].default_value = 0.85


def _get_mat_props(mat):
    r, g, b, metallic, roughness, em_strength, alpha = 0.65, 0.62, 0.56, 0.0, 0.5, 0.0, 1.0
    if mat and mat.use_nodes and mat.node_tree:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            bc = bsdf.inputs.get('Base Color')
            if bc:
                c = bc.default_value
                r, g, b = float(c[0]), float(c[1]), float(c[2])
            if 'Metallic' in bsdf.inputs: metallic = float(bsdf.inputs['Metallic'].default_value)
            if 'Roughness' in bsdf.inputs: roughness = float(bsdf.inputs['Roughness'].default_value)
            if 'Emission Strength' in bsdf.inputs: em_strength = float(bsdf.inputs['Emission Strength'].default_value)
            if 'Alpha' in bsdf.inputs: alpha = float(bsdf.inputs['Alpha'].default_value)
    return (r, g, b, metallic, roughness, em_strength, alpha)


def finish_and_export(builder, asset_id, babylon_name=None, icon_kind=None, mat_id_base=4000, ortho_scale=None, cam_dir=(-6.2, -7.1, 5.2), dark_world=False):
    """Materialize builder, render 320x320 transparent icon, save .blend/.glb, and export fixed .babylon."""
    scene = bpy.context.scene
    col = bpy.context.collection
    babylon_name = babylon_name or asset_id
    icon_kind = icon_kind or asset_id

    objs = builder.materialize(col)
    _add_studio_lights(scene, col, dark_world=dark_world)

    # Bounding box
    min_v = [min(min((o.matrix_world @ v.co)[i] for v in o.data.vertices) for o in objs) for i in range(3)]
    max_v = [max(max((o.matrix_world @ v.co)[i] for v in o.data.vertices) for o in objs) for i in range(3)]
    span_x, span_y, span_z = max_v[0] - min_v[0], max_v[1] - min_v[1], max_v[2] - min_v[2]
    center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.46))

    # Render transparent 320x320 icon
    cam_data = bpy.data.cameras.new("Studio_IconCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = ortho_scale if ortho_scale else max(span_x, span_y, span_z * 1.15) * 1.56
    cam_obj = bpy.data.objects.new("Studio_IconCam", cam_data)
    col.objects.link(cam_obj)
    cdir = Vector(cam_dir).normalized() * max(12.0, max(span_x, span_y, span_z) * 3.0)
    cam_pos = center + cdir
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else ('BLENDER_EEVEE' if 'BLENDER_EEVEE' in engine_items else engine_items[0])
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    os.makedirs(ICONS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)

    icon_path = os.path.join(ICONS_DIR, f"icon-{icon_kind}.png")
    scene.render.filepath = icon_path
    win = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    # Save .blend & .glb
    blend_path = os.path.join(BLENDER_DIR, f"{asset_id}.blend")
    glb_path = os.path.join(BLENDER_DIR, f"{asset_id}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"window": win, "active_object": objs[0], "selected_objects": objs}
    if area and region:
        ov.update({"area": area, "region": region})
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', use_selection=False)

    # Export fixed left-handed CW .babylon
    depsgraph = bpy.context.evaluated_depsgraph_get()
    skip_prefixes = ('Camera', 'Light', 'Backdrop', 'Studio')
    export_objs = [o for o in scene.objects if o.type == 'MESH' and not o.hide_viewport and not o.hide_render and not any(o.name.startswith(p) for p in skip_prefixes)]

    min_y, max_y = float('inf'), float('-inf')
    for obj in export_objs:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        mw = obj.matrix_world
        for v in me.vertices:
            py = float((mw @ v.co).z)
            if py < min_y: min_y = py
            if py > max_y: max_y = py
        ev.to_mesh_clear()
    height = max(0.01, max_y - min_y)

    mat_groups, mat_order = {}, []
    for obj in export_objs:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        mw = obj.matrix_world
        nmat = mw.to_3x3().inverted_safe().transposed()
        uv_layer = me.uv_layers.active.data if me.uv_layers.active else None
        has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
        obj_mats = ev.data.materials
        for tri in me.loop_triangles:
            mat = obj_mats[tri.material_index] if tri.material_index < len(obj_mats) else None
            mname = mat.name if mat else 'default_mat'
            if mname not in mat_groups:
                mat_groups[mname] = {'name': mname, 'mat': mat, 'positions': [], 'normals': [], 'uvs': [], 'colors': [], 'indices': [], 'vert_map': {}}
                mat_order.append(mname)
            grp = mat_groups[mname]
            t_pts, t_nrm, t_uvs, t_aos = [], [], [], []
            for li in (tri.loops[0], tri.loops[1], tri.loops[2]):
                loop = me.loops[li]
                v = me.vertices[loop.vertex_index]
                wp = mw @ v.co
                px, py, pz = float(wp.x), float(wp.z), float(wp.y)
                rn = me.corner_normals[li].vector if has_cn else v.normal
                wn = nmat @ rn
                wn = wn.normalized() if wn.length > 1e-8 else Vector((0.0, 0.0, 1.0))
                nx, ny, nz = float(wn.x), float(wn.z), float(wn.y)
                ao = min(1.0, max(0.84, 0.84 + 0.10 * min(1.0, (py - min_y) / max(0.6, height * 0.35)) + 0.06 * max(0.0, ny)))
                uv = (float(uv_layer[li].uv.x), float(uv_layer[li].uv.y)) if uv_layer else (0.0, 0.0)
                t_pts.append((px, py, pz)); t_nrm.append((nx, ny, nz)); t_uvs.append(uv); t_aos.append(ao)
            p0, p1, p2 = t_pts
            e1 = (p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]); e2 = (p2[0]-p0[0], p2[1]-p0[1], p2[2]-p0[2])
            cx, cy, cz = e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0]
            navg = (t_nrm[0][0]+t_nrm[1][0]+t_nrm[2][0], t_nrm[0][1]+t_nrm[1][1]+t_nrm[2][1], t_nrm[0][2]+t_nrm[1][2]+t_nrm[2][2])
            order = (0, 1, 2) if (cx*navg[0] + cy*navg[1] + cz*navg[2]) <= 0.0 else (0, 2, 1)
            v_out = []
            for k in order:
                px, py, pz = t_pts[k]; nx, ny, nz = t_nrm[k]; u, vv = t_uvs[k]; ao = t_aos[k]
                key = (round(px,4), round(py,4), round(pz,4), round(nx,2), round(ny,2), round(nz,2), round(ao,2))
                idx = grp['vert_map'].get(key)
                if idx is None:
                    idx = len(grp['positions']) // 3
                    grp['vert_map'][key] = idx
                    grp['positions'].extend((round(px,4), round(py,4), round(pz,4)))
                    grp['normals'].extend((round(nx,4), round(ny,4), round(nz,4)))
                    grp['uvs'].extend((round(u,3), round(vv,3)))
                    ao_r = round(ao,3)
                    grp['colors'].extend((ao_r, ao_r, ao_r, 1.0))
                v_out.append(idx)
            grp['indices'].extend(v_out)
        ev.to_mesh_clear()

    materials, meshes = [], []
    total_verts = total_tris = 0
    for i, mname in enumerate(mat_order):
        grp = mat_groups[mname]
        vcount, icount = len(grp['positions']) // 3, len(grp['indices'])
        if vcount == 0 or icount == 0:
            continue
        r, g, b, metallic, roughness, em_strength, alpha = _get_mat_props(grp['mat'])
        d = [round(min(0.92, (max(0.0, c) ** 0.72) * 0.96), 4) for c in (r, g, b)]
        lname = mname.lower()
        if metallic > 0.45:
            spec, spec_pow = [round(d[0]*0.65, 3), round(d[1]*0.62, 3), round(d[2]*0.55, 3)], int(max(24, min(72, (1.0 - roughness) * 80)))
        elif alpha < 0.95 or 'glass' in lname or 'water' in lname:
            spec, spec_pow = [0.55, 0.62, 0.65], 76
        else:
            spec, spec_pow = [0.07, 0.07, 0.065], 24

        if 'lantern' in lname or 'glow' in lname:
            emissive = [0.95, 0.72, 0.28]
        elif 'amber_flame' in lname or 'flame' in lname:
            emissive = [0.98, 0.50, 0.14]
        elif 'rune' in lname or 'violet' in lname:
            emissive = [0.64, 0.30, 0.96]
        elif 'beacon' in lname:
            emissive = [0.95, 0.18, 0.12]
        elif 'window' in lname and ('warm' in lname or r > 0.6):
            emissive = [0.58, 0.44, 0.20]
        else:
            emissive = [0, 0, 0]

        mat_uid, mesh_uid = mat_id_base + i*2 + 1, mat_id_base + i*2 + 2
        materials.append({
            "name": mname, "id": mname, "uniqueId": mat_uid,
            "ambient": [0.16, 0.16, 0.18], "diffuse": d, "specular": spec, "emissive": emissive,
            "specularPower": spec_pow, "alpha": round(alpha, 3), "backFaceCulling": True,
            "useVertexColors": True, "maxSimultaneousLights": 8,
        })
        meshes.append({
            "name": f"part_{i}_{mname}", "id": f"part_{i}_{mname}", "uniqueId": mesh_uid, "type": "Mesh",
            "position": [0,0,0], "rotation": [0,0,0], "scaling": [1,1,1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": mname, "materialUniqueId": mat_uid,
            "positions": grp['positions'], "normals": grp['normals'], "uvs": grp['uvs'],
            "colors": grp['colors'], "indices": grp['indices'],
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": vcount, "indexStart": 0, "indexCount": icount}],
        })
        total_verts += vcount; total_tris += icount // 3

    babylon_path = os.path.join(MODELS_DIR, f"{babylon_name}.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump({"autoClear": True, "clearColor": [0.2,0.2,0.3,1], "ambientColor": [0,0,0], "gravity": [0,-9.81,0], "useRightHandedSystem": False, "materials": materials, "meshes": meshes, "lights": [], "cameras": []}, f, separators=(',',':'))
    print(f"[{asset_id} -> {babylon_name}.babylon] verts={total_verts}, tris={total_tris}, mats={len(materials)}, babylon={os.path.getsize(babylon_path)}B, icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")
    return babylon_path, icon_path
