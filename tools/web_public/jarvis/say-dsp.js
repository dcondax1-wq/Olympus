// The sound arithmetic behind say.js: no DOM, no network, so Node can test it. Every function works on pieces (Float32Array) as they arrive.
const RATE = 24000;

/** silence cut at both ends: a person leaves a breath, a model leaves half a second. push(piece) -> piece; end(gap seconds) -> the last bit */
export function trimmer(keep = 0.03, level = 0.006) {
  const pad = Math.round(keep * RATE); let begun = false, held = [];
  const join = (l) => { const o = new Float32Array(l.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of l) { o.set(x, i); i += x.length; } return o; };
  return {
    push(p) {
      let a = 0, b = p.length; while (a < b && Math.abs(p[a]) < level) a++;
      if (a === b) { if (begun) held.push(p); return new Float32Array(0); }
      while (b > a && Math.abs(p[b - 1]) < level) b--;
      const from = begun ? 0 : Math.max(0, a - pad), out = join(held.concat([p.subarray(from, b)]));
      if (!begun) for (let i = 0, n = Math.min(120, out.length); i < n; i++) out[i] *= i / n;
      begun = true; held = b < p.length ? [p.slice(b)] : []; return out;
    },
    end(gap = 0.3) {
      const n = Math.round(gap * RATE), out = new Float32Array(n), h = join(held), m = Math.min(n, h.length); held = [];
      for (let i = 0; i < m; i++) out[i] = h[i] * (1 - i / m); return begun ? out : new Float32Array(0);
    },
  };
}

/** faster or slower with the same pitch (WSOLA: 20 ms steps, each new step laid where the wave fits best) */
export function stretcher(speed) {
  if (Math.abs(speed - 1) < 0.005) return { push: (p) => p, end: () => new Float32Array(0) };
  const H = 480, S = 240, win = Float32Array.from({ length: H }, (_, i) => 0.5 - 0.5 * Math.cos(Math.PI * (i + 0.5) / H));
  let buf = new Float32Array(0), base = 0, k = 0, last = -1;               // buf[0] is input sample `base`; last = where the previous step was taken
  const at = (i) => buf[i - base];
  function run(final) {
    const out = [], stop = base + buf.length;
    for (;;) {
      const want = Math.round(k * H * speed); let pos = want;
      if ((last < 0 ? want : Math.max(want + S, last + H)) + 2 * H > stop) { if (!final || want + H > stop || (last >= 0 && last + 2 * H > stop)) break; }
      if (last >= 0) {
        const lo = Math.max(base, want - S), hi = Math.min(stop - H, want + S), t = last + H; let best = -1e9;
        const score = (c, st) => { let xy = 0, yy = 1e-6; for (let i = 0; i < H; i += st) { const y = at(c + i); xy += at(t + i) * y; yy += y * y; } return xy / Math.sqrt(yy); };
        for (let c = lo; c <= hi; c += 6) { const v = score(c, 6); if (v > best) { best = v; pos = c; } }
        best = -1e9; const mid = pos; for (let c = Math.max(lo, mid - 6); c <= Math.min(hi, mid + 6); c++) { const v = score(c, 2); if (v > best) { best = v; pos = c; } }
      }
      const o = new Float32Array(H);
      for (let i = 0; i < H; i++) { const y = pos + i < stop ? at(pos + i) : 0; o[i] = last < 0 ? y : at(last + H + i) * (1 - win[i]) + y * win[i]; }
      out.push(o); last = pos; k++;
      const cut = Math.min(last, Math.round(k * H * speed) - S) - base; if (cut > 24000) { buf = buf.slice(cut); base += cut; }
    }
    if (final && last >= 0) out.push(buf.slice(last + H - base, last + 2 * H - base));
    const r = new Float32Array(out.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of out) { r.set(x, i); i += x.length; } return r;
  }
  return { push(p) { const b = new Float32Array(buf.length + p.length); b.set(buf); b.set(p, buf.length); buf = b; return run(false); }, end: () => run(true) };
}

/** from one sample rate to another without a seam between pieces (windowed sinc, 24 points) */
export function resampler(from, to) {
  if (from === to) return { push: (p) => p, end: () => new Float32Array(0) };
  const W = 12, PH = 512, step = from / to, fc = Math.min(1, to / from), T = new Float32Array((PH + 1) * 2 * W);
  for (let p = 0; p <= PH; p++) { let s = 0; for (let j = 0; j < 2 * W; j++) { const x = j - W + 1 - p / PH, v = (x === 0 ? fc : Math.sin(Math.PI * fc * x) / (Math.PI * x)) * (0.5 + 0.5 * Math.cos(Math.PI * Math.max(-1, Math.min(1, x / W)))); T[p * 2 * W + j] = v; s += v; } for (let j = 0; j < 2 * W; j++) T[p * 2 * W + j] /= s; }
  let buf = new Float32Array(W), pos = W;                                    // a little silence before the first sample
  function push(p) {
    const b = new Float32Array(buf.length + p.length); b.set(buf); b.set(p, buf.length); buf = b;
    const n = Math.max(0, Math.ceil((buf.length - W - pos) / step)), out = new Float32Array(n); let m = 0;
    for (; m < n && pos + W < buf.length; m++, pos += step) { const i = Math.floor(pos), q = Math.round((pos - i) * PH) * 2 * W; let s = 0; for (let j = 0; j < 2 * W; j++) s += buf[i - W + 1 + j] * T[q + j]; out[m] = s; }
    const cut = Math.floor(pos) - W; if (cut > 0) { buf = buf.slice(cut); pos -= cut; }
    return m === n ? out : out.slice(0, m);
  }
  return { push, end: () => push(new Float32Array(W + 1)) };
}

/** raw 24 kHz speech -> what the speaker gets: speed, depth (0.9 = a tenth deeper) and the device's own rate */
export function shaper(speed, depth, rate) {
  const s = stretcher(speed / depth), r = resampler(RATE * depth, rate);
  return { push: (p) => r.push(s.push(p)), end() { const a = r.push(s.end()), b = r.end(), o = new Float32Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; } };
}

/** 0..1 for the light: how loud these samples are */
export const loud = (x) => { let s = 0; for (let i = 0; i < x.length; i++) s += x[i] * x[i]; const r = Math.sqrt(s / x.length); return r > 0 ? Math.max(0, Math.min(1, (20 * Math.log10(r) + 50) / 38)) : 0; };
export { RATE };
