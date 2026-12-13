import {landCells,world,shoreDistance,type WorldProfile} from './world.ts';

export function natureSeed(x:number,z:number,salt:number){
  let n=(Math.imul(x,73856093)^Math.imul(z,19349663)^salt)>>>0;
  n=Math.imul(n^(n>>>16),2246822507);return (n^(n>>>13))>>>0;
}
/** Spatial seeds keep existing inland plants in place when the island grows. */
export function natureSpots(profile:WorldProfile,kind:'tree'|'bush'){
  const result:{x:number;z:number;seed:number}[]=[],tree=kind==='tree',limit=tree?900:250;
  for(const [gx,gz]of landCells(profile)){
    const seed=natureSeed(gx,gz,tree?451:927);
    if(seed/4294967296>(tree?.32:.09))continue;
    const x=world(gx,profile)+(natureSeed(gx,gz,19)/4294967296-.5)*.8;
    const z=world(gz,profile)+(natureSeed(gx,gz,71)/4294967296-.5)*.8;
    if(shoreDistance(x,z,profile)<2||(x>-12&&x<9&&z>-21&&z<8)||(tree&&Math.hypot(x+16,z-10)<6))continue;
    result.push({x,z,seed});if(result.length>=limit)break;
  }
  return result;
}
