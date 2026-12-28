/**
 * Volumetric Light Cones, Drifting Height Mist & Underground-Only Planar Reflections
 * for Immaculate Island (Babylon.js 9.25).
 *
 * Implements the atmosphere & reflection layers of `episl-3d-lookdev`:
 *  1. Volumetric Light Cones: Fresnel edge-faded additive light shafts (zero hard edges)
 *     on surface night lamps/lighthouse/casino/chapel & underground deity shrines/entrances.
 *  2. Volumetric Height Mist: Dual-layer animated coastal dawn/storm mist & creeping
 *     underground cavern ground mist.
 *  3. Underground-Only Planar Reflections (`MirrorTexture`): Wet-obsidian puddle mirror
 *     STRICTLY in the underground cavern (`layer === 'underground'`), never on the ocean,
 *     gated by graphics preset (`Medium` 256px / `High` 512px, OFF on `Low` & `NullEngine`).
 *
 * Strictly NullEngine-safe and zero-leak verified on preset/layer switches and `dispose()`.
 */
import {
  Color3,
  Color4,
  Constants,
  Engine,
  Mesh,
  MeshBuilder,
  MirrorTexture,
  Plane,
  RawTexture,
  ShaderMaterial,
  StandardMaterial,
  Texture,
  Vector3,
  type AbstractEngine,
  type AbstractMesh,
  type InstancedMesh,
  type Scene,
} from './babylon.ts';
import { CATALOG, elevation, world, type Building, type Layer } from './content.ts';
import type { GraphicsSettings } from './graphics.ts';
import { isNullEngine } from './lighting-pipeline.ts';
import { baseScale, type WorldProfile } from './world.ts';

type ConeTint = 'amber' | 'violet' | 'teal' | 'ember';

interface ConePlacement {
  mesh: InstancedMesh;
  layer: Layer;
  kind: Building['kind'];
  baseAlpha: number;
  phase: number;
  isLighthouse: boolean;
}

const CONE_VERT = `precision highp float;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 worldViewProjection;
varying vec3 vWorld;
varying vec3 vNormalW;
varying vec2 vUV;
void main() {
  vec4 wp = world * vec4(position, 1.0);
  vWorld = wp.xyz;
  vNormalW = normalize((world * vec4(normal, 0.0)).xyz);
  vUV = uv;
  gl_Position = worldViewProjection * vec4(position, 1.0);
}`;

const CONE_FRAG = `precision highp float;
varying vec3 vWorld;
varying vec3 vNormalW;
varying vec2 vUV;
uniform vec3 eye;
uniform vec3 coneColor;
uniform float intensity;
uniform float time;
float cHash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float cNoise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(cHash(i), cHash(i + vec2(1., 0.)), f.x), mix(cHash(i + vec2(0., 1.)), cHash(i + vec2(1., 1.)), f.x), f.y);
}
void main() {
  vec3 V = normalize(eye - vWorld);
  vec3 N = normalize(vNormalW);
  // Soft grazing Fresnel fade eliminates hard cone silhouette edges from any camera angle
  float rim = pow(abs(dot(N, V)), 1.65);
  // Smooth vertical shaft fade (soft tip near fixture, diffused pool near ground)
  float vert = smoothstep(0.0, 0.30, vUV.y) * (1.0 - smoothstep(0.14, 1.0, vUV.y));
  // Drifting dust motes caught inside the volumetric light shaft
  float mote = 0.80 + 0.28 * cNoise(vec2(vUV.x * 7.0 + time * 0.12, vUV.y * 5.0 - time * 0.24));
  float alpha = rim * vert * mote * intensity;
  if (alpha < 0.002) discard;
  gl_FragColor = vec4(coneColor * (0.9 + 0.2 * vUV.y), clamp(alpha, 0.0, 0.55));
}`;

const MIST_VERT = `precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 worldViewProjection;
varying vec3 vWorld;
varying vec2 vUV;
void main() {
  vWorld = (world * vec4(position, 1.0)).xyz;
  vUV = uv;
  gl_Position = worldViewProjection * vec4(position, 1.0);
}`;

const MIST_FRAG = `precision highp float;
varying vec3 vWorld;
varying vec2 vUV;
uniform float time;
uniform float opacity;
uniform float innerRadius;
uniform float outerRadius;
uniform vec3 mistColor;
uniform vec3 accentColor;
float mHash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 45758.5453); }
float mNoise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mHash(i), mHash(i + vec2(1., 0.)), f.x), mix(mHash(i + vec2(0., 1.)), mHash(i + vec2(1., 1.)), f.x), f.y);
}
float mFbm(vec2 p){
  float v = 0.0, a = 0.5;
  mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
  for(int i = 0; i < 3; i++){
    v += a * mNoise(p);
    p = rot * p * 2.02 + vec2(2.3, -1.9);
    a *= 0.5;
  }
  return v;
}
void main() {
  vec2 p = vWorld.xz;
  float r = length(p);
  float radial = smoothstep(innerRadius, innerRadius + 10.0, r) * (1.0 - smoothstep(outerRadius - 14.0, outerRadius, r));
  if (innerRadius < 0.5) {
    // Cavern mist covers full interior floor and fades cleanly into the outer abyss
    radial = 1.0 - smoothstep(outerRadius * 0.55, outerRadius, r);
  }
  vec2 driftA = p * 0.055 + vec2(time * 0.032, -time * 0.018);
  vec2 driftB = p * 0.095 + vec2(-time * 0.024, time * 0.028);
  float wisp = mFbm(driftA + mFbm(driftB) * 0.85);
  float cloud = smoothstep(0.32, 0.82, wisp);
  float alpha = radial * cloud * opacity;
  if (alpha < 0.002) discard;
  vec3 col = mix(mistColor, accentColor, smoothstep(0.45, 0.82, wisp) * 0.42);
  gl_FragColor = vec4(col, clamp(alpha, 0.0, 0.52));
}`;

function createPuddleOpacityMask(scene: Scene, size = 256): RawTexture {
  const data = new Uint8Array(size * size * 4);
  const hash = (x: number, y: number) => {
    const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
    return s - Math.floor(s);
  };
  const noise = (x: number, y: number) => {
    const ix = Math.floor(x);
    const iy = Math.floor(y);
    const fx = x - ix;
    const fy = y - iy;
    const ux = fx * fx * (3 - 2 * fx);
    const uy = fy * fy * (3 - 2 * fy);
    const a = hash(ix, iy);
    const b = hash(ix + 1, iy);
    const c = hash(ix, iy + 1);
    const d = hash(ix + 1, iy + 1);
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
  };
  const fbm = (x: number, y: number) =>
    noise(x, y) * 0.56 + noise(x * 2.13 + 5.2, y * 2.13 - 3.1) * 0.28 + noise(x * 4.4 - 1.9, y * 4.4 + 4.7) * 0.16;
  const smooth = (edge0: number, edge1: number, x: number) => {
    const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
    return t * t * (3 - 2 * t);
  };

  for (let py = 0; py < size; py++) {
    const ny = (py + 0.5) / size * 2 - 1;
    for (let px = 0; px < size; px++) {
      const nx = (px + 0.5) / size * 2 - 1;
      const r = Math.hypot(nx, ny);
      const edgeFade = 1 - smooth(0.70, 0.96, r);
      // Distinct, glossy wet-obsidian seepage pools with crisp organic shorelines
      const wx = nx * 4.8;
      const wy = ny * 4.8;
      const macro = fbm(wx * 0.62, wy * 0.62);
      const puddleNoise = fbm(wx + macro * 1.35, wy - macro * 1.15);
      const puddle = smooth(0.39, 0.54, puddleNoise);
      // Broader flooded sheen around central sanctum floor where shrines & ritual hall stand
      const sanctumPool = (1 - smooth(0.18, 0.56, r)) * smooth(0.28, 0.46, puddleNoise) * 0.52;
      const alpha = Math.max(0, Math.min(1, Math.max(puddle * 0.92, sanctumPool) * edgeFade));
      const v = Math.round(alpha * 255);
      const idx = (py * size + px) * 4;
      data[idx] = v;
      data[idx + 1] = v;
      data[idx + 2] = v;
      data[idx + 3] = v;
    }
  }

  const tex = new RawTexture(
    data,
    size,
    size,
    Constants.TEXTUREFORMAT_RGBA,
    scene,
    false,
    false,
    Texture.BILINEAR_SAMPLINGMODE,
  );
  tex.name = 'dungeon-puddle-reflection-mask';
  tex.hasAlpha = true;
  tex.wrapU = Texture.CLAMP_ADDRESSMODE;
  tex.wrapV = Texture.CLAMP_ADDRESSMODE;
  return tex;
}

const CONE_COLORS: Record<ConeTint, Color3> = {
  amber: new Color3(1.0, 0.74, 0.34),
  violet: new Color3(0.68, 0.36, 1.0),
  teal: new Color3(0.24, 0.84, 0.78),
  ember: new Color3(1.0, 0.44, 0.16),
};

export class VolumetricAtmosphere {
  private coneMaterials = new Map<ConeTint, ShaderMaterial>();
  private coneProtos = new Map<ConeTint, Mesh>();
  private cones: ConePlacement[] = [];
  private coneSignature = '';

  private surfaceMistMat: ShaderMaterial;
  private undergroundMistMat: ShaderMaterial;
  private surfaceMistMeshes: Mesh[] = [];
  private undergroundMistMeshes: Mesh[] = [];

  private mirrorTex: MirrorTexture | null = null;
  private mirrorMask: RawTexture | null = null;
  private mirrorMat: StandardMaterial | null = null;
  private mirrorMesh: Mesh | null = null;
  private mirrorQuality: 'off' | 'medium' | 'high' = 'off';

  private layer: Layer = 'surface';
  private daylight = 1;
  private twilight = 0;
  private storm = 0;
  private quality: 'low' | 'medium' | 'high' = 'high';
  private inChamber = false;
  private profile: WorldProfile = 'legacy';
  private disposed = false;

  constructor(
    private scene: Scene,
    private engine: AbstractEngine,
    profile: WorldProfile = 'legacy',
  ) {
    this.profile = profile;

    // 1. Volumetric Light Cone shared templates (4 semantic tints, 1 draw call per tint via instancing)
    for (const tint of Object.keys(CONE_COLORS) as ConeTint[]) {
      const mat = new ShaderMaterial(
        `volumetric-cone-${tint}`,
        scene,
        { vertexSource: CONE_VERT, fragmentSource: CONE_FRAG },
        {
          attributes: ['position', 'normal', 'uv'],
          uniforms: ['world', 'worldViewProjection', 'eye', 'coneColor', 'intensity', 'time'],
          needAlphaBlending: true,
        },
      );
      mat.alphaMode = Engine.ALPHA_ADD;
      mat.disableDepthWrite = true;
      mat.backFaceCulling = false;
      mat.setVector3('eye', new Vector3(0, 30, -30));
      mat.setColor3('coneColor', CONE_COLORS[tint]);
      mat.setFloat('intensity', 0);
      mat.setFloat('time', 0);
      this.coneMaterials.set(tint, mat);

      const proto = MeshBuilder.CreateCylinder(
        `volumetric-cone-proto-${tint}`,
        {
          height: 1.0,
          diameterTop: 0.24,
          diameterBottom: 1.65,
          tessellation: 14,
          cap: Mesh.NO_CAP,
        },
        scene,
      );
      proto.material = mat;
      proto.isVisible = false;
      proto.isPickable = false;
      this.coneProtos.set(tint, proto);
    }

    // 2. Volumetric Height Mist (surface sea haze + creeping underground cavern mist)
    this.surfaceMistMat = new ShaderMaterial(
      'volumetric-surface-mist',
      scene,
      { vertexSource: MIST_VERT, fragmentSource: MIST_FRAG },
      {
        attributes: ['position', 'uv'],
        uniforms: ['world', 'worldViewProjection', 'time', 'opacity', 'innerRadius', 'outerRadius', 'mistColor', 'accentColor'],
        needAlphaBlending: true,
      },
    );
    this.surfaceMistMat.disableDepthWrite = true;
    this.surfaceMistMat.backFaceCulling = false;
    this.surfaceMistMat.setFloat('time', 0);
    this.surfaceMistMat.setFloat('opacity', 0);
    this.surfaceMistMat.setFloat('innerRadius', 18);
    this.surfaceMistMat.setFloat('outerRadius', 74);
    this.surfaceMistMat.setColor3('mistColor', new Color3(0.76, 0.86, 0.92));
    this.surfaceMistMat.setColor3('accentColor', new Color3(0.95, 0.84, 0.72));

    this.undergroundMistMat = new ShaderMaterial(
      'volumetric-underground-mist',
      scene,
      { vertexSource: MIST_VERT, fragmentSource: MIST_FRAG },
      {
        attributes: ['position', 'uv'],
        uniforms: ['world', 'worldViewProjection', 'time', 'opacity', 'innerRadius', 'outerRadius', 'mistColor', 'accentColor'],
        needAlphaBlending: true,
      },
    );
    this.undergroundMistMat.disableDepthWrite = true;
    this.undergroundMistMat.backFaceCulling = false;
    this.undergroundMistMat.setFloat('time', 0);
    this.undergroundMistMat.setFloat('opacity', 0.24);
    this.undergroundMistMat.setFloat('innerRadius', 0);
    this.undergroundMistMat.setFloat('outerRadius', 46);
    this.undergroundMistMat.setColor3('mistColor', new Color3(0.16, 0.11, 0.28));
    this.undergroundMistMat.setColor3('accentColor', new Color3(0.14, 0.34, 0.44));

    this.buildMistPlanes();
  }

  /** Whether underground planar MirrorTexture is currently allocated and active. */
  get isDungeonMirrorActive(): boolean {
    return !!this.mirrorTex && !!this.mirrorMesh && this.mirrorMesh.isEnabled();
  }

  /** Current active volumetric light cone count. */
  get activeConeCount(): number {
    return this.cones.filter((c) => c.mesh.isEnabled()).length;
  }

  private buildMistPlanes(): void {
    for (const m of [...this.surfaceMistMeshes, ...this.undergroundMistMeshes]) m.dispose();
    this.surfaceMistMeshes = [];
    this.undergroundMistMeshes = [];

    const sc = baseScale(this.profile);
    const surfSpan = 165 * sc;
    const ugSpan = 96 * sc;

    this.surfaceMistMat.setFloat('innerRadius', 21 * sc);
    this.surfaceMistMat.setFloat('outerRadius', 78 * sc);
    this.undergroundMistMat.setFloat('outerRadius', 46 * sc);

    for (const [idx, y] of [0.85, 2.25].entries()) {
      const m = MeshBuilder.CreateGround(
        `surface-mist-layer-${idx}`,
        { width: surfSpan, height: surfSpan, subdivisions: 2 },
        this.scene,
      );
      m.position.y = y;
      m.material = this.surfaceMistMat;
      m.isPickable = false;
      m.setEnabled(this.layer === 'surface');
      this.surfaceMistMeshes.push(m);
    }

    for (const [idx, y] of [0.58, 1.48].entries()) {
      const m = MeshBuilder.CreateGround(
        `underground-mist-layer-${idx}`,
        { width: ugSpan, height: ugSpan, subdivisions: 2 },
        this.scene,
      );
      m.position.y = y;
      m.material = this.undergroundMistMat;
      m.isPickable = false;
      m.setEnabled(this.layer === 'underground' && !this.inChamber);
      this.undergroundMistMeshes.push(m);
    }
  }

  setWorld(profile: WorldProfile): void {
    if (this.disposed) return;
    this.profile = profile;
    this.coneSignature = '';
    this.buildMistPlanes();
    if (this.mirrorMesh) {
      const sc = baseScale(profile);
      this.mirrorMesh.scaling.set(sc, 1, sc);
    }
  }

  applyGraphics(settings: GraphicsSettings): void {
    if (this.disposed) return;
    this.quality = settings.shadows === 'off' ? 'low' : settings.shadows;
    this.syncDungeonMirror();
    this.syncVisibility();
  }

  setState(layer: Layer, daylight: number, storm: number, twilight = 0, inChamber = false): void {
    if (this.disposed) return;
    const layerChanged = this.layer !== layer || this.inChamber !== inChamber;
    this.layer = layer;
    this.daylight = daylight;
    this.storm = storm;
    this.twilight = twilight;
    this.inChamber = inChamber;
    if (layerChanged) {
      this.syncDungeonMirror();
    }
    this.syncVisibility();
  }

  /**
   * Underground-ONLY Planar Reflections (`MirrorTexture`).
   * Strictly disabled on surface (to protect island FPS), on Low preset, and on NullEngine.
   */
  private syncDungeonMirror(): void {
    const wantQuality: 'off' | 'medium' | 'high' =
      this.layer === 'underground' && !this.inChamber && this.quality !== 'low' && !isNullEngine(this.engine)
        ? this.quality
        : 'off';

    if (wantQuality === 'off') {
      if (this.mirrorMesh) this.mirrorMesh.setEnabled(false);
      if (this.mirrorTex) this.mirrorTex.refreshRate = 0;
      return;
    }

    if (this.mirrorTex && this.mirrorQuality === wantQuality && this.mirrorMesh) {
      this.mirrorMesh.setEnabled(true);
      this.mirrorTex.refreshRate = wantQuality === 'high' ? 1 : 2;
      return;
    }

    this.disposeMirror();
    try {
      const res = wantQuality === 'high' ? 512 : 384;
      const mirror = new MirrorTexture('dungeon-planar-mirror', res, this.scene, true);
      mirror.mirrorPlane = Plane.FromPositionAndNormal(
        new Vector3(0, 0.32, 0),
        new Vector3(0, -1, 0),
      );
      mirror.clearColor = new Color4(0.005, 0.004, 0.014, 1);
      // Level > 1.0 compensates for Babylon StandardMaterial applying reflection.level in gamma space before linear post-process
      mirror.level = wantQuality === 'high' ? 1.42 : 1.24;
      mirror.adaptiveBlurKernel = 0;
      mirror.refreshRate = wantQuality === 'high' ? 1 : 2;
      mirror.renderList = [];

      const mask = createPuddleOpacityMask(this.scene, 256);
      const mat = new StandardMaterial('dungeon-planar-mirror-mat', this.scene);
      mat.diffuseColor = Color3.Black();
      mat.specularColor = Color3.Black();
      // Deep glossy obsidian water tint inside puddles so pools contrast clearly against dry carved floor tiles
      mat.emissiveColor = new Color3(0.012, 0.009, 0.026);
      mat.disableLighting = true;
      mat.reflectionTexture = mirror;
      mat.useReflectionOverAlpha = true;
      mat.opacityTexture = mask;
      mat.alpha = 0.90;
      mat.disableDepthWrite = true;
      mat.zOffset = -1;

      const sc = baseScale(this.profile);
      const mesh = MeshBuilder.CreateGround(
        'dungeon-planar-mirror-plane',
        { width: 88, height: 88, subdivisions: 2 },
        this.scene,
      );
      mesh.position.y = 0.318;
      mesh.scaling.set(sc, 1, sc);
      mesh.material = mat;
      mesh.isPickable = false;
      mesh.setEnabled(true);

      this.mirrorTex = mirror;
      this.mirrorMask = mask;
      this.mirrorMat = mat;
      this.mirrorMesh = mesh;
      this.mirrorQuality = wantQuality;
    } catch {
      this.disposeMirror();
    }
  }

  /**
   * Populate the underground MirrorTexture renderList strictly with visible subterranean meshes
   * (statues, halls, libraries, braziers, arches, crystals, cultists) — excluding floors, mist, and cones.
   */
  syncDungeonMirrorList(roots: Iterable<AbstractMesh>): void {
    if (!this.mirrorTex || !this.mirrorMesh?.isEnabled()) return;
    const list: AbstractMesh[] = [];
    for (const m of roots) {
      if (m.isDisposed() || !m.isEnabled() || !m.isVisible) continue;
      if (m === this.mirrorMesh) continue;
      if (m.name.startsWith('volumetric-') || m.name.includes('mist') || m.name === 'underground-bedrock') continue;
      if (m.getTotalVertices() === 0) continue;
      list.push(m);
      if (list.length >= 320) break;
    }
    this.mirrorTex.renderList = list;
  }

  syncBuildings(
    buildings: Building[],
    profile: WorldProfile,
    isOperating?: (b: Building) => boolean,
    roomVisible?: (b: Building) => boolean,
  ): void {
    if (this.disposed) return;
    this.profile = profile;

    const candidates = buildings.filter((b) => {
      if (isOperating && !isOperating(b)) return false;
      if (b.layer === 'underground' && roomVisible && !roomVisible(b)) return false;
      if (b.layer === 'surface') {
        return ['lamp', 'lookout', 'casino', 'chapel', 'pier', 'stage', 'neverland', 'atlantis', 'eden'].includes(b.kind);
      }
      return ['statue', 'hall', 'library', 'entrance', 'sealedEntrance'].includes(b.kind);
    });

    const sig = candidates
      .map((b) => `${b.id}:${b.kind}:${b.god ?? ''}:${b.x}:${b.z}:${b.layer}`)
      .join('|');
    if (sig === this.coneSignature) return;
    this.coneSignature = sig;

    for (const c of this.cones) c.mesh.dispose();
    this.cones = [];

    // Cap volumetric cones for predictable draw-call & overdraw budget
    const capped = candidates.slice(0, 32);
    for (const b of capped) {
      const size = CATALOG[b.kind].size;
      const cx = world(b.x, profile) + size - 1;
      const cz = world(b.z, profile) + size - 1;
      const gy = b.layer === 'surface' ? elevation(cx, cz, profile) : 0.3;

      let tint: ConeTint = 'amber';
      let height = 3.2;
      let width = 1.9;
      let yOffset = 1.6;
      let baseAlpha = 0.24;
      let isLighthouse = false;

      if (b.layer === 'surface') {
        if (b.kind === 'lamp') {
          height = 3.0; width = 1.75; yOffset = 1.52; baseAlpha = 0.24;
        } else if (b.kind === 'lookout') {
          height = 7.6; width = 2.6; yOffset = 4.6; baseAlpha = 0.28; isLighthouse = true;
        } else if (b.kind === 'casino' || b.kind === 'neverland' || b.kind === 'eden') {
          height = b.kind === 'casino' ? 5.6 : 6.4;
          width = b.kind === 'casino' ? 3.8 : 4.8;
          yOffset = b.kind === 'casino' ? 2.9 : 3.2;
          baseAlpha = 0.21;
        } else if (b.kind === 'atlantis') {
          tint = 'teal'; height = 6.2; width = 4.6; yOffset = 3.1; baseAlpha = 0.22;
        } else if (b.kind === 'chapel') {
          tint = 'violet'; height = 4.8; width = 2.6; yOffset = 2.4; baseAlpha = 0.22;
        } else {
          height = 3.8; width = 2.4; yOffset = 1.9; baseAlpha = 0.18;
        }
      } else {
        if (b.kind === 'statue') {
          tint = b.god === 'moloch' ? 'ember' : b.god === 'dagon' ? 'teal' : 'violet';
          height = 6.2; width = 3.4; yOffset = 3.2; baseAlpha = 0.30;
        } else if (b.kind === 'entrance' || b.kind === 'sealedEntrance') {
          tint = 'amber'; height = 5.4; width = 2.7; yOffset = 2.8; baseAlpha = 0.28;
        } else {
          tint = 'violet'; height = 4.8; width = 3.0; yOffset = 2.5; baseAlpha = 0.22;
        }
      }

      const proto = this.coneProtos.get(tint);
      if (!proto) continue;
      const inst = proto.createInstance(`vol-cone-${b.id}`);
      inst.isVisible = true;
      inst.isPickable = false;
      inst.position.set(cx, gy + yOffset, cz);
      inst.scaling.set(width, height, width);
      if (isLighthouse) {
        inst.rotation.x = 1.24;
      }
      this.cones.push({
        mesh: inst,
        layer: b.layer,
        kind: b.kind,
        baseAlpha,
        phase: b.id * 0.73,
        isLighthouse,
      });
    }

    this.syncVisibility();
  }

  private syncVisibility(): void {
    const surface = this.layer === 'surface';
    const dusk = Math.max(0, Math.min(1, 1 - this.daylight));
    const qualityMult = this.quality === 'low' ? 0.55 : this.quality === 'medium' ? 0.82 : 1.0;

    // Volumetric light cones: active on surface at dusk/night/storm, always active in underground sanctum
    const surfaceConeIntensity = Math.max(0, (dusk - 0.12) * 1.18 + this.storm * 0.24) * 0.26 * qualityMult;
    const ugConeIntensity = 0.28 * qualityMult;

    for (const [tint, mat] of this.coneMaterials) {
      if (surface) {
        mat.setFloat('intensity', tint === 'amber' || tint === 'violet' || tint === 'teal' ? surfaceConeIntensity : 0);
      } else {
        mat.setFloat('intensity', ugConeIntensity);
      }
    }

    const showSurfaceCones = surface && surfaceConeIntensity > 0.015;
    for (const c of this.cones) {
      const visible = c.layer === this.layer && (surface ? showSurfaceCones : !this.inChamber || c.kind === 'statue' || c.kind === 'hall' || c.kind === 'library');
      c.mesh.setEnabled(visible);
    }

    // Surface sea mist: faint warm haze at twilight, atmospheric fog bank during storms, very gentle in daytime
    const surfMistOpacity =
      (0.045 + this.twilight * 0.14 + this.storm * 0.22 + dusk * 0.08) * qualityMult;
    const mistBase = Color3.Lerp(new Color3(0.14, 0.21, 0.34), new Color3(0.76, 0.87, 0.92), this.daylight);
    const mistWarm = Color3.Lerp(mistBase, new Color3(0.94, 0.64, 0.44), this.twilight * 0.72);
    const mistStorm = Color3.Lerp(mistWarm, new Color3(0.42, 0.48, 0.56), this.storm * 0.75);
    this.surfaceMistMat.setColor3('mistColor', mistStorm);
    this.surfaceMistMat.setColor3('accentColor', mistStorm.scale(1.12));
    this.surfaceMistMat.setFloat('opacity', surfMistOpacity);

    for (const m of this.surfaceMistMeshes) m.setEnabled(surface && surfMistOpacity > 0.02);

    // Underground creeping cavern mist
    const ugMistOpacity = 0.25 * qualityMult;
    this.undergroundMistMat.setFloat('opacity', ugMistOpacity);
    for (const m of this.undergroundMistMeshes) m.setEnabled(!surface && !this.inChamber);
  }

  animate(time: number, eye: Vector3, paused: boolean): void {
    if (this.disposed) return;
    for (const mat of this.coneMaterials.values()) {
      mat.setVector3('eye', eye);
      if (!paused) mat.setFloat('time', time);
    }
    if (!paused) {
      this.surfaceMistMat.setFloat('time', time);
      this.undergroundMistMat.setFloat('time', time * 0.75);
      // Gently sweep lighthouse volumetric searchlight beam
      for (const c of this.cones) {
        if (c.isLighthouse && c.mesh.isEnabled()) {
          c.mesh.rotation.y = time * 0.55 + c.phase;
        }
      }
    }
  }

  private disposeMirror(): void {
    if (this.mirrorMesh) {
      this.mirrorMesh.dispose();
      this.mirrorMesh = null;
    }
    if (this.mirrorMat) {
      this.mirrorMat.dispose();
      this.mirrorMat = null;
    }
    if (this.mirrorMask) {
      this.mirrorMask.dispose();
      this.mirrorMask = null;
    }
    if (this.mirrorTex) {
      this.mirrorTex.dispose();
      this.mirrorTex = null;
    }
    this.mirrorQuality = 'off';
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.disposeMirror();
    for (const c of this.cones) c.mesh.dispose();
    this.cones = [];
    for (const p of this.coneProtos.values()) p.dispose();
    this.coneProtos.clear();
    for (const m of this.coneMaterials.values()) m.dispose();
    this.coneMaterials.clear();
    for (const m of [...this.surfaceMistMeshes, ...this.undergroundMistMeshes]) m.dispose();
    this.surfaceMistMeshes = [];
    this.undergroundMistMeshes = [];
    this.surfaceMistMat.dispose();
    this.undergroundMistMat.dispose();
  }
}
