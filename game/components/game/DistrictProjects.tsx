import type { Simulation } from '@/lib/game/simulation';
import { L } from '@/lib/game/campaign';
import { startDistrict, pauseDistrict, cancelDistrict, districtStage } from '@/lib/game/district-projects';
import { t } from '@/lib/game/i18n';

export function DistrictProjects({sim,act}:{sim:Simulation;act:(action:()=>unknown)=>void}) {
  const campaign=sim.state.challenge.campaign,project=campaign.project;
  const cash=(n:number)=>'$'+Math.round(n).toLocaleString();
  return <div className="district-contracts">
    <strong>{L('Готовые районы','Completed districts')}: {campaign.districts.length}/3</strong>
    {!project && campaign.districts.length<3 && <div className="campaign-projects">
      {[0,1,2].map(id=><button key={id} disabled={!!project||campaign.districts.includes(id)} onClick={()=>act(()=>startDistrict(sim,id)||L('Не удалось спланировать район. Проверьте свободные площадки.','Unable to plan a district. Check the available sites.'))}>
        {campaign.districts.includes(id)?'✓ ':''}{L('Проект района','District project')} {id+1}
      </button>)}
    </div>}
    {project && <div className="district-progress" aria-live="polite">
      <strong>{L('Район','District')} {project.id+1} · {Math.round(project.cursor/project.actions.length*100)}%</strong>
      <span>{project.paused?L('Работы приостановлены · ','Work paused · '):''}{t(districtStage(project))}</span>
      <progress aria-label={L('Готовность района','District completion')} value={project.cursor} max={project.actions.length}/>
      <small>{L('Потрачено','Spent')}: {cash(project.spent)} · {L('Смета ≈','Estimate ≈')} {cash(project.estimate)}</small>
      {project.issue && <p>{project.issue==='funds'?L('Нужны деньги на следующий этап. Пополните кассу и продолжите работы.','The next stage needs more cash. Replenish the balance and resume work.'):L('Площадка занята или недоступна. Освободите её либо остановите проект и закажите новый план.','A site is occupied or inaccessible. Clear it, or stop the project and commission a new plan.')}</p>}
      <div className="campaign-projects">
        <button onClick={()=>act(()=>pauseDistrict(sim))}>{project.paused?L('Продолжить работы','Resume work'):L('Приостановить','Pause work')}</button>
        <button onClick={()=>act(()=>cancelDistrict(sim))}>{L('Остановить проект','Stop project')}</button>
      </div>
      <small>{L('Строительство идёт вместе со временем. При остановке всё построенное остаётся; следующие этапы не оплачиваются.','Construction follows the clock. Stopping keeps completed work; future stages are not charged.')}</small>
    </div>}
  </div>;
}
