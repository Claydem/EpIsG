'use client';
import { useEffect, useRef, useState } from 'react';
import {
  ArrowDown,
  Briefcase,
  Compass,
  Hammer,
  Landmark,
  LockKeyhole,
  Map,
  Star,
  Users,
  X,
  Zap,
} from 'lucide-react';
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
  districtUpgradeIssue,
  type DistrictId,
} from '@/lib/game/districts';
import { buildingBlueprint, riskTrustBreakdown } from '@/lib/game/hud-telemetry';
import { getLocale, t } from '@/lib/game/i18n';
import { buildingLimit } from '@/lib/game/limits';
import {
  BUILDING_STAGE,
  FEATURE_STAGE,
  buildingUnlocked,
  featureUnlocked,
  lockedReason,
  type Feature,
} from '@/lib/game/progression';
import type { Simulation } from '@/lib/game/simulation';
import { BuildingArt } from './BuildingArt';
import { CategorySigil, HudHoverCard } from './HudOrnaments';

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
  sectorDrawerOpen,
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
  onToggleShop,
  onToggleSectorDrawer,
  onOpenWindow,
  onOpenDaily,
}: {
  sim: Simulation;
  layer: Layer;
  shopOpen: boolean;
  sectorDrawerOpen: boolean;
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
  onToggleShop: () => void;
  onToggleSectorDrawer: () => void;
  onOpenWindow: (
    name: 'budget' | 'club' | 'vip' | 'territory' | 'buildings' | 'community' | 'help',
  ) => void;
  onOpenDaily: (tab: 'daily' | 'press' | 'weather' | 'guests') => void;
}) {
  'use no memo';
  const s = sim.state;
  const unlocked = (f: Feature) => featureUnlocked(s, f);
  const undergroundUnlocked = unlocked('underground');
  const clubUnlocked = unlocked('club');
  const districtsUnlocked = unlocked('districts');
  const expansionFeature: Feature = layer === 'underground' ? 'underground' : 'territory';
  const canExpand = unlocked(expansionFeature);
  const limitReached = s.buildings.length >= buildingLimit(sim.worldProfile);
  const risk = riskTrustBreakdown(sim);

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

  const anyDistrictReady =
    districtsUnlocked && DISTRICT_IDS.some((id) => !districtUpgradeIssue(sim, id));

  const [hoveredItem, setHoveredItem] = useState<{
    kind: BuildingKind;
    god?: 'cthulhu' | 'moloch' | 'dagon';
  } | null>(null);
  const hoverTimer = useRef<number | null>(null);
  const clearHoverTimer = () => {
    if (hoverTimer.current !== null) {
      window.clearTimeout(hoverTimer.current);
      hoverTimer.current = null;
    }
  };
  const showBlueprint = (kind: BuildingKind, god?: 'cthulhu' | 'moloch' | 'dagon') => {
    clearHoverTimer();
    setHoveredItem({ kind, god });
  };
  const hideBlueprint = () => {
    clearHoverTimer();
    hoverTimer.current = window.setTimeout(() => setHoveredItem(null), 110);
  };
  useEffect(() => {
    if (!hoveredItem) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setHoveredItem(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [hoveredItem]);
  useEffect(() => clearHoverTimer, []);

  const activeHovered =
    shopOpen &&
    hoveredItem &&
    items.some((it) => it.id === hoveredItem.kind && it.god === hoveredItem.god)
      ? hoveredItem
      : null;
  const hoveredBp = activeHovered
    ? buildingBlueprint(sim, activeHovered.kind, activeHovered.god)
    : null;
  const hoveredUnlocked = activeHovered ? buildingUnlocked(s, activeHovered.kind) : false;

  const activeHeading =
    shopMode === 'category' || !districtsUnlocked
      ? t(CATEGORY_NAMES[category])
      : `${DISTRICTS[shopDistrict].code}. ${L(DISTRICTS[shopDistrict].name.ru, DISTRICTS[shopDistrict].name.en)}`;

  return (
    <div className="cmd-bottom-v2">
      {/* Compact Auto-Width Sculpted Build Dock (Zero dead space!) */}
      {shopOpen && (
        <section className="cmd-build-dock-v2 build-shop" aria-label="Магазин построек">
          {/* Unclipped Floating Blueprint Hovercard positioned cleanly above the raised sigils */}
          {hoveredBp && activeHovered && (
            <div
              role="tooltip"
              className="dock-blueprint-floating"
              onPointerEnter={() => showBlueprint(activeHovered.kind, activeHovered.god)}
              onPointerLeave={hideBlueprint}
            >
              <div className="hc-inner hc-blueprint">
                <header className="hc-head">
                  <strong>
                    {hoveredBp.title} · {L('Сектор', 'Sector')} {hoveredBp.sectorCode} · {hoveredBp.size}×{hoveredBp.size}
                  </strong>
                  {hoveredBp.layer === 'underground' && (
                    <span className="hc-violet">{L('Подземелье', 'Subterranean')}</span>
                  )}
                </header>
                {!hoveredUnlocked ? (
                  <p className="hc-note">{t(lockedReason(BUILDING_STAGE[activeHovered.kind]))}</p>
                ) : (
                  <>
                    <div className="hc-bp-stats">
                      <div>
                        <small>{L('Цена', 'Cost')}</small>
                        <strong className={hoveredBp.canAffordCash ? 'hc-brass' : 'hc-neg'}>
                          {formatMoney(hoveredBp.cost)}
                          {hoveredBp.essenceCost > 0 && (
                            <em className={hoveredBp.canAffordEssence ? 'hc-violet' : 'hc-neg'}>
                              {' '}· {hoveredBp.essenceCost} ◇
                            </em>
                          )}
                        </strong>
                      </div>
                      <div>
                        <small>{L('Содержание', 'Upkeep')}</small>
                        <strong className="hc-neg">−{formatMoney(hoveredBp.upkeep)}/{L('д', 'd')}</strong>
                      </div>
                      <div>
                        <small>{L('Сеть', 'Power')}</small>
                        <strong>
                          {hoveredBp.power} <Zap size={10} style={{ display: 'inline', verticalAlign: '-1px' }} />
                        </strong>
                      </div>
                    </div>
                    {(hoveredBp.capacity !== null || hoveredBp.price !== null) && (
                      <div className="hc-bp-extra">
                        {hoveredBp.capacity !== null && (
                          <span>{L('Мест', 'Cap')}: <b>{hoveredBp.capacity}</b></span>
                        )}
                        {hoveredBp.price !== null && (
                          <span>{L('Чек', 'Fee')}: <b>${hoveredBp.price}</b></span>
                        )}
                        {hoveredBp.needLabel && (
                          <span>{L('Спрос', 'Need')}: <b>{hoveredBp.needLabel}</b></span>
                        )}
                      </div>
                    )}
                    <p className="hc-note">{hoveredBp.description}</p>
                    <footer className="hc-foot hc-bp-synergy">
                      {hoveredBp.sectorBonusNote}
                    </footer>
                  </>
                )}
              </div>
            </div>
          )}

          {/* Raised Circular Engraved Category Sigil Medallions */}
          <div className="dock-sigil-row" role="tablist">
            {shopMode === 'category' || !districtsUnlocked
              ? visibleCategories.map((c) => {
                  const hasAny = Object.values(CATALOG).some(
                    (d) =>
                      d.category === c &&
                      d.cost > 0 &&
                      buildingUnlocked(s, d.id),
                  );
                  const isActive = category === c;
                  return (
                    <button
                      key={c}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      className={`dock-sigil-btn cat-${c} ${isActive ? 'active' : ''}`}
                      disabled={!hasAny}
                      title={`${t(CATEGORY_NAMES[c])} [${CATEGORY_HOTKEYS[c]}]`}
                      onClick={() => onSetCategory(c)}
                    >
                      <span className="dock-sigil-orb">
                        {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass medallion ring */}
                        <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                        <CategorySigil category={c} />
                        <kbd>{CATEGORY_HOTKEYS[c]}</kbd>
                      </span>
                      <span className="dock-sigil-label">{t(CATEGORY_NAMES[c])}</span>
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
                  const isActive = shopDistrict === id;
                  return (
                    <button
                      key={id}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      className={`dock-sigil-btn ${isActive ? 'active' : ''}`}
                      disabled={!hasAny}
                      onClick={() => onSetShopDistrict(id)}
                    >
                      <span className="dock-sigil-orb">
                        {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass medallion ring */}
                        <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                        <b className="sigil-roman">{d.code}</b>
                      </span>
                      <span className="dock-sigil-label">
                        {L(d.shortTag.ru, d.shortTag.en)} · {lv}
                      </span>
                    </button>
                  );
                })}
          </div>

          {/* Clean Non-Overlapping Subbar for Category Title + Mode Switch + Close */}
          <div className="dock-subbar">
            <span className="dock-subbar-title">{activeHeading}</span>
            <div className="dock-subbar-actions">
              {districtsUnlocked && (
                <button
                  type="button"
                  className="dock-mode-pill"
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
                className="dock-close-circle"
                aria-label="Закрыть магазин"
                onClick={onCloseShop}
              >
                <X size={13} />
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

          {/* Auto-Width Sculpted Building Tiles (hover triggers unclipped floating blueprint above!) */}
          <div className="dock-cards-strip">
            {items.map((d) => {
              const isUnlocked = buildingUnlocked(s, d.id);
              const bp = buildingBlueprint(sim, d.id, d.god);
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
                    `dock-card-v2 ${tool === d.id ? 'chosen' : ''} ${!isUnlocked ? 'locked' : ''}`,
                  )}
                  disabled={!isUnlocked || limitReached}
                  onPointerEnter={() => showBlueprint(d.id, d.god)}
                  onPointerLeave={hideBlueprint}
                  onFocus={() => showBlueprint(d.id, d.god)}
                  onBlur={hideBlueprint}
                  onClick={() => onSelectBuilding(d.id, d.god)}
                >
                  <span className="dock-card-art">
                    <BuildingArt kind={d.id} god={d.god} />
                    {!isUnlocked && <LockKeyhole className="cmd-tile-lock" size={18} />}
                    {d.layer === 'underground' && (
                      <span className="dock-card-layer" title={L('Подземелье', 'Underground')}>
                        <ArrowDown size={10} />
                      </span>
                    )}
                    {districtsUnlocked && (
                      <span className="dock-card-sec">{bp.sectorCode}</span>
                    )}
                  </span>
                  <strong className="dock-card-title">{titleText}</strong>
                  <small className={`dock-card-price ${isUnlocked && !bp.canAffordCash ? 'cant-afford' : ''}`}>
                    {isUnlocked
                      ? `${formatMoney(bp.cost)}${bp.essenceCost ? ` · ${bp.essenceCost} ◇` : ''}`
                      : L(`Урок ${BUILDING_STAGE[d.id] + 1}`, `Lesson ${BUILDING_STAGE[d.id] + 1}`)}
                  </small>
                </button>
              );
            })}
          </div>
        </section>
      )}

      {/* FROSTPUNK x CULT OF THE LAMB SCULPTED BOTTOM CONTROL ARC */}
      <nav className="cmd-arc-console" aria-label="Управление островом">
        {/* Left & Right Cycles Brass Filigree Flourishes */}
        {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D brass filigree */}
        <img src="/art/ui/hud-filigree-scroll.webp" alt="" aria-hidden="true" className="arc-filigree left" />
        {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D brass filigree */}
        <img src="/art/ui/hud-filigree-scroll.webp" alt="" aria-hidden="true" className="arc-filigree right" />

        {/* Paired Glowing Tension Gauge Arching Over the Center (Risk Crimson / Trust Cerulean) */}
        <HudHoverCard
          placement="top"
          align="center"
          className="arc-tension-wrap"
          trigger={(aria) => (
            <button
              {...aria}
              type="button"
              className="arc-tension-bar"
              disabled={!s.started}
              onClick={() => onOpenDaily('press')}
            >
              <div className="tension-side risk">
                <span className="tension-label">
                  {L('РИСК ОГЛАСКИ', 'EXPOSURE RISK')} <b>{risk.heat}%</b>
                </span>
                <div className="tension-track">
                  <i style={{ width: `${Math.max(4, risk.heat)}%` }} />
                </div>
              </div>
              <div className="tension-gap" aria-hidden="true" />
              <div className="tension-side trust">
                <span className="tension-label">
                  {L('ДОВЕРИЕ', 'TRUST')} <b>{risk.trust}%</b>
                </span>
                <div className="tension-track">
                  <i style={{ width: `${Math.max(4, risk.trust)}%` }} />
                </div>
              </div>
            </button>
          )}
          content={
            <div className="hc-inner">
              <header className="hc-head">
                <strong>{L('БАЛАНС ПРЕССЫ И ПРИКРЫТИЯ', 'PRESS & COVER BALANCE')}</strong>
                <span className={risk.heat >= 60 ? 'hc-neg' : 'hc-brass'}>
                  {risk.heat}% / {risk.trust}%
                </span>
              </header>
              <div className="hc-kv-grid">
                <div>
                  <small>{L('Расследования прессы', 'Press probes')}</small>
                  <strong className={risk.activeInvestigations > 0 ? 'hc-neg' : ''}>
                    {risk.activeInvestigations}
                    {risk.warningInvestigations > 0 ? ` (${L('угроза', 'warn')}: ${risk.warningInvestigations})` : ''}
                  </strong>
                </div>
                <div>
                  <small>{L('Открытые дела', 'Open incidents')}</small>
                  <strong>{risk.openIncidents}</strong>
                </div>
                <div>
                  <small>{L('Свои издания / Пресс-центр', 'Outlets / Press HQ')}</small>
                  <strong>
                    {risk.ownedOutlets} · {risk.hasPressCenter ? L('Есть', 'Online') : L('Нет', 'None')}
                  </strong>
                </div>
                <div>
                  <small>{L('Прикрытие VIP / Долг', 'VIP cover / Tax debt')}</small>
                  <strong>
                    {risk.vipHeatReductionPct > 0 ? `−${risk.vipHeatReductionPct}%` : '0%'} · ${risk.taxDebt}
                  </strong>
                </div>
              </div>
              <footer className="hc-foot">
                {L('Клик — редакции и управление прессой', 'Click — newsrooms & press defense')}
              </footer>
            </div>
          }
        />

        {/* Symmetrical Medallion Console Row */}
        <div className="arc-medallions-row">
          {/* LEFT WING (3 Round Cycles-Bezel Medallions) */}
          <div className="arc-wing left">
            <button
              type="button"
              className={guided('shop', `arc-med-btn ${shopOpen ? 'active' : ''}`)}
              aria-label="Магазин построек"
              title={L('Строительство [B]', 'Build [B]')}
              onClick={onToggleShop}
            >
              <span className="arc-med-orb">
                {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                <Hammer size={18} />
                <kbd>B</kbd>
              </span>
              <span>{L('Стройка', 'Build')}</span>
            </button>

            <button
              type="button"
              className={guided(
                'districts',
                `arc-med-btn ${sectorDrawerOpen ? 'active' : ''} ${anyDistrictReady ? 'has-ready' : ''}`,
              )}
              aria-label={L('Сектора острова', 'Island sectors')}
              title={
                districtsUnlocked
                  ? L('Обзор секторов [D]', 'Sector overview [D]')
                  : t(lockedReason(FEATURE_STAGE.districts))
              }
              disabled={!districtsUnlocked}
              onClick={onToggleSectorDrawer}
            >
              <span className="arc-med-orb">
                {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                <Compass size={17} />
                <kbd>D</kbd>
              </span>
              <span>{L('Сектора', 'Sectors')}</span>
            </button>

            <button
              type="button"
              className={guided('territory', 'arc-med-btn')}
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
              <span className="arc-med-orb">
                {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                <Map size={16} />
                <kbd>M</kbd>
              </span>
              <span>{layer === 'surface' ? L('Карта', 'Land') : L('Залы', 'Rooms')}</span>
            </button>
          </div>

          {/* CENTER HERO: Sculpted Ammonite Seal + Dual Surface / Underground Layer Arc */}
          <div className={`arc-layer-hub layer-${layer}`}>
            <button
              type="button"
              className={`arc-ammonite-seal ${undergroundUnlocked ? 'unlocked' : 'locked'}`}
              title={
                clubUnlocked
                  ? L('Тайный клуб ордена [O]', 'Secret Order club [O]')
                  : t(lockedReason(4))
              }
              aria-label={L('Тайный клуб', 'Secret club')}
              disabled={!clubUnlocked}
              onClick={() => onOpenWindow('club')}
            >
              {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked ammonite medallion */}
              <img
                className="arc-ammonite-img"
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
            <div className="arc-layer-pills">
              <button
                type="button"
                className={`arc-layer-pill surface ${layer === 'surface' ? 'active' : ''}`}
                aria-pressed={layer === 'surface'}
                onClick={() => onChangeLayer('surface')}
              >
                <kbd>F1</kbd> {L('Поверхность', 'Surface')}
              </button>
              <span className="arc-layer-arrows" aria-hidden="true">⇄</span>
              <button
                type="button"
                className={`arc-layer-pill underground ${layer === 'underground' ? 'active' : ''}`}
                aria-pressed={layer === 'underground'}
                disabled={!undergroundUnlocked}
                title={!undergroundUnlocked ? t(lockedReason(5)) : L('Подземный ярус [F2]', 'Underground layer [F2]')}
                onClick={() => onChangeLayer('underground')}
              >
                <kbd>F2</kbd> {L('Подземелье', 'Subterranean')}
              </button>
            </div>

            {layer === 'underground' && s.challenge.dungeon.rooms.length > 0 && (
              <select
                className="cmd-room-select-v2"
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

          {/* RIGHT WING (3 Round Cycles-Bezel Medallions) */}
          <div className="arc-wing right">
            <button
              type="button"
              className={guided('club', 'arc-med-btn')}
              aria-label="Тайный клуб"
              title={clubUnlocked ? L('Тайный клуб и практики [O]', 'Secret club & order [O]') : t(lockedReason(4))}
              disabled={!clubUnlocked}
              onClick={() => onOpenWindow('club')}
            >
              <span className="arc-med-orb violet">
                {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                <Landmark size={17} />
                <kbd>O</kbd>
              </span>
              <span>{L('Орден', 'Order')}</span>
            </button>

            {undergroundUnlocked ? (
              <button
                type="button"
                className="arc-med-btn"
                aria-label={L('Община ордена', 'Order community')}
                title={L('Община ордена [C]', 'Order community [C]')}
                onClick={() => onOpenWindow('community')}
              >
                <span className="arc-med-orb violet">
                  {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                  <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                  <Users size={16} />
                  <kbd>C</kbd>
                </span>
                <span>{L('Община', 'Circle')}</span>
              </button>
            ) : (
              <button
                type="button"
                className="arc-med-btn"
                aria-label={L('Постройки и кадры', 'Facilities & staff')}
                title={L('Постройки острова [S]', 'Island buildings [S]')}
                disabled={!s.started}
                onClick={() => onOpenWindow('buildings')}
              >
                <span className="arc-med-orb">
                  {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                  <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                  <Briefcase size={16} />
                  <kbd>S</kbd>
                </span>
                <span>{L('Объекты', 'Objects')}</span>
              </button>
            )}

            <button
              type="button"
              className={guided('vip', 'arc-med-btn')}
              aria-label="Знаменитости"
              title={unlocked('vip') ? L('Знаменитости и совет VIP [V]', 'VIP Council [V]') : t(lockedReason(6))}
              disabled={!unlocked('vip')}
              onClick={() => onOpenWindow('vip')}
            >
              <span className="arc-med-orb">
                {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass bezel */}
                <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
                <Star size={17} />
                <kbd>V</kbd>
              </span>
              <span>VIP</span>
            </button>
          </div>
        </div>
      </nav>
    </div>
  );
}
