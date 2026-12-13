import assert from 'node:assert/strict';
import { Simulation, createState, DAY_SECONDS } from '../lib/game/simulation.ts';
import { isParkDaytime } from '../lib/game/daylight.ts';
import { briefingPending, suggestedCell } from '../lib/game/progression.ts';
// Isolated rule tests start with all systems available, independently of tutorial timing.
export function unlocked() {
  const state = createState();
  state.started = true;
  state.mission = 9;
  state.tutorial = { briefed: 9, page: 0 };
  return new Simulation(state);
}
export function brief(sim) {
  while (briefingPending(sim.state)) sim.advanceBriefing();
}
export function place(sim, kind, x, z, layer = 'surface') {
  const r = sim.build(kind, x, z, layer);
  assert.equal(r.ok, true, `${kind} at ${x},${z}: ${r.error}`);
  return r.id;
}
export function park() {
  const sim = unlocked();
  place(sim, 'pier', 15, 4);
  place(sim, 'cafe', 17, 8);
  place(sim, 'toilet', 17, 11);
  place(sim, 'generator', 14, 8);
  place(sim, 'carousel', 17, 14);

  return sim;
}
export function ticks(sim, n) {
  for (let i = 0; i < n; i++) sim.step();
}
export function night(sim, guest) {
  if(guest && isParkDaytime(sim.state.tick) && !guest.nightGuest)assert.equal(sim.reserveNightGuest(guest.id),true);
  for(let i=0;isParkDaytime(sim.state.tick)&&i<DAY_SECONDS*10;i++)sim.step();
  assert.equal(isParkDaytime(sim.state.tick),false);
}
export function solve(sim) {
  const m = sim.state.mini;
  assert.ok(m);
  if(m.puzzle){
    if(m.puzzle.kind==='rotate'){for(let i=0;i<m.puzzle.turns.length;i++)while(m.puzzle.turns[i])assert.equal(sim.rotateRune(i),true);}
    else for(const i of m.puzzle.rewind)assert.equal(sim.rotateRune(i),true);
    return sim.finishMini();
  }
  for (let i = 0; i < 4; i++)
    while (m.symbols[i] !== m.pattern[i]) assert.equal(sim.rotateRune(i), true);
  return sim.finishMini();
}

export function chapterPark() {
  const sim = new Simulation();
  brief(sim);
  place(sim, 'pier', 15, 4);
  assert.equal(sim.isOpen(), true);
  assert.equal(sim.claimMission(), true);
  brief(sim);
  place(sim, 'cafe', 17, 8);
  place(sim, 'toilet', 17, 11);
  assert.equal(sim.claimMission(), true);
  brief(sim);
  place(sim, 'generator', 14, 8);
  place(sim, 'carousel', 17, 14);
  assert.equal(sim.claimMission(), true);
  brief(sim);
  ticks(sim, 800);
  assert.equal(sim.claimMission(), true);
  brief(sim);
  assert.equal(sim.startMini('ceremony'), null);
  solve(sim);
  assert.equal(sim.claimMission(), true);
  brief(sim);
  place(sim, 'entrance', 12, 19);
  place(sim, 'hall', 11, 15, 'underground');


  place(sim, 'statue', 14, 17, 'underground');
  assert.equal(sim.claimMission(), true);
  brief(sim);
  place(sim, 'water', 15, 11);
  place(sim, 'bungalow', 14, 17);
  place(sim, 'airport', ...suggestedCell(sim,'airport'));
  sim.hire();
  assert.equal(sim.invite('chef'), null);
  ticks(sim, 630);
  assert.equal(sim.claimMission(), true);
  brief(sim);
  return sim;
}
