import { CATALOG, type Building, type BuildingKind } from './content.ts';
import type { DistrictId } from './challenge-types.ts';
import type { GameState, Simulation } from './simulation.ts';
import { essenceChange } from './media.ts';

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
  name: { ru: string; en: string };
  shortTag: { ru: string; en: string };
  focusTag: { ru: string; en: string };
  summary: { ru: string; en: string };
  occultHint: { ru: string; en: string };
  bonusPerLevel: { ru: string; en: string };
  color: string;
  art: string;
  layer: 'surface' | 'underground' | 'both';
  kinds: readonly BuildingKind[];
}

export const DISTRICTS: Record<DistrictId, DistrictSpec> = {
  commerce: {
    id: 'commerce',
    name: { ru: 'Золотая набережная', en: 'Golden Promenade' },
    shortTag: { ru: 'Деньги', en: 'Money' },
    focusTag: { ru: 'Деньги и выручка', en: 'Money & Revenue' },
    summary: {
      ru: 'Причал, лимонадная, кафе, сувениры, казино и склад. Качайте район, чтобы каждая точка приносила максимум денег без застройки всего острова.',
      en: 'Pier, lemonade, café, gifts, casino and warehouse. Upgrade this district to maximize income per venue instead of spamming clones.',
    },
    occultHint: {
      ru: 'Позолоченные флюгеры-совы и скрытые спирали удачи в мозаике террас.',
      en: 'Gilded owl weathervanes and lucky spiral inlays hidden in the patio tiles.',
    },
    bonusPerLevel: {
      ru: '+14% выручки · −8% затрат на снабжение за уровень',
      en: '+14% venue revenue · −8% supply cost per level',
    },
    color: '#e8b95a',
    art: '/art/districts/district-commerce.webp',
    layer: 'surface',
    kinds: ['pier', 'lemonade', 'cafe', 'gift', 'casino', 'warehouse'],
  },
  prestige: {
    id: 'prestige',
    name: { ru: 'Резиденция элиты', en: 'Velvet Enclave' },
    shortTag: { ru: 'Престиж', en: 'Prestige' },
    focusTag: { ru: 'Престиж и статус', en: 'Prestige & Status' },
    summary: {
      ru: 'Бунгало, аэропорт VIP, музей, особняк и садово-парковый декор. Повышает престиж, приток богатых гостей и ускоряет снятие клейма.',
      en: 'Bungalows, VIP airfield, museum, manor and gardens. Boosts island prestige, wealthy guest demand and stigma recovery.',
    },
    occultHint: {
      ru: 'Бронзовые совы на коньках крыш и обсидиановые солнечные часы в садах.',
      en: 'Bronze owl roof finials and obsidian obelisk sundials tucked into the palms.',
    },
    bonusPerLevel: {
      ru: '+7 престижа · +5% спроса · ускоренное снятие клейма',
      en: '+7 prestige · +5% demand · faster stigma recovery',
    },
    color: '#6ec5db',
    art: '/art/districts/district-prestige.webp',
    layer: 'surface',
    kinds: ['house', 'bungalow', 'airport', 'museum', 'garden', 'lamp', 'bench', 'bin'],
  },
  wonder: {
    id: 'wonder',
    name: { ru: 'Бухта впечатлений', en: 'Wonder Bay' },
    shortTag: { ru: 'Впечатления', en: 'Wonder' },
    focusTag: { ru: 'Впечатления и азарт', en: 'Guest Experience' },
    summary: {
      ru: 'Карусель, пляж, сцена, мини-гольф, кольцеброс, смотровая и мегапроекты. Усиливает восторг, отзывы и пропускную способность развлечений.',
      en: 'Carousel, beach, stage, mini-golf, ring toss, lookout and megaprojects. Amplifies guest joy, reviews and attraction capacity.',
    },
    occultHint: {
      ru: 'Всевидящее око на шпиле карусели и спиральные мозаики на дне бассейнов.',
      en: 'An all-seeing spire finial on the carousel and hypnotic spiral pool mosaics.',
    },
    bonusPerLevel: {
      ru: '+12% к радости и снятию скуки · +10% мест · +4 к отзывам',
      en: '+12% joy & boredom relief · +10% seats · +4 review score',
    },
    color: '#ef7e6e',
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
    name: { ru: 'Береговой щит', en: 'Coastal Bastion' },
    shortTag: { ru: 'Защита', en: 'Bastion' },
    focusTag: { ru: 'Защита, энергия и пресса', en: 'Power, Defense & Press' },
    summary: {
      ru: 'Энергостанции, вода, персонал, дамбы, насосы, метеостанция и медиа-корпуса. Прокачка заменяет десятки генераторов и режет расходы.',
      en: 'Power, water, staff, seawalls, pumps, weather station and press buildings. Upgrading replaces generator spam and slashes upkeep.',
    },
    occultHint: {
      ru: 'Бронзовый трезубец на метеокуполе и охранные руны в камне дамбы.',
      en: 'A bronze trident weathervane on the observatory and protective breakwater runes.',
    },
    bonusPerLevel: {
      ru: '+18% мощности сети · −9% содержания · −12% урона от бурь',
      en: '+18% grid power · −9% daily upkeep · −12% storm damage',
    },
    color: '#6fb59b',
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
    name: { ru: 'Тайное святилище', en: 'Shadow Sanctum' },
    shortTag: { ru: 'Святилище', en: 'Sanctum' },
    focusTag: { ru: 'Оккультная сила и ресурс', en: 'Occult Power & Essence' },
    summary: {
      ru: 'Молельня, скрытый вход, зал собраний, статуи древних богов, архив и покои. Умножает выход адренохрома и скрывает следы ритуалов.',
      en: 'Chapel, hidden entrance, hall, ancient statues, archive and quarters. Multiplies adrenochrome yield and conceals ritual heat.',
    },
    occultHint: {
      ru: 'Резной обсидиан с аметистовыми жилами, совиные маски и алтарные печати.',
      en: 'Carved obsidian with amethyst veins, owl masks and glowing altar seals.',
    },
    bonusPerLevel: {
      ru: '+16% адренохрома · −10% усталости ордена · −10% внимания',
      en: '+16% adrenochrome · −10% follower fatigue · −10% ritual heat',
    },
    color: '#b47bf0',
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
    `${DISTRICTS[id].name.ru} повышен до ур. ${level + 1}: бонусы специализации усилены!`,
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
