import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import {
  NullEngine,
  Scene,
  TransformNode,
  MeshBuilder,
  StandardMaterial,
  Color3,
  GlowLayer,
} from '@babylonjs/core';
import { LoadAssetContainerAsync, PBRMaterial } from '../lib/game/babylon.ts';
const { OrderModels } = await import('../lib/game/order-models.ts');
const { ChallengeModels } = await import('../lib/game/challenge-models.ts');
const { buildingCenter } = await import('../lib/game/transport.ts');
const { roomCapacity } = await import('../lib/game/community-layout.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}
function workshop(scene) {
  const materials = new Map(),
    w = {
      scene,
      glow: new GlowLayer('glow', scene),
      mat(c) {
        if (!materials.has(c)) {
          const m = new StandardMaterial(c, scene);
          m.diffuseColor = Color3.FromHexString(c);
          materials.set(c, m);
        }
        return materials.get(c);
      },
    };
  const finish = (m, x, y, z, c, p) => {
    m.position.set(x, y, z);
    m.parent = p;
    m.material = w.mat(c);
    return m;
  };
  w.box = (n, width, height, depth, x, y, z, c, p) =>
    finish(
      MeshBuilder.CreateBox(n, { width, height, depth }, scene),
      x,
      y,
      z,
      c,
      p,
    );
  w.cylinder = (
    n,
    diameter,
    height,
    x,
    y,
    z,
    c,
    p,
    top = diameter,
    sides = 10,
  ) =>
    finish(
      MeshBuilder.CreateCylinder(
        n,
        {
          diameterBottom: diameter,
          diameterTop: top,
          height,
          tessellation: sides,
        },
        scene,
      ),
      x,
      y,
      z,
      c,
      p,
    );
  w.sphere = (n, diameter, x, y, z, c, p) =>
    finish(
      MeshBuilder.CreateSphere(n, { diameter, segments: 10 }, scene),
      x,
      y,
      z,
      c,
      p,
    );
  return w;
}

test('quarters Cycles-baked 3D PBR model has finite geometry inside its footprint', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine),
      root = new TransformNode('quarters', scene),
      models = new ChallengeModels(scene, { addShadowCaster() {} }, localBabylonLoader);
    assert.equal(await models.attach({ id: 1, kind: 'quarters', layer: 'underground', level: 1 }, root, 4), true);
    const heroParts = root.getChildMeshes().filter((m) => m.name === 'challenge-part');
    assert.equal(heroParts.length, 1);
    assert.ok(heroParts[0].material instanceof PBRMaterial);
    for (const mesh of heroParts) {
      mesh.computeWorldMatrix(true);
      const b = mesh.getBoundingInfo().boundingBox;
      assert.ok(
        [b.minimumWorld.x, b.maximumWorld.y, b.maximumWorld.z].every(
          Number.isFinite,
        ),
      );
      assert.ok(b.minimumWorld.x >= -2.15 && b.maximumWorld.x <= 2.15);
      assert.ok(b.minimumWorld.z >= -2.15 && b.maximumWorld.z <= 2.15);
    }
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('followers move to assigned rooms, stay individually pickable, and repeated pose changes release meshes', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine),
      shadows = new Set(),
      models = new OrderModels(workshop(scene), {
        addShadowCaster: (m) => shadows.add(m),
        removeShadowCaster: (m) => shadows.delete(m),
      });
    const buildings = [
      { id: 1, kind: 'statue', layer:'underground', x: 14, z: 17, rotation: 0 },
      { id: 2, kind: 'library', layer:'underground', x: 14, z: 22, rotation: 0 },
    ];
    const f = {
        id: 3,
        statueId: 1,
        life: { activity: 'praying', workplaceId: 1 },
      },
      s = { buildings, order: { followers: [f] }, vip: [], tick: 1800 };
    models.sync(s, true);
    let actor = scene.getTransformNodeByName('order-follower-3');
    assert.ok(
      actor.getChildMeshes().every((m) => m.metadata.orderFollower === 3),
    );
    const before = actor.position.clone();
    for (let i = 0; i < 12; i++) {
      f.life.activity = i % 2 ? 'praying' : 'researching';
      f.life.workplaceId = i % 2 ? 1 : 2;
      s.tick+=10;models.sync(s, true);
      assert.ok(scene.meshes.length < 25);
      assert.equal(scene.meshes.length, shadows.size);
    }
    f.life.activity = 'researching';
    f.life.workplaceId = 2;
    for(let i=0;i<160;i++){s.tick++;models.sync(s,true);}
    actor = scene.getTransformNodeByName('order-follower-3');
    assert.notEqual(actor.position.z, before.z);
    assert.ok(
      Math.abs(actor.position.z - buildingCenter(buildings[1], 'legacy').z) < 2,
    );
    models.sync(s, true, (b) => b.id === 1);
    assert.equal(actor.isEnabled(), false);
    models.dispose();
    assert.equal(scene.meshes.length, 0);
    assert.equal(shadows.size, 0);
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('capacity upgrades separate resting occupants across vertical bunks', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine),
      w = workshop(scene);
    const quarters = {
      id: 5,
      kind: 'quarters',
      x: 12,
      z: 20,
      rotation: 1,
      level: 3,
      upgrades: [
        { branch: 'capacity', gain: 0.22 },
        { branch: 'capacity', gain: 0.24 },
      ],
    };
    const capacity = roomCapacity(quarters);
    assert.equal(capacity, 9);
    const shadows = new Set(),
      models = new OrderModels(w, {
        addShadowCaster: (m) => shadows.add(m),
        removeShadowCaster: (m) => shadows.delete(m),
      });
    const followers = Array.from({ length: capacity }, (_, i) => ({
      id: i + 1,
      statueId: 1,
      life: { activity: 'resting', workplaceId: 5 },
    }));
    models.sync(
      { buildings: [quarters], order: { followers }, vip: [], tick: 0 },
      true,
    );
    const positions = followers.map(
      (f) => scene.getTransformNodeByName(`order-follower-${f.id}`).position,
    );
    assert.equal(
      new Set(positions.map((p) => p.asArray().join(','))).size,
      capacity,
    );
    assert.ok(positions[6].y > positions[0].y + 1);
    models.dispose();
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('followers use the lift between rooms and loading another island recreates their positions',()=>{
 const engine=new NullEngine();
 try{
  const scene=new Scene(engine),shadows=new Set(),models=new OrderModels(workshop(scene),{addShadowCaster:m=>shadows.add(m),removeShadowCaster:m=>shadows.delete(m)});
  const s={revision:1,tick:0,challenge:{dungeon:{rooms:[{id:1,x:8192,z:32,size:16}],active:0}},buildings:[
   {id:1,kind:'entrance',layer:'surface',x:12,z:19,rotation:0},
   {id:2,kind:'statue',layer:'underground',x:12,z:17,rotation:0},
   {id:3,kind:'quarters',layer:'underground',x:8199,z:45,rotation:0},
  ],order:{followers:[{id:10,statueId:2,appearance:{color:1,isDwarf:false},life:{activity:'praying',workplaceId:2}}]},vip:[]};
  models.sync(s,true);const actor=scene.getTransformNodeByName('order-follower-10');
  s.order.followers[0].life={activity:'resting',workplaceId:3};
  let hiddenAtLift=false;
  for(let i=0;i<200;i++){s.tick++;models.sync(s,true);if(!actor.isEnabled())hiddenAtLift=true;}
  assert.ok(hiddenAtLift);assert.ok(actor.position.x>10000);assert.ok(actor.isEnabled());
  const loaded=structuredClone(s);loaded.order.followers[0].life={activity:'praying',workplaceId:2};models.sync(loaded,true);
  assert.ok(actor.isDisposed());assert.ok(scene.getTransformNodeByName('order-follower-10').position.x<100);
  assert.equal(scene.meshes.length,shadows.size);models.dispose();assert.equal(shadows.size,0);scene.dispose();
 }finally{engine.dispose();}
});
