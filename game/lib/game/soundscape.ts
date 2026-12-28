import { DEFAULT_AUDIO, normalizeAudio, type AudioSettings } from './audio-settings';
import type { Layer } from './content';

export type AudioStatus = 'locked'|'loading'|'playing'|'muted'|'error'|'unsupported';
export type ActionSoundKind =
  | 'build'
  | 'stone'
  | 'click'
  | 'tab'
  | 'open'
  | 'close'
  | 'upgrade'
  | 'coin'
  | 'paper'
  | 'seal'
  | 'demolish'
  | 'error';

type Bus = 'music'|'ambience';
export const AUDIO_TRACKS = {
  island:{url:'/audio/island-waltz.ogg',bus:'music'},
  dungeon:{url:'/audio/beneath-the-stone.ogg',bus:'music'},
  shore:{url:'/audio/shore-day.ogg',bus:'ambience'},
  night:{url:'/audio/shore-night.ogg',bus:'ambience'},
  vault:{url:'/audio/vault-air.ogg',bus:'ambience'},
} as const;

export const SFX_POOLS: Record<ActionSoundKind, readonly string[]> = {
  build: ['/audio/sfx/build-1.ogg', '/audio/sfx/build-2.ogg', '/audio/sfx/build-3.ogg'],
  stone: ['/audio/sfx/stone-1.ogg', '/audio/sfx/stone-2.ogg'],
  click: ['/audio/sfx/click-1.ogg', '/audio/sfx/click-2.ogg', '/audio/sfx/click-3.ogg'],
  tab: ['/audio/sfx/tab-1.ogg', '/audio/sfx/tab-2.ogg'],
  open: ['/audio/sfx/open-1.ogg'],
  close: ['/audio/sfx/close-1.ogg'],
  upgrade: ['/audio/sfx/upgrade-1.ogg', '/audio/sfx/upgrade-2.ogg'],
  coin: ['/audio/sfx/coin-1.ogg', '/audio/sfx/coin-2.ogg'],
  paper: ['/audio/sfx/paper-1.ogg'],
  seal: ['/audio/sfx/seal-1.ogg', '/audio/sfx/seal-2.ogg'],
  demolish: ['/audio/sfx/demolish-1.ogg'],
  error: ['/audio/sfx/error-1.ogg', '/audio/sfx/error-2.ogg'],
};

const SFX_SPEC: Record<ActionSoundKind, { gain: number; pitch: number; cooldown: number }> = {
  build: { gain: 0.34, pitch: 0.06, cooldown: 0.09 },
  stone: { gain: 0.36, pitch: 0.06, cooldown: 0.09 },
  click: { gain: 0.24, pitch: 0.05, cooldown: 0.045 },
  tab: { gain: 0.24, pitch: 0.04, cooldown: 0.05 },
  open: { gain: 0.26, pitch: 0.03, cooldown: 0.08 },
  close: { gain: 0.24, pitch: 0.03, cooldown: 0.08 },
  upgrade: { gain: 0.36, pitch: 0.03, cooldown: 0.12 },
  coin: { gain: 0.30, pitch: 0.05, cooldown: 0.08 },
  paper: { gain: 0.30, pitch: 0.04, cooldown: 0.12 },
  seal: { gain: 0.34, pitch: 0.03, cooldown: 0.12 },
  demolish: { gain: 0.32, pitch: 0.05, cooldown: 0.10 },
  error: { gain: 0.26, pitch: 0.03, cooldown: 0.12 },
};

const MAX_CONCURRENT_SFX = 6;

type Track = keyof typeof AUDIO_TRACKS;
export function sceneTracks(layer: Layer, night: boolean): Track[] {return layer==='underground'?['dungeon','vault']:['island',night?'night':'shore'];}
type Voice = {source:AudioBufferSourceNode;gain:GainNode;retire?:ReturnType<typeof setTimeout>};

/** Decoded loops and curated CC0 SFX run on the audio thread. No per-frame audio work in the simulation. */
export class Soundscape {
  private context?:AudioContext;
  private master?:GainNode;
  private compressor?:DynamicsCompressorNode;
  private buses?:Record<Bus|'effects',GainNode>;
  private buffers = new Map<Track,Promise<AudioBuffer>>();
  private sfxPending = new Map<string,Promise<AudioBuffer>>();
  private decodedSfx = new Map<string,AudioBuffer>();
  private lastSfxIndex = new Map<ActionSoundKind,number>();
  private lastEffectByKind = new Map<ActionSoundKind,number>();
  private preloadedEffects = false;
  private voices = new Map<Track,Voice>();
  private effects = new Set<Voice>();
  private abort = new AbortController();
  private settings:AudioSettings = {...DEFAULT_AUDIO};
  private layer:Layer='surface';
  private night=false;
  private quiet=false;
  private hidden=false;
  private unlocked=false;
  private disposed=false;
  private revision=0;
  private status:AudioStatus='locked';

  constructor(private notify:(status:AudioStatus)=>void=()=>{}, private createContext=()=>new AudioContext({sampleRate:32000})) {}
  private report(value:AudioStatus) {if(this.status!==value){this.status=value;this.notify(value);}}
  private silent() {return this.settings.muted||this.settings.master===0;}
  private fade(param:AudioParam,value:number,seconds=.2) {
    const now=this.context!.currentTime;
    if(typeof param.cancelAndHoldAtTime==='function')param.cancelAndHoldAtTime(now);
    else {const current=param.value;param.cancelScheduledValues(now);param.setValueAtTime(current,now);}
    param.linearRampToValueAtTime(value,now+seconds);
  }
  private graph() {
    if(this.context)return;
    const ctx=this.createContext();this.context=ctx;
    this.master=ctx.createGain();this.master.gain.value=0;
    this.compressor=ctx.createDynamicsCompressor();this.compressor.threshold.value=-10;this.compressor.ratio.value=4;
    this.master.connect(this.compressor);this.compressor.connect(ctx.destination);
    this.buses={music:ctx.createGain(),ambience:ctx.createGain(),effects:ctx.createGain()};
    Object.values(this.buses).forEach(bus=>bus.connect(this.master!));
  }
  configure(value:AudioSettings) {
    if(this.disposed)return;
    this.settings=normalizeAudio(value);
    this.applyMix();void this.reconcile();
  }
  scene(layer:Layer,night:boolean,quiet=false) {
    if(this.layer===layer&&this.night===night&&this.quiet===quiet)return;
    this.layer=layer;this.night=night;this.quiet=quiet;
    this.applyMix();void this.reconcile();
  }
  private applyMix() {
    if(!this.context||!this.master||!this.buses)return;
    this.fade(this.master.gain,this.silent()?0:this.settings.master);
    this.fade(this.buses.music.gain,this.settings.music*(this.quiet?.55:1),.8);
    this.fade(this.buses.ambience.gain,this.settings.ambience*(this.quiet?.7:1),.8);
    this.fade(this.buses.effects.gain,this.settings.effects);
  }
  /** Call directly by a trusted pointer/key handler, before any await. */
  unlock() {
    if(this.disposed||this.hidden||this.silent())return;
    try {
      this.graph();
      const first=!this.unlocked;this.unlocked=true;
      void this.context!.resume().then(()=>{if(first||this.status==='locked')void this.reconcile();}).catch(()=>this.report('locked'));
      this.applyMix();
    }catch{this.report('unsupported');}
  }
  retry() {this.unlock();void this.reconcile();}
  visibility(hidden:boolean) {
    this.hidden=hidden;
    if(hidden){this.revision++;void this.context?.suspend().catch(()=>{});}
    else void this.reconcile();
  }
  private buffer(id:Track) {
    let pending=this.buffers.get(id);
    if(!pending){
      pending=fetch(AUDIO_TRACKS[id].url,{signal:this.abort.signal}).then(response=>{
        if(!response.ok)throw Error('Audio download failed');return response.arrayBuffer();
      }).then(data=>{if(this.disposed)throw Error('Audio disposed');return this.context!.decodeAudioData(data);}).catch(error=>{this.buffers.delete(id);throw error;});
      this.buffers.set(id,pending);
    }
    return pending;
  }
  private loadEffectBuffer(url:string) {
    if(this.disposed||!this.context||this.decodedSfx.has(url))return Promise.resolve(this.decodedSfx.get(url));
    let pending=this.sfxPending.get(url);
    if(!pending){
      pending=fetch(url,{signal:this.abort.signal}).then(response=>{
        if(!response.ok)throw Error('SFX download failed');
        return response.arrayBuffer();
      }).then(data=>{
        if(this.disposed||!this.context)throw Error('Audio disposed');
        return this.context.decodeAudioData(data);
      }).then(buf=>{
        if(!this.disposed)this.decodedSfx.set(url,buf);
        return buf;
      }).catch(error=>{
        this.sfxPending.delete(url);
        throw error;
      });
      this.sfxPending.set(url,pending);
    }
    return pending;
  }
  /** Lazily warm the curated CC0 SFX pool after a trusted user gesture (~110 KB total). */
  preloadEffects() {
    if(this.disposed||this.preloadedEffects||this.silent()||!this.settings.effects||!this.context)return;
    this.preloadedEffects=true;
    for(const pool of Object.values(SFX_POOLS)){
      for(const url of pool)void this.loadEffectBuffer(url).catch(()=>{});
    }
  }
  private async reconcile() {
    const rev=++this.revision;
    if(this.disposed||this.hidden)return;
    if(this.silent()) {this.report('muted');await this.context?.suspend().catch(()=>{});return;}
    if(!this.unlocked||!this.context){this.report('locked');return;}
    try {
      await this.context.resume();
      if(rev!==this.revision||this.hidden||this.disposed)return;
      const wanted=sceneTracks(this.layer,this.night).filter(id=>this.settings[AUDIO_TRACKS[id].bus]>0);
      if(wanted.some(id=>!this.voices.has(id)))this.report('loading');
      const loaded=await Promise.all(wanted.map(async id=>({id,buffer:await this.buffer(id)})));
      if(rev!==this.revision||this.hidden||this.disposed||this.silent())return;
      for(const {id,buffer} of loaded){
        let voice=this.voices.get(id);
        if(!voice){
          const source=this.context.createBufferSource(),gain=this.context.createGain();
          source.buffer=buffer;source.loop=true;source.connect(gain);gain.gain.value=0;
          gain.connect(this.buses![AUDIO_TRACKS[id].bus]);
          voice={source,gain};this.voices.set(id,voice);
          source.start(0,this.context.currentTime%buffer.duration);
        }
        clearTimeout(voice.retire);voice.retire=undefined;this.fade(voice.gain.gain,1,3.2);
      }
      for(const [id,voice] of this.voices){
        if(wanted.includes(id)||voice.retire)continue;
        this.fade(voice.gain.gain,0,3.2);
        voice.retire=setTimeout(()=>{this.stopVoice(voice);this.voices.delete(id);},3300);
      }
      this.report('playing');
    }catch {if(!this.disposed&&rev===this.revision)this.report('error');}
  }
  private stopVoice(voice:Voice) {clearTimeout(voice.retire);try{voice.source.stop();}catch{/* Already ended. */}voice.source.disconnect();voice.gain.disconnect();}
  private pickEffectUrl(kind:ActionSoundKind):string {
    const pool=SFX_POOLS[kind];
    if(pool.length<=1)return pool[0];
    const prev=this.lastSfxIndex.get(kind)??-1;
    let idx=Math.floor(Math.random()*pool.length);
    if(idx===prev)idx=(idx+1)%pool.length;
    this.lastSfxIndex.set(kind,idx);
    return pool[idx];
  }
  private fallbackBuffer(ctx:AudioContext,kind:ActionSoundKind):AudioBuffer {
    const length=kind==='stone'||kind==='click'||kind==='tab'?.08:.18;
    const buffer=ctx.createBuffer(1,Math.ceil(ctx.sampleRate*length),ctx.sampleRate);
    const data=buffer.getChannelData(0);
    let value=0;
    for(let i=0;i<data.length;i++){
      value=(value+(Math.random()*2-1)*.1)/1.03;
      data[i]=value*(1-i/data.length);
    }
    return buffer;
  }
  playEffect(kind:ActionSoundKind) {
    if(this.disposed||this.hidden||this.silent()||!this.settings.effects)return;
    this.unlock();const ctx=this.context;
    const spec=SFX_SPEC[kind];
    if(!ctx||ctx.state!=='running')return;
    const prevTime=this.lastEffectByKind.get(kind)??-Infinity;
    if(ctx.currentTime-prevTime<spec.cooldown)return;
    this.lastEffectByKind.set(kind,ctx.currentTime);

    // Enforce bounded polyphony so rapid clicks never clip or accumulate voices
    if(this.effects.size>=MAX_CONCURRENT_SFX){
      const oldest=this.effects.values().next().value;
      if(oldest){this.stopVoice(oldest);this.effects.delete(oldest);}
    }

    const url=this.pickEffectUrl(kind);
    const decoded=this.decodedSfx.get(url);
    if(!decoded)void this.loadEffectBuffer(url).catch(()=>{});

    const source=ctx.createBufferSource(),gain=ctx.createGain(),voice={source,gain};
    source.buffer=decoded??this.fallbackBuffer(ctx,kind);
    if(source.playbackRate){
      source.playbackRate.value=1+(Math.random()*2-1)*spec.pitch;
    }
    const gainJitter=1+(Math.random()*2-1)*0.08;
    gain.gain.value=(decoded?spec.gain:0.22)*gainJitter;
    source.connect(gain);gain.connect(this.buses!.effects);this.effects.add(voice);
    source.onended=()=>{source.disconnect();gain.disconnect();this.effects.delete(voice);};
    source.start();
  }
  dispose() {
    if(this.disposed)return;this.disposed=true;this.revision++;this.abort.abort();
    this.voices.forEach(voice=>this.stopVoice(voice));this.voices.clear();
    this.effects.forEach(voice=>this.stopVoice(voice));this.effects.clear();
    this.buffers.clear();this.sfxPending.clear();this.decodedSfx.clear();
    Object.values(this.buses??{}).forEach(bus=>bus.disconnect());this.master?.disconnect();this.compressor?.disconnect();
    void this.context?.close().catch(()=>{});
  }
}

let active:Soundscape|undefined;
export function installSoundscape(soundscape:Soundscape) {active=soundscape;return ()=>{if(active===soundscape)active=undefined;soundscape.dispose();};}
export function playActionSound(kind:ActionSoundKind) {active?.playEffect(kind);}
