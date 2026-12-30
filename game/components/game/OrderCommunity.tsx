import { useState } from 'react';
import { MapPin } from 'lucide-react';
import type { Simulation } from '@/lib/game/simulation';
import type { BuildingKind } from '@/lib/game/content';
import { L } from '@/lib/game/campaign';
import { t } from '@/lib/game/i18n';
import { isRitualNight } from '@/lib/game/daylight';
import {
  STATUE_CAPACITY,
  type OrderRole,
  type OrderTrait,
  type OrderStudy,
  type OrderActivity,
  type OrderReason,
} from '@/lib/game/order';
import {
  communitySummary,
  ORDER_ROLES,
  ORDER_STUDIES,
  STUDY_COST,
} from '@/lib/game/community';
import { CircularDialRing, StudySigil } from './HudOrnaments';

const roleName = (v: OrderRole) =>
  ({
    worship: L('Служение', 'Worship'),
    archive: L('Исследования', 'Research'),
    caretaker: L('Забота об общине', 'Community care'),
    rest: L('Отдых', 'Rest'),
  })[v];
const traitName = (v: OrderTrait) =>
  ({
    devout: L('Ревностный · +10% к служению', 'Devout · +10% worship yield'),
    scholar: L('Архивист · +25% к исследованиям', 'Scholar · +25% research'),
    sociable: L(
      'Общительный · доволен заботой об общине',
      'Sociable · enjoys community care',
    ),
    quiet: L(
      'Тихоня · особенно нуждается в покоях',
      'Quiet · especially values proper quarters',
    ),
  })[v];
const activityName = (v: OrderActivity) =>
  ({
    praying: L('У статуи', 'At the shrine'),
    researching: L('В архиве', 'In the archive'),
    caring: L('В зале собраний', 'In the assembly hall'),
    resting: L('Отдыхает', 'Resting'),
    waiting: L(
      'Ожидает рабочего места или исследования',
      'Waiting for a workplace or study',
    ),
  })[v];
const studyName = (v: OrderStudy) =>
  ({
    routine: L('Бережный распорядок', 'Sustainable routine'),
    liturgy: L('Согласованная литургия', 'Coordinated liturgy'),
    hospitality: L('Искусство отдыха', 'The art of rest'),
  })[v];
const studyEffect = (v: OrderStudy) =>
  ({
    routine: L(
      'Усталость за полную ночь работы: 25 → 20.',
      'Fatigue per full working night: 25 → 20.',
    ),
    liturgy: L(
      'Выход адренохрома от служения +10%.',
      'Adrenochrome from worship +10%.',
    ),
    hospitality: L(
      'Восстановление в покоях +20%.',
      'Recovery in quarters +20%.',
    ),
  })[v];
const reasonName = (v: OrderReason) =>
  ({
    beds: L('Есть место в покоях: +2', 'A place in the quarters: +2'),
    noBeds: L(
      'Нет места в покоях: −3 (тихоня: −4)',
      'No place in the quarters: −3 (quiet: −4)',
    ),
    tired: L('Сильная усталость: −3', 'High fatigue: −3'),
    calling: L('Подходящее занятие: +1', 'A fitting role: +1'),
    care: L('Забота общины: +1', 'Community care: +1'),
    settling: L(
      'Первые три дня: без штрафов за быт',
      'First three days: no living-condition penalties',
    ),
  })[v];

export function OrderCommunity({
  sim,
  act,
  onBuild,
  onLocate,
  focusId = null,
}: {
  sim: Simulation;
  act: (fn: () => unknown) => void;
  onBuild: (kind: BuildingKind) => void;
  onLocate: (id: number) => void;
  focusId?: number | null;
}) {
  'use no memo';
  const s = sim.state,
    community = s.order.community!,
    summary = communitySummary(sim);
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(
    Math.max(
      0,
      Math.floor(s.order.followers.findIndex((f) => f.id === focusId) / 6),
    ),
  );
  const people = s.order.followers.filter((f) =>
    (f.customName ? f.name : t(f.name)).toLocaleLowerCase().includes(query.toLocaleLowerCase()),
  );
  const pages = Math.max(1, Math.ceil(people.length / 6)),
    current = Math.min(page, pages - 1);
  const rows = people.slice(current * 6, current * 6 + 6);
  const totalPlaces =
    s.buildings.filter((b) => b.kind === 'statue').length * STATUE_CAPACITY;
  const restingCount = s.order.followers.filter(
    (f) =>
      f.life?.activity === 'resting' &&
      s.buildings.some((b) => b.id === f.life?.workplaceId && b.kind === 'quarters'),
  ).length;
  const loyaltyVal = Math.round(summary.loyalty);

  const followersPct = totalPlaces > 0 ? Math.round((s.order.followers.length / totalPlaces) * 100) : 0;
  const bedsPct = summary.beds > 0 ? Math.round((Math.min(restingCount || s.order.followers.length, summary.beds) / summary.beds) * 100) : 0;
  const desksPct = summary.desks > 0 ? Math.round((summary.archivists / summary.desks) * 100) : 0;

  return (
    <div className="order-community order-community-v2">
      {/* 4 Sculpted Circular Progress Rings (Concept 2 Bottom-Left) */}
      <div className="community-rings-v2">
        <div className="comm-ring-item">
          <CircularDialRing pct={followersPct} tone="violet" size={58}>
            <span className="ring-val">{s.order.followers.length}</span>
          </CircularDialRing>
          <div className="comm-ring-meta">
            <small>{L('Последователи', 'Followers')}</small>
            <strong>
              {s.order.followers.length}/{totalPlaces}
            </strong>
          </div>
        </div>

        <div className="comm-ring-item">
          <CircularDialRing pct={bedsPct} tone="brass" size={58}>
            <span className="ring-val">{summary.beds}</span>
          </CircularDialRing>
          <div className="comm-ring-meta">
            <small>{L('Места отдыха', 'Rest places')}</small>
            <strong>
              {restingCount}/{summary.beds}
            </strong>
          </div>
        </div>

        <div className="comm-ring-item">
          <CircularDialRing pct={desksPct} tone="cyan" size={58}>
            <span className="ring-val">{summary.archivists}</span>
          </CircularDialRing>
          <div className="comm-ring-meta">
            <small>{L('Архив / столы', 'Archive / desks')}</small>
            <strong>
              {summary.archivists}/{summary.desks}
            </strong>
          </div>
        </div>

        <div className="comm-ring-item">
          <CircularDialRing pct={loyaltyVal} tone={loyaltyVal >= 60 ? 'emerald' : loyaltyVal >= 35 ? 'brass' : 'crimson'} size={58}>
            <span className="ring-val">{loyaltyVal}</span>
          </CircularDialRing>
          <div className="comm-ring-meta">
            <small>{L('Лояльность', 'Loyalty')}</small>
            <strong>{loyaltyVal}/100</strong>
          </div>
        </div>
      </div>

      {/* Streamlined Night Shift Bar */}
      <div className="order-schedule order-schedule-v2">
        <div className="schedule-top-v2">
          <div>
            <strong>
              {isRitualNight(s.tick)
                ? L('НОЧНАЯ СМЕНА (20:00–08:00)', 'NIGHT SHIFT (20:00–08:00)')
                : L('ДНЕВНОЙ ОТДЫХ (08:00–20:00)', 'DAYTIME REST (08:00–20:00)')}
            </strong>
            <small className="schedule-yield-line">
              {L('За прошлую ночь', 'Last night')}: <b>{community.lastYield}</b> {L('адренохрома', 'adrenochrome')}
            </small>
          </div>
          <div className="order-actions">
            <button type="button" onClick={() => onBuild('quarters')}>
              {L('Построить покои · $750', 'Build quarters · $750')}
            </button>
            <button type="button" onClick={() => onBuild('library')}>
              {L('Построить архив · $900', 'Build archive · $900')}
            </button>
          </div>
        </div>

        <label className="schedule-check-v2">
          <input
            type="checkbox"
            checked={community.autoRest}
            onChange={(e) => act(() => sim.setOrderRest(e.target.checked))}
          />
          {L(
            'Автоматический отдых при усталости 70; возврат к работе при 30',
            'Automatic rest at 70 fatigue; return to work at 30',
          )}
        </label>

        {summary.beds < s.order.followers.length && (
          <p className="order-warning">
            {L(
              'Мест отдыха не хватает. На полу усталость проходит медленнее; после привыкания снижается лояльность.',
              'There are not enough beds. Resting on the floor is slower; loyalty falls after the settling-in period.',
            )}
          </p>
        )}
      </div>

      {/* 3 Circular Engraved Order Knowledge Seals (Concept 2) */}
      <details className="order-research order-research-v2" open>
        <summary>
          {L('ЗНАНИЯ ОРДЕНА', 'ORDER KNOWLEDGE')} · {community.completed.length}/3
        </summary>
        <p className="order-intro-mini">
          {L(
            'Один исследователь даёт 3 ед. прогресса за полную ночь. Завершённые знания сохраняются после краха.',
            'One researcher contributes 3 progress per full night. Completed knowledge survives the collapse.',
          )}
        </p>
        <div className="order-studies order-studies-v2">
          {ORDER_STUDIES.map((study) => {
            const done = community.completed.includes(study);
            const active = community.study === study;
            const prog = community.progress[study];
            const cost = STUDY_COST[study];
            const pct = Math.min(100, Math.round((prog / Math.max(1, cost)) * 100));
            return (
              <article
                key={study}
                className={`study-seal-card ${done ? 'study-done' : active ? 'study-active' : ''}`}
              >
                <div className="study-seal-head">
                  <CircularDialRing
                    pct={done ? 100 : pct}
                    tone={done ? 'emerald' : active ? 'brass' : 'violet'}
                    size={46}
                  >
                    <StudySigil study={study} />
                  </CircularDialRing>
                  <div className="study-seal-copy">
                    <strong>{studyName(study)}</strong>
                    <p>{studyEffect(study)}</p>
                  </div>
                </div>
                <div className="study-seal-foot">
                  <small>
                    {prog.toFixed(1)} / {cost}
                  </small>
                  <button
                    type="button"
                    disabled={done || active}
                    onClick={() => act(() => sim.setOrderStudy(study))}
                  >
                    {done
                      ? L('Изучено', 'Completed')
                      : active
                        ? L('Активно', 'Active')
                        : L('Изучать', 'Select')}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
        {!!community.study && (
          <button
            type="button"
            className="text-button"
            onClick={() => act(() => sim.setOrderStudy(null))}
          >
            {L('Приостановить исследования', 'Pause research')}
          </button>
        )}
      </details>

      {/* Follower Roster */}
      <label className="order-search">
        {L('Найти последователя', 'Find a follower')}
        <input
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setPage(0);
          }}
          placeholder={L('Имя', 'Name')}
        />
      </label>
      {!s.order.followers.length && (
        <p className="order-intro">
          {L(
            'Первые последователи появятся после успешной ночной программы. Роли откроются в их карточках.',
            'Your first followers arrive after a successful night programme. Assign roles in their cards.',
          )}
        </p>
      )}
      {rows.map((f) => {
        const life = f.life!;
        return (
          <article
            className={`order-person ${f.id === focusId ? 'order-person-selected' : ''}`}
            key={f.id}
          >
            <div className="order-person-title">
              <strong data-localize="off">{f.customName ? f.name : t(f.name)}</strong>
              <span>{traitName(life.trait)}</span>
              <button type="button" onClick={() => onLocate(life.workplaceId ?? f.statueId)}>
                <MapPin size={12} style={{ display: 'inline', verticalAlign: '-2px', marginRight: 3 }} />
                {L('Показать', 'Locate')}
              </button>
            </div>
            <div className="order-person-stats">
              <div className="order-stat-meter">
                <span>
                  {L('Лояльность', 'Loyalty')}: <b>{Math.round(life.loyalty)}</b>/100
                </span>
                <div className="order-meter-track" aria-hidden="true">
                  <span
                    className="order-meter-fill loyalty"
                    style={{ width: `${Math.max(0, Math.min(100, Math.round(life.loyalty)))}%` }}
                  />
                </div>
              </div>
              <div className="order-stat-meter">
                <span>
                  {L('Усталость', 'Fatigue')}: <b>{Math.round(life.fatigue)}</b>/100
                </span>
                <div className="order-meter-track" aria-hidden="true">
                  <span
                    className="order-meter-fill fatigue"
                    style={{ width: `${Math.max(0, Math.min(100, Math.round(life.fatigue)))}%` }}
                  />
                </div>
              </div>
              <span className="order-person-activity">{activityName(life.activity)}</span>
            </div>
            <label>
              {L('Роль', 'Role')}
              <select
                aria-label={L('Роль', 'Role')}
                value={life.role}
                onChange={(e) =>
                  act(() =>
                    sim.setFollowerRole(f.id, e.target.value as OrderRole),
                  )
                }
              >
                {ORDER_ROLES.map((role) => (
                  <option
                    key={role}
                    value={role}
                    disabled={
                      role === 'archive' &&
                      life.role !== 'archive' &&
                      summary.archivists >= summary.desks
                    }
                  >
                    {roleName(role)}
                  </option>
                ))}
              </select>
            </label>
            <details>
              <summary>
                {L('Причины лояльности и имя', 'Loyalty reasons and name')}
              </summary>
              <ul>
                {life.reasons.map((r) => (
                  <li key={r}>{reasonName(r)}</li>
                ))}
              </ul>
              <small>
                {L(
                  'Причины обновляются на рассвете. Лояльность ниже 30 снижает доход, выше 80 повышает его.',
                  'Reasons update at dawn. Loyalty below 30 reduces yield; above 80 increases it.',
                )}
              </small>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const name = new FormData(e.currentTarget).get('name');
                  if (typeof name === 'string')
                    act(() => sim.renameFollower(f.id, name));
                }}
              >
                <label htmlFor={`follower-name-${f.id}`}>
                  {L('Имя в ордене', 'Order name')}
                </label>
                <input
                  id={`follower-name-${f.id}`}
                  name="name"
                  maxLength={32}
                  defaultValue={f.name}
                  required
                />
                <button type="submit">{L('Сохранить имя', 'Save name')}</button>
              </form>
            </details>
          </article>
        );
      })}
      <nav
        className="order-pagination"
        aria-label={L('Страницы последователей', 'Follower pages')}
      >
        <button type="button" disabled={!current} onClick={() => setPage(current - 1)}>
          {L('Назад', 'Previous')}
        </button>
        <span>
          {current + 1}/{pages} · {people.length}
        </span>
        <button
          type="button"
          disabled={current + 1 >= pages}
          onClick={() => setPage(current + 1)}
        >
          {L('Далее', 'Next')}
        </button>
      </nav>
    </div>
  );
}
