import {
  Color3,
  LoadAssetContainerAsync,
  Mesh,
  StandardMaterial,
  type AssetContainer,
  type InstancedMesh,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { CATALOG, elevation, islandRadius, isLand, world, type Building } from './content.ts';
import { coastSegments, landCells, shoreDistance, type WorldProfile } from './world.ts';
import { natureSpots } from './vegetation.ts';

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

/**
 * Instanced Cycles-baked sculptural tropical flora, cypresses, basalt headlands & beach furniture
 * streamed directly from `nature-pack.babylon` with zero primitive placeholder flash.
 */
export class NatureModels {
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
    if (typeof window !== 'undefined' && typeof fetch === 'function') {
      void this.loadBakedPack();
    }
  }

  /** Streams the 2K Cycles-baked sculptural coastal nature atlas and populates all island instances. */
  async loadBakedPack(
    url = '/art/challenge/models/nature-pack.babylon',
    loader = LoadAssetContainerAsync,
  ): Promise<boolean> {
    if (this.disposed || this.scene.isDisposed || this.bakedContainer) return false;
    try {
      const container = await loader(url, this.scene);
      if (this.disposed || this.scene.isDisposed) {
        container.dispose();
        return false;
      }
      container.addAllToScene();
      const loaded = new Map<string, Mesh>();
      for (const m of container.meshes) {
        if (!(m instanceof Mesh) || !m.name.startsWith('nature-proto-') || m.getTotalVertices() === 0) continue;
        const key = m.name.slice('nature-proto-'.length);
        // Lift baked foliage/rock albedo & warm daylight fill so Mediterranean palms & limestone stay lush under linear ACES
        if (m.material instanceof StandardMaterial) {
          m.material.diffuseColor = new Color3(1.48, 1.44, 1.24);
          m.material.emissiveColor = new Color3(0.14, 0.175, 0.105);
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
    if (this.templates.size === 0) return;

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
      const proto = this.templates.get(variant) ?? this.templates.get('palm-0');
      if (!proto) continue;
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
      const proto = this.templates.get(`bush-${Math.floor(rnd() * 2)}`) ?? this.templates.get('bush-0');
      if (!proto) continue;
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
        const proto = this.templates.get(isRock ? rockKey : 'driftwood-0') ?? this.templates.get('rock-0');
        if (!proto) continue;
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
      const proto = this.templates.get(`rock-${idx % 3}`) ?? this.templates.get('rock-0');
      if (!proto) return;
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
      const proto = this.templates.get(`beach-${i % 3}`) ?? this.templates.get('beach-0');
      if (!proto) continue;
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
  }
}
