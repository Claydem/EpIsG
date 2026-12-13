import test from 'node:test';
import assert from 'node:assert/strict';
import {NullEngine,Scene,StandardMaterial,Ray,Vector3} from '@babylonjs/core';
import {createIslandGround} from '../lib/game/terrain-geometry.ts';
import {freshWorld,landCells,isLand,world,shoreDistance,elevation,originalWorld,validWorld} from '../lib/game/world.ts';
import {createCampaignState,rebirth} from '../lib/game/campaign.ts';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {freshExperience,reviewDemand} from '../lib/game/guest-experience.ts';
import {serviceCapacity} from '../lib/game/upgrades.ts';
import {place,park,ticks} from './fixtures.mjs';

test('new starting area doubles, old geography stays stable, and collapse retains the correct original size',()=>{
 const old={kind:'tiles',base:'reclaimed:0',cells:[]},next=freshWorld();
 const ratio=landCells(next).length/landCells(old).length;assert.ok(ratio>1.94&&ratio<2.06,ratio);
 const s=createCampaignState();s.started=true;s.mission=10;s.tutorial={briefed:10,page:0};
 assert.equal(parseSave(JSON.stringify(s)).challenge.world.startArea,2);
 assert.deepEqual(rebirth(new Simulation(s),'qa').challenge.world,next);
 s.challenge.world=old;assert.deepEqual(rebirth(new Simulation(s),'qa').challenge.world,old);
 assert.equal(validWorld({...next,startArea:99}),false);
});

test('reclaimed land has an upward visible surface, grass interiors and only an exposed shoreline',()=>{
 const p={kind:'tiles',base:'reclaimed:0',cells:[]};
 for(let x=44;x<=53;x++)for(let z=28;z<=36;z++)if(!isLand(world(x,p),world(z,p),0,p))p.cells.push([x,z]);
 // Build the profile immutably, as purchases do; do not use a cached mutable cell set.
 const island={...p,cells:p.cells.slice()};
 assert.ok(shoreDistance(world(48,island),world(32,island),island)>5);
 assert.ok(shoreDistance(world(53,island)+1,world(32,island),island)<.05);
 assert.ok(shoreDistance(world(44,island),world(32,island),island)>5);
 const engine=new NullEngine();try{
  const scene=new Scene(engine),mesh=createIslandGround(scene,island,new StandardMaterial('ground',scene));mesh.computeWorldMatrix(true);
  const positions=mesh.getVerticesData('position'),normals=mesh.getVerticesData('normal');assert.ok(positions.every(Number.isFinite));
  assert.ok(normals.filter((_,i)=>i%3===1).every(y=>y>=0));
  for(const [x,z]of [[48,32],[49,32],[44,32]]){
    const wx=world(x,island),wz=world(z,island),hit=scene.pickWithRay(new Ray(new Vector3(wx,15,wz),new Vector3(0,-1,0)),m=>m===mesh,false);
    assert.ok(hit.hit,`Missing top at ${x},${z}`);assert.ok(Math.abs(hit.pickedPoint.y-elevation(wx,wz,island))<.1);
  }
 }finally{engine.dispose();}
 assert.equal(originalWorld(island).cells.length,0);
});

function queuedPark(second=false){
 const sim=park();sim.state.transport.boats=[];sim.state.guests=[];sim.state.tick=1;
 const b=sim.state.buildings.find(b=>b.kind==='cafe'),port=sim.nearestPort(b,[b.x,b.z]);
 const make=(status,wait=0)=>{const id=sim.state.nextId++;return {id,name:'Queue visitor',age:35,budget:150,x:port[0],z:port[1],color:0,hunger:35,fun:80,comfort:80,happiness:85,ageSeconds:10,status,target:b.id,route:[],timer:status==='service'?100:0,visits:0,queueSeconds:wait,queueJoined:0,experience:freshExperience(sim.state.challenge.nextProfileId++)};};
 for(let i=0;i<serviceCapacity(b);i++)sim.state.guests.push(make('service'));
 const g=make('queue');g.queueSeconds=sim.queuePatience(g)-.05;sim.state.guests.push(g);
 if(second){sim.state.staff=12;place(sim,'cafe',20,8);}
 return {sim,b,g};
}
test('queue timeout leaves without a charge, records dissatisfaction and reduces future demand',()=>{
 const {sim,b,g}=queuedPark(),cash=g.budget,earned=b.earned,demand=reviewDemand(sim);
 assert.equal(sim.occupancy(b).queue,1);sim.step();assert.equal(g.status,'leaving');assert.equal(g.budget,cash);assert.equal(b.earned,earned);
 ticks(sim,200);assert.ok(!sim.state.guests.includes(g));const review=sim.state.challenge.reviews.find(r=>r.id===g.id);assert.equal(review.reason,'Слишком долго в очереди');assert.ok(review.score<60);assert.ok(reviewDemand(sim)<demand);
});
test('an impatient guest uses an available second café and queue state survives reload',()=>{
 const {sim,b,g}=queuedPark(true),copy=new Simulation(parseSave(JSON.stringify(sim.state)));sim.step();copy.step();assert.deepEqual(copy.state,sim.state);
 assert.equal(g.status,'walking');assert.notEqual(g.target,b.id);assert.equal(sim.occupancy(b).queue,0);assert.equal(sim.occupancy(sim.state.buildings.find(b=>b.id===g.target)).arriving,1);
});
test('capacity upgrades are reflected live and the oldest queue member gets the next place',()=>{
 const {sim,b,g}=queuedPark();g.queueSeconds=0;sim.state.essence=100;
 const newcomer={...structuredClone(g),id:sim.state.nextId++,queueJoined:1};sim.state.guests.unshift(newcomer);
 const capacity=serviceCapacity(b);assert.equal(sim.upgrade(b.id,'capacity'),true);sim.step();assert.equal(g.status,'service');assert.equal(newcomer.status,'queue');assert.equal(sim.occupancy(b).inside,capacity+1);sim.step();assert.equal(sim.occupancy(b).inside,serviceCapacity(b));
 const bad=structuredClone(sim.state);bad.guests[0].queueSeconds=-1;assert.throws(()=>parseSave(JSON.stringify(bad)));
});
