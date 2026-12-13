import {
  Color3,
  Mesh,
  MeshBuilder,
  StandardMaterial,
  TransformNode,
  Vector3,
  VertexBuffer,
  type InstancedMesh,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { elevation, world } from './content';

type VisitorView = {
  id: number;
  x: number;
  z: number;
  color: number;
  status: string;
  isDwarf?: boolean;
  arrivalY?: number;
};
type Joint =
  | 'body'
  | 'head'
  | 'leftArm'
  | 'rightArm'
  | 'leftLeg'
  | 'rightLeg';
type Part = { mesh: Mesh; joint: Joint; pivot: Vector3 };
type Actor = {
  root: TransformNode;
  shadow: InstancedMesh;
  joints: Map<Joint, InstancedMesh>;
  x: number;
  z: number;
  angle: number;
  heading: number;
  style: number;
  walking: boolean;
  visible: boolean;
  phase: number;
  stride: number;
  floorY?: number;
};

/** Seven active articulated models; one legacy style index stays reserved. */
import { type WorldProfile } from './world';
export class VisitorModels {
  world(n: number) {
    return world(n, this.profile);
  }
  elevation(x: number, z: number) {
    return elevation(x, z, this.profile);
  }
  readonly actors = new Map<number, Actor>();
  private templates: Part[][] = [];
  private material: StandardMaterial;
  private shadowMaterial: StandardMaterial;
  private shadowTemplate: Mesh;
  private surface = true;
  constructor(
    private scene: Scene,
    private shadows?: ShadowGenerator,
    public profile: WorldProfile = 'legacy',
  ) {
    this.material = new StandardMaterial('tourist-vertex-colors', scene);
    this.material.diffuseColor = Color3.White();
    this.material.specularColor = new Color3(0.08, 0.08, 0.08);
    this.material.emissiveColor = new Color3(0.04, 0.04, 0.04);
    // Retire the rejected fourth tourist model; preserve save colour indices.
    // Geometry is built only when the first visitor of a style actually arrives.
    this.templates = Array.from({ length: 8 }, () => []);
    this.shadowMaterial = new StandardMaterial(
      'tourist-contact-shadow',
      scene,
    );
    this.shadowMaterial.disableLighting = true;
    this.shadowMaterial.emissiveColor = Color3.Black();
    this.shadowMaterial.alpha = 0.18;
    this.shadowTemplate = MeshBuilder.CreateDisc(
      'tourist-shadow-source',
      { radius: 0.34, tessellation: 12 },
      scene,
    );
    this.shadowTemplate.rotation.x = Math.PI / 2;
    this.shadowTemplate.material = this.shadowMaterial;
    this.shadowTemplate.isVisible = false;
    this.shadowTemplate.isPickable = false;
  }
  private makeTemplate(style: number): Part[] {
    const short = style >= 4,
      female = [1, 5].includes(style);
    const skin = [
      '#ce9870',
      '#d4a27f',
      '#d9ac8a',
      '#895331',
      '#d8a781',
      '#d8a481',
      '#c48c65',
      '#d4a17d',
    ][style];
    const shirt = [
      '#ee7961',
      '#228f8e',
      '#f7f5e9',
      '#f3c547',
      '#e8dfcc',
      '#ba3046',
      '#20a88a',
      '#c9a979',
    ][style];
    const trousers = [
      '#e7d7ae',
      '#228f8e',
      '#8ebbad',
      '#f3c547',
      '#ded9ca',
      '#ba3046',
      '#0a9081',
      '#343848',
    ][style];
    const hair = style === 7 ? '#49302a' : '#61402b';
    const leg = short ? 0.48 : 0.76,
      torso = short ? 0.58 : 0.61;
    const hip = leg + 0.1,
      shoulder = hip + torso - 0.08,
      headSize = short ? 0.48 : 0.42;
    const width = short ? 0.64 : female ? 0.42 : 0.51,
      arm = short ? 0.45 : 0.59;
    const parts: Part[] = [];
    let meshes: Mesh[] = [];
    const paint = (m: Mesh, color: string) => {
      const c = Color3.FromHexString(color).toLinearSpace(),
        colors = new Float32Array(m.getTotalVertices() * 4);
      for (let i = 0; i < colors.length; i += 4) {
        colors[i] = c.r;
        colors[i + 1] = c.g;
        colors[i + 2] = c.b;
        colors[i + 3] = 1;
      }
      m.setVerticesData(VertexBuffer.ColorKind, colors);
      m.material = this.material;
      m.isPickable = false;
      meshes.push(m);
      return m;
    };
    const box = (
      w: number,
      h: number,
      d: number,
      x: number,
      y: number,
      z: number,
      color: string,
    ) => {
      const m = paint(
        MeshBuilder.CreateBox(
          'tourist-part',
          { width: w, height: h, depth: d },
          this.scene,
        ),
        color,
      );
      m.position.set(x, y, z);
      return m;
    };
    const ball = (
      w: number,
      h: number,
      d: number,
      x: number,
      y: number,
      z: number,
      color: string,
    ) => {
      const m = paint(
        MeshBuilder.CreateSphere(
          'tourist-part',
          { diameter: 1, segments: 7 },
          this.scene,
        ),
        color,
      );
      m.scaling.set(w, h, d);
      m.position.set(x, y, z);
      return m;
    };
    const cyl = (
      diameter: number,
      height: number,
      x: number,
      y: number,
      z: number,
      color: string,
      top = diameter,
    ) => {
      const m = paint(
        MeshBuilder.CreateCylinder(
          'tourist-part',
          { diameter, diameterTop: top, height, tessellation: 10 },
          this.scene,
        ),
        color,
      );
      m.position.set(x, y, z);
      return m;
    };
    const finish = (joint: Joint, pivot: Vector3) => {
      const mesh = Mesh.MergeMeshes(meshes, true, true);
      if (!mesh) throw new Error('Could not construct tourist geometry');
      mesh.name = `tourist-template-${style}-${joint}`;
      mesh.material = this.material;
      mesh.isVisible = false;
      mesh.isPickable = false;
      parts.push({ mesh, joint, pivot });
      meshes = [];
    };
    ball(width, torso, 0.34, 0, hip + torso / 2, 0, shirt);
    cyl(0.15, 0.18, 0, shoulder + 0.15, 0, skin);
    if (female) {
      cyl(
        short ? 0.69 : 0.6,
        leg * 0.56,
        0,
        hip - leg * 0.12,
        0,
        shirt,
        width * 0.76,
      ).scaling.z = 0.82;
      box(
        width * 0.82,
        0.065,
        0.36,
        0,
        hip + 0.08,
        0,
        style === 5 ? '#721e34' : '#216f6e',
      );
      if (style === 5) {
        box(
          0.21,
          0.24,
          0.15,
          width / 2 + 0.15,
          hip + 0.03,
          0.05,
          '#c0985e',
        );
        cyl(0.035, 0.35, width / 2 + 0.15, hip + 0.26, 0.06, '#8b663c');
      }
    } else {
      box(width * 0.82, 0.065, 0.34, 0, hip + 0.06, 0, '#4c3c31');
      box(0.055, 0.055, 0.02, 0, hip + 0.06, 0.18, '#d8b875');
      for (let b = 0; b < 3; b++)
        ball(
          0.034,
          0.034,
          0.024,
          0,
          shoulder - 0.07 - b * 0.12,
          0.17,
          '#53463b',
        );
      box(
        0.12,
        0.07,
        0.03,
        -0.075,
        shoulder + 0.01,
        0.15,
        '#f7eddb',
      ).rotation.z = 0.25;
      box(
        0.12,
        0.07,
        0.03,
        0.075,
        shoulder + 0.01,
        0.15,
        '#f7eddb',
      ).rotation.z = -0.25;
      if (style === 4 || style === 7) {
        box(
          0.16,
          torso * 0.8,
          0.045,
          0,
          hip + torso * 0.5,
          0.18,
          '#f5eddf',
        );
        box(0.07, 0.07, 0.035, -0.04, shoulder - 0.03, 0.22, '#29252c');
        box(0.07, 0.07, 0.035, 0.04, shoulder - 0.03, 0.22, '#29252c');
        for (const side of [-1, 1])
          box(
            0.11,
            0.28,
            0.055,
            side * 0.12,
            shoulder - 0.16,
            0.21,
            style === 4 ? '#32303a' : '#c9a979',
          ).rotation.z = side * 0.35;
        box(0.1, 0.045, 0.055, 0.21, shoulder - 0.14, 0.2, '#dcc6a0');
      }
      if (style === 6)
        for (let p = 0; p < 6; p++)
          ball(
            0.09,
            0.09,
            0.025,
            (p % 2 ? 1 : -1) * 0.16,
            hip + 0.18 + Math.floor(p / 2) * 0.14,
            0.17,
            p % 3 ? '#f4c651' : '#ee785d',
          );
    }
    if (short)
      for (let n = 0; n < 7; n++) {
        const a = (n / 6) * Math.PI;
        ball(
          0.034,
          0.034,
          0.04,
          Math.cos(a) * 0.15,
          shoulder - 0.03 - Math.sin(a) * 0.13,
          0.19,
          '#e2bd67',
        );
      }
    finish('body', Vector3.Zero());
    ball(headSize * 0.87, headSize * 1.1, headSize * 0.83, 0, 0, 0, skin);
    for (const side of [-1, 1])
      ball(0.09, 0.12, 0.09, side * headSize * 0.43, -0.01, 0, skin);
    ball(
      headSize * 0.93,
      headSize * 0.48,
      headSize * 0.91,
      0,
      headSize * 0.35,
      -0.02,
      hair,
    );
    ball(0.075, 0.09, 0.095, 0, -0.015, headSize * 0.43, skin);
    box(
      0.08,
      0.017,
      0.025,
      0,
      -headSize * 0.24,
      headSize * 0.37,
      '#814c3d',
    );
    const shades = [0, 2, 4, 5, 6].includes(style);
    for (const side of [-1, 1]) {
      box(
        shades ? 0.14 : 0.033,
        shades ? 0.087 : 0.034,
        0.026,
        side * headSize * 0.23,
        headSize * 0.08,
        headSize * 0.39,
        '#1c2932',
      );
      if (shades)
        box(
          0.022,
          0.025,
          0.16,
          side * headSize * 0.44,
          headSize * 0.08,
          headSize * 0.2,
          '#272b32',
        );
    }
    if (shades)
      box(
        0.09,
        0.025,
        0.025,
        0,
        headSize * 0.1,
        headSize * 0.43,
        '#b7925c',
      );
    if (female) {
      ball(
        headSize * 0.82,
        headSize * 1.05,
        headSize * 0.44,
        0,
        -0.06,
        -headSize * 0.27,
        hair,
      );
      for (const side of [-1, 1])
        ball(
          0.04,
          0.055,
          0.04,
          side * headSize * 0.43,
          -0.09,
          0.02,
          '#e8bf62',
        );
    }
    if (style === 1 || style === 5) {
      cyl(
        style === 5 ? 0.83 : 0.75,
        0.035,
        0,
        headSize * 0.5,
        0,
        '#e9d7ac',
      );
      cyl(0.4, 0.18, 0, headSize * 0.65, 0, '#f3e4bc', 0.32);
      cyl(
        0.405,
        0.045,
        0,
        headSize * 0.53,
        0,
        style === 5 ? '#674366' : '#368f91',
      );
    }
    if (style === 7) {
      ball(0.36, 0.24, 0.18, 0, -0.17, 0.12, hair);
      for (const side of [-1, 1])
        ball(
          0.17,
          0.045,
          0.05,
          side * 0.075,
          -0.05,
          0.23,
          hair,
        ).rotation.z = side * 0.3;
      const lens = cyl(0.17, 0.035, 0.11, 0.035, 0.21, '#d7b55f');
      lens.rotation.x = Math.PI / 2;
      const glass = cyl(0.135, 0.037, 0.11, 0.035, 0.216, '#72a5b7');
      glass.rotation.x = Math.PI / 2;
      for (let i = 0; i < 5; i++)
        ball(0.023, 0.023, 0.023, 0.2, -0.04 - i * 0.055, 0.17, '#d7b55f');
    }
    finish('head', new Vector3(0, shoulder + 0.38, 0));
    for (const side of [-1, 1]) {
      ball(0.16, arm * 0.85, 0.16, 0, -arm * 0.4, 0, skin);
      if (!female)
        ball(
          0.22,
          short && style === 4 ? arm : arm * 0.4,
          0.23,
          0,
          -arm * (short && style === 4 ? 0.45 : 0.14),
          0,
          shirt,
        );
      ball(0.13, 0.17, 0.13, 0, -arm + 0.015, 0, skin);
      if (short) cyl(0.155, 0.045, 0, -arm + 0.14, 0, '#dbb45c');
      if (style === 4 && side === -1) {
        const cigar = cyl(0.06, 0.32, 0, -arm + 0.025, 0.16, '#8e562d');
        cigar.rotation.x = Math.PI / 2;
        ball(0.065, 0.065, 0.035, 0, -arm + 0.025, 0.31, '#b8afa4');
        ball(0.055, 0.055, 0.03, 0, -arm + 0.025, 0.335, '#ff6d2b');
      }
      if (style === 6 && side === -1) {
        cyl(0.18, 0.27, 0, -arm + 0.12, 0.16, '#ff8e5e', 0.24);
        cyl(0.21, 0.06, 0, -arm + 0.24, 0.16, '#ffe074', 0.23);
        cyl(0.025, 0.24, 0.04, -arm + 0.36, 0.16, '#f2eed0');
        cyl(0.28, 0.08, -0.06, -arm + 0.38, 0.16, '#d85fa8', 0);
      }
      if (style === 7 && side === 1) {
        cyl(0.038, 0.64, 0, -arm - 0.27, 0.05, '#2b2421');
        ball(0.095, 0.095, 0.095, 0, -arm + 0.05, 0.05, '#e8c465');
      }
      finish(
        side < 0 ? 'leftArm' : 'rightArm',
        new Vector3(side * (width / 2 + 0.06), shoulder, 0),
      );
      const shorts = style === 0 || style === 6;
      ball(
        0.18,
        leg * 0.92,
        0.21,
        0,
        -leg * 0.46,
        0,
        female || shorts ? skin : trousers,
      );
      if (shorts) cyl(0.23, leg * 0.43, 0, -leg * 0.2, 0, trousers);
      ball(
        0.2,
        0.14,
        0.35,
        0,
        -leg + 0.045,
        0.07,
        female ? '#c9a16b' : '#63452f',
      );
      if (shorts) box(0.19, 0.035, 0.075, 0, -leg + 0.115, 0.09, '#916542');
      finish(
        side < 0 ? 'leftLeg' : 'rightLeg',
        new Vector3(side * (short ? 0.16 : 0.13), hip, 0),
      );
    }
    return parts;
  }
  private remove(a: Actor) {
    for (const m of a.joints.values()) this.shadows?.removeShadowCaster(m);
    a.root.dispose();
    a.shadow.dispose();
  }
  sync(guests: VisitorView[], surface: boolean) {
    this.surface = surface;
    const ids = new Set(guests.map((g) => g.id));
    for (const [id, a] of this.actors)
      if (!ids.has(id)) {
        this.remove(a);
        this.actors.delete(id);
      }
    for (const g of guests) {
      const index = Math.abs(Math.floor(g.color)) % 4;
      const style = g.isDwarf ? index + 4 : index === 3 ? 0 : index;
      let a = this.actors.get(g.id);
      if (a && a.style !== style) {
        this.remove(a);
        this.actors.delete(g.id);
        a = undefined;
      }
      if (!a) {
        if (!surface) continue;
        if (!this.templates[style].length) this.templates[style] = this.makeTemplate(style);
        const root = new TransformNode(`visitor-3d-${g.id}`, this.scene),
          joints = new Map<Joint, InstancedMesh>();
        for (const part of this.templates[style]) {
          const mesh = part.mesh.createInstance(
            `visitor-${g.id}-${part.joint}`,
          );
          mesh.isVisible = true;
          mesh.isPickable = false;
          mesh.parent = root;
          mesh.position.copyFrom(part.pivot);
          joints.set(part.joint, mesh);
          this.shadows?.addShadowCaster(mesh);
        }
        const shadow = this.shadowTemplate.createInstance(
          `visitor-${g.id}-shadow`,
        );
        shadow.isVisible = true;
        shadow.isPickable = false;
        a = {
          root,
          shadow,
          joints,
          x: this.world(g.x),
          z: this.world(g.z),
          angle: 0,
          heading: 0,
          style,
          walking: false,
          visible: true,
          phase: g.id * 0.83,
          stride: 0,
        };
        root.position.set(a.x, this.elevation(a.x, a.z) + 0.06, a.z);
        this.actors.set(g.id, a);
      }
      a.x = this.world(g.x) + ((g.id % 3) - 1) * 0.23;
      a.z = this.world(g.z) + ((g.id % 5) - 2) * 0.11;
      a.walking =
        g.status === 'walking' ||
        g.status === 'leaving' ||
        g.status === 'arriving';
      a.floorY = g.status === 'arriving' ? g.arrivalY : undefined;
      a.visible = g.status !== 'service';
      a.root.setEnabled(surface && a.visible);
      a.shadow.setEnabled(surface && a.visible);
    }
  }
  setSurface(surface: boolean) {
    this.surface = surface;
    for (const a of this.actors.values()) {
      a.root.setEnabled(surface && a.visible);
      a.shadow.setEnabled(surface && a.visible);
    }
  }
  animate(dt: number, paused: boolean) {
    if (!this.surface) return;
    const blend = 1 - Math.exp(-dt * 12);
    for (const a of this.actors.values()) {
      const dx = a.x - a.root.position.x,
        dz = a.z - a.root.position.z;
      if (!paused) {
        a.root.position.x += dx * blend;
        a.root.position.z += dz * blend;
        const moving = a.walking && Math.hypot(dx, dz) > 0.008;
        if (moving) a.heading = Math.atan2(dx, dz);
        const turnDelta = Math.atan2(
          Math.sin(a.heading - a.angle),
          Math.cos(a.heading - a.angle),
        );
        a.angle += turnDelta * Math.min(1, dt * 10);
        a.root.rotation.y = a.angle;
        a.stride += ((moving ? 1 : 0) - a.stride) * Math.min(1, dt * 9);
        const short = a.style >= 4;
        a.phase += dt * (short ? 11.2 : 9.2);
        const swing = Math.sin(a.phase) * a.stride;
        const idle = 1 - a.stride;
        const idleTime = a.phase * 0.22;

        // Expressive leg & arm articulation + idle cigar/cocktail/cane gestures
        a.joints.get('leftLeg')!.rotation.x = swing * (short ? 0.48 : 0.42);
        a.joints.get('rightLeg')!.rotation.x = -swing * (short ? 0.48 : 0.42);
        const gesture = idle * Math.max(0, Math.sin(idleTime * 1.4)) * 0.32;
        a.joints.get('leftArm')!.rotation.x = [4, 6].includes(a.style)
          ? -0.72 - swing * 0.08 - gesture
          : -swing * 0.38;
        a.joints.get('rightArm')!.rotation.x =
          a.style === 7
            ? -0.25 + swing * 0.28 + idle * Math.sin(idleTime * 2.1) * 0.14
            : swing * 0.38;

        // Counter-rotating torso twist, swagger roll & smooth turn banking
        const body = a.joints.get('body')!;
        body.rotation.y = -swing * (short ? 0.17 : 0.12);
        body.rotation.z =
          swing * (short ? 0.085 : 0.04) - Math.max(-0.18, Math.min(0.18, turnDelta * 0.22));
        body.scaling.y = 1 + Math.sin(idleTime * 2.2) * 0.015 * idle;

        // Curious head look-around when idle, subtle nod/stabilization while strolling
        const head = a.joints.get('head')!;
        head.rotation.y =
          idle * Math.sin(idleTime * 0.85) * 0.32 + swing * 0.06;
        head.rotation.x =
          Math.sin(a.phase * 2) * 0.03 * a.stride +
          Math.sin(idleTime * 1.3) * 0.04 * idle;
      }
      const ground = Math.max(
        a.floorY ?? 0,
        this.elevation(a.root.position.x, a.root.position.z),
      );
      a.root.position.y =
        ground + 0.06 + Math.abs(Math.cos(a.phase)) * a.stride * (a.style >= 4 ? 0.045 : 0.035);
      a.shadow.position.set(
        a.root.position.x,
        ground + 0.045,
        a.root.position.z,
      );
    }
  }
  dispose() {
    for (const a of this.actors.values()) this.remove(a);
    this.actors.clear();
    for (const t of this.templates) for (const p of t) p.mesh.dispose();
    this.templates = [];
    this.shadowTemplate.dispose();
    this.shadowMaterial.dispose();
    this.material.dispose();
  }
}
