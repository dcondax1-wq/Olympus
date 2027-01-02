// JARVIS's small sounds for a talk (2026-12-26): made in code, nothing downloaded, each under a third of a second and quiet.
//   open   two soft notes up: the microphone is on          heard  one low tap: he has your words
//   cut    a short fall: he stopped because you spoke        bye    two notes down: the talk is over        ready  the real voice is here
// Off with his speaker switch ('jarvis.speak' off) and with "Small sounds" on the Voice page (say.js settings).
// The screen's own (SCREEN): suit, lock, light, show, aside, apart, back, notice, calm. jarvis-scenes.js plays them, never while the microphone is open.
// The workshop (2027-01-02, MADE): work (something big begins), part (a piece locks in; the notes climb, `pan` = where on the screen), done (one chord), fold, open3d, wake, online.
//   s.hum(true | false) = the low hum under a build, until it is over. Everything here goes through one limiter, and while he speaks it stays at a third.
//   import { createSounds } from './voice-sounds.js';   const s = createSounds();  s.play('open');  s.follow(window)
// follow() listens to 'jarvis:talk' { phase, why }. No sound is played while the microphone is judging his voice (listening / hearing).
import { settings, isOn, context, speaking } from './say.js';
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
/* t(hz, start, length, loudness, slides to, rise) = a soft tone; h(start, length, loudness, from hz, to hz, width) = air moving */
const t = (hz, at, len, v, to, up) => ({ hz, at, len, v, to, up }), h = (at, len, v, from, to, q) => ({ air: true, at, len, v, from, to, q }), STEP = [523.25, 587.33, 659.25, 783.99, 880, 1046.5, 1174.66, 1318.51, 1567.98];
const MADE = {
  work: () => [t(98, 0, 1.7, .42, 147, .8), t(196, .2, 1.3, .12, 294, .7), h(0, 1.5, .5, 260, 1700, .7)],
  part: (n) => { const f = STEP[n % STEP.length]; return [h(0, .05, 1.5, 5200, 3600, 1.1), t(f, .004, .5, .20), t(f * 2.76, 0, .07, .07), t(150, 0, .08, .34, 78)]; },
  done: () => [[261.63, .34], [392, .30], [587.33, .24], [783.99, .2], [1174.66, .12]].flatMap(([f, v], i) => [t(f * 1.0016, i * .018, 1.9 - i * .15, v, 0, .03), t(f / 1.0016, i * .018, 1.7 - i * .15, v * .7, 0, .03)]).concat(h(0, 1, .55, 800, 5600, .6)),
  fold: () => [h(0, .42, .8, 2600, 280, .8), t(392, 0, .36, .14, 196)], open3d: () => [h(0, .6, .7, 380, 4000, .7), t(261.63, 0, .5, .16, 523.25)],
  wake: () => [t(41.2, 0, 2.5, .7, 110, 2), t(82.4, .2, 2.3, .34, 220, 1.9), h(.1, 2.4, .7, 180, 4800, .6)], online: () => [h(0, .09, .9, 2400, 4200, .9), t(880, 0, .16, .13), t(1318.51, .03, .2, .08)],
};
export const SOUNDS = Object.keys(NOTES), SCREEN = Object.keys(LOOK), WORKSHOP = Object.keys(MADE);
export function nextSound(was, phase, why) {
  if (phase === 'starting' && was !== 'starting') return 'open';
  if (phase === 'thinking' && was === 'hearing') return 'heard';
  if (phase === 'off' && was !== 'off' && was) return why === 'quiet' || why === 'bye' || why === 'end' || why === 'tap' ? 'bye' : '';
  return '';
}
export function createSounds(opts) {
  const o = opts || {}, win = o.win || (typeof window !== 'undefined' ? window : {}), context0 = typeof o.context === 'function' ? o.context : context, on = () => isOn() && settings().sounds; let was = '', busOf = null, bus = null, air = null, n = 0, hm = null;
  /** the one way out for all of them: a limiter, and quieter while he speaks */
  const way = (ctx) => { if (busOf !== ctx) { busOf = ctx; air = null; bus = ctx.createDynamicsCompressor ? ctx.createDynamicsCompressor() : ctx.createGain(); if (bus.threshold) { bus.threshold.value = -14; bus.ratio.value = 12; bus.attack.value = 0.002; bus.release.value = 0.16; } bus.connect(ctx.destination); } return bus; }, loud = () => 0.09 * settings().vol * (speaking() ? 1 / 3 : 1);
  const breath = (ctx) => { if (!air) { air = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); const d = air.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; } return air; };
  function make(name, pan) {
    if (name === 'work') n = 0; const L = MADE[name](name === 'part' ? n++ : 0), ctx = context0(); if (!ctx || ctx.state !== 'running') return false; const t0 = ctx.currentTime + 0.01, vol = loud(), all = ctx.createGain(); let end = 0, last = all;
    if (pan && ctx.createStereoPanner) { last = ctx.createStereoPanner(); last.pan.value = Math.max(-0.8, Math.min(0.8, pan)); all.connect(last); } last.connect(way(ctx));
    for (const x of L) {
      const g = ctx.createGain(), at = t0 + x.at, up = Math.min(x.len * .9, x.up || (x.air ? x.len * .4 : .006)); let s; g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(Math.max(0.0002, vol * x.v), at + up); g.gain.exponentialRampToValueAtTime(0.0001, at + x.len); g.connect(all);
      if (x.air) { s = ctx.createBufferSource(); s.buffer = breath(ctx); s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = x.q; f.frequency.setValueAtTime(x.from, at); f.frequency.exponentialRampToValueAtTime(x.to, at + x.len); s.connect(f); f.connect(g); } else { s = ctx.createOscillator(); s.type = 'sine'; s.frequency.setValueAtTime(x.hz, at); if (x.to) s.frequency.exponentialRampToValueAtTime(x.to, at + x.len); s.connect(g); }
      s.start(at); s.stop(at + x.len + .02); end = Math.max(end, x.at + x.len);
    }
    setTimeout(() => { try { last.disconnect(); } catch (_) { /* gone */ } }, end * 1000 + 200); return true;
  }
  /** the hum under his work: two low tones a hair apart, in and out slowly */
  function hum(go) {
    try {
      if (!go) { if (!hm) return false; const { g, L, ctx } = hm; hm = null; const e = ctx.currentTime; g.gain.cancelScheduledValues(e); g.gain.setTargetAtTime(0.0001, e, .18); for (const s of L) s.stop(e + 1.2); setTimeout(() => { try { g.disconnect(); } catch (_) { /* gone */ } }, 1500); return true; }
      if (hm) { hm.g.gain.setTargetAtTime(Math.max(0.0001, loud() * .20), hm.ctx.currentTime, .25); return true; } if (!on()) return false; const ctx = context0(); if (!ctx || ctx.state !== 'running') return false;
      const g = ctx.createGain(), f = ctx.createBiquadFilter(), e = ctx.currentTime, L = [[110, 'triangle'], [110.8, 'triangle'], [164.8, 'sine']].map(([hz, type]) => { const s = ctx.createOscillator(); s.type = type; s.frequency.value = hz; s.connect(f); s.start(e); return s; }); f.type = 'lowpass'; f.frequency.value = 420; g.gain.setValueAtTime(0.0001, e); g.gain.setTargetAtTime(loud() * .20, e, .7); f.connect(g); g.connect(way(ctx)); hm = { g, L, ctx }; return true;
    } catch (_) { hm = null; return false; }
  }
  function play(name, force, pan) {
    const n = NOTES[name] || LOOK[name]; if (!(n || MADE[name]) || (!force && !on())) return false;
    try {
      if (!n) return make(name, +pan || 0);
      const ctx = context0(); if (!ctx || ctx.state !== 'running') return false;
      const t0 = ctx.currentTime + 0.01, vol = loud(), low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = 3200; low.connect(way(ctx));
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
  return { play, follow, hum };
}
export default createSounds;
