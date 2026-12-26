// 03 Evolution: Olympus as a river. Every day since the first saved change is one slice, thick = more work, split by area. Drag along it to
// read what was built that day; below, the pages in the order they were born, the decisions, and what still does not work.
import { where } from './_names.js?v=1';
import { h, s, hub, ops, dDay, dLong, n0, pl, src, sec, lead, peek, range, cols, href, more, reduced, plain, chore } from './ops-kit.js';
const SHADE = [1, 1, 1, 1, 1, 1, 1, 1];
function river(days, areas, pick) {
  const W = 1000, H = 300, n = days.length, mid = H / 2, keys = areas.map((a) => a[0]);
  // three-day average so the shape reads; the numbers below stay the real ones
  const sm = days.map((_, i) => Object.fromEntries(keys.map((k) => { let v = 0, c = 0; for (let j = Math.max(0, i - 1); j <= Math.min(n - 1, i + 1); j++) { v += days[j].a[k] || 0; c++; } return [k, Math.sqrt(v / c)]; })));
  const tot = sm.map((d) => keys.reduce((a, k) => a + d[k], 0)), mx = Math.max(1, ...tot), x = (i) => (n < 2 ? 0 : (i * W) / (n - 1));
  const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }), off = tot.map((t) => mid - (t / mx) * (mid - 8));
  keys.forEach((k, ki) => {
    const a = [], b = []; days.forEach((_, i) => { const hgt = (sm[i][k] / mx) * 2 * (mid - 8); a.push(`${x(i).toFixed(1)},${off[i].toFixed(1)}`); off[i] += hgt; b.unshift(`${x(i).toFixed(1)},${off[i].toFixed(1)}`); });
    svg.append(s('polygon', { points: a.concat(b).join(' '), class: 'ox-r' + ki, 'fill-opacity': SHADE[ki] }));
  });
  const line = h('i.ox-rline'), box = h('div.ox-river', { role: 'slider', tabindex: '0', 'aria-label': 'Day', 'aria-valuemin': 0, 'aria-valuemax': n - 1 }, svg, line);
  let at = n - 1;
  const set = (i) => { at = Math.max(0, Math.min(n - 1, i)); line.style.left = (n < 2 ? 100 : (at / (n - 1)) * 100) + '%'; box.setAttribute('aria-valuenow', at); box.setAttribute('aria-valuetext', dLong(days[at].d)); pick(days[at]); };
  const mv = (e) => { const r = box.getBoundingClientRect(); set(Math.round(((e.clientX - r.left) / r.width) * (n - 1))); };
  box.addEventListener('pointerdown', (e) => { box.setPointerCapture(e.pointerId); mv(e); }); box.addEventListener('pointermove', (e) => { if (e.buttons || e.pointerType === 'mouse') mv(e); });
  box.addEventListener('keydown', (e) => { const d = { ArrowLeft: -1, ArrowRight: 1, PageUp: -7, PageDown: 7 }[e.key]; if (d) { e.preventDefault(); set(at + d); } });
  return { box, set };
}
export default hub('olympus-evolution', 'Olympus evolution', 'olympus', 'evolution', async (el, ctx) => {
  const H = await ops('history'), J = await ops('jarvis'), R = range(ctx), days = (() => { const d = H.days.filter((x) => R.has(x.d)); return d.length > 3 ? d : H.days; })(), names = Object.fromEntries(H.areas);
  const first = H.days[0], last = H.days[H.days.length - 1];
  el.append(lead(`${H.days.length} days of building, ${n0(H.total)} saved changes`, `The first one on ${dLong(first.d)}. ${pl(H.pages.length, 'page')} on the map today.`));
  const out = h('div.ox-day', { 'aria-live': 'polite' });
  const rv = river(days, H.areas, (d) => {
    const top = Object.entries(d.a).sort((a, b) => b[1] - a[1]).slice(0, 3), born = H.pages.filter((p) => p.d === d.d);
    out.replaceChildren(h('p.ox-k', dLong(d.d)), h('p.ox-line2', pl(d.n, 'change')), h('p.ox-sub', 'Mostly ' + top.map(([k, v]) => `${names[k].toLowerCase().replace('jarvis', 'JARVIS')} (${v})`).join(', ')),
      born.length ? h('p.ox-p', h('b', 'New pages: '), born.map((p) => p.t).join(', ')) : '', h('div.ox-rows', d.s.filter((x) => !chore(x[1])).slice(0, 4).map(([, t]) => h('p.ox-row1', plain(t)))));
  });
  el.append(rv.box, h('div.ox-ends', h('span', dDay(days[0].d)), h('span', 'Drag to go back'), h('span', dDay(days[days.length - 1].d))), out,
    h('ul.ox-key', H.areas.map(([, n], i) => h('li', h('i.ox-r' + i, { style: { opacity: SHADE[i] } }), n))), src('recorded', 'the repository\'s history', H.at, 'The river uses a three-day average and a square-root height so quiet days stay visible. The numbers are exact.'));
  rv.set(days.length - 1);
  // half against half: what grew
  const mid = Math.floor(days.length / 2), sum = (l, k) => l.reduce((a, d) => a + (d.a[k] || 0), 0) / l.length, ch = H.areas.map(([k, n]) => [n, sum(days.slice(0, mid), k), sum(days.slice(mid), k)]).sort((a, b) => b[2] - b[1] - (a[2] - a[1]));
  el.append(sec('Where the work moved', 'Changes a day, first half against second half', h('div.ox-shift', ch.map(([n, a, b]) => h('p', h('span', n), h('b', a.toFixed(1) + ' to ' + b.toFixed(1)), h('i', { data: { s: b >= a ? 'up' : 'down' } }, b >= a ? 'more' : 'less')))), src('recorded', 'the repository\'s history', H.at)));
  const by = {}; for (const p of H.pages) (by[p.d] = by[p.d] || []).push(p);
  el.append(sec('When each page was born', null, h('ol.ox-births', Object.entries(by).reverse().map(([d, ps]) => h('li', h('time', dDay(d)), h('div', ps.map((p) => h('a', { href: href(p.p) }, h('b', p.t), h('small', p.x))))))), src('recorded', 'first save of each page on the map', H.at)));
  if (H.marks.length) el.append(sec('Rules and decisions', null, more(H.marks.slice().reverse(), (m) => h('details.ox-ev', h('summary', h('time', dDay(m.d)), h('span', m.t)), h('div', m.r && m.r !== m.t ? h('p.ox-p', m.r) : null, h('p.ox-src', where(m.f)))), 6), src('recorded', 'research/mnemosyne/registry.json', H.at)));
  const lim = H.gaps.map((g) => [g.t, g.x, g.f]); if (J && J.exam && J.exam.script) lim.unshift(['JARVIS on new questions', `${J.exam.script[0]} of ${J.exam.script[1]} right. He does far better on questions he has already been fixed for.`, 'docs/JARVIS_PROOF.md']);
  el.append(sec('What still does not work', null, h('div.ox-rows', lim.map(([t, x, f]) => h('div.ox-lim', h('b', t), h('p.ox-p', x), h('p.ox-src', where(f)))))));
}, async (el) => { const H = await ops('history'), d = H.days.slice(-30), w = H.days.slice(-7).reduce((a, x) => a + x.n, 0); peek(el, 'olympus', n0(w) + ' changes', 'in the last 7 days', cols(d.map((x) => x.n))); });
