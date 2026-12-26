// Hub 63, CONNECTIONS (lane d-mind): what moves together across his days. Always with the number of days, never "because".
import { P, connections, linkWords, LEVEL, MIN_DAYS, fmtVal, plural, daily, mine, src } from '../mind.js';
import { h, s, clear, lead, head, kv, evidence, world, link, itemLine } from '../mindui.js';

const AREA = { schedule: 'Schedule', habits: 'Habits', market: 'NQ', olympus: 'Olympus', planner: 'Tasks', focus: 'Deep work', agency: 'Agency', trading: 'Trading', money: 'Money' }, ORDER = Object.keys(AREA);
// the brief's own questions: which pair answers each, or what has to be recorded first
const ASKED = [
  ['Does my trading change on days with a heavy workload?', /^(meetings|events)~(trades\$|slips)/, 'account trades or journal notes'], ['Do I finish more important work when my morning is free?', /^freeam~bigtasks/, 'calendar entries and finished tasks with a priority or goal'],
  ['Do trading mistakes come more often on full days?', /^(meetings|events)~slips/, 'journal notes that say a trade was off the plan'], ['Does planning the day first help me finish work?', /^planned~|^tasks~planned/, 'a day plan written in the Planner, and finished tasks', true],
  ['Which clients pay most for the time I give them?', null, 'time per client. The Planner does not tie time to a client yet'], ['How much time does JARVIS save me?', null, 'how long the same job took by hand'], ['Do my AI costs grow faster than what they bring?', null, 'AI costs as their own entries on the Money page'], ['Which ads bring clients who stay?', null, 'an ad account and client end dates'], ['Which research brings the most useful finds?', null, 'a mark on each find that says it was used'],
];
function wheel(C, pick, on) {
  const sv = s('svg', { viewBox: '0 0 400 330', class: 'mi-wheel', role: 'group', 'aria-label': 'Areas and the links between them' }), has = new Set(C.series.map((x) => x.area)), pos = {};
  ORDER.forEach((k, i) => { const a = -Math.PI / 2 + (i / ORDER.length) * Math.PI * 2; pos[k] = [200 + Math.cos(a) * 122, 165 + Math.sin(a) * 122, a]; });
  const L = [...C.pairs].reverse(); for (const p of L) { if (p.level === 'none' && p !== pick) continue; const a = pos[p.a.area], b = pos[p.b.area]; if (!a || !b) continue; const el = s('path', { d: `M${a[0]} ${a[1]}Q200 165 ${b[0]} ${b[1]}`, class: 'ln', 'data-l': p.level, 'data-on': p === pick ? '' : null, 'stroke-width': 1.2 + Math.abs(p.rho) * 7 }); el.addEventListener('click', () => on(p)); sv.append(el); }
  for (const k of ORDER) { const [x, y, a] = pos[k], c = Math.cos(a), off = has.has(k) ? null : ''; sv.append(s('circle', { cx: x, cy: y, r: 6, class: 'nd', 'data-off': off }), s('text', { x: x + c * 14, y: y + Math.sin(a) * 18 + 4, 'text-anchor': c > 0.3 ? 'start' : c < -0.3 ? 'end' : 'middle', 'data-off': off, style: 'font-size:14.5px' }, AREA[k])); }
  return sv;
}
function dots(p) {
  const xs = p.pts.map((q) => q[0]), ys = p.pts.map((q) => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), yn = p.a.unit === 'yes/no', few = new Set(xs).size < 5, X = (v, i) => 14 + ((v - x0) / (x1 - x0 || 1)) * 332 + (few ? (((i * 37) % 23) - 11) * 1.7 + (v === x1 ? -20 : v === x0 ? 20 : 0) : 0), fy = new Set(ys).size < 12, Y = (v, i) => 126 - ((v - y0) / (y1 - y0 || 1)) * 108 + (fy ? ((i * 13) % 9) - 4 : 0);
  const sv = s('svg', { viewBox: '0 0 360 160', class: 'mi-dots', role: 'img', 'aria-label': `${p.n} days: ${p.a.label} across, ${p.b.label} up` }, s('line', { x1: 0, x2: 360, y1: 138, y2: 138 })); p.pts.forEach((q, i) => sv.append(s('circle', { cx: X(q[0], i).toFixed(1), cy: Y(q[1], i).toFixed(1), r: 4 })));
  sv.append(s('text', { x: 0, y: 156 }, yn ? 'No' : fmtVal(x0, p.a.unit)), s('text', { x: 180, y: 156, 'text-anchor': 'middle' }, p.a.label.length > 26 ? p.a.label.slice(0, 25) + '…' : p.a.label), s('text', { x: 360, y: 156, 'text-anchor': 'end' }, yn ? 'Yes' : fmtVal(x1, p.a.unit))); return sv;
}
function open(p, W) {
  const w = linkWords(p), m = Math.max(Math.abs(p.up.v), Math.abs(p.down.v), 1e-9), bar = (l, v, dim) => { const i = h('i'); i.style.width = `${Math.max(2, (Math.abs(v) / m) * 100)}%`; if (dim) i.dataset.dim = ''; return h('div', '', h('span', '', l), h('b', '', fmtVal(v, p.b.unit)), h('div', 'mi-bar', i)); }, chip = h('span', 'mi-chip', LEVEL[p.level]); chip.dataset.l = p.level;
  const two = p.a.unit === 'yes/no' ? ['On those days', 'On other days'] : [`${p.a.label} above usual`, 'Other days'];
  return h('div', '', chip, h('p', 'mi-t', w.title), h('div', 'mi-two', bar(two[0], p.up.v), bar(two[1], p.down.v, 1)), dots(p),
    kv([['Days', `${w.size}, ${P.dayShort(p.from)} to ${P.dayShort(p.to)}`], ['Strength', w.strength], ['Both halves', p.both ? 'The same direction in the first and the second half' : 'Not the same in both halves, so do not lean on it'], ['Chance', p.level === 'steady' ? 'Unlikely to be luck, even after counting every pair tried' : 'With this many pairs tried, one like this can turn up by luck'], ['Weekends', 'Already taken out: weekdays are compared with weekdays'], ['Not a cause', 'Together, not because. A third thing, such as a calm week, can move both']]), evidence([p.a, p.b].map((x) => (x.private ? mine(x.src) : src(W, x.src))).filter((x, i, l) => l.findIndex((y) => y.label === x.label) === i)));
}
export default {
  id: 'connections', range: false,
  async preview(el, core) { const W = await world(core), C = connections(W), p = C.pairs.find((x) => x.level !== 'none'); el.append(h('div', 'mi mi-pv', h('b', '', p ? linkWords(p).line : C.checked ? 'No link holds up yet' : 'Waiting for 20 shared days'), h('small', '', p ? `${LEVEL[p.level]}, ${p.n} days` : C.checked ? `${plural(C.checked, 'pair')} checked` : C.few.length ? `The closest pair has ${C.few[0].n}` : 'Starts with your Planner'))); },
  async mount(el, ctx) {
    if (ctx.wide) ctx.wide(true);
    const W = await world(ctx.core), C = connections(W), root = h('div', 'mi'), seen = C.pairs.filter((p) => p.level !== 'none'); clear(el).append(root); this.root = root;
    const n = C.steady, title = n ? `${plural(n, 'link')} ${n === 1 ? 'holds' : 'hold'} up so far` : seen.length ? 'One or two hints, nothing solid' : C.checked ? 'Nothing moves together yet' : 'Too few days to say';
    root.append(lead(title, C.checked ? `${plural(C.checked, 'pair')} of daily numbers were checked, the same day and the day after. The bar rises with every pair tried.` : `A link needs ${MIN_DAYS} days with both numbers. Use the Planner, focus timer and habits, and this fills itself.`));
    const side = h('div'), main = h('div'), split = h('div', 'mi-split', side, main); root.append(split);
    const card = h('section'), pic = h('div'), show = (p, go) => { clear(pic).append(wheel(C, p, (x) => show(x))); clear(card).append(open(p, W)); if (go) card.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
    side.append(pic); pic.append(wheel(C, null, (x) => show(x))); main.append(card); if (C.pairs.length) show(C.pairs[0]);
    if (C.pairs.length > 1) main.append(...head('Every pair, strongest first', 'Tap one to see its days.'), h('div', 'mi-list', C.pairs.filter((p) => !p.same).slice(0, 12).map((p) => { const w = linkWords(p), b = h('button', 'mi-row', h('span', 'mi-t', w.title), h('span', 'mi-s', `${LEVEL[p.level]}. ${w.size}${p.level !== 'none' && C.pairs.some((x) => x.same && x.a.area === p.a.area && x.b.area === p.b.area) ? '. The same thing shows in ' + plural(C.pairs.filter((x) => x.same && x.a.area === p.a.area && x.b.area === p.b.area).length, 'other pair') : ''}`)); b.type = 'button'; b.addEventListener('click', () => show(p, true)); return b; })));
    main.append(...head('What you wanted to know', 'Your own questions, and where each one stands.'), h('div', 'mi-list', ASKED.map(([q, rx, needs, any]) => { const p = rx && C.pairs.find((x) => rx.test(x.id)), f = rx && C.few.find((x) => rx.test(x.id)), t = p ? (p.level === 'none' ? `No link seen in ${p.n} days` : `${LEVEL[p.level]}: ${linkWords(p).line}`) : f ? (f.flat ? `${f.n} days, but one of the two hardly ever changes` : `${f.n} of ${MIN_DAYS} days on file`) : any && daily(W).some((d) => d.id === 'planned') ? 'Both sit in the Planner, so they are not compared as two areas' : `Needs ${needs}`; const b = h(p ? 'button' : 'div', 'mi-row', h('span', 'mi-t', q), h('span', 'mi-s', t)); if (p) { b.type = 'button'; b.addEventListener('click', () => show(p, true)); } return b; })));
    if (C.few.length) main.append(...head('Close to 20 days'), h('div', 'mi-list', C.few.filter((f) => !f.flat).slice(0, 5).map((f) => itemLine({ text: `${f.a.label} and ${f.b.label}`, sub: `${f.n} of ${MIN_DAYS} days` }))));
    if (!W.me.any) main.append(h('div', 'mi-acts', link('Open the Planner', 'planner.html', 'mi-btn is-main')));
  },
  unmount() { if (this.root) this.root.remove(); },
};
