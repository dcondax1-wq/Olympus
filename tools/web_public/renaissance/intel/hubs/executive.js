// Hub 69, EXECUTIVE READ (lane d-mind): a page to read in under five minutes, not a wall of tiles. His own dashboards (from the ask bar) are its second tab.
import { executive } from '../judge.js';
import { plural, P } from '../mind.js';
import { h, clear, lead, world, itemLine, spark, tabs } from '../mindui.js';
import { spaces } from './workspace.js';

const mins = (n) => `${plural(n, 'minute')} to read`;
const block = (t, l, empty) => (l.length || empty ? h('section', 'mi-sec', h('h3', '', t), l.length ? h('div', 'mi-list', l.map(itemLine)) : h('p', 'mi-s', empty)) : null);
const it = (x) => ({ text: x.line || x.title, sub: x.why, href: x.href });
function whole(W, R) {
  const E = executive(W, R, W.prefs), box = h('div', '', h('p', 'mi-when', `${P.dayLong(W.today)}. ${E.range.words.replace(/^./, (c) => c.toUpperCase())}. ${mins(E.minutes)}`), lead(E.head)), mv = [...E.up.map((x) => ({ ...x, c: 'mi-good', w: 'Better than before' })), ...E.down.map((x) => ({ ...x, c: 'mi-bad', w: x.series ? 'Worse than before' : 'Needs a decision, not a rescue' })), ...E.flat.map((x) => ({ ...x, line: `${x.label}: ${x.now}`, c: '', w: `About the same as before (${x.prev})` })), ...E.short.map((x) => ({ ...x, line: `${x.label}: ${x.now}`, c: '', w: 'Nothing earlier to compare with' }))];
  if (mv.length) box.append(h('div', 'mi-ledger', mv.map((x) => { const a = h('a', '', h('span', 'mi-t', x.line), h('span', 'mi-s ' + x.c, x.w), x.series ? spark(x.series, x.label) : null); a.href = x.href; return a; })));
  box.append(...[block('Needs you', E.need.map(it), 'Nothing is pressing.'), block('Decisions ahead', E.decisions.map((x) => ({ ...it(x), sub: x.unsure || x.why }))), block('What creates value', E.make.map(it)), block('What takes money and time', E.eat.map(it)), block('Unusual', E.anomalies.items.slice(0, 2).map(it), `${plural(E.anomalies.checked, 'check')}, nothing odd.`), E.bottleneck ? block('What holds you up', [{ text: E.bottleneck.title, sub: E.bottleneck.next, href: 'hub.html?id=bottlenecks' }]) : null, E.opportunity ? block('Worth a look', [{ text: E.opportunity.title, sub: `${E.opportunity.benefit}. ${E.opportunity.unsure}`, href: 'hub.html?id=opportunity-radar' }]) : null].filter(Boolean)); return box;
}
export default {
  id: 'executive',
  async preview(el, core) { const W = await world(core), E = executive(W, core.range, W.prefs); el.append(h('div', 'mi mi-pv', h('b', '', E.head), h('small', '', mins(E.minutes)))); },
  async mount(el, ctx) {
    this.el = el; this.k = this.k || (new URLSearchParams(location.search).has('ws') ? 'mine' : 'whole'); const W = await world(ctx.core), root = h('div', 'mi'), body = h('div'); clear(el).append(root);
    const draw = () => { clear(body).append(this.k === 'mine' ? spaces(W, ctx) : whole(W, ctx.range)); }; root.append(tabs([['whole', 'The whole picture'], ['mine', 'My dashboards']], this.k, (k) => { this.k = k; draw(); }), body); draw();
  },
  update(ctx) { return this.mount(this.el, ctx); },
  unmount() { this.k = null; if (this.el) clear(this.el); },
};
