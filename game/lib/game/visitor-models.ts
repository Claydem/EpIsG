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
import { type WorldProfile } from './world';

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

const VISITOR_SCALE = 0.46;

/** Seven active sculpted 1920s Mediterranean Noir articulated models; style 3 stays reserved. */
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
    this.material.specularColor = new Color3(0.09, 0.085, 0.08);
    this.material.specularPower = 38;
    this.material.emissiveColor = new Color3(0.055, 0.035, 0.025);
    // Retire the rejected fourth tourist model; preserve save colour indices.
    // Geometry is built only when the first visitor of a style actually arrives.
    this.templates = Array.from({ length: 8 }, () => []);
    this.shadowMaterial = new StandardMaterial(
      'tourist-contact-shadow',
      scene,
    );
    this.shadowMaterial.disableLighting = true;
    this.shadowMaterial.emissiveColor = Color3.Black();
    this.shadowMaterial.alpha = 0.24;
    this.shadowTemplate = MeshBuilder.CreateDisc(
      'tourist-shadow-source',
      { radius: 0.36 * VISITOR_SCALE, tessellation: 16 },
      scene,
    );
    this.shadowTemplate.rotation.x = Math.PI / 2;
    this.shadowTemplate.material = this.shadowMaterial;
    this.shadowTemplate.isVisible = false;
    this.shadowTemplate.isPickable = false;
  }

  private makeTemplate(style: number): Part[] {
    const short = style >= 4;
    const female = [1, 5].includes(style);

    // Warm, healthy fair/white European skin tones (zero cool mint-grey cast)
    const skin = [
      '#ffe1cc', // 0: Riviera gentleman (warm fair peach-ivory)
      '#ffe7d6', // 1: Coastal heiress (warm ivory-rose)
      '#fad7be', // 2: Yacht club aristocrat (warm Mediterranean fair)
      '#ffe1cc', // 3: Reserved legacy fallback
      '#fde0ca', // 4: Tuxedo tycoon dwarf (warm fair alabaster)
      '#ffe5d4', // 5: Velvet socialite dwarf lady (warm ivory-peach)
      '#f9d5bc', // 6: Botanical resort dwarf (light warm fair)
      '#fce0cb', // 7: Monocled baron dwarf (warm fair European)
    ][style];

    // Varied natural European hair colors
    const hair = [
      '#5c3f2b', // 0: warm chestnut
      '#cfa355', // 1: warm honey-blonde
      '#4a372a', // 2: dark espresso
      '#5c3f2b', // 3: fallback
      '#362922', // 4: raven-brown
      '#6e4b36', // 5: auburn-chestnut
      '#8f6d48', // 6: sandy brown
      '#b8b4ac', // 7: aristocrat silver-grey
    ][style];

    // Tailored 1920s Mediterranean Noir resort wardrobe
    const jacket = [
      '#9e4b3c', // 0: terracotta-rust linen blazer
      '#2c6b6a', // 1: deep sea-teal Riviera sundress
      '#e8e1d2', // 2: ivory double-breasted blazer
      '#9e4b3c', // 3: fallback
      '#272a33', // 4: charcoal-navy evening dinner jacket
      '#7c2636', // 5: deep burgundy-crimson velvet gown
      '#2a6e63', // 6: muted coastal pine-teal camp shirt
      '#8f7452', // 7: antique camel-tweed tailcoat & waistcoat
    ][style];

    const shirt = [
      '#ece4d4', // 0: ivory shirt
      '#2c6b6a', // 1: dress bodice
      '#283a4d', // 2: slate-navy shirt
      '#ece4d4', // 3: fallback
      '#f4efe4', // 4: crisp white dress shirt
      '#7c2636', // 5: velvet bodice
      '#2a6e63', // 6: camp shirt
      '#efe6d5', // 7: ivory waistcoat shirt
    ][style];

    const trousers = [
      '#d2c6b0', // 0: sand-cream pleated trousers
      '#2c6b6a', // 1: dress
      '#233042', // 2: deep navy trousers
      '#d2c6b0', // 3: fallback
      '#1e2129', // 4: dinner trousers
      '#7c2636', // 5: gown
      '#d9cfb8', // 6: ivory linen shorts
      '#2d313d', // 7: charcoal trousers
    ][style];

    const fullSleeve = [0, 2, 4, 7].includes(style);
    const shorts = style === 6;

    const leg = short ? 0.46 : 0.78;
    const torso = short ? 0.56 : 0.62;
    const hip = leg + 0.08;
    const shoulder = hip + torso - 0.06;
    const headSize = short ? 0.44 : 0.39;
    const width = short ? 0.60 : female ? 0.40 : 0.48;
    const armLen = short ? 0.44 : 0.58;

    const parts: Part[] = [];
    let meshes: Mesh[] = [];

    // Calibrated direct sRGB vertex paint + subtle vertical Y-gradient AO shading
    const paint = (m: Mesh, color: string, shadeTop = 1.03, shadeBot = 0.85) => {
      const c = Color3.FromHexString(color);
      const baseScale = 0.90;
      const positions = m.getVerticesData(VertexBuffer.PositionKind);
      const count = m.getTotalVertices();
      let minY = Infinity;
      let maxY = -Infinity;
      if (positions) {
        for (let i = 1; i < positions.length; i += 3) {
          if (positions[i] < minY) minY = positions[i];
          if (positions[i] > maxY) maxY = positions[i];
        }
      }
      const spanY = maxY > minY ? maxY - minY : 1;
      const colors = new Float32Array(count * 4);
      for (let i = 0; i < count; i++) {
        const t = positions ? (positions[i * 3 + 1] - minY) / spanY : 0.5;
        const ao = (shadeBot + (shadeTop - shadeBot) * t) * baseScale;
        colors[i * 4] = Math.min(1, c.r * ao);
        colors[i * 4 + 1] = Math.min(1, c.g * ao);
        colors[i * 4 + 2] = Math.min(1, c.b * ao);
        colors[i * 4 + 3] = 1;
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
      shadeTop = 1.03,
      shadeBot = 0.86,
    ) => {
      const m = paint(
        MeshBuilder.CreateBox(
          'tourist-part',
          { width: w, height: h, depth: d },
          this.scene,
        ),
        color,
        shadeTop,
        shadeBot,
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
      shadeTop = 1.04,
      shadeBot = 0.84,
      segments = 12,
    ) => {
      const m = paint(
        MeshBuilder.CreateSphere(
          'tourist-part',
          { diameter: 1, segments },
          this.scene,
        ),
        color,
        shadeTop,
        shadeBot,
      );
      m.scaling.set(w, h, d);
      m.position.set(x, y, z);
      return m;
    };

    const cyl = (
      diameterBottom: number,
      height: number,
      x: number,
      y: number,
      z: number,
      color: string,
      diameterTop = diameterBottom,
      tessellation = 14,
      shadeTop = 1.04,
      shadeBot = 0.83,
    ) => {
      const m = paint(
        MeshBuilder.CreateCylinder(
          'tourist-part',
          { diameterBottom, diameterTop, height, tessellation },
          this.scene,
        ),
        color,
        shadeTop,
        shadeBot,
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

    // -----------------------------------------------------------------------
    // BODY JOINT: Tailored tapered chest/waist, lapels, sashes, pearls & skirts
    // -----------------------------------------------------------------------
    const waistW = female ? width * 0.72 : width * 0.84;
    const chestW = female ? width * 0.96 : width * 1.06;
    const lowerTorso = cyl(waistW, torso * 0.48, 0, hip + torso * 0.24, 0, jacket, waistW * 1.08, 14);
    lowerTorso.scaling.z = female ? 0.62 : 0.66;
    const upperTorso = cyl(waistW * 1.08, torso * 0.56, 0, hip + torso * 0.72, 0, jacket, chestW, 14);
    upperTorso.scaling.z = female ? 0.60 : 0.64;

    // Smooth shoulder yoke / collar cap
    ball(chestW * 1.02, 0.16, 0.28, 0, shoulder - 0.02, 0, jacket);
    // Neck (fair skin, softly shaded under chin, overlapping cleanly into head base)
    cyl(0.142, 0.20, 0, shoulder + 0.13, 0, skin, 0.124, 12, 1.02, 0.90);

    if (female) {
      // Sweeping flared pleated midi dress skirt
      const skirt = cyl(
        short ? 0.66 : 0.62,
        leg * 0.60,
        0,
        hip - leg * 0.16,
        0,
        jacket,
        waistW * 1.02,
        16,
        1.03,
        0.78,
      );
      skirt.scaling.z = 0.76;
      // Subtle sculpted waist hem trim
      cyl(short ? 0.67 : 0.63, 0.032, 0, hip - leg * 0.44, 0, style === 5 ? '#591826' : '#205252', short ? 0.655 : 0.615, 16).scaling.z = 0.76;
      // Fair upper-chest sweetheart neckline
      ball(width * 0.48, 0.13, 0.12, 0, shoulder - 0.03, 0.115, skin, 1.02, 0.90, 10);
      // Silk waist sash + center clasp
      cyl(waistW * 1.08, 0.068, 0, hip + 0.08, 0, style === 5 ? '#e0cca2' : '#e8dec8', waistW * 1.04, 14).scaling.z = 0.66;
      box(0.085, 0.058, 0.028, 0, hip + 0.08, waistW * 0.36, '#d4b46c');
      // Pearl necklace draped along collarbone
      for (let n = 0; n < 7; n++) {
        const a = (n / 6) * Math.PI;
        ball(
          0.026,
          0.026,
          0.026,
          Math.cos(a) * 0.11,
          shoulder - 0.02 - Math.sin(a) * 0.068,
          0.145,
          '#f2ede2',
          1.05,
          0.92,
          8,
        );
      }
      // Caramel structured leather handbag for style 5
      if (style === 5) {
        box(0.20, 0.21, 0.12, width * 0.56 + 0.09, hip - 0.02, 0.05, '#9d6b3c');
        box(0.205, 0.03, 0.126, width * 0.56 + 0.09, hip + 0.05, 0.05, '#6e4724');
        ball(0.036, 0.028, 0.022, width * 0.56 + 0.09, hip + 0.035, 0.115, '#d8b66c', 1.06, 0.88, 8);
        cyl(0.022, 0.28, width * 0.56 + 0.09, hip + 0.20, 0.05, '#6e4724', 0.022, 8);
      }
    } else {
      // Leather belt + brass buckle
      const beltColor = style === 2 ? '#232833' : '#4a3527';
      cyl(waistW * 1.05, 0.058, 0, hip + 0.06, 0, beltColor, waistW * 1.05, 14).scaling.z = 0.67;
      box(0.062, 0.048, 0.024, 0, hip + 0.06, waistW * 0.36, '#d4b26a');

      // Tailored coat-tails / hem below belt for blazers & tailcoats
      if (fullSleeve) {
        const coatHem = cyl(
          waistW * 1.12,
          short ? 0.18 : 0.23,
          0,
          hip - (short ? 0.03 : 0.05),
          0,
          jacket,
          waistW * 1.05,
          14,
          1.0,
          0.78,
        );
        coatHem.scaling.z = 0.69;
      }

      // Inner shirt V-panel + crisp dress collar
      box(0.15, torso * 0.68, 0.04, 0, hip + torso * 0.56, 0.158, shirt);
      box(0.105, 0.058, 0.032, -0.062, shoulder + 0.015, 0.145, '#f2ece0').rotation.z = 0.28;
      box(0.105, 0.058, 0.032, 0.062, shoulder + 0.015, 0.145, '#f2ece0').rotation.z = -0.28;

      if (style === 0 || style === 2) {
        // Peaked tailored lapels & double-breasted brass buttons
        const lapelColor = style === 2 ? '#ded6c5' : '#853c2f';
        for (const side of [-1, 1]) {
          box(0.088, 0.30, 0.042, side * 0.105, shoulder - 0.15, 0.172, lapelColor).rotation.z = side * 0.26;
        }
        // Navy cravat for style 2, buttoned shirt placket for style 0
        if (style === 2) {
          box(0.068, 0.24, 0.032, 0, shoulder - 0.12, 0.178, '#233042');
          ball(0.046, 0.036, 0.025, 0, shoulder - 0.01, 0.184, '#d8b468', 1.05, 0.88, 8);
        }
        for (const bx of style === 2 ? [-0.075, 0.075] : [0]) {
          for (let b = 0; b < 3; b++) {
            ball(0.026, 0.026, 0.020, bx, shoulder - 0.19 - b * 0.095, 0.188, style === 2 ? '#d4b26a' : '#4a3d33', 1.04, 0.85, 8);
          }
        }
        // Pocket square
        box(0.056, 0.034, 0.022, chestW * 0.28, shoulder - 0.12, 0.165, style === 2 ? '#2c6b6a' : '#f2ece0');
      } else if (style === 4) {
        // Satin tuxedo lapels, crisp black bow tie, pocket square & gold watch chain
        for (const side of [-1, 1]) {
          box(0.095, 0.30, 0.044, side * 0.105, shoulder - 0.14, 0.180, '#16181f').rotation.z = side * 0.30;
          box(0.058, 0.048, 0.028, side * 0.038, shoulder - 0.015, 0.188, '#16181f');
        }
        ball(0.032, 0.032, 0.028, 0, shoulder - 0.015, 0.194, '#1d2028', 1.0, 0.8, 8);
        box(0.068, 0.034, 0.022, chestW * 0.28, shoulder - 0.11, 0.175, '#f4efe4');
      } else if (style === 6) {
        // Muted antique-gold & coral botanical camp-shirt accents
        for (let b = 0; b < 3; b++) {
          ball(0.024, 0.024, 0.018, 0, shoulder - 0.09 - b * 0.12, 0.184, '#d9cfa8', 1.03, 0.86, 8);
        }
        for (let p = 0; p < 6; p++) {
          ball(
            0.072,
            0.054,
            0.020,
            (p % 2 ? 1 : -1) * 0.16,
            hip + 0.16 + Math.floor(p / 2) * 0.12,
            0.168,
            p % 3 ? '#c8a662' : '#c06d58',
            1.02,
            0.84,
            8,
          );
        }
      } else if (style === 7) {
        // Camel-tweed tailcoat lapels, waistcoat buttons, ivory cravat & brass fob
        for (const side of [-1, 1]) {
          box(0.096, 0.30, 0.044, side * 0.11, shoulder - 0.14, 0.182, '#786042').rotation.z = side * 0.32;
        }
        box(0.078, 0.16, 0.032, 0, shoulder - 0.07, 0.186, '#efe6d5');
        ball(0.030, 0.030, 0.024, 0, shoulder - 0.04, 0.198, '#d6b368', 1.06, 0.88, 8);
        for (let b = 0; b < 3; b++) {
          ball(0.024, 0.024, 0.020, 0, shoulder - 0.19 - b * 0.09, 0.188, '#d4b26a', 1.05, 0.86, 8);
        }
      }

      // Gold watch chain draped across waistcoat for eccentric dwarfs (styles 4, 7)
      if (short && (style === 4 || style === 7)) {
        for (let n = 0; n < 7; n++) {
          const a = (n / 6) * Math.PI;
          ball(
            0.026,
            0.026,
            0.028,
            Math.cos(a) * 0.14,
            hip + 0.22 - Math.sin(a) * 0.095,
            0.192,
            '#d9b664',
            1.06,
            0.86,
            8,
          );
        }
      }
    }

    finish('body', Vector3.Zero());

    // -----------------------------------------------------------------------
    // HEAD JOINT: Smooth oval skull, chin, brows, thin round shades & hats
    // -----------------------------------------------------------------------
    ball(headSize * 0.84, headSize * 1.06, headSize * 0.82, 0, 0.02, 0, skin, 1.03, 0.91, 12);
    // Subtle tapered jaw/chin for adult realism
    ball(headSize * 0.56, headSize * 0.44, headSize * 0.54, 0, -headSize * 0.30, headSize * 0.08, skin, 1.02, 0.91, 10);
    // Proportioned ears
    for (const side of [-1, 1]) {
      ball(0.072, 0.105, 0.072, side * headSize * 0.41, -0.01, -0.01, skin, 1.02, 0.90, 8);
    }
    // Sculpted nose bridge
    ball(0.062, 0.088, 0.082, 0, -0.01, headSize * 0.40, skin, 1.03, 0.91, 8);
    // Natural rose lips / lipstick
    const lipColor = female ? (style === 5 ? '#a84a54' : '#c27874') : '#be8578';
    box(female ? 0.072 : 0.076, female ? 0.024 : 0.018, 0.022, 0, -headSize * 0.24, headSize * 0.34, lipColor);

    // Subtle eyebrows & dark eyes
    const browColor = style === 7 ? '#a39e96' : hair;
    const shades = [0, 2, 5, 6].includes(style);
    for (const side of [-1, 1]) {
      box(0.074, 0.018, 0.022, side * headSize * 0.19, headSize * 0.175, headSize * 0.36, browColor).rotation.z = side * -0.06;
      if (!shades) {
        ball(0.038, 0.036, 0.024, side * headSize * 0.18, headSize * 0.075, headSize * 0.37, '#1d2228', 1.0, 0.8, 8);
      } else {
        // Refined round thin-frame tortoiseshell sunglasses
        const frame = cyl(0.118, 0.020, side * headSize * 0.20, headSize * 0.075, headSize * 0.38, '#5a3d27', 0.118, 12);
        frame.rotation.x = Math.PI / 2;
        const lens = cyl(0.098, 0.024, side * headSize * 0.20, headSize * 0.075, headSize * 0.385, '#1b242c', 0.098, 12);
        lens.rotation.x = Math.PI / 2;
        box(0.018, 0.018, 0.16, side * headSize * 0.42, headSize * 0.08, headSize * 0.19, '#5a3d27');
      }
    }
    if (shades) {
      box(0.072, 0.016, 0.020, 0, headSize * 0.09, headSize * 0.40, '#c8a65f');
    }

    // Layered styled 1920s hair (crown + side sweeps + chignon bun/bob for ladies)
    ball(headSize * 0.90, headSize * 0.44, headSize * 0.88, 0, headSize * 0.34, -0.02, hair, 1.04, 0.82, 12);
    ball(headSize * 0.78, headSize * 0.56, headSize * 0.44, 0, headSize * 0.10, -headSize * 0.25, hair, 1.0, 0.80, 10);
    if (female) {
      // Sculpted vintage Riviera bob & low chignon bun + pearl earrings
      ball(headSize * 0.86, headSize * 0.88, headSize * 0.52, 0, -0.07, -headSize * 0.22, hair, 1.02, 0.78, 12);
      ball(headSize * 0.44, headSize * 0.40, headSize * 0.38, 0, -headSize * 0.18, -headSize * 0.44, hair, 1.02, 0.80, 10);
      for (const side of [-1, 1]) {
        ball(0.036, 0.044, 0.036, side * headSize * 0.42, -0.08, 0.01, '#f2ede2', 1.06, 0.88, 8);
      }
    } else {
      for (const side of [-1, 1]) {
        ball(0.068, 0.16, 0.18, side * headSize * 0.39, headSize * 0.14, -0.05, hair, 1.0, 0.82, 8);
      }
    }

    // Sweeping wide-brim Riviera straw sunhats for ladies (styles 1, 5)
    if (style === 1 || style === 5) {
      const brim = cyl(style === 5 ? 0.82 : 0.74, 0.032, 0, headSize * 0.46, 0, '#dfd1b0', style === 5 ? 0.78 : 0.70, 16);
      brim.rotation.x = -0.06;
      const crown = cyl(0.37, 0.17, 0, headSize * 0.61, 0, '#e8dcc0', 0.30, 14);
      crown.rotation.x = -0.06;
      const band = cyl(0.378, 0.046, 0, headSize * 0.50, 0, style === 5 ? '#5c2234' : '#265c5c', 0.372, 14);
      band.rotation.x = -0.06;
      // Ribbon bow on right side of brim
      ball(0.09, 0.055, 0.05, 0.21, headSize * 0.51, -0.02, style === 5 ? '#5c2234' : '#265c5c', 1.04, 0.85, 8);
    }

    // Classic Panama straw fedora for gentlemen (styles 2, 6)
    if (style === 2 || style === 6) {
      cyl(0.56, 0.028, 0, headSize * 0.46, 0, '#dfd2b5', 0.52, 16);
      cyl(0.34, 0.18, 0, headSize * 0.56, 0, '#e7dcc2', 0.28, 14);
      cyl(0.346, 0.042, 0, headSize * 0.49, 0, style === 2 ? '#233042' : '#2a6e63', 0.342, 14);
    }

    // Aristocrat baron silver-grey beard, walrus mustache & gleaming brass monocle (style 7)
    if (style === 7) {
      ball(0.32, 0.22, 0.17, 0, -0.17, 0.10, hair, 1.03, 0.82, 10);
      for (const side of [-1, 1]) {
        const m = ball(0.16, 0.046, 0.052, side * 0.072, -0.06, 0.215, hair, 1.04, 0.84, 8);
        m.rotation.z = side * 0.28;
      }
      const rim = cyl(0.138, 0.028, 0.095, 0.032, 0.19, '#d6b260', 0.138, 12);
      rim.rotation.x = Math.PI / 2;
      const glass = cyl(0.112, 0.032, 0.095, 0.032, 0.194, '#88b2be', 0.112, 12);
      glass.rotation.x = Math.PI / 2;
      for (let i = 0; i < 5; i++) {
        ball(0.020, 0.020, 0.020, 0.175, -0.035 - i * 0.052, 0.155, '#d6b260', 1.06, 0.86, 6);
      }
    }

    finish('head', new Vector3(0, shoulder + 0.33, 0));

    // -----------------------------------------------------------------------
    // ARM JOINTS: Shoulder cap, tailored/short sleeve, tapered forearm, hand & props
    // -----------------------------------------------------------------------
    for (const side of [-1, 1]) {
      // Shoulder sleeve cap nestled seamlessly into jacket/dress yoke
      ball(0.165, 0.16, 0.165, 0, -0.03, 0, jacket, 1.04, 0.84, 10);
      if (fullSleeve) {
        // Full tailored jacket sleeve (slimmer wrist bottom, wider shoulder top!) + tucked shirt cuff
        cyl(0.118, armLen * 0.80, 0, -armLen * 0.41, 0, jacket, 0.160, 12);
        cyl(0.108, 0.048, 0, -armLen * 0.83, 0, '#f2ece0', 0.114, 12);
      } else {
        // Fair-skinned tapered arm (slimmer wrist bottom, fuller upper arm top!) with short sleeve
        if (!female) {
          cyl(0.144, armLen * 0.34, 0, -armLen * 0.16, 0, jacket, 0.164, 12);
        } else {
          cyl(0.132, armLen * 0.24, 0, -armLen * 0.11, 0, jacket, 0.150, 12);
        }
        cyl(0.100, armLen * 0.72, 0, -armLen * 0.50, 0, skin, 0.134, 12, 1.03, 0.90);
      }
      // Sculpted fair hand
      ball(0.115, 0.145, 0.108, 0, -armLen + 0.025, 0.01, skin, 1.03, 0.90, 10);

      // Gold wrist watch for style 6 & style 0
      if ((style === 6 && side === 1) || (style === 0 && side === -1)) {
        cyl(0.118, 0.038, 0, -armLen + 0.12, 0, '#d8b460', 0.118, 10);
      }
      // Lit cigar for tuxedo tycoon dwarf (style 4)
      if (style === 4 && side === -1) {
        const cigar = cyl(0.048, 0.28, 0, -armLen + 0.025, 0.15, '#7e4b28', 0.042, 10);
        cigar.rotation.x = Math.PI / 2;
        ball(0.052, 0.052, 0.032, 0, -armLen + 0.025, 0.285, '#b8afa4', 1.0, 0.8, 8);
        ball(0.042, 0.042, 0.026, 0, -armLen + 0.025, 0.308, '#ff6d2b', 1.08, 0.9, 8);
      }
      // Tropical cocktail with citrus slice & mini umbrella for style 6
      if (style === 6 && side === -1) {
        cyl(0.15, 0.24, 0, -armLen + 0.12, 0.15, '#e89660', 0.21, 12);
        cyl(0.19, 0.052, 0, -armLen + 0.23, 0.15, '#f0d878', 0.21, 12);
        cyl(0.022, 0.22, 0.035, -armLen + 0.34, 0.15, '#efe8d4', 0.022, 6);
        cyl(0.26, 0.075, -0.055, -armLen + 0.36, 0.15, '#b44864', 0.0, 10);
      }
      // Ebony walking cane with gleaming brass orb pommel for style 7
      if (style === 7 && side === 1) {
        cyl(0.034, 0.64, 0, -armLen - 0.26, 0.05, '#26201d', 0.028, 10);
        ball(0.088, 0.088, 0.088, 0, -armLen + 0.05, 0.05, '#d8b460', 1.06, 0.84, 10);
      }

      finish(
        side < 0 ? 'leftArm' : 'rightArm',
        new Vector3(side * (chestW * 0.48), shoulder - 0.01, 0),
      );

      // ---------------------------------------------------------------------
      // LEG JOINTS: Tapered pressed trousers / fair calves & sculpted shoes
      // ---------------------------------------------------------------------
      const legMat = female || shorts ? skin : trousers;
      // Upper thigh (slimmer knee bottom, fuller hip top!)
      cyl(0.146, leg * 0.52, 0, -leg * 0.26, 0, shorts ? trousers : legMat, shorts ? 0.210 : 0.188, 12, 1.03, 0.88);
      // Lower calf/shin (slimmer ankle bottom, fuller knee top!)
      cyl(female || shorts ? 0.104 : 0.132, leg * 0.54, 0, -leg * 0.72, 0, legMat, 0.146, 12, 1.03, 0.90);
      // Pressed cuff on trousers
      if (!female && !shorts) {
        cyl(0.140, 0.052, 0, -leg + 0.125, 0, trousers, 0.144, 12, 0.98, 0.84);
      }
      // Sculpted shoe / two-tone loafer / espadrille heel
      const shoeColor = female ? '#b89468' : style === 2 ? '#e8e2d4' : '#4a3324';
      const soleColor = '#281e18';
      box(0.16, 0.036, 0.30, 0, -leg + 0.018, 0.06, soleColor, 0.95, 0.75);
      ball(0.165, 0.115, 0.30, 0, -leg + 0.058, 0.06, shoeColor, 1.04, 0.82, 10);
      if (style === 2) {
        // Two-tone spectator oxford toe-cap
        ball(0.14, 0.092, 0.14, 0, -leg + 0.056, 0.145, '#4a3324', 1.02, 0.80, 8);
      } else if (female) {
        // Delicate ankle strap
        cyl(0.132, 0.028, 0, -leg + 0.11, 0.01, '#8c6844', 0.132, 10);
      }

      finish(
        side < 0 ? 'leftLeg' : 'rightLeg',
        new Vector3(side * (short ? 0.155 : 0.125), hip, 0),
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
        root.scaling.setAll(VISITOR_SCALE);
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
        // Parent upper-body limbs & head to body so torso twist/bank never shears neck or shoulders
        const bodyMesh = joints.get('body');
        if (bodyMesh) {
          for (const childJoint of ['head', 'leftArm', 'rightArm'] as const) {
            const child = joints.get(childJoint);
            if (child) child.parent = bodyMesh;
          }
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

        // Counter-rotating torso twist, gentle turn banking & subtle breathing (unified upper body!)
        const body = a.joints.get('body')!;
        body.rotation.y = -swing * (short ? 0.12 : 0.09);
        body.rotation.z =
          swing * (short ? 0.05 : 0.025) - Math.max(-0.08, Math.min(0.08, turnDelta * 0.10));
        body.position.y = Math.sin(idleTime * 2.2) * 0.010 * idle;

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
        ground + 0.025 + Math.abs(Math.cos(a.phase)) * a.stride * (a.style >= 4 ? 0.022 : 0.018);
      a.shadow.position.set(
        a.root.position.x,
        ground + 0.02,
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
