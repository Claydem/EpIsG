'use client';
import {
  AlertTriangle,
  CloudLightning,
  CloudRain,
  FastForward,
  Flame,
  Menu,
  Moon,
  Pause,
  Play,
  Settings,
  Sun,
  Users,
  Wallet,
  Waves,
} from 'lucide-react';
import { L } from '@/lib/game/campaign';
import { daylightAt, isParkDaytime } from '@/lib/game/daylight';
import { getLocale, t } from '@/lib/game/i18n';
import { featureUnlocked, lockedReason, type Feature } from '@/lib/game/progression';
import type { Simulation } from '@/lib/game/simulation';
import { BOAT_LANDING } from '@/lib/game/transport';

function formatMoney(n: number) {
  return `${n < 0 ? '−' : ''}$${Math.abs(Math.round(n)).toLocaleString(getLocale())}`;
}

function phaseCountdown(tick: number) {
  const { phase } = daylightAt(tick);
  const minutesNow = Math.floor(phase * 1440 + 1e-9) % 1440;
  const isDay = isParkDaytime(tick);
  const targetMinutes = isDay ? 20 * 60 : 8 * 60;
  const diff = (targetMinutes - minutesNow + 1440) % 1440;
  const h = Math.floor(diff / 60);
  const m = diff % 60;
  return {
    isDay,
    label: `${String(h).padStart(2, '0')}${L('ч', 'h')} ${String(m).padStart(2, '0')}${L('м', 'm')}`,
  };
}

function AnalogClockDial({ tick }: { tick: number }) {
  const { phase, daylight } = daylightAt(tick);
  // 00:00 at bottom (180deg), 12:00 at top (0deg), clockwise 24h dial
  const handAngle = ((phase - 0.5) * 360 + 360) % 360;
  const isDay = daylight > 0.45;
  return (
    <div className="cmd-clock-dial" aria-hidden="true">
      <svg viewBox="0 0 80 80">
        <defs>
          <radialGradient id="dialFace" cx="50%" cy="45%" r="54%">
            <stop offset="0%" stopColor="#263844" />
            <stop offset="100%" stopColor="#101a21" />
          </radialGradient>
          <linearGradient id="brassRim" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#dfc792" />
            <stop offset="50%" stopColor="#8d784f" />
            <stop offset="100%" stopColor="#cbb27c" />
          </linearGradient>
        </defs>
        <circle cx="40" cy="40" r="38" fill="#0d151b" stroke="url(#brassRim)" strokeWidth="2.5" />
        <circle cx="40" cy="40" r="34" fill="url(#dialFace)" />
        {/* Daytime hemisphere (08:00–20:00) on upper right/top-left arc */}
        <path
          d="M 40 40 L 10.5 57 A 34 34 0 1 1 69.5 57 Z"
          fill="#6ba2b8"
          fillOpacity="0.18"
        />
        {/* Night ritual wedge (20:00–08:00) on lower arc */}
        <path
          d="M 40 40 L 69.5 57 A 34 34 0 0 1 10.5 57 Z"
          fill="#7c56b8"
          fillOpacity="0.28"
        />
        {/* 12 dial ticks */}
        {Array.from({ length: 12 }, (_, i) => {
          const a = (i * 30 * Math.PI) / 180;
          const major = i % 3 === 0;
          const r1 = major ? 27.5 : 29.5;
          const r2 = 33;
          return (
            <line
              key={i}
              x1={40 + Math.sin(a) * r1}
              y1={40 - Math.cos(a) * r1}
              x2={40 + Math.sin(a) * r2}
              y2={40 - Math.cos(a) * r2}
              stroke={major ? '#d9c28e' : '#6c828d'}
              strokeWidth={major ? 1.8 : 1}
              strokeLinecap="round"
            />
          );
        })}
        {/* Sun icon near top & crescent near bottom */}
        <circle cx="40" cy="18" r="3.4" fill={isDay ? '#e8c46a' : '#807052'} opacity={isDay ? 0.95 : 0.45} />
        <path
          d="M 42.5 60.5 A 3.6 3.6 0 1 1 38 56.8 A 2.8 2.8 0 1 0 42.5 60.5 Z"
          fill={!isDay ? '#c7a7ff' : '#675e80'}
          opacity={!isDay ? 0.95 : 0.45}
        />
        {/* Rotating brass 24h hand */}
        <g transform={`rotate(${handAngle} 40 40)`}>
          <line
            x1="40"
            y1="44"
            x2="40"
            y2="13"
            stroke="#e6cf9b"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <polygon points="40,10 37.5,16 42.5,16" fill="#f3dfb0" />
        </g>
        <circle cx="40" cy="40" r="3.2" fill="#d9c28e" stroke="#121d24" strokeWidth="1.2" />
      </svg>
    </div>
  );
}

function CrestEmblem() {
  return (
    // eslint-disable-next-line nextjs/no-img-element -- Local Cycles-baked UI crest.
    <img
      className="cmd-crest-img"
      src="/art/ui/crest-menu.png"
      alt=""
      aria-hidden="true"
    />
  );
}

export function HudTopBar({
  sim,
  speed,
  averageHappiness,
  saving,
  saved,
  guided,
  onSpeed,
  onMenu,
  onOpenWindow,
  onOpenDaily,
}: {
  sim: Simulation;
  speed: number;
  averageHappiness: number;
  saving: boolean;
  saved: string;
  guided: (target: string, extra?: string) => string;
  onSpeed: (v: number) => void;
  onMenu: () => void;
  onOpenWindow: (name: 'budget' | 'club' | 'vip' | 'save') => void;
  onOpenDaily: (tab: 'daily' | 'press' | 'weather') => void;
}) {
  'use no memo';
  const s = sim.state;
  const day = sim.day;
  const unlocked = (f: Feature) => featureUnlocked(s, f);
  const { clock } = daylightAt(s.tick);
  const countdown = phaseCountdown(s.tick);
  const incomingBoat = s.transport.boats.find(
    (boat) => !boat.cancelled && boat.elapsed < BOAT_LANDING,
  );
  const lastDay = s.history[s.history.length - 1];
  const dailyNet =
    s.dayIncome - s.dayCosts !== 0
      ? s.dayIncome - s.dayCosts
      : lastDay
        ? lastDay.income - lastDay.cost
        : 0;
  const cashPct = Math.max(4, Math.min(100, s.cash <= 0 ? 4 : Math.min(100, (Math.log10(Math.max(100, s.cash)) - 2) * 24)));

  const activeVipCount = s.vip.filter((v) => v.status === 'member' || v.status === 'invited').length;
  const followersCount = s.order.followers.length;
  const stars = Math.max(1, Math.min(5, Math.round((averageHappiness / 100) * 5)));

  const nightlyEssence = s.buildings
    .filter((b) => b.kind === 'statue')
    .reduce((n, b) => n + sim.statueYield(b.id), 0);

  const heatVal = Math.round(s.heat);
  const riskTier =
    heatVal >= 65
      ? { cls: 'high', label: L('ВЫСОК.', 'HIGH') }
      : heatVal >= 30
        ? { cls: 'med', label: L('СРЕДН.', 'MED') }
        : { cls: 'low', label: L('НИЗК.', 'LOW') };

  const activeStories = s.challenge.investigations.filter((i) =>
    ['research', 'warning'].includes(i.stage),
  ).length;

  const weather = s.challenge.weather;
  const weatherInfo = !weather
    ? {
        icon: isParkDaytime(s.tick) ? <Sun size={16} /> : <Moon size={16} />,
        title: isParkDaytime(s.tick) ? L('Ясно · 28°C', 'Clear · 28°C') : L('Тихая ночь · 22°C', 'Calm night · 22°C'),
        sea: L('Штиль · 1 балл', 'Calm · Force 1'),
        warn: false,
      }
    : weather.kind === 'heat'
      ? {
          icon: <Flame size={16} />,
          title: weather.stage === 'active' ? L('Жара · 39°C', 'Heatwave · 39°C') : L('Прогноз: жара', 'Forecast: Heat'),
          sea: L('Зной · 2 балла', 'Glassy · Force 2'),
          warn: true,
        }
      : weather.kind === 'flood'
        ? {
            icon: <CloudRain size={16} />,
            title: weather.stage === 'active' ? L('Паводок · 21°C', 'Flood · 21°C') : L('Прогноз: паводок', 'Forecast: Flood'),
            sea: L('Прилив · 5 баллов', 'Surge · Force 5'),
            warn: true,
          }
        : {
            icon: <CloudLightning size={16} />,
            title: weather.stage === 'active' ? L('Шторм · 19°C', 'Storm · 19°C') : L('Прогноз: шторм', 'Forecast: Storm'),
            sea: L('Шторм · 6 баллов', 'Gale · Force 6'),
            warn: true,
          };

  return (
    <header className="cmd-topbar">
      {/* Brand Plate */}
      <div className="cmd-brand-plate">
        <button
          type="button"
          className="cmd-brand-main"
          aria-label="Главное меню"
          title={L('Главное меню [Esc]', 'Main menu [Esc]')}
          onClick={onMenu}
        >
          <CrestEmblem />
          <div className="cmd-brand-text">
            <strong>IMMACULATE ISLAND</strong>
            <small>
              {saving
                ? L('СОХРАНЕНИЕ…', 'SAVING…')
                : saved
                  ? `${L('СОХРАНЕНО', 'SAVED')} ${saved}`
                  : 'OP_BUILD 0.9.4 // RESORT CMD'}
            </small>
          </div>
        </button>
        <div className="cmd-brand-actions">
          <button
            type="button"
            className="cmd-icon-btn"
            aria-label="Главное меню"
            title={L('Меню', 'Menu')}
            onClick={onMenu}
          >
            <Menu size={14} />
          </button>
          <button
            type="button"
            className="cmd-icon-btn"
            aria-label="Сохранения и настройки"
            title={L('Настройки и сохранения', 'Settings and saves')}
            onClick={() => onOpenWindow('save')}
          >
            <Settings size={14} />
          </button>
        </div>
      </div>

      {/* Telemetry Strip */}
      <div className="cmd-telemetry">
        {/* 1. FUNDS */}
        <button
          type="button"
          className="cmd-cell cmd-cell-btn cmd-funds"
          disabled={!unlocked('budget')}
          title={unlocked('budget') ? L('Открыть финансовый отчёт [F]', 'Open finance report [F]') : t(lockedReason(3))}
          onClick={() => onOpenWindow('budget')}
        >
          <div className="cmd-cell-head">
            <Wallet size={14} className="cmd-ico-emerald" />
            <span>{L('БЮДЖЕТ', 'FUNDS')}</span>
          </div>
          <strong className={`cmd-val ${s.cash < 0 ? 'negative' : 'emerald'}`}>
            {formatMoney(s.cash)}
          </strong>
          <div className="cmd-sub-row">
            <span className={dailyNet < 0 ? 'negative' : 'emerald-muted'}>
              {dailyNet >= 0 ? '+' : ''}
              {formatMoney(dailyNet)}/{L('д', 'd')}
            </span>
          </div>
          <div className="cmd-bar">
            <i className={s.cash < 0 ? 'crimson' : 'emerald'} style={{ width: `${cashPct}%` }} />
          </div>
        </button>

        {/* 2. GUESTS */}
        <div className="cmd-cell cmd-guests">
          <div className="cmd-cell-head">
            <Users size={14} className="cmd-ico-slate" />
            <span>
              {incomingBoat
                ? `${L('КАТЕР', 'BOAT')} · ${Math.ceil(BOAT_LANDING - incomingBoat.elapsed)}${L('с', 's')}`
                : L('ГОСТИ', 'GUESTS')}
            </span>
          </div>
          <strong className="cmd-val">
            {s.guests.length} <em className="cmd-val-cap">/ 200</em>
          </strong>
          <div className="cmd-sub-row cmd-guest-meta">
            <span>{L('Дов.', 'Sat.')} {averageHappiness}%</span>
            <span className="cmd-stars" aria-label={`${stars} / 5`}>
              {'★'.repeat(stars)}
              {'☆'.repeat(5 - stars)}
            </span>
            {activeVipCount > 0 && <span className="cmd-tag-brass">VIP {activeVipCount}</span>}
            {unlocked('underground') && followersCount > 0 && (
              <span className="cmd-tag-violet">{L('Орд.', 'Ord.')} {followersCount}</span>
            )}
          </div>
        </div>

        {/* 3. ADRENOCHROME */}
        <button
          type="button"
          className={`cmd-cell cmd-cell-btn cmd-essence ${!unlocked('club') ? 'is-locked' : ''}`}
          disabled={!unlocked('club')}
          title={unlocked('club') ? L('Открыть тайный клуб [O]', 'Open secret club [O]') : t(lockedReason(4))}
          onClick={() => onOpenWindow('club')}
        >
          <div className="cmd-cell-head">
            <svg className="cmd-vial-ico" viewBox="0 0 16 16" aria-hidden="true">
              <path d="M6 1.5h4M7 1.5v3.2L4.2 11a2 2 0 0 0 1.8 2.8h4a2 2 0 0 0 1.8-2.8L9 4.7V1.5" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M5.4 9.5h5.2l.8 1.8a1 1 0 0 1-.9 1.4H5.5a1 1 0 0 1-.9-1.4z" fill="currentColor" opacity="0.55" />
            </svg>
            <span>{L('АДРЕНОХРОМ', 'ADRENOCHROME')}</span>
          </div>
          <strong className="cmd-val violet">{unlocked('club') ? s.essence : '—'}</strong>
          <div className="cmd-sub-row">
            <span className="violet-muted">
              {unlocked('club')
                ? nightlyEssence > 0
                  ? `+${nightlyEssence.toFixed(1)}/${L('н', 'n')}`
                  : L('Тайный клуб', 'Secret club')
                : L('Задание 5', 'Lesson 5')}
            </span>
          </div>
        </button>

        {/* 4. EXPOSURE RISK */}
        <div className="cmd-cell cmd-risk">
          <div className="cmd-cell-head">
            <AlertTriangle size={14} className={`cmd-ico-risk ${riskTier.cls}`} />
            <span>{L('РИСК ОГЛАСКИ', 'EXPOSURE RISK')}</span>
          </div>
          <div className="cmd-risk-val-row">
            <strong className={`cmd-val risk-${riskTier.cls}`}>{heatVal}%</strong>
            <span className={`cmd-risk-badge ${riskTier.cls}`}>[{riskTier.label}]</span>
          </div>
          <div className="cmd-bar">
            <i className={`risk-fill-${riskTier.cls}`} style={{ width: `${Math.max(4, heatVal)}%` }} />
          </div>
          <div className="cmd-sub-row">
            <button
              type="button"
              className="cmd-inline-chip"
              disabled={!s.started}
              onClick={() => onOpenDaily('press')}
            >
              {activeStories > 0
                ? `[${L('Пресса', 'Press')}: ${activeStories}]`
                : `[${L('Пресса', 'Press')}]`}
            </button>
            <span className="cmd-muted-mini">
              {L('Доверие', 'Trust')} {Math.round(s.trust)}
            </span>
          </div>
        </div>

        {/* 5. METEO */}
        <button
          type="button"
          className={`cmd-cell cmd-cell-btn cmd-meteo ${weatherInfo.warn ? 'warn' : ''}`}
          disabled={!s.started}
          title={L('Прогноз погоды и защита берега', 'Weather forecast and coastal defense')}
          onClick={() => onOpenDaily('weather')}
        >
          <div className="cmd-cell-head">
            {weatherInfo.icon}
            <span>{L('МЕТЕО', 'METEO')}</span>
          </div>
          <strong className="cmd-val-sm">{weatherInfo.title}</strong>
          <div className="cmd-sub-row">
            <Waves size={12} className="cmd-ico-sea" />
            <span>{weatherInfo.sea}</span>
          </div>
        </button>
      </div>

      {/* Right Analog Clock + Speed Module */}
      <div className="cmd-clock-module">
        <AnalogClockDial tick={s.tick} />
        <div className="cmd-clock-info">
          <div className="cmd-day-row">
            <strong>
              {L('ДЕНЬ', 'DAY')} {String(day).padStart(2, '0')} · {clock}
            </strong>
          </div>
          <div className={`cmd-phase-row ${countdown.isDay ? 'day' : 'night'}`}>
            {countdown.isDay
              ? L(`20:00 НОЧНАЯ ФАЗА (${countdown.label})`, `20:00 NIGHT PHASE (${countdown.label})`)
              : L(`08:00 ОТКРЫТИЕ (${countdown.label})`, `08:00 REOPEN (${countdown.label})`)}
          </div>
          <div className="cmd-speed-strip">
            <button
              type="button"
              className={!speed ? 'active' : ''}
              aria-label="Пауза"
              title={L('Пауза [Space]', 'Pause [Space]')}
              onClick={() => onSpeed(0)}
            >
              <Pause size={12} />
            </button>
            <button
              type="button"
              className={speed === 1 ? 'active' : ''}
              aria-label={L('Скорость 1', 'Speed 1')}
              title={L('Скорость 1× [1]', 'Speed 1× [1]')}
              onClick={() => onSpeed(1)}
            >
              <Play size={12} />
            </button>
            <button
              type="button"
              className={speed === 2 ? 'active' : ''}
              aria-label={L('Скорость 2', 'Speed 2')}
              title={L('Скорость 2× [2]', 'Speed 2× [2]')}
              onClick={() => onSpeed(2)}
            >
              <FastForward size={12} />
            </button>
            <button
              type="button"
              className={guided('speed', speed === 4 ? 'active' : '')}
              aria-label={L('Скорость 4', 'Speed 4')}
              title={L('Скорость 4× [4]', 'Speed 4× [4]')}
              onClick={() => onSpeed(4)}
            >
              4×
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}


