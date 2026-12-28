/**
 * AAA Mediterranean Lighting & Cinematic Post-Processing Pipeline for Immaculate Island (Babylon.js 9.25).
 *
 * Implements the full `episl-3d-lookdev` real-time rendering stack:
 *  1. Environment IBL (`HDRCubeTexture` / `.env` when loaded in Wave 2, with instant procedural
 *     Mediterranean Sky/Sun/Sea `RawCubeTexture` fallback) for realistic reflections on brass,
 *     verdigris copper, yacht hulls, glass, and wet stone.
 *  2. Grounded `SSAO2RenderingPipeline` contact ambient occlusion under buildings, rocks & flora
 *     (gated to WebGL2 perspective surface view & Medium/High presets).
 *  3. `DefaultRenderingPipeline` unifying full-screen ACES tone mapping, 4-mood dynamic `ColorCurves`
 *     Color Grading (Noon / Golden Hour / Storm Noir / Underground Sanctum), subtle animated 1920s
 *     Film Grain, soft framing Vignette, 8-bit anti-banding Dithering, calibrated HDR Soft Bloom,
 *     2K-detail Sharpen, and clean FXAA.
 *  4. `CascadedShadowGenerator` (3 stabilized cascades) on WebGL2 for crisp directional shadows.
 *  5. Dynamic Day/Night Emissive Modulation on all baked hero buildings + restrained Storm Lightning
 *     flash envelope.
 *
 * Strictly NullEngine-safe and zero-leak verified on preset toggles and `dispose()`.
 */
import {
  Camera,
  CascadedShadowGenerator,
  Color3,
  Color4,
  ColorCurves,
  Constants,
  DefaultRenderingPipeline,
  FresnelParameters,
  HDRCubeTexture,
  ImageProcessingConfiguration,
  PBRMaterial,
  RawCubeTexture,
  SSAO2RenderingPipeline,
  ShadowGenerator,
  StandardMaterial,
  Texture,
  Vector3,
  type AbstractEngine,
  type AssetContainer,
  type BaseTexture,
  type DirectionalLight,
  type Scene,
} from './babylon.ts';
import type { Layer } from './content';
import type { GraphicsSettings } from './graphics';

export function isNullEngine(engine: AbstractEngine | undefined): boolean {
  if (!engine) return true;
  if (!engine.getRenderingCanvas()) return true;
  const gl = (engine as { _gl?: unknown })._gl;
  return gl === undefined || gl === null;
}

export function supportsWebGL2Pipelines(engine: AbstractEngine): boolean {
  if (isNullEngine(engine)) return false;
  return engine.version >= 2;
}

/**
 * Create a stabilized 3-cascade shadow generator on WebGL2 browsers, or fall back cleanly
 * to standard ShadowGenerator in NullEngine / WebGL1 environments.
 */
export function createIslandShadowGenerator(
  sun: DirectionalLight,
  engine: AbstractEngine,
): ShadowGenerator {
  if (supportsWebGL2Pipelines(engine)) {
    const csm = new CascadedShadowGenerator(2048, sun);
    csm.numCascades = 3;
    csm.stabilizeCascades = true;
    csm.cascadeBlendPercentage = 0.12;
    csm.lambda = 0.68;
    csm.shadowMaxZ = 185;
    csm.autoCalcDepthBounds = false;
    csm.filteringQuality = ShadowGenerator.QUALITY_MEDIUM;
    csm.darkness = 0.34;
    csm.bias = 0.0006;
    csm.normalBias = 0.024;
    return csm;
  }
  const sg = new ShadowGenerator(2048, sun);
  sg.useBlurExponentialShadowMap = true;
  sg.blurKernel = 16;
  sg.darkness = 0.36;
  sg.bias = 0.0005;
  sg.normalBias = 0.025;
  return sg;
}

/**
 * Generate a compact 32x32 6-face procedural Mediterranean sky/sun/sea cube texture in memory.
 * Instant startup fallback until real 2K HDRI IBL loads (and safe on offline/headless runs).
 */
export function createMediterraneanIBL(
  scene: Scene,
  engine?: AbstractEngine,
): RawCubeTexture | null {
  if (isNullEngine(engine ?? scene.getEngine())) return null;
  const size = 32;
  const sunDir = new Vector3(0.58, 0.56, -0.44).normalize();

  const zenith = [0.22, 0.54, 0.88] as const;
  const horizon = [0.84, 0.90, 0.92] as const;
  const seaBounce = [0.16, 0.34, 0.42] as const;
  const warmSand = [0.58, 0.52, 0.40] as const;
  const sunTint = [1.0, 0.92, 0.72] as const;

  const sampleDir = (dx: number, dy: number, dz: number): [number, number, number] => {
    const len = Math.hypot(dx, dy, dz) || 1;
    const x = dx / len;
    const y = dy / len;
    const z = dz / len;

    let r: number;
    let g: number;
    let b: number;
    if (y >= 0) {
      const t = Math.pow(y, 0.58);
      r = horizon[0] + (zenith[0] - horizon[0]) * t;
      g = horizon[1] + (zenith[1] - horizon[1]) * t;
      b = horizon[2] + (zenith[2] - horizon[2]) * t;
    } else {
      const t = Math.pow(-y, 0.65);
      const groundMix = 0.5 + 0.5 * Math.sin(x * 2.0 + z * 1.5);
      const gr = seaBounce[0] * (1 - groundMix * 0.35) + warmSand[0] * groundMix * 0.35;
      const gg = seaBounce[1] * (1 - groundMix * 0.35) + warmSand[1] * groundMix * 0.35;
      const gb = seaBounce[2] * (1 - groundMix * 0.35) + warmSand[2] * groundMix * 0.35;
      r = horizon[0] * 0.85 + (gr - horizon[0] * 0.85) * t;
      g = horizon[1] * 0.85 + (gg - horizon[1] * 0.85) * t;
      b = horizon[2] * 0.85 + (gb - horizon[2] * 0.85) * t;
    }

    const sunDot = Math.max(0, x * sunDir.x + y * sunDir.y + z * sunDir.z);
    const halo = Math.pow(sunDot, 10) * 0.45 + Math.pow(sunDot, 64) * 0.65;
    r = Math.min(1, r + sunTint[0] * halo);
    g = Math.min(1, g + sunTint[1] * halo);
    b = Math.min(1, b + sunTint[2] * halo);
    return [r, g, b];
  };

  // Standard WebGL CubeMap face order: +X, -X, +Y, -Y, +Z, -Z
  const faces: Uint8Array[] = [];
  for (let face = 0; face < 6; face++) {
    const data = new Uint8Array(size * size * 4);
    for (let py = 0; py < size; py++) {
      const v = (2 * (py + 0.5)) / size - 1;
      for (let px = 0; px < size; px++) {
        const u = (2 * (px + 0.5)) / size - 1;
        let dx = 0;
        let dy = 0;
        let dz = 0;
        if (face === 0) { dx = 1; dy = -v; dz = -u; }
        else if (face === 1) { dx = -1; dy = -v; dz = u; }
        else if (face === 2) { dx = u; dy = 1; dz = v; }
        else if (face === 3) { dx = u; dy = -1; dz = -v; }
        else if (face === 4) { dx = u; dy = -v; dz = 1; }
        else { dx = -u; dy = -v; dz = -1; }
        const [r, g, b] = sampleDir(dx, dy, dz);
        const idx = (py * size + px) * 4;
        data[idx] = Math.round(r * 255);
        data[idx + 1] = Math.round(g * 255);
        data[idx + 2] = Math.round(b * 255);
        data[idx + 3] = 255;
      }
    }
    faces.push(data);
  }

  const cube = new RawCubeTexture(
    scene,
    faces,
    size,
    Constants.TEXTUREFORMAT_RGBA,
    Constants.TEXTURETYPE_UNSIGNED_BYTE,
    false,
    false,
    Texture.TRILINEAR_SAMPLINGMODE,
  );
  cube.name = 'mediterranean-sky-ibl';
  cube.level = 0.24;
  return cube;
}

/**
 * Attach subtle Fresnel-gated Mediterranean sky reflections to baked hero StandardMaterials
 * so curved verdigris copper domes, brass fittings & glazed windows catch realistic sunlit rim highlights
 * without dulling or tinting matte stone surfaces.
 */
export function applySubtleSkyReflection(mat: StandardMaterial, scene: Scene): void {
  const env = scene.environmentTexture;
  if (!env || mat.reflectionTexture) return;
  mat.reflectionTexture = env;
  const fresnel = new FresnelParameters();
  fresnel.isEnabled = true;
  fresnel.bias = 0.02;
  fresnel.power = 4.6;
  fresnel.leftColor = new Color3(0.42, 0.46, 0.50);
  fresnel.rightColor = new Color3(0.02, 0.02, 0.02);
  mat.reflectionFresnelParameters = fresnel;
}

/**
 * Upgrade a Cycles-baked hero `StandardMaterial` (carrying `-albedo`, `-normal`, `-spec`, `-emissive`)
 * into a physically-based Babylon `PBRMaterial` (GGX Specular-Glossiness workflow).
 *
 * Our Blender Cycles baker writes colored metallic F0 + dielectric F0 pre-multiplied by crevice AO
 * directly into `*-spec.webp`, which maps 1:1 to `PBRMaterial.reflectivityTexture`.
 * Leaves all GPU textures owned by the new PBRMaterial and disposes only the old StandardMaterial shell.
 */
export function upgradeBakedHeroMaterialToPBR(
  std: StandardMaterial,
  scene: Scene,
  disposeOriginal = true,
): PBRMaterial {
  const pbr = new PBRMaterial(std.name, scene);
  pbr.id = std.id;

  const albedoTex = std.diffuseTexture;
  const bumpTex = std.bumpTexture;
  const specTex = std.specularTexture;
  const emissiveTex = std.emissiveTexture;

  // Detach texture slots from the old StandardMaterial before disposing it so textures survive intact.
  std.diffuseTexture = null;
  std.bumpTexture = null;
  std.specularTexture = null;
  std.emissiveTexture = null;

  // Lift albedo slightly to compensate for PBR Fresnel energy conservation so Mediterranean stone stays sunlit.
  const baseAlbedo = new Color3(
    Math.min(1, Math.max(0.2, std.diffuseColor.r) * 1.18),
    Math.min(1, Math.max(0.2, std.diffuseColor.g) * 1.18),
    Math.min(1, Math.max(0.2, std.diffuseColor.b) * 1.18),
  );
  pbr.albedoColor = baseAlbedo;
  pbr.albedoTexture = albedoTex;

  if (bumpTex) {
    pbr.bumpTexture = bumpTex;
    pbr.invertNormalMapX = std.invertNormalMapX;
    pbr.invertNormalMapY = std.invertNormalMapY;
  }

  // Activate GGX Specular-Glossiness PBR (`metallic = null`, `roughness = null`)
  // Boosted reflectivityColor/environment/specular compensates for sRGB->linear decoding of Cycles *-spec.webp maps
  // so brass, copper domes, glass, and glazed tiles catch crisp Mediterranean sunlight glints while matte stone stays grounded.
  pbr.metallic = null;
  pbr.roughness = null;
  pbr.reflectivityTexture = specTex;
  pbr.reflectivityColor = new Color3(1.22, 1.18, 1.12);
  pbr.microSurface = 0.80;
  pbr.enableSpecularAntiAliasing = true;
  pbr.useRadianceOverAlpha = true;
  pbr.useSpecularOverAlpha = true;
  pbr.directIntensity = 1.24;
  pbr.environmentIntensity = 1.42;
  pbr.specularIntensity = 1.62;

  if (emissiveTex) {
    pbr.emissiveTexture = emissiveTex;
    pbr.emissiveColor = std.emissiveColor.clone();
    pbr.emissiveIntensity = 0.35;
  } else {
    pbr.emissiveColor = std.emissiveColor.clone();
  }

  pbr.alpha = std.alpha;
  pbr.backFaceCulling = std.backFaceCulling;
  pbr.maxSimultaneousLights = 8;
  pbr.metadata = {
    ...std.metadata,
    epislBakedPbr: true,
    baseMicroSurface: 0.80,
    baseAlbedoR: baseAlbedo.r,
    baseAlbedoG: baseAlbedo.g,
    baseAlbedoB: baseAlbedo.b,
  };

  if (disposeOriginal) std.dispose(false, false);
  return pbr;
}

/**
 * Upgrade every Cycles-baked `StandardMaterial` (having both `diffuseTexture` and `specularTexture`)
 * inside a loaded `.babylon` `AssetContainer` into a physically-based `PBRMaterial`, updating
 * `container.materials` and mesh references BEFORE disposing the old material shell so meshes
 * never lose their material binding and `container.dispose()` stays 100% leak-free.
 */
export function upgradeContainerBakedHeroesToPBR(
  container: AssetContainer,
  scene: Scene,
): number {
  let upgraded = 0;
  for (let i = 0; i < container.materials.length; i++) {
    const mat = container.materials[i];
    if (!(mat instanceof StandardMaterial)) continue;
    if (!mat.diffuseTexture || !mat.specularTexture) continue;
    const pbr = upgradeBakedHeroMaterialToPBR(mat, scene, false);
    for (const mesh of container.meshes) {
      if (mesh.material === mat) mesh.material = pbr;
    }
    container.materials[i] = pbr;
    mat.dispose(false, false);
    upgraded++;
  }
  return upgraded;
}

/** Compute an organic, non-strobing storm lightning flash impulse (0..1) spaced ~11s apart. */
export function computeStormLightning(time: number, storm: number): number {
  if (storm <= 0.35) return 0;
  const cycle = 11.4;
  const slot = Math.floor(time / cycle);
  const localT = time - slot * cycle;
  // Deterministic jitter per cycle so flashes never feel metronomic
  const hash = Math.abs(Math.sin(slot * 127.1 + 311.7) * 43758.5453) % 1;
  const triggerAt = 2.6 + hash * 6.2;
  const dt = localT - triggerAt;
  if (dt < 0 || dt > 0.62) return 0;
  // Classic double-stroke coastal squall flash (bright primary + softer secondary flicker)
  const stroke1 = Math.exp(-Math.pow((dt - 0.045) / 0.038, 2));
  const stroke2 = 0.68 * Math.exp(-Math.pow((dt - 0.21) / 0.055, 2));
  return Math.min(1, Math.max(stroke1, stroke2) * storm);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function lerpAngle(a: number, b: number, t: number): number {
  const diff = ((b - a + 540) % 360) - 180;
  return (a + diff * t + 360) % 360;
}

export class IslandLightingPipeline {
  readonly ibl: RawCubeTexture | null;
  private customEnv: BaseTexture | null = null;
  private pendingHdr: HDRCubeTexture | null = null;
  private ssao?: SSAO2RenderingPipeline;
  private post?: DefaultRenderingPipeline;
  private curves: ColorCurves;
  private ssaoQuality: 'off' | 'medium' | 'high' = 'off';
  private graphics: GraphicsSettings | null = null;
  private layer: Layer = 'surface';
  private daylight = 1;
  private twilight = 0;
  private storm = 0;
  private baseExposure = 1.2;
  private lightningFlash = 0;
  private disposed = false;

  constructor(
    private scene: Scene,
    private camera: Camera,
    private engine: AbstractEngine,
  ) {
    this.ibl = createMediterraneanIBL(scene, engine);
    if (this.ibl) {
      scene.environmentTexture = this.ibl;
      scene.environmentIntensity = 0.58;
    }

    // Configure cinematic ACES + ColorCurves + Vignette + Anti-banding Dithering on scene IPC
    this.curves = new ColorCurves();
    const ipc = scene.imageProcessingConfiguration;
    ipc.toneMappingEnabled = true;
    ipc.toneMappingType = ImageProcessingConfiguration.TONEMAPPING_ACES;
    ipc.colorCurvesEnabled = true;
    ipc.colorCurves = this.curves;
    ipc.ditheringEnabled = true;
    ipc.ditheringIntensity = 1.0 / 255.0;
    ipc.vignetteEnabled = true;
    ipc.vignetteBlendMode = ImageProcessingConfiguration.VIGNETTEMODE_MULTIPLY;
    ipc.vignetteStretch = 0.28;
    ipc.vignetteWeight = 1.15;
    ipc.vignetteColor = new Color4(0.03, 0.06, 0.11, 0);
    this.syncColorGrading();

    if (supportsWebGL2Pipelines(engine) && typeof window !== 'undefined' && typeof fetch === 'function') {
      this.loadMediterraneanHDRI();
    }
  }

  /**
   * Asynchronously stream the real Poly Haven Radiance HDR Mediterranean sky (`/art/env/mediterranean-day.hdr`)
   * and GPU-prefilter it into a linear PBR IBL cubemap + spherical harmonics, seamlessly replacing
   * the instant 32x32 procedural startup fallback without blocking first paint.
   */
  loadMediterraneanHDRI(url = '/art/env/mediterranean-day.hdr'): void {
    if (this.disposed || isNullEngine(this.engine)) return;
    if (this.pendingHdr) {
      this.pendingHdr.dispose();
      this.pendingHdr = null;
    }
    try {
      const hdr = new HDRCubeTexture(
        url,
        this.scene,
        128,
        false,
        true,
        false,
        true,
        () => {
          if (this.disposed || this.scene.isDisposed) {
            hdr.dispose();
            return;
          }
          if (this.pendingHdr === hdr) this.pendingHdr = null;
          hdr.name = 'mediterranean-polyhaven-hdri';
          this.setEnvironmentTexture(hdr);
        },
        () => {
          if (this.pendingHdr === hdr) this.pendingHdr = null;
          hdr.dispose();
        },
      );
      this.pendingHdr = hdr;
    } catch {
      this.pendingHdr = null;
    }
  }

  /** Whether DefaultRenderingPipeline currently owns FXAA for this renderer. */
  get handlesFxaa(): boolean {
    return !!this.post;
  }

  /** Whether DefaultRenderingPipeline runs full-screen linear->sRGB ImageProcessingPostProcess. */
  get handlesImageProcessing(): boolean {
    return !!this.post && this.post.imageProcessingEnabled;
  }

  /** Current storm lightning pulse (0..1) from the latest `updateFrame`. */
  get currentLightning(): number {
    return this.lightningFlash;
  }

  /** Active environment reflection texture (custom HDRI if loaded, otherwise procedural IBL). */
  get activeEnvironment(): BaseTexture | null {
    return this.customEnv ?? this.ibl;
  }

  /** Hot-swap the scene's IBL texture (e.g. from procedural 32x32 fallback to real 2K HDRI). */
  setEnvironmentTexture(tex: BaseTexture | null): void {
    if (this.disposed) {
      tex?.dispose();
      return;
    }
    if (this.customEnv && this.customEnv !== tex) {
      this.customEnv.dispose();
    }
    this.customEnv = tex;
    const active = this.activeEnvironment;
    this.scene.environmentTexture = active;
    if (active) {
      for (const m of this.scene.materials) {
        if (m instanceof StandardMaterial && m.reflectionTexture && (m.reflectionTexture === this.ibl || m.reflectionTexture.name === 'mediterranean-sky-ibl')) {
          m.reflectionTexture = active;
        }
      }
    }
    this.syncEnvironment();
  }

  applyGraphics(settings: GraphicsSettings, shadow: ShadowGenerator): void {
    if (this.disposed) return;
    this.graphics = settings;

    if (shadow instanceof CascadedShadowGenerator) {
      shadow.filteringQuality =
        settings.shadows === 'high'
          ? ShadowGenerator.QUALITY_MEDIUM
          : ShadowGenerator.QUALITY_LOW;
      const targetSize = settings.shadows === 'high' ? 2048 : 1024;
      if (shadow.mapSize !== targetSize) shadow.mapSize = targetSize;
    }

    if (!supportsWebGL2Pipelines(this.engine)) {
      this.syncColorGrading();
      return;
    }

    this.syncPostPipeline(settings);
    this.syncSsaoPipeline(settings);
    this.syncEnvironment();
  }

  setState(layer: Layer, daylight: number, storm: number, twilight = 0): void {
    if (this.disposed) return;
    const layerChanged = this.layer !== layer;
    this.layer = layer;
    this.daylight = daylight;
    this.twilight = twilight;
    this.storm = storm;
    if (layerChanged && this.graphics && supportsWebGL2Pipelines(this.engine)) {
      this.syncSsaoPipeline(this.graphics);
    }
    this.syncEnvironment();
  }

  /** Per-frame update: organic storm lightning flashes + live day/night baked emissive modulation. */
  updateFrame(time: number, paused = false): number {
    if (this.disposed) return 0;
    const flash =
      !paused && this.layer === 'surface'
        ? computeStormLightning(time, this.storm)
        : 0;
    this.lightningFlash = flash;

    const ipc = this.scene.imageProcessingConfiguration;
    ipc.exposure = this.baseExposure + flash * 0.24;

    this.syncBakedEmissives(time);
    return flash;
  }

  /**
   * Modulates `emissiveTexture.level` across all Cycles-baked hero buildings (Standard & PBR)
   * so resort lanterns, warm shop windows, and casino marquees glow gently by day and blossom
   * into warm golden life at dusk/night and inside the underground sanctum.
   */
  private syncBakedEmissives(time: number): void {
    const surface = this.layer === 'surface';
    const dusk = Math.max(0, Math.min(1, 1 - this.daylight));
    const flicker = 1 + Math.sin(time * 3.1) * 0.035 + Math.cos(time * 5.7) * 0.02;
    const targetLevel = surface
      ? (0.24 + dusk * 1.06 + this.storm * 0.14) * (1 + dusk * (flicker - 1))
      : 1.32 * flicker;
    const wetFactor = surface ? Math.max(0, Math.min(1, this.storm)) : 0.35;

    for (const mat of this.scene.materials) {
      if (mat instanceof StandardMaterial) {
        if (mat.emissiveTexture && mat.name.endsWith('_baked_hero')) {
          mat.emissiveTexture.level = targetLevel;
        }
      } else if (mat instanceof PBRMaterial) {
        const meta = mat.metadata as
          | {
              epislBakedPbr?: boolean;
              baseMicroSurface?: number;
              baseAlbedoR?: number;
              baseAlbedoG?: number;
              baseAlbedoB?: number;
            }
          | undefined;
        if (mat.emissiveTexture && (meta?.epislBakedPbr || mat.name.endsWith('_baked_hero'))) {
          mat.emissiveIntensity = targetLevel;
        }
        if (meta?.epislBakedPbr) {
          // Dynamic storm/cavern wetness: rain-slick roofs and damp sanctum stone tighten GGX reflections
          const baseMicro = meta.baseMicroSurface ?? 0.80;
          mat.microSurface = Math.min(0.95, baseMicro + wetFactor * 0.13);
          if (
            meta.baseAlbedoR !== undefined &&
            meta.baseAlbedoG !== undefined &&
            meta.baseAlbedoB !== undefined
          ) {
            const damp = 1 - wetFactor * 0.12;
            mat.albedoColor.set(
              meta.baseAlbedoR * damp,
              meta.baseAlbedoG * damp,
              meta.baseAlbedoB * damp,
            );
          }
        }
      }
    }
  }

  private syncPostPipeline(settings: GraphicsSettings): void {
    const needPost = settings.glow || settings.antialiasing || settings.shadows !== 'off';
    if (!needPost) {
      this.disposePost();
      return;
    }
    if (!this.post) {
      try {
        const p = new DefaultRenderingPipeline(
          'island-post-pipeline',
          true,
          this.scene,
          [this.camera],
        );
        // Full-screen ImageProcessing pass runs ACES + ColorCurves + Vignette + Dithering ONCE across all shaders (ocean, sky, terrain, buildings).
        p.imageProcessingEnabled = true;
        p.samples = 1;
        p.bloomThreshold = 0.78;
        p.bloomKernel = 48;
        p.bloomScale = 0.5;
        p.sharpen.edgeAmount = 0.14;
        p.sharpen.colorAmount = 1.0;
        p.grain.animated = true;
        p.grain.intensity = 4.2;
        this.post = p;
      } catch {
        this.post = undefined;
        return;
      }
    }
    const enableCinema = settings.shadows !== 'off';
    this.post.fxaaEnabled = settings.antialiasing;
    this.post.bloomEnabled = settings.glow;
    this.post.sharpenEnabled = enableCinema;
    this.post.grainEnabled = enableCinema;
    this.post.bloomKernel = settings.shadows === 'high' ? 56 : 40;
  }

  private syncSsaoPipeline(settings: GraphicsSettings): void {
    // Orthographic underground camera flattens perspective SSAO depth; keep SSAO2 active on 3D surface island!
    const targetQuality: 'off' | 'medium' | 'high' =
      this.layer === 'surface' && settings.shadows !== 'off' ? settings.shadows : 'off';

    if (targetQuality === 'off') {
      this.disposeSsao();
      return;
    }
    if (this.ssao && this.ssaoQuality === targetQuality) return;

    this.disposeSsao();
    try {
      const high = targetQuality === 'high';
      const ssao = new SSAO2RenderingPipeline(
        'island-ssao2',
        this.scene,
        { ssaoRatio: high ? 0.65 : 0.5, blurRatio: high ? 0.65 : 0.5 },
        [this.camera],
        false,
      );
      ssao.radius = 1.45;
      ssao.totalStrength = 0.72;
      ssao.base = 0.12;
      ssao.maxZ = 280;
      ssao.minZAspect = 0.2;
      ssao.samples = high ? 16 : 10;
      ssao.expensiveBlur = high;
      ssao.bilateralSamples = high ? 12 : 8;
      ssao.bilateralSoften = 1.0;
      ssao.bilateralTolerance = 0.85;
      this.ssao = ssao;
      this.ssaoQuality = targetQuality;
    } catch {
      this.ssao = undefined;
      this.ssaoQuality = 'off';
    }
  }

  private syncColorGrading(): void {
    const ipc = this.scene.imageProcessingConfiguration;
    const surface = this.layer === 'surface';
    const dusk = Math.max(0, Math.min(1, 1 - this.daylight));
    const tw = Math.max(0, Math.min(1, this.twilight));
    const st = Math.max(0, Math.min(1, this.storm));

    if (!surface) {
      // Underground Sanctum: obsidian-violet shadows, warm bronze/amber torch highlights
      this.curves.highlightsHue = 32;
      this.curves.highlightsDensity = 22;
      this.curves.shadowsHue = 268;
      this.curves.shadowsDensity = 30;
      this.curves.globalSaturation = 6;
      this.curves.globalExposure = 0;
      ipc.contrast = 1.14;
      this.baseExposure = 1.24;
      ipc.vignetteWeight = 2.05;
      ipc.vignetteColor.set(0.03, 0.015, 0.06, 0);
    } else {
      // Surface: blend Noon -> Night -> Golden Hour -> Storm Noir smoothly
      let hiHue = lerpAngle(38, 34, dusk);
      let hiDen = lerp(17, 20, dusk);
      let shHue = lerpAngle(204, 224, dusk);
      let shDen = lerp(14, 22, dusk);
      let sat = lerp(10, 2, dusk);
      let contrast = lerp(1.13, 1.13, dusk);
      let exposure = lerp(1.22, 1.24, dusk);

      // Golden Hour warmth (honey highlights + velvet indigo-teal shadows)
      if (tw > 0.01) {
        hiHue = lerpAngle(hiHue, 25, tw);
        hiDen = lerp(hiDen, 27, tw);
        shHue = lerpAngle(shHue, 226, tw);
        shDen = lerp(shDen, 22, tw);
        sat = lerp(sat, 12, tw);
        contrast = lerp(contrast, 1.13, tw);
        exposure = lerp(exposure, 1.18, tw);
      }

      // Storm Noir (cool slate-steel desaturation & punchier dramatic contrast)
      if (st > 0.01) {
        hiHue = lerpAngle(hiHue, 205, st * 0.85);
        hiDen = lerp(hiDen, 14, st);
        shHue = lerpAngle(shHue, 214, st);
        shDen = lerp(shDen, 24, st);
        sat = lerp(sat, -16, st);
        contrast = lerp(contrast, 1.16, st);
        exposure = lerp(exposure, 1.16, st);
      }

      this.curves.highlightsHue = hiHue;
      this.curves.highlightsDensity = hiDen;
      this.curves.shadowsHue = shHue;
      this.curves.shadowsDensity = shDen;
      this.curves.globalSaturation = sat;
      this.curves.globalExposure = 0;
      ipc.contrast = contrast;
      this.baseExposure = exposure;
      ipc.vignetteWeight = 1.05 + dusk * 0.52 + st * 0.34;
      ipc.vignetteColor.set(
        lerp(0.025, 0.015, dusk),
        lerp(0.055, 0.032, dusk),
        lerp(0.095, 0.075, dusk),
        0,
      );
    }

    ipc.exposure = this.baseExposure + this.lightningFlash * 0.24;
    ipc.vignetteEnabled = !this.graphics || this.graphics.shadows !== 'off';
  }

  private syncEnvironment(): void {
    const surface = this.layer === 'surface';
    const dusk = Math.max(0, Math.min(1, 1 - this.daylight));
    const stormDim = 1 - this.storm * 0.34;
    const isHdr = !!this.customEnv;
    this.scene.environmentIntensity = surface
      ? (isHdr ? 0.32 + this.daylight * 1.02 : 0.24 + this.daylight * 0.58) * stormDim
      : (isHdr ? 0.36 : 0.28);

    const activeEnv = this.activeEnvironment;
    if (activeEnv) {
      activeEnv.level = surface
        ? (isHdr ? 0.56 + this.daylight * 0.78 : 0.12 + this.daylight * 0.24) * stormDim
        : (isHdr ? 0.44 : 0.10);
    }

    this.syncColorGrading();

    if (this.post) {
      // Crisp sunlit metallic glints by day; rich warm golden lantern & Moloch flame bloom at night/underground
      this.post.bloomWeight = surface
        ? 0.22 + dusk * 0.20 + this.storm * 0.05
        : 0.36;
      this.post.bloomThreshold = surface ? 0.72 - dusk * 0.04 : 0.62;
      // Subtle 1920s cinematic film grain (stronger in moody twilight/underground, gentle by noon)
      this.post.grain.intensity = surface
        ? 3.6 + dusk * 1.4 + this.storm * 0.9
        : 5.8;
    }
  }

  private disposePost(): void {
    if (!this.post) return;
    this.post.dispose();
    this.post = undefined;
  }

  private disposeSsao(): void {
    if (!this.ssao) return;
    this.ssao.dispose(false);
    this.ssao = undefined;
    this.ssaoQuality = 'off';
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.disposeSsao();
    this.disposePost();
    if (this.pendingHdr) {
      this.pendingHdr.dispose();
      this.pendingHdr = null;
    }
    if (this.customEnv) {
      if (this.scene.environmentTexture === this.customEnv) {
        this.scene.environmentTexture = null;
      }
      this.customEnv.dispose();
      this.customEnv = null;
    }
    if (this.ibl) {
      if (this.scene.environmentTexture === this.ibl) {
        this.scene.environmentTexture = null;
      }
      this.ibl.dispose();
    }
  }
}
