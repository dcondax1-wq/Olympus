/* JARVIS HUD (night-jarvis 2026-12-13, owner: "Jarvis should look like actual Jarvis"). An ORIGINAL holographic heads-up display drawn on
 * ONE 2D canvas: a glowing reactor-like core, concentric rings with tick marks and segmented arcs turning slowly, a radar sweep, a waveform
 * ring that moves while Jarvis listens or speaks, and four live arcs with thin mono panels: Zlarior 50K (room + $ to pass), ATLAS ($ to its
 * first payout), the bots (armed / running) and what is next (the entry window or the next high-impact news). Ice blue on black with the
 * Olympus gold as the accent. No library, no copied art, no logos.
 *
 * Phone first: the rings / ticks / sweep / core are drawn ONCE into small sprites and only rotated per frame (drawImage), no canvas blur,
 * 30 frames a second at most, nothing drawn while the page is hidden or the HUD is off screen; prefers-reduced-motion (or Jarvis's 3D
 * effects Off) = one still frame, redrawn only when the numbers or the state change.
 * Under an intro film (renaissance/intro.js puts oly-intro-on on <html>, 9 s at most) it draws one frame, then holds still until the
 * film ends, so the film gets the phone's frames (12-18).
 *
 *   import { mountHud, dataOf } from './hud.js';
 *   const h = mountHud(hostEl, { compact: false });      // h.setState('idle'|'listening'|'thinking'|'speaking'), h.setLevel(0..1),
 *   h.setData(dataOf(renModel)), h.destroy(), h.frames (frames drawn: tests read it), h.motion ('on' | 'off')
 * Live numbers: the page's 'ren:data' event (renaissance/ren-live.js, the same model Trading / MFFU show) is picked up by itself. */

// the colours: dark = ice blue on black with the Olympus gold; light mode in the full JARVIS app (html[data-theme-own][data-scheme="light"], the
// light / dark switch, owner 2026-12-17) = the same HUD in daylight, deep JARVIS blue and a dark gold on a white panel (the compact HUD on
// renaissance/more.html stays the dark screen in both modes). Read from hud.css (--hi / --hd / --hg / --hm / --hr, --hc the core's
// hot centre, --hk how much stronger a faint line is drawn on white), so a page can retint the HUD; these copies stand in until hud.css is there.
const DARK = { hi: '#5fd6ff', hd: '#2aa8ff', hg: '#4baff1', hm: '#77db89', hr: '#ff6b6b', hc: '#e6faff', hk: 1 };
const LIGHT = { hi: '#0b6aa6', hd: '#0b4f8a', hg: '#00538a', hm: '#12733a', hr: '#c0262d', hc: '#ffffff', hk: 1.3 };
function paletteOf(el) {
  const light = typeof document !== 'undefined' && document.documentElement.matches('[data-theme-own][data-scheme="light"]'), base = light ? LIGHT : DARK, out = Object.assign({}, base);
  try {
    const cs = getComputedStyle(el), hex = (k) => { const v = cs.getPropertyValue('--' + k).trim(); return /^#[0-9a-f]{6}$/i.test(v) ? v : ''; };
    for (const k of ['hi', 'hd', 'hg', 'hm', 'hr', 'hc']) out[k] = hex(k) || base[k];
    const k = parseFloat(cs.getPropertyValue('--hk')); if (k > 0 && k < 3) out.hk = k;
  } catch (e) { /* the built-in copy */ }
  return out;
}
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const TAU = Math.PI * 2;
function usd0(x, sign) { const v = num(x); if (v == null) return '—'; const a = Math.round(Math.abs(v)); return (v < 0 && a ? '-' : sign && v > 0 && a ? '+' : '') + '$' + a.toLocaleString('en-US'); }

/** the HUD's numbers from the dashboards' live model (renaissance/ren-live.js model()): never invented; missing = '—' */
export function dataOf(m) {
  const M = isObj(m) ? m : {}, lit = M.lit, atl = M.atlas, ops = isObj(M.ops) ? M.ops : {}, arm = isObj(ops.armed) ? ops.armed : {}, pc = isObj(M.pc) ? M.pc : {};
  const bot = (typeof window !== 'undefined' && window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior';
  const arcs = [];
  arcs.push(lit ? { k: 'z', label: `${bot.toUpperCase()} 50K`, v: num(lit.room) != null ? clamp(lit.room / 2000, 0, 1) : 0, mark: num(lit.toGo) != null ? clamp(1 - lit.toGo / 3000, 0, 1) : null,
    big: usd0(lit.balance), sub: `${usd0(lit.toGo)} to pass · ${usd0(lit.room)} room`, tone: num(lit.room) != null && lit.room < 600 ? 'warn' : 'ok' }
    : { k: 'z', label: `${bot.toUpperCase()} 50K`, v: 0, big: '—', sub: 'waiting for the PC', tone: 'off' });
  arcs.push(atl ? { k: 'a', label: 'ATLAS FUNDED', v: num(atl.profit) != null ? clamp(atl.profit / 1350, 0, 1) : 0, big: usd0(atl.profit, true), sub: `${usd0(atl.toGo)} to 1st payout`, tone: 'gold' }
    : { k: 'a', label: 'ATLAS FUNDED', v: 0, big: '—', sub: 'waiting for the PC', tone: 'off' });
  // 12-18 (owner: no old 'HEADS UP, no signal from the PC' alarm): a planned PC-off day (pc_off.json, ren-live's pc.planned) reads calm grey
  // 'PC OFF' / 'PC off (your choice)', never the red DOWN; a DOWN / OFF report from the PC itself still reads DOWN (ren-live decides)
  const down = pc.state === 'down', planned = down && pc.planned === true, armTxt = arm.paused ? `until ${arm.paused}` : num(arm.n) != null && num(arm.of) ? `${arm.n}/${arm.of} armed` : 'armed: no word';   // day-1222-f-truth: the entry pause (ren-live ops)
  // 12-19: the bot server up with NinjaTrader shut is not 'LIVE' (no order can reach MFFU): grey on a shut market / day off, red otherwise
  const ntOff = !down && pc.state === 'flat' && pc.nt === false;
  arcs.push({ k: 'b', label: 'BOTS', v: ntOff ? 0 : num(arm.n) != null && num(arm.of) ? clamp(arm.n / arm.of, 0, 1) : pc.state === 'flat' || pc.state === 'trade' ? 1 : 0,
    big: planned ? 'PC OFF' : down ? 'DOWN' : pc.state === 'trade' ? 'IN TRADE' : ntOff ? 'NT CLOSED' : pc.state === 'flat' ? (arm.paused ? 'PAUSED' : 'LIVE') : '—', sub: down ? String(pc.label || 'PC silent') : armTxt,
    tone: planned ? 'off' : down ? 'bad' : ntOff ? (pc.marketOpen === false || pc.offDay === true ? 'off' : 'bad') : pc.state === 'none' ? 'off' : 'ok' });
  const lw = isObj(M.cards) && isObj(M.cards.lit) && M.cards.lit.window ? M.cards.lit.window : null, ev = Array.isArray(M.events) ? M.events.find((e) => e && e.kind === 'news') : null;
  const nextTxt = lw && lw.open ? String(lw.text).replace(/^entry window /, '').replace(/ ET$/, ' ET') : ev ? `${String(ev.title).replace(/\s*\(.*\)$/, '').slice(0, 22)} ${ev.dayLc === 'today' ? ev.at : ev.wd + ' ' + ev.at}` : lw ? String(lw.text).replace(/^next entry window /, '') : '—';
  const hasDay = !!(M.today && M.today.text && M.today.text !== '-') && !(arm.paused && ev && !num(M.today.v));   // 12-25: paused = no '$0 today', the next event leads
  arcs.push(hasDay || !ev ? { k: 'n', label: lw && lw.open ? 'WINDOW OPEN' : 'NEXT', v: lw && lw.open ? 1 : 0.35, big: hasDay ? M.today.text : '—', sub: `today · ${nextTxt}`.slice(0, 44), tone: 'ice' }
    : { k: 'n', label: 'NEXT', v: 0.35, big: `${ev.wd || ''} ${ev.dayLc === 'today' ? 'today' : ''}`.trim() || '—', sub: `${String(ev.title).replace(/\s*\(.*\)$/, '').slice(0, 26)} ${ev.at || ''}`.trim(), tone: 'ice' });   // 12-25: no day total = the next event leads, never a bare dash
  const h = (() => { try { return +new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', hour12: false }).format(new Date()) % 24; } catch (e) { return new Date().getHours(); } })();
  const greet = h < 5 ? 'Good evening' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  const c7 = pc.state !== 'trade' && isObj(M.k7) && isObj(M.k7.card) && M.k7.card.now ? M.k7.card : null;       // a last day to trade, today or tomorrow, first (ren-live k7Card)
  const boot = c7 ? `${greet}. ${c7.t}. ${c7.s}` : planned ? `${greet}. PC off today (your choice): the bots rest.` : !M.has ? `${greet}. Waiting for the PC's first report.` : down ? `${greet}. ${pc.label || 'PC silent'}: check the PC.` : ntOff ? `${greet}. NinjaTrader is closed: no trades${pc.marketOpen === false ? ' (market shut)' : ''}.` : pc.age != null && pc.age > 20 * 60 ? `${greet}. Systems online · PC report is ${Math.round(pc.age / 60)} min old.` : `${greet}. All systems online.`;
  const px = M.nq && num(M.nq.price) != null ? M.nq.price : null;
  return { arcs, boot, price: px != null ? px.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—', level: down && !planned ? 'bad' : 'ok', has: !!M.has };
}

function sprite(size, draw) { const c = document.createElement('canvas'); c.width = c.height = Math.max(2, Math.round(size)); const g = c.getContext('2d'); g.translate(c.width / 2, c.height / 2); draw(g, c.width / 2); return c; }
function rgba(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`; }

export function mountHud(host, opts) {
  const o = opts || {};
  if (!host || typeof document === 'undefined') return null;
  host.classList.add('jhud'); if (o.compact) host.classList.add('jhud-compact');
  host.textContent = '';
  const stage = document.createElement('div'); stage.className = 'jhud-stage';
  const cv = document.createElement('canvas'); cv.className = 'jhud-cv'; cv.setAttribute('aria-hidden', 'true');
  const mid = document.createElement('div'); mid.className = 'jhud-mid';
  const midK = document.createElement('span'); midK.className = 'jhud-k'; midK.textContent = 'NQ';
  const midV = document.createElement('b'); midV.className = 'jhud-v'; midV.textContent = '—';
  const midS = document.createElement('span'); midS.className = 'jhud-s'; midS.textContent = 'STANDBY';
  mid.append(midK, midV, midS);
  const panels = document.createElement('div'); panels.className = 'jhud-panels';
  const P = {};
  for (const k of ['z', 'a', 'b', 'n']) {
    const p = document.createElement('div'); p.className = 'jhud-p jhud-p-' + k; p.dataset.k = k;
    const l = document.createElement('span'); l.className = 'jhud-pl'; const v = document.createElement('b'); v.className = 'jhud-pv'; const s = document.createElement('span'); s.className = 'jhud-ps';
    p.append(l, v, s); panels.appendChild(p); P[k] = { p, l, v, s };
  }
  const boot = document.createElement('p'); boot.className = 'jhud-boot'; boot.setAttribute('aria-live', 'polite');
  const bootT = document.createElement('span'); bootT.className = 'jhud-bt'; const caret = document.createElement('i'); caret.className = 'jhud-caret'; caret.setAttribute('aria-hidden', 'true');
  boot.append(bootT, caret);
  stage.append(cv, mid, panels);
  host.append(stage, boot);
  const g = cv.getContext('2d');
  const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.fx === 'off'; } catch (e) { return false; } };
  const H = { frames: 0, motion: reduced() ? 'off' : 'on', state: 'idle', level: 0, data: null, setState, setLevel, setData, destroy, draw: () => paint(performance.now()) };
  let S = 0, dpr = 1, spr = null, raf = 0, last = 0, t0 = performance.now(), onScreen = true, dead = false, lvl = 0, extLvlT = 0, bootTimer = 0;
  let ICE = DARK.hi, DEEP = DARK.hd, GOLD = DARK.hg, RED = DARK.hr, HOT = DARK.hc, K = 1;
  const al = (a) => Math.min(1, a * K);                                 // a faint line: stronger on a white panel
  function palette() { const p = paletteOf(host); ICE = p.hi; DEEP = p.hd; GOLD = p.hg; RED = p.hr; HOT = p.hc; K = p.hk; }

  function build() {
    palette();
    const r = cv.getBoundingClientRect(); const side = Math.max(120, Math.min(r.width, r.height || r.width));
    dpr = Math.min(2, window.devicePixelRatio || 1); S = side;
    cv.width = Math.round(r.width * dpr); cv.height = Math.round((r.height || r.width) * dpr);
    const R = side * dpr / 2;
    spr = {
      ticks: sprite(R * 2, (c, rr) => {   // the tick ring: 180 ticks, every 15th long, every 45th gold
        for (let i = 0; i < 180; i++) {
          const a = i / 180 * TAU, long = i % 15 === 0, ro = rr * 0.955, ri = ro - (long ? rr * 0.05 : rr * 0.022);
          c.strokeStyle = i % 45 === 0 ? GOLD : rgba(ICE, al(long ? 0.8 : 0.35)); c.lineWidth = (long ? 2 : 1) * dpr;
          c.beginPath(); c.moveTo(Math.cos(a) * ri, Math.sin(a) * ri); c.lineTo(Math.cos(a) * ro, Math.sin(a) * ro); c.stroke();
        }
        c.strokeStyle = rgba(ICE, al(0.25)); c.lineWidth = dpr; c.beginPath(); c.arc(0, 0, rr * 0.985, 0, TAU); c.stroke();
      }),
      segs: sprite(R * 2, (c, rr) => {   // the segmented ring: 12 arcs of two lengths, a thin inner trace
        for (let i = 0; i < 12; i++) {
          const a0 = i / 12 * TAU + 0.05, a1 = a0 + (i % 3 === 0 ? 0.42 : 0.24);
          c.strokeStyle = rgba(i % 3 === 0 ? ICE : DEEP, al(i % 3 === 0 ? 0.85 : 0.55)); c.lineWidth = (i % 3 === 0 ? 5 : 3) * dpr;
          c.beginPath(); c.arc(0, 0, rr * 0.86, a0, a1); c.stroke();
        }
        c.setLineDash([2 * dpr, 6 * dpr]); c.strokeStyle = rgba(ICE, al(0.4)); c.lineWidth = dpr; c.beginPath(); c.arc(0, 0, rr * 0.8, 0, TAU); c.stroke(); c.setLineDash([]);
      }),
      sweep: sprite(R * 2, (c, rr) => {   // the radar wedge: 48 thin slices fading out behind the beam
        const n = 48, span = 0.9;
        for (let i = 0; i < n; i++) { c.fillStyle = rgba(ICE, al(0.16) * (1 - i / n)); c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, rr * 0.62, -i * span / n - span / n, -i * span / n); c.closePath(); c.fill(); }
        c.strokeStyle = rgba(ICE, al(0.7)); c.lineWidth = 1.5 * dpr; c.beginPath(); c.moveTo(0, 0); c.lineTo(rr * 0.62, 0); c.stroke();
      }),
      grid: sprite(R * 2, (c, rr) => {   // the radar grid: rings + crosshair
        c.strokeStyle = rgba(ICE, al(0.13)); c.lineWidth = dpr;
        for (const f of [0.22, 0.38, 0.5, 0.62]) { c.beginPath(); c.arc(0, 0, rr * f, 0, TAU); c.stroke(); }
        c.beginPath(); c.moveTo(-rr * 0.64, 0); c.lineTo(rr * 0.64, 0); c.moveTo(0, -rr * 0.64); c.lineTo(0, rr * 0.64); c.stroke();
      }),
      core: sprite(R * 0.6, (c, rr) => {   // the core: a hot white-blue centre, a ring of 10 cells, a soft halo
        const halo = c.createRadialGradient(0, 0, 0, 0, 0, rr); halo.addColorStop(0, rgba(HOT, 1)); halo.addColorStop(0.18, rgba(ICE, 0.95)); halo.addColorStop(0.45, rgba(DEEP, 0.35)); halo.addColorStop(1, 'rgba(0,0,0,0)');
        c.fillStyle = halo; c.beginPath(); c.arc(0, 0, rr, 0, TAU); c.fill();
        for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; c.fillStyle = rgba(ICE, al(0.55)); c.beginPath(); c.arc(0, 0, rr * 0.56, a + 0.06, a + TAU / 10 - 0.06); c.arc(0, 0, rr * 0.42, a + TAU / 10 - 0.08, a + 0.08, true); c.closePath(); c.fill(); }
        c.strokeStyle = rgba(GOLD, 0.9); c.lineWidth = 1.5 * dpr; c.beginPath(); c.arc(0, 0, rr * 0.62, 0, TAU); c.stroke();
      }),
    };
  }

  function arc(c, cx, cy, r, a0, span, v, color, w) {
    c.lineCap = 'butt'; c.strokeStyle = rgba(ICE, al(0.12)); c.lineWidth = w; c.beginPath(); c.arc(cx, cy, r, a0, a0 + span); c.stroke();
    if (v > 0) { c.strokeStyle = color; c.lineWidth = w; c.beginPath(); c.arc(cx, cy, r, a0, a0 + span * clamp(v, 0, 1)); c.stroke(); }
    c.strokeStyle = rgba(ICE, al(0.5)); c.lineWidth = 1 * dpr; c.beginPath(); c.arc(cx, cy, r + w * 0.9, a0, a0 + span); c.stroke();
  }
  function paint(now) {
    if (!spr) build();
    const W = cv.width, Hh = cv.height, cx = W / 2, cy = Hh / 2, R = Math.min(W, Hh) / 2, t = (now - t0) / 1000, move = H.motion === 'on';
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, Hh);
    const rot = (img, a, scale) => { const s = (scale || 1) * R * 2; g.save(); g.translate(cx, cy); g.rotate(a); g.drawImage(img, -s / 2, -s / 2, s, s); g.restore(); };
    const busy = H.state === 'thinking' ? 2.4 : 1;
    rot(spr.grid, 0);
    rot(spr.sweep, move ? t * 1.05 : -0.6, 1);
    rot(spr.ticks, move ? t * 0.035 * busy : 0);
    rot(spr.segs, move ? -t * 0.09 * busy : 0.3, 0.98);
    // the live arcs: four quarters between the rings (Zlarior room + a gold pass mark, ATLAS to payout, bots armed, the window)
    const D = H.data, rA = R * 0.7, w = Math.max(4, R * 0.035), Q = TAU / 4, gap = 0.16;
    const col = { ok: ICE, gold: GOLD, warn: GOLD, bad: RED, ice: DEEP, off: rgba(ICE, al(0.25)) };
    if (D) D.arcs.forEach((a, i) => {
      const a0 = -Math.PI * 0.75 + i * Q - (Q - gap) / 2;      // quarters centred on the corners: top-left, top-right, bottom-right, bottom-left
      arc(g, cx, cy, rA, a0, Q - gap, a.v, col[a.tone] || ICE, w);
      if (a.mark != null) { const am = a0 + (Q - gap) * a.mark; g.strokeStyle = GOLD; g.lineWidth = 2 * dpr; g.beginPath(); g.moveTo(cx + Math.cos(am) * (rA - w), cy + Math.sin(am) * (rA - w)); g.lineTo(cx + Math.cos(am) * (rA + w * 1.6), cy + Math.sin(am) * (rA + w * 1.6)); g.stroke(); }
    });
    // the waveform ring: 72 bars around the core; they follow the voice level while Jarvis listens / speaks, breathe a little at rest
    const live = H.state === 'listening' || H.state === 'speaking';
    const target = live ? Math.max(H.level, move ? 0.25 + 0.25 * Math.abs(Math.sin(t * 7)) * (H.level ? 0.3 : 1) : 0.4) : H.state === 'thinking' ? 0.18 : 0.06;
    lvl += (target - lvl) * (move ? 0.25 : 1);
    const rw = R * 0.36, bars = 72;
    g.strokeStyle = H.state === 'speaking' ? rgba(GOLD, 0.9) : rgba(ICE, al(0.85)); g.lineWidth = Math.max(1.5, R * 0.008); g.beginPath();
    for (let i = 0; i < bars; i++) {
      const a = i / bars * TAU, n = move ? 0.5 + 0.5 * Math.sin(i * 1.7 + t * (live ? 9 : 2)) * Math.cos(i * 0.6 - t * (live ? 5 : 1)) : 0.5 + 0.5 * Math.sin(i * 1.7);
      const len = R * (0.012 + lvl * 0.13 * (0.35 + 0.65 * Math.abs(n)));
      g.moveTo(cx + Math.cos(a) * rw, cy + Math.sin(a) * rw); g.lineTo(cx + Math.cos(a) * (rw + len), cy + Math.sin(a) * (rw + len));
    }
    g.stroke();
    // the core: a slow pulse (faster while thinking), its cells turning
    const pulse = 1 + (move ? 0.035 * Math.sin(t * (H.state === 'thinking' ? 6 : 2)) : 0) + lvl * 0.08;
    g.globalAlpha = 0.95; rot(spr.core, move ? t * 0.4 : 0, 0.3 * pulse); g.globalAlpha = 1;
    H.frames++;
  }
  // 12-15 jvclean (VISUAL_QUALITY_GAP fix 3): the HUD rides OlyPerf's ONE shared loop (olympus/perf.js) instead of its own
  // requestAnimationFrame; it already stops off screen / hidden / reduced motion; before perf.js has loaded, a plain frame
  const nextF = (f) => { const P = window.OlyPerf; return P && P.frame ? P.frame(f, host) : requestAnimationFrame(f); };
  const stopF = (r) => { if (typeof r === 'function') r(); else if (r) cancelAnimationFrame(r); };
  const held = () => document.documentElement.classList.contains('oly-intro-on');   // an intro film is over the page
  function loop(now) {
    raf = 0; if (dead) return;
    if (H.motion !== 'on' || document.hidden || !onScreen) return;
    if (now - last >= 32) { last = now; paint(now); }
    if (H.frames && held()) return;              // one frame drawn; the film's end (the class going away, mo below) kicks it again
    raf = nextF(loop);
  }
  const kick = () => { if (!dead && !raf && H.motion === 'on' && !document.hidden && onScreen) raf = nextF(loop); };
  function redraw() { if (H.motion !== 'on') paint(performance.now()); else kick(); }
  function setState(s) {
    H.state = ['idle', 'listening', 'thinking', 'speaking', 'alert'].includes(s) ? s : 'idle';
    host.dataset.state = H.state; midS.textContent = { idle: 'STANDBY', listening: 'LISTENING', thinking: 'THINKING', speaking: 'SPEAKING', alert: 'ALERT' }[H.state];
    if (H.motion !== 'on') { lvl = H.state === 'listening' || H.state === 'speaking' ? 0.5 : 0.06; }
    redraw();
  }
  function setLevel(v) { H.level = clamp(+v || 0, 0, 1); clearTimeout(extLvlT); extLvlT = setTimeout(() => { H.level = 0; }, 600); if (H.motion !== 'on') redraw(); }
  function typeBoot(text) {
    clearInterval(bootTimer);
    if (H.motion !== 'on') { bootT.textContent = text; return; }
    let i = 0; bootT.textContent = '';
    bootTimer = setInterval(() => { i += 2; bootT.textContent = text.slice(0, i); if (i >= text.length) clearInterval(bootTimer); }, 28);
  }
  function setData(d) {
    if (!d || !Array.isArray(d.arcs)) return;
    const first = !H.data; H.data = d;
    for (const a of d.arcs) { const p = P[a.k]; if (!p) continue; p.l.textContent = a.label; p.v.textContent = a.big; p.s.textContent = a.sub; p.p.dataset.tone = a.tone; }
    midV.textContent = d.price; host.dataset.level = d.level; host.dataset.live = d.has ? '1' : '0';
    if (first || bootT.dataset.text !== d.boot) { bootT.dataset.text = d.boot; typeBoot(d.boot); }
    redraw();
  }
  function destroy() { dead = true; if (raf) stopF(raf); clearInterval(bootTimer); removeEventListener('ren:data', onData); document.removeEventListener('visibilitychange', kick); if (io) io.disconnect(); if (ro) ro.disconnect(); if (mo) mo.disconnect(); }
  const onData = (e) => { try { setData(dataOf(e.detail)); } catch (err) { /* the HUD keeps its last numbers */ } };
  addEventListener('ren:data', onData);
  document.addEventListener('visibilitychange', kick);
  let io = null, ro = null, mo = null;
  try { io = new IntersectionObserver((es) => { onScreen = es.some((x) => x.isIntersecting); kick(); }); io.observe(host); } catch (e) { onScreen = true; }
  try { ro = new ResizeObserver(() => { spr = null; redraw(); }); ro.observe(cv); } catch (e) { /* fixed size */ }
  // the light / dark switch flips html[data-scheme] (here or in another tab): the sprites are drawn again in that mode's colours
  // and an intro film's end (renaissance/intro.js takes oly-intro-on off <html>) starts the motion again
  try { mo = new MutationObserver((ms) => { if (ms.some((m) => m.attributeName === 'data-scheme')) { spr = null; redraw(); } else kick(); }); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme', 'class'] }); } catch (e) { /* stays as drawn */ }
  try { const mq = matchMedia('(prefers-reduced-motion: reduce)'); const f = () => { H.motion = reduced() ? 'off' : 'on'; host.dataset.motion = H.motion; redraw(); }; if (mq.addEventListener) mq.addEventListener('change', f); } catch (e) { /* old Safari */ }
  host.dataset.motion = H.motion; setState('idle');
  const R0 = typeof window !== 'undefined' && window.REN && window.REN.last ? window.REN.last.m : null;
  setData(dataOf(R0 || null));
  if (R0) onData({ detail: R0 });
  return H;
}
