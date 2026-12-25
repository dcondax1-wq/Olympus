/* NEXT UP, the first line of Today: what is on now (until when) or what comes next (how soon). Since t-planner 2026-12-25 the day itself is drawn
 * once, by the ribbon under it (wcribbon.js); the arc that drew the same day a second time here is gone. It never shows an account or money. */
import * as C from './plancore.js?v=6';
import { h, icon, whereOf } from './planui.js?v=8';

const endOf = (x) => { const a = C.toMin(x.start), e = x.end ? C.toMin(x.end) : a + 30; return e > a ? e : a + 30; };
/** x = the item on now or next (null = nothing left); cur = it is on now; nd = its day; nx = what comes after the current one */
export function heroCard(day, T, x, cur, nd, nx, onopen) {
  const isT = day === T.day, late = isT && T.min >= 22 * 60;
  if (!x) return h('div', { class: 'wc-next none', id: 'wcNext', role: 'status' }, h('span', { class: 'nx' }, h('span', { class: 'k', text: isT ? 'Next up' : 'First up' }), h('b', { text: late ? 'That was the day' : isT ? 'The rest of today is yours' : 'Nothing scheduled yet' }),
    h('span', { class: 'wc-meta', text: late ? 'Anything left can move to tomorrow.' : 'Tap any free time below to fill it.' })));
  const w = whereOf(x), tmw = nd !== T.day, mins = (tmw ? 1440 : 0) + C.toMin(x.start) - T.min, until = cur ? C.fmtTime(C.toHm(endOf(cur))) : '';
  const range = C.fmtTime(x.start) + (x.end && x.kind !== 'econ' ? ' – ' + C.fmtTime(x.end) : '');
  const kw = cur ? 'Now' : isT ? (tmw ? 'Next up · Tomorrow' : 'Next up') : 'First up', big = cur ? `until ${until}` : isT ? `in ${C.fmtDur(mins)}` : C.fmtTime(x.start);
  const then = cur && nx ? `Then ${tmw ? 'tomorrow ' : ''}${C.fmtTime(nx.start)}: ${nx.title}` : '';
  return h('button', { type: 'button', class: 'wc-next' + (cur ? ' is-now' : ''), id: 'wcNext', onclick: onopen, 'aria-label': `${kw}: ${x.title}, ${big}, ${range}` },
    h('span', { class: 'nx' }, h('span', { class: 'k' }, kw, ' ', h('span', { class: 'big', text: big })), h('b', { text: x.title }),
      h('span', { class: 'wc-meta' }, h('span', { class: 'nw', text: range }), w.text ? h('span', { class: 'wh' }, icon(w.icon || 'pin'), w.text) : null), then ? h('span', { class: 'wc-meta then', text: then }) : null), icon('chev-r'));
}
