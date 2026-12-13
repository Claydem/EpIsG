import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import assert from 'node:assert/strict';
const root=path.resolve(import.meta.dirname,'..');
const {models}=JSON.parse(fs.readFileSync(path.join(root,'catalogue.json')));
const report={checkedAt:new Date().toISOString(),models:[],sprites:[]};
for(const m of models){
 const file=fs.readFileSync(path.join(root,m.model));assert.equal(file.readUInt32LE(0),0x46546c67);assert.equal(file.readUInt32LE(4),2);assert.equal(file.readUInt32LE(8),file.length);
 const size=file.readUInt32LE(12);assert.equal(file.readUInt32LE(16),0x4e4f534a);const j=JSON.parse(file.subarray(20,20+size));
 const binStart=20+size+8;assert.equal(file.readUInt32LE(24+size),0x004e4942);assert.equal(file.readUInt32LE(20+size),file.length-binStart);assert.equal(j.buffers[0].byteLength,file.length-binStart);
 function values(id){const a=j.accessors[id],v=j.bufferViews[a.bufferView],n={SCALAR:1,VEC3:3,VEC4:4}[a.type];assert.ok(n);const bytes=a.componentType===5126?4:a.componentType===5125?4:2;const start=binStart+v.byteOffset+(a.byteOffset??0);assert.ok(start+a.count*n*bytes<=binStart+v.byteOffset+v.byteLength);const out=[];for(let i=0;i<a.count*n;i++){const p=start+i*bytes;out.push(a.componentType===5126?file.readFloatLE(p):a.componentType===5125?file.readUInt32LE(p):file.readUInt16LE(p));}assert.ok(out.every(Number.isFinite));return out;}
 let triangles=0;for(const mesh of j.meshes)for(const p of mesh.primitives){const pos=values(p.attributes.POSITION),norm=values(p.attributes.NORMAL),ix=values(p.indices);assert.equal(pos.length,norm.length);assert.equal(ix.length%3,0);assert.ok(ix.every(i=>Number.isInteger(i)&&i>=0&&i<pos.length/3));triangles+=ix.length/3;assert.ok(j.materials[p.material]);}
 assert.equal(triangles,m.triangles);const ancestors=new Set();function visit(id){assert.ok(j.nodes[id]);assert.ok(!ancestors.has(id),'cyclic hierarchy');ancestors.add(id);for(const c of j.nodes[id].children??[])visit(c);ancestors.delete(id);}for(const n of j.scenes[j.scene].nodes)visit(n);
 for(const anim of j.animations??[])for(const c of anim.channels){assert.ok(j.nodes[c.target.node]);const s=anim.samplers[c.sampler],t=values(s.input),q=values(s.output);assert.equal(q.length,t.length*4);assert.ok(t.every((x,i)=>!i||x>t[i-1]));for(let i=0;i<q.length;i+=4)assert.ok(Math.abs(Math.hypot(...q.slice(i,i+4))-1)<.0001);}
 const bab=JSON.parse(fs.readFileSync(path.join(root,m.preview)));assert.equal(bab.meshes.length,m.meshes);
 report.models.push({id:m.id,bytes:file.length,triangles,animations:(j.animations??[]).map(a=>a.name),valid:true});
}
const grids={'journalists-v1.png':[3,2],'infrastructure-v1.png':[3,3],'upgrades-v1.png':[3,3],'deities-v1.png':[3,1],'effects-v1.png':[3,4],'newspaper-illustrations-v1.png':[2,2]};
const atlas={};
for(const [name,[cols,rows]] of Object.entries(grids)){
 const p=path.join(root,'sprites',name);if(!fs.existsSync(p))continue;
 const b=fs.readFileSync(p);assert.equal(b.toString('ascii',1,4),'PNG');const width=b.readUInt32BE(16),height=b.readUInt32BE(20),depth=b[24],color=b[25],interlace=b[28];
 let transparent=null,solid=null,visible=0,maxAlpha=0;assert.equal(depth,8);assert.equal(color,6,'sprite must have actual RGBA');assert.equal(interlace,0);
 const chunks=[];for(let off=8;off<b.length;){const len=b.readUInt32BE(off),type=b.toString('ascii',off+4,off+8);if(type==='IDAT')chunks.push(b.subarray(off+8,off+8+len));off+=12+len;}
 const raw=zlib.inflateSync(Buffer.concat(chunks)),stride=width*4,prev=Buffer.alloc(stride);transparent=0;solid=0;
 for(let y=0;y<height;y++){const type=raw[y*(stride+1)],row=raw.subarray(y*(stride+1)+1,(y+1)*(stride+1));for(let x=0;x<stride;x++){const left=x>=4?row[x-4]:0,up=prev[x],ul=x>=4?prev[x-4]:0;let filter=0;if(type===1)filter=left;else if(type===2)filter=up;else if(type===3)filter=Math.floor((left+up)/2);else if(type===4){const p=left+up-ul,dl=Math.abs(p-left),du=Math.abs(p-up),dc=Math.abs(p-ul);filter=dl<=du&&dl<=dc?left:du<=dc?up:ul;}else assert.equal(type,0);row[x]=(row[x]+filter)&255;}for(let x=3;x<stride;x+=4){if(row[x]===0)transparent++;if(row[x]===255)solid++;if(row[x]>=200)visible++;maxAlpha=Math.max(maxAlpha,row[x]);}row.copy(prev);}
 const isPlate=name==='newspaper-illustrations-v1.png';
 assert.ok(transparent>width*height*.05,`background is not transparent: ${name}`);assert.ok(visible>width*height*.03,`no visible sprite content: ${name}, max alpha ${maxAlpha}`);
 const xEdges=name==='infrastructure-v1.png'?[0,430/1280,850/1280,1]:Array.from({length:cols+1},(_,i)=>i/cols);
 const yEdges=name==='infrastructure-v1.png'?[0,445/1280,850/1280,1]:Array.from({length:rows+1},(_,i)=>i/rows);
 const cells=[];for(let row=0;row<rows;row++)for(let col=0;col<cols;col++){const x=Math.round(xEdges[col]*width),y=Math.round(yEdges[row]*height);cells.push({col,row,rect:[x,y,Math.round(xEdges[col+1]*width)-x,Math.round(yEdges[row+1]*height)-y]});}
 if(isPlate){const plates=[[40,41,688,435],[809,41,689,435],[40,540,688,443],[809,540,689,443]];for(let i=0;i<cells.length;i++)cells[i].rect=plates[i].map((n,j)=>Math.round(n*(j%2===0?width/1536:height/1024)));}
 atlas[name]={width,height,cols,rows,cells,kind:isPlate?'rectangular editorial plates':'transparent cutouts'};report.sprites.push({name,width,height,alpha:transparent>0,transparentPixels:transparent,opaquePixels:solid,visiblePixels:visible,maxAlpha,kind:atlas[name].kind});
}
fs.writeFileSync(path.join(root,'sprites/atlas.json'),JSON.stringify(atlas,null,2));fs.writeFileSync(path.join(root,'VALIDATION.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify({models:report.models.length,sprites:report.sprites.length,triangles:report.models.reduce((a,b)=>a+b.triangles,0),glbBytes:report.models.reduce((a,b)=>a+b.bytes,0),passed:true}));
