/* Hub 10 · Rates & Fed (day-1219-newhubs, owner 12-19: "Lock in with all of the data ports ... get more data hubs").
 * The US Treasury daily par yield curve for the last ~260 sessions as a 3D surface (nq/hubs/rates.json, built nightly by
 * tools/hubs/rates_build.py): maturity across (1 month -> 30 years), days from the back (a year ago) to the front (today), height and
 * heat = the yield, a contour every quarter point. Today's curve is a lit tube along the front with its key yields. On the right a wall
 * holds the 2s10s spread over the same days (above the zero line blue, an inverted curve glows red). Fed decision days cross the surface
 * as scan lines with NQ futures' 2 PM -> 4 PM move. Above it all float the latest FOMC statement's changed sentences against the one
 * before as redline cards (added green, removed red strike). Market data only, never an account; no $ figure.
 * day-1220-hubs-rates: a smoother surface (light 5-day smoothing behind the front + a monotone cubic across maturities), a glowing 'today'
 * tube with a light running along it, TIPS real yields as a teal curtain under today's curve (its height = the inflation priced in),
 * the 2s10s in plain words (inverted / steepening / flattening), a live countdown to the next Fed statement (2 PM ET) with NQ's usual
 * 2-4 PM move on Fed days, and 'the curve says ...' as the Today line. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop, mirror, ribbon } from './film.js?v=1';

const W = 9, D = 15, HS = 5.6, DOC = document;

function etToday() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()).slice(0, 10);
}
const dayN = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5;
const sbp = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(Math.round(x)) + ' bp';
const sgn = (x, d = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);
/* the changed sentences, the biggest change first (the rate sentence before a vote count) */
const changedOf = (red) => ((red && red.s) || []).filter((x) => x.k !== 'same')
  .map((x) => [x, x.w.filter((w) => w[0] !== '=').reduce((a, w) => a + w[1].split(' ').length, 0)]).sort((a, b) => b[1] - a[1]).map((x) => x[0]);
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

/* the live countdown to the next Fed statement (2:00 PM ET on the decision day, rates.json fomc.next_at): one text node, once a second,
   only while the page shows (no layout read, nothing drawn) */
let cdT = 0;
function countdown(f) {
  const at = Date.parse((f && f.next_at) || ''); if (!isFinite(at)) return;
  const el = DOC.querySelector('[data-k="fedK"]'); if (!el) return;
  const tick = () => {
    if (DOC.hidden) return;
    const s = Math.round((at - Date.now()) / 1000);
    if (s <= -7200) { el.textContent = 'Fed decided today · 2 PM ET'; return; }
    if (s <= 0) { el.textContent = 'Fed statement out · NQ\'s big window now'; return; }
    const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60), x = s % 60, p2 = (v) => String(v).padStart(2, '0');
    el.textContent = 'Next Fed decision · in ' + (d ? d + 'd ' : '') + p2(h) + ':' + p2(m) + ':' + p2(x);
    if (window.HUB) window.HUB.countdown = el.textContent;
  };
  clearInterval(cdT); tick(); cdT = setInterval(tick, 1000);
  DOC.addEventListener('visibilitychange', tick);
}

const hub = {
  id: 'rates', still: 9, clear: 0x01030a,
  bloom: { strength: 0.4, radius: 0.6, threshold: 0.95 },
  orbit: { yaw: innerWidth < 900 ? 0.74 : 0.44, pitch: innerWidth < 900 ? 0.5 : 0.4, dist: 27, minPitch: 0.06, maxPitch: 1.3, drift: 0.09 },
  scout: { match: /^UST YIELDS/, prefer: /10-year Treasury/i },
  oneK: 'For NQ',
  one({ r, today }) {                                       // team-1225: one sentence on NQ; what the curve says is the first line under More
    const f = r.fomc || {}, nq = r.nq || {}, dd = f.next ? dayN(f.next) - dayN(today) : null, b = nq.base && nq.base.abs_mv;
    if (dd == null || !nq.abs_mv) return hub.long({ r, today });
    return (dd <= 0 ? 'The Fed decides today at 2 PM ET' : 'No Fed decision for ' + dd + ' days (' + H.md(f.next) + ')') + '. On those afternoons NQ moves about ' + H.int(nq.abs_mv) + ' points' + (b ? ', against ' + H.int(b) + ' normally.' : '.');
  },
  long({ r, today }) {
    const st = typeof r.story === 'string' ? (/^.*?\.(?=\s|$)/.exec(r.story) || [''])[0] : '';
    if (st.length > 30) return st;                            // day-1220-hubs-rates: 'the curve says ...' (rates_build.curve_story)
    const s = r.summary || {}, f = r.fomc || {}, dd = f.next ? dayN(f.next) - dayN(today) : null;
    return H.md(s.d) + ': 10-year ' + H.pts(s.y10, 2) + '%, ' + sbp(s.bp10_wk) + ' on the week; the curve is '
      + (s.inverted ? 'inverted (2s10s ' + sbp(s.s210) + ')' : 'upward (2s10s ' + sbp(s.s210) + ')')
      + (f.next ? '; next Fed decision ' + H.md(f.next) + (dd <= 0 ? ', today.' : ', in ' + dd + ' d.') : '.');
  },
  async data() {
    const r = await json('../../nq/hubs/rates.json');
    const rows = (r.curve || []).filter((x) => x && x.length === 12 && x.slice(1).every((v) => isFinite(v)));
    if (rows.length < 30) throw new Error('nq/hubs/rates.json has too few curve days');
    return { r, rows, today: etToday() };
  },
  text({ r, today }) {
    const s = r.summary || {}, f = r.fomc || {}, nq = r.nq || {};
    put('span', H.md(s.d));
    put('big', H.pts(s.y10, 2) + '%'); put('bigK', '10-year · ' + sbp(s.bp10_wk) + ' this week');
    const note = r.note || {}, rs = (r.real || {}).summary || null;
    put('s210', sbp(s.s210)); put('s210K', '2s10s · ' + (note.state || (s.inverted ? 'inverted' : 'upward')));
    const dd = f.next ? dayN(f.next) - dayN(today) : null;
    put('fed', f.next ? H.md(f.next) + ' · 2 PM' : '—'); put('fedK', f.next ? 'Next Fed decision · ' + (dd <= 0 ? 'today' : 'in ' + dd + ' d') : 'Next Fed decision');
    countdown(f);
    put('nqf', nq.abs_mv ? '±' + H.int(nq.abs_mv) + ' pts' : '—');
    put('nqfK', nq.base && nq.base.abs_mv ? 'NQ 2-4 PM, Fed days · ±' + H.int(nq.base.abs_mv) + ' normal' : 'NQ 2-4 PM, Fed days');
    put('r10', rs ? H.pts(rs.r10, 2) + '%' : '—'); put('r10K', '10-yr after inflation');
    put('be10', rs ? H.pts(rs.be10, 2) + '%' : '—'); put('be10K', 'Inflation priced in');
    put('s3m', sbp(s.s3m10)); put('s3mK', '3-mo to 10-yr gap' + (s.s3m10 < 0 ? ' · inverted' : ''));
    for (const k of ['cap', 'red']) {                              // a phone folds these to one line: a tap opens them
      const e = DOC.querySelector('[data-k="' + k + '"]'); if (e && !e.dataset.fold) { e.dataset.fold = '1'; e.addEventListener('click', () => e.classList.toggle('is-open')); }
    }
    const slope = s.inverted ? 'inverted: the 2-year pays more than the 10-year (' + sbp(s.s210) + ')' : 'upward: the 10-year pays ' + sbp(s.s210).replace('+', '') + ' over the 2-year';
    put('cap', hub.long({ r, today }) + ' In the 3D view the plates are two weeks apart, the nearest is today; left 1 month to right 30 years, taller = higher yield, white edge = a Fed decision just before it, teal = after inflation. The curve is ' + slope + '.');
    const el = DOC.querySelector('[data-k="red"]');
    if (el && f.red && f.latest) {
      const n = f.red.n || {}, ch = (n.chg || 0) + (n.add || 0) + (n.del || 0);
      const first = changedOf(f.red)[0];
      let ex = '';
      if (first) {
        const ws = first.w, i = ws.findIndex((w) => w[0] !== '=');
        const parts = ws.slice(Math.max(0, i - 1), i + 3).map(([op, t]) => {
          const tt = op === '=' ? t.split(' ').slice(-5).join(' ') : t;
          return op === '+' ? '<ins>' + esc(tt) + '</ins>' : op === '-' ? '<del>' + esc(tt) + '</del>' : esc(tt);
        });
        ex = ' “' + parts.join(' ') + '”';
      }
      el.innerHTML = '<b>Fed ' + H.md(f.latest) + (f.action ? ' · ' + esc(f.action) + (f.range ? ' to ' + esc(f.range) : '') : '') + '</b> · ' + ch + ' of ' + (ch + (n.same || 0)) +
        ' sentences changed vs ' + H.md(f.prev) + ':' + ex;
    }
  },
  build(ctx, { r, rows }) {
    /* team-1225: a year of yield curves as a rack of glass plates. Each plate is one day's whole curve, two weeks apart, 1 month on the left to 30 years on
       the right, as tall as the yield; the nearest is today, its edge lit. Weeks with a Fed decision have a white edge. The slider pulls any
       week out of the rack. One effect: the plates standing up, back to front. */
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.1, 400);
    backdrop(scene, 0x010203, 0x02050c);
    scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xcfe0ff, rimK: 9, fill: 0x5f8fff, fillK: 0.8, room: 0x05080f });
    const sun = new THREE.DirectionalLight(0xffffff, 1.0); sun.position.set(-5, 8, 7); scene.add(sun);
    const n = rows.length, nm = 11, s = r.summary || {}, f = r.fomc || {}, L = rows[n - 1];
    const RJ = [6, 7, 8, 9, 10], rrow = ((r.real || {}).rows || []).slice(-1)[0];
    const realT = rrow && rrow.length === 6 && rrow.slice(1).every((v) => isFinite(v)) ? rrow.slice(1) : null, rsum = (r.real || {}).summary;
    let ymin = Infinity, ymax = -Infinity; rows.forEach((rw) => rw.slice(1).forEach((v) => { ymin = Math.min(ymin, v); ymax = Math.max(ymax, v); }));
    ymin = Math.floor(ymin * 2) / 2 - 0.35; ymax = Math.ceil(ymax * 2) / 2;
    const yOf = (v) => (v - ymin) / Math.max(0.25, ymax - ymin) * HS, xOf = (j) => -W / 2 + j / (nm - 1) * W;
    /* across maturities a monotone cubic (Fritsch-Carlson: never past a real yield) */
    const curve = (ys, m) => {
      const d = ys.slice(1).map((v, j) => v - ys[j]), g = new Array(nm); g[0] = d[0]; g[nm - 1] = d[nm - 2];
      for (let j = 1; j < nm - 1; j++) g[j] = d[j - 1] * d[j] <= 0 ? 0 : (2 * d[j - 1] * d[j]) / (d[j - 1] + d[j]);
      const out = [];
      for (let k = 0; k <= m; k++) { const fj = k / m * (nm - 1), j = Math.min(nm - 2, Math.floor(fj)), t = fj - j, t2 = t * t, t3 = t2 * t;
        out.push([-W / 2 + fj / (nm - 1) * W, yOf((2 * t3 - 3 * t2 + 1) * ys[j] + (t3 - 2 * t2 + t) * g[j] + (-2 * t3 + 3 * t2) * ys[j + 1] + (t3 - t2) * g[j + 1]), 0]); }
      return out;
    };
    /* one plate every second week, counted back from today */
    const idx = []; for (let i = n - 1; i >= 0; i -= 10) idx.unshift(i);
    const np = idx.length, zP = (k) => -D / 2 + (np === 1 ? 1 : k / (np - 1)) * D, fed = {}, mv = {};
    ((r.nq || {}).moves || []).forEach((m) => { mv[m.d] = m; });
    (f.days || []).forEach((d) => { if (d < rows[0][0] || d > L[0]) return; const k = idx.findIndex((i) => rows[i][0] >= d); if (k >= 0) fed[k] = d; });
    const world = new THREE.Group(); scene.add(world);
    const U = { uT: { value: 0 }, uA: { value: 0 } }, plates = [];
    const mat = (k) => {
      const now = k === np - 1, m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.16, metalness: 0.1 }), u = { uE: { value: now ? 1 : fed[k] ? 0.42 : 0.07 }, uP: { value: 0 }, uAge: { value: k / (np - 1) } };
      m.onBeforeCompile = (q) => {
        Object.assign(q.uniforms, u);
        q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nvarying float vY; varying float vUp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvY = position.y; vUp = normal.y;');
        q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vY; varying float vUp; uniform float uE; uniform float uP; uniform float uAge;')
          .replace('#include <color_fragment>', `float h = clamp(vY / ${HS.toFixed(2)}, 0.0, 1.0); diffuseColor.rgb = mix(vec3(0.002, 0.007, 0.030), mix(vec3(0.010, 0.070, 0.36), vec3(0.10, 0.42, 0.85), smoothstep(0.55, 1.0, h)), h * h) * (0.35 + 0.65 * uAge) * (1.0 + 0.9 * step(0.999, uAge));`)
          .replace('#include <emissivemap_fragment>', 'float edge = smoothstep(0.5, 0.75, vUp); totalEmissiveRadiance += diffuseColor.rgb * (0.6 + 2.2 * uP) + edge * mix(vec3(0.25, 0.5, 1.0), vec3(1.0), smoothstep(0.2, 0.6, uE + uP)) * (uE * uE * 2.6 + uE * 0.4 + uP * 1.6);');
      };
      m.customProgramCacheKey = () => 'rates-plate'; m.u = u; return m;
    };
    idx.forEach((i, k) => { const m = new THREE.Mesh(ribbon(curve(rows[i].slice(1), ctx.lite ? 40 : 80), 0.09, 0, 0), mat(k)); m.position.z = zP(k); m.renderOrder = -k * 0.01; world.add(m);      /* nearest first: hidden glass costs nothing */ plates.push(m); });
    /* after inflation: today's real yields as a teal inlay on the nearest plate (the gap up to the edge = the inflation priced in) */
    const zf = D / 2 + 0.05; let realM = null;
    if (realT) {
      const rc = new THREE.CatmullRomCurve3(realT.map((v, k) => new THREE.Vector3(xOf(RJ[k]), Math.max(0.12, yOf(v)), zf)));
      realM = new THREE.MeshBasicMaterial({ color: 0x3fe0c5, transparent: true, opacity: 0 }); const t = new THREE.Mesh(new THREE.TubeGeometry(rc, 80, 0.035, 8, false), realM); scene.add(t);
    }
    const mir = mirror(scene, world, { y: -0.02, keep: 0.8, fade: 13, lift: 0, color: 0x03050a, glow: 0x020814 });

    const tags = [], front = (j) => new THREE.Vector3(xOf(j), yOf(L[1 + j]) + 0.3, D / 2);
    tags.push({ el: ctx.tag('<b>2Y</b> <i>' + H.pts(L[5], 2) + '%</i>', '#CFE2FF', ''), p: front(4), hide: true, now: true });
    tags.push({ el: ctx.tag('<b>10Y</b> <i>' + H.pts(L[9], 2) + '%</i>', '#CFE2FF', 'r'), p: front(8), hide: true, now: true });
    tags.push({ el: ctx.tag('<i>' + H.md(rows[0][0]) + '</i>', '#9FB6DC', ''), p: new THREE.Vector3(-W / 2, yOf(rows[0][1]) + 0.3, -D / 2), hide: true });
    tags.push({ el: ctx.tag('<b>2s10s</b> <i>' + sbp((L[9] - L[5]) * 100) + '</i>', '#CFE2FF', ''), p: front(6), hide: true, now: true });
    if (realT && rsum) tags.push({ el: ctx.tag('<b>Real 10Y</b> <i>' + H.pts(realT[2], 2) + '%</i>', '#3FE0C5', 'r'), p: new THREE.Vector3(xOf(8), Math.max(0.12, yOf(realT[2])) - 0.1, zf), hide: true, now: true });
    const st = (r.note && r.note.state) || (s.inverted ? 'inverted' : 'upward');

    /* a tap or the slider pulls one week out of the rack */
    const row = (k) => { const q = rows[idx[k]], g = (q[9] - q[5]) * 100, m = fed[k] && mv[fed[k]];
      return { kick: k === np - 1 ? 'Today' : (n - 1 - idx[k]) + ' trading days ago', title: H.md(q[0]) + ' ' + q[0].slice(0, 4), color: '#8FB6FF', k,
        rows: [['3-month', H.pts(q[2], 2) + '%'], ['2-year', H.pts(q[5], 2) + '%'], ['10-year', H.pts(q[9], 2) + '%'], ['30-year', H.pts(q[11], 2) + '%'], ['2s10s', sbp(g)]].concat(m ? [['Fed ' + H.md(fed[k]), 'NQ ' + sgn(m.mv) + ' pts, 2 to 4 PM']] : []),
        note: k === np - 1 ? 'The curve is ' + st + '. The teal line is what the yields pay after inflation.' : g < 0 ? 'Inverted: the 2-year paid more than the 10-year.' : 'Upward: the 10-year paid more than the 2-year.' }; };
    const picks = []; let sel = -1;
    for (let k = 0; k < np; k++) for (const j of [0, 2, 4, 6, 8, 10]) picks.push({ ...row(k), p: new THREE.Vector3(xOf(j), yOf(rows[idx[k]][1 + j]), zP(k)) });
    const sc = (ctx.scrub || (() => null))({ walk: true, label: 'Walk a year', n: np, value: np - 1, fmt: (k) => H.md(rows[idx[k]][0]) + ' · ' + H.pts(rows[idx[k]][9], 2) + '%',
      on: (k, held) => { sel = held ? k : -1; if (!held && sc) sc.value(np - 1); if (ctx.redraw) ctx.redraw(); } });
    return {
      scene, camera, target: new THREE.Vector3(-0.5, 2.0, 1.4), tags, picks, passes: [new Grade({ exposure: 1.05 })], frame: innerWidth < 900 ? { w: 7.7, h: 7.4 } : { w: 8.9, h: 6.4 },
      onPick: (it) => { sel = it ? it.k : -1; if (it && sc) sc.value(it.k); },
      update(t, dt) {
        U.uT.value = t; const e = dt ? 1 - Math.exp(-dt * 12) : 1;
        plates.forEach((m, k) => {
          const up = H.ease((t - 0.2 - k / np * 1.4) / 0.7), u = m.material.u; m.scale.y = Math.max(0.001, up);
          u.uP.value += ((sel === k ? 1 : 0) - u.uP.value) * e; m.position.y = u.uP.value * 1.5;
        });
        mir.sync(); if (realM) realM.opacity = H.smooth(2.0, 2.6, t);
        for (const g of tags) g.hide = t < 2.2 || (g.now && sel >= 0 && sel < np - 1);
      },
      dispose() { clearInterval(cdT); },
    };
  },
};
boot(hub);
