import {mentorComment} from './mentor-comments.ts';
import type { Simulation } from './simulation.ts';
import { DAY_TICKS, copy, type WeatherEvent } from './challenge-types.ts';
import { floodMap } from './flood-grid.ts';
import { article } from './media.ts';
import { upgradeValue } from './upgrades.ts';
import { elevation, world } from './world.ts';
import type { Building } from './content.ts';
import { roomContains } from './expansion.ts';
import { districtBonuses } from './districts.ts';

// Water entering the main cavern spreads across its floor. Separate lift chambers are isolated.
export function undergroundWater(sim: Simulation, room: Building) {
  if (sim.state.challenge.dungeon.rooms.some(r => roomContains(r, room.x, room.z))) return 0;
  let depth = 0;
  for (const entry of sim.state.buildings) {
    if (entry.kind === 'entrance' || (entry.kind === 'sealedEntrance' && (entry.damage ?? 0) >= 75))
      depth = Math.max(depth, floodDepth(sim, entry.x, entry.z));
  }
  return depth;
}
export const WEATHER_NAMES = {
  storm: 'Шторм',
  flood: 'Паводок',
  heat: 'Жара',
};
export function forecastWeather(
  sim: Simulation,
  kind?: WeatherEvent['kind'],
  tutorial = false,
) {
  const s = sim.state,
    c = s.challenge;
  if (c.weather) return false;
  const lead = sim.operational('weatherStation') ? 2 : 1;
  const chosen =
    kind ??
    (['storm', 'flood', 'heat'] as const)[Math.floor(sim.random() * 3)];
  const severity = tutorial
    ? 0.65
    : (0.65 + sim.random() * 0.35) * sim.settings.disasterSeverity;
  // The lesson demonstrates the full weather cycle without an idle day-long wait.
  const start = s.tick + (tutorial ? 120 : Math.round(DAY_TICKS * lead));
  c.weather = {
    id: s.nextId++,
    kind: chosen,
    severity,
    forecast: s.tick,
    start,
    peak: start + (tutorial ? 100 : DAY_TICKS * 0.3),
    end: start + (tutorial ? 240 : DAY_TICKS * 0.75),
    applied: false,
    stage: 'forecast',
    tutorial,
  };
  article(
    sim,
    -1,
    copy(
      'Прогноз: ' + WEATHER_NAMES[chosen],
      'Forecast: ' +
        { storm: 'storm', flood: 'coastal flood', heat: 'heatwave' }[
          chosen
        ],
    ),
    copy(
      'Служба прогноза советует проверить береговую защиту, питание и запас воды. При необходимости объявите эвакуацию: приём гостей возобновится после устранения последствий.',
      'The forecast service advises checking coastal defenses, power and water reserves. If necessary, evacuate the park; admissions resume once recovery is complete.',
    ),
    chosen === 'heat' ? 3 : 2,
  );
  return true;
}
export function weatherIssue(sim: Simulation, kind: string): string | null {
  const w = sim.state.challenge.weather;
  if (!w || w.stage !== 'active') return null;
  if (
    w.kind === 'storm' &&
    ['pier', 'airport', 'carousel', 'stage', 'beach', 'neverland', 'atlantis'].includes(kind)
  )
    return 'Закрыто из-за шторма';
  if (w.kind === 'flood' && kind === 'beach') return 'Пляж затоплен';
  return null;
}
const depthCache = new WeakMap<
  Simulation,
  {
    cells: Simulation['state']['challenge']['flooded'];
    map: Map<string, number>;
  }
>();
export function floodDepth(sim: Simulation, x: number, z: number) {
  const cells = sim.state.challenge.flooded;
  let cached = depthCache.get(sim);
  if (cached?.cells !== cells) {
    cached = {
      cells,
      map: new Map(cells.map((c) => [c.x + ',' + c.z, c.depth])),
    };
    depthCache.set(sim, cached);
  }
  return cached!.map.get(x + ',' + z) ?? 0;
}
export function repairBuilding(sim: Simulation, id: number) {
  const s = sim.state,
    b = s.buildings.find((b) => b.id === id);
  if (!b || !(b.damage ?? 0) || (b.repairUntil ?? 0) > s.tick) return false;
  const price = Math.ceil(
    (b.purchaseCost ?? 500) * (0.1 + (b.damage ?? 0) / 300),
  );
  if (s.cash < price) return false;
  sim.pay(-price, 'Ремонт объекта', 'operations');
  b.repairUntil = s.tick + 300;
  s.revision++;
  return true;
}
export function evacuate(sim: Simulation) {
  const c = sim.state.challenge;
  if (!c.weather) return false;
  c.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const g of sim.state.guests) {
    g.nightGuest = false;
    if (g.experience) {
      g.experience.evacuated = true;
      g.experience.departureReason = 'Плановая эвакуация';
    }
    sim.leave(g);
  }
  return true;
}
export function stepDisasters(sim: Simulation) {
  const s = sim.state,
    c = s.challenge;
  for (const b of s.buildings)
    if (b.repairUntil && s.tick >= b.repairUntil) {
      b.damage = 0;
      delete b.repairUntil;
      s.revision++;
    }
  if (!sim.challengeUnlocked('weather')) return;
  if (
    !c.weather &&
    c.campaign.phase !== 'prologue' &&
    s.tick >= c.nextWeather
  )
    forecastWeather(sim);
  const w = c.weather;
  if (!w) return;
  if (w.stage === 'forecast' && s.tick >= w.start) {
    w.stage = 'active';
    s.revision++;
    article(
      sim,
      -1,
      copy(
        'На остров пришла непогода',
        'Severe weather reaches the island',
      ),
      copy(
        'Часть объектов временно недоступна. Защита и своевременная эвакуация ограничат ущерб.',
        'Some facilities are temporarily unavailable. Defenses and timely evacuation can limit the damage.',
      ),
      w.kind === 'heat' ? 3 : 2,
    );
  }
  const shelter = c.pacts.some(
    (p) => p.kind === 'shelter' && p.until > s.tick,
  )
    ? 0.65
    : 1;
  if (
    w.stage === 'active' &&
    s.tick % 20 === 0 &&
    (w.kind === 'flood' || w.kind === 'storm')
  ) {
    const wave = Math.sin(
      Math.min(1, (s.tick - w.start) / (w.end - w.start)) * Math.PI,
    );
    const next = floodMap(
      sim,
      (0.85 + w.severity * (w.kind === 'flood' ? 1.3 : 0.65) * wave) *
        shelter,
    );
    const before = c.flooded
        .map((v) => `${v.x},${v.z}:${v.depth >= 0.35}`)
        .join('|'),
      after = next.map((v) => `${v.x},${v.z}:${v.depth >= 0.35}`).join('|');
    c.flooded = next;
    c.floodRevision++;
    if (before !== after) s.revision++;
  }
  if (w.stage === 'active' && !w.applied && s.tick >= w.peak) {
    w.applied = true;
    for (const b of s.buildings) {
      if (
        ['house', 'chapel', 'path', 'corridor', 'seawall'].includes(b.kind)
      )
        continue;
      const depth = sim
          .cells(b)
          .reduce((n, p) => Math.max(n, floodDepth(sim, ...p)), 0),
        height = elevation(
          world(b.x, c.world),
          world(b.z, c.world),
          c.world,
        );
      let hit =
        w.kind === 'heat'
          ? 0
          : w.kind === 'flood'
            ? depth * 35
            : Math.max(0, 32 - height * 3) * w.severity;
      if (b.layer === 'underground') {
        hit = undergroundWater(sim, b) * 18;
      }
      hit *=
        (shelter * districtBonuses(s).bastionDamageMult) /
        (1 + upgradeValue(b, 'resilience') * 3);
      b.damage = Math.min(100, (b.damage ?? 0) + hit);
    }
    s.revision++;
  }
  if (w.stage === 'active' && s.tick >= w.end) {
    w.stage = 'recovery';
    mentorComment(sim,'storm');
    s.revision++;
    if (w.tutorial) c.campaign.stormHandled = true;
    article(
      sim,
      -1,
      copy('Непогода отступает', 'Severe weather recedes'),
      copy(
        'Пришло время оценить повреждения и восстановить работу острова.',
        'It is time to assess damage and restore island operations.',
      ),
      2,
    );
  }
  if (w.stage === 'recovery' && s.tick % 20 === 0) {
    const pumps = s.buildings.filter(
      (b) => b.kind === 'pump' && sim.status(b) === 'Работает',
    );
    const before = c.flooded
      .map((v) => `${v.x},${v.z}:${v.depth >= 0.35}`)
      .join('|');
    c.flooded = c.flooded
      .map((v) => ({
        ...v,
        depth:
          v.depth -
          (pumps.some((p) => Math.abs(p.x - v.x) + Math.abs(p.z - v.z) <= 6)
            ? 0.22
            : 0.08),
      }))
      .filter((v) => v.depth > 0.08);
    if (
      c.flooded.map((v) => `${v.x},${v.z}:${v.depth >= 0.35}`).join('|') !==
      before
    )
      s.revision++;
    c.floodRevision++;
    if (!c.flooded.length && s.tick > w.end + DAY_TICKS * 0.25) {
      c.weather = null;
      c.evacuating = false;
      c.nextWeather =
        s.tick +
        Math.round(
          DAY_TICKS *
            sim.settings.disasterDays *
            (0.8 + sim.random() * 0.4),
        );
    }
  }
}
