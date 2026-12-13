import { MeshBuilder, StandardMaterial, Color3, Vector3, type TransformNode, type Mesh } from './babylon.ts';
import type { IslandRenderer } from './renderer';
import type { Building } from './content';
import { collapseProgress, COLLAPSE_SECONDS } from './collapse-story.ts';

/** Presentation only: no building, resource, or save data is ever changed here. */
export class CollapseVisual {
  private started = performance.now();
  private skipped = false;
  private under = false;
  private returned = false;
  private originalView;
  private items: { id: number; root: TransformNode; position: Vector3; rotation: Vector3; scale: Vector3; underground: boolean }[];
  private debris: Mesh[] = [];
  private material: StandardMaterial;
  private r: IslandRenderer;
  private buildings: Building[];
  constructor(r: IslandRenderer, buildings: Building[]) {
    this.r=r;this.buildings=buildings;
    this.originalView = { layer:r.layer, alpha:r.camera.alpha, beta:r.camera.beta, radius:r.camera.radius, target:r.camera.target.clone() };
    r.setLayer('surface', buildings);
    r.camera.detachControl();
    r.camera.setTarget(Vector3.Zero());r.camera.radius=155;r.camera.beta=.8;
    r.setTool(null);r.select();r.syncGuests([]);r.syncTransport({boats:[],flights:[]},buildings);
    this.items=buildings.flatMap(b=>{const root=r.roots.get(b.id);return root?[{id:b.id,root,position:root.position.clone(),rotation:root.rotation.clone(),scale:root.scaling.clone(),underground:b.layer==='underground'}]:[];});
    this.material=new StandardMaterial('collapse-dust',r.scene);this.material.diffuseColor=Color3.FromHexString('#9f9688');this.material.alpha=.55;this.material.disableLighting=true;
    for(let i=0;i<Math.min(96,this.items.length*2);i++) {
      const m=MeshBuilder.CreateSphere('collapse-debris',{diameter:.65,segments:3},r.scene);m.material=this.material;m.isPickable=false;m.setEnabled(false);this.debris.push(m);
    }
  }
  skip(){this.skipped=true;this.update();}
  update() {
    const t=this.skipped?COLLAPSE_SECONDS:Math.min(COLLAPSE_SECONDS,(performance.now()-this.started)/1000),r=this.r;
    r.setLandCollapse?.(Math.min(1,Math.max(0,(t-1)/4)));
    if(t>=5.4&&!this.under&&!this.returned){this.under=true;r.setLayer('underground',this.buildings);r.camera.radius=110;r.camera.beta=.95;
      const rooms=this.items.filter(i=>i.underground && (this.buildings.find(b=>b.id===i.id)?.x??0)<8192);if(rooms.length)r.camera.setTarget(rooms.reduce((v,i)=>v.add(i.position),Vector3.Zero()).scale(1/rooms.length));
    }
    if(t>=9&&!this.returned){this.returned=true;this.under=false;r.setLayer('surface',this.buildings);r.camera.setTarget(Vector3.Zero());r.camera.radius=105;r.camera.beta=.85;}
    r.camera.alpha=-1.15+t*.06;
    for (const marker of r.entryMarkers.values()) marker.setEnabled(false);
    for(const item of this.items){
      const b=this.buildings.find(b=>b.id===item.id)!;
      const preserved=b.kind==='house'||b.kind==='chapel'||(b.kind==='path' && (r.size===32 ? b.x===16&&b.z>=6&&b.z<=20||b.z===20&&b.x>=8&&b.x<16 : b.x===32&&b.z>=22&&b.z<=30||b.z===30&&b.x>=25&&b.x<32));
      const p=preserved?0:collapseProgress(t,item.id,item.underground);item.root.position.y=item.position.y-p*p*12;
      item.root.rotation.z=item.rotation.z+Math.sin(item.id)*p*.42;item.root.rotation.x=item.rotation.x+Math.cos(item.id)*p*.23;
      item.root.scaling.y=item.scale.y*(1-p*.6);item.root.setEnabled(p<1&&item.underground===this.under);
    }
    const visible=this.items.filter(i=>i.underground===this.under);
    this.debris.forEach((m,i)=>{const item=visible[i%visible.length];if(!item){m.setEnabled(false);return;}
      const p=collapseProgress(t,item.id,item.underground),a=i*2.399;m.setEnabled(p>0&&p<1);
      m.position.set(item.position.x+Math.cos(a)*p*5,item.position.y+Math.sin(p*Math.PI)*3-p*2,item.position.z+Math.sin(a)*p*5);
      m.rotation.set(p*4,a,p*3);m.scaling.setAll(.5+p*2);m.visibility=1-p;
    });
  }
  dispose(){
    this.r.setLandCollapse?.(0);
    for(const item of this.items) if(!item.root.isDisposed()){item.root.position.copyFrom(item.position);item.root.rotation.copyFrom(item.rotation);item.root.scaling.copyFrom(item.scale);}
    for(const m of this.debris)m.dispose();this.material.dispose();
    const v=this.originalView;this.r.setLayer(v.layer,this.buildings);Object.assign(this.r.camera,{alpha:v.alpha,beta:v.beta,radius:v.radius});this.r.camera.setTarget(v.target);
  }
}
