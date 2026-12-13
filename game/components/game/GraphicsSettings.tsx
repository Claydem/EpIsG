import { L } from '@/lib/game/campaign';
import { DEFAULT_GRAPHICS, GRAPHICS_PRESETS, graphicsPreset, type GraphicsSettings as Settings, type GraphicsPreset } from '@/lib/game/graphics';

export function GraphicsSettings({value, onChange, storageError = false}: {
  value: Settings; onChange: (next: Settings) => void; storageError?: boolean;
}) {
  const preset = graphicsPreset(value);
  const names = {low: L('Низкое', 'Low'), medium: L('Среднее', 'Medium'), high: L('Высокое', 'High')};
  return <div className="graphics-settings">
    <p>{L('Изменения применяются сразу. Настройки сохраняются на этом устройстве для всех островов.', 'Changes apply immediately. Settings are stored on this device for all islands.')}</p>
    <div className="graphics-presets" aria-label={L('Качество графики', 'Graphics quality')}>
      {(Object.keys(GRAPHICS_PRESETS) as GraphicsPreset[]).map(id => <button key={id} aria-pressed={preset === id}
        className={preset === id ? 'selected' : ''} onClick={() => onChange({...GRAPHICS_PRESETS[id]})}>{names[id]}</button>)}
    </div>
    <p className="fine-print">{preset === 'custom' ? L('Свой профиль', 'Custom profile') :
      preset === 'low' ? L('Меньше нагрузка: без теней и свечения, разрешение 75%.', 'Lower load: no shadows or glow, 75% resolution.') :
      preset === 'medium' ? L('Полное разрешение и умеренная детализация теней.', 'Full resolution with medium shadow detail.') :
      L('Полное разрешение, мягкие тени и все эффекты.', 'Full resolution, soft shadows and all effects.')}</p>
    <label>{L('Разрешение 3D-сцены', '3D render resolution')}
      <select value={value.resolution} onChange={e => onChange({...value, resolution: Number(e.target.value) as Settings['resolution']})}>
        <option value="0.5">50%</option><option value="0.75">75%</option><option value="1">100%</option>
      </select>
    </label>
    <small>{L('Влияет только на остров. Текст и интерфейс сохраняют чёткость.', 'Affects only the island. Text and interface remain sharp.')}</small>
    <label>{L('Тени', 'Shadows')}
      <select value={value.shadows} onChange={e => onChange({...value, shadows: e.target.value as Settings['shadows']})}>
        <option value="off">{L('Выключены', 'Off')}</option><option value="medium">{L('Средние · 1024', 'Medium · 1024')}</option><option value="high">{L('Высокие · 2048', 'High · 2048')}</option>
      </select>
    </label>
    <label className="graphics-toggle"><span>{L('Сглаживание краёв', 'Edge smoothing')}</span>
      <input type="checkbox" checked={value.antialiasing} onChange={e => onChange({...value, antialiasing: e.target.checked})}/>
    </label>
    <label className="graphics-toggle"><span>{L('Свечение в подземелье', 'Dungeon glow')}</span>
      <input type="checkbox" checked={value.glow} onChange={e => onChange({...value, glow: e.target.checked})}/>
    </label>
    <label>{L('Ограничение кадров', 'Frame rate limit')}
      <select value={value.fpsLimit} onChange={e => onChange({...value, fpsLimit: Number(e.target.value) as Settings['fpsLimit']})}>
        <option value="30">30 FPS</option><option value="60">60 FPS</option><option value="0">{L('Без ограничения', 'Unlimited')}</option>
      </select>
    </label>
    <small>{L('Ограничение кадров не меняет скорость суток, посетителей или дохода.', 'The frame limit does not change time, visitors or income.')}</small>
    {storageError && <p role="alert">{L('Параметры применены, но браузер не позволил их сохранить. После перезапуска они могут сброситься.', 'Settings were applied, but the browser could not save them. They may reset after a restart.')}</p>}
    <button className="secondary graphics-reset" onClick={() => onChange({...DEFAULT_GRAPHICS})}>{L('Вернуть стандартные', 'Restore defaults')}</button>
  </div>;
}
