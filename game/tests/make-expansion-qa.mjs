import {writeFileSync} from 'node:fs';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,buildDistrict} from '../lib/game/campaign.ts';
import {suggestedCell} from '../lib/game/progression.ts';
const sim=new Simulation(createCampaignState());Object.assign(sim.state,{started:true,mission:5,tutorial:{briefed:5,page:0}});
const place=(kind,layer='surface')=>{const cell=suggestedCell(sim,kind);if(!cell)throw Error(kind);const r=sim.build(kind,...cell,layer);if(!r.ok)throw Error(r.error);};
place('entrance');
const save=name=>writeFileSync('outputs/'+name,JSON.stringify(parseSave(JSON.stringify(sim.state))));
save('qa-underground-entrance.json');
place('hall','underground');place('statue','underground');
Object.assign(sim.state,{mission:9,tutorial:{briefed:9,page:0},staff:50,essence:1200});
place('pier');for(const id of [0,1,2]){buildDistrict(sim,id);for(let t=0;sim.state.challenge.campaign.project&&t<3000;t++)sim.step();}
sim.state.vip=[{id:'chef',status:'member',remaining:0},{id:'singer',status:'member',remaining:0}];
sim.state.mission=10;sim.state.tutorial.briefed=10;
save('qa-collapse-20260921.json');console.log(sim.state.buildings.length,sim.state.challenge.world.cells.length);
