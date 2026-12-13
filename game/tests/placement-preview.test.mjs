import test from 'node:test';
import assert from 'node:assert/strict';
import './audit-loader.mjs';
import { NullEngine, Scene, TransformNode, MeshBuilder, StandardMaterial, Vector3 } from '@babylonjs/core';
import { PlacementPreview } from '../lib/game/placement-preview.ts';

test('moving previews share assets, rotate independently and release all temporary meshes on cancellation',()=>{
 const engine=new NullEngine();try{
  const scene=new Scene(engine),source=new TransformNode('building',scene),part=MeshBuilder.CreateBox('body',{},scene);
  part.parent=source;part.material=new StandardMaterial('wood',scene);source.position.set(2,1,3);
  const baseline=scene.meshes.length;
  for(let i=0;i<30;i++){
   const preview=new PlacementPreview(source);preview.show(new Vector3(8,1,10),3);
   assert.equal(preview.root.rotation.y,Math.PI*1.5);assert.equal(source.rotation.y,0);
   assert.deepEqual(source.position.asArray(),[2,1,3]);assert.equal(preview.root.getChildMeshes()[0].geometry,part.geometry);
   assert.equal(preview.root.getChildMeshes()[0].isPickable,false);
   preview.hide();assert.equal(preview.root.isEnabled(),false);
   preview.show(new Vector3(8,1,10),3);assert.equal(preview.root.isEnabled(),true);preview.dispose();
   assert.equal(scene.meshes.length,baseline);assert.equal(part.isDisposed(),false);assert.equal(scene.materials.length,1);
  }
  scene.dispose();
 }finally{engine.dispose();}
});
