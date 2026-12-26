import {mentorComment} from './mentor-comments.ts';
import {L} from './campaign.ts';
import {makeRitualPuzzle,puzzleMove,puzzleSolved,validPuzzle,type RitualPuzzle} from './ritual-puzzle.ts';
import { stepDistrict } from './district-projects.ts';
import { relocateBuilding, relocationIssue } from './relocation.ts';
import { initializeCommunity, validateCommunity, stepCommunity, closeCommunityDay, setFollowerRole, setOrderRest, setOrderStudy, renameFollower, devotionFactor, statueMultipliers, communityRooms, refreshCommunityActivities } from './community.ts';
import {
  VIP_PROFILES,
  isVIPId,
  vipBonuses,
  type OrderRole,
  type OrderStudy,
  type VIPId,
} from './order.ts';
import {
  CATALOG,
  elevation,
  initialBuildings,
  isLand,
  islandRadius,
  key,
  world,
  type Building,
  type BuildingKind,
  type Layer,
} from './content.ts';
import {
  BUILDING_STAGE,
  briefingPending,
  buildingUnlocked,
  featureUnlocked,
  lockedReason,
  type TutorialState,
} from './progression.ts';
import {
  newTransport,
  BOAT_LANDING,
  BOAT_DEPARTURE,
  BOAT_DURATION,
  FLIGHT_LANDING,
  FLIGHT_DURATION,
  buildingCenter,
  dockPosition,
  type TransportState,
} from './transport.ts';

import {
  newChallenge,
  DAY_TICKS,
  type ChallengeState,
  type GuestExperience,
  type UpgradeBranch,
} from './challenge-types.ts';
import {
  worldSize,
  isReclaimed, validWorld, reclaimedProfile,
  parcelAt,
  adjacentParcel,
  TERRITORIES,
  START_PARCEL,
  type WorldProfile,
} from './world.ts';
import {
  canUpgrade,
  upgradePrice,
  upgradeRange,
  upgradeValue,
  serviceCapacity,
  serviceDuration,
  buildingEfficiency,
} from './upgrades.ts';
import {
  recordPayment,
  essenceChange,
  closeDaily,
  closeNightReport,
  buyPublisher,
  settleTaxes,
} from './media.ts';
import {
  freshExperience,
  stepExperience,
  enjoyedActivity,
  reviewVisit,
  reviewDemand,
  admissionValue,
  serviceSatisfaction,
  reserveReturning,
  sourceGuestSpend,
  publicationDemand,
  activity,
} from './guest-experience.ts';
import {
  stepInvestigations,
  bribeJournalist,
  pressBriefing,
} from './investigations.ts';
import {
  stepDisasters,
  weatherIssue,
  floodDepth,
  repairBuilding,
  evacuate,
} from './disasters.ts';
import { invokeGod, type PactKind } from './deities.ts';
import {
  campaignBriefings,
  campaignDone,
  claimCampaign,
  isCampaign,
  LAST_MISSION,
} from './campaign.ts';
import { upgradeBranches } from './upgrades.ts';
import { migrateChallenge } from './migrations.ts';
import { migrateDialogueCursor } from './campaign-dialogue.ts';
import { isTileWorld, baseWorld, purchasedCell, MAX_COORD } from './world.ts';
import { buildingLimit } from './limits.ts';
import { reclaimCell, reclaimArea, reclamationIssue, buyDungeonRoom, newDungeon, roomContains, roomPortal } from './expansion.ts';
import { megaprojectRestriction, megaprojectPrestige } from './megaprojects.ts';
import { walkingNetwork, walkingRoute, entranceCells, isHiddenEntrance } from './walking.ts';
import { isParkDaytime, isRitualNight } from './daylight.ts';
import {
  buildingDistrictCapacityMult,
  buildingDistrictRevenueMult,
  defaultDistrictLevels,
  districtBonuses,
  districtLevel,
  districtUpgradeIssue,
  upgradeDistrict,
  type DistrictId,
} from './districts.ts';
export const DAY_SECONDS = DAY_TICKS / 10;
import {
  DIFFICULTIES, TRAINING_SETTINGS,
  isDifficulty,
  type Difficulty,
} from './difficulty.ts';
import {
  newOrder,
  validOrderName,
  STATUE_CAPACITY,
  FOLLOWER_DAILY_YIELD,
  type OrderState,
} from './order.ts';
export type Point = [number, number];
export interface Guest {
  experience?: GuestExperience;
  id: number;
  name: string;
  age: number;
  budget: number;
  x: number;
  z: number;
  color: number;
  isDwarf?: boolean;
  arrivalY?: number;
  hunger: number;
  fun: number;
  comfort: number;
  happiness: number;
  ageSeconds: number;
  status: 'arriving' | 'walking' | 'queue' | 'service' | 'idle' | 'leaving';
  target: number | null;
  route: Point[];
  nightGuest?: boolean;
  queueSeconds?: number;
  queueJoined?: number;
  timer: number;
  visits: number;
}
export interface Incident {
  id: number;
  title: string;
  evidence: number;
  day: number;
}
export interface Ledger {
  time: number;
  label: string;
  amount: number;
  category: 'income' | 'operations' | 'construction' | 'story';
}
export interface MiniGame {
  puzzle?: RitualPuzzle;
  mode: 'ceremony' | 'portal' | 'mirror';
  targetId: number | null;
  targetName: string;
  pattern: number[];
  symbols: number[];
  moves: number;
  instability: number;
  boosted: boolean;
}
export interface VIP {
  orderName?: string;
  id: VIPId;
  status: 'flying' | 'invited' | 'member' | 'failed';
  remaining: number;
}
export interface GameState {
  challenge: ChallengeState;
  difficulty: Difficulty;
  order: OrderState;
  version: 1 | 2;
  seed: number;
  tick: number;
  cash: number;
  essence: number;
  influence: number;
  trust: number;
  heat: number;
  buildings: Building[];
  guests: Guest[];
  ledger: Ledger[];
  incidents: Incident[];
  vip: VIP[];
  transport: TransportState;
  nextId: number;
  revision: number;
  started: boolean;
  /** Legacy save field only. Admissions are derived from the clock, pier and evacuation. */
  open: boolean;
  staff: number;
  ticket: number;
  sectors: number[];
  revenue: number;
  operatingCosts: number;
  totalVisitors: number;
  totalServices: number;
  mission: number;
  tutorial: TutorialState;
  ghost: boolean;
  operations: number;
  lastOperationDay: number;
  lastFestivalDay: number;
  mini: MiniGame | null;
  messages: { id: number; text: string; kind: 'info' | 'good' | 'bad' }[];
  history: { day: number; income: number; cost: number }[];
  dayIncome: number;
  dayCosts: number;
  bailout: boolean;
  bankruptDays: number;
}
const clamp = (v: number, min = 0, max = 100) =>
  Math.max(min, Math.min(max, v));
import { VISITOR_NAMES, RICH_NAMES } from './guest-names.ts';
import { normalizeGuestName } from './legacy-names.ts';
export function createState(
  difficulty: Difficulty = 'standard',
): GameState {
  const buildings = initialBuildings();
  let id = 3;
  for (let z = 6; z <= 20; z++)
    buildings.push({
      id: id++,
      kind: 'path',
      x: 16,
      z,
      rotation: 0,
      layer: 'surface',
      earned: 0,
      served: 0,
      price: 0,
      level: 1,
    });
  for (let x = 8; x < 16; x++)
    buildings.push({
      id: id++,
      kind: 'path',
      x,
      z: 20,
      rotation: 0,
      layer: 'surface',
      earned: 0,
      served: 0,
      price: 0,
      level: 1,
    });
  return {
    challenge: newChallenge(DIFFICULTIES[difficulty].trust, 0),
    difficulty,
    order: newOrder(),
    version: 2,
    seed: 641321,
    tick: 0,
    cash: DIFFICULTIES[difficulty].cash,
    essence: 0,
    influence: 10,
    trust: DIFFICULTIES[difficulty].trust,
    heat: 0,
    buildings,
    guests: [],
    ledger: [],
    incidents: [],
    vip: [],
    transport: newTransport(),
    nextId: id,
    revision: 0,
    started: false,
    open: false,
    staff: 3,
    ticket: 12,
    sectors: [],
    revenue: 0,
    operatingCosts: 0,
    totalVisitors: 0,
    totalServices: 0,
    mission: 0,
    tutorial: { briefed: -1, page: 0 },
    ghost: false,
    operations: 0,
    lastOperationDay: 0,
    lastFestivalDay: 0,
    mini: null,
    messages: [],
    history: [],
    dayIncome: 0,
    dayCosts: 0,
    bailout: false,
    bankruptDays: 0,
  };
}
export const MISSIONS = [
  {
    title: 'Откройте ворота рая',
    quote:
      'Управляющий, начнём с простого. Без причала даже самые состоятельные гости остаются на другом берегу.',
    goal: 'Постройте причал у берега со свободным выходом на сушу.',
    reward: 600,
    tool: 'pier' as BuildingKind,
  },
  {
    title: 'Гостеприимство в деталях',
    quote:
      'Пейзаж прекрасен. Но в какой-то момент посетитель захочет обед и туалет. Желательно именно в таком порядке.',
    goal: 'Подключите кафе и туалеты к дорожке от причала.',
    reward: 700,
    tool: 'cafe' as BuildingKind,
  },
  {
    title: 'Повод задержаться',
    quote:
      'Карусель — замечательная инвестиция. Всё движется, все улыбаются, а касса остаётся на месте.',
    goal: 'Откройте карусель. При нехватке мощности добавьте энергостанцию.',
    reward: 900,
    tool: 'carousel' as BuildingKind,
  },
  {
    title: 'Первые хорошие новости',
    quote:
      'Мне нравится этот звук. Нет, не прибой. Звук работающего предприятия.',
    goal: 'Получите $500 общей выручки от билетов и услуг.',
    reward: 500,
    tool: null,
  },
  {
    title: 'У острова есть второй этаж',
    quote:
      'У молельни есть свои традиции. Начните с обычной церемонии. Остальные возможности обсудим в клубе.',
    goal: 'Проведите первую церемонию в разделе клуба.',
    reward: 500,
    tool: null,
  },
  {
    title: 'Помещение для особых встреч',
    quote:
      'Всё серьёзное требует отдельного кабинета. Иногда — ниже уровня моря.',
    goal: 'Постройте вход на поверхности и подключённый подземный зал.',
    reward: 1000,
    tool: 'entrance' as BuildingKind,
  },
  {
    title: 'Правильный круг общения',
    quote:
      'Пригласите знаменитость. Хороший отдых — начало долгой и взаимовыгодной дружбы.',
    goal: 'Выполните контракт одного VIP и получите его поддержку.',
    reward: 1000,
    tool: 'bungalow' as BuildingKind,
  },
  {
    title: 'Управление наследием',
    quote:
      'Есть небольшая новость о моём физическом присутствии. На качестве руководства она не отразится.',
    goal: 'Прочитайте новость и начните новую главу.',
    reward: 0,
    tool: null,
  },
  {
    title: 'Рай для всей семьи',
    quote:
      'В новом рекламном буклете мы всегда были семейным курортом. Теперь обеспечьте соответствующий сервис.',
    goal: 'Закройте дела и восстановите доверие до 65.',
    reward: 2000,
    tool: null,
  },
  {
    title: 'Остров в ваших руках',
    quote:
      'У вас есть парк, репутация и весьма необычный совет директоров. Посмотрим, куда это приведёт.',
    goal: 'Продолжайте развивать курорт и пробуйте разные решения.',
    reward: 0,
    tool: null,
  },
];

export class Simulation {
  state: GameState;
  private cachedRevision = -1;
  private powerKey = '';
  private powerResult = { capacity: 4, used: 0 };
  private networks = new Map<Layer, Set<string>>();
  constructor(state = createState()) {
    this.state = state;
    // v1 saves from before guided onboarding keep their achieved chapter.
    state.tutorial ??= {
      briefed: state.started ? state.mission : -1,
      page: 0,
    };
    state.transport ??= newTransport();
    state.difficulty ??= 'standard';
    state.order ??= newOrder();
    initializeCommunity(state);
    state.challenge ??= newChallenge(
      state.trust,
      state.essence,
      state.tick,
    );
    state.version = 2;
    state.challenge.recovery ??= newChallenge(state.trust, state.essence).recovery;
    state.challenge.districtLevels ??= defaultDistrictLevels();
    state.challenge.dungeon ??= newDungeon();
    migrateDialogueCursor(state);
    for (const b of state.buildings) {
      b.damage ??= 0;
      b.upgrades ??= Array.from({ length: b.level - 1 }, (_, i) => ({
        branch: 'capacity',
        gain: 0.2,
        level: i + 2,
      }));
    }
    this.grantStarterStatue();
  }
  get settings() {
    if (this.state.challenge.campaign.phase === 'prologue') return TRAINING_SETTINGS;
    return DIFFICULTIES[this.state.difficulty];
  }
  get worldProfile(): WorldProfile {
    return this.state.challenge.world;
  }
  get size() {
    return worldSize(this.worldProfile);
  }
  world(n: number) {
    return world(n, this.worldProfile);
  }
  challengeUnlocked(
    feature: 'daily' | 'media' | 'weather' | 'gods' | 'upgrades',
  ) {
    const s = this.state;
    if (feature === 'daily') return s.started;
    if (s.challenge.campaign.phase !== 'prologue')
      return (
        s.started &&
        (s.challenge.campaign.phase !== 'legacy' || s.tutorial.briefed >= 5)
      );
    const stage = { media: 8, weather: 7, gods: 8, upgrades: 6 }[feature];
    return s.started && s.tutorial.briefed >= stage;
  }
  buyPublisher(id: number) {
    return buyPublisher(this, id);
  }
  districtLevel(id: DistrictId) {
    return districtLevel(this.state, id);
  }
  districtUpgradeIssue(id: DistrictId) {
    return districtUpgradeIssue(this, id);
  }
  upgradeDistrict(id: DistrictId) {
    return upgradeDistrict(this, id);
  }
  bribeJournalist(id: number) {
    return bribeJournalist(this, id);
  }
  pressBriefing(id: number) {
    return pressBriefing(this, id);
  }
  payTaxes() {
    return settleTaxes(this);
  }
  invokeGod(kind: PactKind, target: number | null = null) {
    return invokeGod(this, kind, target);
  }
  repair(id: number) {
    return repairBuilding(this, id);
  }
  sealEntrance(id: number) {
    const s = this.state,
      b = s.buildings.find((b) => b.id === id && b.kind === 'entrance');
    const price = CATALOG.sealedEntrance.cost - CATALOG.entrance.cost;
    if (!b || !this.challengeUnlocked('weather') || s.cash < price)
      return false;
    this.pay(-price, 'Герметизация входа', 'construction');
    b.kind = 'sealedEntrance';
    b.purchaseCost = (b.purchaseCost ?? CATALOG.entrance.cost) + price;
    s.revision++;
    return true;
  }
  evacuate() {
    return evacuate(this);
  }
  setStatueGod(id: number, god: 'cthulhu' | 'moloch' | 'dagon') {
    const b = this.state.buildings.find(
      (b) => b.id === id && b.kind === 'statue',
    );
    if (
      !b ||
      !['cthulhu', 'moloch', 'dagon'].includes(god) ||
      this.statueFollowers(id).length
    )
      return false;
    b.god = god;
    this.state.revision++;
    return true;
  }
  grantStarterStatue() {
    const s = this.state;
    if (
      !s.order.starterGranted &&
      s.buildings.some((b) =>
        ['entrance', 'sealedEntrance'].includes(b.kind),
      )
    ) {
      s.order.starterGranted = true;
      s.order.freeStatues = 1;
    }
  }
  buildCost(kind: BuildingKind) {
    return kind === 'statue' && this.state.order.freeStatues > 0
      ? 0
      : CATALOG[kind].cost;
  }
  statueFollowers(id: number) {
    return this.state.order.followers.filter((f) => f.statueId === id);
  }
  statueYieldDetails(id: number) {
    const b = this.state.buildings.find(v => v.id === id && v.kind === 'statue');
    const followers = this.statueFollowers(id).filter(f => !f.life || f.life.role === 'worship');
    const base = followers.length * FOLLOWER_DAILY_YIELD;
    const adjusted = followers.reduce((n, f) => n + FOLLOWER_DAILY_YIELD * (f.life ? devotionFactor(f.life, this.state) : 1), 0);
    const archives = communityRooms(this).archives;
    const factors = b ? statueMultipliers(b, archives) : {library:0, libraryUpgrades:0, statueBonus:0,total:0};
    const active = !!b && this.status(b) === 'Работает';
    const sanctumMult = districtBonuses(this.state).sanctumEssenceMult;
    return {base, communityBonus: adjusted-base, libraryBonus: adjusted*(factors.library+factors.libraryUpgrades),
      statueBonus: adjusted*factors.statueBonus, active,
      total: active ? Math.round(adjusted*factors.total*sanctumMult*100)/100 : 0};
  }
  statueYield(id: number) { return this.statueYieldDetails(id).total; }
  setFollowerRole(id: number, role: OrderRole) { return setFollowerRole(this, id, role); }
  setOrderRest(auto: boolean) { return setOrderRest(this, auto); }
  setOrderStudy(study: OrderStudy | null) { return setOrderStudy(this, study); }
  renameFollower(id: number, name: string) { return renameFollower(this, id, name); }

  availableStatue() {
    return this.state.buildings.find(
      (b) =>
        b.kind === 'statue' &&
        this.status(b) === 'Работает' &&
        this.statueFollowers(b.id).length < STATUE_CAPACITY,
    );
  }
  renameVIP(id: VIP['id'], name: string) {
    const v = this.state.vip.find(
      (v) => v.id === id && v.status === 'member',
    );
    const clean = name.trim();
    if (!v || !validOrderName(clean)) return false;
    v.orderName = clean;
    return true;
  }
  advanceBriefing() {
    const s = this.state;
    if (!briefingPending(s)) return false;
    const pages = campaignBriefings(s);
    if (s.tutorial.page < pages.length - 1) {
      s.tutorial.page++;
      return false;
    }
    s.tutorial.briefed = s.mission;
    if(s.ghost && isCampaign(s) && s.mission>=11){s.mission=14;s.tutorial.briefed=14;s.challenge.campaign.phase='endless';}
    s.tutorial.page = 0;
    s.started = true;
    return true;
  }
  previousBriefingPage() {
    if (briefingPending(this.state))
      this.state.tutorial.page = Math.max(0, this.state.tutorial.page - 1);
  }
  get day() {
    return Math.floor(this.state.tick / 10 / DAY_SECONDS) + 1;
  }
  random() {
    this.state.seed =
      (Math.imul(this.state.seed, 1664525) + 1013904223) >>> 0;
    return this.state.seed / 4294967296;
  }
  message(text: string, kind: 'info' | 'good' | 'bad' = 'info') {
    const s = this.state;
    s.messages.unshift({ id: s.nextId++, text, kind });
    s.messages = s.messages.slice(0, 12);
  }
  pay(
    amount: number,
    label: string,
    category: Ledger['category'],
    source?: number,
  ) {
    const s = this.state;
    s.cash += amount;
    recordPayment(this, amount, label, category, source);
    s.ledger.unshift({ time: s.tick, label, amount, category });
    s.ledger = s.ledger.slice(0, 150);
    if (category === 'income') {
      s.revenue += amount;
      s.dayIncome += amount;
    }
    if (category === 'operations') {
      s.operatingCosts -= amount;
      s.dayCosts -= amount;
    }
  }
  entranceExposure(x: number, z: number) {
    const publicKinds = ['pier','airport','cafe','toilet','carousel','gift','bungalow','water','beach','stage','museum','lemonade','ringToss','miniGolf','lookout','casino'];
    return Math.min(Infinity, ...this.state.buildings.filter(b => publicKinds.includes(b.kind))
      .flatMap(b => this.cells(b).map(([bx,bz]) => Math.hypot(x-bx,z-bz))));
  }
  owned(x: number, z: number) {
    if (purchasedCell(this.worldProfile,x,z)) return true;
    if (isReclaimed(this.worldProfile)) return true;
    if (baseWorld(this.worldProfile) === 'expanded') {
      const p = parcelAt(x, z);
      return (
        !!p && (p.id === START_PARCEL || this.state.sectors.includes(p.id))
      );
    }
    return (
      (x >= 6 || this.state.sectors.includes(1)) &&
      (x <= 24 || this.state.sectors.includes(2)) &&
      (z <= 26 || this.state.sectors.includes(3)) &&
      z >= 3
    );
  }
  cells(b: Pick<Building, 'x' | 'z' | 'kind'>): Point[] {
    const out: Point[] = [];
    for (let x = b.x; x < b.x + CATALOG[b.kind].size; x++)
      for (let z = b.z; z < b.z + CATALOG[b.kind].size; z++)
        out.push([x, z]);
    return out;
  }
  ports(b: Pick<Building, 'x' | 'z' | 'kind'>): Point[] {
    const size = CATALOG[b.kind].size,
      out: Point[] = [];
    for (let n = 0; n < size; n++) {
      out.push(
        [b.x + n, b.z - 1],
        [b.x + n, b.z + size],
        [b.x - 1, b.z + n],
        [b.x + size, b.z + n],
      );
    }
    return out;
  }
  validate(
    kind: BuildingKind,
    x: number,
    z: number,
    layer: Layer,
    movingId?: number,
  ): string | null {
    const d = CATALOG[kind],
      moving = movingId === undefined ? undefined : this.state.buildings.find(b => b.id === movingId && b.kind === kind && b.layer === layer),
      s = moving ? {...this.state, buildings: this.state.buildings.filter(b => b.id !== movingId)} : this.state;
    if (movingId !== undefined && !moving) return 'Объект не найден';
    if (kind === 'corridor') return L('Выберите подземное помещение.', 'Choose an underground facility.');
    if (!d || !Number.isInteger(x) || !Number.isInteger(z))
      return 'Некорректное место';
    if (!moving && s.buildings.length >= buildingLimit(this.worldProfile))
      return 'Достигнут предел построек. Продайте ненужный объект, чтобы освободить место.';
    if (!moving && !buildingUnlocked(s, kind))
      return lockedReason(BUILDING_STAGE[kind]);
    const megaError = moving ? null : megaprojectRestriction(this, kind);
    if (megaError) return megaError;
    if (!moving && (kind === 'house' || kind === 'chapel'))
      return 'Это исходное здание острова';
    if ((d.layer ?? 'surface') !== layer)
      return layer === 'surface'
        ? 'Это подземное помещение'
        : 'Сначала переключитесь на поверхность';
    if (!moving && s.cash < this.buildCost(kind)) return 'Недостаточно денег';
    if (!moving && s.essence < (d.essenceCost ?? 0)) return 'Недостаточно адренохрома';
    if (
      layer === 'underground' &&
      !s.buildings.some((b) =>
        ['entrance', 'sealedEntrance'].includes(b.kind),
      )
    )
      return 'Сначала постройте подземный вход';
    if(layer==='surface') {
      const occupied=this.cells({kind,x,z});
      if(s.buildings.some(b=>b.layer==='surface'&&isHiddenEntrance(b.kind)&&entranceCells(b.x,b.z).some(p=>occupied.some(q=>p[0]===q[0]&&p[1]===q[1]))))
        return 'Оставьте ограждённую площадку входа свободной';
      if(isHiddenEntrance(kind)&&s.buildings.some(b=>b.layer==='surface'&&b.kind!=='path'&&this.cells(b).some(p=>entranceCells(x,z).some(q=>p[0]===q[0]&&p[1]===q[1]))))
        return 'Для ограды нужна свободная площадка 3×3';
    }
    const room = layer === 'underground' ? s.challenge.dungeon.rooms.find(r=>roomContains(r,x,z)) : undefined;
    for (const [cx, cz] of this.cells({ kind, x, z })) {
      if (room) {
        if(!roomContains(room,cx,cz)) return 'Помещение не помещается в этой комнате';
        const [px,pz]=roomPortal(room);
        if(cx===px && cz===pz) return 'Оставьте площадку подземного входа свободной';
      } else {
      if (
        (isTileWorld(this.worldProfile) ? Math.abs(cx)>MAX_COORD || Math.abs(cz)>MAX_COORD : cx < 1 || cz < 1 || cx >= this.size - 1 || cz >= this.size - 1) ||
        !isLand(this.world(cx), this.world(cz), 0.9, this.worldProfile)
      )
        return 'Здесь море — выберите сушу';
      if (!this.owned(cx, cz)) return 'Этот участок ещё не приобретён';
      }
      if (
        s.buildings.some(
          (b) =>
            b.layer === layer &&
            this.cells(b).some(([bx, bz]) => bx === cx && bz === cz),
        )
      )
        return 'Место уже занято';
      if (
        layer === 'underground' &&
        s.buildings.some(
          (b) =>
            ['entrance', 'sealedEntrance'].includes(b.kind) &&
            b.x === cx &&
            b.z === cz,
        )
      )
        return 'Оставьте площадку подземного входа свободной';
    }
    if (['entrance', 'sealedEntrance'].includes(kind) && this.entranceExposure(x,z) < 5)
      return 'Слишком людно. Отступите от туристических заведений минимум на пять клеток.';
    if(kind==='seawall' && !this.cells({kind,x,z}).some(([cx,cz])=>[[1,0],[-1,0],[0,1],[0,-1]].some(([dx,dz])=>!isLand(this.world(cx+dx),this.world(cz+dz),.9,this.worldProfile))))return 'Дамбу нужно поставить у воды';
    if (kind === 'pier') {
      if (s.buildings.some((b) => b.kind === 'pier'))
        return 'Для этого острова уже есть причал';
      const wx = this.world(x) + 1,
        wz = this.world(z) + 1;
      if (
        islandRadius(Math.atan2(wz, wx), this.worldProfile) -
          Math.hypot(wx, wz) >
        7
      )
        return 'Причал нужно поставить ближе к берегу';
    }
    return null;
  }
  relocationIssue(id: number) { return relocationIssue(this, id); }
  validateRelocation(id: number, x: number, z: number) {
    const b = this.state.buildings.find(item => item.id === id);
    return this.relocationIssue(id) ?? (b ? this.validate(b.kind, x, z, b.layer, id) : 'Объект не найден');
  }
  relocate(id: number, x: number, z: number, rotation: number) { return relocateBuilding(this, id, x, z, rotation); }
  build(
    kind: BuildingKind,
    x: number,
    z: number,
    layer: Layer,
    rotation = 0,
  ) {
    const error = this.validate(kind, x, z, layer);
    if (error) return { ok: false, error };
    const s = this.state,
      d = CATALOG[kind];
    const cost = this.buildCost(kind);
    this.pay(-cost, d.name, 'construction');
    if (kind === 'statue' && s.order.freeStatues > 0) s.order.freeStatues--;
    if (d.essenceCost)
      essenceChange(this, -d.essenceCost, 'Строительство: ' + d.name);
    const b: Building = {
      purchaseCost: cost,
      id: s.nextId++,
      kind,
      x,
      z,
      rotation,
      layer,
      earned: 0,
      served: 0,
      price: d.price ?? 0,
      level: 1,
      damage: 0,
      upgrades: [],
    };
    s.buildings.push(b);
    if(['casino','neverland','atlantis','eden'].includes(kind))mentorComment(this,'project');
    if (kind === 'entrance' || kind === 'sealedEntrance')
      this.grantStarterStatue();
    s.revision++;
    return { ok: true, id: b.id };
  }
  network(layer: 'surface'): Set<string> {
    if (this.cachedRevision !== this.state.revision || !this.networks.has(layer)) {
      this.networks.set(layer, walkingNetwork(this));
      this.cachedRevision = this.state.revision;
    }
    return this.networks.get(layer)!;
  }
  connected(b: Building) {
    if (['entrance','sealedEntrance'].includes(b.kind)) return true;
    if (b.layer === 'underground')
      return this.state.buildings.some(entry => isHiddenEntrance(entry.kind) && this.status(entry) === 'Работает');
    if (b.kind === 'pier')
      return this.ports(b).some((p) =>
        this.network('surface').has(key(...p)),
      );
    if (b.kind === 'path')
      return this.network('surface').has(key(b.x, b.z));
    return this.ports(b).some((p) => this.network('surface').has(key(...p)));
  }
  power() {
    const s = this.state,
      k = `${s.tick}:${s.revision}`;
    if (this.powerKey === k) return this.powerResult;
    this.powerKey = k;
    return (this.powerResult = {
      capacity:
        4 +
        s.buildings
          .filter(
            (b) =>
              b.kind === 'generator' &&
              this.connected(b) &&
              (b.damage ?? 0) < 75 &&
              (b.repairUntil ?? 0) <= s.tick &&
              this.cells(b).every((p) => floodDepth(this, ...p) < 0.35),
          )
          .reduce(
            (n, b) =>
              n +
              20 *
                (1 + upgradeValue(b, 'capacity')) *
                buildingEfficiency(b) *
                districtBonuses(s).bastionPowerMult *
                vipBonuses(s.vip).powerMult,
            0,
          ),
      used: s.buildings
        .filter((b) => this.connected(b))
        .reduce((sum, b) => sum + (CATALOG[b.kind].power ?? 0), 0),
    });
  }
  status(b: Building): string {
    if ((b.repairUntil ?? 0) > this.state.tick) return 'Идёт ремонт';
    if ((b.damage ?? 0) >= 75) return 'Требуется ремонт';
    if (b.kind === 'seawall') return 'Работает';
    const weather = weatherIssue(this, b.kind);
    if (weather) return weather;
    if (
      b.layer === 'surface' &&
      b.kind !== 'sealedEntrance' &&
      this.cells(b).some((p) => floodDepth(this, ...p) >= 0.35)
    )
      return 'Затоплено';
    if (b.kind === 'lamp') return 'Работает';
    if (!this.connected(b))
      return b.layer === 'underground'
        ? 'Подземный вход закрыт'
        : 'Нет свободного прохода к причалу';
    const d = CATALOG[b.kind];
    if (d.need) {
      const services = this.state.buildings.filter(
        (v) => CATALOG[v.kind].need && this.connected(v),
      );
      if (services.findIndex((v) => v.id === b.id) >= this.state.staff)
        return 'Нужен сотрудник';
    }
    if (d.power) {
      const demand = this.state.buildings
        .filter((v) => v.id <= b.id && this.connected(v))
        .reduce((sum, v) => sum + (CATALOG[v.kind].power ?? 0), 0);
      if (demand > this.power().capacity) return 'Не хватает мощности';
    }
    return 'Работает';
  }
  operational(kind: BuildingKind) {
    return this.state.buildings.some(
      (b) => b.kind === kind && this.status(b) === 'Работает',
    );
  }
  paths(from: Point, to: Point): Point[] {
    return walkingRoute(this.network('surface'),from,to);
  }
  nearestPort(b: Building, from: Point) {
    return this.ports(b)
      .filter((p) => this.network('surface').has(key(...p)))
      .sort(
        (a, c) =>
          Math.abs(a[0] - from[0]) +
          Math.abs(a[1] - from[1]) -
          Math.abs(c[0] - from[0]) -
          Math.abs(c[1] - from[1]),
      )[0];
  }
  remove(id: number) {
    const s = this.state,
      b = s.buildings.find((v) => v.id === id);
    if (!b) return 'Объект не найден';
    if (b.kind === 'statue' && this.statueFollowers(id).length)
      return 'У статуи есть последователи — её нельзя продать';
    if (['house', 'chapel', 'pier'].includes(b.kind))
      return 'Исходные здания и действующий причал сохраняются';
    if (
      b.kind === 'airport' &&
      s.transport.flights.some((f) => f.airportId === id)
    )
      return 'Дождитесь завершения рейса перед продажей аэропорта';
    if (
      s.guests.some((v) => v.target === id) ||
      (b.kind === 'path' && s.guests.length)
    )
      return L('Дождитесь, пока гости покинут объект. Новые посетители перестают прибывать в 20:00.', 'Wait for guests to leave the facility. New visitors stop arriving at 20:00.');
    if (
      ['entrance', 'sealedEntrance'].includes(b.kind) &&
      s.buildings.some((v) => v.layer === 'underground')
    )
      return 'Сначала уберите подземные помещения';
    s.buildings = s.buildings.filter((v) => v.id !== id);
    this.pay(
      Math.floor((b.purchaseCost ?? CATALOG[b.kind].cost) * 0.5),
      'Продажа: ' + CATALOG[b.kind].name,
      'construction',
    );
    s.revision++;
    refreshCommunityActivities(this);
    return null;
  }
  expand(sector: number) {
    const s = this.state;
    if (!featureUnlocked(s, 'territory')) return false;
    if (isReclaimed(this.worldProfile)) {
      const parcel = TERRITORIES[sector];
      if (!parcel || !Number.isInteger(sector) || s.sectors.includes(sector) || s.cash < parcel.cost) return false;
      this.pay(-parcel.cost, 'Намыв новой суши', 'construction');
      s.sectors.push(sector);
      s.challenge.world = isTileWorld(this.worldProfile) ? {...this.worldProfile,base:reclaimedProfile(s.sectors) as import('./world.ts').BaseWorld} : reclaimedProfile(s.sectors);
      s.revision++;
      return true;
    }
    if (this.worldProfile === 'expanded') {
      const parcel = TERRITORIES.find((p) => p.id === sector),
        owned = [START_PARCEL, ...s.sectors];
      if (
        !parcel ||
        owned.includes(sector) ||
        !adjacentParcel(sector, owned) ||
        s.cash < parcel.cost
      )
        return false;
      this.pay(-parcel.cost, 'Покупка территории', 'construction');
      s.sectors.push(sector);
      s.revision++;
      return true;
    }
    if (![1, 2, 3].includes(sector) || s.sectors.includes(sector))
      return false;
    const cost = 3000 + s.sectors.length * 1500;
    if (s.cash < cost) return false;
    this.pay(-cost, 'Покупка территории', 'construction');
    s.sectors.push(sector);
    s.revision++;
    return true;
  }
  reclaim(x: number,z: number) { return reclaimCell(this,x,z); }
  reclaimArea(x:number,z:number,size=2) { return reclaimArea(this,x,z,size); }
  reclaimIssue(x: number,z: number) { return reclamationIssue(this,x,z); }
  buyRoom() { return buyDungeonRoom(this); }
  switchRoom(id: number) {
    if(id!==0 && !this.state.challenge.dungeon.rooms.some(r=>r.id===id)) return false;
    this.state.challenge.dungeon.active=id; return true;
  }
  hire() {
    if (!featureUnlocked(this.state, 'management')) return false;
    if (
      this.state.cash < 250 ||
      this.state.staff >= (this.worldProfile !== 'legacy' ? 80 : 20)
    )
      return false;
    this.pay(-250, 'Найм сотрудника', 'operations');
    this.state.staff++;
    return true;
  }
  upgrade(id: number, branch: UpgradeBranch = 'capacity') {
    if (!this.challengeUnlocked('upgrades')) return false;
    const b = this.state.buildings.find((v) => v.id === id);
    if (!b || !canUpgrade(b) || !upgradeBranches(b).includes(branch))
      return false;
    const cost = upgradePrice(b);
    if (this.state.essence < cost) return false;
    const range = upgradeRange(branch, b.level),
      gain =
        Math.round(
          (range.min + this.random() * (range.max - range.min)) * 1000,
        ) / 1000;
    essenceChange(this, -cost, 'Улучшение: ' + CATALOG[b.kind].name);
    b.level++;
    (b.upgrades ??= []).push({ branch, gain, level: b.level });
    // The casino's income upgrade raises its displayed visit fee; guests see and pay the same price.
    if (b.kind === 'casino' && branch === 'quality') b.price = Math.min(100, Math.ceil(b.price * (1 + gain)));
    this.state.challenge.campaign.upgradeDone = true;
    this.state.revision++;
    this.message(
      `Улучшение завершено: +${Math.round(gain * 100)}%.`,
      'good',
    );
    return true;
  }
  setPrice(id: number, price: number) {
    if (!featureUnlocked(this.state, 'management')) return;
    const b = this.state.buildings.find((v) => v.id === id);
    if (b && Number.isInteger(price) && price >= 0 && price <= 100)
      b.price = price;
  }
  admissionsStatus(): 'briefing' | 'evacuating' | 'pier' | 'night' | 'open' {
    if (!featureUnlocked(this.state, 'park')) return 'briefing';
    if (this.state.challenge.evacuating) return 'evacuating';
    if (!this.operational('pier')) return 'pier';
    return isParkDaytime(this.state.tick) ? 'open' : 'night';
  }
  isOpen() { return this.admissionsStatus() === 'open'; }
  reserveNightGuest(id:number) {
    const s=this.state,g=s.guests.find(g=>g.id===id);
    if(!featureUnlocked(s,'underground') || !isParkDaytime(s.tick))return 'Приглашения на вечернюю программу оформляются днём';
    if(!g||g.status==='leaving'||g.age<18)return 'Этот посетитель уже уходит';
    if(!g.nightGuest && s.guests.filter(g=>g.nightGuest).length>=6)return 'В вечерней программе уже шесть гостей';
    g.nightGuest=!g.nightGuest;return true;
  }
  summonNightGuest() {
    const s = this.state;
    if (!featureUnlocked(s, 'underground'))
      return 'Эта программа откроется в следующем объяснении покровителя';
    if (!isRitualNight(s.tick))
      return 'Вечерний вызов гостей доступен с 20:00 до 08:00';
    if (s.challenge.evacuating)
      return 'Во время эвакуации приём гостей приостановлен';
    if (!this.operational('hall')) return 'Нужен действующий подземный зал';
    if (!this.operational('pier')) return 'Нужен работающий причал';
    const activeNight = s.guests.filter(
      (g) => g.nightGuest && g.status !== 'leaving',
    ).length;
    if (activeNight >= 6) return 'В вечерней программе уже шесть гостей';
    // First recall any adult guest who is still walking toward the pier.
    const departing = s.guests.find(
      (g) => g.status === 'leaving' && g.age >= 18 && !g.nightGuest,
    );
    if (departing) {
      departing.nightGuest = true;
      departing.status = 'idle';
      departing.target = null;
      departing.route = [];
      departing.timer = 0;
      this.choose(departing);
      this.message(`${departing.name} остался на вечернюю программу в клубе.`, 'info');
      return true;
    }
    if (s.guests.length >= 200) return 'На острове слишком много посетителей';
    const pier = s.buildings.find(
      (b) => b.kind === 'pier' && this.status(b) === 'Работает',
    );
    const port = pier && this.nearestPort(pier, [this.size / 2, 6]);
    if (!pier || !port) return 'Нужен работающий причал';
    const id = s.nextId++;
    const names = id % 3 === 0 ? RICH_NAMES : VISITOR_NAMES;
    const chapel = s.buildings.find((b) => b.kind === 'chapel');
    const chapelPort = chapel && this.nearestPort(chapel, port);
    const guest: Guest = {
      id,
      name: names[Math.floor(this.random() * names.length)],
      age: 24 + Math.floor(this.random() * 43),
      budget: 75 + Math.floor(this.random() * 70),
      x: port[0],
      z: port[1],
      color: Math.floor(this.random() * (id % 3 === 0 ? 4 : 3)),
      isDwarf: id % 3 === 0,
      experience: freshExperience(
        s.challenge.nextProfileId++,
        180,
        1,
      ),
      hunger: 75,
      fun: 75,
      comfort: 75,
      happiness: 74,
      ageSeconds: 0,
      status: 'idle',
      target: null,
      route: chapelPort ? this.paths(port, chapelPort) : [],
      nightGuest: true,
      timer: 10,
      visits: 0,
    };
    s.guests.push(guest);
    this.message(`${guest.name} прибыл по закрытому приглашению клуба.`, 'info');
    return true;
  }
  leave(g: Guest) {
    delete g.arrivalY;
    delete g.queueJoined;delete g.queueSeconds;
    const pier = this.state.buildings.find((b) => b.kind === 'pier');
    if (!pier) return;
    const p = this.nearestPort(pier, [g.x, g.z]);
    if (!p) return;
    g.target = null;
    g.status = 'leaving';
    g.route = this.paths([Math.round(g.x), Math.round(g.z)], p);
    g.timer = 0;
  }
  spawn() {
    const s = this.state;
    if (!this.isOpen() || s.guests.length >= 200) return;
    const pier = s.buildings.find(
      (b) => b.kind === 'pier' && this.status(b) === 'Работает',
    );
    if (
      !pier ||
      s.transport.boats.some(
        (b) => b.pierId === pier.id && b.elapsed < BOAT_DEPARTURE,
      )
    )
      return;
    const demand = clamp(
      (1.15 -
        (s.ticket - 12) * 0.035 +
        s.trust * 0.004 +
        this.prestige() * 0.005 -
        s.heat * 0.005) *
        this.settings.demand *
        reviewDemand(this) *
        admissionValue(this) *
        publicationDemand(this) *
        districtBonuses(s).prestigeDemandMult *
        vipBonuses(s.vip).demandMult *
        (s.challenge.pacts.some(
          (p) => p.kind === 'gold' && p.until > s.tick,
        )
          ? 1.15
          : 1) *
        (s.challenge.pacts.some(
          (p) => p.kind === 'vanishing' && p.until > s.tick,
        )
          ? 0.85
          : 1),
      0.15,
      2,
    );
    if (this.random() > Math.min(1, demand)) return;
    const boatId = s.nextId++,
      passengers = Math.min(
        200 -
          s.guests.length -
          s.transport.boats.reduce(
            (n, b) => n + (b.cancelled ? 0 : b.passengers - b.unloaded),
            0,
          ),
        Math.max(2, Math.round(demand * 4)),
      );
    if (passengers < 1) return;
    s.transport.boats.push({
      id: boatId,
      manifest: reserveReturning(this, boatId, passengers),
      pierId: pier.id,
      elapsed: 0,
      passengers,
      unloaded: 0,
      cancelled: false,
    });
  }
  private disembark(
    pier: Building,
    passenger?: { profileId: number | null; bookingId: number | null },
  ) {
    const s = this.state;
    if (!this.isOpen() || s.guests.length >= 200 || !this.operational('pier'))
      return;
    const port = this.nearestPort(pier, [this.size / 2, 6]);
    if (!port) return;
    const budget = Math.round(
      (75 + Math.floor(this.random() * 70)) * vipBonuses(s.vip).guestBudgetMult,
    );
    if (s.ticket > budget * 0.35) return;
    const id = s.nextId++;
    const names = id % 3 === 0 ? RICH_NAMES : VISITOR_NAMES;
    const profile = s.challenge.profiles.find(
      (p) => p.id === passenger?.profileId,
    );
    if (
      profile &&
      s.guests.some((g) => g.experience?.profileId === profile.id)
    )
      return;
    const guest: Guest = {
      id,
      name:
        profile?.name ?? names[Math.floor(this.random() * names.length)],
      age: profile?.age ?? 24 + Math.floor(this.random() * 43),
      budget: budget - s.ticket,
      x: dockPosition(pier, this.worldProfile).x / 2 + this.size / 2,
      z: dockPosition(pier, this.worldProfile).z / 2 + this.size / 2,
      color:
        profile?.color ??
        Math.floor(this.random() * (id % 3 === 0 ? 4 : 3)),
      isDwarf: profile?.isDwarf ?? id % 3 === 0,
      experience: freshExperience(
        profile?.id ?? s.challenge.nextProfileId++,
        120 + Math.round(this.random() * 120),
        (profile?.visits ?? 0) + 1,
      ),
      arrivalY: this.pierDeckHeight(pier),
      hunger: 45 + this.random() * 20,
      fun: 30 + this.random() * 25,
      comfort: 55 + this.random() * 20,
      happiness: 72,
      ageSeconds: 0,
      status: 'arriving',
      target: null,
      route: [[pier.x + 0.5, pier.z + 0.5], port],
      timer: 0,
      visits: 0,
    };
    s.guests.push(guest);
    sourceGuestSpend(this, guest, s.ticket);
    if (passenger?.bookingId)
      s.challenge.bookings = s.challenge.bookings.filter(
        (b) => b.id !== passenger.bookingId,
      );
    s.challenge.daily.visitors++;
    s.totalVisitors++;
    this.pay(s.ticket, 'Входной билет', 'income');
  }
  private pierDeckHeight(pier: Building) {
    const p = buildingCenter(pier, this.worldProfile);
    return Math.max(0.8, elevation(p.x, p.z, this.worldProfile) + 0.23);
  }
  private stepTransport(dt: number) {
    const s = this.state;
    for (const boat of s.transport.boats) {
      boat.elapsed += dt;
      const pier = s.buildings.find((b) => b.id === boat.pierId);
      if (!this.isOpen() || !pier || this.status(pier) !== 'Работает')
        boat.cancelled = true;
      if (
        !boat.cancelled &&
        pier &&
        boat.unloaded < boat.passengers &&
        boat.elapsed >= BOAT_LANDING + boat.unloaded * 0.8 &&
        boat.elapsed < BOAT_DEPARTURE
      ) {
        this.disembark(pier, boat.manifest?.[boat.unloaded]);
        boat.unloaded++;
      }
    }
    for (const boat of s.transport.boats)
      if (boat.elapsed >= BOAT_DURATION)
        for (const booking of s.challenge.bookings)
          if (booking.reservedBoat === boat.id) booking.reservedBoat = null;
    s.transport.boats = s.transport.boats.filter(
      (b) => b.elapsed < BOAT_DURATION,
    );
    for (const flight of s.transport.flights) {
      flight.elapsed += dt;
      const airport = s.buildings.find((b) => b.id === flight.airportId);
      const vip = s.vip.find((v) => v.id === flight.vipId);
      if (
        !flight.landed &&
        !flight.diverted &&
        (!airport || this.status(airport) !== 'Работает')
      ) {
        flight.diverted = true;
        if (vip) vip.status = 'failed';
        this.message(
          'Рейс VIP перенаправлен: аэропорт перестал работать. Восстановите свободный проход и питание перед новым приглашением.',
          'bad',
        );
      }
      if (
        !flight.landed &&
        !flight.diverted &&
        flight.elapsed >= FLIGHT_LANDING
      ) {
        flight.landed = true;
        if (vip?.status === 'flying') {
          vip.status = 'invited';
          vip.remaining = 45;
          this.message(
            `${VIP_PROFILES[vip.id].name} прибыл самолётом. Начался визит на 45 секунд.`,
            'good',
          );
        }
      }
    }
    s.transport.flights = s.transport.flights.filter(
      (f) => f.elapsed < FLIGHT_DURATION,
    );
  }
  choose(g: Guest) {
    delete g.queueJoined;delete g.queueSeconds;
    const s = this.state;
    const waitAtChapel = () => {
      const chapel=s.buildings.find(b=>b.kind==='chapel');
      const port=chapel&&this.nearestPort(chapel,[g.x,g.z]);
      g.target=null;g.status='idle';g.timer=10;
      if(port)g.route=this.paths([g.x,g.z],port);
    };
    if(g.nightGuest && isRitualNight(s.tick)) {
      waitAtChapel();
      return;
    }
    if (
      !this.isOpen() ||
      !g.nightGuest && g.ageSeconds > (g.experience?.plannedStay ?? 180) ||
      g.budget < 3
    ) {
      if (g.nightGuest && !s.challenge.evacuating) {
        waitAtChapel();
        return;
      }
      if (g.experience && !g.experience.departureReason)
        g.experience.departureReason = !this.isOpen()
          ? 'Парк закрыт'
          : g.budget < 3
            ? 'Бюджет исчерпан'
            : 'Визит завершён';
      this.leave(g);
      return;
    }
    const candidates = s.buildings.filter(
      (b) =>
        CATALOG[b.kind].need &&
        this.status(b) === 'Работает' &&
        b.price <= g.budget &&
        b.price <= (CATALOG[b.kind].price ?? 0) * 2.4 + 5,
    );
    candidates.sort((a, b) => this.utility(b, g) - this.utility(a, g));
    const target = candidates.find((b) => this.utility(b, g) > -15);
    if (!target) {
      g.timer = 4;
      g.happiness = clamp(g.happiness - 2);
      if (g.ageSeconds > 65) {
        if (g.nightGuest && !s.challenge.evacuating) {
          waitAtChapel();
          return;
        }
        if (g.experience)
          g.experience.departureReason = 'Нет доступных развлечений';
        this.leave(g);
      }
      return;
    }
    const p = this.nearestPort(target, [g.x, g.z]);
    if (!p) return;
    g.target = target.id;
    g.route = this.paths([Math.round(g.x), Math.round(g.z)], p);
    g.status = 'walking';
    g.timer = 0;
  }
  utility(b: Building, g: Guest) {
    const d = CATALOG[b.kind],
      need = d.need ? g[d.need] : 100,
      dist = Math.abs(b.x - g.x) + Math.abs(b.z - g.z),
      queued = this.state.guests.filter((v) => v.target === b.id).length;
    return (
      (100 - need) * 0.8 -
      dist * 1.6 -
      b.price * 0.65 -
      queued * 3 +
      (b.kind === 'carousel' ? 8 : 0) +
      (activity(b.kind)
        ? (g.experience?.boredom ?? 0) * 0.35 +
          (this.state.challenge.campaign.phase !== 'prologue' && !(g.experience?.activities[activity(b.kind)!] ?? 0) ? 16 : 0) -
          (g.experience?.activities[activity(b.kind)!] ?? 0) * 12
        : 0)
    );
  }
  occupancy(b: Building) {
    const guests=this.state.guests.filter(g=>g.target===b.id);
    return {
      inside:guests.filter(g=>g.status==='service').length,
      capacity:serviceCapacity(b, buildingDistrictCapacityMult(this.state, b.kind)),
      queue:guests.filter(g=>g.status==='queue').length,
      arriving:guests.filter(g=>g.status==='walking').length,
      longestWait:Math.max(0,...guests.filter(g=>g.status==='queue').map(g=>g.queueSeconds??0)),
    };
  }
  queuePatience(g: Guest) { return (22+g.id%13)/this.settings.needs; }
  private abandonQueue(g:Guest,b:Building) {
    const alternatives=this.state.buildings.filter(other=>other.id!==b.id&&other.kind===b.kind&&other.price<=g.budget&&this.status(other)==='Работает');
    alternatives.sort((a,b)=>this.utility(b,g)-this.utility(a,g));
    for(const other of alternatives){
      const load=this.occupancy(other),port=this.nearestPort(other,[g.x,g.z]);
      if(!port||load.inside+load.queue+load.arriving>=load.capacity)continue;
      const route=this.paths([g.x,g.z],port);if(!route.length&&Math.hypot(g.x-port[0],g.z-port[1])>.5)continue;
      g.target=other.id;g.route=route;g.status='walking';g.queueSeconds=0;delete g.queueJoined;
      g.happiness=clamp(g.happiness-5);return;
    }
    if (g.nightGuest && !this.state.challenge.evacuating) {
      g.target = null;
      g.status = 'idle';
      g.timer = 1;
      delete g.queueJoined;
      delete g.queueSeconds;
      g.happiness = clamp(g.happiness - 5);
      return;
    }
    if(g.experience)g.experience.departureReason='Слишком долго в очереди';
    g.happiness=Math.min(g.happiness,30);g.nightGuest=false;this.leave(g);
  }
  step() {
    const s = this.state;
    if (!s.started || s.mini || briefingPending(s) || s.bankruptDays >= 3)
      return;
    const wasDay=isParkDaytime(s.tick);
    s.tick++;
    stepDistrict(this);
    const nowDay=isParkDaytime(s.tick);
    if(wasDay && !nowDay) {
      for(const boat of s.transport.boats)boat.cancelled=true;
      if (
        featureUnlocked(s, 'underground') &&
        this.operational('hall') &&
        !s.challenge.evacuating &&
        !s.guests.some((g) => g.nightGuest)
      ) {
        let kept = 0;
        for (const g of s.guests) {
          if (kept >= 3) break;
          if (g.age >= 18 && g.status !== 'leaving') {
            g.nightGuest = true;
            kept++;
          }
        }
      }
      for(const g of s.guests) {
        if(g.nightGuest){g.status='idle';g.target=null;g.route=[];g.timer=0;}
        else {if(g.experience)g.experience.departureReason='Парк закрылся на ночь';this.leave(g);}
      }
      this.message('Парк закрыт до 08:00. Началось время ночных практик.','info');
    } else if(!wasDay && nowDay) {
      for(const g of s.guests.filter(g=>g.nightGuest)){g.nightGuest=false;this.leave(g);}
      this.message(this.isOpen() ? 'Рассвет. Парк вновь принимает гостей.' : this.state.challenge.evacuating ? 'Рассвет. Приём гостей приостановлен до окончания эвакуации.' : 'Рассвет. Для приёма гостей нужен работающий причал.','info');
    }
    const dt = 0.1;
    s.challenge.pacts = s.challenge.pacts.filter((p) => p.until > s.tick);
    stepDisasters(this);
    stepInvestigations(this);
    if (s.tick % 60 === 0) this.spawn();
    this.stepTransport(dt);
    stepCommunity(this);
    const hot =
      s.challenge.weather?.kind === 'heat' &&
      s.challenge.weather.stage === 'active';
    const cooling =
      hot &&
      this.operational('water') &&
      (this.operational('garden') || this.operational('museum'));
    // Departures replace s.guests; the iterator keeps the original array for this tick.
    for (const g of s.guests) {
      g.ageSeconds += dt;
      const waitingEvening = !!(g.nightGuest && isRitualNight(s.tick));
      if(!(g.nightGuest&&g.target===null))stepExperience(this, g, dt);
      if (!waitingEvening) {
        g.hunger = clamp(g.hunger - 0.24 * dt * this.settings.needs);
        g.fun = clamp(g.fun - 0.35 * dt * this.settings.needs);
        g.comfort = clamp(
          g.comfort -
            0.26 * dt * this.settings.needs * (hot && !cooling ? 1.8 : 1),
        );
      }
      g.timer = Math.max(0, g.timer - dt);
      if(g.route.length && g.status!=='arriving' && !this.network('surface').has(key(...g.route[0]))) {
        const destination=g.route[g.route.length-1];g.route=this.paths([g.x,g.z],destination);
        if(!g.route.length && g.status!=='leaving'){g.target=null;g.status='idle';}
      }
      if (g.route.length) {
        const [x, z] = g.route[0],
          dx = x - g.x,
          dz = z - g.z,
          dist = Math.hypot(dx, dz),
          move = 1.4 * dt;
        if (dist <= move) {
          g.x = x;
          g.z = z;
          g.route.shift();
        } else {
          g.x += (dx / dist) * move;
          g.z += (dz / dist) * move;
        }
        continue;
      }
      if (g.status === 'leaving') {
        reviewVisit(this, g);
        s.guests = s.guests.filter((v) => v.id !== g.id);
        continue;
      }
      if (g.status === 'arriving') {
        g.status = 'idle';
        delete g.arrivalY;
      }
      if (g.status === 'walking') {g.status = 'queue';g.queueJoined=s.tick;g.queueSeconds=0;}
      if (g.status === 'queue') {
        g.queueJoined??=s.tick;g.queueSeconds=(g.queueSeconds??0)+dt;
        const b = s.buildings.find((v) => v.id === g.target),
          d = b && CATALOG[b.kind];
        if (!b || !d || this.status(b) !== 'Работает') {
          g.status = 'idle';
          g.target = null;
          delete g.queueJoined;delete g.queueSeconds;
          continue;
        }
        if(g.queueSeconds>=this.queuePatience(g)){this.abandonQueue(g,b);continue;}
        const ahead=s.guests.some(v=>v.target===b.id&&v.status==='queue'&&v.id!==g.id&&((v.queueJoined??s.tick)<g.queueJoined!||(v.queueJoined??s.tick)===g.queueJoined!&&v.id<g.id));
        if (
          !ahead &&
          s.guests.filter(
            (v) => v.target === b.id && v.status === 'service',
          ).length < serviceCapacity(b, buildingDistrictCapacityMult(s, b.kind))
        ) {
          if (g.budget < b.price) {
            g.status = 'idle';
            g.target = null;
            continue;
          }
          const vb = vipBonuses(s.vip);
          const revenue = Math.round(
            b.price * buildingDistrictRevenueMult(s, b.kind) * vb.revenueMult,
          );
          g.budget -= b.price;
          this.pay(revenue, d.name, 'income', b.id);
          sourceGuestSpend(this, g, b.price);
          const stock =
            d.need === 'hunger' || b.kind === 'gift'
              ? Math.ceil(
                  b.price *
                    (this.operational('warehouse') ? 0.2 : 0.3) *
                    districtBonuses(s).commerceSupplyMult *
                    vb.supplyMult,
                )
              : 0;
          if (stock)
            this.pay(-stock, 'Снабжение: ' + d.name, 'operations', b.id);
          b.earned += revenue - stock;
          b.served++;
          s.totalServices++;
          g.status = 'service';
          delete g.queueJoined;delete g.queueSeconds;
          g.timer = serviceDuration(b);
          g.visits++;
        } else {
          g.happiness = clamp(g.happiness - 0.2 * dt);
          if (g.happiness < 40) this.abandonQueue(g,b);
        }
      }
      if (g.status === 'service' && g.timer === 0) {
        const b = s.buildings.find((v) => v.id === g.target);
        if (b) {
          const d = CATALOG[b.kind];
          const satisfaction = serviceSatisfaction(this, g, b);
          enjoyedActivity(this, g, b.kind);
          if (d.need) g[d.need] = clamp(90 + b.level * 3);
          g.happiness = clamp(
            g.happiness +
              7 * satisfaction * districtBonuses(s).wonderHappinessMult +
              upgradeValue(b, 'quality') * 15 * Math.max(0.25, satisfaction) +
              vipBonuses(s.vip).happinessFlat,
          );
        }
        g.status = 'idle';
        g.target = null;
        g.timer = 1;
      }
      if (g.status === 'idle' && g.timer === 0) this.choose(g);
    }
    for (const v of s.vip)
      if (v.status === 'invited') {
        v.remaining -= dt;
        if (v.remaining <= 0) {
          const profile = VIP_PROFILES[v.id];
          const okay =
            this.operational('bungalow') &&
            profile.requires.every((k) => this.operational(k));
          if (okay && s.trust >= profile.minTrust) {
            v.status = 'member';
            s.influence = clamp(s.influence + 15);
            this.message(profile.joinedNotice, 'good');
          } else {
            v.status = 'failed';
            this.message(
              'VIP уехал: условия контракта не были выполнены.',
              'bad',
            );
          }
        }
      }
    if (wasDay && !nowDay) {
      const vb = vipBonuses(s.vip);
      const cost =
        s.buildings.reduce(
          (n, b) =>
            n +
            CATALOG[b.kind].upkeep / (1 + upgradeValue(b, 'resilience')),
          0,
        ) *
          districtBonuses(s).bastionUpkeepMult *
          vb.upkeepMult +
        s.staff * (this.operational('staff') ? 30 : 40);
      this.pay(
        -Math.round(cost * this.settings.upkeep),
        'Эксплуатация и зарплаты',
        'operations',
      );
      if (vb.dailyDividend > 0) {
        this.pay(vb.dailyDividend, 'Дивиденды совета VIP', 'income');
      }
      if (vb.dailyTrustFlat > 0) {
        s.trust = clamp(s.trust + vb.dailyTrustFlat);
      }
      closeDaily(this);
      s.history.push({day:this.day,income:s.dayIncome,cost:s.dayCosts});
      s.history=s.history.slice(-14);s.dayIncome=0;s.dayCosts=0;
      s.heat=clamp(s.heat-(s.incidents.length?1:5));
      s.bankruptDays=s.cash < -3000 ? s.bankruptDays+1 : 0;
    }
    if (!wasDay && nowDay) {
      if (
        this.operational('chapel') &&
        s.totalVisitors > 0 &&
        s.operations > 0
      )
        essenceChange(
          this,
          Math.min(5, Math.floor(s.totalVisitors / 12)),
          'Молельня',
        );
      closeCommunityDay(this);
      closeNightReport(this);
    }
  }
  prestige() {
    const s = this.state;
    return clamp(
      s.buildings.filter((b) => b.kind === 'carousel').length * 8 +
        s.buildings.filter((b) => b.kind === 'bungalow').length * 3 +
        Math.sqrt(
          s.buildings.filter((b) => CATALOG[b.kind].category === 'nature')
            .length,
        ) *
          2 +
        vipBonuses(s.vip).prestigeFlat +
        megaprojectPrestige(this) +
        districtBonuses(s).prestigeFlat -
        s.challenge.recovery.stigma,
      -100,
      100,
    );
  }
  missionDone() {
    const s = this.state;
    if (briefingPending(s)) return false;
    if (isCampaign(s)) return campaignDone(this);
    switch (s.mission) {
      case 0:
        return this.operational('pier');
      case 1:
        return this.operational('cafe') && this.operational('toilet');
      case 2:
        return this.operational('carousel');
      case 3:
        return s.revenue >= 500;
      case 4:
        return s.operations > 0;
      case 5:
        return this.operational('hall');
      case 6:
        return s.vip.some((v) => v.status === 'member');
      case 7:
        return true;
      case 8:
        return s.trust >= 65 && s.incidents.length === 0;
      default:
        return false;
    }
  }
  claimMission() {
    const s = this.state;
    if (isCampaign(s)) return claimCampaign(this);
    if (!this.missionDone() || s.mission >= 9) return false;
    const m = MISSIONS[s.mission];
    if (m.reward) this.pay(m.reward, 'Награда за задание', 'story');
    if (s.mission === 7) {
      s.ghost = true;
      s.trust = clamp(s.trust - 24);
      s.heat = clamp(s.heat + 25);
      s.incidents.push({
        id: s.nextId++,
        title: 'Наследие владельца',
        evidence: 1,
        day: this.day,
      });
      this.message(
        'Новая глава: остров переходит под ваше управление. Покровитель продолжит помогать — в иной форме.',
        'info',
      );
    }
    s.mission++;
    s.tutorial.page = 0;
    return true;
  }
  startMini(mode: MiniGame['mode'], targetId?: number) {
    const s = this.state;
    if (!featureUnlocked(s, mode === 'ceremony' ? 'club' : 'underground'))
      return 'Эта программа откроется в следующем объяснении покровителя';
    if (s.mini) return 'Операция уже идёт';
    if(mode!=='ceremony' && !isRitualNight(s.tick)) return 'Эта практика доступна с 20:00 до 08:00';
    if (this.day === s.lastOperationDay)
      return 'Следующая программа доступна завтра';
    if (s.cash < 120) return 'Подготовка стоит $120';
    if (!this.operational('chapel'))
      return 'Обеспечьте свободный проход к молельне';
    const target =
      mode === 'ceremony'
        ? null
        : s.guests.find((g) => g.id === targetId && g.age >= 18 && g.status!=='leaving');
    if (mode !== 'ceremony' && !target)
      return 'Выберите взрослого посетителя';
    if (mode !== 'ceremony' && !this.operational('hall'))
      return 'Нужен действующий подземный зал';
    if (mode !== 'ceremony' && !this.availableStatue())
      return 'Нет свободного места у работающей статуи. Постройте новую статую.';
    const puzzle=makeRitualPuzzle(()=>this.random(),s.operations,s.challenge.campaign.phase==='prologue'?'relaxed':s.difficulty);
    const pattern=[0,0,0,0],symbols=[0,0,0,0];
    this.pay(-120, 'Подготовка тайной программы', 'operations');
    s.mini = {
      mode,
      targetId: target?.id ?? null,
      targetName: target
        ? `${target.name}, ${target.age}`
        : 'Закрытая церемония',
      pattern,
      symbols,
      moves: puzzle.budget,
      puzzle,
      instability: Math.max(
        0,
        (mode === 'ceremony' ? 0 : mode === 'portal' ? 20 : 30) +
          this.settings.instability,
      ),
      boosted: false,
    };
    return null;
  }
  rotateRune(index: number) {
    const m = this.state.mini;
    if(m?.puzzle){const ok=puzzleMove(m.puzzle,index);m.moves=m.puzzle.budget-m.puzzle.used;return ok;}
    if (
      !m ||
      !Number.isInteger(index) ||
      index < 0 ||
      index >= 4 ||
      m.moves <= 0
    )
      return false;
    m.symbols[index] = (m.symbols[index] + 1) % 3;
    m.moves--;
    return true;
  }
  boost() {
    const m = this.state.mini;
    if (!m || m.puzzle || m.boosted || m.moves < 1) return false;
    m.boosted = true;
    m.instability += 30;
    m.moves--;
    return true;
  }
  finishMini(abort = false) {
    const s = this.state,
      m = s.mini;
    if (!m) return false;
    const match = m.symbols.filter((v, i) => v === m.pattern[i]).length;
    const statue =
      m.mode === 'ceremony' ? undefined : this.availableStatue();
    const target = s.guests.find((g) => g.id === m.targetId);
    const success =
      !abort &&
      (m.puzzle ? puzzleSolved(m.puzzle) : match >= 3) &&
      m.instability < 60 &&
      (m.mode === 'ceremony' || !!(statue && target));
    let amount = 0;
    if (success) {
      amount = Math.round(
        (m.mode === 'ceremony' ? 18 : 28) *
          (m.puzzle ? 1 : match / 4) *
          (m.boosted ? 1.4 : 1) *
          (this.operational('library') ? 1.2 : 1) *
          districtBonuses(s).sanctumEssenceMult,
      );
      essenceChange(this, amount, 'Тайная программа');
      s.operations++;
      if (m.mode !== 'ceremony') {
        s.order.followers.push({
          id: s.nextId++,
          name: target!.name,
          statueId: statue!.id,
          joinedDay: this.day,
          appearance: {color:target!.color,isDwarf:!!target!.isDwarf},
        });
        initializeCommunity(s);
        refreshCommunityActivities(this);
        s.guests = s.guests.filter((g) => g.id !== m.targetId);
        s.heat = clamp(
          s.heat +
            Math.round(
              14 *
                districtBonuses(s).sanctumHeatMult *
                vipBonuses(s.vip).heatGainMult,
            ),
        );
        s.incidents.push({
          id: s.nextId++,
          title: 'Аномальное исчезновение',
          evidence: 1,
          day: this.day,
        });
      }
      this.message(`Программа завершена. Адренохром +${amount}.`, 'good');
    } else {
      if (!abort) {
        s.heat = clamp(s.heat + 12);
        this.pay(
          -Math.round(180 * this.settings.fines),
          'Штраф за инцидент',
          'operations',
        );
        s.incidents.push({
          id: s.nextId++,
          title: 'Срыв тайной программы',
          evidence: 1,
          day: this.day,
        });
      }
      this.message(
        abort
          ? s.challenge.campaign.phase==='prologue'
            ? L('Учебная попытка отменена. Деньги за подготовку возвращены. Можно попробовать снова.','Practice attempt cancelled. Preparation refunded. You may try again.')
            : 'Программа отменена. Подготовка израсходована.'
          : `Программа сорвалась. Внимание +12, штраф $${Math.round(180 * this.settings.fines)}.`,
        'bad',
      );
    }
    s.lastOperationDay = abort && s.challenge.campaign.phase==='prologue' ? -1 : this.day;
    if(abort && s.challenge.campaign.phase==='prologue')this.pay(120,'Возврат за учебную попытку','operations');
    s.mini = null;
    return { success, amount };
  }
  resolveIncident(id: number, method: 'audit' | 'archive' | 'bribe') {
    if (!featureUnlocked(this.state, method === 'audit' ? 'club' : method))
      return false;
    const s = this.state,
      c = s.incidents.find((v) => v.id === id);
    if (!c) return false;
    if (method === 'audit') {
      if (s.cash < 700) return false;
      this.pay(-700, 'Урегулирование дела', 'operations');
      s.trust = clamp(s.trust + 8);
      s.heat = clamp(s.heat - 12);
      s.incidents = s.incidents.filter((v) => v.id !== id);
    } else if (method === 'archive') {
      if (s.essence < 20) return false;
      essenceChange(this, -20, 'Архив забвения');
      c.evidence--;
      s.heat = clamp(s.heat + 5);
      if (c.evidence <= 0)
        s.incidents = s.incidents.filter((v) => v.id !== id);
      this.message('Архив забвения поглотил жетон улик. Внимание +5.');
    } else {
      if (s.cash < 900) return false;
      this.pay(-900, 'Сделка с вымышленным таблоидом', 'operations');
      if (this.random() < 0.65) {
        s.heat = clamp(s.heat - 18);
        s.incidents = s.incidents.filter((v) => v.id !== id);
      } else {
        s.heat = clamp(s.heat + 15);
        c.title = 'Огласка сомнительной сделки';
        this.message(
          'Редакция предала сделку огласке. Дело осталось открытым.',
          'bad',
        );
      }
    }
    return true;
  }
  festival() {
    const s = this.state;
    if (!featureUnlocked(s, 'festival')) return false;
    if (s.cash < 450 || s.lastFestivalDay === this.day) return false;
    this.pay(-450, 'Открытый день курорта', 'operations');
    s.trust = clamp(s.trust + 8);
    s.lastFestivalDay = this.day;
    this.message(
      'Открытый день: доверие +8. Дела требуют отдельных решений.',
      'good',
    );
    return true;
  }
  vipIssue(id: VIP['id']): string | null {
    const s = this.state;
    const profile = VIP_PROFILES[id];
    if (!featureUnlocked(s, 'vip')) return lockedReason(6);
    if (s.vip.some((v) => v.id === id && v.status !== 'failed'))
      return 'Этот VIP уже приглашён';
    if (!this.operational('airport'))
      return 'Нужен работающий аэропорт: постройте его, оставьте проход и подведите электричество';
    if (s.transport.flights.length)
      return 'Полоса занята. Дождитесь завершения текущего рейса';
    if (s.trust < profile.minTrust)
      return `Для визита нужно доверие не ниже ${profile.minTrust}`;
    if (s.cash < profile.cost || s.influence < profile.influenceCost)
      return `Нужно $${profile.cost} и ${profile.influenceCost} влияния`;
    if (!this.operational('bungalow'))
      return 'Подготовьте действующее бунгало';
    const missing = profile.requires.filter((k) => !this.operational(k));
    if (missing.length) {
      if (id === 'singer') return 'Для Ланы нужна карусель';
      if (id === 'chef') return 'Для Марка нужны кафе и водоснабжение';
      return `Нужны работающие объекты: ${missing.map((k) => CATALOG[k].name).join(', ')}`;
    }
    return null;
  }
  invite(id: VIP['id']) {
    const issue = this.vipIssue(id);
    if (issue) return issue;
    const s = this.state;
    const profile = VIP_PROFILES[id];
    const airport = s.buildings.find(
      (b) => b.kind === 'airport' && this.status(b) === 'Работает',
    )!;
    this.pay(-profile.cost, 'Контракт VIP', 'operations');
    s.influence -= profile.influenceCost;
    s.vip = s.vip.filter((v) => v.id !== id);
    s.vip.push({
      id,
      status: 'flying',
      remaining: 45,
      ...(s.challenge.campaign.formerVIPNames[id]
        ? { orderName: s.challenge.campaign.formerVIPNames[id] }
        : {}),
    });
    s.transport.flights.push({
      id: s.nextId++,
      airportId: airport.id,
      vipId: id,
      elapsed: 0,
      landed: false,
      diverted: false,
    });
    this.message(
      'VIP подтвердил приглашение. Самолёт вылетел к островному аэропорту.',
      'info',
    );
    return null;
  }
  rescue() {
    const s = this.state;
    const recovery = ['rebuild', 'endless'].includes(s.challenge.campaign.phase);
    if (s.bailout || recovery && s.cash >= 0) return false;
    s.bailout = true;
    if (recovery) s.challenge.recovery.debt += 6000;
    s.bankruptDays = 0;
    this.pay(6000, 'Заём покровителя', 'story');
    s.heat = clamp(s.heat + 15);
    return true;
  }
}

export function parseSave(raw: string): GameState {
  if (raw.length > 8_000_000) throw new Error('Сохранение слишком большое');
  const s = JSON.parse(raw) as GameState;
  if (!s || ![1, 2].includes(s.version))
    throw new Error('Неподдерживаемая версия сохранения');
  const legacy = s.version === 1,
    profile = legacy ? 'legacy' : s.challenge?.world;
  if (!validWorld(profile))
    throw new Error('Неизвестная карта');
  const size = worldSize(profile);
  s.difficulty ??= 'standard';
  if (!isDifficulty(s.difficulty)) throw new Error('Неизвестная сложность');
  s.order ??= newOrder();
  const numeric = [
    'seed',
    'tick',
    'cash',
    'essence',
    'influence',
    'trust',
    'heat',
    'nextId',
    'revision',
    'staff',
    'ticket',
    'revenue',
    'operatingCosts',
    'totalVisitors',
    'totalServices',
    'mission',
    'operations',
    'lastOperationDay',
    'lastFestivalDay',
    'dayIncome',
    'dayCosts',
    'bankruptDays',
  ] as const;
  for (const n of numeric)
    if (!Number.isFinite(s[n]))
      throw new Error('Повреждены числовые данные');
  for (const b of ['started', 'open', 'ghost', 'bailout'] as const)
    if (typeof s[b] !== 'boolean') throw new Error('Повреждены настройки');
  for (const a of [
    'buildings',
    'guests',
    'ledger',
    'incidents',
    'vip',
    'messages',
    'history',
    'sectors',
  ] as const)
    if (!Array.isArray(s[a])) throw new Error('Повреждён список объектов');
  if (
    s.buildings.length > buildingLimit(profile) ||
    s.guests.length > 200 ||
    s.mission < 0 ||
    s.mission > (profile !== 'legacy' ? LAST_MISSION : 9) ||
    s.staff < 1 ||
    s.staff > (profile !== 'legacy' ? 80 : 20) ||
    s.tick < 0 ||
    s.essence < 0 ||
    s.sectors.some(
      (n) =>
        !(
          profile !== 'legacy' ? TERRITORIES.map((p) => p.id) : [1, 2, 3]
        ).includes(n),
    ) ||
    new Set(s.sectors).size !== s.sectors.length
  )
    throw new Error('Недопустимые значения');
  const ids = new Set<number>(),
    occupied = new Set<string>();
  const textOK = (v: unknown) => typeof v === 'string' && v.length <= 300;
  for (const b of s.buildings) {
    const inRoom=b?.layer==='underground' && s.challenge?.dungeon?.rooms?.some(r=>roomContains(r,b.x,b.z)&&roomContains(r,b.x+CATALOG[b.kind]?.size-1,b.z+CATALOG[b.kind]?.size-1));
    if (
      !b ||
      !Object.prototype.hasOwnProperty.call(CATALOG, b.kind) ||
      !['surface', 'underground'].includes(b.layer) ||
      !Number.isInteger(b.id) ||
      (b.purchaseCost !== undefined &&
        (!Number.isFinite(b.purchaseCost) ||
          b.purchaseCost < 0 ||
          b.purchaseCost > CATALOG[b.kind].cost)) ||
      ids.has(b.id) ||
      ![b.x, b.z, b.rotation, b.earned, b.served, b.price, b.level].every(
        Number.isFinite,
      ) ||
      !Number.isInteger(b.x) ||
      !Number.isInteger(b.z) ||
      (!inRoom && (isTileWorld(profile) ? Math.abs(b.x)>MAX_COORD || Math.abs(b.z)>MAX_COORD : b.x < 0 || b.z < 0 || b.x >= size || b.z >= size)) ||
      b.level < 1 ||
      b.level > 3 ||
      b.price < 0 ||
      b.price > 100 ||
      b.layer !== (CATALOG[b.kind].layer ?? 'surface')
    )
      throw new Error('Повреждена постройка');
    ids.add(b.id);
    for (let x = b.x; x < b.x + CATALOG[b.kind].size; x++)
      for (let z = b.z; z < b.z + CATALOG[b.kind].size; z++) {
        const k = b.layer + key(x, z);
        if ((!inRoom && !isTileWorld(profile) && (x >= size || z >= size)) || occupied.has(k))
          throw new Error('Постройки пересекаются');
        occupied.add(k);
      }
  }
  if (
    !s.buildings.some((b) => b.kind === 'house') ||
    !s.buildings.some((b) => b.kind === 'chapel')
  )
    throw new Error('Нет исходных зданий');
  for (const g of s.guests) {
    if (
      !g ||
      !textOK(g.name) ||
      g.age < 18 ||
      g.age > 120 ||
      ids.has(g.id) ||
      ![
        g.id,
        g.age,
        g.budget,
        g.x,
        g.z,
        g.hunger,
        g.fun,
        g.comfort,
        g.happiness,
        g.ageSeconds,
        g.timer,
        g.visits,
        g.color,
      ].every(Number.isFinite) ||
      ![
        'arriving',
        'walking',
        'queue',
        'service',
        'idle',
        'leaving',
      ].includes(g.status) ||
      (g.arrivalY !== undefined &&
        (!Number.isFinite(g.arrivalY) ||
          g.arrivalY < 0 ||
          g.arrivalY > 10)) ||
      (g.nightGuest!==undefined && typeof g.nightGuest!=='boolean') ||
      (g.queueSeconds!==undefined && (!Number.isFinite(g.queueSeconds)||g.queueSeconds<0||g.queueSeconds>3600)) ||
      (g.queueJoined!==undefined && (!Number.isSafeInteger(g.queueJoined)||g.queueJoined<0||g.queueJoined>s.tick)) ||
      !Array.isArray(g.route) ||
      g.route.length > (isTileWorld(profile)?6000:1500) ||
      g.route.some(
        (p) =>
          !Array.isArray(p) || p.length !== 2 || !p.every(Number.isFinite),
      ) ||
      (g.target !== null && !s.buildings.some((b) => b.id === g.target))
    )
      throw new Error('Повреждён посетитель');
    ids.add(g.id);
  }
  if (
    s.mini &&
    (!Array.isArray(s.mini.pattern) ||
      !Array.isArray(s.mini.symbols) ||
      s.mini.pattern.length !== 4 ||
      s.mini.symbols.length !== 4 ||
      ![...s.mini.pattern, ...s.mini.symbols].every(
        (n) => Number.isInteger(n) && n >= 0 && n <= 2,
      ) ||
      !['ceremony', 'portal', 'mirror'].includes(s.mini.mode) ||
      !Number.isFinite(s.mini.moves) ||
      !Number.isFinite(s.mini.instability))
  )
    throw new Error('Повреждена мини-игра');
  if(s.mini?.puzzle && (!validPuzzle(s.mini.puzzle)||s.mini.moves!==s.mini.puzzle.budget-s.mini.puzzle.used))throw new Error('Повреждён ритуальный пазл');
  for (const c of s.incidents)
    if (
      !c ||
      typeof c.title !== 'string' ||
      ![c.id, c.evidence, c.day].every(Number.isFinite)
    )
      throw new Error('Повреждено дело');
  for (const v of s.vip)
    if (
      !v ||
      !isVIPId(v.id) ||
      !['flying', 'invited', 'member', 'failed'].includes(v.status) ||
      !Number.isFinite(v.remaining)
    )
      throw new Error('Повреждён контракт');
  for (const l of s.ledger)
    if (
      !l ||
      !textOK(l.label) ||
      !Number.isFinite(l.amount) ||
      !Number.isFinite(l.time) ||
      !['income', 'operations', 'construction', 'story'].includes(
        l.category,
      )
    )
      throw new Error('Повреждён финансовый журнал');
  for (const m of s.messages)
    if (
      !m ||
      !textOK(m.text) ||
      !Number.isFinite(m.id) ||
      !['info', 'good', 'bad'].includes(m.kind)
    )
      throw new Error('Повреждено сообщение');
  for (const h of s.history)
    if (!h || ![h.day, h.income, h.cost].every(Number.isFinite))
      throw new Error('Повреждена история');
  if (
    s.nextId <= Math.max(0, ...ids) ||
    !Number.isSafeInteger(s.tick) ||
    s.trust < 0 ||
    s.trust > 100 ||
    s.heat < 0 ||
    s.heat > 100 ||
    s.influence < 0 ||
    s.influence > 100
  )
    throw new Error('Повреждено состояние острова');
  if (
    s.mini &&
    (!textOK(s.mini.targetName) ||
      s.mini.moves < 0 ||
      s.mini.moves > (s.mini.puzzle?.budget ?? (s.challenge?.campaign.phase === 'prologue' ? TRAINING_SETTINGS : DIFFICULTIES[s.difficulty]).moves) ||
      s.mini.instability < 0 ||
      s.mini.instability > 100 ||
      typeof s.mini.boosted !== 'boolean')
  )
    throw new Error('Повреждена программа');
  // Migrate the additive onboarding field without resetting old islands.
  s.tutorial ??= { briefed: s.started ? s.mission : -1, page: 0 };
  migrateDialogueCursor(s);
  if (
    !Number.isInteger(s.mission) ||
    !Number.isInteger(s.tutorial.briefed) ||
    !Number.isInteger(s.tutorial.page) ||
    s.tutorial.briefed < -1 ||
    s.tutorial.briefed > s.mission ||
    s.tutorial.page < 0 ||
    s.tutorial.page >= campaignBriefings(s).length
  )
    throw new Error('Повреждено обучение');
  if (
    s.guests.some(
      (g) => g.isDwarf !== undefined && typeof g.isDwarf !== 'boolean',
    )
  )
    throw new Error('Повреждён облик посетителя');
  s.transport ??= newTransport();
  const t = s.transport;
  if (
    !Array.isArray(t.boats) ||
    !Array.isArray(t.flights) ||
    t.boats.length > 8 ||
    t.flights.length > 2
  )
    throw new Error('Повреждён транспорт');
  for (const b of t.boats) {
    if (
      !b ||
      !Number.isSafeInteger(b.id) ||
      b.id < 1 ||
      b.id >= s.nextId ||
      ids.has(b.id) ||
      !s.buildings.some((p) => p.id === b.pierId && p.kind === 'pier') ||
      !Number.isFinite(b.elapsed) ||
      b.elapsed < 0 ||
      b.elapsed >= BOAT_DURATION ||
      !Number.isInteger(b.passengers) ||
      b.passengers < 1 ||
      b.passengers > 8 ||
      !Number.isInteger(b.unloaded) ||
      b.unloaded < 0 ||
      b.unloaded > b.passengers ||
      typeof b.cancelled !== 'boolean'
    )
      throw new Error('Повреждён рейс катера');
    ids.add(b.id);
  }
  for (const f of t.flights) {
    if (
      !f ||
      !Number.isSafeInteger(f.id) ||
      f.id < 1 ||
      f.id >= s.nextId ||
      ids.has(f.id) ||
      !s.buildings.some(
        (b) => b.id === f.airportId && b.kind === 'airport',
      ) ||
      !s.vip.some((v) => v.id === f.vipId) ||
      !Number.isFinite(f.elapsed) ||
      f.elapsed < 0 ||
      f.elapsed >= FLIGHT_DURATION ||
      typeof f.landed !== 'boolean' ||
      typeof f.diverted !== 'boolean'
    )
      throw new Error('Повреждён авиарейс');
    ids.add(f.id);
  }
  if (
    s.vip.some(
      (v) =>
        v.status === 'flying' &&
        !t.flights.some(
          (f) => f.vipId === v.id && !f.landed && !f.diverted,
        ),
    )
  )
    throw new Error('У приглашённого VIP отсутствует рейс');
  const order = s.order;
  if (
    !Array.isArray(order.followers) ||
    order.followers.length > 13500 ||
    ![0, 1].includes(order.freeStatues) ||
    typeof order.starterGranted !== 'boolean' ||
    (order.freeStatues > 0 && !order.starterGranted)
  )
    throw new Error('Повреждён орден');
  const counts = new Map<number, number>();
  for (const f of order.followers) {
    if (
      !f ||
      !Number.isSafeInteger(f.id) ||
      f.id <= 0 ||
      f.id >= s.nextId ||
      ids.has(f.id) ||
      !textOK(f.name) ||
      (f.appearance!==undefined && (!f.appearance || !Number.isInteger(f.appearance.color) || f.appearance.color<0 || f.appearance.color>100 || typeof f.appearance.isDwarf!=='boolean')) ||
      !Number.isSafeInteger(f.joinedDay) ||
      f.joinedDay < 1 ||
      !s.buildings.some((b) => b.id === f.statueId && b.kind === 'statue')
    )
      throw new Error('Повреждён последователь');
    ids.add(f.id);
    counts.set(f.statueId, (counts.get(f.statueId) ?? 0) + 1);
    if (counts.get(f.statueId)! > STATUE_CAPACITY)
      throw new Error('Статуя переполнена');
  }
  if (
    new Set(s.vip.map((v) => v.id)).size !== s.vip.length ||
    s.vip.some(
      (v) => v.orderName !== undefined && !validOrderName(v.orderName),
    )
  )
    throw new Error('Повреждено имя участника ордена');
  validateCommunity(s);
  for (const g of [...s.guests, ...s.order.followers])
    g.name = normalizeGuestName(g.name);
  if (s.mini?.targetId) {
    const target = s.guests.find((g) => g.id === s.mini!.targetId);
    if (target) s.mini.targetName = `${target.name}, ${target.age}`;
  }
  return migrateChallenge(s, legacy);
}
