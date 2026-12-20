/* Hub 03 · Event clock (day-1218-hubs; day-1220-hubs-events: every US release by impact, the week's heat ring, NQ's past reactions,
 * forecast / previous, a countdown to the next big one). Data: nq/hubs/events.json (tools/hubs/events_build.py, nightly), falling back
 * to nq/news_week.json (the big releases only) when that file is missing. One turn of the dial = today to the file's last day, one tick a
 * day (Mondays long, weekends dim). Moons sit in three lanes by impact: big moons on tall pillars (high), mid moons (medium), small dim
 * moons near the rim (low: one a day, holding that day's small releases). The inner heat ring has one wedge per coming day, brighter the
 * more that day carries. The bright hand is now; a stream of light runs from now to the next big release while the sheet counts down
 * live (real seconds). Look: black glass dial, mint metal, cool white light. Focal point: the next big moon. */
import { boot, json, maybe, put, H, THREE } from './hubs.js?v=7';
import { RoomEnvironment } from '../../olympus/three-addons/RoomEnvironment.js';

const R = 7, DAY = 86400e3;
function etParts(ms) {
  const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', weekday: 'short' })
    .formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; });
  return p;
}
/** the UTC time of an ET wall clock (DST-safe: two corrections) */
function etMs(date, time) {
  const [y, m, d] = String(date).split('-').map(Number), [hh, mm] = String(time || '00:00').split(':').map(Number);
  const want = Date.UTC(y, m - 1, d, hh || 0, mm || 0); let t = want + 5 * 3600e3;
  for (let i = 0; i < 2; i++) { const p = etParts(t); t += want - Date.UTC(+p.year, +p.month - 1, +p.day, (+p.hour) % 24, +p.minute); }
  return t;
}
const iso = (p) => p.year + '-' + String(p.month).padStart(2, '0') + '-' + String(p.day).padStart(2, '0');
const short = (s) => String(s || '').replace(/\s*\([^)]*\)\s*$/, '');
const clock = (time) => { const [h, m] = String(time || '0:0').split(':').map(Number); return ((h + 11) % 12 + 1) + ':' + String(m).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const wd = (date) => { const [y, m, d] = date.split('-').map(Number); return WD[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]; };
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const IMP = { high: 3, medium: 2, low: 1 };
const IMPWORD = { high: 'High: can swing NQ hard', medium: 'Medium: often moves NQ', low: 'Low: rarely moves NQ' };
/* lanes by impact: radius on the dial, pillar height, moon size, colours (mint family; brighter = bigger) */
const LANE = {
  high: { r: R - 2.3, h: 2.6, s: 0.36, emi: 0x5ac782, halo: 0x4ab973, tag: '#8BE9AD' },
  medium: { r: R - 1.45, h: 1.5, s: 0.24, emi: 0x3fae9a, halo: 0x2f8f7f, tag: '#6CCFBE' },
  low: { r: R - 0.75, h: 0.7, s: 0.15, emi: 0x4b6b5c, halo: 0x3a5a4b, tag: '#86A596' },
};
const floor5 = (x) => Math.max(0, x >= 50 ? Math.floor(x / 5) * 5 : Math.floor(x));
const inDays = (dd) => (dd <= 0 ? 'today' : dd === 1 ? 'tomorrow' : 'in ' + dd + ' days');

/* day-1219-hubplus: one plain line on what each kind of release is (shown on its detail card) */
const WHY = [
  [/minutes/i, 'The notes from the last Fed meeting: they can shift what traders expect from rates.'],
  [/FOMC|Fed|rate decision|Powell|Chair/i, 'The Fed: rates and how it reads the economy. Statement days and speeches can swing NQ hard.'],
  [/CPI|consumer inflation/i, 'Consumer prices. Hot inflation lifts rate fears, which weighs on tech.'],
  [/PPI|producer/i, 'Producer prices: an early read on inflation in the pipeline.'],
  [/Payroll|jobs report|NFP|Non-Farm/i, 'The monthly jobs report: one of the biggest movers of the month.'],
  [/PCE/i, "The Fed's own favourite inflation gauge."],
  [/GDP/i, 'How fast the economy grew last quarter.'],
  [/Retail/i, 'Shoppers: how much consumers spent last month.'],
  [/ISM|PMI/i, 'Business surveys: is activity growing or shrinking.'],
  [/Claims/i, 'Weekly first-time jobless claims.'],
  [/Confidence|Sentiment/i, 'How upbeat consumers feel: a soft read on spending ahead.'],
  [/Home|Housing|Building/i, 'Housing: sales and building, a slow-moving read on the economy.'],
  [/Crude|Natural Gas|Oil/i, 'Weekly energy stockpiles: they move oil far more than NQ.'],
  [/Durable/i, 'Orders for long-lasting goods: a read on business spending.'],
];
const why = (t) => { for (const [re, s] of WHY) if (re.test(t)) return s; return 'A scheduled US release: price can jump on the minute it comes out.'; };

/** "CPI: NQ's first 5 minutes moved about 75 points on a typical release, 1 in 5 moved over 160." */
function reactLine(rx) {
  if (!rx || !rx.m5) return '';
  return rx.name + ": NQ's first 5 minutes moved about " + rx.m5 + ' points on a typical release, 1 in 5 moved over ' + floor5(rx.p5) + ' (' + rx.n + ' past releases).';
}
function reactRows(rx) {
  if (!rx || !rx.m5) return [];
  const out = [['NQ, first 5 min', 'typical ' + rx.m5 + ' pts · 1 in 5 over ' + floor5(rx.p5)]];
  if (rx.m60) out.push(['NQ, first hour', 'typical ' + rx.m60 + ' pts · 1 in 5 over ' + floor5(rx.p60)]);
  if (rx.cont != null) out.push(['5-min move, an hour on', 'kept going ' + rx.cont + '% · held ' + rx.hold + '% · turned back ' + rx.fade + '%']);
  out.push(['Based on', rx.n + ' past releases']);
  return out;
}
/** forecast / previous / actual for one line, short (the card's note says what the words mean) */
function fpa(l, past) {
  const parts = [];
  if (l.a) parts.push(l.a + ' actual');
  if (l.f) parts.push(l.f + ' expected');
  if (l.p) parts.push(l.p + ' last time');
  if (!l.a && past) parts.push('actual not in the free feed');
  return parts.join(' · ');
}
const FPNOTE = 'Expected = the forecast; last time = the previous release. The actual figure comes out at the release time.';

/** events -> slots: high / medium one per (day, time, impact); low one per day */
function slots(ev) {
  const by = new Map(), out = [];
  for (const e of ev) {
    const imp = IMP[e.impact] ? e.impact : 'high';
    const key = imp === 'low' ? 'low|' + e.date : imp + '|' + e.date + '|' + (e.time || '');
    let s = by.get(key);
    if (!s) { s = { imp, date: e.date, time: e.time || '', ms: e.ms, items: [] }; by.set(key, s); out.push(s); }
    s.items.push(e); if (e.ms < s.ms) { s.ms = e.ms; s.time = e.time || ''; }
  }
  for (const s of out) {
    const t0 = short(s.items[0].title);
    s.title = s.imp === 'low' ? (s.items.length > 1 ? s.items.length + ' small releases' : t0) : (s.items.length > 1 ? t0 + ' + ' + (s.items.length - 1) + ' more' : t0);
    s.react = (s.items.find((e) => e.react) || {}).react || null;
  }
  return out.sort((a, b) => a.ms - b.ms || IMP[b.imp] - IMP[a.imp]);
}

const hub = {
  id: 'calendar', still: 8, clear: 0x030303,
  bloom: { strength: 0.9, radius: 0.55, threshold: 0.5 },
  orbit: { yaw: -0.25, pitch: 0.62, dist: 25, minPitch: 0.2, maxPitch: 1.4, drift: 0.12 },
  scout: { match: /^FOMC/, prefer: /New this time|Dropped since/i },
  one({ sl, wk }) {                                         // day-1219-hubplus: today in one line
    const now = Date.now(), nx = sl.find((s) => s.imp === 'high' && s.ms > now);
    const busy = (wk || []).reduce((a, d) => (!a || d.load > a.load ? d : a), null);
    const b = busy && busy.load > 0 ? ' Busiest of the next 7 days: ' + busy.wd + ' ' + H.md(busy.date) + ' (' + busy.high + ' big, ' + busy.medium + ' medium, ' + busy.low + ' small).' : ' The next 7 days are quiet.';
    if (!nx) return 'No big US release before the calendar ends.' + b;
    const days = Math.round((etMs(nx.date, '00:00') - etMs(iso(etParts(now)), '00:00')) / DAY);
    return 'Next big one: ' + short(nx.items[0].title) + ', ' + wd(nx.date) + ' ' + H.md(nx.date) + ' at ' + clock(nx.time) + ' ET (' + inDays(days) + ').' + b;
  },
  async data() {
    const ej = await maybe('../../nq/hubs/events.json');
    const full = !!(ej && Array.isArray(ej.events) && ej.events.length);
    const nw = full ? ej : await json('../../nq/news_week.json');
    const now = Date.now(), today = iso(etParts(now));
    const start = etMs(today, '00:00');
    let end = nw.to ? etMs(nw.to, '23:59') : start + 28 * DAY; if (end - start < 7 * DAY) end = start + 28 * DAY;
    const days = Math.max(7, Math.round((end - start) / DAY));
    const ev = (nw.events || []).filter((e) => e && e.date && e.title).map((e) => ({ ...e, impact: IMP[e.impact] ? e.impact : 'high', ms: etMs(e.date, e.time) }))
      .filter((e) => e.ms >= start && e.ms <= end).sort((a, b) => a.ms - b.ms);
    const sl = slots(ev);
    const rx = (full && ej.reactions) || {};
    for (const s of sl) s.rx = s.react ? rx[s.react] || null : null;
    let wk = full && Array.isArray(ej.week) ? ej.week.filter((d) => d && d.date >= today).slice(0, 7) : [];
    if (!wk.length) {                                       // the old file: count the big releases per day ourselves
      for (let i = 0; i < 7; i++) {
        const ds = iso(etParts(start + i * DAY + 12 * 3600e3)), n = ev.filter((e) => e.date === ds).length;
        wk.push({ date: ds, wd: wd(ds), high: n, medium: 0, low: 0, load: Math.min(1, n / 3) });
      }
    }
    const ageH = full && ej.asof ? (now - etMs(String(ej.asof).slice(0, 10), String(ej.asof).slice(11, 16))) / 3600e3 : 0;
    return { nw, ev, sl, wk, start, end, days, today, full, ageH, asof: full ? ej.asof : nw.built };
  },
  text({ sl, wk, nw, today, full, ageH, asof }) {
    put('span', H.md(today) + ' – ' + H.md(nw.to || ''));
    const now = Date.now(), nb = sl.find((s) => s.imp === 'high' && s.ms > now), nx = sl.find((s) => s.ms > now);
    const watch = sl.find((s) => s.imp !== 'low' && s.ms > now) || nx, ahead = sl.filter((s) => s.ms > now), cnt = { high: 0, medium: 0, low: 0 };
    for (const s of ahead) cnt[s.imp] += s.imp === 'low' ? s.items.length : s.items.length;
    put('count', full ? cnt.high + ' · ' + cnt.medium + ' · ' + cnt.low : String(cnt.high)); put('countK', full ? 'Big · mid · small ahead' : 'Big releases ahead');
    if (watch) { put('next', short(watch.items[0].title).slice(0, 32)); put('nextK', 'Next to watch (' + (watch.imp === 'high' ? 'big' : watch.imp === 'medium' ? 'mid' : 'small') + ')'); put('when', wd(watch.date) + ' ' + H.md(watch.date) + ' · ' + (watch.time ? clock(watch.time) : 'all day')); }
    else { put('next', '—'); put('when', '—'); }
    /* forecast / previous of the next big one, and NQ's record on the next release that has one */
    const fp = nb && (nb.items.find((e) => e.lines && e.lines.length) || {}).lines;
    const fpEl = document.querySelector('[data-k="fp"]');
    if (fpEl) { const l = fp && fp[0]; fpEl.closest('.ev-note').hidden = !l; if (l) fpEl.textContent = short(l.t) + ': ' + fpa(l, false) + '; the actual comes out at ' + clock(nb.time) + ' ET.'; }
    const rs = sl.find((s) => s.ms > now && s.rx), rEl = document.querySelector('[data-k="react"]');
    if (rEl) { const t = rs ? reactLine(rs.rx) : ''; rEl.closest('.ev-note').hidden = !t; if (t) rEl.textContent = (rs !== nb ? wd(rs.date) + ' · ' : '') + t; }
    /* the heat strip: one cell a day */
    const box = document.getElementById('evWeek');
    if (box && wk.length) {
      box.textContent = ''; const top = Math.max(...wk.map((d) => d.load));
      for (const d of wk) {
        const c = document.createElement('div'); c.className = 'ev-d' + (d.load > 0 && d.load === top ? ' is-top' : '') + (d.holiday ? ' is-hol' : '');
        c.style.setProperty('--l', String(Math.max(0.06, d.load)));
        const bar = document.createElement('i'), b = document.createElement('b'), n = document.createElement('span');
        b.textContent = d.date === today ? 'Today' : d.wd; n.textContent = d.holiday ? 'closed' : d.high ? d.high + ' big' : d.medium ? d.medium + ' mid' : d.low ? d.low + ' small' : 'quiet';
        c.title = d.wd + ' ' + H.md(d.date) + ': ' + (d.holiday ? short(d.holiday) : d.high + ' big, ' + d.medium + ' medium, ' + d.low + ' small');
        c.append(bar, b, n); box.appendChild(c);
      }
      box.hidden = false;
    }
    const st = document.querySelector('[data-k="stale"]');
    if (st) {
      const msg = !full ? 'Showing the big releases only: the full calendar comes with tonight\u2019s update.'
        : ageH > 36 ? 'Calendar from ' + H.md(String(asof)) + ' (' + Math.round(ageH / 24) + ' days old): tonight\u2019s update refreshes it.' : '';
      st.hidden = !msg; st.textContent = msg;
    }
    if (!nb) { put('big', 'None'); put('bigK', 'no big release in the window'); return; }
    put('bigK', 'to ' + short(nb.items[0].title));
    const tick = () => {
      const left = Math.max(0, nb.ms - Date.now()), d = Math.floor(left / DAY), h = Math.floor(left / 3600e3) % 24, m = Math.floor(left / 60e3) % 60, s = Math.floor(left / 1e3) % 60;
      put('big', (d ? d + 'd ' : '') + String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0'));
    };
    tick(); setInterval(tick, 1000);
  },
  build(ctx, { sl, wk, start, days, today }) {
    const { renderer } = ctx;
    const scene = new THREE.Scene();
    const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 500);
    const ang = (ms) => ((ms - start) / (days * DAY)) * Math.PI * 2;          // 0 = top of the dial, clockwise
    const at = (a, r, y = 0) => new THREE.Vector3(Math.sin(a) * r, y, -Math.cos(a) * r);
    const MINT = 0x8be9ad, tags = [];

    /* a dark room with a cool pool of light under the dial */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(240, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.02,0.045,0.035), vec3(0.004,0.005,0.006), smoothstep(-0.2, 0.5, y)); gl_FragColor = vec4(c,1.0); }',
    })));
    const floor = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec2 vU; void main(){ float r = length(vU); float a = exp(-r*r/60.0) * 0.5; gl_FragColor = vec4(vec3(0.06,0.14,0.10) * a, a); }',
    }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -1.2; scene.add(floor);

    /* the dial: black glass face, engraved circles (one per impact lane), a mint metal bezel */
    const face = new THREE.Mesh(new THREE.CylinderGeometry(R + 0.6, R + 0.75, 0.5, 128), new THREE.MeshStandardMaterial({ color: 0x060606, metalness: 0.7, roughness: 0.18, envMapIntensity: 0.35 }));
    face.position.y = -0.25; scene.add(face);
    const eng = new THREE.Mesh(new THREE.CircleGeometry(R + 0.5, 128), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; varying vec2 vU; void main(){ float r = length(vU);
        float g = smoothstep(0.03, 0.0, abs(fract(r / 0.9) - 0.5) - 0.48) * 0.05
          + smoothstep(0.05, 0.0, abs(r - ${LANE.high.r.toFixed(2)})) * 0.16 + smoothstep(0.04, 0.0, abs(r - ${LANE.medium.r.toFixed(2)})) * 0.10
          + smoothstep(0.03, 0.0, abs(r - ${LANE.low.r.toFixed(2)})) * 0.07;
        gl_FragColor = vec4(vec3(0.55, 0.95, 0.70) * g * uA, 1.0); }`,
    }));
    eng.rotation.x = -Math.PI / 2; eng.position.y = 0.011; scene.add(eng);
    const metal = new THREE.MeshStandardMaterial({ color: MINT, metalness: 1, roughness: 0.28 });
    const bezel = new THREE.Mesh(new THREE.TorusGeometry(R + 0.68, 0.11, 16, 160), metal); bezel.rotation.x = Math.PI / 2; scene.add(bezel);
    const hubM = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.62, 0.36, 48), new THREE.MeshStandardMaterial({ color: 0x3c6e4e, metalness: 1, roughness: 0.5, envMapIntensity: 0.5 })); hubM.position.y = 0.18; scene.add(hubM);

    /* one tick a day: Mondays long and bright, weekends dim */
    const ticks = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.9, roughness: 0.3, emissive: 0x102a1a }), days);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    for (let i = 0; i < days; i++) {
      const p = etParts(start + i * DAY + 12 * 3600e3), dow = WD.indexOf(p.weekday), mon = dow === 1, we = dow === 0 || dow === 6;
      const a = ang(start + i * DAY), L = mon ? 0.95 : 0.5;
      q.setFromAxisAngle(up, -a); m4.compose(at(a, R + 0.05 - L / 2, 0.06), q, new THREE.Vector3(mon ? 0.09 : 0.05, 0.06, L)); ticks.setMatrixAt(i, m4);
      c.set(we ? 0x304a3a : mon ? 0xd6ffe5 : MINT); ticks.setColorAt(i, c);
      if (mon && i > 1) tags.push({ el: ctx.tag('<i>' + esc(H.md(iso(p))) + '</i>', '#7AB991'), p: at(a, R + 1.3, 0.1), hide: true });
    }
    ticks.instanceColor.needsUpdate = true; scene.add(ticks);

    /* now: the hand */
    const now0 = Date.now(), aNow = ang(now0);
    const hand = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.05, R - 0.9), new THREE.MeshBasicMaterial({ color: 0xe6fff0 }));
    hand.geometry.translate(0, 0, -(R - 0.9) / 2 - 0.5); hand.position.y = 0.12; hand.rotation.y = -aNow; scene.add(hand);
    const tip = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xd6ffe5, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    tip.position.copy(at(aNow, R - 0.4, 0.14)); tip.scale.setScalar(1.1); scene.add(tip);
    tags.push({ el: ctx.tag('<b>Now</b>', '#D6FFE5'), p: at(aNow, R + 1.0, 0.2), hide: true });

    /* the seconds ring: one turn a minute, real time */
    const sec = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.02, 8, 96), new THREE.MeshBasicMaterial({ color: 0x3c6b4d })); sec.rotation.x = Math.PI / 2; sec.position.y = 0.06; scene.add(sec);
    const secDot = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xb0ffcd, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); secDot.scale.setScalar(0.5); scene.add(secDot);

    /* day-1220: the week heat ring: 7 wedges (today first, clockwise from the top), each lit by how loaded that day is */
    const WR0 = 1.35, WR1 = 2.75, loads = new Float32Array(7), topI = wk.reduce((b, d, i) => (d.load > (wk[b] ? wk[b].load : -1) ? i : b), 0);
    for (let i = 0; i < 7; i++) loads[i] = wk[i] ? wk[i].load : 0;
    const heat = new THREE.Mesh(new THREE.RingGeometry(WR0, WR1, 140, 1), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uL: { value: loads }, uA: { value: 0 }, uT: { value: 0 }, uTop: { value: topI } },
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uL[7]; uniform float uA; uniform float uT; uniform float uTop; varying vec2 vU;
        void main(){ float r = length(vU); float a = mod(atan(vU.x, vU.y) + 6.283185, 6.283185); float f = a / 6.283185 * 7.0; int i = int(floor(f)); float e = fract(f);
          float l = 0.0; for (int k = 0; k < 7; k++) { if (k == i) l = uL[k]; }
          float gap = smoothstep(0.0, 0.035, e) * smoothstep(1.0, 0.965, e);
          float rr = (r - ${WR0.toFixed(2)}) / ${(WR1 - WR0).toFixed(2)}; float fill = step(rr, 0.12 + 0.88 * l);
          float edge = smoothstep(0.0, 0.08, rr) * smoothstep(1.0, 0.9, rr);
          float pulse = (float(i) == uTop && l > 0.0) ? 0.85 + 0.15 * sin(uT * 2.2) : 1.0;
          vec3 cool = vec3(0.10, 0.32, 0.24), hot = vec3(0.62, 1.0, 0.78), white = vec3(0.92, 1.0, 0.96);
          vec3 col = mix(cool, hot, smoothstep(0.0, 0.6, l)); col = mix(col, white, smoothstep(0.7, 1.0, l));
          float base = 0.10 * gap * edge; float lit = fill * gap * edge * (0.25 + 0.75 * l) * pulse;
          gl_FragColor = vec4((vec3(0.18, 0.4, 0.3) * base + col * lit) * uA, 1.0); }`,
    }));
    heat.rotation.x = -Math.PI / 2; heat.position.y = 0.03; scene.add(heat);
    for (let i = 0; i < wk.length && i < 7; i++) {
      const d = wk[i], a = (i + 0.5) / 7 * Math.PI * 2, lab = d.date === today ? 'Today' : d.wd;
      if (d.load > 0 || i === 0) tags.push({ el: ctx.tag('<i>' + esc(lab) + (i === topI && d.load > 0 ? ' · busiest' : '') + '</i>', i === topI ? '#D6FFE5' : '#7AB991'), p: at(a, (WR0 + WR1) / 2, 0.15), hide: true, small: true });
    }

    /* the releases: moons on pillars of light, sized by impact */
    let sel = -1;
    const moons = [], picks = [], nextI = sl.findIndex((s) => s.imp === 'high' && s.ms > now0);
    const pilMat = (k) => new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
      vertexShader: 'varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; varying float vY; void main(){ float a = (0.25 + 0.75 * vY) * uA; gl_FragColor = vec4(vec3(${k}) * a, a); }`,
    });
    sl.forEach((s, i) => {
      const L = LANE[s.imp], nx = i === nextI, past = s.ms <= now0;
      const a = ang(s.imp === 'low' ? etMs(s.date, '12:00') : s.ms), base = at(a, L.r, 0), Hh = nx ? L.h + 0.9 : L.h, sz = nx ? L.s * 1.25 : L.s;
      const pil = new THREE.Mesh(new THREE.CylinderGeometry(s.imp === 'high' ? 0.035 : 0.025, s.imp === 'high' ? 0.035 : 0.025, Hh, 8, 1, true),
        pilMat(s.imp === 'high' ? '0.60, 1.00, 0.75' : s.imp === 'medium' ? '0.45, 0.92, 0.82' : '0.45, 0.62, 0.55'));
      pil.position.copy(base).setY(Hh / 2); scene.add(pil);
      const moon = new THREE.Mesh(new THREE.SphereGeometry(sz, s.imp === 'low' ? 24 : 48, s.imp === 'low' ? 16 : 32),
        new THREE.MeshStandardMaterial({ color: 0x0c1a12, metalness: 0.4, roughness: 0.35, emissive: nx ? 0xb0ffcd : L.emi, emissiveIntensity: 0 }));
      moon.position.copy(base).setY(Hh); scene.add(moon);
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: nx ? 0xa0ffc3 : L.halo, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.position.copy(moon.position); scene.add(halo);
      const orbit = nx ? new THREE.Mesh(new THREE.TorusGeometry(0.8, 0.012, 6, 96), new THREE.MeshBasicMaterial({ color: 0xb0ffcd, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })) : null;
      if (orbit) { orbit.position.copy(moon.position); orbit.rotation.set(1.2, 0.3, 0); scene.add(orbit); }
      const foot = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0x7affab, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      foot.position.copy(base).setY(0.05); foot.scale.setScalar(s.imp === 'high' ? 1 : 0.6); scene.add(foot);
      if (s.imp === 'high' && (i === nextI || tags.length < 12)) {
        const rr = s.rx && s.rx.m5 ? '<i>· NQ ~' + esc(s.rx.m5) + ' pts in 5 min</i>' : '';
        tags.push({ el: ctx.tag('<b>' + esc(H.md(s.date)) + '</b> <i>' + esc(short(s.items[0].title).replace(/ Price Index| m\/m| q\/q/g, '').slice(0, 22)) + '</i>' + rr, nx ? '#B0FFCD' : L.tag, Math.sin(a) > 0.2 ? 'r' : ''),
          p: moon.position.clone().add(new THREE.Vector3(0, sz + 0.65, 0)), hide: true });
      }
      moons.push({ pil, moon, halo, orbit, foot, next: nx, past, imp: s.imp, i });
      const dd = Math.round((etMs(s.date, '00:00') - start) / DAY);
      const rows = [['Day', wd(s.date) + ' ' + H.md(s.date)], ['Time', s.imp === 'low' && s.items.length > 1 ? 'through the day (ET)' : (s.time ? clock(s.time) + ' ET' : 'all day')],
        ['Impact', IMPWORD[s.imp]], ['From today', inDays(dd)]];
      const lines = [];
      for (const e of s.items) for (const l of (e.lines && e.lines.length ? e.lines : [{ t: e.title }])) if (lines.length < 4) lines.push([short(l.t), l.f || l.p || l.a ? fpa(l, past) : (e.time ? clock(e.time) + ' ET' : 'no forecast in the feed')]);
      const note = why(s.items[0].title) + (s.rx ? ' ' + reactLine(s.rx) : '') + (lines.some((x) => /expected|last time/.test(x[1])) ? ' ' + FPNOTE : '');
      picks.push({ p: moon.position, kick: (nx ? 'Next big release' : s.imp === 'high' ? 'Big release' : s.imp === 'medium' ? 'Medium release' : 'Small releases') + (past ? ' · out' : ''),
        title: s.title, color: nx ? '#B0FFCD' : L.tag, i, rows: rows.concat(lines, reactRows(s.rx)), note });
      if (s.imp === 'low' && s.items.length > 4) picks[picks.length - 1].rows.push(['And', (s.items.length - 4) + ' more small ones']);
    });

    /* time left: a stream of light along the dial from now to the next big release */
    let flow = null;
    if (nextI >= 0) {
      const a0 = aNow, a1 = ang(sl[nextI].ms), n = 96, pts = [], rL = LANE.high.r;
      for (let k = 0; k <= n; k++) pts.push(at(a0 + (a1 - a0) * k / n, rL, 0.08));
      flow = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 160, 0.045, 6, false), new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 }, uA: { value: 0 }, uL: { value: (a1 - a0) * rL } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: `uniform float uT; uniform float uA; uniform float uL; varying vec2 vUv; void main(){
          float s = vUv.x * uL; float dash = smoothstep(0.55, 0.0, abs(fract(s / 1.4 - uT * 0.35) - 0.5) * 2.0 - 0.15);
          float a = (0.25 + 0.75 * dash) * uA * (0.55 + 0.45 * vUv.x);
          gl_FragColor = vec4(vec3(0.52, 1.00, 0.69) * a, a); }`,
      }));
      scene.add(flow);
    }

    /* day-1219: a radar sweep turns round the dial (8 s a turn, from now), and ripples ring out from the next big release on the glass */
    const nxP = nextI >= 0 ? at(ang(sl[nextI].ms), LANE.high.r, 0) : null;
    const radar = new THREE.Mesh(new THREE.RingGeometry(WR1 + 0.1, R - 0.35, 128, 1), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uS: { value: aNow }, uA: { value: 0 }, uT: { value: 0 }, uN: { value: new THREE.Vector2(nxP ? nxP.x : 0, nxP ? -nxP.z : 0) }, uHasN: { value: nxP ? 1 : 0 } },
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uS; uniform float uA; uniform float uT; uniform vec2 uN; uniform float uHasN; varying vec2 vU;
        void main(){ float r = length(vU); float a = atan(vU.x, vU.y); float d = mod(uS - a + 12.566371, 6.283185);
          float trail = exp(-d * 2.2) * 0.42 + smoothstep(0.035, 0.0, d) * 0.7;
          float e = smoothstep(${(WR1 + 0.1).toFixed(2)}, ${(WR1 + 0.9).toFixed(2)}, r) * smoothstep(${(R - 0.35).toFixed(2)}, ${(R - 1.3).toFixed(2)}, r);
          float rp = 0.0; if (uHasN > 0.5) { float q = length(vU - uN); for (int k = 0; k < 2; k++) { float ph = fract(uT * 0.32 + float(k) * 0.5); rp += exp(-pow((q - ph * 4.5) * 5.0, 2.0)) * (1.0 - ph) * 0.9; } }
          gl_FragColor = vec4(vec3(0.45, 1.0, 0.62) * (trail * e + rp * smoothstep(${(R - 0.35).toFixed(2)}, ${(R - 0.9).toFixed(2)}, r)) * uA, 1.0); }`,
    }));
    radar.rotation.x = -Math.PI / 2; radar.position.y = 0.035; scene.add(radar);

    return {
      scene, camera, target: new THREE.Vector3(0, 0.6, 0), tags, picks,
      onPick: (it) => { sel = it ? it.i : -1; },
      fit: (a) => (a < 0.7 ? 1.55 : a < 1.1 ? 1.15 : 0.95),
      shift: (a) => (a < 0.8 ? 0.16 : 0),
      update(t) {
        eng.material.uniforms.uA.value = H.ease(t / 1.6);
        heat.material.uniforms.uA.value = H.smooth(0.6, 2.0, t); heat.material.uniforms.uT.value = t;
        radar.material.uniforms.uS.value = aNow + Math.max(0, t - 2.0) * (Math.PI * 2 / 8); radar.material.uniforms.uT.value = t; radar.material.uniforms.uA.value = H.smooth(2.0, 3.0, t);
        const sa = (((Date.now() / 1000) % 60) / 60) * Math.PI * 2;
        secDot.position.set(Math.sin(sa) * 1.0, 0.08, -Math.cos(sa) * 1.0);
        for (let k = 0; k < moons.length; k++) {
          const m = moons[k], q2 = H.smooth(1.0 + Math.min(m.i, 24) * 0.08, 2.2 + Math.min(m.i, 24) * 0.08, t), pulse = m.next ? 0.5 + 0.5 * Math.sin(t * 2.0) : 0.5;
          const w = m.imp === 'high' ? 1 : m.imp === 'medium' ? 0.75 : 0.5, dim = m.past ? 0.45 : 1;
          m.pil.material.uniforms.uA.value = q2 * (m.next ? 0.9 : 0.5 * w) * dim;
          m.moon.material.emissiveIntensity = q2 * (m.next ? 0.9 + 0.3 * pulse : 0.55 * (0.6 + 0.4 * w)) * dim;
          const on = sel === m.i;
          m.halo.material.opacity = q2 * (on ? 0.85 : m.next ? 0.55 + 0.35 * pulse : 0.3 * w) * dim;
          m.halo.scale.setScalar((on ? 3.0 + 0.4 * Math.sin(t * 4) : m.next ? 2.4 + 0.5 * pulse : 1.4) * (m.imp === 'low' ? 0.55 : m.imp === 'medium' ? 0.75 : 1));
          if (on) m.pil.material.uniforms.uA.value = q2;
          m.foot.material.opacity = q2 * 0.5 * w * dim;
          if (m.orbit) { m.orbit.material.opacity = q2 * 0.6; m.orbit.rotation.z = t * 0.5; }
        }
        if (flow) { flow.material.uniforms.uT.value = t; flow.material.uniforms.uA.value = H.smooth(1.8, 3.0, t); }
        for (let k = 0; k < tags.length; k++) tags[k].hide = t < 2.4;
      },
    };
  },
};
boot(hub);
