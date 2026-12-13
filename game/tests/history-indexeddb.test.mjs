import test from 'node:test';
import assert from 'node:assert/strict';
import { IDBFactory, IDBObjectStore } from 'fake-indexeddb';
import { createCampaignState, rebirth } from '../lib/game/campaign.ts';
import { Simulation } from '../lib/game/simulation.ts';
import { listSaveSlots, readSaveSlot, snapshotGame, archivePeak, deleteSaveSlot, saveGame, loadGame } from '../lib/game/storage.ts';
const historyKey='immaculate-island-save-v1-slots';
const request=r=>new Promise((resolve,reject)=>{r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});
const open=()=>request(indexedDB.open('immaculate-island',2));
const read=async(store,key)=>{const db=await open();try{return await request(db.transaction(store).objectStore(store).get(key));}finally{db.close();}};
async function environment(fn) {
 const previous={indexedDB:globalThis.indexedDB,localStorage:globalThis.localStorage,location:globalThis.location};
 const items=new Map();
 globalThis.indexedDB=new IDBFactory();
 globalThis.localStorage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v)};
 try {await fn(items);}finally{for(const [k,v]of Object.entries(previous)){if(v===undefined)delete globalThis[k];else globalThis[k]=v;}}
}
function abortPayloadWrites(){
 // eslint-disable-next-line typescript/unbound-method -- Fault injection delegates with the original receiver via apply.
 const put=IDBObjectStore.prototype.put;
 IDBObjectStore.prototype.put=function(...args){const result=put.apply(this,args);if(this.name==='snapshotData')queueMicrotask(()=>this.transaction.abort());return result;};
 return ()=>{IDBObjectStore.prototype.put=put;};
}

test('legacy slots migrate once, preserving exact originals and omitting payloads from the menu',()=>environment(async items=>{
 const state=createCampaignState();
 const raw=JSON.stringify([{id:'manual-old',name:'Old',savedAt:10,state:JSON.stringify(state)},
 {id:'peak-old',name:'Peak',savedAt:11,protected:true,state:JSON.stringify(state)},
 {id:'broken',name:'Broken',savedAt:99,state:'invalid'}]);
 items.set(historyKey,raw);
 const slots=await listSaveSlots();
 assert.equal(slots.length,2);assert.ok(slots.every(s=>!('state'in s)));
 assert.equal(slots[0].protected,true);assert.equal(slots[0].cash,1_000_000);
 assert.equal(items.get(historyKey),raw);assert.equal((await readSaveSlot('manual-old')).cash,state.cash);
 await deleteSaveSlot('manual-old');
 assert.equal((await listSaveSlots()).length,1); // Original backup cannot resurrect deleted slots.
 assert.equal(await read('snapshotData','current:manual-old'),undefined);
 assert.equal(items.get(historyKey),raw);
}));

test('an interrupted migration is atomic and can be retried without losing the legacy copy',()=>environment(async items=>{
 const state=createCampaignState(),raw=JSON.stringify([{id:'old',name:'Old',savedAt:1,state:JSON.stringify(state)}]);
 items.set(historyKey,raw);
 const restore=abortPayloadWrites();
 try {await assert.rejects(listSaveSlots());}finally{restore();}
 assert.equal(items.get(historyKey),raw);
 assert.equal(await read('migrations','current'),undefined);
 assert.equal(await read('snapshotMeta','current:old'),undefined);
 assert.equal((await listSaveSlots()).length,1);
 assert.deepEqual(await readSaveSlot('old'),state);
}));

test('IndexedDB rotation preserves protected archives and reads only the requested island',()=>environment(async items=>{
 const state=createCampaignState('challenging'),peak=await archivePeak(state);
 const originalNow=Date.now;let time=100000;
 Date.now=()=>time;
 try {
  for(let i=0;i<16;i++){time+=20000;await snapshotGame(state,'Manual');await snapshotGame(state,'Auto',true);}
  const slots=await listSaveSlots();
  assert.equal(slots.filter(s=>s.id.startsWith('auto-')).length,3);
  assert.equal(slots.filter(s=>s.id.startsWith('manual-')).length,12);
  assert.ok(slots.some(s=>s.id===peak&&s.protected));
  assert.equal(items.has(historyKey),false);
  const copy=await readSaveSlot(peak);copy.cash=0;
  assert.equal((await readSaveSlot(peak)).cash,1_000_000);
  // Metadata can still be shown if one payload is damaged; load falls back to a different valid snapshot.
  const db=await open(),tx=db.transaction('snapshotData','readwrite');
  await request(tx.objectStore('snapshotData').put('{','current:'+peak));db.close();
  assert.equal((await listSaveSlots()).length,16);
  await assert.rejects(readSaveSlot(peak));
  assert.equal((await loadGame()).cash,1_000_000);
 }finally{Date.now=originalNow;}
}));

test('failed peak commit prevents collapse and does not evict previous snapshots',()=>environment(async()=>{
 const state=createCampaignState();state.started=true;state.mission=10;state.tutorial={briefed:10,page:0};
 const sim=new Simulation(state),previous=await snapshotGame(state,'Before');
 const baseline=JSON.stringify(state),restore=abortPayloadWrites();
 let next=null;
 try {await assert.rejects(async()=>{next=rebirth(sim,await archivePeak(state));});}finally{restore();}
 assert.equal(next,null);assert.equal(JSON.stringify(state),baseline);
 assert.deepEqual((await listSaveSlots()).map(s=>s.id),[previous]);
 const peak=await archivePeak(state);assert.ok(rebirth(sim,peak));
 assert.equal((await readSaveSlot(peak)).mission,10);
}));

test('history remains writable with localStorage quota exhausted; current saves use IndexedDB',()=>environment(async()=>{
 localStorage.setItem=()=>{throw new Error('QuotaExceededError');};
 const state=createCampaignState('standard');state.cash=7654;
 const id=await snapshotGame(state,'Quota');
 await saveGame(state);
 assert.equal((await readSaveSlot(id)).cash,7654);
 assert.equal((await loadGame()).cash,7654);
}));

test('QA history and migration markers are scoped separately from the player',()=>environment(async()=>{
 const player=await snapshotGame(createCampaignState(),'Player');
 globalThis.location={search:'?qa=1&run=history-test'};
 const qa=await import('../lib/game/storage.ts?history-qa');
 assert.deepEqual(await qa.listSaveSlots(),[]);
 const state=createCampaignState();state.cash=1234;
 const testSave=await qa.snapshotGame(state,'QA');
 assert.equal((await qa.listSaveSlots()).length,1);
 assert.equal((await listSaveSlots()).length,1);
 await assert.rejects(qa.readSaveSlot(player));
 await qa.deleteSaveSlot(testSave);
 assert.equal((await readSaveSlot(player)).cash,1_000_000);
}));
