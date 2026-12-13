import { MeshBuilder, TransformNode } from './babylon.ts';
import type { Workshop } from './building-models';

/** Art Deco pavilion; shared materials let the renderer batch every static part. */
export function createCasinoModel(w: Workshop, root: TransformNode, span: number, level: number) {
  const jade = '#284f4b', cream = '#e5dcc4', gold = '#cba65d', red = '#8a4145', glass = '#28404b';
  const scale = span / 6;
  const box = (name: string, width: number, height: number, depth: number, x: number, y: number, z: number, color: string, parent: TransformNode = root) =>
    w.box(name, width * scale, height * scale, depth * scale, x * scale, y * scale, z * scale, color, parent);
  const cyl = (name: string, diameter: number, height: number, x: number, y: number, z: number, color: string, parent: TransformNode = root) =>
    w.cylinder(name, diameter * scale, height * scale, x * scale, y * scale, z * scale, color, parent, diameter * scale, 20);
  box('casino-foundation', 5.85, .2, 5.85, 0, .1, 0, cream);
  box('casino-plinth-trim', 5.65, .07, 5.65, 0, .23, 0, gold);
  box('casino-pavilion', 5.3, 2.25, 3.8, 0, 1.32, .3, jade);
  // Recessed Art-Deco vertical fluting panels along side elevations
  for (const side of [-1, 1]) {
    for (const z of [-1.25, -.1, 1.1, 2.15]) {
      box('casino-side-pilaster', .12, 2.12, .16, side * 2.68, 1.34, z, cream);
      box('casino-side-cap', .16, .12, .2, side * 2.69, 2.34, z, gold);
    }
  }
  box('casino-cornice', 5.55, .18, 4.05, 0, 2.5, .3, cream);
  box('casino-gold-roofline', 5.6, .08, 4.1, 0, 2.62, .3, gold);
  box('casino-roof', 5.2, .15, 3.7, 0, 2.72, .3, jade);
  box('casino-front-steps', 2.75, .16, .9, 0, .28, -2.2, cream);
  box('casino-red-carpet', 1.35, .035, 1.5, 0, .38, -2.1, red);
  const doors = box('casino-doors', 1.4, 1.65, .08, 0, 1.2, -1.65, glass);
  doors.metadata = { nightWindow: true };
  for (const x of [-.7, 0, .7]) box('casino-door-frame', .06, 1.7, .11, x, 1.22, -1.72, gold);
  box('casino-marquee', 3.3, .23, 1, 0, 2.05, -1.9, red);
  box('casino-marquee-trim', 3.4, .07, 1.05, 0, 1.92, -1.9, gold);
  for (const x of [-2.45, -1.65, 1.65, 2.45]) {
    box('casino-fluted-pier', .16, 2.1, .13, x, 1.35, -1.66, cream);
    box('casino-pier-cap', .23, .16, .18, x, 2.32, -1.68, gold);
  }
  for (const side of [-1, 1]) {
    const fw = box('casino-front-window', .55, 1.35, .06, side * 2.05, 1.27, -1.64, glass);
    fw.metadata = { nightWindow: true };
    for (const z of [-.7, .5, 1.7]) {
      const sw = box('casino-side-window', .07, 1.35, .7, side * 2.67, 1.3, z, glass);
      sw.metadata = { nightWindow: true };
      box('casino-window-trim', .09, .07, .82, side * 2.69, 2, z, gold);
    }
    cyl('casino-planter', .55, .45, side * 2.2, .42, -2.3, cream);
    w.sphere('casino-topiary', .65 * scale, side * 2.2 * scale, .9 * scale, -2.3 * scale, jade, root);
  }
  // Rotating Art Deco roulette crest legible at game-camera distance.
  box('casino-crest-pedestal', 1.85, .65, .65, 0, 2.98, -1.15, jade);
  // Subtle Art Deco eye-pyramid inlay flanking the marquee (reuses existing gold & jade materials only)
  for (const side of [-1, 1]) {
    const fin = cyl('casino-marquee-finial', .22, .36, side * 1.45, 2.34, -1.9, gold);
    fin.scaling.set(1, 1, .6);
  }
  const pyramid = w.cylinder('casino-occult-pyramid', .46 * scale, .38 * scale, 0, 2.86 * scale, -1.52 * scale, gold, root, 0, 4);
  pyramid.rotation.y = Math.PI / 4;
  w.sphere('casino-occult-eye', .14 * scale, 0, 2.84 * scale, -1.66 * scale, cream, root);
  const wheel = new TransformNode('casino-roulette-spin', w.scene);
  wheel.parent = root;
  wheel.position.set(0, 3.57 * scale, -1.55 * scale);
  wheel.metadata = { spinZ: true };
  const crest = cyl('casino-roulette-crest', 1.3, .13, 0, 0, .07, gold, wheel);
  crest.rotation.x = Math.PI / 2;
  const disc = cyl('casino-roulette-face', 1.1, .08, 0, 0, -.02, jade, wheel);
  disc.rotation.x = Math.PI / 2;
  for (let i = 0; i < 12; i++) {
    const angle = i * Math.PI / 6;
    const slot = box('casino-roulette-pocket', .13, .2, .04, Math.sin(angle) * .43, Math.cos(angle) * .43, -.08, i % 2 ? red : cream, wheel);
    slot.rotation.z = -angle;
  }
  const hub = cyl('casino-roulette-hub', .2, .08, 0, 0, -.1, gold, wheel);
  hub.rotation.x = Math.PI / 2;
  if (level >= 2) {
    box('casino-upper-salon', 3.2, .95, 2.45, 0, 3.25, .7, jade);
    box('casino-salon-roof', 3.4, .16, 2.65, 0, 3.8, .7, cream);
    for (const side of [-1, 1]) for (const z of [0, 1.1]) {
      const slw = box('casino-salon-window', .07, .55, .75, side * 1.62, 3.28, z, glass);
      slw.metadata = { nightWindow: true };
    }
    for (const x of [-1, 0, 1]) {
      const sbw = box('casino-salon-back-window', .6, .55, .06, x, 3.28, 1.96, glass);
      sbw.metadata = { nightWindow: true };
    }
  }
  if (level >= 3) {
    box('casino-crown-base', 1.6, .14, 1.1, 0, 3.95, .7, gold);
    for (const x of [-.55, 0, .55]) {
      const diamond = MeshBuilder.CreatePolyhedron('casino-crown-diamond', { type: 1, size: .25 * scale }, w.scene);
      diamond.parent = root;
      diamond.position.set(x * scale, (x === 0 ? 4.55 : 4.35) * scale, .7 * scale);
      diamond.scaling.y = 1.35;
      diamond.material = w.mat(gold);
      diamond.metadata = { spin: true, spinSpeed: 1.15 };
    }
  }
}
