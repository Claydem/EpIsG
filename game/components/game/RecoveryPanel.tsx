import type { Simulation } from '@/lib/game/simulation';
import { L } from '@/lib/game/campaign';
import { getLocale } from '@/lib/game/i18n';
import { repayLegacyDebt } from '@/lib/game/recovery';
import '@/app/collapse.css';

export function RecoveryPanel({sim,act}:{sim:Simulation;act:(fn:()=>unknown)=>void}) {
  'use no memo';
  const s=sim.state,r=s.challenge.recovery,cfg=sim.settings;
  if(!r.initialDebt) return null;
  const cash=(n:number)=>'$'+Math.round(n).toLocaleString(getLocale());
  return <section className="recovery-panel"><h3>{L('Наследство империи','The empire’s legacy')}</h3><dl>
    <dt>{L('Наличные / долг','Cash / debt')}</dt><dd>{cash(s.cash)} / {cash(r.debt)}</dd>
    <dt>{L('Наличные минус долг','Cash less debt')}</dt><dd className={s.cash<r.debt?'negative':'positive'}>{cash(s.cash-r.debt)}</dd>
    <dt>{L('Клеймо прошлого · штраф престижа','Legacy stigma · prestige penalty')}</dt><dd>−{r.stigma}</dd>
    <dt>{L('Уже погашено / начислено процентов','Repaid / interest accrued')}</dt><dd>{cash(r.paid)} / {cash(r.interest)}</dd>
  </dl><p>{sim.day<=r.graceUntilDay?L(`Кредитные каникулы до конца дня ${r.graceUntilDay}. Проценты и обязательные выплаты пока не начисляются.`,`Debt grace period ends after day ${r.graceUntilDay}. No interest or compulsory payments yet.`):L(`${Math.round(cfg.debtShare*100)}% положительного результата за день идёт в погашение; резерв $2 000 сохраняется. Процент на остаток: ${(cfg.debtInterest*100).toFixed(1)}% в день.`,`${Math.round(cfg.debtShare*100)}% of the daily surplus repays debt; a $2,000 reserve is retained. Interest on the balance: ${(cfg.debtInterest*100).toFixed(1)}% per day.`)}</p>
  <p>{L('Прибыльный день и минимум три отзыва со средней оценкой 60 снимают 2 пункта клейма; оценка 80 — 4 пункта.', 'A profitable day with at least three reviews averaging 60 removes 2 stigma points; an average of 80 removes 4.')}</p>
  <p>{L('Однократный экстренный заём доступен при кассе ниже нуля: $6 000 добавятся и к наличным, и к долгу. Повторно занять нельзя.', 'A one-time emergency loan is available when cash is below zero: $6,000 is added to both cash and debt. It cannot be taken again.')}</p>
  <button disabled={r.debt<=0||s.cash<Math.min(1000,r.debt)} onClick={()=>act(()=>repayLegacyDebt(sim,1000))}>{L('Погасить','Repay')} {cash(Math.min(1000,r.debt))}</button>
  <button disabled={r.debt<=0||s.cash<r.debt} onClick={()=>act(()=>repayLegacyDebt(sim,r.debt))}>{L('Закрыть долг','Clear the debt')}</button></section>;
}
