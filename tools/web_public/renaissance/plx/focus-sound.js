/* FOCUS sounds (w26 p-focus): WebAudio only, made on the phone by focus-core.js loop(). Loaded after a tap, never plays by itself. */
import { loop } from './focus-core.js?v=1';
let ctx = null, gain = null, src = null, now = '', vol = .5; const bufs = {};
/** call inside a tap: iPhones only open the sound then */
export function unlock() {
  try {
    if (!ctx) { const K = window.AudioContext || window.webkitAudioContext; if (!K) return false; ctx = new K(); gain = ctx.createGain(); gain.gain.value = 0; gain.connect(ctx.destination); }
    if (ctx.state !== 'running') ctx.resume().catch(() => {});
    return true;
  } catch (e) { return false; }
}
export const playing = () => (src && ctx && ctx.state === 'running' ? now : '');
const ramp = (v, s) => { const t = ctx.currentTime; gain.gain.cancelScheduledValues(t); gain.gain.setValueAtTime(gain.gain.value, t); gain.gain.linearRampToValueAtTime(v, t + s); };
const level = () => vol * vol * .8;
export function play(kind) {
  if (!kind) { stop(); return true; }
  if (!unlock()) return false;
  if (now === kind && src) { ramp(level(), .4); return true; }
  if (!bufs[kind]) { const rate = 22050, d = loop(kind, rate, 12); bufs[kind] = ctx.createBuffer(1, d.length, rate); bufs[kind].getChannelData(0).set(d); }
  if (src) { try { src.stop(); } catch (e) { /* ended */ } src.disconnect(); }
  src = ctx.createBufferSource(); src.buffer = bufs[kind]; src.loop = true; src.connect(gain); src.start(); now = kind;
  gain.gain.cancelScheduledValues(ctx.currentTime); gain.gain.setValueAtTime(0, ctx.currentTime); ramp(level(), 1.2);
  return true;
}
export function stop() {
  if (!src) return; const s = src; src = null; now = ''; ramp(0, .5);
  setTimeout(() => { try { s.stop(); } catch (e) { /* ended */ } s.disconnect(); }, 600);
}
export function volume(v) { vol = Math.min(1, Math.max(0, v)); if (src) ramp(level(), .1); }
/** three soft notes, only when a tap has opened the sound before */
export function chime() {
  if (!ctx || ctx.state !== 'running') return false;
  [392, 523.25, 659.25].forEach((hz, i) => {
    const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + i * .32; o.type = 'sine'; o.frequency.value = hz;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.16, t + .03); g.gain.exponentialRampToValueAtTime(.0008, t + 2.4); o.connect(g); g.connect(ctx.destination); o.start(t); o.stop(t + 2.5);
  });
  return true;
}
