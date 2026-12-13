import { parseSave, type GameState } from './simulation.ts';
import { DAY_TICKS } from './challenge-types.ts';
import { isDifficulty, type Difficulty } from './difficulty.ts';
import { SaveSession, SaveSessionError } from './save-session.ts';
export { SaveSessionError } from './save-session.ts';
// QA runs never share slots or history with the player's campaign.
const params = typeof location === 'undefined' ? null : new URLSearchParams(location.search);
const qaRun = (params?.get('run') ?? '').replace(/[^a-zA-Z0-9-]/g, '').slice(0, 32);
const SLOT = process.env.NODE_ENV !== 'production' && params?.get('qa') === '1'
  ? 'qa' + (qaRun ? '-' + qaRun : '') : 'current';
const KEY = 'immaculate-island-save-v1' + (SLOT.startsWith('qa') ? '-' + SLOT : '');
const SLOTS_KEY = KEY + '-slots';
const writer = new SaveSession();
const writes = new Set<Promise<unknown>>();
let releasing: Promise<void> | null = null;
// CLI migrations/tests have no browser tabs. Browser writes always require ownership,
// including the synchronous localStorage fallback used when the page is leaving.
const browserWrites = () => typeof window !== 'undefined';
export const ownsSaveSession = () => writer.owned;
export async function acquireSaveSession() {
  await releasing;
  await writer.acquire('immaculate-island-write:'+SLOT, typeof navigator === 'undefined' ? undefined : navigator.locks);
}
export function releaseSaveSession(): Promise<void> {
  if (releasing) return releasing;
  const task=(async()=>{
    await Promise.allSettled(writes);
    await writer.release();
  })();
  releasing=task;
  void task.finally(()=>{releasing=null;});
  return task;
}
function write<T>(run:()=>Promise<T>): Promise<T> {
  if (browserWrites()) {
    if (releasing) return Promise.reject(new SaveSessionError('inactive'));
    try {writer.assertOwned();} catch(error) {return Promise.reject(error);}
  }
  // Invoke immediately: exit saves must reach localStorage before the first await.
  const operation=run();
  writes.add(operation);
  void operation.then(()=>writes.delete(operation),()=>writes.delete(operation));
  return operation;
}
interface Envelope { savedAt: number; state: string }
let lastSaveTime = 0;
export interface SaveSlot {
  id: string;
  name: string;
  savedAt: number;
  difficulty: Difficulty;
  day: number;
  buildings: number;
  cash: number;
  protected: boolean;
}
interface StoredSlot { id: string; name: string; savedAt: number; state: string; protected?: boolean }
interface SlotRecord extends SaveSlot { key: string; scope: string }
const slotKey = (id: string) => `${SLOT}:${id}`;
function metadata(slot: StoredSlot, state = parseSave(slot.state)): SaveSlot {
  return {id: slot.id, name: slot.name, savedAt: slot.savedAt, difficulty: state.difficulty,
    day: Math.floor(state.tick / DAY_TICKS) + 1, buildings: state.buildings.length,
    cash: state.cash, protected: slot.protected === true};
}
function legacySlots(): StoredSlot[] {
  let raw: unknown;
  try { raw = JSON.parse(localStorage.getItem(SLOTS_KEY) ?? '[]'); } catch { return []; }
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  return raw.flatMap((s: unknown) => {
    if (!s || typeof s !== 'object') return [];
    const slot = s as StoredSlot;
    if (typeof slot.id !== 'string' || !slot.id || typeof slot.name !== 'string' ||
      !Number.isFinite(slot.savedAt) || typeof slot.state !== 'string' || seen.has(slot.id)) return [];
    try { metadata(slot); seen.add(slot.id); return [slot]; } catch { return []; }
  }).sort((a,b) => b.savedAt-a.savedAt);
}
function request<T>(req: IDBRequest<T>): Promise<T> {
  return new Promise((resolve,reject) => {
    const timer=setTimeout(()=>{
      reject(new Error('Хранилище не отвечает. Попробуйте открыть сохранения ещё раз.'));
      try {req.transaction?.abort();} catch { /* Already completed. */ }
    },5000);
    req.onsuccess=()=>{clearTimeout(timer);resolve(req.result);};
    req.onerror=()=>{clearTimeout(timer);reject(req.error ?? new Error('IndexedDB request failed'));};
  });
}
function complete(tx: IDBTransaction): Promise<void> {
  return new Promise((resolve,reject) => {
    const timer=setTimeout(()=>{
      reject(new Error('Хранилище не отвечает. Запись в архив не подтверждена.'));
      try {tx.abort();} catch { /* Already completed. */ }
    },5000);
    tx.oncomplete=()=>{clearTimeout(timer);resolve();};
    tx.onerror=tx.onabort=()=>{clearTimeout(timer);reject(tx.error ?? new Error('IndexedDB transaction aborted'));};
  });
}
function openDB(): Promise<IDBDatabase> {
  return new Promise((resolve,reject) => {
    const req=indexedDB.open('immaculate-island',2);
    let rejected=false;
    const timer=setTimeout(()=>fail(new Error('Хранилище не отвечает. Перезапустите игру или импортируйте сохранение.')),3000);
    const fail=(error: unknown)=>{clearTimeout(timer);rejected=true;reject(error);};
    req.onblocked=()=>fail(new Error('Закройте другие вкладки игры, чтобы обновить хранилище.'));
    req.onupgradeneeded=()=>{
      const db=req.result;
      if(!db.objectStoreNames.contains('saves'))db.createObjectStore('saves');
      if(!db.objectStoreNames.contains('snapshotMeta')) {
        const meta=db.createObjectStore('snapshotMeta',{keyPath:'key'});
        meta.createIndex('scope','scope');
      }
      if(!db.objectStoreNames.contains('snapshotData'))db.createObjectStore('snapshotData');
      if(!db.objectStoreNames.contains('migrations'))db.createObjectStore('migrations');
    };
    req.onsuccess=()=>{
      clearTimeout(timer);
      if(rejected){req.result.close();return;}
      req.result.onversionchange=()=>req.result.close();
      resolve(req.result);
    };
    req.onerror=()=>fail(req.error);
  });
}
/** Data + metadata + migration marker commit together; legacy text remains an untouched recovery copy. */
async function historyDB(): Promise<IDBDatabase> {
  const db=await openDB();
  try {
    const migrated=await request(db.transaction('migrations','readonly').objectStore('migrations').get(SLOT));
    if(!migrated) {
      const old=legacySlots();
      const records=old.map(slot=>({slot,meta:{...metadata(slot),key:slotKey(slot.id),scope:SLOT}}));
      const tx=db.transaction(['snapshotMeta','snapshotData','migrations'],'readwrite');
      const done=complete(tx),meta=tx.objectStore('snapshotMeta'),data=tx.objectStore('snapshotData');
      // Concurrent tabs cannot overwrite a newer record while migrating.
      for(const {slot,meta:record} of records) {
        const existing=meta.get(record.key);
        existing.onsuccess=()=>{if(!existing.result){meta.put(record);data.put(slot.state,record.key);}};
      }
      tx.objectStore('migrations').put({version:2,imported:records.length},SLOT);
      await done;
    }
    return db;
  } catch(error){db.close();throw error;}
}
function isMetadata(value: unknown): value is SlotRecord {
  if(!value||typeof value!=='object')return false;
  const v=value as SlotRecord;
  return v.scope===SLOT&&typeof v.id==='string'&&v.key===slotKey(v.id)&&typeof v.name==='string'&&
    Number.isFinite(v.savedAt)&&isDifficulty(v.difficulty)&&Number.isFinite(v.day)&&
    Number.isFinite(v.cash)&&Number.isFinite(v.buildings)&&typeof v.protected==='boolean';
}
export async function listSaveSlots(): Promise<SaveSlot[]> {
  if(typeof indexedDB==='undefined')return legacySlots().map(s=>metadata(s));
  const db=await historyDB();
  try {
    const rows: unknown[]=await request(db.transaction('snapshotMeta','readonly').objectStore('snapshotMeta').index('scope').getAll(SLOT));
    return rows.filter(isMetadata).map(({key: _key,scope: _scope,...slot})=>slot).sort((a,b)=>b.savedAt-a.savedAt);
  } finally {db.close();}
}
export async function readSaveSlot(id: string): Promise<GameState> {
  let raw: unknown;
  if(typeof indexedDB==='undefined')raw=legacySlots().find(s=>s.id===id)?.state;
  else {
    const db=await historyDB();
    try {raw=await request(db.transaction('snapshotData','readonly').objectStore('snapshotData').get(slotKey(id)));}
    finally {db.close();}
  }
  if(typeof raw!=='string')throw new Error('Запись сохранения недоступна.');
  return parseSave(raw);
}
function retained(slots: SaveSlot[]) {
  let manual=0;
  return slots.sort((a,b)=>b.savedAt-a.savedAt).filter(s=>s.protected||s.id.startsWith('auto-')||++manual<=12);
}
async function storeSnapshot(slot: StoredSlot): Promise<string> {
  const meta=metadata(slot); // Validate and capture the payload before the first await.
  if(typeof indexedDB==='undefined') {
    const old=legacySlots().filter(s=>s.id!==slot.id);
    const keep=new Set(retained([meta,...old.map(s=>metadata(s))]).map(s=>s.id));
    const raw=JSON.stringify([slot,...old].filter(s=>keep.has(s.id)));
    localStorage.setItem(SLOTS_KEY,raw);
    if(localStorage.getItem(SLOTS_KEY)!==raw)throw new Error('Архив не сохранён');
    return slot.id;
  }
  const db=await historyDB();
  try {
    const tx=db.transaction(['snapshotMeta','snapshotData'],'readwrite'),done=complete(tx);
    const metas=tx.objectStore('snapshotMeta'),data=tx.objectStore('snapshotData');
    const previous=metas.index('scope').getAll(SLOT);
    previous.onsuccess=()=>{
      const old=(previous.result as unknown[]).filter(isMetadata).filter(s=>s.id!==slot.id);
      const keep=new Set(retained([meta,...old]).map(s=>s.id));
      metas.put({...meta,key:slotKey(slot.id),scope:SLOT});
      data.put(slot.state,slotKey(slot.id));
      for(const s of old)if(!keep.has(s.id)){metas.delete(s.key);data.delete(s.key);}
    };
    await done;
    if(slot.protected) {
      const raw=await request(db.transaction('snapshotData','readonly').objectStore('snapshotData').get(slotKey(slot.id)));
      if(raw!==slot.state)throw new Error('Архив не прошёл проверку');
      parseSave(raw as string);
    }
    return slot.id;
  } finally {db.close();}
}
export async function snapshotGame(state: GameState,name: string,auto=false): Promise<string> {
  const savedAt=Date.now();
  const id=auto?`auto-${Math.floor(savedAt/20000)%3}`:`manual-${savedAt}-${crypto.randomUUID()}`;
  return write(()=>storeSnapshot({id,name,savedAt,state:JSON.stringify(state)}));
}
/** A caller must await this before starting the collapse or replacing the island. */
export async function archivePeak(state: GameState): Promise<string> {
  const savedAt=Date.now();
  return write(()=>storeSnapshot({id:`peak-${savedAt}-${crypto.randomUUID()}`,name:'Вершина империи',savedAt,protected:true,state:JSON.stringify(state)}));
}
export async function deleteSaveSlot(id: string): Promise<void> {
  return write(async()=>{
  if(typeof indexedDB==='undefined') {
    localStorage.setItem(SLOTS_KEY,JSON.stringify(legacySlots().filter(s=>s.id!==id)));
    return;
  }
  const db=await historyDB();
  try {
    const tx=db.transaction(['snapshotMeta','snapshotData'],'readwrite'),done=complete(tx);
    tx.objectStore('snapshotMeta').delete(slotKey(id));
    tx.objectStore('snapshotData').delete(slotKey(id));
    await done;
  } finally {db.close();}
  });
}
export async function saveGame(state: GameState): Promise<void> {
  return write(async()=>{
  const data: Envelope={savedAt:lastSaveTime=Math.max(Date.now(),lastSaveTime+1),state:JSON.stringify(state)};
  let fallback=false;
  try {localStorage.setItem(KEY,JSON.stringify(data));fallback=true;} catch { /* IndexedDB is independent. */ }
  try {
    const db=await openDB();
    try {
      const tx=db.transaction('saves','readwrite'),done=complete(tx);
      const store=tx.objectStore('saves'), previous=store.get(SLOT);
      previous.onsuccess=()=>{
        if (!previous.result || previous.result.savedAt < data.savedAt) store.put(data,SLOT);
      };
      await done;
    } finally {db.close();}
  } catch(error){if(!fallback)throw error;}
  });
}
export async function loadGame(): Promise<GameState|null> {
  const items: Envelope[]=[];
  try {const raw=localStorage.getItem(KEY);if(raw)items.push(JSON.parse(raw));} catch { /* Try IndexedDB. */ }
  try {
    const db=await openDB();
    try {
      const item=await request<Envelope|undefined>(db.transaction('saves','readonly').objectStore('saves').get(SLOT));
      if(item)items.push(item);
    } finally {db.close();}
  } catch { /* Current device-local copy can still be readable. */ }
  const ordered=items.filter(v=>v&&Number.isFinite(v.savedAt)&&typeof v.state==='string').sort((a,b)=>b.savedAt-a.savedAt);
  for(const item of ordered) {
    try {
      const parsed=parseSave(item.state);
      try {
        if(JSON.parse(item.state).version===1&&!localStorage.getItem(KEY+'-original-v1'))localStorage.setItem(KEY+'-original-v1',item.state);
      } catch { /* A full backup store must not invalidate an otherwise readable island. */ }
      return parsed;
    } catch { /* Try the other current copy, then snapshots. */ }
  }
  const slots=await listSaveSlots();
  for(const slot of slots) {
    try {return await readSaveSlot(slot.id);} catch { /* Continue past a damaged snapshot. */ }
  }
  if(ordered.length||slots.length)throw new Error('Нет читаемого сохранения');
  return null;
}
