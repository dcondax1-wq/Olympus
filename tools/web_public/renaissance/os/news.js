/* JARVIS speaks up by himself: a reminder, a job that is done, broke or needs his word (the engine's lines of level "tell", GET news?after=).
 *   one card      what it is, and what he can do about it: Yes / No, the choices, Done / In 10 minutes, Open. An urgent one and a question stay until he answers; the others go by themselves
 *   the voice     read aloud once, when nobody is speaking or listening; a question reads itself aloud too. His plain "yes" or "no" then answers it, no answer is no
 *   one window    of several open windows only one speaks (navigator.locks); what an earlier window showed is not said again
 * start(OS, { speak(text), open(kind, id), page() = the window that has his voice and microphone })          Tests: tests/test_news_page.cjs */
const D = document, W = window, KEY = 'jarvis.news', el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const NAME = { jarvis: 'JARVIS', friday: 'FRIDAY', edith: 'EDITH' }, wait = (ms) => new Promise((r) => setTimeout(r, ms));
const seen = (n) => { try { if (n) localStorage.setItem(KEY, n); return +localStorage.getItem(KEY) || 0; } catch (e) { return n || 0; } };
const CSS = `.jn{position:fixed;z-index:70;left:50%;top:calc(env(safe-area-inset-top,0px) + 70px);width:min(480px,calc(100vw - 24px));box-sizing:border-box;transform:translate(-50%,0);padding:14px 16px 12px;border-radius:16px;background:#08060e;color:#f4f1fb;box-shadow:0 0 0 1px rgba(168,120,255,.5),0 14px 44px rgba(0,0,0,.6);font:400 17px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;opacity:1;transition:opacity .22s ease,transform .22s ease}
.jn.off{opacity:0;transform:translate(-50%,-10px)}.jn b{display:block;font-size:15px;font-weight:600;letter-spacing:.06em;color:#c7a8ff;margin:0 0 3px}.jn p{margin:0;overflow-wrap:anywhere}.jn div{display:flex;flex-wrap:wrap;gap:8px;margin-top:11px}.jn button{min-height:44px;padding:8px 16px;border:0;border-radius:11px;background:rgba(168,120,255,.16);color:#f4f1fb;font:inherit;font-size:16px;cursor:pointer}.jn button.y{background:#8f5bff;color:#fff}.jn button:focus-visible{outline:2px solid #c7a8ff;outline-offset:2px}@media (hover:hover){.jn button:hover{background:rgba(168,120,255,.3)}.jn button.y:hover{background:#9d6fff}}@media (prefers-reduced-motion:reduce){.jn{transition:none}}`;

let OS, o, live = null, line = [], last = 0, quick = 0;
const busy = () => { const w = o.page(), h = w.__jhud, V = w.JVOICE; return !!(V && V.hearing) || !!(w.JASK && w.JASK.open && w.JASK.open()) || !!(h && !/^(idle|alert)$/.test(h.state)); };
/** once, when it is quiet; after a minute of talk it stays on the screen only */
async function aloud(text, card) { for (let i = 0; i < 60 && card.isConnected; i++) { if (!busy() && !D.hidden) { try { o.speak(text); } catch (e) { /* the words are there */ } return; } await wait(1000); } }
function away(card, now) { if (!card.isConnected) return; clearTimeout(card.t); card.classList.add('off'); setTimeout(() => { card.remove(); if (live === card) live = null; next(); }, now ? 0 : 230); }
function next() { if (live || !line.length) return; show(line.shift()); }
function show(m) {
  if (!D.getElementById('jnCss')) { const s = el('style', '', CSS); s.id = 'jnCss'; D.head.append(s); }
  const card = (live = el('section', 'jn off')), row = el('div'), a = m.asks, stay = !!a || m.urgent; card.setAttribute('role', stay ? 'alert' : 'status'); card.append(el('b', '', NAME[m.who] || 'JARVIS'), el('p', '', m.say), row);
  const add = (t, f, cls) => { const b = el('button', cls || '', t); b.type = 'button'; b.addEventListener('click', async () => { const r = f && (await f()); if (r && r.say) { card.querySelector('p').textContent = r.say; row.replaceChildren(); card.t = setTimeout(() => away(card), 3500); } else away(card); }); row.append(b); return b; };
  if (a && a.approval) { add('Yes', () => OS.post('approve', { id: a.approval, yes: true }), 'y'); add('No', () => OS.post('approve', { id: a.approval, yes: false })); }
  else if (a && a.choices.length) a.choices.slice(0, 4).forEach((c, i) => add(c.title, () => OS.run('mission_answer', { mission: a.mission, step: a.step, pick: c.id }), i ? '' : 'y'));
  if (/^Reminder: /.test(m.say) && m.kind === 'task') { add('Done', () => OS.run('task_done', { task: m.ref }), 'y'); add('In 10 minutes', () => OS.run('snooze', { until: 'in 10 minutes' })); }
  if (m.kind === 'mission' && o.open) add(a ? 'Look at it' : 'Open', () => { o.open(m.kind, m.ref); });
  add(a ? 'Later' : 'OK'); D.body.append(card); requestAnimationFrame(() => requestAnimationFrame(() => card.classList.remove('off')));
  if (a) OS.post('heard', { n: m.n }); aloud(a && a.approval && !/\?\s*$/.test(m.say) ? m.say + ' Yes or no?' : m.say, card);
  const rest = () => { clearTimeout(card.t); if (!stay) card.t = setTimeout(() => (card.matches(':hover, :focus-within') ? rest() : away(card)), 9000 + m.say.length * 60); }; rest();
  if (a) (async () => { while (card.isConnected) { await wait(3000); const r = D.hidden || !card.isConnected ? null : await OS.get('live?id=' + encodeURIComponent(a.mission)).catch(() => null); if (r && r.steps && !r.steps.some((s) => s.id === a.step && s.status === 'waiting')) away(card); } })();          // he answered somewhere else, or by voice
}
async function look() {
  if (quick) return; quick = 1;
  try {
    const from = Math.max(last, seen()), r = await OS.get('news' + (from ? '?after=' + from : '')).catch(() => null); if (!r || !r.n) return;
    if (from > r.n) { last = 0; try { localStorage.removeItem(KEY); } catch (e) { /* */ } return; }                                       // another engine, or a fresh one: start again
    last = r.n; seen(r.n); const now = Date.now() / 1000; for (const m of r.items) if (m.urgent || m.asks || now - m.at < 1800) line.push(m); next();
  } finally { quick = 0; }
}
export function start(os, opt = {}) {
  if (OS) return; OS = os; o = { page: () => W, speak: (t) => { const w = o.page(); if (w.JPAGE && w.JPAGE.say) w.JPAGE.say(t); else import('../../jarvis/say.js').then((m) => { let on = true; try { on = localStorage.getItem('jarvis.speak') !== 'off'; } catch (e) { /* on */ } if (on) m.say(t); }).catch(() => {}); }, open: W.JLIVE ? (k, id) => W.JLIVE.follow(id) : null, ...opt };
  const go = () => { look(); setInterval(() => D.hidden && OS.phone || look(), OS.phone ? 6000 : 3000); if (OS.on) OS.on((m) => { if (m.ev === 'moved') look(); }); D.addEventListener('visibilitychange', () => D.hidden || look()); return new Promise(() => {}); };
  if (navigator.locks) navigator.locks.request('jarvis-news', go).catch(() => {}); else go();
}
