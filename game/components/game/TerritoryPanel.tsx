/* eslint-disable react/react-compiler -- Mutable simulation, refreshed after commands. */
import { useRef, useState } from 'react';
import { isLand, world, isTileWorld, worldSize, MAX_COORD } from '@/lib/game/world';
import { reclamationPrice, reclamationPlan, RECLAMATION_SIZES, roomPrice } from '@/lib/game/expansion';
import { ChartPan } from '@/lib/game/chart-pan';
import { L } from '@/lib/game/campaign';
import type { Simulation } from '@/lib/game/simulation';

export function TerritoryPanel({sim,act,onMap,onRoom,layer}:{sim:Simulation;act:(fn:()=>unknown)=>void;onMap:(size:number)=>void;onRoom:(id:number)=>void;layer:'surface'|'underground'}) {
  'use no memo';
  const origin=worldSize(sim.worldProfile)/2;
  const [center,setCenter]=useState<[number,number]>([origin,origin]);
  const [size,setSize]=useState(2),[hover,setHover]=useState<[number,number]|null>(null),[dragging,setDragging]=useState(false);
  const pan=useRef(new ChartPan());
  const p=sim.worldProfile,d=sim.state.challenge.dungeon;
  const setChartCenter=(c:[number,number])=>setCenter(c.map(v=>Math.max(-MAX_COORD+24,Math.min(MAX_COORD-24,v))) as [number,number]);
  if(layer==='underground') return <>
    <p>{L('Каждая новая комната — отдельный участок 16 × 16 с подъёмником. Выберите свободное место для постройки. Комнаты работают одновременно; переключение меняет только вид.','Each new chamber is a separate 16 × 16 plot with a lift. Choose an open site for a facility. All chambers operate simultaneously; switching only changes the view.')}</p>
    <div className="chamber-list"><button onClick={()=>onRoom(0)}>{L('Главное подземелье','Main dungeon')}</button>{d.rooms.map(r=><button key={r.id} onClick={()=>onRoom(r.id)}>{L('Комната','Chamber')} {r.id} · 16 × 16</button>)}</div>
    <button className="primary full" disabled={sim.state.cash<roomPrice(d.rooms.length)} onClick={()=>act(()=>{const ok=sim.buyRoom();if(ok)onRoom(d.active);return ok;})}>{L('Купить комнату','Buy chamber')} · ${roomPrice(d.rooms.length).toLocaleString()}</button>
  </>;
  const cells=Array.from({length:31*31},(_,i)=>[center[0]+i%31-15,center[1]+Math.floor(i/31)-15]);
  const quote=hover?reclamationPlan(sim,...hover,size):null;
  const preview=new Set(quote?.cells.map(c=>c.join(',')));
  const landAt=(x:number,z:number)=>isLand(world(x,p),world(z,p),0,p);
  return <div className="territory-layout"><aside className="territory-options">
    <p>{L('Выберите размер и нажмите на участок у берега. Оплачивается только вода: старая суша бесплатна. Пляж остаётся по краю, внутри растёт зелень. Зажмите ЛКМ и перетяните карту в любую сторону.','Choose a size and click a coastal plot. Only water is charged; existing land is free. Beach stays at the edge, with greenery inland. Hold the left mouse button and drag the map in any direction.')}</p>
    <div className="reclaim-sizes" aria-label={L('Размер участка','Plot size')}>{RECLAMATION_SIZES.map(n=><button key={n} aria-pressed={size===n} onClick={()=>setSize(n)}>{n} × {n}<small>{L('до','up to')} {n*n} {L('клеток','cells')}</small></button>)}</div>
    <button className="primary full" onClick={()=>onMap(size)}>{L('Выбирать участок прямо на острове','Select a plot directly on the island')} · {size} × {size}</button>
    <p className="fine-print">{L('Зелёный — суша · Песочный — берег · Синий — вода','Green — inland · Sand — beach · Blue — water')}<br/>{L('Куплено клеток','Cells purchased')}: {isTileWorld(p)?p.cells.length:0} · {L('Цена следующей клетки','Next cell price')}: ${reclamationPrice(sim)}</p>
    </aside><section className="territory-map">
    <div className="chart-navigation"><span>{L('Центр карты','Map center')}: {center.join(' : ')}</span><button onClick={()=>{setCenter([origin,origin]);setHover(null);}}>{L('К острову','Center on island')}</button></div>
    {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-to-interactive-role -- This keyboard-operable ARIA grid uses native table rows and cells. */}
    <table className={`cell-chart ${dragging?'dragging':''}`} role="grid" tabIndex={0} data-testid="territory-chart" aria-label={L('Карта покупки участков — перетягивайте мышкой или используйте стрелки клавиатуры','Plot purchase map — drag to pan or use the keyboard arrows')}
      onPointerDown={e=>{if(e.button!==0)return;pan.current.begin(e.pointerId,e.clientX,e.clientY,center,e.currentTarget.getBoundingClientRect().width);e.currentTarget.setPointerCapture(e.pointerId);}}
      onPointerMove={e=>{
        const next=pan.current.move(e.pointerId,e.clientX,e.clientY);
        if(next){setChartCenter(next);setDragging(true);setHover(null);return;}
        const rect=e.currentTarget.getBoundingClientRect(),x=Math.floor((e.clientX-rect.left)/rect.width*31),z=Math.floor((e.clientY-rect.top)/rect.height*31);
        if(x>=0&&x<31&&z>=0&&z<31){const cell:[number,number]=[center[0]+x-15,center[1]+z-15];if(!hover||hover[0]!==cell[0]||hover[1]!==cell[1])setHover(cell);}
      }}
      onPointerUp={e=>{
        if(e.button!==0||!pan.current.active)return;
        const next=pan.current.move(e.pointerId,e.clientX,e.clientY);if(next)setChartCenter(next);
        if(!pan.current.moved){const rect=e.currentTarget.getBoundingClientRect(),x=Math.floor((e.clientX-rect.left)/rect.width*31),z=Math.floor((e.clientY-rect.top)/rect.height*31);if(x>=0&&x<31&&z>=0&&z<31)act(()=>sim.reclaimArea(center[0]+x-15,center[1]+z-15,size));}
        pan.current.end();setDragging(false);if(e.currentTarget.hasPointerCapture(e.pointerId))e.currentTarget.releasePointerCapture(e.pointerId);
      }}
      onPointerCancel={()=>{pan.current.cancel();setDragging(false);setHover(null);}}
      onLostPointerCapture={()=>{if(pan.current.active){pan.current.cancel();setDragging(false);}}}
      onPointerLeave={()=>{if(!pan.current.active)setHover(null);}}
      onClickCapture={e=>{if(e.detail!==0){e.preventDefault();e.stopPropagation();}}}
      onKeyDown={e=>{const delta:Record<string,[number,number]>={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};if(delta[e.key]){e.preventDefault();const next:[number,number]=[center[0]+delta[e.key][0],center[1]+delta[e.key][1]];setChartCenter(next);setHover(next);e.currentTarget.focus();}else if(e.key==='Enter'&&e.target===e.currentTarget){e.preventDefault();act(()=>sim.reclaimArea(...center,size));}}}
    ><tbody className="chart-body">{Array.from({length:31},(_,i)=><tr className="chart-row" key={i}>{cells.slice(i*31,i*31+31).map(([x,z])=>{
      const land=landAt(x,z),coastal=land&&[[x-1,z],[x+1,z],[x,z-1],[x,z+1]].some(([a,b])=>!landAt(a,b));
      const available=!land&&[[x-1,z],[x+1,z],[x,z-1],[x,z+1]].some(([a,b])=>landAt(a,b));
      const built=sim.state.buildings.some(b=>b.layer==='surface'&&b.x===x&&b.z===z),selected=preview.has(`${x},${z}`);
      return <td className="chart-cell" key={`${x},${z}`}><button tabIndex={-1} className={`${land?(built?'built':coastal?'beach':'land'):available?'available':'water'}${selected?(quote?.issue?' preview invalid':' preview'):''}`}
        title={`${x}, ${z} · ${land?L('Суша','Land'):L('Вода','Water')}`} aria-label={`${L('Намыть участок','Reclaim plot')} ${size}×${size}: ${x}, ${z}`}
        onFocus={()=>setHover([x,z])}
        onClick={e=>{if(e.detail===0)act(()=>sim.reclaimArea(x,z,size));}}/></td>;
    })}</tr>)}</tbody></table>
    <div className={`reclaim-quote ${quote?.issue?'invalid':''}`} aria-live="polite">{quote?<>{quote.issue??`${L('Новых клеток','New cells')}: ${quote.cells.length} · $${quote.cost.toLocaleString()}`}</>:L('Наведите на участок, чтобы увидеть границы и полную цену.','Point to a plot to see its outline and total price.')}</div>
    </section></div>;
}
