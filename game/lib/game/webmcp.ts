import { CATALOG, type BuildingKind, type Layer } from './content.ts';
import type { Simulation } from './simulation.ts';
import { suggestedCell } from './progression.ts';
import { MAX_COORD } from './world.ts';
interface Tool {
  name: string;
  title: string;
  description: string;
  inputSchema: object;
  annotations: { readOnlyHint: boolean; untrustedContentHint: boolean };
  execute(input: unknown): unknown;
}
interface ModelContext {
  registerTool(
    tool: Tool,
    options: { signal: AbortSignal },
  ): void | Promise<void>;
}
export function registerIslandTools(
  get: () => Simulation,
  onChange: () => void,
) {
  const context = (document as Document & { modelContext?: ModelContext })
    .modelContext;
  if (!context?.registerTool) return () => {};
  const lifecycle = new AbortController();
  const tools: Tool[] = [
    {
      name: 'get_island_state',
      title: 'Read island state',
      description:
        'Read current island economy, buildings, road coordinates, building catalogue and current objective. Coordinates are grid cells; read mapSize for the current island.',
      inputSchema: {
        type: 'object',
        properties: {},
        additionalProperties: false,
      },
      annotations: { readOnlyHint: true, untrustedContentHint: false },
      execute() {
        const sim = get(),
          s = sim.state;
        return {
          day: sim.day,
          mapSize: sim.size,
          geography: s.challenge.world,
          dungeon: s.challenge.dungeon,
          cash: s.cash,
          essence: s.essence,
          open: sim.isOpen(),
          admissions: sim.admissionsStatus(),
          schedule: '08:00–20:00 automatic',
          mission: s.mission,
          guests: s.guests.length,
          buildings: s.buildings.map((b) => ({
            id: b.id,
            kind: b.kind,
            x: b.x,
            z: b.z,
            layer: b.layer,
            rotation: b.rotation,
            level: b.level,
            status: sim.status(b),
          })),
          catalogue: Object.values(CATALOG)
            .filter((d) => d.cost > 0)
            .map((d) => ({
              id: d.id,
              name: d.name,
              cost: d.cost,
              size: d.size,
              layer: d.layer ?? 'surface',
              essenceCost: d.essenceCost ?? 0,
            })),
          suggestedPier: suggestedCell(sim,'pier'),
        };
      },
    },
    {
      name: 'build_island_structure',
      title: 'Build a structure',
      description:
        'Purchase and place one structure in this game. Uses the same budget, collision, territory and layer checks as the visible build tool. An invalid placement has no side effects.',
      inputSchema: {
        type: 'object',
        properties: {
          kind: {
            type: 'string',
            enum: Object.values(CATALOG)
              .filter((d) => d.cost > 0)
              .map((d) => d.id),
          },
          x: { type: 'integer', minimum: -MAX_COORD, maximum: MAX_COORD },
          z: { type: 'integer', minimum: -MAX_COORD, maximum: MAX_COORD },
          layer: { type: 'string', enum: ['surface', 'underground'] },
        },
        required: ['kind', 'x', 'z', 'layer'],
        additionalProperties: false,
      },
      annotations: { readOnlyHint: false, untrustedContentHint: false },
      async execute(input) {
        const v = input as Record<string, unknown>;
        if (
          !v ||
          typeof v.kind !== 'string' ||
          !Object.keys(CATALOG).includes(v.kind) ||
          !Number.isInteger(v.x) ||
          !Number.isInteger(v.z) ||
          !['surface', 'underground'].includes(String(v.layer))
        )
          return { ok: false, error: 'Invalid building input' };
        const result = get().build(
          v.kind as BuildingKind,
          v.x as number,
          v.z as number,
          v.layer as Layer,
        );
        onChange();
        await new Promise<void>((r) => requestAnimationFrame(() => r()));
        return { ...result, cash: get().state.cash };
      },
    },

  ];
  for (const tool of tools)
    try {
      void Promise.resolve(
        context.registerTool(tool, { signal: lifecycle.signal }),
      ).catch(() => {});
    } catch {
      /* Optional browser capability. */
    }
  return () => lifecycle.abort();
}
