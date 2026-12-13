import { Simulation, type GameState } from './simulation.ts';
import { planDistrict, L } from './campaign.ts';
import { CATALOG, type BuildingKind, type Layer } from './content.ts';
import { isTileWorld } from './world.ts';

export type DistrictAction = {type:'land';cells:[number,number][]} | {type:'sector';id:number} | {type:'staff';count:number} | {type:'building';kind:BuildingKind;x:number;z:number;layer:Layer;rotation:number};
export interface DistrictProject { id:number; actions:DistrictAction[]; cursor:number; nextTick:number; paused:boolean; estimate:number; spent:number; issue:'funds'|'site'|null }
export const DISTRICT_BUILDINGS: BuildingKind[] = ['generator','cafe','toilet','carousel','beach','stage','museum','gift','bungalow','water','garden','pressCenter','newsOffice','library','statue','hall'];
export const DISTRICT_INTERVAL = 1;

/** Plan on an isolated copy; commissioning does not instantly create land, staff or buildings. */
export function startDistrict(sim:Simulation,id:number):boolean {
 const s=sim.state,c=s.challenge.campaign;
 if(c.project || c.phase!=='prologue' || s.mission!==9 || s.tutorial.briefed<9 || ![0,1,2].includes(id) || c.districts.includes(id))return false;
 const scratch=new Simulation(structuredClone(s));scratch.state.cash=Math.max(s.cash,1_000_000);
 const opening=scratch.state.cash;if(!planDistrict(scratch,id))return false;
 const actions:DistrictAction[]=[];
 if(isTileWorld(scratch.worldProfile)) {
  const owned=new Set(isTileWorld(sim.worldProfile)?sim.worldProfile.cells.map(p=>p.join(',')):[]);
  const cells=scratch.worldProfile.cells.filter(p=>!owned.has(p.join(',')));
  for(let i=0;i<cells.length;i+=8)actions.push({type:'land',cells:cells.slice(i,i+8)});
 } else for(const sector of scratch.state.sectors)if(!s.sectors.includes(sector))actions.push({type:'sector',id:sector});
 if(scratch.state.staff>s.staff)actions.push({type:'staff',count:scratch.state.staff-s.staff});
 const ids=new Set(s.buildings.map(b=>b.id));
 for(const b of scratch.state.buildings)if(!ids.has(b.id))actions.push({type:'building',kind:b.kind,x:b.x,z:b.z,layer:b.layer,rotation:b.rotation});
 const estimate=opening-scratch.state.cash;
 if(!actions.length)return false;
 c.autoExpansion=true;
 c.project={id,actions,cursor:0,nextTick:s.tick+DISTRICT_INTERVAL,paused:false,estimate,spent:0,issue:null};
 sim.message(L('Подрядчики приступили к расширению. Берег и квартал будут появляться поэтапно.','Contractors have started. The shore and district will take shape in stages.'));
 return true;
}
export function pauseDistrict(sim:Simulation) {
 const p=sim.state.challenge.campaign.project;if(!p)return false;
 p.paused=!p.paused;p.issue=null;p.nextTick=sim.state.tick+DISTRICT_INTERVAL;return true;
}
export function cancelDistrict(sim:Simulation) {
 if(!sim.state.challenge.campaign.project)return false;
 sim.state.challenge.campaign.autoExpansion=false;
 delete sim.state.challenge.campaign.project;return true;
}
/** Advances only with the island clock; save/resume and pause cannot replay a paid step. */
export function stepDistrict(sim:Simulation) {
 const s=sim.state,c=s.challenge.campaign;
 if(c.phase!=='prologue' || s.mission!==9 || s.tutorial.briefed<9)return;
 if(!c.project){
  if(c.autoExpansion===false)return;
  const id=[0,1,2].find(id=>!c.districts.includes(id));
  if(id!==undefined && !startDistrict(sim,id)){c.autoExpansion=false;sim.message(L('Не удалось спланировать следующий район. Освободите площадки и возобновите работы в поручении.','Unable to plan the next district. Clear some sites and resume work in the assignment.'));}
  return;
 }
 const p=c.project;
 if(p.paused || s.tick<p.nextTick)return;
 const batch=Math.max(1,Math.ceil(p.actions.length/20));
 for(let item=0;item<batch && c.project;item++){
 const action=p.actions[p.cursor],before=s.cash;
 let success=true;
 if(action.type==='land') {
  const pending=action.cells.filter(([x,z])=>!isTileWorld(sim.worldProfile)||!sim.worldProfile.cells.some(c=>c[0]===x&&c[1]===z));
  const count=isTileWorld(sim.worldProfile)?sim.worldProfile.cells.length:0;
  const price=pending.reduce((sum,_,i)=>sum+125+Math.floor((count+i)/64)*5,0);
  if(s.cash<price){p.issue='funds';success=false;}
  else for(const [x,z]of pending)if(sim.reclaim(x,z)!==true){success=false;break;}
 } else if(action.type==='sector')success=s.sectors.includes(action.id)||sim.expand(action.id);
 else if(action.type==='staff')s.staff=Math.min(80,s.staff+action.count);
 else {
  const already=s.buildings.some(b=>b.kind===action.kind&&b.layer===action.layer&&b.x===action.x&&b.z===action.z);
  if(!already){if(s.cash<sim.buildCost(action.kind))p.issue='funds';success=sim.build(action.kind,action.x,action.z,action.layer,action.rotation).ok;}
 }
 p.spent+=Math.max(0,before-s.cash);
 if(!success){p.paused=true;p.issue??='site';return;}
 p.cursor++;p.nextTick=s.tick+DISTRICT_INTERVAL;
 if(p.cursor===p.actions.length){
  if (completeDistrict(s,p.id))
    sim.message(L('Последние работы закончены. Из редакции привезли срочное письмо.','The last works are complete. An urgent letter has arrived.'),'info');
 }
 }

}
export function completeDistrict(s: GameState, id: number) {
  const campaign = s.challenge.campaign;
  campaign.districts.push(id);
  delete campaign.project;
  if (campaign.districts.length !== 3) return false;
  for (const id of ['chef','singer'] as const) {
    const guest = s.vip.find(v => v.id === id);
    if (guest) guest.status = 'member';
    else s.vip.push({id,status:'member',remaining:0});
  }
  s.mission=10;
  s.tutorial.page=0;
  return true;
}
export function districtStage(p:DistrictProject) {
 const a=p.actions[p.cursor];
 return a.type==='land'||a.type==='sector'?L('Намываем берег','Reclaiming the shore'):a.type==='staff'?L('Готовим персонал','Preparing the staff'):CATALOG[a.kind].name;
}
