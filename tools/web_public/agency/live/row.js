/* "From yes to live" for the Agency page: where each client stands and the ONE next thing. Self-contained: it brings its own style.
 * Place it with   <section id="live" data-live></section> <script type="module" src="live/row.js?v=1"></script>
 * (from another folder: data-live="../agency/"). It reads the client desk on this phone (localStorage agency.clients.v1) and tonight's public drafts.
 * Nothing is sent and nothing about a client leaves the phone. With no client it says how it starts. tests/test_agency_golive.py */
import * as DS from '../portal/deskstore.js?v=2';
import { missing, seedOf, tradeOf } from './sitecore.js?v=1';
const K = DS.K, NIGHT = 'agency.nightly.v1';
export const STEPS = [['yes', 'Yes'], ['paid', 'Paid'], ['details', 'Details'], ['happy', 'Approved'], ['live', 'Live']];
const and = (x) => (x.length < 2 ? x.join('') : x.slice(0, -1).join(', ') + ' and ' + x[x.length - 1]);
/** what must come from them before the site can be right (the web address has its own step) */
const facts = (p) => missing(p.intake).filter((x) => x !== 'the web address');
export function stand(p) { const d = p.done; return { yes: true, paid: !!d.deposit, details: !facts(p).length, happy: !!d.changes || !!d.live, live: !!d.live }; }
/** the one next thing: {title, why, href, btn, step (what "Done" ticks on the client desk), done} */
export function nextFor(p, book, day) {
  const M = K.money(p, book), D = p.done, f = facts(p), desk = 'portal/desk.html#' + encodeURIComponent(p.id), site = 'live/?client=' + encodeURIComponent(p.id), usd = K.usd;
  if (D.live) { const n = K.nextMove(p, book, day); return { title: n.title, why: n.why, href: desk, btn: 'Open', quiet: n.rank === 9 }; }
  if (!D.deposit) return { title: `Get the ${M.plan === 'no_upfront' ? 'first ' + usd(M.first) : usd(M.first) + ' deposit'}`, why: 'Send the proposal and the payment note. Work starts when it has arrived.', href: desk, btn: 'Open the payment note', step: 'deposit', done: 'It arrived' };
  if (f.length) return { title: `Get ${and(f.slice(0, 3))}`, why: 'Send them the form. The site is made from their answers.', href: desk, btn: 'Open the form link' };
  if (!D.draft) return { title: 'Look at the site, then send them the link', why: 'It is finished in the look they said yes to.', href: site, btn: 'Open the site', step: 'draft', done: 'I sent it' };
  if (!D.changes) return { title: 'Ask what they want changed', why: 'Paste their answer in. You see before and after.', href: site, btn: 'Open the site', step: 'changes', done: 'They are happy' };
  if (missing(p.intake).length || !D.domain) return { title: 'Get their web address', why: 'Bought in their name, not yours. They stay the owner.', href: desk, btn: 'Open', step: missing(p.intake).length ? '' : 'domain', done: 'It is theirs and ready' };
  if (M.last && !D.balance) return { title: `Get the last ${usd(M.last)}`, why: 'Due on launch day, before the site goes live.', href: desk, btn: 'Open the payment note', step: 'balance', done: 'It arrived' };
  return { title: 'Put it online', why: 'Save the finished site and drop it on the host. About 30 minutes with the web address.', href: site, btn: 'Open the site', step: 'live', done: 'It is live' };
}
/** what the block shows (pure): real clients, the most urgent first; the ones that are live and fine last */
export function model(list, book, day) {
  const rows = list.filter((p) => !p.sample).map((p) => { const s = stand(p), n = nextFor(p, book, day); return { id: p.id, name: p.intake.name, sub: [K.pkgOf(book, p.pkg).name, p.intake.town].filter(Boolean).join(', '), s, at: STEPS.filter(([k]) => s[k]).length, n }; }).sort((a, b) => !!a.n.quiet - !!b.n.quiet || b.at - a.at || a.name.localeCompare(b.name));
  const live = rows.filter((r) => r.s.live).length, doing = rows.length - live; return { rows, head: rows.length ? [doing && `${doing} on the way`, live && `${live} live`].filter(Boolean).join(', ') : '' };
}
const CSS = `
[data-live]{--nb:#fff;--ni:#131722;--nq:#586074;--nl:#d9deea;--ns:#f1f4fa;--na:#1b5fd0;--nd:#fff;color:var(--ni);display:block;margin:0;grid-column:1/-1;font-size:16px;line-height:1.45;min-width:0;container-type:inline-size}
[data-scheme=dark]:not([data-oc-base=light]) [data-live],[data-scheme=dark][data-oc-native] [data-live]{--nb:#11151d;--ni:#eef2fa;--nq:#a5afc4;--nl:#2b3342;--ns:#1a202c;--na:#8fc2ff;--nd:#08111f}
.yl{background:var(--nb);border:1px solid var(--nl);border-radius:22px;padding:18px;overflow:hidden}.yl *{box-sizing:border-box}.yl p,.yl h2,.yl h3,.yl ul,.yl ol{margin:0;padding:0;list-style:none}
.yl h2{font-size:clamp(25px,6vw,34px);line-height:1.1;font-weight:750;letter-spacing:-.02em;color:var(--ni)}.yl .q{color:var(--nq);font-size:15px}.yl .c{padding:18px 0;border-top:1px solid var(--nl);display:grid;gap:14px}.yl .c:first-child{margin-top:16px}
.yl h3{font-size:19px;line-height:1.2;font-weight:700;color:var(--ni);overflow-wrap:anywhere}.yl .st{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;font-size:13px;line-height:1.3;color:var(--nq)}.yl .st li{border-top:5px solid var(--nl);padding-top:7px}.yl .st .on{border-color:var(--na);color:var(--ni);font-weight:600}.yl .st .at{border-image:linear-gradient(90deg,var(--na) 45%,var(--nl) 45%) 1;color:var(--ni);font-weight:600}
.yl .n b{display:block;font-size:17px;line-height:1.3;color:var(--ni)}.yl a.b,.yl button{font:600 16px/1.2 inherit;font-family:inherit;min-height:46px;border-radius:12px;border:1px solid var(--nl);background:var(--ns);color:var(--ni);display:flex;align-items:center;justify-content:center;text-align:center;text-decoration:none;cursor:pointer;padding:0 16px}.yl a.go{background:var(--na);border-color:var(--na);color:var(--nd)}
.yl :focus-visible{outline:3px solid var(--na);outline-offset:2px}.yl details{border-top:1px solid var(--nl)}.yl summary{cursor:pointer;min-height:48px;display:flex;align-items:center;font-weight:600;list-style:none;color:var(--ni)}.yl summary::-webkit-details-marker{display:none}.yl summary::after{content:"+";margin-left:auto;font-size:22px;font-weight:400}.yl details[open]>summary::after{content:"\\2212"}
.yl .w{display:grid;gap:8px;padding-bottom:12px}.yl .w button{justify-content:space-between;text-align:left;gap:12px;width:100%;padding:8px 16px}.yl .w button span{color:var(--nq);font-weight:400;font-size:15px;text-align:right}.yl .e{padding:18px 0 4px;display:grid;gap:16px}.yl .e .st{opacity:.9}.yl .er{color:var(--ni);font-weight:600}
@container(min-width:520px){.yl{padding:24px}.yl .c{grid-template-columns:minmax(0,1fr) auto;align-items:center}.yl .c>div:first-child,.yl .c .st{grid-column:1/-1}}
@container(min-width:900px){.yl .c>div:first-child,.yl .c .st{grid-column:auto}.yl .c{grid-template-columns:minmax(0,3fr) minmax(0,4fr) minmax(0,4fr) auto;align-items:center;gap:28px}.yl .e{grid-template-columns:minmax(0,5fr) minmax(0,4fr) auto;align-items:center;gap:28px}.yl .w{grid-template-columns:1fr 1fr}}
`;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
function bar(s) { const ol = el('ol', 'st'), i = STEPS.findIndex(([k]) => !s[k]); STEPS.forEach(([k, t], j) => { const li = el('li', s[k] ? 'on' : j === i ? 'at' : '', t); li.append(Object.assign(el('span', '', s[k] ? ', done' : j === i ? ', now' : ''), { style: 'position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)' })); ol.append(li); }); return ol; }

/** "They said yes": tonight's draft -> a client on the desk, in the very look of the draft. The number is read from the draft page itself. */
export async function yes(i, base) {
  const r = await fetch(`${base}f/${i.code}/`); if (!r.ok) throw new Error('draft'); const h = await r.text(), d = new DOMParser().parseFromString(h, 'text/html'), fl = /^(flood|house|dash)-/.exec(i.look || ''), tel = (d.querySelector('a[href^="tel:"]') || { getAttribute: () => '' }).getAttribute('href').replace(/\D/g, ''), trade = fl ? { flood: 'plumber', house: /plumb/i.test(i.name) ? 'plumbing and heating' : 'heating and cooling', dash: 'auto repair' }[fl[1]] : { roofing: 'roofer', hvac: 'hvac', plumbing: 'plumber', electrical: 'electrician', remodel: 'contractor', painting: 'painter', landscaping: 'landscaping', auto: 'auto repair' }[tradeOf(i.trade)] || i.trade;
  const t = await fetch(`${base}live/looks/${i.look}-${tradeOf(trade)}.json`), seed = t.ok ? seedOf(h, await t.json()) : 0, near = /and the towns around it: ([^.]+)\./.exec(d.body.textContent), svc = [...d.querySelectorAll(fl ? '.does li' : '.srv li')].map((li) => [li.querySelector('h3').textContent, (li.querySelector('p') || { textContent: '' }).textContent]).slice(0, 6);
  const T = (q, r = d) => (r.querySelector(q) || { textContent: '' }).textContent.trim(), two = (li, q) => [T(q, li), T('p', li)], em = (q) => { const e = T(q + ' em'); return [T(q).slice(0, -e.length || undefined).trim(), e]; };   // a flagship draft: its own words come along
  const own = !fl ? {} : { hero: fl[1] === 'flood' ? [em('h1 .wet'), em('h1 .dry')] : fl[1] === 'house' ? (d.querySelector('h1 .w') || d.body).innerHTML.split('<br>').map((x) => new DOMParser().parseFromString(x, 'text/html').body.textContent) : [T('h1 .q'), T('h1 .a')], ways_head: T('.ways h2'), ways: [...d.querySelectorAll('.ways li')].map((li) => two(li, 'h3')), last: T('#call h2'), faq: [...d.querySelectorAll('#questions details')].map((x) => two(x, 'summary')).filter(([q]) => !/^(Where (do you work|are you)|Are you licensed)\?$/.test(q)), makes: [...d.querySelectorAll('.makes li')].map((x) => x.textContent).filter((x) => !/^Yours\?/.test(x)), makes_head: T('.makes h2') };
  return DS.put({ name: i.name, trade, phone: tel, town: i.town, state: i.state || 'MD', services: svc, areas: near ? [i.town, ...near[1].split(/,\s*/)] : [i.town], package: 'starter', site: { look: i.look, seed, draft: i.code, ...own } });
}
export async function mount(box) {
  const base = box.dataset.live || './'; let B, list = [], night = [], broken = false;
  if (!document.getElementById('yl-css')) { const s = el('style'); s.id = 'yl-css'; s.textContent = CSS; document.head.append(s); }
  try { B = await DS.book(); } catch { box.hidden = true; return; } try { list = DS.read(); } catch { broken = true; }
  try { const r = await fetch(base + 'nightly/data.json', { cache: 'no-cache' }), pk = JSON.parse(localStorage.getItem(NIGHT) || '{}') || {}; if (r.ok) night = (await r.json()).items.filter((i) => /^[a-z2-9]{8}$/.test(i.code) && (i.choice || pk[i.code]) !== 'skip').sort((a, b) => ((b.choice || pk[b.code]) === 'keep') - ((a.choice || pk[a.code]) === 'keep')); } catch { /* no drafts: he adds the client on the desk */ }
  const draw = (note) => {
    const m = model(list, B, K.today()), w = el('div', 'yl'), h2 = el('h2', '', 'From yes to live'); h2.id = 'yl-h'; box.setAttribute('aria-labelledby', 'yl-h'); w.append(h2);
    if (broken) w.append(el('p', 'er', 'The client list on this phone could not be read. Bring back a backup on the client desk.'));
    else if (m.rows.length) { w.append(el('p', 'q', m.head + '.')); const ul = el('ul');
      for (const r of m.rows) { const li = el('li', 'c'), a = el('div'), n = el('div', 'n'), go = el('a', 'b go', r.n.btn); go.href = base + r.n.href; go.setAttribute('aria-label', `${r.n.btn}, ${r.name}`); a.append(el('h3', '', r.name), el('p', 'q', r.sub)); n.append(el('b', '', r.n.title), el('p', 'q', r.n.why)); if (r.n.quiet) go.className = 'b'; li.append(a, bar(r.s), n, go); ul.append(li); } w.append(ul);
    } else { const e = el('div', 'e'), t = el('div'), a = el('a', 'b', 'See it with a made-up shop'); t.append(el('p', '', 'No client yet. When a shop says yes, tap its name below: the finished website is made from its draft at once, and this row tells you the next step until it is live.')); a.href = base + 'live/?example=1'; e.append(t, bar({ yes: false }), a); w.append(e); }
    const f = el('details'), ww = el('div', 'w'); f.append(el('summary', '', 'A shop said yes')); f.open = note === 'open';
    for (const i of night.filter((i) => !DS.find(list, { name: i.name, town: i.town, phone: '' })).slice(0, 8)) { const b = el('button', '', i.name); b.type = 'button'; b.append(el('span', '', i.trade + ', ' + i.town)); b.onclick = async () => { b.disabled = true; try { await yes(i, base); list = DS.read(); draw(); const x = [...box.querySelectorAll('h3')].find((y) => y.textContent === i.name); if (x) { x.tabIndex = -1; x.focus(); } } catch { b.disabled = false; ww.querySelector('.er')?.remove(); ww.prepend(el('p', 'er', 'That draft did not open. Try again, or add the shop on the client desk.')); } }; ww.append(b); }
    const o = el('a', 'b', 'Another shop'); o.href = base + 'portal/desk.html'; ww.append(o); f.append(ww); w.append(f); box.replaceChildren(w);
  };
  draw(); addEventListener('pageshow', (e) => { if (e.persisted) { try { list = DS.read(); draw(); } catch { /* keep what is there */ } } });
}
if (typeof document !== 'undefined') document.querySelectorAll('[data-live]').forEach(mount);
