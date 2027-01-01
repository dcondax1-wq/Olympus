/* Hub 09 · Earnings radar (day-1219-newhubs, owner 12-19: "Lock in with all of the data ports ... get more data hubs").
 * The 8 NQ heavyweights (NVDA MSFT AAPL AMZN AVGO META GOOGL TSLA) on a radar dish: the dish is the coming 13 weeks (today at 12 o'clock,
 * clockwise), each company a glowing body at its next EXPECTED print (the same quarter a year earlier + 52 weeks: expected, never
 * confirmed), its size = how far NQ futures moved on average the session after its prints (nq/hubs/earnings.json, built nightly by
 * tools/hubs/earnings_build.py from SEC 8-K item 2.02 release times + NQ 1h bars). A sweep arm circles; each body pings as it passes.
 * The soonest print stands in a light column. Tap a body (or its chip) for its history: a ring of bars around it, one per print
 * (green NQ up, red down, height = points). NQ points and % only, never a company $ figure; never an account file.
 * day-1220-hubs-twins (owner 12-20 "make each one look better with more information"): a season heat band (13 weeks, brighter = more
 * of the NQ reports that week), each chip with its next date, the report card (next date + before / after the bell from the SEC filing
 * times, about how much of the NQ it is, the last 8 reports as mini bars = NQ's next-day move, a dot = earnings per share vs the same
 * quarter a year earlier from SEC XBRL), and a plain line on how much the 8 weigh. Built with textContent, never markup from data. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop } from './film.js?v=1';

const R = 8.2, DAYS = 91, TAU = Math.PI * 2;
/* angle a (0 = today, nearest the camera; clockwise seen from above) at radius r -> world x, z */
const PX = (a, r) => -Math.sin(a) * r, PZ = (a, r) => Math.cos(a) * r;
const COLS = ['#FF5A5F', '#FF8A5B', '#5EBFFF', '#FF6F91', '#FFA3A6', '#FFD3B5', '#F2545B', '#FFB199'];
const ST = { sel: -1, api: null, cos: [], tick: 0 };
const DOC = document;

function etToday() {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  return p.slice(0, 10);
}
const dayN = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5;
/* 16:00 ET on that date, in ms (EST or EDT from the browser's own zone data) */
function at4pm(iso) {
  const y = +iso.slice(0, 4), m = +iso.slice(5, 7) - 1, d = +iso.slice(8, 10);
  const h = +new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', hourCycle: 'h23' }).format(new Date(Date.UTC(y, m, d, 21)));
  return Date.UTC(y, m, d, 21 - (h - 16));
}
const sgn = (x, d = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);

function countdown() {
  const c = ST.next; if (!c) return;
  const ms = at4pm(c.next) - Date.now();
  if (ms <= 0) { put('big', 'Due'); return; }
  const s = Math.floor(ms / 1000), d = Math.floor(s / 86400), hh = Math.floor(s / 3600) % 24, mm = Math.floor(s / 60) % 60, ss = s % 60;
  const p2 = (x) => String(x).padStart(2, '0');
  put('big', d + 'd ' + p2(hh) + ':' + p2(mm) + ':' + p2(ss));
}

const el = (tag, cls, text) => { const e = DOC.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const clock = (hm) => { const m = /^(\d\d):(\d\d)/.exec(hm || ''); if (!m) return ''; const h = +m[1]; return (h % 12 || 12) + ':' + m[2] + (h < 12 ? ' AM' : ' PM'); };
const bellTxt = (c) => (c.bell === 'after' ? 'After the close' : c.bell === 'before' ? 'Before the open' : c.bell === 'during' ? 'During the session' : 'Time not known')
  + (c.usual_at ? ', SEC filing about ' + clock(c.usual_at) + ' ET' : '');

/* the report card: the last 8 reports as mini bars (NQ's next-day move, up green / down red, height = %), a dot each for earnings per
   share vs the same quarter a year earlier (filled = grew, ring = shrank, dotted = not on file) */
function card(c, wAsof) {
  const box = el('div', 'er-card');
  const h = el('p', 'er-card-h'), nm = el('span'); nm.append(el('b', null, c.tick), ' ' + c.name); h.append(nm);
  h.append(el('span', null, c.weight ? 'about ' + H.pts(c.weight, 1) + '% of NQ' : ''));
  box.appendChild(h);
  const days = c.ahead;
  box.appendChild(el('p', 'er-card-n', 'Next report ' + (c.next ? H.md(c.next) + (days != null ? ' (in ' + days + ' d)' : '') + ', expected' : 'not known') + ' · ' + bellTxt(c) + '.'));
  const hs = c.hist.slice(-8), mx = Math.max(0.5, ...hs.map((x) => Math.abs(x.pct)));
  const mini = el('div', 'er-mini');
  for (const x of hs) {
    const m = el('div', 'er-m'), bx = el('span', 'bx'), bar = el('span', 'bar ' + (x.pct >= 0 ? 'up' : 'dn')), k = Math.max(0.04, Math.abs(x.pct) / mx) * 50;
    bar.style.height = k.toFixed(1) + '%'; bar.style[x.pct >= 0 ? 'bottom' : 'top'] = '50%';
    bx.appendChild(bar);
    const e = x.eps, dot = el('span', 'eps' + (!e || e.grew == null ? ' na' : e.grew ? ' g' : ''));
    m.append(bx, dot, el('small', null, (x.pct >= 0 ? '+' : '−') + H.pts(Math.abs(x.pct), 1) + '%'), el('small', null, H.md(x.d)));
    m.title = H.md(x.d) + ': NQ ' + sgn(x.mv) + ' pts next day' + (e && e.grew != null ? '; earnings per share ' + (e.grew ? 'up' : 'down') + ' vs a year earlier' + (e.yoy_pct != null ? ' (' + (e.yoy_pct >= 0 ? '+' : '−') + H.pts(Math.abs(e.yoy_pct), 0) + '%)' : '') : '');
    m.setAttribute('aria-label', m.title);
    mini.appendChild(m);
  }
  box.appendChild(mini);
  const grew = hs.filter((x) => x.eps && x.eps.grew).length, known = hs.filter((x) => x.eps && x.eps.grew != null).length, upN = hs.filter((x) => x.mv > 0).length;
  const leg = el('p', 'er-leg');
  leg.append(el('i'), 'earnings per share up on the year', ' · ', el('i', 'o'), 'down · bars: NQ the next day. ');
  leg.append((known ? 'Earnings grew in ' + grew + ' of ' + known + '; ' : '') + 'NQ rose after ' + upN + ' of ' + hs.length + '.');
  box.appendChild(leg);
  void wAsof;
  return box;
}

function select(i) {
  ST.sel = ST.sel === i ? -1 : i;
  DOC.querySelectorAll('.er-chip').forEach((b, k) => b.setAttribute('aria-pressed', String(k === ST.sel)));
  const box = DOC.getElementById('erSel');
  if (box) {
    box.textContent = '';
    if (ST.sel < 0) box.hidden = true;
    else { box.hidden = false; box.appendChild(card(ST.cos[ST.sel], ST.wAsof)); }
  }
  if (ST.api) ST.api(ST.sel);
}

/* the season heat band: 13 weeks from this Monday; each week glows by how much of the NQ is expected to report in it */
function band(e, cos, today) {
  const box = DOC.getElementById('erBand'); if (!box) return;
  const s = e.summary || {}, mon = dayN(today) - ((new Date(today + 'T12:00:00Z').getUTCDay() + 6) % 7);
  const weeks = [];
  for (let k = 0; k < 13; k++) weeks.push({ a: mon + 7 * k, ticks: [], w: 0 });
  for (const c of cos) {
    if (!c.next) continue;
    const k = Math.floor((dayN(c.next) - mon) / 7);
    if (k >= 0 && k < 13) { weeks[k].ticks.push(c.tick); weeks[k].w += c.weight || 0; }
  }
  const mx = Math.max(1, ...weeks.map((w) => w.w));
  const iso = (n) => new Date(n * 864e5).toISOString().slice(0, 10);
  weeks.forEach((w, k) => {
    const i = el('i', k === 0 ? 'now' : ''); i.style.setProperty('--h', (w.w / mx).toFixed(2));
    if (w.ticks.length) i.appendChild(el('b', null, String(w.ticks.length)));
    i.title = 'Week of ' + H.md(iso(w.a)) + ': ' + (w.ticks.length ? w.ticks.join(', ') + ' (about ' + H.pts(w.w, 0) + '% of NQ)' : 'no heavyweight report expected');
    box.appendChild(i);
  });
  const hot = weeks.reduce((a, w) => (w.w > a.w ? w : a), weeks[0]);
  const k2 = DOC.getElementById('erBandK');
  if (k2) { k2.append(el('span', null, 'Now'), el('span', null, hot.w ? 'Busiest: week of ' + H.md(iso(hot.a)) + ' (' + hot.ticks.length + ')' : ''), el('span', null, H.md(iso(mon + 84)))); }
  const W = s.weight;
  const wEl = DOC.getElementById('erWeight');
  if (wEl && W) wEl.textContent = 'These 8 ≈ ' + H.pts(W, 0) + '% of NQ';
  box.setAttribute('aria-label', 'Report season: ' + weeks.filter((w) => w.ticks.length).map((w) => 'week of ' + H.md(iso(w.a)) + ' ' + w.ticks.join(' ')).join('; '));
}

const hub = {
  id: 'earnings', still: 9, clear: 0x050102,
  bloom: { strength: 0.35, radius: 0.6, threshold: 1.0 },
  orbit: { yaw: 0, pitch: 0.92, dist: 21, minPitch: 0.2, maxPitch: 1.45, drift: 0.09 },
  scout: { kind: 'business', match: /10-[QK]/, prefer: /Earnings per share/i },
  oneK: 'For NQ',
  one({ e, cos }) {                                         // team-1225: one sentence on NQ
    const s = e.summary || {}, up = cos.filter((c) => c.next).sort((a, b) => a.next.localeCompare(b.next)), nx = up[0], b = s.base && s.base.abs_pct;
    const same = nx ? up.filter((c) => c.next === nx.next).map((c) => c.tick) : [], who = same.length > 1 ? same.slice(0, -1).join(', ') + ' and ' + same[same.length - 1] : same[0];
    return (nx ? (nx.ahead > 7 ? 'None of the big 8 reports for ' + nx.ahead + ' days; next are ' + who + ' around ' + H.md(nx.next) + ' (expected). ' : who + ' expected around ' + H.md(nx.next) + '. ') : '')
      + 'The day after one, NQ moves ' + (b ? (s.abs_pct / b).toFixed(1) + 'x its normal night.' : '±' + H.pts(s.abs_pct, 2) + '%.');
  },
  async data() {
    const e = await json('../../nq/hubs/earnings.json');
    const cos = (e.cos || []).filter((c) => c && c.hist && c.hist.length && isFinite(c.abs_pct));
    if (cos.length < 4) throw new Error('nq/hubs/earnings.json has too few companies');
    const today = etToday();
    for (const c of cos) c.ahead = c.next ? Math.max(0, dayN(c.next) - dayN(today)) : null;
    return { e, cos, today };
  },
  text({ e, cos, today }) {
    ST.cos = cos; ST.wAsof = (e.summary || {}).weight_asof;
    try { band(e, cos, today); } catch (x) { /* the band is extra: the rest of the sheet still reads */ }
    const s = e.summary || {}, up = cos.filter((c) => c.next).sort((a, b) => a.next.localeCompare(b.next));
    ST.next = up[0] || null;
    const same = up.filter((c) => ST.next && c.next === ST.next.next).map((c) => c.tick);
    const old = e.bars_to ? dayN(today) - dayN(e.bars_to) : 0;
    put('span', s.prints + ' reports' + (old > 5 ? ' · data ' + old + ' days old' : ''));
    put('bigK', ST.next ? same.join(' · ') + ' · ' + H.md(ST.next.next) + ' (expected)' : 'next print');
    countdown(); ST.tick = setInterval(countdown, 1000);
    const x = s.x_base ? H.pts(s.x_base, 1) + '×' : '';
    put('cap', 'The dial is the next 13 weeks, today nearest you, clockwise. Each sphere is a company at its next expected report; bigger = NQ moved more the day after'
      + (x ? ' (' + x + ' a normal night)' : '') + '; red = next up. Tap one for its history.');
    put('pn', '±' + H.pts(s.abs_pct, 2) + '%'); put('pnK', 'NQ after a print');
    put('on', '±' + H.pts(s.base && s.base.abs_pct, 2) + '%'); put('onK', 'NQ other nights');
    const L = s.last; put('last', L ? L.tick + ' ' + sgn(L.mv) : '—'); put('lastK', L ? 'Last print · ' + H.md(L.d) + ' · pts' : 'Last print');
    const row = DOC.getElementById('erChips');
    if (row) {
      row.textContent = '';
      cos.forEach((c, i) => {
        const b = el('button', 'er-chip'); b.type = 'button'; b.setAttribute('aria-pressed', 'false'); b.style.setProperty('--c', COLS[i % 8]);
        b.append(el('b', null, c.tick), el('span', 'd', c.next ? H.md(c.next) : '—'));
        b.setAttribute('aria-label', c.name + ', next report ' + (c.next ? H.md(c.next) + ' expected, ' + (c.bell === 'after' ? 'after the close' : c.bell === 'before' ? 'before the open' : '') : 'not known'));
        b.addEventListener('click', () => select(i)); row.appendChild(b);
      });
    }
  },
  build(ctx, { cos }) {
    /* team-1225: an instrument, not a screen of glows. A machined black dial = the next 13 weeks (today nearest you, clockwise); each company
       is a polished sphere standing at its next expected report, as big as NQ's usual move after it. One effect: a single blade of light
       sweeps the dial and each sphere answers as it passes. */
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.1, 400);
    backdrop(scene, 0x020101, 0x060303);
    scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xffd9d2, rimK: 7, fill: 0xff8a80, fillK: 0.5, room: 0x0b0607 });
    const sun = new THREE.DirectionalLight(0xffffff, 1.4); sun.position.set(-5, 10, 5); scene.add(sun);
    const U = { uT: { value: 0 }, uA: { value: 0 }, uSw: { value: 0 } };

    /* the dial: turned black metal (fine concentric grooves), week marks cut into it, today's mark in red */
    const order = cos.map((c, i) => i).sort((a, b) => (cos[a].ahead ?? 999) - (cos[b].ahead ?? 999));
    const angOf = (c) => (Math.min(DAYS - 3, c.ahead ?? DAYS - 3) / DAYS) * TAU;
    const metal = new THREE.MeshStandardMaterial({ color: 0x0b0c0e, roughness: 0.34, metalness: 0.9 });
    metal.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vQ;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvQ = (modelMatrix * vec4(position, 1.0)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace(/iblIrradiance \+= getIBLIrradiance\([^;]*;/, 'iblIrradiance += vec3(0.4);'))      // black metal has no soft light to speak of
        .replace('#include <common>', '#include <common>\nvarying vec3 vQ; uniform float uSw; uniform float uA; float mk(float d, float w){ float p = fwidth(d); return 1.0 - smoothstep(w, w + p * 1.5, abs(d)); }')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nfloat rr = length(vQ.xz); float gv = sin(rr * 46.0) * 0.5 + 0.5; roughnessFactor = mix(roughnessFactor, 0.5, gv * 0.55 * (1.0 - smoothstep(0.01, 0.06, fwidth(rr))));')
        .replace('#include <emissivemap_fragment>', `
          float th = atan(-vQ.x, vQ.z); if (th < 0.0) th += 6.2831853; float R0 = ${R.toFixed(2)};
          float wk = th / 6.2831853 * 13.0, dw = (fract(wk + 0.5) - 0.5) * 6.2831853 / 13.0 * rr, dd = (fract(th / 6.2831853 * 91.0 + 0.5) - 0.5) * 6.2831853 / 91.0 * rr;
          float ticks = mk(dw, 0.022) * smoothstep(R0 - 1.05, R0 - 1.0, rr) * (1.0 - smoothstep(R0 - 0.3, R0 - 0.25, rr)) + mk(dd, 0.010) * 0.45 * smoothstep(R0 - 0.6, R0 - 0.55, rr) * (1.0 - smoothstep(R0 - 0.3, R0 - 0.25, rr));
          float spoke = mk(dw, 0.008) * smoothstep(1.2, 1.6, rr) * (1.0 - smoothstep(R0 - 1.2, R0 - 1.1, rr)) * 0.10;
          totalEmissiveRadiance += vec3(0.80, 0.82, 0.86) * (ticks * 0.8 + spoke) * uA;
          float d = mod(uSw - th, 6.2831853); float ins = 1.0 - smoothstep(R0 - 0.3, R0 - 0.2, rr);
          totalEmissiveRadiance += vec3(1.0, 0.10, 0.09) * (exp(-d * 2.4) * 0.16 * smoothstep(0.0, 3.0, rr) + mk(min(d, 6.2831853 - d) * rr, 0.02) * 1.5) * ins * uA;`);
    };
    const world = new THREE.Group(); scene.add(world);
    const prof = [[0, 0], [R - 0.22, 0], [R - 0.12, 0.02], [R - 0.05, 0.09], [R + 0.18, 0.09], [R + 0.26, 0.03], [R + 0.3, -0.1], [R + 0.3, -0.5], [0, -0.5]].map((q) => new THREE.Vector2(q[0], q[1]));
    const dial = new THREE.Mesh(new THREE.LatheGeometry(prof.reverse(), ctx.lite ? 96 : 192), metal); dial.material.side = THREE.FrontSide; scene.add(dial);

    /* the spheres; a mirrored twin inside the dial and a soft contact shadow under each */
    const mx = Math.max(...cos.map((c) => c.abs_pct)), mn = Math.min(...cos.map((c) => c.abs_pct));
    const lanes = [6.4, 4.85, 3.3, 1.75], bodies = [], hits = [], tags = [], ball = new THREE.SphereGeometry(1, 48, 32), bar = new THREE.BoxGeometry(1, 1, 1); bar.translate(0, 0.5, 0);
    const upM = new THREE.MeshStandardMaterial({ color: 0x16c06a, roughness: 0.3, emissive: 0x16c06a, emissiveIntensity: 0.25 }), dnM = new THREE.MeshStandardMaterial({ color: 0xe8283a, roughness: 0.3, emissive: 0xe8283a, emissiveIntensity: 0.25 });
    const shT = ctx.glowTexture(128, 0.3), shM = new THREE.MeshBasicMaterial({ map: shT, color: 0x000000, transparent: true, opacity: 0.85, depthWrite: false }), shG = new THREE.PlaneGeometry(1, 1); shG.rotateX(-Math.PI / 2);
    const ptsMax = Math.max(1, ...cos.flatMap((c) => c.hist.map((h) => Math.abs(h.mv))));
    let lastA = -9, lane = 0;
    order.forEach((ci, oi) => {
      const c = cos[ci], a = angOf(c); if (Math.abs(a - lastA) < 0.3) lane++; else { lane = 0; lastA = a; }
      const r = lanes[lane % lanes.length], k = (c.abs_pct - mn) / Math.max(1e-6, mx - mn), size = 0.56 + 0.34 * k, x = PX(a, r), z = PZ(a, r), soon = c.next && c.next === cos[order[0]].next;
      const m = new THREE.MeshStandardMaterial({ color: soon ? 0xd3121c : 0xc3c9d2, roughness: soon ? 0.16 : 0.2, metalness: soon ? 0.35 : 0.95, emissive: 0xff2a22, emissiveIntensity: 0 });
      const g = new THREE.Group(); g.position.set(x, 0, z); world.add(g);
      const core = new THREE.Mesh(ball, m); g.add(core);
      const sh = new THREE.Mesh(shG, shM); sh.position.y = 0.012; sh.scale.setScalar(size * 3.2); sh.renderOrder = 2; g.add(sh);
      const hist = new THREE.Group(); hist.visible = false; g.add(hist); const hs = c.hist.slice(-12);
      hs.forEach((h, j) => { const b = new THREE.Mesh(bar, h.mv >= 0 ? upM : dnM), aa = j / hs.length * TAU; b.position.set(PX(aa, 1.5), 0, PZ(aa, 1.5)); b.rotation.y = -aa; b.scale.set(0.26, 0.1 + Math.abs(h.mv) / ptsMax * 3, 0.26); hist.add(b); });
      const hit = new THREE.Mesh(new THREE.SphereGeometry(0.95, 8, 6), new THREE.MeshBasicMaterial({ visible: false })); hit.position.y = size; hit.userData.ci = ci; g.add(hit); hits.push(hit);
      const tg = { el: ctx.tag('<b>' + String(c.tick).replace(/[^A-Z.]/g, '') + '</b>', soon ? '#FF8A85' : '#E6EAF0', x > 0 ? 'r' : ''), p: new THREE.Vector3(x + (x > 0 ? -1 : 1) * (size + 0.12), size, z), hide: true, key: soon }; tags.push(tg);
      bodies.push({ ci, a, g, core, m, hist, size, tg, k: 0, t0: 0.5 + oi * 0.09, sh, soon });
    });
    /* a phone: the next ones in one label over the dial, a line down to their date; every other name on a tap */
    const small = innerWidth < 600, nx = bodies.filter((b) => b.soon), names = nx.map((b) => b.tg.el.textContent.trim()); let ring = null, stem = null;
    if (small && nx.length) { ring = { el: ctx.tag('<b>' + names.slice(0, 3).join(' · ') + (names.length > 3 ? ' +' + (names.length - 3) : '') + '</b>', '#FF8A85', ''), p: new THREE.Vector3(PX(nx[0].a, R + 0.1), 5.2, PZ(nx[0].a, R + 0.1)), hide: true, key: true }; tags.push(ring);
      stem = new THREE.Line(new THREE.BufferGeometry().setFromPoints([ring.p.clone().setY(0.05), ring.p.clone().setY(5.05)]), new THREE.LineBasicMaterial({ color: 0xff8a85, transparent: true, opacity: 0.7 })); stem.visible = false; scene.add(stem); }
    /* today: a red pin at the near rim; the months cut round the dial */
    const pin = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.06, 0.95), new THREE.MeshBasicMaterial({ color: 0xff3a34 })); pin.position.set(0, 0.03, R - 0.72); scene.add(pin);
    tags.push({ el: ctx.tag('<b>Today</b>', '#ffffff', ''), p: new THREE.Vector3(0, 0.1, R + 0.7), hide: true, key: true });
    if (!small) { const now = new Date(etToday() + 'T12:00:00Z');
      for (let k = 1; k <= 3; k++) { const m1 = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + k, 1)), dd = (m1 - now) / 864e5; if (dd >= DAYS - 2) break; const a = dd / DAYS * TAU;
        tags.push({ el: ctx.tag('<i>' + H.MON[m1.getUTCMonth()] + '</i>', '#C9CED6', ''), p: new THREE.Vector3(PX(a, R + 0.75), 0, PZ(a, R + 0.75)), hide: true }); } }

    /* tap a sphere: its history ring; the sheet's chips do the same */
    const ray = new THREE.Raycaster(), v2 = new THREE.Vector2(), cv = DOC.getElementById('hubGl'); let downAt = null;
    cv.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY }; });
    cv.addEventListener('pointerup', (e) => {
      if (!downAt || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 8) return;
      const r = cv.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(v2, camera); const h = ray.intersectObjects(hits, false)[0]; if (h) select(h.object.userData.ci);
    });
    let selT = 0; ST.api = () => { selT = 0; if (ctx.redraw) ctx.redraw(); };
    const TT = (x) => x - Math.floor(x / TAU) * TAU;
    return {
      scene, camera, target: new THREE.Vector3(0, 0, 0), tags, passes: [new Grade({ exposure: 1.05 })], frame: { w: 8.7, h: 8.0 },
      update(t, dt) {
        U.uT.value = t; U.uA.value = H.ease(t / 1.2); U.uSw.value = TT(t * 0.5); selT += dt || 9;
        const any = ST.sel >= 0;
        bodies.forEach((b) => {
          const q = H.ease((t - b.t0) / 0.8), s = Math.max(0.001, q), isSel = b.ci === ST.sel, d = TT(U.uSw.value - b.a), pg = Math.exp(-d * 2.6) * U.uA.value;
          b.k += ((any && !isSel ? 1 : 0) - b.k) * (dt ? 1 - Math.exp(-dt * 10) : 1);
          b.core.scale.setScalar(b.size * s * (1 - 0.25 * b.k)); b.core.position.y = b.core.scale.x + (1 - q) * 1.6;
          b.m.emissiveIntensity = (b.soon ? 0.10 : 0) + pg * (b.soon ? 0.5 : 0.16) + (isSel ? 0.25 : 0); b.sh.scale.setScalar(b.size * 3.2 * s);
          b.hist.visible = isSel; if (isSel) b.hist.scale.set(1, Math.max(0.001, H.ease(selT / 0.45)), 1);
          b.tg.hide = t < 1.5 || (any && !isSel) || (small && !isSel);
        });
        for (const g of tags) if (!bodies.some((b) => b.tg === g)) g.hide = t < 1.5 || (g === ring && any); if (stem) stem.visible = !ring.hide;
      },
      dispose() { clearInterval(ST.tick); },
    };
  },
};
boot(hub);
