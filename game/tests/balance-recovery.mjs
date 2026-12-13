// Reproducible play policies against the real simulation, without injected cash or crisis suppression.
import { writeFileSync, mkdirSync } from 'node:fs';
import { createCampaignState, rebirth } from '../lib/game/campaign.ts';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { suggestedCell } from '../lib/game/progression.ts';
import { CATALOG } from '../lib/game/content.ts';
import { resortOffer } from '../lib/game/guest-experience.ts';
import { upgradeValue } from '../lib/game/upgrades.ts';
import { DAY_TICKS } from '../lib/game/challenge-types.ts';
import { brief } from './fixtures.mjs';

const days=Number(process.env.BALANCE_DAYS ?? 20), seeds=Number(process.env.BALANCE_SEEDS ?? 3);
const difficulties=process.env.BALANCE_DIFFICULTY?.split(',') ?? ['relaxed','standard','challenging'];
const policies=process.env.BALANCE_POLICIES?.split(',') ?? ['passive','invest','adaptive','overhire'];
const rows=[];
function build(sim, kind, reserve=0) {
 const s=sim.state, d=CATALOG[kind];
 const staffNeeded=!!d.need && s.buildings.filter(b=>CATALOG[b.kind].need).length>=s.staff;
 if(s.cash < d.cost+reserve+(staffNeeded?250:0))return false;
 const cell=suggestedCell(sim,kind);if(!cell)return false;
 if(!sim.build(kind,...cell,'surface').ok)return false;
 if(staffNeeded && !sim.hire())throw new Error('Planned staff hire failed');
 return true;
}
function invest(sim,adaptive=false) {
 const s=sim.state;
 if(adaptive){
   const offer=resortOffer(sim);s.ticket=offer.fairTicket;
   const critical=s.buildings.some(b=>b.kind==='pier' && (b.damage??0)>=75);
   if((s.cash < -1500 || critical && s.cash<600) && !s.bailout)sim.rescue();
 }
 for(const b of [...s.buildings].sort((a,b)=>(a.kind==='pier'?-1:0)-(b.kind==='pier'?-1:0)))
   if((b.damage??0)>=40 && (adaptive || s.cash>500))sim.repair(b.id);
 if(adaptive && s.challenge.weather && s.challenge.weather.stage!=='recovery')return;
 if(s.cash>1600)for(const i of s.challenge.investigations)
   if(i.progress>65 && !i.briefed)sim.pressBriefing(i.id);
 const plan=['ringToss','miniGolf','lookout','water','weatherStation','pressCenter','warehouse','beach','pump','stage','museum','staff'];
 for(const kind of plan){
   if(s.buildings.some(b=>b.kind===kind))continue;
   // Forecast heat can justify water before the next attraction.
   if(s.challenge.weather?.kind==='heat'&&!s.buildings.some(b=>b.kind==='water')){build(sim,'water',350);break;}
   if((CATALOG[kind].power??0)+sim.power().used>sim.power().capacity){
     if(!s.buildings.some(b=>b.kind==='generator'))build(sim,'generator',600);
     break;
   }
   const upkeep=(s.buildings.reduce((n,b)=>n+CATALOG[b.kind].upkeep/(1+upgradeValue(b,'resilience')),0)+s.staff*(sim.operational('staff')?30:40))*sim.settings.upkeep;
   build(sim,kind, adaptive?Math.ceil(upkeep*2):s.buildings.filter(b=>CATALOG[b.kind].need).length<5?300:700);
   break;
 }
}
for(const difficulty of difficulties)for(const policy of policies)for(let seed=1;seed<=seeds;seed++){
 const peak=createCampaignState(difficulty);peak.seed=seed*8917;peak.started=true;peak.mission=10;peak.tutorial={briefed:10,page:0};
 const sim=new Simulation(rebirth(new Simulation(peak),'balance-recovery'));brief(sim);build(sim,'pier');build(sim,'cafe');
 const startCash=sim.state.cash;let minCash=startCash,reopened=false;const weather=new Set(),series=[];
 for(let step=0;step<days*DAY_TICKS&&sim.state.bankruptDays<3;step++){
   if(!reopened&&sim.missionDone()){
     sim.claimMission();brief(sim);build(sim,'toilet');reopened=true;
     if(policy==='overhire')while(sim.hire()){}
   }
   if(['invest','adaptive'].includes(policy)&&reopened&&sim.state.tick%120===0)invest(sim,policy==='adaptive');
   sim.step();minCash=Math.min(minCash,sim.state.cash);
   if(sim.state.challenge.weather)weather.add(sim.state.challenge.weather.id);
   if(sim.state.tick%DAY_TICKS===0){const r=sim.state.challenge.reports.at(-1);series.push({day:sim.day-1,cash:Math.round(sim.state.cash),profit:r.income-r.cost,trust:Math.round(sim.state.trust),review:Math.round(r.averageReview),arrivals:r.visitors,debt:sim.state.challenge.recovery.debt,buildings:sim.state.buildings.length});}
 }
 parseSave(JSON.stringify(sim.state));
 const s=sim.state,c=s.challenge;
 const row={difficulty,policy,seed:peak.seed,days:sim.day-1,startCash,cash:Math.round(s.cash),minCash:Math.round(minCash),trust:Math.round(s.trust),recommendation:Math.round(c.recommendation),debt:c.recovery.debt,stigma:c.recovery.stigma,bankrupt:s.bankruptDays>=3,bailout:s.bailout,buildings:s.buildings.length,visitors:s.totalVisitors,publications:c.investigations.filter(i=>i.stage==='published').length,weather:weather.size,assets:s.buildings.reduce((n,b)=>n+CATALOG[b.kind].cost,0),series};
 rows.push(row);console.log(JSON.stringify({...row,series:undefined}));
}
const summary=[];for(const difficulty of difficulties)for(const policy of policies){const group=rows.filter(r=>r.difficulty===difficulty&&r.policy===policy);const range=k=>[Math.min(...group.map(r=>r[k])),Math.max(...group.map(r=>r[k]))];summary.push({difficulty,policy,runs:group.length,bankrupt:group.filter(r=>r.bankrupt).length,cash:range('cash'),trust:range('trust'),debt:range('debt'),assets:range('assets'),visitors:range('visitors')});}
const dir=process.env.BALANCE_OUTPUT??'outputs/balance-20261018';mkdirSync(dir,{recursive:true});writeFileSync(`${dir}/balance.json`,JSON.stringify({notes:'Real simulation, simple scripted policies, not an optimal player or a guarantee of subjective fun. RNG consumption differs between policies. No injected money or disabled crises.',days,rows,summary},null,2));console.log(JSON.stringify(summary,null,2));
