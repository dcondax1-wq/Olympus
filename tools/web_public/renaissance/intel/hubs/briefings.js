// Hub 71, BRIEFINGS (lane d-mind): morning, evening, week and month, each a page to read; what they hold and in which order is his choice.
import { plural } from '../mind.js';
import * as B from '../briefs.js';
import { h, clear, lead, evidence, world, itemLine, tabs } from '../mindui.js';

const mins = (n) => `${plural(n, 'minute')} to read`;
export function readBrief(k, W) {
  const b = B.brief(k, W, W.briefPrefs), box = h('div', '', h('p', 'mi-when', `${b.when}. ${mins(b.minutes)}`), lead(b.head)); for (const x of b.sections) box.append(h('section', 'mi-sec', h('h3', '', x.title), h('div', 'mi-list', x.items.map(itemLine)), x.more ? h('p', 'mi-x', `${x.more} more there`) : null));
  if (b.empty.length) box.append(h('section', 'mi-sec', h('h3', '', 'Nothing to report'), h('p', 'mi-s', b.empty.map((x) => `${x.title}: ${x.none}`).join(' ')))); const seen = new Set(); box.append(evidence(b.sections.flatMap((x) => x.items.map((i) => i.src)).filter((x) => x && !seen.has(x.label) && seen.add(x.label)))); return box;
}
function custom(W, redraw) {
  const p = W.briefPrefs, ids = B.CATS.map((c) => c[0]), ord = () => [...p.order, ...ids.filter((i) => !p.order.includes(i))], ul = h('ul', 'mi-cust'), d = h('details', 'mi-sec', h('summary', 'mi-link', 'Choose what the briefings hold')); const save = () => { B.savePrefs(p); redraw(); };
  const draw = () => { clear(ul); ord().forEach((id, i, l) => { const nm = B.CATS.find((c) => c[0] === id)[1], mv = (to, t, n) => { const b = h('button', 'ic', t); b.type = 'button'; b.disabled = to < 0 || to >= l.length; b.style.opacity = b.disabled ? 0.3 : 1; b.setAttribute('aria-label', `${n}: ${nm}`); b.addEventListener('click', () => { const x = [...l]; x.splice(i, 1); x.splice(to, 0, id); p.order = x; save(); draw(); }); return b; }, c = h('input'); c.type = 'checkbox'; c.checked = !p.off.includes(id); c.setAttribute('aria-label', `Show ${nm}`); c.addEventListener('change', () => { p.off = c.checked ? p.off.filter((x) => x !== id) : [...p.off, id]; save(); }); ul.append(h('li', '', h('span', '', nm), mv(i - 1, '\u2191', 'Move up'), mv(i + 1, '\u2193', 'Move down'), h('label', '', c))); }); };
  const c = h('input'); c.type = 'checkbox'; c.checked = p.long; c.addEventListener('change', () => { p.long = c.checked; save(); }); draw(); d.append(h('p', 'mi-s', 'The top three get the most room. Saved on this phone.'), ul, h('label', 'mi-long', c, 'Longer briefings')); return d;
}
export default {
  id: 'briefings', range: false,
  async preview(el, core) { const W = await world(core), b = B.brief(B.kindNow(W), W, W.briefPrefs); el.append(h('div', 'mi mi-pv', h('b', '', b.head), h('small', '', `${b.title}, ${mins(b.minutes)}`))); },
  async mount(el, ctx) {
    const W = await world(ctx.core), root = h('div', 'mi'), body = h('div'), want = new URLSearchParams(location.search).get('brief'); this.el = el; let k = B.KINDS.some((x) => x[0] === want) ? want : B.kindNow(W); clear(el).append(root);
    const draw = () => { clear(body).append(readBrief(k, W)); }; root.append(tabs(B.KINDS, k, (x) => { k = x; draw(); }), body, custom(W, draw)); draw();
  },
  unmount() { if (this.el) clear(this.el); },
};
