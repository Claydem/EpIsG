'use client';
import {
  useEffect,
  useId,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import type { Category } from '@/lib/game/content';
import type { OrderStudy } from '@/lib/game/order';
import type { Practice } from './PracticeSelector';

/**
 * Accessible WCAG 1.4.13 Hover/Focus Popover Card.
 * - Hoverable: 110ms grace timer lets the pointer move seamlessly from trigger onto popover content.
 * - Dismissible: Pressing Escape immediately closes the popover without moving focus.
 * - Non-intrusive: Uses role="tooltip" + aria-describedby; never steals focus from game controls.
 */
export function HudHoverCard({
  trigger,
  content,
  placement = 'bottom',
  align = 'start',
  className = '',
  popoverClassName = '',
  disabled = false,
}: {
  trigger: (props: { 'aria-describedby'?: string }) => ReactNode;
  content: ReactNode;
  placement?: 'bottom' | 'top' | 'left' | 'right';
  align?: 'start' | 'center' | 'end';
  className?: string;
  popoverClassName?: string;
  disabled?: boolean;
}) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const closeTimer = useRef<number | null>(null);

  const clearTimer = () => {
    if (closeTimer.current !== null) {
      window.clearTimeout(closeTimer.current);
      closeTimer.current = null;
    }
  };

  const openNow = () => {
    if (disabled) return;
    clearTimer();
    setOpen(true);
  };

  const scheduleClose = () => {
    clearTimer();
    closeTimer.current = window.setTimeout(() => setOpen(false), 110);
  };

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  useEffect(() => clearTimer, []);

  return (
    <div
      className={`hud-hover-wrap ${className}`}
      onPointerEnter={openNow}
      onPointerLeave={scheduleClose}
      onFocus={openNow}
      onBlur={scheduleClose}
    >
      {trigger({ 'aria-describedby': open ? id : undefined })}
      {open && !disabled && (
        <div
          id={id}
          role="tooltip"
          className={`hud-hover-card place-${placement} align-${align} ${popoverClassName}`}
          onPointerEnter={openNow}
          onPointerLeave={scheduleClose}
        >
          {content}
        </div>
      )}
    </div>
  );
}

/** Crisp 7-day SVG Sparkline for the Budget Hovercard */
export function Sparkline7d({
  points,
}: {
  points: { day: number; net: number }[];
}) {
  const data =
    points.length >= 2
      ? points
      : [
          { day: 1, net: 0 },
          { day: 2, net: points[0]?.net ?? 0 },
        ];
  const min = Math.min(0, ...data.map((d) => d.net));
  const max = Math.max(100, ...data.map((d) => d.net));
  const span = Math.max(1, max - min);
  const w = 196;
  const h = 42;
  const padX = 6;
  const padY = 6;
  const coords = data.map((d, i) => {
    const x = padX + (i / Math.max(1, data.length - 1)) * (w - padX * 2);
    const y = padY + (1 - (d.net - min) / span) * (h - padY * 2);
    return { x, y, net: d.net };
  });
  const zeroY = padY + (1 - (0 - min) / span) * (h - padY * 2);
  const poly = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
  const area = `${coords[0].x.toFixed(1)},${h - 2} ${poly} ${coords[coords.length - 1].x.toFixed(1)},${h - 2}`;
  const last = coords[coords.length - 1];
  const positive = last.net >= 0;
  const stroke = positive ? '#6ad198' : '#e67c73';

  return (
    <svg className="hud-sparkline-svg" viewBox={`0 0 ${w} ${h}`} aria-hidden="true">
      <defs>
        <linearGradient id="sparkFillPos" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#6ad198" stopOpacity="0.32" />
          <stop offset="100%" stopColor="#6ad198" stopOpacity="0.02" />
        </linearGradient>
        <linearGradient id="sparkFillNeg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#e67c73" stopOpacity="0.32" />
          <stop offset="100%" stopColor="#e67c73" stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <line
        x1={padX}
        y1={zeroY}
        x2={w - padX}
        y2={zeroY}
        stroke="rgba(207, 181, 126, 0.25)"
        strokeDasharray="3 3"
        strokeWidth="1"
      />
      <polygon points={area} fill={positive ? 'url(#sparkFillPos)' : 'url(#sparkFillNeg)'} />
      <polyline
        points={poly}
        fill="none"
        stroke={stroke}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {coords.map((c, idx) => (
        <circle
          key={idx}
          cx={c.x}
          cy={c.y}
          r={idx === coords.length - 1 ? 3 : 2}
          fill={c.net >= 0 ? '#8ef0b8' : '#f2958d'}
          stroke="#0c151c"
          strokeWidth="1"
        />
      ))}
    </svg>
  );
}

/**
 * Circular Progress Ring + Cycles Brass Medallion Bezel for KPIs (Economy / Community / Club)
 */
export function CircularDialRing({
  pct,
  tone = 'brass',
  size = 54,
  children,
}: {
  pct: number;
  tone?: 'brass' | 'emerald' | 'crimson' | 'violet' | 'cyan';
  size?: number;
  children?: ReactNode;
}) {
  const clamped = Math.max(0, Math.min(100, pct));
  const r = 22;
  const circ = 2 * Math.PI * r;
  const dash = circ * (1 - clamped / 100);
  const strokeMap = {
    brass: '#dfc17e',
    emerald: '#6ad198',
    crimson: '#e67c73',
    violet: '#b694ea',
    cyan: '#6bc4d6',
  };
  return (
    <div
      className={`brass-kpi-ring tone-${tone}`}
      style={{ width: size, height: size }}
    >
      {/* eslint-disable-next-line nextjs/no-img-element -- Cycles-baked 3D brass bezel */}
      <img
        src="/art/ui/hud-medallion-ring.webp"
        alt=""
        aria-hidden="true"
        className="brass-kpi-bezel"
      />
      <svg className="brass-kpi-arc" viewBox="0 0 54 54" aria-hidden="true">
        <circle
          cx="27"
          cy="27"
          r={r}
          fill="none"
          stroke="rgba(255,255,255,0.09)"
          strokeWidth="3.2"
        />
        <circle
          cx="27"
          cy="27"
          r={r}
          fill="none"
          stroke={strokeMap[tone]}
          strokeWidth="3.2"
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={dash}
          transform="rotate(-90 27 27)"
        />
      </svg>
      <div className="brass-kpi-inner">{children}</div>
    </div>
  );
}

/**
 * Engraved Cult-of-the-Lamb x Civ VI vector sigils for Build Categories
 */
export function CategorySigil({ category }: { category: Category }) {
  switch (category) {
    case 'paths':
      // Nautical anchor & coastal compass wheel
      return (
        <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
          <circle cx="12" cy="5.5" r="2.2" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <path d="M12 7.7v11.8M7.5 11.2h9M5.2 14.2c0 3.6 3 5.8 6.8 5.8s6.8-2.2 6.8-5.8" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          <path d="M4.5 15.5l.8-2.2 2 1.1M19.5 15.5l-.8-2.2-2 1.1" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'services':
      // Crossed fine dining utensils & resort key
      return (
        <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
          <path d="M7 4v6.5c0 1.4 1.1 2.5 2.5 2.5V20M9.5 4v5M12 4v6.5c0 1.4-1.1 2.5-2.5 2.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          <path d="M16.8 4c1.6 1.5 2.2 3.8 1.4 6.5-.4 1.3-1.4 2.1-1.4 3.5V20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
      );
    case 'leisure':
      // Theatrical masks / Ferris crescent & star
      return (
        <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
          <path d="M4.5 6.5c2.4-1.4 5.2-1.4 7.5 0v5.2c0 3.1-1.7 5.6-3.8 6.8-2.1-1.2-3.7-3.7-3.7-6.8V6.5z" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M12 8.2c2.3-1.2 5.1-1.2 7.5 0v4.8c0 2.9-1.7 5.2-3.8 6.3-1.3-.7-2.4-1.9-3.1-3.3" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M6.8 10.2h1.4M9.4 10.2h1.2M6.8 13.4c.9.9 2.2.9 3.1 0" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      );
    case 'nature':
      // Stylized architectural balustrade & Mediterranean cypress leaf
      return (
        <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
          <path d="M12 3.5c-2.6 3.2-4.2 6.8-4.2 10.2 0 2.5 1.8 4.3 4.2 4.3s4.2-1.8 4.2-4.3C16.2 10.3 14.6 6.7 12 3.5z" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M12 7.5v13M9 12.2l3 2.2 3-2.2M7 20.5h10" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );
    case 'cult':
      // Cult of the Lamb x Occult Order: All-seeing eye inscribed in arcane star-hexagram
      return (
        <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
          <polygon points="12,2.8 19.8,17.2 4.2,17.2" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
          <polygon points="12,21.2 4.2,6.8 19.8,6.8" fill="none" stroke="currentColor" strokeWidth="1.15" opacity="0.6" strokeLinejoin="round" />
          <path d="M7.5 12c1.4-2 3-3 4.5-3s3.1 1 4.5 3c-1.4 2-3 3-4.5 3s-3.1-1-4.5-3z" fill="none" stroke="currentColor" strokeWidth="1.45" />
          <circle cx="12" cy="12" r="1.4" fill="currentColor" />
        </svg>
      );
    case 'megaprojects':
      // Grand radiant crown-citadel astrolabe
      return (
        <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
          <circle cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" strokeWidth="1.4" strokeDasharray="2.5 2" />
          <path d="M12 3l2.2 5.4L20 10.5l-4.5 3.6 1.4 5.7L12 16.8 7.1 19.8l1.4-5.7L4 10.5l5.8-2.1L12 3z" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
        </svg>
      );
  }
}

/** Engraved circular sigils for the 3 Secret Club Practices */
export function PracticeSigil({ mode }: { mode: Practice }) {
  if (mode === 'ceremony') {
    // Radiant solar altar seal
    return (
      <svg viewBox="0 0 28 28" className="practice-sigil-svg" aria-hidden="true">
        <circle cx="14" cy="14" r="5" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <circle cx="14" cy="14" r="2" fill="currentColor" />
        {Array.from({ length: 12 }, (_, i) => {
          const a = (i * 30 * Math.PI) / 180;
          const r1 = 7;
          const r2 = i % 2 === 0 ? 12 : 9.8;
          return (
            <line
              key={i}
              x1={14 + Math.cos(a) * r1}
              y1={14 + Math.sin(a) * r1}
              x2={14 + Math.cos(a) * r2}
              y2={14 + Math.sin(a) * r2}
              stroke="currentColor"
              strokeWidth={i % 2 === 0 ? 1.6 : 1.1}
              strokeLinecap="round"
            />
          );
        })}
      </svg>
    );
  }
  if (mode === 'portal') {
    // Swirling abyssal vortex spiral
    return (
      <svg viewBox="0 0 28 28" className="practice-sigil-svg" aria-hidden="true">
        <circle cx="14" cy="14" r="10.5" fill="none" stroke="currentColor" strokeWidth="1.3" strokeDasharray="3 2.5" />
        <path
          d="M14 6.5c4.2 0 7.5 3.3 7.5 7.5s-3.3 7.5-7.5 7.5-6.2-2.6-6.2-6c0-2.8 2.2-5 5-5 2.2 0 4 1.7 4 3.8 0 1.6-1.3 2.8-2.8 2.8-1.2 0-2-.9-2-2"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
        />
      </svg>
    );
  }
  // Mirror labyrinth crystal prism
  return (
    <svg viewBox="0 0 28 28" className="practice-sigil-svg" aria-hidden="true">
      <polygon points="14,3 22,10 19,24 9,24 6,10" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <polygon points="14,6.5 18.5,11.5 16.5,21 11.5,21 9.5,11.5" fill="none" stroke="currentColor" strokeWidth="1.2" opacity="0.7" />
      <line x1="14" y1="3" x2="14" y2="24" stroke="currentColor" strokeWidth="1.2" opacity="0.6" />
      <line x1="6" y1="10" x2="22" y2="10" stroke="currentColor" strokeWidth="1.2" opacity="0.6" />
    </svg>
  );
}

/** Engraved circular sigils for the 3 Order Studies */
export function StudySigil({ study }: { study: OrderStudy }) {
  if (study === 'routine') {
    // Balanced brass scales
    return (
      <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
        <path d="M12 4v15M6 7h12M8.5 19h7" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        <path d="M6 7l-2.5 5.5h5L6 7zM18 7l-2.5 5.5h5L18 7z" fill="none" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" />
      </svg>
    );
  }
  if (study === 'liturgy') {
    // Occult harmonic chalice & radiant star
    return (
      <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
        <circle cx="12" cy="11" r="6.5" fill="none" stroke="currentColor" strokeWidth="1.4" />
        <path d="M12 4.5l1.6 4.9 5.1.1-4.1 3 1.5 4.9-4.1-3-4.1 3 1.5-4.9-4.1-3 5.1-.1z" fill="none" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" />
      </svg>
    );
  }
  // Crescent moon & stars (hospitality / rest)
  return (
    <svg viewBox="0 0 24 24" className="sigil-svg" aria-hidden="true">
      <path d="M16.5 15.8A6.8 6.8 0 0 1 9.2 6.2a7.2 7.2 0 1 0 9.6 9.6c-.7.1-1.5.1-2.3 0z" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <circle cx="16.5" cy="7.5" r="1.2" fill="currentColor" />
      <circle cx="19" cy="11" r="0.9" fill="currentColor" />
    </svg>
  );
}
