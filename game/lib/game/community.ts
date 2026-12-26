import type { Simulation, GameState } from './simulation.ts';
import type { Building } from './content.ts';
import { DAY_TICKS, copy } from './challenge-types.ts';
import { isRitualNight } from './daylight.ts';
import { featureUnlocked } from './progression.ts';
import { article, essenceChange } from './media.ts';
import { upgradeValue } from './upgrades.ts';
import { roomCapacity } from './community-layout.ts';
import { districtBonuses } from './districts.ts';
export { roomCapacity } from './community-layout.ts';
import {
  newCommunity,
  validOrderName,
  vipBonuses,
  FOLLOWER_DAILY_YIELD,
  type Follower,
  type FollowerLife,
  type OrderRole,
  type OrderStudy,
  type OrderReason,
} from './order.ts';

export const ORDER_ROLES = ['worship', 'archive', 'caretaker', 'rest'] as const;
export const ORDER_TRAITS = ['devout', 'scholar', 'sociable', 'quiet'] as const;
export const ORDER_STUDIES = ['routine', 'liturgy', 'hospitality'] as const;
export const STUDY_COST: Record<OrderStudy, number> = {
  routine: 12,
  liturgy: 24,
  hospitality: 30,
};
const clamp = (n: number, max = 100) => Math.min(max, Math.max(0, n));
const round = (n: number) => Math.round(n * 100) / 100;
export function followerLife(f: Follower, day: number): FollowerLife {
  return (f.life ??= {
    role: 'worship',
    trait: ORDER_TRAITS[f.id % ORDER_TRAITS.length],
    loyalty: 60,
    fatigue: 0,
    activity: 'resting',
    workplaceId: null,
    recovering: false,
    pendingYield: 0,
    pendingCare: 0,
    graceUntilDay: day + 3,
    reasons: ['settling'],
  });
}
/** Only absent fields are migrated. Present but invalid state is rejected by the save reader. */
export function initializeCommunity(s: GameState) {
  s.order.community ??= newCommunity();
  const day = Math.floor(s.tick / DAY_TICKS) + 1;
  for (const f of s.order.followers) followerLife(f, day);
}
export function communityRooms(sim: Simulation) {
  const working = sim.state.buildings.filter(
    (b) =>
      ['quarters', 'library', 'statue', 'hall'].includes(b.kind) &&
      sim.status(b) === 'Работает',
  );
  return {
    statues: new Map(
      working.filter((b) => b.kind === 'statue').map((b) => [b.id, b]),
    ),
    quarters: working.filter((b) => b.kind === 'quarters'),
    archives: working.filter((b) => b.kind === 'library'),
    halls: working.filter((b) => b.kind === 'hall'),
  };
}
export function communitySummary(sim: Simulation) {
  const rooms = communityRooms(sim),
    fs = sim.state.order.followers;
  return {
    beds: rooms.quarters.reduce((n, b) => n + roomCapacity(b), 0),
    desks: rooms.archives.reduce((n, b) => n + roomCapacity(b), 0),
    archivists: fs.filter((f) => f.life?.role === 'archive').length,
    loyalty: fs.length
      ? round(fs.reduce((n, f) => n + (f.life?.loyalty ?? 60), 0) / fs.length)
      : 60,
    tired: fs.filter((f) => (f.life?.fatigue ?? 0) >= 70).length,
    ...rooms,
  };
}
export function setFollowerRole(
  sim: Simulation,
  id: number,
  role: OrderRole,
): boolean {
  if (!featureUnlocked(sim.state, 'underground') || !ORDER_ROLES.includes(role))
    return false;
  const f = sim.state.order.followers.find((v) => v.id === id);
  if (!f) return false;
  if (role === 'archive' && f.life?.role !== role) {
    const summary = communitySummary(sim);
    if (summary.archivists >= summary.desks) return false;
  }
  followerLife(f, sim.day).role = role;
  refreshCommunityActivities(sim);
  return true;
}
export function setOrderRest(sim: Simulation, auto: boolean) {
  if (!featureUnlocked(sim.state, 'underground') || typeof auto !== 'boolean')
    return false;
  sim.state.order.community!.autoRest = auto;
  refreshCommunityActivities(sim);
  return true;
}
export function setOrderStudy(sim: Simulation, study: OrderStudy | null) {
  const c = sim.state.order.community!;
  if (
    !featureUnlocked(sim.state, 'underground') ||
    (study !== null &&
      (!ORDER_STUDIES.includes(study) || c.completed.includes(study)))
  )
    return false;
  c.study = study;
  refreshCommunityActivities(sim);
  return true;
}
export function renameFollower(sim: Simulation, id: number, name: string) {
  const f = sim.state.order.followers.find((v) => v.id === id);
  const clean = name.trim();
  if (
    !featureUnlocked(sim.state, 'underground') ||
    !f ||
    !validOrderName(clean)
  )
    return false;
  f.name = clean;
  f.customName = true;
  return true;
}
export function devotionFactor(l: FollowerLife, s: GameState) {
  const loyalty =
    l.loyalty < 30
      ? 0.75 + l.loyalty / 120
      : l.loyalty > 80
        ? 1 + (l.loyalty - 80) * 0.0075
        : 1;
  return (
    loyalty *
    (l.trait === 'devout' ? 1.1 : 1) *
    (s.order.community?.completed.includes('liturgy') ? 1.1 : 1)
  );
}
export function statueMultipliers(statue: Building, archives: Building[]) {
  const library = archives.length ? 0.2 : 0;
  const libraryUpgrades = Math.max(
    0,
    ...archives.map((b) => upgradeValue(b, 'quality')),
  );
  const statueBonus = (1 + library) * upgradeValue(statue, 'quality');
  return {
    library,
    libraryUpgrades,
    statueBonus,
    total: 1 + library + libraryUpgrades + statueBonus,
  };
}
// A saved assignment is a preference. Damaged/disconnected rooms cannot perform work.
function schedule(sim: Simulation, night: boolean) {
  initializeCommunity(sim.state);
  const s = sim.state,
    c = s.order.community!,
    rooms = communityRooms(sim);
  const fs = [...s.order.followers].sort((a, b) => a.id - b.id);
  const beds = rooms.quarters.flatMap((b) =>
    Array.from({ length: roomCapacity(b) }, () => b),
  );
  const desks = rooms.archives.flatMap((b) =>
    Array.from({ length: roomCapacity(b) }, () => b),
  );
  // Rotate scarce beds each dawn, without per-second swaps or a permanent privileged group.
  const offset = fs.length ? (sim.day - 1) % fs.length : 0;
  const bedByFollower = new Map<number, Building>();
  for (let i = 0; i < Math.min(beds.length, fs.length); i++)
    bedByFollower.set(fs[(i + offset) % fs.length].id, beds[i]);
  let desk = 0;
  for (const f of fs) {
    const l = f.life!,
      bed = bedByFollower.get(f.id);
    if (c.autoRest && l.fatigue >= 70) l.recovering = true;
    if (l.fatigue <= 30 || !c.autoRest) l.recovering = false;
    l.activity = 'resting';
    l.workplaceId = bed?.id ?? f.statueId;
    if (!night || l.role === 'rest' || l.recovering) continue;
    if (l.role === 'worship' && rooms.statues.has(f.statueId)) {
      l.activity = 'praying';
      l.workplaceId = f.statueId;
    } else if (
      l.role === 'archive' &&
      desks[desk] &&
      c.study &&
      !c.completed.includes(c.study)
    ) {
      l.activity = 'researching';
      l.workplaceId = desks[desk++].id;
    } else if (l.role === 'caretaker' && rooms.halls.length) {
      l.activity = 'caring';
      l.workplaceId = rooms.halls[0].id;
    } else {
      l.activity = 'waiting';
      l.workplaceId = f.statueId;
    }
  }
  return { fs, rooms, bedByFollower };
}
export function refreshCommunityActivities(sim: Simulation) {
  schedule(sim, isRitualNight(sim.state.tick));
}
/** Runs at 1 Hz on the simulation clock; rendered frame rate never changes its output. */
export function stepCommunity(sim: Simulation) {
  if (sim.state.tick % 10 !== 0 || !sim.state.order.followers.length) return;
  // A dawn boundary accounts for the final second of the previous night.
  const plan = schedule(sim, isRitualNight(sim.state.tick - 1)),
    s = sim.state,
    c = s.order.community!;
  const fraction = 10 / (DAY_TICKS / 2);
  for (const f of plan.fs) {
    const l = f.life!,
      bed = plan.bedByFollower.get(f.id);
    if (l.activity === 'praying') {
      const b = plan.rooms.statues.get(f.statueId)!;
      l.pendingYield +=
        FOLLOWER_DAILY_YIELD *
        devotionFactor(l, s) *
        statueMultipliers(b, plan.rooms.archives).total *
        districtBonuses(s).sanctumEssenceMult *
        vipBonuses(s.vip).orderEssenceMult *
        fraction;
    }
    if (l.activity === 'caring') l.pendingCare += fraction;
    if (l.activity === 'researching' && c.study) {
      const study = c.study,
        archive = plan.rooms.archives.find((b) => b.id === l.workplaceId)!;
      c.progress[study] = Math.min(
        STUDY_COST[study],
        c.progress[study] +
          3 *
            (l.trait === 'scholar' ? 1.25 : 1) *
            (1 + upgradeValue(archive, 'quality')) *
            vipBonuses(s.vip).studySpeedMult *
            fraction,
      );
      if (c.progress[study] >= STUDY_COST[study] - 1e-8) {
        c.progress[study] = STUDY_COST[study];
        c.completed.push(study);
        c.study = null;
        article(
          sim,
          -1,
          copy('Архив завершил исследование', 'Archive research completed'),
          copy(
            'Новые знания закреплены в летописи ордена. Откройте общину, чтобы выбрать следующее исследование.',
            'New knowledge has been recorded in the Order chronicle. Open the community to choose the next study.',
          ),
          0,
          null,
          'order',
          'community',
        );
        sim.message(
          'Исследование ордена завершено. Выберите следующую тему в общине.',
          'good',
        );
      }
    }
    if (['praying', 'researching', 'caring'].includes(l.activity))
      l.fatigue = clamp(
        l.fatigue +
          (c.completed.includes('routine') ? 20 : 25) *
            districtBonuses(s).sanctumFatigueMult *
            fraction,
      );
    else
      l.fatigue = clamp(
        l.fatigue -
          (bed
            ? 55 *
              (1 + upgradeValue(bed, 'quality')) *
              (c.completed.includes('hospitality') ? 1.2 : 1)
            : 12) *
            fraction,
      );
  }
}
export function closeCommunityDay(sim: Simulation) {
  initializeCommunity(sim.state);
  const s = sim.state,
    c = s.order.community!;
  if (c.lastReportDay >= sim.day) return;
  const plan = schedule(sim, false),
    yields = new Map<number, number>();
  c.lastYield = 0;
  const care =
    s.order.followers.reduce((n, f) => n + f.life!.pendingCare, 0) >= 0.25;
  for (const f of plan.fs) {
    const l = f.life!;
    l.pendingCare = 0;
    yields.set(f.statueId, (yields.get(f.statueId) ?? 0) + l.pendingYield);
    l.pendingYield = 0;
    const reasons: OrderReason[] = [],
      settling = sim.day <= l.graceUntilDay;
    let change = 0;
    if (plan.bedByFollower.has(f.id)) {
      change += 2;
      reasons.push('beds');
    } else if (!settling) {
      change -= l.trait === 'quiet' ? 4 : 3;
      reasons.push('noBeds');
    }
    if (l.fatigue >= 60 && !settling) {
      change -= 3;
      reasons.push('tired');
    }
    if (
      (l.role === 'archive' && l.trait === 'scholar') ||
      (l.role === 'worship' && l.trait === 'devout') ||
      (l.role === 'caretaker' && l.trait === 'sociable')
    ) {
      change++;
      reasons.push('calling');
    }
    if (care) {
      change++;
      reasons.push('care');
    }
    if (settling) reasons.push('settling');
    l.loyalty = clamp(l.loyalty + change);
    l.reasons = reasons;
  }
  for (const [id, amount] of yields)
    if (round(amount) > 0) {
      essenceChange(sim, round(amount), 'Статуя #' + id);
      c.lastYield += round(amount);
    }
  c.lastYield = round(c.lastYield);
  c.lastReportDay = sim.day;
  if (plan.fs.some((f) => f.life!.loyalty < 30))
    sim.message(
      'В ордене растёт недовольство. Проверьте покои и усталость последователей.',
      'bad',
    );
}
export function validateCommunity(s: GameState) {
  const c = s.order.community;
  const finite = (v: unknown, max: number) =>
    typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= max;
  if (
    c !== undefined &&
    (!c ||
      c.version !== 1 ||
      typeof c.autoRest !== 'boolean' ||
      !c.progress ||
      !Array.isArray(c.completed) ||
      new Set(c.completed).size !== c.completed.length ||
      c.completed.some((k) => !ORDER_STUDIES.includes(k)) ||
      (c.study !== null &&
        (!ORDER_STUDIES.includes(c.study) || c.completed.includes(c.study))) ||
      ORDER_STUDIES.some(
        (k) =>
          !finite(c.progress[k], STUDY_COST[k]) ||
          c.completed.includes(k) !== (c.progress[k] === STUDY_COST[k]),
      ) ||
      !finite(c.lastYield, 1e7) ||
      !Number.isSafeInteger(c.lastReportDay) ||
      c.lastReportDay < 0 ||
      c.lastReportDay > Math.floor(s.tick / DAY_TICKS) + 1)
  )
    throw new Error('Повреждён распорядок ордена');
  const buildings = new Set(
    s.buildings.filter((b) => b.layer === 'underground').map((b) => b.id),
  );
  for (const f of s.order.followers) {
    if (f.customName !== undefined && typeof f.customName !== 'boolean')
      throw new Error('Повреждено состояние последователя');
    const l = f.life;
    if (l === undefined) continue;
    if (
      !l ||
      !ORDER_ROLES.includes(l.role) ||
      !ORDER_TRAITS.includes(l.trait) ||
      !['praying', 'researching', 'caring', 'resting', 'waiting'].includes(
        l.activity,
      ) ||
      !finite(l.loyalty, 100) ||
      !finite(l.fatigue, 100) ||
      !finite(l.pendingYield, 100) ||
      !finite(l.pendingCare, 1.01) ||
      typeof l.recovering !== 'boolean' ||
      !Number.isSafeInteger(l.graceUntilDay) ||
      l.graceUntilDay < 1 ||
      (l.workplaceId !== null && !buildings.has(l.workplaceId)) ||
      !Array.isArray(l.reasons) ||
      l.reasons.length > 6 ||
      l.reasons.some(
        (r) =>
          !['beds', 'noBeds', 'tired', 'calling', 'care', 'settling'].includes(
            r,
          ),
      )
    )
      throw new Error('Повреждено состояние последователя');
  }
  initializeCommunity(s);
}
