import test from 'node:test';
import assert from 'node:assert/strict';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {reclamationPlan} from '../lib/game/expansion.ts';
import {world,isLand,shoreDistance,elevation,MAX_COORD,MAX_RECLAIMED_CELLS} from '../lib/game/world.ts';
import {terrainTint} from '../lib/game/terrain-palette.ts';
import {natureSpots} from '../lib/game/vegetation.ts';
import {ChartPan} from '../lib/game/chart-pan.ts';
import {brief} from './fixtures.mjs';

function fresh(){const sim=new Simulation(createCampaignState());sim.state.mission=9;sim.state.tutorial.briefed=8;brief(sim);return sim;}
function edge(sim,size){for(let x=32;x<90;x++)for(let z=26;z<46;z++){const plan=reclamationPlan(sim,x,z,size);if(!plan.issue&&plan.cells.length===size*size)return [x,z];}throw Error('No full coastal plot');}

test('default plot buys four cells atomically, preserves world scale and round-trips through saves',()=>{
  const sim=fresh(),[x,z]=edge(sim,2),cash=sim.state.cash,revision=sim.state.revision,old=sim.worldProfile;
  const quote=reclamationPlan(sim,x,z);assert.equal(quote.cells.length,4);assert.equal(quote.cost,500);
  assert.equal(sim.reclaimArea(x,z),true);assert.equal(sim.state.cash,cash-500);assert.equal(sim.worldProfile.cells.length,4);
  assert.equal(sim.state.revision,revision+1);assert.equal(old.cells.length,0);assert.equal(sim.worldProfile.startArea,2);
  assert.deepEqual(parseSave(JSON.stringify(sim.state)),sim.state);
  const overlap=reclamationPlan(sim,x+1,z,2);assert.equal(overlap.cells.length,2);assert.equal(overlap.cost,250);
  assert.equal(sim.reclaimArea(x+1,z,2),true);assert.equal(sim.worldProfile.cells.length,6);
});

test('large plots quote each price tier exactly and fail without partial charges or partial land',()=>{
  const sim=fresh(),[x,z]=edge(sim,8);assert.equal(sim.reclaimArea(x,z,8),true);
  assert.equal(sim.worldProfile.cells.length,64);
  const quote=reclamationPlan(sim,x+8,z,2);assert.equal(quote.cost,520);
  sim.state.cash=quote.cost-1;const before=JSON.stringify(sim.state);
  assert.equal(typeof sim.reclaimArea(x+8,z,2),'string');assert.equal(JSON.stringify(sim.state),before);
  sim.state.cash=1e6;
  // Cross the 64-cell price boundary inside one transaction.
  sim.state.challenge.world={...sim.worldProfile,cells:sim.worldProfile.cells.slice(0,62)};
  const boundary=reclamationPlan(sim,x+8,z,2);assert.equal(boundary.cost,510);
  const cash=sim.state.cash;assert.equal(sim.reclaimArea(x+8,z,2),true);assert.equal(sim.state.cash,cash-510);
});

test('disconnected, channel, oversized and malformed plots are rejected with the island intact',()=>{
  const sim=fresh(),before=JSON.stringify(sim.state);
  for(const [x,z,size]of [[90,90,4],[30,0,8],[MAX_COORD-1,32,2],[40,30,0],[40,30,9],[NaN,32,2]]){
    assert.equal(typeof sim.reclaimArea(x,z,size),'string');assert.equal(JSON.stringify(sim.state),before);
  }
  const [x,z]=edge(sim,2);sim.state.challenge.world={...sim.worldProfile,cells:Array.from({length:MAX_RECLAIMED_CELLS-2},(_,i)=>[1000+i,1000])};
  const full=JSON.stringify(sim.state);assert.equal(typeof sim.reclaimArea(x,z,2),'string');assert.equal(JSON.stringify(sim.state),full);
});

test('an old beach becomes green as soon as it has land on all four sides; only the outer row stays sandy',()=>{
  const sim=fresh(),[x,z]=edge(sim,4);assert.equal(sim.reclaimArea(x,z,4),true);
  const p=sim.worldProfile,inner=[x+2,z+1],coast=[x+3,z+1];
  const tint=(cell,profile)=>{const wx=world(cell[0],profile),wz=world(cell[1],profile);return terrainTint(wx,wz,elevation(wx,wz,profile),shoreDistance(wx,wz,profile));};
  const beach=tint(coast,p),green=tint(inner,p);assert.ok(beach[0]>beach[1]);assert.ok(green[1]>green[0]);
  assert.ok([[inner[0]-1,inner[1]],[inner[0]+1,inner[1]],[inner[0],inner[1]-1],[inner[0],inner[1]+1]].every(([a,b])=>isLand(world(a,p),world(b,p),0,p)));
  assert.equal(sim.reclaimArea(x+4,z,4),true);const now=tint(coast,sim.worldProfile);assert.ok(now[1]>now[0]);
});

test('reclaimed interiors grow plants without moving existing inland trees',()=>{
  const sim=fresh(),before=natureSpots(sim.worldProfile,'tree'),[x,z]=edge(sim,8);
  assert.equal(sim.reclaimArea(x,z,8),true);const after=natureSpots(sim.worldProfile,'tree');
  for(const spot of before)assert.ok(after.some(s=>s.x===spot.x&&s.z===spot.z&&s.seed===spot.seed));
  assert.ok(after.some(s=>s.x>=world(x,sim.worldProfile)&&s.z>=world(z,sim.worldProfile)&&s.x<world(x+8,sim.worldProfile)&&s.z<world(z+8,sim.worldProfile)));
});

test('mouse chart panning changes both coordinates and suppresses clicks after out-and-back or cancelled drags',()=>{
  const pan=new ChartPan();pan.begin(1,100,100,[32,32],310);
  assert.equal(pan.move(1,102,103),null);assert.equal(pan.moved,false);pan.end();
  pan.begin(1,100,100,[32,32],310);assert.deepEqual(pan.move(1,40,140),[38,28]);
  assert.deepEqual(pan.move(1,100,100),[32,32]);pan.end();assert.equal(pan.moved,true);
  pan.begin(2,100,100,[32,32],310);pan.cancel();assert.equal(pan.active,false);assert.equal(pan.moved,true);
});
