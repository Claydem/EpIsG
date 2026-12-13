// Repeatable balance probe; uses ordinary game actions after choosing the initial seed.
import {writeFileSync,mkdirSync} from 'node:fs';
import assert from 'node:assert/strict';
import {createCampaignState,rebirth} from '../lib/game/campaign.ts';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {suggestedCell} from '../lib/game/progression.ts';
import {DAY_TICKS} from '../lib/game/challenge-types.ts';
import {brief} from './fixtures.mjs';
const rows=[];
for(const difficulty of ['relaxed','standard','challenging'])for(let run=1;run<=10;run++){
 const peak=createCampaignState(difficulty);peak.seed=run*8917;peak.started=true;peak.mission=10;peak.tutorial={briefed:10,page:0};
 const sim=new Simulation(rebirth(new Simulation(peak),'balance-probe'));brief(sim);
 const build=kind=>{const cell=suggestedCell(sim,kind);assert.ok(cell,kind);assert.ok(sim.build(kind,...cell,'surface').ok,kind);};
 build('pier');build('cafe');assert.equal(sim.isOpen(),true);
 let minCash=sim.state.cash;
 for(let n=0;n<1000&&!sim.missionDone();n++){sim.step();minCash=Math.min(minCash,sim.state.cash);}
 assert.ok(sim.missionDone(),difficulty);assert.ok(sim.claimMission());brief(sim);build('toilet');
 for(let n=0;n<DAY_TICKS*2;n++){sim.step();minCash=Math.min(minCash,sim.state.cash);}
 assert.ok(parseSave(JSON.stringify(sim.state)));
 const report=sim.state.challenge.reports[1];
 rows.push({difficulty,seed:peak.seed,cash:Math.round(sim.state.cash),minimumCash:Math.round(minCash),trust:Math.round(sim.state.trust),dayTwoProfit:report.income-report.cost,bankruptDays:sim.state.bankruptDays,visitors:sim.state.totalVisitors});
}
const summary=['relaxed','standard','challenging'].map(difficulty=>{
 const group=rows.filter(r=>r.difficulty===difficulty);
 const range=k=>[Math.min(...group.map(r=>r[k])),Math.max(...group.map(r=>r[k]))];
 return {difficulty,runs:group.length,cash:range('cash'),minimumCash:range('minimumCash'),dayTwoProfit:range('dayTwoProfit'),trust:range('trust'),bankruptRuns:group.filter(r=>r.bankruptDays>=3).length};
});
mkdirSync(new URL('../docs/fixes-20260930/',import.meta.url),{recursive:true});
writeFileSync(new URL('../docs/fixes-20260930/rebuild-balance.json',import.meta.url),JSON.stringify({strategy:'Pier + cafe; claim reopening reward after three arrivals; build toilet; run two days without new construction or crisis intervention.',limitations:'Deterministic scripted openings, not novice playtests or a long-run balance guarantee.',rows,summary},null,2));
console.log(JSON.stringify(summary,null,2));
