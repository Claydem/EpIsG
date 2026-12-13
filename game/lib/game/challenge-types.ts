import type { WorldProfile } from './world.ts';
export const DAY_TICKS = 3000;
export interface Copy {
  ru: string;
  en: string;
}
export const copy = (ru: string, en: string): Copy => ({ ru, en });
export type UpgradeBranch = 'capacity' | 'quality' | 'resilience';
export type DistrictId = 'commerce' | 'prestige' | 'wonder' | 'bastion' | 'sanctum';
export interface UpgradeRoll {
  branch: UpgradeBranch;
  gain: number;
  level: number;
}
export interface GuestExperience {
  boredom: number;
  highBoredom: number;
  waitSeconds: number;
  happinessSum: number;
  samples: number;
  plannedStay: number;
  activities: Record<string, number>;
  reviewed: boolean;
  departureReason: string;
  profileId: number;
  visitNumber: number;
  spent: number;
  evacuated: boolean;
}
export interface GuestProfile {
  id: number;
  name: string;
  age: number;
  color: number;
  isDwarf: boolean;
  visits: number;
  loyalty: number;
  lastDay: number;
}
export interface ReturnBooking {
  id: number;
  profileId: number;
  day: number;
  expires: number;
  friends: number;
  reservedBoat: number | null;
}
export interface GuestReview {
  id: number;
  profileId: number;
  name: string;
  score: number;
  day: number;
  reason: string;
}
export type Topic = 'missing' | 'tax' | 'service' | 'damage' | 'deal';
export interface Investigation {
  id: number;
  reporter: number;
  publisher: number;
  topic: Topic;
  progress: number;
  started: number;
  deadline: number;
  stage: 'research' | 'warning' | 'published' | 'closed';
  bribeTried: boolean;
  bribeRoll: number;
  bribePrice: number;
  briefed: boolean;
  usedPacts: string[];
  closedUntil: number;
  inspectionDue: number | null;
  finePaid: boolean;
}
export interface Publisher {
  id: number;
  owned: boolean;
  funded: boolean;
  paidDay: number;
  campaigns: number;
}
export interface Pact {
  id: number;
  kind: string;
  target: number | null;
  until: number;
  strength: number;
}
export interface NewsArticle {
  id: number;
  day: number;
  source: number;
  reporter: number | null;
  topic: string;
  headline: Copy;
  body: Copy;
  plate: number;
  visibility: 'public' | 'order';
}
export interface DailySource {
  key: string;
  label: string;
  income: number;
  cost: number;
  served: number;
}
export interface DailyReport {
  nightClosed?: boolean;
  day: number;
  phase: string;
  income: number;
  cost: number;
  construction: number;
  funding: number;
  cash: number;
  trust: number;
  trustChange: number;
  visitors: number;
  departures: number;
  averageReview: number;
  recommendation: number;
  sources: DailySource[];
  contributors: { name: string; amount: number }[];
  articles: number[];
  secret: {
    start: number;
    end: number;
    earned: number;
    spent: number;
    followers: number;
    capacity: number;
    vipNames: string[];
    sources: { label: string; amount: number }[];
  };
}
export interface DailyAccumulator {
  day: number;
  trustStart: number;
  essenceStart: number;
  visitors: number;
  departures: number;
  reviewSum: number;
  sources: DailySource[];
  contributors: { name: string; amount: number }[];
  construction: number;
  funding: number;
  secretSources: { label: string; amount: number }[];
}
export interface WeatherEvent {
  id: number;
  kind: 'storm' | 'flood' | 'heat';
  severity: number;
  forecast: number;
  start: number;
  peak: number;
  end: number;
  applied: boolean;
  stage: 'forecast' | 'active' | 'recovery';
  tutorial: boolean;
}
export interface ChallengeState {
  reportClock?: 'evening';
  clockVersion?: 2;
  recovery: { debt: number; initialDebt: number; paid: number; interest: number; stigma: number; graceUntilDay: number };
  districtLevels?: Record<DistrictId, number>;
  world: WorldProfile;
  dungeon: import('./expansion.ts').DungeonState;
  campaign: {
    ghostComment?: Copy;
    commentDay?: number;
    commentSequence?: number;
    commentsMuted?: boolean;
    phase: 'legacy' | 'prologue' | 'rebuild' | 'endless';
    startDay: number;
    stableDays: number;
    districts: number[];
    project?: import('./district-projects.ts').DistrictProject;
    autoExpansion?: boolean;
    pactTried: boolean;
    reportRead: boolean;
    reviewSeen: boolean;
    stormHandled: boolean;
    upgradeDone: boolean;
    peakArchiveId: string | null;
    crashDone: boolean;
    formerVIPNames: Record<string, string>;
    nightPracticePages?: 0 | 1 | 2;
    trainingGrant?: number;
  };
  profiles: GuestProfile[];
  bookings: ReturnBooking[];
  reviews: GuestReview[];
  recommendation: number;
  investigations: Investigation[];
  publishers: Publisher[];
  articles: NewsArticle[];
  reports: DailyReport[];
  daily: DailyAccumulator;
  weather: WeatherEvent | null;
  flooded: { x: number; z: number; depth: number }[];
  floodRevision: number;
  nextWeather: number;
  nextInvestigation: number;
  lastPublication: number;
  taxDebt: number;
  taxDue: number;
  taxAutoPay: boolean;
  pacts: Pact[];
  godCooldowns: Record<string, number>;
  lastReadDay: number;
  secretRead: boolean;
  autoBriefingBudget: number;
  evacuating: boolean;
  nextProfileId: number;
}
export const newDaily = (
  day: number,
  trust: number,
  essence: number,
): DailyAccumulator => ({
  day,
  trustStart: trust,
  essenceStart: essence,
  visitors: 0,
  departures: 0,
  reviewSum: 0,
  sources: [],
  contributors: [],
  construction: 0,
  funding: 0,
  secretSources: [],
});
export function newChallenge(
  trust: number,
  essence: number,
  tick = 0,
  profile: WorldProfile = 'legacy',
): ChallengeState {
  const day = Math.floor(tick / DAY_TICKS) + 1;
  return {
    clockVersion: 2,
    reportClock: 'evening',
    recovery: { debt: 0, initialDebt: 0, paid: 0, interest: 0, stigma: 0, graceUntilDay: 0 },
    districtLevels: { commerce: 1, prestige: 1, wonder: 1, bastion: 1, sanctum: 1 },
    world: profile,
    dungeon: { rooms: [], active: 0 },
    campaign: {
      phase: profile === 'legacy' ? 'legacy' : 'prologue',
      startDay: day,
      stableDays: 0,
      districts: [],
      pactTried: false,
      reportRead: false,
      reviewSeen: false,
      stormHandled: false,
      upgradeDone: false,
      peakArchiveId: null,
      crashDone: false,
      formerVIPNames: {},
    },
    profiles: [],
    bookings: [],
    reviews: [],
    recommendation: 65,
    investigations: [],
    publishers: [0, 1, 2].map((id) => ({
      id,
      owned: false,
      funded: false,
      paidDay: 0,
      campaigns: 0,
    })),
    articles: [],
    reports: [],
    daily: newDaily(day, trust, essence),
    weather: null,
    flooded: [],
    floodRevision: -1,
    nextWeather: tick + DAY_TICKS * 4,
    nextInvestigation: tick + DAY_TICKS * 2,
    lastPublication: -DAY_TICKS,
    taxDebt: 0,
    taxDue: day + 2,
    taxAutoPay: true,
    pacts: [],
    godCooldowns: {},
    lastReadDay: 0,
    secretRead: false,
    autoBriefingBudget: 0,
    evacuating: false,
    nextProfileId: 1,
  };
}
