/* THE WORDS OVER THE HORIZON, the first line of Today: what is on now (until when) or what comes next (how soon). The picture under them is
 * wcdawn.js (h-planner 2026-12-25). It never shows an account or money. */
import * as C from './plancore.js?v=7';
import { h, icon, whereOf, localEpoch } from './planui.js?v=9';

const endOf = (x) => { const a = C.toMin(x.start), e = x.end ? C.toMin(x.end) : a + 30; return e > a ? e : a + 30; };
/** x = the item on now or next (null = nothing left); cur = it is on now; nd = its day; nx = what comes after the current one */
export function heroCard(day, T, x, cur, nd, nx, onopen) {
  const isT = day === T.day, late = isT && T.min >= 22 * 60, line = (t) => h('b', { class: 'hs-line', text: t });
  if (!x) return h('div', { class: 'dw-w none', id: 'wcNext', role: 'status' }, line(late ? 'That was the day' : isT ? 'The rest of today is yours' : 'Nothing planned yet'),
    h('span', { class: 'hs-sub', text: late ? 'Anything left can move to tomorrow.' : 'Drag along the horizon to plan an hour.' }));
  const w = whereOf(x), tmw = nd !== T.day, mins = Math.max(0, Math.round((localEpoch(nd, x.start) - Math.floor(T.ms / 6e4) * 6e4) / 6e4)), until = cur ? C.fmtTime(cur.ends || C.toHm(endOf(cur))) : '';   // a night shift: its real end, not midnight
  const range = C.fmtTime(x.start) + (x.end && x.kind !== 'econ' ? ' – ' + C.fmtTime(x.ends || x.end) : '');
  const kw = cur ? 'Now' : isT ? (tmw ? 'Next up · Tomorrow' : 'Next up') : 'First up', big = cur ? `until ${until}` : isT ? `in ${C.fmtDur(mins)}` : C.fmtTime(x.start);
  const then = cur && nx ? `Then ${tmw ? 'tomorrow ' : ''}${C.fmtTime(nx.start)}: ${nx.title}` : '';
  return h('button', { type: 'button', class: 'dw-w' + (cur ? ' is-now' : ''), id: 'wcNext', onclick: onopen, 'aria-label': `${kw}: ${x.title}, ${big}, ${range}` },
    h('span', { class: 'hs-k' }, kw, ' ', h('span', { class: 'big', text: big })), line(x.title),
    then ? h('span', { class: 'hs-sub', text: then }) : h('span', { class: 'hs-sub' }, h('span', { class: 'nw', text: range }), w.text ? h('span', { class: 'wh' }, icon(w.icon || 'pin'), w.text) : null));
}
