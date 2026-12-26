/**
 * Shared scene-scoped custom GPU GLSL ShaderMaterials for live building & shrine VFX.
 *
 * All shaders are strictly O(1) per frame via updateBuildingShaders(scene, time, daylight, storm, cameraPos)
 * and share a single compiled material instance per visual variant across the entire island.
 * Zero GPU leaks: automatically disposed when scene.onDisposeObservable fires.
 */
import {
  Color3,
  Constants,
  ShaderMaterial,
  Vector3,
  type Scene,
} from './babylon.ts';

// ---------------------------------------------------------------------------
// 1. Volumetric Turbulent Fire Shader (Moloch Chest Furnace, Braziers, Torches, Candles)
// ---------------------------------------------------------------------------
const FIRE_VERT = `precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 worldViewProjection;
uniform float uTime;
uniform float uSpeed;
varying vec2 vUv;
varying float vSeed;

void main() {
  vUv = uv;
  vec3 worldOrigin = (world * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  vSeed = fract(sin(dot(worldOrigin.xz, vec2(12.9898, 78.233)) + worldOrigin.y * 3.17) * 43758.5453) * 19.0;
  vec3 p = position;
  float tip = pow(clamp(uv.y, 0.0, 1.0), 1.35);
  float t = uTime * uSpeed + vSeed;
  p.x += sin(t * 5.2 + uv.y * 4.5) * 0.075 * tip;
  p.z += cos(t * 4.4 + uv.y * 3.9 + 1.1) * 0.065 * tip;
  gl_Position = worldViewProjection * vec4(p, 1.0);
}`;

const FIRE_FRAG = `precision highp float;
varying vec2 vUv;
varying float vSeed;
uniform float uTime;
uniform float uSpeed;
uniform float uIntensity;
uniform vec3 uColorCore;
uniform vec3 uColorMid;
uniform vec3 uColorOuter;

float hash21(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.52;
  mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
  for (int i = 0; i < 4; i++) {
    v += a * vnoise(p);
    p = rot * p * 2.05 + vec2(1.3, -1.7);
    a *= 0.5;
  }
  return v;
}

void main() {
  float t = uTime * uSpeed + vSeed;
  vec2 uv = vUv;
  float cx = (uv.x - 0.5) * 2.0;

  // Domain-warped upward advection for organic flickering flame tongues
  vec2 warpCoord = vec2(cx * 1.45, uv.y * 2.35 - t * 1.35);
  float w1 = fbm(warpCoord);
  float w2 = fbm(vec2(cx * 2.4 + w1 * 0.9, uv.y * 3.6 - t * 2.15));

  // Teardrop silhouette narrows cleanly toward the flickering apex
  float widthProfile = mix(0.88, 0.14, pow(uv.y, 0.82));
  float lateral = abs(cx + (w1 - 0.5) * 0.68 * pow(uv.y, 0.65));
  float body = 1.0 - smoothstep(widthProfile * 0.25, widthProfile, lateral);

  // Soft base grounding + ragged licking tips
  float baseFade = smoothstep(0.0, 0.12, uv.y);
  float topCut = 1.0 - smoothstep(0.32, 0.98, uv.y + (0.52 - w2) * 0.58);
  float flame = clamp(body * baseFade * topCut * (0.72 + w2 * 0.85), 0.0, 1.0);

  // Flicker pulse
  float flicker = 0.88 + 0.12 * sin(t * 7.8) + 0.07 * cos(t * 13.4);
  float heat = clamp(flame * (1.28 - uv.y * 0.52) * flicker, 0.0, 1.0);

  vec3 col = mix(uColorOuter, uColorMid, smoothstep(0.14, 0.52, heat));
  col = mix(col, uColorCore, smoothstep(0.56, 0.88, heat));

  float alpha = smoothstep(0.06, 0.34, flame) * uIntensity;
  if (alpha < 0.015) discard;
  gl_FragColor = vec4(col * (1.05 + heat * 0.85) * alpha, alpha);
}`;

// ---------------------------------------------------------------------------
// 2. Occult Polar Aura / Arcane Vortex Shader (Cthulhu Halo, Dagon Bowl, Hall Pit)
// ---------------------------------------------------------------------------
const AURA_VERT = `precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 worldViewProjection;
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = worldViewProjection * vec4(position, 1.0);
}`;

const AURA_FRAG = `precision highp float;
varying vec2 vUv;
uniform float uTime;
uniform float uSpeed;
uniform float uIntensity;
uniform vec3 uColorCore;
uniform vec3 uColorMid;
uniform vec3 uColorOuter;

float hash21(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}

void main() {
  vec2 d = (vUv - 0.5) * 2.0;
  float r = length(d);
  if (r > 0.99) discard;

  float a = atan(d.y, d.x);
  float t = uTime * uSpeed;

  // 3-armed Lovecraftian triple-spiral energy filaments
  float spiralA = 0.5 + 0.5 * sin(a * 3.0 + r * 9.5 - t * 2.2);
  float spiralB = 0.5 + 0.5 * sin(a * 5.0 - r * 7.0 + t * 1.6);
  float n = vnoise(vec2(a * 2.5 + t * 0.6, r * 6.0 - t * 1.1));

  // Concentric runic halo rings with soft pulse
  float ringOuter = exp(-pow((r - 0.78) * 11.5, 2.0)) * (0.65 + 0.35 * sin(a * 12.0 + t * 2.8));
  float ringInner = exp(-pow((r - 0.44) * 10.0, 2.0)) * (0.60 + 0.40 * cos(a * 8.0 - t * 2.1));
  float centerGlow = exp(-r * r * 5.2) * (0.75 + 0.25 * sin(t * 3.1));

  float swirl = pow(spiralA * 0.62 + spiralB * 0.38, 1.7) * (0.45 + 0.55 * n);
  float edgeFade = smoothstep(0.99, 0.62, r);
  float energy = clamp((ringOuter * 0.95 + ringInner * 0.65 + swirl * 0.75 + centerGlow * 0.70) * edgeFade, 0.0, 1.0);

  vec3 col = mix(uColorOuter, uColorMid, smoothstep(0.15, 0.55, energy));
  col = mix(col, uColorCore, smoothstep(0.62, 0.92, energy));

  float alpha = smoothstep(0.05, 0.38, energy) * uIntensity;
  if (alpha < 0.015) discard;
  gl_FragColor = vec4(col * (1.15 + energy * 0.65) * alpha, alpha);
}`;

// ---------------------------------------------------------------------------
// 3. Electric High-Voltage Plasma Arc Shader (Power Generator Dynamo -> Insulators)
// ---------------------------------------------------------------------------
const PLASMA_VERT = `precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 worldViewProjection;
varying vec2 vUv;
varying float vSeed;
void main() {
  vUv = uv;
  vec3 worldOrigin = (world * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  vSeed = fract(sin(dot(worldOrigin.xyz, vec3(19.1, 47.7, 91.3))) * 43758.5453) * 31.0;
  gl_Position = worldViewProjection * vec4(position, 1.0);
}`;

const PLASMA_FRAG = `precision highp float;
varying vec2 vUv;
varying float vSeed;
uniform float uTime;
uniform float uStorm;
uniform float uIntensity;

float hash11(float p) {
  return fract(sin(p * 127.1 + 311.7) * 43758.5453123);
}

float noise1(float x) {
  float i = floor(x);
  float f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(hash11(i), hash11(i + 1.0), f);
}

void main() {
  float t = uTime * (1.0 + uStorm * 0.85) + vSeed;
  float burstPhase = floor(t * 2.4);
  float burstOn = step(0.32 - uStorm * 0.16, hash11(burstPhase + vSeed * 0.37));
  float flicker = 0.65 + 0.35 * sin(t * 42.0);

  // Pinched cleanly at both brass terminals (uv.x = 0 and uv.x = 1)
  float env = sin(clamp(vUv.x, 0.0, 1.0) * 3.14159265);
  float stepTime = floor(t * 18.0);
  float j1 = noise1(vUv.x * 9.5 + stepTime * 3.7) - 0.5;
  float j2 = noise1(vUv.x * 23.0 - stepTime * 6.3) - 0.5;
  float boltCenter = 0.5 + (j1 * 0.44 + j2 * 0.18) * env;

  float dist = abs(vUv.y - boltCenter);
  float core = exp(-dist * 28.0);
  float halo = exp(-dist * 7.5) * 0.55;

  // Secondary thinner hairline fork
  float bolt2 = 0.5 + (noise1(vUv.x * 13.0 + stepTime * 5.1 + 9.0) - 0.5) * 0.52 * env;
  float fork = exp(-abs(vUv.y - bolt2) * 34.0) * 0.55;

  float energy = (core + halo + fork) * smoothstep(0.0, 0.12, env) * (0.28 + 0.72 * burstOn) * flicker;
  vec3 col = mix(vec3(0.22, 0.58, 1.0), vec3(0.86, 0.98, 1.0), clamp(core + fork, 0.0, 1.0));
  float alpha = clamp(energy * uIntensity, 0.0, 1.0);
  if (alpha < 0.02) discard;
  gl_FragColor = vec4(col * (1.2 + core * 1.1) * alpha, alpha);
}`;

// ---------------------------------------------------------------------------
// 4. Churning Caustic Sump Water Shader (Pump Station Recessed Bronze Basin)
// ---------------------------------------------------------------------------
const SUMP_VERT = `precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 worldViewProjection;
uniform float uTime;
varying vec2 vUv;
void main() {
  vUv = uv;
  vec3 p = position;
  vec2 c = uv - 0.5;
  float r = length(c);
  p.y += sin(r * 20.0 - uTime * 4.2) * 0.014 * (1.0 - r);
  gl_Position = worldViewProjection * vec4(p, 1.0);
}`;

const SUMP_FRAG = `precision highp float;
varying vec2 vUv;
uniform float uTime;
uniform float uStorm;

float hash21(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}

void main() {
  vec2 c = (vUv - 0.5) * 2.0;
  float r = length(c);
  float a = atan(c.y, c.x);
  float t = uTime * (1.1 + uStorm * 0.65);

  // Swirling inward suction vortex coordinates
  float twist = a + (1.0 - clamp(r, 0.0, 1.0)) * 2.6 - t * 1.35;
  vec2 sw = vec2(cos(twist), sin(twist)) * r;

  float c1 = vnoise(sw * 4.5 + vec2(t * 0.55, -t * 0.42));
  float c2 = vnoise(sw * 8.2 - vec2(t * 0.72, t * 0.64) + c1 * 0.8);
  float caustic = pow(clamp(1.0 - abs(c1 - c2) * 2.2, 0.0, 1.0), 3.0);

  // Concentric churn ripples & white foam collar
  float ring = 0.5 + 0.5 * sin(r * 16.0 - t * 4.6 + c1 * 2.2);
  float foam = smoothstep(0.68, 0.94, caustic * 0.65 + ring * 0.45) * smoothstep(0.98, 0.25, r);

  vec3 deepTeal = vec3(0.03, 0.14, 0.19);
  vec3 shallowCyan = vec3(0.09, 0.38, 0.44);
  vec3 causticCol = vec3(0.45, 0.88, 0.92);
  vec3 col = mix(deepTeal, shallowCyan, 0.35 + 0.65 * clamp(1.0 - r * 0.65, 0.0, 1.0));
  col += causticCol * caustic * 0.42;
  col = mix(col, vec3(0.84, 0.96, 0.98), foam * 0.62);

  // Subtle recessed basin vignette at rim
  col *= mix(1.0, 0.58, smoothstep(0.75, 1.0, r));
  gl_FragColor = vec4(col, 0.90);
}`;

// ---------------------------------------------------------------------------
// 5. Volumetric Spotlight / Lamp Cone Shader (Open-Air Stage, Occult Archive)
// ---------------------------------------------------------------------------
const BEAM_VERT = `precision highp float;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 worldViewProjection;
varying vec2 vUv;
varying vec3 vWorldPos;
varying vec3 vWorldNormal;

void main() {
  vUv = uv;
  vec4 wp = world * vec4(position, 1.0);
  vWorldPos = wp.xyz;
  vWorldNormal = normalize((world * vec4(normal, 0.0)).xyz);
  gl_Position = worldViewProjection * vec4(position, 1.0);
}`;

const BEAM_FRAG = `precision highp float;
varying vec2 vUv;
varying vec3 vWorldPos;
varying vec3 vWorldNormal;
uniform float uTime;
uniform float uIntensity;
uniform vec3 uCameraPos;
uniform vec3 uColorCore;

float hash21(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

void main() {
  // Cone UV: vUv.y = 1 near lamp apex, 0 at floor base
  float along = clamp(vUv.y, 0.0, 1.0);
  float fadeDown = pow(along, 1.45) * smoothstep(0.0, 0.14, along) * smoothstep(1.0, 0.88, along);

  // Soft Fresnel edge falloff so cone silhouette never looks polygonal
  vec3 viewDir = normalize(uCameraPos - vWorldPos);
  float facing = abs(dot(normalize(vWorldNormal), viewDir));
  float softEdge = pow(clamp(facing, 0.0, 1.0), 1.45);

  // Subtle drifting air-mote shimmer
  float shimmer = 0.86 + 0.14 * sin(vUv.x * 18.85 + uTime * 1.4 + vUv.y * 6.0);
  float alpha = fadeDown * softEdge * shimmer * uIntensity;
  if (alpha < 0.008) discard;
  gl_FragColor = vec4(uColorCore * alpha, alpha);
}`;

// ---------------------------------------------------------------------------
// 6. Expanding Wireless Radio Transmission Pulse Shader (Press Center Mast)
// ---------------------------------------------------------------------------
const RADIO_FRAG = `precision highp float;
varying vec2 vUv;
uniform float uTime;
uniform float uIntensity;
uniform vec3 uColorCore;

void main() {
  vec2 d = (vUv - 0.5) * 2.0;
  float r = length(d);
  if (r > 0.99 || r < 0.06) discard;

  float wave = fract(r * 2.6 - uTime * 0.78);
  float crest = exp(-pow((wave - 0.82) * 11.0, 2.0));
  float outerFade = smoothstep(0.99, 0.25, r) * smoothstep(0.06, 0.18, r);
  float alpha = crest * outerFade * uIntensity;
  if (alpha < 0.012) discard;
  gl_FragColor = vec4(uColorCore * (1.15 + crest * 0.5) * alpha, alpha);
}`;

// ---------------------------------------------------------------------------
// 7. Gentle Coastal Tidewater & Basin Ripple Shader (Pier, Beach Cove, Water Basin)
// ---------------------------------------------------------------------------
const RIPPLE_FRAG = `precision highp float;
varying vec2 vUv;
uniform float uTime;
uniform float uStorm;
uniform float uDaylight;

float hash21(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}

void main() {
  vec2 d = (vUv - 0.5) * 2.0;
  float edgeFade = smoothstep(1.0, 0.72, max(abs(d.x), abs(d.y)));
  if (edgeFade < 0.02) discard;

  float t = uTime * (0.95 + uStorm * 0.75);
  float n1 = vnoise(vUv * 7.5 + vec2(t * 0.42, -t * 0.35));
  float n2 = vnoise(vUv * 13.0 - vec2(t * 0.55, t * 0.48) + n1 * 0.6);
  float caustic = pow(clamp(1.0 - abs(n1 - n2) * 2.4, 0.0, 1.0), 3.0);
  float wave = 0.5 + 0.5 * sin((vUv.y * 14.0 + n1 * 2.2) - t * 2.6);
  float foam = smoothstep(0.66, 0.94, caustic * 0.65 + wave * 0.45);

  vec3 dayTint = mix(vec3(0.10, 0.52, 0.58), vec3(0.76, 0.95, 0.96), foam);
  vec3 nightTint = mix(vec3(0.05, 0.16, 0.28), vec3(0.32, 0.58, 0.72), foam);
  vec3 col = mix(nightTint, dayTint, 0.25 + 0.75 * uDaylight);
  float alpha = (0.28 + foam * 0.42) * edgeFade;
  gl_FragColor = vec4(col * alpha, alpha);
}`;

// ---------------------------------------------------------------------------
// Scene-Scoped Shared Shader Bank
// ---------------------------------------------------------------------------
export interface BuildingShaderBank {
  fireInferno: ShaderMaterial;
  fireEmerald: ShaderMaterial;
  fireAbyssCyan: ShaderMaterial;
  auraEmerald: ShaderMaterial;
  auraCyan: ShaderMaterial;
  auraHallVortex: ShaderMaterial;
  auraGold: ShaderMaterial;
  plasmaArc: ShaderMaterial;
  sumpWater: ShaderMaterial;
  surfRipple: ShaderMaterial;
  spotlightGold: ShaderMaterial;
  lampConeEmerald: ShaderMaterial;
  radioWave: ShaderMaterial;
  all: ShaderMaterial[];
  dispose: () => void;
}

const banks = new WeakMap<Scene, BuildingShaderBank>();

function makeFireMat(
  name: string,
  scene: Scene,
  core: string,
  mid: string,
  outer: string,
  speed: number,
  intensity: number,
): ShaderMaterial {
  const mat = new ShaderMaterial(
    name,
    scene,
    { vertexSource: FIRE_VERT, fragmentSource: FIRE_FRAG },
    {
      attributes: ['position', 'uv'],
      uniforms: [
        'world',
        'worldViewProjection',
        'uTime',
        'uSpeed',
        'uIntensity',
        'uColorCore',
        'uColorMid',
        'uColorOuter',
      ],
      needAlphaBlending: true,
    },
  );
  mat.backFaceCulling = false;
  mat.disableDepthWrite = true;
  mat.alphaMode = Constants.ALPHA_ADD;
  mat.setFloat('uTime', 0);
  mat.setFloat('uSpeed', speed);
  mat.setFloat('uIntensity', intensity);
  mat.setColor3('uColorCore', Color3.FromHexString(core));
  mat.setColor3('uColorMid', Color3.FromHexString(mid));
  mat.setColor3('uColorOuter', Color3.FromHexString(outer));
  return mat;
}

function makeAuraMat(
  name: string,
  scene: Scene,
  core: string,
  mid: string,
  outer: string,
  speed: number,
  intensity: number,
): ShaderMaterial {
  const mat = new ShaderMaterial(
    name,
    scene,
    { vertexSource: AURA_VERT, fragmentSource: AURA_FRAG },
    {
      attributes: ['position', 'uv'],
      uniforms: [
        'worldViewProjection',
        'uTime',
        'uSpeed',
        'uIntensity',
        'uColorCore',
        'uColorMid',
        'uColorOuter',
      ],
      needAlphaBlending: true,
    },
  );
  mat.backFaceCulling = false;
  mat.disableDepthWrite = true;
  mat.alphaMode = Constants.ALPHA_ADD;
  mat.setFloat('uTime', 0);
  mat.setFloat('uSpeed', speed);
  mat.setFloat('uIntensity', intensity);
  mat.setColor3('uColorCore', Color3.FromHexString(core));
  mat.setColor3('uColorMid', Color3.FromHexString(mid));
  mat.setColor3('uColorOuter', Color3.FromHexString(outer));
  return mat;
}

function makeBeamMat(
  name: string,
  scene: Scene,
  colorHex: string,
  intensity: number,
): ShaderMaterial {
  const mat = new ShaderMaterial(
    name,
    scene,
    { vertexSource: BEAM_VERT, fragmentSource: BEAM_FRAG },
    {
      attributes: ['position', 'normal', 'uv'],
      uniforms: [
        'world',
        'worldViewProjection',
        'uTime',
        'uIntensity',
        'uCameraPos',
        'uColorCore',
      ],
      needAlphaBlending: true,
    },
  );
  mat.backFaceCulling = false;
  mat.disableDepthWrite = true;
  mat.alphaMode = Constants.ALPHA_ADD;
  mat.setFloat('uTime', 0);
  mat.setFloat('uIntensity', intensity);
  mat.setVector3('uCameraPos', new Vector3(0, 12, -16));
  mat.setColor3('uColorCore', Color3.FromHexString(colorHex));
  return mat;
}

export function getBuildingShaderBank(scene: Scene): BuildingShaderBank {
  const existing = banks.get(scene);
  if (existing) return existing;

  const fireInferno = makeFireMat(
    'sh-fire-inferno',
    scene,
    '#fff6d6',
    '#ff881a',
    '#b81d08',
    1.18,
    0.96,
  );
  const fireEmerald = makeFireMat(
    'sh-fire-emerald',
    scene,
    '#d8ffe8',
    '#28e688',
    '#0a5e3b',
    0.94,
    0.92,
  );
  const fireAbyssCyan = makeFireMat(
    'sh-fire-abyss-cyan',
    scene,
    '#e0ffff',
    '#24d8e8',
    '#0b4d6e',
    1.02,
    0.92,
  );

  const auraEmerald = makeAuraMat(
    'sh-aura-emerald',
    scene,
    '#ccffe4',
    '#2ad67d',
    '#0d4f38',
    0.72,
    0.76,
  );
  const auraCyan = makeAuraMat(
    'sh-aura-cyan',
    scene,
    '#d6ffff',
    '#29d4ea',
    '#0d466b',
    0.85,
    0.82,
  );
  const auraHallVortex = makeAuraMat(
    'sh-aura-hall-vortex',
    scene,
    '#f2d6ff',
    '#9d4edd',
    '#321259',
    0.58,
    0.66,
  );
  const auraGold = makeAuraMat(
    'sh-aura-gold',
    scene,
    '#fff8dc',
    '#e8b954',
    '#7a4e16',
    0.52,
    0.58,
  );

  const plasmaArc = new ShaderMaterial(
    'sh-plasma-arc',
    scene,
    { vertexSource: PLASMA_VERT, fragmentSource: PLASMA_FRAG },
    {
      attributes: ['position', 'uv'],
      uniforms: [
        'world',
        'worldViewProjection',
        'uTime',
        'uStorm',
        'uIntensity',
      ],
      needAlphaBlending: true,
    },
  );
  plasmaArc.backFaceCulling = false;
  plasmaArc.disableDepthWrite = true;
  plasmaArc.alphaMode = Constants.ALPHA_ADD;
  plasmaArc.setFloat('uTime', 0);
  plasmaArc.setFloat('uStorm', 0);
  plasmaArc.setFloat('uIntensity', 0.95);

  const sumpWater = new ShaderMaterial(
    'sh-sump-water',
    scene,
    { vertexSource: SUMP_VERT, fragmentSource: SUMP_FRAG },
    {
      attributes: ['position', 'uv'],
      uniforms: ['worldViewProjection', 'uTime', 'uStorm'],
      needAlphaBlending: true,
    },
  );
  sumpWater.backFaceCulling = false;
  sumpWater.alphaMode = Constants.ALPHA_COMBINE;
  sumpWater.setFloat('uTime', 0);
  sumpWater.setFloat('uStorm', 0);

  const surfRipple = new ShaderMaterial(
    'sh-surf-ripple',
    scene,
    { vertexSource: AURA_VERT, fragmentSource: RIPPLE_FRAG },
    {
      attributes: ['position', 'uv'],
      uniforms: ['worldViewProjection', 'uTime', 'uStorm', 'uDaylight'],
      needAlphaBlending: true,
    },
  );
  surfRipple.backFaceCulling = false;
  surfRipple.disableDepthWrite = true;
  surfRipple.alphaMode = Constants.ALPHA_ADD;
  surfRipple.setFloat('uTime', 0);
  surfRipple.setFloat('uStorm', 0);
  surfRipple.setFloat('uDaylight', 1);

  const spotlightGold = makeBeamMat('sh-spotlight-gold', scene, '#ffe4a3', 0.34);
  const lampConeEmerald = makeBeamMat('sh-lamp-cone-emerald', scene, '#52f09c', 0.32);

  const radioWave = new ShaderMaterial(
    'sh-radio-wave',
    scene,
    { vertexSource: AURA_VERT, fragmentSource: RADIO_FRAG },
    {
      attributes: ['position', 'uv'],
      uniforms: ['worldViewProjection', 'uTime', 'uIntensity', 'uColorCore'],
      needAlphaBlending: true,
    },
  );
  radioWave.backFaceCulling = false;
  radioWave.disableDepthWrite = true;
  radioWave.alphaMode = Constants.ALPHA_ADD;
  radioWave.setFloat('uTime', 0);
  radioWave.setFloat('uIntensity', 0.68);
  radioWave.setColor3('uColorCore', Color3.FromHexString('#ffba52'));

  const all = [
    fireInferno,
    fireEmerald,
    fireAbyssCyan,
    auraEmerald,
    auraCyan,
    auraHallVortex,
    auraGold,
    plasmaArc,
    sumpWater,
    surfRipple,
    spotlightGold,
    lampConeEmerald,
    radioWave,
  ];

  let disposed = false;
  const dispose = () => {
    if (disposed) return;
    disposed = true;
    banks.delete(scene);
    for (const mat of all) {
      if (!scene.isDisposed) mat.dispose();
    }
  };

  scene.onDisposeObservable.addOnce(dispose);

  const bank: BuildingShaderBank = {
    fireInferno,
    fireEmerald,
    fireAbyssCyan,
    auraEmerald,
    auraCyan,
    auraHallVortex,
    auraGold,
    plasmaArc,
    sumpWater,
    surfRipple,
    spotlightGold,
    lampConeEmerald,
    radioWave,
    all,
    dispose,
  };
  banks.set(scene, bank);
  return bank;
}

/** O(1) per-frame uniform broadcast across all shared building VFX shaders in the scene. */
export function updateBuildingShaders(
  scene: Scene,
  time: number,
  daylight: number,
  storm: number,
  cameraPos?: Vector3,
): void {
  const bank = banks.get(scene);
  if (!bank) return;
  const dusk = Math.max(0, Math.min(1, 1 - daylight));
  bank.fireInferno.setFloat('uTime', time);
  bank.fireEmerald.setFloat('uTime', time);
  bank.fireAbyssCyan.setFloat('uTime', time);
  bank.auraEmerald.setFloat('uTime', time);
  bank.auraCyan.setFloat('uTime', time);
  bank.auraHallVortex.setFloat('uTime', time);
  bank.auraGold.setFloat('uTime', time);
  bank.auraGold.setFloat('uIntensity', 0.36 + dusk * 0.42);
  bank.plasmaArc.setFloat('uTime', time);
  bank.plasmaArc.setFloat('uStorm', storm);
  bank.sumpWater.setFloat('uTime', time);
  bank.sumpWater.setFloat('uStorm', storm);
  bank.surfRipple.setFloat('uTime', time);
  bank.surfRipple.setFloat('uStorm', storm);
  bank.surfRipple.setFloat('uDaylight', daylight);
  bank.spotlightGold.setFloat('uTime', time);
  bank.spotlightGold.setFloat('uIntensity', 0.20 + dusk * 0.34);
  bank.lampConeEmerald.setFloat('uTime', time);
  bank.radioWave.setFloat('uTime', time);
  bank.radioWave.setFloat('uIntensity', 0.56 + dusk * 0.28 + storm * 0.14);
  if (cameraPos) {
    bank.spotlightGold.setVector3('uCameraPos', cameraPos);
    bank.lampConeEmerald.setVector3('uCameraPos', cameraPos);
  }
}

export function disposeBuildingShaderBank(scene: Scene): void {
  banks.get(scene)?.dispose();
}
