// JARVIS's small sounds for a talk (2026-12-26): made in code, nothing downloaded, each under a third of a second and quiet.
//   open   two soft notes up: the microphone is on          heard  one low tap: he has your words
//   cut    a short fall: he stopped because you spoke        bye    two notes down: the talk is over        ready  the real voice is here
// Off with his speaker switch ('jarvis.speak' off) and with "Small sounds" on the Voice page (say.js settings).
// The screen's own (SCREEN): suit, lock, light, show, aside, apart, back, notice, calm. jarvis-scenes.js plays them, never while the microphone is open.
//   import { createSounds } from './voice-sounds.js';   const s = createSounds();  s.play('open');  s.follow(window)
// follow() listens to 'jarvis:talk' { phase, why }. No sound is played while the microphone is judging his voice (listening / hearing).
import { settings, isOn, context } from './say.js';
const NOTES = {                                             // [hz, start s, length s, loudness]
  open: [[587.3, 0, .11, .5], [880, .085, .17, .6]],
  heard: [[392, 0, .07, .45], [784, 0, .05, .12]],
  cut: [[659.3, 0, .06, .4], [440, .045, .09, .35]],
  bye: [[784, 0, .12, .5], [523.3, .1, .22, .5]],
  ready: [[523.3, 0, .16, .4], [659.3, .09, .16, .4], [987.8, .18, .3, .45]],
};
/* what the screen does (2026-12-31): quieter still. A third number after the loudness = the note slides there */
const LOOK = {
  suit: [[55, 0, 2.3, .55, 110], [82.5, .3, 2.0, .3, 165], [220, 1.5, .85, .10, 440]], lock: [[1760, 0, .035, .10], [523.3, 0, .03, .16]], light: [[261.6, 0, .9, .5], [392, .02, .9, .36], [784, .06, .8, .24], [1174.7, .10, .7, .12]],
  show: [[659.3, 0, .10, .22], [1318.5, .04, .16, .12]], aside: [[587.3, 0, .12, .2, 330]], apart: [[392, 0, .16, .26, 587.3], [880, .10, .18, .14]], back: [[587.3, 0, .16, .24, 392]], notice: [[698.5, 0, .16, .3], [932.3, .12, .24, .22]], calm: [[523.3, 0, .5, .18, 392]],
};
export const SOUNDS = Object.keys(NOTES), SCREEN = Object.keys(LOOK);
export function nextSound(was, phase, why) {
  if (phase === 'starting' && was !== 'starting') return 'open';
  if (phase === 'thinking' && was === 'hearing') return 'heard';
  if (phase === 'off' && was !== 'off' && was) return why === 'quiet' || why === 'bye' || why === 'end' || why === 'tap' ? 'bye' : '';
  return '';
}
export function createSounds(opts) {
  const o = opts || {}, win = o.win || (typeof window !== 'undefined' ? window : {}), on = () => isOn() && settings().sounds; let was = '';
  function play(name, force, pan) {
    const n = NOTES[name] || LOOK[name]; if (!n || (!force && !on())) return false;
    try {
      const ctx = context(); if (!ctx || ctx.state !== 'running') return false;
      const t0 = ctx.currentTime + 0.01, vol = 0.09 * settings().vol, low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = 3200; low.connect(ctx.destination);
      let end = 0;
      n.forEach(([hz, at, len, v, to]) => [[1, 1], [2.005, .16]].forEach(([k, a]) => {              // a soft tone with one faint overtone
        const s = ctx.createOscillator(), g = ctx.createGain(), t = t0 + at; s.type = 'sine'; s.frequency.setValueAtTime(hz * k, t); if (to) s.frequency.exponentialRampToValueAtTime(to * k, t + len);
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol * v * a, t + Math.max(0.012, len > 1 ? len * .5 : 0)); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
        s.connect(g); g.connect(low); s.start(t); s.stop(t + len + 0.02); end = Math.max(end, at + len);
      }));
      setTimeout(() => { try { low.disconnect(); } catch (_) { /* gone */ } }, end * 1000 + 200); return true;
    } catch (_) { return false; }
  }
  function follow(target) {
    const f = (e) => { const d = (e && e.detail) || {}, s = nextSound(was, d.phase, d.why); was = d.phase; if (s) play(s); };
    (target || win).addEventListener('jarvis:talk', f); return () => (target || win).removeEventListener('jarvis:talk', f);
  }
  return { play, follow };
}
export default createSounds;
