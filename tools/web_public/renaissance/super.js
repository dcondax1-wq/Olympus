/* THE SUPERCOMPUTER'S PAGE (renaissance/super.html, owner 2026-12-25): asks the SAME brain as the JARVIS tab (../jarvis/chain.js), prints the answer
 * letter by letter, says it out loud, keeps talking hands-free (../jarvis/voice-mode.js), shows his accounts live (ren-live.js) and his Obsidian:
 *   the picture on the right = every ZEUS Brain note and its links (kgraph.json, the public brain); the notes that go with an answer light up
 *   Connect my Obsidian      = his own vault, read only on this device (../jarvis/vault-link.js); Save = the answer goes into his vault
 * The hall behind it is super-gl.js (window.HALL). Nothing private leaves the device from here. No number is typed in this file. Test: tests/test_jarvis_super.cjs */
const $ = (id) => document.getElementById(id), B = document.body, HALL = window.HALL || { set() {}, word() {}, kick() {}, boot() {}, lift() {} };
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const wide = () => matchMedia('(min-width:1021px)').matches, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const get = (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } }, put = (k, v) => { try { localStorage.setItem(k, v); } catch (_) { /* not kept */ } };
let state = 'idle', seq = 0, last = null, talk = null, M = null;
const WORD = { idle: 'Ready', listening: 'Listening', thinking: 'Working', speaking: 'Answering' };
function set(s) { state = s; B.dataset.state = s; $('st').textContent = WORD[s] || 'Ready'; HALL.set(s); }
const hint = (t) => { $('hint').textContent = t || ''; };

/* ------------------------------------------------------------------ the brain */
let bp = null; const brain = () => { if (!bp) bp = import('../jarvis/chain.js?v=27').catch(() => { bp = null; return null; }); return bp; };
const J = () => window.JARVIS_SMART || null;

/* ------------------------------------------------------------------ the printer: the words come out like a machine's, the whole answer is in the page at once for a screen reader */
let pr = 0;
function print(text, done) {
  const a = $('a0'), my = ++pr, t = String(text || '').trim(); a.textContent = ''; a.classList.remove('done'); $('live').textContent = t;
  let i = t.indexOf('\n'); if (i < 0 || i > 150) { const m = /^.{20,150}?[.!?](?=\s+[A-Z0-9$+])/.exec(t.replace(/\n/g, ' ')); i = m ? m[0].length : t.length <= 170 ? t.length : 0; }
  const parts = [], head = t.slice(0, i).trim(); if (head) parts.push(['lead', head]); t.slice(i).split('\n').forEach((x) => { if (x.trim()) parts.push(['ln', x.trim()]); });
  const cur = el('span', 'cur'), total = t.length || 1, rate = Math.max(110, total / 2.6); let p = 0, n = 0, node = null, t0 = 0, out = 0;
  const end = () => { a.classList.add('done'); if (node) node.append(cur); if (done) done(); };
  if (calm) { parts.forEach(([c, x]) => { node = el('span', c, x); a.append(node); }); end(); return; }
  (function step(now) {
    if (my !== pr) return; if (!t0) t0 = now || performance.now(); const want = Math.max(1, ((now || performance.now()) - t0) / 1000 * rate);
    while (p < parts.length && out < want) { if (!node) { node = el('span', parts[p][0]); node.append(document.createTextNode(''), cur); a.append(node); n = 0; } const x = parts[p][1], k = Math.min(x.length - n, Math.ceil(want - out)); n += k; out += k; node.firstChild.data = x.slice(0, n); if (n >= x.length) { p++; if (p < parts.length) node = null; } }
    if (Math.random() < .25) HALL.word();
    if (p >= parts.length) { end(); return; } requestAnimationFrame(step);
  })(performance.now());
}
$('out').addEventListener('click', (e) => { if (e.target.closest('a,button') || !last || $('a0').classList.contains('done')) return; pr++; const t = last.text; $('a0').textContent = ''; t.split('\n').forEach((x, i) => { if (x.trim()) $('a0').append(el('span', i ? 'ln' : 'lead', x)); }); $('a0').classList.add('done'); });

/* ------------------------------------------------------------------ the voice (the owner's picked voice, this device's own) */
let spP = null, said = null; const speaker = () => { if (!spP) spP = import('../jarvis/tts.js').then((T) => T.createSpeaker({})).catch(() => null); return spP; };
const voiceOn = () => get('jarvis.speak') !== 'off';
function hush() { try { if (said && said.cancel) said.cancel(); } catch (_) { /* done */ } said = null; try { speechSynthesis.cancel(); } catch (_) { /* none */ } }
function say(text, my) {
  if (!voiceOn() || !text || !window.speechSynthesis || !B.dataset.awake) { setTimeout(() => { if (my === seq) set('idle'); }, 1400); return; }
  const end = () => { if (my === seq && !(talk && talk.live)) set('idle'); };
  speaker().then((s) => { if (my !== seq) return; if (!s) { end(); return; } said = s.speak(String(text).slice(0, 600), { onend: end, onstall: end, onboundary: () => HALL.word() }); });
}
function vbtn() { const on = voiceOn(); $('voice').setAttribute('aria-pressed', String(on)); $('voice').textContent = on ? 'Voice on' : 'Voice off'; }
$('voice').addEventListener('click', () => { put('jarvis.speak', voiceOn() ? 'off' : 'on'); if (!voiceOn()) hush(); vbtn(); }); vbtn();

/* ------------------------------------------------------------------ one question */
const asked = []; let ai = -1;
async function ask(q, o) {
  q = String(q || '').replace(/\s+/g, ' ').trim().slice(0, 400); if (!q) return null; const op = o || {}, SW = window.SUPERWALL, cmd = SW ? SW.command(q) : null; hush(); sheet(null);
  if (cmd) { const me = ++seq; asked.unshift(q); ai = -1; $('live').textContent = cmd.text; HALL.kick(); set('speaking'); if (!op.talk && !cmd.own) say(cmd.say, me); return cmd; }   // about the screens themselves (super-wall.js)
  const my = ++seq; B.classList.add('asked');
  asked.unshift(q); ai = -1; $('sugg').hidden = true; $('out').hidden = false; if (HALL.lift) HALL.lift(1); $('q0').textContent = '> ' + q; $('from').hidden = $('acts').hidden = true; $('save').hidden = true; pr++; $('a0').textContent = ''; $('a0').append(el('span', 'cur')); $('a0').classList.add('done'); set('thinking'); HALL.kick(); light([]);
  let r = null; try { await brain(); const j = J(), E = window.JARVIS_ANSWERS; const go = async () => (j ? await j.ask(q, { voice: !!op.voice }) : E ? await E.ask(q) : null); r = await go();
    if (my === seq && r && /^(no_answer|unknown)$/.test(r.intent || '') && performance.now() < 9e4) { const x = await Promise.race([go(), new Promise((k) => setTimeout(k, 8e3))]); if (x && x.text && !/^(no_answer|unknown)$/.test(x.intent || '')) r = x; } } catch (_) { r = r || null; }   // just opened, a slow feed: his files may not have been in yet, so look once more before saying no
  if (my !== seq) return null;
  const rs = SW && r && !r.private ? SW.rescue(q, r.text) : null; if (rs) r = Object.assign({}, r, { text: rs.text, say: rs.text.split('\n')[0], from: rs.from });   // a screen knows it
  if (r && r.text && SW && B.dataset.view === 'wall') { const t = SW.forWall(r); if (t !== r.text) r = { text: t || 'That answer is private, so it stays off the wall. Leave the wall and ask again.' }; }
  const text = r && r.text ? r.text : 'I could not reach my brain. Check the signal and ask again.'; last = { q, text, r }; set('speaking'); HALL.kick(); if (window.SUPERWALL) window.SUPERWALL.answered(q, r || { text });
  if (r && r.control === 'mute') { put('jarvis.speak', 'off'); vbtn(); } if (r && r.control === 'unmute') { put('jarvis.speak', 'on'); vbtn(); }
  print(text, () => { if (my !== seq) return; more(r); }); related(q, text, r);
  if (!op.talk) say((r && (r.say || r.text)) || text, my);
  return r || { text };
}
function more(r) {
  const f = r && typeof r.from === 'string' ? r.from.trim() : ''; $('from').textContent = f ? 'From: ' + f : ''; $('from').hidden = !f;
  const A = $('acts'); A.textContent = '';
  ((r && r.links) || []).slice(0, 3).forEach((l) => { if (!l || typeof l.href !== 'string' || l.href.indexOf(location.origin + '/') !== 0) return; const a = el('a', 'ib', 'Open ' + String(l.label || 'page').replace(/^open /i, '').slice(0, 40)); a.href = l.href; A.append(a); });
  ((r && r.apps) || []).slice(0, 2).forEach((x) => { if (!x || !/^(sms|mailto|obsidian):/i.test(x.href || '')) return; const a = el('a', 'ib', x.label || 'Open'); a.href = x.href; A.append(a); });
  if (r && r.control === 'ai_setup') { const a = el('a', 'ib', 'Add a free AI key'); a.href = 'more.html?room=1#settings'; A.append(a); }
  A.hidden = !A.children.length; $('save').hidden = !last; $('out').scrollTop = 0;
}
$('ask').addEventListener('submit', (e) => { e.preventDefault(); const v = $('q').value; $('q').value = ''; if (!wide()) $('q').blur(); wake(); ask(v); });
$('q').addEventListener('keydown', (e) => { if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return; e.preventDefault(); ai = Math.max(-1, Math.min(asked.length - 1, ai + (e.key === 'ArrowUp' ? 1 : -1))); $('q').value = ai < 0 ? '' : asked[ai]; });
['How are my accounts?', 'What should I do today?', 'Walk me through it', 'Show me everything'].forEach((q) => { const b = el('button', 'ib', q); b.type = 'button'; b.addEventListener('click', () => { wake(); ask(q); }); $('sugg').append(b); });

/* ------------------------------------------------------------------ talk: tap once, then just talk back and forth */
let VM = null, VE = null; const ears = () => Promise.all([import('../jarvis/voice-mode.js'), import('../jarvis/voice-engines.js')]).then(([a, b]) => { VM = a; VE = b; }).catch(() => { /* typing still works */ });
const keyOf = () => { try { const v = JSON.parse(get('jarvis.smart') || '{}'); return v && v.on && v.keys ? { groq: v.keys.groq, gemini: v.keys.gemini } : {}; } catch (_) { return {}; } };
const PH = { starting: 'listening', listening: 'listening', hearing: 'listening', thinking: 'thinking', speaking: 'speaking' };
function mic() {
  wake(); hush(); if (!VM || !VE) { hint('One moment, the ears are loading. Tap Talk again.'); ears(); return; }
  if (!talk) { const talker = VE.createTalker({ engines: VE.createVoiceEngines({ keys: keyOf }) }); talk = { live: false, c: VM.createConversation({ talker, hearing: VE.createHearing({ keys: keyOf }), wavOf: VE.wavOf, createLevels: VE.createLevels, createMic: VE.createMic, answer: (t) => ask(t, { voice: true, talk: true }).then((r) => ({ text: (r && (r.say || r.text)) || '', private: !!(r && r.private), end: !!(r && r.control === 'stop') })) }) }; }
  talk.c.tap();
}
$('mic').addEventListener('click', mic);
addEventListener('jarvis:talk', (e) => { const d = e.detail || {}, s = PH[d.phase] || 'idle'; if (!talk) return; talk.live = d.phase !== 'off'; if (state !== s) set(s); $('mic').setAttribute('aria-pressed', String(!!PH[d.phase])); $('micT').textContent = !talk.live ? 'Talk' : s === 'listening' ? 'Listening' : 'Cut in'; if (d.phase === 'hearing' && d.you) $('q').value = d.you; if (d.phase === 'thinking') $('q').value = ''; hint(d.line); if (d.phase === 'type') $('q').focus(); });

/* ------------------------------------------------------------------ his accounts, live */
let five = [];   // every account as the answer engine reads them from the PC's last report: the live block can miss the ones the PC did not send today
async function read5() {
  if (five.length) return; const n = (x) => Number(String(x).replace(/[^\d.-]/g, '')); await brain(); try { if (J()) await J().ready; } catch (_) { /* the live block stays */ } const N = J() && J().now; if (!N || five.length) return;
  const r = await Promise.resolve(N.ask('How are my accounts?')).catch(() => null);
  five = [...String((r && r.text) || '').matchAll(/([A-Z][\w #]+?):? ([+-]?\$[\d,]+)(?: \([^)]*\))?, (\$[\d,]+) (to (?:pass|(?:its|the) first payout)), (\$[\d,]+) room/g)].map((m) => ({ name: m[1].trim(), balance: n(m[2]), toGo: n(m[3]), goalWord: m[4].replace(/its |the /, ''), room: n(m[5]), goal: /payout/.test(m[4]) ? n(m[2]) + n(m[3]) : /50K/.test(m[1]) ? 3000 : 1500 })); sys(); dispatchEvent(new Event('super:five'));
}
read5(); setTimeout(read5, 6000);
addEventListener('ren:data', (e) => { M = e.detail; sys(); });
function sys() {
  const R = window.REN; if (!M || !R) return; const L = $('acc'); L.textContent = '';
  const A = (M.accounts || []).length >= five.length ? M.accounts || [] : five;
  A.forEach((a) => {
    const li = el('li'), b = el('button'), r = el('span', 'r'), bar = el('div', 'bar'), i = el('i'); b.type = 'button'; r.append(el('span', '', a.name), el('b', '', R.usd0(a.balance))); bar.append(i);
    const v = a.goal > 0 && a.toGo != null ? Math.max(0, Math.min(1, 1 - a.toGo / a.goal)) : 0; requestAnimationFrame(() => i.style.setProperty('--v', v.toFixed(3)));
    b.append(r, bar, el('span', 's', (a.toGo != null ? R.usd0(a.toGo) + ' ' + a.goalWord : '') + (a.room != null ? ', ' + R.usd0(a.room) + ' room' : ''))); b.addEventListener('click', () => { wake(); ask('How is my ' + a.name + ' account?'); }); li.append(b); L.append(li);
  });
  $('pc').textContent = M.pc && M.pc.label ? M.pc.label : ''; const K = $('kv'); K.textContent = '';
  const row = (k, v) => { if (!v) return; const d = el('div'); d.append(el('dt', '', k), el('dd', '', v)); K.append(d); };
  if (M.today) row('Today', M.today.v == null ? 'No trades reported' : M.today.text); const ev = (M.events || [])[0]; if (ev) row('Next up', ev.title.replace(/\s*\(.*\)$/, '') + ', ' + ev.dayLc.replace(/^on /, '') + ' ' + ev.at);
}
const clock = () => { const d = new Date(), f = (o) => new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: 'America/New_York' }, o)).format(d); $('clock').textContent = ''; $('clock').append(el('b', '', f({ hour: 'numeric', minute: '2-digit', second: '2-digit' })), ' ET, ' + f({ weekday: 'short', month: 'short', day: 'numeric' })); }; clock(); setInterval(clock, 1000);

/* ------------------------------------------------------------------ Obsidian: the picture, the notes that go with an answer, his own vault */
let G = null, lit = new Set(), vault = null, own = null; const STOP = new Set('the and for with that this from what when where which have has had was were are you your his our how why can not but all any its into about does did will would should could they them then than there here been just like more most some much many tell show give make made get got one two note notes'.split(' '));
const toks = (s) => (String(s || '').toLowerCase().match(/[a-z][a-z0-9]{2,}|\d{2,}/g) || []).map((w) => (w.length > 4 && /[^s]s$/.test(w) ? w.slice(0, -1) : w)).filter((w) => !STOP.has(w));
fetch('kgraph.json').then((r) => (r.ok ? r.json() : null)).then((j) => {
  if (!j || !Array.isArray(j.n)) return; const df = new Map(), N = j.n.map((n) => { const T = toks(n[0]), X = new Set(T.concat(toks(n[6]))); X.forEach((w) => df.set(w, (df.get(w) || 0) + 1)); return { title: n[0], g: n[2], p: [n[3] / 500 - 1, n[4] / 500 - 1, n[5] / 500 - 1], T: new Set(T), X, text: String(n[6] || '') }; });
  G = { N, E: j.e, df, names: j.g.map((g) => g[1]) }; G.links = j.e.length / 2; [0, 1, 2].forEach((k) => { const v = N.map((n) => n.p[k]).sort((x, y) => x - y), a = v[Math.floor(v.length * .02)], b = v[Math.floor(v.length * .98)], c = (a + b) / 2, h = (b - a) / 2 || 1; N.forEach((n) => { n.p[k] = Math.max(-1.25, Math.min(1.25, (n.p[k] - c) / h)); }); }); count(); idle();
}).catch(() => { $('obsM').textContent = 'The notes picture did not load.'; });
function count() { const s = vault && vault.status ? vault.status() : null; $('obsN').textContent = s && s.on ? `${Number(s.notes || 0).toLocaleString('en-US')} notes, yours` : G ? `${G.N.length.toLocaleString('en-US')} notes, ${G.links.toLocaleString('en-US')} links` : ''; }
function find(q, extra, n) {
  if (!G) return []; const Q = new Set(toks(q)), X = new Set(toks(extra).slice(0, 60)), idf = (w) => Math.log(1 + G.N.length / (1 + (G.df.get(w) || 0)));
  return G.N.map((k, i) => { let s = 0, hit = 0; Q.forEach((w) => { if (k.T.has(w)) { s += 3 * idf(w); hit++; } else if (k.X.has(w)) { s += idf(w); hit++; } }); if (hit) X.forEach((w) => { if (k.X.has(w)) s += .22 * idf(w); }); return [s, i]; }).filter((x, _, L) => x[0] > 5).sort((a, b) => b[0] - a[0]).filter((x, _, L) => x[0] >= L[0][0] * .45).slice(0, n).map((x) => x[1]);
}
function light(ids) { lit = new Set(ids); const L = $('rel'); L.textContent = ''; ids.slice(0, 4).forEach((i) => row(nice(G.N[i].title), G.names[G.N[i].g] || 'Note', () => open(G.N[i].title, G.N[i].text))); }
function row(t, s, fn) { const li = el('li'), b = el('button', '', t); b.type = 'button'; b.append(el('small', '', s)); b.addEventListener('click', fn); li.append(b); $('rel').append(li); }
const nice = (t) => (/[A-Z ]/.test(t) ? t : (t.charAt(0).toUpperCase() + t.slice(1).replace(/-?20\d\d-\d\d-\d\d-?/g, ' ').replace(/[-_]/g, ' ')).trim());
const vname = () => { const s = vault && vault.status ? vault.status() : null; return s && s.kind === 'folder' && s.name ? s.name : 'Olympus'; };
function open(title, text, priv) {
  sheet(null); const my = ++seq; hush(); $('sugg').hidden = true; $('out').hidden = false; if (HALL.lift) HALL.lift(1); $('q0').textContent = '> note: ' + title; $('from').hidden = $('acts').hidden = true; last = { q: title, text: text || title, r: { private: !!priv } }; set('speaking'); HALL.kick();
  print(text || 'This note has no text.', () => { if (my !== seq) return; const A = $('acts'); A.textContent = ''; const a = el('a', 'ib', 'Open in Obsidian'); a.href = 'obsidian://open?vault=' + encodeURIComponent(vname()) + '&file=' + encodeURIComponent(title); A.append(a); A.hidden = false; $('from').textContent = priv ? 'From: your own Obsidian, read on this device only' : 'From: ZEUS Brain'; $('from').hidden = false; set('idle'); });
}
function idle() { if (!G || last) return; const top = G.N.map((k, i) => [k, i]).filter(([k]) => G.names[k.g] === 'Findings').sort((a, b) => (a[0].title < b[0].title ? 1 : -1)).slice(0, 3).map((x) => x[1]); light(top); }
async function related(q, text, r) {
  const ids = find(q, r && r.private ? '' : text, 14); light(ids); if (!vault || !vault.status().on) return;
  try { const hits = await vault.search(q, 3); if (last && last.q !== q) return; (hits || []).forEach((h) => row(h.title, 'Your note', async () => { const n = await vault.read(h.path || h.title); open(h.title, n && n.text ? n.text.slice(0, 1800) : h.snippet, true); })); } catch (_) { /* the brain's notes stay */ }
}
(function draw() {
  const c = $('graph'), x = c.getContext('2d'), COL = ['143,220,255', '165,139,255', '127,232,195', '110,170,255', '205,225,245']; let a = 0, was = 0;
  function f(now) {
    requestAnimationFrame(f); if (document.hidden || !G || now - was < 33 || !c.clientWidth) return; const dt = Math.min(.1, (now - was) / 1000); was = now; a += dt * (calm ? .02 : state === 'thinking' ? .55 : .10);
    const d = Math.min(devicePixelRatio || 1, 2), w = Math.round(c.clientWidth * d), h = Math.round(c.clientHeight * d); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    const s = Math.sin(a), k = Math.cos(a), R = Math.min(w, h * 1.5) * .46, P = G.P || (G.P = new Float32Array(G.N.length * 3)); x.clearRect(0, 0, w, h);
    for (let i = 0; i < G.N.length; i++) { const p = G.N[i].p, X = p[0] * k - p[2] * s, Z = p[0] * s + p[2] * k, q = 1 / (2.3 + Z); P[i * 3] = w / 2 + X * q * R * 2; P[i * 3 + 1] = h / 2 + p[1] * q * R * 1.6; P[i * 3 + 2] = q; }
    x.lineWidth = d * .5; x.strokeStyle = 'rgba(143,220,255,.055)'; x.beginPath(); const st = Math.max(2, Math.floor(G.E.length / 5200) * 2); for (let e = 0; e + 1 < G.E.length; e += st) { const i = G.E[e] * 3, j = G.E[e + 1] * 3; x.moveTo(P[i], P[i + 1]); x.lineTo(P[j], P[j + 1]); } x.stroke();
    if (lit.size) { x.lineWidth = d; x.strokeStyle = 'rgba(165,139,255,.55)'; x.beginPath(); const c2 = new Map(); for (let e = 0; e + 1 < G.E.length; e += 2) if (lit.has(G.E[e]) || lit.has(G.E[e + 1])) { const o = lit.has(G.E[e]) ? G.E[e] : G.E[e + 1], m = (c2.get(o) || 0) + 1; c2.set(o, m); if (m > 14) continue; const i = G.E[e] * 3, j = G.E[e + 1] * 3; x.moveTo(P[i], P[i + 1]); x.lineTo(P[j], P[j + 1]); } x.stroke(); }
    for (let i = 0; i < G.N.length; i++) { const on = lit.has(i), q = P[i * 3 + 2], r = (on ? 4 : 1.4) * d * q * 2; x.fillStyle = on ? '#fff' : `rgba(${COL[G.N[i].g % COL.length]},${Math.min(.9, q * 1.3)})`; if (on) { x.shadowColor = '#8fdcff'; x.shadowBlur = 14 * d; } x.fillRect(P[i * 3] - r / 2, P[i * 3 + 1] - r / 2, r, r); if (on) x.shadowBlur = 0; }
  } requestAnimationFrame(f);
})();
function vstate() {
  const s = vault ? vault.status() : null, b = $('link'); if (!s) { b.hidden = true; return; }
  $('gh').hidden = s.on || s.canFolder; b.hidden = !(s.needsClick || s.on || s.canFolder); b.textContent = s.on ? 'Disconnect my Obsidian' : s.needsClick ? 'Open my Obsidian again' : 'Connect my Obsidian';
  $('obsM').textContent = s.error ? s.error : s.on ? `Connected to ${s.name || 'your vault'}. Your notes stay on this device.` : s.canFolder ? 'Pick your vault folder once. Your notes stay on this computer.' : 'Save sends an answer to the Obsidian app on this phone.'; count();
}
import('../jarvis/vault-link.js?v=3').then(async (V) => { await brain(); try { if (J()) await J().ready; } catch (_) { /* the page's own link then */ } vault = (J() && J().vault) || V.createVaultLink({}); if (vault.onChange) vault.onChange(vstate); await vault.ready; vstate(); }).catch(() => { $('obsM').textContent = ''; });
$('link').addEventListener('click', async () => { if (!vault) return; const s = vault.status(); $('obsM').textContent = s.on ? '' : 'Reading your notes...'; try { if (s.on) await vault.disconnect(); else if (s.needsClick) await vault.resume(); else await vault.connectFolder(); } catch (e) { $('obsM').textContent = e && e.name === 'AbortError' ? 'No folder picked.' : 'That folder did not open. Try again.'; return; } vstate(); });
$('gh').addEventListener('submit', async (e) => { e.preventDefault(); const k = $('ghK').value.trim(); $('ghK').value = ''; if (!vault || !k) { $('obsM').textContent = 'Paste the key first.'; return; } $('obsM').textContent = 'Reading your notes...'; try { await vault.connectGitHub({ repo: $('ghR').value.trim(), token: k }); } catch (_) { /* its status says why */ } vstate(); });
$('save').addEventListener('click', async () => { if (!last || !vault) return; const r = await vault.save({ title: last.q, text: last.text }); if (r && r.ok) { $('obsM').textContent = `Saved to ${r.path}.`; HALL.kick(); return; } if (r && r.uri) { $('obsM').textContent = 'Opening Obsidian to save it.'; location.href = r.uri; return; } $('obsM').textContent = (r && r.error) || 'It did not save.'; });

/* ------------------------------------------------------------------ full screen, the start, the two sheets on a phone */
const FS = () => document.fullscreenElement || document.webkitFullscreenElement, canFS = !!(document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen);
function full(on) { try { const d = document.documentElement, p = on ? (d.requestFullscreen ? d.requestFullscreen({ navigationUI: 'hide' }) : d.webkitRequestFullscreen && d.webkitRequestFullscreen()) : (document.exitFullscreen ? document.exitFullscreen() : document.webkitExitFullscreen && document.webkitExitFullscreen()); if (p && p.catch) p.catch(() => {}); } catch (_) { /* the window stays */ } }
$('full').hidden = !canFS; $('full').addEventListener('click', () => full(!FS())); ['fullscreenchange', 'webkitfullscreenchange'].forEach((n) => document.addEventListener(n, () => { $('full').textContent = FS() ? 'Leave full screen' : 'Full screen'; }));
addEventListener('keydown', (e) => { if (e.target.closest && e.target.closest('input') || e.metaKey || e.ctrlKey || e.altKey) return; if (B.classList.contains('off')) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); start(true); } return; } if (e.key === 'f' || e.key === 'F') full(!FS()); else if (e.key === ' ' && e.target === B) { e.preventDefault(); mic(); } else if (e.key.length === 1 && e.target === B) $('q').focus(); });
function sheet(id) { [['sys', 'bSys'], ['obs', 'bObs']].forEach(([p, b]) => { const on = p === id && !$(p).classList.contains('on'); $(p).classList.toggle('on', on); $(b).setAttribute('aria-expanded', String(on)); }); B.classList.toggle('sheet', !!document.querySelector('.pan.on')); }
$('bSys').addEventListener('click', () => sheet('sys')); $('bObs').addEventListener('click', () => sheet('obs')); document.querySelector('.mid').addEventListener('click', () => sheet(null));
function wake() { if (B.dataset.awake) return; B.dataset.awake = '1'; speaker().then((s) => { try { if (s && s.prime && voiceOn()) s.prime(); } catch (_) { /* no voice */ } }); }
let on = false;
function start(tap) {
  if (on) return; on = true; if (tap) { wake(); if (wide() && canFS) full(true); } HALL.boot(0); HALL.boot(1); HALL.kick(); ears(); brain().then(() => { if (window.__superReady) return; window.__superReady = true; const q = new URLSearchParams(location.search).get('ask') || new URLSearchParams(location.search).get('q'); if (q) { history.replaceState(null, '', location.pathname); ask(q); } });
  const b = $('boot'), t0 = performance.now(), L = [() => 'Power on', () => (G ? `Notes: ${G.N.length.toLocaleString('en-US')} linked in Obsidian` : ''), () => (M && M.accounts ? `Accounts: ${Math.max(M.accounts.length, five.length)} read` : ''), () => (M && M.pc && M.pc.label ? `Trading PC: ${M.pc.label}` : ''), () => (window.__superReady ? 'Brain: awake' : '')]; b.style.opacity = 1; const seen = new Set();
  const iv = setInterval(() => { for (let i = 0; i < L.length; i++) if (!seen.has(i)) { const x = L[i](); if (x) { seen.add(i); b.textContent += (b.textContent ? '\n' : '') + '> ' + x; break; } } const t = performance.now() - t0; if (t > (calm ? 300 : 2300)) B.classList.remove('off'); if (t > 3000) { b.style.opacity = 0; clearInterval(iv); if (wide()) $('q').focus({ preventScroll: true }); } }, 240);
}
const p0 = new URLSearchParams(location.search), touch = !wide() || !canFS; if (touch) { $('gate').hidden = true; } $('gate').addEventListener('click', () => { $('gate').hidden = true; start(true); }); HALL.boot(touch ? 1 : .34); brain(); if (touch || p0.has('ask') || p0.has('q') || p0.get('wall') === '1') { $('gate').hidden = true; start(false); }
/** an answer given in another window of this browser (the desk) shown here on the wall: printed, never said twice */
function show(q, text) { const my = ++seq; hush(); $('out').hidden = false; $('q0').textContent = '> ' + q; $('from').hidden = $('acts').hidden = true; last = { q, text, r: {} }; set('speaking'); HALL.kick(); if (window.SUPERWALL) window.SUPERWALL.answered(q, { text }, true); print(text, () => { if (my === seq) set('idle'); }); }
/** say one thing and wait for the end of it (the walk through the screens): true = said (or, with the voice off, time enough to read it), false = something else began */
async function speak(text) {
  const my = ++seq; hush(); set('speaking'); $('live').textContent = text; const read = () => new Promise((r) => setTimeout(r, 1800 + text.length * 48)), s = voiceOn() && window.speechSynthesis && B.dataset.awake ? await speaker() : null; if (my !== seq) return false;
  if (s) await Promise.race([new Promise((r) => { said = s.speak(text.slice(0, 600), { onend: r, onstall: () => read().then(r), onboundary: () => HALL.word() }); }), new Promise((r) => setTimeout(r, 9000 + text.length * 110))]); else await read(); if (my !== seq) return false; set('idle'); return true;
}
window.SUPER = { speak, ask, set, start, wake, full, show, data: () => ({ M, five }), quiet: () => { seq++; hush(); set('idle'); }, status: () => ({ state, ready: !!window.__superReady, notes: G ? G.N.length : 0, lit: lit.size, vault: vault ? vault.status() : null }) };
