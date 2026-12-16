import type { Simulation, Guest } from './simulation.ts';
import { CATALOG, type BuildingKind, type Building } from './content.ts';
import { DAY_TICKS, type GuestExperience } from './challenge-types.ts';
import { districtBonuses } from './districts.ts';
const ACTIVITIES: Partial<Record<BuildingKind, string>> = {
    ringToss: 'games', miniGolf: 'sport', lookout: 'panorama', casino: 'casino',
    neverland: 'rides',
    atlantis: 'waterpark',
    eden: 'botanical',
    carousel: 'rides',
    beach: 'nature',
    garden: 'nature',
    stage: 'culture',
    museum: 'culture',
};
export const ACTIVITY_TAGS = new Set(Object.values(ACTIVITIES));
export const activity = (kind: BuildingKind) => ACTIVITIES[kind] ?? null;
/** Working, distinct activities determine what an admission ticket offers. */
export function resortOffer(sim: Simulation) {
  const kinds = new Set<string>();
  for (const b of sim.state.buildings) {
    const tag = activity(b.kind);
    if (tag && !kinds.has(tag) && CATALOG[b.kind].need && sim.status(b) === 'Работает') kinds.add(tag);
  }
  return { variety: kinds.size, fairTicket: 6 + Math.min(4, kinds.size) * 3 };
}
export function admissionValue(sim: Simulation) {
  if (sim.state.challenge.campaign.phase === 'prologue') return 1;
  const { fairTicket } = resortOffer(sim);
  // Prices above the current offer lose bookings; cheap admission is not a free demand multiplier.
  return Math.max(0.2, Math.min(1.1, 1 - (sim.state.ticket - fairTicket) * 0.06));
}
export function serviceSatisfaction(sim: Simulation, g: Guest, b: Building) {
  if (sim.state.challenge.campaign.phase === 'prologue') return 1;
  const need = CATALOG[b.kind].need, tag = activity(b.kind);
  const relief = need ? Math.max(0, Math.min(1, (90 - g[need]) / 40)) : 0;
  const repeat = tag ? (g.experience?.activities[tag] ?? 0) : Infinity;
  return Math.max(relief, repeat === 0 ? 1 : repeat === 1 ? 0.4 : 0.1);
}
/** Food and toilets support a visit, but cannot substitute for an actual holiday. */
export function visitReviewScore(sim: Simulation, g: Guest) {
  const e = g.experience!;
  const average = e.samples ? e.happinessSum / e.samples : g.happiness;
  const variety = Object.values(e.activities).filter(n => n > 0).length;
  const cap = sim.state.challenge.campaign.phase === 'prologue' ? 100
    : variety === 0 ? 58 : variety === 1 ? 74 : variety === 2 ? 88 : 100;
  return Math.max(0, Math.min(cap, Math.round(
    average * 0.65 +
      g.happiness * 0.35 -
      e.boredom * 0.26 -
      Math.min(16, e.waitSeconds * 0.12) +
      districtBonuses(sim.state).wonderReviewBonus,
  )));
}
export const freshExperience = (
  profileId: number,
  plannedStay = 180,
  visitNumber = 1,
): GuestExperience => ({
  boredom: 10,
  highBoredom: 0,
  waitSeconds: 0,
  happinessSum: 0,
  samples: 0,
  plannedStay,
  activities: {},
  reviewed: false,
  departureReason: '',
  profileId,
  visitNumber,
  spent: 0,
  evacuated: false,
});
export function stepExperience(sim: Simulation, g: Guest, dt: number) {
  const e = (g.experience ??= freshExperience(
    sim.state.challenge.nextProfileId++,
  ));
  e.happinessSum += g.happiness * dt;
  e.samples += dt;
  const target = sim.state.buildings.find((b) => b.id === g.target),
    tag = target && activity(target.kind);
  const engaging =
    g.status === 'service' && tag && (e.activities[tag] ?? 0) < 2;
  if (g.status === 'queue') e.waitSeconds += dt;
  const factor =
    g.status === 'queue' && e.waitSeconds > 5
      ? 0.45
      : g.status === 'idle'
        ? 0.38
        : 0.2;
  if (!engaging && g.status !== 'leaving' && g.status !== 'arriving')
    e.boredom = Math.min(100, e.boredom + factor * dt * sim.settings.needs);
  if (e.boredom > 70)
    g.happiness = Math.max(0, g.happiness - (e.boredom - 65) * 0.009 * dt);
  e.highBoredom = e.boredom > 85 ? e.highBoredom + dt : 0;
  if (e.highBoredom > 15 && g.status !== 'leaving' && !g.nightGuest) {
    e.departureReason = 'Нечем заняться';
    sim.leave(g);
  }
}
export function enjoyedActivity(
  sim: Simulation,
  g: Guest,
  kind: BuildingKind,
) {
  const e = g.experience;
  if (!e) return;
  const tag = activity(kind);
  if (!tag) return;
  const repeated = e.activities[tag] ?? 0,
    reduction =
      (25 + sim.random() * 10) *
      (repeated === 0 ? 1 : repeated === 1 ? 0.35 : 0.1) *
      districtBonuses(sim.state).wonderHappinessMult;
  e.boredom = Math.max(0, e.boredom - reduction);
  e.activities[tag] = repeated + 1;
}
export function reviewVisit(sim: Simulation, g: Guest) {
  const c = sim.state.challenge,
    e = (g.experience ??= freshExperience(c.nextProfileId++));
  if (e.reviewed) return;
  e.reviewed = true;
  const score = visitReviewScore(sim, g);
  c.reviews.push({
    id: g.id,
    profileId: e.profileId,
    name: g.name,
    score,
    day: sim.day,
    reason:
      e.departureReason ||
      (score >= 70 ? 'Хороший отдых' : 'Недостаточно разнообразия'),
  });
  c.reviews = c.reviews.slice(-100);
  c.recommendation = c.recommendation * 0.94 + score * 0.06;
  sim.state.trust = Math.max(
    0,
    Math.min(100, sim.state.trust + (score - 60) * 0.012),
  );
  c.daily.departures++;
  c.daily.reviewSum += score;
  let profile = c.profiles.find((p) => p.id === e.profileId);
  if (!profile) {
    profile = {
      id: e.profileId,
      name: g.name,
      age: g.age,
      color: g.color,
      isDwarf: !!g.isDwarf,
      visits: 0,
      loyalty: 50,
      lastDay: sim.day,
    };
    c.profiles.push(profile);
  }
  profile.visits = e.visitNumber;
  profile.loyalty = Math.round(profile.loyalty * 0.5 + score * 0.5);
  profile.lastDay = sim.day;
  const chance =
    score >= 85 ? 0.72 : score >= 70 ? 0.45 : score >= 40 ? 0.08 : 0;
  if (
    c.bookings.length < 80 &&
    !c.bookings.some((b) => b.profileId === profile!.id) &&
    sim.random() < chance
  ) {
    const day = sim.day + 2 + Math.floor(sim.random() * 4);
    c.bookings.push({
      id: sim.state.nextId++,
      profileId: profile.id,
      day,
      expires: day + 3,
      friends:
        score >= 85
          ? 1 + Math.floor(sim.random() * 2)
          : score >= 70
            ? 1
            : 0,
      reservedBoat: null,
    });
  }
  const protectedIds = new Set([
    ...c.bookings.map((b) => b.profileId),
    ...sim.state.guests.map((v) => v.experience?.profileId),
  ]);
  if (c.profiles.length > 500) {
    const victim = c.profiles.findIndex((p) => !protectedIds.has(p.id));
    if (victim >= 0) c.profiles.splice(victim, 1);
  }
}
export const reviewDemand = (sim: Simulation) =>
  Math.max(
    0.55,
    Math.min(
      1.5,
      0.55 + ((sim.state.challenge.recommendation - 20) / 65) * 0.95,
    ),
  );
export function reserveReturning(
  sim: Simulation,
  boatId: number,
  capacity: number,
) {
  const c = sim.state.challenge;
  c.bookings = c.bookings.filter(
    (b) => b.expires >= sim.day || b.reservedBoat !== null,
  );
  const manifest: { profileId: number | null; bookingId: number | null }[] =
      [],
    limit = Math.max(1, Math.floor(capacity * 0.3));
  for (const b of c.bookings) {
    if (
      b.reservedBoat !== null ||
      b.day > sim.day ||
      manifest.filter((v) => v.profileId !== null).length >= limit
    )
      continue;
    if (!c.profiles.some((p) => p.id === b.profileId)) continue;
    b.reservedBoat = boatId;
    manifest.push({ profileId: b.profileId, bookingId: b.id });
    for (let i = 0; i < b.friends && manifest.length < capacity; i++)
      manifest.push({ profileId: null, bookingId: null });
    if (manifest.length >= capacity) break;
  }
  while (manifest.length < capacity)
    manifest.push({ profileId: null, bookingId: null });
  return manifest;
}
export function sourceGuestSpend(
  sim: Simulation,
  g: Guest,
  amount: number,
) {
  const e = g.experience;
  if (e) e.spent += amount;
  const rows = sim.state.challenge.daily.contributors;
  let r = rows.find((v) => v.name === g.name);
  if (!r) {
    r = { name: g.name, amount: 0 };
    rows.push(r);
  }
  r.amount += amount;
  if (rows.length > 250)
    rows.sort((a, b) => b.amount - a.amount).splice(250);
}
export function publicationDemand(sim: Simulation) {
  const c = sim.state.challenge;
  const count = c.investigations.filter(
    (i) =>
      i.stage === 'published' &&
      sim.state.tick - i.deadline < 3 * DAY_TICKS,
  ).length;
  const shield = Math.min(
    0.6,
    c.publishers.filter((p) => p.owned && p.funded).length * 0.2,
  );
  return Math.max(0.55, 1 - count * 0.15 * (1 - shield));
}
