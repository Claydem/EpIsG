import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import { AssetContainer } from '@babylonjs/core/assetContainer.js';
import { LoadAssetContainerAsync, Scene, MeshBuilder, StandardMaterial, TransformNode } from '../lib/game/babylon.ts';
const { VisitorModels } = await import('../lib/game/visitor-models.ts');
const { ChallengeModels } = await import('../lib/game/challenge-models.ts');
import { nextPaint } from '../lib/game/loading.ts';

test('visitor geometry is lazy, shared per style, and hidden arrivals do not build models',()=>{
 const engine=new NullEngine();try{
  const scene=new Scene(engine), models=new VisitorModels(scene);
  const base=scene.meshes.length;assert.equal(base,1);
  const guest={id:1,x:15,z:15,color:0,status:'walking'};
  models.sync([guest],false);assert.equal(scene.meshes.length,base);
  models.sync([guest],true);assert.equal(models.actors.size,1);
  const geometry=scene.geometries.length;
  models.sync([guest,{...guest,id:2}],true);assert.equal(models.actors.size,2);assert.equal(scene.geometries.length,geometry);
  models.sync([guest,{...guest,id:2,color:1}],true);assert.ok(scene.geometries.length>geometry);
  models.dispose();assert.equal(scene.meshes.length,0);scene.dispose();
 }finally{engine.dispose();}
});

test('failed model downloads can be retried without destroying the placeholder or caching the failure',async()=>{
 const engine=new NullEngine();const original=console.error;console.error=()=>{};
 try{
  const scene=new Scene(engine), root=new TransformNode('building',scene);
  const placeholder=MeshBuilder.CreateBox('placeholder',{},scene);placeholder.parent=root;
  let calls=0, mainCalls=0;
  const loader=async(url)=>{calls++;if(String(url).includes('pump-station')){mainCalls++;if(mainCalls===1)throw Error('temporary network failure');}
   const c=new AssetContainer(scene),mesh=MeshBuilder.CreateBox('model',{},scene);mesh.material=new StandardMaterial('model',scene);c.meshes.push(mesh);c.materials.push(mesh.material);c.removeAllFromScene();return c;
  };
  const models=new ChallengeModels(scene,{addShadowCaster(){}},loader);
  const building={kind:'pump',id:1,level:1};
  assert.equal(await models.attach(building,root,4),false);assert.equal(placeholder.isDisposed(),false);
  assert.equal(await models.attach(building,root,4),true);assert.equal(mainCalls,2);assert.ok(calls>=2);assert.equal(placeholder.isDisposed(),true);
  assert.ok(root.getChildMeshes().some(m=>m.name==='challenge-part'));
  scene.dispose();
 }finally{console.error=original;engine.dispose();}
});

test('late model completion cannot add assets to a disposed scene',async()=>{
 const engine=new NullEngine();try{
  const scene=new Scene(engine),root=new TransformNode('building',scene);
  let finish,added=0,disposed=0;
  const loader=()=>new Promise(resolve=>{finish=resolve;});
  const models=new ChallengeModels(scene,{addShadowCaster(){}},loader);
  const result=models.attach({kind:'pump',id:1,level:1},root,4);
  scene.dispose();finish({addAllToScene(){added++;},dispose(){disposed++;}});
  await result;assert.equal(added,0);assert.equal(disposed,1);
 }finally{engine.dispose();}
});

test('each installed deity has a distinct carved prototype and shares it across placements',async()=>{
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const models = new ChallengeModels(scene, {addShadowCaster(){}}, async (url, targetScene) => {
      if (typeof url !== 'string') throw new TypeError('Expected a local model path');
      const file = new URL('../public' + url, import.meta.url);
      return LoadAssetContainerAsync('data:' + await readFile(file, 'utf8'), targetScene, {pluginExtension: '.babylon'});
    });
    for (const god of ['cthulhu','moloch','dagon']) {
      const first = new TransformNode(god,scene);
      const second = new TransformNode(god + '-copy',scene);
      assert.equal(await models.attach({id:1,kind:'statue',god},first,4),true);
      assert.equal(await models.attach({id:2,kind:'statue',god},second,4),true);
      const pieces = first.getChildMeshes().filter(m => m.name === 'challenge-part');
      assert.equal(pieces.length, 1, god + ' single draw-call baked sculpture');
      assert.deepEqual(second.getChildMeshes().filter(m => m.name === 'challenge-part').map(m=>m.sourceMesh.uniqueId),pieces.map(m=>m.sourceMesh.uniqueId));
      assert.ok(first.getDescendants(false).some(n => n.name === `bldg-rig-deity-${god}`), god + ' live VFX rig attached');
      const hero = pieces[0];
      assert.ok(hero.getTotalVertices() > 10000, god + ' high-detail sculpted vertices');
      assert.equal(hero.material?.name, `deity_${god}_baked_hero`);
      assert.equal(hero.material.albedoTexture?.name, `deity-${god}-albedo.webp`);
      assert.equal(hero.material.bumpTexture?.name, `deity-${god}-normal.webp`);
      assert.equal(hero.material.reflectivityTexture?.name, `deity-${god}-spec.webp`);
      assert.equal(hero.material.emissiveTexture?.name, `deity-${god}-emissive.webp`);
      assert.equal(hero.material.enableSpecularAntiAliasing, true);
      assert.ok(pieces.every(mesh => mesh.isPickable && mesh.metadata.building === 1));
    }
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('an empty parsed model keeps the visible fallback and does not poison retries',async()=>{
 const engine=new NullEngine(),original=console.error;console.error=()=>{};
 try{
  const scene=new Scene(engine),root=new TransformNode('building',scene),placeholder=MeshBuilder.CreateBox('fallback',{},scene);
  placeholder.parent=root;let calls=0;
  const models=new ChallengeModels(scene,{addShadowCaster(){}},async()=>{
   calls++;const container=new AssetContainer(scene);
   if(calls>1){const mesh=MeshBuilder.CreateBox('valid-model',{},scene);mesh.material=new StandardMaterial('valid-material',scene);container.meshes.push(mesh);container.materials.push(mesh.material);container.removeAllFromScene();}
   return container;
  });
  assert.equal(await models.attach({id:1,kind:'statue',god:'moloch'},root,4),false);
  assert.equal(placeholder.isDisposed(),false);
  assert.equal(await models.attach({id:1,kind:'statue',god:'moloch'},root,4),true);
  assert.equal(placeholder.isDisposed(),true);assert.equal(calls,2);scene.dispose();
 }finally{console.error=original;engine.dispose();}
});

test('loading progress gets a paint opportunity and background tabs cannot stall activation',async()=>{
 const beforeRAF=globalThis.requestAnimationFrame,beforeCancel=globalThis.cancelAnimationFrame;
 const callbacks=new Map();let id=0;
 globalThis.requestAnimationFrame=fn=>{callbacks.set(++id,fn);return id;};
 globalThis.cancelAnimationFrame=key=>callbacks.delete(key);
 try{
  const first=nextPaint();callbacks.get(1)();callbacks.get(2)();await first;assert.equal(callbacks.size,0);
  await nextPaint();assert.equal(callbacks.size,0);
 }finally{globalThis.requestAnimationFrame=beforeRAF;globalThis.cancelAnimationFrame=beforeCancel;}
});
