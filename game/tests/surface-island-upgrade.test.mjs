import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import './audit-loader.mjs';
import { NullEngine, Scene, StandardMaterial } from '@babylonjs/core';

const { terrainTint } = await import('../lib/game/terrain-palette.ts');
const { IslandTerrainPlugin, createMediterraneanRoadMaterial } = await import('../lib/game/terrain-shader.ts');
const { createOcean } = await import('../lib/game/environment.ts');
const { createIslandGround } = await import('../lib/game/terrain-geometry.ts');

const SURFACE_DIR = path.resolve(import.meta.dirname, '..', 'public', 'art', 'surface');

test('Cycles-baked seamless Mediterranean surface PBR maps exist as valid WebP assets', () => {
  const expected = [
    'meadow-albedo.webp',
    'meadow-normal.webp',
    'cliff-albedo.webp',
    'cliff-normal.webp',
    'sand-albedo.webp',
    'sand-normal.webp',
    'road-albedo.webp',
    'road-normal.webp',
  ];
  for (const name of expected) {
    const file = path.join(SURFACE_DIR, name);
    assert.ok(fs.existsSync(file), `missing Cycles surface PBR map: ${name}`);
    const stat = fs.statSync(file);
    assert.ok(stat.size > 10_000, `${name} looks suspiciously small (${stat.size} bytes)`);
    const header = fs.readFileSync(file).subarray(0, 12).toString('ascii');
    assert.ok(header.startsWith('RIFF') && header.includes('WEBP'), `${name} must be valid WebP`);
  }
});

test('terrainTint produces desaturated Mediterranean olive grass, warm beach sand, and limestone outcrops', () => {
  const grass = terrainTint(4, 4, 1.0, 6.0);
  const sand = terrainTint(4, 4, 0.2, 0.6);
  const cliff = terrainTint(9, 10, 3.8, 7.0);
  // Grass must not be neon green (G shouldn't blow past 0.62)
  assert.ok(grass[1] > grass[2] && grass[1] <= 0.62, `expected natural olive grass, got ${grass.join(',')}`);
  // Beach sand is warm golden-ivory (R > G > B)
  assert.ok(sand[0] > sand[1] && sand[1] > sand[2], `expected warm beach sand, got ${sand.join(',')}`);
  // Elevated ridge transitions toward warm limestone rock
  assert.ok(cliff[0] > 0.45 && cliff[1] > 0.42 && cliff[2] > 0.34, `expected limestone cliff tint, got ${cliff.join(',')}`);
});

test('IslandTerrainPlugin, Mediterranean road material, ground mesh & ocean dispose cleanly with zero GPU leaks', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const mat = new StandardMaterial('test-terrain', scene);
    const plugin = new IslandTerrainPlugin(mat, scene);
    const road = createMediterraneanRoadMaterial(scene);
    const ground = createIslandGround(scene, { kind: 'tiles', base: 'reclaimed:0', cells: [], startArea: 2 }, mat);
    const ocean = createOcean(scene, { kind: 'tiles', base: 'reclaimed:0', cells: [], startArea: 2 });

    assert.ok(ground.getTotalVertices() > 100, 'island ground mesh should have populated geometry');
    assert.ok(plugin.getClassName() === 'IslandTerrainPlugin');

    ocean.dispose();
    ground.dispose();
    road.dispose();
    plugin.dispose();
    mat.dispose();

    assert.equal(scene.meshes.length, 0, 'all terrain & ocean meshes disposed');
    assert.equal(scene.materials.length, 0, 'all terrain, road & ocean materials disposed');
    assert.equal(scene.textures.length, 0, 'all terrain, road & ocean textures disposed');
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
