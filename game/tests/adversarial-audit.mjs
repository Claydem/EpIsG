// Post-fix diagnostic audit; supplements but does not replace browser playtesting.
// Run: node tests/adversarial-audit.mjs
// Findings are recorded without changing production code or browser saves.
import assert from 'node:assert/strict';
import {mkdir, writeFile, unlink} from 'node:fs/promises';
import {Simulation, parseSave} from '../lib/game/simulation.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {nextGuide, suggestedCell, featureUnlocked} from '../lib/game/progression.ts';
import {CATALOG} from '../lib/game/content.ts';
import {landCells} from '../lib/game/world.ts';
import {reclamationPlan, roomPortal} from '../lib/game/expansion.ts';
import {initializeCommunity} from '../lib/game/community.ts';
import {freshExperience} from '../lib/game/guest-experience.ts';
import {IDBFactory} from 'fake-indexeddb';
import {installLocks} from './save-session-fixture.mjs';
import {brief, place, ticks, solve} from './fixtures.mjs';

const directory = new URL('../outputs/adversarial-fixes-20261103/', import.meta.url);
await mkdir(directory, {recursive:true});
const results=[];
async function scenario(name, run) {
  try {const details=await run(); results.push({name,status:'checked',details});}
  catch(error) {results.push({name,status:'failed',error:error.stack});}
  console.log(JSON.stringify(results.at(-1)));
}
const saveRoundTrip=sim=>{
  const raw=JSON.stringify(sim.state), restored=new Simulation(parseSave(raw));
  assert.equal(JSON.stringify(restored.state),raw,'save/load changed the current state');
  return restored;
};
const buildSuggested=(sim,kind)=>place(sim,kind,...suggestedCell(sim,kind),CATALOG[kind].layer??'surface');
function ready(stage=6) {
  const sim=new Simulation(createCampaignState('challenging'));
  sim.state.started=true;sim.state.mission=stage;sim.state.tutorial={briefed:stage,page:0};
  sim.state.staff=20;sim.state.essence=1000;
  for(const kind of ['pier','generator','cafe','toilet','carousel'])buildSuggested(sim,kind);
  return sim;
}

await scenario('optional venue before carousel can be staffed on every difficulty',async()=>{
  const observations=[];
  for(const difficulty of ['relaxed','standard','challenging']){
    const sim=new Simulation(createCampaignState(difficulty));brief(sim);
    buildSuggested(sim,'pier');assert.equal(sim.claimMission(),true);brief(sim);
    for(const kind of ['lemonade','toilet','cafe'])buildSuggested(sim,kind);
    assert.equal(sim.claimMission(),true);brief(sim);
    for(const kind of ['generator','carousel'])buildSuggested(sim,kind);
    const carousel=sim.state.buildings.find(b=>b.kind==='carousel');
    const observed={difficulty,mission:sim.state.mission,staff:sim.state.staff,
      status:sim.status(carousel),missionDone:sim.missionDone(),guide:nextGuide(sim),
      budgetUnlocked:featureUnlocked(sim.state,'budget'),managementUnlocked:featureUnlocked(sim.state,'management'),hireResult:sim.hire()};
    assert.equal(observed.status,'Нужен сотрудник');assert.equal(observed.hireResult,true);
    assert.equal(observed.budgetUnlocked,true);assert.equal(observed.guide.target,'hire');
    const loaded=saveRoundTrip(sim);assert.equal(loaded.missionDone(),true);
    await writeFile(new URL(`staffing-${difficulty}.json`,directory),JSON.stringify(sim.state));
    assert.ok(sim.state.buildings.some(b=>b.kind==='lemonade'));
    observations.push({...observed,missionDoneAfterHiring:true});
  }
  return {finding:'A02',observations};
});

await scenario('duplicate building/reward and selling a required facility before claiming',()=>{
  const sim=new Simulation(createCampaignState());brief(sim);
  const point=suggestedCell(sim,'pier');place(sim,'pier',...point);
  const cash=sim.state.cash;
  assert.equal(sim.build('pier',...point,'surface').ok,false);assert.equal(sim.state.cash,cash);
  assert.equal(sim.claimMission(),true);const rewardCash=sim.state.cash;
  assert.equal(sim.claimMission(),false);assert.equal(sim.state.cash,rewardCash);brief(sim);
  for(const kind of ['toilet','cafe'])buildSuggested(sim,kind);
  assert.equal(sim.missionDone(),true);
  const cafe=sim.state.buildings.find(b=>b.kind==='cafe');assert.equal(sim.remove(cafe.id),null);
  const afterSale=sim.state.cash;
  assert.equal(sim.missionDone(),false);assert.equal(sim.claimMission(),false);assert.equal(sim.state.cash,afterSale);
  assert.equal(sim.remove(cafe.id),'Объект не найден');assert.equal(sim.state.cash,afterSale);
  buildSuggested(sim,'cafe');assert.equal(sim.missionDone(),true);saveRoundTrip(sim);
  return {duplicatesCharged:false,requiredObjectRechecked:true};
});

await scenario('occupied facility sale is blocked with an actionable automatic-schedule message',()=>{
  const sim=ready(),s=sim.state,b=s.buildings.find(b=>b.kind==='cafe');
  const [x,z]=sim.nearestPort(b,[b.x,b.z]);
  s.guests.push({id:s.nextId++,name:'Audit guest',age:40,budget:120,x,z,color:0,hunger:50,fun:80,comfort:80,happiness:85,ageSeconds:10,status:'service',target:b.id,route:[],timer:3,visits:1,experience:freshExperience(s.challenge.nextProfileId++)});
  const before=JSON.stringify(s),message=sim.remove(b.id);assert.equal(JSON.stringify(s),before);
  assert.match(message,/20:00/);assert.doesNotMatch(message,/закройте парк/);saveRoundTrip(sim);
  return {finding:'A03',message,protectedGuest:true};
});

await scenario('puzzle cancellation/reload/move exhaustion and duplicate completion',()=>{
  const sim=ready(4),initial=sim.state.cash;
  for(let i=0;i<4;i++){
    assert.equal(sim.startMini('ceremony'),null);sim.rotateRune(i);
    const loaded=saveRoundTrip(sim);assert.deepEqual(loaded.state.mini,sim.state.mini);
    sim.finishMini(true);assert.equal(sim.state.cash,initial);assert.equal(sim.state.lastOperationDay,-1);
    assert.equal(sim.finishMini(true),false);assert.equal(sim.state.cash,initial);
  }
  assert.equal(sim.startMini('ceremony'),null);const duplicateCash=sim.state.cash;
  assert.equal(sim.startMini('ceremony'),'Операция уже идёт');assert.equal(sim.state.cash,duplicateCash);
  for(let i=0;i<7;i++)sim.rotateRune(i);
  const loaded=saveRoundTrip(sim),result=solve(loaded);assert.equal(result.success,true);
  const essence=loaded.state.essence;assert.equal(loaded.finishMini(),false);assert.equal(loaded.state.essence,essence);
  sim.finishMini(true);assert.equal(sim.startMini('ceremony'),null);
  while(sim.state.mini.moves>0)sim.rotateRune(0);
  assert.equal(sim.rotateRune(1),false);const outcome=sim.finishMini();assert.equal(outcome.success,false);
  assert.equal(sim.startMini('ceremony'),'Следующая программа доступна завтра');saveRoundTrip(sim);
  return {reloadPreservesMoves:true,repeatedCancelRefundBalanced:true,duplicateReward:false,failureRequiresNextDay:true};
});

await scenario('overlapping land purchases and insufficient funds are atomic',()=>{
  const sim=ready(9);let point;
  for(let x=32;x<90&&!point;x++)for(let z=26;z<46;z++){
    const quote=reclamationPlan(sim,x,z,4);if(!quote.issue&&quote.cells.length===16){point=[x,z];break;}
  }
  assert.ok(point);const quote=reclamationPlan(sim,...point,4),cash=sim.state.cash;
  assert.equal(sim.reclaimArea(...point,4),true);assert.equal(sim.state.cash,cash-quote.cost);
  const before=JSON.stringify(sim.state);assert.equal(typeof sim.reclaimArea(...point,4),'string');assert.equal(JSON.stringify(sim.state),before);
  const overlap=[point[0]+2,point[1]],next=reclamationPlan(sim,...overlap,4);assert.equal(next.cells.length,8);
  sim.state.cash=next.cost-1;const short=JSON.stringify(sim.state);
  assert.equal(typeof sim.reclaimArea(...overlap,4),'string');assert.equal(JSON.stringify(sim.state),short);
  sim.state.cash=next.cost;assert.equal(sim.reclaimArea(...overlap,4),true);assert.equal(sim.state.cash,0);saveRoundTrip(sim);
  return {repeatCharge:false,overlapChargedOnlyNewCells:true,partialPurchase:false};
});

await scenario('free statue resale, populated statue protection and room switching',()=>{
  const sim=ready();for(const kind of ['entrance','hall','statue'])buildSuggested(sim,kind);
  const statue=sim.state.buildings.find(b=>b.kind==='statue'),cash=sim.state.cash;
  assert.equal(statue.purchaseCost,0);assert.equal(sim.remove(statue.id),null);assert.equal(sim.state.cash,cash);
  buildSuggested(sim,'statue');const occupied=sim.state.buildings.find(b=>b.kind==='statue');
  sim.state.order.followers.push({id:sim.state.nextId++,name:'Audit follower',statueId:occupied.id,joinedDay:1});initializeCommunity(sim.state);
  const before=JSON.stringify(sim.state);assert.equal(typeof sim.remove(occupied.id),'string');assert.equal(JSON.stringify(sim.state),before);
  assert.equal(sim.buyRoom(),true);const first=sim.state.challenge.dungeon.active;
  assert.equal(sim.buyRoom(),true);const second=sim.state.challenge.dungeon.active;assert.notEqual(first,second);
  assert.equal(sim.switchRoom(999),false);assert.equal(sim.state.challenge.dungeon.active,second);
  assert.equal(sim.switchRoom(first),true);const room=sim.state.challenge.dungeon.rooms.find(r=>r.id===first),[x,z]=roomPortal(room);
  place(sim,'hall',x-1,z-4,'underground');
  assert.equal(sim.switchRoom(second),true);saveRoundTrip(sim);
  return {freeStatueResaleProfit:0,occupiedStatueProtected:true,roomsDistinct:true};
});

await scenario('VIP double invitation and moving/selling a terminal during arrival',()=>{
  const sim=ready();for(const kind of ['water','bungalow','airport'])buildSuggested(sim,kind);
  assert.equal(sim.invite('chef'),null);const cash=sim.state.cash,flights=sim.state.transport.flights.length;
  assert.equal(typeof sim.invite('chef'),'string');assert.equal(sim.state.cash,cash);assert.equal(sim.state.transport.flights.length,flights);
  const airport=sim.state.buildings.find(b=>b.kind==='airport'),before=JSON.stringify(sim.state);
  assert.equal(typeof sim.remove(airport.id),'string');assert.equal(typeof sim.relocate(airport.id,airport.x,airport.z,1),'string');assert.equal(JSON.stringify(sim.state),before);
  sim.spawn();assert.ok(sim.state.transport.boats.length);
  const pier=sim.state.buildings.find(b=>b.kind==='pier'),withBoat=JSON.stringify(sim.state);
  assert.equal(typeof sim.relocate(pier.id,pier.x,pier.z,1),'string');assert.equal(JSON.stringify(sim.state),withBoat);
  const loaded=saveRoundTrip(sim);ticks(sim,100);ticks(loaded,100);assert.equal(JSON.stringify(loaded.state),JSON.stringify(sim.state));
  return {duplicateInvitationCharged:false,busyAirportProtected:true,busyPierProtected:true,arrivalRestoredExactly:true};
});

await scenario('two open sessions cannot overwrite newer progress with a stale island',async()=>{
  const previous={indexedDB:globalThis.indexedDB,localStorage:globalThis.localStorage,location:globalThis.location};
  const restoreLocks=installLocks(),items=new Map(),originalNow=Date.now;let time=10000,tabA,tabB;
  globalThis.indexedDB=new IDBFactory();
  globalThis.localStorage={getItem:key=>items.get(key)??null,setItem:(key,value)=>items.set(key,value)};
  globalThis.location={search:'?qa=1&run=adversarial-memory-only'};
  Date.now=()=>time;
  try {
    tabA=await import('../lib/game/storage.ts?audit-tab-a');
    tabB=await import('../lib/game/storage.ts?audit-tab-b');
    await tabA.acquireSaveSession();
    const sim=ready();await tabA.saveGame(sim.state);
    const stale=new Simulation(await tabB.loadGame());
    const cell=landCells(sim.worldProfile).find(([x,z])=>sim.validate('lamp',x,z,'surface')===null);
    const placed=place(sim,'lamp',...cell);time+=10000;await tabA.saveGame(sim.state);
    assert.ok((await tabA.loadGame()).buildings.some(b=>b.id===placed&&b.kind==='lamp'));
    time+=10000;await assert.rejects(tabB.acquireSaveSession(),e=>e.reason==='busy');
    await assert.rejects(tabB.saveGame(stale.state)); // Old tab autosave/pagehide is blocked.
    const loaded=await tabA.loadGame();
    assert.equal(loaded.buildings.some(b=>b.id===placed&&b.kind==='lamp'),true);
    await tabA.releaseSaveSession();await tabB.acquireSaveSession();
    assert.equal((await tabB.loadGame()).cash,sim.state.cash);
    return {finding:'A04',newBuildingPresentBeforeStaleSave:true,newBuildingPresentAfterStaleSave:true,
      newBalance:sim.state.cash,loadedBalance:loaded.cash,scope:'two storage module instances sharing an in-memory IndexedDB and localStorage; no real player data'};
  } finally {
    await tabA?.releaseSaveSession();await tabB?.releaseSaveSession();restoreLocks();
    Date.now=originalNow;
    for(const [key,value] of Object.entries(previous)){if(value===undefined)delete globalThis[key];else globalThis[key]=value;}
  }
});

await scenario('seeded unexpected sequences preserve saveability and deterministic continuation',async()=>{
  let checked=0;const runs=[];
  for(const seed of [17,101,2026,61103]){
    const sim=ready(9);sim.state.mission=14;sim.state.tutorial={briefed:14,page:0};sim.state.ghost=true;sim.state.challenge.campaign.phase='endless';
    for(const kind of ['entrance','hall','statue'])buildSuggested(sim,kind);
    let rng=seed;const random=n=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng%n;};
    const trace=[],kinds=['cafe','toilet','lemonade','ringToss','generator','lamp','garden','gift','carousel'];
    let cells=landCells(sim.worldProfile);
    try {
      for(let i=0;i<250;i++){
        const code=random(10),b=sim.state.buildings[random(sim.state.buildings.length)];let action;
        if(code===0){const kind=kinds[random(kinds.length)],point=cells[random(cells.length)];action=['build',kind,...point];sim.build(kind,...point,'surface',random(4));}
        if(code===1){action=['remove',b.id,b.kind];sim.remove(b.id);}
        if(code===2){const point=cells[random(cells.length)];action=['move',b.id,...point];sim.relocate(b.id,...point,random(4));}
        if(code===3){action=['rotate',b.id];sim.relocate(b.id,b.x,b.z,(b.rotation+1)%4);}
        if(code===4){action=['hire'];sim.hire();}
        if(code===5){action=['upgrade',b.id];sim.upgrade(b.id,'capacity');}
        if(code===6){action=['time',sim.state.mini?0:25];ticks(sim,action[1]);}
        if(code===7){action=['ritual',sim.state.mini?'cancel':'start'];if(sim.state.mini)sim.finishMini(true);else sim.startMini('ceremony');}
        if(code===8){action=['room',random(4)];if(action[1]===0&&sim.state.challenge.dungeon.rooms.length<8)sim.buyRoom();else sim.switchRoom(action[1]);}
        if(code===9){const point=cells[random(cells.length)];action=['reclaim',...point];sim.reclaimArea(...point,2);cells=landCells(sim.worldProfile);}
        trace.push(action);const restored=saveRoundTrip(sim);
        if(i%25===0&&!sim.state.mini){ticks(sim,10);ticks(restored,10);assert.equal(JSON.stringify(restored.state),JSON.stringify(sim.state),'continuation after reload diverged');}
        checked++;
      }
      runs.push({seed,actions:trace.length,status:'passed',guests:sim.state.guests.length,buildings:sim.state.buildings.length});
      await unlink(new URL(`random-${seed}-failure.json`,directory)).catch(error=>{if(error.code!=='ENOENT')throw error;});
    } catch(error) {
      await writeFile(new URL(`random-${seed}-failure.json`,directory),JSON.stringify({seed,trace,state:sim.state,error:error.stack},null,2));
      runs.push({seed,actions:trace.length,status:'failed',error:error.message});
    }
  }
  return {checked,runs};
});

const summary={date:'2026-11-03',scope:'public simulation APIs; browser not available in this continuation',results};
await writeFile(new URL('results.json',directory),JSON.stringify(summary,null,2));
console.log('Audit report: '+new URL('results.json',directory).pathname);
if(results.some(r=>r.status==='failed'||r.details?.runs?.some(v=>v.status==='failed')))process.exitCode=1;
