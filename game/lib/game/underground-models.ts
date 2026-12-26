/**
 * Sculpted, Cycles-baked 3D Underground Cavern & Sanctum Environment System.
 *
 * Replaces raw primitive cones & placeholder boxes across the entire underground layer:
 *  - Main Cavern Perimeter Ring: sculpted volcanic basalt cliffs, glowing amethyst/cyan crystal
 *    outcrops, 8 sunken Lovecraftian gothic ruin archways & 8 standing bronze braziers with
 *    live volumetric GLSL fire shaders (shared across the scene).
 *  - Subterranean Descent Stairwells (syncEntries): carved stone steps, gothic archway portal &
 *    twin flickering sconce flames matching Sector V architecture.
 *  - Purchased Dungeon Chambers (syncDungeon): Cycles-baked octagonal crypt paving with bronze
 *    diamond inlays, fractured basalt masonry walls, corner braziers & Victorian-Gothic cage lift.
 *
 * Strictly low draw-calls: all 8 sculpted 3D prototypes share ONE 2K Cycles WebP PBR atlas
 * (`underground-pack.babylon`) and are instanced across the cavern. Zero GPU leaks on dispose.
 */
import {
  Color3,
  LoadAssetContainerAsync,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  Texture,
  TransformNode,
  Vector3,
  type AssetContainer,
  type InstancedMesh,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { getBuildingShaderBank } from './building-shaders.ts';
import { islandRadius, world, type WorldProfile } from './world.ts';
import { createRoomFloor, roomPortal } from './expansion-visual.ts';
import type { DungeonRoom } from './expansion.ts';

const PROTO_KEYS = [
  'cliff-0',
  'cliff-1',
  'stalagmite-0',
  'arch-0',
  'brazier-0',
  'crystal-0',
  'stairwell',
  'lift',
] as const;

type ProtoKey = (typeof PROTO_KEYS)[number];

function createWallFlame(
  name: string,
  x: number,
  y: number,
  z: number,
  width: number,
  height: number,
  parent: TransformNode,
  scene: Scene,
): TransformNode {
  const mat = getBuildingShaderBank(scene).fireInferno;
  const holder = new TransformNode(name, scene);
  holder.parent = parent;
  holder.position.set(x, y, z);
  for (let i = 0; i < 2; i++) {
    const p = MeshBuilder.CreatePlane(
      `${name}-p${i}`,
      { width, height, sideOrientation: Mesh.DOUBLESIDE },
      scene,
    );
    p.parent = holder;
    p.position.y = height * 0.42;
    p.rotation.y = (Math.PI * i) / 2;
    p.material = mat;
    p.isPickable = false;
  }
  return holder;
}

export class UndergroundModels {
  private fallbackMat: StandardMaterial | null = null;
  private fallbackCrystalMat: StandardMaterial | null = null;
  private chamberFloorMat: StandardMaterial | null = null;
  private chamberWallMat: StandardMaterial | null = null;
  private templates = new Map<ProtoKey, Mesh>();
  private bakedContainer: AssetContainer | null = null;

  private perimeterRoot: TransformNode | null = null;
  private entrySlots = new Map<number, { parent: TransformNode; inst: InstancedMesh | null }>();
  private chamberRoot: TransformNode | null = null;
  private chamberLiftSlot: { parent: TransformNode; inst: InstancedMesh | null } | null = null;
  private chamberBraziers: { parent: TransformNode; inst: InstancedMesh | null }[] = [];

  private lastProfile: WorldProfile | null = null;
  private mainCavernVisible = false;
  private disposed = false;

  constructor(
    private scene: Scene,
    private shadow?: ShadowGenerator,
  ) {
    this.buildFallbackPrototypes();
    if (typeof window !== 'undefined' && typeof fetch === 'function') {
      void this.loadBakedPack();
    }
  }

  private buildFallbackPrototypes(): void {
    const stone = new StandardMaterial('ug-fallback-stone', this.scene);
    stone.diffuseColor = Color3.FromHexString('#1e1929').toLinearSpace();
    stone.specularColor = new Color3(0.18, 0.16, 0.24);
    stone.specularPower = 26;
    this.fallbackMat = stone;

    const crystal = new StandardMaterial('ug-fallback-crystal', this.scene);
    crystal.diffuseColor = Color3.FromHexString('#9246d8').toLinearSpace();
    crystal.emissiveColor = Color3.FromHexString('#7a2ec8').scale(0.62);
    this.fallbackCrystalMat = crystal;

    const make = (key: ProtoKey, mesh: Mesh, mat: StandardMaterial) => {
      mesh.material = mat;
      mesh.isVisible = false;
      mesh.isPickable = false;
      mesh.receiveShadows = true;
      mesh.setEnabled(true);
      this.templates.set(key, mesh);
    };

    const c0 = MeshBuilder.CreateCylinder('ug-fb-cliff-0', { diameterBottom: 2.6, diameterTop: 0.4, height: 4.0, tessellation: 6 }, this.scene);
    c0.bakeCurrentTransformIntoVertices();
    make('cliff-0', c0, stone);

    const c1 = MeshBuilder.CreateCylinder('ug-fb-cliff-1', { diameterBottom: 2.8, diameterTop: 0.7, height: 3.4, tessellation: 6 }, this.scene);
    make('cliff-1', c1, stone);

    const st = MeshBuilder.CreateCylinder('ug-fb-stalagmite', { diameterBottom: 1.5, diameterTop: 0.2, height: 3.2, tessellation: 5 }, this.scene);
    make('stalagmite-0', st, stone);

    const arch = MeshBuilder.CreateBox('ug-fb-arch', { width: 3.2, height: 3.6, depth: 0.9 }, this.scene);
    make('arch-0', arch, stone);

    const braz = MeshBuilder.CreateCylinder('ug-fb-brazier', { diameterBottom: 0.9, diameterTop: 1.0, height: 2.0, tessellation: 8 }, this.scene);
    make('brazier-0', braz, stone);

    const crys = MeshBuilder.CreateCylinder('ug-fb-crystal', { diameterBottom: 0.45, diameterTop: 0.0, height: 1.4, tessellation: 6 }, this.scene);
    make('crystal-0', crys, crystal);

    const stair = MeshBuilder.CreateBox('ug-fb-stairwell', { width: 1.85, height: 0.9, depth: 1.85 }, this.scene);
    make('stairwell', stair, stone);

    const lift = MeshBuilder.CreateBox('ug-fb-lift', { width: 1.8, height: 2.2, depth: 1.8 }, this.scene);
    make('lift', lift, stone);
  }

  /** Streams the single 2K Cycles-baked underground environment kit & hot-swaps all instances. */
  async loadBakedPack(
    url = '/art/challenge/models/underground-pack.babylon',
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
      const loaded = new Map<ProtoKey, Mesh>();
      for (const m of container.meshes) {
        if (!(m instanceof Mesh) || !m.name.startsWith('ug-proto-') || m.getTotalVertices() === 0) continue;
        const key = m.name.slice('ug-proto-'.length) as ProtoKey;
        if (!(PROTO_KEYS as readonly string[]).includes(key)) continue;
        m.isVisible = false;
        m.isPickable = false;
        m.receiveShadows = true;
        m.setEnabled(true);
        loaded.set(key, m);
      }
      if (!loaded.has('cliff-0') || !loaded.has('arch-0') || !loaded.has('stairwell') || !loaded.has('lift')) {
        container.dispose();
        return false;
      }

      // Clear active instances before disposing fallback template meshes
      this.clearPerimeter();
      for (const slot of this.entrySlots.values()) {
        if (slot.inst && !slot.inst.isDisposed()) slot.inst.dispose();
        slot.inst = null;
      }
      if (this.chamberLiftSlot?.inst && !this.chamberLiftSlot.inst.isDisposed()) {
        this.chamberLiftSlot.inst.dispose();
        this.chamberLiftSlot.inst = null;
      }
      for (const br of this.chamberBraziers) {
        if (br.inst && !br.inst.isDisposed()) br.inst.dispose();
        br.inst = null;
      }

      for (const old of this.templates.values()) {
        if (!old.isDisposed()) old.dispose();
      }
      this.templates = loaded;
      this.bakedContainer = container;
      this.fallbackMat?.dispose();
      this.fallbackMat = null;
      this.fallbackCrystalMat?.dispose();
      this.fallbackCrystalMat = null;

      // Re-instantiate perimeter, stairwells & active chamber lift/braziers with Cycles-baked geometry!
      if (this.lastProfile) this.rebuildPerimeter(this.lastProfile);
      for (const [id, slot] of this.entrySlots) {
        if (!slot.parent.isDisposed()) {
          slot.inst = this.spawn('stairwell', `ug-stair-${id}`, slot.parent);
        }
      }
      if (this.chamberLiftSlot && !this.chamberLiftSlot.parent.isDisposed()) {
        this.chamberLiftSlot.inst = this.spawn('lift', 'ug-chamber-lift', this.chamberLiftSlot.parent);
      }
      for (let i = 0; i < this.chamberBraziers.length; i++) {
        const br = this.chamberBraziers[i];
        if (!br.parent.isDisposed()) {
          br.inst = this.spawn('brazier-0', `ug-chamber-brazier-${i}`, br.parent);
        }
      }
      return true;
    } catch {
      return false;
    }
  }

  private spawn(key: ProtoKey, name: string, parent: TransformNode): InstancedMesh | null {
    const proto = this.templates.get(key);
    if (!proto || proto.isDisposed()) return null;
    const inst = proto.createInstance(name);
    inst.parent = parent;
    inst.isPickable = false;
    inst.isVisible = true;
    inst.setEnabled(true);
    this.shadow?.addShadowCaster(inst);
    return inst;
  }

  private clearPerimeter(): void {
    if (this.perimeterRoot && !this.perimeterRoot.isDisposed()) {
      this.perimeterRoot.dispose();
    }
    this.perimeterRoot = null;
  }

  /** Builds the sculpted basalt cliff, sunken Lovecraftian arches, braziers & crystal ring around the cavern. */
  rebuildPerimeter(profile: WorldProfile): void {
    this.lastProfile = profile;
    this.clearPerimeter();
    if (this.disposed || this.scene.isDisposed) return;

    let s = 819;
    const rnd = () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };

    const root = new TransformNode('underground-cavern-ring', this.scene);
    const totalSlots = 48;

    for (let i = 0; i < totalSlots; i++) {
      const a = (i / totalSlots) * Math.PI * 2 + (rnd() - 0.5) * 0.05;
      const baseR = islandRadius(a, profile);
      const inwardYaw = Math.atan2(Math.cos(a), Math.sin(a)) + Math.PI;

      // Every 6th slot: monumental sunken Lovecraftian gothic archway facing cavern center
      if (i % 6 === 0) {
        const r = baseR * 0.99;
        const arch = this.spawn('arch-0', `ug-arch-${i}`, root);
        if (arch) {
          arch.position.set(Math.cos(a) * r, 0.28, Math.sin(a) * r);
          arch.rotation.y = inwardYaw;
          const sc = 0.95 + rnd() * 0.22;
          arch.scaling.setAll(sc);
        }
        continue;
      }

      // Every 6th+3 slot: ornate obsidian & bronze standing brazier pillar with live GLSL fire!
      if (i % 6 === 3) {
        const r = baseR * 0.94;
        const bx = Math.cos(a) * r;
        const bz = Math.sin(a) * r;
        const bHolder = new TransformNode(`ug-brazier-node-${i}`, root.getScene());
        bHolder.parent = root;
        bHolder.position.set(bx, 0.28, bz);
        bHolder.rotation.y = inwardYaw;
        const bInst = this.spawn('brazier-0', `ug-brazier-${i}`, bHolder);
        if (bInst) bInst.scaling.setAll(0.95);
        createWallFlame(`ug-brazier-fire-${i}`, 0, 1.98, 0, 0.85, 1.08, bHolder, this.scene);
        continue;
      }

      // Remaining slots: alternating sculpted basalt cliff outcrops & stalagmites
      const r = baseR * (0.95 + rnd() * 0.11);
      const kind: ProtoKey = i % 3 === 1 ? 'cliff-0' : i % 3 === 2 ? 'cliff-1' : 'stalagmite-0';
      const rock = this.spawn(kind, `ug-${kind}-${i}`, root);
      if (rock) {
        rock.position.set(Math.cos(a) * r, 0.25, Math.sin(a) * r);
        rock.rotation.y = inwardYaw + (rnd() - 0.5) * 0.9;
        const sx = 0.92 + rnd() * 0.55;
        const sy = 0.88 + rnd() * 0.62;
        rock.scaling.set(sx, sy, sx);
      }

      // Scattered glowing amethyst/cyan crystal outcrops nestled along inner rock shoulders
      if (i % 4 === 1) {
        const cr = baseR * (0.90 + rnd() * 0.05);
        const ca = a + 0.04;
        const crys = this.spawn('crystal-0', `ug-crystal-${i}`, root);
        if (crys) {
          crys.position.set(Math.cos(ca) * cr, 0.28, Math.sin(ca) * cr);
          crys.rotation.y = rnd() * Math.PI * 2;
          crys.scaling.setAll(0.75 + rnd() * 0.45);
        }
      }
    }

    root.setEnabled(this.mainCavernVisible);
    this.perimeterRoot = root;
  }

  /** Creates a sculpted subterranean stairwell marker for a surface-to-underground entrance. */
  createEntryMarker(buildingId: number): TransformNode {
    const marker = new TransformNode(`entry-marker-${buildingId}`, this.scene);
    const inst = this.spawn('stairwell', `ug-stair-${buildingId}`, marker);
    if (inst) inst.position.y = 0.28;
    // Twin flickering sconce flames on the carved stairwell parapet lanterns
    createWallFlame(`ug-stair-flame-l-${buildingId}`, -0.76, 1.24, -0.66, 0.22, 0.30, marker, this.scene);
    createWallFlame(`ug-stair-flame-r-${buildingId}`, 0.76, 1.24, -0.66, 0.22, 0.30, marker, this.scene);
    this.entrySlots.set(buildingId, { parent: marker, inst });
    marker.onDisposeObservable.addOnce(() => {
      this.entrySlots.delete(buildingId);
    });
    return marker;
  }

  private ensureChamberMaterials(): { floor: StandardMaterial; wall: StandardMaterial } {
    if (!this.chamberFloorMat) {
      const fm = new StandardMaterial('ug-chamber-floor-pbr', this.scene);
      const fAlb = new Texture('/art/underground/chamber-floor-albedo.webp', this.scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
      fAlb.wrapU = Texture.WRAP_ADDRESSMODE;
      fAlb.wrapV = Texture.WRAP_ADDRESSMODE;
      fAlb.uScale = 6;
      fAlb.vScale = 6;
      fAlb.anisotropicFilteringLevel = 4;

      const fNrm = new Texture('/art/underground/chamber-floor-normal.webp', this.scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
      fNrm.wrapU = Texture.WRAP_ADDRESSMODE;
      fNrm.wrapV = Texture.WRAP_ADDRESSMODE;
      fNrm.uScale = 6;
      fNrm.vScale = 6;
      fNrm.anisotropicFilteringLevel = 4;

      fm.diffuseColor = new Color3(0.95, 0.92, 0.98);
      fm.diffuseTexture = fAlb;
      fm.bumpTexture = fNrm;
      fm.bumpTexture.level = 0.85;
      fm.specularColor = new Color3(0.16, 0.14, 0.20);
      fm.specularPower = 34;
      fm.maxSimultaneousLights = 8;
      this.chamberFloorMat = fm;
    }

    if (!this.chamberWallMat) {
      const wm = new StandardMaterial('ug-chamber-wall-pbr', this.scene);
      const wAlb = new Texture('/art/underground/cavern-rock-albedo.webp', this.scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
      wAlb.wrapU = Texture.WRAP_ADDRESSMODE;
      wAlb.wrapV = Texture.WRAP_ADDRESSMODE;
      wAlb.uScale = 7;
      wAlb.vScale = 1.2;
      wAlb.anisotropicFilteringLevel = 4;

      const wNrm = new Texture('/art/underground/cavern-rock-normal.webp', this.scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
      wNrm.wrapU = Texture.WRAP_ADDRESSMODE;
      wNrm.wrapV = Texture.WRAP_ADDRESSMODE;
      wNrm.uScale = 7;
      wNrm.vScale = 1.2;
      wNrm.anisotropicFilteringLevel = 4;

      wm.diffuseColor = new Color3(0.86, 0.84, 0.92);
      wm.diffuseTexture = wAlb;
      wm.bumpTexture = wNrm;
      wm.bumpTexture.level = 1.05;
      wm.specularColor = new Color3(0.24, 0.22, 0.30);
      wm.specularPower = 28;
      wm.maxSimultaneousLights = 8;
      this.chamberWallMat = wm;
    }

    return { floor: this.chamberFloorMat, wall: this.chamberWallMat };
  }

  /** Disposes any active purchased-room vault visuals cleanly. */
  clearChamber(): void {
    if (this.chamberRoot && !this.chamberRoot.isDisposed()) {
      this.chamberRoot.dispose();
    }
    this.chamberRoot = null;
    this.chamberLiftSlot = null;
    this.chamberBraziers = [];
  }

  /** Builds a richly textured Cycles-PBR subterranean vault chamber with basalt walls, corner braziers & cage lift. */
  buildChamber(room: DungeonRoom, profile: WorldProfile): TransformNode {
    this.clearChamber();
    const root = new TransformNode(`ug-chamber-${room.id}`, this.scene);
    const { floor: floorMat, wall: wallMat } = this.ensureChamberMaterials();

    const floor = createRoomFloor(this.scene, room, profile, floorMat);
    floor.parent = root;

    const cx = world(room.x, profile) + room.size - 1;
    const cz = world(room.z, profile) + room.size - 1;

    // Subtle recessed architectural grid overlay on the crypt floor
    const lines: Vector3[][] = [];
    for (let i = 0; i <= room.size; i++) {
      const v = -room.size + i * 2;
      lines.push(
        [new Vector3(cx + v, 0.37, cz - room.size), new Vector3(cx + v, 0.37, cz + room.size)],
        [new Vector3(cx - room.size, 0.37, cz + v), new Vector3(cx + room.size, 0.37, cz + v)],
      );
    }
    const gridMesh = MeshBuilder.CreateLineSystem('chamber-grid', { lines }, this.scene);
    gridMesh.color = Color3.FromHexString('#5a4e6a');
    gridMesh.alpha = 0.12;
    gridMesh.isPickable = false;
    gridMesh.parent = root;

    // Sculpted basalt masonry perimeter walls with beveled stone coping & corner braziers
    const span = room.size * 2;
    for (const [dx, dz, w, d] of [
      [-room.size - 0.35, 0, 0.8, span + 1.5],
      [room.size + 0.35, 0, 0.8, span + 1.5],
      [0, -room.size - 0.35, span + 1.5, 0.8],
      [0, room.size + 0.35, span + 1.5, 0.8],
    ] as const) {
      const wall = MeshBuilder.CreateBox('chamber-wall', { width: w, height: 2.1, depth: d }, this.scene);
      wall.parent = root;
      wall.position.set(cx + dx, 1.32, cz + dz);
      wall.material = wallMat;
      wall.isPickable = false;
      wall.receiveShadows = true;
    }

    // 4 corner standing obsidian & bronze braziers with live GLSL flames illuminating the vault!
    this.chamberBraziers = [];
    const cornerOff = room.size - 1.1;
    let bIdx = 0;
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        const bNode = new TransformNode(`ug-chamber-brazier-node-${bIdx}`, this.scene);
        bNode.parent = root;
        bNode.position.set(cx + sx * cornerOff, 0.35, cz + sz * cornerOff);
        const bInst = this.spawn('brazier-0', `ug-chamber-brazier-${bIdx}`, bNode);
        if (bInst) bInst.scaling.setAll(0.85);
        createWallFlame(`ug-chamber-brazier-fire-${bIdx}`, 0, 1.74, 0, 0.72, 0.94, bNode, this.scene);
        this.chamberBraziers.push({ parent: bNode, inst: bInst });
        bIdx++;
      }
    }

    // Victorian-Gothic wrought-iron & tarnished-brass cage elevator platform at room portal
    const [px, pz] = roomPortal(room);
    const liftNode = new TransformNode('chamber-lift-node', this.scene);
    liftNode.parent = root;
    liftNode.position.set(world(px, profile), 0.35, world(pz, profile));
    const liftInst = this.spawn('lift', 'ug-chamber-lift', liftNode);
    this.chamberLiftSlot = { parent: liftNode, inst: liftInst };

    this.chamberRoot = root;
    return root;
  }

  setMainCavernVisible(visible: boolean): void {
    this.mainCavernVisible = visible;
    if (this.perimeterRoot && !this.perimeterRoot.isDisposed()) {
      this.perimeterRoot.setEnabled(visible);
    }
  }

  setChamberVisible(visible: boolean): void {
    if (this.chamberRoot && !this.chamberRoot.isDisposed()) {
      this.chamberRoot.setEnabled(visible);
    }
  }

  get hasBakedPack(): boolean {
    return this.bakedContainer !== null;
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.clearPerimeter();
    this.clearChamber();
    this.entrySlots.clear();
    for (const proto of this.templates.values()) {
      if (!proto.isDisposed()) proto.dispose();
    }
    this.templates.clear();
    this.bakedContainer?.dispose();
    this.bakedContainer = null;
    this.fallbackMat?.dispose();
    this.fallbackMat = null;
    this.fallbackCrystalMat?.dispose();
    this.fallbackCrystalMat = null;
    this.chamberFloorMat?.dispose(false, true);
    this.chamberFloorMat = null;
    this.chamberWallMat?.dispose(false, true);
    this.chamberWallMat = null;
  }
}
