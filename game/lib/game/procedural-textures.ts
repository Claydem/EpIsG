import { RawTexture, Texture, type Scene } from './babylon.ts';

export type MaterialSurface =
  | 'stucco'
  | 'terracotta'
  | 'wood'
  | 'stone'
  | 'marble'
  | 'basalt'
  | 'metal'
  | 'terrain'
  | 'foliage';

export interface SurfaceTextureSet {
  diffuse: RawTexture;
  bump: RawTexture;
}

const TAU = Math.PI * 2;

function fract(v: number) {
  return v - Math.floor(v);
}

/** Deterministic seamless 2D value noise tiled on [0, period). */
function hash2(ix: number, iy: number, period: number, seed: number) {
  const x = ((ix % period) + period) % period;
  const y = ((iy % period) + period) % period;
  return fract(Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453123);
}

function smooth(t: number) {
  return t * t * (3 - 2 * t);
}

function tileNoise(u: number, v: number, period: number, seed: number) {
  const fx = u * period;
  const fy = v * period;
  const ix = Math.floor(fx);
  const iy = Math.floor(fy);
  const tx = smooth(fx - ix);
  const ty = smooth(fy - iy);
  const a = hash2(ix, iy, period, seed);
  const b = hash2(ix + 1, iy, period, seed);
  const c = hash2(ix, iy + 1, period, seed);
  const d = hash2(ix + 1, iy + 1, period, seed);
  return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty;
}

function fbm(u: number, v: number, basePeriod: number, octaves: number, seed: number) {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let p = basePeriod;
  for (let i = 0; i < octaves; i++) {
    sum += tileNoise(u, v, p, seed + i * 19) * amp;
    norm += amp;
    amp *= 0.5;
    p *= 2;
  }
  return sum / norm;
}

function clampByte(n: number) {
  return Math.max(0, Math.min(255, Math.round(n)));
}

/** Convert a periodic scalar heightmap [0..1] into a tangent-space normal map RGBA buffer. */
function heightToNormal(height: Float32Array, size: number, strength: number): Uint8Array {
  const out = new Uint8Array(size * size * 4);
  const at = (x: number, y: number) =>
    height[(((y % size) + size) % size) * size + (((x % size) + size) % size)];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      // 3x3 Sobel kernel for smooth, anti-aliased tangent-space normals
      const tl = at(x - 1, y - 1);
      const t = at(x, y - 1);
      const tr = at(x + 1, y - 1);
      const l = at(x - 1, y);
      const r = at(x + 1, y);
      const bl = at(x - 1, y + 1);
      const b = at(x, y + 1);
      const br = at(x + 1, y + 1);
      const dx = (tr + 2 * r + br - (tl + 2 * l + bl)) * strength;
      const dy = (bl + 2 * b + br - (tl + 2 * t + tr)) * strength;
      const nx = -dx;
      const ny = -dy;
      const nz = 1;
      const invLen = 1 / Math.hypot(nx, ny, nz);
      const idx = (y * size + x) * 4;
      out[idx] = clampByte((nx * invLen * 0.5 + 0.5) * 255);
      out[idx + 1] = clampByte((ny * invLen * 0.5 + 0.5) * 255);
      out[idx + 2] = clampByte((nz * invLen * 0.5 + 0.5) * 255);
      out[idx + 3] = 255;
    }
  }
  return out;
}

function makeRaw(
  scene: Scene,
  data: Uint8Array,
  size: number,
  name: string,
  uScale: number,
  vScale: number,
) {
  const tex = RawTexture.CreateRGBATexture(
    data,
    size,
    size,
    scene,
    true,
    false,
    Texture.TRILINEAR_SAMPLINGMODE,
  );
  tex.name = name;
  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.WRAP_ADDRESSMODE;
  tex.uScale = uScale;
  tex.vScale = vScale;
  tex.anisotropicFilteringLevel = 4;
  return tex;
}

/**
 * Handcrafted, non-AI procedural surface textures + tangent-space normal maps.
 * Neutral high-key albedo multiplies cleanly with each material's diffuseColor while
 * bumpTexture adds genuine directional sunlight relief across every 3D face.
 */
export function buildSurfaceTextureSet(
  scene: Scene,
  surface: MaterialSurface,
  size = 192,
): SurfaceTextureSet {
  const albedo = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);
  let bumpStrength = 2.0;
  let uScale = 1.5;
  let vScale = 1.5;

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const i = y * size + x;
      let r = 240;
      let g = 240;
      let b = 238;
      let h = 0.5;

      if (surface === 'stucco') {
        // Hand-troweled Mediterranean lime plaster with subtle warm mineral flecks
        bumpStrength = 1.05;
        uScale = 1.8;
        vScale = 1.8;
        const broad = fbm(u, v, 4, 4, 11);
        const trowel = Math.sin(u * TAU * 3 + broad * 3.6) * 0.5 + 0.5;
        const grain = fbm(u, v, 24, 2, 37);
        const pit = Math.pow(tileNoise(u, v, 32, 83), 6) * 0.14;
        h = broad * 0.5 + trowel * 0.22 + grain * 0.28 - pit;
        const shade = 234 + (h - 0.5) * 22;
        r = shade + 2;
        g = shade + 1;
        b = shade - 2;
      } else if (surface === 'terracotta') {
        // Scalloped Spanish/Mediterranean clay barrel roof tiles with mortar channels
        bumpStrength = 3.4;
        uScale = 2.2;
        vScale = 2.2;
        const cols = 8;
        const rows = 5;
        const cu = u * cols;
        const rv = v * rows;
        const col = Math.floor(cu);
        const row = Math.floor(rv);
        const fx = fract(cu);
        const fy = fract(rv);
        const arch = Math.sin(fx * Math.PI);
        const overlap = smooth(Math.min(1, fy / 0.18));
        const tileVar = hash2(col, row, 16, 41);
        const grit = fbm(u, v, 16, 3, 53);
        const lipShadow = fy < 0.14 ? fy / 0.14 : 1;
        const channel = Math.pow(arch, 0.72);
        h = channel * 0.68 * overlap + grit * 0.14 + (1 - fy) * 0.18;
        const warm = 204 + channel * 34 + (tileVar - 0.5) * 28 + (grit - 0.5) * 18;
        const ao = 0.78 + 0.22 * lipShadow * (0.45 + 0.55 * arch);
        r = warm * ao + 6;
        g = warm * ao * 0.96;
        b = warm * ao * 0.91;
      } else if (surface === 'wood') {
        // Weathered coastal cedar & teak planking with grain, knots and nail seams
        bumpStrength = 2.4;
        uScale = 1.6;
        vScale = 1.6;
        const planks = 6;
        const pv = v * planks;
        const pRow = Math.floor(pv);
        const py = fract(pv);
        const stagger = hash2(pRow, 0, 16, 17) * 0.7;
        const px = fract(u * 2 + stagger);
        const pCol = Math.floor(u * 2 + stagger);
        const plankTone = hash2(pCol, pRow, 16, 29);
        const grooveY = py < 0.055 || py > 0.945 ? 0 : 1;
        const grooveX = px < 0.022 || px > 0.978 ? 0.25 : 1;
        const groove = Math.min(grooveY, grooveX);
        const warp = fbm(u, v, 6, 3, 61) * 0.35;
        const rings = Math.sin((py * 7 + warp * 9) * Math.PI) * 0.5 + 0.5;
        const fiber = tileNoise(u * 1, v * 8, 24, 71);
        h = groove * (0.58 + rings * 0.24 + fiber * 0.18);
        const shade = (198 + (plankTone - 0.5) * 32 + rings * 20 + (fiber - 0.5) * 16) * (0.68 + 0.32 * groove);
        r = shade + 4;
        g = shade;
        b = shade - 5;
      } else if (surface === 'stone') {
        // Hand-laid ashlar resort limestone flagstones with crisp beveled mortar joints
        bumpStrength = 2.1;
        uScale = 2.0;
        vScale = 2.0;
        const rows = 4;
        const rv = v * rows;
        const row = Math.floor(rv);
        const ry = fract(rv);
        const offset = (row % 2) * 0.5 + hash2(row, 1, 8, 13) * 0.12;
        const cu = u * 4 + offset;
        const col = Math.floor(cu);
        const rx = fract(cu);
        const edge = Math.min(
          Math.min(rx, 1 - rx),
          Math.min(ry, 1 - ry),
        );
        const bevel = smooth(Math.min(1, edge / 0.068));
        const stoneVar = hash2(col, row, 16, 101);
        const surf = fbm(u, v, 8, 4, 107);
        const speckles = tileNoise(u, v, 32, 109);
        h = bevel * (0.64 + surf * 0.26 + speckles * 0.1);
        const shade = (216 + (stoneVar - 0.5) * 24 + (surf - 0.5) * 20) * (0.82 + 0.18 * bevel);
        r = shade + 2;
        g = shade + 1;
        b = shade - 3;
      } else if (surface === 'marble') {
        // Veined emerald marble with luminous mineral seams (for casino)
        bumpStrength = 1.2;
        uScale = 1.5;
        vScale = 1.5;
        const warp = fbm(u, v, 4, 4, 131);
        const veinA = 1 - Math.min(1, Math.abs(Math.sin((u * 2 + v * 1.5 + warp * 2.4) * Math.PI)) * 4.8);
        const veinB = 1 - Math.min(1, Math.abs(Math.sin((u * 4 - v * 3 + warp * 3.1) * Math.PI)) * 7.8);
        const polish = fbm(u, v, 12, 3, 137);
        const goldTrace = Math.pow(veinA, 2.5) * 0.62 + Math.pow(veinB, 3.2) * 0.35;
        h = 0.52 + polish * 0.18 - veinA * 0.12 - veinB * 0.07;
        const base = 210 + polish * 34;
        r = base + goldTrace * 80;
        g = base + goldTrace * 70;
        b = base + goldTrace * 32;
      } else if (surface === 'basalt') {
        // Chiseled dark volcanic masonry for underground crypt walls & vaults
        bumpStrength = 3.6;
        uScale = 1.6;
        vScale = 1.6;
        const rows = 5;
        const rv = v * rows;
        const row = Math.floor(rv);
        const ry = fract(rv);
        const cu = u * 3 + (row % 2) * 0.5;
        const col = Math.floor(cu);
        const rx = fract(cu);
        const edge = Math.min(Math.min(rx, 1 - rx) * 1.4, Math.min(ry, 1 - ry));
        const mortar = smooth(Math.min(1, edge / 0.095));
        const blockVar = hash2(col, row, 16, 163);
        const crag = fbm(u, v, 8, 4, 167);
        const chisel = Math.abs(Math.sin((u * 18 + crag * 3.5) * Math.PI)) * 0.12;
        h = mortar * (0.52 + crag * 0.36 + chisel);
        const shade = (182 + (blockVar - 0.5) * 34 + (crag - 0.5) * 42) * (0.58 + 0.42 * mortar);
        // Very subtle mineral undertone in deep mortar seams
        const seamGlow = (1 - mortar) * 0.55;
        r = shade + seamGlow * 28;
        g = shade + seamGlow * 10;
        b = shade + seamGlow * 42;
      } else if (surface === 'metal') {
        // Brushed bronze / weathered painted industrial steel with rivets
        bumpStrength = 1.75;
        uScale = 1.5;
        vScale = 1.5;
        const brush = tileNoise(u * 0.5, v * 4, 24, 191);
        const patina = fbm(u, v, 6, 3, 197);
        const seam = Math.min(fract(u * 2), 1 - fract(u * 2), fract(v * 2), 1 - fract(v * 2));
        const panel = smooth(Math.min(1, seam / 0.035));
        h = panel * (0.55 + brush * 0.2 + patina * 0.25);
        const shade = (212 + (patina - 0.5) * 30 + (brush - 0.5) * 16) * (0.82 + 0.18 * panel);
        r = shade + 2;
        g = shade;
        b = shade - 2;
      } else if (surface === 'foliage') {
        // Organic leaf-vein / bark grain for instanced palms, canopies & coastal rocks
        bumpStrength = 2.0;
        uScale = 2.0;
        vScale = 2.0;
        const organic = fbm(u, v, 8, 4, 211);
        const veins = Math.sin((u * 12 + organic * 3) * TAU) * 0.5 + 0.5;
        h = organic * 0.72 + veins * 0.28;
        const shade = 224 + (h - 0.5) * 34;
        r = shade;
        g = shade + 3;
        b = shade - 3;
      } else {
        // Coastal terrain turf + subtle wind-blown sand ripples (high-key neutral for vertex colors)
        bumpStrength = 1.9;
        uScale = 1.0;
        vScale = 1.0;
        const broad = fbm(u, v, 4, 4, 227);
        const tufts = fbm(u, v, 18, 3, 233);
        const ripple = Math.sin((u * 6 + v * 2 + broad * 2.2) * TAU) * 0.5 + 0.5;
        const fine = tileNoise(u, v, 48, 239);
        h = broad * 0.36 + tufts * 0.34 + ripple * 0.16 + fine * 0.14;
        const shade = 230 + (h - 0.5) * 30;
        r = shade + 2;
        g = shade + 2;
        b = shade - 2;
      }

      height[i] = Math.max(0, Math.min(1, h));
      const idx = i * 4;
      albedo[idx] = clampByte(r);
      albedo[idx + 1] = clampByte(g);
      albedo[idx + 2] = clampByte(b);
      albedo[idx + 3] = 255;
    }
  }

  const normals = heightToNormal(height, size, bumpStrength);
  const diffuse = makeRaw(scene, albedo, size, `pbr-${surface}-albedo`, uScale, vScale);
  const bump = makeRaw(scene, normals, size, `pbr-${surface}-normal`, uScale, vScale);
  return { diffuse, bump };
}
