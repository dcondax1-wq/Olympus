/* Hub 08 · Scout 2.0, THE HIVE (owner 12-19: "all focus deep within the web crawler, make it look cooler, maybe multiple pages /
 * different speeds / more types of spiders ... Push the spider quickly"; "how can I see multiple at once doing work?"; the TikTok: a
 * spider crawling an NVDA 10-Q, boxes on the figures in each spider's colour, a green bar on the row it extracts, Pause / 10 / 0.5x-4x / LIVE / Ask).
 * One canvas, a wall of pages (phone: 4 strips, tablet 2x2, PC 4 columns), each with its own spider working at the same time:
 *   SCOUT  (cyan line spider, medium) reads the SEC filings: pink boxes on figures, the green row bar, observations.
 *   JUMPER (small, fast, hops in arcs with a dragline) skims the Fed statement and marks what changed since the last one
 *          (added = green, removed = red strike; crawler.json p blocks carry "dw" from crawler_build.word_diff).
 *   WEAVER (big, slow, silver: owner 2026-12-19 no gold) works the tables (Treasury yields, the NQ week) and spins silk between related figures: a web grows.
 *   RUNNER (red, sprints) races the NQ lessons.
 * When a spider finishes its doc the page turns and it takes the next one nobody else holds (all 11 roam). Tap a page = FOCUS (the full
 * reading view with the HUD); Hive goes back. Each page is laid out once and painted to a bitmap; each frame draws the visible slice
 * clipped to its pane, then the live layer (boxes, fills, the web, trails, particles, the spider + its shadow). DPR cap 2, the loop
 * sleeps when hidden or under an intro film, Reduce Motion / effects off only calm it (half speed); ?still=1 = one still frame. Never an account file. */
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
let SEED = 0x9e3779b9;                                  // a seeded generator: the same sparks on every open
const rnd = () => { SEED = (Math.imul(SEED ^ (SEED >>> 15), 2246822507) + 0x6d2b79f5) >>> 0; return SEED / 4294967296; };
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: it just starts over */ } },
};
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
const PHONE = (() => { try { return matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 600; } catch (e) { return false; } })();
const held = () => D.documentElement.classList.contains('oly-intro-on');
const DW = { w: 0.085, h: 0.06, d: 0.15, n: 0.3, o: 1.9, sec: 0.35, row: 0.1 };          // seconds a step takes at 1x
/* the species, keyed by a doc's `spider` field (crawler.json; unknown -> scout; no field -> by what the doc is): look, gait, pace (x the
 * step time: < 1 = faster), colour token (--cr-<col> in crawler.css), what it reads, its group name on the silk pills */
const SPECIES = {
  scout: { name: 'Scout', col: 'cyan', scale: 1, pace: 1, gait: 'walk', kk: 70, legT: 1, lp: 1, reads: 'company filings', grp: 'earnings' },
  jumper: { name: 'Jumper', col: 'jump', scale: 0.62, pace: 0.55, gait: 'hop', kk: 90, legT: 0.7, lp: 0.62, reads: 'the Fed statement', grp: 'Fed' },
  weaver: { name: 'Weaver', col: 'gold', scale: 1.18, pace: 1.75, gait: 'walk', kk: 22, legT: 1.7, lp: 1.08, reads: 'yield tables', grp: 'yields' },
  runner: { name: 'Runner', col: 'violet', scale: 0.78, pace: 0.42, gait: 'walk', kk: 190, legT: 0.55, lp: 1.15, reads: 'the NQ week', grp: 'NQ' },
  hunter: { name: 'Hunter', col: 'hunter', scale: 0.86, pace: 0.6, gait: 'stalk', kk: 160, legT: 0.6, lp: 0.95, reads: 'jobs and inflation', grp: 'jobs/CPI' },
  diver: { name: 'Diver', col: 'diver', scale: 0.92, pace: 0.8, gait: 'dive', kk: 80, legT: 0.9, lp: 0.9, reads: 'earnings releases', grp: 'earnings' },
  sentinel: { name: 'Sentinel', col: 'sentinel', scale: 1.05, pace: 1.5, gait: 'look', kk: 26, legT: 1.4, lp: 1.05, reads: 'Fed speeches', grp: 'Fed' },
  courier: { name: 'Courier', col: 'courier', scale: 0.74, pace: 0.45, gait: 'dash', kk: 120, legT: 0.5, lp: 0.9, reads: 'Treasury auctions', grp: 'yields' },
};
const KINDS = Object.keys(SPECIES);
function spOfDoc(d) {
  if (!d) return 'scout';
  if (d.spider != null) return SPECIES[d.spider] ? d.spider : 'scout';
  return d.id === 'fomc' ? 'jumper' : d.id === 'ust' ? 'weaver' : d.id === 'nq-week' ? 'runner' : 'scout';
}
const MAXP = 8;                                          // pages on the wall at most (PC 4x2; phone / tablet: walls of 4, swiped)
const cv = $('crawl'), ctx = cv.getContext('2d');
const mc = D.createElement('canvas').getContext('2d');
const S = {
  data: null, docs: [], R: [], focus: -1, speed: 1, run: true, still: false, t: nowS(), saveT: 0, hudT: 0, pal: {}, W: 0, H: 0, dpr: 1,
  fs: 1, sp: 1, top: 120, bot: 220, fly: [], mem: {}, asofDay: '', sayT: 0, wall: 0, wallX: 0, walls: 1, per: 4, gap: 10, side: 10, grid: null, ptr: null,
  catches: [], caught: new Set(), catchFx: null, tl: null, rec: null, recT: 0, filed: 0,
};
const HUB = WIN.HUB = { ready: false, frames: 0, error: '', read: { figures: 0, obs: 0, docs: 0, changes: 0, threads: 0 }, probe, mode: 'hive', spiders: 0 };

function palette() {
  const cs = getComputedStyle(D.body), v = (k) => cs.getPropertyValue('--cr-' + k).trim();
  const p = {};
  for (const k of ['bg', 'card', 'ink', 'head', 'dim', 'rule', 'mark', 'pink', 'pinkfill', 'pinkink', 'blue', 'cyan', 'body', 'green', 'greenink',
    'teal', 'jump', 'gold', 'violet', 'red', 'redfill', 'shadow', 'silk', 'hunter', 'diver', 'sentinel', 'courier']) p[k] = v(k) || '#888';
  return p;
}

/* ---------------------------------------------------------------- geometry: the wall (hive) or one page (focus) */
function measure() {
  const W = Math.max(280, WIN.innerWidth), H = Math.max(400, WIN.innerHeight);
  S.W = W; S.H = H;
  S.dpr = Math.min(WIN.devicePixelRatio || 1, PHONE ? 3 : 2);      // owner 12-19 PM "the best quality you can get": an iPhone's own 3x
  cv.width = Math.round(W * S.dpr); cv.height = Math.round(H * S.dpr);
  S.fs = clamp(W / 402, 1, 1.25); S.sp = clamp(W / 402, 0.9, 1.3);
  const top = D.querySelector('.hub-top').getBoundingClientRect().bottom;
  const hud = $('crHud'), first = [...hud.children].find((e) => e.offsetParent !== null && e.getBoundingClientRect().height > 0);
  const hudTop = first ? first.getBoundingClientRect().top : H + 6;   // no HUD (the poster): the wall takes the screen
  S.top = top + 6; S.bot = H - hudTop + 14;
  S.hiveTop = top + 2; S.hiveBot = H - hudTop + 8;
}
/* the wall: PC 4 columns (4x2 with more than 4 pages), tablet 2x2, phone 4 strips; phone / tablet show 4 pages per wall and swipe between walls */
function wallShape() {
  const np = S.R.length || 1;
  if (S.W >= 1100) return { cols: 4, rows: Math.ceil(Math.min(np, MAXP) / 4), per: MAXP };
  if (S.W >= 640) return { cols: 2, rows: Math.ceil(Math.min(np, 4) / 2), per: 4 };
  return { cols: 1, rows: Math.min(np, 4), per: 4 };
}
function hiveCols() { return wallShape().cols; }
function geomHive(R) {
  const sh = wallShape(), cols = sh.cols, rows = sh.rows, gap = S.W >= 640 ? 12 : 10, side = S.W >= 640 ? 16 : 10;
  S.walls = Math.max(1, Math.ceil(S.R.length / sh.per)); S.per = sh.per; S.gap = gap; S.side = side;
  const y0 = S.hiveTop + 4, hAll = Math.max(rows * 90, S.H - y0 - S.hiveBot);
  const w = (S.W - side * 2 - gap * (cols - 1)) / cols, h = (hAll - gap * (rows - 1)) / rows;
  const j = R.i % sh.per, c = j % cols, r = Math.floor(j / cols);
  R.wall = Math.floor(R.i / sh.per);
  R.pane = { x: side + c * (w + gap), y: y0 + r * (h + gap), w, h };
  S.grid = { cols, rows, x0: side, y0, w, h, gap };
  R.fs = clamp(w / 402, 0.84, 1.3);
  R.titleH = Math.round(22 * R.fs);
  const pad = Math.round(10 * R.fs);
  R.docX = pad; R.docW = w - pad * 2; R.top = R.titleH + 6; R.bot = 4;
  R.s = R.spec.scale * clamp(w / 402, 0.8, 1.15) * (h < 260 ? 0.46 : 0.6);
  R.framed = true;
}
function geomFocus(R) {
  R.pane = { x: 0, y: 0, w: S.W, h: S.H };
  R.fs = S.fs; R.docW = Math.min(S.W - 28, 720); R.docX = Math.round((S.W - R.docW) / 2);
  R.top = S.top; R.bot = S.bot; R.titleH = 0;
  R.s = R.spec.scale * S.sp;
  R.framed = false;
}

/* ---------------------------------------------------------------- layout: blocks -> tokens (reading order) + steps */
function layout(doc, R) {
  const fs = R.fs, X = R.docX, Wd = R.docW;
  const F = { title: `700 ${13 * fs}px ${SANS}`, sub: `400 ${9.5 * fs}px ${SANS}`, h: `700 ${11 * fs}px ${SANS}`, p: `400 ${10.5 * fs}px ${SANS}`,
    u: `italic 400 ${9.5 * fs}px ${SANS}`, th: `600 ${9 * fs}px ${SANS}`, td: `400 ${10 * fs}px ${SANS}`, mk: `700 ${8 * fs}px ${MONO}`,
    lab: `800 ${(R.framed ? 12 : 16) * fs}px ${SANS}`, chip: `700 ${8.5 * fs}px ${MONO}` };
  const LH = { title: 17 * fs, sub: 13 * fs, h: 15 * fs, p: 15 * fs, u: 13 * fs, th: 12 * fs, td: 15 * fs };
  const L = { doc, toks: [], steps: [], rules: [], marks: [], secs: [], tabs: [], H: 0, F, diff: false };
  let y = 4, bi = -1;
  const tok = (t, role, k, x, yy, w, h, f, extra) => {
    const i = L.toks.length;
    L.toks.push(Object.assign({ t, role, k, x, y: yy, w, h, f, bl: yy + h * 0.74, read: -99, done: false, touch: -99, fill: false, bi,
      box: k === 'w' && hash(doc.id + '/' + i) < 0.45, c: hash(i + ':' + doc.id) < 0.58 ? 'pink' : 'blue' }, extra || {}));
    L.steps.push({ k: 't', i });
    return i;
  };
  const kindOf = (w, base) => (NUM.test(w) ? 'n' : MONTH.test(w) ? 'd' : base);
  /* items: [{w, ad, rm, grp}] -> lines of tokens */
  const wrapItems = (items, role, base, x, maxW, f, h, align) => {
    mc.font = f;
    const sp = mc.measureText(' ').width;
    let line = [], lw = 0;
    const flush = () => {
      if (!line.length) return;
      let cx = align === 'right' ? x + maxW - lw : x;
      for (const [it, ww] of line) {
        const ex = it.rm ? { rm: 1, grp: it.grp } : it.ad ? { ad: 1, grp: it.grp } : null;
        tok(it.w, it.rm ? 'rm' : role, it.rm ? 'r' : kindOf(it.w, base), cx, y, ww, h, f, ex);
        cx += ww + sp;
      }
      y += h; line = []; lw = 0;
    };
    for (const it of items) {
      const ww = mc.measureText(it.w).width;
      if (line.length && lw + sp + ww > maxW) flush();
      lw += (line.length ? sp : 0) + ww; line.push([it, ww]);
    }
    flush();
  };
  const wrap = (text, role, base, x, maxW, f, h, align) =>
    wrapItems(String(text || '').split(/\s+/).filter(Boolean).map((w) => ({ w })), role, base, x, maxW, f, h, align);
  const diffItems = (text, dw) => {
    const words = String(text || '').split(/\s+/).filter(Boolean), add = new Set(dw.a || []), rm = new Map();
    for (const [i, s] of dw.r || []) rm.set(i, (rm.get(i) || []).concat(String(s).split(/\s+/).filter(Boolean)));
    const out = [];
    let prevAd = false;
    for (let i = 0; i <= words.length; i++) {
      const gone = rm.get(i);
      if (gone) gone.forEach((w, j) => out.push({ w, rm: 1, grp: j === 0 }));
      if (i === words.length) break;
      const ad = add.has(i);
      out.push({ w: words[i], ad, grp: ad && !prevAd });
      prevAd = ad;
    }
    return out;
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
    const ti = L.tabs.length;
    for (const r of rows) {
      const ry = y, lab = String(r[0] || '');
      L.steps.push({ k: 'row', y: ry, h: LH.td });
      mc.font = F.td;
      const lw = mc.measureText(lab).width;
      const lf = lw > c1 - 8 ? `400 ${Math.max(7.5, (10 * fs * (c1 - 8)) / lw).toFixed(2)}px ${SANS}` : F.td;
      wrap(lab, 'ink', 'w', X, 9999, lf, LH.td);
      for (let c = 1; c < n; c++) {
        let txt = String(r[c] == null ? '' : r[c]);
        if (!txt) continue;
        mc.font = F.td;
        let w = mc.measureText(txt).width;
        if (w > cw - 3 && !NUM.test(txt)) { while (txt.length > 3 && mc.measureText(txt + '.').width > cw - 3) txt = txt.slice(0, -1); txt += '.'; w = mc.measureText(txt).width; }
        const right = X + c1 + c * cw - 2;
        tok(txt, 'ink', NUM.test(txt) ? 'n' : 'w', right - w, ry, w, LH.td, F.td, { ctx: lab + ' \u00b7 ' + String(cols[c] || ''), cell: 1, col: c, tab: ti });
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
      y += 2 * fs;
      if (b.dw && (b.dw.a || b.dw.r)) { L.diff = true; wrapItems(diffItems(b.x, b.dw), 'ink', 'w', X, Wd, F.p, LH.p); } else wrap(b.x, 'ink', 'w', X, Wd, F.p, LH.p);
      y += 6 * fs;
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

function paint(L, R) {
  const p = S.pal, W = R.pane.w;
  let d = S.dpr;
  const cap = S.focus >= 0 ? 15e6 : 7e6;
  while (W * d * L.H * d > cap && d > 1) d -= 0.25;
  const c = D.createElement('canvas');
  c.width = Math.ceil(W * d); c.height = Math.ceil(L.H * d);
  const g = c.getContext('2d');
  g.scale(d, d);
  g.fillStyle = p.rule;
  for (const r of L.rules) { g.globalAlpha = r.a; g.fillRect(r.x, r.y, r.w, Math.max(1 / d, 0.6)); }
  g.globalAlpha = 1;
  g.font = L.F.mk; g.lineWidth = 1; g.strokeStyle = p.mark; g.fillStyle = p.mark;
  for (const m of L.marks) {
    const t = String(m.n), w = g.measureText(t).width + 6 * R.fs;
    g.strokeRect(m.x + 0.5, m.y + 0.5, w, 11 * R.fs); g.fillText(t, m.x + 3 * R.fs, m.y + 8.6 * R.fs);
  }
  let f = '';
  for (const t of L.toks) {
    if (t.f !== f) { g.font = t.f; f = t.f; }
    if (t.rm) {                                           // removed since the last statement: faint red, struck through
      g.globalAlpha = 0.5; g.fillStyle = p.red; g.fillText(t.t, t.x, t.bl);
      g.fillRect(t.x, t.y + t.h * 0.5, t.w, 1); g.globalAlpha = 1;
      continue;
    }
    g.fillStyle = p[t.role] || p.ink;
    g.fillText(t.t, t.x, t.bl);
  }
  L.bmp = c; L.bd = d;
}

/* ---------------------------------------------------------------- the library: who reads what, resume where each stopped */
function seenSet() { return new Set(store.get('scout.seen.v1', [])); }
function markSeen(doc) {
  const s = store.get('scout.seen.v1', []), k = doc.id + ':' + doc.hash;
  if (!s.includes(k)) { s.push(k); store.set('scout.seen.v1', s.slice(-200)); }
}
function taken(doc, R) { return S.R.some((o) => o !== R && o.doc && o.doc.id === doc.id); }
/* the next doc for a page: one nobody holds, unread on this device first, a species the wall is missing next, then in order after its last */
function nextDoc(R) {
  const seen = seenSet(), n = S.docs.length, i0 = R.doc ? S.docs.findIndex((d) => d.id === R.doc.id) : -1;
  const onWall = new Set(S.R.filter((o) => o !== R && o.doc && o.wall === R.wall).map((o) => o.sp));
  let best = null, bs = -1e9;
  for (let k = 1; k <= n; k++) {
    const d = S.docs[(i0 + k + n) % n];
    if (taken(d, R) || (R.doc && d.id === R.doc.id && n > 1)) continue;
    const sc = (seen.has(d.id + ':' + d.hash) ? 0 : 4) + (onWall.has(spOfDoc(d)) ? 0 : 2) - k * 0.01;
    if (sc > bs) { bs = sc; best = d; }
  }
  return best || R.doc || S.docs[0];
}
/* the opening wall: as many species as the docs allow, then the rest in order */
function firstDocs(np) {
  const by = {}, out = [];
  for (const d of S.docs) (by[spOfDoc(d)] = by[spOfDoc(d)] || []).push(d);
  const order = ['scout', 'jumper', 'weaver', 'runner', 'hunter', 'diver', 'sentinel', 'courier'].filter((k) => by[k]);
  for (let r = 0; out.length < np && r < S.docs.length; r++) for (const k of order) if (by[k][r] && out.length < np) out.push(by[k][r]);
  return out;
}

function mkReader(i) {
  return { sp: 'scout', spec: SPECIES.scout, i, wall: 0, pane: { x: 0, y: 0, w: 400, h: 400 }, L: null, doc: null, step: 0, dwell: 0.5, cur: 0, hopTok: 0, figs: 0,
    obsN: 0, chg: 0, thr: 0, pops: [], chips: [], fth: [], row: null, secI: 0, secAt: -9, swing: null, view: 0, vv: 0, drag: null, slide: 0,
    fade: 1, swap: null, live: true, bx: 0, by: 0, bvx: 0, bvy: 0, ang: -1.2, legs: [], hop: null, anchors: [], trail: [], trailT: 0,
    parts: [], web: [], caught: [], docs: 0, readT: 0, fresh: false, docT: 0, stalk: null, look: null, nextLook: 0 };
}

function setDoc(R, doc, at) {
  const sp = spOfDoc(doc), was = R.sp;
  R.sp = sp; R.spec = SPECIES[sp];
  if (R.pane && R.framed) R.s = R.spec.scale * clamp(R.pane.w / 402, 0.8, 1.15) * (R.pane.h < 260 ? 0.46 : 0.6);
  else if (!R.framed && R.pane.w) R.s = R.spec.scale * S.sp;
  const L = layout(doc, R);
  if (visibleWall(R)) paint(L, R);                      // off-screen walls paint when they come into view (phone memory)
  Object.assign(R, { L, doc, step: 0, dwell: 0.5, cur: 0, hopTok: 0, figs: 0, obsN: 0, chg: 0, thr: 0, pops: [], chips: [], fth: [], row: null,
    secI: 0, secAt: nowS(), live: true, web: [], caught: [], parts: [], trail: [], anchors: [], readT: 0, fresh: !(at > 0), docT: nowS() });
  if (at > 0) {
    const n = Math.min(at, L.steps.length - 1), t = nowS() - 99;
    for (let s = 0; s < n; s++) enter(R, L.steps[s], t, true);
    R.step = n; R.row = null; R.pops = []; R.secAt = -9;
  }
  const k = L.toks[R.cur] || L.toks[0];
  R.view = clamp(k.y - focusY(R), -R.top, Math.max(-R.top, L.H - (R.pane.h - R.bot)));
  if (was !== sp && R.legs.length) initLegs(R);
}
function visibleWall(R) { return S.focus >= 0 ? S.focus === R.i : Math.abs(R.wall - S.wallX) < 1.02 || R.wall === S.wall; }

function focusY(R) { return (R.pane.h - R.top - R.bot) * 0.42 + R.top; }

/* ---------------------------------------------------------------- reading */
function burst(R, x, y, col, n, sp) {
  if (S.still) return;
  for (let j = 0; j < n; j++) {
    const a = rnd() * Math.PI * 2, v = (30 + rnd() * 70) * (sp || 1);
    R.parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 20, t0: nowS(), life: 0.45 + rnd() * 0.35, col });
  }
  if (R.parts.length > 140) R.parts.splice(0, R.parts.length - 140);
}
function weave(R, i, t) {
  const L = R.L, k = L.toks[i], links = [];
  if (k.cell) {
    for (let j = R.caught.length - 1; j >= 0; j--) { const o = L.toks[R.caught[j]]; if (o.y === k.y) { links.push(R.caught[j]); break; } }     // along the row
    for (let j = R.caught.length - 1; j >= 0; j--) { const o = L.toks[R.caught[j]]; if (o.cell && o.tab === k.tab && o.col === k.col && o.y < k.y) { links.push(R.caught[j]); break; } }   // up the column
  } else if (R.caught.length) links.push(R.caught[R.caught.length - 1]);
  if (R.sp !== 'weaver' && links.length) links.length = 1;
  for (const j of links) { R.web.push({ a: j, b: i, t, w: R.sp === 'weaver' ? 1 : 0.45 }); R.thr++; if (!S.quiet) HUB.read.threads++; }
  if (R.web.length > 220) R.web.splice(0, R.web.length - 220);
  R.caught.push(i);
}
function enter(R, st, t, quiet) {
  const L = R.L, pace = R.spec.pace;
  S.quiet = !!quiet;
  if (st.k === 't') {
    const k = L.toks[st.i];
    R.cur = st.i;
    if (R.row && k.y !== R.row.y) R.row = null;        // the green bar leaves with its row
    const first = !k.done;
    k.done = true; k.read = t;
    if (R.row && k.y === R.row.y) { R.row.x0 = R.row.x0 == null ? k.x - 4 : Math.min(R.row.x0, k.x - 4); R.row.x1 = Math.max(R.row.x1 || 0, k.x + k.w + 4); }
    const hopNow = R.spec.gait !== 'hop' || k.k === 'n' || k.ad || k.rm || (st.i - R.hopTok) > 5 || L.toks[R.hopTok].y !== k.y;
    if (hopNow) R.hopTok = st.i;
    if (k.ad || k.rm) {
      if (first && k.grp) { R.chg++; if (!quiet) HUB.read.changes++; }
      if (!quiet) burst(R, k.x + k.w / 2, k.y + k.h / 2, k.rm ? S.pal.red : S.pal.green, 5, R.s * 1.4);
      return DW.n * 0.8 * pace;
    }
    if (k.k === 'n') {
      if (first) {
        R.figs++;
        if (!quiet) { HUB.read.figures++; burst(R, k.x + k.w / 2, k.y + k.h / 2, S.pal[R.spec.col], 7, R.s * 1.6); colonyMark(R, st.i, '', false); }
        weave(R, st.i, t);
      }
      R.fth.push({ i: st.i, t }); if (R.fth.length > 3) R.fth.shift();
    }
    const base = DW[k.k] || DW.w;
    return (R.spec.gait === 'hop' && k.k === 'w' ? base * 0.4 : base) * pace;
  }
  if (st.k === 'row') { R.row = { y: st.y, h: st.h, x0: null, x1: null, t }; return DW.row * pace; }
  if (st.k === 'sec') { R.secI = st.si; R.secAt = t; R.row = null; return DW.sec * pace; }
  if (st.k === 'o') {
    const a = L.toks[st.a];
    a.fill = true;
    if (!st.done) { st.done = true; R.obsN++; if (!quiet) HUB.read.obs++; R.chips.push({ a: st.a, l: st.o.l }); }
    if (quiet) return 0;
    R.pops.push({ a: st.a, l: st.o.l, t });
    burst(R, a.x + a.w / 2, a.y + a.h / 2, S.pal.pink, 14, R.s * 2);
    if (colonyOn() && R.wall === S.wall && !S.still) colonyMark(R, st.a, st.o.id || '', true);   // a bead: the colony carries it in
    else { if (st.o.id) VAULT.got.add(st.o.id); recAdd(R.sp, 'facts', 1); if (S.tl) S.tl.facts++; flyToken(R, a); }
    if (S.focus === R.i) {
      const m = S.mem[st.o.id], adapted = m && m.was && m.d === S.asofDay;
      say(adapted ? 'Adapted today' : 'Observation ' + R.obsN, st.o.x + (adapted ? ' Before: ' + m.was : ''));
    }
    return DW.o * (0.5 + 0.5 * pace);
  }
  return 0;
}

function finishDoc(R, t) {
  if (R.swap || !R.L) return;
  markSeen(R.L.doc); HUB.read.docs++; R.docs++;
  recAdd(R.sp, 'pages', 1);
  if (R.fresh && R.readT > 1) recFast(R.sp, R.readT);
  if (S.tl) S.tl.pages++;
  R.swap = { t0: t, out: true };
}

function tick(R, t, dt) {
  const L = R.L;
  if (!L) return;
  if (R.swap) {
    const p = (t - R.swap.t0) / 0.7;
    if (R.swap.out) {
      R.fade = clamp(1 - p * 0.9, 0, 1); R.slide = clamp(p, 0, 1);
      if (p >= 1) {
        const sy = R.by - R.view;
        setDoc(R, nextDoc(R), 0);
        R.by = sy + R.view; R.swing = { x: R.bx, y: R.by - 200 * R.s, t };
        R.swap = { t0: t, out: false };
        if (S.focus === R.i) hud(true);
      }
    } else {
      R.fade = clamp(p, 0, 1); R.slide = -(1 - clamp(p, 0, 1));
      if (p >= 1) { R.swap = null; R.fade = 1; R.slide = 0; }
    }
  } else if (S.run) {
    R.dwell -= dt * S.speed; R.readT += dt * S.speed;
    let guard = 0;
    while (R.dwell <= 0 && guard++ < 60) {
      if (R.step >= L.steps.length) { finishDoc(R, t); break; }
      R.dwell += enter(R, L.steps[R.step++], t);
    }
  }
  follow(R, dt);
  spider(R, t, dt);
  for (const q of R.parts) { q.x += q.vx * dt; q.y += q.vy * dt; q.vy += 120 * dt; q.vx *= 0.96; }
  R.parts = R.parts.filter((q) => t - q.t0 < q.life);
  if (t - R.trailT > 0.033) { R.trailT = t; R.trail.push([R.bx, R.by]); if (R.trail.length > 18) R.trail.shift(); }
}

function follow(R, dt) {
  const L = R.L, k = L.toks[R.cur] || L.toks[0];
  const minV = -R.top, maxV = Math.max(minV, L.H - (R.pane.h - R.bot));
  if (R.drag) return;
  if (R.live) R.view += (clamp(k.y - focusY(R), minV, maxV) - R.view) * (1 - Math.exp(-dt * 3.2));
  else { R.view = clamp(R.view + R.vv * dt, minV, maxV); R.vv *= Math.exp(-dt * 3.5); }
}

/* ---------------------------------------------------------------- the spiders: body spring (or arc hops), 8 legs, alternating gait, IK */
const LEGS = [[8, -4, -0.62, 88], [3, -5, -1.34, 98], [-2, -5, -1.98, 95], [-7, -4, -2.55, 88]];   // long legs, like the clip
function initLegs(R) {
  R.legs = [];
  for (const side of [1, -1]) {
    LEGS.forEach(([hx, hy, ra, rr], j) => R.legs.push({ hx, hy: hy * side, ra: ra * side, rr: rr * R.spec.lp, g: (j + (side > 0 ? 0 : 1)) % 2, fx: R.bx, fy: R.by, sw: null }));
  }
  for (const l of R.legs) { const r = rest(R, l, 1); l.fx = r[0]; l.fy = r[1]; }
}
function rest(R, l, tuck) {
  const s = R.s, c = Math.cos(R.ang), n = Math.sin(R.ang), lx = Math.cos(l.ra) * l.rr * s * tuck, ly = Math.sin(l.ra) * l.rr * s * tuck;
  return [R.bx + lx * c - ly * n, R.by + lx * n + ly * c];
}
function hip(R, l) {
  const s = R.s, c = Math.cos(R.ang), n = Math.sin(R.ang);
  return [R.bx + (l.hx * c - l.hy * n) * s, R.by + (l.hx * n + l.hy * c) * s];
}
function nearTok(L, x, y, r) {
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
function spider(R, t, dt) {
  const L = R.L, sp = R.spec, s = R.s;
  const k = L.toks[sp.gait === 'hop' ? R.hopTok : R.cur] || L.toks[0];
  const px = k.x + k.w * 0.5, py = k.y + k.h * 0.55;
  let tx = px - 12 * s, ty = py + 28 * s;
  const sq = clamp(Math.sqrt(S.speed), 0.75, 2.8);
  if (sp.gait === 'stalk') {            // the Hunter: stop, fix on the next figure, rush it (the target only moves every few tenths)
    if (!R.stalk || t > R.stalk.next) R.stalk = { x: tx, y: ty, next: t + (0.25 + rnd() * 0.45) / sq };
    tx = R.stalk.x; ty = R.stalk.y;
  } else if (sp.gait === 'look') {      // the Sentinel: slow, and every few seconds it stops and looks around
    if (!R.look && t > R.nextLook) { R.look = { t0: t, d: 1.1 / sq, x: R.bx, y: R.by }; R.nextLook = t + (3 + rnd() * 3) / sq; }
    if (R.look) { if (t - R.look.t0 > R.look.d) { R.look = null; R.lookA = 0; } else { tx = R.look.x; ty = R.look.y; R.lookA = Math.sin((t - R.look.t0) * 7 * sq) * 0.55 * Math.sin(Math.PI * (t - R.look.t0) / R.look.d); } }
  } else if (sp.gait === 'dash' && !R.hop) {   // the Courier: fast straight runs, no swing, no overshoot
    const dx = tx - R.bx, dy = ty - R.by, dd = Math.hypot(dx, dy), v = 760 * Math.max(0.6, s) * sq;
    if (dd > 0.5) {
      const st = Math.min(dd, v * dt);
      R.bvx = (dx / dd) * st / Math.max(dt, 0.001); R.bvy = (dy / dd) * st / Math.max(dt, 0.001);
      R.bx += (dx / dd) * st; R.by += (dy / dd) * st;
    } else { R.bvx = 0; R.bvy = 0; }
  }
  const diveNow = sp.gait === 'dive' && !R.hop && Math.hypot(tx - R.bx, ty - R.by) > 46 * s;
  if (sp.gait === 'hop' || diveNow || (sp.gait === 'dive' && R.hop)) {
    if (!R.hop) {
      const dd = Math.hypot(tx - R.bx, ty - R.by);
      if (dd > 9 * s) {
        const d = clamp(0.16 + dd / 1400, 0.18, 0.5) / clamp(Math.sqrt(S.speed), 0.75, 2) * (diveNow ? 1.7 : 1);
        R.hop = { x0: R.bx, y0: R.by, x1: tx, y1: ty, t0: t, d, h: Math.min(18 + dd * 0.35, 110) * clamp(s * 2, 0.6, 1.4), dive: diveNow,
          top: Math.min(R.by, ty) - 70 * Math.max(0.6, s) };
        R.anchors.push({ x: R.bx, y: R.by, t }); if (R.anchors.length > 5) R.anchors.shift();
      }
    }
    if (R.hop) {
      const u = clamp((t - R.hop.t0) / R.hop.d, 0, 1), e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
      let nx = R.hop.x0 + (R.hop.x1 - R.hop.x0) * e, ny = R.hop.y0 + (R.hop.y1 - R.hop.y0) * e - Math.sin(Math.PI * u) * R.hop.h;
      if (R.hop.dive) {                 // the Diver: up its thread, across, then a drop straight down onto the figure
        const H = R.hop;
        if (u < 0.45) { const k = u / 0.45, kk = k * k * (3 - 2 * k); nx = H.x0 + (H.x1 - H.x0) * kk; ny = H.y0 + (H.top - H.y0) * Math.sin(kk * Math.PI / 2); }
        else { const k = (u - 0.45) / 0.55, b = k < 0.8 ? (k / 0.8) * (k / 0.8) : 1 - Math.sin((k - 0.8) / 0.2 * Math.PI) * 0.06; nx = H.x1; ny = H.top + (H.y1 - H.top) * b; }
      }
      const want = R.hop.dive ? (Math.hypot(nx - R.bx, ny - R.by) > 0.2 ? Math.atan2(ny - R.by, nx - R.bx) : R.ang) : Math.atan2(R.hop.y1 - R.hop.y0, R.hop.x1 - R.hop.x0);
      R.bvx = (nx - R.bx) / Math.max(dt, 0.001); R.bvy = (ny - R.by) / Math.max(dt, 0.001);
      R.bx = nx; R.by = ny;
      let da = want - R.ang; while (da > Math.PI) da -= 2 * Math.PI; while (da < -Math.PI) da += 2 * Math.PI;
      R.ang += da * (1 - Math.exp(-dt * 10));
      for (const l of R.legs) { const r = rest(R, l, 0.55); l.fx = r[0]; l.fy = r[1]; l.sw = null; }
      if (u >= 1) {
        R.hop = null; R.bvx = 0; R.bvy = 0;
        for (const l of R.legs) { const r = rest(R, l, 1); const sn = nearTok(L, r[0], r[1], 10 * s); l.fx = sn ? sn[1] : r[0]; l.fy = sn ? sn[2] : r[1]; }
        burst(R, R.bx, R.by + 4 * s, S.pal.silk, 4, R.s);
      }
      return;
    }
  } else if (sp.gait !== 'dash') {
    const kk = sp.kk * (0.6 + 0.4 * Math.min(S.speed, 4)), dd = 2 * Math.sqrt(kk);
    const far = Math.hypot(tx - R.bx, ty - R.by);
    if (far > R.pane.h * 0.7 && !R.swing) R.swing = { x: R.bx, y: R.by, t };
    R.bvx += ((tx - R.bx) * kk - R.bvx * dd) * dt; R.bvy += ((ty - R.by) * kk - R.bvy * dd) * dt;
    const v = Math.hypot(R.bvx, R.bvy), vmax = 1600;
    if (v > vmax) { R.bvx *= vmax / v; R.bvy *= vmax / v; }
    R.bx += R.bvx * dt; R.by += R.bvy * dt;
  }
  if (!S.run) R.by += Math.sin(t * 2.2) * 0.04;
  const want = Math.atan2(py - R.by, px - R.bx);
  let da = want - R.ang;
  while (da > Math.PI) da -= 2 * Math.PI;
  while (da < -Math.PI) da += 2 * Math.PI;
  if (Math.hypot(px - R.bx, py - R.by) > 6) R.ang += da * (1 - Math.exp(-dt * 6));
  const reach = (47 + 58) * s * sp.lp, stepD = 29 * s * sp.lp, dur = (0.15 * sp.legT) / clamp(Math.sqrt(S.speed), 0.75, 2);
  const busy = [0, 0];
  for (const l of R.legs) if (l.sw) busy[l.g]++;
  for (const l of R.legs) {
    if (l.sw) {
      const u = (t - l.sw.t0) / l.sw.d;
      if (u >= 1) {
        l.fx = l.sw.x1; l.fy = l.sw.y1; l.sw = null;
        const hit = nearTok(L, l.fx, l.fy, 4);
        if (hit) hit[0].touch = t;
      }
      continue;
    }
    const r = rest(R, l, 1), h = hip(R, l);
    const off = Math.hypot(l.fx - r[0], l.fy - r[1]), str = Math.hypot(l.fx - h[0], l.fy - h[1]);
    if ((off > stepD && !busy[1 - l.g]) || str > reach * 1.05) {
      let x1 = r[0] + R.bvx * 0.09, y1 = r[1] + R.bvy * 0.09;
      const snap = nearTok(L, x1, y1, 12 * s);
      if (snap) { x1 = snap[1]; y1 = snap[2]; }
      if (str > reach * 2.2) { l.fx = x1; l.fy = y1; continue; }
      l.sw = { x0: l.fx, y0: l.fy, x1, y1, t0: t, d: dur };
      busy[l.g]++;
    }
  }
}
function legFoot(R, l, t) {
  const s = R.s;
  if (!l.sw) return [l.fx, l.fy, 0];
  const u = clamp((t - l.sw.t0) / l.sw.d, 0, 1), e = u * u * (3 - 2 * u), lift = Math.sin(Math.PI * u);
  const ox = Math.cos(R.ang + Math.sign(l.hy) * Math.PI / 2) * 5 * s * lift, oy = Math.sin(R.ang + Math.sign(l.hy) * Math.PI / 2) * 5 * s * lift;
  return [l.sw.x0 + (l.sw.x1 - l.sw.x0) * e + ox, l.sw.y0 + (l.sw.y1 - l.sw.y0) * e + oy, lift];
}
function knee(R, h, f, l1, l2) {
  const dx = f[0] - h[0], dy = f[1] - h[1], d0 = Math.hypot(dx, dy) || 0.001;
  const d = clamp(d0, Math.abs(l1 - l2) + 0.5, l1 + l2 - 0.5), a = Math.atan2(dy, dx);
  const off = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
  const k1 = [h[0] + Math.cos(a + off) * l1, h[1] + Math.sin(a + off) * l1], k2 = [h[0] + Math.cos(a - off) * l1, h[1] + Math.sin(a - off) * l1];
  const d1 = (k1[0] - R.bx) ** 2 + (k1[1] - R.by) ** 2, d2 = (k2[0] - R.bx) ** 2 + (k2[1] - R.by) ** 2;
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
  const g = ctx, p = S.pal;
  g.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
  g.globalAlpha = 1;
  g.fillStyle = p.bg; g.fillRect(0, 0, S.W, S.H);
  if (S.focus >= 0) renderReader(g, S.R[S.focus], t, 0);
  else {
    for (const R of S.R) { const ox = (R.wall - S.wallX) * S.W; if (Math.abs(ox) < S.W - 1) renderReader(g, R, t, ox); }
    drawColony(g, t);
  }
  drawCatch(g, t);
  drawFly(g, t);
}

function renderReader(g, R, t, ox) {
  const p = S.pal, L = R.L, P = R.pane, col = p[R.spec.col];
  if (!L) return;
  if (!L.bmp) paint(L, R);                               // painted when it first comes into view
  g.save();
  g.translate(P.x + (ox || 0), P.y);
  if (R.framed) {
    g.fillStyle = p.card; rr(g, 0, 0, P.w, P.h, 10); g.fill();
    g.strokeStyle = p.rule; g.lineWidth = 1; g.stroke();
    g.save(); rr(g, 0.5, 0.5, P.w - 1, P.h - 1, 10); g.clip();
    drawTitle(g, R, t);
    g.beginPath(); g.rect(0, R.titleH, P.w, P.h - R.titleH); g.clip();
  } else { g.beginPath(); g.rect(0, 0, P.w, P.h); g.clip(); }
  /* the page turn: the old page folds away to the left, the new one opens from the right edge */
  const v = R.view;
  g.save();
  if (R.slide) {
    const e = Math.abs(R.slide), ee = e * e * (3 - 2 * e);
    const ax = R.slide > 0 ? R.docX : R.docX + R.docW;
    g.translate(ax, 0); g.scale(Math.max(0.04, 1 - ee * 0.96), 1); g.translate(-ax, 0);
  }
  g.globalAlpha = R.fade;
  g.translate(0, -v);
  drawPage(g, R, t, v);
  g.restore();
  if (R.slide) {           // the fold: a soft bright edge where the page bends
    const e = Math.abs(R.slide), ee = e * e * (3 - 2 * e);
    const fx = R.slide > 0 ? R.docX + R.docW * (1 - ee * 0.96) : R.docX + R.docW * ee * 0.96;
    const gr = g.createLinearGradient(fx - 18, 0, fx + 4, 0);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, col);
    g.globalAlpha = 0.45 * (1 - Math.abs(e - 0.5)); g.fillStyle = gr; g.fillRect(fx - 18, R.top, 22, P.h - R.top);
    g.globalAlpha = 1;
  }
  if (R.framed) g.restore();
  g.restore();
}

function drawTitle(g, R, t) {
  const p = S.pal, P = R.pane, col = p[R.spec.col], fs = R.fs, h = R.titleH, d = R.doc;
  g.fillStyle = p.card; g.fillRect(0, 0, P.w, h);
  g.globalAlpha = 0.9; g.fillStyle = col; g.fillRect(0, 0, P.w, 2); g.globalAlpha = 1;
  g.fillStyle = p.rule; g.fillRect(0, h - 1, P.w, 1);
  const pulse = S.run && !S.still ? 0.55 + 0.45 * Math.sin(t * 5 + R.i) : 1;
  g.globalAlpha = pulse; g.fillStyle = col; g.beginPath(); g.arc(10 * fs, h / 2 + 1, 3.2 * fs, 0, 7); g.fill(); g.globalAlpha = 1;
  g.font = `800 ${9.5 * fs}px ${MONO}`; g.textBaseline = 'middle';
  g.fillStyle = col;
  const nm = R.spec.name.toUpperCase();
  g.fillText(nm, 18 * fs, h / 2 + 1);
  const nw = g.measureText(nm).width;
  g.font = `700 ${10 * fs}px ${SANS}`; g.fillStyle = p.head;
  const label = docLabel(d);
  g.fillText(label, 18 * fs + nw + 7 * fs, h / 2 + 1);
  g.font = `600 ${9 * fs}px ${MONO}`; g.fillStyle = p.dim; g.textAlign = 'right';
  const lw = 18 * fs + nw + 7 * fs + g.measureText(label).width;
  const m = metric(R), mw = g.measureText(m).width;
  if (lw + mw + 14 * fs < P.w) g.fillText(m, P.w - 9 * fs, h / 2 + 1);
  g.textAlign = 'left'; g.textBaseline = 'alphabetic';
}
function docLabel(d) {
  if (!d) return '';
  if (d.id === 'fomc') return 'FOMC statement';
  if (d.id === 'ust') return 'Treasury yields';
  if (d.id === 'nq-week') return 'NQ lessons';
  return d.short;
}
function metric(R) {
  const L = R.L;
  if (R.sp === 'jumper' && L && L.diff) return plural(R.chg, 'change', 'changes');
  if (R.sp === 'weaver') return plural(R.thr, 'thread', 'threads');
  if (R.sp === 'runner' && R.obsN) return plural(R.obsN, 'lesson', 'lessons');
  return plural(R.figs, 'figure', 'figures');
}

function drawPage(g, R, t, v) {
  const p = S.pal, L = R.L, P = R.pane, col = p[R.spec.col];
  const y0 = Math.max(0, v), y1 = Math.min(L.H, v + P.h);
  if (y1 > y0) {
    const i0 = lowerBound(L.toks, y0 - 40), i1 = lowerBound(L.toks, y1 + 10);
    const sec = L.secs[R.secI], sa = t - R.secAt, secFill = sec ? (sa < 2.6 ? 0.92 : Math.max(0, 0.92 - (sa - 2.6) * 3.2)) : 0;
    const inRow = (k) => R.row && R.row.x0 != null && k.y === R.row.y && k.x >= R.row.x0 && k.x + k.w <= R.row.x1 + 1;
    const fa = R.fade;
    for (let i = i0; i < i1; i++) {
      const k = L.toks[i];
      if (k.fill) { g.globalAlpha = fa * 0.26; g.fillStyle = col; g.fillRect(k.x - 2.5, k.y + 1, k.w + 5, k.h - 1.5); continue; }
      if (k.k === 'n' && t - k.read < 0.32 && !inRow(k)) { g.globalAlpha = fa * 0.5 * (1 - (t - k.read) / 0.32); g.fillStyle = col; g.fillRect(k.x - 2.5, k.y + 1, k.w + 5, k.h - 1.5); }
    }
    if (secFill > 0) {      // the section being read: a soft wash of the spider's own colour under the words (was a hot-pink block, owner 12-19)
      g.fillStyle = col; g.globalAlpha = fa * secFill * 0.24;
      for (let i = sec.t0; i < sec.t1; i++) { const k = L.toks[i]; g.fillRect(k.x - 3, k.y + 1, k.w + 6.5, k.h - 1); }
    }
    g.globalAlpha = fa;
    g.drawImage(L.bmp, 0, y0 * L.bd, L.bmp.width, Math.max(1, (y1 - y0) * L.bd), 0, y0, P.w, Math.max(1, y1 - y0));
    /* the web: silk between figures caught (the Weaver's is silver and thick; the others leave a faint thread) */
    drawWeb(g, R, t);
    if (R.row && R.row.x0 != null) {
      g.globalAlpha = fa; g.fillStyle = R.sp === 'weaver' ? p.gold : p.green;
      g.fillRect(R.row.x0, R.row.y + 1, Math.max(0, R.row.x1 - R.row.x0), R.row.h - 1.5);
    }
    g.globalAlpha = fa;
    for (let i = i0; i < i1; i++) {
      const k = L.toks[i];
      if (k.fill) { /* washed under the words above */ }
      else if (k.ad && k.done) { const u = clamp((t - k.read) / 0.25, 0, 1); g.fillStyle = p.green; g.fillRect(k.x - 1.5, k.y + 1, (k.w + 3) * u, k.h - 1.5); }
      else if (k.rm && k.done) { g.globalAlpha = fa * 0.22; g.fillStyle = p.red; g.fillRect(k.x - 1.5, k.y + 1, k.w + 3, k.h - 1.5); g.globalAlpha = fa; }
    }
    g.lineWidth = 1;
    for (let i = i0; i < i1; i++) {
      const k = L.toks[i];
      let a = 0, c = '';
      if (k.k === 'n' && k.done) { const age = t - k.read, b = age < 0.32 ? 3 * (1 - age / 0.32) : 0; g.globalAlpha = fa * (0.3 + 0.65 * clamp(1 - age / 2.4, 0, 1)); g.strokeStyle = col; g.lineWidth = age < 2.4 ? 1.2 : 1; g.strokeRect(k.x - 2.5 - b, k.y + 1 - b, k.w + 5 + 2 * b, k.h - 1.5 + 2 * b); g.lineWidth = 1; continue; }
      if (k.k === 'd' && k.done) { a = 0.3; c = col; }
      else if (k.box && k.done && t - k.read < 2.3) { a = 0.9 * (1 - (t - k.read) / 2.3); c = k.c === 'pink' ? col : p.blue; }
      if (t - k.touch < 0.9) { const at = 0.95 * (1 - (t - k.touch) / 0.9); if (at > a) { a = at; c = p.blue; } }
      if (a > 0.02) { g.globalAlpha = fa * a; g.strokeStyle = c; g.strokeRect(k.x - 1.5, k.y + 1.5, k.w + 3, k.h - 2.5); }
    }
    g.globalAlpha = fa;
    let f = '';
    const redraw = (k, cc) => { if (k.f !== f) { g.font = k.f; f = k.f; } g.fillStyle = cc; g.fillText(k.t, k.x, k.bl); };
    for (let i = i0; i < i1; i++) {
      const k = L.toks[i];
      if (k.fill) { /* on the page bitmap, over its wash */ }
      else if (k.ad && k.done && t - k.read > 0.1) redraw(k, p.greenink);
      else if (k.rm && k.done) { redraw(k, p.red); g.fillStyle = p.red; g.fillRect(k.x - 1, k.y + k.h * 0.5, k.w + 2, 1.6); }
    }
    if (R.row && R.row.x0 != null) for (let i = i0; i < i1; i++) { const k = L.toks[i]; if (inRow(k)) redraw(k, p.greenink); }
    if (secFill < 0.35 && sec) {
      g.strokeStyle = col; g.globalAlpha = fa * 0.32;
      const a = L.toks[sec.t0], b = L.toks[sec.t1 - 1];
      if (a && b) g.strokeRect(a.x - 3, a.y + 1, Math.max(b.x + b.w - a.x, 10) + 6, b.y + b.h - a.y - 1);
      g.globalAlpha = fa;
    }
    // chips: every observation learned in this doc stays as a small tag by its figure, in the spider's colour
    g.font = L.F.chip;
    const pops = new Set(R.pops.filter((q) => t - q.t < 3.4).map((q) => q.a));
    for (const c of R.chips) {
      const k = L.toks[c.a];
      if (!k || pops.has(c.a) || k.y < y0 - 20 || k.y > y1 + 20) continue;
      const w = g.measureText(c.l).width + 8 * R.fs, h = 12 * R.fs;
      const x = chipX(R, k, w);
      g.globalAlpha = fa * 0.92; g.fillStyle = p.card; rr(g, x, k.y - 1, w, h, 3); g.fill();
      g.globalAlpha = fa * 0.7; g.strokeStyle = col; g.lineWidth = 1; g.stroke(); g.globalAlpha = fa;
      g.fillStyle = col; g.fillText(c.l, x + 4 * R.fs, k.y - 1 + 9 * R.fs);
    }
  }
  g.globalAlpha = R.fade;
  threads(g, R, t);
  drawTrail(g, R, col);
  // the observation that just popped: big neon tag in the spider's colour (the clip's "January 25,")
  R.pops = R.pops.filter((q) => t - q.t < 3.6);
  g.font = L.F.lab;
  for (const q of R.pops) {
    const k = L.toks[q.a], age = t - q.t;
    const w = g.measureText(q.l).width + 18 * R.fs, h = (R.framed ? 21 : 27) * R.fs;
    const x = clamp(k.x - 6, R.docX, R.docX + R.docW - w), y = k.y - h - 6;
    const u = clamp(age / 0.3, 0, 1), sc = REDUCE ? 1 : Math.max(0.05, 1 + 2.70158 * Math.pow(u - 1, 3) + 1.70158 * Math.pow(u - 1, 2));
    const al = age > 3.25 ? clamp(1 - (age - 3.25) / 0.35, 0, 1) : 1;
    g.save();
    g.globalAlpha = R.fade * al;
    g.translate(x + w / 2, y + h / 2); g.scale(sc, sc);
    g.shadowColor = col; g.shadowBlur = 18;
    g.fillStyle = p.card; rr(g, -w / 2, -h / 2, w, h, 5); g.fill();
    g.shadowBlur = 0; g.lineWidth = 1.6; g.strokeStyle = col; g.stroke(); g.lineWidth = 1;
    g.fillStyle = col; g.fillText(q.l, -w / 2 + 9 * R.fs, h / 2 - (R.framed ? 6 : 8) * R.fs);
    g.restore();
    g.globalAlpha = R.fade * al * 0.9; g.strokeStyle = col; g.lineWidth = 1;
    g.beginPath(); g.moveTo(R.bx + Math.cos(R.ang) * 14 * R.s, R.by + Math.sin(R.ang) * 14 * R.s); g.lineTo(x + w * 0.5, y + h); g.stroke();
  }
  drawParts(g, R, t);
  drawSpider(g, R, t);
}

function drawWeb(g, R, t) {
  const L = R.L, p = S.pal, gold = R.sp === 'weaver';
  if (!R.web.length) return;
  g.strokeStyle = gold ? p.gold : p[R.spec.col];
  for (const w of R.web) {
    const a = L.toks[w.a], b = L.toks[w.b];
    if (!a || !b) continue;
    const ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
    const u = clamp((t - w.t) / 0.45, 0, 1), ex = ax + (bx - ax) * u, ey = ay + (by - ay) * u;
    const sag = Math.min(14, Math.hypot(bx - ax, by - ay) * 0.08);
    g.globalAlpha = R.fade * (gold ? 0.55 : 0.22); g.lineWidth = gold ? 1.1 : 0.8;
    g.beginPath(); g.moveTo(ax, ay); g.quadraticCurveTo((ax + ex) / 2, (ay + ey) / 2 + sag * u, ex, ey); g.stroke();
    if (gold && u < 1) { g.globalAlpha = R.fade; g.fillStyle = p.gold; g.beginPath(); g.arc(ex, ey, 2, 0, 7); g.fill(); }
  }
  if (gold) {       // knots where threads meet
    g.fillStyle = p.gold; g.globalAlpha = R.fade * 0.8;
    for (const i of R.caught) { const k = L.toks[i]; g.beginPath(); g.arc(k.x + k.w / 2, k.y + k.h / 2, 1.6, 0, 7); g.fill(); }
  }
  g.globalAlpha = R.fade;
}

/* where a tag hides the fewest printed words on its line: just right of its figure, else just left of it */
function chipX(R, k, w) {
  const L = R.L, lo = R.docX, hi = R.docX + R.docW - w;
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

function threads(g, R, t) {
  const L = R.L, p = S.pal, s = R.s, col = p[R.spec.col];
  const tailX = R.bx - Math.cos(R.ang) * 24 * s, tailY = R.by - Math.sin(R.ang) * 24 * s;
  g.strokeStyle = col; g.lineWidth = 1;
  const sec = L.secs[R.secI], h = sec && L.toks[sec.t0];
  if (h && R.spec.gait !== 'hop') {   // the dragline back to where this section began
    g.globalAlpha = R.fade * 0.42;
    g.beginPath(); g.moveTo(tailX, tailY); g.lineTo(R.docX - 6, h.y + h.h * 0.5); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(R.docX - 6, h.y + h.h * 0.5, 2, 0, 7); g.fill();
  }
  if (R.hop && R.hop.dive) {            // the Diver's thread: from above the page straight down to its back
    g.strokeStyle = p.silk; g.globalAlpha = R.fade * 0.8;
    g.beginPath(); g.moveTo(R.bx, Math.min(R.hop.top, R.by) - 160); g.lineTo(R.bx, R.by); g.stroke();
  }
  if (R.spec.gait === 'hop' && R.anchors.length) {   // the Jumper's short dragline: silk from each landing to the next
    g.strokeStyle = p.silk;
    let prev = null;
    for (const a of R.anchors) {
      const age = t - a.t;
      if (prev) { g.globalAlpha = R.fade * clamp(0.5 - age * 0.12, 0, 0.5); g.beginPath(); g.moveTo(prev.x, prev.y); g.lineTo(a.x, a.y); g.stroke(); }
      prev = a;
    }
    const last = R.anchors[R.anchors.length - 1];
    g.globalAlpha = R.fade * 0.75; g.beginPath(); g.moveTo(last.x, last.y); g.lineTo(tailX, tailY); g.stroke();
    g.fillStyle = p.silk; g.beginPath(); g.arc(last.x, last.y, 1.6, 0, 7); g.fill();
  }
  g.strokeStyle = col;
  for (const q of R.fth) {
    const k = L.toks[q.i], age = t - q.t;
    if (!k || age > 1.5) continue;
    g.globalAlpha = R.fade * 0.75 * (1 - age / 1.5);
    g.beginPath(); g.moveTo(tailX, tailY); g.lineTo(k.x + k.w * 0.5, k.y + k.h * 0.5); g.stroke();
  }
  if (R.swing) {
    const age = t - R.swing.t;
    if (age > 0.9) R.swing = null;
    else { g.globalAlpha = R.fade * (1 - age / 0.9); g.beginPath(); g.moveTo(R.swing.x, R.swing.y); g.lineTo(R.bx, R.by); g.stroke(); }
  }
  g.globalAlpha = R.fade;
}

function drawTrail(g, R, col) {
  const tr = R.trail;
  if (tr.length < 3 || S.still) return;
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = col;
  for (let pass = 0; pass < 2; pass++) {
    g.lineWidth = (pass ? 1.2 : 5) * Math.max(0.6, R.s);
    for (let i = 1; i < tr.length; i++) {
      g.globalAlpha = R.fade * (pass ? 0.35 : 0.08) * (i / tr.length);
      g.beginPath(); g.moveTo(tr[i - 1][0], tr[i - 1][1]); g.lineTo(tr[i][0], tr[i][1]); g.stroke();
    }
  }
  g.globalAlpha = R.fade;
}

function drawParts(g, R, t) {
  for (const q of R.parts) {
    const u = (t - q.t0) / q.life;
    g.globalAlpha = R.fade * clamp(1 - u, 0, 1); g.fillStyle = q.col;
    g.fillRect(q.x - 1.2, q.y - 1.2, 2.4, 2.4);
  }
  g.globalAlpha = R.fade;
}

function drawSpider(g, R, t) {
  const p = S.pal, s = R.s, sp = R.spec, lp = sp.lp, l1 = 47 * s * lp, l2 = 58 * s * lp, col = p[sp.col];
  const lw = (R.sp === 'weaver' || R.sp === 'sentinel' ? 2 : R.sp === 'runner' || R.sp === 'courier' ? 1.3 : 1.6) * Math.max(0.7, s);
  const air = R.hop ? Math.sin(Math.PI * clamp((t - R.hop.t0) / R.hop.d, 0, 1)) * R.hop.h : 0;
  g.lineCap = 'round'; g.lineJoin = 'round';
  const legs = R.legs.map((l) => { const h = hip(R, l), f = legFoot(R, l, t), [kn, ft] = knee(R, h, f, l1, l2); return [h, kn, ft, f[2]]; });
  /* the shadow on the page: the same legs, offset, soft (it stays on the page while the Jumper flies) */
  const ox = 3 * s + air * 0.15, oy = 5 * s + air * 0.9;
  g.globalAlpha = R.fade * (air ? Math.max(0.08, 0.3 - air / 400) : 0.3); g.strokeStyle = p.shadow; g.fillStyle = p.shadow; g.lineWidth = lw * 1.4;
  g.beginPath();
  for (const [h, kn, ft] of legs) { g.moveTo(h[0] + ox, h[1] + oy); g.lineTo(kn[0] + ox, kn[1] + oy); g.lineTo(ft[0] + ox, ft[1] + oy); }
  g.stroke();
  g.beginPath(); g.ellipse(R.bx + ox - Math.cos(R.ang) * 8 * s, R.by + oy - Math.sin(R.ang) * 8 * s, 16 * s * (R.sp === 'weaver' ? 1.2 : 1), 8 * s, R.ang, 0, 7); g.fill();
  g.globalAlpha = R.fade;
  g.strokeStyle = col; g.lineWidth = lw;
  g.beginPath();
  for (const [h, kn, ft] of legs) { g.moveTo(h[0], h[1]); g.lineTo(kn[0], kn[1]); g.lineTo(ft[0], ft[1]); }
  g.stroke();
  g.fillStyle = R.sp === 'scout' ? p.pink : col;
  g.beginPath();
  for (const [, kn, ft, lift] of legs) {
    g.moveTo(kn[0] + 2.4 * s, kn[1]); g.arc(kn[0], kn[1], 2.4 * Math.max(0.7, s), 0, 7);
    g.moveTo(ft[0] + 2 * s, ft[1]); g.arc(ft[0], ft[1], (2 + lift * 1.2) * Math.max(0.7, s), 0, 7);
  }
  g.fill();
  g.save();
  g.translate(R.bx, R.by); g.rotate(R.ang + (R.lookA || 0));
  g.lineWidth = 1.7 * Math.max(0.7, s); g.strokeStyle = col; g.fillStyle = p.body;
  if (R.sp === 'hunter') {                // a wolf spider: long and low, a row of eyes, crouches when it stops
    const v = Math.hypot(R.bvx, R.bvy), cr = v < 30 ? 0.88 : 1;
    g.beginPath(); g.ellipse(-14 * s, 0, 15 * s, 8 * s * cr, 0, 0, 7); g.fill(); g.stroke();
    g.globalAlpha = R.fade * 0.6; g.beginPath(); g.moveTo(-26 * s, 0); g.lineTo(-4 * s, 0); g.moveTo(-22 * s, -3.5 * s); g.lineTo(-8 * s, -3.5 * s); g.moveTo(-22 * s, 3.5 * s); g.lineTo(-8 * s, 3.5 * s); g.stroke(); g.globalAlpha = R.fade;
    g.beginPath(); g.ellipse(7 * s, 0, 9 * s, 7 * s * cr, 0, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.beginPath();
    for (const [ex, ey, er] of [[13, -3.4, 1.6], [13, 3.4, 1.6], [10.5, -5.4, 1], [10.5, 5.4, 1], [14.6, -1.1, 0.9], [14.6, 1.1, 0.9]]) { g.moveTo((ex + er) * s, ey * s); g.arc(ex * s, ey * s, er * s, 0, 7); }
    g.fill();
  } else if (R.sp === 'diver') {          // a diving-bell spider: a silver air bubble round its abdomen
    g.beginPath(); g.ellipse(-13 * s, 0, 13 * s, 10 * s, 0, 0, 7); g.fill(); g.stroke();
    g.globalAlpha = R.fade * 0.55; g.strokeStyle = p.silk; g.beginPath(); g.ellipse(-13 * s, 0, 16.5 * s, 13.5 * s, 0, 0, 7); g.stroke();
    g.fillStyle = p.silk; g.beginPath(); g.arc(-18 * s, -6 * s, 2 * s, 0, 7); g.arc(-9 * s, -8 * s, 1.2 * s, 0, 7); g.fill();
    g.globalAlpha = R.fade; g.strokeStyle = col; g.fillStyle = p.body;
    g.beginPath(); g.arc(7 * s, 0, 7 * s, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(11 * s, -2.4 * s, 1.5 * s, 0, 7); g.arc(11 * s, 2.4 * s, 1.5 * s, 0, 7); g.fill();
  } else if (R.sp === 'sentinel') {       // tall and still: a big head with two lens eyes that sweep when it looks around
    g.beginPath(); g.ellipse(-15 * s, 0, 14 * s, 11 * s, 0, 0, 7); g.fill(); g.stroke();
    g.globalAlpha = R.fade * 0.6; g.beginPath(); g.arc(-15 * s, 0, 6 * s, 0, 7); g.stroke(); g.globalAlpha = R.fade;
    g.beginPath(); g.ellipse(7 * s, 0, 10 * s, 10 * s, 0, 0, 7); g.fill(); g.stroke();
    const sw = (R.lookA || 0) * 4 * s;
    g.fillStyle = col; g.beginPath(); g.arc(12 * s, -4 * s + sw * 0.4, 3.2 * s, 0, 7); g.arc(12 * s, 4 * s + sw * 0.4, 3.2 * s, 0, 7); g.fill();
    g.fillStyle = p.body; g.beginPath(); g.arc(13.4 * s, -4 * s + sw * 0.6, 1.4 * s, 0, 7); g.arc(13.4 * s, 4 * s + sw * 0.6, 1.4 * s, 0, 7); g.fill();
    if (R.look) { g.globalAlpha = R.fade * 0.35; g.fillStyle = col; g.beginPath(); g.moveTo(15 * s, 0); g.arc(15 * s, 0, 46 * s, -0.35, 0.35); g.closePath(); g.fill(); g.globalAlpha = R.fade; }
  } else if (R.sp === 'courier') {        // slim and quick, a small parcel of silk on its back
    const v = Math.hypot(R.bvx, R.bvy);
    if (v > 80 && !S.still) {
      g.globalAlpha = R.fade * clamp(v / 600, 0, 0.55);
      for (const yy of [-3, 3]) { g.beginPath(); g.moveTo(-28 * s, yy * s); g.lineTo(-(28 + clamp(v / 20, 6, 36)) * s, yy * s); g.stroke(); }
      g.globalAlpha = R.fade;
    }
    g.beginPath(); g.ellipse(-12 * s, 0, 14 * s, 6 * s, 0, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.globalAlpha = R.fade * 0.85; rr(g, -17 * s, -4 * s, 9 * s, 8 * s, 1.5 * s); g.fill(); g.globalAlpha = R.fade;
    g.strokeStyle = p.body; g.lineWidth = 1 * Math.max(0.7, s); g.beginPath(); g.moveTo(-12.5 * s, -4 * s); g.lineTo(-12.5 * s, 4 * s); g.stroke();
    g.strokeStyle = col; g.lineWidth = 1.7 * Math.max(0.7, s); g.fillStyle = p.body;
    g.beginPath(); g.ellipse(7 * s, 0, 7 * s, 5 * s, 0, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(11 * s, -2 * s, 1.3 * s, 0, 7); g.arc(11 * s, 2 * s, 1.3 * s, 0, 7); g.fill();
  } else if (R.sp === 'scout') {
    rr(g, -26 * s, -6 * s, 30 * s, 12 * s, 4 * s); g.fill(); g.stroke();
    g.globalAlpha = R.fade * 0.6; g.beginPath(); g.moveTo(-22 * s, 0); g.lineTo(0, 0); g.stroke(); g.globalAlpha = R.fade;
    g.beginPath(); g.arc(10 * s, 0, 6 * s, 0, 7); g.fill(); g.stroke();
    g.fillStyle = p.pink; g.beginPath(); g.arc(13 * s, -2.2 * s, 1.3 * s, 0, 7); g.arc(13 * s, 2.2 * s, 1.3 * s, 0, 7); g.fill();
  } else if (R.sp === 'jumper') {          // stocky, fuzzy, big front eyes
    g.beginPath(); g.ellipse(-12 * s, 0, 15 * s, 11 * s, 0, 0, 7); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(7 * s, 0, 10 * s, 9 * s, 0, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(14 * s, -3.6 * s, 3.4 * s, 0, 7); g.arc(14 * s, 3.6 * s, 3.4 * s, 0, 7); g.fill();
    g.fillStyle = p.body; g.beginPath(); g.arc(15.4 * s, -3.6 * s, 1.5 * s, 0, 7); g.arc(15.4 * s, 3.6 * s, 1.5 * s, 0, 7); g.fill();
    g.globalAlpha = R.fade * 0.7; g.strokeStyle = col; g.beginPath(); g.moveTo(-22 * s, 0); g.lineTo(-4 * s, 0); g.stroke(); g.globalAlpha = R.fade;
  } else if (R.sp === 'weaver') {         // a big round silver abdomen with web bands, small head
    g.shadowColor = col; g.shadowBlur = S.still ? 0 : 10;
    g.beginPath(); g.arc(-17 * s, 0, 17 * s, 0, 7); g.fill(); g.stroke();
    g.shadowBlur = 0;
    g.globalAlpha = R.fade * 0.75;
    for (const r of [6, 11]) { g.beginPath(); g.arc(-17 * s, 0, r * s, 0, 7); g.stroke(); }
    for (let a = 0; a < 6; a++) { g.beginPath(); g.moveTo(-17 * s, 0); g.lineTo(-17 * s + Math.cos(a) * 16 * s, Math.sin(a) * 16 * s); g.stroke(); }
    g.globalAlpha = R.fade;
    g.beginPath(); g.arc(6 * s, 0, 7 * s, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(10 * s, -2.4 * s, 1.4 * s, 0, 7); g.arc(10 * s, 2.4 * s, 1.4 * s, 0, 7); g.fill();
  } else {                                // runner: long and slim, speed streaks behind it
    const v = Math.hypot(R.bvx, R.bvy);
    if (v > 60 && !S.still) {
      g.globalAlpha = R.fade * clamp(v / 500, 0, 0.6);
      for (const yy of [-4, 0, 4]) { g.beginPath(); g.moveTo(-34 * s, yy * s); g.lineTo(-(34 + clamp(v / 18, 6, 40)) * s, yy * s); g.stroke(); }
      g.globalAlpha = R.fade;
    }
    g.beginPath(); g.ellipse(-14 * s, 0, 18 * s, 5.5 * s, 0, 0, 7); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(8 * s, 0, 7 * s, 5 * s, 0, 0, 7); g.fill(); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(12 * s, -2 * s, 1.3 * s, 0, 7); g.arc(12 * s, 2 * s, 1.3 * s, 0, 7); g.fill();
  }
  g.restore();
}

/* the observation token: flies from the figure into the learned count */
function flyToken(R, k) {
  if (S.still || (S.focus >= 0 && S.focus !== R.i)) return;
  const x0 = R.pane.x + k.x + k.w / 2, y0 = R.pane.y + k.y + k.h / 2 - R.view;
  S.fly.push({ x0, y0, t0: nowS(), col: S.pal[R.spec.col] });
  if (S.fly.length > 12) S.fly.shift();
}
function drawFly(g, t) {
  if (!S.fly.length) return;
  const vb = $('crVaultB'), vr = vb && !vb.hidden ? vb.getBoundingClientRect() : null, useV = !!(vr && vr.width > 0);
  const el = useV ? vr : $('crObs').getBoundingClientRect(), tx = el.left + (useV ? 22 : el.width / 2), ty = el.top + el.height / 2;
  const p = S.pal;
  S.fly = S.fly.filter((f) => {
    const u = (t - f.t0) / 0.95;
    if (u >= 1) {
      const pill = $('crPill'); pill.classList.remove('is-bump'); void pill.offsetWidth; pill.classList.add('is-bump');
      if (useV) { vb.classList.remove('is-bump'); void vb.offsetWidth; vb.classList.add('is-bump'); vaultCount(); }
      return false;
    }
    const e = u * u * (3 - 2 * u), cx = (f.x0 + tx) / 2 + 40, cy = Math.min(f.y0, ty) - 80;
    const x = (1 - e) * (1 - e) * f.x0 + 2 * (1 - e) * e * cx + e * e * tx, y = (1 - e) * (1 - e) * f.y0 + 2 * (1 - e) * e * cy + e * e * ty;
    g.globalAlpha = 0.35; g.fillStyle = f.col || p.violet; g.beginPath(); g.arc(x, y, 9 * (1 - e * 0.5), 0, 7); g.fill();
    g.globalAlpha = 1; g.fillStyle = f.col || p.violet; g.beginPath(); g.arc(x, y, 4.5 * (1 - e * 0.4), 0, 7); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, 1.6, 0, 7); g.fill();
    return true;
  });
  g.globalAlpha = 1;
}

/* ---------------------------------------------------------------- THE COLONY (owner 12-19 wave, the ideas page: colony, silk, queen,
 * big catch). The gutters between the pages are a graph of silk paths (crossings + midpoints, rebuilt for each layout: phone strips,
 * tablet 2x2, PC 4 columns / 4x2). 12-20 small spiders roam them. A fact a big spider marks becomes a glowing bead on the nearest gutter;
 * a free small spider fetches it and carries it along the gutters to the vault entry (bottom-left): the vault button pulses, the live
 * count grows. They scatter from a finger or the mouse. Cross-page silk: facts on two pages that relate get a curved strand with a short
 * pill (the same company, the same measure, else the two species' subjects), ~9 s, plucked by a touch. The queen sits at the centre
 * crossing: glow rings, short dispatch threads to the big spiders, a pill with the next release / crawl. */
const COL = { key: '', nodes: [], adj: [], edges: [], babies: [], beads: [], strands: [], marks: [], disp: [], pulse: 0, entry: 0, queen: 0,
  nextDisp: 0, qText: "next: tonight's crawl", qCol: '', lastStrand: 0, sched: [], news: [] };
const METRIC = { rev: 'revenue', om: 'margins', gm: 'margins', eps: 'EPS', net: 'cash', buy: 'buybacks' };
const angTo = (a, b, k) => { const d = ((b - a + Math.PI * 3) % (Math.PI * 2)) - Math.PI; return a + d * k; };
function colonyOn() { return S.focus < 0 && !!S.grid; }
function colonyBuild() {
  const G = S.grid;
  if (!G) return;
  const key = [S.W, S.H, G.cols, G.rows, G.x0, G.y0, G.w, G.h].join(',');
  if (key === COL.key) return;
  COL.key = key;
  const xs = [G.x0 - S.side / 2], ys = [G.y0 - Math.min(6, S.side / 2)];
  for (let c = 1; c < G.cols; c++) xs.push(G.x0 + c * (G.w + G.gap) - G.gap / 2);
  xs.push(G.x0 + G.cols * (G.w + G.gap) - G.gap + S.side / 2);
  for (let r = 1; r < G.rows; r++) ys.push(G.y0 + r * (G.h + G.gap) - G.gap / 2);
  ys.push(G.y0 + G.rows * (G.h + G.gap) - G.gap + Math.min(6, S.side / 2));
  const nodes = [], adj = [], edges = [], idx = new Map();
  const node = (x, y) => { const k = Math.round(x) + ',' + Math.round(y); if (!idx.has(k)) { idx.set(k, nodes.length); nodes.push({ x, y }); adj.push([]); } return idx.get(k); };
  const link = (a, b) => { if (a === b || adj[a].includes(b)) return; adj[a].push(b); adj[b].push(a); edges.push([a, b]); };
  const line = (pts) => { let prev = -1; for (const [x, y] of pts) { const n = node(x, y); if (prev >= 0) link(prev, n); prev = n; } };
  const withMid = (arr) => { const o = []; arr.forEach((v, i) => { if (i) o.push((arr[i - 1] + v) / 2); o.push(v); }); return o; };
  for (const y of ys) line(withMid(xs).map((x) => [x, y]));
  for (const x of xs) line(withMid(ys).map((y) => [x, y]));
  COL.nodes = nodes; COL.adj = adj; COL.edges = edges; COL.xs = xs; COL.ys = ys;
  const near = (x, y) => { let b = 0, bd = 1e12; nodes.forEach((p, i) => { const d = (p.x - x) ** 2 + (p.y - y) ** 2; if (d < bd) { bd = d; b = i; } }); return b; };
  COL.entry = near(xs[0], ys[ys.length - 1]);
  COL.queen = near(S.W / 2, (ys[0] + ys[ys.length - 1]) / 2);
  const want = S.still ? 14 : D.documentElement.getAttribute('data-oly-tier') === 'lite' ? 10 : S.W >= 1100 ? 18 : S.W >= 640 ? 16 : 12;
  while (COL.babies.length < want) {
    const a = (rnd() * nodes.length) | 0;
    COL.babies.push({ x: nodes[a].x, y: nodes[a].y, at: a, prev: -1, route: [], spd: 20 + rnd() * 16, ang: rnd() * 6.28, ph: rnd() * 9, carry: null, job: null, flee: 0 });
  }
  COL.babies.length = want;
  for (const k of COL.babies) { k.at = near(k.x, k.y); k.x = nodes[k.at].x; k.y = nodes[k.at].y; k.route = []; k.carry = null; k.job = null; }
  COL.beads = [];
}
function bfs(a, b) {
  if (a === b) return [a];
  const prev = new Map([[a, -1]]), q = [a];
  while (q.length) {
    const u = q.shift();
    for (const v of COL.adj[u]) if (!prev.has(v)) { prev.set(v, u); if (v === b) { const path = [v]; let x = u; while (x !== -1) { path.unshift(x); x = prev.get(x); } return path; } q.push(v); }
  }
  return [a];
}
const nodeAt = (id) => ({ x: COL.nodes[id].x, y: COL.nodes[id].y, n: id });
/* a token's place on the screen (clamped into its pane when it has scrolled out) */
function tokScreen(R, i) {
  const k = R.L && R.L.toks[i], P = R.pane, ox = (R.wall - S.wallX) * S.W;
  if (!k) return { x: P.x + P.w / 2 + ox, y: P.y + P.h / 2, out: true };
  const x = P.x + ox + k.x + k.w / 2, y = P.y + k.y + k.h / 2 - R.view;
  const cy = clamp(y, P.y + R.titleH + 4, P.y + P.h - 4);
  return { x, y: cy, out: cy !== y };
}
function colonyMark(R, i, oid, fact) {
  if (!colonyOn() || R.wall !== S.wall || S.still || !COL.nodes.length) return;
  const t = nowS(), p = tokScreen(R, i);
  if (fact || (rnd() < 0.18 && COL.beads.length < 8)) {          // a bead on the nearest gutter
    let best = null, bd = 1e12;
    for (const [a, b] of COL.edges) {
      const A = COL.nodes[a], B = COL.nodes[b], dx = B.x - A.x, dy = B.y - A.y, L2 = dx * dx + dy * dy || 1;
      const u = clamp(((p.x - A.x) * dx + (p.y - A.y) * dy) / L2, 0, 1), x = A.x + dx * u, y = A.y + dy * u, d = (x - p.x) ** 2 + (y - p.y) ** 2;
      if (d < bd) { bd = d; best = { x, y, n1: a, n2: b }; }
    }
    if (best) {
      const b = Object.assign(best, { col: S.pal[R.spec.col], sp: R.sp, t, state: 'wait', sx: p.x, sy: p.y, oid: oid || '', fact: !!fact });
      COL.beads.push(b);
      if (COL.beads.length > 16) COL.beads.splice(COL.beads.findIndex((x) => x.state === 'wait'), 1);
      const k = freeBaby(b.x, b.y); if (k) assign(k, b);
    }
  }
  if (t - COL.lastStrand > (fact ? 0.8 : 2.4) && COL.strands.length < (S.W < 640 ? 2 : 3)) {   // silk to a recent fact on another page
    const o = [...COL.marks].reverse().find((m) => m.R !== R && m.R.wall === S.wall && t - m.t < 7 && m.R.doc && R.doc && m.R.doc.id !== R.doc.id &&
      !COL.strands.some((s) => (s.ra === R && s.rb === m.R) || (s.ra === m.R && s.rb === R)));
    if (o) { COL.lastStrand = t; COL.strands.push({ ra: o.R, ia: o.i, da: o.R.doc.id, rb: R, ib: i, db: R.doc.id, t0: t, pl: -9, lab: relLabel(o, { R, oid }) }); }
  }
  COL.marks.push({ R, i, oid: oid || '', t });
  if (COL.marks.length > 24) COL.marks.shift();
}
function ticker(d) { const m = /^([A-Z]{1,5})\b/.exec((d && d.short) || ''); return d && (d.kind === 'business' || /^sec-|^er-/.test(d.id || '')) && m ? m[1] : ''; }
function relLabel(a, b) {
  const ta = ticker(a.R.doc), tb = ticker(b.R.doc);
  if (ta && ta === tb) return `${ta} \u2194 ${ta}`;                                     // the same company on two pages (filing + release)
  const ma = /-([a-z]+)$/.exec(a.oid || ''), mb = /-([a-z]+)$/.exec(b.oid || '');
  const me = ma && mb && METRIC[ma[1]] && METRIC[ma[1]] === METRIC[mb[1]] ? METRIC[ma[1]] : '';
  if (ta && tb) return me ? `${ta} \u2194 ${tb} ${me}` : `${ta} \u2194 ${tb}`;          // two companies, the same measure
  const ga = a.R.spec.grp, gb = b.R.spec.grp;
  return ga === gb ? `${docLabel(a.R.doc)} \u2194 ${docLabel(b.R.doc)}` : `${ga} \u2194 ${gb}`;
}
function freeBaby(x, y) { let best = null, bd = 1e12; for (const k of COL.babies) if (!k.job) { const d = (k.x - x) ** 2 + (k.y - y) ** 2; if (d < bd) { bd = d; best = k; } } return best; }
function assign(k, b) {
  k.job = b; b.state = 'claimed';
  const cur = k.route.length && k.route[0].n >= 0 ? k.route[0] : null, start = cur ? cur.n : k.at;
  const e1 = COL.nodes[b.n1], e2 = COL.nodes[b.n2];
  const via = Math.hypot(e1.x - k.x, e1.y - k.y) <= Math.hypot(e2.x - k.x, e2.y - k.y) ? b.n1 : b.n2;
  const path = bfs(start, via).map(nodeAt);
  k.route = (cur ? [cur] : []).concat(path.slice(cur ? 1 : 0)).concat([{ x: b.x, y: b.y, n: -1, pick: b }]);
}
function arrive(k, tg) {
  if (tg.pick) {
    const b = tg.pick; b.state = 'carried'; k.carry = b;
    const e = bfs(b.n1, COL.entry).length <= bfs(b.n2, COL.entry).length ? b.n1 : b.n2;
    k.route = bfs(e, COL.entry).map(nodeAt); k.route[k.route.length - 1].drop = true;
  } else if (tg.drop && k.carry) {
    const b = k.carry;
    COL.beads = COL.beads.filter((x) => x !== b); k.carry = null; k.job = null;
    filed(b.sp, b.oid);
  }
}
/* a fact reaches the vault: +1 with a pulse (the vault keeps its count of facts; the live chip counts what was filed this visit) */
function filed(sp, oid) {
  COL.pulse = 1; S.filed++;
  if (oid) VAULT.got.add(oid);
  recAdd(sp, 'facts', 1);
  if (S.tl) S.tl.facts++;
  const vb = $('crVaultB');
  if (vb && !vb.hidden) { vb.classList.remove('is-bump'); void vb.offsetWidth; vb.classList.add('is-bump'); }
  vaultCount();
}
function stepColony(t, dt) {
  colonyBuild();
  if (!COL.nodes.length) return;
  const P = S.ptr, sp = (REDUCE ? 0.7 : 1) * clamp(Math.sqrt(S.speed), 0.7, 2.8);
  for (const b of COL.beads) if (b.state === 'wait') { const k = freeBaby(b.x, b.y); if (k) assign(k, b); }
  COL.beads = COL.beads.filter((b) => b.state !== 'wait' || t - b.t < 16);
  for (const k of COL.babies) {
    if (!k.route.length) {
      const nb = COL.adj[k.at]; let pick = nb[(rnd() * nb.length) | 0];
      if (nb.length > 1 && pick === k.prev && rnd() < 0.75) pick = nb[(nb.indexOf(pick) + 1) % nb.length];
      k.route = [nodeAt(pick)];
    }
    if (P && k.flee <= 0 && Math.hypot(P.x - k.x, P.y - k.y) < 54) {           // scatter from the finger / the mouse
      const tg = k.route[0], back = nodeAt(k.at);
      if (!k.job && tg.n >= 0 && tg.n !== k.at && Math.hypot(P.x - tg.x, P.y - tg.y) < Math.hypot(P.x - back.x, P.y - back.y)) k.route = [back];
      k.flee = 0.9;
    }
    k.flee -= dt;
    const tg = k.route[0], v = (k.job ? 160 * clamp(S.H / 874, 1, 1.4) : k.spd) * (k.flee > 0 ? 2.8 : 1) * sp;
    const dx = tg.x - k.x, dy = tg.y - k.y, d = Math.hypot(dx, dy), st = v * dt;
    if (d > 0.5) k.ang = angTo(k.ang, Math.atan2(dy, dx), Math.min(1, dt * 12));
    if (d <= st) { k.x = tg.x; k.y = tg.y; k.route.shift(); if (tg.n >= 0 && tg.n !== k.at) { k.prev = k.at; k.at = tg.n; } arrive(k, tg); }
    else { k.x += (dx / d) * st; k.y += (dy / d) * st; }
    k.ph += dt * v * 0.45;
  }
  COL.pulse = Math.max(0, COL.pulse - dt * 1.6);
  COL.strands = COL.strands.filter((s) => t - s.t0 < 9 && s.ra.doc && s.rb.doc && s.ra.doc.id === s.da && s.rb.doc.id === s.db && s.ra.wall === S.wall);
  if (t >= COL.nextDisp) {
    COL.nextDisp = t + (2.4 + rnd() * 1.6) / clamp(Math.sqrt(S.speed), 1, 2.8);
    const on = S.R.filter((R) => R.wall === S.wall);
    if (on.length) COL.disp.push({ R: on[(rnd() * on.length) | 0], t0: t });
  }
  COL.disp = COL.disp.filter((d) => t - d.t0 < 1.3);
}
/* ---- drawing the colony (over the pages, under the HUD) */
function mini(g, x, y, s, col, body, ph, ang, glow) {      // a small spider facing +x
  g.save(); g.translate(x, y); g.rotate(ang || 0);
  if (glow) { g.globalAlpha = 0.25 * glow; g.fillStyle = col; g.beginPath(); g.arc(0, 0, s * 2, 0, 7); g.fill(); g.globalAlpha = 1; }
  g.strokeStyle = col; g.lineWidth = Math.max(0.7, s * 0.13); g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath();
  for (let sd = -1; sd <= 1; sd += 2) for (let i = 0; i < 4; i++) {
    const q = ph + (((i + (sd > 0 ? 1 : 0)) % 2) ? Math.PI : 0), sw = Math.sin(q) * 0.22 * s, lift = Math.max(0, Math.cos(q)) * 0.16 * s;
    const ax = (0.18 - i * 0.13) * s, ay = sd * 0.2 * s, kx = ax + (0.42 - i * 0.3) * s + sw * 0.5, ky = sd * (0.72 * s + lift);
    g.moveTo(ax, ay); g.lineTo(kx, ky); g.lineTo(ax + (0.78 - i * 0.55) * s + sw, sd * 1.18 * s);
  }
  g.stroke();
  g.fillStyle = body;
  g.beginPath(); g.ellipse(-0.55 * s, 0, 0.6 * s, 0.46 * s, 0, 0, 7); g.fill(); g.stroke();
  g.beginPath(); g.arc(0.14 * s, 0, 0.3 * s, 0, 7); g.fill(); g.stroke();
  g.restore();
}
function pillAt(g, x, y, text, col, fs, center) {
  const p = S.pal;
  g.font = `600 ${fs}px ${SANS}`;
  const tw = g.measureText(text).width + 14, hh = fs + 8, px = center ? x - tw / 2 : x;
  rr(g, px, y - hh / 2, tw, hh, hh / 2); g.fillStyle = p.card; g.fill(); g.lineWidth = 1; g.strokeStyle = col; g.stroke();
  g.fillStyle = p.head; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText(text, px + 7, y + 0.5); g.textBaseline = 'alphabetic';
  return tw;
}
function drawColony(g, t) {
  if (!COL.nodes.length) return;
  const p = S.pal, fs = clamp(S.W / 402, 1, 1.15) * 10.5, k = clamp(S.W / 402, 0.85, 1.4);
  g.save();
  g.strokeStyle = p.mark; g.globalAlpha = 0.28; g.lineWidth = 1; g.setLineDash([2, 5]); g.beginPath();   // the silk paths
  for (const [a, b] of COL.edges) { g.moveTo(COL.nodes[a].x, COL.nodes[a].y); g.lineTo(COL.nodes[b].x, COL.nodes[b].y); }
  g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
  drawStrands(g, t, fs);
  drawQueen(g, t, fs, k);
  const E = COL.nodes[COL.entry], r = 7 * k * (1 + COL.pulse * 0.3);        // the vault entry
  g.save(); g.translate(E.x, E.y);
  if (COL.pulse > 0) { g.globalAlpha = COL.pulse * 0.8; g.strokeStyle = p.violet; g.lineWidth = 1.2; hexPath(g, r + (1 - COL.pulse) * 18); g.stroke(); }
  g.globalAlpha = 1; hexPath(g, r); g.fillStyle = p.card; g.fill(); g.strokeStyle = p.violet; g.lineWidth = 1.3; g.stroke();
  g.globalAlpha = 0.35 + COL.pulse * 0.6; g.fillStyle = p.violet; hexPath(g, r * 0.5); g.fill();
  g.restore();
  for (const b of COL.beads) if (b.state !== 'carried') {                    // beads waiting on the gutters
    g.globalAlpha = 0.4; g.strokeStyle = b.col; g.setLineDash([1.5, 3]); g.lineWidth = 1;
    if (t - b.t < 1.2) { g.beginPath(); g.moveTo(b.sx, b.sy); g.lineTo(b.x, b.y); g.stroke(); }
    g.setLineDash([]);
    g.globalAlpha = 0.3; g.fillStyle = b.col; g.beginPath(); g.arc(b.x, b.y, 6 * k, 0, 7); g.fill();
    g.globalAlpha = 0.75 + 0.25 * Math.sin(t * 6 + b.x); g.beginPath(); g.arc(b.x, b.y, 2.6 * k, 0, 7); g.fill();
  }
  g.globalAlpha = 1;
  const s = 3.6 * k;
  for (const b of COL.babies) {
    mini(g, b.x, b.y, s, p.head, p.card, b.ph, b.ang, 0);
    if (b.carry) {
      const bx = b.x - Math.cos(b.ang) * s * 1.7, by = b.y - Math.sin(b.ang) * s * 1.7;
      g.globalAlpha = 0.35; g.fillStyle = b.carry.col; g.beginPath(); g.arc(bx, by, 6.5 * k, 0, 7); g.fill();
      g.globalAlpha = 1; g.beginPath(); g.arc(bx, by, 2.6 * k, 0, 7); g.fill();
    }
  }
  g.restore();
}
function hexPath(g, r) { g.beginPath(); for (let i = 0; i < 6; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 3; g[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } g.closePath(); }
function drawStrands(g, t, fs) {
  const Q = COL.nodes[COL.queen], cx = Q.x, cy = Q.y;
  for (const s of COL.strands) {
    const age = t - s.t0, a = Math.min(1, age / 0.5) * Math.min(1, (9 - age) / 2) * Math.min(s.ra.fade, s.rb.fade);
    if (a <= 0.01) continue;
    const A = tokScreen(s.ra, s.ia), B = tokScreen(s.rb, s.ib), mx = (A.x + B.x) / 2, my = (A.y + B.y) / 2;
    if (S.ptr && Math.hypot(S.ptr.x - mx, S.ptr.y - my) < 34 && t - s.pl > 0.7) s.pl = t;      // a touch plucks it
    const vib = Math.sin((t - s.pl) * 26) * (REDUCE ? 3 : 8) * Math.exp(-(t - s.pl) * 3.2);
    const qx = mx + (cx - mx) * 0.22 + vib, qy = my + (cy - my) * 0.22 + 12 + vib * 0.5, grow = Math.min(1, age / 0.5);
    const ca = S.pal[s.ra.spec.col], cb = S.pal[s.rb.spec.col], gr = g.createLinearGradient(A.x, A.y, B.x, B.y);
    gr.addColorStop(0, ca); gr.addColorStop(1, cb);
    const curve = () => {
      const q1x = A.x + (qx - A.x) * grow, q1y = A.y + (qy - A.y) * grow, m1x = qx + (B.x - qx) * grow, m1y = qy + (B.y - qy) * grow;
      g.beginPath(); g.moveTo(A.x, A.y); g.quadraticCurveTo(q1x, q1y, q1x + (m1x - q1x) * grow, q1y + (m1y - q1y) * grow); g.stroke();
    };
    g.strokeStyle = gr; g.lineCap = 'round';
    g.globalAlpha = a * 0.22; g.lineWidth = 5; curve();
    g.globalAlpha = a; g.lineWidth = 1.2; curve();
    g.fillStyle = ca; g.beginPath(); g.arc(A.x, A.y, 2.4, 0, 7); g.fill();
    if (grow >= 1) {
      g.fillStyle = cb; g.beginPath(); g.arc(B.x, B.y, 2.4, 0, 7); g.fill();
      pillAt(g, 0.25 * A.x + 0.5 * qx + 0.25 * B.x, 0.25 * A.y + 0.5 * qy + 0.25 * B.y, s.lab, gr, fs, true);
    }
  }
  g.globalAlpha = 1;
}
function drawQueen(g, t, fs, k) {
  const p = S.pal, Q = COL.nodes[COL.queen], x = Q.x, y = Q.y, s = 8 * k;
  for (const d of COL.disp) {                                    // dispatch threads to the big spiders
    const R = d.R, age = t - d.t0, u = Math.min(1, age / 0.35), a = age < 0.35 ? 1 : Math.max(0, 1 - (age - 0.35) / 0.9);
    const ox = (R.wall - S.wallX) * S.W, tx = R.pane.x + ox + R.bx, ty = clamp(R.pane.y + R.by - R.view, R.pane.y, R.pane.y + R.pane.h);
    const col = p[R.spec.col];
    g.globalAlpha = 0.8 * a; g.strokeStyle = col; g.lineWidth = 1;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + (tx - x) * u, y + (ty - y) * u); g.stroke();
    if (u >= 1) { g.globalAlpha = a; g.beginPath(); g.arc(tx, ty, 3 + (1 - a) * 10, 0, 7); g.stroke(); }
  }
  g.save(); g.translate(x, y);
  g.globalAlpha = 0.22; g.fillStyle = p.violet; g.beginPath(); g.arc(0, 0, s * 3.2, 0, 7); g.fill();
  for (let i = 0; i < 2; i++) {                                    // the glow rings
    const r = s * (2.1 + i * 0.85), rot = t * (i ? -0.7 : 0.5);
    g.globalAlpha = 0.75 - i * 0.25; g.strokeStyle = i ? p.violet : p.head; g.lineWidth = 1.1;
    for (let j = 0; j < 3; j++) { g.beginPath(); g.arc(0, 0, r, rot + (j * Math.PI * 2) / 3, rot + (j * Math.PI * 2) / 3 + 1.25); g.stroke(); }
  }
  g.restore(); g.globalAlpha = 1;
  mini(g, x, y, s, p.head, p.card, t * 1.2, -Math.PI / 2 + Math.sin(t * 0.6) * 0.2, 0.7);
  const cyc = (t % 12) / 12;                                       // the next release / crawl: shown 7 s of every 12 (it sits over the pages)
  if (cyc < 0.6 || S.still) {
    const al = S.still ? 1 : Math.min(1, cyc / 0.05, (0.6 - cyc) / 0.05);
    g.globalAlpha = al;
    g.font = `600 ${fs}px ${SANS}`;
    const tw = g.measureText(COL.qText).width + 14, right = x + s * 3.4 + tw < S.W - 6, left = x - s * 3.4 - tw > 6;
    if (right || left) pillAt(g, right ? x + s * 3.4 : x - s * 3.4 - tw, y, COL.qText, COL.qCol || p.violet, fs, false);
    else pillAt(g, clamp(x - tw / 2, 6, S.W - tw - 6), y + s * 3.6 + fs * 0.6, COL.qText, COL.qCol || p.violet, fs, false);   // a phone: under the queen
    g.globalAlpha = 1;
  }
}
/* the queen's pill: crawler.json `schedule` [{t, what, spider}] (next one ahead), else the next high-impact event of the week, else tonight */
function etWhen(ms) {
  try {
    const f = (d, o) => new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: 'America/New_York' }, o)).format(d);
    const ymd = { year: 'numeric', month: '2-digit', day: '2-digit' }, d = new Date(ms), same = f(d, ymd) === f(new Date(), ymd);
    return (same ? '' : f(d, { weekday: 'short' }) + ' ') + f(d, { hour: 'numeric', minute: '2-digit' }).replace(':00', '').replace(/\s+/g, '').replace(/(AM|PM)$/, (m) => m.toLowerCase()) + ' ET';
  } catch (e) { return ''; }
}
function queenText() {
  const now = Date.now(), cut = (s, n) => (s.length > n ? s.slice(0, n - 1).trim() + '\u2026' : s);
  const up = COL.sched.map((x) => ({ x, ms: Date.parse(x.t) })).filter((o) => o.ms > now).sort((a, b) => a.ms - b.ms)[0];
  if (up) { COL.qCol = SPECIES[up.x.spider] ? S.pal[SPECIES[up.x.spider].col] : ''; COL.qText = `next: ${etWhen(up.ms)} ${cut(String(up.x.what || 'crawl'), 26)}`.replace(/\s+/g, ' '); return; }
  const ev = COL.news.filter((e) => e && /high/i.test(e.impact || '') && e.date).map((e) => ({ e, ms: Date.parse(`${e.date}T${e.time || '00:00'}:00-05:00`) }))
    .filter((o) => o.ms > now).sort((a, b) => a.ms - b.ms)[0];
  COL.qCol = '';
  if (ev) { COL.qText = `next: ${etWhen(ev.ms)} ${cut(String(ev.e.title || ''), 26)}`.replace(/\s+/g, ' '); return; }
  COL.qText = "next: tonight's crawl";
}

/* ---------------------------------------------------------------- the big catch: a doc with a `catches` entry comes on screen -> the
 * page dims around it, a silk burst, the catch pill flies to the vault. Once per doc per visit. */
function catchCheck(t) {
  if (S.catchFx || !S.catches.length || S.still) return;
  for (const R of S.R) {
    if (!R.doc || (S.focus >= 0 ? S.focus !== R.i : R.wall !== S.wall) || S.caught.has(R.doc.id) || t - R.docT < 2.5 || R.swap) continue;
    const c = S.catches.find((x) => x && x.doc === R.doc.id);
    if (!c) continue;
    S.caught.add(R.doc.id);
    S.catchFx = { R, c, t0: t };
    HUB.catches = (HUB.catches || 0) + 1;
    return;
  }
}
function drawCatch(g, t) {
  const F = S.catchFx;
  if (!F) return;
  const age = t - F.t0, R = F.R, p = S.pal, col = p[R.spec.col];
  if (age > 4 || !R.doc) { S.catchFx = null; filed(R.sp, ''); return; }
  const ox = S.focus >= 0 ? 0 : (R.wall - S.wallX) * S.W, P = R.pane, x0 = P.x + ox, y0 = P.y;
  const dim = Math.min(1, age / 0.4) * Math.min(1, (3.4 - age) / 0.5);
  if (dim > 0) {                                                   // the rest of the screen dims around the page
    g.save(); g.globalAlpha = 0.6 * dim; g.fillStyle = p.bg;
    g.beginPath(); g.rect(0, 0, S.W, S.H); if (g.roundRect) g.roundRect(x0, y0, P.w, P.h, 10); else g.rect(x0, y0, P.w, P.h); g.fill('evenodd');   // one path: the hole stays bright
    g.globalAlpha = dim; g.strokeStyle = col; g.lineWidth = 2; g.shadowColor = col; g.shadowBlur = 16; rr(g, x0, y0, P.w, P.h, 10); g.stroke();
    g.restore();
  }
  const cx = x0 + P.w / 2, cy = y0 + Math.min(P.h / 2, 160);
  if (age > 0.3 && age < 2.4) {                                    // the silk burst
    const u = Math.min(1, (age - 0.3) / 0.6), fade = Math.min(1, (2.4 - age) / 0.6), L = 14 + u * Math.min(P.w, P.h) * 0.6;
    g.lineWidth = 1;
    for (let i = 0; i < 18; i++) {
      const an = (i * Math.PI * 2) / 18 + 0.2;
      g.globalAlpha = 0.6 * fade; g.strokeStyle = i % 2 ? col : p.head;
      g.beginPath(); g.moveTo(cx + Math.cos(an) * 10, cy + Math.sin(an) * 10); g.lineTo(cx + Math.cos(an) * L, cy + Math.sin(an) * L); g.stroke();
    }
    g.globalAlpha = 1;
  }
  if (age > 0.5) {                                                 // the catch pill, then its flight to the vault
    const fs = clamp(S.W / 402, 1, 1.2) * 12, txt0 = 'Big catch: ' + String(F.c.text || ''), maxW = Math.min(P.w, S.W) - 24;
    g.font = `700 ${fs}px ${SANS}`;
    let txt = txt0; while (txt.length > 12 && g.measureText(txt).width + 16 > maxW) txt = txt.slice(0, -2);
    if (txt !== txt0) txt = txt.trim() + '\u2026';
    const vb = $('crVaultB'), vr = vb && !vb.hidden ? vb.getBoundingClientRect() : null;
    const E = vr && vr.width ? { x: vr.left + 22, y: vr.top + vr.height / 2 } : COL.nodes[COL.entry] || { x: 30, y: S.H - 60 };
    const u = clamp((age - 2.7) / 0.9, 0, 1), e = u * u * (3 - 2 * u);
    const x = cx + (E.x - cx) * e, y = cy + (E.y - cy) * e - Math.sin(Math.PI * e) * 90, sc = 1 - e * 0.75;
    const pop = Math.min(1, (age - 0.5) / 0.25);
    g.save(); g.translate(x, y); g.scale(sc * (0.6 + 0.4 * pop), sc * (0.6 + 0.4 * pop));
    const tw = g.measureText(txt).width + 18, hh = fs + 12;
    g.shadowColor = col; g.shadowBlur = 22; rr(g, -tw / 2, -hh / 2, tw, hh, hh / 2); g.fillStyle = p.card; g.fill();
    g.shadowBlur = 0; g.lineWidth = 1.6; g.strokeStyle = col; g.stroke();
    g.fillStyle = p.head; g.textBaseline = 'middle'; g.fillText(txt, -tw / 2 + 9, 0.5);
    if (F.c.why && u === 0) {
      const why = String(F.c.why).slice(0, 60);
      g.font = `500 ${fs * 0.85}px ${SANS}`;
      const ww = g.measureText(why).width + 14, wh = fs * 0.85 + 9;
      rr(g, -ww / 2, hh / 2 + 5, ww, wh, wh / 2); g.fillStyle = p.card; g.fill(); g.lineWidth = 1; g.strokeStyle = col; g.globalAlpha = 0.6; g.stroke(); g.globalAlpha = 1;
      g.fillStyle = p.head; g.textAlign = 'center'; g.fillText(why, 0, hh / 2 + 5 + wh / 2 + 0.5); g.textAlign = 'left';
    }
    g.textBaseline = 'alphabetic'; g.restore();
  }
}

/* ---------------------------------------------------------------- spider records (per device: localStorage 'scout.records.v1',
 * every access in try/catch): pages read, facts filed, fastest read (seconds at 1x) per species */
const REC_K = 'scout.records.v1';
function recLoad() {
  if (S.rec) return S.rec;
  let r = null;
  try { r = JSON.parse(localStorage.getItem(REC_K) || 'null'); } catch (e) { r = null; }
  S.rec = r && typeof r === 'object' && !Array.isArray(r) ? r : {};
  return S.rec;
}
function recRow(sp) { const r = recLoad(); return r[sp] && typeof r[sp] === 'object' ? r[sp] : (r[sp] = { pages: 0, facts: 0, fast: 0 }); }
function recAdd(sp, k, n) { if (S.still) return; const o = recRow(sp); o[k] = (Number(o[k]) || 0) + n; S.recDirty = true; }
function recFast(sp, sec) { if (S.still) return; const o = recRow(sp); o.fast = o.fast ? Math.min(o.fast, sec) : sec; S.recDirty = true; }
function recSave() {
  if (!S.recDirty) return;
  S.recDirty = false;
  try { localStorage.setItem(REC_K, JSON.stringify(S.rec)); } catch (e) { /* private mode: records last this visit */ }
}
const mmss = (sec) => { sec = Math.round(sec); return sec >= 60 ? `${Math.floor(sec / 60)}m ${String(sec % 60).padStart(2, '0')}s` : `${sec}s`; };
function recFill() {
  const ol = $('crRecL'), r = recLoad();
  ol.textContent = '';
  const rows = KINDS.map((k) => [k, r[k] || {}]).sort((a, b) => (Number(b[1].pages) || 0) - (Number(a[1].pages) || 0) || KINDS.indexOf(a[0]) - KINDS.indexOf(b[0]));
  let best = '', bf = 0;
  for (const [k, o] of rows) if (o.fast && (!bf || o.fast < bf)) { bf = o.fast; best = k; }
  for (const [k, o] of rows) {
    const sp = SPECIES[k], li = D.createElement('li'), i = D.createElement('i'), h = D.createElement('div'), b = D.createElement('b'), s = D.createElement('span');
    li.className = 'cr-ln-' + k + (k === best ? ' is-best' : '');
    b.textContent = sp.name; s.textContent = sp.reads; h.append(b, s);
    li.append(i, h);
    for (const [n, lab] of [[Number(o.pages) || 0, 'pages'], [Number(o.facts) || 0, 'facts'], [o.fast ? mmss(o.fast) : '\u2013', 'fastest']]) {
      const c = D.createElement('p'), v = D.createElement('b'), l = D.createElement('small');
      v.textContent = String(n); l.textContent = lab; c.append(v, l); li.append(c);
    }
    ol.append(li);
  }
  const tot = rows.reduce((a, [, o]) => a + (Number(o.pages) || 0), 0);
  $('crRecSub').textContent = tot ? `Kept on this device \u00b7 ${tot} pages read here` : 'Kept on this device. Every page a spider finishes counts.';
}
let recFrom = null;
function recOpen(e) { recFrom = e && e.currentTarget; recSave(); recFill(); $('crRec').hidden = false; try { $('crRecX').focus({ preventScroll: true }); } catch (x) { /* old Safari */ } }
function recClose() { $('crRec').hidden = true; try { (recFrom || $('crRecB')).focus({ preventScroll: true }); } catch (x) { /* fine */ } }

/* ---------------------------------------------------------------- the time-lapse: the day replayed fast (8x) with a scrubber, clock and counts */
function tlClock(k) {
  const m = /T(\d{2}):(\d{2})/.exec((S.data && S.data.asof) || ''), end = m ? +m[1] * 60 + +m[2] : 17 * 60, a = 6 * 60, b = end > a + 30 ? end : 22 * 60;
  const t = Math.round(a + (b - a) * clamp(k, 0, 1)), h = Math.floor(t / 60), mi = t % 60;
  return `${((h + 11) % 12) + 1}:${String(mi).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}
function tlStart() {
  if (S.tl) { tlEnd(); return; }
  if (S.focus >= 0) setMode(-1);
  S.tl = { k: 0, prev: S.speed, pages: 0, facts: 0, dur: 30, last: 0 };
  S.speed = 8; S.run = true;
  for (const R of S.R) { setDoc(R, R.doc, 0); place(R); }
  COL.strands = []; COL.marks = [];
  $('crTl').hidden = false; $('crReplay').setAttribute('aria-pressed', 'true');
  D.body.classList.add('cr-tlon');
  measure(); for (const R of S.R) geomHive(R);
  tlShow(); hud(true);
}
function tlEnd() {
  if (!S.tl) return;
  S.speed = S.tl.prev; S.tl = null;
  $('crTl').hidden = true; $('crReplay').setAttribute('aria-pressed', 'false');
  D.body.classList.remove('cr-tlon');
  measure(); for (const R of S.R) geomHive(R);
  hud(true);
}
function tlShow() {
  const T = S.tl;
  if (!T) return;
  $('crTlT').textContent = tlClock(T.k);
  const r = $('crTlR'); if (D.activeElement !== r) r.value = String(Math.round(T.k * 1000));
  $('crTlS').textContent = `${plural(T.pages, 'page', 'pages')} \u00b7 ${plural(T.facts, 'fact', 'facts')}`;
}
function tlScrub(k) {
  const T = S.tl;
  if (!T) return;
  T.k = clamp(k, 0, 1);
  const now = nowS();
  if (now - T.last < 0.12) return;                     // a drag: re-lay the pages at most ~8 times a second
  T.last = now;
  for (const R of S.R) { if (!R.L) continue; setDoc(R, R.doc, Math.floor(R.L.steps.length * T.k * 0.98)); place(R); }
  COL.strands = [];
  tlShow();
}

/* ---------------------------------------------------------------- walls: phone / tablet show 4 pages a wall, swiped left / right */
function wallDots() {
  const el = $('crWDots');
  if (!el) return;
  const show = S.walls > 1 && S.focus < 0;
  if (el.hidden === show) el.hidden = !show;
  if (!show) return;
  if (el.children.length !== S.walls) {
    el.textContent = '';
    for (let w = 0; w < S.walls; w++) {
      const b = D.createElement('button');
      b.type = 'button'; b.setAttribute('aria-label', `Wall ${w + 1} of ${S.walls}`);
      b.addEventListener('click', () => setWall(w));
      el.append(b);
    }
  }
  [...el.children].forEach((b, w) => b.setAttribute('aria-current', w === S.wall ? 'true' : 'false'));
}
function setWall(w) {
  w = clamp(w, 0, S.walls - 1);
  if (w === S.wall) return;
  S.wall = w; COL.strands = []; COL.marks = []; COL.disp = [];
  wallDots(); hud(true);
  if (S.still) { S.wallX = w; render(nowS()); }
}

/* ---------------------------------------------------------------- the controls */
let lastHud = '';
function hud(force) {
  const t = nowS();
  if (!force && t - S.hudT < 0.2) return;
  S.hudT = t;
  const F = S.focus >= 0 ? S.R[S.focus] : null;
  const figs = S.R.reduce((a, R) => a + R.figs, 0), obs = S.R.reduce((a, R) => a + R.obsN, 0);
  let st, docTxt, fN, oN;
  if (F) {
    const d = F.doc, ym = String(d.date || '').slice(0, 7);
    st = !S.run ? `paused \u00b7 ${d.short} ${ym}` : F.live ? `${F.spec.name.toLowerCase()} reading ${d.short} ${ym}` : `browsing ${d.short} ${ym}`;
    docTxt = d.short; fN = F.figs; oN = F.obsN;
  } else {
    st = S.tl ? 'replaying the day at 8x' : !S.run ? 'paused \u00b7 the hive' : `${S.R.length} spiders reading at once`;
    docTxt = 'HIVE'; fN = figs; oN = obs;
  }
  const onW = S.R.filter((R) => R.wall === S.wall);
  const lines = onW.map((R) => [R.spec.name, ` \u00b7 ${docLabel(R.doc)}`, ` \u00b7 ${metric(R)}`]);
  const key = [docTxt, fN, oN, st, S.run, F ? F.live : 1, S.speed, S.wall, onW.map((R) => R.sp).join(), lines.join('/')].join('|');
  if (key === lastHud) return;
  lastHud = key;
  $('crDoc').textContent = docTxt; $('crFig').textContent = String(fN); $('crObs').textContent = String(oN);
  $('crFigK').textContent = fN === 1 ? 'figure' : 'figures'; $('crObsK').textContent = oN === 1 ? 'observation' : 'observations';
  $('crStatus').textContent = st;
  const ul = ensureLines(onW.length);
  onW.forEach((R, i) => {
    const li = ul.children[i], sp = li.querySelectorAll('span'), cl = 'cr-ln cr-ln-' + R.sp;
    if (li.className !== cl) li.className = cl;
    lines[i].forEach((x, j) => { if (sp[j].textContent !== x) sp[j].textContent = x; });
  });
  D.body.classList.toggle('cr-paused', !S.run || (F && !F.live));
  const pb = $('crPause');
  pb.textContent = S.run ? 'Pause' : 'Play'; pb.setAttribute('aria-pressed', S.run ? 'false' : 'true');
  $('crLive').classList.toggle('is-on', S.run && (!F || F.live));
  for (const b of D.querySelectorAll('.cr-speed button')) b.setAttribute('aria-pressed', Number(b.dataset.s) === S.speed ? 'true' : 'false');
  wallDots();
  if (F) $('crJump').textContent = F.L.tabs.length > 0 ? 'Jump to statements' : 'Jump to the findings';
}
function ensureLines(n) {
  const ul = $('crLines');
  if (n == null) n = S.R.filter((R) => R.wall === S.wall).length;
  if (ul.children.length !== n) {
    ul.textContent = '';
    for (let j = 0; j < n; j++) {
      const li = D.createElement('li'); li.className = 'cr-ln'; li.appendChild(D.createElement('i'));
      const a = D.createElement('span'), b = D.createElement('span'), c = D.createElement('span');
      b.className = 'cr-ln-doc'; li.append(a, b, c); ul.appendChild(li);
    }
  }
  return ul;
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
  const R = S.R[S.focus];
  if (!R || !R.L) return;
  const L = R.L;
  let j = L.tabs.find((x) => x > R.step);
  if (j == null) j = L.tabs[0];
  if (j == null) { j = L.steps.findIndex((st, i) => i > R.step && st.k === 'o'); if (j < 0) j = L.steps.findIndex((st) => st.k === 'o'); }
  if (j == null || j < 0) return;
  R.step = j; R.dwell = 0.15; R.swing = { x: R.bx, y: R.by, t: nowS() }; R.live = true; S.run = true;
  const st = L.steps[j];
  if (st && st.k === 't') { R.cur = st.i; R.hopTok = st.i; }
  hud(true);
}
function back10() {
  const R = S.R[S.focus];
  if (!R || !R.L) return;
  const L = R.L;
  R.step = Math.max(0, R.step - Math.round((10 * S.speed) / (0.11 * R.spec.pace)));
  for (let s = R.step; s >= 0; s--) if (L.steps[s] && L.steps[s].k === 't') { R.cur = L.steps[s].i; R.hopTok = R.cur; break; }
  R.dwell = 0.1; R.live = true; R.swing = { x: R.bx, y: R.by, t: nowS() };
  hud(true);
}

/* hive <-> focus */
function place(R) {
  const k = R.L.toks[R.cur] || R.L.toks[0];
  R.bx = k.x + k.w / 2 - 12 * R.s; R.by = k.y + k.h * 0.55 + 28 * R.s; R.bvx = 0; R.bvy = 0; R.hop = null;
  initLegs(R);
}
function relayout(R) { const st = R.step; setDoc(R, R.doc, st); place(R); }
function setMode(i) {
  const prev = S.focus;
  S.focus = i;
  HUB.mode = i >= 0 ? 'focus' : 'hive';
  D.body.classList.toggle('cr-focus', i >= 0); D.body.classList.toggle('cr-hive', i < 0);
  $('crSay').classList.remove('is-on');
  if (i >= 0 && S.tl) tlEnd();
  wallDots();
  measure();
  if (i >= 0) { geomFocus(S.R[i]); relayout(S.R[i]); }
  else {
    for (const R of S.R) geomHive(R);
    if (prev >= 0 && S.R[prev]) { S.wall = S.R[prev].wall; S.wallX = S.wall; }
    S.wall = clamp(S.wall, 0, S.walls - 1); S.wallX = clamp(S.wallX, 0, S.walls - 1);
    wallDots(); measure();
    for (const R of S.R) { geomHive(R); if (R.i === prev || !R.L) relayout(R); }
  }
  hud(true);
  if (S.still) render(nowS());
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
let askFrom = null;
function openAsk(e) {
  askFrom = e && e.currentTarget;
  const j = S.data || {}, lr = j.learned || {};
  $('crLearned').textContent = `Learned ${lr.obs || 0} things from ${lr.docs || 0} documents since ${md(lr.since)}` +
    (lr.updated ? ` \u00b7 ${lr.updated} adapted tonight` : '') + ` \u00b7 last read ${md(String(j.asof || '').slice(0, 10))}`;
  $('crSheet').hidden = false;
  answer($('crQ').value);
  setTimeout(() => { try { $('crQ').focus({ preventScroll: true }); } catch (x) { /* old Safari */ } }, 60);
}
function closeAsk() { $('crSheet').hidden = true; (askFrom || $('crAsk')).focus(); }

function wire() {
  $('crPause').addEventListener('click', () => { S.run = !S.run; if (S.run && S.focus >= 0) S.R[S.focus].live = true; hud(true); });
  $('crBack').addEventListener('click', back10);
  $('crLive').addEventListener('click', () => { if (S.focus >= 0) S.R[S.focus].live = true; S.run = true; hud(true); });
  $('crJump').addEventListener('click', jump);
  $('crHiveB').addEventListener('click', () => setMode(-1));
  $('crAsk').addEventListener('click', openAsk);
  $('crAsk2').addEventListener('click', openAsk);
  $('crReplay').addEventListener('click', tlStart);
  $('crTlX').addEventListener('click', tlEnd);
  $('crTlR').addEventListener('input', (e) => tlScrub(Number(e.target.value) / 1000));
  $('crRecB').addEventListener('click', recOpen);
  $('crRecX').addEventListener('click', recClose);
  $('crRec').addEventListener('click', (e) => { if (e.target === $('crRec')) recClose(); });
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
    b.addEventListener('click', () => { if (S.tl) tlEnd(); S.speed = Number(b.dataset.s) || 1; store.set('scout.speed.v1', S.speed); hud(true); });
  }
  D.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !$('crSheet').hidden) { closeAsk(); return; }
    if (e.key === 'Escape' && !$('crRec').hidden) { recClose(); return; }
    if (e.key === 'Escape' && S.focus >= 0) { setMode(-1); return; }
    if (e.target && /INPUT|BUTTON|A/.test(e.target.tagName)) return;
    if (e.key === ' ') { e.preventDefault(); S.run = !S.run; hud(true); }
    if (S.focus < 0 && /^[1-8]$/.test(e.key) && S.R[+e.key - 1]) setMode(+e.key - 1);
    if (S.focus < 0 && e.key === 'ArrowRight') setWall(S.wall + 1);
    if (S.focus < 0 && e.key === 'ArrowLeft') setWall(S.wall - 1);
  });
  const ptr = (e) => { S.ptr = { x: e.clientX, y: e.clientY }; };
  cv.addEventListener('pointerleave', () => { S.ptr = null; });
  cv.addEventListener('pointerdown', (e) => {
    ptr(e);
    const R = S.focus >= 0 ? S.R[S.focus] : null;
    S.drag = { y: e.clientY, x: e.clientX, v: R ? R.view : 0, moved: false, ly: e.clientY, lt: nowS() };
    try { cv.setPointerCapture(e.pointerId); } catch (x) { /* fine */ }
  });
  cv.addEventListener('pointermove', (e) => {
    ptr(e);
    const d = S.drag, R = S.focus >= 0 ? S.R[S.focus] : null;
    if (!d) return;
    const dy = e.clientY - d.y, dx = e.clientX - d.x;
    if (!d.moved && Math.hypot(dy, dx) > 7) {
      d.moved = true;
      if (R) { R.live = false; R.drag = true; hud(true); } else if (S.walls > 1 && Math.abs(dx) > Math.abs(dy)) d.swipe = true;
    }
    if (d.swipe) { S.wallX = clamp(S.wall - dx / S.W, -0.25, S.walls - 0.75); d.dx = dx; return; }
    if (d.moved && R && R.L) {
      const minV = -R.top, maxV = Math.max(minV, R.L.H - (R.pane.h - R.bot)), tt = nowS();
      R.view = clamp(d.v - dy, minV, maxV);
      R.vv = -(e.clientY - d.ly) / Math.max(0.016, tt - d.lt); d.ly = e.clientY; d.lt = tt;
    }
  });
  const up = (e) => {
    const d = S.drag;
    S.drag = null;
    for (const R of S.R) R.drag = null;
    if (e.pointerType !== 'mouse') setTimeout(() => { if (!S.drag) S.ptr = null; }, 250);
    if (d && d.swipe) { const dx = d.dx || 0; if (Math.abs(dx) > Math.min(70, S.W * 0.16)) setWall(S.wall + (dx < 0 ? 1 : -1)); return; }
    if (d && !d.moved) tap(e.clientX, e.clientY);
  };
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', () => { S.drag = null; for (const R of S.R) R.drag = null; });
  let rz = 0;
  WIN.addEventListener('resize', () => {
    clearTimeout(rz);
    rz = setTimeout(() => { if (!S.R.length) return; setMode(S.focus); if (S.focus >= 0) return; for (const R of S.R) relayout(R); }, 160);
  });
  new MutationObserver(() => { S.pal = palette(); queenText(); for (const R of S.R) if (R.L) { R.L.bmp = null; if (visibleWall(R)) paint(R.L, R); } if (S.still) render(nowS()); })
    .observe(D.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
}
function tap(x, y) {
  if (S.focus < 0) {
    const R = S.R.find((r) => r.wall === S.wall && x >= r.pane.x && x <= r.pane.x + r.pane.w && y >= r.pane.y && y <= r.pane.y + r.pane.h);
    if (R) setMode(R.i);
    return;
  }
  const R = S.R[S.focus], L = R.L;
  if (!L) return;
  const dy = y + R.view;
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

/* ---------------------------------------------------------------- the vault (owner 12-19: "a spot in the bottom left where I can see
   everything it's collected", "make it creative ... maybe to the obsidian"; 12-19 PM: "the vault looks poorly made ... take your time,
   improve that to its best ability"). Bottom-left hex with the count; every observation a spider pops flies into it as a spark.
   Tap = THE HIVE: one honeycomb cell per fact in its spider's colour, laid out in slices around a core that holds the count (Filings,
   Fed, Yields, NQ; each source its own band, its name on the rim; cells caught live this visit glow), filled from the core outward on
   every open. Tap (phone) or point at (PC) a cell = read it, and the rest of that source lights up. Then the filters with their counts,
   every fact grouped by source (pointing at a row on a PC lights its cell), Copy for Obsidian and Save as .md (one note: properties,
   [[source]] links, #scout tags; on a phone Save opens the share sheet: Files, Obsidian). Phone: a full-height sheet that slides up;
   PC: one wide panel, the hive left and the facts right. Memory only: no account, no $, nothing that trades. */
const VAULT = { open: false, f: 'all', got: new Set(), pick: null, cells: [], byId: {}, labels: {}, hl: null, touched: false, shut: 0 };
const VGROUP = { all: 'All', scout: 'Filings', jumper: 'Fed', weaver: 'Yields', runner: 'NQ', hunter: 'Jobs, CPI', diver: 'Earnings', sentinel: 'Fed talk', courier: 'Auctions' };
const VORDER = ['scout', 'diver', 'jumper', 'sentinel', 'weaver', 'courier', 'hunter', 'runner'];
const SVGNS = () => (D.getElementById('crVaultG') || D.documentElement).namespaceURI;   // read from the vault's own <svg>: no address text here (no-CDN guard)
const vWide = () => { try { return matchMedia('(min-width: 900px)').matches; } catch (e) { return false; } };
function spOf(m) {
  const s = String((m && m.src) || ''), d = S.docs.find((x) => x.short === s);
  if (d) return spOfDoc(d);
  return /10-[QK]|8-K|SEC/.test(s) ? 'scout' : /FOMC|FED/i.test(s) ? 'jumper' : /UST|YIELD|TREAS/i.test(s) ? 'weaver' : 'runner'; }
function vaultItems() {
  return Object.values(S.mem).filter((m) => m && m.t)
    .sort((a, b) => String(b.d || '').localeCompare(String(a.d || '')) || String(a.src || '').localeCompare(String(b.src || '')));
}
function vaultCount() {
  const n = vaultItems().length, live = VAULT.got.size, b = $('crVaultB');
  $('crVaultN').textContent = String(n);
  $('crVaultK').textContent = live ? `+${live} live` : 'collected';
  b.setAttribute('aria-label', `The vault: ${n} things collected${live ? `, ${live} caught live this visit` : ''}. Open it`);
  if (VAULT.open) { vaultSub(); vaultMarks(); }
}
function vaultSub() {
  const lr = (S.data && S.data.learned) || {}, items = vaultItems(), src = new Set(items.map((m) => m.src)).size, nights = lr.nights || 1;
  const el = $('crVaultSub'), b = D.createElement('b');
  el.textContent = ''; b.textContent = `${items.length} facts`;
  el.append(b, D.createTextNode(` from ${src} sources \u00b7 ${nights} ${nights === 1 ? 'night' : 'nights'} of reading`));
  const lv = $('crVaultLive');
  if (lv) { lv.hidden = !VAULT.got.size; lv.textContent = `${VAULT.got.size} caught live`; }
}
function sv(tag, at) { const e = D.createElementNS(SVGNS(), tag); for (const k in at || {}) e.setAttribute(k, at[k]); return e; }
function vaultHex(x, y, r) {          // a pointy-top hexagon, like the vault button
  let d = '';
  for (let i = 0; i < 6; i++) { const a = (Math.PI / 3) * i - Math.PI / 2; d += `${i ? 'L' : 'M'}${(x + r * Math.cos(a)).toFixed(2)} ${(y + r * Math.sin(a)).toFixed(2)}`; }
  return d + 'Z';
}
function vaultSpots(R) {              // every cell within R rings of the core, swept clockwise from 12 o'clock (inner first on a tie)
  const out = [];
  for (let q = -R; q <= R; q++) {
    for (let r = Math.max(-R, -q - R); r <= Math.min(R, R - q); r++) {
      const k = Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)); if (!k) continue;
      const x = Math.sqrt(3) * (q + r / 2), y = 1.5 * r;
      let a = Math.atan2(x, -y); if (a < 0) a += Math.PI * 2;
      out.push({ k, x, y, a });
    }
  }
  return out.sort((A, B) => A.a - B.a || A.k - B.k);
}
function vaultBuild() {
  const svg = $('crVaultG'), gi = Object.fromEntries(VORDER.map((k, i) => [k, i])), U = 10;
  svg.textContent = '';
  const items = vaultItems().slice(0, 630)    // the newest 630 at most (14 rings); the list and the note keep every fact
    .sort((a, b) => gi[spOf(a)] - gi[spOf(b)] || String(a.src || '').localeCompare(String(b.src || '')) || String(b.d || '').localeCompare(String(a.d || '')));
  let R = 2; while (3 * R * (R + 1) < items.length && R < 14) R++;
  const spots = vaultSpots(R), defs = sv('defs'), glow = sv('filter', { id: 'crVGlow', x: '-60%', y: '-60%', width: '220%', height: '220%' });
  const blur = sv('feGaussianBlur', { stdDeviation: '2.2', result: 'b' }), mg = sv('feMerge');
  mg.append(sv('feMergeNode', { in: 'b' }), sv('feMergeNode', { in: 'SourceGraphic' })); glow.append(blur, mg);
  const core = sv('radialGradient', { id: 'crVCore', cx: '50%', cy: '36%', r: '72%' });
  core.append(sv('stop', { offset: '0', 'stop-color': '#FFFFFF', 'stop-opacity': '0.6' }), sv('stop', { offset: '0.55', 'stop-color': 'currentColor' }),
    sv('stop', { offset: '1', 'stop-color': 'currentColor', 'stop-opacity': '0.78' }));
  defs.append(glow, core);
  const cells = sv('g', { class: 'vcs' }), rim = sv('g', { class: 'vls', 'aria-hidden': 'true' }), src = {};
  VAULT.cells = []; VAULT.byId = {}; VAULT.labels = {}; VAULT.pick = null;
  let last = null, alt = 0, mx = U * 2, my = U * 2;
  spots.forEach((p, i) => {
    const m = items[i], x = p.x * U, y = p.y * U, el = sv('path', { d: vaultHex(x, y, U * 0.9) });
    mx = Math.max(mx, Math.abs(x) + U * 0.8); my = Math.max(my, Math.abs(y) + U);
    el.style.setProperty('--d', `${Math.round(p.k * 60 + (p.a / (Math.PI * 2)) * 160)}ms`);
    if (!m) { el.setAttribute('class', 've'); cells.append(el); return; }     // room still to fill
    const sp = spOf(m);
    if (m.src !== last) { alt ^= 1; last = m.src; }                           // neighbouring sources in one slice: two shades
    el.setAttribute('class', `vc sp-${sp}`); el.setAttribute('data-i', String(VAULT.cells.length));
    el.style.setProperty('--fo', Math.max(0.16, (alt ? 0.44 : 0.3) - p.k * 0.022).toFixed(3));
    const c = { m, sp, el, x, y, i: VAULT.cells.length, row: null };
    VAULT.cells.push(c); if (m.id) VAULT.byId[m.id] = c;
    const s = src[m.src] || (src[m.src] = { sp, sx: 0, sy: 0, r: 0 });
    s.sx += Math.sin(p.a); s.sy += Math.cos(p.a); s.r = Math.max(s.r, Math.hypot(x, y));
    cells.append(el);
  });
  const kg = sv('g', { class: 'vk' }), num = sv('text', { class: 'vkn', x: '0', y: '0.5' });
  num.textContent = String(items.length); if (items.length > 99) num.style.fontSize = '6.2px';
  kg.append(sv('path', { class: 'vkh', d: vaultHex(0, 0, U * 0.9) }), num);
  const rimAt = (a) => {                                                         // how far the hive reaches at this angle (any cell, filled or not)
    let r = 0;
    for (const p of spots) { let d = Math.abs(p.a - a); d = Math.min(d, Math.PI * 2 - d); if (d < 0.3) r = Math.max(r, Math.hypot(p.x, p.y) * U); }
    return r;
  };
  for (const [name, s] of Object.entries(src)) {                                // each source's name on the rim, at the middle of its band
    let a = Math.atan2(s.sx, s.sy); if (a < 0) a += Math.PI * 2;
    const sn = Math.sin(a), mid = Math.abs(sn) < 0.25, rad = Math.max(s.r, rimAt(a)) + U * (mid ? 1.25 : 1.05);
    const lx = sn * rad, ly = -Math.cos(a) * rad;
    const t = sv('text', { class: `vl sp-${s.sp}`, x: lx.toFixed(1), y: ly.toFixed(1), 'text-anchor': mid ? 'middle' : sn > 0 ? 'start' : 'end' });
    t.style.setProperty('--d', `${Math.round(R * 60 + 140)}ms`);
    t.textContent = String(name).split(/\s+/)[0].slice(0, 6);
    rim.append(t); VAULT.labels[name] = t;
    mx = Math.max(mx, Math.abs(lx) + (mid ? 13 : 26)); my = Math.max(my, Math.abs(ly) + 6);
  }
  VAULT.hl = sv('path', { class: 'vh', d: vaultHex(0, 0, U * 0.9) });
  svg.append(defs, cells, kg, rim, VAULT.hl);
  const W = Math.ceil(mx + 3), H = Math.ceil(my + 3);
  svg.setAttribute('viewBox', `${-W} ${-H} ${W * 2} ${H * 2}`);
  svg.setAttribute('aria-label', `The hive: ${items.length} facts from ${Object.keys(src).length} sources, one cell each in its spider's colour. Tap a cell to read it; every fact is also in the list.`);
}
function vaultVisible(c) { return !!c && (VAULT.f === 'all' || VAULT.f === c.sp); }
function vaultNear(e) {               // the cell under (or nearest to) a tap or the mouse, so the thin gaps between cells still count
  const g = $('crVaultG'), m = g.getScreenCTM && g.getScreenCTM(); if (!m || !g.createSVGPoint) return null;
  const p = g.createSVGPoint(); p.x = e.clientX; p.y = e.clientY;
  const q = p.matrixTransform(m.inverse());
  let best = null, bd = 11 * 11;
  for (const c of VAULT.cells) { if (!vaultVisible(c)) continue; const d = (c.x - q.x) ** 2 + (c.y - q.y) ** 2; if (d < bd) { bd = d; best = c; } }
  return best;
}
function vaultFirst() {
  const vis = VAULT.cells.filter(vaultVisible);
  return vis.find((c) => VAULT.got.has(c.m.id)) || vis[0] || null;
}
function vaultPick(c, how) {          // how: 'tap' | 'point' (a mouse) | 'auto'
  if (c && !vaultVisible(c)) return;
  if (how === 'tap') VAULT.touched = true;
  if (VAULT.pick !== c || how === 'auto') {
    VAULT.pick = c;
    for (const x of VAULT.cells) x.el.classList.toggle('is-src', !!c && x !== c && x.m.src === c.m.src);
    for (const [k, t] of Object.entries(VAULT.labels)) t.classList.toggle('is-src', !!c && k === c.m.src);
    for (const x of VAULT.cells) if (x.row) x.row.classList.toggle('is-pick', x === c);
    const hl = VAULT.hl;
    if (hl) {
      hl.setAttribute('class', 'vh');
      if (c) { hl.setAttribute('d', c.el.getAttribute('d')); void hl.getBoundingClientRect(); hl.setAttribute('class', `vh sp-${c.sp} is-on`); }
    }
  }
  vaultRead(c);
  if (c && how === 'tap' && c.row && vWide()) c.row.scrollIntoView({ block: 'nearest', behavior: REDUCE ? 'auto' : 'smooth' });
}
function vaultRead(c) {
  const out = $('crVaultPick');
  out.textContent = ''; out.className = c ? `cr-vread sp-${c.sp}` : 'cr-vread';
  if (!c) { const p = D.createElement('p'); p.className = 'cr-vnone'; p.textContent = 'Nothing here yet: the Scout fills this tonight.'; out.append(p); return; }
  const h = D.createElement('div'), i = D.createElement('i'), b = D.createElement('b'), s = D.createElement('span');
  h.className = 'cr-vrh'; b.textContent = c.m.src || 'Scout';
  s.textContent = `${VGROUP[c.sp]} \u00b7 first seen ${md(c.m.first || c.m.d) || 'tonight'}`;
  h.append(i, b, s);
  const live = VAULT.got.has(c.m.id);
  if (live || !VAULT.touched) {
    const e = D.createElement('em'); e.textContent = live ? 'caught live' : vWide() ? 'point at any cell' : 'tap any cell';
    if (!live) e.className = 'is-hint'; h.append(e);
  }
  const p = D.createElement('p'); p.textContent = c.m.t;
  out.append(h, p);
}
function vaultTabs() {
  const f = $('crVaultF'), n = { all: VAULT.cells.length };
  f.textContent = '';
  for (const c of VAULT.cells) n[c.sp] = (n[c.sp] || 0) + 1;
  for (const k of ['all', ...VORDER]) {
    if (k !== 'all' && !n[k]) continue;
    const x = D.createElement('button'), i = D.createElement('i'), b = D.createElement('b');
    x.type = 'button'; x.dataset.f = k; x.className = `sp-${k}`; x.setAttribute('aria-pressed', String(k === VAULT.f));
    b.textContent = String(n[k] || 0);
    x.append(i, D.createTextNode(VGROUP[k]), b);
    x.addEventListener('click', () => vaultFilter(k));
    f.append(x);
  }
}
function vaultFilter(f) {
  VAULT.f = f;
  for (const b of $('crVaultF').children) b.setAttribute('aria-pressed', String(b.dataset.f === f));
  for (const c of VAULT.cells) c.el.classList.toggle('is-off', !vaultVisible(c));
  for (const [k, t] of Object.entries(VAULT.labels)) t.classList.toggle('is-off', !vaultVisible(VAULT.cells.find((c) => c.m.src === k)));
  vaultList();
  vaultPick(vaultVisible(VAULT.pick) ? VAULT.pick : vaultFirst(), 'auto');
}
function vaultList() {
  const ol = $('crVaultL'), groups = [];
  ol.textContent = '';
  for (const c of VAULT.cells) {
    c.row = null;
    if (!vaultVisible(c)) continue;
    let G = groups[groups.length - 1];
    if (!G || G.src !== c.m.src) { G = { src: c.m.src, sp: c.sp, cells: [] }; groups.push(G); }
    G.cells.push(c);
  }
  const n = groups.reduce((t, G) => t + G.cells.length, 0);
  $('crVaultLH').textContent = `${n} ${VAULT.f === 'all' ? '' : VGROUP[VAULT.f] + ' '}${n === 1 ? 'fact' : 'facts'}, by source`;
  for (const G of groups) {
    const li = D.createElement('li'), h = D.createElement('div'), i = D.createElement('i'), b = D.createElement('b'), s = D.createElement('span'), e = D.createElement('em');
    li.className = `sp-${G.sp}`; h.className = 'cr-vgh';
    b.textContent = G.src || 'Scout'; s.textContent = VGROUP[G.sp];
    const day = G.cells.map((c) => c.m.d || '').sort().pop();
    e.textContent = `${G.cells.length} \u00b7 ${md(day) || ''}`.replace(/ \u00b7 $/, '');
    h.append(i, b, s, e);
    const ul = D.createElement('ul'); ul.className = 'cr-vfacts';
    for (const c of G.cells) {
      const r = D.createElement('li'), bt = D.createElement('button');
      bt.type = 'button'; bt.textContent = c.m.t;
      if (VAULT.got.has(c.m.id)) r.classList.add('is-got');
      if (c === VAULT.pick) r.classList.add('is-pick');
      bt.addEventListener('click', () => vaultPick(c, 'tap'));
      bt.addEventListener('pointerenter', (ev) => { if (ev.pointerType === 'mouse') vaultPick(c, 'point'); });
      r.append(bt); ul.append(r); c.row = r;
    }
    li.append(h, ul); ol.append(li);
  }
}
function vaultMarks() {               // caught live while the vault is open: its cell lights up where it sits
  for (const id of VAULT.got) {
    const c = VAULT.byId[id]; if (!c || c.el.classList.contains('is-got')) continue;
    c.el.classList.add('is-got'); if (c.row) c.row.classList.add('is-got');
    if (VAULT.pick === c) vaultRead(c);
  }
}
function vaultMd() {
  const items = vaultItems(), by = {}, day = S.asofDay || '';
  for (const m of items) (by[m.src] = by[m.src] || []).push(m);
  const keys = Object.keys(by).sort((a, b) => VORDER.indexOf(spOf(by[a][0])) - VORDER.indexOf(spOf(by[b][0])) || a.localeCompare(b));
  const out = ['---', 'type: scout-vault'];
  if (day) out.push(`date: ${day}`);
  out.push(`facts: ${items.length}`, `sources: ${keys.length}`, 'tags: [scout]', '---', '', `# Scout vault ${day}`.trim(), '',
    `${items.length} facts the Scout collected from ${keys.length} sources. #scout`, '');
  for (const src of keys) {
    const ms = by[src], grp = VGROUP[spOf(ms[0])];
    out.push(`## [[${src}]]`, `Group: [[${grp}]]`, '');
    for (const m of ms) out.push(`- ${m.t} (first seen ${m.first || m.d || '?'}) #scout/${grp.toLowerCase()}`);
    out.push('');
  }
  return out.join('\n');
}
function vaultSay(b, txt, back) { b.textContent = txt; clearTimeout(b._t); b._t = setTimeout(() => { b.textContent = back; }, 2600); }
async function vaultCopy() {
  const txt = vaultMd(), b = $('crVaultCopy');
  let ok = false;
  try { const cb = navigator.clipboard; if (!cb || !cb.writeText) throw new Error('no clip'); await cb.writeText(txt); ok = true; } catch (e) {
    try { const ta = D.createElement('textarea'); ta.value = txt; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;opacity:0;top:0'; D.body.append(ta); ta.select(); ok = D.execCommand('copy'); ta.remove(); } catch (e2) { ok = false; }
  }
  vaultSay(b, ok ? 'Copied: paste in Obsidian' : 'Copy blocked: use Save', 'Copy for Obsidian');
}
async function vaultSave() {          // a phone: the share sheet (Files, Obsidian); else a download
  const name = `scout-vault-${S.asofDay || 'today'}.md`, txt = vaultMd(), b = $('crVaultDl');
  if (!vWide() && navigator.share && navigator.canShare && typeof File === 'function') {
    try {
      const f = new File([txt], name, { type: 'text/markdown' });
      if (navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: 'Scout vault' }); return; }
    } catch (e) { if (e && e.name === 'AbortError') return; }
  }
  const a = D.createElement('a');
  a.href = URL.createObjectURL(new Blob([txt], { type: 'text/markdown' })); a.download = name;
  D.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  vaultSay(b, 'Saved', 'Save as .md');
}
function vaultOpen() {
  if (VAULT.open) return;
  clearTimeout(VAULT.shut);
  const s = $('crVault');
  VAULT.open = true; s.classList.remove('is-open'); s.hidden = false; $('crVaultB').setAttribute('aria-expanded', 'true');
  vaultBuild(); vaultMarks(); vaultTabs(); vaultSub(); vaultFilter(VAULT.f);
  for (const id of ['crVaultIn', 'crVaultMain', 'crVaultSide']) { const x = $(id); if (x) { x.scrollTop = 0; x.style.transform = ''; } }
  void s.offsetWidth; s.classList.add('is-open');
  const num = $('crVaultG').querySelector('.vkn'), n = VAULT.cells.length;
  if (num && !REDUCE && n > 1) {                                   // the count rises as the hive fills
    const t0 = performance.now(), dur = 620;
    const up = (t) => { if (!VAULT.open) return; const k = Math.min(1, (t - t0) / dur); num.textContent = String(Math.round(n * (1 - Math.pow(1 - k, 3)))); if (k < 1) requestAnimationFrame(up); };
    num.textContent = '0'; requestAnimationFrame(up);
  }
  try { $('crVaultX').focus({ preventScroll: true }); } catch (e) { $('crVaultX').focus(); }
}
function vaultClose() {
  if (!VAULT.open) return;
  const s = $('crVault');
  VAULT.open = false; s.classList.remove('is-open'); $('crVaultB').setAttribute('aria-expanded', 'false');
  VAULT.shut = setTimeout(() => { s.hidden = true; $('crVaultG').textContent = ''; }, REDUCE ? 0 : 380);
  try { $('crVaultB').focus({ preventScroll: true }); } catch (e) { $('crVaultB').focus(); }
}
function wireVault() {
  const b = $('crVaultB'); if (!b) return;
  b.hidden = false; vaultCount();
  b.addEventListener('click', vaultOpen);
  $('crVaultX').addEventListener('click', vaultClose);
  $('crVault').addEventListener('click', (e) => { if (e.target === $('crVault')) vaultClose(); });
  D.addEventListener('keydown', (e) => { if (e.key === 'Escape' && VAULT.open) vaultClose(); });
  const g = $('crVaultG');
  g.addEventListener('click', (e) => { const c = vaultNear(e); if (c) vaultPick(c, 'tap'); });
  g.addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse') return; const c = vaultNear(e); if (c) vaultPick(c, 'point'); });
  $('crVaultCopy').addEventListener('click', vaultCopy);
  $('crVaultDl').addEventListener('click', vaultSave);
  const box = $('crVaultIn');                                       // a phone: pull the sheet down from its top to close it, like any iPhone sheet
  let y0 = 0, dy = 0, t0 = 0, drag = 0;                             // drag: 0 no, 1 maybe, 2 pulling
  box.addEventListener('touchstart', (e) => {
    drag = !vWide() && e.touches.length === 1 && box.scrollTop <= 0 ? 1 : 0;
    y0 = e.touches[0].clientY; dy = 0; t0 = Date.now();
  }, { passive: true });
  box.addEventListener('touchmove', (e) => {
    if (!drag) return;
    dy = e.touches[0].clientY - y0;
    if (drag === 1) { if (dy < -4 || box.scrollTop > 0) { drag = 0; return; } if (dy < 10) return; drag = 2; }
    if (e.cancelable) e.preventDefault();
    box.style.transition = 'none'; box.style.transform = `translateY(${Math.max(0, dy - 10)}px)`;
  }, { passive: false });
  const let_go = () => {
    if (drag !== 2) { drag = 0; return; }
    drag = 0; box.style.transition = ''; box.style.transform = '';
    if (dy > 130 || (dy > 50 && Date.now() - t0 < 280)) vaultClose();
  };
  box.addEventListener('touchend', let_go); box.addEventListener('touchcancel', let_go);
}

/* ---------------------------------------------------------------- start */
async function start() {
  S.pal = palette();
  D.body.classList.add('cr-hive');
  measure();
  wire();
  const calm = REDUCE || D.documentElement.getAttribute('data-oly-tier') === 'off';
  const sp = Number(store.get('scout.speed.v1', calm ? 0.5 : 1));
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
  S.data = j; S.docs = j.docs;
  S.asofDay = String(j.asof || '').slice(0, 10);
  for (const m of j.memory || []) S.mem[m.id] = m;
  wireVault();
  // owner 12-19 ("the spiders aren't moving on my pc"): Windows' animation switch / effects off no longer freeze the hive, they calm it
  S.still = /[?&]still=1(&|$)/.test(WIN.location.search || '');
  const pos = store.get('scout.hive.v1', {}) || {};
  const np = Math.min(MAXP, S.docs.length), first = firstDocs(np);
  S.R = Array.from({ length: np }, (_, i) => mkReader(i));
  HUB.spiders = S.R.length;
  S.catches = Array.isArray(j.catches) ? j.catches.filter((c) => c && c.doc && c.text) : [];
  COL.sched = Array.isArray(j.schedule) ? j.schedule.filter((x) => x && x.t) : [];
  queenText();
  fetch('../../nq/news_week.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((nw) => {
    COL.news = (nw && Array.isArray(nw.events)) ? nw.events : []; queenText(); if (S.still) render(nowS());
  }).catch(() => { /* the fallback line stays */ });
  measure();
  for (const R of S.R) geomHive(R);
  wallDots(); measure();
  for (const R of S.R) {
    geomHive(R);
    const ps = pos['p' + R.i], had = ps && S.docs.find((d) => d.id === ps.id && d.hash === ps.h && !taken(d, R));
    const doc = had || (first[R.i] && !taken(first[R.i], R) ? first[R.i] : nextDoc(R));
    R.doc = doc;
    setDoc(R, doc, had ? ps.s : 0);
    if (S.still) setDoc(R, doc, Math.floor(R.L.steps.length * (R.sp === 'jumper' ? 0.6 : 0.35)));
    place(R);
  }
  ensureLines();
  Object.defineProperty(HUB, 'colony', { get: () => ({ babies: COL.babies.length, beads: COL.beads.length, filed: S.filed, strands: COL.strands.map((x) => x.lab),
    nodes: COL.nodes.length, queen: COL.qText, walls: S.walls, wall: S.wall, catches: HUB.catches || 0, replay: !!S.tl }) });
  colonyBuild();
  hud(true);
  const loop = () => {
    const t = nowS();
    let dt = t - S.t;
    S.t = t;
    if (held()) return;                                   // an intro film is over the page: nobody sees this frame
    dt = clamp(dt, 0, 0.1);
    for (const R of S.R) tick(R, t, dt);
    if (!(S.drag && S.drag.swipe)) {
      S.wallX += (S.wall - S.wallX) * (1 - Math.exp(-dt * 9));
      if (Math.abs(S.wallX - S.wall) < 0.002) {
        S.wallX = S.wall;
        if (PHONE) for (const R of S.R) if (R.wall !== S.wall && R.L && R.L.bmp && S.focus !== R.i) R.L.bmp = null;   // phone memory: one wall painted
      }
    }
    if (S.focus < 0) stepColony(t, dt);
    catchCheck(t);
    if (S.tl) { if (S.run) S.tl.k += dt / S.tl.dur; tlShow(); if (S.tl.k >= 1) tlEnd(); }
    if (S.sayT && t > S.sayT) { S.sayT = 0; $('crSay').classList.remove('is-on'); }
    if (t - S.saveT > 2) {
      S.saveT = t;
      const o = {};
      for (const R of S.R) if (R.doc) o['p' + R.i] = { id: R.doc.id, h: R.doc.hash, s: R.step };
      store.set('scout.hive.v1', o);
      recSave();
    }
    if (t - (S.qT || 0) > 30) { S.qT = t; queenText(); }
    hud();
    render(t);
    HUB.frames++;
    if (HUB.frames > 2) HUB.ready = true;
  };
  WIN.addEventListener('pagehide', recSave);
  if (S.still) {          // ?still=1 (posters, tests): one still frame of the hive mid-read, redrawn on theme / mode change
    seedStill();
    render(nowS());
    HUB.frames = 1; HUB.ready = true;
    for (const R of S.R) HUB.read.figures += R.figs;
    return;
  }
  if (PERF && PERF.raf) PERF.raf(() => { loop(); }, { always: true });
  else { const f = () => { loop(); requestAnimationFrame(f); }; requestAnimationFrame(f); }
}
/* the poster / still frame: a few beads on the gutters, one strand between two pages, the colony spread out */
function seedStill() {
  colonyBuild();
  S.still = false;
  const on = S.R.filter((R) => R.wall === S.wall && R.caught.length);
  try {
    on.slice(0, 3).forEach((R, j) => colonyMark(R, R.caught[R.caught.length - 1 - j], '', true));
    COL.lastStrand = -9;
    if (on.length > 1) colonyMark(on[on.length - 1], on[on.length - 1].caught[0], '', false);
    for (let f = 0; f < 50; f++) stepColony(f / 30, 1 / 30);
    for (const s2 of COL.strands) s2.t0 = nowS() - 2;
  } finally { S.still = true; }
}
start().catch((e) => { HUB.error = String((e && e.message) || e); });
