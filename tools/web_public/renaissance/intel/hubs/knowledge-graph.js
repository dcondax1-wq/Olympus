// 92 Knowledge graph: walk it, one note at a time. The middle is where you stand, its neighbours stand around it by group; or name two notes
// and see the chain of notes that joins them. (The whole map in 3D stays at graph.html.)
import { h, s, hub, site, href, n0, pl, src, sec, lead, find, peek, search } from './ops-kit.js';
let G = null;
async function load() {
  if (G) return G; const k = await site('renaissance/kgraph.json'), adj = k.n.map(() => []);
  for (let i = 0; i + 1 < k.e.length; i += 2) { const a = k.e[i], b = k.e[i + 1]; if (adj[a] && adj[b] && a !== b) { adj[a].push(b); adj[b].push(a); } }
  return (G = { k, adj: adj.map((x) => [...new Set(x)]), name: (i) => (k.g[k.n[i][2]][0] === 'hub' ? k.n[i][0].replace(/^[A-Z]{3,} (?=\S)/, '') : k.n[i][0]), grp: (i) => k.g[k.n[i][2]] || ['', 'Other'] });
}
// calendar and page notes touch everything, so a chain through them says nothing: they are used only when there is no other way
export function chain(g, a, b) { for (const strict of [true, false]) { const from = new Map([[a, -1]]), q = [a]; while (q.length) { const x = q.shift(); if (x === b) { const o = []; for (let i = b; i !== -1; i = from.get(i)) o.unshift(i); return o; } for (const y of g.adj[x]) { if (from.has(y)) continue; if (strict && y !== b && /^(day|week|month|hub|app)$/.test(g.grp(y)[0])) continue; from.set(y, x); q.push(y); } } } return null; }
export default hub('knowledge-graph', 'Knowledge graph', 'know', 'graph', async (el, ctx) => {
  const g = await load(), ids = g.k.n.map((_, i) => i), map = h('div'), info = h('div'), hits = h('div.ox-hits'), trail = h('div.ox-trail');
  let at = ids.slice().filter((i) => /strategy|finding/.test(g.grp(i)[0])).sort((a, b) => g.adj[b].length - g.adj[a].length)[0] || 0, grp = null, hist = [];
  const order = (l) => l.slice().sort((a, b) => g.adj[b].length - g.adj[a].length), cut = (t, n) => (t.length > n ? t.slice(0, n - 1).trim() + '…' : t);
  function step(i) { if (i !== at) hist = hist.concat(at).slice(-4); at = i; grp = null; draw(); }
  function draw() {
    const nb = order(g.adj[at]), by = {}; for (const i of nb) (by[g.k.n[i][2]] = by[g.k.n[i][2]] || []).push(i);
    const gs = Object.entries(by).sort((a, b) => b[1].length - a[1].length).slice(0, 8), W = 360, H = 330, cx = 180, cy = 165, svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ox-ego', role: 'group', 'aria-label': `${g.name(at)} and its ${nb.length} neighbours` });
    gs.forEach(([gi, l], n) => { const a = (n / gs.length) * Math.PI * 2 - Math.PI / 2, x = cx + Math.cos(a) * 118, y = cy + Math.sin(a) * 116, r = 13 + Math.min(17, Math.sqrt(l.length) * 2.2), on = grp === +gi; svg.append(s('line', { x1: cx, y1: cy, x2: x, y2: y, 'stroke-width': 1 + Math.min(5, l.length / 8) }));
      const c = s('g', { class: 'arm' + (on ? ' on' : ''), role: 'button', tabindex: 0, 'aria-label': `${g.k.g[gi][1]}, ${l.length}` }, s('circle', { cx: x, cy: y, r: Math.max(r, 24), class: 'hit' }), s('circle', { cx: x, cy: y, r }), s('text', { x, y: y + 5, 'text-anchor': 'middle', class: 'num' }, String(l.length)), s('text', { x, y: y + r + 15, 'text-anchor': 'middle' }, g.k.g[gi][1])); const f = () => { grp = +gi; draw(); }; c.addEventListener('click', f); c.addEventListener('keydown', (e) => { if (e.key === 'Enter') f(); }); svg.append(c); });
    svg.append(s('circle', { cx, cy, r: 30, class: 'me' }), s('text', { x: cx, y: cy + 5, 'text-anchor': 'middle', class: 'num' }, String(nb.length)));
    map.replaceChildren(svg); const N = g.k.n[at], l = grp == null ? nb.slice(0, 6) : by[grp] || [];
    trail.replaceChildren(...hist.map((i) => h('button', { type: 'button', onclick: () => { hist = hist.slice(0, hist.indexOf(i)); at = i; grp = null; draw(); } }, cut(g.name(i), 26))));
    info.replaceChildren(h('h2.ox-here', g.name(at)), h('p.ox-sub', `${g.grp(at)[1]}, joined to ${pl(nb.length, 'note')}`), N[6] ? h('p.ox-p', String(N[6]).replace(/\s*\((?:engine|tools|research|data|docs)\/[^)]*\)/g, '')) : '', h('h3', grp == null ? 'Most connected neighbours' : g.k.g[grp][1]), h('div.ox-rows', l.slice(0, 30).map((i) => h('button.ox-row', { type: 'button', onclick: () => step(i) }, h('span', g.name(i)), h('small', String(g.adj[i].length))))));
  }
  const pick = (q, f, box) => { box.replaceChildren(...(q.trim() ? find(ids, q, (i) => [g.name(i), g.k.n[i][6]]).slice(0, 6) : []).map((i) => h('button.ox-row', { type: 'button', onclick: () => { box.replaceChildren(); f(i); } }, h('span', g.name(i)), h('small', g.grp(i)[1])))); };
  const find1 = search(`Go to one of ${n0(ids.length)} notes`, (v) => pick(v, (i) => { find1.value = ''; step(i); }, hits));
  el.append(find1, hits, trail, map, info, src('recorded', 'renaissance/kgraph.json', g.k.asof));
  const two = [null, null], box = h('div'), ends = [0, 1].map((n) => { const hb = h('div.ox-hits'), i = search(n ? 'To this note' : 'From this note', (v) => { two[n] = null; pick(v, (x) => { two[n] = x; i.value = g.name(x); run(); }, hb); }); return h('div', i, hb); });
  function run() { if (two[0] == null || two[1] == null) return; const c = chain(g, two[0], two[1]); box.replaceChildren(c ? h('ol.ox-chain', c.map((i) => h('li', h('button', { type: 'button', onclick: () => { step(i); find1.scrollIntoView({ block: 'start' }); } }, h('b', g.name(i)), h('small', g.grp(i)[1]))))) : h('p.ox-none', 'No chain joins these two.')); }
  el.append(sec('How are two things joined?', 'The shortest chain', ends, box), h('a.ox-btn', { href: href('renaissance/graph.html') }, 'Open the whole map in 3D')); draw();
}, async (el) => { const g = await load(); peek(el, 'know', `${n0(g.k.n.length)} notes`, `${n0(g.k.e.length / 2)} links between them`); });
