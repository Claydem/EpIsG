import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { readFile } from 'node:fs/promises';
import './audit-loader.mjs';
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js';
import {
  ArcRotateCamera,
  DirectionalLight,
  LoadAssetContainerAsync,
  PBRMaterial,
  Scene,
  StandardMaterial,
  Texture,
  Vector3,
} from '../lib/game/babylon.ts';

const {
  IslandLightingPipeline,
  computeStormLightning,
  createIslandShadowGenerator,
  upgradeContainerBakedHeroesToPBR,
} = await import('../lib/game/lighting-pipeline.ts');
const { VolumetricAtmosphere } = await import('../lib/game/volumetric-atmosphere.ts');
const { createMediterraneanRoadMaterial } = await import('../lib/game/terrain-shader.ts');
const { AmbientEffects } = await import('../lib/game/ambient-effects.ts');

test('IslandLightingPipeline configures 4-mood ColorCurves, dithering, vignette & day/night emissive scaling', () => {
  const engine = new NullEngine();
  const scene = new Scene(engine);
  const cam = new ArcRotateCamera('cam', -1.1, 0.8, 70, Vector3.Zero(), scene);
  const sun = new DirectionalLight('sun', new Vector3(-0.5, -1, 0.4), scene);
  const shadow = createIslandShadowGenerator(sun, engine);

  const pipeline = new IslandLightingPipeline(scene, cam, engine);
  const ipc = scene.imageProcessingConfiguration;
  assert.equal(ipc.toneMappingEnabled, true);
  assert.equal(ipc.colorCurvesEnabled, true);
  assert.ok(ipc.colorCurves, 'ColorCurves should be attached');
  assert.equal(ipc.ditheringEnabled, true);
  assert.equal(ipc.vignetteEnabled, true);

  // Create a synthetic baked hero material with emissiveTexture to verify day/night emissive modulation
  const mat = new StandardMaterial('casino_baked_hero', scene);
  mat.emissiveTexture = new Texture('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII=', scene);

  // Noon mood
  pipeline.setState('surface', 1, 0, 0);
  pipeline.updateFrame(1.0);
  const noonEmissive = mat.emissiveTexture.level;
  const noonSat = ipc.colorCurves.globalSaturation;
  const noonVignette = ipc.vignetteWeight;

  // Golden hour twilight mood
  pipeline.setState('surface', 0.4, 0, 1.0);
  const twilightHue = ipc.colorCurves.highlightsHue;
  assert.ok(twilightHue < 34, `Golden hour highlights should shift warm amber, got ${twilightHue}`);

  // Storm noir mood
  pipeline.setState('surface', 0.6, 1.0, 0);
  assert.ok(ipc.colorCurves.globalSaturation < noonSat, 'Storm Noir should desaturate vs sunny noon');

  // Night surface emissive boost
  pipeline.setState('surface', 0.0, 0, 0);
  pipeline.updateFrame(2.0);
  const nightEmissive = mat.emissiveTexture.level;
  assert.ok(nightEmissive > noonEmissive * 2.5, `Night emissive (${nightEmissive}) should brighten strongly over noon (${noonEmissive})`);
  assert.ok(ipc.vignetteWeight > noonVignette, 'Night vignette should deepen vs noon');

  // Underground sanctum mood
  pipeline.setState('underground', 1.0, 0, 0);
  assert.equal(Math.round(ipc.colorCurves.shadowsHue), 268, 'Underground shadows should be obsidian-violet');
  assert.ok(ipc.vignetteWeight > 1.8, 'Underground vignette should frame the cavern');

  // Low preset disables vignette cleanly
  pipeline.applyGraphics({ shadows: 'off', glow: false, antialiasing: false, resolution: 1 }, shadow);
  assert.equal(ipc.vignetteEnabled, false);

  pipeline.dispose();
  shadow.dispose();
  scene.dispose();
  engine.dispose();
});

test('computeStormLightning stays quiet in clear weather and pulses organically during storms', () => {
  for (let t = 0; t < 30; t += 0.1) {
    assert.equal(computeStormLightning(t, 0), 0);
    assert.equal(computeStormLightning(t, 0.2), 0);
  }
  let maxFlash = 0;
  let activeSamples = 0;
  for (let t = 0; t < 30; t += 0.02) {
    const f = computeStormLightning(t, 1.0);
    assert.ok(f >= 0 && f <= 1, `Flash out of range: ${f}`);
    if (f > 0.1) activeSamples++;
    if (f > maxFlash) maxFlash = f;
  }
  assert.ok(maxFlash > 0.65, `Expected bright storm lightning peak, got ${maxFlash}`);
  assert.ok(activeSamples > 5 && activeSamples < 250, `Lightning should be intermittent, not strobing (${activeSamples} samples)`);
});

test('Mediterranean road material shifts dynamically from dry limestone to rain-slick wet stone', () => {
  const engine = new NullEngine();
  const scene = new Scene(engine);
  const road = createMediterraneanRoadMaterial(scene);

  road.setWetness(0);
  const dryPow = road.material.specularPower;
  const drySpec = road.material.specularColor.r;

  road.setWetness(1);
  assert.ok(road.material.specularPower > dryPow + 40, 'Wet stone should have much tighter specular highlight');
  assert.ok(road.material.specularColor.r > drySpec * 4, 'Wet stone should have strong sky specular reflectance');

  road.dispose();
  scene.dispose();
  engine.dispose();
});

test('VolumetricAtmosphere spawns light cones for night/underground, keeps dungeon mirror OFF on surface & NullEngine, and disposes with zero GPU leaks', () => {
  const engine = new NullEngine();
  const scene = new Scene(engine);

  const baseMeshes = scene.meshes.length;
  const baseMats = scene.materials.length;
  const baseTex = scene.textures.length;

  const sampleBuildings = [
    { id: 1, kind: 'lamp', x: 0, z: 0, layer: 'surface', rotation: 0, level: 1 },
    { id: 2, kind: 'lookout', x: 4, z: 2, layer: 'surface', rotation: 0, level: 1 },
    { id: 3, kind: 'casino', x: -4, z: 2, layer: 'surface', rotation: 0, level: 1 },
    { id: 4, kind: 'statue', god: 'cthulhu', x: 0, z: 0, layer: 'underground', rotation: 0, level: 1 },
    { id: 5, kind: 'statue', god: 'moloch', x: 3, z: 0, layer: 'underground', rotation: 0, level: 1 },
    { id: 6, kind: 'entrance', x: -3, z: 0, layer: 'underground', rotation: 0, level: 1 },
  ];

  // Multi-cycle create -> use -> dispose zero-leak check
  for (let cycle = 0; cycle < 2; cycle++) {
    const vol = new VolumetricAtmosphere(scene, engine, 'legacy');
    const amb = new AmbientEffects(scene);

    vol.applyGraphics({ shadows: 'high', glow: true, antialiasing: true, resolution: 1 });
    vol.syncBuildings(sampleBuildings, 'legacy');
    amb.syncEmitters([{ id: 9, kind: 'cafe', x: 1, z: 1, layer: 'surface', rotation: 0, level: 1 }], 'legacy');

    // Surface midday: cones hidden, dungeon mirror strictly OFF
    vol.setState('surface', 1.0, 0, 0, false);
    assert.equal(vol.activeConeCount, 0, 'Midday surface should hide volumetric lamp cones');
    assert.equal(vol.isDungeonMirrorActive, false, 'Planar reflections must NEVER activate on surface');

    // Surface night: lamp, lookout & casino cones activate
    vol.setState('surface', 0.0, 0, 0, false);
    assert.equal(vol.activeConeCount, 3, 'Night surface should enable all 3 surface cones');
    assert.equal(vol.isDungeonMirrorActive, false, 'Planar reflections must NEVER activate on surface at night');

    // Underground: 3 sanctum cones activate; NullEngine stays safely guarded without crashing
    vol.setState('underground', 1.0, 0, 0, false);
    assert.equal(vol.activeConeCount, 3, 'Underground should enable shrine & entrance cones');
    assert.equal(vol.isDungeonMirrorActive, false, 'NullEngine cleanly skips WebGL MirrorTexture allocation');

    vol.animate(1.5, new Vector3(0, 20, -20), false);
    amb.setState('surface', 0.2, 1.0);
    amb.animate(1.5, 0.016, 0, 0, false);

    vol.dispose();
    amb.dispose();

    assert.equal(scene.meshes.length, baseMeshes, `Cycle ${cycle}: mesh leak detected`);
    assert.equal(scene.materials.length, baseMats, `Cycle ${cycle}: material leak detected`);
    assert.equal(scene.textures.length, baseTex, `Cycle ${cycle}: texture leak detected`);
  }

  scene.dispose();
  engine.dispose();
});

test('Poly Haven Radiance HDR IBL asset exists cleanly under 600 KB', () => {
  const hdrUrl = new URL('../public/art/env/mediterranean-day.hdr', import.meta.url);
  assert.ok(fs.existsSync(hdrUrl), 'Missing /art/env/mediterranean-day.hdr');
  const buf = fs.readFileSync(hdrUrl);
  assert.ok(buf.length > 50_000 && buf.length < 600_000, `Unexpected HDRI size: ${buf.length}B`);
  const header = buf.subarray(0, 64).toString('ascii');
  assert.ok(header.startsWith('#?RADIANCE'), `Invalid Radiance HDR header: ${header}`);
});

test('upgradeContainerBakedHeroesToPBR converts baked StandardMaterials to GGX PBRMaterial with dynamic wetness & zero leaks', async () => {
  const engine = new NullEngine();
  const scene = new Scene(engine);
  const cam = new ArcRotateCamera('cam', -1.1, 0.8, 70, Vector3.Zero(), scene);
  const pipeline = new IslandLightingPipeline(scene, cam, engine);

  const raw = await readFile(
    new URL('../public/art/challenge/models/casino.babylon', import.meta.url),
    'utf8',
  );
  const container = await LoadAssetContainerAsync('data:' + raw, scene, { pluginExtension: '.babylon' });
  container.addAllToScene();

  const upgraded = upgradeContainerBakedHeroesToPBR(container, scene);
  assert.equal(upgraded, 1, 'casino baked hero should upgrade to 1 PBRMaterial');

  const pbr = container.materials[0];
  assert.ok(pbr instanceof PBRMaterial, 'material should be PBRMaterial');
  assert.equal(pbr.name, 'casino_baked_hero');
  assert.equal(pbr.albedoTexture?.name, 'casino-albedo.webp');
  assert.equal(pbr.bumpTexture?.name, 'casino-normal.webp');
  assert.equal(pbr.reflectivityTexture?.name, 'casino-spec.webp');
  assert.equal(pbr.emissiveTexture?.name, 'casino-emissive.webp');
  assert.equal(pbr.enableSpecularAntiAliasing, true);

  // Dry noon vs stormy wet night modulation on PBRMaterial
  pipeline.setState('surface', 1.0, 0.0, 0);
  pipeline.updateFrame(1.0);
  const dryMicro = pbr.microSurface;
  const dayEm = pbr.emissiveIntensity;

  pipeline.setState('surface', 0.0, 1.0, 0);
  pipeline.updateFrame(2.0);
  assert.ok(pbr.microSurface > dryMicro + 0.1, 'Storm should increase PBR wetness microSurface');
  assert.ok(pbr.emissiveIntensity > dayEm * 2.5, 'Night should brighten PBR emissiveIntensity');

  container.dispose();
  pipeline.dispose();
  assert.equal(scene.materials.length, 0, 'container + pipeline dispose leaves zero material leaks');
  const leakedTextures = scene.textures.filter((t) => t !== scene.environmentBRDFTexture);
  assert.equal(leakedTextures.length, 0, 'container + pipeline dispose leaves zero texture leaks');
  scene.dispose();
  engine.dispose();
});

test('all 3 megaprojects and animated sub-models upgrade to GGX PBRMaterial via ChallengeModels', async () => {
  const engine = new NullEngine();
  const scene = new Scene(engine);
  const { ChallengeModels } = await import('../lib/game/challenge-models.ts');
  const { TransformNode } = await import('../lib/game/babylon.ts');
  const shadow = { addShadowCaster() {} };
  const loadLocal = async (url, sc) => {
    const file = url.replace('/art/challenge/models/', '');
    const raw = await readFile(new URL('../public/art/challenge/models/' + file, import.meta.url), 'utf8');
    return LoadAssetContainerAsync('data:' + raw, sc, { pluginExtension: '.babylon' });
  };
  const models = new ChallengeModels(scene, shadow, loadLocal);
  for (const kind of ['neverland', 'atlantis', 'eden']) {
    const root = new TransformNode('mega-' + kind, scene);
    const ok = await models.attach({ id: 100, kind, x: 10, z: 10, layer: 'surface', rotation: 0, level: 1 }, root, 12);
    assert.equal(ok, true, `${kind} should attach cleanly`);
    const pbrMeshes = root.getChildMeshes().filter((m) => m.material instanceof PBRMaterial);
    assert.ok(pbrMeshes.length >= 1, `${kind} (and its animated sub-models) must upgrade to PBRMaterial`);
    root.dispose();
  }
  scene.dispose();
  engine.dispose();
});

test('GLSL shader hooks respect Babylon variable scope and never use undefined reversed smoothstep ranges', () => {
  const terrainSrc = fs.readFileSync(new URL('../lib/game/terrain-shader.ts', import.meta.url), 'utf8');
  const volSrc = fs.readFileSync(new URL('../lib/game/volumetric-atmosphere.ts', import.meta.url), 'utf8');
  // glossiness is declared AFTER CUSTOM_FRAGMENT_BEFORE_LIGHTS in Babylon default.fragment.fx
  assert.ok(!terrainSrc.includes('glossiness'), 'terrain-shader must not reference glossiness before Babylon declares it');
  // Check literal numeric smoothstep(hi, lo, ...) reversals in our volumetric shaders
  const revRe = /smoothstep\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,/g;
  for (const [label, src] of [['volumetric-atmosphere.ts', volSrc]]) {
    for (const m of src.matchAll(revRe)) {
      const a = Number(m[1]);
      const b = Number(m[2]);
      assert.ok(a < b, `${label}: reversed smoothstep(${a}, ${b}, ...) is undefined in WebGL GLSL`);
    }
  }
});
