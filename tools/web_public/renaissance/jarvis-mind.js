/* WATCH JARVIS THINK, AND SEE THE ANSWER TAKE SHAPE (owner 2026-12-25, hearts 11 and 12), in the place of the rings while an answer is open:
 *   asked        the rings give way to a net of thoughts; light runs out from the core along it
 *   answered     the light stops at the files the answer came from, each with its name and age (the answer's own "From:" line)
 *   then         the net's points of light gather into the one thing the answer is about (jarvis-figure.js): $921, a ring filled to
 *                $274 of $1,000, each account's room as bars. Characters come from the answer itself, never made up
 *   spoken       every word he says runs through it as a wave
 *   closed       (or the mic, or Brief me) the rings are back
 * The words of the answer never wait for any of this. more.html tells it "jarvis:ask" and "jarvis:reply"; the engine is hs-gl.js. No WebGL2:
 * the rings stay, as before. Reduce Motion: one picture, the finished figure with its files.
 * window.JMIND = { stage, st, figure } for tests/test_hearts.cjs. */
import { stage, clamp } from './hs-gl.js?v=1';
import { figureOf, sourcesOf } from './jarvis-figure.js?v=1';
const D = document, $ = (id) => D.getElementById(id), view = $('jview'), card = $('ans'), N = 34000, NN = 150;
const box = D.createElement('div'); box.className = 'jm'; box.setAttribute('aria-hidden', 'true'); view.append(box);
const TAG = []; for (let i = 0; i < 9; i++) { const e = D.createElement('span'), a = D.createElement('b'), b = D.createElement('small'); e.className = 'jm-l'; e.hidden = true; e.append(a, b); box.append(e); TAG.push({ e, a, b, w: 0, t: '' }); }
const st = { on: false, ph: 'rest', tm: 0, k: 0, net: 0, fig: null, next: null, src: [], wave: 9, went: 0 };
let S = null, dead = false;

/* ------------------------------------------------------------------ the picture */
const sm = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
function arc(G, a, b, h, n) { const V = G.V, o = [], m = V.mix(a, b, .5), l = Math.hypot(...m) || 1, u = l > .3 ? V.mul(m, 1 / l) : [0, 1, 0]; for (let i = 0; i <= n; i++) { const f = i / n; o.push(V.add(V.mix(a, b, f), V.mul(u, Math.sin(f * 3.1416) * h))); } return o; }
/** words as points: edges get more of them than the inside, so they stay sharp. -> fill(o, from, to) puts them at (cx, cy), no wider than w and no taller than h */
function wordsOf(lines, w, h, r) {
  const c = D.createElement('canvas'), W = c.width = 900, H = c.height = lines.length > 1 ? 420 : 300, g = c.getContext('2d', { willReadFrequently: true }), F = (px) => `700 ${px}px -apple-system,"SF Pro Display",Inter,Helvetica,Arial,sans-serif`;
  g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = '#fff'; g.letterSpacing = '-3px';
  const row = (t, y, max) => { let px = max; g.font = F(px); const x = g.measureText(t).width; if (x > W - 40) { px *= (W - 40) / x; g.font = F(px); } g.fillText(t, W / 2, y); return px; };
  if (lines.length > 1) { const p = row(lines[0], 205, 200); g.letterSpacing = '0px'; row(lines[1], 205 + Math.max(90, p * .62), 88); } else row(lines[0], 225, 250);
  const d = g.getImageData(0, 0, W, H).data, e = [], f = []; let x0 = W, x1 = 0, y0 = H, y1 = 0; const at = (x, y) => d[(y * W + x) * 4 + 3];
  for (let y = 2; y < H - 2; y++) for (let x = 2; x < W - 2; x++) if (at(x, y) > 120) { (at(x - 2, y) < 120 || at(x + 2, y) < 120 || at(x, y - 2) < 120 || at(x, y + 2) < 120 ? e : f).push(x, y); if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  const s = Math.min(w / (x1 - x0 + 1), h / (y1 - y0 + 1)), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  return (o, a, b, cx, cy, hue) => { for (let i = a; i < b; i++) { const ed = i % 2 === 0 || !f.length, q = ed ? e : f, k = Math.floor(r() * q.length / 2) * 2; o[i * 4] = cx + (q[k] + r() - mx) * s; o[i * 4 + 1] = cy - (q[k + 1] + r() - my) * s; o[i * 4 + 2] = (r() - .5) * .16; o[i * 4 + 3] = (ed ? 1.2 : .5) * hue; } };
}
/** a figure plan -> the points' places (x, y, z, light; light below 0 = the pink of a warning) and its own small labels */
export function shapeOf(fig, r) {
  const o = new Float32Array(N * 4), L = []; if (!fig) return { o, L };
  if (fig.kind === 'bars') {
    const n = fig.rows.length, top = Math.max(...fig.rows.map((x) => x.v)) || 1, gap = 4.6 / n, w = Math.min(.52, gap * .58), low = -.74, H = 1.72; let i = 0;
    fig.rows.forEach((x, j) => {
      const cx = (j - (n - 1) / 2) * gap, h = Math.max(.05, x.v / top * H), hue = x.v / top < .35 ? -1 : 1, m = j === n - 1 ? N : Math.round((j + 1) * N / n);
      for (; i < m; i++) { const u = r(), y = low + h * r(), side = u < .26 ? (r() < .5 ? -.5 : .5) : r() - .5, cp = u > .86; o.set([cx + side * w, cp ? low + h : y, (r() - .5) * .3, (cp ? 1.5 : u < .26 ? 1.1 : .16 + .4 * (y - low) / h) * hue], i * 4); }
      L.push({ p: [cx, low - .05, 0], t: x.n, b: x.t, c: 'bar' });
    });
    L.push({ p: [0, 1.32, 0], t: fig.cap, b: '', c: 'cap' }); return { o, L };
  }
  if (fig.kind === 'ring') {
    const R = 1.42, m = Math.round(N * .52), hue = fig.low ? -1 : 1, put = wordsOf(fig.lines, 2.2, .74, r);
    for (let i = 0; i < m; i++) { const lit = r() < .30 + .62 * fig.f, k = lit ? r() * fig.f : fig.f + r() * (1 - fig.f), a = 1.5708 - k * 6.2832, q = (r() + r() - 1) * .085, sure = fig.g != null && lit ? (k < fig.g ? 1.5 : .42) : lit ? 1.25 : .10; o.set([Math.cos(a) * (R + q), Math.sin(a) * (R + q), (r() - .5) * .14, sure * (lit ? hue : 1)], i * 4); }
    put(o, m, N, 0, fig.cap ? .10 : 0, 1); if (fig.cap) L.push({ p: [0, -.46, 0], t: fig.cap, b: '', c: 'cap' }); return { o, L };
  }
  wordsOf(fig.lines, 4.7, fig.lines.length > 1 ? 1.9 : 1.55, r)(o, 0, N, 0, 0, fig.low ? -1 : 1); return { o, L };
}

const scene = {
  A: [.45, .66, 1], B: [.7, .5, 1], glow: .36,
  init(G) {
    const V = G.V, r = G.rng(23), P = [], L = [], p = [], c = [], z = []; G.zoom = 1.5; G.shift = -.02;
    for (let i = 0; i < NN; i++) { const y = 1 - (i + .5) / NN * 2, a = i * 2.39996, q = Math.sqrt(1 - y * y), R = 1.75 + .55 * (r() - .5); P.push([Math.cos(a) * q * R * 1.12, y * R * .86, Math.sin(a) * q * R]); }
    for (let i = 0; i < NN; i++) {
      const d = P.map((b, j) => [j, Math.hypot(...V.sub(P[i], b))]).sort((a, b) => a[1] - b[1]); for (let k = 1; k < 4; k++) if (d[k][0] > i || r() < .3) L.push({ p: arc(G, P[i], P[d[k][0]], .06, 8), c: [.11, .19, .38], w: .0056 });
      if (r() < .16) L.push({ p: arc(G, [0, 0, 0], P[i], .25, 20), c: (k) => [.05 + .05 * k, .09 + .08 * k, .22 + .14 * k], w: .0044 }); p.push(...P[i]); const b = .3 + .7 * r(); c.push(.45 * b, .68 * b, 1.1 * b); z.push(.036 + .03 * r());
    }
    this.P = P; this.net = G.lines(L); this.dt = G.dots(new Float32Array(p), new Float32Array(c), new Float32Array(z));
    const m = 5200, a = new Float32Array(m * 3), b = new Float32Array(m * 3), s = new Float32Array(m); for (let i = 0; i < m; i++) { const y = r() * 2 - 1, t = r() * 6.283, q = Math.sqrt(1 - y * y), R = .40 * (.86 + .14 * r()), g = .07 + .16 * r(); a.set([Math.cos(t) * q * R, y * R, Math.sin(t) * q * R], i * 3); b.set([.5 * g, .72 * g, 1.2 * g], i * 3); s[i] = .016 + .012 * r(); }
    this.core = G.dots(a, b, s); const nil = [{ p: [[0, 0, 0], [1, 0, 0]], c: [1, 1, 1], w: .01 }]; this.run = [0, 1, 2, 3].map(() => ({ L: G.lines(nil, { dyn: 1 }), h: 9 })); this.go = G.lines(nil, { dyn: 1 }); this.hit = G.dots(new Float32Array(3), new Float32Array(3), new Float32Array(1), { dyn: 1 }); this.st = G.stars(300, 60);
    /* the net's own light, as points: what the figure is made of */
    const from = new Float32Array(N * 4), sd = new Float32Array(N * 3); for (let i = 0; i < N * 3; i++) sd[i] = r();
    for (let i = 0; i < N; i++) { const u = r(); if (u < .34) { const j = Math.floor(r() * m) * 3; from.set([a[j], a[j + 1], a[j + 2], .34], i * 4); } else { const l = L[Math.floor(r() * L.length)].p, j = Math.floor(r() * (l.length - 1)), q = V.mix(l[j], l[j + 1], r()); from.set([...q, .24], i * 4); } }
    this.pr = G.prog(`#version 300 es
precision highp float;in vec4 a,b;in vec3 sd;uniform mat4 VP;uniform float k,uT,px,minpx,wv,calm;out vec3 c;` + G.LIB + `
vec3 fl(vec3 p){return vec3(n3(p+vec3(0,7.1,1.3)),n3(p+vec3(3.7,0,9.2)),n3(p+vec3(8.3,2.9,0)))*2.-1.;}
void main(){float d=clamp(k*1.6-sd.x*.6,0.,1.);d=d*d*(3.-2.*d);vec3 p=mix(a.xyz,b.xyz,d);float m=sin(d*3.14159),an=m*(2.2+sd.y*1.8);p.xz*=mat2(cos(an),-sin(an),sin(an),cos(an));p*=1.+m*.5*(sd.z-.25);p+=fl(p*1.1+vec3(0,uT*.2,0))*m*.85;p+=fl(p*2.6+uT*.16)*.012*calm;
 float q=length(p.xy)-wv*3.4,w=exp(-q*q*9.)*max(0.,1.-wv)*d;p.z+=w*.55;p.xy*=1.+w*.05;
 float br=mix(a.w,b.w,d);vec3 col=br<0.?mix(vec3(1.,.20,.52),vec3(1.,.62,.80),clamp(-br*.6,0.,1.))*-br:mix(vec3(.22,.46,1.),vec3(.88,.96,1.),clamp(br*.72,0.,1.))*abs(br);col+=vec3(.45,.35,1.)*m*.6;
 float sh=pow(max(0.,sin(p.x*1.3+p.y*.8-uT*1.1)),18.)*.9*d*calm;col*=1.+sh+w*2.2;float tw=.78+.34*sin(uT*2.+sd.y*40.)*calm;vec4 P=VP*vec4(p,1);gl_Position=P;float s=(.0105+.008*sd.z)*px/P.w;gl_PointSize=max(s,minpx);c=col*tw*.40*min(1.,s*s/(minpx*minpx))*smoothstep(0.,.06,k);}`, `#version 300 es
precision highp float;in vec3 c;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;o=vec4(c*exp(-d*2.2),0);}`);
    this.g = G.geo(this.pr, { a: [from, 4], b: [new Float32Array(N * 4), 4], sd: [sd, 3] }, { dyn: 1 }); this.r = r; this.lb = [];
    this.fl = G.shader('vec3 shade(vec2 uv,vec3 ro,vec3 rd){float d=length(uv*vec2(.8,1.));return vec3(.012,.020,.050)*exp(-d*5.)*uP.x;}');
  },
  busy: () => st.on,
  /** the nodes the light stops at: in front, in the picture's free part, far from each other */
  picks(G, n) {
    const want = [[[.69, .33]], [[.70, .33], [.29, .62]], [[.72, .32], [.25, .44], [.64, .68]]][n - 1], used = [];
    return want.map((q) => { let best = 0, bd = 9; this.P.forEach((p, i) => { if (used.includes(i)) return; const s = G.proj(p), d = Math.hypot(s[0] - q[0], s[1] - q[1]) + Math.max(0, s[2] - 6.1) * .4; if (d < bd) { bd = d; best = i; } }); used.push(best); return best; });
  },
  found(G) {                                                          // the reply is in: out to its files
    const ix = st.src.length ? this.picks(G, st.src.length) : []; this.pk = ix; if (!ix.length) return;
    this.go.update(ix.map((i) => ({ p: arc(G, G.V.mul(this.P[i], .2), this.P[i], .28, 44), c: (k) => [.45 + .4 * k, .75 + .2 * k, 1.1], w: .015 })));
    this.hit.set('pos', new Float32Array(ix.flatMap((i) => this.P[i]))); this.hit.set('col', new Float32Array(ix.flatMap(() => [2.4, 3.1, 4]))); this.hit.set('size', new Float32Array(ix.map(() => .19)));
  },
  draw(G, s, t, dt) {
    const calm = G.still; st.tm += dt; st.wave += dt * 1.15;
    if (st.ph === 'ask' && st.k <= 0 && st.next && (calm || st.tm > .85)) { const x = st.next; st.next = null; st.fig = x.fig; st.src = x.src; if (x.fig) { const f = shapeOf(x.fig, this.r); this.g.set('b', f.o); this.lb = f.L; } this.ready = 1; st.ph = 'found'; st.tm = 0; this.need = 1; }
    if (st.ph === 'found' && (calm || st.tm > (st.src.length ? 1.7 : .3))) { if (st.fig) { st.ph = 'shape'; st.tm = 0; } }
    const toK = st.ph === 'shape' ? 1 : 0; st.k = calm ? toK : toK ? Math.min(1, st.k + dt * .62) : Math.max(0, st.k - dt * 1.9);
    st.net += ((st.on ? 1 : 0) - st.net) * (calm ? 1 : 1 - Math.exp(-dt * 6)); const f = sm(st.k * 1.25), n = st.net * (1 - f), pop = .72 + .28 * sm(st.net);
    const oa = .35 + .5 * Math.sin(t * .13), a = (calm ? .3 : oa) * (1 - f) + (calm ? 0 : .13 * Math.sin(t * .42)) * f, see = (d) => G.cam([Math.sin(a) * d, .5 * (1 - f) + .06 * f, Math.cos(a) * d], [0, 0, 0], 40);
    if (this.need) { this.need = 0; see(6.3); this.found(G); }
    see(6.3 / pop);
    this.fl.draw([.6 + .4 * f, 0, 0, 0]); this.st.draw(.5);
    if (n > .01) {
      this.net.draw(.95 * n); this.dt.draw(.85 * n); this.core.draw((1 + .3 * Math.sin(t * 2.1)) * n);
      if (st.ph === 'ask' && !calm) { st.went -= dt; if (st.went <= 0) { st.went = .26; const q = this.run.find((x) => x.h > 1.6); if (q) { q.h = 0; const i = Math.floor(this.r() * NN); q.L.update([{ p: arc(G, G.V.mul(this.P[i], .2), this.P[i], .28, 30), c: (k) => [.4 + .3 * k, .6 + .2 * k, 1.1], w: .012 }]); } } }
      this.run.forEach((x) => { if (x.h < 1.6) { x.h += dt * 1.7; x.L.draw(1.5 * n * clamp((1.6 - x.h) * 2), Math.min(1.02, x.h), .7, x.h < 1 ? 1 : 0); } });
      if (st.ph !== 'ask' && this.pk && this.pk.length) { const h = calm ? 1.5 : st.tm / .62 + (st.ph === 'shape' ? 9 : 0); this.go.draw(1.5 * n, Math.min(1.02, h), 0, h < 1 ? 1 : 0); if (h > 1) this.hit.draw(Math.min(1, (h - 1) * 4) * n); }
    }
    if (st.k > 0) { this.pr.use().m('VP', G.VP).f('k', st.k).f('uT', calm ? 2.6 : t).f('px', G.px()).f('minpx', Math.max(1.35, G.W / 402 * .95)).f('wv', calm ? 9 : st.wave).f('calm', calm ? 0 : 1); G.depth(false); G.blend('add'); this.g.draw(G.gl.POINTS); G.blend(); }
    this.tags(G, n, f);
  },
  /* the words in the picture: real text on top, so they stay sharp and never cover the answer */
  tags(G, n, f) {
    const W = box.clientWidth || 402, H = box.clientHeight || 323, L = [];
    if (st.ph !== 'ask' && this.pk) { const h = G.still ? 1 : st.ph === 'shape' ? 1 : sm((st.tm - .6) * 4), o = G.still && st.fig ? 0 : h * clamp(1 - f * 2.4); if (o > .01) st.src.forEach((x, i) => { if (this.pk[i] != null) L.push({ p: this.P[this.pk[i]], t: x.n, b: x.a, c: 'src', o }); }); }
    if (st.k > .6) { const o = sm((st.k - .62) * 3); this.lb.forEach((x) => L.push({ ...x, o })); }
    TAG.forEach((T, i) => {
      const x = L[i]; if (!x) { if (!T.e.hidden) T.e.hidden = true; return; } const key = x.t + '|' + x.b + '|' + x.c;
      if (T.t !== key) { T.t = key; T.a.textContent = x.t; T.b.textContent = x.b; T.b.hidden = !x.b; T.e.dataset.k = x.c; T.e.hidden = false; T.w = T.e.offsetWidth; T.h = T.e.offsetHeight; } else if (T.e.hidden) { T.e.hidden = false; T.w = T.e.offsetWidth; T.h = T.e.offsetHeight; }
      const q = G.proj(x.p), px = q[0] * W, py = q[1] * H, right = px < W / 2; let X = px - T.w / 2, Y = py; if (x.c === 'src') { X = clamp(right ? px - 18 : px - T.w + 18, 16, W - T.w - 16); Y = py < H * .5 ? py - T.h - 11 : py + 11; Y = clamp(Y, 52, H - T.h - 34); } else if (x.c === 'cap') Y = py - T.h / 2;
      T.e.style.transform = `translate3d(${X.toFixed(1)}px,${Y.toFixed(1)}px,0)`; T.e.style.opacity = x.o.toFixed(3);
    });
  }
};

/* ------------------------------------------------------------------ when it plays */
function make() { if (S || dead) return S; S = stage(box, scene, { state: st, lost: () => { S = null; dead = true; off(); } }); if (!S) dead = true; else if (!st.on) S.hold(true); window.JMIND = { get stage() { return S; }, st, figure: figureOf, off }; return S; }
function on() { if (!make()) return false; if (!st.on) { st.on = true; st.net = 0; view.classList.add('jm-on'); if (window.__jhud && window.__jhud.hold) setTimeout(() => { if (st.on) window.__jhud.hold(true); }, 420); } S.hold(false); return true; }
let bye = 0;
function off() { if (!st.on && !view.classList.contains('jm-on')) return; st.on = false; st.next = null; if (window.__jhud && window.__jhud.hold) window.__jhud.hold(false); view.classList.remove('jm-on'); clearTimeout(bye); bye = setTimeout(() => { if (!st.on) { st.ph = 'rest'; st.k = 0; st.fig = null; if (S) S.hold(true); } }, 480); }
addEventListener('jarvis:ask', () => { clearTimeout(bye); if (!on()) return; st.next = null; st.ph = 'ask'; st.tm = 0; st.went = .1; S.poke(); });
addEventListener('jarvis:reply', (e) => { if (!st.on || !S) return; const r = e.detail || {}, fig = figureOf(r.text), src = sourcesOf(r.from); if (!fig && !src.length) { off(); return; } st.next = { fig, src }; S.poke(); });
new MutationObserver(() => { if (card.dataset.empty === '1') off(); }).observe(card, { attributes: true, attributeFilter: ['data-empty'] });
/* the rings' handle: his words run through the figure too; the mic brings the rings back, they are what listens */
(function hook(n) {
  const H = window.__jhud; if (!H) { if (n < 40) setTimeout(() => hook(n + 1), 150); return; }
  const w = H.word, s = H.setState; H.word = function (...a) { if (st.on && st.wave > .34) { st.wave = 0; if (S) S.poke(); } return w.apply(H, a); };
  H.setState = function (x) { if (x === 'listening') off(); else if (x === 'speaking' && st.on) st.wave = 0; return s.call(H, x); };
})(0);
/* made ready before it is needed: at the first touch of the ask box, or in a quiet moment once the film is over */
const busy = () => D.documentElement.classList.contains('oly-intro-on') || D.documentElement.classList.contains('forge-on') || D.hidden;
const early = () => { if (!busy()) make(); }; $('ask').addEventListener('focusin', early, { once: true }); $('sugg').addEventListener('pointerdown', early, { once: true, passive: true });
(function quiet(n) { setTimeout(() => { if (S || dead) return; if (busy()) { if (n < 200) quiet(n + 1); return; } (window.requestIdleCallback || setTimeout)(make); }, n ? 900 : 2600); })(0);
