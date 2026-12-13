import fs from 'node:fs';
import { chapterPark, ticks, solve, brief } from './fixtures.mjs';
import { parseSave } from '../lib/game/simulation.ts';
const sim = chapterPark();
sim.claimMission(); brief(sim);
sim.resolveIncident(sim.state.incidents[0].id, 'audit'); sim.festival();
sim.claimMission(); brief(sim);
sim.invite('singer'); ticks(sim, 640);
for (let i = 0; i < 9; i++) {
  ticks(sim, 1800 - sim.state.tick % 1800);
  if (!sim.state.guests.length) ticks(sim, 250);
  const issue = sim.startMini('portal', sim.state.guests[0]?.id);
  if (issue) throw new Error(issue);
  solve(sim);
}
ticks(sim, 1800 - sim.state.tick % 1800);
fs.mkdirSync('outputs', {recursive: true});
fs.writeFileSync('outputs/qa-order-full.json', JSON.stringify(parseSave(JSON.stringify(sim.state)), null, 2));
console.log({day: sim.day, cash: sim.state.cash, followers: sim.state.order.followers.length, vip: sim.state.vip});
