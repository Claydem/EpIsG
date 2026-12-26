import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  LoadAssetContainerAsync,
  Scene,
  ShaderMaterial,
  TransformNode,
  Vector3,
} from '../lib/game/babylon.ts';
import { flattenPrototype } from '../lib/game/asset-geometry.ts';

const { ChallengeModels } = await import('../lib/game/challenge-models.ts');
const {
  getBuildingShaderBank,
  updateBuildingShaders,
  disposeBuildingShaderBank,
} = await import('../lib/game/building-shaders.ts');
const { updateLiveBuildingRigs } = await import('../lib/game/building-animations.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

test('split animated building sub-prototypes load with finite bounds and share parent 2K textures', async () => {
  const engine = new NullEngine();
  try {
    const cases = [
      ['carousel-rotor', 'carousel-albedo.webp'],
      ['carousel-hippo-a', 'carousel-albedo.webp'],
      ['carousel-hippo-b', 'carousel-albedo.webp'],
      ['pump-flywheel', 'pump-station-albedo.webp'],
      ['weather-anemometer', 'weather-station-albedo.webp'],
      ['weather-vane', 'weather-station-albedo.webp'],
      ['airport-radar', 'airport-albedo.webp'],
      ['airport-windsock', 'airport-albedo.webp'],
    ];
    for (const [file, expectedTex] of cases) {
      const scene = new Scene(engine);
      const container = await localBabylonLoader(`/art/challenge/models/${file}.babylon`, scene);
      container.addAllToScene();
      const parts = flattenPrototype(container);
      assert.equal(parts.length, 1, `${file} should flatten to 1 draw call`);
      const p = parts[0];
      p.computeWorldMatrix(true);
      const box = p.getBoundingInfo().boundingBox;
      assert.ok(p.getTotalVertices() >= 24, `${file} vertex count >= 24`);
      assert.ok(
        box.maximumWorld.x - box.minimumWorld.x > 0 &&
          box.maximumWorld.y - box.minimumWorld.y > 0 &&
          box.maximumWorld.z - box.minimumWorld.z > 0,
        `${file} positive 3D bounds`,
      );
      assert.equal(p.material?.diffuseTexture?.name, expectedTex, `${file} shares parent atlas`);
      scene.dispose();
    }
  } finally {
    engine.dispose();
  }
});

test('shared building GLSL shader bank reuses per-scene instances and disposes cleanly', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const bankA = getBuildingShaderBank(scene);
    const bankB = getBuildingShaderBank(scene);
    assert.strictEqual(bankA, bankB, 'shader bank is singleton per scene');
    assert.equal(bankA.all.length, 13);
    assert.ok(bankA.all.every((m) => m instanceof ShaderMaterial));

    updateBuildingShaders(scene, 4.25, 0.3, 0.8, new Vector3(10, 14, -18));
    assert.equal(scene.materials.length, 13);

    disposeBuildingShaderBank(scene);
    assert.equal(scene.materials.length, 0, 'disposeBuildingShaderBank releases all 13 shaders');
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('carousel, pump, weatherStation, deities & Sector I–V live rigs animate accurately with zero GPU leaks', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const models = new ChallengeModels(scene, { addShadowCaster() {} }, localBabylonLoader);

    // Warm shader bank once so baseline reflects shared scene shaders
    getBuildingShaderBank(scene);

    const targets = [
      { id: 1, kind: 'statue', god: 'moloch', span: 4, tag: 'deity-moloch' },
      { id: 2, kind: 'statue', god: 'cthulhu', span: 4, tag: 'deity-cthulhu' },
      { id: 3, kind: 'statue', god: 'dagon', span: 4, tag: 'deity-dagon' },
      { id: 4, kind: 'carousel', span: 6, tag: 'carousel' },
      { id: 5, kind: 'pump', span: 4, tag: 'pump' },
      { id: 6, kind: 'weatherStation', span: 4, tag: 'weatherStation' },
      { id: 7, kind: 'newsOffice', span: 4, tag: 'newsOffice' },
      { id: 8, kind: 'airport', span: 6, tag: 'airport' },
      { id: 9, kind: 'water', span: 2, tag: 'water' },
      { id: 10, kind: 'miniGolf', span: 4, tag: 'miniGolf' },
      { id: 11, kind: 'lookout', span: 4, tag: 'lookout' },
      { id: 12, kind: 'chapel', span: 4, tag: 'chapel' },
      { id: 13, kind: 'cafe', span: 4, tag: 'cafe' },
      { id: 14, kind: 'house', span: 4, tag: 'house' },
      { id: 15, kind: 'bungalow', span: 4, tag: 'bungalow' },
      { id: 16, kind: 'museum', span: 4, tag: 'museum' },
      { id: 17, kind: 'garden', span: 2, tag: 'garden' },
      { id: 18, kind: 'pier', span: 4, tag: 'pier' },
      { id: 19, kind: 'beach', span: 4, tag: 'beach' },
      { id: 20, kind: 'ringToss', span: 4, tag: 'ringToss' },
      { id: 21, kind: 'lemonade', span: 2, tag: 'lemonade' },
      { id: 22, kind: 'gift', span: 2, tag: 'gift' },
      { id: 23, kind: 'warehouse', span: 4, tag: 'warehouse' },
      { id: 24, kind: 'staff', span: 4, tag: 'staff' },
      { id: 25, kind: 'seawall', span: 2, tag: 'seawall' },
      { id: 26, kind: 'lamp', span: 2, tag: 'lamp' },
      { id: 27, kind: 'toilet', span: 2, tag: 'toilet' },
      { id: 28, kind: 'generator', span: 4, tag: 'generator' },
      { id: 29, kind: 'pressCenter', span: 4, tag: 'pressCenter' },
      { id: 30, kind: 'stage', span: 4, tag: 'stage' },
      { id: 31, kind: 'casino', span: 6, tag: 'casino' },
      { id: 32, kind: 'hall', span: 6, tag: 'hall' },
      { id: 33, kind: 'library', span: 4, tag: 'library' },
      { id: 34, kind: 'quarters', span: 4, tag: 'quarters' },
      { id: 35, kind: 'entrance', span: 2, tag: 'entrance' },
      { id: 36, kind: 'sealedEntrance', span: 2, tag: 'sealedEntrance' },
    ];

    for (const t of targets) {
      // Warm cached prototypes once
      const warm = new TransformNode(`warm-${t.tag}`, scene);
      assert.equal(await models.attach({ id: t.id, kind: t.kind, god: t.god, level: 1 }, warm, t.span), true);
      warm.dispose();

      const baseMeshes = scene.meshes.length;
      const baseMats = scene.materials.length;
      const baseTextures = scene.textures.length;

      for (let cycle = 0; cycle < 2; cycle++) {
        const root = new TransformNode(`test-${t.tag}-${cycle}`, scene);
        assert.equal(
          await models.attach({ id: t.id + cycle * 100, kind: t.kind, god: t.god, level: 1 }, root, t.span),
          true,
        );
        const rig = root.getDescendants(false).find((n) => n.name === `bldg-rig-${t.tag}`);
        assert.ok(rig, `Expected live rig node bldg-rig-${t.tag}`);

        // Run multi-step animation checks
        updateLiveBuildingRigs(root, 0.0, { daylight: 0.9, storm: 0.0, operating: true });
        updateLiveBuildingRigs(root, 0.05, { daylight: 0.9, storm: 0.0, operating: true });
        updateLiveBuildingRigs(root, 0.1, { daylight: 0.2, storm: 0.0, operating: true });

        if (t.tag === 'carousel') {
          const rotor = rig.getDescendants(false).find((n) => n.name === 'carousel-rotor-pivot');
          const hippoA = rig.getDescendants(false).find((n) => n.name === 'carousel-hippo-a-pivot');
          const hippoB = rig.getDescendants(false).find((n) => n.name === 'carousel-hippo-b-pivot');
          assert.ok(rotor && hippoA && hippoB, 'carousel animated pivots present');
          assert.ok(rotor.rotation.y > 0.04, 'carousel rotor spins');
          assert.ok(Math.abs(hippoA.position.y) > 0.01, 'carousel hippo-a gallops');
          assert.ok(Math.abs(hippoA.position.y + hippoB.position.y) < 1e-6, 'carousel hippocampi gallop out of phase');
        }

        if (t.tag === 'pump') {
          const fw = rig.getDescendants(false).find((n) => n.name === 'pump-flywheel-pivot');
          const sump = rig.getDescendants(false).find((n) => n.name === 'pump-sump-water');
          assert.ok(fw && sump, 'pump flywheel & caustic sump water present');
          assert.ok(fw.rotation.x > 0.2, 'pump flywheel rotates around X axis');
          assert.equal(sump.material?.name, 'sh-sump-water');
        }

        if (t.tag === 'weatherStation') {
          const anem = rig.getDescendants(false).find((n) => n.name === 'weather-anemometer-pivot');
          const vane = rig.getDescendants(false).find((n) => n.name === 'weather-vane-pivot');
          const minHand = rig.getDescendants(false).find((n) => n.name === 'weather-clock-minute-hand');
          const baroHand = rig.getDescendants(false).find((n) => n.name === 'weather-clock-accent-hand');
          assert.ok(anem && vane && minHand && baroHand, 'weatherStation anemometer, vane & live clock/barometer hands present');
          const calmStart = anem.rotation.y;
          updateLiveBuildingRigs(root, 0.2, { daylight: 0.8, dayPhase: 0.25, storm: 0.0, operating: true });
          const calmDelta = anem.rotation.y - calmStart;
          const m1 = minHand.rotation.z;
          const b1 = baroHand.rotation.z;
          const stormStart = anem.rotation.y;
          updateLiveBuildingRigs(root, 0.3, { daylight: 0.4, dayPhase: 0.26, storm: 1.0, operating: true });
          const stormDelta = anem.rotation.y - stormStart;
          assert.ok(stormDelta > calmDelta * 2.5, 'anemometer accelerates dramatically in storms');
          assert.notEqual(minHand.rotation.z, m1, 'weatherStation clock minute hand tracks live dayPhase');
          assert.notEqual(baroHand.rotation.z, b1, 'weatherStation barometer needle responds to storm pressure');
        }

        if (t.tag === 'newsOffice') {
          const hrHand = rig.getDescendants(false).find((n) => n.name === 'news-clock-hour-hand');
          const minHand = rig.getDescendants(false).find((n) => n.name === 'news-clock-minute-hand');
          assert.ok(hrHand && minHand, 'newsOffice live clock tower hands present');
          updateLiveBuildingRigs(root, 0.2, { daylight: 0.8, dayPhase: 0.5, storm: 0.0, operating: true });
          const mNoon = minHand.rotation.z;
          updateLiveBuildingRigs(root, 0.3, { daylight: 0.8, dayPhase: 0.52, storm: 0.0, operating: true });
          assert.notEqual(minHand.rotation.z, mNoon, 'newsOffice clock tower hand moves with dayPhase');
        }

        if (t.tag === 'airport') {
          const radar = rig.getDescendants(false).find((n) => n.name === 'airport-radar-pivot');
          const sock = rig.getDescendants(false).find((n) => n.name === 'airport-windsock-pivot');
          assert.ok(radar && sock, 'airport radar & windsock pivots present');
          assert.ok(radar.rotation.y > 0.05, 'airport marine radar spins continuously');
        }

        if (t.tag === 'deity-moloch') {
          const chestFlames = rig.getChildMeshes(false, (m) => m.name.startsWith('moloch-chest-fire-'));
          assert.ok(chestFlames.length >= 4, 'moloch has multi-layer chest furnace GLSL flames');
          assert.ok(chestFlames.every((m) => m.material?.name === 'sh-fire-inferno'));
        }

        if (t.tag === 'deity-cthulhu') {
          const halo = rig.getChildMeshes(false, (m) => m.name === 'cthulhu-halo-aura')[0];
          assert.ok(halo && halo.material?.name === 'sh-aura-emerald');
          assert.ok(halo.rotation.z > 0.02, 'cthulhu halo aura rotates');
        }

        if (t.tag === 'deity-dagon') {
          const vortex = rig.getChildMeshes(false, (m) => m.name === 'dagon-bowl-vortex')[0];
          assert.ok(vortex && vortex.material?.name === 'sh-aura-cyan');
          assert.ok(vortex.rotation.y < -0.05, 'dagon bowl vortex swirls');
        }

        if (t.tag === 'generator') {
          const arcNode = rig.getDescendants(false).find((n) => n.name === 'gen-plasma-0');
          assert.ok(arcNode && arcNode.isEnabled());
          updateLiveBuildingRigs(root, 0.2, { daylight: 0.8, storm: 0.5, operating: false });
          assert.equal(arcNode.isEnabled(), false, 'generator plasma arcs shut off when not operating');
        }

        // Disabled root (opposite layer) must cleanly skip updates
        root.setEnabled(false);
        updateLiveBuildingRigs(root, 1.5, { daylight: 0.5, storm: 0.0, operating: true });
        root.dispose();
      }

      assert.equal(scene.meshes.length, baseMeshes, `Mesh leak detected on ${t.tag}`);
      assert.equal(scene.materials.length, baseMats, `Material leak detected on ${t.tag}`);
      assert.equal(scene.textures.length, baseTextures, `Texture leak detected on ${t.tag}`);
    }

    scene.dispose();
  } finally {
    engine.dispose();
  }
});
