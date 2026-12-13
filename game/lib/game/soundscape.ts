import { DEFAULT_AUDIO, normalizeAudio, type AudioSettings } from './audio-settings';
import type { Layer } from './content';

export type AudioStatus = 'locked'|'loading'|'playing'|'muted'|'error'|'unsupported';
type Bus = 'music'|'ambience';
export const AUDIO_TRACKS = {
  island:{url:'/audio/island-waltz.ogg',bus:'music'},
  dungeon:{url:'/audio/beneath-the-stone.ogg',bus:'music'},
  shore:{url:'/audio/shore-day.ogg',bus:'ambience'},
  night:{url:'/audio/shore-night.ogg',bus:'ambience'},
  vault:{url:'/audio/vault-air.ogg',bus:'ambience'},
} as const;
type Track = keyof typeof AUDIO_TRACKS;
export function sceneTracks(layer: Layer, night: boolean): Track[] {return layer==='underground'?['dungeon','vault']:['island',night?'night':'shore'];}
type Voice = {source:AudioBufferSourceNode;gain:GainNode;retire?:ReturnType<typeof setTimeout>};

/** Decoded loops run on the audio thread. No per-frame audio work in the simulation. */
export class Soundscape {
  private context?:AudioContext;
  private master?:GainNode;
  private compressor?:DynamicsCompressorNode;
  private buses?:Record<Bus|'effects',GainNode>;
  private buffers = new Map<Track,Promise<AudioBuffer>>();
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
  private lastEffect=-Infinity;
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
  playEffect(kind:'build'|'stone') {
    if(this.disposed||this.hidden||this.silent()||!this.settings.effects)return;
    this.unlock();const ctx=this.context;
    if(!ctx||ctx.state!=='running'||ctx.currentTime-this.lastEffect<.1)return;
    this.lastEffect=ctx.currentTime;
    const length=kind==='stone'?.09:.22,buffer=ctx.createBuffer(1,Math.ceil(ctx.sampleRate*length),ctx.sampleRate),data=buffer.getChannelData(0);
    let value=0;for(let i=0;i<data.length;i++){value=(value+(Math.random()*2-1)*.1)/1.03;data[i]=value*(1-i/data.length);}
    const source=ctx.createBufferSource(),gain=ctx.createGain(),voice={source,gain};
    source.buffer=buffer;gain.gain.value=.22;source.connect(gain);gain.connect(this.buses!.effects);this.effects.add(voice);
    source.onended=()=>{source.disconnect();gain.disconnect();this.effects.delete(voice);};source.start();
  }
  dispose() {
    if(this.disposed)return;this.disposed=true;this.revision++;this.abort.abort();
    this.voices.forEach(voice=>this.stopVoice(voice));this.voices.clear();
    this.effects.forEach(voice=>this.stopVoice(voice));this.effects.clear();this.buffers.clear();
    Object.values(this.buses??{}).forEach(bus=>bus.disconnect());this.master?.disconnect();this.compressor?.disconnect();
    void this.context?.close().catch(()=>{});
  }
}

let active:Soundscape|undefined;
export function installSoundscape(soundscape:Soundscape) {active=soundscape;return ()=>{if(active===soundscape)active=undefined;soundscape.dispose();};}
export function playActionSound(kind:'build'|'stone') {active?.playEffect(kind);}
