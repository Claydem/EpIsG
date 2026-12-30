'use client';
import {
  Briefcase,
  CircleHelp,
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
  UserCheck,
  Users,
  Wallet,
  Waves,
  Zap,
} from 'lucide-react';
import { L } from '@/lib/game/campaign';
import { daylightAt, isParkDaytime } from '@/lib/game/daylight';
import {
  adrenochromeBreakdown,
  budgetBreakdown,
  guestsBreakdown,
  powerStaffBreakdown,
} from '@/lib/game/hud-telemetry';
import { getLocale, t } from '@/lib/game/i18n';
import { featureUnlocked, lockedReason, type Feature } from '@/lib/game/progression';
import type { Simulation } from '@/lib/game/simulation';
import { HudHoverCard, Sparkline7d } from './HudOrnaments';

function formatMoney(n: number) {
  return `${n < 0 ? '−' : ''}$${Math.abs(Math.round(n)).toLocaleString(getLocale())}`;
}

function formatSignedMoney(n: number) {
  const r = Math.round(n);
  if (r === 0) return '$0';
  return `${r > 0 ? '+' : '−'}$${Math.abs(r).toLocaleString(getLocale())}`;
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

function AstrolabeClockHand({ tick }: { tick: number }) {
  const { phase, daylight } = daylightAt(tick);
  const handAngle = ((phase - 0.5) * 360 + 360) % 360;
  const isDay = daylight > 0.45;
  return (
    <svg className="astro-hand-svg" viewBox="0 0 100 100" aria-hidden="true">
      {/* Subtle day/night hemisphere glow ring */}
      <path
        d="M 16 64 A 38 38 0 1 1 84 64"
        fill="none"
        stroke={isDay ? 'rgba(242, 206, 122, 0.52)' : 'rgba(130, 165, 195, 0.22)'}
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <path
        d="M 84 64 A 38 38 0 0 1 16 64"
        fill="none"
        stroke={!isDay ? 'rgba(182, 148, 234, 0.65)' : 'rgba(124, 96, 178, 0.25)'}
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      {/* Rotating brushed brass 24h pointer needle */}
      <g transform={`rotate(${handAngle} 50 50)`}>
        <line
          x1="50"
          y1="56"
          x2="50"
          y2="16"
          stroke="#f6e3b0"
          strokeWidth="2.6"
          strokeLinecap="round"
        />
        <polygon points="50,11 46.8,19 53.2,19" fill="#ffefc6" />
        <circle cx="50" cy="50" r="4.2" fill="#e6c989" stroke="#111d26" strokeWidth="1.4" />
      </g>
    </svg>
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
  onOpenWindow: (
    name: 'budget' | 'club' | 'vip' | 'save' | 'buildings' | 'help',
  ) => void;
  onOpenDaily: (tab: 'daily' | 'press' | 'weather' | 'guests') => void;
}) {
  'use no memo';
  const s = sim.state;
  const day = sim.day;
  const unlocked = (f: Feature) => featureUnlocked(s, f);
  const { clock } = daylightAt(s.tick);
  const countdown = phaseCountdown(s.tick);

  const budget = budgetBreakdown(sim);
  const guests = guestsBreakdown(sim, averageHappiness);
  const adreno = adrenochromeBreakdown(sim);
  const pwStaff = powerStaffBreakdown(sim);

  const starRating = (Math.max(1, Math.min(5, (averageHappiness / 100) * 5))).toFixed(1);
  const weather = s.challenge.weather;
  const weatherInfo = !weather
    ? {
        icon: isParkDaytime(s.tick) ? <Sun size={12} /> : <Moon size={12} />,
        short: isParkDaytime(s.tick) ? L('Ясно 28°C', 'Clear 28°C') : L('Ночь 22°C', 'Night 22°C'),
        sea: L('Штиль · 1 балл', 'Calm · Force 1'),
        effect: L('Идеальная погода для курорта и катеров.', 'Ideal conditions for resort visits and boats.'),
        warn: false,
      }
    : weather.kind === 'heat'
      ? {
          icon: <Flame size={12} />,
          short: weather.stage === 'active' ? L('Жара 39°C', 'Heat 39°C') : L('Прогноз: жара', 'Heat forecast'),
          sea: L('Зной · 2 балла', 'Glassy · Force 2'),
          effect: L('Растёт жажда гостей и нагрузка на напитки.', 'Higher guest thirst and beverage demand.'),
          warn: true,
        }
      : weather.kind === 'flood'
        ? {
            icon: <CloudRain size={12} />,
            short: weather.stage === 'active' ? L('Паводок 21°C', 'Flood 21°C') : L('Прогноз: паводок', 'Flood forecast'),
            sea: L('Прилив · 5 баллов', 'Surge · Force 5'),
            effect: L('Низины затапливаются без дамб и насосов.', 'Lowlands flood without seawalls and pumps.'),
            warn: true,
          }
        : {
            icon: <CloudLightning size={12} />,
            short: weather.stage === 'active' ? L('Шторм 19°C', 'Storm 19°C') : L('Прогноз: шторм', 'Storm forecast'),
            sea: L('Шторм · 6 баллов', 'Gale · Force 6'),
            effect: L('Пляж закрывается, возможен ущерб постройкам.', 'Beach closes; structures risk storm damage.'),
            warn: true,
          };

  const seawallCount = s.buildings.filter((b) => b.kind === 'seawall').length;
  const pumpCount = s.buildings.filter((b) => b.kind === 'pump').length;

  return (
    <header className="cmd-topbar-v2" aria-label={L('Панель управления островом', 'Island telemetry bar')}>
      <div className="cmd-ribbon-shell">
        {/* Left Cycles Filigree Wing Tip */}
        {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D brass filigree */}
        <img
          src="/art/ui/hud-filigree-scroll.webp"
          alt=""
          aria-hidden="true"
          className="ribbon-filigree left"
        />

        {/* LEFT WING: Crest + Budget + Guests */}
        <div className="cmd-wing cmd-wing-left">
          {/* Crest Medallion + Nested Utility Dots (Civ VI curve) */}
          <div className="cmd-crest-cluster">
            <button
              type="button"
              className="cmd-crest-medallion"
              aria-label="Главное меню"
              title={
                saving
                  ? L('Сохранение…', 'Saving…')
                  : saved
                    ? `${L('Главное меню [Esc] · Сохранено', 'Main menu [Esc] · Saved')} ${saved}`
                    : L('Главное меню [Esc]', 'Main menu [Esc]')
              }
              onClick={onMenu}
            >
              {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked UI crest */}
              <img src="/art/ui/crest-menu.png" alt="" aria-hidden="true" />
            </button>
            <div className="cmd-mini-dots">
              <button
                type="button"
                className="cmd-mini-dot"
                aria-label="Главное меню"
                title={L('Меню [Esc]', 'Menu [Esc]')}
                onClick={onMenu}
              >
                <Menu size={11} />
              </button>
              <button
                type="button"
                className="cmd-mini-dot"
                aria-label="Сохранения и настройки"
                title={L('Настройки и сохранения', 'Settings & saves')}
                onClick={() => onOpenWindow('save')}
              >
                <Settings size={11} />
              </button>
              <button
                type="button"
                className="cmd-mini-dot"
                aria-label={L('Постройки и кадры', 'Facilities & staff')}
                title={L('Постройки острова [S]', 'Island buildings [S]')}
                disabled={!s.started}
                onClick={() => onOpenWindow('buildings')}
              >
                <Briefcase size={11} />
              </button>
              <button
                type="button"
                className="cmd-mini-dot"
                aria-label="Управление и правила"
                title={L('Справка и управление', 'Controls & rules')}
                onClick={() => onOpenWindow('help')}
              >
                <CircleHelp size={11} />
              </button>
            </div>
          </div>

          {/* 1. BUDGET (Hover -> Category Breakdown + 7d Sparkline | Click -> Finance) */}
          <HudHoverCard
            placement="bottom"
            align="start"
            popoverClassName="hovercard-budget"
            disabled={!unlocked('budget')}
            trigger={(aria) => (
              <button
                {...aria}
                type="button"
                className={guided('budget', 'cmd-chip cmd-chip-budget')}
                disabled={!unlocked('budget')}
                title={!unlocked('budget') ? t(lockedReason(3)) : undefined}
                onClick={() => onOpenWindow('budget')}
              >
                <span className="cmd-chip-orb emerald">
                  <Wallet size={14} />
                </span>
                <span className="cmd-chip-copy">
                  <small>{L('БЮДЖЕТ', 'FUNDS')}</small>
                  <strong className={budget.cash < 0 ? 'negative' : ''}>
                    {formatMoney(budget.cash)}{' '}
                    <em className={budget.dailyNet >= 0 ? 'delta-pos' : 'delta-neg'}>
                      ({formatSignedMoney(budget.dailyNet)}/{L('д', 'd')})
                    </em>
                  </strong>
                </span>
              </button>
            )}
            content={
              <div className="hc-inner">
                <header className="hc-head">
                  <strong>{L('КАССА ЗА ДЕНЬ', 'DAILY CASHFLOW')}</strong>
                  <span className={budget.dailyNet >= 0 ? 'hc-pos' : 'hc-neg'}>
                    {formatSignedMoney(budget.dailyNet)}/{L('д', 'd')}
                  </span>
                </header>

                <div className="hc-section">
                  <div className="hc-sec-title emerald">{L('Доходы по категориям', 'Revenue by category')}</div>
                  {budget.incomeRows.length > 0 ? (
                    budget.incomeRows.map((row) => (
                      <div key={row.id} className="hc-bar-row">
                        <div className="hc-bar-top">
                          <span>{row.label}</span>
                          <b className="hc-pos">+{formatMoney(row.amount)}</b>
                        </div>
                        <div className="hc-bar-track">
                          <i className="fill-emerald" style={{ width: `${row.ratio * 100}%` }} />
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="hc-empty">{L('Гости ещё не совершали оплат сегодня.', 'No guest revenue recorded yet today.')}</p>
                  )}
                </div>

                <div className="hc-section">
                  <div className="hc-sec-title crimson">{L('Расходы (суточный прогноз)', 'Expenses (daily burn)')}</div>
                  {budget.expenseRows.length > 0 ? (
                    budget.expenseRows.map((row) => (
                      <div key={row.id} className="hc-bar-row">
                        <div className="hc-bar-top">
                          <span>{row.label}</span>
                          <b className="hc-neg">{formatSignedMoney(row.amount)}</b>
                        </div>
                        <div className="hc-bar-track">
                          <i className={`fill-${row.tone ?? 'crimson'}`} style={{ width: `${row.ratio * 100}%` }} />
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="hc-empty">{L('Расходов пока нет.', 'No operating expenses yet.')}</p>
                  )}
                </div>

                <div className="hc-total-row">
                  <span>{L('Итог за сутки', 'Daily net')}:</span>
                  <strong className={budget.dailyNet >= 0 ? 'hc-pos' : 'hc-neg'}>
                    {formatSignedMoney(budget.dailyNet)}/{L('д', 'd')}
                  </strong>
                </div>

                <Sparkline7d points={budget.sparkline} />

                <footer className="hc-foot">
                  {L('Клик — подробный финансовый отчёт [F]', 'Click — full financial ledger [F]')}
                </footer>
              </div>
            }
          />

          <span className="cmd-wing-sep" aria-hidden="true" />

          {/* 2. GUESTS (Hover -> 3 Need Bars, Queues, Variety, VIP | Click -> Guests tab) */}
          <HudHoverCard
            placement="bottom"
            align="center"
            trigger={(aria) => (
              <button
                {...aria}
                type="button"
                className="cmd-chip cmd-chip-guests"
                disabled={!s.started}
                onClick={() => onOpenDaily('guests')}
              >
                <span className="cmd-chip-orb slate">
                  <Users size={14} />
                </span>
                <span className="cmd-chip-copy">
                  <small>
                    {guests.boatEtaSec !== null
                      ? `${L('КАТЕР', 'BOAT')} · ${guests.boatEtaSec}${L('с', 's')}`
                      : L('ГОСТИ', 'GUESTS')}
                  </small>
                  <strong>
                    {guests.count}
                    <em className="cap-muted">/{guests.cap}</em>{' '}
                    <em className="star-rating">★{starRating}</em>
                  </strong>
                </span>
              </button>
            )}
            content={
              <div className="hc-inner">
                <header className="hc-head">
                  <strong>{L('ПУЛЬС КУРОРТА', 'RESORT PULSE')}</strong>
                  <span className="hc-brass">★ {starRating} · {guests.happiness}%</span>
                </header>
                <div className="hc-section">
                  {[
                    { label: L('Питание (голод)', 'Dining'), val: guests.hunger },
                    { label: L('Веселье', 'Entertainment'), val: guests.fun },
                    { label: L('Комфорт', 'Comfort'), val: guests.comfort },
                  ].map((need) => (
                    <div key={need.label} className="hc-bar-row">
                      <div className="hc-bar-top">
                        <span>{need.label}</span>
                        <b>{need.val}%</b>
                      </div>
                      <div className="hc-bar-track">
                        <i
                          className={need.val >= 65 ? 'fill-emerald' : need.val >= 40 ? 'fill-amber' : 'fill-crimson'}
                          style={{ width: `${need.val}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
                <div className="hc-kv-grid">
                  <div>
                    <small>{L('В очередях', 'In queues')}</small>
                    <strong>{guests.queued}{guests.longestQueueSec > 0 ? ` (${guests.longestQueueSec}${L('с', 's')})` : ''}</strong>
                  </div>
                  <div>
                    <small>{L('Видов досуга', 'Variety')}</small>
                    <strong>{guests.variety}</strong>
                  </div>
                  <div>
                    <small>{L('Честный билет', 'Fair ticket')}</small>
                    <strong>${guests.fairTicket} (×{guests.demandMult.toFixed(2)})</strong>
                  </div>
                  <div>
                    <small>{L('VIP на острове', 'Active VIPs')}</small>
                    <strong>{guests.vipMembers}</strong>
                  </div>
                </div>
                <footer className="hc-foot">
                  {L('Клик — отзывы и статистика гостей', 'Click — guest reviews & analytics')}
                </footer>
              </div>
            }
          />
        </div>

        {/* CENTER ANCHOR: Cycles 3D 24h Astrolabe Clock + Meteo Crown + Curved Speed Ring */}
        <div className={`cmd-astrolabe-hub ${weatherInfo.warn ? 'is-warn' : ''}`}>
          <div className="astro-crown">
            <strong>
              {L('ДЕНЬ', 'DAY')} {String(day).padStart(2, '0')} · {clock}
            </strong>
            <span className="astro-crown-sep">·</span>
            <span className={`astro-crown-meteo ${weatherInfo.warn ? 'warn' : ''}`}>
              {weatherInfo.icon} {weatherInfo.short}
            </span>
          </div>

          <HudHoverCard
            placement="bottom"
            align="center"
            trigger={(aria) => (
              <button
                {...aria}
                type="button"
                className="astro-dial-btn"
                aria-label={L('Время, фаза и прогноз погоды', 'Clock, phase and weather forecast')}
                disabled={!s.started}
                onClick={() => onOpenDaily('weather')}
              >
                {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D brass astrolabe bezel */}
                <img
                  src="/art/ui/hud-astrolabe-bezel.webp"
                  alt=""
                  aria-hidden="true"
                  className="astro-bezel-img"
                />
                <AstrolabeClockHand tick={s.tick} />
              </button>
            )}
            content={
              <div className="hc-inner">
                <header className="hc-head">
                  <strong>{L('ХРОНОМЕТР И МЕТЕО', 'CHRONOMETER & METEO')}</strong>
                  <span className={countdown.isDay ? 'hc-brass' : 'hc-violet'}>
                    {countdown.isDay ? L('День', 'Daytime') : L('Ночь', 'Night')}
                  </span>
                </header>
                <div className="hc-kv-grid">
                  <div>
                    <small>{countdown.isDay ? L('До ночи (20:00)', 'Until night (20:00)') : L('До открытия (08:00)', 'Until open (08:00)')}</small>
                    <strong>{countdown.label}</strong>
                  </div>
                  <div>
                    <small>{L('Море', 'Sea state')}</small>
                    <strong><Waves size={11} style={{ display: 'inline', verticalAlign: '-1px' }} /> {weatherInfo.sea}</strong>
                  </div>
                  <div>
                    <small>{L('Береговые дамбы', 'Seawalls')}</small>
                    <strong>{seawallCount}</strong>
                  </div>
                  <div>
                    <small>{L('Насосные станции', 'Pump stations')}</small>
                    <strong>{pumpCount}</strong>
                  </div>
                </div>
                <p className="hc-note">{weatherInfo.effect}</p>
                <footer className="hc-foot">
                  {L('Клик — прогноз погоды и защита берега', 'Click — weather & coastal defense')}
                </footer>
              </div>
            }
          />

          {/* Curved Speed Medallions hugging lower astrolabe bezel */}
          <div className="astro-speed-arc">
            <button
              type="button"
              className={`astro-spd s0 ${!speed ? 'active' : ''}`}
              aria-label="Пауза"
              title={L('Пауза [Space]', 'Pause [Space]')}
              onClick={() => onSpeed(0)}
            >
              <Pause size={10} />
            </button>
            <button
              type="button"
              className={`astro-spd s1 ${speed === 1 ? 'active' : ''}`}
              aria-label={L('Скорость 1', 'Speed 1')}
              title={L('Скорость 1× [1]', 'Speed 1× [1]')}
              onClick={() => onSpeed(1)}
            >
              <Play size={10} />
            </button>
            <button
              type="button"
              className={`astro-spd s2 ${speed === 2 ? 'active' : ''}`}
              aria-label={L('Скорость 2', 'Speed 2')}
              title={L('Скорость 2× [2]', 'Speed 2× [2]')}
              onClick={() => onSpeed(2)}
            >
              <FastForward size={10} />
            </button>
            <button
              type="button"
              className={guided('speed', `astro-spd s3 ${speed === 4 ? 'active' : ''}`)}
              aria-label={L('Скорость 4', 'Speed 4')}
              title={L('Скорость 4× [4]', 'Speed 4× [4]')}
              onClick={() => onSpeed(4)}
            >
              4×
            </button>
          </div>
        </div>

        {/* RIGHT WING: Adrenochrome + Power Grid + Staff */}
        <div className="cmd-wing cmd-wing-right">
          {/* 3. ADRENOCHROME (Hover -> Statue yields & Order followers | Click -> Secret Club) */}
          <HudHoverCard
            placement="bottom"
            align="center"
            disabled={!unlocked('club')}
            trigger={(aria) => (
              <button
                {...aria}
                type="button"
                className={`cmd-chip cmd-chip-essence ${!unlocked('club') ? 'is-locked' : ''}`}
                disabled={!unlocked('club')}
                title={!unlocked('club') ? t(lockedReason(4)) : undefined}
                onClick={() => onOpenWindow('club')}
              >
                <span className="cmd-chip-orb violet">
                  <svg className="cmd-vial-ico" viewBox="0 0 16 16" aria-hidden="true">
                    <path d="M8 1.5L13 6.2 8 14.5 3 6.2z" fill="currentColor" opacity="0.28" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
                    <path d="M8 1.5v13M3 6.2h10" stroke="currentColor" strokeWidth="1" opacity="0.65" />
                  </svg>
                </span>
                <span className="cmd-chip-copy">
                  <small>{L('АДРЕНОХРОМ', 'ADRENOCHROME')}</small>
                  <strong className="violet">
                    {unlocked('club') ? adreno.stock : '—'}{' '}
                    {unlocked('club') && adreno.nightlyTotal > 0 && (
                      <em className="delta-violet">(+{adreno.nightlyTotal}/{L('н', 'n')})</em>
                    )}
                  </strong>
                </span>
              </button>
            )}
            content={
              <div className="hc-inner">
                <header className="hc-head">
                  <strong>{L('ЭКОНОМИКА ОРДЕНА', 'ORDER YIELD')}</strong>
                  <span className="hc-violet">+{adreno.nightlyTotal}/{L('ночь', 'night')}</span>
                </header>
                {adreno.statues.length > 0 ? (
                  <div className="hc-section">
                    {adreno.statues.map((st) => (
                      <div key={st.id} className="hc-line-item">
                        <span>
                          {st.godLabel} ({st.followers}/{st.cap})
                        </span>
                        <b className={st.active ? 'hc-violet' : 'hc-muted'}>
                          {st.active ? `+${st.yieldNight}/${L('н', 'n')}` : L('Откл.', 'Off')}
                        </b>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="hc-empty">{L('Постройте статую в подземелье для пассивного выхода.', 'Build an underground statue for nightly yield.')}</p>
                )}
                <div className="hc-kv-grid">
                  <div>
                    <small>{L('Последователи', 'Followers')}</small>
                    <strong>{adreno.followersTotal} ({L('служат', 'worship')}: {adreno.worshipping})</strong>
                  </div>
                  <div>
                    <small>{L('Лояльность', 'Loyalty')}</small>
                    <strong>{adreno.loyalty}/100{adreno.tired > 0 ? ` · ${L('устали', 'tired')}: ${adreno.tired}` : ''}</strong>
                  </div>
                </div>
                <footer className="hc-foot">
                  {L('Клик — открыть тайный клуб [O]', 'Click — open Secret Club [O]')}
                </footer>
              </div>
            }
          />

          <span className="cmd-wing-sep" aria-hidden="true" />

          {/* 4. POWER GRID (Elevated from newspaper footer!) */}
          <HudHoverCard
            placement="bottom"
            align="end"
            trigger={(aria) => (
              <button
                {...aria}
                type="button"
                className={`cmd-chip cmd-chip-compact ${pwStaff.powerUsed > pwStaff.powerCap ? 'is-danger' : ''}`}
                disabled={!s.started}
                onClick={() => onOpenWindow('buildings')}
              >
                <span className="cmd-chip-orb amber">
                  <Zap size={13} />
                </span>
                <span className="cmd-chip-copy">
                  <small>{L('СЕТЬ', 'GRID')}</small>
                  <strong>
                    {pwStaff.powerUsed}/{pwStaff.powerCap}
                  </strong>
                </span>
              </button>
            )}
            content={
              <div className="hc-inner">
                <header className="hc-head">
                  <strong>{L('ЭНЕРГОСЕТЬ ОСТРОВА', 'ISLAND POWER GRID')}</strong>
                  <span className={pwStaff.powerUsed > pwStaff.powerCap ? 'hc-neg' : 'hc-brass'}>
                    {pwStaff.powerUsed} / {pwStaff.powerCap} ⚡
                  </span>
                </header>
                <div className="hc-bar-track" style={{ marginBottom: 8 }}>
                  <i
                    className={pwStaff.powerUsed > pwStaff.powerCap ? 'fill-crimson' : pwStaff.powerPct > 85 ? 'fill-amber' : 'fill-emerald'}
                    style={{ width: `${pwStaff.powerPct}%` }}
                  />
                </div>
                <div className="hc-line-item">
                  <span>{L('Генераторы на острове', 'Power generators')}</span>
                  <b>{pwStaff.generators}</b>
                </div>
                {pwStaff.powerGroups.map((g) => (
                  <div key={g.label} className="hc-line-item">
                    <span>{g.label}</span>
                    <b>−{g.used} ⚡</b>
                  </div>
                ))}
                <footer className="hc-foot">
                  {L('Клик — каталог построек острова [S]', 'Click — island facilities directory [S]')}
                </footer>
              </div>
            }
          />

          <span className="cmd-wing-sep" aria-hidden="true" />

          {/* 5. STAFF (Elevated from newspaper footer!) */}
          <HudHoverCard
            placement="bottom"
            align="end"
            trigger={(aria) => (
              <button
                {...aria}
                type="button"
                className={`cmd-chip cmd-chip-compact ${pwStaff.staffNeeded > pwStaff.staffTotal ? 'is-danger' : ''}`}
                disabled={!unlocked('budget')}
                onClick={() => onOpenWindow('budget')}
              >
                <span className="cmd-chip-orb brass">
                  <UserCheck size={13} />
                </span>
                <span className="cmd-chip-copy">
                  <small>{L('ШТАТ', 'STAFF')}</small>
                  <strong>{pwStaff.staffTotal}</strong>
                </span>
              </button>
            )}
            content={
              <div className="hc-inner">
                <header className="hc-head">
                  <strong>{L('КАДРЫ И ЗАРПЛАТА', 'WORKFORCE & PAYROLL')}</strong>
                  <span className={pwStaff.staffNeeded > pwStaff.staffTotal ? 'hc-neg' : 'hc-pos'}>
                    {pwStaff.staffNeeded}/{pwStaff.staffTotal}
                  </span>
                </header>
                <div className="hc-kv-grid">
                  <div>
                    <small>{L('Занято / Максимум', 'Assigned / Cap')}</small>
                    <strong>{pwStaff.staffNeeded} / {pwStaff.staffMax}</strong>
                  </div>
                  <div>
                    <small>{L('Ставка за чел.', 'Wage / head')}</small>
                    <strong>${pwStaff.wagePerStaff}/{L('д', 'd')}</strong>
                  </div>
                  <div>
                    <small>{L('Фонд оплаты / день', 'Daily payroll')}</small>
                    <strong className="hc-neg">−{formatMoney(pwStaff.dailyPayroll)}</strong>
                  </div>
                  <div>
                    <small>{L('Дом персонала', 'Staff quarters')}</small>
                    <strong>{pwStaff.hasStaffHouse ? L('−25% активен', '−25% active') : L('Нет', 'None')}</strong>
                  </div>
                </div>
                <footer className="hc-foot">
                  {L('Клик — нанять сотрудников в Финансах [F]', 'Click — hire staff in Finance [F]')}
                </footer>
              </div>
            }
          />
        </div>

        {/* Right Cycles Filigree Wing Tip */}
        {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D brass filigree */}
        <img
          src="/art/ui/hud-filigree-scroll.webp"
          alt=""
          aria-hidden="true"
          className="ribbon-filigree right"
        />
      </div>
    </header>
  );
}
