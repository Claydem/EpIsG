'use client';
import {
  Briefcase,
  CircleHelp,
  Compass,
  Hammer,
  Landmark,
  Map,
  Star,
  Users,
  Wallet,
  X,
} from 'lucide-react';
import { L } from '@/lib/game/campaign';
import {
  DISTRICT_IDS,
  DISTRICTS,
  MAX_DISTRICT_LEVEL,
  districtBuildings,
  districtLevel,
  districtUpgradeCost,
  districtUpgradeIssue,
  type DistrictId,
} from '@/lib/game/districts';
import { getLocale, t } from '@/lib/game/i18n';
import {
  FEATURE_STAGE,
  featureUnlocked,
  lockedReason,
  type Feature,
} from '@/lib/game/progression';
import type { Simulation } from '@/lib/game/simulation';

function sectorHeadlineStat(id: DistrictId, level: number, sim: Simulation) {
  const tier = Math.max(0, level - 1);
  if (id === 'commerce') {
    return tier > 0
      ? L(`Выручка: +${tier * 14}%`, `Revenue: +${tier * 14}%`)
      : L('Выручка и снабжение', 'Revenue & supply');
  }
  if (id === 'prestige') {
    const vips = sim.state.vip.filter((v) => v.status === 'member').length;
    return vips > 0
      ? L(`Престиж +${tier * 7} · VIP: ${vips}`, `Prestige +${tier * 7} · VIPs: ${vips}`)
      : L(`Престиж: +${tier * 7}`, `Prestige: +${tier * 7}`);
  }
  if (id === 'wonder') {
    return tier > 0
      ? L(`Впечатления: +${tier * 12}%`, `Enjoyment: +${tier * 12}%`)
      : L('Досуг и отзывы', 'Leisure & reviews');
  }
  if (id === 'bastion') {
    return tier > 0
      ? L(`Сеть: +${tier * 18}%`, `Grid: +${tier * 18}%`)
      : L('Энергия и защита', 'Grid & defense');
  }
  return tier > 0
    ? L(`Выход: +${tier * 16}%`, `Yield: +${tier * 16}%`)
    : L('Служение и прикрытие', 'Worship & cover');
}

export function HudLeftRail({
  sim,
  shopOpen,
  sectorDrawerOpen,
  layer,
  guided,
  onToggleShop,
  onToggleSectorDrawer,
  onSelectDistrict,
  onOpenWindow,
}: {
  sim: Simulation;
  shopOpen: boolean;
  sectorDrawerOpen: boolean;
  layer: 'surface' | 'underground';
  guided: (target: string, extra?: string) => string;
  onToggleShop: () => void;
  onToggleSectorDrawer: () => void;
  onSelectDistrict: (id: DistrictId) => void;
  onOpenWindow: (
    name: 'budget' | 'club' | 'vip' | 'territory' | 'buildings' | 'community' | 'help',
  ) => void;
}) {
  'use no memo';
  const s = sim.state;
  const locale = getLocale();
  const unlocked = (f: Feature) => featureUnlocked(s, f);
  const expansionFeature: Feature = layer === 'underground' ? 'underground' : 'territory';
  const canExpand = unlocked(expansionFeature);
  const totalLevels = DISTRICT_IDS.reduce((n, id) => n + districtLevel(s, id), 0);
  const maxTotal = DISTRICT_IDS.length * MAX_DISTRICT_LEVEL;
  const anyDistrictReady =
    unlocked('districts') && DISTRICT_IDS.some((id) => !districtUpgradeIssue(sim, id));

  return (
    <div className="cmd-left-cluster">
      <nav className="cmd-rail" aria-label="Управление островом">
        <button
          type="button"
          className={guided('shop', `cmd-rail-btn ${shopOpen ? 'active' : ''}`)}
          aria-label="Магазин построек"
          title={L('Строительство [B]', 'Build [B]')}
          onClick={onToggleShop}
        >
          <kbd>B</kbd>
          <Hammer size={18} />
          <span>{L('Стройка', 'Build')}</span>
        </button>

        <button
          type="button"
          className={guided(
            'districts',
            `cmd-rail-btn ${sectorDrawerOpen ? 'active' : ''} ${anyDistrictReady ? 'has-ready' : ''}`,
          )}
          aria-label={L('Сектора острова', 'Island sectors')}
          title={
            unlocked('districts')
              ? L('Обзор секторов [D]', 'Sector overview [D]')
              : t(lockedReason(FEATURE_STAGE.districts))
          }
          disabled={!unlocked('districts')}
          onClick={onToggleSectorDrawer}
        >
          <kbd>D</kbd>
          <Compass size={18} />
          <span>{L('Сектора', 'Sectors')}</span>
        </button>

        <button
          type="button"
          className={guided('club', 'cmd-rail-btn')}
          aria-label="Тайный клуб"
          title={unlocked('club') ? L('Тайный клуб и практики [O]', 'Secret club & order [O]') : t(lockedReason(4))}
          disabled={!unlocked('club')}
          onClick={() => onOpenWindow('club')}
        >
          <kbd>O</kbd>
          <Landmark size={18} />
          <span>{L('Орден', 'Order')}</span>
        </button>

        {unlocked('underground') && (
          <button
            type="button"
            className="cmd-rail-btn"
            aria-label={L('Община ордена', 'Order community')}
            title={L('Община ордена [C]', 'Order community [C]')}
            onClick={() => onOpenWindow('community')}
          >
            <kbd>C</kbd>
            <Users size={18} />
            <span>{L('Община', 'Circle')}</span>
          </button>
        )}

        <button
          type="button"
          className={guided('vip', 'cmd-rail-btn')}
          aria-label="Знаменитости"
          title={unlocked('vip') ? L('Знаменитости [V]', 'VIPs [V]') : t(lockedReason(6))}
          disabled={!unlocked('vip')}
          onClick={() => onOpenWindow('vip')}
        >
          <kbd>V</kbd>
          <Star size={18} />
          <span>VIP</span>
        </button>

        <button
          type="button"
          className="cmd-rail-btn"
          aria-label={L('Постройки и кадры', 'Facilities & staff')}
          title={L('Постройки острова [S]', 'Island buildings [S]')}
          disabled={!s.started}
          onClick={() => onOpenWindow('buildings')}
        >
          <kbd>S</kbd>
          <Briefcase size={18} />
          <span>{L('Объекты', 'Objects')}</span>
        </button>

        <button
          type="button"
          className={guided('budget', 'cmd-rail-btn')}
          aria-label="Финансовый отчёт"
          title={unlocked('budget') ? L('Финансы и штат [F]', 'Finance & staff [F]') : t(lockedReason(3))}
          disabled={!unlocked('budget')}
          onClick={() => onOpenWindow('budget')}
        >
          <kbd>F</kbd>
          <Wallet size={18} />
          <span>{L('Финансы', 'Finance')}</span>
        </button>

        <button
          type="button"
          className={guided('territory', 'cmd-rail-btn')}
          aria-label="Расширить территорию"
          title={
            canExpand
              ? layer === 'surface'
                ? L('Расширить остров [M]', 'Expand island [M]')
                : L('Купить подземную комнату [M]', 'Buy underground chamber [M]')
              : t(lockedReason(FEATURE_STAGE[expansionFeature]))
          }
          disabled={!canExpand}
          onClick={() => onOpenWindow('territory')}
        >
          <kbd>M</kbd>
          <Map size={18} />
          <span>{layer === 'surface' ? L('Карта', 'Land') : L('Залы', 'Rooms')}</span>
        </button>

        <div className="cmd-rail-sep" />

        <button
          type="button"
          className="cmd-rail-btn cmd-rail-help"
          aria-label="Управление и правила"
          title={L('Управление и правила', 'Controls and rules')}
          onClick={() => onOpenWindow('help')}
        >
          <CircleHelp size={16} />
        </button>
      </nav>

      {sectorDrawerOpen && unlocked('districts') && (
        <aside className="cmd-sector-drawer" aria-label={L('Обзор секторов', 'Sector overview')}>
          <header className="cmd-drawer-head">
            <span>
              {L('ОБЗОР СЕКТОРОВ', 'SECTOR OVERVIEW')} ({totalLevels}/{maxTotal})
            </span>
            <button
              type="button"
              className="cmd-icon-btn"
              aria-label={L('Закрыть обзор секторов', 'Close sector overview')}
              onClick={onToggleSectorDrawer}
            >
              <X size={14} />
            </button>
          </header>
          <div className="cmd-sector-list">
            {DISTRICT_IDS.map((id) => {
              const spec = DISTRICTS[id];
              const lv = districtLevel(s, id);
              const stats = districtBuildings(sim, id);
              const req = districtUpgradeCost(id, lv);
              const ready = lv < MAX_DISTRICT_LEVEL && !districtUpgradeIssue(sim, id);
              return (
                <button
                  key={id}
                  type="button"
                  aria-label={`${spec.code}. ${L(spec.name.ru, spec.name.en)}`}
                  className={`cmd-sector-row ${ready ? 'ready' : ''}`}
                  onClick={() => onSelectDistrict(id)}
                >
                  <div className="cmd-sector-thumb">
                    <svg viewBox="0 0 512 512" aria-hidden="true" focusable="false">
                      <image
                        href={spec.art}
                        width="512"
                        height="512"
                        preserveAspectRatio="xMidYMid slice"
                      />
                    </svg>
                  </div>
                  <div className="cmd-sector-body">
                    <div className="cmd-sector-title">
                      <strong>
                        {spec.code}. {L(spec.name.ru, spec.name.en)}
                      </strong>
                      <span className="cmd-sector-lv">
                        {L('Ур.', 'Lvl')} {lv}/{MAX_DISTRICT_LEVEL}
                      </span>
                    </div>
                    <small className="cmd-sector-stat">
                      {sectorHeadlineStat(id, lv, sim)}
                    </small>
                    <small className={`cmd-sector-sub ${ready ? 'upgrade-ready' : ''}`}>
                      {ready
                        ? L(
                            `Повысить · $${req.cash.toLocaleString(locale)}`,
                            `Upgrade · $${req.cash.toLocaleString(locale)}`,
                          )
                        : L(
                            `Объектов: ${stats.all.length} (раб. типов: ${stats.distinctOperating})`,
                            `Facilities: ${stats.all.length} (active types: ${stats.distinctOperating})`,
                          )}
                    </small>
                  </div>
                </button>
              );
            })}
          </div>
        </aside>
      )}
    </div>
  );
}
