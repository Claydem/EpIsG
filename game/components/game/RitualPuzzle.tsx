'use client';
import {useId,useState} from 'react';
import {puzzleSolved,adjacent,type RitualPuzzle as Puzzle} from '@/lib/game/ritual-puzzle';
import {L} from '@/lib/game/campaign';
import { practiceName, type Practice } from './PracticeSelector';
import '@/app/ritual.css';

/** The same precise engraving is cropped into tiles; asymmetric corner cuts disambiguate orientation. */
function Pattern({mode,motif,size}:{mode:Practice;motif:number;size:number}) {
  const horns=motif===1;
  return <g fill="none" stroke="currentColor" strokeWidth="5" strokeLinejoin="bevel">
      <circle cx="400" cy="400" r="330"/><circle cx="400" cy="400" r="300" strokeWidth="2"/>
      <path d={horns?'M180 160L260 330L320 250L400 350L480 250L540 330L620 160L560 450L470 570L400 680L330 570L240 450Z':motif===2?'M400 80L470 300L680 250L530 420L650 610L430 540L400 730L370 540L150 610L270 420L120 250L330 300Z':'M400 120L630 560L170 560ZM170 260L630 260L400 680Z'}/>
      {mode === 'ceremony' && <g>
        <ellipse cx="400" cy="400" rx="170" ry="68" transform="rotate(-28 400 400)"/>
        <path d="M400 272Q474 361 434 414Q429 450 400 467Q329 434 357 374Q385 350 400 272Z"/>
      </g>}
      {mode === 'portal' && <g>
        <ellipse cx="400" cy="400" rx="95" ry="164"/><ellipse cx="400" cy="400" rx="72" ry="137"/>
        <path d="M248 512Q320 470 393 512T552 512M250 536Q320 494 393 536T550 536"/>
      </g>}
      {mode === 'mirror' && <path d="M400 227L522 387L400 568L278 387ZM400 260L493 390L400 526L307 390ZM400 292L463 390L400 481L340 390ZM400 227V292M400 481V568"/>}
      {[0,1,2,3,4,5,6,7].map(i=><path key={i} transform={`rotate(${i*45} 400 400)`} d="M390 55L400 35L416 60M400 85V110M385 100L405 115"/>)}
      {Array.from({length:size*size},(_,i)=>{const u=800/size,x=i%size*u,y=Math.floor(i/size)*u;return <g key={i} opacity=".65" strokeWidth="1.4">
        <path d={`M${x+u*.13} ${y+u*.3}v${-u*.17}h${u*.29}M${x+u*.72} ${y+u*.8}l${u*.1} ${-u*.06}`}/>
        {/* Eight engraved notches encode a unique fragment, even outside the main seal. */}
        {Array.from({length:8},(_,bit)=><path key={bit} d={`M${x+u*(.2+bit*.08)} ${y+u*.87}v${-u*((i+1)&(1<<bit)?.1:.025)}`}/>)}
      </g>;})}
    </g>;
}
function Engraving({id}:{id:string}) {
  return <svg viewBox="0 0 800 800" aria-hidden="true" className="engraving"><use href={`#${id}`}/></svg>;
}
export function RitualPuzzle({mode,p,onMove,onFinish,onCancel}:{mode:Practice;p:Puzzle;onMove:(i:number)=>void;onFinish:()=>void;onCancel:()=>void}) {
  const id=useId(),[preview,setPreview]=useState(false),[zoom,setZoom]=useState(false),[angles,setAngles]=useState(()=>[...p.turns]),solved=puzzleSolved(p),blank=p.tiles.indexOf(p.tiles.length-1);
  const move=(i:number)=>{if(p.kind==='rotate')setAngles(old=>old.map((n,index)=>index===i?n+1:n));onMove(i);};
  const firstMove=p.used===0 && p.kind==='rotate'?p.turns.findIndex(turn=>turn!==0):-1;
  return <section className="ritual-wall">
    <svg width="0" height="0" aria-hidden="true" className="ritual-definition"><defs><g id={id}><Pattern mode={mode} motif={p.motif} size={p.size}/></g></defs></svg>
    <header className="ritual-heading">
      <h3>{practiceName(mode)}</h3>
      <span>{L('Ходы','Moves')} <b>{p.budget-p.used}</b> / {p.budget}</span>
    </header>
    <p>{p.kind==='rotate'?L('Поворачивайте фрагменты по часовой стрелке. Соедините борозны в один знак. Один поворот — один ход. Угловые насечки должны смотреть вверх и влево.','Turn fragments clockwise to join the grooves into one seal. One turn costs one move. Corner cuts must face the upper left.'):L('Сдвигайте соседнюю плитку в пустое место. Восстановите знак; пустая клетка должна остаться справа внизу.','Slide an adjacent tile into the empty space. Restore the seal, leaving the gap in the bottom right.')}</p>
    <div className="ritual-actions"><button className="secondary" onClick={()=>setPreview(!preview)}>{preview?L('Вернуться к стене','Return to the wall'):L('Посмотреть эскиз','View the sketch')}</button><button className="secondary" onClick={()=>setZoom(!zoom)}>{zoom?L('Показать целиком','Fit the wall'):L('Приблизить','Zoom in')}</button></div>
    {firstMove>=0 && <p>{L('Начните с подсвеченного фрагмента: нажмите и посмотрите, как поворачиваются борозны.','Start with the highlighted fragment: click and watch the grooves turn.')}</p>}
    <div className={'ritual-scroll'+(zoom?' zoomed':'')}><div className="ritual-board" style={{gridTemplateColumns:`repeat(${p.size},1fr)`,...(zoom?{width:p.size*72}:{})}}>
      {preview?<div className="ritual-sketch"><Engraving id={id}/></div>:p.tiles.map((tile,i)=>{
        const empty=p.kind==='slide'&&tile===p.tiles.length-1;
        return <button key={i} className={'ritual-tile'+(empty?' empty':'')+(i===firstMove?' first-move':'')} aria-label={L('Фрагмент','Fragment')+' '+(i+1)} disabled={empty||solved||p.used>=p.budget||p.kind==='slide'&&!adjacent(i,blank,p.size)} onClick={()=>move(i)}>
          {!empty&&<span className="ritual-turn" style={{transform:`rotate(${angles[i]*90}deg)`}}><span className="ritual-crop" style={{width:`${p.size*100}%`,height:`${p.size*100}%`,left:`${-(tile%p.size)*100}%`,top:`${-Math.floor(tile/p.size)*100}%`}}><Engraving id={id}/></span></span>}
        </button>;
      })}
    </div></div>
    <output className="ritual-status">{solved?L('Борозны сомкнулись. Печать готова.','The grooves are joined. The seal is ready.'):p.used>=p.budget?L('Ходы закончились. Можно завершить попытку или отступить.','No moves remain. Resolve the attempt or withdraw.'):L('Сверяйтесь с эскизом. Время на острове остановлено.','Use the sketch as a reference. Time on the island is paused.')}</output>
    <footer><button className="text-button" onClick={onCancel}>{L('Отступить','Withdraw')}</button><button className="primary" disabled={!solved&&p.used<p.budget} onClick={onFinish}>{solved?L('Завершить ритуал','Complete ritual'):L('Завершить попытку','Resolve attempt')}</button></footer>
  </section>;
}
