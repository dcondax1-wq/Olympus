// TOP 100 page: one next move first, then the ranked list. Text only through textContent.
import * as C from './top100core.js?v=1';
import { h, json, notes, ctxFor, contactOf, pointsBar, PTS, offline, nowMs } from './top100io.js?v=1';
const $ = (id) => document.getElementById(id), S = { doc: null, rules: null, N: null, con: {}, kind: '', shown: 20 };
const num = (n) => Number(n || 0).toLocaleString('en-US');
const href = (r) => 'audit.html?id=' + encodeURIComponent(r.id);
const move = (r) => C.nextMove(r, ctxFor(r, S.N, S.rules, S.con[r.id]));

function next(rows) {
  const el = $('next'), order = rows.map((r) => ({ r, m: move(r) })).filter((x) => x.m.sort < 6).sort((a, b) => (a.m.sort < 2 || b.m.sort < 2 ? a.m.sort - b.m.sort : 0) || a.r.rank - b.r.rank), x = order[0];
  el.hidden = !x; if (!x) return; el.replaceChildren();
  const L = h('div'), fu = x.m.sort < 2; L.append(h('p', 'k', fu ? 'First today' : 'Your next move'), h('h2', '', x.r.name), h('p', 'm', `${C.tradeWord(x.r.trade)} in ${x.r.town}. Number ${x.r.rank} of ${rows.length}.`), h('p', 'f', C.headline(x.r) + ` (${C.dayWords(x.r.facts[0].d)}).`),
    h('p', 'f', x.m.label + (x.m.when ? `: ${x.m.when}.` : '.')));
  const a = h('a', 'btn p', 'Open the audit'); a.href = href(x.r); el.append(L, a);
}
const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);

function rowsOf() { return C.filter(S.doc.leads, { kind: S.kind, trade: $('fTrade').value, town: $('fTown').value }); }
function render() {
  const v = rowsOf(), ol = $('rows'); ol.replaceChildren();
  for (const r of v.slice(0, S.shown)) {
    const m = move(r), li = h('li'), a = h('a', 'row' + (m.sort >= 6 ? ' off' : '')); a.href = href(r); a.dataset.id = r.id;
    const l = h('div'), d = h('div', 'r'); l.append(h('b', '', r.name), h('p', 'meta', `${C.tradeWord(r.trade)}, ${r.town}`), h('p', 'why', C.headline(r)));
    d.append(h('p', 'do', m.short || m.label + (m.when ? ': ' + m.when : '')), pointsBar(r));
    a.append(h('span', 'n', r.rank)); if (matchMedia('(min-width: 860px)').matches) a.append(l, d); else { l.append(d); a.append(l); }
    li.append(a); ol.append(li);
  }
  if (!v.length) ol.append(h('li', 'meta', 'Nobody matches. Choose All.'));
  $('count').textContent = `${v.length} of ${S.doc.leads.length}`; $('more').hidden = v.length <= S.shown;
  for (const b of $('kinds').children) b.setAttribute('aria-pressed', String(b.dataset.k === S.kind));
}
function kv(el, rows) { const dl = h('dl', 'kv'); for (const [k, v] of rows) dl.append(h('dt', '', k), h('dd', '', v)); el.append(dl); }

function folds() {
  const d = S.doc, how = $('how'), out = $('out'), dn = $('dnc');
  how.append(h('p', '', 'Need, reach and "sure they are open" come from things that were looked up, each with its date. The trade comes from the map; how much a trade is worth is our own scale, not a measured number.')); kv(how, PTS.map(([, t, n]) => [t, `up to ${n}`]));
  how.append(h('p', '', `At most ${d.trade_cap} of one trade, so the list stays mixed. Equal points are in no special order. "No website found" is never certain: search the name on Google first.`));
  kv(out, [['Businesses checked', num(d.looked_at)], ...Object.entries(d.left_out || {}).map(([k, n]) => [cap(k), num(n)]), ...(d.held_by_cap ? [['Over the limit for one trade', num(d.held_by_cap)]] : [])]);
  if (d.had_a_site) out.append(h('p', '', `${num(d.had_a_site)} businesses that the maps show without a website do have one. We found it, so nobody tells them they have none.`));
  const n = S.N.dnc.n;
  dn.append(h('p', '', n ? `${num(n)} ${n === 1 ? 'business is' : 'businesses are'} on this phone's do-not-contact list, from the call app, the pipeline, outreach and the leads pages together. They never get a next move.` : 'Nobody is on this phone\'s do-not-contact list yet. Open a business and tap Do not contact to add one, for good.'),
    h('p', '', (d.dnc && d.dnc.registry) ? `The National Do Not Call list on the PC was applied (copy from ${C.dayWords(d.dnc.registry)}).` : 'The National Do Not Call list has not been applied to this list: no copy was on the computer that built it. Check a number before you dial it.'));
}
async function boot() {
  const [j, rules] = await Promise.all([json('./top100.json'), json('../callrules.json')]);
  S.doc = C.cleanDoc(j); S.rules = rules; S.N = notes();
  if (!S.doc) { $('lead').textContent = offline() || 'The list has not been built yet. It is made on the PC by the lead check, which contacts nobody.'; return; }
  if (S.N.dnc.phones.size) await Promise.all(S.doc.leads.map(async (r) => { S.con[r.id] = await contactOf(r); }));      // match opt-outs by phone too
  const age = C.ageDays(S.doc.checked, nowMs());
  $('lead').textContent = `The best ${S.doc.leads.length} out of ${num(S.doc.looked_at)} local businesses, checked ${C.dayWords(S.doc.checked)}.` + (age > 14 ? ` That is ${age} days ago: open each site yourself before you mention it.` : '');
  if (S.N.dnc.broken.length) { $('alert').hidden = false; $('alert').textContent = 'A do-not-contact list on this phone cannot be read. Contact nobody until it is fixed.'; }
  const K = { '': 'All', dead: 'Site is gone', weak: 'Dated site', none: 'No website found' };
  for (const [k, t] of Object.entries(K)) { const n = C.filter(S.doc.leads, { kind: k }).length; if (!n) continue; const b = h('button', 'chip', `${t} ${n}`); b.type = 'button'; b.dataset.k = k; b.onclick = () => { S.kind = k; S.shown = 20; render(); }; $('kinds').append(b); }
  for (const [id, f] of [['fTrade', 'trade'], ['fTown', 'town']]) { for (const x of [...new Set(S.doc.leads.map((r) => r[f]))].sort()) { const o = h('option', '', f === 'trade' ? C.tradeWord(x) : x); o.value = x; $(id).append(o); } $(id).onchange = () => { S.shown = 20; render(); }; }
  $('more').onclick = () => { S.shown += 20; render(); };
  matchMedia('(min-width: 860px)').addEventListener('change', render);
  $('listBox').hidden = $('folds').hidden = false; $('credit').textContent = S.doc.credit || '';
  next(S.doc.leads); render(); folds();
}
window.addEventListener('pageshow', (e) => { if (e.persisted && S.doc) { S.N = notes(); next(S.doc.leads); render(); } });
window.TOP100 = S;
boot().catch(() => { $('lead').textContent = 'The page could not open the list. Close it and open it again.'; }).finally(() => { document.documentElement.dataset.ready = '1'; });
