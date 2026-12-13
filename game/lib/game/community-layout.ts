import type { Building } from './content';
import { upgradeValue } from './upgrades.ts';

export const roomCapacity = (b: Building) =>
  Math.ceil(
    (b.kind === 'quarters' ? 6 : 2) * (1 + upgradeValue(b, 'capacity')),
  );

/** Shared slots keep upper bunks and resting actors aligned after upgrades. */
export function quartersSlots(count = 6) {
  return Array.from({ length: count }, (_, i) => ({
    x: i % 2 ? 1.12 : -1.12,
    z: -1.2 + (Math.floor(i / 2) % 3) * 1.13,
    lift: Math.floor(i / 6) * 1.15,
  }));
}
