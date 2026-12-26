'use client';
import { L } from '@/lib/game/campaign';
import { DAY_TICKS } from '@/lib/game/challenge-types';
import { useState } from 'react';
import { ArrowLeft, ArrowRight, Globe2 } from '@/lib/icons';
import { DIFFICULTIES, type Difficulty } from '@/lib/game/difficulty';
import type { GameState } from '@/lib/game/simulation';
import type { SaveSlot } from '@/lib/game/storage';
import { t, getLocale, type Language } from '@/lib/game/i18n';
import { localize } from './localize';
import { GraphicsSettings } from './GraphicsSettings';
import { SoundSettings, type SoundSettingsProps } from './SoundSettings';
import type { GraphicsSettings as Graphics } from '@/lib/game/graphics';

export function MainMenu({
  ready,
  error,
  notice,
  loadingPhase,
  language,
  current,
  slots,
  onLanguage,
  onNew,
  onLoad,
  onImport,
  onSlot, onExportSlot, onDeleteSlot, historyLoading, historyError, busy,
  graphics, onGraphics, graphicsStorageError, sound,
}: {
  onSlot: (id: string) => void;
  onExportSlot: (id: string) => void;
  onDeleteSlot: (id: string) => void;
  historyLoading: boolean;
  historyError: string;
  busy: boolean;
  graphics: Graphics;
  sound: SoundSettingsProps;
  onGraphics: (value: Graphics) => void;
  graphicsStorageError: boolean;
  ready: boolean;
  error?: string;
  notice?: string;
  loadingPhase?: string;
  language: Language;
  current: GameState | null;
  slots: SaveSlot[];
  onLanguage: (v: Language) => void;
  onNew: (v: Difficulty) => void;
  onLoad: () => void;
  onImport: () => void;
}) {
  const [page, setPage] = useState<'home' | 'new' | 'saves' | 'graphics' | 'sound'>('home');
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
  const [difficulty, setDifficulty] = useState<Difficulty>('standard');
  const d = DIFFICULTIES[difficulty];
  return localize(
    <section className={`main-menu menu-${page}`} aria-label="Главное меню">
      <div className="menu-content">
        <header className="menu-title">
          <span className="menu-seal" aria-hidden="true">
            {/* eslint-disable-next-line nextjs/no-img-element -- Local Cycles-baked UI crest. */}
            <img src="/art/ui/crest-menu.png" alt="" />
          </span>
          <h1>
            <span>IMMACULATE</span>ISLAND
          </h1>
        </header>
        <h2 className={page === 'home' ? 'sr-only' : ''}>
          {page === 'home'
            ? 'Главное меню'
            : page === 'new'
              ? 'Новый остров'
              : page === 'sound' ? L('Звук', 'Sound') : page === 'graphics' ? L('Настройки графики', 'Graphics settings') : 'Ваши сохранения'}
        </h2>
        {page === 'home' && (
          <div className="menu-actions">
            <button
              className={`menu-choice ${current ? 'menu-primary' : ''}`}
              disabled={!ready || busy || !current}
              onClick={onLoad}
            >
              Продолжить
            </button>
            <button
              className={`menu-choice ${!current ? 'menu-primary' : ''}`}
              disabled={!ready || busy}
              onClick={() => setPage('new')}
            >
              Новая игра
            </button>
            <button
              className="menu-choice"
              disabled={!ready || busy}
              onClick={() => setPage('saves')}
            >
              Загрузить сохранение
            </button>
            <button className="menu-choice" onClick={() => setPage('graphics')}>{L('Настройки графики', 'Graphics settings')}</button>
            <button className="menu-choice" onClick={() => setPage('sound')}>{L('Звук', 'Sound')}</button>
            {!current && (
              <p className="fine-print">
                Начните новый остров или импортируйте сохранение.
              </p>
            )}
          </div>
        )}
        {page === 'graphics' && <GraphicsSettings value={graphics} onChange={onGraphics} storageError={graphicsStorageError}/>}
        {page === 'sound' && <SoundSettings {...sound}/>}
        {page === 'new' && (
          <>
            <div className="difficulty-options">
              {(Object.keys(DIFFICULTIES) as Difficulty[]).map((id) => (
                <button
                  key={id}
                  aria-pressed={id === difficulty}
                  className={id === difficulty ? 'selected' : ''}
                  onClick={() => setDifficulty(id)}
                >
                  {DIFFICULTIES[id].name}
                </button>
              ))}
            </div>
            <p>
              {difficulty === 'relaxed'
                ? L('Тесный стартовый бюджет, но более мягкая погода, меньший долг и больше времени на восстановление.', 'A tight opening budget, with gentler weather, less debt and more time to recover.')
                : difficulty === 'standard'
                  ? L('Резерв почти исчерпан. Развивайте досуг, следите за расходами и готовьтесь к проверкам.', 'Almost no cash reserve. Develop activities, control costs and prepare for investigations.')
                  : L('Самый узкий запас денег, требовательные гости, большой долг и больше расследований. Ошибки стоят дорого.', 'The smallest cash buffer, demanding guests, heavy debt and more investigations. Mistakes are costly.')}
            </p>
            <dl className="difficulty-stats">
              <dt>{L('Обучение · бюджет фонда','Tutorial · foundation budget')}</dt>
              <dd>$1,000,000</dd>
              <dt>{L('После краха · наличные','After the collapse · cash')}</dt>
              <dd>${d.rebuildCash.toLocaleString(getLocale())}</dd>
              <dt>{L('Унаследованный долг','Inherited debt')}</dt><dd>${d.legacyDebt.toLocaleString(getLocale())}</dd>
              <dt>{L('Доверие / клеймо прошлого','Reputation / legacy stigma')}</dt><dd>{d.rebuildTrust} / −{d.stigma}</dd>
              <dt>{L('Кредитные каникулы','Debt grace period')}</dt><dd>{d.graceDays} {L('дн.','days')}</dd>
            </dl>
            <details className="difficulty-details"><summary>{L('Подробные условия', 'Detailed conditions')}</summary>
            <dl className="difficulty-stats">
              <dt>Ежедневные расходы</dt>
              <dd>×{d.upkeep}</dd>
              <dt>Спрос</dt>
              <dd>×{d.demand}</dd>
              <dt>Рост потребностей</dt>
              <dd>×{d.needs}</dd>
              <dt>Штрафы</dt>
              <dd>×{d.fines}</dd>
              <dt>
                {L('Одновременные журналисты', 'Simultaneous reporters')}
              </dt>
              <dd>{d.journalists}</dd>
              <dt>{L('Цена соглашения', 'Deal price')}</dt>
              <dd>×{d.bribePrice}</dd>
              <dt>{L('Сила катаклизмов', 'Disaster severity')}</dt>
              <dd>×{d.disasterSeverity}</dd>
              <dt>{L('Интервал катаклизмов', 'Disaster interval')}</dt>
              <dd>
                ~{d.disasterDays} {L('дн.', 'days')}
              </dd>
              <dt>Ходы в мини-игре</dt>
              <dd>{d.moves}</dd>
            </dl></details>
            <p className="fine-print">
              {L('Эти условия действуют после краха. Обучение одинаково щедрое на всех сложностях. ', 'These conditions apply after the collapse. The tutorial is equally generous on every difficulty. ')}
              Сложность закрепляется за островом. Перед новой игрой текущий
              остров сохраняется отдельной записью.
            </p>
            <button
              className="menu-confirm"
              disabled={!ready || busy}
              onClick={() => onNew(difficulty)}
            >
              Начать новую игру <ArrowRight size={18} />
            </button>
          </>
        )}
        {page === 'saves' && (
          <>
            <p className="fine-print">
              Три автосохранения и двенадцать ручных записей. Сохранения
              хранятся на этом устройстве. {L('Архивы империи хранятся отдельно и не вытесняются новыми записями.', 'Empire archives are kept separately and are never replaced by newer saves.')}
            </p>
            <div className="save-slot-list">
              {current && (
                <button disabled={busy} onClick={onLoad}>
                  <strong>Текущий остров</strong>
                  <small>
                    {DIFFICULTIES[current.difficulty].name} · День{' '}
                    {Math.floor(current.tick / DAY_TICKS) + 1}
                  </small>
                </button>
              )}
              {slots.map((slot) => (
                <section className="save-slot-entry" key={slot.id} aria-label={t(slot.name)}>
                  <button disabled={busy} className="save-slot-load" onClick={() => onSlot(slot.id)}>
                    <strong>{t(slot.name)}{slot.protected && <span className="save-archive-tag">{L('Архив', 'Archive')}</span>}</strong>
                    <small>{new Date(slot.savedAt).toLocaleString(getLocale())} · {DIFFICULTIES[slot.difficulty].name} · {L('День', 'Day')} {slot.day}</small>
                    <small>{L('Построек', 'Buildings')}: {slot.buildings} · ${Math.round(slot.cash).toLocaleString(getLocale())}</small>
                  </button>
                  <div className="save-slot-tools">
                    <button disabled={busy} onClick={() => onExportSlot(slot.id)} aria-label={L('Экспортировать запись', 'Export save') + ': ' + t(slot.name)}>{L('Экспорт', 'Export')}</button>
                    <button disabled={busy} onClick={() => setDeleteConfirm(slot.id)} aria-label={L('Удалить запись', 'Delete save') + ': ' + t(slot.name)}>{L('Удалить', 'Delete')}</button>
                  </div>
                  {deleteConfirm === slot.id && <div className="save-delete-confirm">
                    <p>{slot.protected ? L('Удалить архив империи? Вернуться к этой версии острова без экспортированного файла больше не получится.', 'Delete the empire archive? You will need an exported file to return to this version of the island.') : L('Удалить эту запись? Текущий остров останется на месте.', 'Delete this save? The current island will remain intact.')}</p>
                    <button disabled={busy} onClick={() => {onDeleteSlot(slot.id); setDeleteConfirm(null);}}>{L('Да, удалить запись', 'Yes, delete this save')}</button>
                    <button disabled={busy} onClick={() => setDeleteConfirm(null)}>{L('Отмена', 'Cancel')}</button>
                  </div>}
                </section>
              ))}
              {historyLoading && <output>{L('Читаем историю сохранений…', 'Reading save history…')}</output>}
              {historyError && <p role="alert">{historyError}</p>}
              {!historyLoading && !historyError && !slots.length && !current && <p>Сохранений пока нет.</p>}
            </div>
            <button className="menu-confirm" disabled={busy} onClick={onImport}>
              Импорт файла
            </button>
          </>
        )}
        {page !== 'home' && (
          <button className="menu-back" onClick={() => setPage('home')}>
            <ArrowLeft size={16} />
            Назад в меню
          </button>
        )}
        {busy && <output aria-live="polite">{loadingPhase || L('Работаем с сохранением…', 'Working with the save…')}</output>}
        {notice && <p role="alert">{notice}</p>}
        {error ? (
          <div role="alert">
            <p>{error}</p>
            <button className="menu-confirm" disabled={busy} onClick={() => window.location.reload()}>{L('Обновить страницу', 'Reload page')}</button>
          </div>
        ) : (
          !ready && <output>{L('Читаем сохранения…', 'Reading saves…')}</output>
        )}
      </div>
      <footer className="menu-footer">
        <small>PROTOTYPE 0.1</small>
        <label className="language-control">
          <Globe2 size={16} />
          <span>Язык</span>
          <select
            aria-label="Язык"
            value={language}
            onChange={(e) => onLanguage(e.target.value as Language)}
          >
            <option value="ru">Русский</option>
            <option value="en">English</option>
          </select>
        </label>
      </footer>
    </section>,
  );
}
