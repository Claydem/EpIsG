import { CATALOG, type Building, type BuildingKind } from './content.ts';
import type { DistrictId } from './challenge-types.ts';
import type { GameState, Simulation } from './simulation.ts';
import { essenceChange } from './media.ts';
import { FEATURE_STAGE, featureUnlocked, lockedReason } from './progression.ts';

export type { DistrictId };

export const DISTRICT_IDS: readonly DistrictId[] = [
  'commerce',
  'prestige',
  'wonder',
  'bastion',
  'sanctum',
];

export const MAX_DISTRICT_LEVEL = 5;

export interface DistrictSpec {
  id: DistrictId;
  code: 'I' | 'II' | 'III' | 'IV' | 'V';
  name: { ru: string; en: string };
  shortTag: { ru: string; en: string };
  focusTag: { ru: string; en: string };
  summary: { ru: string; en: string };
  bonusPerLevel: { ru: string; en: string };
  color: string;
  art: string;
  layer: 'surface' | 'underground' | 'both';
  kinds: readonly BuildingKind[];
}

export const DISTRICTS: Record<DistrictId, DistrictSpec> = {
  commerce: {
    id: 'commerce',
    code: 'I',
    name: { ru: 'Золотая набережная', en: 'Golden Promenade' },
    shortTag: { ru: 'Выручка', en: 'Commerce' },
    focusTag: { ru: 'Выручка и снабжение', en: 'Revenue & Supply' },
    summary: {
      ru: 'Торговый берег: причал, лимонадная, кафе, лавки, казино и склад. Повышение уровня увеличивает выручку заведений сектора и сокращает расходы на снабжение.',
      en: 'Commercial waterfront: pier, lemonade stand, café, shops, casino and warehouse. Raising the level increases sector venue revenue and lowers supply costs.',
    },
    bonusPerLevel: {
      ru: '+14% выручки · −8% затрат на снабжение за уровень',
      en: '+14% venue revenue · −8% supply cost per level',
    },
    color: '#c6b084',
    art: '/art/districts/district-commerce.webp',
    layer: 'surface',
    kinds: ['pier', 'lemonade', 'cafe', 'gift', 'casino', 'warehouse'],
  },
  prestige: {
    id: 'prestige',
    code: 'II',
    name: { ru: 'Резиденция элиты', en: 'Velvet Enclave' },
    shortTag: { ru: 'Престиж', en: 'Prestige' },
    focusTag: { ru: 'Престиж и репутация', en: 'Prestige & Status' },
    summary: {
      ru: 'Представительский сектор: резиденция, бунгало, аэродром, музей и сады. Укрепляет престиж курорта, повышает приток гостей и ускоряет восстановление репутации.',
      en: 'Residential and guest quarter: residence, bungalows, airfield, museum and gardens. Raises resort prestige, strengthens visitor demand and speeds reputation recovery.',
    },
    bonusPerLevel: {
      ru: '+7 престижа · +5% спроса · ускоренное снятие клейма',
      en: '+7 prestige · +5% demand · faster stigma recovery',
    },
    color: '#9db7be',
    art: '/art/districts/district-prestige.webp',
    layer: 'surface',
    kinds: ['house', 'bungalow', 'airport', 'museum', 'garden', 'lamp', 'bench', 'bin'],
  },
  wonder: {
    id: 'wonder',
    code: 'III',
    name: { ru: 'Бухта впечатлений', en: 'Wonder Bay' },
    shortTag: { ru: 'Досуг', en: 'Leisure' },
    focusTag: { ru: 'Досуг и отзывы', en: 'Leisure & Reviews' },
    summary: {
      ru: 'Прогулочная зона отдыха: карусель, пляж, сцена, мини-гольф, смотровая и крупные аттракционы. Усиливает отдачу от развлечений, вместимость и оценки посетителей.',
      en: 'Leisure promenade: carousel, beach, stage, mini-golf, lookout and flagship attractions. Improves guest enjoyment, attraction capacity and review scores.',
    },
    bonusPerLevel: {
      ru: '+12% к радости и снятию скуки · +10% мест · +4 к отзывам',
      en: '+12% joy & boredom relief · +10% seats · +4 review score',
    },
    color: '#c49a89',
    art: '/art/districts/district-wonder.webp',
    layer: 'surface',
    kinds: [
      'ringToss',
      'miniGolf',
      'lookout',
      'carousel',
      'beach',
      'stage',
      'toilet',
      'neverland',
      'atlantis',
      'eden',
    ],
  },
  bastion: {
    id: 'bastion',
    code: 'IV',
    name: { ru: 'Береговой щит', en: 'Coastal Bastion' },
    shortTag: { ru: 'Службы', en: 'Services' },
    focusTag: { ru: 'Энергия, защита и пресса', en: 'Power, Defense & Press' },
    summary: {
      ru: 'Инженерные и редакционные службы: энергостанции, вода, персонал, дамбы, насосы и пресса. Повышает мощность сети, снижает содержание и ограничивает ущерб от бурь.',
      en: 'Engineering and press services: power, water, staff quarters, seawalls, pumps and media. Expands grid capacity, lowers upkeep and limits storm damage.',
    },
    bonusPerLevel: {
      ru: '+18% мощности сети · −9% содержания · −12% урона от бурь',
      en: '+18% grid power · −9% daily upkeep · −12% storm damage',
    },
    color: '#91b1a3',
    art: '/art/districts/district-bastion.webp',
    layer: 'surface',
    kinds: [
      'generator',
      'water',
      'staff',
      'seawall',
      'pump',
      'weatherStation',
      'pressCenter',
      'newsOffice',
      'path',
    ],
  },
  sanctum: {
    id: 'sanctum',
    code: 'V',
    name: { ru: 'Тайное святилище', en: 'Shadow Sanctum' },
    shortTag: { ru: 'Орден', en: 'Order' },
    focusTag: { ru: 'Служение и прикрытие', en: 'Order & Discretion' },
    summary: {
      ru: 'Закрытый контур острова: молельня, укрытый вход, зал собраний, статуи, архив и покои. Усиливает выход адренохрома, снижает усталость общины и сдерживает лишнее внимание.',
      en: 'Restricted wing of the island: chapel, hidden entrance, hall, statues, archive and quarters. Increases adrenochrome yield, eases follower fatigue and restrains attention.',
    },
    bonusPerLevel: {
      ru: '+16% адренохрома · −10% усталости ордена · −10% внимания',
      en: '+16% adrenochrome · −10% follower fatigue · −10% ritual heat',
    },
    color: '#a89ac2',
    art: '/art/districts/district-sanctum.webp',
    layer: 'both',
    kinds: ['chapel', 'entrance', 'sealedEntrance', 'corridor', 'hall', 'statue', 'library', 'quarters'],
  },
};

const KIND_TO_DISTRICT = new Map<BuildingKind, DistrictId>();
for (const id of DISTRICT_IDS) {
  for (const kind of DISTRICTS[id].kinds) KIND_TO_DISTRICT.set(kind, id);
}

export function buildingDistrict(kind: BuildingKind): DistrictId {
  return KIND_TO_DISTRICT.get(kind) ?? 'commerce';
}

export function defaultDistrictLevels(): Record<DistrictId, number> {
  return { commerce: 1, prestige: 1, wonder: 1, bastion: 1, sanctum: 1 };
}

export function districtLevel(state: GameState, id: DistrictId): number {
  const raw = state.challenge?.districtLevels?.[id] ?? 1;
  return Math.max(1, Math.min(MAX_DISTRICT_LEVEL, Math.floor(raw)));
}

export function districtUpgradeCost(
  id: DistrictId,
  currentLevel: number,
): { cash: number; essence: number; minDistinct: number } {
  const next = currentLevel + 1;
  if (next === 2) return { cash: 1200, essence: 0, minDistinct: 1 };
  if (next === 3) return { cash: 3200, essence: id === 'sanctum' ? 25 : 0, minDistinct: 2 };
  if (next === 4) return { cash: 7500, essence: 45, minDistinct: 3 };
  return {
    cash: 16000,
    essence: 110,
    minDistinct: id === 'sanctum' ? 3 : 4,
  };
}

export function districtBuildings(
  sim: Simulation,
  id: DistrictId,
): { all: Building[]; operating: Building[]; distinctOperating: number } {
  const all = sim.state.buildings.filter(
    (b) => buildingDistrict(b.kind) === id && b.kind !== 'path' && b.kind !== 'corridor',
  );
  const operating = all.filter((b) => sim.status(b) === 'Работает');
  const distinctOperating = new Set(operating.map((b) => b.kind)).size;
  return { all, operating, distinctOperating };
}

export function districtUpgradeIssue(sim: Simulation, id: DistrictId): string | null {
  const s = sim.state;
  if (!featureUnlocked(s, 'districts')) return lockedReason(FEATURE_STAGE.districts);
  const level = districtLevel(s, id);
  if (level >= MAX_DISTRICT_LEVEL) return 'Район уже на максимальном уровне';
  const req = districtUpgradeCost(id, level);
  const stats = districtBuildings(sim, id);
  if (stats.distinctOperating < req.minDistinct) {
    return `Нужно разных работающих построек в районе: ${req.minDistinct}`;
  }
  if (s.cash < req.cash) return `Недостаточно средств ($${req.cash.toLocaleString()})`;
  if (req.essence > 0 && s.essence < req.essence) {
    return `Недостаточно адренохрома (${req.essence})`;
  }
  return null;
}

export function upgradeDistrict(sim: Simulation, id: DistrictId): string | null {
  const issue = districtUpgradeIssue(sim, id);
  if (issue) return issue;
  const s = sim.state;
  s.challenge.districtLevels ??= defaultDistrictLevels();
  const level = districtLevel(s, id);
  const req = districtUpgradeCost(id, level);
  sim.pay(-req.cash, `Улучшение района: ${DISTRICTS[id].name.ru}`, 'construction');
  if (req.essence > 0) essenceChange(sim, -req.essence, `Район: ${DISTRICTS[id].name.ru}`);
  s.challenge.districtLevels[id] = level + 1;
  s.revision++;
  sim.message(
    `${DISTRICTS[id].name.ru} — уровень ${level + 1}.`,
    'good',
  );
  return null;
}

/** At default Lv 1 (all existing saves/tests), every bonus is strictly neutral (1.0 / 0). */
export function districtBonuses(state: GameState) {
  const c = districtLevel(state, 'commerce') - 1;
  const p = districtLevel(state, 'prestige') - 1;
  const w = districtLevel(state, 'wonder') - 1;
  const b = districtLevel(state, 'bastion') - 1;
  const s = districtLevel(state, 'sanctum') - 1;
  return {
    commerceRevenueMult: 1 + c * 0.14,
    commerceSupplyMult: Math.max(0.6, 1 - c * 0.08),
    prestigeFlat: p * 7,
    prestigeDemandMult: 1 + p * 0.05,
    prestigeStigmaBonus: p,
    wonderHappinessMult: 1 + w * 0.12,
    wonderCapacityMult: 1 + w * 0.1,
    wonderReviewBonus: w * 4,
    bastionPowerMult: 1 + b * 0.18,
    bastionUpkeepMult: Math.max(0.64, 1 - b * 0.09),
    bastionDamageMult: Math.max(0.52, 1 - b * 0.12),
    sanctumEssenceMult: 1 + s * 0.16,
    sanctumFatigueMult: Math.max(0.6, 1 - s * 0.1),
    sanctumHeatMult: Math.max(0.6, 1 - s * 0.1),
  };
}

export function buildingDistrictRevenueMult(state: GameState, kind: BuildingKind): number {
  const d = buildingDistrict(kind);
  const bonuses = districtBonuses(state);
  if (d === 'commerce') return bonuses.commerceRevenueMult;
  return 1;
}

export function buildingDistrictCapacityMult(state: GameState, kind: BuildingKind): number {
  const d = buildingDistrict(kind);
  if (d === 'wonder' && CATALOG[kind].need) return districtBonuses(state).wonderCapacityMult;
  return 1;
}
