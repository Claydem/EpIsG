import test from 'node:test';
import assert from 'node:assert/strict';
import {makeRitualPuzzle,puzzleMove,puzzleSolved,validPuzzle} from '../lib/game/ritual-puzzle.ts';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {park,ticks,brief} from './fixtures.mjs';
import {essenceChange,article} from '../lib/game/media.ts';
import {createCampaignState,rebirth,prepareCampaignResume} from '../lib/game/campaign.ts';
import {featureUnlocked} from '../lib/game/progression.ts';
import {mentorComment} from '../lib/game/mentor-comments.ts';

test('600 ritual layouts have a constructive solution within their budget, including large fields',()=>{
 for(let seed=1;seed<=600;seed++){
  let n=seed;const random=()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/2**32;};
  const p=makeRitualPuzzle(random,seed%22,['relaxed','standard','challenging'][seed%3]);
  assert.ok(validPuzzle(p));assert.equal(puzzleSolved(p),false);
  if(p.kind==='rotate'){for(let i=0;i<p.tiles.length;i++)while(p.turns[i])assert.ok(puzzleMove(p,i));}
  else for(const i of p.rewind){if(puzzleSolved(p))break;assert.ok(puzzleMove(p,i));}
  assert.ok(puzzleSolved(p));assert.ok(p.used<=p.budget);assert.equal(puzzleMove(p,0),false);
 }
});
test('evening newspaper is available at 20:00 and night updates do not charge public accounts again',()=>{
 const sim=park();sim.state.tick=1499;sim.pay(200,'test','income');sim.step();
 assert.equal(sim.state.challenge.reports.length,1);const report=sim.state.challenge.reports[0];assert.equal(report.day,1);assert.equal(report.income,200);
 const cash=sim.state.cash;essenceChange(sim,7,'night test');
 assert.equal(article(sim,-1,{ru:'Ночная запись',en:'Night entry'},{ru:'Секрет',en:'Secret'},0,null,'order').day,1);
 assert.equal(article(sim,-1,{ru:'Публичная запись',en:'Public entry'},{ru:'Новость',en:'News'}).day,2);
 const restored=new Simulation(parseSave(JSON.stringify(sim.state)));
 ticks(sim,1500);ticks(restored,1500);assert.deepEqual(restored.state,sim.state);assert.equal(sim.state.cash,cash);assert.equal(report.nightClosed,true);assert.ok(report.secret.sources.some(r=>r.label==='night test'&&r.amount===7));assert.equal(sim.state.challenge.reports.length,1);
});
test('ghost farewell ends in free play and old recovery saves keep their island and finances',()=>{
 const s=createCampaignState();s.started=true;s.mission=10;s.tutorial={briefed:10,page:0};
 const sim=new Simulation(rebirth(new Simulation(s),'test-archive'));brief(sim);assert.equal(sim.state.mission,14);assert.equal(sim.claimMission(),false);assert.equal(sim.missionDone(),false);assert.ok(featureUnlocked(sim.state,'territory'));
 const old=structuredClone(sim.state);old.mission=12;old.tutorial={briefed:12,page:0};old.challenge.campaign.phase='rebuild';const cash=old.cash,buildings=structuredClone(old.buildings);
 prepareCampaignResume(old);assert.equal(old.mission,14);assert.equal(old.cash,cash);assert.deepEqual(old.buildings,buildings);
});
test('puzzle input and save validation reject invalid moves without spending a turn',()=>{
 const sim=park();sim.startMini('ceremony');const before=JSON.stringify(sim.state.mini);assert.equal(sim.rotateRune(-1),false);assert.equal(sim.rotateRune(900),false);assert.equal(JSON.stringify(sim.state.mini),before);
 const bad=JSON.parse(JSON.stringify(sim.state));bad.mini.puzzle.tiles[0]=999;assert.throws(()=>parseSave(JSON.stringify(bad)));
});

test('practice cancellation refunds actual costs and can be retried without corrupting the report or save',()=>{
 const sim=park();sim.state.mission=4;sim.state.tutorial={briefed:4,page:0};sim.state.challenge.campaign.phase='prologue';
 const before={cash:sim.state.cash,cost:sim.state.dayCosts,allCosts:sim.state.operatingCosts,income:sim.state.dayIncome};
 for(let i=0;i<3;i++){assert.equal(sim.startMini('ceremony'),null);sim.rotateRune(1);sim.finishMini(true);assert.equal(sim.state.mini,null);}
 assert.equal(sim.state.cash,before.cash);assert.equal(sim.state.dayCosts,before.cost);assert.equal(sim.state.operatingCosts,before.allCosts);assert.equal(sim.state.dayIncome,before.income);
 assert.ok(parseSave(JSON.stringify(sim.state)));
 assert.equal(sim.state.challenge.daily.sources.find(r=>r.label==='Закрытые административные расходы').cost,0);
});

test('ghost comments neither create quests nor repeat within one day, and mute survives saves',()=>{
 const sim=park();sim.state.ghost=true;sim.state.mission=14;sim.state.tutorial={briefed:14,page:0};sim.state.challenge.campaign.phase='endless';
 sim.state.challenge.world={kind:'tiles',base:'legacy',cells:[]};
 mentorComment(sim,'profit');const c=sim.state.challenge.campaign,first=structuredClone(c.ghostComment);
 mentorComment(sim,'loss');assert.deepEqual(c.ghostComment,first);assert.equal(sim.missionDone(),false);
 c.commentsMuted=true;sim.state.tick+=3000;mentorComment(sim,'storm');assert.deepEqual(c.ghostComment,first);
 assert.equal(parseSave(JSON.stringify(sim.state)).challenge.campaign.commentsMuted,true);
});
