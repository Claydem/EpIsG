'use client';
import { useEffect, useId } from 'react';
import { ArrowLeft, ArrowRight, FileText } from '@/lib/icons';
import { L } from '@/lib/game/campaign';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from '@/components/ui/dialog';
import { BRIEFINGS, type MentorMood } from '@/lib/game/progression';
import { MENTOR_NAME, mentorArt } from '@/lib/game/mentor';
import { localize } from './localize';
import { t, getLocale } from '@/lib/game/i18n';

export function MentorPortrait({
  mood = 'neutral',
  ghost = false,
}: {
  mood?: MentorMood;
  ghost?: boolean;
}) {
  const id = useId(),
    art = mentorArt(mood, ghost);
  return localize(
    <div
      className={`novel-portrait ${ghost ? 'novel-ghost' : ''} ${art?.drawnGhost ? 'novel-ghost-drawn' : ''}`}
      data-mood={mood}
    >
      {art ? (
        // eslint-disable-next-line nextjs/no-img-element -- Local artist-supplied transparent pose, discovered at build time.
        <img
          src={art.src}
          width={960}
          height={1200}
          alt={ghost ? 'Покровитель — призрак' : 'Покровитель'}
        />
      ) : (
        <svg
          viewBox="0 78 280 450"
          aria-label="Покровитель"
          preserveAspectRatio="xMidYMax meet"
        >
          <defs>
            <clipPath id={id}>
              <rect x="0" y="78" width="280" height="450" />
            </clipPath>
          </defs>
          <image
            href="/art/visitors-dwarfs.webp"
            width="1024"
            height="1024"
            clipPath={`url(#${id})`}
          />
        </svg>
      )}
    </div>,
  );
}

export function MentorDialogue({
  capital = 25000,
  open,
  mission,
  script,
  page,
  ghost,
  review,
  onNext,
  onBack,
  onClose,
}: {
  capital?: number;
  open: boolean;
  mission: number;
  script?: (typeof BRIEFINGS)[number];
  page: number;
  ghost: boolean;
  review: boolean;
  onNext: () => void;
  onBack: () => void;
  onClose: () => void;
}) {
  const pages = script ?? BRIEFINGS[mission],
    current = pages[Math.min(page, pages.length - 1)];
  const nextPage = pages[page + 1];
  const nextArt = nextPage && nextPage.speaker !== 'foundation'
    ? mentorArt(nextPage.mood, ghost)?.src : undefined;
  // Warm only the next pose while reading, without loading the set in the menu.
  useEffect(() => {
    if (!open || !nextArt) return;
    const image = new Image();
    image.src = nextArt;
  }, [open, nextArt]);
  const last = page >= pages.length - 1;
  const foundation = current.speaker === 'foundation' || (!script && mission === 7 && page === 0);
  return localize(
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next && review) onClose();
      }}
    >
      <DialogContent className="mentor-stage" showCloseButton={review}>
        <div className="novel-scene-label">
          {foundation ? L('ПОЧТА ФОНДА','FOUNDATION CORRESPONDENCE') : ghost ? 'СВЯЗЬ С ДРУГОЙ СТОРОНОЙ' : 'ЛИЧНОЕ ПОРУЧЕНИЕ'} ·{' '}
          {String(mission + 1).padStart(2, '0')}
        </div>
        {foundation ? <div className="novel-foundation" aria-hidden="true"><FileText strokeWidth={.65}/><span>{L('ПОПЕЧИТЕЛЬСКИЙ СОВЕТ','BOARD OF TRUSTEES')}</span><strong>{L('ЛИЧНО УПРАВЛЯЮЩЕМУ','FOR THE MANAGER ONLY')}</strong></div> : <MentorPortrait mood={current.mood} ghost={ghost} />}
        <section className="novel-textbox">
          <div className="novel-speaker">
            <span className="dot" />
            {foundation ? 'Письмо фонда' : MENTOR_NAME}
            <small>
              {foundation ? L('Срочное уведомление','Urgent notice') : ghost ? 'На связи с той стороны' : 'Частный канал'}
            </small>
          </div>
          <DialogTitle className="novel-title">{current.title}</DialogTitle>
          <DialogDescription className="novel-line">
            {t(current.text).replace(
              /\$25[ ,]000/,
              '$' + capital.toLocaleString(getLocale()),
            )}
          </DialogDescription>
          <footer className="novel-controls">
            <button
              className="novel-back"
              disabled={page === 0}
              onClick={onBack}
            >
              <ArrowLeft size={16} />
              Назад
            </button>
            <span
              className="novel-pages"
              aria-label={`Страница ${page + 1} из ${pages.length}`}
            >
              {pages.map((_, i) => (
                <i key={i} className={i === page ? 'active' : ''} />
              ))}
            </span>
            <button className="novel-next" onClick={onNext}>
              {last
                ? review
                  ? 'Вернуться к острову'
                  : !script && mission === 7
                    ? 'Принять управление'
                    : mission === 0
                      ? 'Принять остров'
                      : 'Приступить'
                : 'Далее'}
              <ArrowRight size={18} />
            </button>
          </footer>
        </section>
      </DialogContent>
    </Dialog>,
  );
}
