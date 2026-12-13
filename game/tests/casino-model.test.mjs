import test from 'node:test';
import assert from 'node:assert/strict';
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
const { createBuildingModel } = await import('../lib/game/building-models.ts');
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

test('casino upgrades change its silhouette, fit the plot and batch into five materials', () => {
  const engine = new NullEngine();
  try {
    const counts = [];
    for (const level of [1, 2, 3]) {
      const scene = new Scene(engine), root = new TransformNode('casino', scene);
      createBuildingModel(workshop(scene), root, 'casino', 6, level);
      const meshes = root.getChildMeshes(); counts.push(meshes.length);
      assert.ok(meshes.some(m => m.name === 'casino-roulette-crest'));
      assert.equal(meshes.some(m => m.name === 'casino-upper-salon'), level >= 2);
      assert.equal(meshes.filter(m => m.name === 'casino-crown-diamond').length, level === 3 ? 3 : 0);
      assert.ok(new Set(meshes.map(m => m.material)).size <= 5);
      for (const mesh of meshes) {
        mesh.computeWorldMatrix(true); const b = mesh.getBoundingInfo().boundingBox;
        assert.ok(mesh.getVerticesData('position').every(Number.isFinite));
        assert.ok(b.minimumWorld.x >= -3 && b.maximumWorld.x <= 3);
        assert.ok(b.minimumWorld.z >= -3 && b.maximumWorld.z <= 3);
        assert.ok(b.minimumWorld.y >= -.001 && b.maximumWorld.y < 5.2);
      }
      scene.dispose();
    }
    assert.ok(counts[1] > counts[0] && counts[2] > counts[1]);
  } finally { engine.dispose(); }
});
