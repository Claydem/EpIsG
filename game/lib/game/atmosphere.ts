import { Mesh, MeshBuilder, ShaderMaterial, Vector3, type Scene } from './babylon.ts';

/** Shared by sky and ocean so the reflected horizon follows the same weather and clock. */
export const atmosphereGLSL = `
uniform float daylight;
uniform float twilight;
uniform float storm;
uniform vec3 sunDirection;
float skyHash(vec2 p){return fract(sin(dot(p,vec2(41.37,289.13)))*45758.5453);}
float skyNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(skyHash(i),skyHash(i+vec2(1.,0.)),f.x),mix(skyHash(i+vec2(0.,1.)),skyHash(i+vec2(1.,1.)),f.x),f.y);}
vec3 skyHorizon(vec3 d){
  vec3 horizon=mix(vec3(.042,.068,.13),vec3(.68,.88,.93),daylight);
  float sunward=pow(max(dot(normalize(vec3(d.x,.05,d.z)),normalize(vec3(sunDirection.x,.05,sunDirection.z))),0.),2.6);
  vec3 sunset=mix(vec3(.78,.36,.24),vec3(1.,.58,.28),sunward);
  return mix(horizon,sunset,twilight*(.42+sunward*.58));
}
vec3 skyLight(vec3 ray){
  vec3 d=normalize(ray);
  float h=clamp(d.y,0.,1.);
  vec3 horizon=skyHorizon(d);
  vec3 zenith=mix(vec3(.009,.022,.062),vec3(.11,.42,.74),daylight);
  vec3 color=mix(horizon,zenith,pow(h,.48));
  // Multi-octave Caribbean trade-wind clouds with lit rims
  vec2 uv=d.xz/(.20+max(d.y,0.))*2.0+vec2(time*.0032,time*.0012);
  float n=skyNoise(uv)*.56+skyNoise(uv*2.13+vec2(3.1,-1.7))*.29+skyNoise(uv*4.31-vec2(time*.002,2.4))*.15;
  float cloud=smoothstep(.50-storm*.15,.74-storm*.12,n)*smoothstep(.02,.20,h);
  float sunDot=dot(d,sunDirection);
  float silverLining=pow(max(sunDot,0.),6.)*.28;
  vec3 cloudBase=mix(vec3(.07,.09,.15),vec3(.95,.95,.90),daylight);
  cloudBase=mix(cloudBase,vec3(1.,.68,.46),twilight*.75);
  cloudBase+=vec3(1.,.90,.70)*silverLining*daylight*(1.-storm*.7);
  cloudBase=mix(cloudBase,vec3(.24,.29,.35),storm*.72);
  color=mix(color,cloudBase,cloud*.88);
  // Angular discs, not bright point specks. Ocean reflections use these same bodies.
  float sunDisc=smoothstep(cos(.025),cos(.021),sunDot);
  float sunHalo=pow(max(sunDot,0.),36.)*.22+pow(max(sunDot,0.),8.)*.07;
  color+=mix(vec3(1.,.87,.58),vec3(1.,.58,.28),twilight)*(sunDisc+sunHalo)*daylight*(1.-cloud*.92)*(1.-storm*.85)*smoothstep(-.03,.02,d.y);
  vec3 moonDir=-sunDirection;
  vec3 moonRight=normalize(cross(moonDir,vec3(0.,0.,1.)));
  vec3 moonUp=normalize(cross(moonRight,moonDir));
  vec2 lunar=vec2(dot(d,moonRight),dot(d,moonUp))/.031;
  float disc=(1.-smoothstep(.94,1.,length(lunar)))*step(.99,dot(d,moonDir));
  float moonHalo=pow(max(dot(d,moonDir),0.),42.)*.16;
  float seas=smoothstep(.38,.72,skyNoise(lunar*4.+vec2(9.,13.)));
  float craters=(1.-smoothstep(.13,.18,length(lunar-vec2(-.3,.25))))*.18;
  craters+=(1.-smoothstep(.19,.25,length(lunar-vec2(.3,-.28))))*.16;
  craters+=(1.-smoothstep(.08,.12,length(lunar-vec2(-.15,-.5))))*.12;
  vec3 moonColor=vec3(.78,.84,.94)*(1.-seas*.22-craters);
  float moonVis=(1.-daylight)*(1.-cloud*.92)*(1.-storm*.85)*smoothstep(-.03,.02,d.y);
  color+=vec3(.45,.58,.78)*moonHalo*moonVis;
  color=mix(color,moonColor,disc*moonVis);
  vec2 stars=d.xz/(.12+max(d.y,0.))*95.;
  float sh=skyHash(floor(stars));
  float twinkle=.72+.28*sin(time*(2.2+sh*4.5)+sh*62.8);
  float star=smoothstep(.995,1.,sh)*(1.-smoothstep(.025,.15,length(fract(stars)-.5)))*twinkle;
  color+=mix(vec3(.68,.78,1.),vec3(1.,.90,.74),fract(sh*31.7))*star*(1.-daylight)*smoothstep(.03,.28,h)*(1.-cloud)*(1.-storm);
  return mix(color,color*vec3(.64,.71,.79),storm);
}`;

export function createAtmosphere(scene: Scene) {
  const material=new ShaderMaterial('island-atmosphere',scene,{
    vertexSource:`precision highp float; attribute vec3 position; uniform mat4 worldViewProjection; varying vec3 vDirection; void main(){vDirection=position; gl_Position=worldViewProjection*vec4(position,1.);}`,
    fragmentSource:`precision highp float; varying vec3 vDirection; uniform float time; uniform float linearOutput; ${atmosphereGLSL} void main(){vec3 c=skyLight(vDirection); if(linearOutput>0.5)c=pow(max(c,vec3(0.0)),vec3(2.2)); gl_FragColor=vec4(c,1.);}`,
  },{attributes:['position'],uniforms:['worldViewProjection','daylight','twilight','storm','sunDirection','time','linearOutput']});
  material.disableDepthWrite=true;
  material.setFloat('daylight',1);material.setFloat('twilight',0);material.setFloat('storm',0);material.setFloat('time',0);material.setFloat('linearOutput',0);
  material.setVector3('sunDirection',new Vector3(-.4,1,-.25).normalize());
  const mesh=MeshBuilder.CreateSphere('atmosphere-dome',{diameter:1400,segments:24,sideOrientation:Mesh.BACKSIDE},scene);
  mesh.material=material;mesh.infiniteDistance=true;mesh.isPickable=false;mesh.alwaysSelectAsActiveMesh=true;
  return {mesh,material};
}
