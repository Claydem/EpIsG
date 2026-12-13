import {
  Color3,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  TransformNode,
  type GlowLayer,
  type InstancedMesh,
  type Scene,
} from './babylon.ts';
import { CATALOG, elevation, world, type Building, type Layer } from './content.ts';
import type { WorldProfile } from './world.ts';

type Bird = {
  root: TransformNode;
  leftWing: InstancedMesh;
  rightWing: InstancedMesh;
  cx: number;
  cz: number;
  rx: number;
  rz: number;
  alt: number;
  speed: number;
  phase: number;
  flapRate: number;
};

type Firefly = {
  mesh: InstancedMesh;
  x: number;
  y: number;
  z: number;
  phase: number;
  radius: number;
};

type RainDrop = {
  mesh: InstancedMesh;
  ox: number;
  oz: number;
  y: number;
  speed: number;
};

type CryptMote = {
  mesh: InstancedMesh;
  x: number;
  z: number;
  phase: number;
  speed: number;
  warm: boolean;
};

type Puff = {
  mesh: InstancedMesh;
  ex: number;
  ey: number;
  ez: number;
  phase: number;
  speed: number;
  dark: boolean;
};

/** Lightweight instanced atmospheric life: seagulls, night fireflies, storm rain, chimney steam & crypt embers. */
export class AmbientEffects {
  private birdMat: StandardMaterial;
  private wingMat: StandardMaterial;
  private fireflyMat: StandardMaterial;
  private rainMat: StandardMaterial;
  private moteVioletMat: StandardMaterial;
  private moteAmberMat: StandardMaterial;
  private steamMat: StandardMaterial;
  private smokeMat: StandardMaterial;

  private bodyProto: Mesh;
  private wingProto: Mesh;
  private fireflyProto: Mesh;
  private rainProto: Mesh;
  private moteVioletProto: Mesh;
  private moteAmberProto: Mesh;
  private steamProto: Mesh;
  private smokeProto: Mesh;

  private birds: Bird[] = [];
  private fireflies: Firefly[] = [];
  private rain: RainDrop[] = [];
  private motes: CryptMote[] = [];
  private puffs: Puff[] = [];
  private emitterSignature = '';
  private layer: Layer = 'surface';
  private daylight = 1;
  private storm = 0;
  private density = 1; // 0.35 low, 0.75 medium, 1 high

  constructor(
    private scene: Scene,
    private glow?: GlowLayer,
  ) {
    this.birdMat = new StandardMaterial('seagull-body-mat', scene);
    this.birdMat.diffuseColor = Color3.FromHexString('#f5f3ec').toLinearSpace();
    this.birdMat.specularColor = Color3.Black();
    this.birdMat.emissiveColor = new Color3(0.22, 0.22, 0.24);

    this.wingMat = new StandardMaterial('seagull-wing-mat', scene);
    this.wingMat.diffuseColor = Color3.FromHexString('#d6dce2').toLinearSpace();
    this.wingMat.specularColor = Color3.Black();
    this.wingMat.emissiveColor = new Color3(0.16, 0.18, 0.20);

    this.fireflyMat = new StandardMaterial('firefly-mat', scene);
    this.fireflyMat.disableLighting = true;
    this.fireflyMat.emissiveColor = Color3.FromHexString('#ffd966');
    this.fireflyMat.alpha = 0.85;

    this.rainMat = new StandardMaterial('storm-rain-mat', scene);
    this.rainMat.disableLighting = true;
    this.rainMat.emissiveColor = Color3.FromHexString('#b6d4e6');
    this.rainMat.alpha = 0.34;

    this.moteVioletMat = new StandardMaterial('crypt-mote-violet', scene);
    this.moteVioletMat.disableLighting = true;
    this.moteVioletMat.emissiveColor = Color3.FromHexString('#c378ff');
    this.moteVioletMat.alpha = 0.72;

    this.moteAmberMat = new StandardMaterial('crypt-mote-amber', scene);
    this.moteAmberMat.disableLighting = true;
    this.moteAmberMat.emissiveColor = Color3.FromHexString('#ffb657');
    this.moteAmberMat.alpha = 0.78;

    this.steamMat = new StandardMaterial('cafe-steam-mat', scene);
    this.steamMat.disableLighting = true;
    this.steamMat.emissiveColor = Color3.FromHexString('#f4efe4');
    this.steamMat.alpha = 0.32;

    this.smokeMat = new StandardMaterial('gen-smoke-mat', scene);
    this.smokeMat.disableLighting = true;
    this.smokeMat.emissiveColor = Color3.FromHexString('#8f948e');
    this.smokeMat.alpha = 0.34;

    this.bodyProto = MeshBuilder.CreateSphere('seagull-body-proto', { diameterX: 0.24, diameterY: 0.18, diameterZ: 0.68, segments: 5 }, scene);
    this.bodyProto.material = this.birdMat;
    this.bodyProto.isVisible = false;
    this.bodyProto.isPickable = false;

    this.wingProto = MeshBuilder.CreateBox('seagull-wing-proto', { width: 0.78, height: 0.04, depth: 0.22 }, scene);
    this.wingProto.material = this.wingMat;
    this.wingProto.isVisible = false;
    this.wingProto.isPickable = false;

    this.fireflyProto = MeshBuilder.CreateSphere('firefly-proto', { diameter: 0.17, segments: 4 }, scene);
    this.fireflyProto.material = this.fireflyMat;
    this.fireflyProto.isVisible = false;
    this.fireflyProto.isPickable = false;

    this.rainProto = MeshBuilder.CreateBox('rain-proto', { width: 0.045, height: 2.2, depth: 0.045 }, scene);
    this.rainProto.material = this.rainMat;
    this.rainProto.isVisible = false;
    this.rainProto.isPickable = false;

    this.moteVioletProto = MeshBuilder.CreateSphere('mote-v-proto', { diameter: 0.14, segments: 4 }, scene);
    this.moteVioletProto.material = this.moteVioletMat;
    this.moteVioletProto.isVisible = false;
    this.moteVioletProto.isPickable = false;
    this.glow?.addIncludedOnlyMesh(this.moteVioletProto);

    this.moteAmberProto = MeshBuilder.CreateSphere('mote-a-proto', { diameter: 0.12, segments: 4 }, scene);
    this.moteAmberProto.material = this.moteAmberMat;
    this.moteAmberProto.isVisible = false;
    this.moteAmberProto.isPickable = false;
    this.glow?.addIncludedOnlyMesh(this.moteAmberProto);

    this.steamProto = MeshBuilder.CreateSphere('steam-proto', { diameter: 0.38, segments: 5 }, scene);
    this.steamProto.material = this.steamMat;
    this.steamProto.isVisible = false;
    this.steamProto.isPickable = false;

    this.smokeProto = MeshBuilder.CreateSphere('smoke-proto', { diameter: 0.42, segments: 5 }, scene);
    this.smokeProto.material = this.smokeMat;
    this.smokeProto.isVisible = false;
    this.smokeProto.isPickable = false;

    this.createActors();
  }

  private createActors() {
    // 8 gliding coastal seagulls
    for (let i = 0; i < 8; i++) {
      const root = new TransformNode(`seagull-${i}`, this.scene);
      const body = this.bodyProto.createInstance(`seagull-b-${i}`);
      body.parent = root;
      body.isVisible = true;
      body.isPickable = false;

      const leftWing = this.wingProto.createInstance(`seagull-lw-${i}`);
      leftWing.parent = root;
      leftWing.position.set(-0.38, 0.04, 0.02);
      leftWing.isVisible = true;
      leftWing.isPickable = false;

      const rightWing = this.wingProto.createInstance(`seagull-rw-${i}`);
      rightWing.parent = root;
      rightWing.position.set(0.38, 0.04, 0.02);
      rightWing.isVisible = true;
      rightWing.isPickable = false;

      const angle = (i / 8) * Math.PI * 2;
      this.birds.push({
        root,
        leftWing,
        rightWing,
        cx: Math.cos(angle) * (8 + (i % 3) * 5),
        cz: Math.sin(angle) * (8 + ((i + 1) % 3) * 5),
        rx: 13 + (i % 4) * 5.5,
        rz: 11 + ((i + 2) % 4) * 5,
        alt: 10.5 + (i % 4) * 2.4,
        speed: (0.14 + (i % 3) * 0.04) * (i % 2 ? 1 : -1),
        phase: i * 1.17,
        flapRate: 5.2 + (i % 3) * 0.9,
      });
    }

    // 24 night resort fireflies
    for (let i = 0; i < 24; i++) {
      const a = i * 2.39996;
      const r = 4 + ((i * 7) % 21);
      const mesh = this.fireflyProto.createInstance(`firefly-${i}`);
      mesh.isVisible = true;
      mesh.isPickable = false;
      mesh.setEnabled(false);
      this.fireflies.push({
        mesh,
        x: Math.cos(a) * r,
        y: 1.4 + (i % 5) * 0.55,
        z: Math.sin(a) * r,
        phase: i * 0.91,
        radius: 0.9 + (i % 3) * 0.55,
      });
    }

    // 56 storm rain streaks orbiting camera focus
    for (let i = 0; i < 56; i++) {
      const a = i * 2.39996;
      const r = Math.sqrt((i + 0.5) / 56) * 34;
      const mesh = this.rainProto.createInstance(`rain-${i}`);
      mesh.isVisible = true;
      mesh.isPickable = false;
      mesh.rotation.z = 0.24;
      mesh.setEnabled(false);
      this.rain.push({
        mesh,
        ox: Math.cos(a) * r,
        oz: Math.sin(a) * r,
        y: (i * 5.7) % 26,
        speed: 26 + (i % 5) * 3.5,
      });
    }

    // 28 underground mystical motes & candle embers
    for (let i = 0; i < 28; i++) {
      const warm = i % 3 === 0;
      const mesh = (warm ? this.moteAmberProto : this.moteVioletProto).createInstance(`crypt-mote-${i}`);
      mesh.isVisible = true;
      mesh.isPickable = false;
      mesh.setEnabled(false);
      const a = i * 2.39996;
      const r = 2 + ((i * 5.3) % 18);
      this.motes.push({
        mesh,
        x: Math.cos(a) * r,
        z: Math.sin(a) * r,
        phase: i * 0.77,
        speed: 0.42 + (i % 4) * 0.14,
        warm,
      });
    }
  }

  setQuality(level: 'low' | 'medium' | 'high') {
    this.density = level === 'low' ? 0.35 : level === 'medium' ? 0.75 : 1;
  }

  setState(layer: Layer, daylight: number, storm: number) {
    this.layer = layer;
    this.daylight = daylight;
    this.storm = storm;
    const surface = layer === 'surface';
    const birdsActive = surface && daylight > 0.32 && storm < 0.5;
    const maxBirds = Math.max(2, Math.round(this.birds.length * this.density));
    this.birds.forEach((b, i) => b.root.setEnabled(birdsActive && i < maxBirds));

    const firefliesActive = surface && daylight < 0.52 && storm < 0.6;
    const maxFlies = Math.round(this.fireflies.length * this.density);
    this.fireflies.forEach((f, i) => f.mesh.setEnabled(firefliesActive && i < maxFlies));

    const rainActive = surface && storm > 0.3;
    const maxRain = Math.round(this.rain.length * this.density);
    this.rain.forEach((r, i) => r.mesh.setEnabled(rainActive && i < maxRain));

    const maxMotes = Math.round(this.motes.length * this.density);
    this.motes.forEach((m, i) => m.mesh.setEnabled(!surface && i < maxMotes));

    for (const p of this.puffs) p.mesh.setEnabled(surface);
  }

  syncEmitters(buildings: Building[], profile: WorldProfile, isOperating?: (b: Building) => boolean) {
    const emitters = buildings.filter(
      (b) =>
        b.layer === 'surface' &&
        (b.kind === 'cafe' || b.kind === 'generator') &&
        (isOperating ? isOperating(b) : (b.damage ?? 0) < 75),
    );
    const sig = emitters.map((b) => `${b.id}:${b.x}:${b.z}:${b.kind}`).join('|');
    if (sig === this.emitterSignature) return;
    this.emitterSignature = sig;
    for (const p of this.puffs) p.mesh.dispose();
    this.puffs = [];

    // Cap emitters so huge 100-building empires stay ultra-fast
    const capped = emitters.slice(0, 14);
    for (const b of capped) {
      const size = CATALOG[b.kind].size;
      const cx = world(b.x, profile) + size - 1;
      const cz = world(b.z, profile) + size - 1;
      const gy = elevation(cx, cz, profile);
      const dark = b.kind === 'generator';
      const ex = cx + (dark ? size - 0.75 : 0.35);
      const ez = cz + (dark ? size - 0.7 : 0.25);
      const ey = gy + (dark ? 2.75 : 2.95);
      for (let k = 0; k < 3; k++) {
        const mesh = (dark ? this.smokeProto : this.steamProto).createInstance(`puff-${b.id}-${k}`);
        mesh.isVisible = true;
        mesh.isPickable = false;
        mesh.setEnabled(this.layer === 'surface');
        this.puffs.push({
          mesh,
          ex,
          ey,
          ez,
          phase: (k / 3) + (b.id % 7) * 0.13,
          speed: dark ? 0.55 : 0.38,
          dark,
        });
      }
    }
  }

  animate(time: number, dt: number, focusX: number, focusZ: number, paused: boolean) {
    if (paused) return;
    const surface = this.layer === 'surface';
    if (surface) {
      // 1. Seagulls gliding & flapping
      for (const b of this.birds) {
        if (!b.root.isEnabled()) continue;
        const t = time * b.speed + b.phase;
        const x = b.cx + Math.cos(t) * b.rx;
        const z = b.cz + Math.sin(t) * b.rz;
        const nx = b.cx + Math.cos(t + 0.05 * Math.sign(b.speed)) * b.rx;
        const nz = b.cz + Math.sin(t + 0.05 * Math.sign(b.speed)) * b.rz;
        const y = b.alt + Math.sin(time * 0.9 + b.phase) * 0.85;
        b.root.position.set(x, y, z);
        b.root.rotation.y = Math.atan2(nx - x, nz - z);
        // Alternate gentle flapping with soaring glides
        const glideMask = Math.max(0, Math.sin(time * 0.55 + b.phase * 1.3));
        const flap = Math.sin(time * b.flapRate + b.phase) * (0.14 + glideMask * 0.52);
        b.leftWing.rotation.z = flap;
        b.rightWing.rotation.z = -flap;
        b.root.rotation.z = -Math.sign(b.speed) * 0.16;
      }

      // 2. Night fireflies drifting & twinkling
      if (this.daylight < 0.52) {
        this.fireflyMat.alpha = Math.min(0.88, (0.52 - this.daylight) * 2.1);
        for (const f of this.fireflies) {
          if (!f.mesh.isEnabled()) continue;
          const t = time * 0.7 + f.phase;
          f.mesh.position.set(
            f.x + Math.cos(t) * f.radius,
            f.y + Math.sin(t * 1.45) * 0.45,
            f.z + Math.sin(t * 0.85) * f.radius,
          );
          const pulse = 0.55 + 0.55 * Math.sin(time * 3.6 + f.phase * 2.3);
          f.mesh.scaling.setAll(pulse);
        }
      }

      // 3. Storm rain falling around camera focus
      if (this.storm > 0.3) {
        for (const r of this.rain) {
          if (!r.mesh.isEnabled()) continue;
          r.y -= dt * r.speed;
          if (r.y < 0.2) r.y += 26;
          r.mesh.position.set(focusX + r.ox + r.y * 0.22, r.y, focusZ + r.oz);
        }
      }

      // 4. Cafe steam & generator exhaust puffs
      const driftX = (0.45 + this.storm * 1.4);
      for (const p of this.puffs) {
        if (!p.mesh.isEnabled()) continue;
        const life = (time * p.speed + p.phase) % 1;
        p.mesh.position.set(
          p.ex + life * driftX + Math.sin(time * 2 + p.phase * 6) * 0.14,
          p.ey + life * (p.dark ? 2.1 : 1.75),
          p.ez + Math.cos(time * 1.7 + p.phase * 5) * 0.12,
        );
        const s = 0.45 + Math.sin(life * Math.PI) * (p.dark ? 1.05 : 0.8);
        p.mesh.scaling.setAll(Math.max(0.05, s));
      }
    } else {
      // 5. Underground drifting arcane motes & candle embers around camera target
      for (const m of this.motes) {
        if (!m.mesh.isEnabled()) continue;
        const life = (time * m.speed * 0.35 + m.phase) % 1;
        const sway = Math.sin(time * 1.4 + m.phase * 3.1) * 0.55;
        m.mesh.position.set(
          focusX + m.x + sway,
          0.65 + life * 4.2,
          focusZ + m.z + Math.cos(time * 1.1 + m.phase * 2.7) * 0.55,
        );
        const s = Math.sin(life * Math.PI) * (m.warm ? 0.95 : 1.15);
        m.mesh.scaling.setAll(Math.max(0.04, s));
      }
    }
  }

  dispose() {
    for (const b of this.birds) b.root.dispose();
    for (const f of this.fireflies) f.mesh.dispose();
    for (const r of this.rain) r.mesh.dispose();
    for (const m of this.motes) m.mesh.dispose();
    for (const p of this.puffs) p.mesh.dispose();
    this.birds = [];
    this.fireflies = [];
    this.rain = [];
    this.motes = [];
    this.puffs = [];
    for (const proto of [
      this.bodyProto, this.wingProto, this.fireflyProto, this.rainProto,
      this.moteVioletProto, this.moteAmberProto, this.steamProto, this.smokeProto,
    ]) proto.dispose();
    for (const mat of [
      this.birdMat, this.wingMat, this.fireflyMat, this.rainMat,
      this.moteVioletMat, this.moteAmberMat, this.steamMat, this.smokeMat,
    ]) mat.dispose();
  }
}
