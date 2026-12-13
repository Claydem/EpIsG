import test from 'node:test';
import assert from 'node:assert/strict';
import {
  NullEngine,
  Scene,
  MeshBuilder,
  TransformNode,
  Ray,
  Vector3,
} from '@babylonjs/core';
import { selectableEntity, visiblePickTarget } from '../lib/game/picking.ts';

test('underground picking ignores disabled surface parents and selects visible followers or VIPs', () => {
  const engine = new NullEngine();
  const scene = new Scene(engine);
  try {
    const surface = new TransformNode('surface', scene);
    const house = MeshBuilder.CreateBox('house', {}, scene);
    house.parent = surface;
    house.position.z = 2;
    house.metadata = { building: 1 };
    const follower = MeshBuilder.CreateBox('follower', {}, scene);
    follower.position.z = 4;
    follower.metadata = { statueGroup: 7 };
    house.computeWorldMatrix(true);
    follower.computeWorldMatrix(true);
    const ray = new Ray(Vector3.Zero(), new Vector3(0, 0, 1));
    assert.equal(scene.pickWithRay(ray, selectableEntity).pickedMesh, house);
    surface.setEnabled(false);
    assert.equal(scene.pickWithRay(ray, selectableEntity).pickedMesh, follower);
    follower.metadata = { orderVip: 'chef' };
    assert.equal(scene.pickWithRay(ray, selectableEntity).pickedMesh, follower);
    follower.isVisible = false;
    assert.equal(scene.pickWithRay(ray, selectableEntity).hit, false);
    follower.isVisible = true;
    follower.isPickable = false;
    assert.equal(scene.pickWithRay(ray, selectableEntity).hit, false);
    house.metadata = { terrain: true };
    assert.equal(visiblePickTarget(house), false);
  } finally {
    scene.dispose();
    engine.dispose();
  }
});
