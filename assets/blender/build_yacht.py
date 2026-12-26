"""Private Motor Yacht 'IMMACULATE I' (yacht-immaculate.babylon)
Exact 1:1 Match to Breakout 02 of assets/concepts/pier-spec.jpg!

Coordinate contract (matching game/lib/game/transport-models.ts):
- Blender +Y -> Babylon +Z (BOW / forward direction!)
- Blender -Y -> Babylon -Z (STERN / aft cockpit & wake!)
- Blender +X -> Babylon +X (STARBOARD), -X -> PORT
- Blender +Z -> Babylon +Y (HEIGHT, waterline at Z=0.0, keel down to -0.32!)
- Total length ~5.45m (Y in [-2.72, +2.74]), beam ~2.04m (X in [-1.02, +1.02])
- Spacious open aft VIP teak cockpit (Y in [-2.25, -0.32], deck Z=0.58) so the 8 animated
  passengers in transport-models.ts sit naturally aboard!
- 2K Cycles procedural PBR bake -> 1 single draw call (.babylon), CW left-handed winding (pos === 0).
"""
import bpy, bmesh, math, os, json, time
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shaders (Old-Money Classic Commuter Yacht!)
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
        tc.location = (-1200, 0)
        mats[name] = m
        return m, nt, nodes, links, bsdf, tc

    def add_noise(nodes, links, vec_out, scale, detail=8.0, rough=0.62, dist=0.0):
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.28, dist=0.012):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Glossy Deep Navy Marine Steel Hull (subtle sea-spray sheen & micro hull-plate texture!)
    m, nt, nodes, links, bsdf, tc = make_base("hull_navy")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 5.5, detail=7.0, rough=0.58)
    rp = add_ramp(nodes, links, n1.outputs['Fac'], [
        (0.22, (0.015, 0.038, 0.088)),
        (0.55, (0.028, 0.068, 0.148)),
        (0.86, (0.048, 0.102, 0.210)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.28
    bsdf.inputs['Roughness'].default_value = 0.26
    add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.14, dist=0.008)

    # 2. Deep Crimson Anti-Fouling Bootstripe & Keel Hull
    m, nt, nodes, links, bsdf, tc = make_base("hull_crimson")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 8.0, detail=7.0, rough=0.65)
    rp = add_ramp(nodes, links, n1.outputs['Fac'], [
        (0.22, (0.14, 0.018, 0.018)),
        (0.55, (0.28, 0.036, 0.032)),
        (0.85, (0.40, 0.058, 0.046)),
    ])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.05
    bsdf.inputs['Roughness'].default_value = 0.45
    add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.20, dist=0.010)

    # 3. Antique-Cream Lacquered Yacht Superstructure & White Marine Radome + Leather Upholstery
    for cname, c0, c1, c2, rough, met, b_str in (
        ("cabin_cream",   (0.36, 0.34, 0.29), (0.56, 0.54, 0.47), (0.68, 0.66, 0.59), 0.30, 0.05, 0.12),
        ("leather_cream", (0.28, 0.23, 0.16), (0.45, 0.38, 0.28), (0.58, 0.50, 0.38), 0.58, 0.00, 0.28),
        ("ensign_navy",   (0.025,0.055,0.125),(0.045,0.095,0.200),(0.075,0.145,0.280),0.82, 0.00, 0.22),
        ("ensign_red",    (0.22, 0.032,0.032),(0.38, 0.055,0.048),(0.50, 0.085,0.072),0.82, 0.00, 0.22),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=7.0, rough=0.62)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.56, c1), (0.86, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    # 4. Caulking-Seamed Varnished Teak Foredeck & Deep Glossy Mahogany Trim!
    for wname, c0, c1, c2, rough, sc_xyz, plank_seams in (
        ("teak_deck",        (0.115, 0.062, 0.026), (0.235, 0.132, 0.058), (0.355, 0.210, 0.098), 0.42, (12.0, 1.5, 6.0), True),
        ("mahogany_varnish", (0.065, 0.022, 0.010), (0.155, 0.056, 0.022), (0.255, 0.102, 0.042), 0.24, (6.0,  2.0, 6.0), False),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = sc_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ng = add_noise(nodes, links, mp.outputs['Vector'], 4.5, detail=9.0, rough=0.66, dist=0.65)
        rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        col_out = rt.outputs['Color']
        bump_src = ng.outputs['Fac']
        if plank_seams:
            # Fine longitudinal black marine deck caulking lines along X!
            wav = nodes.new('ShaderNodeTexWave')
            wav.wave_type = 'BANDS'
            wav.bands_direction = 'X'
            wav.inputs['Scale'].default_value = 9.5
            wav.inputs['Distortion'].default_value = 0.25
            links.new(tc.outputs['Object'], wav.inputs['Vector'])
            seam_r = add_ramp(nodes, links, wav.outputs['Fac'], [(0.0, (0.0,)*3), (0.10, (1.0,)*3)])
            mix_c = nodes.new('ShaderNodeMix')
            mix_c.data_type = 'RGBA'
            mix_c.inputs['A'].default_value = (0.018, 0.015, 0.012, 1.0)
            links.new(seam_r.outputs['Color'], mix_c.inputs['Factor'])
            links.new(col_out, mix_c.inputs['B'])
            col_out = mix_c.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, bump_src, bsdf, strength=0.34, dist=0.010)

    # 5. Gleaming Marine Stainless Chrome, Tarnished Brass Fittings & Dark Tinted Bridge Glass!
    for mname, stops, met, rough, b_str in (
        ("steel_chrome", [(0.25, (0.48, 0.52, 0.56)), (0.60, (0.72, 0.76, 0.80)), (0.88, (0.86, 0.89, 0.92))], 0.95, 0.16, 0.10),
        ("brass_aged",   [(0.24, (0.28, 0.19, 0.06)), (0.56, (0.60, 0.44, 0.16)), (0.85, (0.80, 0.62, 0.24))], 0.90, 0.20, 0.16),
        ("rubber_dark",  [(0.25, (0.020,0.022,0.026)),(0.65, (0.042,0.046,0.052)),(0.90, (0.070,0.074,0.082))],0.10, 0.76, 0.30),
        ("bridge_glass", [(0.25, (0.025,0.068,0.095)),(0.60, (0.055,0.135,0.175)),(0.88, (0.115,0.220,0.265))],0.35, 0.12, 0.06),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 10.0, detail=7.0, rough=0.60)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.008)

    # 6. Warm Interior Cabin Glow + Port/Starboard Nav Lights + Masthead Searchlight!
    for ename, base_c, em_c, em_s in (
        ("cabin_glow",    (0.66, 0.44, 0.18), (0.85, 0.56, 0.22), 1.65),
        ("nav_port",      (0.88, 0.12, 0.08), (1.00, 0.16, 0.10), 4.0),
        ("nav_starboard", (0.10, 0.85, 0.32), (0.14, 1.00, 0.38), 4.0),
        ("searchlight",   (0.98, 0.88, 0.62), (1.00, 0.90, 0.65), 4.2),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(ename)
        bsdf.inputs['Base Color'].default_value = (*base_c, 1.0)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.16
        bsdf.inputs['Emission Color'].default_value = (*em_c, 1.0)
        bsdf.inputs['Emission Strength'].default_value = em_s

    return mats


# ---------------------------------------------------------------------------
# 2. High-Detail Sculpted BMesh Builder
# ---------------------------------------------------------------------------
class HeroBuilder:
    def __init__(self, mats):
        self.mats = mats
        self.mat_list = list(mats.keys())
        self.mat_idx = {k: i for i, k in enumerate(self.mat_list)}
        self.bm = bmesh.new()

    def _add(self, b2, mat_key, smooth=False):
        mi = self.mat_idx[mat_key]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.010, segs=1, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            lim = min(bevel, sx * 0.28, sy * 0.28, sz * 0.28)
            if lim > 1e-4:
                bmesh.ops.bevel(b2, geom=b2.edges[:], offset=lim, segments=segs, affect='EDGES', clamp_overlap=True)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), cap=True, smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, segs=14, rings=10, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.020, segs=8, smooth=True, closed=False):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
        prev_u = None
        for i, p in enumerate(vecs):
            if closed:
                t = (vecs[(i + 1) % n] - vecs[(i - 1) % n]).normalized()
            elif i == 0:
                t = (vecs[1] - vecs[0]).normalized()
            elif i == n - 1:
                t = (vecs[-1] - vecs[-2]).normalized()
            else:
                t = (vecs[i + 1] - vecs[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((1, 0, 0))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                    u = t.cross(ref).normalized()
                else:
                    u.normalize()
            prev_u = u
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                ring.append(b2.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r))
            rings.append(ring)
        span = n if closed else n - 1
        for i in range(span):
            ni = (i + 1) % n
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b2.faces.new(tuple(reversed(rings[0])))
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def loft_sections(self, mk, sections, closed_ring=True, cap_start=True, cap_end=True, smooth=True):
        """Loft a list of equal-length 3D cross-section vertex loops into a smooth naval hull/cabin surface."""
        b2 = bmesh.new()
        rings = [[b2.verts.new(p) for p in sec] for sec in sections]
        nr = len(rings)
        np_ = len(rings[0])
        for j in range(nr - 1):
            span = np_ if closed_ring else np_ - 1
            for i in range(span):
                ni = (i + 1) % np_
                try:
                    b2.faces.new((rings[j][i], rings[j][ni], rings[j+1][ni], rings[j+1][i]))
                except ValueError:
                    pass
        if cap_start and closed_ring:
            try:
                b2.faces.new(tuple(reversed(rings[0])))
            except ValueError:
                pass
        if cap_end and closed_ring:
            try:
                b2.faces.new(tuple(rings[-1]))
            except ValueError:
                pass
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Private Motor Yacht "IMMACULATE I"
# ---------------------------------------------------------------------------
def hull_beam_at(t):
    """Half-beam profile from stern (t=0, Y=-2.45) to sharp raked bow stem (t=1, Y=+2.68)."""
    if t >= 0.995:
        return 0.015
    # Classic Down-East / Riva commuter hull: wide graceful midships tapering to sharp flaring bow
    aft = 0.86 + 0.14 * math.sin(min(1.0, t / 0.55) * math.pi * 0.5)
    bow_t = max(0.0, (t - 0.45) / 0.55)
    bow_taper = math.pow(max(0.0, 1.0 - bow_t ** 1.65), 0.72)
    return 1.01 * aft * bow_taper


def sheer_z_at(t):
    """Graceful classic rising sheerline from stern (Z=0.72) sweeping up to proud bow (Z=1.02)."""
    return 0.72 + 0.06 * t + 0.24 * (t ** 2.4)


def chine_z_at(t):
    """Waterline chine rising gently toward bow stem."""
    return 0.06 + 0.08 * t + 0.20 * (t ** 2.6)


def keel_z_at(t):
    """Deep V-keel staying submerged below waterline, sweeping up at stem."""
    return -0.28 + 0.08 * t + 0.46 * (t ** 4.0)


def build_yacht_geometry(mats):
    hb = HeroBuilder(mats)

    # =========================================================================
    # A. MULTI-STATION LOFTED NAVAL HULL (Crimson Lower Hull + Navy Topsides + Brass Cove Stripe!)
    # =========================================================================
    n_st = 20
    ts = [i / (n_st - 1) for i in range(n_st)]
    ys = [-2.45 + t * 5.13 for t in ts]  # Stern Y=-2.45 -> Bow stem Y=+2.68

    # 1. Lower Crimson Anti-Fouling Underwater Hull (keel -> bootstripe Z=chine+0.08)
    low_secs = []
    for t, y in zip(ts, ys):
        b = hull_beam_at(t)
        kz = keel_z_at(t)
        cz = chine_z_at(t)
        bz = cz + 0.09
        b_ch = b * (0.86 if t < 0.75 else 0.72)
        b_bt = b * (0.91 if t < 0.75 else 0.80)
        # Cross-section loop around starboard -> keel -> port -> deck closure
        sec = [
            ( 0.000, y, kz),
            ( b_ch * 0.55, y, kz * 0.45 + cz * 0.55),
            ( b_ch, y, cz),
            ( b_bt, y, bz),
            (-b_bt, y, bz),
            (-b_ch, y, cz),
            (-b_ch * 0.55, y, kz * 0.45 + cz * 0.55),
        ]
        low_secs.append(sec)
    hb.loft_sections("hull_crimson", low_secs, closed_ring=True, cap_start=True, cap_end=True, smooth=True)

    # 2. Upper Deep Navy Marine-Steel Flared Topsides (bootstripe -> graceful sweeping sheerline!)
    up_secs = []
    for t, y in zip(ts, ys):
        b = hull_beam_at(t)
        cz = chine_z_at(t)
        bz = cz + 0.075
        sz = sheer_z_at(t)
        mz = 0.5 * (bz + sz)
        b_bt = b * (0.905 if t < 0.75 else 0.79)
        b_md = b * (0.975 if t < 0.75 else 0.90)
        b_sh = b * 1.02  # subtle proud bow flare!
        sec = [
            ( b_bt, y, bz),
            ( b_md, y, mz),
            ( b_sh, y, sz),
            ( b_sh * 0.96, y, sz + 0.025),
            (-b_sh * 0.96, y, sz + 0.025),
            (-b_sh, y, sz),
            (-b_md, y, mz),
            (-b_bt, y, bz),
        ]
        up_secs.append(sec)
    hb.loft_sections("hull_navy", up_secs, closed_ring=True, cap_start=True, cap_end=True, smooth=True)

    # 3. Crisp White/Cream Bootstripe & Tarnished-Brass Sheer Rub-Rail along BOTH flanks!
    for sgn in (-1.0, 1.0):
        boot_pts = []
        sheer_pts = []
        cove_pts = []
        for t, y in zip(ts, ys):
            b = hull_beam_at(t)
            cz = chine_z_at(t)
            sz = sheer_z_at(t)
            b_bt = b * (0.915 if t < 0.75 else 0.805)
            boot_pts.append((sgn * (b_bt + 0.008), y, cz + 0.088))
            sheer_pts.append((sgn * (b * 1.028 + 0.008), y, sz + 0.010))
            cove_pts.append((sgn * (b * 1.008 + 0.008), y, sz - 0.085))
        hb.tube("cabin_cream", boot_pts, radius=0.022, segs=6)
        hb.tube("mahogany_varnish", sheer_pts, radius=0.036, segs=8)
        hb.tube("brass_aged", cove_pts, radius=0.014, segs=6)

    # 4. Sculpted Varnished-Teak Foredeck & Full Deck Inlay + Recessed Aft VIP Cockpit Well!
    # Forward deck & side walkaround deck surface (lofted cleanly to hull sheer shape!)
    deck_secs = []
    for t, y in zip(ts, ys):
        b = max(0.015, hull_beam_at(t) * 0.94)
        sz = sheer_z_at(t)
        z_d = sz + 0.015 if y > -0.25 else sz - 0.020
        sec = [(-b, y, z_d - 0.06), (b, y, z_d - 0.06), (b, y, z_d), (0.0, y, z_d + 0.035), (-b, y, z_d)]
        deck_secs.append(sec)
    # Only fill solid foredeck (Y >= -0.35) so aft cockpit well stays recessed & open for VIP seating!
    fore_secs = [s for s, y in zip(deck_secs, ys) if y >= -0.45]
    hb.loft_sections("teak_deck", fore_secs, closed_ring=True, cap_start=True, cap_end=True, smooth=True)

    # Open Aft VIP Cockpit Caulked-Teak Floor (sits cleanly above hull sheer Z=0.75 -> ZERO navy bleed-through!)
    hb.box("teak_deck", 0.0, -1.32, 0.77, 1.62, 2.12, 0.055, bevel=0.008)
    # Glossy Varnished Mahogany Side Coamings & Curved Stern Gunwale Bolster enclosing the aft cockpit!
    for sgn in (-1.0, 1.0):
        hb.box("mahogany_varnish", sgn * 0.84, -1.36, 0.87, 0.16, 2.16, 0.20, bevel=0.014)
        hb.box("teak_deck",        sgn * 0.84, -1.36, 0.98, 0.18, 2.18, 0.035, bevel=0.008)
    hb.box("mahogany_varnish", 0.0, -2.38, 0.88, 1.72, 0.16, 0.22, bevel=0.014)
    hb.box("teak_deck",        0.0, -2.38, 1.00, 1.76, 0.19, 0.038, bevel=0.008)
    # Curved Antique-Cream Leather Aft Transom Bench & Side Lounge Cushions!
    hb.box("leather_cream", 0.0, -2.14, 0.86, 1.38, 0.30, 0.14, bevel=0.025)
    hb.box("leather_cream", 0.0, -2.26, 1.00, 1.40, 0.11, 0.18, rot=(0.15, 0, 0), bevel=0.022)
    for sgn in (-1.0, 1.0):
        hb.box("leather_cream", sgn * 0.64, -1.30, 0.85, 0.24, 1.32, 0.12, bevel=0.020)
        hb.box("leather_cream", sgn * 0.74, -1.30, 0.95, 0.08, 1.32, 0.14, bevel=0.014)

    # Polished Teak Stern Swim Platform + Stainless-Steel Telescoping Boarding Ladder!
    hb.box("teak_deck",    0.0, -2.58, 0.18, 1.56, 0.34, 0.065, bevel=0.012)
    hb.box("rubber_dark",  0.0, -2.74, 0.18, 1.58, 0.04, 0.055, bevel=0.008)
    for sx_l in (0.34, 0.58):
        hb.tube("steel_chrome", [(sx_l, -2.73, 0.20), (sx_l, -2.76, -0.10)], radius=0.012, segs=6)
    for zr in (0.10, -0.02):
        hb.tube("steel_chrome", [(0.34, -2.75, zr), (0.58, -2.75, zr)], radius=0.010, segs=6)

    # =========================================================================
    # B. CLASSIC CREAM & MAHOGANY PILOT-HOUSE CABIN SUPERSTRUCTURE (Breakout 02!)
    # =========================================================================
    # Forward Low Streamlined Cabin Trunk (Y in [+1.05, +2.05], cream cabin sides + teak skylight hatch!)
    trunk_secs = [
        [(-0.74, 1.00, 0.80), (0.74, 1.00, 0.80), (0.64, 1.00, 1.12), (0.0, 1.00, 1.18), (-0.64, 1.00, 1.12)],
        [(-0.62, 1.52, 0.85), (0.62, 1.52, 0.85), (0.52, 1.52, 1.10), (0.0, 1.52, 1.15), (-0.52, 1.52, 1.10)],
        [(-0.44, 1.98, 0.90), (0.44, 1.98, 0.90), (0.34, 1.98, 1.06), (0.0, 1.98, 1.10), (-0.34, 1.98, 1.06)],
    ]
    hb.loft_sections("cabin_cream", trunk_secs, closed_ring=True, cap_start=True, cap_end=True, smooth=True)
    # Teak-framed Foredeck Skylight Hatch + Brass Circular Hull/Trunk Portholes!
    hb.box("mahogany_varnish", 0.0, 1.56, 1.14, 0.42, 0.42, 0.06, rot=(-0.06, 0, 0), bevel=0.008)
    hb.box("bridge_glass",     0.0, 1.56, 1.17, 0.32, 0.32, 0.02, rot=(-0.06, 0, 0), bevel=0.003)
    for sgn in (-1.0, 1.0):
        for py_p in (1.30, 1.72):
            bx_p = sgn * (0.63 if py_p < 1.5 else 0.50)
            hb.cyl("brass_aged", bx_p, py_p, 0.98, 0.062, 0.062, 0.032, segs=12, rot=(0, math.pi/2, sgn*-0.24))
            hb.cyl("cabin_glow", bx_p + sgn*0.012, py_p, 0.98, 0.044, 0.044, 0.022, segs=10, rot=(0, math.pi/2, sgn*-0.24))

    # Main Pilot-House / Wheelhouse Cabin (Y in [-0.34, +1.18], Z = 0.80 .. 1.62)
    # Lower cream cabin base + varnished mahogany window surround + warm tinted bridge glass!
    hb.box("cabin_cream", 0.0, 0.36, 0.96, 1.46, 1.46, 0.36, bevel=0.022)
    # Upper glazed wheelhouse with sleek raked forward windshield!
    wh_secs = [
        [(-0.71, -0.34, 1.12), (0.71, -0.34, 1.12), (0.64, -0.34, 1.56), (-0.64, -0.34, 1.56)],
        [(-0.70,  0.56, 1.12), (0.70,  0.56, 1.12), (0.63,  0.56, 1.56), (-0.63,  0.56, 1.56)],
        [(-0.65,  1.10, 1.10), (0.65,  1.10, 1.10), (0.56,  0.84, 1.54), (-0.56,  0.84, 1.54)],
    ]
    hb.loft_sections("cabin_cream", wh_secs, closed_ring=True, cap_start=True, cap_end=True, smooth=False)

    # Raked 3-Pane Panoramic Forward Bridge Windshield (positive X rot tilts top +Z backward toward -Y -> 100% flush!)
    ws_pitch = 0.534
    hb.box("mahogany_varnish", 0.0, 0.99, 1.33, 1.18, 0.045, 0.44, rot=(ws_pitch, 0, 0), bevel=0.008)
    hb.box("bridge_glass",     0.0, 1.01, 1.33, 1.06, 0.028, 0.35, rot=(ws_pitch, 0, 0), bevel=0.003)
    hb.box("cabin_glow",       0.0, 0.985, 1.32, 0.96, 0.020, 0.28, rot=(ws_pitch, 0, 0), bevel=0.0)
    for mx_w in (-0.34, 0.0, 0.34):
        hb.box("mahogany_varnish", mx_w, 1.018, 1.33, 0.038, 0.042, 0.40, rot=(ws_pitch, 0, 0), bevel=0.004)
    # Mahogany-framed Side Wheelhouse Windows (2 large panoramic panes per side + warm interior glow!)
    for sgn in (-1.0, 1.0):
        hb.box("mahogany_varnish", sgn * 0.675, 0.30, 1.34, 0.048, 1.12, 0.36, rot=(0, sgn*-0.14, 0), bevel=0.008)
        hb.box("bridge_glass",     sgn * 0.692, 0.30, 1.34, 0.024, 1.00, 0.27, rot=(0, sgn*-0.14, 0), bevel=0.002)
        hb.box("cabin_glow",       sgn * 0.668, 0.30, 1.34, 0.024, 0.92, 0.22, rot=(0, sgn*-0.14, 0), bevel=0.0)
        for wy_m in (0.04, 0.52):
            hb.box("mahogany_varnish", sgn * 0.696, wy_m, 1.34, 0.036, 0.045, 0.34, rot=(0, sgn*-0.14, 0), bevel=0.004)
    # Rear Companionway Teak Door & Window opening into the aft VIP cockpit (pushed cleanly outside rear wall!)
    hb.box("mahogany_varnish", 0.0, -0.36, 1.17, 0.48, 0.048, 0.72, bevel=0.006)
    hb.box("cabin_glow",       0.0, -0.382, 1.34, 0.34, 0.022, 0.30, bevel=0.0)
    hb.sphere("brass_aged",    0.16, -0.398, 1.14, 0.018, segs=8, rings=6)

    # Campered Cream Hardtop Wheelhouse Roof with Overhanging Aft Visor & Mahogany Eyebrow!
    hb.box("cabin_cream",      0.0, 0.22, 1.60, 1.44, 1.56, 0.085, bevel=0.024)
    hb.box("mahogany_varnish", 0.0, 0.22, 1.56, 1.48, 1.60, 0.032, bevel=0.008)
    # Stainless-steel roof grab rails & varnished mahogany side handrails
    for sgn in (-1.0, 1.0):
        hb.tube("steel_chrome", [(sgn*0.60, -0.40, 1.68), (sgn*0.60, 0.72, 1.68)], radius=0.013, segs=6)
        for ry_r in (-0.36, 0.18, 0.68):
            hb.cyl("steel_chrome", sgn*0.60, ry_r, 1.64, 0.010, 0.010, 0.08, segs=6)

    # =========================================================================
    # C. RADAR ARCH, RADOME, BRASS SEARCHLIGHT, NAV LIGHTS, PULPIT RAIL & FLAGS!
    # =========================================================================
    # Sleek Swept-Back Marine Radar Mast & Smooth White Ellipsoid Radome (Breakout 02!)
    hb.box("cabin_cream", 0.0, 0.14, 1.84, 0.13, 0.22, 0.42, rot=(0.34, 0, 0), bevel=0.016)
    hb.box("cabin_cream", 0.0, 0.04, 1.98, 0.52, 0.15, 0.050, bevel=0.010)
    hb.sphere("cabin_cream", 0.0, 0.04, 2.09, 0.23, sx=1.0, sy=1.0, sz=0.46, segs=18, rings=10)  # sleek marine radome!
    hb.cyl("steel_chrome", 0.0, -0.02, 2.28, 0.010, 0.008, 0.34, segs=8)  # VHF whip & masthead pole
    hb.sphere("searchlight", 0.0, -0.02, 2.46, 0.026, segs=10, rings=6)   # glowing anchor light!
    # Twin Chrome Trumpet Air Horns + Brass Forehead Searchlight!
    hb.cyl("brass_aged",  0.0,  0.86, 1.71, 0.056, 0.048, 0.12, segs=12, rot=(math.pi/2, 0, 0))
    hb.cyl("searchlight", 0.0,  0.92, 1.71, 0.045, 0.045, 0.018, segs=10, rot=(math.pi/2, 0, 0))
    hb.cyl("brass_aged",  0.0,  0.85, 1.65, 0.022, 0.028, 0.06, segs=8)
    for sgn in (-1.0, 1.0):
        hb.cyl("steel_chrome", sgn*0.32, 0.72, 1.69, 0.010, 0.026, 0.18, segs=8, rot=(math.pi/2, 0, 0))
        # Port (Red, -X) & Starboard (Green, +X) glowing maritime navigation beacons!
        hb.box("mahogany_varnish", sgn*0.73, 0.58, 1.56, 0.055, 0.12, 0.075, bevel=0.006)
        hb.sphere("nav_starboard" if sgn > 0 else "nav_port", sgn*0.76, 0.62, 1.56, 0.028, segs=10, rings=6)

    # Gleaming Stainless-Steel Bow Pulpit Railing wrapping the entire foredeck!
    rail_l = []
    rail_r = []
    mid_l = []
    mid_r = []
    for t_r in (0.48, 0.58, 0.68, 0.78, 0.88, 0.96, 1.00):
        y_r = -2.45 + t_r * 5.13
        b_r = max(0.03, hull_beam_at(t_r) * 0.94)
        z_r = sheer_z_at(t_r)
        rail_l.append((-b_r, y_r, z_r + 0.30))
        rail_r.append(( b_r, y_r, z_r + 0.30))
        mid_l.append((-b_r, y_r, z_r + 0.16))
        mid_r.append(( b_r, y_r, z_r + 0.16))
        if t_r < 0.99:
            for sgn in (-1.0, 1.0):
                hb.cyl("steel_chrome", sgn*b_r, y_r, z_r + 0.15, 0.010, 0.010, 0.30, segs=6)
    pulpit_top = list(reversed(rail_l)) + rail_r
    pulpit_mid = list(reversed(mid_l)) + mid_r
    hb.tube("steel_chrome", pulpit_top, radius=0.014, segs=8)
    hb.tube("steel_chrome", pulpit_mid, radius=0.009, segs=6)

    # Brass Anchor Windlass, Cleats & Subtle Gilded Anchor-Eye Crest on the Prow Stem!
    hb.cyl("brass_aged", 0.0, 2.26, 1.04, 0.068, 0.060, 0.12, segs=12)
    hb.box("brass_aged", 0.0, 2.52, 1.04, 0.08, 0.32, 0.05, bevel=0.006)  # bowsprit anchor roller!
    for sgn in (-1.0, 1.0):
        hb.box("brass_aged", sgn*0.36, 2.10, 1.02, 0.04, 0.16, 0.032, bevel=0.005)
        hb.box("brass_aged", sgn*0.84, -2.18, 0.89, 0.04, 0.16, 0.032, bevel=0.005)
    # Subtle Signature Gilded Maritime Eye-Emblem right on the navy prow flanks (matching pier archway!)
    for sgn in (-1.0, 1.0):
        hb.sphere("brass_aged", sgn*0.26, 2.38, 0.78, 0.046, sx=0.35, sy=1.35, sz=0.72, segs=10, rings=6)
        hb.sphere("hull_navy",  sgn*0.275, 2.38, 0.78, 0.020, sx=0.45, sy=0.85, sz=0.85, segs=8, rings=6)

    # Forward Bow Burgee Staff + Raked Mahogany Stern Ensign Flagstaff (Breakout 02!)
    hb.cyl("steel_chrome", 0.0, 2.62, 1.24, 0.010, 0.008, 0.44, segs=8)
    hb.box("ensign_navy",  0.0, 2.50, 1.38, 0.016, 0.24, 0.11, rot=(0, 0, 0.08), bevel=0.002)
    # Raked stern yacht ensign (anchored on raised teak transom gunwale Z=1.00!)
    hb.tube("mahogany_varnish", [(0.0, -2.40, 1.00), (0.0, -2.68, 1.76)], radius=0.015, segs=8)
    hb.sphere("brass_aged", 0.0, -2.69, 1.78, 0.026, segs=8, rings=6)
    # Crisp 3-band maritime club ensign (navy / crimson / brass) waving cleanly behind stern!
    hb.box("ensign_navy", 0.02, -2.84, 1.66, 0.016, 0.36, 0.10, rot=(0, 0, -0.14), bevel=0.002)
    hb.box("ensign_red",  0.03, -2.85, 1.56, 0.016, 0.36, 0.10, rot=(0, 0, -0.10), bevel=0.002)
    hb.box("brass_aged",  0.02, -2.74, 1.61, 0.020, 0.08, 0.08, rot=(0, 0, -0.12), bevel=0.002)

    # Finalize single unified mesh object
    mesh = bpy.data.meshes.new("Yacht_Immaculate_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Yacht_Immaculate", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_yacht(obj, mats, tex_size=2048):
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
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None) if win else None
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"active_object": obj, "selected_objects": [obj], "edit_object": obj, "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win
    if area and region:
        ov.update({"area": area, "region": region})

    t0 = time.time()
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0025, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"Yacht UV done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("YachtBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("YachtBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
    img_nodes = {}
    for mk, m in mats.items():
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = img_target
        n.location = (450, 0)
        m.node_tree.nodes.active = n
        img_nodes[mk] = n

    def read_img_array(img):
        arr = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        return arr.reshape((img.size[1], img.size[0], 4))

    def bake_pass(btype, samples=1, target_img=None):
        t_img = target_img if target_img is not None else img_target
        for n in img_nodes.values():
            n.image = t_img
        scene.cycles.samples = samples
        t = time.time()
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=btype, margin=6 if t_img.size[0] >= 2048 else 4, use_clear=True)
        print(f"  Baked {btype} ({t_img.size[0]}x{t_img.size[1]}, {samples} spp) in {time.time()-t:.2f}s")
        return read_img_array(t_img).copy()

    # Pass 1: Pure BaseColor (Metallic temporarily 0 so chrome/brass/navy steel never bake black!)
    saved_metal = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_metal[mk] = bsdf.inputs['Metallic'].default_value
        bsdf.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    img_target.colorspace_settings.name = 'Non-Color'
    base_lin = bake_pass('DIFFUSE', samples=1)
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Metallic'].default_value = saved_metal[mk]

    rough_lin = bake_pass('ROUGHNESS', samples=1)

    saved_em = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_em[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT', samples=1)

    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es
    emissive_lin = bake_pass('EMIT', samples=1)

    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL', samples=1)

    # Local Raytraced Cycles AO
    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 6
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 1.0
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_lin_raw = bake_pass('EMIT', samples=3, target_img=img_ao)
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ao_nodes[mk])
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es

    ao_small = np.clip(ao_lin_raw[:, :, 0], 0.0, 1.0)
    ao_up = np.repeat(np.repeat(ao_small, 2, axis=0), 2, axis=1)
    p = np.pad(ao_up, 1, mode='edge')
    ao_val = ((p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:]) / 9.0)[:, :, None]

    ao_curve = 0.22 + 0.78 * np.power(ao_val, 1.40)
    albedo_lin = np.clip(base_lin[:, :, :3] * ao_curve, 0.0, 1.0)
    albedo_srgb = np.clip(np.power(albedo_lin, 1.0 / 2.02) * 0.88, 0.0, 0.89)
    albedo_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    albedo_out[:, :, :3] = albedo_srgb

    r_ch = np.clip(rough_lin[:, :, 0:1], 0.08, 1.0)
    m_ch = np.clip(metal_lin[:, :, 0:1], 0.0, 1.0)
    gloss = np.power(1.0 - r_ch, 1.65)
    dielectric_spec = gloss * 0.42
    metal_spec = np.power(np.clip(base_lin[:, :, :3], 0.0, 1.0), 1.0 / 2.2) * (0.40 + 0.60 * gloss)
    spec_rgb = np.clip((dielectric_spec * (1.0 - m_ch) + metal_spec * m_ch) * (0.40 + 0.60 * ao_val), 0.0, 0.94)
    spec_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spec_out[:, :, :3] = spec_rgb

    em_srgb = np.clip(np.power(np.clip(emissive_lin[:, :, :3] * 0.48, 0.0, 1.0), 1.0 / 2.2), 0.0, 1.0)
    em_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    em_out[:, :, :3] = em_srgb

    norm_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    norm_out[:, :, :3] = np.clip(normal_arr[:, :, :3], 0.0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)

    def save_clean_webp(arr, filename, quality=92):
        out_path = os.path.join(MODELS_DIR, filename)
        im = bpy.data.images.new(filename, tex_size, tex_size, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(arr.ravel())
        im.filepath_raw = out_path
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = quality
        im.save()
        bpy.data.images.remove(im)
        print(f"  Saved {filename}: {os.path.getsize(out_path)} bytes")
        return out_path

    p_albedo = save_clean_webp(albedo_out, "yacht-immaculate-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "yacht-immaculate-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "yacht-immaculate-spec.webp",   quality=88)
    p_emiss  = save_clean_webp(em_out,     "yacht-immaculate-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    # Apply baked material & render studio beauty + bow close-up
    baked_mat = bpy.data.materials.new("Yacht_Baked_PBR")
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')

    def load_tex(path, non_color=False):
        im = bpy.data.images.load(path)
        im.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn

    t_alb = load_tex(p_albedo, non_color=False)
    t_nrm = load_tex(p_normal, non_color=True)
    t_spc = load_tex(p_spec,   non_color=True)
    t_emi = load_tex(p_emiss,  non_color=False)
    links.new(t_alb.outputs['Color'], bsdf.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.90
    links.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    inv = nodes.new('ShaderNodeInvert')
    links.new(t_spc.outputs['Color'], inv.inputs['Color'])
    links.new(inv.outputs['Color'], bsdf.inputs['Roughness'])
    links.new(t_emi.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 2.4
    obj.data.materials.clear()
    obj.data.materials.append(baked_mat)

    col = bpy.context.collection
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

    add_l("Studio_Sun",  'SUN',  3.9, (1.00, 0.94, 0.84), (6.5, 7.5, 8.5),  (48, 12, 145))
    add_l("Studio_Fill", 'AREA', 120.0, (0.64, 0.80, 0.96), (-6.5, 3.5, 5.5), (58, 0, -125), size=6.0)
    add_l("Studio_Rim",  'AREA', 140.0, (1.00, 0.86, 0.66), (2.5, -6.5, 4.8), (118, 0, -15), size=4.5)
    world = bpy.data.worlds.new("MarineStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.07, 0.12, 0.16, 1.0)
        bg.inputs[1].default_value = 0.72

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cam_data = bpy.data.cameras.new("YachtCam")
    cam_data.type = 'PERSP'
    cam_data.lens = 48.0
    cam_obj = bpy.data.objects.new("YachtCam", cam_data)
    col.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False

    # 1. Hero 3/4 Starboard-Bow Preview (matching pier-spec.jpg Breakout 02 angle — full bow to stern!)
    cam_obj.location = Vector((-5.5, 5.2, 2.75))
    cam_obj.rotation_euler = (Vector((0.0, 0.05, 0.85)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 640
    scene.render.filepath = os.path.join(BLENDER_DIR, "yacht_hero_preview.png")
    render_ov = {"scene": scene}
    if win:
        render_ov["window"] = win
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 2. Aft-Quarter Close-Up (showing open teak VIP cockpit, leather lounge, ensign & radar mast!)
    cam_obj.location = Vector((3.8, -3.9, 2.55))
    cam_obj.rotation_euler = (Vector((0.0, -0.45, 0.90)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 540
    scene.render.filepath = os.path.join(BLENDER_DIR, "yacht_aft_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "yacht-immaculate.blend")
    glb_path   = os.path.join(BLENDER_DIR, "yacht-immaculate.glb")
    for stale in (blend_path + "1", blend_path + "@"):
        if os.path.exists(stale):
            try:
                os.remove(stale)
            except OSError:
                pass
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        pass
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', use_selection=False)

    # Export single-draw-call UV-textured .babylon with strict post-dedup CW winding (pos === 0)!
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uv_layer = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)

    positions, normals, uvs, indices = [], [], [], []
    vert_map = {}

    for tri in me.loop_triangles:
        r_pts, r_nrm, r_uvs = [], [], []
        for li in (tri.loops[0], tri.loops[1], tri.loops[2]):
            loop = me.loops[li]
            v = me.vertices[loop.vertex_index]
            wp = mw @ v.co
            px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
            rn = me.corner_normals[li].vector if has_cn else v.normal
            wn = nmat @ rn
            wn = wn.normalized() if wn.length > 1e-8 else Vector((0.0, 0.0, 1.0))
            nx, ny, nz = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uv_layer[li].uv.x), 4), round(float(uv_layer[li].uv.y), 4)
            r_pts.append((px, py, pz)); r_nrm.append((nx, ny, nz)); r_uvs.append((u, vv))

        v_out = []
        for k in (0, 1, 2):
            px, py, pz = r_pts[k]; nx, ny, nz = r_nrm[k]; u, vv = r_uvs[k]
            key = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vert_map.get(key)
            if idx is None:
                idx = len(positions) // 3
                vert_map[key] = idx
                positions.extend((px, py, pz)); normals.extend((nx, ny, nz)); uvs.extend((u, vv))
            v_out.append(idx)

        a, b_i, d = v_out[0]*3, v_out[1]*3, v_out[2]*3
        e1 = (positions[b_i]-positions[a], positions[b_i+1]-positions[a+1], positions[b_i+2]-positions[a+2])
        e2 = (positions[d]-positions[a],   positions[d+1]-positions[a+1],   positions[d+2]-positions[a+2])
        cx, cy, cz = e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0]
        navg = (normals[a]+normals[b_i]+normals[d], normals[a+1]+normals[b_i+1]+normals[d+1], normals[a+2]+normals[b_i+2]+normals[d+2])
        if cx*navg[0] + cy*navg[1] + cz*navg[2] > 0.0:
            v_out = [v_out[0], v_out[2], v_out[1]]
        indices.extend(v_out)
    ev.to_mesh_clear()

    def tex_slot(fname, level=1.0):
        return {
            "name": fname, "level": level, "hasAlpha": False,
            "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1,
            "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True,
        }

    babylon_data = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0],
        "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "yacht_immaculate_baked", "id": "yacht_immaculate_baked", "uniqueId": 4401,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.78, 0.77, 0.76],
            "specular": [0.92, 0.92, 0.92],
            "emissive": [1.0, 0.92, 0.80],
            "specularPower": 56,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("yacht-immaculate-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("yacht-immaculate-normal.webp", level=0.84),
            "specularTexture": tex_slot("yacht-immaculate-spec.webp",   level=1.0),
            "emissiveTexture": tex_slot("yacht-immaculate-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "yacht_immaculate_hero", "id": "yacht_immaculate_hero", "uniqueId": 4402, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": False, "receiveShadows": True, "visibility": 1,
            "materialId": "yacht_immaculate_baked", "materialUniqueId": 4401,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "yacht-immaculate.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    print(f"[YACHT IMMACULATE I -> yacht-immaculate.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_yacht_geometry(mats)
    bake_and_export_yacht(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
