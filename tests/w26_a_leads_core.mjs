// node part of tests/test_w26_a_leads.py: the do-not-contact lists, the next move, the words. No browser, no network.
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const WEB = path.resolve(process.argv[2]), C = await import(pathToFileURL(path.join(WEB, 'agency/leads/top100core.js')).href), rules = JSON.parse(fs.readFileSync(path.join(WEB, 'agency/callrules.json')));
const out = [], ok = (n, c, i) => out.push([n, !!c, c ? '' : JSON.stringify(i)]);
const row = (o) => ({ id: 'a1', name: 'Example Plumbing Co', town: 'Frederick', trade: 'plumbing', kind: 'none', url: '', codes: ['none'], rank: 1, p: {}, has: { phone: true }, pkg: { setup: 1500, monthly: 79 }, facts: [{ t: 'No website on their map listing', d: '2026-12-26', s: 'map' }], ...o });
const store = (o) => (k) => (k in o ? (typeof o[k] === 'string' ? o[k] : JSON.stringify(o[k])) : null), con = { phone: '(301) 555-0101' };
const sat = Date.parse('2026-12-26T22:40:00Z'), mv = (r, s, c = con, now = sat, touches) => C.nextMove(r, { mark: (JSON.parse(store(s)(C.MARK_KEY) || '{}'))[r.id], touches, contact: c, dnc: C.doNotContact(store(s)), rules, nowMs: now });

// do not contact: every app's list, by id, by phone, by name
const lists = { 'leads page': { [C.MARK_KEY]: { a1: { s: 'dnc', t: 1 } } }, 'outreach said no': { [C.MARK_KEY]: { a1: { s: 'no', t: 1 } } }, 'call app opt-out, by phone': { [C.CALLS_KEY]: { optouts: ['+13015550101'] } },
  'call app lead with another id': { [C.CALLS_KEY]: { leads: [{ id: 'zz', phone: '301-555-0101', optout: true }] } }, 'call app email opt-out': { [C.CALLS_KEY]: { leads: [{ id: 'a1', emailOptOut: true }] } }, 'registry-listed': { [C.CALLS_KEY]: { leads: [{ id: 'q', phone: '3015550101', dnc: 'listed' }] } },
  'pipeline': { [C.CRM_KEY]: { leads: { a1: { stage: 'dnc' } } } }, 'caller portal': { [C.PORTAL_KEY]: { dnc: ['a1'] } }, 'caller portal log': { [C.PORTAL_KEY]: { log: [{ id: 'a1', k: 'dnc', t: 1 }] } }, 'caller portal said no': { [C.PORTAL_KEY]: { log: [{ id: 'a1', k: 'no', t: 1 }] } },
  'same name, other id': { [C.MARK_KEY]: { other: { s: 'dnc', t: 1, n: 'EXAMPLE Plumbing, Co' } } } };
for (const [n, s] of Object.entries(lists)) { const m = mv(row(), s); ok('do not contact wins: ' + n, m.go === 'stop' && m.label === 'Do not contact', m); }
const both = mv(row(), { [C.MARK_KEY]: { a1: { s: 'replied', t: 1 } }, [C.CALLS_KEY]: { optouts: ['3015550101'] } }); ok('do not contact beats "they replied"', both.go === 'stop', both);
ok('a list that cannot be read stops everything', mv(row(), { [C.CALLS_KEY]: '{broken' }).go === 'stop', 0);
ok('storage that throws stops everything', C.doNotContact(() => { throw new Error('x'); }).broken.length > 0, 0);
ok('a number that could not load is never "go" while phones are on the list', mv(row(), { [C.CALLS_KEY]: { optouts: ['2405550100'] } }, null).go === 'stop', 0);
const mem = { [C.CALLS_KEY]: JSON.stringify({ v: 1, app: 'agency-calls', leads: [{ id: 'k', phone: '+13015550101', name: 'x' }], log: [{ t: 1, id: 'k', k: 'dial' }], optouts: [], settings: { me: 'S' } }) };
Object.assign(mem, C.dncWrites((k) => mem[k] ?? null, row(), con, 5)); const calls = JSON.parse(mem[C.CALLS_KEY]);
ok('tapping it saves to the shared marks and the call app, and keeps the rest', JSON.parse(mem[C.MARK_KEY]).a1.s === 'dnc' && calls.optouts[0] === '+13015550101' && calls.leads[0].optout && calls.log.length === 1 && calls.settings.me === 'S', mem);
ok('and it is read back as blocked', C.blocked(row({ id: 'new', name: 'Other' }), con, C.doNotContact((k) => mem[k] ?? null)), 0);

// the next move
const sat1 = mv(row(), {}); ok('Saturday evening: the call waits for Monday morning', sat1.go === 'call' && sat1.when.startsWith('Mon Dec 28') && sat1.label.startsWith('Search their name'), sat1);
const ny = mv(row(), {}, con, Date.parse('2027-01-01T15:00:00Z')); ok('New Year\'s Day is no calling day', !/today|now/.test(ny.when), ny);
ok('a public email and a dated site: email first', mv(row({ kind: 'weak', url: 'x.com', codes: ['phone'], has: { email: true, phone: true } }), {}).go === 'email', 0);
ok('no phone, no email: stop by', mv(row({ has: {} }), {}, {}).go === 'walk', 0);
const t0 = [{ k: 'first', d: '2026-12-24' }], mk = { [C.MARK_KEY]: { a1: { s: 'contacted', t: Date.parse('2026-12-24T16:00:00Z') } } };
ok('two days after the first contact: wait', mv(row(), mk, con, sat, t0).go === 'wait', 0);
ok('three days after: one follow-up', mv(row(), mk, con, sat + 864e5, t0).go === 'follow', 0);
ok('three tries: leave them be', mv(row(), mk, con, sat + 20 * 864e5, [...t0, { k: 'bump', d: '2026-12-27' }, { k: 'last', d: '2026-12-31' }]).go === 'stop', 0);
ok('a reply comes before any new lead', mv(row(), { [C.MARK_KEY]: { a1: { s: 'replied', t: 1 } } }).sort === 0, 0);
// words and money
ok('the opener never says "you have no website" as a fact', /Do you have one I missed/.test(C.opener(row())) && !/you (have no|don't have a) website/i.test(C.opener(row())), C.opener(row()));
ok('the email has the sales line, the address line and a way out', /sales email/.test(C.emailText(row())) && /postal address/.test(C.emailText(row())) && /Reply "no"/.test(C.emailText(row())), 0);
const b = C.breakEven({ setup: 1500, monthly: 79 }, 600); ok('break-even uses his number only: $2,448 at $600 a job = 5 jobs; no number = nothing', b.year === 2448 && b.jobs === 5 && C.breakEven({ setup: 1, monthly: 1 }, '') === null, b);
ok('a broken file is refused, a fact without a date is dropped', C.cleanDoc({}) === null && C.cleanDoc({ kind: 'leads-top100', leads: [{ id: 'a', name: 'b', p: {}, facts: [{ t: 'x' }, { t: 'y', d: '2026-12-26' }] }] }).leads[0].facts.length === 1, 0);
const J = JSON.parse(fs.readFileSync(path.join(WEB, 'agency/leads/top100.json'))), D = C.cleanDoc(J);
ok('every ranked business has a next move and a headline, and its town file exists', D.leads.every((r) => mv(r, {}, {}).label && C.headline(r) && fs.existsSync(path.join(WEB, 'agency/leads', C.townFile(r.town)))), D.leads.filter((r) => !fs.existsSync(path.join(WEB, 'agency/leads', C.townFile(r.town)))).map((r) => r.town));
console.log(JSON.stringify(out));
