import { completeDistrict, DISTRICT_BUILDINGS, type DistrictAction } from './district-projects.ts';
import { validWorld, isReclaimed, reclaimedProfile, baseWorld, MAX_COORD } from './world.ts';
import { CATALOG } from './content.ts';
import { newDungeon, ROOM_SIZE } from './expansion.ts';
import type { GameState } from './simulation.ts';
import { newChallenge, DAY_TICKS } from './challenge-types.ts';
import { ACTIVITY_TAGS, freshExperience } from './guest-experience.ts';
import { PACTS } from './deities.ts';
import { DISTRICT_IDS, MAX_DISTRICT_LEVEL, defaultDistrictLevels } from './districts.ts';
import { VIP_IDS, isVIPId } from './order.ts';
const finite = (n: unknown, min = -1e12, max = 1e12): n is number =>
  typeof n === 'number' && Number.isFinite(n) && n >= min && n <= max;
const integer = (n: unknown, min = 0, max = 1e12): n is number =>
  finite(n, min, max) && Number.isSafeInteger(n);
const text = (s: unknown, max = 300) =>
  typeof s === 'string' && s.length <= max;
const copy = (c: unknown) =>
  !!c &&
  typeof c === 'object' &&
  text((c as { ru?: unknown }).ru, 10000) &&
  text((c as { en?: unknown }).en, 10000);
function check(condition: unknown) {
  if (!condition) throw new Error('Повреждены данные новой кампании');
}
export function migrateChallenge(s: GameState, legacy: boolean) {
  if (legacy) {
    s.challenge = newChallenge(s.trust, s.essence, s.tick);
    s.challenge.clockVersion=undefined;
    s.challenge.daily.day=s.challenge.campaign.startDay=Math.floor(s.tick/1800)+1;
    s.challenge.campaign.crashDone = s.ghost;
    if (s.dayIncome || s.dayCosts)
      s.challenge.daily.sources.push({
        key: 'legacy-opening',
        label: 'До обновления',
        income: s.dayIncome,
        cost: s.dayCosts,
        served: 0,
      });
  }
  const c = s.challenge;
  if(c.reportClock===undefined){
    // Old issues already include the entire night; never append it a second time.
    for(const report of c.reports??[])report.nightClosed=true;
    c.reportClock='evening';
  }
  check(c.reportClock==='evening');
  check(c.campaign.ghostComment===undefined||copy(c.campaign.ghostComment));
  check(c.campaign.commentsMuted===undefined||typeof c.campaign.commentsMuted==='boolean');
  for(const k of ['commentDay','commentSequence'] as const)check(c.campaign[k]===undefined||integer(c.campaign[k],0));
  check(c.clockVersion===undefined || c.clockVersion===2);
  check(c && validWorld(c.world));
  // Existing islands acquire no retroactive debt.
  c.recovery ??= newChallenge(s.trust, s.essence).recovery;
  c.districtLevels ??= defaultDistrictLevels();
  check(
    !!c.districtLevels &&
      typeof c.districtLevels === 'object' &&
      !Array.isArray(c.districtLevels) &&
      DISTRICT_IDS.every((id) => integer(c.districtLevels![id], 1, MAX_DISTRICT_LEVEL)) &&
      Object.keys(c.districtLevels).every((k) => (DISTRICT_IDS as readonly string[]).includes(k)),
  );
  for (const k of ['debt', 'initialDebt', 'paid', 'interest', 'stigma', 'graceUntilDay'] as const)
    check(finite(c.recovery[k], 0, k === 'stigma' ? 100 : 1e12));
  check(integer(c.recovery.graceUntilDay));
  if (isReclaimed(c.world)) check(baseWorld(c.world) === reclaimedProfile(s.sectors));
  c.dungeon ??= newDungeon();
  check(Array.isArray(c.dungeon.rooms) && c.dungeon.rooms.length<=128);
  c.dungeon.rooms.forEach((r,i)=>check(r.id===i+1 && r.x===8192+r.id*24 && r.z===32 && r.size===ROOM_SIZE));
  check(c.dungeon.active===0 || c.dungeon.rooms.some(r=>r.id===c.dungeon.active));
  check(c.campaign.trainingGrant===undefined || c.campaign.trainingGrant===1_000_000);
  check(
    c.campaign &&
      ['legacy', 'prologue', 'rebuild', 'endless'].includes(
        c.campaign.phase,
      ),
  );
  check(integer(c.nextProfileId, 1) && finite(c.recommendation, 0, 100));
  for (const [list, max] of [
    [c.profiles, 500],
    [c.bookings, 80],
    [c.reviews, 100],
    [c.investigations, 60],
    [c.publishers, 3],
    [c.articles, 180],
    [c.reports, 45],
    [c.flooded, 24096],
    [c.pacts, 16],
  ] as const)
    check(Array.isArray(list) && list.length <= max);
  for (const k of ['startDay', 'stableDays'] as const)
    check(integer(c.campaign[k], 0));
  for (const k of [
    'pactTried',
    'reportRead',
    'reviewSeen',
    'stormHandled',
    'upgradeDone',
    'crashDone',
  ] as const)
    check(typeof c.campaign[k] === 'boolean');
  check(
    Array.isArray(c.campaign.districts) &&
      c.campaign.districts.length <= 4 &&
      c.campaign.districts.every((v) => integer(v, 0, 3)),
  );
  check(c.campaign.nightPracticePages === undefined || integer(c.campaign.nightPracticePages, 0, 2));
  check(c.campaign.autoExpansion===undefined || typeof c.campaign.autoExpansion==='boolean');
  if(c.campaign.project!==undefined){
    const p=c.campaign.project;
    check(p && c.campaign.phase==='prologue' && s.mission===9 && s.tutorial.briefed>=9 && integer(p.id,0,2) && !c.campaign.districts.includes(p.id));
    check(Array.isArray(p.actions)&&p.actions.length>0&&p.actions.length<=500&&integer(p.cursor,0,p.actions.length-1));
    check(integer(p.nextTick)&&typeof p.paused==='boolean'&&finite(p.estimate,0)&&finite(p.spent,0)&&[null,'funds','site'].includes(p.issue));
    for(const a of p.actions){
      check(a&&['land','sector','staff','building'].includes(a.type));
      if(a.type==='land')check(Array.isArray(a.cells)&&a.cells.length>0&&a.cells.length<=8&&a.cells.every(v=>Array.isArray(v)&&v.length===2&&v.every(n=>integer(n,-MAX_COORD+1,MAX_COORD-1))));
      else if(a.type==='sector')check(integer(a.id,0,11));
      else if(a.type==='staff')check(integer(a.count,1,80));
      else check((DISTRICT_BUILDINGS.includes(a.kind) || (a.kind==='corridor' && a.layer==='underground'))&&['surface','underground'].includes(a.layer)&&integer(a.x,-MAX_COORD+1,MAX_COORD-1)&&integer(a.z,-MAX_COORD+1,MAX_COORD-1)&&integer(a.rotation,0,3));
    }
  }
  check(
    c.campaign.peakArchiveId === null || text(c.campaign.peakArchiveId),
  );
  check(
    c.campaign.formerVIPNames &&
      Object.entries(c.campaign.formerVIPNames).every(
        ([k, v]) => isVIPId(k) && text(v, 40),
      ),
  );
  for (const k of [
    'nextWeather',
    'nextInvestigation',
    'lastPublication',
    'taxDebt',
    'taxDue',
    'lastReadDay',
    'autoBriefingBudget',
    'floodRevision',
  ] as const)
    check(finite(c[k]));
  check(
    c.taxDebt >= 0 &&
      c.autoBriefingBudget >= 0 &&
      c.autoBriefingBudget <= 10000,
  );
  check(
    typeof c.taxAutoPay === 'boolean' &&
      typeof c.secretRead === 'boolean' &&
      typeof c.evacuating === 'boolean',
  );
  const profiles = new Set<number>();
  for (const p of c.profiles) {
    check(
      integer(p.id, 1, c.nextProfileId - 1) &&
        !profiles.has(p.id) &&
        text(p.name) &&
        integer(p.age, 18, 120) &&
        integer(p.color, 0, 3) &&
        typeof p.isDwarf === 'boolean' &&
        integer(p.visits, 1) &&
        finite(p.loyalty, 0, 100) &&
        integer(p.lastDay, 1),
    );
    profiles.add(p.id);
  }
  const bookingIds = new Set<number>();
  for (const b of c.bookings) {
    check(
      integer(b.id, 1, s.nextId - 1) &&
        !bookingIds.has(b.id) &&
        profiles.has(b.profileId) &&
        integer(b.day, 1) &&
        integer(b.expires, b.day) &&
        integer(b.friends, 0, 2) &&
        (b.reservedBoat === null ||
          s.transport.boats.some((t) => t.id === b.reservedBoat)),
    );
    bookingIds.add(b.id);
  }
  check(
    new Set(c.bookings.map((b) => b.profileId)).size === c.bookings.length,
  );
  const activeProfiles = new Set<number>();
  for (const g of s.guests) {
    if (legacy || !g.experience)
      g.experience = freshExperience(c.nextProfileId++);
    const e = g.experience;
    check(
      integer(e.profileId, 1, c.nextProfileId - 1) &&
        !activeProfiles.has(e.profileId),
    );
    activeProfiles.add(e.profileId);
    for (const k of [
      'boredom',
      'highBoredom',
      'waitSeconds',
      'happinessSum',
      'samples',
      'plannedStay',
      'spent',
    ] as const)
      check(finite(e[k], 0));
    check(
      e.boredom <= 100 &&
        e.plannedStay >= 60 &&
        e.plannedStay <= 600 &&
        integer(e.visitNumber, 1) &&
        text(e.departureReason) &&
        typeof e.reviewed === 'boolean' &&
        typeof e.evacuated === 'boolean',
    );
    check(
      e.activities &&
        Object.entries(e.activities).every(
          ([k, v]) =>
            ACTIVITY_TAGS.has(k) &&
            integer(v, 0, 10000),
        ),
    );
  }
  for (const r of c.reviews)
    check(
      integer(r.id, 1, s.nextId - 1) &&
        integer(r.profileId, 1) &&
        text(r.name) &&
        integer(r.day, 1) &&
        finite(r.score, 0, 100) &&
        text(r.reason),
    );
  for (const b of s.buildings) {
    b.damage ??= 0;
    check(finite(b.damage, 0, 100));
    check(b.repairUntil === undefined || integer(b.repairUntil, 0));
    if (b.upgrades === undefined)
      b.upgrades = Array.from({ length: b.level - 1 }, (_, i) => ({
        branch: 'capacity',
        gain: 0.2,
        level: i + 2,
      }));
    check(Array.isArray(b.upgrades) && b.upgrades.length === b.level - 1);
    b.upgrades.forEach((u, i) =>
      check(
        ['capacity', 'quality', 'resilience'].includes(u.branch) &&
          finite(u.gain, 0.001, 0.5) &&
          u.level === i + 2,
      ),
    );
    check(
      b.god === undefined || ['cthulhu', 'moloch', 'dagon'].includes(b.god),
    );
  }
  for (const boat of s.transport.boats) {
    if (boat.manifest === undefined)
      boat.manifest = Array.from({ length: boat.passengers }, () => ({
        profileId: null,
        bookingId: null,
      }));
    check(
      Array.isArray(boat.manifest) &&
        boat.manifest.length === boat.passengers,
    );
    for (const p of boat.manifest)
      check(
        (p.profileId === null || profiles.has(p.profileId)) &&
          (p.bookingId === null || integer(p.bookingId, 1, s.nextId - 1)),
      );
  }
  check(
    c.publishers.length === 3 &&
      new Set(c.publishers.map((p) => p.id)).size === 3,
  );
  for (const p of c.publishers)
    check(
      integer(p.id, 0, 2) &&
        typeof p.owned === 'boolean' &&
        typeof p.funded === 'boolean' &&
        integer(p.paidDay) &&
        integer(p.campaigns),
    );
  const invIds = new Set<number>();
  for (const i of c.investigations) {
    check(
      integer(i.id, 1, s.nextId - 1) &&
        !invIds.has(i.id) &&
        integer(i.reporter, 0, 5) &&
        integer(i.publisher, 0, 2) &&
        ['missing', 'tax', 'service', 'damage', 'deal'].includes(i.topic) &&
        finite(i.progress, 0, 100) &&
        ['research', 'warning', 'published', 'closed'].includes(i.stage),
    );
    invIds.add(i.id);
    for (const k of [
      'started',
      'deadline',
      'closedUntil',
      'bribePrice',
      'bribeRoll',
    ] as const)
      check(finite(i[k], 0));
    check(
      i.bribeRoll < 1 &&
        typeof i.bribeTried === 'boolean' &&
        typeof i.briefed === 'boolean' &&
        typeof i.finePaid === 'boolean' &&
        (i.inspectionDue === null || finite(i.inspectionDue, 0)),
    );
    check(
      Array.isArray(i.usedPacts) &&
        i.usedPacts.length <= 6 &&
        new Set(i.usedPacts).size === i.usedPacts.length &&
        i.usedPacts.every((p) => Object.hasOwn(PACTS, p)),
    );
  }
  for (const p of c.pacts)
    check(
      integer(p.id, 1, s.nextId - 1) &&
        Object.hasOwn(PACTS, p.kind) &&
        (p.target === null || invIds.has(p.target)) &&
        finite(p.until, 0) &&
        finite(p.strength, 0, 2),
    );
  check(
    c.godCooldowns &&
      Object.entries(c.godCooldowns).every(
        ([k, v]) =>
          ['cthulhu', 'moloch', 'dagon'].includes(k) && finite(v, 0),
      ),
  );
  for (const a of c.articles)
    check(
      integer(a.id, 1, s.nextId - 1) &&
        integer(a.day, 1) &&
        integer(a.source, -1, 2) &&
        (a.reporter === null || integer(a.reporter, 0, 5)) &&
        copy(a.headline) &&
        copy(a.body) &&
        integer(a.plate, 0, 3) &&
        ['public', 'order'].includes(a.visibility) &&
        text(a.topic),
    );
  if (c.weather) {
    const w = c.weather;
    check(
      integer(w.id, 1, s.nextId - 1) &&
        ['storm', 'flood', 'heat'].includes(w.kind) &&
        finite(w.severity, 0.1, 3) &&
        [w.forecast, w.start, w.peak, w.end].every((v) => finite(v, 0)) &&
        w.start >= w.forecast &&
        w.peak >= w.start &&
        w.end > w.peak &&
        ['forecast', 'active', 'recovery'].includes(w.stage) &&
        typeof w.applied === 'boolean' &&
        typeof w.tutorial === 'boolean',
    );
  }
  const cells = new Set<string>();
  for (const f of c.flooded) {
    const key = `${f.x},${f.z}`;
    check(
      integer(f.x, -MAX_COORD, MAX_COORD) &&
        integer(f.z, -MAX_COORD, MAX_COORD) &&
        finite(f.depth, 0, 10) &&
        !cells.has(key),
    );
    cells.add(key);
  }
  const validSources = (sources: unknown) =>
    Array.isArray(sources) &&
    sources.length <= 6000 &&
    sources.every(
      (r) =>
        r &&
        text(r.key) &&
        text(r.label) &&
        finite(r.income, 0) &&
        finite(r.cost, 0) &&
        integer(r.served),
    );
  const validSecret = (sources: unknown) =>
    Array.isArray(sources) &&
    sources.length <= 6000 &&
    sources.every((r) => r && text(r.label) && finite(r.amount));
  check(
    c.daily &&
      integer(c.daily.day, 1) &&
      finite(c.daily.trustStart, 0, 100) &&
      finite(c.daily.essenceStart, 0) &&
      validSources(c.daily.sources) &&
      validSecret(c.daily.secretSources),
  );
  for (const k of [
    'visitors',
    'departures',
    'reviewSum',
    'construction',
    'funding',
  ] as const)
    check(finite(c.daily[k]));
  const contributors = (rows: unknown) =>
    Array.isArray(rows) &&
    rows.length <= 250 &&
    rows.every((r) => r && text(r.name) && finite(r.amount, 0));
  check(contributors(c.daily.contributors));
  for (const r of c.reports) {
    check(r.nightClosed===undefined||typeof r.nightClosed==='boolean');
    check(
      integer(r.day, 1) &&
        text(r.phase) &&
        validSources(r.sources) &&
        contributors(r.contributors) &&
        r.secret &&
        validSecret(r.secret.sources) &&
        Array.isArray(r.articles) &&
        r.articles.every((id) => integer(id, 1, s.nextId - 1)),
    );
    for (const k of [
      'income',
      'cost',
      'construction',
      'funding',
      'cash',
      'trust',
      'trustChange',
      'visitors',
      'departures',
      'averageReview',
      'recommendation',
    ] as const)
      check(finite(r[k]));
    for (const k of [
      'start',
      'end',
      'earned',
      'spent',
      'followers',
      'capacity',
    ] as const)
      check(finite(r.secret[k], 0));
    check(
      Array.isArray(r.secret.vipNames) &&
        r.secret.vipNames.length <= VIP_IDS.length &&
        r.secret.vipNames.every((n) => text(n, 40)),
    );
  }
  if(c.clockVersion===undefined) {
    // Preserve the date and sun position; scale absolute event times, not money or guest age.
    const scale=(n:number)=>Math.round(n*DAY_TICKS/1800);
    s.tick=scale(s.tick);
    for(const b of s.buildings)if(b.repairUntil!==undefined)b.repairUntil=scale(b.repairUntil);
    for(const k of ['nextWeather','nextInvestigation','lastPublication'] as const)c[k]=scale(c[k]);
    if(c.weather)for(const k of ['forecast','start','peak','end'] as const)c.weather[k]=scale(c.weather[k]);
    for(const i of c.investigations){for(const k of ['started','deadline','closedUntil'] as const)i[k]=scale(i[k]);if(i.inspectionDue!==null)i.inspectionDue=scale(i.inspectionDue);}
    for(const p of c.pacts)p.until=scale(p.until);
    for(const k of Object.keys(c.godCooldowns))c.godCooldowns[k]=scale(c.godCooldowns[k]);
    c.clockVersion=2;
  }
  // Retire paid corridor tiles after validating their legacy records. Each tile is refunded once.
  const passages = s.buildings.filter(b => b.kind === 'corridor');
  if (passages.length) {
    s.cash += passages.reduce((total, b) => total + (b.purchaseCost ?? CATALOG.corridor.cost), 0);
    s.buildings = s.buildings.filter(b => b.kind !== 'corridor');
    s.revision++;
  }
  // Translate the old action cursor before removing planned tiles, so paid work never replays.
  const project = c.campaign.project;
  const passage = (action: DistrictAction) => action.type === 'building' && action.kind === 'corridor';
  if (project?.actions.some(passage)) {
    const activePassage = passage(project.actions[project.cursor]);
    const pending = project.actions.slice(project.cursor).filter(passage).length;
    project.cursor -= project.actions.slice(0, project.cursor).filter(passage).length;
    project.actions = project.actions.filter(action => !passage(action));
    project.estimate = Math.max(project.spent, project.estimate - pending * CATALOG.corridor.cost);
    if (activePassage && project.issue !== null) {
      project.paused = false;
      project.issue = null;
    }
    if (project.cursor === project.actions.length) completeDistrict(s, project.id);
  }
  s.version = 2;
  return s;
}
