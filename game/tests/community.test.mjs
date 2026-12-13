import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { DAY_TICKS } from '../lib/game/challenge-types.ts';
import {
  initializeCommunity,
  communitySummary,
  roomCapacity,
  refreshCommunityActivities,
} from '../lib/game/community.ts';
import { park, place, ticks } from './fixtures.mjs';
import { rebirth, createCampaignState } from '../lib/game/campaign.ts';

function community(count = 3, beds = true) {
  const sim = park();
  sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);
  sim.state.challenge.nextWeather = 1e9;
  sim.state.challenge.nextInvestigation = 1e9;
  place(sim, 'entrance', 12, 19);
  place(sim, 'hall', 11, 15, 'underground');


  const statue = place(sim, 'statue', 14, 17, 'underground');

  const archive = place(sim, 'library', 14, 19, 'underground');
  let quarters;
  if (beds) quarters = place(sim, 'quarters', 11, 20, 'underground');
  for (let i = 0; i < count; i++)
    sim.state.order.followers.push({
      id: sim.state.nextId++,
      name: 'Алекс',
      statueId: statue,
      joinedDay: 1,
    });
  initializeCommunity(sim.state);
  for (const f of sim.state.order.followers) f.life.trait = 'quiet';
  return {
    sim,
    statue,
    archive,
    quarters,
    followers: sim.state.order.followers,
  };
}

test('day/night schedule distributes actual worship, research and rest without freeing shrine capacity', () => {
  const { sim, followers, statue } = community();
  assert.equal(sim.setFollowerRole(followers[1].id, 'archive'), true);
  assert.equal(sim.setFollowerRole(followers[2].id, 'rest'), true);
  ticks(sim, 100);
  assert.ok(followers.every((f) => f.life.activity === 'resting'));
  ticks(sim, DAY_TICKS / 2);
  assert.equal(followers[0].life.activity, 'praying');
  assert.equal(followers[1].life.activity, 'researching');
  assert.equal(followers[2].life.activity, 'resting');
  ticks(sim, DAY_TICKS - sim.state.tick);
  assert.equal(sim.state.order.community.lastYield, 2.4);
  assert.ok(Math.abs(sim.state.order.community.progress.routine - 3) < 1e-8);
  assert.equal(sim.statueFollowers(statue).length, 3);
  assert.ok(followers.every((f) => f.life.activity === 'resting'));
  assert.equal(followers[0].life.loyalty, 62);
});

test('archive reservations enforce capacity atomically; damaged rooms stop actual research', () => {
  const { sim, followers, archive } = community(3);
  assert.ok(sim.setFollowerRole(followers[0].id, 'archive'));
  assert.ok(sim.setFollowerRole(followers[1].id, 'archive'));
  const before = JSON.stringify(sim.state);
  assert.equal(sim.setFollowerRole(followers[2].id, 'archive'), false);
  assert.equal(JSON.stringify(sim.state), before);
  assert.equal(sim.setFollowerRole(999999, 'rest'), false);
  assert.equal(sim.setFollowerRole(followers[0].id, 'bogus'), false);
  sim.state.buildings.find((b) => b.id === archive).damage = 80;
  ticks(sim, DAY_TICKS);
  assert.equal(sim.state.order.community.progress.routine, 0);
  assert.equal(communitySummary(sim).desks, 0);
});

test('role switch at dawn cannot claim a night of work and saved partial work resumes exactly', () => {
  const { sim, followers } = community(1);
  sim.setFollowerRole(followers[0].id, 'rest');
  ticks(sim, DAY_TICKS - 10);
  sim.setFollowerRole(followers[0].id, 'worship');
  ticks(sim, 10);
  assert.ok(sim.state.order.community.lastYield < 0.03);
  ticks(sim, 2100);
  const copy = new Simulation(parseSave(JSON.stringify(sim.state)));
  ticks(sim, 900);
  ticks(copy, 900);
  assert.deepEqual(copy.state.order, sim.state.order);
  const earned = copy.state.essence;
  // Reading and re-saving a dawn state must never pay twice.
  const again = new Simulation(parseSave(JSON.stringify(copy.state)));
  assert.equal(again.state.essence, earned);
  assert.equal(again.state.order.followers[0].life.pendingYield, 0);
});

test('automatic rest recovers exhausted members, can be disabled, and quarters improve recovery', () => {
  const { sim, followers } = community(1);
  sim.state.tick = DAY_TICKS / 2;
  followers[0].life.fatigue = 75;
  ticks(sim, 10);
  assert.equal(followers[0].life.activity, 'resting');
  assert.ok(followers[0].life.fatigue < 75);
  sim.setOrderRest(false);
  ticks(sim, 10);
  assert.equal(followers[0].life.activity, 'praying');
  sim.setOrderRest(true);
  ticks(sim, 1300);
  assert.equal(followers[0].life.recovering, false);
  assert.equal(followers[0].life.activity, 'praying');
  const noBeds = community(1, false);
  noBeds.sim.state.tick = DAY_TICKS / 2;
  noBeds.followers[0].life.fatigue = 75;
  ticks(noBeds.sim, 100);
  assert.ok(noBeds.followers[0].life.fatigue > 70);
});

test('research completes once, stops for the next choice, and completed knowledge survives collapse', () => {
  const { sim, followers } = community(2);
  for (const f of followers) sim.setFollowerRole(f.id, 'archive');
  ticks(sim, DAY_TICKS * 2);
  assert.deepEqual(sim.state.order.community.completed, ['routine']);
  assert.equal(sim.state.order.community.progress.routine, 12);
  assert.equal(sim.state.order.community.study, null);
  assert.equal(
    sim.state.challenge.articles.filter((a) => a.topic === 'community').length,
    1,
  );
  const before = JSON.stringify(sim.state.order);
  assert.equal(sim.setOrderStudy('routine'), false);
  assert.equal(JSON.stringify(sim.state.order), before);
  assert.equal(sim.setOrderStudy('liturgy'), true);
  sim.state.challenge.campaign.phase = 'prologue';
  sim.state.challenge.campaign.crashDone = false;
  sim.state.mission = 10;
  const fresh = rebirth(sim, 'verified-test-archive');
  assert.ok(fresh);
  assert.deepEqual(fresh.order.community.completed, ['routine']);
  assert.equal(fresh.order.followers.length, 0);
  assert.equal(fresh.order.community.progress.liturgy, 0);
  assert.doesNotThrow(() => parseSave(JSON.stringify(fresh)));
});

test('legacy follower state migrates once without changing funds or shrine assignment; invalid new fields reject', () => {
  const { sim, followers } = community(1);
  delete sim.state.order.community;
  delete followers[0].life;
  sim.state.tick = DAY_TICKS * 30;
  const migrated = parseSave(JSON.stringify(sim.state));
  assert.equal(migrated.cash, sim.state.cash);
  assert.equal(migrated.order.followers[0].statueId, followers[0].statueId);
  assert.equal(migrated.order.followers[0].life.graceUntilDay, 34);
  assert.deepEqual(parseSave(JSON.stringify(migrated)).order, migrated.order);
  for (const mutate of [
    (s) => (s.order.followers[0].life.loyalty = 101),
    (s) => (s.order.followers[0].life.role = 'owner'),
    (s) => (s.order.followers[0].life.pendingYield = -1),
    (s) => (s.order.followers[0].life.workplaceId = 99999),
    (s) => (s.order.community.progress.routine = 999),
    (s) => (s.order.community.completed = ['routine']),
  ]) {
    const broken = structuredClone(migrated);
    mutate(broken);
    assert.throws(() => parseSave(JSON.stringify(broken)));
  }
});

test('loyalty explains housing penalties after grace; upgraded quarters add real capacity', () => {
  const { sim, followers } = community(1, false);
  ticks(sim, DAY_TICKS * 2);
  assert.equal(followers[0].life.loyalty, 60);
  ticks(sim, DAY_TICKS * 2);
  assert.ok(followers[0].life.loyalty < 60);
  assert.ok(followers[0].life.reasons.includes('noBeds'));
  const quarters = place(sim, 'quarters', 11, 20, 'underground');
  const b = sim.state.buildings.find((b) => b.id === quarters);
  assert.equal(roomCapacity(b), 6);
  sim.state.essence = 100;
  sim.upgrade(b.id, 'capacity');
  assert.ok(roomCapacity(b) > 6);
  ticks(sim, DAY_TICKS);
  assert.ok(followers[0].life.reasons.includes('beds'));
});

test('selling an archive preserves member assignment and produces a readable save; commands stay tutorial gated', () => {
  const { sim, archive, followers } = community(1);
  sim.setFollowerRole(followers[0].id, 'archive');
  sim.state.tick = DAY_TICKS / 2;
  refreshCommunityActivities(sim);
  assert.equal(followers[0].life.workplaceId, archive);
  assert.equal(sim.remove(archive), null);
  assert.equal(followers[0].life.activity, 'waiting');
  assert.doesNotThrow(() => parseSave(JSON.stringify(sim.state)));
  assert.equal(sim.renameFollower(followers[0].id, '  Сова  '), true);
  assert.equal(sim.renameFollower(followers[0].id, '<bad>'), false);
  const renamed = parseSave(JSON.stringify(sim.state));
  assert.equal(renamed.order.followers[0].customName, true);
  assert.equal(renamed.order.followers[0].name, 'Сова');
  renamed.order.followers[0].customName = 'yes';
  assert.throws(() => parseSave(JSON.stringify(renamed)));
  const locked = new Simulation(createCampaignState());
  assert.equal(locked.setOrderStudy('routine'), false);
  assert.equal(locked.setOrderRest(false), false);
});
