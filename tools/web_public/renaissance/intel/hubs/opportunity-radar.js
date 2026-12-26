// Hub 64, OPPORTUNITY RADAR (lane d-mind): distance = effort, size = benefit. Each one: why, what it needs, effort, what is unsure.
import { opportunities } from '../judge.js';
import { plural } from '../mind.js';
import { h, s, clear, lead, kv, evidence, world, link } from '../mindui.js';

const RING = { minutes: 62, 'an hour': 116, days: 168 };
function radar(l, on) {
  const g = s('svg', { viewBox: '0 -22 400 422', class: 'mi-radar', role: 'group', 'aria-label': 'Radar: the closer to the middle, the less effort' }), id = 'mi-sg';
  g.append(s('defs', {}, s('linearGradient', { id, x1: 0, y1: 0, x2: 1, y2: 0 }, s('stop', { offset: 0, 'stop-color': 'var(--ac)', 'stop-opacity': 0 }), s('stop', { offset: 1, 'stop-color': 'var(--ac)', 'stop-opacity': .28 }))));
  for (const [k, r] of Object.entries(RING)) g.append(s('circle', { cx: 200, cy: 200, r: r + 20, class: 'rg' }), s('text', { x: 200, y: 200 - r - 26, 'text-anchor': 'middle' }, k.replace(/^./, (c) => c.toUpperCase())));
  g.append(s('path', { d: 'M200 200L388 200A188 188 0 0 0 362 104Z', fill: `url(#${id})`, class: 'sw' }));
  const at = {}; l.forEach((o, i) => { const same = l.filter((x) => x.effort === o.effort), k = same.indexOf(o), off = { minutes: 0.15, 'an hour': 1, days: 1.9 }[o.effort], a = off + (k / same.length) * Math.PI * 2 + 0.35, r = RING[o.effort] || 116, z = 15 + Math.min(11, Math.log10(1 + (o.gain || 0)) * 3), x = 200 + Math.cos(a) * r, y = 200 + Math.sin(a) * r; const n = s('g', { role: 'button', tabindex: 0, 'aria-label': `${i + 1}. ${o.title}` }, s('circle', { cx: x, cy: y, r: z, class: 'bl' }), s('text', { x, y: y + 5, class: 'bn' }, i + 1), s('circle', { cx: x, cy: y, r: 26, class: 'hit' })); at[i] = n; n.addEventListener('click', () => on(i)); n.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); on(i); } }); g.append(n); });
  return { g, mark(i) { Object.values(at).forEach((n, k) => (k === i ? n.setAttribute('data-on', '') : n.removeAttribute('data-on'))); } };
}
export default {
  id: 'opportunity-radar', range: false,
  async preview(el, core) { const l = opportunities(await world(core)); el.append(h('div', 'mi mi-pv', h('b', '', l[0] ? l[0].title : 'Nothing stands out'), h('small', '', l[0] ? l[0].benefit : 'It looks at your subscriptions, clients, tasks and tests'))); },
  async mount(el, ctx) {
    if (ctx.wide) ctx.wide(true);
    const W = await world(ctx.core), l = opportunities(W), root = h('div', 'mi'); clear(el).append(root); this.root = root;
    root.append(lead(l.length ? `${plural(l.length, 'opportunity', 'opportunities')} in reach` : 'Nothing stands out today', l.length ? 'The closer to the middle, the less work. A bigger dot, a bigger benefit.' : 'That can be good news, or too little on file.'));
    if (!l.length) { root.append(h('div', 'mi-acts', link('Add your costs', 'money.html', 'mi-btn is-main'), link('Open the Planner', 'planner.html', 'mi-btn'))); return; }
    const D = [], R = radar(l, (i) => { D.forEach((d, k) => { d.open = k === i; }); R.mark(i); D[i].scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); });
    const body = h('div'), split = h('div', 'mi-split', h('div', '', R.g), body); root.append(split);
    l.forEach((o, i) => { const d = h('details', 'mi-op', h('summary', '', h('span', 'no', i + 1), h('span', 'mi-t', o.title), h('span', 'gain', o.benefit)), h('div', '', kv([['Why', o.why], ['Next', o.next], ['Needs', o.needs], ['Effort', o.effort.replace(/^./, (c) => c.toUpperCase())], ['Unsure', o.unsure]]), evidence(o.evidence), o.href ? h('div', 'mi-acts', link('Open it', o.href, 'mi-btn')) : null)); D.push(d); d.addEventListener('toggle', () => { if (d.open) R.mark(i); }); body.append(d); }); D[0].open = true;
  },
  unmount() { if (this.root) this.root.remove(); },
};
