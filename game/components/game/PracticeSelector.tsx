'use client';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { L } from '@/lib/game/campaign';
import type { MiniGame } from '@/lib/game/simulation';
import { PracticeSigil } from './HudOrnaments';

export type Practice = MiniGame['mode'];
const practices = ['ceremony', 'portal', 'mirror'] as const;
const titles = {
  ceremony: ['Церемония', 'Ceremony'],
  portal: ['Теневой портал', 'Shadow portal'],
  mirror: ['Зеркальный лабиринт', 'Mirror maze'],
} as const;
export const practiceName = (mode: Practice) => L(titles[mode][0], titles[mode][1]);

type NightPractice = Exclude<Practice, 'ceremony'>;
const lessonText = (mode: NightPractice) => mode === 'portal'
  ? L(
    'Видите свет в воде? Это проход в наш зал. После 20:00 до трёх гостей останутся на вечер автоматически, а нужного посетителя можно пригласить днём или вызвать прямо ночью в клубе. Выберите гостя и соберите печать по эскизу — он займёт свободное место у статуи.',
    'See the light in the water? It opens into our hall. After 20:00, up to three guests stay for the evening automatically, and you can also invite a visitor by day or summon one directly in the club at night. Select a guest and fit the seal to the sketch so they take a free place at a statue.',
    )
  : L(
      'Видите знак в дальнем зеркале? Запомните его. Поворачивайте осколки по эскизу. Если одного недостаёт, сдвигайте соседний на пустое место. Обе двери открыты с восьми вечера до восьми утра. Обряд стоит $120. Удача принесёт ордену последователя, а вам оставит дело в клубном архиве.',
      'Do you see the mark in the far mirror? Remember it. Turn the fragments to match the sketch. If a piece is missing, slide a neighbour into the gap. Both doors open from eight in the evening until eight in the morning. A rite costs $120. Succeed, and the Order gains a follower. You inherit a file in the club archives.',
    );

export function PracticeSelector({mode, onSelect, hasHall, lesson, onRead}: {
  mode: Practice;
  onSelect: (value: Practice) => void;
  hasHall: boolean;
  lesson: NightPractice | null;
  onRead: (mode: NightPractice) => void;
}) {
  return <div className="practice-selection practice-v2">
    <Tabs value={mode} onValueChange={value => onSelect(value as Practice)}>
      <TabsList className="practice-tabs practice-arches-v2" aria-label={L('Выбор практики', 'Choose a practice')}>
        {practices.map(practice => {
          const locked = practice !== 'ceremony' && !hasHall;
          return <TabsTrigger key={practice} value={practice} disabled={locked} aria-label={practiceName(practice)} data-practice={practice} className={`practice-arch-card p-${practice}`}>
            <span className={`practice-sigil-crown p-${practice}`} aria-hidden="true">
              {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked brass medallion ring */}
              <img src="/art/ui/hud-medallion-ring.webp" alt="" aria-hidden="true" className="orb-bezel" />
              <PracticeSigil mode={practice} />
            </span>
            <span className="practice-illustration" aria-hidden="true"/>
            <span className="practice-caption">
              <strong>{practiceName(practice)}</strong>
              <small>{locked ? L('Нужен действующий зал','Needs an operating hall')
                : practice === 'ceremony' ? L('В любое время · Доступно','Any time · Ready') : L('20:00–08:00 · Ночью','20:00–08:00 · Night')}</small>
            </span>
          </TabsTrigger>;
        })}
      </TabsList>
    </Tabs>
    {lesson && <section className="night-lesson" aria-live="polite">
      <div className="night-lesson-mentor" aria-hidden="true"/>
      <div>
        <small>{L('Ваш покровитель', 'Your patron')} · {lesson === 'portal' ? '1 / 2' : '2 / 2'}</small>
        <h3>{practiceName(lesson)}</h3>
        {mode === lesson ? <>
          <p>{lessonText(lesson)}</p>
          <button className="primary" onClick={() => onRead(lesson)}>{lesson === 'portal'
            ? L('Осмотреть зеркальный лабиринт', 'Inspect the mirror maze')
            : L('Завершить осмотр', 'Finish the tour')}</button>
        </> : <button className="secondary" onClick={() => onSelect(lesson)}>{L('Продолжить осмотр', 'Resume the tour')}</button>}
      </div>
    </section>}
    {!lesson && mode !== 'ceremony' && hasHall && <details key={mode} className="practice-notes">
      <summary>{L('Записи покровителя', 'The patron’s notes')}</summary><p>{lessonText(mode)}</p>
    </details>}
    {!lesson && <p className="practice-outcome">{mode === 'ceremony'
      ? L('Восстановите печать в молельне. Базовая награда — 18 адренохрома.', 'Restore the chapel seal. Base reward: 18 adrenochrome.')
      : mode === 'portal'
        ? L('Откройте проход в зале. Гость займёт место у статуи.', 'Open a passage in the hall. The guest takes a place at a statue.')
        : L('Соедините осколки зеркальной печати. Гость останется у статуи.', 'Reassemble the mirror seal. The guest stays at a statue.')}
      {mode !== 'ceremony' && <small>{L('Базовая награда — 28 · внимание +14 · новое дело', 'Base reward: 28 · attention +14 · new case')}</small>}
    </p>}
  </div>;
}
