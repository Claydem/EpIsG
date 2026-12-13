// Development fixtures only. Import through the game's normal Save dialog.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { chapterPark } from './fixtures.mjs';
import { parseSave } from '../lib/game/simulation.ts';

const out = fileURLToPath(new URL('../outputs/', import.meta.url));
fs.mkdirSync(out, { recursive: true });
const sim = chapterPark();
assert.equal(sim.state.mission, 7);
const text = JSON.stringify(sim.state, null, 2);
parseSave(text);
fs.writeFileSync(path.join(out, 'qa-chapter.json'), text);
fs.writeFileSync(path.join(out, 'qa-invalid.json'), '{"version":999}');
console.log('Created outputs/qa-chapter.json and outputs/qa-invalid.json');
