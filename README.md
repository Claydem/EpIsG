# EpIsl

Island management game built with Babylon.js, React, and Vinext.

## Run locally

Requires Node.js 22.13 or newer and npm.

```bash
cd game
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open http://localhost:3000/. For isolated development saves, use
http://localhost:3000/?qa=1.

## Project structure

- `game/` — playable game, source code, production art, automated tests, and implementation reports.
- `art-concepts/challenge-v1/` — source models, sprites, asset-generation scripts, and art viewer.
- `docs/` — original design, architecture, and roadmap.
- `.agents/skills/` — 11 project-local Scenario art-production skills; selection, setup requirements, and Babylon.js integration notes: [docs/SCENARIO_SKILLS.md](docs/SCENARIO_SKILLS.md).
- `CONTINUE_HERE.md` — current handoff and pointers for continuing development.
- `game/docs/CHALLENGE_IMPLEMENTATION.md` — detailed report on the implemented challenge systems.

## Checks

```bash
cd game
npm test
npm run typecheck
npm run build
```

Dependencies, generated builds, caches, local logs, and local environment files
are excluded from Git. Game saves live in the browser and are not included in
this source backup; keep exports of important saves separately.
