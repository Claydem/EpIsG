// The coastal bitmask is part of the saved geography, so every subsystem shares it.
export type BaseWorld = 'legacy' | 'expanded' | `reclaimed:${number}`;
export interface TileWorld { kind: 'tiles'; base: BaseWorld; cells: [number, number][]; startArea?: 2 }
export type WorldProfile = BaseWorld | TileWorld;
export const isTileWorld = (p: WorldProfile): p is TileWorld => typeof p === 'object' && p?.kind === 'tiles';
export const baseWorld = (p: WorldProfile): BaseWorld => isTileWorld(p) ? p.base : p;
export const isReclaimed = (p: WorldProfile) => baseWorld(p).startsWith('reclaimed:');
// Coordinates stay anchored when the island grows. Only purchased cells are stored.
export const MAX_COORD = 100_000;
export const MAX_RECLAIMED_CELLS = 20_000;
const tileCache = new WeakMap<TileWorld, Set<string>>();
export function tileSet(p: TileWorld) {
  let cells = tileCache.get(p);
  if (!cells) { cells = new Set(p.cells.map(([x,z]) => `${x},${z}`)); tileCache.set(p,cells); }
  return cells;
}
export const purchasedCell = (p: WorldProfile, x: number, z: number) => isTileWorld(p) && tileSet(p).has(`${x},${z}`);
const filledCache=new WeakMap<TileWorld,Set<string>>();
/** Fill the old shore cell where new land joins it, avoiding tiny water seams at the join. */
export function filledTiles(p:TileWorld):Set<string> {
  const old=filledCache.get(p);if(old)return old;
  const filled=new Set(tileSet(p));
  for(const [x,z]of p.cells)for(const [dx,dz]of [[-1,0],[1,0],[0,-1],[0,1]]){
    const wx=world(x+dx,p),wz=world(z+dz,p);
    if(Math.hypot(wx,wz)<islandRadius(Math.atan2(wz,wx),p))filled.add(`${x+dx},${z+dz}`);
  }
  filledCache.set(p,filled);return filled;
}
const filledCell=(p:WorldProfile,x:number,z:number)=>isTileWorld(p)&&filledTiles(p).has(`${x},${z}`);
export const freshWorld = (): TileWorld => ({kind:'tiles',base:'reclaimed:0',cells:[],startArea:2});
export const baseScale = (p:WorldProfile) => (baseWorld(p)==='expanded'?2:1)*(isTileWorld(p)&&p.startArea===2?Math.SQRT2:1);
export const originalWorld = (p:WorldProfile):WorldProfile => isTileWorld(p) ? {...p,base:isReclaimed(p)?'reclaimed:0':p.base,cells:[]} : isReclaimed(p)?'reclaimed:0':p;
export function validWorld(p: unknown): p is WorldProfile {
  if (p && typeof p === 'object') {
    const w = p as TileWorld;
    return w.kind === 'tiles' && typeof w.base === 'string' && validWorld(w.base) &&
      (w.startArea===undefined || w.startArea===2) && Array.isArray(w.cells) && w.cells.length <= MAX_RECLAIMED_CELLS &&
      w.cells.every(c => Array.isArray(c) && c.length === 2 && c.every(n => Number.isSafeInteger(n) && Math.abs(n) <= MAX_COORD)) &&
      new Set(w.cells.map(c => c.join(','))).size === w.cells.length;
  }
  return p === 'legacy' || p === 'expanded' ||
    (typeof p === 'string' && /^reclaimed:\d+$/.test(p) &&
    Number(p.slice(10)) >= 0 && Number(p.slice(10)) <= 4095);
}
export const reclamationMask = (p: WorldProfile) => isReclaimed(p) ? Number(baseWorld(p).slice(10)) : 0;
export const reclaimedProfile = (sectors: number[]): WorldProfile =>
  `reclaimed:${sectors.reduce((mask, id) => mask | (1 << id), 0)}`;
export function coastExtension(a: number, profile: WorldProfile) {
  const mask = reclamationMask(profile);
  const n = ((a / (Math.PI * 2)) % 1 + 1) % 1 * 12;
  const i = Math.floor(n), f = (1 - Math.cos((n - i) * Math.PI)) / 2;
  const growth = ((mask >> i) & 1) * (1-f) + ((mask >> ((i+1)%12)) & 1) * f;
  // Keep the northern shipping channel clear even after every reclamation.
  const harbor = Math.abs(Math.atan2(Math.sin(a + Math.PI/2), Math.cos(a + Math.PI/2)));
  return growth * 24 * Math.min(1, Math.max(0, (harbor - .15) / .25));
}
export const worldSize = (profile: WorldProfile = 'legacy') =>
  baseWorld(profile) === 'legacy' ? 32 : 64;
export const worldScale = (profile: WorldProfile = 'legacy') =>
  baseScale(profile) + (isReclaimed(profile) ? reclamationMask(profile).toString(2).replace(/0/g, '').length / 12 : 0);
export const world = (n: number, profile: WorldProfile = 'legacy') =>
  (n - worldSize(profile) / 2) * 2;
export const grid = (n: number, profile: WorldProfile = 'legacy') =>
  Math.round(n / 2 + worldSize(profile) / 2);
export function islandRadius(a: number, profile: WorldProfile = 'legacy') {
  return (
    (27 +
      Math.sin(a * 3 + 0.7) * 2.8 +
      Math.sin(a * 5 - 0.6) * 1.9 +
      Math.cos(a + 0.2) * 2) *
    baseScale(profile) + coastExtension(a, profile)
  );
}
export const isLand = (
  x: number,
  z: number,
  margin = 0,
  profile: WorldProfile = 'legacy',
) => Math.hypot(x, z) < islandRadius(Math.atan2(z, x), profile) - margin || filledCell(profile, grid(x,profile), grid(z,profile));
export function elevation(
  x: number,
  z: number,
  profile: WorldProfile = 'legacy',
) {
  const scale = baseScale(profile),
    nx = x / scale,
    nz = z / scale;
  const edge = Math.max(
    0,
    Math.min(
      1,
      (isTileWorld(profile) ? shoreDistance(x,z,profile) : islandRadius(Math.atan2(z, x), profile) - Math.hypot(x, z)) / 4,
    ),
  );
  const hill =
    3.8 * Math.exp(-((nx - 9) ** 2 + (nz - 10) ** 2) / 95) +
    1.8 * Math.exp(-((nx + 15) ** 2 + (nz - 5) ** 2) / 85);
  return (
    edge * (0.7 + hill + 0.16 * Math.sin(nx * 0.32) * Math.cos(nz * 0.37))
  );
}
/** Enumerate the original chart plus sparse additions, never the empty ocean between them. */
export function landCells(profile: WorldProfile): [number,number][] {
  const cells: [number,number][] = [], seen = new Set<string>(), size = worldSize(profile);
  for(let x=0;x<size;x++) for(let z=0;z<size;z++) if(isLand(world(x,profile),world(z,profile),0,profile)) { cells.push([x,z]); seen.add(`${x},${z}`); }
  if(isTileWorld(profile)) for(const c of profile.cells) if(!seen.has(c.join(','))) cells.push(c);
  return cells;
}
export function expansionUnits(profile: WorldProfile, sectors: number[]) {
  return sectors.length + (isTileWorld(profile) ? Math.floor(profile.cells.length / 16) : 0);
}

export type CoastSegment = [number,number,number,number];
type Coast = {segments:CoastSegment[]; bins:Map<string,CoastSegment[]>};
const coastCache=new WeakMap<TileWorld,Coast>();
/** Only exposed edges enter this spatial index; internal tile borders are never beaches. */
function coastData(p:TileWorld):Coast {
  const cached=coastCache.get(p);if(cached)return cached;
  const segments:CoastSegment[]=[],bins=new Map<string,CoastSegment[]>();
  const add=(a:CoastSegment)=>{
    segments.push(a);
    for(let x=Math.floor(Math.min(a[0],a[2])/8);x<=Math.floor(Math.max(a[0],a[2])/8);x++)for(let z=Math.floor(Math.min(a[1],a[3])/8);z<=Math.floor(Math.max(a[1],a[3])/8);z++){
      const k=x+','+z,list=bins.get(k)??[];list.push(a);bins.set(k,list);
    }
  };
  const count=512;
  for(let i=0;i<count;i++){
    const a=i*Math.PI*2/count,b=(i+1)*Math.PI*2/count;
    const x=Math.cos(a)*islandRadius(a,p),z=Math.sin(a)*islandRadius(a,p),u=Math.cos(b)*islandRadius(b,p),v=Math.sin(b)*islandRadius(b,p);
    for(let j=0;j<4;j++){
      const t=(j+.5)/4,mx=x+(u-x)*t,mz=z+(v-z)*t;
      if(!filledCell(p,grid(mx,p),grid(mz,p)))add([x+(u-x)*j/4,z+(v-z)*j/4,x+(u-x)*(j+1)/4,z+(v-z)*(j+1)/4]);
    }
  }
  for(const cell of filledTiles(p)){const [gx,gz]=cell.split(',').map(Number);for(const [dx,dz]of [[-1,0],[1,0],[0,-1],[0,1]]){
    if(filledCell(p,gx+dx,gz+dz))continue;
    const x=world(gx,p)+dx-dz,z=world(gz,p)+dz+dx,u=x+dz*2,v=z-dx*2;
    for(let j=0;j<8;j++){
      const t=(j+.5)/8,mx=x+(u-x)*t+dx*.002,mz=z+(v-z)*t+dz*.002;
      if(Math.hypot(mx,mz)>=islandRadius(Math.atan2(mz,mx),p))add([x+(u-x)*j/8,z+(v-z)*j/8,x+(u-x)*(j+1)/8,z+(v-z)*(j+1)/8]);
    }
  }
  }
  const result={segments,bins};coastCache.set(p,result);return result;
}
export function coastSegments(p:WorldProfile):CoastSegment[] {
  if(isTileWorld(p))return coastData(p).segments;
  return Array.from({length:512},(_,i)=>{const a=i*Math.PI/256,b=(i+1)*Math.PI/256;return [Math.cos(a)*islandRadius(a,p),Math.sin(a)*islandRadius(a,p),Math.cos(b)*islandRadius(b,p),Math.sin(b)*islandRadius(b,p)];});
}
/** Signed distance, capped at eight world units; enough for beach, vegetation and water foam. */
export function shoreDistance(x:number,z:number,p:WorldProfile):number {
  if(!isTileWorld(p))return islandRadius(Math.atan2(z,x),p)-Math.hypot(x,z);
  const c=coastData(p),bx=Math.floor(x/8),bz=Math.floor(z/8);let best=8;
  for(let dx=-1;dx<=1;dx++)for(let dz=-1;dz<=1;dz++)for(const [a,b,u,v]of c.bins.get((bx+dx)+','+(bz+dz))??[]){
    const vx=u-a,vz=v-b,t=Math.max(0,Math.min(1,((x-a)*vx+(z-b)*vz)/(vx*vx+vz*vz)));
    best=Math.min(best,Math.hypot(x-a-vx*t,z-b-vz*t));
  }
  return best*(isLand(x,z,0,p)?1:-1);
}
/** Implicit union used to clip the mesh at the actual water edge. */
export function landField(x:number,z:number,p:WorldProfile):number {
  let d=islandRadius(Math.atan2(z,x),p)-Math.hypot(x,z);
  if(isTileWorld(p)){
    const gx=grid(x,p),gz=grid(z,p);
    for(let dx=-1;dx<=1;dx++)for(let dz=-1;dz<=1;dz++)if(filledCell(p,gx+dx,gz+dz))d=Math.max(d,Math.min(1-Math.abs(x-world(gx+dx,p)),1-Math.abs(z-world(gz+dz,p))));
  }
  return d;
}
export interface Territory {
  id: number;
  name: string;
  x: number;
  z: number;
  width: number;
  height: number;
  cost: number;
}
// The first northern parcel contains the pier, house and chapel. Neighbours share an edge.
export const TERRITORIES: Territory[] = Array.from(
  { length: 12 },
  (_, i) => {
    const col = i % 3,
      row = Math.floor(i / 3);
    return {
      id: i,
      name:
        ['Западный', 'Центральный', 'Восточный'][col] +
        ' участок ' +
        (row + 1),
      x: col * 21,
      z: row * 16,
      width: col === 2 ? 22 : 21,
      height: 16,
      cost: 2500 + row * 1600 + (col === 1 ? 0 : 600),
    };
  },
);
export const START_PARCEL = 1;
export function parcelAt(x: number, z: number) {
  return TERRITORIES.find(
    (p) => x >= p.x && x < p.x + p.width && z >= p.z && z < p.z + p.height,
  );
}
export function adjacentParcel(id: number, owned: number[]) {
  const p = TERRITORIES[id];
  return (
    !!p &&
    owned.some((i) => {
      const q = TERRITORIES[i];
      return (
        q &&
        ((p.z === q.z && Math.abs(p.x - q.x) === 21) ||
          (p.x === q.x && Math.abs(p.z - q.z) === 16))
      );
    })
  );
}
export function parcelRisk(id: number) {
  const p = TERRITORIES[id];
  let wet = 0,
    total = 0;
  for (let x = p.x; x < p.x + p.width; x++)
    for (let z = p.z; z < p.z + p.height; z++) {
      const wx = world(x, 'expanded'),
        wz = world(z, 'expanded');
      if (isLand(wx, wz, 0, 'expanded')) {
        total++;
        if (elevation(wx, wz, 'expanded') < 1.25) wet++;
      }
    }
  return total ? Math.round((wet / total) * 100) : 100;
}
