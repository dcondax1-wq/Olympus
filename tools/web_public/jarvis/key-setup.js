// key-setup.js: JARVIS's own AI key in one minute, over the October screen: open Google's page, paste, and he says hello. Test: tests/test_p0101_brain_key.cjs
//   const K = createKeySetup({ J: window.JARVIS_SMART })
//   K.wants('set up smart mode') -> true            K.open({ why?, text?, provider? }) -> true ("add my groq key" as text opens the Groq side)     K.close()
//   await K.borrow() -> { text, used: true } | null the Google key he gave the videos page, taken over once; the line is shown once
//   await K.drop('do not use that key') -> reply | null   he wants that key back out
// A key goes to its own company and to localStorage 'jarvis.smart' (J.setSmart), nowhere else: no log, no error text, not in the page once it is saved.

const SMART = 'jarvis.smart', VIDEOS = 'lit.videos.key', BORROW = 'jarvis.borrow';          // BORROW: 'yes' = taken over and said so, 'no' = he does not want it
export const PLACES = {
  gemini: { name: 'Google', page: 'https://aistudio.google.com/apikey', tap: 'Free, no card. Tap “Create API key”, then copy it.', starts: 'AIza or AQ.',
    title: 'My brain, in one minute', why: 'With a free key from Google I can answer anything you ask.', note: 'With a free key, Google may use what you ask to improve its products. Your notes, mail and bills stay on this device unless you say “send it”.',
    other: 'A second free key, from Groq, makes me quicker and carries on when Google’s turns are used.', to: 'groq' },
  groq: { name: 'Groq', page: 'https://console.groq.com/keys', tap: 'Free, no card. Tap “Create API Key”, name it JARVIS, then copy it.', starts: 'gsk_',
    title: 'A second key, from Groq', why: 'It makes me quicker, and carries on when Google’s free turns for the day are used.', note: 'What you ask goes to Groq when it answers. Your notes, mail and bills stay on this device unless you say “send it”.',
    other: 'Back to the key from Google.', to: 'gemini' },
};
const NAMES = { gemini: 'Google', groq: 'Groq', openrouter: 'OpenRouter', anthropic: 'Anthropic' };

/* ------------------------------------------------------------------ what he says */
const PRE = "^(?!.*\\bi (?:get|be|become) (?:a lot |much |even |more )*(?:smart|clever|intell))\\W*(?:(?:jarvis|hey|ok|okay|please|so|and|now|sir|well|yes|can you|could you|can i|can we|let'?s|let me|i want(?: you)? to|i'?d like to|i wanna|help me(?: to)?|how (?:do|can|could|would|should) (?:i|we|you)|how to|show me how to|just|quickly|finally)[, ]+)*";
const POST = "(?: (?:from|with|for|to|in) (?:google|gemini|groq|ai studio|you|jarvis|your brain))?(?:[, ]+(?:now|please|for me|for you|again|today|jarvis|sir|here|right now|then|on this (?:phone|computer|device)|on my (?:phone|mac|pc)))*\\W*$";
const OF = '(?:the |your |my |a |an |some |free |real |new |own |smart |second |another |google |googles |google\'s |gemini |groq |api |jarvis(?:\'s)? )*', KEYS = `${OF}(?:(?:api |ai |brain )?key)`, BRAIN = `${OF}(?:smart (?:mode|brain|answers)|ai brain|ai mode|brain|ai)`, WHO = '(?:you|yourself|jarvis|him)', KNOWS = '(?:a lot |much |even |way |more )*(?:smart(?:er)?|clever(?:er)?|intelligent)';
/** the sentences that open the sheet. Never "test my key" (chain.js KEY_TEST), never "show me my key", never another kind of key or Google's calendar */
export const ASKS = new RegExp(PRE + '(?:' + [
  `(?:set ?up|turn on|switch on|activate|enable|unlock|connect|hook up|install) (?:${BRAIN}|${KEYS})`, `(?:turn|switch) ${BRAIN} on`, 'start (?:the |your )?smart (?:mode|brain)', 'smart (?:mode|brain)(?: on)?',
  `(?:add|enter|paste|put in|save) ${KEYS}`, `(?:change|replace|swap|update|get|make|create) (?:the |your |my |a |an |new |free |another |second )*(?:google |google's |gemini |groq |api |ai |brain )+key`, '(?:change|replace|swap|update) (?:my|your) key', 'get (?:a|the|my|your) (?:new |free )+key', `put ${KEYS} in`,
  '(?:connect|hook up|link|add) (?:to |up )?(?:gemini|groq)', '(?:connect|hook up|link)(?: you| yourself| jarvis)?(?: up)?(?: to| with)? google(?: ai| gemini| ai studio)?',
  `give ${WHO} (?:${BRAIN}|${KEYS})`, `(?:get|buy|find) ${WHO} a (?:real |new |better )?brain`, `make ${WHO} ${KNOWS}`, `(?:get|be|become) ${KNOWS.replace('(?:er)?', 'er')}`,
  `(?:i|i'?ve|i have)(?: have| got)?(?: just)?(?: got| made| copied)? (?:a|an|the|your|another|(?:my |a |the )?new|my (?:new |free )?(?:google|gemini|groq|api|ai)) ?(?:new |free |google |gemini |groq |api |ai )*key`, `here(?:'?s| is) ${KEYS}`,
].join('|') + ')' + POST, 'i');
const DROPS = /^\W*(?:(?:jarvis|hey|ok|okay|please|no|sir)[, ]+)*(?:(?:do not|don'?t|never|stop) (?:use|using|touch|take|taking) (?:that|this|the|my)(?: google| gemini)?(?: videos?(?: page)?(?:'s)?)? key(?: from the videos?(?: page)?)?|(?:forget|leave|drop|give back) (?:that|the videos?(?: page)?(?:'s)?) key(?: alone| from the videos?(?: page)?)?|leave my videos?(?: page)?(?:'s)? key alone)(?:[, ]+(?:please|again|anymore|any more|now|jarvis|sir))*\W*$/i;
const plain = (t) => String(t == null ? '' : t).slice(0, 300).replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim();

/* ------------------------------------------------------------------ whose key is it (the same starts as agent.js keyOwner) */
const WHOLE = /AIza[\w-]{30,}|AQ\.[\w.-]{20,}|gsk_\w{20,}|sk-or-[\w-]{20,}|sk-ant-(?!admin)[\w-]{20,}/;
export const ownerOf = (k) => (/^(?:AIza|AQ\.)/.test(k) ? 'gemini' : /^gsk_/.test(k) ? 'groq' : /^sk-or-/.test(k) ? 'openrouter' : /^sk-ant-(?!admin)/.test(k) ? 'anthropic' : '');
/** whatever came with it (a name in front, quotes, a line break in the middle) -> the key alone, '' = there is no whole key in it */
export function keyIn(raw) {
  const t = String(raw == null ? '' : raw).slice(0, 4000).replace(/[\u200b-\u200d\ufeff]/g, ''), m = WHOLE.exec(t); if (m) return m[0].replace(/[.]+$/, '');
  const j = WHOLE.exec(t.replace(/\s+/g, '')); return j ? (/^AIza/.test(j[0]) ? j[0].slice(0, 39) : j[0]) : '';          // AIza = always 39 signs, so words glued behind it are cut off; AQ. has no fixed length
}
/** pasted, but no key: what it is, and the one thing to do */
function notKey(raw, p) {
  const t = String(raw).trim(), P = PLACES[p], ask = `A key from ${P.name} starts with ${P.starts.replace(/\.$/, '. (with the dot)')}`;
  if (!t) return ['There is nothing to paste yet.', `Copy the key on ${P.name}’s page first.`]; if (/^https?:\/\//i.test(t)) return ['That is a web address, not the key.', `Copy the key itself on ${P.name}’s page.`];
  if (/^(?:AIza|AQ\.|gsk_|sk-or-|sk-ant-)/.test(t)) return ['That is only a piece of the key.', `Use the copy button next to it on ${P.name}’s page, then paste again.`]; return ['That is not a key I know.', `${ask}${/[.)]$/.test(ask) ? '' : '.'} Copy it again and paste it here.`.replace(/\)(?= Copy)/, ').')];
}

/* ------------------------------------------------------------------ the look: the October panel (renaissance/jarvis-october.css), its colours and fonts */
const CSS = `
dialog.jks{position:fixed;inset:0 auto auto 0;width:100%;height:100%;max-width:none;max-height:none;margin:0;border:0;padding:calc(env(safe-area-inset-top,0px) + 12px) 10px calc(env(safe-area-inset-bottom,0px) + 10px);background:none;color:var(--tx,#ece9f2);font:500 18px/1.32 var(--ob,"Rajdhani",sans-serif);letter-spacing:.005em;overflow:hidden;overscroll-behavior:contain;-webkit-text-size-adjust:100%;text-align:left}
dialog.jks[open]{display:flex;align-items:flex-end;justify-content:center}
dialog.jks::backdrop{background:linear-gradient(rgba(4,2,10,.5),rgba(4,2,10,.86) 55%)}
.jks *,.jks *::before,.jks *::after{box-sizing:border-box}.jks [hidden]{display:none!important}
.jks-c{--cut:polygon(0 0,calc(100% - 18px) 0,100% 18px,100% 100%,18px 100%,0 calc(100% - 18px));position:relative;display:flex;width:100%;max-width:520px;max-height:100%;padding:1px;background:linear-gradient(150deg,var(--c3,#c084fc),rgba(118,72,190,.75) 24%,rgba(118,72,190,.55) 70%,var(--c,#a855f7));clip-path:var(--cut);animation:jks-in .26s cubic-bezier(.2,.7,.2,1) both}
.jks-i{flex:1;min-width:0;overflow:auto;overscroll-behavior:contain;padding:18px 18px 20px;background:radial-gradient(120% 70% at 50% 0,rgba(var(--cr,168,85,247),.15),transparent 70%),#0a0712;clip-path:var(--cut)}
.jks-c::after{content:"";position:absolute;left:0;top:0;width:64px;height:3px;background:linear-gradient(90deg,var(--c3,#c084fc),var(--c,#a855f7));box-shadow:0 0 12px rgba(var(--cr,168,85,247),.9);pointer-events:none}
.jks header{display:flex;align-items:flex-start;gap:8px;margin:0;padding:0;background:none;border:0}
dialog.jks h2{flex:1;margin:0;padding:9px 0 0;font:600 20px/1.25 var(--od,"Orbitron",sans-serif);letter-spacing:.02em;text-transform:none;color:#fff;text-shadow:0 0 18px rgba(var(--cr,168,85,247),.75);outline:0;text-wrap:balance}
dialog.jks p{margin:0;padding:0;font:inherit;color:#c9c3d6;max-width:none}
.jks-w{padding:2px 0 16px!important}
dialog.jks :is(button,a){-webkit-appearance:none;appearance:none;display:inline-flex;align-items:center;justify-content:center;min-height:52px;min-width:44px;margin:0;padding:6px 18px;border:1px solid rgba(118,72,190,.9);border-radius:0;background:rgba(var(--cr,168,85,247),.09);color:#d9bcfd;font:700 19px/1.15 var(--ob,"Rajdhani",sans-serif);letter-spacing:.02em;text-align:center;text-decoration:none;text-transform:none;text-shadow:none;box-shadow:none;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;transition:background-color .15s linear,border-color .15s linear,color .15s linear}
dialog.jks :is(button,a):hover{background:rgba(var(--cr,168,85,247),.2)}dialog.jks :is(button,a):active{background:rgba(var(--cr,168,85,247),.34)}
dialog.jks :is(button,a).on{border-color:var(--c3,#c084fc);background:linear-gradient(#7d35d6,#5b21b6);color:#fff;box-shadow:inset 0 1px 0 rgba(255,255,255,.18)}dialog.jks :is(button,a).on:hover{background:linear-gradient(#8a42e2,#6527c6)}
dialog.jks button:disabled{opacity:.45;cursor:default}
dialog.jks :is(button,a,input):focus-visible{outline:2px solid #fff;outline-offset:2px}
dialog.jks .jks-x{flex:none;width:44px;min-height:44px;margin:0 -6px 0 0;padding:0;border-color:transparent;background:none;color:#cfc6de}
.jks ol{list-style:none;margin:0;padding:0;display:grid}
.jks li{position:relative;display:grid;grid-template-columns:34px minmax(0,1fr);gap:0 14px;margin:0;padding:0 0 18px}
.jks li:not(:last-child) .jks-n{margin-top:9px}.jks li::before{content:"";position:absolute;left:16.5px;top:43px;bottom:-9px;width:1px;background:rgba(var(--cr,168,85,247),.4)}.jks li:last-child::before{display:none}.jks li:nth-child(2)::before{bottom:0}
.jks-n{display:grid;place-items:center;width:34px;height:34px;border:1px solid rgba(118,72,190,.9);font:600 17px/1 var(--od,"Orbitron",sans-serif);color:#b9a9d4;background:#0a0712;transition:color .2s linear,border-color .2s linear,background-color .2s linear}
.jks li[data-s="now"] .jks-n{border-color:var(--c3,#c084fc);color:#fff;background:rgba(var(--cr,168,85,247),.3);box-shadow:0 0 14px rgba(var(--cr,168,85,247),.5)}
.jks li[data-s="ok"] .jks-n{border-color:var(--c,#a855f7);color:transparent;background:rgba(var(--cr,168,85,247),.2)}.jks li[data-s="ok"] .jks-n::after{content:"";grid-area:1/1;width:8px;height:14px;margin-top:-4px;border:solid #e6d3ff;border-width:0 2px 2px 0;transform:rotate(42deg)}.jks-n>span{grid-area:1/1}
.jks-b{min-width:0;display:grid;gap:8px}.jks-b>a{width:100%}
.jks-f{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
dialog.jks input{-webkit-appearance:none;appearance:none;width:100%;min-width:0;height:52px;margin:0;padding:0 14px;border:1px solid rgba(118,72,190,.9);border-radius:0;background:#05030a;color:#fff;font:500 18px/1.2 var(--ob,"Rajdhani",sans-serif);letter-spacing:.02em;box-shadow:none}
dialog.jks input::selection{background:#6d28d9;color:#fff}dialog.jks input::placeholder{color:#a79fb8;opacity:1}dialog.jks input:focus{border-color:var(--c3,#c084fc)}
.jks-3{min-height:54px;align-content:start;padding-top:4px}
dialog.jks .jks-m{color:#fff;font-weight:600;font-size:19px;line-height:1.25}dialog.jks .jks-m.soft{color:#c9c3d6;font-weight:500;font-size:18px}
.jks[data-s="bad"] .jks-m{color:#ff9db0!important}.jks[data-s="good"] .jks-m{color:#fff!important;text-shadow:0 0 18px rgba(var(--cr,168,85,247),.9)}
.jks-l{position:relative;height:2px;margin-top:2px;overflow:hidden;background:rgba(var(--cr,168,85,247),.25)}.jks-l::after{content:"";position:absolute;inset:0;width:38%;background:linear-gradient(90deg,transparent,var(--c3,#c084fc),#fff,var(--c3,#c084fc),transparent);animation:jks-go 1.15s linear infinite}
.jks-a{display:flex;flex-wrap:wrap;gap:8px;padding-top:4px}.jks-a>*{flex:1 1 auto}
dialog.jks .jks-o{width:100%;min-height:52px;justify-content:space-between;gap:12px;margin-top:2px;padding:10px 2px;border-width:1px 0;border-color:rgba(118,72,190,.5);background:none;color:#d9bcfd;font-size:18px;font-weight:600;line-height:1.25;letter-spacing:.005em;text-align:left}dialog.jks .jks-o[data-back]{justify-content:flex-start}dialog.jks .jks-o svg{flex:none}
dialog.jks .jks-p{padding-top:12px;font-size:17px;line-height:1.3;color:#b3abc4}
@keyframes jks-in{from{opacity:0;transform:translateY(16px)}}@keyframes jks-go{from{transform:translateX(-100%)}to{transform:translateX(265%)}}
@media (min-width:700px){dialog.jks[open]{align-items:center}.jks-i{padding:24px 28px 26px}dialog.jks h2{font-size:22px;padding-top:6px}dialog.jks::backdrop{background:rgba(4,2,10,.68)}}
@media (prefers-reduced-motion:reduce){.jks-c{animation:none}.jks-l::after{animation:none;width:100%}}`;
const SVG = (d) => `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;

/* ------------------------------------------------------------------ the sheet */
// a refusal after which the key is still good or still unknown: it is kept, so he need not paste it again. Every other one: that key will never work here and is not kept
const KEEP = /^(?:waking|verify|place|offline|busy|slow|limit)$/;
export function createKeySetup({ J, doc = document, store = localStorage } = {}) {
  const W = doc.defaultView || window, brain = () => (typeof J === 'function' ? J() : J) || W.JARVIS_SMART || null, get = (k) => { try { return store.getItem(k) || ''; } catch (e) { return ''; } }, put = (k, v) => { try { store.setItem(k, v); } catch (e) { /* a private window */ } };
  const saved = () => { try { const v = JSON.parse(get(SMART) || '{}'); return v && typeof v === 'object' ? v : {}; } catch (e) { return {}; } }, keyOf = (p) => { const k = (saved().keys || {})[p]; return typeof k === 'string' ? k.trim() : ''; };
  const tell = (detail) => W.dispatchEvent(new W.CustomEvent('jarvis:smart', { detail: { from: 'key-setup', ...detail } })), awake = (B) => Promise.race([Promise.resolve(B && B.ready).catch(() => 0), new Promise((ok) => setTimeout(ok, 8000))]);
  const el = (tag, cls, text) => { const n = doc.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; }, btn = (cls, text, fn) => { const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', fn); return b; };
  const here = () => (/iPhone|iPad|Android/.test(W.navigator.userAgent) ? 'phone' : 'computer');
  let box = null, U = null, side = 'gemini', was = null, shut = 0, run = 0, busy = false, typed = 0;

  function build() {
    if (!doc.getElementById('jks-css')) { const s = el('style', '', CSS); s.id = 'jks-css'; doc.head.append(s); }
    box = el('dialog', 'jks'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-labelledby', 'jks-t'); box.setAttribute('aria-describedby', 'jks-w'); const card = el('div', 'jks-c'), inner = el('div', 'jks-i'), head = el('header'), list = el('ol');
    const step = (n) => { const li = el('li'), c = el('div', 'jks-n'), b = el('div', 'jks-b'); c.append(el('span', '', String(n))); c.setAttribute('aria-hidden', 'true'); li.append(c, b); list.append(li); return { li, b }; }, s1 = step(1), s2 = step(2), s3 = step(3);
    U = { s1: s1.li, s2: s2.li, s3: s3.li, t: el('h2'), w: el('p', 'jks-w'), go: el('a'), tap: el('p'), f: el('input'), paste: btn('', 'Paste', clip), m: el('p', 'jks-m'), d: el('p'), l: el('div', 'jks-l'), a: el('div', 'jks-a'), o: btn('jks-o', '', () => turn(PLACES[side].to)), p: el('p', 'jks-p') };
    U.t.id = 'jks-t'; U.t.tabIndex = -1; U.w.id = 'jks-w'; const x = btn('jks-x', '', close); x.innerHTML = SVG('m6 6 12 12M18 6 6 18'); x.setAttribute('aria-label', 'Close'); U.go.target = '_blank'; U.go.rel = 'noopener noreferrer'; U.go.addEventListener('click', () => setTimeout(() => { if (!busy && !shut) mark(2); }, 350));
    Object.assign(U.f, { type: 'password', autocomplete: 'off', spellcheck: false, placeholder: 'Your key' }); for (const [k, v] of [['autocapitalize', 'off'], ['autocorrect', 'off'], ['data-1p-ignore', ''], ['data-lpignore', 'true'], ['enterkeyhint', 'go']]) U.f.setAttribute(k, v);
    U.f.addEventListener('input', (e) => { clearTimeout(typed); if (busy) return; if (/paste|drop|replacement/i.test(e.inputType || '') || keyIn(U.f.value)) typed = setTimeout(() => take(U.f.value, true), keyIn(U.f.value) ? 60 : 250); }); U.f.addEventListener('focus', () => { if (U.f.value) U.f.select(); });
    const say = el('div'); say.setAttribute('role', 'status'); say.style.cssText = 'display:grid;gap:4px'; say.append(U.m, U.d); s1.b.append(U.go, U.tap); const row = el('div', 'jks-f'); row.append(U.f, U.paste); s2.b.append(row); s3.b.classList.add('jks-3'); s3.b.append(say, U.l, U.a);
    head.append(U.t, x); inner.append(head, U.w, list, U.o, U.p); card.append(inner); box.append(card);
    box.addEventListener('cancel', (e) => { e.preventDefault(); close(); }); let beside = false; box.addEventListener('pointerdown', (e) => { beside = e.target === box; }); box.addEventListener('click', (e) => { if (e.target === box && beside) close(); });
    for (const k of ['keydown', 'keyup', 'paste', 'copy', 'drop']) box.addEventListener(k, (e) => e.stopPropagation());          // the page has its own keys (Space talks, N writes) and its own paste: what he pastes here is for this field alone
    box.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { e.preventDefault(); close(); } if (e.key === 'Enter' && e.target === U.f) { e.preventDefault(); clearTimeout(typed); if (!busy) take(U.f.value, true); } if (e.key !== 'Tab') return;
      const F = [...box.querySelectorAll('button,a,input')].filter((n) => !n.disabled && n.offsetParent), a = F[0], z = F[F.length - 1], at = doc.activeElement; if (e.shiftKey ? at === a || !F.includes(at) : at === z) { e.preventDefault(); (e.shiftKey ? z : a).focus(); }
    });
    doc.body.append(box);
  }
  /** which of the three is next: that one is lit, its button is the filled one */
  const mark = (n) => { [U.s1, U.s2, U.s3].forEach((li, i) => { li.dataset.s = i + 1 < n ? 'ok' : i + 1 === n ? 'now' : ''; }); U.go.classList.toggle('on', n === 1); U.paste.classList.toggle('on', n === 2); };
  /** the third step speaks: one line, what to do, buttons for it */
  function speak(state, line, more, acts) { box.dataset.s = state; U.m.textContent = line; U.m.classList.toggle('soft', state === 'rest'); U.d.textContent = more || ''; U.d.hidden = !more; U.l.hidden = state !== 'test'; U.a.replaceChildren(...(acts || [])); U.a.hidden = !(acts || []).length; }
  function turn(p, why) {
    if (busy) return; clearTimeout(shut); shut = 0; clearTimeout(typed); side = PLACES[p] ? p : 'gemini'; const P = PLACES[side], has = !!keyOf(side), off = has && saved().on === false; U.f.value = ''; U.f.readOnly = false; U.paste.disabled = false;
    U.t.textContent = P.title; U.w.textContent = why || P.why; U.go.textContent = `Open ${P.name}’s key page`; U.go.href = P.page; U.tap.textContent = P.tap; U.f.setAttribute('aria-label', `The key from ${P.name}`); U.o.textContent = P.other; U.o.hidden = side === 'gemini' && !!keyOf('groq'); U.o.toggleAttribute('data-back', side !== 'gemini'); U.o.insertAdjacentHTML(side === 'gemini' ? 'beforeend' : 'afterbegin', SVG(side === 'gemini' ? 'm9 5 7 7-7 7' : 'm15 5-7 7 7 7')); U.p.textContent = P.note; mark(off ? 3 : 1);
    if (off) speak('rest', `Your key from ${P.name} is here, only switched off.`, '', [btn('on', 'Turn it on', again)]); else if (has) speak('rest', `Your key from ${P.name} is here. A new one takes its place.`, '', [btn('', 'Test it', again)]); else speak('rest', 'I test it myself and say hello.');
  }
  const pick = () => { if (U.f.value && doc.activeElement === U.f) U.f.select(); };          // the next paste replaces what stands there
  /** the Paste button: the phone asks once, then the key is here. No right to read it: the field waits, one long press does the same */
  async function clip() {
    if (busy) return; let t = null; try { t = await W.navigator.clipboard.readText(); } catch (e) { t = null; } if (!box || !box.open || busy) return; if (t == null) { mark(2); U.f.focus(); speak('rest', here() === 'phone' ? 'Hold your finger on the field, then tap Paste.' : 'Press Ctrl V now, or Command V on a Mac.'); return; } take(t, false);
  }
  function take(raw, inField) { if (busy) return; const k = keyIn(raw); if (!k) { if (!inField) U.f.value = ''; const [a, b] = notKey(raw, side); mark(2); speak('bad', a, b); pick(); return; } U.f.value = k; test(k); }
  const again = () => { const k = keyIn(U.f.value); return test(k); };
  /** k = a key he just pasted, '' = the one that is saved */
  async function test(k) {
    if (busy) return; const p = k ? ownerOf(k) : side, me = ++run, B = brain(), nm = NAMES[p], show = () => me === run && box && box.open; if (p !== side && PLACES[p]) { turn(p); U.f.value = k; }          // a Groq key on the Google side: it is known by its first letters
    busy = true; U.f.readOnly = true; U.paste.disabled = true; U.o.disabled = true; mark(3); speak('test', 'Testing'); let r = null, kept = !k;
    const keep = () => { B.setSmart(k ? { on: true, provider: p, key: k } : { on: true, provider: p }); if (p !== 'gemini' && keyOf('gemini')) B.setSmart({ on: true, provider: 'gemini' }); return keyOf(p) === (k || keyOf(p)) && !!keyOf(p); };          // Google stays the first one
    try { if (!B) throw new Error('not here yet'); await awake(B); r = await B.testKey({ provider: p, ...(k ? { key: k } : {}), wait: true, onStep: (x) => { if (show() && x && x.word) speak('test', x.word, x.text && x.text !== x.word ? `${x.text}.` : ''); } }); } catch (e) { r = null; }
    r = r || { ok: false, error: 'I am still waking up. Try again in a moment.' }; const good = r.ok || r.knows, before = keyOf(p); if (good || (k && KEEP.test(r.why || '') && !before)) { try { kept = keep(); } catch (e) { kept = false; } if (!kept) r = { ok: false, lost: true }; }
    busy = false; U.f.readOnly = false; U.paste.disabled = false; U.o.disabled = false; if (kept) U.f.value = ''; if (good && kept) tell({ ok: !!r.ok, provider: p, ms: r.ms }); if (!show()) { U.f.value = ''; return; }
    if (r.ok) { [U.s1, U.s2, U.s3].forEach((li) => { li.dataset.s = 'ok'; }); U.go.classList.remove('on'); speak('good', 'It works. Hello, sir. Ask me anything.', `${nm} answered in ${(Math.max(50, r.ms || 0) / 1000).toFixed(1)} seconds.`); shut = setTimeout(close, 2500); return; }
    const clean = (t) => { let s = String(t || '').slice(0, 300); for (const x of [k, before]) if (x) s = s.split(x).join('the key'); return s.trim().replace(/[.\s]*$/, '.'); }, retry = btn('', 'Try again', again);          // no reason ever carries the key
    if (r.lost) { mark(3); speak('bad', `This ${here()} did not keep the key.`, 'A private window cannot save it. Open Olympus from the Home Screen or a normal window.'); return; }
    if (r.knows) { mark(3); speak('rest', clean(r.line || r.error), `${clean(r.fix || 'It answers again later')} ${side === 'gemini' && !keyOf('groq') ? 'The free key from Groq, below, answers until then.' : 'The key is saved.'}`); return; }
    const line = clean(r.line || r.error || 'The test did not work'), fix = r.why === 'waking' ? 'A new key can need a minute. Wait one, then tap Try again.' : r.fix ? clean(r.fix) : '', L = r.link && /^https:\/\//.test(r.link.href || '') && r.link.href !== U.go.href ? [el('a', '', r.link.label)] : []; L.forEach((a) => { a.href = r.link.href; a.target = '_blank'; a.rel = 'noopener noreferrer'; });
    const soon = KEEP.test(r.why || '') || !r.why, old = k && before && before !== k; mark(soon ? 3 : 1); speak('bad', line, `${fix}${old ? `${fix ? ' ' : ''}I keep your old key until then.` : ''}`, soon ? [...L, retry] : L); if (soon) (L[0] || retry).classList.add('on'); if (!soon) pick();
  }

  const fit = () => { const v = W.visualViewport; if (!box || !box.open || !v) return; box.style.height = `${Math.round(v.height)}px`; box.style.top = `${Math.round(v.offsetTop)}px`; };          // the keyboard takes the lower half: the sheet stands on top of it
  const back = () => { if (!box || !box.open || doc.hidden || busy || shut || U.s2.dataset.s !== 'now') return; U.f.focus(); U.s2.scrollIntoView({ block: 'nearest' }); };          // he comes back from Google's page with the key
  function listen(on) { const f = on ? 'addEventListener' : 'removeEventListener'; doc[f]('visibilitychange', back); W[f]('focus', back); if (W.visualViewport) for (const k of ['resize', 'scroll']) W.visualViewport[f](k, fit); }
  function open({ why = '', text = '', provider = '' } = {}) {
    if (!box) build(); const p = provider || (/\bgroq\b/i.test(text) ? 'groq' : 'gemini'); if (!box.open) { was = doc.activeElement; listen(true); box.showModal(); } if (busy) return true; turn(p, plain(why)); fit(); U.t.focus({ preventScroll: true }); return true;
  }
  function close() {
    clearTimeout(shut); clearTimeout(typed); shut = 0; if (!box || !box.open) return; if (!busy) U.f.value = ''; listen(false); box.close(); box.style.height = box.style.top = ''; if (was && was.isConnected && was !== doc.body && was.focus) was.focus({ preventScroll: true }); was = null;
  }

  /* ---- the key he gave the videos page */
  const has = (B) => { const k = saved().keys; return Object.values(k && typeof k === 'object' ? k : {}).some((x) => typeof x === 'string' && x.trim()) || !!((B.status() || {}).keys || []).some((x) => x && x.hasKey); };
  /** once: 'yes' stays, so a key he removes from JARVIS later does not come back by itself */
  async function borrow() {
    const k = keyIn(get(VIDEOS)), B = brain(); if (!B || get(BORROW) || ownerOf(k) !== 'gemini') return null; await awake(B); if (has(B) || get(BORROW)) return null; B.setSmart({ on: true, provider: 'gemini', key: k }); if (keyOf('gemini') !== k) return null; put(BORROW, 'yes'); tell({ borrowed: true, provider: 'gemini' });
    return { text: 'I use the Google key you gave the videos page. Say "do not use that key" and I stop.', used: true };
  }
  async function drop(text) {
    const t = plain(text); if (!DROPS.test(t)) return null; const yes = get(BORROW) === 'yes', B = brain(); if (!B || (!yes && !/\buse|using|touch|take|videos?/i.test(t))) return null; await awake(B); const own = keyOf('gemini'), vid = keyIn(get(VIDEOS)), mine = own && (own === vid || (yes && !vid)); put(BORROW, 'no');
    const say = (x) => ({ text: x, say: x.replace(/"/g, ''), intent: 'key_borrow', src: 'rules', links: [], private: true }); if (own && !mine) return say('I do not use the key from the videos page. The one I have is the one you gave me here. To remove it, open Settings and tap Remove next to it.'); if (!own) return say('Understood. I leave the key of the videos page alone.');
    B.forgetKey('gemini'); tell({ borrowed: false, provider: 'gemini' }); return say('Done. I no longer use that key, and the videos page still has it. Say "set up smart mode" when you want to give me my own.');
  }
  return { open, close, borrow, drop, wants: (t) => ASKS.test(plain(t)) && (/\bkey\b/i.test(t) || !/\b(?:offline|local|on-?device|built-?in)\b|\b(?:on|in|for|from|off) (?:this|the|my) (?:device|phone|iphone|mac|macbook|computer|laptop|pc|browser)\b/i.test(t)),          // "turn on the brain on this device" is the other one (extra/local.js)
    drops: (t) => DROPS.test(plain(t)), get isOpen() { return !!(box && box.open); } };
}
export default createKeySetup;
