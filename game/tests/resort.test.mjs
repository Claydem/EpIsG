import test from 'node:test';
import assert from 'node:assert/strict';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {isParkDaytime,isRitualNight,daylightAt} from '../lib/game/daylight.ts';
import {walkingRoute,entranceCells} from '../lib/game/walking.ts';
import {serviceCapacity,upgradeValue} from '../lib/game/upgrades.ts';
import {activity} from '../lib/game/guest-experience.ts';
import {place,ticks,brief,night} from './fixtures.mjs';

function resort(){const sim=new Simulation(createCampaignState());sim.state.started=true;sim.state.mission=6;sim.state.tutorial={briefed:6,page:0};sim.state.staff=12;place(sim,'pier',...suggestedCell(sim,'pier'));return sim;}
test('four affordable venues operate without roads, have distinct attractions and retain actual upgrade gains',()=>{
 const sim=resort();assert.equal(sim.state.buildings.some(b=>b.kind==='path'),false);sim.state.essence=500;
 for(const kind of ['lemonade','ringToss','miniGolf','lookout']){
   const id=place(sim,kind,...suggestedCell(sim,kind)),b=sim.state.buildings.find(b=>b.id===id);assert.equal(sim.status(b),'Работает');
   const capacity=serviceCapacity(b);assert.equal(sim.upgrade(id,'capacity'),true);assert.ok(serviceCapacity(b)>capacity);
   assert.equal(sim.upgrade(id,'quality'),true);assert.ok(upgradeValue(b,'quality')>=.14);assert.equal(b.level,3);
 }
 assert.equal(new Set(['ringToss','miniGolf','lookout'].map(activity)).size,3);
 assert.deepEqual(parseSave(JSON.stringify(sim.state)),sim.state);
});
test('free walking avoids buildings and fenced compounds, and never cuts diagonal corners',()=>{
 const sim=resort();place(sim,'lemonade',...suggestedCell(sim,'lemonade'));place(sim,'entrance',...suggestedCell(sim,'entrance'));
 const net=sim.network('surface'),entry=sim.state.buildings.find(b=>b.kind==='entrance');
 for(const p of entranceCells(entry.x,entry.z))assert.equal(net.has(p.join(',')),false);
 for(const b of sim.state.buildings.filter(b=>b.kind!=='path'))for(const p of sim.cells(b))assert.equal(net.has(p.join(',')),false);
 const points=[...net].map(k=>k.split(',').map(Number)),route=sim.paths(points[0],points.at(-1));assert.ok(route.length>0);assert.ok(route.every(p=>net.has(p.join(','))));
 assert.deepEqual(walkingRoute(new Set(['0,0','1,1']),[0,0],[1,1]),[]);
 const blocked=sim.build('lemonade',entry.x+1,entry.z,'surface');assert.equal(blocked.ok,false);assert.match(blocked.error,/огражд/);
});
test('five-minute day closes admissions, keeps invited evening guests, and reopens automatically, respecting evacuation',()=>{
 assert.equal(DAY_TICKS/10,300);assert.equal(isParkDaytime(0),true);assert.equal(isRitualNight(DAY_TICKS/2),true);assert.equal(isParkDaytime(DAY_TICKS),true);
 const sim=resort();ticks(sim,240);const g=sim.state.guests.find(g=>g.status!=='leaving');assert.ok(g);assert.equal(sim.reserveNightGuest(g.id),true);
 night(sim,g);assert.equal(sim.isOpen(),false);assert.equal(sim.admissionsStatus(),'night');assert.ok(sim.state.guests.some(v=>v.id===g.id&&v.nightGuest));
 const visitors=sim.state.totalVisitors;sim.spawn();ticks(sim,50);assert.equal(sim.state.totalVisitors,visitors);assert.ok(sim.state.guests.every(v=>v.nightGuest||v.status==='leaving'));
 const copy=new Simulation(parseSave(JSON.stringify(sim.state)));ticks(sim,DAY_TICKS-sim.state.tick);ticks(copy,DAY_TICKS-copy.state.tick);assert.deepEqual(sim.state,copy.state);assert.equal(sim.isOpen(),true);
 sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);ticks(sim,DAY_TICKS);assert.equal(sim.isOpen(),false);
});
test('advanced rituals reject daylight without charging, then accept a real reserved guest at night',()=>{
 const sim=resort();place(sim,'entrance',...suggestedCell(sim,'entrance'));place(sim,'hall',...suggestedCell(sim,'hall'),'underground');place(sim,'statue',...suggestedCell(sim,'statue'),'underground');
 ticks(sim,200);const g=sim.state.guests[0];const cash=sim.state.cash;assert.match(sim.startMini('portal',g.id),/20:00/);assert.equal(sim.state.cash,cash);
 night(sim,g);assert.equal(sim.startMini('portal',g.id),null);assert.equal(sim.state.mini.targetId,g.id);
});
test('old clock migration preserves calendar phase, event deadlines and balances exactly once',()=>{
 const sim=resort(),s=sim.state;s.tick=2250;delete s.challenge.clockVersion;s.challenge.nextWeather=5400;s.challenge.godCooldowns={cthulhu:3600};s.challenge.daily.day=2;
 const oldCash=s.cash,loaded=parseSave(JSON.stringify(s));assert.equal(loaded.tick,3750);assert.equal(loaded.challenge.nextWeather,9000);assert.equal(loaded.challenge.godCooldowns.cthulhu,6000);assert.equal(loaded.cash,oldCash);assert.equal(loaded.challenge.daily.day,2);
 assert.equal(daylightAt(loaded.tick).clock,'14:00');assert.deepEqual(parseSave(JSON.stringify(loaded)),loaded);
});
test('the road-free tutorial opens the park and reaches its first two rewards',()=>{
 const sim=new Simulation(createCampaignState());brief(sim);place(sim,'pier',...suggestedCell(sim,'pier'));assert.equal(sim.isOpen(),true);assert.equal(sim.claimMission(),true);brief(sim);
 place(sim,'cafe',...suggestedCell(sim,'cafe'));place(sim,'toilet',...suggestedCell(sim,'toilet'));assert.equal(sim.claimMission(),true);assert.equal(sim.state.buildings.some(b=>b.kind==='path'),false);
});
test('night practices auto-keep up to three guests at dusk and allow summoning a club guest on an empty island at night',()=>{
 const sim=resort();place(sim,'entrance',...suggestedCell(sim,'entrance'));place(sim,'hall',...suggestedCell(sim,'hall'),'underground');place(sim,'statue',...suggestedCell(sim,'statue'),'underground');
 ticks(sim,260);
 assert.ok(sim.state.guests.filter(g=>g.status!=='leaving').length>=1);
 // Without manual daytime reservation, dusk automatically keeps up to 3 guests for night practices.
 night(sim);
 const kept=sim.state.guests.filter(g=>g.nightGuest&&g.status!=='leaving');
 assert.ok(kept.length>=1&&kept.length<=3,'expected auto-retained evening guests at 20:00');
 assert.equal(sim.startMini('portal',kept[0].id),null);
 sim.finishMini(true);

 // Even if the island has zero guests at night (e.g. hall finished after 20:00), summonNightGuest brings an adult evening guest.
 sim.state.guests=[];
 const visitorsBefore=sim.state.totalVisitors;
 assert.equal(sim.summonNightGuest(),true);
 assert.equal(sim.state.totalVisitors,visitorsBefore);
 const summoned=sim.state.guests.find(g=>g.nightGuest&&g.status!=='leaving');
 assert.ok(summoned&&summoned.age>=18);
 assert.equal(sim.startMini('mirror',summoned.id),null);
 sim.finishMini(true);

 // Summoning is rejected during evacuation and capped at 6 evening guests.
 for(let i=0;i<5;i++)assert.equal(sim.summonNightGuest(),true);
 assert.equal(typeof sim.summonNightGuest(),'string');
 sim.state.challenge.evacuating=true;
 assert.equal(typeof sim.summonNightGuest(),'string');
});
test('lesson 9 reopens a tutorial investigation if closed before trying a god petition',()=>{
 const sim=resort();sim.state.mission=8;sim.state.tutorial={briefed:8,page:0};sim.state.challenge.campaign.phase='prologue';sim.state.challenge.campaign.pactTried=false;
 sim.state.challenge.investigations=[];
 sim.step();
 assert.ok(sim.state.challenge.investigations.some(i=>i.stage==='research'||i.stage==='warning'));
});
