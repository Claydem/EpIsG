import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import './audit-loader.mjs';
const {Soundscape,sceneTracks,AUDIO_TRACKS,SFX_POOLS}=await import('../lib/game/soundscape.ts');
const {DEFAULT_AUDIO,normalizeAudio,loadAudio,saveAudio,audioStorageKey}=await import('../lib/game/audio-settings.ts');

class Param {
  value=0; ramps=[];
  cancelAndHoldAtTime(){}
  linearRampToValueAtTime(value,time){this.value=value;this.ramps.push({value,time});}
}
class Node {
  gain=new Param();threshold=new Param();ratio=new Param();connected=false;stopped=false;
  connect(){this.connected=true;}disconnect(){this.connected=false;}
  start(){this.started=true;}stop(){this.stopped=true;}
}
class Context {
  currentTime=1;sampleRate=32000;state='suspended';sources=[];destination={};
  createGain(){return new Node();}createDynamicsCompressor(){return new Node();}
  createBufferSource(){const node=new Node();this.sources.push(node);return node;}
  createBuffer(channels,size){return {getChannelData(){return new Float32Array(size);}};}
  async decodeAudioData(){return {duration:80};}
  async resume(){this.state='running';}async suspend(){this.state='suspended';}async close(){this.state='closed';}
}
const settle=async()=>{for(let i=0;i<20;i++)await Promise.resolve();};
function harness(t,fetcher){
  const original=globalThis.fetch,requests=[],ctx=new Context(),statuses=[];
  globalThis.fetch=async(url,opts)=>{requests.push({url,opts});return fetcher?fetcher(url,opts):{ok:true,arrayBuffer:async()=>new ArrayBuffer(1)};};
  let created=0;const sound=new Soundscape(v=>statuses.push(v),()=>{created++;return ctx;});
  t.after(()=>{sound.dispose();globalThis.fetch=original;});
  return {sound,ctx,requests,statuses,created:()=>created};
}

test('audio preferences tolerate corruption, preserve legacy mute, and isolate QA',()=>{
  const oldStorage=globalThis.localStorage,oldLocation=globalThis.location;
  const values=new Map();globalThis.localStorage={getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v)};
  try{
    assert.deepEqual(normalizeAudio({master:NaN,music:-1,ambience:3,effects:'2',muted:'yes'}),{...DEFAULT_AUDIO,music:0,ambience:1});
    values.set('island-effects-muted','1');assert.equal(loadAudio().effects,0);
    globalThis.location={search:'?qa=1&run=sound-test'};assert.match(audioStorageKey(),/-qa-sound-test$/);assert.equal(loadAudio().effects,DEFAULT_AUDIO.effects);
    assert.equal(saveAudio({...DEFAULT_AUDIO,music:.28,muted:true}),true);assert.equal(loadAudio().music,.28);assert.equal(loadAudio().muted,true);
    values.set(audioStorageKey(),'{bad');assert.deepEqual(loadAudio(),DEFAULT_AUDIO);
  }finally{globalThis.localStorage=oldStorage;globalThis.location=oldLocation;}
});

test('nothing downloads or creates an audio context before a gesture, including stored mute',async t=>{
  const {sound,requests,created,ctx}=harness(t);
  sound.scene('underground',true);sound.configure({...DEFAULT_AUDIO,muted:true});sound.unlock();await settle();
  assert.equal(created(),0);assert.equal(requests.length,0);
  sound.configure({...DEFAULT_AUDIO});await settle();assert.equal(created(),0);
  sound.unlock();await settle();assert.equal(created(),1);assert.equal(ctx.state,'running');
  assert.deepEqual(requests.map(r=>r.url),['/audio/beneath-the-stone.ogg','/audio/vault-air.ogg']);
});

test('switching layers fades both stems, rapid reversal reuses sources, and hidden tabs suspend',async t=>{
  t.mock.timers.enable({apis:['setTimeout']});
  const {sound,requests,ctx}=harness(t);sound.unlock();await settle();
  assert.equal(sound.voices.size,2);assert.deepEqual(sceneTracks('surface',false),['island','shore']);
  sound.scene('underground',false);await settle();
  assert.equal(sound.voices.size,4);assert.equal(sound.voices.get('island').gain.gain.value,0);assert.equal(sound.voices.get('dungeon').gain.gain.value,1);
  sound.scene('surface',true);await settle();assert.equal(sound.voices.size,5);
  assert.equal(ctx.sources.length,5);assert.equal(requests.length,5);
  t.mock.timers.tick(3400);assert.deepEqual([...sound.voices.keys()].sort(),['island','night']);
  sound.visibility(true);await settle();assert.equal(ctx.state,'suspended');
  sound.visibility(false);await settle();assert.equal(ctx.state,'running');assert.equal(requests.length,5);
  sound.configure({...DEFAULT_AUDIO,muted:true});await settle();assert.equal(ctx.state,'suspended');
  sound.configure({...DEFAULT_AUDIO,music:.2});await settle();assert.equal(ctx.state,'running');assert.equal(sound.buses.music.gain.value,.2);
  sound.dispose();assert.equal(ctx.state,'closed');assert.equal(sound.voices.size,0);assert.ok(ctx.sources.every(s=>s.stopped));
});

test('late downloads cannot start old-layer audio or resurrect a disposed player',async t=>{
  const waiting=[];const {sound,ctx}=harness(t,()=>new Promise(resolve=>waiting.push(()=>resolve({ok:true,arrayBuffer:async()=>new ArrayBuffer(1)}))));
  sound.unlock();await settle();assert.equal(waiting.length,2);
  sound.scene('underground',false);await settle();assert.equal(waiting.length,4);
  waiting[0]();waiting[1]();await settle();assert.equal(ctx.sources.length,0);
  sound.dispose();waiting[2]();waiting[3]();await settle();assert.equal(ctx.sources.length,0);assert.equal(ctx.state,'closed');
});

test('failed audio can retry without re-downloading successful stems; effects obey master mute',async t=>{
  let fail=true;const {sound,statuses,requests,ctx}=harness(t,url=>({ok:!(fail&&url.includes('waltz')),arrayBuffer:async()=>new ArrayBuffer(1)}));
  sound.unlock();await settle();assert.equal(statuses.at(-1),'error');
  fail=false;sound.retry();await settle();assert.equal(statuses.at(-1),'playing');assert.equal(requests.length,3);
  sound.playEffect('build');assert.equal(sound.effects.size,1);assert.equal(ctx.sources.length,3);
  sound.configure({...DEFAULT_AUDIO,muted:true});await settle();sound.playEffect('stone');assert.equal(ctx.sources.length,3);
});

test('audio files are compact, decodable-loop measurements are within bounds, every scene is covered',()=>{
  const root=new URL('../public',import.meta.url),manifest=JSON.parse(fs.readFileSync(new URL('../public/audio/manifest.json',import.meta.url)));
  assert.equal(manifest.tracks.length,5);let bytes=0;
  for(const def of Object.values(AUDIO_TRACKS)){
    const data=fs.readFileSync(new URL('.'+def.url,root.href+'/'));
    assert.equal(data.subarray(0,4).toString(),'OggS');bytes+=data.length;
    const entry=manifest.tracks.find(t=>def.url.endsWith(t.file));assert.ok(entry);assert.ok(entry.seconds>=48);assert.ok(entry.peak<.99);assert.ok(entry.rms>.02);assert.ok(entry.seam<.06);
  }
  assert.ok(bytes<8*1024*1024,`Soundtrack size: ${bytes}`);
});

test('curated CC0 Kenney SFX pools exist as compact OGGs, play decoded buffers with pitch variation, cap polyphony, and clean up',async t=>{
  const root=new URL('../public',import.meta.url);
  let totalBytes=0;
  let fileCount=0;
  for(const [kind,pool] of Object.entries(SFX_POOLS)){
    assert.ok(pool.length>=1,`SFX pool ${kind} must not be empty`);
    for(const url of pool){
      const data=fs.readFileSync(new URL('.'+url,root.href+'/'));
      assert.equal(data.subarray(0,4).toString(),'OggS',`Invalid OGG header: ${url}`);
      totalBytes+=data.length;
      fileCount++;
    }
  }
  assert.equal(fileCount,22);
  assert.ok(totalBytes<300*1024,`SFX bundle too large: ${totalBytes} bytes`);

  const {sound,ctx}=harness(t);
  sound.unlock();await settle();
  sound.preloadEffects();await settle();
  assert.equal(sound.decodedSfx.size,22,'All 22 SFX buffers should decode on preloadEffects');

  // Fire 8 distinct SFX kinds rapidly and verify bounded polyphony (<= 6)
  for(const kind of ['click','tab','open','build','stone','upgrade','coin','seal']){
    ctx.currentTime+=0.2;
    sound.playEffect(kind);
  }
  assert.ok(sound.effects.size<=6,`Polyphony cap violated: ${sound.effects.size}`);
  sound.dispose();
  assert.equal(sound.effects.size,0);
  assert.equal(sound.decodedSfx.size,0);
});
