/* The private figures of the business, planner and money hubs, for any page that asks core for a number (lane d-biz).
 * Use: (await import('./hubs/_biz/metrics.js?v=1')).register(core). All private: read from this phone, shown on it, never sent. */
import * as D from './data.js';
const none = (need) => ({ value: null, need });
export function register(core) {
  const get = (k) => { try { return window.localStorage.getItem(k); } catch (e) { return null; } }, S = () => D.collect(get, Date.now(), {});
  const def = (id, label, unit, kind, area, how, read) => core.define(id, { label, unit, kind, area, how, source: { name: 'Typed or recorded on this phone' }, private: true, read: async () => read(S()) });
  def('revenue.mrr', 'Every month from clients', '$', 'yours', 'agency', 'Monthly prices of active clients on the Offers page and in the Agency.', (s) => { const c = D.clients(s).filter((x) => x.active && x.monthly); return c.length ? { value: D.mrrOf(c), at: s.today, note: `${c.length} paying` } : none('the first monthly client'); });
  def('revenue.owed', 'Owed to you', '$', 'yours', 'agency', 'Invoices with no payment day.', (s) => { const i = D.invoices(s).filter((x) => !x.paid); return i.length ? { value: D.sum(i, (x) => x.amount), at: s.today, note: `${i.filter((x) => x.late).length} late` } : none('an open invoice'); });
  def('clients.look', 'Clients that need a look', 'count', 'yours', 'agency', 'Active clients with at least one written warning sign, such as a late payment.', (s) => { const c = D.clients(s).filter((x) => x.active), w = c.filter((x) => x.evidence.length); return c.length ? { value: w.length, at: s.today, text: w.length ? w.map((x) => x.name).join(', ') : 'none' } : none('the first client'); });
  def('campaigns.spend', 'Spent on ads', '$', 'yours', 'agency', 'The spend typed in for every campaign.', (s) => (s.own.campaigns.length ? { value: D.sum(s.own.campaigns, (c) => c.spend), at: s.today } : none('a campaign')));
  def('time.week', 'Time written down, 7 days', 'h', 'recorded', 'planner', 'Focus sessions and time entries of the last 7 days.', (s) => { const m = D.sum(D.recorded(s, { from: D.P.addDays(s.today, -6), to: s.today }), (r) => r.mins); return m ? { value: D.round(m / 60, 1), at: s.today } : none('a time entry or a focus session'); });
  def('workload.over', 'Days with too much, next 14', 'count', 'estimate', 'planner', 'Days whose tasks are longer than the free hours.', (s) => (s.has.planner ? { value: D.workload(s).filter((d) => d.over).length, at: s.today } : none('tasks in the Planner')));
  def('decisions.due', 'Decisions to look back on', 'count', 'yours', 'planner', 'Decisions whose look-back day has come.', (s) => (s.own.decisions.length ? { value: D.decided(s).due.length, at: s.today } : none('a decision in the journal')));
  def('money-hq.net', 'Yours today', '$', 'yours', 'money', 'Typed personal and business balances minus what is owed. Trading is not in it.', (s) => { const b = D.balances(s); return b.any ? { value: b.personal.net + b.business.net, at: s.today } : none('a balance in Money headquarters'); });
  def('expenses.month', 'Repeats every month', '$', 'yours', 'money', 'Bills and subscriptions in Money that are running now.', (s) => { const r = D.recurNow(s); return r.length ? { value: D.sum(r, (x) => x.usd), at: s.today } : none('a bill in Money'); });
  return core;
}
