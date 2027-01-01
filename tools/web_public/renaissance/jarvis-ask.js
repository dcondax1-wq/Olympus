/* THE JARVIS PAGE'S HANDS (owner 2026-12-25 "build the Jarvis to its full potential"): what an answer can carry besides words, and what a question can
 * carry besides text. more.html's own script asks and shows the words; this file draws the rest, so a new look can restyle it without touching the brain:
 *   photos      the camera button: up to 3 pictures, made small on the phone (../jarvis/eyes.js), shown before they are asked about
 *   thinking    each step in plain words ("Checked your dashboards"), the words as they arrive, a Stop button
 *   the answer  a picture from his own files (../jarvis/visuals.js), Yes / No for a change, Copy, open in Messages / Mail, a calendar file, next questions
 *   the open line  "Keep talking" while he listens: talk back and forth without a tap (../jarvis/voice-mode.js createConversation), until "that's all" or End
 *   reminders   the ones whose time came, when the page opens and every 30 seconds
 *   keys        every AI key he saved, what each is for, when a resting one is back; the Planner switch ('jarvis.plan2ai', off by default)
 * window.JASK = { begin(q) -> options for J.ask, words(d), reply(r, q), clear(), keys() }. Text goes in with textContent only. Nothing is sent from here.
 * Test: tests/test_jarvis_page.cjs */
const D = document, $ = (id) => D.getElementById(id), KEEP = 3;
const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const btn = (cls, text, fn) => { const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', fn); return b; };
const box = $('ans'), form = $('ask'), words = $('ansa');
const page = () => window.JPAGE, J = () => window.JARVIS_SMART || null;
const status = () => { try { return J() ? J().status() : null; } catch (_) { return null; } };

/* ------------------------------------------------------------------ the pieces */
const cam = btn('mic cam', '', pick); cam.setAttribute('aria-label', 'Show JARVIS a photo'); cam.id = 'cam';
cam.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.500h3l1.600-2.500h6.800L17 8.500h3v10.500H4z"/><circle cx="12" cy="13.300" r="3.200"/></svg>';
form.insertBefore(cam, $('mic'));
const tray = el('div', 'jtray'); tray.hidden = true; form.before(tray);
const step = el('p', 'jstep'); step.hidden = true; step.setAttribute('role', 'status'); words.before(step);
const pic = el('canvas', 'jpic'); pic.hidden = true; words.after(pic);
const told = el('span', 'sr'); pic.after(told);
const acts = el('div', 'bbtns jacts'); acts.hidden = true; told.after(acts);
const how = el('details', 'jhow'); how.hidden = true; box.append(how);      // a worked-out answer keeps its steps, folded
const more = el('div', 'jnext'); more.hidden = true; box.append(more);
const bell = el('div', 'jbell'); bell.hidden = true; bell.setAttribute('role', 'status'); $('dock').prepend(bell);

/* ------------------------------------------------------------------ photos */
let pics = [], eyesP = null, vis = null, visP = null, last = null;
const eyes = () => { if (!eyesP) eyesP = import('../jarvis/eyes.js').catch(() => { eyesP = null; return null; }); return eyesP; };
let E = null; const warm = () => eyes().then((m) => { E = m; }); addEventListener('jarvis:smart', warm, { once: true }); cam.addEventListener('pointerdown', warm, { passive: true });
function say(t) { const h = $('vhint'); h.textContent = t || ''; h.hidden = !t; }
async function pick() {                                             // inside the tap: an iPhone opens its photo sheet only then
  if (!E) { say('One moment, the camera part is loading. Tap it again.'); await warm(); return; }
  take(await E.pickImage({ from: 'any', max: KEEP }));
}
async function take(files) {
  if (!files || !files.length || !E) return; say('Making it small on your phone…');
  const r = await E.prepareAll(files); pics = pics.concat(r.pics).slice(-KEEP); say(r.errors.join(' ')); drawTray(); $('q').focus();
}
function drawTray() {
  tray.textContent = ''; tray.hidden = !pics.length;
  pics.forEach((p, i) => { const f = el('div', 'jthumb'), im = el('img'); im.alt = `Photo ${i + 1}`; im.src = `data:${p.mime};base64,${p.jpeg}`; const x = btn('', '×', () => { pics.splice(i, 1); drawTray(); }); x.setAttribute('aria-label', `Remove photo ${i + 1}`); f.append(im, x); tray.append(f); });
  $('q').placeholder = pics.length ? 'What should I look for?' : 'Ask anything';
}
D.addEventListener('paste', (e) => { if (!E) { warm(); return; } const f = E.pasted(e, KEEP); if (f.length) { e.preventDefault(); take(f); } });

/* ------------------------------------------------------------------ while he thinks */
function begin() {
  last = null; pic.hidden = true; more.hidden = true; how.hidden = true; step.hidden = true; acts.textContent = told.textContent = ''; acts.dataset.yn = '0'; const images = pics.map((p) => ({ mime: p.mime, data: p.jpeg })); pics = []; drawTray();
  acts.append(btn('jstop', 'Stop', () => { if (J()) J().stop(); })); acts.hidden = true;
  const env = { copy: (t) => navigator.clipboard.writeText(t).then(() => true), share: (t) => (navigator.share ? navigator.share({ text: t }).then(() => true) : false) };
  return images.length ? { images, env } : { env };
}
const thinking = () => box.dataset.busy === '1';
addEventListener('jarvis:step', (e) => { if (!thinking() || !e.detail || !e.detail.text) return; step.textContent = String(e.detail.text).slice(0, 90); step.hidden = false; acts.hidden = false; });

/* ------------------------------------------------------------------ what came back */
const looks = () => { if (!visP) visP = import('../jarvis/visuals.js').then((m) => { vis = m; return m; }).catch(() => { visP = null; return null; }); return visP; };
/* the room draws the numbers on the monitor in front (jarvis-home.js front); without 3D the same picture stands under the words */
let onWall = false;
function paint() { if (!last || !last.visual || !vis) return; if (onWall) { pic.hidden = true; told.textContent = vis.describe(last.visual); return; } told.textContent = ''; pic.hidden = false; const w = Math.min(460, box.clientWidth || 360); if (!vis.draw(pic, last.visual, { theme: 'dark', width: w })) pic.hidden = true; }
let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(paint, 150); });
const flash = (b, t) => { const was = b.textContent; b.textContent = t; setTimeout(() => { b.textContent = was; }, 1600); };
/** a link out of an answer: his own pages, and the kinds a phone opens without running anything */
const goes = (h) => { try { const u = new URL(String(h), location.href); return u.origin === location.origin && /^https?:$/.test(u.protocol) || /^(?:https|mailto|sms|tel|maps|shortcuts|obsidian|facetime|facetime-audio|discord|webcal):$/.test(u.protocol) ? u.href : ''; } catch (e) { return ''; } };
function reply(r0, q) {
  const r = r0 || {}; last = r; told.textContent = ''; onWall = !!(window.JHOME && window.JHOME.front && window.JHOME.front(r, q)); step.hidden = true; acts.textContent = ''; more.textContent = '';
  const again = (t) => page().show(t, null, false);
  if (r.pending) acts.append(btn('pri', String(r.pending.label || 'Yes').slice(0, 28), () => again('yes')), btn('jno', 'No', () => again('no')));
  if (r.openRequest && goes(r.openRequest.href)) { const a = el('a', 'jgo', `Open ${String(r.openRequest.label || 'it').replace(/^open /i, '')}`); a.href = goes(r.openRequest.href); acts.append(a); }
  (r.apps || []).filter((x) => x && goes(x.href)).forEach((x, i) => { const a = el('a', i ? 'jgo' : 'jgo keep', x.label || 'Open'); a.href = goes(x.href); acts.append(a); });
  if (r.copy) { const b = btn('', 'Copy', () => navigator.clipboard.writeText(r.copy).then(() => flash(b, 'Copied'), () => flash(b, 'Hold the text to copy'))); acts.append(b); }
  if (r.file && r.file.text) acts.append(btn('', 'Add to my calendar', () => { const f = new File([r.file.text], r.file.name || 'reminder.ics', { type: r.file.mime || 'text/calendar' }), u = URL.createObjectURL(f), a = el('a'); a.href = u; a.download = f.name; D.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 9000); }));
  if (r.intent === 'no_answer' && !(status() || {}).ready) acts.append(btn('', 'Turn on the smart brain', () => { const b = $('bpill'); if ($('bcard').hidden) b.click(); $('setBox').open = true; $('bcard').scrollIntoView({ block: 'start' }); $('bkey').focus({ preventScroll: true }); }));
  if (r.visual && !r.pending) acts.append(btn('jbig', 'See it big', () => { const v = r.visual; import('../jarvis/viz/stage.js?v=2').then((m) => m.show(v, { text: vis ? vis.describe(v) : '' })).catch(() => { /* the small picture stays */ }); }));     /* the same numbers as a hologram he can turn */
  if (r.offer0 && r.offer0.yes && !r.pending && window.JABOUT) {      /* once: may the AI read what he likes and is after (jarvis/mem/about.js); names, money and health never go */
    const p = el('p', 'joffer', 'May my AI use what you like and want? Names, money and health stay here.'), seen = () => { try { window.JABOUT.asked(); } catch (e) { /* asked again another day */ } };
    p.style.cssText = 'flex:1 0 100%;margin:6px 0 2px;font-size:14px;line-height:1.35;opacity:.86'; acts.append(p, btn('', 'Yes, use it', () => { seen(); again(r.offer0.yes); }), btn('jno', 'No', () => { seen(); again(r.offer0.no); }));
  }
  acts.dataset.yn = r.pending && acts.children.length === 2 ? '1' : '0'; acts.hidden = !acts.children.length;
  (r.follow || []).slice(0, 3).forEach((t) => more.append(btn('', t, () => again(t)))); more.hidden = !more.children.length || !!r.pending;
  const sts = Array.isArray(r.steps) ? r.steps.filter(Boolean).slice(0, 12) : []; how.textContent = ''; how.open = false; how.hidden = sts.length < 3 || !!r.pending;
  if (!how.hidden) { const ol = el('ol'); sts.forEach((t) => ol.append(el('li', '', String(t)))); how.append(el('summary', '', `How I worked it out, ${sts.length} steps`), ol); }
  if (r.private && !/phone/i.test($('ansFrom').textContent)) { const f = $('ansFrom'); f.textContent = [f.textContent, 'Stayed on this phone'].filter(Boolean).join(' · '); f.hidden = false; }
  if (window.JRICH) window.JRICH.dress(r);      // its sources, which brain, the picture that came along
  pic.hidden = true; if (r.visual) looks().then(() => { if (last === r) paint(); });
}
function clear() { last = null; told.textContent = ''; step.hidden = pic.hidden = acts.hidden = more.hidden = how.hidden = true; acts.textContent = more.textContent = ''; }

/* ------------------------------------------------------------------ reminders whose time came */
function due() {
  const A = J() && J().act; if (!A || typeof A.due !== 'function' || D.hidden) return; let l = []; try { l = A.due(); } catch (_) { l = []; } if (!l.length) return;
  l.slice(0, 4).forEach((x) => { const row = el('p'), t = new Date(x.at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }); row.append(el('b', '', x.text), el('span', '', x.late ? `was due ${t}` : t)); bell.append(row); });
  if (!bell.querySelector('button')) bell.prepend(btn('', 'Done', () => { bell.textContent = ''; bell.hidden = true; const H = window.__jhud; if (H && H.state === 'alert') H.setState('idle'); })); bell.hidden = false; const H = window.__jhud; if (H && H.state === 'idle') H.setState('alert');
}
addEventListener('jarvis:smart', () => setTimeout(due, 900)); D.addEventListener('visibilitychange', () => { if (!D.hidden) setTimeout(due, 400); }); setInterval(due, 30000);

/* ------------------------------------------------------------------ the open line: one tap, then just talk. Loaded with the first tap on the mic, so its own tap can start it at once (an iPhone rule) */
let VM = null, VE = null, talk = null, lineP = null;
const row = el('div', 'jline2'), keep = btn('rm-chip', 'Keep talking, no taps', open); row.hidden = true; row.append(keep); $('vhint').before(row);
const live = () => !!talk && talk.active();
const warmLine = () => { if (!lineP) lineP = Promise.all([import('../jarvis/voice-mode.js'), import('../jarvis/voice-engines.js')]).then(([a, b]) => { VM = a; VE = b; lineRow(); }).catch(() => { lineP = null; }); };
$('mic').addEventListener('pointerdown', warmLine, { passive: true });
function lineRow() { const on = live(); keep.textContent = on ? 'End the talk' : 'Keep talking, no taps'; const h = !(on || (VM && $('mic').getAttribute('aria-pressed') === 'true')); if (row.hidden !== h) { row.hidden = h; dispatchEvent(new Event('resize')); } }
new MutationObserver(lineRow).observe($('mic'), { attributes: true, attributeFilter: ['aria-pressed'] });
const keyOf = () => { try { const v = JSON.parse(localStorage.getItem('jarvis.smart') || '{}'); return v && v.on && v.keys ? { groq: v.keys.groq, gemini: v.keys.gemini } : {}; } catch (_) { return {}; } };
function open() {
  if (live()) { talk.end(); return; } if (!VM || !page()) return;
  page().unhand(); if (window.JHOME) window.JHOME.stop();
  if (!talk) {
    talk = VM.createConversation({ talker: VE.createTalker(), pickDevice: VE.pickDevice, hearing: VE.createHearing({ keys: keyOf }), wavOf: VE.wavOf, createLevels: VE.createLevels, createMic: VE.createMic,
      answer: (t) => page().turn(t).then((r) => ({ text: r && r.quiet ? '' : (r && (r.say || r.text)) || '', private: !!(r && r.private), end: !!(r && (r.quiet || r.control === 'stop')) })) }); }
  talk.tap();
}
$('mic').addEventListener('click', (e) => { if (!live()) return; e.stopImmediatePropagation(); talk.tap(); }, true);
const PH = { starting: 'listening', listening: 'listening', hearing: 'listening', thinking: 'thinking', speaking: 'speaking' };
addEventListener('jarvis:talk', (e) => {
  const d = e.detail || {}, H = window.__jhud; if (!H) return; H.talk = d.phase !== 'off'; const s = PH[d.phase] || 'idle'; if (H.state !== s) H.setState(s);
  if (d.phase === 'hearing') { if (d.you && window.JVOICE) window.JVOICE.words(d.sure || '', d.you.slice((d.sure || '').length).trim()); else H.heard(d.you || 'I hear you.'); } $('mic').setAttribute('aria-pressed', PH[d.phase] ? 'true' : 'false'); $('mic').setAttribute('aria-label', !H.talk ? 'Talk to JARVIS' : s === 'speaking' || s === 'thinking' ? 'Cut in' : 'Stop listening');
  say(d.phase === 'listening' && d.line === 'Listening. Just talk.' ? '' : d.line); if (d.phase === 'type') $('q').focus(); lineRow();
});

/* ------------------------------------------------------------------ his keys, and what the AI may read */
const FOR = { groq: 'Fast answers', gemini: 'Photos and long questions', openrouter: 'A spare', anthropic: 'The strongest. Paid, on your own account' };
const list = el('ul', 'jkeys'), sw = el('label', 'jsw'), tick = el('input'); tick.type = 'checkbox'; tick.id = 'plan2ai'; sw.append(tick, el('span', '', 'Let JARVIS\'s AI read my Planner. Off: it stays on this phone.'));
$('bmsg').after(list, sw);
try { tick.checked = localStorage.getItem('jarvis.plan2ai') === '1'; } catch (_) { tick.disabled = true; }
tick.addEventListener('change', () => { try { if (tick.checked) localStorage.setItem('jarvis.plan2ai', '1'); else localStorage.removeItem('jarvis.plan2ai'); } catch (_) { tick.checked = false; } });
function keys() {
  const s = status(), rows = s && Array.isArray(s.keys) ? s.keys : []; list.textContent = '';
  rows.filter((k) => k.hasKey || !k.paid).forEach((k) => {
    const li = el('li'), t = el('span', 't'), site = J() && J().KEY_PAGES ? J().KEY_PAGES[k.provider] : null; t.append(el('b', '', k.name), el('small', '', !k.hasKey ? `${FOR[k.provider] || ''}. Not added.` : k.resting ? `Resting${k.untilText ? `, back in ${k.untilText}` : ''}. Another key answers meanwhile.` : `${FOR[k.provider] || ''}. On.`)); li.append(t);
    if (k.hasKey) li.append(btn('', 'Remove', () => { J().forgetKey(k.provider); keys(); dispatchEvent(new Event('jarvis:smart')); })); else if (site) { const a = el('a', '', 'Get it free'); a.href = site.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; li.append(a); }
    list.append(li);
  });
}
addEventListener('jarvis:smart', keys); $('setBox').addEventListener('toggle', keys); $('bpill').addEventListener('click', keys); keys();

window.JASK = { open: live, begin, reply, clear, keys, due, take, get pics() { return pics.slice(); } };
const idle = window.requestIdleCallback || ((f) => setTimeout(f, 1500)); addEventListener('load', () => idle(looks)); if (D.readyState === 'complete') idle(looks);      // saved on the phone too, so a picture draws with no signal
if (window.JARVIS_SMART) { warm(); setTimeout(due, 900); }
