/* WHAT THE PICTURE IS MADE FROM: everything ../jarvis/visuals-answer.js needs, ready before he asks, so the light comes with the words and not after them. Read only, all of it on this phone.
 *   choose(reply, question, monitors) -> a visual or null      also puts it on the reply (the words under it and "See it big" speak of the same picture)
 *   part(monitor) -> the picture of a part he tapped           first() -> the one thing that comes first, in his words, or null      why(task) -> why it matters, never a file to start
 * The engine's whole result (window.OS) carries more than the words that reach the page: the last ones are kept for the answer they belong to. Event 'jarvis:tasks' = his list changed.
 * While JARVIS speaks (jarvis:said from more.html, jarvis:words of the live talk) the part he names lights up.       Test: tests/test_jarvis_picture.mjs, tests/test_jarvis_holo.cjs */
import { apart } from '../jarvis/visuals-apart.js?v=2';
import { pictureFor, ofScreen, tasksOf, firstOf, nextOf } from '../jarvis/visuals-answer.js?v=4';
const W = window, HAVE = { items: [], trades: [], leads: [], rows: [] }; let kept = [], run0 = null;
const same = (s) => String(s || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
function wrap() {
  const O = W.OS; if (!O || O.__seen) return; O.__seen = true; run0 = O.run.bind(O); const keep = (p) => Promise.resolve(p).then((r) => { if (r && typeof r === 'object' && r.say) { kept.push(r); if (kept.length > 8) kept.shift(); } return r; });
  const say = O.say.bind(O), run = O.run.bind(O); O.say = (...a) => keep(say(...a)); O.run = (...a) => keep(run(...a)); tasks();
}
let busy = null; function tasks() { if (busy || !run0) return busy; busy = run0('task_list').then((r) => { if (r && Array.isArray(r.items)) { const k = JSON.stringify(r.items); if (k !== HAVE.k) { HAVE.k = k; HAVE.items = r.items; dispatchEvent(new Event('jarvis:tasks')); dispatchEvent(new Event('jarvis:next')); } } }).catch(() => 0).then(() => { busy = null; }); return busy; }
const saved = () => { try { return JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'); } catch (e) { return []; } }, list = () => tasksOf(HAVE.items, HAVE.items.length ? [] : saved());
async function files() {
  const j = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null); if (!HAVE.trades.length) { const t = await j('../trading/trades.json'), L = Array.isArray(t) ? t : (t && t.trades) || []; HAVE.trades = L.filter((x) => x && x.src === 'live'); }
  if (!HAVE.leads.length) { try { const m = await import('../jarvis/visuals.js'), v = await m.visualFor('Show my leads by town', { text: '' }, { get: (p) => j('../' + p) }), h = v && v.data && v.data.holo; if (h && h.kind === 'map') HAVE.leads = h.data.items; } catch (e) { /* no map */ } }
}
async function rows() { const J = W.JARVIS_SMART; if (!J || !J.now) return; try { const w = await J.now.world(); if (w && Array.isArray(w.rows)) HAVE.rows = w.rows; } catch (e) { /* the last ones stay */ } }
const idle = (f) => (W.requestIdleCallback ? requestIdleCallback(f, { timeout: 4000 }) : setTimeout(f, 1200));
addEventListener('olympus:os', () => { wrap(); idle(() => { files(); rows(); }); }); addEventListener('jarvis:smart', () => idle(rows)); addEventListener('ren:data', () => idle(rows)); for (const k of ['olympus:list', 'jarvis:reply']) addEventListener(k, () => tasks()); addEventListener('jarvis:ask', () => { kept = []; tasks(); if (!HAVE.rows.length) rows(); }); wrap(); if (W.OS) idle(() => { files(); rows(); });

export function choose(r, q, monitors) {
  const x = r || {}, text = String(x.text || x.say || ''), t = same(text), raw = kept.slice().reverse().find((k) => { return [k.say, k.detail].some((y) => { const s = same(y); return s.length > 2 && (t.includes(s.slice(0, 60)) || (t.length > 5 && s.includes(t.slice(0, 60)))); }); }) || null; let v = null; HAVE.last = { q, text, raw }; if (W.JRICH && W.JRICH.kind && !x.visual && !raw) return null;   /* an AI's own words are on the glass as they are: no second picture guessed out of them */
  try { v = pictureFor({ q, text, intent: x.intent, visual: x.visual, raw, tasks: list(), rows: HAVE.rows, screens: monitors, trades: HAVE.trades, leads: HAVE.leads, now: new Date() }); } catch (e) { v = null; } if (v && v.kind === 'deal' && v.id && v.data.value === undefined) { const h = holo(), c = h && [...h.cards, ...(h.shelf || [])].find((y) => y.v && y.v.id === v.id); if (c && typeof c.v.data.value === 'number') v.data = { ...v.data, value: c.v.data.value }; } if (r) { try { r.visual = v; } catch (e) { /* a frozen reply keeps its own */ } } return v;
}
export const part = (s) => { try { return ofScreen(s); } catch (e) { return null; } }, first = () => { try { return firstOf(list(), new Date()); } catch (e) { return null; } };
export const why = (f) => { const t = f && f.task, w = t ? String(t.why || '').replace(/\b\S+\.(?:bat|py|ps1|exe)\b/gi, '').trim() : ''; return w || (f ? [f.late ? 'It is still open on your list.' : 'It is the next thing on your list.', f.rest ? `${f.rest} more ${f.rest === 1 ? 'thing is' : 'things are'} due ${f.day}.` : ''].filter(Boolean).join(' ') : ''); };

/* the words he is saying light their part up */
const holo = () => { const r = W.JHOME && W.JHOME.room; return r && r.holo ? r.holo : null; }; let line = '';
addEventListener('jarvis:said', (e) => { const h = holo(), d = e.detail || {}; if (!h) return; if (d.end) { h.say(''); return; } h.say(d.text || ''); }); addEventListener('jarvis:words', (e) => { const h = holo(), d = e.detail || {}; if (!h || !/^(jarvis|he|model)$/i.test(d.who || '')) return; line = String(d.text || ''); h.say(line); if (d.done) setTimeout(() => h.say(''), 1600); });
/** what is inside a part of the picture (two fingers, a second tap, "take it apart") */
export const into = (v, i, hit) => { try { return apart(v, i, hit, { rows: HAVE.rows, trades: HAVE.trades, tasks: list() }); } catch (e) { return null; } };
W.JPICTURE = { choose, into, part, first, why, next: (n) => { try { return nextOf(list(), HAVE.screens, new Date(), n); } catch (e) { return []; } }, set screens(l) { HAVE.screens = l; dispatchEvent(new Event('jarvis:next')); }, have: HAVE };

/* a how-to stands in light: "next" brings the next step forward and he says it. Only while one stands there, so "next" means nothing else anywhere else */
const STEP = [[/^(?:ok(?:ay)?,? |jarvis,? |and )*(?:next(?: (?:step|one))?|(?:and )?(?:then|now)(?: what)?|what(?:'s| is) next|done|got it|(?:that is|that's) done|go on|keep going|continue)[, ]*(?:please|jarvis|sir)?[.!?]*$/i, 1], [/^(?:ok(?:ay)?,? |jarvis,? )*(?:go )?(?:back(?: (?:a|one) step)?|(?:the )?(?:previous|last) step|one (?:step )?back)[, ]*(?:please|jarvis)?[.!?]*$/i, -1], [/^(?:jarvis,? )*(?:say (?:that|it) again|repeat(?: (?:that|it|the step))?|what was that|again)[, ]*(?:please|jarvis)?[.!?]*$/i, 0]];
const step = (t) => { const h = holo(), s = h && h.step, k = s && STEP.find((x) => x[0].test(String(t || '').trim())); if (!k) return null; if (k[1] > 0 && s.at + 1 >= s.n) { h.drop(); return 'That was the last step.'; } const w = h.next(k[1] < 0 && !s.at ? 0 : k[1]).replace(/^(\d+)\. /, 'Step $1: '), box = w && document.getElementById('ansa'); if (box) box.textContent = w; return w || null; };          // the words under it go along
function hands() { const J = W.JHOLO; if (!J || J.__step || typeof J.hear !== 'function') return; const hear = J.hear; J.hear = (t) => step(t) || hear.call(J, t); J.__step = true; }
hands(); addEventListener('load', hands); for (const k of ['olympus:os', 'jarvis:smart', 'jarvis:reply', 'jarvis:show', 'jarvis:tasks']) addEventListener(k, hands);
