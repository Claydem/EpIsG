import {Color3,Mesh,VertexData,type Scene,type Material} from './babylon.ts';
import {landCells,landField,elevation,shoreDistance,world,type WorldProfile} from './world.ts';
import {terrainTint} from './terrain-palette.ts';
type Point=[number,number];

/** A single indexed surface joins the original island and sparse reclaimed cells. */
export function createIslandGround(scene:Scene,p:WorldProfile,material:Material):Mesh {
  const cells=new Map<string,Point>();
  for(const [x,z]of landCells(p))for(let dx=-1;dx<=1;dx++)for(let dz=-1;dz<=1;dz++)cells.set(`${x+dx},${z+dz}`,[x+dx,z+dz]);
  const positions:number[]=[],indices:number[]=[],colors:number[]=[],uvs:number[]=[],normals:number[]=[];
  const vertices=new Map<string,number>(),fields=new Map<string,number>();
  const field=(v:Point)=>{const k=v.join(',');let d=fields.get(k);if(d===undefined){d=landField(...v,p);fields.set(k,d);}return d;};
  const vertex=(v:Point)=>{
    const k=v.map(n=>n.toFixed(5)).join(',');let id=vertices.get(k);if(id!==undefined)return id;
    id=positions.length/3;vertices.set(k,id);
    const h=elevation(...v,p),c=Color3.FromArray(terrainTint(...v,h,shoreDistance(...v,p))).toLinearSpace();
    positions.push(v[0],h,v[1]);colors.push(c.r,c.g,c.b,1);uvs.push(v[0]*.16,v[1]*.16);return id;
  };
  const triangle=(points:Point[])=>{
    const clipped:Point[]=[];
    for(let i=0;i<3;i++){
      const a=points[i],b=points[(i+1)%3],da=field(a),db=field(b),inside=da>=-1e-8;
      if(inside)clipped.push(a);
      if(inside!==(db>=-1e-8)){const t=da/(da-db);clipped.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]);}
    }
    if(clipped.length<3)return;
    const ids=clipped.map(vertex);
    for(let i=1;i<ids.length-1;i++)if(ids[0]!==ids[i]&&ids[0]!==ids[i+1]&&ids[i]!==ids[i+1])indices.push(ids[0],ids[i],ids[i+1]);
  };
  for(const [gx,gz]of cells.values()){
    const x=world(gx,p)-1,z=world(gz,p)-1;
    for(let dx=0;dx<2;dx++)for(let dz=0;dz<2;dz++){
      const a:Point=[x+dx,z+dz],b:Point=[x+dx+1,z+dz],c:Point=[x+dx+1,z+dz+1],d:Point=[x+dx,z+dz+1];
      triangle([a,b,c]);triangle([a,c,d]);
    }
  }
  VertexData.ComputeNormals(positions,indices,normals);
  const mesh=new Mesh('island-terrain',scene),vd=new VertexData();
  vd.positions=positions;vd.indices=indices;vd.normals=normals;vd.colors=colors;vd.uvs=uvs;vd.applyToMesh(mesh,true);
  mesh.material=material;mesh.receiveShadows=true;mesh.metadata={terrain:true};return mesh;
}
