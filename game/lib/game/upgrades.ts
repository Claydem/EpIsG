import { CATALOG, type Building } from './content.ts';
import type { UpgradeBranch } from './challenge-types.ts';
export const UPGRADE_BRANCHES: Record<UpgradeBranch, string> = {
  capacity: 'Пропускная способность',
  quality: 'Качество и доход',
  resilience: 'Стойкость и эффективность',
};
export function upgradeBranches(b: Building): UpgradeBranch[] {
  const branches: UpgradeBranch[] = ['resilience'];
  if (CATALOG[b.kind].need || ['generator', 'pump', 'quarters', 'library'].includes(b.kind))
    branches.unshift('capacity');
  if (CATALOG[b.kind].need || ['statue', 'library', 'quarters'].includes(b.kind))
    branches.unshift('quality');
  return branches;
}
export function canUpgrade(b: Building) {
  return (
    ![
      'path',
      'corridor',
      'house',
      'chapel',
      'bench',
      'bin',
      'lamp',
      'garden',
    ].includes(b.kind) && b.level < 3
  );
}
export function upgradePrice(b: Building) {
  const large =
    CATALOG[b.kind].size >= 3 ||
    ['generator', 'seawall', 'pump', 'statue'].includes(b.kind);
  return (large ? 60 : 30) * (b.level === 1 ? 1 : 3);
}
export function upgradeRange(branch: UpgradeBranch, level: number) {
  const base =
    branch === 'quality' ? 0.12 : branch === 'resilience' ? 0.16 : 0.18;
  return {
    min: base + (level - 1) * 0.02,
    max: base + 0.06 + (level - 1) * 0.02,
  };
}
export function upgradeValue(b: Building, branch: UpgradeBranch) {
  return (b.upgrades ?? [])
    .filter((r) => r.branch === branch)
    .reduce((n, r) => n + r.gain, 0);
}
export const buildingEfficiency = (b: Building) =>
  Math.max(0.25, 1 - (b.damage ?? 0) / 160);
export const serviceCapacity = (b: Building, districtMult = 1) =>
  Math.max(
    1,
    Math.ceil(
      (CATALOG[b.kind].capacity ?? 1) *
        (1 + upgradeValue(b, 'capacity')) *
        districtMult,
    ),
  );
export const serviceDuration = (b: Building) =>
  (CATALOG[b.kind].duration ?? 5) /
  ((1 + upgradeValue(b, 'capacity')) * buildingEfficiency(b));
