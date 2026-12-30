// BRIEF ME: the voice (night-nq-main 2026-11-27). Lazy: nq.js adds this file at idle or on the first tap, and calls window.NQ_BRIEF.toggle().
// Never autoplays: speech starts only from toggle() (a tap on the hero's button). Words = briefcore.js from the hero's model (window.NQ_HERO),
// said by JARVIS's own voice (../jarvis/say.js, the one way Olympus speaks); the sentence being read is lit in the caption under the button
// (also the way to "hear" it on a muted phone). Stops on a second tap, when the tab hides, or when the page leaves.
import { briefText } from './briefcore.js?v=2';
import * as V from '../jarvis/say.js';

const $ = (id) => document.getElementById(id);
let on = false, talk = null;

function ui(state, B) {
  const b = $('hxBrief'), cap = $('hxBriefText');
  if (b) {
    b.setAttribute('aria-pressed', state === 'on' ? 'true' : 'false');
    const l = b.querySelector('.hx-tl'); if (l) l.textContent = state === 'on' ? 'Stop' : 'Brief me';
    b.classList.toggle('on', state === 'on');
  }
  if (!cap) return;
  if (B) {
    while (cap.firstChild) cap.removeChild(cap.firstChild);
    B.parts.forEach((p, i) => { const s = document.createElement('span'); s.textContent = p + ' '; s.dataset.i = String(i); cap.appendChild(s); });
    cap.hidden = false;
  }
}
function lit(i) { const cap = $('hxBriefText'); if (!cap) return; for (const s of cap.children) s.classList.toggle('on', s.dataset.i === String(i)); }

function stop() { on = false; if (talk) talk.stop(); talk = null; ui('off'); lit(-1); }
function start() {
  const B = briefText(window.NQ_HERO || null, Date.now() / 1000);
  on = true; ui('on', B); V.unlock();
  const me = talk = V.say(B.parts, { force: true, lights: false,
    onsentence: (_, k, line) => { if (me === talk || !talk) lit(line); },
    onend: (x) => { if (me !== talk) return; on = false; talk = null; ui('off'); lit(-1); if (x.why !== 'end') { const cap = $('hxBriefText'); if (cap) cap.dataset.mute = '1'; } } });   // no voice: the words stay
}
function toggle() { if (on) stop(); else start(); }

addEventListener('visibilitychange', () => { if (document.hidden && on) stop(); });
addEventListener('pagehide', () => { if (on) stop(); });
window.NQ_BRIEF = { toggle, stop, text: () => briefText(window.NQ_HERO || null, Date.now() / 1000) };
if (window.NQ_BRIEF_ASK) { window.NQ_BRIEF_ASK = false; toggle(); }
