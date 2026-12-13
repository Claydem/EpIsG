import test from 'node:test';
import assert from 'node:assert/strict';
import {NullEngine,Scene,ArcRotateCamera,Vector3,TransformNode,MeshBuilder,StandardMaterial,Color3} from '@babylonjs/core';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,rebirth,campaignObjectives} from '../lib/game/campaign.ts';
import {DIFFICULTIES} from '../lib/game/difficulty.ts';
import {CATALOG} from '../lib/game/content.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {repayLegacyDebt} from '../lib/game/recovery.ts';
import {closeDaily} from '../lib/game/media.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {configureOrbit} from '../lib/game/camera-controls.ts';
import {createMegaproject,animateMegaproject} from '../lib/game/megaproject-models.ts';
import {CollapseVisual} from '../lib/game/collapse-visual.ts';
import {collapseProgress} from '../lib/game/collapse-story.ts';
import {brief,place} from './fixtures.mjs';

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

function workshop(scene) {
  const materials=new Map();
  const w={scene,mat(color,alpha=1){const key=color+alpha;if(!materials.has(key)){const m=new StandardMaterial(key,scene);m.diffuseColor=Color3.FromHexString(color);m.alpha=alpha;materials.set(key,m);}return materials.get(key);}};
  const finish=(m,x,y,z,color,parent)=>{m.position.set(x,y,z);m.parent=parent;m.material=w.mat(color);return m;};
  w.box=(n,width,height,depth,x,y,z,c,p)=>finish(MeshBuilder.CreateBox(n,{width,height,depth},scene),x,y,z,c,p);
  w.cylinder=(n,diameter,height,x,y,z,c,p,top=diameter,sides=12)=>finish(MeshBuilder.CreateCylinder(n,{diameterBottom:diameter,diameterTop:top,height,tessellation:sides},scene),x,y,z,c,p);
  w.sphere=(n,diameter,x,y,z,c,p)=>finish(MeshBuilder.CreateSphere(n,{diameter,segments:12},scene),x,y,z,c,p);return w;
}

test('megaproject geometry stays inside its build footprint at nonzero world coordinates, with moving rides',()=>{
  const engine=new NullEngine();try{for(const kind of ['neverland','atlantis','eden']) {
    const scene=new Scene(engine),root=new TransformNode(kind,scene);root.position.set(40,2,-30);const span=CATALOG[kind].size*2;
    assert.ok(createMegaproject(workshop(scene),root,kind,span));animateMegaproject(root,0);
    let vertices=0;for(const mesh of root.getChildMeshes()){mesh.computeWorldMatrix(true);const b=mesh.getBoundingInfo().boundingBox;
      assert.ok([b.minimumWorld.x,b.maximumWorld.y,b.maximumWorld.z].every(Number.isFinite));assert.ok(b.minimumWorld.x>=40-span/2-.15,kind+' left');assert.ok(b.maximumWorld.x<=40+span/2+.15,kind+' right');assert.ok(b.minimumWorld.z>=-30-span/2-.15,kind+' back');assert.ok(b.maximumWorld.z<=-30+span/2+.15,kind+' front');vertices+=mesh.getTotalVertices();
    }
    assert.ok(vertices>1000);assert.ok(root.getChildMeshes().length<80,'static details are batched');
    if(kind==='neverland'){const car=root.getDescendants().find(n=>n.name==='coaster-car'),before=car.position.clone();animateMegaproject(root,3);assert.ok(Vector3.Distance(before,car.position)>1);}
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
