'use client';
import { X } from 'lucide-react';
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
import { getLocale } from '@/lib/game/i18n';
import { featureUnlocked } from '@/lib/game/progression';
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

/**
 * Floating Sector Overview Drawer (triggered from the bottom sculpted arc's Sectors [D] medallion).
 * Replaces the former boxy vertical 9-button left rail to keep the western sea completely open.
 */
export function HudLeftRail({
  sim,
  sectorDrawerOpen,
  onToggleSectorDrawer,
  onSelectDistrict,
}: {
  sim: Simulation;
  sectorDrawerOpen: boolean;
  onToggleSectorDrawer: () => void;
  onSelectDistrict: (id: DistrictId) => void;
}) {
  'use no memo';
  const s = sim.state;
  const locale = getLocale();
  if (!sectorDrawerOpen || !featureUnlocked(s, 'districts')) return null;

  const totalLevels = DISTRICT_IDS.reduce((n, id) => n + districtLevel(s, id), 0);
  const maxTotal = DISTRICT_IDS.length * MAX_DISTRICT_LEVEL;

  return (
    <aside className="cmd-sector-drawer-v2" aria-label={L('Обзор секторов', 'Sector overview')}>
      <header className="cmd-drawer-head">
        <span>
          {L('ОБЗОР СЕКТОРОВ', 'SECTOR OVERVIEW')} ({totalLevels}/{maxTotal})
        </span>
        <button
          type="button"
          className="dock-close-circle"
          aria-label={L('Закрыть обзор секторов', 'Close sector overview')}
          onClick={onToggleSectorDrawer}
        >
          <X size={13} />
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
  );
}
