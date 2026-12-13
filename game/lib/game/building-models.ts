import {
  Color3,
  Mesh,
  MeshBuilder,
  TransformNode,
  Vector3,
  type Scene,
  type StandardMaterial,
  type GlowLayer,
} from './babylon.ts';
import type { BuildingKind } from './content';
import { createDungeonProps } from './dungeon-props';
import { createMegaproject } from './megaproject-models';
import { createStarterModel } from './starter-models';
import { createCasinoModel } from './casino-model';
import { quartersSlots } from './community-layout';

/** Geometry follows the silhouette, palette and details of buildings-v1.png. */
export interface Workshop {
  scene: Scene;
  glow: GlowLayer;
  mat(color: string, alpha?: number): StandardMaterial;
  box(
    n: string,
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    c: string,
    parent?: TransformNode,
  ): Mesh;
  cylinder(
    n: string,
    diameter: number,
    height: number,
    x: number,
    y: number,
    z: number,
    c: string,
    parent?: TransformNode,
    top?: number,
    sides?: number,
  ): Mesh;
  sphere(
    n: string,
    size: number,
    x: number,
    y: number,
    z: number,
    c: string,
    parent?: TransformNode,
  ): Mesh;
}

export function createBuildingModel(
  w: Workshop,
  root: TransformNode,
  kind: BuildingKind,
  span: number,
  level = 1,
  roomPlaces = 6,
) {
  if (kind === 'casino') { createCasinoModel(w, root, span, level); return; }
  if(createStarterModel(w,root,kind,span,level))return;
  if (createMegaproject(w, root, kind, span)) return;
  const cream = '#f1e5cc',
    blue = '#356e9d',
    wood = '#9b653d',
    iron = '#315449';
  const box = (
    n: string,
    a: number,
    b: number,
    c: number,
    x: number,
    y: number,
    z: number,
    color: string,
  ) => w.box(n, a, b, c, x, y, z, color, root);
  const cyl = (
    n: string,
    d: number,
    h: number,
    x: number,
    y: number,
    z: number,
    c: string,
    top?: number,
    sides = 12,
  ) => w.cylinder(n, d, h, x, y, z, c, root, top, sides);
  const ball = (
    n: string,
    d: number,
    x: number,
    y: number,
    z: number,
    c: string,
  ) => w.sphere(n, d, x, y, z, c, root);
  const base = (color = cream) => {
    box('stone-foundation', span - 0.08, 0.16, span - 0.08, 0, 0.08, 0, color);
    box('plinth-trim', span - 0.2, 0.07, span - 0.2, 0, 0.19, 0, '#cfc2a6');
  };
  const plants = (x: number, z: number, scale = 0.7) => {
    cyl(
      'terracotta-planter',
      scale * 0.6,
      scale * 0.55,
      x,
      scale * 0.27,
      z,
      '#bb7756',
      scale * 0.8,
    );
    for (let i = 0; i < 5; i++) {
      const a = i * 2.4,
        r = scale * 0.3;
      const leaf = ball(
        'garden-leaves',
        scale * 0.7,
        x + Math.cos(a) * r,
        scale * 0.9,
        z + Math.sin(a) * r,
        i % 2 ? '#698c40' : '#456e3e',
      );
      leaf.scaling.set(0.65, 1.1, 0.7);
      if (i % 2)
        ball(
          'bougainvillea',
          scale * 0.22,
          x + Math.cos(a) * r,
          scale * 1.25,
          z + Math.sin(a) * r,
          '#d06583',
        );
    }
  };
  const roof = (
    width: number,
    depth: number,
    eave: number,
    rise: number,
    color: string,
  ) => {
    const half = depth / 2,
      angle = Math.atan2(rise, half),
      slope = Math.hypot(half, rise);
    const pieces: Mesh[] = [];
    for (const side of [-1, 1]) {
      const panel = box(
        'roof-slope',
        width,
        0.12,
        slope,
        0,
        eave + rise / 2,
        (side * half) / 2,
        color,
      );
      panel.rotation.x = side * angle;
      pieces.push(panel);
      // Raised courses and seams give readable terracotta/blue tile relief without textures.
      for (let row = 0; row < 6; row++) {
        const t = (row + 0.5) / 6,
          z = side * half * t,
          y = eave + rise * (1 - t) + 0.09;
        const course = box(
          'tile-course',
          width + 0.035,
          0.055,
          slope / 12,
          0,
          y,
          z,
          color,
        );
        course.rotation.x = side * angle;
        pieces.push(course);
      }
      for (let col = 0; col < 9; col++) {
        const rib = box(
          'tile-channel',
          0.055,
          0.055,
          slope,
          ((col - 4) * width) / 9,
          eave + rise / 2 + 0.08,
          (side * half) / 2,
          color,
        );
        rib.rotation.x = side * angle;
        pieces.push(rib);
      }
    }
    pieces.push(
      box(
        'ridge-cap',
        width + 0.14,
        0.18,
        0.23,
        0,
        eave + rise + 0.09,
        0,
        color,
      ),
    );
    // One mesh per tiled roof. Positions are local to the building while merging.
    for (const m of pieces) m.parent = null;
    const merged = Mesh.MergeMeshes(pieces, true, true, undefined, false, true);
    if (merged) {
      merged.name = 'tiled-roof';
      merged.parent = root;
    }
    // Exposed timber eave fascia and rafter tails add crisp shadow-line overhang depth
    const rafterCount = Math.max(4, Math.min(8, Math.round(width * 1.9)));
    for (const side of [-1, 1]) {
      box(
        'eave-fascia',
        width + 0.06,
        0.09,
        0.07,
        0,
        eave - 0.03,
        side * (half + 0.02),
        wood,
      );
      for (let i = 0; i < rafterCount; i++) {
        const rx = -width * 0.44 + (i * width * 0.88) / Math.max(1, rafterCount - 1);
        box('rafter-tail', 0.07, 0.08, 0.24, rx, eave - 0.06, side * (half - 0.02), '#7a5233');
      }
    }
    // Gable closes the visible ends under the ridge with wood bargeboards.
    for (const x of [-width / 2 + 0.14, width / 2 - 0.14]) {
      const triangle = MeshBuilder.CreateCylinder(
        'gable',
        { diameter: 1, height: 0.1, tessellation: 3 },
        w.scene,
      );
      triangle.rotation.z = Math.PI / 2;
      triangle.rotation.x = Math.PI / 2;
      triangle.scaling.set(depth * 0.92, 1, rise * 1.02);
      triangle.position.set(x, eave + rise * 0.24, 0);
      triangle.material = w.mat(cream);
      triangle.parent = root;
    }
  };
  const window = (x: number, y: number, z: number, width = 0.62) => {
    box('window-frame', width + 0.18, 0.86, 0.13, x, y, z, cream);
    box('window-sill', width + 0.28, 0.08, 0.22, x, y - 0.46, z - 0.05, '#cfc2a6');
    box('window-lintel', width + 0.26, 0.09, 0.18, x, y + 0.46, z - 0.03, '#cfc2a6');
    const pane = box('window-glass', width, 0.66, 0.14, x, y, z - 0.035, '#5e91a3');
    pane.metadata = { nightWindow: true };
    box('window-mullion', 0.05, 0.66, 0.17, x, y, z - 0.05, cream);
    box('window-transom', width, 0.045, 0.17, x, y + 0.06, z - 0.05, cream);
    for (const side of [-1, 1]) {
      box(
        'blue-shutter',
        0.18,
        0.82,
        0.14,
        x + side * (width / 2 + 0.18),
        y,
        z - 0.02,
        blue,
      );
    }
  };
  const cottage = (wall: string, roofColor: string, h = 1.8) => {
    base();
    const bw = span - 0.6;
    const bd = span - 1;
    box('plaster-walls', bw, h, bd, 0, h / 2 + 0.2, 0.12, wall);
    // Corner masonry quoins & upper wall cornice band for architectural depth
    box('wall-cornice', bw + 0.12, 0.1, bd + 0.12, 0, h + 0.17, 0.12, '#cfc2a6');
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        for (let q = 0; q < 4; q++) {
          box(
            'corner-quoin',
            q % 2 ? 0.18 : 0.12,
            0.22,
            q % 2 ? 0.12 : 0.18,
            sx * (bw / 2 - 0.02),
            0.38 + q * 0.42,
            0.12 + sz * (bd / 2 - 0.02),
            '#d8ccb0',
          );
        }
      }
    }
    roof(span - 0.08, span - 0.36, h + 0.2, 0.72, roofColor);
    // Masonry chimney stack with terracotta cap on the rear slope
    box('chimney-stack', 0.38, 0.85, 0.38, bw * 0.28, h + 0.68, bd * 0.22, wall);
    box('chimney-cap', 0.48, 0.09, 0.48, bw * 0.28, h + 1.12, bd * 0.22, roofColor);
    box('door-frame', 0.84, 1.48, 0.16, 0.45, 0.92, -span / 2 + 0.58, '#d8ccb0');
    box('door-lintel', 0.98, 0.1, 0.2, 0.45, 1.68, -span / 2 + 0.55, '#cfc2a6');
    box('door-step', 1.02, 0.12, 0.34, 0.45, 0.24, -span / 2 + 0.4, '#cfc2a6');
    box('wooden-door', 0.64, 1.34, 0.16, 0.45, 0.86, -span / 2 + 0.56, blue);
    ball('brass-handle', 0.07, 0.66, 0.88, -span / 2 + 0.46, '#dfb667');
    // Warm porch wall sconce beside the doorway
    box('sconce-arm', 0.06, 0.06, 0.18, 0.98, 1.42, -span / 2 + 0.52, '#3b4a48');
    const sconce = ball('sconce-glow', 0.14, 0.98, 1.36, -span / 2 + 0.42, '#f2d388');
    sconce.metadata = { nightWindow: true };
    if (span > 2.5) window(-0.82, 1.14, -span / 2 + 0.55);
  };
  const torch = (x: number, z: number, y = 1.8) => {
    box('torch-bracket', 0.11, 0.36, 0.28, x, y - 0.15, z, '#473e38');
    cyl('torch-cup', 0.22, 0.08, x, y - 0.03, z, '#6f5c3a', 0.15, 8);
    cyl('candle', 0.15, 0.3, x, y + 0.1, z, '#e7cc99');
    const flame = ball('amber-flame', 0.2, x, y + 0.35, z, '#ffca78');
    flame.scaling.set(0.85, 1.55, 0.85);
    flame.metadata = { flicker: x * 3.1 + z * 2.3 + y, baseScaleY: 1.55 };
    (flame.material as StandardMaterial).emissiveColor =
      Color3.FromHexString('#ffb24c');
    w.glow.addIncludedOnlyMesh(flame);
  };
  const violetBrazier = (x: number, z: number, y = 0.22) => {
    cyl('brazier-base', 0.56, 0.12, x, y + 0.06, z, '#241c2c', 0.46, 8);
    cyl('brazier-stand', 0.34, 0.54, x, y + 0.35, z, '#1e1726', 0.26, 8);
    cyl('brazier-bowl', 0.68, 0.22, x, y + 0.66, z, '#2f243a', 0.8, 8);
    cyl('brazier-rim', 0.82, 0.05, x, y + 0.77, z, '#7d6941', 0.82, 8);
    const flame = cyl('violet-flame', 0.28, 0.54, x, y + 1.0, z, '#b954df', 0.02, 5);
    flame.metadata = { flicker: x * 2.7 - z * 3.4, baseScaleY: 1.0 };
    (flame.material as StandardMaterial).emissiveColor =
      Color3.FromHexString('#9c35c4').scale(0.85);
    w.glow.addIncludedOnlyMesh(flame);
  };

  const occultOwl = (x: number, y: number, z: number, scale = 1, color = '#b89452') => {
    // Sculpted faceted bronze owl architectural finial (chiseled silhouette, not round balls)
    cyl('owl-perch', 0.045 * scale, 0.24 * scale, x, y + 0.12 * scale, z, '#4c3e2e', 0.045 * scale, 6);
    box('owl-crossbar', 0.34 * scale, 0.035 * scale, 0.035 * scale, x, y + 0.19 * scale, z, '#4c3e2e');
    cyl('owl-body', 0.18 * scale, 0.28 * scale, x, y + 0.34 * scale, z, color, 0.11 * scale, 6);
    cyl('owl-head', 0.14 * scale, 0.14 * scale, x, y + 0.5 * scale, z, color, 0.12 * scale, 6);
    for (const s of [-1, 1]) {
      const tuft = cyl('owl-tuft', 0.045 * scale, 0.11 * scale, x + s * 0.055 * scale, y + 0.6 * scale, z, color, 0, 4);
      tuft.rotation.z = -s * 0.32;
      const wing = box('owl-wing', 0.18 * scale, 0.04 * scale, 0.11 * scale, x + s * 0.12 * scale, y + 0.34 * scale, z + 0.02 * scale, color);
      wing.rotation.z = s * 0.55;
    }
  };
  const occultEyeCrest = (x: number, y: number, z: number, scale = 1) => {
    // Restrained bronze architectural keystone medallion
    const halo = MeshBuilder.CreateTorus(
      'occult-eye-halo',
      { diameter: 0.36 * scale, thickness: 0.038 * scale, tessellation: 16 },
      w.scene,
    );
    halo.parent = root;
    halo.position.set(x, y, z);
    halo.rotation.x = Math.PI / 2;
    halo.scaling.set(1.22, 1, 0.68);
    halo.material = w.mat('#b89452');
    cyl('occult-eye-iris', 0.14 * scale, 0.04 * scale, x, y, z - 0.015 * scale, '#2b2235', 0.14 * scale, 8).rotation.x = Math.PI / 2;
    const pupil = ball('occult-eye-pupil', 0.065 * scale, x, y, z - 0.045 * scale, '#e5c170');
    pupil.metadata = { nightWindow: true };
  };

  if (kind === 'statue') {
    createDungeonProps(w, root, kind, span);
  } else if (kind === 'airport') {
    base('#bcae90');
    box('runway', 1.85, 0.04, span - 0.3, -1.3, 0.22, 0, '#38494c');
    for (let i = -2; i <= 2; i++)
      box('runway-center', 0.065, 0.012, 0.45, -1.3, 0.25, i, '#f1e4c9');
    for (const end of [-1, 1])
      for (const dx of [-0.55, -0.25, 0.05, 0.35])
        box(
          'threshold-stripe',
          0.14,
          0.015,
          0.38,
          -1.15 + dx,
          0.25,
          end * 2.45,
          '#f4e9ce',
        );
    box('apron', 2.3, 0.035, 2, 1.05, 0.22, 1.65, '#d9c9a4');
    box('terminal-stucco', 1.9, 1.2, 1.8, 1.25, 0.81, 0.1, cream);
    const tGlass = box('terminal-glass', 1.3, 0.66, 0.04, 1.25, 0.86, 1.02, '#4b8f9f');
    tGlass.metadata = { nightWindow: true };
    for (const x of [0.8, 1.25, 1.7])
      box('window-mullion', 0.045, 0.74, 0.06, x, 0.85, 1.045, cream);
    box('terminal-awning', 2.1, 0.09, 0.75, 1.25, 1.35, 1.1, '#9b653d');
    for (const side of [-1, 1]) {
      const panel = box(
        'terminal-tiled-roof',
        2.15,
        0.12,
        1.18,
        1.25,
        1.56,
        0.1 + side * 0.48,
        '#b96643',
      );
      panel.rotation.x = side * 0.3;
      for (let t = 0; t < 5; t++)
        box(
          'roof-tile-course',
          2.17,
          0.045,
          0.08,
          1.25,
          1.72 - t * 0.064,
          0.1 + side * t * 0.2,
          '#cc7c4e',
        );
    }
    cyl('tower-column', 0.87, 2.3, 1.7, 1.35, -1.65, cream, 0.8, 6);
    const towerGlass = cyl('tower-glass', 1.05, 0.68, 1.7, 2.76, -1.65, '#4c8298', 1.18, 6);
    towerGlass.metadata = { nightWindow: true };
    // Exterior steel control-tower catwalk & railing
    cyl('tower-catwalk', 1.38, 0.08, 1.7, 2.4, -1.65, iron, 1.38, 6);
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3;
      cyl('catwalk-post', 0.04, 0.34, 1.7 + Math.cos(a) * 0.64, 2.58, -1.65 + Math.sin(a) * 0.64, iron);
    }
    const catRail = MeshBuilder.CreateTorus('catwalk-rail', { diameter: 1.3, thickness: 0.035, tessellation: 18 }, w.scene);
    catRail.parent = root;
    catRail.position.set(1.7, 2.74, -1.65);
    catRail.material = w.mat(iron);
    cyl('tower-eave', 1.3, 0.11, 1.7, 3.12, -1.65, cream, 1.3, 6);
    cyl('tower-roof', 1.34, 0.48, 1.7, 3.37, -1.65, '#ba7048', 0, 6);
    // Apron baggage cart detail
    box('luggage-cart', 0.56, 0.24, 0.36, 0.72, 0.34, 1.85, '#c89b52');
    box('luggage-case', 0.24, 0.2, 0.22, 0.62, 0.56, 1.85, '#7a453b');
    box('luggage-case-2', 0.22, 0.16, 0.22, 0.84, 0.54, 1.85, '#3b5e73');
    cyl('radio-mast', 0.045, 0.7, 1.7, 3.9, -1.65, iron);
    // Rotating control-tower radar assembly
    const radarSpin = new TransformNode('airport-radar', w.scene);
    radarSpin.parent = root;
    radarSpin.position.set(1.7, 4.18, -1.65);
    radarSpin.metadata = { spin: true, spinSpeed: 2.2 };
    w.box('radar-bar', 0.62, 0.12, 0.08, 0, 0, 0, cream, radarSpin);
    w.box('radar-vane', 0.14, 0.22, 0.16, 0.28, 0, 0, '#d8654e', radarSpin);
    const beacon = w.sphere('radar-beacon', 0.14, 0, 0.16, 0, '#ff5947', radarSpin);
    beacon.metadata = { nightWindow: true };
    for (const x of [-2.35, -0.25])
      for (let z = -2.4; z <= 2.4; z += 0.8) {
        const mk = ball('runway-marker', 0.085, x, 0.31, z, '#d2cf91');
        mk.metadata = { nightWindow: true };
      }
    cyl('terminal-planter', 0.4, 0.35, 2.4, 0.38, 1.9, '#ac7958');
    ball('terminal-foliage', 0.62, 2.4, 0.72, 1.9, '#65935c');
  } else if (kind === 'chapel') {
    base('#dcd5c3');
    for (let i = 0; i < 6; i++)
      box(
        'blue-white-stone',
        3.05,
        0.39,
        3.05,
        0,
        0.35 + i * 0.39,
        0,
        i % 2 ? cream : blue,
      );
    box('cornice', 3.56, 0.22, 3.56, 0, 2.63, 0, cream);
    box('parapet-band', 3.4, 0.14, 3.4, 0, 2.8, 0, '#cfc2a6');
    cyl('dome-drum', 2.22, 0.42, 0, 2.94, 0, cream, 2.22, 16);
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      const cw = box('drum-window', 0.16, 0.24, 0.08, Math.cos(a) * 1.1, 2.95, Math.sin(a) * 1.1, '#48748a');
      cw.rotation.y = -a + Math.PI / 2;
      cw.metadata = { nightWindow: true };
    }
    const dome = ball('golden-dome', 2.1, 0, 3.16, 0, '#cfa042');
    dome.scaling.y = 0.74;
    // Ribbed dome lantern cupola & sunburst spire
    cyl('dome-cupola', 0.46, 0.28, 0, 3.92, 0, cream, 0.42, 8);
    cyl('cupola-cap', 0.52, 0.22, 0, 4.14, 0, '#cfa042', 0, 8);
    cyl('gold-finial', 0.09, 0.44, 0, 4.38, 0, '#e4bc58', 0.04);
    ball('finial-orb', 0.18, 0, 4.6, 0, '#e4bc58');
    // Traditional Aegean bellcote (bell gable) with hanging bronze bell
    box('bellcote-pillar-l', 0.22, 0.85, 0.26, -1.35, 3.18, -1.32, cream);
    box('bellcote-pillar-r', 0.22, 0.85, 0.26, -0.75, 3.18, -1.32, cream);
    box('bellcote-cap', 0.92, 0.16, 0.34, -1.05, 3.66, -1.32, blue);
    cyl('chapel-bell', 0.24, 0.28, -1.05, 3.3, -1.32, '#c89b44', 0.11, 10);
    // Subtle carved bronze eye-in-sunburst tympanum above the chapel doorway
    occultEyeCrest(0, 1.98, -1.66, 0.85);
    box('arched-door', 0.95, 1.48, 0.16, 0, 0.92, -1.58, '#293b4f');
    for (const x of [-0.66, 0.66]) {
      cyl('door-column', 0.19, 1.78, x, 1.02, -1.66, cream);
      box('door-capital', 0.28, 0.12, 0.28, x, 1.94, -1.66, '#d8ccb0');
    }
    const arch = MeshBuilder.CreateTorus(
      'door-arch',
      { diameter: 1.24, thickness: 0.18, tessellation: 20 },
      w.scene,
    );
    arch.parent = root;
    arch.rotation.x = Math.PI / 2;
    arch.position.set(0, 1.62, -1.67);
    arch.material = w.mat(cream);
    for (let i = 0; i < 3; i++)
      box(
        'entry-step',
        1.85 + i * 0.22,
        0.12,
        0.36,
        0,
        0.26 - i * 0.06,
        -1.66 - i * 0.14,
        '#d8ccb0',
      );
    plants(1.48, -1.37, 0.5);
    plants(-1.48, -1.37, 0.48);
  } else if (kind === 'bungalow') {
    base('#8f846b');
    // Raised teak timber suite on stone corner footings
    for (const sx of [-1, 1])
      for (const sz of [-1, 1])
        box('villa-footing', 0.34, 0.28, 0.34, sx * span * 0.36, 0.22, sz * span * 0.38, '#776e54');
    box('timber-suite', span * 0.74, 1.5, span * 0.54, 0, 0.94, 0.34, '#e6d9b6');
    box('suite-wainscot', span * 0.76, 0.42, span * 0.56, 0, 0.4, 0.34, '#8d6847');
    // Multi-tiered hipped tropical roof with exposed timber fascia & overhanging eaves
    const roofLower = cyl('palm-thatch-eave', span * 1.04, 0.55, 0, 1.95, 0.34, '#8a784e', span * 0.58, 4);
    roofLower.rotation.y = Math.PI / 4;
    roofLower.scaling.z = 0.78;
    const roofUpper = cyl('palm-thatch-roof', span * 0.62, 0.62, 0, 2.48, 0.34, '#9c895b', 0, 4);
    roofUpper.rotation.y = Math.PI / 4;
    roofUpper.scaling.z = 0.78;
    box('terrace', span - 0.14, 0.24, span * 0.38, 0, 0.27, -span * 0.31, '#9b6e4a');
    for (let i = 0; i < 2; i++)
      box('terrace-step', 1.25, 0.1, 0.26, 0, 0.16 - i * 0.08, -span * 0.5 - i * 0.16, '#876040');
    const bGlass = box('glass-doors', span * 0.36, 1.18, 0.04, 0, 1.02, -span * 0.17, '#407479');
    bGlass.metadata = { nightWindow: true };
    box('french-door-frame', span * 0.39, 1.24, 0.06, 0, 1.02, -span * 0.175, cream);
    box('french-door-bar', 0.05, 1.18, 0.08, 0, 1.02, -span * 0.19, cream);
    for (const side of [-1, 1]) {
      box('terrace-pillar', 0.14, 1.66, 0.14, side * span * 0.38, 1.06, -span * 0.42, '#cbb392');
      box('terrace-railing', span * 0.26, 0.07, 0.08, side * span * 0.28, 0.74, -span * 0.47, '#7d5739');
      // Contoured loungers with angled headrests & pillows
      box('sun-lounger', 0.44, 0.14, 0.76, side * span * 0.26, 0.45, -span * 0.29, '#c79b65');
      const pad = box('lounger-pad', 0.38, 0.06, 0.7, side * span * 0.26, 0.55, -span * 0.29, '#f2ead7');
      pad.rotation.x = 0.04;
      const head = box('lounger-back', 0.38, 0.08, 0.26, side * span * 0.26, 0.64, -span * 0.18, '#f2ead7');
      head.rotation.x = -0.45;
      for (let i = 0; i < 4; i++)
        box('louver', 0.46, 0.08, 0.07, side * span * 0.26, 0.84 + i * 0.15, -span * 0.19, '#486558');
      plants(side * span * 0.4, span * 0.3, 0.72);
    }
    // Terrace brass lantern table between loungers
    cyl('terrace-table', 0.34, 0.06, 0, 0.56, -span * 0.34, '#8d6644');
    cyl('terrace-table-leg', 0.06, 0.2, 0, 0.45, -span * 0.34, '#5a432d');
    const tLamp = cyl('terrace-lantern', 0.1, 0.16, 0, 0.66, -span * 0.34, '#f0d285');
    tLamp.metadata = { nightWindow: true };
    for (let i = 0; i < 6; i++)
      box('pergola', span * 0.86, 0.065, 0.08, 0, 1.92, -span * 0.47 + i * 0.15, '#6f5338');
    // Subtle occult resort accents: sculpted bronze owl crest + garden obsidian sundial
    occultOwl(0, 2.74, 0.34, 0.92, '#b88f4c');
    box('obelisk-plinth', 0.34, 0.12, 0.34, -span * 0.38, 0.24, -span * 0.04, '#3b3347');
    cyl('garden-obelisk', 0.22, 0.82, -span * 0.38, 0.68, -span * 0.04, '#262031', 0.05, 4);
    cyl('obelisk-cap', 0.08, 0.15, -span * 0.38, 1.15, -span * 0.04, '#cfa556', 0, 4);
  } else if (kind === 'house' || kind === 'staff') {
    cottage(cream, kind === 'staff' ? '#b49a69' : blue);
    box(
      'veranda-deck',
      span - 0.3,
      0.18,
      0.63,
      0,
      0.24,
      -span / 2 + 0.23,
      wood,
    );
    for (const x of [-span / 2 + 0.35, span / 2 - 0.35]) {
      box('porch-post', 0.12, 1.75, 0.12, x, 1.12, -span / 2 + 0.18, cream);
      plants(x, span / 2 - 0.45, 0.58);
    }
    if (kind === 'house') {
      for (let i = 0; i < 6; i++)
        box(
          'porch-baluster',
          0.065,
          0.65,
          0.08,
          -span / 2 + 0.4 + i * 0.19,
          0.68,
          -span / 2 + 0.08,
          cream,
        );
      box(
        'porch-rail',
        1.14,
        0.085,
        0.11,
        -span / 2 + 0.9,
        1.04,
        -span / 2 + 0.08,
        cream,
      );
      occultOwl(0, 2.74, 0, 0.88, '#dfb667');
    }
  } else if (kind === 'cafe') {
    cottage('#f0dfba', '#b9683e', 2);
    for (let i = 0; i < 8; i++) {
      const x = -(span - 0.55) / 2 + ((i + 0.5) * (span - 0.55)) / 8;
      const awning = box(
        'blue-white-awning',
        (span - 0.55) / 8,
        0.08,
        0.85,
        x,
        1.87,
        -span / 2 + 0.17,
        i % 2 ? cream : blue,
      );
      awning.rotation.x = -0.16;
      box(
        'scalloped-valance',
        (span - 0.55) / 8,
        0.22,
        0.07,
        x,
        1.72,
        -span / 2 - 0.23,
        i % 2 ? cream : blue,
      );
    }
    cyl('cafe-table', 0.72, 0.09, -1.23, 0.84, -1.29, wood);
    cyl('table-leg', 0.075, 0.56, -1.23, 0.54, -1.29, iron);
    cyl('espresso-cup', 0.1, 0.08, -1.12, 0.93, -1.24, cream);
    cyl('espresso-cup-2', 0.1, 0.08, -1.34, 0.93, -1.35, cream);
    // Second bistro table + wrought-iron awning brackets + hanging bistro lanterns
    cyl('cafe-table-2', 0.62, 0.08, 0.05, 0.84, -1.45, wood);
    cyl('table-leg-2', 0.07, 0.56, 0.05, 0.54, -1.45, iron);
    for (const sx of [-1, 1]) {
      const strut = box('awning-bracket', 0.06, 0.06, 0.76, sx * (span * 0.38), 1.62, -span / 2 + 0.18, iron);
      strut.rotation.x = 0.45;
      const bistroLamp = ball('bistro-lantern', 0.15, sx * 0.9, 1.56, -span / 2 - 0.12, '#f2d488');
      bistroLamp.metadata = { nightWindow: true };
    }
    for (const z of [-1.72, -0.87]) {
      cyl('cafe-stool', 0.31, 0.07, -1.25, 0.53, z, wood);
      cyl('stool-leg', 0.06, 0.34, -1.25, 0.32, z, iron);
    }
    // Flower box beneath the cafe window
    box('window-flowerbox', 0.82, 0.18, 0.22, -0.82, 0.58, -span / 2 + 0.45, '#bb7756');
    for (let i = 0; i < 4; i++)
      ball('flowerbox-bloom', 0.15, -1.08 + i * 0.18, 0.73, -span / 2 + 0.45, i % 2 ? '#d06583' : '#4d8242');
    plants(span / 2 - 0.35, -span / 2 + 0.45, 0.7);
    // Subtle café occult hints: sculpted bronze owl weathervane + keystone eye medallion + inlaid patio compass ring
    occultOwl(0, 3.0, 0, 0.95, '#b89452');
    occultEyeCrest(0, 2.12, -span / 2 + 0.2, 0.88);
    const patioRing = MeshBuilder.CreateTorus(
      'cafe-patio-sigil',
      { diameter: 0.96, thickness: 0.04, tessellation: 20 },
      w.scene,
    );
    patioRing.parent = root;
    patioRing.position.set(-0.25, 0.24, -span / 2 + 0.42);
    patioRing.material = w.mat('#b89452');
  } else if (kind === 'toilet') {
    base();
    box('white-stucco', 1.5, 1.65, 1.5, 0, 0.98, 0, cream);
    roof(1.92, 1.9, 1.85, 0.55, blue);
    for (const x of [-0.4, 0.4]) {
      box('door-trim', 0.61, 1.33, 0.1, x, 0.87, -0.77, blue);
      box('door', 0.47, 1.19, 0.12, x, 0.86, -0.79, '#467c9a');
      ball('sign-head', 0.09, x, 1.35, -0.88, cream);
      box('sign-body', 0.095, 0.19, 0.025, x, 1.2, -0.88, cream);
    }
    plants(0.7, 0.64, 0.42);
  } else if (kind === 'gift') {
    base();
    box('kiosk-counter', span - 0.65, 0.8, span - 0.8, 0, 0.6, 0, '#518a79');
    for (const x of [-span / 2 + 0.35, span / 2 - 0.35])
      for (const z of [-span / 2 + 0.4, span / 2 - 0.4])
        box('kiosk-post', 0.15, 2, 0.15, x, 1.1, z, wood);
    roof(span - 0.05, span - 0.1, 2.16, 0.43, '#599e90');
    box('back-shelves', span - 0.8, 1.45, 0.25, 0, 1.1, span / 2 - 0.49, wood);
    for (let j = 0; j < 2; j++) {
      box(
        'display-shelf',
        span - 0.7,
        0.1,
        0.42,
        0,
        1 + j * 0.52,
        -span / 2 + 0.49,
        wood,
      );
      for (let i = 0; i < 7; i++)
        cyl(
          'souvenir-bottle',
          0.15,
          0.23 + (i % 2) * 0.11,
          -span / 2 + 0.65 + (i * (span - 1.3)) / 6,
          1.17 + j * 0.52,
          -span / 2 + 0.47,
          ['#d49c64', '#6694a3', '#d1c39a'][i % 3],
        );
    }
    for (let i = 0; i < 5; i++)
      ball('hanging-shell', 0.14, -1 + i * 0.47, 1.86, -span / 2 + 0.35, cream);
    // Subtle curio: one glowing amethyst crystal tucked among the souvenir bottles
    const curio = cyl('amethyst-curio', 0.16, 0.34, 0, 1.72, -span / 2 + 0.45, '#b974eb', 0, 5);
    (curio.material as StandardMaterial).emissiveColor = Color3.FromHexString('#8838c9').scale(0.5);
    occultEyeCrest(0, 2.52, -span / 2 + 0.38, 0.72);
  } else if (kind === 'pier') {
    base('#82623f');
    for (let i = 0; i < 13; i++)
      box(
        'deck-plank',
        span - 0.14,
        0.1,
        (span - 0.24) / 13 - 0.025,
        0,
        0.18,
        -span / 2 + 0.14 + ((i + 0.5) * (span - 0.28)) / 13,
        i % 3 ? '#ac8050' : '#bd9462',
      );
    for (const x of [-span / 2 + 0.22, span / 2 - 0.22])
      for (const z of [-span / 2 + 0.22, span / 2 - 0.22]) {
        cyl('pier-post', 0.28, 1.32, x, 0.42, z, wood);
        cyl('post-band', 0.31, 0.07, x, 0.72, z, iron);
        cyl('post-cap', 0.3, 0.09, x, 1.09, z, '#d8ccb0');
        for (let y = 0; y < 3; y++)
          cyl('rope-wrap', 0.31, 0.045, x, 0.86 + y * 0.05, z, '#d5be8d');
        if (z < 0) {
          // Subtle bronze trident mooring finials on the harbor posts
          cyl('trident-shaft', 0.045, 0.34, x, 1.28, z, '#b89452');
          box('trident-bar', 0.24, 0.04, 0.04, x, 1.36, z, '#b89452');
          for (const dx of [-0.1, 0, 0.1])
            cyl('trident-prong', 0.032, dx === 0 ? 0.18 : 0.13, x + dx, 1.46, z, '#b89452', 0, 4);
        }
      }
    // Harbor timber entrance arch with warm hanging marine lanterns + bollard & cargo crate
    for (const sx of [-1, 1]) {
      box('pier-arch-post', 0.16, 2.2, 0.16, sx * (span / 2 - 0.34), 1.25, span / 2 - 0.45, wood);
      const pLantern = ball('pier-lantern', 0.18, sx * (span / 2 - 0.34), 2.18, span / 2 - 0.65, '#f2d488');
      pLantern.metadata = { nightWindow: true };
    }
    box('pier-arch-beam', span - 0.45, 0.18, 0.2, 0, 2.4, span / 2 - 0.45, wood);
    box('pier-crate', 0.46, 0.38, 0.46, span / 2 - 0.68, 0.42, -span / 2 + 0.78, '#a67b4d');
    const lifebuoy = MeshBuilder.CreateTorus('pier-lifebuoy', { diameter: 0.44, thickness: 0.1, tessellation: 16 }, w.scene);
    lifebuoy.parent = root;
    lifebuoy.position.set(-span / 2 + 0.38, 1.12, span / 2 - 0.36);
    lifebuoy.rotation.x = Math.PI / 2;
    lifebuoy.material = w.mat('#c65645');
  } else if (kind === 'carousel') {
    base();
    cyl('carousel-podium', 4.8, 0.2, 0, 0.28, 0, '#aa743e');
    cyl('gold-trim', 4.78, 0.08, 0, 0.42, 0, '#e7bc68');
    cyl('carousel-deck', 4.5, 0.15, 0, 0.51, 0, '#689d97');
    cyl('central-mast', 0.42, 3.5, 0, 2, 0, '#d6b05d');
    const spin = new TransformNode('carousel-spin', w.scene);
    spin.parent = root;
    spin.metadata = { spin: true };
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4,
        x = Math.cos(a) * 1.63,
        z = Math.sin(a) * 1.63;
      w.cylinder('brass-pole', 0.065, 2.5, x, 1.88, z, '#e3bb6d', spin);
      const horse = new TransformNode('carousel-horse', w.scene);
      horse.parent = spin;
      horse.position.set(x, 1.12, z);
      horse.rotation.y = -a;
      horse.metadata = { horseBob: i, baseY: 1.12 };
      w.sphere('horse-body', 0.6, 0, 0, 0, '#e9dbbd', horse).scaling.set(
        1,
        0.55,
        0.6,
      );
      w.sphere('horse-neck', 0.3, 0.27, 0.22, 0, '#e9dbbd', horse).scaling.set(
        0.7,
        1.5,
        0.7,
      );
      w.sphere('horse-head', 0.3, 0.32, 0.47, 0, '#e9dbbd', horse).scaling.set(
        1.4,
        0.8,
        0.65,
      );
      w.box(
        'saddle',
        0.27,
        0.1,
        0.35,
        -0.04,
        0.17,
        0,
        i % 2 ? '#a95848' : '#548c92',
        horse,
      );
      for (const lx of [-0.17, 0.17])
        for (const lz of [-0.12, 0.12])
          w.cylinder('horse-leg', 0.065, 0.4, lx, -0.28, lz, '#e9dbbd', horse);
    }
    // Alternating wedge meshes form an actual striped canopy rather than a solid cone.
    for (let i = 0; i < 16; i++) {
      const a = (i * Math.PI) / 8,
        b = ((i + 1) * Math.PI) / 8;
      const segment = MeshBuilder.CreateRibbon(
        'canopy-stripe',
        {
          pathArray: [
            [
              new Vector3(0, 4.13, 0),
              new Vector3(Math.cos(a) * 2.5, 2.98, Math.sin(a) * 2.5),
            ],
            [
              new Vector3(0, 4.13, 0),
              new Vector3(Math.cos(b) * 2.5, 2.98, Math.sin(b) * 2.5),
            ],
          ],
          sideOrientation: Mesh.DOUBLESIDE,
        },
        w.scene,
      );
      segment.parent = root;
      segment.material = w.mat(i % 2 ? cream : '#b85645');
      ball(
        'canopy-scallop',
        0.48,
        Math.cos(a) * 2.37,
        2.94,
        Math.sin(a) * 2.37,
        i % 2 ? cream : '#b85645',
      ).scaling.y = 0.45;
    }
    cyl('canopy-gold-rim', 5.04, 0.1, 0, 3, 0, '#dbb56a');
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      const bulb = ball('carousel-bulb', 0.14, Math.cos(a) * 2.52, 2.98, Math.sin(a) * 2.52, '#f2d991');
      bulb.metadata = { nightWindow: true };
    }
    ball('gold-finial', 0.3, 0, 4.2, 0, '#e7bc68');
    // Subtle all-seeing golden eye spire finial atop the resort carousel
    const eyeRing = MeshBuilder.CreateTorus(
      'carousel-eye-spire',
      { diameter: 0.62, thickness: 0.06, tessellation: 18 },
      w.scene,
    );
    eyeRing.parent = root;
    eyeRing.position.set(0, 4.55, 0);
    eyeRing.rotation.x = Math.PI / 2;
    eyeRing.scaling.set(1.15, 1, 0.7);
    eyeRing.material = w.mat('#e7bc68');
    const spireEye = ball('carousel-eye-gem', 0.2, 0, 4.55, 0, '#f3d47a');
    spireEye.metadata = { nightWindow: true };
  } else if (kind === 'bench') {
    for (let i = 0; i < 4; i++)
      box(
        'wooden-seat-slat',
        1.5,
        0.085,
        0.12,
        0,
        0.55,
        -0.24 + i * 0.14,
        wood,
      );
    for (let i = 0; i < 3; i++)
      box('wooden-back-slat', 1.5, 0.12, 0.09, 0, 0.75 + i * 0.16, 0.3, wood);
    for (const x of [-0.64, 0.64]) {
      box('cast-iron-leg', 0.12, 0.55, 0.58, x, 0.29, 0, iron);
      box('armrest', 0.12, 0.09, 0.65, x, 0.86, 0, iron);
      box('back-upright', 0.09, 0.75, 0.1, x, 0.73, 0.31, iron);
    }
  } else if (kind === 'bin') {
    cyl('litter-bin', 0.67, 0.8, 0, 0.44, 0, iron);
    cyl('rim', 0.76, 0.09, 0, 0.87, 0, iron);
    cyl('domed-lid', 0.72, 0.23, 0, 1.01, 0, iron, 0.27);
    ball('lid-finial', 0.13, 0, 1.18, 0, iron);
    for (let i = 0; i < 10; i++) {
      const a = (i * Math.PI) / 5;
      box(
        'bin-fluting',
        0.075,
        0.58,
        0.075,
        Math.cos(a) * 0.32,
        0.42,
        Math.sin(a) * 0.32,
        '#709281',
      );
    }
  } else if (kind === 'lamp') {
    cyl('lamp-plinth', 0.53, 0.14, 0, 0.08, 0, iron);
    cyl('lamp-base', 0.28, 0.4, 0, 0.3, 0, iron);
    cyl('lamp-post', 0.12, 2.2, 0, 1.55, 0, iron);
    const glass = box('lantern-glass', 0.45, 0.63, 0.45, 0, 2.87, 0, '#e7c981');
    glass.metadata = { lampGlass: true };
    for (const x of [-0.25, 0.25])
      for (const z of [-0.25, 0.25])
        box('lantern-frame', 0.055, 0.7, 0.055, x, 2.87, z, iron);
    cyl('lantern-roof', 0.82, 0.35, 0, 3.37, 0, iron, 0, 4).rotation.y =
      Math.PI / 4;
    ball('lantern-finial', 0.14, 0, 3.62, 0, iron);
  } else if (kind === 'garden') {
    base('#807957');
    for (let i = 0; i < 9; i++) {
      const a = i * 2.4,
        r = 0.45 + (i % 3) * 0.14;
      ball(
        'border-stone',
        0.38,
        Math.cos(a) * 0.84,
        0.2,
        Math.sin(a) * 0.84,
        '#b5aa89',
      );
      plants(Math.cos(a) * r, Math.sin(a) * r, 0.35);
    }
    plants(0, 0, 0.85);
  } else if (kind === 'generator') {
    base('#8c8980');
    box(
      'diesel-generator',
      span - 0.6,
      1.4,
      span - 0.85,
      0,
      0.96,
      0,
      '#747d62',
    );
    box('engine-top', span - 0.5, 0.12, span - 0.73, 0, 1.72, 0, '#92957c');
    for (let i = 0; i < 6; i++)
      box(
        'vent-louvre',
        1.1,
        0.085,
        0.06,
        -0.53,
        0.65 + i * 0.15,
        -span / 2 + 0.39,
        '#3d514b',
      );
    box(
      'control-panel',
      0.59,
      0.62,
      0.08,
      0.75,
      1.15,
      -span / 2 + 0.38,
      '#434b45',
    );
    ball('indicator', 0.08, 0.63, 1.27, -span / 2 + 0.32, '#b9b263');
    // Spinning industrial cooling fan housing on side wall + copper transformer busbars
    const fanHub = new TransformNode('generator-fan', w.scene);
    fanHub.parent = root;
    fanHub.position.set(0, 1.02, span / 2 - 0.4);
    fanHub.metadata = { spinZ: true };
    for (let f = 0; f < 4; f++) {
      const blade = w.box('fan-blade', 0.56, 0.1, 0.04, 0, 0, 0.04, '#34413e', fanHub);
      blade.rotation.z = (f * Math.PI) / 4;
    }
    for (const bx of [-0.45, 0, 0.45]) {
      cyl('copper-coil', 0.16, 0.34, bx, 1.94, -0.32, '#b67446', 0.16, 10);
      cyl('ceramic-cap', 0.12, 0.08, bx, 2.15, -0.32, '#d8ccb0', 0.12, 8);
    }
    cyl(
      'exhaust',
      0.19,
      1.15,
      span / 2 - 0.75,
      2.05,
      span / 2 - 0.7,
      '#686e65',
    );
    cyl(
      'exhaust-secondary',
      0.15,
      0.92,
      span / 2 - 1.02,
      1.94,
      span / 2 - 0.7,
      '#686e65',
    );
    cyl(
      'exhaust-cap',
      0.27,
      0.09,
      span / 2 - 0.75,
      2.65,
      span / 2 - 0.7,
      '#515a56',
    );
    for (let i = 0; i < 8; i++)
      box(
        'hazard-stripe',
        0.24,
        0.17,
        0.12,
        -span / 2 + 0.3 + (i * (span - 0.6)) / 8,
        0.22,
        -span / 2 + 0.04,
        i % 2 ? '#d2b561' : '#484c41',
      );
  } else if (kind === 'water') {
    base('#96918a');
    for (const x of [-0.62, 0.62])
      for (const z of [-0.62, 0.62])
        box('tank-legs', 0.15, 1.15, 0.15, x, 0.74, z, '#797d74');
    // Structural steel X-bracing between water tower legs & central standpipe with valve
    for (const z of [-0.62, 0.62]) {
      for (const tilt of [-0.68, 0.68]) {
        const brace = box('tank-brace-x', 1.5, 0.055, 0.055, 0, 0.72, z, '#5e6b6e');
        brace.rotation.z = tilt;
      }
    }
    for (const x of [-0.62, 0.62]) {
      for (const tilt of [-0.68, 0.68]) {
        const brace = box('tank-brace-z', 0.055, 0.055, 1.5, x, 0.72, 0, '#5e6b6e');
        brace.rotation.x = tilt;
      }
    }
    cyl('water-standpipe', 0.24, 1.25, 0, 0.75, 0, '#6a7d84');
    const valve = MeshBuilder.CreateTorus('water-valve', { diameter: 0.28, thickness: 0.04, tessellation: 12 }, w.scene);
    valve.parent = root;
    valve.position.set(0, 0.72, -0.18);
    valve.rotation.x = Math.PI / 2;
    valve.material = w.mat('#b87846');
    cyl('steel-tank', 1.53, 1.6, 0, 1.97, 0, '#a3b2b5');
    cyl('tank-dome', 1.56, 0.38, 0, 2.95, 0, '#8f9fa4', 0.45);
    const catwalkRing = MeshBuilder.CreateTorus('tank-catwalk-rail', { diameter: 1.72, thickness: 0.035, tessellation: 18 }, w.scene);
    catwalkRing.parent = root;
    catwalkRing.position.set(0, 2.86, 0);
    catwalkRing.material = w.mat('#5e6b6e');
    for (const y of [1.26, 1.68, 2.29, 2.76])
      cyl('tank-band', 1.57, 0.055, 0, y, 0, '#728991');
    for (let i = 0; i < 8; i++)
      box(
        'ladder-rung',
        0.33,
        0.055,
        0.06,
        -0.87,
        0.55 + i * 0.32,
        -0.12,
        '#a0a6a0',
      );
    for (const z of [-0.31, 0.07])
      box('ladder-rail', 0.065, 2.65, 0.065, -0.87, 1.73, z, '#7c8d90');
  } else if (kind === 'warehouse') {
    base();
    box('store-back', span - 0.5, 1.9, 0.17, 0, 1.1, span / 2 - 0.38, wood);
    roof(span, span, 2.14, 0.7, blue);
    for (const x of [-span / 2 + 0.28, span / 2 - 0.28])
      for (const z of [-span / 2 + 0.28, span / 2 - 0.28])
        box('warehouse-beam', 0.17, 2, 0.17, x, 1.17, z, wood);
    for (let i = 0; i < 7; i++) {
      const x = -1 + (i % 3) * 0.81,
        z = -0.8 + Math.floor(i / 3) * 0.85;
      box(
        'cargo-crate',
        0.68,
        0.65,
        0.66,
        x,
        0.51,
        z,
        i % 2 ? '#b4925d' : '#9d794a',
      );
      for (const side of [-1, 1])
        box(
          'crate-binding',
          0.075,
          0.65,
          0.68,
          x + side * 0.23,
          0.51,
          z,
          '#d0b178',
        );
    }
  } else if (kind === 'entrance') {
    base('#8d8580');
    box('portal-darkness', 1.18, 1.7, 0.13, 0, 0.99, 0.09, '#272237');
    for (const x of [-0.76, 0.76])
      for (let y = 0; y < 5; y++)
        box(
          'arch-masonry',
          0.38,
          0.35,
          0.68,
          x,
          0.32 + y * 0.36,
          0,
          y % 2 ? '#8b8581' : '#746d71',
        );
    for (let i = 0; i < 7; i++) {
      const a = (i * Math.PI) / 6;
      const m = box(
        'arch-keystone',
        0.35,
        0.36,
        0.68,
        Math.cos(a) * 0.77,
        1.79 + Math.sin(a) * 0.48,
        0,
        '#928782',
      );
      m.rotation.z = a - Math.PI / 2;
    }
    for (let i = 0; i < 3; i++)
      box(
        'stair',
        1.18,
        0.12,
        0.3,
        0,
        0.24 - i * 0.065,
        -0.32 - i * 0.2,
        '#b4a18c',
      );
    box('purple-door', 0.92, 1.37, 0.14, 0, 0.99, -0.03, '#51436d');
    torch(-0.72, -0.45, 1.05);
    plants(0.76, 0.56, 0.37);
  } else if (kind === 'quarters') {
    base('#241d2d');
    box('quiet-floor', span-.25, .06, span-.25, 0, .22, 0, '#514352');
    box('rear-wall', span, 1.7, .22, 0, 1.02, span/2-.12, '#392f45');
    box('side-wall', .22, 1.7, span, -span/2+.12, 1.02, 0, '#2c2436');
    for (const [i, {x, z, lift}] of quartersSlots(roomPlaces).entries()) {
      box('bed-frame', .94, .32, .92, x, .42+lift, z, '#34271f');
      box('mattress', .85, .14, .83, x, .63+lift, z, '#b4a993');
      box('folded-cover', .86, .09, .54, x, .75+lift, z-.1, Math.floor(i/2)%2?'#415655':'#635078');
      box('pillow', .55, .12, .22, x, .76+lift, z+.26, '#d4cab4');
      if (lift) {
        for (const side of [-1,1]) for (const end of [-1,1])
          box('bunk-post', .07, lift+.5, .07, x+side*.43, .4+lift/2, z+end*.41, '#34271f');
        for (let rung=0; rung<4; rung++)
          box('bunk-ladder', .42, .055, .07, x, .7+rung*.27, z-.45, '#9d8260');
      }
    }
    // High amber slits keep the sleeping rows legible in the cutaway.
    for (const x of [-span / 4, span / 4]) {
      box('alcove-recess', .56, .79, .045, x, 1.25, span / 2 - .25, '#171422');
      for (const dx of [-.13, 0, .13]) {
        const pane = box('alcove-glass', .065, dx === 0 ? .57 : .39, .055, x + dx, 1.24, span / 2 - .28, '#c38f61');
        (pane.material as StandardMaterial).emissiveColor = new Color3(.28, .13, .045);
      }
    }
    box('aisle-rug', .74, .03, span-.65, 0, .29, 0, '#6c4e50');
    torch(0, span/2-.35, 1.35);
  } else if (kind === 'hall' || kind === 'library') {
    createDungeonProps(w, root, kind, span);
    base('#272031');
    for (let x = 0; x < span; x++)
      for (let z = 0; z < span; z++)
        box(
          'floor-slab',
          0.95,
          0.05,
          0.95,
          -span / 2 + x + 0.5,
          0.21,
          -span / 2 + z + 0.5,
          (x + z) % 2 ? '#342c40' : '#262031',
        );
    // Subtle carved bronze perimeter inlay around dungeon chamber floor
    for (const side of [-1, 1]) {
      box('floor-trim', span - 0.3, 0.04, 0.07, 0, 0.23, side * (span / 2 - 0.18), '#7a6640');
      box('floor-trim', 0.07, 0.04, span - 0.3, side * (span / 2 - 0.18), 0.23, 0, '#7a6640');
    }
    // Dark gothic cutaway stone walls with basalt accents
    for (let row = 0; row < 5; row++)
      for (let col = 0; col < span; col++) {
        box(
          'rear-masonry',
          0.95,
          0.36,
          0.22,
          -span / 2 + col + 0.5,
          0.48 + row * 0.38,
          span / 2 - 0.14,
          (row + col) % 2 ? '#2c2436' : '#392f45',
        );
        box(
          'side-masonry',
          0.22,
          0.36,
          0.95,
          -span / 2 + 0.14,
          0.48 + row * 0.38,
          -span / 2 + col + 0.5,
          (row + col) % 2 ? '#2c2436' : '#392f45',
        );
      }
    for (const x of [-span / 2 + 0.38, span / 2 - 0.38]) {
      cyl('column-base', 0.65, 0.19, x, 0.32, span / 2 - 0.38, '#1e1826');
      cyl(
        'stone-column',
        0.43,
        1.94,
        x,
        1.34,
        span / 2 - 0.38,
        '#2b2336',
        0.43,
        10,
      );
      cyl('column-cap', 0.65, 0.18, x, 2.35, span / 2 - 0.38, '#41354f');
      torch(x, span / 2 - 0.67, 2.1);
    }
    if (kind === 'hall') {
      // Open lancet arches frame the altar without covering the playable floor.
      for (const side of [-1, 1]) {
        const spring = box('vault-spring', .15, .73, .23, side * span * .29, 2.36, span / 2 - .24, '#645967');
        spring.rotation.z = side * -.32;
        const rib = box('vault-rib', .17, span * .38, .23, side * span * .15, 3.03, span / 2 - .24, '#645967');
        rib.rotation.z = side * .99;
      }
      cyl('vault-keystone', .38, .46, 0, 3.61, span / 2 - .24, '#b39965', .23, 6);
      const points: Vector3[] = [];
      for (let i = 0; i <= 64; i++) {
        const a = (i * Math.PI) / 32;
        points.push(
          new Vector3(
            Math.cos(a) * span * 0.29,
            0.26,
            Math.sin(a) * span * 0.29,
          ),
        );
      }
      const ring = MeshBuilder.CreateLines(
        'inlaid-circle',
        { points },
        w.scene,
      );
      ring.color = Color3.FromHexString('#d685fa');
      ring.parent = root;

      // Arcane 7-pointed star inside the ritual circle
      const starPoints: Vector3[] = [];
      const steps = 7;
      for (let i = 0; i <= steps; i++) {
        const a = ((i * 3) % steps) * ((Math.PI * 2) / steps);
        starPoints.push(
          new Vector3(
            Math.cos(a) * span * 0.26,
            0.27,
            Math.sin(a) * span * 0.26,
          ),
        );
      }
      const star = MeshBuilder.CreateLines(
        'inlaid-star',
        { points: starPoints },
        w.scene,
      );
      star.color = Color3.FromHexString('#f07bf7');
      star.parent = root;

      // Imposing violet-fire standing braziers
      violetBrazier(-span / 2 + 0.8, -span / 2 + 0.8);
      violetBrazier(span / 2 - 0.8, -span / 2 + 0.8);

      for (const x of [-1.2, 1.2]) {
        box(
          'violet-banner',
          0.75,
          1.3,
          0.05,
          x,
          1.38,
          span / 2 - 0.29,
          '#421854',
        );
        box(
          'banner-gold-trim',
          0.74,
          0.045,
          0.06,
          x,
          0.76,
          span / 2 - 0.33,
          '#dfbe6e',
        );
        torch(x, span / 2 - 0.5, 1.4);
      }
      box('altar-base', 1.58, 0.77, 0.79, 0, 0.68, span / 2 - 1.04, '#191421');
      box('altar-top', 1.77, 0.14, 0.99, 0, 1.14, span / 2 - 1.04, '#382b42');
      // Sacrificial golden chalice on the altar
      cyl('chalice-base', 0.18, 0.08, 0.48, 1.24, span / 2 - 1.04, '#dfbe6e');
      cyl('chalice-stem', 0.08, 0.16, 0.48, 1.34, span / 2 - 1.04, '#f0cf7e');
      cyl(
        'chalice-cup',
        0.26,
        0.18,
        0.48,
        1.46,
        span / 2 - 1.04,
        '#dfbe6e',
        0.26,
      );

      const crystal = cyl(
        'amethyst',
        0.34,
        0.74,
        0,
        1.72,
        span / 2 - 1.04,
        '#c97ff0',
        0,
        6,
      );
      crystal.metadata = { levitate: 1.72 };
      (crystal.material as StandardMaterial).emissiveColor =
        Color3.FromHexString('#a846d9').scale(0.62);
      w.glow.addIncludedOnlyMesh(crystal);
      for (const x of [-0.6, 0.6]) torch(x, span / 2 - 1.04, 1.15);
    } else {
      const z = span / 2 - 0.53;
      // A brass astronomical dial rises above the archive shelves.
      const dial = MeshBuilder.CreateTorus('archive-orrery', { diameter: 1, thickness: .065, tessellation: 28 }, w.scene);
      dial.parent = root;
      dial.position.set(0, 2.65, z);
      dial.rotation.x = Math.PI / 2;
      dial.material = w.mat('#9f8450');
      for (const tilt of [-.65, .65]) {
        const axis = box('orrery-meridian', .044, 1.16, .055, 0, 2.65, z - .03, '#9f8450');
        axis.rotation.z = tilt;
      }
      ball('orrery-moon', .19, 0, 2.65, z - .1, '#d4c5a8');
      const ebonyWood = '#1d1512';
      box('bookcase-back', span - 0.8, 1.9, 0.3, 0, 1.18, z, ebonyWood);
      for (const x of [-span / 2 + 0.42, span / 2 - 0.42])
        box('carved-upright', 0.2, 2.12, 0.65, x, 1.23, z, ebonyWood);
      for (let row = 0; row < 3; row++) {
        box(
          'bookshelf',
          span - 0.7,
          0.12,
          0.66,
          0,
          0.47 + row * 0.57,
          z,
          ebonyWood,
        );
        for (let i = 0; i < 10; i++) {
          const isArcane = (row + i) % 4 === 0;
          const vol = box(
            isArcane ? 'arcane-grimoire' : 'leather-volume',
            0.2,
            0.37 + (i % 3) * 0.05,
            0.35,
            -span / 2 + 0.65 + (i * (span - 1.3)) / 10,
            0.72 + row * 0.57,
            z - 0.18,
            isArcane
              ? '#7b38bd'
              : ['#5c4a30', '#2d4544', '#5c322b', '#3b324d'][i % 4],
          );
          if (isArcane) {
            (vol.material as StandardMaterial).emissiveColor =
              Color3.FromHexString('#a154eb').scale(0.5);
            w.glow.addIncludedOnlyMesh(vol);
          }
        }
      }
      box('reading-desk', 1.4, 0.12, 0.8, 0.1, 0.98, -0.7, ebonyWood);
      for (const x of [-0.48, 0.68])
        box('desk-leg', 0.12, 0.72, 0.12, x, 0.56, -0.7, ebonyWood);
      box('open-book', 0.55, 0.055, 0.39, 0.1, 1.08, -0.7, cream);
      // Candelabra with three flickering candles
      box('candelabra-base', 0.22, 0.05, 0.22, -0.42, 1.06, -0.7, '#dfbe6e');
      for (const cx of [-0.52, -0.42, -0.32]) {
        cyl('candlestick', 0.06, 0.24, cx, 1.18, -0.7, '#f4ecd8');
        const cFlame = ball('c-flame', 0.11, cx, 1.34, -0.7, '#ffca78');
        cFlame.scaling.set(0.85, 1.45, 0.85);
        cFlame.metadata = { flicker: cx * 19, baseScaleY: 1.45 };
        (cFlame.material as StandardMaterial).emissiveColor =
          Color3.FromHexString('#ffb85f');
        w.glow.addIncludedOnlyMesh(cFlame);
      }
    }
  }
}
