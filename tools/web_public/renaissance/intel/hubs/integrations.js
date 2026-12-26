// 06 Integrations: the patch bay. Each outside service is one cable: what comes in, what goes out, what it may do, when it last worked.
import { h, hub, ops, pcPost, phone, phoneRaw, T, ago, pl, src, sec, lead, light, chips, peek, own } from './ops-kit.js';
const GROUP = { machine: 'Your machine', market: 'Markets', public: 'Public records', ai: 'AI brains', platform: 'Platform', personal: 'Private, on this phone' };
/** which AI keys and private links this phone holds. The key itself is never read into the page, only whether there is one. */
export function links() {
  const sm = phone('jarvis.smart', {}) || {}, ks = sm.keys || sm, has = (p) => typeof ks[p] === 'string' && ks[p].trim().length > 8, keys = Object.fromEntries(['groq', 'gemini', 'openrouter', 'anthropic'].map((p) => [p, has(p)]));
  let g = false; try { g = Object.keys(localStorage).some((k) => /^ren\.(google|gcal|personal\.google)/.test(k)); } catch (_) { /* none */ }
  return { ...keys, on: sm.on !== false, google: g, obsidian: !!phoneRaw('jarvis.vault') };
}
export async function wires() {
  const [I, post] = await Promise.all([ops('integrations'), pcPost()]), L = links(), pt = post && T((post.reporter && post.reporter.t) || post.t);
  return { at: I.at, items: I.items.map((x) => { let at = x.at, st, say; const p = x.proof.split(':');
    if (p[0] === 'phone') { const on = !!L[p[1]]; st = on ? 'ok' : 'off'; say = on ? 'Connected on this phone' : 'Not connected here'; }
    else { if (p[0] === 'live') at = pt; const old = at ? (Date.now() - T(at)) / 36e5 : null; st = old == null ? 'off' : old <= x.max ? 'ok' : 'warn'; say = old == null ? 'Quiet' : 'Worked ' + ago(at); }
    return { ...x, at, st, say }; }) };
}
export default hub('integrations', 'Integrations', 'olympus', 'wires', async (el) => {
  const W = await wires(), on = W.items.filter((x) => x.st === 'ok'), old = W.items.filter((x) => x.st === 'warn'), off = W.items.filter((x) => x.st === 'off');
  el.append(lead(`${on.length} of ${W.items.length} connections are working`, old.length ? 'Older than they should be: ' + old.map((x) => x.n).join(', ') : off.length ? `${pl(off.length, 'connection')} off or quiet on this phone` : 'All of them'));
  const box = h('div.ox-bay'); let f = 'all';
  const draw = () => box.replaceChildren(...Object.entries(GROUP).map(([k, n]) => { const l = W.items.filter((x) => x.k === k && (f === 'all' || x.st === f)); return l.length ? h('section', h('h3', n), l.map((x) => h('details', { data: { s: x.st } }, h('summary', h('i.ox-jack'), h('b', x.n), h('span', x.say), h('i.ox-cable')),
    h('dl', [['Comes in', x.in], ['Goes out', x.out === '-' ? 'Nothing' : x.out], ['May do', x.acc], x.note ? ['Note', x.note] : null, ['Proof', x.proof === 'history' ? 'The newest saved change' : /^(phone|live):/.test(x.proof) ? (x.proof.startsWith('phone') ? 'This phone' : 'The PC\'s status post') : x.proof]].filter(Boolean).map(([a, b]) => [h('dt', a), h('dd', b)])))) ) : null; }).filter(Boolean));
  draw();
  el.append(chips([['all', 'All', W.items.length], ['ok', 'Working', on.length], ['warn', 'Old', old.length], ['off', 'Off', off.length]], 'all', (v) => { f = v; draw(); }), box, src('recorded', 'the newest date in each service\'s own file', W.at, 'A connection counts as working when its newest data is younger than it should ever be. No key is shown or sent.'));
}, async (el) => { const W = await wires(), on = W.items.filter((x) => x.st === 'ok').length, o = W.items.find((x) => x.st === 'warn'); peek(el, 'olympus', `${on} of ${W.items.length} working`, o ? `${o.n} is older than it should be` : 'Nothing is overdue', h('div.ox-ticks', W.items.map((x) => h('i', { data: { s: x.st } })))); });
