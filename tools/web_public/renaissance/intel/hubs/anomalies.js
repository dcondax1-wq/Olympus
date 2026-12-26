// Hub 65, ANOMALIES (lane d-mind): calm by default. Only a value far outside its own past gets a line, and what is quiet on purpose is said so.
import { anomalies } from '../judge.js';
import { plural } from '../mind.js';
import { h, s, clear, lead, head, kv, evidence, world, link, itemLine } from '../mindui.js';

function strip(v, note) { const lo = Math.min(...v), hi = Math.max(...v), x = (q) => 12 + ((q - lo) / (hi - lo || 1)) * 336, last = v[v.length - 1], sv = s('svg', { viewBox: '0 0 360 58', class: 'mi-strip', role: 'img', 'aria-label': `The last ${v.length} days on one line, the newest marked` }, s('line', { x1: 0, x2: 360, y1: 26, y2: 26 })); v.slice(0, -1).forEach((q, i) => sv.append(s('circle', { cx: x(q), cy: 26 + (((i * 7) % 9) - 4) * 2.2, r: 4 }))); sv.append(s('circle', { cx: x(last), cy: 26, r: 7, class: 'now', 'data-note': note ? '' : null }), s('text', { x: Math.min(320, Math.max(36, x(last))), y: 54, 'text-anchor': 'middle' }, 'Newest')); return sv; }
export default {
  id: 'anomalies', range: false,
  async preview(el, core) { const a = anomalies(await world(core)); el.append(h('div', 'mi mi-pv', h('b', '', a.items[0] ? a.items[0].title : 'All calm'), h('small', '', a.items[0] ? a.items[0].how : `${plural(a.checked, 'check')}, nothing odd`))); },
  async mount(el, ctx) {
    const W = await world(ctx.core), a = anomalies(W), root = h('div', 'mi'); clear(el).append(root); this.root = root;
    root.append(lead(a.items.length ? `${plural(a.items.length, 'thing')} out of the ordinary` : 'All calm', `${plural(a.checked, 'check')} made against your own past. A value has to stand far outside it to show up here.`));
    const list = h('div'); list.style.marginTop = '22px'; root.append(list);
    for (const x of a.items) list.append(h('article', 'mi-an', h('p', 'mi-t', x.title), h('p', 'mi-s', x.why), x.series && x.series.length > 8 ? strip(x.series, x.tone === 'note') : null, kv([['How unusual', x.how], ['Why it matters', x.matters], ['Unsure', x.unsure]]), evidence(x.evidence), x.href ? link('Look closer', x.href) : null));
    if (a.calm.length) root.append(...head('Quiet on purpose', 'These would be alarms on another day.'), h('div', 'mi-list', a.calm.map((t) => itemLine({ text: t }))));
    if (a.series < 6) root.append(...head('It can watch more'), h('p', 'mi-s', `${plural(a.series, 'daily number')} on file so far. Tasks, focus, costs and calls join once you record about six weeks of them.`), h('div', 'mi-acts', link('Open the Planner', 'planner.html', 'mi-btn'), link('Open Money', 'money.html', 'mi-btn')));
  },
  unmount() { if (this.root) this.root.remove(); },
};
