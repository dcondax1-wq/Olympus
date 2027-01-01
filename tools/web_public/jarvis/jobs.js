// JARVIS hands work to Claude and hears back (owner 2026-12-30: "How can it be a real life Jarvis like the one in Iron Man?" ... "work on it overnight").
//   "have Claude fix the chart colors" · "work on a logo for the agency tonight" · "research roofing leads while I sleep"      -> one note in his PRIVATE vault: "Jobs for Claude/<day time words>.md"
//   "what is Claude working on?" · "did Claude finish?" · "how is the logo job going?"                                         -> the answers Claude wrote ("Claude/Jobs/<the same name>.md")
//   "cancel that job" · "take the logo job back"
// Claude reads the box at the start of every chat (6:41 AM ET, python tools/obsidian_claude.py read) and in the evening run (8:47 PM ET, research/runner/JOBS.md) and writes the answer with `job`. A job is his own words and nothing else: never a page's or a model's.
// Here nothing trades, sends, pays or arms: such a job is refused before it is written. Without the vault key it waits on this phone and he can open Claude with the words himself.
//   createJobs({ note(path, text, opts), vault() -> { repo, token, branch }, fetch, now, storage }) -> { id, match(text), ask(text, { last }), jobs(), news() }
// Tests: node tests/test_jarvis_jobs.mjs
import { safe } from './now.js?v=12';

const KEY = 'jarvis.jobs', DIR = 'Jobs for Claude/', BACK = 'Claude/Jobs/', API = 'https://api.github.com';
const flat = (s) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim(), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1), cut = (s, n) => (s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…');
const HEY = String.raw`(?:(?:hey|ok|okay|yo|please|jarvis|alright|and|then|so)[ ,]+)*(?:(?:can|could|would|will) you (?:please )?)?`;
const LATER = String.raw`(?:over ?night|to ?night|while i(?:'m| am)? (?:sleep(?:ing)?|asleep|at work|away|out|gone)|by (?:the )?(?:morning|tomorrow(?: morning)?|6 ?a\.?m\.?)|before i wake up|for (?:the )?morning)`;
const NEW = [
  new RegExp(`^${HEY}(?:have|get|ask|tell|let|make|want)\\s+claude\\s+(?:to\\s+)?(?!what|how|why|who|when|where|if|whether|about|is|are|does|did)(.+)$`, 'i'),
  new RegExp(`^${HEY}(?:give|hand|send|pass|leave) (?:this |that |it )?(?:to )?claude(?: (?:this|a) (?:job|task))?[:,]?\\s+(?:to\\s+)?(.+)$`, 'i'),
  new RegExp(`^${HEY}(?:new )?(?:job|task|work) for claude[:,]?\\s+(.+)$`, 'i'),
  new RegExp(`^${HEY}(?:work on|start (?:working )?on|build|make|design|research|find(?: out)?|look into|write|draft|fix|improve|prepare|test|figure out|come up with|plan)\\b(?=.*\\b${LATER})(.+)$`, 'i'),
];
const LIST = /\b(?:what(?:'s| is| has) claude (?:working on|doing|done|made|finished|got)|(?:did|has|is) claude (?:finish\w*|done|start\w*|working|busy|answer\w*)|(?:claude'?s?|my|the|any|open) jobs?\b(?=.*\b(?:list|status|open|done|waiting|for claude|going|look\w*)|\W*$)|jobs? for claude\W*$|how(?:'s| is| are) (?:the |my )?(.+?) jobs? (?:going|coming|doing|looking))/i;
const DROP = /^(?:please |jarvis,? |ok |no,? |actually,? )*(?:cancel|take back|drop|remove|delete|forget|stop|scrap)\b.*\b(?:job|claude)\b|^(?:please |jarvis,? )*take (?:the |that |my )?.*\bjob\b.*\bback\W*$/i;
// the lines no job may cross; the owner does these himself
const HANDS = /\b(?:buy|sell|short|go long|arm|re-?arm|flatten|place|enter|size up|double)\b.*\b(?:trades?|orders?|positions?|contracts?|micros?|m?nq|m?es|bots?|atlas|zlarior|lit|accounts?|evals?)\b|\bturn (?:on )?(?:the )?(?:trading|bots?|strateg\w+)(?: back)? on\b|\bturn on (?:the |my )?(?:trading|bots?|strateg\w+)\b/i;
const SENDS = /\b(?:e-?mail|text|message|call|dm|post|publish|send|pay|buy|order|sign (?:me )?up|apply|wire|transfer|delete)\b/i;

export function createJobs(o = {}) {
  const W = globalThis, now = o.now || (() => Date.now()), LS = o.storage || W.localStorage, get = () => { try { return JSON.parse(LS.getItem(KEY)) || []; } catch (e) { return []; } }, put = (L) => { try { LS.setItem(KEY, JSON.stringify(L.slice(-40))); } catch (e) { /* this visit only */ } };
  const vault = o.vault || (() => { try { return JSON.parse(LS.getItem('jarvis.vault')) || {}; } catch (e) { return {}; } }), note = o.note || ((...a) => (W.OlyJournal ? W.OlyJournal.note(...a) : { ok: false }));
  const linked = () => { const v = vault(); return !!(v && v.token && v.repo); }, wait = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((ok) => setTimeout(() => ok(null), ms))]);
  const et = (t) => { const p = {}; for (const x of new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(t))) p[x.type] = x.value; return { day: `${p.year}-${p.month}-${p.day}`, clock: `${p.hour}${p.minute}` }; };
  const reply = (text, more = {}) => ({ text, say: text, intent: 'jobs', src: 'jobs', from: linked() ? 'Your private vault' : 'On this phone', links: [], private: true, ...more });
  const door = (words) => ({ href: 'https://claude.ai/new?q=' + encodeURIComponent(words.slice(0, 1500)), label: 'Open Claude with this' });

  /** what he wants made, in his words; "" = this is not a job */
  function wanted(text) {
    const t = flat(text).replace(/[.!]+$/, ''); if (!t || /\?$/.test(text.trim()) && !/^(?:can|could|would|will) you\b/i.test(t.replace(/^(?:hey |ok |jarvis,? )+/i, ''))) return '';
    for (const [i, rx] of NEW.entries()) { const m = rx.exec(t); if (!m) continue; if (i < 3) return flat(m[1]); return flat(t.replace(new RegExp('^' + HEY, 'i'), '')); } return '';
  }
  const match = (text) => { const t = flat(text); return DROP.test(t) && get().some((j) => !j.off) ? 'drop' : wanted(text) ? 'new' : LIST.test(t) ? 'list' : null; };

  async function add(words) {
    if (HANDS.test(words)) return reply('Not that one, sir. Nobody but you touches a trade, a size or a bot, so I do not hand it on.', { intent: 'hands' });
    const at = now(), k = et(at), name = `${k.day} ${k.clock} ${cut(words.replace(/[^\w &'-]+/g, ' ').replace(/\s+/g, ' ').trim(), 60).replace(/[…'&]/g, '').trim()}`, warn = SENDS.test(words);
    const md = `# ${cap(cut(words, 90))}\n\nHe told JARVIS on ${k.day} at ${k.clock.slice(0, 2)}:${k.clock.slice(2)} ET, in his own words:\n\n> ${words}\n\nstate: waiting\n${warn ? '\nPrepare only: sending, posting, paying, applying and deleting stay with him.\n' : ''}`;
    const L = get(); if (L.some((j) => !j.off && flat(j.words).toLowerCase() === words.toLowerCase() && at - j.at < 864e5)) return reply('Claude already has that one. Ask me how it is going any time.');
    const r = await wait(note(`${DIR}${name}.md`, md, { tags: ['job'] }), 9000); L.push({ name, words, at, sent: !!(r && r.ok && !r.waiting) }); put(L); const last = L[L.length - 1];
    const soft = warn ? ' He prepares it; anything that gets sent or paid waits for you.' : '';
    if (last.sent) return reply(`Handed to Claude: ${cap(cut(words, 160))}. He reads his box at a quarter to nine in the evening and at 6:41 in the morning, and I tell you when it is done.${soft}`, { links: [door(words)] });
    if (!linked()) return reply(`Written down for Claude: ${cap(cut(words, 160))}. It stays on this phone until your notes are connected, so for tonight tap the button and Claude starts on it now.${soft}`, { links: [door(words), { href: 'os/page.html?p=obsidian', label: 'Connect your notes' }] });
    return reply(`Written down for Claude: ${cap(cut(words, 160))}. There is no connection right now, so it goes out by itself as soon as there is.${soft}`, { links: [door(words)] });
  }

  /** Claude's answers: { name: { state, say } }, read with his own key from his own vault; null = could not look */
  async function answers() {
    const v = vault(); if (!v || !v.token || !/^[\w.-]+\/[\w.-]+$/.test(v.repo || '')) return null; const go = o.fetch || W.fetch.bind(W), H = { Authorization: `Bearer ${v.token}`, Accept: 'application/vnd.github+json' }, at = (p) => `${API}/repos/${v.repo}/contents/${p.split('/').map(encodeURIComponent).join('/')}?ref=${encodeURIComponent(v.branch || 'main')}`;
    const ls = await wait(go(at(BACK.slice(0, -1)), { headers: H, cache: 'no-store' }), 7000); if (!ls) return null; if (ls.status === 404) return {}; if (!ls.ok) return null; const files = (await ls.json().catch(() => [])).filter((f) => f && /\.md$/.test(f.name)), mineL = get(), out = {};
    await Promise.all(files.filter((f) => mineL.some((j) => j.name + '.md' === f.name) || mineL.length < 1).slice(-20).map(async (f) => { const r = await wait(go(at(BACK + f.name), { headers: { ...H, Accept: 'application/vnd.github.raw+json' }, cache: 'no-store' }), 7000); if (!r || !r.ok) return; const t = await r.text(), s = /^state: (\w+)/m.exec(t), body = t.replace(/^---\n[\s\S]*?\n---\n/, '').replace(/^# .*$/m, '').replace(/^state: .*$/m, '').trim(); out[f.name.slice(0, -3)] = { state: s ? s[1] : 'done', say: safe(flat(body.replace(/\[\[(?:[^\]|]*\|)?([^\]]*)\]\]/g, '$1').replace(/[*#>`]/g, ' '))).slice(0, 600) }; }));
    return out;
  }
  async function jobs() { const A = await answers(), L = get().filter((j) => !j.off).map((j) => ({ ...j, ...((A && A[j.name]) || { state: 'waiting' }) })); for (const [name, a] of Object.entries(A || {})) if (!get().some((j) => j.name === name)) L.push({ name, words: name.replace(/^\d{4}-\d\d-\d\d \d{4} /, ''), at: 0, ...a }); return { looked: !!A, list: L }; }

  async function list(text) {
    const { looked, list: L } = await jobs(); if (!L.length) return reply('Claude has nothing from you right now. Say "have Claude ..." and I hand it over.'); const about = (LIST.exec(flat(text)) || [])[1], pick = about ? L.filter((j) => about.toLowerCase().split(' ').some((w) => w.length > 3 && j.words.toLowerCase().includes(w))) : L, S = pick.length ? pick : L;
    const done = S.filter((j) => j.state === 'done'), busy = S.filter((j) => j.state === 'working'), ask = S.filter((j) => j.state === 'asks'), open = S.filter((j) => j.state === 'waiting'), one = (j) => `${cap(cut(j.words, 90))}${j.say ? `: ${j.say}` : '.'}`;
    const P = []; if (ask.length) P.push(`Claude needs you. ${ask.map(one).join(' ')}`); if (done.length) P.push(`Done: ${done.slice(-3).map(one).join(' ')}`); if (busy.length) P.push(`In the works: ${busy.map((j) => cap(cut(j.words, 90))).join('; ')}.`); if (open.length) P.push(`Waiting for his next look at the box: ${open.map((j) => cap(cut(j.words, 90))).join('; ')}.`); if (!looked) P.push(linked() ? 'I could not reach your vault just now, so this is what this phone knows.' : 'Your notes are not connected here, so I cannot see his answers yet.');
    const seen = get(); for (const j of seen) if (done.some((x) => x.name === j.name)) j.told = true; put(seen); return reply(P.join(' '), { links: open.length ? [door(open[open.length - 1].words)] : [] });
  }
  async function drop(text) {
    const L = get(), t = flat(text).toLowerCase(), open = L.filter((j) => !j.off), hit = [...open].reverse().find((j) => j.words.toLowerCase().split(/\W+/).some((w) => w.length > 3 && !/^(claude|that|this|jobs?|cancel|take|back|please)$/.test(w) && t.includes(w))) || open[open.length - 1]; if (!hit) return reply('There is no open job to take back.');
    await wait(note(`${DIR}${hit.name}.md`, `# ${cap(cut(hit.words, 90))}\n\n> ${hit.words}\n\nstate: taken back\n`, { tags: ['job'] }), 9000); hit.off = true; put(L); return reply(`Taken back: ${cap(cut(hit.words, 120))}.`);
  }
  /** for the first line when he opens JARVIS: one finished or asking job he has not heard of yet, or null */
  async function news() { const { list: L } = await jobs(), seen = get(), n = L.find((j) => j.state === 'asks') || L.find((j) => j.state === 'done' && !(seen.find((s) => s.name === j.name) || {}).told); if (!n) return null; const s = seen.find((x) => x.name === n.name); if (s && n.state === 'done') { s.told = true; put(seen); } return { id: 'job-' + n.name, level: 'info', text: n.state === 'asks' ? `Claude has a question about "${cut(n.words, 60)}".` : `Claude finished "${cut(n.words, 60)}".`, why: n.say || '', ask: 'what is Claude working on?' }; }
  return { id: 'jobs', match, jobs, news, async ask(text) { const m = match(text); return m === 'new' ? add(wanted(text)) : m === 'list' ? list(text) : m === 'drop' ? drop(text) : null; } };
}
