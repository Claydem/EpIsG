import {
  MeshBuilder,
  Vector3,
  Vector4,
  ShaderMaterial,
  Texture,
  RawTexture,
  Constants,
  type Scene,
} from './babylon.ts';

import { baseScale, reclamationMask, isTileWorld, shoreDistance, type WorldProfile } from './world';
import { atmosphereGLSL } from './atmosphere';

const vertex = `precision highp float;
attribute vec3 position;
uniform mat4 world;
uniform mat4 worldViewProjection;
varying vec3 vWorld;
void main(){ vWorld=(world*vec4(position,1.0)).xyz; gl_Position=worldViewProjection*vec4(position,1.0); }`;

const geography = `
uniform float islandScale;
uniform float reclaimedCoast[12];
float island(vec2 p){
  float a=atan(p.y,p.x), n=mod(a/6.28318530718+1.0,1.0)*12.0, growth=0.0;
  for(int i=0;i<12;i++){
    float d=abs(n-float(i)); d=min(d,12.0-d);
    growth+=reclaimedCoast[i]*(1.0+cos(min(d,1.0)*3.14159265359))*.5;
  }
  float harbor=abs(atan(sin(a+1.57079632679),cos(a+1.57079632679)));
  return (27.0+sin(a*3.0+.7)*2.8+sin(a*5.0-.6)*1.9+cos(a+.2)*2.0)*islandScale + growth*24.0*clamp((harbor-.15)/.25,0.0,1.0);
}
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
`;

/** Analytic shallow-water shading: no reflection render targets or texture fetches. */
export function createOcean(scene: Scene, profile: WorldProfile = 'legacy') {
  const material = new ShaderMaterial(
    'caribbean-water',
    scene,
    {
      vertexSource: vertex,
      fragmentSource: `precision highp float;
varying vec3 vWorld;
uniform float time;
uniform vec3 eye;
uniform sampler2D coastline;
uniform vec4 coastWindow;
${atmosphereGLSL}
${geography}
float fbm(vec2 p){
  float v=0.0, a=0.5;
  mat2 rot=mat2(0.80,0.60,-0.60,0.80);
  for(int i=0;i<3;i++){
    v+=a*noise(p);
    p=rot*p*2.03+vec2(1.7,-1.2);
    a*=0.5;
  }
  return v;
}
void main(){
  vec2 p=vWorld.xz;
  float coast=length(p)-island(p);
  vec2 coastUV=(p-coastWindow.xy)/coastWindow.z+.5;
  if(coastWindow.w>.5 && all(greaterThan(coastUV,vec2(.01))) && all(lessThan(coastUV,vec2(.99))))coast=(.5-texture2D(coastline,coastUV).r)*44.0;
  float dist=length(eye.xz-p);
  float detailFade=1.0/(1.0+dist*0.011);
  float shallow=1.0-smoothstep(0.0,6.8,coast);
  float midDepth=smoothstep(0.4,10.5,coast);
  float deep=smoothstep(4.5,28.0,coast);
  float wind=1.0+storm*0.95;

  // Four non-orthogonal organic swells (zero axis-aligned grid artifacts)
  float ph1=dot(p,vec2(.34,.19))-time*0.92;
  float ph2=dot(p,vec2(-.21,.41))-time*1.18;
  float ph3=dot(p,vec2(.52,-.37))+time*0.84;
  float ph4=dot(p,vec2(-.63,-.29))-time*1.45;
  float w1=sin(ph1), w2=sin(ph2), w3=sin(ph3), w4=sin(ph4);
  float swell=w1*.38+w2*.31+w3*.19+w4*.12;

  // Organic domain-warped capillary ripples
  vec2 q=p*.26+vec2(time*.11,-time*.07);
  float rA=fbm(q+vec2(w1,w2)*.22);
  float rB=fbm(q*1.9-vec2(time*.16,time*.12)+rA*.65);
  vec2 grad=vec2(
    cos(ph1)*.34*.032 - cos(ph2)*.21*.026 + cos(ph3)*.52*.016 - cos(ph4)*.63*.011 + (rA-.5)*.055*detailFade,
    cos(ph1)*.19*.032 + cos(ph2)*.41*.026 - cos(ph3)*.37*.016 - cos(ph4)*.29*.011 + (rB-.5)*.055*detailFade
  )*wind;
  vec3 normal=normalize(vec3(-grad.x,1.0,-grad.y));
  vec3 view=normalize(eye-vWorld);
  vec3 celest=daylight>.5 ? sunDirection : -sunDirection;

  // Rich tropical depth palette: crystal aquamarine shallows -> turquoise reef -> sapphire deep
  vec3 sandGlow=vec3(.24,.88,.80);
  vec3 turquoise=vec3(.05,.58,.68);
  vec3 cerulean=vec3(.025,.31,.50);
  vec3 abyss=vec3(.012,.12,.25);
  vec3 water=mix(sandGlow,turquoise,midDepth);
  water=mix(water,cerulean,smoothstep(3.5,16.0,coast));
  water=mix(water,abyss,deep);

  // Subtle subsurface scattering glow on translucent wave crests
  float sss=pow(max(0.0,dot(view,-celest+normal*.6)),3.0)*(.35+shallow*.65)*daylight;
  water+=vec3(.07,.28,.26)*sss*(1.0-storm*.7);
  water+=vec3(.014,.032,.038)*swell*detailFade;

  // Organic refracted shallow-water caustics (no checkerboard grid, fades cleanly with distance)
  vec2 cUV=p*.38+vec2(rA,rB)*.85;
  float c1=abs(fbm(cUV+vec2(time*.14,-time*.09))-.5);
  float c2=abs(fbm(cUV*1.35-vec2(time*.10,time*.15)+c1*.5)-.5);
  float caustic=pow(clamp(1.0-(c1+c2)*1.65,0.0,1.0),3.2);
  water+=vec3(.22,.42,.36)*caustic*shallow*smoothstep(-0.2,1.6,coast)*detailFade*.55;

  // Dual rhythmic shoreline surf waves + lacy organic whitewater foam
  float coastNoise=fbm(p*.42+vec2(time*.08,time*.05));
  float waveA=sin(coast*2.8-time*1.45+coastNoise*3.2);
  float waveB=sin(coast*4.5-time*1.95-coastNoise*2.4+1.5);
  float foamMask=smoothstep(.28,.76,fbm(p*1.15+vec2(time*.18,-time*.11)));
  float surfBand=(smoothstep(.45,.92,waveA)*.75+smoothstep(.58,.95,waveB)*.45)*(1.0-smoothstep(.15,3.2,coast));
  float shoreLip=smoothstep(.55,-.08,coast)*(.55+.45*foamMask);
  float foam=clamp((surfBand*foamMask+shoreLip)*smoothstep(-.35,.22,coast),0.0,1.0);
  // Subtle storm whitecaps on open sea swells
  float whitecap=smoothstep(.58,.92,swell*.5+.5)*foamMask*storm*smoothstep(2.0,9.0,coast)*.45;
  water=mix(water,vec3(.92,.97,.96),clamp(foam*.86+whitecap,0.0,1.0));

  // Day/night/storm tint & physically inspired Fresnel sky reflection
  water*=mix(vec3(.13,.22,.39),vec3(1.0),daylight)*(1.0-storm*.24);
  float fresnel=.03+.97*pow(1.0-max(dot(normal,view),0.0),4.6);
  vec3 reflected=skyLight(reflect(-view,normal));
  vec3 color=mix(water,reflected,clamp(fresnel*(.58+deep*.32),.03,.76));

  // Crisp sun / moon glitter path across wave facets
  vec3 halfVec=normalize(celest+view);
  float tightGlint=pow(max(dot(normal,halfVec),0.0),220.0);
  float broadGlint=pow(max(dot(normal,halfVec),0.0),32.0);
  vec3 glintColor=mix(vec3(.34,.48,.72),mix(vec3(1.,.91,.68),vec3(1.,.64,.36),twilight),daylight);
  color+=glintColor*(tightGlint*.95+broadGlint*.16)*(1.0-storm*.82)*(1.0-foam*.6);

  // Atmospheric horizon blend
  float haze=1.0-exp(-dist*.0017);
  color=mix(color,skyHorizon(normalize(vec3(p-eye.xz,0.015).xzy))*mix(vec3(1.),vec3(.65,.71,.79),storm),haze*.46);
  gl_FragColor=vec4(color,1.0);
}`,
    },
    {
      attributes: ['position'],
      uniforms: [
        'islandScale',
        'reclaimedCoast', 'daylight', 'twilight', 'storm', 'sunDirection',
        'world',
        'worldViewProjection',
        'time',
        'eye', 'coastWindow',
      ],
      samplers:['coastline'],
    },
  );
  material.setFloat('islandScale', baseScale(profile));
  material.setFloats('reclaimedCoast', Array.from({length:12},(_,i)=>(reclamationMask(profile)>>i)&1));
  material.setFloat('daylight', 1);
  material.setFloat('twilight', 0);
  material.setFloat('storm', 0);
  material.setVector3('sunDirection', new Vector3(-.4,1,-.25));
  const mesh = MeshBuilder.CreateGround(
    'ocean',
    { width: 600, height: 600 },
    scene,
  );
  mesh.position.y = -0.3;
  mesh.material = material;
  mesh.isPickable = false;
  const size=128,width=256,data=new Uint8Array(size*size);
  const coastTexture=new RawTexture(data,size,size,Constants.TEXTUREFORMAT_LUMINANCE,scene,false,false,Texture.BILINEAR_SAMPLINGMODE);
  coastTexture.wrapU=coastTexture.wrapV=Texture.CLAMP_ADDRESSMODE;
  material.setTexture('coastline',coastTexture);
  let current:WorldProfile|undefined,centerX=Infinity,centerZ=Infinity;
  const updateCoast=(p:WorldProfile,x=0,z=0)=>{
    if(current===p&&Math.abs(x-centerX)<48&&Math.abs(z-centerZ)<48)return;
    current=p;centerX=Math.round(x/32)*32;centerZ=Math.round(z/32)*32;
    const active=isTileWorld(p)&&p.cells.length>0;
    material.setVector4('coastWindow',new Vector4(centerX,centerZ,width,active?1:0));
    if(!active)return;
    for(let row=0;row<size;row++)for(let col=0;col<size;col++){
      const d=shoreDistance(centerX+(col+.5-size/2)*width/size,centerZ+(row+.5-size/2)*width/size,p);
      data[row*size+col]=Math.round(Math.max(0,Math.min(1,.5+d/16))*255);
    }
    coastTexture.update(data);
  };
  updateCoast(profile);
  const dispose = () => {
    mesh.dispose();
    material.dispose();
    coastTexture.dispose();
  };
  return { mesh, material, updateCoast, dispose };
}

export function createBedrock(scene: Scene, profile: WorldProfile = 'legacy') {
  const material = new ShaderMaterial(
    'bedrock-map',
    scene,
    {
      vertexSource: vertex,
      fragmentSource: `precision highp float;
varying vec3 vWorld;
uniform float time;
uniform sampler2D cavern;
${geography}
float cavernFbm(vec2 p){
  return noise(p)*.6 + noise(p*2.17+vec2(5.2,-3.1))*.28 + noise(p*4.5-vec2(1.9,4.7))*.12;
}
void main(){
  vec2 p=vWorld.xz;
  float edge=length(p)-island(p);
  float usable=1.0-smoothstep(-1.0,.0,edge);
  float grain=cavernFbm(p*.95)*.045+noise(p*3.1)*.025;
  vec2 uv=p/(76.0*islandScale)+.5;
  vec3 painted=texture2D(cavern,clamp(uv,0.0,1.0)).rgb;
  float frame=1.0-smoothstep(34.0,40.0,max(abs(p.x),abs(p.y))/islandScale);
  // Deep carved obsidian-slate cavern floor with subtle warm stone undertone
  vec3 base=mix(vec3(.020,.017,.028),painted*.74,frame)+grain*.22;
  // Thin organic mineral fissures with slow breathing amethyst/amber luminescence
  float warp=cavernFbm(p*.16);
  float crack=1.0-smoothstep(0.0,0.055,abs(cavernFbm(p*.26+vec2(warp*1.8,-warp*1.4))-.5));
  float pulse=.65+.35*sin(time*1.35+p.x*.18-p.y*.14);
  vec3 color=base+mix(vec3(.30,.14,.46),vec3(.48,.28,.16),smoothstep(.45,.75,warp))*crack*usable*pulse*.32;
  // Crisp subtle stone architectural grid
  vec2 g=abs(fract((p+1.0)/2.0)-.5);
  float grid=smoothstep(.478,.496,max(g.x,g.y));
  color+=vec3(.11,.09,.15)*grid*usable*.32;
  // Carved cavern perimeter ledge glow
  float rim=(1.0-smoothstep(.0,.35,abs(edge)))*.55;
  color+=vec3(.24,.16,.34)*rim;
  float vignette=1.0-smoothstep(18.0,52.0,length(p)/islandScale)*.62;
  gl_FragColor=vec4(color*vignette,1.0);
}`,
    },
    {
      attributes: ['position'],
      uniforms: ['islandScale', 'reclaimedCoast', 'world', 'worldViewProjection', 'time'],
      samplers: ['cavern'],
    },
  );
  const texture = new Texture(
    '/art/cavern-v1.png',
    scene,
    false,
    true,
    Texture.TRILINEAR_SAMPLINGMODE,
  );
  texture.wrapU = Texture.CLAMP_ADDRESSMODE;
  texture.wrapV = Texture.CLAMP_ADDRESSMODE;
  material.setTexture('cavern', texture);
  material.setFloat('time', 0);
  material.setFloat('islandScale', baseScale(profile));
  material.setFloats('reclaimedCoast', Array.from({length:12},(_,i)=>(reclamationMask(profile)>>i)&1));
  const mesh = MeshBuilder.CreateGround(
    'underground-bedrock',
    { width: 400, height: 400 },
    scene,
  );
  mesh.position.y = 0.3;
  mesh.material = material;
  mesh.metadata = { terrain: true };
  mesh.setEnabled(false);
  return mesh;
}
