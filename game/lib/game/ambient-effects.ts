import {
  Color3,
  Constants,
  Engine,
  Mesh,
  MeshBuilder,
  RawTexture,
  StandardMaterial,
  Texture,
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

type SurfSpray = {
  mesh: InstancedMesh;
  angle: number;
  phase: number;
  speed: number;
  radiusOffset: number;
};

/** Generate a soft feathered procedural sprite texture (wispy cloud puff or radial orb glow). */
function createSoftSpriteTexture(
  scene: Scene,
  name: string,
  mode: 'puff' | 'glow',
  size = 64,
): RawTexture {
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    const ny = ((y + 0.5) / size) * 2 - 1;
    for (let x = 0; x < size; x++) {
      const nx = ((x + 0.5) / size) * 2 - 1;
      const r = Math.hypot(nx, ny);
      let a = 0;
      if (r < 1) {
        if (mode === 'glow') {
          a = Math.pow(1 - r, 2.35);
        } else {
          // Multi-lobe organic cloud wisp with feathered alpha rim (no hard circle edge)
          const ang = Math.atan2(ny, nx);
          const lobe = 0.86 + 0.14 * Math.sin(ang * 3 + 0.7) * Math.cos(ang * 2 - 0.5);
          const d = Math.min(1, r / lobe);
          a = Math.pow(1 - d * d, 1.85) * 0.88;
        }
      }
      const v = Math.round(Math.max(0, Math.min(1, a)) * 255);
      const idx = (y * size + x) * 4;
      data[idx] = 255;
      data[idx + 1] = 255;
      data[idx + 2] = 255;
      data[idx + 3] = v;
    }
  }
  const tex = new RawTexture(
    data,
    size,
    size,
    Constants.TEXTUREFORMAT_RGBA,
    scene,
    false,
    false,
    Texture.BILINEAR_SAMPLINGMODE,
  );
  tex.name = name;
  tex.hasAlpha = true;
  tex.wrapU = Texture.CLAMP_ADDRESSMODE;
  tex.wrapV = Texture.CLAMP_ADDRESSMODE;
  return tex;
}

/**
 * Lightweight instanced atmospheric life:
 * gliding seagulls, soft glowing night fireflies, wind-driven storm rain & coastal spray,
 * wispy billboard chimney steam/smoke, and drifting underground arcane embers.
 */
export class AmbientEffects {
  private puffTex: RawTexture;
  private glowTex: RawTexture;

  private birdMat: StandardMaterial;
  private wingMat: StandardMaterial;
  private fireflyMat: StandardMaterial;
  private rainMat: StandardMaterial;
  private moteVioletMat: StandardMaterial;
  private moteAmberMat: StandardMaterial;
  private steamMat: StandardMaterial;
  private smokeMat: StandardMaterial;
  private sprayMat: StandardMaterial;

  private bodyProto: Mesh;
  private wingProto: Mesh;
  private fireflyProto: Mesh;
  private rainProto: Mesh;
  private moteVioletProto: Mesh;
  private moteAmberProto: Mesh;
  private steamProto: Mesh;
  private smokeProto: Mesh;
  private sprayProto: Mesh;

  private birds: Bird[] = [];
  private fireflies: Firefly[] = [];
  private rain: RainDrop[] = [];
  private motes: CryptMote[] = [];
  private puffs: Puff[] = [];
  private sprays: SurfSpray[] = [];
  private emitterSignature = '';
  private layer: Layer = 'surface';
  private daylight = 1;
  private storm = 0;
  private density = 1; // 0.35 low, 0.75 medium, 1 high

  constructor(
    private scene: Scene,
    private glow?: GlowLayer,
  ) {
    this.puffTex = createSoftSpriteTexture(scene, 'ambient-wisp-puff', 'puff', 64);
    this.glowTex = createSoftSpriteTexture(scene, 'ambient-soft-glow', 'glow', 64);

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
    this.fireflyMat.opacityTexture = this.glowTex;
    this.fireflyMat.alphaMode = Engine.ALPHA_ADD;
    this.fireflyMat.alpha = 0.9;
    this.fireflyMat.backFaceCulling = false;

    this.rainMat = new StandardMaterial('storm-rain-mat', scene);
    this.rainMat.disableLighting = true;
    this.rainMat.emissiveColor = Color3.FromHexString('#c4ddf0');
    this.rainMat.alpha = 0.38;

    this.moteVioletMat = new StandardMaterial('crypt-mote-violet', scene);
    this.moteVioletMat.disableLighting = true;
    this.moteVioletMat.emissiveColor = Color3.FromHexString('#c378ff');
    this.moteVioletMat.opacityTexture = this.glowTex;
    this.moteVioletMat.alphaMode = Engine.ALPHA_ADD;
    this.moteVioletMat.alpha = 0.85;
    this.moteVioletMat.backFaceCulling = false;

    this.moteAmberMat = new StandardMaterial('crypt-mote-amber', scene);
    this.moteAmberMat.disableLighting = true;
    this.moteAmberMat.emissiveColor = Color3.FromHexString('#ffb657');
    this.moteAmberMat.opacityTexture = this.glowTex;
    this.moteAmberMat.alphaMode = Engine.ALPHA_ADD;
    this.moteAmberMat.alpha = 0.9;
    this.moteAmberMat.backFaceCulling = false;

    this.steamMat = new StandardMaterial('cafe-steam-mat', scene);
    this.steamMat.disableLighting = true;
    this.steamMat.emissiveColor = Color3.FromHexString('#f4efe4');
    this.steamMat.opacityTexture = this.puffTex;
    this.steamMat.alpha = 0.44;
    this.steamMat.backFaceCulling = false;

    this.smokeMat = new StandardMaterial('gen-smoke-mat', scene);
    this.smokeMat.disableLighting = true;
    this.smokeMat.emissiveColor = Color3.FromHexString('#7e8580');
    this.smokeMat.opacityTexture = this.puffTex;
    this.smokeMat.alpha = 0.48;
    this.smokeMat.backFaceCulling = false;

    this.sprayMat = new StandardMaterial('storm-spray-mat', scene);
    this.sprayMat.disableLighting = true;
    this.sprayMat.emissiveColor = Color3.FromHexString('#d6ebef');
    this.sprayMat.opacityTexture = this.puffTex;
    this.sprayMat.alpha = 0.36;
    this.sprayMat.backFaceCulling = false;

    this.bodyProto = MeshBuilder.CreateSphere('seagull-body-proto', { diameterX: 0.24, diameterY: 0.18, diameterZ: 0.68, segments: 5 }, scene);
    this.bodyProto.material = this.birdMat;
    this.bodyProto.isVisible = false;
    this.bodyProto.isPickable = false;

    this.wingProto = MeshBuilder.CreateBox('seagull-wing-proto', { width: 0.78, height: 0.04, depth: 0.22 }, scene);
    this.wingProto.material = this.wingMat;
    this.wingProto.isVisible = false;
    this.wingProto.isPickable = false;

    // Soft additive billboard sprites replace hard geometric spheres
    this.fireflyProto = MeshBuilder.CreatePlane('firefly-proto', { size: 0.42 }, scene);
    this.fireflyProto.billboardMode = Mesh.BILLBOARDMODE_ALL;
    this.fireflyProto.material = this.fireflyMat;
    this.fireflyProto.isVisible = false;
    this.fireflyProto.isPickable = false;

    this.rainProto = MeshBuilder.CreateBox('rain-proto', { width: 0.03, height: 2.5, depth: 0.03 }, scene);
    this.rainProto.material = this.rainMat;
    this.rainProto.isVisible = false;
    this.rainProto.isPickable = false;

    this.moteVioletProto = MeshBuilder.CreatePlane('mote-v-proto', { size: 0.38 }, scene);
    this.moteVioletProto.billboardMode = Mesh.BILLBOARDMODE_ALL;
    this.moteVioletProto.material = this.moteVioletMat;
    this.moteVioletProto.isVisible = false;
    this.moteVioletProto.isPickable = false;
    this.glow?.addIncludedOnlyMesh(this.moteVioletProto);

    this.moteAmberProto = MeshBuilder.CreatePlane('mote-a-proto', { size: 0.34 }, scene);
    this.moteAmberProto.billboardMode = Mesh.BILLBOARDMODE_ALL;
    this.moteAmberProto.material = this.moteAmberMat;
    this.moteAmberProto.isVisible = false;
    this.moteAmberProto.isPickable = false;
    this.glow?.addIncludedOnlyMesh(this.moteAmberProto);

    this.steamProto = MeshBuilder.CreatePlane('steam-proto', { size: 0.88 }, scene);
    this.steamProto.billboardMode = Mesh.BILLBOARDMODE_ALL;
    this.steamProto.material = this.steamMat;
    this.steamProto.isVisible = false;
    this.steamProto.isPickable = false;

    this.smokeProto = MeshBuilder.CreatePlane('smoke-proto', { size: 1.05 }, scene);
    this.smokeProto.billboardMode = Mesh.BILLBOARDMODE_ALL;
    this.smokeProto.material = this.smokeMat;
    this.smokeProto.isVisible = false;
    this.smokeProto.isPickable = false;

    this.sprayProto = MeshBuilder.CreatePlane('spray-proto', { size: 1.85 }, scene);
    this.sprayProto.billboardMode = Mesh.BILLBOARDMODE_ALL;
    this.sprayProto.material = this.sprayMat;
    this.sprayProto.isVisible = false;
    this.sprayProto.isPickable = false;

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

    // 64 storm rain streaks orbiting camera focus
    for (let i = 0; i < 64; i++) {
      const a = i * 2.39996;
      const r = Math.sqrt((i + 0.5) / 64) * 36;
      const mesh = this.rainProto.createInstance(`rain-${i}`);
      mesh.isVisible = true;
      mesh.isPickable = false;
      mesh.rotation.z = 0.28;
      mesh.setEnabled(false);
      this.rain.push({
        mesh,
        ox: Math.cos(a) * r,
        oz: Math.sin(a) * r,
        y: (i * 5.7) % 26,
        speed: 28 + (i % 5) * 3.8,
      });
    }

    // 16 coastal surf spray wisps rising along breaking shoreline waves during storms
    for (let i = 0; i < 16; i++) {
      const mesh = this.sprayProto.createInstance(`surf-spray-${i}`);
      mesh.isVisible = true;
      mesh.isPickable = false;
      mesh.setEnabled(false);
      this.sprays.push({
        mesh,
        angle: (i / 16) * Math.PI * 2 + (i % 3) * 0.11,
        phase: (i * 0.37) % 1,
        speed: 0.42 + (i % 4) * 0.08,
        radiusOffset: 26.5 + (i % 3) * 2.1,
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

    const maxSprays = Math.round(this.sprays.length * this.density);
    this.sprays.forEach((s, i) => s.mesh.setEnabled(rainActive && i < maxSprays));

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
          speed: dark ? 0.48 : 0.34,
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
        const glideMask = Math.max(0, Math.sin(time * 0.55 + b.phase * 1.3));
        const flap = Math.sin(time * b.flapRate + b.phase) * (0.14 + glideMask * 0.52);
        b.leftWing.rotation.z = flap;
        b.rightWing.rotation.z = -flap;
        b.root.rotation.z = -Math.sign(b.speed) * 0.16;
      }

      // 2. Night fireflies drifting & twinkling
      if (this.daylight < 0.52) {
        this.fireflyMat.alpha = Math.min(0.92, (0.52 - this.daylight) * 2.2);
        for (const f of this.fireflies) {
          if (!f.mesh.isEnabled()) continue;
          const t = time * 0.7 + f.phase;
          f.mesh.position.set(
            f.x + Math.cos(t) * f.radius,
            f.y + Math.sin(t * 1.45) * 0.45,
            f.z + Math.sin(t * 0.85) * f.radius,
          );
          const pulse = 0.52 + 0.58 * Math.sin(time * 3.6 + f.phase * 2.3);
          f.mesh.scaling.setAll(pulse);
        }
      }

      // 3. Storm rain falling & coastal surf spray billowing around island rim
      if (this.storm > 0.3) {
        for (const r of this.rain) {
          if (!r.mesh.isEnabled()) continue;
          r.y -= dt * r.speed;
          if (r.y < 0.2) r.y += 26;
          r.mesh.position.set(focusX + r.ox + r.y * 0.25, r.y, focusZ + r.oz);
        }
        for (const s of this.sprays) {
          if (!s.mesh.isEnabled()) continue;
          const life = (time * s.speed + s.phase) % 1;
          const rad = s.radiusOffset - life * 1.6;
          s.mesh.position.set(
            Math.cos(s.angle) * rad,
            0.35 + Math.sin(life * Math.PI) * 1.45,
            Math.sin(s.angle) * rad,
          );
          const scale = Math.sin(life * Math.PI) * (0.7 + life * 0.9);
          s.mesh.scaling.setAll(Math.max(0.05, scale));
        }
      }

      // 4. Wispy billboard cafe steam & generator exhaust puffs
      const driftX = 0.5 + this.storm * 1.5;
      for (const p of this.puffs) {
        if (!p.mesh.isEnabled()) continue;
        const life = (time * p.speed + p.phase) % 1;
        p.mesh.position.set(
          p.ex + life * driftX + Math.sin(time * 1.8 + p.phase * 6) * 0.18,
          p.ey + life * (p.dark ? 2.4 : 1.95),
          p.ez + Math.cos(time * 1.5 + p.phase * 5) * 0.14,
        );
        const s = (0.35 + life * 1.25) * Math.sin(life * Math.PI);
        p.mesh.scaling.setAll(Math.max(0.04, s * (p.dark ? 1.15 : 0.85)));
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
        const s = Math.sin(life * Math.PI) * (m.warm ? 0.95 : 1.18);
        m.mesh.scaling.setAll(Math.max(0.04, s));
      }
    }
  }

  dispose() {
    for (const b of this.birds) b.root.dispose();
    for (const f of this.fireflies) f.mesh.dispose();
    for (const r of this.rain) r.mesh.dispose();
    for (const s of this.sprays) s.mesh.dispose();
    for (const m of this.motes) m.mesh.dispose();
    for (const p of this.puffs) p.mesh.dispose();
    this.birds = [];
    this.fireflies = [];
    this.rain = [];
    this.sprays = [];
    this.motes = [];
    this.puffs = [];
    for (const proto of [
      this.bodyProto, this.wingProto, this.fireflyProto, this.rainProto, this.sprayProto,
      this.moteVioletProto, this.moteAmberProto, this.steamProto, this.smokeProto,
    ]) proto.dispose();
    for (const mat of [
      this.birdMat, this.wingMat, this.fireflyMat, this.rainMat, this.sprayMat,
      this.moteVioletMat, this.moteAmberMat, this.steamMat, this.smokeMat,
    ]) mat.dispose();
    this.puffTex.dispose();
    this.glowTex.dispose();
  }
}
