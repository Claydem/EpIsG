export type AudioSettings = { master: number; music: number; ambience: number; effects: number; muted: boolean };
export const DEFAULT_AUDIO: Readonly<AudioSettings> = {master: .7, music: .65, ambience: .55, effects: .65, muted: false};
export function normalizeAudio(value: unknown): AudioSettings {
  const v = value && typeof value === 'object' ? value as Partial<AudioSettings> : {};
  const volume = (key: 'master'|'music'|'ambience'|'effects') => typeof v[key] === 'number' && Number.isFinite(v[key]) ? Math.min(1, Math.max(0, v[key])) : DEFAULT_AUDIO[key];
  return {master:volume('master'),music:volume('music'),ambience:volume('ambience'),effects:volume('effects'),muted:typeof v.muted==='boolean'?v.muted:false};
}
export function audioStorageKey() {
  const params = typeof location === 'undefined' ? null : new URLSearchParams(location.search);
  const qa = process.env.NODE_ENV !== 'production' && params?.get('qa') === '1';
  const run = (params?.get('run') ?? '').replace(/[^a-zA-Z0-9-]/g, '').slice(0,32);
  return 'immaculate-island-audio-v1' + (qa ? '-qa-'+run : '');
}
export function loadAudio(): AudioSettings {
  try {
    const saved=localStorage.getItem(audioStorageKey());
    if(saved) return normalizeAudio(JSON.parse(saved));
    return {...DEFAULT_AUDIO,effects:audioStorageKey()==='immaculate-island-audio-v1'&&localStorage.getItem('island-effects-muted')==='1'?0:DEFAULT_AUDIO.effects};
  } catch {return {...DEFAULT_AUDIO};}
}
export function saveAudio(value: AudioSettings) {
  try {localStorage.setItem(audioStorageKey(),JSON.stringify(normalizeAudio(value)));return true;}catch{return false;}
}
