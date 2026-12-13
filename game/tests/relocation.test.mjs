import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { createCampaignState } from '../lib/game/campaign.ts';
import { suggestedCell } from '../lib/game/progression.ts';
import { freshExperience } from '../lib/game/guest-experience.ts';
import { initializeCommunity } from '../lib/game/community.ts';
import { landCells } from '../lib/game/world.ts';
import { place, ticks } from './fixtures.mjs';

function island() {
 const sim=new Simulation(createCampaignState());const s=sim.state;
 s.started=true;s.mission=6;s.tutorial={briefed:6,page:0};s.staff=12;s.essence=500;
 for(const kind of ['pier','generator','cafe'])place(sim,kind,...suggestedCell(sim,kind));
 return sim;
}
function destination(sim,b) {
 const cell=landCells(sim.worldProfile).find(([x,z])=>Math.hypot(x-b.x,z-b.z)>5 && sim.validateRelocation(b.id,x,z)===null);
 assert.ok(cell);return cell;
}
function visitor(sim,b,status) {
 const port=sim.nearestPort(b,[b.x,b.z]);
 return {id:sim.state.nextId++,name:'Moving guest',age:40,budget:120,x:port[0],z:port[1],color:0,hunger:50,fun:80,comfort:80,happiness:85,ageSeconds:10,status,target:b.id,route:[],timer:status==='service'?3:0,visits:1,queueSeconds:4,queueJoined:0,experience:freshExperience(sim.state.challenge.nextProfileId++)};
}

test('relocation keeps building identity, upgrades and accounts; occupied services finish without another payment',()=>{
 const sim=island(),s=sim.state,b=s.buildings.find(b=>b.kind==='cafe');sim.upgrade(b.id,'capacity');b.earned=120;b.served=10;
 const g=visitor(sim,b,'service');s.guests.push(g);
 const cell=destination(sim,b),before=structuredClone(b),cash=s.cash,essence=s.essence;
 assert.equal(sim.relocate(b.id,...cell,1),null);
 assert.deepEqual(b,{...before,x:cell[0],z:cell[1],rotation:1});
 assert.equal(s.cash,cash);assert.equal(s.essence,essence);assert.equal(g.status,'service');assert.equal(g.timer,3);assert.equal(g.budget,120);
 assert.ok(sim.network('surface').has(`${g.x},${g.z}`));
 ticks(sim,31);assert.equal(g.status,'idle');assert.equal(g.budget,120);assert.equal(b.earned,120);
 assert.deepEqual(parseSave(JSON.stringify(s)),s);
});

test('invalid moves are atomic, rotations work in place and moving never requires repurchasing',()=>{
 const sim=island(),s=sim.state,b=s.buildings.find(b=>b.kind==='cafe'),other=s.buildings.find(b=>b.kind==='generator');
 const before=JSON.stringify(s);
 assert.equal(typeof sim.relocate(b.id,other.x,other.z,1),'string');assert.equal(JSON.stringify(s),before);
 assert.equal(typeof sim.relocate(b.id,10000,10000,0),'string');assert.equal(JSON.stringify(s),before);
 assert.equal(typeof sim.relocate(b.id,b.x,b.z,9),'string');assert.equal(JSON.stringify(s),before);
 const cell=destination(sim,b);s.cash=-300;s.essence=0;
 assert.equal(sim.relocate(b.id,...cell,2),null);assert.equal(s.cash,-300);
 for(const kind of ['house','chapel','cafe']) {
  const item=s.buildings.find(b=>b.kind===kind);
  assert.equal(sim.relocate(item.id,item.x,item.z,3),null);assert.equal(item.rotation,3);
 }
 assert.deepEqual(parseSave(JSON.stringify(s)),s);
});

test('guests walking to a moved building get a new route and moving a busy terminal is blocked',()=>{
 const sim=island(),s=sim.state,b=s.buildings.find(b=>b.kind==='cafe');const g=visitor(sim,b,'walking');s.guests.push(g);
 const old=[g.x,g.z];assert.equal(sim.relocate(b.id,...destination(sim,b),0),null);
 assert.deepEqual(g.route.at(-1),sim.nearestPort(b,old));
 const pier=s.buildings.find(b=>b.kind==='pier');sim.spawn();assert.ok(s.transport.boats.length);
 const before=JSON.stringify(s);assert.equal(typeof sim.relocate(pier.id,pier.x+1,pier.z,0),'string');
 assert.equal(typeof sim.relocate(pier.id,pier.x,pier.z,1),'string');
 assert.equal(JSON.stringify(s),before);
});

test('moving an underground statue keeps its followers assigned and remains loadable',()=>{
 const sim=island(),s=sim.state;
 for(const kind of ['entrance','hall','statue']) place(sim,kind,...suggestedCell(sim,kind),kind==='entrance'?'surface':'underground');
 const b=s.buildings.find(b=>b.kind==='statue'),cell=destination(sim,b);
 s.order.followers.push({id:s.nextId++,name:'Алекс',statueId:b.id,joinedDay:1});initializeCommunity(s);
 const follower=structuredClone(s.order.followers[0]);
 assert.equal(sim.relocate(b.id,...cell,1),null);assert.equal(s.order.freeStatues,0);
 assert.deepEqual(s.order.followers[0],follower);
 assert.deepEqual(parseSave(JSON.stringify(s)),JSON.parse(JSON.stringify(s)));
});
