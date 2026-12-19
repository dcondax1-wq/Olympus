/* Hub 08 · Scout, the crawler (owner 12-19, the TikTok he sent: a spider crawling an NVDA 10-Q, pink boxes on the figures, a green bar
 * on the row it extracts, "32 figures · 7 observations", Pause / 10 / 0.5x 1x 2x 4x / LIVE / Jump to statements / Ask; "always
 * continuing to learn and read and adapt, whether it's business, trading or whatever money important lessons").
 * One canvas: the document is laid out once per doc (words, tables, headings) and painted to a bitmap; each frame draws the visible slice,
 * then the live layer: word boxes that fade behind the reader, a pink box on every figure read, the green row bar, the section chip, the
 * observation that pops when it learns one (it shrinks to a chip and stays), the web threads, and the spider (8 legs, two-bone IK, a
 * stepping gait whose feet land on words). It reads the documents the nightly build made (nq/hubs/crawler.json: company filings from
 * SEC EDGAR, the Fed's statement, Treasury yields, the NQ futures week + lessons measured since 2021) in turn, new ones first, and
 * remembers where it stopped on this phone. Ask searches what it has learned, on the phone. Never an account file, no outside call. */
const D = document, WIN = window;
const PERF = WIN.OlyPerf || null;
const $ = (id) => D.getElementById(id);
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const nowS = () => performance.now() / 1000;
const hash = (s) => { let h = 2166136261; s = String(s); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967296; };
const SANS = '-apple-system, BlinkMacSystemFont, "Helvetica Neue", Helvetica, Arial, sans-serif';
const MONO = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace';
const NUM = /^[(\-+\u2212$]*\d[\d,./\-]*%?\)?[,.;:)]*$/;
const MONTH = /^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?,?$/;
const norm = (s) => String(s || '').replace(/^[($\u201c]+/, '').replace(/[),;:.\u201d]+$/, '');
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: it just starts over */ } },
};
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
const DW = { w: 0.085, h: 0.06, d: 0.15, n: 0.3, o: 1.9, sec: 0.35, row: 0.1 };          // seconds a step takes at 1x
const cv = $('crawl'), ctx = cv.getContext('2d');
const mc = D.createElement('canvas').getContext('2d');
const S = {
  data: null, queue: [], qi: 0, L: null, step: 0, dwell: 0.6, cur: 0, speed: 1, run: true, live: true,
  view: 0, vv: 0, drag: null, slide: 0, fade: 1, swap: null, figs: 0, obsN: 0, pops: [], chips: [], fth: [], row: null,
  secI: 0, secAt: -9, swing: null, sayT: 0, t: nowS(), saveT: 0, pal: {}, W: 0, H: 0, dpr: 1, fs: 1, sp: 1, docX: 14, docW: 360,
  top: 120, bot: 220, bx: 0, by: 0, bvx: 0, bvy: 0, ang: -1.2, legs: [], mem: {}, asofDay: '',
};
const HUB = WIN.HUB = { ready: false, frames: 0, error: '', read: { figures: 0, obs: 0, docs: 0 }, probe };

function palette() {
  const cs = getComputedStyle(D.body), v = (k) => cs.getPropertyValue('--cr-' + k).trim();
  const p = {};
  for (const k of ['bg', 'ink', 'head', 'dim', 'rule', 'mark', 'pink', 'pinkfill', 'pinkink', 'blue', 'cyan', 'body', 'green', 'greenink', 'teal']) p[k] = v(k) || '#888';
  return p;
}

function measure() {
  const W = Math.max(280, WIN.innerWidth), H = Math.max(400, WIN.innerHeight);
  const tier = D.documentElement.getAttribute('data-oly-tier');
  S.W = W; S.H = H;
  S.dpr = Math.min(WIN.devicePixelRatio || 1, tier === 'lite' || tier === 'off' ? 2 : 3);
  cv.width = Math.round(W * S.dpr); cv.height = Math.round(H * S.dpr);
  S.fs = clamp(W / 402, 1, 1.25); S.sp = clamp(W / 402, 0.9, 1.3);
  S.docW = Math.min(W - 28, 720); S.docX = Math.round((W - S.docW) / 2);
  const top = D.querySelector('.hub-top').getBoundingClientRect().bottom, pill = $('crPill').getBoundingClientRect().top;
  S.top = top + 6; S.bot = H - pill + 14;
}

/* ---------------------------------------------------------------- layout: blocks -> tokens (reading order) + steps */
function layout(doc) {
  const fs = S.fs, X = S.docX, Wd = S.docW;
  const F = { title: `700 ${13 * fs}px ${SANS}`, sub: `400 ${9.5 * fs}px ${SANS}`, h: `700 ${11 * fs}px ${SANS}`, p: `400 ${10.5 * fs}px ${SANS}`,
    u: `italic 400 ${9.5 * fs}px ${SANS}`, th: `600 ${9 * fs}px ${SANS}`, td: `400 ${10 * fs}px ${SANS}`, mk: `700 ${8 * fs}px ${MONO}`,
    lab: `800 ${16 * fs}px ${SANS}`, chip: `700 ${8.5 * fs}px ${MONO}` };
  const LH = { title: 17 * fs, sub: 13 * fs, h: 15 * fs, p: 15 * fs, u: 13 * fs, th: 12 * fs, td: 15 * fs };
  const L = { doc, toks: [], steps: [], rules: [], marks: [], secs: [], tabs: [], H: 0, F };
  let y = 4, bi = -1;
  const tok = (t, role, k, x, yy, w, h, f, extra) => {
    const i = L.toks.length;
    L.toks.push(Object.assign({ t, role, k, x, y: yy, w, h, f, bl: yy + h * 0.74, read: -99, done: false, touch: -99, fill: false, bi,
      box: k === 'w' && hash(doc.id + '/' + i) < 0.45, c: hash(i + ':' + doc.id) < 0.58 ? 'pink' : 'blue' }, extra || {}));
    L.steps.push({ k: 't', i });
    return i;
  };
  const kindOf = (w, base) => (NUM.test(w) ? 'n' : MONTH.test(w) ? 'd' : base);
  const wrap = (text, role, base, x, maxW, f, h, align) => {
    mc.font = f;
    const sp = mc.measureText(' ').width, words = String(text || '').split(/\s+/).filter(Boolean);
    let line = [], lw = 0;
    const flush = () => {
      if (!line.length) return;
      let cx = align === 'right' ? x + maxW - lw : x;
      for (const [w, ww] of line) { tok(w, role, kindOf(w, base), cx, y, ww, h, f); cx += ww + sp; }
      y += h; line = []; lw = 0;
    };
    for (const w of words) {
      const ww = mc.measureText(w).width;
      if (line.length && lw + sp + ww > maxW) flush();
      lw += (line.length ? sp : 0) + ww; line.push([w, ww]);
    }
    flush();
  };
  const table = (b) => {
    const cols = b.c || [], rows = b.r || [];
    const n = Math.max(cols.length, rows.reduce((m, r) => Math.max(m, r.length), 0));
    mc.font = F.td;
    let c1 = 0;
    for (const r of rows) c1 = Math.max(c1, mc.measureText(String(r[0] || '')).width);
    c1 = Math.min(c1 + 12 * fs, Wd * 0.52);
    if (n <= 3) c1 = Math.max(c1, Wd * 0.5);
    const cw = (Wd - c1) / Math.max(1, n - 1), hy = y;
    let maxY = y;
    for (let c = 0; c < n; c++) {
      const txt = String(cols[c] || '');
      if (!txt) continue;
      y = hy;
      if (c === 0) wrap(txt, 'dim', 'w', X, c1 - 8, F.th, LH.th);
      else wrap(txt, 'dim', 'w', X + c1 + (c - 1) * cw + 4, cw - 6, F.th, LH.th, 'right');
      maxY = Math.max(maxY, y);
    }
    y = maxY + 2;
    L.rules.push({ x: X + c1, y, w: Wd - c1, a: 1 });
    y += 3;
    for (const r of rows) {
      const ry = y, lab = String(r[0] || '');
      L.steps.push({ k: 'row', y: ry, h: LH.td });
      mc.font = F.td;
      const lw = mc.measureText(lab).width;
      const lf = lw > c1 - 8 ? `400 ${Math.max(7.5, (10 * fs * (c1 - 8)) / lw).toFixed(2)}px ${SANS}` : F.td;
      wrap(lab, 'ink', 'w', X, 9999, lf, LH.td);
      for (let c = 1; c < n; c++) {
        const txt = String(r[c] == null ? '' : r[c]);
        if (!txt) continue;
        mc.font = F.td;
        const w = mc.measureText(txt).width, right = X + c1 + c * cw - 2;
        tok(txt, 'ink', NUM.test(txt) ? 'n' : 'w', right - w, ry, w, LH.td, F.td, { ctx: lab + ' \u00b7 ' + String(cols[c] || ''), cell: 1 });
      }
      y = ry + LH.td;
      L.rules.push({ x: X, y: y - 1, w: Wd, a: 0.55 });
    }
  };
  wrap(doc.title, 'head', 'h', X, Wd, F.title, LH.title);
  L.secs.push({ t0: 0, t1: L.toks.length });          // the title is section 0: it gets the pink chip first, like the clip
  wrap(doc.sub, 'dim', 'w', X, Wd, F.sub, LH.sub);
  y += 6; L.rules.push({ x: X, y, w: Wd, a: 1 }); y += 8;
  const base = 10 + Math.floor(hash(doc.id) * 20);
  (doc.blocks || []).forEach((b, j) => {
    bi = j;
    if (b.t === 'h') {
      y += 12 * fs;
      const mk = 20 * fs, si = L.secs.length;
      L.marks.push({ x: X, y: y + 2 * fs, n: base + si });
      L.steps.push({ k: 'sec', si });
      const t0 = L.toks.length;
      wrap(b.x, 'head', 'h', X + mk, Wd - mk, F.h, LH.h);
      L.secs.push({ t0, t1: L.toks.length });
      y += 3 * fs;
    } else if (b.t === 'u') {
      wrap(b.x, 'dim', 'w', X, Wd, F.u, LH.u, 'right');
    } else if (b.t === 'p') {
      y += 2 * fs; wrap(b.x, 'ink', 'w', X, Wd, F.p, LH.p); y += 6 * fs;
    } else if (b.t === 'tab') {
      y += 2 * fs; L.tabs.push(L.steps.length); table(b); y += 8 * fs;
    } else if (b.t === 'o') {
      const want = norm(b.a);
      let a = -1;
      for (let i = L.toks.length - 1; i >= 0 && a < 0; i--) if (want && norm(L.toks[i].t) === want) a = i;
      for (let i = L.toks.length - 1; i >= 0 && a < 0; i--) if (L.toks[i].k === 'n') a = i;
      if (a < 0) a = Math.max(0, L.toks.length - 1);
      L.steps.push({ k: 'o', o: b, a });
    }
  });
  L.H = y + 80 * fs;
  return L;
}

function paint(L) {
  const p = S.pal, W = S.W;
  let d = S.dpr;
  while (W * d * L.H * d > 15e6 && d > 1) d -= 0.25;
  const c = D.createElement('canvas');
  c.width = Math.ceil(W * d); c.height = Math.ceil(L.H * d);
  const g = c.getContext('2d');
  g.scale(d, d);
  g.fillStyle = p.rule;
  for (const r of L.rules) { g.globalAlpha = r.a; g.fillRect(r.x, r.y, r.w, Math.max(1 / d, 0.6)); }
  g.globalAlpha = 1;
  g.font = L.F.mk; g.lineWidth = 1; g.strokeStyle = p.mark; g.fillStyle = p.mark;
  for (const m of L.marks) {
    const t = String(m.n), w = g.measureText(t).width + 6 * S.fs;
    g.strokeRect(m.x + 0.5, m.y + 0.5, w, 11 * S.fs); g.fillText(t, m.x + 3 * S.fs, m.y + 8.6 * S.fs);
  }
  let f = '';
  for (const t of L.toks) {
    if (t.f !== f) { g.font = t.f; f = t.f; }
    g.fillStyle = p[t.role] || p.ink;
    g.fillText(t.t, t.x, t.bl);
  }
  L.bmp = c; L.bd = d;
}

/* ---------------------------------------------------------------- the library: new documents first, resume where it stopped */
function seenSet() { return new Set(store.get('scout.seen.v1', [])); }
function markSeen(doc) {
  const s = store.get('scout.seen.v1', []), k = doc.id + ':' + doc.hash;
  if (!s.includes(k)) { s.push(k); store.set('scout.seen.v1', s.slice(-200)); }
}
function buildQueue(docs) {
  const seen = seenSet();
  const q = docs.filter((d) => !seen.has(d.id + ':' + d.hash)).concat(docs.filter((d) => seen.has(d.id + ':' + d.hash)));
  const pos = store.get('scout.pos.v1', null);
  if (pos) {
    const i = q.findIndex((d) => d.id === pos.id && d.hash === pos.h);
    if (i > 0) q.unshift(q.splice(i, 1)[0]);
    return { q, at: i >= 0 ? pos.s : 0 };
  }
  return { q, at: 0 };
}

function setDoc(doc, at) {
  const L = layout(doc);
  paint(L);
  S.L = L; S.step = 0; S.dwell = 0.5; S.cur = 0; S.figs = 0; S.obsN = 0; S.pops = []; S.chips = []; S.fth = []; S.row = null;
  S.secI = 0; S.secAt = nowS(); S.live = true;
  if (at > 0) {
    const n = Math.min(at, L.steps.length - 1);
    for (let s = 0; s < n; s++) {
      const st = L.steps[s];
      if (st.k === 't') { const k = L.toks[st.i]; if (!k.done && k.k === 'n') S.figs++; k.done = true; S.cur = st.i; }
      else if (st.k === 'o') { st.done = true; S.obsN++; L.toks[st.a].fill = true; S.chips.push({ a: st.a, l: st.o.l }); }
      else if (st.k === 'sec') S.secI = st.si;
    }
    S.step = n;
  }
  const k = L.toks[S.cur] || L.toks[0];
  S.view = clamp(k.y - focusY(), -S.top, Math.max(-S.top, L.H - (S.H - S.bot)));
  hud();
}

function focusY() { return (S.H - S.top - S.bot) * 0.42 + S.top; }

/* ---------------------------------------------------------------- reading */
function enter(st, t) {
  const L = S.L;
  if (st.k === 't') {
    const k = L.toks[st.i];
    S.cur = st.i;
    if (S.row && k.y !== S.row.y) S.row = null;        // the green bar leaves with its row
    const first = !k.done;
    k.done = true; k.read = t;
    if (S.row && k.y === S.row.y) { S.row.x0 = S.row.x0 == null ? k.x - 4 : Math.min(S.row.x0, k.x - 4); S.row.x1 = Math.max(S.row.x1 || 0, k.x + k.w + 4); }
    if (k.k === 'n') {
      if (first) { S.figs++; HUB.read.figures++; }
      S.fth.push({ i: st.i, t }); if (S.fth.length > 3) S.fth.shift();
      hud();
    }
    return DW[k.k] || DW.w;
  }
  if (st.k === 'row') { S.row = { y: st.y, h: st.h, x0: null, x1: null, t }; return DW.row; }
  if (st.k === 'sec') { S.secI = st.si; S.secAt = t; S.row = null; return DW.sec; }
  if (st.k === 'o') {
    const a = L.toks[st.a];
    a.fill = true;
    if (!st.done) { st.done = true; S.obsN++; HUB.read.obs++; S.chips.push({ a: st.a, l: st.o.l }); }
    S.pops.push({ a: st.a, l: st.o.l, t });
    const m = S.mem[st.o.id], adapted = m && m.was && m.d === S.asofDay;
    say(adapted ? 'Adapted today' : 'Observation ' + S.obsN, st.o.x + (adapted ? ' Before: ' + m.was : ''));
    hud();
    return DW.o;
  }
  return 0;
}

function finishDoc(t) {
  if (S.swap || !S.L) return;
  markSeen(S.L.doc); HUB.read.docs++;
  S.swap = { t0: t, out: true };
}

function tick(t, dt) {
  const L = S.L;
  if (!L) return;
  if (S.swap) {
    const p = (t - S.swap.t0) / 0.55;
    if (S.swap.out) {
      S.fade = clamp(1 - p, 0, 1); S.slide = -36 * clamp(p, 0, 1);
      if (p >= 1) {
        S.qi = (S.qi + 1) % S.queue.length;
        const sy = S.by - S.view;
        setDoc(S.queue[S.qi], 0);
        S.by = sy + S.view; S.swing = { x: S.bx, y: S.by - 200, t };
        S.swap = { t0: t, out: false };
      }
    } else {
      S.fade = clamp(p, 0, 1); S.slide = 36 * (1 - clamp(p, 0, 1));
      if (p >= 1) { S.swap = null; S.fade = 1; S.slide = 0; }
    }
  } else if (S.run) {
    S.dwell -= dt * S.speed;
    let guard = 0;
    while (S.dwell <= 0 && guard++ < 60) {
      if (S.step >= L.steps.length) { finishDoc(t); break; }
      S.dwell += enter(L.steps[S.step++], t);
    }
  }
  if (S.sayT && t > S.sayT) { S.sayT = 0; $('crSay').classList.remove('is-on'); }
  if (t - S.saveT > 2) { S.saveT = t; store.set('scout.pos.v1', { id: L.doc.id, h: L.doc.hash, s: S.step }); }
  follow(dt);
  spider(t, dt);
}

function follow(dt) {
  const L = S.L, k = L.toks[S.cur] || L.toks[0];
  const minV = -S.top, maxV = Math.max(minV, L.H - (S.H - S.bot));
  if (S.drag) return;
  if (S.live) S.view += (clamp(k.y - focusY(), minV, maxV) - S.view) * (1 - Math.exp(-dt * 3.2));
  else { S.view = clamp(S.view + S.vv * dt, minV, maxV); S.vv *= Math.exp(-dt * 3.5); }
}

/* ---------------------------------------------------------------- the spider: body spring, 8 legs, alternating gait, IK */
const LEGS = [[8, -4, -0.62, 88], [3, -5, -1.34, 98], [-2, -5, -1.98, 95], [-7, -4, -2.55, 88]];   // long legs, like the clip
function initLegs() {
  S.legs = [];
  for (const side of [1, -1]) {
    LEGS.forEach(([hx, hy, ra, rr], j) => S.legs.push({ hx, hy: hy * side, ra: ra * side, rr, g: (j + (side > 0 ? 0 : 1)) % 2, fx: S.bx, fy: S.by, sw: null }));
  }
  const s = S.sp;
  for (const l of S.legs) { const r = rest(l, s); l.fx = r[0]; l.fy = r[1]; }
}
function rest(l, s) {
  const c = Math.cos(S.ang), n = Math.sin(S.ang), lx = Math.cos(l.ra) * l.rr * s, ly = Math.sin(l.ra) * l.rr * s;
  return [S.bx + lx * c - ly * n, S.by + lx * n + ly * c];
}
function hip(l, s) {
  const c = Math.cos(S.ang), n = Math.sin(S.ang);
  return [S.bx + (l.hx * c - l.hy * n) * s, S.by + (l.hx * n + l.hy * c) * s];
}
function nearTok(x, y, r) {
  const L = S.L;
  if (!L) return null;
  let best = null, bd = r * r;
  for (let i = lowerBound(L.toks, y - 30), n = L.toks.length; i < n; i++) {
    const k = L.toks[i];
    if (k.y > y + 30) break;
    const cx = clamp(x, k.x, k.x + k.w), cy = k.y + k.h * 0.55, d = (cx - x) * (cx - x) + (cy - y) * (cy - y);
    if (d < bd) { bd = d; best = [k, cx, cy]; }
  }
  return best;
}
function lowerBound(toks, y) {
  let lo = 0, hi = toks.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (toks[m].y < y) lo = m + 1; else hi = m; }
  return lo;
}
function spider(t, dt) {
  const L = S.L, k = L.toks[S.cur] || L.toks[0], s = S.sp;
  const px = k.x + k.w * 0.5, py = k.y + k.h * 0.55;
  const tx = px - 12 * s, ty = py + 28 * s;
  const kk = 70 * (0.6 + 0.4 * Math.min(S.speed, 4)), dd = 2 * Math.sqrt(kk);
  const far = Math.hypot(tx - S.bx, ty - S.by);
  if (far > S.H * 0.7 && !S.swing) S.swing = { x: S.bx, y: S.by, t };
  S.bvx += ((tx - S.bx) * kk - S.bvx * dd) * dt; S.bvy += ((ty - S.by) * kk - S.bvy * dd) * dt;
  const v = Math.hypot(S.bvx, S.bvy), vmax = 1600;
  if (v > vmax) { S.bvx *= vmax / v; S.bvy *= vmax / v; }
  S.bx += S.bvx * dt; S.by += S.bvy * dt;
  if (!S.run) S.by += Math.sin(t * 2.2) * 0.04;
  const want = Math.atan2(py - S.by, px - S.bx);
  let da = want - S.ang;
  while (da > Math.PI) da -= 2 * Math.PI;
  while (da < -Math.PI) da += 2 * Math.PI;
  if (Math.hypot(px - S.bx, py - S.by) > 6) S.ang += da * (1 - Math.exp(-dt * 6));
  const reach = (47 + 58) * s, stepD = 29 * s, dur = 0.15 / clamp(Math.sqrt(S.speed), 0.75, 2);
  const busy = [0, 0];
  for (const l of S.legs) if (l.sw) busy[l.g]++;
  for (const l of S.legs) {
    if (l.sw) {
      const u = (t - l.sw.t0) / l.sw.d;
      if (u >= 1) {
        l.fx = l.sw.x1; l.fy = l.sw.y1; l.sw = null;
        const hit = nearTok(l.fx, l.fy, 4);
        if (hit) hit[0].touch = t;
      }
      continue;
    }
    const r = rest(l, s), h = hip(l, s);
    const off = Math.hypot(l.fx - r[0], l.fy - r[1]), str = Math.hypot(l.fx - h[0], l.fy - h[1]);
    if ((off > stepD && !busy[1 - l.g]) || str > reach * 1.05) {
      let x1 = r[0] + S.bvx * 0.09, y1 = r[1] + S.bvy * 0.09;
      const snap = nearTok(x1, y1, 12 * s);
      if (snap) { x1 = snap[1]; y1 = snap[2]; }
      if (str > reach * 2.2) { l.fx = x1; l.fy = y1; continue; }
      l.sw = { x0: l.fx, y0: l.fy, x1, y1, t0: t, d: dur };
      busy[l.g]++;
    }
  }
}
function legFoot(l, t, s) {
  if (!l.sw) return [l.fx, l.fy, 0];
  const u = clamp((t - l.sw.t0) / l.sw.d, 0, 1), e = u * u * (3 - 2 * u), lift = Math.sin(Math.PI * u);
  const ox = Math.cos(S.ang + Math.sign(l.hy) * Math.PI / 2) * 5 * s * lift, oy = Math.sin(S.ang + Math.sign(l.hy) * Math.PI / 2) * 5 * s * lift;
  return [l.sw.x0 + (l.sw.x1 - l.sw.x0) * e + ox, l.sw.y0 + (l.sw.y1 - l.sw.y0) * e + oy, lift];
}
function knee(h, f, l1, l2) {
  const dx = f[0] - h[0], dy = f[1] - h[1], d0 = Math.hypot(dx, dy) || 0.001;
  const d = clamp(d0, Math.abs(l1 - l2) + 0.5, l1 + l2 - 0.5), a = Math.atan2(dy, dx);
  const off = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
  const k1 = [h[0] + Math.cos(a + off) * l1, h[1] + Math.sin(a + off) * l1], k2 = [h[0] + Math.cos(a - off) * l1, h[1] + Math.sin(a - off) * l1];
  const d1 = (k1[0] - S.bx) ** 2 + (k1[1] - S.by) ** 2, d2 = (k2[0] - S.bx) ** 2 + (k2[1] - S.by) ** 2;
  const kn = d1 > d2 ? k1 : k2;
  const fx = d0 > l1 + l2 ? h[0] + (dx / d0) * (l1 + l2 - 0.5) : f[0], fy = d0 > l1 + l2 ? h[1] + (dy / d0) * (l1 + l2 - 0.5) : f[1];
  return [kn, [fx, fy]];
}

/* ---------------------------------------------------------------- drawing */
function rr(g, x, y, w, h, r) {
  g.beginPath();
  if (g.roundRect) g.roundRect(x, y, w, h, r); else g.rect(x, y, w, h);
}
function render(t) {
  const g = ctx, p = S.pal, L = S.L;
  g.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
  g.globalAlpha = 1;
  g.fillStyle = p.bg; g.fillRect(0, 0, S.W, S.H);
  if (!L) return;
  const v = S.view - S.slide;
  g.save();
  g.globalAlpha = S.fade;
  g.translate(0, -v);
  const y0 = Math.max(0, v), y1 = Math.min(L.H, v + S.H);
  const i0 = lowerBound(L.toks, y0 - 40), i1 = lowerBound(L.toks, y1 + 10);
  const sec = L.secs[S.secI], sa = t - S.secAt, secFill = sec ? (sa < 2.6 ? 0.92 : Math.max(0, 0.92 - (sa - 2.6) * 3.2)) : 0;
  const inRow = (k) => S.row && S.row.x0 != null && k.y === S.row.y && k.x >= S.row.x0 && k.x + k.w <= S.row.x1 + 1;
  /* under the text: only the quick flash of a figure just read */
  for (let i = i0; i < i1; i++) {
    const k = L.toks[i];
    if (!k.fill && k.k === 'n' && t - k.read < 0.32 && !inRow(k)) { g.globalAlpha = S.fade * 0.75 * (1 - (t - k.read) / 0.32); g.fillStyle = p.pink; g.fillRect(k.x - 2.5, k.y + 1, k.w + 5, k.h - 1.5); }
  }
  g.globalAlpha = S.fade;
  g.drawImage(L.bmp, 0, y0 * L.bd, L.bmp.width, Math.max(1, (y1 - y0) * L.bd), 0, y0, S.W, Math.max(1, y1 - y0));
  /* over the text: the section chip, the green row bar, filled figures. The words are written again on top, so the printed copy
     underneath is covered, never half-showing beside them */
  if (secFill > 0) {
    g.fillStyle = p.pinkfill; g.globalAlpha = S.fade * secFill;
    for (let i = sec.t0; i < sec.t1; i++) { const k = L.toks[i]; g.fillRect(k.x - 3, k.y + 1, k.w + 6.5, k.h - 1); }
  }
  if (S.row && S.row.x0 != null) {
    g.globalAlpha = S.fade; g.fillStyle = p.green;
    g.fillRect(S.row.x0, S.row.y + 1, Math.max(0, S.row.x1 - S.row.x0), S.row.h - 1.5);
  }
  g.globalAlpha = S.fade; g.fillStyle = p.pinkfill;
  for (let i = i0; i < i1; i++) { const k = L.toks[i]; if (k.fill) g.fillRect(k.x - 2.5, k.y + 1, k.w + 5, k.h - 1.5); }
  /* over the text: boxes, redrawn ink on the fills, chips, threads, labels, spider */
  g.lineWidth = 1;
  for (let i = i0; i < i1; i++) {
    const k = L.toks[i];
    let a = 0, col = '';
    if (k.k === 'n' && k.done) { const age = t - k.read, b = age < 0.32 ? 3 * (1 - age / 0.32) : 0; g.globalAlpha = S.fade * 0.95; g.strokeStyle = p.pink; g.lineWidth = 1.2; g.strokeRect(k.x - 2.5 - b, k.y + 1 - b, k.w + 5 + 2 * b, k.h - 1.5 + 2 * b); g.lineWidth = 1; continue; }
    if (k.k === 'd' && k.done) { a = 0.85; col = p.pink; }
    else if (k.box && k.done && t - k.read < 2.3) { a = 0.9 * (1 - (t - k.read) / 2.3); col = k.c === 'pink' ? p.pink : p.blue; }
    if (t - k.touch < 0.9) { const at = 0.95 * (1 - (t - k.touch) / 0.9); if (at > a) { a = at; col = p.blue; } }
    if (a > 0.02) { g.globalAlpha = S.fade * a; g.strokeStyle = col; g.strokeRect(k.x - 1.5, k.y + 1.5, k.w + 3, k.h - 2.5); }
  }
  g.globalAlpha = S.fade;
  let f = '';
  const redraw = (k, col) => { if (k.f !== f) { g.font = k.f; f = k.f; } g.fillStyle = col; g.fillText(k.t, k.x, k.bl); };
  for (let i = i0; i < i1; i++) { const k = L.toks[i]; if (k.fill) redraw(k, p.pinkink); }
  if (S.row && S.row.x0 != null) for (let i = i0; i < i1; i++) { const k = L.toks[i]; if (inRow(k)) redraw(k, p.greenink); }
  if (secFill > 0) {
    g.globalAlpha = S.fade * Math.min(1, secFill / 0.92);
    for (let i = sec.t0; i < sec.t1; i++) redraw(L.toks[i], p.pinkink);
    g.globalAlpha = S.fade;
  }
  if (secFill < 0.35 && sec) {
    g.strokeStyle = p.pink; g.globalAlpha = S.fade * 0.85;
    const a = L.toks[sec.t0], b = L.toks[sec.t1 - 1];
    if (a && b) g.strokeRect(a.x - 3, a.y + 1, Math.max(b.x + b.w - a.x, 10) + 6, b.y + b.h - a.y - 1);
    g.globalAlpha = S.fade;
  }
  // chips: every observation learned in this doc stays as a small pink tag by its figure
  g.font = L.F.chip;
  const pops = new Set(S.pops.filter((q) => t - q.t < 3.4).map((q) => q.a));
  for (const c of S.chips) {
    const k = L.toks[c.a];
    if (!k || pops.has(c.a) || k.y < y0 - 20 || k.y > y1 + 20) continue;
    const w = g.measureText(c.l).width + 8 * S.fs, h = 12 * S.fs;
    const x = chipX(k, w);
    g.globalAlpha = S.fade * 0.92; g.fillStyle = p.pinkfill; rr(g, x, k.y - 1, w, h, 3); g.fill();
    g.fillStyle = p.pinkink; g.fillText(c.l, x + 4 * S.fs, k.y - 1 + 9 * S.fs);
  }
  threads(g, t);
  // the observation that just popped: big, pink, like the clip's "January 25,"
  S.pops = S.pops.filter((q) => t - q.t < 3.6);
  g.font = L.F.lab;
  for (const q of S.pops) {
    const k = L.toks[q.a], age = t - q.t;
    const w = g.measureText(q.l).width + 18 * S.fs, h = 27 * S.fs;
    const x = clamp(k.x - 6, S.docX, S.docX + S.docW - w), y = k.y - h - 6;
    const u = clamp(age / 0.3, 0, 1), sc = REDUCE ? 1 : Math.max(0.05, 1 + 2.70158 * Math.pow(u - 1, 3) + 1.70158 * Math.pow(u - 1, 2));
    const al = age > 3.25 ? clamp(1 - (age - 3.25) / 0.35, 0, 1) : 1;
    g.save();
    g.globalAlpha = S.fade * al;
    g.translate(x + w / 2, y + h / 2); g.scale(sc, sc);
    g.shadowColor = p.pinkfill; g.shadowBlur = 16;
    g.fillStyle = p.pinkfill; rr(g, -w / 2, -h / 2, w, h, 4); g.fill();
    g.shadowBlur = 0;
    g.fillStyle = p.pinkink; g.fillText(q.l, -w / 2 + 9 * S.fs, h / 2 - 8 * S.fs);
    g.restore();
    g.globalAlpha = S.fade * al * 0.9; g.strokeStyle = p.cyan; g.lineWidth = 1;
    g.beginPath(); g.moveTo(S.bx + Math.cos(S.ang) * 14 * S.sp, S.by + Math.sin(S.ang) * 14 * S.sp); g.lineTo(x + w * 0.5, y + h); g.stroke();
  }
  drawSpider(g, t);
  g.restore();
}

/* where a tag hides the fewest printed words on its line: just right of its figure, else just left of it */
function chipX(k, w) {
  const L = S.L, lo = S.docX, hi = S.docX + S.docW - w;
  let best = 0, bestCost = Infinity;
  for (const x0 of [k.x + k.w + 5, k.x - w - 5]) {
    const x = clamp(x0, lo, hi);
    let cost = Math.abs(x - x0) * 0.5;
    for (let i = lowerBound(L.toks, k.y - 0.5); i < L.toks.length && L.toks[i].y <= k.y + 0.5; i++) {
      const o = L.toks[i];
      if (o === k) { cost += Math.max(0, Math.min(x + w, o.x + o.w) - Math.max(x, o.x)) * 4; continue; }
      cost += Math.max(0, Math.min(x + w, o.x + o.w + 2) - Math.max(x, o.x - 2));
    }
    if (cost < bestCost - 0.5) { best = x; bestCost = cost; }
  }
  return best;
}

function threads(g, t) {
  const L = S.L, p = S.pal, s = S.sp;
  const tailX = S.bx - Math.cos(S.ang) * 24 * s, tailY = S.by - Math.sin(S.ang) * 24 * s;
  g.strokeStyle = p.cyan; g.lineWidth = 1;
  const sec = L.secs[S.secI], h = sec && L.toks[sec.t0];
  if (h) {   // the dragline back to where this section began
    g.globalAlpha = S.fade * 0.42;
    g.beginPath(); g.moveTo(tailX, tailY); g.lineTo(S.docX - 6, h.y + h.h * 0.5); g.stroke();
    g.fillStyle = p.pink; g.beginPath(); g.arc(S.docX - 6, h.y + h.h * 0.5, 2, 0, 7); g.fill();
  }
  for (const q of S.fth) {
    const k = L.toks[q.i], age = t - q.t;
    if (!k || age > 1.5) continue;
    g.globalAlpha = S.fade * 0.75 * (1 - age / 1.5);
    g.beginPath(); g.moveTo(tailX, tailY); g.lineTo(k.x + k.w * 0.5, k.y + k.h * 0.5); g.stroke();
  }
  if (S.swing) {
    const age = t - S.swing.t;
    if (age > 0.9) S.swing = null;
    else { g.globalAlpha = S.fade * (1 - age / 0.9); g.beginPath(); g.moveTo(S.swing.x, S.swing.y); g.lineTo(S.bx, S.by); g.stroke(); }
  }
  g.globalAlpha = S.fade;
}

function drawSpider(g, t) {
  const p = S.pal, s = S.sp, l1 = 47 * s, l2 = 58 * s;
  g.lineCap = 'round'; g.lineJoin = 'round';
  const dots = [];
  for (const l of S.legs) {
    const h = hip(l, s), f = legFoot(l, t, s), [kn, ft] = knee(h, f, l1, l2);
    g.strokeStyle = p.cyan; g.lineWidth = 1.6 * s; g.globalAlpha = S.fade;
    g.beginPath(); g.moveTo(h[0], h[1]); g.lineTo(kn[0], kn[1]); g.lineTo(ft[0], ft[1]); g.stroke();
    dots.push([kn[0], kn[1], 2.5 * s], [ft[0], ft[1], (2.2 + f[2] * 1.2) * s]);
  }
  g.fillStyle = p.pink;
  for (const d of dots) { g.beginPath(); g.arc(d[0], d[1], d[2], 0, 7); g.fill(); }
  g.save();
  g.translate(S.bx, S.by); g.rotate(S.ang);
  g.lineWidth = 1.7 * s; g.strokeStyle = p.cyan; g.fillStyle = p.body;
  rr(g, -26 * s, -6 * s, 30 * s, 12 * s, 4 * s); g.fill(); g.stroke();
  g.globalAlpha = S.fade * 0.6; g.beginPath(); g.moveTo(-22 * s, 0); g.lineTo(0, 0); g.stroke(); g.globalAlpha = S.fade;
  g.beginPath(); g.arc(10 * s, 0, 6 * s, 0, 7); g.fill(); g.stroke();
  g.fillStyle = p.pink;
  g.beginPath(); g.arc(13 * s, -2.2 * s, 1.3 * s, 0, 7); g.arc(13 * s, 2.2 * s, 1.3 * s, 0, 7); g.fill();
  g.restore();
}

/* ---------------------------------------------------------------- the controls */
let lastHud = '';
function hud() {
  const L = S.L;
  if (!L) return;
  const d = L.doc, ym = String(d.date || '').slice(0, 7);
  const st = !S.run ? `paused \u00b7 ${d.short} ${ym}` : S.live ? `reading ${d.short} ${ym}` : `browsing ${d.short} ${ym}`;
  const key = [d.short, S.figs, S.obsN, st, S.run, S.live, S.speed].join('|');
  if (key === lastHud) return;
  lastHud = key;
  $('crDoc').textContent = d.short; $('crFig').textContent = String(S.figs); $('crObs').textContent = String(S.obsN);
  $('crFigK').textContent = S.figs === 1 ? 'figure' : 'figures'; $('crObsK').textContent = S.obsN === 1 ? 'observation' : 'observations';
  $('crStatus').textContent = st;
  D.body.classList.toggle('cr-paused', !S.run || !S.live);
  const pb = $('crPause');
  pb.textContent = S.run ? 'Pause' : 'Play'; pb.setAttribute('aria-pressed', S.run ? 'false' : 'true');
  $('crLive').classList.toggle('is-on', S.run && S.live);
  for (const b of D.querySelectorAll('.cr-speed button')) b.setAttribute('aria-pressed', Number(b.dataset.s) === S.speed ? 'true' : 'false');
  const hasTab = L.tabs.length > 0;
  $('crJump').textContent = hasTab ? 'Jump to statements' : 'Jump to the findings';
}
function say(kick, text) {
  const el = $('crSay');
  el.textContent = '';
  const b = D.createElement('b'); b.textContent = kick;
  el.appendChild(b); el.appendChild(D.createTextNode(text));
  el.classList.add('is-on');
  S.sayT = nowS() + 6.5;
}
function jump() {
  const L = S.L;
  if (!L) return;
  let j = L.tabs.find((x) => x > S.step);
  if (j == null) j = L.tabs[0];
  if (j == null) { j = L.steps.findIndex((st, i) => i > S.step && st.k === 'o'); if (j < 0) j = L.steps.findIndex((st) => st.k === 'o'); }
  if (j == null || j < 0) return;
  S.step = j; S.dwell = 0.15; S.swing = { x: S.bx, y: S.by, t: nowS() }; S.live = true; S.run = true;
  const st = L.steps[j];
  if (st && st.k === 't') S.cur = st.i;
  hud();
}
function back10() {
  const L = S.L;
  if (!L) return;
  S.step = Math.max(0, S.step - Math.round((10 * S.speed) / 0.11));
  for (let s = S.step; s >= 0; s--) if (L.steps[s] && L.steps[s].k === 't') { S.cur = L.steps[s].i; break; }
  S.dwell = 0.1; S.live = true; S.swing = { x: S.bx, y: S.by, t: nowS() };
  hud();
}

/* Ask: what it has learned, searched here on the phone */
const STOP = new Set(['the', 'a', 'an', 'is', 'are', 'of', 'to', 'and', 'what', 'how', 'did', 'does', 'do', 'in', 'on', 'for', 'it', 'its', 'about', 'me', 'tell', 'with', 'was', 'there', 'any']);
const SYN = { rate: ['rates', 'yield', 'fed', 'treasury', 'fomc', 'funds', 'basis points'], rates: ['rate', 'yield', 'fed', 'treasury', 'fomc', 'funds'],
  fed: ['fomc', 'funds', 'rates', 'vote'], yield: ['treasury', 'curve', '10-year', 'rates'], curve: ['yield', '10-year', '2-year'],
  volatility: ['vxn', 'range', 'wide', 'points a day'], vol: ['volatility', 'vxn', 'range', 'wide'], vix: ['vxn', 'volatility'], range: ['wide', 'points', 'vxn'],
  bounce: ['higher', 'down day', 'closed higher'], nq: ['nq', 'nasdaq'], earnings: ['eps', 'earnings per share', 'revenue', 'margin'],
  margin: ['gross margin', 'operating margin'], cash: ['net cash', 'net debt', 'buybacks'], buyback: ['buybacks'], buybacks: ['buybacks'],
  nvda: ['nvidia'], msft: ['microsoft'], aapl: ['apple'], amzn: ['amazon'], googl: ['alphabet', 'google'], goog: ['alphabet'], meta: ['meta'],
  tsla: ['tesla'], avgo: ['broadcom'], monday: ['weekday'], friday: ['weekday'], weekday: ['widest weekday', 'quietest'] };
function search(q) {
  const mem = (S.data && S.data.memory) || [];
  const words = String(q || '').toLowerCase().split(/[^a-z0-9.%-]+/).filter((w) => w.length > 1 && !STOP.has(w));
  if (!words.length) return mem.slice(0, 8);
  const terms = new Map();
  for (const w of words) {
    terms.set(w, 3);
    if (w.endsWith('s') && w.length > 3) terms.set(w.slice(0, -1), 2);
    for (const x of SYN[w] || []) if (!terms.has(x)) terms.set(x, 1);
  }
  const out = [];
  for (const m of mem) {
    const txt = (m.t + ' ' + m.src + ' ' + (m.k || '')).toLowerCase();
    let sc = 0;
    terms.forEach((wt, x) => { if (txt.includes(x)) sc += wt; });
    if (sc > 0) out.push([sc, m]);
  }
  out.sort((a, b) => b[0] - a[0] || String(b[1].d).localeCompare(String(a[1].d)));
  return out.slice(0, 8).map((x) => x[1]);
}
const md = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ''); return m ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m[2] - 1] + ' ' + +m[3] : ''; };
function answer(q) {
  const ol = $('crAns'), list = search(q);
  ol.textContent = '';
  const old = $('crNone');
  if (old) old.remove();
  if (!list.length) {
    const p = D.createElement('p');
    p.className = 'cr-none'; p.id = 'crNone';
    p.textContent = 'Nothing it has read matches that yet. Every night it reads new filings, the Fed, Treasury yields and the NQ week.';
    ol.after(p);
    return;
  }
  for (const m of list) {
    const li = D.createElement('li'), b = D.createElement('b'), tm = D.createElement('time'), p = D.createElement('p');
    b.textContent = m.src || ''; tm.textContent = md(m.d); tm.dateTime = m.d || ''; p.textContent = m.t || '';
    li.append(b, tm, p);
    if (m.was && m.d === S.asofDay) { const sm = D.createElement('small'); sm.textContent = 'Adapted today. Before: ' + m.was; li.appendChild(sm); }
    ol.appendChild(li);
  }
}
function openAsk() {
  const j = S.data || {}, lr = j.learned || {};
  $('crLearned').textContent = `Learned ${lr.obs || 0} things from ${lr.docs || 0} documents since ${md(lr.since)}` +
    (lr.updated ? ` \u00b7 ${lr.updated} adapted tonight` : '') + ` \u00b7 last read ${md(String(j.asof || '').slice(0, 10))}`;
  $('crSheet').hidden = false;
  answer($('crQ').value);
  setTimeout(() => { try { $('crQ').focus({ preventScroll: true }); } catch (e) { /* old Safari */ } }, 60);
}
function closeAsk() { $('crSheet').hidden = true; $('crAsk').focus(); }

function wire() {
  $('crPause').addEventListener('click', () => { S.run = !S.run; if (S.run) S.live = true; hud(); });
  $('crBack').addEventListener('click', back10);
  $('crLive').addEventListener('click', () => { S.live = true; S.run = true; hud(); });
  $('crJump').addEventListener('click', jump);
  $('crAsk').addEventListener('click', openAsk);
  $('crClose').addEventListener('click', closeAsk);
  $('crSheet').addEventListener('click', (e) => { if (e.target === $('crSheet')) closeAsk(); });
  $('crForm').addEventListener('submit', (e) => { e.preventDefault(); answer($('crQ').value); });
  $('crQ').addEventListener('input', () => answer($('crQ').value));
  const chips = $('crChips');
  for (const w of ['rates', 'NVDA', 'volatility', 'bounce', 'margin', 'Fed', 'buybacks', 'yield curve']) {
    const b = D.createElement('button'); b.type = 'button'; b.textContent = w;
    b.addEventListener('click', () => { $('crQ').value = w; answer(w); });
    chips.appendChild(b);
  }
  for (const b of D.querySelectorAll('.cr-speed button')) {
    b.addEventListener('click', () => { S.speed = Number(b.dataset.s) || 1; store.set('scout.speed.v1', S.speed); hud(); });
  }
  D.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !$('crSheet').hidden) { closeAsk(); return; }
    if (e.target && /INPUT|BUTTON|A/.test(e.target.tagName)) return;
    if (e.key === ' ') { e.preventDefault(); S.run = !S.run; hud(); }
  });
  cv.addEventListener('pointerdown', (e) => {
    S.drag = { y: e.clientY, x: e.clientX, v: S.view, moved: false, ly: e.clientY, lt: nowS() };
    try { cv.setPointerCapture(e.pointerId); } catch (x) { /* fine */ }
  });
  cv.addEventListener('pointermove', (e) => {
    const d = S.drag;
    if (!d || !S.L) return;
    const dy = e.clientY - d.y;
    if (!d.moved && Math.abs(dy) > 7) { d.moved = true; S.live = false; hud(); }
    if (d.moved) {
      const minV = -S.top, maxV = Math.max(minV, S.L.H - (S.H - S.bot)), tt = nowS();
      S.view = clamp(d.v - dy, minV, maxV);
      S.vv = -(e.clientY - d.ly) / Math.max(0.016, tt - d.lt); d.ly = e.clientY; d.lt = tt;
    }
  });
  const up = (e) => {
    const d = S.drag;
    S.drag = null;
    if (d && !d.moved) tap(e.clientX, e.clientY);
  };
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', () => { S.drag = null; });
  let rz = 0;
  WIN.addEventListener('resize', () => {
    clearTimeout(rz);
    rz = setTimeout(() => { if (!S.L) return; const st = S.step, doc = S.L.doc; measure(); setDoc(doc, st); initLegs(); }, 160);
  });
  new MutationObserver(() => { S.pal = palette(); if (S.L) paint(S.L); }).observe(D.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
}
function tap(x, y) {
  const L = S.L;
  if (!L) return;
  const dy = y + S.view - S.slide;
  for (let i = lowerBound(L.toks, dy - 30), n = L.toks.length; i < n; i++) {
    const k = L.toks[i];
    if (k.y > dy + 4) break;
    if (x >= k.x - 6 && x <= k.x + k.w + 6 && dy >= k.y - 2 && dy <= k.y + k.h + 2 && k.k === 'n') {
      say('Figure', `${k.t.replace(/^[($]+|[),;:.]+$/g, '')} \u00b7 ${k.ctx || L.doc.short}`);
      return;
    }
  }
}

function probe() {
  try {
    const w = cv.width, h = cv.height, data = ctx.getImageData(0, 0, w, h).data;
    const bg = S.pal.bg || '#000';
    const m = /^#([0-9a-f]{6})$/i.exec(bg), n0 = m ? parseInt(m[1], 16) : 0;
    const br = (n0 >> 16) & 255, bgc = (n0 >> 8) & 255, bb = n0 & 255;
    let n = 0, lit = 0;
    for (let yy = 0; yy < 48; yy++) {
      for (let xx = 0; xx < 32; xx++) {
        const px = Math.floor(((xx + 0.5) / 32) * w), py = Math.floor(((yy + 0.5) / 48) * h), o = (py * w + px) * 4;
        n++;
        if (Math.abs(data[o] - br) + Math.abs(data[o + 1] - bgc) + Math.abs(data[o + 2] - bb) > 60) lit++;
      }
    }
    return { n, lit };
  } catch (e) { return { n: 0, lit: 0, error: String(e) }; }
}

/* ---------------------------------------------------------------- start */
async function start() {
  S.pal = palette();
  measure();
  wire();
  const sp = Number(store.get('scout.speed.v1', REDUCE ? 0.5 : 1));
  S.speed = [0.5, 1, 2, 4].includes(sp) ? sp : 1;
  let j = null;
  try {
    const r = await fetch('../../nq/hubs/crawler.json', { cache: 'no-cache' });
    if (r.ok) j = await r.json();
  } catch (e) { j = null; }
  if (!j || !Array.isArray(j.docs) || !j.docs.length) {
    const f = $('crFail');
    f.hidden = false; f.textContent = 'The scout has nothing to read yet. The nightly build gives it filings, the Fed, yields and the NQ week.';
    $('crStatus').textContent = 'waiting for tonight';
    HUB.error = 'no crawler.json';
    return;
  }
  S.data = j;
  S.asofDay = String(j.asof || '').slice(0, 10);
  for (const m of j.memory || []) S.mem[m.id] = m;
  const { q, at } = buildQueue(j.docs);
  S.queue = q; S.qi = 0;
  setDoc(q[0], at);
  const k = S.L.toks[S.cur] || S.L.toks[0];
  S.bx = k.x + 30; S.by = k.y + 60; S.ang = -1.2;
  initLegs();
  const loop = () => {
    const t = nowS();
    let dt = t - S.t;
    S.t = t;
    dt = clamp(dt, 0, 0.1);
    tick(t, dt);
    render(t);
    HUB.frames++;
    if (HUB.frames > 2) HUB.ready = true;
  };
  if (PERF && PERF.raf) PERF.raf(() => { loop(); }, { always: true });
  else { const f = () => { loop(); requestAnimationFrame(f); }; requestAnimationFrame(f); }
}
start().catch((e) => { HUB.error = String((e && e.message) || e); });
