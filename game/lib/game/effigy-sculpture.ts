import { Color3, Mesh, MeshBuilder, RawTexture, StandardMaterial, Vector3, VertexData, type AssetContainer, type Material } from './babylon.ts';
import type { Building } from './content';

type Point = [number, number, number];
// Height, half width, half depth, and forward displacement of a carved cross section.
type Section = [number, number, number, number];
type God = NonNullable<Building['god']>;

export function sculptEffigy(container: AssetContainer, god: God, inlay: StandardMaterial) {
  const scene = container.scene;
  const retained = /^(foundation|pedestal|votive-bowl|bowl-hollow|throne-seat|throne-back)/;
  for (let index = container.meshes.length - 1; index >= 0; index--) {
    const part = container.meshes[index];
    if (retained.test(part.name)) continue;
    container.meshes.splice(index, 1);
    part.dispose();
  }
  // One tile per prototype. Periodic strata wrap across seams; mipmaps keep distant idols still.
  const size = 128;
  const pixels = new Uint8Array(size * size * 4);
  let seed = 137;
  for (let y = 0; y < size; y++) {
    const v = y * 2 * Math.PI / size;
    for (let x = 0; x < size; x++) {
      const u = x * 2 * Math.PI / size;
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      const band = .5 + .5 * Math.sin(3 * u + 2 * v + 1.4 * Math.sin(v) + .6 * Math.sin(5 * u - v));
      const grain = seed / 4294967296;
      const grey = Math.round(179 + 42 * band + 34 * grain - 45 * Math.pow(band, 22));
      const offset = 4 * (y * size + x);
      pixels.set([grey, grey, grey, 255], offset);
    }
  }
  const patina = RawTexture.CreateRGBATexture(pixels, size, size, scene, true);
  patina.name = god + '-stone-grain';
  container.textures.push(patina);
  function stone(name: string, hex: string) {
    const mat = new StandardMaterial(god + '-' + name, scene);
    mat.diffuseTexture = patina;
    mat.diffuseColor = Color3.FromHexString(hex).toLinearSpace();
    mat.emissiveColor = mat.diffuseColor.scale(.19);
    mat.specularColor = new Color3(.055,.052,.048);
    container.materials.push(mat);
    return mat;
  }
  const rock = stone('basalt', {cthulhu:'#63716c',moloch:'#735e50',dagon:'#586c72'}[god]);
  const edge = stone('weathered-edge', {cthulhu:'#829187',moloch:'#b4a38d',dagon:'#9aa7a0'}[god]);
  const voidStone = stone('recess','#27272b');

  // Independent triangle colours give each plane a worn edge even with glow disabled.
  function facets(name: string, vertices: Point[], triangles: number[], material: Material) {
    const pos: number[] = [], colors: number[] = [], indices: number[] = [], uvs: number[] = [];
    for (let i=0;i<triangles.length;i+=3) {
      const [a,b,c] = triangles.slice(i,i+3).map(index => Vector3.FromArray(vertices[index]));
      const n = Vector3.Cross(b.subtract(a), c.subtract(a));
      const top = Math.abs(n.y) > Math.max(Math.abs(n.x), Math.abs(n.z));
      const side = Math.abs(n.x) > Math.abs(n.z);
      const tint = .80 + .19 * (.5 + .5*Math.cos(i/3*4.31));
      for (const p of [a,b,c]) {
        pos.push(p.x,p.y,p.z);
        uvs.push((!top && side ? p.z : p.x) * .8, (top ? p.z : p.y) * .8);
        colors.push(tint,tint,tint,1);
        indices.push(indices.length);
      }
    }
    const normals: number[] = [];
    VertexData.ComputeNormals(pos,indices,normals);
    const data = new VertexData();
    data.positions=pos; data.normals=normals; data.indices=indices; data.colors=colors; data.uvs=uvs;
    const mesh=new Mesh(name,scene);
    data.applyToMesh(mesh);
    mesh.material=material;
    container.meshes.push(mesh);
  }
  function loft(name: string, sections: Section[], material: Material, sides=10) {
    const vertices: Point[]=[], indices:number[]=[];
    for (const [y,w,d,z] of sections) {
      for(let j=0;j<sides;j++) {
        const angle=(j+.5)*Math.PI*2/sides;
        vertices.push([Math.sin(angle)*w,y,z+Math.cos(angle)*d]);
      }
    }
    for(let i=0;i<sections.length-1;i++) for(let j=0;j<sides;j++) {
      const a=i*sides+j, b=i*sides+(j+1)%sides;
      indices.push(a,b+sides,b,a,a+sides,b+sides);
    }
    const top=(sections.length-1)*sides;
    for(let j=1;j<sides-1;j++)indices.push(top,top+j+1,top+j);
    facets(name,vertices,indices,material);
  }
  function spine(name:string, points:Point[], widths:number[], material: Material) {
    const tube=MeshBuilder.CreateTube(name,{
      path:points.map(p=>new Vector3(...p)),radiusFunction:i=>widths[i],
      tessellation:6, cap:Mesh.CAP_ALL,
    },scene);
    tube.material=material;
    container.meshes.push(tube);
  }
  // Thick triangular plates have a raised ridge and a visible back when the camera orbits.
  function plate(name:string,a:Point,b:Point,c:Point, material:Material) {
    // Babylon's left-handed front face is clockwise. Mirror the face order on the opposite flank.
    if ((b[0]-a[0])*(c[1]-a[1]) > (b[1]-a[1])*(c[0]-a[0])) [b,c] = [c,b];
    const mid:Point=[(a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3,(a[2]+b[2]+c[2])/3];
    facets(name,[a,b,c,[mid[0],mid[1],mid[2]+.1],[mid[0],mid[1],mid[2]-.09]],
      [0,1,3,1,2,3,2,0,3,1,0,4,2,1,4,0,2,4],material);
  }

  if (god==='cthulhu') {
    loft('drowned-mantle',[[.99,.91,.52,0],[1.2,.88,.62,0],[2.4,.65,.43,-.05],[2.93,.78,.44,-.08],[3.16,.42,.39,-.08]],rock);
    loft('hooded-cranium',[[2.65,.27,.29,.32],[3.02,.47,.38,.28],[3.41,.55,.5,.08],[3.72,.41,.39,-.13],[3.91,.10,.18,-.24]],rock);
    for(const side of [-1,1]) {
      spine('ribbed-wing',[[side*.44,2.45,-.14],[side*.95,3.11,-.26],[side*1.46,3.61,-.47],[side*1.31,2.86,-.49]],[.18,.14,.045,.012],edge);
      for(let i=0;i<3;i++) plate('stone-pinions',[side*.54,2.54,-.17],[side*(1.46-.16*i),3.59-.22*i,-.46],[side*(1.29-.21*i),1.47+.18*i,-.29],rock);
      spine('overhanging-brow',[[side*.04,3.08,.66],[side*.29,3.24,.63],[side*.47,3.27,.42]],[.065,.095,.02],edge);
      spine('slit',[[side*.09,3.09,.675],[side*.34,3.19,.60]],[.013,.022],inlay);
      spine('crown-furrow',[[side*.17,3.81,-.12],[side*.28,3.58,.28],[side*.21,3.38,.53],[side*.10,3.27,.61]],[.018,.032,.023,.009],voidStone);
      spine('wing-strut',[[side*.61,2.59,-.09],[side*.91,2.94,-.19],[side*1.28,3.37,-.33]],[.07,.045,.012],edge);
    }
    for(let i=-3;i<=3;i++) {
      const x=i*.113, bend=Math.sin(i*2.1)*.15;
      spine('parted-tendril',[[x,3.02,.58],[x*1.21,2.73,.65],[x*1.46+bend,2.36,.67],[x*1.33+bend,2.04+Math.abs(i)*.09,.79],[x*1.7,1.85+Math.abs(i)*.17,.70]],[.093,.088,.064,.043,.01],i%2?rock:edge);
    }
  } else if (god==='moloch') {
    loft('kiln-idol',[[.97,.88,.62,-.12],[1.27,.72,.53,-.08],[2.14,.92,.61,-.10],[2.57,.83,.40,-.14],[2.79,.38,.32,-.08]],rock,8);
    loft('bull-skull',[[2.48,.18,.19,.55],[2.62,.24,.29,.52],[2.94,.4,.36,.31],[3.27,.56,.37,.12],[3.46,.37,.32,.02]],edge,8);
    for(const s of [-1,1]) {
      spine('ossified-horn',[[s*.39,3.25,.04],[s*.87,3.43,-.01],[s*1.17,3.78,-.13],[s*1.19,4.10,-.18],[s*1.03,4.33,-.13]],[.235,.19,.136,.075,.009],edge);
      plate('sunken-orbit',[s*.10,3.11,.66],[s*.46,3.23,.43],[s*.32,2.94,.58],voidStone);
      spine('nasal-cleft',[[s*.08,2.82,.78],[s*.10,2.57,.79]],[.024,.044],voidStone);
      plate('cheek-blade',[s*.44,3.14,.36],[s*.55,3.11,.21],[s*.24,2.46,.64],rock);
      for(let j=0;j<3;j++) {
        const y=2.14-j*.19;
        spine('furnace-rib',[[s*.64,y+.16,.25],[s*.43,y+.02,.48],[s*.11,y-.06,.53]],[.08,.066,.035],edge);
      }
    }
    spine('kiln-fissure',[[0,2.34,.51],[-.065,2.08,.55],[.042,1.92,.54],[-.022,1.59,.51]],[.029,.045,.033,.009],inlay);
  } else {
    loft('tidal-stele',[[.97,.92,.55,-.04],[1.17,.73,.49,-.04],[1.78,.50,.34,.01],[2.57,.65,.4,-.12],[2.93,.41,.36,-.19],[3.53,.33,.28,-.11]],rock,9);
    loft('abyssal-skull',[[2.91,.14,.28,.32],[3.12,.32,.45,.29],[3.32,.4,.42,.16],[3.56,.32,.33,.01],[3.74,.11,.19,-.06]],edge,8);
    for(let i=0;i<4;i++) plate('dorsal-blade',[0,3.25-i*.34,-.21],[0,3.45-i*.30,-.08],[.065,4.15-i*.38,-.60-i*.09],rock);
    for(const s of [-1,1]) {
      for(let i=0;i<3;i++) {
        const y=3.45-i*.18;
        plate('gill-fan',[s*.27,y,.13],[s*.32,y-.25,.02],[s*(.99-i*.10),y+.30,-.34],edge);
        spine('gill-groove',[[s*.25,y-.09,.32],[s*.49,y-.02,.12],[s*.69,y+.10,-.07]],[.025,.034,.009],voidStone);
      }
      spine('deep-seam',[[s*.10,3.22,.62],[s*.29,3.32,.53]],[.012,.019],inlay);
      spine('tide-fold',[[s*.43,2.56,.20],[s*.19,1.96,.35],[s*.34,1.58,.34],[s*.62,1.01,.34]],[.09,.065,.052,.019],edge);
    }
    plate('open-maw',[-.28,3.16,.66],[.28,3.16,.66],[0,2.88,.70],voidStone);
    for (const side of [-1,1]) {
      spine('jaw-edge',[[side*.29,3.18,.61],[side*.22,3.02,.70],[side*.05,2.86,.69]],[.055,.044,.022],edge);
      spine('orbital-ridge',[[side*.065,3.32,.58],[side*.24,3.44,.45],[side*.36,3.43,.25]],[.041,.06,.018],rock);
    }
  }
}
