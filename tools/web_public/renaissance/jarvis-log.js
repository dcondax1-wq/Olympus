/* HIS TALKS WITH JARVIS, AND WHAT TO ASK NEXT (the JARVIS page, wave 12-26). No DOM, no network: the logic only.
 *   createLog({ storage, now }) -> { list(), add({ q, a, from, links }), remove(id) -> undo(), clear() -> undo(), find(text), days(list), talk(), on, keep(bool) }
 *       kept on this phone only (localStorage 'jarvis.log.v1'): MAX talks, KEEP days. The page never hands a private answer here (notes, bills, Google, Personal).
 *       An answer is what was true at that minute: each one keeps its time and its source, and "Ask again" gets today's number.
 *   hourOf(ms) -> { h, day, date, part, words } in New York          "Saturday evening"
 *   hourly(base, ms, asked) -> [{ q, why }]    up to 5: the most pressing one first (jarvis-brief.js questionsOf), then what fits this hour, then the rest
 *   match(text, log, base) -> [{ q, why, id? }]    while he types: his own questions first, then BANK (every one of them has an answer in his files)
 * Test: tests/test_w26_j-room.mjs (runs every BANK and HOURS question through the real JARVIS). */
export const KEY = 'jarvis.log.v1', OFF = 'jarvis.log.off', MAX = 150, KEEP = 60, GAP = 45 * 60e3;
const arr = (x) => (Array.isArray(x) ? x : []), str = (x, n) => String(x == null ? '' : x).trim().slice(0, n);
/** the same words without a key, a password or a card number in them: nothing of that kind is kept on this device (the rules of core/planner.py unkey) */
const KEYS = /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*|\b(?:sk-[\w-]{12,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|gsk_\w{20,}|[rs]k_(?:live|test)_\w{10,}|AIza[\w-]{30,}|AQ\.[\w-]{20,}|AKIA\w{16}|xox[abprs]-[\w-]{10,}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+)/g,
  PASS = /\b(pass(?:word|code|phrase)|pin(?: code)?|(?:api|access|secret|private)[ _-]?key)((?: for [\w. ]{1,30}?)?\s*(?:\bis\b|\bwas\b|=|:)\s*["'`]?)(?!\[|(?:a|an|the|not|in|on|now|ok|okay|wrong|right|set|saved|gone|only|needed|missing|typed|kept|still|there|here|from|for|to|at|by|never|always|required|correct|invalid|expired|what|why|where|how|it|that|this|and|or|no|yes)\b)[^\s"'`,;]{4,}/gi;
const luhn = (n) => n.replace(/\D/g, '').split('').reverse().reduce((s, x, i) => s + (i % 2 ? (x * 2 > 9 ? x * 2 - 9 : x * 2) : +x), 0) % 10 === 0;
export const hide = (s) => String(s == null ? '' : s).replace(KEYS, '[hidden]').replace(PASS, '$1$2[hidden]').replace(/\b\d{3}-\d{2}-\d{4}\b/g, '[hidden]').replace(/\b\d(?:[ -]?\d){12,18}\b/g, (n) => (luhn(n) ? '[hidden]' : n));
const SKIP = /^(yes|no|yep|nope|ok(ay)?|stop|cancel|undo|mute|unmute|thanks?( you)?|(set ?up|turn (on|off)) (the )?(smart|ai).*)[.!?]*$/i;

export function createLog(o) {
  const st = (o && o.storage) || null, now = (o && o.now) || Date.now; let L = null, n = 0, was0 = null;
  const load = () => { let x0 = null; try { x0 = st.getItem(KEY); } catch (e) { /* closed */ } if (L && x0 === was0) return L; was0 = x0;      // another page, or "forget that", wrote since: what is gone stays gone
    try { L = arr(JSON.parse(x0 || '[]')).filter((x) => x && typeof x.q === 'string' && typeof x.a === 'string' && Number.isFinite(x.t)); } catch (e) { L = []; } L = L.filter((x) => now() - x.t < KEEP * 864e5).slice(0, MAX); return L; };
  const save = () => { for (let k = 0; k < 4; k++) { try { if (L.length) st.setItem(KEY, JSON.stringify(L)); else st.removeItem(KEY); was0 = st.getItem(KEY); return true; } catch (e) { L = L.slice(0, Math.floor(L.length / 2)); } } return false; };   // the phone is full: the oldest go first
  const on = () => { try { return st.getItem(OFF) !== '1'; } catch (e) { return false; } };
  /* "stop remembering", "off the record": ../jarvis/knows.js writes the mark (1, or a time until which nothing is kept) */
  const still = () => { try { const v = st.getItem('jarvis.learn.off'); return v === '1' || +v > now(); } catch (e) { return false; } };
  const api = {
    get on() { return on(); },
    keep(v) { try { if (v) st.removeItem(OFF); else st.setItem(OFF, '1'); } catch (e) { /* not kept */ } },
    list: () => load().slice(),
    add(x) {
      const q = str(hide(x && x.q), 200), a = str(hide(x && x.a), 1500); if (!q || !a || SKIP.test(q) || !on() || still()) return null; load();
      const links = arr(x.links).filter((l) => l && typeof l.href === 'string' && typeof l.label === 'string').slice(0, 2).map((l) => ({ href: l.href.slice(0, 200), label: l.label.slice(0, 40) }));
      const same = L.findIndex((y) => y.q.toLowerCase() === q.toLowerCase() && now() - y.t < 10 * 60e3); if (same >= 0) L.splice(same, 1);   // asked twice in ten minutes = one line, the newest answer
      const r = { i: now().toString(36) + (n++).toString(36), t: now(), q, a }; if (x.from) r.f = str(x.from, 120); if (links.length) r.l = links; L.unshift(r); L = L.slice(0, MAX); save(); return r;
    },
    remove(id) { load(); const was = L.slice(); L = L.filter((x) => x.i !== id); save(); return () => { L = was; save(); }; },
    clear() { load(); const was = L.slice(); L = []; save(); return () => { L = was; save(); }; },
    find(t) { const w = str(t, 80).toLowerCase().split(/\s+/).filter(Boolean); return load().filter((x) => { const s = `${x.q} ${x.a}`.toLowerCase(); return w.every((k) => s.includes(k)); }); },
    /** this talk: the turns since the last pause of 45 minutes, newest first */
    talk() { const out = []; let t = now(); for (const x of load()) { if (t - x.t > GAP) break; out.push(x); t = x.t; } return out; },
    days(list) { const out = []; for (const x of arr(list)) { const d = dayOf(x.t, now()), g = out[out.length - 1]; if (g && g.day === d) g.items.push(x); else out.push({ day: d, items: [x] }); } return out; },
  };
  return api;
}

/* ------------------------------------------------------------------ the hour, in New York */
const fmt = (o) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', ...o });
export const timeOf = (ms) => fmt({ hour: 'numeric', minute: '2-digit' }).format(ms).replace(/\u202f/g, ' ');
const iso = (ms) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(ms);
export function hourOf(ms) {
  const h = +fmt({ hour: '2-digit', hourCycle: 'h23' }).format(ms), day = fmt({ weekday: 'long' }).format(ms), part = h < 5 ? 'night' : h < 12 ? 'morning' : h < 17 ? 'afternoon' : h < 22 ? 'evening' : 'night';
  return { h, day, date: iso(ms), part, words: `${day} ${part}` };
}
export function dayOf(t, now) {
  const a = iso(t), b = iso(now), n = Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
  return n <= 0 ? 'Today' : n === 1 ? 'Yesterday' : n < 7 ? fmt({ weekday: 'long' }).format(t) : fmt({ weekday: 'short', month: 'short', day: 'numeric' }).format(t).replace(',', '');
}

/* ------------------------------------------------------------------ the questions */
export const HOURS = {
  today: ['What should I do today?', 'Your plan and your planner'], plan: ['Plan my day', 'Your open tasks, put on the clock'], news: ['Any big news today?', 'The high-impact calendar'],
  changed: ['What changed since yesterday?', 'New on Olympus'], call: ['Who should I write to first?', 'The hot leads for the agency'], leads: ['How many hot leads do I have?', 'From the lead list'],
  vix: ['What is the VIX?', 'And the NQ points it means in a day'], gamma: ['What does the gamma hub say?', 'Calm or wild, from dealer gamma'],
  week: ['How did this week go?', 'Every account, won and lost'], next: ["What's on next week?", 'Deadlines, news and your planner'],
  tomorrow: ['Plan my tomorrow', 'Your open tasks, put on the clock'], due: ['What is due tomorrow?', 'Tasks and big news'], open: ['When does the market open?', 'NQ, New York time'],
};
/** what fits this hour, best first */
export function fits(ms) {
  const { h, day } = hourOf(ms), sat = day === 'Saturday', sun = day === 'Sunday';
  if (h < 5 || h >= 22) return ['due', 'tomorrow'];
  if (sat) return h < 17 ? ['week', 'plan', 'next'] : ['week', 'next', 'tomorrow'];
  if (sun) return h < 17 ? ['next', 'plan', 'open'] : ['next', 'open', 'tomorrow'];
  if (h < 9) return ['today', 'news', 'changed']; if (h < 12) return ['call', 'today', 'vix']; if (h < 17) return ['call', 'vix', 'gamma'];
  return day === 'Friday' ? ['week', 'next', 'tomorrow'] : ['tomorrow', 'due', 'changed'];
}
export function hourly(base, ms, asked) {
  const b = arr(base).filter((x) => x && x.q), done = arr(asked).map((x) => String(x).toLowerCase()), hour = fits(ms).map((k) => ({ q: HOURS[k][0], why: HOURS[k][1] }));
  const all = [...b.slice(0, 1), ...hour.slice(0, 2), ...b.slice(1), ...hour.slice(2)], seen = {}, uniq = all.filter((x) => !seen[x.q.toLowerCase()] && (seen[x.q.toLowerCase()] = 1));
  const fresh = uniq.filter((x) => !done.includes(x.q.toLowerCase())); return fresh.concat(uniq.filter((x) => !fresh.includes(x))).slice(0, 5);
}
export const BANK = ['How are my accounts?', 'How close is ATLAS to payout?', 'Is Zlarior 25K #2 in danger?', 'How much room does ATLAS have?', 'What should I do today?', 'What is waiting on me?', 'When does trading come back?', 'Is the bot running?', 'How did my last trades go?', 'How did this week go?',
  "What's on this week?", "What's on next week?", 'Any big news today?', 'What is due tomorrow?', 'Plan my day', 'Plan my tomorrow', 'What is on my planner?', 'What bills are due?', 'Who should I write to first?', 'How many hot leads do I have?', 'What does the gamma hub say?', 'What is the VIX?',
  'When does the market open?', 'What changed since yesterday?', 'What are the odds on ATLAS?', 'What is the profit target on the 50K?', 'Which accounts need a trade by Monday?'];
const norm = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9$# ]+/g, ' ').replace(/\s+/g, ' ').trim();
export function match(text, log, base) {
  const t = norm(text), w = t.split(' ').filter(Boolean); if (!w.length) return [];
  const score = (q) => { const s = norm(q), ws = s.split(' '); if (s === t) return 0; if (!w.every((k, i) => ws.some((x) => (i === w.length - 1 ? x.startsWith(k) : x === k || (k.length > 3 && x.startsWith(k)))))) return 0; return s.startsWith(t) ? 3 : ws.some((x) => x.startsWith(w[0])) ? 1 : 0; };
  const seen = {}, out = [], add = (q, why, plus) => { const k = norm(q), v = score(q); if (!v || seen[k]) return; seen[k] = 1; out.push({ q, why, v: v + plus }); };
  arr(log).forEach((x, i) => { if (x.q.length <= 80) add(x.q, 'You asked this before', i < 30 ? 1.5 : 1); }); arr(base).forEach((x) => add(x.q, x.why, 1)); BANK.forEach((q) => add(q, '', 0));
  return out.sort((a, b) => b.v - a.v).slice(0, 4).map(({ q, why }) => ({ q, why }));
}
