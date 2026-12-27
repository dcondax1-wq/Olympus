// JARVIS AGENCY BRAIN: who to call, why, and whether now is a good moment (12-26). Facts: calllist.json (tools/bizpack_list.py, public map data).
// The hours and the state's rules: agency/callcore.js + callrules.json, the same ones as the call page. His marks (called, won, do not call) are
// read from this phone at every question and never leave it.
import { arr, obj, str, N, num, readLS, day, cap } from './core.js?v=1';
import { windowStatus, whenWords, normPhone } from '../../agency/callcore.js';

export const MARKS = 'agency.leads.status.v1', CALLS = 'agency.calls.v1', HANDOFF = 'agency.calls.handoff.v1';
// trade id here -> the call rules' trade (hours) and what to lead with (offer id of agency/offers/offers.json)
export const TRADES = {
  roofer: { rule: 'contractor', one: 'a roofer', many: 'roofers', offer: 'starter', ask: 'After a storm, how do most homeowners find you right now?', win: 'photos of real roofs by town, and a quote form that takes a picture of the damage', words: / roof(er|ers|ing)?s? | gutters? / },
  hvac: { rule: 'contractor', one: 'a heating and cooling company', many: 'heating and cooling companies', offer: 'starter', ask: 'When someone has no heat at night, how do they find you?', win: 'a tap-to-call button at the top and a page for each service', words: / hvac | heating | cooling | ac (guys?|companies|company) / },
  plumber: { rule: 'contractor', one: 'a plumber', many: 'plumbers', offer: 'starter', ask: 'When a pipe bursts, how do new people find your number?', win: 'tap-to-call first, then services, towns and reviews', words: / plumb(er|ers|ing) / },
  electrician: { rule: 'contractor', one: 'an electrician', many: 'electricians', offer: 'starter', ask: 'Which jobs do you want more of: panels, chargers or repairs?', win: 'a page for each job he wants more of, with tap-to-call', words: / electric(ian|ians|al)? / },
  remodeler: { rule: 'contractor', one: 'a remodeler', many: 'remodelers and builders', offer: 'starter', ask: 'When someone compares you with two other builders, what do they look at?', win: 'before and after photos of finished work, and a quote form', words: / remodel(er|ers|ing)? | builders? | contractors? | painters? | carpenters? | concrete / },
  landscaper: { rule: 'contractor', one: 'a landscaper', many: 'landscapers', offer: 'starter', ask: 'How do people see your finished yards today?', win: 'finished yards by town, and a spring booking form', words: / landscap(er|ers|ing) | lawn( care)? | tree (service|guys?) / },
  dentist: { rule: 'medical', one: 'a dentist', many: 'dentists', offer: 'starter', ask: 'How does a new patient book when the office is closed?', win: 'new-patient booking and the insurance list on a phone', words: / dent(al|ist|ists) | orthodontists? / },
  auto: { rule: 'auto', one: 'an auto shop', many: 'auto shops', offer: 'starter', ask: 'When someone hears a noise in the car, how do they pick a shop?', win: 'services, hours, reviews and a book-a-visit button', words: / auto( shops?| repair| body)? | mechanics? | car (repair|wash)( shops?)? | tint / },
  cleaner: { rule: 'contractor', one: 'a cleaning company', many: 'cleaning companies', offer: 'starter', ask: 'Do you want more homes or more offices?', win: 'a price request form and weekly plans on one page', words: / clean(er|ers|ing)( compan(y|ies))? | maids? / },
  mover: { rule: 'contractor', one: 'a mover', many: 'movers', offer: 'starter', ask: 'How do people get a price from you today?', win: 'a quote form that asks the two addresses and the date', words: / mov(er|ers|ing compan(y|ies)) | junk / },
  medspa: { rule: 'salon', one: 'a spa', many: 'spas', offer: 'starter', ask: 'How many people ask for prices by message?', win: 'treatments with prices and booking at night', words: / (med )?spas? | massage / },
  gym: { rule: 'fitness', one: 'a gym', many: 'gyms and studios', offer: 'starter', ask: 'How does someone try a first class?', win: 'the schedule and a free-trial form first', words: / gyms? | fitness | studios? | yoga | pilates / },
  salon: { rule: 'salon', one: 'a salon', many: 'salons and barbers', offer: 'starter', ask: 'What happens when someone wants to book at 10 at night?', win: 'booking on a phone, prices and real photos', words: / salons? | barbers?( shops?)? | hair( salons?)? | nails? / },
  groomer: { rule: 'other', one: 'a pet groomer', many: 'pet groomers', offer: 'starter', ask: 'How do new pet owners find you?', win: 'booking, prices by size and happy-dog photos', words: / groom(er|ers|ing) | vets? | pets? / },
  restaurant: { rule: 'restaurant', one: 'a restaurant', many: 'restaurants', offer: 'starter', ask: 'Where do people see your menu before they come?', win: 'the menu, hours and an order button on a phone', words: / restaurants? | cafes? | baker(y|ies)? | food / },
};
export const TOWNS = ['Frederick', 'Hagerstown', 'Gaithersburg', 'Germantown', 'Rockville', 'Columbia', 'Ellicott City', 'Westminster', 'Mount Airy', 'Urbana', 'Middletown', 'Walkersville', 'Thurmont', 'Brunswick', 'Damascus', 'Clarksburg'];
export const tradeIn = (q) => { const n = N(q); return Object.keys(TRADES).find((k) => TRADES[k].words.test(n)) || ''; };
export const townIn = (q) => { const n = N(q); return TOWNS.find((t) => n.indexOf(' ' + t.toLowerCase() + ' ') >= 0) || (/ mt airy /.test(n) ? 'Mount Airy' : ''); };

/** What this phone knows about a business: 'dnc' (never again), 'won', 'talking', 'called', 'lost' or ''. The strictest mark wins. */
export function markOf(L, marks, calls) {
  const m = str(obj(obj(marks)[L.id]).s, 20), p = normPhone(L.phone), c = obj(calls), row = arr(c.leads).find((x) => x && (x.id === L.id || (p && x.phone === p))) || {};
  if (arr(c.optouts).indexOf(p) >= 0 || row.optout || row.stage === 'dnc' || row.dnc === 'listed' || m === 'dnc') return 'dnc';
  if (m === 'won' || row.stage === 'won') return 'won';
  if (/^(no|lost)$/.test(m) || row.stage === 'notinterested') return 'lost';
  if (/^(interested|replied|booked)$/.test(m) || /^(interested|callback)$/.test(row.stage || '')) return 'talking';
  if (m && m !== 'demo' || arr(c.log).some((e) => e && e.id === (row.id || L.id))) return 'called';
  return '';
}
/** The businesses he may call, best first. o = { trade, town, now (ms), storage, rules } */
/** numbers may be dialed only from a list checked against the Do Not Call registry in the last 31 days */
export const dialable = (file, now) => { const f = obj(file), d = Date.parse(`${f.dnc_date}T12:00:00Z`); return f.dnc === 'scrubbed' && d > 0 && now - d < 31 * 864e5; };
export function rank(file, o) {
  const dial = dialable(file, o.now);
  const marks = readLS(o.storage, MARKS), calls = readLS(o.storage, CALLS), all = arr(obj(file).leads), hid = { dnc: 0, won: 0, lost: 0, called: 0 }, out = [];
  all.forEach((L) => {
    if (o.trade && L.trade !== o.trade || o.town && L.town !== o.town) return;
    const m = markOf(L, marks, calls); if (hid[m] != null) { hid[m]++; return; }
    const w = o.rules ? windowStatus({ state: L.state, city: L.town, trade: obj(TRADES[L.trade]).rule || 'other' }, o.now, o.rules, null) : null;
    out.push({ ...L, phone: dial ? L.phone : '', talking: m === 'talking', when: w ? w.code : '', next: w && w.next ? w.next.start : 0, ends: w && w.next ? w.next.end : 0 });
  });
  const open = (x) => (x.when === 'best' ? 1 : 0), any = out.some(open);      // somebody whose good hours are open now goes first; at night the order is the points
  out.sort((a, b) => (b.talking - a.talking) || (any ? open(b) - open(a) : 0) || (b.pts - a.pts) || (a.next - b.next) || (a.name < b.name ? -1 : 1));
  return { list: out, hid, any, of: all.length };
}
export const callTime = (x, now) => (x.when === 'best' ? 'Now is a good time.' : x.next ? `Best time: ${whenWords(x.next, 'America/New_York', now)}.` : '');
/** One business as a caller's card: who, why, when, the first question, what to offer. Only facts of the file. */
export function brief(L, offers, now) {
  const T = TRADES[L.trade] || {}, p = arr(obj(offers).packages).find((x) => x.id === T.offer) || {};
  return { id: L.id, name: L.name, town: L.town, kind: L.kind, phone: L.phone || '', tel: L.phone ? 'tel:+1' + String(L.phone).replace(/\D/g, '').slice(-10) : '', number: L.phone ? `${L.phone}.` : 'No number here yet: the list still has to be checked against the Do Not Call registry.', why: arr(L.why), when: callTime(L, now), first: T.ask || '', show: T.win || '',
    offer: p.name || '', setup: num(p.price), monthly: num(p.monthly), points: L.pts, proof: L.proof || '',
    check: L.site === 'down' ? 'Open their site on your phone first: it may be back.' : 'Search the name on Google first: the map can miss a website.' };
}
/** the same hand-over as the Leads page: the call page opens with this business and its script */
export const handoff = (L) => JSON.stringify({ leads: [{ id: L.id, name: L.name, phone: L.phone || '', city: L.town, state: L.state, trade: obj(TRADES[L.trade]).rule || 'other', category: L.kind, notes: `From the call list: ${arr(L.why).join('. ')}.` }] });
export const source = (file) => `The call list, map data checked ${day(obj(file).as_of) || 'on an unknown day'}`;
export const ruleLine = (file) => str(obj(file).rule, 300);
export const kindWord = (t) => cap(obj(TRADES[t]).many || 'businesses');
