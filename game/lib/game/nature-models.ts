import {
  Color3,
  LoadAssetContainerAsync,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  VertexBuffer,
  type AssetContainer,
  type InstancedMesh,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { CATALOG, elevation, islandRadius, isLand, world, type Building } from './content.ts';
import { coastSegments, landCells, shoreDistance, type WorldProfile } from './world.ts';
import { natureSpots } from './vegetation.ts';
import { buildSurfaceTextureSet, type SurfaceTextureSet } from './procedural-textures.ts';

type SwayEntry = {
  mesh: InstancedMesh;
  baseRx: number;
  baseRz: number;
  phase: number;
  amp: number;
  x: number;
  z: number;
  unlock: number;
};

type StaticEntry = {
  mesh: InstancedMesh;
  x: number;
  z: number;
  unlock: number;
  checkBuildings: boolean;
};

/** Instanced sculpted tropical flora, cypresses, basalt headlands and beach furniture with sea-breeze wind sway. */
export class NatureModels {
  private material: StandardMaterial | null;
  private foliageTextures: SurfaceTextureSet | null;
  private bakedContainer: AssetContainer | null = null;
  private templates = new Map<string, Mesh>();
  private swayItems: SwayEntry[] = [];
  private staticItems: StaticEntry[] = [];
  private surface = true;
  private disposed = false;
  private lastProfile: WorldProfile | null = null;
  private lastSync: { visualStage: number; buildings: Building[]; profile: WorldProfile } | null = null;

  constructor(
    private scene: Scene,
    private shadows?: ShadowGenerator,
  ) {
    this.material = new StandardMaterial('nature-vertex-colors', scene);
    this.foliageTextures = buildSurfaceTextureSet(scene, 'foliage', 128);
    this.material.diffuseColor = Color3.White();
    this.material.diffuseTexture = this.foliageTextures.diffuse;
    this.material.bumpTexture = this.foliageTextures.bump;
    this.material.bumpTexture.level = 0.55;
    this.material.specularColor = new Color3(0.06, 0.06, 0.05);
    this.material.specularPower = 28;
    this.material.emissiveColor = new Color3(0.015, 0.020, 0.014);
    this.material.maxSimultaneousLights = 8;
    this.buildPrototypes();
    if (typeof window !== 'undefined' && typeof fetch === 'function') {
      void this.loadBakedPack();
    }
  }

  /** Streams the 2K Cycles-baked sculptural coastal nature atlas and seamlessly hot-swaps all island instances. */
  async loadBakedPack(url = '/art/challenge/models/nature-pack.babylon'): Promise<boolean> {
    if (this.disposed || this.scene.isDisposed || this.bakedContainer) return false;
    try {
      const container = await LoadAssetContainerAsync(url, this.scene);
      if (this.disposed || this.scene.isDisposed) {
        container.dispose();
        return false;
      }
      container.addAllToScene();
      const loaded = new Map<string, Mesh>();
      for (const m of container.meshes) {
        if (!(m instanceof Mesh) || !m.name.startsWith('nature-proto-') || m.getTotalVertices() === 0) continue;
        const key = m.name.slice('nature-proto-'.length);
        // Lift baked foliage/rock albedo & warm daylight fill so Mediterranean palms & limestone read vividly under ACES
        if (m.material instanceof StandardMaterial) {
          m.material.diffuseColor = new Color3(1.22, 1.18, 1.06);
          m.material.emissiveColor = new Color3(0.11, 0.125, 0.088);
          m.material.specularColor = new Color3(0.08, 0.08, 0.07);
          m.material.maxSimultaneousLights = 8;
        }
        m.isVisible = false;
        m.isPickable = false;
        m.receiveShadows = true;
        m.setEnabled(true);
        loaded.set(key, m);
      }
      if (!loaded.has('palm-0') || !loaded.has('rock-0') || !loaded.has('bush-0')) {
        container.dispose();
        return false;
      }
      this.clearInstances();
      for (const oldProto of this.templates.values()) oldProto.dispose();
      this.templates = loaded;
      this.bakedContainer = container;
      if (this.foliageTextures) {
        this.foliageTextures.diffuse.dispose();
        this.foliageTextures.bump.dispose();
        this.foliageTextures = null;
      }
      if (this.material) {
        this.material.dispose();
        this.material = null;
      }
      if (this.lastProfile) {
        this.rebuild(this.lastProfile, this.surface);
        if (this.lastSync) {
          this.syncVisibility(this.surface, this.lastSync.visualStage, this.lastSync.buildings, this.lastSync.profile);
        }
      }
      return true;
    } catch {
      return false;
    }
  }

  private paint(mesh: Mesh, hex: string, shade = 1) {
    const c = Color3.FromHexString(hex).toLinearSpace();
    const colors = new Float32Array(mesh.getTotalVertices() * 4);
    for (let i = 0; i < colors.length; i += 4) {
      colors[i] = Math.min(1, c.r * shade);
      colors[i + 1] = Math.min(1, c.g * shade);
      colors[i + 2] = Math.min(1, c.b * shade);
      colors[i + 3] = 1;
    }
    mesh.setVerticesData(VertexBuffer.ColorKind, colors);
    mesh.material = this.material;
    mesh.isPickable = false;
    return mesh;
  }

  private bake(name: string, parts: Mesh[]) {
    const merged = Mesh.MergeMeshes(parts, true, true);
    if (!merged) throw new Error(`Could not bake nature prototype: ${name}`);
    merged.name = `nature-proto-${name}`;
    merged.material = this.material;
    merged.isVisible = false;
    merged.isPickable = false;
    merged.receiveShadows = true;
    this.templates.set(name, merged);
    return merged;
  }

  private buildPrototypes() {
    // 1. Three sculpted curved Coconut Palm variants (moody coastal olive-emerald fallback palette)
    const palmConfigs = [
      { height: 3.8, curveX: 0.55, curveZ: 0.2, fronds: 9, palette: ['#2c5933', '#3f723c', '#598c48'] },
      { height: 4.5, curveX: -0.45, curveZ: 0.35, fronds: 10, palette: ['#275230', '#386938', '#4f8244'] },
      { height: 3.1, curveX: 0.32, curveZ: -0.42, fronds: 8, palette: ['#306036', '#467a41', '#60944d'] },
    ];
    palmConfigs.forEach((cfg, idx) => {
      const parts: Mesh[] = [];
      const segs = 5;
      let cx = 0, cy = 0, cz = 0;
      const segH = cfg.height / segs;
      for (let i = 0; i < segs; i++) {
        const t0 = i / segs, t1 = (i + 1) / segs;
        const nx = Math.sin(t1 * Math.PI * 0.78) * cfg.curveX;
        const nz = Math.sin(t1 * Math.PI * 0.78) * cfg.curveZ;
        const dx = nx - cx, dz = nz - cz;
        const botD = (i === 0 ? 0.44 : 0.31 - t0 * 0.13);
        const topD = 0.28 - t1 * 0.12;
        const seg = this.paint(
          MeshBuilder.CreateCylinder('trunk-seg', { diameterBottom: botD, diameterTop: topD, height: segH * 1.12, tessellation: 7 }, this.scene),
          i % 2 === 0 ? '#9c7d5a' : '#856747',
        );
        seg.position.set((cx + nx) / 2, cy + segH * 0.5, (cz + nz) / 2);
        seg.rotation.z = -Math.atan2(dx, segH);
        seg.rotation.x = Math.atan2(dz, segH);
        parts.push(seg);
        cx = nx; cy += segH; cz = nz;
      }
      // Hanging coconuts nestled below crown
      for (let c = 0; c < 4; c++) {
        const ca = (c * Math.PI) / 2 + idx * 0.4;
        const nut = this.paint(
          MeshBuilder.CreateSphere('coconut', { diameter: 0.26, segments: 5 }, this.scene),
          c % 2 ? '#5d4126' : '#6c4d2e',
        );
        nut.position.set(cx + Math.cos(ca) * 0.21, cy - 0.17, cz + Math.sin(ca) * 0.21);
        nut.scaling.set(0.9, 1.15, 0.9);
        parts.push(nut);
      }
      // Sculpted arched drooping multi-segment palm fronds in 2 tiers
      for (let k = 0; k < cfg.fronds; k++) {
        const tier = k % 2;
        const a = (k / cfg.fronds) * Math.PI * 2 + tier * 0.18 + idx * 0.35;
        const cos = Math.cos(a), sin = Math.sin(a);
        const reach = tier === 0 ? 1.85 : 1.48;
        const lift = tier === 0 ? 0.38 : 0.66;
        // 3 arched segments along the frond
        const sPos = [
          { r: reach * 0.28, y: lift * 0.65, len: reach * 0.46, w: 0.48, pitch: -0.26, col: cfg.palette[0] },
          { r: reach * 0.68, y: lift * 0.45, len: reach * 0.48, w: 0.42, pitch: 0.14, col: cfg.palette[1] },
          { r: reach * 1.04, y: lift * 0.02 - 0.22, len: reach * 0.42, w: 0.24, pitch: 0.52, col: cfg.palette[2] },
        ];
        for (const s of sPos) {
          const blade = this.paint(
            MeshBuilder.CreateBox('frond', { width: s.len, height: 0.055, depth: s.w }, this.scene),
            s.col,
          );
          blade.position.set(cx + cos * s.r, cy + s.y, cz + sin * s.r);
          blade.rotation.y = -a;
          blade.rotation.z = -s.pitch;
          parts.push(blade);
        }
      }
      this.bake(`palm-${idx}`, parts);
    });

    // 2. Two Sculpted Mediterranean Cypresses + One Gnarled Ancient Coastal Olive/Banyan Canopy
    const cypressConfigs = [
      { h: 4.2, r: 0.55, col: '#1f442a' },
      { h: 3.5, r: 0.48, col: '#264d2f' },
    ];
    cypressConfigs.forEach((cfg, idx) => {
      const parts: Mesh[] = [];
      const trunk = this.paint(
        MeshBuilder.CreateCylinder('cypress-trunk', { diameterBottom: 0.24, diameterTop: 0.12, height: cfg.h * 0.35, tessellation: 6 }, this.scene),
        '#5a4939',
      );
      trunk.position.y = cfg.h * 0.17;
      parts.push(trunk);
      const spire = this.paint(
        MeshBuilder.CreateCylinder('cypress-spire', { diameterBottom: cfg.r * 1.45, diameterTop: 0.08, height: cfg.h * 0.82, tessellation: 7 }, this.scene),
        cfg.col,
      );
      spire.position.y = cfg.h * 0.56;
      parts.push(spire);
      this.bake(`cypress-${idx}`, parts);
    });

    const banyanConfigs = [
      { h: 1.85, lobes: [[0, 2.35, 0, 1.9, 1.35, '#3b6442'], [0.75, 2.05, 0.45, 1.35, 1.05, '#4c754d'], [-0.7, 2.1, -0.35, 1.4, 1.1, '#2f5437'], [0.15, 2.75, -0.25, 1.25, 0.9, '#5e8558'], [-0.35, 1.95, 0.65, 1.15, 0.9, '#39623f']], blossoms: false },
    ];
    banyanConfigs.forEach((cfg, idx) => {
      const parts: Mesh[] = [];
      parts.push(this.paint(
        MeshBuilder.CreateCylinder('banyan-trunk', { diameterBottom: 0.56, diameterTop: 0.28, height: cfg.h, tessellation: 7 }, this.scene),
        '#7b634a',
      ));
      parts[0].position.y = cfg.h / 2;
      for (const side of [-1, 1]) {
        const bough = this.paint(
          MeshBuilder.CreateCylinder('bough', { diameterBottom: 0.2, diameterTop: 0.12, height: 0.95, tessellation: 6 }, this.scene),
          '#735b43',
        );
        bough.position.set(side * 0.34, cfg.h * 0.78, side * 0.12);
        bough.rotation.z = -side * 0.52;
        parts.push(bough);
      }
      for (const [lx, ly, lz, w, h, col] of cfg.lobes as [number, number, number, number, number, string][]) {
        const puff = this.paint(
          MeshBuilder.CreateSphere('canopy-lobe', { diameter: 1, segments: 6 }, this.scene),
          col,
        );
        puff.position.set(lx, ly, lz);
        puff.scaling.set(w, h, w * 0.92);
        parts.push(puff);
      }
      if (cfg.blossoms) {
        for (let b = 0; b < 7; b++) {
          const a = b * 2.399;
          const bl = this.paint(
            MeshBuilder.CreateSphere('tree-blossom', { diameter: 0.26, segments: 4 }, this.scene),
            b % 2 ? '#ef5d7d' : '#f5a94c',
          );
          bl.position.set(Math.cos(a) * 0.82, 2.32 + (b % 3) * 0.14, Math.sin(a) * 0.78);
          parts.push(bl);
        }
      }
      this.bake(`banyan-${idx}`, parts);
    });

    // 3. Two Flowering Tropical Shrubs (hibiscus & bougainvillea rosettes)
    for (let idx = 0; idx < 2; idx++) {
      const parts: Mesh[] = [];
      const baseCol = idx === 0 ? '#326f3f' : '#408346';
      const tipCol = idx === 0 ? '#4d924b' : '#5ea652';
      const core = this.paint(MeshBuilder.CreateSphere('shrub-core', { diameter: 1.15, segments: 5 }, this.scene), baseCol);
      core.position.set(0, 0.36, 0);
      core.scaling.set(1.25, 0.68, 1.15);
      parts.push(core);
      for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3 + idx * 0.4;
        const frond = this.paint(MeshBuilder.CreateSphere('shrub-leaf', { diameter: 0.75, segments: 4 }, this.scene), k % 2 ? tipCol : baseCol);
        frond.position.set(Math.cos(a) * 0.45, 0.32 + (k % 2) * 0.12, Math.sin(a) * 0.45);
        frond.scaling.set(1.25, 0.45, 0.75);
        frond.rotation.y = -a;
        parts.push(frond);
        const bloom = this.paint(
          MeshBuilder.CreateSphere('flower', { diameter: 0.22, segments: 4 }, this.scene),
          idx === 0 ? (k % 2 ? '#ee4272' : '#ff8c42') : (k % 2 ? '#f7d154' : '#f25f8b'),
        );
        bloom.position.set(Math.cos(a + 0.3) * 0.56, 0.56 + (k % 2) * 0.14, Math.sin(a + 0.3) * 0.56);
        parts.push(bloom);
      }
      this.bake(`bush-${idx}`, parts);
    }

    // 4. Three Sculpted Angular Coastal Limestone/Volcanic Rock Clusters
    const rockSpecs = [
      [[0, 0.22, 0, 1.25, 0.68, 1.05, '#b6b09c'], [0.58, 0.14, 0.34, 0.82, 0.45, 0.74, '#9a9585'], [-0.52, 0.12, -0.25, 0.7, 0.38, 0.65, '#8f907f']],
      [[0, 0.3, 0, 1.45, 0.92, 1.12, '#aea895'], [-0.62, 0.18, 0.4, 0.95, 0.55, 0.85, '#959082'], [0.48, 0.12, -0.42, 0.68, 0.34, 0.72, '#c2bcab']],
      [[0, 0.18, 0, 0.95, 0.52, 0.88, '#a49e8d'], [0.42, 0.1, 0.22, 0.56, 0.32, 0.54, '#bab4a2']],
    ];
    rockSpecs.forEach((boulders, idx) => {
      const parts: Mesh[] = [];
      for (const [bx, by, bz, sx, sy, sz, col] of boulders as [number, number, number, number, number, number, string][]) {
        const rock = this.paint(MeshBuilder.CreatePolyhedron('rock-boulder', { type: 2, size: 0.58 }, this.scene), col);
        rock.position.set(bx, by, bz);
        rock.scaling.set(sx, sy, sz);
        rock.rotation.set(bx * 0.7, bz * 1.1, by * 0.5);
        parts.push(rock);
      }
      this.bake(`rock-${idx}`, parts);
    });

    // Driftwood log with stub branch
    const driftParts: Mesh[] = [];
    const log = this.paint(MeshBuilder.CreateCylinder('drift-log', { diameterBottom: 0.24, diameterTop: 0.14, height: 1.85, tessellation: 6 }, this.scene), '#846f59');
    log.rotation.z = Math.PI / 2;
    log.position.y = 0.08;
    driftParts.push(log);
    const stub = this.paint(MeshBuilder.CreateCylinder('drift-stub', { diameterBottom: 0.12, diameterTop: 0.06, height: 0.55, tessellation: 5 }, this.scene), '#73604c');
    stub.position.set(0.25, 0.16, 0.16);
    stub.rotation.set(0.6, 0.3, 0.7);
    driftParts.push(stub);
    this.bake('driftwood-0', driftParts);

    // 5. Three Sculpted Beach Resort Umbrella + Dual Lounger Sets
    const beachCanopies = ['#e05845', '#1e9a8d', '#eda136'];
    const beachTowels = ['#2ec4b6', '#e63956', '#ff9f1c'];
    beachCanopies.forEach((canopyCol, idx) => {
      const parts: Mesh[] = [];
      const pole = this.paint(MeshBuilder.CreateCylinder('umb-pole', { diameter: 0.08, height: 2.35, tessellation: 8 }, this.scene), '#b59367');
      pole.position.y = 1.17;
      parts.push(pole);
      // Alternating striped canopy segments
      for (let s = 0; s < 8; s++) {
        const a = (s * Math.PI) / 4;
        const wedge = this.paint(
          MeshBuilder.CreateBox('umb-panel', { width: 0.92, height: 0.07, depth: 1.25 }, this.scene),
          s % 2 === 0 ? canopyCol : '#f6eedb',
        );
        wedge.position.set(Math.cos(a) * 0.58, 2.18, Math.sin(a) * 0.58);
        wedge.rotation.y = -a + Math.PI / 2;
        wedge.rotation.x = 0.28;
        parts.push(wedge);
      }
      const cap = this.paint(MeshBuilder.CreateSphere('umb-finial', { diameter: 0.24, segments: 6 }, this.scene), '#f7f1e3');
      cap.position.y = 2.43;
      parts.push(cap);
      // Pair of wooden loungers with angled backrest, pillow & towel
      for (const offset of [-0.92, 0.92]) {
        const deck = this.paint(MeshBuilder.CreateBox('lounger', { width: 0.84, height: 0.12, depth: 1.85 }, this.scene), '#c69a64');
        deck.position.set(offset, 0.16, 0.35);
        parts.push(deck);
        const back = this.paint(MeshBuilder.CreateBox('lounger-back', { width: 0.82, height: 0.11, depth: 0.65 }, this.scene), '#b88b55');
        back.position.set(offset, 0.34, -0.44);
        back.rotation.x = 0.52;
        parts.push(back);
        const towel = this.paint(
          MeshBuilder.CreateBox('towel', { width: 0.70, height: 0.045, depth: 1.48 }, this.scene),
          offset > 0 ? '#f7f3e8' : beachTowels[idx],
        );
        towel.position.set(offset, 0.24, 0.38);
        parts.push(towel);
        const pillow = this.paint(MeshBuilder.CreateCylinder('pillow', { diameter: 0.2, height: 0.62, tessellation: 8 }, this.scene), '#fff9ec');
        pillow.position.set(offset, 0.48, -0.52);
        pillow.rotation.z = Math.PI / 2;
        parts.push(pillow);
      }
      // Side cocktail table with tropical drink
      const tbl = this.paint(MeshBuilder.CreateCylinder('table-top', { diameter: 0.52, height: 0.07, tessellation: 10 }, this.scene), '#b58753');
      tbl.position.set(0, 0.42, 0.9);
      parts.push(tbl);
      const leg = this.paint(MeshBuilder.CreateCylinder('table-leg', { diameter: 0.1, height: 0.42, tessellation: 8 }, this.scene), '#8e663d');
      leg.position.set(0, 0.21, 0.9);
      parts.push(leg);
      const drink = this.paint(MeshBuilder.CreateCylinder('drink', { diameterBottom: 0.1, diameterTop: 0.15, height: 0.2, tessellation: 8 }, this.scene), '#58e2f5');
      drink.position.set(0.06, 0.54, 0.9);
      parts.push(drink);
      this.bake(`beach-${idx}`, parts);
    });
  }

  private clearInstances() {
    for (const item of this.swayItems) {
      this.shadows?.removeShadowCaster(item.mesh);
      item.mesh.dispose();
    }
    for (const item of this.staticItems) {
      this.shadows?.removeShadowCaster(item.mesh);
      item.mesh.dispose();
    }
    this.swayItems = [];
    this.staticItems = [];
  }

  rebuild(profile: WorldProfile, surface: boolean) {
    this.surface = surface;
    this.lastProfile = profile;
    this.clearInstances();
    let s = 451;
    const rnd = () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };

    // 1. Trees (Sculpted curved palms, dark Mediterranean cypresses & gnarled coastal olive/banyan)
    for (const { x, z, seed } of natureSpots(profile, 'tree')) {
      s = seed;
      const rTree = rnd();
      const isPalm = rTree > 0.44;
      const isCypress = !isPalm && rTree > 0.16 && this.templates.has('cypress-0');
      const variant = isPalm
        ? `palm-${Math.floor(rnd() * 3)}`
        : isCypress
          ? `cypress-${Math.floor(rnd() * 2)}`
          : 'banyan-0';
      const proto = this.templates.get(variant) ?? this.templates.get('palm-0')!;
      const inst = proto.createInstance(`tree-${x.toFixed(1)}-${z.toFixed(1)}`);
      inst.position.set(x, elevation(x, z, profile) - 0.06, z);
      const scale = isPalm ? 0.84 + rnd() * 0.34 : isCypress ? 0.86 + rnd() * 0.36 : 0.86 + rnd() * 0.32;
      inst.scaling.set(scale, scale * (0.94 + rnd() * 0.16), scale);
      const baseRx = (rnd() - 0.5) * 0.08;
      const baseRz = (rnd() - 0.5) * 0.10;
      inst.rotation.set(baseRx, rnd() * Math.PI * 2, baseRz);
      inst.isVisible = true;
      inst.isPickable = false;
      inst.setEnabled(surface);
      this.shadows?.addShadowCaster(inst);
      this.swayItems.push({
        mesh: inst,
        baseRx,
        baseRz,
        phase: x * 0.37 + z * 0.29 + rnd() * 6.28,
        amp: isPalm ? 0.038 : isCypress ? 0.024 : 0.018,
        x,
        z,
        unlock: -1,
      });
    }

    // 2. Flowering tropical bushes
    for (const { x, z, seed } of natureSpots(profile, 'bush')) {
      s = seed;
      const proto = this.templates.get(`bush-${Math.floor(rnd() * 2)}`)!;
      const inst = proto.createInstance(`bush-${x.toFixed(1)}-${z.toFixed(1)}`);
      inst.position.set(x, elevation(x, z, profile) - 0.04, z);
      const scale = 0.82 + rnd() * 0.38;
      inst.scaling.setAll(scale);
      inst.rotation.y = rnd() * Math.PI * 2;
      inst.isVisible = true;
      inst.isPickable = false;
      inst.setEnabled(surface);
      this.staticItems.push({ mesh: inst, x, z, unlock: -1, checkBuildings: true });
    }

    // 3. Dramatic Mediterranean coastal limestone headlands, sea-cliffs & hill crag clusters
    const sites = landCells(profile);
    const coast = coastSegments(profile);
    if (coast.length) {
      const count = Math.min(145, Math.ceil(sites.length * 0.11));
      for (let i = 0; i < count; i++) {
        const edge = coast[Math.floor(rnd() * coast.length)];
        const x = (edge[0] + edge[2]) / 2, z = (edge[1] + edge[3]) / 2, a = Math.atan2(z, x);
        // Preserve clean sunlit sandy bays (~42% of shore) and northern shipping/pier approach
        const headland = Math.sin(a * 3.0 + 0.8) + 0.55 * Math.cos(a * 5.0 - 0.4);
        if (headland < -0.14 && rnd() > 0.24) continue;
        const isRock = rnd() > 0.16;
        const rRock = rnd();
        const rockKey = rRock < 0.18 ? 'rock-2' : rRock < 0.58 ? 'rock-0' : 'rock-1';
        const proto = this.templates.get(isRock ? rockKey : 'driftwood-0')!;
        const inst = proto.createInstance(`coast-${i}`);
        const scale = isRock
          ? (headland > 0.55 ? 1.15 + rnd() * 1.15 : 0.78 + rnd() * 0.85)
          : 0.8 + rnd() * 0.55;
        inst.position.set(x, isRock ? -0.06 : 0.07, z);
        inst.scaling.set(scale, scale * (0.88 + rnd() * 0.48), scale);
        inst.rotation.y = a + rnd() * Math.PI;
        inst.isVisible = true;
        inst.isPickable = false;
        inst.setEnabled(surface);
        this.staticItems.push({ mesh: inst, x, z, unlock: -1, checkBuildings: true });
      }
    }

    // 3b. Sculpted Mediterranean limestone hill outcrops (hidden automatically if built over)
    s = 733;
    const hillSpots: [number, number, number][] = [
      [10.2, 11.4, 1.55], [7.8, 12.6, 1.25], [12.4, 8.8, 1.15],
      [-15.2, 5.4, 1.48], [-17.4, 3.6, 1.18], [-13.6, 7.2, 1.05],
      [15.8, -6.5, 1.22], [-12.5, -13.2, 1.12], [6.4, 16.2, 1.32],
    ];
    hillSpots.forEach(([hx, hz, hs], idx) => {
      if (!isLand(hx, hz, 2.2, profile)) return;
      const proto = this.templates.get(`rock-${idx % 3}`)!;
      const inst = proto.createInstance(`hill-crag-${idx}`);
      inst.position.set(hx, elevation(hx, hz, profile) - 0.16, hz);
      inst.scaling.set(hs * 1.15, hs * 0.92, hs * 1.05);
      inst.rotation.set((rnd() - 0.5) * 0.18, rnd() * Math.PI * 2, (rnd() - 0.5) * 0.18);
      inst.isVisible = true;
      inst.isPickable = false;
      inst.setEnabled(surface);
      this.shadows?.addShadowCaster(inst);
      this.staticItems.push({ mesh: inst, x: hx, z: hz, unlock: -1, checkBuildings: true });
    });

    // 4. Beach resort umbrella & lounger stations (unlock at visualStage >= 3)
    s = 927;
    const beachAngles = [0.45, 0.85, 1.35, 1.85, 2.35, 3.4, 3.85, 4.4, 5.1, 5.65];
    for (let i = 0; i < beachAngles.length; i++) {
      const a = beachAngles[i] + (rnd() - 0.5) * 0.1;
      const r = islandRadius(a, profile) * (0.87 + rnd() * 0.05);
      const x = Math.cos(a) * r, z = Math.sin(a) * r;
      if (!isLand(x, z, 1.5, profile) || shoreDistance(x, z, profile) > 5) continue;
      const proto = this.templates.get(`beach-${i % 3}`)!;
      const inst = proto.createInstance(`beach-set-${i}`);
      inst.position.set(x, elevation(x, z, profile), z);
      inst.rotation.y = a + Math.PI + (rnd() - 0.5) * 0.4;
      inst.isVisible = true;
      inst.isPickable = false;
      inst.setEnabled(false);
      this.shadows?.addShadowCaster(inst);
      this.staticItems.push({ mesh: inst, x, z, unlock: 3, checkBuildings: true });
    }
  }

  syncVisibility(surface: boolean, visualStage: number, buildings: Building[], profile: WorldProfile) {
    this.surface = surface;
    this.lastSync = { visualStage, buildings, profile };
    const surfaceBuildings = surface ? buildings.filter((b) => b.layer === 'surface').map((b) => {
      const size = CATALOG[b.kind].size;
      return { cx: world(b.x, profile) + size - 1, cz: world(b.z, profile) + size - 1, limit: size + 1 };
    }) : [];
    const blocked = (x: number, z: number) =>
      surfaceBuildings.some((b) => Math.abs(b.cx - x) < b.limit && Math.abs(b.cz - z) < b.limit);

    for (const item of this.swayItems) {
      item.mesh.setEnabled(surface && visualStage >= item.unlock && !blocked(item.x, item.z));
    }
    for (const item of this.staticItems) {
      item.mesh.setEnabled(
        surface &&
        visualStage >= item.unlock &&
        (!item.checkBuildings || !blocked(item.x, item.z)),
      );
    }
  }

  setSurface(surface: boolean) {
    this.surface = surface;
    if (!surface) {
      for (const item of this.swayItems) item.mesh.setEnabled(false);
      for (const item of this.staticItems) item.mesh.setEnabled(false);
    }
  }

  animate(time: number, storm: number, paused: boolean) {
    if (!this.surface || paused) return;
    const wind = 1 + storm * 2.8;
    const speed = 1.45 + storm * 2.1;
    const gustLean = storm * 0.14;
    for (const item of this.swayItems) {
      if (!item.mesh.isEnabled()) continue;
      const w = Math.sin(time * speed + item.phase) + 0.34 * Math.sin(time * (speed * 2.15) + item.phase * 1.6);
      item.mesh.rotation.z = item.baseRz + w * item.amp * wind + gustLean;
      item.mesh.rotation.x = item.baseRx + Math.cos(time * (speed * 0.82) + item.phase) * item.amp * 0.55 * wind;
    }
  }

  dispose() {
    this.disposed = true;
    this.clearInstances();
    for (const proto of this.templates.values()) proto.dispose();
    this.templates.clear();
    if (this.bakedContainer) {
      this.bakedContainer.dispose();
      this.bakedContainer = null;
    }
    if (this.foliageTextures) {
      this.foliageTextures.diffuse.dispose();
      this.foliageTextures.bump.dispose();
      this.foliageTextures = null;
    }
    if (this.material) {
      this.material.dispose();
      this.material = null;
    }
  }
}
