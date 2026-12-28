import {
  Color3,
  MaterialPluginBase,
  StandardMaterial,
  Texture,
  type AbstractEngine,
  type MaterialDefines,
  type Scene,
  type SubMesh,
  type UniformBuffer,
} from './babylon.ts';

/**
 * Multi-biome world-space Cycles PBR splat plugin attached to the island's StandardMaterial.
 * Preserves 100% native Babylon.js directional shadows, point lamps, ACES tone mapping, and fog
 * while replacing flat vertex-tinted turf with seamless Cycles-baked Mediterranean grass,
 * weathered coastal limestone cliffs, and wind-rippled wet/dry beach sand.
 */
export class IslandTerrainPlugin extends MaterialPluginBase {
  private meadowAlbedo: Texture | null = null;
  private meadowNormal: Texture | null = null;
  private cliffAlbedo: Texture | null = null;
  private cliffNormal: Texture | null = null;
  private sandAlbedo: Texture | null = null;
  private sandNormal: Texture | null = null;
  private enabled = false;
  private cloudTime = 0;
  private cloudDaylight = 1;
  private cloudStorm = 0;

  constructor(material: StandardMaterial, scene: Scene) {
    super(material, 'IslandTerrainPBR', 200, { ISLAND_TERRAIN_PBR: false });
    if (typeof window !== 'undefined' && typeof fetch === 'function') {
      const load = (url: string) => {
        const tex = new Texture(url, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
        tex.wrapU = Texture.WRAP_ADDRESSMODE;
        tex.wrapV = Texture.WRAP_ADDRESSMODE;
        tex.anisotropicFilteringLevel = 4;
        return tex;
      };
      this.meadowAlbedo = load('/art/surface/meadow-albedo.webp');
      this.meadowNormal = load('/art/surface/meadow-normal.webp');
      this.cliffAlbedo = load('/art/surface/cliff-albedo.webp');
      this.cliffNormal = load('/art/surface/cliff-normal.webp');
      this.sandAlbedo = load('/art/surface/sand-albedo.webp');
      this.sandNormal = load('/art/surface/sand-normal.webp');
      this.enabled = true;
      this._enable(true);
    }
  }

  override getClassName(): string {
    return 'IslandTerrainPlugin';
  }

  override prepareDefines(defines: MaterialDefines): void {
    defines['ISLAND_TERRAIN_PBR'] = this.enabled;
  }

  override getSamplers(samplers: string[]): void {
    samplers.push(
      'uMeadowAlb',
      'uMeadowNrm',
      'uCliffAlb',
      'uCliffNrm',
      'uSandAlb',
      'uSandNrm',
    );
  }

  override getUniforms() {
    return {
      ubo: [
        { name: 'uSurfaceReady', size: 1, type: 'float' },
        { name: 'uCloudTime', size: 1, type: 'float' },
        { name: 'uCloudDaylight', size: 1, type: 'float' },
        { name: 'uCloudStorm', size: 1, type: 'float' },
      ],
      fragment: `
        #ifdef ISLAND_TERRAIN_PBR
          uniform float uSurfaceReady;
          uniform float uCloudTime;
          uniform float uCloudDaylight;
          uniform float uCloudStorm;
        #endif
      `,
    };
  }

  setAtmosphere(time: number, daylight: number, storm: number): void {
    this.cloudTime = time;
    this.cloudDaylight = daylight;
    this.cloudStorm = storm;
  }

  override bindForSubMesh(
    uniformBuffer: UniformBuffer,
    _scene: Scene,
    _engine: AbstractEngine,
    subMesh: SubMesh,
  ): void {
    if (!this.enabled) return;
    const ready =
      !!this.meadowAlbedo?.isReady() &&
      !!this.meadowNormal?.isReady() &&
      !!this.cliffAlbedo?.isReady() &&
      !!this.cliffNormal?.isReady() &&
      !!this.sandAlbedo?.isReady() &&
      !!this.sandNormal?.isReady();
    uniformBuffer.updateFloat('uSurfaceReady', ready ? 1.0 : 0.0);
    uniformBuffer.updateFloat('uCloudTime', this.cloudTime);
    uniformBuffer.updateFloat('uCloudDaylight', this.cloudDaylight);
    uniformBuffer.updateFloat('uCloudStorm', this.cloudStorm);
    const effect = subMesh.effect;
    if (effect && ready) {
      effect.setTexture('uMeadowAlb', this.meadowAlbedo);
      effect.setTexture('uMeadowNrm', this.meadowNormal);
      effect.setTexture('uCliffAlb', this.cliffAlbedo);
      effect.setTexture('uCliffNrm', this.cliffNormal);
      effect.setTexture('uSandAlb', this.sandAlbedo);
      effect.setTexture('uSandNrm', this.sandNormal);
    }
  }

  override getCustomCode(shaderType: string) {
    if (shaderType !== 'fragment') return null;
    return {
      CUSTOM_FRAGMENT_DEFINITIONS: `
        #ifdef ISLAND_TERRAIN_PBR
          uniform sampler2D uMeadowAlb;
          uniform sampler2D uMeadowNrm;
          uniform sampler2D uCliffAlb;
          uniform sampler2D uCliffNrm;
          uniform sampler2D uSandAlb;
          uniform sampler2D uSandNrm;

          float islHash(vec2 p) {
            return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
          }
          float islNoise(vec2 p) {
            vec2 i = floor(p);
            vec2 f = fract(p);
            f = f * f * (3.0 - 2.0 * f);
            return mix(
              mix(islHash(i), islHash(i + vec2(1.0, 0.0)), f.x),
              mix(islHash(i + vec2(0.0, 1.0)), islHash(i + vec2(1.0, 1.0)), f.x),
              f.y
            );
          }
          float islFbm(vec2 p) {
            float v = 0.0;
            float a = 0.5;
            mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
            for (int i = 0; i < 3; i++) {
              v += a * islNoise(p);
              p = rot * p * 2.04 + vec2(3.1, -2.3);
              a *= 0.5;
            }
            return v;
          }
        #endif
      `,
      CUSTOM_FRAGMENT_UPDATE_DIFFUSE: `
        #ifdef ISLAND_TERRAIN_PBR
          if (uSurfaceReady > 0.5) {
            vec2 wp = vPositionW.xz;
            float h = vPositionW.y;
            vec3 geomN = normalize(vNormalW);
            float slope = 1.0 - clamp(geomN.y, 0.0, 1.0);

            // Multi-scale anti-tiling organic domain breakup
            float macroA = islFbm(wp * 0.075);
            float macroB = islFbm(wp * 0.19 + vec2(11.4, -7.8));
            float cragMask = islFbm(wp * 0.14 + vec2(macroA * 1.4, -macroA * 1.1));

            // World-space dual-frequency sampling eliminates any repeating grid artifacts
            vec2 uvM1 = wp / 7.2;
            vec2 uvM2 = wp / 16.5 + vec2(0.37, -0.29);
            vec2 uvC1 = wp / 6.4;
            vec2 uvC2 = wp / 13.8 + vec2(-0.24, 0.41);
            vec2 uvS1 = wp / 6.0;

            vec3 mAlb = mix(texture2D(uMeadowAlb, uvM1).rgb, texture2D(uMeadowAlb, uvM2).rgb, 0.38);
            vec3 cAlb = mix(texture2D(uCliffAlb, uvC1).rgb, texture2D(uCliffAlb, uvC2).rgb, 0.36);
            vec3 sAlbRaw = mix(texture2D(uSandAlb, uvS1).rgb, texture2D(uSandAlb, wp / 13.5 + vec2(0.41, -0.33)).rgb, 0.5);
            // Soften directional sand ripples so coves read as smooth sunlit Mediterranean sand
            vec3 sAlb = mix(vec3(0.84, 0.76, 0.58), sAlbRaw, 0.52);

            // StandardMaterial operates directly in sRGB lighting space (matching road & building textures)
            // Lift Mediterranean coastal meadow into sunlit olive-sage + golden hillside clearings
            mAlb = mAlb * 1.16 + vec3(0.04, 0.055, 0.02);
            vec3 dryWarm = vec3(0.68, 0.65, 0.40);
            vec3 lushOlive = vec3(0.28, 0.40, 0.19);
            mAlb = mix(mAlb, dryWarm, smoothstep(0.42, 0.78, macroB) * 0.42);
            mAlb = mix(mAlb, lushOlive, smoothstep(0.32, 0.10, macroA) * 0.30);

            // Bright sunlit weathered Mediterranean limestone outcrops on slopes & hills
            cAlb = (cAlb * 1.18 + vec3(0.05, 0.045, 0.035)) * mix(0.88, 1.14, macroB);

            // Per-pixel biome splat weights: Beach Sand -> Coastal Meadow -> Limestone Cliff Outcrops
            float sandVertexHint = smoothstep(0.02, 0.15, baseColor.r - baseColor.g * 0.78);
            float lowShore = 1.0 - smoothstep(0.22, 0.68, h + (macroB - 0.5) * 0.24);
            float sandW = clamp(max(lowShore, sandVertexHint * (1.0 - smoothstep(0.50, 1.05, h))), 0.0, 1.0);

            // Subtle damp darkened shoreline sand right along the water foam lip
            float wetSand = (1.0 - smoothstep(0.02, 0.24, h + (macroB - 0.5) * 0.06)) * sandW;
            sAlb *= mix(1.0, 0.72, wetSand);

            // Limestone cliff strata emerges naturally on steeper hills, ridges & rocky headlands
            float slopeRock = smoothstep(0.035, 0.15, slope + (cragMask - 0.5) * 0.055);
            float hillCrag = smoothstep(0.95, 2.35, h) * smoothstep(0.30, 0.65, cragMask);
            float cliffW = clamp(max(slopeRock, hillCrag * 0.90), 0.0, 1.0);
            cliffW *= (1.0 - sandW * (1.0 - smoothstep(0.10, 0.22, slope)));

            vec3 landCol = mix(mAlb, cAlb, cliffW);
            vec3 splatCol = mix(landCol, sAlb, sandW * (1.0 - cliffW * 0.65));

            // Natural macro sunlight & drifting Mediterranean cloud shadows across terrain
            vec2 cloudUv = wp * 0.017 + vec2(uCloudTime * 0.014, uCloudTime * 0.0085);
            float cloudCover = islFbm(cloudUv + vec2(islFbm(cloudUv * 1.6) * 0.55, -0.35));
            float cloudShadow = smoothstep(0.52 - uCloudStorm * 0.16, 0.80 - uCloudStorm * 0.12, cloudCover);
            float cloudDim = mix(1.0, 1.0 - (0.19 + uCloudStorm * 0.14) * uCloudDaylight, cloudShadow);

            // Dynamic rain wetness during coastal storms: dampened albedo + glossy rain-puddle patches
            float rainPuddle = smoothstep(0.54, 0.80, islFbm(wp * 0.21 + vec2(macroA * 1.1, -macroB * 0.9))) * (1.0 - smoothstep(0.14, 0.34, slope));
            float stormWet = uCloudStorm * (0.14 + rainPuddle * 0.16);
            vec3 finalCol = splatCol * (0.94 + 0.14 * macroA) * cloudDim * (1.0 - stormWet);
            // Cool sky-bounced puddle reflection sheen on flat rain-slick terrain during storms
            float puddleGlint = rainPuddle * uCloudStorm * (0.12 + 0.20 * uCloudDaylight);
            finalCol += vec3(0.28, 0.36, 0.44) * puddleGlint;
            baseColor.rgb = finalCol;

            // Blend tangent-space normals into world normalW via Gram-Schmidt tangent frame
            vec3 mN = texture2D(uMeadowNrm, uvM1).xyz * 2.0 - 1.0;
            vec3 cN = texture2D(uCliffNrm, uvC1).xyz * 2.0 - 1.0;
            vec3 sN = texture2D(uSandNrm, uvS1).xyz * 2.0 - 1.0;
            vec3 blendedN = mix(mix(mN, cN, cliffW), sN, sandW * (1.0 - cliffW * 0.65));
            float nStrength = mix(mix(0.42, 0.92, cliffW), 0.22, sandW) * (1.0 - rainPuddle * uCloudStorm * 0.72);

            vec3 T = normalize(vec3(1.0, 0.0, 0.0) - geomN * geomN.x);
            vec3 B = normalize(cross(geomN, T));
            normalW = normalize(geomN + (T * blendedN.x + B * blendedN.y) * nStrength);
          }
        #endif
      `,
      CUSTOM_FRAGMENT_BEFORE_LIGHTS: `
        #ifdef ISLAND_TERRAIN_PBR
          if (uSurfaceReady > 0.5) {
            // Subtle glossy sheen on wet shoreline sand & rain-soaked storm surfaces
            float wetLip = 1.0 - smoothstep(0.05, 0.26, vPositionW.y);
            baseAmbientColor *= mix(1.0, 0.94, wetLip);
          }
        #endif
      `,
    };
  }

  override dispose(): void {
    this.meadowAlbedo?.dispose();
    this.meadowNormal?.dispose();
    this.cliffAlbedo?.dispose();
    this.cliffNormal?.dispose();
    this.sandAlbedo?.dispose();
    this.sandNormal?.dispose();
    this.meadowAlbedo = null;
    this.meadowNormal = null;
    this.cliffAlbedo = null;
    this.cliffNormal = null;
    this.sandAlbedo = null;
    this.sandNormal = null;
  }
}

/**
 * Shared seamless Cycles-baked Mediterranean limestone flagstone material for resort paths.
 * Uses world-space UV mapping on each road tile so intersections and curves align seamlessly.
 */
export function createMediterraneanRoadMaterial(scene: Scene): {
  material: StandardMaterial;
  setWetness: (storm: number) => void;
  dispose: () => void;
} {
  const dryDiffuse = Color3.FromHexString('#dfd6c2');
  const wetDiffuse = Color3.FromHexString('#a39f9a');
  const drySpec = new Color3(0.06, 0.055, 0.048);
  const wetSpec = new Color3(0.44, 0.48, 0.54);

  const mat = new StandardMaterial('island-road-mat', scene);
  mat.diffuseColor = dryDiffuse.clone();
  mat.specularColor = drySpec.clone();
  mat.specularPower = 36;
  mat.maxSimultaneousLights = 8;

  let albedo: Texture | null = null;
  let normal: Texture | null = null;
  if (typeof window !== 'undefined' && typeof fetch === 'function') {
    albedo = new Texture(
      '/art/surface/road-albedo.webp',
      scene,
      false,
      true,
      Texture.TRILINEAR_SAMPLINGMODE,
    );
    normal = new Texture(
      '/art/surface/road-normal.webp',
      scene,
      false,
      true,
      Texture.TRILINEAR_SAMPLINGMODE,
    );
    for (const tex of [albedo, normal]) {
      tex.wrapU = Texture.WRAP_ADDRESSMODE;
      tex.wrapV = Texture.WRAP_ADDRESSMODE;
      tex.anisotropicFilteringLevel = 4;
    }
    mat.diffuseTexture = albedo;
    mat.bumpTexture = normal;
    mat.bumpTexture.level = 0.85;
  }

  let lastWet = -1;
  const setWetness = (storm: number) => {
    const w = Math.max(0, Math.min(1, storm));
    if (Math.abs(w - lastWet) < 0.01) return;
    lastWet = w;
    Color3.LerpToRef(dryDiffuse, wetDiffuse, w, mat.diffuseColor);
    Color3.LerpToRef(drySpec, wetSpec, w, mat.specularColor);
    mat.specularPower = 36 + w * 56;
    if (mat.bumpTexture) mat.bumpTexture.level = 0.85 - w * 0.25;
  };

  return {
    material: mat,
    setWetness,
    dispose: () => {
      albedo?.dispose();
      normal?.dispose();
      mat.dispose();
    },
  };
}
