import { MeshBuilder, Mesh, TransformNode, Vector3, StandardMaterial, Color3, FresnelParameters } from './babylon.ts';
import { updateLiveMegaprojectRigs } from './megaproject-animations.ts';
import type { Workshop } from './building-models';
import type { BuildingKind } from './content';

const coasterPoint = (t: number, span: number) => new Vector3(Math.cos(t) * span * .42, .9 + (1 + Math.sin(t * 3)) * 1.1, Math.sin(t) * span * .37);

export function createMegaproject(w: Workshop, root: TransformNode, kind: BuildingKind, span: number): boolean {
  if (!['neverland', 'atlantis', 'eden'].includes(kind)) return false;
  const park = new TransformNode('mega-' + kind, w.scene);
  park.parent = root;
  const box = (n: string, a: number, b: number, c: number, x: number, y: number, z: number, color: string, p = park) => w.box(n,a,b,c,x,y,z,color,p);
  const cyl = (n: string, d: number, h: number, x: number, y: number, z: number, color: string, top = d, p = park) => w.cylinder(n,d,h,x,y,z,color,p,top,16);
  const tube = (n: string, path: Vector3[], radius: number, color: string, p = park) => {
    const m = MeshBuilder.CreateTube(n,{path,radius,tessellation:8},w.scene);
    m.parent = p; m.material = w.mat(color); return m;
  };
  const ring = (x: number,y: number,z: number,r: number,vertical = false) => Array.from({length:65},(_,i)=>{
    const a=i/64*Math.PI*2; return new Vector3(x+Math.cos(a)*r,y+(vertical?Math.sin(a)*r:0),z+(vertical?0:Math.sin(a)*r));
  });
  box('landscaped-plaza',span*.94,.16,span*.94,0,.12,0,kind==='atlantis'?'#d9c9a5':'#718b67');
  box('main-promenade',span*.13,.06,span*.92,0,.24,0,'#e2d5b5');
  for (const side of [-1,1]) for (let i=0;i<4;i++) {
    const x=side*span*.42,z=(i-1.5)*span*.22;
    cyl('garden-planter',.65,.28,x,.35,z,'#a99473');
    cyl('palm-trunk',.12,1.2,x,1,z,'#76644e');
    const crown=w.sphere('palm-crown',1,x,1.7,z,'#3b745d',park); crown.scaling.y=.5;
  }
  if(kind==='neverland') {
    box('castle-hall',2.5,2.2,2.1,0,1.4,-.8,'#eadbc2');
    box('castle-gate',.8,1.1,.1,0,.85,.28,'#344b65');
    for(const x of [-1.25,1.25]) for(const z of [-1.7,.1]) {
      cyl('castle-tower',.8,3,x,1.8,z,'#e5d6bb');
      cyl('turret-roof',1.05,1.3,x,3.85,z,'#365c80',0);
      cyl('spire',.07,.7,x,4.8,z,'#d6ae58');
    }
    cyl('central-spire',1,2,0,3.3,-.8,'#385c80',0);
    for(const offset of [-.14,.14]) tube('coaster-rail',Array.from({length:129},(_,i)=>{const p=coasterPoint(i/128*Math.PI*2,span);p.x+=offset;return p;}),.065,'#a54c3e');
    for(let i=0;i<28;i++) {const p=coasterPoint(i/28*Math.PI*2,span);cyl('coaster-pier',.12,p.y,p.x,p.y/2,p.z,'#c6bc9d');}
    for(let i=0;i<3;i++) {
      const car=new TransformNode('coaster-car',w.scene);car.parent=park;car.metadata={megaMotion:'coaster',span,offset:i*.19};
      box('carriage',.65,.35,.8,0,0,0,'#e6ae4c',car);
      box('carriage-seat',.5,.24,.2,0,.2,-.15,'#4d6177',car);
    }
    const wheel=new TransformNode('ferris-wheel',w.scene);wheel.parent=park;wheel.position.set(-3,2.3,2.2);wheel.metadata={megaMotion:'wheel'};
    tube('wheel-rim',ring(0,0,0,1.75,true),.08,'#e3cf95',wheel);
    for(let i=0;i<10;i++) {const a=i/10*Math.PI*2,x=Math.cos(a)*1.75,y=Math.sin(a)*1.75;
      tube('spoke',[Vector3.Zero(),new Vector3(x,y,0)],.035,'#cab88e',wheel);
      const cabin=new TransformNode('gondola',w.scene);cabin.parent=wheel; cabin.position.set(x,y,0);cabin.metadata={megaMotion:'gondola'};
      box('cabin',.43,.45,.4,0,-.2,0,i%2?'#568f9c':'#ae5140',cabin);
    }
    for(const x of [-3.5,-2.5]) tube('wheel-support',[new Vector3(x,.2,2.8),new Vector3(-3,2.3,2.2)],.12,'#5b6e78');
    for(const x of [2.4,3.5]) {box('fair-kiosk',.8,.7,1,x,.65,2.3,'#dcbf8e');box('kiosk-awning',1,.13,1.2,x,1.1,2.3,'#b35343');}
  } else if(kind==='atlantis') {
    for(const x of [-2.5,2.5]) {
      const pool=cyl('turquoise-pool',4.6,.16,x,.32,1.2,'#39b6c3');pool.scaling.z=.85;
      tube('pool-edge',ring(x,.44,1.2,2.25),.12,'#eee0bd');
      for(let k=0;k<3;k++) {const ripple=tube('water-ripple',ring(x,.43,1.2,.45+k*.55),.025,'#a8eeee');ripple.metadata={megaMotion:'ripple',offset:k};}
    }
    for(const x of [-2.6,2.6]) {
      for(const z of [-3,-1.7]) cyl('slide-column',.2,4,x,2.3,z,'#d6c5a2');
      box('slide-platform',1.8,.25,1.8,x,4.3,-2.4,'#416e8e');
      cyl('slide-canopy',2.4,1.2,x,5,-2.4,'#a28c54',0);
      const path=Array.from({length:90},(_,i)=>{const t=i/89,a=t*Math.PI*4;return new Vector3(x+Math.cos(a)*1.05,4.2-t*3.5,-1.2+Math.sin(a)*1.05+t*2);});
      tube('spiral-waterslide',path,.22,x<0?'#dcb255':'#447fbb');
    }
    box('water-palace',2.4,1.7,2.2,0,1.2,-3.2,'#e9ddc1');
    const dome=w.sphere('palace-dome',2.3,0,2.3,-3.2,'#559cae',park);dome.scaling.y=.55;
  } else {
    const glassMaterial=new StandardMaterial('eden-curved-glass',w.scene);
    glassMaterial.diffuseColor=Color3.FromHexString('#a6cbbd').toLinearSpace();
    glassMaterial.specularColor=new Color3(.7,.8,.78);glassMaterial.specularPower=96;
    glassMaterial.alpha=.6;glassMaterial.backFaceCulling=true;
    glassMaterial.opacityFresnelParameters=new FresnelParameters({leftColor:new Color3(.7,.7,.7),rightColor:new Color3(.15,.15,.15),power:3});
    root.onDisposeObservable.add(()=>glassMaterial.dispose());
    for(const [x,z,r] of [[0,-1.1,3],[-3.1,2.1,1.8],[3.1,2.1,1.8]]) {
      cyl('dome-foundation',r*2,.35,x,.4,z,'#ded1b0');
      const glass=MeshBuilder.CreateSphere('glass-biosphere',{diameter:r*2,slice:.5,segments:24},w.scene);
      glass.parent=park;glass.position.set(x,.58,z);glass.material=glassMaterial;
      for(let a=0;a<8;a++) {const angle=a/8*Math.PI*2;
        tube('dome-meridian',Array.from({length:17},(_,i)=>{const t=i/16*Math.PI/2;return new Vector3(x+Math.cos(angle)*Math.cos(t)*r,.58+Math.sin(t)*r,z+Math.sin(angle)*Math.cos(t)*r);}),.035,'#d9d7b9');
      }
      tube('dome-equator',ring(x,.6,z,r),.07,'#ccc7a2');
      for(let i=0;i<7;i++) {const a=i*2.4,rr=r*(i? .6:0),tx=x+Math.cos(a)*rr,tz=z+Math.sin(a)*rr;
        cyl('tree-trunk',.12,.8,tx,1,tz,'#8a7050');
        const leaf=w.sphere('tropical-tree',r*.45,tx,1.5,tz,i%2?'#437752':'#6d925a',park);leaf.scaling.y=1.4;
      }
    }
    box('glasshouse-entry',1.5,1.2,1.6,0,.9,3.2,'#c4cbb6');
    box('entry-glazing',1,.9,.1,0,1,4.03,'#407e79');
  }
  // Keep animated parts separate, but batch the static park to avoid hundreds of draw calls.
  const batches=new Map<unknown,Mesh[]>();
  for(const m of park.getChildMeshes()) if(m instanceof Mesh && m.parent===park && !m.metadata?.megaMotion && (!m.material || m.material.alpha===1)) {
    const group=batches.get(m.material)??[];group.push(m);batches.set(m.material,group);
  }
  for(const meshes of batches.values()) if(meshes.length>1) {for(const m of meshes)m.parent=null;const merged=Mesh.MergeMeshes(meshes,true,true);if(merged)merged.parent=park;}
  return true;
}

export function animateMegaproject(root: TransformNode, time: number) {
  if (updateLiveMegaprojectRigs(root, time)) return;
  for(const n of root.getDescendants(false)) if(n instanceof TransformNode) {
    const m=n.metadata;
    if(m?.megaMotion==='coaster') {const t=time*.65-m.offset,p=coasterPoint(t,m.span),next=coasterPoint(t+.01,m.span);n.position.copyFrom(p);n.position.y+=.15;n.rotation.y=Math.atan2(next.x-p.x,next.z-p.z);}
    if(m?.megaMotion==='wheel') n.rotation.z=time*.18;
    if(m?.megaMotion==='gondola') n.rotation.z=-time*.18;
    if(m?.megaMotion==='ripple') {const scale=.8+Math.sin(time*1.3+m.offset)*.12;n.scaling.x=n.scaling.z=scale;}
  }
}
