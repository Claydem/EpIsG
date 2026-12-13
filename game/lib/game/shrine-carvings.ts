import { Color3, Mesh, MeshBuilder, StandardMaterial, Vector3, type AssetContainer } from './babylon.ts';
import { sculptEffigy } from './effigy-sculpture.ts';
import type { Building } from './content';

type God = NonNullable<Building['god']>;
const accents = { cthulhu: '#71d3ad', moloch: '#ff914a', dagon: '#80cbe2' };

/** Dress the native shrine before flattening so every copy shares its geometry and materials. */
export function carveShrine(container: AssetContainer, god: God) {
  const brass = container.materials.find(m => m.name === '#ae9054');
  if (!brass) return;
  if (brass instanceof StandardMaterial) {
    brass.diffuseColor = Color3.FromHexString('#846e50').toLinearSpace();
    brass.emissiveColor = brass.diffuseColor.scale(.08);
    brass.specularColor = new Color3(.21,.17,.12);
  }
  const scene = container.scene;
  const enamel = new StandardMaterial(god + '-inlay', scene);
  enamel.diffuseColor = Color3.FromHexString(accents[god]).toLinearSpace();
  enamel.emissiveColor = enamel.diffuseColor.scale(0.68);
  container.materials.push(enamel);
  sculptEffigy(container, god, enamel);
  function rib(name: string, points: number[][], radius = 0.045, luminous = false) {
    const mesh = MeshBuilder.CreateTube(name, {
      path: points.map(([x,y,z]) => new Vector3(x,y,z)), radius, tessellation: 7,
      cap: Mesh.CAP_ALL,
    }, scene);
    mesh.material = luminous ? enamel : brass!;
    container.meshes.push(mesh);
  }
  // All three carvings face the open side of the original pedestal (+Z).
  if (god === 'cthulhu') {
    // A fractured astrolabe behind the throne frames the cranium and folded wings.
    for (const [from,to] of [[-78,37],[48,150],[163,264]]) {
      const arc = Array.from({length:19}, (_,i) => {
        const a = (from + (to-from)*i/18)*Math.PI/180;
        return [1.15*Math.cos(a),2.65+1.15*Math.sin(a),-0.55];
      });
      rib('broken-astrolabe', arc);
    }
    for (const side of [-1,1]) {
      rib('dream-scroll', [[side*0.9,0.71,0.86],[side*0.54,0.86,0.86],[side*0.28,0.74,0.86],[0,0.62,0.86]],0.024,true);
    }
  } else if (god === 'moloch') {
    for (const side of [-1,1]) {
      rib('furnace-horn', [[side*1.02,1.05,-0.72],[side*1.23,2.25,-0.72],[side*1.12,3.04,-0.68],[side*0.9,3.36,-0.63]],0.085);
      rib('furnace-seam', [[side*1.04,1.18,-0.64],[side*1.22,2.25,-0.64],[side*1.13,2.88,-0.60]],0.028,true);
      for (const x of [0.16,0.37,0.58]) {
        rib('furnace-grate', [[side*x,0.58,0.86],[side*(x+0.1),0.87,0.86]],0.032,true);
      }
    }
  } else {
    rib('tide-staff', [[1.04,0.98,0.32],[1.04,3.52,0.32]],0.053);
    for (const side of [-1,1]) {
      rib('tide-prong', [[1.04,2.98,0.32],[1.04+side*0.22,3.18,0.32],[1.04+side*0.26,3.43,0.32]],0.043);
    }
    for (const height of [0.67,0.8]) {
      rib('tidal-inlay', Array.from({length:27}, (_,i) => {
        const x = (i-13)/15;
        return [x,height+0.055*Math.sin(x*8),0.86];
      }),0.022,true);
    }
  }
}
