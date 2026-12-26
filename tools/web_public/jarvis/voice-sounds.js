// JARVIS's small sounds for a talk (2026-12-26): made in code, nothing downloaded, each under a third of a second and quiet.
//   open   two soft notes up: the microphone is on          heard  one low tap: he has your words
//   cut    a short fall: he stopped because you spoke        bye    two notes down: the talk is over        ready  the real voice is here
// Off with his speaker switch ('jarvis.speak' off), with "Small sounds" on the Voice page, and half as loud at night.
//   import { createSounds } from './voice-sounds.js';   const s = createSounds({ studio });  s.play('open');  s.follow(window)
// follow() listens to 'jarvis:talk' { phase, why }. No sound is played while the microphone is judging his voice (listening / hearing).
const NOTES = {                                             // [hz, start s, length s, loudness]
  open: [[587.3, 0, .11, .5], [880, .085, .17, .6]],
  heard: [[392, 0, .07, .45], [784, 0, .05, .12]],
  cut: [[659.3, 0, .06, .4], [440, .045, .09, .35]],
  bye: [[784, 0, .12, .5], [523.3, .1, .22, .5]],
  ready: [[523.3, 0, .16, .4], [659.3, .09, .16, .4], [987.8, .18, .3, .45]],
};
export const SOUNDS = Object.keys(NOTES);
export function nextSound(was, phase, why) {
  if (phase === 'starting' && was !== 'starting') return 'open';
  if (phase === 'thinking' && was === 'hearing') return 'heard';
  if (phase === 'off' && was !== 'off' && was) return why === 'quiet' || why === 'bye' || why === 'end' || why === 'tap' ? 'bye' : '';
  return '';
}
export function createSounds(opts) {
  const o = opts || {}, win = o.win || (typeof window !== 'undefined' ? window : {}), A = o.AudioContext || win.AudioContext || win.webkitAudioContext;
  let ctx = null, was = '';
  const on = () => { try { if (win.localStorage.getItem('jarvis.speak') === 'off') return false; } catch (_) { /* no storage */ } return !o.studio || o.studio.get().sounds; };
  function play(name, force) {
    const n = NOTES[name]; if (!n || !A || (!force && !on())) return false;
    try {
      if (!ctx || ctx.state === 'closed') ctx = new A(); if (ctx.state !== 'running') { const p = ctx.resume(); if (p && p.catch) p.catch(() => null); }
      const t0 = ctx.currentTime + 0.01, vol = 0.09 * (o.studio && o.studio.quiet() ? 0.45 : 1), low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = 3200; low.connect(ctx.destination);
      let end = 0;
      n.forEach(([hz, at, len, v]) => [[1, 1], [2.005, .16]].forEach(([k, a]) => {              // a soft tone with one faint overtone
        const s = ctx.createOscillator(), g = ctx.createGain(), t = t0 + at; s.type = 'sine'; s.frequency.value = hz * k;
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol * v * a, t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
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
