import test from 'node:test';
import assert from 'node:assert/strict';
import {
  Simulation,
  createState,
  parseSave,
  DAY_SECONDS,
} from '../lib/game/simulation.ts';
import { DIFFICULTIES } from '../lib/game/difficulty.ts';
import { CATALOG } from '../lib/game/content.ts';
import { STATUE_CAPACITY } from '../lib/game/order.ts';
import { park, place, ticks, solve, night } from './fixtures.mjs';
import { EN } from '../lib/game/translations/en.ts';
import { setLanguage, t } from '../lib/game/i18n.ts';
import { sourceStrings } from './localization-source.mjs';
import {
  listSaveSlots,
  readSaveSlot,
  snapshotGame,
  saveGame,
  loadGame,
} from '../lib/game/storage.ts';

function underground() {
  const sim = park();
  sim.state.essence = 30;
  place(sim, 'entrance', 12, 19);
  place(sim, 'hall', 11, 15, 'underground');


  sim.spawn();
  return sim;
}
test('each difficulty changes funds, real upkeep, puzzle moves and fines, and survives a save', () => {
  for (const [id, d] of Object.entries(DIFFICULTIES)) {
    const fresh = createState(id);
    assert.equal(fresh.cash, d.cash);
    assert.equal(fresh.trust, d.trust);
    const sim = park();
    sim.state.difficulty = id;
    sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);
    const cost =
      sim.state.buildings.reduce((n, b) => n + CATALOG[b.kind].upkeep, 0) +
      sim.state.staff * 40;
    const cash = sim.state.cash;
    ticks(sim, DAY_SECONDS * 10);
    assert.equal(sim.state.cash, cash - Math.round(cost * d.upkeep));
    assert.equal(sim.startMini('ceremony'), null);
    assert.ok(sim.state.mini.moves>=sim.state.mini.puzzle.turns.reduce((n,v)=>n+(4-v)%4,0));
    assert.equal(sim.state.mini.instability, Math.max(0, d.instability));
    const copy = new Simulation(parseSave(JSON.stringify(sim.state)));
    const before = copy.state.cash;
    copy.finishMini();
    assert.equal(copy.state.cash, before - Math.round(180 * d.fines));
    assert.equal(copy.state.difficulty, id);
  }
});
test('difficulty changes boat demand and guest need growth', () => {
  const easy = park(),
    hard = park();
  easy.state.difficulty = 'relaxed';
  hard.state.difficulty = 'challenging';
  // Passenger counts are rounded, so compare several price offers instead of one boat.
  let easySeats=0,hardSeats=0;
  for(const ticket of [6,9,12,15,18,21]){
    easy.state.ticket=ticket;hard.state.ticket=ticket;
    easy.spawn();hard.spawn();
    easySeats+=easy.state.transport.boats[0]?.passengers??0;
    hardSeats+=hard.state.transport.boats[0]?.passengers??0;
    easy.state.transport.boats=[];hard.state.transport.boats=[];
  }
  assert.ok(easySeats>hardSeats,`${easySeats} vs ${hardSeats}`);
  easy.state.ticket=12;easy.spawn();
  ticks(easy, 160);
  const base = parseSave(JSON.stringify(easy.state));
  const a = new Simulation(structuredClone(base)),
    b = new Simulation(structuredClone(base));
  a.state.difficulty = 'relaxed';
  b.state.difficulty = 'challenging';
  const hunger = a.state.guests[0].hunger;
  a.step();
  b.step();
  assert.ok(
    hunger - a.state.guests[0].hunger < hunger - b.state.guests[0].hunger,
  );
});
test('first entrance grants one free statue; neither reload nor demolition duplicates it', () => {
  const sim = underground(),
    before = sim.state.cash;
  assert.equal(sim.state.order.freeStatues, 1);
  assert.equal(sim.buildCost('statue'), 0);
  const id = place(sim, 'statue', 14, 17, 'underground');
  assert.equal(sim.state.cash, before);
  assert.equal(sim.buildCost('statue'), 1800);
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.equal(restored.state.order.freeStatues, 0);
  restored.remove(id);
  assert.equal(
    restored.state.cash,
    before,
    'free statue cannot be sold for a profit',
  );
  restored.grantStarterStatue();
  assert.equal(restored.state.order.freeStatues, 0);
  const paid = place(restored, 'statue', 14, 17, 'underground');
  restored.remove(paid);
  assert.equal(restored.state.cash, before - 900);
});
test('nine actual recruits fill one statue; tenth is blocked atomically until another is built', () => {
  const sim = underground();
  sim.state.challenge.nextWeather=1e9; // Capacity test; weather behaviour has its own scenarios.
  ticks(sim, 170);
  night(sim,sim.state.guests[0]);
  const before = JSON.stringify(sim.state);
  assert.match(sim.startMini('portal', sim.state.guests[0].id), /статуи/);
  assert.equal(JSON.stringify(sim.state), before);
  const statue = place(sim, 'statue', 14, 17, 'underground');
  for (let i = 0; i < STATUE_CAPACITY; i++) {
    if (i) ticks(sim, DAY_SECONDS * 10 - (sim.state.tick % (DAY_SECONDS * 10)));
    for(let wait=0;!sim.state.guests.length && wait<1200;wait++)sim.step();
    assert.ok(sim.state.guests.length,'A new visitor must arrive before the evening');
    const target = sim.state.guests[0];
    night(sim,target);
    assert.equal(sim.startMini(i % 2 ? 'mirror' : 'portal', target.id), null);
    assert.ok(solve(sim).success);
    assert.equal(sim.statueFollowers(statue).length, i + 1);
    assert.equal(
      sim.state.guests.some((g) => g.id === target.id),
      false,
    );
  }
  ticks(sim, DAY_SECONDS * 10 - (sim.state.tick % (DAY_SECONDS * 10)));
  for(let wait=0;!sim.state.guests.length && wait<1200;wait++)sim.step();
  night(sim,sim.state.guests[0]);
  const full = JSON.stringify(sim.state);
  assert.match(sim.startMini('portal', sim.state.guests[0].id), /статуи/);
  assert.equal(JSON.stringify(sim.state), full);
  assert.ok(sim.remove(statue));
  assert.equal(JSON.stringify(sim.state), full);

  const second = place(sim, 'statue', 14, 19, 'underground');
  assert.equal(sim.startMini('portal', sim.state.guests[0].id), null);
  assert.ok(solve(sim).success);
  assert.equal(sim.statueFollowers(second).length, 1);
  const clone = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.deepEqual(clone.state.order, sim.state.order);
  assert.equal(clone.statueYieldDetails(statue).base, 18, 'nine worship roles retain their base yield');
  assert.equal(clone.statueYield(statue), sim.statueYield(statue), 'traits and loyalty survive reload');
});
test('statue income is paid daily, enhanced by library, and stops when the entrance closes', () => {
  const sim = underground();
  const statue = place(sim, 'statue', 14, 17, 'underground');
  sim.state.order.followers = [
    { id: sim.state.nextId++, name: 'Алекс', statueId: statue, joinedDay: 1 },
  ];
  sim.state.challenge.evacuating = true;
  for (const boat of sim.state.transport.boats) boat.cancelled = true;
  for (const guest of sim.state.guests) sim.leave(guest);
  const resource = sim.state.essence;
  ticks(sim, DAY_SECONDS*10);
  assert.equal(sim.state.essence, resource + 2);
  for (let i = 1; i < 5; i++)
    sim.state.order.followers.push({
      id: sim.state.nextId++,
      name: 'Алекс',
      statueId: statue,
      joinedDay: 1,
    });

  place(sim, 'library', 14, 19, 'underground');
  assert.equal(sim.statueYield(statue), 12);
  sim.state.buildings.find(b => b.kind === 'entrance').damage = 80;
  sim.state.revision++;
  assert.equal(sim.statueYield(statue), 0);
  assert.equal(sim.availableStatue(), undefined);
});
test('only order members may be renamed; custom names survive localization and save/load', () => {
  const sim = park();
  sim.state.vip = [{ id: 'singer', status: 'invited', remaining: 30 }];
  assert.equal(sim.renameVIP('singer', 'Night Owl'), false);
  sim.state.vip[0].status = 'member';
  assert.equal(sim.renameVIP('singer', '  Вітер  '), true);
  assert.equal(sim.state.vip[0].orderName, 'Вітер');
  for (const bad of ['', ' '.repeat(5), 'x'.repeat(33), '<owl>', 'a\nb'])
    assert.equal(sim.renameVIP('singer', bad), false);
  assert.equal(parseSave(JSON.stringify(sim.state)).vip[0].orderName, 'Вітер');
});
test('legacy names and missing order/difficulty migrate without erasing a saved island', () => {
  const sim = underground();
  ticks(sim, 170);
  sim.state.guests[0].name = 'Никита та Ірина (Пара)';
  sim.state.guests[1].name = 'Міні-олігарх Вальдемар';
  delete sim.state.order;
  delete sim.state.difficulty;
  const restored = new Simulation(parseSave(JSON.stringify(sim.state)));
  assert.equal(restored.state.guests[0].name, 'Никита');
  assert.equal(restored.state.guests[1].name, 'Мини-олигарх Вальдемар');
  assert.equal(restored.state.difficulty, 'standard');
  assert.equal(restored.state.order.freeStatues, 1);
  assert.equal(restored.state.cash, sim.state.cash);
  for (const mutate of [
    (s) => (s.difficulty = 'impossible'),
    (s) => (s.order.freeStatues = 2),
    (s) =>
      s.order.followers.push({
        id: s.nextId++,
        name: 'A',
        statueId: -1,
        joinedDay: 1,
      }),
    (s) =>
      (s.vip = [
        { id: 'chef', status: 'member', remaining: 0, orderName: '<bad>' },
      ]),
  ]) {
    const s = structuredClone(restored.state);
    mutate(s);
    assert.throws(() => parseSave(JSON.stringify(s)));
  }
});
test('English covers every game source string, names and dynamic templates', () => {
  const missing = sourceStrings().filter((key) => !EN[key]);
  assert.deepEqual(missing, []);
  setLanguage('en');
  for (const key of sourceStrings()) {
    if (key === 'Русский') continue; // Native language names in the selector.
    assert.doesNotMatch(t(key), /[А-Яа-яЁёІіЇїЄєҐґ]/, key);
    assert.deepEqual(
      (EN[key].match(/\{\d+\}/g) ?? []).sort(),
      (key.match(/\{\d+\}/g) ?? []).sort(),
      key,
    );
  }
  assert.equal(t('  Продажа: Кафе «Прилив»  '), '  Sale: Tide café  ');
  assert.equal(
    t('Постройте: Статуя древнего бога.'),
    'Build: Ancient deity statue.',
  );
  assert.equal(t('Алекс, 32 лет'), 'Alex, age 32');
  assert.equal(t('Магнат Моня, 45'), 'Monya the Magnate, 45');
  assert.equal(
    t('Программа сорвалась. Внимание +12, штраф $270.'),
    'Program failed. Heat +12, fine $270.',
  );
  setLanguage('ru');
  assert.equal(t('Главное меню'), 'Главное меню');
});
test('save history retains three autosaves and twelve manual snapshots without aliasing', async () => {
  const memory = new Map();
  globalThis.localStorage = {
    getItem: (k) => memory.get(k) ?? null,
    setItem: (k, v) => memory.set(k, v),
  };
  const originalNow = Date.now;
  let now = 180000;
  Date.now = () => now;
  try {
    const state = createState('challenging');
    for (let i = 0; i < 16; i++) {
      now += 20000;
      await snapshotGame(state, 'Manual');
      await snapshotGame(state, 'Auto', true);
    }
    const slots = await listSaveSlots();
    assert.equal(slots.filter((s) => s.id.startsWith('auto-')).length, 3);
    assert.equal(slots.filter((s) => s.id.startsWith('manual-')).length, 12);
    state.cash = 1;
    const selected = await readSaveSlot(slots[0].id);
    selected.cash = 2;
    assert.equal((await readSaveSlot(slots[0].id)).cash, 23000);
    assert.equal('state' in slots[0], false);
    const key = [...memory.keys()].find((k) => k.endsWith('-slots'));
    const stored = JSON.parse(memory.get(key));
    stored.push({ id: 'corrupt', name: 'Bad', savedAt: now, state: '{' });
    memory.set(key, JSON.stringify(stored));
    assert.equal((await listSaveSlots()).length, 15);
    await saveGame(state); // localStorage fallback works without IndexedDB.
    assert.equal((await loadGame()).cash, 1);
  } finally {
    Date.now = originalNow;
    delete globalThis.localStorage;
  }
});
