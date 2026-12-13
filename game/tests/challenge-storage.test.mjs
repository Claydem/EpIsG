import test from 'node:test';
import assert from 'node:assert/strict';
import {archivePeak,snapshotGame,listSaveSlots,loadGame} from '../lib/game/storage.ts';
import {createCampaignState,rebirth} from '../lib/game/campaign.ts';
import {Simulation,createState} from '../lib/game/simulation.ts';

test('protected peak survives manual rotation; a quota failure prevents any reset',async()=>{
 const previous=globalThis.localStorage,items=new Map();
 globalThis.localStorage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v)};
 try{const state=createCampaignState();state.started=true;state.mission=10;state.tutorial={briefed:10,page:0};const sim=new Simulation(state),id=await archivePeak(sim.state);for(let n=0;n<15;n++)await snapshotGame(sim.state,'manual '+n);assert.ok((await listSaveSlots()).some(s=>s.id===id&&s.protected));assert.equal((await listSaveSlots()).filter(s=>!s.protected).length,12);
 const before=JSON.stringify(sim.state);globalThis.localStorage.setItem=()=>{throw new Error('QuotaExceededError');};let reset=null;await assert.rejects(async()=>{reset=rebirth(sim,await archivePeak(sim.state));},/Quota/);assert.equal(reset,null);assert.equal(JSON.stringify(sim.state),before);
 }finally{globalThis.localStorage=previous;}
});
test('loading v1 preserves the exact original and corrupted current copies fall back to a valid snapshot',async()=>{
 const previous=globalThis.localStorage,items=new Map();globalThis.localStorage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v)};
 try{const key='immaculate-island-save-v1',old=createState();old.version=1;delete old.challenge;const raw=JSON.stringify(old);items.set(key,JSON.stringify({savedAt:1,state:raw}));const loaded=await loadGame();assert.equal(loaded.version,2);assert.equal(loaded.challenge.world,'legacy');assert.equal(items.get(key+'-original-v1'),raw);
 await snapshotGame(loaded,'safe copy');items.set(key,JSON.stringify({savedAt:99,state:'{"corrupted":true}'}));assert.equal((await loadGame()).cash,loaded.cash);
 }finally{globalThis.localStorage=previous;}
});
