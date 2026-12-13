import fs from 'node:fs';
import {park} from './fixtures.mjs';
import {openInvestigation} from '../lib/game/investigations.ts';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
const sim=park();
sim.state.challenge.publishers.forEach(p=>{p.owned=true;p.funded=false;});
sim.state.challenge.investigations=[];
const unpaidOwned=openInvestigation(sim);
sim.state.challenge.publishers[0].owned=false;
const unowned=openInvestigation(sim);
const results={unpaidOwnedBlocksAllReporters:unpaidOwned===null,unownedPublisherAllowsReporter:unowned!==null};
fs.writeFileSync('outputs/audit-20260929-media.json',JSON.stringify(results,null,2));console.log(results);
const state=JSON.parse(fs.readFileSync('outputs/qa-empire-night.json','utf8'));
for(const b of state.buildings.filter(b=>b.kind==='statue')) for(let i=0;i<9;i++) state.order.followers.push({id:state.nextId++,name:'QA follower',statueId:b.id,joinedDay:1});
fs.writeFileSync('outputs/qa-audit-dungeon.json',JSON.stringify(parseSave(JSON.stringify(state))));
console.log('Validated populated dungeon',state.order.followers.length);

const big=JSON.parse(fs.readFileSync('outputs/qa-empire-day.json','utf8'));
big.buildings=big.buildings.filter(b=>['house','chapel'].includes(b.kind));big.vip=[];big.order.followers=[];
big.challenge.world.cells=[];big.cash=1000000;
for(let x=50;x<150;x++)for(let z=30;z<100;z++)big.challenge.world.cells.push([x,z]);
for(const [x,z] of big.challenge.world.cells.slice(0,5998))big.buildings.push({id:big.nextId++,kind:'bench',x,z,layer:'surface',rotation:0,earned:0,served:0,price:0,level:1,damage:0,upgrades:[]});
const safe=parseSave(JSON.stringify(big));
const bsim=new Simulation(safe);
const [bx,bz]=big.challenge.world.cells[6000];
const built=bsim.build('bench',bx,bz,'surface');
let loadError=null;try{parseSave(JSON.stringify(bsim.state));}catch(e){loadError=e.message;}
const limits={initialParsedBuildingCount:safe.buildings.length-(built.ok?1:0),build:built,resultingCount:bsim.state.buildings.length,loadError};
fs.writeFileSync('outputs/audit-20260929-limits.json',JSON.stringify(limits,null,2));console.log(limits);
