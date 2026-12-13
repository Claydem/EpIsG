import type { Simulation } from './simulation.ts';
import type { BuildingKind } from './content.ts';
import { L } from './campaign.ts';
import { expansionUnits } from './world.ts';

export const MEGAPROJECTS = ['neverland', 'atlantis', 'eden'] as const;
export const isMegaproject = (kind: BuildingKind) => (MEGAPROJECTS as readonly string[]).includes(kind);
export function megaprojectRestriction(sim: Simulation, kind: BuildingKind): string | null {
  if (!isMegaproject(kind)) return null;
  if (sim.state.buildings.some(b => b.kind === kind))
    return L('Такой мегапроект уже построен.', 'This megaproject has already been built.');
  if (['rebuild', 'endless'].includes(sim.state.challenge.campaign.phase) && (sim.state.trust < 55 || expansionUnits(sim.worldProfile,sim.state.sectors) < 3))
    return L('Мегапроект требует доверия 55 и 48 намытых клеток.', 'Megaprojects require reputation 55 and 48 reclaimed cells.');
  return null;
}
export function megaprojectPrestige(sim: Simulation) {
  return (sim.operational('neverland') ? 35 : 0) + (sim.operational('atlantis') ? 24 : 0) + (sim.operational('eden') ? 18 : 0);
}
