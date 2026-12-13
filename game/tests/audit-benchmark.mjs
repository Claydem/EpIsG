// Reproducible audit probes. Synthetic fixtures are labelled; no browser saves are touched.
import fs from 'node:fs';
import { performance } from 'node:perf_hooks';
import { NullEngine, Scene, StandardMaterial, Color3, MeshBuilder } from '@babylonjs/core';
import { park, ticks } from './fixtures.mjs';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { freshWorld, landCells } from '../lib/game/world.ts';
import { createIslandGround } from '../lib/game/terrain-geometry.ts';
import { createOcean } from '../lib/game/environment.ts';
import { OrderModels } from '../lib/game/order-models.ts';
import { CATALOG } from '../lib/game/content.ts';
import { DAY_TICKS } from '../lib/game/challenge-types.ts';

const output = { environment: { node: process.version, platform: process.platform, time: new Date().toISOString() }, scope: 'CPU/NullEngine probes; not browser FPS or GPU timings', simulation: [], terrain: [], order: [], longevity: [] };
const timed = (fn) => { const t = performance.now(); const value = fn(); return { ms: performance.now()-t, value }; };
const stats = (a) => { const b = [...a].sort((x,y)=>x-y);return {samples:b.length,p50Ms:b[Math.floor(b.length*.5)],p95Ms:b[Math.floor(b.length*.95)],maxMs:b.at(-1)}; };
const building=(s,kind,x,z,layer='surface')=>({id:s.nextId++,kind,x,z,layer,rotation:0,earned:0,served:0,price:CATALOG[kind].price??0,level:1,damage:0,upgrades:[]});

for (const count of [30,150,600]) {
  const sim=park();sim.spawn();ticks(sim,145);const s=sim.state;
  const first=s.guests[0];if(!first)throw Error('Missing baseline guest');
  while(s.guests.length<200)s.guests.push({...structuredClone(first),id:s.nextId++});
  if(count>30){
    const cells=[];for(let x=28;x<110;x++)for(let z=5;z<88;z++)cells.push([x,z]);
    s.challenge.world={kind:'tiles',base:'legacy',cells};s.staff=80;
    while(s.buildings.length<count){const i=s.buildings.length-30;const kind=i%10===0?'generator':'lemonade';s.buildings.push(building(s,kind,32+(i%20)*3,8+Math.floor(i/20)*3));}
    s.revision++;
  }
  s.challenge.nextWeather=1e12;s.challenge.nextInvestigation=1e12;
  const samples=[];
  for(let i=0;i<400;i++)samples.push(timed(()=>sim.step()).ms);
  const raw=JSON.stringify(s);
  const row={fixture:'synthetic 200 guests; added venues on a contiguous test land patch',buildings:s.buildings.length,guests:s.guests.length,landCells:landCells(sim.worldProfile).length,...stats(samples),saveBytes:Buffer.byteLength(raw),stringifyMs:timed(()=>JSON.stringify(s)).ms};
  output.simulation.push(row);console.log('SIM',JSON.stringify(row));
}

const engine=new NullEngine();
for(const side of [0,32,64,128]){
  const p=freshWorld();for(let x=45;x<45+side;x++)for(let z=26;z<26+side;z++)p.cells.push([x,z]);
  const scene=new Scene(engine),material=new StandardMaterial('terrain',scene);
  const result=timed(()=>createIslandGround(scene,p,material));
  const row={purchasedCells:p.cells.length,totalLandCells:landCells(p).length,terrainBuildMs:result.ms,vertices:result.value.getTotalVertices(),triangles:result.value.getTotalIndices()/3};
  output.terrain.push(row);console.log('TERRAIN',JSON.stringify(row));scene.dispose();
}
{
  const scene=new Scene(engine),counts=[];
  for(let i=0;i<8;i++){const ocean=createOcean(scene,freshWorld());ocean.material.dispose();ocean.mesh.dispose();counts.push({cycle:i+1,meshes:scene.meshes.length,materials:scene.materials.length,textures:scene.textures.length});}
  output.oceanLifecycle=counts;console.log('OCEAN',JSON.stringify(counts));scene.dispose();
}
function workshop(scene){
  const materials=new Map();const w={scene,mat(c,a=1){const k=c+a;if(!materials.has(k)){const m=new StandardMaterial(k,scene);m.diffuseColor=Color3.FromHexString(c);m.alpha=a;materials.set(k,m);}return materials.get(k);}};
  const finish=(m,x,y,z,c,p)=>{m.position.set(x,y,z);m.parent=p;m.material=w.mat(c);return m;};
  w.box=(n,width,height,depth,x,y,z,c,p)=>finish(MeshBuilder.CreateBox(n,{width,height,depth},scene),x,y,z,c,p);
  w.cylinder=(n,diameter,height,x,y,z,c,p,top=diameter,sides=12)=>finish(MeshBuilder.CreateCylinder(n,{diameterBottom:diameter,diameterTop:top,height,tessellation:sides},scene),x,y,z,c,p);
  w.sphere=(n,diameter,x,y,z,c,p)=>finish(MeshBuilder.CreateSphere(n,{diameter,segments:12},scene),x,y,z,c,p);return w;
}
for(const count of [9,90,450]){
  const sim=park(),s=sim.state;s.buildings=[];s.vip=[];s.order.followers=[];
  for(let i=0;i<count/9;i++){const b=building(s,'statue',i*4,15,'underground');s.buildings.push(b);for(let j=0;j<9;j++)s.order.followers.push({id:s.nextId++,statueId:b.id});}
  const scene=new Scene(engine),order=new OrderModels(workshop(scene),{addShadowCaster(){},removeShadowCaster(){}},'legacy');
  const creation=timed(()=>order.sync(s,false));const samples=[];for(let i=0;i<20;i++)samples.push(timed(()=>order.sync(s,false)).ms);
  const row={followers:count,layer:'surface: underground actors hidden',createMs:creation.ms,meshes:scene.meshes.length,vertices:scene.meshes.reduce((n,m)=>n+m.getTotalVertices(),0),...stats(samples)};
  output.order.push(row);console.log('ORDER',JSON.stringify(row));order.dispose();scene.dispose();
}
engine.dispose();

const long=park();long.state.cash=1_000_000;
for(let day=0;day<60;day++){
  const t=performance.now();ticks(long,DAY_TICKS);
  if([0,9,29,59].includes(day)){
    const s=long.state,raw=JSON.stringify(s);let loadError=null;
    const parse=timed(()=>{try{return new Simulation(parseSave(raw));}catch(e){loadError=e.message;}});
    const row={day:day+1,simulationMs:performance.now()-t,cash:s.cash,guests:s.guests.length,saveBytes:Buffer.byteLength(raw),parseMs:parse.ms,loadError,profiles:s.challenge.profiles.length,bookings:s.challenge.bookings.length,reviews:s.challenge.reviews.length,reports:s.challenge.reports.length,articles:s.challenge.articles.length,investigations:s.challenge.investigations.length,incidents:s.incidents.length};
    output.longevity.push(row);console.log('LONG',JSON.stringify(row));
  }
}
fs.mkdirSync('outputs',{recursive:true});fs.writeFileSync('outputs/audit-20260929-metrics.json',JSON.stringify(output,null,2));
console.log('Saved outputs/audit-20260929-metrics.json');
