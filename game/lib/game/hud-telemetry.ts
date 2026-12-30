import { L } from './campaign.ts';
import { DAY_TICKS } from './challenge-types.ts';
import { CATALOG, type BuildingKind } from './content.ts';
import {
  DISTRICTS,
  buildingDistrict,
  districtBonuses,
  districtLevel,
} from './districts.ts';
import { admissionValue, resortOffer } from './guest-experience.ts';
import { communitySummary } from './community.ts';
import { t } from './i18n.ts';
import { STATUE_CAPACITY, vipBonuses } from './order.ts';
import type { Simulation } from './simulation.ts';
import { BOAT_LANDING } from './transport.ts';

export interface TelemetryRow {
  id: string;
  label: string;
  amount: number;
  ratio: number; // 0..1 relative bar fill
  tone?: 'emerald' | 'crimson' | 'amber' | 'violet' | 'slate';
}

export interface BudgetBreakdown {
  cash: number;
  dayIncome: number;
  dayCosts: number;
  dailyNet: number;
  projectedUpkeepSurface: number;
  projectedUpkeepUnderground: number;
  projectedPayroll: number;
  projectedTotalBurn: number;
  incomeRows: TelemetryRow[];
  expenseRows: TelemetryRow[];
  capitalToday: number;
  sparkline: { day: number; net: number }[];
  hasTodayLedger: boolean;
}

const SERVICE_NAMES = new Set<string>(
  (['lemonade', 'cafe', 'gift', 'toilet', 'bungalow'] as BuildingKind[]).map(
    (k) => CATALOG[k].name,
  ),
);
const LEISURE_NAMES = new Set<string>(
  (
    [
      'ringToss',
      'miniGolf',
      'lookout',
      'carousel',
      'beach',
      'stage',
      'museum',
      'casino',
    ] as BuildingKind[]
  ).map((k) => CATALOG[k].name),
);
const MEGA_NAMES = new Set<string>(
  (['neverland', 'atlantis', 'eden'] as BuildingKind[]).map(
    (k) => CATALOG[k].name,
  ),
);

function normalizeRows(
  entries: { id: string; label: string; amount: number; tone?: TelemetryRow['tone'] }[],
): TelemetryRow[] {
  const nonZero = entries.filter((e) => Math.abs(e.amount) >= 0.5);
  const maxVal = Math.max(1, ...nonZero.map((e) => Math.abs(e.amount)));
  return nonZero
    .sort((a, b) => Math.abs(b.amount) - Math.abs(a.amount))
    .map((e) => ({
      ...e,
      amount: Math.round(e.amount),
      ratio: Math.max(0.08, Math.min(1, Math.abs(e.amount) / maxVal)),
    }));
}

/**
 * Pure read-only daily cashflow & category breakdown for Budget Hovercard and Economy Modal.
 */
export function budgetBreakdown(sim: Simulation): BudgetBreakdown {
  const s = sim.state;
  const currentDayIndex = Math.floor(s.tick / DAY_TICKS);
  const dayStartTick = currentDayIndex * DAY_TICKS;

  // Prefer today's ledger entries; if day just started and today has no entries yet, look at recent rolling 24h window.
  const todayEntries = s.ledger.filter((l) => l.time >= dayStartTick);
  const windowEntries =
    todayEntries.length > 0
      ? todayEntries
      : s.ledger.filter((l) => l.time >= Math.max(0, s.tick - DAY_TICKS));

  let incTickets = 0;
  let incService = 0;
  let incLeisure = 0;
  let incMega = 0;
  let incOther = 0;

  let expSupply = 0;
  let expPressOps = 0;
  let expUpkeepLedger = 0;
  let capitalToday = 0;

  for (const item of windowEntries) {
    if (item.amount > 0) {
      if (item.label === 'Входной билет') incTickets += item.amount;
      else if (SERVICE_NAMES.has(item.label)) incService += item.amount;
      else if (LEISURE_NAMES.has(item.label)) incLeisure += item.amount;
      else if (MEGA_NAMES.has(item.label)) incMega += item.amount;
      else incOther += item.amount;
    } else if (item.amount < 0) {
      const abs = -item.amount;
      if (item.category === 'construction') {
        capitalToday += abs;
      } else if (item.label.startsWith('Снабжение:')) {
        expSupply += abs;
      } else if (
        item.label.includes('Содержание') ||
        item.label.includes('зарплат')
      ) {
        expUpkeepLedger += abs;
      } else {
        expPressOps += abs;
      }
    }
  }

  // Exact projected daily burn from live buildings & staff
  const upkeepMult = sim.settings.upkeep;
  let projectedUpkeepSurface = 0;
  let projectedUpkeepUnderground = 0;
  for (const b of s.buildings) {
    const u = (CATALOG[b.kind]?.upkeep ?? 0) * upkeepMult;
    if (b.layer === 'underground') projectedUpkeepUnderground += u;
    else projectedUpkeepSurface += u;
  }
  const wageRate = sim.operational('staff') ? 30 : 40;
  const projectedPayroll = s.staff * wageRate * upkeepMult;
  const projectedTotalBurn =
    projectedUpkeepSurface + projectedUpkeepUnderground + projectedPayroll;

  const incomeRows = normalizeRows([
    { id: 'tickets', label: L('Входные билеты', 'Admission tickets'), amount: incTickets, tone: 'emerald' },
    { id: 'service', label: L('Кафе и сервис', 'Dining & services'), amount: incService, tone: 'emerald' },
    { id: 'leisure', label: L('Досуг и казино', 'Leisure & casino'), amount: incLeisure, tone: 'emerald' },
    { id: 'mega', label: L('Мегапроекты', 'Megaprojects'), amount: incMega, tone: 'emerald' },
    { id: 'other', label: L('VIP и события', 'VIP & events'), amount: incOther, tone: 'emerald' },
  ]);

  const expenseRows = normalizeRows([
    {
      id: 'upkeep-surface',
      label: L('Содержание курорта', 'Resort upkeep'),
      amount: -(projectedUpkeepSurface + expSupply),
      tone: 'crimson',
    },
    {
      id: 'payroll',
      label: L(`Штат (${s.staff} × $${wageRate})`, `Staff (${s.staff} × $${wageRate})`),
      amount: -projectedPayroll,
      tone: 'crimson',
    },
    {
      id: 'upkeep-under',
      label: L('Подземелье и орден', 'Underground & order'),
      amount: -projectedUpkeepUnderground,
      tone: 'violet',
    },
    {
      id: 'ops',
      label: L('Пресса и операции', 'Press & operations'),
      amount: -expPressOps,
      tone: 'amber',
    },
  ]);

  // If midnight upkeep hasn't hit yet today, dayCosts might be 0; keep headline honest with s.dayIncome - s.dayCosts fallback
  const lastDay = s.history[s.history.length - 1];
  const dayIncome = s.dayIncome > 0 ? s.dayIncome : lastDay?.income ?? 0;
  const dayCosts =
    s.dayCosts > 0
      ? s.dayCosts
      : expUpkeepLedger > 0
        ? expUpkeepLedger + expSupply + expPressOps
        : lastDay?.cost ?? Math.round(projectedTotalBurn);
  const dailyNet =
    s.dayIncome - s.dayCosts !== 0
      ? s.dayIncome - s.dayCosts
      : lastDay
        ? lastDay.income - lastDay.cost
        : -Math.round(projectedTotalBurn);

  const hist = s.history.slice(-6).map((h) => ({
    day: h.day,
    net: Math.round(h.income - h.cost),
  }));
  const sparkline = [
    ...hist,
    { day: sim.day, net: Math.round(dailyNet) },
  ];

  return {
    cash: s.cash,
    dayIncome: Math.round(dayIncome),
    dayCosts: Math.round(dayCosts),
    dailyNet: Math.round(dailyNet),
    projectedUpkeepSurface: Math.round(projectedUpkeepSurface),
    projectedUpkeepUnderground: Math.round(projectedUpkeepUnderground),
    projectedPayroll: Math.round(projectedPayroll),
    projectedTotalBurn: Math.round(projectedTotalBurn),
    incomeRows,
    expenseRows,
    capitalToday: Math.round(capitalToday),
    sparkline,
    hasTodayLedger: todayEntries.length > 0,
  };
}

export interface GuestsBreakdown {
  count: number;
  cap: number;
  happiness: number;
  hunger: number; // 0..100 (higher = better satiated)
  fun: number;
  comfort: number;
  queued: number;
  longestQueueSec: number;
  variety: number;
  fairTicket: number;
  demandMult: number;
  boatEtaSec: number | null;
  vipMembers: number;
}

export function guestsBreakdown(
  sim: Simulation,
  averageHappiness: number,
): GuestsBreakdown {
  const s = sim.state;
  const n = s.guests.length;
  let sumHunger = 0;
  let sumFun = 0;
  let sumComfort = 0;
  let queued = 0;
  let longestQueueSec = 0;
  for (const g of s.guests) {
    sumHunger += g.hunger;
    sumFun += g.fun;
    sumComfort += g.comfort;
    if (g.status === 'queue') {
      queued++;
      if ((g.queueSeconds ?? 0) > longestQueueSec) {
        longestQueueSec = g.queueSeconds ?? 0;
      }
    }
  }
  const offer = resortOffer(sim);
  const incomingBoat = s.transport.boats.find(
    (b) => !b.cancelled && b.elapsed < BOAT_LANDING,
  );
  return {
    count: n,
    cap: 200,
    happiness: Math.round(averageHappiness),
    hunger: n > 0 ? Math.round(sumHunger / n) : 80,
    fun: n > 0 ? Math.round(sumFun / n) : 80,
    comfort: n > 0 ? Math.round(sumComfort / n) : 80,
    queued,
    longestQueueSec: Math.round(longestQueueSec),
    variety: offer.variety,
    fairTicket: offer.fairTicket,
    demandMult: admissionValue(sim),
    boatEtaSec: incomingBoat ? Math.ceil(BOAT_LANDING - incomingBoat.elapsed) : null,
    vipMembers: s.vip.filter((v) => v.status === 'member' || v.status === 'invited').length,
  };
}

export interface AdrenochromeBreakdown {
  stock: number;
  nightlyTotal: number;
  statues: {
    id: number;
    godLabel: string;
    followers: number;
    cap: number;
    yieldNight: number;
    active: boolean;
  }[];
  followersTotal: number;
  worshipping: number;
  resting: number;
  tired: number;
  loyalty: number;
}

export function adrenochromeBreakdown(sim: Simulation): AdrenochromeBreakdown {
  const s = sim.state;
  const godLabels: Record<string, string> = {
    cthulhu: L('Ктулху', 'Cthulhu'),
    moloch: L('Молох', 'Moloch'),
    dagon: L('Дагон', 'Dagon'),
  };
  const statues = s.buildings
    .filter((b) => b.kind === 'statue')
    .map((b) => {
      const det = sim.statueYieldDetails(b.id);
      return {
        id: b.id,
        godLabel: godLabels[b.god ?? 'cthulhu'] ?? L('Статуя', 'Statue'),
        followers: sim.statueFollowers(b.id).length,
        cap: STATUE_CAPACITY,
        yieldNight: det.total,
        active: det.active,
      };
    });
  const followers = s.order.followers;
  const worshipping = followers.filter((f) => !f.life || f.life.role === 'worship').length;
  const resting = followers.filter((f) => f.life?.activity === 'resting').length;
  const tired = followers.filter((f) => (f.life?.fatigue ?? 0) >= 70).length;
  return {
    stock: s.essence,
    nightlyTotal: Math.round(statues.reduce((a, b) => a + b.yieldNight, 0) * 10) / 10,
    statues,
    followersTotal: followers.length,
    worshipping,
    resting,
    tired,
    loyalty: Math.round(communitySummary(sim).loyalty),
  };
}

export interface RiskTrustBreakdown {
  heat: number;
  trust: number;
  activeInvestigations: number;
  warningInvestigations: number;
  openIncidents: number;
  ownedOutlets: number;
  hasPressCenter: boolean;
  taxDebt: number;
  vipHeatReductionPct: number;
}

export function riskTrustBreakdown(sim: Simulation): RiskTrustBreakdown {
  const s = sim.state;
  const inv = s.challenge.investigations;
  const activeInvestigations = inv.filter((i) => ['research', 'warning'].includes(i.stage)).length;
  const warningInvestigations = inv.filter((i) => i.stage === 'warning').length;
  const vb = vipBonuses(s.vip);
  return {
    heat: Math.round(s.heat),
    trust: Math.round(s.trust),
    activeInvestigations,
    warningInvestigations,
    openIncidents: s.incidents.length,
    ownedOutlets: s.challenge.publishers.filter((p) => p.owned && p.funded).length,
    hasPressCenter: sim.operational('pressCenter'),
    taxDebt: Math.round(s.challenge.taxDebt ?? 0),
    vipHeatReductionPct: Math.round(Math.max(0, (1 - vb.heatGainMult) * 100)),
  };
}

export interface PowerStaffBreakdown {
  powerUsed: number;
  powerCap: number;
  powerPct: number;
  generators: number;
  powerGroups: { label: string; used: number }[];
  staffTotal: number;
  staffNeeded: number;
  staffMax: number;
  wagePerStaff: number;
  dailyPayroll: number;
  hasStaffHouse: boolean;
}

export function powerStaffBreakdown(sim: Simulation): PowerStaffBreakdown {
  const s = sim.state;
  const pw = sim.power();
  let leisurePw = 0;
  let servicePw = 0;
  let megaPw = 0;
  let generators = 0;
  let staffNeeded = 0;

  for (const b of s.buildings) {
    const def = CATALOG[b.kind];
    if (b.kind === 'generator') generators++;
    if (def.need) staffNeeded++;
    const p = def.power ?? 0;
    if (p > 0) {
      if (def.category === 'megaprojects') megaPw += p;
      else if (def.category === 'leisure') leisurePw += p;
      else servicePw += p;
    }
  }
  const hasStaffHouse = sim.operational('staff');
  const wagePerStaff = hasStaffHouse ? 30 : 40;
  const powerGroups = [
    { label: L('Досуг и казино', 'Leisure & casino'), used: leisurePw },
    { label: L('Инфраструктура и сервис', 'Services & defense'), used: servicePw },
    { label: L('Мегапроекты', 'Megaprojects'), used: megaPw },
  ].filter((g) => g.used > 0);

  return {
    powerUsed: pw.used,
    powerCap: pw.capacity,
    powerPct: pw.capacity > 0 ? Math.min(100, Math.round((pw.used / pw.capacity) * 100)) : 100,
    generators,
    powerGroups,
    staffTotal: s.staff,
    staffNeeded,
    staffMax: sim.worldProfile === 'legacy' ? 20 : 80,
    wagePerStaff,
    dailyPayroll: Math.round(s.staff * wagePerStaff * sim.settings.upkeep),
    hasStaffHouse,
  };
}

export interface BuildingBlueprint {
  id: BuildingKind;
  title: string;
  description: string;
  sectorCode: string;
  sectorName: string;
  sectorLevel: number;
  sectorBonusNote: string;
  size: number;
  layer: 'surface' | 'underground';
  cost: number;
  essenceCost: number;
  canAffordCash: boolean;
  canAffordEssence: boolean;
  upkeep: number;
  power: number;
  capacity: number | null;
  price: number | null;
  needLabel: string | null;
}

export function buildingBlueprint(
  sim: Simulation,
  kind: BuildingKind,
  god?: 'cthulhu' | 'moloch' | 'dagon',
): BuildingBlueprint {
  const s = sim.state;
  const def = CATALOG[kind];
  const distId = buildingDistrict(kind);
  const dist = DISTRICTS[distId];
  const lv = districtLevel(s, distId);
  const db = districtBonuses(s);
  const cost = sim.buildCost(kind);
  const essenceCost = def.essenceCost ?? 0;

  let sectorBonusNote = '';
  if (distId === 'commerce' && lv > 1) {
    sectorBonusNote = L(`Бонус сектора I: +${Math.round((db.commerceRevenueMult - 1) * 100)}% выручки`, `Sector I bonus: +${Math.round((db.commerceRevenueMult - 1) * 100)}% revenue`);
  } else if (distId === 'wonder' && lv > 1) {
    sectorBonusNote = L(`Бонус сектора III: +${Math.round((db.wonderHappinessMult - 1) * 100)}% впечатлений`, `Sector III bonus: +${Math.round((db.wonderHappinessMult - 1) * 100)}% enjoyment`);
  } else if (distId === 'bastion' && lv > 1) {
    sectorBonusNote = L(`Бонус сектора IV: +${Math.round((db.bastionPowerMult - 1) * 100)}% мощности сети`, `Sector IV bonus: +${Math.round((db.bastionPowerMult - 1) * 100)}% grid power`);
  } else if (distId === 'sanctum' && lv > 1) {
    sectorBonusNote = L(`Бонус сектора V: +${Math.round((db.sanctumEssenceMult - 1) * 100)}% адренохрома`, `Sector V bonus: +${Math.round((db.sanctumEssenceMult - 1) * 100)}% adrenochrome`);
  } else if (distId === 'prestige' && lv > 1) {
    sectorBonusNote = L(`Бонус сектора II: +${db.prestigeFlat} престижа`, `Sector II bonus: +${db.prestigeFlat} prestige`);
  } else {
    sectorBonusNote = L(`Сектор ${dist.code} · Ур. ${lv}`, `Sector ${dist.code} · Lv. ${lv}`);
  }

  const title = god
    ? L(
        { cthulhu: 'Статуя Ктулху', moloch: 'Статуя Молоха', dagon: 'Статуя Дагона' }[god],
        { cthulhu: 'Statue of Cthulhu', moloch: 'Statue of Moloch', dagon: 'Statue of Dagon' }[god],
      )
    : t(def.name);

  const needLabel = def.need
    ? {
        hunger: L('Питание', 'Dining'),
        fun: L('Досуг', 'Fun'),
        comfort: L('Комфорт', 'Comfort'),
      }[def.need]
    : null;

  return {
    id: kind,
    title,
    description: t(def.description),
    sectorCode: dist.code,
    sectorName: L(dist.name.ru, dist.name.en),
    sectorLevel: lv,
    sectorBonusNote,
    size: def.size,
    layer: def.layer ?? 'surface',
    cost,
    essenceCost,
    canAffordCash: s.cash >= cost,
    canAffordEssence: s.essence >= essenceCost,
    upkeep: Math.round(def.upkeep * sim.settings.upkeep),
    power: def.power ?? 0,
    capacity: def.capacity ?? null,
    price: def.price ?? null,
    needLabel,
  };
}
