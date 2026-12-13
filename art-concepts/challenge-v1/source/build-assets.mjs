import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  NullEngine, Scene, SceneSerializer, MeshBuilder, Mesh, TransformNode,
  StandardMaterial, Color3, VertexData, Quaternion, Vector3, Animation,
} from '../../../game/node_modules/@babylonjs/core/index.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.join(root, 'models');
fs.mkdirSync(out, { recursive: true });
const engine = new NullEngine();
const catalogue = [];
let scene, base, materials, clips;
const palette = { cream:'#eee3cc', blue:'#376a8b', teal:'#397f80', terracotta:'#b96842', wood:'#79563e', iron:'#34434a', stone:'#87928e', gold:'#ae9054', dark:'#262934', purple:'#665379' };
function group(name, x=0,y=0,z=0, parent=base) {
  const n = new TransformNode(name, scene); n.position.set(x,y,z); n.parent=parent; return n;
}
function mat(hex) {
  if (!materials.has(hex)) { const m=new StandardMaterial(hex,scene); m.diffuseColor=Color3.FromHexString(hex); m.specularColor.set(.035,.035,.035); materials.set(hex,m); }
  return materials.get(hex);
}
function part(mesh,x,y,z,c,parent=base) { mesh.position.set(x,y,z); mesh.material=mat(c); mesh.parent=parent; return mesh; }
function box(name,w,h,d,x,y,z,c,parent=base) { return part(MeshBuilder.CreateBox(name,{width:w,height:h,depth:d},scene),x,y,z,c,parent); }
function cyl(name,d,h,x,y,z,c,top=d,sides=12,parent=base) { return part(MeshBuilder.CreateCylinder(name,{diameter:d,diameterTop:top,height:h,tessellation:sides},scene),x,y,z,c,parent); }
function ball(name,s,x,y,z,c,parent=base,scale=[1,1,1]) { const m=part(MeshBuilder.CreateSphere(name,{diameter:s,segments:8},scene),x,y,z,c,parent);m.scaling.set(...scale);return m; }
function beam(name,from,to,d,c,parent=base) { const a=new Vector3(...from), b=new Vector3(...to), v=b.subtract(a); const m=cyl(name,d,v.length(),...(a.add(b).scale(.5).asArray()),c,d,8,parent); m.rotationQuaternion=Quaternion.FromUnitVectorsToRef(Vector3.Up(),v.normalize(),new Quaternion()); return m; }
function foundation(w=4,d=4) { box('foundation',w,.18,d,0,.09,0,'#8d9086'); }
function roof(w,d,y,color=palette.terracotta) {
  const rise=.62, slope=Math.atan2(rise,d/2), length=Math.hypot(d/2,rise);
  for(const side of [-1,1]) {
    const slab=box('pitched-roof',w+.25,.12,length+.15,0,y+rise/2,side*d/4,color); slab.rotation.x=side*slope;
    for(let i=0;i<8;i++) {const seam=box('roof-rib',.055,.06,length+.18,-w/2+i*w/7,y+rise/2+.085,side*d/4,color);seam.rotation.x=side*slope;}
  }
  const ridge=cyl('roof-ridge',.15,w+.35,0,y+rise+.06,0,color);ridge.rotation.z=Math.PI/2;
}
function windowAt(x,y,z,w=.5,h=.7,parent=base) {
  box('window-frame',w+.13,h+.13,.08,x,y,z,palette.cream,parent);
  box('window-glass',w,h,.095,x,y,z+.04,'#345b6c',parent);
  box('window-mullion',.055,h,.035,x,y,z+.1,palette.wood,parent);
}
function palm(x,z,h=2.6) {
  cyl('palm-trunk',.16,h,x,h/2+.18,z,'#866a45',.12,8);
  for(let i=0;i<6;i++){ const a=i*Math.PI/3; const leaf=ball('palm-frond',1,x+Math.cos(a)*.52,h+.18,z+Math.sin(a)*.52,'#517353',base,[1.45,.12,.4]);leaf.rotation.y=-a;leaf.rotation.z=.2; }
}
function ladder(x,z,y,h=1.7) {for(const side of [-1,1])cyl('ladder-rail',.065,h,x+side*.24,y+h/2,z,palette.iron);for(let i=0;i<6;i++)box('ladder-rung',.5,.055,.07,x,y+.13+i*h/6,z,palette.iron);}
function signIcon(x,y,z,type='paper') {
  box('sign-plaque',.85,.63,.08,x,y,z,palette.cream);
  if(type==='paper') for(let i=0;i<3;i++)box('paper-line',.5-i*.08,.035,.035,x,y+.15-i*.14,z+.065,palette.iron);
  if(type==='waves') for(let i=0;i<3;i++)box('wave-bar',.48,.035,.03,x,y+.16-i*.15,z+.07,palette.teal);
}
function room(w=3,d=2.6,color=palette.cream,roofColor=palette.terracotta) {
  box('walls',w,1.9,d,0,1.12,0,color); roof(w+.2,d+.2,2.13,roofColor);
  box('door-frame',.75,1.45,.11,0,.9,d/2+.025,palette.wood);
  box('door',.56,1.28,.12,0,.9,d/2+.09,palette.blue);
  ball('door-knob',.06,.19,.9,d/2+.18,palette.gold);
  for(const x of [-w*.31,w*.31])windowAt(x,1.28,d/2+.04);
}

const journalists = [
  {id:'journalist-01',name:'Леон Рид',en:'Leon Reed',skin:'#c19a78',hair:'#49382d',coat:'#b49a74',pants:'#303e51',kind:'trench',accessory:'camera'},
  {id:'journalist-02',name:'Нина Вольт',en:'Nina Volt',skin:'#d3a286',hair:'#8a4730',coat:'#367d80',pants:'#885d49',kind:'bob',accessory:'notebook'},
  {id:'journalist-03',name:'Виктор Грей',en:'Victor Grey',skin:'#c5a28b',hair:'#b5b5ae',coat:'#33475d',pants:'#646873',kind:'beard',accessory:'microphone'},
  {id:'journalist-04',name:'Ада Брукс',en:'Ada Brooks',skin:'#976849',hair:'#332d29',coat:'#677455',pants:'#414747',kind:'curly',accessory:'camera'},
  {id:'journalist-05',name:'Игорь Стилл',en:'Igor Still',skin:'#c6a086',hair:'#9e6236',coat:'#ac8b47',pants:'#34414a',kind:'cap',accessory:'video'},
  {id:'journalist-06',name:'Вера Кросс',en:'Vera Cross',skin:'#ccaa95',hair:'#ccc9bf',coat:'#793e4e',pants:'#343540',kind:'whitebob',accessory:'portfolio'},
];
function character(p) {
  const torso=group('torso',0,.92,0);
  const jacket=MeshBuilder.CreateLathe('tailored-jacket',{shape:[new Vector3(.235,0,0),new Vector3(.215,.13,0),new Vector3(.23,.32,0),new Vector3(.267,.43,0),new Vector3(.215,.49,0),new Vector3(.105,.535,0)],tessellation:16,cap:Mesh.CAP_ALL},scene);
  part(jacket,0,0,0,p.coat,torso);jacket.scaling.z=.82;
  box('shirt-inset',.16,.35,.045,0,.33,.237,palette.cream,torso);
  if(['trench','beard'].includes(p.kind)) box('tie',.055,.31,.047,0,.31,.267,p.kind==='beard'?palette.gold:'#283b52',torso);
  for(const side of [-1,1]) { const lapel=box('lapel',.095,.27,.05,side*.1,.36,.25,p.coat,torso);lapel.rotation.z=side*.2; }
  for(let i=0;i<3;i++)ball('jacket-button',.035,.08,.21-i*.07,.263,palette.gold,torso);
  if(p.kind==='trench') {
    cyl('coat-tail',.52,.42,0,-.13,0,p.coat,.45,10,torso);
    box('coat-belt',.49,.055,.31,0,.06,.025,'#8c765b',torso);
  }
  if(p.kind==='whitebob') {cyl('skirt',.56,.56,0,.57,0,p.pants,.37,12);box('scarf',.11,.32,.055,-.075,.29,.28,palette.cream,torso);}
  const head=group('head',0,.58,0,torso);
  cyl('neck',.14,.15,0,-.02,0,p.skin,.14,10,head);
  ball('face',.31,0,.18,0,p.skin,head,[.91,1.16,.91]);
  ball('nose',.064,0,.17,.147,p.skin,head,[.8,.85,1.25]);
  for(const side of [-1,1]) {ball('ear',.08,side*.147,.16,0,p.skin,head,[.45,.85,.7]);ball('eye',.032,side*.061,.208,.132,'#282c2c',head,[1,.75,.45]); const brow=box('eyebrow',.066,.017,.02,side*.06,.253,.13,p.hair,head);brow.rotation.z=side*.12;}
  box('mouth',.055,.012,.014,0,.095,.138,'#845a4c',head);
  ball('hair-cap',.32,0,.28,-.018,p.hair,head,[.99,.62,.96]);
  if(['trench','beard'].includes(p.kind)) {const quiff=ball('swept-hair',.21,-.045,.341,.02,p.hair,head,[1.14,.58,.95]);quiff.rotation.z=-.24;for(const side of [-1,1])ball('temple-hair',.12,side*.126,.23,-.054,p.hair,head,[.4,1.25,.8]);}
  if(['bob','whitebob'].includes(p.kind))for(const side of [-1,1])ball('bob-hair',.21,side*.108,.16,-.04,p.hair,head,[.6,1.26,.95]);
  if(p.kind==='curly')for(let i=0;i<9;i++){const a=i*2.4;ball('hair-curl',.12,Math.sin(a)*.115,.27+(i%3)*.025,Math.cos(a)*.105,p.hair,head);}
  if(['beard','cap'].includes(p.kind))ball('beard',.22,0,.07,.077,p.hair,head,[.95,.66,.65]);
  if(p.kind==='cap') {ball('cap-crown',.34,0,.31,0,'#37434a',head,[1,.5,1]);box('cap-brim',.31,.035,.2,0,.32,.16,'#37434a',head); for(const side of [-1,1])ball('headphone',.09,side*.14,-.015,0,'#252b30',head);}
  const limbs=[];
  for(const side of [-1,1]) {
    const arm=group(side<0?'arm.L':'arm.R',side*.285,.42,0,torso);
    ball('rounded-shoulder',.21,0,-.028,0,p.coat,arm,[1,1,.91]);
    cyl('sleeve',.16,.29,0,-.14,0,p.coat,.2,10,arm);
    const forearm=group('forearm',0,-.27,0,arm);
    cyl('forearm',.115,.24,0,-.1,0,p.kind==='bob'?p.skin:p.coat,.15,10,forearm);
    ball('hand',.12,0,-.265,.012,p.skin,forearm,[.85,1.12,.75]);
    const leg=group(side<0?'leg.L':'leg.R',side*.115,.93,0);
    cyl('trouser-leg',.175,.75,0,-.385,0,p.pants,.2,10,leg);
    box('shoe-sole',.18,.035,.3,0,-.84,.075,'#292d2e',leg);
    ball('rounded-shoe',.195,0,-.79,.075,'#514237',leg,[.88,.52,1.46]);
    limbs.push({arm,leg,side});
  }
  if(p.accessory==='camera') {
    box('camera-body',.25,.15,.12,.015,.04,.32,p.kind==='curly'?palette.gold:'#353b3c',torso);
    const lens=cyl('camera-lens',.115,.095,.015,.04,.423,'#1d252b',.11,16,torso);lens.rotation.x=Math.PI/2;
    ball('lens-glass',.083,.015,.04,.475,'#44747d',torso,[1,1,.17]);
    for(const side of [-1,1])beam('camera-strap',[side*.12,.5,.15],[side*.105,.09,.32],.023,palette.wood,torso);
    box('shoulder-bag',.23,.3,.14,-.36,-.07,-.04,palette.wood,torso);
  } else if(p.accessory==='notebook') {
    box('red-notebook',.22,.31,.055,-.33,-.01,.18,'#9e443e',torso);
    box('notebook-pages',.19,.27,.059,-.33,-.01,.182,palette.cream,torso);
    beam('pencil',[.31,.06,.2],[.36,.26,.2],.022,palette.gold,torso);
  } else if(p.accessory==='microphone') {
    const stick=cyl('microphone',.045,.24,.32,.12,.23,palette.iron,.045,10,torso); stick.rotation.x=-.25;
    ball('microphone-foam',.105,.32,.27,.26,'#252b30',torso);
    box('folder',.23,.3,.045,-.35,-.1,.08,'#917954',torso);
  } else if(p.accessory==='video') {
    box('video-camera',.16,.17,.37,.33,.47,.1,'#303b42',torso);
    const lens=cyl('video-lens',.13,.1,.33,.47,.33,'#222b31',.13,12,torso);lens.rotation.x=Math.PI/2;
    box('camera-handle',.035,.09,.18,.33,.6,.1,'#687373',torso);
  } else box('portfolio',.3,.4,.085,-.36,-.14,.04,palette.wood,torso);
  const times=[0,.25,.5,.75,1];
  const walk=[];
  for(const {arm,leg,side} of limbs) for(const [node,amp] of [[arm,-.35],[leg,.4]])walk.push({node,times,rotations:times.map(t=>[Math.sin(t*Math.PI*2)*amp*side,0,0])});
  const inspect=[{node:head,times:[0,1,2],rotations:[[0,-.16,0],[.16,.12,0],[0,-.16,0]]},{node:limbs[1].arm,times:[0,1,2],rotations:[[-.6,0,-.08],[-.85,0,-.08],[-.6,0,-.08]]}];
  clips=[{name:'walk',tracks:walk},{name:'inspect',tracks:inspect}];
  for(const tr of walk){const a=new Animation('walk', 'rotation',30,Animation.ANIMATIONTYPE_VECTOR3,Animation.ANIMATIONLOOPMODE_CYCLE);a.setKeys(tr.times.map((t,i)=>({frame:t*30,value:new Vector3(...tr.rotations[i])})));tr.node.animations.push(a);}
}

function cafe(level) {
  foundation(); room(2.75,2.25);
  for(let i=0;i<7;i++){const awn=box('striped-awning',.42,.08,1.1,-1.27+i*.423,1.85,1.55,i%2?palette.cream:palette.blue);awn.rotation.x=.17;}
  for(const side of [-1,1]){cyl('awning-pole',.06,1.68,side*1.45,1.02,1.91,palette.iron);cyl('cafe-table',.58,.065,side*.9,.8,1.63,palette.wood);cyl('table-leg',.08,.6,side*.9,.48,1.63,palette.iron);}
  if(level>=2){box('side-service-counter',.75,.85,1.2,-1.5,.61,0,palette.wood);for(let i=0;i<3;i++)box('counter-tray',.17,.05,.28,-1.5,.99,-.36+i*.33,palette.cream);}
  if(level>=3){for(const x of [-1.38,1.38]){box('storm-shutter',.14,1.1,2.24,x,1.35,0,palette.blue);cyl('brass-trim',.06,1.9,x,1.18,1.3,palette.gold);}box('roof-vent',.45,.36,.55,.9,2.61,0,palette.iron);}
}
function generator(level) {
  foundation();box('concrete-plinth',2.9,.26,2.3,0,.3,0,'#b0b0a1');box('diesel-generator',2.45,1.2,1.65,0,1.02,0,'#647764');
  for(let i=0;i<7;i++)box('cooling-slat',.035,.72,.045,-.81+i*.16,1.06,.85,palette.dark);
  box('control-panel',.51,.58,.07,.83,1.08,.88,palette.iron);for(let i=0;i<3;i++)ball('status-lamp',.075,.73+i*.1,1.2,.93,i===0?'#94a58a':'#b38d5c');
  cyl('exhaust',.16,1.48,-.9,1.9,-.55,palette.iron,.16,12);cyl('exhaust-cap',.26,.09,-.9,2.68,-.55,palette.iron);
  for(const side of [-1,1])box('lifting-rail',2.6,.08,.08,0,1.68,side*.62,palette.iron);
  if(level>=2){box('battery-bank',.68,1.1,1.6,1.51,.83,0,palette.blue);for(let i=0;i<3;i++)box('battery-seam',.7,.045,1.62,1.51,.59+i*.29,0,palette.iron);}
  if(level>=3){for(const x of [-1.65,1.65])for(const z of [-1.35,1.35])cyl('storm-frame',.1,2.2,x,1.3,z,palette.iron);roof(3.65,3,2.4,palette.blue);}
}
function curvedStone(name,points,radius,color) {
  const m=MeshBuilder.CreateTube(name,{path:points.map(p=>new Vector3(...p)),radiusFunction:i=>radius*(1-i/(points.length-1)*.85),tessellation:8,cap:Mesh.CAP_ALL},scene);
  return part(m,0,0,0,color);
}
function stoneFin(name,outline,thickness,color) {
  const positions=[...outline.map(p=>[p[0],p[1],p[2]-thickness/2]).flat(),...outline.map(p=>[p[0],p[1],p[2]+thickness/2]).flat()],n=outline.length,indices=[];
  for(let i=1;i<n-1;i++)indices.push(0,i+1,i,n,n+i,n+i+1);
  for(let i=0;i<n;i++){const j=(i+1)%n;indices.push(i,j,n+i,j,n+j,n+i);}
  const normals=[];VertexData.ComputeNormals(positions,indices,normals);const v=new VertexData();v.positions=positions;v.indices=indices;v.normals=normals;
  const m=new Mesh(name,scene);v.applyToMesh(m);return part(m,0,0,0,color);
}
function deity(type,level=1) {
  foundation(3.6,3.6);box('pedestal-bottom',2.25,.3,2.05,0,.33,0,'#6b756f');box('pedestal',1.9,.5,1.7,0,.73,0,'#839086');
  const stone=type==='moloch'?'#5e5146':type==='dagon'?'#486d70':'#617e71';
  if(type==='cthulhu') {
    box('low-throne',1.3,.5,1.05,0,1.1,-.15,stone);
    ball('hunched-torso',1.13,0,1.88,-.11,stone,base,[1,1.12,.67]);
    ball('octopoid-cranium',.94,0,2.73,.05,stone,base,[.91,1.12,.81]);
    for(const side of [-1,1]){
      ball('heavy-brow',.34,side*.22,2.72,.39,stone,base,[1,.37,.8]);
      ball('deep-eye',.1,side*.22,2.69,.43,'#27372f',base,[1,.55,.4]);
      ball('bent-knee',.49,side*.43,1.42,.48,stone,base,[.78,1,.96]);
      beam('stone-shin',[side*.43,1.4,.5],[side*.44,1.01,.7],.25,stone);
      ball('clawed-foot',.34,side*.44,1.02,.77,stone,base,[1,.45,1.42]);
      beam('upper-arm',[side*.46,2.15,-.02],[side*.66,1.77,.13],.26,stone);
      beam('forearm',[side*.66,1.77,.13],[side*.47,1.51,.51],.22,stone);
      for(let k=0;k<3;k++)curvedStone('carved-claw',[[side*(.35+k*.09),1.52,.54],[side*(.35+k*.09),1.42,.66],[side*(.35+k*.09),1.33,.64]],.045,stone);
      const wing=[[side*.35,2.18,-.37],[side*.83,3.04,-.49],[side*1.42,3.46,-.61],[side*1.28,2.58,-.56],[side*1.49,2.18,-.41],[side*1.01,2.2,-.34],[side*.87,1.71,-.26]];
      stoneFin('folded-bat-wing',wing,.13,'#536e64');
      for(const end of [wing[2],wing[3],wing[4],wing[6]])beam('wing-rib',wing[0],end,.065,stone);
    }
    for(let i=0;i<5;i++){const x=(i-2)*.13,len=i===2?.85:.59+Math.abs(i-2)*.08;curvedStone('facial-tentacle',[[x,2.63,.39],[x*1.17,2.48,.54],[x*1.21,2.3,.59],[x*1.38,2.63-len,.57],[x*1.55+.07,2.58-len,.66],[x*1.59+.1,2.68-len,.7]],.086,stone);}
  } else if(type==='moloch') {
    box('throne-seat',1.65,.46,1.35,0,1.2,-.23,stone);box('throne-back',1.95,1.84,.26,0,1.88,-.77,stone);
    ball('massive-torso',1.2,0,2.02,-.08,stone,base,[1.12,.97,.62]);
    ball('bull-head',.81,0,2.94,.07,stone,base,[1.04,1.12,.84]);
    ball('bovine-muzzle',.62,0,2.73,.42,'#796554',base,[1,.56,.74]);
    for(const side of [-1,1]){
      ball('nostril',.095,side*.16,2.74,.655,'#2d2b29',base,[1,.65,.25]);
      ball('bull-eye',.085,side*.26,2.99,.386,'#342c27',base,[1,.6,.3]);
      ball('bull-ear',.32,side*.43,2.95,.03,stone,base,[1.3,.4,.63]);
      curvedStone('swept-horn',[[side*.29,3.19,-.04],[side*.52,3.34,-.04],[side*.69,3.59,-.07],[side*.61,3.79,-.04],[side*.51,3.93,.02]],.135,'#a08358');
      beam('muscular-upper-arm',[side*.57,2.3,0],[side*.79,1.89,.14],.36,stone);
      beam('muscular-forearm',[side*.79,1.89,.14],[side*.59,1.65,.58],.28,stone);
      ball('open-palm',.32,side*.59,1.67,.69,stone,base,[.9,.35,1.22]);
      ball('knee',.5,side*.44,1.48,.42,stone);beam('shin',[side*.44,1.42,.44],[side*.44,1.03,.61],.3,stone);
      box('hoof',.33,.19,.48,side*.44,1.05,.67,stone);
      box('throne-inlay',.045,1.54,.032,side*.87,1.91,-.621,palette.gold);
      box('ember-slot',.34,.105,.045,side*.37,.76,.873,'#b77a3a');
    }
    cyl('bronze-collar',.7,.15,0,2.59,.02,palette.gold,.77,14);
    box('loincloth',.49,.55,.055,0,1.48,.62,'#8c744c');
  } else {
    cyl('wave-robes',1.38,1.56,0,1.81,0,stone,.64,10);
    ball('scaled-shoulders',1.15,0,2.37,0,stone,base,[1,.46,.6]);
    ball('gilled-head',.91,0,2.94,.02,stone,base,[1.1,.91,.82]);
    ball('fish-mouth',.56,0,2.74,.39,'#6d8d86',base,[1.1,.42,.59]);
    for(const side of [-1,1]){
      ball('fish-eye',.17,side*.32,2.98,.31,'#b7ab72',base,[1,1,.4]);ball('pupil',.077,side*.32,2.98,.358,'#253e40',base,[1,1,.25]);
      for(let i=0;i<3;i++)curvedStone('gill-ridge',[[side*(.36+i*.025),3.0-i*.12,.05],[side*(.47+i*.015),2.91-i*.12,.12],[side*(.39+i*.01),2.85-i*.12,.23]],.033,'#92a394');
      beam('fish-arm',[side*.52,2.33,0],[side*.69,2.01,.13],.25,stone);beam('fish-forearm',[side*.69,2.01,.13],[side*.27,2.03,.57],.18,stone);
      ball('webbed-hand',.26,side*.25,2.04,.56,stone,base,[1,.52,1]);
      for(let i=0;i<3;i++)curvedStone('robe-wave',[[side*.17,1.22+i*.26,.57],[side*.41,1.32+i*.26,.5],[side*.49,1.26+i*.26,.39]],.045,'#899d8c');
    }
    for(let i=0;i<5;i++){const x=(i-2)*.16;stoneFin('fin-crown',[[x-.07,3.18,-.08],[x,3.66-Math.abs(i-2)*.14,-.15],[x+.07,3.18,.04]],.1,stone);}
    const dorsal=stoneFin('dorsal-fin',[[0,2.2,0],[.65,3.11,0],[.3,1.67,0]],.12,stone);dorsal.rotation.y=Math.PI/2;dorsal.position.z=-.31;
    const shell=ball('offering-shell',.66,0,2.08,.69,'#a69876',base,[1,.64,.31]);
    for(let i=0;i<5;i++)beam('shell-rib',[0,1.88,.8],[(i-2)*.12,2.26-Math.abs(i-2)*.025,.8],.035,palette.gold);
  }
  if(level>=2)for(const x of [-1.02,1.02])for(const z of [-.89,.89]){cyl('votive-bowl',.28,.18,x,1.03,z,palette.gold,.4,10);cyl('bowl-hollow',.29,.012,x,1.13,z,'#514732',.29,10);}
  if(level>=3){for(const x of [-1.48,1.48]){box('inscribed-obelisk',.31,1.92,.36,x,1.28,-.83,stone);cyl('obelisk-tip',.43,.3,x,2.39,-.83,stone,0,4);for(let i=0;i<3;i++)box('inlaid-rune',.09,.065,.035,x,.91+i*.27,-.635,palette.gold);}box('votive-altar',1.22,.44,.48,0,.4,1.45,stone);box('altar-bronze-trim',1.25,.06,.5,0,.63,1.45,palette.gold);}
}
function infrastructure(id) {
  foundation(id==='seawall'?4:4,id==='seawall'?2:4);
  if(id==='seawall') {
    box('dam-footing',4,.42,1.7,0,.31,0,'#888d86');box('sea-wall',4,1.4,.46,0,1.12,-.18,'#b2b3a2');
    for(const x of [-1.75,-.6,.6,1.75]){const butt=box('buttress',.25,1.35,.8,x,.98,.26,'#999f96');butt.rotation.x=-.15;}
    box('walkway',4,.14,.92,0,1.91,.12,palette.cream);
    for(let i=0;i<7;i++)cyl('rail-post',.07,.7,-1.86+i*.62,2.29,.5,palette.iron);
    box('handrail',3.85,.06,.07,0,2.61,.5,palette.iron);
  } else if(id==='pump-station') {
    room(2.5,2.1,palette.cream,palette.blue);
    for(const x of [-1.4,1.4]) {const p=cyl('intake-pipe',.42,1.2,x,.46,1.11,palette.teal,.42,12);p.rotation.x=Math.PI/2;cyl('pipe-elbow',.43,.77,x,.65,.59,palette.teal);}
    const valve=cyl('valve-wheel',.46,.05,-1.42,1.11,.62,palette.gold,.46,12);valve.rotation.z=Math.PI/2;
    signIcon(0,1.85,1.13,'waves');
  } else if(id==='weather-station') {
    box('instruments-hut',2.2,1.05,1.8,-.28,.78,.1,palette.cream);roof(2.5,2.0,1.35,palette.blue);
    cyl('mast',.1,3.3,1.25,1.83,-.3,palette.iron);
    beam('weather-crossbar',[.8,3.38,-.3],[1.7,3.38,-.3],.045,palette.iron);
    for(let i=0;i<3;i++){const a=i*Math.PI*2/3;const x=1.25+Math.cos(a)*.48,z=-.3+Math.sin(a)*.48;beam('anemometer-arm',[1.25,3.45,-.3],[x,3.45,z],.04,palette.iron);ball('anemometer-cup',.21,x,3.44,z,palette.cream,base,[1,.5,1]);}
    box('solar-panel-frame',1.0,.06,.7,-.5,1.82,.7,palette.iron).rotation.x=-.3;
    box('solar-panel',.87,.07,.59,-.5,1.85,.7,'#355d77').rotation.x=-.3;
    ladder(1.25,-.22,.3,2.2);
  } else if(id==='press-center') {
    room(3.2,2.3,palette.cream,palette.blue);box('canopy',3.5,.14,.7,0,2.02,1.47,palette.blue);signIcon(0,2.12,1.9);
    for(const x of [-1.4,1.4])cyl('canopy-pillar',.11,1.75,x,1.07,1.7,palette.cream);
    box('notice-board',.8,1,.09,-1.6,.82,1.8,palette.wood);for(let i=0;i<3;i++)box('notice',.18,.22,.02,-1.82+i*.23,.92,1.86,palette.cream);
  } else if(id==='news-office') {
    room(3.25,2.7,palette.cream,'#7b5c4e');box('upper-story',3,1.05,2.45,0,2.46,-.05,palette.cream);roof(3.4,2.85,3.04,palette.blue);
    for(const x of [-.95,0,.95])windowAt(x,2.5,1.24,.53,.65);
    signIcon(0,1.85,1.53);cyl('radio-antenna',.065,1.1,-1,3.85,-.3,palette.iron);
    for(let i=0;i<3;i++)box('newspaper-stack',.44,.06,.32,1.6,.28+i*.08,1.42,palette.cream);
  } else if(id==='beach-zone') {
    box('sand',3.88,.035,3.88,0,.2,0,'#d7c39a');palm(-1.25,-1.1,2.65);
    for(const x of [-.65,.7]){box('sun-lounger',.52,.12,1.3,x,.45,.55,palette.cream);const back=box('lounger-back',.52,.1,.6,x,.67,.03,palette.blue);back.rotation.x=-.6;for(const z of [.1,.95])box('lounger-leg',.42,.24,.07,x,.29,z,palette.wood);}
    cyl('parasol-pole',.055,2,1.15,1.22,-.55,palette.wood);cyl('parasol',1.6,.45,1.15,2.32,-.55,palette.blue,0,12);
    box('changing-hut',.72,1.7,.73,-1.45,1.06,1.14,palette.blue);
  } else if(id==='open-air-stage') {
    box('stage-deck',3.55,.52,2.1,0,.45,-.57,palette.wood);box('stage-back',3.55,2,.15,0,1.5,-1.52,palette.blue);
    for(const x of [-1.65,1.65])cyl('stage-post',.14,2.4,x,1.4,-.58,palette.cream);
    box('canopy',3.7,.15,2.5,0,2.58,-.56,palette.cream);
    for(const x of [-1.2,1.2])box('speaker',.38,.8,.35,x,1.13,-.45,palette.dark);
    cyl('microphone-stand',.055,1.14,0,1.22,-.06,palette.iron);ball('stage-mic',.12,0,1.83,-.06,palette.dark);
    for(const z of [.73,1.45]){box('bench-seat',2.6,.12,.34,0,.53,z,palette.wood);for(const x of [-1,1])box('bench-foot',.11,.35,.25,x,.3,z,palette.iron);}
  } else if(id==='museum') {
    room(3.15,2.65,'#dbd7c8',palette.terracotta);
    for(const x of [-1.24,1.24])cyl('front-column',.28,1.7,x,1.1,1.55,palette.cream,.23,12);
    box('museum-pediment',3.5,.25,.7,0,2.08,1.4,palette.cream);
    cyl('display-plinth',.54,.45,0,.44,1.73,palette.cream);cyl('amphora',.35,.44,0,.85,1.73,palette.terracotta,.2,10);
  } else if(id==='sealed-entrance') {
    box('stone-wall',3.15,2.5,1.12,0,1.42,-.2,'#727c7b');
    box('sealed-door-frame',1.8,2.14,.18,0,1.3,.41,palette.iron);box('flood-door',1.55,1.94,.2,0,1.3,.55,palette.blue);
    for(const x of [-.77,.77])for(let i=0;i<5;i++)ball('door-bolt',.08,x,.55+i*.36,.68,palette.gold);
    const wheel=cyl('door-wheel',.48,.075,.21,1.4,.75,palette.gold,.48,12);wheel.rotation.x=Math.PI/2;
    box('step',2.3,.17,1.15,0,.25,1.28,'#a1a799');
    for(const x of [-1.25,1.25])box('protected-lamp',.19,.35,.2,x,1.73,.48,palette.gold);
  }
}

// Export portable glTF 2.0 GLB, retaining hierarchy and named rigid-part clips.
function exportGLB(file) {
  const nodes=[...scene.transformNodes,...scene.meshes], ids=new Map(nodes.map((n,i)=>[n,i]));
  const chunks=[], views=[], accessors=[]; let byteLength=0;
  function data(array,type,componentType,mins,maxs,target) {
    const bytes=Buffer.from(array.buffer,array.byteOffset,array.byteLength); const offset=byteLength;
    chunks.push(bytes);byteLength+=bytes.length; const padding=(4-byteLength%4)%4;if(padding){chunks.push(Buffer.alloc(padding));byteLength+=padding;}
    const vi=views.push({buffer:0,byteOffset:offset,byteLength:bytes.length,...(target?{target}: {})})-1;
    const width={SCALAR:1,VEC3:3,VEC4:4}[type];
    return accessors.push({bufferView:vi,componentType,count:array.length/width,type,...(mins?{min:mins,max:maxs}:{})})-1;
  }
  const mats=[...materials.values()], mi=new Map(mats.map((m,i)=>[m,i]));const meshes=[];
  const jsonNodes=nodes.map(n=>{
    const q=n.rotationQuaternion??Quaternion.FromEulerVector(n.rotation);
    const result={name:n.name,translation:[n.position.x,n.position.y,-n.position.z],rotation:[-q.x,-q.y,q.z,q.w],scale:n.scaling.asArray()};
    const children=n.getChildren().filter(c=>ids.has(c)).map(c=>ids.get(c));if(children.length)result.children=children;
    if(n instanceof Mesh && n.getTotalVertices()) {
      const p=Array.from(n.getVerticesData('position')), norms=Array.from(n.getVerticesData('normal'));
      for(let i=2;i<p.length;i+=3){p[i]*=-1;norms[i]*=-1;}
      const ix=Array.from(n.getIndices());for(let i=0;i<ix.length;i+=3)[ix[i+1],ix[i+2]]=[ix[i+2],ix[i+1]];
      const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];for(let i=0;i<p.length;i++) {const a=i%3;min[a]=Math.min(min[a],p[i]);max[a]=Math.max(max[a],p[i]);}
      const pos=data(new Float32Array(p),'VEC3',5126,min,max,34962), nor=data(new Float32Array(norms),'VEC3',5126,null,null,34962),indices=data(new Uint32Array(ix),'SCALAR',5125,null,null,34963);
      result.mesh=meshes.push({name:n.name,primitives:[{attributes:{POSITION:pos,NORMAL:nor},indices,material:mi.get(n.material),mode:4}]})-1;
    }
    return result;
  });
  const animations=clips.map(clip=>{
    const samplers=[],channels=[];
    for(const tr of clip.tracks){const qs=tr.rotations.flatMap(v=>{const q=Quaternion.FromEulerAngles(...v);return[-q.x,-q.y,q.z,q.w];});const input=data(new Float32Array(tr.times),'SCALAR',5126,[tr.times[0]],[tr.times.at(-1)]),output=data(new Float32Array(qs),'VEC4',5126);samplers.push({input,output,interpolation:'LINEAR'});channels.push({sampler:samplers.length-1,target:{node:ids.get(tr.node),path:'rotation'}});}
    return {name:clip.name,samplers,channels};
  });
  const gltf={asset:{version:'2.0',generator:'Immaculate Island isolated art workshop v1'},scene:0,scenes:[{nodes:nodes.filter(n=>!n.parent).map(n=>ids.get(n))}],nodes:jsonNodes,meshes,materials:mats.map(m=>{const c=m.diffuseColor.toLinearSpace();return {name:m.name,pbrMetallicRoughness:{baseColorFactor:[c.r,c.g,c.b,1],metallicFactor:0,roughnessFactor:.86}};}),buffers:[{byteLength}],bufferViews:views,accessors,...(animations.length?{animations}:{})};
  const raw=Buffer.from(JSON.stringify(gltf)),pad=(4-raw.length%4)%4,j=Buffer.concat([raw,Buffer.alloc(pad,0x20)]),bin=Buffer.concat(chunks);
  const head=Buffer.alloc(12);head.writeUInt32LE(0x46546c67,0);head.writeUInt32LE(2,4);head.writeUInt32LE(12+8+j.length+8+bin.length,8);
  const jh=Buffer.alloc(8);jh.writeUInt32LE(j.length,0);jh.writeUInt32LE(0x4e4f534a,4);const bh=Buffer.alloc(8);bh.writeUInt32LE(bin.length,0);bh.writeUInt32LE(0x004e4942,4);
  fs.writeFileSync(file,Buffer.concat([head,jh,j,bh,bin]));
}
function save(id,name,en,category,make,footprint,sprite) {
  scene=new Scene(engine);materials=new Map();clips=[];base=new TransformNode(id,scene);make();
  for(const m of scene.meshes)m.computeWorldMatrix(true);
  fs.writeFileSync(path.join(out,id+'.babylon'),JSON.stringify(SceneSerializer.Serialize(scene)));
  exportGLB(path.join(out,id+'.glb'));
  catalogue.push({id,name,en,category,footprint,sprite,model:`models/${id}.glb`,preview:`models/${id}.babylon`,meshes:scene.meshes.length,triangles:scene.meshes.reduce((sum,m)=>sum+m.getTotalIndices()/3,0),clips:clips.map(c=>c.name)});
  scene.dispose();
}
for(const [i,p] of journalists.entries())save(p.id,p.name,p.en,'journalists',()=>character(p),null,{sheet:'journalists-v1.png',cols:3,rows:2,col:i%3,row:Math.floor(i/3)});
const infra=[['seawall','Береговая дамба','Seawall'],['pump-station','Насосная','Pump station'],['weather-station','Метеостанция','Weather station'],['press-center','Пресс-центр','Press center'],['news-office','Редакция','News office'],['beach-zone','Пляжная зона','Beach zone'],['open-air-stage','Открытая сцена','Open-air stage'],['museum','Островной музей','Island museum'],['sealed-entrance','Герметичный вход','Sealed entrance']];
for(const [i,[id,name,en]] of infra.entries())save(id,name,en,'infrastructure',()=>infrastructure(id),id==='seawall'?[2,1]:[2,2],{sheet:'infrastructure-v1.png',cols:3,rows:3,col:i%3,row:Math.floor(i/3)});
for(const [row,[id,name,en,fn]] of [['cafe','Кафе','Cafe',cafe],['generator','Генератор','Generator',generator],['statue','Идол Ктулху','Cthulhu idol',l=>deity('cthulhu',l)]].entries())for(let level=1;level<=3;level++)save(`${id}-l${level}`,`${name} · ${level}`,`${en} · ${level}`,'upgrades',()=>fn(level),[2,2],{sheet:'upgrades-v1.png',cols:3,rows:3,col:level-1,row});
for(const [i,[id,name,en]] of [['cthulhu','Ктулху','Cthulhu'],['moloch','Молох','Moloch'],['dagon','Дагон','Dagon']].entries())save(`deity-${id}`,name,en,'deities',()=>deity(id,2),[2,2],{sheet:'deities-v1.png',cols:3,rows:1,col:i,row:0});
fs.writeFileSync(path.join(root,'catalogue.json'),JSON.stringify({version:1,status:'art prototypes; not integrated; gameplay plan unapproved',units:'Y up; 2 world units per grid cell; adult height about 1.85 units',models:catalogue},null,2));
engine.dispose();console.log(`Wrote ${catalogue.length} GLB models + ${catalogue.length} Babylon previews, catalogue.json.`);
