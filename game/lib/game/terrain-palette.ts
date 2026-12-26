type RGB = [number, number, number];
const smooth = (a: number, b: number, x: number) => {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const mix = (a: RGB, b: RGB, t: number): RGB =>
  a.map((v, i) => v + (b[i] - v) * t) as RGB;
const hash = (x: number, z: number) => {
  const n = Math.sin(x * 127.1 + z * 311.7) * 43758.5453;
  return n - Math.floor(n);
};
const noise = (x: number, z: number) => {
  const ix = Math.floor(x),
    iz = Math.floor(z),
    u = smooth(0, 1, x - ix),
    v = smooth(0, 1, z - iz);
  return (
    (hash(ix, iz) * (1 - u) + hash(ix + 1, iz) * u) * (1 - v) +
    (hash(ix, iz + 1) * (1 - u) + hash(ix + 1, iz + 1) * u) * v
  );
};

/**
 * Natural Mediterranean coastal palette (olive-sage meadow, sun-warmed straw clearings,
 * weathered limestone hill outcrops & warm ivory-ochre cove sand). RGB is sRGB.
 */
export function terrainTint(
  x: number,
  z: number,
  height: number,
  shoreDistance: number,
): RGB {
  const broad = noise(x * 0.095, z * 0.095),
    mid = noise(x * 0.28 + 17.3, z * 0.28 - 9.1),
    detail = noise(x * 0.85, z * 0.85);
  // Natural Mediterranean olive-sage turf (replaces saturated cartoon lawn green)
  const meadow = mix([0.27, 0.36, 0.18], [0.46, 0.53, 0.27], broad * 0.62 + mid * 0.26 + detail * 0.12);
  // Warm sun-baked dry-grass clearings & subtle earthy uplands
  const dryPatch = smooth(0.42, 0.78, mid * 0.65 + broad * 0.35);
  const grass = mix(meadow, [0.56, 0.55, 0.33], dryPatch * 0.44 + smooth(0.9, 2.4, height) * 0.22);
  // Weathered Mediterranean limestone rock ledges on higher ridges
  const cliff = mix([0.53, 0.49, 0.41], [0.69, 0.64, 0.53], broad * 0.58 + detail * 0.42);
  const stone = mix(grass, cliff, smooth(1.9, 3.6, height) * 0.82);
  // Natural sunlit cove sand transitioning cleanly to damp shoreline sand
  const sand = mix([0.62, 0.53, 0.38], [0.85, 0.77, 0.58], smooth(0.18, 1.7, shoreDistance) * (0.86 + detail * 0.14));
  // Narrow natural beach rim (outer coastal row only, softened by organic noise)
  const beachEdge = shoreDistance + (mid - 0.5) * 0.45;
  return mix(sand, stone, smooth(1.05, 2.1, beachEdge));
}
