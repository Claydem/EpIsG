import { TransformNode, MeshBuilder } from './babylon.ts';
import type { Workshop } from './building-models';
import type { BuildingKind } from './content';

export function createStarterModel(w:Workshop,root:TransformNode,kind:BuildingKind,span:number,level:number) {
  if(!['lemonade','ringToss','miniGolf','lookout'].includes(kind))return false;
  const box=(n:string,a:number,b:number,c:number,x:number,y:number,z:number,color:string)=>w.box(n,a,b,c,x,y,z,color,root);
  const cyl=(n:string,d:number,h:number,x:number,y:number,z:number,color:string)=>w.cylinder(n,d,h,x,y,z,color,root);
  const wood='#a17c53',cream='#e6d9b6',green='#55794c',red='#ae6253';
  box('timber-deck',span-.1,.18,span-.1,0,.1,0,wood);
  if(kind==='lemonade') {
    box('lemon-counter',1.48,.82,.72,0,.61,.05,'#cfb34e');
    box('counter-trim',1.54,.08,.76,0,.32,.05,'#9b6e43');
    box('counter-top',1.64,.1,.88,0,1.06,.05,cream);
    for(const x of [-.72,.72]){
      cyl('awning-post',.08,1.86,x,.98,.25,wood);
      const brace=box('awning-brace',.06,.34,.06,x*.82,1.72,.25,wood);brace.rotation.z=x>0?.7:-.7;
    }
    for(let i=0;i<6;i++){
      const aw=box('striped-awning',.29,.09,1.38,-.72+i*.29,1.98,0,i%2?'#f0dc89':cream);
      aw.rotation.x=-.14;
      box('awning-valance',.29,.18,.05,-.72+i*.29,1.8,-.68,i%2?'#f0dc89':cream);
    }
    for(let i=0;i<level+1;i++){cyl('juice-jar',.16,.3,-.45+i*.3,1.24,0,'#dba845');w.sphere('lemon',.13,-.45+i*.3,1.45,0,'#efd75e',root);}
    // Woven citrus basket + subtle gilded chalice pitcher on the lemonade counter
    w.cylinder('citrus-basket',.34,.22,-.62,.36,-.52,'#a67c4e',root,.4,8);
    w.sphere('basket-lemon-1',.12,-.68,.5,-.5,'#efd75e',root);
    w.sphere('basket-lemon-2',.12,-.55,.5,-.55,'#e2be43',root);
    cyl('chalice-pitcher-stem',.06,.18,.52,1.18,-.18,'#dfb667');
    cyl('chalice-pitcher-cup',.18,.18,.52,1.33,-.18,'#dfb667');
    box('menu-board',.62,.56,.06,0,1.52,.3,green);
    for(let i=0;i<3;i++)box('menu-rule',.4,.025,.02,0,1.66-i*.12,.255,cream);
    cyl('menu-pyramid-charm',.14,.14,0,1.86,.3,'#dfb667');
  } else if(kind==='ringToss') {
    box('game-carpet',3.6,.035,3.5,0,.21,0,'#777054');
    box('prize-counter',3.3,.65,.55,0,.6,.95,red);
    for(const x of [-1.5,1.5])cyl('stall-post',.1,2.25,x,1.2,1.35,wood);
    box('prize-sign',3.4,.48,.15,0,2.3,1.35,red);
    for(let i=0;i<3+level;i++){const x=-1.1+i*.48;cyl('target-pin',.07,.38,x,.48,.2,cream);w.sphere('prize-ball',.25,x,1.07,1,'#c7ae65',root);}
    for(let i=0;i<4;i++){const ring=MeshBuilder.CreateTorus('throwing-ring',{diameter:.36,thickness:.045,tessellation:14},w.scene);ring.parent=root;ring.position.set(-.8+i*.5,.28,-1);ring.material=w.mat(i%2?cream:'#d6ab58');}
  } else if(kind==='miniGolf') {
    box('golf-turf',3.6,.08,3.6,0,.23,0,green);
    for(const x of [-1.75,1.75])box('golf-border',.15,.2,3.6,x,.34,0,cream);
    for(const z of [-1.75,1.75])box('golf-border',3.6,.2,.15,0,.34,z,cream);
    for(let i=0;i<level+1;i++){const x=-1+i*.85;cyl('golf-hole',.2,.016,x,.285,1, '#263e2a');cyl('flagpole',.045,1.1,x,.84,1,cream);const flag=box('course-flag',.35,.23,.02,x+.15,1.25,1,red);flag.metadata={flagWave:i};}
    box('course-obstacle',.9,.35,.5,.3,.45,0,wood);
    // Miniature coastal windmill with spinning sails + chiseled basalt obelisk hole marker
    w.cylinder('golf-windmill-body',.56,.92,.3,.72,.02,cream,root,.36,6);
    w.cylinder('golf-windmill-cap',.44,.32,.3,1.3,.02,red,root,0,6);
    const sails = new TransformNode('golf-windmill-sails', w.scene);
    sails.parent = root;
    sails.position.set(.3, .98, -.24);
    sails.metadata = { spinZ: true };
    for (let s = 0; s < 4; s++) {
      const blade = w.box('windmill-blade', .66, .1, .03, 0, 0, 0, wood, sails);
      blade.rotation.z = (s * Math.PI) / 4;
    }
    // Subtle miniature black-stone obelisk marker on the mini-golf green
    w.cylinder('mini-obelisk',.22,.78,1.15,.65,-.75,'#2c2436',root,.05,4);
    w.cylinder('mini-obelisk-tip',.09,.15,1.15,1.1,-.75,'#dfb667',root,0,4);
    w.sphere('golf-ball',.11,-.8,.35,-.9,cream,root);
    if(level>=2){const bridge=box('golf-ramp',.65,.12,1.2,-.8,.37,.1,wood);bridge.rotation.x=-.15;}
  } else {
    for(let i=0;i<7;i++)box('deck-plank',.03,.02,3.7,-1.65+i*.55,.205,0,'#705339');
    for(let i=0;i<5;i++){const x=-1.6+i*.8;cyl('view-post',.09,1,x,.7,1.6,wood);}
    box('view-rail',3.6,.1,.1,0,1.14,1.6,cream);
    // Subtle golden moon-eye medallion on the lookout railing
    const railHalo = MeshBuilder.CreateTorus('lookout-eye-crest',{diameter:.34,thickness:.045,tessellation:16},w.scene);
    railHalo.parent=root;railHalo.position.set(0,1.2,1.67);railHalo.rotation.x=Math.PI/2;railHalo.material=w.mat('#dfb667');
    w.sphere('lookout-eye-core',.11,0,1.2,1.69,'#2c2436',root);
    for(let i=0;i<level;i++){const x=-.9+i*.85;cyl('telescope-stand',.1,.9,x,.7,.55,'#48686e');const t=cyl('telescope',.2,.75,x,1.25,.55,'#48686e');t.rotation.x=1.15;t.metadata={pan:i};}
    box('view-bench',2,.14,.42,0,.55,-.8,wood);for(const x of [-.75,.75])box('bench-foot',.12,.4,.36,x,.32,-.8,'#4a554a');
    // Shaded timber pergola frame over the lookout bench
    for(const x of [-1.25,1.25]){cyl('lookout-pergola-post',.09,2.1,x,1.15,-1.25,wood);}
    box('lookout-pergola-beam',2.8,.12,.14,0,2.2,-1.25,wood);
    for(let i=0;i<5;i++)box('lookout-pergola-slat',.09,.07,.8,-1.1+i*.55,2.28,-1.05,'#87633e');
  }
  if(level>1){cyl('planter',.34,.4,span/2-.35,.4,-span/2+.35,cream);w.sphere('planter-shrub',.55,span/2-.35,.76,-span/2+.35,green,root);}
  return true;
}

export function createEntranceFence(w:Workshop,parent:TransformNode) {
  const root=new TransformNode('private-compound',w.scene);root.parent=parent;root.metadata={keepDecor:true};
  const side=2.8,iron='#394a49',wood='#73694c';
  for(let i=0;i<=6;i++)for(const edge of [-1,1]){
    const p=-side+i*side/3;
    w.box('privacy-picket',.22,1.4,.09,p,.75,edge*side,wood,root);
    w.box('privacy-picket',.09,1.4,.22,edge*side,.75,p,wood,root);
  }
  for(const edge of [-1,1])for(const y of [.4,1.2]){
    w.box('compound-rail',5.8,.1,.12,0,y,edge*side,iron,root);
    w.box('compound-rail',.12,.1,5.8,edge*side,y,0,iron,root);
  }
  w.box('locked-service-gate',1.25,1.6,.13,0,.85,-side-.025,iron,root);
  w.box('private-sign',.75,.34,.03,0,1.03,-side-.11,'#c5b68d',root);
  w.box('sign-bar',.5,.05,.025,0,1.03,-side-.135,iron,root);
}
