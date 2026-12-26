/**
 * Unified live Babylon.js animation & GLSL shader VFX rig system for Sectors I–V buildings & shrines.
 *
 * Covers 15 distinct animated assets:
 *  - Sector V Deities: deity-moloch (roaring chest furnace flames, offering bowl, 4 braziers, chimneys, embers),
 *    deity-cthulhu (rotating eldritch halo aura, 4 emerald braziers, pulsing eyes, rising motes),
 *    deity-dagon (swirling abyssal bowl vortex, pulsing trident orb, 4 cyan coral braziers, sea spores).
 *  - Sector V Underground: hall (obsidian triple-spiral floor vortex, 4 braziers, 4 torches, altar candelabrum),
 *    library (2 wall torches, emerald banker's lamp volumetric cone, armillary dust motes),
 *    quarters (3 votive candles, 3 wall lanterns), entrance & sealedEntrance (flickering sconce halos).
 *  - Sector III Thrill Bay: carousel (true 2K-baked spinning rotor + alternating galloping hippocampi + chasing bulbs),
 *    stage (twin swaying volumetric theatrical spotlights + footlight shimmer).
 *  - Sector IV Coastal Shield: pump (true 2K-baked spinning flywheel + churning GLSL caustic sump water + steam),
 *    weatherStation (true 2K-baked spinning anemometer + wind-reactive swaying weathervane),
 *    generator (crackling high-voltage GLSL plasma arcs + twin smokestack steam plumes),
 *    pressCenter (expanding wireless radio wave pulses + Morse-like amber beacon).
 *  - Sector I Golden Coast: casino (chasing Art Deco golden marquee bulbs intensifying at dusk/night).
 *
 * Strictly zero leaks: rig-owned helper meshes/materials dispose on rigRoot.onDisposeObservable;
 * shared GLSL ShaderMaterials come from getBuildingShaderBank(scene) and are never disposed per-building.
 */
import {
  Color3,
  Mesh,
  MeshBuilder,
  ShaderMaterial,
  StandardMaterial,
  TransformNode,
  Vector3,
  type InstancedMesh,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { getBuildingShaderBank } from './building-shaders.ts';
import type { Building } from './content';
import type { SubPrototypeLoader } from './megaproject-animations.ts';

export interface BuildingAnimEnv {
  daylight: number;
  storm: number;
  operating: boolean;
  /** 0..1 simulation day clock phase (0.0 = 00:00, 0.5 = 12:00). */
  dayPhase?: number;
}

export interface BuildingRigController {
  kind: string;
  update: (time: number, env: BuildingAnimEnv) => void;
}

type Vec3Tuple = readonly [number, number, number];

/** Convert Blender (x, y, z) to Babylon.js (x, z, y). */
function b2v(p: Vec3Tuple): Vector3 {
  return new Vector3(p[0], p[2], p[1]);
}

const ANIMATED_KINDS = new Set<Building['kind']>([
  'statue',
  'carousel',
  'pump',
  'weatherStation',
  'newsOffice',
  'airport',
  'water',
  'miniGolf',
  'lookout',
  'chapel',
  'cafe',
  'house',
  'bungalow',
  'museum',
  'garden',
  'pier',
  'beach',
  'ringToss',
  'lemonade',
  'gift',
  'warehouse',
  'staff',
  'seawall',
  'lamp',
  'toilet',
  'generator',
  'pressCenter',
  'stage',
  'casino',
  'hall',
  'library',
  'quarters',
  'entrance',
  'sealedEntrance',
]);

export function hasLiveBuildingRig(b: Building): boolean {
  return ANIMATED_KINDS.has(b.kind);
}

class LiveRigResources {
  private mats: StandardMaterial[] = [];
  private protos: Mesh[] = [];
  private scene: Scene;

  constructor(scene: Scene) {
    this.scene = scene;
  }

  emissiveMat(name: string, hex: string, alpha = 1): StandardMaterial {
    const m = new StandardMaterial(name, this.scene);
    const c = Color3.FromHexString(hex);
    m.diffuseColor = Color3.Black();
    m.specularColor = Color3.Black();
    m.emissiveColor = c;
    m.disableLighting = true;
    if (alpha < 1) {
      m.alpha = alpha;
      m.disableDepthWrite = true;
    }
    this.mats.push(m);
    return m;
  }

  solidMat(name: string, hex: string, specHex = '#554a3a'): StandardMaterial {
    const m = new StandardMaterial(name, this.scene);
    m.diffuseColor = Color3.FromHexString(hex);
    m.specularColor = Color3.FromHexString(specHex);
    m.specularPower = 48;
    m.emissiveColor = Color3.FromHexString(hex).scale(0.18);
    this.mats.push(m);
    return m;
  }

  proto(mesh: Mesh, mat: StandardMaterial | ShaderMaterial): Mesh {
    mesh.material = mat;
    mesh.isVisible = false;
    mesh.isPickable = false;
    mesh.setEnabled(false);
    this.protos.push(mesh);
    return mesh;
  }

  bindDispose(root: TransformNode): void {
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

function attachSubInstances(
  parts: Mesh[] | null,
  parent: TransformNode,
  buildingId: number,
  shadow: ShadowGenerator,
  namePrefix: string,
): InstancedMesh[] {
  if (!parts || !parts.length) return [];
  const out: InstancedMesh[] = [];
  for (let i = 0; i < parts.length; i++) {
    const part = parts[i];
    if (part.isDisposed()) continue;
    part.receiveShadows = true;
    const inst = part.createInstance(`${namePrefix}-${i}`);
    inst.parent = parent;
    inst.position.set(0, 0, 0);
    inst.metadata = { building: buildingId };
    inst.isPickable = true;
    inst.isVisible = true;
    inst.visibility = 1;
    inst.setEnabled(true);
    shadow.addShadowCaster(inst);
    out.push(inst);
  }
  return out;
}

/** Create a crossed multi-plane volumetric GLSL flame cluster (reads 3D from every camera orbit). */
function createFlameCluster(
  name: string,
  pos: Vec3Tuple,
  width: number,
  height: number,
  planes: number,
  mat: ShaderMaterial,
  parent: TransformNode,
  scene: Scene,
  yawOffset = 0,
): TransformNode {
  const holder = new TransformNode(name, scene);
  holder.parent = parent;
  holder.position.copyFrom(b2v(pos));
  for (let i = 0; i < planes; i++) {
    const p = MeshBuilder.CreatePlane(
      `${name}-p${i}`,
      { width, height, sideOrientation: Mesh.DOUBLESIDE },
      scene,
    );
    p.parent = holder;
    p.position.y = height * 0.44;
    p.rotation.y = yawOffset + (Math.PI * i) / planes;
    p.material = mat;
    p.isPickable = false;
  }
  return holder;
}

/** Create a double-crossed GLSL lightning ribbon bridging two exact Blender 3D points. */
function createPlasmaSpan(
  name: string,
  startBlender: Vec3Tuple,
  endBlender: Vec3Tuple,
  thickness: number,
  mat: ShaderMaterial,
  parent: TransformNode,
  scene: Scene,
): TransformNode {
  const a = b2v(startBlender);
  const b = b2v(endBlender);
  const mid = Vector3.Center(a, b);
  const delta = b.subtract(a);
  const len = Math.max(0.05, delta.length());
  const dir = delta.scale(1 / len);

  const spanRoot = new TransformNode(name, scene);
  spanRoot.parent = parent;
  spanRoot.position.copyFrom(mid);

  // Align local +X along the bolt vector
  const yaw = Math.atan2(-dir.z, dir.x);
  const horiz = Math.hypot(dir.x, dir.z);
  const pitch = Math.atan2(dir.y, horiz);
  spanRoot.rotation.set(0, yaw, pitch);

  for (let i = 0; i < 2; i++) {
    const strip = MeshBuilder.CreatePlane(
      `${name}-s${i}`,
      { width: len, height: thickness, sideOrientation: Mesh.DOUBLESIDE },
      scene,
    );
    strip.parent = spanRoot;
    strip.rotation.x = i === 0 ? 0 : Math.PI * 0.5;
    strip.material = mat;
    strip.isPickable = false;
  }
  return spanRoot;
}

interface FloatingParticle {
  mesh: InstancedMesh;
  origin: Vector3;
  phase: number;
  speed: number;
  height: number;
  swirlR: number;
  baseScale: number;
  driftX: number;
  driftZ: number;
}

function spawnParticles(
  proto: Mesh,
  origins: Vec3Tuple[],
  countPerOrigin: number,
  height: number,
  speed: number,
  swirlR: number,
  baseScale: number,
  parent: TransformNode,
  prefix: string,
  driftX = 0,
  driftZ = 0,
): FloatingParticle[] {
  const out: FloatingParticle[] = [];
  let idx = 0;
  for (let oi = 0; oi < origins.length; oi++) {
    const origin = b2v(origins[oi]);
    for (let k = 0; k < countPerOrigin; k++) {
      const inst = proto.createInstance(`${prefix}-${idx}`);
      inst.parent = parent;
      inst.isPickable = false;
      inst.isVisible = true;
      inst.setEnabled(true);
      out.push({
        mesh: inst,
        origin,
        phase: ((k + oi * 0.37) / countPerOrigin) % 1,
        speed: speed * (0.85 + ((idx * 17) % 10) * 0.03),
        height: height * (0.86 + ((idx * 13) % 7) * 0.04),
        swirlR,
        baseScale: baseScale * (0.78 + ((idx * 11) % 6) * 0.08),
        driftX,
        driftZ,
      });
      idx++;
    }
  }
  return out;
}

function updateParticles(list: FloatingParticle[], time: number, intensity = 1): void {
  for (const p of list) {
    const u = ((time * p.speed + p.phase) % 1 + 1) % 1;
    const ang = u * Math.PI * 4 + p.phase * 12;
    p.mesh.position.set(
      p.origin.x + Math.cos(ang) * p.swirlR * (0.3 + u * 0.9) + p.driftX * u,
      p.origin.y + u * p.height,
      p.origin.z + Math.sin(ang) * p.swirlR * (0.3 + u * 0.9) + p.driftZ * u,
    );
    const fade = Math.sin(u * Math.PI) * intensity;
    const s = p.baseScale * Math.max(0.001, fade);
    p.mesh.scaling.setAll(s);
    p.mesh.isVisible = fade > 0.04;
  }
}

// ===========================================================================
// 1. MOLOCH — Roaring Chest Furnace Fire, Bowl Blaze, 4 Braziers, Chimneys & Embers
// ===========================================================================
function buildMolochRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Roaring layered inferno INSIDE the riveted iron chest furnace (bars sit at y = 0.485)
  const furnaceLayers: TransformNode[] = [];
  for (const [idx, ly, lw, lh, yaw] of [
    [0, 0.435, 0.56, 0.58, 0.0],
    [1, 0.458, 0.52, 0.56, 0.24],
    [2, 0.468, 0.46, 0.52, -0.26],
    [3, 0.494, 0.28, 0.42, 0.08], // lively central fire tongue licking right through center grate gap
  ] as const) {
    furnaceLayers.push(
      createFlameCluster(
        `moloch-chest-fire-${idx}`,
        [0.0, ly, 1.92],
        lw,
        lh,
        1,
        shaders.fireInferno,
        rigRoot,
        scene,
        yaw,
      ),
    );
  }

  // Molten incandescent interior hearth core glow behind grate bars
  const hearthGlowMat = res.emissiveMat('moloch-hearth-glow', '#ff6e12', 0.48);
  const hearthGlow = MeshBuilder.CreatePlane(
    'moloch-hearth-core',
    { width: 0.58, height: 0.56, sideOrientation: Mesh.DOUBLESIDE },
    scene,
  );
  hearthGlow.parent = rigRoot;
  hearthGlow.position.copyFrom(b2v([0.0, 0.432, 2.15]));
  hearthGlow.material = hearthGlowMat;
  hearthGlow.isPickable = false;

  // Blazing sacrificial offering bowl in Moloch's cupped gauntlets
  const bowlFire = createFlameCluster(
    'moloch-bowl-fire',
    [0.0, 0.86, 1.72],
    0.58,
    0.66,
    3,
    shaders.fireInferno,
    rigRoot,
    scene,
  );

  // 4 corner tripod braziers
  const braziers: TransformNode[] = [];
  for (const [bx, by] of [
    [-1.52, -1.52],
    [1.52, -1.52],
    [-1.52, 1.52],
    [1.52, 1.52],
  ] as const) {
    braziers.push(
      createFlameCluster(
        `moloch-brazier-${bx > 0 ? 'p' : 'n'}${by > 0 ? 'p' : 'n'}`,
        [bx, by, 0.78],
        0.46,
        0.58,
        2,
        shaders.fireInferno,
        rigRoot,
        scene,
      ),
    );
  }

  // Subtle floor dais grate shimmer planes
  for (const [gx, gy, gw, gd] of [
    [0.0, 1.32, 0.72, 0.24],
    [-1.35, 0.15, 0.24, 0.72],
    [1.35, 0.15, 0.24, 0.72],
  ] as const) {
    const gp = MeshBuilder.CreateGround('moloch-grate-glow', { width: gw, height: gd }, scene);
    gp.parent = rigRoot;
    gp.position.copyFrom(b2v([gx, gy, 0.408]));
    gp.material = hearthGlowMat;
    gp.isPickable = false;
  }

  // Rising molten sparks from chest furnace, offering bowl & chimneys
  const emberMat = res.emissiveMat('moloch-ember-mat', '#ffae38');
  const emberProto = res.proto(
    MeshBuilder.CreateSphere('moloch-ember-proto', { diameter: 0.052, segments: 4 }, scene),
    emberMat,
  );
  const embers = spawnParticles(
    emberProto,
    [
      [0.0, 0.52, 2.18],
      [0.0, 0.86, 1.88],
      [-1.04, -0.56, 3.76],
      [1.04, -0.56, 3.76],
    ],
    4,
    1.15,
    0.42,
    0.16,
    1.0,
    rigRoot,
    'moloch-ember',
  );

  // Dark rising furnace soot puffs from twin rear chimneys
  const sootMat = res.emissiveMat('moloch-soot-mat', '#291a14', 0.44);
  const sootProto = res.proto(
    MeshBuilder.CreateSphere('moloch-soot-proto', { diameter: 0.24, segments: 5 }, scene),
    sootMat,
  );
  const chimneySmoke = spawnParticles(
    sootProto,
    [
      [-1.04, -0.56, 3.78],
      [1.04, -0.56, 3.78],
    ],
    4,
    1.45,
    0.26,
    0.18,
    1.0,
    rigRoot,
    'moloch-soot',
    0.16,
    -0.12,
  );

  return {
    kind: 'deity-moloch',
    update(time, env) {
      const power = env.operating ? 1.0 : 0.35;
      const pulse = 0.88 + Math.sin(time * 8.4) * 0.12 + Math.cos(time * 14.1) * 0.06;
      hearthGlowMat.alpha = (0.36 + pulse * 0.20) * power;
      for (let i = 0; i < furnaceLayers.length; i++) {
        const f = 0.92 + Math.sin(time * 9.2 + i * 1.4) * 0.10;
        furnaceLayers[i].scaling.set(1, f * power, 1);
      }
      bowlFire.scaling.set(1, (0.94 + Math.sin(time * 7.5 + 0.7) * 0.11) * power, 1);
      for (let i = 0; i < braziers.length; i++) {
        braziers[i].scaling.set(1, (0.92 + Math.sin(time * 6.8 + i * 1.9) * 0.12) * power, 1);
      }
      updateParticles(embers, time, power);
      updateParticles(chimneySmoke, time, power);
    },
  };
}

// ===========================================================================
// 2. CTHULHU — Rotating Eldritch Astrolabe Halo, 4 Emerald Braziers & Rising Motes
// ===========================================================================
function buildCthulhuRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Rotating arcane emerald aura framed inside the broken bronze astrolabe halo
  const haloAura = MeshBuilder.CreatePlane(
    'cthulhu-halo-aura',
    { width: 1.56, height: 1.56, sideOrientation: Mesh.DOUBLESIDE },
    scene,
  );
  haloAura.parent = rigRoot;
  haloAura.position.copyFrom(b2v([0.0, -0.44, 3.38]));
  haloAura.material = shaders.auraEmerald;
  haloAura.isPickable = false;

  // 4 corner cold emerald eldritch braziers
  const braziers: TransformNode[] = [];
  for (const [bx, by] of [
    [-1.52, -1.52],
    [1.52, -1.52],
    [-1.52, 1.52],
    [1.52, 1.52],
  ] as const) {
    braziers.push(
      createFlameCluster(
        `cthulhu-brazier-${bx > 0 ? 'p' : 'n'}${by > 0 ? 'p' : 'n'}`,
        [bx, by, 0.78],
        0.44,
        0.56,
        2,
        shaders.fireEmerald,
        rigRoot,
        scene,
      ),
    );
  }

  // Twin subtle pulsing emerald eye glints
  const eyeMat = res.emissiveMat('cthulhu-eye-glint', '#6affb8', 0.85);
  const eyes: Mesh[] = [];
  for (const sx of [-1, 1]) {
    const e = MeshBuilder.CreateSphere('cthulhu-eye', { diameter: 0.075, segments: 6 }, scene);
    e.parent = rigRoot;
    e.position.copyFrom(b2v([sx * 0.165, 0.47, 3.05]));
    e.material = eyeMat;
    e.isPickable = false;
    eyes.push(e);
  }

  // Rising emerald eldritch motes
  const moteMat = res.emissiveMat('cthulhu-mote-mat', '#48f29e');
  const moteProto = res.proto(
    MeshBuilder.CreateSphere('cthulhu-mote-proto', { diameter: 0.05, segments: 4 }, scene),
    moteMat,
  );
  const motes = spawnParticles(
    moteProto,
    [
      [-0.72, 0.25, 1.1],
      [0.72, 0.25, 1.1],
      [0.0, -0.35, 2.2],
    ],
    4,
    2.1,
    0.22,
    0.34,
    1.0,
    rigRoot,
    'cthulhu-mote',
  );

  return {
    kind: 'deity-cthulhu',
    update(time, env) {
      const power = env.operating ? 1.0 : 0.35;
      haloAura.rotation.z = time * 0.28;
      const haloScale = (0.94 + Math.sin(time * 2.1) * 0.06) * (0.6 + 0.4 * power);
      haloAura.scaling.setAll(haloScale);
      const eyePulse = 0.78 + Math.sin(time * 3.4) * 0.22;
      eyeMat.alpha = eyePulse * power;
      for (const e of eyes) e.scaling.setAll(0.85 + eyePulse * 0.25);
      for (let i = 0; i < braziers.length; i++) {
        braziers[i].scaling.set(1, (0.90 + Math.sin(time * 5.6 + i * 1.7) * 0.12) * power, 1);
      }
      updateParticles(motes, time, power);
    },
  };
}

// ===========================================================================
// 3. DAGON — Swirling Abyssal Bowl Vortex, Pulsing Trident Orb & 4 Cyan Braziers
// ===========================================================================
function buildDagonRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Swirling cyan vortex disc resting over the hammered bronze offering bowl
  const bowlVortex = MeshBuilder.CreateGround(
    'dagon-bowl-vortex',
    { width: 0.84, height: 0.84 },
    scene,
  );
  bowlVortex.parent = rigRoot;
  bowlVortex.position.copyFrom(b2v([0.0, 0.80, 1.73]));
  bowlVortex.material = shaders.auraCyan;
  bowlVortex.isPickable = false;

  // Bioluminescent sea-fire rising from offering bowl
  const bowlFlame = createFlameCluster(
    'dagon-bowl-fire',
    [0.0, 0.80, 1.74],
    0.42,
    0.50,
    2,
    shaders.fireAbyssCyan,
    rigRoot,
    scene,
  );

  // Pulsing Trident Crown Cyan Energy Orb + crossed vertical aura halos
  const orbHolder = new TransformNode('dagon-trident-orb', scene);
  orbHolder.parent = rigRoot;
  orbHolder.position.copyFrom(b2v([0.98, 0.66, 3.56]));
  for (let i = 0; i < 2; i++) {
    const aura = MeshBuilder.CreatePlane(
      `dagon-orb-aura-${i}`,
      { width: 0.78, height: 0.78, sideOrientation: Mesh.DOUBLESIDE },
      scene,
    );
    aura.parent = orbHolder;
    aura.rotation.y = i * Math.PI * 0.5;
    aura.material = shaders.auraCyan;
    aura.isPickable = false;
  }

  // 4 corner coral cyan braziers
  const braziers: TransformNode[] = [];
  for (const [bx, by] of [
    [-1.52, -1.52],
    [1.52, -1.52],
    [-1.52, 1.52],
    [1.52, 1.52],
  ] as const) {
    braziers.push(
      createFlameCluster(
        `dagon-brazier-${bx > 0 ? 'p' : 'n'}${by > 0 ? 'p' : 'n'}`,
        [bx, by, 0.78],
        0.44,
        0.54,
        2,
        shaders.fireAbyssCyan,
        rigRoot,
        scene,
      ),
    );
  }

  // Rising bioluminescent deep-sea plankton spores
  const sporeMat = res.emissiveMat('dagon-spore-mat', '#5cf2ff');
  const sporeProto = res.proto(
    MeshBuilder.CreateSphere('dagon-spore-proto', { diameter: 0.048, segments: 4 }, scene),
    sporeMat,
  );
  const spores = spawnParticles(
    sporeProto,
    [
      [0.0, 0.80, 1.78],
      [0.98, 0.66, 3.35],
      [-0.65, 0.10, 1.25],
    ],
    4,
    1.75,
    0.24,
    0.28,
    1.0,
    rigRoot,
    'dagon-spore',
  );

  return {
    kind: 'deity-dagon',
    update(time, env) {
      const power = env.operating ? 1.0 : 0.35;
      bowlVortex.rotation.y = -time * 0.65;
      orbHolder.rotation.y = time * 0.75;
      const pulse = (0.90 + Math.sin(time * 3.1) * 0.14) * (0.55 + 0.45 * power);
      orbHolder.scaling.setAll(pulse);
      bowlFlame.scaling.set(1, (0.92 + Math.sin(time * 6.4) * 0.11) * power, 1);
      for (let i = 0; i < braziers.length; i++) {
        braziers[i].scaling.set(1, (0.92 + Math.sin(time * 5.9 + i * 1.6) * 0.11) * power, 1);
      }
      updateParticles(spores, time, power);
    },
  };
}

// ===========================================================================
// 4. CAROUSEL — Real 2K-Baked Spinning Rotor + Alternating Galloping Hippocampi + Bulbs
// ===========================================================================
async function buildCarouselRig(
  b: Building,
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator,
  loadSub: SubPrototypeLoader,
): Promise<BuildingRigController> {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const [rotorParts, hippoAParts, hippoBParts] = await Promise.all([
    loadSub('carousel-rotor'),
    loadSub('carousel-hippo-a'),
    loadSub('carousel-hippo-b'),
  ]);

  const rotor = new TransformNode('carousel-rotor-pivot', scene);
  rotor.parent = rigRoot;
  rotor.position.copyFrom(b2v([0.20, 0.04, 0.0]));

  const hippoA = new TransformNode('carousel-hippo-a-pivot', scene);
  hippoA.parent = rotor;

  const hippoB = new TransformNode('carousel-hippo-b-pivot', scene);
  hippoB.parent = rotor;

  if (!rigRoot.isDisposed()) {
    attachSubInstances(rotorParts, rotor, b.id, shadow, 'carousel-rotor-inst');
    attachSubInstances(hippoAParts, hippoA, b.id, shadow, 'carousel-hippo-a-inst');
    attachSubInstances(hippoBParts, hippoB, b.id, shadow, 'carousel-hippo-b-inst');
  }

  // 16 chasing carnival marquee bulbs around upper pavilion cornice (center [0.20, 0.04, 2.66], R = 2.26)
  const bulbMat = res.emissiveMat('carousel-bulb-mat', '#ffe299');
  const bulbProto = res.proto(
    MeshBuilder.CreateSphere('carousel-bulb-proto', { diameter: 0.075, segments: 5 }, scene),
    bulbMat,
  );
  const bulbs: InstancedMesh[] = [];
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    const inst = bulbProto.createInstance(`carousel-bulb-${i}`);
    inst.parent = rigRoot;
    inst.position.copyFrom(b2v([0.20 + Math.cos(a) * 2.24, 0.04 + Math.sin(a) * 2.24, 2.66]));
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    bulbs.push(inst);
  }

  let spinPhase = 0;
  let bobPhase = 0;
  let lastTime: number | null = null;

  return {
    kind: 'carousel',
    update(time, env) {
      const dt = lastTime === null ? 0 : Math.max(0, Math.min(0.1, time - lastTime));
      lastTime = time;
      const speedScale = env.operating ? 1.0 : 0.0;
      spinPhase += dt * 0.56 * speedScale;
      bobPhase += dt * 2.55 * speedScale;

      rotor.rotation.y = spinPhase;
      const gallop = Math.sin(bobPhase) * 0.14;
      hippoA.position.y = gallop;
      hippoB.position.y = -gallop;

      const duskBoost = 0.72 + (1 - env.daylight) * 0.48;
      for (let i = 0; i < bulbs.length; i++) {
        const wave = 0.55 + 0.45 * Math.sin(time * 5.2 - i * 0.78);
        bulbs[i].scaling.setAll(env.operating ? wave * duskBoost : 0.35);
      }
    },
  };
}

// ===========================================================================
// 5. PUMP STATION — Real 2K-Baked Spinning Flywheel + Churning GLSL Caustic Sump Water
// ===========================================================================
async function buildPumpRig(
  b: Building,
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator,
  loadSub: SubPrototypeLoader,
): Promise<BuildingRigController> {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const flywheelParts = await loadSub('pump-flywheel');

  const flywheel = new TransformNode('pump-flywheel-pivot', scene);
  flywheel.parent = rigRoot;
  flywheel.position.copyFrom(b2v([0.25, 0.18, 1.24]));

  if (!rigRoot.isDisposed()) {
    attachSubInstances(flywheelParts, flywheel, b.id, shadow, 'pump-flywheel-inst');
  }

  // Churning turquoise caustic sump water inside the recessed bronze drain basin
  const sumpMesh = MeshBuilder.CreateGround(
    'pump-sump-water',
    { width: 1.12, height: 1.02, subdivisions: 8 },
    scene,
  );
  sumpMesh.parent = rigRoot;
  sumpMesh.position.copyFrom(b2v([0.68, -1.09, 0.25]));
  sumpMesh.material = shaders.sumpWater;
  sumpMesh.isPickable = false;

  // Rhythmic white steam puffs from upper exhaust pipe
  const steamMat = res.emissiveMat('pump-steam-mat', '#dce8ee', 0.48);
  const steamProto = res.proto(
    MeshBuilder.CreateSphere('pump-steam-proto', { diameter: 0.16, segments: 5 }, scene),
    steamMat,
  );
  const steam = spawnParticles(
    steamProto,
    [[-0.86, 0.84, 3.06]],
    5,
    1.15,
    0.45,
    0.12,
    1.0,
    rigRoot,
    'pump-steam',
    0.18,
    0.08,
  );

  let wheelAngle = 0;
  let lastTime: number | null = null;

  return {
    kind: 'pump',
    update(time, env) {
      const dt = lastTime === null ? 0 : Math.max(0, Math.min(0.1, time - lastTime));
      lastTime = time;
      const rate = env.operating ? 2.8 + env.storm * 2.2 : 0.0;
      wheelAngle += dt * rate;
      flywheel.rotation.x = wheelAngle;
      updateParticles(steam, time, env.operating ? 0.9 : 0.0);
    },
  };
}

// ===========================================================================
// Helper: Live 3D Analog Clock Hands (Facing -Y in Blender -> -Z in Babylon)
// ===========================================================================
interface ClockHandsRig {
  hourPivot: TransformNode;
  minutePivot: TransformNode;
  accentPivot: TransformNode;
  updateClock: (time: number, env: BuildingAnimEnv, mode: 'barometer' | 'seconds') => void;
}

function createClockFaceHands(
  prefix: string,
  dialCenterBlender: Vec3Tuple,
  radius: number,
  rigRoot: TransformNode,
  scene: Scene,
  res: LiveRigResources,
  accentHex: string,
): ClockHandsRig {
  const ironMat = res.solidMat(`${prefix}-hand-iron`, '#1a1e24', '#6b7585');
  const accentMat = res.solidMat(`${prefix}-hand-accent`, accentHex, '#ffd699');
  const center = b2v(dialCenterBlender);

  const makeHand = (
    name: string,
    len: number,
    tail: number,
    width: number,
    depth: number,
    zOffset: number,
    mat: StandardMaterial,
  ) => {
    const pivot = new TransformNode(name, scene);
    pivot.parent = rigRoot;
    pivot.position.set(center.x, center.y, center.z - zOffset);
    const bar = MeshBuilder.CreateBox(
      `${name}-mesh`,
      { width, height: len + tail, depth },
      scene,
    );
    bar.parent = pivot;
    bar.position.y = (len - tail) * 0.5;
    bar.material = mat;
    bar.isPickable = false;
    return pivot;
  };

  // Stacked slightly proud along -Z so hands never Z-fight against the backlit dial
  const hourPivot = makeHand(`${prefix}-hour-hand`, radius * 0.52, radius * 0.14, radius * 0.095, 0.014, 0.004, ironMat);
  const minutePivot = makeHand(`${prefix}-minute-hand`, radius * 0.78, radius * 0.16, radius * 0.068, 0.014, 0.014, ironMat);
  const accentPivot = makeHand(`${prefix}-accent-hand`, radius * 0.70, radius * 0.18, radius * 0.044, 0.012, 0.024, accentMat);

  let baroAngle = 0.55;
  return {
    hourPivot,
    minutePivot,
    accentPivot,
    updateClock(time, env, mode) {
      // Derive continuous hours & minutes from game dayPhase (fallback to real-time progression in previews)
      const phase =
        env.dayPhase !== undefined
          ? ((env.dayPhase % 1) + 1) % 1
          : ((0.35 + time * 0.008) % 1 + 1) % 1;
      const totalHours = phase * 24;
      const hourFrac = (totalHours % 12) / 12;
      const minFrac = totalHours % 1;

      // Clockwise on a -Z facing dial in Babylon's left-handed frame is negative rotation.z
      hourPivot.rotation.z = -hourFrac * Math.PI * 2;
      minutePivot.rotation.z = -minFrac * Math.PI * 2;

      if (mode === 'barometer') {
        // Barometric pressure needle: fair weather right (+0.78 rad), storm drops sharply left (-1.25 rad)
        const target =
          (env.storm > 0 ? -1.18 * env.storm : 0.68) +
          Math.sin(time * (1.4 + env.storm * 3.8)) * (0.04 + env.storm * 0.14);
        baroAngle += (target - baroAngle) * 0.12;
        accentPivot.rotation.z = -baroAngle;
      } else {
        const secAngle = ((time * (Math.PI * 2)) / 12) % (Math.PI * 2);
        accentPivot.rotation.z = -secAngle;
      }
    },
  };
}

// ===========================================================================
// 6. WEATHER STATION — Spinning Anemometer, Wind Vane, Live Clock/Barometer & Sconces
// ===========================================================================
async function buildWeatherStationRig(
  b: Building,
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator,
  loadSub: SubPrototypeLoader,
): Promise<BuildingRigController> {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const [anemParts, vaneParts] = await Promise.all([
    loadSub('weather-anemometer'),
    loadSub('weather-vane'),
  ]);

  const anemometer = new TransformNode('weather-anemometer-pivot', scene);
  anemometer.parent = rigRoot;
  anemometer.position.copyFrom(b2v([0.56, 0.64, 4.28]));

  const vane = new TransformNode('weather-vane-pivot', scene);
  vane.parent = rigRoot;
  vane.position.copyFrom(b2v([0.56, 0.64, 4.04]));

  if (!rigRoot.isDisposed()) {
    attachSubInstances(anemParts, anemometer, b.id, shadow, 'weather-anem-inst');
    attachSubInstances(vaneParts, vane, b.id, shadow, 'weather-vane-inst');
  }

  // Live 3D illuminated tower clock + red-brass barometric pressure needle at (-0.60, -0.278, 1.12)
  const clockRig = createClockFaceHands(
    'weather-clock',
    [-0.60, -0.278, 1.12],
    0.34,
    rigRoot,
    scene,
    res,
    '#c83e2b',
  );

  // Twin warm front doorway sconce halos
  const sconceMat = res.emissiveMat('weather-sconce-halo', '#ffcb74', 0.44);
  const sconces: Mesh[] = [];
  for (const sx of [0.18, 1.06]) {
    const h = MeshBuilder.CreateSphere('weather-sconce', { diameter: 0.19, segments: 6 }, scene);
    h.parent = rigRoot;
    h.position.copyFrom(b2v([sx, -0.78, 1.10]));
    h.material = sconceMat;
    h.isPickable = false;
    sconces.push(h);
  }

  let spinPhase = 0;
  let lastTime: number | null = null;

  return {
    kind: 'weatherStation',
    update(time, env) {
      const dt = lastTime === null ? 0 : Math.max(0, Math.min(0.1, time - lastTime));
      lastTime = time;
      // Anemometer ALWAYS responds to wind, accelerating dramatically during storms!
      spinPhase += dt * (2.2 + env.storm * 6.4);
      anemometer.rotation.y = spinPhase;
      // Weathervane oscillates smoothly around prevailing coastal wind with storm gusts
      vane.rotation.y =
        Math.sin(time * 0.65) * 0.34 +
        Math.sin(time * 2.35) * (0.10 + env.storm * 0.42);
      // Synchronized real-time clock hands + live storm barometer needle
      clockRig.updateClock(time, env, 'barometer');
      const dusk = 0.25 + (1 - env.daylight) * 0.75 + env.storm * 0.25;
      sconceMat.alpha = Math.min(0.65, 0.16 + dusk * 0.36);
      for (let i = 0; i < sconces.length; i++) {
        sconces[i].scaling.setAll(0.86 + Math.sin(time * 6.5 + i * 2.1) * 0.12);
      }
    },
  };
}

// ===========================================================================
// 6B. EDITORIAL NEWS OFFICE — Live Clock Tower Hands + Chimney Smoke + Showcase Glow
// ===========================================================================
function buildNewsOfficeRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Live 3D illuminated Beaux-Arts street clock at (-0.36, -1.358, 2.91)
  const clockRig = createClockFaceHands(
    'news-clock',
    [-0.36, -1.358, 2.91],
    0.35,
    rigRoot,
    scene,
    res,
    '#d4a84e',
  );

  // Warm showcase & doorway dusk glow
  const glowMat = res.emissiveMat('news-showcase-halo', '#ffd485', 0.35);
  const showcaseHalo = MeshBuilder.CreateSphere('news-showcase-glow', { diameter: 0.34, segments: 6 }, scene);
  showcaseHalo.parent = rigRoot;
  showcaseHalo.position.copyFrom(b2v([0.98, -1.42, 0.74]));
  showcaseHalo.material = glowMat;
  showcaseHalo.isPickable = false;

  // Twin terracotta editorial roof chimney smoke plumes
  const smokeMat = res.emissiveMat('news-smoke-mat', '#cfd6dc', 0.38);
  const smokeProto = res.proto(
    MeshBuilder.CreateSphere('news-smoke-proto', { diameter: 0.18, segments: 5 }, scene),
    smokeMat,
  );
  const smoke = spawnParticles(
    smokeProto,
    [
      [0.62, 0.43, 3.98],
      [0.62, 0.69, 3.98],
    ],
    4,
    1.15,
    0.30,
    0.12,
    1.0,
    rigRoot,
    'news-smoke',
    0.22,
    0.10,
  );

  return {
    kind: 'newsOffice',
    update(time, env) {
      clockRig.updateClock(time, env, 'seconds');
      const dusk = Math.max(0, 1 - env.daylight);
      glowMat.alpha = env.operating ? 0.12 + dusk * 0.36 : 0.04;
      showcaseHalo.scaling.setAll(0.92 + Math.sin(time * 4.2) * 0.08);
      updateParticles(smoke, time, env.operating ? 0.85 : 0.15);
    },
  };
}

// ===========================================================================
// 6C. ISLAND AIRPORT — Spinning Radar, Fluttering Windsock, Beacon Beam & Runway Strobes
// ===========================================================================
async function buildAirportRig(
  b: Building,
  rigRoot: TransformNode,
  scene: Scene,
  shadow: ShadowGenerator,
  loadSub: SubPrototypeLoader,
): Promise<BuildingRigController> {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const [radarParts, sockParts] = await Promise.all([
    loadSub('airport-radar'),
    loadSub('airport-windsock'),
  ]);

  const radar = new TransformNode('airport-radar-pivot', scene);
  radar.parent = rigRoot;
  radar.position.copyFrom(b2v([1.68, 1.66, 4.54]));

  const windsock = new TransformNode('airport-windsock-pivot', scene);
  windsock.parent = rigRoot;
  windsock.position.copyFrom(b2v([2.54, 1.98, 4.58]));

  if (!rigRoot.isDisposed()) {
    attachSubInstances(radarParts, radar, b.id, shadow, 'airport-radar-inst');
    attachSubInstances(sockParts, windsock, b.id, shadow, 'airport-windsock-inst');
  }

  // Sweeping horizontal aerodrome beacon beam from control tower cab
  const beaconPivot = new TransformNode('airport-beacon-pivot', scene);
  beaconPivot.parent = rigRoot;
  beaconPivot.position.copyFrom(b2v([1.68, 1.66, 3.56]));
  const beam = MeshBuilder.CreateCylinder(
    'airport-beacon-beam',
    { diameterTop: 0.16, diameterBottom: 1.45, height: 3.4, tessellation: 14 },
    scene,
  );
  beam.parent = beaconPivot;
  beam.rotation.z = Math.PI * 0.54;
  beam.position.x = 1.75;
  beam.position.y = -0.22;
  beam.material = shaders.spotlightGold;
  beam.isPickable = false;

  // 8 sequential chasing runway edge strobe halos
  const strobeMat = res.emissiveMat('airport-strobe-mat', '#ffbe4f');
  const strobeProto = res.proto(
    MeshBuilder.CreateSphere('airport-strobe-proto', { diameter: 0.14, segments: 5 }, scene),
    strobeMat,
  );
  const strobeCoords: Vec3Tuple[] = [
    [-2.52, -2.35, 0.76],
    [-0.22, -2.35, 0.76],
    [-2.52, -0.85, 0.76],
    [-0.22, -0.85, 0.76],
    [-2.52, 0.65, 0.76],
    [-0.22, 0.65, 0.76],
    [-2.52, 2.25, 0.76],
    [-0.22, 2.25, 0.76],
  ];
  const strobes: InstancedMesh[] = strobeCoords.map((pos, i) => {
    const inst = strobeProto.createInstance(`airport-strobe-${i}`);
    inst.parent = rigRoot;
    inst.position.copyFrom(b2v(pos));
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    return inst;
  });

  let radarAngle = 0;
  let lastTime: number | null = null;

  return {
    kind: 'airport',
    update(time, env) {
      const dt = lastTime === null ? 0 : Math.max(0, Math.min(0.1, time - lastTime));
      lastTime = time;
      if (env.operating) radarAngle += dt * 1.65;
      radar.rotation.y = radarAngle;

      // Windsock responds continuously to coastal wind + storm gusts
      windsock.rotation.y =
        Math.sin(time * 0.85) * 0.28 +
        Math.sin(time * 3.6) * (0.08 + env.storm * 0.24);
      windsock.rotation.z = env.storm * 0.14 + Math.sin(time * 5.2) * (0.03 + env.storm * 0.06);

      const dusk = Math.max(0, 1 - env.daylight);
      beaconPivot.setEnabled(env.operating && (dusk > 0.15 || env.storm > 0.2));
      beaconPivot.rotation.y = time * 0.95;

      const boost = 0.55 + dusk * 0.75 + env.storm * 0.35;
      for (let i = 0; i < strobes.length; i++) {
        const pairIdx = Math.floor(i / 2);
        const pulse = 0.35 + 0.65 * Math.pow(Math.max(0, Math.sin(time * 4.4 - pairIdx * 1.15)), 2);
        strobes[i].scaling.setAll(env.operating ? pulse * boost : 0.22);
      }
    },
  };
}

// ===========================================================================
// 6D. WATER TOWER — Flowing Ammonite Overflow Jet, Shimmering Catch Basin & Sconce
// ===========================================================================
function buildWaterRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Shimmering GLSL catch basin water surface
  const basin = MeshBuilder.CreateDisc('water-basin-ripple', { radius: 0.19, tessellation: 16 }, scene);
  basin.parent = rigRoot;
  basin.rotation.x = Math.PI * 0.5;
  basin.position.copyFrom(b2v([0.76, 0.02, 0.382]));
  basin.material = shaders.surfRipple;
  basin.isPickable = false;

  // Animated falling water-jet droplets & splash spray pouring from Ammonite spout
  const dropMat = res.emissiveMat('water-drop-mat', '#a8f2fa', 0.82);
  const dropProto = res.proto(
    MeshBuilder.CreateSphere('water-drop-proto', { diameter: 0.044, segments: 5 }, scene),
    dropMat,
  );
  const drops: { mesh: InstancedMesh; phase: number }[] = [];
  for (let i = 0; i < 6; i++) {
    const inst = dropProto.createInstance(`water-drop-${i}`);
    inst.parent = rigRoot;
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    drops.push({ mesh: inst, phase: i / 6 });
  }

  // Front-right chamfer warm Victorian sconce halo
  const sconceMat = res.emissiveMat('water-sconce-halo', '#ffca72', 0.42);
  const sconce = MeshBuilder.CreateSphere('water-sconce', { diameter: 0.18, segments: 6 }, scene);
  sconce.parent = rigRoot;
  sconce.position.copyFrom(b2v([0.63, -0.63, 0.57]));
  sconce.material = sconceMat;
  sconce.isPickable = false;

  return {
    kind: 'water',
    update(time, env) {
      for (const d of drops) {
        const u = ((time * (env.operating ? 1.85 : 0.35) + d.phase) % 1 + 1) % 1;
        // Parabolic arc from Ammonite spout (0.71, 0.02, 0.58) into catch basin (0.81, 0.02, 0.36)
        const bx = 0.71 + u * 0.105;
        const bz = 0.58 - u * u * 0.22;
        const by = 0.02 + Math.sin(u * Math.PI * 2 + d.phase * 9) * 0.014;
        d.mesh.position.copyFrom(b2v([bx, by, bz]));
        d.mesh.scaling.setAll(env.operating ? 0.65 + Math.sin(u * Math.PI) * 0.55 : 0.2);
      }
      const dusk = Math.max(0, 1 - env.daylight);
      sconceMat.alpha = 0.12 + dusk * 0.42;
      sconce.scaling.setAll(0.88 + Math.sin(time * 6.8) * 0.12);
    },
  };
}

// ===========================================================================
// 6E. MINI-GOLF — Rotating Lighthouse Beacon Beam, Abyssal Tide-Pool Shimmer & Lantern
// ===========================================================================
function buildMiniGolfRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Rotating coastal lighthouse searchlight sweeping across the mini-golf course
  const beaconPivot = new TransformNode('minigolf-lighthouse-pivot', scene);
  beaconPivot.parent = rigRoot;
  beaconPivot.position.copyFrom(b2v([0.58, 0.86, 2.64]));
  const beam = MeshBuilder.CreateCylinder(
    'minigolf-lighthouse-beam',
    { diameterTop: 0.14, diameterBottom: 1.25, height: 2.75, tessellation: 14 },
    scene,
  );
  beam.parent = beaconPivot;
  beam.rotation.z = Math.PI * 0.56;
  beam.position.x = 1.42;
  beam.position.y = -0.24;
  beam.material = shaders.spotlightGold;
  beam.isPickable = false;

  const haloMat = res.emissiveMat('minigolf-beacon-halo', '#ffd478', 0.48);
  const beaconHalo = MeshBuilder.CreateSphere('minigolf-beacon-glow', { diameter: 0.44, segments: 7 }, scene);
  beaconHalo.parent = rigRoot;
  beaconHalo.position.copyFrom(b2v([0.58, 0.86, 2.64]));
  beaconHalo.material = haloMat;
  beaconHalo.isPickable = false;

  // Shimmering GLSL tide-pool water over front-right basin
  const pool = MeshBuilder.CreateGround('minigolf-tidepool', { width: 1.56, height: 1.76 }, scene);
  pool.parent = rigRoot;
  pool.position.copyFrom(b2v([0.87, -0.68, 0.285]));
  pool.material = shaders.surfRipple;
  pool.isPickable = false;

  return {
    kind: 'miniGolf',
    update(time, env) {
      beaconPivot.setEnabled(env.operating);
      beaconPivot.rotation.y = time * 0.88;
      const dusk = Math.max(0, 1 - env.daylight);
      haloMat.alpha = env.operating ? 0.20 + dusk * 0.44 : 0.06;
      beaconHalo.scaling.setAll(0.92 + Math.sin(time * 3.8) * 0.10);
    },
  };
}

// ===========================================================================
// 6F. LOOKOUT — Celestial Astrolabe Golden Aura + Swaying Pavilion Lanterns
// ===========================================================================
function buildLookoutRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const aura = MeshBuilder.CreatePlane('lookout-astrolabe-aura', { width: 0.62, height: 0.62, sideOrientation: Mesh.DOUBLESIDE }, scene);
  aura.parent = rigRoot;
  aura.position.copyFrom(b2v([-0.10, 0.88, 3.24]));
  aura.material = shaders.auraGold;
  aura.isPickable = false;

  const lanternMat = res.emissiveMat('lookout-lantern-halo', '#ffcf76', 0.40);
  const lanterns: Mesh[] = [];
  for (const lx of [-0.88, 0.68]) {
    const h = MeshBuilder.CreateSphere('lookout-lantern', { diameter: 0.20, segments: 6 }, scene);
    h.parent = rigRoot;
    h.position.copyFrom(b2v([lx, 0.40, 1.66]));
    h.material = lanternMat;
    h.isPickable = false;
    lanterns.push(h);
  }

  return {
    kind: 'lookout',
    update(time, env) {
      aura.rotation.y = time * 0.55;
      const dusk = Math.max(0, 1 - env.daylight);
      lanternMat.alpha = env.operating ? 0.14 + dusk * 0.44 : 0.04;
      for (let i = 0; i < lanterns.length; i++) {
        lanterns[i].scaling.setAll(0.90 + Math.sin(time * 5.2 + i * 1.9) * 0.10);
      }
    },
  };
}

// ===========================================================================
// 6G. CHAPEL — Golden Astrolabe Spire Aura + Nighttime Violet Ritual Incense Motes
// ===========================================================================
function buildChapelRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const spireAura = MeshBuilder.CreatePlane('chapel-spire-aura', { width: 0.72, height: 0.72, sideOrientation: Mesh.DOUBLESIDE }, scene);
  spireAura.parent = rigRoot;
  spireAura.position.copyFrom(b2v([0.0, 0.05, 4.02]));
  spireAura.material = shaders.auraGold;
  spireAura.isPickable = false;

  const incenseMat = res.emissiveMat('chapel-incense-mat', '#c99eff');
  const incenseProto = res.proto(
    MeshBuilder.CreateSphere('chapel-incense-proto', { diameter: 0.048, segments: 4 }, scene),
    incenseMat,
  );
  const motes = spawnParticles(
    incenseProto,
    [
      [0.0, -1.15, 0.95],
      [1.06, -0.34, 2.75],
    ],
    4,
    1.35,
    0.20,
    0.24,
    1.0,
    rigRoot,
    'chapel-mote',
  );

  return {
    kind: 'chapel',
    update(time, env) {
      spireAura.rotation.y = time * 0.42;
      const dusk = Math.max(0, 1 - env.daylight);
      updateParticles(motes, time, env.operating ? 0.25 + dusk * 0.85 : 0.0);
    },
  };
}

// ===========================================================================
// 6H. CAFE — Flickering Bistro Candle Lanterns + Kitchen Chimney Steam
// ===========================================================================
function buildCafeRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const candleMat = res.emissiveMat('cafe-candle-halo', '#ffd078', 0.44);
  const candleProto = res.proto(
    MeshBuilder.CreateSphere('cafe-candle-proto', { diameter: 0.14, segments: 5 }, scene),
    candleMat,
  );
  const candlePts: Vec3Tuple[] = [
    [-0.08, -1.24, 0.96],
    [0.72, -1.24, 0.96],
    [0.58, -0.58, 0.96],
    [1.36, -0.92, 0.96],
    [-0.54, -0.54, 1.40],
    [0.54, -0.54, 1.40],
  ];
  const candles = candlePts.map((pt, i) => {
    const inst = candleProto.createInstance(`cafe-candle-${i}`);
    inst.parent = rigRoot;
    inst.position.copyFrom(b2v(pt));
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    return inst;
  });

  const steamMat = res.emissiveMat('cafe-steam-mat', '#e8ecee', 0.36);
  const steamProto = res.proto(
    MeshBuilder.CreateSphere('cafe-steam-proto', { diameter: 0.18, segments: 5 }, scene),
    steamMat,
  );
  const steam = spawnParticles(steamProto, [[-0.55, 0.96, 3.06]], 4, 1.15, 0.30, 0.12, 1.0, rigRoot, 'cafe-steam', 0.20, 0.08);

  return {
    kind: 'cafe',
    update(time, env) {
      const dusk = Math.max(0, 1 - env.daylight);
      candleMat.alpha = env.operating ? 0.16 + dusk * 0.44 : 0.04;
      for (let i = 0; i < candles.length; i++) {
        candles[i].scaling.setAll(0.86 + Math.sin(time * 7.8 + i * 1.7) * 0.16);
      }
      updateParticles(steam, time, env.operating ? 0.78 : 0.0);
    },
  };
}

// ===========================================================================
// 6I. HOUSE & BUNGALOW — Manor Chimney Smoke, Veranda Lanterns & Evening Fireflies
// ===========================================================================
function buildResidenceRig(
  kind: 'house' | 'bungalow',
  rigRoot: TransformNode,
  scene: Scene,
): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const lanternMat = res.emissiveMat(`${kind}-lantern-halo`, '#ffd076', 0.42);
  const lanternProto = res.proto(
    MeshBuilder.CreateSphere(`${kind}-lantern-proto`, { diameter: 0.17, segments: 5 }, scene),
    lanternMat,
  );
  const pts: Vec3Tuple[] =
    kind === 'house'
      ? [
          [-0.74, -1.50, 1.06],
          [0.74, -1.50, 1.06],
          [-0.48, -0.78, 1.24],
          [0.48, -0.78, 1.24],
        ]
      : [
          [-0.88, -0.64, 0.68],
          [0.23, -1.14, 0.80],
          [-0.68, -0.02, 1.24],
          [0.84, -0.02, 1.24],
        ];
  const lanterns = pts.map((pt, i) => {
    const inst = lanternProto.createInstance(`${kind}-lantern-${i}`);
    inst.parent = rigRoot;
    inst.position.copyFrom(b2v(pt));
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    return inst;
  });

  const flyMat = res.emissiveMat(`${kind}-mote-mat`, kind === 'house' ? '#dce2e6' : '#ffe88a', kind === 'house' ? 0.36 : 0.90);
  const flyProto = res.proto(
    MeshBuilder.CreateSphere(`${kind}-mote-proto`, { diameter: kind === 'house' ? 0.17 : 0.045, segments: 4 }, scene),
    flyMat,
  );
  const particles =
    kind === 'house'
      ? spawnParticles(flyProto, [[0.82, 0.52, 3.68]], 4, 1.15, 0.26, 0.12, 1.0, rigRoot, 'house-smoke', 0.22, 0.10)
      : spawnParticles(flyProto, [[-0.4, -0.9, 0.75], [0.6, -1.0, 0.8]], 3, 0.85, 0.22, 0.38, 1.0, rigRoot, 'bungalow-firefly');

  return {
    kind,
    update(time, env) {
      const dusk = Math.max(0, 1 - env.daylight);
      lanternMat.alpha = env.operating ? 0.12 + dusk * 0.44 : 0.04;
      for (let i = 0; i < lanterns.length; i++) {
        lanterns[i].scaling.setAll(0.88 + Math.sin(time * 6.4 + i * 2.0) * 0.12);
      }
      const pStrength = kind === 'house' ? (env.operating ? 0.72 : 0.0) : dusk * 0.95;
      updateParticles(particles, time, pStrength);
    },
  };
}

// ===========================================================================
// 6J. MUSEUM — Pulsing Golden Portico Astrolabe Relic Aura + Dust Motes + Dome Glow
// ===========================================================================
function buildMuseumRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const relicAura = MeshBuilder.CreatePlane('museum-relic-aura', { width: 0.48, height: 0.48, sideOrientation: Mesh.DOUBLESIDE }, scene);
  relicAura.parent = rigRoot;
  relicAura.position.copyFrom(b2v([0.0, -1.04, 1.12]));
  relicAura.material = shaders.auraGold;
  relicAura.isPickable = false;

  const moteMat = res.emissiveMat('museum-mote-mat', '#ffe296');
  const moteProto = res.proto(
    MeshBuilder.CreateSphere('museum-mote-proto', { diameter: 0.036, segments: 4 }, scene),
    moteMat,
  );
  const motes = spawnParticles(moteProto, [[0.0, -1.04, 1.02]], 5, 0.52, 0.20, 0.20, 1.0, rigRoot, 'museum-mote');

  return {
    kind: 'museum',
    update(time, env) {
      relicAura.rotation.y = time * 0.65;
      relicAura.scaling.setAll(env.operating ? 0.90 + Math.sin(time * 2.6) * 0.12 : 0.35);
      updateParticles(motes, time, env.operating ? 0.85 : 0.15);
    },
  };
}

// ===========================================================================
// 6K. GARDEN — Daytime Golden Mediterranean Butterflies & Nighttime Fireflies
// ===========================================================================
function buildGardenRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const bflyMat = res.emissiveMat('garden-butterfly-mat', '#ffe074');
  const bflyProto = res.proto(
    MeshBuilder.CreateSphere('garden-butterfly-proto', { diameter: 0.052, segments: 4 }, scene),
    bflyMat,
  );
  const critters: { mesh: InstancedMesh; phase: number; radius: number; height: number }[] = [];
  for (let i = 0; i < 6; i++) {
    const inst = bflyProto.createInstance(`garden-critter-${i}`);
    inst.parent = rigRoot;
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    critters.push({
      mesh: inst,
      phase: (i / 6) * Math.PI * 2,
      radius: 0.32 + (i % 3) * 0.16,
      height: 0.52 + (i % 2) * 0.28,
    });
  }

  return {
    kind: 'garden',
    update(time, env) {
      const isNight = env.daylight < 0.45;
      bflyMat.emissiveColor = Color3.FromHexString(isNight ? '#a8ff82' : '#ffe074');
      for (let i = 0; i < critters.length; i++) {
        const c = critters[i];
        const a = time * (isNight ? 0.65 : 1.15) + c.phase;
        const bob = Math.sin(time * (isNight ? 2.4 : 6.2) + c.phase * 2) * 0.14;
        c.mesh.position.copyFrom(
          b2v([Math.cos(a) * c.radius, 0.12 + Math.sin(a * 1.3) * c.radius, c.height + bob]),
        );
        const wingBeat = isNight
          ? 0.72 + Math.sin(time * 3.8 + i) * 0.35
          : 0.85 + Math.abs(Math.sin(time * 16 + i)) * 0.35;
        c.mesh.scaling.set(wingBeat, 0.65, wingBeat);
      }
    },
  };
}

// ===========================================================================
// 6L. PIER & BEACH — GLSL Coastal Surf Ripples + Warm Harbor / Cabana Lanterns
// ===========================================================================
function buildCoastalVenueRig(
  kind: 'pier' | 'beach',
  rigRoot: TransformNode,
  scene: Scene,
): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const water = MeshBuilder.CreateGround(
    `${kind}-surf-ripple`,
    kind === 'pier' ? { width: 1.24, height: 1.24 } : { width: 3.1, height: 1.25 },
    scene,
  );
  water.parent = rigRoot;
  water.position.copyFrom(b2v(kind === 'pier' ? [0.26, -1.26, 0.12] : [0.0, -1.42, 0.14]));
  water.material = shaders.surfRipple;
  water.isPickable = false;

  const lanternMat = res.emissiveMat(`${kind}-lantern-halo`, '#ffd078', 0.42);
  const lanternPts: Vec3Tuple[] =
    kind === 'pier'
      ? [
          [-0.78, -1.52, 1.12],
          [1.24, -1.52, 1.12],
        ]
      : [
          [-0.72, -0.34, 1.14],
          [0.76, -0.34, 1.14],
        ];
  const lanterns = lanternPts.map((pt, i) => {
    const h = MeshBuilder.CreateSphere(`${kind}-lantern-${i}`, { diameter: 0.20, segments: 6 }, scene);
    h.parent = rigRoot;
    h.position.copyFrom(b2v(pt));
    h.material = lanternMat;
    h.isPickable = false;
    return h;
  });

  return {
    kind,
    update(time, env) {
      const dusk = Math.max(0, 1 - env.daylight);
      lanternMat.alpha = env.operating ? 0.14 + dusk * 0.44 : 0.05;
      for (let i = 0; i < lanterns.length; i++) {
        lanterns[i].scaling.setAll(0.88 + Math.sin(time * 6.2 + i * 2.2) * 0.12);
      }
    },
  };
}

// ===========================================================================
// 6M. RING TOSS — Chasing Carnival Marquee Fairy Bulbs
// ===========================================================================
function buildRingTossRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const bulbMat = res.emissiveMat('ringtoss-bulb-mat', '#ffe294');
  const bulbProto = res.proto(
    MeshBuilder.CreateSphere('ringtoss-bulb-proto', { diameter: 0.068, segments: 5 }, scene),
    bulbMat,
  );
  const bulbs: InstancedMesh[] = [];
  for (let i = 0; i < 8; i++) {
    const inst = bulbProto.createInstance(`ringtoss-bulb-${i}`);
    inst.parent = rigRoot;
    inst.position.copyFrom(b2v([-0.92 + (i / 7) * 1.84, -0.92, 1.98]));
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    bulbs.push(inst);
  }

  return {
    kind: 'ringToss',
    update(time, env) {
      const dusk = 0.65 + (1 - env.daylight) * 0.55;
      for (let i = 0; i < bulbs.length; i++) {
        const wave = 0.5 + 0.5 * Math.sin(time * 5.8 - i * 0.9);
        bulbs[i].scaling.setAll(env.operating ? wave * dusk : 0.25);
      }
    },
  };
}

// ===========================================================================
// 6N. SEAWALL — Storm-Reactive Crashing Sea-Spray Plumes + Hooded Storm Lantern
// ===========================================================================
function buildSeawallRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const sprayMat = res.emissiveMat('seawall-spray-mat', '#d6f4fa', 0.62);
  const sprayProto = res.proto(
    MeshBuilder.CreateSphere('seawall-spray-proto', { diameter: 0.14, segments: 5 }, scene),
    sprayMat,
  );
  const sprays = spawnParticles(
    sprayProto,
    [
      [-0.45, -0.78, 0.36],
      [0.45, -0.78, 0.36],
    ],
    4,
    0.85,
    0.72,
    0.16,
    1.0,
    rigRoot,
    'seawall-spray',
    0.0,
    0.22,
  );

  const lanternMat = res.emissiveMat('seawall-lantern-halo', '#ffbe58', 0.48);
  const lantern = MeshBuilder.CreateSphere('seawall-lantern', { diameter: 0.20, segments: 6 }, scene);
  lantern.parent = rigRoot;
  lantern.position.copyFrom(b2v([0.70, 0.56, 1.56]));
  lantern.material = lanternMat;
  lantern.isPickable = false;

  return {
    kind: 'seawall',
    update(time, env) {
      updateParticles(sprays, time, 0.22 + env.storm * 0.95);
      const dusk = Math.max(0, 1 - env.daylight);
      lanternMat.alpha = 0.16 + dusk * 0.44 + env.storm * 0.25;
      lantern.scaling.setAll(0.90 + Math.sin(time * 7.2) * 0.12);
    },
  };
}

// ===========================================================================
// 6O. STREET LAMP — Volumetric Dusk Halo + Fluttering Night Moths
// ===========================================================================
function buildLampRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const haloMat = res.emissiveMat('lamp-head-halo', '#ffd478', 0.46);
  const halo = MeshBuilder.CreateSphere('lamp-head-glow', { diameter: 0.48, segments: 7 }, scene);
  halo.parent = rigRoot;
  halo.position.copyFrom(b2v([0.0, 0.0, 2.38]));
  halo.material = haloMat;
  halo.isPickable = false;

  const mothMat = res.emissiveMat('lamp-moth-mat', '#fff1cc');
  const mothProto = res.proto(
    MeshBuilder.CreateSphere('lamp-moth-proto', { diameter: 0.032, segments: 4 }, scene),
    mothMat,
  );
  const moths: InstancedMesh[] = [];
  for (let i = 0; i < 3; i++) {
    const inst = mothProto.createInstance(`lamp-moth-${i}`);
    inst.parent = rigRoot;
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    moths.push(inst);
  }

  return {
    kind: 'lamp',
    update(time, env) {
      const dusk = Math.max(0, 1 - env.daylight);
      const lit = env.operating && dusk > 0.15;
      halo.isVisible = lit;
      haloMat.alpha = 0.12 + dusk * 0.42;
      halo.scaling.setAll(0.94 + Math.sin(time * 4.8) * 0.07);
      for (let i = 0; i < moths.length; i++) {
        moths[i].isVisible = lit;
        if (!lit) continue;
        const a = time * (2.6 + i * 0.5) + i * 2.1;
        moths[i].position.copyFrom(
          b2v([Math.cos(a) * 0.30, Math.sin(a * 1.4) * 0.28, 2.36 + Math.sin(time * 5 + i) * 0.12]),
        );
      }
    },
  };
}

// ===========================================================================
// 6P. COMPACT RESORT VENUES & SERVICES — Lemonade, Gift, Warehouse, Staff, Toilet
// ===========================================================================
function buildServiceWarmthRig(
  kind: 'lemonade' | 'gift' | 'warehouse' | 'staff' | 'toilet',
  rigRoot: TransformNode,
  scene: Scene,
): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const haloMat = res.emissiveMat(`${kind}-halo-mat`, '#ffd078', 0.42);
  const pts: Vec3Tuple[] =
    kind === 'lemonade'
      ? [[0.0, -0.58, 1.38]]
      : kind === 'gift'
        ? [
            [-0.44, -0.66, 0.84],
            [0.44, -0.66, 0.84],
          ]
        : kind === 'warehouse'
          ? [[0.0, -0.22, 1.13]]
          : kind === 'staff'
            ? [
                [-0.52, -0.78, 1.12],
                [0.52, -0.78, 1.12],
              ]
            : [[0.0, -0.64, 0.80]];
  const halos = pts.map((pt, i) => {
    const h = MeshBuilder.CreateSphere(`${kind}-halo-${i}`, { diameter: kind === 'gift' ? 0.26 : 0.20, segments: 6 }, scene);
    h.parent = rigRoot;
    h.position.copyFrom(b2v(pt));
    h.material = haloMat;
    h.isPickable = false;
    return h;
  });

  let smoke: FloatingParticle[] = [];
  if (kind === 'staff') {
    const smokeMat = res.emissiveMat('staff-smoke-mat', '#dce4e8', 0.36);
    const smokeProto = res.proto(
      MeshBuilder.CreateSphere('staff-smoke-proto', { diameter: 0.16, segments: 5 }, scene),
      smokeMat,
    );
    smoke = spawnParticles(smokeProto, [[0.58, 0.48, 2.86]], 4, 1.05, 0.28, 0.12, 1.0, rigRoot, 'staff-smoke', 0.20, 0.08);
  }

  return {
    kind,
    update(time, env) {
      const dusk = Math.max(0, 1 - env.daylight);
      haloMat.alpha = env.operating ? 0.14 + dusk * 0.44 : 0.04;
      for (let i = 0; i < halos.length; i++) {
        halos[i].scaling.setAll(0.88 + Math.sin(time * 6.0 + i * 1.8) * 0.12);
      }
      if (smoke.length) updateParticles(smoke, time, env.operating ? 0.72 : 0.0);
    },
  };
}

// ===========================================================================
// 7. GENERATOR — High-Voltage GLSL Plasma Arcs + Twin Smokestack Steam Plumes
// ===========================================================================
function buildGeneratorRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // 3 crackling electric plasma arcs spanning dynamo crown -> 3 porcelain insulator brass tips
  const crown: Vec3Tuple = [0.64, -1.06, 1.30];
  const arcs: TransformNode[] = [];
  for (const [idx, tip] of (
    [
      [0, [0.98, -1.18, 1.03]],
      [1, [1.14, -1.06, 1.03]],
      [2, [1.00, -0.90, 1.03]],
    ] as const
  )) {
    arcs.push(
      createPlasmaSpan(`gen-plasma-${idx}`, crown, tip, 0.22, shaders.plasmaArc, rigRoot, scene),
    );
  }

  // Twin riveted smokestack exhaust steam/smoke plumes
  const smokeMat = res.emissiveMat('gen-smoke-mat', '#cfd8de', 0.42);
  const smokeProto = res.proto(
    MeshBuilder.CreateSphere('gen-smoke-proto', { diameter: 0.26, segments: 5 }, scene),
    smokeMat,
  );
  const plumes = spawnParticles(
    smokeProto,
    [
      [0.58, 1.16, 4.46],
      [1.08, 0.76, 4.22],
    ],
    5,
    1.55,
    0.34,
    0.16,
    1.0,
    rigRoot,
    'gen-smoke',
    0.32,
    0.12,
  );

  return {
    kind: 'generator',
    update(time, env) {
      for (const a of arcs) a.setEnabled(env.operating);
      updateParticles(plumes, time, env.operating ? 0.92 : 0.0);
    },
  };
}

// ===========================================================================
// 8. PRESS CENTER — Expanding Wireless Radio Wave Pulses + Morse Beacon Flare
// ===========================================================================
function buildPressCenterRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const summit: Vec3Tuple = [-0.64, 0.0, 3.99];
  const waveDisc = MeshBuilder.CreateGround('press-radio-waves', { width: 3.1, height: 3.1 }, scene);
  waveDisc.parent = rigRoot;
  waveDisc.position.copyFrom(b2v(summit));
  waveDisc.material = shaders.radioWave;
  waveDisc.isPickable = false;

  const beaconMat = res.emissiveMat('press-beacon-mat', '#ffca66', 0.85);
  const beacon = MeshBuilder.CreateSphere('press-beacon-flare', { diameter: 0.26, segments: 8 }, scene);
  beacon.parent = rigRoot;
  beacon.position.copyFrom(b2v(summit));
  beacon.material = beaconMat;
  beacon.isPickable = false;

  return {
    kind: 'pressCenter',
    update(time, env) {
      waveDisc.setEnabled(env.operating);
      if (!env.operating) {
        beacon.scaling.setAll(0.2);
        return;
      }
      // Rhythmic Morse-like double-flash radio dispatch beacon
      const cyc = (time * 0.95) % 2.4;
      const flash = (cyc < 0.22 || (cyc > 0.36 && cyc < 0.72)) ? 1.0 : 0.35;
      const dusk = 0.85 + (1 - env.daylight) * 0.45;
      beacon.scaling.setAll((0.7 + flash * 0.65) * dusk);
      beaconMat.alpha = 0.45 + flash * 0.5;
    },
  };
}

// ===========================================================================
// 9. OPEN-AIR STAGE — Twin Swaying Volumetric Theatrical Spotlight Cones
// ===========================================================================
function buildStageRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);

  const spots: TransformNode[] = [];
  for (const sgn of [-1, 1]) {
    const pivot = new TransformNode(`stage-spot-pivot-${sgn > 0 ? 'r' : 'l'}`, scene);
    pivot.parent = rigRoot;
    pivot.position.copyFrom(b2v([sgn * 0.86, 0.36, 2.74]));

    const cone = MeshBuilder.CreateCylinder(
      `stage-spot-cone-${sgn > 0 ? 'r' : 'l'}`,
      {
        diameterTop: 0.14,
        diameterBottom: 1.38,
        height: 2.25,
        tessellation: 18,
        hasRings: false,
      },
      scene,
    );
    cone.parent = pivot;
    cone.position.y = -1.125;
    cone.material = shaders.spotlightGold;
    cone.isPickable = false;
    spots.push(pivot);
  }

  return {
    kind: 'stage',
    update(time, env) {
      const show = env.operating;
      for (let i = 0; i < spots.length; i++) {
        spots[i].setEnabled(show);
        if (!show) continue;
        const sgn = i === 0 ? -1 : 1;
        spots[i].rotation.z = sgn * 0.28 + Math.sin(time * 0.72 + i * 2.1) * 0.18;
        spots[i].rotation.x = -0.18 + Math.cos(time * 0.58 + i * 1.4) * 0.14;
      }
    },
  };
}

// ===========================================================================
// 10. CASINO — Chasing Art Deco Golden Marquee Bulbs
// ===========================================================================
function buildCasinoRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const bulbMat = res.emissiveMat('casino-marquee-bulb', '#ffdf88');
  const bulbProto = res.proto(
    MeshBuilder.CreateSphere('casino-bulb-proto', { diameter: 0.068, segments: 5 }, scene),
    bulbMat,
  );

  const bulbs: InstancedMesh[] = [];
  for (let row = 0; row < 2; row++) {
    const bz = row === 0 ? 1.88 : 2.16;
    for (let i = 0; i < 7; i++) {
      const bx = -0.72 + (i / 6) * 1.44;
      const inst = bulbProto.createInstance(`casino-bulb-${row}-${i}`);
      inst.parent = rigRoot;
      inst.position.copyFrom(b2v([bx, -2.10, bz]));
      inst.isPickable = false;
      inst.isVisible = true;
      inst.setEnabled(true);
      bulbs.push(inst);
    }
  }

  return {
    kind: 'casino',
    update(time, env) {
      const dusk = 0.65 + (1 - env.daylight) * 0.65;
      for (let i = 0; i < bulbs.length; i++) {
        const wave = 0.50 + 0.50 * Math.sin(time * 6.0 - i * 0.85);
        bulbs[i].scaling.setAll(env.operating ? wave * dusk : 0.25);
      }
    },
  };
}

// ===========================================================================
// 11. ASSEMBLY HALL — Obsidian Triple-Spiral Floor Vortex, 4 Braziers, 4 Torches & Candelabrum
// ===========================================================================
function buildHallRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  // Swirling violet-arcane ritual energy inside sunken octagonal obsidian floor pit
  const floorVortex = MeshBuilder.CreateGround('hall-floor-vortex', { width: 2.64, height: 2.64 }, scene);
  floorVortex.parent = rigRoot;
  floorVortex.position.copyFrom(b2v([0.0, -0.10, 0.272]));
  floorVortex.material = shaders.auraHallVortex;
  floorVortex.isPickable = false;

  const flames: TransformNode[] = [];
  // 4 corner bronze braziers
  for (const [bx, by] of [
    [-2.06, -2.06],
    [2.06, -2.06],
    [-2.06, 2.06],
    [2.06, 2.06],
  ] as const) {
    flames.push(createFlameCluster('hall-brazier', [bx, by, 0.84], 0.44, 0.56, 2, shaders.fireInferno, rigRoot, scene));
  }
  // 4 wrought-iron wall torches
  for (const [tx, ty] of [
    [-1.28, 2.20],
    [1.28, 2.20],
    [-2.20, -1.75],
    [-2.20, 0.0],
  ] as const) {
    flames.push(createFlameCluster('hall-torch', [tx, ty, 1.78], 0.22, 0.34, 2, shaders.fireInferno, rigRoot, scene));
  }
  // 3-branch altar candelabrum candles
  for (const [cx, cy, cz] of [
    [0.50, 1.66, 1.44],
    [0.66, 1.66, 1.48],
    [0.82, 1.66, 1.44],
  ] as const) {
    flames.push(createFlameCluster('hall-candle', [cx, cy, cz], 0.08, 0.14, 2, shaders.fireInferno, rigRoot, scene));
  }

  const emberMat = res.emissiveMat('hall-ember-mat', '#e09cff');
  const emberProto = res.proto(
    MeshBuilder.CreateSphere('hall-ember-proto', { diameter: 0.045, segments: 4 }, scene),
    emberMat,
  );
  const motes = spawnParticles(
    emberProto,
    [
      [0.0, -0.10, 0.32],
      [-2.06, 2.06, 1.05],
      [2.06, 2.06, 1.05],
    ],
    4,
    1.65,
    0.22,
    0.45,
    1.0,
    rigRoot,
    'hall-mote',
  );

  return {
    kind: 'hall',
    update(time, env) {
      const power = env.operating ? 1.0 : 0.38;
      floorVortex.rotation.y = time * 0.24;
      floorVortex.scaling.setAll(0.95 + Math.sin(time * 1.9) * 0.05);
      for (let i = 0; i < flames.length; i++) {
        flames[i].scaling.set(1, (0.90 + Math.sin(time * 7.2 + i * 1.3) * 0.12) * power, 1);
      }
      updateParticles(motes, time, power);
    },
  };
}

// ===========================================================================
// 12. OCCULT ARCHIVE (LIBRARY) — Wall Torches, Emerald Banker's Lamp Cone & Armillary Motes
// ===========================================================================
function buildLibraryRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const torches = [
    createFlameCluster('lib-torch-0', [-1.38, -1.14, 1.56], 0.22, 0.32, 2, shaders.fireInferno, rigRoot, scene),
    createFlameCluster('lib-torch-1', [1.14, 1.38, 1.56], 0.22, 0.32, 2, shaders.fireInferno, rigRoot, scene),
  ];

  // Volumetric emerald cone pooling down from the banker's desk lamp onto open grimoires
  const lampCone = MeshBuilder.CreateCylinder(
    'lib-banker-cone',
    { diameterTop: 0.12, diameterBottom: 0.72, height: 0.56, tessellation: 14 },
    scene,
  );
  lampCone.parent = rigRoot;
  lampCone.position.copyFrom(b2v([0.28, -0.09, 1.04]));
  lampCone.material = shaders.lampConeEmerald;
  lampCone.isPickable = false;

  const dustMat = res.emissiveMat('lib-dust-mat', '#f5dca0');
  const dustProto = res.proto(
    MeshBuilder.CreateSphere('lib-dust-proto', { diameter: 0.036, segments: 4 }, scene),
    dustMat,
  );
  const dust = spawnParticles(
    dustProto,
    [[-0.28, -0.16, 1.18]],
    8,
    0.72,
    0.16,
    0.28,
    1.0,
    rigRoot,
    'lib-dust',
  );

  return {
    kind: 'library',
    update(time, env) {
      const power = env.operating ? 1.0 : 0.4;
      for (let i = 0; i < torches.length; i++) {
        torches[i].scaling.set(1, (0.92 + Math.sin(time * 7.8 + i * 2.1) * 0.10) * power, 1);
      }
      lampCone.setEnabled(env.operating);
      updateParticles(dust, time, power);
    },
  };
}

// ===========================================================================
// 13. LIVING QUARTERS — 3 Alcove Votive Candle Flames + 3 Flickering Wall Lanterns
// ===========================================================================
function buildQuartersRig(rigRoot: TransformNode, scene: Scene): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const candles: TransformNode[] = [];
  for (const [cx, cy, cz] of [
    [-0.22, 1.50, 1.53],
    [0.04, 1.50, 1.57],
    [0.20, 1.50, 1.50],
  ] as const) {
    candles.push(createFlameCluster('quarters-candle', [cx, cy, cz], 0.085, 0.15, 2, shaders.fireInferno, rigRoot, scene));
  }

  const haloMat = res.emissiveMat('quarters-lantern-halo', '#ffcb74', 0.42);
  const halos: Mesh[] = [];
  for (const [lx, ly, lz] of [
    [-1.42, -1.15, 1.43],
    [-1.42, 1.11, 1.43],
    [1.14, 1.42, 1.43],
  ] as const) {
    const h = MeshBuilder.CreateSphere('quarters-halo', { diameter: 0.22, segments: 6 }, scene);
    h.parent = rigRoot;
    h.position.copyFrom(b2v([lx, ly, lz]));
    h.material = haloMat;
    h.isPickable = false;
    halos.push(h);
  }

  return {
    kind: 'quarters',
    update(time, env) {
      const power = env.operating ? 1.0 : 0.35;
      for (let i = 0; i < candles.length; i++) {
        candles[i].scaling.set(1, (0.90 + Math.sin(time * 8.6 + i * 1.8) * 0.12) * power, 1);
      }
      for (let i = 0; i < halos.length; i++) {
        halos[i].scaling.setAll((0.92 + Math.sin(time * 5.2 + i * 2.3) * 0.12) * power);
      }
    },
  };
}

// ===========================================================================
// 14 & 15. ENTRANCE & SEALED ENTRANCE — Flickering Sconces / Bulkhead Lamp Glow
// ===========================================================================
function buildEntranceRig(
  kind: 'entrance' | 'sealedEntrance',
  rigRoot: TransformNode,
  scene: Scene,
): BuildingRigController {
  const shaders = getBuildingShaderBank(scene);
  const res = new LiveRigResources(scene);
  res.bindDispose(rigRoot);

  const items: TransformNode[] = [];
  if (kind === 'entrance') {
    for (const sx of [-0.55, 0.55]) {
      items.push(
        createFlameCluster('entrance-sconce', [sx, -0.70, 0.67], 0.14, 0.22, 2, shaders.fireInferno, rigRoot, scene),
      );
    }
  } else {
    const lampMat = res.emissiveMat('sealed-bulkhead-halo', '#ffbe66', 0.45);
    const halo = MeshBuilder.CreateSphere('sealed-lamp-halo', { diameter: 0.24, segments: 6 }, scene);
    halo.parent = rigRoot;
    halo.position.copyFrom(b2v([0.60, -0.56, 0.92]));
    halo.material = lampMat;
    halo.isPickable = false;
    items.push(halo);
  }

  return {
    kind,
    update(time, env) {
      const power = env.operating ? 1.0 : 0.35;
      for (let i = 0; i < items.length; i++) {
        items[i].scaling.setAll((0.90 + Math.sin(time * 7.4 + i * 2.1) * 0.12) * power);
      }
    },
  };
}

// ===========================================================================
// Public Entry Points: Attach & Per-Frame Update
// ===========================================================================
export async function attachBuildingRig(
  b: Building,
  visual: TransformNode,
  offsetX: number,
  offsetY: number,
  offsetZ: number,
  scene: Scene,
  shadow: ShadowGenerator,
  loadSub: SubPrototypeLoader,
): Promise<TransformNode | null> {
  if (!hasLiveBuildingRig(b) || visual.isDisposed() || scene.isDisposed) return null;

  const rigTag = b.kind === 'statue' ? `deity-${b.god ?? 'cthulhu'}` : b.kind;
  const rigRoot = new TransformNode(`bldg-rig-${rigTag}`, scene);
  rigRoot.parent = visual;
  rigRoot.position.set(offsetX, offsetY, offsetZ);

  let controller: BuildingRigController | null = null;
  if (b.kind === 'statue') {
    const god = b.god ?? 'cthulhu';
    if (god === 'moloch') controller = buildMolochRig(rigRoot, scene);
    else if (god === 'dagon') controller = buildDagonRig(rigRoot, scene);
    else controller = buildCthulhuRig(rigRoot, scene);
  } else if (b.kind === 'carousel') {
    controller = await buildCarouselRig(b, rigRoot, scene, shadow, loadSub);
  } else if (b.kind === 'pump') {
    controller = await buildPumpRig(b, rigRoot, scene, shadow, loadSub);
  } else if (b.kind === 'weatherStation') {
    controller = await buildWeatherStationRig(b, rigRoot, scene, shadow, loadSub);
  } else if (b.kind === 'newsOffice') {
    controller = buildNewsOfficeRig(rigRoot, scene);
  } else if (b.kind === 'airport') {
    controller = await buildAirportRig(b, rigRoot, scene, shadow, loadSub);
  } else if (b.kind === 'water') {
    controller = buildWaterRig(rigRoot, scene);
  } else if (b.kind === 'miniGolf') {
    controller = buildMiniGolfRig(rigRoot, scene);
  } else if (b.kind === 'lookout') {
    controller = buildLookoutRig(rigRoot, scene);
  } else if (b.kind === 'chapel') {
    controller = buildChapelRig(rigRoot, scene);
  } else if (b.kind === 'cafe') {
    controller = buildCafeRig(rigRoot, scene);
  } else if (b.kind === 'house' || b.kind === 'bungalow') {
    controller = buildResidenceRig(b.kind, rigRoot, scene);
  } else if (b.kind === 'museum') {
    controller = buildMuseumRig(rigRoot, scene);
  } else if (b.kind === 'garden') {
    controller = buildGardenRig(rigRoot, scene);
  } else if (b.kind === 'pier' || b.kind === 'beach') {
    controller = buildCoastalVenueRig(b.kind, rigRoot, scene);
  } else if (b.kind === 'ringToss') {
    controller = buildRingTossRig(rigRoot, scene);
  } else if (b.kind === 'seawall') {
    controller = buildSeawallRig(rigRoot, scene);
  } else if (b.kind === 'lamp') {
    controller = buildLampRig(rigRoot, scene);
  } else if (
    b.kind === 'lemonade' ||
    b.kind === 'gift' ||
    b.kind === 'warehouse' ||
    b.kind === 'staff' ||
    b.kind === 'toilet'
  ) {
    controller = buildServiceWarmthRig(b.kind, rigRoot, scene);
  } else if (b.kind === 'generator') {
    controller = buildGeneratorRig(rigRoot, scene);
  } else if (b.kind === 'pressCenter') {
    controller = buildPressCenterRig(rigRoot, scene);
  } else if (b.kind === 'stage') {
    controller = buildStageRig(rigRoot, scene);
  } else if (b.kind === 'casino') {
    controller = buildCasinoRig(rigRoot, scene);
  } else if (b.kind === 'hall') {
    controller = buildHallRig(rigRoot, scene);
  } else if (b.kind === 'library') {
    controller = buildLibraryRig(rigRoot, scene);
  } else if (b.kind === 'quarters') {
    controller = buildQuartersRig(rigRoot, scene);
  } else if (b.kind === 'entrance' || b.kind === 'sealedEntrance') {
    controller = buildEntranceRig(b.kind, rigRoot, scene);
  }

  if (!controller || rigRoot.isDisposed() || visual.isDisposed()) {
    if (!rigRoot.isDisposed()) rigRoot.dispose();
    return null;
  }

  rigRoot.metadata = { buildingRig: controller };
  visual.metadata = { ...visual.metadata, hasBuildingRig: true };
  // Initialize pose at t = 0 cleanly so first frame is never unposed
  controller.update(0, { daylight: 1, storm: 0, operating: true });
  return rigRoot;
}

/** Update any live building animation rig nested under a building root node. */
export function updateLiveBuildingRigs(
  buildingRoot: TransformNode,
  time: number,
  env: BuildingAnimEnv,
): void {
  if (!buildingRoot.isEnabled()) return;
  for (const child of buildingRoot.getChildren()) {
    if (!child.metadata?.hasBuildingRig) continue;
    for (const sub of child.getChildren()) {
      const ctrl = sub.metadata?.buildingRig as BuildingRigController | undefined;
      if (ctrl) ctrl.update(time, env);
    }
  }
}
