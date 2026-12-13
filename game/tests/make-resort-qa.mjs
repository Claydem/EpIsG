import fs from 'node:fs';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {place,ticks} from './fixtures.mjs';

const sim=new Simulation(createCampaignState());
Object.assign(sim.state,{started:true,mission:6,tutorial:{briefed:6,page:0},staff:12,essence:1000});
place(sim,'pier',...suggestedCell(sim,'pier'));
for(const [kind,x,z]of [['lemonade',33,24],['ringToss',35,27],['miniGolf',29,31],['lookout',25,33],['cafe',33,31],['toilet',29,24],['generator',26,24]])place(sim,kind,x,z);
place(sim,'entrance',37,38);place(sim,'hall',36,34,'underground');place(sim,'statue',...suggestedCell(sim,'statue'),'underground');
ticks(sim,220);
const day=JSON.stringify(sim.state);parseSave(day);fs.writeFileSync('outputs/qa-resort-day.json',day);
const guest=sim.state.guests.find(g=>g.status!=='leaving');if(!guest)throw Error('Expected a guest');sim.reserveNightGuest(guest.id);
sim.state.tick=DAY_TICKS/2-10;
const night=JSON.stringify(sim.state);parseSave(night);fs.writeFileSync('outputs/qa-resort-dusk.json',night);
console.log('QA scenes: road-free venues and one second before scheduled closure.');
