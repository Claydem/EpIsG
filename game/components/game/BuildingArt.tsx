import type { BuildingKind } from '@/lib/game/content';
import { useId } from 'react';
import { ChallengeArt } from './ChallengeArt';
import { MegaprojectArt } from './MegaprojectArt';
import { StarterArt } from './StarterArt';
import { CasinoArt } from './CasinoArt';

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
  level = 1,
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
        <image href={`/art/challenge/icon-${kind}.png`} width="320" height="320" />
      </svg>
    );
  if(['cafe','generator'].includes(kind) && level>1)
    return <ChallengeArt sheet="upgrades-v1.png" index={(kind==='generator'?3:0)+Math.min(3,level)-1} className={`building-art ${className}`}/>;
  if (kind === 'casino') return <CasinoArt className={className}/>;
  if(kind==='quarters') return <svg className={`building-art ${className}`} viewBox="0 0 160 120" aria-hidden="true" focusable="false"><path d="M12 94V29L66 9l81 25v65l-55 15Z" fill="#30293b"/><path d="m12 94 55-24 80 29-55 15Z" fill="#665467"/><path d="M18 32 66 15v55L18 90Z" fill="#493951"/><path d="m67 16 74 24v52L67 70Z" fill="#554258"/>{[0,1,2].map(i=><g key={i} transform={`translate(${i*21} ${i*8})`}><path d="m30 66 29-12 25 9-29 14Z" fill="#ccc1a8"/><path d="m30 66 25 11v12L30 78Z" fill="#46362b"/><path d="m37 69 25-11 17 6-24 10Z" fill="#776186"/></g>)}</svg>;
  if(['lemonade','ringToss','miniGolf','lookout'].includes(kind))return <StarterArt kind={kind} className={className}/>;
  if (['neverland','atlantis','eden'].includes(kind)) return <MegaprojectArt kind={kind} className={className}/>;
  const newKinds = [
    'seawall',
    'pump',
    'weatherStation',
    'pressCenter',
    'newsOffice',
    'beach',
    'stage',
    'museum',
    'sealedEntrance',
  ];
  if (newKinds.includes(kind))
    return (
      <ChallengeArt
        sheet="infrastructure-v1.png"
        index={newKinds.indexOf(kind)}
        className={`building-art ${className}`}
      />
    );
  if (kind === 'statue')
    return (
      <svg className={`building-art ${className}`} viewBox="0 0 512 512" aria-hidden="true" focusable="false">
        <image href={`/art/challenge/effigy-${god}.webp`} width="512" height="512" />
      </svg>
    );
  if (kind === 'airport')
    return (
      <svg
        className={`building-art ${className}`}
        viewBox="0 0 1280 1280"
        aria-hidden="true"
        focusable="false"
      >
        <image
          href={
            kind === 'airport'
              ? '/art/airport-v1.png'
              : '/art/statue-v1.png'
          }
          width="1280"
          height="1280"
        />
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
        href="/art/buildings-v1.png"
        width="1254"
        height="1254"
        clipPath={`url(#${clipId})`}
      />
    </svg>
  );
}
