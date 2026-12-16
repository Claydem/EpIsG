import { startDistrict } from './district-projects.ts';
import { newCommunity } from './order.ts';
import {
  createState,
  type GameState,
  type Simulation,
} from './simulation.ts';
import { BRIEFINGS, type DialoguePage } from './progression.ts';
import { CATALOG, type BuildingKind, type Building } from './content.ts';
import { newChallenge, DAY_TICKS } from './challenge-types.ts';
import { DIFFICULTIES, TRAINING_SETTINGS, type Difficulty } from './difficulty.ts';
import { EXPOSE } from './collapse-story.ts';
import { campaignDialogue } from './campaign-dialogue.ts';
import { getLanguage } from './i18n.ts';
import { essenceChange } from './media.ts';
import { forecastWeather } from './disasters.ts';
import { openInvestigation } from './investigations.ts';
import { TERRITORIES, START_PARCEL, isReclaimed, isTileWorld, freshWorld, expansionUnits, baseWorld, originalWorld } from './world.ts';
import { reclaimDistrict } from './expansion.ts';
import { DISTRICT_IDS, districtLevel } from './districts.ts';

export const L = (ru: string, en: string) =>
  getLanguage() === 'en' ? en : ru;
export const isCampaign = (s: GameState) =>
  !!s.challenge && s.challenge.campaign.phase !== 'legacy';
export const LAST_MISSION = 14;
export function createCampaignState(
  difficulty: Difficulty = 'standard',
): GameState {
  const s = createState(difficulty);
  s.cash = TRAINING_SETTINGS.cash;
  s.trust = TRAINING_SETTINGS.trust;
  s.challenge = newChallenge(s.trust, 0, 0, freshWorld());
  s.challenge.campaign.trainingGrant = TRAINING_SETTINGS.cash;
  s.buildings = [];
  s.nextId = 1;
  const add = (kind: BuildingKind, x: number, z: number) =>
    s.buildings.push({
      id: s.nextId++,
      kind,
      x,
      z,
      rotation: 0,
      layer: 'surface',
      earned: 0,
      served: 0,
      price: CATALOG[kind].price ?? 0,
      level: 1,
      damage: 0,
      upgrades: [],
    });
  add('house', 30, 27);
  add('chapel', 25, 28);
  return s;
}
/** Upgrade the obsolete tutorial on explicit Continue/Load, retaining the player's island. */
export function prepareCampaignResume(s: GameState): GameState {
  const c=s.challenge.campaign;
  if(c.phase==='legacy' && !s.ghost && s.mission<=6) {
    s.cash+=TRAINING_SETTINGS.cash-DIFFICULTIES[s.difficulty].cash;
    c.phase='prologue'; c.trainingGrant=TRAINING_SETTINGS.cash;
    s.challenge.world={kind:'tiles',base:baseWorld(s.challenge.world),cells:[]};
    s.tutorial={briefed:s.mission-1,page:0};
    s.messages.unshift({id:s.nextId++,text:L('Фонд довёл начальный взнос до $1 000 000. Остров и выполненные работы сохранены.','The foundation increased its initial investment to $1,000,000. Your island and completed work are preserved.'),kind:'good'});
  } else if(c.phase==='prologue' && c.trainingGrant===undefined) {
    if(s.mission<=2 && s.cash<100000) s.cash+=TRAINING_SETTINGS.cash-DIFFICULTIES[s.difficulty].cash;
    c.trainingGrant=TRAINING_SETTINGS.cash;
  }
  if(s.ghost && c.phase!=='legacy' && s.mission>=11 && s.mission<14 && s.tutorial.briefed>=11){s.mission=14;s.tutorial={briefed:14,page:0};c.phase='endless';}
  return s;
}
const chapter = (
  title: string,
  enTitle: string,
  goal: string,
  enGoal: string,
  reward = 0,
  tool: BuildingKind | null = null,
) => ({
  title: L(title, enTitle),
  goal: L(goal, enGoal),
  quote: L(goal, enGoal),
  reward,
  tool,
});
export function campaignMissions() {
  return [
    chapter(
      'Первый причал',
      'The first pier',
      'Постройте работающий причал. Парк принимает гостей автоматически с 08:00 до 20:00.',
      'Build an operating pier. The park automatically admits guests from 08:00 to 20:00.',
      1200,
      'pier',
    ),
    chapter(
      'Первый квартал',
      'The first district',
      'Подключите кафе и туалеты.',
      'Connect a café and toilets.',
      1800,
      'cafe',
    ),
    chapter(
      'Повод задержаться',
      'A reason to stay',
      'Подключите карусель и энергостанцию.',
      'Connect a carousel and a power station.',
      2500,
      'carousel',
    ),
    chapter(
      'Редакция управляющего',
      'The manager’s newsroom',
      'Прочитайте выпуск Island Daily и получите первый отзыв.',
      'Read an Island Daily issue and receive the first guest review.',
      4000,
    ),
    chapter(
      'Закрытая программа',
      'The private programme',
      'Успешно проведите церемонию.',
      'Complete a successful ceremony.',
      4000,
    ),
    chapter(
      'Подземный совет',
      'The underground council',
      'Постройте зал и установите статую. Осмотрите портал и зеркальный лабиринт.',
      'Build a hall and place a statue. Inspect the portal and the mirror maze.',
      6000,
      'entrance',
    ),
    chapter(
      'Инвестиции и союзники',
      'Investment and allies',
      'Улучшите здание за адренохром, повысьте один район до 2-го уровня и примите одного VIP в орден.',
      'Upgrade a building with adrenochrome, raise one district to level 2 and welcome one VIP into the Order.',
      12000,
      'airport',
    ),
    chapter(
      'Предупреждён — вооружён',
      'Weather the warning',
      'Постройте метеостанцию, дамбу и насос. Переждите учебный шторм.',
      'Build a weather station, a seawall and a pump. Weather the training storm.',
      12000,
      'weatherStation',
    ),
    chapter(
      'Вопросы из редакции',
      'Questions from the newsroom',
      'Прочитайте способы ответа прессе и испытайте одну просьбу к богам.',
      'Read about press countermeasures and try one petition to the gods.',
      20000,
      'statue',
    ),
    chapter(
      'Остров на вершине',
      'The island at its peak',
      'Намойте 192 клетки, запустите 30 объектов, два VIP, зал, библиотеку и три статуи. Стройте сами или закажите три проекта районов.',
      'Reclaim 192 cells; operate 30 facilities, two VIPs, a hall, a library and three statues. Build yourself or commission three district projects.',
      0,
    ),
    chapter(
      'Последнее письмо',
      'The last letter',
      'Сохраните вершину империи и примите остров после краха.',
      'Archive the empire at its peak and take over after the collapse.',
    ),
    chapter(
      'После заголовков',
      'After the headlines',
      'Откройте причал и кафе. Примите первых гостей — затем накопите на дальнейшее развитие.',
      'Open a pier and café. Welcome your first guests, then save for further development.',
      900,
      'pier',
    ),
    chapter(
      'Устойчивая работа',
      'A resilient operation',
      'Добейтесь трёх прибыльных дней подряд, работающего насоса и пресс-центра.',
      'Achieve three profitable days in a row with a working pump and press centre.',
      6000,
      'pressCenter',
    ),
    chapter(
      'Возвращение репутации',
      'Reputation restored',
      'Достигните доверия 80, пяти прибыльных дней подряд, восьми участков и двух VIP в ордене. Погасите долг и снимите клеймо прошлого.',
      'Reach reputation 80, five profitable days in a row, eight parcels and two VIP Order members. Repay the debt and remove the legacy stigma.',
      10000,
    ),
    chapter(
      'Новая империя',
      'A new empire',
      'Все системы открыты. Развивайте остров дальше.',
      'All systems are unlocked. Continue developing the island.',
    ),
  ];
}
export function campaignBriefings(s: GameState): DialoguePage[] {
  return isCampaign(s) ? campaignDialogue(s) : BRIEFINGS[s.mission];
}
export function nextNightPractice(sim: Simulation): 'portal' | 'mirror' | null {
  const s = sim.state, campaign = s.challenge.campaign;
  if (s.mission !== 5 || campaign.phase !== 'prologue' || s.tutorial.briefed < 5 ||
      campaign.nightPracticePages === 2 || !sim.operational('hall') || !sim.operational('statue')) return null;
  return campaign.nightPracticePages === 1 ? 'mirror' : 'portal';
}

export function readNightPractice(sim: Simulation, mode: 'portal' | 'mirror') {
  if (nextNightPractice(sim) !== mode) return false;
  sim.state.challenge.campaign.nightPracticePages = mode === 'portal' ? 1 : 2;
  return true;
}

export function campaignObjectives(sim: Simulation) {
  const s = sim.state, c = s.challenge.campaign;
  if(s.ghost)return [];
  const ok = (k: BuildingKind) => sim.operational(k);
  const row = (id: string, ru: string, en: string, done: boolean) => ({ id, label: L(ru,en), done });
  const facility = (kind: BuildingKind, ru: string, en: string) => row(kind,ru,en,ok(kind));
  const vip = s.vip.filter(v=>v.status==='member').length;
  switch (s.mission) {
    case 0: return [facility('pier','Причал работает','Pier operating')];
    case 1: return [facility('cafe','Кафе работает','Café operating'),facility('toilet','Туалеты подключены','Toilets connected')];
    case 2: return [facility('generator','Энергостанция работает','Power station operating'),facility('carousel','Карусель работает','Carousel operating')];
    case 3: return [row('paper','Выпуск Island Daily прочитан','Island Daily issue read',c.reportRead),row('review','Получен первый отзыв','First review received',s.challenge.reviews.length>0)];
    case 4: return [row('rite','Церемония завершена успешно','Ceremony completed successfully',s.operations>0)];
    case 5: return [
      row('entrance','Укрытый вход построен','Hidden entrance built',ok('entrance') || ok('sealedEntrance')),
      facility('hall','Зал работает','Hall operating'),
      facility('statue','Статуя действует','Statue operating'),
      row('portal','Осмотреть теневой портал','Inspect the shadow portal',(c.nightPracticePages ?? 0) >= 1),
      row('mirror','Осмотреть зеркальный лабиринт','Inspect the mirror maze',c.nightPracticePages === 2),
    ];
    case 6: return [
      row('upgrade','Здание улучшено','Building upgraded',c.upgradeDone),
      row('district','Район повышен до ур. 2','District raised to level 2',DISTRICT_IDS.some(id=>districtLevel(s,id)>=2)),
      row('vip','Первый VIP вступил в орден','First VIP joined the Order',vip>=1),
    ];
    case 7: return [facility('weatherStation','Метеостанция работает','Weather station operating'),facility('seawall','Дамба построена','Seawall built'),facility('pump','Насос работает','Pump operating'),row('storm','Шторм позади','Storm weathered',c.stormHandled)];
    case 8: return [row('pact','Одна просьба к богам исполнена','One petition fulfilled',c.pactTried)];
    case 9: return [
      row('land',`Намыта суша: ${Math.min(192,s.sectors.length*16+(isTileWorld(sim.worldProfile)?sim.worldProfile.cells.length:0))}/192 клеток`,`Reclaimed land: ${Math.min(192,s.sectors.length*16+(isTileWorld(sim.worldProfile)?sim.worldProfile.cells.length:0))}/192 cells`,expansionUnits(sim.worldProfile,s.sectors)>=12),
      row('facilities','Работают 30 объектов','30 facilities operating',s.buildings.filter(b=>!['path','corridor','house','chapel'].includes(b.kind)&&sim.status(b)==='Работает').length>=30),
      row('vip','Два VIP в ордене','Two VIP Order members',vip>=2),
      facility('hall','Зал работает','Hall operating'),facility('library','Библиотека работает','Library operating'),
      row('statues','Три статуи действуют','Three statues operating',s.buildings.filter(b=>b.kind==='statue'&&sim.status(b)==='Работает').length>=3),
      ...(c.project || c.autoExpansion!==false ? [row('contractors','Работы подрядчиков завершены','Contractor work completed',!c.project&&c.districts.length===3)] : [])];
    case 10: return [row('archive','Остров готов к передаче','Island ready for transfer',true)];
    case 11: return [facility('pier','Причал работает','Pier operating'),facility('cafe','Кафе работает','Café operating'),row('guests','Приняты первые три гостя','First three guests welcomed',s.totalVisitors>=3)];
    case 12: return [row('profit','Три прибыльных дня подряд','Three profitable days in a row',c.stableDays>=3),facility('pump','Насос работает','Pump operating'),facility('pressCenter','Пресс-центр работает','Press centre operating')];
    case 13: return [row('trust','Доверие не ниже 80','Reputation at least 80',s.trust>=80),row('profit','Пять прибыльных дней подряд','Five profitable days in a row',c.stableDays>=5),row('land','Намыто 128 клеток','128 cells reclaimed',expansionUnits(sim.worldProfile,s.sectors)>=8),row('vip','Два VIP в ордене','Two VIP Order members',vip>=2),row('debt','Унаследованный долг погашен','Inherited debt repaid',s.challenge.recovery.debt===0),row('stigma','Клеймо прошлого снято','Legacy stigma removed',s.challenge.recovery.stigma===0)];
    default: return [];
  }
}
export function campaignDone(sim: Simulation) {
  const c=sim.state.challenge.campaign;
  if(sim.state.ghost)return false;
  if(sim.state.mission===9 && c.phase==='prologue')return c.districts.length===3&&!c.project;
  if(c.project || sim.state.mission===9 && c.phase==='prologue' && c.autoExpansion!==false && c.districts.length<3)return false;
  const objectives = campaignObjectives(sim);
  return objectives.length > 0 && objectives.every(o=>o.done);
}
export function claimCampaign(sim: Simulation) {
  const s = sim.state;
  if (!sim.missionDone() || s.mission === 10 || s.mission >= LAST_MISSION)
    return false;
  const m = campaignMissions()[s.mission];
  if (m.reward) sim.pay(m.reward, 'Награда за задание', 'story');
  s.mission++;
  s.tutorial.page = 0;
  if (s.mission === 5) s.lastOperationDay = 0;
  if (s.mission === 6) essenceChange(sim, 90, 'Ресурс фонда на улучшение');
  if (s.mission === 8) {
    essenceChange(sim, 100, 'Ресурс фонда на просьбу');
    openInvestigation(sim, true);
  }
  if (s.mission === 9) essenceChange(sim, 600, 'Ресурс фонда на мегапроекты');
  if (s.mission === LAST_MISSION) s.challenge.campaign.phase = 'endless';
  return true;
}
export function trainingForecast(sim: Simulation) {
  const s = sim.state;
  if (
    s.mission !== 7 ||
    s.challenge.campaign.phase !== 'prologue' ||
    s.challenge.weather ||
    s.challenge.campaign.stormHandled
  )
    return false;
  return forecastWeather(sim, 'storm', true);
}

/** The caller must durably archive the peak first. This function never performs storage writes. */
export function rebirth(
  sim: Simulation,
  archiveId: string,
): GameState | null {
  const old = sim.state;
  if (
    !archiveId ||
    old.mission !== 10 ||
    old.challenge.campaign.phase !== 'prologue' ||
    old.challenge.campaign.crashDone
  )
    return null;
  const s = createCampaignState(old.difficulty),
    cfg = DIFFICULTIES[old.difficulty];
  // Material losses do not erase completed studies; unfinished work is lost.
  s.order.community = newCommunity();
  for (const study of old.order.community?.completed ?? []) {
    s.order.community.completed.push(study);
    s.order.community.progress[study] = old.order.community!.progress[study];
  }
  if (s.order.community.completed.includes('routine')) s.order.community.study = null;
  s.cash = cfg.rebuildCash;
  s.trust = cfg.rebuildTrust;
  s.influence = 5;
  s.started = true;
  s.ghost = true;
  s.seed = old.seed;
  s.mission = 11;
  s.tutorial = { briefed: 10, page: 0 };
  s.challenge = newChallenge(s.trust, 0, 0, freshWorld());
  s.challenge.recovery = { debt: cfg.legacyDebt, initialDebt: cfg.legacyDebt, paid: 0, interest: 0, stigma: cfg.stigma, graceUntilDay: cfg.graceDays };
  s.challenge.world=originalWorld(old.challenge.world);
  if(baseWorld(old.challenge.world)==='legacy') {
    s.buildings=createState(old.difficulty).buildings;
    s.nextId=Math.max(...s.buildings.map(b=>b.id))+1;
    s.challenge.world={kind:'tiles',base:'legacy',cells:[]};
  }
  Object.assign(s.challenge.campaign, {
    phase: 'rebuild',
    crashDone: true,
    peakArchiveId: archiveId,
    formerVIPNames: Object.fromEntries(
      old.vip.map((v) => [v.id, v.orderName ?? '']),
    ),
  });
  s.challenge.nextInvestigation = DAY_TICKS * Math.max(1, cfg.graceDays - 1);
  s.challenge.nextWeather = DAY_TICKS * cfg.graceDays;
  s.challenge.recommendation = 45;
  s.challenge.articles.push({ id: s.nextId++, day: 1, source: -1, reporter: null, topic: 'collapse', headline: EXPOSE.headline, body: { ru: EXPOSE.paragraphs.map(p => p.ru).join('\n\n'), en: EXPOSE.paragraphs.map(p => p.en).join('\n\n') }, plate: 1, visibility: 'public' });
  return s;
}

export const buildDistrict = startDistrict;

/** Internal layout planner; called on a scratch simulation, never on the live island. */
export function planDistrict(sim: Simulation, id: number) {
  const s = sim.state,
    c = s.challenge.campaign;
  if (
    c.phase !== 'prologue' ||
    s.mission !== 9 || s.tutorial.briefed < 9 ||
    ![0, 1, 2].includes(id) ||
    c.districts.includes(id)
  )
    return false;
  if(s.cash<40000) return false;
  s.staff = Math.min(80, s.staff + 20);
  if(isTileWorld(sim.worldProfile)) reclaimDistrict(sim,128);
  let changed = !isTileWorld(sim.worldProfile);
  while (changed) {
    changed = false;
    for (const p of TERRITORIES)
      if (
        (isReclaimed(sim.worldProfile) || p.id !== START_PARCEL) &&
        !s.sectors.includes(p.id) &&
        sim.expand(p.id)
      ) {
        changed = true;
      }
  }
  // Districts leave walkable strips between facilities; roads are no longer infrastructure.
  const center=sim.size/2;
  const rows = [center-12, center-3, center+6];
  const z = rows[id];
  const kinds: BuildingKind[] = [
    'generator',
    'generator',
    'cafe',
    'toilet',
    'carousel',
    'beach',
    'stage',
    'museum',
    'gift',
    'bungalow',
    'water',
    'garden',
    'pressCenter',
    'newsOffice',
  ];
  for (const kind of kinds) {
    const d = CATALOG[kind];
    let placed = false;
    for (const dz of [-d.size, 1]) {
      for (let x = center-22; x < center+22 - d.size; x++) {
        const candidate: Building = {
          id: -1,
          kind,
          x,
          z: z + dz,
          rotation: 0,
          layer: 'surface',
          earned: 0,
          served: 0,
          price: d.price ?? 0,
          level: 1,
        };
        if (
          !sim.validate(kind, x, z + dz, 'surface') &&
          sim.connected(candidate)
        ) {
          sim.build(kind, x, z + dz, 'surface', 0);
          placed = true;
          break;
        }
      }
      if (placed) break;
    }
  }
  // Expand the underground on the same valid parcel grid, without moving existing rooms.
  const entry = s.buildings.find((b) =>
    ['entrance', 'sealedEntrance'].includes(b.kind),
  );
  if (entry) {
    for (const kind of ['library', 'statue', 'hall'] as BuildingKind[]) {
      let built = false;
      for (let zz = Math.max(2,entry.z-12); zz < Math.min(sim.size-3,entry.z+12) && !built; zz++)
        for (const x of [entry.x + 1, entry.x - CATALOG[kind].size]) {
          const b: Building = {
            id: -1,
            kind,
            x,
            z: zz,
            rotation: 0,
            layer: 'underground',
            earned: 0,
            served: 0,
            price: 0,
            level: 1,
          };
          if (
            !sim.validate(kind, x, zz, 'underground') &&
            sim.connected(b)
          ) {
            sim.build(kind, x, zz, 'underground', 0);
            built = true;
            break;
          }
        }
    }
  }
  c.districts.push(id);
  s.revision++;
  return true;
}
