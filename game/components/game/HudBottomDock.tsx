'use client';
import { ArrowDown, ArrowLeftRight, LockKeyhole, X } from 'lucide-react';
import { L } from '@/lib/game/campaign';
import {
  CATALOG,
  CATEGORY_NAMES,
  type BuildingKind,
  type Category,
  type Layer,
} from '@/lib/game/content';
import {
  DISTRICT_IDS,
  DISTRICTS,
  buildingDistrict,
  districtLevel,
  type DistrictId,
} from '@/lib/game/districts';
import { getLocale, t } from '@/lib/game/i18n';
import {
  BUILDING_STAGE,
  buildingUnlocked,
  featureUnlocked,
  lockedReason,
} from '@/lib/game/progression';
import { buildingLimit } from '@/lib/game/limits';
import type { Simulation } from '@/lib/game/simulation';
import { BuildingArt } from './BuildingArt';

const CATEGORY_HOTKEYS: Record<Category, string> = {
  paths: 'Q',
  services: 'W',
  leisure: 'E',
  nature: 'R',
  cult: 'T',
  megaprojects: 'Y',
};

function formatMoney(n: number) {
  return `${n < 0 ? '−' : ''}$${Math.abs(Math.round(n)).toLocaleString(getLocale())}`;
}

export function HudBottomDock({
  sim,
  layer,
  shopOpen,
  shopMode,
  category,
  shopDistrict,
  tool,
  guided,
  onChangeLayer,
  onChooseRoom,
  onSetShopMode,
  onSetCategory,
  onSetShopDistrict,
  onSelectBuilding,
  onCloseShop,
  onOpenClub,
}: {
  sim: Simulation;
  layer: Layer;
  shopOpen: boolean;
  shopMode: 'category' | 'district';
  category: Category;
  shopDistrict: DistrictId;
  tool: BuildingKind | null;
  guided: (target: string, extra?: string) => string;
  onChangeLayer: (next: Layer) => void;
  onChooseRoom: (id: number) => void;
  onSetShopMode: (m: 'category' | 'district') => void;
  onSetCategory: (c: Category) => void;
  onSetShopDistrict: (d: DistrictId) => void;
  onSelectBuilding: (kind: BuildingKind, god?: 'cthulhu' | 'moloch' | 'dagon') => void;
  onCloseShop: () => void;
  onOpenClub: () => void;
}) {
  'use no memo';
  const s = sim.state;
  const undergroundUnlocked = featureUnlocked(s, 'underground');
  const clubUnlocked = featureUnlocked(s, 'club');
  const districtsUnlocked = featureUnlocked(s, 'districts');
  const limitReached = s.buildings.length >= buildingLimit(sim.worldProfile);

  const visibleCategories = (Object.keys(CATEGORY_NAMES) as Category[]).filter(
    (c) =>
      c !== 'megaprojects' ||
      Object.values(CATALOG).some(
        (d) => d.category === 'megaprojects' && buildingUnlocked(s, d.id),
      ),
  );

  const items = Object.values(CATALOG)
    .filter(
      (d) =>
        d.cost > 0 &&
        d.id !== 'path' &&
        d.id !== 'corridor' &&
        (shopMode === 'category' || !districtsUnlocked
          ? d.category === category
          : buildingDistrict(d.id) === shopDistrict),
    )
    .flatMap((d) =>
      (d.id === 'statue' ? (['cthulhu', 'moloch', 'dagon'] as const) : [undefined]).map(
        (god) => ({ ...d, god }),
      ),
    );

  return (
    <div className="cmd-bottom-center">
      {/* Dual Layer Switcher with Center Occult Medallion */}
      <div className="cmd-layer-bar">
        <button
          type="button"
          className={`cmd-layer-btn surface ${layer === 'surface' ? 'active' : ''}`}
          aria-pressed={layer === 'surface'}
          onClick={() => onChangeLayer('surface')}
        >
          <kbd>F1</kbd>
          <span className="cmd-layer-label">
            <strong>{L('ПОВЕРХНОСТЬ', 'SURFACE OPERATIONS')}</strong>
            <small>{L('Курорт', 'Resort')}</small>
          </span>
          <ArrowLeftRight size={13} className="cmd-layer-arrow" />
        </button>

        <button
          type="button"
          className={`cmd-occult-seal ${undergroundUnlocked ? 'unlocked' : 'locked'}`}
          title={
            clubUnlocked
              ? L('Тайный клуб ордена [O]', 'Secret Order club [O]')
              : t(lockedReason(4))
          }
          aria-label={L('Тайный клуб', 'Secret club')}
          disabled={!clubUnlocked}
          onClick={onOpenClub}
        >
          {/* eslint-disable-next-line nextjs/no-img-element -- Local Cycles-baked UI medallion. */}
          <img
            className="cmd-seal-ammonite"
            src="/art/ui/ammonite-medallion.png"
            alt=""
            aria-hidden="true"
          />
          {!undergroundUnlocked && (
            <span className="cmd-seal-lock" aria-hidden="true">
              <LockKeyhole size={11} />
            </span>
          )}
        </button>

        <button
          type="button"
          className={`cmd-layer-btn underground ${layer === 'underground' ? 'active' : ''}`}
          aria-pressed={layer === 'underground'}
          disabled={!undergroundUnlocked}
          title={!undergroundUnlocked ? t(lockedReason(5)) : L('Подземный ярус [F2]', 'Underground layer [F2]')}
          onClick={() => onChangeLayer('underground')}
        >
          <kbd>F2</kbd>
          <span className="cmd-layer-label">
            <strong>{L('ПОДЗЕМЕЛЬЕ', 'SUBTERRANEAN')}</strong>
            <small>{L('Орден', 'Order')}</small>
          </span>
        </button>

        {layer === 'underground' && s.challenge.dungeon.rooms.length > 0 && (
          <select
            className="cmd-room-select"
            aria-label={L('Выбрать подземную комнату', 'Choose underground chamber')}
            value={s.challenge.dungeon.active}
            onChange={(e) => onChooseRoom(Number(e.target.value))}
          >
            <option value={0}>{L('Главное подземелье', 'Main dungeon')}</option>
            {s.challenge.dungeon.rooms.map((r) => (
              <option key={r.id} value={r.id}>
                {L('Комната', 'Chamber')} {r.id}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Docked Tactical Build Bar */}
      {shopOpen && (
        <section className="cmd-build-dock build-shop" aria-label="Магазин построек">
          <div className="cmd-dock-head">
            <div className="cmd-dock-tabs" role="tablist">
              {shopMode === 'category' || !districtsUnlocked
                ? visibleCategories.map((c) => {
                    const hasAny = Object.values(CATALOG).some(
                      (d) =>
                        d.category === c &&
                        d.cost > 0 &&
                        buildingUnlocked(s, d.id),
                    );
                    return (
                      <button
                        key={c}
                        type="button"
                        role="tab"
                        aria-selected={category === c}
                        className={`cmd-dock-tab ${category === c ? 'active' : ''}`}
                        disabled={!hasAny}
                        onClick={() => onSetCategory(c)}
                      >
                        <kbd>{CATEGORY_HOTKEYS[c]}</kbd>
                        <span>{t(CATEGORY_NAMES[c])}</span>
                      </button>
                    );
                  })
                : DISTRICT_IDS.map((id) => {
                    const d = DISTRICTS[id];
                    const lv = districtLevel(s, id);
                    const hasAny = d.kinds.some(
                      (k) =>
                        CATALOG[k].cost > 0 &&
                        k !== 'path' &&
                        k !== 'corridor' &&
                        buildingUnlocked(s, k),
                    );
                    return (
                      <button
                        key={id}
                        type="button"
                        role="tab"
                        aria-selected={shopDistrict === id}
                        className={`cmd-dock-tab ${shopDistrict === id ? 'active' : ''}`}
                        disabled={!hasAny}
                        onClick={() => onSetShopDistrict(id)}
                      >
                        <kbd>{d.code}</kbd>
                        <span>
                          {L(d.shortTag.ru, d.shortTag.en)} · {lv}
                        </span>
                      </button>
                    );
                  })}
            </div>
            <div className="cmd-dock-actions">
              {districtsUnlocked && (
                <button
                  type="button"
                  className="cmd-dock-mode"
                  onClick={() =>
                    onSetShopMode(shopMode === 'category' ? 'district' : 'category')
                  }
                >
                  {shopMode === 'category'
                    ? L('По секторам', 'By sector')
                    : L('По категориям', 'By category')}
                </button>
              )}
              <button
                type="button"
                className="cmd-icon-btn"
                aria-label="Закрыть магазин"
                onClick={onCloseShop}
              >
                <X size={14} />
              </button>
            </div>
          </div>

          {limitReached && (
            <output className="cmd-dock-warn">
              {L(
                'Достигнут предел построек. Продайте ненужный объект, чтобы освободить место.',
                'Building limit reached. Sell an unused structure to make room.',
              )}
            </output>
          )}

          <div className="cmd-dock-strip">
            {items.map((d) => {
              const unlocked = buildingUnlocked(s, d.id);
              const dist = DISTRICTS[buildingDistrict(d.id)];
              const titleText = d.god
                ? L(
                    { cthulhu: 'Ктулху', moloch: 'Молох', dagon: 'Дагон' }[d.god],
                    { cthulhu: 'Cthulhu', moloch: 'Moloch', dagon: 'Dagon' }[d.god],
                  )
                : t(d.name);
              return (
                <button
                  key={d.id + (d.god ?? '')}
                  type="button"
                  className={guided(
                    `item-${d.id}`,
                    `cmd-build-tile ${tool === d.id ? 'chosen' : ''}`,
                  )}
                  disabled={!unlocked || limitReached}
                  title={
                    unlocked
                      ? `${t(d.description)} ${L('Содержание', 'Upkeep')}: ${formatMoney(d.upkeep)}/${L('д', 'd')}.`
                      : t(lockedReason(BUILDING_STAGE[d.id]))
                  }
                  onClick={() => onSelectBuilding(d.id, d.god)}
                >
                  <span className="cmd-tile-art">
                    <BuildingArt kind={d.id} god={d.god} />
                    {!unlocked && <LockKeyhole className="cmd-tile-lock" size={18} />}
                    {d.layer === 'underground' && (
                      <ArrowDown className="cmd-tile-down" size={11} />
                    )}
                    {districtsUnlocked && (
                      <span className="cmd-tile-sec">{dist.code}</span>
                    )}
                  </span>
                  <strong>{titleText}</strong>
                  <small>
                    {unlocked
                      ? `${formatMoney(sim.buildCost(d.id))}${d.essenceCost ? ` · ${d.essenceCost} ◇` : ''}`
                      : L(`Урок ${BUILDING_STAGE[d.id] + 1}`, `Lesson ${BUILDING_STAGE[d.id] + 1}`)}
                  </small>
                </button>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
