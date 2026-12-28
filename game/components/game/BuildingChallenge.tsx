import { roomCapacity } from '@/lib/game/community';
import type { Simulation } from '@/lib/game/simulation';
import { CATALOG, type Building } from '@/lib/game/content';
import { L } from '@/lib/game/campaign';
import { t } from '@/lib/game/i18n';
import {
  canUpgrade,
  upgradePrice,
  upgradeRange,
  upgradeBranches,
  UPGRADE_BRANCHES,
  serviceCapacity, serviceDuration,
} from '@/lib/game/upgrades';
import { GODS } from '@/lib/game/deities';
import type { ActionSoundKind } from '@/lib/game/action-sound';
export function BuildingChallenge({
  sim,
  b,
  act,
  highlight = false,
}: {
  sim: Simulation;
  b: Building;
  act: (fn: () => unknown, sfx?: ActionSoundKind) => void;
  highlight?: boolean;
}) {
  'use no memo';
  const yieldDetails = b.kind === 'statue' ? sim.statueYieldDetails(b.id) : null;
  return (
    <div
      className={`building-challenge ${highlight ? 'tutorial-focus' : ''}`}
    >
      {yieldDetails && <details className="yield-breakdown"><summary>{L('Из чего складывается доход', 'Income breakdown')}</summary>
        <dl><dt>{L('Последователи · базовый доход', 'Followers · base yield')}</dt><dd>{yieldDetails.base}</dd>
          <dt>{L('Роли, лояльность и знания', 'Roles, loyalty and knowledge')}</dt><dd>{yieldDetails.communityBonus >= 0 ? '+' : ''}{Number(yieldDetails.communityBonus.toFixed(2))}</dd>
          <dt>{L('Библиотека и её улучшения', 'Library and its upgrades')}</dt><dd>+{Number(yieldDetails.libraryBonus.toFixed(2))}</dd>
          <dt>{L('Улучшения статуи', 'Statue upgrades')}</dt><dd>+{Number(yieldDetails.statueBonus.toFixed(2))}</dd>
          <dt>{L('За полную ночь служения', 'For a full night of worship')}</dt><dd>{yieldDetails.total}</dd></dl>
        {!yieldDetails.active && <small>{L('Доход приостановлен: статуя не работает.', 'Yield is paused: the statue is not operating.')}</small>}
      </details>}
      {['quarters','library'].includes(b.kind) && <p>{L('Рабочих мест / мест отдыха', 'Work / rest places')}: {roomCapacity(b)} · {L('Занято сейчас', 'Currently occupied')}: {sim.state.order.followers.filter(f=>f.life?.workplaceId===b.id).length}</p>}
      {b.kind === 'entrance'   && sim.challengeUnlocked('weather') && (
        <button
          disabled={
            sim.state.cash <
            CATALOG.sealedEntrance.cost - CATALOG.entrance.cost
          }
          onClick={() => act(() => sim.sealEntrance(b.id), 'stone')}
        >
          {L('Герметизировать вход', 'Seal this entrance')} · $
          {CATALOG.sealedEntrance.cost - CATALOG.entrance.cost}
        </button>
      )}
      {b.kind === 'statue' && (
        <label>
          {L('Божество', 'Deity')}
          <select
            value={b.god ?? 'cthulhu'}
            disabled={sim.statueFollowers(b.id).length > 0}
            onChange={(e) =>
              act(
                () =>
                  sim.setStatueGod(b.id, e.target.value as keyof typeof GODS),
                'seal',
              )
            }
          >
            {Object.entries(GODS).map(([id, name]) => (
              <option key={id} value={id}>
                {t(name)}
              </option>
            ))}
          </select>
        </label>
      )}
      {sim.challengeUnlocked('upgrades') && canUpgrade(b) && (
        <>
          <h4>
            {L('Улучшение за адренохром', 'Upgrade with adrenochrome')} ·{' '}
            {upgradePrice(b)}
          </h4>
          {upgradeBranches(b).map((branch) => {
            const range = upgradeRange(branch, b.level);
            const preview = (gain: number) => ({...b, upgrades: [...(b.upgrades ?? []), {branch, gain, level: b.level + 1}]});
            const lo = preview(range.min), hi = preview(range.max);
            return (
              <button
                key={branch}
                disabled={sim.state.essence < upgradePrice(b)}
                onClick={() => act(() => sim.upgrade(b.id, branch), 'upgrade')}
              >
                <span>{t(UPGRADE_BRANCHES[branch])} +{Math.round(range.min * 100)}–{Math.round(range.max * 100)}%</span>
                {b.kind === 'casino' && branch === 'quality' && <small>{L('Цена посещения', 'Visit fee')}: ${b.price} → ${Math.min(100, Math.ceil(b.price * (1 + range.min)))}–${Math.min(100, Math.ceil(b.price * (1 + range.max)))}</small>}
                {branch === 'capacity' && ['quarters','library'].includes(b.kind) && <small>{L('Места', 'Places')}: {roomCapacity(b)} → {roomCapacity(lo)}–{roomCapacity(hi)}</small>}
                {branch === 'capacity' && CATALOG[b.kind].need && <small>
                  {L('Места', 'Seats')}: {serviceCapacity(b)} → {serviceCapacity(lo)}–{serviceCapacity(hi)}<br/>
                  {L('Обслуживание', 'Service time')}: {serviceDuration(b).toFixed(1)} → {serviceDuration(hi).toFixed(1)}–{serviceDuration(lo).toFixed(1)} {L('с', 's')}
                </small>}
              </button>
            );
          })}
          <small>
            {L(
              'Один положительный результат в указанном диапазоне. Сохраняется навсегда.',
              'One positive gain within the shown range, saved permanently.',
            )}
          </small>
        </>
      )}
      {(b.upgrades ?? []).map((r, i) => (
        <small key={i}>
          {L('Уровень', 'Level')} {r.level}: {t(UPGRADE_BRANCHES[r.branch])}{' '}
          +{Math.round(r.gain * 100)}%
        </small>
      ))}
      {(b.damage ?? 0) > 0 && (
        <>
          <strong>
            {L('Повреждение', 'Damage')}: {Math.round(b.damage ?? 0)}%
          </strong>
          <button
            disabled={(b.repairUntil ?? 0) > sim.state.tick}
            onClick={() => act(() => sim.repair(b.id), 'build')}
          >
            {(b.repairUntil ?? 0) > sim.state.tick
              ? L('Идёт ремонт', 'Repair in progress')
              : L('Ремонт', 'Repair')}{' '}
            · $
            {Math.ceil(
              (b.purchaseCost ?? 500) * (0.1 + (b.damage ?? 0) / 300),
            )}
          </button>
        </>
      )}
    </div>
  );
}
