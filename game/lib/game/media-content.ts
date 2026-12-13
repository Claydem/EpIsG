import { copy } from './challenge-types.ts';
export const PUBLISHERS = [
  {
    id: 0,
    name: copy('Береговой вестник', 'The Coastal Herald'),
    cost: 25000,
    upkeep: 220,
    reach: 0.8,
  },
  {
    id: 1,
    name: copy('Архипелаг', 'The Archipelago'),
    cost: 42000,
    upkeep: 350,
    reach: 1.2,
  },
  {
    id: 2,
    name: copy('Курортный курьер', 'The Resort Courier'),
    cost: 58000,
    upkeep: 480,
    reach: 1,
  },
];
export const REPORTERS = [
  {
    id: 0,
    name: copy('Леон Рид', 'Leon Reed'),
    publisher: 0,
    persistence: 1,
    integrity: 0.15,
  },
  {
    id: 1,
    name: copy('Нина Вольт', 'Nina Volt'),
    publisher: 1,
    persistence: 1.2,
    integrity: 0.25,
  },
  {
    id: 2,
    name: copy('Виктор Грей', 'Victor Grey'),
    publisher: 1,
    persistence: 1.15,
    integrity: 0.1,
  },
  {
    id: 3,
    name: copy('Ада Брукс', 'Ada Brooks'),
    publisher: 0,
    persistence: 1.1,
    integrity: 0.2,
  },
  {
    id: 4,
    name: copy('Игорь Стилл', 'Igor Still'),
    publisher: 2,
    persistence: 0.9,
    integrity: 0.05,
  },
  {
    id: 5,
    name: copy('Вера Кросс', 'Vera Cross'),
    publisher: 2,
    persistence: 1.25,
    integrity: 0.3,
  },
];
export const TOPICS = {
  missing: copy('Пропавшие гости', 'Missing guests'),
  tax: copy('Неуплаченные налоги', 'Unpaid taxes'),
  service: copy('Жалобы отдыхающих', 'Guest complaints'),
  damage: copy('Небезопасная инфраструктура', 'Unsafe infrastructure'),
  deal: copy('Сомнительная сделка', 'Questionable deal'),
};
