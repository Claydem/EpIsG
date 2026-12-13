export interface RitualPuzzle {
  version: 1;
  kind: 'rotate' | 'slide';
  size: number;
  motif: number;
  tiles: number[];
  turns: number[];
  budget: number;
  used: number;
  rewind?: number[];
}
/** Scrambling from the solved state provides a constructive proof of solvability. */
export function makeRitualPuzzle(random:()=>number, completed:number, difficulty:string):RitualPuzzle {
  const size=completed>=16?12:completed>=8?10:8, count=size*size;
  const p:RitualPuzzle={version:1,kind:completed%2?'slide':'rotate',size,motif:Math.floor(random()*3),tiles:Array.from({length:count},(_,i)=>i),turns:Array(count).fill(0),budget:0,used:0};
  if(p.kind==='rotate') {
    const indices=[...p.tiles];
    for(let i=count-1;i>0;i--){const j=Math.floor(random()*(i+1));[indices[i],indices[j]]=[indices[j],indices[i]];}
    for(const i of indices.slice(0,Math.min(count,8+Math.floor(random()*5)+completed*2))) {
      p.turns[i]=1+Math.floor(random()*3);p.budget+=4-p.turns[i];
    }
  } else {
    let blank=count-1,previous=-1;p.rewind=[];
    for(let step=0;step<Math.min(120,14+completed*2);step++) {
      const choices=p.tiles.map((_,i)=>i).filter(i=>i!==previous&&adjacent(i,blank,size));
      const next=choices[Math.floor(random()*choices.length)];
      [p.tiles[next],p.tiles[blank]]=[p.tiles[blank],p.tiles[next]];
      p.rewind.unshift(blank);previous=blank;blank=next;p.budget++;
    }
    if(puzzleSolved(p)){const next=blank%size?blank-1:blank+1;[p.tiles[blank],p.tiles[next]]=[p.tiles[next],p.tiles[blank]];p.rewind.unshift(blank);p.budget++;}
  }
  p.budget+=difficulty==='challenging'?4:difficulty==='standard'?10:20;
  return p;
}
export const adjacent=(a:number,b:number,size:number)=>Math.abs(a%size-b%size)+Math.abs(Math.floor(a/size)-Math.floor(b/size))===1;
export const puzzleSolved=(p:RitualPuzzle)=>p.tiles.every((t,i)=>t===i)&&p.turns.every(t=>t===0);
export function puzzleMove(p:RitualPuzzle,index:number) {
  if(!Number.isInteger(index)||index<0||index>=p.tiles.length||p.used>=p.budget||puzzleSolved(p))return false;
  if(p.kind==='rotate')p.turns[index]=(p.turns[index]+1)%4;
  else {
    const blank=p.tiles.indexOf(p.tiles.length-1);
    if(!adjacent(index,blank,p.size))return false;
    [p.tiles[index],p.tiles[blank]]=[p.tiles[blank],p.tiles[index]];
  }
  p.used++;return true;
}
export function validPuzzle(value:unknown):value is RitualPuzzle {
  const p=value as RitualPuzzle;
  return !!p&&(p.rewind===undefined||Array.isArray(p.rewind)&&p.rewind.length<=121&&p.rewind.every(i=>Number.isInteger(i)&&i>=0&&i<p.size*p.size))&&p.version===1&&['rotate','slide'].includes(p.kind)&&[8,10,12].includes(p.size)&&Number.isInteger(p.motif)&&p.motif>=0&&p.motif<3&&Array.isArray(p.tiles)&&p.tiles.length===p.size*p.size&&new Set(p.tiles).size===p.tiles.length&&p.tiles.every(t=>Number.isInteger(t)&&t>=0&&t<p.tiles.length)&&Array.isArray(p.turns)&&p.turns.length===p.tiles.length&&p.turns.every(t=>Number.isInteger(t)&&t>=0&&t<4)&&Number.isInteger(p.budget)&&p.budget>0&&p.budget<=2000&&Number.isInteger(p.used)&&p.used>=0&&p.used<=p.budget;
}
