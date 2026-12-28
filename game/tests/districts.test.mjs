import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  LoadAssetContainerAsync,
  PBRMaterial,
  Scene,
  TransformNode,
} from '../lib/game/babylon.ts';

const { CATALOG } = await import('../lib/game/content.ts');
const { Simulation, createState, parseSave } = await import('../lib/game/simulation.ts');
const {
  DISTRICTS,
  DISTRICT_IDS,
  MAX_DISTRICT_LEVEL,
  buildingDistrict,
  districtBonuses,
  districtLevel,
} = await import('../lib/game/districts.ts');
const { visitReviewScore } = await import('../lib/game/guest-experience.ts');
const { suggestedCell, featureUnlocked, lockedReason, FEATURE_STAGE } = await import('../lib/game/progression.ts');
const { ChallengeModels } = await import('../lib/game/challenge-models.ts');
const { buildSurfaceTextureSet } = await import('../lib/game/procedural-textures.ts');

async function localBabylonLoader(url, targetScene) {
  const file = new URL('../public' + url, import.meta.url);
  const raw = await readFile(file, 'utf8');
  return LoadAssetContainerAsync('data:' + raw, targetScene, { pluginExtension: '.babylon' });
}

const PUBLIC_ART = path.resolve(import.meta.dirname, '../public/art');

test('every catalog building belongs to exactly one specialized district and all 3D district renders exist', () => {
  const seen = new Set();
  for (const id of DISTRICT_IDS) {
    const spec = DISTRICTS[id];
    assert.ok(spec.name.ru && spec.name.en);
    const artFile = path.resolve(PUBLIC_ART, spec.art.replace(/^\/art\//, ''));
    assert.ok(fs.existsSync(artFile) && fs.statSync(artFile).size > 2000, `missing district art ${artFile}`);
    for (const kind of spec.kinds) {
      assert.ok(!seen.has(kind), `duplicate district kind ${kind}`);
      seen.add(kind);
      assert.equal(buildingDistrict(kind), id);
    }
  }
  for (const kind of Object.keys(CATALOG)) {
    assert.ok(seen.has(kind), `unmapped catalog kind ${kind}`);
  }
});

test('procedural PBR surface generator builds valid diffuse and normal maps for every material surface', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    for (const surface of [
      'stucco',
      'terracotta',
      'wood',
      'stone',
      'marble',
      'basalt',
      'metal',
      'terrain',
      'foliage',
    ]) {
      const set = buildSurfaceTextureSet(scene, surface, 64);
      assert.equal(set.diffuse.name, `pbr-${surface}-albedo`);
      assert.equal(set.bump.name, `pbr-${surface}-normal`);
      assert.equal(set.diffuse.getSize().width, 64);
      assert.equal(set.bump.getSize().width, 64);
      set.diffuse.dispose();
      set.bump.dispose();
    }
    scene.dispose();
  } finally {
    engine.dispose();
  }
});

test('district bonuses are strictly neutral at default level 1 and scale cleanly when upgraded', () => {
  const sim = new Simulation(createState());
  const b0 = districtBonuses(sim.state);
  assert.equal(b0.commerceRevenueMult, 1);
  assert.equal(b0.commerceSupplyMult, 1);
  assert.equal(b0.prestigeFlat, 0);
  assert.equal(b0.prestigeDemandMult, 1);
  assert.equal(b0.wonderHappinessMult, 1);
  assert.equal(b0.wonderCapacityMult, 1);
  assert.equal(b0.wonderReviewBonus, 0);
  assert.equal(b0.bastionPowerMult, 1);
  assert.equal(b0.bastionUpkeepMult, 1);
  assert.equal(b0.bastionDamageMult, 1);
  assert.equal(b0.sanctumEssenceMult, 1);
  assert.equal(b0.sanctumFatigueMult, 1);
  assert.equal(b0.sanctumHeatMult, 1);

  // Districts must stay locked during early tutorial lessons (briefed < 6)
  sim.state.started = true;
  sim.state.mission = 2;
  sim.state.tutorial.briefed = 2;
  sim.state.cash = 50000;
  sim.state.essence = 500;
  sim.state.staff = 10;
  assert.equal(featureUnlocked(sim.state, 'districts'), false);
  assert.equal(sim.districtUpgradeIssue('commerce'), lockedReason(FEATURE_STAGE.districts));
  const cashBeforeLocked = sim.state.cash;
  assert.equal(sim.upgradeDistrict('commerce'), lockedReason(FEATURE_STAGE.districts));
  assert.equal(sim.state.cash, cashBeforeLocked);
  assert.equal(districtLevel(sim.state, 'commerce'), 1);

  // Unlock all features once Lesson 7 (stage 6) is briefed
  sim.state.mission = 9;
  sim.state.tutorial.briefed = 9;
  assert.equal(featureUnlocked(sim.state, 'districts'), true);

  // Commerce needs at least 1 operating building in commerce to reach Lv 2
  assert.ok(sim.districtUpgradeIssue('commerce'));
  const pier = sim.build('pier', 16, 4, 'surface');
  assert.equal(pier.ok, true);
  assert.equal(sim.districtUpgradeIssue('commerce'), null);
  assert.equal(sim.upgradeDistrict('commerce'), null);
  assert.equal(districtLevel(sim.state, 'commerce'), 2);
  assert.ok(districtBonuses(sim.state).commerceRevenueMult > 1.1);
  assert.ok(districtBonuses(sim.state).commerceSupplyMult < 1);

  // Lv 3 requires 2 distinct operating building types in commerce
  assert.ok(sim.districtUpgradeIssue('commerce'));
  const lem = sim.build('lemonade', 14, 10, 'surface');
  assert.equal(lem.ok, true);
  assert.equal(sim.upgradeDistrict('commerce'), null);
  assert.equal(districtLevel(sim.state, 'commerce'), 3);

  // Prestige Lv 2 raises island prestige directly
  const pBefore = sim.prestige();
  assert.equal(sim.upgradeDistrict('prestige'), null);
  assert.ok(sim.prestige() >= pBefore + 6.9);

  // Bastion Lv 2 boosts generator power capacity
  const genCell = suggestedCell(sim, 'generator');
  assert.ok(genCell, 'expected open cell for generator');
  const gen = sim.build('generator', genCell[0], genCell[1], 'surface');
  assert.equal(gen.ok, true, gen.error);
  const capBefore = sim.power().capacity;
  assert.equal(sim.upgradeDistrict('bastion'), null);
  assert.ok(sim.power().capacity > capBefore);

  // Wonder Lv 2 increases attraction capacity and review scores
  const carCell = suggestedCell(sim, 'carousel');
  assert.ok(carCell, 'expected open cell for carousel');
  const car = sim.build('carousel', carCell[0], carCell[1], 'surface');
  assert.equal(car.ok, true, car.error);
  const carousel = sim.state.buildings.find((b) => b.id === car.id);
  const seatsBefore = sim.occupancy(carousel).capacity;
  const fakeGuest = {
    happiness: 65,
    experience: {
      boredom: 15,
      waitSeconds: 0,
      happinessSum: 650,
      samples: 10,
      activities: { rides: 1 },
    },
  };
  const scoreBefore = visitReviewScore(sim, fakeGuest);
  assert.equal(sim.upgradeDistrict('wonder'), null);
  assert.ok(sim.occupancy(carousel).capacity > seatsBefore);
  assert.ok(visitReviewScore(sim, fakeGuest) > scoreBefore);

  // Sanctum Lv 2 boosts statue yield
  sim.state.challenge.districtLevels.sanctum = 2;
  assert.ok(districtBonuses(sim.state).sanctumEssenceMult > 1.15);
  assert.ok(districtBonuses(sim.state).sanctumHeatMult < 1);
  assert.equal(MAX_DISTRICT_LEVEL, 5);
});

test('save migration preserves legacy saves without districtLevels and rejects tampered district levels', () => {
  const sim = new Simulation(createState());
  const raw = JSON.parse(JSON.stringify(sim.state));
  delete raw.challenge.districtLevels;
  const migrated = parseSave(JSON.stringify(raw));
  for (const id of DISTRICT_IDS) {
    assert.equal(migrated.challenge.districtLevels[id], 1);
  }

  raw.challenge.districtLevels = {
    commerce: 4,
    prestige: 2,
    wonder: 3,
    bastion: 5,
    sanctum: 2,
  };
  const loaded = parseSave(JSON.stringify(raw));
  assert.deepEqual(loaded.challenge.districtLevels, raw.challenge.districtLevels);

  const corrupt = JSON.parse(JSON.stringify(raw));
  corrupt.challenge.districtLevels.commerce = 9;
  assert.throws(() => parseSave(JSON.stringify(corrupt)));

  const corruptKey = JSON.parse(JSON.stringify(raw));
  corruptKey.challenge.districtLevels.invalidDistrict = 2;
  assert.throws(() => parseSave(JSON.stringify(corruptKey)));
});

test('surface buildings stream Cycles-baked 3D PBR models with valid geometry', async () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const models = new ChallengeModels(scene, { addShadowCaster() {} }, localBabylonLoader);
    const checks = [
      ['cafe', 4],
      ['bungalow', 4],
      ['chapel', 4],
      ['carousel', 6],
      ['pier', 4],
      ['water', 2],
      ['gift', 2],
      ['lemonade', 2],
      ['miniGolf', 4],
      ['lookout', 4],
      ['casino', 6],
    ];
    for (const [kind, span] of checks) {
      const root = new TransformNode(kind, scene);
      const ok = await models.attach({ id: 1, kind, layer: 'surface', level: 1 }, root, span);
      assert.equal(ok, true, `${kind} failed to attach baked 3D model`);
      const heroParts = root.getChildMeshes().filter((m) => m.name === 'challenge-part');
      assert.ok(heroParts.length >= 1, `${kind} missing challenge-part`);
      const totalVerts = heroParts.reduce((s, m) => s + m.getTotalVertices(), 0);
      assert.ok(totalVerts > 100, `${kind} vertex count too low (${totalVerts})`);
      if (kind !== 'lemonade') {
        assert.ok(heroParts[0].material instanceof PBRMaterial, `${kind} should upgrade to PBRMaterial`);
      }
      root.dispose();
    }
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
