// Isolated visual fixtures. Import through the game's normal save picker in a ?qa=1 tab.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { createCampaignState, buildDistrict, rebirth } from '../lib/game/campaign.ts';
import { CATALOG } from '../lib/game/content.ts';
import { suggestedCell } from '../lib/game/progression.ts';

const state = createCampaignState('challenging');
state.started = true;
state.mission = 9;
state.tutorial = { briefed: 9, page: 0 };
state.staff = 70;
state.essence = 2000;
const sim = new Simulation(state);
const build = (kind) => {
  const cell = suggestedCell(sim, kind);
  assert.ok(cell, `No valid site for ${kind}`);
  const result = sim.build(kind, ...cell, CATALOG[kind].layer ?? 'surface');
  assert.ok(result.ok, result.error);
};
build('pier'); build('entrance'); 
for (const id of [0, 1, 2]) { assert.ok(buildDistrict(sim, id)); for(let t=0;sim.state.challenge.campaign.project&&t<3000;t++)sim.step(); assert.equal(sim.state.challenge.campaign.project,undefined); }
for (const kind of ['neverland', 'atlantis', 'eden']) build(kind);
sim.state.vip = [{id:'chef',status:'member',remaining:0},{id:'singer',status:'member',remaining:0}];
fs.mkdirSync('outputs', { recursive: true });
const write = (name, value) => fs.writeFileSync(`outputs/qa-empire-${name}.json`, JSON.stringify(parseSave(JSON.stringify(value)), null, 2));
sim.state.tick = 500; // 12:00 in the current 3,000-tick day; paused after import.
write('day', sim.state);
sim.state.tick = 1875; // 23:00 in the current 3,000-tick day.
write('night', sim.state);
sim.state.tick = 300;
sim.state.mission = 10;
sim.state.tutorial = { briefed: 9, page: 0 };
write('letter', sim.state);
sim.state.tutorial.briefed = 10;
write('collapse', sim.state);
const recovery = rebirth(sim, 'qa-visual-fixture');
assert.ok(recovery);
write('recovery', recovery);
console.log('Validated 5 visual fixtures in outputs/qa-empire-*.json');
