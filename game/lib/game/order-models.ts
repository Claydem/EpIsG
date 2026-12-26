import {TransformNode,Mesh,type ShadowGenerator} from './babylon.ts';
import type {Workshop} from './building-models';
import type {GameState} from './simulation';
import {buildingCenter} from './transport';
import {CATALOG,world,grid} from './content';
import {VIP_PROFILES} from './order';
import {quartersSlots,roomCapacity} from './community-layout';
import {landCells, type WorldProfile} from './world';
import {roomPortal,roomContains} from './expansion';
type Actor={root:TransformNode;body:TransformNode;limbs:Mesh[];route:[number,number][];goal:string;lastTick:number;walking:boolean;initialized:boolean;transit:number;phase:number;activity:string};
const skinColors=['#ffe9da','#ffefe4','#fce3d1','#ffe9da','#fde7d7','#ffede1','#fae1ce','#fee8d8'];
const hairColors=['#634634','#b89660','#4a372a','#634634'];
/** Sculpted humanoid proportions with fair European tones and ceremonial robes; masks sit cleanly over a human face. */
export class OrderModels {
 private actors=new Map<string,Actor>();
 private state:GameState|undefined;
 private floorRevision=-1;
 private floorProfile?:WorldProfile;
 private chamberCount=-1;
 private openFloor=new Set<string>();
 private floorBuildings:GameState['buildings']|undefined;
 private floors=new Set<string>();
 private liftLinks=new Map<string,[number,number][]>();
 private underground=false;
 constructor(private w:Workshop,private shadows:ShadowGenerator,public profile:WorldProfile='legacy'){}
 private create(key:string,robe:string,meta:object,ordinary=false,appearance={color:0,isDwarf:false}) {
  const w=this.w,root=new TransformNode('order-'+key,w.scene),body=new TransformNode('robed-body',w.scene);body.parent=root;
  root.scaling.setAll(0.52);
  const idx=Math.abs(Math.floor(appearance.color))%4;
  const short=appearance.isDwarf,skin=skinColors[idx+(short?4:0)],hair=hairColors[idx],leg=short?.42:.68,hip=leg+.08,head=hip+.77;
  const limbs:Mesh[]=[];
  for(const side of [-1,1]){
   const boot=w.box('human-boot',.19,.18,.32,side*.14,.09,.05,'#211f24',root);
   const limb=w.cylinder('human-leg',.145,leg,side*.14,leg/2+.08,0,robe,root,.18,12);limbs.push(limb);
   w.cylinder('robe-sleeve',.155,.48,side*.28,hip+.26,0,robe,body,.22,12).rotation.z=side*.12;
   w.cylinder('robe-cuff',.162,.055,side*.31,hip+.06,0,'#9a8255',body,.158,12).rotation.z=side*.12;
   w.sphere('human-hand',.145,side*.32,hip-.02,.02,skin,body);
   boot.isPickable=true;
  }
  w.cylinder('robe-skirt',short?.70:.65,hip*.58,0,hip*.73,0,robe,body,.44,12);
  w.cylinder('robe-hem',short?.715:.665,.045,0,hip*.45,0,'#9a8255',body,short?.705:.655,12);
  w.cylinder('human-torso',.46,.58,0,hip+.28,0,robe,body,short?.62:.54,12).scaling.z=.68;
  w.cylinder('robe-mantle',.60,.18,0,hip+.51,0,robe,body,.36,12).scaling.z=.72;
  w.box('robe-sash',.48,.065,.35,0,hip+.04,0,'#9a8255',body);
  w.cylinder('human-neck',.13,.16,0,head-.22,0,skin,body,.125,10);
  w.sphere('human-head',.40,0,head,0,skin,body).scaling.set(.86,1.06,.86);
  w.sphere('hair',.42,0,head+.09,-.025,hair,body).scaling.set(.9,.65,.85);
  if(idx===1)w.sphere('long-hair',.41,0,head-.1,-.12,hair,body).scaling.set(1,1.3,.5);
  for(const side of [-1,1]){
   w.sphere('human-eye',.040,side*.072,head+.025,.166,'#17191a',body);
   if(ordinary)w.box('human-brow',.068,.016,.020,side*.072,head+.066,.168,hair,body);
  }
  w.sphere('human-nose',.058,0,head-.015,.182,skin,body);
  if(ordinary)w.box('human-mouth',.068,.018,.020,0,head-.085,.162,'#b87c74',body);
  if(!ordinary){
   w.sphere('hood-back',.48,0,head+.03,-.09,robe,body).scaling.set(1.04,1.2,.84);
   for(const side of [-1,1]){
    w.sphere('owl-mask',.22,side*.088,head+.026,.19,'#d4ccb4',body).scaling.set(1,1.08,.24);
    w.box('owl-brow',.12,.028,.038,side*.095,head+.09,.21,'#a99164',body).rotation.z=-side*.26;
    w.sphere('mask-eye-opening',.072,side*.078,head+.03,.218,'#1c1b22',body).scaling.z=.3;
    const tuft=w.cylinder('owl-tuft',.085,.18,side*.15,head+.21,.16,'#d4ccb4',body,0,6);
    tuft.rotation.z=-side*.35;
   }
   const beak=w.cylinder('mask-nose',.072,.145,0,head-.042,.238,'#c4a562',body,0,4);beak.rotation.z=Math.PI;
   w.sphere('order-medallion',.125,0,hip+.38,.195,'#d4b264',body).scaling.z=.26;
  }
  const groups=new Map<unknown,Mesh[]>();
  for(const m of body.getChildMeshes())if(m instanceof Mesh){const group=groups.get(m.material)??[];group.push(m);groups.set(m.material,group);}
  for(const meshes of groups.values())if(meshes.length>1){const merged=Mesh.MergeMeshes(meshes,true,true);if(merged)merged.parent=body;}
  for(const m of root.getChildMeshes()){m.metadata=meta;m.isPickable=true;this.shadows.addShadowCaster(m);}
  const a:Actor={root,body,limbs,route:[],goal:'',lastTick:0,walking:false,initialized:false,transit:0,phase:this.actors.size*1.3,activity:'idle'};this.actors.set(key,a);return a;
 }
 private move(a:Actor,x:number,z:number,y:number,tick:number,floors:Set<string>){
  const key=(x:number,z:number)=>x+','+z,goal=key(x,z),dt=Math.min(.5,Math.max(0,(tick-a.lastTick)/10));a.lastTick=tick;
  if(!a.initialized){a.root.position.set(x,y,z);a.initialized=true;}
  if(a.goal!==goal){
   a.goal=goal;a.route=[];a.transit=0;
   const start:[number,number]=[grid(a.root.position.x,this.profile),grid(a.root.position.z,this.profile)],end:[number,number]=[grid(x,this.profile),grid(z,this.profile)];
   // Moving a room also moves its occupants; do not leave actors at the discarded footprint.
   if(!floors.has(key(...start))){a.root.position.set(x,y,z);start[0]=end[0];start[1]=end[1];}
   const chambers=this.state?.challenge?.dungeon.rooms ?? [];
   const fromRoom=chambers.find(r=>roomContains(r,...start));
   const toRoom=chambers.find(r=>roomContains(r,...end));
   const arrival=toRoom?roomPortal(toRoom):this.state?.buildings.find(b=>['entrance','sealedEntrance'].includes(b.kind));
   const liftGoal=Array.isArray(arrival)?key(...arrival):arrival?key(arrival.x,arrival.z):null;
   const q=[start],came=new Map<string,[number,number]|null>([[key(...start),null]]);
   for(let i=0;i<q.length;i++){
    const at=q[i];if(key(...at)===key(...end))break;
    for(const [dx,dz]of [[1,0],[-1,0],[0,1],[0,-1]]){const n:[number,number]=[at[0]+dx,at[1]+dz],k=key(...n);if(floors.has(k)&&!came.has(k)){came.set(k,at);q.push(n);}}
    if (fromRoom !== toRoom) for(const n of this.liftLinks.get(key(...at))??[])if(key(...n)===liftGoal && !came.has(key(...n))){came.set(key(...n),at);q.push(n);}
   }
   if(came.has(key(...end))){let at:[number,number]|null=end;while(at&&key(...at)!==key(...start)){a.route.unshift([world(at[0],this.profile),world(at[1],this.profile)]);at=came.get(key(...at))??null;}a.route.push([x,z]);}
  }
  a.walking=a.route.length>0;
  const next=a.route[0];
  if(next){
   const dx=next[0]-a.root.position.x,dz=next[1]-a.root.position.z,d=Math.hypot(dx,dz),step=Math.min(d,dt*1.5);
   if(d>8){
    // Non-adjacent graph edges are lift rides, never walks across the empty room coordinates.
    a.transit=(a.transit||.8)-dt;
    if(a.transit<=0){a.root.position.x=next[0];a.root.position.z=next[1];a.route.shift();a.transit=0;}
   }else{if(d>.01){a.root.position.x+=dx/d*step;a.root.position.z+=dz/d*step;a.root.rotation.y=Math.atan2(dx,dz);}if(d<=step+.02)a.route.shift();}
  }
  a.root.position.y=y;
  a.limbs.forEach((leg,i)=>{leg.rotation.x=a.walking?Math.sin(tick*.17+i*Math.PI)*.25:0;});
 }
 sync(s:GameState,underground:boolean,visible:(b:GameState['buildings'][number])=>boolean=()=>true){
  this.underground=underground;
  if(this.state!==s){this.dispose();this.state=s;this.floorRevision=-1;this.floorBuildings=undefined;this.floorProfile=undefined;}
  const alive=new Set<string>(),buildings=new Map(s.buildings.map(b=>[b.id,b]));
  if(this.floorRevision!==s.revision||this.floorBuildings!==s.buildings){
   const chambers = s.challenge?.dungeon.rooms ?? [];
   if (this.floorProfile !== this.profile || this.chamberCount !== chambers.length) {
    this.floorProfile = this.profile;
    this.chamberCount = chambers.length;
    this.openFloor = new Set(landCells(this.profile).map(cell => cell.join(',')));
    for (const room of chambers)
     for (let x = room.x; x < room.x + room.size; x++)
      for (let z = room.z; z < room.z + room.size; z++) this.openFloor.add(x + ',' + z);
   }
   this.floors=new Set(this.openFloor);this.floorRevision=s.revision;this.floorBuildings=s.buildings;
   for(const b of s.buildings.filter(b=>b.layer==='underground'||['entrance','sealedEntrance'].includes(b.kind)))for(let x=b.x;x<b.x+CATALOG[b.kind].size;x++)for(let z=b.z;z<b.z+CATALOG[b.kind].size;z++)this.floors.add(x+','+z);
   const entry=s.buildings.find(b=>['entrance','sealedEntrance'].includes(b.kind));
   const lifts:[number,number][]=(s.challenge?.dungeon.rooms??[]).map(roomPortal);
   if(entry)lifts.push([entry.x,entry.z]);
   this.liftLinks.clear();
   for(const lift of lifts){const key=lift.join(',');this.floors.add(key);this.liftLinks.set(key,lifts.filter(p=>p!==lift));}
   for(const actor of this.actors.values())actor.goal='';
  }
  const floors=this.floors;
  const rooms=s.buildings.filter(b=>['hall','library','statue'].includes(b.kind));
  const hall=rooms.find(b=>b.kind==='hall');
  if(hall)s.vip.filter(v=>v.status==='member').forEach((v,i)=>{
   const key='vip-'+v.id;alive.add(key);const a=this.actors.get(key)??this.create(key,VIP_PROFILES[v.id].robe,{orderVip:v.id},false,{color:i,isDwarf:false});
   a.activity='vip';
   const hallRoom=s.challenge?.dungeon.rooms.find(r=>roomContains(r,hall.x,hall.z));
   const candidates=rooms.filter(b=>hallRoom?roomContains(hallRoom,b.x,b.z):b.x<8192),dest=candidates[(Math.floor(s.tick/200)+i)%candidates.length]??hall,p=buildingCenter(dest,this.profile);
   this.move(a,p.x+(i?.5:-.5),p.z-.4,.88,s.tick,floors);a.root.setEnabled(underground&&!a.transit&&visible({...dest,x:grid(a.root.position.x,this.profile),z:grid(a.root.position.z,this.profile)}));a.body.rotation.x=Math.sin(s.tick*.02+i)*.018;
  });
  const counts=new Map<number,number>();
  for(const f of s.order.followers){
   const dest=buildings.get(f.life?.workplaceId??f.statueId)??buildings.get(f.statueId);if(!dest)continue;
   const key='follower-'+f.id;alive.add(key);const index=counts.get(dest.id)??0;counts.set(dest.id,index+1);
   const a=this.actors.get(key)??this.create(key,['#30343e','#3b2838','#293931'][f.id%3],{orderFollower:f.id,statueGroup:f.statueId},true,f.appearance??{color:f.id%3,isDwarf:false});
   a.activity=f.life?.activity??'praying';
   const center=buildingCenter(dest,this.profile),angle=dest.rotation*Math.PI/2,bed=dest.kind==='quarters'?quartersSlots(roomCapacity(dest))[index]:undefined,dx=bed?.x??((index%3)-1)*.91,dz=bed?.z??(-1.37+Math.floor(index/3)*.55);
   this.move(a,center.x+dx*Math.cos(angle)+dz*Math.sin(angle),center.z+dz*Math.cos(angle)-dx*Math.sin(angle),bed?.lift ? .99+bed.lift : .88,s.tick,floors);
   a.root.setEnabled(underground&&!a.transit&&visible({...dest,x:grid(a.root.position.x,this.profile),z:grid(a.root.position.z,this.profile)}));
   a.body.rotation.x=a.walking?0:a.activity==='praying'?.2+(Math.sin(s.tick*.025+f.id)+1)*.2:a.activity==='resting'?.35:0;
   if(!a.walking)a.root.rotation.y=angle;
  }
  for(const [key,a]of this.actors)if(!alive.has(key)){for(const m of a.root.getChildMeshes())this.shadows.removeShadowCaster(m);a.root.dispose();this.actors.delete(key);}
 }
 animate(dt:number,paused:boolean){
  if(!this.underground||paused)return;
  for(const a of this.actors.values()){
   if(!a.root.isEnabled())continue;
   a.phase+=dt*(a.walking?7.5:2.2);
   if(a.walking){
    const s=Math.sin(a.phase);
    a.limbs.forEach((leg,i)=>{leg.rotation.x=(i? -s : s)*.32;});
    a.body.rotation.z=s*.045;
    a.body.position.y=Math.abs(Math.cos(a.phase))*.035;
   }else{
    a.body.position.y=0;
    a.body.rotation.z=Math.sin(a.phase*.6)*.025;
    if(a.activity==='praying')a.body.rotation.x=.22+(Math.sin(a.phase*.9)+1)*.18;
    else if(a.activity==='vip')a.body.rotation.x=Math.sin(a.phase*.7)*.035;
   }
  }
 }
 dispose(){for(const a of this.actors.values()){for(const m of a.root.getChildMeshes())this.shadows.removeShadowCaster(m);a.root.dispose();}this.actors.clear();}
}
