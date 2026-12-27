/* What the desk says about ATLAS at second T, short enough for one look. Every number and every reason comes from DeskLogic (kit/desk_logic.js); work/says.cjs proves that these
   lines equal DeskLogic's own wherever both speak. Nothing here draws, nothing here trades. window.DESKSAY.at(D, T, S) -> what look.js draws and writes. */
(function (root) {
  'use strict';
  const L = root.DeskLogic, K = root.KIT, { n0, pts, by, usd, money, px, hmA } = L;
  const f2 = (v) => Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }), cap = (s) => s[0].toUpperCase() + s.slice(1);
  const STEP = (s) => s.map((w) => w === 'Check, trade' ? 'Trade' : w), each = (v) => Math.abs(v) < .5 ? 'about $0' : `about ${money(v)}`;
  /** the record of a plan as it stood at T, in one honest line */
  const record = (r) => r ? `It won ${r.won} of ${r.n} since 2021, ${each(r.avg)} each after costs.` : '';
  /** what ATLAS waits for at the level it is on: DeskLogic's sentence for a level that was reached */
  function reached(f, T) {
    const up = f.dr > 0, back = up ? 'above' : 'under', past = up ? 'under' : 'above', ce = hmA(Math.floor(T / 300) * 300 + 300), spot = f.kind === 'sr' ? f.name : f.to == null ? '' : px(f.to);
    if (f.to == null) return `Price has reached its 4-hour average. ATLAS waits for a candle that turns back ${up ? 'up' : 'down'}.`;
    if (f.back) return `Price is back ${back} ${spot}. ATLAS waits for the candle to end there at ${ce}.`;
    return f.kind === 'ema' ? `Price is back at its 4-hour average. ATLAS waits for a candle to end ${back} ${spot}, ${by(f.gap)} ${up ? 'up' : 'down'}.` : `Price is ${by(f.gap)} ${past} ${spot}. ATLAS waits for a candle to end ${back} it${f.by ? ` by ${f.by.slice(0, -3)}` : ''}.`;
  }
  /** what comes next when no trade runs and no level was reached: the levels it waits at, or why it has none. The words of DeskLogic's last part */
  function ahead(D, T, Q, a) {
    const W = Q.filter((q) => !q.hit && !q.refused).sort((x, y) => x.dist - y.dist), one = W[0], two = one && W.find((q) => q.up !== one.up), g = (q) => `${q.name} is ${by(q.dist)} ${q.up ? 'up' : 'down'}`;
    if (one) return { wait: [one, two].filter(Boolean), head: `ATLAS waits at ${two ? 'two levels' : 'one level'}.`, text: two ? `${cap(g(one))}, and ${g(two)}.` : one.dist <= L.NEAR ? `Price is close to ${one.name}, only ${by(one.dist)} away.` : `${cap(g(one))}.` };
    if (a.state === 'none' || a.state === 'pass') return { head: a.answer, text: a.need };
    const H = (T - D.d0) / 3600, tr = L.trades(D, T), R = Q.filter((q) => q.refused).sort((x, y) => x.dist - y.dist)[0], ema = tr.some((t) => t.kind === 'ema');
    if (H < 2) return { head: 'ATLAS starts looking at 2 AM.', text: 'Its setups only count from 2 AM to noon, New York time.' };
    if (tr.length >= 2) return { head: 'ATLAS is done for today.', text: 'It made two trades. That is its limit for one day.' };
    if (H >= 12) return { head: 'ATLAS is done for today.', text: 'Its hours ended at noon.' };
    if (R) return { head: 'ATLAS stays out for now.', text: L.why(D, R.p, R.p.code) };
    return { head: 'ATLAS has no plan right now.', text: H < 3 ? 'No high or low was broken far enough yet.' : H < 9 ? (ema ? 'Its next hours start at 9:30 AM.' : 'The 15-minute and the 1-hour chart do not point the same way.') : 'No level is close enough right now.' };
  }
  /** { mode, big, tail, line (phone), a2, a3 (computer), steps: { names, lit, cross } | null, rec, plan | null, wait: [] }
      plan: the level it is on, with the stop and the goal it would use if the candle ended now. wait: levels not reached yet. All prices, never an order */
  function at(D, T, S, off) {
    const a = S.atlas, r = a.raw, o = { mode: a.state, big: '', tail: '', line: '', a2: '', a3: '', steps: null, rec: '', plan: null, wait: [] };
    if (off) { o.mode = 'off'; o.tail = 'ATLAS has no plan for today.'; if (typeof off === 'string') o.line = o.a2 = off; return o; }
    const fin = L.done(D, T).sort((x, y) => y.out - x.out)[0], won = (t) => `${t.won ? 'won' : 'lost'} at ${hmA(t.touch || t.end)}`;
    if (a.state === 'on') { o.big = a.usdText; o.tail = 'ATLAS right now'; o.a2 = a.need; o.a3 = a.deal; o.line = a.risk > 0 ? `The stop would cost ${usd(a.risk)}.` : 'A turn back would end about even.'; o.steps = { names: STEP(r.steps), lit: 4 }; o.rec = record(r.rec); return o; }
    const Q = L.see(D, T), f = L.focus(Q);
    if (a.state === 'ready') { o.big = usd(a.win); o.tail = 'goal, every check is done'; o.line = o.a2 = a.need; o.a3 = a.deal; o.steps = { names: STEP(r.steps), lit: 3 }; o.rec = record(r.rec); o.plan = { at: a.entry, name: r.q.name, dr: r.dr, stop: a.stop, goal: a.goal, risk: a.risk, win: a.win, kind: r.kind, lvl: r.q.lvl }; return o; }
    if (f && a.state !== 'won' && a.state !== 'lost') {                       // a level was reached: what it waits for, also in the minutes after another plan was dropped
      const up = f.dr > 0, end = Math.floor(T / 300) * 300 + 300 - T; o.mode = 'level'; o.a2 = reached(f, T); o.need = o.a2; o.steps = { names: STEP(L.STEPS[f.kind]), lit: 2, now: true }; o.rec = record(L.record(f.kind, D, T));
      o.plan = { at: f.to == null ? f.lvl : f.to, name: f.name, dr: f.dr, stop: f.stop, goal: f.goal == null ? null : Math.round(f.goal * 4) / 4, risk: f.risk, win: f.win, kind: f.kind, lvl: f.lvl, deep: f.deep, gap: f.gap, back: f.back };
      if (f.to == null) { o.tail = 'ATLAS waits for a turn back'; } else if (f.back) { const s = Math.max(0, Math.ceil(end)); o.big = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; o.tail = `left to close ${up ? 'above' : 'under'} its level`; } else { o.big = f2(f.gap); o.short = `points back ${up ? 'above' : 'under'} its level`; o.tail = f.kind === 'sr' ? `points back ${up ? 'above' : 'under'} ${f.name}` : o.short; }
      o.a3 = a.state === 'dropped' ? `ATLAS said no at ${hmA(r.drop.t)}. ${a.need}` : f.deep ? `One micro would risk ${usd(f.risk)}. ATLAS stops at $162.` : f.win == null ? 'The goal is too close, so ATLAS would pass.' : f.back ? `Right now one micro would risk ${usd(f.risk)} to make ${usd(f.win)}.` : `One micro risks at least ${usd(f.risk)} to make ${f.kind === 'sr' ? `${usd(f.win)} or more` : `about ${usd(f.win)}`}.`;
      return o;
    }
    const n = ahead(D, T, Q, a);
    if (a.state === 'won' || a.state === 'lost') { o.big = a.usdText; o.tail = `ATLAS ${won(r.trade)}`; o.line = n.text; o.a2 = `${a.need} ${a.deal}`; o.a3 = n.head + ' ' + n.text; o.wait = n.wait || []; o.next = n; return o; }
    if (a.state === 'dropped') { o.tail = a.answer; o.line = a.need; o.a2 = a.need; o.a3 = a.deal; o.steps = { names: STEP(r.steps), lit: a.lit, cross: a.lit }; return o; }
    if (n.wait) {
      const q = n.wait[0]; o.mode = 'wait'; o.wait = n.wait; o.big = f2(q.dist); o.tail = `points ${q.up ? 'up' : 'down'} to ${q.name}`; o.short = `points ${q.up ? 'up' : 'down'} to its level`; o.a2 = n.text; o.need = n.text; o.a3 = a.deal; o.line = ''; o.steps = { names: STEP(r.steps), lit: a.lit, now: true }; o.rec = record(r.rec); return o;
    }
    const d = L.today(D, T), H = (T - D.d0) / 3600; o.mode = 'none'; o.need = n.text; o.line = o.a2 = n.text; o.a3 = d.n > 1 ? d.small : a.deal === d.small && fin ? '' : a.deal;
    if (fin) { o.big = money(Math.round(fin.usd)); o.tail = `ATLAS ${won(fin)}`; if (H >= 12 || /limit/.test(n.text)) o.line = n.head; } else if (H < 2) { o.big = '2 AM'; o.tail = 'ATLAS starts looking'; } else { o.big = 'No trade'; o.tail = n.head.replace(/\.$/, ''); }
    return o;
  }
  root.DESKSAY = { at, reached, ahead, record };
})(window);

/* gl.js: the light. Hairlines, trade cells and needles in linear HDR, every edge by exact pixel-area coverage (better than 4x MSAA for thin lines), painter's order from far to near.
   World: x = candle slots, y = price or pane pixels, z = plane (-1 far, 0 candles, +1 near). Straight on every line lands on whole device pixels. No library, no garbage per frame. */
(function (root) {
  'use strict';
  const ST = 22, BYTES = ST * 4;                                              // one line: a(slot, +px, value, +px) b(...) z0 z1 width flags color0 color1 dash
  /** a growing list of lines. mode of an end: 0 price, 1 pixels from the top of the pane, 2 bought minus sold, 3 times the usual size. flags: age = older is dimmer, wide = width lies in the plane, free = not cut at the pane */
  class Lines {
    constructor(cap) { this.a = new Float32Array(cap * ST); this.n = 0; this.cap = cap; this.buf = null; this.up = false; }
    clear() { this.n = 0; this.up = false; return this; }
    add(s0, o0, v0, p0, m0, z0, s1, o1, v1, p1, m1, z1, w, c0, c1, on, per, fl) {
      if (this.n === this.cap) { const b = new Float32Array(this.cap * 2 * ST); b.set(this.a); this.a = b; this.cap *= 2; this.buf = null; }
      const a = this.a; let i = this.n++ * ST; a[i++] = s0; a[i++] = o0; a[i++] = v0; a[i++] = p0; a[i++] = s1; a[i++] = o1; a[i++] = v1; a[i++] = p1; a[i++] = z0; a[i++] = z1; a[i++] = w; a[i++] = m0 + 4 * m1 + (fl || 0) * 16;
      a[i++] = c0[0]; a[i++] = c0[1]; a[i++] = c0[2]; a[i++] = c0[3]; c1 = c1 || c0; a[i++] = c1[0]; a[i++] = c1[1]; a[i++] = c1[2]; a[i++] = c1[3]; a[i++] = on || 0; a[i++] = per || 0; this.up = false; return this;
    }
  }
  const HEAD = `#version 300 es
precision highp float; precision highp int;`;
  const CAM = `
uniform vec2 uView; uniform vec4 uX, uY, uPane, uTrk, uCam; uniform vec3 uRx, uRy, uRz; uniform vec2 uShift, uAge; uniform vec4 uSlide; uniform vec3 uHinge; uniform float uSep, uSnap;
vec2 slide(float z){ return z > 0. ? z * uSlide.xy : -z * uSlide.zw; }
vec3 W(vec4 e, float z, float mode){ float X = uX.y + (e.x - uX.z) * uX.x + e.y, Y; if (mode < .5) Y = uY.y - (e.z - uY.z) * uY.x; else if (mode < 1.5) Y = uPane.y + e.z; else if (mode < 2.5) Y = uTrk.x - e.z * uTrk.y; else Y = uTrk.z - e.z * uTrk.w; vec2 sl = slide(z); float zz = z * uSep; if (z > 0. && X > uHinge.x) { float u = X - uHinge.x; X = uHinge.x + u * uHinge.y; zz += u * uHinge.z; } return vec3(X + sl.x, Y + e.w + sl.y, zz); }
vec3 P(vec3 p){ vec3 q = p - vec3(uCam.xy, 0.); q = vec3(dot(uRx, q), dot(uRy, q), dot(uRz, q)); float s = uCam.z / (uCam.z - q.z) * uCam.w; return vec3(uCam.xy + uShift + q.xy * s, s); }
float older(float slot){ return mix(uAge.x, 1., exp(-max(0., uX.z - slot) / uAge.y)); }
vec4 clip(vec2 p){ return vec4(p.x / uView.x * 2. - 1., 1. - p.y / uView.y * 2., 0., 1.); }
void place(vec2 q, vec2 a, vec2 b, float w, out vec2 pos, out vec2 t, out float L){ vec2 d = b - a; L = length(d); d = L > 1e-4 ? d / L : vec2(0., 1.); vec2 n = vec2(-d.y, d.x); float e = .5 * w + 1.; pos = mix(a, b, q.x) + d * (q.x * 2. - 1.) + n * q.y * e; t = vec2(q.x * L + (q.x * 2. - 1.), q.y * e); }`;
  const COVER = `
float cover(vec2 t, float L, float h){ return max(0., min(t.y + .5, h) - max(t.y - .5, -h)) * max(0., min(t.x + .5, L) - max(t.x - .5, 0.)); }`;
  const LV = HEAD + `
layout(location=0) in vec2 q; layout(location=1) in vec4 a; layout(location=2) in vec4 b; layout(location=3) in vec4 m; layout(location=4) in vec4 c0; layout(location=5) in vec4 c1; layout(location=6) in vec2 d;` + CAM + `
uniform float uGain; flat out vec4 v0, v1, vL; out vec2 vt;
void main(){
  float f = m.w, ma = mod(f, 4.), mb = mod(floor(f / 4.), 4.), fl = floor(f / 16.), age = mod(fl, 2.), wide = mod(floor(fl / 2.), 2.), free = mod(floor(fl / 4.), 2.);
  vec3 A = W(a, m.x, ma), B = W(b, m.y, mb); vec4 k0 = c0, k1 = c1; bool dead = false, vert = abs(A.x - B.x) < .01, hori = abs(A.y - B.y) < .01;
  float sA = slide(m.x).x, sB = slide(m.y).x; A.x -= sA; B.x -= sB; vert = abs(A.x - B.x) < .01;
  if (hori && !vert && A.x > B.x) { vec3 s = A; A = B; B = s; k0 = c1; k1 = c0; float r = sA; sA = sB; sB = r; }
  if (free < .5) {
    if (vert) { if (A.x < uPane.x - .5 || A.x > uPane.z + .5) dead = true; }
    else if (hori) { if (B.x < uPane.x || A.x > uPane.z) dead = true; A.x = max(A.x, uPane.x); B.x = min(B.x, uPane.z); }
    else if (max(A.x, B.x) > uPane.z + 1. || min(A.x, B.x) < uPane.x - 1.) dead = true;
    if (ma < .5 && mb < .5 && (max(A.y, B.y) < uPane.y || min(A.y, B.y) > uPane.w)) dead = true;
    if (ma < .5) A.y = clamp(A.y, uPane.y, uPane.w); if (mb < .5) B.y = clamp(B.y, uPane.y, uPane.w);
  }
  if (uSnap > .5 && vert && hori && m.x != m.y) dead = true; A.x += sA; B.x += sB;
  vec3 sa = P(A), sb = P(B); float wd = m.z;
  if (uSnap > .5) {
    if (vert) { float x = floor(sa.x - wd * .5 + .5) + wd * .5; sa.x = sb.x = x; bool up = sb.y < sa.y; float y0 = floor(min(sa.y, sb.y) + .5), y1 = floor(max(sa.y, sb.y) + .5); if (y1 - y0 < 1.) y1 = y0 + 1.; sa.y = up ? y1 : y0; sb.y = up ? y0 : y1; }
    else if (hori) { float y = floor(sa.y - wd * .5 + .5) + wd * .5; sa.y = sb.y = y; sa.x = floor(sa.x + .5); sb.x = floor(sb.x + .5); if (sb.x - sa.x < 1.) sb.x = sa.x + 1.; }
  } else if (wide > .5) { vec3 h = vert ? vec3(.5 * wd, 0., 0.) : vec3(0., .5 * wd, 0.); vec2 e = P(A + h).xy - P(A - h).xy, dd = sb.xy - sa.xy; float l = length(dd); wd = l > .01 ? max(.6, abs(e.x * dd.y - e.y * dd.x) / l) : wd * sa.z; }
  vec2 pos, t; float L; place(q, sa.xy, sb.xy, wd, pos, t, L);
  float k = age > .5 ? older(max(a.x, b.x)) : 1.; k *= uGain; v0 = k0 * vec4(vec3(k), 1.); v1 = k1 * vec4(vec3(k), 1.); vec2 dd2 = d; if (uSnap < .5 && d.y > 0.) dd2 *= L / max(1., length(B.xy - A.xy)); vL = vec4(L, .5 * wd, dd2); vt = t;
  gl_Position = dead ? vec4(2., 2., 2., 1.) : clip(pos);
}`;
  const LF = HEAD + COVER + `
flat in vec4 v0, v1, vL; in vec2 vt; out vec4 o;
void main(){ float k = cover(vt, vL.x, vL.y); if (vL.w > 0.) { float u = mod(vt.x, vL.w); k *= max(0., min(u + .5, vL.z) - max(u - .5, 0.)) + max(0., u + .5 - vL.w) * step(.5, vL.z); } if (k <= 0.) discard; vec4 c = mix(v0, v1, clamp(vt.x / max(vL.x, 1.), 0., 1.));
  if (vL.z < -.5) { float u = clamp(vt.y / max(vL.y - .5, .5), -1., 1.), e = min(vt.x, vL.x - vt.x); if (vL.z > -1.5) c.rgb *= .80 + .34 * u - .10 * u * u; else if (vL.z > -2.5) c.rgb *= .86 + .62 * smoothstep(.55, 1., u) - .12 * smoothstep(.2, 1., -u); else c.rgb *= max(step(.7, abs(u)), step(e, 1.)) * .965 + .035; }
  o = c * k; }`;
  /* one recorded price of one candle. flat: a dash one price high, as bright as the contracts. tilted: the same dash with a needle standing on it, as tall as the contracts */
  const CV = HEAD + `
layout(location=0) in vec2 q; layout(location=1) in vec2 a; layout(location=2) in vec2 n;` + CAM + `
uniform vec4 uCell, uInk, uTall, uBeam; uniform float uUsual; uniform vec3 uCold, uHot, uSold; flat out vec4 v0, v1, vL; out vec2 vt;
void main(){
  float N0 = n.x + n.y, N = N0 * uUsual; vec4 e = vec4(a.x, 0., a.y, 0.); vec3 C = W(e, -1., 0.); float cx = C.x - uSlide.z; bool dead = N0 < .5 || cx < uPane.x - uX.x || cx > uPane.z + uX.x || C.y < uPane.y || C.y > uPane.w;
  float v = clamp(log2(1. + N) / uInk.x, 0., 1.15), lit = step(uBeam.x, a.y) * step(a.y, uBeam.y), I = pow(v, uInk.y) * uInk.z * mix(uBeam.w * older(a.x), uBeam.z * mix(1., older(a.x), .45), lit), sh = n.y / max(N0, 1.), red = smoothstep(.60, .86, sh) * smoothstep(uInk.w, uInk.w + .22, v);
  float half_ = .5 * (uX.x - uCell.y), th = uCell.x * uY.x, L; vec3 col = mix(mix(uCold, uHot, smoothstep(.25, .95, v)), uSold, red) * I * (uSnap > .5 ? min(1., pow(th, .7)) : 1.); vec2 pos, t;
  if (uCell.w < .5) {
    vec3 sa = P(C - vec3(half_, 0., 0.)), sb = P(C + vec3(half_, 0., 0.)); float wd = max(uCell.z, th > 2.5 ? th - 1. : th); if (th > 5.) wd = max(1., floor(th * .34));
    if (uSnap > .5) { sa.x = floor(sa.x + .5); sb.x = floor(sb.x + .5); if (th >= 1.) { float y = floor(sa.y - wd * .5 + .5) + wd * .5; sa.y = sb.y = y; } } else { vec2 u = P(C + vec3(0., wd * .5, 0.)).xy - P(C - vec3(0., wd * .5, 0.)).xy, dd = normalize(sb.xy - sa.xy); wd = abs(u.x * dd.y - u.y * dd.x); }
    place(q, sa.xy, sb.xy, wd, pos, t, L); v0 = v1 = vec4(col * uTall.z, 0.); vL = vec4(L, .5 * wd, 0., 0.);
  } else {
    float hgt = uTall.x * pow(N / uTall.y, .62) * mix(.34, 1., exp(-max(0., uX.z - a.x) / 16.)); vec3 T = C + vec3(0., 0., hgt); vec3 sa = P(C), sb = P(T); float wd = uCell.z * clamp(sb.z, .7, 1.4); place(q, sa.xy, sb.xy, wd, pos, t, L); v0 = vec4(col * .05, 0.); v1 = vec4(col * uTall.w, 0.); vL = vec4(L, .5 * wd, 0., 0.);
  }
  vt = t; gl_Position = dead ? vec4(2., 2., 2., 1.) : clip(pos);
}`;
  const CF = HEAD + COVER + `
flat in vec4 v0, v1, vL; in vec2 vt; out vec4 o; void main(){ float k = cover(vt, vL.x, vL.y); if (k <= 0.) discard; float u = clamp(vt.x / max(vL.x, 1.), 0., 1.); o = mix(v0, v1, u * u) * k; }`;
  /* a real gap in the picture where words stand */
  const GV = HEAD + `
layout(location=0) in vec2 q; layout(location=1) in vec4 r; layout(location=2) in vec2 g; uniform vec2 uView; uniform float uV; out vec2 p; flat out vec4 vr; flat out vec2 vg;
void main(){ vec2 a = r.xy - vec2(g.x, uV), b = r.zw + vec2(g.x, uV); p = mix(a, b, vec2(q.x, q.y * .5 + .5)); vr = r; vg = g; gl_Position = vec4(p.x / uView.x * 2. - 1., 1. - p.y / uView.y * 2., 0., 1.); }`;
  const GF = HEAD + `
in vec2 p; flat in vec4 vr; flat in vec2 vg; uniform float uV; out vec4 o; void main(){ vec2 d = max(max(vr.xy - p, p - vr.zw), 0.) / vec2(vg.x, uV); float k = 1. - smoothstep(0., 1., length(d)); o = vec4(0., 0., 0., k * vg.y); }`;
  const FV = HEAD + `
out vec2 u; void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); u = p; gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
  const BF = HEAD + `
in vec2 u; uniform sampler2D uT; uniform vec2 uS; uniform float uM; out vec4 o;
void main(){ vec3 c = vec3(0.); if (uM < .5) { for (int y = -1; y <= 1; y += 2) for (int x = -1; x <= 1; x += 2) { vec3 s = texture(uT, u + vec2(x, y) * uS).rgb; float l = max(s.r, max(s.g, s.b)); c += s * max(0., l - 1.6) / max(l, 1e-4); } c *= .25; }
  else { c = texture(uT, u).rgb * .2270270270; c += (texture(uT, u + uS * 1.3846153846).rgb + texture(uT, u - uS * 1.3846153846).rgb) * .3162162162; c += (texture(uT, u + uS * 3.2307692308).rgb + texture(uT, u - uS * 3.2307692308).rgb) * .0702702703; } o = vec4(c, 1.); }`;
  const OF = HEAD + `
in vec2 u; uniform sampler2D uT, uB; uniform vec2 uK; out vec4 o;
vec3 film(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
void main(){ vec3 c = texelFetch(uT, ivec2(gl_FragCoord.xy), 0).rgb + texture(uB, u).rgb * uK.x; c = film(c * uK.y); c = mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-6)), vec3(1. / 2.4)) - .055, step(.0031308, c));
  float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5; float on = step(.0008, max(c.r, max(c.g, c.b))); o = vec4(c + n * on / 255., 1.); }`;

  function make(cv) {
    const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' }); if (!gl || gl.isContextLost()) return null;
    let hdr = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x) + '\n' + s.split('\n').map((l, i) => (i + 1) + ' ' + l).slice(0, 60).join('\n')); return x; };
    const prog = (v, f) => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, v)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, f)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u }; };
    const PL = prog(LV, LF), PC = prog(CV, CF), PG = prog(GV, GF), PB = prog(FV, BF), PO = prog(FV, OF);
    const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, -1, 1, -1, 0, 1, 1, 1]), gl.STATIC_DRAW);
    const vaoL = gl.createVertexArray(), vaoC = gl.createVertexArray(), vaoG = gl.createVertexArray(), vao0 = gl.createVertexArray(), gapBuf = gl.createBuffer();
    for (const v of [vaoL, vaoC, vaoG]) { gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); for (let i = 1; i <= (v === vaoL ? 6 : 2); i++) { gl.enableVertexAttribArray(i); gl.vertexAttribDivisor(i, 1); } }
    gl.bindVertexArray(null);
    const T = { w: 0, h: 0, s: null, sf: null, b: [], bf: [], bw: 0, bh: 0 };
    const tex = (w, h, lin) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); if (hdr) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); const f = lin ? gl.LINEAR : gl.NEAREST; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, f); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; };
    const fbo = (t) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return f; };
    const X = { gl, hdr, draws: 0, C: null,
      size(w, h) { if (T.w === w && T.h === h) return; cv.width = w; cv.height = h; for (const t of [T.s, ...T.b]) if (t) gl.deleteTexture(t); for (const f of [T.sf, ...T.bf]) if (f) gl.deleteFramebuffer(f); T.w = w; T.h = h; T.s = tex(w, h, true); T.sf = fbo(T.s); if (hdr && gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) { hdr = X.hdr = false; gl.deleteTexture(T.s); gl.deleteFramebuffer(T.sf); T.s = tex(w, h, true); T.sf = fbo(T.s); } T.bw = Math.max(2, w >> 2); T.bh = Math.max(2, h >> 2); T.b = [tex(T.bw, T.bh, true), tex(T.bw, T.bh, true)]; T.bf = T.b.map(fbo); },
      /** C: the camera and the scales of this frame */
      begin(C) { X.C = C; X.draws = 0; gl.bindFramebuffer(gl.FRAMEBUFFER, T.sf); gl.viewport(0, 0, T.w, T.h); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); for (const p of [PL, PC]) { const u = p.u; gl.useProgram(p.p); gl.uniform2f(u.uView, T.w, T.h); gl.uniform4fv(u.uX, C.x); gl.uniform4fv(u.uY, C.y); gl.uniform4fv(u.uPane, C.pane); if (u.uTrk) gl.uniform4fv(u.uTrk, C.trk); gl.uniform4fv(u.uCam, C.cam); gl.uniform3fv(u.uRx, C.rx); gl.uniform3fv(u.uRy, C.ry); gl.uniform3fv(u.uRz, C.rz); gl.uniform2fv(u.uShift, C.shift); gl.uniform2fv(u.uAge, C.age); gl.uniform4fv(u.uSlide, C.slide); gl.uniform3fv(u.uHinge, C.hinge); gl.uniform1f(u.uSep, C.sep); gl.uniform1f(u.uSnap, C.snap); } },
      upload(L, stat) { if (!L.buf) L.buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, L.buf); gl.bufferData(gl.ARRAY_BUFFER, L.a.subarray(0, Math.max(1, L.n) * ST), stat ? gl.STATIC_DRAW : gl.DYNAMIC_DRAW); L.up = true; },
      lines(L, first, count, stat, gain) { if (first == null) { first = 0; count = L.n; } if (count <= 0) return; if (!L.up || !L.buf) X.upload(L, stat); gl.useProgram(PL.p); gl.uniform1f(PL.u.uGain, gain == null ? 1 : gain); gl.bindVertexArray(vaoL); gl.bindBuffer(gl.ARRAY_BUFFER, L.buf); const o = first * BYTES; for (let i = 0; i < 5; i++) gl.vertexAttribPointer(i + 1, 4, gl.FLOAT, false, BYTES, o + i * 16); gl.vertexAttribPointer(6, 2, gl.FLOAT, false, BYTES, o + 80); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count); X.draws++; },
      free(...l) { for (const o of l) { if (!o) continue; for (const b of [o.buf, o.p, o.c]) if (b) gl.deleteBuffer(b); o.buf = null; } },
      /** cells: { buf, n } made by cellBuffer */
      cellBuffer(pos, num) { const o = { n: num.length / 2, p: gl.createBuffer(), c: gl.createBuffer() }; gl.bindBuffer(gl.ARRAY_BUFFER, o.p); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW); gl.bindBuffer(gl.ARRAY_BUFFER, o.c); gl.bufferData(gl.ARRAY_BUFFER, num, gl.STATIC_DRAW); return o; },
      cells(o, first, count, k) { if (count <= 0) return; const u = PC.u; gl.useProgram(PC.p); gl.uniform4fv(u.uCell, k.cell); gl.uniform4fv(u.uInk, k.ink); gl.uniform4fv(u.uTall, k.tall); gl.uniform4fv(u.uBeam, k.beam); gl.uniform1f(u.uUsual, k.usual); gl.uniform3fv(u.uCold, k.cold); gl.uniform3fv(u.uHot, k.hot); gl.uniform3fv(u.uSold, k.sold); if (X.C.far) gl.uniform2fv(u.uAge, X.C.far); gl.bindVertexArray(vaoC); gl.bindBuffer(gl.ARRAY_BUFFER, o.p); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 8, first * 8); gl.bindBuffer(gl.ARRAY_BUFFER, o.c); gl.vertexAttribPointer(2, 2, gl.UNSIGNED_SHORT, false, 4, first * 4); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count); X.draws++; },
      gaps(a, n, v) { if (!n) return; gl.useProgram(PG.p); gl.uniform1f(PG.u.uV, v); gl.uniform2f(PG.u.uView, T.w, T.h); gl.bindVertexArray(vaoG); gl.bindBuffer(gl.ARRAY_BUFFER, gapBuf); gl.bufferData(gl.ARRAY_BUFFER, a.subarray(0, n * 6), gl.DYNAMIC_DRAW); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 24, 16); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); X.draws++; },
      end(bloom, expo) { gl.disable(gl.BLEND); gl.bindVertexArray(vao0); gl.activeTexture(gl.TEXTURE0); gl.useProgram(PB.p); gl.uniform1i(PB.u.uT, 0); gl.viewport(0, 0, T.bw, T.bh);
        const pass = (src, dst, m, x, y) => { gl.bindFramebuffer(gl.FRAMEBUFFER, T.bf[dst]); gl.bindTexture(gl.TEXTURE_2D, src); gl.uniform1f(PB.u.uM, m); gl.uniform2f(PB.u.uS, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3); X.draws++; };
        pass(T.s, 0, 0, 1 / T.w, 1 / T.h); pass(T.b[0], 1, 1, 1 / T.bw, 0); pass(T.b[1], 0, 1, 0, 1 / T.bh);
        gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, T.w, T.h); gl.useProgram(PO.p); gl.uniform1i(PO.u.uT, 0); gl.uniform1i(PO.u.uB, 1); gl.uniform2f(PO.u.uK, bloom, expo); gl.bindTexture(gl.TEXTURE_2D, T.s); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, T.b[0]); gl.drawArrays(gl.TRIANGLES, 0, 3); X.draws++; gl.activeTexture(gl.TEXTURE0); gl.bindVertexArray(null); }
    };
    return X;
  }
  root.LIGHT = { make, Lines };
})(window);

/* THE ANALYST. Three planes of light that register into one exact chart: far = every recorded trade price, middle = the candles, near = the reading of the newest finished candle.
   Every mark is a number from KIT. Nothing here trades. How it is drawn: NOTES.md. */
(function () {
  'use strict';
  /* ================================================================ TASTE: the knobs, one block */
  const TASTE = {
    pitch: 10 / 3,        // css px per candle on a phone (snapped to whole device pixels)
    body: 5 / 3,          // css px, candle body on a phone
    matrix: 1.0,           // brightness of the trade cells straight on
    matrixTilt: .28,      // ... of their feet when tilted
    needle: 1.2,         // ... of the needle tips when tilted
    needleTall: 92,       // css px, a cell of 128 contracts
    up: .78, down: .33,   // candle light: closed up is solid white ice, closed down is a hollow body of steel
    age: [.34, 52],       // older candles fall to this share of light, over this many candles
    beam: [1.9, .62],     // trades at the prices of the newest candle, and all the others
    ties: .8,              // brightness of the threads that tie a reading to its candle
    grid: .0052,          // price and hour hairlines
    point: 9,             // light of the one bright point, the last price
    bloom: .055,          // strength of the only glow there is
    exposure: 1.06,
    rest: { phone: .34, side: .30, tablet: .32, desk: .30 },   // the depth the page opens with; 0 is the exact straight chart
    view: { yaw: -36, ye: 3.05, pitch: 29, pe: 1.38, turn: 15, grow: .22, apart: .176, persp: 1.65, near: [8, 17], far: [-62, 54] },   // at full tilt: degrees around, degrees back (ye, pe: how early on the way), degrees a full turn adds, how much further apart the planes go, distance of the planes as a share of the camera distance, camera distance in pane heights, where the near and the far plane come to stand (css px)
    wall: [.055, .36, 2.15],  // the volume at each price: light of a quiet row, of a busy row, and how much longer the hairs are when they stand back in depth
    write: .38,           // seconds a new reading takes to write itself
    spring: 21            // how fast a released finger settles (300 ms)
  };
  const ICE = [.80, .905, 1], WHITE = [.93, .97, 1], STEEL = [.62, .74, .86], POLAR = [.085, .27, .60], CRIM = [.80, .030, .075], DARK = [0, 0, 0, 1];
  const INK = { white: '#eef4f9', ice: '#c9d6e1', grey: '#8d97a1', dim: '#6d7782', faint: '#474f58', crim: '#c23a50', sold: '#c22d43' };
  /* ================================================================ */
  const K = window.KIT, DL = window.DeskLogic, CR = window.CandleReader, $ = (i) => document.getElementById(i), clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, f) => a + (b - a) * f, ease = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
  const c = (rgb, k, a) => [rgb[0] * k, rgb[1] * k, rgb[2] * k, a || 0], MINUS = '\u2212', TIMES = '\u00d7';
  const f2 = (v) => Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }), sgn = (v, t) => (v < 0 ? MINUS : v > 0 ? '+' : '') + t;
  const cv = $('gl'), ink = $('ink'), g = ink.getContext('2d'), Lines = LIGHT.Lines, light = () => { try { return LIGHT.make(cv); } catch (e) { console.warn(e); return null; } }; let Q = light();
  let LV = null; const SAY = window.DESKSAY, WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], LIVE = 'live';
  const dated = (id, T) => { const d = T ? new Date(T * 1000) : new Date((id === LIVE && K.day(id).date || K.day(id).day || id) + 'T12:00:00Z'); return { wd: WD[d.getUTCDay()], md: `${MO[d.getUTCMonth()]} ${d.getUTCDate()}` }; };

  /* ---------------------------------------------------------------- where we are */
  const A = { id: '2026-11-20', T: 0, pick: -1, still: false, dirty: true, data: true, ms: 0, msN: 0, seen: 0 };
  const spr = (v) => ({ c: v, t: v, v: 0 }), V = { pitch: spr(10), ppp: spr(4), mid: spr(26550), tilt: spr(0), turn: spr(0), now: spr(0), rc: spr(26460), rl: spr(26460), rh: spr(38), lk: spr(0), pm: spr(600), ea: spr(0) };   // rc, rl, rh: middle, close and half height of the candle that is read; lk: how busy the hours in view are; ea: 1 = the session has only just begun, the camera stands closer
  const real = (at) => at.entry != null && (at.state === 'on' || at.state === 'won' || at.state === 'lost');            // a trade that happened, not a plan
  const R = { key: '', from: null, to: null, w: 1, t0: 0, words: 1, i0: 0, iF: 0 };            // the reading and how much of it is written
  let U = null;                                                                               // what ATLAS says and waits for at this second (say.js)
  let W = 0, H = 0, dpr = 1, L = null, zoom = 1, freeY = null;

  /* ================================================================ the day, once: everything static goes to the card */
  const days = {};
  function dayOf(id) {
    if (days[id]) return days[id]; for (const k in days) { const o = days[k]; Q.free(o.cells, o.st, o.fair, o.candles); delete days[k]; } const D = K.day(id), F = K.fine(id), B = D.bars.length ? D.bars : [(() => { const q = K.snap(id, D.nowT || D.t0 + 60); return Object.assign({}, q.form || q.closed[0]); })()], base = Math.round(D.lo / 100) * 100, G = days[id] = { id, D, F, B, base, reads: [], slot: new Float64Array(B.length), fi: {} };
    for (let i = 0; i < F.n; i++) G.fi[F.t[i]] = i;
    const pos = new Float32Array(F.b.length * 2), num = new Uint16Array(F.b.length * 2); for (let i = 0, k = 0; i < F.n; i++) { const s = (F.t[i] - D.t0) / 300 + .5; for (let j = 0; j < F.len[i]; j++, k++) { pos[k * 2] = s; pos[k * 2 + 1] = F.p0[i] + j * F.step - base + (F.step > 1 ? F.step / 2 : 0); num[k * 2] = F.b[k]; num[k * 2 + 1] = F.s[k]; } }
    G.cells = Q.cellBuffer(pos, num); G.cellAt = (i) => i >= F.n ? F.b.length : F.at[i];
    B.forEach((b, i) => { G.slot[i] = (b.t - D.t0) / 300 + .5; const r = DL.line(D, b.t, b.t + 300, CR); G.reads.push({ size: r ? r.size : null, hot: r ? r.hot : false, share: b.d == null || !b.v ? null : b.d / b.v, d: b.d }); });
    const n = B.length, S = G.st = new Lines(n * 9 + D.mins.length + 8), q = .125; G.at = {};
    // threads: from the size mark down to the high, from the low down to the push mark, and from the candle back to its trades
    G.at.tieTop = S.n; B.forEach((b, i) => { const r = G.reads[i], z = r.size == null ? 0 : clamp(r.size / 3.2, 0, 1.25), k = (.010 + .085 * z * z * z) * TASTE.ties; S.add(G.slot[i], 0, 0, 0, 3, 0, G.slot[i], 0, b.h - base + q, 0, 0, 0, 1, c(STEEL, k), c(STEEL, k * .22), 0, 0, 1); });
    G.at.tieLow = S.n; B.forEach((b, i) => { const r = G.reads[i], z = r.share == null ? 0 : clamp(Math.abs(r.share) / .22, 0, 1), col = r.share == null || z < .04 ? STEEL : r.share < 0 ? CRIM : POLAR, k = (r.share == null ? .006 : .012 + .20 * z) * TASTE.ties; S.add(G.slot[i], 0, b.l - base - q, 0, 0, 0, G.slot[i], 0, 0, 0, 2, 0, 1, c(col, k * .22), c(col, k), 0, 0, 1); });
    G.at.tieFar = S.n; B.forEach((b, i) => { S.add(G.slot[i], 0, b.l - base, 0, 0, 0, G.slot[i], 0, b.l - base, 0, 0, -1, 1, c(STEEL, .035), c(STEEL, .012), 0, 0, 1); });
    G.at.size = S.n; B.forEach((b, i) => { const r = G.reads[i], z = r.size || 0; S.add(G.slot[i], 0, 0, 0, 3, 0, G.slot[i], 0, z, 0, 3, 0, 1, c(ICE, r.hot || z >= 1.8 ? .20 : .07), c(ICE, z >= 1.8 ? .62 : .17), 0, 0, 1); });
    G.at.push = S.n; B.forEach((b, i) => { const d = b.d || 0; S.add(G.slot[i], 0, 0, 0, 2, 0, G.slot[i], 0, d, 0, 2, 0, 1, c(d < 0 ? CRIM : ICE, d < 0 ? .30 : .13), c(d < 0 ? CRIM : ICE, d ? (d < 0 ? .85 : .42) : 0), 0, 0, 1); });
    G.at.candle = S.n; G.body = 0; G.min = S; G.candles = null; G.fairAt = 0;
    G.fair = new Lines(D.fairLine ? D.fairLine.length + 1 : D.mins.length); if (D.fairLine) { const q = D.fairLine; for (let i = 1; i < q.length; i++) G.fair.add((q[i - 1][0] - D.t0) / 300, 0, q[i - 1][1] - base, 0, 0, 0, (q[i][0] - D.t0) / 300, 0, q[i][1] - base, 0, 0, 0, 1, c(ICE, .085), null, 0, 0, 1); } else for (let i = 1; i < D.mins.length; i++) { const x0 = (D.mins[i - 1].t + 60 - D.t0) / 300, x1 = (D.mins[i].t + 60 - D.t0) / 300; G.fair.add(x0, 0, D.fair[i - 1] - base, 0, 0, 0, x1, 0, D.fair[i] - base, 0, 0, 0, 1, c(ICE, .085), null, 0, 0, 1); }
    return G;
  }
  /** the average price paid at the end of minute m of the session, or null */
  const fairOf = (D, m) => D.fairAt ? D.fairAt(D.t0 + (m + 1) * 60) : D.fair[clamp(m, 0, S.fair.length - 1)];
  /** candles are rebuilt only when their width in device pixels changes */
  function candles(G, bw) {
    if (G.body === bw) return G.candles; G.body = bw; const S = G.candles || (G.candles = new Lines(G.B.length * 3)), q = .125, base = G.base, wk = bw >= 7 && dpr >= 2 ? 1 : 1; S.clear();
    G.B.forEach((b, i) => { const up = b.c >= b.o, s = G.slot[i], hi = Math.max(b.o, b.c) + q - base, lo = Math.min(b.o, b.c) - q - base, col = up ? c(ICE, TASTE.up, 1) : c(STEEL, TASTE.down * (bw > 2 ? 1 : .5), 1), wc = up ? c(ICE, TASTE.up * .62, 1) : c(STEEL, TASTE.down * .62, 1);
      S.add(s, 0, hi, -1, 0, 0, s, 0, lo, 1, 0, 0, bw + 2, [0, 0, 0, .86], null, 0, 0, 3); S.add(s, 0, b.h - base + q, 0, 0, 0, s, 0, b.l - base - q, 0, 0, 0, wk, wc, null, 0, 0, 1); S.add(s, 0, hi, 0, 0, 0, s, 0, lo, 0, 0, 0, bw, col, null, bw > 2 ? (up ? -1 : -3) : 0, 0, 3); });
    return S;
  }

  /* ================================================================ the page plan, in css px */
  /** what the page around the chart asks for: --sat and friends = room at the edges, --back = width of a free corner at the top left (a back arrow) */
  let IN = null; const insets = () => { const pr = (n) => { const e = document.createElement('div'); e.style.cssText = `position:absolute;visibility:hidden;height:var(${n},0px)`; document.body.appendChild(e); const h = e.offsetHeight; e.remove(); return h; }; IN = [pr('--sat'), pr('--sab'), pr('--sal'), pr('--sar'), pr('--back')]; document.body.classList.toggle('back', IN[4] > 20); };
  function plan(e) {
    e = e || 0; if (!IN) insets(); let [st, sb, sl, sr, bk] = IN; const hx = (x) => bk ? Math.max(x, sl + bk) : x, land = W > H, phone = Math.min(W, H) < 500; if (A.notch && land && phone) { sl = sr = 59; st = 0; sb = 21; }
    if (!phone) { if (st <= 30) st = Math.min(st, 22); sb = Math.min(sb, 12); } const P = { st, sb, sl, sr, land, phone }, big = !phone && W >= 1000;
    if (phone && !land) {
      const short = H < 740, top = Math.max(st, 10), bot = H - Math.max(sb, 8); P.kind = 'phone';
      P.head = [hx(16), top + 2]; P.when = [W - 14, top + 2]; P.ctl = [6, bot - 44, W - 20]; const words = 113; P.brief = true; P.lines = 72; P.words = [16, bot - 44 - words, W - 32]; P.saidY = 36; P.saidW = 71; P.steps = [16, P.words[1] + 40, W - 32]; P.open = 40; P.zoomMax = 1.2;
      P.size = [top + 60, 16]; const y0 = P.size[0] + 19, yb = P.words[1] - 8; P.time = yb - 8; P.push = [yb - 30, 11]; P.pane = [0, y0, W, P.push[0] - 12 - y0]; P.mTop = 6; P.mBot = 16;
      P.spine = W - 162 - 96 * e; P.fig = [P.spine + 11, 80]; P.scan = [P.spine + 49 + 44 * e, 39 + 44 * e]; P.rule = W - 66; P.wall = 50; P.axis = W - 9; P.tick = W - 60; P.pitch = (W < 390 ? 3 : TASTE.pitch) * (1 + 1.4 * e); P.body = (W < 390 ? 1.5 : TASTE.body) * (1 + e); P.free = [8, P.size[0] - 2, W - 16, P.words[1] - 8]; P.figTilt = 39;
    } else if (phone) {                                                        // sideways: words in a column, the chart beside it
      const x0 = Math.max(sl, 14), xr = W - Math.max(sr, 12), bot = H - Math.max(sb, 6), top = Math.max(st, 12), col = 214; P.kind = 'side'; P.brief = true;
      P.head = [hx(x0), top]; P.whenLeft = true; P.when = [x0, top + (bk ? 64 : 56)]; P.words = [x0, top + (bk ? 124 : 118), col]; P.saidY = 36; P.saidW = 74; P.steps = [x0, P.words[1] + 41, col]; P.lines = 120; P.open = 26; P.ext = 24; P.ctl = [x0 - 10, bot - 42, xr - x0 + 10]; const X = x0 + col + 20, yb = P.ctl[1] - 3;
      P.size = [top, 14]; P.time = yb - 7; P.push = [yb - 28, 9]; P.pane = [X, top + 17, xr - X + 2, yb - 28 - 10 - top - 17]; P.mTop = 5; P.mBot = 12; P.axis = xr; P.tick = xr - 51; P.rule = xr - 57; P.spine = P.rule - 146 - 120 * e; P.fig = [P.spine + 11, 130]; P.scan = [P.spine + 72 + 56 * e, 52 + 56 * e]; P.pitch = TASTE.pitch * (1 + 1.4 * e); P.body = TASTE.body * (1 + e); P.wall = 44; P.row = 21; P.figTilt = 23; P.free = [X - 8, top - 4, xr, P.ctl[1] - 2]; P.levels = 3; P.zoomMax = 1.2; P.view = { yaw: -31, ye: 2.95, pitch: 24, pe: 1.55, turn: 14, grow: .2, apart: .14, persp: 1.7, near: [4, 8], far: [-40, 30] };
    } else if (big && W > H * 1.12) {                                          // iPad sideways, Mac, PC, wide screens: the whole session, and the candle under the glass beside it
      const huge = W >= 2200, m = huge ? 48 : W >= 1800 ? 40 : W >= 1300 ? 28 : 22, top = Math.max(st, 20), bot = H - Math.max(sb, 8), z0 = huge ? 560 : W >= 1800 ? 430 : W >= 1300 ? 322 : 270, zw = Math.round(z0 + e * W * .15); P.kind = 'desk'; P.lit = 1.35; P.type = 1.09; P.view = { yaw: -27, ye: 3.55, pitch: 17, pe: 1.9, turn: 12, grow: .16, apart: .138, persp: 1.8, near: [20, -10], far: [-66, 56], face: 1.45 };
      P.head = [hx(m), top]; P.when = [W - m, top]; P.ctl = [m - 10, bot - 48, W - m * 2 + 10]; const lines = W >= 1300 ? 84 : 96; P.words = [m, P.ctl[1] - lines, W >= 1300 ? 470 : 350]; P.atlasX = m + P.words[2] + 40; const x3 = W - m - z0 + (W >= 1300 ? 0 : 0); P.atlasW = Math.min(640, x3 - 36 - P.atlasX); P.steps = [x3, P.words[1] + 7, z0]; P.rec = [x3, P.words[1] + 36, z0];
      P.size = [top + 66, 18]; const y0 = P.size[0] + 21, yb = P.words[1] - 12; P.time = yb - 8; P.push = [yb - 33, 13]; P.pane = [0, y0, W - m - zw - 18, P.push[0] - 14 - y0]; P.mTop = 8; P.mBot = 16;
      const xR = W - m - zw; P.axis = xR - 26; P.tick = P.axis - 54; P.rule = P.tick - 6; P.spine = P.rule - 140; P.fig = [P.spine + 11, 110]; P.levels = 7; P.open = 16; P.wall = 68; P.pitch = Math.max(4, Math.floor((P.spine + zw - z0 - 2) / 157 * dpr) / dpr); P.body = Math.min(3, P.pitch * .5) * (1 + .5 * e); P.pitch *= 1 + 2 * e;
      P.read = { x: xR, w: zw, hw: Math.floor((zw - 34 - 86) / 2), y: P.size[0], y0: P.size[0] + 108, y1: P.push[0] - 14 }; P.scan = [xR + 34 + P.read.hw, P.read.hw]; P.free = [m * .5, top + 60, W - m * .5, P.words[1] - 10]; P.zoomMax = 1.2;
    } else {                                                                   // iPad upright and square windows
      const m = 24, top = Math.max(st, 16), bot = H - Math.max(sb, 10); P.kind = 'tablet'; P.type = 1.05; P.head = [hx(m), top]; P.when = [W - m, top]; P.ctl = [m - 10, bot - 48, W - m * 2 + 10]; P.words = [m, P.ctl[1] - 140, Math.floor((W - m * 3) * .47)]; P.atlasX = m * 2 + P.words[2]; P.atlasW = W - m - P.atlasX; P.steps = [P.atlasX, P.words[1] + 90, P.atlasW]; P.rec = [P.atlasX, P.words[1] + 116, P.atlasW]; P.open = 36;
      P.size = [top + 66, 18]; const y0 = P.size[0] + 21, yb = P.words[1] - 12; P.time = yb - 8; P.push = [yb - 32, 12]; P.pane = [0, y0, W, P.push[0] - 13 - y0]; P.mTop = 8; P.mBot = 16; P.axis = W - 14; P.tick = W - 68; P.rule = W - 74; P.spine = P.rule - 162; P.pitch = Math.max(3, Math.floor(P.spine / 150 * dpr) / dpr) * (1 + 1.6 * e); P.body = Math.min(3.5, P.pitch * .62); P.spine -= 210 * e; P.fig = [P.spine + 12, 140]; P.scan = [P.spine + 82 + 98 * e, 66 + 98 * e]; P.wall = 56; P.figTilt = 40; P.levels = 6; P.free = [12, top + 60, W - 12, P.words[1] - 8]; P.zoomMax = 1.15; P.view = { yaw: -34, ye: 3.1, pitch: 26, pe: 1.42, turn: 15, grow: .2, apart: .135, persp: 1.65, near: [11, 20], far: [-74, 64] };
    }
    P.big = big; return P;
  }

  /* ================================================================ camera: the same sum on the card and here */
  const cam = { x: new Float32Array(4), y: new Float32Array(4), pane: new Float32Array(4), trk: new Float32Array(4), cam: new Float32Array(4), rx: new Float32Array(3), ry: new Float32Array(3), rz: new Float32Array(3), shift: new Float32Array(2), slide: new Float32Array(4), hinge: new Float32Array([1e9, 1, 0]), age: new Float32Array(2), sep: 0, snap: 1, lift: 0 };
  function pose() {
    const t = clamp(V.tilt.c, 0, 1), tn = V.turn.c, d = dpr, pp = L.pane, C = cam, w = L.view || TASTE.view, on = Math.min(1, t / .3 + Math.abs(tn) * 1.4), k = on * on * (3 - 2 * on), R1 = Math.PI / 180, a0 = w.yaw * (1 - Math.pow(1 - t, w.ye || 2)) + w.turn * tn, a = Math.max(-(w.max || 41), a0) * R1, b = w.pitch * (1 - Math.pow(1 - t, w.pe || 1)) * R1, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), grow = k * (1 + (w.grow == null ? .45 : w.grow) * t);
    C.snap = t < .001 && Math.abs(tn) < .001 ? 1 : 0; C.cam[2] = w.persp * Math.max(pp[3], pp[2] * .5) * d; C.sep = w.apart * C.cam[2] * grow; A.k3 = C.snap ? 0 : k; if (L.s0 == null) { L.s0 = L.spine; L.f0 = L.fig[0]; L.c0 = L.scan[0]; } { const dx = C.snap ? 0 : (L.open || 0) * k; L.spine = L.s0 - dx; L.fig[0] = L.f0 - dx; if (!L.read) L.scan[0] = L.c0 - dx; }
    C.rx[0] = ca; C.rx[1] = 0; C.rx[2] = sa; C.ry[0] = sa * sb; C.ry[1] = cb; C.ry[2] = -ca * sb; C.rz[0] = -sa * cb; C.rz[1] = sb; C.rz[2] = ca * cb;
    if (L.read) { const h = a * (w.face == null ? 1 : w.face) * (C.snap ? 0 : 1); C.hinge[0] = L.read.x * d; C.hinge[1] = Math.cos(h); C.hinge[2] = Math.sin(h); } else C.hinge[0] = 1e9;
    for (const z of [1, -1]) { const q = z > 0 ? w.near : w.far, own = z > 0, yc = own ? (V.mid.c - V.rl.c) * V.ppp.c : 0, dy = own ? 0 : q[1], s0 = C.cam[2] / (C.cam[2] - sb * yc), zz = C.sep * z; let s1 = 1, qx = 0, qy = 0;
      for (let i = 0; i < (own ? 5 : 1); i++) { qx = (q[0] * d * grow / s1 - sa * zz) / ca; qy = ((cb * yc * s0 + dy * d * grow) / s1 - sa * sb * qx + ca * sb * zz) / cb - yc; if (own) s1 = C.cam[2] / (C.cam[2] - (ca * cb * zz + sb * (yc + qy) - sa * cb * qx)); }
      C.slide[z > 0 ? 0 : 2] = qx; C.slide[z > 0 ? 1 : 3] = qy; if (own) C.lift = L.read ? (q[1] * d * grow - sa * sb * (q[0] * d * grow - sa * zz) / ca + ca * sb * zz) / cb - qy : 0; }
    C.cam[0] = Math.round(L.spine * d); C.cam[1] = Math.round((pp[1] + pp[3] * .5) * d); C.cam[3] = 1; C.shift[0] = C.shift[1] = 0; if (C.snap) return;
    // the near side of the picture fills the stage, the older side runs away to the left
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; const P = (x, y, z) => { proj(x * d, y * d, z); x0 = Math.min(x0, O[0]); x1 = Math.max(x1, O[0]); y0 = Math.min(y0, O[1]); y1 = Math.max(y1, O[1]); }, yb = pp[1] + pp[3], xs = L.spine - (L.read ? 200 : 60), xn = L.read ? L.read.x + L.read.w : L.scan[0] + L.scan[1];
    P(xs, L.size[0], 0); P(L.axis, pp[1], 0); P(L.axis + 2, yb, 0); P(xs, L.time + 6, 0); P(L.spine, L.time + 6, 0); P(xs, yb, -1); P(L.spine, yb, -1); const rm = pp[1] + pp[3] * .5 + (V.mid.c - V.rc.c) * V.ppp.c / d, rh = V.rh.c * V.ppp.c / d; P(xn, L.read ? L.read.y - 6 + C.lift / d : rm - rh - 3, 1); P(xn, L.read ? L.read.y1 + 6 + C.lift / d : rm + rh + 4, 1); const left = L.read ? Math.max(pp[0], L.first || 0) : null; if (left != null) { P(left, pp[1], 0); P(left, yb, 0); }
    const f = L.free, zf = Math.min(L.zoomMax || 1.14, (f[3] - f[1]) * d / (y1 - y0), left == null ? 9 : (f[2] - f[0]) * d / (x1 - x0)), sX = left == null ? f[2] * d - C.cam[0] - zf * (x1 - C.cam[0]) : (f[0] + f[2]) / 2 * d - C.cam[0] - zf * ((x0 + x1) / 2 - C.cam[0]); C.cam[3] = mix(1, zf, k); C.shift[0] = mix(0, sX, k); C.shift[1] = mix(0, (f[1] + f[3]) / 2 * d - C.cam[1] - zf * ((y0 + y1) / 2 - C.cam[1]), k);
  }
  const O = [0, 0, 1];
  function proj(X, Y, z0) { const C = cam, zi = z0 > 0 ? 0 : 2, za = Math.abs(z0), hu = z0 > 0 && X > C.hinge[0] ? X - C.hinge[0] : 0; if (hu) X = C.hinge[0] + hu * C.hinge[1]; const qx = X + za * C.slide[zi] - C.cam[0], qy = Y + za * C.slide[zi + 1] - C.cam[1], qz = z0 * C.sep + hu * C.hinge[2], x = C.rx[0] * qx + C.rx[1] * qy + C.rx[2] * qz, y = C.ry[0] * qx + C.ry[1] * qy + C.ry[2] * qz, z = C.rz[0] * qx + C.rz[1] * qy + C.rz[2] * qz, s = C.cam[2] / (C.cam[2] - z) * C.cam[3]; O[0] = C.cam[0] + C.shift[0] + x * s; O[1] = C.cam[1] + C.shift[1] + y * s; O[2] = s; return O; }
  const sx = (slot) => cam.x[1] + (slot - cam.x[2]) * cam.x[0], sy = (rel) => cam.y[1] - (rel - cam.y[2]) * cam.y[0];

  /* ================================================================ words on the picture */
  const F = { ax: ['JBM', 10.5, 400, .578], axb: ['JBM', 10.5, 430, .578], fig: ['JBM', 17, 390, .558], big: ['JBM', 20, 390, .55], sm: ['JBM', 11, 400, .575], nm: ['Inter', 11, 400, 0], nmb: ['Inter', 11, 440, 0] }, wid = new Map();
  const fz = (f) => F[f][1] * ((L && L.type) || 1), fkey = (f) => f + dpr + ((L && L.type) || 1), fset = {}; const font = (f) => fset[fkey(f)] || (fset[fkey(f)] = `${F[f][2]} ${fz(f) * dpr}px ${F[f][0]}`), adv = (f) => Math.round(fz(f) * F[f][3] * dpr);
  function width(f, s) { if (F[f][3]) return adv(f) * s.length; const k = fkey(f) + s; let w = wid.get(k); if (w == null) { g.font = font(f); w = Math.ceil(g.measureText(s).width); if (wid.size > 4000) wid.clear(); wid.set(k, w); } return w; }
  function text(f, s, x, y, col) { g.font = font(f); g.fillStyle = col; x = Math.round(x); y = Math.round(y); const a = F[f][3] && adv(f); if (!a) { g.fillText(s, x, y); return; } for (let i = 0; i < s.length; i++) { const q = s[i]; if (q !== ' ') g.fillText(q, x + i * a, y); } }
  /** labels of this frame: rect in device px. runs = [[font, text, colour], ...] on one base line */
  const rects = [], tags = [], labels = [], cols = { n: 0, m: 0, k: 0, i0: -1, a: new Float32Array(900 * 4) }; let gapN = 0, cutN = 0; const gapA = new Float32Array(64 * 6), cutA = new Float32Array(16 * 6);
  const hits = (r, m) => { for (const q of rects) if (r[0] < q[2] + m && r[2] > q[0] - m && r[1] < q[3] + m && r[3] > q[1] - m) return true; return false; };
  /** how much of a rectangle the candles cover, 0..1 */
  function busy(r, own) { let k = 0; const a = cols.a, n = own ? cols.m : cols.n; for (let i = 0; i < n; i++) { const o = i * 4, x0 = Math.min(a[o], a[o + 2]) - 4, x1 = Math.max(a[o], a[o + 2]) + 4; if (x1 < r[0] || x0 > r[2]) continue; const y0 = Math.min(a[o + 1], a[o + 3]), y1 = Math.max(a[o + 1], a[o + 3]); if (y1 > r[1] && y0 < r[3]) k += Math.min(y1, r[3]) - Math.max(y0, r[1]); } return k / ((r[3] - r[1]) * Math.max(1, (r[2] - r[0]) / cam.x[0])); }
  const memo = {}, near = (places, m) => { let b = -1, bd = 26 * dpr; places.forEach((p, i) => { const q = Math.hypot(p[0] - m[0], p[1] - m[1]); if (q < bd) { bd = q; b = i; } }); return b < 0 ? places : [...places.slice(b, b + 4), ...places.slice(Math.max(0, b - 4), b).reverse(), ...places]; };
  const wide = (runs) => { let w = 0; for (const r of runs) w += width(r[0], r[1]) + (r[3] || 0) * dpr; return w; };
  /** a block of lines (each line = runs) at the first free place: [x, y of the first base line, align 0..1]. opt: must (take the least bad place), clear (how much of it candles may cover), gap (cut the picture under it), pad, lead (css px between lines), line (spine rect is ignored) */
  function put(lines, places, opt) {
    opt = opt || {}; if (typeof lines[0][0] === 'string') lines = [lines]; let w = 0, h0 = 0; const lead = (opt.lead || 14) * dpr, n = lines.length; for (const l of lines) w = Math.max(w, wide(l)); for (const r of lines[0]) h0 = Math.max(h0, fz(r[0])); h0 *= dpr; let pick = null, best = 1e9; if (opt.id && !A.still && memo[opt.id]) places = near(places, memo[opt.id]);
    for (const p of places) { const x = p[0] - w * p[2], y = p[1], r = [x, y - h0 * .78, x + w, y + (n - 1) * lead + 2.4 * dpr]; if (r[0] < 3 * dpr || r[2] > (opt.x1 || W * dpr - 3 * dpr) || r[1] < 0 || hits(r, (opt.pad == null ? 3 : opt.pad) * dpr)) continue; const k = opt.clear ? busy(r) : busy([r[0] - 3 * dpr, r[1] - 6 * dpr, r[2] + 3 * dpr, r[3] + 6 * dpr], opt.own); if (k <= (opt.clear || 0)) { pick = [x, y, r, p[2]]; if (opt.id) memo[opt.id] = [p[0], p[1]]; break; } if (opt.must && k < best) { best = k; pick = [x, y, r, p[2]]; } }
    if (!pick) return null; rects.push(pick[2]); tags.push(pick[2]); if (opt.gap !== false && gapN < 64) { const o = gapN++ * 6, q = pick[2], m = 2 * dpr; gapA[o] = q[0] - m; gapA[o + 1] = q[1] - m; gapA[o + 2] = q[2] + m; gapA[o + 3] = q[3] + m; gapA[o + 4] = cam.snap ? 1 : 3 * dpr; gapA[o + 5] = opt.soft ? .84 : 1; }
    if (opt.cut && cam.snap && cutN < 16) { const o = cutN++ * 6, q = pick[2], m = 1.5 * dpr; cutA[o] = q[0] - m; cutA[o + 1] = q[1] - m; cutA[o + 2] = q[2] + m; cutA[o + 3] = q[3] + m; cutA[o + 4] = 1; cutA[o + 5] = 1; }
    lines.forEach((l, i) => { let x = pick[0] + (w - wide(l)) * pick[3]; for (const r of l) { x += (r[3] || 0) * dpr; labels.push(r[0], r[1], x, pick[1] + i * lead, r[2]); x += width(r[0], r[1]); } }); return pick;
  }

  /* ================================================================ one frame's fine lines: axis, levels, ATLAS, the reading */
  const GRID = new Lines(400), DY = new Lines(1600), MID = new Lines(700), NEAR = new Lines(2400), FAN = new Lines(64), WALL = new Lines(900); const LADDER = [.25, .375, .5, .75, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32];
  let S = null, G = null, N = 0; const beamA = new Float32Array(4);

  /** which prices are in view: the candles on screen, ATLAS's goal and exit, the nearest level; the scale is the largest clean step that holds them */
  function fit() {
    const d = dpr, pp = L.pane, iN = N - 1, sl = G.slot, room = (L.spine - pp[0] + (L.brief || !(V.tilt.t > 0 || V.turn.t) ? 0 : 230)) * d / V.pitch.t, s0 = V.now.t - room, v0 = S.last; let lo = 1e9, hi = -1e9;
    for (let i = iN; i >= 0 && sl[i] >= s0; i--) { const b = G.B[i], k = A.flow ? clamp((sl[i] - s0) / 14, 0, 1) : 1; lo = Math.min(lo, mix(v0, b.l, k)); hi = Math.max(hi, mix(v0, b.h, k)); }
    lo = Math.min(lo, S.last); hi = Math.max(hi, S.last); if (S.form) { lo = Math.min(lo, S.form.l); hi = Math.max(hi, S.form.h); } const cl = lo, ch = hi, at = S.atlas; if (at.goal != null && (at.state === 'on' || at.state === 'won')) { if (at.goal > ch - (ch - cl) * 1.7 && at.goal < cl + (ch - cl) * 1.7) { lo = Math.min(lo, at.goal); hi = Math.max(hi, at.goal); } } if (at.stop != null && at.state === 'on' && at.stop > ch - (ch - cl) * 1.5 && at.stop < cl + (ch - cl) * 1.5) { lo = Math.min(lo, at.stop); hi = Math.max(hi, at.stop); }
    { const hold = (v, m) => { if (v != null && v > ch - (ch - cl) * m && v < cl + (ch - cl) * m) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }; if (U && U.plan) { hold(U.plan.at, 1.5); hold(U.plan.stop, 1.5); hold(U.plan.goal, 1.35); } else if (U && U.wait.length) hold(U.wait[0].lvl, 1.3); }
    const mt = (L.mTop == null ? 9 : L.mTop) * d, mb = (L.mBot == null ? 24 : L.mBot) * d, need = hi - lo, avail = pp[3] * d - mt - mb; let k = 0; while (k < LADDER.length - 1 && LADDER[k + 1] * need <= avail) k++; if (LADDER[k] * need > avail) k = 0; let p = LADDER[k] * zoom; if (zoom !== 1) { let bk = 0; for (let i = 0; i < LADDER.length; i++) if (Math.abs(Math.log(LADDER[i] / p)) < Math.abs(Math.log(LADDER[bk] / p))) bk = i; p = LADDER[bk]; }
    if (V.tilt.t > 0 || V.turn.t) p = clamp(avail / need, .25, 12) * zoom; V.ppp.t = p; let mid = (hi + lo) / 2 + (mt - mb) / 2 / p; if (freeY != null) mid += freeY; V.mid.t = V.tilt.t > 0 || V.turn.t ? mid : Math.round(mid * 4) / 4;
  }

  function scales() {
    const d = dpr, pp = L.pane; cam.x[0] = V.pitch.c; cam.x[1] = Math.round(L.spine * d) + .5; cam.x[2] = V.now.c; cam.y[0] = V.ppp.c; cam.y[1] = Math.round((pp[1] + pp[3] / 2) * d) + .5; cam.y[2] = V.tilt.t > 0 || V.turn.t ? V.mid.c - G.base : Math.round((V.mid.c - G.base) * 4) / 4;
    A.x0 = pp[0] - (cam.snap || V.tilt.c <= 0 && !V.turn.c ? 0 : L.ext == null ? 360 : L.ext); cam.pane[0] = A.x0 * d; cam.pane[1] = Math.round(pp[1] * d); cam.pane[2] = (pp[0] + pp[2]) * d; cam.pane[3] = Math.round((pp[1] + pp[3]) * d); cam.trk[0] = Math.round(L.push[0] * d); cam.trk[1] = L.push[1] * d / V.pm.c; cam.trk[2] = Math.round((L.size[0] + L.size[1]) * d); cam.trk[3] = L.size[1] * d / 4.4; cam.age[0] = TASTE.age[0]; cam.age[1] = TASTE.age[1] * (L.ageK || 1); cam.far = [mix(TASTE.age[0], .10, A.k3), mix(TASTE.age[1], 26, A.k3) * (L.ageK || 1)];
  }
    function pushScale() { const s1 = V.now.t, s0 = s1 - (L.spine - L.pane[0]) * dpr / V.pitch.t; let m = 60; for (let i = 0; i < N; i++) if (G.slot[i] >= s0 && G.slot[i] <= s1 + 60 && G.B[i].d != null) m = Math.max(m, Math.abs(G.B[i].d)); V.pm.t = m; }

  /* the contracts traded at each price so far today: one number per recorded price, added up candle by candle, never past the last finished one */
  const PRO = { id: '', n: 0, end: 0, step: 1, lo: 0, a: new Float32Array(0) };
  function volume() {
    const F = G.F, end = N ? G.B[N - 1].t : 0; if (PRO.G !== G || end < PRO.end) { PRO.G = G; PRO.n = 0; PRO.step = F.step; PRO.lo = Math.floor(G.D.lo) - 40; const k = Math.ceil((G.D.hi - PRO.lo + 80) / F.step); if (PRO.a.length !== k) PRO.a = new Float32Array(k); else PRO.a.fill(0); }
    PRO.end = end; const a = PRO.a; while (PRO.n < F.n && F.t[PRO.n] <= end) { const i = PRO.n++, o = Math.round((F.p0[i] - PRO.lo) / F.step); for (let j = 0, k = F.at[i]; j < F.len[i]; j++, k++) if (o + j >= 0 && o + j < a.length) a[o + j] += F.b[k] + F.s[k]; } return PRO.n;
  }
  /** straight on: hairs that grow out of the price scale. In depth the same hairs swing back and stand as a wall at a right angle to the chart, at the scale */
  function wall(yTop, yBot) {
    if (!volume()) return; const d = dpr, a = PRO.a, st = PRO.step, rp = st * cam.y[0], base = G.base, grp = Math.max(1, Math.ceil(2 / rp - .01)), sub = rp >= 4 ? Math.max(1, Math.floor(rp / 3)) : 1, hp = st > 1 ? 0 : -st / 2, i0 = Math.max(0, Math.floor((yBot - PRO.lo) / st)), i1 = Math.min(a.length, Math.ceil((yTop - PRO.lo) / st)), th = A.k3 * Math.PI / 2, x0 = (L.tick + 7) * d - cam.x[1] + .5, C = cam; let mx = 1e-6, best = -1;
    const at = (i) => { let v = 0, n = 0; for (let j = i; j < i + grp && j < a.length; j++, n++) v += a[j]; return n ? v / n : 0; }, s0 = Math.floor(i0 / grp) * grp; for (let i = 0; i < a.length; i += grp) { const v = at(i); if (v > mx) mx = v; } void best;
    const lit = L.lit || 1, full = L.wall * d, cx = Math.cos(th), sz = Math.sin(th) * TASTE.wall[2] * .42, poc = S.profile && S.profile.poc, nowS = C.x[2]; if (full <= 0) return;
    for (let i = s0; i < i1; i += grp) { const v = at(i) / mx; if (v <= 0) continue; const p = PRO.lo + i * st + hp, len = full * v, x1 = x0 + len * cx, z = -len * sz / Math.max(1, C.sep), za = -z, hot = poc != null && p + st * grp > poc + .01 && p < poc + 1.99, k = (TASTE.wall[0] + TASTE.wall[1] * v * v) * lit;
      for (let j = 0; j < sub; j++) { const y = p - base + (j + .5) * st * grp / sub; if (y + base < yBot || y + base > yTop) continue; WALL.add(nowS, x0, y, 0, 0, 0, nowS, x1 - za * C.slide[2], y, -za * C.slide[3], 0, z, 1, hot ? c(WHITE, .95) : c(STEEL, k), hot ? c(WHITE, .5) : c(STEEL, k * .4), 0, 0, 4); } }
  }

  function build() {
    const d = dpr, pp = L.pane, X0 = A.x0, X1 = pp[0] + pp[2], base = G.base, D0 = GRID.clear(), D = DY.clear(), M2 = MID.clear(), E = NEAR.clear(), FN = FAN.clear(), nowS = cam.x[2], at = S.atlas, trd = real(at), tilted = !cam.snap, right = (px) => px * d - cam.x[1] + .5;           // an x in css px as an offset from the spine
    const hl = (B, xa, xb, y, mode, z, col, on, per, col1, w) => B.add(nowS, right(xa), y, 0, mode, z, nowS, right(xb), y, 0, mode, z, w || 1, col, col1 || null, on, per, 4), vl = (B, x, ya, yb, mode, z, col, col1, w) => B.add(nowS, right(x), ya, 0, mode, z, nowS, right(x), yb, 0, mode, z, w || 1, col, col1 || null, 0, 0, 4);
    rects.length = tags.length = labels.length = 0; const ropes = []; gapN = cutN = 0; for (const r of L.hud) rects.push([r[0] * d, r[1] * d, r[2] * d, r[3] * d]);
    // where the candles are on screen, for the words
    cols.n = 0; cols.i0 = -1; const sR = nowS + (X1 - L.spine) * d / cam.x[0]; for (let i = N - 1; i >= 0 && cols.n < 400; i--) { const s = G.slot[i]; if (s > sR) continue; const x = sx(s); if (x < X0 * d - 4) break; if (cols.i0 < 0) cols.i0 = i; const b = G.B[i], o = cols.n++ * 4; let q = proj(x, sy(b.h - base), 0); cols.a[o] = q[0]; cols.a[o + 1] = q[1]; q = proj(x, sy(b.l - base), 0); cols.a[o + 2] = q[0]; cols.a[o + 3] = q[1]; }

    cols.k = cols.n; if (tilted) { const n1 = cols.n; for (let i = 0; i < n1 && cols.n < 890; i++) { const j = cols.i0 - i, b = G.B[j]; if (!b || G.fi[b.t] == null) continue; const o = cols.n++ * 4, x = sx(G.slot[j]); let q = proj(x, sy(b.h - base), -1); cols.a[o] = q[0]; cols.a[o + 1] = q[1]; q = proj(x, sy(b.l - base), -1); cols.a[o + 2] = q[0]; cols.a[o + 3] = q[1]; } }
    const D5 = (j) => G.D.fairAt ? Math.round((G.B[j].t - G.D.t0) / 60) + 2 : j * 5 + 2; cols.m = cols.n; if (!tilted) for (let i = 0; i < cols.m && cols.n < 890; i++) { const j = cols.i0 - i, fp = fairOf(G.D, D5(j)), x = cols.a[i * 4]; if (fp == null) continue; const o = cols.n++ * 4, y = sy(fp - base); cols.a[o] = cols.a[o + 2] = x; cols.a[o + 1] = y - 1.5 * d; cols.a[o + 3] = y + 1.5 * d; }

    /* ---- the instrument itself: price hairlines, hours, ticks */
    const yTop = cam.y[2] + (cam.y[1] - cam.pane[1]) / cam.y[0] + base, yBot = cam.y[2] - (cam.pane[3] - cam.y[1]) / cam.y[0] + base, per = [5, 10, 20, 25, 50, 100, 200, 250, 500].find((q) => q * cam.y[0] / d >= (L.big ? 44 : 50)) || 500, sub = per / (per === 25 || per === 250 ? 5 : 10);
    for (let p = Math.ceil(yBot / per) * per; p <= yTop; p += per) hl(D0, X0, tilted ? L.spine : L.tick + 2, p - base, 0, tilted ? -1 : 0, c(STEEL, TASTE.grid * (tilted ? 2.6 : 1)));
    if (sub * cam.y[0] / d >= 3) for (let p = Math.ceil(yBot / sub) * sub; p <= yTop; p += sub) { const k = Math.round(p / per) * per === p ? 2 : Math.round(p / (per / 2)) * (per / 2) === p ? 1 : 0; hl(D0, L.tick + 5 - [2, 3.4, 5][k], L.tick + 5, p - base, 0, 0, c(STEEL, [.055, .09, .22][k])); }
    WALL.clear(); wall(yTop, yBot);
    const t0 = G.D.t0, sA = Math.max(0, nowS - (L.spine - X0) * d / cam.x[0]); for (let h = Math.ceil(sA / 12) * 12; h <= nowS + 1; h += 12) { const yt = (L.time - 11 - pp[1]) * d; D0.add(h, 0, 0, 0, 1, tilted ? -1 : 0, h, 0, pp[3] * d, 0, 1, tilted ? -1 : 0, 1, c(STEEL, TASTE.grid * (tilted ? 2 : .62)), null, 0, 0, 0); if (sx(h) >= X0 * d) D0.add(h, 0, yt, 0, 1, 0, h, 0, yt + 2.4 * d, 0, 1, 0, 1, c(STEEL, .16), null, 0, 0, 0); }
    // base lines of the two thin tracks: the usual size, and bought = sold
    hl(D0, X0, L.spine, 0, 2, 0, c(STEEL, .035)); hl(D0, X0, L.spine, 1, 3, 0, c(STEEL, .05), 1 * Math.max(1, Math.round(d / 1.5)), 3 * Math.max(1, Math.round(d / 1.5)));

    /* ---- the newest finished candle */
    const i0 = R.i0, b = G.B[i0], s = G.slot[i0], sN = G.slot[N - 1], rd = G.reads[i0], w = ease(R.w), up = b.c >= b.o, q = .125, xs = L.spine + (s - nowS) * cam.x[0] / d, hw = Math.max(cam.x[0] * .5, 3) + 2 * Math.max(1, Math.round(d / 2)), hiR = b.h - base, loR = b.l - base;
    const prev = G.B[R.iF] || b, sF = mix(G.slot[R.iF], s, w), fh = mix(prev.h, b.h, w) - base + q, fl = mix(prev.l, b.l, w) - base - q, body = bodyPx(), bodyR = body > 2 && cam.x[0] >= body + 5 ? body + 2 : body; beamA[0] = fl; beamA[1] = fh; beamA[2] = tilted ? mix(TASTE.beam[0], 1.25, clamp(V.tilt.c * 3, 0, 1)) : TASTE.beam[0]; beamA[3] = TASTE.beam[1];
    
    // the candle in full light, on its own black
    M2.add(s, 0, hiR + q, -2, 0, 0, s, 0, loR - q, 2, 0, 0, hw * 2 - 1, [0, 0, 0, .9], null, 0, 0, 4);
    M2.add(s, 0, hiR + q, 0, 0, 0, s, 0, loR - q, 0, 0, 0, 1, c(WHITE, .95, 1), null, 0, 0, 4); M2.add(s, 0, Math.max(b.o, b.c) + q - base, 0, 0, 0, s, 0, Math.min(b.o, b.c) - q - base, 0, 0, 0, bodyR, c(WHITE, up ? 1.15 : 1.05, 1), null, bodyR > 2 ? (up ? -1 : -3) : 0, 0, 6);
    // the frame: a hair on every side, corners lit
    const fr = c(ICE, .30), co = c(WHITE, 1.25), cn = 2.2 * d, fx = hw + .0, yo = 2 * Math.max(1, Math.round(d / 2)); for (const [y, o] of [[fh, -yo], [fl, yo]]) D.add(nowS, right(X0), y, o, 0, 0, sF, -fx, y, o, 0, 0, 1, c(ICE, .018), c(ICE, .13), 0, 0, 4); for (const e of [-1, 1]) { E.add(sF, e * fx, fh, -yo, 0, 1, sF, e * fx, fl, yo, 0, 1, 1, fr, null, 0, 0, 4); E.add(sF, e * fx, fh, -yo, 0, 1, sF, e * fx, fh, -yo + cn * 1.6, 0, 1, 1, co, null, 0, 0, 4); E.add(sF, e * fx, fl, yo - cn * 1.6, 0, 1, sF, e * fx, fl, yo, 0, 1, 1, co, null, 0, 0, 4); }
    for (const [y, e] of [[fh, -yo], [fl, yo]]) { E.add(sF, -fx, y, e, 0, 1, sF, fx, y, e, 0, 1, 1, fr, null, 0, 0, 4); }
    if (tilted) for (const y of [fh, fl]) { for (const e of [-1, 1]) E.add(sF, e * fx, y, 0, 0, 1, sF, e * fx * .4, y, 0, 0, 0, 1, c(ICE, .34), c(ICE, .10), 0, 0, 4); E.add(sF, 0, y, 0, 0, 0, sF, 0, y, 0, 0, -1, 1, c(ICE, .12), c(ICE, .04), 0, 0, 4); hl(D, xs - 34, xs, y, 0, -1, c(ICE, .0), 0, 0, c(ICE, .14)); }

    /* ---- every trade of that candle, one small mark per contract: sold to the left, bought to the right, each at its own price */
    const fi = G.fi[b.t], Fn = G.F, xc = L.scan[0], hwS = L.scan[1], yF = sy(fh), hasFlow = fi != null && b.d != null; let mx = 1;
    if (tilted && !L.read) E.add(nowS, right(xc), fh, -2 * d, 0, 1, nowS, right(xc), fl, 2 * d, 0, 1, (hwS * 2 + 10) * d, [0, 0, 0, .78 * clamp(V.tilt.c * 4, 0, 1)], null, 0, 0, 6);
    if (hasFlow && !L.read) {
      for (let j = 0, k = Fn.at[fi]; j < Fn.len[fi]; j++, k++) mx = Math.max(mx, Fn.b[k], Fn.s[k]);
      const raw = hwS * d / mx, cp = raw >= 1 ? Math.min(Math.floor(raw), Math.round(2.4 * d)) : raw, on = cp >= 3 ? cp - 1 : 0, rowH = Fn.step * cam.y[0], sub = rowH > 5 ? Math.max(1, Math.floor((rowH - 1) / 3)) : 1, thick = rowH > 5 ? 1 : rowH > 2.5 ? Math.floor(rowH) - 1 : Math.max(1, Math.round(rowH)), gp = Math.max(1, Math.round(d * .7)), oc = right(xc); let lastY = 1e9;
      const pp0 = Fn.p0[fi] - base + (Fn.step > 1 ? Fn.step / 2 : 0); let accB = 0, accS = 0, accN = 0; const group = rowH < (tilted ? 1 : .75) ? Math.ceil(.999 / rowH) : 1;
      for (let j = 0, k = Fn.at[fi]; j < Fn.len[fi]; j++, k++) { accB += Fn.b[k]; accS += Fn.s[k]; accN++; if (accN < group && j < Fn.len[fi] - 1) continue; const y9 = pp0 + (j - (accN - 1) / 2) * Fn.step, bo = accB / accN, so = accS / accN; accB = accS = accN = 0;
        const hs = Math.min(1, so / mx), hb = Math.min(1, bo / mx); for (let u = 0; u < sub; u++) { const y = y9 + (u - (sub - 1) / 2) * Fn.step / (sub + .34); if (so) E.add(nowS, oc - gp, y, 0, 0, 1, nowS, oc - gp - so * cp * w, y, 0, 0, 1, thick, c(CRIM, .15 + .08 * hs), c(CRIM, .36 + 1.4 * Math.pow(hs, .8)), on, cp >= 3 ? cp : 0, 4); if (bo) E.add(nowS, oc + gp, y, 0, 0, 1, nowS, oc + gp + bo * cp * w, y, 0, 0, 1, thick, c(ICE, .10 + .08 * hb), c(ICE, .20 + 1.05 * Math.pow(hb, .8)), on, cp >= 3 ? cp : 0, 4); } }
      void lastY; vl(E, xc, fh, fl, 0, 1, c(STEEL, .16));
    }
    const M5 = hasFlow ? [] : S.minutes.filter((m) => m.t >= b.t && m.t < b.t + 300), five = A.id === LIVE ? M5.length === 5 : M5.length > 1, small = (B, xm, X2, Yv, z, mode, wd) => M5.forEach((m, i) => { const x = right(xm + (i - (M5.length - 1) / 2) * X2), u = m.c >= m.o, y = (v) => mode ? Yv(v) : v - base, bw = Math.max(3, Math.round(wd * d) | 1), put2 = (y0, y1, w1, col, on) => B.add(nowS, x, y0, 0, mode, z, nowS, x, y1, 0, mode, z, w1, col, null, on, 0, 4), e = Math.max(q, .5 / cam.y[0]) * (mode ? 0 : 1); put2(y(m.h) + e, y(m.l) - e, 1, u ? c(ICE, .62 * w) : c(STEEL, .42 * w)); put2(y(Math.max(m.o, m.c)) + e, y(Math.min(m.o, m.c)) - e - (mode ? -1 : 0), bw, u ? c(ICE, .95 * w, 1) : c(STEEL, .62 * w, 1), u ? -1 : -3); });
    if (five && !L.read) small(E, xc, hwS * .42, null, 1, 0, Math.min(6, hwS * .12));
    // top and bottom of the candle carried over to its trades
    const reach = xc + hwS + 2, rope = (B, y, e, x2, y2, k0, k1) => ropes.push([B, sx(sF) + fx, sy(y) + e - pp[1] * d, cam.x[1] + right(x2), y2, k0, k1]); if (!L.read && tilted && (hasFlow || five)) for (const [y, e] of [[fh, -yo], [fl, yo]]) rope(E, y, e, reach, sy(y) + e - pp[1] * d, .20, .06); if (!L.read && !tilted && (hasFlow || five)) for (const y of [fh, fl]) E.add(sF, fx, y, y === fh ? -yo : yo, 0, 1, nowS, right(reach), y, y === fh ? -yo : yo, 0, 1, 1, c(ICE, .16), c(ICE, .05), 0, 0, 4);

    /* ---- the thread of this candle, lit: up to its size mark, down to its push mark. The figures hang on it */
    const Yp = (y) => (y - pp[1]) * d, pX = (x, rel, z) => { const o = proj(x, sy(rel), z); return [o[0], o[1]]; }, pY = (x, y, z) => { const o = proj(x * d, y * d, z); return [o[0], o[1]]; };
    M2.add(s, 0, 0, 0, 3, 0, s, 0, fh, -yo, 0, 0, 1, c(ICE, .30), c(ICE, tilted ? .10 : .22), 0, 0, 4); M2.add(s, 0, fl, yo, 0, 0, s, 0, 0, 0, 2, 0, 1, c(ICE, tilted ? .12 : .22), c(ICE, .12), 0, 0, 4);
    if (rd.size) M2.add(s, 0, 0, 0, 3, 0, s, 0, rd.size * w, 0, 3, 0, 1, c(WHITE, 1.2), null, 0, 0, 4); if (b.d) M2.add(s, 0, 0, 0, 2, 0, s, 0, b.d * w, 0, 2, 0, 1, b.d < 0 ? c(CRIM, 1.5) : c(ICE, 1.1), null, 0, 0, 4);
    if (!tilted) rects.push([(xs - 1) * d, cam.pane[1], (xs + 1) * d, cam.pane[3]]);
    const mv = b.c - b.o, fv = R.from, ro = (q0, z) => fv && R.w < 1 ? mix(q0, z, w) : z, items = [], fx0 = L.fig[0];
    items.push([sgn(mv, f2(Math.round(ro(fv ? fv.mv : mv, mv) * 4) / 4)), Math.abs(mv) === 1 ? 'point' : 'points']); if (rd.size != null) items.push([ro(fv ? fv.size : rd.size, rd.size).toFixed(1) + TIMES, 'the usual size']); if ((!tilted || L.read || !hasFlow) && b.v > 0) items.push([K.n0(ro(fv ? fv.v : b.v, b.v)), 'contracts']);
    /* where the figures stand: in the free room over or under the candle, nearest first, never across a line of the trade or the last price. Too little room: closer rows, then fewer figures (the sentence says them then) */
    let qy = yF / d, ry = sy(fl) / d, ky = 1; if (tilted && !L.read) { ry = pY(xc, sy(fl) / d, 1)[1] / d; qy = pY(xc, yF / d, 1)[1] / d; ky = O[2]; }
    const lean = tilted && !L.read && hasFlow ? clamp((pY(xc - hwS, yF / d, 1)[1] - pY(xc + hwS, yF / d, 1)[1]) / d / ky, 0, 20) : 0, ex1 = !tilted || !hasFlow ? 0 : Math.max(14, lean), ex2 = !tilted || !hasFlow ? 0 : Math.max(6, lean), sH = hasFlow ? (tilted ? 49 : 50) : 34, st0 = L.row || (tilted ? L.figTilt || 40 : 43), whole = !tilted && L.kind === 'phone' && hasFlow;
    let above = true, one = !!L.row, yy = 0, ex = 0, fd = 1; if (!L.read) {
      const top = tilted ? L.free[1] + 5 : cam.pane[1] / d + 3, bot = tilted ? L.free[3] - 2 : cam.pane[3] / d - 2, bars = [], rooms = []; for (const v of at.state === 'on' && trd ? [at.entry, at.goal, at.stop, S.last] : [S.last]) { if (v == null) continue; const y0 = tilted ? pX(fx0 * d, v - base, 0)[1] / d : sy(v - base) / d, y1 = tilted ? pX((xc + hwS) * d, v - base, 0)[1] / d : y0; bars.push([Math.min(y0, y1) - 6, Math.max(y0, y1) + 6]); } bars.sort((p1, p2) => p1[0] - p2[0]);
      const free = (lo, hi, up2) => { let y = lo; const o = []; for (const q of bars) { if (q[1] <= y || q[0] >= hi) continue; o.push([y, q[0], up2]); y = Math.max(y, q[1]); } o.push([y, hi, up2]); if (up2) o.reverse(); o.forEach((q, i) => { q[3] = i; q[4] = up2 ? qy - q[1] : q[0] - ry + 24; if (q[1] > q[0]) rooms.push(q); }); }; free(top, qy - 11 * ky, true); free(ry + 12 * ky, bot, false); rooms.sort((p1, p2) => p1[4] - p2[4]);
      const fits = (n, st, r) => (n * st + sH + (r[2] ? st === st0 && !L.row ? ex1 : ex2 : 0)) * ky <= r[1] - r[0]; let got = null; const was = A.spot; if (was && A.fast && was.of === items.length) { const r = rooms.find((q) => q[2] === was.up && q[3] === was.k); if (r && fits(was.n, was.st, r)) got = [was.n, was.st, r]; }
      const all = items.length, low = hasFlow ? 0 : 1, look = (list, n, st) => { if (!got) { const r = list.find((q) => fits(n, st, q)); if (r) got = [n, st, r]; } }, less1 = (list) => { for (let n = all - 1; n >= low; n--) if (!whole || !n) look(list, n, 21); }, close = rooms.filter((q) => q[4] < 90); look(close, all, st0); if (!whole) look(close, all, 21); less1(close); look(rooms, all, st0); if (!whole) look(rooms, all, 21); less1(rooms);
      if (!got) { const u = qy - top >= bot - ry; got = [hasFlow ? 0 : 1, 21, u ? [top, qy - 11 * ky, true, 0] : [ry + 12 * ky, bot, false, 0]]; } const [n, st, r] = got, spot = { up: r[2], k: r[3], n, st, of: items.length }; if (was && !A.still && !A.snapAll && (was.up !== spot.up || was.k !== spot.k || was.n !== n || was.st !== st)) A.fade = 0; A.spot = spot; if (A.still) A.fade = 1; fd = A.fade = clamp((A.fade == null ? 1 : A.fade) + (A.dt || 0) * (A.fly ? -9 : 5), 0, 1); if (fd < 1 && !A.fly) A.dirty = true;
      items.length = n; above = r[2]; one = !!L.row || st === 21 && st0 !== 21; ex = !above ? 0 : one ? ex2 : ex1; const at1 = (v) => { if (!tilted) return v; let y = yF / d + (v - qy) / ky; for (let i = 0; i < 3; i++) y += (v - pY(xc, y, 1)[1] / d) / O[2]; return y; }; yy = above ? at1(r[1]) - (n * st + sH + ex) : at1(r[0]); } else fd = A.fade = A.still ? 1 : clamp((A.fade == null ? 1 : A.fade) + (A.dt || 0) * (A.fly ? -9 : 5), 0, 1);
    const step = one ? 21 : st0, ink2 = (q) => fd >= 1 ? q : q + Math.round(fd * 255).toString(16).padStart(2, '0'); if (one && tilted && L.kind === 'phone') for (const it of items) if (it[1] === 'the usual size') it[1] = 'usual size';
    const figures = () => { A.figs = 0; for (const it of items) { const o = pY(fx0, yy + 15, 1); E.add(nowS, right(fx0 - 11), Yp(yy + 9), 0, 1, 1, nowS, right(fx0 - 4), Yp(yy + 9), 0, 1, 1, 1, c(ICE, .5 * fd), c(ICE, .18 * fd), 0, 0, 4); put(one ? [['fig', it[0], ink2(INK.white)], ['nm', it[1], ink2(INK.grey), 6]] : [[['fig', it[0], ink2(INK.white)]], [['nm', it[1], ink2(INK.grey)]]], [[o[0], o[1], 0]], { must: true, clear: 9, gap: tilted, cut: true }) && A.figs++; yy += step; } };
    // 40 steps: every step is one fortieth of the candle's contracts, sold from the left, bought from the right; over them the two numbers, each with its word
    const forty = () => { if (!hasFlow) { if (b.forming) { yy += sH; return; } const o = pY(fx0, yy + 13, 1); put([[['nm', 'Bought and sold', ink2(INK.dim)]], [['nm', 'not recorded', ink2(INK.dim)]]], [[o[0], o[1], 0]], { must: true, clear: 9, gap: tilted, lead: 14, cut: true }); yy += sH; return; } yy += ex; const sR = ro(fv ? fv.s : b.s, b.s), nS = Math.round(sR / Math.max(1, sR + ro(fv ? fv.b : b.b, b.b)) * 40), sp = Math.max(2, Math.round(hwS * 2 * d / 40)), x0 = Math.round(xc * d - 20 * sp), yA = Yp(yy + 30), yB = Yp(yy + 37); if (cam.snap && cutN < 16) cutA.set([x0 - 2 * d, (yy + 27) * d, x0 + 40 * sp + 2 * d, (yy + 42) * d, 1, 1], cutN++ * 6); for (let k = 0; k < 40; k++) { if (!A.fast && k / 40 > w * 1.02) break; const sold = k < nS, o = x0 + k * sp - cam.x[1] + .5; E.add(nowS, o + Math.floor(sp / 2), yA, 0, 1, 1, nowS, o + Math.floor(sp / 2), yB + (k === nS - 1 || k === nS ? 3 * d : 0), 0, 1, 1, Math.max(1, Math.round(d / 1.6)), sold ? c(CRIM, .95 * fd) : c(ICE, .62 * fd), null, 0, 0, 4); }
      const xL = x0 / d, xR = (x0 + 40 * sp) / d, o = { must: true, clear: 9, gap: tilted, pad: 0, lead: 13.5, cut: true }, tight = !tilted && width('sm', K.n0(sR)) + width('sm', K.n0(ro(fv ? fv.b : b.b, b.b))) > (xR - xL - 9) * d ? 4 * d : 0, side2 = (v, word, col, al) => { const x = al ? xR : xL, y = Math.min(pY(x, yy + 30, 1)[1], pY(al ? x - 38 : x + 38, yy + 30, 1)[1]) - 5 * d, X = pY(x, yy + 24, 1)[0], q2 = pY(x, yy + 40, 1), low = Math.max(q2[1], pY(al ? x - 60 : x + 60, yy + 40, 1)[1]) + 10 * d, n1 = ['sm', K.n0(v), ink2(col)]; put([[n1], [['nm', word, ink2(INK.grey)]]], [[X + (al ? tight : -tight), y - 13.5 * d, al], [X, y - 13.5 * d, al]], o) || put([[n1, ['nm', word, ink2(INK.grey), 4]]], [[X, y, al], [q2[0], low, al]], o); };
      side2(sR, 'sold', INK.sold, 0); side2(ro(fv ? fv.b : b.b, b.b), 'bought', INK.ice, 1); yy += sH; };
    /* the same candle, enlarged: one row for every price it traded, one mark for every contract, sold to the left and bought to the right */
    const glass = () => {
      const lf = tilted ? cam.lift / d : 0, Z = lf ? { ...L.read, y: L.read.y + lf, y0: L.read.y0 + lf, y1: L.read.y1 + lf } : L.read, pr = hasFlow ? Fn.step : .25, pF = hasFlow ? Fn.p0[fi] : b.l, nF = hasFlow ? Fn.len[fi] : 0, p0 = Math.min(pF, pF - Math.ceil((pF - b.l) / pr - 1e-6) * pr), n = Math.max(hasFlow ? Math.round((pF - p0) / pr) + nF : 1, Math.ceil((b.h - p0) / pr - 1e-6) + 1), jF = Math.round((pF - p0) / pr), top = p0 + (n - 1) * pr, room = (Z.y1 - Z.y0) * d, kr = clamp(Math.floor(room / n), 1, Math.max(Math.round(4 * d), Math.ceil(.62 * room / n))), grp = Math.max(1, Math.ceil(n * kr / room)), hL = n * kr / grp, hp = pr > 1 ? pr / 2 : 0;
      const yc = (sy(fh) + sy(fl)) / 2 - pp[1] * d, y0 = Math.round(clamp(yc - hL / 2, (Z.y0 - pp[1]) * d, (Z.y1 - pp[1]) * d - hL)), LY = (price) => y0 + ((top - price) / pr + .5) * kr / grp, H = (xa, xb, y, col, col1, on, per, wd) => E.add(nowS, right(xa), y, 0, 1, 1, nowS, right(xb), y, 0, 1, 1, wd || 1, col, col1 || null, on, per, 4), U = (x, ya, yb, col, col1, wd) => E.add(nowS, right(x), ya, 0, 1, 1, nowS, right(x), yb, 0, 1, 1, wd || 1, col, col1 || null, 0, 0, 4), yA = LY(top) - kr / 2, yB = LY(p0) + kr / 2, xR = Z.x, xm = xR + 13;
      const back = tilted ? .82 * clamp(V.tilt.c * 4, 0, 1) : 0; if (back) E.add(nowS, right(xR + Z.w / 2), (Z.y - 6 - pp[1]) * d, 0, 1, 1, nowS, right(xR + Z.w / 2), yB + 8 * d, 0, 1, 1, (Z.w + 16) * d, [0, 0, 0, back], null, 0, 0, 6);
      // from the small candle to the large one
      for (const [y, e, yy2] of [[fh, -yo, yA - 2 * d], [fl, yo, yB + 2 * d]]) rope(FN, y, e, xR, yy2, .28, .16);
      U(xR, (Z.y - pp[1]) * d, yA - 2 * d, c(ICE, .05), c(ICE, .20)); U(xR, yA - 2 * d, yB + 2 * d, c(ICE, .34)); H(xR, xR + Z.w - 62, yA - 2 * d, c(ICE, .20), c(ICE, .04)); H(xR, xR + Z.w - 62, yB + 2 * d, c(ICE, .20), c(ICE, .04));
      // the candle itself: a hair from high to low, and its body as one small dash per price
      U(xm, LY(b.h), LY(b.l), c(WHITE, .8)); { const o1 = Math.max(b.o, b.c), o2 = Math.min(b.o, b.c), st = Math.max(pr, pr * Math.ceil(2 * d / kr) * grp); for (let v = o2; v <= o1 + 1e-6; v += st) H(xm - 4, xm + 4, LY(v), c(up ? WHITE : STEEL, up ? .55 : .30)); for (const e of [-4, 4]) U(xm + e, LY(o1), LY(o2), c(ICE, .5)); H(xm - 4, xm + 4, LY(b.o), c(WHITE, .8)); H(xm - 7, xm + 7, LY(b.c), c(WHITE, 1.5)); }
      const xL0 = xc, hwL = Z.hw, xT = xR + Z.w; let best = 0, bk = -1;
      if (hasFlow) {
        for (let j = jF, k = Fn.at[fi]; j < jF + nF; j++, k++) { mx = Math.max(mx, Fn.b[k], Fn.s[k]); const v = Fn.b[k] + Fn.s[k]; if (v > best) { best = v; bk = j; } }
        const raw = hwL * d / mx, cp = raw >= 1 ? Math.min(Math.floor(raw), Math.round(4 * d)) : raw, on = cp >= 3 ? cp - Math.max(1, Math.round(cp / 5)) : 0, sub = kr >= (pr > 1 ? 5 : 4 * d + 1) ? Math.max(2, Math.floor(kr / (pr > 1 ? 3 : 2 * d))) : 1, thick = sub > 1 ? 1 : kr >= 3 ? kr - Math.max(1, Math.round(kr / 4)) : 1, gp = 1.5; let aB = 0, aS = 0, aN = 0;
        for (let j = jF, k = Fn.at[fi]; j < jF + nF; j++, k++) { aB += Fn.b[k]; aS += Fn.s[k]; aN++; if (aN < grp && j < jF + nF - 1) continue; const y9 = LY(p0 + (j - (aN - 1) / 2) * pr), bo = aB / aN, so = aS / aN, hs = Math.min(1, so / mx), hb = Math.min(1, bo / mx), ww = clamp(w * 1.7 - (n - j) / n * .7, 0, 1); aB = aS = aN = 0;
          for (let u = 0; u < sub; u++) { const y = y9 + (sub > 1 ? (u - (sub - 1) / 2) * 3 : 0); if (so) E.add(nowS, right(xL0 - gp), y, 0, 1, 1, nowS, right(xL0 - gp) - so * cp * ww, y, 0, 1, 1, thick, c(CRIM, .16 + .10 * hs), c(CRIM, .38 + 1.35 * Math.pow(hs, .8)), on, cp >= 3 ? cp : 0, 4); if (bo) E.add(nowS, right(xL0 + gp), y, 0, 1, 1, nowS, right(xL0 + gp) + bo * cp * ww, y, 0, 1, 1, thick, c(ICE, .11 + .08 * hb), c(ICE, .22 + 1.05 * Math.pow(hb, .8)), on, cp >= 3 ? cp : 0, 4); } }
        U(xL0, yA, yB, c(STEEL, .16));
      }
      else { if (five) small(E, xL0, hwL * .3, LY, 1, 1, Math.min(9, hwL * .075)); const o = pY(xR + 11, Z.y + 63, 1); put([['nm', five ? 'Its five minutes. Bought and sold were not recorded.' : b.forming ? 'Still open.' : 'Bought and sold were not recorded.', ink2(INK.dim)]], [[o[0], o[1], 0]], { must: true, clear: 9, gap: false }); }
      // its own small scale at the right: high, low, the price with the most contracts, and round prices between
      const tagR = (v, f, col, t2) => { const y = LY(v), e = pY(tilted ? xT - 58 : xT, y / d + pp[1], 1); if (tilted) e[0] += 6 * d; return put(t2 ? [[[f, K.px(v), ink2(col)]], [['nm', t2, ink2(INK.grey)]]] : [[f, f === 'ax' ? K.n0(v) : K.px(v), ink2(col)]], [[e[0], e[1] + 3.8 * d, tilted ? 0 : 1]], { clear: 9, pad: 2, gap: false, lead: 13 }); };
      { tagR(b.h, 'axb', INK.ice); tagR(b.l, 'axb', INK.ice); if (bk >= 0) { const v = p0 + bk * pr + hp, k = Fn.at[fi] + bk - jF; if (tagR(v, 'axb', INK.white, `${best} contracts`)) H(xL0 + 4 + Fn.b[k] * Math.min(Math.floor(hwL * d / mx), Math.round(4 * d)) / d, xT - 58, LY(v), c(ICE, .22), c(ICE, .06), d, 3 * d); }
        const stp = [1, 2, 5, 10, 20, 25, 50, 100].find((q2) => q2 / pr * kr / grp / d >= 30) || 100; for (let v = Math.ceil(b.l / stp) * stp; v <= b.h; v += stp) if (tagR(v, 'ax', INK.dim)) H(xT - 62, xT - 58, LY(v), c(STEEL, .22)); }
      // the figures over it, and the forty steps
      const cw = [0, .335, .69], wd = (it) => Math.max(width('big', it[0]), width('nm', it[1])) / d + 18; for (let i = 1; i < items.length; i++) cw[i] = Math.max(cw[i], cw[i - 1] + wd(items[i - 1]) / (Z.w - 11)); items.forEach((it, i) => { const x = xR + 11 + (Z.w - 11) * cw[i], o = pY(x, Z.y + 17, 1); put([[['big', it[0], ink2(INK.white)]], [['nm', it[1], ink2(INK.grey)]]], [[o[0], o[1], 0]], { must: true, clear: 9, gap: false, lead: 16 }); }); H(xR + 1, xR + 7, (Z.y + 10 - pp[1]) * d, c(ICE, .5), c(ICE, .18));
      if (hasFlow) { const sR = ro(fv ? fv.s : b.s, b.s), nS = Math.round(sR / Math.max(1, sR + ro(fv ? fv.b : b.b, b.b)) * 40), sp = Math.max(2, Math.floor(hwL * 2 * d / 40)), x0 = Math.round(xL0 * d - 20 * sp), y1 = (Z.y + 72 - pp[1]) * d, y2 = y1 + 8 * d; for (let k = 0; k < 40; k++) { if (!A.fast && k / 40 > w * 1.02) break; const o = (x0 + k * sp + Math.floor(sp / 2)) / d, sold = k < nS; U(o, y1, y2 + (k === nS - 1 || k === nS ? 4 * d : 0), sold ? c(CRIM, .95) : c(ICE, .62), null, Math.max(1, Math.round(d / 1.6))); }
        const oL = pY(x0 / d, Z.y + 63, 1), oR = pY((x0 + 40 * sp) / d, Z.y + 63, 1), o = { must: true, clear: 9, gap: false }; { put([['sm', K.n0(ro(fv ? fv.s : b.s, b.s)), ink2(INK.sold)], ['nm', 'sold', ink2(INK.grey), 5]], [[oL[0], oL[1], 0]], o); const oQ = pY((x0 + 40 * sp) / d - 84, Z.y + 63, 1); put([['sm', K.n0(ro(fv ? fv.b : b.b, b.b)), ink2(INK.ice)], ['nm', 'bought', ink2(INK.grey), 5]], [[oR[0], Math.min(oR[1], oQ[1]) - (tilted ? 2 * d : 0), 1], [oR[0], oR[1] + 34 * d, 1]], o); } }
    };
    const yy0 = yy, g0 = tags.length, l0 = labels.length, e0 = E.n; A.figs = 0; if (L.read) glass(); else if (above) { figures(); forty(); } else { forty(); figures(); } if (fd <= 0) { tags.length = g0; labels.length = l0; if (!L.read) E.n = e0; }
    if (!L.read && tilted) { const xa = fx0 - 8, xb = xc + hwS, yB = Math.max(yy, sy(fl) / d); for (let i = 0; i < 4; i++) { const u0 = mix(xa, xb, i / 4), u1 = mix(xa, xb, (i + 1) / 4), p0 = pY(u0, yy0 - 6, 1), p1 = pY(u1, yy0 - 6, 1), q0 = pY(u0, yB, 1), q1 = pY(u1, yB, 1); rects.push([Math.min(p0[0], q0[0]), Math.min(p0[1], p1[1]) - 3 * d, Math.max(p1[0], q1[0]), Math.max(q0[1], q1[1])]); } }

    /* ---- ATLAS: the sale, the stop, the goal, and a ruler of how far price has come and has to go */
    const lp = S.last - base, yl = L.tick, onT = at.state === 'on', seen = (v) => v <= yTop && v >= yBot, cut = (v) => clamp(v, yBot, yTop) - base; if (trd) {
      const se = at.openedAt ? (at.openedAt - t0) / 300 : nowS, dim = onT ? 1 : .5, xr = L.rule; D.add(se, 0, at.entry - base, 0, 0, 0, nowS, right(yl - 4), at.entry - base, 0, 0, 0, 1, c(ICE, .20 * dim), null, 0, 0, 0); if (onT && at.stop != null && at.stop !== at.entry) { const be = at.trade && at.trade.be && at.stop === at.trade.be.px ? (at.trade.be.t - t0) / 300 : se; D.add(be, 0, at.stop - base, 0, 0, 0, nowS, right(yl - 4), at.stop - base, 0, 0, 0, 1, c(CRIM, .55), null, d, 3 * d, 0); }
      D.add(se, 0, at.goal - base, 0, 0, 0, nowS, right(yl - 4), at.goal - base, 0, 0, 0, 1, c(ICE, .34 * dim), null, 0, 0, 0); D.add(se, 0, at.entry - base, -3 * d, 0, 0, se, 0, at.entry - base, 3 * d, 0, 0, 1, c(WHITE, .9 * dim), null, 0, 0, 0);
      if (onT) { const dir = at.goal > at.entry ? 1 : -1, len = Math.abs(at.goal - at.entry), sub2 = [1, 2, 5, 10, 25, 50].find((z) => z * cam.y[0] / d >= 3) || 50, done = (S.last - at.entry) * dir; for (let k = 0; k <= len + .01; k += sub2) { if (!seen(at.entry + dir * k)) continue; const y = at.entry + dir * k - base, long = Math.round(k / sub2) % 10 === 0 ? 2 : Math.round(k / sub2) % 5 === 0 ? 1 : 0, past = k <= done; hl(M2, xr - [2, 3.4, 5][long], xr, y, 0, 0, past ? c(ICE, [.16, .26, .5][long]) : c(ICE, [.05, .08, .14][long])); }
        if (done > 0) vl(M2, xr, cut(at.entry), cut(S.last), 0, 0, c(ICE, .26), c(WHITE, .7)); vl(M2, xr, cut(done > 0 ? S.last : at.entry), cut(at.goal), 0, 0, c(ICE, .12), seen(at.goal) ? null : c(ICE, .02)); if (seen(at.goal)) hl(M2, xr - 7, xr + 3, at.goal - base, 0, 0, c(WHITE, .9)); }
    }
    const pl = U && U.plan, wt = U && !pl && U.wait || [], from = (v) => { const l = S.levels.find((q2) => Math.abs(q2.px - v) < .01); return l ? Math.max(0, (l.from - t0) / 300) : nowS - 42; };
    for (const [v, lvl] of pl ? [[pl.at, pl.lvl]] : wt.map((q2) => [q2.lvl, q2.lvl])) if (seen(v)) { const s8 = from(lvl); D.add(s8, 0, v - base, 0, 0, 0, nowS, right(yl - 4), v - base, 0, 0, 0, 1, c(ICE, .10), c(ICE, .42), 0, 0, 0); hl(M2, L.rule - 7, L.rule + 3, v - base, 0, 0, c(WHITE, .95)); }
    if (pl && pl.stop != null) { const xr = L.rule, dash = (v, col) => { if (seen(v)) D.add(nowS, right(xr - (L.read ? 60 : 30)), v - base, 0, 0, 0, nowS, right(yl + 3), v - base, 0, 0, 0, 1, c(col, col === CRIM ? .5 : .12), c(col, col === CRIM ? 1.1 : .5), 2 * d, 5 * d, 4); }; dash(pl.stop, CRIM); if (pl.goal != null) dash(pl.goal, ICE);
      const len = Math.abs((pl.goal == null ? pl.at : pl.goal) - pl.stop), up = pl.dr, sub2 = [1, 2, 5, 10, 25, 50].find((z) => z * cam.y[0] / d >= 3) || 50; for (let k = 0; k <= len + .01; k += sub2) { const v = pl.stop + up * k; if (!seen(v)) continue; const n = Math.round(k / sub2), long = n % 10 === 0 ? 2 : n % 5 === 0 ? 1 : 0, bad = (v - pl.at) * up < 0; hl(D, xr - [2, 3.4, 5][long], xr, v - base, 0, 0, bad ? c(CRIM, [.3, .42, .7][long]) : c(ICE, [.05, .08, .16][long])); } }
    /* ---- last price: the brightest thing in the picture is one small point */
    const lastS = S.form ? Math.min(sN + 1.6, (S.form.t - t0) / 300 + .5) : sN, old = A.stale; M2.add(lastS, 0, lp, 0, 0, 0, nowS, right(yl + 4), lp, 0, 0, 0, 1, c(WHITE, old ? .16 : .42), c(WHITE, old ? .12 : .30), d, 3 * d, 4);
    if (S.form) { const fm = S.form, u2 = fm.c >= fm.o; M2.add(lastS, 0, fm.h - base + q, 0, 0, 0, lastS, 0, fm.l - base - q, 0, 0, 0, 1, c(ICE, .5, 1), null, 0, 0, 4); M2.add(lastS, 0, Math.max(fm.o, fm.c) + q - base, 0, 0, 0, lastS, 0, Math.min(fm.o, fm.c) - q - base, 0, 0, 0, body, u2 ? c(ICE, .8, 1) : c(ICE, .5, 1), null, body > 2 ? (u2 ? -1 : -3) : 0, 0, 6); }
    const pt = Math.max(2, Math.round(d)); M2.add(lastS, 0, lp, -pt / 2, 0, 0, lastS, 0, lp, pt / 2, 0, 0, pt, c(WHITE, old ? .8 : TASTE.point), null, 0, 0, 4);

    /* ---- words: most important first, whatever finds no clean dark place is left out */
    const ax = L.axis * d, spots = (rel, xa, xb, st, dy) => { const o = []; for (const y of dy) for (let x = xa; st > 0 ? x <= xb : x >= xb; x += st) { const e = pX(x * d, rel, 0); o.push([e[0], e[1] + y * d, 0]); } return o; }, xg = fx0;
    const xLim = Math.min(W * d - 5 * d, (L.free[2] + 4) * d), beside = (run, rel) => { const e = pX((L.tick + 5) * d, rel, 0); return [Math.min(e[0] + 7 * d, xLim - width(run[0], run[1])), e[1] + 3.7 * d, 0]; };
    const tag = (v, col, o, word, up) => { const run = ['axb', K.px(v), col], e = pX(ax, v - base, 0); const q = beside(run, v - base), h = word && up ? 12.5 * d : 0, l = [[run]]; if (word) l[up ? 'unshift' : 'push']([['nm', word, INK.grey]]); return put(l, tilted ? L.read ? [[q[0], q[1] - h, 0]] : [[q[0], q[1] - h, 0], [xLim - width(run[0], run[1]), q[1] - h, 0]] : [[e[0], e[1] + 3.7 * d - h, 1]], o || { clear: 9, pad: 1, lead: 12.5 }); }; let tagG = null, tagE = null; tag(S.last, old ? INK.grey : INK.white, { must: true, clear: 9, pad: 0 }); if (trd) { if (seen(at.goal)) tagG = tag(at.goal, INK.ice); const iE = labels.length; if (seen(at.entry)) tagE = tag(at.entry, INK.grey); if (tagE) tagE.i = iE; if (onT && at.stop !== at.entry && seen(at.stop)) tag(at.stop, INK.crim, null, 'Stop', at.stop > at.entry); }
    if (pl) { if (seen(pl.at)) tag(pl.at, INK.ice, { clear: 9, pad: 0 }); const two = (v, word, usd, col, up) => { if (v == null || usd == null || !seen(v)) return; const q2 = beside(['axb', K.px(v)], v - base), l = [['nm', word, col === INK.crim ? INK.crim : INK.grey], ['sm', K.usd(usd), col, 4]], num = [['axb', K.px(v), col === INK.crim ? INK.crim : INK.grey]], x = tilted ? q2[0] : (L.axis) * d, al = tilted ? 0 : 1; put(up ? [l, num] : [num, l], [[x, q2[1] - (up ? 12.5 * d : 0), al]], { clear: 9, pad: 1, lead: 12.5 }) || put([l], [[x, q2[1], al], [x, q2[1] + (up ? -6 : 6) * d, al], [x, q2[1] + (up ? -12 : 12) * d, al]], { clear: 9, pad: 1 }); }; two(pl.stop, 'Risk', pl.risk, INK.crim, pl.stop > pl.at); two(pl.goal, 'Goal', pl.win, INK.ice, pl.goal > pl.at); } for (const q2 of wt) if (seen(q2.lvl)) tag(q2.lvl, INK.ice, { clear: 9, pad: 0 });
    if (!tilted) rects.push([L.spine * d, sy(lp) - 2 * d, (yl - 2) * d, sy(lp) + 2 * d]); if (!tilted && onT) rects.push([(L.rule - 6) * d, Math.min(sy(cut(at.entry)), sy(cut(at.goal))) + 4 * d, (L.rule + 1) * d, Math.max(sy(cut(at.entry)), sy(cut(at.goal))) - 4 * d]); if (!tilted && hasFlow && !L.read) rects.push([(xc - hwS) * d, sy(fh), (xc + hwS) * d, sy(fl)]);
    if (tilted) { const line3 = (xa, ya, za, xb, yb, zb, m, my) => { if (my == null) my = m; const n = 12; for (let i = 0; i < n; i++) { const f0 = i / n, f1 = (i + 1) / n, a0 = pY(mix(xa, xb, f0), mix(ya, yb, f0), mix(za, zb, f0)), a1 = pY(mix(xa, xb, f1), mix(ya, yb, f1), mix(za, zb, f1)); rects.push([Math.min(a0[0], a1[0]) - m, Math.min(a0[1], a1[1]) - my, Math.max(a0[0], a1[0]) + m, Math.max(a0[1], a1[1]) + my]); } }, yh = sy(fh) / d, yk = sy(fl) / d; line3(xs, L.size[0], 0, xs, L.push[0], 0, d); line3(xs, yh, 1, xs, yk, 1, 3 * d); line3(xs, yh, 1, xs, yh, 0, d); line3(xs, yk, 1, xs, yk, 0, d); if (hasFlow && !L.read) for (const k of [-.9, -.5, 0, .5, .9]) line3(xc + hwS * k, yh, 1, xc + hwS * k, yk, 1, hwS * .25 * d, 1); if (onT) line3(L.rule, sy(cut(at.entry)) / d, 0, L.rule, sy(cut(at.goal)) / d, 0, d); }

    if (trd) {
      const se = at.openedAt ? sx((at.openedAt - t0) / 300) / d : 20, eY = at.entry - base, gY = at.goal - base;
      { const w1 = at.side < 0 ? 'ATLAS sold' : 'ATLAS bought', x1 = tilted ? pX((L.rule - 6) * d, eY, 0)[0] : (L.rule - 7) * d, P1 = !seen(at.entry) ? [] : [...spots(eY, Math.max(16, se + 3), L.spine - 40, 2, [-5, 13]), ...spots(eY, xg, xg + 24, 4, [-5, 13])]; (!tilted && put([['nm', w1, INK.ice], ['sm', K.px(at.entry), INK.ice, 5]], P1, { clear: 0, x1, id: 'sold' })) || put([['nm', w1, INK.ice]], P1, { clear: 0, soft: tilted, x1, id: 'sold' }) || tagE && put([['nm', w1, INK.grey]], (S.last < at.entry ? [-12.5, 12.5] : [12.5, -12.5]).map((dy) => [tilted ? tagE[2][0] : tagE[2][2], tagE[1] + dy * d, tilted ? 0 : 1]), { clear: 99, pad: .5 }) || tagE && put([['nm', at.side < 0 ? 'Sold' : 'Bought', INK.grey]], (S.last < at.entry ? [-12.5, 12.5] : [12.5, -12.5]).map((dy) => [tilted ? tagE[2][0] : tagE[2][2], tagE[1] + dy * d, tilted ? 0 : 1]), { clear: 99, pad: .5 }) || tagE && (labels[tagE.i + 1] = ''); }
      if (onT) { const far = Math.abs(at.goal - S.last), up = at.goal > S.last, inV = seen(at.goal), gv = inV ? gY : (up ? yTop : yBot) - base, dn = inV ? !up : up, G1 = [['nm', 'Goal', INK.grey], ['sm', K.usd(at.win), INK.ice, 5]], G2 = [['sm', f2(far), INK.white], ['nm', 'points to go', INK.grey, 4]], G3 = [['sm', f2(far), INK.white], ['nm', 'points', INK.grey, 4]];
        if (tilted) { const pg = pX(ax, gv, 0); if (tagG) { pg[0] = tagG[2][2]; pg[1] = tagG[1] - 3.7 * d; } else pg[0] = Math.min(pg[0] + 8 * d, xLim); const o = { clear: .05, pad: 1 }, at3 = (y) => [pg[0], pg[1] + y * d, 1]; put(dn ? [G1, G2] : [G2, G1], (dn ? [18, 22, 27, 33, 40] : [-25, -30, -36]).map(at3), o) || put(G1, (dn ? [18, 23, 28, 34] : [-11, -15, -20]).map(at3), o); }
        else { const p1 = pX(xg * d, gv, 0); if (inV) { put(G3, [[p1[0], p1[1] + (up ? 13 : -5) * d, 0]], { clear: 0 }); put(G1, [[p1[0], p1[1] + (up ? -5 : 13) * d, 0]], { clear: 0 }); } else put([G1, G2], [[p1[0], p1[1] + (up ? 13 : -19) * d, 0], [p1[0], p1[1] + (up ? 20 : -26) * d, 0]], { clear: 0 }); } }
      else if (seen(at.goal)) { const g1 = [['nm', at.state === 'won' ? 'Goal, reached' : 'Goal', INK.grey]]; put(g1, spots(gY, xg, Math.max(16, se), -12, [13, -5]), { clear: 0 }) || tagG && put(g1, (S.last > at.goal ? [12.5, -12.5] : [-12.5, 12.5]).map((dy) => [tilted ? tagG[2][0] : tagG[2][2], tagG[1] + dy * d, tilted ? 0 : 1]), { clear: 9, pad: .5 }); }
    }
    { // where it waits, in words, on its own line; out of the picture: at the edge it lies beyond
      const word = (v, w1, id) => { const y = v - base, far = !seen(v), up = v > yTop, x1 = tilted ? pX((L.rule - 6) * d, y, 0)[0] : (L.rule - 7) * d; if (far) { const e = pX(ax, (up ? yTop : yBot) - base, 0); put([['nm', `${w1.replace(' here', '')} ${up ? 'higher' : 'lower'}`, INK.grey]], [[Math.min(e[0] + 40 * d, W * d - 8 * d), e[1] + (up ? 10 : -4) * d, 1], [Math.min(e[0] + 40 * d, W * d - 8 * d), e[1] + (up ? 22 : -16) * d, 1]], { clear: 9, pad: 1 }); return; }
        const side2 = S.last > v ? [13, -5] : [-5, 13], P1 = [...spots(y, xg, L.rule - 100, 4, side2), ...spots(y, L.spine - 118, 16, -6, side2)]; put([['nm', w1, INK.white]], P1, { clear: 0, x1, soft: tilted, id }) || put([['nm', w1, INK.white]], P1, { clear: .5, x1, soft: tilted, id }) || put([['nm', w1, INK.white]], spots(y, 16, xg, 6, side2), { must: true, clear: .5, x1, soft: tilted, id }); };
      if (pl) word(pl.at, 'ATLAS waits here', 'waits'); else wt.forEach((q2, i) => word(q2.lvl, i ? 'or here' : 'ATLAS waits here', 'waits' + i)); }
    // where most contracts changed hands today, named once
    if (S.profile && S.profile.poc != null && seen(S.profile.poc + 1)) { const v = S.profile.poc, late = !L.brief && G.D.flow0 > G.D.t0 + 600 ? `Most since ${K.clock(G.D.flow0).replace(' AM', '')}` : 'Most traded', q2 = beside(['axb', '26,672.00'], v + 1 - base), run = [['axb', K.n0(v), INK.grey]], w1 = [['nm', late, INK.grey]], x = tilted ? Math.min(q2[0], xLim - width('nm', late)) : L.axis * d, al = tilted ? 0 : 1; const inl = [[w1[0], ['sm', K.n0(v), INK.grey, 5]]], py = sy(v + 1 - base); if (tilted) put([run, w1], [[x, q2[1], al]], { clear: 9, pad: 5, lead: 12.5 }) || put([w1, run], [[x, q2[1] - 12.5 * d, al]], { clear: 9, pad: 5, lead: 12.5 }); else put(inl, [-4, 4, 12].map((dy) => [(L.rule - 8) * d, py + dy * d, 1]), { clear: 0, pad: 4 }); }
    const trk = [], keep = (r) => { trk.push(r); rects.push(r); }; for (const [y, h] of [[L.size[0], L.size[1] + 1], [L.push[0] - L.push[1] - 1, L.push[1] * 2 + 2]]) if (!tilted) keep([X0 * d, y * d, L.spine * d, (y + h) * d]); else for (let i = 0; i < 14; i++) { const x = mix(Math.max(X0, 0), L.spine, i / 13), q1 = pY(x, y, 0), xa = q1[0], ya = q1[1], q2 = pY(x, y + h, 0); keep([xa - 14 * d, ya, xa + 14 * d, q2[1]]); }
    // levels, nearest first, each with its distance from the last price
    const lv = [], mine = pl ? [pl.lvl, pl.at] : wt.map((q2) => q2.lvl); for (const l of S.levels) if (!mine.some((v) => Math.abs(v - l.px) < .3) && l.px <= yTop - 1 && l.px >= yBot + 2 && lv.length < (tilted ? L.read ? 4 : 2 : L.levels || 4)) lv.push(l); if (!tilted) for (const l of lv) { const y = sy(l.px - base); rects.push([Math.max(X0 * d, sx((l.from - t0) / 300)), y - .5 * d, (yl - 4) * d, y + .5 * d]); }
    for (const l of lv) { const from = (l.from - t0) / 300, y = l.px - base, xa = Math.max(X0, sx(from) / d), dn = l.gap < 0, full = [['nm', l.name, INK.dim], ['sm', sgn(l.gap, f2(l.gap)), INK.grey, 5]], short = [['nm', l.name, INK.dim]], P1 = spots(y, xg, xg, 8, dn ? [11.4, 13, -5] : [-5, 13]), lim = pX((L.tick + 1) * d, y, 0)[0];
      const e = pX(xa * d, y, 0), P2 = [...(xa > 20 && !tilted ? [[e[0] - 5 * d, e[1] + 3.7 * d, 1]] : []), ...spots(y, Math.max(16, xa + 4), L.spine - 40, 7, dn ? [13, -5] : [-5, 13]), ...(xa > 60 && !tilted ? spots(y, Math.max(16, xa - 70), xa, 7, dn ? [22, -14] : [-14, 22]) : [])];
      const inR = put(full, P1, { clear: 0, pad: 1.5, soft: tilted, x1: lim }); if (!inR) put(full, P2, { clear: 0, pad: 1.5, soft: tilted, id: l.name }) || put(short, P2, { clear: 0, pad: 1.5, soft: tilted, id: l.name }); D.add(Math.max(from, 0), 0, y, 0, 0, 0, nowS, right(inR || tilted ? yl - 4 : xs - hw / d), y, 0, 0, 0, 1, c(STEEL, l.taken ? .06 : .12), null, 2 * d, 4 * d, 0); }
    if (S.fair.length && !tilted) { const P2 = []; for (let x = Math.max(16, sx(G.slot[0]) / d + 6); x < L.spine - 70; x += 9) { const m = Math.round((x - L.spine) * d / cam.x[0] * 5 + nowS * 5), fp = fairOf(G.D, m); if (fp == null || fp > yTop - 12 * d / cam.y[0] || fp < yBot + 12 * d / cam.y[0]) continue; for (const dy of [-6, 14]) { const e = pX(x * d, fp - base, 0); P2.push([e[0], e[1] + dy * d, 0]); } } put([['nm', 'Fair price', INK.dim]], P2, { clear: 0, own: true, id: 'fair' }); }
    for (let p = Math.ceil(yBot / per) * per; p <= yTop; p += per) { const o = pX(ax, p - base, 0), run = ['ax', K.n0(p), INK.dim]; if (sy(p - base) < cam.pane[1] + 4 * d || sy(p - base) > cam.pane[3] - 3 * d) continue; put([run], [tilted ? beside(run, p - base) : [o[0], o[1] + 3.7 * d, 1]], { clear: 9, pad: tilted ? 4 : 2 }); }
    for (const r of trk) rects.splice(rects.indexOf(r), 1);
    for (let h = Math.floor((nowS + .6) / 12) * 12; h >= sA; h -= 12) { const hr = ((h / 12 + 18) % 24 + 24) % 24, st = `${hr % 12 || 12} ${hr < 12 ? 'AM' : 'PM'}`, o = proj(sx(h), L.time * d, 0); if (o[0] < 8 * d) break; put([['ax', st, INK.dim]], [[o[0], o[1] + 3.7 * d, .5]], { clear: 9, pad: tilted ? 9 : 4, gap: false }); }
    /* ---- the threads from the candle to its reading, last of all: they stop in front of every word, and in front of the price scale, and only what still touches the candle or the reading is drawn */
    let s0 = 1e9, s1 = -1e9; if (L.read) for (const y of [cam.pane[1], cam.pane[3]]) { let o = proj((L.rule - 6) * d, y, 0); s0 = Math.min(s0, o[0] - 4 * d); o = proj((tilted ? L.tick + 5 : L.axis) * d, y, 0); s1 = Math.max(s1, o[0] + (tilted ? 13 * d + width('axb', '26,423.50') : 6 * d)); }
    for (const [B, xa, ya, xb, yb, k0, k1] of ropes) { const n = 56, m = 6 * d; let a = -1; for (let i = 0; i <= n + 1; i++) { let ok = i <= n; if (ok) { const o = proj(mix(xa, xb, i / n), mix(ya, yb, i / n) + pp[1] * d, 1), x = o[0], y = o[1]; if (x > s0 && x < s1) ok = false; else for (const q of tags) if (x > q[0] - m && x < q[2] + m && y > q[1] - m && y < q[3] + m) { ok = false; break; } } if (ok && a < 0) a = i; if (ok || a < 0) continue;
      const f0 = a / n, f1 = (i - 1) / n, len = a === 0 || i > n ? f1 - f0 : 0, g0 = a > 0 ? f0 + Math.min(len * .4, .09) : f0, g1 = i <= n ? f1 - Math.min(len * .4, .09) : f1, bit = (u, v, p, q) => { if (v - u > 1e-3) B.add(nowS, mix(xa, xb, u) - cam.x[1], mix(ya, yb, u), 0, 1, 1, nowS, mix(xa, xb, v) - cam.x[1], mix(ya, yb, v), 0, 1, 1, 1, c(ICE, p * mix(k0, k1, u)), c(ICE, q * mix(k0, k1, v)), 0, 0, 4); }; a = -1; if (len > .05) { bit(f0, g0, 0, 1); bit(g0, g1, 1, 1); bit(g1, f1, 1, 0); } } }
  }
  const bodyPx = () => { const p = cam.x[0]; let b = Math.round(clamp(L.body * dpr * p / (L.pitch * dpr), 1, 4 * dpr)); b = Math.min(b, Math.max(1, Math.floor(p - Math.max(1, dpr > 1 ? 2 : 1)))); return b % 2 ? b : Math.max(1, b - 1); };

  function draw() {
    const t0 = performance.now(), d = dpr, pp = L.pane, bw = bodyPx(), C = candles(G, bw), nowS = cam.x[2], sA = nowS - (L.spine - A.x0) * d / cam.x[0] - 1, sB = nowS + (pp[0] + pp[2] - L.spine) * d / cam.x[0] + 1; let a = 0; while (a < N && G.slot[a] < sA) a++; let z = a; while (z < N && G.slot[z] <= sB) z++;
    const e = A.k3, M = G.st, last = z === N && R.i0 === N - 1 ? z - 1 : z;   // the newest candle is drawn as the opened one, unless an older one is open
    Q.begin(cam); Q.lines(GRID); if (cam.snap) { Q.lines(M, G.at.tieTop + a, last - a, true); Q.lines(M, G.at.tieLow + a, last - a, true, .5); Q.gaps(gapA, gapN, 15 * d); if (FAN.n) { Q.lines(FAN); Q.gaps(gapA, gapN, 3 * d); } } else if (FAN.n) Q.lines(FAN); Q.lines(DY); // instrument first, then far, middle, near
    // far: every recorded price of every candle in view
    let fa = 0, fz = 0; { const F0 = G.F; while (fa < F0.n && (F0.t[fa] - G.D.t0) / 300 + .5 < sA) fa++; fz = fa; const tEnd = N ? G.B[Math.min(z, N) - 1].t : 0; while (fz < F0.n && F0.t[fz] <= tEnd) fz++; const f = G.cellAt(fa), n = G.cellAt(fz) - f, k = { cell: [F0.step, cam.x[0] >= 6 ? 1 : 0, 1, 0], usual: Math.pow(2, V.lk.c), ink: [Math.log2(221), 2.35, 1, .40], tall: [TASTE.needleTall * d * (L.tall || 1), 128, mix(TASTE.matrix * (L.lit || 1), TASTE.matrixTilt, e), TASTE.needle * e], cold: [.42, .60, .88], hot: ICE, sold: CRIM, beam: beamA };
      Q.cells(G.cells, f, n, k); if (e > 0) { k.cell[3] = 1; Q.cells(G.cells, f, n, k); } }
    if (!cam.snap && A.k3 < 1) { Q.lines(M, G.at.tieTop + a, last - a, true, 1 - A.k3); Q.lines(M, G.at.tieLow + a, last - a, true, 1 - A.k3); }
    { const m = Math.max(0, S.fair.length - 1), m0 = clamp(Math.floor(sA * 5) - 1, 0, m); Q.lines(G.fair, m0, m - m0, true); }
    Q.lines(C, a * 3, (last - a) * 3, true); Q.lines(M, G.at.size + a, last - a, true); Q.lines(M, G.at.push + a, last - a, true);
    Q.lines(MID); if (cam.snap) Q.gaps(cutA, cutN, 1.5 * d); else Q.gaps(gapA, gapN, 7.8 * d); if (WALL.n) { Q.lines(WALL); Q.gaps(gapA, gapN, 5 * d); } Q.lines(NEAR); Q.end(TASTE.bloom, TASTE.exposure);
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, ink.width, ink.height); g.textBaseline = 'alphabetic'; g.textAlign = 'left'; for (let i = 0; i < labels.length; i += 5) text(labels[i], labels[i + 1], labels[i + 2], labels[i + 3], labels[i + 4]);
    steps(); A.count = last - a + 1; return performance.now() - t0;
  }
  /** the four steps to a trade: four ticks on one hairline, the done ones bright */
  function steps() {
    const q = U && U.steps, P = L.steps; if (!q || !P || L.brief && !/^(level|wait|ready)$/.test(U.mode)) return; const d = dpr, x0 = Math.round(P[0] * d), w = Math.round(P[2] * d) - 1, y = Math.round((P[1] + (A.stack || 0)) * d), n = q.names.length, X = (i) => x0 + Math.round(w * i / (n - 1)), hair = Math.max(1, Math.round(d / 2.4)), bold = Math.max(1, Math.round(d / 1.5)), few = P[2] < 250;
    g.fillStyle = '#2b333b'; g.fillRect(x0, y, w, hair); if (q.lit > 1) { g.fillStyle = '#c9d6e1'; g.fillRect(x0, y, X(q.lit - 1) - x0, hair); }
    const ws = q.names.map((nm) => width('nm', nm)), xs = q.names.map((nm, i) => X(i) - ws[i] * i / (n - 1)); if (!few && xs.some((x, i) => i && x < xs[i - 1] + ws[i - 1] + 9 * d)) { const gap = (w - ws.reduce((a, b) => a + b, 0)) / (n - 1); let x = x0; ws.forEach((v, i) => { xs[i] = x; x += v + gap; }); }
    q.names.forEach((nm, i) => { const done = i < q.lit, bad = i === q.cross, now = q.now && i === q.lit, h = Math.round((done || bad ? 8 : now ? 8 : 5) * d); g.fillStyle = bad ? INK.sold : done ? INK.white : now ? '#8d97a1' : '#48525c'; g.fillRect(Math.min(X(i), x0 + w + 1 - bold), y - h + hair, done || bad ? bold : hair, h); if (few && i !== Math.min(q.lit, n - 1)) return; const ww = width('nm', nm); text('nm', nm, few ? x0 + (w - ww) * i / (n - 1) : xs[i], y + 15 * d, bad ? INK.crim : done ? INK.ice : now ? INK.grey : INK.dim); });
  }

  /* ================================================================ words around the picture */
  const said = {}; const set = (id, s) => { if (said[id] !== s) { said[id] = s; $(id).textContent = s; } };
  const plain = (px, font, t) => { g.font = font + ' ' + px + 'px Inter'; return g.measureText(t).width; };
  function hud() {
    const fd = A.id === LIVE && A.feed, D = G.D, at = S.atlas, wait = L.brief && U.steps && /^(level|wait|ready)$/.test(U.mode);
    set('price', K.px(S.last)); { const v = sgn(S.change, f2(S.change)); set('chg', D.opened ? `NQ ${v} since 6 PM` : L.tight ? `${v} since ${S.close.name}` : `NQ ${v} from ${S.close.name}'s close`); } set('clock', `${fd ? K.clock(Math.min(S.T, D.now)) : S.clock} New York`);
    set('day', fd ? A.follow ? fd.words.length > 30 ? fd.words.replace('. ', '.\n') : fd.words : closed() ? `Recorded ${dated(G.D.date || S.id, S.T).md}` : 'Earlier today' : `Recorded ${dated(S.id, S.T).md}`); set('deep', V.tilt.t > .02 || V.turn.t ? 'Straight' : 'Depth'); { const nw = !!(fd && A.follow && !closed()); if (nw !== A.wasNow) { A.wasNow = nw; document.body.classList.toggle('now', nw); } } if (A.wl !== !!L.whenLeft) { A.wl = !!L.whenLeft; document.body.classList.toggle('side', A.wl); } { const two = fd && A.follow && L.brief && !L.whenLeft && fd.words.length > 30; if (two !== A.two) { A.two = two; document.body.classList.toggle('two', !!two); } } if (A.stale !== A.wasStale) { A.wasStale = A.stale; document.body.classList.toggle('old', !!A.stale); }
    // ATLAS: one figure and a few words
    const wa = L.atlasW || L.words[2], big = U.big ? U.big.length * 13.8 + 9 : 0, fits = (t) => big + plain(13, 400, t) <= wa, tail = fits(U.tail) ? U.tail : U.short || U.tail; set('a1u', U.big); set('a1t', tail); { const k = U.big ? fits(tail) ? 'usd' : 'usd stack' : ''; if ($('a1').className !== k) $('a1').className = k; const st = k === 'usd stack' ? 17 : 0, top = (wait ? L.saidW : L.saidY) + st; if (st !== A.stack) { A.stack = st; A.dirty = A.data = true; } if (L.brief && top !== A.saidTop) { A.saidTop = top; $('said').style.top = (L.words[1] + top) + 'px'; A.say = null; } }
    const sd = A.pick >= 0 && A.pickLine ? A.pickLine : S.said, nb = (t) => t.replace(/(\d) (points?|times|more|contracts)/g, '$1\u00a0$2'), cut = (t) => R.words >= 1 || A.fast ? t : t.slice(0, Math.ceil(t.length * R.words)), once = L.brief && A.figs > 1;
    if (A.fly !== A.wasFly) { A.wasFly = A.fly; document.body.classList.toggle('fly', !!A.fly); } if (A.fly && U.mode === A.sayS) return;
    const key = (sd ? sd.t + sd.text : '') + once + wait + U.line + U.rec + L.words[2];
    if (key !== A.say) { const of = sd ? sd.t : 0; if (A.fast && A.clock - (A.saidAt || -1e9) < 480 && U.mode === A.sayS && of === A.sayT) return; A.sayT = of; A.say = key; A.sayS = U.mode; A.saidAt = A.clock;
      let line = sd ? sd.text : ''; if (sd && L.brief) { const all = [once ? bare(sd.text) : sd.text, ...(sd.all || (DL.line(D, sd.t, S.T, CR) || {}).all || [])].flatMap((t) => [once ? bare(t) : t]), room = L.words[2] - 6, rows = L.whenLeft ? 3 : wait ? 1 : 2; const ok = (t) => plain(14, 430, t) <= (rows > 1 ? rows * room * .9 : room); line = all.find(ok) || all[all.length - 1]; if (!ok(line)) line = line.replace(/^The (\d+:\d\d) candle /, '$1: '); }
      A.line = line; A.gist = L.brief ? wait && U.mode !== 'ready' ? U.rec : U.line : sd ? sd.flow : ''; $('s2').className = wait && U.mode !== 'ready' ? 'rec' : ''; }
    set('s1', A.hint ? matchMedia('(hover: hover)').matches ? 'Click a candle to open it.' : 'Tap a candle to open it.' : cut(nb(A.line || ''))); set('s2', L.brief ? A.gist || '' : cut(nb(A.gist || ''))); if (L.brief) { if (L.lines && A.saidOf !== A.line + A.gist) { A.saidOf = A.line + A.gist; if (R.words >= 1 && !wait && $('said').offsetHeight > L.lines) { A.gist = less(A.gist); set('s2', A.gist); } } set('s3', ''); set('a2', ''); set('a3', ''); set('a4', ''); return; }
    set('s3', 'Solid candles closed up, hollow ones closed down.'); set('a2', nb(U.mode === 'level' && !U.plan.back && U.big ? U.a2.split('. ').slice(1).join('. ') : U.a2)); set('a3', nb(U.a3)); set('a4', U.rec);
  }
  /** the sentence without what the figures beside the candle already say */
  const bare = (t) => t.replace(/(?:: (?:up|down))? [\d,.]+ points?(?:, (?:a usual size|[\d.]+ times the usual size))?\.$/, '.').replace(/, (up|down)\.$/, '.');
  /** a line about waiting, cut to its nearest half when the panel has no room for both */
  const less = (t) => { const m = t.match(/^(.*?), and /); if (m) return m[1] + '.'; const k = t.indexOf(': '); if (k > 0) return t[k + 2].toUpperCase() + t.slice(k + 3); const q = t.split('. '); return q[q.length - 1]; };
  function place() {
    const P = L, s = (id, o) => Object.assign($(id).style, o); s('head', { left: P.head[0] + 'px', top: P.head[1] + 'px' }); s('when', P.whenLeft ? { left: P.when[0] + 'px', right: 'auto', top: P.when[1] + 'px', textAlign: 'left' } : { left: 'auto', right: (W - P.when[0]) + 'px', top: P.when[1] + 'px', textAlign: 'right' });
    s('said', { left: P.words[0] + 'px', top: (P.words[1] + (P.saidY || 0)) + 'px', width: P.words[2] + 'px' }); A.saidTop = null; if (P.rec) s('a4', { left: P.rec[0] + 'px', top: P.rec[1] + 'px', width: P.rec[2] + 'px' }); s('atlas', { left: (P.atlasX || P.words[0]) + 'px', top: (P.words[1] - (P.atlasX ? 7 : 0)) + 'px', width: (P.atlasW || P.words[2]) + 'px' }); s('ctl', { left: P.ctl[0] + 'px', top: P.ctl[1] + 'px', width: P.ctl[2] + 'px' });
    const cl = $('line'), lw = P.ctl[2] - 78 - 54; $('said').className = P.brief ? 'brief' : ''; A.say = null; cl.style.left = '78px'; cl.style.top = '0'; cl.style.width = lw + 'px'; cl.style.height = '44px'; cl.width = Math.round(lw * dpr); cl.height = Math.round(44 * dpr); lineKey = '';
    P.tight = false; if (!P.whenLeft) { const wide2 = P.head[0] + 188, free2 = P.when[0] - 128; P.tight = wide2 > free2; }
    L.hud = [[P.head[0], P.head[1], P.head[0] + 190, P.head[1] + 52], P.whenLeft ? [P.when[0], P.when[1], P.when[0] + 140, P.when[1] + 48] : [P.when[0] - 140, P.when[1], P.when[0], P.when[1] + 48], [P.words[0], P.words[1], P.whenLeft ? P.words[0] + P.words[2] : W, P.ctl[1] + 46]];
  }
  /** the day so far as one fine line; what has not happened is only a ruler of hours */
  let lineKey = ''; function dayLine() {
    const cl = $('line'), x = cl.getContext('2d'), w = cl.width, h = cl.height, D = G.D, end = D.tEnd || D.t1, M = D.fairLine ? S.form ? S.closed.concat(S.form) : S.closed : S.minutes, n = M.length, tr = S.trades, key = S.id + ':' + n + ':' + w + ':' + Math.round((S.T - D.t0) / (end - D.t0) * w) + (D.fairLine ? ':' + S.last : '') + ':' + tr.map((t) => t.out <= S.T) + Math.round(cam.x[0]); if (key === lineKey) return; lineKey = key; x.clearRect(0, 0, w, h); const X = (t) => (t - D.t0) / (end - D.t0) * (w - 1), r = S.range, y0 = 9 * dpr, y1 = h - 15 * dpr, Y = (p) => Math.round(y1 - (p - r.lo) / Math.max(1, r.hi - r.lo) * (y1 - y0));
    x.fillStyle = '#20262d'; const by = h - 9 * dpr; x.fillRect(0, by, w, 1); for (let t = Math.ceil(D.t0 / 3600) * 3600; t <= end; t += 3600) { const hr = Math.floor(t / 3600) % 24, big = hr % 6 === 0; x.fillStyle = big ? '#5b6671' : '#2c343c'; x.fillRect(Math.round(X(t)), by - (big ? 3 : 1.5) * dpr, 1, Math.round((big ? 3 : 1.5) * dpr)); }
    const nowS = cam.x[2], ta = D.t0 + (nowS - (L.spine - L.pane[0]) * dpr / cam.x[0]) * 300; let px = -1, lo = 0, hi = 0, seen = false; const flush = () => { if (px >= 0) { x.fillStyle = seen ? '#a9bccb' : '#56616c'; x.fillRect(px, Math.min(Y(hi), Y(lo)), 1, Math.max(1, Y(lo) - Y(hi) + 1)); } };
    if (D.fairLine) { let x0 = 0, y0 = 0; for (let i = 0; i < n; i++) { const m = M[i], q = Math.floor(X(Math.min(m.t + 300, S.T))), y = Y(m.c); x.fillStyle = m.t >= ta ? '#a9bccb' : '#56616c'; if (i && m.t - M[i - 1].t <= 900) { x.fillRect(x0, y0, Math.max(1, q - x0 + 1), 1); } x.fillRect(q, Math.min(Y(m.h), y0 || y, y), 1, Math.max(1, Math.max(Y(m.l), y0 || y, y) - Math.min(Y(m.h), y0 || y, y))); x0 = q; y0 = y; } } else for (let i = 0; i < n; i++) { const m = M[i], q = Math.floor(X(m.t + 30)); if (q !== px) { flush(); const pc = i ? M[i - 1].c : m.o; px = q; lo = Math.min(m.l, pc); hi = Math.max(m.h, pc); seen = m.t >= ta; } else { lo = Math.min(lo, m.l); hi = Math.max(hi, m.h); } } flush();
    for (const t of tr) { const over = t.out <= S.T, a = Math.round(X(t.on)), z = Math.max(a + Math.round(2 * dpr), Math.round(X(Math.min(t.out, S.T)))), hr = Math.max(1, Math.round(dpr / 2)); x.fillStyle = over && !t.won ? '#c22d43' : '#eef4f9'; x.fillRect(a, by - Math.round(6 * dpr), hr, Math.round(6 * dpr) + hr); x.fillRect(a, by, z - a, hr); if (over) x.fillRect(z, by - Math.round(6 * dpr), hr, Math.round(6 * dpr) + hr); }
    x.fillStyle = A.stale ? '#8d97a1' : '#eef4f9'; x.fillRect(Math.round(X(S.T)), 4 * dpr, Math.max(1, Math.round(dpr / 2)), h - 13 * dpr);
  }

  /* ================================================================ the clock of the picture */
  function size() { const w = innerWidth, h = innerHeight, d0 = Math.min(3, window.devicePixelRatio || 1), d = d0 / Math.max(1, Math.ceil(Math.sqrt(w * h * d0 * d0 / 8.5e6) - .02)); if (w === W && h === H && d === dpr && L) return; W = w; H = h; dpr = d; const pw = Math.round(w * d), ph = Math.round(h * d); Q.size(pw, ph); ink.width = pw; ink.height = ph; for (const q of [cv, ink]) { q.style.width = w + 'px'; q.style.height = h + 'px'; } const was = L, zk = was && A.zoomed ? V.pitch.t / (was.pitch * was.d) : 1; insets(); L = plan(V.ea.c); L.d = d; L.e = V.ea.c; place(); if (A.askTilt == null) V.tilt.c = V.tilt.t = TASTE.rest[L.kind]; V.pitch.t = V.pitch.c = Math.max(2, Math.round(L.pitch * d * (was && was.kind === L.kind ? zk : 1))); A.data = true; A.snapAll = true; }
  const step = (q, dt) => { if (A.still || A.snapAll) { q.c = q.t; q.v = 0; return false; } const x = q.c - q.t; if (Math.abs(x) < 1e-4 * Math.max(1, Math.abs(q.t)) && Math.abs(q.v) < 1e-3) { if (q.c === q.t) return false; q.c = q.t; q.v = 0; return true; } const o = q.o || TASTE.spring, k = Math.exp(-o * dt), j = (q.v + o * x) * dt; q.v = (q.v - o * j) * k; q.c = q.t + (x + j) * k; return true; };
  const slotOf = (T) => clamp((T - G.D.t0) / 300 - .5, G.slot[N - 1], G.slot[N - 1] + 1), midOf = (i) => (G.B[i].h + G.B[i].l) / 2, halfOf = (i) => (G.B[i].h - G.B[i].l) / 2, endOf = (i) => G.B[i].c;
  /** the first hours of a session: the camera stands closer and lets the picture out as candles arrive */
  const young = () => Math.pow(clamp(1 - (N - 2) / 34, 0, 1), 1.3);
  function stage() { if (Math.abs(V.ea.c - L.e) < .0015 && !(V.ea.c === V.ea.t && L.e !== V.ea.t)) return; const o = L; L = plan(V.ea.c); L.d = o.d; L.hud = o.hud; L.tight = o.tight; L.e = V.ea.c; }
  function frame(T, dt, now) {
    const a0 = performance.now(); A.clock = now || a0; A.dt = dt || 0; if (dt > 0) { const r = T > A.T ? (T - A.T) / dt : 0; A.rate = r > 2e4 ? 0 : (A.rate || 0) * .8 + r * .2; const f = Math.exp(-dt * 13), was = A.fly; A.sp = A.seen ? (A.sp || 0) * f + Math.min(Math.abs(T - A.T) / dt, 1200) * (1 - f) : 0; A.fly = !A.still && A.sp > (was ? 250 : 330); if (A.fly || was) A.dirty = true; } const run = !A.still && (A.hand != null || A.clock - (A.flowAt || -1e9) < 1500); if (run !== !!A.flow) A.data = true; A.flow = run; A.fast = !A.still && (A.rate > 130 || run); size(); if (T !== A.T || A.id !== A.wasId) { A.data = true; } A.T = T; if (A.lost || !A.data && !A.moving && !A.dirty) return; A.dirty = false;
    if (A.data) { S = K.snap(A.id, T); G = dayOf(A.id); if (!S.closed.length && S.form) S = Object.assign({}, S, { closed: [S.form], bars: [S.form], form: null, said: null }); N = S.closed.length; U = SAY.at(G.D, T, S, A.id === LIVE && (G.D.noPlan || !G.D.planned)); V.ea.t = young(); if (A.still || A.snapAll || A.id !== A.wasId) V.ea.c = V.ea.t; stage(); if (!A.zoomed) { const e1 = V.ea.t; if (A.pe !== e1 || A.pd !== L.d + W) { A.pe = e1; A.pd = L.d + W; V.pitch.t = Math.max(2, Math.round(plan(e1).pitch * dpr)); if (A.still || A.snapAll || A.id !== A.wasId) V.pitch.c = V.pitch.t; } } if (A.pick >= N || A.id !== A.wasId) A.pick = -1; const iR = A.pick >= 0 ? A.pick : N - 1, nb = G.B[iR], key = A.id + nb.t; if (key !== R.key) { R.iF = A.wasId === A.id && !A.snapAll && !A.still ? R.i0 : iR; R.i0 = iR; const rd = G.reads[iR], v = { mv: nb.c - nb.o, size: rd.size || 0, v: nb.v, b: nb.b || 0, s: nb.s || 0 }; R.from = R.to || v; R.to = v; R.key = key; R.t0 = now || a0; R.w = A.still || A.snapAll ? 1 : 0; if (A.wasId !== A.id) { A.snapAll = true; R.w = 1; R.iF = iR; } } A.wasId = A.id; if (A.flow) { R.w = A.hand != null ? 1 : clamp((T - nb.t - 300) / 90, 0, 1); V.now.c = V.now.t = slotOf(T); V.now.v = 0; const w = ease(R.w); V.rc.t = mix(midOf(R.iF), midOf(iR), w); V.rl.t = mix(endOf(R.iF), endOf(iR), w); V.rh.t = mix(halfOf(R.iF), halfOf(iR), w); if (A.hand == null) { V.rc.c = V.rc.t; V.rl.c = V.rl.t; V.rh.c = V.rh.t; V.rc.v = V.rl.v = V.rh.v = 0; } } else { V.now.t = G.slot[N - 1]; V.rc.t = midOf(iR); V.rl.t = endOf(iR); V.rh.t = halfOf(iR); } { let v = 0, l = 0; for (let i = N - 1, n = 0; i >= 0 && n < 24; i--) { const f = G.fi[G.B[i].t]; if (f == null) continue; n++; v += G.B[i].v; l += G.F.len[f]; } V.lk.t = v ? Math.log2(clamp(6.6 * l / v, .02, 1.25)) : 0; } if (A.snapAll) pose(); fit(); pushScale(); A.data = false; }
    if (A.flow) R.words = 1; else if (R.w < 1) { R.w = Math.min(1, R.w + (dt || 0) / TASTE.write); R.words = clamp(R.w * 1.25, 0, 1); } else R.words = 1;
    V.now.o = V.mid.o = V.rc.o = V.rl.o = V.rh.o = A.fast ? 9 : 0; V.lk.o = V.pm.o = 6; V.ppp.o = A.fast ? 9 : 0; V.tilt.o = V.turn.o = A.soft ? 9 : 0; let mv = false; for (const k in V) if (step(V[k], dt || .016)) mv = true; A.snapAll = false; A.moving = mv || !A.flow && R.w < 1; if (!mv) A.soft = false; stage(); pose(); scales(); build(); draw(); hud(); dayLine(); if (A.moving) A.dirty = true;
    if (A.openAt) { const q = A.openAt; A.openAt = null; DESK.open(q); A.snapAll = true; } const ms = performance.now() - a0; A.last = ms; if (A.seen > 2) A.ms = A.ms ? A.ms * .9 + ms * .1 : ms; A.draws = Q.draws; if (!A.seen++) requestAnimationFrame(() => { LOOK.ready = true; });
  }

  /* ================================================================ fingers */
  /** the candle whose moment is nearest to a point on the glass, or -1 outside the chart */
  function under(x, y) { const f = cam.snap ? [L.pane[0], L.pane[1] - 10, W, L.pane[1] + L.pane[3] + 10] : L.free; if (x < f[0] || y < f[1] || y > f[3]) return -1; x *= dpr; y *= dpr; let best = 22 * dpr, k = -1; for (let i = 0; i < cols.k; i++) { const X = sx(G.slot[cols.i0 - i]); let o = proj(X, cam.pane[1], 0); const x0 = o[0], y0 = o[1]; o = proj(X, cam.pane[3], 0); const q = Math.abs(x - mix(x0, o[0], (y - y0) / Math.max(1, o[1] - y0))); if (q < best) { best = q; k = cols.i0 - i; } } return k; }
  function read(i) { if (i >= 0 && A.hint) { A.hint = false; A.say = null; try { localStorage.setItem('olympus.desk.hint', '1'); } catch (e) { /* only for the next opening */ } } if (i === N - 1) i = -1; if (i === A.pick) return; A.pick = i; A.pickLine = i >= 0 ? DL.line(G.D, G.B[i].t, S.T, CR) : null; A.data = true; }
  /** dragging: dx css px of time; the moment it started from is kept, a double tap goes back to it */
  function move(PL, dx) { if (A.hand == null) { A.hand = PL.T; if (A.home == null) A.home = PL.T; if (PL.playing) { PL.pause(); icon(PL); } } A.glide = null; read(-1); A.hand = clamp(A.hand - dx * dpr / V.pitch.c * 300, G.D.t0 + 600, G.D.now || G.D.t1); A.follow = false; PL.seek(A.hand); }
  /** the finger is off: run out for a moment and stop on a finished candle */
  function release(vx) { if (A.hand == null) return; A.glide = { a: A.hand, b: clamp(Math.round((A.hand - vx * .12 * dpr / V.pitch.c * 300) / 300) * 300, G.D.t0 + 600, G.D.now || G.D.t1), s: performance.now() }; }
  const closed = () => !!(LV && G.D.src !== 'link'), newest = (PL) => { if (A.id === LIVE && G.D.now) { A.follow = true; PL.seek(G.D.now); } }, let_go = () => { A.hand = A.glide = A.home = null; A.flowAt = -1e9; A.data = true; };
  function wire(PL) {
    K.hand(ink.parentNode === document.body ? cv : cv, (e) => {
      if (e.kind === 'drag' && e.shift) { V.tilt.t = clamp(V.tilt.t - e.dy / 260, 0, 1); V.turn.t = clamp(V.turn.t + e.dx / 420, -1, 1); }
      else if (e.kind === 'drag') move(PL, e.dx);
      else if (e.kind === 'pinch') { A.zoomed = true; V.pitch.c = V.pitch.t = clamp(V.pitch.t * e.scale, 2, 24 * dpr); V.tilt.t = clamp(V.tilt.t - e.dy / 260, 0, 1); V.turn.t = clamp(V.turn.t + e.dx / 420, -1, 1); }
      else if (e.kind === 'wheel') { if (e.shift) V.tilt.t = clamp(V.tilt.t - (e.dy || e.dx) / 700, 0, 1); else if (Math.abs(e.dx) > Math.abs(e.dy)) { move(PL, -e.dx); clearTimeout(A.wheel); A.wheel = setTimeout(() => { release(0); A.dirty = true; }, 140); } else { A.zoomed = true; V.pitch.t = clamp(V.pitch.t * (e.scale !== 1 ? e.scale : Math.exp(-e.dy / 500)), 2, 24 * dpr); } }
      else if (e.kind === 'up') { release(e.vx); V.pitch.t = Math.max(2, Math.round(V.pitch.t)); if (V.tilt.t < .06) V.tilt.t = 0; if (V.tilt.t === 0) V.turn.t = 0; }
      else if (e.kind === 'tap') { const i = under(e.x, e.y); read(i === A.pick ? -1 : i); } else if (e.kind === 'hold') { const i = under(e.x, e.y); if (i >= 0) read(i); }
      else if (e.kind === 'double') { const h = A.home; let_go(); if (h != null) PL.seek(h); newest(PL); read(-1); A.zoomed = false; A.pe = null; zoom = 1; freeY = null; } else return;
      A.askTilt = V.tilt.t; A.data = true;
    });
    K.hand($('line'), (e) => { if (!/tap|drag|down|hold/.test(e.kind)) return; const D = K.day(PL.id), f = clamp(e.x / $('line').clientWidth, 0, 1); PL.pause(); let_go(); read(-1); A.follow = false; { const t = D.t0 + f * ((D.tEnd || D.t1) - D.t0); if (D.now && t >= D.now - 30) newest(PL); else PL.seek(t); } icon(PL); });
    $('head').addEventListener('click', () => { read(-1); if (A.id === LIVE) newest(PL); });
    $('fast').onclick = () => { PL.speed = PL.speed > 60 ? 60 : 120; $('fast').textContent = PL.speed > 60 ? '2\u00d7' : '1\u00d7'; $('fast').setAttribute('aria-label', PL.speed > 60 ? 'Speed: double' : 'Speed: normal'); $('fast').classList.toggle('on', PL.speed > 60); };
    $('play').onclick = () => { if (A.id === LIVE && A.follow) { if (!closed()) return; const D = G.D; let_go(); A.follow = false; PL.seek(D.now > D.open + 600 ? D.open : D.t0 + 600); PL.playing = true; icon(PL); return; } let_go(); PL.playing ? PL.pause() : PL.play(); read(-1); icon(PL); }; $('deep').onclick = () => { const on = V.tilt.t > .02 || V.turn.t; V.tilt.t = on ? 0 : TASTE.rest[L.kind]; V.turn.t = 0; A.askTilt = V.tilt.t; A.soft = !matchMedia('(prefers-reduced-motion: reduce)').matches; if (!A.soft) A.snapAll = true; A.data = true; };
    const box = $('days'); $('day').onclick = () => { if (!box.hidden) { box.hidden = true; return; } box.innerHTML = '';
      const row = (id, a1, a2) => { const b = document.createElement('button'), i = document.createElement('i'); b.type = 'button'; b.textContent = a1; i.textContent = a2; b.appendChild(i); b.setAttribute('role', 'option'); b.setAttribute('aria-selected', id === A.id); b.onclick = () => { box.hidden = true; DESK.day(id); }; box.appendChild(b); };
      if (A.feed && K.days.includes(LIVE)) { const w = A.feed.words, m = A.feed.mode, D = K.day(LIVE), q = dated(LIVE); if (LV && D.src !== 'link') row(LIVE, q.wd, q.md); else row(LIVE, 'Live', m === 'live' ? w.replace(/^Live, /, '') : m === 'delayed' ? 'link lost' : /^Closed/.test(w) ? 'closed' : 'link lost'); } for (const id of K.days.filter((q) => q !== LIVE).sort().reverse()) { const q = dated(id); row(id, q.wd, q.md); }
      for (const q of DESK.more || []) { row('+', q.name, q.note || ''); box.lastChild.onclick = () => { box.hidden = true; q.go(); }; } if (!K.days.includes('2026-11-20')) { box.classList.add('bare'); } else { const p = document.createElement('p'); p.textContent = 'On Nov 20 and Nov 25 prices are moved up 276.75 points to match today\u2019s contract.'; box.appendChild(p); } box.hidden = false; const r = $('day').getBoundingClientRect(); box.style.top = ($('when').getBoundingClientRect().bottom + 6) + 'px'; if (L.whenLeft) { box.style.left = r.left + 'px'; box.style.right = 'auto'; } else { box.style.left = 'auto'; box.style.right = (W - r.right) + 'px'; } };
    addEventListener('pointerdown', (e) => { if (!box.hidden && !box.contains(e.target) && e.target !== $('day')) box.hidden = true; }); addEventListener('resize', () => { A.dirty = true; A.data = true; }); addEventListener('keydown', (e) => { if (e.key === ' ') { e.preventDefault(); $('play').click(); } if (e.key === 'Escape' || e.key === 'Home') { box.hidden = true; read(-1); if (A.id === LIVE) newest(PL); }
      if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !e.shiftKey) { e.preventDefault(); if (A.pick < 0 && PL.playing) { PL.pause(); icon(PL); } const i = (A.pick >= 0 ? A.pick : N - 1) + (e.key === 'ArrowLeft' ? -1 : 1); if (i >= N || i < 0) return; let o = proj(sx(G.slot[i]), cam.cam[1], 0); if (o[0] < 12 * dpr) return; read(i); return; }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { const h = A.home == null ? PL.T : A.home; let_go(); A.home = h; PL.pause(); read(-1); PL.seek(PL.T + (e.key === 'ArrowLeft' ? -300 : 300)); icon(PL); } });
  }
  const HERO = { '2026-11-20': '0705', '2026-11-25': '1100', '2026-12-22': '1016', '2026-12-23': '0945' }, icon = (PL) => { $('ico').setAttribute('d', PL.playing ? 'M8.5 6V18M15.5 6V18' : 'M8.5 5.5 18.5 12 8.5 18.5Z'); $('play').setAttribute('aria-label', PL.playing ? 'Pause' : 'Play'); };

  /* ================================================================ start */
  window.LOOK = { ready: false, taste: TASTE, plan: () => L, set() { }, info: () => ({ candles: A.count, drawCalls: A.draws, ms: +A.ms.toFixed(2) }) };
  if (!Q) {
    document.body.className = 'still'; document.body.insertAdjacentHTML('beforeend', '<p class="no3d">This browser cannot draw this chart. <a href="../terminal.html">Open the other NQ chart</a></p>');
    LOOK.info = () => ({ candles: 0, drawCalls: 0, ms: 0 }); LOOK.ready = true; return;
  }
  /* ================================================================ a running day. feed(state): the shape of nq/chartdata.js: { day, bars: [{ t, o, h, l, c, v, cells: [[price, bought, sold], ...] | null }], last, asOf, mode, words, levels },
     and when known mins (closed one-minute candles), close { name, px }, news, planner (a PLANNER that knows this day). Without bars only the words change. Times: New York wall time in seconds */
  const FM = window.FrontModel;
  function run(st) {
    const raw = { day: st.day, bars: st.bars, mins: st.mins && st.mins.length ? st.mins : null, levels: st.levels || [], news: st.news || [], off: st.off, mode: st.mode, words: st.words }; if (!window.FRONT_DATA[LIVE]) { window.FRONT_DATA[LIVE] = raw; if (!K.days.includes(LIVE)) K.days.push(LIVE); }
    const X = new FM.Day(raw, null), D = K.day(LIVE), B = X.bars, end = B[B.length - 1]; for (const k of ['_c', '_g', '_p', '_pl', '_desk']) delete D[k]; Object.assign(D, X); D._c = {}; D.id = LIVE; D.live = true; D.now = Math.max(end.t + 1, st.asOf || end.t + 300); D.t1 = Math.max(D.t0 + 82800, end.t + 300); D.P = st.planner || null; D.planned = !!st.planner; D.opened = !st.close; D.close = st.close || { name: '6 PM', px: B[0].o };
    if (st.planner) D.levels = st.levels && st.levels.length ? D.levels : D.makeLevels(); const mins = raw.mins || [];
    /* what is known at T: the finished candles, and the open one exactly as it was sent. Earlier today: finished minutes only, never a made-up path */
    D.at = function (T) {
      const now = T >= D.now - .5; T = Math.min(T, D.now); if (D._c.T === T) return D._c; let n = 0; while (n < B.length && B[n].t + 300 <= T) n++; const nb = B[n]; let form = null;
      if (nb && nb.t <= T) { if (now) form = Object.assign({}, nb, { d: null, b: null, s: null, f: null, forming: true }); else for (const m of mins) if (m.t >= nb.t && m.t + 60 <= T) form = form ? Object.assign(form, { h: Math.max(form.h, m.h), l: Math.min(form.l, m.l), c: m.c, v: form.v + (m.v || 0) }) : { t: nb.t, o: m.o, h: m.h, l: m.l, c: m.c, v: m.v || 0, d: null, b: null, s: null, f: null, forming: true }; }
      const last = now && st.last != null ? st.last : form ? form.c : n ? B[n - 1].c : B[0].o; if (now && form && st.last != null) { form.c = st.last; form.h = Math.max(form.h, st.last); form.l = Math.min(form.l, st.last); } return (D._c = { T, n, form, last, lastT: T }); };
    if (!st.planner) D.plans = () => []; else delete D.plans;
    // the recorded price cells of this day, in KIT's own block
    const F = K.fine(LIVE), R1 = B.filter((b) => b.f), k = R1.reduce((q, b) => q + b.f.length / 2, 0); Object.assign(F, { step: 2, n: R1.length, t: new Float64Array(R1.length), p0: new Float64Array(R1.length), at: new Uint32Array(R1.length), len: new Uint32Array(R1.length), b: new Uint16Array(k), s: new Uint16Array(k), max: 0 }); { let o = 0; R1.forEach((b, i) => { F.t[i] = b.t; F.p0[i] = b.k0; F.at[i] = o; F.len[i] = b.f.length / 2; for (let j = 0; j < b.f.length; j += 2, o++) { F.b[o] = b.f[j]; F.s[o] = b.f[j + 1]; F.max = Math.max(F.max, b.f[j] + b.f[j + 1]); } }); }
    // what stands on the card is made again only when a finished candle is new or was corrected
    let key = st.day; for (const b of B) if (b.t + 300 <= D.now) key += '|' + b.c + ',' + b.h + ',' + b.l + ',' + b.v + ',' + b.d; if (key !== A.liveKey) { A.liveKey = key; const o = days[LIVE]; if (o) { Q.free(o.cells, o.st, o.fair, o.candles); delete days[LIVE]; PRO.G = null; } } else if (days[LIVE]) { days[LIVE].D = D; const o = days[LIVE].B; for (let i = 0; i < B.length; i++) if (o[i]) Object.assign(o[i], B[i]); }
  }
  function feed(st) {
    if (!st || !Q) return; A.feed = { words: st.words || '', mode: st.mode || 'last' }; const has = st.bars && st.bars.length; if (has) run(st); if (!K.days.includes(LIVE)) return; A.stale = A.id === LIVE && A.feed.mode !== 'live' && !/^Closed/.test(A.feed.words);
    const PL = window.__pl; A.data = true; if (!PL) { if (has) A.first = true; return; } if (has && !A.fed) { A.fed = true; if (!A.stay) { DESK.day(LIVE); return; } } if (A.id === LIVE && A.follow) PL.seek(K.day(LIVE).now);
  }
  /** the running day as live.js keeps it. L = LIVE.create({ ... }). The desk listens itself and asks L.now() while it follows the newest price */
  function live(L) {
    if (!Q || LV) return L; LV = L; L.on((s) => {
      A.feed = { words: s.words || '', mode: s.mode }; const D = K.day(LIVE), PL = window.__pl; if (!K.days.includes(LIVE)) K.days.push(LIVE); if (!Object.getOwnPropertyDescriptor(D, 'now')) Object.defineProperty(D, 'now', { get() { return this.nowT; }, configurable: true }); D.planned = true; D.opened = !!(D.close && D.close.open);
      if (s.why === 'reset' || D.rev !== A.rev || !D.bars.length) { A.rev = D.rev; const o = days[LIVE]; if (o) { Q.free(o.cells, o.st, o.fair, o.candles); delete days[LIVE]; PRO.G = null; } } A.stale = A.id === LIVE && s.mode === 'delayed'; A.data = true; if (s.why !== 'age') A.heard = true;
      if (!PL) { if (!A.stay) A.first = true; if (A.wait && A.boot) { const f = A.boot; A.boot = null; document.body.classList.remove('empty'); if (!A.stay) { A.id = LIVE; A.follow = A.fed = true; } f(); } return; }
      if (!A.fed) { A.fed = true; if (!A.stay) return void DESK.day(LIVE); } if (s.why === 'reset' && A.id === LIVE) { let_go(); A.pick = -1; A.follow = true; A.wasId = null; } if (A.id === LIVE && A.follow) PL.seek(D.nowT); });
    L.start(); return L;
  }
  window.DESK = { feed, run: live, more: [],
    /** the words of the head while there is no day to show yet */
    words(t) { A.words = t; if (!window.__pl) $('day').textContent = t; },
    /** open a recorded day, or 'live'. t = 'hhmm' (without it: its best moment, or now) */
    day(id, t) { const PL = window.__pl; if (!PL || !K.days.includes(id)) return false; PL.pause(); let_go(); read(-1); A.follow = id === LIVE && !t; A.stay = id !== LIVE; PL.go(id, A.follow ? K.day(id).now : K.T(id, t || HERO[id] || '1000')); A.id = id; A.stale = id === LIVE && A.feed && A.feed.mode !== 'live' && !/^Closed/.test(A.feed.words); A.data = true; icon(PL); return true; },
    /** open one candle: its start as 'hhmm' or in seconds, or its number; nothing = back to the newest */
    open(q) { if (!G) return false; if (q == null) { read(-1); return true; } const t = typeof q === 'string' ? K.T(A.id, q) : q, i = t < 1e6 ? t : G.B.findIndex((b) => b.t <= t && t < b.t + 300); if (!(i >= 0 && i < N)) return false; read(i); return true; },
    info: () => ({ id: A.id, T: S && S.T, last: S && S.last, mode: U && U.mode, say: U, opened: G && G.B[R.i0].t, stale: !!A.stale, follow: !!A.follow }) };
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); A.lost = true; });
  cv.addEventListener('webglcontextrestored', () => { const q = light(); if (!q) return; Q = q; for (const k in days) delete days[k]; for (const l of [GRID, DY, MID, NEAR, FAN, WALL]) { l.buf = null; l.up = false; } Q.size(cv.width, cv.height); A.lost = false; A.data = A.dirty = true; });
  const hash = {}; for (const p of location.hash.slice(1).split('&')) { const [k, v] = p.split('='); if (k) hash[k] = v == null ? true : decodeURIComponent(v); }
  if (hash.d && K.days.includes(hash.d)) { A.id = hash.d; A.stay = true; } else if (A.first) { A.id = LIVE; A.follow = A.fed = true; } A.still = !!hash.still; try { A.hint = !A.still && !localStorage.getItem('olympus.desk.hint'); } catch (e) { A.hint = false; } A.notch = !!hash.notch; if (A.notch) { document.documentElement.style.setProperty('--sat', '59px'); document.documentElement.style.setProperty('--sab', '34px'); }
  A.askTilt = hash.tilt != null ? clamp(+hash.tilt || 0, 0, 1) : null; V.tilt.c = V.tilt.t = A.askTilt || 0; V.turn.c = V.turn.t = clamp(+hash.turn || 0, -1, 1); $('deep').classList.toggle('on', V.tilt.t > .05);
  const boot = () => Promise.all(['400 12px JBM', '430 12px JBM', '400 12px Inter', '430 12px Inter'].map((f) => document.fonts.load(f, '0123AaPp'))).catch(() => 0).then(() => {
    const PL = K.player({ id: A.id, T: A.id === LIVE ? K.day(LIVE).now : K.T(A.id, hash.t || HERO[A.id]), speed: 60, on: (T, dt, p, now) => { A.id = p.id; if (A.id === LIVE && LV) { const t = LV.now(); if (A.follow && !p.playing && A.hand == null && !A.glide) { if (A.heard || Math.floor(t) !== Math.floor(A.lt || 0)) { A.heard = false; A.lt = t; } T = p.T = A.lt; } else T = Math.min(T, t); } if (A.glide) { const u = clamp((now - A.glide.s) / 280, 0, 1); p.seek(A.hand = mix(A.glide.a, A.glide.b, ease(u))); T = p.T; if (u >= 1) A.glide = A.hand = null; } if (A.id === LIVE && p.playing && G && G.D.now && T >= G.D.now) { p.pause(); newest(p); T = p.T; } const was = p.playing; frame(T, dt, now); if (was !== A.wasPlay) { A.wasPlay = was; icon(p); } } }); wire(PL); window.__pl = PL; window.__v = { V, A, pick: (n) => read(N - 1 - n), d: () => dpr, now: () => ({ last: S.last, T: S.T, opened: G.B[R.i0].t, newest: G.B[N - 1].t, saidOf: A.sayT, fly: !!A.fly, labels, rects, tags }), days: () => Object.keys(days), rows: () => { const y = sy(S.last - G.base), o = (x, z) => { const q = proj(x * dpr, y, z); return [q[0] / dpr, q[1] / dpr]; }, x = L.spine, r = L.read ? L.rule - 20 : L.scan[0]; return { close: G.B[R.i0].c, last: S.last, candle: o(x, 0), opened: o(x, 1), line: o(r, 0), rows: o(r, 1) }; }, where: (k) => [(cols.a[k * 4] + cols.a[k * 4 + 2]) / 2 / dpr, (cols.a[k * 4 + 1] + cols.a[k * 4 + 3]) / 2 / dpr] };      // for the checks in work/
    if (hash.open) A.openAt = hash.open;
    LOOK.set = (o) => { if (o.id && o.id !== PL.id) { PL.id = o.id; A.id = o.id; } if (o.T != null) { const j = Math.abs(o.T - PL.T); if (j > 1) read(-1); let_go(); if (j > 0 && j < 900) A.flowAt = performance.now(); PL.seek(o.T); } if (o.tilt != null) A.askTilt = V.tilt.t = clamp(o.tilt, 0, 1); if (o.turn != null) V.turn.t = clamp(o.turn, -1, 1); if (o.play != null) { A.still = false; o.play ? PL.play() : PL.pause(); icon(PL); } A.data = true; };
  });
  if (K.days.length || A.first) boot(); else { A.wait = true; A.boot = boot; document.body.classList.add('empty'); size(); $('day').textContent = A.words || ''; addEventListener('resize', () => { if (A.boot) size(); }); LOOK.ready = true; }
})();
