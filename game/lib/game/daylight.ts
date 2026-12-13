import { DAY_TICKS } from './challenge-types.ts';

export const isParkDaytime = (tick:number) => { const hour=daylightAt(tick).phase*24;return hour>=8-1e-8&&hour<20-1e-8; };
export const isRitualNight = (tick:number) => !isParkDaytime(tick);

/** The sun uses the saved simulation clock: pause, speed and reload stay in sync. */
export function daylightAt(tick: number) {
  const phase = ((tick / DAY_TICKS + 8 / 24) % 1 + 1) % 1;
  const angle = (phase - .25) * Math.PI * 2;
  const altitude = Math.sin(angle);
  const blend = Math.max(0, Math.min(1, (altitude + .12) / .42));
  const daylight = blend * blend * (3 - 2 * blend);
  const minutes = Math.floor(phase * 1440 + 1e-9) % 1440;
  return { phase, angle, daylight, twilight: (1-daylight) * Math.max(0, 1-Math.abs(altitude)/.3),
    clock: `${String(Math.floor(minutes/60)).padStart(2,'0')}:${String(minutes%60).padStart(2,'0')}` };
}
