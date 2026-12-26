import {
  Color3,
  LoadAssetContainerAsync,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  TransformNode,
  type AssetContainer,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { elevation, type Building } from './content';
import {
  boatPose,
  buildingCenter,
  dockPosition,
  flightPose,
  BOAT_DEPARTURE,
  type BoatTrip,
  type FlightTrip,
  type TransportState,
} from './transport';

type Vehicle = {
  root: TransformNode;
  hullGroup?: TransformNode;
  age: number;
  passengers: TransformNode[];
  rotor?: TransformNode;
  pennant?: Mesh;
  wake?: TransformNode;
  boat?: BoatTrip;
  flight?: FlightTrip;
  site: Building;
};
/** Visible transport follows saved simulation clocks; rendering never admits guests. */
import { type WorldProfile } from './world';
export class TransportModels {
  private actors = new Map<number, Vehicle>();
  private ramps = new Map<number, TransformNode>();
  private materials = new Map<string, StandardMaterial>();
  private yachtContainer: AssetContainer | null = null;
  private yachtProto: Mesh | null = null;
  private disposed = false;
  private surface = true;
  constructor(
    private scene: Scene,
    private shadows: ShadowGenerator,
    public profile: WorldProfile = 'legacy',
  ) {
    if (typeof window !== 'undefined' && typeof fetch === 'function') {
      void this.loadYachtPrototype();
    }
  }
  async loadYachtPrototype(url = '/art/challenge/models/yacht-immaculate.babylon'): Promise<boolean> {
    if (this.disposed || this.scene.isDisposed || this.yachtProto) return false;
    try {
      const container = await LoadAssetContainerAsync(url, this.scene);
      if (this.disposed || this.scene.isDisposed) {
        container.dispose();
        return false;
      }
      container.addAllToScene();
      const proto = container.meshes.find((m): m is Mesh => m instanceof Mesh && m.getTotalVertices() > 0) ?? null;
      if (!proto) {
        container.dispose();
        return false;
      }
      proto.isVisible = false;
      proto.isPickable = false;
      proto.receiveShadows = true;
      proto.setEnabled(true);
      this.yachtContainer = container;
      this.yachtProto = proto;
      // Upgrade any already-active boats seamlessly to the baked Private Motor Yacht 'Immaculate I'
      for (const [id, v] of this.actors) {
        if (!v.boat || !v.hullGroup) continue;
        for (const m of v.hullGroup.getChildMeshes()) this.shadows.removeShadowCaster(m);
        v.hullGroup.dispose();
        const hullGroup = new TransformNode(`yacht-hull-${id}`, this.scene);
        hullGroup.parent = v.root;
        const inst = proto.createInstance(`yacht-immaculate-${id}`);
        inst.parent = hullGroup;
        inst.isVisible = true;
        inst.isPickable = false;
        this.shadows.addShadowCaster(inst);
        v.hullGroup = hullGroup;
        v.pennant = undefined;
      }
      return true;
    } catch {
      return false;
    }
  }
  private mat(hex: string, alpha = 1) {
    const key = `${hex}:${alpha}`;
    let m = this.materials.get(key);
    if (!m) {
      m = new StandardMaterial(`transport-${key}`, this.scene);
      m.diffuseColor = Color3.FromHexString(hex).toLinearSpace();
      m.specularColor = new Color3(0.12, 0.12, 0.12);
      m.alpha = alpha;
      this.materials.set(key, m);
    }
    return m;
  }
  private part(
    mesh: Mesh,
    parent: TransformNode,
    x: number,
    y: number,
    z: number,
    color: string,
  ) {
    mesh.parent = parent;
    mesh.position.set(x, y, z);
    mesh.material = this.mat(color);
    mesh.isPickable = false;
    this.shadows.addShadowCaster(mesh);
    return mesh;
  }
  private box(
    p: TransformNode,
    n: string,
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    color: string,
  ) {
    return this.part(
      MeshBuilder.CreateBox(
        n,
        { width: w, height: h, depth: d },
        this.scene,
      ),
      p,
      x,
      y,
      z,
      color,
    );
  }
  private ball(
    p: TransformNode,
    n: string,
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    color: string,
  ) {
    return this.part(
      MeshBuilder.CreateSphere(
        n,
        { diameterX: w, diameterY: h, diameterZ: d, segments: 8 },
        this.scene,
      ),
      p,
      x,
      y,
      z,
      color,
    );
  }
  private boat(id: number, site: Building): Vehicle {
    const root = new TransformNode(`passenger-launch-${id}`, this.scene);
    const hullGroup = new TransformNode(`yacht-hull-${id}`, this.scene);
    hullGroup.parent = root;
    let pennant: Mesh | undefined;
    if (this.yachtProto && !this.yachtProto.isDisposed()) {
      const inst = this.yachtProto.createInstance(`yacht-immaculate-${id}`);
      inst.parent = hullGroup;
      inst.isVisible = true;
      inst.isPickable = false;
      this.shadows.addShadowCaster(inst);
    } else {
      this.ball(hullGroup, 'navy-hull', 2, 0.85, 5.3, 0, 0.25, 0, '#18344c');
      this.ball(hullGroup, 'cream-hull', 1.92, 0.64, 5.2, 0, 0.49, 0, '#d6ceb8');
      this.box(hullGroup, 'teak-deck', 1.6, 0.12, 4.1, 0, 0.65, -0.1, '#7c5334');
      this.box(hullGroup, 'launch-cabin', 1.3, 0.75, 1.5, 0, 1.06, 0.65, '#dcd4c0');
      this.box(hullGroup, 'windscreen', 1.13, 0.42, 0.04, 0, 1.2, 1.42, '#2d5868');
      this.box(hullGroup, 'mast', 0.045, 0.7, 0.045, 0, 1.9, 0.2, '#c8c4b0');
      pennant = this.box(hullGroup, 'pennant', 0.36, 0.24, 0.025, 0.15, 2.05, 0.2, '#b88a38');
    }
    const passengers: TransformNode[] = [];
    for (let i = 0; i < 8; i++) {
      const person = new TransformNode(`launch-passenger-${i}`, this.scene);
      person.parent = root;
      person.position.set(
        i % 2 ? 0.36 : -0.36,
        0.80,
        -1.78 + Math.floor(i / 2) * 0.40,
      );
      this.ball(
        person,
        'seated-body',
        0.28,
        0.38,
        0.24,
        0,
        0.22,
        0,
        ['#8e483c', '#235e5c', '#cfc6b0', '#703042'][i % 4],
      );
      this.ball(
        person,
        'adult-head',
        0.21,
        0.24,
        0.22,
        0,
        0.48,
        0,
        '#fae0cb',
      );
      this.ball(
        person,
        'hair',
        0.23,
        0.13,
        0.23,
        0,
        0.57,
        -0.015,
        '#4c3326',
      );
      passengers.push(person);
    }
    // Dual angled V-shaped foam wake behind the stern
    const wake = new TransformNode('launch-wake-v', this.scene);
    wake.parent = root;
    wake.position.set(0, -0.08, -2.55);
    const wakeMat = this.mat('#dff9f3', 0.28);
    wakeMat.disableLighting = true;
    wakeMat.emissiveColor = Color3.FromHexString('#cdeee8');
    for (const side of [-1, 1]) {
      const arm = MeshBuilder.CreateGround('wake-arm', { width: 0.72, height: 5.4 }, this.scene);
      arm.parent = wake;
      arm.position.set(side * 1.05, 0, -2.35);
      arm.rotation.y = side * -0.26;
      arm.material = wakeMat;
      arm.isPickable = false;
    }
    const coreWake = MeshBuilder.CreateGround('wake-core', { width: 1.35, height: 4.4 }, this.scene);
    coreWake.parent = wake;
    coreWake.position.set(0, -0.01, -2.0);
    coreWake.material = this.mat('#bfeae2', 0.16);
    coreWake.isPickable = false;
    return { root, hullGroup, age: 0, passengers, pennant, wake, site };
  }
  private plane(id: number, site: Building): Vehicle {
    const root = new TransformNode(`vip-aircraft-${id}`, this.scene);
    this.ball(root, 'fuselage', 0.64, 0.68, 3.4, 0, 0.63, 0, '#f2ebdc');
    this.box(
      root,
      'blue-fuselage-stripe',
      0.65,
      0.08,
      2.5,
      0,
      0.57,
      -0.2,
      '#376a8c',
    );
    this.box(root, 'main-wings', 3.75, 0.08, 0.7, 0, 0.55, 0.1, '#e7e5d8');
    this.box(
      root,
      'tail-wings',
      1.45,
      0.07,
      0.43,
      0,
      0.72,
      -1.28,
      '#467d9e',
    );
    this.box(
      root,
      'vertical-tail',
      0.08,
      0.68,
      0.6,
      0,
      1,
      -1.22,
      '#37658b',
    ).rotation.x = -0.22;
    this.ball(
      root,
      'cockpit-glass',
      0.57,
      0.37,
      0.75,
      0,
      0.83,
      0.89,
      '#385c70',
    );
    for (const side of [-1, 1]) {
      for (let i = 0; i < 4; i++)
        this.ball(
          root,
          'passenger-window',
          0.045,
          0.16,
          0.13,
          side * 0.315,
          0.74,
          -0.92 + i * 0.38,
          '#294b66',
        );
      this.box(
        root,
        'main-gear',
        0.035,
        0.33,
        0.035,
        side * 0.56,
        0.26,
        0,
        '#505457',
      );
      this.ball(
        root,
        'wheel',
        0.13,
        0.24,
        0.24,
        side * 0.56,
        0.12,
        0,
        '#273438',
      );
      this.box(
        root,
        'wingtip',
        0.17,
        0.09,
        0.65,
        side * 1.8,
        0.6,
        0.1,
        '#3e759a',
      );
    }
    this.ball(
      root,
      'nose-wheel',
      0.11,
      0.22,
      0.22,
      0,
      0.11,
      1.04,
      '#273438',
    );
    const rotor = new TransformNode('propeller', this.scene);
    rotor.parent = root;
    rotor.position.set(0, 0.63, 1.7);
    for (const angle of [0, Math.PI / 2])
      this.box(
        rotor,
        'propeller-blade',
        0.09,
        1.24,
        0.055,
        0,
        0,
        0,
        '#2f414c',
      ).rotation.z = angle;
    const blurDisc = MeshBuilder.CreateDisc('prop-blur', { radius: 0.62, tessellation: 18 }, this.scene);
    blurDisc.parent = rotor;
    blurDisc.material = this.mat('#dbe7ee', 0.22);
    blurDisc.isPickable = false;
    this.ball(rotor, 'spinner', 0.22, 0.22, 0.35, 0, 0, 0.07, '#c6c6b5');
    // Port (red) and starboard (green) navigation beacons
    for (const side of [-1, 1]) {
      const nav = MeshBuilder.CreateSphere('nav-light', { diameter: 0.11, segments: 5 }, this.scene);
      nav.parent = root;
      nav.position.set(side * 1.9, 0.62, 0.14);
      const navMat = this.mat(side < 0 ? '#ff4a40' : '#3ee67c');
      navMat.emissiveColor = Color3.FromHexString(side < 0 ? '#ff3a30' : '#34db72');
      nav.material = navMat;
      nav.isPickable = false;
    }
    return { root, age: 0, passengers: [], rotor, site };
  }
  private ramp(site: Building) {
    const center = buildingCenter(site, this.profile),
      dock = dockPosition(site, this.profile);
    const dx = dock.x - center.x,
      dz = dock.z - center.z,
      totalLength = Math.hypot(dx, dz);
    const edgeOffset = Math.min(1.85, Math.max(0, totalLength - 0.8)),
      ux = totalLength > 1e-4 ? dx / totalLength : 0,
      uz = totalLength > 1e-4 ? dz / totalLength : 1;
    const startX = center.x + ux * edgeOffset,
      startZ = center.z + uz * edgeOffset,
      length = Math.max(0.8, totalLength - edgeOffset);
    const y = Math.max(
      0.72,
      elevation(center.x, center.z, this.profile) + 0.12,
    );
    const root = new TransformNode(`pier-gangway-${site.id}`, this.scene);
    root.position.set((startX + dock.x) / 2, y, (startZ + dock.z) / 2);
    root.rotation.y = Math.atan2(dx, dz);
    // Moody dark-teak, weathered granite & forged-iron gangway matching Hero Pier v4.1
    this.box(
      root,
      'boarding-walkway',
      1.18,
      0.12,
      length,
      0,
      -0.05,
      0,
      '#463324',
    );
    for (let z = -length / 2; z <= length / 2; z += 0.36)
      this.box(
        root,
        'gangway-plank',
        1.14,
        0.024,
        0.28,
        0,
        0.018,
        z,
        '#5a4330',
      );
    for (const side of [-1, 1]) {
      this.box(
        root,
        'gangway-kerb',
        0.09,
        0.08,
        length,
        side * 0.56,
        0.05,
        0,
        '#696356',
      );
      this.box(
        root,
        'gangway-rope',
        0.036,
        0.036,
        length,
        side * 0.56,
        0.66,
        0,
        '#6b5a42',
      );
      for (const z of [-length / 2, 0, length / 2]) {
        this.box(
          root,
          'gangway-pile',
          0.11,
          y + 0.78,
          0.11,
          side * 0.56,
          0.34 - y / 2,
          z,
          '#2f251d',
        );
        this.box(
          root,
          'gangway-cap',
          0.13,
          0.05,
          0.13,
          side * 0.56,
          0.74,
          z,
          '#8e6f35',
        );
      }
      // Subtle warm harbor bollard lantern at the seaward boarding tip
      const lamp = this.ball(
        root,
        'gangway-lantern',
        0.10,
        0.13,
        0.10,
        side * 0.56,
        0.84,
        length / 2,
        '#f4c266',
      );
      const lmat = this.mat('#f4c266');
      lmat.emissiveColor = Color3.FromHexString('#e8a842');
      lamp.material = lmat;
    }
    return root;
  }
  sync(state: TransportState, buildings: Building[], surface: boolean) {
    this.surface = surface;
    const piers = buildings.filter((b) => b.kind === 'pier');
    for (const [id, ramp] of this.ramps)
      if (!piers.some((p) => p.id === id)) {
        this.remove(ramp);
        this.ramps.delete(id);
      }
    for (const p of piers) {
      const previous = this.ramps.get(p.id);
      if (previous && previous.metadata !== `${p.x},${p.z}`) {
        this.remove(previous);
        this.ramps.delete(p.id);
      }
      if (!this.ramps.has(p.id)) {
        const ramp = this.ramp(p);
        ramp.metadata = `${p.x},${p.z}`;
        this.ramps.set(p.id, ramp);
      }
      this.ramps.get(p.id)!.setEnabled(surface);
    }
    const ids = new Set(
      [...state.boats, ...state.flights].map((v) => v.id),
    );
    for (const [id, a] of this.actors)
      if (!ids.has(id)) {
        this.remove(a.root);
        this.actors.delete(id);
      }
    for (const trip of [...state.boats, ...state.flights]) {
      const isBoat = 'pierId' in trip;
      const site = buildings.find(
        (b) => b.id === (isBoat ? trip.pierId : trip.airportId),
      );
      if (!site) continue;
      let a = this.actors.get(trip.id);
      if (
        a &&
        (!!a.boat !== isBoat ||
          a.site.id !== site.id ||
          a.site.x !== site.x ||
          a.site.z !== site.z ||
          a.site.rotation !== site.rotation)
      ) {
        this.remove(a.root);
        this.actors.delete(trip.id);
        a = undefined;
      }
      if (!a) {
        a = isBoat ? this.boat(trip.id, site) : this.plane(trip.id, site);
        a.age = trip.elapsed;
        this.actors.set(trip.id, a);
      }
      if (isBoat) a.boat = { ...trip };
      else a.flight = { ...trip };
      a.root.setEnabled(surface);
      a.passengers.forEach((p, i) =>
        p.setEnabled(
          isBoat && !trip.cancelled && i < trip.passengers - trip.unloaded,
        ),
      );
    }
  }
  setSurface(surface: boolean) {
    this.surface = surface;
    for (const a of this.actors.values()) a.root.setEnabled(surface);
    for (const ramp of this.ramps.values()) ramp.setEnabled(surface);
  }
  animate(dt: number, paused: boolean, time = 0) {
    if (!this.surface) return;
    for (const a of this.actors.values()) {
      const target = (a.boat ?? a.flight)!.elapsed;
      a.age = paused
        ? target
        : a.age + (target - a.age) * Math.min(1, dt * 16);
      const pose = a.boat
        ? boatPose(a.site, a.age, this.profile)
        : flightPose(a.site, a.age, a.flight!.diverted, this.profile);
      const isBoat = !!a.boat;
      const heave = isBoat ? Math.sin(time * 2.3 + a.site.id) * 0.085 : 0;
      a.root.position.set(pose.x, pose.y + heave, pose.z);
      a.root.rotation.y = pose.heading;
      a.root.rotation.x = pose.pitch + (isBoat ? Math.cos(time * 1.9 + a.site.id) * 0.035 : 0);
      a.root.rotation.z = isBoat
        ? Math.sin(time * 2.1 + a.site.id * 1.7) * 0.055
        : Math.sin(pose.heading) * (pose.y > 1.2 ? 0.14 : 0);
      if (a.pennant && !paused) a.pennant.rotation.y = Math.sin(time * 8.5 + a.site.id) * 0.28;
      if (a.rotor && !paused) a.rotor.rotation.z += dt * 38;
      if (a.wake) {
        const moving = a.age < 12 || a.age > BOAT_DEPARTURE;
        a.wake.setEnabled(moving);
        if (moving) {
          const pulse = 0.92 + Math.sin(time * 5.2 + a.site.id) * 0.1;
          a.wake.scaling.set(pulse, 1, 0.95 + Math.cos(time * 4.1) * 0.08);
        }
      }
    }
  }
  private remove(root: TransformNode) {
    for (const m of root.getChildMeshes())
      this.shadows.removeShadowCaster(m);
    root.dispose();
  }
  dispose() {
    this.disposed = true;
    for (const a of this.actors.values()) this.remove(a.root);
    for (const r of this.ramps.values()) this.remove(r);
    this.actors.clear();
    this.ramps.clear();
    if (this.yachtContainer) {
      this.yachtContainer.dispose();
      this.yachtContainer = null;
      this.yachtProto = null;
    }
    for (const m of this.materials.values()) m.dispose();
    this.materials.clear();
  }
}
