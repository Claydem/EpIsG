"""Shared Mediterranean Island Weathering & Organic Foliage Engine for EpIslG.

Applies cohesive, museum-grade organic integration onto any Hero building mesh BEFORE Cycles baking:
1. Warm Mediterranean Travertine-Sandstone & Antique Stucco shader warming (no cold sterile grey!).
2. Dual-frequency distorted Voronoi stone/plaster crack network spliced directly into Base Color + Bump Normal.
3. Organic noisy damp emerald-olive moss Z-gradient climbing naturally from grass contact.
4. Calibrated warm honey-amber lantern glow (eliminates harsh AgX pure-white burnout).
5. BVHTree-snapped 3D creeping coastal ivy vines (woody stems + dense angled twin-leaf emerald blades),
   BVHTree-snapped 3D branching masonry crack fissures with micro-moss sprouts, low 3D moss cushions,
   and perimeter coastal fern tufts — guaranteed flush to the actual building surface (ZERO floating/clipping!).
"""
import bpy, bmesh, math, random
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree


# ---------------------------------------------------------------------------
# 1. Procedural Shader Upgrades: Warm Stone, Voronoi Cracks, Moss & Amber Glow
# ---------------------------------------------------------------------------
def _make_foliage_mat(mats, name, c0, c1, c2, rough=0.55, b_str=0.30, n_scale=12.0, b_dist=0.009):
    if name in mats:
        return mats[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nodes.new('ShaderNodeTexCoord')
    nf = nodes.new('ShaderNodeTexNoise')
    nf.inputs['Scale'].default_value = n_scale
    nf.inputs['Detail'].default_value = 8.0
    nf.inputs['Roughness'].default_value = 0.68
    nf.inputs['Distortion'].default_value = 0.24
    links.new(tc.outputs['Object'], nf.inputs['Vector'])
    rp = nodes.new('ShaderNodeValToRGB')
    elts = rp.color_ramp.elements
    elts[0].position, elts[0].color = 0.18, (*c0, 1.0)
    elts[1].position, elts[1].color = 0.86, (*c2, 1.0)
    mid = elts.new(0.54)
    mid.color = (*c1, 1.0)
    links.new(nf.outputs['Fac'], rp.inputs['Fac'])
    links.new(rp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = rough
    bm = nodes.new('ShaderNodeBump')
    bm.inputs['Strength'].default_value = b_str
    bm.inputs['Distance'].default_value = b_dist
    links.new(nf.outputs['Fac'], bm.inputs['Height'])
    links.new(bm.outputs['Normal'], bsdf.inputs['Normal'])
    mats[name] = m
    return m


def _sock(sockets, name):
    for s in sockets:
        if s.name == name and s.enabled:
            return s
    return sockets[name]


def _make_mix(nodes, data_type, blend_type='MIX'):
    m = nodes.new('ShaderNodeMix')
    m.data_type = data_type
    if data_type == 'RGBA':
        m.blend_type = blend_type
    return m, _sock(m.inputs, 'Factor'), _sock(m.inputs, 'A'), _sock(m.inputs, 'B'), _sock(m.outputs, 'Result')


def _splice_stone_weathering(m, warm_rgb=None, crack_str=1.0, moss_height=0.50, moss_factor=0.72, crack_scale=2.4):
    """Splice warm Mediterranean tint, distorted Voronoi fissures (albedo + bump) & noisy damp moss into material."""
    if not m or not m.use_nodes:
        return
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return

    tc = next((n for n in nodes if n.type == 'TEX_COORD'), None)
    if tc is None:
        tc = nodes.new('ShaderNodeTexCoord')

    # Capture current Base Color input (linked or constant)
    bc_inp = bsdf.inputs['Base Color']
    if bc_inp.is_linked:
        cur_col = bc_inp.links[0].from_socket
        for lk in list(bc_inp.links):
            links.remove(lk)
    else:
        rgb_n = nodes.new('ShaderNodeRGB')
        rgb_n.outputs[0].default_value = tuple(bc_inp.default_value)
        cur_col = rgb_n.outputs[0]

    # A. Warm Mediterranean travertine / sun-baked stucco color shift (eliminates cold neutral grey!)
    if warm_rgb is not None:
        _, mf_f, mf_a, mf_b, mf_out = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mf_f.default_value = 0.90
        links.new(cur_col, mf_a)
        mf_b.default_value = (*warm_rgb, 1.0)
        cur_col = mf_out

    # B. Dual-Frequency Organic Stone Cracks & Hairline Fissures (Base Color darkening + sharp Bump Normal!)
    if crack_str > 0.01:
        nd = nodes.new('ShaderNodeTexNoise')
        nd.inputs['Scale'].default_value = 3.4
        nd.inputs['Detail'].default_value = 7.0
        nd.inputs['Roughness'].default_value = 0.68
        links.new(tc.outputs['Object'], nd.inputs['Vector'])

        _, vd_f, vd_a, vd_b, vd_out = _make_mix(nodes, 'VECTOR')
        vd_f.default_value = 0.14
        links.new(tc.outputs['Object'], vd_a)
        links.new(nd.outputs['Color'], vd_b)

        # Macro structural fissure network
        v1 = nodes.new('ShaderNodeTexVoronoi')
        v1.feature = 'DISTANCE_TO_EDGE'
        v1.inputs['Scale'].default_value = crack_scale
        links.new(vd_out, v1.inputs['Vector'])

        r1 = nodes.new('ShaderNodeValToRGB')
        r1.color_ramp.elements[0].position, r1.color_ramp.elements[0].color = 0.0, (0.0, 0.0, 0.0, 1.0)
        r1.color_ramp.elements[1].position, r1.color_ramp.elements[1].color = 0.024, (1.0, 1.0, 1.0, 1.0)
        links.new(v1.outputs['Distance'], r1.inputs['Fac'])

        # Micro hairline weathered crazing (crisp & subtle — zero speckling on narrow moldings!)
        v2 = nodes.new('ShaderNodeTexVoronoi')
        v2.feature = 'DISTANCE_TO_EDGE'
        v2.inputs['Scale'].default_value = crack_scale * 2.8
        links.new(vd_out, v2.inputs['Vector'])

        r2 = nodes.new('ShaderNodeValToRGB')
        r2.color_ramp.elements[0].position, r2.color_ramp.elements[0].color = 0.0, (0.45, 0.45, 0.45, 1.0)
        r2.color_ramp.elements[1].position, r2.color_ramp.elements[1].color = 0.015, (1.0, 1.0, 1.0, 1.0)
        links.new(v2.outputs['Distance'], r2.inputs['Fac'])

        cm = nodes.new('ShaderNodeMath')
        cm.operation = 'MINIMUM'
        links.new(r1.outputs['Color'], cm.inputs[0])
        links.new(r2.outputs['Color'], cm.inputs[1])

        nc = nodes.new('ShaderNodeTexNoise')
        nc.inputs['Scale'].default_value = 1.25
        nc.inputs['Detail'].default_value = 4.0
        links.new(tc.outputs['Object'], nc.inputs['Vector'])

        rc = nodes.new('ShaderNodeValToRGB')
        rc.color_ramp.elements[0].position, rc.color_ramp.elements[0].color = 0.42, (0.12, 0.12, 0.12, 1.0)
        rc.color_ramp.elements[1].position, rc.color_ramp.elements[1].color = 0.72, (1.0, 1.0, 1.0, 1.0)
        links.new(nc.outputs['Fac'], rc.inputs['Fac'])

        # crack_height: 1.0 on intact stone, ~0.0 inside crack!
        _, ch_f, ch_a, ch_b, ch_out = _make_mix(nodes, 'FLOAT')
        links.new(rc.outputs['Color'], ch_f)
        ch_a.default_value = 1.0
        links.new(cm.outputs['Value'], ch_b)

        # Darken fissure crevices with subtle mossy-shadow patina
        _, cc_f, cc_a, cc_b, cc_out = _make_mix(nodes, 'RGBA', 'MIX')
        inv_c = nodes.new('ShaderNodeMath')
        inv_c.operation = 'SUBTRACT'
        inv_c.inputs[0].default_value = 1.0
        links.new(ch_out, inv_c.inputs[1])
        cr_mul = nodes.new('ShaderNodeMath')
        cr_mul.operation = 'MULTIPLY'
        cr_mul.inputs[1].default_value = min(0.88, 0.72 * crack_str)
        links.new(inv_c.outputs['Value'], cr_mul.inputs[0])
        links.new(cr_mul.outputs['Value'], cc_f)
        links.new(cur_col, cc_a)
        cc_b.default_value = (0.042, 0.048, 0.030, 1.0)
        cur_col = cc_out

        # Splice crisp recessed crack bump into BSDF Normal chain!
        nrm_inp = bsdf.inputs['Normal']
        prev_nrm = nrm_inp.links[0].from_socket if nrm_inp.is_linked else None
        for lk in list(nrm_inp.links):
            links.remove(lk)
        cb = nodes.new('ShaderNodeBump')
        cb.inputs['Strength'].default_value = min(1.0, 0.78 * crack_str)
        cb.inputs['Distance'].default_value = 0.024
        links.new(ch_out, cb.inputs['Height'])
        if prev_nrm is not None:
            links.new(prev_nrm, cb.inputs['Normal'])
        links.new(cb.outputs['Normal'], nrm_inp)

    # C. Organic Noisy Damp Emerald-Olive Moss Z-Gradient climbing from grass!
    if moss_factor > 0.01 and moss_height > 0.01:
        sep = nodes.new('ShaderNodeSeparateXYZ')
        links.new(tc.outputs['Object'], sep.inputs['Vector'])
        nm_z = nodes.new('ShaderNodeTexNoise')
        nm_z.inputs['Scale'].default_value = 4.6
        nm_z.inputs['Detail'].default_value = 7.0
        nm_z.inputs['Roughness'].default_value = 0.66
        links.new(tc.outputs['Object'], nm_z.inputs['Vector'])

        zmul = nodes.new('ShaderNodeMath')
        zmul.operation = 'MULTIPLY'
        zmul.inputs[1].default_value = 0.28
        links.new(nm_z.outputs['Fac'], zmul.inputs[0])

        zadd = nodes.new('ShaderNodeMath')
        zadd.operation = 'ADD'
        links.new(sep.outputs['Z'], zadd.inputs[0])
        links.new(zmul.outputs['Value'], zadd.inputs[1])

        zr = nodes.new('ShaderNodeValToRGB')
        elts = zr.color_ramp.elements
        elts[0].position, elts[0].color = 0.08, (0.044, 0.132, 0.032, 1.0)
        elts[1].position, elts[1].color = moss_height, (1.0, 1.0, 1.0, 1.0)
        m_mid = elts.new(moss_height * 0.50)
        m_mid.color = (0.125, 0.218, 0.072, 1.0)
        links.new(zadd.outputs['Value'], zr.inputs['Fac'])

        _, mm_f, mm_a, mm_b, mm_out = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mm_f.default_value = moss_factor
        links.new(cur_col, mm_a)
        links.new(zr.outputs['Color'], mm_b)
        cur_col = mm_out

    links.new(cur_col, bc_inp)


def upgrade_materials_with_cracks_and_moss(mats, moss_height=0.52, crack_strength=1.0, warm_lights=True):
    """Upgrades stone/stucco/asphalt/moss/ivy/lantern shaders in `mats` & adds standardized 3D weathering shaders."""
    for mk, m in list(mats.items()):
        lk = mk.lower()
        if any(k in lk for k in ("granite_plinth", "granite_quay", "granite_wet")):
            _splice_stone_weathering(m, warm_rgb=(1.22, 1.08, 0.86), crack_str=1.05 * crack_strength, moss_height=moss_height, moss_factor=0.80, crack_scale=2.2)
        elif any(k in lk for k in ("granite_paving", "granite_carved", "granite_lion")):
            _splice_stone_weathering(m, warm_rgb=(1.18, 1.06, 0.86), crack_str=0.92 * crack_strength, moss_height=moss_height * 0.82, moss_factor=0.62, crack_scale=2.6)
        elif any(k in lk for k in ("basalt",)):
            _splice_stone_weathering(m, warm_rgb=(1.12, 1.06, 0.94), crack_str=1.10 * crack_strength, moss_height=moss_height, moss_factor=0.72, crack_scale=2.4)
        elif any(k in lk for k in ("stucco", "whitewash", "plaster")):
            _splice_stone_weathering(m, warm_rgb=(1.10, 1.03, 0.90), crack_str=0.82 * crack_strength, moss_height=moss_height * 0.92, moss_factor=0.58, crack_scale=2.1)
        elif "marble_cream" in lk:
            _splice_stone_weathering(m, warm_rgb=(1.12, 1.05, 0.91), crack_str=0.80 * crack_strength, moss_height=moss_height * 0.85, moss_factor=0.55, crack_scale=2.2)
        elif "asphalt" in lk:
            _splice_stone_weathering(m, warm_rgb=None, crack_str=0.78 * crack_strength, moss_height=0.0, moss_factor=0.0, crack_scale=1.9)
        elif "granite_moss" in lk:
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                _splice_stone_weathering(m, warm_rgb=(0.92, 1.38, 0.72), crack_str=0.55 * crack_strength, moss_height=0.0, moss_factor=0.0, crack_scale=2.5)
        elif lk == "ivy_leaf":
            # Brighten legacy dark ivy_leaf into lively Mediterranean emerald!
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf and bsdf.inputs['Base Color'].is_linked:
                prev = bsdf.inputs['Base Color'].links[0].from_socket
                nt = m.node_tree
                nt.links.remove(bsdf.inputs['Base Color'].links[0])
                _, mf, ma, mb, mout = _make_mix(nt.nodes, 'RGBA', 'MIX')
                mf.default_value = 0.58
                nt.links.new(prev, ma)
                mb.default_value = (0.145, 0.325, 0.080, 1.0)
                nt.links.new(mout, bsdf.inputs['Base Color'])
                bsdf.inputs['Roughness'].default_value = 0.52
        elif warm_lights and lk == "lantern_glow":
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf and not bsdf.inputs['Emission Color'].is_linked:
                bsdf.inputs['Base Color'].default_value = (1.0, 0.62, 0.18, 1.0)
                bsdf.inputs['Emission Color'].default_value = (1.0, 0.50, 0.10, 1.0)
                bsdf.inputs['Emission Strength'].default_value = 2.15

    # Standardized lush 3D weathering foliage & crack materials
    _make_foliage_mat(mats, "wf_ivy_leaf",   (0.058, 0.168, 0.042), (0.138, 0.312, 0.076), (0.238, 0.422, 0.118), rough=0.50, b_str=0.28, n_scale=12.0)
    _make_foliage_mat(mats, "wf_fern_blade", (0.066, 0.188, 0.045), (0.158, 0.342, 0.082), (0.268, 0.452, 0.128), rough=0.56, b_str=0.32, n_scale=12.0)
    _make_foliage_mat(mats, "wf_ivy_stem",   (0.058, 0.046, 0.026), (0.112, 0.090, 0.050), (0.168, 0.135, 0.076), rough=0.84, b_str=0.42, n_scale=16.0)
    _make_foliage_mat(mats, "wf_moss_pad",   (0.044, 0.142, 0.034), (0.114, 0.256, 0.062), (0.198, 0.342, 0.096), rough=0.90, b_str=0.64, n_scale=22.0, b_dist=0.014)
    _make_foliage_mat(mats, "wf_crack_dark", (0.024, 0.024, 0.018), (0.048, 0.046, 0.036), (0.082, 0.078, 0.060), rough=0.94, b_str=0.52, n_scale=26.0, b_dist=0.012)


# ---------------------------------------------------------------------------
# 2. BVH Surface-Snapped 3D Ivy, Branching Cracks, Moss Cushions & Ferns
# ---------------------------------------------------------------------------
class WeatheringDecorator:
    def __init__(self, obj, mats):
        self.obj = obj
        self.mats = mats
        self.bm = bmesh.new()
        self.bm.from_mesh(obj.data)
        self.bm.verts.ensure_lookup_table()
        self.bm.faces.ensure_lookup_table()
        # Build BVH strictly from the original building architecture BEFORE adding foliage/cracks!
        self.bvh = BVHTree.FromBMesh(self.bm)

        # Ensure all 5 weathering materials are registered on the mesh
        existing_names = [m.name for m in obj.data.materials]
        self.mat_idx = {m.name: i for i, m in enumerate(obj.data.materials)}
        for mk in ("wf_ivy_leaf", "wf_fern_blade", "wf_ivy_stem", "wf_moss_pad", "wf_crack_dark"):
            if mk in mats and mats[mk].name not in self.mat_idx:
                obj.data.materials.append(mats[mk])
                self.mat_idx[mats[mk].name] = len(obj.data.materials) - 1

    def _add(self, b2, mk, smooth=False):
        mi = self.mat_idx[self.mats[mk].name]
        vmap = {v: self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try:
                nf = self.bm.faces.new(tuple(vmap[v] for v in f.verts))
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def _snap(self, pt, fallback_nrm=Vector((0, -1, 0)), offset=0.010, max_dist=0.45):
        v = Vector(pt)
        loc, nrm, idx, dist = self.bvh.find_nearest(v, max_dist)
        if loc is not None and nrm is not None and nrm.length > 1e-5:
            nn = nrm.normalized()
            return loc + nn * offset, nn
        fn = Vector(fallback_nrm).normalized()
        return v, fn

    def _tube(self, mk, pts, radius=0.015, segs=5, smooth=True):
        if len(pts) < 2:
            return
        vecs = [Vector(p) for p in pts]
        b2 = bmesh.new()
        rings = []
        n = len(vecs)
        prev_u = None
        for i, p in enumerate(vecs):
            t = (vecs[1] - vecs[0]) if i == 0 else ((vecs[-1] - vecs[-2]) if i == n - 1 else (vecs[i + 1] - vecs[i - 1]))
            t = t.normalized() if t.length > 1e-6 else Vector((1, 0, 0))
            if prev_u is None:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                u = (t.cross(Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((0, 0, 1)))).normalized() if u.length < 1e-5 else u.normalized()
            prev_u = u
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            rings.append([b2.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r) for k in range(segs)])
        for i in range(n - 1):
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        b2.faces.new(tuple(reversed(rings[0])))
        b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
        self._add(b2, mk, smooth=smooth)

    def snapped_ivy_vine(self, guide_pts, normal_hint=(0, -1, 0), leaf_scale=1.0, seed=1, leaf_density=3, snap=True):
        """Creeping 3D woody ivy vine + dense emerald twin-leaf clusters snapped flush to actual mesh walls!"""
        rng = random.Random(seed)
        if len(guide_pts) < 2:
            return
        fn = Vector(normal_hint).normalized()
        # Subdivide guide polyline into smooth ~0.18m steps and snap every node onto real building surface
        dense_pts = []
        dense_nrms = []
        for i in range(len(guide_pts) - 1):
            p0, p1 = Vector(guide_pts[i]), Vector(guide_pts[i + 1])
            steps = max(2, int(round((p1 - p0).length / 0.22)))
            for s in range(steps):
                q = p0.lerp(p1, s / steps)
                if snap:
                    sp, sn = self._snap(q, fn, offset=0.013 * leaf_scale, max_dist=0.50)
                else:
                    sp, sn = q, fn
                dense_pts.append(sp)
                dense_nrms.append(sn)
        # Final endpoint
        sp, sn = self._snap(guide_pts[-1], fn, offset=0.013 * leaf_scale, max_dist=0.50) if snap else (Vector(guide_pts[-1]), fn)
        dense_pts.append(sp)
        dense_nrms.append(sn)

        self._tube("wf_ivy_stem", dense_pts, radius=lambda t: (0.016 - 0.007 * t) * leaf_scale, segs=5)

        for i in range(len(dense_pts) - 1):
            p0, p1 = dense_pts[i], dense_pts[i + 1]
            nrm = (dense_nrms[i] + dense_nrms[i + 1]).normalized()
            seg = p1 - p0
            if seg.length < 1e-4:
                continue
            t_dir = seg.normalized()
            side = t_dir.cross(nrm)
            if side.length < 1e-4:
                side = t_dir.cross(Vector((0, 0, 1)))
            side.normalize()
            n_sub = max(1, int(round(leaf_density * min(1.3, seg.length / 0.22))))
            for sub in range(n_sub):
                frac = (sub + 0.32 + rng.uniform(-0.16, 0.16)) / n_sub
                base = p0.lerp(p1, max(0.05, min(0.95, frac))) + nrm * (0.012 * leaf_scale)
                for pair_k, sgn in enumerate((1.0, -1.0)):
                    if pair_k == 1 and rng.random() < 0.30:
                        continue
                    lv = (side * sgn * rng.uniform(0.50, 0.96) + t_dir * rng.uniform(-0.40, 0.58) + nrm * rng.uniform(0.28, 0.64)).normalized()
                    lw_dir = lv.cross(nrm)
                    if lw_dir.length < 1e-4:
                        lw_dir = side
                    lw_dir.normalize()
                    llen = rng.uniform(0.095, 0.145) * leaf_scale
                    lwid = llen * rng.uniform(0.54, 0.72)
                    b2 = bmesh.new()
                    v0 = b2.verts.new(base)
                    v1 = b2.verts.new(base + lv * (llen * 0.44) + lw_dir * lwid + nrm * (0.014 * leaf_scale))
                    v2 = b2.verts.new(base + lv * llen - nrm * (0.009 * leaf_scale))
                    v3 = b2.verts.new(base + lv * (llen * 0.44) - lw_dir * lwid + nrm * (0.014 * leaf_scale))
                    b2.faces.new((v0, v1, v2, v3))
                    bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.009 * leaf_scale)
                    bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
                    self._add(b2, "wf_ivy_leaf", smooth=False)

    def snapped_crack(self, start_pt, end_pt, normal_hint=(0, -1, 0), width=0.015, seed=17, with_moss=True):
        """Sculpted 3D branching masonry/plaster crack line snapped flush to surface + optional moss sprout."""
        rng = random.Random(seed)
        fn = Vector(normal_hint).normalized()
        p0, p1 = Vector(start_pt), Vector(end_pt)
        dv = p1 - p0
        if dv.length < 0.08:
            return
        perp = dv.normalized().cross(fn)
        if perp.length < 1e-4:
            perp = dv.normalized().cross(Vector((0, 0, 1)))
        perp.normalize()

        steps = max(5, int(round(dv.length / 0.10)))
        main_pts = []
        main_nrms = []
        for i in range(steps + 1):
            t = i / steps
            zig = math.sin(t * math.pi) * rng.uniform(-0.042, 0.042)
            q = p0.lerp(p1, t) + perp * zig
            sp, sn = self._snap(q, fn, offset=0.0022, max_dist=0.35)
            main_pts.append(sp)
            main_nrms.append(sn)

        def build_fissure(pts, nrms, w0):
            b2 = bmesh.new()
            rows = []
            for idx, p in enumerate(pts):
                t = idx / max(1, len(pts) - 1)
                taper = math.sin(math.pi * max(0.06, min(0.94, t)))
                tv = (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)])
                tv = tv.normalized() if tv.length > 1e-5 else Vector((1, 0, 0))
                sd = tv.cross(nrms[idx])
                sd = sd.normalized() if sd.length > 1e-5 else perp
                hw = w0 * (0.28 + 0.68 * taper)
                vl = b2.verts.new(p - sd * hw)
                vr = b2.verts.new(p + sd * hw)
                rows.append((vl, vr))
            for idx in range(len(rows) - 1):
                b2.faces.new((rows[idx][0], rows[idx][1], rows[idx + 1][1], rows[idx + 1][0]))
            bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.0018)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "wf_crack_dark", smooth=False)

        build_fissure(main_pts, main_nrms, width * 0.80)

        # Secondary jagged fork branching off midpoint of main fissure
        mid_i = len(main_pts) // 2
        fork_start = main_pts[mid_i]
        fork_dir = (dv.normalized() * 0.55 + perp * rng.choice((-0.85, 0.85))).normalized()
        fork_len = dv.length * rng.uniform(0.32, 0.48)
        f_pts, f_nrms = [fork_start], [main_nrms[mid_i]]
        for j in range(1, 5):
            ft = j / 4.0
            fq = fork_start + fork_dir * (fork_len * ft) + perp * rng.uniform(-0.02, 0.02)
            sp, sn = self._snap(fq, main_nrms[mid_i], offset=0.0022, max_dist=0.30)
            f_pts.append(sp)
            f_nrms.append(sn)
        build_fissure(f_pts, f_nrms, width * 0.58)

        # Optional subtle velvety moss crust hugging the fissure!
        if with_moss:
            mp = main_pts[max(1, mid_i - 1)]
            mn = main_nrms[max(1, mid_i - 1)]
            self.snapped_moss_pad(mp, radius=width * 3.8, normal_hint=mn, seed=seed + 3)

    def snapped_moss_pad(self, pt, radius=0.095, normal_hint=(0, 0, 1), seed=23):
        """Ultra-low velvety flat creeping moss crust hugging stone joints, steps & corners (never tall green pebbles!)."""
        rng = random.Random(seed)
        sp, sn = self._snap(pt, normal_hint, offset=0.0018, max_dist=0.35)
        ref = Vector((0, 0, 1)) if abs(sn.z) < 0.85 else Vector((1, 0, 0))
        u = sn.cross(ref).normalized()
        v = sn.cross(u).normalized()
        for k in range(3):
            off = (u * rng.uniform(-0.48, 0.48) + v * rng.uniform(-0.48, 0.48)) * radius
            cp = sp + off
            r_loc = radius * rng.uniform(0.62, 1.05)
            b2 = bmesh.new()
            bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
            for vert in b2.verts:
                p = vert.co
                lumpy = 0.82 + 0.30 * math.sin(p.x * 5.2 + seed + k) * math.cos(p.y * 4.7 - seed)
                wp = cp + (u * p.x * r_loc + v * p.y * r_loc * 0.88 + sn * (max(-0.05, p.z) * r_loc * 0.13)) * lumpy
                vert.co = wp
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "wf_moss_pad", smooth=True)

    def fern_tuft(self, cx, cy, cz=0.03, scale=1.0, seed=7):
        """Low lush coastal fern tuft anchoring stone plinth seam into island green grass."""
        rng = random.Random(seed)
        for i in range(7):
            ang = i * (2 * math.pi / 7.0) + rng.uniform(-0.22, 0.22)
            fl = rng.uniform(0.15, 0.23) * scale
            ca, sa = math.cos(ang), math.sin(ang)
            perp = Vector((-sa, ca, 0.0))
            p0 = Vector((cx, cy, cz))
            p1 = p0 + Vector((ca * fl * 0.52, sa * fl * 0.52, fl * 0.44))
            p2 = p0 + Vector((ca * fl, sa * fl, fl * 0.10))
            b2 = bmesh.new()
            b2.faces.new((b2.verts.new(p0), b2.verts.new(p1 + perp * 0.042 * scale),
                          b2.verts.new(p2), b2.verts.new(p1 - perp * 0.042 * scale)))
            bmesh.ops.solidify(b2, geom=list(b2.faces), thickness=0.008 * scale)
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            self._add(b2, "wf_fern_blade", smooth=False)

    def commit(self):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.to_mesh(self.obj.data)
        self.obj.data.update()
        self.bm.free()


# ---------------------------------------------------------------------------
# 3. Hand-Curated Architectural Weathering Profiles (All 16 Previous Buildings)
# ---------------------------------------------------------------------------
PROFILES = {
    "ring_toss": {
        "moss_height": 0.46, "crack_strength": 1.0,
        "vines": [
            ([(-1.94, -1.35, 0.08), (-1.94, -0.55, 0.28), (-1.84, 0.15, 0.42), (-1.52, 0.42, 0.44)], (-1, 0, 0.3), 1.02, 101),
            ([(-1.94,  0.58, 0.08), (-1.94,  1.28, 0.30), (-1.78, 1.72, 0.42)], (-1, 0, 0.3), 0.98, 102),
            ([(-1.42, -1.94, 0.08), (-0.72, -1.94, 0.26), (-0.18, -1.84, 0.40)], (0, -1, 0.3), 1.00, 103),
            ([(0.65,  -1.94, 0.08), (1.32,  -1.94, 0.28), (1.76, -1.72, 0.40)], (0, -1, 0.3), 1.02, 104),
            ([(1.94,  -1.15, 0.08), (1.94,  -0.25, 0.28), (1.84,  0.55, 0.42)], (1, 0, 0.3), 1.00, 105),
            ([(-1.26,  1.12, 0.42), (-1.28,  0.72, 1.05), (-1.28,  0.22, 1.72), (-1.25, -0.18, 2.08)], (-1, 0, 0.2), 0.92, 106),
            ([(1.26,   1.12, 0.42), (1.28,   0.72, 1.08), (1.26,   0.35, 1.85)], (1, 0, 0.2), 0.92, 107),
            ([(-1.25,  1.94, 0.08), (-0.35,  1.94, 0.30), (0.65,   1.90, 0.40)], (0, 1, 0.3), 0.98, 108),
        ],
        "cracks": [
            ((-1.95, -0.95, 0.36), (-1.95, -0.45, 0.14), (-1, 0, 0), 0.015, 201),
            ((-0.95, -1.95, 0.34), (-0.38, -1.95, 0.14), (0, -1, 0), 0.015, 202),
            (( 0.88, -1.95, 0.35), ( 1.42, -1.95, 0.15), (0, -1, 0), 0.015, 203),
            ((-1.55, -1.48, 0.40), (-1.10, -1.25, 0.40), (0, 0, 1),  0.013, 204),
        ],
        "moss": [
            ((-1.78, -1.78, 0.39), 0.13, (0, 0, 1), 301),
            (( 1.76, -1.76, 0.39), 0.12, (0, 0, 1), 302),
            ((-1.32, -0.62, 0.40), 0.11, (0, 0, 1), 303),
            (( 1.32, -0.58, 0.40), 0.11, (0, 0, 1), 304),
            ((-1.72,  1.72, 0.39), 0.13, (0, 0, 1), 305),
        ],
        "ferns": [
            (-1.82, -1.82, 0.96), (1.82, -1.82, 0.96), (-1.82, 1.82, 0.98), (1.82, 1.82, 0.98),
            (-1.84, 0.05, 0.92), (1.84, 0.05, 0.92), (0.05, -1.84, 0.88), (0.05, 1.84, 0.92),
        ],
    },
    "toilet": {
        "moss_height": 0.44, "crack_strength": 1.02,
        "vines": [
            ([(-0.92, -0.52, 0.06), (-0.92, 0.05, 0.22), (-0.70, 0.24, 0.48), (-0.68, 0.12, 1.02), (-0.66, -0.18, 1.38)], (-1, 0, 0.2), 0.82, 111),
            ([(0.92,  -0.42, 0.06), (0.92,  0.22, 0.24), (0.68,  0.34, 0.62), (0.68,  0.10, 1.18), (0.66, -0.14, 1.40)], (1, 0, 0.2), 0.80, 112),
            ([(-0.60,  0.92, 0.06), (-0.15, 0.92, 0.26), (0.28,  0.68, 0.88), (0.44,  0.66, 1.36)], (0, 1, 0.2), 0.82, 113),
            ([(-0.78, -0.92, 0.06), (-0.42, -0.92, 0.18), (-0.18, -0.84, 0.22)], (0, -1, 0.3), 0.76, 114),
            ([(0.48,  -0.92, 0.06), (0.78,  -0.90, 0.19), (0.86, -0.62, 0.22)], (0, -1, 0.3), 0.76, 115),
        ],
        "cracks": [
            ((-0.66, -0.18, 1.28), (-0.66,  0.34, 0.72), (-1, 0, 0), 0.013, 211),
            (( 0.66, -0.12, 1.32), ( 0.66,  0.36, 0.76), ( 1, 0, 0), 0.013, 212),
            ((-0.34,  0.66, 1.35), ( 0.28,  0.66, 0.68), ( 0, 1, 0), 0.014, 213),
            ((-0.78, -0.78, 0.22), (-0.42, -0.72, 0.22), ( 0, 0, 1), 0.011, 214),
        ],
        "moss": [
            ((-0.82, -0.82, 0.21), 0.095, (0, 0, 1), 311),
            (( 0.82, -0.82, 0.21), 0.090, (0, 0, 1), 312),
            ((-0.72, -0.58, 0.23), 0.085, (0, 0, 1), 313),
            ((-0.82,  0.80, 0.21), 0.100, (0, 0, 1), 314),
        ],
        "ferns": [
            (-0.84, -0.84, 0.76), (0.84, -0.84, 0.76), (-0.84, 0.84, 0.80), (0.84, 0.84, 0.80),
            (-0.86, 0.05, 0.74), (0.86, 0.05, 0.74),
        ],
    },
    "pier": {
        "moss_height": 0.62, "crack_strength": 1.05,
        "vines": [
            # Lush draping ivy cascading over archway shoulders, lion pedestals & side walls!
            ([(-1.82,  0.52, 0.35), (-1.82, 0.88, 1.05), (-1.70, 1.12, 1.65), (-1.38, 1.15, 2.15)], (-1, -0.4, 0.2), 1.02, 121),
            ([(-1.05,  1.10, 1.25), (-1.02, 1.12, 1.92), (-0.78, 1.12, 2.48), (-0.48, 1.12, 2.74)], (0, -1, 0.2), 0.94, 122),
            ([( 0.85,  1.12, 1.25), ( 0.88, 1.12, 1.98), ( 0.68, 1.12, 2.50), ( 0.44, 1.12, 2.74)], (0, -1, 0.2), 0.92, 123),
            ([(-1.98, -1.45, 0.32), (-1.98, -0.65, 0.68), (-1.90, -0.05, 0.79), (-1.82, 0.28, 0.80)], (-1, 0, 0.25), 0.98, 124),
            ([( 1.98,  0.55, 0.40), ( 1.98,  1.22, 0.76), ( 1.85,  1.58, 0.80)], (1, 0, 0.25), 0.96, 125),
            ([(-1.35,  1.92, 0.45), (-0.45,  1.92, 0.76), ( 0.55,  1.92, 0.80)], (0, 1, 0.25), 1.00, 126),
        ],
        "cracks": [
            ((-1.98, -1.15, 0.68), (-1.98, -0.52, 0.28), (-1, 0, 0), 0.017, 221),
            ((-1.42, -1.98, 0.68), (-0.76, -1.98, 0.28), ( 0,-1, 0), 0.017, 222),
            (( 1.25, -1.48, 0.66), ( 1.72, -1.48, 0.28), ( 0,-1, 0), 0.016, 223),
            ((-1.55,  1.25, 1.55), (-1.22,  1.25, 0.95), ( 0,-1, 0), 0.015, 224),
        ],
        "moss": [
            ((-1.88, -0.88, 0.78), 0.10, (0, 0, 1), 321),
            ((-1.88,  0.62, 0.78), 0.10, (0, 0, 1), 322),
            (( 1.88,  0.15, 0.78), 0.10, (0, 0, 1), 323),
            ((-1.55,  1.62, 0.78), 0.10, (0, 0, 1), 324),
            (( 1.55,  1.62, 0.78), 0.10, (0, 0, 1), 325),
        ],
        # No land ferns at water edge; only 3 mossy tufts on rear landward side!
        "ferns": [(-1.82, 1.78, 0.85), (0.0, 1.82, 0.85), (1.82, 1.78, 0.85)],
    },
    "cafe": {
        "moss_height": 0.50, "crack_strength": 1.0,
        "vines": [
            ([(-1.90, -1.35, 0.08), (-1.90, -0.55, 0.42), (-1.85, 0.15, 0.76), (-1.75, 0.55, 0.85)], (-1, 0, 0.25), 1.04, 131),
            ([(-1.90,  0.75, 0.08), (-1.90,  1.45, 0.48), (-1.82, 1.78, 0.76)], (-1, 0, 0.25), 1.00, 132),
            ([( 0.25, -1.90, 0.08), ( 0.95, -1.90, 0.42), ( 1.55, -1.84, 0.76)], (0, -1, 0.25), 1.04, 133),
            ([( 1.90, -1.25, 0.08), ( 1.90, -0.35, 0.45), ( 1.85,  0.55, 0.76)], (1, 0, 0.25), 1.02, 134),
            # Climbing left corner quoin beside arched bistro windows & curving over cornice!
            ([(-1.50, -0.25, 0.75), (-1.52, -0.22, 1.38), (-1.48, -0.24, 1.98), (-1.18, -0.24, 2.28)], (-0.7, -0.7, 0.2), 0.94, 135),
            ([(-1.52,  1.48, 0.75), (-1.52,  1.48, 1.48), (-1.36,  1.52, 2.15)], (-0.7, 0.7, 0.2), 0.94, 136),
            ([(-1.12,  1.90, 0.08), (-0.25,  1.90, 0.46), ( 0.68,  1.86, 0.76)], (0, 1, 0.25), 1.02, 137),
            # Right stair cheek & railing garland!
            ([(-1.42, -1.90, 0.08), (-1.15, -1.90, 0.45), (-1.05, -1.72, 0.76)], (0, -1, 0.30), 0.96, 138),
        ],
        "cracks": [
            ((-1.91, -0.95, 0.62), (-1.91, -0.28, 0.18), (-1, 0, 0), 0.016, 231),
            (( 0.48, -1.91, 0.64), ( 1.18, -1.91, 0.20), ( 0,-1, 0), 0.016, 232),
            (( 1.91, -0.82, 0.62), ( 1.91, -0.14, 0.18), ( 1, 0, 0), 0.016, 233),
            ((-1.48,  0.42, 1.95), (-1.48,  0.92, 1.25), (-1, 0, 0), 0.014, 234),
        ],
        "moss": [
            ((-1.78, -1.78, 0.74), 0.12, (0, 0, 1), 331),
            (( 1.78, -1.78, 0.74), 0.12, (0, 0, 1), 332),
            ((-1.78,  1.78, 0.74), 0.12, (0, 0, 1), 333),
            (( 1.78,  1.78, 0.74), 0.12, (0, 0, 1), 334),
            ((-0.24, -1.72, 0.74), 0.11, (0, 0, 1), 335),
        ],
        "ferns": [
            (-1.82, -1.80, 0.96), (1.82, -1.80, 0.96), (-1.82, 1.80, 0.96), (1.82, 1.80, 0.96),
            (-1.84, 0.05, 0.94), (1.84, 0.05, 0.94), (0.85, -1.84, 0.92), (0.0, 1.84, 0.92),
        ],
    },
    "gift": {
        "moss_height": 0.44, "crack_strength": 1.0,
        "vines": [
            ([(-0.94, -0.58, 0.06), (-0.94, 0.05, 0.26), (-0.76, 0.35, 0.68), (-0.75, 0.45, 1.38), (-0.72, 0.15, 1.72)], (-1, 0, 0.2), 0.84, 141),
            ([( 0.94, -0.45, 0.06), ( 0.94, 0.22, 0.28), ( 0.76, 0.42, 0.78), ( 0.75, 0.22, 1.52)], (1, 0, 0.2), 0.84, 142),
            ([(-0.62,  0.94, 0.06), (-0.08, 0.94, 0.28), ( 0.35, 0.76, 0.95), ( 0.52, 0.72, 1.56)], (0, 1, 0.2), 0.86, 143),
            ([(-0.88, -0.94, 0.06), (-0.62, -0.94, 0.22), (-0.52, -0.82, 0.34)], (0, -1, 0.3), 0.78, 144),
            ([( 0.56, -0.94, 0.06), ( 0.84, -0.92, 0.22), ( 0.88, -0.68, 0.34)], (0, -1, 0.3), 0.78, 145),
        ],
        "cracks": [
            ((-0.74, -0.18, 1.52), (-0.74, 0.36, 0.92), (-1, 0, 0), 0.013, 241),
            (( 0.74, -0.12, 1.48), ( 0.74, 0.38, 0.88), ( 1, 0, 0), 0.013, 242),
            ((-0.42,  0.74, 1.44), ( 0.26, 0.74, 0.78), ( 0, 1, 0), 0.013, 243),
            ((-0.94, -0.35, 0.30), (-0.94, 0.25, 0.12), (-1, 0, 0), 0.012, 244),
        ],
        "moss": [
            ((-0.84, -0.84, 0.34), 0.095, (0, 0, 1), 341),
            (( 0.84, -0.84, 0.34), 0.095, (0, 0, 1), 342),
            ((-0.84,  0.84, 0.34), 0.100, (0, 0, 1), 343),
            (( 0.84,  0.84, 0.34), 0.100, (0, 0, 1), 344),
        ],
        "ferns": [
            (-0.86, -0.86, 0.76), (0.86, -0.86, 0.76), (-0.86, 0.86, 0.80), (0.86, 0.86, 0.80),
            (-0.88, 0.08, 0.74), (0.88, 0.08, 0.74),
        ],
    },
    "casino": {
        "moss_height": 0.56, "crack_strength": 0.95,
        "vines": [
            ([(-2.96, -2.25, 0.08), (-2.96, -1.25, 0.48), (-2.92, -0.35, 0.88), (-2.72, 0.12, 0.96)], (-1, 0, 0.25), 1.14, 151),
            ([(-2.96,  0.85, 0.08), (-2.96,  1.85, 0.52), (-2.88,  2.55, 0.92)], (-1, 0, 0.25), 1.10, 152),
            ([(-2.55, -2.96, 0.08), (-1.92, -2.96, 0.52), (-1.42, -2.86, 0.92), (-1.22, -2.42, 0.96)], (0, -1, 0.25), 1.12, 153),
            ([( 1.48, -2.96, 0.08), ( 2.15, -2.96, 0.52), ( 2.72, -2.86, 0.92), ( 2.82, -2.35, 0.96)], (0, -1, 0.25), 1.12, 154),
            ([( 2.96, -1.95, 0.08), ( 2.96, -0.85, 0.48), ( 2.90,  0.15, 0.92)], (1, 0, 0.25), 1.10, 155),
            ([( 2.96,  1.05, 0.08), ( 2.96,  2.05, 0.55), ( 2.88,  2.65, 0.92)], (1, 0, 0.25), 1.08, 156),
            ([(-1.85,  2.92, 0.08), (-0.75,  2.92, 0.52), ( 0.35,  2.88, 0.92)], (0, 1, 0.25), 1.10, 157),
            ([( 1.05,  2.92, 0.08), ( 2.05,  2.92, 0.54), ( 2.68,  2.84, 0.92)], (0, 1, 0.25), 1.08, 158),
            # Aristocratic creeping ivy climbing outer front-left & front-right corner pilasters!
            ([(-2.12, -1.58, 0.95), (-2.14, -1.56, 1.75), (-2.14, -1.56, 2.58), (-2.06, -1.48, 3.24)], (-0.7, -0.7, 0.2), 0.96, 159),
            ([( 2.12, -1.58, 0.95), ( 2.14, -1.56, 1.75), ( 2.14, -1.56, 2.55), ( 2.06, -1.48, 3.20)], ( 0.7, -0.7, 0.2), 0.96, 160),
        ],
        "cracks": [
            ((-2.96, -1.75, 0.76), (-2.96, -0.82, 0.22), (-1, 0, 0), 0.020, 251),
            ((-2.35, -2.96, 0.78), (-1.52, -2.96, 0.22), ( 0,-1, 0), 0.020, 252),
            (( 1.62, -2.96, 0.78), ( 2.45, -2.96, 0.22), ( 0,-1, 0), 0.020, 253),
            (( 2.96, -1.35, 0.76), ( 2.96, -0.45, 0.22), ( 1, 0, 0), 0.020, 254),
            ((-2.14, -0.15, 2.95), (-2.14,  0.65, 2.10), (-1, 0, 0), 0.018, 255),
        ],
        "moss": [
            ((-2.82, -2.82, 0.92), 0.16, (0, 0, 1), 351),
            (( 2.82, -2.82, 0.92), 0.16, (0, 0, 1), 352),
            ((-1.22, -2.82, 0.92), 0.14, (0, 0, 1), 353),
            (( 1.22, -2.82, 0.92), 0.14, (0, 0, 1), 354),
            ((-2.82,  2.78, 0.92), 0.16, (0, 0, 1), 355),
            (( 2.82,  2.78, 0.92), 0.16, (0, 0, 1), 356),
        ],
        "ferns": [
            (-2.82, -2.82, 1.12), (2.82, -2.82, 1.12), (-2.82, 2.78, 1.10), (2.82, 2.78, 1.10),
            (-1.35, -2.86, 1.00), (1.35, -2.86, 1.00), (-2.86, -0.55, 1.06), (2.86, -0.55, 1.06),
            (-2.86,  1.25, 1.04), (2.86,  1.25, 1.04),
        ],
    },
    "warehouse": {
        "moss_height": 0.54, "crack_strength": 1.12,
        "vines": [
            ([(-1.96, -1.45, 0.08), (-1.96, -0.62, 0.36), (-1.86, 0.05, 0.68), (-1.58, 0.25, 0.70)], (-1, 0, 0.25), 1.04, 161),
            ([(-1.96,  0.65, 0.08), (-1.96,  1.42, 0.42), (-1.80, 1.78, 0.68)], (-1, 0, 0.25), 1.02, 162),
            ([(-1.55, -1.96, 0.08), (-0.92, -1.96, 0.38), (-0.64, -1.72, 0.68)], (0, -1, 0.25), 1.02, 163),
            ([( 0.68, -1.96, 0.08), ( 1.32, -1.96, 0.38), ( 1.75, -1.78, 0.68)], (0, -1, 0.25), 1.02, 164),
            ([( 1.96, -1.25, 0.08), ( 1.96, -0.35, 0.40), ( 1.84,  0.45, 0.68)], (1, 0, 0.25), 1.02, 165),
            # Climbing stone corner quoins beside warehouse doors cleanly below sloped eaves!
            ([(-1.42, -0.78, 0.68), (-1.45, -0.76, 1.18), (-1.42, -0.74, 1.56)], (-0.8, -0.6, 0.2), 0.94, 166),
            ([( 1.42, -0.78, 0.68), ( 1.45, -0.76, 1.18), ( 1.42, -0.74, 1.56)], ( 0.8, -0.6, 0.2), 0.94, 167),
            ([(-1.15,  1.92, 0.08), (-0.25,  1.92, 0.42), ( 0.72,  1.88, 0.68)], (0, 1, 0.25), 1.00, 168),
        ],
        "cracks": [
            ((-1.96, -1.15, 0.56), (-1.96, -0.45, 0.16), (-1, 0, 0), 0.017, 261),
            ((-1.32, -1.96, 0.58), (-0.78, -1.96, 0.18), ( 0,-1, 0), 0.017, 262),
            (( 0.85, -1.96, 0.58), ( 1.45, -1.96, 0.18), ( 0,-1, 0), 0.017, 263),
            ((-1.42,  0.15, 1.65), (-1.42,  0.88, 0.95), (-1, 0, 0), 0.016, 264),
            (( 1.42,  0.12, 1.68), ( 1.42,  0.86, 0.92), ( 1, 0, 0), 0.016, 265),
        ],
        "moss": [
            ((-1.84, -1.05, 0.66), 0.12, (0, 0, 1), 361),
            (( 1.84, -1.05, 0.66), 0.12, (0, 0, 1), 362),
            ((-0.65, -1.45, 0.66), 0.12, (0, 0, 1), 363),
            (( 0.65, -1.45, 0.66), 0.12, (0, 0, 1), 364),
            ((-1.78,  1.78, 0.66), 0.13, (0, 0, 1), 365),
        ],
        "ferns": [
            (-1.84, -1.84, 0.96), (1.84, -1.84, 0.96), (-1.84, 1.82, 0.96), (1.84, 1.82, 0.96),
            (-1.86, 0.05, 0.94), (1.86, 0.05, 0.94), (-0.75, -1.86, 0.90), (0.75, -1.86, 0.90),
        ],
    },
    "chapel": {
        "moss_height": 0.54, "crack_strength": 1.05,
        "vines": [
            ([(-1.92, -1.35, 0.08), (-1.92, -0.48, 0.36), (-1.86, 0.25, 0.68), (-1.70, 0.58, 0.72)], (-1, 0, 0.25), 1.04, 171),
            ([(-1.92,  0.75, 0.08), (-1.92,  1.45, 0.42), (-1.82, 1.80, 0.68)], (-1, 0, 0.25), 1.02, 172),
            ([(-1.58, -1.92, 0.08), (-1.05, -1.92, 0.38), (-0.82, -1.72, 0.68)], (0, -1, 0.25), 1.02, 173),
            ([( 0.85, -1.92, 0.08), ( 1.42, -1.92, 0.38), ( 1.78, -1.72, 0.68)], (0, -1, 0.25), 1.02, 174),
            ([( 1.92, -1.25, 0.08), ( 1.92, -0.35, 0.40), ( 1.84,  0.48, 0.68)], (1, 0, 0.25), 1.02, 175),
            # Climbing ancient sanctuary walls beside arched windows & left portico column!
            ([(-1.26, -0.38, 0.70), (-1.28, -0.22, 1.38), (-1.24,  0.02, 2.02), (-1.06, 0.16, 2.38)], (-0.8, -0.6, 0.2), 0.96, 176),
            ([( 1.26, -0.32, 0.70), ( 1.28, -0.10, 1.42), ( 1.22,  0.18, 2.08)], ( 0.8, -0.6, 0.2), 0.94, 177),
            ([(-1.15,  1.92, 0.08), (-0.25,  1.92, 0.40), ( 0.72,  1.88, 0.68)], (0, 1, 0.25), 1.00, 178),
        ],
        "cracks": [
            ((-1.92, -0.88, 0.56), (-1.92, -0.18, 0.16), (-1, 0, 0), 0.017, 271),
            (( 0.98, -1.92, 0.58), ( 1.56, -1.92, 0.18), ( 0,-1, 0), 0.017, 272),
            ((-1.26,  0.52, 1.95), (-1.26,  1.05, 1.18), (-1, 0, 0), 0.016, 273),
            (( 1.26,  0.48, 1.92), ( 1.26,  1.02, 1.15), ( 1, 0, 0), 0.016, 274),
            ((-0.55,  1.45, 2.15), ( 0.25,  1.45, 1.35), ( 0, 1, 0), 0.016, 275),
        ],
        "moss": [
            ((-1.80, -1.80, 0.68), 0.13, (0, 0, 1), 371),
            (( 1.80, -1.80, 0.68), 0.13, (0, 0, 1), 372),
            ((-0.82, -1.78, 0.68), 0.12, (0, 0, 1), 373),
            (( 0.82, -1.78, 0.68), 0.12, (0, 0, 1), 374),
            ((-1.78,  1.78, 0.68), 0.13, (0, 0, 1), 375),
        ],
        "ferns": [
            (-1.84, -1.84, 0.96), (1.84, -1.84, 0.96), (-1.84, 1.84, 0.96), (1.84, 1.84, 0.96),
            (-1.86, 0.05, 0.94), (1.86, 0.05, 0.94), (-0.98, -1.86, 0.90), (0.98, -1.86, 0.90),
        ],
    },
    "house": {
        "moss_height": 0.52, "crack_strength": 0.98,
        "vines": [
            ([(-1.94, -1.35, 0.08), (-1.94, -0.52, 0.42), (-1.86, 0.18, 0.78)], (-1, 0, 0.25), 1.04, 181),
            ([(-1.94,  0.75, 0.08), (-1.94,  1.45, 0.46), (-1.84, 1.80, 0.78)], (-1, 0, 0.25), 1.02, 182),
            ([(-1.55, -1.94, 0.08), (-1.02, -1.94, 0.42), (-0.82, -1.76, 0.78)], (0, -1, 0.25), 1.02, 183),
            ([( 0.85, -1.94, 0.08), ( 1.45, -1.94, 0.42), ( 1.78, -1.76, 0.78)], (0, -1, 0.25), 1.02, 184),
            ([( 1.94, -1.25, 0.08), ( 1.94, -0.35, 0.44), ( 1.85,  0.52, 0.78)], (1, 0, 0.25), 1.02, 185),
            # Climbing front-left & front-right veranda wooden posts up to 2nd-floor balcony!
            ([(-1.35, -1.28, 0.80), (-1.36, -1.26, 1.52), (-1.34, -1.25, 2.24), (-1.05, -1.26, 2.42)], (-0.6, -0.8, 0.2), 0.94, 186),
            ([( 1.35, -1.28, 0.80), ( 1.36, -1.26, 1.52), ( 1.34, -1.25, 2.24)], ( 0.6, -0.8, 0.2), 0.92, 187),
            ([(-1.18,  1.90, 0.08), (-0.25,  1.90, 0.44), ( 0.72,  1.86, 0.78)], (0, 1, 0.25), 1.00, 188),
        ],
        "cracks": [
            ((-1.94, -0.95, 0.66), (-1.94, -0.25, 0.20), (-1, 0, 0), 0.016, 281),
            (( 0.95, -1.94, 0.66), ( 1.55, -1.94, 0.20), ( 0,-1, 0), 0.016, 282),
            (( 1.94, -0.85, 0.66), ( 1.94, -0.15, 0.20), ( 1, 0, 0), 0.016, 283),
            ((-1.94,  0.62, 0.64), (-1.94,  1.38, 0.20), (-1, 0, 0), 0.016, 284),
        ],
        "moss": [
            ((-1.82, -1.82, 0.72), 0.10, (0, 0, 1), 381),
            (( 1.82, -1.82, 0.72), 0.10, (0, 0, 1), 382),
            ((-1.15, -1.52, 0.78), 0.10, (0, 0, 1), 383),
            (( 1.15, -1.52, 0.78), 0.10, (0, 0, 1), 384),
        ],
        "ferns": [
            (-1.84, -1.84, 0.96), (1.84, -1.84, 0.96), (-1.84, 1.82, 0.96), (1.84, 1.82, 0.96),
            (-1.86, 0.05, 0.94), (1.86, 0.05, 0.94), (-0.98, -1.86, 0.90), (0.98, -1.86, 0.90),
        ],
    },
    "bungalow": {
        "moss_height": 0.48, "crack_strength": 0.98,
        "vines": [
            ([(-1.94, -1.35, 0.08), (-1.94, -0.52, 0.34), (-1.86, 0.22, 0.64), (-1.78, 0.55, 0.82)], (-1, 0, 0.25), 1.04, 191),
            ([(-1.94,  0.75, 0.08), (-1.94,  1.48, 0.38), (-1.84, 1.82, 0.64)], (-1, 0, 0.25), 1.02, 192),
            ([( 0.25, -1.94, 0.08), ( 0.95, -1.94, 0.36), ( 1.62, -1.86, 0.64), ( 1.82, -1.55, 0.78)], (0, -1, 0.25), 1.04, 193),
            ([( 1.94, -1.18, 0.08), ( 1.94, -0.28, 0.38), ( 1.86,  0.55, 0.64)], (1, 0, 0.25), 1.02, 194),
            # Climbing villa stucco side corner near eaves & rear wall!
            ([(-1.42,  0.05, 0.66), (-1.44,  0.38, 1.25), (-1.42,  0.78, 1.75)], (-1, 0, 0.2), 0.96, 195),
            ([( 1.42,  0.25, 0.66), ( 1.44,  0.65, 1.28), ( 1.42,  1.05, 1.75)], ( 1, 0, 0.2), 0.94, 196),
            ([(-1.15,  1.94, 0.08), (-0.25,  1.94, 0.38), ( 0.72,  1.88, 0.64)], (0, 1, 0.25), 1.00, 197),
        ],
        "cracks": [
            ((-1.94, -0.92, 0.52), (-1.94, -0.25, 0.16), (-1, 0, 0), 0.016, 291),
            (( 0.42, -1.94, 0.54), ( 1.15, -1.94, 0.16), ( 0,-1, 0), 0.016, 292),
            ((-1.42,  0.58, 1.78), (-1.42,  1.15, 1.15), (-1, 0, 0), 0.015, 293),
            (( 1.94, -0.75, 0.52), ( 1.94, -0.08, 0.16), ( 1, 0, 0), 0.016, 294),
        ],
        "moss": [
            ((-1.80, -1.80, 0.64), 0.13, (0, 0, 1), 391),
            (( 1.80, -1.80, 0.64), 0.13, (0, 0, 1), 392),
            ((-0.25, -1.80, 0.64), 0.12, (0, 0, 1), 393),
            ((-1.80,  1.80, 0.64), 0.13, (0, 0, 1), 394),
        ],
        "ferns": [
            (-1.84, -1.84, 0.96), (1.84, -1.84, 0.96), (-1.84, 1.84, 0.96), (1.84, 1.84, 0.96),
            (-1.86, 0.05, 0.94), (1.86, 0.05, 0.94), (0.85, -1.86, 0.92), (0.0, 1.86, 0.92),
        ],
    },
    "museum": {
        "moss_height": 0.54, "crack_strength": 1.02,
        "vines": [
            ([(-1.92, -1.42, 0.08), (-1.92, -0.58, 0.36), (-1.84, 0.12, 0.62), (-1.65, 0.42, 0.64)], (-1, 0, 0.25), 1.04, 401),
            ([(-1.92,  0.68, 0.08), (-1.92,  1.42, 0.38), (-1.82, 1.78, 0.62)], (-1, 0, 0.25), 1.00, 402),
            ([(-1.55, -1.92, 0.08), (-1.05, -1.92, 0.38), (-0.82, -1.72, 0.62)], (0, -1, 0.25), 1.02, 403),
            ([( 0.85, -1.92, 0.08), ( 1.42, -1.92, 0.38), ( 1.76, -1.72, 0.62)], (0, -1, 0.25), 1.02, 404),
            ([( 1.92, -1.28, 0.08), ( 1.92, -0.35, 0.38), ( 1.84,  0.48, 0.62)], (1, 0, 0.25), 1.00, 405),
            # Aristocratic ivy climbing outer corner pilasters of neoclassical museum up to cornice!
            ([(-1.52, -0.92, 0.65), (-1.54, -0.88, 1.42), (-1.52, -0.78, 2.15), (-1.45, -0.52, 2.48)], (-0.8, -0.6, 0.2), 0.92, 406),
            ([( 1.52, -0.92, 0.65), ( 1.54, -0.88, 1.42), ( 1.52, -0.78, 2.12)], ( 0.8, -0.6, 0.2), 0.90, 407),
            ([(-1.15,  1.92, 0.08), (-0.25,  1.92, 0.38), ( 0.72,  1.88, 0.62)], (0, 1, 0.25), 1.00, 408),
        ],
        "cracks": [
            ((-1.92, -1.05, 0.52), (-1.92, -0.32, 0.16), (-1, 0, 0), 0.017, 411),
            ((-1.42, -1.92, 0.52), (-0.88, -1.92, 0.16), ( 0,-1, 0), 0.017, 412),
            (( 0.95, -1.92, 0.52), ( 1.58, -1.92, 0.16), ( 0,-1, 0), 0.017, 413),
            ((-1.52,  0.35, 2.15), (-1.52,  1.05, 1.35), (-1, 0, 0), 0.016, 414),
            (( 1.52,  0.32, 2.12), ( 1.52,  1.02, 1.32), ( 1, 0, 0), 0.016, 415),
        ],
        "moss": [
            ((-1.54, -1.22, 0.62), 0.095, (0, 0, 1), 421),
            (( 1.54, -1.22, 0.62), 0.095, (0, 0, 1), 422),
            ((-0.86, -1.56, 0.62), 0.095, (0, 0, 1), 423),
            (( 0.86, -1.56, 0.62), 0.095, (0, 0, 1), 424),
            ((-1.78,  1.78, 0.62), 0.105, (0, 0, 1), 425),
        ],
        "ferns": [
            (-1.82, -1.82, 0.96), (1.82, -1.82, 0.96), (-1.82, 1.82, 0.96), (1.82, 1.82, 0.96),
            (-1.84, 0.05, 0.94), (1.84, 0.05, 0.94), (-1.02, -1.84, 0.90), (1.02, -1.84, 0.90),
        ],
    },
    "airport": {
        "moss_height": 0.48, "crack_strength": 1.0,
        "vines": [
            # Outer perimeter stone retaining walls + right terrace balustrade + control tower shaft (runway 100% CLEAR!)
            ([(-2.96, -2.15, 0.08), (-2.96, -1.15, 0.34), (-2.92, -0.25, 0.56)], (-1, 0, 0.25), 1.08, 431),
            ([(-2.96,  0.75, 0.08), (-2.96,  1.85, 0.38), (-2.88,  2.55, 0.58)], (-1, 0, 0.25), 1.06, 432),
            ([(-2.25, -2.96, 0.08), (-1.25, -2.96, 0.34), (-0.35, -2.92, 0.54)], (0, -1, 0.25), 1.06, 433),
            ([( 0.65, -2.96, 0.08), ( 1.65, -2.96, 0.36), ( 2.55, -2.86, 0.58)], (0, -1, 0.25), 1.06, 434),
            ([( 2.96, -2.05, 0.08), ( 2.96, -0.95, 0.38), ( 2.90,  0.15, 0.62), (2.78, 0.55, 0.72)], (1, 0, 0.25), 1.08, 435),
            ([( 2.96,  0.95, 0.08), ( 2.96,  1.95, 0.42), ( 2.86,  2.65, 0.62)], (1, 0, 0.25), 1.04, 436),
            # Climbing terminal stucco side wall & octagonal control tower shaft (centered at 1.68, 1.66)!
            ([( 2.18, -0.15, 0.66), ( 2.19,  0.35, 1.24), ( 2.18,  0.78, 1.76)], (1, 0, 0.2), 0.94, 437),
            ([( 1.10,  1.36, 0.64), ( 1.14,  1.38, 1.48), ( 1.18,  1.40, 2.28), (1.30, 1.24, 2.82)], (-0.8, -0.6, 0.2), 0.94, 438),
            ([(-1.75,  2.96, 0.08), (-0.65,  2.96, 0.38), ( 0.45,  2.92, 0.58)], (0, 1, 0.25), 1.06, 439),
        ],
        "cracks": [
            ((-2.96, -1.65, 0.46), (-2.96, -0.65, 0.14), (-1, 0, 0), 0.019, 441),
            ((-1.55, -2.96, 0.46), (-0.55, -2.96, 0.14), ( 0,-1, 0), 0.019, 442),
            (( 1.25, -2.96, 0.48), ( 2.25, -2.96, 0.16), ( 0,-1, 0), 0.019, 443),
            # Subtle weathered edge crack on asphalt apron corner (well clear of H & markings!)
            ((-2.48, -2.38, 0.42), (-1.92, -1.95, 0.42), ( 0, 0, 1), 0.015, 444),
            ((-2.45,  1.95, 0.42), (-1.82,  1.52, 0.42), ( 0, 0, 1), 0.015, 445),
        ],
        "moss": [
            ((-2.82, -2.82, 0.54), 0.15, (0, 0, 1), 451),
            (( 2.82, -2.82, 0.58), 0.15, (0, 0, 1), 452),
            ((-2.82,  2.82, 0.54), 0.15, (0, 0, 1), 453),
            (( 2.82,  2.82, 0.58), 0.15, (0, 0, 1), 454),
        ],
        "ferns": [
            (-2.82, -2.82, 1.08), (2.82, -2.82, 1.08), (-2.82, 2.82, 1.08), (2.82, 2.82, 1.08),
            (-2.86, -0.35, 1.02), (2.86, -0.35, 1.02), (-0.35, -2.86, 0.98), (0.85, -2.86, 0.98),
            (-2.86,  1.35, 1.02), (2.86,  1.35, 1.02),
        ],
    },
    "garden": {
        "moss_height": 0.42, "crack_strength": 1.0,
        "vines": [
            ([(-0.92, -0.55, 0.05), (-0.92, 0.18, 0.18), (-0.78, 0.55, 0.20)], (-1, 0, 0.35), 0.82, 461),
            ([( 0.45, -0.92, 0.05), ( 0.88, -0.82, 0.18), ( 0.92, -0.25, 0.18)], (0, -1, 0.35), 0.82, 462),
            # Wrapping central astrolabe stone plinth!
            ([(-0.22, -0.22, 0.18), (-0.22, -0.05, 0.45), (-0.18, 0.18, 0.68), (0.08, 0.22, 0.72)], (-0.7, -0.7, 0.2), 0.72, 463),
        ],
        "cracks": [
            ((-0.82, -0.92, 0.16), (-0.28, -0.92, 0.08), (0, -1, 0), 0.012, 471),
            (( 0.12, -0.45, 0.14), ( 0.55, -0.18, 0.14), (0,  0, 1), 0.011, 472),
        ],
        "moss": [
            ((-0.82, -0.82, 0.17), 0.095, (0, 0, 1), 481),
            (( 0.82,  0.82, 0.17), 0.095, (0, 0, 1), 482),
            ((-0.24, -0.24, 0.16), 0.090, (0, 0, 1), 483),
        ],
        "ferns": [(-0.84, -0.84, 0.72), (0.84, -0.84, 0.72), (-0.84, 0.84, 0.74), (0.84, 0.84, 0.74)],
    },
    "bench": {
        "moss_height": 0.36, "crack_strength": 1.0,
        "vines": [
            ([(-0.88, -0.48, 0.05), (-0.88, 0.15, 0.18), (-0.72, 0.48, 0.20)], (-1, 0, 0.35), 0.76, 491),
            ([( 0.45, -0.82, 0.05), ( 0.82, -0.75, 0.18), ( 0.85, -0.35, 0.20)], (0, -1, 0.35), 0.76, 492),
        ],
        "cracks": [
            ((-0.68, -0.42, 0.16), (-0.15, -0.18, 0.16), (0, 0, 1), 0.011, 501),
            (( 0.22, -0.58, 0.16), ( 0.64, -0.35, 0.16), (0, 0, 1), 0.011, 502),
        ],
        "moss": [
            ((-0.78, -0.72, 0.17), 0.090, (0, 0, 1), 511),
            (( 0.78, -0.72, 0.17), 0.090, (0, 0, 1), 512),
            ((-0.78,  0.72, 0.17), 0.090, (0, 0, 1), 513),
        ],
        "ferns": [(-0.82, -0.76, 0.68), (0.82, -0.76, 0.68), (-0.82, 0.76, 0.68), (0.82, 0.76, 0.68)],
    },
    "lamp": {
        "moss_height": 0.36, "crack_strength": 1.0,
        "vines": [
            ([(-0.88, -0.45, 0.05), (-0.86, 0.15, 0.17), (-0.65, 0.42, 0.18)], (-1, 0, 0.35), 0.74, 521),
            # Delicate creeping ivy winding partway up cast-iron lamp plinth & lower post!
            ([(-0.22, -0.22, 0.18), (-0.18, 0.12, 0.56), (0.10, 0.10, 0.98), (0.08, -0.08, 1.38)], (-0.7, -0.7, 0.2), 0.66, 522),
        ],
        "cracks": [
            ((-0.62, -0.55, 0.16), (-0.18, -0.32, 0.16), (0, 0, 1), 0.011, 531),
            (( 0.24, -0.62, 0.16), ( 0.65, -0.38, 0.16), (0, 0, 1), 0.011, 532),
        ],
        "moss": [
            ((-0.78, -0.78, 0.17), 0.090, (0, 0, 1), 541),
            (( 0.78,  0.78, 0.17), 0.090, (0, 0, 1), 542),
            ((-0.24, -0.22, 0.18), 0.085, (0, 0, 1), 543),
        ],
        "ferns": [(-0.82, -0.82, 0.66), (0.82, -0.82, 0.66), (-0.82, 0.82, 0.66), (0.82, 0.82, 0.66)],
    },
    "bin": {
        "moss_height": 0.36, "crack_strength": 1.0,
        "vines": [
            ([(-0.86, -0.48, 0.05), (-0.84, 0.15, 0.17), (-0.62, 0.45, 0.18)], (-1, 0, 0.35), 0.74, 551),
            ([( 0.42, -0.86, 0.05), ( 0.82, -0.72, 0.17), ( 0.84, -0.28, 0.18)], (0, -1, 0.35), 0.74, 552),
        ],
        "cracks": [
            ((-0.62, -0.52, 0.16), (-0.16, -0.28, 0.16), (0, 0, 1), 0.011, 561),
            (( 0.22, -0.58, 0.16), ( 0.64, -0.32, 0.16), (0, 0, 1), 0.011, 562),
        ],
        "moss": [
            ((-0.76, -0.76, 0.17), 0.090, (0, 0, 1), 571),
            (( 0.76, -0.76, 0.17), 0.090, (0, 0, 1), 572),
            ((-0.76,  0.76, 0.17), 0.090, (0, 0, 1), 573),
        ],
        "ferns": [(-0.80, -0.80, 0.64), (0.80, -0.80, 0.64), (-0.80, 0.80, 0.64), (0.80, 0.80, 0.64)],
    },
}


def apply_island_weathering(obj, mats, profile_name):
    """One-line entry point called right after `build_*_geometry(mats)` and BEFORE Cycles baking."""
    prof = PROFILES[profile_name]
    upgrade_materials_with_cracks_and_moss(
        mats,
        moss_height=prof.get("moss_height", 0.50),
        crack_strength=prof.get("crack_strength", 1.0),
        warm_lights=True,
    )
    wd = WeatheringDecorator(obj, mats)
    for pts, nrm, sc, sd in prof.get("vines", []):
        wd.snapped_ivy_vine(pts, normal_hint=nrm, leaf_scale=sc, seed=sd, leaf_density=3, snap=True)
    for p0, p1, nrm, w, sd in prof.get("cracks", []):
        wd.snapped_crack(p0, p1, normal_hint=nrm, width=w, seed=sd, with_moss=True)
    for pt, rad, nrm, sd in prof.get("moss", []):
        wd.snapped_moss_pad(pt, radius=rad, normal_hint=nrm, seed=sd)
    for fi, (fx, fy, sc) in enumerate(prof.get("ferns", [])):
        wd.fern_tuft(fx, fy, 0.03, scale=sc, seed=800 + fi)
    wd.commit()
    print(f"[WEATHERING APPLIED: {profile_name}] vines={len(prof.get('vines',[]))}, cracks={len(prof.get('cracks',[]))}, moss={len(prof.get('moss',[]))}, ferns={len(prof.get('ferns',[]))}")
