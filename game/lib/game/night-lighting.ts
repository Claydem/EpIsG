import { Color3, Engine, Mesh, PointLight, ShaderMaterial, StandardMaterial, Vector3, VertexData, type Scene, type TransformNode, type ArcRotateCamera } from './babylon.ts';
import { CATALOG, type Building } from './content.ts';
import type { GameState } from './simulation';

interface LightingWorld {
  scene: Scene;
  camera: ArcRotateCamera;
  roots: Map<number, TransformNode>;
  world(n: number): number;
  elevation(x: number, z: number): number;
  isLand(x: number, z: number): boolean;
  isOperating?: (building: Building) => boolean;
}
const LIGHT_BUDGET = 6;
const LIGHT_KINDS = new Set(['lamp','cafe','bungalow','chapel','casino','house','airport','staff','carousel']);

/** Every lamp has a ground pool; a small moving budget lights nearby 3D geometry. */
export class NightLighting {
  private world: LightingWorld;
  private pools = new Map<number, Mesh>();
  private lights: PointLight[] = [];
  private glass: StandardMaterial;
  private darkGlass: StandardMaterial;
  private litWindow: StandardMaterial;
  private dayWindow: StandardMaterial;
  private poolMaterial: ShaderMaterial;
  private night = 0;
  constructor(world: LightingWorld) {
    this.world = world;
    const scene = world.scene;
    this.glass = new StandardMaterial('lit-lantern-glass', scene);
    this.glass.diffuseColor = Color3.FromHexString('#e7c981').toLinearSpace();
    this.glass.specularColor = Color3.Black();
    this.darkGlass = this.glass.clone('unlit-lantern-glass');
    this.litWindow = new StandardMaterial('lit-resort-window', scene);
    this.litWindow.diffuseColor = Color3.FromHexString('#538c9e').toLinearSpace();
    this.litWindow.specularColor = new Color3(0.45, 0.55, 0.6);
    this.litWindow.specularPower = 64;
    this.dayWindow = this.litWindow.clone('day-resort-window');
    this.poolMaterial = new ShaderMaterial('lamplight-on-ground', scene, {
      vertexSource: `precision highp float; attribute vec3 position; attribute vec2 uv; attribute vec4 color; uniform mat4 worldViewProjection; varying vec2 vUV; varying float vLand; void main(){vUV=uv;vLand=color.a;gl_Position=worldViewProjection*vec4(position,1.);}`,
      fragmentSource: `precision highp float; varying vec2 vUV; varying float vLand; uniform float night; void main(){float r=length(vUV);float falloff=pow(max(0.,1.-r*r),2.);gl_FragColor=vec4(1.,.65,.28,falloff*vLand*night*.19);}`,
    }, { attributes: ['position','uv','color'], uniforms: ['worldViewProjection','night'], needAlphaBlending: true });
    this.poolMaterial.alphaMode = Engine.ALPHA_ADD;
    this.poolMaterial.disableDepthWrite = true;
    this.poolMaterial.backFaceCulling = false;
    this.poolMaterial.setFloat('night',0);
  }
  private pool(id: number, x: number, z: number) {
    const mesh = new Mesh('lamp-pool-'+id,this.world.scene);
    const positions: number[] = [], uv: number[] = [], colors: number[] = [], indices: number[] = [];
    // A draped grid follows the same height function as roads and the island.
    const divisions=12, radius=4.8;
    for(let row=0;row<=divisions;row++) for(let col=0;col<=divisions;col++) {
      const u=col/divisions*2-1,v=row/divisions*2-1,px=x+u*radius,pz=z+v*radius;
      positions.push(px,this.world.elevation(px,pz)+.15,pz);uv.push(u,v);
      colors.push(1,1,1,this.world.isLand(px,pz)?1:0);
      if(row<divisions&&col<divisions){const i=row*(divisions+1)+col;indices.push(i,i+1,i+divisions+1,i+1,i+divisions+2,i+divisions+1);}
    }
    const data=new VertexData();data.positions=positions;data.uvs=uv;data.colors=colors;data.indices=indices;data.applyToMesh(mesh);
    mesh.material=this.poolMaterial;mesh.isPickable=false;mesh.metadata={nightPool:true,x,z};
    this.pools.set(id,mesh);
  }
  sync(state: GameState, surface: boolean, daylight: number) {
    this.night = 1-daylight;
    this.poolMaterial.setFloat('night',this.night);
    this.glass.emissiveColor.set(.95*this.night,.62*this.night,.22*this.night);
    const windowGlow = Math.max(0, Math.min(1, (this.night - 0.15) / 0.65));
    this.litWindow.diffuseColor.set(
      0.22 + 0.72 * windowGlow,
      0.34 + 0.44 * windowGlow,
      0.42 - 0.14 * windowGlow,
    );
    this.litWindow.emissiveColor.set(0.95 * windowGlow, 0.64 * windowGlow, 0.25 * windowGlow);
    const healthy = state.buildings.filter(b=>b.layer==='surface'&&LIGHT_KINDS.has(b.kind)&&(this.world.isOperating?.(b)??((b.damage??0)<75&&(b.repairUntil??0)<=state.tick)));
    const healthyIds = new Set(healthy.map(b => b.id));
    const lamps=healthy.filter(b=>b.kind==='lamp');
    const ids=new Set(lamps.map(b=>b.id));
    for(const [id,mesh] of this.pools) if(!ids.has(id)){mesh.dispose();this.pools.delete(id);}
    for(const b of lamps){
      const x=this.world.world(b.x),z=this.world.world(b.z),existing=this.pools.get(b.id);
      if(existing&&(existing.metadata.x!==x||existing.metadata.z!==z)){existing.dispose();this.pools.delete(b.id);}
      if(!this.pools.has(b.id))this.pool(b.id,x,z);
    }
    for(const b of state.buildings) {
      if (b.layer !== 'surface') continue;
      const root = this.world.roots.get(b.id);
      if (!root) continue;
      for (const mesh of root.getChildMeshes()) {
        if (mesh.metadata?.lampGlass) mesh.material = ids.has(b.id) ? this.glass : this.darkGlass;
        else if (mesh.metadata?.nightWindow) {
          mesh.metadata.dayMaterial ??= mesh.material ?? this.dayWindow;
          mesh.material = healthyIds.has(b.id) && windowGlow > 0.02 ? this.litWindow : mesh.metadata.dayMaterial;
        }
      }
    }
    const focus=this.world.camera.target;
    const candidates=healthy.map(b=>{
      const x=this.world.world(b.x)+CATALOG[b.kind].size-1,z=this.world.world(b.z)+CATALOG[b.kind].size-1;
      return {b,x,z,distance:(x-focus.x)**2+(z-focus.z)**2};
    }).sort((a,b)=>a.distance-b.distance||a.b.id-b.b.id).slice(0,LIGHT_BUDGET);
    for(let i=0;i<LIGHT_BUDGET;i++){
      const site=candidates[i];
      if(!this.lights[i]&&site){
        const light=new PointLight('local-lantern-'+i,Vector3.Zero(),this.world.scene);
        light.diffuse=new Color3(1,.69,.35);light.specular=new Color3(.2,.12,.05);light.range=12;
        this.lights[i]=light;
      }
      const light=this.lights[i];if(!light)continue;
      if(site){light.position.set(site.x,this.world.elevation(site.x,site.z)+(site.b.kind==='lamp'?2.87:2.4),site.z);light.intensity=this.night*1.9;}
      light.setEnabled(surface&&!!site&&this.night>.01);
    }
    // Two global sources plus six local lights; default Babylon materials stop at four.
    for(const material of this.world.scene.materials) if(material instanceof StandardMaterial&&material.maxSimultaneousLights<8)material.maxSimultaneousLights=8;
    for(const mesh of this.pools.values())mesh.setEnabled(surface&&this.night>.01);
  }
  setVisible(surface: boolean) {
    for(const mesh of this.pools.values())mesh.setEnabled(surface&&this.night>.01);
    if(!surface)for(const light of this.lights)light.setEnabled(false);
  }
  clear() {
    for(const mesh of this.pools.values())mesh.dispose();this.pools.clear();
    for(const light of this.lights)light.setEnabled(false);
  }
}
