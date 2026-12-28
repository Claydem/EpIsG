import { useEffect, useRef, useState } from 'react';
import { DEFAULT_AUDIO, loadAudio, saveAudio, normalizeAudio, audioStorageKey, type AudioSettings } from '@/lib/game/audio-settings';
import { Soundscape, installSoundscape, type AudioStatus } from '@/lib/game/soundscape';
import type { Layer } from '@/lib/game/content';

export function useSoundscape(layer:Layer,night:boolean,quiet:boolean) {
  const sound=useRef<Soundscape|null>(null);
  const [value,setValue]=useState<AudioSettings>({...DEFAULT_AUDIO});
  const [status,setStatus]=useState<AudioStatus>('locked');
  const [storageError,setStorageError]=useState(false);
  useEffect(()=>{
    const player=new Soundscape(setStatus),uninstall=installSoundscape(player);sound.current=player;
    const stored=loadAudio();
    // eslint-disable-next-line react/react-compiler -- Browser preferences load after hydration so server and client markup agree.
    setValue(stored);player.configure(stored);
    player.visibility(document.hidden);
    const gesture=(event:Event)=>{if(event.isTrusted){player.unlock();player.preloadEffects();}};
    const visible=()=>player.visibility(document.hidden);
    const hide=()=>player.visibility(true);
    const storage=(event:StorageEvent)=>{if(event.key===audioStorageKey()||event.key===null){const next=loadAudio();setValue(next);player.configure(next);}};
    window.addEventListener('pointerdown',gesture,true);window.addEventListener('keydown',gesture,true);
    document.addEventListener('visibilitychange',visible);window.addEventListener('pagehide',hide);window.addEventListener('pageshow',visible);window.addEventListener('storage',storage);
    return ()=>{window.removeEventListener('pointerdown',gesture,true);window.removeEventListener('keydown',gesture,true);document.removeEventListener('visibilitychange',visible);window.removeEventListener('pagehide',hide);window.removeEventListener('pageshow',visible);window.removeEventListener('storage',storage);uninstall();sound.current=null;};
  },[]);
  useEffect(()=>{sound.current?.scene(layer,night,quiet);},[layer,night,quiet]);
  const onChange=(next:AudioSettings)=>{const normalized=normalizeAudio(next);setValue(normalized);setStorageError(!saveAudio(normalized));sound.current?.configure(normalized);sound.current?.unlock();};
  return {value,onChange,status,storageError,onListen:()=>sound.current?.retry()};
}
