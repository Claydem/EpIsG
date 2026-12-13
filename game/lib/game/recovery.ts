import type { Simulation } from './simulation.ts';
import { districtBonuses } from './districts.ts';

/** Inherited liabilities are separate from spendable cash and ordinary tax bills. */
export function repayLegacyDebt(sim: Simulation, amount: number): boolean {
  const s = sim.state, r = s.challenge.recovery;
  if (!Number.isFinite(amount) || amount <= 0 || r.debt <= 0 || s.challenge.campaign.phase === 'prologue') return false;
  const payment = Math.min(Math.floor(amount), r.debt);
  if (payment <= 0 || s.cash < payment) return false;
  sim.pay(-payment, 'Погашение унаследованного долга', 'operations');
  r.debt -= payment;
  r.paid += payment;
  return true;
}

/** Called once by the daily report, after operating costs and current taxes. */
export function settleRecovery(sim: Simulation, closingDay: number) {
  const s = sim.state, c = s.challenge, r = c.recovery;
  if (!['rebuild', 'endless'].includes(c.campaign.phase)) return;
  const profit = Math.max(0, s.dayIncome - s.dayCosts);
  if (r.debt > 0 && closingDay > r.graceUntilDay) {
    const interest = Math.round(r.debt * sim.settings.debtInterest);
    r.debt += interest;
    r.interest += interest;
    repayLegacyDebt(sim, Math.min(Math.floor(profit * sim.settings.debtShare), Math.max(0, Math.floor(s.cash - 2000))));
  }
  if (c.daily.departures >= 3 && c.daily.reviewSum / c.daily.departures >= 60 && profit > 0)
    r.stigma = Math.max(
      0,
      r.stigma -
        ((c.daily.reviewSum / c.daily.departures >= 80 ? 4 : 2) +
          districtBonuses(s).prestigeStigmaBonus),
    );
}
