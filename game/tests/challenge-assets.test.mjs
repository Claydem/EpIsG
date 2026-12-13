import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {NullEngine} from '@babylonjs/core/Engines/nullEngine.js';
import {Scene,LoadAssetContainerAsync,Vector3} from '../lib/game/babylon.ts';

import {flattenPrototype} from '../lib/game/asset-geometry.ts';
test('integrated Babylon prototypes load, flatten and instantiate with finite bounds',async()=>{
 const engine=new NullEngine();try{for(const file of ['seawall','pump-station','weather-station','press-center','news-office','beach-zone','open-air-stage','museum','sealed-entrance','deity-cthulhu','deity-moloch','deity-dagon','cafe-l2','cafe-l3','generator-l2','generator-l3']){
 const scene=new Scene(engine),raw=fs.readFileSync(new URL('../public/art/challenge/models/'+file+'.babylon',import.meta.url),'utf8');
 const assets=await LoadAssetContainerAsync('data:'+raw,scene,{pluginExtension:'.babylon'});assets.addAllToScene();const parts=flattenPrototype(assets);assert.ok(parts.length>0);
 let min=new Vector3(Infinity,Infinity,Infinity),max=new Vector3(-Infinity,-Infinity,-Infinity);for(const merged of parts){assert.ok(merged);merged.computeWorldMatrix(true);const box=merged.getBoundingInfo().boundingBox;min=Vector3.Minimize(min,box.minimumWorld);max=Vector3.Maximize(max,box.maximumWorld);merged.setEnabled(false);const instance=merged.createInstance('test-instance');instance.setEnabled(true);assert.ok(instance.isEnabled());assert.ok(instance.getTotalVertices()>0);}assert.ok(max.x-min.x>0&&max.y-min.y>0&&max.z-min.z>0,file);assert.ok([min.x,min.y,min.z,max.x,max.y,max.z].every(Number.isFinite));scene.dispose();}
 }finally{engine.dispose();}
});
