// JARVIS at night (2026-12-26): a real whisper, made from the voice itself. A whisper is speech whose vocal cords are silent: the mouth's
// shape stays, the hum becomes breath. So each 20 ms of a finished clip is split into the mouth's filter (linear prediction) and the hum;
// the hum is swapped, wholly or in part, for noise of the same loudness, and the filter is put back. Pure numbers in, numbers out: no DOM,
// no network, no imports. About 40 ms of work for a 5 s clip on a laptop core.
//
//   import { whisper, voicing } from './voice-whisper.js';
//   whisper(pcm Float32 [-1,1], rate, { breath: 0..1, gain }) -> Float32Array     breath 1 = a full whisper, .45 = a soft night voice
//   voicing(pcm, rate) -> 0..1   how much of it hums (the check that a whisper really is one)
// iPhone Safari 16: plain ES2020.

const ORDER = 24;
function lpc(x, at, n, win, a, r, tmp) {                    // Levinson-Durbin on one windowed frame -> a[1..ORDER], the error's energy
  const buf = tmp;
  for (let i = 0; i < n; i++) buf[i] = (x[at + i] || 0) * win[i];
  for (let k = 0; k <= ORDER; k++) { let s = 0; for (let i = k; i < n; i++) s += buf[i] * buf[i - k]; r[k] = s; }
  a.fill(0); a[0] = 1;
  if (r[0] < 1e-7) return 0;
  let e = r[0] * 1.0001;
  for (let i = 1; i <= ORDER; i++) {
    let acc = r[i]; for (let j = 1; j < i; j++) acc += a[j] * r[i - j];
    const k = -acc / e;
    for (let j = 1; j <= i >> 1; j++) { const u = a[j], v = a[i - j]; a[j] = u + k * v; if (j !== i - j) a[i - j] = v + k * u; }
    a[i] = k; e *= 1 - k * k;
    if (!(e > 0)) return 0;
  }
  return e;
}
export function whisper(pcm, rate, opts) {
  const o = opts || {}, breath = Math.max(0, Math.min(1, o.breath === undefined ? 1 : +o.breath || 0)), gain = o.gain === undefined ? 0.5 : +o.gain;
  const N = pcm.length, out = new Float32Array(N);
  if (!breath) { for (let i = 0; i < N; i++) out[i] = pcm[i] * gain; return out; }
  const n = Math.round(rate * 0.02) & ~1, hop = n >> 1, win = new Float32Array(n), a = new Float32Array(ORDER + 1), r = new Float64Array(ORDER + 1), tmp = new Float32Array(n);
  for (let i = 0; i < n; i++) win[i] = Math.sin(Math.PI * (i + 0.5) / n);          // sine in, sine out: the overlaps add up to one
  let seed = 22222; const rnd = () => { seed = (Math.imul(seed, 1103515245) + 12345) | 0; return seed / 2147483648; };
  const synth = new Float32Array(n + ORDER), wet = new Float32Array(N + n);
  for (let at = -hop; at < N; at += hop) {
    const e = lpc(pcm, at, n, win, a, r, tmp);
    if (!e) continue;
    for (let k = 1, w = 0.994; k <= ORDER; k++, w *= 0.994) a[k] *= w;             // a hair wider formants: no ringing
    const g = Math.sqrt(e / n) * 1.6;
    let pw = 0;
    for (let i = 0; i < n; i++) { let s = rnd() * g; for (let k = 1; k <= ORDER; k++) s -= a[k] * synth[ORDER + i - k]; synth[ORDER + i] = s; pw += s * s; }
    const fit = Math.min(6, Math.sqrt(r[0] / Math.max(1e-9, pw)));                 // as loud as the frame it replaces
    for (let i = 0; i < n; i++) if (at + i >= 0) wet[at + i] += synth[ORDER + i] * fit * win[i];
    synth.copyWithin(0, n); synth.fill(0, ORDER);
  }
  // breath lives above the hum: the deep part of the noise goes (a one-pole high pass at 300 Hz)
  const c = Math.exp(-2 * Math.PI * 300 / rate), dry = 1 - breath; let lp = 0, peak = 0;
  for (let i = 0; i < N; i++) { lp = wet[i] * (1 - c) + lp * c; const y = pcm[i] * dry + (wet[i] - lp) * breath; out[i] = y; if (y > peak) peak = y; else if (-y > peak) peak = -y; }
  const k = gain * Math.min(1, 0.95 / Math.max(peak, 1e-6));
  for (let i = 0; i < N; i++) out[i] *= k;
  return out;
}
export function voicing(pcm, rate) {
  const n = Math.round(rate * 0.04), lo = Math.floor(rate / 300), hi = Math.ceil(rate / 70); let sum = 0, cnt = 0;
  for (let at = 0; at + n + hi < pcm.length; at += n) {
    let e = 0; for (let i = 0; i < n; i++) e += pcm[at + i] * pcm[at + i];
    if (e / n < 2e-5) continue;
    let best = 0;
    for (let L = lo; L <= hi; L += 2) { let s = 0, e2 = 0; for (let i = 0; i < n; i++) { const y = pcm[at + i + L]; s += pcm[at + i] * y; e2 += y * y; } const v = s / Math.sqrt(e * e2 + 1e-12); if (v > best) best = v; }
    sum += best * e; cnt += e;
  }
  return cnt ? sum / cnt : 0;
}
export default whisper;
