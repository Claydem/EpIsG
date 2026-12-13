import { performance } from 'node:perf_hooks';
import { park, ticks } from './fixtures.mjs';
const sim = park();
// Synthetic capacity fixture, not a claim that boats deliver 200 people at once.
sim.spawn();
ticks(sim, 145);
const first = sim.state.guests[0];
while (sim.state.guests.length < 200)
  sim.state.guests.push({ ...structuredClone(first), id: sim.state.nextId++ });
const initialGuests = sim.state.guests.length;
const sample = [];
for (let i = 0; i < 400; i++) {
  const t = performance.now();
  sim.step();
  sample.push(performance.now() - t);
}
sample.sort((a, b) => a - b);
console.log(
  JSON.stringify(
    {
      environment: 'Node.js ' + process.version,
      initialGuests,
      remainingGuests: sim.state.guests.length,
      buildings: sim.state.buildings.length,
      samples: sample.length,
      p50Ms: sample[Math.floor(sample.length * 0.5)],
      p95Ms: sample[Math.floor(sample.length * 0.95)],
      maxMs: sample.at(-1),
      scope:
        'Synthetic 200-guest fixture; simulation only, not GPU or browser FPS',
    },
    null,
    2,
  ),
);
