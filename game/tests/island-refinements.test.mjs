import test from 'node:test';
import assert from 'node:assert/strict';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,campaignObjectives,campaignDone} from '../lib/game/campaign.ts';
import {suggestedCell,nextGuide} from '../lib/game/progression.ts';
import {world,isLand,islandRadius,elevation,validWorld} from '../lib/game/world.ts';
import {daylightAt} from '../lib/game/daylight.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {brief,place,park,solve} from './fixtures.mjs';

test('compact coast starts fully owned and reclamation converts sea into buildable saved terrain',()=>{
  const sim=new Simulation(createCampaignState()); brief(sim);
  let compact=0,expanded=0;
  for(let x=1;x<63;x++) for(let z=1;z<63;z++) {
    if(isLand(world(x,sim.worldProfile),world(z,sim.worldProfile),1,sim.worldProfile)) {compact++;assert.ok(sim.owned(x,z));}
    if(isLand(world(x,'expanded'),world(z,'expanded'),1,'expanded')) expanded++;
  }
  assert.ok(compact > expanded*.45 && compact < expanded*.6);
  const coast=islandRadius(0,sim.worldProfile), cell=[Math.ceil((coast+8)/2+32),32];
  assert.match(sim.validate('path',...cell,'surface'),/море/);
  sim.state.mission=9;sim.state.tutorial.briefed=9;
  const cash=sim.state.cash;assert.ok(sim.expand(0));assert.ok(sim.state.cash<cash);
  assert.equal(sim.validate('path',...cell,'surface'),null);
  place(sim,'path',...cell);
  assert.equal(sim.expand(0),false);
  const restored=new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.deepEqual(restored.worldProfile,sim.worldProfile);
  assert.ok(restored.owned(...cell));
  assert.equal(validWorld('reclaimed:4096'),false);
  const corrupt=structuredClone(sim.state);corrupt.challenge.world='reclaimed:2';
  assert.throws(()=>parseSave(JSON.stringify(corrupt)));
});

test('reclamation preserves existing ground height and the northern boat channel',()=>{
  const a='reclaimed:0',b='reclaimed:4095';
  assert.equal(islandRadius(-Math.PI/2,a),islandRadius(-Math.PI/2,b));
  assert.equal(elevation(8,8,a),elevation(8,8,b));
  assert.ok(islandRadius(0,b)>islandRadius(0,a)+20);
});

test('hidden entrance avoids tourist facilities and opens the underground hall without a surface road',()=>{
  const sim=new Simulation(createCampaignState());sim.state.started=true;sim.state.mission=5;sim.state.tutorial.briefed=5;
  place(sim,'pier',...suggestedCell(sim,'pier'));
  place(sim,'cafe',...suggestedCell(sim,'cafe'));
  const cafe=sim.state.buildings.find(b=>b.kind==='cafe');
  assert.match(sim.validate('entrance',cafe.x+3,cafe.z,'surface'),/людно/);
  const cell=suggestedCell(sim,'entrance');assert.ok(sim.entranceExposure(...cell)>=5);
  const id=place(sim,'entrance',...cell),b=sim.state.buildings.find(b=>b.id===id);
  assert.ok(!sim.ports(b).some(([x,z])=>sim.network('surface').has(`${x},${z}`)));
  assert.ok(sim.operational('entrance'));

  place(sim,'hall',...suggestedCell(sim,'hall'),'underground');
  assert.ok(sim.operational('hall'));
});

test('ceremony arrangements vary and have a full solution inside every difficulty budget',()=>{
  const layouts=new Set();
  for(const difficulty of ['relaxed','standard','challenging']) for(let seed=1;seed<=24;seed++) {
    const sim=park();sim.state.difficulty=difficulty;sim.state.seed=seed*9187;
    assert.equal(sim.startMini('ceremony'),null);
    const mini=sim.state.mini;
    const turns=mini.puzzle.turns.map(v=>(4-v)%4);
    assert.ok(turns.includes(2));
    assert.ok(turns.filter(n=>n>0).length>=8);
    assert.ok(turns.reduce((a,b)=>a+b,0)<=mini.moves);
    layouts.add(turns.join(','));
    const restored=new Simulation(parseSave(JSON.stringify(sim.state)));
    assert.deepEqual(restored.state.mini,mini);
    assert.ok(solve(restored));
  }
  assert.ok(layouts.size>12);
});

test('mission checklist and completion share conditions, and completed weather guidance returns to reward',()=>{
  const sim=new Simulation(createCampaignState());brief(sim);
  place(sim,'pier',...suggestedCell(sim,'pier'));
  assert.deepEqual(campaignObjectives(sim).map(o=>o.done),[true]);
  assert.ok(campaignDone(sim));assert.equal(nextGuide(sim).target,'mission');
  sim.state.mission=8;sim.state.tutorial.briefed=8;sim.state.challenge.campaign.pactTried=true;
  assert.equal(nextGuide(sim).target,'mission');
  assert.match(nextGuide(sim).text,/награду/);
});

test('sun follows saved simulation ticks through night, dawn and a repeated cycle',()=>{
  assert.equal(daylightAt(0).clock,'08:00');
  assert.ok(daylightAt(DAY_TICKS*4/24).daylight>.99);
  assert.ok(daylightAt(DAY_TICKS*16/24).daylight<.01);
  for(const tick of [0,100,600,1200]) {
    assert.ok(Math.abs(daylightAt(tick).daylight-daylightAt(tick+DAY_TICKS).daylight)<1e-9);
  }
});
