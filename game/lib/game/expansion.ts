import type { Simulation } from './simulation.ts';
import { baseWorld, isTileWorld, isLand, world, MAX_COORD, MAX_RECLAIMED_CELLS, landCells } from './world.ts';
import { featureUnlocked } from './progression.ts';
import { L } from './campaign.ts';

export interface DungeonRoom { id: number; x: number; z: number; size: number }
export interface DungeonState { rooms: DungeonRoom[]; active: number }
export const newDungeon = (): DungeonState => ({rooms:[],active:0});
export const ROOM_SIZE = 16;
export const roomContains = (room: DungeonRoom, x: number, z: number) => x >= room.x && z >= room.z && x < room.x+room.size && z < room.z+room.size;
export const roomPortal = (room: DungeonRoom): [number,number] => [room.x+Math.floor(room.size/2),room.z+room.size-1];
export const roomPrice = (count: number) => 1800 + count*600;
export const reclamationPrice = (sim: Simulation) => 125 + Math.floor((isTileWorld(sim.worldProfile) ? sim.worldProfile.cells.length : 0)/64)*5;
export const RECLAMATION_SIZES = [2,4,8] as const;
export interface ReclamationPlan { cells:[number,number][]; cost:number; issue:string|null }
/** Quote the entire purchase before mutating money or geography. Existing land is free. */
export function reclamationPlan(sim:Simulation,x:number,z:number,size=2):ReclamationPlan {
  const cells:[number,number][]=[],p=sim.worldProfile;
  const fail=(issue:string):ReclamationPlan=>({cells,cost:0,issue});
  if(!featureUnlocked(sim.state,'territory'))return fail(L('Расширение откроется после объяснения задания 10.','Expansion unlocks after the briefing for assignment 10.'));
  if(!Number.isInteger(size)||size<1||size>8||![x,z,x+size-1,z+size-1].every(n=>Number.isSafeInteger(n)&&Math.abs(n)<MAX_COORD))
    return fail(L('Координаты вне доступной области.','Coordinates outside the supported area.'));
  const pier=sim.state.buildings.find(b=>b.kind==='pier');
  const dockX=pier?.x??(baseWorld(p)==='legacy'?15:31),dockZ=pier?.z??(baseWorld(p)==='legacy'?4:20);
  let channel=false;
  for(let dz=0;dz<size;dz++)for(let dx=0;dx<size;dx++){
    const a=x+dx,b=z+dz;
    if(isLand(world(a,p),world(b,p),0,p))continue;
    cells.push([a,b]);
    if(Math.abs(a-dockX)<=3&&b<=dockZ+1)channel=true;
  }
  if(channel)return fail(L('Оставьте судоходный канал к причалу свободным.','Keep the shipping channel to the pier clear.'));
  if(!cells.length)return fail(L('Этот участок уже является сушей.','This plot is already land.'));
  const count=isTileWorld(p)?p.cells.length:0;
  if(count+cells.length>MAX_RECLAIMED_CELLS)return fail(L('Достигнут предел размера сохранения.','The save size limit has been reached.'));
  const pending=new Map(cells.map(c=>[c.join(','),c])),connected=new Set<string>();
  // Flood outward from the old shore through the selected water cells, in any direction.
  while(pending.size){
    let advanced=false;
    for(const [key,[a,b]]of pending){
      if(![[a-1,b],[a+1,b],[a,b-1],[a,b+1]].some(([u,v])=>connected.has(`${u},${v}`)||isLand(world(u,p),world(v,p),0,p)))continue;
      connected.add(key);pending.delete(key);advanced=true;
    }
    if(!advanced)return fail(L('Участок должен примыкать к острову стороной.','The plot must share an edge with the island.'));
  }
  const cost=cells.reduce((sum,_,i)=>sum+125+Math.floor((count+i)/64)*5,0);
  return {cells,cost,issue:sim.state.cash<cost?L('Недостаточно денег на весь участок.','Not enough cash for the entire plot.'):null};
}
export function reclaimArea(sim:Simulation,x:number,z:number,size=2):string|true {
  const plan=reclamationPlan(sim,x,z,size);if(plan.issue)return plan.issue;
  const p=sim.worldProfile;
  sim.pay(-plan.cost,L('Намыв участка суши','Land reclamation'),'construction');
  sim.state.challenge.world={...(isTileWorld(p)?p:{}),kind:'tiles',base:baseWorld(p),cells:[...(isTileWorld(p)?p.cells:[]),...plan.cells]};
  sim.state.revision++;
  return true;
}
export function reclamationIssue(sim: Simulation, x: number, z: number): string | null {
  const p = sim.worldProfile;
  if(!featureUnlocked(sim.state,'territory')) return L('Расширение откроется после объяснения задания 10.','Expansion unlocks after the briefing for assignment 10.');
  if(![x,z].every(n=>Number.isSafeInteger(n)&&Math.abs(n)<MAX_COORD)) return L('Координаты вне доступной области.','Coordinates outside the supported area.');
  if(isLand(world(x,p),world(z,p),0,p)) return L('Эта клетка уже является сушей.','This cell is already land.');
  if(isTileWorld(p) && p.cells.length>=MAX_RECLAIMED_CELLS) return L('Достигнут предел размера сохранения.','The save size limit has been reached.');
  // Keep an open route from the northern pier to the sea, including future boat traffic.
  const pier=sim.state.buildings.find(b=>b.kind==='pier');
  const dockX=pier?.x ?? (baseWorld(p)==='legacy'?15:31),dockZ=pier?.z ?? (baseWorld(p)==='legacy'?4:20);
  if(Math.abs(x-dockX)<=3 && z<=dockZ+1) return L('Оставьте судоходный канал к причалу свободным.','Keep the shipping channel to the pier clear.');
  if(![[x-1,z],[x+1,z],[x,z-1],[x,z+1]].some(([a,b])=>isLand(world(a,p),world(b,p),0,p)))
    return L('Выберите воду у края острова: новая суша должна примыкать стороной.','Choose water along the shore: new land must share an edge.');
  if(sim.state.cash<reclamationPrice(sim)) return L('Недостаточно денег на намыв.','Not enough cash for reclamation.');
  return null;
}
export function reclaimCell(sim: Simulation,x: number,z: number): string | true {
  const error=reclamationIssue(sim,x,z); if(error) return error;
  const p=sim.worldProfile;
  sim.pay(-reclamationPrice(sim),'Намыв клетки суши','construction');
  sim.state.challenge.world={...(isTileWorld(p)?p:{}),kind:'tiles',base:baseWorld(p),cells:[...(isTileWorld(p)?p.cells:[]),[x,z]]};
  sim.state.revision++;
  return true;
}
export function reclaimDistrict(sim: Simulation, count=128) {
  for(let i=0;i<count;i++) {
    const frontier=new Map<string,[number,number]>();
    for(const [x,z] of landCells(sim.worldProfile)) for(const [nx,nz] of [[x-1,z],[x+1,z],[x,z-1],[x,z+1]])
      if(!reclamationIssue(sim,nx,nz)) frontier.set(`${nx},${nz}`,[nx,nz]);
    const next=[...frontier.values()].sort((a,b)=>Math.hypot(sim.world(a[0]),sim.world(a[1]))-Math.hypot(sim.world(b[0]),sim.world(b[1])))[0];
    if(!next) break; reclaimCell(sim,...next);
  }
}
export function buyDungeonRoom(sim: Simulation): boolean {
  const s=sim.state,d=s.challenge.dungeon;
  if(!featureUnlocked(s,'underground') || !sim.operational('entrance')&&!sim.operational('sealedEntrance') || d.rooms.length>=128) return false;
  const cost=roomPrice(d.rooms.length); if(s.cash<cost) return false;
  const id=d.rooms.length+1;
  sim.pay(-cost,'Расширение подземелья','construction');
  // Separate scene plots share services via their lift; no enormous empty grid is allocated.
  d.rooms.push({id,x:8192+id*24,z:32,size:ROOM_SIZE}); d.active=id; s.revision++;
  return true;
}
