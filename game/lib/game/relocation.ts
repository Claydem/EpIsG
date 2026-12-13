import { CATALOG, key } from './content.ts';
import type { Simulation, Point } from './simulation.ts';
import { L } from './campaign.ts';

export function relocationIssue(sim: Simulation, id: number): string | null {
  const b = sim.state.buildings.find(item => item.id === id);
  if (!b) return 'Объект не найден';
  if (sim.state.transport.boats.some(trip => trip.pierId === id) || sim.state.transport.flights.some(trip => trip.airportId === id))
    return L('Дождитесь завершения рейса, прежде чем перемещать или поворачивать терминал.', 'Wait for the current trip to finish before moving or rotating its terminal.');
  return null;
}

/** Relocation is an edit, never a sale and repurchase. IDs, visitors, upgrades and accounts survive. */
export function relocateBuilding(sim: Simulation, id: number, x: number, z: number, rotation: number): string | null {
  if (!Number.isInteger(rotation) || rotation < 0 || rotation > 3) return L('Некорректный поворот.', 'Invalid rotation.');
  const b = sim.state.buildings.find(item => item.id === id);
  if (!b) return 'Объект не найден';
  const busy = relocationIssue(sim,id);
  if (busy) return busy;
  const moved = x !== b.x || z !== b.z;
  if (!moved) { b.rotation = rotation; sim.state.revision++; return null; }
  const error = sim.validateRelocation(id, x, z);
  if (error) return error;
  const old = {x:b.x,z:b.z,rotation:b.rotation}, revision=sim.state.revision;
  b.x=x; b.z=z; b.rotation=rotation; sim.state.revision++;
  // Reject inaccessible occupied facilities before touching any guest or account.
  const port = b.layer === 'surface' ? sim.nearestPort(b,[x,z]) : undefined;
  const net = b.layer === 'surface' ? sim.network('surface') : new Set<string>();
  if (b.layer === 'surface' && ((CATALOG[b.kind].need || b.kind === 'pier') && !port || sim.state.guests.length > 0 && !net.size)) {
    Object.assign(b,old); sim.state.revision=revision;
    return L('Оставьте свободный подход к зданию от причала.', 'Leave a clear route from the pier to the building.');
  }
  if (b.layer === 'surface') {
    let cells: Point[] | undefined;
    const nearest = (x:number,z:number) => {
      cells ??= [...net].map(p=>p.split(',').map(Number) as Point);
      let best: Point | undefined, distance=Infinity;
      for(const p of cells){const d=(p[0]-x)**2+(p[1]-z)**2;if(d<distance){best=p;distance=d;}}
      return best;
    };
    for (const g of sim.state.guests) {
      if (g.target === id && (g.status === 'service' || g.status === 'queue') && port) {
        [g.x,g.z]=port; g.route=[]; continue; // Keep paid service time and queue priority intact.
      }
      if (!net.has(key(Math.round(g.x),Math.round(g.z))) && g.status !== 'arriving') {
        const safe=nearest(g.x,g.z);if(safe)[g.x,g.z]=safe;
      }
      if (g.status === 'leaving') { sim.leave(g); continue; }
      if (g.status === 'walking') {
        const target=sim.state.buildings.find(item=>item.id===g.target), destination=target&&sim.nearestPort(target,[g.x,g.z]);
        if(destination)g.route=sim.paths([g.x,g.z],destination);
        else {g.target=null;g.route=[];g.status='idle';g.timer=0;}
      } else if(g.route.length) g.route=sim.paths([g.x,g.z],g.route[g.route.length-1]);
    }
  }
  return null;
}
