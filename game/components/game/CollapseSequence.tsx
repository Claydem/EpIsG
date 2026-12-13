'use client';
import { useEffect, useState, useRef } from 'react';
import { EXPOSE, COLLAPSE_SECONDS } from '@/lib/game/collapse-story';
import { getLanguage } from '@/lib/game/i18n';
import { L } from '@/lib/game/campaign';
import { DIFFICULTIES, type Difficulty } from '@/lib/game/difficulty';
import '@/app/collapse.css';

export function CollapseSequence({difficulty,onFinish,onSkip}:{difficulty:Difficulty;onFinish:()=>void;onSkip:()=>void}) {
  const [seconds,setSeconds]=useState(0), [skipped,setSkipped]=useState(false);
  const [initialSkip] = useState(() => onSkip);
  const [reducedMotion] = useState(() => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const dialogRef=useRef<HTMLDialogElement>(null);
  const articleRef=useRef<HTMLElement>(null),buttonRef=useRef<HTMLButtonElement>(null);
  const done=skipped||reducedMotion||seconds>=COLLAPSE_SECONDS,lang=getLanguage(),cfg=DIFFICULTIES[difficulty];
  useEffect(()=>{
    const dialog=dialogRef.current;
    dialog?.showModal();
    return ()=>dialog?.close();
  },[]);
  useEffect(()=>{
    buttonRef.current?.focus();
    if(reducedMotion){initialSkip();return;}
    const start=performance.now(),timer=setInterval(()=>setSeconds(Math.min(COLLAPSE_SECONDS,(performance.now()-start)/1000)),100);
    return ()=>clearInterval(timer);
  },[initialSkip,reducedMotion]);
  useEffect(()=>{if(done)articleRef.current?.focus();},[done]);
  return <dialog ref={dialogRef} className={'collapse-screen '+(done?'reading':'')} aria-label={L('Крах империи','Fall of the empire')} onCancel={e=>e.preventDefault()}>
    {!done?<><div className="collapse-caption"><small>{L('КОНЕЦ ПЕРВОЙ ГЛАВЫ','END OF CHAPTER ONE')}</small><h1>{seconds>=9?L('ОСТАЛОСЬ ТО, С ЧЕГО МЫ НАЧИНАЛИ','BACK WHERE WE STARTED'):seconds<5.4?L('ИМПЕРИЯ РУШИТСЯ','THE EMPIRE FALLS'):L('ТАЙНОЕ СТАНОВИТСЯ ЯВНЫМ','THE SECRET COMES TO LIGHT')}</h1><p>{seconds>=9?L('Намытая суша ушла под воду. Остался только старый берег.','Reclaimed land has sunk. Only the original shore remains.'):seconds<5.4?L('Шторм разрушил насыпи. Море забирает новые районы.','The storm breaches the embankments. The sea reclaims the new districts.'):L('Подземные помещения вскрыты. Архив попал в редакцию.','Underground rooms opened. The archive reaches the press.')}</p></div><button ref={buttonRef} className="collapse-skip" onClick={()=>{onSkip();setSkipped(true);}}>{L('Перейти к расследованию','Read the investigation')}</button></>:
    <article ref={articleRef} tabIndex={-1} className="expose-paper"><header><span>ISLAND DAILY</span><small>{L('ЭКСТРЕННЫЙ ВЫПУСК • АРХИВ РАССЛЕДОВАНИЯ','SPECIAL EDITION • INVESTIGATION ARCHIVE')}</small></header><h1>{EXPOSE.headline[lang]}</h1><p className="expose-deck">{EXPOSE.deck[lang]}</p><div className="expose-columns">{EXPOSE.paragraphs.map((p,i)=><p key={i}>{p[lang]}</p>)}</div><aside><h2>{L('Что осталось вам','What remains in your hands')}</h2><p>{L('Наличные','Cash')}: <b>${cfg.rebuildCash.toLocaleString()}</b> · {L('Унаследованный долг','Inherited debt')}: <b>${cfg.legacyDebt.toLocaleString()}</b> · {L('Доверие','Reputation')}: <b>{cfg.rebuildTrust}/100</b> · {L('Клеймо прошлого','Legacy stigma')}: <b>−{cfg.stigma}</b></p><p>{L('Маленький исходный остров. Ни гостей, ни VIP, ни накопленного адренохрома. Знания и имена ордена сохранены. Развитый остров доступен отдельно в архиве сохранений.', 'The small original island. No guests, VIPs or stored adrenochrome. Your knowledge and Order names remain. The developed island is available separately in the save archive.')}</p><p>{cfg.graceDays} {L('дн. без процентов и обязательных выплат. После — доля прибыли, резерв $2 000 остаётся у вас.', 'days without interest or compulsory payments. Afterwards, creditors take a share of profit, leaving a $2,000 reserve.')}</p></aside><button className="expose-continue" onClick={onFinish}>{L('Принять остров. Начать заново.','Take over the island. Begin again.')}</button></article>}
  </dialog>;
}
