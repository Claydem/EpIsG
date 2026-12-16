import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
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
const { createBuildingModel } = await import('../lib/game/building-models.ts');
const { buildSurfaceTextureSet } = await import('../lib/game/procedural-textures.ts');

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

test('surface buildings include subtle 3D occult accents with valid geometry', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const materials = new Map();
    const w = {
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
      finish(MeshBuilder.CreateBox(n, { width, height, depth }, scene), x, y, z, c, p);
    w.cylinder = (n, diameter, height, x, y, z, c, p, top = diameter, sides = 10) =>
      finish(
        MeshBuilder.CreateCylinder(n, { diameterBottom: diameter, diameterTop: top, height, tessellation: sides }, scene),
        x, y, z, c, p,
      );
    w.sphere = (n, diameter, x, y, z, c, p) =>
      finish(MeshBuilder.CreateSphere(n, { diameter, segments: 8 }, scene), x, y, z, c, p);

    const checks = [
      ['cafe', 4, 'owl-body'],
      ['cafe', 4, 'occult-eye-halo'],
      ['cafe', 4, 'chimney-stack'],
      ['bungalow', 4, 'garden-obelisk'],
      ['bungalow', 4, 'terrace-lantern'],
      ['chapel', 4, 'chapel-bell'],
      ['carousel', 6, 'carousel-eye-spire'],
      ['pier', 4, 'trident-prong'],
      ['pier', 4, 'pier-arch-beam'],
      ['water', 2, 'water-valve'],
      ['gift', 2, 'amethyst-curio'],
      ['lemonade', 2, 'chalice-pitcher-cup'],
      ['miniGolf', 4, 'mini-obelisk'],
      ['miniGolf', 4, 'golf-windmill-body'],
      ['lookout', 4, 'lookout-eye-crest'],
      ['casino', 6, 'casino-occult-pyramid'],
    ];
    for (const [kind, span, expectedMesh] of checks) {
      const root = new TransformNode(kind, scene);
      createBuildingModel(w, root, kind, span, 1);
      const names = root.getChildMeshes().map((m) => m.name);
      assert.ok(names.includes(expectedMesh), `${kind} missing occult hint ${expectedMesh}`);
      root.dispose();
    }
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
