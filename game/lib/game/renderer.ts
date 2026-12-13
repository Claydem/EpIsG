import { PlacementPreview } from './placement-preview';
import {
  ArcRotateCamera,
  Camera,
  Color3,
  Color4,
  Constants,
  DirectionalLight,
  Engine,
  HemisphericLight,
  GlowLayer,
  FxaaPostProcess,
  PointLight,
  Mesh,
  MeshBuilder,
  RawTexture,
  Scene,
  ShaderMaterial,
  ShadowGenerator,
  StandardMaterial,
  TransformNode,
  Vector3,
  VertexData,
  VertexBuffer,
  type Material,
} from './babylon.ts';
import {
  CATALOG,
  CELL,
  elevation,
  grid,
  islandRadius,
  isLand,
  world,
  type Building,
  type BuildingKind,
  type Layer,
} from './content';
import { createOcean, createBedrock } from './environment';
import { VisitorModels } from './visitor-models';
import { TransportModels } from './transport-models';
import type { TransportState } from './transport';
import { createBuildingModel } from './building-models';
import { createEntranceFence } from './starter-models';
import { OrderModels } from './order-models';
import { roomCapacity } from './community-layout';
import type { GameState, VIP } from './simulation';
import { selectableEntity, visiblePickTarget } from './picking';

import { worldSize, worldScale, isReclaimed, isTileWorld, originalWorld, type WorldProfile } from './world';
import { createRoomFloor } from './expansion-visual';
import { createIslandGround } from './terrain-geometry';
import { roomContains, roomPortal, type DungeonState, type DungeonRoom } from './expansion';
import { daylightAt } from './daylight';
import { ChallengeModels } from './challenge-models';
import { configureOrbit, MapPointerGesture } from './camera-controls';
import { NightLighting } from './night-lighting';
import { animateMegaproject } from './megaproject-models';
import { CollapseVisual } from './collapse-visual';
import { createAtmosphere } from './atmosphere';
import { terrainTint } from './terrain-palette';
import { NatureModels } from './nature-models';
import { AmbientEffects } from './ambient-effects';
import { DEFAULT_GRAPHICS, normalizeGraphics, type GraphicsSettings } from './graphics';
import { buildingDistrict, type DistrictId } from './districts';
import {
  buildSurfaceTextureSet,
  type MaterialSurface,
  type SurfaceTextureSet,
} from './procedural-textures';
export class IslandRenderer {
  reclaimedGround: Mesh[] = [];
  reclaiming = false;
  reclaimSize = 2;
  onReclaimPreview?: (cell:[number,number]|null)=>void;
  private reclaimHover='';
  onReclaim?: (x:number,z:number)=>void;
  canReclaim?: (x:number,z:number)=>boolean;
  private roomMeshes: Mesh[]=[];
  private activeRoom?: DungeonRoom;
  private roomKey='';
  private intactTerrain: number[] | null=null;
  setLandCollapse(progress: number) {
    for(const mesh of this.reclaimedGround)mesh.position.y=-10*progress;
    this.intactTerrain ??= Array.from(this.terrain.getVerticesData(VertexBuffer.PositionKind)??[]);
    const pos=this.intactTerrain.slice();
    for(let i=0;i<pos.length;i+=3) {
      const radius=islandRadius(Math.atan2(pos[i+2],pos[i]),originalWorld(this.profile));
      if(Math.hypot(pos[i],pos[i+2])>radius)pos[i+1]-=12*progress;
    }
    this.terrain.updateVerticesData(VertexBuffer.PositionKind,pos);
    if(progress===0)this.intactTerrain=null;
  }
  private refreshReclaimedGround() {
    for(const m of this.reclaimedGround)m.dispose();
    this.reclaimedGround=[];
  }
  setReclamation(on: boolean,size=2) {
    this.setTool(null);this.reclaiming=on;this.reclaimSize=size;this.reclaimHover='';this.onReclaimPreview?.(null);
    this.ocean.mesh.isPickable=on;
    this.ocean.mesh.metadata={terrain:on};
  }
  roomVisible(b: Building) { return b.layer==='surface' || (this.activeRoom ? roomContains(this.activeRoom,b.x,b.z) : b.x<8192); }
  syncDungeon(d: DungeonState, buildings: Building[]) {
    const room=d.rooms.find(r=>r.id===d.active),key=`${this.layer}:${d.active}:${d.rooms.length}`;
    this.activeRoom=room;
    if(this.roomKey===key)return;
    this.roomKey=key;
    for(const m of this.roomMeshes)m.dispose();this.roomMeshes=[];
    if(this.layer==='underground' && room) {
      this.undergroundFloor.setEnabled(false);
      for(const decor of this.undergroundDecor)decor.setEnabled(false);
      for(const marker of this.entryMarkers.values())marker.setEnabled(false);
      this.roomMeshes.push(createRoomFloor(this.scene,room,this.profile,this.mat('#655970')));
      const cx=this.world(room.x)+room.size-1,cz=this.world(room.z)+room.size-1;
      const lines:Vector3[][]=[];
      for(let i=0;i<=room.size;i++){
        const v=-room.size+i*2;
        lines.push([new Vector3(cx+v,.365,cz-room.size),new Vector3(cx+v,.365,cz+room.size)],[new Vector3(cx-room.size,.365,cz+v),new Vector3(cx+room.size,.365,cz+v)]);
      }
      const gridMesh=MeshBuilder.CreateLineSystem('chamber-grid',{lines},this.scene);gridMesh.color=Color3.FromHexString('#7d7188');gridMesh.isPickable=false;this.roomMeshes.push(gridMesh);
      for(const [dx,dz,w,h] of [[-room.size,0,.5,room.size*2],[room.size,0,.5,room.size*2],[0,-room.size,room.size*2,.5],[0,room.size,room.size*2,.5]])
        this.roomMeshes.push(this.box('chamber-wall',w,1.3,h,cx+dx,.9,cz+dz,'#292735'));
      const [px,pz]=roomPortal(room);
      this.roomMeshes.push(this.box('chamber-lift',1.8,.2,1.8,this.world(px),.6,this.world(pz),'#d4bddf'));
      this.camera.setTarget(new Vector3(cx,0,cz));this.camera.radius=55;
    } else if(this.layer==='underground') {
      this.undergroundFloor.setEnabled(true);
      for(const decor of this.undergroundDecor)decor.setEnabled(true);
      const entry=buildings.find(b=>['entrance','sealedEntrance'].includes(b.kind));
      if(entry)this.focus(entry.x,entry.z-3);
    }
    this.sync(buildings);
  }
  private collapse?: CollapseVisual;
  startCollapse(buildings: Building[]) { this.finishCollapse(); this.collapse = new CollapseVisual(this, buildings); }
  skipCollapse() { this.collapse?.skip(); }
  finishCollapse() { if (this.collapse) { this.collapse.dispose(); this.collapse = undefined; configureOrbit(this.camera); } }
  profile: WorldProfile = 'legacy';
  get size() {
    return worldSize(this.profile);
  }
  world(n: number) {
    return world(n, this.profile);
  }
  grid(n: number) {
    return grid(n, this.profile);
  }
  elevation(x: number, z: number) {
    return elevation(x, z, this.profile);
  }
  isLand(x: number, z: number, margin = 0) {
    return isLand(x, z, margin, this.profile);
  }
  islandRadius(a: number) {
    return islandRadius(a, this.profile);
  }
  challengeModels!: ChallengeModels;
  private nightLighting: NightLighting;
  private floodMesh?: Mesh;
  private floodVersion = -2;
  engine: Engine;
  scene: Scene;
  camera: ArcRotateCamera;
  roots = new Map<number, TransformNode>();
  visitors: VisitorModels;
  transport: TransportModels;
  orderModels?: OrderModels;
  onOrderVIP?: (id: VIP['id']) => void;
  onOrderFollower?: (id: number) => void;
  ocean: ReturnType<typeof createOcean>;
  sky: ReturnType<typeof createAtmosphere>;
  surfaceMeshes: Mesh[] = [];
  hemi: HemisphericLight;
  sun: DirectionalLight;
  underLight: PointLight;
  glow: GlowLayer;
  private views = new Map<
    Layer,
    { alpha: number; beta: number; radius: number; target: Vector3 }
  >();
  entryMarkers = new Map<number, TransformNode>();
  materials = new Map<string, StandardMaterial>();
  private surfaceTextures = new Map<MaterialSurface, SurfaceTextureSet>();
  private districtLevels: Record<DistrictId, number> = {
    commerce: 1,
    prestige: 1,
    wonder: 1,
    bastion: 1,
    sanctum: 1,
  };
  terrain: Mesh;
  private terrainMat!: StandardMaterial;
  private terrainDetailTexture!: RawTexture;
  shadow: ShadowGenerator;
  gridLines: Mesh[] = [];
  nature: TransformNode[] = [];
  natureModels!: NatureModels;
  ambient!: AmbientEffects;
  private currentDaylight = 1;
  private currentStorm = 0;
  private animatedNodes = new Set<TransformNode>();
  undergroundFloor: Mesh;
  undergroundGrid: Mesh[] = [];
  undergroundDecor: TransformNode[] = [];
  private visualStage = -1;
  private guideMark: Mesh;
  private guideCell: [number, number] | null = null;
  private guideArrow: Mesh;
  private guideHeight = 0;
  paused = false;
  active = true;
  layer: Layer = 'surface';
  tool: BuildingKind | null = null;
  movingId: number | null = null;
  placementRotation = 0;
  private placementPreview?: PlacementPreview;
  ghost: Mesh;
  selection: Mesh;
  onCell?: (x: number, z: number) => void;
  onSelect?: (id: number) => void;
  canPlace?: (kind: BuildingKind, x: number, z: number) => boolean;
  isOperating?: (building: Building) => boolean;
  lastPaint = '';
  private pointerGesture = new MapPointerGesture();
  time = 0;
  private resize?: ResizeObserver;
  private graphics: GraphicsSettings = {...DEFAULT_GRAPHICS};
  private fxaa?: FxaaPostProcess;
  private lastFrame = 0;
  constructor(
    public canvas: HTMLCanvasElement,
    profile: WorldProfile = 'legacy',
    graphics: GraphicsSettings = {...DEFAULT_GRAPHICS},
  ) {
    this.profile = profile;
    this.engine = new Engine(canvas, true, {
      stencil: true,
      preserveDrawingBuffer: false,
    });
    try {
    this.engine.setHardwareScalingLevel(
      Math.max(1, (window.devicePixelRatio || 1) / 1.5),
    );
    this.scene = new Scene(this.engine);
    this.scene.clearColor = new Color4(0.24, 0.62, 0.88, 1);
    this.scene.ambientColor = new Color3(0.35, 0.45, 0.45);
    this.scene.imageProcessingConfiguration.toneMappingEnabled = false;
    this.scene.imageProcessingConfiguration.contrast = 1.04;
    this.scene.imageProcessingConfiguration.exposure = 1.14;
    this.camera = new ArcRotateCamera(
      'camera',
      -1.15,
      0.78,
      91,
      new Vector3(0, 0, 0),
      this.scene,
    );
    this.camera.lowerRadiusLimit = 24;
    this.camera.upperRadiusLimit = 125 * worldScale(this.profile);
    this.camera.lowerBetaLimit = 0.3;
    this.camera.upperBetaLimit = 1.32;
    this.camera.wheelPrecision = 14;
    this.camera.panningSensibility = 90;
    configureOrbit(this.camera);

    if (this.camera.inputs.attached.pointers)
      (
        this.camera.inputs.attached.pointers as unknown as {
          buttons: number[];
        }
      ).buttons = [0, 1, 2];
    const hemi = (this.hemi = new HemisphericLight(
      'sky',
      new Vector3(0, 1, 0),
      this.scene,
    ));
    hemi.intensity = 1.05;
    hemi.diffuse = Color3.FromHexString('#fffdf7');
    hemi.groundColor = Color3.FromHexString('#62a096').toLinearSpace();
    const sun = (this.sun = new DirectionalLight(
      'sun',
      new Vector3(-0.55, -1, 0.4),
      this.scene,
    ));
    sun.position = new Vector3(35, 65, -35);
    sun.intensity = 1.32;
    sun.diffuse = Color3.FromHexString('#fff6e6');
    sun.specular = Color3.FromHexString('#fffbee');
    this.shadow = new ShadowGenerator(2048, sun);
    this.shadow.useBlurExponentialShadowMap = true;
    this.shadow.blurKernel = 16;
    this.shadow.darkness = 0.46;
    this.shadow.bias = .0005;
    this.shadow.normalBias = .025;
    this.sky = createAtmosphere(this.scene);
    this.ocean = createOcean(this.scene, this.profile);
    this.surfaceMeshes.push(this.ocean.mesh);
    this.visitors = new VisitorModels(
      this.scene,
      this.shadow,
      this.profile,
    );
    this.transport = new TransportModels(
      this.scene,
      this.shadow,
      this.profile,
    );
    this.underLight = new PointLight(
      'underworld-lantern',
      new Vector3(-6, 14, 0),
      this.scene,
    );
    this.underLight.diffuse = Color3.FromHexString('#c0ace5');
    this.underLight.intensity = 0;
    this.underLight.range = 90;
    this.nightLighting = new NightLighting(this);
    this.glow = new GlowLayer('artifact-glow', this.scene, {
      mainTextureRatio: 0.5,
    });
    this.glow.intensity = 0.5;
    this.glow.isEnabled = false;
    this.challengeModels = new ChallengeModels(this.scene, this.shadow);
    this.initTerrainMaterial();
    this.natureModels = new NatureModels(this.scene, this.shadow);
    this.ambient = new AmbientEffects(this.scene, this.glow);
    this.refreshReclaimedGround();
    this.terrain = this.createTerrain();
    this.terrain.receiveShadows = true;
    this.terrain.metadata = { terrain: true };
    this.undergroundFloor = createBedrock(
      this.scene,
      this.profile,
    );
    this.makeNature();
    this.makeGrid();
    this.makeUndergroundDecor();
    this.ghost = this.box('placement', 2, 0.1, 2, 0, 0, 0, '#64efc4');
    this.ghost.material = this.mat('#64efc4', 0.48);
    this.ghost.isPickable = false;
    this.ghost.setEnabled(false);
    this.selection = this.box('selection', 2, 0.06, 2, 0, 0, 0, '#dfe69a');
    this.selection.material = this.mat('#dfe69a', 0.42);
    this.selection.isPickable = false;
    this.selection.setEnabled(false);
    this.guideMark = this.box(
      'tutorial-footprint',
      2,
      0.08,
      2,
      0,
      0,
      0,
      '#ffe39b',
    );
    this.guideMark.material = this.mat('#ffe39b', 0.32);
    // Clicking the raised guide tile must target it, not the floor behind it.
    this.guideMark.isPickable = true;
    this.guideMark.metadata = { terrain: true };
    this.guideMark.setEnabled(false);
    this.guideArrow = this.cylinder(
      'tutorial-arrow',
      0.55,
      0.8,
      0,
      0,
      0,
      '#ffe39b',
      undefined,
      0,
      4,
    );
    this.guideArrow.rotation.z = Math.PI;
    this.guideArrow.material = this.mat('#ffe39b', 0.95);
    this.guideArrow.isPickable = false;
    this.guideArrow.setEnabled(false);
    // Tutorial targets remain legible through trees and neighbouring buildings.
    for (const marker of [this.guideMark, this.guideArrow]) {
      marker.renderingGroupId = 2;
      const material = marker.material as StandardMaterial;
      material.depthFunction = Constants.ALWAYS;
      material.disableDepthWrite = true;
      material.disableLighting = true;
      material.emissiveColor = Color3.FromHexString('#ffe39b');
    }
    canvas.addEventListener('pointerdown', this.down);
    canvas.addEventListener('pointermove', this.move);
    canvas.addEventListener('pointerup', this.up);
    canvas.addEventListener('pointercancel', this.cancelPointer);
    canvas.addEventListener('lostpointercapture', this.cancelPointer);
    canvas.addEventListener('contextmenu', this.menu);
    this.resize = new ResizeObserver(() => this.engine.resize());
    this.resize.observe(canvas);
    this.setGraphics(graphics);
    this.engine.runRenderLoop(() => {
      if (!this.active || document.hidden) return;
      const now = performance.now();
      const elapsed = now - this.lastFrame;
      if (this.graphics.fpsLimit && elapsed < 1000 / this.graphics.fpsLimit - 0.5) return;
      this.lastFrame = now;
      this.time += Math.min(elapsed / 1000, 0.25);
      this.animate();
      this.scene.render();
    });
    } catch (error) {
      this.resize?.disconnect();
      this.removeCanvasListeners();
      this.engine.dispose();
      throw error;
    }
  }
  private initTerrainMaterial() {
    const terrainSet = this.surfaceSet('terrain');
    this.terrainDetailTexture = terrainSet.diffuse;

    const mat = new StandardMaterial('island-terrain-mat', this.scene);
    mat.diffuseColor = Color3.White();
    mat.diffuseTexture = terrainSet.diffuse;
    mat.bumpTexture = terrainSet.bump;
    mat.bumpTexture.level = 0.62;
    mat.specularColor = new Color3(0.042, 0.042, 0.036);
    mat.specularPower = 38;
    mat.maxSimultaneousLights = 8;
    this.terrainMat = mat;
  }
  private surfaceSet(surface: MaterialSurface): SurfaceTextureSet {
    let set = this.surfaceTextures.get(surface);
    if (!set) {
      set = buildSurfaceTextureSet(this.scene, surface, surface === 'terrain' ? 192 : 160);
      this.surfaceTextures.set(surface, set);
    }
    return set;
  }
  private classifySurface(hex: string): { surface: MaterialSurface; bump: number } | null {
    const c = hex.toLowerCase();
    if (['#f1e5cc', '#f0dfba', '#e6d9b6', '#e5dcc4', '#f2ead7'].includes(c))
      return { surface: 'stucco', bump: 0.28 };
    if (['#b9683e', '#b96643', '#cc7c4e', '#ba7048', '#356e9d', '#b49a69', '#599e90'].includes(c))
      return { surface: 'terracotta', bump: 0.78 };
    if (
      [
        '#9b653d', '#a17c53', '#ac8050', '#bd9462', '#82623f', '#9b6e4a', '#8d6847',
        '#876040', '#7a5233', '#6f5338', '#c79b65', '#b4925d', '#9d794a', '#8a784e',
        '#9c895b', '#705339', '#87633e', '#a67b4d', '#a67c4e', '#7d5739', '#9b6e43',
      ].includes(c)
    )
      return { surface: 'wood', bump: 0.62 };
    if (
      [
        '#e0d4ba', '#dcd5c3', '#bcae90', '#cfc2a6', '#d8ccb0', '#8f846b', '#776e54',
        '#8c8980', '#96918a', '#8d8580', '#8b8581', '#746d71', '#928782', '#b4a18c',
        '#c7b392', '#d9c9a4',
      ].includes(c)
    )
      return { surface: 'stone', bump: 0.68 };
    if (c === '#284f4b')
      return { surface: 'marble', bump: 0.34 };
    if (
      [
        '#272031', '#2c2436', '#392f45', '#342c40', '#262031', '#292735', '#1a1524',
        '#241d2d', '#655970', '#3b3347', '#1e1826', '#2b2336', '#41354f', '#514b5b',
        '#494951', '#645967', '#514352',
      ].includes(c)
    )
      return { surface: 'basalt', bump: 0.85 };
    if (
      [
        '#b89452', '#b88f4c', '#cba65d', '#dfb667', '#e7bc68', '#e4bc58', '#cfa042',
        '#cfa556', '#c89b44', '#747d62', '#92957c', '#a3b2b5', '#8f9fa4', '#728991',
        '#5e6b6e', '#6a7d84', '#315449', '#394a49', '#3b4a48', '#434b45', '#686e65',
        '#515a56', '#b67446', '#b87846',
      ].includes(c)
    )
      return { surface: 'metal', bump: 0.45 };
    return null;
  }
  setDistrictLevels(
    levels: Partial<Record<DistrictId, number>> | undefined,
    buildings?: Building[],
  ) {
    const next: Record<DistrictId, number> = {
      commerce: levels?.commerce ?? 1,
      prestige: levels?.prestige ?? 1,
      wonder: levels?.wonder ?? 1,
      bastion: levels?.bastion ?? 1,
      sanctum: levels?.sanctum ?? 1,
    };
    const changed = (Object.keys(next) as DistrictId[]).some(
      (id) => this.districtLevels[id] !== next[id],
    );
    if (!changed) return;
    this.districtLevels = next;
    if (buildings) this.sync(buildings, false);
  }
  setGraphics(value: GraphicsSettings) {
    this.graphics = normalizeGraphics(value);
    const scaling = 1 / this.graphics.resolution;
    if (this.engine.getHardwareScalingLevel() !== scaling) {
      this.engine.setHardwareScalingLevel(scaling);
      this.engine.resize();
    }
    this.scene.shadowsEnabled = this.graphics.shadows !== 'off';
    this.shadow.mapSize = this.graphics.shadows === 'high' ? 2048 : 1024;
    this.shadow.useBlurExponentialShadowMap = this.graphics.shadows === 'high';
    this.shadow.useExponentialShadowMap = this.graphics.shadows === 'medium';
    if (this.graphics.antialiasing && !this.fxaa) this.fxaa = new FxaaPostProcess('island-edge-antialias', 1, this.camera);
    if (!this.graphics.antialiasing && this.fxaa) { this.fxaa.dispose(this.camera); this.fxaa = undefined; }
    this.glow.isEnabled = this.layer === 'underground' && this.graphics.glow;
    const ambientQuality = this.graphics.shadows === 'off' ? 'low' : this.graphics.shadows;
    this.ambient?.setQuality(ambientQuality);
    this.ambient?.setState(this.layer, this.currentDaylight, this.currentStorm);
    this.lastFrame = performance.now();
  }
  setWorld(profile: WorldProfile) {
    if (profile === this.profile) return;
    if(isTileWorld(profile) && isTileWorld(this.profile) && profile.base===this.profile.base && profile.startArea===this.profile.startArea) {
      this.profile=profile;this.visitors.profile=profile;this.transport.profile=profile;
      if(this.orderModels)this.orderModels.profile=profile;
      this.terrain.dispose();this.terrain=this.createTerrain();this.terrain.setEnabled(this.layer==='surface');
      this.intactTerrain=null;
      for(const n of this.nature)n.dispose();this.nature=[];
      for(const m of this.surfaceMeshes)if(m!==this.ocean.mesh&&!m.isDisposed())m.dispose();
      this.surfaceMeshes=[this.ocean.mesh];
      for(const m of this.gridLines)m.dispose();this.gridLines=[];
      this.makeNature();this.makeGrid();
      for(const m of this.surfaceMeshes)m.setEnabled(this.layer==='surface');
      this.ocean.updateCoast(profile);
      this.floodVersion=-2;return;
    }
    const coastalChange = isReclaimed(profile) && isReclaimed(this.profile);
    this.profile = profile;
    this.roomKey='';
    this.nightLighting.clear();
    if (!coastalChange) this.views.clear();
    this.ocean.dispose();
    this.undergroundFloor.material?.dispose(false,true);
    for (const root of this.roots.values()) root.dispose();
    this.roots.clear();
    this.animatedNodes.clear();
    this.constructionRoots.clear();
    for (const marker of this.entryMarkers.values()) marker.dispose();
    this.entryMarkers.clear();
    for (const n of [
      ...this.nature,
      ...this.gridLines,
      ...this.surfaceMeshes,
      ...this.undergroundDecor,
    ])
      n.dispose();
    this.terrain.dispose();
    this.undergroundFloor.dispose();
    this.nature = [];
    this.gridLines = [];
    this.surfaceMeshes = [];
    this.undergroundDecor = [];
    this.visitors.dispose();
    this.transport.dispose();
    this.orderModels?.dispose();
    this.orderModels = undefined;
    this.visitors = new VisitorModels(this.scene, this.shadow, profile);
    this.transport = new TransportModels(this.scene, this.shadow, profile);
    this.ocean = createOcean(this.scene, profile);
    this.surfaceMeshes.push(this.ocean.mesh);
    this.terrain = this.createTerrain();
    this.terrain.receiveShadows = true;
    this.terrain.metadata = { terrain: true };
    this.refreshReclaimedGround();
    this.undergroundFloor = createBedrock(this.scene, profile);
    this.makeNature();
    this.makeGrid();
    this.makeUndergroundDecor();
    this.camera.upperRadiusLimit = 125 * worldScale(profile);
    if (!coastalChange) this.resetView();
    this.floodVersion = -2;
  }
  syncDayNight(state: GameState) {
    if(this.layer==='surface')this.ocean.updateCoast(this.profile,this.camera.target.x,this.camera.target.z);
    const { daylight, twilight, angle } = daylightAt(state.tick);
    const surface = this.layer === 'surface';
    const storm = state.challenge.weather?.stage === 'active' && state.challenge.weather.kind !== 'heat';
    this.currentDaylight = daylight;
    this.currentStorm = storm ? 1 : 0;
    const weatherDim = storm ? .63 : 1;
    const celestial = new Vector3(-Math.cos(angle)*.85, Math.sin(angle), -.35).normalize();
    this.sky.mesh.setEnabled(surface);
    for (const material of [this.sky.material, this.ocean.material]) {
      material.setFloat('daylight',daylight);material.setFloat('twilight',twilight);
      material.setFloat('storm',storm?1:0);material.setVector3('sunDirection',celestial);
    }
    this.ambient.setState(this.layer, daylight, this.currentStorm);
    this.underLight.setEnabled(!surface);
    if (surface) {
      const sky = Color3.Lerp(new Color3(.025,.05,.105), new Color3(.24,.62,.88), daylight);
      const dusk = Color3.Lerp(sky,new Color3(.47,.23,.23),twilight*.7);
      this.scene.clearColor = new Color4(dusk.r*weatherDim,dusk.g*weatherDim,dusk.b*weatherDim,1);
      // Moonlit shadows retain enough fill to read paths and visitor silhouettes.
      const nightDim = 1 - (storm ? .18 : 0);
      this.hemi.intensity = .66*(1-daylight)*nightDim + 1.05*daylight*weatherDim;
      this.hemi.diffuse = Color3.Lerp(new Color3(.72,.81,1),new Color3(1,.98,.93),daylight);
      this.sun.intensity = .50*(1-daylight)*nightDim + 1.32*daylight*weatherDim;
      this.sun.diffuse = Color3.Lerp(new Color3(.68,.79,1),new Color3(1,.96,.88),daylight);
      this.sun.diffuse = Color3.Lerp(this.sun.diffuse,new Color3(1,.5,.24),twilight);
      const source = daylight>.5 ? celestial : celestial.negate();
      const direction = new Vector3(-source.x, -Math.max(.25,source.y), -source.z).normalize();
      this.sun.direction.copyFrom(direction);
      this.sun.position.copyFrom(direction.scale(-85));
    }
    this.nightLighting.sync(state, surface, daylight);
  }
  syncWeather(state: GameState) {
    this.syncDayNight(state);
    const c = state.challenge,
      surface = this.layer === 'surface';
    if (this.floodVersion !== c.floodRevision) {
      this.floodVersion = c.floodRevision;
      this.floodMesh?.dispose();
      const cells = c.flooded.filter((p) =>
          this.isLand(this.world(p.x), this.world(p.z)),
        ),
        pos: number[] = [],
        ix: number[] = [];
      for (const p of cells) {
        const x = this.world(p.x),
          z = this.world(p.z),
          y = this.elevation(x, z) + p.depth * 0.65 + 0.08,
          i = pos.length / 3;
        pos.push(
          x - 1,
          y,
          z - 1,
          x + 1,
          y,
          z - 1,
          x + 1,
          y,
          z + 1,
          x - 1,
          y,
          z + 1,
        );
        ix.push(i, i + 2, i + 1, i, i + 3, i + 2);
      }
      if (pos.length) {
        const mesh = new Mesh('flood-water', this.scene),
          data = new VertexData();
        data.positions = pos;
        data.indices = ix;
        data.applyToMesh(mesh);
        mesh.material = this.mat('#4d99ae', 0.65);
        mesh.isPickable = false;
        this.floodMesh = mesh;
      }
    }
    this.floodMesh?.setEnabled(surface);
  }
  mat(color: string, alpha = 1) {
    const k = color + alpha;
    let m = this.materials.get(k);
    if (!m) {
      m = new StandardMaterial(k, this.scene);
      const c = Color3.FromHexString(color);
      m.diffuseColor = c.toLinearSpace();
      m.alpha = alpha;
      m.maxSimultaneousLights = 8;
      if (alpha < 1) {
        m.disableLighting = true;
        m.emissiveColor = m.diffuseColor;
        m.diffuseColor = Color3.Black();
      } else if (c.r > 0.55 && c.g > 0.42 && c.b < 0.42 && c.r - c.b > 0.24) {
        // Warm brass / gold / gilded ornaments
        m.specularColor = new Color3(0.4, 0.32, 0.16);
        m.specularPower = 48;
      } else if (c.b > 0.5 && c.g > 0.45 && c.b >= c.r + 0.14) {
        // Reflective resort glass & pools
        m.specularColor = new Color3(0.32, 0.42, 0.48);
        m.specularPower = 72;
      } else if (c.r < 0.34 && c.g < 0.34 && c.b < 0.42) {
        // Carved gothic stone & forged iron
        m.specularColor = new Color3(0.11, 0.11, 0.14);
        m.specularPower = 36;
      } else {
        m.specularColor = new Color3(0.055, 0.055, 0.05);
        m.specularPower = 26;
      }
      if (alpha === 1) {
        const match = this.classifySurface(color);
        if (match) {
          const set = this.surfaceSet(match.surface);
          m.diffuseTexture = set.diffuse;
          m.bumpTexture = set.bump;
          m.bumpTexture.level = match.bump;
          if (match.surface === 'marble') {
            m.specularColor = new Color3(0.36, 0.34, 0.24);
            m.specularPower = 68;
          } else if (match.surface === 'metal') {
            m.specularColor = new Color3(0.42, 0.36, 0.24);
            m.specularPower = 52;
          }
        }
      }
      this.materials.set(k, m);
    }
    return m;
  }
  box(
    n: string,
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    c: string,
    root?: TransformNode,
  ) {
    const m = MeshBuilder.CreateBox(
      n,
      { width: w, height: h, depth: d },
      this.scene,
    );
    m.position.set(x, y, z);
    m.material = this.mat(c);
    if (root) m.parent = root;
    return m;
  }
  cylinder(
    n: string,
    diameter: number,
    height: number,
    x: number,
    y: number,
    z: number,
    c: string,
    root?: TransformNode,
    top?: number,
    sides = 12,
  ) {
    const m = MeshBuilder.CreateCylinder(
      n,
      {
        diameter,
        height,
        diameterTop: top ?? diameter,
        tessellation: sides,
      },
      this.scene,
    );
    m.position.set(x, y, z);
    m.material = this.mat(c);
    if (root) m.parent = root;
    return m;
  }
  sphere(
    n: string,
    size: number,
    x: number,
    y: number,
    z: number,
    c: string,
    root?: TransformNode,
  ) {
    const m = MeshBuilder.CreateSphere(
      n,
      { diameter: size, segments: 5 },
      this.scene,
    );
    m.position.set(x, y, z);
    m.material = this.mat(c);
    if (root) m.parent = root;
    return m;
  }
  ringMesh(name: string, factor: number, y: number, color: string) {
    const positions = [0, y, 0],
      indices = [];
    for (let i = 0; i <= 128; i++) {
      const a = (i / 128) * Math.PI * 2,
        r = this.islandRadius(a) * factor;
      positions.push(Math.cos(a) * r, y, Math.sin(a) * r);
      if (i < 128) indices.push(0, i + 1, i + 2);
    }
    const m = new Mesh(name, this.scene),
      vd = new VertexData();
    vd.positions = positions;
    vd.indices = indices;
    const normals: number[] = [];
    VertexData.ComputeNormals(positions, indices, normals);
    vd.normals = normals;
    vd.applyToMesh(m);
    m.material = this.mat(color);
    return m;
  }
  createTerrain() {
    if (isTileWorld(this.profile))
      return createIslandGround(this.scene, this.profile, this.terrainMat);
    const pos: number[] = [0, this.elevation(0, 0), 0];
    const c0 = Color3.FromArray(
      terrainTint(0, 0, this.elevation(0, 0), this.islandRadius(0)),
    ).toLinearSpace();
    const colors: number[] = [c0.r, c0.g, c0.b, 1];
    const uvs: number[] = [0, 0];
    const ix: number[] = [];
    const seg = 128;
    const rings = 40;

    for (let r = 1; r <= rings; r++) {
      const f = r / rings;
      for (let j = 0; j < seg; j++) {
        const a = (j / seg) * Math.PI * 2;
        const rad = this.islandRadius(a) * f;
        const x = Math.cos(a) * rad;
        const z = Math.sin(a) * rad;
        const elev = this.elevation(x, z);
        pos.push(x, elev, z);
        uvs.push(x * 0.16, z * 0.16);

        const c = Color3.FromArray(
          terrainTint(x, z, elev, this.islandRadius(a) - rad),
        );
        const lin = c.toLinearSpace();
        colors.push(lin.r, lin.g, lin.b, 1);
      }
    }

    for (let j = 0; j < seg; j++) {
      const p1 = 1 + j;
      const p2 = 1 + ((j + 1) % seg);
      ix.push(0, p1, p2);
    }

    for (let r = 2; r <= rings; r++) {
      const prevStart = 1 + (r - 2) * seg;
      const currStart = 1 + (r - 1) * seg;
      for (let j = 0; j < seg; j++) {
        const nextJ = (j + 1) % seg;
        const pPrev1 = prevStart + j;
        const pPrev2 = prevStart + nextJ;
        const pCurr1 = currStart + j;
        const pCurr2 = currStart + nextJ;
        ix.push(pPrev1, pCurr1, pPrev2, pPrev2, pCurr1, pCurr2);
      }
    }

    const m = new Mesh('island-terrain', this.scene),
      vd = new VertexData(),
      norm: number[] = [];
    VertexData.ComputeNormals(pos, ix, norm);
    vd.positions = pos;
    vd.indices = ix;
    vd.normals = norm;
    vd.colors = colors;
    vd.uvs = uvs;
    vd.applyToMesh(m, true);
    m.material = this.terrainMat;
    return m;
  }
  makeNature() {
    this.natureModels.rebuild(this.profile, this.layer === 'surface');
  }

  makeUndergroundDecor() {
    let s = 819;
    const rnd = () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
    const root = new TransformNode('underground-cavern-ring', this.scene);
    const stoneParts: Mesh[] = [];
    const crystalParts: Mesh[] = [];
    const basaltMat = this.mat('#1a1524');
    const crystalMat = this.mat('#a855e8');
    crystalMat.emissiveColor = Color3.FromHexString('#7c2fc4').scale(0.62);

    for (let i = 0; i < 44; i++) {
      const a = (i / 44) * Math.PI * 2 + (rnd() - 0.5) * 0.14;
      const r = this.islandRadius(a) * (0.86 + rnd() * 0.12);
      const x = Math.cos(a) * r;
      const z = Math.sin(a) * r;

      // Craggy multi-spire basalt outcrop
      const h = 2.6 + rnd() * 3.8;
      const main = MeshBuilder.CreateCylinder(
        'stalagmite-main',
        { diameterBottom: 1.05 + rnd() * 0.85, diameterTop: 0.12, height: h, tessellation: 6 },
        this.scene,
      );
      main.position.set(x, 0.28 + h * 0.48, z);
      main.rotation.set((rnd() - 0.5) * 0.24, rnd() * Math.PI, (rnd() - 0.5) * 0.24);
      main.material = basaltMat;
      stoneParts.push(main);

      const shoulderH = h * (0.45 + rnd() * 0.25);
      const shoulder = MeshBuilder.CreateCylinder(
        'stalagmite-shoulder',
        { diameterBottom: 0.85 + rnd() * 0.4, diameterTop: 0.15, height: shoulderH, tessellation: 5 },
        this.scene,
      );
      const oa = a + 1.2 + rnd() * 1.4;
      shoulder.position.set(x + Math.cos(oa) * 0.52, 0.28 + shoulderH * 0.45, z + Math.sin(oa) * 0.52);
      shoulder.rotation.set((rnd() - 0.5) * 0.32, rnd() * Math.PI, (rnd() - 0.5) * 0.32);
      shoulder.material = basaltMat;
      stoneParts.push(shoulder);

      // Faceted multi-shard amethyst crystal clusters on ~52% of outcrops
      if (rnd() > 0.48) {
        const shards = 2 + (i % 2);
        for (let k = 0; k < shards; k++) {
          const ch = (k === 0 ? 1.35 : 0.78) + rnd() * 0.65;
          const ca = a + Math.PI + (k - 0.5) * 0.9;
          const shard = MeshBuilder.CreateCylinder(
            'void-crystal',
            { diameterBottom: k === 0 ? 0.34 : 0.22, diameterTop: 0, height: ch, tessellation: 5 },
            this.scene,
          );
          shard.position.set(
            x + Math.cos(ca) * (0.38 + k * 0.14),
            0.35 + ch * 0.42,
            z + Math.sin(ca) * (0.38 + k * 0.14),
          );
          shard.rotation.set(Math.sin(ca) * (0.28 + rnd() * 0.25), ca, -Math.cos(ca) * (0.28 + rnd() * 0.25));
          shard.material = crystalMat;
          crystalParts.push(shard);
        }
      }
    }

    const basalt = Mesh.MergeMeshes(stoneParts, true, true);
    if (basalt) {
      basalt.name = 'underground-basalt-ring';
      basalt.parent = root;
      basalt.isPickable = false;
    }
    const crystals = Mesh.MergeMeshes(crystalParts, true, true);
    if (crystals) {
      crystals.name = 'underground-crystals-ring';
      crystals.parent = root;
      crystals.isPickable = false;
      this.glow.addIncludedOnlyMesh(crystals);
    }
    root.setEnabled(false);
    this.undergroundDecor.push(root);
  }

  makeGrid() {
    const lines: Vector3[][] = [];
    for (let x = 2; x < this.size - 2; x++)
      for (let z = 2; z < this.size - 2; z++)
        if (this.isLand(this.world(x), this.world(z), 2)) {
          const wx = this.world(x),
            wz = this.world(z);
          lines.push([
            new Vector3(
              wx - 1,
              this.elevation(wx - 1, wz - 1) + 0.04,
              wz - 1,
            ),
            new Vector3(
              wx + 1,
              this.elevation(wx + 1, wz - 1) + 0.04,
              wz - 1,
            ),
            new Vector3(
              wx + 1,
              this.elevation(wx + 1, wz + 1) + 0.04,
              wz + 1,
            ),
          ]);
        }
    if (!lines.length) return;
    const gridMesh = MeshBuilder.CreateLineSystem('grid', { lines }, this.scene);
    gridMesh.color = new Color3(0.7, 0.87, 0.72);
    gridMesh.alpha = 0.24;
    gridMesh.isPickable = false;
    gridMesh.setEnabled(false);
    this.gridLines.push(gridMesh);
  }
  createBuilding(b: Building) {
    const d = CATALOG[b.kind],
      root = new TransformNode(`building-${b.id}`, this.scene);
    root.position.set(
      this.world(b.x) + d.size - 1,
      b.layer === 'underground'
        ? 0.65
        : this.elevation(
            this.world(b.x) + d.size - 1,
            this.world(b.z) + d.size - 1,
          ),
      this.world(b.z) + d.size - 1,
    );
    root.rotation.y = (b.rotation * Math.PI) / 2;
    const span = d.size * CELL;
    if (b.kind === 'path') {
      root.rotation.y = 0;
      const tile = MeshBuilder.CreateGround(
        'path',
        { width: 1.99, height: 1.99, subdivisions: 1, updatable: true },
        this.scene,
      );
      tile.parent = root;
      tile.material = this.mat('#e0d4ba');
      const pos = tile.getVerticesData('position')!;
      for (let i = 0; i < pos.length; i += 3)
        pos[i + 1] =
          0.11 +
          (b.layer === 'surface'
            ? this.elevation(
                root.position.x + pos[i],
                root.position.z + pos[i + 2],
              ) - root.position.y
            : 0);
      tile.updateVerticesData('position', pos);
      const normals: number[] = [];
      VertexData.ComputeNormals(pos, tile.getIndices()!, normals);
      tile.updateVerticesData('normal', normals);

        this.box(
          'path-border-l',
          0.1,
          0.08,
          1.98,
          -0.95,
          0.12,
          0,
          '#c7b392',
          root,
        );
        this.box(
          'path-border-r',
          0.1,
          0.08,
          1.98,
          0.95,
          0.12,
          0,
          '#c7b392',
          root,
        );
    } else {
      createBuildingModel(this, root, b.kind, span, b.level, b.kind === 'quarters' ? roomCapacity(b) : undefined);
      const distId = buildingDistrict(b.kind);
      const distLv = this.districtLevels[distId] ?? 1;
      if (
        distLv >= 2 &&
        span >= 2 &&
        !['path', 'corridor', 'bench', 'bin', 'lamp', 'seawall'].includes(b.kind)
      ) {
        const stoneColor = b.layer === 'underground' ? '#392f45' : '#cfc2a6';
        const brassColor = distId === 'sanctum' ? '#7b589c' : '#b89452';
        const corner = span / 2 - 0.24;
        const pillarH = 0.26 + (distLv - 2) * 0.09;
        for (const sx of [-1, 1]) {
          for (const sz of [-1, 1]) {
            this.box(
              'district-plinth',
              0.24,
              pillarH,
              0.24,
              sx * corner,
              0.16 + pillarH / 2,
              sz * corner,
              stoneColor,
              root,
            );
            this.box(
              'district-brass-cap',
              0.27,
              0.06,
              0.27,
              sx * corner,
              0.18 + pillarH,
              sz * corner,
              brassColor,
              root,
            );
            if (distLv >= 4) {
              const lantern = this.cylinder(
                'district-crest-lantern',
                0.14,
                0.18,
                sx * corner,
                0.3 + pillarH,
                sz * corner,
                '#f0d285',
                root,
                0.11,
                6,
              );
              lantern.metadata = { nightWindow: true };
            }
          }
        }
      }
    }
    if(b.kind==='entrance'||b.kind==='sealedEntrance')createEntranceFence(this,root);
    if (this.challengeModels.name(b))
      void this.challengeModels.attach(b, root, span);
    // Merge static details by material; animated & night-lit pieces keep their hierarchy.
    const batches = new Map<Material, Mesh[]>();
    for (const mesh of root.getChildMeshes()) {
      const m = mesh.metadata;
      if (
        !(mesh instanceof Mesh) ||
        mesh.parent !== root ||
        !mesh.material ||
        mesh.getClassName() === 'LinesMesh' ||
        /flame|amethyst|rune|chalice|brazier|void-crystal|grimoire/.test(
          mesh.name,
        ) ||
        m?.lampGlass ||
        m?.nightWindow ||
        m?.flicker !== undefined ||
        m?.levitate !== undefined ||
        m?.flagWave !== undefined ||
        m?.pan !== undefined ||
        m?.spin ||
        m?.spinZ ||
        m?.horseBob !== undefined
      )
        continue;
      const group = batches.get(mesh.material) ?? [];
      group.push(mesh);
      batches.set(mesh.material, group);
    }
    for (const meshes of batches.values()) {
      if (meshes.length < 2) continue;
      for (const mesh of meshes) mesh.parent = null;
      const merged = Mesh.MergeMeshes(meshes, true, true);
      if (merged) {
        merged.name = 'building-details';
        merged.parent = root;
      }
    }
    for (const m of root.getChildMeshes()) {
      m.metadata = { ...m.metadata, building: b.id };
      this.shadow.addShadowCaster(m);
      m.receiveShadows = true;
    }
    const animated: TransformNode[] = [];
    for (const node of root.getDescendants(false)) {
      if (!(node instanceof TransformNode)) continue;
      const nm = node.metadata;
      if (
        nm &&
        (nm.spin ||
          nm.spinZ ||
          nm.horseBob !== undefined ||
          nm.flicker !== undefined ||
          nm.levitate !== undefined ||
          nm.flagWave !== undefined ||
          nm.pan !== undefined)
      ) {
        this.animatedNodes.add(node);
        animated.push(node);
      }
    }
    const distLv = this.districtLevels[buildingDistrict(b.kind)] ?? 1;
    root.metadata = {
      signature: `${b.kind}:${b.x}:${b.z}:${b.rotation}:${b.layer}:${b.level}:${b.god ?? 'cthulhu'}:d${distLv}`,
      animated,
    };
    root.setEnabled(b.layer === this.layer);
    this.roots.set(b.id, root);
    return root;
  }
  private hasSyncedBuildings=false;
  private constructionRoots=new Set<TransformNode>();
  sync(buildings: Building[], animateNew = true) {
    this.syncEntries(buildings);
    for (const [id, root] of this.roots) {
      const b = buildings.find((v) => v.id === id);
      const distLv = b ? (this.districtLevels[buildingDistrict(b.kind)] ?? 1) : 1;
      if (
        !b ||
        root.metadata?.signature !==
          `${b.kind}:${b.x}:${b.z}:${b.rotation}:${b.layer}:${b.level}:${b.god ?? 'cthulhu'}:d${distLv}`
      ) {
        if (root.metadata?.animated)
          for (const node of root.metadata.animated as TransformNode[])
            this.animatedNodes.delete(node);
        root.dispose();
        this.constructionRoots.delete(root);
        this.roots.delete(id);
      }
    }
    for (const b of buildings)
      if (!this.roots.has(b.id)) {
        const root=this.createBuilding(b);
        if(animateNew && this.hasSyncedBuildings&&b.kind!=='path'){
          root.metadata.buildElapsed=0;
          root.metadata.buildDust=[];
          this.constructionRoots.add(root);
          for(let i=0;i<4;i++){const dust=this.sphere('construction-dust',.55,(i%2?1:-1)*CATALOG[b.kind].size,.4,(i<2?1:-1)*CATALOG[b.kind].size,'#9b927e',root);dust.metadata={keepDecor:true,dust:true};dust.isPickable=false;root.metadata.buildDust.push(dust);}
        }
      }
    this.hasSyncedBuildings=true;
    for(const b of buildings){
      const root=this.roots.get(b.id);if(!root)continue;
      if(b.layer==='surface')root.position.y=this.elevation(root.position.x,root.position.z);
      root.setEnabled(b.layer===this.layer && this.roomVisible(b));
    }
    this.natureModels.syncVisibility(
      this.layer === 'surface',
      this.visualStage,
      buildings,
      this.profile,
    );
    this.ambient.syncEmitters(buildings, this.profile, this.isOperating);
  }
  syncEntries(buildings: Building[]) {
    const entries = buildings.filter((b) =>
      ['entrance', 'sealedEntrance'].includes(b.kind),
    );
    for (const [id, marker] of this.entryMarkers)
      if (!entries.some((b) => b.id === id)) {
        marker.dispose();
        this.entryMarkers.delete(id);
      }
    for (const b of entries) {
      let marker = this.entryMarkers.get(b.id);
      if (!marker) {
        marker = new TransformNode(`entry-marker-${b.id}`, this.scene);
        this.box(
          'entry-pad',
          1.85,
          0.12,
          1.85,
          0,
          0.4,
          0,
          '#c3addf',
          marker,
        );
        for (let i = 0; i < 4; i++)
          this.box(
            'entry-stair',
            1.4,
            0.13 + i * 0.12,
            0.3,
            0,
            0.53 + i * 0.06,
            -0.55 + i * 0.32,
            '#706381',
            marker,
          );
        for (const mesh of marker.getChildMeshes()) mesh.isPickable = false;
        this.entryMarkers.set(b.id, marker);
      }
      marker.position.set(this.world(b.x), 0, this.world(b.z));
      marker.setEnabled(this.layer === 'underground' && !this.activeRoom);
    }
  }
  beginRelocation(building: Building) {
    this.setTool(building.kind);
    this.movingId=building.id;this.placementRotation=building.rotation;
    const root=this.roots.get(building.id);
    if(root)this.placementPreview=new PlacementPreview(root);
    this.select();
  }
  setPlacementRotation(rotation: number) {
    this.placementRotation=rotation;
    if(this.placementPreview)this.placementPreview.root.rotation.y=rotation*Math.PI/2;
  }
  setTool(tool: BuildingKind | null) {
    this.placementPreview?.dispose();this.placementPreview=undefined;this.movingId=null;
    this.guideCell=null;
    this.reclaiming=false;this.ocean.mesh.isPickable=false;this.ocean.mesh.metadata={terrain:false};
    this.guideMark.setEnabled(false);
    this.guideArrow.setEnabled(false);
    this.tool = tool;
    this.lastPaint = '';
    this.ghost.setEnabled(false);
    for (const l of this.gridLines)
      l.setEnabled(!!tool && this.layer === 'surface');
  }
  setLayer(layer: Layer, buildings: Building[]) {
    this.defenseRange?.dispose();
    this.defenseRange = undefined;
    if (layer !== this.layer) {
      this.views.set(this.layer, {
        alpha: this.camera.alpha,
        beta: this.camera.beta,
        radius: this.camera.radius,
        target: this.camera.target.clone(),
      });
      const view = this.views.get(layer),
        entry = buildings.find((b) =>
          ['entrance', 'sealedEntrance'].includes(b.kind),
        );
      this.camera.alpha = view?.alpha ?? -Math.PI / 2;
      this.camera.beta = view?.beta ?? 1.02;
      this.camera.radius = view?.radius ?? 42;
      this.camera.setTarget(
        view?.target ??
          new Vector3(
            entry ? this.world(entry.x) : 0,
            0,
            entry ? this.world(entry.z) - 5 : 0,
          ),
      );
    }
    this.layer = layer;
    this.roomKey='';
    for(const mesh of this.roomMeshes)mesh.setEnabled(layer==='underground');
    this.nightLighting.setVisible(layer === 'surface');
    const surface = layer === 'surface';
    this.sky.mesh.setEnabled(surface);
    this.glow.isEnabled = !surface && this.graphics.glow;
    if (surface) {
      this.scene.fogMode = Scene.FOGMODE_NONE;
    } else {
      this.scene.fogMode = Scene.FOGMODE_EXP2;
      this.scene.fogDensity = 0.0095;
      this.scene.fogColor = Color3.FromHexString('#0b0714');
    }
    this.camera.mode = surface
      ? Camera.PERSPECTIVE_CAMERA
      : Camera.ORTHOGRAPHIC_CAMERA;
    this.camera.lowerBetaLimit = surface ? 0.3 : 0.65;
    this.camera.upperBetaLimit = surface ? 1.32 : 1.3;
    this.hemi.intensity = surface ? 1.05 : 0.72;
    this.hemi.diffuse = surface
      ? Color3.FromHexString('#fffdf7')
      : Color3.FromHexString('#c4b2dc');
    this.hemi.groundColor = surface
      ? Color3.FromHexString('#62a096').toLinearSpace()
      : Color3.FromHexString('#1e172c').toLinearSpace();
    this.sun.intensity = surface ? 1.32 : 0;
    this.underLight.intensity = surface ? 0 : 2.7;
    this.underLight.diffuse = Color3.FromHexString('#c098f0');
    this.scene.clearColor = surface
      ? new Color4(0.24, 0.62, 0.88, 1)
      : new Color4(0.01, 0.008, 0.016, 1);
    this.terrain.setEnabled(surface);
    for(const mesh of this.reclaimedGround)mesh.setEnabled(surface);
    for (const mesh of this.surfaceMeshes) mesh.setEnabled(surface);
    this.undergroundFloor.setEnabled(!surface);
    for (const decor of this.undergroundDecor) decor.setEnabled(!surface);
    for (const b of buildings)
      this.roots.get(b.id)?.setEnabled(b.layer === layer);
    this.natureModels.setSurface(surface);
    this.ambient.setState(layer, this.currentDaylight, this.currentStorm);
    this.visitors.setSurface(surface);
    this.transport.setSurface(surface);
    this.sync(buildings);
    this.selection.setEnabled(false);
    this.setTool(null);
    this.updateProjection();
  }
  updateProjection() {
    if (this.layer !== 'underground') return;
    const half = this.camera.radius * 0.28,
      aspect =
        this.engine.getRenderWidth() /
        Math.max(1, this.engine.getRenderHeight());
    this.camera.orthoTop = half;
    this.camera.orthoBottom = -half;
    this.camera.orthoLeft = -half * aspect;
    this.camera.orthoRight = half * aspect;
  }
  resetView() {
    if(this.layer==='underground' && this.activeRoom) {
      const room=this.activeRoom;this.camera.setTarget(new Vector3(this.world(room.x)+room.size-1,0,this.world(room.z)+room.size-1));
      this.camera.radius=55;this.camera.alpha=-Math.PI/2;this.camera.beta=1.02;return;
    }
    this.camera.setTarget(new Vector3(0, 0, 0));
    this.camera.radius = this.layer === 'surface' ? 91*worldScale(this.profile) : 90;
    this.camera.alpha = this.layer === 'surface' ? -1.15 : -Math.PI / 2;
    this.camera.beta = this.layer === 'surface' ? 0.78 : 1.02;
  }
  syncGuests(
    guests: {
      id: number;
      x: number;
      z: number;
      color: number;
      status: string;
      isDwarf?: boolean;
      arrivalY?: number;
    }[],
  ) {
    this.visitors.sync(guests, this.layer === 'surface');
  }
  private defenseRange?: Mesh;
  select(b?: Building) {
    this.defenseRange?.dispose();this.defenseRange=undefined;
    if (!b || b.layer !== this.layer) {
      this.selection.setEnabled(false);
      return;
    }
    const d = CATALOG[b.kind];
    this.selection.scaling.set(d.size, 1, d.size);
    this.selection.position.set(
      this.world(b.x) + d.size - 1,
      (b.layer === 'surface'
        ? this.elevation(
            this.world(b.x) + d.size - 1,
            this.world(b.z) + d.size - 1,
          )
        : 0.65) + 0.22,
      this.world(b.z) + d.size - 1,
    );
    this.selection.setEnabled(true);
    if(b.kind==='pump'){
      const points:Vector3[]=[];
      for(const [dx,dz]of [[0,-6],[6,0],[0,6],[-6,0],[0,-6]]){
        const x=this.world(b.x+dx),z=this.world(b.z+dz);points.push(new Vector3(x,this.elevation(x,z)+.35,z));
      }
      const ring=MeshBuilder.CreateLines('pump-reach',{points},this.scene);ring.color=Color3.FromHexString('#71c5ce');ring.isPickable=false;this.defenseRange=ring;
    }
  }
  syncTransport(state: TransportState, buildings: Building[]) {
    this.transport.sync(state, buildings, this.layer === 'surface');
  }
  focus(x: number, z: number) {
    this.camera.setTarget(new Vector3(this.world(x), 1, this.world(z)));
    this.camera.radius = this.layer === 'surface' ? 55 : 34;
  }
  setProgress(stage: number, buildings: Building[]) {
    if (stage === this.visualStage) return;
    this.visualStage = stage;
    this.sync(buildings);
  }
  setGuideCell(cell: [number, number] | null, kind: BuildingKind) {
    this.guideCell = this.visualStage < 9 ? cell : null;
    if (!cell || this.visualStage >= 9) {
      this.guideMark.setEnabled(false);
      this.guideArrow.setEnabled(false);
      return;
    }
    const size = CATALOG[kind].size,
      x = this.world(cell[0]) + size - 1,
      z = this.world(cell[1]) + size - 1;
    const y = this.layer === 'surface' ? this.elevation(x, z) + 0.16 : 0.85;
    this.guideMark.position.set(x, y, z);
    this.guideMark.scaling.set(size, 1, size);
    this.guideMark.setEnabled(true);
    this.guideHeight = y + 2.2;
    this.guideArrow.position.set(x, this.guideHeight, z);
    this.guideArrow.setEnabled(true);
  }
  pick() {
    return this.scene.pick(
      this.scene.pointerX,
      this.scene.pointerY,
      (m) => visiblePickTarget(m) && !!m.metadata?.terrain,
    );
  }
  placementCell(p: Vector3): [number, number] {
    const x = this.grid(p.x),
      z = this.grid(p.z);
    // The whole suggested footprint is a clickable placement target.
    if (this.guideCell && this.tool) {
      const [gx, gz] = this.guideCell,
        size = CATALOG[this.tool].size;
      if (x >= gx && x < gx + size && z >= gz && z < gz + size)
        return this.guideCell;
    }
    return [x, z];
  }
  down = (e: PointerEvent) => {
    if (e.button !== 0) return;
    const painting = !this.movingId && e.shiftKey && (this.tool === 'path');
    this.pointerGesture.begin(e.pointerId, e.clientX, e.clientY, painting);
    this.lastPaint = '';
    if (painting) this.paint();
  };
  move = (e: PointerEvent) => {
    this.pointerGesture.move(e.pointerId, e.clientX, e.clientY);
    if(this.reclaiming) {
      const p=this.pick()?.pickedPoint;if(!p){this.ghost.setEnabled(false);this.reclaimHover='';this.onReclaimPreview?.(null);return;}
      const [x,z]=this.placementCell(p);
      const key=`${x},${z}`;if(this.reclaimHover!==key){this.reclaimHover=key;this.onReclaimPreview?.([x,z]);}
      const size=this.reclaimSize,wx=this.world(x)+size-1,wz=this.world(z)+size-1;
      this.ghost.position.set(wx,Math.max(.08,this.elevation(wx,wz)+.15),wz);this.ghost.scaling.set(size,1,size);
      this.ghost.material=this.mat(this.canReclaim?.(x,z)?'#d4cb79':'#e87970',.6);this.ghost.setEnabled(true);return;
    }
    if (!this.tool) return;
    const p = this.pick()?.pickedPoint;
    if (!p) { this.ghost.setEnabled(false);this.placementPreview?.hide();return; }
    const [x, z] = this.placementCell(p),
      d = CATALOG[this.tool];
    this.ghost.position.set(
      this.world(x) + d.size - 1,
      (this.layer === 'surface'
        ? this.elevation(
            this.world(x) + d.size - 1,
            this.world(z) + d.size - 1,
          )
        : 0.65) + 0.24,
      this.world(z) + d.size - 1,
    );
    this.ghost.scaling.set(d.size, 1, d.size);
    this.ghost.material = this.mat(
      this.canPlace?.(this.tool, x, z) !== false ? '#65edbd' : '#f18280',
      0.5,
    );
    this.ghost.setEnabled(true);
    this.placementPreview?.show(this.ghost.position.subtract(new Vector3(0,.24,0)),this.placementRotation);
    if (this.pointerGesture.painting && (e.buttons & 1) && (this.tool === 'path'))
      this.paint();
  };
  paint() {
    const p = this.pick()?.pickedPoint;
    if (!p) return;
    const [x, z] = this.placementCell(p),
      k = `${x},${z}`;
    if (k === this.lastPaint) return;
    this.lastPaint = k;
    this.onCell?.(x, z);
  }
  up = (e: PointerEvent) => {
    if (e.button !== 0 || !this.pointerGesture.end(e.pointerId,e.clientX,e.clientY)) return;
    if(this.reclaiming) {const p=this.pick()?.pickedPoint;if(p)this.onReclaim?.(...this.placementCell(p));return;}
    if (this.tool) {
      this.paint();
      return;
    }
    const p = this.scene.pick(
      this.scene.pointerX,
      this.scene.pointerY,
      selectableEntity,
    );
    const meta = p?.pickedMesh?.metadata;
    if (meta?.orderFollower) this.onOrderFollower?.(meta.orderFollower);
    else if (meta?.orderVip) this.onOrderVIP?.(meta.orderVip);
    else if (meta) this.onSelect?.(meta.statueGroup ?? meta.building);
  };
  cancelPointer = () => this.pointerGesture.cancel();
  syncOrder(state: GameState) {
    this.orderModels ??= new OrderModels(this, this.shadow, this.profile);
    this.syncDungeon(state.challenge.dungeon,state.buildings);
    this.orderModels.sync(state, this.layer === 'underground',b=>this.roomVisible(b));
  }
  menu = (e: Event) => e.preventDefault();
  animate() {
    this.collapse?.update();
    const elapsed=Math.min(.1,this.engine.getDeltaTime()/1000);
    for(const root of this.constructionRoots){
      if(root.isDisposed()){this.constructionRoots.delete(root);continue;}
      if(!this.collapse){
        root.metadata.buildElapsed+=elapsed;const progress=Math.min(1,root.metadata.buildElapsed/2.4);
        const ease=progress<1?1-Math.pow(1-progress,3)+Math.sin(progress*Math.PI)*.06:1;
        root.scaling.y=.08+.92*ease;
        for(const dust of root.metadata.buildDust as Mesh[]){dust.position.y+=elapsed*.32;dust.scaling.setAll(.5+progress*1.8);dust.visibility=(1-progress)*.5;if(progress===1)dust.dispose();}
        if(progress===1){delete root.metadata.buildElapsed;delete root.metadata.buildDust;this.constructionRoots.delete(root);root.scaling.y=1;}
      }
    }
    const dt = Math.min(0.06, this.engine.getDeltaTime() / 1000);
    if (!this.paused) {
      for (const root of this.roots.values())
        if (root.getChildren().some(n => n.name.startsWith('mega-'))) animateMegaproject(root, this.time);
      for (const n of this.animatedNodes) {
        if (n.isDisposed()) { this.animatedNodes.delete(n); continue; }
        if (!n.isEnabled()) continue;
        const m = n.metadata;
        if (!m) continue;
        if (m.spin) n.rotation.y += dt * (m.spinSpeed ?? 0.34);
        if (m.spinZ) n.rotation.z += dt * 0.72;
        if (m.horseBob !== undefined)
          n.position.y = (m.baseY ?? 1.12) + Math.sin(this.time * 3.1 + m.horseBob * 1.05) * 0.14;
        if (m.flicker !== undefined) {
          const f = 0.88 + Math.sin(this.time * 11.5 + m.flicker) * 0.14 + Math.cos(this.time * 19.3 + m.flicker * 1.7) * 0.08;
          n.scaling.y = (m.baseScaleY ?? 1.4) * f;
          n.scaling.x = 0.92 + (1 - f) * 0.32;
          n.scaling.z = n.scaling.x;
        }
        if (m.levitate !== undefined) {
          n.position.y = m.levitate + Math.sin(this.time * 2.1) * 0.14;
          n.rotation.y += dt * 0.85;
        }
        if (m.flagWave !== undefined)
          n.rotation.y = Math.sin(this.time * 4.8 + m.flagWave * 1.4 + this.currentStorm * 3) * (0.16 + this.currentStorm * 0.24);
        if (m.pan !== undefined)
          n.rotation.y = Math.sin(this.time * 0.55 + m.pan * 2.1) * 0.52;
      }
    }
    this.natureModels.animate(this.time, this.currentStorm, this.paused);
    this.ambient.animate(this.time, dt, this.camera.target.x, this.camera.target.z, this.paused);
    this.visitors.animate(dt, this.paused);
    this.transport.animate(dt, this.paused, this.time);
    this.orderModels?.animate(dt, this.paused);
    this.ocean.material.setFloat('time', this.time);
    this.sky.material.setFloat('time', this.time);
    this.ocean.material.setVector3('eye', this.camera.position);
    this.ocean.mesh.position.x=this.camera.target.x;this.ocean.mesh.position.z=this.camera.target.z;
    this.underLight.position.x=this.camera.target.x;this.underLight.position.z=this.camera.target.z;
    this.guideArrow.position.y =
      this.guideHeight + Math.sin(this.time * 3) * 0.25;
    if (this.layer === 'underground') {
      if (this.undergroundFloor.material instanceof ShaderMaterial)
        this.undergroundFloor.material.setFloat('time', this.time);
      this.underLight.intensity =
        2.55 +
        Math.sin(this.time * 2.5) * 0.14 +
        Math.cos(this.time * 4.1) * 0.06;
    }
    this.updateProjection();
  }

  dispose() {
    this.animatedNodes.clear();
    this.constructionRoots.clear();
    this.placementPreview?.dispose();
    this.finishCollapse();
    this.orderModels?.dispose();
    this.natureModels.dispose();
    this.ambient.dispose();
    for (const set of this.surfaceTextures.values()) {
      set.diffuse.dispose();
      set.bump.dispose();
    }
    this.surfaceTextures.clear();
    this.terrainMat.dispose();
    this.visitors.dispose();
    this.transport.dispose();
    this.resize?.disconnect();
    this.removeCanvasListeners();
    this.ocean.dispose();
    this.scene.dispose();
    this.engine.dispose();
  }
  private removeCanvasListeners() {
    this.canvas.removeEventListener('pointerdown', this.down);
    this.canvas.removeEventListener('pointermove', this.move);
    this.canvas.removeEventListener('pointerup', this.up);
    this.canvas.removeEventListener('pointercancel', this.cancelPointer);
    this.canvas.removeEventListener('lostpointercapture', this.cancelPointer);
    this.canvas.removeEventListener('contextmenu', this.menu);
  }
}
