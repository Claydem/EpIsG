import fs from 'node:fs';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {serviceCapacity} from '../lib/game/upgrades.ts';
import {freshExperience} from '../lib/game/guest-experience.ts';
import {place} from './fixtures.mjs';

const state=createCampaignState();delete state.challenge.world.startArea;
Object.assign(state,{started:true,mission:6,tutorial:{briefed:6,page:0},staff:12,essence:500});
const sim=new Simulation(state);place(sim,'pier',...suggestedCell(sim,'pier'));
for(let pass=0;pass<2;pass++)for(let x=42;x<=56;x++)for(let z=25;z<=38;z++)if(!sim.reclaimIssue(x,z))sim.reclaim(x,z);
for(const [kind,x,z]of [['cafe',33,25],['generator',29,24],['miniGolf',50,29]])place(sim,kind,x,z);
const b=state.buildings.find(b=>b.kind==='cafe'),port=sim.nearestPort(b,[b.x,b.z]);
state.tick=100;
for(let i=0;i<serviceCapacity(b)+3;i++){
 const id=state.nextId++,serving=i<serviceCapacity(b);
 state.guests.push({id,name:'Гость '+i,age:30+i,budget:100,x:port[0]+i*.12,z:port[1],color:i%3,hunger:35,fun:75,comfort:70,happiness:80,ageSeconds:20,status:serving?'service':'queue',target:b.id,route:[],timer:serving?60:0,visits:serving?1:0,...(!serving?{queueJoined:80,queueSeconds:5}:{}),experience:freshExperience(state.challenge.nextProfileId++)});
}
const save=JSON.stringify(state);parseSave(save);fs.writeFileSync('outputs/qa-coast-queues.json',save);
const start=JSON.stringify(createCampaignState());parseSave(start);fs.writeFileSync('outputs/qa-double-island.json',start);
console.log(`Prepared ${state.challenge.world.cells.length} reclaimed cells, ${serviceCapacity(b)} visitors inside and 3 queued.`);
