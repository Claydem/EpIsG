import test from 'node:test';
import assert from 'node:assert/strict';
import {Simulation, parseSave} from '../lib/game/simulation.ts';
import {createCampaignState, rebirth} from '../lib/game/campaign.ts';
import {DIFFICULTIES} from '../lib/game/difficulty.ts';
import {freshExperience, visitReviewScore, enjoyedActivity, serviceSatisfaction, admissionValue, resortOffer, reviewVisit} from '../lib/game/guest-experience.ts';
import {openInvestigation, stepInvestigations} from '../lib/game/investigations.ts';
import {forecastWeather} from '../lib/game/disasters.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {park, place, ticks} from './fixtures.mjs';

function recovery(difficulty='standard') {
 const s=createCampaignState(difficulty);s.started=true;s.mission=10;s.tutorial={briefed:10,page:0};
 return new Simulation(rebirth(new Simulation(s),'balance-fixture'));
}
function guest() {
 return {id:1234,name:'Test visitor',age:35,color:0,happiness:100,hunger:90,fun:90,comfort:90,experience:{...freshExperience(1),boredom:0,happinessSum:10000,samples:100}};
}
test('all difficulties fund three basic services with a small reserve, without a ghost quest reward',()=>{
 for(const difficulty of Object.keys(DIFFICULTIES)){
  const sim=recovery(difficulty), reserve=sim.state.cash-3650;
  assert.ok(reserve>=250 && reserve<=450);
  assert.equal(sim.claimMission(),false);
  assert.equal(sim.state.challenge.recovery.debt,DIFFICULTIES[difficulty].legacyDebt);
  const training=new Simulation(createCampaignState(difficulty));
  assert.equal(training.state.cash,1000000);assert.equal(training.settings.upkeep,.75);assert.equal(training.settings.needs,.75);assert.equal(training.settings.demand,1.2);
  assert.deepEqual(parseSave(JSON.stringify(sim.state)),sim.state);
 }
});
test('actual different activities raise review ceilings; repeated meals and duplicate attractions do not',()=>{
 const sim=recovery(), g=guest();
 for(let i=0;i<10;i++)enjoyedActivity(sim,g,'cafe');
 assert.ok(visitReviewScore(sim,g)<60);
 enjoyedActivity(sim,g,'ringToss');const one=visitReviewScore(sim,g);assert.ok(one>=70&&one<80);
 for(let i=0;i<5;i++)enjoyedActivity(sim,g,'ringToss');assert.equal(visitReviewScore(sim,g),one);
 enjoyedActivity(sim,g,'miniGolf');const two=visitReviewScore(sim,g);assert.ok(two>one&&two<100);
 enjoyedActivity(sim,g,'lookout');assert.equal(visitReviewScore(sim,g),100);
 g.experience.waitSeconds=180;g.experience.boredom=90;assert.ok(visitReviewScore(sim,g)<two);
 const restored=new Simulation(parseSave(JSON.stringify(sim.state)));assert.equal(visitReviewScore(restored,g),visitReviewScore(sim,g));
});
test('fulfilling a real need gives more happiness than repeatedly using a service at full comfort',()=>{
 const sim=recovery(),g=guest(),toilet={kind:'toilet'};
 const full=serviceSatisfaction(sim,g,toilet);g.comfort=35;
 assert.ok(serviceSatisfaction(sim,g,toilet)>full*3);
 g.fun=90;const activity={kind:'ringToss'},first=serviceSatisfaction(sim,g,activity);
 enjoyedActivity(sim,g,'ringToss');assert.ok(serviceSatisfaction(sim,g,activity)<first);
});
test('food-only positive mood cannot erase stigma or generate good word of mouth',()=>{
 const sim=recovery(),s=sim.state,startTrust=s.trust;
 for(let i=0;i<10;i++){const g=guest();g.id+=i;g.experience.profileId+=i;reviewVisit(sim,g);}
 assert.ok(s.trust<startTrust);assert.ok(s.challenge.recommendation<60);
 assert.ok(s.challenge.bookings.every(b=>b.friends===0));
});
test('admission value counts working distinct attractions, not empty shells or duplicates',()=>{
 const sim=park();sim.state.staff=10;
 const before=resortOffer(sim),demand=admissionValue(sim);
 place(sim,'ringToss',20,8);const diverse=resortOffer(sim);assert.ok(diverse.fairTicket>before.fairTicket);assert.ok(admissionValue(sim)>demand);
 place(sim,'ringToss',20,11);assert.deepEqual(resortOffer(sim),diverse);
 const rides=sim.state.buildings.filter(b=>b.kind==='ringToss');rides.forEach(b=>b.damage=80);sim.state.revision++;
 assert.deepEqual(resortOffer(sim),before);
 sim.state.ticket=40;assert.ok(admissionValue(sim)<demand);
});
test('one mild issue cannot create duplicate investigations; multiple serious issues still reach hard cap',()=>{
 const sim=recovery('challenging'),c=sim.state.challenge;c.recommendation=55;
 assert.ok(openInvestigation(sim));for(let i=0;i<8;i++)assert.equal(openInvestigation(sim),null);
 assert.equal(c.investigations.length,1);
 c.recommendation=10;assert.ok(openInvestigation(sim));assert.equal(openInvestigation(sim),null);
 c.taxDebt=2000;c.taxDue=1;sim.state.tick=DAY_TICKS*3;sim.state.heat=100;
 sim.state.incidents=[{id:sim.state.nextId++,day:1,title:'Огласка сомнительной сделки',evidence:1}];
 for(let i=0;i<8;i++)openInvestigation(sim);
 assert.equal(c.investigations.filter(i=>i.stage==='research').length,6);
});
test('fixing the cause closes even a late investigation; unresolved cases do publish',()=>{
 const sim=recovery(),c=sim.state.challenge;c.recommendation=40;
 const i=openInvestigation(sim);i.progress=99;sim.state.tick=DAY_TICKS;c.nextInvestigation=DAY_TICKS*10;
 c.recommendation=90;stepInvestigations(sim);assert.equal(i.stage,'closed');
 c.recommendation=40;const ongoing=openInvestigation(sim);ongoing.progress=100;stepInvestigations(sim);assert.equal(ongoing.stage,'published');
 const cash=sim.state.cash,restored=new Simulation(parseSave(JSON.stringify(sim.state)));stepInvestigations(restored);assert.equal(restored.state.cash,cash);
});
test('weather does not spawn new damage cases mid-disaster, but does not pardon existing issues',()=>{
 const sim=recovery(),c=sim.state.challenge;c.recommendation=90;sim.state.buildings[0].damage=60;
 const i=openInvestigation(sim);assert.equal(i.topic,'damage');
 forecastWeather(sim,'storm');c.weather.stage='active';
 assert.equal(openInvestigation(sim),null);sim.state.tick=DAY_TICKS;c.nextInvestigation=DAY_TICKS*10;
 stepInvestigations(sim);assert.equal(i.stage,'research');
 c.weather.stage='recovery';i.stage='closed';i.closedUntil=0;
 assert.equal(openInvestigation(sim).topic,'damage');
});
test('saved recovery continues deterministically through reviews, weather and investigations',()=>{
 const sim=park();sim.state.difficulty='challenging';ticks(sim,900);
 const restored=new Simulation(parseSave(JSON.stringify(sim.state)));ticks(sim,DAY_TICKS*2);ticks(restored,DAY_TICKS*2);
 assert.deepEqual(restored.state,sim.state);
});

test('emergency recovery funding is a one-time debt, not free opening capital',()=>{
 const sim=recovery(),before=JSON.stringify(sim.state);
 assert.equal(sim.rescue(),false);assert.equal(JSON.stringify(sim.state),before);
 sim.state.cash=-300;sim.state.bankruptDays=2;const debt=sim.state.challenge.recovery.debt;
 assert.equal(sim.rescue(),true);assert.equal(sim.state.cash,5700);assert.equal(sim.state.challenge.recovery.debt,debt+6000);
 assert.equal(sim.state.bankruptDays,0);assert.equal(sim.state.dayIncome,0);
 const restored=new Simulation(parseSave(JSON.stringify(sim.state)));restored.state.cash=-100;
 assert.equal(restored.rescue(),false);assert.equal(restored.state.cash,-100);assert.equal(restored.state.challenge.recovery.debt,debt+6000);
});
