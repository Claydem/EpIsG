import type { Simulation } from './simulation.ts';
import {
  DAY_TICKS,
  copy,
  type Investigation,
  type Topic,
} from './challenge-types.ts';
import { PUBLISHERS, REPORTERS, TOPICS } from './media-content.ts';
import { article } from './media.ts';
export function sourcePressure(sim: Simulation, topic: Topic) {
  const s = sim.state,
    c = s.challenge;
  if (topic === 'missing')
    return (
      s.incidents.filter((i) => i.title.includes('исчезнов')).length * 12 +
      s.heat * 0.25
    );
  if (topic === 'tax')
    return sim.day > c.taxDue ? Math.min(40, c.taxDebt / 25) : 0;
  if (topic === 'damage')
    return s.buildings.filter((b) => (b.damage ?? 0) >= 40).length * 10;
  if (topic === 'deal')
    return s.incidents.filter((i) => i.title.includes('сдел')).length * 20;
  return (
    Math.max(0, 68 - c.recommendation) * 0.8 +
    s.guests.filter((g) => (g.experience?.boredom ?? 0) > 70).length
  );
}
export function openInvestigation(sim: Simulation, tutorial = false) {
  const s = sim.state,
    c = s.challenge,
    active = c.investigations.filter(
      (i) => i.stage === 'research' || i.stage === 'warning',
    );
  if (active.length >= sim.settings.journalists) return null;
  let candidates = REPORTERS.filter(
    (r) =>
      !(c.publishers[r.publisher].owned && c.publishers[r.publisher].funded) &&
      !c.investigations.some(
        (i) =>
          i.reporter === r.id &&
          (i.stage === 'research' ||
            i.stage === 'warning' ||
            i.closedUntil > s.tick),
      ),
  );
  if (tutorial && !candidates.length) {
    candidates = REPORTERS.filter(
      (r) =>
        !c.investigations.some(
          (i) =>
            i.reporter === r.id &&
            (i.stage === 'research' || i.stage === 'warning'),
        ),
    );
  }
  if (!candidates.length) return null;
  const topics = (Object.keys(TOPICS) as Topic[]).filter(topic => {
    if (topic === 'damage' && c.weather?.stage === 'active') return false;
    const pressure = sourcePressure(sim, topic);
    const ongoing = active.filter(i => i.topic === topic).length;
    const recent = c.investigations.some(i => i.topic === topic && i.stage === 'published' && s.tick - i.deadline < DAY_TICKS * 1.5);
    // Severe, persistent failures can attract a second reporter, never six copies of one complaint.
    return pressure >= 4 && ongoing < (pressure >= 40 ? 2 : 1) && !recent;
  }).sort((a, b) => sourcePressure(sim, b) / (1 + active.filter(i => i.topic === b).length)
    - sourcePressure(sim, a) / (1 + active.filter(i => i.topic === a).length));
  const topic = tutorial ? 'damage' : topics[0];
  if (!topic) return null;
  const r = candidates[Math.floor(sim.random() * candidates.length)];
  const duration =
    (DAY_TICKS * (tutorial ? 4 : 2 + sim.random() * 2)) /
    sim.settings.investigationSpeed;
  const inv: Investigation = {
    id: s.nextId++,
    reporter: r.id,
    publisher: r.publisher,
    topic,
    progress: tutorial ? 25 : 0,
    started: s.tick,
    deadline: s.tick + Math.round(duration),
    stage: 'research',
    bribeTried: false,
    bribeRoll: sim.random(),
    bribePrice: Math.round(
      (900 + sim.random() * 500) * sim.settings.bribePrice,
    ),
    briefed: false,
    usedPacts: [],
    closedUntil: 0,
    inspectionDue: null,
    finePaid: false,
  };
  c.investigations.push(inv);
  c.investigations = c.investigations.slice(-60);
  article(
    sim,
    r.publisher,
    copy(
      'Редакция готовит материал об острове',
      'Newsroom prepares an island story',
    ),
    copy(
      `${r.name.ru} из «${PUBLISHERS[r.publisher].name.ru}» изучает тему: ${TOPICS[topic].ru}. Управляющему направлены вопросы.`,
      `${r.name.en} of ${PUBLISHERS[r.publisher].name.en} is investigating ${TOPICS[topic].en.toLowerCase()}. Questions have been sent to the manager.`,
    ),
    topic === 'tax' ? 1 : topic === 'damage' ? 2 : 0,
    r.id,
  );
  return inv;
}
export function investigationChance(sim: Simulation, i: Investigation) {
  return Math.max(
    0.2,
    Math.min(
      0.95,
      sim.settings.bribeChance - REPORTERS[i.reporter].integrity,
    ),
  );
}
export function bribeJournalist(sim: Simulation, id: number) {
  const s = sim.state,
    i = s.challenge.investigations.find((i) => i.id === id);
  if (
    !i ||
    !['research', 'warning'].includes(i.stage) ||
    i.bribeTried ||
    !sim.challengeUnlocked('media') ||
    s.cash < i.bribePrice
  )
    return false;
  sim.pay(-i.bribePrice, 'Соглашение с журналистом', 'operations');
  i.bribeTried = true;
  if (i.bribeRoll < investigationChance(sim, i)) {
    i.stage = 'closed';
    i.closedUntil = s.tick + DAY_TICKS * 2;
    article(
      sim,
      i.publisher,
      copy('Редакция отложила материал', 'Newsroom postpones story'),
      copy(
        'Проверка темы приостановлена. Редакция пока не планирует публикацию.',
        'Work on the story is suspended. Publication is not currently planned.',
      ),
      1,
      i.reporter,
    );
  } else {
    i.progress = Math.min(99, i.progress + 18);
    s.heat = Math.min(100, s.heat + 8);
    s.incidents.push({
      id: s.nextId++,
      title: 'Огласка сомнительной сделки',
      evidence: 1,
      day: sim.day,
    });
    article(
      sim,
      i.publisher,
      copy(
        'Попытка повлиять на редакцию',
        'Attempt to influence the newsroom',
      ),
      copy(
        'Корреспондент сообщил о сомнительном предложении. Проверка продолжается.',
        'The correspondent reported a questionable offer. The investigation continues.',
      ),
      1,
      i.reporter,
    );
  }
  return true;
}
export function pressBriefing(sim: Simulation, id: number) {
  const i = sim.state.challenge.investigations.find((i) => i.id === id);
  if (
    !i ||
    i.briefed ||
    !['research', 'warning'].includes(i.stage) ||
    !sim.operational('pressCenter') ||
    sim.state.cash < 500
  )
    return false;
  sim.pay(-500, 'Пресс-брифинг', 'operations');
  i.briefed = true;
  i.deadline += DAY_TICKS * 0.65;
  i.progress = Math.max(0, i.progress - 12);
  if (sourcePressure(sim, i.topic) < 4) {
    i.stage = 'closed';
    i.closedUntil = sim.state.tick + DAY_TICKS * 2;
  }
  return true;
}
export function stepInvestigations(sim: Simulation) {
  const s = sim.state,
    c = s.challenge;
  if (!sim.challengeUnlocked('media')) return;
  const sandbox = c.campaign.phase === 'prologue';
  if (
    sandbox &&
    s.mission === 8 &&
    !c.campaign.pactTried &&
    !c.investigations.some((i) => i.stage === 'research' || i.stage === 'warning')
  ) {
    openInvestigation(sim, true);
  }
  if (!sandbox && s.tick >= c.nextInvestigation) {
    openInvestigation(sim);
    c.nextInvestigation =
      s.tick +
      Math.round(
        (DAY_TICKS * (0.7 + sim.random() * 0.6)) / sim.settings.journalists,
      );
  }
  for (const i of c.investigations) {
    if (
      i.stage === 'published' &&
      i.inspectionDue !== null &&
      s.tick >= i.inspectionDue &&
      !i.finePaid
    ) {
      i.finePaid = true;
      const pressure = sourcePressure(sim, i.topic);
      if (pressure > 4) {
        const fine = Math.round((350 + pressure * 15) * sim.settings.fines);
        sim.pay(-fine, 'Штраф по результатам проверки', 'operations');
        article(
          sim,
          i.publisher,
          copy('Проверка завершилась штрафом', 'Inspection ends in a fine'),
          copy(
            `Нарушения не устранены к сроку. Назначен штраф $${fine}.`,
            `The issues were not resolved by the deadline. A $${fine} fine was issued.`,
          ),
          1,
          i.reporter,
        );
      } else
        article(
          sim,
          i.publisher,
          copy(
            'Проверка закрыта без штрафа',
            'Inspection closed without a fine',
          ),
          copy(
            'Причина проверки устранена в установленный срок.',
            'The cause of the inspection was resolved within the deadline.',
          ),
          3,
          i.reporter,
        );
    }
    if (!['research', 'warning'].includes(i.stage)) continue;
    if (
      i.progress >= 65 &&
      !i.briefed &&
      c.autoBriefingBudget >= 500 &&
      pressBriefing(sim, i.id)
    ) {
      c.autoBriefingBudget -= 500;
      if (i.stage === 'closed') continue;
    }
    const pressure = sourcePressure(sim, i.topic),
      time = s.tick - i.started;
    const slow = c.pacts.find(
      (p) =>
        p.target === i.id &&
        p.until > s.tick &&
        ['dream', 'discord'].includes(p.kind),
    );
    if (
      time > DAY_TICKS * 0.7 &&
      pressure < 3 &&
      !sandbox
    ) {
      i.stage = 'closed';
      i.closedUntil = s.tick + DAY_TICKS;
      continue;
    }
    i.progress = Math.min(
      100,
      i.progress +
        (100 / Math.max(DAY_TICKS, i.deadline - i.started)) *
          (0.45 + Math.min(1.4, pressure / 25)) *
          (slow?.kind === 'discord'
            ? 0.1
            : slow?.kind === 'dream'
              ? 0.45
              : 1),
    );
    if (i.progress >= 75) i.stage = 'warning';
    if (s.tick >= i.deadline) i.progress = Math.min(100, i.progress + 0.03);
    if (
      i.progress >= 100 &&
      s.tick - c.lastPublication > DAY_TICKS * 0.65 &&
      !sandbox
    ) {
      i.stage = 'published';
      i.deadline = s.tick;
      c.lastPublication = s.tick;
      const shield = Math.min(
          0.6,
          c.publishers.filter((p) => p.owned && p.funded).length * 0.2,
        ),
        ink = c.pacts.some(
          (p) => p.kind === 'ink' && p.target === i.id && p.until >= s.tick,
        );
      const loss = Math.round(
        (8 + REPORTERS[i.reporter].persistence * 5) *
          (1 - shield) *
          (ink ? 0.5 : 1),
      );
      s.trust = Math.max(0, s.trust - loss);
      s.heat = Math.min(100, s.heat + 5);
      if (i.topic === 'tax' || i.topic === 'damage')
        i.inspectionDue = s.tick + DAY_TICKS * 2;
      article(
        sim,
        i.publisher,
        copy(
          TOPICS[i.topic].ru + ': остров требует ответов',
          TOPICS[i.topic].en + ': the island must answer',
        ),
        copy(
          `${REPORTERS[i.reporter].name.ru} публикует расследование. Доверие −${loss}. ${i.inspectionDue ? 'У управляющего два дня на устранение причины до проверки.' : 'Бронирования на ближайшие три дня сократятся.'}`,
          `${REPORTERS[i.reporter].name.en} publishes an investigation. Reputation −${loss}. ${i.inspectionDue ? 'The manager has two days to resolve the cause before inspection.' : 'Bookings will fall for the next three days.'}`,
        ),
        i.topic === 'tax' ? 1 : i.topic === 'damage' ? 2 : 0,
        i.reporter,
        'public',
        i.topic,
      );
    }
  }
}
