/* What he really does on a dashboard goes into his own Obsidian vault by itself (docs/os/OBSIDIAN.md). One classic script, loaded once per page: by os.js on his computer, by theme.js everywhere else.
 * It watches the pages' own saves (localStorage): a task added or done, a note, an entry, a call, a yes or no, a question to JARVIS. Not page views, not scrolling, and nothing within a save he did not cause.
 * Where it goes: this computer's core when the page comes from it; else straight to his PRIVATE GitHub vault with the key he typed once on this device (localStorage 'jarvis.vault', the one the JARVIS page
 * uses; sent only to https://api.github.com, and never to a repo that is not private); else it waits here. It never goes anywhere else.
 * For other pages:  OlyJournal.note('Videos/Olympus/How prop rules work.md', '# How prop rules work\n...', { tags: ['video'], source: 'https://...' }) -> { ok, waiting }
 *                   OlyJournal.line('Planner', 'Task done: Water the plants', answer?)   OlyJournal.status()   OlyJournal.forget()   OlyJournal.send() */
(() => {
  if (typeof window !== 'undefined' && window.OlyJournal) return;
  const W = typeof window === 'undefined' ? globalThis : window, Q = 'oly.journal.q', SET = 'oly.journal', API = 'https://api.github.com', MARK = 'made-by: "olympus_journal"', QUIET = 6000, MOST = 1.5e6 /* a phone that is never connected keeps the newest lines, so the other pages always have room to save */, TOP = { Mac: 1, PC: 1, Phone: 1 };
  const raw = { get: Storage.prototype.getItem, set: Storage.prototype.setItem, del: Storage.prototype.removeItem }, LS = W.localStorage;
  const get = (k, or) => { try { const v = JSON.parse(raw.get.call(LS, k)); return v == null ? or : v; } catch (e) { return or; } }, put = (k, v) => { try { raw.set.call(LS, k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const obj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), flat = (s) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim(), cut = (s, n) => { s = flat(s); return s.length <= n ? s : s.slice(0, n - 4).replace(/ \S*$/, '') + ' ...'; };

  // ---- the scrub: the same rules as tools/obsidian_text.py (tests/test_os_journal.cjs runs both on the same samples)
  const RULES = [[/-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)/g, '[key]'], [/\b(?:AIza[\w-]{30,}|AQ\.[\w-]{20,}|AKIA\w{16}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|[sr]k_(?:live|test)_\w{10,}|whsec_\w{10,}|GOCSPX-[\w-]{10,}|vc[pk]_\w{16,}|ntn_\w{20,})/g, '[key]'], [/\b(bearer|basic)\s+[\w.+/=-]{16,}/gi, '$1 [hidden]'],
    [/\b(pass(?:word|code|phrase)|pin(?: code)?|token|secret|(?:api|access|secret|private)[ _-]?key)((?: for [\w. ]{1,30}?)?\s*(?:\bis\b|\bwas\b|=|:)\s*["'`]?)(?!\[|(?:a|an|the|not|in|on|now|ok|okay|wrong|right|set|saved|gone|only|needed|missing|typed|kept|still|there|here|from|for|to|at|by|never|always|required|correct|invalid|expired|what|why|where|how|it|that|this|and|or|no|yes)\b)[^\s"'`,;]{4,}/gi, '$1$2[hidden]'],
    [/\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b/g, '[account]'], [/\b\d{3}-\d{2}-\d{4}\b/g, '[number]'], [/\b((?:account|acct|routing|iban|card|ssn|social security)(?: (?:number|no\.?|id|#))?\s*(?:is|:|#|=)?\s*#?)\d[\d -]{4,}\d\b/gi, '$1[number]'],
    [/[\w.+-]+@[\w-]+\.[\w.-]+/g, '[email]'], [/\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,}|xox[abp]-[A-Za-z0-9-]{10,}|nfp_[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{20,})\b/g, '[key]'], [/\b(token|api[_ -]?key|password|secret)\s*[:=]\s*(?![[(])\S{6,}/gi, '$1: [hidden]'], [/\b(?:MFFU|APEX|TPT|FTMO|TOPSTEP|LL|PA|FF|MFF)[A-Z]*-?\d{5,}\b/g, '[account]'],
    [/\b[a-z0-9-]{1,63}\.[a-z0-9-]{3,40}\.ts\.net\b/g, '[tailnet]'], [/(^|[^\d.])100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}(?![\d.])/g, '$1[tailscale-ip]'], [/\b\d{10,}\b/g, '[number]']];
  const FIRST = [/sk-[\w-]{12,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AIza[\w-]{30,}|AQ\.[\w-]{20,}|xox[abprs]-[\w-]{10,}|AKIA\w{16}|gsk_\w{20,}|[rs]k_(?:live|test)_\w{10,}|nfp_\w{20,}|GOCSPX-[\w-]{10,}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)/g, /(?:api[_-]?key|token|secret|password|authorization)["']?\s*[:=]\s*["']?(?:bearer\s+)?[^\s"',}]{8,}/gi];          // core/store.py clean()
  const card = (m, a, n) => { const d = n.replace(/\D/g, '').split('').reverse(); return a + (d.reduce((s, x, i) => s + (i % 2 ? (x * 2 > 9 ? x * 2 - 9 : x * 2) : +x), 0) % 10 ? n : '[card]'); };
  const scrub = (s) => RULES.reduce((t, [r, to]) => t.replace(r, to), FIRST.reduce((t, r) => t.replace(r, '[hidden]'), String(s == null ? '' : s)).replace(/(^|[^\d.])(\d(?:[ -]?\d){12,18})(?![\d.])/g, card));
  const safe = (s) => scrub(s).replace(/\r\n/g, '\n').replace(/^(\s*(?:>\s*)*(?:```+|~~~+)\s*)(?:dataview\w*|query|tasks|base|button|templater\w*|js-engine|html)\b.*$/gim, '$1text').replace(/<(\/?(?:script|iframe|object|embed|img|video|audio|link|style)\b)/gi, '&lt;$1').replace(/!(\[[^\]]*\]\(\s*<?\w+:)/g, '$1');

  // ---- the pages' own saves: key -> [page, { place in the save: what one entry is called }]. "" = the save itself is the list
  const MAP = {
    'ren.planner.tasks': ['Planner', { '': 'task' }], 'ren.planner.v2': ['Planner', { events: 'date', goals: 'goal', projects: 'project', habits: 'habit', notes: 'note', reviews: 'review', wins: 'win', waiting: 'waiting for' }], 'ren.planner.exec': ['Planner', { decisions: 'decision', opps: 'opportunity', dev: 'skill' }],
    'ren.money.v1': ['Money', { income: 'income', spend: 'spending', recur: 'monthly cost', goals: 'money goal' }], 'ledger.v1': ['Money', { entries: 'entry' }], 'business.payout.v1': ['Accounts', { '': 'account' }], 'business.ticks.v1': ['Accounts', { '': 'step' }], 'business.security.v1': ['Accounts', { '': 'security step' }],
    'ren.personal.v1': ['Personal', { shifts: 'shift', bills: 'bill', dates: 'date', notes: 'note', spots: 'place' }],
    'agency.leads.status.v1': ['Agency', { '': 'mark on a lead' }], 'agency.crm.v1': ['Agency', { leads: 'lead', clients: 'client', deals: 'deal' }], 'agency.clients.v1': ['Agency', { list: 'client' }], 'agency.offers.v1': ['Agency', { clients: 'client', invoices: 'invoice' }], 'agency.close.v1': ['Agency', { deals: 'deal' }], 'agency.ops.v1': ['Agency', { clients: 'client' }],
    'agency.calls.v1': ['Agency', { leads: 'lead', log: 'call' }], 'agency.one.v1': ['Agency', { log: 'call' }], 'agency.bot.v1': ['Agency', { decisions: 'pick' }], 'agency.outreach.v1': ['Agency', { touches: 'contact with' }],
    'journal.v1': ['Trading', { entries: 'trade note', rule: 'rule' }], 'nqx.journal.notes.v1': ['Trading', { '': 'trade note' }], 'intel.trade.notes.v1': ['Trading', { '': 'trade note' }], 'argo.goals.v1': ['Goals', { '': 'goal' }], 'jarvis.assistant.v1': ['JARVIS', { facts: 'fact', todos: 'task', notes: 'note' }], 'jarvis.log.v1': ['JARVIS', { '': 'talk' }], 'jarvis.chat.v1': ['JARVIS', { '': 'talk' }] };          // the last one: the round JARVIS button on every page, kept for one tab
  const NAME = ['title', 'text', 'name', 'n', 'label', 'q', 'what', 'who', 'cat', 'note', 't'], SAYS = ['status', 'stage', 's', 'k', 'done', 'yes', 'sent', 'amount', 'value', 'fee', 'due', 'date', 'day', 'd', 'time', 'chosen', 'why', 'balance', 'best_day', 'cycle_days', 'last_trade', 'payouts_n', 'mood', 'rating', 'cur', 'note', 'text', 'body', 'v'];
  const WORD = { approve: 'you said yes', skip: 'you said no', none: 'no answer', later: 'call again', show: 'wants to see it', visit: 'visit', sent: 'sample shown', dnc: 'never again', notinterested: 'not interested', noanswer: 'no answer', callback: 'call back', voicemail: 'voicemail', interested: 'interested' }, CASH = /^(amount|value|fee|balance|best_day)$/;
  const at = (o, p) => (p ? (obj(o) ? o[p] : undefined) : o), known = (o, m) => ('' in m ? Array.isArray(o) || obj(o) && !('enc' in o) && !('iv' in o) : obj(o) && Object.keys(m).some((p) => o[p] !== undefined));
  function items(v) {                                      // any list or map -> { id: entry }
    const out = new Map(); if (Array.isArray(v)) v.forEach((x) => { const e = obj(x) ? x : { text: x }; let id = String(e.id ?? e.i ?? e.key ?? flat(name(e, '')) + (e.date || e.t || '')); if (e.k && e.t) id += e.t; while (out.has(id)) id += '+'; if (!e.sample && !(e.data && e.data.sample)) out.set(id, e); });
    else if (obj(v)) for (const [id, x] of Object.entries(v)) out.set(id, obj(x) ? x : typeof x === 'string' ? { text: x } : { v: x }); else if (v != null && v !== '') out.set('', { text: v }); return out;
  }
  const name = (e, id) => { for (const k of NAME) if (typeof e[k] === 'string' && e[k].trim() && !(k === 't' && /^\d{4}-/.test(e[k]))) return cut(e[k], 160); return obj(e.data) && (e.data.shop || e.data.name) ? cut(e.data.shop || e.data.name, 160) : id; };
  const val = (k, x) => (k === 'done' || k === 'v' || k === 'yes' || k === 'sent' ? '' : CASH.test(k) && Number.isFinite(+x) && x !== '' ? '$' + Math.round(+x * 100) / 100 : typeof x === 'string' || typeof x === 'number' ? WORD[x] || cut(x, 200) : '');
  const about = (e, keys, skip) => keys.map((k) => [k, val(k, e[k])]).filter(([, v]) => v && v !== skip).map(([k, v]) => (k.length < 3 || /^(status|stage|note|text|body|date|day)$/.test(k) ? v : k === 'amount' ? v : `${k.replace('_', ' ')} ${v}`)).slice(0, 5).join(', ');
  const over = (e) => e.done === true || e.v === true || /^(done|won|paid|completed)$/.test(e.status || '');
  /** what changed between two versions of one save, in plain words -> [{ say, answer? }] */
  function diff(key, was, now) {
    const m = MAP[key]; if (!m || now == null || !known(now, m[1]) || was != null && !known(was, m[1])) return [];      // wiped, locked or unlocked: nothing he did to one entry
    if (key === 'jarvis.chat.v1') { const had = (was || []).map((x) => x && x.q + x.a); return now.filter((x) => x && x.q && x.a && !had.includes(x.q + x.a)).reverse().map((x) => ({ say: x.q, answer: x.a })); }
    if (key === 'jarvis.log.v1') { const had = new Set((was || []).map((x) => x && x.i)); return now.filter((x) => x && x.q && !had.has(x.i)).reverse().map((x) => ({ say: x.q, answer: x.a, at: x.t })); }
    const out = []; for (const [p, noun] of Object.entries(m[1])) {
      const A = items(at(was, p)), B = items(at(now, p)), a = [], r = [];
      for (const [id, e] of B) { const o = A.get(id), t = name(e, id);
        if (!o) a.push([over(e) ? `Done: ${t}` : `New ${noun}: ${[t, about(e, SAYS, t)].filter(Boolean).join(', ')}`, id]);
        else if (over(e) !== over(o)) out.push({ say: over(e) ? `Done: ${t}` : `Open again: ${t}` });
        else { const d = SAYS.filter((k) => JSON.stringify(e[k]) !== JSON.stringify(o[k])), n = name(o, id); if (d.length || n !== t) out.push({ say: `${noun[0].toUpperCase() + noun.slice(1)} changed: ${[t, about(e, d, t)].filter(Boolean).join(', ')}`, id }); else if (JSON.stringify(e) !== JSON.stringify(o) && /^(contact with|client)$/.test(noun)) out.push({ say: `Worked on ${noun === 'client' ? 'client ' : ''}${t}` }); } }
      for (const [id, e] of A) if (!B.has(id)) r.push([`Removed ${noun}: ${name(e, id)}`, id]);
      for (const [L, w] of [[a, 'new'], [r, 'removed']]) if (L.length > 8) out.push({ say: `${L.length} ${w}: ${noun}`, answer: L.map(([x]) => x.replace(/^[^:]*: /, '')).join('; ') }); else out.push(...L.map(([say, id]) => ({ say, id })));
      if (p === 'habits' && obj(now.habitLog)) for (const [day, h] of Object.entries(now.habitLog)) for (const id of Object.keys(h || {})) if (h[id] && !(was && was.habitLog && was.habitLog[day] || {})[id]) out.push({ say: `Habit done: ${name(B.get(id) || {}, id)}` });
    } return out;
  }

  // ---- what waits on this device. Nothing leaves the list before it is safe somewhere else
  const set = (n) => { const s = { on: true, until: 0, not: [], ...get(SET, {}) }; if (n) put(SET, Object.assign(s, n)); return s; }, on = (kind) => { const s = set(); return s.on && s.until <= Date.now() && !s.not.includes(kind); };
  const newId = () => { let s = ''; for (const b of crypto.getRandomValues(new Uint8Array(9))) s += (b % 36).toString(36); return s; }; let mem = [], why = '', busy = null, again = 0;
  const list = () => [...get(Q, []), ...mem], add = (x) => { const L = get(Q, []); L.push(x); if (where() === 'device') while (L.length > 1 && JSON.stringify(L).length > MOST) L.shift(); if (!put(Q, L)) { mem.push(x); why = 'This device is full, so the newest lines only wait until this page is closed.'; } later(800); }, drop = (ids) => { put(Q, get(Q, []).filter((x) => !ids.has(x.id))); mem = mem.filter((x) => !ids.has(x.id)); };
  const later = (ms) => { if (W.document) { clearTimeout(again); again = setTimeout(send, ms); } }, tell = () => { try { W.dispatchEvent(new CustomEvent('olyjournal')); } catch (e) { /* no page */ } };
  const FORGET = /^\s*(?:please )?(?:don['’]?t|do not) (?:write|note|put|log|save) (?:that|this|it)\b/i, OFFREC = /\boff the record\b/i;
  function line(app, say, answer, t) {
    const talk = app === 'JARVIS' && answer !== undefined; if (!on(talk ? 'talk' : 'pages') || !flat(say) || OFFREC.test(say)) return false;
    if (talk && FORGET.test(say) && !W.OLYMPUS_KEY) { forget(); return false; }                                                             // on his computer the core takes it out
    if (talk) { const l = get('oly.journal.talk', {}); if (l.q === flat(say) && Date.now() - l.t < 120000) return false; put('oly.journal.talk', { q: flat(say), t: Date.now() }); }          // two boxes on one page keep the same talk
    add({ id: newId(), at: t || Date.now(), app: talk ? 'You to JARVIS' : app, say: scrub(cut(say, 1000)), ...(answer ? { answer: scrub(String(answer)).slice(0, 6000) } : {}) }); return true;
  }
  const allowed = (p) => /^(Videos\/|Journal\/|Claude\/Chats\/|Jobs for Claude\/)/.test(p) && /\.md$/.test(p) && !/(^|\/)\.|[:*?"<>|#^[\]\\\x00-\x1f]|\/\//.test(p);
  async function note(path, text, o) { o = o || {}; if (!allowed(String(path))) return { ok: false, waiting: false, say: 'Notes can only go into Videos, Journal, Claude/Chats or Jobs for Claude.' }; const x = { id: newId(), at: Date.now(), note: { path, text: scrub(text).slice(0, 150000), tags: (o.tags || []).slice(0, 20), source: scrub(o.source || '') } }; add(x); await send(); return { ok: true, path, waiting: list().some((y) => y.id === x.id) }; }
  async function forget() {                                // the last line of this device: out of the list, or out of the vault
    if (W.OS && W.OLYMPUS_KEY) { await send(); const r = await W.OS.run('journal_forget'); tell(); return r.say; }
    const L = list().filter((x) => !x.note && !x.forget), last = L[L.length - 1], sent = get('oly.journal.last', null); if (last) { drop(new Set([last.id])); tell(); return `Taken out: ${last.say}`; }
    if (!sent) return 'There is nothing to take out.'; put('oly.journal.last', null); add({ id: newId(), at: sent.at, forget: sent.id }); await send(); return list().some((x) => x.forget === sent.id) ? 'It is taken out as soon as the vault can be reached.' : `Taken out: ${sent.say}`;
  }

  // ---- the private vault, straight from this device
  const parts = (t) => { const p = {}; for (const x of new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(t))) p[x.type] = x.value; return { day: `${p.year}-${p.month}-${p.day}`, clock: `${p.hour}:${p.minute}` }; };
  const words = (d) => { const x = new Date(d + 'T12:00:00Z'), f = (o) => x.toLocaleDateString('en-US', { timeZone: 'UTC', ...o }); return `${f({ weekday: 'long' })} ${f({ month: 'short' })} ${x.getUTCDate()}, ${d.slice(0, 4)}`; };
  const front = (tags, kv) => ['---', 'tags:', ...tags.map((t) => '  - ' + (String(t).toLowerCase().replace(/[^a-z0-9_/-]+/g, '-').replace(/^-+|-+$/g, '') || 'note')), MARK, ...Object.entries(kv).filter(([, v]) => v).map(([k, v]) => `${k}: ${JSON.stringify(v)}`), '---', ''].join('\n');
  const page = (d) => front(['journal'], { date: d }) + `# Olympus, ${words(d)}\n\n[[Claude/Chats/${d}|chats with Claude]] · [[Claude Home]] · [[ZEUS Home]]\n\n` + Object.keys(TOP).map((v) => `![[Journal/${d.slice(0, 4)}/parts/${d} ${v}]]`).join('\n\n') + '\n';      // the same bytes as core/journal.py page()
  const START = /^(?=- \d\d:\d\d )/m, ID = /\^([a-z0-9]{6,12})[ \t]*$/m, ours = (s) => !s.trim() || s.startsWith('---') && s.split('\n---')[0].includes(MARK), entry = (x) => { const one = (s, n) => cut(safe(s), n).replace(/\^/g, '\\^'); return `- ${parts(x.at).clock} **${one(x.app, 40)}:** ${one(x.say, 700)} ^${x.id}` + (x.answer ? `\n\t- ${one(x.answer, 3000)}` : ''); };
  function merge(old, day, L, gone) {
    const S = old.split(START), head = START.test(old) && !/^- \d/.test(S[0]) ? S.shift() : START.test(old) ? '' : (S.length = 0, old), E = S.map((s) => s.trimEnd()).filter((s) => s && !gone.has((s.match(ID) || [])[1])), have = new Set(E.map((s) => (s.match(ID) || [])[1])), t = (s) => s.slice(2, 7);
    for (const x of L) if (!have.has(x.id)) { have.add(x.id); const s = entry(x); let i = E.length; while (i && t(E[i - 1]) > t(s)) i--; E.splice(i, 0, s); }
    return (head.trim() ? head : front(['journal/part'], { date: day, device: 'Phone' }) + '## Phone\n\n') + E.join('\n') + '\n';
  }
  const b64 = (s) => { const b = new TextEncoder().encode(s); let o = ''; for (let i = 0; i < b.length; i += 8192) o += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(o); }, un64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g, '')), (c) => c.charCodeAt(0)));
  class Stop extends Error {} let good = '';
  async function gh(c, method, path, body) {
    const r = await fetch(`${API}/repos/${c.repo}${path}`, { method, cache: 'no-store', headers: { Authorization: `Bearer ${c.token}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' }, ...(body ? { body: JSON.stringify(body) } : {}) }), j = await r.json().catch(() => ({}));
    if (r.status === 401) throw new Stop('GitHub did not accept the key. It may have ended: make a new one.'); if ((r.status === 403 || r.status === 429) && /rate limit/i.test(j.message || '')) throw new Stop('GitHub asks to wait a little. It goes on by itself.'); if (r.status === 403) throw new Stop('The key may read but not write. It needs Contents: Read and write.'); return { status: r.status, j };
  }
  async function file(c, path, make) {                     // read, change, write; if another device was faster, read again
    const u = '/contents/' + path.split('/').map(encodeURIComponent).join('/');
    for (let n = 0; n < 6; n++) {
      const r = await gh(c, 'GET', `${u}?ref=${encodeURIComponent(c.branch)}&t=${Date.now()}`), old = r.status === 200 ? un64(r.j.content) : ''; if (r.status !== 200 && r.status !== 404) throw new Stop(`GitHub answered ${r.status}. It is tried again.`);
      if (!ours(old)) return false; const s = make(old); if (s === old || s == null) return true;
      const w = await gh(c, 'PUT', u, { message: 'Olympus: what happened today', content: b64(s), branch: c.branch, ...(r.j.sha && r.status === 200 ? { sha: r.j.sha } : {}) }); if (w.status === 200 || w.status === 201) return true;
      if (w.status !== 409 && w.status !== 422) throw new Stop(`GitHub answered ${w.status}. It is tried again.`); await new Promise((f) => setTimeout(f, 200 + Math.random() * 500 * (n + 1)));
    } throw new Stop('Another device is writing at the same moment. It is tried again.');
  }
  async function check(c) {
    if (!/^[\w.-]+\/[\w.-]+$/.test(c.repo || '')) throw new Stop('The name of the vault is missing.'); const r = await gh(c, 'GET', ''); if (r.status === 404) throw new Stop('The key does not open that vault. Choose the repository again when you make the key.'); if (r.status !== 200) throw new Stop(`GitHub answered ${r.status}. It is tried again.`);
    if (r.j.private !== true) throw new Stop('That repository is not private. Nothing is sent to it.'); c.branch = c.branch || r.j.default_branch || 'main'; good = c.repo + c.token; return c;
  }
  async function toVault(L, c) {
    if (good !== c.repo + c.token || !c.branch) await check(c); const days = {};
    for (const x of L) if (x.note) { const o = x.note; await file(c, o.path, () => front(o.tags.length ? o.tags : [o.path.split('/')[0]], { date: parts(x.at).day, source: o.source }) + safe(o.text).trim() + '\n'); drop(new Set([x.id])); } else (days[parts(x.at).day] = days[parts(x.at).day] || []).push(x);
    for (const [d, E] of Object.entries(days)) {
      const f = `Journal/${d.slice(0, 4)}`, gone = new Set(E.map((x) => x.forget).filter(Boolean)), N = E.filter((x) => !x.forget); if (!await file(c, `${f}/parts/${d} Phone.md`, (old) => merge(old, d, N, gone))) throw new Stop(`The note "${d} Phone" is yours now, so nothing is added to it.`);
      if (N.length) put('oly.journal.last', (({ id, at, say }) => ({ id, at, say }))(N[N.length - 1])); drop(new Set(E.map((x) => x.id))); if (get('oly.journal.page', '') !== d) { await file(c, `${f}/${d}.md`, () => page(d)); put('oly.journal.page', d); }
    }
  }
  async function toCore(L) {
    for (const x of L.filter((y) => y.note)) { const r = await W.OS.run('journal_note', { path: x.note.path, text: x.note.text, tags: x.note.tags, source: x.note.source }); if (r.off || !r.ok && r.kind !== 'denied') throw new Stop(r.say || 'Olympus on this computer did not answer.'); drop(new Set([x.id])); }
    const A = L.filter((y) => !y.note && !y.forget); drop(new Set(L.filter((y) => y.forget).map((y) => y.id)));
    for (let i = 0; i < A.length;) { const B = []; let n = 0; while (i < A.length && B.length < 60 && (!B.length || n < 60000)) { n += JSON.stringify(A[i]).length; B.push(A[i++]); } const r = await W.OS.run('journal_add', { items: B }); if (!r.ok) throw new Stop(r.say || 'Olympus on this computer did not answer.'); drop(new Set(r.ids)); }
  }
  const where = () => (W.OS && W.OLYMPUS_KEY ? 'core' : (get('jarvis.vault', {}) || {}).token ? 'vault' : 'device');
  async function work() {
    const s = set(), L = list(); if (!L.length || !s.on || s.until > Date.now()) return; const w = where(); if (w === 'device') return;
    try { if (w === 'core') await toCore(L); else await toVault(L, get('jarvis.vault')); why = ''; put('oly.journal.sent', Date.now()); } catch (e) { why = e instanceof Stop ? e.message : 'There is no connection right now. It goes on by itself.'; } tell(); if (list().length) later(60000);
  }
  function send() {                                        // one tab at a time; asked again while it runs = once more afterwards
    if (busy) { busy.more = true; return busy.p; } const b = busy = { more: false }, run = async () => { do { b.more = false; await work(); } while (b.more && !why); };
    b.p = (W.navigator && navigator.locks ? navigator.locks.request('oly-journal', run) : run()).catch(() => {}).then(() => { busy = null; }); return b.p;
  }
  /** the key, typed once on this device; checked before it is kept */
  async function connect(repo, token) { const c = { repo: flat(repo), token: flat(token), branch: '' }; try { await check(c); } catch (e) { return { ok: false, say: e instanceof Stop ? e.message : 'GitHub could not be reached. Try again.' }; } put('jarvis.vault', { ...(get('jarvis.vault', {}) || {}), ...c }); await send(); return { ok: true, say: why || 'Connected. What waited is in your vault.' }; }
  const status = () => { const s = set(), k = get('jarvis.vault', {}) || {}; return { ...s, until: s.until > Date.now() ? s.until : 0, waiting: list().length, last: get('oly.journal.sent', 0), why, where: where(), repo: k.repo || '' }; };

  // ---- watching the saves. Only a save within 30 seconds of a tap or a key on this page is his work; a talk with JARVIS always is
  const TALK = /^jarvis\.(log|chat)\./, open = {}; let hand = 0, timer = 0;
  const called = () => { const L = []; for (const k of ['agency.one.v1', 'agency.calls.v1']) for (const x of (get(k, {}) || {}).log || []) if (x && x.t > Date.now() - 60000) L.push(String(x.id)); return L; };          // a call also marks the lead: one line, not two
  const flush = () => { clearTimeout(timer); const twice = called(); for (const k of Object.keys(open)) { const was = open[k], box = k === 'jarvis.chat.v1' ? W.sessionStorage : LS; delete open[k]; let now = null; try { now = JSON.parse(raw.get.call(box, k)); for (const x of diff(k, was, now)) if (k !== 'agency.leads.status.v1' || !twice.includes(x.id)) line(MAP[k][0], x.say, TALK.test(k) ? x.answer || '' : x.answer, x.at); } catch (e) { /* not a save this script can read */ } } };
  function saw(store, k) {                                 // called before the save, so the old version is still there
    if (!MAP[k] || store !== (k === 'jarvis.chat.v1' ? W.sessionStorage : LS) || !TALK.test(k) && Date.now() - hand > 30000) return; if (!(k in open)) { try { open[k] = JSON.parse(raw.get.call(store, k)); } catch (e) { return; } } clearTimeout(timer); timer = setTimeout(flush, QUIET);
  }
  if (W.document) {
    Storage.prototype.setItem = function (k, v) { try { saw(this, String(k)); } catch (e) { /* a page never notices */ } return raw.set.call(this, k, v); };
    Storage.prototype.removeItem = function (k) { try { saw(this, String(k)); } catch (e) { /* same */ } return raw.del.call(this, k); };
    for (const e of ['pointerdown', 'keydown', 'click']) addEventListener(e, (x) => { if (x.isTrusted) hand = Date.now(); }, { capture: true, passive: true });
    addEventListener('pagehide', flush); document.addEventListener('visibilitychange', () => { if (document.hidden) flush(); else if (list().length) later(500); }); addEventListener('online', () => later(500)); if (list().length) later(3000);
  }
  W.OlyJournal = { line, note, forget, send, status, set, connect, allowed, _: { diff, scrub, safe, page, merge, MAP } };
  if (W.document) W.dispatchEvent(new Event('oly-notes'));                                          // a page that was ready before this script
})();
