import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import {
  createCampaignState,
  readNightPractice,
  rebirth,
  buildDistrict,
  trainingForecast,
} from '../lib/game/campaign.ts';
import { suggestedCell,nextGuide } from '../lib/game/progression.ts';
import { DAY_TICKS, copy } from '../lib/game/challenge-types.ts';
import { article, closeDaily } from '../lib/game/media.ts';
import {
  openInvestigation,
  investigationChance,
} from '../lib/game/investigations.ts';
import {
  reviewVisit,
  reserveReturning,
  reviewDemand,
} from '../lib/game/guest-experience.ts';
import { forecastWeather, stepDisasters,undergroundWater } from '../lib/game/disasters.ts';
import { floodMap } from '../lib/game/flood-grid.ts';
import { upgradeRange, upgradeBranches } from '../lib/game/upgrades.ts';
import { CATALOG } from '../lib/game/content.ts';
import { DIFFICULTIES } from '../lib/game/difficulty.ts';
import { brief, place, park, ticks, solve, night } from './fixtures.mjs';

function connected(sim, kind) {
  const cell = suggestedCell(sim, kind);
  assert.ok(cell, `No valid site for ${kind}`);
  const id = place(sim, kind, ...cell, CATALOG[kind].layer ?? 'surface');
  return sim.state.buildings.find((b) => b.id === id);
}
function expanded(difficulty = 'standard') {
  const s = createCampaignState(difficulty);
  s.started = true;
  s.mission = 9;
  s.tutorial = { briefed: 9, page: 0 };
  s.cash = 400000;
  s.staff = 70;
  s.essence = 500;
  return new Simulation(s);
}

test('campaign guides point to the missing statue, existing upgrade and weather defenses',()=>{
 const sim=expanded();connected(sim,'pier');connected(sim,'cafe');connected(sim,'entrance');connected(sim,'hall');sim.state.mission=5;sim.state.tutorial.briefed=5;assert.equal(nextGuide(sim).kind,'statue');sim.state.mission=6;sim.state.tutorial.briefed=6;assert.equal(nextGuide(sim).target,'upgrade');sim.state.mission=7;sim.state.tutorial.briefed=7;assert.equal(nextGuide(sim).kind,'weatherStation');connected(sim,'weatherStation');assert.equal(nextGuide(sim).kind,'pump');
});

test('floodproofing an existing entrance closes its water path without replacing rooms or duplicating the free statue',()=>{
 const sim=park();const entry=place(sim,'entrance',12,19);const hallId=place(sim,'hall',11,15,'underground'),hall=sim.state.buildings.find(b=>b.id===hallId);sim.state.challenge.flooded=[{x:12,z:19,depth:.7}];sim.state.revision++;
 assert.equal(undergroundWater(sim,hall),.7);const cash=sim.state.cash,free=sim.state.order.freeStatues;assert.ok(sim.sealEntrance(entry));assert.equal(cash-sim.state.cash,CATALOG.sealedEntrance.cost-CATALOG.entrance.cost);assert.equal(undergroundWater(sim,hall),0);assert.equal(sim.state.order.freeStatues,free);assert.equal(sim.sealEntrance(entry),false);assert.ok(parseSave(JSON.stringify(sim.state)));
});

test('every recovery difficulty can fund a first attraction through actual visitor income',()=>{
 for(const difficulty of ['relaxed','standard','challenging']){
  const peak=expanded(difficulty);peak.state.mission=10;peak.state.tutorial.briefed=10;const sim=new Simulation(rebirth(peak,'fixture-peak'));brief(sim);connected(sim,'pier');connected(sim,'cafe');
  assert.equal(sim.missionDone(),false);assert.equal(sim.claimMission(),false);
  for(let n=0;n<DAY_TICKS*3&&sim.state.cash<CATALOG.toilet.cost+150;n++)sim.step();connected(sim,'toilet');
  for(let n=0;n<DAY_TICKS*3&&sim.state.cash<650;n++)sim.step();assert.ok(sim.state.cash>=600,difficulty);connected(sim,'ringToss');
  ticks(sim,DAY_TICKS*3);assert.ok(sim.state.challenge.reports.some(r=>r.income>r.cost),difficulty);assert.equal(sim.state.bankruptDays,0);assert.ok(parseSave(JSON.stringify(sim.state)));console.log('Rebuild',difficulty,'cash',Math.round(sim.state.cash),'reputation',Math.round(sim.state.trust));
 }
});

test('a statue upgrade increases actual daily yield even with a single follower',()=>{
 const sim=park();place(sim,'entrance',12,19);const id=place(sim,'statue',10,17,'underground');sim.state.order.followers.push({id:sim.state.nextId++,statueId:id,name:'Adult guest',joinedDay:1});sim.state.essence=100;const before=sim.statueYield(id);assert.ok(sim.upgrade(id,'quality'));assert.ok(sim.statueYield(id)>before);assert.ok(parseSave(JSON.stringify(sim.state)));
});

test('compact start has a legal pier and connected chapel; v1 keeps legacy geography', () => {
  const sim = new Simulation(createCampaignState());
  brief(sim);
  connected(sim, 'pier');
  assert.ok(sim.operational('chapel'));
  assert.equal(sim.size, 64);
  assert.equal(
    parseSave(JSON.stringify(sim.state)).challenge.world.base,
    'reclaimed:0',
  );
  const old = structuredClone(park().state);
  old.version = 1;
  delete old.challenge;
  const restored = parseSave(JSON.stringify(old));
  assert.equal(restored.challenge.world, 'legacy');
  assert.equal(restored.buildings.length, old.buildings.length);
  assert.equal(restored.cash, old.cash);
});
test('a daily issue captures that day’s events and sources and settles exactly once', () => {
  const sim = park();
  article(
    sim,
    -1,
    copy('Тест', 'Test'),
    copy('Событие дня', 'Event of the day'),
  );
  sim.pay(150, 'Кафе', 'income', 31);
  sim.pay(-25, 'Закупки', 'operations');
  sim.state.tick = DAY_TICKS/2;
  closeDaily(sim);
  const r = sim.state.challenge.reports[0];
  assert.equal(r.day, 1);
  assert.equal(r.income, 150);
  assert.equal(r.articles.length, 1);
  assert.equal(r.sources.find((r) => r.key === '31').income, 150);
  assert.equal(r.construction, 8950);
  const cash = sim.state.cash;
  closeDaily(sim);
  assert.equal(sim.state.challenge.reports.length, 1);
  assert.equal(sim.state.cash, cash);
});
test('upgrade spends adrenochrome, always improves its advertised range, and persists its roll', () => {
  const sim = park(),
    cafe = sim.state.buildings.find((b) => b.kind === 'cafe');
  sim.state.essence = 100;
  const cash = sim.state.cash,
    range = upgradeRange('quality', 1);
  assert.ok(sim.upgrade(cafe.id, 'quality'));
  assert.equal(sim.state.cash, cash);
  assert.equal(sim.state.essence, 70);
  assert.ok(
    cafe.upgrades[0].gain >= range.min && cafe.upgrades[0].gain <= range.max,
  );
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.deepEqual(restored.state, sim.state);
  assert.deepEqual(upgradeBranches({ kind: 'airport' }), ['resilience']);
  assert.equal(sim.upgrade(cafe.id, 'nonsense'), false);
});
test('hard mode supports more simultaneous reporters but cheaper, easier individual deals', () => {
  const easy = expanded('relaxed'),
    hard = expanded('challenging');
  easy.state.challenge.campaign.phase = 'rebuild';
  hard.state.challenge.campaign.phase = 'rebuild';
  // Six reporters require several serious unresolved topics, not six copies of a mild complaint.
  for (const sim of [easy, hard]) {
    sim.state.tick = DAY_TICKS * 4;
    sim.state.challenge.recommendation = 0;
    sim.state.challenge.taxDebt = 1000;
    sim.state.incidents = Array.from({length: 4}, (_, n) => ({id:sim.state.nextId++, title:n<2?'Огласка сомнительной сделки':'Сообщение об исчезновении', evidence:1, day:1}));
    sim.state.heat=100;
  }
  const a = openInvestigation(easy),
    b = openInvestigation(hard);
  assert.ok(b.bribePrice < a.bribePrice);
  assert.ok(investigationChance(hard, b) > investigationChance(easy, a));
  for (let i = 0; i < 10; i++) {
    openInvestigation(easy);
    openInvestigation(hard);
  }
  assert.equal(easy.state.challenge.investigations.length, 1);
  assert.equal(hard.state.challenge.investigations.length, 6);
});
test('reporter deal cannot reroll after reload or charge twice', () => {
  const sim = park();
  sim.state.challenge.recommendation = 50;
  const i = openInvestigation(sim);
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.ok(sim.bribeJournalist(i.id));
  assert.ok(restored.bribeJournalist(i.id));
  assert.deepEqual(restored.state, sim.state);
  const cash = sim.state.cash;
  assert.equal(sim.bribeJournalist(i.id), false);
  assert.equal(sim.state.cash, cash);
});
test('Dagon’s storm creates separate public mystery and private pact records', () => {
  const sim = park();
  sim.state.essence = 300;
  place(sim, 'entrance', 12, 19);

  const id = place(sim, 'statue', 10, 17, 'underground');
  assert.ok(sim.setStatueGod(id, 'dagon'));
  const i = openInvestigation(sim, true);
  night(sim);
  assert.equal(sim.invokeGod('vanishing', i.id), true);
  assert.equal(i.stage, 'closed');
  assert.ok(
    sim.state.challenge.articles.some(
      (a) => a.visibility === 'public' && a.topic === 'mystery',
    ),
  );
  assert.ok(
    sim.state.challenge.articles.some(
      (a) => a.visibility === 'order' && a.topic === 'pact',
    ),
  );
  assert.equal(sim.state.essence, 230);
  assert.equal(typeof sim.invokeGod('vanishing', i.id), 'string');
});
test('acquired newspapers pay upkeep; Island Daily does not; unfunded protection stops', () => {
  const sim = park();
  sim.state.cash = 100000;
  connected(sim, 'newsOffice');
  assert.equal(sim.buyPublisher(0), true);
  const p = sim.state.challenge.publishers[0];
  assert.equal(sim.buyPublisher(0), false);
  sim.state.tick = DAY_TICKS;
  const before = sim.state.cash;
  closeDaily(sim);
  assert.equal(before - sim.state.cash, 220);
  assert.equal(p.campaigns, 1);
  assert.ok(
    sim.state.challenge.articles.some(
      (a) => a.source === 0 && a.topic === 'defense',
    ),
  );
  sim.state.tick += DAY_TICKS;
  sim.state.cash = 0;
  closeDaily(sim);
  assert.equal(p.funded, false);
  assert.equal(sim.state.cash, 0);
});
test('departures leave one visit-average review; unhappy guests reduce future demand', () => {
  const sim = park();
  ticks(sim, 400);
  const g = sim.state.guests[0];
  assert.ok(g);
  g.happiness = 5;
  g.experience.happinessSum = 10;
  g.experience.samples = 100;
  g.experience.boredom = 100;
  const demand = reviewDemand(sim);
  reviewVisit(sim, g);
  reviewVisit(sim, g);
  assert.equal(sim.state.challenge.reviews.length, 1);
  assert.ok(reviewDemand(sim) < demand);
  assert.equal(sim.state.challenge.bookings.length, 0);
});
test('return bookings reserve real seats once and retain a named profile', () => {
  const sim = park();
  sim.state.challenge.profiles = [
    {
      id: 1,
      name: 'Test Guest',
      age: 45,
      color: 1,
      isDwarf: true,
      visits: 1,
      loyalty: 95,
      lastDay: 1,
    },
  ];
  sim.state.challenge.nextProfileId = 2;
  sim.state.challenge.bookings = [
    {
      id: sim.state.nextId++,
      profileId: 1,
      day: 1,
      expires: 4,
      friends: 2,
      reservedBoat: null,
    },
  ];
  const a = reserveReturning(sim, 900, 4),
    b = reserveReturning(sim, 901, 4);
  assert.equal(a.length, 4);
  assert.equal(a.filter((p) => p.profileId === 1).length, 1);
  assert.equal(b.filter((p) => p.profileId === 1).length, 0);
  assert.equal(sim.state.challenge.bookings[0].reservedBoat, 900);
});
test('a closed ring of seawalls protects locally; removing one opens a water path', () => {
  const sim = park();
  sim.state.cash = 100000;
  const ring = [];
  for (let x = 11; x <= 15; x++)
    for (let z = 9; z <= 13; z++)
      if (x === 11 || x === 15 || z === 9 || z === 13) {
        const b = {
          id: sim.state.nextId++,
          kind: 'seawall',
          x,
          z,
          rotation: 0,
          layer: 'surface',
          earned: 0,
          served: 0,
          price: 0,
          level: 1,
          damage: 0,
          upgrades: [],
        };
        ring.push(b);
      }
  sim.state.buildings.push(...ring);
  sim.state.revision++;
  const dry = floodMap(sim, 1.3);
  assert.equal(
    dry.some((c) => c.x === 13 && c.z === 11),
    false,
  );
  sim.state.buildings = sim.state.buildings.filter(
    (b) => b !== ring.find((b) => b.x === 11 && b.z === 11),
  );
  sim.state.revision++;
  assert.ok(floodMap(sim, 1.3).some((c) => c.x === 13 && c.z === 11));
});
test('disaster peak damage is charged once and repair waits for its saved finish time', () => {
  const sim = park();
  forecastWeather(sim, 'storm');
  const w = sim.state.challenge.weather;
  sim.state.tick = w.peak;
  stepDisasters(sim);
  const b = sim.state.buildings.find((b) => (b.damage ?? 0) > 0);
  assert.ok(b);
  const damage = b.damage;
  stepDisasters(sim);
  assert.equal(b.damage, damage);
  assert.ok(sim.repair(b.id));
  const cash = sim.state.cash;
  assert.equal(sim.repair(b.id), false);
  assert.equal(sim.state.cash, cash);
  sim.state.tick = b.repairUntil;
  stepDisasters(sim);
  assert.equal(b.damage, 0);
});
test('rebirth requires archive id and resets only the new run, retaining difficulty and Order names', () => {
  const sim = expanded('challenging');
  sim.state.mission = 10;
  sim.state.tutorial.briefed = 10;
  sim.state.vip = [
    { id: 'chef', status: 'member', remaining: 0, orderName: 'Night Owl' },
  ];
  const before = JSON.stringify(sim.state);
  assert.equal(rebirth(sim, ''), null);
  const s = rebirth(sim, 'peak-test');
  assert.ok(s);
  assert.equal(s.cash, DIFFICULTIES[s.difficulty].rebuildCash);
  assert.equal(s.challenge.campaign.phase, 'rebuild');
  assert.equal(s.challenge.campaign.formerVIPNames.chef, 'Night Owl');
  assert.equal(s.ghost, true);
  assert.equal(s.guests.length, 0);
  assert.equal(s.sectors.length, 0);
  assert.equal(JSON.stringify(sim.state), before);
  assert.equal(rebirth(new Simulation(s), 'again'), null);
  assert.ok(parseSave(JSON.stringify(s)));
});
test('funded district projects are finite, use valid nonoverlapping cells and expand the island', () => {
  const sim = expanded();
  connected(sim, 'pier');
  assert.ok(sim.isOpen());
  connected(sim, 'entrance');

  for (const id of [0, 1, 2]) { assert.ok(buildDistrict(sim, id)); for(let t=0;sim.state.challenge.campaign.project&&t<3000;t++)sim.step(); assert.equal(sim.state.challenge.campaign.project,undefined); }
  assert.equal(sim.state.challenge.world.cells.length, 384);
  assert.equal(buildDistrict(sim, 0), false);
  assert.ok(
    sim.state.buildings.filter((b) => !['path', 'corridor'].includes(b.kind))
      .length >= 30,
  );
  assert.ok(parseSave(JSON.stringify(sim.state)));
  console.log(
    'Districts:',
    sim.state.buildings.length,
    'objects;',
    sim.state.buildings.filter(
      (b) =>
        sim.status(b) === 'Работает' &&
        !['path', 'corridor', 'house', 'chapel'].includes(b.kind),
    ).length,
    'operational facilities',
  );
});

test('new prologue reaches the funded empire and archived rebirth using normal game actions', () => {
  const sim = new Simulation(createCampaignState());
  const finish = () => {
    assert.ok(sim.missionDone(), `Mission ${sim.state.mission} unfinished`);
    assert.ok(sim.claimMission());
    brief(sim);
  };
  const runUntil = (predicate, max = 10000) => {
    for (let n = 0; n < max && !predicate(); n++) sim.step();
    assert.ok(predicate(), `Timed out in mission ${sim.state.mission}`);
  };
  const staff = () => {
    const count = sim.state.buildings.filter(
      (b) => CATALOG[b.kind].need,
    ).length;
    while (sim.state.staff < count) assert.ok(sim.hire());
  };
  brief(sim);
  connected(sim, 'pier');

  finish();
  connected(sim, 'cafe');
  connected(sim, 'toilet');
  finish();
  connected(sim, 'generator');
  connected(sim, 'carousel');
  finish();
  runUntil(
    () =>
      sim.state.challenge.reports.length > 0 &&
      sim.state.challenge.reviews.length > 0,
  );
  sim.state.challenge.campaign.reportRead = true;
  finish();
  assert.equal(sim.startMini('ceremony'), null);
  solve(sim);
  finish();
  connected(sim, 'entrance');

  connected(sim, 'hall');
  connected(sim, 'statue');
  assert.ok(readNightPractice(sim,'portal'));
  assert.ok(readNightPractice(sim,'mirror'));
  finish();
  assert.equal(sim.expand(4),false); // The first island must support every lesson without expansion.
  connected(sim, 'airport');
  connected(sim, 'bungalow');
  staff();
  assert.ok(
    sim.upgrade(
      sim.state.buildings.find((b) => b.kind === 'cafe').id,
      'quality',
    ),
  );
  assert.equal(sim.upgradeDistrict('commerce'), null);
  assert.equal(sim.invite('singer'), null);
  runUntil(() => sim.state.vip.some((v) => v.status === 'member'));
  finish();
  connected(sim, 'weatherStation');
  connected(sim, 'pump');
  connected(sim, 'seawall');
  assert.ok(trainingForecast(sim));
  runUntil(() => !sim.state.challenge.weather, 5000);

  finish();
  const inv = sim.state.challenge.investigations.find(
    (i) => i.stage === 'research',
  );
  assert.ok(inv);
  night(sim);
  assert.equal(sim.invokeGod('dream', inv.id), true);
  finish();
  runUntil(() => sim.state.challenge.campaign.districts.length === 3);
  assert.equal(sim.state.vip.filter(v=>v.status==='member').length,2);
  brief(sim);
  assert.equal(sim.state.mission, 10);
  assert.equal(sim.claimMission(), false);
  const next = rebirth(sim, 'verified-peak');
  assert.ok(next);
  assert.ok(parseSave(JSON.stringify(sim.state)));
  assert.ok(parseSave(JSON.stringify(next)));
  console.log(
    'Prologue reached peak on day',
    sim.day,
    'with',
    sim.state.buildings.length,
    'objects, cash',
    Math.round(sim.state.cash),
  );
});
