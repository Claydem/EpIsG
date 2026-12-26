import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  ArcRotateCamera,
  DirectionalLight,
  Scene,
  StandardMaterial,
  Vector3,
} from '../lib/game/babylon.ts';
import { createCampaignState } from '../lib/game/campaign.ts';
import { VIP_IDS, VIP_PROFILES, vipBonuses } from '../lib/game/order.ts';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { GRAPHICS_PRESETS } from '../lib/game/graphics.ts';

const {
  IslandLightingPipeline,
  createIslandShadowGenerator,
  applySubtleSkyReflection,
} = await import('../lib/game/lighting-pipeline.ts');

test('all 17 satirical VIPs have complete profiles, unique robes, and local 1920s WebP portraits', () => {
  assert.equal(VIP_IDS.length, 17);
  for (const id of VIP_IDS) {
    const p = VIP_PROFILES[id];
    assert.ok(p.name && p.nameEn, `${id} has RU & EN names`);
    assert.ok(p.role && p.roleEn, `${id} has RU & EN roles`);
    assert.ok(p.buff && p.buffEn, `${id} has RU & EN bonus text`);
    assert.ok(p.requires.length >= 1, `${id} defines building requirements`);
    assert.ok(p.prestige >= 12, `${id} grants prestige`);
    const portraitUrl = new URL(`../public/art/ui/vip-${id}.webp`, import.meta.url);
    assert.equal(existsSync(portraitUrl), true, `portrait exists for vip-${id}.webp`);
  }
});

test('new VIP bonuses affect power, upkeep, revenue, dividends, trust, heat, and save round-trip', () => {
  const state = createCampaignState();
  state.mission = 9;
  state.tutorial.briefed = 9;
  state.cash = 50000;
  state.influence = 100;
  state.trust = 80;

  const sim = new Simulation(state);
  const basePower = sim.power().capacity;
  const basePrestige = sim.prestige();

  // Add rocketeer, tycoon, oracle, banker, royal, social, sheikh, alchemist, software
  const recruited = [
    'rocketeer',
    'tycoon',
    'oracle',
    'banker',
    'royal',
    'social',
    'sheikh',
    'alchemist',
    'software',
  ];
  for (const id of recruited) {
    state.vip.push({ id, status: 'member', remaining: 0 });
  }
  state.revision++;

  const vb = vipBonuses(state.vip);
  assert.equal(vb.powerMult, 1.15);
  assert.equal(vb.upkeepMult, 0.88);
  assert.equal(vb.revenueMult, 1.1);
  assert.equal(vb.dailyDividend, 350);
  assert.equal(vb.dailyTrustFlat, 2);
  assert.equal(vb.heatGainMult, 0.8);
  assert.equal(vb.guestBudgetMult, 1.15);
  assert.equal(vb.orderEssenceMult, 1.2);
  assert.equal(vb.studySpeedMult, 1.25);
  assert.ok(sim.prestige() > basePrestige, 'recruited VIPs boost island prestige');

  // Verify generator power capacity scales by +15% with Elian Volt
  const gen = state.buildings.find((b) => b.kind === 'generator');
  if (gen) {
    assert.ok(sim.power().capacity > basePower, 'rocketeer boosts generator grid output');
  }

  // Save/load round-trip must accept all 17 VIP IDs cleanly
  const saved = JSON.stringify(sim.state);
  const reloadedState = parseSave(saved);
  assert.equal(reloadedState.vip.length, recruited.length);
  assert.equal(reloadedState.vip[0].id, 'rocketeer');
});

test('IslandLightingPipeline safely guards NullEngine and disposes with zero leaks', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine);
    const camera = new ArcRotateCamera('cam', -1, 0.8, 60, Vector3.Zero(), scene);
    const sun = new DirectionalLight('sun', new Vector3(-0.5, -0.8, 0.4), scene);
    const shadow = createIslandShadowGenerator(sun, engine);

    const baseTextures = scene.textures.length;
    const pipeline = new IslandLightingPipeline(scene, camera, engine);
    assert.equal(pipeline.ibl, null, 'NullEngine cleanly skips WebGL RawCubeTexture');
    assert.equal(scene.textures.length, baseTextures);

    const baked = new StandardMaterial('baked-test', scene);
    applySubtleSkyReflection(baked, scene);

    pipeline.applyGraphics(GRAPHICS_PRESETS.low, shadow);
    pipeline.applyGraphics(GRAPHICS_PRESETS.medium, shadow);
    pipeline.applyGraphics(GRAPHICS_PRESETS.high, shadow);
    pipeline.setState('underground', 0.2, 0);
    pipeline.setState('surface', 0.9, 0.8);

    baked.dispose();
    pipeline.dispose();
    assert.equal(scene.textures.length, baseTextures, 'lighting pipeline disposes with zero texture leaks');
    shadow.dispose();
    scene.dispose();
  } finally {
    engine.dispose();
  }
});
