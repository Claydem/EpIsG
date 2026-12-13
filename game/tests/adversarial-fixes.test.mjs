import test from 'node:test';
import assert from 'node:assert/strict';
import {IDBFactory} from 'fake-indexeddb';
import {SaveSession} from '../lib/game/save-session.ts';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,campaignBriefings} from '../lib/game/campaign.ts';
import {briefingPending,featureUnlocked,nextGuide,suggestedCell} from '../lib/game/progression.ts';
import {setLanguage} from '../lib/game/i18n.ts';
import {landCells} from '../lib/game/world.ts';
import {freshExperience} from '../lib/game/guest-experience.ts';
import {brief,place} from './fixtures.mjs';
import {TestLocks,installLocks} from './save-session-fixture.mjs';

let serial=0;
async function storageTabs(run) {
  const previous={indexedDB:globalThis.indexedDB,localStorage:globalThis.localStorage,location:globalThis.location};
  const restoreLocks=installLocks(),items=new Map(),tabs=[];
  globalThis.indexedDB=new IDBFactory();
  globalThis.localStorage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v)};
  const tab=async(scope='same')=>{
    globalThis.location={search:'?qa=1&run=fix-'+scope};
    const tabStorage=await import('../lib/game/storage.ts?fix-'+serial++);
    tabs.push(tabStorage);return tabStorage;
  };
  try {await run({tab,items});}
  finally {
    for(const t of tabs)await t.releaseSaveSession();restoreLocks();
    for(const [key,value]of Object.entries(previous)){if(value===undefined)delete globalThis[key];else globalThis[key]=value;}
  }
}

test('another tab cannot overwrite current, exit fallback, autosave history or the peak archive',()=>storageTabs(async({tab,items})=>{
  const a=await tab(),b=await tab();await a.acquireSaveSession();
  const initial=createCampaignState();initial.started=true;await a.saveGame(initial);
  const stale=await b.loadGame();
  const archive=await a.snapshotGame(initial,'Before');
  const latest=structuredClone(initial);latest.cash=12345;await a.saveGame(latest);
  const local=JSON.stringify([...items]);
  await assert.rejects(b.acquireSaveSession(),e=>e.reason==='busy');
  await assert.rejects(b.saveGame(stale),e=>e.reason==='inactive');
  await assert.rejects(b.snapshotGame(stale,'Stale auto',true));
  await assert.rejects(b.archivePeak(stale));await assert.rejects(b.deleteSaveSlot(archive));
  assert.equal(JSON.stringify([...items]),local,'exit fallback did not touch localStorage');
  assert.equal((await a.loadGame()).cash,12345);
  assert.equal((await a.listSaveSlots()).length,1);
  // Closing the owner allows a fresh Continue. Explicitly restoring an old archive is still valid.
  await a.releaseSaveSession();await b.acquireSaveSession();
  assert.equal((await b.loadGame()).cash,12345);
  await assert.rejects(a.saveGame(stale));
  const restored=await b.readSaveSlot(archive);await b.saveGame(restored);
  assert.equal((await b.loadGame()).cash,initial.cash);
}));

test('pending exit writes finish before ownership is released, and QA scopes remain independent',()=>storageTabs(async({tab})=>{
  const a=await tab(),b=await tab(),other=await tab('other');
  await a.acquireSaveSession();await other.acquireSaveSession();
  const factory=globalThis.indexedDB,open=factory.open.bind(factory);let release;
  factory.open=(...args)=>{
    const req=open(...args);let callback;
    Object.defineProperty(req,'onsuccess',{get:()=>callback,set:fn=>{
      callback=fn;req.addEventListener('success',()=>{release=()=>fn.call(req,new Event('success'));},{once:true});
    }});return req;
  };
  const state=createCampaignState();state.cash=54321;
  const saving=a.saveGame(state),closing=a.releaseSaveSession();
  await assert.rejects(b.acquireSaveSession(),e=>e.reason==='busy');
  // Wait for the fake database event, not an arbitrary timing delay.
  for(let i=0;!release&&i<100;i++)await new Promise(setImmediate);
  assert.ok(release);factory.open=open;release();await saving;await closing;
  await b.acquireSaveSession();assert.equal((await b.loadGame()).cash,54321);
  const own=createCampaignState();own.cash=321;await other.saveGame(own);
  assert.equal((await b.loadGame()).cash,54321);assert.equal((await other.loadGame()).cash,321);
}));

test('simultaneous ownership requests have exactly one winner, and unavailable locks fail closed',async()=>{
  const locks=new TestLocks(),a=new SaveSession(),b=new SaveSession();
  const results=await Promise.allSettled([a.acquire('island',locks),b.acquire('island',locks)]);
  assert.equal(results.filter(r=>r.status==='fulfilled').length,1);
  await a.release();await b.acquire('island',locks);assert.ok(b.owned);await b.release();
  await assert.rejects(a.acquire('unsupported',undefined),e=>e.reason==='unsupported');
  assert.throws(()=>a.assertOwned(),e=>e.reason==='inactive');
});

test('one to four optional venues cannot trap any difficulty before the hiring lesson',()=>{
  for(const difficulty of ['relaxed','standard','challenging'])for(let extra=1;extra<=4;extra++){
    const sim=new Simulation(createCampaignState(difficulty));brief(sim);
    place(sim,'pier',...suggestedCell(sim,'pier'));assert.equal(sim.claimMission(),true);
    assert.equal(featureUnlocked(sim.state,'management'),false,'must read the explanation first');
    assert.ok(campaignBriefings(sim.state).some(p=>p.title==='Кто встретит гостей'));
    brief(sim);assert.ok(featureUnlocked(sim.state,'management'));assert.ok(featureUnlocked(sim.state,'budget'));
    for(let i=0;i<extra;i++){
      const cell=landCells(sim.worldProfile).find(([x,z])=>sim.validate('lemonade',x,z,'surface')===null);
      assert.ok(cell);place(sim,'lemonade',...cell);
    }
    for(const kind of ['toilet','cafe'])place(sim,kind,...suggestedCell(sim,kind));
    while(!sim.missionDone()) {assert.equal(nextGuide(sim).target,'hire');assert.equal(sim.hire(),true);}
    assert.equal(sim.claimMission(),true);brief(sim);
    for(const kind of ['generator','carousel'])place(sim,kind,...suggestedCell(sim,kind));
    const loaded=new Simulation(parseSave(JSON.stringify(sim.state)));
    while(!loaded.missionDone()) {assert.equal(nextGuide(loaded).target,'hire');assert.equal(loaded.hire(),true);}
    assert.equal(loaded.claimMission(),true);assert.ok(briefingPending(loaded.state));
    assert.equal(loaded.state.buildings.filter(b=>b.kind==='lemonade').length,extra,'no forced demolition');
  }
});

test('completed assignment guides out of placement and returns to the reward in RU and EN',()=>{
  const sim=new Simulation(createCampaignState());brief(sim);place(sim,'pier',...suggestedCell(sim,'pier'));
  try {for(const language of ['ru','en']){
    setLanguage(language);assert.equal(nextGuide(sim,true).target,'cancel-tool');
    assert.match(nextGuide(sim,true).text,language==='ru'?/Вернуться к заданию/:/Return to assignment/);
    assert.equal(nextGuide(sim,false).target,'mission');
  }}finally{setLanguage('ru');}
});

test('occupied venue sale stays atomic and explains the automatic schedule in both languages',()=>{
  const sim=new Simulation(createCampaignState());brief(sim);place(sim,'pier',...suggestedCell(sim,'pier'));
  sim.claimMission();brief(sim);const id=place(sim,'cafe',...suggestedCell(sim,'cafe')),s=sim.state,b=s.buildings.find(b=>b.id===id),[x,z]=sim.nearestPort(b,[b.x,b.z]);
  s.guests.push({id:s.nextId++,name:'Audit guest',age:40,budget:120,x,z,color:0,hunger:50,fun:80,comfort:80,happiness:85,ageSeconds:10,status:'service',target:id,route:[],timer:3,visits:1,experience:freshExperience(s.challenge.nextProfileId++)});
  const before=JSON.stringify(s);
  try {for(const language of ['ru','en']){
    setLanguage(language);const reason=sim.remove(id);assert.match(reason,/20:00/);
    assert.doesNotMatch(reason,/закройте|close the park/);assert.equal(JSON.stringify(s),before);
  }}finally{setLanguage('ru');}
});
