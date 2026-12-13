import test from 'node:test';
import assert from 'node:assert/strict';
import { Simulation,createState,parseSave } from '../lib/game/simulation.ts';
import { createCampaignState,readNightPractice,prepareCampaignResume,rebirth } from '../lib/game/campaign.ts';
import { nextGuide,suggestedCell } from '../lib/game/progression.ts';
import { reclamationPrice,roomPortal } from '../lib/game/expansion.ts';
import { isLand,world,validWorld } from '../lib/game/world.ts';
import { floodMap } from '../lib/game/flood-grid.ts';
import { brief,place } from './fixtures.mjs';

test('Continue upgrades the old 25k tutorial once without removing progress or topping up spent funds again',()=>{
  const s=createState();s.started=true;s.mission=2;s.tutorial={briefed:2,page:0};s.cash-=1700;
  const buildings=JSON.stringify(s.buildings);
  prepareCampaignResume(s);assert.equal(s.cash,998300);assert.equal(s.challenge.campaign.phase,'prologue');
  assert.equal(JSON.stringify(s.buildings),buildings);assert.equal(s.mission,2);assert.equal(s.tutorial.briefed,1);
  const once=JSON.stringify(s);prepareCampaignResume(s);assert.equal(JSON.stringify(s),once);
  s.cash=100;prepareCampaignResume(s);assert.equal(s.cash,100);
  new Simulation(s);const loaded=parseSave(JSON.stringify(s));assert.deepEqual(loaded,s);
  const done=createState();done.ghost=true;done.mission=8;const cash=done.cash;prepareCampaignResume(done);assert.equal(done.cash,cash);assert.equal(done.challenge.campaign.phase,'legacy');
});

test('water cells attach by edges, extend past both old map borders, charge once and survive saves and floods',()=>{
  const sim=new Simulation(createCampaignState());sim.state.mission=9;sim.state.tutorial.briefed=8;brief(sim);
  const original=JSON.stringify(sim.state);assert.equal(typeof sim.reclaim(90,90),'string');assert.equal(JSON.stringify(sim.state),original);
  for(const direction of [-1,1]) {
    let x=32;
    while(isLand(world(x,sim.worldProfile),world(32,sim.worldProfile),0,sim.worldProfile))x+=direction;
    while(direction===1?x<=72:x>=-8) {
      const cost=reclamationPrice(sim),cash=sim.state.cash;
      assert.equal(sim.reclaim(x,32),true,`${x},32`);assert.equal(sim.state.cash,cash-cost);
      assert.equal(typeof sim.reclaim(x,32),'string');assert.equal(sim.state.cash,cash-cost);
      assert.equal(sim.validate('path',x,32,'surface'),null);place(sim,'path',x,32);x+=direction;
    }
  }
  const restored=new Simulation(parseSave(JSON.stringify(sim.state)));assert.deepEqual(restored.state,sim.state);
  assert.ok(floodMap(restored,2).some(c=>c.x===72));
  assert.ok(floodMap(restored,2).some(c=>c.x===-8));
  assert.equal(validWorld({kind:'tiles',base:'reclaimed:0',cells:[[50,32],[50,32]]}),false);
  assert.equal(validWorld({kind:'tiles',base:'reclaimed:0',cells:[[Infinity,32]]}),false);
});

test('rooms have independent footprints, lift connections and saved selection without losing offscreen production',()=>{
  const sim=new Simulation(createCampaignState());sim.state.started=true;sim.state.mission=5;sim.state.tutorial={briefed:5,page:0};
  place(sim,'entrance',...suggestedCell(sim,'entrance'));
  assert.ok(sim.buyRoom());const room=sim.state.challenge.dungeon.rooms[0],[x,z]=roomPortal(room);
  assert.match(sim.validate('hall',room.x+15,room.z,'underground'),/помещается/);

  const h=place(sim,'hall',x-1,z-4,'underground');assert.ok(sim.operational('hall'));
  assert.ok(sim.buyRoom());assert.equal(sim.state.challenge.dungeon.active,2);
  assert.equal(sim.status(sim.state.buildings.find(b=>b.id===h)),'Работает');
  assert.equal(sim.switchRoom(99),false);assert.ok(sim.switchRoom(1));
  const loaded=parseSave(JSON.stringify(sim.state));assert.deepEqual(loaded.challenge.dungeon,sim.state.challenge.dungeon);
  const bad=structuredClone(sim.state);bad.challenge.dungeon.rooms[0].x=1;assert.throws(()=>parseSave(JSON.stringify(bad)));
});

test('underground guidance goes directly from the entrance to the hall, statue and two practice tours',()=>{
  const sim=new Simulation(createCampaignState());sim.state.started=true;sim.state.mission=5;sim.state.tutorial={briefed:5,page:0};
  assert.equal(nextGuide(sim).kind,'entrance');place(sim,'entrance',...suggestedCell(sim,'entrance'));
  assert.equal(sim.build('corridor',12,18,'underground').ok,false);
  assert.equal(nextGuide(sim).kind,'hall');place(sim,'hall',...suggestedCell(sim,'hall'),'underground');
  assert.equal(nextGuide(sim).kind,'statue');place(sim,'statue',...suggestedCell(sim,'statue'),'underground');
  assert.equal(nextGuide(sim).target,'night-practices');
  assert.equal(sim.claimMission(),false);
  const cash=sim.state.cash, lastOperation=sim.state.lastOperationDay;
  assert.equal(readNightPractice(sim,'mirror'),false);
  assert.ok(readNightPractice(sim,'portal'));
  const resumed=new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.equal(readNightPractice(resumed,'portal'),false);
  assert.ok(readNightPractice(resumed,'mirror'));
  assert.equal(resumed.missionDone(),true);assert.equal(nextGuide(resumed).target,'mission');
  assert.equal(resumed.state.cash,cash);assert.equal(resumed.state.lastOperationDay,lastOperation);
});

test('collapse clears purchased cells and rooms but leaves the original starting island and real difficulty',()=>{
  const s=createCampaignState('challenging'),sim=new Simulation(s);s.started=true;s.mission=9;s.tutorial={briefed:9,page:0};
  let x=45;while(sim.reclaimIssue(x,32))x++;assert.equal(sim.reclaim(x,32),true);
  place(sim,'entrance',...suggestedCell(sim,'entrance'));assert.ok(sim.buyRoom());s.mission=10;s.tutorial.briefed=10;
  const before=JSON.stringify(s),next=rebirth(sim,'archive-fixture');
  assert.equal(JSON.stringify(s),before);assert.equal(next.cash,3900);assert.equal(next.challenge.world.cells.length,0);assert.equal(next.challenge.dungeon.rooms.length,0);
  assert.deepEqual(next.buildings,createCampaignState('challenging').buildings);assert.ok(next.trust<20);assert.ok(next.challenge.recovery.debt>next.cash);
});

test('loading an old floor plan returns corridor costs once and resumes contractors at the next real action',()=>{
  const sim=new Simulation(createCampaignState()), s=sim.state;
  s.started=true; s.mission=9; s.tutorial={briefed:9,page:0};
  place(sim,'entrance',...suggestedCell(sim,'entrance'));
  const hall=place(sim,'hall',...suggestedCell(sim,'hall'),'underground');
  const [x,z]=suggestedCell(sim,'statue');
  const tile={id:s.nextId++,kind:'corridor',x,z,layer:'underground',rotation:0,level:1,earned:0,served:0,price:0};
  s.buildings.push(tile,{...tile,id:s.nextId++,x:x+1,purchaseCost:40});
  const oldAction={type:'building',kind:'corridor',x,z,layer:'underground',rotation:0};
  s.challenge.campaign.project={id:0,actions:[oldAction,{type:'staff',count:2},oldAction,{type:'staff',count:1}],cursor:2,nextTick:s.tick,paused:true,estimate:200,spent:65,issue:'site'};
  const migrated=parseSave(JSON.stringify(s));
  assert.equal(migrated.cash,s.cash+65+40);
  assert.equal(migrated.buildings.some(b=>b.kind==='corridor'),false);
  assert.deepEqual(migrated.challenge.campaign.project,{...s.challenge.campaign.project,
    actions:[{type:'staff',count:2},{type:'staff',count:1}],cursor:1,estimate:135,paused:false,issue:null});
  const saved=parseSave(JSON.stringify(migrated));
  assert.deepEqual(saved,migrated);
  const resumed=new Simulation(saved);
  assert.equal(resumed.status(saved.buildings.find(b=>b.id===hall)),'Работает');
  assert.equal(resumed.validate('statue',x,z,'underground'),null);
  s.challenge.campaign.districts=[0,1];
  Object.assign(s.challenge.campaign.project,{id:2,actions:[oldAction],cursor:0});
  const finished=parseSave(JSON.stringify(s));
  assert.deepEqual(finished.challenge.campaign.districts,[0,1,2]);
  assert.equal(finished.mission,10);
  assert.equal(finished.challenge.campaign.project,undefined);
  assert.deepEqual(parseSave(JSON.stringify(finished)),finished);
});
