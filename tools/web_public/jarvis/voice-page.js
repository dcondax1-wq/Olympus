// The Voice page (voice.html): hear JARVIS's four voices and pick one, his speed, the microphone and the speaker. say.js keeps the choice for every page.
import * as V from './say.js';
import { createMic, inputs } from './voice-engines.js';
import { loud } from './say-dsp.js';

const $ = (id) => document.getElementById(id), el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
const HELLO = 'Good evening. All systems are running, and nothing needs you right now.';          // tools/voice_lines.py made this one in all four voices: it plays at once
const NO = 'His voice is still on its way to this device. Try again in a moment.';

/* ---- the four voices */
const rows = Object.entries(V.VOICES).map(([id, v]) => {
  const row = el('div', 'one'), pick = el('button', 'who'), play = el('button', 'second', 'Play'), t = el('span'); pick.type = play.type = 'button';
  t.append(el('b', '', v.name), el('small', '', v.about)); pick.append(el('i'), t); pick.setAttribute('role', 'radio'); play.setAttribute('aria-label', `Play ${v.name}`);
  pick.addEventListener('click', () => { V.set({ voice: id }); paint(); hear(); }); play.addEventListener('click', () => { if (row.dataset.on) V.stop(); else hear(); });
  function hear() { V.unlock(); V.say(HELLO, { voice: id, force: true, quiet: true, lights: false, onstart() { row.dataset.on = '1'; play.textContent = 'Stop'; }, onend(r) { delete row.dataset.on; play.textContent = 'Play'; if (r.why === 'silent' || r.why === 'blocked') $('load').textContent = NO; } }); }
  row.append(pick, play); $('pick').append(row); return { id, pick };
});
$('pick').addEventListener('keydown', (e) => { const by = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], i = rows.findIndex((r) => r.pick === document.activeElement); if (!by || i < 0) return; e.preventDefault(); const r = rows[(i + by + rows.length) % rows.length]; r.pick.focus(); V.set({ voice: r.id }); paint(); });
function paint() {
  const s = V.settings(); for (const r of rows) { const on = r.id === s.voice; r.pick.setAttribute('aria-checked', on); r.pick.tabIndex = on ? 0 : -1; }
  $('speed').value = s.speed; const p = Math.round(s.speed * 100); $('speedT').textContent = p === 100 ? 'Normal' : `${p}%`; $('speed').setAttribute('aria-valuetext', $('speedT').textContent); $('snd').checked = s.sounds; $('read').checked = V.isOn();
}
const news = () => { const p = V.progress(); $('load').textContent = p.line || (p.big ? 'His best voice is on this device.' : p.small ? (p.slow ? 'This device is a little slow, so he uses his quick voice.' : 'His quick voice is on this device.') : ''); $('fullR').hidden = !p.ask; $('fullS').textContent = p.ask; };
$('full').addEventListener('click', () => V.fullVoice(true)); addEventListener('jarvis:voice-load', news); addEventListener('jarvis:say', paint);
$('speed').addEventListener('input', () => V.set({ speed: +$('speed').value })); $('snd').addEventListener('change', () => V.set({ sounds: $('snd').checked }));
$('read').addEventListener('change', () => V.turn($('read').checked));
$('try').addEventListener('submit', (e) => { e.preventDefault(); const t = $('txt').value.trim(); if (!t) return; V.unlock(); $('tryS').textContent = ''; V.say(t, { force: true, quiet: true, lights: false, private: true, onstart() { const p = V.stats(); $('tryS').textContent = `He started after ${(p.first / 1000).toFixed(1)} seconds${p.used ? `, in his ${p.used === 'big' ? 'best' : 'quick'} voice` : ''}.`; }, onend: (r) => { if (r.why === 'silent' || r.why === 'blocked') $('tryS').textContent = NO; } }); });

/* ---- the microphone and the speaker: a name only shows after he allowed the microphone once, that is the browser's rule */
const fill = (box, list, first, now) => { box.replaceChildren(new Option(first, ''), ...list.map((d, i) => new Option(d.label || `Number ${i + 1}`, d.deviceId))); box.value = [...box.options].some((o) => o.value === now) ? now : ''; };
async function lists() { const s = V.settings(), outs = await V.outputs(); fill($('mic'), await inputs(), 'The one this device picks', s.mic); fill($('out'), outs, 'The one this device picks', s.out); $('outR').hidden = !outs.length; $('outS').textContent = outs.length ? '' : 'Headphones: connect them to the device, his voice follows them.'; }
$('mic').addEventListener('change', () => { V.set({ mic: $('mic').value }); if (ear) test(); }); $('out').addEventListener('change', () => V.set({ out: $('out').value }));
let ear = null, best = 0, clock = 0; const line = (t) => { $('micS').textContent = t; }, bar = (v) => { $('meter').style.transform = `scaleX(${v.toFixed(3)})`; };
function quiet(t) { clearTimeout(clock); if (ear) ear.close(); ear = null; bar(0); $('test').textContent = 'Test it'; if (t !== undefined) line(t); }
async function test() {
  quiet(''); const me = ear = createMic(); let v = 0, name = ''; best = 0; $('test').textContent = 'Stop'; const heardOf = (e) => { name = e.detail.name; }; addEventListener('jarvis:mic', heardOf, { once: true });
  try {
    await me.open(V.context(), { lost: () => quiet('That microphone went away.'), sound(x) { if (ear !== me) return; const n = loud(x); v += (n - v) * (n > v ? 0.6 : 0.2); best = Math.max(best, n); bar(v); } });
    if (ear !== me) { me.close(); return; } line(`Say something. Listening with ${name || 'the microphone of this device'}.`); lists();
    clock = setTimeout(() => quiet(best > 0.25 ? 'I hear you well.' : 'I hear nothing on this one. Pick another, or check that it is not muted.'), 6000);
  } catch (e) { if (ear === me) quiet(/NotAllowed|Security/.test(e && e.name) ? 'The microphone is blocked. Allow it for this site in the settings of the phone or the browser.' : 'I do not find a microphone here.'); }
}
$('test').addEventListener('click', () => { V.unlock(); if (ear) quiet(best > 0.25 ? 'I hear you well.' : ''); else test(); });
document.addEventListener('visibilitychange', () => { if (document.hidden) quiet(); }); addEventListener('pagehide', () => { quiet(); V.stop(); });
try { navigator.mediaDevices.addEventListener('devicechange', lists); } catch (e) { /* no list of devices here */ }
paint(); news(); lists(); V.ready();
