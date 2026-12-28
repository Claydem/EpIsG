import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  LoadAssetContainerAsync,
  Mesh,
  Scene,
  ShaderMaterial,
  Vector3,
} from '../lib/game/babylon.ts';

const { createBedrock } = await import('../lib/game/environment.ts');
const { UndergroundModels } = await import('../lib/game/underground-models.ts');
const { disposeBuildingShaderBank } = await import('../lib/game/building-shaders.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

test('seamless Cycles-baked underground PBR texture maps exist as valid WebP assets', () => {
  const expected = [
    'cavern-floor-albedo.webp',
    'cavern-floor-normal.webp',
    'cavern-floor-roughness.webp',
    'cavern-rock-albedo.webp',
    'cavern-rock-normal.webp',
    'chamber-floor-albedo.webp',
    'chamber-floor-normal.webp',
  ];
  for (const fname of expected) {
    const p = new URL('../public/art/underground/' + fname, import.meta.url);
    assert.ok(fs.existsSync(p), `Missing underground PBR texture: ${fname}`);
    const buf = fs.readFileSync(p);
    assert.ok(buf.length > 4096, `Underground texture too small: ${fname} (${buf.length}B)`);
    assert.equal(buf.subarray(0, 4).toString('ascii'), 'RIFF', `${fname} RIFF header`);
    assert.equal(buf.subarray(8, 12).toString('ascii'), 'WEBP', `${fname} WEBP signature`);
  }
});

test('underground-pack.babylon contains all 8 sculpted 3D prototypes sharing one 2K Cycles atlas', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const container = await localBabylonLoader('/art/challenge/models/underground-pack.babylon', scene);
    container.addAllToScene();
    const expectedNames = [
      'ug-proto-cliff-0',
      'ug-proto-cliff-1',
      'ug-proto-stalagmite-0',
      'ug-proto-arch-0',
      'ug-proto-brazier-0',
      'ug-proto-crystal-0',
      'ug-proto-stairwell',
      'ug-proto-lift',
    ];
    assert.equal(container.materials.length, 1, 'all 8 underground prototypes share 1 atlas material');
    const mat = container.materials[0];
    assert.equal(mat.name, 'underground_pack_baked');
    assert.equal(mat.diffuseTexture?.name, 'underground-pack-albedo.webp');
    assert.equal(mat.bumpTexture?.name, 'underground-pack-normal.webp');
    assert.equal(mat.specularTexture?.name, 'underground-pack-spec.webp');
    assert.equal(mat.emissiveTexture?.name, 'underground-pack-emissive.webp');

    for (const nm of expectedNames) {
      const m = container.meshes.find((x) => x.name === nm);
      assert.ok(m instanceof Mesh, `Missing prototype ${nm}`);
      assert.ok(m.getTotalVertices() > 40, `${nm} has sculpted geometry`);
      m.computeWorldMatrix(true);
      const box = m.getBoundingInfo().boundingBox;
      assert.ok(
        box.maximumWorld.x - box.minimumWorld.x > 0 &&
          box.maximumWorld.y - box.minimumWorld.y > 0 &&
          box.maximumWorld.z - box.minimumWorld.z > 0,
        `${nm} finite positive 3D bounds`,
      );
    }
    container.dispose();
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('createBedrock shader compiles with normal-mapped PBR maps and disposes cleanly', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const mesh = createBedrock(scene, 'legacy');
    assert.ok(mesh.material instanceof ShaderMaterial);
    mesh.material.setFloat('time', 2.5);
    mesh.material.setVector3('lightPos', new Vector3(4, 14, -6));
    assert.equal(scene.textures.length, 4, 'bedrock binds 4 seamless PBR textures');

    mesh.material.dispose(false, true);
    mesh.dispose();
    assert.equal(scene.meshes.length, 0);
    assert.equal(scene.materials.length, 0);
    assert.equal(scene.textures.length, 0);
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('UndergroundModels hot-swaps 2K sculpted kit, builds perimeter/stairwells/chambers, and disposes with zero leaks', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const ug = new UndergroundModels(scene);
    ug.rebuildPerimeter('legacy');
    const entryMarker = ug.createEntryMarker(77);
    ug.buildChamber({ id: 1, x: 8216, z: 32, size: 16 }, 'legacy');

    const loaded = await ug.loadBakedPack('/art/challenge/models/underground-pack.babylon', localBabylonLoader);
    assert.equal(loaded, true, 'underground-pack.babylon loaded & hot-swapped');
    assert.equal(ug.hasBakedPack, true);

    ug.setMainCavernVisible(true);
    const arches = scene.meshes.filter((m) => m.name.startsWith('ug-arch-'));
    const braziers = scene.meshes.filter((m) => m.name.startsWith('ug-brazier-'));
    const crystals = scene.meshes.filter((m) => m.name.startsWith('ug-crystal-'));
    assert.equal(arches.length, 8, '8 sunken Lovecraftian perimeter archways');
    assert.ok(braziers.length >= 8, 'standing perimeter + chamber braziers');
    assert.ok(crystals.length >= 8, 'glowing crystal outcrops along perimeter');
    assert.ok(scene.meshes.some((m) => m.name === 'ug-stair-77'), 'sculpted stairwell instanced');
    assert.ok(scene.meshes.some((m) => m.name === 'ug-chamber-lift'), 'sculpted chamber lift instanced');

    // Hidden layer hygiene
    ug.setMainCavernVisible(false);
    ug.setChamberVisible(false);
    const ring = scene.transformNodes.find((n) => n.name === 'underground-cavern-ring');
    assert.equal(ring?.isEnabled(), false, 'perimeter hidden when on surface layer');

    entryMarker.dispose();
    ug.dispose();
    disposeBuildingShaderBank(scene);
    assert.equal(scene.meshes.length, 0, 'Zero mesh leaks on UndergroundModels.dispose()');
    assert.equal(scene.materials.length, 0, 'Zero material leaks on UndergroundModels.dispose()');
    const leakedTextures = scene.textures.filter((t) => t !== scene.environmentBRDFTexture);
    assert.equal(leakedTextures.length, 0, 'Zero texture leaks on UndergroundModels.dispose()');
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
