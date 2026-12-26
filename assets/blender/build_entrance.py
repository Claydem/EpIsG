"""Hero Sector V Building 1/5: 'Подземный вход' (entrance, 1x1 tile — Pure Neon AAA 2K PBR)
Hidden Coastal Crypt Entryway & Sunken Stair — Exact 1:1 Match to assets/concepts/entrance-spec.png!

ZERO All-Seeing Eyes, ZERO Masonic symbols — pure dark coastal ruin & Lovecraftian abyssal craft:
- A. Weathered granite flagstone entry apron (X, Y in [-0.95, +0.95], Z=0..0.16) with mossy joints & flanking boulders
- B. Rugged mossy coastal rock-mound crypt housing (Y=-0.42..+0.95, Z=0..1.52) composed of sculpted granite ledges,
     layered cyclopean stone boulders & organic turf roof cap
- C. Breakout 01: Arched rusticated granite crypt portal (front -Y face) with beveled stone piers, 11 wedge voussoirs,
     carved symmetrical wave-scroll spandrel reliefs & central raised 3D Ammonite-Spiral keystone
- D. Breakout 01 & 03: Recessed double wrought-iron barred crypt gate with curved filigree arch scrollwork, spear finials,
     riveted iron crossbars, draped tarnished-brass chain & oversized bronze padlock
- E. Breakout 02: Hollowed dark arched subterranean stair tunnel behind the gate with 5 descending wet stone steps,
     flanked by twin forged-iron wall lantern sconces glowing with warm honey-amber candlelight
- F. Breakout 03: Unified BVHTree 3D Weathering — dense cascading coastal ivy vines over left arch & rocky flanks,
     3D moss cushions, masonry cracks & sculpted coastal fern tufts on lower-right & upper-left rocky ledges
- 2K Cycles procedural PBR bake (entrance-{albedo,normal,spec,emissive}.webp) -> 1 draw call entrance.babylon + icon-entrance.png
"""
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _weathering_foliage import _make_mix, WeatheringDecorator, upgrade_materials_with_cracks_and_moss

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


# ---------------------------------------------------------------------------
# 1. Procedural Cycles PBR Shader Factory (Dark Coastal Crypt Palette)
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
        tc.location = (-1400, 0)
        mats[name] = m
        return m, nt, nodes, links, bsdf, tc

    def add_noise(nodes, links, vec_out, scale, detail=9.0, rough=0.68, dist=0.0):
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

    def add_bump(nodes, links, height_out, bsdf, strength=0.42, dist=0.015):
        b = nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        links.new(height_out, b.inputs['Height'])
        links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
        return b

    # Ancient coastal weathered granite, mossy hillside rock, carved arch trim & dark wet crypt stairs
    for vname, c0, c1, c2, moss_z, rough, b_str in (
        ("granite_mound",  (0.068, 0.072, 0.064), (0.168, 0.172, 0.152), (0.278, 0.280, 0.248), (0.65, 1.55), 0.84, 0.62),
        ("granite_ashlar", (0.092, 0.090, 0.080), (0.205, 0.198, 0.174), (0.325, 0.314, 0.276), (0.04, 0.44), 0.80, 0.50),
        ("granite_carved", (0.118, 0.114, 0.100), (0.248, 0.238, 0.208), (0.378, 0.362, 0.318), None,         0.76, 0.44),
        ("flagstone",      (0.088, 0.086, 0.076), (0.198, 0.192, 0.168), (0.308, 0.298, 0.264), (0.02, 0.22), 0.82, 0.46),
        ("stair_wet",      (0.022, 0.026, 0.025), (0.056, 0.062, 0.058), (0.098, 0.105, 0.096), None,         0.54, 0.48),
    ):
        m, nt, nodes, links, bsdf, tc = make_base(vname)
        nb = add_noise(nodes, links, tc.outputs['Object'], 4.8, detail=9.0, rough=0.70, dist=0.30)
        nf = add_noise(nodes, links, tc.outputs['Object'], 24.0, detail=6.0, rough=0.74)
        vr = nodes.new('ShaderNodeTexVoronoi')
        vr.feature = 'DISTANCE_TO_EDGE'
        vr.inputs['Scale'].default_value = 4.2
        links.new(tc.outputs['Object'], vr.inputs['Vector'])
        cr = add_ramp(nodes, links, vr.outputs['Distance'], [(0.0, (0.24, 0.24, 0.24)), (0.028, (1.0, 1.0, 1.0))])
        _, ff, fa, fb, fo = _make_mix(nodes, 'FLOAT')
        ff.default_value = 0.35
        links.new(nb.outputs['Fac'], fa)
        links.new(nf.outputs['Fac'], fb)
        rp = add_ramp(nodes, links, fo, [(0.16, c0), (0.52, c1), (0.88, c2)])
        _, mcf, mca, mcb, mco = _make_mix(nodes, 'RGBA', 'MULTIPLY')
        mcf.default_value = 0.65
        links.new(rp.outputs['Color'], mca)
        links.new(cr.outputs['Color'], mcb)
        col_out = mco
        if moss_z is not None:
            sep = nodes.new('ShaderNodeSeparateXYZ')
            links.new(tc.outputs['Object'], sep.inputs['Vector'])
            nm = add_noise(nodes, links, tc.outputs['Object'], 3.2, detail=7.0, rough=0.68, dist=0.45)
            _, mf_f, mf_a, mf_b, mf_out = _make_mix(nodes, 'FLOAT')
            mf_f.default_value = 0.42
            links.new(sep.outputs['Z'], mf_a)
            links.new(nm.outputs['Fac'], mf_b)
            z0, z1 = moss_z
            if vname == "granite_mound":
                # Mossy emerald-olive turf clinging across top slopes of the hillside mound!
                zr = add_ramp(nodes, links, mf_out, [(z0, (1.0, 1.0, 1.0)), (z1, (0.24, 0.44, 0.14))])
            else:
                zr = add_ramp(nodes, links, sep.outputs['Z'], [(z0, (0.22, 0.38, 0.14)), (z1, (1.0, 1.0, 1.0))])
            _, mmf, mma, mmb, mmo = _make_mix(nodes, 'RGBA', 'MULTIPLY')
            mmf.default_value = 0.78
            links.new(col_out, mma)
            links.new(zr.outputs['Color'], mmb)
            col_out = mmo
        links.new(col_out, bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough
        add_bump(nodes, links, fo, bsdf, strength=b_str, dist=0.016)

    # Organic hillside turf / dense deep moss cap
    m, nt, nodes, links, bsdf, tc = make_base("moss_turf")
    nm1 = add_noise(nodes, links, tc.outputs['Object'], 8.5, detail=10.0, rough=0.74, dist=0.35)
    rp_m = add_ramp(nodes, links, nm1.outputs['Fac'], [
        (0.18, (0.036, 0.088, 0.022)),
        (0.54, (0.085, 0.168, 0.042)),
        (0.86, (0.145, 0.232, 0.064)),
    ])
    links.new(rp_m.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.90
    add_bump(nodes, links, nm1.outputs['Fac'], bsdf, strength=0.45, dist=0.014)

    # Oxidized forged black wrought iron (bars, filigree scrollwork, sconce brackets)
    m, nt, nodes, links, bsdf, tc = make_base("iron_forged")
    ni = add_noise(nodes, links, tc.outputs['Object'], 16.0, detail=7.0, rough=0.65, dist=0.22)
    ri = add_ramp(nodes, links, ni.outputs['Fac'], [
        (0.20, (0.032, 0.028, 0.026)),
        (0.56, (0.072, 0.064, 0.058)),
        (0.88, (0.145, 0.095, 0.064)),  # subtle coastal rust patina
    ])
    links.new(ri.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.84
    bsdf.inputs['Roughness'].default_value = 0.56
    add_bump(nodes, links, ni.outputs['Fac'], bsdf, strength=0.24, dist=0.008)

    # Tarnished antique brass / patinated bronze (heavy padlock, chain links, lantern rim)
    m, nt, nodes, links, bsdf, tc = make_base("brass_aged")
    nb2 = add_noise(nodes, links, tc.outputs['Object'], 18.0, detail=6.0, rough=0.58)
    rb2 = add_ramp(nodes, links, nb2.outputs['Fac'], [
        (0.18, (0.165, 0.118, 0.044)),
        (0.55, (0.345, 0.248, 0.095)),
        (0.88, (0.505, 0.378, 0.155)),
    ])
    links.new(rb2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.88
    bsdf.inputs['Roughness'].default_value = 0.36
    add_bump(nodes, links, nb2.outputs['Fac'], bsdf, strength=0.14, dist=0.005)

    # Pitch-dark abyssal crypt interior void
    m, nt, nodes, links, bsdf, tc = make_base("crypt_void")
    bsdf.inputs['Base Color'].default_value = (0.006, 0.008, 0.009, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.98

    # Warm honey-amber lantern sconce glass (calibrated for AgX — warm golden glow, zero white burnout!)
    m, nt, nodes, links, bsdf, tc = make_base("lantern_amber")
    bsdf.inputs['Base Color'].default_value = (0.94, 0.56, 0.16, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.50, 0.10, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 2.6

    # Coastal emerald fern fronds (3D sculpted foliage)
    m, nt, nodes, links, bsdf, tc = make_base("fern_green")
    nf2 = add_noise(nodes, links, tc.outputs['Object'], 14.0, detail=6.0, rough=0.62)
    rf2 = add_ramp(nodes, links, nf2.outputs['Fac'], [
        (0.20, (0.045, 0.125, 0.032)),
        (0.58, (0.098, 0.228, 0.056)),
        (0.88, (0.165, 0.310, 0.088)),
    ])
    links.new(rf2.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.58
    add_bump(nodes, links, nf2.outputs['Fac'], bsdf, strength=0.22, dist=0.006)

    return mats


# ---------------------------------------------------------------------------
# 2. Architectural & Sculptural BMesh Builder
# ---------------------------------------------------------------------------
class EntranceBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.mat_idx = {}
        self.mat_list = []

    def mi(self, k):
        if k not in self.mat_idx:
            self.mat_idx[k] = len(self.mat_list)
            self.mat_list.append(k)
        return self.mat_idx[k]

    def _add(self, b2, mk, smooth=False):
        idx = self.mi(mk)
        vm = {}
        for v in b2.verts:
            vm[v] = self.bm.verts.new(v.co)
        for f in b2.faces:
            try:
                nf = self.bm.faces.new([vm[v] for v in f.verts])
                nf.material_index = idx
                nf.smooth = smooth
            except ValueError:
                pass
        b2.free()

    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0, 0, 0), bevel=0.012, segs=2, smooth=False):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(sx, sy, sz), verts=b2.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(b2, geom=list(b2.edges), offset=min(bevel, min(sx, sy, sz) * 0.34),
                            segments=segs, affect='EDGES', clamp_overlap=True)
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def cyl(self, mk, cx, cy, cz, r1, r2, h, segs=12, rot=(0, 0, 0), smooth=True):
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=smooth)

    def rock(self, mk, cx, cy, cz, rx, ry, rz, seed=1, subdiv=2, roughness=0.22, rot=(0, 0, 0)):
        """Organic chiseled coastal granite boulder with faceted cleavage planes."""
        rng = random.Random(seed)
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=subdiv, radius=1.0)
        # Apply directional rock facets so it reads as craggy coastal granite, not a smooth ball!
        planes = [(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized(),
                   rng.uniform(0.68, 0.92)) for _ in range(7)]
        for v in b2.verts:
            p = v.co.copy()
            for pn, pd in planes:
                d = p.dot(pn)
                if d > pd:
                    p -= pn * ((d - pd) * 0.65)
            jit = 1.0 + rng.uniform(-roughness, roughness)
            v.co = Vector((p.x * rx * jit, p.y * ry * jit, p.z * rz * jit))
            if v.co.z < -rz * 0.82:
                v.co.z = -rz * 0.82
        if any(rot):
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Euler(rot, 'XYZ').to_matrix(), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(cx, cy, cz), verts=b2.verts)
        self._add(b2, mk, smooth=False)

    def tube(self, mk, pts, radius=0.025, segs=8, closed=False, smooth=True):
        pts_v = [Vector(p) for p in pts]
        n = len(pts_v)
        if n < 2:
            return
        b2 = bmesh.new()
        rings = []
        prev_u = None
        for i, p in enumerate(pts_v):
            if i == 0:
                t = (pts_v[1] - pts_v[0]).normalized()
            elif i == n - 1:
                t = (pts_v[-1] - pts_v[-2]).normalized()
            else:
                t = (pts_v[i + 1] - pts_v[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0, 0, 1))
            if prev_u is None:
                up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                u = t.cross(up).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                u = u.normalized() if u.length > 1e-6 else t.cross(Vector((0, 0, 1))).normalized()
            prev_u = u
            v = t.cross(u).normalized()
            r = radius(i / max(1, n - 1)) if callable(radius) else radius
            rings.append([b2.verts.new(p + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * r) for k in range(segs)])
        for i in range(n if closed else n - 1):
            ni = (i + 1) % n
            for k in range(segs):
                nk = (k + 1) % segs
                b2.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
        if not closed:
            b2.faces.new(tuple(reversed(rings[0])))
            b2.faces.new(rings[-1])
        self._add(b2, mk, smooth=smooth)

    def lantern_sconce(self, lx, ly, lz, side_sgn):
        """Breakout 02: Wrought-iron wall bracket & hexagonal glowing amber lantern sconce."""
        # Wall iron backplate & curved scroll arm
        self.box("iron_forged", lx, ly + 0.03, lz + 0.04, 0.06, 0.02, 0.16, bevel=0.004)
        arm_pts = [
            (lx, ly + 0.02, lz + 0.09),
            (lx, ly - 0.04, lz + 0.13),
            (lx, ly - 0.09, lz + 0.10),
        ]
        self.tube("iron_forged", arm_pts, radius=0.011, segs=6)
        # Scroll brace underneath
        brace = [(lx, ly + 0.02, lz - 0.03), (lx, ly - 0.05, lz + 0.02), (lx, ly - 0.08, lz + 0.08)]
        self.tube("iron_forged", brace, radius=0.008, segs=6)
        # Hexagonal peaked bronze cap, lantern cage posts, glowing amber glass core & base finial
        cx_l, cy_l = lx, ly - 0.09
        self.cyl("iron_forged", cx_l, cy_l, lz + 0.08, 0.058, 0.012, 0.055, segs=6, smooth=False)
        self.cyl("brass_aged",  cx_l, cy_l, lz + 0.052, 0.054, 0.054, 0.012, segs=6, smooth=False)
        self.cyl("lantern_amber", cx_l, cy_l, lz - 0.012, 0.036, 0.044, 0.115, segs=6, smooth=False)
        for k in range(6):
            a = k * (math.pi / 3.0)
            self.tube("iron_forged", [
                (cx_l + math.cos(a) * 0.050, cy_l + math.sin(a) * 0.050, lz + 0.052),
                (cx_l + math.cos(a) * 0.042, cy_l + math.sin(a) * 0.042, lz - 0.072),
            ], radius=0.0055, segs=5)
        self.cyl("iron_forged", cx_l, cy_l, lz - 0.082, 0.048, 0.014, 0.036, segs=6, smooth=False)

    def fern_tuft(self, fx, fy, fz, scale=1.0, seed=10):
        """Breakout 03: Sculptural 3D coastal fern tuft with gracefully arching pinnate fronds."""
        rng = random.Random(seed)
        n_fronds = 7
        for i in range(n_fronds):
            ang = (2.0 * math.pi * i / n_fronds) + rng.uniform(-0.25, 0.25)
            flen = rng.uniform(0.22, 0.34) * scale
            rise = rng.uniform(0.14, 0.24) * scale
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy, dx
            # Central fern stem
            stem = []
            for s in range(6):
                t = s / 5.0
                r = t * flen
                z = fz + math.sin(t * math.pi * 0.78) * rise - 0.04 * (t ** 2) * scale
                stem.append((fx + dx * r, fy + dy * r, z))
            self.tube("fern_green", stem, radius=lambda u: 0.007 * scale * (1.0 - 0.65 * u), segs=4)
            # Paired pinnate leaflets fanning off both sides of the arching frond!
            b2 = bmesh.new()
            for s in range(1, 5):
                t = s / 5.0
                r = t * flen
                z = fz + math.sin(t * math.pi * 0.78) * rise - 0.04 * (t ** 2) * scale
                base = Vector((fx + dx * r, fy + dy * r, z))
                lw = (0.072 * math.sin(t * math.pi) + 0.018) * scale
                lh = 0.032 * scale
                for side in (-1.0, 1.0):
                    v0 = b2.verts.new(base)
                    v1 = b2.verts.new(base + Vector((dx * lh + px * side * lw * 0.65, dy * lh + py * side * lw * 0.65, 0.012 * scale)))
                    v2 = b2.verts.new(base + Vector((dx * lh * 1.4 + px * side * lw, dy * lh * 1.4 + py * side * lw, -0.008 * scale)))
                    v3 = b2.verts.new(base + Vector((dx * lh * 0.4 + px * side * lw * 0.55, dy * lh * 0.4 + py * side * lw * 0.55, -0.006 * scale)))
                    try:
                        b2.faces.new((v0, v1, v2, v3))
                    except ValueError:
                        pass
            self._add(b2, "fern_green", smooth=False)

    # ------------------------------------------------------------------
    # Build Complete Hidden Coastal Crypt Entryway (1x1 Tile, Faces -Y!)
    # ------------------------------------------------------------------
    def build_all(self):
        rng = random.Random(510)

        # === A. WEATHERED GRANITE FLAGSTONE ENTRY APRON & BASE FOOTING (Z=0..0.16) ===
        self.box("granite_mound", 0.0, 0.16, 0.08, 1.84, 1.54, 0.16, bevel=0.015)
        # Beveled irregular flagstones paving the front landing (Y = -0.94..-0.40, X = -0.68..+0.68)
        flag_rows = [
            (-0.80, [(-0.46, 0.34, 0.25), (-0.11, 0.31, 0.26), (0.22, 0.30, 0.25), (0.52, 0.26, 0.24)]),
            (-0.54, [(-0.44, 0.38, 0.24), (-0.04, 0.36, 0.25), (0.34, 0.36, 0.24)]),
        ]
        for ry_f, slabs in flag_rows:
            for rx_f, sw, sd in slabs:
                self.box("flagstone", rx_f, ry_f, 0.085 + rng.uniform(-0.006, 0.007),
                         sw, sd, 0.17, rot=(0, 0, rng.uniform(-0.03, 0.03)), bevel=0.014)

        # === B. HOLLOWED SUBTERRANEAN CRYPT VAULT & DESCENDING STONE STAIRS (Breakout 02!) ===
        # Back & side dark interior stone vault walls forming a deep sunken stair shaft
        self.box("crypt_void", 0.0,  0.46, 0.62, 0.88, 0.12, 1.12, bevel=0.0)   # pitch-dark abyssal back wall
        self.box("stair_wet", -0.45, 0.08, 0.56, 0.12, 0.88, 1.06, bevel=0.01)  # left tunnel lining
        self.box("stair_wet",  0.45, 0.08, 0.56, 0.12, 0.88, 1.06, bevel=0.01)  # right tunnel lining
        self.box("stair_wet",  0.0,  0.10, 1.12, 0.94, 0.88, 0.12, bevel=0.01)  # barrel vault stone ceiling
        # 5 wet stone steps descending into the dark underground behind the wrought-iron gate!
        for k_s in range(5):
            sy_s = -0.34 + k_s * 0.145
            sz_s = 0.16 - k_s * 0.042
            self.box("stair_wet", 0.0, sy_s, sz_s * 0.5, 0.82, 0.16, max(0.04, sz_s), bevel=0.008)

        # === C. BREAKOUT 01: RUSTICATED GRANITE ARCHED PORTAL & AMMONITE KEYSTONE (Y = -0.46) ===
        # Massive flanking stone piers with individual rusticated ashlar courses!
        for sgn in (-1.0, 1.0):
            px_p = sgn * 0.54
            for row_i in range(5):
                rz_p = 0.24 + row_i * 0.165
                w_p = 0.26 + (0.025 if row_i % 2 == 0 else -0.012)
                self.box("granite_ashlar", px_p, -0.46, rz_p, w_p, 0.30, 0.155, bevel=0.014)
            # Molded pier base plinth & stepped impost capital supporting arch springer!
            self.box("granite_carved", px_p, -0.48, 0.17, 0.32, 0.34, 0.09, bevel=0.012)
            self.box("granite_carved", px_p, -0.48, 0.99, 0.33, 0.35, 0.09, bevel=0.012)
            # Outer buttress wing stones flanking the portal into the hillside
            self.box("granite_ashlar", sgn * 0.72, -0.32, 0.48, 0.22, 0.42, 0.68, bevel=0.018)

        # Semicircular rusticated stone arch ring (11 individual beveled wedge voussoirs!)
        arch_cy = -0.47
        arch_cz = 0.66
        arch_r  = 0.455
        n_v = 11
        for i_v in range(n_v):
            if i_v == n_v // 2:
                continue  # leave crown slot for the carved Ammonite keystone!
            ang = math.pi * (0.06 + 0.88 * (i_v / (n_v - 1)))
            vx = -math.cos(ang) * (arch_r + 0.075)
            vz = arch_cz + math.sin(ang) * (arch_r + 0.075)
            self.box("granite_ashlar", vx, arch_cy, vz, 0.145, 0.30, 0.155,
                     rot=(0, ang - math.pi * 0.5, 0), bevel=0.012)
        # Molded inner archivolt bead framing the arch opening
        av_pts = [(-math.cos(math.pi * (k / 20.0)) * (arch_r - 0.01), arch_cy - 0.14,
                   arch_cz + math.sin(math.pi * (k / 20.0)) * (arch_r - 0.01)) for k in range(21)]
        self.tube("granite_carved", av_pts, radius=0.026, segs=8)
        # Outer decorative hood molding & twin symmetrical carved wave-scroll spandrel reliefs!
        hm_pts = [(-math.cos(math.pi * (k / 20.0)) * (arch_r + 0.16), arch_cy - 0.14,
                   arch_cz + math.sin(math.pi * (k / 20.0)) * (arch_r + 0.16)) for k in range(21)]
        self.tube("granite_carved", hm_pts, radius=0.024, segs=8)
        for sgn in (-1.0, 1.0):
            # Symmetrical S-scroll carving along upper arch spandrel (zero eyes!)
            sc_pts = []
            for k in range(16):
                t = k / 15.0
                ang_s = math.pi * (0.14 + 0.28 * t)
                rad_s = arch_r + 0.085 + math.sin(t * 2.0 * math.pi) * 0.026
                sc_pts.append((sgn * math.cos(ang_s) * rad_s, arch_cy - 0.162, arch_cz + math.sin(ang_s) * rad_s))
            self.tube("granite_carved", sc_pts, radius=0.017, segs=7)

        # Central Raised Sculpted AMMONITE-SPIRAL KEYSTONE at the Crown of the Arch!
        kz = arch_cz + arch_r + 0.095
        self.box("granite_carved", 0.0, arch_cy - 0.03, kz, 0.22, 0.34, 0.24, bevel=0.014)
        # Crisp multi-turn 3D spiral Ammonite fossil relief carved proudly on the front of the keystone!
        amm_pts = []
        for k in range(28):
            t = k / 27.0
            a = t * 2.75 * math.pi + 0.4
            r = 0.010 + 0.072 * t
            amm_pts.append((math.cos(a) * r, arch_cy - 0.205 - 0.012 * (1.0 - t), kz + math.sin(a) * r))
        self.tube("granite_carved", amm_pts, radius=lambda u: 0.010 + 0.013 * u, segs=7)
        # Granite lintel/cap molding spanning behind keystone into rocky hillside
        self.box("granite_ashlar", 0.0, -0.34, 1.24, 1.18, 0.26, 0.14, bevel=0.014)

        # === D. BREAKOUT 01 & 03: RECESSED WROUGHT-IRON DOUBLE GATE, FILIGREE & BRASS PADLOCK ===
        gy = -0.37
        # Outer iron arched frame + central meeting stiles + 3 horizontal riveted lock rails
        self.tube("iron_forged", [(-math.cos(math.pi * (k / 20.0)) * 0.415, gy,
                                   arch_cz + math.sin(math.pi * (k / 20.0)) * 0.415) for k in range(21)],
                  radius=0.016, segs=7)
        for sx_f in (-0.415, -0.016, 0.016, 0.415):
            top_z = arch_cz + math.sqrt(max(0.0, 0.415 * 0.415 - sx_f * sx_f))
            self.tube("iron_forged", [(sx_f, gy, 0.16), (sx_f, gy, top_z)], radius=0.013, segs=6)
        for rz_b in (0.20, 0.56, 0.72):
            self.box("iron_forged", 0.0, gy, rz_b, 0.83, 0.022, 0.028, bevel=0.003)
        # 8 vertical wrought-iron pickets with forged spear finials & riveted collars
        for vx_p in (-0.33, -0.24, -0.15, -0.08, 0.08, 0.15, 0.24, 0.33):
            top_z = arch_cz + math.sqrt(max(0.0, 0.410 * 0.410 - vx_p * vx_p))
            self.tube("iron_forged", [(vx_p, gy, 0.19), (vx_p, gy, top_z)], radius=0.0085, segs=6)
            self.cyl("iron_forged", vx_p, gy, 0.76, 0.013, 0.002, 0.055, segs=4, smooth=False)
        # Intricate wrought-iron S-scroll filigree curves inside the semicircular arch tympanum!
        for sgn in (-1.0, 1.0):
            for rad_f, z_off in ((0.14, 0.84), (0.09, 0.93)):
                scr = [(sgn * (0.14 + math.cos(k * 0.48) * rad_f * 0.7), gy,
                        z_off + math.sin(k * 0.48) * rad_f * 0.65) for k in range(14)]
                self.tube("iron_forged", scr, radius=0.0065, segs=5)
        # Draped Heavy Tarnished-Brass Chain looped across central bars + Oversized Brass Padlock!
        chain_pts = [
            (-0.15, gy - 0.015, 0.61), (-0.08, gy - 0.025, 0.55), (0.0, gy - 0.028, 0.52),
            (0.08, gy - 0.025, 0.55),  (0.15, gy - 0.015, 0.61),
        ]
        self.tube("brass_aged", chain_pts, radius=0.011, segs=6)
        for i_c in range(7):
            t_c = i_c / 6.0
            cx_c = -0.13 + 0.26 * t_c
            cz_c = 0.60 - math.sin(t_c * math.pi) * 0.075
            self.box("brass_aged", cx_c, gy - 0.024, cz_c, 0.024, 0.016, 0.032,
                     rot=(0, 0.3 if i_c % 2 == 0 else -0.3, 0), bevel=0.004)
        # Heavy Antique Brass Padlock hanging dead center on the iron bars!
        self.box("brass_aged", 0.0, gy - 0.032, 0.465, 0.068, 0.034, 0.082, bevel=0.008)
        shackle = [(math.cos(math.pi * (k / 10.0)) * 0.022, gy - 0.030, 0.505 + math.sin(math.pi * (k / 10.0)) * 0.030) for k in range(11)]
        self.tube("iron_forged", shackle, radius=0.0065, segs=6)

        # === E. BREAKOUT 02: TWIN WARM GLOWING FORGED-IRON LANTERN SCONCES ===
        self.lantern_sconce(-0.55, -0.61, 0.68, -1.0)
        self.lantern_sconce( 0.55, -0.61, 0.68,  1.0)

        # === F. RUGGED MOSSY COASTAL ROCK MOUND & BOULDER FLANKS ENCLOSING THE CRYPT ===
        # Sculptural rocky earth hill rising seamlessly behind & over the portal arch (staying cleanly inside [-0.95, +0.95]!)
        mound_rocks = [
            # Main vaulted rocky hillside crest behind & above the crypt arch
            ("granite_mound",  0.00,  0.28, 1.04, 0.72, 0.58, 0.46, 101, 0.18),
            ("granite_mound", -0.44,  0.22, 0.92, 0.48, 0.56, 0.46, 102, 0.22),
            ("granite_mound",  0.44,  0.24, 0.90, 0.48, 0.56, 0.44, 103, 0.22),
            ("granite_mound",  0.00,  0.56, 0.68, 0.84, 0.36, 0.56, 104, 0.20),
            # Craggy left (-X) boulder cliff walls tumbling down beside the flagstone landing
            ("granite_mound", -0.68,  0.28, 0.56, 0.26, 0.58, 0.52, 105, 0.24),
            ("granite_mound", -0.74, -0.22, 0.46, 0.22, 0.38, 0.42, 106, 0.24),
            ("granite_mound", -0.76, -0.58, 0.26, 0.19, 0.24, 0.24, 107, 0.26),
            # Craggy right (+X) boulder slope & rocky terrace
            ("granite_mound",  0.68,  0.26, 0.54, 0.26, 0.58, 0.50, 108, 0.24),
            ("granite_mound",  0.74, -0.22, 0.42, 0.22, 0.36, 0.38, 109, 0.24),
            ("granite_mound",  0.76, -0.56, 0.22, 0.18, 0.24, 0.21, 110, 0.26),
            # Rear rugged granite cliff blocks backing up the hillside mound
            ("granite_mound", -0.52,  0.72, 0.42, 0.36, 0.22, 0.40, 111, 0.22),
            ("granite_mound",  0.52,  0.72, 0.40, 0.36, 0.22, 0.38, 112, 0.22),
            ("granite_mound",  0.00,  0.76, 0.48, 0.44, 0.18, 0.44, 113, 0.22),
            # Lush mossy turf caps hugging the top crown of the crypt hillside
            ("moss_turf",     -0.12,  0.22, 1.38, 0.56, 0.44, 0.18, 114, 0.16),
            ("moss_turf",      0.34,  0.28, 1.24, 0.38, 0.38, 0.15, 115, 0.16),
            ("moss_turf",     -0.46,  0.14, 1.20, 0.34, 0.36, 0.15, 116, 0.16),
            ("moss_turf",      0.04,  0.54, 1.12, 0.52, 0.28, 0.16, 117, 0.16),
        ]
        for mk_r, cx_r, cy_r, cz_r, rx_r, ry_r, rz_r, sd_r, rg_r in mound_rocks:
            self.rock(mk_r, cx_r, cy_r, cz_r, rx_r, ry_r, rz_r, seed=sd_r, subdiv=2, roughness=rg_r)

        # === G. BREAKOUT 03: SCULPTED 3D COASTAL FERN TUFTS ===
        self.fern_tuft( 0.72, -0.44, 0.34, scale=0.92, seed=201)  # lush right boulder fern!
        self.fern_tuft(-0.64,  0.06, 1.12, scale=0.86, seed=202)  # upper-left hillside crest fern!
        self.fern_tuft( 0.56,  0.48, 1.02, scale=0.72, seed=203)  # rear-right mound fern

    def to_object(self, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new("EntranceMesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for mk in self.mat_list:
            me.materials.append(mats[mk])
        obj = bpy.data.objects.new("Entrance", me)
        bpy.context.collection.objects.link(obj)

        # === H. UNIFIED BVHTree 3D WEATHERING: CASCADING IVY, MOSS PADS & STONE CRACKS ===
        upgrade_materials_with_cracks_and_moss(mats, moss_height=0.42, crack_strength=0.60, warm_lights=False)
        dec = WeatheringDecorator(obj, mats)
        # Cascading emerald ivy vines draping over the upper-left arch shoulder & right rocky slope!
        dec.snapped_ivy_vine(
            [(-0.22, -0.34, 1.38), (-0.42, -0.46, 1.16), (-0.54, -0.56, 0.88),
             (-0.62, -0.58, 0.56), (-0.58, -0.62, 0.26)],
            normal_hint=(-0.3, -0.9, 0.2), leaf_scale=0.78, leaf_density=4, seed=521
        )
        dec.snapped_ivy_vine(
            [(-0.08, -0.18, 1.46), (-0.36, -0.32, 1.24), (-0.64, -0.36, 0.86),
             (-0.74, -0.44, 0.46)],
            normal_hint=(-0.6, -0.7, 0.3), leaf_scale=0.75, leaf_density=4, seed=522
        )
        dec.snapped_ivy_vine(
            [(0.28, -0.26, 1.32), (0.48, -0.42, 1.08), (0.64, -0.44, 0.72),
             (0.70, -0.48, 0.36)],
            normal_hint=(0.5, -0.8, 0.2), leaf_scale=0.75, leaf_density=3, seed=523
        )
        dec.snapped_ivy_vine(
            [(0.10, 0.16, 1.48), (0.42, 0.18, 1.22), (0.72, 0.10, 0.78),
             (0.76, -0.16, 0.42)],
            normal_hint=(0.8, -0.2, 0.4), leaf_scale=0.72, leaf_density=3, seed=524
        )
        # Lush 3D moss cushions hugging flagstone apron joints, arch shoulder & base rocks
        for mp_pt, mr, mnh, msd in (
            ((-0.56, -0.82, 0.17), 0.14, (0, 0, 1), 531),
            (( 0.54, -0.78, 0.17), 0.13, (0, 0, 1), 532),
            ((-0.30, -0.62, 0.17), 0.10, (0, 0, 1), 533),
            (( 0.32, -0.68, 0.17), 0.11, (0, 0, 1), 534),
            ((-0.34, -0.36, 1.32), 0.16, (0, -0.3, 1), 535),
            (( 0.38, -0.24, 1.26), 0.15, (0.2, -0.2, 1), 536),
        ):
            dec.snapped_moss_pad(mp_pt, radius=mr, normal_hint=mnh, seed=msd)
        # Masonry fissures along flagstone kerb & granite piers
        for pa_c, pb_c, nh_c, w_c, sd_c in (
            ((-0.26, -0.92, 0.14), (0.04, -0.92, 0.04), (0, -1, 0), 0.011, 541),
            (( 0.18, -0.92, 0.15), (0.44, -0.92, 0.05), (0, -1, 0), 0.011, 542),
            ((-0.56, -0.60, 0.88), (-0.48, -0.60, 0.42), (0, -1, 0), 0.010, 543),
        ):
            dec.snapped_crack(pa_c, pb_c, normal_hint=nh_c, width=w_c, seed=sd_c)
        dec.commit()
        return obj


# ---------------------------------------------------------------------------
# 3. 2K Cycles PBR Bake, entrance.babylon Export & icon-entrance.png
# ---------------------------------------------------------------------------
def bake_and_export(obj, mats, tex_size=2048):
    t_start = time.time()
    scene = bpy.context.scene
    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov = {"scene": scene, "active_object": obj, "object": obj, "selected_objects": [obj], "selected_editable_objects": [obj]}
    if win:
        ov["window"] = win

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.008)
        bpy.ops.object.mode_set(mode='OBJECT')

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 4
    scene.render.bake.use_clear = True

    it = bpy.data.images.new("BakeTmp", tex_size, tex_size, alpha=False, float_buffer=True)
    ao_size = 512
    ia = bpy.data.images.new("AOTmp", ao_size, ao_size, alpha=False, float_buffer=True)
    ins = {}
    for mk, m in mats.items():
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = it
        nt.nodes.active = n
        ins[mk] = n

    def bp(bt, sp=1, img=it):
        scene.cycles.samples = sp
        for n in ins.values():
            n.image = img
        with bpy.context.temp_override(**ov):
            bpy.ops.object.bake(type=bt)
        sz = img.size[0]
        return np.array(img.pixels[:], dtype=np.float32).reshape((sz, sz, 4))

    sm = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        sm[mk] = b.inputs['Metallic'].default_value
        b.inputs['Metallic'].default_value = 0.0
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    it.colorspace_settings.name = 'Non-Color'
    bl = bp('DIFFUSE')
    for mk, m in mats.items():
        next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = sm[mk]
    rl = bp('ROUGHNESS')

    se = {}
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        se[mk] = (tuple(b.inputs['Emission Color'].default_value), b.inputs['Emission Strength'].default_value)
        mv = sm[mk]
        b.inputs['Emission Color'].default_value = (mv, mv, mv, 1.0)
        b.inputs['Emission Strength'].default_value = 1.0
    ml = bp('EMIT')
    for mk, m in mats.items():
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]
    el = bp('EMIT')
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.normal_r = 'POS_X'
    scene.render.bake.normal_g = 'POS_Y'
    scene.render.bake.normal_b = 'POS_Z'
    na = bp('NORMAL')

    ans = {}
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        an = nt.nodes.new('ShaderNodeAmbientOcclusion')
        an.samples = 5
        an.only_local = True
        an.inputs['Distance'].default_value = 0.72
        nt.links.new(an.outputs['AO'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.0
        ans[mk] = an
    ar = bp('EMIT', 2, ia)
    for mk, m in mats.items():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for lk in list(b.inputs['Emission Color'].links):
            nt.links.remove(lk)
        nt.nodes.remove(ans[mk])
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = se[mk]

    aos = np.clip(ar[:, :, 0], 0.0, 1.0)
    up_fac = tex_size // ao_size
    aou = np.repeat(np.repeat(aos, up_fac, axis=0), up_fac, axis=1)
    p = np.pad(aou, 1, mode='edge')
    aov = ((p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9.0)[:, :, None]

    alb = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb[:, :, :3] = np.clip(np.power(np.clip(bl[:, :, :3] * (0.24 + 0.76 * np.power(aov, 1.38)), 0, 1), 1 / 2.12) * 0.90, 0, 0.95)
    gl = np.power(1.0 - np.clip(rl[:, :, 0:1], 0.08, 1.0), 1.8)
    mc_a = np.clip(ml[:, :, 0:1], 0.0, 1.0)
    spc = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    spc[:, :, :3] = np.clip((gl * 0.36 * (1 - mc_a) + np.power(np.clip(bl[:, :, :3], 0, 1), 1 / 2.2) * (0.36 + 0.64 * gl) * mc_a) * (0.30 + 0.70 * aov), 0, 0.90)
    nrm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm[:, :, :3] = np.clip(na[:, :, :3], 0, 1)
    emi = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    emi[:, :, :3] = np.clip(np.power(np.clip(el[:, :, :3] * 0.75, 0, 1), 1 / 2.2), 0, 1.0)

    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(BLENDER_DIR, exist_ok=True)
    def sw(arr, fn, q=88, half=False):
        op = os.path.join(MODELS_DIR, fn)
        data = arr[::2, ::2, :] if half else arr
        h_s, w_s = data.shape[0], data.shape[1]
        im = bpy.data.images.new(fn, w_s, h_s, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(data.ravel())
        im.filepath_raw = op
        im.file_format = 'WEBP'
        scene.render.image_settings.file_format = 'WEBP'
        scene.render.image_settings.quality = q
        im.save()
        bpy.data.images.remove(im)
        return op

    pa = sw(alb, "entrance-albedo.webp",   90, half=False)
    pn = sw(nrm, "entrance-normal.webp",   92, half=False)
    ps = sw(spc, "entrance-spec.webp",     86, half=True)
    pe = sw(emi, "entrance-emissive.webp", 86, half=True)
    for mk, n in ins.items():
        mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it)
    bpy.data.images.remove(ia)

    bm_m = bpy.data.materials.new("Entrance_Baked_2K_PBR")
    bm_m.use_nodes = True
    nt = bm_m.node_tree
    nodes, links = nt.nodes, nt.links
    b = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    def lt(p_path, nc):
        im = bpy.data.images.load(p_path)
        im.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'
        im.pack()
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = im
        return tn
    links.new(lt(pa, False).outputs['Color'], b.inputs['Base Color'])
    nm = nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 0.92
    links.new(lt(pn, True).outputs['Color'], nm.inputs['Color'])
    links.new(nm.outputs['Normal'], b.inputs['Normal'])
    iv = nodes.new('ShaderNodeInvert')
    links.new(lt(ps, True).outputs['Color'], iv.inputs['Color'])
    links.new(iv.outputs['Color'], b.inputs['Roughness'])
    links.new(lt(pe, False).outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.85
    obj.data.materials.clear()
    obj.data.materials.append(bm_m)

    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()
    uvl = me.uv_layers.active.data
    has_cn = hasattr(me, 'corner_normals') and len(me.corner_normals) == len(me.loops)
    pl, nl, ul, il = [], [], [], []
    vm = {}
    for tri in me.loop_triangles:
        vo = []
        for li in tri.loops:
            lp = me.loops[li]
            v = me.vertices[lp.vertex_index]
            wp = mw @ v.co
            px, py, pz = round(float(wp.x), 4), round(float(wp.z), 4), round(float(wp.y), 4)
            wn = nmat @ (me.corner_normals[li].vector if has_cn else v.normal)
            wn = wn.normalized() if wn.length > 1e-8 else Vector((0, 0, 1))
            nx_v, ny_v, nz_v = round(float(wn.x), 4), round(float(wn.z), 4), round(float(wn.y), 4)
            u, vv = round(float(uvl[li].uv.x), 4), round(float(uvl[li].uv.y), 4)
            k = (px, py, pz, round(nx_v, 3), round(ny_v, 3), round(nz_v, 3), u, vv)
            idx = vm.get(k)
            if idx is None:
                idx = len(pl) // 3
                vm[k] = idx
                pl.extend((px, py, pz))
                nl.extend((nx_v, ny_v, nz_v))
                ul.extend((u, vv))
            vo.append(idx)
        a, b_i, d = vo[0] * 3, vo[1] * 3, vo[2] * 3
        e1 = (pl[b_i] - pl[a], pl[b_i + 1] - pl[a + 1], pl[b_i + 2] - pl[a + 2])
        e2 = (pl[d] - pl[a], pl[d + 1] - pl[a + 1], pl[d + 2] - pl[a + 2])
        cx_v = e1[1] * e2[2] - e1[2] * e2[1]
        cy_v = e1[2] * e2[0] - e1[0] * e2[2]
        cz_v = e1[0] * e2[1] - e1[1] * e2[0]
        na_v = (nl[a] + nl[b_i] + nl[d], nl[a + 1] + nl[b_i + 1] + nl[d + 1], nl[a + 2] + nl[b_i + 2] + nl[d + 2])
        if cx_v * na_v[0] + cy_v * na_v[1] + cz_v * na_v[2] > 0.0:
            vo = [vo[0], vo[2], vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()

    def ts(fn, lv=1.0):
        return {"name": fn, "level": lv, "hasAlpha": False, "coordinatesMode": 0, "uOffset": 0, "vOffset": 0, "uScale": 1, "vScale": 1, "wrapU": 1, "wrapV": 1, "coordinatesIndex": 0, "invertY": True}
    bd = {
        "autoClear": True, "clearColor": [0.1, 0.15, 0.2, 1], "ambientColor": [0, 0, 0], "gravity": [0, -9.81, 0], "useRightHandedSystem": False,
        "materials": [{
            "name": "entrance_baked_hero", "id": "entrance_baked_hero", "uniqueId": 7501,
            "ambient": [0, 0, 0], "diffuse": [0.78, 0.78, 0.76], "specular": [0.88, 0.88, 0.88], "emissive": [1, 1, 1],
            "specularPower": 44, "alpha": 1, "backFaceCulling": True, "useVertexColors": False, "maxSimultaneousLights": 8,
            "invertNormalMapX": False, "invertNormalMapY": False,
            "diffuseTexture": ts("entrance-albedo.webp"),
            "bumpTexture": ts("entrance-normal.webp", 0.90),
            "specularTexture": ts("entrance-spec.webp"),
            "emissiveTexture": ts("entrance-emissive.webp", 1.0),
        }],
        "meshes": [{
            "name": "entrance_hero_baked", "id": "entrance_hero_baked", "uniqueId": 7502, "type": "Mesh",
            "position": [0, 0, 0], "rotation": [0, 0, 0], "scaling": [1, 1, 1], "sideOrientation": 1,
            "isEnabled": True, "isVisible": True, "pickable": True, "receiveShadows": True, "visibility": 1,
            "materialId": "entrance_baked_hero", "materialUniqueId": 7501,
            "positions": pl, "normals": nl, "uvs": ul, "indices": il,
            "subMeshes": [{"materialIndex": 0, "verticesStart": 0, "verticesCount": len(pl) // 3, "indexStart": 0, "indexCount": len(il)}],
        }],
        "lights": [], "cameras": [],
    }
    with open(os.path.join(MODELS_DIR, "entrance.babylon"), 'w', encoding='utf-8') as f:
        json.dump(bd, f, separators=(',', ':'))

    col = bpy.context.collection
    def add_l(nm_l, lt_l, e, c, l, rd, sz=5.0):
        ld = bpy.data.lights.new(nm_l, lt_l)
        ld.energy = e
        ld.color = c
        if hasattr(ld, 'size') and lt_l == 'AREA':
            ld.size = sz
        lo = bpy.data.objects.new(nm_l, ld)
        lo.location = l
        lo.rotation_euler = tuple(math.radians(a) for a in rd)
        col.objects.link(lo)
    add_l("Sun",  'SUN',  3.4, (1.0, 0.90, 0.78), (5, -6, 8), (48, 12, 34))
    add_l("Fill", 'AREA', 320, (0.64, 0.80, 0.96), (-6, -4, 6), (58, 0, -64), 6.0)
    add_l("Rim",  'AREA', 240, (0.98, 0.82, 0.62), (3, 7, 6), (118, 0, 15), 5.0)
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.07, 0.10, 0.14, 1)
        bg.inputs[1].default_value = 0.70

    eng = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

    cd = bpy.data.cameras.new("Cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = 3.05
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    ic = Vector((0.0, 0.0, 0.74))
    cp = ic + Vector((3.8, -5.0, 3.3)).normalized() * 10.0
    co.location = cp
    co.rotation_euler = (ic - cp).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = co
    rov = {"scene": scene}
    if win:
        rov["window"] = win

    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.join(ICONS_DIR, "icon-entrance.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.type = 'PERSP'
    cd.lens = 42
    co.location = Vector((2.4, -3.1, 2.0))
    co.rotation_euler = (Vector((0.0, -0.05, 0.68)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(BLENDER_DIR, "entrance_hero_preview.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    cd.lens = 48
    co.location = Vector((0.55, -2.05, 0.92))
    co.rotation_euler = (Vector((0.0, -0.42, 0.78)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = os.path.join(BLENDER_DIR, "entrance_closeup.png")
    with bpy.context.temp_override(**rov):
        bpy.ops.render.render(write_still=True)

    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "entrance.blend"), copy=True)
    except RuntimeError:
        pass

    print(f"[ENTRANCE 2K COMPLETE in {time.time() - t_start:.1f}s] ({len(pl)//3}v, {len(il)//3}t)")


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    mats = build_procedural_materials()
    b = EntranceBuilder()
    b.build_all()
    obj = b.to_object(mats)
    bake_and_export(obj, mats, tex_size=2048)


if __name__ == "__main__":
    main()
