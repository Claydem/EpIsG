import {writeFileSync,mkdirSync} from 'node:fs';
import {createCampaignState,rebirth} from '../lib/game/campaign.ts';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {CATALOG} from '../lib/game/content.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {brief} from './fixtures.mjs';
const rows=[];
function build(sim,kind){const cell=suggestedCell(sim,kind);return cell&&sim.build(kind,...cell,'surface').ok;}
for(const difficulty of ['relaxed','standard','challenging'])for(const policy of ['passive','careful','overhire'])for(let seed=1;seed<=3;seed++){
 const peak=createCampaignState(difficulty);peak.seed=seed*8917;peak.started=true;peak.mission=10;peak.tutorial={briefed:10,page:0};
 const sim=new Simulation(rebirth(new Simulation(peak),'balance-pacing'));brief(sim);build(sim,'pier');build(sim,'cafe');
 let minCash=sim.state.cash,reopened=false;const weather=new Set(),series=[];
 for(let step=0;step<20*DAY_TICKS&&sim.state.bankruptDays<3;step++){
  if(!reopened&&sim.missionDone()){
   sim.claimMission();brief(sim);build(sim,'toilet');reopened=true;
   if(policy==='overhire')while(sim.hire()){}
  }
  if(policy==='careful'&&reopened&&sim.state.tick%DAY_TICKS===0){
   for(const b of sim.state.buildings)if((b.damage??0)>=35&&sim.state.cash>1600)sim.repair(b.id);
   if(sim.state.cash>1400)for(const inv of sim.state.challenge.investigations)if(!inv.briefed)sim.pressBriefing(inv.id);
   const need=sim.state.buildings.filter(b=>CATALOG[b.kind].need).length;
   if(need>=sim.state.staff&&sim.state.cash>1250)sim.hire();
   for(const kind of ['ringToss','lemonade','miniGolf','lookout','water','generator','museum','weatherStation','pump','pressCenter','warehouse','staff']){
    if(sim.state.buildings.some(b=>b.kind===kind))continue;
    if(sim.state.cash>CATALOG[kind].cost+750)build(sim,kind);
    break;
   }
  }
  sim.step();if(step%10===0)minCash=Math.min(minCash,sim.state.cash);
  if(sim.state.challenge.weather)weather.add(sim.state.challenge.weather.id);
  if(sim.state.tick%DAY_TICKS===0){const r=sim.state.challenge.reports.at(-1);series.push({day:sim.day-1,cash:Math.round(sim.state.cash),profit:r.income-r.cost,trust:Math.round(sim.state.trust),review:Math.round(r.averageReview),arrivals:r.visitors,debt:sim.state.challenge.recovery.debt});}
 }
 parseSave(JSON.stringify(sim.state));
 const s=sim.state,c=s.challenge;
 const row={difficulty,policy,seed:peak.seed,days:sim.day-1,cash:Math.round(s.cash),minCash:Math.round(minCash),trust:Math.round(s.trust),recommendation:Math.round(c.recommendation),debt:c.recovery.debt,stigma:c.recovery.stigma,bankrupt:s.bankruptDays>=3,buildings:s.buildings.length,visitors:s.totalVisitors,publications:c.investigations.filter(i=>i.stage==='published').length,weather:weather.size,series};
 rows.push(row);console.log(JSON.stringify({...row,series:undefined}));
}
const summary=[];for(const difficulty of ['relaxed','standard','challenging'])for(const policy of ['passive','careful','overhire']){const group=rows.filter(r=>r.difficulty===difficulty&&r.policy===policy);const range=k=>[Math.min(...group.map(r=>r[k])),Math.max(...group.map(r=>r[k]))];summary.push({difficulty,policy,runs:group.length,bankrupt:group.filter(r=>r.bankrupt).length,cash:range('cash'),trust:range('trust'),debt:range('debt'),visitors:range('visitors')});}
mkdirSync('outputs/pacing-20261017',{recursive:true});writeFileSync('outputs/pacing-20261017/balance.json',JSON.stringify({notes:'Scripted strategies, 20 island days, 3 seeds each. Careful is a simple daily investment/repair policy, not an optimal player. This is evidence about pressure, not a substitute for human fun testing.',rows,summary},null,2));console.log(JSON.stringify(summary,null,2));
