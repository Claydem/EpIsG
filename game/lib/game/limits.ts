import type { WorldProfile } from './world.ts';
/** Shared by commands and the save validator: legal actions must remain loadable. */
export const buildingLimit = (profile: WorldProfile) => profile === 'legacy' ? 1500 : 6000;
