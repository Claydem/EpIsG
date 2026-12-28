import { useState } from 'react';
import { CATALOG, type BuildingKind } from '@/lib/game/content';
import { L } from '@/lib/game/campaign';
import { getLocale, t } from '@/lib/game/i18n';
import { buildingUnlocked } from '@/lib/game/progression';
import type { Simulation } from '@/lib/game/simulation';
import {
  DISTRICT_IDS,
  DISTRICTS,
  MAX_DISTRICT_LEVEL,
  districtBonuses,
  districtBuildings,
  districtLevel,
  districtUpgradeCost,
  districtUpgradeIssue,
  type DistrictId,
} from '@/lib/game/districts';
import { canUpgrade, upgradePrice } from '@/lib/game/upgrades';
import { BuildingArt } from './BuildingArt';
import { actionSound, type ActionSoundKind } from '@/lib/game/action-sound';

function formatBonusRows(id: DistrictId, level: number) {
  const tier = Math.max(0, level - 1);
  if (id === 'commerce') {
    return [
      {
        label: L('Выручка заведений', 'Venue revenue'),
        now: `+${tier * 14}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 14}%` : null,
      },
      {
        label: L('Затраты на снабжение', 'Supply costs'),
        now: `−${Math.min(40, tier * 8)}%`,
        next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(40, (tier + 1) * 8)}%` : null,
      },
    ];
  }
  if (id === 'prestige') {
    return [
      {
        label: L('Престиж острова', 'Island prestige'),
        now: `+${tier * 7}`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 7}` : null,
      },
      {
        label: L('Спрос гостей', 'Guest demand'),
        now: `+${tier * 5}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 5}%` : null,
      },
      {
        label: L('Снятие клейма', 'Stigma recovery'),
        now: L(`+${tier}/д`, `+${tier}/d`),
        next: level < MAX_DISTRICT_LEVEL ? L(`+${tier + 1}/д`, `+${tier + 1}/d`) : null,
      },
    ];
  }
  if (id === 'wonder') {
    return [
      {
        label: L('Отдача от отдыха', 'Guest enjoyment'),
        now: `+${tier * 12}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 12}%` : null,
      },
      {
        label: L('Вместимость аттракционов', 'Attraction capacity'),
        now: `+${tier * 10}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 10}%` : null,
      },
      {
        label: L('Оценка в отзывах', 'Review score'),
        now: `+${tier * 4}`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 4}` : null,
      },
    ];
  }
  if (id === 'bastion') {
    return [
      {
        label: L('Мощность сети', 'Grid power'),
        now: `+${tier * 18}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 18}%` : null,
      },
      {
        label: L('Содержание построек', 'Building upkeep'),
        now: `−${Math.min(36, tier * 9)}%`,
        next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(36, (tier + 1) * 9)}%` : null,
      },
      {
        label: L('Урон от непогоды', 'Storm damage'),
        now: `−${Math.min(48, tier * 12)}%`,
        next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(48, (tier + 1) * 12)}%` : null,
      },
    ];
  }
  return [
    {
      label: L('Выход адренохрома', 'Adrenochrome yield'),
      now: `+${tier * 16}%`,
      next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 16}%` : null,
    },
    {
      label: L('Усталость общины', 'Follower fatigue'),
      now: `−${Math.min(40, tier * 10)}%`,
      next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(40, (tier + 1) * 10)}%` : null,
    },
    {
      label: L('Внимание после практик', 'Ritual heat'),
      now: `−${Math.min(40, tier * 10)}%`,
      next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(40, (tier + 1) * 10)}%` : null,
    },
  ];
}

export function DistrictsPanel({
  sim,
  act,
  initialDistrict = 'commerce',
  onLocate,
  onBuild,
}: {
  sim: Simulation;
  act: (fn: () => unknown, sfx?: ActionSoundKind) => void;
  initialDistrict?: DistrictId;
  onLocate: (buildingId: number) => void;
  onBuild: (kind: BuildingKind) => void;
}) {
  'use no memo';
  const [selected, setSelected] = useState<DistrictId>(initialDistrict);
  const s = sim.state;
  const spec = DISTRICTS[selected];
  const level = districtLevel(s, selected);
  const stats = districtBuildings(sim, selected);
  const req = districtUpgradeCost(selected, level);
  const issue = districtUpgradeIssue(sim, selected);
  const bonuses = districtBonuses(s);
  const bonusRows = formatBonusRows(selected, level);
  const locale = getLocale();
  const buildableKinds = spec.kinds.filter(
    (k) =>
      CATALOG[k].cost > 0 &&
      k !== 'path' &&
      k !== 'corridor' &&
      buildingUnlocked(s, k),
  );
  const ownedKinds = new Set(stats.all.map((b) => b.kind));

  return (
    <div className="districts-panel">
      <div
        className="districts-strip"
        role="tablist"
        aria-label={L('Сектора острова', 'Island sectors')}
      >
        {DISTRICT_IDS.map((id) => {
          const d = DISTRICTS[id];
          const lv = districtLevel(s, id);
          const active = id === selected;
          const canUp = !districtUpgradeIssue(sim, id);
          return (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={active}
              aria-label={L(d.name.ru, d.name.en)}
              className={`district-tab ${active ? 'active' : ''} ${canUp ? 'ready' : ''}`}
              onClick={() => {
                actionSound('tab');
                setSelected(id);
              }}
            >
              <div className="district-tab-head">
                <span className="district-code">{d.code}</span>
                <span className="district-lv-text">
                  {L('Ур.', 'Lv.')} {lv}/{MAX_DISTRICT_LEVEL}
                </span>
              </div>
              <div className="district-tab-meta">
                <strong>{L(d.name.ru, d.name.en)}</strong>
                <small>{L(d.focusTag.ru, d.focusTag.en)}</small>
              </div>
            </button>
          );
        })}
      </div>

      <section className="district-detail">
        <div className="district-hero">
          <div className="district-artwork">
            <svg viewBox="0 0 512 512" aria-hidden="true" focusable="false">
              <image
                href={spec.art}
                width="512"
                height="512"
                preserveAspectRatio="xMidYMid slice"
              />
            </svg>
          </div>
          <div className="district-overview">
            <div className="district-title-row">
              <div>
                <span className="district-kicker">
                  {L(`Сектор ${spec.code}`, `Sector ${spec.code}`)} · {L(spec.focusTag.ru, spec.focusTag.en)}
                </span>
                <h3>{L(spec.name.ru, spec.name.en)}</h3>
              </div>
              <span className="district-level-box">
                {L('Уровень', 'Level')} {level} / {MAX_DISTRICT_LEVEL}
              </span>
            </div>
            <p className="district-summary">{L(spec.summary.ru, spec.summary.en)}</p>
            <div className="district-level-bar" aria-hidden="true">
              {Array.from({ length: MAX_DISTRICT_LEVEL }, (_, i) => (
                <span key={i} className={i < level ? 'filled' : ''} />
              ))}
            </div>
            <dl className="district-bonuses">
              {bonusRows.map((row) => (
                <div key={row.label}>
                  <dt>{row.label}</dt>
                  <dd>
                    <strong>{row.now}</strong>
                    {row.next && <em> → {row.next}</em>}
                  </dd>
                </div>
              ))}
            </dl>
            <div className="district-upgrade-bar">
              {level < MAX_DISTRICT_LEVEL ? (
                <>
                  <button
                    type="button"
                    className="primary district-upgrade-btn"
                    disabled={!!issue}
                    onClick={() => act(() => sim.upgradeDistrict(selected), 'upgrade')}
                  >
                    {L(`Повысить до уровня ${level + 1}`, `Raise to level ${level + 1}`)} · $
                    {req.cash.toLocaleString(locale)}
                    {req.essence > 0 ? ` · ${req.essence} ◇` : ''}
                  </button>
                  <small className={issue ? 'district-req-warn' : 'district-req-ok'}>
                    {issue
                      ? t(issue)
                      : L(
                          `Требование выполнено: работающих типов в секторе ${stats.distinctOperating} из ${req.minDistinct}.`,
                          `Requirement met: ${stats.distinctOperating} of ${req.minDistinct} distinct operating types.`,
                        )}
                  </small>
                </>
              ) : (
                <p className="district-maxed">
                  {L(
                    'Максимальный уровень сектора достигнут.',
                    'Maximum sector level reached.',
                  )}
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="district-buildings-section">
          <div className="district-section-head">
            <h4>
              {L('Объекты сектора', 'Sector facilities')} ({stats.all.length})
            </h4>
            <small>
              {L(
                `Разных работающих типов: ${stats.distinctOperating}${level < MAX_DISTRICT_LEVEL ? ` · нужно для ур. ${level + 1}: ${req.minDistinct}` : ''}`,
                `Distinct operating types: ${stats.distinctOperating}${level < MAX_DISTRICT_LEVEL ? ` · needed for lv. ${level + 1}: ${req.minDistinct}` : ''}`,
              )}
            </small>
          </div>

          {stats.all.length > 0 ? (
            <div className="district-owned-list">
              {stats.all.map((b) => {
                const status = sim.status(b);
                const working = status === 'Работает';
                const upgradeable = sim.challengeUnlocked('upgrades') && canUpgrade(b);
                return (
                  <div className="district-owned-card" key={b.id}>
                    <div className="district-owned-thumb">
                      <BuildingArt kind={b.kind} god={b.god} level={b.level} />
                    </div>
                    <div className="district-owned-info">
                      <strong>{t(CATALOG[b.kind].name)}</strong>
                      <small className={working ? 'status-ok' : 'status-warn'}>
                        {t(status)} · {L('Ур.', 'Lv.')} {b.level}/3
                        {b.earned > 0 ? ` · $${Math.round(b.earned).toLocaleString(locale)}` : ''}
                      </small>
                    </div>
                    <button
                      type="button"
                      className="secondary district-focus-btn"
                      onClick={() => onLocate(b.id)}
                    >
                      {upgradeable
                        ? L(`Улучшить (${upgradePrice(b)} ◇)`, `Upgrade (${upgradePrice(b)} ◇)`)
                        : L('Открыть', 'Open')}
                    </button>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="district-empty">
              {L(
                'В этом секторе пока нет построек.',
                'There are no buildings in this sector yet.',
              )}
            </p>
          )}

          {buildableKinds.length > 0 && (
            <div className="district-palette">
              <h5>{L('Доступные постройки сектора', 'Available sector buildings')}</h5>
              <div className="district-kind-chips">
                {buildableKinds.map((kind) => {
                  const built = ownedKinds.has(kind);
                  return (
                    <button
                      key={kind}
                      type="button"
                      className={`district-kind-chip ${built ? 'built' : ''}`}
                      onClick={() => onBuild(kind)}
                    >
                      <span className="district-chip-art">
                        <BuildingArt kind={kind} />
                      </span>
                      <span>
                        <strong>{t(CATALOG[kind].name)}</strong>
                        <small>
                          ${sim.buildCost(kind).toLocaleString(locale)}
                          {built ? ` · ${L('построено', 'built')}` : ''}
                        </small>
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <footer className="district-island-totals">
          <span>
            {L('Выручка', 'Revenue')}: <b>×{bonuses.commerceRevenueMult.toFixed(2)}</b>
          </span>
          <span>
            {L('Престиж', 'Prestige')}: <b>+{bonuses.prestigeFlat}</b>
          </span>
          <span>
            {L('Досуг', 'Leisure')}: <b>×{bonuses.wonderHappinessMult.toFixed(2)}</b>
          </span>
          <span>
            {L('Сеть', 'Grid')}: <b>×{bonuses.bastionPowerMult.toFixed(2)}</b>
          </span>
          <span>
            {L('Орден', 'Order')}: <b>×{bonuses.sanctumEssenceMult.toFixed(2)}</b>
          </span>
        </footer>
      </section>
    </div>
  );
}
