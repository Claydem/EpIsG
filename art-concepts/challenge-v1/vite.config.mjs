import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
export default {root,server:{host:'127.0.0.1',port:3001,strictPort:true,fs:{allow:[root,path.resolve(root,'../../game/node_modules')]}},build:{outDir:path.join(root,'viewer-dist'),emptyOutDir:true}};
