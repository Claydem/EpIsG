import test from 'node:test';
import assert from 'node:assert/strict';
import { IDBFactory } from 'fake-indexeddb';
import { saveGame, loadGame } from '../lib/game/storage.ts';
import { createCampaignState } from '../lib/game/campaign.ts';

test('exit save writes synchronously and an earlier pending database save cannot replace it',async()=>{
 const old={localStorage:globalThis.localStorage,indexedDB:globalThis.indexedDB},items=new Map();
 globalThis.localStorage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v)};
 const factory=new IDBFactory(),open=factory.open.bind(factory);let first=true,release;
 // Hold the first DB-open callback while a later save commits, as on a slow or suspended tab.
 factory.open=(...args)=>{
  const req=open(...args);
  if(first){first=false;let callback;Object.defineProperty(req,'onsuccess',{get:()=>callback,set:fn=>{
    callback=fn;req.addEventListener('success',()=>{release=()=>fn.call(req,new Event('success'));},{once:true});
  }});}
  return req;
 };
 globalThis.indexedDB=factory;
 try {
  const state=createCampaignState();state.started=true;
  const earlier=saveGame(state);state.cash=12345;
  const latest=saveGame(state);
  const local=JSON.parse(items.get('immaculate-island-save-v1'));
  assert.equal(JSON.parse(local.state).cash,12345,'no await before exit copy');
  await latest;assert.ok(release);release();await earlier;
  items.clear();assert.equal((await loadGame()).cash,12345,'latest database copy survives older completion');
 } finally {for(const [k,v]of Object.entries(old)){if(v===undefined)delete globalThis[k];else globalThis[k]=v;}}
});
