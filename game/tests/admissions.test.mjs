import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { createCampaignState, campaignDone } from '../lib/game/campaign.ts';
import { DAY_TICKS } from '../lib/game/challenge-types.ts';
import { forecastWeather, evacuate, stepDisasters } from '../lib/game/disasters.ts';
import { suggestedCell } from '../lib/game/progression.ts';
import { park, brief, place, ticks } from './fixtures.mjs';

test('admissions start automatically with the pier and do not depend on the old open flag', () => {
  const sim = new Simulation(createCampaignState());
  assert.equal(sim.admissionsStatus(), 'briefing');
  brief(sim);
  assert.equal(sim.admissionsStatus(), 'pier');
  place(sim, 'pier', ...suggestedCell(sim, 'pier'));
  assert.equal(sim.state.open, false); // Archive compatibility; no longer a switch.
  assert.equal(sim.isOpen(), true);
  assert.equal(campaignDone(sim), true);
  sim.spawn();
  assert.equal(sim.state.transport.boats.length, 1);
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.equal(restored.isOpen(), true);
  assert.equal(campaignDone(restored), true);
});

test('night stops incoming tickets and morning reopens without player input, including after a reload', () => {
  const sim = park();
  sim.state.tick = DAY_TICKS / 2 - 1;
  sim.spawn();
  const cash = sim.state.cash;
  ticks(sim, 1);
  assert.equal(sim.admissionsStatus(), 'night');
  assert.ok(sim.state.transport.boats.every(b => b.cancelled));
  ticks(sim, 400);
  assert.equal(sim.state.totalVisitors, 0);
  assert.equal(sim.state.cash, cash-sim.state.challenge.reports[0].cost);
  assert.equal(sim.state.challenge.reports[0].income,0);
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  ticks(sim, DAY_TICKS - sim.state.tick);
  ticks(restored, DAY_TICKS - restored.state.tick);
  assert.deepEqual(restored.state, sim.state);
  assert.equal(sim.isOpen(), true);
  assert.ok(sim.state.transport.boats.some(b => !b.cancelled));
});

test('a damaged pier blocks arrivals and its restoration resumes the schedule', () => {
  const sim = park();
  const pier = sim.state.buildings.find(b => b.kind === 'pier');
  pier.damage = 100; sim.state.revision++;
  assert.equal(sim.admissionsStatus(), 'pier');
  sim.spawn(); assert.equal(sim.state.transport.boats.length, 0);
  pier.damage = 0; sim.state.revision++;
  assert.equal(sim.isOpen(), true);
  sim.spawn(); assert.equal(sim.state.transport.boats.length, 1);
});

test('real evacuation cancels boats, survives reload and ends automatically after disaster recovery', () => {
  const sim = park();
  assert.equal(evacuate(sim), false); // No event must not leave admissions blocked forever.
  forecastWeather(sim, 'heat');
  sim.spawn(); assert.ok(sim.state.transport.boats.length);
  assert.equal(evacuate(sim), true);
  assert.equal(sim.admissionsStatus(), 'evacuating');
  assert.ok(sim.state.transport.boats.every(b => b.cancelled));
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.equal(restored.admissionsStatus(), 'evacuating');
  const weather = restored.state.challenge.weather;
  weather.stage = 'recovery'; weather.end = 100;
  restored.state.tick = 860;
  stepDisasters(restored);
  assert.equal(restored.state.challenge.evacuating, false);
  assert.equal(restored.isOpen(), true);
  restored.state.tick = DAY_TICKS / 2;
  assert.equal(restored.admissionsStatus(), 'night');
});
