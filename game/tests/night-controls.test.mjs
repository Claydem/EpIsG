import test from 'node:test';
import assert from 'node:assert/strict';
import { MapPointerGesture } from '../lib/game/camera-controls.ts';
import { createCampaignState } from '../lib/game/campaign.ts';
import { Simulation, parseSave } from '../lib/game/simulation.ts';
import { suggestedCell } from '../lib/game/progression.ts';
import { CATALOG } from '../lib/game/content.ts';
import { brief } from './fixtures.mjs';
import { NullEngine, Scene, ArcRotateCamera, Vector3 } from '@babylonjs/core';
import { NightLighting } from '../lib/game/night-lighting.ts';

test('all lamps keep light pools beyond the local light budget and clear on demolition or layer change', () => {
  const engine = new NullEngine();
  try {
    const scene = new Scene(engine), camera = new ArcRotateCamera('qa',0,1,50,Vector3.Zero(),scene);
    const lighting = new NightLighting({scene,camera,roots:new Map(),world:n=>n,elevation:()=>1,isLand:()=>true});
    const state = createCampaignState();
    state.buildings = Array.from({length:10},(_,i)=>({id:i+1,kind:'lamp',layer:'surface',x:i*3,z:0,level:1}));
    lighting.sync(state,true,0);
    assert.equal(scene.meshes.filter(m=>m.name.startsWith('lamp-pool-')&&m.isEnabled()).length,10);
    assert.equal(scene.lights.length,6);
    for(const mesh of scene.meshes){assert.equal(mesh.isPickable,false);assert.ok(mesh.getVerticesData('position').every(Number.isFinite));}
    lighting.setVisible(false);assert.ok(scene.meshes.every(m=>!m.isEnabled()));assert.ok(scene.lights.every(l=>!l.isEnabled()));
    lighting.sync(state,true,1);assert.ok(scene.meshes.every(m=>!m.isEnabled()));assert.ok(scene.lights.every(l=>!l.isEnabled()));
    state.buildings.splice(0,4);state.buildings[0].damage=80;
    lighting.sync(state,true,0);assert.equal(scene.meshes.filter(m=>m.name.startsWith('lamp-pool-')).length,5);
    const replaced=state.buildings[1];replaced.x+=12;lighting.sync(state,true,0);
    assert.equal(scene.getMeshByName('lamp-pool-'+replaced.id).metadata.x,replaced.x);
    lighting.clear();assert.equal(scene.meshes.length,0);assert.ok(scene.lights.every(l=>!l.isEnabled()));
  } finally { engine.dispose(); }
});

test('panning never places on release, including out-and-back drags; cancelled gestures never click', () => {
  const gesture = new MapPointerGesture();
  gesture.begin(1, 100, 100, false);
  assert.equal(gesture.end(1, 102, 101), true);
  gesture.begin(1, 100, 100, false);
  gesture.move(1, 125, 100);
  assert.equal(gesture.end(1, 101, 100), false);
  gesture.begin(1, 100, 100, true);
  assert.equal(gesture.painting, true);
  assert.equal(gesture.end(1, 100, 100), false);
  gesture.begin(1, 100, 100, false);
  gesture.cancel();
  assert.equal(gesture.end(1, 100, 100), false);
  assert.equal(gesture.end(1, 100, 100), false);
});

test('self-powered park lamps can be purchased in the first chapter, survive saves and fail when damaged', () => {
  const sim = new Simulation(createCampaignState());
  brief(sim);
  const cell = suggestedCell(sim, 'lamp');
  assert.ok(cell);
  const cash = sim.state.cash,
    result = sim.build('lamp', ...cell, 'surface');
  assert.ok(result.ok, result.error);
  const lamp = sim.state.buildings.find((b) => b.id === result.id);
  assert.ok(lamp);
  assert.equal(sim.state.cash, cash - CATALOG.lamp.cost);
  assert.equal(sim.status(lamp), 'Работает');
  const loaded = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.equal(
    loaded.status(loaded.state.buildings.find((b) => b.id === result.id)),
    'Работает',
  );
  lamp.damage = 80;
  assert.equal(sim.status(lamp), 'Требуется ремонт');
});
