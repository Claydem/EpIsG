import type { Simulation, Point } from './simulation.ts';
import { landCells } from './world.ts';
import { floodDepth } from './disasters.ts';

const key = (x:number,z:number) => `${x},${z}`;
export const isHiddenEntrance = (kind:string) => kind==='entrance'||kind==='sealedEntrance';
export function entranceCells(x:number,z:number): Point[] {
  return Array.from({length:9},(_,i)=>[x+i%3-1,z+Math.floor(i/3)-1]);
}
/** Public walking space excludes buildings, flooded ground and the fenced service compound. */
export function walkingNetwork(sim:Simulation): Set<string> {
  const blocked=new Set<string>();
  for(const b of sim.state.buildings.filter(b=>b.layer==='surface'&&b.kind!=='path'))
    for(const p of isHiddenEntrance(b.kind)?entranceCells(b.x,b.z):sim.cells(b)) blocked.add(key(...p));
  const walkable=new Set(landCells(sim.worldProfile).filter(([x,z])=>!blocked.has(key(x,z))&&sim.owned(x,z)&&floodDepth(sim,x,z)<.35).map(p=>key(...p)));
  const queue=sim.state.buildings.filter(b=>b.kind==='pier').flatMap(b=>sim.ports(b)).filter(p=>walkable.has(key(...p)));
  const reached=new Set<string>(queue.map(p=>key(...p)));
  for(let i=0;i<queue.length;i++) {
    const [x,z]=queue[i];
    for(const p of [[x-1,z],[x+1,z],[x,z-1],[x,z+1]] as Point[])
      if(walkable.has(key(...p))&&!reached.has(key(...p))){reached.add(key(...p));queue.push(p);}
  }
  return reached;
}

/** A* over real walkable land, including diagonal steps that cannot cut building corners. */
export function walkingRoute(net:Set<string>,from:Point,to:Point):Point[] {
  const goal=key(...to);if(!net.has(goal))return [];
  let start:Point=[Math.round(from[0]),Math.round(from[1])];
  if(!net.has(key(...start))) {
    const near=[...net].map(k=>k.split(',').map(Number) as Point).sort((a,b)=>Math.hypot(a[0]-from[0],a[1]-from[1])-Math.hypot(b[0]-from[0],b[1]-from[1]))[0];
    if(!near)return [];start=near;
  }
  const origin=key(...start),cost=new Map([[origin,0]]),parent=new Map<string,string>(),open:{p:Point;f:number}[]=[];
  const h=(p:Point)=>Math.hypot(p[0]-to[0],p[1]-to[1]);
  const push=(v:{p:Point;f:number})=>{open.push(v);let i=open.length-1;while(i>0){const j=(i-1)>>1;if(open[j].f<=v.f)break;open[i]=open[j];i=j;}open[i]=v;};
  const pop=()=>{const first=open[0],last=open.pop()!;if(open.length){let i=0;while(i*2+1<open.length){let j=i*2+1;if(j+1<open.length&&open[j+1].f<open[j].f)j++;if(open[j].f>=last.f)break;open[i]=open[j];i=j;}open[i]=last;}return first.p;};
  push({p:start,f:h(start)});const closed=new Set<string>();
  while(open.length) {
    const p=pop(),k=key(...p);if(closed.has(k))continue;closed.add(k);if(k===goal)break;
    for(let dx=-1;dx<=1;dx++)for(let dz=-1;dz<=1;dz++) {
      if(!dx&&!dz)continue;const n:Point=[p[0]+dx,p[1]+dz],nk=key(...n);
      if(!net.has(nk)||closed.has(nk)||dx&&dz&&(!net.has(key(p[0]+dx,p[1]))||!net.has(key(p[0],p[1]+dz))))continue;
      const g=cost.get(k)!+Math.hypot(dx,dz);
      if(g<(cost.get(nk)??Infinity)){cost.set(nk,g);parent.set(nk,k);push({p:n,f:g+h(n)});}
    }
  }
  if(!closed.has(goal))return [];
  const route:Point[]=[];let cursor=goal;
  while(cursor!==origin){route.push(cursor.split(',').map(Number) as Point);cursor=parent.get(cursor)!;}
  if(start[0]!==Math.round(from[0])||start[1]!==Math.round(from[1]))route.push(start);
  return route.reverse();
}
