import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  LoadAssetContainerAsync,
  PBRMaterial,
  Scene,
  TransformNode,
} from '../lib/game/babylon.ts';

const { ChallengeModels } = await import('../lib/game/challenge-models.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

test('Cycles-baked casino 3D PBR model fits the 3x3 plot with finite bounds and live animation rig', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const models = new ChallengeModels(scene, { addShadowCaster() {} }, localBabylonLoader);
    const root = new TransformNode('casino', scene);
    const attached = await models.attach({ id: 1, kind: 'casino', layer: 'surface', level: 1 }, root, 6);
    assert.equal(attached, true);

    const heroParts = root.getChildMeshes().filter((m) => m.name === 'challenge-part');
    assert.equal(heroParts.length, 1, 'casino renders as a single draw-call baked PBR hero');
    assert.ok(heroParts[0].material instanceof PBRMaterial, 'casino upgraded to PBRMaterial');
    assert.ok(heroParts[0].getTotalVertices() > 5000, 'casino has high-detail sculpted geometry');
    assert.ok(
      root.getDescendants(false).some((n) => n.name === 'bldg-rig-casino'),
      'casino attaches its live marquee/neon animation rig',
    );

    heroParts[0].computeWorldMatrix(true);
    const b = heroParts[0].getBoundingInfo().boundingBox;
    assert.ok([b.minimumWorld.x, b.maximumWorld.y, b.maximumWorld.z].every(Number.isFinite));
    assert.ok(b.minimumWorld.x >= -3.1 && b.maximumWorld.x <= 3.1, 'casino fits X plot bounds');
    assert.ok(b.minimumWorld.z >= -3.1 && b.maximumWorld.z <= 3.1, 'casino fits Z plot bounds');
    assert.ok(b.minimumWorld.y >= -0.05 && b.maximumWorld.y > 1.5, 'casino stands grounded above Y=0');

    scene.dispose();
  } finally {
    engine.dispose();
  }
});
