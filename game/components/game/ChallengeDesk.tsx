'use client';
/* eslint-disable react/react-compiler -- This desk operates on the same mutable Simulation as IslandGame; act schedules a HUD refresh. */
import { useState, useEffect } from 'react';
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import type { Simulation } from '@/lib/game/simulation';
import { DAY_TICKS, type Copy } from '@/lib/game/challenge-types';
import { L, trainingForecast } from '@/lib/game/campaign';
import { getLanguage, t, getLocale } from '@/lib/game/i18n';
import { PUBLISHERS, REPORTERS, TOPICS } from '@/lib/game/media-content';
import {
  investigationChance,
  sourcePressure,
} from '@/lib/game/investigations';
import { PACTS, pactIssue, type PactKind } from '@/lib/game/deities';
import { isParkDaytime } from '@/lib/game/daylight';
import {
  reviewDemand,
  resortOffer,
  admissionValue,
  publicationDemand,
} from '@/lib/game/guest-experience';
import { BuildingArt } from './BuildingArt';
import { ChallengeArt } from './ChallengeArt';
import { RecoveryPanel } from './RecoveryPanel';
import { actionSound, type ActionSoundKind } from '@/lib/game/action-sound';
import '@/app/challenge.css';

const cash = (n: number) => '$' + Math.round(n).toLocaleString(getLocale());
const copy = (c: Copy) => c[getLanguage()];
export function ChallengeDesk({
  sim,
  open,
  onClose,
  act,
  initialTab = 'daily',
  onFastForward,
}: {
  sim: Simulation;
  open: boolean;
  onClose: () => void;
  act: (fn: () => unknown, sfx?: ActionSoundKind) => void;
  initialTab?: string;
  onFastForward?: () => void;
}) {
  'use no memo';
  const [tab, setTab] = useState('daily'),
    [issue, setIssue] = useState(-1),
    [secret, setSecret] = useState(false),
    [target, setTarget] = useState<number | null>(null);
  useEffect(() => {
    setTab('daily');
    setIssue(-1);
    setSecret(false);
    setTarget(null);
  }, [sim]);
  useEffect(() => {
    if (open) setTab(initialTab);
  }, [open, initialTab]);
  const s = sim.state,
    c = s.challenge,
    reports = c.reports,
    report =
      issue < 0 ? reports.at(-1) : reports.find((r) => r.day === issue),
    day = report?.day ?? sim.day;
  const active = c.investigations.filter((i) =>
    ['research', 'warning'].includes(i.stage),
  );
  const chosen = active.find((i) => i.id === target) ?? active[0];
  const tabs = [
    ['daily', 'Island Daily'],
    ...(sim.challengeUnlocked('media')
      ? [['press', L('Редакции', 'Newsrooms')]]
      : []),
    ...(sim.challengeUnlocked('weather')
      ? [['weather', L('Погода', 'Weather')]]
      : []),
    ...(sim.challengeUnlocked('gods')
      ? [['gods', L('Просьбы', 'Petitions')]]
      : []),
    ['guests', L('Гости', 'Guests')],
  ];
  const availableArticles = c.articles.filter(
    (a) => a.day === day && a.visibility === (secret ? 'order' : 'public'),
  );
  useEffect(() => {
    if (
      open &&
      tab === 'daily' &&
      report &&
      !secret &&
      (c.lastReadDay < report.day || !c.campaign.reportRead)
    ) {
      c.lastReadDay = Math.max(c.lastReadDay, report.day);
      c.campaign.reportRead = true;
      act(() => true);
    }
  }, [open, tab, report, secret, c, act]);
  function stories(source: number) {
    return availableArticles
      .filter((a) => a.source === source)
      .map((a) => (
        <article className="news-story" key={a.id}>
          <ChallengeArt
            sheet="newspaper-illustrations-v1.webp"
            index={a.plate}
          />
          <h3>{copy(a.headline)}</h3>
          <p>{copy(a.body)}</p>
        </article>
      ));
  }
  return (
    <Dialog
      open={open}
      onOpenChange={(v) => {
        if (!v) onClose();
      }}
    >
      <DialogContent className="challenge-desk" showCloseButton={false}>
        <div className="desk-chrome">
          <header className="desk-header">
            <div className="desk-header-plate">
              <DialogTitle className="desk-title">
                {L('Стол управляющего · Island Daily', 'Manager’s Desk · Island Daily')}
              </DialogTitle>
              <DialogDescription>
                {L(
                  'Ежедневный вестник, редакции, береговая служба и совет в глубине',
                  'Daily broadsheet, newsrooms, coastal service and council in the depths',
                )}
              </DialogDescription>
            </div>
            <button
              type="button"
              className="desk-close"
              aria-label={L('Закрыть газету', 'Close newspaper')}
              onClick={onClose}
            >
              ×
            </button>
          </header>
          <nav className="desk-tabs">
            {tabs.map(([id, label]) => (
              <button
                key={id}
                className={tab === id ? 'active' : ''}
                onClick={() => {
                  actionSound(id === 'daily' ? 'paper' : 'tab');
                  setTab(id);
                }}
              >
                {label}
                {id === 'press' && active.length > 0 ? (
                  <b>{active.length}</b>
                ) : null}
              </button>
            ))}
          </nav>
        </div>
        <div className="desk-scroll">
        {tab === 'daily' && (
          <div className={'newspaper ' + (secret ? 'classified' : '')}>
            {!secret && <RecoveryPanel sim={sim} act={act} />}
            <header className="paper-masthead">
              <div className="masthead-top">
                <div className="masthead-issue">
                  <select
                    aria-label={L('Выпуск', 'Issue')}
                    value={issue}
                    onChange={(e) => {
                      setIssue(Number(e.target.value));
                      setSecret(false);
                    }}
                  >
                    <option value={-1}>
                      {L('Последний выпуск', 'Latest issue')}
                    </option>
                    {[...reports].reverse().map((r, i) => (
                      <option key={i} value={r.day}>
                        {L('День', 'Day')} {r.day}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="masthead-center">
                  <small>
                    {secret
                      ? L(
                          'ТОЛЬКО УПРАВЛЯЮЩЕМУ И СОВЕТУ ОРДЕНА',
                          'MANAGER AND ORDER COUNCIL ONLY',
                        )
                      : L(
                          'ЕЖЕДНЕВНЫЙ ВЕСТНИК И БЮЛЛЕТЕНЬ ОСТРОВА',
                          'THE ISLAND DAILY GAZETTE & BULLETIN',
                        )}
                  </small>
                  <h2>
                    {secret
                      ? L('Секретное приложение', 'Private appendix')
                      : 'ISLAND DAILY'}
                  </h2>
                </div>
                <div className="masthead-envelope-slot">
                  {s.tutorial.briefed >= 5 && (
                    <button
                      type="button"
                      className="secret-toggle"
                      onClick={() => {
                        setSecret(!secret);
                        c.secretRead = true;
                      }}
                    >
                      <span className="envelope-stamp">
                        {secret
                          ? L('К публичному выпуску', 'Public edition')
                          : L('Вскрыть личный конверт', 'Open private envelope')}
                      </span>
                      <span className="envelope-seal" aria-hidden="true" />
                      <small className="envelope-note">
                        {secret
                          ? L('ОБЫЧНЫЙ НОМЕР', 'PUBLIC EDITION')
                          : L('ТОЛЬКО УПРАВЛЯЮЩЕМУ / VIP', 'MANAGER / VIP ONLY')}
                      </small>
                    </button>
                  )}
                </div>
              </div>
              <div className="masthead-dateline">
                <span>
                  {L('Выпуск №', 'Issue #')}
                  {day} · {L('День', 'Day')} {day}
                </span>
                <span>
                  {secret
                    ? L(
                        'Личный экземпляр. Не для гостей.',
                        'Personal copy. Not for guests.',
                      )
                    : L(
                        'Основана в первый день · Цена: $0 · Содержание: $0',
                        'Established Day One · Price: $0 · Upkeep: $0',
                      )}
                </span>
              </div>
            </header>
            {!report && s.mission===3 && !s.mini && <button className="secondary" onClick={()=>act(()=>{for(let i=0;i<3000&&!s.challenge.reports.length;i++)sim.step();})}>{L('Подвести вечерние итоги','Close the day')}</button>}
            {!report && (
              <p className="paper-empty">
                {L(
                  'Первый выпуск выйдет в 20:00. Газету можно закрыть и продолжить работу на острове.',
                  'The first issue arrives at 20:00. You can close the paper and continue running the island.',
                )}
              </p>
            )}
            {secret ? (
              <>
                <div className="classified-stamp">
                  {L('ДОПУСК: УПРАВЛЯЮЩИЙ / VIP', 'ACCESS: MANAGER / VIP')}
                </div>
                <div className="paper-numbers">
                  <div>
                    <small>{L('Адренохром', 'Adrenochrome')}</small>
                    <strong>
                      {Math.round(report?.secret.end ?? s.essence)}
                    </strong>
                  </div>
                  <div>
                    <small>
                      {L('Получено / израсходовано', 'Earned / spent')}
                    </small>
                    <strong>
                      {Math.round(report?.secret.earned ?? 0)} /{' '}
                      {Math.round(report?.secret.spent ?? 0)}
                    </strong>
                  </div>
                  <div>
                    <small>
                      {L('Последователи / места', 'Followers / places')}
                    </small>
                    <strong>
                      {report?.secret.followers ?? s.order.followers.length}{' '}
                      /{' '}
                      {report?.secret.capacity ??
                        s.buildings.filter((b) => b.kind === 'statue')
                          .length * 9}
                    </strong>
                  </div>
                </div>
                {report && !report.nightClosed && <p className="fine-print">{L('Ночная ведомость дополнится на рассвете. Публичный выпуск уже готов.','The night ledger will be updated at dawn. The public issue is already available.')}</p>}
                <h3>{L('Совет ордена', 'Order council')}</h3>
                <p>
                  {(
                    report?.secret.vipNames ??
                    s.vip
                      .filter((v) => v.status === 'member')
                      .map((v) => v.orderName ?? v.id)
                  )
                    .map((n) => t(n))
                    .join(' · ') ||
                    L('Места пока пустуют.', 'The seats are vacant.')}
                </p>
                <table>
                  <tbody>
                    {(report?.secret.sources ?? c.daily.secretSources).map(
                      (r, i) => (
                        <tr key={i}>
                          <td>{t(r.label)}</td>
                          <td>
                            {r.amount > 0 ? '+' : ''}
                            {r.amount}
                          </td>
                        </tr>
                      ),
                    )}
                  </tbody>
                </table>
                {stories(-1)}
              </>
            ) : (
              <>
                {report && (
                  <>
                    <div className="paper-numbers">
                      <div className="kpi-income">
                        <small>{L('Выручка', 'Revenue')}</small>
                        <strong>{cash(report.income)}</strong>
                      </div>
                      <div className="kpi-cost">
                        <small>{L('Расходы', 'Operating costs')}</small>
                        <strong>{report.cost > 0 ? '−' + cash(report.cost) : cash(0)}</strong>
                      </div>
                      <div className={report.income - report.cost >= 0 ? 'kpi-net-pos' : 'kpi-net-neg'}>
                        <small>
                          {L('Итог дня', 'Operating result')}
                        </small>
                        <strong>
                          {report.income - report.cost >= 0 ? '+' : '−'}
                          {cash(Math.abs(report.income - report.cost))}
                        </strong>
                      </div>
                      <div className="kpi-trust">
                        <small>{L('Репутация', 'Reputation')}</small>
                        <strong>
                          {Math.round(report.trust)}
                          <span className="trust-star" aria-hidden="true">★</span>{' '}
                          <em className={report.trustChange < 0 ? 'neg' : ''}>
                            {report.trustChange >= 0 ? '+' : ''}
                            {report.trustChange.toFixed(1)}
                          </em>
                        </strong>
                      </div>
                    </div>
                    <div className="paper-summary-bar">
                      <span>
                        <b>{L('Гостей прибыло / уехало', 'Arrivals / departures')}</b>{' '}
                        {report.visitors} / {report.departures}
                      </span>
                      <span>
                        <b>{L('Средняя оценка', 'Average review')}</b>{' '}
                        {report.departures
                          ? Math.round(report.averageReview) + '/100'
                          : '—'}
                      </span>
                      <span>
                        <b>{L('Строительство', 'Construction')}</b>{' '}
                        {cash(report.construction)}
                      </span>
                      <span>
                        <b>{L('Финансирование', 'Funding')}</b>{' '}
                        {cash(report.funding)}
                      </span>
                    </div>
                    <div className="paper-columns">
                      <section className="paper-col-ledger">
                        <h3>
                          {L(
                            'Кассы и расходы',
                            'Cash registers and expenses',
                          )}
                        </h3>
                        <table>
                          <thead>
                            <tr>
                              <th>{L('Источник', 'Source')}</th>
                              <th className="num">{L('Доход', 'Income')}</th>
                              <th className="num">{L('Расход', 'Cost')}</th>
                              <th className="num">{L('Услуги', 'Services')}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {report.sources.map((r) => (
                              <tr key={r.key}>
                                <td>{t(r.label)}</td>
                                <td className={r.income > 0 ? 'num num-in' : 'num muted-num'}>
                                  {r.income > 0 ? '+' + cash(r.income) : '—'}
                                </td>
                                <td className={r.cost > 0 ? 'num num-out' : 'num muted-num'}>
                                  {r.cost > 0 ? '−' + cash(r.cost) : '—'}
                                </td>
                                <td className="num">{r.served || '—'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </section>
                      <section className="paper-col-supporters">
                        <h3>
                          {L(
                            'Гости, поддержавшие остров',
                            'Guests supporting the island',
                          )}
                        </h3>
                        <table>
                          <tbody>
                            {report.contributors.map((r, i) => (
                              <tr key={i}>
                                <td>{t(r.name)}</td>
                                <td className="num num-in">{cash(r.amount)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </section>
                    </div>
                  </>
                )}
                {report &&
                  c.articles.some(
                    (a) => a.day > day && a.visibility === 'public',
                  ) && (
                    <section className="breaking-news">
                      <h3>
                        {L(
                          'Срочно · текущий день',
                          'Breaking · current day',
                        )}
                      </h3>
                      {c.articles
                        .filter(
                          (a) => a.day > day && a.visibility === 'public',
                        )
                        .map((a) => (
                          <article key={a.id}>
                            <h4>{copy(a.headline)}</h4>
                            <p>{copy(a.body)}</p>
                          </article>
                        ))}
                    </section>
                  )}
                {stories(-1)}
                {PUBLISHERS.map((p) => (
                  <section className="publisher-section" key={p.id}>
                    {(c.publishers[p.id].owned ||
                      availableArticles.some((a) => a.source === p.id)) && (
                      <>
                        <h2>{copy(p.name)}</h2>
                        <small>
                          {c.publishers[p.id].owned
                            ? L(
                                'В СОСТАВЕ ISLAND DAILY',
                                'PART OF ISLAND DAILY',
                              )
                            : L(
                                'ВЫРЕЗКА ИЗ ВНЕШНЕЙ ПРЕССЫ',
                                'EXTERNAL PRESS CLIPPING',
                              )}
                        </small>
                        {stories(p.id)}
                        {c.publishers[p.id].owned &&
                          !availableArticles.some(
                            (a) => a.source === p.id,
                          ) && (
                            <p>
                              {L(
                                'Раздел готовит следующий выпуск.',
                                'This section is preparing its next issue.',
                              )}
                            </p>
                          )}
                      </>
                    )}
                  </section>
                ))}
              </>
            )}
          </div>
        )}
        {tab === 'press' && sim.challengeUnlocked('media') && (
          <div className="desk-page">
            <h2>{L('Редакционный фронт', 'At the news desk')}</h2>
            <p>
              {L(
                'Устранение причины снижает интерес к теме. Соглашение — одна попытка с риском; брифинг требует пресс-центра. Покупка издания защищает, пока оплачен бюджет.',
                'Resolving the cause reduces interest in a story. A deal allows one risky attempt; a briefing needs a press centre. Acquired outlets protect you while their budget is funded.',
              )}
            </p>
            <div className="tax-row">
              <span>
                {L('Налоговая задолженность', 'Tax balance')}:{' '}
                {cash(c.taxDebt)} · {L('Срок', 'Due day')}: {c.taxDue}
              </span>
              <button
                disabled={c.taxDebt <= 0 || s.cash < c.taxDebt}
                onClick={() => act(() => sim.payTaxes(), 'coin')}
              >
                {L('Оплатить', 'Pay')}
              </button>
              <label>
                <input
                  type="checkbox"
                  checked={c.taxAutoPay}
                  onChange={(e) =>
                    act(() => {
                      c.taxAutoPay = e.target.checked;
                      return true;
                    })
                  }
                />
                {L('Автооплата', 'Automatic payment')}
              </label>
            </div>
            {!active.length && (
              <p>
                {L(
                  'Активных расследований нет.',
                  'No active investigations.',
                )}
              </p>
            )}
            {active.map((i) => (
              <article className="investigation-card" key={i.id}>
                <ChallengeArt
                  sheet="journalists-v1.webp"
                  index={i.reporter}
                />
                <section>
                  <small>{copy(PUBLISHERS[i.publisher].name)}</small>
                  <h3>{copy(REPORTERS[i.reporter].name)}</h3>
                  <p>
                    {copy(TOPICS[i.topic])} ·{' '}
                    {L('Давление темы', 'Story pressure')}:{' '}
                    {Math.round(sourcePressure(sim, i.topic))}
                  </p>
                  <progress value={i.progress} max={100} />
                  <p>
                    {Math.round(i.progress)}% ·{' '}
                    {L('До срока', 'Time remaining')}:{' '}
                    {Math.max(0, (i.deadline - s.tick) / DAY_TICKS).toFixed(
                      1,
                    )}{' '}
                    {L('дн.', 'days')}
                  </p>
                  <div className="desk-actions">
                    <button
                      disabled={i.bribeTried || s.cash < i.bribePrice}
                      onClick={() => act(() => sim.bribeJournalist(i.id), 'coin')}
                    >
                      {L('Соглашение', 'Offer a deal')} {cash(i.bribePrice)}{' '}
                      · {Math.round(investigationChance(sim, i) * 100)}%
                    </button>
                    <button
                      disabled={
                        i.briefed ||
                        !sim.operational('pressCenter') ||
                        s.cash < 500
                      }
                      onClick={() => act(() => sim.pressBriefing(i.id), 'paper')}
                    >
                      {L('Брифинг', 'Briefing')} $500
                    </button>
                    <button
                      onClick={() => {
                        setTarget(i.id);
                        setTab('gods');
                      }}
                    >
                      {L('Просьба к богам', 'Petition a god')}
                    </button>
                  </div>
                </section>
              </article>
            ))}
            <label>
              {L(
                'Оставшийся бюджет автоматических брифингов',
                'Remaining automatic briefing budget',
              )}{' '}
              <select
                value={c.autoBriefingBudget}
                onChange={(e) =>
                  act(() => (c.autoBriefingBudget = Number(e.target.value)))
                }
              >
                {[
                  ...new Set([
                    0,
                    500,
                    1000,
                    1500,
                    2000,
                    2500,
                    3000,
                    c.autoBriefingBudget,
                  ]),
                ].map((n) => (
                  <option value={n} key={n}>
                    {cash(n)}
                  </option>
                ))}
              </select>
            </label>
            <p>
              {L(
                'Пресс-центр потратит до $500 на тему при прогрессе 65%. Деньги списываются только при действии; лимит не пополняется автоматически.',
                'At 65% story progress the press centre can spend $500 per topic. Cash is charged only when used; this allowance does not refill automatically.',
              )}
            </p>
            <p>{L('Редакции реагируют на реальные нерешённые проблемы. Обычно одну тему ведёт один журналист; серьёзное нарушение привлекает второго. Исправьте причину до публикации — и проверку закроют, даже если материал почти готов. Новые расследования ущерба начинаются после активной фазы непогоды.', 'Newsrooms respond to unresolved problems. Usually one reporter covers a topic; a severe issue can attract a second. Resolve the cause before publication and the case will close, even if the story is nearly ready. New damage investigations begin after the active weather event.')}</p>
            <h3>{L('Приобретение изданий', 'Acquire publications')}</h3>
            <div className="publisher-cards">
              {PUBLISHERS.map((p) => {
                const owned = c.publishers[p.id];
                return (
                  <section key={p.id}>
                    <h3>{copy(p.name)}</h3>
                    <p>
                      {cash(p.cost)} ·{' '}
                      {L('Содержание в день', 'Daily upkeep')}:{' '}
                      {cash(p.upkeep * sim.settings.upkeep)}
                    </p>
                    {owned.owned ? (
                      <strong>
                        {owned.funded
                          ? L(
                              'В составе группы · защита действует',
                              'Group member · protection active',
                            )
                          : L(
                              'Нет бюджета · защита приостановлена',
                              'Unfunded · protection suspended',
                            )}
                      </strong>
                    ) : (
                      <button
                        disabled={
                          !sim.operational('newsOffice') || s.cash < p.cost
                        }
                        onClick={() => act(() => sim.buyPublisher(p.id), 'coin')}
                      >
                        {L(
                          'Присоединить к Island Daily',
                          'Join Island Daily',
                        )}
                      </button>
                    )}
                  </section>
                );
              })}
            </div>
            <p>
              {L(
                'Для приобретения нужен работающий редакционный офис. Island Daily остаётся бесплатным.',
                'Acquisitions require a working newspaper office. Island Daily remains free.',
              )}
            </p>
          </div>
        )}
        {tab === 'weather' && sim.challengeUnlocked('weather') && (
          <div className="desk-page">
            <h2>{L('Береговая служба', 'Coastal service')}</h2>
            <div className="weather-hero">
              <div className="weather-info">
                <div className="weather-status-pill">
                  <span>{L('Осталось гостей', 'Guests remaining')}: <b>{s.guests.length}</b></span>
                  <span>
                    {L('Причал', 'Pier')}:{' '}
                    <b className={sim.operational('pier') ? 'status-ok' : 'status-bad'}>
                      {sim.operational('pier')
                        ? L('работает', 'operating')
                        : L('нужен ремонт или строительство', 'repair or construction required')}
                    </b>
                  </span>
                </div>
                {c.weather ? (
                  <div className="weather-alert-box">
                    <h3>
                      {t(
                        { storm: 'Шторм', flood: 'Паводок', heat: 'Жара' }[
                          c.weather.kind
                        ],
                      )}{' '}
                      · {L('Фаза', 'Phase')}:{' '}
                      {t(
                        {
                          forecast: 'Прогноз',
                          active: 'Активная фаза',
                          recovery: 'Восстановление',
                        }[c.weather.stage],
                      )}
                    </h3>
                    <p>
                      {L('Сила', 'Severity')}: {c.weather.severity.toFixed(2)} ·{' '}
                      {L('До начала / конца', 'Until start / end')}:{' '}
                      {Math.max(
                        0,
                        (c.weather.start - s.tick) / DAY_TICKS,
                      ).toFixed(1)}{' '}
                      /{' '}
                      {Math.max(
                        0,
                        (c.weather.end - s.tick) / DAY_TICKS,
                      ).toFixed(1)}{' '}
                      {L('дн.', 'days')}
                    </p>
                  </div>
                ) : (
                  <p className="weather-calm">
                    {L(
                      'Штормовых предупреждений нет.',
                      'No severe weather warnings.',
                    )}
                  </p>
                )}
                <div className="desk-actions">
                  <button
                    className="evacuate-btn"
                    onClick={() => act(() => sim.evacuate())}
                  >
                    {L(
                      'Закрыть парк и эвакуировать',
                      'Close park and evacuate',
                    )}
                  </button>
                  {s.mission === 7 && c.campaign.phase === 'prologue' && (
                    <button
                      disabled={!!c.weather || c.campaign.stormHandled}
                      onClick={() => act(() => trainingForecast(sim))}
                    >
                      {L(
                        'Запустить учебный прогноз',
                        'Request training forecast',
                      )}
                    </button>
                  )}
                </div>
                <p>
                  {L(
                    'Эвакуация прекращает прибытия и направляет гостей к причалу. Она защищает людей; здания защищают дамбы и насосы. Приём возобновится днём после отступления воды и восстановления причала.',
                    'Evacuation stops arrivals and directs guests to the pier. It protects people; seawalls and pumps protect buildings. Daytime admissions resume when the water recedes and the pier is operational.',
                  )}
                </p>
                <p>
                  {L(
                    'Дамба сдерживает воду в месте строительства. Разрыв оставляет проход. Насосу нужны свободный подход и энергия; он осушает область в радиусе шести клеток. Жару смягчают вода, сады и музей.',
                    'A seawall holds water at its own location; a gap remains a passage. A pump needs clear access and power; it drains the area within six cells. Water, gardens and museums soften heatwaves.',
                  )}
                </p>
              </div>
              <ChallengeArt
                className="weather-illustration"
                sheet="newspaper-illustrations-v1.webp"
                index={2}
              />
            </div>
            <h3>{L('Повреждённые объекты', 'Damaged facilities')}</h3>
            {s.buildings
              .filter((b) => (b.damage ?? 0) > 0)
              .map((b) => (
                <div className="repair-row" key={b.id}>
                  <span>
                    {t(CATALOG_NAME(b.kind))} #{b.id} ·{' '}
                    {Math.round(b.damage ?? 0)}%
                  </span>
                  <button
                    disabled={(b.repairUntil ?? 0) > s.tick}
                    onClick={() => act(() => sim.repair(b.id), 'build')}
                  >
                    {(b.repairUntil ?? 0) > s.tick
                      ? L('Ремонт', 'Repairing')
                      : L('Отремонтировать', 'Repair') +
                        ' ' +
                        cash(
                          Math.ceil(
                            (b.purchaseCost ?? 500) *
                              (0.1 + (b.damage ?? 0) / 300),
                          ),
                        )}
                  </button>
                </div>
              ))}
          </div>
        )}
        {tab === 'gods' && sim.challengeUnlocked('gods') && (
          <div className="desk-page">
            <h2>{L('Совет в глубине', 'Council in the depths')}</h2>
            <p>
              {L(
                'Каждой просьбе нужна действующая статуя. Сны, чернильная бездна, раздор и шторм без свидетелей доступны с 20:00 до 08:00. Золотая иллюзия и щит глубин отвечают и днём. После ответа божество отдыхает несколько дней.',
                'Each petition needs an operating statue. Dreams, the ink abyss, discord and the witnessless storm are available from 20:00 to 08:00. Golden illusion and the depths’ shield also answer by day. Gods rest for several days after answering.',
              )}
            </p>
            {isParkDaytime(s.tick) && onFastForward && (
              <div className="night-program-note">
                <strong>{L('Сейчас день · ночные просьбы с 20:00', 'Daytime · night petitions open at 20:00')}</strong>
                <button className="secondary" onClick={onFastForward}>
                  {L('Вернуться на остров · скорость ×4', 'Return to island · speed ×4')}
                </button>
              </div>
            )}
            <label>
              {L('Расследование', 'Investigation')}{' '}
              <select
                value={chosen?.id ?? ''}
                onChange={(e) => setTarget(Number(e.target.value))}
              >
                <option value="">{L('Нет цели', 'No target')}</option>
                {active.map((i) => (
                  <option value={i.id} key={i.id}>
                    {copy(REPORTERS[i.reporter].name)} ·{' '}
                    {copy(PUBLISHERS[i.publisher].name)}
                  </option>
                ))}
              </select>
            </label>
            <div className="god-cards">
              {(['cthulhu', 'moloch', 'dagon'] as const).map(
                (god) => (
                  <section key={god}>
                    <BuildingArt kind="statue" god={god} className="deity-card-art" />
                    <h3>
                      {L(
                        {
                          cthulhu: 'Ктулху',
                          moloch: 'Молох',
                          dagon: 'Дагон',
                        }[god],
                        {
                          cthulhu: 'Cthulhu',
                          moloch: 'Moloch',
                          dagon: 'Dagon',
                        }[god],
                      )}
                    </h3>
                    {Object.entries(PACTS)
                      .filter(([, p]) => p.god === god)
                      .map(([key, p]) => {
                        const issue = pactIssue(
                          sim,
                          key as PactKind,
                          p.target ? (chosen?.id ?? null) : null,
                        );
                        return (
                          <div className="petition" key={key}>
                            <h4>{t(p.name)}</h4>
                            <p>{t(p.description)}</p>
                            <button
                              disabled={!!issue}
                              title={issue ? t(issue) : undefined}
                              onClick={() =>
                                act(
                                  () =>
                                    sim.invokeGod(
                                      key as PactKind,
                                      p.target ? (chosen?.id ?? null) : null,
                                    ),
                                  'seal',
                                )
                              }
                            >
                              {L('Просить', 'Petition')} · {p.cost}{' '}
                              {L('адр.', 'adr.')}
                            </button>
                            {issue && <small>{t(issue)}</small>}
                          </div>
                        );
                      })}
                  </section>
                ),
              )}
            </div>
            <h3>{L('Активные ответы', 'Active answers')}</h3>
            {c.pacts.map((p) => (
              <p key={p.id}>
                {t(PACTS[p.kind as PactKind].name)} ·{' '}
                {Math.max(0, (p.until - s.tick) / DAY_TICKS).toFixed(1)}{' '}
                {L('дн.', 'days')}
              </p>
            ))}
          </div>
        )}
        {tab === 'guests' && (
          <div className="desk-page">
            <h2>{L('Впечатления гостей', 'Guest impressions')}</h2>
            <div className="paper-numbers">
              <div>
                <small>{L('Рекомендации', 'Recommendations')}</small>
                <strong>{Math.round(c.recommendation)}/100</strong>
              </div>
              <div>
                <small>{L('Спрос от отзывов', 'Review demand')}</small>
                <strong>×{reviewDemand(sim).toFixed(2)}</strong>
              </div>
              <div>
                <small>{L('Влияние прессы', 'Press effect')}</small>
                <strong>×{publicationDemand(sim).toFixed(2)}</strong>
              </div>
              <div>
                <small>{L('Повторные брони', 'Return bookings')}</small>
                <strong>{c.bookings.length}</strong>
              </div>
            </div>
            <p>
              {L(
                'Оценка учитывает весь визит, скуку и очереди. Разные развлечения работают лучше повторения одного. Довольные возвращаются с друзьями, занимая реальные места на катерах.',
                'Reviews reflect the entire visit, boredom and queues. Different activities work better than repeating one. Happy guests return with friends, using actual boat seats.',
              )}
            </p>
            {c.campaign.phase !== 'prologue' && <p data-testid="guest-value-rules">
              {L('Ориентир цены входа', 'Admission price guide')}: {cash(resortOffer(sim).fairTicket)} ·{' '}
              {L('Влияние цены на спрос', 'Price effect on demand')}: ×{admissionValue(sim).toFixed(2)}.<br/>
              {L('Без посещения развлечений отзыв не выше 58. Один вид досуга — до 74, два — до 88, три и больше — до 100. Это потолок: скука и очереди снижают итог. Повторение одной услуги не заменяет разнообразия.', 'Without trying an activity, a review cannot exceed 58. One activity type allows up to 74; two up to 88; three or more up to 100. These are ceilings: boredom and queues lower the result. Repeating one service cannot replace variety.')}
            </p>}
            <div className="paper-columns">
              <section>
                <h3>{L('Сейчас на острове', 'On the island now')}</h3>
                <table>
                  <thead>
                    <tr>
                      <th>{L('Гость', 'Guest')}</th>
                      <th>{L('Настроение', 'Mood')}</th>
                      <th>{L('Скука', 'Boredom')}</th>
                      <th>{L('Потрачено', 'Spent')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {s.guests.map((g) => (
                      <tr key={g.id}>
                        <td>
                          {t(g.name)}
                          {(g.experience?.visitNumber ?? 1) > 1 ? ' ↻' : ''}
                        </td>
                        <td>{Math.round(g.happiness)}</td>
                        <td>{Math.round(g.experience?.boredom ?? 0)}</td>
                        <td>{cash(g.experience?.spent ?? 0)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
              <section>
                <h3>{L('Последние отзывы', 'Recent reviews')}</h3>
                {[...c.reviews]
                  .reverse()
                  .slice(0, 20)
                  .map((r) => (
                    <p key={r.id}>
                      <strong>
                        {t(r.name)} · {Math.round(r.score)}/100
                      </strong>
                      <br />
                      {t(r.reason)} · {L('День', 'Day')} {r.day}
                    </p>
                  ))}
              </section>
            </div>
          </div>
        )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
import { CATALOG } from '@/lib/game/content';
function CATALOG_NAME(kind: keyof typeof CATALOG) {
  return CATALOG[kind].name;
}
