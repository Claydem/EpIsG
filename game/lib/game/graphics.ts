export type GraphicsSettings = {
  resolution: 0.5 | 0.75 | 1;
  shadows: 'off' | 'medium' | 'high';
  antialiasing: boolean;
  glow: boolean;
  fpsLimit: 0 | 30 | 60;
};
export type GraphicsPreset = 'low' | 'medium' | 'high';
export const GRAPHICS_PRESETS: Record<GraphicsPreset, Readonly<GraphicsSettings>> = {
  low: {resolution: .75, shadows: 'off', antialiasing: false, glow: false, fpsLimit: 60},
  medium: {resolution: 1, shadows: 'medium', antialiasing: true, glow: true, fpsLimit: 60},
  high: {resolution: 1, shadows: 'high', antialiasing: true, glow: true, fpsLimit: 60},
};
export const DEFAULT_GRAPHICS = GRAPHICS_PRESETS.medium;
export function normalizeGraphics(value: unknown): GraphicsSettings {
  const v = value && typeof value === 'object' ? value as Partial<GraphicsSettings> : {};
  return {
    resolution: v.resolution === .5 || v.resolution === .75 || v.resolution === 1 ? v.resolution : DEFAULT_GRAPHICS.resolution,
    shadows: v.shadows === 'off' || v.shadows === 'medium' || v.shadows === 'high' ? v.shadows : DEFAULT_GRAPHICS.shadows,
    antialiasing: typeof v.antialiasing === 'boolean' ? v.antialiasing : DEFAULT_GRAPHICS.antialiasing,
    glow: typeof v.glow === 'boolean' ? v.glow : DEFAULT_GRAPHICS.glow,
    fpsLimit: v.fpsLimit === 0 || v.fpsLimit === 30 || v.fpsLimit === 60 ? v.fpsLimit : DEFAULT_GRAPHICS.fpsLimit,
  };
}
export function graphicsPreset(value: GraphicsSettings): GraphicsPreset | 'custom' {
  return (Object.keys(GRAPHICS_PRESETS) as GraphicsPreset[]).find(p =>
    (Object.keys(value) as (keyof GraphicsSettings)[]).every(k => value[k] === GRAPHICS_PRESETS[p][k]),
  ) ?? 'custom';
}
function storageKey() {
  const params = typeof location === 'undefined' ? null : new URLSearchParams(location.search);
  const qa = process.env.NODE_ENV !== 'production' && params?.get('qa') === '1';
  const run = (params?.get('run') ?? '').replace(/[^a-zA-Z0-9-]/g, '').slice(0, 32);
  return 'immaculate-island-graphics-v1' + (qa ? '-qa-' + run : '');
}
export function loadGraphics(): GraphicsSettings {
  try { return normalizeGraphics(JSON.parse(localStorage.getItem(storageKey()) ?? 'null')); }
  catch { return {...DEFAULT_GRAPHICS}; }
}
export function saveGraphics(value: GraphicsSettings): boolean {
  try { localStorage.setItem(storageKey(), JSON.stringify(normalizeGraphics(value))); return true; }
  catch { return false; }
}
