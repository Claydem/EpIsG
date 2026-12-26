/**
 * AAA Mediterranean Lighting & Post-Processing Pipeline for Immaculate Island (Babylon.js 9.25).
 *
 * Unifies four zero-external-asset rendering upgrades:
 *  1. Procedural Mediterranean Sky/Sun/Sea IBL CubeTexture (`RawCubeTexture`) for realistic
 *     grazing sky reflections on metallic brass, verdigris domes, yacht hull, and coastal glass.
 *  2. Grounded `SSAO2RenderingPipeline` contact ambient occlusion under buildings, rocks & flora
 *     (automatically gated to WebGL2 perspective surface view & Medium/High presets).
 *  3. `DefaultRenderingPipeline` bringing calibrated HDR Soft Bloom (lanterns, casino marquees,
 *     Moloch flames, plasma arcs, ocean glints), subtle 2K-detail Sharpen, and clean FXAA.
 *  4. `CascadedShadowGenerator` (3 stabilized cascades) on WebGL2 so close-up architectural details
 *     and distant headlands alike receive crisp directional shadows without swimming edges.
 *
 * Strictly NullEngine-safe and zero-leak verified on preset toggles and `dispose()`.
 */
import {
  Camera,
  CascadedShadowGenerator,
  Color3,
  Constants,
  DefaultRenderingPipeline,
  FresnelParameters,
  RawCubeTexture,
  SSAO2RenderingPipeline,
  ShadowGenerator,
  StandardMaterial,
  Texture,
  Vector3,
  type AbstractEngine,
  type DirectionalLight,
  type Scene,
} from './babylon.ts';
import type { Layer } from './content';
import type { GraphicsSettings } from './graphics';

function isNullEngine(engine: AbstractEngine | undefined): boolean {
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
 * Zero network requests, instant startup, works cleanly across WebGL2 & NullEngine.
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

export class IslandLightingPipeline {
  readonly ibl: RawCubeTexture | null;
  private ssao?: SSAO2RenderingPipeline;
  private post?: DefaultRenderingPipeline;
  private ssaoQuality: 'off' | 'medium' | 'high' = 'off';
  private graphics: GraphicsSettings | null = null;
  private layer: Layer = 'surface';
  private daylight = 1;
  private storm = 0;
  private disposed = false;

  constructor(
    private scene: Scene,
    private camera: Camera,
    private engine: AbstractEngine,
  ) {
    this.ibl = createMediterraneanIBL(scene, engine);
    if (this.ibl) {
      scene.environmentTexture = this.ibl;
      scene.environmentIntensity = 0.55;
    }
  }

  /** Whether DefaultRenderingPipeline currently owns FXAA for this renderer. */
  get handlesFxaa(): boolean {
    return !!this.post;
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

    if (!supportsWebGL2Pipelines(this.engine)) return;

    this.syncPostPipeline(settings);
    this.syncSsaoPipeline(settings);
    this.syncEnvironment();
  }

  setState(layer: Layer, daylight: number, storm: number): void {
    if (this.disposed) return;
    const layerChanged = this.layer !== layer;
    this.layer = layer;
    this.daylight = daylight;
    this.storm = storm;
    if (layerChanged && this.graphics && supportsWebGL2Pipelines(this.engine)) {
      this.syncSsaoPipeline(this.graphics);
    }
    this.syncEnvironment();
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
        // Keep ACES tone mapping owned exclusively by scene.imageProcessingConfiguration
        p.imageProcessingEnabled = false;
        p.samples = 1;
        p.bloomThreshold = 0.78;
        p.bloomKernel = 48;
        p.bloomScale = 0.5;
        p.sharpen.edgeAmount = 0.14;
        p.sharpen.colorAmount = 1.0;
        this.post = p;
      } catch {
        this.post = undefined;
        return;
      }
    }
    this.post.fxaaEnabled = settings.antialiasing;
    this.post.bloomEnabled = settings.glow;
    this.post.sharpenEnabled = settings.shadows !== 'off';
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

  private syncEnvironment(): void {
    const surface = this.layer === 'surface';
    const dusk = Math.max(0, Math.min(1, 1 - this.daylight));
    const stormDim = 1 - this.storm * 0.34;
    this.scene.environmentIntensity = surface
      ? (0.24 + this.daylight * 0.38) * stormDim
      : 0.26;
    if (this.ibl) {
      this.ibl.level = surface
        ? (0.11 + this.daylight * 0.16) * stormDim
        : 0.10;
    }

    if (this.post) {
      // Subtle sun glint bloom by day; rich warm golden lantern & Moloch flame bloom at night/underground
      this.post.bloomWeight = surface
        ? 0.17 + dusk * 0.23 + this.storm * 0.05
        : 0.30;
      this.post.bloomThreshold = surface ? 0.78 - dusk * 0.08 : 0.66;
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
    if (this.ibl) {
      if (this.scene.environmentTexture === this.ibl) {
        this.scene.environmentTexture = null;
      }
      this.ibl.dispose();
    }
  }
}
