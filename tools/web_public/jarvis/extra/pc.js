// PC: his Windows PC. Rules: ./index.js. What a sentence means and every job is decided by the engine (core/tools_win.py); this file brings the sentence there, from the page on the PC
// itself or from the phone paired with it (renaissance/os/remote.js), keeps the one open question, and goes on from the last answer ("open the second one", "read it to me", "louder", "close it").
// The same jobs stand in window.JHANDS for an AI that picks one; what it picks still has to be in his own words, and the engine asks him itself before letters or a closed program.
const YES = /^(?:yes|yeah|yep|yup|sure|ok(?:ay)?|do it|go(?: ahead| for it)?|move (?:them|it)|please do|fine)(?:[, ]+(?:please|do it|go ahead|jarvis|move them|thanks))*$/i, NO = /^(?:no|nope|nah|don'?t|do not|never ?mind|leave (?:it|them)|cancel|not now|stop)(?:[, ]+(?:thanks|thank you|jarvis|do that))*$/i;
const THAT = "(?:it|that|this|(?:that|this|the) (?:file|one|document|doc|picture|photo|pdf|folder)|the (?:first|second|third|fourth|fifth|last|newest|latest)(?: one| file| result)?|number \\d)";
const ON = new RegExp(`^(?:(?:(?:can|could) you|please|ok|and|now|actually|wait|no|nah)\\b[ ,]*)*(?:(?:open|read|zip|pack|unzip|turn|convert|rename|move|put|show)(?: up| me)? ${THAT}\\b.*|(?:put|bring|move) (?:it|that|them|everything|my files)(?: all)? back|undo(?: (?:that|it))?)$`, 'i');
const GO = /^(?:(?:now|and|ok(?:ay)?|please|a (?:bit|little))[ ,]+)*(?:louder|quieter|softer|(?:turn|make) it (?:up|down|louder|quieter)|(?:volume|turn it) (?:up|down|(?:to )?\d{1,3}(?: ?%| percent)?)|(?:un)?mute(?: it)?|next(?: (?:one|song|track))?|skip(?: (?:it|this|that))?|(?:previous|last) (?:one|song|track)|(?:pause|play|resume|unpause)(?: it)?|stop the music|hang ?up|full ?screen|side by side|(?:maximi[sz]e|minimi[sz]e|close|quit) (?:it|that|this)|(?:put|move|snap) (?:it|that) (?:on|to) the (?:left|right|other screen)|bring it (?:back|to the front)|minimi[sz]e everything|lock it)(?: (?:a (?:bit|little)|please|again|now))*$/i;
// heard before the page rewrites his words ("volume 30" became "volume up") or takes them for its own: an exact number, and his desk, which only opens his pages. "mute" alone stays JARVIS's own mute
const EXACT = /^(?:(?:can|could) you |please )*(?:(?:set|turn|put|make) )?(?:the |my )?(?:volume|sound)(?: (?:up|down))?(?: (?:to|at))? \d{1,3}(?: ?%| percent)?$/i, SOON = 2 * 60e3, STEER = /^(?:louder|quieter|softer|a (?:bit|little) (?:louder|quieter)|turn it (?:up|down)(?: a (?:bit|little))?|next(?: (?:one|song|track))?|skip(?: (?:it|this|that))?|pause(?: it)?|play(?: it)?|resume)$/i;
const DESK = /^(?:(?:can|could) you |please )*(?:(?:set up|open|prepare|get) my (?:trading|work|planning) (?:desk|pages)(?: ready)?|(?:set up|get|prepare) my desk (?:ready )?for (?:trading|work|planning))$/i;
const COPY = /^(?:(?:can|could) you |please )*(?:copy|put|send) (?:that|this|it|your answer|the answer) (?:on|to|onto|in) (?:(?:my|the) (?:windows )?pc(?:'s)?(?: clipboard)?|(?:my|the) clipboard (?:on|of) (?:my|the) pc)$/i;
const LINE = 'irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1 | iex';          // the same line as in core/win/fresh.py
const SAVE = /^(?:(?:can|could) you |please )*(?:save|put|keep|write) (?:that|this|it|your answer|the answer)(?: down)? (?:on|to|onto|in) (?:my|the) (?:windows )?pc(?: as (?:an? )?(word|pdf|text)(?: doc(?:ument)?| file)?)?(?: (?:called|named) (.{1,80}))?$/i;
const PAIR = new URL('../../renaissance/os/page.html?p=remote', import.meta.url).href;
const NAMES = /\b(?:my|the|this) (?:windows )?pc\b|\bwindows (?:pc|computer)\b/i, KEEP = 10 * 60e3, ASKED = 2 * 60e3;
const WIN = () => { try { return /Win/.test(navigator.platform || navigator.userAgent || ''); } catch (e) { return false; } };
export function create({ OS, remote, now = () => Date.now(), hands = null, win = WIN } = {}) {
  let open = null, mine = 0, last = '', did = '';
  const far = remote || (() => import('../../renaissance/os/remote.js?v=2')), bare = (t) => String(t || '').trim().replace(/[\s.!?]+$/, '');
  const out = (r) => { const say = String(r.say || 'Done.').trim(); return { text: r.detail && !say.includes(r.detail) ? `${say}\n${r.detail}` : say, say, intent: `pc_${String(r.did || 'job').replace(/^pc_/, '')}`, src: 'core', from: r.from || 'Your PC', links: [], private: true, did: r.did || '', ...see(r) }; };
  /** the picture in light: the files it found or made, or how full the memory is (docs/os/brief/night-0101/SHAPES.md) */
  const see = (r) => { const f = (r.items || []).filter((i) => i && i.path).slice(0, 8).map((i) => ({ name: String(i.title || i.name || '').slice(0, 30), type: (/\.(\w{1,5})$/.exec(i.title || i.name || '') || [])[1], where: i.folder || '' })).filter((i) => i.name), m = r.facts && r.facts.used;
    return f.length ? { visual: { kind: 'file', id: 'pc', title: 'On your PC', unit: '', from: 'Your PC', data: f.length > 1 ? { items: f } : f[0] } } : m >= 0 ? { visual: { kind: 'gauge', id: 'pc', title: 'PC memory in use', unit: '%', from: 'Your PC', data: { value: m, min: 0, max: 100 } } } : {}; };
  const line = (say, intent = 'pc_off', more = '', links = []) => ({ text: more ? `${say}\n${more}` : say, say, intent, src: 'core', from: 'This device', links, private: true, off: intent === 'pc_off' });
  /** the engine's answer; one that waits for his yes keeps the question here */
  function told(r) { open = r.approval ? { id: r.approval, at: now() } : null; mine = now(); did = String(r.did || ''); const p = out(r); if (open) { if (!/\?/.test(p.say)) p.text = p.say = `${p.say} OK?`; p.pending = { summary: p.say }; } return p; }
  async function run(tool, args) {
    if (OS.phone) {          // a phone: only when it is paired, and only with the PC itself
      const R = await far().catch(() => null), s = R && R.state ? R.state() : {};
      if (!s.paired) return win() ? line('I do that from the Olympus that runs on this PC. Open it here and say it there.', 'pc_off', `Is it not on this PC yet? Open PowerShell, paste this once:\n${LINE}`, [{ href: 'http://127.0.0.1:4870/', label: 'Open Olympus on this PC' }]) : line('Your PC does that. Pair this phone once: on the PC open Olympus and say, pair my phone.', 'pc_off', 'The PC shows a code. Type it here, then say this again.', [{ href: PAIR, label: 'Type the code' }]);
    }
    const r = await OS.run(tool, args).catch(() => null);
    if (!r || r.off) return line('Your PC is not answering. Is it on, with Olympus open?');
    if (r.ok === false && r.kind === 'not_ready' && /Your Windows PC does that/.test(r.say || '')) return line(OS.phone ? (r.far ? 'This phone is paired with your Mac, not with the PC. Say it at the PC.' : 'Your PC is not answering. Is it on, with Olympus open?') : 'That is a job for the Windows PC. Say it there.');
    if (r.ok === false && /There is no tool called pc_/.test(r.say || '')) return line('The Olympus on your PC is older than this page. Paste its one line there once, then I can.', 'pc_off', `On the PC: open PowerShell, paste this, press Enter.\n${LINE}`);
    return told(r);
  }
  async function hear(text) {
    const t = bare(text); if (!OS || !t || t.length > 2000) return null; const fresh = mine && now() - mine < KEEP;
    if (open && now() - open.at < ASKED) {
      const o = open;
      if (YES.test(t)) { open = null; const r = await OS.post('approve', { id: o.id, yes: true }).catch(() => null); return r && !r.off ? told({ ...r, say: String(r.say || '').replace(/^(\d+) of \1 done\. .*$/s, 'Changed: the file has its new place or name. Say: undo that, and it goes back.') }) : line('Your PC did not answer. Look there before you say it again.'); }
      if (NO.test(t)) { open = null; await OS.post('approve', { id: o.id, yes: false }).catch(() => null); return line('OK, nothing moves.', 'pc_no'); }
    }
    const s = SAVE.exec(t); if (s) { const words = last; if (!words) return line('There is no answer of mine to save yet.'); return run('pc_make', { kind: s[1] ? s[1].toLowerCase() : 'word', name: bare(s[2] || words.split('\n')[0].split(/\s+/).slice(0, 6).join(' ').replace(/[^\w &'-]+/g, ' ')) || 'JARVIS note', text: words.slice(0, 190000) }); }
    if (COPY.test(t)) { if (!last) return line('There is no answer of mine to copy yet.'); return run('pc_copy', { text: last.slice(0, 60000) }); }
    if (fresh && (ON.test(t) && !/\b(?:calendar|agenda|planner|list|notes?|tasks?|reminders?|memory|mind)\b/i.test(t) || GO.test(t))) return run('pc_say', { text: t });
    if (OS.phone && !NAMES.test(t)) return null;          // on a phone he has to name the PC
    const c = await OS.get('can?q=' + encodeURIComponent(t)).catch(() => null);
    if (!c || c.ask || !/^pc_(?!wake$|save$)/.test(c.tool || '')) return null;
    if (c.tool === 'pc_no') { const r = await OS.say(t).catch(() => null); return r && r.ok ? told(r) : null; }          // what he never does needs no PC: every engine knows it
    return run('pc_say', { text: t });
  }
  async function first(text, op = {}) {
    const t = bare(text); if (!OS || op.exact || (op.images && op.images.length)) return null;
    if (mine && now() - mine < SOON && /^pc_(?:volume|music)$/.test(did) && STEER.test(t)) return run('pc_say', { text: t });
    return !OS.phone && (EXACT.test(t) || DESK.test(t)) ? hear(text) : null;
  }
  /* ---------------------------------------------------------------- the same jobs for an AI (jarvis/hands.js) */
  let paired = false; if (OS && OS.phone) Promise.resolve().then(far).then((R) => { paired = !!(R && R.state && R.state().paired); if (R && R.on) R.on(() => { paired = !!R.state().paired; }); }).catch(() => {});
  const there = () => !!OS && (OS.phone ? paired : win()), want = (v, L) => L.find((x) => x === String(v || '').toLowerCase().trim());
  /** one job -> what JHANDS wants; a question of the engine becomes "pending", so his yes goes to that one thing */
  async function job(tool, args) {
    const p = await run(tool, args), o = open; if (p.off) return { ...p, ok: false }; if (!o) return p; open = null;
    return { ...p, pending: { text: p.say, commit: async () => { const r = await OS.post('approve', { id: o.id, yes: true }).catch(() => null); return r && !r.off ? told(r) : { ok: false, ...line('Your PC did not answer. Look there before you say it again.') }; }, cancel: () => OS.post('approve', { id: o.id, yes: false }) } };
  }
  const T = (name, does, args, hear, run_, more = {}) => ({ name, does, args, hear, step: 'On your PC', ms: 30000, private: true, ready: there, run: run_, ...more }), WHAT = 'the program, as he said it';
  const tools = () => [
    T('pc_open', 'Opens a program, a file, a folder or a well-known site on his Windows PC.', { what: 'the program, file, folder or site, as he said it' }, /\b(?:open|launch|start)\b.*\b(?:pc|windows)\b/i, (a) => job('pc_open', { what: a.what }), { check: ['what'] }),
    T('pc_sound', 'Sets how loud his Windows PC is: a number, up, down, mute or unmute.', { to: 'optional number: 0 to 100', way: 'optional: up, down, mute or unmute' }, /\b(?:volume|louder|quieter|mute|unmute|sound)\b/i, (a) => (a.to >= 0 && a.to <= 100 ? job('pc_volume', { to: Math.round(a.to) }) : job('pc_volume', { way: want(a.way, ['up', 'down', 'mute', 'unmute']) || 'now' })), { check: [] }),
    T('pc_music', 'Music on his Windows PC: play something by name, or pause, play, next, back.', { do: 'find (play something by name), pause, play, next, back or now (what is playing)', what: 'optional: what to play, as he said it' }, /\b(?:music|song|track|spotify|playlist|play|pause|skip)\b/i, (a) => job('pc_music', a.what ? { do: 'find', what: a.what } : { do: want(a.do, ['pause', 'play', 'next', 'back', 'now']) || 'now' }), { check: ['what'] }),
    T('pc_window', 'Moves one window on his Windows PC: to the front, left half, right half, full, down, or to the other screen.', { what: WHAT, how: 'front, left, right, full, down or other' }, /\b(?:window|screen|front|maximi[sz]e|minimi[sz]e|switch to)\b/i, (a) => job('pc_window', { what: a.what, how: want(a.how, ['front', 'left', 'right', 'full', 'down', 'other']) || 'front' }), { check: ['what'] }),
    T('pc_side', 'Puts two programs side by side on his Windows PC.', { left: 'the program on the left, as he said it', right: 'the program on the right, as he said it' }, /\b(?:side by side|next to|split)\b/i, (a) => job('pc_side', { a: a.left, b: a.right })),
    T('pc_close', 'Closes a program on his Windows PC the normal way. Never by force, never NinjaTrader or the bot.', { what: WHAT }, /\b(?:close|quit|exit)\b/i, (a) => job('pc_close', { what: a.what }), { check: ['what'] }),
    T('pc_type', 'Types his own words into the window he works in on the PC. He sees the words and the window first; Enter stays his.', { text: 'the words, exactly as he said them', into: 'optional: the program, as he said it' }, /\btype\b/i, (a) => job('pc_type', { text: a.text, ...(a.into ? { into: a.into } : {}) }), { check: ['text', 'into'] }),
    T('pc_search', 'Searches YouTube, Google, Maps, Amazon, Reddit or Wikipedia in the browser of his PC.', { q: 'what to look for, as he said it', site: 'optional: youtube, google, maps, amazon, reddit, wikipedia' }, /\b(?:search|look up|google)\b.*\b(?:pc|youtube|google|maps|amazon|reddit|wikipedia)\b/i, (a) => job('pc_search', { q: a.q, site: want(a.site, ['youtube', 'google', 'maps', 'amazon', 'reddit', 'wikipedia']) || 'google' }), { check: ['q'] }),
    T('pc_picture', 'Takes a picture of the screen of his PC and keeps it there.', {}, /\b(?:screen ?shot|picture of (?:my|the) screen)\b/i, () => job('pc_shot', {})),
    T('pc_desk', 'Sets up his desk on the PC: his own pages for trading, work or planning. Opens pages only.', { name: 'trading, work or planning' }, /\b(?:desk|set ?up|workspace)\b/i, (a) => job('pc_desk', { name: want(a.name, ['trading', 'work', 'planning']) || 'work' })),
    T('pc_lock', 'Locks his Windows PC.', {}, /\block (?:up |down )?(?:it\b(?! in\b)|(?:my |the |this )?(?:windows )?(?:pc|computer|screen|machine)\b)/i, () => job('pc_lock', {})),
    T('pc_look', 'Says what is open on his PC, or how it is and what slows it down.', { about: 'windows or speed' }, /\b(?:slow|lag|open on|running on|how is my pc|memory)\b/i, (a) => job(/window|open|program/i.test(a.about) ? 'pc_windows' : 'pc_slow', /window|open|program/i.test(a.about) ? { do: 'list' } : {}), { reads: true, check: [] }),
  ];
  const WILL = { pc_open: (a) => `Open ${a.what} on your PC`, pc_sound: (a) => (a.to >= 0 ? `Set the PC to ${a.to} percent` : `The sound of the PC: ${a.way || 'look'}`), pc_music: (a) => (a.what ? `Play ${a.what} on your PC` : `The music on your PC: ${a.do}`), pc_window: (a) => `Move ${a.what} on your PC: ${a.how}`, pc_side: (a) => `Put ${a.left} left and ${a.right} right on your PC`, pc_close: (a) => `Close ${a.what} on your PC, the normal way`, pc_type: (a) => `Type on your PC${a.into ? `, in ${a.into}` : ''}: "${a.text}"`, pc_search: (a) => `Search ${a.site || 'Google'} for ${a.q} on your PC`, pc_picture: () => 'Take a picture of the screen of your PC', pc_desk: (a) => `Open your ${a.name} pages on your PC`, pc_lock: () => 'Lock your PC' };          // the line he reads before a yes
  const H = hands || (typeof window !== 'undefined' && window.JHANDS); if (OS && H && H.add) for (const t of tools()) try { H.add({ ...t, team: 'pc', ...(WILL[t.name] ? { will: WILL[t.name] } : {}) }); } catch (e) { /* not taken */ }

  return { hear, first, note(text, reply) { const i = String((reply && reply.intent) || ''); if (reply && reply.text && !SAVE.test(bare(text)) && !/^pc_(?:off|no)$/.test(i)) last = String(reply.text); if (!/^pc_/.test(i) && reply && reply.text) { mine = 0; open = null; } } };          // another subject ends the thread, and a yes to it is never a yes to mine
}
