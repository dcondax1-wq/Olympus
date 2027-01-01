// "TEST YOURSELF" (owner's JARVIS night, 2026-12-30): every part of JARVIS tried for real on the phone in his hand, in about two seconds, and the one step for each part that waits for him.
//   createCheckup({ J, OS, talk, voice, win, now, wait }) -> { id, match(text), ask(text) -> Promise<reply> }         all optional: the page's own things are taken when nothing is given (tests pass pretend ones)
//   tried for real   the engine (one question it has to understand), the free AI keys (one tiny request to each provider he saved a key for), his notes (are they linked and read), the site (one small file), the memory (one line written and read back)
//   asked, not used  microphone and camera: only whether the phone allows them. Nothing is recorded, no light goes on
//   never            a key, a note, a name or a number in the answer: only which part works. The reply is private: false for that reason
// The picture is the list itself, done = it works. Test: tests/test_jarvis_checkup.mjs
const str = (x, n) => String(x == null ? '' : x).replace(/\s+/g, ' ').trim().slice(0, n || 200);
const HE = "^(?:(?:hey|ok|okay|so|and|please|jarvis|can you|could you|will you|now)[, ]+)*", END = '(?:[, ]+(?:please|jarvis|now|for me|sir|quickly|real quick))*[.!?]*$', rx = (s) => new RegExp(HE + '(?:' + s + ')' + END, 'i');
const ASK = [
  rx("(?:test|check|examine|diagnose) (?:yourself|your ?self|your (?:own )?(?:systems?|parts|connections?))(?: (?:out|over))?"),
  rx("(?:(?:run|do|start|give me|perform|show me) )?(?:a |an |the |your |me )*(?:full |quick |complete )?(?:self[- ]?(?:test|check|diagnos\\w+)|systems? (?:check|test|diagnos\\w+)|diagnostics?(?: on yourself)?|jarvis (?:check|test|checkup)|check[- ]?up(?: on yourself)?)"),
  rx("(?:are|is) (?:all |every |everything |all of )*(?:of )?(?:your|the|jarvis'?s?) (?:systems?|parts|connections?) (?:all )?(?:online|working|up|running|ok|okay|good|operational|ready|connected)"),
  rx("(?:are you|is jarvis) (?:fully |completely |all )?(?:operational|functional|connected|set up|working(?: (?:right|properly|ok|okay|fully|on this phone))?)"),
  rx("(?:what(?:'s| is)|whats) (?:not working|broken|wrong|missing|working|connected|not connected)(?: (?:with|on|in|for) (?:you|jarvis|yourself))"),
  rx("what (?:do|are) (?:you|jarvis) (?:still )?(?:need(?:ing)?|miss(?:ing)?)(?: from me)? to (?:work|be|run|get) (?:fully|better|properly|smarter|right|complete|at your best|at full power)"),
  rx("(?:what|which) (?:parts? )?(?:of you|of jarvis) (?:is|are|do|does)(?: not|n't)? (?:work|working|connected|set up)"),
];
const NAMES = { groq: 'Groq', gemini: 'Google', openrouter: 'OpenRouter', anthropic: 'Claude' };

export function createCheckup(o0) {
  const o = o0 || {}, W = o.win || globalThis, now = o.now || (() => Date.now()), LIMIT = o.wait || 9000;
  const J = () => (o.J !== undefined ? o.J : W.JARVIS_SMART), OS = () => (o.OS !== undefined ? o.OS : W.OS), talk = () => (o.talk !== undefined ? o.talk : W.JLIVE_TALK), voice = () => (o.voice !== undefined ? o.voice : W.JVOICE);
  const by = (p, ms) => Promise.race([Promise.resolve().then(() => p()).catch(() => null), new Promise((ok) => setTimeout(() => ok(undefined), ms))]);          // undefined = too slow
  const saved = (k) => { try { return JSON.parse(W.localStorage.getItem(k) || 'null'); } catch (e) { return null; } };
  const allowed = async (name) => { const P = W.navigator && W.navigator.permissions; if (!P || !P.query) return ''; const x = await by(() => P.query({ name }), 1500); return x ? x.state : ''; };
  // each gives { t: the part, ok: true | false | null (his choice, nothing is wrong), say: what is true, fix: his one step }
  const PARTS = {
    async answers() { const j = J(); if (!j) return { t: 'My answers', ok: false, say: 'My answers did not load.', fix: 'Close Olympus and open it again.' }; if (j.ready) await by(() => j.ready, 6000); return { t: 'My answers', ok: true }; },
    async engine() {
      const O = OS(); if (!O) return { t: 'My hands (timers, lists, notes)', ok: false, say: 'The part that does things is still starting.', fix: 'Wait ten seconds, then say "test yourself" again.' };
      const x = await by(() => O.get('can?q=' + encodeURIComponent('set a timer for 5 minutes')), 5000); return x && (x.tool || x.agent || x.plan) ? { t: 'My hands (timers, lists, notes)', ok: true } : { t: 'My hands (timers, lists, notes)', ok: false, say: 'The part that does things did not answer.', fix: 'Close Olympus and open it again.' };
    },
    async key() {
      const j = J(), k = (() => { const s = saved('jarvis.smart'); return s && s.keys && typeof s.keys === 'object' ? Object.keys(s.keys).filter((p) => NAMES[p] && s.keys[p]) : []; })(), on = (saved('jarvis.smart') || {}).on !== false, t = 'My free mind (AI key)';
      if (!k.length) return { t, ok: false, say: 'I have no AI key, so I answer only from your own pages and my rules.', fix: 'Say "set up smart mode": one free key from Google, three minutes, no card.', big: true };
      if (!on) return { t, ok: false, say: 'Your AI key is saved but switched off.', fix: 'Open Settings on this page, "JARVIS\'s AI brain", and tap Save.' };
      if (!j || typeof j.testKey !== 'function') return { t, ok: null, say: 'Your AI key is saved. I could not try it just now.' };
      const L = await Promise.all(k.map(async (p) => ({ p, r: await by(() => j.testKey({ provider: p }), LIMIT) }))), good = L.filter((x) => x.r && x.r.ok), bad = L.filter((x) => !(x.r && x.r.ok));
      const why = bad.map((x) => (x.r && (x.r.line || x.r.error) ? str(x.r.line || x.r.error, 160) : `${NAMES[x.p]} did not answer in time`)).join('. ');
      return good.length ? { t: `${t}: ${good.map((x) => NAMES[x.p]).join(' and ')}`, ok: true, say: bad.length ? `${why}.` : '' } : { t, ok: false, say: `${why}.`, fix: bad[0].r && bad[0].r.fix ? str(bad[0].r.fix, 200) : /refused/.test(why) ? 'Copy the key again and paste it in Settings, "JARVIS\'s AI brain".' : /resting|limit/.test(why) ? 'Nothing to do: it comes back by itself.' : 'Try again when the signal is better.' };
    },
    async live() {
      const s = saved('jarvis.smart') || {}, has = !!(s.keys && s.keys.gemini) && s.on !== false, t = 'A real talk (one tap, then just speak)'; if (!talk()) return { t, ok: false, say: 'The live voice did not load.', fix: 'Close Olympus and open it again.' };
      return has ? { t, ok: true, say: 'The live talk is ready. I only know it works for sure once you tap the microphone and speak.' } : { t, ok: false, say: 'The live talk needs the free Google key.', fix: 'Tap "Have a real talk with JARVIS" and follow the three steps.', big: true, same: 'key' };
    },
    async voice() { const V = voice(), t = 'My voice', off = (() => { try { return W.localStorage.getItem('jarvis.speak') === 'off'; } catch (e) { return false; } })(); if (off) return { t, ok: null, say: 'My voice is off, as you set it.', fix: 'Say "talk to me" to turn it on.' }; const has = !!(V && V.say) || !!(W.speechSynthesis && W.speechSynthesis.speak); return has ? { t, ok: true } : { t, ok: false, say: 'This browser has no voice for me.', fix: 'Open Olympus from your Home Screen.' }; },
    async mic() { const s = await allowed('microphone'), t = 'Hearing you'; return s === 'denied' ? { t, ok: false, say: 'The microphone is blocked for Olympus.', fix: 'On the iPhone: Settings, Apps, Safari, Microphone, Ask or Allow.' } : s === 'granted' ? { t, ok: true } : { t, ok: null, say: 'The microphone asks you the first time you tap it.', fix: 'Tap Allow then.' }; },
    async camera() { const s = await allowed('camera'), t = 'Seeing'; return s === 'denied' ? { t, ok: false, say: 'The camera is blocked for Olympus.', fix: 'On the iPhone: Settings, Apps, Safari, Camera, Ask or Allow.' } : s === 'granted' ? { t, ok: true } : { t, ok: null, say: 'The camera asks you the first time.', fix: 'Tap Allow then.' }; },
    async notes() {
      const j = J(), V = j && j.vault, t = 'Your Obsidian notes'; let s = null; try { s = V && typeof V.status === 'function' ? V.status() : null; } catch (e) { s = null; }
      if (!s || !s.on) return { t, ok: false, say: 'Your Obsidian notes are not linked on this phone.', fix: 'Tap the Obsidian box on Home, once.' };
      if (s.error) return { t, ok: false, say: str(s.error, 160), fix: 'Tap the Obsidian box on Home and link it again.' }; return { t, ok: true, say: s.busy ? 'I am still reading your notes.' : '' };
    },
    async memory() { const t = 'My memory'; try { const k = 'jarvis.checkup.try', v = String(now()); W.localStorage.setItem(k, v); const same = W.localStorage.getItem(k) === v; W.localStorage.removeItem(k); if (same) return { t, ok: true }; } catch (e) { /* full or private browsing */ } return { t, ok: false, say: 'This phone does not let me keep anything.', fix: 'Leave private browsing, or free some space.' }; },
    async site() { const f = o.fetch || W.fetch, t = 'The line to your dashboards'; if (!f) return { t, ok: null }; const t0 = now(), r = await by(() => f.call(W, new URL('./sw.js?t=' + t0, o.base || import.meta.url).href, { cache: 'no-store' }), 5000); return r && r.ok ? { t, ok: true, ms: now() - t0 } : { t, ok: false, say: 'No signal to the site right now. I work from what is on this phone.', fix: 'Nothing to do: it comes back with the signal.' }; },
  };
  return {
    id: 'checkup',
    match(text) { const t = str(text, 160).replace(/[\u2018\u2019]/g, "'"); return t.length > 3 && ASK.some((r) => r.test(t)); },
    async ask(text, more) {
      if (text != null && !this.match(text)) return null; const step = (more && more.step) || (() => {}), names = { answers: 'my answers', engine: 'my hands', key: 'my mind', live: 'the live talk', voice: 'my voice', mic: 'my hearing', camera: 'my eyes', notes: 'your notes', memory: 'my memory', site: 'the line to the site' };
      const L = await Promise.all(Object.keys(PARTS).map(async (id) => { const x = (await by(() => PARTS[id](), LIMIT + 1500)) || { t: names[id], ok: null, say: `I could not check ${names[id]} in time.` }; step(`Checked ${names[id]}`); return { id, ...x }; }));
      const good = L.filter((x) => x.ok === true), bad = L.filter((x) => x.ok === false), soft = L.filter((x) => x.ok === null), one = bad.filter((x) => !(x.same && bad.some((y) => y.id === x.same))), n = L.length;
      const head = !bad.length ? (soft.length ? `${good.length} of ${n} parts work, sir, and nothing is broken.` : `All ${n} parts of me work, sir.`) : `${good.length} of ${n} parts work, sir. ${one.length === 1 ? 'One thing needs you.' : `${one.length} things need you.`}`;
      const need = one.map((x, i) => `${one.length > 1 ? `${i + 1}. ` : ''}${x.say} ${x.fix || ''}`.trim()), info = [...soft, ...good].map((x) => x.say).filter(Boolean);
      return { intent: 'checkup', src: 'checkup', private: false, from: 'Tried just now on this device', links: [], ok: !bad.length, text: [head, ...need, ...info].join('\n'), say: one.length ? `${head} ${one[0].say} ${one[0].fix || ''}`.trim() : head, parts: L.map(({ id, ok }) => ({ id, ok })),
        visual: { kind: 'steps', title: 'Systems check', unit: '', data: { items: L.map((x) => ({ t: x.t, done: x.ok === true })) }, from: 'Tried just now on this device' } };
    },
  };
}
