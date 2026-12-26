import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import { LoadAssetContainerAsync, Scene, TransformNode, Vector3 } from '../lib/game/babylon.ts';
import { flattenPrototype } from '../lib/game/asset-geometry.ts';
const { ChallengeModels } = await import('../lib/game/challenge-models.ts');
const { animateMegaproject } = await import('../lib/game/megaproject-models.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

test('animated megaproject companion sub-models load, flatten and instantiate with finite bounds', async () => {
  const engine = new NullEngine();
  try {
    for (const file of [
      'neverland-wheel',
      'neverland-gondola',
      'neverland-coaster-car',
      'atlantis-islet-0',
      'atlantis-islet-1',
      'atlantis-islet-2',
      'eden-bear-body',
      'eden-bear-leg',
      'eden-wolf-body',
      'eden-wolf-leg',
      'eden-hare',
      'eden-bullfinch',
    ]) {
      const scene = new Scene(engine);
      const container = await localBabylonLoader('/art/challenge/models/' + file + '.babylon', scene);
      container.addAllToScene();
      const parts = flattenPrototype(container);
      assert.ok(parts.length > 0, file);
      let min = new Vector3(Infinity, Infinity, Infinity);
      let max = new Vector3(-Infinity, -Infinity, -Infinity);
      for (const p of parts) {
        p.computeWorldMatrix(true);
        const box = p.getBoundingInfo().boundingBox;
        min = Vector3.Minimize(min, box.minimumWorld);
        max = Vector3.Maximize(max, box.maximumWorld);
      }
      assert.ok(max.x - min.x > 0 && max.y - min.y > 0 && max.z - min.z > 0, file);
      assert.ok([min.x, min.y, min.z, max.x, max.y, max.z].every(Number.isFinite), file);
      scene.dispose();
    }
  } finally {
    engine.dispose();
  }
});

test('all three megaproject live rigs animate smoothly and dispose with zero mesh or material leaks', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const models = new ChallengeModels(scene, { addShadowCaster() {} }, localBabylonLoader);

    for (const [id, kind, span] of [
      [101, 'neverland', 14],
      [102, 'atlantis', 12],
      [103, 'eden', 12],
    ]) {
      // Warm up cached prototype once so baseline includes shared prototypes
      const warm = new TransformNode('warm-' + kind, scene);
      assert.equal(await models.attach({ id, kind, level: 1 }, warm, span), true);
      warm.dispose();

      const baseMeshes = scene.meshes.length;
      const baseMats = scene.materials.length;

      for (let cycle = 0; cycle < 2; cycle++) {
        const root = new TransformNode('mega-test-' + kind + '-' + cycle, scene);
        assert.equal(await models.attach({ id: id + cycle * 10, kind, level: 1 }, root, span), true);
        const rig = root.getDescendants(false).find((n) => n.name === 'mega-live-' + kind);
        assert.ok(rig, 'Expected live animation rig for ' + kind);

        // Animate across multiple timestamps and assert motion + finite coordinates
        animateMegaproject(root, 0.0);
        const snap0 = rig.getDescendants(false).map((n) => n.position.clone());
        animateMegaproject(root, 2.75);
        const snap1 = rig.getDescendants(false).map((n) => n.position.clone());
        animateMegaproject(root, 7.4);

        let moved = 0;
        for (let i = 0; i < snap0.length; i++) {
          assert.ok(
            Number.isFinite(snap1[i].x) && Number.isFinite(snap1[i].y) && Number.isFinite(snap1[i].z),
            `Non-finite animated position in ${kind}`,
          );
          if (Vector3.DistanceSquared(snap0[i], snap1[i]) > 1e-5) moved++;
        }
        assert.ok(moved > 5, `Expected animated motion in ${kind}, moved=${moved}`);

        // Hidden root (underground layer) must be a clean no-op
        root.setEnabled(false);
        animateMegaproject(root, 12.0);
        root.dispose();
      }

      assert.equal(scene.meshes.length, baseMeshes, `Mesh leak detected after disposing ${kind}`);
      assert.equal(scene.materials.length, baseMats, `Material leak detected after disposing ${kind}`);
    }
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
