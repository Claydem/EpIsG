import test from 'node:test';
import assert from 'node:assert/strict';
import {saveGame, loadGame, archivePeak} from '../lib/game/storage.ts';
import {createCampaignState, trainingForecast} from '../lib/game/campaign.ts';
import {forecastWeather} from '../lib/game/disasters.ts';
import {park, ticks} from './fixtures.mjs';

function storageEnvironment(t, factory) {
  const original={indexedDB:globalThis.indexedDB,localStorage:globalThis.localStorage};
  const data=new Map();
  globalThis.indexedDB=factory;
  globalThis.localStorage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)};
  t.after(()=>{for(const [key,value] of Object.entries(original)){
    if(value===undefined)delete globalThis[key];else globalThis[key]=value;
  }});
  t.mock.timers.enable({apis:['setTimeout']});
  return data;
}

test('a stalled database open cannot trap saving/loading, and a late connection is closed',async t=>{
  const pending=[];let closed=0;
  storageEnvironment(t,{open:()=>{const req={result:{close:()=>closed++}};pending.push(req);return req;}});
  const state=createCampaignState();state.started=true;state.cash=12345;
  const saving=saveGame(state);t.mock.timers.tick(3000);await saving;
  pending[0].onsuccess();assert.equal(closed,1);
  const loading=loadGame();t.mock.timers.tick(3000);
  assert.equal((await loading).cash,12345,'recover the synchronous device copy');
  const archive=archivePeak(state), rejection=assert.rejects(archive,/Хранилище не отвечает/);
  t.mock.timers.tick(3000);await rejection;
});

test('stalled reads and writes time out, abort transactions and preserve the latest local island',async t=>{
  let aborted=0,closed=0;
  const db={close:()=>closed++,transaction:()=>{
    const tx={abort:()=>aborted++,objectStore:()=>({get:()=>({transaction:tx})})};return tx;
  }};
  const data=storageEnvironment(t,{open:()=>{const req={result:db};queueMicrotask(()=>req.onsuccess());return req;}});
  const state=createCampaignState();state.started=true;state.cash=8765;
  data.set('immaculate-island-save-v1',JSON.stringify({savedAt:Date.now(),state:JSON.stringify(state)}));
  const loading=loadGame();await new Promise(setImmediate);t.mock.timers.tick(5000);
  assert.equal((await loading).cash,8765);assert.equal(aborted,1);assert.equal(closed,1);
  state.cash=6543;const saving=saveGame(state);await new Promise(setImmediate);t.mock.timers.tick(5000);await saving;
  assert.equal(aborted,2);assert.equal(closed,2);
  assert.equal(JSON.parse(JSON.parse(data.get('immaculate-island-save-v1')).state).cash,6543);
});

test('the training storm reaches recovery in 36 seconds without shortening normal weather',()=>{
  const sim=park();sim.state.mission=7;sim.state.tutorial={briefed:7,page:0};sim.state.challenge.campaign.phase='prologue';
  const start=sim.state.tick;assert.equal(trainingForecast(sim),true);
  assert.equal(sim.state.challenge.weather.start-start,120);
  ticks(sim,360);assert.equal(sim.state.challenge.campaign.stormHandled,true);
  assert.equal(sim.state.challenge.weather.stage,'recovery');
  const normal=park();forecastWeather(normal,'storm');
  assert.ok(normal.state.challenge.weather.end-normal.state.tick>=5250);
});
