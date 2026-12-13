import { useState } from 'react';
import {
  Check,
  ChevronRight,
  Eye,
  Plus,
  ShieldCheck,
  Sparkles,
  Star,
  Wallet,
} from '@/lib/icons';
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

const DISTRICT_ICONS: Record<DistrictId, typeof Wallet> = {
  commerce: Wallet,
  prestige: Star,
  wonder: Sparkles,
  bastion: ShieldCheck,
  sanctum: Eye,
};

function formatBonusRows(id: DistrictId, level: number) {
  const tier = Math.max(0, level - 1);
  if (id === 'commerce') {
    return [
      {
        label: L('Выручка заведений района', 'District venue revenue'),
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
        label: L('Постоянный престиж острова', 'Permanent island prestige'),
        now: `+${tier * 7}`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 7}` : null,
      },
      {
        label: L('Приток состоятельных гостей', 'Guest arrival demand'),
        now: `+${tier * 5}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 5}%` : null,
      },
      {
        label: L('Скорость снятия клейма', 'Daily stigma recovery'),
        now: L(`+${tier}/д`, `+${tier}/d`),
        next: level < MAX_DISTRICT_LEVEL ? L(`+${tier + 1}/д`, `+${tier + 1}/d`) : null,
      },
    ];
  }
  if (id === 'wonder') {
    return [
      {
        label: L('Радость и снятие скуки', 'Joy & boredom relief'),
        now: `+${tier * 12}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 12}%` : null,
      },
      {
        label: L('Вместимость развлечений', 'Attraction capacity'),
        now: `+${tier * 10}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 10}%` : null,
      },
      {
        label: L('Бонус к оценкам отзывов', 'Guest review bonus'),
        now: `+${tier * 4}`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 4}` : null,
      },
    ];
  }
  if (id === 'bastion') {
    return [
      {
        label: L('Мощность энергосети', 'Grid power output'),
        now: `+${tier * 18}%`,
        next: level < MAX_DISTRICT_LEVEL ? `+${(tier + 1) * 18}%` : null,
      },
      {
        label: L('Содержание построек', 'Building upkeep'),
        now: `−${Math.min(36, tier * 9)}%`,
        next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(36, (tier + 1) * 9)}%` : null,
      },
      {
        label: L('Урон от штормов и паводков', 'Storm & flood damage'),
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
      label: L('Усталость последователей', 'Follower fatigue'),
      now: `−${Math.min(40, tier * 10)}%`,
      next: level < MAX_DISTRICT_LEVEL ? `−${Math.min(40, (tier + 1) * 10)}%` : null,
    },
    {
      label: L('Внимание после практик', 'Ritual heat gain'),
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
  act: (fn: () => unknown) => void;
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
      <div className="districts-strip" role="tablist" aria-label={L('Специализации районов', 'District specializations')}>
        {DISTRICT_IDS.map((id) => {
          const d = DISTRICTS[id];
          const lv = districtLevel(s, id);
          const Icon = DISTRICT_ICONS[id];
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
              style={{ '--district-color': d.color } as React.CSSProperties}
              onClick={() => setSelected(id)}
            >
              <div className="district-tab-art">
                <svg viewBox="0 0 512 512" aria-hidden="true" focusable="false">
                  <image href={d.art} width="512" height="512" preserveAspectRatio="xMidYMid slice" />
                </svg>
                <span className="district-lv-badge">
                  {L('Ур.', 'Lv.')} {lv}
                </span>
              </div>
              <div className="district-tab-meta">
                <strong>
                  <Icon size={13} />
                  {L(d.name.ru, d.name.en)}
                </strong>
                <small>{L(d.focusTag.ru, d.focusTag.en)}</small>
              </div>
            </button>
          );
        })}
      </div>

      <section
        className="district-detail"
        style={{ '--district-color': spec.color } as React.CSSProperties}
      >
        <div className="district-hero">
          <div className="district-artwork">
            <svg
              viewBox="0 0 512 512"
              aria-hidden="true"
              focusable="false"
            >
              <image href={spec.art} width="512" height="512" preserveAspectRatio="xMidYMid slice" />
            </svg>
            <span className="district-focus-pill">
              {L(spec.focusTag.ru, spec.focusTag.en)}
            </span>
          </div>
          <div className="district-overview">
            <div className="district-title-row">
              <h3>{L(spec.name.ru, spec.name.en)}</h3>
              <span className="district-level-pill">
                {L('Уровень', 'Level')} {level} / {MAX_DISTRICT_LEVEL}
              </span>
            </div>
            <p className="district-summary">{L(spec.summary.ru, spec.summary.en)}</p>
            <p className="district-occult-note">
              <Eye size={14} />
              <span>{L(spec.occultHint.ru, spec.occultHint.en)}</span>
            </p>
            <div className="district-level-pips" aria-hidden="true">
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
                    onClick={() => act(() => sim.upgradeDistrict(selected))}
                  >
                    <Sparkles size={16} />
                    {L(`Повысить до ур. ${level + 1}`, `Upgrade to Lv. ${level + 1}`)} · ${req.cash.toLocaleString(locale)}
                    {req.essence > 0 ? ` · ${req.essence} ◇` : ''}
                  </button>
                  <small className={issue ? 'district-req-warn' : 'district-req-ok'}>
                    {issue
                      ? t(issue)
                      : L(
                          `Разнообразие выполнено (${stats.distinctOperating}/${req.minDistinct} работающих типов). Постройки района получат золотой декор на карте.`,
                          `Variety met (${stats.distinctOperating}/${req.minDistinct} operating types). District buildings gain gilded 3D plinth accents.`,
                        )}
                  </small>
                </>
              ) : (
                <div className="district-maxed">
                  <Check size={16} />
                  {L(
                    'Максимальный уровень специализации достигнут. Все бонусы активны.',
                    'Maximum specialization reached. Every district bonus is active.',
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="district-buildings-section">
          <div className="district-section-head">
            <h4>
              {L('Постройки в этом районе', 'Buildings in this district')} ({stats.all.length})
            </h4>
            <small>
              {L(
                `Работающих разных типов: ${stats.distinctOperating} · для след. уровня: ${level < MAX_DISTRICT_LEVEL ? req.minDistinct : stats.distinctOperating}`,
                `Distinct operating types: ${stats.distinctOperating} · next tier needs: ${level < MAX_DISTRICT_LEVEL ? req.minDistinct : stats.distinctOperating}`,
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
                      <small>
                        <span className={`mini-dot ${working ? 'good' : 'warn'}`} />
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
                        : L('Открыть', 'Inspect')}
                      <ChevronRight size={14} />
                    </button>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="district-empty">
              {L(
                'В этом районе пока нет построек. Постройте первый объект ниже — он откроет прокачку специализации.',
                'No structures in this district yet. Build one below to start leveling this specialization.',
              )}
            </p>
          )}

          {buildableKinds.length > 0 && (
            <div className="district-palette">
              <h5>
                {L(
                  'Доступные типы построек района (разнообразие открывает уровни)',
                  'Available district building types (variety unlocks higher levels)',
                )}
              </h5>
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
                          {built ? ` · ${L('есть', 'built')}` : ` · ${L('новый тип', 'new type')}`}
                        </small>
                      </span>
                      <Plus size={14} />
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <footer className="district-island-totals">
          <span>
            {L('Выручка набережной', 'Promenade revenue')}: <b>×{bonuses.commerceRevenueMult.toFixed(2)}</b>
          </span>
          <span>
            {L('Престиж элиты', 'Enclave prestige')}: <b>+{bonuses.prestigeFlat}</b>
          </span>
          <span>
            {L('Восторг бухты', 'Wonder joy')}: <b>×{bonuses.wonderHappinessMult.toFixed(2)}</b>
          </span>
          <span>
            {L('Мощность щита', 'Bastion grid')}: <b>×{bonuses.bastionPowerMult.toFixed(2)}</b>
          </span>
          <span>
            {L('Сила святилища', 'Sanctum yield')}: <b>×{bonuses.sanctumEssenceMult.toFixed(2)}</b>
          </span>
        </footer>
      </section>
    </div>
  );
}
