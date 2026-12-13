import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { createCampaignState } from '../lib/game/campaign.ts';
import { CATALOG } from '../lib/game/content.ts';
import { buildingUnlocked, suggestedCell } from '../lib/game/progression.ts';
import { activity, enjoyedActivity, freshExperience } from '../lib/game/guest-experience.ts';
import { serviceCapacity, upgradePrice } from '../lib/game/upgrades.ts';
import { place, ticks } from './fixtures.mjs';

function resort() {
  const s = createCampaignState(); s.started = true; s.mission = 6;
  s.tutorial = { briefed: 6, page: 0 }; s.staff = 12;
  const sim = new Simulation(s);
  place(sim, 'pier', ...suggestedCell(sim, 'pier'));
  return sim;
}
function venue() {
  const sim = resort(); place(sim, 'generator', ...suggestedCell(sim, 'generator'));
  const id = place(sim, 'casino', ...suggestedCell(sim, 'casino'));
  return { sim, b: sim.state.buildings.find(b => b.id === id) };
}
function guest(sim, b, status = 'queue') {
  const s = sim.state, port = sim.nearestPort(b, [b.x, b.z]);
  return { id: s.nextId++, name: 'Casino visitor', age: 35, budget: 150,
    x: port[0], z: port[1], color: 0, hunger: 90, fun: 20, comfort: 90,
    happiness: 85, ageSeconds: 10, status, target: b.id, route: [],
    timer: status === 'service' ? 100 : 0, visits: 0, queueSeconds: 0,
    queueJoined: s.tick, experience: freshExperience(s.challenge.nextProfileId++) };
}

test('casino unlocks with investment briefing, charges cash only, and requires power and staff', () => {
  const sim = resort(), s = sim.state, cell = suggestedCell(sim, 'casino');
  s.tutorial.briefed = 5;
  const balance = s.cash;
  assert.equal(buildingUnlocked(s, 'casino'), false);
  assert.equal(sim.build('casino', ...cell, 'surface').ok, false);
  assert.equal(s.cash, balance);
  s.tutorial.briefed = 6; s.cash = CATALOG.casino.cost - 1;
  assert.equal(sim.build('casino', ...cell, 'surface').ok, false);
  s.cash = balance; const essence = s.essence;
  const id = place(sim, 'casino', ...cell), b = s.buildings.find(b => b.id === id);
  assert.equal(s.cash, balance - 12500); assert.equal(s.essence, essence);
  assert.notEqual(sim.status(b), 'Работает');
  place(sim, 'generator', ...suggestedCell(sim, 'generator'));
  assert.equal(sim.status(b), 'Работает');
  s.staff = 0; assert.notEqual(sim.status(b), 'Работает');
  s.staff = 12; assert.equal(sim.status(b), 'Работает');
});

test('casino entertains a real guest, bills once, records revenue and saves after a visit', () => {
  const { sim, b } = venue(), g = guest(sim, b);
  sim.state.guests.push(g); const cash = sim.state.cash;
  sim.step(); assert.equal(g.status, 'service'); assert.equal(g.budget, 126);
  assert.equal(b.earned, 24); assert.equal(b.served, 1);
  assert.equal(sim.state.cash, cash + 24); assert.equal(sim.occupancy(b).inside, 1);
  const loaded = new Simulation(parseSave(JSON.stringify(sim.state)));
  ticks(sim, 225); ticks(loaded, 225);
  assert.deepEqual(loaded.state, sim.state);
  assert.equal(g.experience.activities.casino, 1);
  assert.equal(g.budget, 126); assert.ok(g.fun > 90);
  assert.deepEqual(parseSave(JSON.stringify(sim.state)), sim.state);
});

test('casino capacity blocks a thirteenth guest and timeout never bills them', () => {
  const { sim, b } = venue();
  for (let i = 0; i < 12; i++) sim.state.guests.push(guest(sim, b, 'service'));
  const g = guest(sim, b); sim.state.guests.push(g);
  sim.step(); assert.equal(g.status, 'queue'); assert.equal(sim.occupancy(b).inside, 12);
  assert.equal(g.budget, 150); assert.equal(b.earned, 0);
  g.queueSeconds = sim.queuePatience(g) - .05;
  sim.step(); assert.equal(g.status, 'leaving'); assert.equal(g.budget, 150);
  assert.equal(g.experience.departureReason, 'Слишком долго в очереди');
});

test('all casino upgrade branches persist their actual roll and improve the selected benefit', () => {
  for (const branch of ['quality', 'capacity', 'resilience']) {
    const { sim, b } = venue(); sim.state.essence = 500;
    const cost = upgradePrice(b), capacity = serviceCapacity(b), price = b.price;
    assert.equal(sim.upgrade(b.id, branch), true);
    assert.equal(sim.state.essence, 500 - cost); assert.equal(b.level, 2);
    assert.ok(b.upgrades[0].gain > 0);
    if (branch === 'capacity') assert.ok(serviceCapacity(b) > capacity);
    if (branch === 'quality') assert.ok(b.price > price);
    assert.equal(sim.upgrade(b.id, branch), true); assert.equal(b.level, 3);
    assert.deepEqual(parseSave(JSON.stringify(sim.state)), sim.state);
    assert.equal(sim.upgrade(b.id, branch), false);
  }
});

test('casino is a distinct experience and every existing activity can survive save validation', () => {
  const { sim, b } = venue(), g = guest(sim, b); sim.state.guests.push(g);
  for (const kind of ['ringToss', 'miniGolf', 'lookout', 'carousel', 'beach', 'stage', 'atlantis', 'eden', 'casino']) {
    enjoyedActivity(sim, g, kind);
    assert.equal(g.experience.activities[activity(kind)], 1);
    assert.deepEqual(parseSave(JSON.stringify(sim.state)), sim.state);
  }
  const bad = structuredClone(sim.state); bad.guests[0].experience.activities.unknown = 1;
  assert.throws(() => parseSave(JSON.stringify(bad)));
});
