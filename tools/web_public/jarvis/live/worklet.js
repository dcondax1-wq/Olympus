/* THE SOUND THREAD of the live talk: his microphone down to 16 kHz in 40 ms pieces, JARVIS's 24 kHz up to what the phone plays. Loaded with audioWorklet.addModule; also imported by the node test.
 *   'jarvis-mic'  -> port { pcm: Int16Array(640), rms }          'jarvis-out'  <- port { pcm } | { clear: 1 }   -> { left (ms), level } about 20 times a second, { drained: 1 } when it ran empty */
const HALF = 12, PH = 128;                                               // taps on each side, steps between two of them
/** a windowed-sinc resampler that remembers where it was, so pieces join without a click */
export class Resampler {
  constructor(from, to) { this.step = from / to; const k = Math.max(1, this.step); this.w = Math.ceil(HALF * k); const c = 0.94 / k, n = this.w * PH; this.t = new Float32Array(n + 2); for (let i = 0; i <= n; i++) { const x = i / PH, a = Math.PI * x * c; this.t[i] = (x === 0 ? 1 : Math.sin(a) / a) * c * (0.5 + 0.5 * Math.cos(Math.PI * x / this.w)); } this.reset(); }
  reset() { this.b = new Float32Array(this.w); this.p = this.w; }
  push(x) {
    const b = new Float32Array(this.b.length + x.length); b.set(this.b); b.set(x, this.b.length); const out = [], w = this.w; let p = this.p;
    for (; p + w < b.length; p += this.step) { const i = Math.floor(p), f = p - i; let s = 0; for (let k = 1 - w; k <= w; k++) { const d = Math.abs(k - f) * PH, j = d | 0; if (j < w * PH) s += b[i + k] * (this.t[j] + (this.t[j + 1] - this.t[j]) * (d - j)); } out.push(s); }
    const cut = Math.max(0, Math.floor(p) - w); this.b = b.slice(cut); this.p = p - cut; return Float32Array.from(out);
  }
}
/** a queue of sound: starts after a short head start, fades in 5 ms when it has to stop at once */
export class Queue {
  constructor(rate) { this.rate = rate; this.l = []; this.n = 0; this.i = 0; this.on = false; this.fade = 0; this.since = 0; this.last = 0; this.held = false; }
  /** he talks over JARVIS: silence at once (5 ms), everything is kept; hold(false) goes on at the same place */
  hold(on) { if (on && !this.held && this.on) { this.tail = this.last; this.fade = this.f0 = Math.round(this.rate * 0.005); } this.held = !!on; }
  push(f) { if (!f.length) return; this.l.push(f); if (!this.n) this.since = 0; this.n += f.length; }
  clear() { this.held = false; this.tail = this.on ? this.last : 0; this.l = []; this.n = this.i = 0; this.on = false; this.fade = this.tail ? Math.round(this.rate * 0.005) : 0; this.f0 = this.fade; }
  get left() { return (this.n / this.rate) * 1000; }
  /** -> true when it ran empty in this block */
  fill(o) {
    let k = 0; for (; k < o.length && this.fade > 0; k++) { o[k] = this.tail * (this.fade-- / this.f0); }
    if (this.held) return false;
    if (!this.on) { if (!this.n) return false; this.since += o.length; if (this.left < 80 && this.since < this.rate * 0.12) return false; this.on = true; }
    for (; k < o.length && this.n > 0; k++) { const h = this.l[0]; o[k] = this.last = h[this.i++]; this.n--; if (this.i >= h.length) { this.l.shift(); this.i = 0; } }
    if (this.n > 0) return false; this.on = false; this.last = 0; return true;
  }
}
if (typeof registerProcessor === 'function') {
  registerProcessor('jarvis-mic', class extends AudioWorkletProcessor {
    constructor() { super(); this.r = new Resampler(sampleRate, 16000); this.o = new Int16Array(640); this.k = 0; this.s = 0; this.port.onmessage = (e) => { if (e.data.stop) this.dead = true; }; }
    process(input) {
      const c = input[0]; if (this.dead) return false; if (!c || !c.length) return true; let x = c[0]; if (c.length > 1) { x = new Float32Array(c[0].length); for (let i = 0; i < x.length; i++) x[i] = (c[0][i] + c[1][i]) / 2; }
      for (const v of this.r.push(x)) { const y = Math.max(-1, Math.min(1, v)); this.s += y * y; this.o[this.k++] = Math.round(y * 32767); if (this.k === 640) { const pcm = this.o; this.port.postMessage({ pcm, rms: Math.sqrt(this.s / 640) }, [pcm.buffer]); this.o = new Int16Array(640); this.k = this.s = 0; } }
      return true;
    }
  });
  registerProcessor('jarvis-out', class extends AudioWorkletProcessor {
    constructor() { super(); this.r = new Resampler(24000, sampleRate); this.q = new Queue(sampleRate); this.k = 0; this.port.onmessage = (e) => { const d = e.data; if (d.stop) this.dead = true; if (d.clear) { this.q.clear(); this.r.reset(); } if (d.hold != null) this.q.hold(d.hold); if (d.pcm) { const f = new Float32Array(d.pcm.length); for (let i = 0; i < f.length; i++) f[i] = d.pcm[i] / 32768; this.q.push(this.r.push(f)); } }; }
    process(_, output) {
      if (this.dead) return false; const o = output[0], a = o[0]; a.fill(0); const dry = this.q.fill(a); for (let i = 1; i < o.length; i++) o[i].set(a); let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * a[i]; this.v = Math.max((this.v || 0) * 0.9, Math.sqrt(s / a.length));
      if (dry) this.port.postMessage({ drained: 1 }); if (this.q.on && !this.q.held || this.v > 0.001) { if (++this.k % 18 === 0) this.port.postMessage({ left: this.q.left, level: this.v }); } return true;
    }
  });
}
