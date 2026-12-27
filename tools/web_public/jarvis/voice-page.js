// The Voice page (voice.html): hear and pick one of JARVIS's three voices. The drawing is the voice's own sound: each bar is 1/90 of the
// clip, its height how loud it is, its brightness how bright (s, t) or dark (m, o) the sound is. All choices go through voice-studio.js.
import { studio, PEOPLE } from './voice-studio.js';
import { createSpeaker, voiceLabel, bestVoice } from './tts.js';
import { createSounds } from './voice-sounds.js';

const $ = (id) => document.getElementById(id), V = studio(), S = createSpeaker({ studio: V }), snd = createSounds({ studio: V });
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const still = matchMedia('(prefers-reduced-motion: reduce)');
const HELLO = $('cap').textContent;
let now = V.get(), shapes = {}, playing = 0, raf = 0, prog = -1;

// ---------------------------------------------------------------- the sound, drawn
let ac = null;
async function shapeOf(id) {
  if (shapes[id]) return shapes[id];
  const b = await V.clip('demo:hello', id); if (!b) return null;
  const A = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!A) return null; ac = ac || new A(1, 1, 24000);
  const ab = await b.arrayBuffer(), buf = await new Promise((ok, bad) => { const p = ac.decodeAudioData(ab, ok, bad); if (p && p.then) p.then(ok, bad); });
  const x = buf.getChannelData(0), N = 90, n = Math.floor(x.length / N), bars = []; let top = 0;
  for (let i = 0; i < N; i++) { let e = 0, z = 0; for (let j = i * n + 1; j < (i + 1) * n; j++) { e += x[j] * x[j]; if ((x[j] < 0) !== (x[j - 1] < 0)) z++; } const l = Math.sqrt(e / n); top = Math.max(top, l); bars.push([l, Math.min(1, z / n / 0.22)]); }
  bars.forEach((r) => { r[0] = Math.pow(r[0] / (top || 1), 0.8); });
  return (shapes[id] = { bars, ms: b.dur });
}
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
function draw(cv, sh, p) {
  const dpr = Math.min(3, devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return;
  if (cv.width !== Math.round(w * dpr)) cv.width = Math.round(w * dpr); if (cv.height !== Math.round(h * dpr)) cv.height = Math.round(h * dpr);
  const g = cv.getContext('2d'), big = h > 60, bars = sh ? sh.bars : [], N = big ? bars.length : 30, k = bars.length / N, on = rgb(css('--acc')), off = rgb(css('--rest'));
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
  const step = w / N, bw = Math.max(1.5, step * 0.56), mid = h / 2;
  for (let i = 0; i < N; i++) {
    const b = bars[Math.floor(i * k)]; if (!b) continue;
    const at = (i + 0.5) / N, past = p < 0 ? 1 : at <= p ? 1 : 0, near = p >= 0 ? Math.exp(-Math.pow((at - p) * 26, 2)) : 0;
    const v = Math.max(bw / 2, b[0] * (h / 2 - 6) * (1 + near * 0.12)), c = past ? on : off, a = big ? 0.5 + 0.5 * b[1] + near * 0.3 : 0.9;
    g.fillStyle = `rgba(${c[0]},${c[1]},${c[2]},${Math.min(1, a)})`; const x = i * step + (step - bw) / 2;
    g.beginPath(); if (g.roundRect) g.roundRect(x, mid - v, bw, v * 2, bw / 2); else g.rect(x, mid - v, bw, v * 2); g.fill();
  }
}
const paint = () => { draw($('wave'), shapes[now.person], prog); document.querySelectorAll('#pick button').forEach((b) => draw(b.firstChild, shapes[b.dataset.id], -1)); };

// ---------------------------------------------------------------- hear it
function caption(text) { const c = $('cap'); c.textContent = ''; text.split(' ').forEach((w, i) => { if (i) c.append(' '); c.append(el('span', 'on', w)); }); }
function light(p) { const s = $('cap').children, n = $('cap').textContent.length || 1; let at = 0; for (const x of s) { x.className = p < 0 || at / n <= p + 0.02 ? 'on' : ''; at += x.textContent.length + 1; } }
function button() { $('playT').textContent = playing ? 'Stop' : 'Hear ' + PEOPLE[now.person].name; $('playI').setAttribute('d', playing ? 'M7 7h10v10H7z' : 'M8 5v14l11-7z'); }
function rest() { playing = 0; prog = -1; cancelAnimationFrame(raf); light(-1); button(); paint(); }
async function hear() {
  if (playing) { V.player.stop(); rest(); return; }
  S.cancel(); const my = playing = Date.now(), b0 = await V.clip('demo:hello'); if (my !== playing) return;
  if (!b0) { rest(); $('realT').textContent = 'No signal: the sample could not load. Try again when you are online.'; return; }
  const b = await V.shape(b0); if (my !== playing) return;
  caption(HELLO); button();
  const run = () => { if (my !== playing) return; const a = V.player.element(); prog = a && a.duration > 0 && isFinite(a.duration) ? a.currentTime / a.duration : 0; light(prog); if (!still.matches) draw($('wave'), shapes[now.person], prog); raf = requestAnimationFrame(run); };
  raf = requestAnimationFrame(run);
  try { await V.player.play(b); } catch (_) { if (my === playing) $('realT').textContent = 'The phone kept the sound back. Tap once more.'; }
  if (my === playing) rest();
}
$('play').addEventListener('click', hear);

// ---------------------------------------------------------------- the choices
function radios(box, list, val, pick) {
  box.textContent = '';
  list.forEach(([v, t]) => { const b = el('button', '', t); b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.v = v; b.addEventListener('click', () => pick(v)); box.append(b); }); mark(box, val);
  box.addEventListener('keydown', (e) => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); const l = [...box.children], i = (l.indexOf(document.activeElement) + d + l.length) % l.length; l[i].focus(); l[i].click(); });
}
function mark(box, val) { [...box.children].forEach((b) => { const on = b.dataset.v === String(val); b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; }); }
const save = (p) => { now = V.set(p); show(); };
radios($('pick'), Object.keys(PEOPLE).map((id) => [id, '']), now.person, (id) => { const same = id === now.person; if (playing) { V.player.stop(); rest(); } if (!same) save({ person: id }); shapeOf(id).then(paint).catch(() => null); hear(); });
[...$('pick').children].forEach((b) => { const p = PEOPLE[b.dataset.v]; b.dataset.id = p.id; b.append(el('canvas'), document.createTextNode(p.name), el('small', '', p.id === 'george' ? 'UK man' : p.gender === 'm' ? 'US man' : 'US woman')); });
radios($('night'), [['auto', 'Auto'], ['on', 'On'], ['off', 'Off']], now.night, (v) => save({ night: v }));
radios($('speed'), [['0.88', 'Slow'], ['1', 'Normal'], ['1.12', 'Fast']], now.speed, (v) => save({ speed: +v }));
$('snd').addEventListener('change', () => { save({ sounds: $('snd').checked }); if ($('snd').checked) snd.play('open', true); });
$('opn').addEventListener('change', () => save({ opener: $('opn').checked }));
$('read').addEventListener('change', () => { try { localStorage.setItem('jarvis.speak', $('read').checked ? 'on' : 'off'); } catch (_) { /* this visit only */ } });

function status() {
  const s = V.state(), p = PEOPLE[now.person], t = $('realT'), busy = s.state === 'loading'; t.dataset.bad = '0';
  const list = (() => { try { return speechSynthesis.getVoices(); } catch (_) { return []; } })(), v = bestVoice(list, S.voice() ? S.voice().name : ''), ph = v ? voiceLabel(v).split(' · ').slice(0, 2).join(', ') : '';
  $('bar').hidden = !busy || s.had; $('barI').style.transform = `scaleX(${(s.pct || 0) / 100})`; $('get').hidden = busy || s.state === 'ready' || (s.had && s.real && s.state !== 'failed');
  t.textContent = '';
  const f = V.lastFirst(), fast = f && f.ms < 20000 ? ` Last answer: first word after ${(f.ms / 1000).toFixed(1)} s.` : '';
  if (s.state === 'ready') t.append(el('b', '', p.name + ' is on this phone.'), ' He makes every word here, nothing is sent.'.replace('He', p.gender === 'f' ? 'She' : 'He') + (s.rtf > 1.1 ? ' Long answers use the phone\'s voice: this phone makes sound slower than it is spoken.' : '') + fast);
  else if (busy) t.append(s.had ? 'Loading ' + p.name + ' from this phone…' : `Getting the real voice: ${s.pct || 0}%. Keep this page open.`);
  else if (s.state === 'failed' || s.state === 'unsupported') { t.dataset.bad = '1'; t.append('The real voice could not start here. The phone\'s own voice answers. ' + (navigator.onLine === false ? 'You are offline.' : /429|50\d/.test(s.error) ? 'The free download site is busy. Try again in an hour.' : 'Try again on Wi-Fi.')); }
  else t.append('The sample is the real ' + p.name + '. Answers ' + (ph ? `use the phone's closest voice (${ph})` : 'use the phone\'s own voice') + ' until you get the real one: about 117 MB, once, free. Use Wi-Fi.' + fast);
  $('get').textContent = s.state === 'failed' ? 'Try again' : 'Get the real voice';
}
$('get').addEventListener('click', () => { V.download(status).then((ok) => { if (ok) snd.play('ready'); status(); }); status(); });
V.onprogress(status);

function show() {
  const p = PEOPLE[now.person]; $('who').textContent = p.name; $('line').textContent = p.line;
  mark($('pick'), now.person); mark($('night'), now.night); mark($('speed'), [0.88, 1, 1.12].reduce((a, b) => (Math.abs(b - now.speed) < Math.abs(a - now.speed) ? b : a)));
  $('nightS').textContent = now.night === 'auto' ? 'Soft, 10 PM to 7 AM' : now.night === 'on' ? 'A whisper, all day' : 'Always the normal voice';
  $('snd').checked = now.sounds; $('opn').checked = now.opener; try { $('read').checked = localStorage.getItem('jarvis.speak') !== 'off'; } catch (_) { $('read').checked = true; }
  if (!playing) button(); status(); paint();
}
$('try').addEventListener('submit', (e) => {
  e.preventDefault(); $('txt').blur(); if (playing) { V.player.stop(); rest(); } const t = $('txt').value.trim(); if (!t) return;
  $('tryS').textContent = 'He says: ' + V.prosody.prepare(t);
  S.speak(t, { onstart: status, onend: status });
});
addEventListener('jarvis:voice', () => { now = V.get(); show(); }); addEventListener('resize', paint); addEventListener('pagehide', () => { V.player.stop(); S.cancel(); });
new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
try { speechSynthesis.addEventListener('voiceschanged', status); } catch (_) { /* no voices here */ }
caption(HELLO); show();
Promise.all(Object.keys(PEOPLE).sort((a) => (a === now.person ? -1 : 1)).map((id) => shapeOf(id).then(paint, () => null)));
window.__voice = { V, S, status };
