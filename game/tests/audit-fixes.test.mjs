import test from 'node:test';
import assert from 'node:assert/strict';
import './audit-loader.mjs';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {openInvestigation} from '../lib/game/investigations.ts';
import {closeDaily} from '../lib/game/media.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {buildingLimit} from '../lib/game/limits.ts';
import {DEFAULT_GRAPHICS,GRAPHICS_PRESETS,loadGraphics,saveGraphics,normalizeGraphics,graphicsPreset} from '../lib/game/graphics.ts';
import {park} from './fixtures.mjs';
import {NullEngine,Scene,ArcRotateCamera,DirectionalLight,ShadowGenerator,GlowLayer,Vector3} from '@babylonjs/core';
const {createOcean}=await import('../lib/game/environment.ts');
const {IslandRenderer}=await import('../lib/game/renderer.ts');

test('last allowed building round-trips; next build leaves money, ids and state untouched',()=>{
 const s=createCampaignState();s.started=true;s.mission=9;s.tutorial={briefed:9,page:0};s.cash=1000000;
 s.challenge.world.cells=[];for(let x=50;x<150;x++)for(let z=30;z<100;z++)s.challenge.world.cells.push([x,z]);
 for(const [x,z] of s.challenge.world.cells.slice(0,5997))s.buildings.push({id:s.nextId++,kind:'bench',x,z,layer:'surface',rotation:0,earned:0,served:0,price:0,level:1,damage:0,upgrades:[]});
 assert.equal(s.buildings.length,5999);
 const sim=new Simulation(parseSave(JSON.stringify(s))),[x,z]=s.challenge.world.cells[6000];
 assert.ok(sim.build('bench',x,z,'surface').ok);
 assert.equal(parseSave(JSON.stringify(sim.state)).buildings.length,6000);
 const before=JSON.stringify(sim.state);
 assert.equal(sim.build('bench',x+1,z,'surface').ok,false);
 assert.equal(JSON.stringify(sim.state),before);
 assert.equal(buildingLimit('legacy'),1500);
});

test('unpaid owned newsrooms investigate again; funding restores candidate protection',()=>{
 const sim=park(),c=sim.state.challenge;c.recommendation=50;
 c.publishers.forEach(p=>{p.owned=true;p.funded=true;});c.investigations=[];
 assert.equal(openInvestigation(sim),null);
 sim.state.cash=0;sim.state.tick=DAY_TICKS;closeDaily(sim);
 assert.ok(c.publishers.every(p=>!p.funded));
 const inv=openInvestigation(sim);assert.ok(inv);assert.equal(c.publishers[inv.publisher].owned,true);
 sim.state.cash=100000;sim.state.tick=DAY_TICKS*2;closeDaily(sim);
 assert.ok(c.publishers.every(p=>p.funded));
 assert.ok(c.investigations.some(i=>i.id===inv.id),'existing investigations are not silently erased');
 assert.equal(openInvestigation(sim),null);
});

test('ocean lifecycle releases its texture in repeated live-scene replacements',()=>{
 const engine=new NullEngine();try{const scene=new Scene(engine);
 for(let i=0;i<12;i++){const ocean=createOcean(scene);assert.equal(scene.textures.length,1);ocean.dispose();assert.equal(scene.meshes.length,0);assert.equal(scene.materials.length,0);assert.equal(scene.textures.length,0);}
 scene.dispose();}finally{engine.dispose();}
});

test('graphics settings recover from corrupt data and retain preferences across reloads',()=>{
 const previous=globalThis.localStorage,items=new Map();
 globalThis.localStorage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v)};
 try{
  assert.deepEqual(loadGraphics(),DEFAULT_GRAPHICS);
  assert.ok(saveGraphics(GRAPHICS_PRESETS.low));assert.equal(graphicsPreset(loadGraphics()),'low');
  assert.deepEqual(normalizeGraphics({resolution:-100,shadows:'ultra',fpsLimit:Infinity,glow:'false'}),DEFAULT_GRAPHICS);
  for(const key of items.keys())items.set(key,'{broken');assert.deepEqual(loadGraphics(),DEFAULT_GRAPHICS);
  globalThis.localStorage.setItem=()=>{throw Error('quota');};assert.equal(saveGraphics(GRAPHICS_PRESETS.high),false);
 }finally{globalThis.localStorage=previous;}
});

test('graphics profiles actually change the Babylon renderer and do not accumulate FXAA effects',()=>{
 const engine=new NullEngine();try{
  const scene=new Scene(engine),camera=new ArcRotateCamera('test',0,1,40,Vector3.Zero(),scene);
  const sun=new DirectionalLight('sun',new Vector3(0,-1,0),scene),shadow=new ShadowGenerator(1024,sun);
  const r=Object.assign(Object.create(IslandRenderer.prototype),{engine,scene,camera,shadow,glow:new GlowLayer('qa',scene),layer:'underground'});
  for(let i=0;i<4;i++){
   r.setGraphics(GRAPHICS_PRESETS.low);assert.equal(scene.shadowsEnabled,false);assert.equal(r.glow.isEnabled,false);assert.equal(scene.postProcesses.filter(p=>p.name==='island-edge-antialias').length,0);
   r.setGraphics(GRAPHICS_PRESETS.high);assert.equal(scene.shadowsEnabled,true);assert.equal(shadow.mapSize,2048);assert.equal(r.glow.isEnabled,true);assert.equal(scene.postProcesses.filter(p=>p.name==='island-edge-antialias').length,1);
   r.setGraphics(GRAPHICS_PRESETS.high);assert.equal(scene.postProcesses.filter(p=>p.name==='island-edge-antialias').length,1);
  }
  r.layer='surface';r.setGraphics(GRAPHICS_PRESETS.medium);assert.equal(r.glow.isEnabled,false);assert.equal(shadow.mapSize,1024);
  scene.dispose();
 }finally{engine.dispose();}
});
