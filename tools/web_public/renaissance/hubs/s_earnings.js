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
import { boot, json, put, H, THREE } from './hubs.js?v=7';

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
  bloom: { strength: 1.0, radius: 0.55, threshold: 0.32 },
  orbit: { yaw: 0, pitch: 1.0, dist: 21, minPitch: 0.25, maxPitch: 1.45, drift: 0.1 },
  scout: { kind: 'business', match: /10-[QK]/, prefer: /Earnings per share/i },
  one({ e, cos }) {                                         // day-1219-hubfix: today in one line, from the prints on the page
    const s = e.summary || {}, up = cos.filter((c) => c.next).sort((a, b) => a.next.localeCompare(b.next));
    const nx = up[0], same = nx ? up.filter((c) => c.next === nx.next).map((c) => c.tick) : [];
    const b = s.base && s.base.abs_pct, x = b ? s.abs_pct / b : 0;
    return (nx ? 'Next print ' + same.join(', ') + ' around ' + H.md(nx.next) + (nx.ahead != null ? ' (in ' + nx.ahead + ' d, expected)' : ' (expected)') + '. ' : '')
      + 'NQ has moved ±' + H.pts(s.abs_pct, 2) + '% the day after a print' + (b ? ', ' + x.toFixed(1) + 'x a normal night (±' + H.pts(b, 2) + '%).' : '.');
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
    put('cap', 'The dish is the next 13 weeks, today at the front, the arm sweeping clockwise. Each light is a company at its next expected print; bigger = NQ moved more the day after its prints'
      + (x ? ' (' + x + ' a normal night)' : '') + '. Tap one for its history.');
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
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const glow = ctx.glowTexture();

    /* sky: deep red-black, a faint warm horizon */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.06,0.012,0.012), vec3(0.004,0.002,0.004), smoothstep(-0.1,0.55,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* the dish: range rings, one spoke a week, the sweep arm and its fading trail (all in one shader) */
    const U = { uT: { value: 0 }, uA: { value: 0 }, uSw: { value: 0 }, uR: { value: R } };
    const dish = new THREE.Mesh(new THREE.CircleGeometry(R + 0.6, 128), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; uniform float uSw; uniform float uR; uniform float uT; varying vec2 vP;
        const float TAU = 6.2831853;
        void main(){
          float r = length(vP); float th = atan(-vP.x, -vP.y); if (th < 0.0) th += TAU;
          float ring = smoothstep(0.035, 0.0, abs(fract(r / (uR / 4.0) + 0.5) - 0.5) * (uR / 4.0));
          float wk = th / (TAU / 13.0); float spoke = smoothstep(0.045, 0.0, abs(fract(wk + 0.5) - 0.5) * (TAU / 13.0) * r) * smoothstep(0.6, 1.4, r);
          float rim = smoothstep(0.06, 0.0, abs(r - uR)) * 1.4;
          float d = mod(uSw - th, TAU);
          float trail = exp(-d * 2.6) * 0.55; float arm = smoothstep(0.035, 0.0, d * max(r, 0.3)) * 1.6;
          float inside = step(r, uR);
          float grain = fract(sin(dot(floor(vP * 18.0), vec2(12.9898, 78.233))) * 43758.5453);
          vec3 base = vec3(0.16, 0.025, 0.03) * (0.6 + 0.4 * grain) * (1.0 - r / uR) * 0.6;
          vec3 c = base + vec3(1.0, 0.35, 0.36) * (ring * 0.22 + spoke * 0.12) + vec3(1.0, 0.45, 0.42) * rim * 0.5;
          c += vec3(1.0, 0.25, 0.28) * trail * inside + vec3(1.0, 0.85, 0.8) * arm * inside;
          c += vec3(1.0, 0.4, 0.4) * exp(-r * 1.6) * 0.35;
          gl_FragColor = vec4(c * uA * inside + vec3(1.0, 0.45, 0.42) * rim * 0.3 * uA, 1.0);
        }`,
    }));
    dish.rotation.x = -Math.PI / 2; scene.add(dish);

    /* a slow outer bezel of ticks: one per day of the 13 weeks */
    {
      const p = [];
      for (let i = 0; i < DAYS; i++) { const a = i / DAYS * TAU, l = i % 7 === 0 ? 0.55 : 0.22; p.push(PX(a, R + 0.15), 0, PZ(a, R + 0.15), PX(a, R + 0.15 + l), 0, PZ(a, R + 0.15 + l)); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
      const m = new THREE.LineBasicMaterial({ color: 0xff7a74, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      scene.add(new THREE.LineSegments(g, m)); U.bezel = m;
    }

    /* the companies */
    const mx = Math.max(...cos.map((c) => c.abs_pct)), mn = Math.min(...cos.map((c) => c.abs_pct));
    const order = cos.map((c, i) => i).sort((a, b) => (cos[a].ahead ?? 999) - (cos[b].ahead ?? 999));
    const lanes = [3.0, 4.6, 6.2, 7.4, 3.8, 5.4, 6.8];
    const bodies = [], hits = [], tags = [];
    const sphere = new THREE.SphereGeometry(1, 28, 18), barG = new THREE.BoxGeometry(1, 1, 1); barG.translate(0, 0.5, 0);
    const upM = new THREE.MeshBasicMaterial({ color: 0x5cf2a0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const dnM = new THREE.MeshBasicMaterial({ color: 0xff4d5a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const ptsMax = Math.max(1, ...cos.flatMap((c) => c.hist.map((h) => Math.abs(h.mv))));
    let lastA = -9, lane = 0;
    order.forEach((ci) => {
      const c = cos[ci], col = new THREE.Color(COLS[ci % 8]);
      const a = (Math.min(DAYS - 3, c.ahead ?? DAYS - 3) / DAYS) * TAU;
      lane = Math.abs(a - lastA) < 0.36 ? lane + 1 : 0; lastA = a;
      const r = lanes[lane % lanes.length];
      const k = (c.abs_pct - mn) / Math.max(1e-6, mx - mn), size = 0.13 + 0.2 * k, y = 0.8 + size * 2;
      const x = PX(a, r), z = PZ(a, r);
      const g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g);
      const core = new THREE.Mesh(sphere, new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(0.9), transparent: true, opacity: 0 }));
      core.scale.setScalar(size); core.position.y = y; g.add(core);
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.scale.setScalar(size * 6); halo.position.y = y; g.add(halo);
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, y, 6, 1, true), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      stem.position.y = y / 2; g.add(stem);
      const foot = new THREE.Mesh(new THREE.RingGeometry(0.34, 0.4, 40), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      foot.rotation.x = -Math.PI / 2; foot.position.y = 0.02; g.add(foot);
      const ping = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.0, 48), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      ping.rotation.x = -Math.PI / 2; ping.position.y = 0.03; g.add(ping);
      const hit = new THREE.Mesh(new THREE.SphereGeometry(0.85, 8, 6), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.y = y; hit.userData.ci = ci; g.add(hit); hits.push(hit);
      /* its history: a ring of bars around the foot, one per print (oldest at 12 o'clock, clockwise) */
      const hist = new THREE.Group(); hist.visible = false; g.add(hist);
      const hs = c.hist.slice(-12);
      hs.forEach((h, j) => {
        const b = new THREE.Mesh(barG, h.mv >= 0 ? upM : dnM), aa = j / hs.length * TAU, rr = 1.25;
        b.position.set(PX(aa, rr), 0, PZ(aa, rr)); b.rotation.y = aa;
        b.scale.set(0.16, 0.08 + Math.abs(h.mv) / ptsMax * 3.2, 0.16); hist.add(b);
      });
      const tg = { el: ctx.tag('<b>' + String(c.tick).replace(/[^A-Z.]/g, '') + '</b> <i>±' + H.pts(c.abs_pct, 1) + '% · ' + (c.next ? H.md(c.next) : '—') + '</i>', COLS[ci % 8], x < -0.5 ? 'r' : ''),
        p: new THREE.Vector3(x, y + size + 0.35, z), hide: true };
      tags.push(tg);
      bodies.push({ ci, a, g, core, halo, stem, foot, ping, hist, size, y, last: 0, tg });
    });

    /* the soonest print: a column of light */
    const nb = bodies[0];
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 14, 24, 1, true), new THREE.ShaderMaterial({
      uniforms: { uT: U.uT, uA: U.uA, uC: { value: new THREE.Color(COLS[nb.ci % 8]) } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uT; uniform float uA; uniform vec3 uC; varying vec2 vU; void main(){ float f = pow(1.0 - vU.y, 2.2); float s = 0.6 + 0.4 * sin(vU.y * 40.0 - uT * 4.0); gl_FragColor = vec4(uC * f * s * 0.45 * uA, 1.0); }',
    }));
    col.position.set(nb.g.position.x, 7, nb.g.position.z); scene.add(col);

    /* today, at 12 o'clock on the rim; the months around the dish */
    const todayB = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    todayB.position.set(0, 0.1, R); todayB.scale.setScalar(1.3); scene.add(todayB);
    tags.push({ el: ctx.tag('<b>Today</b>', '#ffffff', ''), p: new THREE.Vector3(0, 0.3, R + 0.7), hide: true });
    {
      const now = new Date(etToday() + 'T12:00:00Z');
      for (let k = 1; k <= 3; k++) {
        const m1 = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + k, 1)), dd = (m1 - now) / 864e5;
        if (dd >= DAYS - 2) break;
        const a = dd / DAYS * TAU;
        tags.push({ el: ctx.tag('<i>' + H.MON[m1.getUTCMonth()] + '</i>', '#ff9b96', ''), p: new THREE.Vector3(PX(a, R + 1.0), 0, PZ(a, R + 1.0)), hide: true, month: true });
      }
    }

    /* embers rising off the dish */
    const N = ctx.lite ? 120 : 260, rnd = H.rng(909), ep = new Float32Array(N * 3), es = new Float32Array(N);
    for (let i = 0; i < N; i++) { const a = rnd() * TAU, r = Math.sqrt(rnd()) * R; ep[i * 3] = PX(a, r); ep[i * 3 + 1] = rnd() * 6; ep[i * 3 + 2] = PZ(a, r); es[i] = 0.2 + rnd() * 0.6; }
    const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3));
    const em = new THREE.PointsMaterial({ size: 0.09, map: glow, color: 0xff8a7a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Points(eg, em));

    /* tap a body: its history ring; the sheet's chips do the same */
    const ray = new THREE.Raycaster(), v2 = new THREE.Vector2();
    const cv = DOC.getElementById('hubGl'); let downAt = null;
    cv.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY }; });
    cv.addEventListener('pointerup', (e) => {
      if (!downAt || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 8) return;
      const r = cv.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(v2, camera);
      const h = ray.intersectObjects(hits, false)[0];
      if (h) select(h.object.userData.ci);
    });
    let selT = 0;
    ST.api = () => { selT = 0; };
    const TT = (x) => (x - Math.floor(x / TAU) * TAU);

    return {
      scene, camera, target: new THREE.Vector3(0, 0.6, 0), tags,
      fit: (a) => (a < 0.6 ? 2.35 : a < 0.8 ? 1.75 : a < 1.2 ? 1.2 : 1.05),
      shift: (a) => (a < 0.8 ? 0.22 : 0),
      update(t, dt) {
        const A = H.ease(t / 1.4); U.uT.value = t; U.uA.value = A;
        U.uSw.value = TT(t * 0.7);
        U.bezel.opacity = 0.55 * A; em.opacity = 0.7 * H.smooth(1, 3, t); todayB.material.opacity = A * (0.7 + 0.3 * Math.sin(t * 3));
        const p = eg.attributes.position.array;
        if (dt) { for (let i = 0; i < N; i++) { p[i * 3 + 1] += es[i] * dt * 0.6; if (p[i * 3 + 1] > 6) p[i * 3 + 1] = 0; } eg.attributes.position.needsUpdate = true; }
        selT += dt || 0;
        const anySel = ST.sel >= 0;
        bodies.forEach((b, i) => {
          const rise = H.ease((t - 0.8 - i * 0.12) / 1.1);
          const d = TT(U.uSw.value - b.a), pg = Math.exp(-d * 3.0);
          const isSel = b.ci === ST.sel, dim = anySel && !isSel ? 0.35 : 1;
          b.core.material.opacity = rise * dim;
          b.core.position.y = b.y * rise + Math.sin(t * 1.3 + i) * 0.06;
          b.halo.position.y = b.core.position.y;
          b.halo.material.opacity = rise * dim * (0.55 + 0.45 * pg + (isSel ? 0.3 : 0));
          b.halo.scale.setScalar(b.size * (6 + 4 * pg + (isSel ? 3 : 0)));
          b.stem.material.opacity = 0.45 * rise * dim; b.foot.material.opacity = 0.8 * rise * dim;
          b.ping.material.opacity = 0.9 * pg * rise * dim; b.ping.scale.setScalar(0.4 + (1 - pg) * 1.6);
          b.hist.visible = isSel; if (isSel) b.hist.scale.set(1, H.ease(selT / 0.6), 1);
          b.tg.hide = t < 2.2 || (anySel && !isSel);
        });
        upM.opacity = dnM.opacity = anySel ? 0.85 : 0;
        col.material.uniforms.uA.value = A * H.smooth(1.6, 2.6, t) * (anySel && ST.sel !== nb.ci ? 0.3 : 1);
        for (const g of tags) if (!bodies.some((b) => b.tg === g)) g.hide = t < 2.2;
      },
      dispose() { clearInterval(ST.tick); },
    };
  },
};
boot(hub);
