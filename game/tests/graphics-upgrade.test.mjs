import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  GlowLayer,
  LoadAssetContainerAsync,
  Mesh,
  Scene,
} from '../lib/game/babylon.ts';
import { createCampaignState } from '../lib/game/campaign.ts';

const { NatureModels } = await import('../lib/game/nature-models.ts');
const { AmbientEffects } = await import('../lib/game/ambient-effects.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

test('NatureModels spawns zero primitive fallbacks, streams Cycles nature-pack into 1 shared atlas, and disposes cleanly', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const nature = new NatureModels(scene);
    nature.rebuild('legacy', true);
    assert.equal(scene.meshes.length, 0, 'no legacy primitive flora flashed before nature-pack loads');

    const loaded = await nature.loadBakedPack('/art/challenge/models/nature-pack.babylon', localBabylonLoader);
    assert.equal(loaded, true, 'nature-pack.babylon loaded cleanly');

    const sourceMeshes = scene.meshes.filter((m) => m instanceof Mesh && m.name.startsWith('nature-proto-'));
    assert.ok(sourceMeshes.length >= 10 && sourceMeshes.length <= 16, `expected 10-16 prototypes, got ${sourceMeshes.length}`);
    assert.equal(scene.materials.length, 1, 'all baked nature prototypes share one 2K Cycles atlas material');
    assert.ok(scene.meshes.length > 50, 'island should spawn instanced palms, bushes, and headlands');

    const state = createCampaignState();
    nature.syncVisibility(true, 4, state.buildings, 'legacy');
    nature.animate(1.5, 0, false);
    nature.animate(3.2, 1, false);
    nature.setSurface(false);
    assert.ok(scene.meshes.every((m) => !m.isEnabled() || m.name.startsWith('nature-proto-')), 'underground hides all surface nature');

    nature.dispose();
    assert.equal(scene.meshes.length, 0, 'nature dispose releases all prototypes and instances');
    assert.equal(scene.materials.length, 0, 'nature dispose releases its material');
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('AmbientEffects scales with quality, tracks day/night/storm/underground and disposes cleanly', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const glow = new GlowLayer('test-glow', scene);
    const ambient = new AmbientEffects(scene, glow);
    ambient.setQuality('high');
    ambient.setState('surface', 1, 0);
    assert.ok(scene.meshes.some((m) => m.name.startsWith('seagull-') && m.isEnabled() && m.isVisible), 'daytime activates gliding seagulls');
    assert.ok(scene.meshes.every((m) => !m.name.startsWith('rain-') || !m.isVisible || !m.isEnabled()), 'clear weather hides rain');

    ambient.setState('surface', 0.1, 1);
    assert.ok(scene.meshes.some((m) => m.name.startsWith('rain-') && m.isVisible && m.isEnabled()), 'active storm enables rain streaks');

    ambient.setState('underground', 1, 0);
    assert.ok(scene.meshes.some((m) => m.name.startsWith('crypt-mote-') && m.isVisible && m.isEnabled()), 'underground enables arcane motes');

    ambient.setState('surface', 1, 0);
    const buildings = [
      { id: 1, kind: 'cafe', x: 18, z: 18, layer: 'surface', rotation: 0, earned: 0, served: 0, price: 20, level: 1, damage: 0, upgrades: [] },
      { id: 2, kind: 'generator', x: 20, z: 18, layer: 'surface', rotation: 0, earned: 0, served: 0, price: 0, level: 1, damage: 0, upgrades: [] },
    ];
    ambient.syncEmitters(buildings, 'legacy');
    assert.equal(scene.meshes.filter((m) => m.name.startsWith('puff-')).length, 6, 'operating cafe & generator spawn chimney puffs');

    ambient.animate(2.5, 0.016, 0, 0, false);
    ambient.setState('underground', 0.2, 0);
    ambient.animate(4.0, 0.016, 2, -2, false);

    ambient.setQuality('low');
    ambient.setState('surface', 0.1, 1);
    const lowRain = scene.meshes.filter((m) => m.name.startsWith('rain-') && m.isVisible && m.isEnabled()).length;
    ambient.setQuality('high');
    ambient.setState('surface', 0.1, 1);
    const highRain = scene.meshes.filter((m) => m.name.startsWith('rain-') && m.isVisible && m.isEnabled()).length;
    assert.ok(highRain > lowRain, 'high quality renders more rain streaks than low quality');

    ambient.dispose();
    assert.equal(scene.meshes.length, 0, 'ambient dispose releases all prototypes and instances');
    assert.equal(scene.materials.length, 0, 'ambient dispose releases all materials');
    glow.dispose();
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
