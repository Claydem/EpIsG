"""Hero Showcase VIP Pier & Port (pier, 2x2 tiles) — Exact 1:1 Match to Approved pier-spec.jpg!

Key signature features directly from assets/concepts/pier-spec.jpg:
- Sculpted U/L-shaped weathered sandy-granite harbor slip with recessed central-right yacht berth
  (left mole projecting forward to -Y, recessed inner slip wall with arched iron sea-tunnel grate &
   vertical rusted iron boarding ladder, right quay bastion projecting seaward with octagonal kiosk)
- Warm weathered coastal limestone-granite ashlar blocks with deep mossy mortar & dark wet tidal waterline
- Carved 3D Masonic compass-and-square + occult sigil relief on seaward stone masonry (Breakout 03)
- Transverse weathered teak deck planks (running left-to-right parallel to archway) + perimeter border planks
- Riveted iron/bronze subterranean access hatch with central medallion, pull-ring, strap hinges & padlock
- Grand Carved Entrance Archway (Breakout 01):
  * Twin sculpted heraldic stone lions facing OUTWARD in profile (-X left, +X right)
  * Molded arch ring, stepped triangular pediment with scrolling volutes & Anchor-with-All-Seeing-Eye crest
  * Hanging tarnished-brass ship's bell under left pier + discreet modern card reader on right pier
  * Ajar wrought-iron double entrance gates with spear finials & lush botanical trailing ivy vines
  * Twin brass engraved plaques on flanking wing walls
- Brass VIP Hotel Bellhop Luggage Cart (birdcage arched frame + crimson velvet base + casters)
- Dual red-velvet rope brass stanchions flanking BOTH left and right sides of the archway approach
- Victorian cast-iron dock lamp post with discreet modern CCTV surveillance camera mounted halfway up
- Two-tiered oxidized verdigris-copper Harbor Master pavilion on right bastion with open watch windows,
  dark navy-uniformed Harbor Master officer visible inside, warm interior desk glow & brass weathervane
- Sculpted flared cast-iron mooring bollards with helical coiled hemp ropes + catenary perimeter deck rails
- Real Blender 5.3 Cycles procedural shaders + 2K baked Albedo*AO, Tangent Normal, Specular & Emissive WebP maps
- Single-draw-call merged baked Babylon.js mesh with verified 100% outward CW winding
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Blender Cycles PBR Shader Factory (Warm Sandy-Granite + Coastal Noir!)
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

    def add_noise(nodes, links, vec_out, scale, detail=8.0, rough=0.64, dist=0.0, loc=(-900, 100)):
        n = nodes.new('ShaderNodeTexNoise')
        n.location = loc
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        links.new(vec_out, n.inputs['Vector'])
        return n

    def add_ramp(nodes, links, fac_out, stops, loc=(-620, 100)):
        r = nodes.new('ShaderNodeValToRGB')
        r.location = loc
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.35, dist=0.025, loc=(-250, -250)):
        b = nodes.new('ShaderNodeBump')
        b.location = loc
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Warm Weathered Coastal Limestone-Granite (matching pier-spec.jpg warm sandy-stone + wet mossy tidal base!)
    for vname, c_dark, c_mid, c_hi, tidal, b_str in (
        ("granite_quay",   (0.14, 0.13, 0.10), (0.30, 0.27, 0.21), (0.44, 0.40, 0.32), True,  0.58),
        ("granite_carved", (0.18, 0.16, 0.13), (0.35, 0.32, 0.25), (0.50, 0.45, 0.36), False, 0.44),
        ("granite_lion",   (0.17, 0.16, 0.13), (0.34, 0.31, 0.25), (0.49, 0.45, 0.37), False, 0.36),
        ("granite_wet",    (0.04, 0.06, 0.04), (0.09, 0.12, 0.075),(0.16, 0.18, 0.12), True,  0.66),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        n_broad = add_noise(nodes, links, tc.outputs['Object'], 3.4, detail=10.0, rough=0.68, dist=0.25)
        n_fine  = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vor = nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 10.5
        links.new(tc.outputs['Object'], vor.inputs['Vector'])

        mix_f = nodes.new('ShaderNodeMix')
        mix_f.data_type = 'FLOAT'
        mix_f.inputs['Factor'].default_value = 0.32
        links.new(n_broad.outputs['Fac'], mix_f.inputs['A'])
        links.new(n_fine.outputs['Fac'], mix_f.inputs['B'])

        ramp = add_ramp(nodes, links, mix_f.outputs['Result'], [
            (0.20, c_dark), (0.52, c_mid), (0.84, c_hi)
        ])
        col_out = ramp.outputs['Color']

        if tidal:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            wiggle = nodes.new('ShaderNodeMath')
            wiggle.operation = 'MULTIPLY_ADD'
            wiggle.inputs[1].default_value = 0.14
            wiggle.inputs[2].default_value = -0.07
            links.new(n_broad.outputs['Fac'], wiggle.inputs[0])
            z_add = nodes.new('ShaderNodeMath')
            z_add.operation = 'ADD'
            links.new(sep.outputs['Z'], z_add.inputs[0])
            links.new(wiggle.outputs['Value'], z_add.inputs[1])
            tide_mr = nodes.new('ShaderNodeMapRange')
            tide_mr.clamp = True
            tide_mr.inputs['From Min'].default_value = 0.06
            tide_mr.inputs['From Max'].default_value = 0.42
            tide_mr.inputs['To Min'].default_value = 1.0
            tide_mr.inputs['To Max'].default_value = 0.0
            links.new(z_add.outputs['Value'], tide_mr.inputs['Value'])

            wet_mix = nodes.new('ShaderNodeMix')
            wet_mix.data_type = 'RGBA'
            wet_mix.inputs['B'].default_value = (0.042, 0.068, 0.044, 1.0)
            links.new(tide_mr.outputs['Result'], wet_mix.inputs['Factor'])
            links.new(col_out, wet_mix.inputs['A'])
            col_out = wet_mix.outputs['Result']

            r_mr = nodes.new('ShaderNodeMapRange')
            r_mr.clamp = True
            r_mr.inputs['From Min'].default_value = 0.0
            r_mr.inputs['From Max'].default_value = 1.0
            r_mr.inputs['To Min'].default_value = 0.86
            r_mr.inputs['To Max'].default_value = 0.28
            links.new(tide_mr.outputs['Result'], r_mr.inputs['Value'])
            links.new(r_mr.outputs['Result'], bsdf.inputs['Roughness'])
        else:
            r_ramp = add_ramp(nodes, links, mix_f.outputs['Result'], [
                (0.2, (0.90,)*3), (0.8, (0.72,)*3)
            ])
            links.new(r_ramp.outputs['Color'], bsdf.inputs['Roughness'])

        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        b_mix = nodes.new('ShaderNodeMath')
        b_mix.operation = 'MULTIPLY_ADD'
        b_mix.inputs[1].default_value = 0.72
        links.new(mix_f.outputs['Result'], b_mix.inputs[0])
        links.new(vor.outputs['Distance'], b_mix.inputs[2])
        add_bump(nodes, links, b_mix.outputs['Value'], bsdf, strength=b_str, dist=0.022)

    # 2. Weathered Coastal Teak Decking (stretched along X to match plank direction!), Varnished Teak & Pilings
    for wname, c0, c1, c2, rough_lo, rough_hi, b_str, scale_xyz in (
        ("teak_deck",      (0.11, 0.062, 0.032), (0.21, 0.125, 0.065), (0.31, 0.195, 0.105), 0.50, 0.78, 0.42, (1.8, 12.0, 6.0)),
        ("teak_varnished", (0.065,0.032, 0.016), (0.14, 0.072, 0.034), (0.23, 0.125, 0.058), 0.30, 0.52, 0.30, (6.0, 6.0, 1.8)),
        ("timber_piling",  (0.05, 0.038, 0.025), (0.11, 0.080, 0.052), (0.19, 0.135, 0.085), 0.62, 0.90, 0.56, (6.0, 6.0, 1.4)),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        n_grain = add_noise(nodes, links, mp.outputs['Vector'], 3.6, detail=10.0, rough=0.65, dist=0.85)
        ramp = add_ramp(nodes, links, n_grain.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        r_ramp = add_ramp(nodes, links, n_grain.outputs['Fac'], [(0.2, (rough_hi,)*3), (0.8, (rough_lo,)*3)])
        links.new(r_ramp.outputs['Color'], bsdf.inputs['Roughness'])
        bsdf.inputs['Metallic'].default_value = 0.0
        add_bump(nodes, links, n_grain.outputs['Fac'], bsdf, strength=b_str, dist=0.014)

    # 3. Oxidized Verdigris Copper Roof (mottled sea-green turquoise patina with dark bronze seams!)
    m, nt, nodes, links, bsdf, tc = make_base("verdigris_copper")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 5.8, detail=9.0, rough=0.68, dist=0.35)
    n2 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=5.0, rough=0.72)
    mix_v = nodes.new('ShaderNodeMix')
    mix_v.data_type = 'FLOAT'
    mix_v.inputs['Factor'].default_value = 0.35
    links.new(n1.outputs['Fac'], mix_v.inputs['A'])
    links.new(n2.outputs['Fac'], mix_v.inputs['B'])
    ramp = add_ramp(nodes, links, mix_v.outputs['Result'], [
        (0.24, (0.075, 0.155, 0.125)),
        (0.48, (0.145, 0.330, 0.275)),
        (0.74, (0.240, 0.460, 0.380)),
        (0.90, (0.280, 0.210, 0.120)),
    ])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.56
    r_ramp = add_ramp(nodes, links, mix_v.outputs['Result'], [(0.2, (0.68,)*3), (0.85, (0.34,)*3)])
    links.new(r_ramp.outputs['Color'], bsdf.inputs['Roughness'])
    add_bump(nodes, links, mix_v.outputs['Result'], bsdf, strength=0.38, dist=0.012)

    # 4. Pitted Forged Cast Iron & Subterranean Hatch Bronze-Steel
    for iname, c_base, c_rust, met, r_lo, r_hi in (
        ("iron_forged",  (0.045, 0.048, 0.055), (0.18, 0.080, 0.040), 0.78, 0.36, 0.64),
        ("hatch_bronze", (0.095, 0.075, 0.058), (0.22, 0.125, 0.062), 0.70, 0.38, 0.68),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(iname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 9.5, detail=10.0, rough=0.72, dist=0.2)
        ramp = add_ramp(nodes, links, n1.outputs['Fac'], [
            (0.28, (c_base[0]*0.7, c_base[1]*0.7, c_base[2]*0.75)),
            (0.58, c_base),
            (0.78, c_rust),
        ])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        r_ramp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.3, (r_lo,)*3), (0.78, (r_hi,)*3)])
        links.new(r_ramp.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.44, dist=0.010)

    # 5. Antique Tarnished Brass (bellhop luggage cart, plaques, bell, stanchions, padlock, weathervane)
    m, nt, nodes, links, bsdf, tc = make_base("brass_aged")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 11.0, detail=8.0, rough=0.65)
    ramp = add_ramp(nodes, links, n1.outputs['Fac'], [
        (0.24, (0.22, 0.15, 0.05)),
        (0.55, (0.50, 0.36, 0.12)),
        (0.82, (0.68, 0.51, 0.18)),
    ])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.88
    r_ramp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (0.44,)*3), (0.8, (0.20,)*3)])
    links.new(r_ramp.outputs['Color'], bsdf.inputs['Roughness'])
    add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.20, dist=0.008)

    # 6. Botanical Coastal Ivy
    m, nt, nodes, links, bsdf, tc = make_base("ivy_leaf")
    n1 = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=8.0, rough=0.65)
    ramp = add_ramp(nodes, links, n1.outputs['Fac'], [
        (0.24, (0.045, 0.100, 0.032)),
        (0.54, (0.095, 0.185, 0.055)),
        (0.82, (0.165, 0.275, 0.082)),
    ])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.54
    add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.30, dist=0.010)

    # 7. Supporting Tactical / Storytelling Materials
    for rname, c0, c1, rough, met in (
        ("hemp_rope",     (0.18, 0.13, 0.08),   (0.36, 0.28, 0.18),   0.90, 0.0),
        ("velvet_red",    (0.18, 0.020, 0.026), (0.40, 0.048, 0.056), 0.78, 0.0),
        ("tunnel_void",   (0.010,0.014, 0.018), (0.022,0.028, 0.032), 0.96, 0.0),
        ("carved_recess", (0.048,0.044, 0.036), (0.085,0.078, 0.062), 0.92, 0.0),
        ("eye_sclera",    (0.28, 0.26,  0.21),  (0.42, 0.39,  0.31),  0.65, 0.0),
        ("kiosk_interior",(0.035,0.028, 0.022), (0.068,0.052, 0.038), 0.88, 0.0),
        ("navy_uniform",  (0.030,0.055, 0.115), (0.055,0.095, 0.185), 0.72, 0.0),
        ("skin_warm",     (0.32, 0.20, 0.14),   (0.46, 0.30, 0.22),   0.65, 0.0),
        ("cctv_white",    (0.44, 0.45, 0.46),   (0.62, 0.63, 0.64),   0.38, 0.15),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(rname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=7.0, rough=0.72)
        ramp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, c0), (0.78, c1)])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.32, dist=0.008)

    # 8. Warm Glowing Lantern & Subtle Interior Desk Lamp
    for ename, base_c, em_c, em_s in (
        ("window_warm",  (0.62, 0.40, 0.16), (0.85, 0.54, 0.20), 1.8),
        ("lantern_glow", (0.95, 0.74, 0.30), (1.00, 0.78, 0.34), 3.6),
        ("keypad_led",   (0.15, 0.52, 0.78), (0.18, 0.68, 0.96), 2.4),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(ename)
        bsdf.inputs['Base Color'].default_value = (*base_c, 1.0)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.18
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, segs=1, smooth=False):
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=16, rot=(0, 0, 0), cap=True, smooth=True, bevel_caps=0.0):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if bevel_caps > 0.0 and cap:
            cap_edges = [e for e in b2.edges if any(len(f.verts) > 4 for f in e.link_faces)]
            if cap_edges:
                bmesh.ops.bevel(b2, geom=cap_edges, offset=min(bevel_caps, r1*0.3, r2*0.3, h*0.25), segments=1, affect='EDGES', clamp_overlap=True)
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

    def lathe(self, mk, cx, cy, z0, profile, segs=16, phase=0.0, smooth=True, cap_bottom=True, cap_top=True):
        b2 = bmesh.new()
        rings = []
        for r, dz in profile:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs + phase
                ring.append(b2.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z0 + dz)))
            rings.append(ring)
        for j in range(len(rings) - 1):
            for i in range(segs):
                ni = (i + 1) % segs
                b2.faces.new((rings[j][i], rings[j][ni], rings[j+1][ni], rings[j+1][i]))
        if cap_bottom and profile[0][0] > 1e-4:
            b2.faces.new(tuple(reversed(rings[0])))
        if cap_top and profile[-1][0] > 1e-4:
            b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def tube(self, mk, pts, radius=0.025, segs=8, smooth=True, closed=False):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
        # Parallel-transport framing eliminates gimbal-flip pinches on vertical rings (iris, anchor ring, scrolls!)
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

    def catenary(self, mk, p0, p1, sag=0.12, radius=0.018, segs=10, radial=8):
        p0, p1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(segs + 1):
            t = i / segs
            p = p0.lerp(p1, t)
            p.z -= 4.0 * sag * t * (1.0 - t)
            pts.append(p)
        self.tube(mk, pts, radius=radius, segs=radial, smooth=True)

    def ivy_leaf(self, cx, cy, cz, scale=0.068, rot=(0, 0, 0)):
        b2 = bmesh.new()
        s = scale
        pts_top = [
            (0.0, -s * 0.45, 0.008),
            (-s * 0.58, -s * 0.05, 0.012),
            (-s * 0.36,  s * 0.45, 0.004),
            (0.0,  s * 0.92, -0.012),
            ( s * 0.36,  s * 0.45, 0.004),
            ( s * 0.58, -s * 0.05, 0.012),
        ]
        vt = [b2.verts.new(p) for p in pts_top]
        vb = [b2.verts.new((p[0], p[1], p[2] - 0.010)) for p in pts_top]
        b2.faces.new(vt)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)):
            ni = (i + 1) % len(vt)
            b2.faces.new((vt[i], vb[i], vb[ni], vt[ni]))
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, "ivy_leaf", smooth=True)

    def ivy_vine(self, pts, leaves_per_seg=8, leaf_scale=0.065, seed=42):
        rng = random.Random(seed)
        self.tube("timber_piling", pts, radius=lambda t: 0.017 * (1.0 - 0.45 * t), segs=5, smooth=True)
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            for k in range(leaves_per_seg):
                t = (k + rng.uniform(0.1, 0.9)) / leaves_per_seg
                p = a.lerp(b, t)
                off = Vector((rng.uniform(-0.075, 0.075), rng.uniform(-0.075, 0.075), rng.uniform(-0.05, 0.05)))
                sc = leaf_scale * rng.uniform(0.72, 1.35)
                rot = (rng.uniform(-0.75, 0.85), rng.uniform(-0.65, 0.65), rng.uniform(0, 2 * math.pi))
                self.ivy_leaf(*(p + off), scale=sc, rot=rot)

    def tri_prism(self, mk, p0, p1, p2, depth, y_center):
        """Clean triangular prism centered at y_center along Y for crisp classical pediments."""
        b2 = bmesh.new()
        hy = depth * 0.5
        vf = [b2.verts.new((p[0], y_center - hy, p[1])) for p in (p0, p1, p2)]
        vb = [b2.verts.new((p[0], y_center + hy, p[1])) for p in (p0, p1, p2)]
        b2.faces.new(vf)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(3):
            ni = (i + 1) % 3
            b2.faces.new((vf[i], vb[i], vb[ni], vf[ni]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def stone_lion(self, cx, cy, z0, yaw=0.0):
        """Heraldic seated stone lion facing local +Y, rotated by yaw (for profile outward lions!)."""
        rmat = Euler((0, 0, yaw), 'XYZ').to_matrix()
        def tp(lx, ly, lz):
            v = rmat @ Vector((lx, ly, lz))
            return (cx + v.x, cy + v.y, z0 + v.z)
        def add_part(mk, lx, ly, lz, rad, sx, sy, sz, rx=0, ry=0, rz=0):
            p = tp(lx, ly, lz)
            self.sphere(mk, p[0], p[1], p[2], rad, sx=sx, sy=sy, sz=sz, segs=14, rings=10, rot=(rx, ry, rz + yaw), smooth=True)

        # Stepped stone plinth aligned with lion profile
        self.box("granite_carved", cx, cy, z0 + 0.04, 0.34, 0.44, 0.08, rot=(0, 0, yaw), bevel=0.012)
        self.box("granite_lion",   cx, cy, z0 + 0.095, 0.29, 0.38, 0.045, rot=(0, 0, yaw), bevel=0.008)

        # Seated muscular haunches & hips (rear -Y)
        add_part("granite_lion",  0.00, -0.09, 0.22, 0.112, 0.92, 1.18, 0.96, rx=-0.20)
        add_part("granite_lion", -0.062,-0.10, 0.19, 0.072, 0.72, 1.08, 0.84)
        add_part("granite_lion",  0.062,-0.10, 0.19, 0.072, 0.72, 1.08, 0.84)

        # Proud arched chest & torso rising forward (+Y)
        add_part("granite_lion",  0.00,  0.02, 0.32, 0.112, 0.88, 1.08, 1.24, rx=0.28)
        add_part("granite_lion",  0.00,  0.06, 0.40, 0.088, 0.85, 0.92, 0.96)

        # Flowing sculpted mane collar swept behind regal lion brow
        for k in range(10):
            ang = 2.0 * math.pi * k / 10.0
            mx = math.cos(ang) * 0.068
            my = 0.045 + math.sin(ang) * 0.042
            mz = 0.445 + (0.018 if math.sin(ang) < 0 else -0.015)
            add_part("granite_carved", mx, my, mz, 0.042, 0.84, 1.06, 1.32, rx=0.25, rz=ang)
        add_part("granite_carved", 0.00, 0.038, 0.485, 0.088, 0.96, 0.98, 1.04)

        # Regal sculpted lion head, muzzle & ears
        add_part("granite_lion",  0.00, 0.125, 0.495, 0.068, 0.86, 1.12, 0.94)
        add_part("granite_lion",  0.00, 0.192, 0.478, 0.040, 0.86, 1.12, 0.76)
        add_part("granite_lion",  0.00, 0.205, 0.450, 0.028, 0.78, 0.80, 0.60)
        add_part("granite_lion", -0.048, 0.098, 0.566, 0.024, 0.86, 0.62, 1.02)
        add_part("granite_lion",  0.048, 0.098, 0.566, 0.024, 0.86, 0.62, 1.02)

        # Muscular planted forelegs & sculpted paws
        for sgn in (-1.0, 1.0):
            leg_pts = [tp(sgn*0.064, 0.06, 0.34), tp(sgn*0.062, 0.105, 0.23), tp(sgn*0.060, 0.135, 0.14)]
            self.tube("granite_lion", leg_pts, radius=lambda t: 0.039 * (1.0 - 0.18*t), segs=10, smooth=True)
            add_part("granite_lion", sgn*0.060, 0.158, 0.136, 0.038, 0.92, 1.38, 0.52)
            add_part("granite_lion", sgn*0.072, -0.04, 0.136, 0.036, 0.84, 1.28, 0.50)

        # Sweeping sculpted S-tail curving up back
        tail_pts = [tp(0.0, -0.17, 0.18), tp(0.075, -0.18, 0.21), tp(0.11, -0.11, 0.24),
                    tp(0.10, -0.02, 0.30), tp(0.08, -0.01, 0.36)]
        self.tube("granite_carved", tail_pts, radius=lambda t: 0.017 + 0.007 * (t ** 3), segs=8, smooth=True)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Concept Architecture (U/L-Shaped Harbor Slip!)
# ---------------------------------------------------------------------------
def build_pier_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1899)

    # =========================================================================
    # A. U/L-SHAPED HARBOR SLIP STONE QUAY (2x2 footprint: X,Y in [-1.96, +1.96])
    # Exact layout from pier-spec.jpg:
    #   - Main Rear Promenade:     X in [-1.96, +1.96], Y in [-0.56, +1.96]
    #   - Left Forward Quay Mole:  X in [-1.96, -0.42], Y in [-1.96, -0.56]  (juts seaward!)
    #   - Open Recessed Boat Slip: X in [-0.42, +0.96], Y in [-1.96, -0.56]  (OPEN WATER FOR YACHT!)
    #   - Right Kiosk Bastion:     X in [+0.96, +1.96], Y in [-1.52, -0.56]  (juts seaward under Kiosk!)
    # =========================================================================
    # Wet stepped algae-darkened stone footings under all 3 stone wings
    hb.box("granite_wet",  0.00,  0.70, 0.08, 3.94, 2.54, 0.16, bevel=0.016)  # rear main promenade
    hb.box("granite_wet", -1.19, -1.24, 0.08, 1.56, 1.44, 0.16, bevel=0.016)  # left forward mole
    hb.box("granite_wet",  1.46, -1.04, 0.08, 1.02, 1.00, 0.16, bevel=0.016)  # right kiosk bastion

    # Main solid weathered stone quay cores (recessed behind the arched tunnel wall on the inner slip!)
    hb.box("granite_quay",  0.00,  0.78, 0.42, 3.84, 2.28, 0.54, bevel=0.010)  # main promenade core
    hb.box("granite_quay", -1.19, -1.16, 0.42, 1.46, 1.52, 0.54, bevel=0.010)  # left forward mole core
    hb.box("granite_quay",  1.46, -0.96, 0.42, 0.92, 1.08, 0.54, bevel=0.010)  # right kiosk bastion core
    # Stone bridge lintel above the recessed arched water-tunnel grate (X in [-0.42, +0.96], Y = -0.56)
    hb.box("granite_quay",  0.27, -0.46, 0.65, 1.42, 0.28, 0.14, bevel=0.010)

    # Recessed Deep Sea-Tunnel Water Grate in the Inner Slip Wall (X in [-0.28, +0.76], Y = -0.56)!
    tx = 0.24  # center of arched water tunnel inside the boat slip!
    hb.box("tunnel_void", tx, -0.34, 0.34, 1.04, 0.36, 0.56, bevel=0.0)
    hb.box("granite_wet", tx, -0.50, 0.09, 1.08, 0.38, 0.09, bevel=0.01)
    # Rusted forged-iron arched portcullis grate recessed at Y = -0.54
    for gx in (-0.42, -0.315, -0.21, -0.105, 0.0, 0.105, 0.21, 0.315, 0.42):
        top_z = 0.20 + math.sqrt(max(0.02, 0.50**2 - gx**2)) * 0.72
        h_bar = max(0.16, top_z - 0.08)
        hb.cyl("iron_forged", tx + gx, -0.54, 0.08 + h_bar * 0.5, 0.018, 0.018, h_bar, segs=10)
    for gz in (0.20, 0.38):
        hb.box("iron_forged", tx, -0.54, gz, 0.96, 0.028, 0.026, bevel=0.004)
    arch_grate = [(tx + math.cos(math.pi * i / 14) * 0.48, -0.54, 0.22 + math.sin(math.pi * i / 14) * 0.36) for i in range(15)]
    hb.tube("iron_forged", arch_grate, radius=0.020, segs=8)
    # 13 Beveled radiating stone arch voussoirs + projecting keystone framing the sea-tunnel grate
    for k in range(13):
        a = math.pi * (k + 0.5) / 13.0
        is_key = (k == 6)
        vx = tx + math.cos(a) * 0.53
        vz = 0.22 + math.sin(a) * 0.40
        hb.box("granite_carved" if (k % 2 == 0 or is_key) else "granite_quay",
               vx, -0.59 - (0.025 if is_key else 0.0), vz,
               0.13 if is_key else 0.105, 0.16 if is_key else 0.12, 0.16 if is_key else 0.12,
               rot=(0, a - math.pi / 2, 0), bevel=0.012)

    # Vertical Rusted Forged-Iron Yacht Boarding Ladder on the Right Inner Slip Wall (X = +0.96, Y = -0.88)!
    for ly_l in (-0.74, -1.04):
        hb.cyl("iron_forged", 0.94, ly_l, 0.42, 0.016, 0.016, 0.78, segs=8)
        # Curved handrail tops hooking onto right bastion coping
        hb.tube("iron_forged", [(0.94, ly_l, 0.78), (0.97, ly_l, 0.87), (1.06, ly_l, 0.87), (1.08, ly_l, 0.77)], radius=0.014, segs=6)
    for lz in (0.18, 0.31, 0.44, 0.57, 0.70):
        hb.cyl("iron_forged", 0.94, -0.89, lz, 0.012, 0.012, 0.30, segs=8, rot=(math.pi / 2, 0, 0))

    # Small recessed weathered stone/brass harbor sign plaque on left inner slip wall (X = -0.41, Y = -1.10, just like pier-spec.jpg!)
    hb.box("granite_carved", -0.41, -1.08, 0.46, 0.05, 0.40, 0.26, bevel=0.008)
    hb.box("granite_lion",   -0.39, -1.08, 0.46, 0.03, 0.32, 0.19, bevel=0.004)

    # Staggered Individually Beveled Ashlar Masonry Courses around ALL Outer & Inner Quay Walls!
    def ashlar_wall(x0, y0, x1, y1, axis, normal_sign, rows=3):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        row_h = 0.175
        for r in range(rows):
            z = 0.16 + (r + 0.5) * row_h
            n = max(2, int(round(length / 0.36)))
            bl = length / n
            off = (bl * 0.38) if (r % 2 == 1) else 0.0
            for i in range(n):
                t0 = max(0.0, (i * bl - off) / length)
                t1 = min(1.0, ((i + 1) * bl - off) / length)
                if t1 - t0 < 0.08:
                    continue
                seg_l = (t1 - t0) * length
                tm = 0.5 * (t0 + t1)
                bump_out = rng.uniform(-0.009, 0.013)
                mk = "granite_carved" if (i + r) % 3 == 0 else "granite_quay"
                if axis == 'X':
                    hb.box(mk, x0 + tm * (x1 - x0), y0 + normal_sign * bump_out, z, seg_l - 0.018, 0.082, row_h - 0.018, bevel=0.014)
                else:
                    hb.box(mk, x0 + normal_sign * bump_out, y0 + tm * (y1 - y0), z, 0.082, seg_l - 0.018, row_h - 0.018, bevel=0.014)

    ashlar_wall(-1.90, -1.90, -0.46, -1.90, 'X', -1.0)  # Left mole seaward face
    ashlar_wall(-0.44, -1.86, -0.44, -0.60, 'Y', +1.0)  # Left mole inner slip face
    ashlar_wall( 0.98, -1.46,  0.98, -0.60, 'Y', -1.0)  # Right bastion inner slip face
    ashlar_wall( 1.00, -1.48,  1.90, -1.48, 'X', -1.0)  # Right bastion seaward face
    ashlar_wall(-1.92, -1.86, -1.92,  1.88, 'Y', -1.0)  # Outer left wall
    ashlar_wall( 1.92, -1.44,  1.92,  1.88, 'Y', +1.0)  # Outer right wall
    ashlar_wall(-1.88,  1.92,  1.88,  1.92, 'X', +1.0)  # Rear landward wall

    # Interlocking Heavy Corner Quoins at all 6 protruding masonry corners!
    for cx_q, cy_q, sx, sy in (
        (-1.90, -1.88, -1, -1), (-0.46, -1.88, +1, -1),
        ( 1.00, -1.46, -1, -1), ( 1.90, -1.46, +1, -1),
        (-1.90,  1.90, -1, +1), ( 1.90,  1.90, +1, +1),
    ):
        for r in range(3):
            z = 0.25 + r * 0.175
            qx = 0.26 if r % 2 == 0 else 0.19
            qy = 0.19 if r % 2 == 0 else 0.26
            hb.box("granite_carved", cx_q - sx * qx * 0.34, cy_q - sy * qy * 0.34, z, qx, qy, 0.16, bevel=0.014)

    # Heavy Chamfered Perimeter Granite Coping Slabs following the EXACT U/L-shaped perimeter!
    def coping_run(x0, y0, x1, y1, axis):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(2, int(round(length / 0.38)))
        sl = length / n
        for i in range(n):
            t = (i + 0.5) / n
            if axis == 'X':
                hb.box("granite_carved", x0 + t * (x1 - x0), y0, 0.74, sl - 0.015, 0.26, 0.095, bevel=0.016)
            else:
                hb.box("granite_carved", x0, y0 + t * (y1 - y0), 0.74, 0.26, sl - 0.015, 0.095, bevel=0.016)

    coping_run(-1.96, -1.84, -0.40, -1.84, 'X')  # Left mole seaward coping
    coping_run(-0.52, -1.72, -0.52, -0.48, 'Y')  # Left mole inner slip coping
    coping_run(-0.42, -0.56,  1.06, -0.56, 'X')  # Recessed inner berth coping above tunnel grate
    coping_run( 1.06, -1.42,  1.06, -0.56, 'Y')  # Right bastion inner slip coping
    coping_run( 0.96, -1.42,  1.96, -1.42, 'X')  # Right bastion seaward coping
    coping_run(-1.84, -1.72, -1.84,  1.84, 'Y')  # Outer left coping
    coping_run( 1.84, -1.32,  1.84,  1.84, 'Y')  # Outer right coping
    coping_run(-1.96,  1.84,  1.96,  1.84, 'X')  # Rear landward coping

    # Breakout 03: Deeply Chiseled 3D Masonic Compass-and-Square + Adjacent Occult Glyph on Left Seaward Corner!
    mx, my, mz = -1.24, -1.945, 0.45
    hb.box("granite_carved", mx, my, mz, 0.46, 0.060, 0.30, bevel=0.012)
    hb.box("carved_recess",  mx, my - 0.024, mz, 0.38, 0.020, 0.23, bevel=0.004)
    # Left side of stone block: large bold Compass & Square + tiny raised center eye
    cx_m = mx - 0.065
    hb.box("granite_lion", cx_m - 0.046, my - 0.034, mz + 0.024, 0.145, 0.022, 0.020, rot=(0,  1.02, 0), bevel=0.003)
    hb.box("granite_lion", cx_m + 0.046, my - 0.034, mz + 0.024, 0.145, 0.022, 0.020, rot=(0, -1.02, 0), bevel=0.003)
    hb.box("granite_lion", cx_m - 0.048, my - 0.034, mz - 0.032, 0.130, 0.022, 0.020, rot=(0, -0.78, 0), bevel=0.003)
    hb.box("granite_lion", cx_m + 0.048, my - 0.034, mz - 0.032, 0.130, 0.022, 0.020, rot=(0,  0.78, 0), bevel=0.003)
    hb.sphere("granite_lion", cx_m, my - 0.036, mz + 0.075, 0.020, sy=0.6)  # compass hinge ring
    hb.sphere("brass_aged",   cx_m, my - 0.036, mz + 0.002, 0.017, sx=1.25, sy=0.5, sz=0.75)
    # Right side of stone block: matching small occult trident/sigil glyph from Breakout 03!
    gx_m = mx + 0.105
    hb.box("granite_lion", gx_m, my - 0.034, mz - 0.005, 0.016, 0.018, 0.115, bevel=0.002)
    hb.box("granite_lion", gx_m, my - 0.034, mz + 0.012, 0.072, 0.018, 0.015, bevel=0.002)
    hb.tube("granite_lion", [(gx_m - 0.038, my - 0.034, mz + 0.046), (gx_m, my - 0.034, mz + 0.018), (gx_m + 0.038, my - 0.034, mz + 0.046)], radius=0.008, segs=6)
    hb.tube("granite_lion", [(gx_m - 0.034, my - 0.034, mz - 0.048), (gx_m, my - 0.034, mz - 0.020), (gx_m + 0.034, my - 0.034, mz - 0.048)], radius=0.008, segs=6)

    # =========================================================================
    # B. TRANSVERSE WEATHERED TEAK PLANK DECKING (running Left-to-Right!) & SUBTERRANEAN HATCH
    # =========================================================================
    # Dark caulked tar underlay across all 3 deck zones
    hb.box("iron_forged",  0.00,  0.65, 0.725, 3.44, 2.16, 0.03, bevel=0.0)
    hb.box("iron_forged", -1.18, -1.08, 0.725, 1.12, 1.32, 0.03, bevel=0.0)
    hb.box("iron_forged",  1.45, -0.88, 0.725, 0.62, 0.90, 0.03, bevel=0.0)

    def lay_planks_x(x_min, x_max, y_min, y_max, pitch=0.145):
        ny = max(2, int(round((y_max - y_min) / pitch)))
        pw = (y_max - y_min) / ny
        span_x = x_max - x_min
        for iy in range(ny):
            py = y_min + (iy + 0.5) * pw
            # Staggered plank butt joint along X
            split_x = x_min + span_x * rng.uniform(0.32, 0.68) if span_x > 1.3 else None
            runs = ((x_min, split_x - 0.010), (split_x + 0.010, x_max)) if split_x else ((x_min, x_max),)
            for xa, xb in runs:
                plen = xb - xa
                if plen < 0.14:
                    continue
                dz = rng.uniform(-0.003, 0.004)
                hb.box("teak_deck", 0.5 * (xa + xb), py, 0.754 + dz, plen, pw - 0.011, 0.034, bevel=0.005)
                hb.cyl("iron_forged", xa + 0.04, py, 0.772 + dz, 0.007, 0.007, 0.004, segs=6)
                hb.cyl("iron_forged", xb - 0.04, py, 0.772 + dz, 0.007, 0.007, 0.004, segs=6)

    lay_planks_x(-1.70,  1.70, -0.43,  1.70, pitch=0.145)  # Rear main deck
    lay_planks_x(-1.70, -0.65, -1.70, -0.43, pitch=0.145)  # Left forward mole deck
    lay_planks_x( 1.19,  1.70, -1.28, -0.43, pitch=0.145)  # Right kiosk bastion deck

    # Breakout 03: Heavy Riveted Iron/Bronze Subterranean Access Hatch on Left-Forward Mole Deck (X=-1.18, Y=-0.98)!
    hx, hy, hz = -1.16, -0.98, 0.778
    hb.box("iron_forged",  hx, hy, hz,         0.68, 0.68, 0.030, bevel=0.008)
    hb.box("hatch_bronze", hx, hy, hz + 0.017, 0.58, 0.58, 0.022, bevel=0.006)
    hb.box("iron_forged",  hx, hy, hz + 0.030, 0.56, 0.038, 0.014, bevel=0.003)
    hb.box("iron_forged",  hx, hy, hz + 0.030, 0.038, 0.56, 0.014, bevel=0.003)
    for rx in (-0.23, -0.08, 0.08, 0.23):
        for ry in (-0.23, 0.23):
            hb.sphere("iron_forged", hx + rx, hy + ry, hz + 0.031, 0.013, sz=0.65, segs=8, rings=6)
    for ry in (-0.08, 0.08):
        for rx in (-0.23, 0.23):
            hb.sphere("iron_forged", hx + rx, hy + ry, hz + 0.031, 0.013, sz=0.65, segs=8, rings=6)
    # Hinges on -X edge + ornate circular center medallion + pull ring + front-right steel padlock clasp (Breakout 03!)
    for oy in (-0.17, 0.17):
        hb.cyl("iron_forged", hx - 0.31, hy + oy, hz + 0.031, 0.019, 0.019, 0.085, segs=10, rot=(math.pi / 2, 0, 0))
        hb.box("iron_forged", hx - 0.22, hy + oy, hz + 0.033, 0.16, 0.052, 0.011, bevel=0.003)
    # Embossed circular occult medallion with recessed Eye-on-Compass motif + iron pull ring (Breakout 03!)
    hb.cyl("brass_aged",   hx, hy, hz + 0.033, 0.132, 0.128, 0.012, segs=20, bevel_caps=0.003)
    hb.cyl("hatch_bronze", hx, hy, hz + 0.040, 0.098, 0.098, 0.006, segs=18)
    # Tiny embossed almond Eye right in the center of the hatch medallion
    hb.tube("brass_aged", [(hx - 0.068 + i*0.017, hy + math.sin(math.pi*i/8)*0.032, hz + 0.045) for i in range(9)], radius=0.006, segs=6)
    hb.tube("brass_aged", [(hx - 0.068 + i*0.017, hy - math.sin(math.pi*i/8)*0.032, hz + 0.045) for i in range(9)], radius=0.006, segs=6)
    hb.sphere("iron_forged", hx, hy, hz + 0.045, 0.016, sz=0.45, segs=8, rings=6)
    ring_pts = [(hx + math.cos(2*math.pi*i/16)*0.096, hy + math.sin(2*math.pi*i/16)*0.096, hz + 0.046) for i in range(16)]
    hb.tube("iron_forged", ring_pts, radius=0.011, segs=8, closed=True)
    hb.box("iron_forged", hx + 0.32, hy - 0.12, hz + 0.032, 0.10, 0.062, 0.020, bevel=0.004)
    hb.box("brass_aged",  hx + 0.38, hy - 0.12, hz + 0.025, 0.090, 0.082, 0.040, bevel=0.008)

    # =========================================================================
    # C. GRAND CARVED ENTRANCE ARCHWAY (Breakout 01 — Centered on Left-Center X = -0.44, Y = +1.42!)
    # Notice in pier-spec.jpg the Grand Archway sits slightly left-of-center, leaving open quay on the right
    # for the Brass VIP Bellhop Luggage Cart, Victorian Lamp+CCTV, and Right Kiosk!
    # =========================================================================
    ax, ay = -0.34, 1.44
    # Flanking stepped wing walls + outer square piers + brass plaques + OUTWARD-FACING STONE LIONS!
    for sgn in (-1.0, 1.0):
        # Stepped wing wall
        hb.box("granite_quay",   ax + sgn * 1.16, ay, 1.15, 0.68, 0.36, 0.80, bevel=0.014)
        hb.box("granite_carved", ax + sgn * 1.16, ay, 1.58, 0.76, 0.42, 0.085, bevel=0.015)
        # Outer square corner end pier
        hb.box("granite_quay",   ax + sgn * 1.48, ay, 1.24, 0.28, 0.42, 0.96, bevel=0.014)
        hb.box("granite_carved", ax + sgn * 1.48, ay, 1.75, 0.34, 0.48, 0.075, bevel=0.014)
        hb.box("granite_carved", ax + sgn * 1.48, ay, 1.82, 0.24, 0.36, 0.065, bevel=0.012)
        # Brass plaque ("PRIVILEGE / DISCRETION / IMMUNITY" & "PRIVATE MARINA") with engraved relief lines!
        hb.box("granite_carved", ax + sgn * 1.12, ay - 0.19, 1.24, 0.38, 0.045, 0.28, bevel=0.008)
        hb.box("brass_aged",     ax + sgn * 1.12, ay - 0.21, 1.24, 0.31, 0.028, 0.21, bevel=0.005)
        for rz_t, rw_t in ((0.048, 0.20), (0.00, 0.23), (-0.048, 0.17)):
            hb.box("carved_recess", ax + sgn * 1.12, ay - 0.226, 1.24 + rz_t, rw_t, 0.008, 0.016, bevel=0.002)
        for bx_p in (-0.125, 0.125):
            for bz_p in (-0.08, 0.08):
                hb.sphere("iron_forged", ax + sgn * 1.12 + bx_p, ay - 0.228, 1.24 + bz_p, 0.009, segs=6, rings=4)

        # Grand Archway Main Fluted Piers
        px = ax + sgn * 0.72
        hb.box("granite_carved", px, ay, 0.87, 0.46, 0.50, 0.22, bevel=0.015)
        hb.box("granite_quay",   px, ay, 1.58, 0.38, 0.42, 1.24, bevel=0.014)
        hb.box("granite_carved", px - 0.12, ay - 0.21, 1.58, 0.065, 0.045, 1.12, bevel=0.008)
        hb.box("granite_carved", px + 0.12, ay - 0.21, 1.58, 0.065, 0.045, 1.12, bevel=0.008)
        hb.box("granite_carved", px, ay, 2.24, 0.44, 0.48, 0.075, bevel=0.012)
        hb.box("granite_carved", px, ay, 2.33, 0.49, 0.54, 0.095, bevel=0.014)

        # TWIN HERALDIC STONE LIONS FACING OUTWARD IN PROFILE (left -> -X, right -> +X, matching Breakout 01!)
        # local +Y rotated by +pi/2 faces -X; rotated by -pi/2 faces +X!
        outward_yaw = (math.pi * 0.52) if sgn < 0 else (-math.pi * 0.52)
        hb.stone_lion(ax + sgn * 1.14, ay - 0.01, 1.62, yaw=outward_yaw)

    # Hanging Tarnished-Brass Ship's Bell on Left Arch Pier (Breakout 01 / hero shot!)
    hb.box("iron_forged", ax - 0.72, ay - 0.26, 1.50, 0.04, 0.14, 0.04, bevel=0.004)
    hb.lathe("brass_aged", ax - 0.72, ay - 0.30, 1.32, [
        (0.082, 0.00), (0.064, 0.04), (0.048, 0.11), (0.036, 0.15), (0.018, 0.17)
    ], segs=12, smooth=True)
    hb.sphere("brass_aged", ax - 0.72, ay - 0.30, 1.31, 0.018, segs=8, rings=6)

    # Modern Security Card / Biometric Access Reader on Right Arch Pier (exact satire detail from pier-spec.jpg!)
    hb.box("iron_forged", ax + 0.72, ay - 0.23, 1.32, 0.11, 0.055, 0.18, bevel=0.006)
    hb.box("keypad_led",  ax + 0.72, ay - 0.258, 1.36, 0.065, 0.014, 0.045, bevel=0.002)
    hb.box("brass_aged",  ax + 0.72, ay - 0.258, 1.29, 0.065, 0.014, 0.065, bevel=0.002)

    # True Semicircular Molded Arch Ring + 15 Beveled Voussoirs + Pediment with Carved Anchor-and-All-Seeing-Eye!
    for k in range(15):
        a = math.pi * (k + 0.5) / 15.0
        is_key = (k == 7)
        vx = ax + math.cos(a) * 0.60
        vz = 1.72 + math.sin(a) * 0.52
        hb.box("granite_carved" if (k % 2 == 0 or is_key) else "granite_quay",
               vx, ay - (0.032 if is_key else 0.0), vz,
               0.16 if is_key else 0.13, 0.48 if is_key else 0.42, 0.20 if is_key else 0.16,
               rot=(0, a - math.pi / 2, 0), bevel=0.013)
    hb.box("granite_quay", ax - 0.49, ay, 2.18, 0.28, 0.36, 0.28, bevel=0.010)
    hb.box("granite_quay", ax + 0.49, ay, 2.18, 0.28, 0.36, 0.28, bevel=0.010)

    # Curved Carved Stone Arch Ribbon Banner ("IMMACULATE RESORT · PIER I") framing the arch ring!
    banner_pts = [(ax + math.cos(math.pi * (0.14 + 0.72 * i / 14.0)) * 0.69, ay - 0.225, 1.72 + math.sin(math.pi * (0.14 + 0.72 * i / 14.0)) * 0.60) for i in range(15)]
    hb.tube("granite_carved", banner_pts, radius=0.036, segs=8)
    for k_b in range(1, 14):
        p_b = banner_pts[k_b]
        hb.sphere("carved_recess", p_b[0], p_b[1] - 0.032, p_b[2], 0.012, sx=1.3, sy=0.5, sz=0.9, segs=6, rings=4)

    # True Classical Triangular Pediment with Deep Recessed Tympanum & HERO CARVED ALL-SEEING EYE ON ANCHOR!
    hb.box("granite_carved", ax, ay, 2.42, 1.92, 0.52, 0.13, bevel=0.015)
    # Clean solid triangular pediment tympanum (recessed slightly so the Eye-on-Anchor pops in high relief!)
    hb.tri_prism("carved_recess", (ax - 0.86, 2.47), (ax + 0.86, 2.47), (ax, 3.06), depth=0.34, y_center=ay + 0.02)
    hb.tri_prism("granite_quay",  (ax - 0.90, 2.46), (ax + 0.90, 2.46), (ax, 3.09), depth=0.32, y_center=ay + 0.06)
    # Bold raking classical molded pediment cornice beams + apex keystone cap
    hb.box("granite_carved", ax - 0.50, ay, 2.79, 1.16, 0.54, 0.125, rot=(0, -0.56, 0), bevel=0.016)
    hb.box("granite_carved", ax + 0.50, ay, 2.79, 1.16, 0.54, 0.125, rot=(0,  0.56, 0), bevel=0.016)
    hb.box("granite_carved", ax,        ay, 3.11, 0.25, 0.56, 0.12, bevel=0.015)

    # === HERO CENTERPIECE: SCULPTED ALL-SEEING EYE ON ANCHOR + BAROQUE ACANTHUS SCROLLS (Breakout 01!) ===
    ey_f = ay - 0.165  # front face of pediment tympanum recess
    ez_c = 2.74        # center height of the Eye-on-Anchor emblem

    # 1. Carved Stone Circular Rope/Laurel Medallion Halo behind the Anchor & Eye (R = 0.24!)
    halo_pts = [(ax + math.cos(2*math.pi*i/24)*0.23, ey_f - 0.01, ez_c + math.sin(2*math.pi*i/24)*0.21) for i in range(24)]
    hb.tube("granite_carved", halo_pts, radius=0.026, segs=8, closed=True)
    # Deep shadowed recess disk inside medallion so the carved Eye & Anchor gleam in dramatic relief!
    hb.cyl("carved_recess", ax, ey_f + 0.005, ez_c, 0.21, 0.21, 0.025, segs=20, rot=(math.pi / 2, 0, 0), smooth=True)

    # 2. Heavy Carved Stone & Antique-Brass MARITIME ANCHOR passing vertically through the All-Seeing Eye!
    # Top anchor ring rising into pediment apex
    ring_a = [(ax + math.cos(2*math.pi*i/14)*0.048, ey_f - 0.032, ez_c + 0.165 + math.sin(2*math.pi*i/14)*0.048) for i in range(14)]
    hb.tube("granite_lion", ring_a, radius=0.014, segs=8, closed=True)
    # Vertical anchor shank + crossbar stock
    hb.cyl("granite_lion", ax, ey_f - 0.028, ez_c - 0.01, 0.024, 0.020, 0.31, segs=12)
    hb.box("granite_lion", ax, ey_f - 0.030, ez_c + 0.105, 0.19, 0.032, 0.028, bevel=0.006)
    hb.sphere("granite_lion", ax - 0.098, ey_f - 0.030, ez_c + 0.105, 0.022, segs=8, rings=6)
    hb.sphere("granite_lion", ax + 0.098, ey_f - 0.030, ez_c + 0.105, 0.022, segs=8, rings=6)
    # Sweeping thick curved lower anchor arms & pointed spade flukes cradling the Eye from below!
    fluke_curve = [
        (ax - 0.165, ey_f - 0.034, ez_c - 0.075),
        (ax - 0.125, ey_f - 0.034, ez_c - 0.135),
        (ax - 0.060, ey_f - 0.034, ez_c - 0.165),
        (ax,         ey_f - 0.034, ez_c - 0.175),
        (ax + 0.060, ey_f - 0.034, ez_c - 0.165),
        (ax + 0.125, ey_f - 0.034, ez_c - 0.135),
        (ax + 0.165, ey_f - 0.034, ez_c - 0.075),
    ]
    hb.tube("granite_lion", fluke_curve, radius=0.022, segs=10)
    # Pointed triangular anchor fluke tips
    hb.cyl("granite_lion", ax - 0.172, ey_f - 0.034, ez_c - 0.060, 0.036, 0.004, 0.068, segs=6, rot=(0, -0.45, 0))
    hb.cyl("granite_lion", ax + 0.172, ey_f - 0.034, ez_c - 0.060, 0.036, 0.004, 0.068, segs=6, rot=(0,  0.45, 0))

    # 3. UNMISTAKABLE SCULPTED 3D ALL-SEEING EYE CENTERED RIGHT ON THE ANCHOR!!
    # Deep dark almond eye-socket recess
    hb.sphere("carved_recess", ax, ey_f - 0.030, ez_c + 0.010, 0.115, sx=1.35, sy=0.35, sz=0.72, segs=16, rings=10)
    # Smooth sculpted almond eyeball (sclera) catching crisp directional light
    hb.sphere("eye_sclera",    ax, ey_f - 0.044, ez_c + 0.010, 0.095, sx=1.22, sy=0.44, sz=0.66, segs=16, rings=10)
    # Bold Sculpted Upper & Lower Almond Eyelids wrapping tightly over the Eye!
    up_lid = [(ax + (-0.155 + 0.310 * i / 16.0), ey_f - 0.056 - math.sin(math.pi * i / 16.0) * 0.022, ez_c + 0.010 + math.sin(math.pi * i / 16.0) * 0.088) for i in range(17)]
    lo_lid = [(ax + (-0.155 + 0.310 * i / 16.0), ey_f - 0.054 - math.sin(math.pi * i / 16.0) * 0.018, ez_c + 0.010 - math.sin(math.pi * i / 16.0) * 0.072) for i in range(17)]
    hb.tube("granite_lion", up_lid, radius=lambda t: 0.013 + 0.013 * math.sin(math.pi * t), segs=10)
    hb.tube("granite_lion", lo_lid, radius=lambda t: 0.011 + 0.010 * math.sin(math.pi * t), segs=10)
    # Raised Antique-Bronze Iris Ring + Deep Dark Piercing Pupil staring straight out from the Anchor!
    iris_ring = [(ax + math.cos(2*math.pi*i/18)*0.048, ey_f - 0.074, ez_c + 0.010 + math.sin(2*math.pi*i/18)*0.048) for i in range(18)]
    hb.tube("brass_aged",    iris_ring, radius=0.013, segs=8, closed=True)
    hb.sphere("tunnel_void", ax, ey_f - 0.082, ez_c + 0.010, 0.032, sx=1.0, sy=0.55, sz=1.0, segs=12, rings=8)
    # Radiating carved stone sun/occult rays framing the upper eyelid!
    for r_i in range(7):
        ra = math.radians(28 + r_i * 20.6)
        p_in  = (ax + math.cos(ra) * 0.14, ey_f - 0.035, ez_c + 0.010 + math.sin(ra) * 0.11)
        p_out = (ax + math.cos(ra) * 0.21, ey_f - 0.028, ez_c + 0.010 + math.sin(ra) * 0.18)
        hb.tube("granite_carved", [p_in, p_out], radius=0.009, segs=6)

    # 4. Sweeping Carved Baroque/Nautical Acanthus Scroll Volutes filling left & right pediment wings!
    for sgn in (-1.0, 1.0):
        # Upper scroll sweeping outward along cornice
        s1 = [
            (ax + sgn * 0.24, ey_f - 0.025, ez_c + 0.06),
            (ax + sgn * 0.36, ey_f - 0.030, ez_c + 0.03),
            (ax + sgn * 0.48, ey_f - 0.030, ez_c - 0.06),
            (ax + sgn * 0.62, ey_f - 0.028, ez_c - 0.14),
            (ax + sgn * 0.72, ey_f - 0.025, ez_c - 0.17),
            (ax + sgn * 0.66, ey_f - 0.030, ez_c - 0.21),
        ]
        hb.tube("granite_lion", s1, radius=lambda t: 0.024 * (1.0 - 0.35 * t), segs=8)
        # Tight coiled inner baroque spiral volute
        s2 = [(ax + sgn * (0.36 + math.cos(t*4.2)*0.075*(1-t*0.5)), ey_f - 0.032, ez_c - 0.12 + math.sin(t*4.2)*0.065*(1-t*0.5)) for t in [i/10.0 for i in range(11)]]
        hb.tube("granite_carved", s2, radius=0.017, segs=6)

    # Ajar Wrought-Iron Double Entrance Gates with Spear Finials
    for sgn, rot_z in ((-1.0, 0.30), (1.0, -0.36)):
        hinge_x = ax + sgn * 0.51
        c, s = math.cos(rot_z), math.sin(rot_z)
        def gpos(dist, z):
            dx = -sgn * dist
            return (hinge_x + dx * c, ay + dx * s, z)
        for rz in (0.88, 1.34, 1.74):
            hb.tube("iron_forged", [gpos(0.02, rz), gpos(0.46, rz)], radius=0.016, segs=8)
        for k in range(6):
            dist = 0.03 + k * 0.084
            top_h = 1.78 + math.sin((dist / 0.48) * math.pi * 0.5) * 0.24
            p_bot, p_top = gpos(dist, 0.84), gpos(dist, top_h)
            hb.tube("iron_forged", [p_bot, p_top], radius=0.011 if k in (0, 5) else 0.0085, segs=6)
            hb.cyl("brass_aged" if k == 5 else "iron_forged", p_top[0], p_top[1], p_top[2] + 0.034, 0.016, 0.002, 0.068, segs=6)

    # Lush Trailing Botanical Coastal Ivy draping Archway Pediment, Piers & Left Wing Wall (matching pier-spec.jpg!)
    hb.ivy_vine([(ax - 0.26, ay - 0.23, 2.86), (ax - 0.62, ay - 0.25, 2.58), (ax - 0.86, ay - 0.25, 2.28),
                 (ax - 0.90, ay - 0.24, 1.92), (ax - 0.86, ay - 0.23, 1.56)], leaves_per_seg=9, leaf_scale=0.068, seed=11)
    hb.ivy_vine([(ax + 0.28, ay - 0.23, 2.84), (ax + 0.64, ay - 0.25, 2.54), (ax + 0.84, ay - 0.24, 2.22),
                 (ax + 0.88, ay - 0.23, 1.88)], leaves_per_seg=8, leaf_scale=0.065, seed=22)
    hb.ivy_vine([(ax - 1.36, ay - 0.21, 1.62), (ax - 1.44, ay - 0.22, 1.36), (ax - 1.38, ay - 0.21, 1.04),
                 (ax - 1.46, ay - 0.20, 0.82)], leaves_per_seg=8, leaf_scale=0.064, seed=33)
    hb.ivy_vine([(ax - 0.96, ay + 0.22, 2.38), (ax - 0.74, ay + 0.24, 2.08), (ax - 0.82, ay + 0.23, 1.72)],
                leaves_per_seg=6, leaf_scale=0.064, seed=44)

    # =========================================================================
    # D. BRASS VIP HOTEL BELLHOP LUGGAGE CART & DUAL VELVET ROPE STANCHIONS!
    # =========================================================================
    # Classic Birdcage Brass Hotel Luggage Trolley parked beside right archway wing (X=+0.92, Y=+1.04)!
    cx_c, cy_c, cz_c = 0.92, 1.06, 0.775
    # 4 Brass caster wheels + crimson velvet carpeted deck platform + dark bumper trim
    for wx in (-0.22, 0.22):
        for wy in (-0.13, 0.13):
            hb.cyl("iron_forged", cx_c + wx, cy_c + wy, cz_c + 0.042, 0.036, 0.036, 0.024, segs=10, rot=(math.pi / 2, 0, 0))
            hb.cyl("brass_aged",  cx_c + wx, cy_c + wy, cz_c + 0.072, 0.012, 0.012, 0.045, segs=6)
    hb.box("iron_forged", cx_c, cy_c, cz_c + 0.095, 0.56, 0.34, 0.042, bevel=0.008)
    hb.box("velvet_red",  cx_c, cy_c, cz_c + 0.122, 0.50, 0.28, 0.024, bevel=0.005)
    # Twin Graceful Arched Brass Birdcage Tubing Frames crossing at top finial!
    for sy_a in (-0.12, 0.12):
        arch_l = [(cx_c - 0.24, cy_c + sy_a, cz_c + 0.12), (cx_c - 0.24, cy_c + sy_a, cz_c + 0.56)]
        for k in range(11):
            ang = math.pi * (1.0 - k / 10.0)
            arch_l.append((cx_c + math.cos(ang) * 0.24, cy_c + sy_a * (1.0 - 0.18 * math.sin(ang)), cz_c + 0.56 + math.sin(ang) * 0.22))
        arch_l.append((cx_c + 0.24, cy_c + sy_a, cz_c + 0.12))
        hb.tube("brass_aged", arch_l, radius=0.012, segs=8, smooth=True)
    # Cross-bar coat rod & top brass finial knob
    hb.cyl("brass_aged", cx_c, cy_c, cz_c + 0.77, 0.013, 0.013, 0.26, segs=8, rot=(math.pi / 2, 0, 0))
    hb.sphere("brass_aged", cx_c, cy_c, cz_c + 0.80, 0.026, segs=10, rings=8)
    hb.cyl("brass_aged", cx_c - 0.24, cy_c, cz_c + 0.38, 0.011, 0.011, 0.24, segs=8, rot=(math.pi / 2, 0, 0))
    hb.cyl("brass_aged", cx_c + 0.24, cy_c, cz_c + 0.38, 0.011, 0.011, 0.24, segs=8, rot=(math.pi / 2, 0, 0))

    # Dual Red-Velvet Rope Brass Stanchions flanking BOTH sides of the Grand Archway approach (pier-spec.jpg!)
    for sgn in (-1.0, 1.0):
        p0 = (ax + sgn * 0.62, ay - 0.42)
        p1 = (ax + sgn * 0.62, ay - 0.98)
        for sx_s, sy_s in (p0, p1):
            hb.lathe("brass_aged", sx_s, sy_s, 0.77, [
                (0.075, 0.00), (0.072, 0.022), (0.026, 0.045), (0.016, 0.40), (0.032, 0.44), (0.015, 0.475)
            ], segs=12, smooth=True)
        hb.catenary("velvet_red", (p0[0], p0[1], 1.18), (p1[0], p1[1], 1.18), sag=0.10, radius=0.017, segs=10)

    # =========================================================================
    # E. TWO-TIERED VERDIGRIS HARBOR MASTER PAVILION WITH GUARD INSIDE (Right Bastion X=+1.42, Y=-0.76!)
    # =========================================================================
    kx, ky = 1.44, -0.76
    # Molded octagonal granite pedestal base
    hb.lathe("granite_carved", kx, ky, 0.76, [
        (0.49, 0.00), (0.49, 0.07), (0.46, 0.11), (0.45, 0.19), (0.48, 0.22), (0.44, 0.24)
    ], segs=8, phase=math.pi / 8, smooth=False)
    # Paneled varnished teak lower wainscot
    hb.cyl("teak_varnished", kx, ky, 1.22, 0.42, 0.42, 0.44, segs=8, rot=(0, 0, math.pi / 8), smooth=False, bevel_caps=0.008)
    for i in range(8):
        a = math.pi * i / 4.0
        hb.box("teak_deck", kx + math.cos(a)*0.395, ky + math.sin(a)*0.395, 1.21, 0.025, 0.24, 0.28, rot=(0, 0, a), bevel=0.005)
        hb.box("teak_varnished", kx + math.cos(a)*0.405, ky + math.sin(a)*0.405, 1.45, 0.07, 0.32, 0.04, rot=(0, 0, a), bevel=0.004)

    # Recessed Dark Interior Booth Core (hollow watch-window feel with Navy-Uniformed Harbor Master standing inside!)
    # Back half interior wall (so front/left watch windows look INTO the booth!)
    hb.cyl("kiosk_interior", kx + 0.04, ky + 0.04, 1.66, 0.30, 0.30, 0.42, segs=8, rot=(0, 0, math.pi / 8), smooth=False)
    # Subtle warm interior desk lamp glow on back interior wall
    hb.sphere("window_warm", kx + 0.10, ky + 0.10, 1.72, 0.085, segs=10, rings=8)
    # Stylized Navy-Uniformed Harbor Master Officer standing at the front-left watch window!
    gx_o, gy_o = kx - 0.14, ky - 0.12
    hb.cyl("navy_uniform",  gx_o, gy_o, 1.56, 0.085, 0.072, 0.20, segs=10)         # shoulders/jacket
    hb.sphere("skin_warm",  gx_o, gy_o, 1.71, 0.048, sx=0.92, sy=0.92, sz=1.05)    # head
    hb.cyl("navy_uniform",  gx_o, gy_o, 1.755, 0.056, 0.062, 0.032, segs=10)       # captain's peaked cap
    hb.box("iron_forged",   gx_o - 0.03, gy_o - 0.03, 1.74, 0.05, 0.05, 0.010, rot=(0, 0, 0.78), bevel=0.002) # cap visor
    hb.sphere("brass_aged", gx_o - 0.02, gy_o - 0.02, 1.76, 0.012, segs=6, rings=4) # cap badge

    # 8 Corner Teak Structural Mullions + Window Transoms + Corner Eaves Brackets
    for i in range(8):
        a = math.pi * i / 4.0 + math.pi / 8.0
        mx_k, my_k = kx + math.cos(a)*0.40, ky + math.sin(a)*0.40
        hb.cyl("teak_varnished", mx_k, my_k, 1.66, 0.032, 0.032, 0.44, segs=8)
        hb.box("teak_varnished", kx + math.cos(a)*0.45, ky + math.sin(a)*0.45, 1.85, 0.11, 0.035, 0.08, rot=(0, 0.35, a), bevel=0.004)
    for i in range(8):
        a = math.pi * i / 4.0
        hb.box("teak_varnished", kx + math.cos(a)*0.39, ky + math.sin(a)*0.39, 1.87, 0.05, 0.34, 0.045, rot=(0, 0, a), bevel=0.004)

    # TWO-TIERED Flared Oxidized Verdigris Copper Pagoda Roof (exact silhouette from pier-spec.jpg!)
    # Tier 1: Wide flared lower pagoda roof skirt (Z = 1.88..2.22)
    tier1_prof = [(0.66, 0.00), (0.64, 0.035), (0.55, 0.09), (0.44, 0.17), (0.34, 0.26), (0.27, 0.34)]
    hb.lathe("verdigris_copper", kx, ky, 1.88, tier1_prof, segs=8, phase=math.pi / 8, smooth=False)
    for i in range(8):
        a = math.pi * i / 4.0 + math.pi / 8.0
        rpts = [(kx + math.cos(a)*(r + 0.012), ky + math.sin(a)*(r + 0.012), 1.88 + dz + 0.008) for r, dz in tier1_prof]
        hb.tube("brass_aged" if i % 2 == 0 else "verdigris_copper", rpts, radius=0.015, segs=6)
    # Louvered Octagonal Lantern Cupola Neck between Tier 1 & Tier 2 (Z = 2.20..2.34)
    hb.cyl("teak_varnished", kx, ky, 2.27, 0.24, 0.24, 0.14, segs=8, rot=(0, 0, math.pi / 8), smooth=False)
    hb.cyl("window_warm",    kx, ky, 2.27, 0.21, 0.21, 0.08, segs=8, rot=(0, 0, math.pi / 8), smooth=False)
    # Tier 2: Upper flared verdigris pagoda crown + tarnished brass spire & maritime weathervane (Z = 2.33..2.98)
    tier2_prof = [(0.34, 0.00), (0.32, 0.025), (0.24, 0.08), (0.14, 0.16), (0.07, 0.24)]
    hb.lathe("verdigris_copper", kx, ky, 2.33, tier2_prof, segs=8, phase=math.pi / 8, smooth=False)
    hb.lathe("brass_aged", kx, ky, 2.57, [(0.08, 0.00), (0.055, 0.05), (0.068, 0.09), (0.022, 0.14)], segs=10, smooth=True)
    hb.cyl("brass_aged", kx, ky, 2.82, 0.014, 0.010, 0.28, segs=8)
    hb.sphere("brass_aged", kx, ky, 2.97, 0.024, segs=8, rings=6)
    hb.cyl("brass_aged", kx, ky, 2.86, 0.008, 0.008, 0.28, segs=8, rot=(0, math.pi / 2, 0.35))
    hb.box("brass_aged", kx + 0.12*math.cos(0.35), ky + 0.12*math.sin(0.35), 2.86, 0.06, 0.009, 0.048, rot=(0, 0, 0.35), bevel=0.002)

    # =========================================================================
    # F. VICTORIAN GAS LAMP POST WITH DISCREET MODERN CCTV CAMERA (X=+1.16, Y=+0.32!)
    # =========================================================================
    lx, ly = 1.18, 0.34
    hb.lathe("iron_forged", lx, ly, 0.77, [
        (0.11, 0.00), (0.105, 0.05), (0.078, 0.13), (0.086, 0.19), (0.056, 0.26),
        (0.046, 0.40), (0.034, 1.10), (0.048, 1.16), (0.032, 1.22), (0.068, 1.28),
    ], segs=14, smooth=True)
    hb.cyl("iron_forged",  lx, ly, 1.84, 0.011, 0.011, 0.24, segs=8, rot=(0, math.pi / 2, 0.4))
    hb.cyl("lantern_glow", lx, ly, 2.18, 0.064, 0.092, 0.19, segs=6, smooth=False)
    for k in range(6):
        a = math.pi * k / 3.0
        hb.tube("iron_forged", [
            (lx + math.cos(a)*0.068, ly + math.sin(a)*0.068, 2.08),
            (lx + math.cos(a)*0.098, ly + math.sin(a)*0.098, 2.28),
        ], radius=0.008, segs=6)
    hb.lathe("verdigris_copper", lx, ly, 2.27, [
        (0.118, 0.00), (0.088, 0.045), (0.036, 0.11), (0.016, 0.16), (0.022, 0.20), (0.005, 0.24)
    ], segs=6, smooth=False)
    # Discreet Modern White Coastal Bullet CCTV Security Camera bolted to the Victorian lamp post!
    hb.tube("iron_forged", [(lx, ly, 1.56), (lx - 0.11, ly - 0.06, 1.59), (lx - 0.15, ly - 0.09, 1.54)], radius=0.012, segs=6)
    hb.cyl("cctv_white",  lx - 0.17, ly - 0.11, 1.52, 0.042, 0.038, 0.12, segs=12, rot=(1.22, 0.0, -0.58))
    hb.cyl("iron_forged", lx - 0.21, ly - 0.14, 1.50, 0.026, 0.026, 0.02, segs=10, rot=(1.22, 0.0, -0.58))

    # =========================================================================
    # G. TIMBER FENDER PILINGS, MOORING BOLLARDS WITH COILED ROPES & PERIMETER DECK RAILING POSTS
    # =========================================================================
    pilings = [
        (-1.72, -1.96), (-1.18, -1.96), (-0.64, -1.96),
        (-0.39, -1.60), (-0.39, -0.82),
        ( 0.93, -1.32), ( 1.18, -1.54), ( 1.72, -1.54),
        (-1.96, -1.46), (-1.96, -0.64), (-1.96,  0.22), (-1.96,  1.02),
        ( 1.96, -1.06), ( 1.96, -0.18), ( 1.96,  0.68), ( 1.96,  1.32),
    ]
    for fx, fy in pilings:
        h_p = 0.79 + rng.uniform(-0.03, 0.05)
        hb.cyl("timber_piling", fx, fy, h_p * 0.5, 0.066, 0.058, h_p, segs=12, bevel_caps=0.012)
        hb.cyl("iron_forged", fx, fy, h_p - 0.11, 0.064, 0.064, 0.028, segs=12)
        hb.cyl("iron_forged", fx, fy, 0.36,       0.068, 0.068, 0.026, segs=12)

    # Sculpted Flared Cast-Iron Mooring Bollards with 3-Turn Helical Coiled Hemp Ropes!
    bollard_prof = [
        (0.135, 0.00), (0.135, 0.032), (0.105, 0.05), (0.080, 0.075),
        (0.070, 0.16), (0.086, 0.22), (0.114, 0.26), (0.116, 0.29), (0.085, 0.315), (0.028, 0.33),
    ]
    for bx_b, by_b in ((-1.64, -1.66), (-0.72, -1.66), (1.24, -1.24), (1.76, -1.24)):
        hb.lathe("iron_forged", bx_b, by_b, 0.77, bollard_prof, segs=16, smooth=True)
        for k in range(4):
            ba = math.pi * k / 2.0 + math.pi / 4.0
            hb.cyl("iron_forged", bx_b + math.cos(ba)*0.11, by_b + math.sin(ba)*0.11, 0.805, 0.012, 0.012, 0.016, segs=6)
        coil = []
        for s in range(34):
            t = s / 33.0
            ang = t * 3.0 * 2.0 * math.pi
            rc = 0.090 + 0.005 * math.sin(t * math.pi)
            coil.append((bx_b + math.cos(ang)*rc, by_b + math.sin(ang)*rc, 0.825 + t * 0.105))
        hb.tube("hemp_rope", coil, radius=0.016, segs=8, smooth=True)

    # Perimeter Timber-and-Iron Stanchion Posts with Taut/Sagging Hemp Lines along All Quay Edges!
    def post_line(coords):
        for px, py in coords:
            hb.lathe("iron_forged", px, py, 0.78, [
                (0.052, 0.00), (0.044, 0.035), (0.024, 0.07), (0.021, 0.38), (0.028, 0.41)
            ], segs=10, smooth=True)
            hb.sphere("brass_aged", px, py, 1.21, 0.030, segs=10, rings=8)
        for i in range(len(coords) - 1):
            p0, p1 = coords[i], coords[i + 1]
            hb.catenary("hemp_rope", (p0[0], p0[1], 1.13), (p1[0], p1[1], 1.13), sag=0.075, radius=0.014, segs=10)

    # Left outer deck edge
    post_line([(-1.76, -1.26), (-1.76, -0.52), (-1.76, 0.24), (-1.76, 0.96)])
    # Inner slip edge (left mole inner + recessed tunnel lip + right bastion inner)
    post_line([(-0.56, -1.32), (-0.56, -0.56), (0.06, -0.56), (0.68, -0.56), (1.06, -0.56)])
    # Right outer deck edge behind kiosk
    post_line([(1.78, -0.16), (1.78, 0.48), (1.78, 1.12), (1.28, 1.38)])

    # Materialize single merged hero mesh
    hb.bm.normal_update()
    mesh_data = bpy.data.meshes.new("Pier_Hero_Mesh")
    hb.bm.to_mesh(mesh_data)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh_data.materials.append(mats[mk])
    obj = bpy.data.objects.new("Pier_Hero", mesh_data)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Cycles 2K Baking (Albedo*AO, Tangent Normal, Spec, Emissive)
# ---------------------------------------------------------------------------
def bake_cycles_textures(obj, mats, tex_size=2048, ao_samples=16):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"window": win, "scene": scene, "active_object": obj, "selected_objects": [obj], "object": obj}
    if area and region:
        ov.update({"area": area, "region": region})

    t0 = time.time()
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
    with bpy.context.temp_override(**ov, edit_object=obj, selected_editable_objects=[obj]):
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2 if tex_size >= 2048 else tex_size
    img_target = bpy.data.images.new("PierBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("PierBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    # Pass 1: Pure BaseColor (temporarily Metallic=0 so brass/iron/verdigris bake crisp!)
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

    # Pass 2: Roughness
    rough_lin = bake_pass('ROUGHNESS', samples=1)

    # Pass 3: Metallic
    saved_em = {}
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        saved_em[mk] = (tuple(bsdf.inputs['Emission Color'].default_value), bsdf.inputs['Emission Strength'].default_value)
        mv = saved_metal[mk]
        bsdf.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    metal_lin = bake_pass('EMIT', samples=1)

    # Pass 4: Real Emissive
    for mk, m in mats.items():
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es
    emissive_lin = bake_pass('EMIT', samples=1)

    # Pass 5: Tangent-Space Normal Map
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    normal_arr = bake_pass('NORMAL', samples=1)

    # Pass 6: Real Raytraced Local Cycles Ambient Occlusion (1.25m crevice distance)
    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 12
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 1.25
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.links.new(ao_n.outputs['AO'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
        ao_nodes[mk] = ao_n
    ao_lin_raw = bake_pass('EMIT', samples=max(6, ao_samples // 2), target_img=img_ao)
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(bsdf.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ao_nodes[mk])
        ec, es = saved_em[mk]
        bsdf.inputs['Emission Color'].default_value = ec
        bsdf.inputs['Emission Strength'].default_value = es

    if ao_lin_raw.shape[0] != tex_size:
        ao_small = np.clip(ao_lin_raw[:, :, 0], 0.0, 1.0)
        ao_up = np.repeat(np.repeat(ao_small, 2, axis=0), 2, axis=1)
        p = np.pad(ao_up, 1, mode='edge')
        ao_val = ((p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:]) / 9.0)[:, :, None]
    else:
        ao_val = np.clip(ao_lin_raw[:, :, 0:1], 0.0, 1.0)

    ao_curve = 0.18 + 0.82 * np.power(ao_val, 1.50)
    albedo_lin = np.clip(base_lin[:, :, :3] * ao_curve, 0.0, 1.0)
    albedo_srgb = np.clip(np.power(albedo_lin, 1.0 / 2.02) * 0.86, 0.0, 0.88)
    albedo_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    albedo_out[:, :, :3] = albedo_srgb

    r_ch = np.clip(rough_lin[:, :, 0:1], 0.08, 1.0)
    m_ch = np.clip(metal_lin[:, :, 0:1], 0.0, 1.0)
    gloss = np.power(1.0 - r_ch, 1.75)
    dielectric_spec = gloss * 0.34
    metal_spec = np.power(np.clip(base_lin[:, :, :3], 0.0, 1.0), 1.0 / 2.2) * (0.35 + 0.65 * gloss)
    spec_rgb = np.clip((dielectric_spec * (1.0 - m_ch) + metal_spec * m_ch) * (0.35 + 0.65 * ao_val), 0.0, 0.92)
    spec_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spec_out[:, :, :3] = spec_rgb

    em_srgb = np.clip(np.power(np.clip(emissive_lin[:, :, :3] * 0.45, 0.0, 1.0), 1.0 / 2.2), 0.0, 1.0)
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

    p_albedo = save_clean_webp(albedo_out, "pier-albedo.webp", quality=92)
    p_normal = save_clean_webp(norm_out,   "pier-normal.webp", quality=96)
    p_spec   = save_clean_webp(spec_out,   "pier-spec.webp",   quality=88)
    p_emiss  = save_clean_webp(em_out,     "pier-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)
    return p_albedo, p_normal, p_spec, p_emiss


# ---------------------------------------------------------------------------
# 5. Render EEVEE Icon + Beauty Preview & Export Single-Draw-Call .babylon/.blend/.glb
# ---------------------------------------------------------------------------
def export_baked_pier(obj, tex_paths):
    scene = bpy.context.scene
    col = bpy.context.collection
    p_albedo, p_normal, p_spec, p_emiss = tex_paths

    baked_mat = bpy.data.materials.new("Pier_Baked_PBR")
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
    nm.inputs['Strength'].default_value = 0.95
    links.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    inv = nodes.new('ShaderNodeInvert')
    links.new(t_spc.outputs['Color'], inv.inputs['Color'])
    links.new(inv.outputs['Color'], bsdf.inputs['Roughness'])
    links.new(t_emi.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 2.4

    obj.data.materials.clear()
    obj.data.materials.append(baked_mat)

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

    add_l("Studio_Sun",  'SUN',  3.7, (1.00, 0.93, 0.82), (6.5, -7.5, 8.5),  (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 115.0, (0.66, 0.80, 0.95), (-6.5, -4.5, 5.5), (58, 0, -52), size=6.0)
    add_l("Studio_Rim",  'AREA', 135.0, (1.00, 0.84, 0.64), (2.5, 6.8, 5.2),   (118, 0, 15), size=4.5)
    world = bpy.data.worlds.new("MoodyCoastalStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.09, 0.13, 0.17, 1.0)
        bg.inputs[1].default_value = 0.72

    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.45))

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    win = bpy.context.window_manager.windows[0]
    cam_data = bpy.data.cameras.new("Studio_IconCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 5.95
    cam_obj = bpy.data.objects.new("Studio_IconCam", cam_data)
    col.objects.link(cam_obj)
    cam_pos = center + Vector((-6.0, -7.2, 5.0)).normalized() * 14.0
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    # 1. Transparent 320x320 catalog icon
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    icon_path = os.path.join(ICONS_DIR, "icon-pier.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 2. High-res 1024x768 beauty preview matching concept angle!
    cam_data.type = 'PERSP'
    cam_data.lens = 46.0
    cam_obj.location = Vector((-4.1, -5.2, 3.45))
    cam_obj.rotation_euler = (Vector((0.05, 0.05, 1.05)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    preview_path = os.path.join(BLENDER_DIR, "pier_hero_preview.png")
    scene.render.filepath = preview_path
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    # 3. Dedicated Macro Close-Up of the Carved All-Seeing Eye on Anchor Pediment (Breakout 01 Verification!)
    cam_data.lens = 68.0
    cam_obj.location = Vector((-0.55, -0.55, 2.68))
    cam_obj.rotation_euler = (Vector((-0.34, 1.24, 2.64)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 512
    crest_path = os.path.join(BLENDER_DIR, "pier_crest_closeup.png")
    scene.render.filepath = crest_path
    with bpy.context.temp_override(window=win, scene=scene):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "pier.blend")
    glb_path   = os.path.join(BLENDER_DIR, "pier.glb")
    for stale in (blend_path + "1", blend_path + "@"):
        if os.path.exists(stale):
            try:
                os.remove(stale)
            except OSError:
                pass
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    except RuntimeError:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "pier_hero.blend"), copy=True)

    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
    ov = {"window": win, "active_object": obj, "selected_objects": [obj]}
    if area and region:
        ov.update({"area": area, "region": region})
    with bpy.context.temp_override(**ov):
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', use_selection=False)

    # Export single-draw-call UV-textured .babylon with strict post-quantization CW winding!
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
            r_pts.append((px, py, pz))
            r_nrm.append((nx, ny, nz))
            r_uvs.append((u, vv))

        v_out = []
        for k in (0, 1, 2):
            px, py, pz = r_pts[k]; nx, ny, nz = r_nrm[k]; u, vv = r_uvs[k]
            key = (px, py, pz, round(nx, 3), round(ny, 3), round(nz, 3), u, vv)
            idx = vert_map.get(key)
            if idx is None:
                idx = len(positions) // 3
                vert_map[key] = idx
                positions.extend((px, py, pz))
                normals.extend((nx, ny, nz))
                uvs.extend((u, vv))
            v_out.append(idx)

        # Enforce CW left-handed winding directly on final deduplicated vertices!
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
            "name": "pier_baked_hero", "id": "pier_baked_hero", "uniqueId": 3001,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.74, 0.72, 0.70],
            "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 0.90, 0.76],
            "specularPower": 40,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("pier-albedo.webp", level=1.0),
            "bumpTexture":     tex_slot("pier-normal.webp", level=0.88),
            "specularTexture": tex_slot("pier-spec.webp",   level=1.0),
            "emissiveTexture": tex_slot("pier-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "pier_hero_baked", "id": "pier_hero_baked", "uniqueId": 3002, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "pier_baked_hero", "materialUniqueId": 3001,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "pier.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO PIER v4 (1:1 U/L Slip) -> pier.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_pier_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "pier")
    tex_paths = bake_cycles_textures(obj, mats, tex_size=2048, ao_samples=12)
    export_baked_pier(obj, tex_paths)


if __name__ == "__main__":
    main()
