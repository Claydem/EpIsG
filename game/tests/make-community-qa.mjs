import fs from 'node:fs';
import { park, place, ticks } from './fixtures.mjs';
import { parseSave } from '../lib/game/simulation.ts';
import {
  initializeCommunity,
  refreshCommunityActivities,
} from '../lib/game/community.ts';
const sim = park();
sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);
sim.state.challenge.nextWeather = 1e9;
sim.state.challenge.nextInvestigation = 1e9;
place(sim, 'entrance', 12, 19);
place(sim, 'hall', 11, 15, 'underground');


const statue = place(sim, 'statue', 14, 17, 'underground');

place(sim, 'library', 14, 19, 'underground');
place(sim, 'quarters', 11, 20, 'underground');
for (const name of ['Алекс', 'Никита', 'Ирина', 'Виктор', 'Анна', 'Олег'])
  sim.state.order.followers.push({
    id: sim.state.nextId++,
    name,
    statueId: statue,
    joinedDay: 1,
  });
initializeCommunity(sim.state);
sim.setFollowerRole(sim.state.order.followers[1].id, 'archive');
sim.setFollowerRole(sim.state.order.followers[2].id, 'archive');
sim.setFollowerRole(sim.state.order.followers[3].id, 'caretaker');
sim.setFollowerRole(sim.state.order.followers[4].id, 'rest');
ticks(sim, 1600);
refreshCommunityActivities(sim);
sim.state.cash = 20000;
sim.state.essence = 150;
fs.mkdirSync('outputs/community-20261010', { recursive: true });
fs.writeFileSync(
  'outputs/community-20261010/qa-save.json',
  JSON.stringify(parseSave(JSON.stringify(sim.state)), null, 2),
);
console.log('Created isolated six-follower QA scene');
