import atlas from '@/lib/game/challenge-atlas.json';
import { useId } from 'react';
export function ChallengeArt({
  sheet,
  index,
  className = '',
}: {
  sheet: keyof typeof atlas;
  index: number;
  className?: string;
}) {
  const id = useId(),
    a = atlas[sheet],
    cell = a.cells[index];
  if (!cell) return null;
  const [x, y, w, h] = cell.rect;
  return (
    <svg
      className={`challenge-art ${className}`}
      viewBox={`${x} ${y} ${w} ${h}`}
      aria-hidden="true"
    >
      <defs>
        <clipPath id={id}>
          <rect x={x} y={y} width={w} height={h} />
        </clipPath>
      </defs>
      <image
        href={'/art/challenge/' + sheet}
        width={a.width}
        height={a.height}
        clipPath={`url(#${id})`}
      />
    </svg>
  );
}
