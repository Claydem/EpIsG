import { L } from '@/lib/game/campaign';
import { DEFAULT_AUDIO, type AudioSettings } from '@/lib/game/audio-settings';
import type { AudioStatus } from '@/lib/game/soundscape';

export type SoundSettingsProps = {value:AudioSettings;onChange:(value:AudioSettings)=>void;status:AudioStatus;storageError:boolean;onListen:()=>void};
export function SoundSettings({value,onChange,status,storageError,onListen}:SoundSettingsProps) {
  const labels={master:L('Общая громкость','Master volume'),music:L('Музыка','Music'),ambience:L('Природа и окружение','Nature and ambience'),effects:L('Звуки действий','Action sounds')};
  return <div className="sound-settings">
    <p>{L('На острове — музыка, прибой и природа. Под землёй — хор, низкие струны и эхо каменных залов.','Above ground: music, surf and nature. Below: choir, low strings and the echo of stone halls.')}</p>
    <label className="sound-mute"><span>{L('Без звука','Mute all sound')}</span><input type="checkbox" checked={value.muted} onChange={e=>onChange({...value,muted:e.target.checked})}/></label>
    {(Object.keys(labels) as (keyof typeof labels)[]).map(key=><label className="sound-slider" key={key}><span>{labels[key]}</span><output>{Math.round(value[key]*100)}%</output><input type="range" min="0" max="100" step="1" aria-label={labels[key]} value={Math.round(value[key]*100)} onChange={e=>onChange({...value,[key]:Number(e.target.value)/100})}/></label>)}
    {status==='locked' && <button className="secondary" onClick={onListen}>{L('Включить звук','Enable audio')}</button>}
    {status==='loading' && <output>{L('Загружается звуковое окружение…','Loading soundscape…')}</output>}
    {status==='error' && <div><output>{L('Не удалось загрузить фон.','Could not load background audio.')}</output> <button className="secondary" onClick={onListen}>{L('Повторить','Retry')}</button></div>}
    {status==='unsupported' && <output>{L('Звук недоступен в этом браузере.','Audio is unavailable in this browser.')}</output>}
    <small>{L('Громкость сохраняется на этом устройстве. В скрытой вкладке звук приостанавливается.','Volume is saved on this device. Audio pauses when the tab is hidden.')}</small>
    {storageError && <p role="alert">{L('Громкость изменена, но браузер не разрешил сохранить настройки.','Volume changed, but the browser could not save your settings.')}</p>}
    <button className="secondary" onClick={()=>onChange({...DEFAULT_AUDIO})}>{L('Вернуть стандартные','Restore defaults')}</button>
  </div>;
}
