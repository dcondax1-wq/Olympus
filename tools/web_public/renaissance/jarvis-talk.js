/* ONE TAP, THEN HE JUST TALKS (night 2026-12-30): the page side of the live voice (../jarvis/live/talk.js). With his free Google key the microphone button opens the real talk; without one
 * it stays today's voice (jarvis-voice.js) and one quiet button leads to the three steps. Everything here is drawn by this file, more.html only loads it:
 *   the talk     what both say, mute, the camera with a small picture and a red light, hold to talk, end          the card     Yes / No for what waits
 *   the setup    three steps, the honest sentence about Google, a test that really opens a talk, the voices, slower, a loud place
 *   the frame    another page of his opens over this one while the talk goes on (a real page change would end it)
 *   the ramble   what he said for five minutes, sorted (../jarvis/ramble.js), each thing with Keep and Drop
 * window.JLIVE_TALK = { start(), stop(), on, state, see(on), setup() }.   Fires 'jarvis:words' { text, done, who }, 'jarvis:level', 'jarvis:talk', 'jarvis:show' (cancelable). Test: tests/test_live_page.cjs */
import { card as rambleCard, keepIt, keeper, sort } from '../jarvis/ramble.js?v=1';
const D = document, R = D.documentElement, $ = (id) => D.getElementById(id), H = () => window.__jhud || {};
const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const btn = (cls, text, fn) => { const b = el('button', cls, text); b.type = 'button'; if (fn) b.addEventListener('click', fn); return b; };
const tell = (name, detail) => dispatchEvent(new CustomEvent('jarvis:' + name, { detail })), later = () => dispatchEvent(new Event('resize'));
const saved = () => { try { return JSON.parse(localStorage.getItem('jarvis.smart') || '{}') || {}; } catch (e) { return {}; } };
/** the key agent.js keeps, only while he has the smart brain on; it goes to Google's own address and nowhere else */
const key = () => { const s = saved(), k = s.on !== false && s.keys && s.keys.gemini; return typeof k === 'string' ? k.trim() : ''; };
const icon = (d) => `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const I = { mic: icon('<rect x="9" y="3.500" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3"/>'), off: icon('<path d="M9 9V6.500a3 3 0 0 1 6 0V11M15 13.500a3 3 0 0 1-5.500-1.500M5.500 11.500a6.500 6.500 0 0 0 10.500 5M18.500 11.500c0 1-.2 1.900-.6 2.700M12 18v3M4 4l16 16"/>'), cam: icon('<path d="M4 8.500h3l1.600-2.500h6.800L17 8.500h3v10.500H4z"/><circle cx="12" cy="13.300" r="3.200"/>'), end: icon('<path d="M6 6l12 12M18 6L6 18"/>'), set: icon('<path d="M4 8h9M17 8h3M4 16h3M11 16h9"/><circle cx="15" cy="8" r="2"/><circle cx="9" cy="16" r="2"/>') };

D.head.append(el('style', '', `
.jlt{display:grid;gap:12px;padding:0 var(--hs-gut);pointer-events:auto}
html[data-jt="1"] #jsay,html[data-jt="1"] #first,html[data-jt="1"] #jcap,html[data-jt="1"] #pick,html[data-jt="1"] .jlt-in{display:none!important}
.jlt-st{display:flex;align-items:center;gap:9px;margin:0;font:500 17px/1.3 var(--hs-font);color:#D9B3FF}
.jlt-st i{width:9px;height:9px;border-radius:50%;background:var(--hs-acc);flex:none}.jlt[data-s="speaking"] .jlt-st i{background:var(--hs-ink)}.jlt[data-s="opening"] .jlt-st i,.jlt[data-s="thinking"] .jlt-st i{background:none;box-shadow:inset 0 0 0 2px #A95CFF}.jlt[data-m="1"] .jlt-st i{background:#FF5C7A}
.jlt-you{margin:0;font:400 17px/1.4 var(--hs-font);color:#C9BFE3;max-height:2.8em;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;overflow-wrap:anywhere}.jlt-you:empty{display:none}
.jlt-me{margin:0;font:600 26px/1.2 var(--hs-disp);letter-spacing:-.015em;color:#FFF;max-height:4.8em;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;text-wrap:pretty;overflow-wrap:anywhere}.jlt-me:empty{display:none}
.jlt-me[data-cut="1"]{color:#A298BE}html:is([data-jm="answer"],[data-jm="mon"]) .jlt-you{display:none}html:is([data-jm="answer"],[data-jm="mon"]) .jlt-me{font:500 18px/1.35 var(--hs-font);max-height:2.7em;letter-spacing:0}
html:has(.jlt-ram) :is(.jlt-you,.jlt-me){display:none}
.jlt-row{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
[data-hs="jarvis"] .hs .jlt-row button{display:grid;justify-items:center;align-content:center;gap:4px;min-height:64px;padding:8px 2px;border-radius:20px;background:rgba(20,10,40,.86);box-shadow:inset 0 0 0 1px rgba(169,92,255,.26);color:#F1EDFB;font:500 17px/1.1 var(--hs-font);text-align:center;white-space:nowrap}
[data-hs="jarvis"] .hs .jlt-row button[aria-pressed="true"]{background:var(--hs-acc);color:#14041F}[data-hs="jarvis"] .hs .jlt-row button:active{background:rgba(59,20,130,.95)}[data-hs="jarvis"] .hs .jlt-row button[aria-pressed="true"]:active{background:var(--hs-ink)}
[data-hs="jarvis"] .hs .jlt-row button:disabled{opacity:.4}[data-hs="jarvis"] .hs .jlt-hold{min-height:64px;border-radius:32px;background:var(--hs-acc);color:#14041F;font:600 18px/1 var(--hs-font);text-align:center;touch-action:none;user-select:none;-webkit-user-select:none}[data-hs="jarvis"] .hs .jlt-hold[data-on="1"]{background:var(--hs-ink);color:#14041F}
.jlt-ask,.jlt-job{display:grid;gap:10px;padding:16px 18px;border-radius:24px;background:#160C2C;box-shadow:inset 0 0 0 1px rgba(169,92,255,.5)}.jlt-ask p,.jlt-job p{margin:0;font:600 18px/1.35 var(--hs-font);color:#FFF;overflow-wrap:anywhere;max-height:8.2em;overflow:auto}.jlt-job small{font:400 17px/1.35 var(--hs-font);color:#C9BFE3}
.jlt-ram{margin:0 var(--hs-gut)}.jlt-b{display:flex;gap:10px;flex-wrap:wrap}[data-hs="jarvis"] .hs .jlt-b button,.jset .jlt-b button{min-height:48px;min-width:92px;padding:0 20px;border-radius:24px;box-shadow:inset 0 0 0 1px rgba(169,92,255,.4);color:#F1EDFB;font:600 17px/1 var(--hs-font);text-align:center;background:none;border:0;cursor:pointer}[data-hs="jarvis"] .hs .jlt-b .pri,.jset .jlt-b .pri{background:var(--hs-acc);color:#14041F;box-shadow:none}
.jlt-see{position:relative;width:132px;height:99px;border-radius:18px;overflow:hidden;background:#0A0613;box-shadow:0 0 0 1px rgba(169,92,255,.5)}.jlt-see video{width:100%;height:100%;object-fit:cover;display:block}.jlt-seen{display:flex;gap:14px;align-items:center}.jlt-seen p{margin:0;font:400 17px/1.35 var(--hs-font);color:#D9D0EC}
.jlt-see i{position:absolute;top:9px;left:9px;width:12px;height:12px;border-radius:50%;background:#FF3B5C;box-shadow:0 0 0 3px rgba(0,0,0,.55)}[data-hs="jarvis"] .hs .jlt-seen button{min-height:44px;color:#C58BFF;font:600 17px/1 var(--hs-font);padding:0}
[data-hs="jarvis"] .hs .jlt-in{justify-self:start;min-height:44px;padding:0;color:#C58BFF;font:600 17px/1.3 var(--hs-font);pointer-events:auto;margin:0 var(--hs-gut)}
.jset{position:fixed;z-index:60;inset:0;overflow:auto;overscroll-behavior:contain;background:#000;color:#F1EDFB;padding:calc(env(safe-area-inset-top,0px) + 12px) 20px calc(env(safe-area-inset-bottom,0px) + 32px);-webkit-overflow-scrolling:touch}.jset>div{width:min(100%,560px);margin:0 auto;display:grid;gap:18px}
.jset header{display:flex;justify-content:space-between;align-items:center;gap:12px}html[data-hs="jarvis"] .jset h2{margin:0;font:600 26px/1.15 var(--hs-disp);color:#FFF;letter-spacing:-.015em}html[data-hs="jarvis"] .jset h3{margin:10px 0 0;font:600 19px/1.3 var(--hs-font);color:#FFF}.jset p,.jset li{margin:0;font:400 17px/1.45 var(--hs-font);color:#D9D0EC;text-wrap:pretty}.jset ol{margin:0;padding-left:24px;display:grid;gap:12px}.jset a{color:#C58BFF;display:inline-block;padding:10px 0;margin:-10px 0}
.jset .x{display:grid;place-items:center;width:48px;height:48px;margin-right:-12px;background:none;border:0;color:#F1EDFB;cursor:pointer}.jset input[type=password]{width:100%;box-sizing:border-box;height:56px;padding:0 20px;border:0;outline:0;border-radius:28px;background:#0A0613;box-shadow:inset 0 0 0 1px rgba(169,92,255,.4);color:#FFF;font:400 17px/1.3 var(--hs-font)}.jset input[type=password]:focus{box-shadow:inset 0 0 0 2px #A95CFF}
.jset .why{padding:14px 18px;border-radius:20px;background:#14041F;color:#F1EDFB}.jset .msg:empty{display:none}.jset .msg[data-ok="1"]{color:#4ADE80}.jset .msg[data-ok="0"]{color:#FF8DA3}
.jset ul{list-style:none;margin:0;padding:0;display:grid}.jset ul li{display:grid;grid-template-columns:1fr auto;align-items:center;gap:12px;border-top:1px solid rgba(169,92,255,.16)}.jset label{display:grid;grid-template-columns:28px 1fr;gap:0 10px;align-items:center;min-height:64px;padding:6px 0;cursor:pointer;font:600 17px/1.35 var(--hs-font);color:#FFF}.jset label span{display:block;font:400 17px/1.35 var(--hs-font);color:#C9BFE3}.jset input[type=radio],.jset input[type=checkbox]{width:22px;height:22px;margin:0;accent-color:#C58BFF}.jset ul button{min-height:48px;min-width:80px;background:none;border:0;color:#C58BFF;font:600 17px/1 var(--hs-font);cursor:pointer}
.jset :is(button,a,input):focus-visible,.jlt button:focus-visible,.jfr button:focus-visible{outline:2px solid #C58BFF;outline-offset:2px}.jset:focus{outline:none}.jset .x{border-radius:50%}html[data-hs="jarvis"] .jset .x:focus-visible{outline:none;box-shadow:inset 0 0 0 2px #A95CFF}
.jset{background:radial-gradient(120% 46% at 50% 0,rgba(98,36,196,.34),transparent 70%),#000}.jset>div{position:relative}.jset-core{position:relative;height:148px;margin:-34px 0 -6px;pointer-events:none}.jset-core b,.jset-core i{position:absolute;left:50%;top:50%;border-radius:50%;transform:translate(-50%,-50%)}.jset-core b{width:58px;height:58px;background:radial-gradient(circle,#FFF 0 18%,#EBC8FF 34%,#A95CFF 62%,rgba(98,36,196,.2) 100%);box-shadow:0 0 34px 8px rgba(169,92,255,.6),0 0 90px 30px rgba(98,36,196,.45)}
.jset-core i{width:104px;height:104px;box-shadow:inset 0 0 0 1px rgba(197,139,255,.75)}.jset-core i+i{width:176px;height:48px;transform:translate(-50%,-50%) rotate(-14deg);box-shadow:inset 0 0 0 2px rgba(229,208,255,.7),0 0 16px rgba(169,92,255,.5)}
.jset .jset-st{list-style:none;padding:0;gap:0;counter-reset:s}.jset .jset-st li{position:relative;counter-increment:s;padding:7px 0 17px 50px;min-height:32px}.jset .jset-st li::before{content:counter(s);position:absolute;left:0;top:1px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font:700 17px/1 var(--hs-disp);color:#FFF;box-shadow:inset 0 0 0 1.5px #A95CFF,0 0 14px rgba(169,92,255,.4)}.jset .jset-st li:not(:last-child)::after{content:"";position:absolute;left:16.5px;top:39px;bottom:3px;width:1px;background:rgba(169,92,255,.55)}.jset .jset-st li:last-child{padding-bottom:0}.jset .jset-st a{color:#FFF;font-weight:600;text-decoration:underline;text-decoration-color:#A95CFF;text-underline-offset:5px}
.jset input[type=radio],.jset input[type=checkbox]{appearance:none;-webkit-appearance:none;background:none;box-shadow:inset 0 0 0 1.5px rgba(197,139,255,.7);border-radius:50%;cursor:pointer}.jset input[type=radio]:checked{background:radial-gradient(circle,#FFF 0 24%,#A95CFF 30% 44%,transparent 48%);box-shadow:inset 0 0 0 2px #C58BFF,0 0 14px rgba(169,92,255,.6)}.jset label:has(input[type=checkbox]){grid-template-columns:1fr 52px}.jset label input[type=checkbox]{order:2;width:52px;height:30px;border-radius:15px;background:radial-gradient(circle at 15px 50%,#C9BFE3 0 9.5px,transparent 10.5px)}.jset label input[type=checkbox]:checked{background:radial-gradient(circle at 37px 50%,#FFF 0 9.5px,transparent 10.5px),#8A3DF0;box-shadow:0 0 16px rgba(169,92,255,.5)}
html[data-jt="1"] #ask button:not(.rx-send){display:none!important}html[data-jt="1"] #rxHud{visibility:hidden}
.jset header{position:relative;z-index:1}.jset-core+header{align-items:end}.jset-core+header .x{position:absolute;right:0;bottom:calc(100% + 66px)}
@media (max-width:899px){html[data-jcam]:is([data-jm="answer"],[data-jm="mon"],[data-jm="show"]) .jshelf{visibility:hidden}html[data-jcam]:is([data-jm="answer"],[data-jm="mon"],[data-jm="show"]) .jlt-seen>div:last-child{display:none}html[data-jcam]:is([data-jm="answer"],[data-jm="mon"],[data-jm="show"]) .jlt-see{position:fixed;z-index:3;top:calc(var(--head) + 6px);right:14px;width:84px;height:84px;border-radius:20px}html[data-jcam]:is([data-jm="answer"],[data-jm="mon"],[data-jm="show"]) .jlt-seen{display:contents}}
.jfr{position:fixed;z-index:55;inset:0;display:grid;grid-template-rows:auto 1fr;background:#000}.jfr iframe{width:100%;height:100%;border:0;background:#000}.jfr-b{display:flex;align-items:center;gap:6px;padding:calc(env(safe-area-inset-top,0px) + 4px) 8px 4px 16px;background:#000;box-shadow:0 1px 0 rgba(169,92,255,.3)}.jfr-b p{flex:1;min-width:0;margin:0;font:500 17px/1.3 var(--hs-font);color:#D9B3FF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.jfr-b button{min-height:48px;padding:0 12px;background:none;border:0;color:#F1EDFB;font:600 17px/1 var(--hs-font);cursor:pointer}
@media (max-width:899px){html[data-jt="1"] .rx-orbit{opacity:0!important;visibility:hidden}}
@media (max-width:350px){.jlt-me{font-size:22px}[data-hs="jarvis"] .hs .jlt-row button{font-size:17px}.jlt-row{gap:5px}}
`));

/* ------------------------------------------------------------------ the talk on the screen */
const dock = $('dock'), hint = $('vhint'), mic = $('mic'), form = $('ask'), field = $('q');
const box = el('section', 'jlt'); box.hidden = true; box.setAttribute('aria-label', 'Talking with JARVIS');
const st = el('p', 'jlt-st'), dot = el('i'), stT = el('span'); st.setAttribute('role', 'status'); st.append(dot, stT); const you = el('p', 'jlt-you'), me = el('p', 'jlt-me'), youT = el('span'), meT = el('span'); you.append(youT); me.append(meT);
const card = el('div', 'jlt-ask'), job = el('div', 'jlt-job'), see = el('div', 'jlt-seen'), hold = btn('jlt-hold', 'Hold to talk'), row = el('div', 'jlt-row'); card.hidden = job.hidden = see.hidden = hold.hidden = true;
const b4 = (svg, text, label, fn) => { const b = btn('', '', fn), s = el('span', '', text); b.innerHTML = svg; b.append(s); b.setAttribute('aria-label', label); b.word = s; return b; };
const bMute = b4(I.mic, 'Mute', 'Mute your microphone', () => { const T = talk; if (T) T.mute(!T.muted); }), bCam = b4(I.cam, 'Camera', 'Let JARVIS look through the camera', () => { if (talk) talk.camera(); }), bSet = b4(I.set, 'Voice', 'Voice and talk settings', () => setup()), bEnd = b4(I.end, 'End', 'End the talk', () => stop());
row.append(bMute, bCam, bSet, bEnd); box.append(st, you, me, job, card, see, hold, row); hint.before(box);
const lead = btn('jlt-in', 'Have a real talk with JARVIS', () => setup()); hint.before(lead);
const fewer = () => { const f = document.documentElement.dataset.few === '1', u = $('unfold'); lead.className = f && u ? 'rm-chip jlt-in' : 'jlt-in'; lead.textContent = ''; lead.append(f && u ? el('b', '', 'Talk') : 'Have a real talk with JARVIS'); lead.setAttribute('aria-label', 'Have a real talk with JARVIS'); if (f && u) u.after(lead); else hint.before(lead); }; fewer(); addEventListener('jarvis:few', fewer);          // few words (jarvis-few.js): one of the three buttons at rest
const WORD = { opening: 'One moment', listening: 'Listening', hearing: 'I hear you', thinking: 'Thinking', speaking: 'Speaking' };
let talk = null, loading = null, now = 'off', shown = false, frame = null, notesOpen = false, back = 0;

const load = () => (loading = loading || import('../jarvis/live/talk.js?v=5').then((m) => { talk = m.createTalk({ key, on, show, open: openPage, read, pages: () => PAGES, card: (t) => (heap ? heap.hear(t) : '') }); talk.m = m; return talk; }, () => { loading = null; return null; }));
const PAGES = [['Trading', 'trading.html', 'summit nq'], ['Planner', 'planner.html', 'week calendar tasks'], ['Accounts', 'accounts.html', 'evals mffu balance'], ['Money', 'money.html', 'bills'], ['Home', 'index.html', 'start']].map(([name, h, also]) => ({ name, also, href: new URL(h, location.href).href }));
function paint() {
  const live = now !== 'off'; if (live !== shown) { shown = live; box.hidden = !live; if (live) R.dataset.jt = '1'; else delete R.dataset.jt; mic.setAttribute('aria-pressed', live ? 'true' : 'false'); mic.setAttribute('aria-label', live ? 'End the talk' : 'Talk to JARVIS'); if (H()) H().talk = live; tell('talk', { on: live, live }); if (live) { youT.textContent = meT.textContent = ''; R.dataset.jt = '1'; } else { shutFrame(); } }
  lead.hidden = live || !!key(); const m = !!(talk && talk.muted); box.dataset.s = now; box.dataset.m = m && !(talk && talk.prefs().hold) ? '1' : '0'; stT.textContent = m && now !== 'speaking' && !(now === 'thinking' && talk.prefs().hold) ? (talk.prefs().hold ? 'Hold the button and talk' : 'Muted. Nothing goes out') : WORD[now] || '';
  const h = live && talk && talk.prefs().hold, mm = m && !h; bMute.innerHTML = mm ? I.off : I.mic; bMute.word.textContent = mm ? 'Unmute' : 'Mute'; bMute.append(bMute.word); bMute.setAttribute('aria-pressed', mm ? 'true' : 'false'); hold.hidden = !h; bMute.disabled = !!h; if (frame) frame.said.textContent = stT.textContent; later();
}
const face = (s) => { const h = H(); if (h.setState) h.setState(s === 'speaking' ? 'speaking' : s === 'thinking' || s === 'opening' ? 'thinking' : s === 'off' ? 'idle' : 'listening'); };
const say = (t) => { hint.textContent = t || ''; hint.hidden = !t; later(); };
let answered = false;
function on(type, d) {
  if (type === 'state') { now = d.state; face(now); paint(); }
  else if (type === 'words') { const t = String(d.text || ''); if (d.who === 'you') { youT.textContent = t; if (!d.done && answered) { meT.textContent = ''; answered = false; } } else { answered = !!d.done; meT.textContent = t; me.dataset.cut = d.cut ? '1' : '0'; if (frame) frame.said.textContent = t; } tell('words', { text: t, done: !!d.done, who: d.who }); if (d.done || t.length % 7 === 0) later(); }
  else if (type === 'level') tell('level', d);
  else if (type === 'mute') paint();
  else if (type === 'card') ask(d);
  else if (type === 'camera') eyes(d);
  else if (type === 'job') { job.hidden = !d || d.mode === 'talk'; if (!job.hidden && $('ansX') && $('ans').dataset.empty === '0') { $('ansX').click(); face(now); } if (!job.hidden) { const b = el('div', 'jlt-b'); b.append(btn('', d.mode === 'practice' ? 'End the call' : 'Stop translating', () => talk.finish())); job.replaceChildren(el('p', '', d.title), el('small', '', d.sub), b); } bCam.disabled = !job.hidden; later(); }
  else if (type === 'notes') notes(d);
  else if (type === 'ramble') ramble(d);
  else if (type === 'score') score(d);
  else if (type === 'reading') { stT.textContent = d.on ? 'Reading on this phone only' : WORD[now] || ''; }
  else if (type === 'line') { if (d.why === 'line' || d.why === 'voice') say(d.text); else meT.textContent = d.text; }
  else if (type === 'back') say('');
  else if (type === 'bad') { say(d.text); if (d.resume) addEventListener('pointerdown', () => { talk.resume(); say(''); }, { once: true }); }
  else if (type === 'turn') { if (window.JTALKS) window.JTALKS.add({ q: d.q, a: d.a, from: 'Our talk' }); }
  else if (type === 'end') { now = 'off'; card.hidden = job.hidden = see.hidden = true; R.removeAttribute('data-jcam'); bCam.disabled = false; face('off'); paint(); over(d); }
}
/** why it ended, in one line, and the way on */
function over(d) {
  if (/^(stop|bye|left|stopped)$/.test(d.why)) { say(''); return; } if (d.why === 'away') { say('I hung up while you were away. Tap the microphone and we go on.'); return; }
  say(d.text); if (/^(key|no_key|leaked|scope)$/.test(d.why)) setup(d.text); else if (/^(quota|model|field|place|sound|down|project)$/.test(d.why)) back = Date.now() + (d.why === 'quota' ? 90e3 : 6e5);          // for a while the button is today's voice again, so he is never left without one
}
/** an open answer goes when something needs him now: half an answer above a question helps nobody */
const putAway = () => { if ($('ansX') && $('ans').dataset.empty === '0' && R.dataset.jm === 'answer') { $('ansX').click(); face(now); } };
function ask(c) {
  card.hidden = !c; card.textContent = ''; if (c) { putAway(); const b = el('div', 'jlt-b'), y = btn('pri', 'Yes', () => talk.yes()); b.append(y, btn('', 'No', () => talk.no())); card.append(el('p', '', c.text), b); if (frame) shutFrame(); } later();
}
function eyes(d) {
  if (d.on && see.hidden) putAway(); see.hidden = !d.on; R.toggleAttribute('data-jcam', !!d.on); bCam.setAttribute('aria-pressed', d.on ? 'true' : 'false'); bCam.word.textContent = d.on ? 'Cam off' : 'Camera'; bCam.setAttribute('aria-label', d.on ? 'Turn the camera off' : 'Let JARVIS look through the camera'); if (!d.on) { see.textContent = ''; later(); return; }
  if (!see.firstChild) { const v = el('div', 'jlt-see'), t = el('div'), p = el('p'); v.append(talk.video, el('i')); t.append(p, btn('', 'Turn it around', () => talk.turnCamera())); see.append(v, t); see.p = p; } see.p.textContent = d.paper ? 'That looks like a paper, so I am not sending it. Ask me to read it.' : d.watching ? 'JARVIS sees one picture a second.' : 'One picture.'; later();
}
/* an answer on the screen: the same card and the same picture as a typed question */
function show(r, q) {
  if (window.JPICTURE) { try { window.JPICTURE.choose(r, q); } catch (x) { /* its own picture stands */ } } const kept = !!r.private || !!r.mine, v = r.visual; if (frame) shutFrame(); const e = new CustomEvent('jarvis:show', { cancelable: true, detail: { kind: v ? v.kind : 'text', title: r.title || (v && v.title) || q, data: v ? v.data : r.text, unit: (v && v.unit) || '', source: (v && v.source) || '', visual: v || null, text: r.text, from: r.from || '', private: !!r.private, live: true } }); if (!(r.private && v) && !dispatchEvent(e)) return;          // private: the words must stand on the screen too, he is not told them aloud
  const P = window.JPAGE; if (!P) return; P.card(r.title || q, r.text, r.from || '', r.links || [], kept || true); if (window.JHOME && window.JHOME.front) { try { window.JHOME.front({ ...r, pending: false }, q); } catch (x) { /* the words stand */ } } if (now !== 'off') face(now); if (r.private) reader(); later();
}
function reader() { const T = $('acts') || D.querySelector('.jacts'); if (!T || now === 'off') return; T.textContent = ''; T.append(btn('', 'Read it to me, on this phone', () => talk.read())); T.hidden = false; }
/** the phone's own voice (jarvis/say.js) for what Google must not hear */
const read = (t) => import('../jarvis/say.js').then((V) => { V.unlock(); return V.say(t, { force: true }).done; });
function notes(d) {
  job.hidden = false; const b = el('div', 'jlt-b'), text = d.lines.join('\n'); if (d.on) { b.append(btn('pri', 'Finished', () => talk.finish())); job.replaceChildren(el('p', '', d.lines.slice(-3).join(' ') || 'Talk. I write along and stay silent.'), el('small', '', `${d.lines.length} ${d.lines.length === 1 ? 'line' : 'lines'}. Say "that's all" when you are done. Google turns your words into text.`), b); }
  else if (!text) { job.hidden = true; store.clear(); } else { job.replaceChildren(el('p', '', 'Sorting what you said.')); }
  if (now !== 'off') row.hidden = false; later();
}
/* what he said, sorted: one note, the tasks, the message drafts, each with Keep and Drop. It stays when the talk ends, and after a closed app until he is done with it */
let heap = null; const store = keeper();
function ramble(r) {
  job.hidden = true; if (heap) heap.el.remove(); putAway(); const h = heap = rambleCard(r, { save: (k, t) => keepIt(k, t), done: () => store.clear(), resize: later, close() { store.clear(); if (heap === h) heap = null; paint(); } }); h.el.classList.add('jlt-ram'); hint.before(h.el); if (frame) shutFrame(); later(); return h;
}
function score(s) { const L = (s.parts || []).filter((p) => p.got != null).map((p) => `${p.name}: ${p.got} of ${p.max}. ${p.note}`), fix = s.fix ? `Fix this first: ${s.fix.note || s.fix.better || s.fix.name || s.fix}` : ''; show({ text: [`${s.total} of 100. ${s.word || ''}`, fix, ...L].filter(Boolean).join('\n'), title: `Your call with ${s.name}`, from: 'Counted on this phone from what you said', private: true, links: [] }, 'Practice call'); }

/* ------------------------------------------------------------------ another page while we talk */
function openPage(href, label) {
  let u; try { u = new URL(href, location.href); } catch (e) { return false; } if (u.origin !== location.origin) return false; if (isMe(u.pathname)) { shutFrame(); return true; } if (now === 'off') { location.href = u.href; return true; }
  shutFrame(); const f = el('div', 'jfr'), bar = el('div', 'jfr-b'), p = el('p', '', stT.textContent), x = el('iframe'); x.title = String(label || 'Page').replace(/^open /i, ''); x.src = u.href; x.addEventListener('load', () => { try { if (isMe(x.contentWindow.location.pathname)) shutFrame(); } catch (e) { shutFrame(); } }); bar.append(p, btn('', 'Back', () => shutFrame()), btn('', 'End', () => stop())); f.append(bar, x); D.body.append(f); frame = { f, said: p }; return true;
}
const isMe = (p) => /\/renaissance\/more\.html$|\/jarvis\/(index\.html)?$/.test(p); function shutFrame() { if (frame) { frame.f.remove(); frame = null; } }

/* ------------------------------------------------------------------ the first time, and later: how he sounds */
let sheet = null;
function setup(why) {
  if (sheet) sheet.remove(); const has = !!key(), S = sheet = el('div', 'jset'), W = el('div'), top = el('header'), x = btn('x', '', close), was = D.activeElement; S.setAttribute('role', 'dialog'); S.setAttribute('aria-modal', 'true'); S.tabIndex = -1; S.setAttribute('aria-label', 'Talking with JARVIS'); x.innerHTML = I.end; x.setAttribute('aria-label', 'Close'); top.append(el('h2', '', has ? 'How we talk' : 'A real talk with JARVIS'), x); W.append(top); S.append(W);
  function close() { S.remove(); if (sheet === S) sheet = null; if (was && was.focus) was.focus({ preventScroll: true }); paint(); } S.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); if (e.key === 'Tab') { const F = [...S.querySelectorAll('button,a,input')].filter((n) => !n.disabled && n.offsetParent), a = F[0], z = F[F.length - 1]; if (e.shiftKey && D.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && D.activeElement === z) { e.preventDefault(); a.focus(); } } });
  const msg = el('p', 'msg', why && typeof why === 'string' ? why : ''); msg.setAttribute('role', 'status'); if (msg.textContent) msg.dataset.ok = '0'; const tellIt = (t, ok) => { msg.textContent = t; if (ok == null) delete msg.dataset.ok; else msg.dataset.ok = ok ? '1' : '0'; };
  const steps = el('div'); steps.style.cssText = 'display:grid;gap:18px'; if (!has) { const core = el('div', 'jset-core'); core.setAttribute('aria-hidden', 'true'); core.append(el('i'), el('i'), el('b')); W.prepend(core); steps.append(el('p', 'jset-in', 'One tap, then you just talk. He answers at once, you can cut him off, and he can look through the camera. It needs a free key from Google.')); }
  const ol = el('ol'), l1 = el('li'), a = el('a', '', 'aistudio.google.com/apikey'); a.href = 'https://aistudio.google.com/apikey'; a.target = '_blank'; a.rel = 'noopener noreferrer'; l1.append('Open ', a, ' and sign in with Google. No card needed.'); ol.className = 'jset-st'; ol.append(l1, el('li', '', 'Tap "Create API key", then copy it.'), el('li', '', 'Come back, paste it here and tap Test.'));
  const inp = el('input'); inp.type = 'password'; inp.autocomplete = 'off'; inp.placeholder = has ? 'A new key, if you need one' : 'Paste the key'; inp.setAttribute('aria-label', 'Google key'); inp.spellcheck = false; const bT = btn('pri', 'Test', () => go(false)), bS = btn('', 'Save', () => go(true)), b = el('div', 'jlt-b'); b.append(bT, bS);
  /** whatever the phone pasted (a line break, a space in the middle, "API key: ..."): only the key */
  const clean = () => { const v = inp.value.replace(/[\s\u200b-\u200d\ufeff"'\u2018-\u201d]+/g, ''), m = /(?:AIza[\w-]{30,}|AQ\.[\w.-]{20,})/.exec(v); return (m ? m[0] : v) || key(); };
  async function go(keep) {
    const k = clean(); if (!k) { tellIt('Paste the key first.', false); inp.focus(); return; } bT.disabled = bS.disabled = true; tellIt('Opening a talk with Google to see whether the key works.'); const T = await load(); let r = T ? await T.probe(k) : { ok: false, text: 'The talk did not load. Check the signal and try again.' };
    for (let i = 0; i < 4 && r.why === 'fresh' && sheet === S; i++) { tellIt('Google is still waking up your new key. That can take a minute; I keep trying by myself.'); await new Promise((ok) => setTimeout(ok, window.__jfast || 15000)); r = await T.probe(k); } bT.disabled = bS.disabled = false; if (!r.ok) { tellIt(r.text, false); return; }
    if (!keep) { tellIt(`It works. Google answered in ${(r.ms / 1000).toFixed(1)} seconds.`, true); return; } if (inp.value.trim()) { const J = window.JARVIS_SMART; if (!J) { tellIt('JARVIS is still loading. Try again in a moment.', false); return; } J.setSmart({ key: k, provider: 'gemini', on: true }); } if (!key()) { tellIt('This phone did not keep the key. A private window cannot save it.', false); return; } inp.value = ''; back = 0; close(); say('Saved on this phone. Tap the microphone and talk.');
  }
  const priv = el('p', 'why', 'On the free key Google may read and use what you say and show in a talk. Your notes, mail, bills, tasks and calendar are never sent: JARVIS puts those on the screen instead.');
  if (!has) { steps.append(ol, inp, b, msg, priv); W.append(steps); } else W.append(msg);
  const more = el('div'); more.style.cssText = 'display:grid;gap:14px'; W.append(more); if (has) load().then((T) => {
    if (!T) return; const p = T.prefs(), ul = el('ul'); more.append(el('h3', '', 'His voice'), ul); Object.entries(T.m.VOICES).forEach(([id, words]) => { const li = el('li'), L = el('label'), r = el('input'), t = el('div', '', id), h = btn('', 'Hear it', async () => { h.disabled = true; h.textContent = 'Wait'; const z = await T.taste(id).catch(() => null); h.disabled = false; h.textContent = 'Hear it'; if (z && z.ok === false) tellIt(z.text, false); }); r.type = 'radio'; r.name = 'jvoice'; r.checked = p.voice === id; r.addEventListener('change', () => { T.prefs({ voice: id }); tellIt(T.on ? 'You hear it from the next talk on.' : `${id} it is.`, true); }); h.setAttribute('aria-label', `Hear ${id}`); t.append(el('span', '', words)); L.append(r, t); li.append(L, h); ul.append(li); });
    const sw = (text, sub, val, fn) => { const L = el('label'), c = el('input'), t = el('div', '', text); c.type = 'checkbox'; c.checked = val; c.addEventListener('change', () => { fn(c.checked); paint(); }); t.append(el('span', '', sub)); L.append(c, t); more.append(L); }; more.append(el('h3', '', 'How we talk')); sw('Hold to talk', 'For a loud place. He hears you only while you hold the button.', p.hold, (v) => T.prefs({ hold: v })); sw('Speak slower', 'You can also just tell him: slower, faster, louder, quieter.', p.speed < 0, (v) => T.prefs({ speed: v ? -1 : 0 }));
    more.append(el('h3', '', 'Try saying')); const tr = el('ul'); ['How close is ATLAS to payout?', 'What am I looking at?', 'Let me ramble for five minutes.', 'Whisper.', 'Translate between Spanish and English.', "Let's practice a sales call."].forEach((t) => { const li = el('li'), q = el('p', '', t); q.style.padding = '12px 0'; li.append(q); tr.append(li); }); more.append(tr, priv, el('h3', '', 'The key'), inp, b);
    bS.textContent = 'Save the key'; more.append(el('p', '', 'On an iPhone the talk stops when you lock the phone or close the app. Come back, tap the microphone, and he knows where you were.'));
  }); D.body.append(S); S.focus({ preventScroll: true });
}
{ const x = store.last(); if (x) { const b = btn('jlt-in', 'What you said last time is still here', () => { b.remove(); ramble(sort(x.lines)); }); hint.before(b); addEventListener('jarvis:talk', () => b.remove(), { once: true }); } }          // the phone was locked or the app closed in the middle of it
const rows = $('setBox') && $('setBox').querySelector('.brow'); if (rows) { const b = btn('bpill', 'Talking with JARVIS: voice and key', () => setup()); b.dataset.s = 'basic'; rows.append(b); }

/* ------------------------------------------------------------------ the one button */
const mine = () => now !== 'off' || (!!key() && Date.now() > back);
async function start() {
  if (now !== 'off') return { ok: true }; const V = window.JVOICE, P = window.JPAGE; try { if (V) { if (V.hearing) V.deaf(); V.hush(); } if (P && P.unhand) P.unhand(); if (window.JHOME) window.JHOME.stop(); } catch (e) { /* nothing was talking */ } say(''); if (talk) return talk.start(); now = 'opening'; face(now); paint(); const T = await load(); if (!T) { now = 'off'; face('off'); paint(); say('The talk did not load. Check the signal and tap again.'); return { ok: false }; } return T.start();
}
function stop() { if (talk && talk.on) talk.stop(); }
const onMic = (e) => e.target && e.target.closest && e.target.closest('#mic');
addEventListener('pointerdown', (e) => { if (onMic(e) && mine()) { e.stopImmediatePropagation(); load(); } }, true);          // before jarvis-voice.js and jarvis-ask.js: only one of us has the microphone
addEventListener('click', (e) => { if (!onMic(e) || !mine()) return; e.preventDefault(); e.stopImmediatePropagation(); if (now !== 'off') stop(); else start(); }, true);
addEventListener('keydown', (e) => { if (now === 'off' || sheet) return; if (e.code === 'Escape') { if (frame) shutFrame(); else if (now === 'speaking') talk.cut(); else stop(); e.stopImmediatePropagation(); } else if (e.code === 'Space' && !/^(INPUT|TEXTAREA|BUTTON|A)$/.test((D.activeElement || {}).tagName || '')) { e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) { if (talk.prefs().hold) press(true); else talk.mute(!talk.muted); } } }, true);
addEventListener('keyup', (e) => { if (now !== 'off' && e.code === 'Space' && talk && talk.holding) { e.stopImmediatePropagation(); press(false); } }, true);
const press = (v) => { hold.dataset.on = v ? '1' : '0'; hold.textContent = v ? 'I hear you. Let go to send' : 'Hold to talk'; talk.press(v); };
hold.addEventListener('pointerdown', (e) => { e.preventDefault(); try { hold.setPointerCapture(e.pointerId); } catch (x) { /* its own way */ } press(true); }); ['pointerup', 'pointercancel', 'lostpointercapture'].forEach((n) => hold.addEventListener(n, () => { if (talk && talk.holding) press(false); })); hold.addEventListener('contextmenu', (e) => e.preventDefault());
/* typed while we talk: it goes into the talk, unless it is private or an order; those get the page's own answer */
addEventListener('submit', (e) => { if (e.target !== form || now === 'off' || !talk) return; const t = field.value.trim(); if (!t || (window.JASK && window.JASK.pics && window.JASK.pics.length) || !talk.mayType(t)) return; e.preventDefault(); e.stopImmediatePropagation(); field.value = ''; youT.textContent = t; talk.type(t); }, true);
addEventListener('storage', (e) => { if (e.key === 'jarvis.smart') paint(); }); addEventListener('jarvis:smart', () => paint()); paint(); if (key()) (window.requestIdleCallback || setTimeout)(load, { timeout: 4000 });
window.JLIVE_TALK = { start, stop, setup, get on() { return now !== 'off'; }, get state() { return now; }, see(v) { return talk && now !== 'off' && !!v !== talk.camera_on ? talk.camera() : Promise.resolve({ ok: false }); } };
