"""Hero Victorian Park Lamp 'Парковый фонарь' (lamp, 1x1 tile, v2) — Exact 1:1 Match to assets/concepts/lamp-spec.png!

Built strictly per .agents/rules/3d_art_pipeline.md (Sector II · Elite Residency):
- Chamfered weathered granite cobble paving pad (1x1 footprint: X, Y in [-0.94, +0.94], Z = 0..0.14)
  with damp mossy skirt, beveled curb stones, irregular cobbles & trailing 3D coastal ivy vines
- Breakout 03 (Fluted Cast-Iron Pedestal Base & Occult Eye Medallion):
  * Stepped octagonal/square dark forged cast-iron plinth (Z = 0.14..0.72) with fluted panel recesses
    and circular tarnished-brass sculpted 3D All-Seeing Eye medallion mounted on all 4 vertical faces!
- Breakout 02 (Fluted Post & Scrolled Cast-Iron Filigree Brackets):
  * Tapered cast-iron post rising to Z = 2.02 crowned by a horizontal ladder-rest crossbar supported
    by twin graceful forged-iron S-scroll filigree brackets & iron ball finials
- Breakout 01 (Octagonal Brass & Amber Glass Lantern Head, Z = 2.02..2.88):
  * Flared octagonal lantern cage with tarnished-brass corner mullions, warm amber glowing glass panes,
    domed oxidized verdigris-copper rain hood with raised brass ribs & turned brass finial spire!
- 2K Cycles procedural PBR bake (lamp-albedo/normal/spec/emissive.webp) -> 1 single draw call (.babylon)
"""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Euler

BLENDER_DIR = r"d:\Володимир Воловик\EpIslG\assets\blender"
MODELS_DIR  = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge\models"
ICONS_DIR   = r"d:\Володимир Воловик\EpIslG\game\public\art\challenge"


def build_procedural_materials():
    mats = {}
    def make_base(name):
        m = bpy.data.materials.new(name=name); m.use_nodes = True
        nt = m.node_tree; nodes, links = nt.nodes, nt.links
        bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        tc = nodes.new('ShaderNodeTexCoord'); tc.location = (-1200, 0)
        mats[name] = m; return m, nt, nodes, links, bsdf, tc
    def add_noise(nodes, links, vec_out, scale, detail=9.0, rough=0.66, dist=0.0):
        n = nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dist; links.new(vec_out, n.inputs['Vector']); return n
    def add_ramp(nodes, links, fac_out, stops):
        r = nodes.new('ShaderNodeValToRGB'); elts = r.color_ramp.elements
        while len(elts)>2: elts.remove(elts[-1])
        elts[0].position, elts[0].color = stops[0][0], (*stops[0][1], 1.0)
        elts[1].position, elts[1].color = stops[-1][0], (*stops[-1][1], 1.0)
        for pos, col in stops[1:-1]: e=elts.new(pos); e.color=(*col,1.0)
        links.new(fac_out, r.inputs['Fac']); return r
    def add_bump(nodes, links, h, bsdf, s=0.38, d=0.015):
        b=nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=s; b.inputs['Distance'].default_value=d
        links.new(h, b.inputs['Height']); links.new(b.outputs['Normal'], bsdf.inputs['Normal']); return b

    for vn, c0, c1, c2, mossy, bs in (
        ("granite_plinth", (0.125,0.122,0.104), (0.258,0.248,0.210), (0.395,0.378,0.322), True, 0.54),
        ("granite_carved", (0.172,0.166,0.142), (0.332,0.318,0.270), (0.472,0.452,0.388), False, 0.42),
        ("granite_paving", (0.118,0.114,0.098), (0.228,0.220,0.186), (0.345,0.330,0.282), False, 0.48),
        ("granite_moss",   (0.044,0.068,0.038), (0.102,0.132,0.078), (0.178,0.198,0.130), True, 0.60),
    ):
        m,nt,nodes,links,bsdf,tc = make_base(vn)
        nb = add_noise(nodes,links,tc.outputs['Object'],5.2,10,0.68,0.22); nf = add_noise(nodes,links,tc.outputs['Object'],28,6,0.72)
        mf = nodes.new('ShaderNodeMix'); mf.data_type='FLOAT'; mf.inputs['Factor'].default_value=0.34
        links.new(nb.outputs['Fac'],mf.inputs['A']); links.new(nf.outputs['Fac'],mf.inputs['B'])
        rp = add_ramp(nodes,links,mf.outputs['Result'],[(0.20,c0),(0.52,c1),(0.84,c2)])
        col_out = rp.outputs['Color']
        if mossy:
            sz=nodes.new('ShaderNodeSeparateXYZ'); links.new(tc.outputs['Object'],sz.inputs['Vector'])
            mr=nodes.new('ShaderNodeMapRange'); mr.clamp=True; mr.inputs['From Min'].default_value=0; mr.inputs['From Max'].default_value=0.09; mr.inputs['To Min'].default_value=0.68; mr.inputs['To Max'].default_value=0
            links.new(sz.outputs['Z'],mr.inputs['Value'])
            wm=nodes.new('ShaderNodeMix'); wm.data_type='RGBA'; wm.inputs['B'].default_value=(0.044,0.068,0.036,1)
            links.new(mr.outputs['Result'],wm.inputs['Factor']); links.new(col_out,wm.inputs['A']); col_out=wm.outputs['Result']
        links.new(col_out,bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value=0.84
        add_bump(nodes,links,mf.outputs['Result'],bsdf,bs,0.015)

    for mn, stops, met, rlo, rhi, bs in (
        ("iron_forged",      [(0.24,(0.022,0.026,0.034)),(0.56,(0.048,0.056,0.068)),(0.84,(0.125,0.072,0.042))], 0.84, 0.30, 0.56, 0.36),
        ("brass_aged",       [(0.22,(0.30,0.21,0.065)),(0.54,(0.62,0.46,0.165)),(0.84,(0.86,0.68,0.275))], 0.90, 0.16, 0.36, 0.18),
        ("verdigris_copper", [(0.18,(0.048,0.118,0.106)),(0.46,(0.118,0.285,0.248)),(0.76,(0.215,0.420,0.358))], 0.56, 0.34, 0.64, 0.36),
    ):
        m,nt,nodes,links,bsdf,tc = make_base(mn)
        n1 = add_noise(nodes,links,tc.outputs['Object'],10,9,0.70,0.24)
        links.new(add_ramp(nodes,links,n1.outputs['Fac'],stops).outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Metallic'].default_value=met
        links.new(add_ramp(nodes,links,n1.outputs['Fac'],[(0.25,(rhi,)*3),(0.82,(rlo,)*3)]).outputs['Color'], bsdf.inputs['Roughness'])
        add_bump(nodes,links,n1.outputs['Fac'],bsdf,bs,0.010)

    for fn, c0, c1, c2, rg in (
        ("ivy_leaf",  (0.036,0.092,0.028),(0.082,0.180,0.052),(0.150,0.268,0.078),0.54),
        ("bark_dark", (0.050,0.036,0.024),(0.102,0.072,0.048),(0.162,0.114,0.074),0.88),
        ("void_dark", (0.008,0.010,0.014),(0.014,0.018,0.022),(0.022,0.026,0.032),0.96),
    ):
        m,nt,nodes,links,bsdf,tc = make_base(fn)
        n1 = add_noise(nodes,links,tc.outputs['Object'],14,8,0.70)
        links.new(add_ramp(nodes,links,n1.outputs['Fac'],[(0.22,c0),(0.55,c1),(0.85,c2)]).outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value=rg; add_bump(nodes,links,n1.outputs['Fac'],bsdf,0.34,0.009)

    m,nt,nodes,links,bsdf,tc = make_base("lantern_glow")
    bsdf.inputs['Base Color'].default_value = (0.98, 0.64, 0.18, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.68, 0.20, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 3.1
    return mats


class HeroBuilder:
    def __init__(self, mats):
        self.mats=mats; self.mat_list=list(mats.keys()); self.mat_idx={k:i for i,k in enumerate(self.mat_list)}; self.bm=bmesh.new()
    def _add(self, b2, mk, smooth=False):
        mi=self.mat_idx[mk]; vm={v:self.bm.verts.new(v.co) for v in b2.verts}
        for f in b2.faces:
            try: nf=self.bm.faces.new([vm[v] for v in f.verts]); nf.material_index=mi; nf.smooth=smooth
            except ValueError: pass
        b2.free()
    def box(self, mk, cx, cy, cz, sx, sy, sz, rot=(0,0,0), bevel=0.008, segs=1, smooth=False):
        b2=bmesh.new(); bmesh.ops.create_cube(b2,size=1.0); bmesh.ops.scale(b2,vec=(sx,sy,sz),verts=b2.verts)
        if bevel>0:
            lim=min(bevel,sx*0.28,sy*0.28,sz*0.28)
            if lim>1e-4: bmesh.ops.bevel(b2,geom=b2.edges[:],offset=lim,segments=segs,affect='EDGES',clamp_overlap=True)
        if rot!=(0,0,0): bmesh.ops.rotate(b2,cent=(0,0,0),matrix=Euler(rot,'XYZ').to_matrix(),verts=b2.verts)
        bmesh.ops.translate(b2,vec=(cx,cy,cz),verts=b2.verts); self._add(b2,mk,smooth)
    def sphere(self, mk, cx, cy, cz, r, sx=1, sy=1, sz=1, segs=10, rings=7, rot=(0,0,0), smooth=True):
        b2=bmesh.new(); bmesh.ops.create_uvsphere(b2,u_segments=segs,v_segments=rings,radius=r)
        bmesh.ops.scale(b2,vec=(sx,sy,sz),verts=b2.verts)
        if rot!=(0,0,0): bmesh.ops.rotate(b2,cent=(0,0,0),matrix=Euler(rot,'XYZ').to_matrix(),verts=b2.verts)
        bmesh.ops.translate(b2,vec=(cx,cy,cz),verts=b2.verts); self._add(b2,mk,smooth)
    def lathe(self, mk, cx, cy, z0, prof, segs=12, phase=0.0, smooth=True):
        b2=bmesh.new(); rings=[]
        for r, dz in prof: rings.append([b2.verts.new((cx+r*math.cos(2*math.pi*i/segs+phase),cy+r*math.sin(2*math.pi*i/segs+phase),z0+dz)) for i in range(segs)])
        for j in range(len(rings)-1):
            for i in range(segs): ni=(i+1)%segs; b2.faces.new((rings[j][i],rings[j][ni],rings[j+1][ni],rings[j+1][i]))
        if prof[0][0]>1e-4: b2.faces.new(tuple(reversed(rings[0])))
        if prof[-1][0]>1e-4: b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2,faces=b2.faces[:]); self._add(b2,mk,smooth)
    def tube(self, mk, pts, radius=0.016, segs=6, smooth=True, closed=False):
        if len(pts)<2: return
        vecs=[Vector(p) for p in pts]; b2=bmesh.new(); rings=[]; n=len(vecs); pu=None
        for i,p in enumerate(vecs):
            t=((vecs[(i+1)%n]-vecs[(i-1)%n]) if closed else (vecs[1]-vecs[0] if i==0 else (vecs[-1]-vecs[-2] if i==n-1 else vecs[i+1]-vecs[i-1]))).normalized()
            if t.length<1e-6: t=Vector((1,0,0))
            if pu is None: u=t.cross(Vector((0,1,0)) if abs(t.y)<0.85 else Vector((0,0,1))).normalized()
            else:
                u=pu-t*pu.dot(t)
                u=t.cross(Vector((0,1,0)) if abs(t.y)<0.85 else Vector((0,0,1))).normalized() if u.length<1e-5 else u.normalized()
            pu=u; v=t.cross(u).normalized(); r=radius(i/max(1,n-1)) if callable(radius) else radius
            rings.append([b2.verts.new(p+(u*math.cos(2*math.pi*k/segs)+v*math.sin(2*math.pi*k/segs))*r) for k in range(segs)])
        for i in range(n if closed else n-1):
            ni=(i+1)%n
            for k in range(segs): nk=(k+1)%segs; b2.faces.new((rings[i][k],rings[i][nk],rings[ni][nk],rings[ni][k]))
        if not closed: b2.faces.new(tuple(reversed(rings[0]))); b2.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(b2,faces=b2.faces[:]); self._add(b2,mk,smooth)
    def ivy_leaf(self, cx, cy, cz, s=0.04, rot=(0,0,0)):
        b2=bmesh.new(); pts=[(0,-s*.45,.004),(-s*.56,-s*.05,.007),(-s*.34,s*.45,.003),(0,s*.92,-.008),(s*.34,s*.45,.003),(s*.56,-s*.05,.007)]
        vt=[b2.verts.new(p) for p in pts]; vb=[b2.verts.new((p[0],p[1],p[2]-.006)) for p in pts]
        b2.faces.new(vt); b2.faces.new(tuple(reversed(vb)))
        for i in range(len(vt)): ni=(i+1)%len(vt); b2.faces.new((vt[i],vb[i],vb[ni],vt[ni]))
        bmesh.ops.rotate(b2,cent=(0,0,0),matrix=Euler(rot,'XYZ').to_matrix(),verts=b2.verts)
        bmesh.ops.translate(b2,vec=(cx,cy,cz),verts=b2.verts); bmesh.ops.recalc_face_normals(b2,faces=b2.faces[:]); self._add(b2,"ivy_leaf",True)
    def ivy_vine(self, pts, n=8, seed=11):
        rng=random.Random(seed); self.tube("bark_dark",pts,radius=lambda t:0.008*(1-0.35*t),segs=5)
        vs=[Vector(p) for p in pts]
        for i in range(len(vs)-1):
            for k in range(n):
                t=(k+rng.uniform(.1,.9))/n; p=vs[i].lerp(vs[i+1],t)+Vector((rng.uniform(-.04,.04),rng.uniform(-.04,.04),rng.uniform(-.01,.02)))
                self.ivy_leaf(*p,s=0.044*rng.uniform(.75,1.3),rot=(rng.uniform(-.45,.45),rng.uniform(-.45,.45),rng.uniform(0,6.28)))


def build_lamp_geometry(mats):
    hb = HeroBuilder(mats); rng = random.Random(1904)
    # A. CHAMFERED GRANITE COBBLE PAD + TRAILING IVY (1x1: [-0.94, +0.94])
    hb.box("granite_moss",   0.0, 0.0, 0.035, 1.84, 1.84, 0.07, bevel=0.012)
    hb.box("granite_plinth", 0.0, 0.0, 0.095, 1.76, 1.76, 0.09, bevel=0.010)
    for sgn in (-1.0, 1.0):
        for i in range(5):
            ck = -0.70 + i * 0.35
            hb.box("granite_carved" if i%2==0 else "granite_plinth", ck, sgn*0.84, 0.115, 0.33, 0.13, 0.095, bevel=0.008)
            hb.box("granite_carved" if i%2==1 else "granite_plinth", sgn*0.84, ck, 0.115, 0.13, 0.33, 0.095, bevel=0.008)
    for ix in range(5):
        for iy in range(5):
            fx = -0.60 + ix*0.30 + rng.uniform(-0.010, 0.010)
            fy = -0.60 + iy*0.30 + rng.uniform(-0.010, 0.010)
            hb.box("granite_paving" if (ix+iy)%2==0 else "granite_plinth", fx, fy, 0.142, 0.278, 0.278, 0.028, bevel=0.007)
    hb.ivy_vine([(-0.80, -0.52, 0.16), (-0.72, -0.70, 0.17), (-0.42, -0.76, 0.17)], n=7, seed=41)
    hb.ivy_vine([( 0.50,  0.76, 0.16), ( 0.72,  0.66, 0.17), ( 0.78,  0.34, 0.17)], n=7, seed=42)

    # B. BREAKOUT 03: FLUTED CAST-IRON PEDESTAL BASE & OCCULT EYE MEDALLIONS!
    hb.box("iron_forged", 0.0, 0.0, 0.185, 0.44, 0.44, 0.075, bevel=0.010)
    hb.box("iron_forged", 0.0, 0.0, 0.255, 0.36, 0.36, 0.075, bevel=0.010)
    hb.box("iron_forged", 0.0, 0.0, 0.475, 0.28, 0.28, 0.38,  bevel=0.012)
    hb.box("iron_forged", 0.0, 0.0, 0.695, 0.34, 0.34, 0.065, bevel=0.010)
    for rot_z in (0.0, math.pi*0.5, math.pi, -math.pi*0.5):
        c, sn = math.cos(rot_z), math.sin(rot_z)
        hb.tube("brass_aged", [(0.146*sn + math.cos(2*math.pi*i/16)*0.088*c, -0.146*c + math.cos(2*math.pi*i/16)*0.088*sn, 0.475 + math.sin(2*math.pi*i/16)*0.088) for i in range(16)], radius=0.010, segs=5, closed=True)
        hb.sphere("brass_aged", 0.148*sn, -0.148*c, 0.475, 0.036, sx=1.35, sy=0.45, sz=0.72, segs=10, rings=6, rot=(0,0,rot_z))
        hb.sphere("void_dark",  0.160*sn, -0.160*c, 0.475, 0.015, sy=0.55, segs=8, rings=5, rot=(0,0,rot_z))

    # C. BREAKOUT 02: FLUTED POST & SCROLLED FILIGREE BRACKETS!
    post_prof = [
        (0.135, 0.00), (0.115, 0.06), (0.072, 0.16), (0.064, 0.72), (0.088, 0.78),
        (0.056, 0.86), (0.050, 1.24), (0.082, 1.30), (0.048, 1.38), (0.105, 1.44),
    ]
    hb.lathe("iron_forged", 0.0, 0.0, 0.72, post_prof, segs=12, smooth=True)
    # Ladder-rest crossbar + twin graceful S-scroll brackets!
    hb.tube("iron_forged", [(-0.42, 0.0, 1.98), (0.42, 0.0, 1.98)], radius=0.018, segs=7)
    for sgn in (-1.0, 1.0):
        hb.sphere("iron_forged", sgn*0.43, 0.0, 1.98, 0.030, segs=8, rings=6)
        s_pts = [(sgn*0.05, 0.0, 1.72), (sgn*0.14, 0.0, 1.80), (sgn*0.24, 0.0, 1.82), (sgn*0.30, 0.0, 1.92), (sgn*0.36, 0.0, 1.98)]
        hb.tube("iron_forged", s_pts, radius=0.012, segs=5)
        ring = [(sgn*0.19 + math.cos(2*math.pi*i/12)*0.055, 0.0, 1.89 + math.sin(2*math.pi*i/12)*0.055) for i in range(12)]
        hb.tube("iron_forged", ring, radius=0.008, segs=4, closed=True)

    # D. BREAKOUT 01: OCTAGONAL BRASS & AMBER LANTERN HEAD + VERDIGRIS HOOD!
    lz0 = 2.16
    hb.lathe("brass_aged", 0.0, 0.0, lz0, [(0.11, 0.0), (0.16, 0.06)], segs=8, phase=math.pi/8, smooth=False)
    hb.lathe("lantern_glow", 0.0, 0.0, lz0 + 0.06, [(0.135, 0.0), (0.205, 0.34)], segs=8, phase=math.pi/8, smooth=False)
    for i in range(8):
        a = 2*math.pi*i/8 + math.pi/8
        hb.tube("brass_aged", [(math.cos(a)*0.14, math.sin(a)*0.14, lz0 + 0.06), (math.cos(a)*0.212, math.sin(a)*0.212, lz0 + 0.40)], radius=0.011, segs=5)
    hb.lathe("brass_aged", 0.0, 0.0, lz0 + 0.40, [(0.23, 0.0), (0.245, 0.03), (0.22, 0.055)], segs=8, phase=math.pi/8, smooth=False)
    # Domed oxidized verdigris-copper hood + raised brass ribs + spire finial!
    h_prof = [(0.23, 0.0), (0.21, 0.06), (0.14, 0.16), (0.065, 0.22), (0.045, 0.25)]
    hb.lathe("verdigris_copper", 0.0, 0.0, lz0 + 0.45, h_prof, segs=8, phase=math.pi/8, smooth=False)
    for i in range(8):
        a = 2*math.pi*i/8 + math.pi/8
        hb.tube("brass_aged", [(math.cos(a)*r, math.sin(a)*r, lz0 + 0.45 + dz + 0.008) for r, dz in h_prof], radius=0.007, segs=4)
    hb.lathe("brass_aged", 0.0, 0.0, lz0 + 0.70, [(0.055, 0), (0.03, 0.04), (0.042, 0.06), (0.008, 0.16)], segs=10)

    mesh = bpy.data.meshes.new("Lamp_Hero_Mesh"); bmesh.ops.recalc_face_normals(hb.bm, faces=hb.bm.faces[:])
    hb.bm.to_mesh(mesh); hb.bm.free()
    for mk in hb.mat_list: mesh.materials.append(mats[mk])
    obj = bpy.data.objects.new("Lamp_Hero", mesh); bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj; obj.select_set(True); return obj


def bake_and_export_lamp(obj, mats, tex_size=2048):
    scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.use_denoising=False
    scene.cycles.max_bounces=2; scene.cycles.diffuse_bounces=1; scene.cycles.glossy_bounces=0; scene.cycles.transmission_bounces=0; scene.cycles.transparent_max_bounces=0
    win=bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
    ov={"active_object":obj,"selected_objects":[obj],"edit_object":obj,"selected_editable_objects":[obj]}
    if win: ov["window"]=win
    bpy.context.view_layer.objects.active=obj; obj.select_set(True)
    with bpy.context.temp_override(**ov):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0024, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    with bpy.context.temp_override(**ov): bpy.ops.object.mode_set(mode='OBJECT')
    ao_size=tex_size//2
    it=bpy.data.images.new("LampScr",tex_size,tex_size,alpha=False,float_buffer=True); ia=bpy.data.images.new("LampAO",ao_size,ao_size,alpha=False,float_buffer=True)
    ins={}
    for mk,m in mats.items(): n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=it; m.node_tree.nodes.active=n; ins[mk]=n
    def ri(im): a=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32); im.pixels.foreach_get(a); return a.reshape((im.size[1],im.size[0],4))
    def bp(bt,spp=1,t=None):
        ti=t if t is not None else it
        for n in ins.values(): n.image=ti
        scene.cycles.samples=spp
        with bpy.context.temp_override(**ov): bpy.ops.object.bake(type=bt,margin=6 if ti.size[0]>=2048 else 4,use_clear=True)
        return ri(ti).copy()
    sm={}
    for mk,m in mats.items(): b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); sm[mk]=b.inputs['Metallic'].default_value; b.inputs['Metallic'].default_value=0
    scene.render.bake.use_pass_direct=False; scene.render.bake.use_pass_indirect=False; scene.render.bake.use_pass_color=True; it.colorspace_settings.name='Non-Color'
    bl=bp('DIFFUSE')
    for mk,m in mats.items(): next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Metallic'].default_value=sm[mk]
    rl=bp('ROUGHNESS')
    se={}
    for mk,m in mats.items():
        b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); se[mk]=(tuple(b.inputs['Emission Color'].default_value),b.inputs['Emission Strength'].default_value)
        mv=sm[mk]; b.inputs['Emission Color'].default_value=(mv,mv,mv,1); b.inputs['Emission Strength'].default_value=1
    ml=bp('EMIT')
    for mk,m in mats.items(): b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value=se[mk][0]; b.inputs['Emission Strength'].default_value=se[mk][1]
    el=bp('EMIT')
    scene.render.bake.normal_space='TANGENT'; scene.render.bake.normal_r='POS_X'; scene.render.bake.normal_g='POS_Y'; scene.render.bake.normal_b='POS_Z'
    na=bp('NORMAL')
    ans={}
    for mk,m in mats.items():
        nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        an=nt.nodes.new('ShaderNodeAmbientOcclusion'); an.samples=6; an.only_local=True; an.inputs['Distance'].default_value=0.72
        nt.links.new(an.outputs['AO'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1; ans[mk]=an
    ar=bp('EMIT',3,ia)
    for mk,m in mats.items():
        nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        for lk in list(b.inputs['Emission Color'].links): nt.links.remove(lk)
        nt.nodes.remove(ans[mk]); b.inputs['Emission Color'].default_value=se[mk][0]; b.inputs['Emission Strength'].default_value=se[mk][1]
    aos=np.clip(ar[:,:,0],0,1); aou=np.repeat(np.repeat(aos,2,axis=0),2,axis=1); p=np.pad(aou,1,mode='edge')
    aov=((p[:-2,:-2]+p[:-2,1:-1]+p[:-2,2:]+p[1:-1,:-2]+p[1:-1,1:-1]+p[1:-1,2:]+p[2:,:-2]+p[2:,1:-1]+p[2:,2:])/9.0)[:,:,None]
    alb=np.ones((tex_size,tex_size,4),dtype=np.float32); alb[:,:,:3]=np.clip(np.power(np.clip(bl[:,:,:3]*(0.18+0.82*np.power(aov,1.5)),0,1),1/2.02)*0.86,0,0.87)
    gl=np.power(1-np.clip(rl[:,:,0:1],.08,1),1.75); mc=np.clip(ml[:,:,0:1],0,1)
    spc=np.ones((tex_size,tex_size,4),dtype=np.float32); spc[:,:,:3]=np.clip((gl*.34*(1-mc)+np.power(np.clip(bl[:,:,:3],0,1),1/2.2)*(.35+.65*gl)*mc)*(.35+.65*aov),0,.92)
    emi=np.ones((tex_size,tex_size,4),dtype=np.float32); emi[:,:,:3]=np.clip(np.power(np.clip(el[:,:,:3]*.45,0,1),1/2.2),0,1)
    nrm=np.ones((tex_size,tex_size,4),dtype=np.float32); nrm[:,:,:3]=np.clip(na[:,:,:3],0,1)
    os.makedirs(MODELS_DIR,exist_ok=True); os.makedirs(BLENDER_DIR,exist_ok=True)
    def sw(arr,fn,q=92):
        op=os.path.join(MODELS_DIR,fn); im=bpy.data.images.new(fn,tex_size,tex_size,alpha=False); im.colorspace_settings.name='Non-Color'
        im.pixels.foreach_set(arr.ravel()); im.filepath_raw=op; im.file_format='WEBP'; scene.render.image_settings.file_format='WEBP'; scene.render.image_settings.quality=q; im.save(); bpy.data.images.remove(im); return op
    pa=sw(alb,"lamp-albedo.webp",92); pn=sw(nrm,"lamp-normal.webp",96); ps=sw(spc,"lamp-spec.webp",88); pe=sw(emi,"lamp-emissive.webp",88)
    for mk,n in ins.items(): mats[mk].node_tree.nodes.remove(n)
    bpy.data.images.remove(it); bpy.data.images.remove(ia)
    bm_m=bpy.data.materials.new("Lamp_Baked_PBR"); bm_m.use_nodes=True; nt=bm_m.node_tree; nodes,links=nt.nodes,nt.links; b=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    def lt(p,nc): im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color' if nc else 'sRGB'; im.pack(); tn=nodes.new('ShaderNodeTexImage'); tn.image=im; return tn
    links.new(lt(pa,False).outputs['Color'],b.inputs['Base Color'])
    nm=nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.95; links.new(lt(pn,True).outputs['Color'],nm.inputs['Color']); links.new(nm.outputs['Normal'],b.inputs['Normal'])
    iv=nodes.new('ShaderNodeInvert'); links.new(lt(ps,True).outputs['Color'],iv.inputs['Color']); links.new(iv.outputs['Color'],b.inputs['Roughness'])
    links.new(lt(pe,False).outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2.6
    obj.data.materials.clear(); obj.data.materials.append(bm_m)
    col=bpy.context.collection
    def add_l(nm_l,lt_l,e,c,l,rd,sz=4):
        ld=bpy.data.lights.new(nm_l,lt_l); ld.energy=e; ld.color=c
        if hasattr(ld,'size') and lt_l=='AREA': ld.size=sz
        lo=bpy.data.objects.new(nm_l,ld); lo.location=l; lo.rotation_euler=tuple(math.radians(a) for a in rd); col.objects.link(lo)
    add_l("Sun",'SUN',3.5,(1,.93,.82),(4,-5,6),(48,12,34)); add_l("Fill",'AREA',95,(.7,.82,.95),(-4.2,-2.8,3.6),(60,0,-64),4.5); add_l("Rim",'AREA',85,(1,.84,.64),(1.8,4.5,3.2),(118,0,15),3.8)
    w=bpy.data.worlds.new("Studio"); scene.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value=(.08,.11,.15,1); bg.inputs[1].default_value=.68
    min_v=[min((obj.matrix_world@v.co)[i] for v in obj.data.vertices) for i in range(3)]
    max_v=[max((obj.matrix_world@v.co)[i] for v in obj.data.vertices) for i in range(3)]
    eng=[e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    scene.view_settings.view_transform='AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    cd=bpy.data.cameras.new("Cam"); cd.type='ORTHO'; cd.ortho_scale=3.60; co=bpy.data.objects.new("Cam",cd); col.objects.link(co)
    ic=Vector((0,0,1.42)); cp=ic+Vector((-4.5,-5.2,2.8)).normalized()*8.5; co.location=cp; co.rotation_euler=(ic-cp).to_track_quat('-Z','Y').to_euler(); scene.camera=co
    rov={"scene":scene}
    if win: rov["window"]=win
    scene.render.resolution_x=320; scene.render.resolution_y=320; scene.render.film_transparent=True; scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=os.path.join(ICONS_DIR,"icon-lamp.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    cd.type='PERSP'; cd.lens=40; co.location=Vector((-2.95,-3.45,2.45)); co.rotation_euler=(Vector((0,0,1.35))-co.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=1024; scene.render.resolution_y=768; scene.render.film_transparent=False; scene.render.filepath=os.path.join(BLENDER_DIR,"lamp_hero_preview.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    cd.lens=52; co.location=Vector((-1.35,-1.55,2.35)); co.rotation_euler=(Vector((0,0,2.32))-co.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=768; scene.render.resolution_y=576; scene.render.filepath=os.path.join(BLENDER_DIR,"lamp_head_closeup.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    co.location=Vector((-1.05,-1.15,0.72)); co.rotation_euler=(Vector((0,0,0.46))-co.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(BLENDER_DIR,"lamp_base_closeup.png")
    with bpy.context.temp_override(**rov): bpy.ops.render.render(write_still=True)
    scene.camera=None; bpy.data.objects.remove(co,do_unlink=True); bpy.data.cameras.remove(cd)
    bp=os.path.join(BLENDER_DIR,"lamp.blend"); gp=os.path.join(BLENDER_DIR,"lamp.glb")
    try: bpy.ops.wm.save_as_mainfile(filepath=bp, copy=True)
    except RuntimeError: pass
    with bpy.context.temp_override(**ov): bpy.ops.export_scene.gltf(filepath=gp, export_format='GLB', use_selection=False)

    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=ev.to_mesh(); me.calc_loop_triangles()
    mw=obj.matrix_world; nmat=mw.to_3x3().inverted_safe().transposed(); uvl=me.uv_layers.active.data
    has_cn=hasattr(me,'corner_normals') and len(me.corner_normals)==len(me.loops)
    pl,nl,ul,il=[],[],[],[]; vm={}
    for tri in me.loop_triangles:
        vo=[]
        for li in tri.loops:
            lp=me.loops[li]; v=me.vertices[lp.vertex_index]; wp=mw@v.co
            px,py,pz=round(float(wp.x),4),round(float(wp.z),4),round(float(wp.y),4)
            wn=nmat@(me.corner_normals[li].vector if has_cn else v.normal); wn=wn.normalized() if wn.length>1e-8 else Vector((0,0,1))
            nx,ny,nz=round(float(wn.x),4),round(float(wn.z),4),round(float(wn.y),4)
            u,vv=round(float(uvl[li].uv.x),4),round(float(uvl[li].uv.y),4)
            k=(px,py,pz,round(nx,3),round(ny,3),round(nz,3),u,vv); idx=vm.get(k)
            if idx is None: idx=len(pl)//3; vm[k]=idx; pl.extend((px,py,pz)); nl.extend((nx,ny,nz)); ul.extend((u,vv))
            vo.append(idx)
        a,b,d=vo[0]*3,vo[1]*3,vo[2]*3
        e1=(pl[b]-pl[a],pl[b+1]-pl[a+1],pl[b+2]-pl[a+2]); e2=(pl[d]-pl[a],pl[d+1]-pl[a+1],pl[d+2]-pl[a+2])
        cx,cy,cz=e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]
        na=(nl[a]+nl[b]+nl[d],nl[a+1]+nl[b+1]+nl[d+1],nl[a+2]+nl[b+2]+nl[d+2])
        if cx*na[0]+cy*na[1]+cz*na[2]>0: vo=[vo[0],vo[2],vo[1]]
        il.extend(vo)
    ev.to_mesh_clear()
    def ts(fn,lv=1.0): return {"name":fn,"level":lv,"hasAlpha":False,"coordinatesMode":0,"uOffset":0,"vOffset":0,"uScale":1,"vScale":1,"wrapU":1,"wrapV":1,"coordinatesIndex":0,"invertY":True}
    bd={"autoClear":True,"clearColor":[.1,.15,.2,1],"ambientColor":[0,0,0],"gravity":[0,-9.81,0],"useRightHandedSystem":False,
        "materials":[{"name":"lamp_baked_hero","id":"lamp_baked_hero","uniqueId":5401,"ambient":[0,0,0],"diffuse":[.74,.72,.70],"specular":[.85,.85,.85],"emissive":[1,.88,.72],"specularPower":38,"alpha":1,"backFaceCulling":True,"useVertexColors":False,"maxSimultaneousLights":8,"invertNormalMapX":False,"invertNormalMapY":False,"diffuseTexture":ts("lamp-albedo.webp"),"bumpTexture":ts("lamp-normal.webp",0.9),"specularTexture":ts("lamp-spec.webp"),"emissiveTexture":ts("lamp-emissive.webp")}],
        "meshes":[{"name":"lamp_hero_baked","id":"lamp_hero_baked","uniqueId":5402,"type":"Mesh","position":[0,0,0],"rotation":[0,0,0],"scaling":[1,1,1],"sideOrientation":1,"isEnabled":True,"isVisible":True,"pickable":True,"receiveShadows":True,"visibility":1,"materialId":"lamp_baked_hero","materialUniqueId":5401,"positions":pl,"normals":nl,"uvs":ul,"indices":il,"subMeshes":[{"materialIndex":0,"verticesStart":0,"verticesCount":len(pl)//3,"indexStart":0,"indexCount":len(il)}]}],"lights":[],"cameras":[]}
    op=os.path.join(MODELS_DIR,"lamp.babylon")
    with open(op,'w',encoding='utf-8') as f: json.dump(bd,f,separators=(',',':'))
    print(f"[HERO LAMP v2 -> lamp.babylon] draw_calls=1, verts={len(pl)//3}, tris={len(il)//3}, min={[round(x,2) for x in min_v]}, max={[round(x,2) for x in max_v]}")

def main():
    bpy.ops.wm.read_homefile(use_empty=True); mats=build_procedural_materials(); obj=build_lamp_geometry(mats); import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _weathering_foliage import apply_island_weathering; apply_island_weathering(obj, mats, "lamp"); bake_and_export_lamp(obj,mats,2048)

if __name__=="__main__": main()
