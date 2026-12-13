import type { Simulation } from './simulation.ts';
import { world, elevation, landCells } from './world.ts';
import { upgradeValue } from './upgrades.ts';
import { key } from './content.ts';
export function floodMap(sim: Simulation, waterLevel: number) {
  const s = sim.state,
    profile = s.challenge.world,
    barriers = new Map<string, number>();
  for (const b of s.buildings.filter(
    (b) => b.kind === 'seawall' && (b.damage ?? 0) < 75,
  ))
    barriers.set(
      key(b.x, b.z),
      elevation(world(b.x, profile), world(b.z, profile), profile) +
        1.25 +
        upgradeValue(b, 'resilience') * 3,
    );
  const visited = new Set<string>(),
    queue: [number, number][] = [],
    flooded: { x: number; z: number; depth: number }[] = [];
  const cells=landCells(profile),land=new Set(cells.map(([x,z])=>key(x,z)));
  for(const [x,z] of cells) for(const [nx,nz] of [[x-1,z],[x+1,z],[x,z-1],[x,z+1]])
    if(!land.has(key(nx,nz))&&!visited.has(key(nx,nz))) { queue.push([nx,nz]);visited.add(key(nx,nz)); }
  for (let n = 0; n < queue.length; n++) {
    const [x, z] = queue[n];
    for (const [nx, nz] of [
      [x + 1, z],
      [x - 1, z],
      [x, z + 1],
      [x, z - 1],
    ]) {
      const k = key(nx, nz);
      if (!land.has(k) || visited.has(k))
        continue;
      visited.add(k);
      const height = elevation(
        world(nx, profile),
        world(nz, profile),
        profile,
      );
      if (Math.max(height, barriers.get(k) ?? 0) >= waterLevel) continue;
      queue.push([nx, nz]);
      flooded.push({
          x: nx,
          z: nz,
          depth: Math.round((waterLevel - height) * 100) / 100,
        });
    }
  }
  // Pumps are local. Their power and access are evaluated without calling the flood solver recursively.
  const powered = sim.power().capacity >= sim.power().used;
  if (powered)
    for (const pump of s.buildings.filter(
      (b) => b.kind === 'pump' && sim.connected(b) && (b.damage ?? 0) < 75,
    ))
      for (const cell of flooded) {
        const distance =
          Math.abs(cell.x - pump.x) + Math.abs(cell.z - pump.z);
        if (distance <= 6)
          cell.depth = Math.max(
            0,
            cell.depth -
              (0.25 + upgradeValue(pump, 'capacity')) * (1 - distance / 8),
          );
      }
  return flooded.filter((c) => c.depth > 0.08);
}
