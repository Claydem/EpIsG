import {
  Color3,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  TransformNode,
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
  private surface = true;
  constructor(
    private scene: Scene,
    private shadows: ShadowGenerator,
    public profile: WorldProfile = 'legacy',
  ) {}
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
    this.ball(root, 'navy-hull', 2, 0.85, 5.3, 0, 0.25, 0, '#224861');
    this.ball(root, 'cream-hull', 1.92, 0.64, 5.2, 0, 0.49, 0, '#eee6d4');
    this.box(root, 'teak-deck', 1.6, 0.12, 4.1, 0, 0.65, -0.1, '#b98656');
    this.box(
      root,
      'launch-cabin',
      1.3,
      0.75,
      1.5,
      0,
      1.06,
      0.65,
      '#ece6d4',
    );
    this.box(root, 'windscreen', 1.13, 0.42, 0.04, 0, 1.2, 1.42, '#4d899a');
    for (const side of [-1, 1]) {
      this.box(
        root,
        'cabin-window',
        0.04,
        0.4,
        1.05,
        side * 0.66,
        1.22,
        0.65,
        '#467b92',
      );
      this.box(
        root,
        'launch-rail',
        0.045,
        0.045,
        3.4,
        side * 0.78,
        1.04,
        -0.3,
        '#e1d7bc',
      );
      for (const z of [-1.8, -0.6, 0.7])
        this.box(
          root,
          'rail-post',
          0.045,
          0.4,
          0.045,
          side * 0.78,
          0.84,
          z,
          '#e1d7bc',
        );
      const ring = MeshBuilder.CreateTorus(
        'life-ring',
        { diameter: 0.42, thickness: 0.12, tessellation: 12 },
        this.scene,
      );
      this.part(ring, root, side * 0.97, 0.7, -0.3, '#da7253');
      ring.rotation.z = Math.PI / 2;
    }
    this.box(
      root,
      'blue-canopy',
      1.56,
      0.12,
      1.8,
      0,
      1.52,
      0.65,
      '#397895',
    );
    this.box(root, 'mast', 0.045, 0.7, 0.045, 0, 1.9, 0.2, '#d6d7bd');
    const pennant = this.box(
      root,
      'pennant',
      0.36,
      0.24,
      0.025,
      0.15,
      2.05,
      0.2,
      '#e5b44f',
    );
    const passengers: TransformNode[] = [];
    for (let i = 0; i < 8; i++) {
      const person = new TransformNode(`launch-passenger-${i}`, this.scene);
      person.parent = root;
      person.position.set(
        i % 2 ? 0.39 : -0.39,
        0.73,
        -1.85 + Math.floor(i / 2) * 0.47,
      );
      this.ball(
        person,
        'seated-body',
        0.3,
        0.4,
        0.25,
        0,
        0.22,
        0,
        ['#eb886d', '#228e89', '#e4dcca', '#b9445d'][i % 4],
      );
      this.ball(
        person,
        'adult-head',
        0.22,
        0.25,
        0.23,
        0,
        0.49,
        0,
        '#d2a07b',
      );
      this.ball(
        person,
        'hair',
        0.24,
        0.13,
        0.24,
        0,
        0.58,
        -0.015,
        '#674635',
      );
      passengers.push(person);
    }
    // Dual angled V-shaped foam wake behind the stern
    const wake = new TransformNode('launch-wake-v', this.scene);
    wake.parent = root;
    wake.position.set(0, -0.08, -2.5);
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
    return { root, age: 0, passengers, pennant, wake, site };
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
    const y = Math.max(
      0.8,
      elevation(center.x, center.z, this.profile) + 0.23,
    );
    const root = new TransformNode(`pier-gangway-${site.id}`, this.scene);
    root.position.set((center.x + dock.x) / 2, y, (center.z + dock.z) / 2);
    root.rotation.y = Math.atan2(dock.x - center.x, dock.z - center.z);
    const length = Math.hypot(dock.x - center.x, dock.z - center.z);
    this.box(
      root,
      'boarding-walkway',
      1.15,
      0.1,
      length,
      0,
      -0.05,
      0,
      '#a97f52',
    );
    for (let z = -length / 2; z <= length / 2; z += 0.5)
      this.box(
        root,
        'gangway-plank',
        1.17,
        0.025,
        0.035,
        0,
        0.01,
        z,
        '#d0aa76',
      );
    for (const side of [-1, 1]) {
      this.box(
        root,
        'gangway-rope',
        0.04,
        0.04,
        length,
        side * 0.55,
        0.68,
        0,
        '#e0c58c',
      );
      for (const z of [-length / 2, 0, length / 2])
        this.box(
          root,
          'gangway-pile',
          0.09,
          y + 0.8,
          0.09,
          side * 0.55,
          0.35 - y / 2,
          z,
          '#876043',
        );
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
    for (const a of this.actors.values()) this.remove(a.root);
    for (const r of this.ramps.values()) this.remove(r);
    this.actors.clear();
    this.ramps.clear();
    for (const m of this.materials.values()) m.dispose();
    this.materials.clear();
  }
}
