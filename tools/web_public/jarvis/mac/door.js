// The straight way to his Mac: when the public site is open in a browser ON the Mac itself, it asks the helper there directly (core/mac/door.py, http://127.0.0.1:4871) instead of through the
// mailbox on GitHub. This browser is let in once, with the code the Mac shows ("pair this browser"). Nothing is ever asked before that, and never on an iPhone or iPad.
//
//   state()      -> { can, paired, mac, why, ask, fault }      can: this page, on this kind of browser, is able to. why: what to do instead. ask: the browser wants his permission again, so it needs OS({ ask: true }) from a tap
//   pair(code)   -> Promise<{ ok, say }>                      from his tap: Chrome asks him then whether the site may reach programs on this device
//   OS()         -> Promise<null | { mac: true, get(path), post(path, body), run(tool, args), say(text) }>      the same answers as remote.js's remote(); null in under 1.5 seconds when the Mac does not answer here
//   unpair()     -> Promise, and the Mac forgets this browser too when it is there
//
// Choose the way once, with OS(), before a sentence goes out. An answer with off: true means the Mac may have got it: never send the same sentence through the mailbox after that.
//
// Chrome, Edge and Firefox allow this after his one yes: https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access . Safari blocks every http address on an https
// page, this computer's own too: https://bugs.webkit.org/show_bug.cgi?id=171934 . So "can" is false there and "why" says it.
const SITE = 'https://dcondax1-wq.github.io', KEY = 'olympus.door', SALT = 'olympus remote|mac door', ROUNDS = 300000, MOST = 200000, FAST = 1400, enc = new TextEncoder();
const hmac = async (k, d) => new Uint8Array(await crypto.subtle.sign('HMAC', await crypto.subtle.importKey('raw', k, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), d)), rnd = (n) => crypto.getRandomValues(new Uint8Array(n)), cat = (...L) => { const o = new Uint8Array(L.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of L) { o.set(x, i); i += x.length; } return o; };
const SAFARI = 'Safari does not let a website reach this Mac directly. Open this page in Chrome or Firefox.', NOT = 'This works in Chrome or Firefox on your Mac.';

export function make({ base = 'http://127.0.0.1:4871', ls = localStorage, fetch: go = (...a) => fetch(...a), clock = () => Date.now() / 1000, nav = navigator, where = location, locks = nav.locks, seals = () => import('../../renaissance/os/remote.js?v=2'), pace = 1 } = {}) {
  let line = Promise.resolve(), told = -Infinity, missed = -Infinity, top = 0, out = false, grant = ''; const wait = (ms) => new Promise((r) => setTimeout(r, ms * pace));
  const rec = () => { try { const k = JSON.parse(ls.getItem(KEY)); return k && k.id && k.key ? k : null; } catch (e) { return null; } }, put = (k) => { try { if (k) ls.setItem(KEY, JSON.stringify(k)); else ls.removeItem(KEY); return true; } catch (e) { return false; } };
  const ua = () => String(nav.userAgent || ''), desk = () => where.origin === SITE && /\bMacintosh\b/.test(ua()) && !/iPhone|iPad|iPod|\bMobile\b/.test(ua()) && !(nav.maxTouchPoints > 1), safari = () => /AppleWebKit\//.test(ua()) && !/\bChrom(?:e|ium)\//.test(ua()), can = () => desk() && !safari();
  const no = (say, more) => ({ ok: false, off: true, say, ...more });
  /** has he allowed it in this browser? '' = this browser knows no such question. Never the older name of it: asking for that crashes older Chromes */
  const allowed = async () => { try { return (grant = (await nav.permissions.query({ name: 'loopback-network' })).state); } catch (e) { return (grant = ''); } };
  /** one letter out. It comes back as soon as the Mac has taken it (the head of the answer); what it says comes later */
  async function knock(path, letter, ms) {
    const url = base + path, c = new AbortController(), t = setTimeout(() => c.abort(), ms), o = { method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', redirect: 'error', referrerPolicy: 'no-referrer', headers: { 'Content-Type': 'application/json' }, body: letter, signal: c.signal };
    try { new Request(url, { targetAddressSpace: 'loopback' }); o.targetAddressSpace = 'loopback'; } catch (e) { /* a browser that does not know the word yet: 127.0.0.1 alone is enough there */ }
    try { return await go(url, o); } catch (e) { return { status: 0, late: c.signal.aborted }; } finally { clearTimeout(t); }
  }
  /** letters leave one after the other, in every tab: their numbers only go up, and one that overtakes makes the other an old one */
  const turn = (f) => { const all = () => (locks && locks.request ? locks.request(KEY, f) : f()), p = line.then(all, all); line = p.catch(() => {}); return p; };
  async function ask(method, path, body, { ms = 90000, take = 10000 } = {}) {
    const R = await seals();
    for (let i = 0; i < 4; i++) {
      let k, n; const r = await turn(async () => {
        k = rec(); if (!k) return null; n = top = Math.max((k.n || 0) + 1, top + 1, Math.floor(clock() * 1000)); put({ ...k, n });
        const letter = JSON.stringify(await R.seal(R.un64(k.key), 'b', k.id, n, { method, path, ...(body ? { body } : {}) }, clock())); return letter.length > MOST ? { status: 413 } : knock('/box', letter, take);
      });
      if (!r) return no('This browser is not paired with your Mac yet.'); if (r.status === 413) return { ok: false, say: 'That is too long.' };
      if (r.status === 403 && i < 2) continue; if (r.status === 429 && i < 3) { await wait(1500); continue; }          // not taken, so the next letter cannot do it twice
      if (r.status === 403) { out = true; told = -Infinity; return no('Your Mac does not know this browser any more. Pair it again.'); } if (r.status === 429) return no('That was too much at once. Try again in a minute.');
      if (r.status !== 200) { told = -Infinity; return no(r.late ? 'Your Mac did not answer. I cannot tell if it got that, so look before you ask again.' : 'Your Mac is not answering.'); }
      let t; const late = new Promise((ok) => { t = setTimeout(ok, ms * pace, no('Your Mac has not answered yet. It is still on it, so look before you ask again.')); });
      const said = (async () => { let d = null; try { const b = JSON.parse(await r.text()).box; if (b && b.n === n) d = await R.unseal(R.un64(k.key), 'd', k.id, b); } catch (e) { /* cut in the middle */ } told = d ? clock() : -Infinity; return d || no('Your Mac stopped in the middle of that. Look before you ask again.'); })();
      try { return await Promise.race([said, late]); } finally { clearTimeout(t); }
    }
  }
  const mac = { mac: true, agent: 'jarvis', get: (path) => ask('GET', path), post: (path, body) => ask('POST', path, { agent: 'jarvis', ...body }), run: (tool, args) => mac.post('run', { tool, args: args || {} }), say: (text) => mac.post('say', { text }) };
  async function OS({ ask: tap = false } = {}) {
    if (!can() || !rec() || out) return null; if (clock() - told < 45) return mac; if (!tap && clock() - missed < 5) return null; const ms = tap ? 60000 : FAST;          // a Mac that just did not answer is not asked again for every word
    const look = async () => { const p = await allowed(); if (p === 'denied' || p === 'prompt' && !tap) return null; const r = await ask('GET', 'stamp', null, { take: ms - 100, ms: ms - 100 }); return r && !r.off ? mac : null; };
    let t; const r = await Promise.race([look().catch(() => null), new Promise((ok) => { t = setTimeout(ok, ms * pace, null); })]); clearTimeout(t); if (!r) missed = clock(); return r;
  }
  async function pair(code) {
    if (!can()) return { ok: false, say: desk() ? SAFARI : NOT }; const clean = String(code || '').toUpperCase().replace(/[^A-Z0-9]/g, ''); if (clean.length !== 12) return { ok: false, say: 'The code has 12 letters and numbers. It is on your Mac.' };
    try {
      const R = await seals(), w = await crypto.subtle.importKey('raw', enc.encode(clean), 'PBKDF2', false, ['deriveBits']), first = new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode(SALT), iterations: ROUNDS }, w, 256));
      const id = Array.from(rnd(8), (b) => b.toString(16).padStart(2, '0')).join(''), r = rnd(32), name = (/\b(Firefox|Edg|OPR)\//.exec(ua()) || ['', 'Chrome'])[1].replace('Edg', 'Edge').replace('OPR', 'Opera');
      const a = await knock('/pair', JSON.stringify(await R.seal(first, 'b', id, 0, { do: 'pair', r: R.b64(r), name }, clock())), 90000);          // long: Chrome asks him first
      if (a.status === 403) return { ok: false, say: 'That code is not right, or too old. Look at your Mac once more.' }; if (a.status === 429) return { ok: false, say: 'That was too much at once. Try again in a minute.' };
      if (a.status !== 200) { const p = await allowed(); return { ok: false, say: p === 'denied' ? 'This browser does not let the site reach your Mac. Click the sign beside the address, allow it, then type the code again.' : p === 'prompt' ? 'Your Mac did not answer. If the browser asked whether the site may reach this device, say yes there. If not, say on the Mac: pair this browser. Then type the code again.' : 'Your Mac did not answer. On the Mac, open Olympus and say: pair this browser.' }; }
      const b = (await a.json()).hello, h = b && b.n === 0 ? await R.unseal(first, 'd', id, b) : null; if (!h || !h.r) return { ok: false, say: 'That answer did not come from your Mac, so I did not pair.' };
      const k = { id, key: R.b64(await hmac(first, cat(enc.encode('olympus door'), r, R.un64(h.r)))), mac: String(h.name || 'Mac').slice(0, 40), n: 0, made: clock() }; if (!put(k)) return { ok: false, say: 'This browser keeps nothing for the site, so it cannot stay paired.' };
      out = false; missed = -Infinity; told = clock(); allowed(); return { ok: true, say: `Paired. This browser reaches your ${k.mac} directly now.` };
    } catch (e) { return { ok: false, say: 'That did not work in this browser. Try again.' }; }
  }
  async function unpair() {
    const k = rec(); let t; if (k && !out && can()) await Promise.race([allowed().then((p) => (p === 'denied' || p === 'prompt' ? null : ask('POST', 'run', { agent: 'jarvis', tool: 'mac_browser_off', args: { browser: k.id } }, { take: FAST, ms: FAST }))).catch(() => null), new Promise((ok) => { t = setTimeout(ok, FAST * pace); })]);
    clearTimeout(t); put(null); told = missed = -Infinity; out = false; return { ok: true, say: 'This browser is not paired with your Mac any more.' };
  }
  const state = () => { const k = rec(); return { can: can(), paired: !!k && !out, mac: (k && k.mac) || '', why: can() ? '' : desk() ? SAFARI : NOT, ask: !!k && grant === 'prompt', fault: out ? 'Your Mac does not know this browser any more. Pair it again.' : grant === 'denied' ? 'This browser does not let the site reach your Mac.' : '' }; };
  return { state, pair, OS, unpair };
}
let one = null; const it = () => (one = one || make());
export const state = () => it().state(), pair = (code) => it().pair(code), OS = (o) => it().OS(o), unpair = () => it().unpair();
export default { state, pair, OS, unpair };
