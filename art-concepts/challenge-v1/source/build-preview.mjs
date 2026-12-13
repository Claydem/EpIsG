import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
const root=path.resolve(import.meta.dirname,'..'),dist=path.join(root,'viewer-dist');
const built=spawnSync(process.execPath,[path.resolve(root,'../../game/node_modules/vite/bin/vite.js'),'build','--config',path.join(root,'vite.config.mjs')],{cwd:root,stdio:'inherit'});
if(built.status!==0)process.exit(built.status??1);
for(const name of ['models','sprites','catalogue.json','README.md','QA.md','VALIDATION.json','prompts.json'])fs.cpSync(path.join(root,name),path.join(dist,name),{recursive:true});
console.log('Portable preview built in viewer-dist. Run node preview-server.mjs.');
