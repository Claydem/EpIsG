/**
 * Live runtime Babylon.js animation rigs for the 3 Sector III Megaprojects:
 *  - Neverland (7x7): Rotating spoked Ferris Wheel + 14 upright swinging gondolas,
 *    5-car coaster train riding exact wooden track spline, 5-Headed Hydra + 4 gargoyle water jets & ripples.
 *  - Atlantis (6x6): 3 levitating mossy rock islets, twin spiral water slide rushing surges & splash plumes,
 *    central weir waterfall & Celestial Globe cascade curtains + pulsing turquoise lagoon ripples.
 *  - Eden (6x6): Gentle swirling winter snowfall microclimate, 2 articulated patrolling Brown Bears,
 *    3 prowling Silver Wolves, 3 hopping White Snow Hares, 3 flitting Crimson Bullfinches, & icy Bear Fountain!
 *
 * Strictly zero leaks: all rig-owned materials & proto meshes dispose automatically via rigRoot.onDisposeObservable.
 * Strictly low draw-calls: particles, snow, ripples & wildlife species share lightweight materials & instanced protos.
 */
import {
  Color3,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  TransformNode,
  Vector3,
  type InstancedMesh,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { MEGAPROJECT_ANIM_DATA, type Vec3Tuple } from './megaproject-anim-data.ts';

export type MegaprojectKind = 'neverland' | 'atlantis' | 'eden';

export type SubPrototypeLoader = (subName: string) => Promise<Mesh[] | null>;

/** Convert Blender (x, y, z) to Babylon.js (x, z, y). */
function b2v(p: Vec3Tuple): Vector3 {
  return new Vector3(p[0], p[2], p[1]);
}

function sampleClosedSpline(pts: readonly Vector3[], u: number): { pos: Vector3; dir: Vector3 } {
  const n = pts.length;
  const wrapped = ((u % 1) + 1) % 1;
  const f = wrapped * n;
  const i0 = Math.floor(f) % n;
  const i1 = (i0 + 1) % n;
  const t = f - Math.floor(f);
  const pos = Vector3.Lerp(pts[i0], pts[i1], t);
  const next = Vector3.Lerp(pts[i1], pts[(i1 + 1) % n], t);
  const dir = next.subtract(pos);
  if (dir.lengthSquared() < 1e-8) dir.set(0, 0, 1);
  else dir.normalize();
  return { pos, dir };
}

function sampleOpenPath(pts: readonly Vector3[], tRaw: number): { pos: Vector3; dir: Vector3 } {
  const n = pts.length;
  const t = Math.max(0, Math.min(0.9999, tRaw));
  const f = t * (n - 1);
  const i0 = Math.floor(f);
  const i1 = Math.min(n - 1, i0 + 1);
  const frac = f - i0;
  const pos = Vector3.Lerp(pts[i0], pts[i1], frac);
  const pPrev = pts[Math.max(0, i0 - 1)];
  const pNext = pts[Math.min(n - 1, i1 + 1)];
  const dir = pNext.subtract(pPrev);
  if (dir.lengthSquared() < 1e-8) dir.set(0, -1, 0);
  else dir.normalize();
  return { pos, dir };
}

interface MegaprojectRigController {
  kind: MegaprojectKind;
  update: (time: number) => void;
}

class RigResourceTracker {
  private mats: StandardMaterial[] = [];
  private protos: Mesh[] = [];
  private scene: Scene;
  constructor(scene: Scene) {
    this.scene = scene;
  }

  mat(name: string, hex: string, opts?: { alpha?: number; emissiveHex?: string; emissiveScale?: number; specular?: number; disableLighting?: boolean }): StandardMaterial {
    const m = new StandardMaterial(name, this.scene);
    m.diffuseColor = Color3.FromHexString(hex).toLinearSpace();
    const spec = opts?.specular ?? 0.25;
    m.specularColor = new Color3(spec, spec, spec);
    m.specularPower = 48;
    if (opts?.emissiveHex) {
      m.emissiveColor = Color3.FromHexString(opts.emissiveHex).scale(opts.emissiveScale ?? 0.65);
    }
    if (opts?.alpha !== undefined && opts.alpha < 1) {
      m.alpha = opts.alpha;
    }
    if (opts?.disableLighting) {
      m.disableLighting = true;
    }
    this.mats.push(m);
    return m;
  }

  proto(mesh: Mesh, mat: StandardMaterial): Mesh {
    mesh.material = mat;
    mesh.isVisible = false;
    mesh.isPickable = false;
    mesh.setEnabled(false);
    this.protos.push(mesh);
    return mesh;
  }

  bindDispose(root: TransformNode) {
    root.onDisposeObservable.add(() => {
      for (const p of this.protos) {
        if (!p.isDisposed()) p.dispose();
      }
      for (const m of this.mats) {
        m.dispose();
      }
      this.protos.length = 0;
      this.mats.length = 0;
    });
  }
}

function attachPrototypeCopies(
  parts: Mesh[],
  parent: TransformNode,
  name: string,
  shadow?: ShadowGenerator,
) {
  for (const part of parts) {
    if (part.isDisposed() || !part.getTotalVertices()) continue;
    const inst = part.createInstance(name);
    inst.parent = parent;
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    shadow?.addShadowCaster(inst);
  }
}

// ===========================================================================
// 1. NEVERLAND (7x7): Ferris Wheel + 14 Upright Gondolas + 5-Car Coaster + 9 Hydra Jets
// ===========================================================================
async function buildNeverlandRig(
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator | undefined,
  loadSub: SubPrototypeLoader,
): Promise<MegaprojectRigController> {
  const data = MEGAPROJECT_ANIM_DATA.neverland;
  const res = new RigResourceTracker(scene);
  res.bindDispose(rigRoot);

  const [wheelParts, gondolaParts, carParts] = await Promise.all([
    loadSub('neverland-wheel').catch(() => null),
    loadSub('neverland-gondola').catch(() => null),
    loadSub('neverland-coaster-car').catch(() => null),
  ]);
  if (rigRoot.isDisposed() || scene.isDisposed) {
    return { kind: 'neverland', update: () => {} };
  }

  // --- A. Rotating Ferris Wheel + 14 Gravity-Aligned Upright Gondolas ---
  const wheelMount = new TransformNode('mega-nev-wheel-mount', scene);
  wheelMount.parent = rigRoot;
  wheelMount.position.copyFrom(b2v(data.ferris.center));
  wheelMount.rotation.y = -data.ferris.yaw;

  const wheelRotor = new TransformNode('mega-nev-wheel-rotor', scene);
  wheelRotor.parent = wheelMount;

  if (wheelParts?.length) {
    attachPrototypeCopies(wheelParts, wheelRotor, 'nev-wheel-part', shadow);
  } else {
    // Lightweight fallback ring when sub-model is unavailable in mocked tests
    const ironMat = res.mat('nev-fb-iron', '#262b30', { specular: 0.45 });
    const fbRim = MeshBuilder.CreateTorus('nev-fb-rim', { diameter: data.ferris.radius * 2, thickness: 0.14, tessellation: 24 }, scene);
    fbRim.parent = wheelRotor;
    fbRim.rotation.x = Math.PI * 0.5;
    fbRim.material = ironMat;
    fbRim.isPickable = false;
  }

  const gondolaPivots: TransformNode[] = [];
  const fbCabinMat = gondolaParts?.length ? null : res.mat('nev-fb-cabin', '#6e4527', { emissiveHex: '#ffb95c', emissiveScale: 0.25 });
  const fbCabinProto = fbCabinMat ? res.proto(MeshBuilder.CreateBox('nev-fb-cabin-proto', { width: 0.52, height: 0.62, depth: 0.48 }, scene), fbCabinMat) : null;

  for (let i = 0; i < data.ferris.gondolas; i++) {
    const a = (2 * Math.PI * i) / data.ferris.gondolas;
    const pivot = new TransformNode(`mega-nev-gondola-${i}`, scene);
    pivot.parent = wheelRotor;
    pivot.position.set(Math.cos(a) * data.ferris.radius, Math.sin(a) * data.ferris.radius, 0);
    if (gondolaParts?.length) {
      attachPrototypeCopies(gondolaParts, pivot, `nev-gondola-inst-${i}`, shadow);
    } else if (fbCabinProto) {
      const inst = fbCabinProto.createInstance(`nev-gondola-fb-${i}`);
      inst.parent = pivot;
      inst.position.y = -0.45;
      inst.isVisible = true;
      inst.setEnabled(true);
    }
    gondolaPivots.push(pivot);
  }

  // --- B. 5-Car Vintage Coaster Train Racing Along Exact Blender Track Spline ---
  const spline = data.coasterSpline.map(b2v);
  const carNodes: TransformNode[] = [];
  const fbCarMat = carParts?.length ? null : res.mat('nev-fb-car', '#6e1f27', { emissiveHex: '#ffba52', emissiveScale: 0.15 });
  const fbCarProto = fbCarMat ? res.proto(MeshBuilder.CreateBox('nev-fb-car-proto', { width: 0.6, height: 0.34, depth: 0.78 }, scene), fbCarMat) : null;

  for (let ci = 0; ci < 5; ci++) {
    const car = new TransformNode(`mega-nev-coaster-${ci}`, scene);
    car.parent = rigRoot;
    if (carParts?.length) {
      attachPrototypeCopies(carParts, car, `nev-car-inst-${ci}`, shadow);
    } else if (fbCarProto) {
      const inst = fbCarProto.createInstance(`nev-car-fb-${ci}`);
      inst.parent = car;
      inst.position.y = 0.2;
      inst.isVisible = true;
      inst.setEnabled(true);
    }
    carNodes.push(car);
  }

  // --- C. 5-Headed Bronze Hydra + 4 Gargoyle Fountain Water Jets & Expanding Ripples ---
  const waterMat = res.mat('nev-water-jet', '#a8e4ee', { alpha: 0.78, emissiveHex: '#8adcf0', emissiveScale: 0.45, disableLighting: true });
  const dropProto = res.proto(MeshBuilder.CreateSphere('nev-drop-proto', { diameter: 0.12, segments: 5 }, scene), waterMat);
  const ringMat = res.mat('nev-water-ring', '#c6f1f8', { alpha: 0.55, emissiveHex: '#9de5f2', emissiveScale: 0.4, disableLighting: true });
  const ringProto = res.proto(MeshBuilder.CreateTorus('nev-ring-proto', { diameter: 1.0, thickness: 0.045, tessellation: 20 }, scene), ringMat);

  const fc = b2v(data.fountainCenter);
  interface WaterArc {
    p0: Vector3;
    p1: Vector3;
    archH: number;
    drops: InstancedMesh[];
    speed: number;
  }
  const arcs: WaterArc[] = [];
  for (let ji = 0; ji < data.hydraJets.length; ji++) {
    const [origT, dirT] = data.hydraJets[ji];
    const p0 = b2v(origT);
    const dXZ = new Vector3(dirT[0], 0, dirT[1]);
    if (dXZ.lengthSquared() < 1e-4) dXZ.set(0, 0, -1);
    else dXZ.normalize();
    const p1 = new Vector3(fc.x + dXZ.x * 0.92, fc.y, fc.z + dXZ.z * 0.92);
    const drops: InstancedMesh[] = [];
    for (let k = 0; k < 10; k++) {
      const d = dropProto.createInstance(`nev-hdrop-${ji}-${k}`);
      d.parent = rigRoot;
      d.isVisible = true;
      d.setEnabled(true);
      drops.push(d);
    }
    arcs.push({ p0, p1, archH: 0.36, drops, speed: 1.25 + (ji % 2) * 0.14 });
  }
  for (let gi = 0; gi < data.gargoyleSpouts.length; gi++) {
    const [origT, dirT] = data.gargoyleSpouts[gi];
    const p0 = b2v(origT);
    const p1 = new Vector3(p0.x + dirT[0] * 0.24, fc.y - 0.30, p0.z + dirT[1] * 0.24);
    const drops: InstancedMesh[] = [];
    for (let k = 0; k < 5; k++) {
      const d = dropProto.createInstance(`nev-gdrop-${gi}-${k}`);
      d.parent = rigRoot;
      d.isVisible = true;
      d.setEnabled(true);
      drops.push(d);
    }
    arcs.push({ p0, p1, archH: 0.08, drops, speed: 1.45 });
  }

  const ripples: InstancedMesh[] = [];
  for (let ri = 0; ri < 3; ri++) {
    const r = ringProto.createInstance(`nev-ripple-${ri}`);
    r.parent = rigRoot;
    r.position.set(fc.x, fc.y + 0.02, fc.z);
    r.isVisible = true;
    r.setEnabled(true);
    ripples.push(r);
  }

  return {
    kind: 'neverland',
    update(time: number) {
      // 1. Smooth majestic Ferris Wheel rotation + upright counter-rotated gondolas with soft sway
      const wheelAngle = time * 0.22;
      wheelRotor.rotation.z = wheelAngle;
      for (let i = 0; i < gondolaPivots.length; i++) {
        gondolaPivots[i].rotation.z = -wheelAngle + Math.sin(time * 1.5 + i * 0.7) * 0.04;
      }

      // 2. Coaster train riding exact closed spline with lift-hill/drop speed feel!
      const baseU = time * 0.072 + Math.sin(time * 0.072 * Math.PI * 2) * 0.018;
      for (let ci = 0; ci < carNodes.length; ci++) {
        const u = baseU - ci * 0.0145;
        const { pos, dir } = sampleClosedSpline(spline, u);
        const car = carNodes[ci];
        car.position.set(pos.x, pos.y + 0.06, pos.z);
        car.rotation.y = Math.atan2(dir.x, dir.z);
        car.rotation.x = -Math.asin(Math.max(-0.92, Math.min(0.92, dir.y)));
        car.rotation.z = Math.sin(u * Math.PI * 6) * 0.06;
      }

      // 3. Parabolic Hydra & Gargoyle fountain water streams + pulsing basin splash rings!
      for (const arc of arcs) {
        const count = arc.drops.length;
        for (let k = 0; k < count; k++) {
          const t = ((time * arc.speed + k / count) % 1 + 1) % 1;
          const d = arc.drops[k];
          d.position.set(
            arc.p0.x + (arc.p1.x - arc.p0.x) * t,
            arc.p0.y + (arc.p1.y - arc.p0.y) * t + Math.sin(t * Math.PI) * arc.archH,
            arc.p0.z + (arc.p1.z - arc.p0.z) * t,
          );
          const sc = 0.65 + 0.85 * t;
          d.scaling.set(sc, sc * (1.2 + 0.4 * t), sc);
        }
      }
      for (let ri = 0; ri < ripples.length; ri++) {
        const phase = ((time * 0.55 + ri / ripples.length) % 1 + 1) % 1;
        const s = 0.65 + phase * 1.65;
        ripples[ri].scaling.set(s, 1, s);
      }
    },
  };
}

// ===========================================================================
// 2. ATLANTIS (6x6): 3 Levitating Islets + Twin Spiral Slides + Waterfalls + Ripples
// ===========================================================================
async function buildAtlantisRig(
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator | undefined,
  loadSub: SubPrototypeLoader,
): Promise<MegaprojectRigController> {
  const data = MEGAPROJECT_ANIM_DATA.atlantis;
  const res = new RigResourceTracker(scene);
  res.bindDispose(rigRoot);

  const isletProtos = await Promise.all([
    loadSub('atlantis-islet-0').catch(() => null),
    loadSub('atlantis-islet-1').catch(() => null),
    loadSub('atlantis-islet-2').catch(() => null),
  ]);
  if (rigRoot.isDisposed() || scene.isDisposed) {
    return { kind: 'atlantis', update: () => {} };
  }

  // --- A. 3 Magical Levitating Mossy Rock Islets ---
  const fbRockMat = res.mat('atl-fb-rock', '#4a5c4f', { specular: 0.12 });
  const isletNodes: { node: TransformNode; base: Vector3; phase: number; amp: number; spin: number }[] = [];
  for (let i = 0; i < data.islets.length; i++) {
    const base = b2v(data.islets[i]);
    const node = new TransformNode(`mega-atl-islet-${i}`, scene);
    node.parent = rigRoot;
    node.position.copyFrom(base);
    const parts = isletProtos[i];
    if (parts?.length) {
      attachPrototypeCopies(parts, node, `atl-islet-inst-${i}`, shadow);
    } else {
      const fb = MeshBuilder.CreatePolyhedron(`atl-islet-fb-${i}`, { type: 1, size: 0.45 - i * 0.08 }, scene);
      fb.parent = node;
      fb.material = fbRockMat;
      fb.isPickable = false;
    }
    isletNodes.push({
      node,
      base,
      phase: i * 2.1,
      amp: 0.22 + i * 0.05,
      spin: i === 1 ? 0.35 : (i === 2 ? -0.45 : 0.08),
    });
  }

  // --- B. Twin Spiral Water Slides Rushing Foam Surges & Splash Plumes ---
  const foamMat = res.mat('atl-foam', '#d2f5fa', { alpha: 0.80, emissiveHex: '#92e3ef', emissiveScale: 0.50, disableLighting: true });
  const splashProto = res.proto(MeshBuilder.CreateSphere('atl-splash-proto', { diameter: 0.22, segments: 6 }, scene), foamMat);
  const raftMat = res.mat('atl-raft', '#e8c468', { specular: 0.35 });
  const raftProto = res.proto(MeshBuilder.CreateTorus('atl-raft-proto', { diameter: 0.44, thickness: 0.14, tessellation: 12 }, scene), raftMat);
  const ringMat = res.mat('atl-ring', '#b6eff8', { alpha: 0.50, emissiveHex: '#7adce8', emissiveScale: 0.45, disableLighting: true });
  const ringProto = res.proto(MeshBuilder.CreateTorus('atl-ring-proto', { diameter: 1.0, thickness: 0.05, tessellation: 20 }, scene), ringMat);

  const slidePaths = [data.slideLeft.map(b2v), data.slideRight.map(b2v)];
  const slideStreams: { path: Vector3[]; drops: InstancedMesh[]; raft: InstancedMesh; splash: InstancedMesh[]; exit: Vector3 }[] = [];
  for (let si = 0; si < slidePaths.length; si++) {
    const path = slidePaths[si];
    const drops: InstancedMesh[] = [];
    for (let k = 0; k < 14; k++) {
      const d = splashProto.createInstance(`atl-sdrop-${si}-${k}`);
      d.parent = rigRoot;
      d.isVisible = true;
      d.setEnabled(true);
      drops.push(d);
    }
    // Fun gliding resort inner-tube raft zipping smoothly down each spiral water slide!
    const raft = raftProto.createInstance(`atl-raft-${si}`);
    raft.parent = rigRoot;
    raft.isVisible = true;
    raft.setEnabled(true);

    const exit = path[path.length - 1].clone();
    const splash: InstancedMesh[] = [];
    for (let k = 0; k < 6; k++) {
      const sp = splashProto.createInstance(`atl-spl-${si}-${k}`);
      sp.parent = rigRoot;
      sp.isVisible = true;
      sp.setEnabled(true);
      splash.push(sp);
    }
    slideStreams.push({ path, drops, raft, splash, exit });
  }

  // --- C. Central Weir Waterfall Curtain & Celestial Globe Cascade Drops ---
  const wfTop = b2v(data.weirWaterfall.top);
  const wfBot = b2v(data.weirWaterfall.bottom);
  const wfDrops: { mesh: InstancedMesh; lane: number; phase: number }[] = [];
  for (let i = 0; i < 28; i++) {
    const d = splashProto.createInstance(`atl-wf-${i}`);
    d.parent = rigRoot;
    d.isVisible = true;
    d.setEnabled(true);
    wfDrops.push({ mesh: d, lane: ((i % 7) - 3) / 3.2, phase: (i / 28) });
  }

  const [gx, gy, gzTop, gzBot] = data.globeCenter;
  const globeDrops: { mesh: InstancedMesh; angle: number; phase: number }[] = [];
  for (let i = 0; i < 20; i++) {
    const d = splashProto.createInstance(`atl-gd-${i}`);
    d.parent = rigRoot;
    d.isVisible = true;
    d.setEnabled(true);
    globeDrops.push({ mesh: d, angle: (2 * Math.PI * (i % 10)) / 10, phase: i / 20 });
  }

  // Pulsing concentric ripples in Upper Infinity Pool & Lower Splash Pool
  const upC = b2v(data.upperPool);
  const loC = b2v(data.lowerPool);
  const ripples: { mesh: InstancedMesh; center: Vector3; maxR: number; phase: number }[] = [];
  for (let i = 0; i < 2; i++) {
    const ru = ringProto.createInstance(`atl-rup-${i}`);
    ru.parent = rigRoot;
    ru.position.set(upC.x, upC.y + 0.02, upC.z);
    ru.isVisible = true;
    ru.setEnabled(true);
    ripples.push({ mesh: ru, center: upC, maxR: 2.2, phase: i * 0.5 });

    const rl = ringProto.createInstance(`atl-rlo-${i}`);
    rl.parent = rigRoot;
    rl.position.set(loC.x, loC.y + 0.02, loC.z);
    rl.isVisible = true;
    rl.setEnabled(true);
    ripples.push({ mesh: rl, center: loC, maxR: 2.4, phase: i * 0.5 + 0.25 });
  }

  return {
    kind: 'atlantis',
    update(time: number) {
      // 1. Levitating mossy islets
      for (const isl of isletNodes) {
        isl.node.position.y = isl.base.y + Math.sin(time * 0.95 + isl.phase) * isl.amp;
        isl.node.rotation.y = Math.sin(time * 0.4 + isl.phase) * 0.16 + time * isl.spin * 0.25;
      }

      // 2. Spiral water slide surges, gliding rafts & lower lagoon splash plumes!
      for (let si = 0; si < slideStreams.length; si++) {
        const st = slideStreams[si];
        for (let k = 0; k < st.drops.length; k++) {
          const t = ((time * 0.42 + k / st.drops.length + si * 0.37) % 1 + 1) % 1;
          const { pos } = sampleOpenPath(st.path, t);
          st.drops[k].position.set(pos.x, pos.y - 0.22, pos.z);
          const sc = 0.65 + 0.55 * Math.sin(t * Math.PI);
          st.drops[k].scaling.set(sc * 1.4, sc * 0.65, sc * 1.4);
        }
        const rt = ((time * 0.24 + si * 0.5) % 1 + 1) % 1;
        const { pos: rPos, dir: rDir } = sampleOpenPath(st.path, rt);
        st.raft.position.set(rPos.x, rPos.y - 0.14, rPos.z);
        st.raft.rotation.y = Math.atan2(rDir.x, rDir.z);
        st.raft.rotation.x = -Math.asin(Math.max(-0.7, Math.min(0.7, rDir.y))) * 0.5;

        for (let k = 0; k < st.splash.length; k++) {
          const pt = ((time * 1.6 + k / st.splash.length) % 1 + 1) % 1;
          const ang = k * 1.05 + time * 1.2;
          st.splash[k].position.set(
            st.exit.x + Math.cos(ang) * pt * 0.58,
            loC.y + Math.sin(pt * Math.PI) * 0.48,
            st.exit.z + Math.sin(ang) * pt * 0.58,
          );
          const s = (1 - pt * 0.65) * 0.95;
          st.splash[k].scaling.setAll(s);
        }
      }

      // 3. Central Weir Waterfall cascading ribbons
      for (const wd of wfDrops) {
        const t = ((time * 1.15 + wd.phase) % 1 + 1) % 1;
        const xOff = wd.lane * data.weirWaterfall.width * 0.46;
        const yFall = wfTop.y + (wfBot.y - wfTop.y) * (t * t);
        wd.mesh.position.set(
          wfTop.x + (wfBot.x - wfTop.x) * t + xOff,
          yFall,
          wfTop.z + (wfBot.z - wfTop.z) * t - Math.sin(t * Math.PI) * 0.14,
        );
        wd.mesh.scaling.set(0.95, 1.35 + t * 0.85, 0.95);
      }

      // 4. Celestial Globe radial waterfall streams
      for (const gd of globeDrops) {
        const t = ((time * 1.25 + gd.phase) % 1 + 1) % 1;
        const rad = 1.02 + t * 0.38;
        gd.mesh.position.set(
          gx + Math.cos(gd.angle) * rad,
          gzTop + (gzBot - gzTop) * (t * t),
          gy + Math.sin(gd.angle) * rad,
        );
        gd.mesh.scaling.set(0.65, 1.25, 0.65);
      }

      // 5. Expanding lagoon ripple rings
      for (const rp of ripples) {
        const t = ((time * 0.42 + rp.phase) % 1 + 1) % 1;
        const s = 0.7 + t * rp.maxR;
        rp.mesh.scaling.set(s, 1, s);
      }
    },
  };
}

// ===========================================================================
// 3. EDEN (6x6): Enchanted Snowfall + Articulated Bears, Wolves, Hares, Bullfinches & Bear Fountain
// ===========================================================================
interface ArticulatedQuadruped {
  root: TransformNode;
  body: TransformNode;
  head?: TransformNode;
  legs: TransformNode[];
  tail?: TransformNode;
  patrol: Vector3[];
  speed: number;
  phase: number;
  strideAmp: number;
  isHopper?: boolean;
}

interface AnimatedBird {
  root: TransformNode;
  leftWing: Mesh;
  rightWing: Mesh;
  perches: Vector3[];
  phase: number;
}

async function buildEdenRig(
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator | undefined,
  loadSub: SubPrototypeLoader,
): Promise<MegaprojectRigController> {
  const data = MEGAPROJECT_ANIM_DATA.eden;
  const res = new RigResourceTracker(scene);
  res.bindDispose(rigRoot);

  const [bearBodyParts, bearLegParts, wolfBodyParts, wolfLegParts, hareParts, birdParts] = await Promise.all([
    loadSub('eden-bear-body').catch(() => null),
    loadSub('eden-bear-leg').catch(() => null),
    loadSub('eden-wolf-body').catch(() => null),
    loadSub('eden-wolf-leg').catch(() => null),
    loadSub('eden-hare').catch(() => null),
    loadSub('eden-bullfinch').catch(() => null),
  ]);
  if (rigRoot.isDisposed() || scene.isDisposed) {
    return { kind: 'eden', update: () => {} };
  }

  // --- A. Enchanted Winter Snowfall Microclimate (110 instanced drifting snowflakes!) ---
  const snowMat = res.mat('eden-snow-flake', '#f2f8ff', { alpha: 0.88, emissiveHex: '#dceeff', emissiveScale: 0.65, disableLighting: true });
  const flakeProto = res.proto(MeshBuilder.CreateSphere('eden-flake-proto', { diameter: 0.11, segments: 4 }, scene), snowMat);
  const flakes: { mesh: InstancedMesh; bx: number; bz: number; phase: number; speed: number; sway: number }[] = [];
  const half = data.snowBounds.halfSpan;
  const ySpan = data.snowBounds.zMax - data.snowBounds.zMin;
  for (let i = 0; i < 110; i++) {
    // Golden-ratio spiral distribution for natural even snow coverage across the 6x6 arboretum!
    const r = Math.sqrt((i + 0.5) / 110) * half;
    const ang = i * 2.3999632;
    const bx = Math.max(-half, Math.min(half, Math.cos(ang) * r * 1.15));
    const bz = Math.max(-half, Math.min(half, Math.sin(ang) * r * 1.15));
    const mesh = flakeProto.createInstance(`eden-flake-${i}`);
    mesh.parent = rigRoot;
    mesh.isVisible = true;
    mesh.setEnabled(true);
    flakes.push({
      mesh,
      bx,
      bz,
      phase: (i * 0.37) % 1,
      speed: 0.14 + (i % 5) * 0.028,
      sway: 0.38 + (i % 4) * 0.14,
    });
  }

  // Shared wing & fallback materials (only used for bird flapping wings or mocked tests)
  const wingMat = res.mat('eden-wing-slate', '#30343a', { specular: 0.12 });
  const fbBearMat = bearBodyParts?.length ? null : res.mat('eden-fb-bear', '#5d371e', { specular: 0.08 });
  const fbWolfMat = wolfBodyParts?.length ? null : res.mat('eden-fb-wolf', '#40444a', { specular: 0.10 });
  const fbHareMat = hareParts?.length ? null : res.mat('eden-fb-hare', '#d8d0c4', { specular: 0.08 });
  const fbBirdMat = birdParts?.length ? null : res.mat('eden-fb-bird', '#d62428', { emissiveHex: '#a8181c', emissiveScale: 0.2 });
  const animals: ArticulatedQuadruped[] = [];

  // --- B. Articulated Voxel-Sculpted Brown Grizzly Bears (4K baked torso + 4 swinging legs!) ---
  for (let bi = 0; bi < data.bearPatrols.length; bi++) {
    const patrol = data.bearPatrols[bi].map(b2v);
    const root = new TransformNode(`mega-eden-bear-${bi}`, scene);
    root.parent = rigRoot;
    const body = new TransformNode(`mega-eden-bear-body-${bi}`, scene);
    body.parent = root;
    const sc = 0.92;
    const legs: TransformNode[] = [];

    if (bearBodyParts?.length && bearLegParts?.length) {
      const bScale = new TransformNode(`bear-body-sc-${bi}`, scene);
      bScale.parent = body;
      bScale.scaling.setAll(sc);
      attachPrototypeCopies(bearBodyParts, bScale, `eden-bear-body-inst-${bi}`, shadow);
      for (const [lx, lz] of [[-0.20, 0.24], [0.20, 0.24], [-0.20, -0.32], [0.20, -0.32]]) {
        const lp = new TransformNode(`bear-leg-${bi}-${lx}-${lz}`, scene);
        lp.parent = body;
        lp.position.set(lx * sc, 0.52 * sc, lz * sc);
        lp.scaling.setAll(sc);
        attachPrototypeCopies(bearLegParts, lp, `eden-bear-leg-inst-${bi}-${lx}-${lz}`, shadow);
        legs.push(lp);
      }
    } else if (fbBearMat) {
      const torso = MeshBuilder.CreateBox(`bear-fb-${bi}`, { width: 0.5 * sc, height: 0.5 * sc, depth: 0.85 * sc }, scene);
      torso.parent = body; torso.position.set(0, 0.45 * sc, 0); torso.material = fbBearMat; torso.isPickable = false;
    }
    animals.push({ root, body, legs, patrol, speed: 0.042 + bi * 0.008, phase: bi * 0.45, strideAmp: 0.34 });
  }

  // --- C. 4 Articulated Voxel-Sculpted High-Contrast Timber Wolves (4K baked torso + 4 legs!) ---
  for (let wi = 0; wi < data.wolfPatrols.length; wi++) {
    const patrol = data.wolfPatrols[wi].map(b2v);
    const root = new TransformNode(`mega-eden-wolf-${wi}`, scene);
    root.parent = rigRoot;
    const body = new TransformNode(`mega-eden-wolf-body-${wi}`, scene);
    body.parent = root;
    const sc = 1.18;
    const legs: TransformNode[] = [];

    if (wolfBodyParts?.length && wolfLegParts?.length) {
      const wScale = new TransformNode(`wolf-body-sc-${wi}`, scene);
      wScale.parent = body;
      wScale.scaling.setAll(sc);
      attachPrototypeCopies(wolfBodyParts, wScale, `eden-wolf-body-inst-${wi}`, shadow);
      for (const [lx, lz] of [[-0.10, 0.20], [0.10, 0.20], [-0.10, -0.30], [0.10, -0.30]]) {
        const lp = new TransformNode(`wolf-leg-${wi}-${lx}-${lz}`, scene);
        lp.parent = body;
        lp.position.set(lx * sc, 0.44 * sc, lz * sc);
        lp.scaling.setAll(sc);
        attachPrototypeCopies(wolfLegParts, lp, `eden-wolf-leg-inst-${wi}-${lx}-${lz}`, shadow);
        legs.push(lp);
      }
    } else if (fbWolfMat) {
      const torso = MeshBuilder.CreateBox(`wolf-fb-${wi}`, { width: 0.28 * sc, height: 0.30 * sc, depth: 0.65 * sc }, scene);
      torso.parent = body; torso.position.set(0, 0.36 * sc, 0); torso.material = fbWolfMat; torso.isPickable = false;
    }
    animals.push({ root, body, legs, patrol, speed: 0.072 + wi * 0.012, phase: wi * 0.28, strideAmp: 0.48 });
  }

  // --- D. 3 Hopping Voxel-Sculpted Alpine Hares (black-tipped ears + fluffy cotton tail!) ---
  for (let hi = 0; hi < data.hareLoops.length; hi++) {
    const patrol = data.hareLoops[hi].map(b2v);
    const root = new TransformNode(`mega-eden-hare-${hi}`, scene);
    root.parent = rigRoot;
    const body = new TransformNode(`mega-eden-hare-body-${hi}`, scene);
    body.parent = root;
    const sc = 1.20;

    if (hareParts?.length) {
      body.scaling.setAll(sc);
      attachPrototypeCopies(hareParts, body, `eden-hare-inst-${hi}`, shadow);
    } else if (fbHareMat) {
      const torso = MeshBuilder.CreateBox(`hare-fb-${hi}`, { width: 0.2, height: 0.2, depth: 0.3 }, scene);
      torso.parent = body; torso.position.set(0, 0.14, 0); torso.material = fbHareMat; torso.isPickable = false;
    }
    animals.push({ root, body, legs: [], patrol, speed: 0.115 + hi * 0.02, phase: hi * 0.29, strideAmp: 0.4, isHopper: true });
  }

  // --- E. 4 Flitting Voxel-Sculpted Crimson Bullfinches (снігурі) with Flapping Wings ---
  const perches = data.bullfinchPerches.map(b2v);
  const birds: AnimatedBird[] = [];
  for (let fi = 0; fi < Math.min(4, perches.length); fi++) {
    const root = new TransformNode(`mega-eden-bird-${fi}`, scene);
    root.parent = rigRoot;
    const sc = 0.68;
    if (birdParts?.length) {
      const bScale = new TransformNode(`bird-body-sc-${fi}`, scene);
      bScale.parent = root;
      bScale.scaling.setAll(sc);
      attachPrototypeCopies(birdParts, bScale, `eden-bird-inst-${fi}`, shadow);
    } else if (fbBirdMat) {
      const chest = MeshBuilder.CreateBox(`bird-fb-${fi}`, { width: 0.14, height: 0.14, depth: 0.18 }, scene);
      chest.parent = root; chest.material = fbBirdMat; chest.isPickable = false;
    }
    const leftWing = MeshBuilder.CreateBox(`bird-lw-${fi}`, { width: 0.12, height: 0.016, depth: 0.065 }, scene);
    leftWing.parent = root; leftWing.position.set(-0.065, 0.06, -0.01); leftWing.material = wingMat; leftWing.isPickable = false;
    const rightWing = MeshBuilder.CreateBox(`bird-rw-${fi}`, { width: 0.12, height: 0.016, depth: 0.065 }, scene);
    rightWing.parent = root; rightWing.position.set(0.065, 0.06, -0.01); rightWing.material = wingMat; rightWing.isPickable = false;
    birds.push({ root, leftWing, rightWing, perches, phase: fi * 1.85 });
  }

  // --- F. Carved Stone Bear Fountain Live Icy Water Streams & Ripples ---
  const iceWaterMat = res.mat('eden-ice-water', '#c8ecfa', { alpha: 0.78, emissiveHex: '#92d6f5', emissiveScale: 0.45, disableLighting: true });
  const dropProto = res.proto(MeshBuilder.CreateSphere('eden-drop-proto', { diameter: 0.11, segments: 5 }, scene), iceWaterMat);
  const ringProto = res.proto(MeshBuilder.CreateTorus('eden-ring-proto', { diameter: 1.0, thickness: 0.04, tessellation: 18 }, scene), iceWaterMat);
  const [fx, fy, fzPond, fzTop] = data.fountainCenter;
  const fDrops: { mesh: InstancedMesh; angle: number; phase: number }[] = [];
  for (let i = 0; i < 24; i++) {
    const d = dropProto.createInstance(`eden-fdrop-${i}`);
    d.parent = rigRoot;
    d.isVisible = true;
    d.setEnabled(true);
    fDrops.push({ mesh: d, angle: (2 * Math.PI * (i % 6)) / 6, phase: i / 24 });
  }
  const fRipples: InstancedMesh[] = [];
  for (let ri = 0; ri < 2; ri++) {
    const r = ringProto.createInstance(`eden-frip-${ri}`);
    r.parent = rigRoot;
    r.position.set(fx, fzPond + 0.03, fy);
    r.isVisible = true;
    r.setEnabled(true);
    fRipples.push(r);
  }

  return {
    kind: 'eden',
    update(time: number) {
      // 1. Swirling drifting winter snowfall across the 6x6 arboretum!
      for (const fl of flakes) {
        const t = ((time * fl.speed + fl.phase) % 1 + 1) % 1;
        const y = data.snowBounds.zMax - t * ySpan;
        const x = fl.bx + Math.sin(time * 0.9 + fl.phase * 14) * fl.sway;
        const z = fl.bz + Math.cos(time * 0.75 + fl.phase * 11) * fl.sway;
        fl.mesh.position.set(x, y, z);
        const edgeFade = Math.sin(t * Math.PI);
        const s = 0.55 + 0.65 * edgeFade;
        fl.mesh.scaling.setAll(s);
      }

      // 2. Patrolling Articulated Bears, Prowling Wolves & Bunny-Hopping Hares!
      for (const a of animals) {
        const u = time * a.speed + a.phase;
        const { pos, dir } = sampleClosedSpline(a.patrol, u);
        a.root.position.copyFrom(pos);
        a.root.rotation.y = Math.atan2(dir.x, dir.z);

        if (a.isHopper) {
          // Real parabolic bunny-hop cycles with snappy landing!
          const hopCycle = ((time * 2.8 + a.phase * 5) % 1 + 1) % 1;
          const hopH = hopCycle < 0.72 ? Math.sin((hopCycle / 0.72) * Math.PI) * 0.26 : 0;
          a.body.position.y = hopH;
          a.body.rotation.x = hopCycle < 0.72 ? -Math.cos((hopCycle / 0.72) * Math.PI) * 0.28 : 0;
          if (a.head) a.head.rotation.y = Math.sin(time * 5.2 + a.phase * 7) * 0.22;
        } else {
          // Diagonal quadruped gait (FL+BR paired vs FR+BL paired!) + organic body sway & breathing bob
          const stride = time * (a.speed * 62) + a.phase * 10;
          const swing = Math.sin(stride) * a.strideAmp;
          if (a.legs.length === 4) {
            a.legs[0].rotation.x = swing;
            a.legs[3].rotation.x = swing;
            a.legs[1].rotation.x = -swing;
            a.legs[2].rotation.x = -swing;
          }
          a.body.position.y = Math.abs(Math.sin(stride)) * 0.032;
          a.body.rotation.z = Math.sin(stride) * 0.048;
          a.body.rotation.x = Math.cos(stride) * 0.035;
          if (a.head) {
            a.head.rotation.y = Math.sin(time * 1.15 + a.phase * 6) * 0.28;
            a.head.rotation.x = Math.sin(time * 1.8 + a.phase * 3) * 0.08;
          }
          if (a.tail) a.tail.rotation.y = Math.sin(time * 4.5 + a.phase * 9) * 0.34;
        }
      }

      // 3. Flitting Crimson Bullfinches hopping between frosted birch perches!
      for (let fi = 0; fi < birds.length; fi++) {
        const b = birds[fi];
        const cycle = ((time * 0.22 + b.phase * 0.3) % 1 + 1) % 1;
        const pA = b.perches[fi % b.perches.length];
        const pB = b.perches[(fi + 1) % b.perches.length];
        if (cycle < 0.65) {
          // Perched gently bobbing & looking around
          b.root.position.copyFrom(pA);
          b.root.position.y += Math.abs(Math.sin(time * 4.5 + b.phase)) * 0.03;
          b.root.rotation.y = Math.sin(time * 2.1 + b.phase) * 0.85;
          b.leftWing.rotation.z = 0.2;
          b.rightWing.rotation.z = -0.2;
        } else {
          // Short fluttering flight arc to neighboring branch & back!
          const ft = (cycle - 0.65) / 0.35;
          const pingPong = ft < 0.5 ? ft * 2 : (1 - ft) * 2;
          const pos = Vector3.Lerp(pA, pB, pingPong);
          pos.y += Math.sin(pingPong * Math.PI) * 0.55;
          b.root.position.copyFrom(pos);
          const dir = (ft < 0.5 ? pB.subtract(pA) : pA.subtract(pB));
          b.root.rotation.y = Math.atan2(dir.x, dir.z);
          const flap = Math.sin(time * 28 + b.phase) * 0.85;
          b.leftWing.rotation.z = flap;
          b.rightWing.rotation.z = -flap;
        }
      }

      // 4. Icy Bear Fountain cascading streams & expanding frost ripples!
      for (const fd of fDrops) {
        const t = ((time * 1.15 + fd.phase) % 1 + 1) % 1;
        const rad = 0.40 + t * 0.48;
        fd.mesh.position.set(
          fx + Math.cos(fd.angle) * rad,
          fzTop + (fzPond - fzTop) * (t * t),
          fy + Math.sin(fd.angle) * rad,
        );
        fd.mesh.scaling.set(0.65, 1.15, 0.65);
      }
      for (let ri = 0; ri < fRipples.length; ri++) {
        const t = ((time * 0.45 + ri * 0.5) % 1 + 1) % 1;
        const s = 0.85 + t * 1.85;
        fRipples[ri].scaling.set(s, 1, s);
      }
    },
  };
}

// ===========================================================================
// Public Entry Points Wired Into ChallengeModels & IslandRenderer
// ===========================================================================
export async function attachMegaprojectRig(
  kind: MegaprojectKind,
  visual: TransformNode,
  offsetX: number,
  offsetY: number,
  offsetZ: number,
  scene: Scene,
  shadow: ShadowGenerator | undefined,
  loadSub: SubPrototypeLoader,
): Promise<TransformNode | null> {
  if (visual.isDisposed() || scene.isDisposed) return null;
  const rigRoot = new TransformNode(`mega-live-${kind}`, scene);
  rigRoot.parent = visual;
  rigRoot.position.set(offsetX, offsetY, offsetZ);

  let controller: MegaprojectRigController;
  if (kind === 'neverland') {
    controller = await buildNeverlandRig(rigRoot, scene, shadow, loadSub);
  } else if (kind === 'atlantis') {
    controller = await buildAtlantisRig(rigRoot, scene, shadow, loadSub);
  } else {
    controller = await buildEdenRig(rigRoot, scene, shadow, loadSub);
  }

  if (rigRoot.isDisposed() || scene.isDisposed) return null;
  rigRoot.metadata = { megaLiveRig: controller, keepDecor: true };
  // Initialize pose cleanly at t = 0 so the very first rendered frame has zero unplaced actors!
  controller.update(0);
  return rigRoot;
}

export function updateLiveMegaprojectRigs(root: TransformNode, time: number): boolean {
  if (!root.isEnabled() || root.isDisposed()) return false;
  let updated = false;
  for (const node of root.getDescendants(false)) {
    const ctrl = node.metadata?.megaLiveRig as MegaprojectRigController | undefined;
    if (ctrl) {
      ctrl.update(time);
      updated = true;
    }
  }
  return updated;
}
