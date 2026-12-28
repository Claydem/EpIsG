import type { BuildingKind } from '@/lib/game/content';
import { useId } from 'react';

const order: BuildingKind[] = [
  'pier',
  'path',
  'cafe',
  'toilet',
  'gift',
  'carousel',
  'bungalow',
  'bench',
  'bin',
  'lamp',
  'garden',
  'generator',
  'water',
  'warehouse',
  'staff',
  'entrance',
  'corridor',
  'hall',
  'library',
  'chapel',
];
// ImageGen output is an atlas with hand-composed gutters. UV windows preserve each complete icon.
const rows = [
  [65, 309],
  [375, 268],
  [640, 264],
  [908, 285],
];
const BLENDER_ICONS = new Set<BuildingKind>([
  'pier', 'lemonade', 'cafe', 'gift', 'casino', 'warehouse',
  'house', 'bungalow', 'airport', 'museum', 'garden', 'lamp', 'bench', 'bin',
  'toilet', 'ringToss', 'miniGolf', 'lookout', 'beach', 'carousel', 'stage', 'neverland', 'atlantis', 'eden',
  'generator', 'water', 'staff', 'seawall', 'pump', 'weatherStation', 'pressCenter', 'newsOffice',
  'chapel', 'entrance', 'sealedEntrance', 'hall', 'library', 'quarters',
]);

export function BuildingArt({
  kind,
  className = '',
  god = 'cthulhu',
}: {
  kind: BuildingKind;
  god?: 'cthulhu'|'moloch'|'dagon';
  level?: number;
  className?: string;
}) {
  const clipId = useId();
  if (BLENDER_ICONS.has(kind))
    return (
      <svg className={`building-art ${className}`} viewBox="0 0 320 320" aria-hidden="true" focusable="false">
        <image href={`/art/challenge/icon-${kind}.webp`} width="320" height="320" />
      </svg>
    );
  if (kind === 'statue')
    return (
      <svg className={`building-art ${className}`} viewBox="0 0 512 512" aria-hidden="true" focusable="false">
        <image href={`/art/challenge/effigy-${god}.webp`} width="512" height="512" />
      </svg>
    );
  const index = order.indexOf(kind === 'house' ? 'bungalow' : kind),
    col = index % 5,
    row = Math.floor(index / 5),
    [y, h] = rows[row];
  return (
    <svg
      className={`building-art ${className}`}
      viewBox={`${col * 250.8} ${y} 250.8 ${h}`}
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <clipPath id={clipId}>
          <rect x={col * 250.8} y={y} width={250.8} height={h} />
        </clipPath>
      </defs>
      <image
        href="/art/buildings-v1.webp"
        width="1254"
        height="1254"
        clipPath={`url(#${clipId})`}
      />
    </svg>
  );
}
