import test from 'node:test';
import assert from 'node:assert/strict';
import {
  Simulation,
  createState,
  parseSave,
  DAY_SECONDS,
} from '../lib/game/simulation.ts';
import { CATALOG } from '../lib/game/content.ts';
import {
  boatPose,
  dockPosition,
  FLIGHT_LANDING,
} from '../lib/game/transport.ts';
import { isLand } from '../lib/game/content.ts';
import {
  park,
  place,
  ticks,
  solve,
  chapterPark,
  unlocked,
  brief,
  night,
} from './fixtures.mjs';
import {
  BUILDING_STAGE,
  BRIEFINGS,
  buildingUnlocked,
  featureUnlocked,
  suggestedCell,
} from '../lib/game/progression.ts';

test('invalid construction is atomic; valid construction charges exactly once', () => {
  const sim = unlocked(),
    before = JSON.stringify(sim.state);
  assert.equal(sim.build('cafe', 0, 0, 'surface').ok, false);
  assert.equal(JSON.stringify(sim.state), before);
  place(sim, 'cafe', 17, 8);
  assert.equal(sim.state.cash, 25000 - CATALOG.cafe.cost);
  const after = JSON.stringify(sim.state);
  assert.equal(sim.build('cafe', 17, 8, 'surface').ok, false);
  assert.equal(JSON.stringify(sim.state), after);
});
test('park must have a connected coastal pier before opening', () => {
  const sim = new Simulation();
  brief(sim);
  assert.equal(sim.isOpen(), false);
  assert.equal(sim.build('pier', 17, 10, 'surface').ok, false);
  place(sim, 'pier', 15, 4);
  assert.equal(sim.isOpen(), true);
  assert.equal(sim.admissionsStatus(), 'open');
});
test('disconnected service never earns money', () => {
  const sim = park(),
    id = place(sim, 'gift', 22, 10);
  ticks(sim, 1300);
  const b = sim.state.buildings.find((b) => b.id === id);
  assert.equal(b.earned, 0);
  assert.equal(b.served, 0);
  assert.notEqual(sim.status(b), 'Работает');
});
test('real guests spend finite budgets and income is accounted in the ledger', () => {
  const sim = park();
  ticks(sim, 800);
  assert.ok(sim.state.totalVisitors > 0);
  assert.ok(sim.state.totalServices > 0);
  assert.ok(sim.state.revenue > sim.state.totalVisitors * sim.state.ticket);
  assert.ok(sim.state.guests.every((g) => g.budget >= 0));
  const initial = 25000;
  assert.equal(
    sim.state.cash,
    initial + sim.state.ledger.reduce((n, l) => n + l.amount, 0),
  );
});
test('power and staff constraints disable affected services', () => {
  const sim = unlocked();
  place(sim, 'pier', 15, 4);
  place(sim, 'cafe', 17, 8);
  const ride = place(sim, 'carousel', 17, 14);
  assert.equal(
    sim.status(sim.state.buildings.find((b) => b.id === ride)),
    'Не хватает мощности',
  );
  place(sim, 'generator', 14, 8);
  assert.equal(
    sim.status(sim.state.buildings.find((b) => b.id === ride)),
    'Работает',
  );
  place(sim, 'toilet', 17, 11);
  const hotel = place(sim, 'bungalow', 14, 17);
  assert.equal(
    sim.status(sim.state.buildings.find((b) => b.id === hotel)),
    'Нужен сотрудник',
  );
  sim.hire();
  assert.equal(
    sim.status(sim.state.buildings.find((b) => b.id === hotel)),
    'Работает',
  );
});
test('save/load resumes deterministic state across a day boundary', () => {
  const a = park();
  ticks(a, DAY_SECONDS*10-150);
  const b = new Simulation(parseSave(JSON.stringify(a.state)));
  ticks(a, 700);
  ticks(b, 700);
  assert.deepEqual(a.state, b.state);
  assert.equal(a.state.history.length, 1);
});
test('same seed and player actions produce identical simulations', () => {
  const a = park(),
    b = park();
  ticks(a, 2400);
  ticks(b, 2400);
  assert.deepEqual(a.state, b.state);
});
test('mini-game pauses the island, persists its puzzle and only awards once', () => {
  const sim = park();
  assert.equal(sim.startMini('ceremony'), null);
  const tick = sim.state.tick;
  ticks(sim, 100);
  assert.equal(sim.state.tick, tick);
  const clone = new Simulation(parseSave(JSON.stringify(sim.state)));
  const r = solve(sim),
    r2 = solve(clone);
  assert.ok(r.success);
  assert.deepEqual(r, r2);
  assert.deepEqual(sim.state, clone.state);
  const essence = sim.state.essence;
  assert.equal(sim.finishMini(), false);
  assert.equal(sim.state.essence, essence);
  assert.ok(sim.startMini('ceremony'));
});
test('a hall operates anywhere below ground while an entrance works', () => {
  const sim = park();
  const entry = place(sim, 'entrance', 12, 19);
  const id = place(sim, 'hall', 11, 15, 'underground');
  const hall = sim.state.buildings.find(b => b.id === id);
  assert.equal(sim.status(hall), 'Работает');
  const entrance = sim.state.buildings.find(b => b.id === entry);
  entrance.damage = 80;
  assert.equal(sim.status(hall), 'Подземный вход закрыт');
  entrance.damage = 0;
  assert.equal(sim.status(hall), 'Работает');
});
test('VIP contract evaluates live facilities then grants membership', () => {
  const sim = park();
  place(sim, 'airport', 9, 17);
  place(sim, 'bungalow', 14, 17);
  sim.hire();
  assert.equal(sim.invite('singer'), null);
  ticks(sim, 630);
  assert.equal(sim.state.vip[0].status, 'member');
  assert.ok(sim.prestige() >= 20);
});
test('chef contract fails if its bungalow is sold during the visit', () => {
  const sim = park();
  place(sim, 'airport', 9, 17);
  place(sim, 'water', 15, 11);
  const bungalow = place(sim, 'bungalow', 14, 17);
  sim.hire();
  assert.equal(sim.invite('chef'), null);
  assert.equal(sim.remove(bungalow), null);
  ticks(sim, 630);
  assert.equal(sim.state.vip[0].status, 'failed');
  assert.equal(sim.state.influence, 5);
});
test('chapter transition preserves buildings and creates ghost mentor state', () => {
  const sim = park();
  sim.state.mission = 7;
  sim.state.tutorial.briefed = 7;
  const buildings = JSON.stringify(sim.state.buildings),
    trust = sim.state.trust;
  assert.equal(sim.claimMission(), true);
  assert.equal(sim.state.ghost, true);
  assert.equal(sim.state.mission, 8);
  assert.equal(sim.state.trust, trust - 24);
  assert.equal(JSON.stringify(sim.state.buildings), buildings);
  assert.equal(sim.state.incidents.length, 1);
});
test('incident resolutions consume resources and cannot be repeated', () => {
  const sim = park();
  sim.state.incidents = [
    { id: sim.state.nextId++, title: 'Test incident', evidence: 1, day: 1 },
  ];
  const id = sim.state.incidents[0].id,
    cash = sim.state.cash;
  assert.equal(sim.resolveIncident(id, 'audit'), true);
  assert.equal(sim.state.cash, cash - 700);
  assert.equal(sim.resolveIncident(id, 'audit'), false);
  assert.equal(sim.state.cash, cash - 700);
});
test('demolition protects paths used by guests', () => {
  const sim = park();
  sim.spawn();
  ticks(sim, 145);
  const path = sim.state.buildings.find((b) => b.kind === 'path');
  assert.ok(sim.remove(path.id));
  sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);
  ticks(sim, 1400);
  assert.equal(sim.state.guests.length, 0);
  assert.equal(sim.remove(path.id), null);
});
test('import rejects malformed versions, numbers and underage agents', () => {
  assert.throws(() => parseSave('{'));
  const s = createState();
  s.version = 99;
  assert.throws(() => parseSave(JSON.stringify(s)));
  const t = createState();
  t.cash = null;
  assert.throws(() => parseSave(JSON.stringify(t)));
  const sim = park();
  sim.spawn();
  ticks(sim, 145);
  sim.state.guests[0].age = 12;
  assert.throws(() => parseSave(JSON.stringify(sim.state)));
});
test('longer economy simulation stays finite and persists successfully', () => {
  const sim = park();
  ticks(sim, DAY_SECONDS * 10 * 10);
  assert.ok(Number.isFinite(sim.state.cash));
  assert.ok(
    sim.state.guests.every(
      (g) => Number.isFinite(g.happiness) && g.budget >= 0,
    ),
  );
  assert.equal(sim.state.history.length, 10);
  assert.deepEqual(parseSave(JSON.stringify(sim.state)), sim.state);
});
test('import rejects overlapping buildings and malformed UI text', () => {
  const sim = park();
  sim.state.buildings[1].x = sim.state.buildings[0].x;
  sim.state.buildings[1].z = sim.state.buildings[0].z;
  assert.throws(() => parseSave(JSON.stringify(sim.state)));
  const other = park();
  other.state.ledger[0].label = { bad: 'value' };
  assert.throws(() => parseSave(JSON.stringify(other.state)));
});

test('campaign progresses from opening to recovery without state cheats', () => {
  const sim = chapterPark();
  assert.equal(sim.state.mission, 7);
  sim.claimMission();
  brief(sim);
  sim.resolveIncident(sim.state.incidents[0].id, 'audit');
  sim.festival();
  assert.equal(sim.claimMission(), true);
  assert.equal(sim.state.mission, 9);
  assert.equal(sim.state.ghost, true);
  brief(sim);
  assert.equal(sim.state.tutorial.briefed, 9);
});
test('adult portal removes exactly its target and creates an abstract case', () => {
  const sim = chapterPark();
  if(sim.day===sim.state.lastOperationDay)ticks(sim,DAY_SECONDS*10-sim.state.tick%(DAY_SECONDS*10));
  for(let wait=0;!sim.state.guests.some(g=>g.status!=='leaving')&&wait<1200;wait++)sim.step();
  const target = sim.state.guests.find(g=>g.status!=='leaving');
  night(sim,target);
  assert.ok(target.age >= 18);
  assert.equal(sim.startMini('portal', target.id), null);
  const count = sim.state.guests.length,
    heat = sim.state.heat;
  const r = solve(sim);
  assert.equal(r.success, true);
  assert.equal(r.amount, 28);
  assert.equal(sim.state.guests.length, count - 1);
  assert.equal(
    sim.state.guests.some((g) => g.id === target.id),
    false,
  );
  assert.equal(sim.state.heat, heat + 14);
  assert.equal(sim.state.incidents.length, 1);
});
test('failed program fines once and magical archive spends only its resource', () => {
  const sim = park();
  sim.startMini('ceremony');
  const before = sim.state.cash;
  assert.equal(sim.finishMini().success, false);
  assert.equal(sim.state.cash, before - 180);
  assert.equal(sim.state.heat, 12);
  sim.state.essence = 20;
  const cash = sim.state.cash;
  assert.equal(sim.resolveIncident(sim.state.incidents[0].id, 'archive'), true);
  assert.equal(sim.state.essence, 0);
  assert.equal(sim.state.cash, cash);
  assert.equal(sim.state.incidents.length, 0);
  assert.equal(sim.state.heat, 17);
});

test('new islands unlock only after the complete briefing and reject early commands atomically', () => {
  const sim = new Simulation();
  const before = JSON.stringify(sim.state);
  assert.equal(sim.build('pier', 15, 4, 'surface').ok, false);
  assert.equal(sim.hire(), false);
  assert.equal(sim.expand(1), false);
  assert.ok(sim.invite('singer'));
  assert.ok(sim.startMini('ceremony'));
  assert.equal(JSON.stringify(sim.state), before);
  sim.advanceBriefing();
  assert.equal(buildingUnlocked(sim.state, 'pier'), false);
  const saved = parseSave(JSON.stringify(sim.state));
  assert.equal(saved.tutorial.page, 1);
  brief(sim);
  assert.equal(buildingUnlocked(sim.state, 'pier'), true);
  assert.equal(buildingUnlocked(sim.state, 'cafe'), false);
  assert.equal(featureUnlocked(sim.state, 'club'), false);
  place(sim, 'pier', 15, 4);
  
  sim.claimMission();
  const tick = sim.state.tick;
  ticks(sim, 100);
  assert.equal(sim.state.tick, tick, 'new briefing pauses simulation');
  assert.equal(sim.build('cafe', 17, 8, 'surface').ok, false);
  brief(sim);
  assert.equal(sim.build('cafe', 17, 8, 'surface').ok, true);
  assert.equal(sim.build('carousel', 17, 14, 'surface').ok, false);
});

test('each catalogue unlock has a briefing and suggested pier/cafe cells are legal', () => {
  for (const stage of Object.values(BUILDING_STAGE))
    assert.ok(BRIEFINGS[stage]?.length);
  const sim = new Simulation();
  brief(sim);
  const pier = suggestedCell(sim, 'pier');
  assert.ok(pier);
  place(sim, 'pier', ...pier);
  
  sim.claimMission();
  brief(sim);
  const cafe = suggestedCell(sim, 'cafe');
  assert.ok(cafe);
  const id = place(sim, 'cafe', ...cafe);
  assert.equal(
    sim.status(sim.state.buildings.find((b) => b.id === id)),
    'Работает',
  );
});

test('legacy saves preserve progress and reject corrupt tutorial or appearance fields', () => {
  const old = park().state;
  delete old.tutorial;
  assert.deepEqual(parseSave(JSON.stringify(old)).tutorial, {
    briefed: 9,
    page: 0,
  });
  const invalid = createState();
  invalid.tutorial.page = 100;
  assert.throws(() => parseSave(JSON.stringify(invalid)));
  const sim = park();
  sim.spawn();
  ticks(sim, 145);
  sim.state.guests[0].isDwarf = 'yes';
  assert.throws(() => parseSave(JSON.stringify(sim.state)));
});

test('boat passengers pay only on disembarkation and save/load cannot duplicate them', () => {
  const sim = unlocked();
  place(sim, 'pier', 15, 4);
  
  sim.spawn();
  const cash = sim.state.cash;
  assert.equal(sim.state.guests.length, 0);
  assert.equal(sim.state.transport.boats.length, 1);
  ticks(sim, 119);
  assert.equal(sim.state.cash, cash);
  assert.equal(sim.state.totalVisitors, 0);
  const copy = new Simulation(parseSave(JSON.stringify(sim.state)));
  ticks(sim, 65);
  ticks(copy, 65);
  assert.deepEqual(sim.state, copy.state);
  const trip = sim.state.transport.boats[0];
  assert.equal(sim.state.totalVisitors, trip.passengers);
  assert.equal(sim.state.cash, cash + trip.passengers * sim.state.ticket);
  assert.ok(sim.state.guests.some((g) => g.status === 'arriving'));
});

test('evacuation cancels incoming passengers without collecting tickets', () => {
  const sim = park(),
    cash = sim.state.cash;
  sim.spawn();
  ticks(sim, 70);
  sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);
  ticks(sim, 330);
  assert.equal(sim.state.totalVisitors, 0);
  assert.equal(sim.state.cash, cash);
  assert.equal(sim.state.transport.boats.length, 0);
});

test('boat approach and departure remain outside the coast', () => {
  const sim = park(),
    pier = sim.state.buildings.find((b) => b.kind === 'pier');
  const dock = dockPosition(pier);
  assert.equal(isLand(dock.x, dock.z), false);
  for (let seconds = 0; seconds <= 30; seconds += 0.25) {
    const p = boatPose(pier, seconds);
    assert.equal(isLand(p.x, p.z), false);
    assert.ok(Number.isFinite(p.heading));
  }
});

test('VIP invitation requires a working airfield and rejects invalid requests atomically', () => {
  const sim = park();
  place(sim, 'bungalow', 14, 17);
  sim.hire();
  const before = JSON.stringify(sim.state);
  assert.match(sim.invite('singer'), /аэропорт/);
  assert.equal(JSON.stringify(sim.state), before);
  place(sim, 'airport', 9, 17);
  assert.equal(sim.invite('singer'), null);
  const air = sim.state.buildings.find((b) => b.kind === 'airport');
  assert.match(sim.remove(air.id), /рейса/);
  const booked = JSON.stringify(sim.state);
  assert.ok(sim.invite('singer'));
  assert.equal(JSON.stringify(sim.state), booked);
});

test('VIP visit clock begins after landing and the in-flight save resumes deterministically', () => {
  const sim = park();
  place(sim, 'airport', 9, 17);
  place(sim, 'bungalow', 14, 17);
  sim.hire();
  sim.invite('singer');
  ticks(sim, FLIGHT_LANDING * 10 - 10);
  assert.equal(sim.state.vip[0].status, 'flying');
  assert.equal(sim.state.vip[0].remaining, 45);
  const copy = new Simulation(parseSave(JSON.stringify(sim.state)));
  ticks(sim, 40);
  ticks(copy, 40);
  assert.deepEqual(sim.state, copy.state);
  assert.equal(sim.state.vip[0].status, 'invited');
  assert.ok(sim.state.vip[0].remaining > 40);
  ticks(sim, 440);
  ticks(copy, 440);
  assert.deepEqual(sim.state, copy.state);
  assert.equal(sim.state.vip[0].status, 'member');
});

test('loss of airport power diverts an inbound VIP without granting membership', () => {
  const sim = park();
  place(sim, 'airport', 9, 17);
  place(sim, 'bungalow', 14, 17);
  sim.hire();
  sim.invite('singer');
  const generator = sim.state.buildings.find((b) => b.kind === 'generator');
  assert.equal(sim.remove(generator.id), null);
  ticks(sim, 200);
  assert.equal(sim.state.vip[0].status, 'failed');
  assert.equal(sim.state.transport.flights[0].diverted, true);
  assert.equal(sim.state.influence, 5);
  assert.ok(sim.vipIssue('singer'));
});

test('transport migration preserves old islands and corrupt trips are rejected', () => {
  const legacy = park().state;
  delete legacy.transport;
  assert.deepEqual(parseSave(JSON.stringify(legacy)).transport, {
    boats: [],
    flights: [],
  });
  const sim = park();
  sim.spawn();
  sim.state.transport.boats[0].passengers = 999;
  assert.throws(() => parseSave(JSON.stringify(sim.state)), /рейс катера/);
  const flight = park();
  place(flight, 'airport', 9, 17);
  place(flight, 'bungalow', 14, 17);
  flight.hire();
  flight.invite('singer');
  flight.state.transport.flights = [];
  assert.throws(
    () => parseSave(JSON.stringify(flight.state)),
    /отсутствует рейс/,
  );
});
