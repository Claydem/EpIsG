import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import { ArcRotateCamera, LoadAssetContainerAsync, Scene, TransformNode, Vector3 } from '../lib/game/babylon.ts';
const {Simulation,parseSave} = await import('../lib/game/simulation.ts');
const {createCampaignState,rebirth,campaignObjectives} = await import('../lib/game/campaign.ts');
const {DIFFICULTIES} = await import('../lib/game/difficulty.ts');
const {CATALOG} = await import('../lib/game/content.ts');
const {suggestedCell} = await import('../lib/game/progression.ts');
const {repayLegacyDebt} = await import('../lib/game/recovery.ts');
const {closeDaily} = await import('../lib/game/media.ts');
const {DAY_TICKS} = await import('../lib/game/challenge-types.ts');
const {configureOrbit} = await import('../lib/game/camera-controls.ts');
const {animateMegaproject} = await import('../lib/game/megaproject-models.ts');
const {ChallengeModels} = await import('../lib/game/challenge-models.ts');
const {CollapseVisual} = await import('../lib/game/collapse-visual.ts');
const {collapseProgress} = await import('../lib/game/collapse-story.ts');
import {brief,place} from './fixtures.mjs';

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

function peak(difficulty='standard') {
  const s=createCampaignState(difficulty);s.started=true;s.mission=10;s.tutorial={briefed:10,page:0};return new Simulation(s);
}
function ready() {
  const s=createCampaignState();s.started=true;s.mission=9;s.tutorial={briefed:9,page:0};s.staff=70;s.essence=2000;
  const sim=new Simulation(s);for(let i=0;i<12;i++)assert.ok(sim.expand(i));return sim;
}
const rebuild=(difficulty='standard')=>new Simulation(rebirth(peak(difficulty),'fixture-archive'));

test('all tutorials share a million-dollar budget and rules; difficulty starts at the archived collapse',()=>{
  const settings=[];
  for(const difficulty of Object.keys(DIFFICULTIES)) {
    const sim=peak(difficulty);assert.equal(sim.state.cash,1_000_000);settings.push(sim.settings);
    const before=JSON.stringify(sim.state),s=rebirth(sim,'verified');assert.equal(JSON.stringify(sim.state),before);
    const next=new Simulation(s),cfg=DIFFICULTIES[difficulty];assert.equal(next.settings,cfg);assert.equal(s.cash,cfg.rebuildCash);
    assert.equal(s.challenge.recovery.debt,cfg.legacyDebt);assert.equal(next.prestige(),-cfg.stigma);assert.equal(s.trust,cfg.rebuildTrust);
    if(difficulty!=='relaxed')assert.ok(s.cash-s.challenge.recovery.debt<0);
    assert.equal(s.essence,0);assert.equal(s.guests.length,0);assert.equal(s.sectors.length,0);assert.ok(s.challenge.articles.some(a=>a.topic==='collapse'&&a.body.ru.includes('налог')));
    assert.deepEqual(parseSave(JSON.stringify(s)),s);
  }
  assert.deepEqual(settings[0],settings[1]);assert.deepEqual(settings[1],settings[2]);
});

test('debt grace, interest, reserve and daily repayment are deterministic and settled once',()=>{
  const sim=rebuild(),s=sim.state,r=s.challenge.recovery;
  s.tick=DAY_TICKS;s.cash=5000;s.dayIncome=4000;s.dayCosts=1000;
  closeDaily(sim);assert.equal(r.debt,24000);assert.equal(r.interest,0);
  s.tick=DAY_TICKS*4;s.dayIncome=4000;s.dayCosts=1000;s.challenge.daily.departures=4;s.challenge.daily.reviewSum=340;
  closeDaily(sim);assert.equal(r.interest,48);assert.equal(r.paid,846);assert.equal(s.cash,3794);assert.equal(r.stigma,24); // 4.5% current tax is paid before the 30% creditor share.
  const once=JSON.stringify(s);closeDaily(sim);assert.equal(JSON.stringify(s),once);
  const after=new Simulation(parseSave(JSON.stringify(s)));assert.deepEqual(after.state,s);
  after.state.cash=1900;after.state.tick+=DAY_TICKS;after.state.dayIncome=4000;after.state.dayCosts=1000;closeDaily(after);assert.equal(after.state.cash,1720);assert.equal(after.state.challenge.recovery.paid,846);
});

test('manual debt payments are atomic, bounded, accounted and old saves acquire no new liabilities',()=>{
  const sim=rebuild(),before=JSON.stringify(sim.state);
  for(const amount of [NaN,Infinity,-1,0,999999])assert.equal(repayLegacyDebt(sim,amount),false);
  assert.equal(JSON.stringify(sim.state),before);assert.ok(repayLegacyDebt(sim,1000));assert.equal(sim.state.challenge.recovery.debt,23000);assert.equal(sim.state.dayCosts,1000);
  sim.state.cash=24000;assert.ok(repayLegacyDebt(sim,24000));assert.equal(sim.state.challenge.recovery.debt,0);assert.equal(sim.state.cash,1000);
  const old=structuredClone(sim.state);delete old.challenge.recovery;assert.equal(parseSave(JSON.stringify(old)).challenge.recovery.debt,0);
  const corrupt=structuredClone(sim.state);corrupt.challenge.recovery.debt=-10;assert.throws(()=>parseSave(JSON.stringify(corrupt)));
  sim.state.mission=13;assert.deepEqual(campaignObjectives(sim),[]);assert.equal(sim.missionDone(),false);
});

test('three megaprojects use real footprints and charge both resources once; duplicate and early recovery builds fail',()=>{
  const sim=ready();
  for(const kind of ['neverland','atlantis','eden']) {
    const cell=suggestedCell(sim,kind);assert.ok(cell,kind);const d=CATALOG[kind],cash=sim.state.cash,essence=sim.state.essence;
    sim.state.essence=d.essenceCost-1;const before=JSON.stringify(sim.state);assert.equal(sim.build(kind,...cell,'surface').ok,false);assert.equal(JSON.stringify(sim.state),before);
    sim.state.essence=essence;place(sim,kind,...cell);assert.equal(sim.state.cash,cash-d.cost);assert.equal(sim.state.essence,essence-d.essenceCost);
    const built=JSON.stringify(sim.state);assert.equal(sim.build(kind,5,5,'surface').ok,false);assert.equal(JSON.stringify(sim.state),built);
  }
  assert.ok(parseSave(JSON.stringify(sim.state)));
  const next=rebuild();brief(next);next.state.cash=1_000_000;next.state.essence=1000;assert.match(next.validate('neverland',10,10,'surface'),/55/);
});

test('right drag maps to unlimited orbit, left and middle drag pan while Shift reserves path painting',()=>{
  const engine=new NullEngine();try{const scene=new Scene(engine),camera=new ArcRotateCamera('camera',0,1,50,Vector3.Zero(),scene);
    configureOrbit(camera);configureOrbit(camera);
    const input=camera.movement.input;assert.equal(input.resolveInteraction('pointer',{button:2,modifiers:{}}).interaction,'rotate');assert.equal(input.resolveInteraction('pointer',{button:1,modifiers:{}}).interaction,'pan');
    assert.deepEqual(camera.inputs.attached.pointers.buttons,[0,1,2]);assert.equal(camera.lowerAlphaLimit,null);assert.equal(camera.upperAlphaLimit,null);
    assert.equal(input.resolveInteraction('pointer',{button:0,modifiers:{shift:false,ctrl:false}}).interaction,'pan');
    assert.notEqual(input.resolveInteraction('pointer',{button:0,modifiers:{shift:false,ctrl:false}}).sensitivity,0);
    assert.equal(input.resolveInteraction('pointer',{button:0,modifiers:{shift:true,ctrl:false}}).sensitivity,0);
    assert.equal(input.getEntries('pointer','rotate',{button:2}).length,1);
    camera.alpha=Math.PI*5;camera.getViewMatrix();assert.equal(camera.alpha,Math.PI*5);
  }finally{engine.dispose();}
});

test('megaproject Cycles-baked geometry stays inside its build footprint at nonzero world coordinates, with moving rides',async()=>{
  const engine=new NullEngine();try{for(const kind of ['neverland','atlantis','eden']) {
    const scene=new Scene(engine),root=new TransformNode(kind,scene);root.position.set(40,2,-30);const span=CATALOG[kind].size*2;
    const models=new ChallengeModels(scene,{addShadowCaster(){}},localBabylonLoader);
    assert.equal(await models.attach({id:1,kind,layer:'surface',level:1},root,span),true);
    animateMegaproject(root,0);
    const heroParts=root.getChildMeshes().filter(m=>m.name==='challenge-part');
    let vertices=0;for(const mesh of heroParts){mesh.computeWorldMatrix(true);const b=mesh.getBoundingInfo().boundingBox;
      assert.ok([b.minimumWorld.x,b.maximumWorld.y,b.maximumWorld.z].every(Number.isFinite));assert.ok(b.minimumWorld.x>=40-span/2-.2,kind+' left');assert.ok(b.maximumWorld.x<=40+span/2+.2,kind+' right');assert.ok(b.minimumWorld.z>=-30-span/2-.2,kind+' back');assert.ok(b.maximumWorld.z<=-30+span/2+.2,kind+' front');vertices+=mesh.getTotalVertices();
    }
    assert.ok(vertices>10000,kind+' high-detail sculpted vertices');
    if(kind==='neverland'){const rig=root.getDescendants(false).find(n=>n.name==='mega-live-neverland');assert.ok(rig,'neverland live rig present');const snap0=rig.getDescendants(false).map(n=>n.position.clone());animateMegaproject(root,3);const moved=rig.getDescendants(false).some((n,i)=>Vector3.Distance(snap0[i],n.position)>0.5);assert.ok(moved,'neverland rides move under animateMegaproject');}
    scene.dispose();
  }}finally{engine.dispose();}
});

test('collapse affects both layers, skips safely and restores the intact scene without touching building data',()=>{
  const engine=new NullEngine();try{
    const scene=new Scene(engine),camera=new ArcRotateCamera('camera',0,1,60,Vector3.Zero(),scene);
    const buildings=[{id:1,kind:'cafe',layer:'surface'},{id:2,kind:'hall',layer:'underground'}],before=JSON.stringify(buildings),roots=new Map();
    for(const b of buildings){const root=new TransformNode(b.kind,scene);root.position.set(b.id*3,2,4);roots.set(b.id,root);}
    const r={scene,camera,roots,entryMarkers:new Map(),layer:'surface',setLayer(layer){this.layer=layer;for(const b of buildings)roots.get(b.id).setEnabled(b.layer===layer);},setTool(){},select(){},syncGuests(){},syncTransport(){}};
    const sequence=new CollapseVisual(r,buildings);sequence.skip();for(const root of roots.values())assert.equal(root.isEnabled(),false);assert.equal(r.layer,'surface');
    assert.equal(JSON.stringify(buildings),before);sequence.dispose();assert.equal(r.layer,'surface');for(const root of roots.values()){assert.equal(root.position.y,2);assert.equal(root.scaling.y,1);assert.equal(root.rotation.z,0);}
    assert.equal(scene.meshes.length,0);for(let id=1;id<500;id++){assert.equal(collapseProgress(0,id,false),0);assert.equal(collapseProgress(10,id,false),1);assert.equal(collapseProgress(10,id,true),1);}
  }finally{engine.dispose();}
});
