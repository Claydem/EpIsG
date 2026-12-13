// Post-collapse probe without quest rewards. Scripted decisions are not a human fun rating.
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,rebirth} from '../lib/game/campaign.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {CATALOG} from '../lib/game/content.ts';
import {brief} from './fixtures.mjs';
const rows=[];
for(const difficulty of ['relaxed','standard','challenging'])for(const policy of ['careful','overhire'])for(let seed=1;seed<=3;seed++){
 const initial=createCampaignState(difficulty);initial.seed=seed*8917;initial.started=true;initial.mission=10;initial.tutorial={briefed:10,page:0};
 const sim=new Simulation(rebirth(new Simulation(initial),'post-playtest-probe'));brief(sim);
 const build=kind=>{const at=suggestedCell(sim,kind);return at&&sim.build(kind,...at,'surface').ok;};
 for(const kind of ['pier','cafe','toilet'])assert.ok(build(kind));
 if(policy==='overhire')while(sim.hire()){}
 let minCash=sim.state.cash,firstAttraction=null;
 for(let tick=0;tick<30000&&sim.state.bankruptDays<3;tick++){
  if(policy==='careful'&&tick%3000===0){
   for(const b of sim.state.buildings)if((b.damage??0)>=35&&sim.state.cash>1000)sim.repair(b.id);
   const target=['lookout','ringToss','miniGolf','water','generator','weatherStation','pump'].find(kind=>!sim.state.buildings.some(b=>b.kind===kind));
   if(target){
    const needsHire=!!CATALOG[target].need&&sim.state.buildings.filter(b=>CATALOG[b.kind].need).length>=sim.state.staff;
    if(sim.state.cash>=CATALOG[target].cost+100+(needsHire?250:0)){
     if(needsHire)sim.hire();
     if(build(target)&&!firstAttraction)firstAttraction=sim.day;
    }
   }
  }
  sim.step();minCash=Math.min(minCash,sim.state.cash);
 }
 parseSave(JSON.stringify(sim.state));
 const last=sim.state.challenge.reports.at(-1),row={difficulty,policy,seed,days:sim.day-1,cash:Math.round(sim.state.cash),minCash:Math.round(minCash),firstAttraction,bankrupt:sim.state.bankruptDays>=3,trust:Math.round(sim.state.trust),buildings:sim.state.buildings.length,lastProfit:last?Math.round(last.income-last.cost):null};
 rows.push(row);console.log(JSON.stringify(row));
}
mkdirSync('outputs/playtest-20261020',{recursive:true});
writeFileSync('outputs/playtest-20261020/balance.json',JSON.stringify({scope:'18 ten-day scripted openings without quest rewards. Careful buys three essential services and invests with a $100 reserve; overhire spends all spare cash hiring staff. No optimal-play or human-play claim.',rows},null,2));
