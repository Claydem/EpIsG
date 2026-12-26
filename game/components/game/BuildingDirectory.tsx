import { useState } from 'react';
import type { Simulation } from '@/lib/game/simulation';
import { CATALOG } from '@/lib/game/content';
import { L } from '@/lib/game/campaign';
import { t } from '@/lib/game/i18n';
import { daylightAt } from '@/lib/game/daylight';

// Capture a report on opening/refresh, rather than rescanning thousands of buildings every HUD frame.
function report(sim: Simulation) {
  return {clock:daylightAt(sim.state.tick).clock,rows:sim.state.buildings.filter(b=>!['path','corridor'].includes(b.kind)).map(b=>{
    const load=sim.occupancy(b),status=sim.status(b);
    return {id:b.id,kind:b.kind,layer:b.layer,x:b.x,z:b.z,status,damage:Math.round(b.damage??0),
      service:!!CATALOG[b.kind].need,...load,problem:status!=='Работает'||(b.damage??0)>0||load.queue>0};
  })};
}
export function BuildingDirectory({sim,onSelect}:{sim:Simulation;onSelect:(id:number)=>void}) {
  const [snapshot,setSnapshot]=useState(()=>report(sim));
  const [filter,setFilter]=useState<'problems'|'all'>('problems');
  const [search,setSearch]=useState('');
  const [page,setPage]=useState(0);
  const rows=snapshot.rows.filter(b=>(filter==='all'||b.problem)&&`${t(CATALOG[b.kind].name)} ${b.id}`.toLocaleLowerCase().includes(search.toLocaleLowerCase()));
  const max=Math.max(0,Math.ceil(rows.length/25)-1),current=Math.min(page,max);
  return <div className="building-directory">
    <div className="directory-toolbar">
      <label>{L('Показать','Show')}<select value={filter} onChange={e=>{setFilter(e.target.value as 'problems'|'all');setPage(0);}}>
        <option value="problems">{L('Требуют внимания','Need attention')}</option><option value="all">{L('Все постройки','All buildings')}</option>
      </select></label>
      <label>{L('Поиск по названию или номеру','Search by name or number')}<input value={search} onChange={e=>{setSearch(e.target.value);setPage(0);}}/></label>
      <button onClick={()=>setSnapshot(report(sim))}>{L('Обновить','Refresh')}</button>
    </div>
    <p className="fine-print">{L('Сводка на','Report at')} {snapshot.clock} · {L('Найдено','Found')}: {rows.length}. {L('Выберите объект, чтобы показать его на карте и открыть карточку.','Select a building to show it on the map and open its card.')}</p>
    <div className="directory-list">
      {rows.slice(current*25,current*25+25).map(b=><button key={b.id} className={b.problem?'dir-row-problem':''} onClick={()=>onSelect(b.id)}>
        <strong>{t(CATALOG[b.kind].name)} · №{b.id}</strong>
        <span className="dir-loc-badge">{L('На карту','Locate')}</span>
        <span className={b.problem?'dir-status-warn':'dir-status-ok'}>{t(b.status)}{b.damage>0&&` · ${L('Повреждения','Damage')}: ${b.damage}%`}</span>
        {b.service&&<span>{L('Внутри','Inside')}: {b.inside}/{b.capacity} · {L('Очередь','Queue')}: {b.queue}{b.queue>0&&` · ${L('Ожидание до','Waiting up to')}: ${Math.ceil(b.longestWait)} ${L('сек.','sec.')}`}</span>}
        <small>{b.layer==='surface'?L('Поверхность','Surface'):L('Подземелье','Underground')} · {b.x}, {b.z}</small>
      </button>)}
      {!rows.length&&<p>{L('По выбранному фильтру объектов нет.','No buildings match this filter.')}</p>}
    </div>
    {max>0&&<div className="directory-pages"><button disabled={current===0} onClick={()=>setPage(current-1)}>{L('Назад','Previous')}</button><span>{current+1} / {max+1}</span><button disabled={current===max} onClick={()=>setPage(current+1)}>{L('Далее','Next')}</button></div>}
  </div>;
}
