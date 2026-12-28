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
uniform float linearOutput;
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
  if(coastWindow.w>.5 && all(greaterThan(coastUV,vec2(.01))) && all(lessThan(coastUV,vec2(.99))))coast=(.5-texture2D(coastline,coastUV).r)*16.0;
  float dist=length(eye.xz-p);
  float detailFade=1.0/(1.0+dist*0.0095);
  float shallow=1.0-smoothstep(0.0,7.2,coast);
  float midDepth=smoothstep(0.35,9.5,coast);
  float deep=smoothstep(4.2,24.0,coast);
  float wind=1.0+storm*0.95;

  // Four non-orthogonal organic Mediterranean swells (zero axis-aligned grid artifacts)
  float ph1=dot(p,vec2(.36,.21))-time*0.95;
  float ph2=dot(p,vec2(-.23,.43))-time*1.22;
  float ph3=dot(p,vec2(.54,-.39))+time*0.86;
  float ph4=dot(p,vec2(-.66,-.31))-time*1.48;
  float w1=sin(ph1), w2=sin(ph2), w3=sin(ph3), w4=sin(ph4);
  float swell=w1*.38+w2*.31+w3*.19+w4*.12;

  // Crisp sunlit wind-driven wave ripples visible even at overview zoom
  vec2 q=p*.29+vec2(time*.12,-time*.08);
  float rA=fbm(q+vec2(w1,w2)*.24);
  float rB=fbm(q*2.15-vec2(time*.17,time*.13)+rA*.65);
  vec2 grad=vec2(
    cos(ph1)*.36*.046 - cos(ph2)*.23*.038 + cos(ph3)*.54*.024 - cos(ph4)*.66*.016 + (rA-.5)*.082*detailFade,
    cos(ph1)*.21*.046 + cos(ph2)*.43*.038 - cos(ph3)*.39*.024 - cos(ph4)*.31*.016 + (rB-.5)*.082*detailFade
  )*wind;
  vec3 normal=normalize(vec3(-grad.x,1.0,-grad.y));
  vec3 view=normalize(eye-vWorld);
  vec3 celest=daylight>.5 ? sunDirection : -sunDirection;

  // Natural Mediterranean coastal water palette (replaces neon cyan halo with realistic turquoise-jade -> sapphire)
  vec3 sandGlow=vec3(.20,.64,.62);
  vec3 turquoise=vec3(.07,.44,.54);
  vec3 cerulean=vec3(.042,.26,.43);
  vec3 abyss=vec3(.024,.14,.28);
  vec3 water=mix(sandGlow,turquoise,midDepth);
  water=mix(water,cerulean,smoothstep(3.2,13.5,coast));
  water=mix(water,abyss,deep);

  // Translucent emerald-turquoise subsurface scattering on backlit coastal crests
  float sss=pow(max(0.0,dot(view,-celest+normal*.65)),2.8)*(.32+shallow*.68)*daylight;
  water+=vec3(.05,.24,.23)*sss*(1.0-storm*.7);
  water+=vec3(.022,.042,.050)*swell*(0.45+0.55*detailFade);

  // Subtle refracted sandy-bottom caustics inside shallow coves
  vec2 cUV=p*.38+vec2(rA,rB)*.85;
  float c1=abs(fbm(cUV+vec2(time*.14,-time*.09))-.5);
  float c2=abs(fbm(cUV*1.35-vec2(time*.10,time*.15)+c1*.5)-.5);
  float caustic=pow(clamp(1.0-(c1+c2)*1.65,0.0,1.0),3.0);
  water+=vec3(.20,.36,.32)*caustic*shallow*smoothstep(-0.1,1.8,coast)*detailFade*.48;

  // Multi-layered lacy Mediterranean coastal surf & shoreline whitewater foam collar
  float coastNoise=fbm(p*.44+vec2(time*.08,time*.05));
  float waveA=sin(coast*2.4-time*1.35+coastNoise*3.4);
  float waveB=sin(coast*4.2-time*1.85-coastNoise*2.6+1.4);
  float foamMask=smoothstep(.24,.74,fbm(p*1.12+vec2(time*.16,-time*.10)));
  float surfBand=(smoothstep(.38,.90,waveA)*.82+smoothstep(.52,.94,waveB)*.50)*(1.0-smoothstep(.20,3.8,coast));
  float shoreLip=smoothstep(.92,-.08,coast)*(.62+.38*foamMask);
  float foam=clamp((surfBand*foamMask+shoreLip)*smoothstep(-.32,.18,coast),0.0,1.0);
  // Subtle wind whitecaps on open Mediterranean swells
  float whitecap=smoothstep(.56,.90,swell*.5+.5)*foamMask*(0.16+storm*0.52)*smoothstep(2.4,9.5,coast);
  water=mix(water,vec3(.92,.95,.93),clamp(foam*.88+whitecap,0.0,1.0));

  // Day/night/storm tint, drifting cumulus cloud shadows & physically inspired Fresnel sky reflection
  vec2 cDrift=p*0.017+vec2(time*0.014,time*0.0085);
  float cField=fbm(cDrift+vec2(fbm(cDrift*1.6)*0.55,-0.35));
  float cMask=smoothstep(0.52-storm*0.16,0.80-storm*0.12,cField);
  float cDim=mix(1.0,1.0-(0.18+storm*0.14)*daylight,cMask);
  water*=mix(vec3(.13,.22,.39),vec3(1.0),daylight)*(1.0-storm*.24)*cDim;
  float fresnel=.04+.96*pow(1.0-max(dot(normal,view),0.0),4.2);
  vec3 reflected=skyLight(reflect(-view,normal));
  vec3 color=mix(water,reflected,clamp(fresnel*(.54+deep*.34),.04,.74));

  // Crisp Mediterranean sun / moon wave-ridge sparkle (softened under passing clouds)
  vec3 halfVec=normalize(celest+view);
  float tightGlint=pow(max(dot(normal,halfVec),0.0),160.0);
  float broadGlint=pow(max(dot(normal,halfVec),0.0),28.0);
  vec3 glintColor=mix(vec3(.34,.48,.72),mix(vec3(1.,.93,.74),vec3(1.,.64,.36),twilight),daylight);
  color+=glintColor*(tightGlint*.92+broadGlint*.22)*(1.0-storm*.78)*(1.0-foam*.55)*(1.0-cMask*0.65);

  // Subtle nocturnal coastal lantern & resort warm shimmer rippling near the island shoreline
  float nightAmt=1.0-smoothstep(0.08,0.55,daylight);
  if(nightAmt>0.01){
    float nearShore=exp(-max(0.0,coast)*0.28)*smoothstep(-0.3,0.4,coast);
    float rippleStreak=pow(clamp(0.5+0.5*sin(p.x*1.65+p.y*1.25+time*2.1+rA*4.2),0.0,1.0),4.5);
    float shoreWarm=nearShore*(0.24+0.76*rippleStreak)*nightAmt*(1.0-foam*0.65);
    color+=vec3(1.0,0.68,0.28)*shoreWarm*0.28;
  }

  // Atmospheric horizon blend
  float haze=1.0-exp(-dist*.0017);
  color=mix(color,skyHorizon(normalize(vec3(p-eye.xz,0.015).xzy))*mix(vec3(1.),vec3(.65,.71,.79),storm),haze*.46);
  if(linearOutput>0.5)color=pow(max(color,vec3(0.0)),vec3(2.2));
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
        'eye', 'coastWindow', 'linearOutput',
      ],
      samplers:['coastline'],
    },
  );
  material.setFloat('islandScale', baseScale(profile));
  material.setFloats('reclaimedCoast', Array.from({length:12},(_,i)=>(reclamationMask(profile)>>i)&1));
  material.setFloat('daylight', 1);
  material.setFloat('twilight', 0);
  material.setFloat('storm', 0);
  material.setFloat('linearOutput', 0);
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
uniform vec3 lightPos;
uniform float linearOutput;
uniform sampler2D floorAlbedo;
uniform sampler2D floorNormal;
uniform sampler2D floorRoughness;
uniform sampler2D rockAlbedo;
${geography}
float cavernFbm(vec2 p){
  return noise(p)*.56 + noise(p*2.13+vec2(5.2,-3.1))*.28 + noise(p*4.4-vec2(1.9,4.7))*.16;
}
void main(){
  vec2 p=vWorld.xz;
  float edge=length(p)-island(p);
  float usable=1.0-smoothstep(-1.1,0.15,edge);
  float rimBand=smoothstep(-1.6,0.0,edge)*(1.0-smoothstep(0.1,2.4,edge));
  float abyssMask=smoothstep(0.55,2.6,edge);

  // Seamless world-space Cycles-baked basalt flagstone PBR sampling
  vec2 tileUv=p/5.6;
  vec2 macroUv=p/13.5+vec2(0.37,-0.21);
  vec3 slabAlb=texture2D(floorAlbedo,tileUv).rgb;
  vec3 rockAlb=texture2D(rockAlbedo,p/7.2).rgb;
  vec3 nTex=texture2D(floorNormal,tileUv).xyz*2.0-1.0;
  float roughSample=texture2D(floorRoughness,tileUv).r;

  // Macro non-repeating dampness & obsidian tonal variation across the cavern
  float macro=cavernFbm(p*0.095);
  float puddle=smoothstep(0.58,0.82,cavernFbm(p*0.14+vec2(macro*1.6,-macro*1.2)));
  vec3 stoneBase=mix(slabAlb*0.86,slabAlb*1.12,macro);
  // Darken & gloss damp subterranean puddle patches
  stoneBase*=mix(1.0,0.68,puddle*0.75);
  float rough=mix(roughSample,0.16,puddle*0.82);

  // Per-pixel tangent-space normal lighting driven by dynamic sanctuary lightPos
  vec3 N=normalize(vec3(nTex.x*1.25,max(0.35,nTex.z),nTex.y*1.25));
  vec3 toLight=lightPos-vec3(p.x,0.3,p.y);
  float distL=length(toLight);
  vec3 L=toLight/max(0.001,distL);
  float atten=1.0/(1.0+distL*distL*0.00115);
  float diff=max(0.0,dot(N,L));

  // Soft Blinn-Phong specular glint on chiseled edges & damp subterranean puddles
  vec3 V=normalize(vec3(0.0,0.86,-0.51));
  vec3 H=normalize(L+V);
  float shininess=mix(56.0,10.0,clamp(rough,0.0,1.0));
  float spec=pow(max(0.0,dot(N,H)),shininess)*mix(0.42,0.06,clamp(rough,0.0,1.0));

  vec3 ambientCol=vec3(0.19,0.16,0.26);
  vec3 keyCol=vec3(0.84,0.72,1.00)*(0.78+0.22*sin(time*1.6));
  vec3 warmBounce=vec3(0.46,0.26,0.18)*max(0.0,dot(N,normalize(vec3(-0.35,0.62,0.55))))*0.26;
  vec3 litFloor=stoneBase*(ambientCol+keyCol*diff*atten*1.45+warmBounce)+keyCol*spec*atten;

  // Subtle fractured basalt ledge rock around the cavern cliff perimeter
  vec3 rimLit=rockAlb*(ambientCol*0.85+keyCol*atten*0.85);
  vec3 floorCol=mix(rimLit,litFloor,usable);

  // Subtle arcane mineral/amethyst veins pulsing softly deep inside stone joints
  float warp=cavernFbm(p*0.17);
  float fissure=1.0-smoothstep(0.0,0.042,abs(cavernFbm(p*0.28+vec2(warp*1.7,-warp*1.4))-0.5));
  float mortarMask=smoothstep(0.42,0.18,dot(slabAlb,vec3(0.333)));
  float pulse=0.62+0.38*sin(time*1.4+p.x*0.16-p.y*0.13);
  vec3 veinCol=mix(vec3(0.42,0.16,0.72),vec3(0.18,0.54,0.68),smoothstep(0.42,0.72,warp));
  floorCol+=veinCol*fissure*(0.45+0.55*mortarMask)*usable*pulse*0.36;

  // Refined architectural stone placement grid lines inside usable area
  vec2 g=abs(fract((p+1.0)/2.0)-0.5);
  float grid=smoothstep(0.482,0.497,max(g.x,g.y));
  floorCol+=vec3(0.11,0.09,0.16)*grid*usable*0.28;

  // Carved cavern perimeter stone rim highlight
  floorCol+=vec3(0.24,0.17,0.36)*rimBand*0.32;

  // Deep shimmering abyssal subterranean water surrounding the outer cavern cliff rim
  vec2 wp=p*0.24;
  float w1=sin(dot(wp,vec2(1.4,0.9))-time*0.75);
  float w2=sin(dot(wp,vec2(-0.9,1.6))+time*0.62);
  float ripple=cavernFbm(wp*1.5+vec2(w1,w2)*0.22+vec2(time*0.08,-time*0.06));
  float caustic=pow(clamp(ripple,0.0,1.0),2.6);
  float shoreFoam=exp(-max(0.0,edge-0.4)*1.35)*(0.45+0.55*sin(edge*6.0-time*1.8+w1));
  vec3 abyssCol=mix(vec3(0.022,0.036,0.064),vec3(0.055,0.125,0.185),caustic*0.92);
  abyssCol+=vec3(0.16,0.38,0.54)*shoreFoam*0.62;
  abyssCol+=vec3(0.22,0.14,0.38)*caustic*0.34*atten;

  vec3 color=mix(floorCol,abyssCol,abyssMask);
  // Preserve clear vision across the entire cavern while softly misting the outer abyss
  float vignette=1.0-smoothstep(28.0,64.0,length(p)/islandScale)*0.62;
  vec3 outCol=color*vignette;
  if(linearOutput>0.5)outCol=pow(max(outCol,vec3(0.0)),vec3(2.2));
  gl_FragColor=vec4(outCol,1.0);
}`,
    },
    {
      attributes: ['position'],
      uniforms: ['islandScale', 'reclaimedCoast', 'world', 'worldViewProjection', 'time', 'lightPos', 'linearOutput'],
      samplers: ['floorAlbedo', 'floorNormal', 'floorRoughness', 'rockAlbedo'],
    },
  );

  const loadTile = (url: string) => {
    const t = new Texture(url, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
    t.wrapU = Texture.WRAP_ADDRESSMODE;
    t.wrapV = Texture.WRAP_ADDRESSMODE;
    t.anisotropicFilteringLevel = 4;
    return t;
  };
  material.setTexture('floorAlbedo', loadTile('/art/underground/cavern-floor-albedo.webp'));
  material.setTexture('floorNormal', loadTile('/art/underground/cavern-floor-normal.webp'));
  material.setTexture('floorRoughness', loadTile('/art/underground/cavern-floor-roughness.webp'));
  material.setTexture('rockAlbedo', loadTile('/art/underground/cavern-rock-albedo.webp'));
  material.setFloat('time', 0);
  material.setFloat('linearOutput', 0);
  material.setVector3('lightPos', new Vector3(0, 14, 0));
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
