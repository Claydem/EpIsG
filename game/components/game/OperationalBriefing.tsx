'use client';
import { useState, type RefObject } from 'react';
import {
  ArrowRight,
  Check,
  ChevronDown,
  ChevronUp,
  Moon,
  ScrollText,
  Sparkles,
  Utensils,
  Armchair,
  Smile,
} from 'lucide-react';
import { isCampaign, L } from '@/lib/game/campaign';
import { guestsBreakdown } from '@/lib/game/hud-telemetry';
import { getLanguage, t } from '@/lib/game/i18n';
import type { Simulation } from '@/lib/game/simulation';
import { DistrictProjects } from './DistrictProjects';
import { HudHoverCard } from './HudOrnaments';

export function OperationalBriefing({
  sim,
  missionTitle,
  missionGoal,
  missionReward,
  objectives,
  missionDone,
  progress,
  parkStatus,
  averageHappiness,
  storageBusy,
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
  averageHappiness: number;
  storageBusy: boolean;
  guided: (target: string, extra?: string) => string;
  rewardButton: RefObject<HTMLButtonElement | null>;
  actionLabel: string;
  rewardLabel: string;
  act: (fn: () => unknown) => void;
  onOpenDesk: (tab: 'daily' | 'press' | 'weather' | 'guests') => void;
  onClaimMission: () => void;
  onMissionAction: () => void;
  onReviewBriefing: () => void;
}) {
  'use no memo';
  const [expanded, setExpanded] = useState(false);
  const s = sim.state;
  const day = sim.day;
  const unreadIssue = s.challenge.reports.some((r) => r.day > s.challenge.lastReadDay);
  const activeStories = s.challenge.investigations.filter((i) =>
    ['research', 'warning'].includes(i.stage),
  ).length;
  const latestReport = s.challenge.reports[s.challenge.reports.length - 1];
  const latestArticleId = latestReport?.articles?.[0];
  const latestArticle =
    latestArticleId !== undefined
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

  const guests = guestsBreakdown(sim, averageHappiness);
  const doneCount = objectives.filter((o) => o.done).length;
  const pct = objectives.length ? (doneCount / objectives.length) * 100 : progress;

  return (
    <>
      {/* UPPER-RIGHT: Feather-Light Translucent Directive Ribbons (Frostpunk x Civ VI) */}
      <aside className="cmd-ribbons-right" aria-label={L('Активные директивы', 'Active directives')}>
        {/* Primary Mission Ribbon */}
        <div className={`dir-ribbon ${missionDone ? 'is-ready' : ''}`}>
          <span className="dir-ribbon-orb">
            {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass ring */}
            <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
            {missionDone ? <Sparkles size={14} /> : <ScrollText size={14} />}
          </span>
          <div className="dir-ribbon-body">
            <div className="dir-ribbon-head">
              <strong>
                {L('Поручение', 'Directive')} {String(s.mission + 1).padStart(2, '0')}: {missionTitle}
              </strong>
              <button
                type="button"
                className="dir-expand-btn"
                aria-label={expanded ? L('Свернуть детали', 'Collapse details') : L('Развернуть детали', 'Expand details')}
                onClick={() => setExpanded((v) => !v)}
              >
                {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
              </button>
            </div>

            {objectives.length > 0 ? (
              <ul className="dir-mini-list" aria-live="polite">
                {objectives.map((o) => (
                  <li key={o.id} className={o.done ? 'done' : ''}>
                    <span className="dir-mini-chk">{o.done ? <Check size={9} /> : null}</span>
                    <span className="dir-mini-txt">{o.label}</span>
                    <span className="dir-mini-num">{o.done ? '[1/1]' : '[0/1]'}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="dir-mini-goal">{missionGoal}</p>
            )}

            <div className="dir-progress-line">
              <i style={{ width: `${Math.max(5, pct)}%` }} />
            </div>

            {isCampaign(s) && s.mission === 9 && (
              <div className="dir-projects-wrap">
                <DistrictProjects sim={sim} act={act} />
              </div>
            )}

            {s.started && (
              <div className="dir-ribbon-actions mission-action">
                {missionDone ? (
                  <button
                    ref={rewardButton}
                    type="button"
                    className={guided('mission', 'dir-cta-gold')}
                    disabled={storageBusy}
                    onClick={onClaimMission}
                  >
                    <span>{rewardLabel}</span>
                    {missionReward > 0 && <em>+${missionReward.toLocaleString()}</em>}
                    <ArrowRight size={13} />
                  </button>
                ) : (
                  <button
                    type="button"
                    className="dir-cta-subtle"
                    onClick={onMissionAction}
                  >
                    <span>{actionLabel}</span>
                    <ArrowRight size={12} />
                  </button>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Second Ribbon: Compact Live Status / Event Ticker */}
        <div className="dir-ribbon secondary-ticker">
          <span className={`dir-ribbon-orb sm ${parkStatus === 'night' ? 'violet' : ''}`}>
            {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass ring */}
            <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
            <Moon size={12} />
          </span>
          <div className="dir-ribbon-body">
            <p className="dir-ticker-msg">
              {s.messages[0]
                ? t(s.messages[0].text)
                : parkStatus === 'open'
                  ? L('Парк открыт · приём гостей до 20:00', 'Park open · admissions until 20:00')
                  : L('Ночная фаза · дождитесь 08:00 или откройте Орден', 'Night phase · reopen at 08:00 or open Order')}
            </p>
          </div>
        </div>

        {/* Optional Expanded Log & Briefing Drawer */}
        {expanded && (
          <div className="dir-log-drawer">
            <div className="dir-log-head">
              <span>{L('ЖУРНАЛ ОСТРОВА', 'ISLAND LOG')}</span>
              <button type="button" className="dir-review-link" onClick={onReviewBriefing}>
                {L('Инструктаж', 'Briefing')}
              </button>
            </div>
            <ul>
              {s.messages.slice(0, 6).map((m) => (
                <li key={m.id} className={m.kind}>
                  {t(m.text)}
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>

      {/* BOTTOM-RIGHT: Cycles Wax-Seal ISLAND DAILY Medallion + 3 Cult-of-the-Lamb Guest Need Bars */}
      <div className="cmd-daily-needs-dock">
        <HudHoverCard
          placement="top"
          align="end"
          trigger={(aria) => (
            <button
              {...aria}
              type="button"
              className={guided(
                'daily',
                `daily-wax-medallion ${unreadIssue || activeStories > 0 ? 'has-alert' : ''}`,
              )}
              aria-label={L('Открыть газету Island Daily', 'Open Island Daily newspaper')}
              disabled={!s.started}
              onClick={() => onOpenDesk(activeStories > 0 ? 'press' : 'daily')}
            >
              {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D parchment + crimson wax seal medallion */}
              <img
                src="/art/ui/hud-daily-wax-medallion.webp"
                alt=""
                aria-hidden="true"
                className="daily-wax-img"
              />
              <span className="daily-wax-label">
                ISLAND
                <br />
                DAILY
              </span>
              {(unreadIssue || activeStories > 0) && (
                <span className="daily-wax-badge">
                  {activeStories > 0 ? activeStories : '!'}
                </span>
              )}
            </button>
          )}
          content={
            <div className="hc-inner">
              <header className="hc-head">
                <strong>ISLAND DAILY · {L('ДЕНЬ', 'DAY')} {String(day).padStart(2, '0')}</strong>
                <span className={activeStories > 0 ? 'hc-neg' : 'hc-brass'}>{pressInterest}</span>
              </header>
              <p className="hc-note" style={{ color: '#f0e2c0', fontWeight: 600 }}>{headline}</p>
              <div className="hc-kv-grid">
                <div>
                  <small>{L('Одобрение', 'Approval')}</small>
                  <strong>{Math.round(s.trust)}%</strong>
                </div>
                <div>
                  <small>{L('Расследования', 'Probes')}</small>
                  <strong>{activeStories}</strong>
                </div>
              </div>
              <footer className="hc-foot">
                {L('Клик — открыть выпуск газеты и прессу', 'Click — open broadsheet & newsrooms')}
              </footer>
            </div>
          }
        />

        {/* 3 Crisp Guest Need Bars (Cult of the Lamb inspired) */}
        <button
          type="button"
          className="needs-mini-panel"
          disabled={!s.started}
          title={L('Состояние гостей — открыть подробности', 'Guest needs — view details')}
          onClick={() => onOpenDesk('guests')}
        >
          {[
            { id: 'hunger', icon: <Utensils size={11} />, label: L('Голод', 'Food'), val: guests.hunger },
            { id: 'fun', icon: <Smile size={11} />, label: L('Веселье', 'Fun'), val: guests.fun },
            { id: 'comfort', icon: <Armchair size={11} />, label: L('Комфорт', 'Comfort'), val: guests.comfort },
          ].map((n) => (
            <div key={n.id} className="need-mini-row">
              <span className="need-mini-ico">{n.icon}</span>
              <span className="need-mini-lbl">{n.label}</span>
              <span className="need-mini-track">
                <i
                  className={n.val >= 65 ? 'good' : n.val >= 40 ? 'mid' : 'low'}
                  style={{ width: `${n.val}%` }}
                />
              </span>
            </div>
          ))}
        </button>
      </div>
    </>
  );
}
