import test from 'node:test';
import assert from 'node:assert/strict';
import {Simulation,createState,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,campaignBriefings} from '../lib/game/campaign.ts';
import {featureUnlocked,suggestedCell} from '../lib/game/progression.ts';
import {startDistrict,pauseDistrict,cancelDistrict,DISTRICT_INTERVAL} from '../lib/game/district-projects.ts';
import {brief,place,ticks} from './fixtures.mjs';

function finalLesson(){const s=createCampaignState();s.started=true;s.mission=9;s.tutorial={briefed:8,page:0};return new Simulation(s);}
function prepared(){const sim=finalLesson();brief(sim);place(sim,'pier',...suggestedCell(sim,'pier'));place(sim,'entrance',...suggestedCell(sim,'entrance'));return sim;}
function finish(sim){for(let t=0;sim.state.challenge.campaign.districts.length<3&&t<10000;t++)sim.step();assert.equal(sim.state.challenge.campaign.districts.length,3);assert.equal(sim.state.challenge.campaign.project,undefined);}

test('surface expansion and contractors stay locked through every earlier lesson and every unfinished final page',()=>{
 for(let mission=0;mission<9;mission++){
  const s=createCampaignState();s.mission=mission;s.tutorial={briefed:mission-1,page:0};const sim=new Simulation(s);brief(sim);
  assert.equal(featureUnlocked(s,'territory'),false);assert.equal(startDistrict(sim,0),false);
  const before=JSON.stringify(s);assert.equal(typeof sim.reclaimArea(46,32,2),'string');assert.equal(sim.expand(4),false);assert.equal(JSON.stringify(s),before);
 }
 const sim=finalLesson();for(let p=0;p<campaignBriefings(sim.state).length-1;p++){sim.advanceBriefing();assert.equal(featureUnlocked(sim.state,'territory'),false);assert.equal(startDistrict(sim,0),false);}
 sim.advanceBriefing();assert.equal(featureUnlocked(sim.state,'territory'),true);
 const legacy=createState();legacy.started=true;legacy.mission=3;legacy.tutorial={briefed:3,page:0};assert.equal(featureUnlocked(legacy,'territory'),true);
});

test('underground rooms still open at their own briefing before surface expansion',()=>{
 const s=createCampaignState();s.started=true;s.mission=5;s.tutorial={briefed:5,page:0};const sim=new Simulation(s);
 place(sim,'entrance',...suggestedCell(sim,'entrance'));assert.equal(featureUnlocked(s,'territory'),false);assert.equal(sim.buyRoom(),true);assert.equal(s.challenge.dungeon.rooms.length,1);
});

test('final lesson automatically commissions three sequential districts; no land appears on commissioning',()=>{
 const sim=prepared(),land=sim.worldProfile.cells.length,buildings=sim.state.buildings.length,cash=sim.state.cash;
 sim.step();assert.equal(sim.state.challenge.campaign.project.id,0);assert.equal(sim.worldProfile.cells.length,land);assert.equal(sim.state.buildings.length,buildings);assert.equal(sim.state.cash,cash);
 assert.equal(startDistrict(sim,1),false);assert.equal(sim.claimMission(),false);
 ticks(sim,DISTRICT_INTERVAL);assert.ok(sim.worldProfile.cells.length>land&&sim.worldProfile.cells.length<land+128);assert.equal(sim.state.buildings.length,buildings);
 finish(sim);assert.equal(sim.worldProfile.cells.length,land+384);assert.deepEqual(sim.state.challenge.campaign.districts,[0,1,2]);assert.ok(sim.state.buildings.length>30);parseSave(JSON.stringify(sim.state));
});

test('pausing and mid-project save/load cannot lose or duplicate purchased stages',()=>{
 const sim=prepared();sim.step();ticks(sim,DISTRICT_INTERVAL*2);assert.equal(pauseDistrict(sim),true);
 const before={land:sim.worldProfile.cells.length,cursor:sim.state.challenge.campaign.project.cursor,buildings:sim.state.buildings.length};ticks(sim,45);
 assert.equal(sim.worldProfile.cells.length,before.land);assert.equal(sim.state.challenge.campaign.project.cursor,before.cursor);assert.equal(sim.state.buildings.length,before.buildings);
 const loaded=new Simulation(parseSave(JSON.stringify(sim.state)));pauseDistrict(sim);pauseDistrict(loaded);
 finish(sim);finish(loaded);assert.deepEqual(loaded.state,sim.state);
});

test('cash shortage pauses the next step without partial charges; cancellation keeps completed land and stops the automatic sequence',()=>{
 const sim=prepared();sim.step();sim.state.cash=100;const before=sim.worldProfile.cells.length;ticks(sim,DISTRICT_INTERVAL);
 const p=sim.state.challenge.campaign.project;assert.equal(p.paused,true);assert.equal(p.issue,'funds');assert.equal(p.spent,0);assert.equal(sim.worldProfile.cells.length,before);assert.equal(sim.state.cash,100);
 sim.state.cash=1e6;pauseDistrict(sim);ticks(sim,DISTRICT_INTERVAL);assert.ok(sim.worldProfile.cells.length>before);
 const completed=sim.worldProfile.cells.length;cancelDistrict(sim);ticks(sim,40);assert.equal(sim.worldProfile.cells.length,completed);assert.equal(sim.state.challenge.campaign.project,undefined);assert.equal(sim.state.challenge.campaign.autoExpansion,false);
 assert.equal(startDistrict(sim,0),true);assert.equal(sim.state.challenge.campaign.autoExpansion,true);
});

test('malformed project saves are rejected and old saves without construction queues retain their existing land',()=>{
 const sim=prepared();sim.step();const value=JSON.stringify(sim.state);
 for(const mutate of [s=>s.challenge.campaign.project.cursor=-1,s=>s.challenge.campaign.project.actions[0].cells=[[Infinity,0]],s=>s.challenge.campaign.autoExpansion='yes',s=>s.challenge.campaign.project.actions[0]={type:'building',kind:'unknown',x:1,z:2,layer:'surface',rotation:0}]){const s=JSON.parse(value);mutate(s);assert.throws(()=>parseSave(JSON.stringify(s)));}
 const old=JSON.parse(value);delete old.challenge.campaign.project;delete old.challenge.campaign.autoExpansion;old.mission=3;old.tutorial={briefed:3,page:0};old.challenge.world.cells=[[46,32]];
 const loaded=parseSave(JSON.stringify(old));assert.deepEqual(loaded.challenge.world.cells,[[46,32]]);assert.equal(featureUnlocked(loaded,'territory'),false);
});

test('a player building on a planned site pauses contractors without overwriting the building or charging the blocked stage',()=>{
 const sim=prepared();sim.step();const p=sim.state.challenge.campaign.project;
 let index=-1;
 for(let t=0;t<200&&index<0;t++){
  index=p.actions.findIndex((a,i)=>i>=p.cursor&&a.type==='building'&&sim.validate('lamp',a.x,a.z,'surface')===null);
  if(index<0)sim.step();
 }
 assert.ok(index>=0);const target=p.actions[index],manual=sim.build('lamp',target.x,target.z,'surface');assert.equal(manual.ok,true);
 const paid=p.spent;for(let t=0;t<200&&!p.paused;t++)sim.step();assert.equal(p.paused,true);assert.equal(p.issue,'site');assert.equal(p.cursor,index);assert.ok(p.spent>=paid);
 assert.equal(sim.state.buildings.find(b=>b.id===manual.id).kind,'lamp');parseSave(JSON.stringify(sim.state));
});
