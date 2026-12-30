/* What JARVIS can do more of when the core runs on this computer (core/server.py; os.js mounts it on more.html). docs/os/MIND.md
 *   any question     what the page cannot answer goes to the core (core/brain.py); open questions go there first, his own numbers stay with the page
 *   my screen        "look at my screen": his Yes, the browser's own chooser, ONE still picture, the sharing ends at once, then Claude reads it
 *   two claps        one switch. The computer's own listener where it can (core/tools_mac.py: claps_on, claps_off), then this page never opens the microphone for it;
 *                    else this page listens while it is open. Off until he turns it on; the sound is measured here and never kept or sent
 *   simulations      the core works them out, the page's own glass draws them; a second picture (risks, months) is one tap away
 * mount(room, OS) -> { ask, look, claps }     OS = window.OS (os.js): run(tool, args), post(path, body)     Tests: tests/test_core_mind.cjs */
const D = globalThis.document, $ = (id) => D.getElementById(id), KEY = 'jarvis.claps';

/* ------------------------------------------------------------------ two claps. A clap = a sudden, bright, short burst; speech, music and a door are none of those together */
export const CLAP = { frame: 0.02, peak: 0.16, over: 7, bright: 0.24, gone: 0.09, left: 0.32, min: 0.12, max: 0.75, quiet: 0.45, rest: 2 };
/** feed(samples, seconds) for every frame of about 20 ms -> true when the second clap has rung out. The numbers above: loudest sample; times louder than the room;
 *  share of fast change (bright); after `gone` seconds at most `left` of it is there; between `min` and `max` seconds apart; then `quiet` seconds of silence (a third clap = applause) */
export function claps(C = CLAP) {
  let floor = 0.004, last = 0, hit = null, one = 0, two = 0, off = 0;
  return function feed(x, t) {
    let e = 0, d = 0, peak = 0; for (let i = 0; i < x.length; i++) { const v = x[i]; e += v * v; if (i) d += (v - x[i - 1]) ** 2; const a = Math.abs(v); if (a > peak) peak = a; }
    const rms = Math.sqrt(e / x.length), bright = e ? Math.sqrt(d / e) : 0, sudden = last < peak * 0.25; let woke = false;
    if (hit && t - hit.t >= C.gone) { if (rms < hit.rms * C.left) { if (two || !one || hit.t - one > C.max) { one = hit.t; two = 0; } else if (hit.t - one >= C.min) two = hit.t; } else { one = two = 0; off = t + 0.3; } hit = null; }
    if (!hit && t > off && peak > C.peak && peak > floor * C.over && sudden) { if (two) { one = two = 0; off = t + C.rest; } else if (bright > C.bright) hit = { t, rms }; else { one = 0; off = t + 0.3; } }
    if (two && !hit && t - two > C.quiet) { woke = true; one = two = 0; off = t + C.rest; }
    if (!hit) floor += (rms - floor) * (rms > floor ? 0.02 : 0.2); last = rms; return woke;
  };
}
async function clapEar(onWake, busy) {
  const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: false, autoGainControl: false } }), A = new (window.AudioContext || window.webkitAudioContext)(), n = A.createAnalyser(); await A.resume().catch(() => {});
  n.fftSize = 2 ** Math.round(Math.log2(A.sampleRate * CLAP.frame)); const x = new Float32Array(n.fftSize), feed = claps(); A.createMediaStreamSource(s).connect(n);
  const tick = setInterval(() => { n.getFloatTimeDomainData(x); if (feed(x, A.currentTime) && !busy()) onWake(); }, CLAP.frame * 1000);
  return () => { clearInterval(tick); s.getTracks().forEach((t) => t.stop()); A.close(); };
}

/* ------------------------------------------------------------------ one still picture of the screen he picks */
export async function still(media = navigator.mediaDevices) {
  const s = await media.getDisplayMedia({ video: { frameRate: 5 }, audio: false }), v = D.createElement('video'); v.muted = true; v.playsInline = true; v.srcObject = s;
  try { await v.play(); await new Promise((ok) => setTimeout(ok, 350)); const c = D.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext('2d').drawImage(v, 0, 0); return await new Promise((ok) => c.toBlob(ok, 'image/png')); } finally { s.getTracks().forEach((t) => t.stop()); v.srcObject = null; }
}

/* ------------------------------------------------------------------ who answers what */
const SCREEN = /\b(look at|see|read|check|what(?:'s| is) on|show you)\b.{0,16}\b(my|this|the) (screen|monitor|display)\b/i;
const CORE = /\bsimulat|\bclaps?\b|\b(my|quiz|flash) ?cards?\b|\bcards (about|on)\b|\b\d{1,2} ?(%|percent) sure\b|\bmy guess(es)?\b|\bpoke holes\b|\bargue against\b|\bcall(ing)? worth\b|\bread this\b.*:|\bask (claude|gpt|chat ?gpt)\b|\b(odds|chances?|probability) (of|that)\b.*\b(heads|tails|coins?|flips?|dice|rolls?|six|in a row|streak)\b|\bthink (hard|deep\w*)\b/i;
const OPEN = /^(why|how (do|does|did|is|are|can|could|would|to|many|much|long|old|far|big|tall)|who|what (is|are|was|were|does|did|if|happens|causes)|what's|where|when (did|was|were|is)|explain|write|draft|compare|translate|summari[sz]e|teach me|tell me (about|how|why)|give me|help me|is it|is there|can (a|you)|could|should|which|define)\b/i;
const HIS = /\b(my|mine|our|i|we|me|us|accounts?|atlas|zlarior|lit|rapids?|evals?|payouts?|mffu|bots?|trad(e|es|ing)|nq|mnq|vix|gamma|cpi|fomc|fed|nfp|levels?|session|leads?|clients?|agency|planner|tasks?|reminders?|calendar|today|tonight|tomorrow|time|date|weather|page|olympus|jarvis|friday|edith|kalshi|stop|yes|no|send it)\b/i;
const DO = /^(please |jarvis,? |hey )*(add (a )?task|(start|stop|end|pause|resume|cancel|retry|new|create)\b.*\b(mission|focus|project)\b|focus (on|for|session)\b|\d+[ -]?min\w* (of )?focus|launch \w|(clean|tidy|organi[sz]e)( up)? my\b|(run|check) .* (connection|in|on) \w|(draft|write|prepare)\b.*\bproposal\b|(find|look for|search for)\b.*\b(paid work|online work|freelance|gigs)\b|take a (screenshot|picture of my screen))/i;      // an action: the core has the tools for it
const PAGE = /^(please |jarvis,? |hey )*(open|go to|take me to|show me the page)\b|\b(weather|forecast|temperature|rain|balances?|payouts?|room to|drawdown|levels?|vix|gamma|premarket|session|bitcoin|btc|eth|kalshi|price of|(?<!world )news|cpi|fomc|nfp)\b|\b(how|what|where) (is|are|did|do) (my |the )?(accounts?|bots?|atlas|zlarior|lit|rapids?|evals?|50k|25k|trading)\b/i;
export const LOST = (r) => !r || !r.text || /^(no_answer|ai_down|assistant_offline|search|unknown|cant|empty|fallback|tool_error|no_page)$/.test(r.intent || '') || /^Closest I have/.test(r.text);
/** the page gave up on it in its own words, and it is not about his live numbers: the engine may still know */
/** the engine knows the sentence and has nothing written down for it: on a phone the page may still know (his Planner, the lead list, his notes live there) */
export const BARE = (/^(0 |No (?!AI)[\w ]{2,30} (yet|here|on file)|No (calendar|mailbox|payment|lead|note|task)|There is no |Nobody |From here I cannot see|Your list is empty|Nothing (is |on |saved |that matters )|I have no )/);
export const GAVE_UP = (q, r) => LOST(r) || (!PAGE.test(q) && /\bI will not guess\b|I cannot see your Planner/.test(r.text));
const firstWords = (t, n = 420) => { const s = String(t || ''); if (s.length <= n) return s; const c = s.slice(0, n), i = Math.max(c.lastIndexOf('. '), c.lastIndexOf('.\n')); return i > 80 ? c.slice(0, i + 1) : c; };

export function mount(room, OS) {
  const J = window.JARVIS_SMART; if (!J) { return new Promise((ok) => addEventListener('jarvis:smart', () => ok(mount(room, OS)), { once: true })); } if (J.plus) return J.plus;
  const here = OS.phone ? 'phone' : 'computer', page = J.ask.bind(J), halt = J.stop.bind(J), step = (text) => dispatchEvent(new CustomEvent('jarvis:step', { detail: { text } }));
  let by = 'core', held = null, extra = null, stopNow = null, ear = null, soon = 0;
  /** his Planner and the engine keep ONE list: joined when JARVIS starts and after every answer of the engine (today.js: sync) */
  let due = false; const join = () => { clearTimeout(soon); due = false; return import('./today.js?v=2').then((m) => m.sync(OS)).then((r) => { if (r && r.ok && (r.change.length || r.remove.length)) dispatchEvent(new Event('olympus:list')); return r; }).catch(() => { /* the next answer joins them */ }); };
  const lists = (ms) => { clearTimeout(soon); due = true; soon = setTimeout(join, ms); };
  lists(300); if (OS.phone) setTimeout(() => import('./paper.js?v=2').catch(() => {}), 9000);          // the paper's page is here too when there is no signal later
  /** the core's answer in the page's own shape (docs/JARVIS_FULL.md "A reply") */
  const all = (r) => (r.paper && r.detail ? r.detail.split('\n\n')[0] : r.aloud && r.detail) || r.say, shape = (r) => { const own = r.opinion && r.opinion.answer, text = own || all(r) || 'Done.'; extra = r; return { text, say: r.read === true ? text : firstWords(own || r.say || text), intent: 'core_' + (r.route || 'tool'), src: 'core', from: r.from || r.source || `This ${here}`, private: r.private || !r.route, links: [], visual: r.visual || undefined, quiet: r.quiet || '', lang: r.lang || '' }; };
  const plain = (text, intent = 'core') => ({ text, say: text, intent, src: 'core', links: [], private: true });
  const hold = (text, yes, said) => { held = { yes, at: Date.now() }; const p = plain(text, 'core_ask'); if (said) p.say = said; p.pending = { summary: text }; return p; };
  const run = (tool, args, text) => { step(text || (OS.phone ? 'Working on it' : 'Asking the brain on this computer')); const slow = setTimeout(() => step('Still working on it'), 12000); return Promise.race([tool ? OS.run(tool, args) : OS.say(args), new Promise((ok) => { stopNow = () => ok({ ok: false, kind: 'stopped', say: 'Stopped.' }); })]).finally(() => { clearTimeout(slow); stopNow = null; }); };

  /** one sentence to the core: a tool, a mission or the brain (/api/say). After his yes to a private one, the brain is asked again with it */
  async function core(q, send) {
    const has = !!((J.status() || {}).smart || {}).active, r = send ? await run('ask_anything', { question: q, page_key: has, send: true }) : await run(null, q); r.tool = r.tool || r.did;
    if (r.can_send) return hold(r.say, () => core(q, true));
    if (r.ok) lists(400);
    if (r.approval) return hold(`${all(r)} OK?`, async () => shape(await OS.post('approve', { id: r.approval, yes: true })), `${r.say} OK?`);
    if (r.off || r.route === 'none' || r.route === 'page') return { miss: r.say || `The brain on this ${here} is not answering.`, asked: !!(r.tried || []).length, taps: r.route === 'none' && (r.sources || []).length ? r : null };
    return shape(r);
  }
  async function send(pics, q) {
    const E = await import('../../jarvis/eyes.js'), p = await E.prepare(pics, { maxKb: 135, edge: 1600 });              // the core takes 200 KB at most
    return shape(await run('look_at_picture', { picture: p.jpeg, question: q }, 'Claude is looking at the picture'));
  }
  function look(q = 'What is on this screen, and what should I know about it?') {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) return plain('This device cannot show me its screen. On a phone, take a screenshot and tap the camera.');
    return hold('You pick a window or a screen. I take one still picture, stop looking, and send it to Claude on your own plan. Close anything private first. Ready?', async () => {
      let png; try { png = await still(); } catch (e) { return plain(/NotAllowed|Abort/.test(e && e.name) ? 'You did not share anything, so I saw nothing.' : 'The browser did not give me a picture of the screen. Try once more.'); }
      return send(new File([png], 'screen.png', { type: 'image/png' }), q);
    });
  }
  async function ask(text, op = {}) {
    const q = String(text || '').trim(), was = held; held = null; extra = null;
    if (was && Date.now() - was.at < 120000) { if (/^(yes|yep|yeah|ok|okay|sure|send it|ready|go)\b/i.test(q)) return was.yes(); if (/^(no|nope|cancel|stop|never ?mind)\b/i.test(q)) return plain('OK. Nothing was sent.'); }
    if (due && /\b(lists?|tasks?|to-?dos?|planner|do|due|today|tomorrow|week|first|next)\b/i.test(q)) await Promise.race([join(), new Promise((ok) => setTimeout(ok, 1500))]);          // what he said a moment ago is on the list he asks about
    const smart = !!((J.status() || {}).smart || {}).active;
    if (op.images && op.images.length && !smart) { const f = op.images[0]; return hold('This picture goes to Claude on your own plan to be read. Send it?', async () => shape(await run('look_at_picture', { picture: f.data, question: q || 'What is this?' }, 'Claude is looking at the picture'))); }
    if (op.images && op.images.length) return page(text, op);
    if (/^(stop|cancel|abort)( (it|that|this|now|please))*\W*$/i.test(q)) { halt(); const p = await page(text, op), r = await OS.say(q).catch(() => null); return r && r.ok && /^(Stopped|Taken back|OK, I leave)/.test(r.say || '') ? { ...p, text: r.say, say: r.say } : p; }          // the voice at once, then the job that runs
    if (SCREEN.test(q)) return look(/^(please |jarvis,? |hey )*(look at|see|read|check) (my|this|the) (screen|monitor|display)\W*$/i.test(q) ? undefined : q);
    // what the engine has a tool, a plan or an open question for goes to it; the page keeps its own live numbers and pages
    const opens = /^(please |jarvis,? |hey )*(open|show me the page)\b/i.test(q);          // "open the workbench" is the engine's when it has a tool for exactly that; an app or a room stays with the page
    if (!PAGE.test(q) || opens) { const c = await OS.get('can?q=' + encodeURIComponent(q) + (by === 'page' ? '&last=page' : '')).catch(() => null), his = !opens || (c && c.tool && !c.weak && !/^(app_open|room_open|thing_open|recall|find_all|search|file_search|open_file)$/.test(c.tool)); if (c && his && (c.ask || c.plan || c.agent || (c.tool && !c.weak) || c.tool === 'remember')) { const r = await core(q); if (!r.miss) { const p = OS.phone && BARE.test(r.text) && !/\?\s*$|wrote nothing down/.test(r.text) ? await page(text, op).catch(() => null) : null; return p && !GAVE_UP(q, p) && !BARE.test(p.text) ? p : r; } } else if (c && /^(recall|find_all|search|file_search)$/.test(c.tool)) { const r = await OS.say(q); r.tool = r.did; if (r.ok && (r.items || []).length) return shape(r); } }
    if (CORE.test(q) || DO.test(q) || (OPEN.test(q) && !HIS.test(q))) { const r = await core(q); if (!r.miss) return r; const p = await page(text, op); if (LOST(p) && r.taps) extra = r.taps; return LOST(p) ? { ...plain(r.miss, 'ai_down'), links: (p && p.links) || [], private: !r.asked } : p; }
    const p = await page(text, op), app = /^(?:please )?open (?:up )?([^/\\]{2,60}?)[.!]?$/i.exec(q);
    if (app && !(p && (p.openRequest || (p.apps || []).length))) { const r = await OS.run('app_open', { app: app[1] }); return r.ok ? shape(r) : p; }          // not one of his pages: an app on this computer (core/tools_mac.py)
    if ((p && p.private) || !GAVE_UP(q, p)) return p;
    const r = await core(q); if (r.taps) extra = r.taps; return r.miss ? p : r;                              // nobody here knows: the page says so, and the search waits behind a tap
  }
  J.ask = async (t, op) => { const r = await ask(t, op); by = r && r.src !== 'core' ? 'page' : 'core'; return r; }; J.stop = () => { if (stopNow) stopNow(); halt(); };

  /* what one answer can still do: the pages it used, the other picture, the quiz card */
  const btn = (text, fn) => { const b = OS.el('button', '', text); b.type = 'button'; b.addEventListener('click', fn); return b; };
  const again = (t) => { const f = window.JPAGE; if (f) f.show(t, null, false); };
  /** a file JARVIS wrote for him (an appointment, a table): one tap opens or saves it here, nothing is sent */
  const TYPE = { ics: 'text/calendar', csv: 'text/csv', md: 'text/markdown', html: 'text/html' }, keep = (f) => { const end = String(f.name).split('.').pop().toLowerCase(), one = new File([f.text], f.name, { type: TYPE[end] || 'text/plain' }), b = btn(end === 'ics' ? 'Add to my calendar' : `Save ${f.name}`, async () => {
    if (end !== 'ics' && matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: [one] })) { try { await navigator.share({ files: [one] }); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
    const u = URL.createObjectURL(one), a = OS.el('a'); a.href = u; a.download = one.name; D.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); b.textContent = end === 'ics' ? 'Opened for your calendar' : 'Saved'; }); return b; };
  addEventListener('jarvis:reply', () => {
    const r = extra, box = D.querySelector('#ans .jacts'), f = $('ansFrom'); extra = null; D.querySelectorAll('.jpap').forEach((n) => n.remove()); if (r && r.paper && box) import('./paper.js?v=2').then((m) => m.show(r.paper, box, OS, again)).catch(() => {}); if (f) { f.textContent = f.textContent.replace(/( · )?Stayed on this phone/, r && (/^(claude|gpt|facts)$/.test(r.route) || (r.route !== 'none' && (r.sources || []).some((s) => /^https:/.test(s.url || '')))) ? '' : '$1Stayed on this ' + here); f.hidden = !f.textContent; } if (!r || !box) return; const add = [];
    (r.sources || []).slice(0, 4).forEach((s) => { const web = /^https:\/\//.test(s.url || ''); if (!web && !/^(sms|tel|mailto):/.test(s.url || '')) return; const a = OS.el('a', 'jsrc', String(s.title || s.url).slice(0, 60)); a.href = s.url; if (web) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } add.push(a); });
    for (const [k, t] of [['by_risk', 'By risk a trade'], ['over_time', 'Month by month']]) if (r[k]) add.push(btn(t, () => import('../../jarvis/viz/stage.js?v=2').then((m) => m.show(r[k], {})).catch(() => {})));
    (r.files || []).filter((f) => f && f.name && typeof f.text === 'string').slice(0, 4).forEach((f) => add.push(keep(f)));
    if (r.tool === 'card_next' && r.id) { const turn = btn('Show the answer', () => { turn.replaceWith(OS.el('b', '', r.back), ...[['I knew it', true], ['Not yet', false]].map(([t, knew]) => btn(t, async () => { await OS.run('card_done', { id: r.id, knew }); again('next card'); }))); }); add.push(turn); }
    if (r.tool === 'guess_check') (r.due || []).slice(0, 1).forEach((g) => add.push(...[['It came true', true], ['It did not', false]].map(([t, came_true]) => btn(t, async () => { await OS.run('guess_close', { id: g.id, came_true }); again('check my guesses'); }))));
    if (add.length) { box.append(...add); box.hidden = false; }
  });

  /* two claps: wake, then talk back and forth with what the page already has ("Keep talking"), else the plain mic */
  const say = (t) => { const h = $('vhint'); h.textContent = t; h.hidden = !t; };
  const busy = () => D.hidden || (window.__jhud && window.__jhud.state !== 'idle' && window.__jhud.state !== 'alert') || !!window.JASK && window.JASK.open();
  async function wake() {
    dispatchEvent(new CustomEvent('jarvis:clap')); say('Two claps. I am listening.'); const mic = $('mic'); mic.dispatchEvent(new Event('pointerdown'));
    for (let i = 0; i < 12 && window.JASK && !window.JASK.open(); i++) { await new Promise((ok) => setTimeout(ok, 200)); const k = D.querySelector('.jline2 button'); if (k) k.click(); }
    if (!window.JASK || !window.JASK.open()) mic.click();
  }
  const row = OS.el('div', 'jplus'), css = OS.el('style', '', '.jplus{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:0 0 8px}.jplus button{min-height:44px;padding:8px 14px;font-size:15px}:root:not([data-jm=home]) .jplus{display:none}.jacts .jsrc{display:inline-flex;align-items:center;min-height:44px;padding:0 6px 0 0;color:rgb(var(--x6));font:600 16px/1.25 var(--rx-fb,inherit);text-decoration:underline;text-decoration-color:rgba(var(--x1),.65);text-underline-offset:4px}');
  const see = btn('Look at my screen', () => again('look at my screen')), clap = btn('', () => (mine ? claps3(!mine.on) : claps2(!ear))); let mine = null; see.className = clap.className = 'rm-chip';
  const mark = () => { const on = mine ? mine.on : !!ear; clap.textContent = on ? 'Two claps wake me: on' : 'Wake me with two claps'; clap.setAttribute('aria-pressed', on ? 'true' : 'false'); };
  const same = async () => { const c = ((await OS.get('stats')) || {}).claps; mine = c && c.available ? c : null; if (mine && ear) await claps2(false); mark(); return mine; };          // the computer's own listener, when it has one
  async function claps3(on) { if (on) again('listen for two claps'); else { say((await OS.run('claps_off')).say); await same(); } }          // on = his Yes, in the answer box like every other
  async function claps2(on) {
    if (!on) { if (ear) ear(); ear = null; try { localStorage.removeItem(KEY); } catch (e) { /* not kept */ } mark(); return false; }
    try { ear = await clapEar(wake, busy); try { localStorage.setItem(KEY, '1'); } catch (e) { /* this time only */ } say('Clap twice while this page is open. The sound stays on this computer.'); } catch (e) { ear = null; say('The microphone is blocked for this page, so I cannot hear claps.'); }
    mark(); return !!ear;
  }
  mark(); if (here === 'phone') row.append(...[['Three things today', 'make me the best I can be'], ['What can you do?', 'what can you do']].map(([t, q]) => { const b = btn(t, () => again(q)); b.className = 'rm-chip'; return b; }));          // a phone shows no screen to itself and sleeps in a pocket: there the two sentences that help most
  else { if (navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia) row.append(see); row.append(clap); } D.head.append(css); const hint = $('vhint'); if (hint) hint.before(row);
  same().then((c) => { try { if (!c && localStorage.getItem(KEY) === '1') claps2(true); } catch (e) { /* off */ } }); addEventListener('jarvis:reply', () => same());
  let top = null; try { top = parent !== window && parent.DESK; } catch (e) { /* another site's frame */ } if (!top) import('./news.js?v=1').then((m) => m.start(OS)).catch(() => {});          // what he says by himself; inside the desk, the desk does it
  return (J.plus = { ask, look, claps: claps2, wake });
}
