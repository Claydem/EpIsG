import type { BuildingKind } from './content.ts';

export const STATUE_CAPACITY = 9;
export const FOLLOWER_DAILY_YIELD = 2;
export function validOrderName(name: unknown): name is string {
  if (typeof name !== 'string' || !name.trim() || name.length > 32)
    return false;
  for (let i = 0; i < name.length; i++) {
    const code = name.charCodeAt(i);
    if (code < 32 || code === 60 || code === 62) return false;
  }
  return true;
}
export type OrderRole = 'worship' | 'archive' | 'caretaker' | 'rest';
export type OrderTrait = 'devout' | 'scholar' | 'sociable' | 'quiet';
export type OrderActivity = 'praying' | 'researching' | 'caring' | 'resting' | 'waiting';
export type OrderStudy = 'routine' | 'liturgy' | 'hospitality';
export type OrderReason = 'beds' | 'noBeds' | 'tired' | 'calling' | 'care' | 'settling';
export interface FollowerLife {
  role: OrderRole;
  trait: OrderTrait;
  loyalty: number;
  fatigue: number;
  activity: OrderActivity;
  workplaceId: number | null;
  recovering: boolean;
  pendingYield: number;
  pendingCare: number;
  graceUntilDay: number;
  reasons: OrderReason[];
}
export interface OrderCommunity {
  version: 1;
  autoRest: boolean;
  study: OrderStudy | null;
  progress: Record<OrderStudy, number>;
  completed: OrderStudy[];
  lastYield: number;
  lastReportDay: number;
}
export const newCommunity = (): OrderCommunity => ({
  version: 1, autoRest: true, study: 'routine',
  progress: {routine: 0, liturgy: 0, hospitality: 0}, completed: [],
  lastYield: 0, lastReportDay: 0,
});
export interface Follower {
  appearance?: {color:number;isDwarf:boolean};
  id: number;
  name: string;
  statueId: number;
  joinedDay: number;
  life?: FollowerLife;
  customName?: boolean;
}
export interface OrderState {
  followers: Follower[];
  community?: OrderCommunity;
  freeStatues: number;
  starterGranted: boolean;
}
export const newOrder = (): OrderState => ({
  followers: [],
  community: newCommunity(),
  freeStatues: 0,
  starterGranted: false,
});

export interface VIPProfile {
  name: string;
  nameEn: string;
  role: string;
  roleEn: string;
  profession: string;
  professionEn: string;
  buff: string;
  buffEn: string;
  requirementText: string;
  requirementTextEn: string;
  requires: readonly BuildingKind[];
  minTrust: number;
  cost: number;
  influenceCost: number;
  prestige: number;
  joinedNotice: string;
  robe: string;
}

export const VIP_PROFILES = {
  singer: {
    name: 'Лана Вейл',
    nameEn: 'Lana Vale',
    role: 'Поп-звезда',
    roleEn: 'Pop star',
    profession: 'Музыка и шоу-бизнес',
    professionEn: 'Music & show business',
    buff: '+12 престижа и повышенный спрос',
    buffEn: '+12 prestige and stronger demand',
    requirementText: 'Аэропорт, бунгало, действующая карусель и доверие не ниже 50.',
    requirementTextEn: 'Airport, bungalow, operating carousel, and trust at least 50.',
    requires: ['carousel'],
    minTrust: 50,
    cost: 900,
    influenceCost: 5,
    prestige: 12,
    joinedNotice: 'Лана Вейл вступила в совет. Спрос на остров вырос.',
    robe: '#292235',
  },
  chef: {
    name: 'Марк Соль',
    nameEn: 'Mark Sol',
    role: 'Шеф-повар',
    roleEn: 'Executive chef',
    profession: 'Рестораны и гастрономия',
    professionEn: 'Fine dining & gastronomy',
    buff: '+12 престижа и улучшенное настроение гостей',
    buffEn: '+12 prestige and happier guests',
    requirementText: 'Аэропорт, бунгало, действующее кафе, вода и доверие не ниже 50.',
    requirementTextEn: 'Airport, bungalow, operating cafe, water supply, and trust at least 50.',
    requires: ['cafe', 'water'],
    minTrust: 50,
    cost: 900,
    influenceCost: 5,
    prestige: 12,
    joinedNotice: 'Марк Соль вступил в совет. Гости выше оценивают сервис.',
    robe: '#183832',
  },
  rocketeer: {
    name: 'Элиан Вольт',
    nameEn: 'Elian Volt',
    role: 'Инженер ракет и электрокаров',
    roleEn: 'Rocket & electric-motor visionary',
    profession: 'Аэрокосмос и энергетика',
    professionEn: 'Aerospace & power grids',
    buff: '+14 престижа и +15% мощности энергосети',
    buffEn: '+14 prestige and +15% power grid capacity',
    requirementText: 'Аэропорт, бунгало, энергостанция, метеостанция и доверие ≥ 55.',
    requirementTextEn: 'Airport, bungalow, power station, weather station, and trust ≥ 55.',
    requires: ['generator', 'weatherStation'],
    minTrust: 55,
    cost: 1200,
    influenceCost: 6,
    prestige: 14,
    joinedNotice: 'Элиан Вольт вступил в совет. Мощность энергосети выросла на 15%.',
    robe: '#1d2b3a',
  },
  tycoon: {
    name: 'Виктор Прайм',
    nameEn: 'Victor Prime',
    role: 'Барон логистики и доставок',
    roleEn: 'Logistics & delivery baron',
    profession: 'Глобальная торговля и склады',
    professionEn: 'Global commerce & warehousing',
    buff: '+12 престижа и −12% расходов и снабжения',
    buffEn: '+12 prestige and −12% upkeep & supply costs',
    requirementText: 'Аэропорт, бунгало, склад, сувенирная лавка и доверие ≥ 55.',
    requirementTextEn: 'Airport, bungalow, warehouse, gift shop, and trust ≥ 55.',
    requires: ['warehouse', 'gift'],
    minTrust: 55,
    cost: 1200,
    influenceCost: 6,
    prestige: 12,
    joinedNotice: 'Виктор Прайм вступил в совет. Расходы и снабжение снижены на 12%.',
    robe: '#2c241d',
  },
  software: {
    name: 'Уолтер Виндзор',
    nameEn: 'Walter Windsor',
    role: 'Архитектор вычислительных машин',
    roleEn: 'Computing architect',
    profession: 'Системы учёта и шифрования',
    professionEn: 'Systems & archives',
    buff: '+13 престижа и +25% к скорости исследований архива',
    buffEn: '+13 prestige and +25% archive research speed',
    requirementText: 'Аэропорт, бунгало, музей, редакция газеты и доверие ≥ 58.',
    requirementTextEn: 'Airport, bungalow, museum, news office, and trust ≥ 58.',
    requires: ['museum', 'newsOffice'],
    minTrust: 58,
    cost: 1300,
    influenceCost: 6,
    prestige: 13,
    joinedNotice: 'Уолтер Виндзор вступил в совет. Архив ордена исследует на 25% быстрее.',
    robe: '#1f2e3b',
  },
  social: {
    name: 'Маркус Линк',
    nameEn: 'Marcus Link',
    role: 'Магнат закрытых сетей',
    roleEn: 'Private-network magnate',
    profession: 'Телеграфные сети и связи',
    professionEn: 'Private networks & signals',
    buff: '+12 престижа и −20% роста риска огласки',
    buffEn: '+12 prestige and −20% exposure heat gain',
    requirementText: 'Аэропорт, бунгало, пресс-центр, кафе и доверие ≥ 55.',
    requirementTextEn: 'Airport, bungalow, press center, cafe, and trust ≥ 55.',
    requires: ['pressCenter', 'cafe'],
    minTrust: 55,
    cost: 1200,
    influenceCost: 6,
    prestige: 12,
    joinedNotice: 'Маркус Линк вступил в совет. Рост риска огласки снижен на 20%.',
    robe: '#22293e',
  },
  oracle: {
    name: 'Артур Койн',
    nameEn: 'Arthur Coin',
    role: 'Оракул биржи',
    roleEn: 'Oracle of the Exchange',
    profession: 'Инвестиционные фонды',
    professionEn: 'Investment trusts',
    buff: '+15 престижа и +10% выручки всех заведений',
    buffEn: '+15 prestige and +10% venue revenue',
    requirementText: 'Аэропорт, бунгало, казино и доверие ≥ 60.',
    requirementTextEn: 'Airport, bungalow, casino, and trust ≥ 60.',
    requires: ['casino'],
    minTrust: 60,
    cost: 1500,
    influenceCost: 7,
    prestige: 15,
    joinedNotice: 'Артур Койн вступил в совет. Выручка всех заведений выросла на 10%.',
    robe: '#2e261a',
  },
  couture: {
    name: 'Клэр де Вог',
    nameEn: 'Claire de Vogue',
    role: 'Императрица высокой моды',
    roleEn: 'Empress of haute couture',
    profession: 'Модные дома и глянец',
    professionEn: 'Couture houses & magazines',
    buff: '+14 престижа и +12% к спросу курорта',
    buffEn: '+14 prestige and +12% resort demand',
    requirementText: 'Аэропорт, бунгало, сувенирная лавка, пляж и доверие ≥ 60.',
    requirementTextEn: 'Airport, bungalow, gift shop, beach zone, and trust ≥ 60.',
    requires: ['gift', 'beach'],
    minTrust: 60,
    cost: 1400,
    influenceCost: 7,
    prestige: 14,
    joinedNotice: 'Клэр де Вог вступила в совет. Остров попал на обложки, спрос вырос на 12%.',
    robe: '#381d2a',
  },
  mogul: {
    name: 'Рудольф Кроникл',
    nameEn: 'Rudolf Chronicle',
    role: 'Газетный магнат',
    roleEn: 'Press syndicate mogul',
    profession: 'Международные газетные синдикаты',
    professionEn: 'International press syndicates',
    buff: '+13 престижа и −25% затрат на содержание редакций',
    buffEn: '+13 prestige and −25% newsroom upkeep',
    requirementText: 'Аэропорт, бунгало, редакция газеты, пресс-центр и доверие ≥ 55.',
    requirementTextEn: 'Airport, bungalow, news office, press center, and trust ≥ 55.',
    requires: ['newsOffice', 'pressCenter'],
    minTrust: 55,
    cost: 1300,
    influenceCost: 6,
    prestige: 13,
    joinedNotice: 'Рудольф Кроникл вступил в совет. Содержание редакций подешевело на 25%.',
    robe: '#301c1c',
  },
  auteur: {
    name: 'Лео Камера',
    nameEn: 'Leo Camera',
    role: 'Кинорежиссёр-визионер',
    roleEn: 'Visionary film director',
    profession: 'Кинематограф и театр',
    professionEn: 'Cinema & grand theatre',
    buff: '+14 престижа, +8% спроса и лучшее настроение',
    buffEn: '+14 prestige, +8% demand & happier guests',
    requirementText: 'Аэропорт, бунгало, сцена, смотровая и доверие ≥ 58.',
    requirementTextEn: 'Airport, bungalow, stage, lookout, and trust ≥ 58.',
    requires: ['stage', 'lookout'],
    minTrust: 58,
    cost: 1350,
    influenceCost: 6,
    prestige: 14,
    joinedNotice: 'Лео Камера вступил в совет. Сценические вечера привлекли новую публику.',
    robe: '#33271c',
  },
  royal: {
    name: 'Принц Генрих Монтклер',
    nameEn: 'Prince Henrik Montclair',
    role: 'Наследный аристократ',
    roleEn: 'Hereditary aristocrat',
    profession: 'Династические фонды и протокол',
    professionEn: 'Dynastic trusts & diplomacy',
    buff: '+18 престижа и +2 доверия ежедневно',
    buffEn: '+18 prestige and +2 daily trust',
    requirementText: 'Аэропорт, бунгало, сад, музей и доверие ≥ 65.',
    requirementTextEn: 'Airport, bungalow, garden, museum, and trust ≥ 65.',
    requires: ['garden', 'museum'],
    minTrust: 65,
    cost: 1800,
    influenceCost: 8,
    prestige: 18,
    joinedNotice: 'Принц Генрих Монтклер вступил в совет. Доверие к острову растёт каждый день.',
    robe: '#1b2540',
  },
  banker: {
    name: 'Барон Леопольд Голдман',
    nameEn: 'Baron Leopold Goldman',
    role: 'Глава частного банка',
    roleEn: 'Private merchant banker',
    profession: 'Частные вклады и золото',
    professionEn: 'Private banking & bullion',
    buff: '+16 престижа и +$350 дивидендов каждый день',
    buffEn: '+16 prestige and +$350 daily dividends',
    requirementText: 'Аэропорт, бунгало, казино, корпус персонала и доверие ≥ 62.',
    requirementTextEn: 'Airport, bungalow, casino, staff quarters, and trust ≥ 62.',
    requires: ['casino', 'staff'],
    minTrust: 62,
    cost: 1700,
    influenceCost: 8,
    prestige: 16,
    joinedNotice: 'Барон Голдман вступил в совет. Касса получает +$350 дивидендов ежедневно.',
    robe: '#2c1d24',
  },
  sheikh: {
    name: 'Эмир Тарик аль-Нафти',
    nameEn: 'Emir Tariq al-Nafti',
    role: 'Нефтяной и яхтенный магнат',
    roleEn: 'Oil & yachting magnate',
    profession: 'Судоходство и энергоресурсы',
    professionEn: 'Shipping & energy reserves',
    buff: '+18 престижа и +15% к бюджету прибывающих гостей',
    buffEn: '+18 prestige and +15% arriving guest spending budget',
    requirementText: 'Аэропорт, бунгало, причал, казино и доверие ≥ 65.',
    requirementTextEn: 'Airport, bungalow, pier, casino, and trust ≥ 65.',
    requires: ['pier', 'casino'],
    minTrust: 65,
    cost: 1900,
    influenceCost: 8,
    prestige: 18,
    joinedNotice: 'Эмир Тарик аль-Нафти вступил в совет. На остров прибывает более щедрая публика.',
    robe: '#192e33',
  },
  champ: {
    name: 'Диего Торрес',
    nameEn: 'Diego Torres',
    role: 'Чемпион мира',
    roleEn: 'World champion',
    profession: 'Большой спорт и турниры',
    professionEn: 'Championship sports & clubs',
    buff: '+14 престижа и +10% к спросу курорта',
    buffEn: '+14 prestige and +10% resort demand',
    requirementText: 'Аэропорт, бунгало, мини-гольф, пляж и доверие ≥ 58.',
    requirementTextEn: 'Airport, bungalow, mini-golf, beach zone, and trust ≥ 58.',
    requires: ['miniGolf', 'beach'],
    minTrust: 58,
    cost: 1300,
    influenceCost: 6,
    prestige: 14,
    joinedNotice: 'Диего Торрес вступил в совет. Прибрежные турниры подняли спрос на 10%.',
    robe: '#1a303a',
  },
  diva: {
    name: 'Оливия Грант',
    nameEn: 'Olivia Grant',
    role: 'Королева эфира',
    roleEn: 'Queen of broadcast',
    profession: 'Радиоэфиры и светские приёмы',
    professionEn: 'Broadcast networks & salons',
    buff: '+16 престижа, +2 доверия в день и +8% спроса',
    buffEn: '+16 prestige, +2 daily trust & +8% demand',
    requirementText: 'Аэропорт, бунгало, сцена, пресс-центр и доверие ≥ 62.',
    requirementTextEn: 'Airport, bungalow, stage, press center, and trust ≥ 62.',
    requires: ['stage', 'pressCenter'],
    minTrust: 62,
    cost: 1600,
    influenceCost: 7,
    prestige: 16,
    joinedNotice: 'Оливия Грант вступила в совет. Эфиры ежедневно укрепляют доверие и спрос.',
    robe: '#3a1c2e',
  },
  visionary: {
    name: 'Саймон Грей',
    nameEn: 'Simon Gray',
    role: 'Гений промышленного дизайна',
    roleEn: 'Industrial design genius',
    profession: 'Дизайн аппаратуры и павильонов',
    professionEn: 'Precision industrial design',
    buff: '+15 престижа и +3 к настроению гостей',
    buffEn: '+15 prestige and +3 guest satisfaction',
    requirementText: 'Аэропорт, бунгало, смотровая, кольцеброс и доверие ≥ 60.',
    requirementTextEn: 'Airport, bungalow, lookout, ring toss, and trust ≥ 60.',
    requires: ['lookout', 'ringToss'],
    minTrust: 60,
    cost: 1500,
    influenceCost: 7,
    prestige: 15,
    joinedNotice: 'Саймон Грей вступил в совет. Безупречная эстетика повысила настроение гостей.',
    robe: '#24282e',
  },
  alchemist: {
    name: 'Доктор Кристиан Вейсс',
    nameEn: 'Dr. Christian Weiss',
    role: 'Инвестор вечной молодости',
    roleEn: 'Longevity financier',
    profession: 'Клиники долголетия и эзотерика',
    professionEn: 'Longevity clinics & esoterica',
    buff: '+16 престижа и +20% выхода адренохрома ордена',
    buffEn: '+16 prestige and +20% Order adrenochrome yield',
    requirementText: 'Аэропорт, бунгало, зал собраний, архив и доверие ≥ 65.',
    requirementTextEn: 'Airport, bungalow, assembly hall, archive, and trust ≥ 65.',
    requires: ['hall', 'library'],
    minTrust: 65,
    cost: 1800,
    influenceCost: 8,
    prestige: 16,
    joinedNotice: 'Доктор Вейсс вступил в совет. Выход адренохрома в ордене вырос на 20%.',
    robe: '#271d3a',
  },
} as const satisfies Record<string, VIPProfile>;

export type VIPId = keyof typeof VIP_PROFILES;
export const VIP_IDS = Object.keys(VIP_PROFILES) as VIPId[];
export const isVIPId = (value: unknown): value is VIPId =>
  typeof value === 'string' && Object.hasOwn(VIP_PROFILES, value);

export function vipBonuses(vips: readonly { id: VIPId; status: string }[]) {
  const has = (id: VIPId) => vips.some((v) => v.id === id && v.status === 'member');
  return {
    prestigeFlat: vips.reduce(
      (sum, v) => sum + (v.status === 'member' ? VIP_PROFILES[v.id].prestige : 0),
      0,
    ),
    powerMult: has('rocketeer') ? 1.15 : 1,
    upkeepMult: has('tycoon') ? 0.88 : 1,
    supplyMult: has('tycoon') ? 0.88 : 1,
    studySpeedMult: has('software') ? 1.25 : 1,
    heatGainMult: has('social') ? 0.8 : 1,
    revenueMult: has('oracle') ? 1.1 : 1,
    demandMult:
      (has('couture') ? 1.12 : 1) *
      (has('auteur') ? 1.08 : 1) *
      (has('champ') ? 1.1 : 1) *
      (has('diva') ? 1.08 : 1),
    newsroomUpkeepMult: has('mogul') ? 0.75 : 1,
    happinessFlat:
      (has('chef') ? 2 : 0) + (has('auteur') ? 1 : 0) + (has('visionary') ? 3 : 0),
    dailyTrustFlat: (has('royal') ? 2 : 0) + (has('diva') ? 2 : 0),
    dailyDividend: has('banker') ? 350 : 0,
    guestBudgetMult: has('sheikh') ? 1.15 : 1,
    orderEssenceMult: has('alchemist') ? 1.2 : 1,
  };
}
