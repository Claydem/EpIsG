import type { Simulation } from './simulation.ts';
import {mentorComment} from './mentor-comments.ts';
import { settleRecovery } from './recovery.ts';
import {
  copy,
  newDaily,
  type NewsArticle,
  type Copy,
} from './challenge-types.ts';
import { PUBLISHERS } from './media-content.ts';
import { VIP_PROFILES, vipBonuses } from './order.ts';
export function article(
  sim: Simulation,
  source: number,
  headline: Copy,
  body: Copy,
  plate = 0,
  reporter: number | null = null,
  visibility: 'public' | 'order' = 'public',
  topic = 'report',
) {
  const a: NewsArticle = {
    id: sim.state.nextId++,
    day: visibility === 'order' ? sim.day : sim.state.challenge.daily.day,
    source,
    headline,
    body,
    plate,
    reporter,
    visibility,
    topic,
  };
  sim.state.challenge.articles.push(a);
  sim.state.challenge.articles = sim.state.challenge.articles.slice(-180);
  return a;
}
export function recordPayment(
  sim: Simulation,
  amount: number,
  label: string,
  category: string,
  source?: number,
) {
  if (label === 'Подготовка тайной программы' || label === 'Возврат за учебную попытку')
    label = 'Закрытые административные расходы';
  const d = sim.state.challenge.daily;
  if (category === 'construction') {
    d.construction -= amount;
    return;
  }
  if (category === 'story') {
    d.funding += amount;
    return;
  }
  const key = source === undefined ? label : String(source);
  let row = d.sources.find((r) => r.key === key);
  if (!row) {
    row = { key, label, income: 0, cost: 0, served: 0 };
    d.sources.push(row);
  }
  if (category==='operations' && amount>0) row.cost-=amount;
  else if (amount >= 0) {
    row.income += amount;
    if (source !== undefined) row.served++;
  } else row.cost -= amount;
}
export function essenceChange(
  sim: Simulation,
  amount: number,
  label: string,
) {
  sim.state.essence += amount;
  sim.state.challenge.daily.secretSources.push({ label, amount });
}
export function buyPublisher(sim: Simulation, id: number) {
  const s = sim.state,
    c = s.challenge,
    p = c.publishers.find((v) => v.id === id),
    def = PUBLISHERS[id];
  if (
    !p ||
    !def ||
    p.owned ||
    !sim.challengeUnlocked('media') ||
    !sim.operational('newsOffice') ||
    s.cash < def.cost
  )
    return false;
  sim.pay(-def.cost, 'Приобретение: ' + def.name.ru, 'construction');
  p.owned = true;
  p.funded = true;
  p.paidDay = sim.day;
  for (const inv of c.investigations.filter(
    (v) => v.publisher === id && ['research', 'warning'].includes(v.stage),
  )) {
    const other = c.publishers.find((v) => !v.owned);
    if (other && inv.progress >= 70) {
      inv.publisher = other.id;
    } else {
      inv.stage = 'closed';
      inv.closedUntil = s.tick + 3600;
    }
  }
  article(
    sim,
    id,
    copy(
      'Редакция присоединилась к Island Daily',
      'Newsroom joins Island Daily',
    ),
    copy(
      'Издание продолжит выходить отдельным разделом. Редакционный бюджет оплачивается ежедневно.',
      'The publication will continue as a named section. Its newsroom budget is paid daily.',
    ),
    3,
  );
  return true;
}
export function settleTaxes(sim: Simulation) {
  const c = sim.state.challenge;
  if (c.taxDebt <= 0 || sim.state.cash < c.taxDebt) return false;
  sim.pay(-c.taxDebt, 'Налоговый платёж', 'operations');
  c.taxDebt = 0;
  c.taxDue = sim.day + 2;
  return true;
}
export function closeDaily(sim: Simulation) {
  const s = sim.state,
    c = s.challenge,
    day = sim.day,
    d = c.daily;
  if (c.reports.some((r) => r.day === day && r.phase === c.campaign.phase))
    return;
  for (const p of c.publishers.filter((p) => p.owned)) {
    const def = PUBLISHERS[p.id],
      cost = Math.round(def.upkeep * sim.settings.upkeep * vipBonuses(s.vip).newsroomUpkeepMult);
    p.funded = s.cash >= cost;
    if (p.funded) {
      sim.pay(-cost, 'Содержание: ' + def.name.ru, 'operations');
      p.paidDay = day;
      p.campaigns++;
      article(
        sim,
        p.id,
        copy('Остров отвечает делами', 'The island answers with action'),
        copy(
          `Редакция отмечает ${s.buildings.filter((b) => sim.status(b) === 'Работает').length} работающих объектов и новые меры управляющего. Критикам предлагают оценить улучшения лично.`,
          `The newsroom notes ${s.buildings.filter((b) => sim.status(b) === 'Работает').length} operating facilities and the manager’s latest measures. Critics are invited to see the improvements for themselves.`,
        ),
        3,
        null,
        'public',
        'defense',
      );
    } else
      article(
        sim,
        p.id,
        copy('Редакционный бюджет не поступил', 'Newsroom budget unpaid'),
        copy(
          'Защитные материалы и лояльность редакции приостановлены до следующей оплаченной смены. Её журналисты снова могут начать расследование об острове.',
          'Defensive coverage and newsroom loyalty are suspended until the next funded shift. Its reporters may investigate the island again.',
        ),
        1,
      );
  }
  if (c.campaign.phase !== 'prologue') {
    c.taxDebt += Math.round(s.dayIncome * 0.045);
    if (c.taxAutoPay && c.taxDebt > 0 && s.cash >= c.taxDebt)
      settleTaxes(sim);
  }
  settleRecovery(sim, day);
  const secret = d.secretSources;
  const report = {
    day,
    phase: c.campaign.phase,
    income: s.dayIncome,
    cost: s.dayCosts,
    construction: d.construction,
    funding: d.funding,
    cash: s.cash,
    trust: s.trust,
    trustChange: s.trust - d.trustStart,
    visitors: d.visitors,
    departures: d.departures,
    averageReview: d.departures ? d.reviewSum / d.departures : 0,
    recommendation: c.recommendation,
    sources: structuredClone(d.sources),
    contributors: [...d.contributors]
      .sort((a, b) => b.amount - a.amount)
      .slice(0, 10),
    articles: c.articles.filter((a) => a.day === day).map((a) => a.id),
    secret: {
      start: d.essenceStart,
      end: s.essence,
      earned: secret.reduce((n, r) => n + Math.max(0, r.amount), 0),
      spent: secret.reduce((n, r) => n + Math.max(0, -r.amount), 0),
      followers: s.order.followers.length,
      capacity: s.buildings.filter((b) => b.kind === 'statue').length * 9,
      vipNames: s.vip
        .filter((v) => v.status === 'member')
        .map((v) => v.orderName ?? VIP_PROFILES[v.id].name),
      sources: structuredClone(secret),
    },
  };
  if (c.campaign.phase === 'rebuild')
    c.campaign.stableDays =
      report.income > report.cost ? c.campaign.stableDays + 1 : 0;
  c.reports.push(report);
  const profit=report.income-report.cost;
  if(profit>=Math.max(400,report.cost*.6))mentorComment(sim,'profit');
  else if(profit<=-Math.max(250,report.income*.4))mentorComment(sim,'loss');
  c.reports = c.reports.slice(-45);
  c.daily = newDaily(sim.day + 1, s.trust, s.essence);
  sim.message('Island Daily: готов новый выпуск.');
}

/** Append the night ledger without reopening public accounts or charging anything twice. */
export function closeNightReport(sim: Simulation) {
  const s=sim.state,c=s.challenge,r=c.reports.at(-1),d=c.daily;
  if(!r || r.day!==sim.day-1 || r.phase!==c.campaign.phase || r.nightClosed)return;
  r.secret.sources.push(...structuredClone(d.secretSources));
  r.secret.earned+=d.secretSources.reduce((n,v)=>n+Math.max(0,v.amount),0);
  r.secret.spent+=d.secretSources.reduce((n,v)=>n+Math.max(0,-v.amount),0);
  r.secret.end=s.essence;r.secret.followers=s.order.followers.length;
  r.secret.capacity=s.buildings.filter(b=>b.kind==='statue').length*9;
  r.secret.vipNames=s.vip.filter(v=>v.status==='member').map(v=>v.orderName??VIP_PROFILES[v.id].name);
  r.nightClosed=true;d.secretSources=[];d.essenceStart=s.essence;
}
