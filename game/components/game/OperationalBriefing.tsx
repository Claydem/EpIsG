'use client';
import { useState, type RefObject } from 'react';
import { ArrowRight, Check, ExternalLink, Newspaper, Zap } from 'lucide-react';
import { isCampaign, L } from '@/lib/game/campaign';
import { getLanguage, t } from '@/lib/game/i18n';
import type { Simulation } from '@/lib/game/simulation';
import { DistrictProjects } from './DistrictProjects';
import { MentorPortrait } from './MentorDialogue';

type BriefingTab = 'press' | 'directives' | 'logs';

export function OperationalBriefing({
  sim,
  missionTitle,
  missionGoal,
  missionReward,
  objectives,
  missionDone,
  progress,
  parkStatus,
  power,
  storageBusy,
  menuOpen,
  guided,
  rewardButton,
  actionLabel,
  rewardLabel,
  act,
  onOpenDesk,
  onClaimMission,
  onMissionAction,
  onReviewBriefing,
}: {
  sim: Simulation;
  missionTitle: string;
  missionGoal: string;
  missionReward: number;
  objectives: { id: string; label: string; done: boolean }[];
  missionDone: boolean;
  progress: number;
  parkStatus: 'briefing' | 'evacuating' | 'pier' | 'night' | 'open';
  power: { used: number; capacity: number };
  storageBusy: boolean;
  menuOpen: boolean;
  guided: (target: string, extra?: string) => string;
  rewardButton: RefObject<HTMLButtonElement | null>;
  actionLabel: string;
  rewardLabel: string;
  act: (fn: () => unknown) => void;
  onOpenDesk: (tab: 'daily' | 'press' | 'weather') => void;
  onClaimMission: () => void;
  onMissionAction: () => void;
  onReviewBriefing: () => void;
}) {
  'use no memo';
  const [tab, setTab] = useState<BriefingTab>('press');
  const s = sim.state;
  const day = sim.day;
  const unreadIssue = s.challenge.reports.some((r) => r.day > s.challenge.lastReadDay);
  const activeStories = s.challenge.investigations.filter((i) =>
    ['research', 'warning'].includes(i.stage),
  ).length;
  const latestReport = s.challenge.reports[s.challenge.reports.length - 1];
  const latestArticleId = latestReport?.articles?.[0];
  const latestArticle = latestArticleId !== undefined
    ? s.challenge.articles.find((a) => a.id === latestArticleId && a.visibility === 'public')
    : [...s.challenge.articles].reverse().find((a) => a.visibility === 'public');

  const headline = latestArticle
    ? latestArticle.headline[getLanguage()]
    : s.guests.length > 0
      ? L('Поток туристов растёт', 'Tourism Inflow Surges')
      : L('Остров готовится к приёму', 'Island Prepares to Open');

  const pressInterest =
    activeStories > 0
      ? L(`Активно (${activeStories})`, `Active (${activeStories})`)
      : s.heat >= 50
        ? L('Повышенный', 'Elevated')
        : s.heat >= 20
          ? L('Умеренный', 'Moderate')
          : L('Минимальный', 'Minimal');

  // Build simple approval sparkline from recent cash/trust history
  const trustVal = Math.round(s.trust);
  const hist = s.history.slice(-6);
  const sparkPoints =
    hist.length >= 2
      ? hist
          .map((h, idx) => {
            const net = h.income - h.cost;
            const y = Math.max(4, Math.min(26, 18 - Math.tanh(net / 2500) * 11));
            const x = (idx / (hist.length - 1)) * 68;
            return `${x.toFixed(1)},${y.toFixed(1)}`;
          })
          .join(' ')
      : `0,${Math.max(5, 26 - trustVal * 0.18).toFixed(1)} 22,${Math.max(5, 24 - trustVal * 0.18).toFixed(1)} 45,${Math.max(5, 22 - trustVal * 0.19).toFixed(1)} 68,${Math.max(4, 20 - trustVal * 0.18).toFixed(1)}`;

  const doneCount = objectives.filter((o) => o.done).length;
  const pct = objectives.length ? (doneCount / objectives.length) * 100 : progress;

  return (
    <aside className="cmd-briefing task-panel" aria-label={L('Оперативная сводка', 'Operational briefing')}>
      <header className="cmd-briefing-head">
        <div className="cmd-briefing-title">
          <Newspaper size={13} />
          <span>ISLAND DAILY · {L('СВОДКА', 'BRIEFING')}</span>
        </div>
        <button
          type="button"
          className={guided('daily', `cmd-desk-open ${unreadIssue || activeStories > 0 ? 'has-alert' : ''}`)}
          disabled={!s.started}
          title={L('Открыть полный выпуск Island Daily', 'Open full Island Daily desk')}
          onClick={() => onOpenDesk('daily')}
        >
          {unreadIssue
            ? L('ВЫПУСК', 'ISSUE')
            : activeStories > 0
              ? `${activeStories} ${L('ТЕМ', 'NEW')}`
              : L('Газета', 'Desk')}
          <ExternalLink size={11} />
        </button>
      </header>

      <div className="cmd-briefing-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'press'}
          className={tab === 'press' ? 'active' : ''}
          onClick={() => setTab('press')}
        >
          {L('Пресса', 'Press')}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'directives'}
          className={tab === 'directives' ? 'active' : ''}
          onClick={() => setTab('directives')}
        >
          {L('Директивы', 'Directives')}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'logs'}
          className={tab === 'logs' ? 'active' : ''}
          onClick={() => setTab('logs')}
        >
          {L('Журнал', 'Logs')}
        </button>
      </div>

      {/* Compact Newspaper Clipping (Press tab) */}
      {tab === 'press' && (
        <button
          type="button"
          className="cmd-clipping"
          aria-label={headline}
          disabled={!s.started}
          onClick={() => onOpenDesk(activeStories > 0 ? 'press' : 'daily')}
        >
          <div className="cmd-clipping-top">
            <strong>
              {L('День', 'Day')} {String(day).padStart(2, '0')} · {headline}
            </strong>
          </div>
          <div className="cmd-clipping-body">
            <span className="cmd-clipping-portrait" aria-hidden="true">
              {!menuOpen && <MentorPortrait ghost={s.ghost} />}
            </span>
            <div className="cmd-clipping-stat">
              <small>{L('Одобрение', 'Approval')}</small>
              <strong>{trustVal}%</strong>
              <svg viewBox="0 0 68 30" className="cmd-spark" aria-hidden="true">
                <polyline
                  fill="none"
                  stroke="#367a54"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  points={sparkPoints}
                />
              </svg>
            </div>
            <div className="cmd-clipping-stat">
              <small>{L('Интерес прессы', 'Press Interest')}</small>
              <strong className={activeStories > 0 ? 'warn' : ''}>{pressInterest}</strong>
            </div>
          </div>
        </button>
      )}

      {/* Active Directives (visible in Press & Directives tabs) */}
      {tab !== 'logs' && (
        <div className="cmd-directives">
          <div className="cmd-directives-head">
            <span>
              {L('АКТИВНЫЕ ДИРЕКТИВЫ', 'ACTIVE DIRECTIVES')} · {String(s.mission + 1).padStart(2, '0')}
            </span>
            <strong className="cmd-directive-name">{missionTitle}</strong>
          </div>

          {objectives.length > 0 ? (
            <ul className="cmd-checklist" aria-live="polite">
              {objectives.map((o) => (
                <li key={o.id} className={o.done ? 'complete' : ''}>
                  <span className="cmd-check-box" aria-hidden="true">
                    {o.done ? <Check size={11} /> : null}
                  </span>
                  <span className="cmd-check-label">{o.label}</span>
                  <span className="cmd-check-ratio">{o.done ? '[1/1]' : '[0/1]'}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="cmd-directive-goal">{missionGoal}</p>
          )}

          {missionReward > 0 && (
            <div className="cmd-directive-reward">
              {L('Награда', 'Reward')}: <b>+${missionReward.toLocaleString()}</b>
            </div>
          )}

          <div className="cmd-directive-bar">
            <i style={{ width: `${Math.max(4, pct)}%` }} />
          </div>

          {isCampaign(s) && s.mission === 9 && (
            <DistrictProjects sim={sim} act={act} />
          )}

          {s.started && (
            <div className="cmd-directive-actions mission-action">
              {missionDone ? (
                <button
                  ref={rewardButton}
                  type="button"
                  className={guided('mission', 'primary')}
                  disabled={storageBusy}
                  onClick={onClaimMission}
                >
                  <span>{rewardLabel}</span>
                  <ArrowRight size={14} />
                </button>
              ) : (
                <button
                  type="button"
                  className="secondary"
                  onClick={onMissionAction}
                >
                  <span>{actionLabel}</span>
                  <ArrowRight size={14} />
                </button>
              )}
              {tab === 'directives' && (
                <button
                  type="button"
                  className="cmd-review-btn"
                  onClick={onReviewBriefing}
                >
                  {L('Повторить инструктаж покровителя', 'Review patron briefing')}
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {/* Full Log & Park Systems View (Logs tab) */}
      {tab === 'logs' && (
        <div className="cmd-logs-view">
          <div className="cmd-sys-grid">
            <div>
              <small>{L('Приём гостей', 'Admissions')}</small>
              <strong>
                {parkStatus === 'open'
                  ? L('Открыт до 20:00', 'Open until 20:00')
                  : parkStatus === 'night'
                    ? L('Ночь · до 08:00', 'Night · until 08:00')
                    : parkStatus === 'evacuating'
                      ? L('Эвакуация', 'Evacuation')
                      : L('Нужен причал', 'Needs pier')}
              </strong>
            </div>
            <div>
              <small>
                <Zap size={11} /> {L('Энергосеть', 'Power grid')}
              </small>
              <strong className={power.used > power.capacity ? 'negative' : ''}>
                {power.used} / {power.capacity}
              </strong>
            </div>
            <div>
              <small>{L('Персонал', 'Staff')}</small>
              <strong>{s.staff}</strong>
            </div>
          </div>
          <ul className="cmd-log-list">
            {s.messages.slice(0, 8).map((m) => (
              <li key={m.id} className={m.kind}>
                {t(m.text)}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Bottom 2-line Live Ticker (Press & Directives tabs) */}
      {tab !== 'logs' && (
        <footer className="cmd-ticker">
          <div className="cmd-ticker-line">
            <span className={`cmd-ticker-dot ${parkStatus === 'open' ? 'open' : 'night'}`} />
            <span>
              {s.messages[0]
                ? t(s.messages[0].text)
                : parkStatus === 'open'
                  ? L('Парк открыт · приём гостей до 20:00', 'Park open · admissions until 20:00')
                  : L('Ночная фаза · приём гостей с 08:00', 'Night phase · reopens at 08:00')}
            </span>
          </div>
          <div className="cmd-ticker-line muted">
            <Zap size={11} />
            <span>
              {L('Сеть', 'Grid')}: {power.used}/{power.capacity} · {L('Штат', 'Staff')}: {s.staff}
              {s.messages[1] ? ` · ${t(s.messages[1].text)}` : ''}
            </span>
          </div>
        </footer>
      )}
    </aside>
  );
}
