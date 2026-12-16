import { CATALOG, type Building, type BuildingKind } from './content.ts';
import { isCampaign, L, nextNightPractice } from './campaign.ts';
import { isReclaimed, isTileWorld } from './world.ts';
import { roomPortal } from './expansion.ts';
import { DISTRICT_IDS, districtLevel } from './districts.ts';
import { isParkDaytime } from './daylight.ts';
import { t } from './i18n.ts';
import type { Simulation } from './simulation.ts';

export type MentorMood =
  | 'neutral'
  | 'thinking'
  | 'explaining'
  | 'pleased'
  | 'serious'
  | 'frustrated'
  | 'news'
  | 'news-angry'
  | 'news-shocked'
  | 'bashful'
  | 'bashful-close';
export interface DialoguePage {
  speaker?: 'mentor' | 'foundation';
  mood: MentorMood;
  title: string;
  text: string;
}
export interface TutorialState {
  briefed: number;
  page: number;
}
type ProgressState = {
  started: boolean;
  mission: number;
  tutorial: TutorialState;
  challenge?: {campaign:{phase:string}};
};
export type Feature =
  | 'park'
  | 'budget'
  | 'management'
  | 'districts'
  | 'territory'
  | 'club'
  | 'underground'
  | 'vip'
  | 'archive'
  | 'bribe'
  | 'festival';
export const FEATURE_STAGE: Record<Feature, number> = {
  park: 0,
  budget: 1,
  management: 1,
  districts: 6,
  territory: 9,
  club: 4,
  underground: 5,
  vip: 6,
  archive: 5,
  bribe: 8,
  festival: 8,
};
export const BUILDING_STAGE: Record<BuildingKind, number> = {
  lemonade: 1, ringToss: 1, miniGolf: 1, lookout: 1,
  neverland: 9, atlantis: 9, eden: 9,
  casino: 6,
  house: 0,
  chapel: 0,
  pier: 0,
  airport: 6,
  path: 0,
  cafe: 1,
  toilet: 1,
  carousel: 2,
  generator: 2,
  gift: 3,
  bench: 3,
  bin: 3,
  lamp: 0,
  garden: 3,
  warehouse: 3,
  staff: 3,
  entrance: 5,
  corridor: 5,
  hall: 5,
  statue: 5,
  library: 5,
  quarters: 5,
  bungalow: 6,
  water: 6,
  seawall: 7,
  pump: 7,
  weatherStation: 7,
  sealedEntrance: 7,
  pressCenter: 8,
  newsOffice: 8,
  beach: 3,
  stage: 3,
  museum: 3,
};
export function featureUnlocked(s: ProgressState, feature: Feature) {
  const stage=feature==='territory'&&s.challenge?.campaign.phase==='legacy'?3:FEATURE_STAGE[feature];
  return s.started && s.tutorial.briefed >= stage;
}
export function buildingUnlocked(s: ProgressState, kind: BuildingKind) {
  return kind !== 'corridor' && s.started && s.tutorial.briefed >= BUILDING_STAGE[kind];
}
export const lockedReason = (stage: number) =>
  `Откроется после объяснения задания ${stage + 1}`;
export const briefingPending = (s: ProgressState) =>
  s.tutorial.briefed < s.mission;

export const BRIEFINGS: DialoguePage[][] = [
  [
    {
      mood: 'neutral',
      title: 'Письмо с частного острова',
      text: 'Управляющий, добро пожаловать. Я предоставляю вам остров и $25 000. Начнём с небольшого курорта — остальное успеем обсудить. Новые возможности я буду открывать по мере вашей работы.',
    },
    {
      mood: 'explaining',
      title: 'Сначала — путь на остров',
      text: 'Гостям нужен причал у берега со свободным выходом на сушу. Они сами найдут путь к заведениям. Золотая площадка подскажет удобное место.',
    },
    {
      mood: 'pleased',
      title: 'Встретим первых гостей',
      text: 'Как только причал заработает, парк начнёт принимать гостей с 08:00 до 20:00 автоматически. Ночью катера не приходят; утром приём возобновится сам. Гости приплывают группами на небольших катерах: дождитесь швартовки и высадки. Билет оплачивается при выходе на причал. Затем получите награду в панели задания — я объясню следующий шаг.',
    },
  ],
  [
    {
      mood: 'pleased',
      title: 'Гостеприимство в деталях',
      text: 'Первые гости уже здесь. Теперь открыты кафе и туалеты. У людей есть голод, настроение и потребность в комфорте — одного красивого пейзажа недостаточно.',
    },
    {
      mood: 'explaining',
      title: 'Первое кафе',
      text: 'Поставьте кафе на свободной суше. Оставьте проход к причалу; строить дорожки не нужно. В карточке должно быть написано «Работает».',
    },
    {
      mood: 'thinking',
      title: 'Не забудьте удобства',
      text: 'Добавьте туалеты на свободной суше. У вас трое сотрудников; каждому заведению нужен один. Для дополнительных мест наймите людей в финансах или в карточке здания: $250 за найм и ежедневная зарплата.',
    },
  ],
  [
    {
      mood: 'explaining',
      title: 'Энергия для развлечений',
      text: 'Открываю карусель и энергостанцию. Кафе использует две единицы мощности, карусель — четыре. Энергостанция даёт двадцать; оставьте свободный проход к её площадке.',
    },
    {
      mood: 'pleased',
      title: 'Повод задержаться',
      text: 'Поставьте энергостанцию и карусель. Карусель занимает девять клеток — 3×3. Зелёная рамка означает подходящее место, красная объяснит ошибку. Работающий аттракцион принесёт деньги и повысит престиж.',
    },
  ],
  [
    {
      mood: 'thinking',
      title: 'Разберёмся с деньгами',
      text: 'Парк заработал. Открываю финансовый отчёт: входной билет, выручка, снабжение и ежедневные выплаты. Теперь можно менять цены услуг, улучшать здания и нанимать работников за $250. Каждому сервису нужен сотрудник.',
    },
    {
      mood: 'explaining',
      title: 'Курорт приобретает характер',
      text: 'В магазине появились сувениры, декор, склад и корпус персонала. Декор повышает престиж, склад уменьшает долю закупок, а корпус снижает зарплатные расходы. Пляжное оформление тоже будет развиваться вместе с парком.',
    },
    {
      mood: 'neutral',
      title: 'Место для будущего',
      text: 'Открыта покупка трёх участков земли. Это доступ к оставшимся частям острова. Покупайте, когда понадобится место. Сейчас наша цель — $500 общей выручки; если уже заработали, забирайте награду.',
    },
  ],
  [
    {
      mood: 'serious',
      title: 'Закрытая программа',
      text: 'У молельни есть особая традиция. Открываю клуб и его отдельный ресурс. Начнём с церемонии: подготовка стоит $120, можно проводить одну церемонию в сутки.',
    },
    {
      mood: 'explaining',
      title: 'Четыре символа',
      text: 'Верхний ряд — образец. Нажимайте на нижние символы, чтобы повторить его. Запас ходов зависит от сложности и показан на экране. Три или четыре совпадения и нестабильность ниже 60 дают успех. Во время головоломки остров стоит на паузе.',
    },
    {
      mood: 'thinking',
      title: 'Любая ошибка имеет цену',
      text: 'За удачную церемонию получите ресурс для подземных комнат. Неудача приносит штраф и условное открытое дело. Его можно урегулировать в клубе. Усиление увеличивает награду, но добавляет нестабильность — для первого раза оно не требуется.',
    },
  ],
  [
    {
      mood: 'serious',
      title: 'Ниже уровня моря',
      text: 'Ресурс получен. Открываю подземный вход, зал и библиотеку. Найдите укромное место в глубине острова, вдали от туристических заведений. Дорога ко входу не нужна. Затем перейдите на нижний уровень: светлые ступени показывают точку доступа.',
    },
    {
      mood: 'explaining',
      title: 'План подземных помещений',
      text: 'Под землёй выберите свободное место для зала. Пока открыт укрытый вход, служители могут добраться до любого помещения. Клавиша R поворачивает объект, Esc отменяет строительство. Камеры двух уровней независимы.',
    },
    {
      mood: 'thinking',
      title: 'Возможности клуба',
      text: 'Работающий зал открывает программы портала и зеркал. После открытия входа вам доступна одна бесплатная статуя в магазине подземелий. Установите её на свободном месте: у каждой статуи девять мест. Заманенные гости становятся последователями и приносят по 2 адренохрома в день. Когда места закончатся, постройте ещё одну статую. Библиотека повышает выход ресурса на 20%.',
    },
  ],
  [
    {
      mood: 'pleased',
      title: 'Особый гость',
      text: 'Знаменитости прилетают самолётом. Нужен аэропорт за $4 200 с площадкой 3×3, свободным подходом и четырьмя единицами мощности. Подготовьте условия контракта и доверие не ниже 50.',
    },
    {
      mood: 'explaining',
      title: 'Подготовьте отдых',
      text: 'Поставьте бунгало и наймите сотрудника, если карточка об этом попросит. Приглашение стоит $900 и 5 влияния. Самолёт прибывает за 16 секунд; после посадки начинается отдых на 45 секунд. Держите аэропорт работающим до посадки, а сервисы — до конца визита.',
    },
    {
      mood: 'neutral',
      title: 'Репутация открывает двери',
      text: 'Довольная знаменитость вступит в орден: +12 престижа и свой бонус. В подземном зале участники носят балахоны и маски сов. Нажмите на участника: увидите его профессию и бонус, сможете дать ему имя в ордене. Вступление одного VIP завершит это поручение.',
    },
  ],
  [
    {
      mood: 'serious',
      title: 'Внеочередное письмо фонда',
      text: 'Владелец умер. После публикаций о прошлом острова фонд передаёт вам управление. Доверие снизится на 24, внимание вырастет на 25, появится новое дело. Теперь курорт должен заново заслужить доверие.',
    },
    {
      mood: 'thinking',
      title: 'Подпись знакомым почерком',
      text: '«Управляющий, не спешите занимать мой кабинет. Некоторые обстоятельства изменились, но я продолжу выдавать поручения. Связь с островом оказалась крепче, чем я ожидал».',
    },
  ],
  [
    {
      mood: 'neutral',
      title: 'На связи с той стороны',
      text: 'Да, теперь я выгляжу несколько прозрачнее. А вам предстоит управление репутацией. Открываю день для публики и соглашения с таблоидом. Клуб продолжает работать под новым фасадом.',
    },
    {
      mood: 'explaining',
      title: 'Восстановите доверие',
      text: 'Откройте клуб и закройте дело. Урегулирование за $700 надёжно закрывает его, повышает доверие и снижает внимание. Архив расходует ресурс. Сделка с таблоидом рискованна и может не сработать.',
    },
    {
      mood: 'pleased',
      title: 'Рай для отдыха',
      text: 'Если доверие ниже 65, проведите открытый день за $450 или улучшайте впечатления гостей. Нужны ноль открытых дел и доверие не ниже 65. После этого все возможности острова останутся в ваших руках.',
    },
  ],
  [
    {
      mood: 'pleased',
      title: 'Остров в ваших руках',
      text: 'Вы освоили обе стороны острова. Все возможности этого курорта открыты. Развивайте территорию, пробуйте другое расположение сервисов, приглашайте второго VIP и расширяйте подземный комплекс. Я буду неподалёку.',
    },
  ],
];

export interface GuideStep {
  target: string;
  text: string;
  kind?: BuildingKind;
}
export function nextGuide(sim: Simulation, placementActive = false): GuideStep | null {
  const s = sim.state;
  if(s.ghost && isCampaign(s))return null;
  if (briefingPending(s)) return null;
  if (sim.missionDone()) return placementActive
    ? {target:'cancel-tool',text:L('Поручение выполнено. Завершите размещение или нажмите «Вернуться к заданию», чтобы получить награду.', 'Assignment complete. Finish placing the building or choose Return to assignment to claim your reward.')}
    : { target: 'mission', text: L('Поручение выполнено. Получите награду и следующее объяснение.', 'Assignment complete. Claim your reward and the next briefing.') };
  if (isCampaign(s) && s.mission === 6 && !s.challenge.campaign.upgradeDone)
    return {
      target: 'upgrade',
      text: L(
        'Откройте карточку кафе и выберите улучшение за адренохром.',
        'Open the café card and choose an adrenochrome upgrade.',
      ),
    };
  if (
    isCampaign(s) &&
    s.mission === 6 &&
    !DISTRICT_IDS.some((id) => districtLevel(s, id) >= 2)
  )
    return {
      target: 'districts',
      text: L(
        'Откройте «Районы» и повысьте любой сектор до 2-го уровня.',
        'Open Districts and raise any sector to level 2.',
      ),
    };
  if (isCampaign(s) && s.mission === 7) {
    const kind = (
      ['weatherStation', 'pump', 'seawall'] as BuildingKind[]
    ).find((kind) => !s.buildings.some((b) => b.kind === kind));
    if (kind)
      return {
        target: 'build',
        kind,
        text:
          L('Подготовьте защиту: ', 'Prepare defenses: ') +
          t(CATALOG[kind].name),
      };
    if (s.challenge.weather && !s.challenge.campaign.stormHandled)
      return {target:'speed', text:L('Прогноз получен. Эвакуация и ремонт — в разделе «Погода» Island Daily. Продолжите время, чтобы дождаться окончания шторма.', 'Forecast received. Evacuation and repairs are in Island Daily’s Weather section. Resume time to let the storm pass.')};
    return {target:'daily',text:s.challenge.campaign.stormHandled
      ? L('Дождитесь отступления воды и проверьте ремонт и питание защиты в разделе «Погода».', 'Let the water recede, then check defense repairs and power in Weather.')
      : L('Откройте раздел «Погода» и запросите учебный прогноз.', 'Open Weather and request the training forecast.')};
  }
  if (isCampaign(s) && s.mission === 9) {
    if(sim.missionDone()) return {target:'mission',text:L('Остров готов. Осмотритесь, затем получите награду за поручение.','The island is ready. Look around, then claim your assignment reward.')};
    if(s.challenge.campaign.project?.paused) return {target:'mission',text:L('Работы приостановлены. Проверьте причину в поручении и нажмите «Продолжить работы».','Construction is paused. Check the assignment for the reason, then choose Resume work.')};
    if(s.challenge.campaign.project || s.challenge.campaign.autoExpansion!==false && s.challenge.campaign.districts.length<3) return {target:'speed',text:L('Подрядчики строят районы поэтапно. Ход работ — в поручении; время можно ускорить.','Contractors are building the districts in stages. Follow progress in the assignment; time can be accelerated.')};
    if(s.vip.filter(v=>v.status==='member').length<2) return {target:'vip',text:L('Пригласите второго VIP и выполните условия его визита. Контракты доступны в панели VIP.','Invite a second VIP and fulfil their visit requirements. Contracts are available in the VIP panel.')};
    return {target:'territory',text:L('Расширение открыто. Намывайте берег сами или возобновите проекты районов в поручении.','Expansion is unlocked. Reclaim the coast yourself or resume district projects in the assignment.')};
  }
  if (isCampaign(s) && s.mission === 11) {
    for(const kind of ['pier','cafe'] as BuildingKind[]) if(!sim.operational(kind)) return {target:'build',kind,text:L('Начните с причала и кафе. Остальное — на доход от гостей.','Start with a pier and café. Fund the rest with visitor income.')};
    return {target:'speed',text:L('Дождитесь первых гостей. Катера приходят автоматически с 08:00 до 20:00; время можно ускорить.','Wait for your first guests. Launches arrive automatically from 08:00 to 20:00; you can speed up time.')};
  }
  if (isCampaign(s) && s.mission === 8 && !sim.missionDone()) {
    const hasDayGod = s.buildings.some(
      (b) =>
        b.kind === 'statue' &&
        (b.god === 'moloch' || b.god === 'dagon') &&
        sim.status(b) === 'Работает',
    );
    if (isParkDaytime(s.tick) && !hasDayGod)
      return {
        target: 'speed',
        text: L(
          'Дождитесь 20:00 для ночной просьбы к богу — время можно ускорить.',
          'Wait until 20:00 for a night petition to the god — you can speed up time.',
        ),
      };
    return {
      target: 'daily',
      text: L(
        'Откройте Island Daily → «Совет в глубине» и испытайте одну просьбу к богам.',
        'Open Island Daily → Council in the depths and try one petition to the gods.',
      ),
    };
  }
  if (isCampaign(s) && s.mission >= 7)
    return {
      target: sim.missionDone() ? 'mission' : 'daily',
      text: L(
        'Откройте Island Daily: погода, пресса и просьбы к богам.',
        'Open Island Daily for weather, press and petitions.',
      ),
    };
  if (s.mission >= 9) return null;
  if (sim.missionDone())
    return {
      target: 'mission',
      text: 'Поручение выполнено. Получите награду и следующее объяснение.',
    };
  const build = (kind: BuildingKind, text: string): GuideStep => ({
    target: 'build',
    kind,
    text,
  });
  const exists = (kind: BuildingKind) =>
    s.buildings.find((b) => b.kind === kind);
  const service = (kind: BuildingKind): GuideStep | null => {
    const b = exists(kind);
    if (!b) return build(kind, `Постройте: ${CATALOG[kind].name}.`);
    const status = sim.status(b);
    if (status === 'Нужен сотрудник')
      return {
        target: 'hire',
        text: 'Новому сервису нужен сотрудник. Откройте финансы и наймите его.',
      };
    if (status === 'Не хватает мощности')
      return build(
        'generator',
        'Добавьте подключённую энергостанцию для работающих сервисов.',
      );
    if (status === 'Нет свободного прохода к причалу')
      return {target:'build',kind,text:L('Освободите проход по суше от причала к зданию.','Clear a walking route from the pier to the building.')};
    return null;
  };
  switch (s.mission) {
    case 0:
      return !sim.operational('pier')
        ? service('pier')
        : {
            target: 'mission',
            text: 'Причал готов. Получите награду: днём гости прибудут сами.',
          };
    case 1:
      return service('cafe') ?? service('toilet');
    case 2:
      return !exists('generator')
        ? build('generator', L('Поставьте энергостанцию на свободной суше.','Place a power station on clear land.'))
        : service('carousel');
    case 3:
      if (isCampaign(s))
        return {
          target: 'daily',
          text: L(
            'Дождитесь конца дня, прочитайте выпуск газеты и первый отзыв гостя.',
            'Wait for day’s end and read the newspaper and a first guest review.',
          ),
        };
      return {
        target: 'budget',
        text: `Получите $500 выручки. Сейчас $${Math.floor(s.revenue)}. В отчёте видны доходы и расходы.`,
      };
    case 4:
      return {
        target: 'program',
        text: L('Откройте клуб и восстановите печать: поворачивайте фрагменты по эскизу.', 'Open the club and restore the seal: rotate the fragments to match the sketch.'),
      };
    case 5:
      if (nextNightPractice(sim)) return {
        target: 'night-practices',
        text: L('Зал готов. Осмотрите портал и зеркальный лабиринт в клубе вместе с покровителем.',
          'The hall is ready. Join the patron in the club to inspect the portal and mirror maze.'),
      };
      if (!exists('entrance') && !exists('sealedEntrance'))
        return build(
          'entrance',
          'Найдите тихое место вдали от туристических заведений. Входу не нужна дорога.',
        );
      if (!sim.operational('entrance') && !sim.operational('sealedEntrance'))
        return build(
          'entrance',
          L('Проверьте повреждения и затопление входа.','Check the entrance for damage or flooding.'),
        );
      if (!exists('hall'))
        return build('hall', L('Поставьте зал на свободном месте под землёй.', 'Place the hall on a free underground site.'));
      if (isCampaign(s) && !exists('statue'))
        return build('statue', L('Установите подарочную статую на свободном месте.', 'Place the free statue on an open site.'));
      return { target: 'mission', text: L('Проверьте состояние зала и статуи.', 'Check the condition of the hall and statue.') };
    case 6:
      if (!sim.operational('airport')) return service('airport');
      if (!sim.operational('bungalow')) return service('bungalow');
      if (
        s.vip.some((v) => v.status === 'invited' || v.status === 'flying')
      )
        return {
          target: 'speed',
          text: s.vip.some((v) => v.status === 'flying')
            ? 'Самолёт в пути. Сохраняйте аэропорт работающим до посадки; можно ускорить время.'
            : 'VIP отдыхает. Сохраняйте условия до конца визита; можно ускорить время.',
        };
      return {
        target: 'vip',
        text: 'Пригласите Лану Вейл: карусель и бунгало уже подготовлены.',
      };
    case 8:
      return {
        target: s.incidents.length ? 'incident' : 'festival',
        text: s.incidents.length
          ? 'Откройте клуб и урегулируйте дело владельца.'
          : 'Поднимите доверие до 65: проведите открытый день или улучшайте сервис.',
      };
    default:
      return null;
  }
}

/** A suggested connected footprint, never a placement rule or automatic purchase. */
export function suggestedCell(
  sim: Simulation,
  kind: BuildingKind,
): [number, number] | null {
  const d = CATALOG[kind],
    layer = d.layer ?? 'surface';
  const preferred: Partial<Record<BuildingKind, [number, number]>> = {
    pier: [15, 4],
    airport: [9, 17],
    cafe: [17, 8],
    toilet: [17, 11],
    generator: [14, 8],
    carousel: [17, 14],
    bungalow: [14, 17],
    entrance: [12, 19],
    hall: [11, 15],
    library: [9, 17],
  };
  const expanded: Partial<Record<BuildingKind, [number, number]>> = {
    pier: [31, 5],
    cafe: [33, 8],
    toilet: [33, 11],
    generator: [30, 8],
    carousel: [33, 12],
    entrance: [28, 14],
    hall: [28, 10],
    airport: [33, 16],
    bungalow: [29, 17],
  };
  const reclaimed: Partial<Record<BuildingKind, [number, number]>> = {
    pier: [31,20], cafe: [33,25], toilet: [33,28], generator:[29,24],
    carousel:[33,31], airport:[28,31], bungalow:[28,34], entrance:[37,38],
  };
  const entry = sim.state.buildings.find(b => ['entrance','sealedEntrance'].includes(b.kind));
  if (entry) {
    reclaimed.hall = [entry.x-1,entry.z-4];
    reclaimed.statue = [entry.x+1,entry.z-2];
  }
  const room=layer==='underground' ? sim.state.challenge.dungeon.rooms.find(r=>r.id===sim.state.challenge.dungeon.active) : undefined;
  const anchor = room ? roomPortal(room) : (isReclaimed(sim.worldProfile) ? (reclaimed[kind] ?? [32,32]) : sim.worldProfile === 'expanded'
    ? (expanded[kind] ?? [32, 19])
    : preferred[kind]) ?? [16, 12];
  const candidates: { cell: [number, number]; score: number }[] = [];
  const cells: [number,number][]=[];
  for (let x = room?.x ?? 1; x < (room ? room.x+room.size : sim.size)-d.size+1; x++)
    for (let z = room?.z ?? 1; z < (room ? room.z+room.size : sim.size)-d.size+1; z++) cells.push([x,z]);
  if(!room && isTileWorld(sim.worldProfile)) cells.push(...sim.worldProfile.cells.filter(([x,z])=>x<1||z<1||x>=sim.size-d.size||z>=sim.size-d.size));
  for(const [x,z] of cells) {
      if (sim.validate(kind, x, z, layer)) continue;
      const b: Building = {
        id: -1,
        kind,
        x,
        z,
        layer,
        rotation: 0,
        earned: 0,
        served: 0,
        level: 1,
        price: d.price ?? 0,
      };
      const connected =
        kind === 'pier' ||
        (kind === 'path'
          ? [
              [x - 1, z],
              [x + 1, z],
              [x, z - 1],
              [x, z + 1],
            ].some(([px, pz]) => sim.network('surface').has(`${px},${pz}`))
          : sim.connected(b));
      candidates.push({
        cell: [x, z],
        score:
          Math.hypot(x - anchor[0], z - anchor[1]) + (connected ? 0 : 100),
      });
    }
  candidates.sort((a, b) => a.score - b.score);
  return candidates[0]?.cell ?? null;
}
