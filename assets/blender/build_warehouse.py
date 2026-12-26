"""Hero Harbor Warehouse 'Склад' (warehouse, 2x2 tiles, v2) — Exact 1:1 Match to assets/concepts/warehouse-spec.jpg!

Built strictly per .agents/rules/3d_art_pipeline.md (completes 100% of Sector I · Golden Coast!):
- Weathered granite ashlar harbor quay plinth (2x2 footprint: X, Y in [-1.96, +1.96], Z = 0..0.44)
  with damp mossy skirt, beveled ashlar courses, vertical timber fender pilings, hanging cast-iron
  mooring rings, 2 mooring bollards, flagstone paving deck, and a clean U-shaped recessed cutout
  housing the sloped cobble loading ramp (100% open, zero plinth clipping!).
- Two-level stone-and-timber harbor warehouse (X in [-1.42, +1.42], Y in [-0.68, +1.56]):
  * Lower granite masonry story with staggered ashlar quoins and a TRUE OPEN interior cargo bay
    (left/right/rear walls + lintel, stacked 3D wooden crates inside, hanging amber cage lamp!)
  * Upper weathered vertical-plank timber gable loft with heavy dark half-timber framing, diagonal struts,
    and double Z-braced loft doors with iron strap hinges & pull rings
  * Pitched standing-seam oxidized verdigris-copper roof with raised ribs, heavy bargeboards, exposed
    rafter tails, copper eave gutters, corner downspout, and weathered iron/copper stove chimney flue
- Breakout 01 (Loading Ramp, Sliding Doors & Cargo Props):
  * Twin sliding Z-braced timber barn doors hung open on a forged-iron overhead track rail
  * Twin warm amber caged bulkhead lanterns flanking the cargo doorway
  * 2-wheel iron hand truck, staved oak iron-hooped barrels, stacked pine crates, draped canvas tarpaulin
    over cargo, coiled hemp dock ropes, and slatted wooden shipping pallet
- Breakout 02 (Gable Hoist & Pulley Winch):
  * Heavy timber hoist boom projecting forward under the front gable peak with angled knee brace
  * Iron collar strap, suspended circular iron pulley sheave block, taut hemp ropes & 3D iron S-hook
- Breakout 03 (Stenciled Occult Crate & Carved Masonry Quoin):
  * True 3D sculpted Masonic Compass-and-Square + Almond All-Seeing Eye embossed cleanly on the
    foreground angled pine crate AND on the hero unobstructed front-left granite corner quoin!
- 2K Cycles procedural PBR bake (warehouse-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, time, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Gritty Moody Harbor Depot)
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
        tc.location = (-1250, 0)
        mats[name] = m
        return m, nt, nodes, links, bsdf, tc

    def add_noise(nodes, links, vec_out, scale, detail=9.0, rough=0.66, dist=0.0):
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.38, dist=0.016):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # 1. Weathered Harbor Granite (Plinth, Ashlar Carved, Flagstone Paving, Damp Moss Skirt)
    for vname, c0, c1, c2, mossy, b_str in (
        ("granite_plinth", (0.125, 0.122, 0.102), (0.255, 0.246, 0.205), (0.385, 0.368, 0.310), True,  0.56),
        ("granite_carved", (0.165, 0.160, 0.136), (0.320, 0.308, 0.258), (0.455, 0.435, 0.370), False, 0.42),
        ("granite_paving", (0.115, 0.112, 0.096), (0.225, 0.218, 0.184), (0.340, 0.326, 0.278), False, 0.50),
        ("granite_moss",   (0.044, 0.068, 0.038), (0.102, 0.132, 0.078), (0.178, 0.198, 0.130), True,  0.62),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 3.8, detail=10.0, rough=0.68, dist=0.24)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.72)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 10.5
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        mf = nodes.new('ShaderNodeMix')
        mf.data_type = 'FLOAT'
        mf.inputs['Factor'].default_value = 0.34
        links.new(nb.outputs['Fac'], mf.inputs['A'])
        links.new(nf.outputs['Fac'], mf.inputs['B'])
        rp = add_ramp(nodes, links, mf.outputs['Result'], [(0.20, c0), (0.52, c1), (0.84, c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sz = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sz.inputs['Vector'])
            mrm = nodes.new('ShaderNodeMapRange')
            mrm.clamp = True
            mrm.inputs['From Min'].default_value = 0.00
            mrm.inputs['From Max'].default_value = 0.22
            mrm.inputs['To Min'].default_value = 0.72
            mrm.inputs['To Max'].default_value = 0.0
            links.new(sz.outputs['Z'], mrm.inputs['Value'])
            wm = nodes.new('ShaderNodeMix')
            wm.data_type = 'RGBA'
            wm.inputs['B'].default_value = (0.042, 0.068, 0.036, 1.0)
            links.new(mrm.outputs['Result'], wm.inputs['Factor'])
            links.new(col_out, wm.inputs['A'])
            col_out = wm.outputs['Result']
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.86
        bm = nodes.new('ShaderNodeMath')
        bm.operation = 'MULTIPLY_ADD'
        bm.inputs[1].default_value = 0.74
        links.new(mf.outputs['Result'], bm.inputs[0])
        links.new(vr.outputs['Distance'], bm.inputs[2])
        add_bump(nodes, links, bm.outputs['Value'], bsdf, strength=b_str, dist=0.018)

    # 2. Timber Woods (Aged Barn Planks, Heavy Dark Beams/Doors, Pine Crates, Staved Oak Barrels)
    for wname, c0, c1, c2, rough, sc_xyz, b_str in (
        ("timber_weathered", (0.095, 0.068, 0.044), (0.195, 0.140, 0.090), (0.295, 0.215, 0.138), 0.82, (8.0, 2.5, 4.0), 0.42),
        ("timber_dark",      (0.052, 0.032, 0.020), (0.115, 0.072, 0.044), (0.185, 0.118, 0.070), 0.76, (6.0, 3.0, 6.0), 0.38),
        ("crate_wood",       (0.145, 0.094, 0.046), (0.275, 0.182, 0.092), (0.395, 0.268, 0.140), 0.78, (5.0, 8.0, 5.0), 0.36),
        ("barrel_wood",      (0.078, 0.046, 0.024), (0.165, 0.098, 0.050), (0.255, 0.158, 0.082), 0.72, (9.0, 9.0, 2.8), 0.40),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(wname)
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = sc_xyz
        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        ng = add_noise(nodes, links, mp.outputs['Vector'], 4.8, detail=9.0, rough=0.68, dist=0.78)
        rt = add_ramp(nodes, links, ng.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(rt.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, ng.outputs['Fac'], bsdf, strength=b_str, dist=0.012)

    # 3. Canvas Tarpaulin & Coiled Hemp Rope
    for cname, c0, c1, c2, rough, sc in (
        ("canvas_tarp", (0.22, 0.205, 0.165), (0.37, 0.345, 0.278), (0.49, 0.460, 0.375), 0.90, 11.0),
        ("rope_hemp",   (0.18, 0.135, 0.076), (0.32, 0.245, 0.140), (0.44, 0.345, 0.205), 0.92, 22.0),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(cname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], sc, detail=9.0, rough=0.72, dist=0.32)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.84, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.40, dist=0.010)

    # 4. Oxidized Verdigris Copper Roof, Forged Cast Iron & Tarnished Antique Brass
    for mname, stops, met, r_lo, r_hi, b_str in (
        ("verdigris_copper", [
            (0.16, (0.045, 0.088, 0.085)),
            (0.42, (0.095, 0.205, 0.188)),
            (0.70, (0.175, 0.335, 0.295)),
            (0.88, (0.185, 0.135, 0.088)),
        ], 0.56, 0.38, 0.70, 0.40),
        ("iron_forged", [
            (0.24, (0.026, 0.030, 0.036)),
            (0.56, (0.052, 0.058, 0.068)),
            (0.82, (0.135, 0.072, 0.042)),
        ], 0.80, 0.36, 0.64, 0.42),
        ("brass_aged", [
            (0.22, (0.28, 0.195, 0.060)),
            (0.54, (0.58, 0.430, 0.155)),
            (0.84, (0.78, 0.610, 0.245)),
        ], 0.86, 0.22, 0.42, 0.22),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(mname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 7.5, detail=9.0, rough=0.70, dist=0.28)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], stops)
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = met
        rr = add_ramp(nodes, links, n1.outputs['Fac'], [(0.25, (r_hi,)*3), (0.82, (r_lo,)*3)])
        links.new(rr.outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=b_str, dist=0.012)

    # 5. Carved Recesses, Eye Sclera & Void Dark
    for fname, c0, c1, c2, rough in (
        ("carved_recess", (0.032, 0.028, 0.024), (0.062, 0.055, 0.046), (0.095, 0.086, 0.072), 0.92),
        ("eye_sclera",    (0.30,  0.28,  0.22),  (0.45,  0.42,  0.34),  (0.55,  0.51,  0.42),  0.60),
        ("void_dark",     (0.008, 0.010, 0.014), (0.014, 0.018, 0.022), (0.022, 0.026, 0.032), 0.96),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(fname)
        n1 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=8.0, rough=0.70)
        rp = add_ramp(nodes, links, n1.outputs['Fac'], [(0.22, c0), (0.55, c1), (0.85, c2)])
        links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, n1.outputs['Fac'], bsdf, strength=0.34, dist=0.009)

    # 6. Warm Amber Bulkhead Lanterns & Subtle Lit Interior Cargo Bay Wall
    for ename, base_c, em_c, em_s in (
        ("lantern_glow",  (0.98, 0.62, 0.16), (1.00, 0.64, 0.16), 2.8),
        ("interior_warm", (0.52, 0.30, 0.10), (0.68, 0.38, 0.12), 1.15),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(ename)
        bsdf.inputs['Base Color'].default_value = (*base_c, 1.0)
        bsdf.inputs['Metallic'].default_value = 0.0
        bsdf.inputs['Roughness'].default_value = 0.22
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

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.008, segs=1, smooth=False):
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

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=12, rot=(0, 0, 0), cap=True, smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def sphere(self, mk, cx, cy, cz, rad, sx=1.0, sy=1.0, sz=1.0, segs=10, rings=7, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_uvsphere(b2, u_segments=segs, v_segments=rings, radius=rad)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if rot != (0, 0, 0):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def lathe(self, mk, cx, cy, z0, profile, segs=12, phase=0.0, smooth=True, cap_bottom=True, cap_top=True):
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

    def tri_prism(self, mk, p0, p1, p2, depth, center, axis='Y'):
        b2 = bmesh.new()
        hd = depth * 0.5
        if axis == 'Y':
            vf = [b2.verts.new((p[0], center - hd, p[1])) for p in (p0, p1, p2)]
            vb = [b2.verts.new((p[0], center + hd, p[1])) for p in (p0, p1, p2)]
        else:
            vf = [b2.verts.new((center - hd, p[0], p[1])) for p in (p0, p1, p2)]
            vb = [b2.verts.new((center + hd, p[0], p[1])) for p in (p0, p1, p2)]
        b2.faces.new(vf)
        b2.faces.new(tuple(reversed(vb)))
        for i in range(3):
            ni = (i + 1) % 3
            b2.faces.new((vf[i], vb[i], vb[ni], vf[ni]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=False)

    def tube(self, mk, pts, radius=0.018, segs=7, smooth=True, closed=False):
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

    # --- Reusable Harbor & Occult Components ---
    def masonic_compass_eye(self, cx, cy, cz, scale=1.0, rot_z=0.0, relief_mat="carved_recess", eye_mat="brass_aged"):
        """Breakout 03: True 3D Masonic Compass-and-Square + Almond All-Seeing Eye (facing local -Y)!"""
        c, s = math.cos(rot_z), math.sin(rot_z)
        def loc(lx, ly, lz):
            return (cx + (lx*c - ly*s)*scale, cy + (lx*s + ly*c)*scale, cz + lz*scale)
        def seg_bar(p0, p1, thick=0.013, depth=0.018, mk=relief_mat):
            a = Vector(loc(*p0))
            b = Vector(loc(*p1))
            dv = b - a
            mid = (a + b) * 0.5
            # Compute pitch in local plane
            l0, l1 = Vector(p0), Vector(p1)
            dl = l1 - l0
            pitch_y = -math.atan2(dl.z, dl.x)
            self.box(mk, mid.x, mid.y, mid.z, dv.length + thick*0.4*scale, depth*scale, thick*scale, rot=(0, pitch_y, rot_z), bevel=0.002*scale)
        # Compass legs forming crisp upward V with top hinge ring
        seg_bar((-0.095, -0.008, -0.068), (0.0, -0.008, 0.108), thick=0.015, depth=0.022, mk=relief_mat)
        seg_bar(( 0.095, -0.008, -0.068), (0.0, -0.008, 0.108), thick=0.015, depth=0.022, mk=relief_mat)
        ring_pts = [loc(math.cos(2*math.pi*i/10)*0.022, -0.010, 0.112 + math.sin(2*math.pi*i/10)*0.022) for i in range(10)]
        self.tube(relief_mat, ring_pts, radius=0.008*scale, segs=5, closed=True)
        # Carpenter's Square forming crisp downward V crossing the compass
        seg_bar((-0.098, -0.014, 0.010), (0.0, -0.014, -0.098), thick=0.016, depth=0.022, mk=relief_mat)
        seg_bar(( 0.098, -0.014, 0.010), (0.0, -0.014, -0.098), thick=0.016, depth=0.022, mk=relief_mat)
        # Graduated scale arc between compass legs
        arc = [loc(math.cos(math.pi*(1.22 + 0.56*i/8.0))*0.068, -0.008, 0.028 + math.sin(math.pi*(1.22 + 0.56*i/8.0))*0.068) for i in range(9)]
        self.tube(relief_mat, arc, radius=0.006*scale, segs=5)
        # Central 3D Almond All-Seeing Eye (eyelids, sclera, iris ring, pupil)
        self.sphere("void_dark", *loc(0, -0.010, 0.004), 0.036*scale, sx=1.35, sy=0.45, sz=0.68, segs=10, rings=6, rot=(0, 0, rot_z))
        up = [loc(-0.056 + 0.112*i/8.0, -0.018 - math.sin(math.pi*i/8.0)*0.006, 0.004 + math.sin(math.pi*i/8.0)*0.032) for i in range(9)]
        lo = [loc(-0.056 + 0.112*i/8.0, -0.016 - math.sin(math.pi*i/8.0)*0.005, 0.004 - math.sin(math.pi*i/8.0)*0.028) for i in range(9)]
        self.tube(eye_mat, up, radius=0.0075*scale, segs=5)
        self.tube(eye_mat, lo, radius=0.0070*scale, segs=5)
        self.sphere(eye_mat, *loc(0, -0.022, 0.004), 0.017*scale, sy=0.55, segs=8, rings=6, rot=(0, 0, rot_z))
        self.sphere("void_dark", *loc(0, -0.028, 0.004), 0.009*scale, sy=0.55, segs=8, rings=5, rot=(0, 0, rot_z))

    def wooden_crate(self, cx, cy, z_base, size=0.30, yaw=0.0, with_occult=False):
        s = size
        cz = z_base + s * 0.5
        c, sn = math.cos(yaw), math.sin(yaw)
        def loc(lx, ly, lz):
            return (cx + lx*c - ly*sn, cy + lx*sn + ly*c, cz + lz)
        # Inner plank core + outer framed battens + diagonal crate braces
        self.box("crate_wood", cx, cy, cz, s * 0.90, s * 0.90, s * 0.90, rot=(0, 0, yaw), bevel=0.004)
        bt = s * 0.11
        for sx_e in (-1.0, 1.0):
            for sy_e in (-1.0, 1.0):
                self.box("crate_wood", *loc(sx_e*(s*0.44), sy_e*(s*0.44), 0), bt, bt, s, rot=(0, 0, yaw), bevel=0.004)
        for sz_e in (-1.0, 1.0):
            self.box("crate_wood", *loc(0, -s*0.44, sz_e*(s*0.44)), s, bt, bt, rot=(0, 0, yaw), bevel=0.004)
            self.box("crate_wood", *loc(0,  s*0.44, sz_e*(s*0.44)), s, bt, bt, rot=(0, 0, yaw), bevel=0.004)
            self.box("crate_wood", *loc(-s*0.44, 0, sz_e*(s*0.44)), bt, s, bt, rot=(0, 0, yaw), bevel=0.004)
            self.box("crate_wood", *loc( s*0.44, 0, sz_e*(s*0.44)), bt, s, bt, rot=(0, 0, yaw), bevel=0.004)
        if not with_occult:
            for ang_f in (0.0, math.pi*0.5, math.pi, -math.pi*0.5):
                ca, sa = math.cos(yaw + ang_f), math.sin(yaw + ang_f)
                self.box("crate_wood", cx + sa*s*0.455, cy - ca*s*0.455, cz, s*0.95, 0.016, bt*0.78, rot=(0, 0.78, yaw + ang_f), bevel=0.002)
        else:
            # Diagonal braces on back/right; HERO embossed 3D Masonic Compass & Eye on front (-Y) and left (-X)!
            for ang_f in (math.pi*0.5, math.pi):
                ca, sa = math.cos(yaw + ang_f), math.sin(yaw + ang_f)
                self.box("crate_wood", cx + sa*s*0.455, cy - ca*s*0.455, cz, s*0.95, 0.016, bt*0.78, rot=(0, 0.78, yaw + ang_f), bevel=0.002)
            # Front (-Y) hero relief
            fx, fy, fz = loc(0, -s*0.458, 0)
            self.masonic_compass_eye(fx, fy, fz, scale=s*3.0, rot_z=yaw, relief_mat="timber_dark", eye_mat="brass_aged")
            # Left (-X) relief
            lx, ly, lz = loc(-s*0.458, 0, 0)
            self.masonic_compass_eye(lx, ly, lz, scale=s*2.6, rot_z=yaw - math.pi*0.5, relief_mat="timber_dark", eye_mat="brass_aged")

    def oak_barrel(self, cx, cy, z_base, rad=0.125, h=0.33):
        prof = [(rad*0.80, 0.0), (rad*0.96, h*0.24), (rad*1.02, h*0.50), (rad*0.96, h*0.76), (rad*0.80, h)]
        self.lathe("barrel_wood", cx, cy, z_base, prof, segs=12, smooth=True)
        for hz, hr in ((h*0.16, rad*0.94), (h*0.36, rad*1.01), (h*0.64, rad*1.01), (h*0.84, rad*0.94)):
            hoop = [(cx + math.cos(2*math.pi*i/12)*hr, cy + math.sin(2*math.pi*i/12)*hr, z_base + hz) for i in range(12)]
            self.tube("iron_forged", hoop, radius=0.008, segs=5, closed=True)
        self.cyl("timber_dark", cx, cy, z_base + h - 0.018, rad*0.74, rad*0.74, 0.016, segs=10)

    def coiled_rope(self, cx, cy, z_base, rad=0.12, turns=3):
        pts = []
        steps = turns * 12
        for i in range(steps + 1):
            t = i / steps
            a = t * turns * 2.0 * math.pi
            r = rad * (0.42 + 0.58 * t)
            pts.append((cx + math.cos(a)*r, cy + math.sin(a)*r, z_base + 0.016 + 0.014 * (1.0 - t)))
        self.tube("rope_hemp", pts, radius=0.015, segs=5)

    def mooring_ring(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir
        rot_z = math.atan2(oy, ox) + math.pi*0.5
        self.box("iron_forged", x + ox*0.015, y + oy*0.015, z, 0.12, 0.032, 0.12, rot=(0, 0, rot_z), bevel=0.004)
        self.cyl("iron_forged", x + ox*0.038, y + oy*0.038, z, 0.024, 0.024, 0.04, segs=8, rot=(math.pi*0.5, 0, rot_z))
        # Heavy hanging iron ring tilted slightly flush against quay wall
        r_cx, r_cy = x + ox*0.055, y + oy*0.055
        c, sn = math.cos(rot_z), math.sin(rot_z)
        pts = [(r_cx + math.cos(2*math.pi*i/12)*0.072*c, r_cy + math.cos(2*math.pi*i/12)*0.072*sn, z - 0.068 + math.sin(2*math.pi*i/12)*0.072) for i in range(12)]
        self.tube("iron_forged", pts, radius=0.014, segs=6, closed=True)

    def mooring_bollard(self, x, y, z_base):
        prof = [(0.085, 0.0), (0.082, 0.04), (0.052, 0.06), (0.048, 0.16), (0.068, 0.20), (0.062, 0.23)]
        self.lathe("iron_forged", x, y, z_base, prof, segs=10, smooth=True)
        self.box("iron_forged", x, y, z_base + 0.02, 0.19, 0.19, 0.04, bevel=0.006)

    def caged_lantern(self, x, y, z, out_dir=(0, -1)):
        ox, oy = out_dir[0]*0.06, out_dir[1]*0.06
        self.box("iron_forged", x, y, z, 0.045, 0.032, 0.11, bevel=0.004)
        lx, ly = x + ox, y + oy
        self.cyl("lantern_glow", lx, ly, z, 0.036, 0.042, 0.115, segs=8, smooth=True)
        self.cyl("iron_forged",  lx, ly, z + 0.068, 0.056, 0.016, 0.038, segs=8)
        self.cyl("iron_forged",  lx, ly, z - 0.064, 0.046, 0.018, 0.026, segs=8)
        # Protective brass/iron wire cage bars
        for i in range(4):
            a = i * math.pi * 0.5 + math.pi * 0.25
            self.tube("iron_forged", [(lx + math.cos(a)*0.048, ly + math.sin(a)*0.048, z - 0.058),
                                      (lx + math.cos(a)*0.048, ly + math.sin(a)*0.048, z + 0.058)], radius=0.005, segs=4)

    def z_door(self, cx, cy, cz, w, h, thickness=0.045, frame_mat="timber_dark", panel_mat="timber_weathered"):
        self.box(panel_mat, cx, cy, cz, w, thickness, h, bevel=0.004)
        ft = 0.052
        for sx in (-1.0, 1.0):
            self.box(frame_mat, cx + sx*(w*0.5 - ft*0.5), cy - 0.010, cz, ft, thickness + 0.018, h, bevel=0.004)
        for sz in (-1.0, 1.0):
            self.box(frame_mat, cx, cy - 0.010, cz + sz*(h*0.5 - ft*0.5), w, thickness + 0.018, ft, bevel=0.004)
        self.box(frame_mat, cx, cy - 0.010, cz, w, thickness + 0.018, ft*0.85, bevel=0.003)
        # Z diagonal braces
        for dz_b, ang_b in ((-h*0.24, 0.64), (h*0.24, -0.64)):
            self.box(frame_mat, cx, cy - 0.012, cz + dz_b, w*0.92, thickness + 0.014, ft*0.72, rot=(0, ang_b, 0), bevel=0.003)


# ---------------------------------------------------------------------------
# 3. Build Exact 1:1 Harbor Warehouse Architecture (2x2 Tile Footprint!)
# ---------------------------------------------------------------------------
def build_warehouse_geometry(mats):
    hb = HeroBuilder(mats)
    rng = random.Random(1912)

    # =========================================================================
    # A. HARBOR STONE QUAY PLINTH (2x2: X, Y in [-1.96, +1.96], Z = 0..0.44)
    # Clean U-shaped notch along front edge (X in [-0.76, +0.04], Y in [-1.96, -1.10])
    # leaves the sloped cobble loading ramp 100% OPEN!
    # =========================================================================
    # Rear main slab (Y in [-1.10, +1.96])
    hb.box("granite_moss",   0.0,  0.43, 0.055, 3.92, 3.06, 0.11, bevel=0.014)
    hb.box("granite_plinth", 0.0,  0.43, 0.245, 3.84, 2.98, 0.31, bevel=0.014)
    hb.box("granite_carved", 0.0,  0.43, 0.415, 3.90, 3.04, 0.05, bevel=0.010)
    # Front-left wing (X in [-1.96, -0.76], Y in [-1.96, -1.10])
    hb.box("granite_moss",   -1.36, -1.53, 0.055, 1.20, 0.86, 0.11, bevel=0.012)
    hb.box("granite_plinth", -1.36, -1.53, 0.245, 1.16, 0.82, 0.31, bevel=0.012)
    hb.box("granite_carved", -1.36, -1.53, 0.415, 1.18, 0.84, 0.05, bevel=0.008)
    # Front-right wing (X in [+0.04, +1.96], Y in [-1.96, -1.10])
    hb.box("granite_moss",    1.00, -1.53, 0.055, 1.92, 0.86, 0.11, bevel=0.012)
    hb.box("granite_plinth",  1.00, -1.53, 0.245, 1.88, 0.82, 0.31, bevel=0.012)
    hb.box("granite_carved",  1.00, -1.53, 0.415, 1.90, 0.84, 0.05, bevel=0.008)

    # Staggered beveled ashlar blocks wrapping exposed quay walls
    def ashlar_run(x0, y0, x1, y1, axis, n_sign):
        length = abs((x1 - x0) if axis == 'X' else (y1 - y0))
        n = max(2, int(round(length / 0.40)))
        bl = length / n
        for row in (0, 1):
            rz = 0.16 + row * 0.17
            for i in range(n):
                tm = (i + 0.5) / n
                bump = rng.uniform(-0.008, 0.014)
                mk = "granite_carved" if (i + row) % 3 == 0 else "granite_plinth"
                if axis == 'X':
                    hb.box(mk, x0 + tm*(x1-x0), y0 + n_sign*bump, rz, bl - 0.014, 0.072, 0.155, bevel=0.008)
                else:
                    hb.box(mk, x0 + n_sign*bump, y0 + tm*(y1-y0), rz, 0.072, bl - 0.014, 0.155, bevel=0.008)

    ashlar_run(-1.90, -1.90, -0.78, -1.90, 'X', -1.0)
    ashlar_run( 0.06, -1.90,  1.90, -1.90, 'X', -1.0)
    ashlar_run(-1.90,  1.90,  1.90,  1.90, 'X', +1.0)
    ashlar_run(-1.90, -1.90, -1.90,  1.90, 'Y', -1.0)
    ashlar_run( 1.90, -1.90,  1.90,  1.90, 'Y', +1.0)

    # Flagstone Deck Paving Tiles (skipping open loading ramp notch!)
    for ix in range(10):
        for iy in range(10):
            fx = -1.71 + ix * 0.38
            fy = -1.71 + iy * 0.38
            if -0.84 <= fx <= 0.12 and fy < -1.08:
                continue
            hb.box("granite_paving" if (ix + iy) % 2 == 0 else "granite_plinth",
                   fx, fy, 0.442, 0.358, 0.358, 0.018, bevel=0.005)

    # BREAKOUT 01: OPEN SLOPED COBBLE LOADING RAMP (X in [-0.74, +0.02], Y = -1.96..-1.10, Z = 0 -> 0.44!)
    rx_c = -0.36
    rw = 0.76
    ry0, ry1 = -1.96, -1.10
    rlen = math.hypot(ry1 - ry0, 0.44)
    rpitch = math.atan2(0.44, ry1 - ry0)
    # Solid sloped stone wedge underneath ramp surface
    hb.tri_prism("granite_plinth", (ry0, 0.0), (ry1, 0.0), (ry1, 0.42), depth=rw, center=rx_c, axis='X')
    # Staggered beveled cobble slabs along the ramp slope
    for ir in range(6):
        t0 = ir / 6.0
        t1 = (ir + 1) / 6.0
        tm = 0.5 * (t0 + t1)
        sy = ry0 + tm * (ry1 - ry0)
        sz = tm * 0.44 - 0.01
        for ic in range(3):
            cx_s = rx_c - 0.24 + ic * 0.24 + (0.04 if ir % 2 == 0 else -0.04) * 0.2
            hb.box("granite_paving" if (ir + ic) % 2 == 0 else "granite_carved",
                   cx_s, sy, sz, 0.225, rlen/6.0 - 0.016, 0.055, rot=(rpitch, 0, 0), bevel=0.007)
    # Raised granite ramp curb cheeks flanking left & right of ramp
    for sgn in (-1.0, 1.0):
        cx_k = rx_c + sgn * (rw*0.5 + 0.045)
        hb.box("granite_carved", cx_k, 0.5*(ry0+ry1), 0.22, 0.09, 0.88, 0.44, bevel=0.008)
    # Weathered timber transition apron planks at top lip of ramp
    for ip in range(2):
        hb.box("timber_weathered", rx_c, -1.12 + ip*0.09, 0.445, rw + 0.04, 0.08, 0.022, bevel=0.003)

    # Vertical Timber Fender Pilings, Hanging Cast-Iron Mooring Rings & Deck Bollards!
    for (px_p, py_p, is_x) in (
        (-1.82, -1.97, True), (-0.88, -1.97, True), (0.18, -1.97, True), (1.16, -1.97, True), (1.84, -1.97, True),
        (-1.97, -1.10, False), (-1.97, 0.25, False), (-1.97, 1.55, False),
        ( 1.97, -0.80, False), ( 1.97, 0.80, False),
    ):
        hb.box("timber_dark", px_p, py_p, 0.22, 0.11 if is_x else 0.08, 0.08 if is_x else 0.11, 0.44, bevel=0.008)
        hb.box("iron_forged", px_p, py_p, 0.36, 0.125 if is_x else 0.092, 0.092 if is_x else 0.125, 0.026, bevel=0.003)
    hb.mooring_ring(-1.35, -1.95, 0.24, out_dir=(0, -1))
    hb.mooring_ring( 0.68, -1.95, 0.24, out_dir=(0, -1))
    hb.mooring_ring( 1.50, -1.95, 0.24, out_dir=(0, -1))
    hb.mooring_ring(-1.95, -0.45, 0.24, out_dir=(-1, 0))
    hb.mooring_ring(-1.95,  0.90, 0.24, out_dir=(-1, 0))
    hb.mooring_bollard(-1.60, -1.66, 0.44)
    hb.mooring_bollard( 0.72, -1.68, 0.44)

    # =========================================================================
    # B. TWO-LEVEL STONE & TIMBER WAREHOUSE (X in [-1.42, +1.42], Y in [-0.68, +1.56])
    # =========================================================================
    by_c = 0.44
    bw, bd = 2.84, 2.24
    fy, ry = by_c - bd*0.5, by_c + bd*0.5   # fy = -0.68, ry = +1.56
    lx, rx = -bw*0.5, bw*0.5                 # lx = -1.42, rx = +1.42
    wt = 0.22

    # 1. Lower Granite Masonry Story (Z = 0.44..1.50) — TRUE OPEN INTERIOR CARGO BAY!
    # Left front pier, right front pier, upper doorway lintel (leaves X in [-0.46, +0.46], Z=0.44..1.28 wide OPEN!)
    hb.box("granite_plinth", -0.94, fy + wt*0.5, 0.97, 0.96, wt, 1.06, bevel=0.012)
    hb.box("granite_plinth",  0.94, fy + wt*0.5, 0.97, 0.96, wt, 1.06, bevel=0.012)
    hb.box("granite_plinth",  0.00, fy + wt*0.5, 1.39, 0.96, wt, 0.22, bevel=0.010)
    # Stone doorway jambs & heavy lintel beam
    for sgn in (-1.0, 1.0):
        hb.box("granite_carved", sgn*0.49, fy - 0.01, 0.86, 0.09, 0.26, 0.86, bevel=0.007)
    hb.box("timber_dark", 0.0, fy - 0.02, 1.29, 1.12, 0.28, 0.09, bevel=0.007)
    # Left, Right & Rear masonry walls
    hb.box("granite_plinth", lx + wt*0.5, by_c, 0.97, wt, bd, 1.06, bevel=0.012)
    hb.box("granite_plinth", rx - wt*0.5, by_c, 0.97, wt, bd, 1.06, bevel=0.012)
    hb.box("granite_plinth", 0.0, ry - wt*0.5, 0.97, bw, wt, 1.06, bevel=0.012)
    # Subtle ashlar belt cap at timber transition
    hb.box("granite_carved", 0.0, by_c, 1.50, bw + 0.08, bd + 0.08, 0.06, bevel=0.008)

    # Interior Cargo Bay Floor, Shadowed Timber Back Wall, Hanging Cage Lamp & Stacked Wooden Crates!
    hb.box("timber_dark",      0.0, -0.05, 0.455, 2.38, 1.18, 0.03, bevel=0.003)
    hb.box("timber_weathered", 0.0,  0.48, 0.94,  2.38, 0.06, 0.98, bevel=0.004)
    hb.wooden_crate(-0.24,  0.14, 0.46, size=0.30, yaw=0.08)
    hb.wooden_crate( 0.16,  0.18, 0.46, size=0.30, yaw=-0.12)
    hb.wooden_crate( 0.12,  0.16, 0.76, size=0.26, yaw=0.14)
    hb.wooden_crate(-0.22,  0.14, 0.76, size=0.24, yaw=-0.06)
    # Interior hanging cage lamp just inside doorway ceiling (clearly visible above stacked crates!)
    hb.tube("iron_forged", [(0.0, -0.22, 1.48), (0.0, -0.22, 1.18)], radius=0.008, segs=5)
    hb.cyl("lantern_glow", 0.0, -0.22, 1.13, 0.036, 0.044, 0.10, segs=8)
    hb.cyl("iron_forged",  0.0, -0.22, 1.19, 0.056, 0.016, 0.032, segs=8)

    # Alternating Beveled Granite Corner Quoins on all 4 vertical stone corners!
    for sx_q, x_e in ((-1.0, lx), (1.0, rx)):
        for sy_q, y_e in ((-1.0, fy), (1.0, ry)):
            for rq in range(5):
                qz = 0.56 + rq * 0.20
                qx = 0.22 if rq % 2 == 0 else 0.14
                qy = 0.14 if rq % 2 == 0 else 0.22
                is_hero = (sx_q < 0 and sy_q < 0 and rq == 2)  # Z = 0.96 hero Breakout 03 quoin!
                if is_hero:
                    qx, qy = 0.26, 0.26
                hb.box("granite_carved", x_e - sx_q*qx*0.26, y_e - sy_q*qy*0.26, qz, qx, qy, 0.185, bevel=0.008)

    # BREAKOUT 03 HERO CARVED MASONRY QUOIN (front-left corner X=-1.42, Y=-0.68, Z=0.96, UNOBSTRUCTED!)
    hb.masonic_compass_eye(-1.35, -0.752, 0.96, scale=0.62, rot_z=0.0, relief_mat="carved_recess", eye_mat="brass_aged")
    hb.masonic_compass_eye(-1.492, -0.61, 0.96, scale=0.62, rot_z=-math.pi*0.5, relief_mat="carved_recess", eye_mat="brass_aged")

    # 2. Upper Weathered Vertical-Plank Timber Gable & Loft (Z = 1.50..2.74)
    z_eave, z_ridge = 1.52, 2.74
    hb.tri_prism("timber_weathered", (-bw*0.5, z_eave), (bw*0.5, z_eave), (0.0, z_ridge), depth=bd - 0.04, center=by_c, axis='Y')
    # Vertical plank battens along front & rear gables
    for ix_b in range(11):
        bx = -1.24 + ix_b * (2.48 / 10.0)
        bh_g = (z_ridge - z_eave) * max(0.05, 1.0 - abs(bx)/(bw*0.5))
        for sy_b in (fy + 0.015, ry - 0.015):
            hb.box("timber_dark", bx, sy_b, z_eave + bh_g*0.5, 0.022, 0.026, bh_g - 0.04, bevel=0.003)
    # Heavy dark half-timber framing beams on front & rear gables
    for sy_f in (fy + 0.005, ry - 0.005):
        hb.box("timber_dark", 0.0, sy_f, z_eave + 0.03, bw + 0.06, 0.07, 0.08, bevel=0.006)
        hb.box("timber_dark", 0.0, sy_f, 2.24, 1.24, 0.06, 0.075, bevel=0.005)
        for sx_p in (-0.42, 0.42):
            hb.box("timber_dark", sx_p, sy_f, 1.90, 0.075, 0.065, 0.72, bevel=0.005)
        for sgn in (-1.0, 1.0):
            hb.box("timber_dark", sgn*0.72, sy_f, 1.88, 0.72, 0.055, 0.06, rot=(0, sgn*0.52, 0), bevel=0.004)
    # Double Z-Braced Timber Loft Doors centered on front gable!
    hb.z_door(-0.19, fy - 0.015, 1.90, 0.36, 0.64, thickness=0.042)
    hb.z_door( 0.19, fy - 0.015, 1.90, 0.36, 0.64, thickness=0.042)
    for sgn in (-1.0, 1.0):
        hb.sphere("iron_forged", sgn*0.045, fy - 0.055, 1.88, 0.018, sy=0.6, segs=8, rings=5)
        for hz_h in (1.72, 2.08):
            hb.box("iron_forged", sgn*0.32, fy - 0.052, hz_h, 0.11, 0.012, 0.022, bevel=0.002)

    # 3. Pitched Standing-Seam Oxidized Verdigris-Copper Roof (Ridge along Y-axis!)
    roof_hw = 1.66
    roof_y0, roof_y1 = fy - 0.28, ry + 0.26
    roof_yc = 0.5 * (roof_y0 + roof_y1)
    roof_len_y = roof_y1 - roof_y0
    slope_len = math.hypot(roof_hw, z_ridge - z_eave)
    slope_ang = math.atan2(z_ridge - z_eave, roof_hw)
    for sgn in (-1.0, 1.0):
        cx_r = sgn * roof_hw * 0.5
        cz_r = 0.5 * (z_eave + z_ridge) + 0.03
        hb.box("verdigris_copper", cx_r, roof_yc, cz_r, slope_len + 0.08, roof_len_y, 0.065, rot=(0, sgn*slope_ang, 0), bevel=0.008)
        # Raised standing-seam copper ribs running down each roof slope!
        for ir in range(9):
            ry_rib = roof_y0 + 0.08 + ir * ((roof_len_y - 0.16) / 8.0)
            p_top = (0.0, ry_rib, z_ridge + 0.068)
            p_bot = (sgn * (roof_hw + 0.02), ry_rib, z_eave + 0.038)
            hb.tube("verdigris_copper", [p_top, p_bot], radius=0.018, segs=5)
        # Thick dark timber bargeboards front & back + copper eave gutters
        for by_b in (roof_y0 + 0.02, roof_y1 - 0.02):
            hb.box("timber_dark", cx_r, by_b, cz_r - 0.02, slope_len + 0.14, 0.065, 0.12, rot=(0, sgn*slope_ang, 0), bevel=0.006)
        hb.cyl("verdigris_copper", sgn*(roof_hw + 0.03), roof_yc, z_eave - 0.01, 0.038, 0.038, roof_len_y, segs=8, rot=(math.pi*0.5, 0, 0))
        # Exposed dark timber rafter tails along eaves
        for it in range(9):
            ty_t = roof_y0 + 0.12 + it * ((roof_len_y - 0.24) / 8.0)
            hb.box("timber_dark", sgn*(roof_hw - 0.10), ty_t, z_eave + 0.04, 0.28, 0.048, 0.055, rot=(0, sgn*slope_ang, 0), bevel=0.004)
    # Heavy oxidized copper ridge cap
    hb.tube("verdigris_copper", [(0.0, roof_y0 - 0.02, z_ridge + 0.085), (0.0, roof_y1 + 0.02, z_ridge + 0.085)], radius=0.046, segs=8)
    # Corner oxidized copper rainwater downspout set cleanly BEHIND the front-left corner quoins (zero relief overlap!)
    hb.cyl("verdigris_copper", -1.45, -0.34, 0.96, 0.026, 0.026, 1.04, segs=8)
    hb.tube("verdigris_copper", [(-1.66, -0.34, 1.50), (-1.45, -0.34, 1.44)], radius=0.026, segs=7)
    for zb_s in (0.62, 1.08, 1.42):
        hb.box("iron_forged", -1.44, -0.34, zb_s, 0.054, 0.054, 0.020, bevel=0.002)
    # Weathered Iron/Copper Stove Chimney Flue with Conical Rain Cap on upper-left rear slope!
    hb.box("iron_forged", -0.82, 0.78, 2.16, 0.22, 0.22, 0.14, bevel=0.006)
    hb.cyl("iron_forged", -0.82, 0.78, 2.58, 0.068, 0.060, 0.78, segs=10)
    hb.cyl("verdigris_copper", -0.82, 0.78, 2.98, 0.072, 0.072, 0.06, segs=10)
    hb.cyl("iron_forged", -0.82, 0.78, 3.06, 0.115, 0.012, 0.08, segs=10)

    # =========================================================================
    # C. BREAKOUT 01: SLIDING BARN DOORS, LANTERNS & HARBOR CARGO PROPS!
    # =========================================================================
    # Overhead forged-iron sliding door track rail + twin slid-open Z-braced barn doors
    hb.box("iron_forged", 0.0, fy - 0.085, 1.32, 2.38, 0.032, 0.038, bevel=0.003)
    for sgn in (-1.0, 1.0):
        dx = sgn * 0.78
        hb.z_door(dx, fy - 0.062, 0.86, 0.62, 0.82, thickness=0.044)
        for rx_t in (-0.20, 0.20):
            hb.box("iron_forged", dx + rx_t, fy - 0.095, 1.28, 0.028, 0.022, 0.14, bevel=0.002)
            hb.cyl("iron_forged", dx + rx_t, fy - 0.105, 1.34, 0.030, 0.030, 0.022, segs=10, rot=(math.pi*0.5, 0, 0))
    # Twin warm amber caged iron bulkhead lanterns flanking doors
    hb.caged_lantern(-1.22, fy - 0.02, 1.12, out_dir=(0, -1))
    hb.caged_lantern( 1.22, fy - 0.02, 1.12, out_dir=(0, -1))

    # 2-Wheel Iron Hand Truck leaning by left sliding barn door!
    hx, hy = -0.58, fy - 0.22
    for sx_h in (-0.065, 0.065):
        hb.tube("iron_forged", [(hx + sx_h, hy - 0.06, 0.46), (hx + sx_h, hy + 0.09, 0.86)], radius=0.010, segs=5)
    for hz_t in (0.56, 0.68, 0.80):
        f_t = (hz_t - 0.46) / 0.40
        hb.tube("iron_forged", [(hx - 0.065, hy - 0.06 + 0.15*f_t, hz_t), (hx + 0.065, hy - 0.06 + 0.15*f_t, hz_t)], radius=0.008, segs=5)
    hb.box("iron_forged", hx, hy - 0.11, 0.46, 0.15, 0.11, 0.016, bevel=0.002)
    for sx_w in (-0.09, 0.09):
        hb.cyl("iron_forged", hx + sx_w, hy - 0.02, 0.50, 0.056, 0.056, 0.022, segs=10, rot=(0, math.pi*0.5, 0))

    # BREAKOUT 03 HERO STENCILED OCCULT CRATE (angled cleanly on front-left quay deck!)
    hb.wooden_crate(-0.98, -1.04, 0.44, size=0.30, yaw=0.22, with_occult=True)
    # Additional cargo crates stacked cleanly along left side wall (well behind hero corner quoin!)
    hb.wooden_crate(-1.66,  0.42, 0.44, size=0.30, yaw=0.08)
    hb.wooden_crate(-1.64,  0.76, 0.44, size=0.30, yaw=-0.10)
    hb.wooden_crate(-1.65,  0.58, 0.74, size=0.28, yaw=0.14)
    hb.wooden_crate(-1.64,  1.10, 0.44, size=0.28, yaw=0.05)

    # Staved Oak Barrels with Iron Hoops
    hb.oak_barrel(-1.32, -1.04, 0.44, rad=0.115, h=0.30)  # stays below Z=0.74, clear of hero quoin Z=0.96!
    hb.oak_barrel(-1.62, -0.10, 0.44, rad=0.125, h=0.34)
    hb.oak_barrel( 1.04, -0.96, 0.44, rad=0.120, h=0.33)

    # Draped Canvas Tarpaulin over cargo crate right of doorway (clean sloped cloth folds!)
    hb.wooden_crate(0.68, -0.98, 0.44, size=0.30, yaw=-0.08)
    hb.box("canvas_tarp", 0.68, -0.98, 0.65, 0.34, 0.34, 0.22, rot=(0.01, -0.01, -0.08), bevel=0.038, segs=2, smooth=True)
    hb.box("canvas_tarp", 0.68, -1.14, 0.56, 0.32, 0.028, 0.16, rot=(0.10, 0, -0.08), bevel=0.010, segs=1, smooth=True)
    hb.box("canvas_tarp", 0.52, -0.98, 0.57, 0.028, 0.31, 0.15, rot=(0, -0.10, -0.08), bevel=0.010, segs=1, smooth=True)

    # Coiled Hemp Dock Ropes
    hb.coiled_rope(-1.66, -0.58, 0.44, rad=0.115, turns=3)
    hb.coiled_rope(-1.62,  0.14, 0.44, rad=0.105, turns=3)
    hb.coiled_rope( 0.36, -0.94, 0.44, rad=0.110, turns=3)

    # Slatted Wooden Shipping Pallet on Front-Right Quay Deck
    px_pal, py_pal = 1.46, -1.26
    for ir in range(3):
        hb.box("crate_wood", px_pal, py_pal - 0.18 + ir*0.18, 0.465, 0.44, 0.05, 0.05, bevel=0.003)
    for is_p in range(5):
        hb.box("crate_wood", px_pal - 0.18 + is_p*0.09, py_pal, 0.502, 0.072, 0.44, 0.024, bevel=0.003)

    # =========================================================================
    # D. BREAKOUT 02: GABLE HOIST BOOM, IRON PULLEY SHEAVE, ROPES & S-HOOK!
    # =========================================================================
    hb.box("timber_dark", 0.0, -0.96, 2.48, 0.11, 0.72, 0.11, bevel=0.008)
    hb.box("timber_dark", 0.0, -0.82, 2.34, 0.09, 0.42, 0.09, rot=(-0.78, 0, 0), bevel=0.006)
    hb.box("iron_forged", 0.0, -1.24, 2.48, 0.132, 0.075, 0.132, bevel=0.005)
    # Suspended Pulley Sheave Block
    hb.tube("iron_forged", [(0.0, -1.24, 2.43), (0.0, -1.24, 2.33)], radius=0.012, segs=5)
    sheave = [(0.0, -1.24 + math.cos(2*math.pi*i/12)*0.078, 2.24 + math.sin(2*math.pi*i/12)*0.078) for i in range(12)]
    hb.tube("iron_forged", sheave, radius=0.016, segs=6, closed=True)
    hb.cyl("iron_forged", 0.0, -1.24, 2.24, 0.068, 0.068, 0.026, segs=10, rot=(0, math.pi*0.5, 0))
    for sx_sh in (-0.026, 0.026):
        hb.box("iron_forged", sx_sh, -1.24, 2.24, 0.012, 0.075, 0.21, bevel=0.002)
    # Taut Descending Hemp Hoist Ropes + Sculpted 3D Forged-Iron S-Hook!
    hb.tube("rope_hemp", [(0.0, -1.168, 2.24), (0.0, -1.215, 1.88)], radius=0.0085, segs=6)
    hb.tube("rope_hemp", [(0.0, -1.312, 2.24), (0.0, -1.265, 1.88)], radius=0.0085, segs=6)
    hb.tube("rope_hemp", [(0.0, -1.24,  2.14), (0.0, -1.24,  1.84)], radius=0.010, segs=6)
    hb.box("iron_forged", 0.0, -1.24, 1.87, 0.042, 0.072, 0.026, bevel=0.004)  # hoist line knot collar!
    hook_pts = [
        (0.0, -1.24, 1.85), (0.0, -1.24, 1.79), (0.0, -1.275, 1.75),
        (0.0, -1.275, 1.70), (0.0, -1.24, 1.675), (0.0, -1.205, 1.70),
        (0.0, -1.20, 1.735),
    ]
    hb.tube("iron_forged", hook_pts, radius=lambda t: 0.014 * (1.0 - 0.35*t), segs=6)

    mesh = bpy.data.meshes.new("Warehouse_Hero_Mesh")
    bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh)
    hb.bm.free()
    for mk in hb.mat_list:
        mesh.materials.append(mats[mk])

    obj = bpy.data.objects.new("Warehouse_Hero", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


# ---------------------------------------------------------------------------
# 4. Smart UV Unwrap + Fast 2K Cycles PBR Bake + Export .babylon / .glb / Renders
# ---------------------------------------------------------------------------
def bake_and_export_warehouse(obj, mats, tex_size=2048):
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
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0022, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"Warehouse UV Smart Project done in {time.time()-t0:.2f}s (polys={len(obj.data.polygons)}, verts={len(obj.data.vertices)})")

    ao_size = tex_size // 2
    img_target = bpy.data.images.new("WarehouseBakeScratch", tex_size, tex_size, alpha=False, float_buffer=True)
    img_ao = bpy.data.images.new("WarehouseBakeAO", ao_size, ao_size, alpha=False, float_buffer=True)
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

    ao_nodes = {}
    for mk, m in mats.items():
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao_n.samples = 6
        ao_n.only_local = True
        ao_n.inputs['Distance'].default_value = 0.95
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

    ao_curve = 0.18 + 0.82 * np.power(ao_val, 1.50)
    albedo_lin = np.clip(base_lin[:, :, :3] * ao_curve, 0.0, 1.0)
    albedo_srgb = np.clip(np.power(albedo_lin, 1.0 / 2.02) * 0.86, 0.0, 0.87)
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

    p_albedo = save_clean_webp(albedo_out, "warehouse-albedo.webp",   quality=92)
    p_normal = save_clean_webp(norm_out,   "warehouse-normal.webp",   quality=96)
    p_spec   = save_clean_webp(spec_out,   "warehouse-spec.webp",     quality=88)
    p_emiss  = save_clean_webp(em_out,     "warehouse-emissive.webp", quality=88)

    for mk, n in img_nodes.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(img_target)
    bpy.data.images.remove(img_ao)

    # Apply baked material & render transparent icon + hero preview + 3 macro breakout close-ups!
    baked_mat = bpy.data.materials.new("Warehouse_Baked_PBR")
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

    add_l("Studio_Sun",  'SUN',  3.5, (1.00, 0.93, 0.82), (6.5, -7.5, 8.5), (48, 12, 34))
    add_l("Studio_Fill", 'AREA', 240.0, (0.70, 0.82, 0.95), (-6.8, -4.2, 5.5), (60, 0, -64), size=6.0)
    add_l("Studio_Rim",  'AREA', 190.0, (1.00, 0.84, 0.64), (2.8, 6.5, 4.8),  (118, 0, 15), size=5.0)
    world = bpy.data.worlds.new("MoodyCoastalStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.11, 0.15, 1.0)
        bg.inputs[1].default_value = 0.68

    min_v = [min((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v = [max((obj.matrix_world @ v.co)[i] for v in obj.data.vertices) for i in range(3)]

    engine_items = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_items else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cam_data = bpy.data.cameras.new("WarehouseCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 5.45
    cam_obj = bpy.data.objects.new("WarehouseCam", cam_data)
    col.objects.link(cam_obj)
    icon_center = Vector(((min_v[0]+max_v[0])*0.5, (min_v[1]+max_v[1])*0.5, (min_v[2]+max_v[2])*0.46))
    cam_pos = icon_center + Vector((-6.0, -7.2, 5.0)).normalized() * 12.0
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (icon_center - cam_pos).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    render_ov = {"scene": scene}
    if win:
        render_ov["window"] = win

    # 1. Transparent 320x320 catalog icon
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    icon_path = os.path.join(ICONS_DIR, "icon-warehouse.png")
    scene.render.filepath = icon_path
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 2. Hero 3/4 Preview matching warehouse-spec.jpg angle!
    cam_data.type = 'PERSP'
    cam_data.lens = 38.0
    cam_obj.location = Vector((-4.85, -5.65, 3.85))
    cam_obj.rotation_euler = (Vector((0.0, 0.08, 1.32)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "warehouse_hero_preview.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 3. Breakout 01 Macro Close-Up (Open Cobble Loading Ramp, Open Cargo Bay, Sliding Doors & Props!)
    cam_data.lens = 42.0
    cam_obj.location = Vector((-1.45, -3.75, 1.55))
    cam_obj.rotation_euler = (Vector((-0.08, -0.78, 0.72)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.filepath = os.path.join(BLENDER_DIR, "warehouse_ramp_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 4. Breakout 02 Macro Close-Up (Gable Hoist Boom, Iron Pulley Sheave, Ropes & S-Hook!)
    cam_data.lens = 48.0
    cam_obj.location = Vector((-1.65, -2.95, 2.55))
    cam_obj.rotation_euler = (Vector((0.0, -0.92, 2.15)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "warehouse_hoist_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    # 5. Breakout 03 Macro Close-Up (Stenciled Occult Crate & Carved Corner Granite Quoin!)
    cam_data.lens = 50.0
    cam_obj.location = Vector((-2.35, -2.30, 1.15))
    cam_obj.rotation_euler = (Vector((-1.22, -0.82, 0.80)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(BLENDER_DIR, "warehouse_occult_closeup.png")
    with bpy.context.temp_override(**render_ov):
        bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)

    blend_path = os.path.join(BLENDER_DIR, "warehouse.blend")
    glb_path   = os.path.join(BLENDER_DIR, "warehouse.glb")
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
            "name": "warehouse_baked_hero", "id": "warehouse_baked_hero", "uniqueId": 4801,
            "ambient": [0.0, 0.0, 0.0],
            "diffuse": [0.74, 0.72, 0.70],
            "specular": [0.85, 0.85, 0.85],
            "emissive": [1.0, 0.88, 0.72],
            "specularPower": 36,
            "alpha": 1.0,
            "backFaceCulling": True,
            "useVertexColors": False,
            "maxSimultaneousLights": 8,
            "invertNormalMapX": False,
            "invertNormalMapY": False,
            "diffuseTexture":  tex_slot("warehouse-albedo.webp",   level=1.0),
            "bumpTexture":     tex_slot("warehouse-normal.webp",   level=0.90),
            "specularTexture": tex_slot("warehouse-spec.webp",     level=1.0),
            "emissiveTexture": tex_slot("warehouse-emissive.webp", level=1.0),
        }],
        "meshes": [{
            "name": "warehouse_hero_baked", "id": "warehouse_hero_baked", "uniqueId": 4802, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "warehouse_baked_hero", "materialUniqueId": 4801,
            "positions": positions, "normals": normals, "uvs": uvs, "indices": indices,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(positions)//3, "indexStart": 0, "indexCount": len(indices)}],
        }],
        "lights": [], "cameras": [],
    }
    babylon_path = os.path.join(MODELS_DIR, "warehouse.babylon")
    with open(babylon_path, 'w', encoding='utf-8') as f:
        json.dump(babylon_data, f, separators=(',', ':'))

    print(f"[HERO WAREHOUSE v2 (1:1 Concept) -> warehouse.babylon] draw_calls=1, verts={len(positions)//3}, tris={len(indices)//3}, "
          f"babylon={os.path.getsize(babylon_path)}B, glb={os.path.getsize(glb_path)}B, "
          f"icon={os.path.getsize(icon_path)}B, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    obj = build_warehouse_geometry(mats)
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _weathering_foliage import apply_island_weathering
    apply_island_weathering(obj, mats, "warehouse")
    bake_and_export_warehouse(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
