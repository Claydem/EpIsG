import type { Simulation } from './simulation.ts';
import { DAY_TICKS, copy } from './challenge-types.ts';
import { article, essenceChange } from './media.ts';
import { REPORTERS, PUBLISHERS } from './media-content.ts';
import { isRitualNight } from './daylight.ts';
export const GODS = { cthulhu: 'Ктулху', moloch: 'Молох', dagon: 'Дагон' };
export const PACTS = {
  dream: {
    god: 'cthulhu',
    name: 'Тревожные сны',
    cost: 35,
    days: 2,
    cooldown: 3,
    target: true,
    description: 'Вдвое замедляет расследование на два дня.',
  },
  ink: {
    god: 'cthulhu',
    name: 'Чернильная бездна',
    cost: 45,
    days: 4,
    cooldown: 3,
    target: true,
    description:
      'Уменьшает потерю репутации от выбранной публикации вдвое.',
  },
  discord: {
    god: 'moloch',
    name: 'Раздор в редакции',
    cost: 60,
    days: 1,
    cooldown: 4,
    target: true,
    description: 'Почти останавливает работу по теме на день.',
  },
  gold: {
    god: 'moloch',
    name: 'Золотая иллюзия',
    cost: 40,
    days: 2,
    cooldown: 3,
    target: false,
    description:
      'Повышает спрос на 15%, но внимание к острову растёт на 6.',
  },
  shelter: {
    god: 'dagon',
    name: 'Щит глубин',
    cost: 50,
    days: 2,
    cooldown: 3,
    target: false,
    description: 'На два дня уменьшает силу воды и штормовой ущерб на 35%.',
  },
  vanishing: {
    god: 'dagon',
    name: 'Шторм без свидетелей',
    cost: 70,
    days: 1,
    cooldown: 4,
    target: true,
    description:
      'Журналист таинственно исчезает из текущего расследования. Прибытия гостей падают на 15% на день.',
  },
} as const;
export type PactKind = keyof typeof PACTS;
export function pactIssue(
  sim: Simulation,
  kind: PactKind,
  target: number | null,
) {
  const p = PACTS[kind],
    s = sim.state,
    c = s.challenge;
  if (!p || !sim.challengeUnlocked('gods')) return 'Боги ещё не открыты';
  if(!['gold','shelter'].includes(kind) && !isRitualNight(s.tick))return 'Эта практика доступна с 20:00 до 08:00';
  if (
    !s.buildings.some(
      (b) =>
        b.kind === 'statue' &&
        (b.god ?? 'cthulhu') === p.god &&
        sim.status(b) === 'Работает',
    )
  )
    return 'Нужна работающая статуя этого бога';
  if ((c.godCooldowns[p.god] ?? 0) > s.tick)
    return 'Божество пока не отвечает';
  if (s.essence < p.cost) return 'Недостаточно адренохрома';
  const inv = c.investigations.find(
    (i) => i.id === target && ['research', 'warning'].includes(i.stage),
  );
  if (p.target && !inv) return 'Выберите активное расследование';
  if (
    inv &&
    (inv.usedPacts.includes(kind) ||
      c.pacts.some((a) => a.target === inv.id && a.until > s.tick))
  )
    return 'На эту тему уже действует вмешательство';
  if (!p.target && c.pacts.some((a) => a.kind === kind && a.until > s.tick))
    return 'Эффект уже действует';
  return null;
}
export function invokeGod(
  sim: Simulation,
  kind: PactKind,
  target: number | null = null,
) {
  const issue = pactIssue(sim, kind, target);
  if (issue) return issue;
  const s = sim.state,
    c = s.challenge,
    p = PACTS[kind];
  essenceChange(sim, -p.cost, p.name);
  c.godCooldowns[p.god] = s.tick + p.cooldown * DAY_TICKS;
  c.pacts.push({
    id: s.nextId++,
    kind,
    target,
    until: s.tick + p.days * DAY_TICKS,
    strength: 1,
  });
  c.campaign.pactTried = true;
  const inv = c.investigations.find((i) => i.id === target);
  if (inv) inv.usedPacts.push(kind);
  if (kind === 'gold') s.heat = Math.min(100, s.heat + 6);
  if (kind === 'vanishing' && inv) {
    inv.stage = 'closed';
    inv.closedUntil = s.tick + DAY_TICKS * 6;
    const r = REPORTERS[inv.reporter],
      pub = PUBLISHERS[inv.publisher];
    article(
      sim,
      inv.publisher,
      copy(
        'Журналист пропал во время странного шторма',
        'Reporter missing after an unusual storm',
      ),
      copy(
        `${r.name.ru}, корреспондент «${pub.name.ru}», перестал выходить на связь после внезапного шторма у острова. Обстоятельства остаются неясными. Редакция отложила материал.`,
        `${r.name.en}, a correspondent for ${pub.name.en}, has lost contact after a sudden storm near the island. The circumstances remain unclear. The newsroom has postponed the story.`,
      ),
      2,
      r.id,
      'public',
      'mystery',
    );
  }
  article(
    sim,
    -1,
    copy(
      'Ответ: ' + GODS[p.god],
      'Answer: ' +
        { cthulhu: 'Cthulhu', moloch: 'Moloch', dagon: 'Dagon' }[p.god],
    ),
    copy(
      `Просьба «${p.name}» принята. Израсходовано ${p.cost} адренохрома. Запись предназначена только управляющему и совету ордена.`,
      `The petition has been accepted. ${p.cost} adrenochrome spent. This record is restricted to the manager and the Order council.`,
    ),
    3,
    null,
    'order',
    'pact',
  );
  return true;
}
