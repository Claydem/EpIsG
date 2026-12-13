import {
  Color3,
  MeshBuilder,
  type TransformNode,
  type StandardMaterial,
} from './babylon.ts';
import type { Workshop } from './building-models';

/** Static room dressing. Direct children are batched and disposed with the building. */
export function createDungeonProps(
  w: Workshop,
  root: TransformNode,
  kind: 'hall' | 'library' | 'statue',
  span: number,
) {
  const stone = '#494951',
    pale = '#78766b',
    bronze = '#76653e';
  const iron = '#747681',
    recess = '#282732';
  const box = (
    n: string,
    a: number,
    b: number,
    c: number,
    x: number,
    y: number,
    z: number,
    color = stone,
  ) => w.box(n, a, b, c, x, y, z, color, root);
  const cyl = (
    n: string,
    d: number,
    h: number,
    x: number,
    y: number,
    z: number,
    color = stone,
    top = d,
    sides = 8,
  ) => w.cylinder(n, d, h, x, y, z, color, root, top, sides);
  const ball = (
    n: string,
    d: number,
    x: number,
    y: number,
    z: number,
    color = stone,
  ) => w.sphere(n, d, x, y, z, color, root);
  const ring = (
    n: string,
    d: number,
    thickness: number,
    x: number,
    y: number,
    z: number,
    color = bronze,
    side = false,
  ) => {
    const m = MeshBuilder.CreateTorus(
      n,
      { diameter: d, thickness, tessellation: 16 },
      w.scene,
    );
    m.parent = root;
    m.position.set(x, y, z);
    m.rotation.x = Math.PI / 2;
    if (side) m.rotation.y = Math.PI / 2;
    m.material = w.mat(color);
    return m;
  };
  const glow = (
    x: number,
    y: number,
    z: number,
    color: string,
    size = 0.09,
  ) => {
    const m = ball('relic-rune', size, x, y, z, color);
    (m.material as StandardMaterial).emissiveColor =
      Color3.FromHexString(color).scale(0.6);
    w.glow.addIncludedOnlyMesh(m);
  };
  const shackles = (x: number, z: number, small = false) => {
    // Empty hanging iron cuffs on a masonry mounting slab.
    box('shackle-slab', 0.12, 1.6, 1.45, x - 0.12, 1.09, z, '#514b5b');
    for (const dz of [-0.47, 0.47]) {
      box('anchor-plate', 0.06, 0.26, 0.24, x, 1.75, z + dz, iron);
      for (const dy of [-0.085, 0.085])
        ball('anchor-rivet', 0.065, x + 0.045, 1.75 + dy, z + dz, bronze);
      const links = small ? 4 : dz < 0 ? 5 : 7;
      for (let i = 0; i < links; i++) {
        const link = ring(
          'iron-chain-link',
          0.13,
          0.035,
          x + 0.1,
          1.62 - i * 0.105,
          z + dz,
          iron,
          i % 2 === 0,
        );
        link.scaling.y = 1.22;
      }
      const cy = 1.48 - links * 0.105;
      ring('empty-iron-cuff', 0.31, 0.075, x + 0.12, cy, z + dz, iron, true);
      box('cuff-hinge', 0.13, 0.12, 0.13, x + 0.12, cy, z + dz + 0.17, bronze);
    }
  };
  const idol = (
    x: number,
    z: number,
    scale: number,
    aspect: 'tide' | 'moon',
  ) => {
    // Fictional deities with distinct carved silhouettes, facing the open room.
    const c = aspect === 'tide' ? '#344b47' : '#494340';
    const B = (
      n: string,
      a: number,
      b: number,
      d: number,
      dx: number,
      y: number,
      dz: number,
      color = c,
    ) =>
      box(
        n,
        a * scale,
        b * scale,
        d * scale,
        x + dx * scale,
        0.24 + y * scale,
        z + dz * scale,
        color,
      );
    const C = (
      n: string,
      d: number,
      h: number,
      dx: number,
      y: number,
      dz: number,
      color = c,
      top = d,
    ) =>
      cyl(
        n,
        d * scale,
        h * scale,
        x + dx * scale,
        0.24 + y * scale,
        z + dz * scale,
        color,
        top * scale,
      );
    B('idol-pedestal-step', 1.1, 0.16, 1, 0, 0.08, 0, '#514959');
    B('idol-plinth', 0.85, 0.36, 0.79, 0, 0.3, 0);
    B('plinth-bronze-inlay', 0.88, 0.055, 0.82, 0, 0.46, 0, bronze);
    C('carved-robes', 0.77, 1.05, 0, 1.02, 0, c, 0.47);
    for (const dx of [-0.22, 0, 0.22])
      B('robe-fold', 0.065, 0.87, 0.07, dx, 1.01, -0.31, pale);
    B('idol-shoulders', 0.81, 0.26, 0.4, 0, 1.56, 0);
    for(const side of [-1,1]){
      const blade=C('idol-shoulder-spike',.16,.61,side*.43,1.9,.05,bronze,0);
      blade.rotation.z=side*-.35;
      const fissure=B('idol-stone-fissure',.025,.45,.025,side*.18,1.22,-.35,recess);
      fissure.rotation.z=side*.24;
    }
    const head = ball(
      'idol-stone-mask',
      0.49 * scale,
      x,
      0.24 + 1.94 * scale,
      z,
      c,
    );
    head.scaling.set(0.86, 1.17, 0.8);
    B('mask-nose', 0.08, 0.2, 0.13, 0, 1.94, -0.2, pale);
    for (const dx of [-0.12, 0.12]) {
      B('mask-eye-recess', 0.115, 0.055, 0.05, dx, 2.03, -0.185, recess);
      glow(x+dx*scale,.24+2.03*scale,z-.215*scale,'#ac593e',.035*scale);
      const arm = B('idol-folded-arm', 0.19, 0.7, 0.22, dx * 3.3, 1.32, -0.04);
      arm.rotation.z = Math.sign(dx) * -0.18;
    }
    if (aspect === 'tide') {
      for (const dx of [-0.28, 0, 0.28])
        C(
          'tide-crown-prong',
          0.16,
          dx === 0 ? 0.58 : 0.43,
          dx,
          2.43,
          0,
          bronze,
          0,
        );
      C('idol-sceptre', 0.055, 1.58, 0.53, 1.14, -0.26, bronze);
      for (const dx of [0.4, 0.53, 0.66])
        C('sceptre-prong', 0.045, 0.32, dx, 2.04, -0.26, bronze, 0);
      B('sceptre-crossbar', 0.31, 0.055, 0.055, 0.53, 1.91, -0.26, bronze);
    } else {
      ring(
        'moon-halo',
        0.84 * scale,
        0.075 * scale,
        x,
        0.24 + 2.07 * scale,
        z + 0.17 * scale,
        bronze,
      );
      B('held-reliquary', 0.37, 0.35, 0.26, 0, 1.43, -0.32, bronze);
      for(const side of [-1,1]){
        const horn=C('idol-horn',.12,.49,side*.26,2.31,.08,bronze,0);
        horn.rotation.z=side*-.4;
      }
      glow(x, 0.24 + 1.45 * scale, z - 0.48 * scale, '#8be0d0', 0.11 * scale);
    }
    // Chisel marks across the pedestal instead of text-sized texture labels.
    for (let i = -2; i <= 2; i++) {
      const mark = B(
        'plinth-carving',
        0.04,
        0.14,
        0.02,
        i * 0.11,
        0.28,
        -0.405,
        recess,
      );
      mark.rotation.z = i % 2 ? 0.35 : -0.35;
    }
  };
  const relief = (x: number, z: number) => {
    box('votive-relief', 0.12, 1.18, 0.9, x, 1.32, z, '#6b6274');
    ring(
      'relief-eye-border',
      0.47,
      0.055,
      x + 0.08,
      1.46,
      z,
      bronze,
      true,
    ).scaling.z = 0.62;
    ball('relief-eye', 0.13, x + 0.12, 1.46, z, bronze);
    for (let i = -1; i <= 1; i++)
      box(
        'relief-glyph',
        0.03,
        0.13 + Math.abs(i) * 0.07,
        0.055,
        x + 0.08,
        1.04,
        z + i * 0.18,
        pale,
      );
  };
  if (kind === 'statue') {
    box('shrine-foundation', span - 0.1, 0.2, span - 0.1, 0, 0.1, 0, '#302c38');
    idol(0, 0.9, 1, 'tide');
    return;
  }
  if (kind === 'hall') {
    idol(-span / 2 + 1.13, span / 2 - 1.44, 0.9, 'tide');
    idol(span / 2 - 1.13, span / 2 - 1.44, 0.9, 'moon');
    shackles(-span / 2 + 0.32, -0.65);
    relief(-span / 2 + 0.32, span / 2 - 1.1);
  } else {
    idol(span / 2 - 0.7, -span / 2 + 0.75, 0.63, 'moon');
    relief(-span / 2 + 0.32, 0.3);
  }
}
