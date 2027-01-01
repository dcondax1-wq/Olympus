/* Hub 03 · Event clock (day-1218-hubs; day-1220-hubs-events: every US release by impact, the week's heat ring, NQ's past reactions,
 * forecast / previous, a countdown to the next big one). Data: nq/hubs/events.json (tools/hubs/events_build.py, nightly), falling back
 * to nq/news_week.json (the big releases only) when that file is missing. One turn of the dial = today to the file's last day, one tick a
 * day (Mondays long, weekends dim). Moons sit in three lanes by impact: big moons on tall pillars (high), mid moons (medium), small dim
 * moons near the rim (low: one a day, holding that day's small releases). The inner heat ring has one wedge per coming day, brighter the
 * more that day carries. The bright hand is now; a stream of light runs from now to the next big release while the sheet counts down
 * live (real seconds). Look: black glass dial, mint metal, cool white light. Focal point: the next big moon.
 * team wave 12-25 (t-hubs-a): a watch you could pick up. A sunray-brushed black dial under a studio light, a polished bezel, cut metal markers
 * and lacquered balls on steel posts, every one of them casting its own soft shadow. The radar sweep, ripples and halos are gone. */
import { boot, json, maybe, put, H, THREE } from './hubs.js?v=13';
import { GLSL, WVERT, polish, filmed, sheet } from './filmkit.js?v=7';

const R = 7, DAY = 86400e3;
const ETP = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', weekday: 'short' });
function etParts(ms) {
  const p = {}; ETP.formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; });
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
const short = (s) => String(s || '').replace(/\s*\([^)]*\)\s*$/, '').replace(/^FOMC\b/, 'Fed').replace(/^Non-Farm Payrolls$/, 'Jobs report');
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
  bloom: { strength: 0.35, radius: 0.5, threshold: 0.85 },
  orbit: { yaw: -0.25, pitch: 1.05, dist: 25, minPitch: 0.2, maxPitch: 1.4, drift: 0.08 },
  scout: { match: /^FOMC/, prefer: /New this time|Dropped since/i },
  full({ sl, wk }) {                                         // day-1219-hubplus: today in one line
    const now = Date.now(), nx = sl.find((s) => s.imp === 'high' && s.ms > now);
    const busy = (wk || []).reduce((a, d) => (!a || d.load > a.load ? d : a), null);
    const b = busy && busy.load > 0 ? ' Busiest of the next 7 days: ' + busy.wd + ' ' + H.md(busy.date) + ' (' + busy.high + ' big, ' + busy.medium + ' medium, ' + busy.low + ' small).' : ' The next 7 days are quiet.';
    if (!nx) return 'No big US release before the calendar ends.' + b;
    const days = Math.round((etMs(nx.date, '00:00') - etMs(iso(etParts(now)), '00:00')) / DAY);
    return 'Next big one: ' + short(nx.items[0].title) + ', ' + wd(nx.date) + ' ' + H.md(nx.date) + ' at ' + clock(nx.time) + ' ET (' + inDays(days) + ').' + b;
  },
  one(data) {                                               // 12-25: one plain sentence; the longer line stays in 'More'
    sheet(hub.full(data));
    const nx = data.sl.find((q) => q.imp === 'high' && q.ms > Date.now()); if (!nx) return 'No big US release is on the calendar that could swing NQ hard.';
    return 'The next release that can swing NQ hard is ' + short(nx.items[0].title) + ', ' + wd(nx.date) + ' ' + H.md(nx.date) + (nx.time ? ' at ' + clock(nx.time) + ' ET.' : '.');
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
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 500);
    const ang = (ms) => ((ms - start) / (days * DAY)) * Math.PI * 2;          // 0 = top of the dial, clockwise
    const at = (a, r, y = 0) => new THREE.Vector3(Math.sin(a) * r, y, -Math.cos(a) * r);
    const MINT = 0x8be9ad, tags = [];

    /* a black room */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(240, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: GLSL + 'varying vec3 vD; void main(){ float y = normalize(vD).y; gl_FragColor = vec4(film(vec3(.0010,.0024,.0019) * smoothstep(-1.2, .3, y)), 1.); }',
    })));

    /* the dial: one shader paints the brushed face, the engraved lanes, the week ring and the shadow of everything standing on it */
    const TINT = 0x9fe8c0, WR0 = 1.35, WR1 = 2.75, loads = new Float32Array(7), topI = wk.reduce((b, d, i) => (d.load > (wk[b] ? wk[b].load : -1) ? i : b), 0);
    for (let i = 0; i < 7; i++) loads[i] = wk[i] ? wk[i].load : 0;
    const NSH = 28, shB = [...Array(NSH)].map(() => new THREE.Vector4(0, -9, 0, 0));      // xyz + size of each ball (set below)
    const nxI = sl.findIndex((s) => s.imp === 'high' && s.ms > Date.now()), aN0 = ang(Date.now()), aN1 = nxI >= 0 ? ang(sl[nxI].ms) : aN0;
    const DU = { uA: { value: 0 }, uL: { value: loads }, uTop: { value: topI }, uSh: { value: shB }, uGo: { value: 0 }, uArc: { value: new THREE.Vector2(aN0, aN1) }, uHand: { value: aN0 } };
    const face = new THREE.Mesh(new THREE.CircleGeometry(R + 0.62, 160), new THREE.ShaderMaterial({ uniforms: DU, vertexShader: WVERT,
      fragmentShader: GLSL + `uniform float uL[7]; uniform float uA; uniform float uTop; uniform vec4 uSh[${NSH}]; uniform float uGo; uniform vec2 uArc; uniform float uHand; varying vec3 vW;
        float ln(float r, float at, float w){ float f = fwidth(r); return 1. - smoothstep(w, w + f * 1.5, abs(r - at)); }
        void main(){ vec2 p = vW.xz; float r = length(p), a = mod(atan(p.x, -p.y) + 6.283185, 6.283185); vec3 V = normalize(cameraPosition - vW), L = normalize(vec3(-.55,.72,.42)), tint = vec3(.45,.86,.62);
          /* sunray brushing: the grain runs out from the centre, so the light opens in two fans that turn with the view */
          vec3 T = vec3(p.x, 0., p.y) / max(r, .001), h = normalize(L + V); float gr = n2(vec2(a * 210., r * .35)) * .6 + n2(vec2(a * 620., r * .2)) * .4;
          float inner = 1. - smoothstep(${WR0.toFixed(2)} - .1, ${WR0.toFixed(2)} - .06, r), ring = smoothstep(${WR0.toFixed(2)}, ${WR0.toFixed(2)} + .02, r) * (1. - smoothstep(${WR1.toFixed(2)}, ${WR1.toFixed(2)} + .02, r));
          vec3 G = normalize(cross(vec3(0.,1.,0.), T)); float th = dot(h, G) + (gr - .5) * .05, fan = pow(max(1. - th * th, 0.), 90.) , wide = pow(max(1. - th * th, 0.), 9.);
          vec3 c = vec3(.0045,.0062,.0056) + tint * (wide * .020 + fan * .13) * (.55 + .9 * gr); vec3 rf = studio(reflect(-V, vec3(0.,1.,0.)), tint, .35);
          c += rf * (.015 + .5 * pow(1. - V.y, 5.));
          /* the week heat ring: seven enamel plates let into the dial, lit by how much each day carries */
          float f = a / 6.283185 * 7.; int id = int(floor(f)); float l = 0.; for (int k = 0; k < 7; k++) if (k == id) l = uL[k];
          float gp = min(fract(f), 1. - fract(f)) * r * .9, pl = ring * smoothstep(.03, .045, gp), bev = ring * (1. - smoothstep(.045, .10, min(gp, min(r - ${WR0.toFixed(2)}, ${WR1.toFixed(2)} - r))));
          vec3 en = mix(vec3(.004,.010,.008), vec3(.10,.42,.24), smoothstep(0., 1., l)) * (.6 + .5 * smoothstep(${WR0.toFixed(2)}, ${WR1.toFixed(2)}, r)) + rf * .05;
          c = mix(c, vec3(.0008), ring); c = mix(c, en * (float(id) == uTop && l > 0. ? 1.7 : 1.), pl); c += tint * bev * pl * .05 * (.4 + .6 * dot(T.xz, normalize(vec2(-.55,.42))));
          /* engraved lanes */
          float eg = ln(r, ${LANE.high.r.toFixed(2)}, .010) + ln(r, ${LANE.medium.r.toFixed(2)}, .008) * .7 + ln(r, ${LANE.low.r.toFixed(2)}, .008) * .5; c += tint * eg * .035;
          /* the way from now to the next big release, a lit channel in its lane */
          float da = mod(a - uArc.x + 6.283185, 6.283185), sp = mod(uArc.y - uArc.x + 6.283185, 6.283185);
          float on = step(da, sp * uGo) * step(.0001, sp); float d = abs(r - ${LANE.high.r.toFixed(2)}); c += vec3(.35,1.,.62) * on * (.75 * (1. - smoothstep(.028, .045, d)) + .07 * exp(-d * 9.));
          /* shadows and the light each ball gives back */
          float sh = 1.; for (int i = 0; i < ${NSH}; i++) { vec4 b = uSh[i]; if (b.w <= 0.) continue; vec2 q = p - (b.xz - L.xz / L.y * b.y); float w = b.w * (1. + b.y * .16); sh *= 1. - .78 * (1. - smoothstep(w * .45, w * 1.35, length(q))) * (1. - b.y * .06);
            vec2 e = p - b.xz, dir = -normalize(L.xz); float al = clamp(dot(e, dir), 0., b.y / L.y * length(L.xz)); sh *= 1. - .45 * (1. - smoothstep(.02, .06 + al * .02, length(e - dir * al))); }
          vec2 hd = vec2(sin(uHand), -cos(uHand)), hs = p + L.xz / L.y * .16; float hl = clamp(dot(hs, hd), .4, 6.6); sh *= 1. - .6 * (1. - smoothstep(.05, .14, length(hs - hd * hl)));
          c *= sh; c *= 1. - .6 * smoothstep(R0 - .55, R0, r);
          gl_FragColor = vec4(film(c * uA), 1.); }`.replace(/R0/g, (R + 0.62).toFixed(2)) }));
    face.rotation.x = -Math.PI / 2; scene.add(face);

    /* the case: a polished bezel turned from one profile (inner chamfer, crown, outer flank), standing on black */
    const prof = [[R + 0.60, -0.02], [R + 0.62, 0.10], [R + 0.74, 0.30], [R + 0.80, 0.33], [R + 0.98, 0.33], [R + 1.04, 0.30], [R + 1.12, 0.12], [R + 1.13, -0.5], [R + 0.9, -0.9]].map(([x, y]) => new THREE.Vector2(x, y));
    const fine = []; for (let i = 0; i < prof.length - 1; i++) for (let k = 0; k < 6; k++) fine.push(prof[i].clone().lerp(prof[i + 1], k / 6)); fine.push(prof[prof.length - 1]);
    const metal = polish({ color: 0x5f7268, metal: 1, rough: 0.14, tint: TINT }), steel = polish({ color: 0xc4d2ca, metal: 1, rough: 0.22, tint: TINT });
    const bezel = new THREE.Mesh(new THREE.LatheGeometry(fine, 192), metal); metal.side = THREE.DoubleSide; scene.add(bezel);
    const hubM = new THREE.Mesh(new THREE.LatheGeometry([[0, 0.34], [0.30, 0.34], [0.38, 0.30], [0.42, 0.20], [0.42, 0]].map(([x, y]) => new THREE.Vector2(x, y)), 64), steel); scene.add(hubM);

    /* one tick a day: Mondays long and bright, weekends dim */
    const ticks = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), polish({ color: 0xffffff, metal: 1, rough: 0.2, tint: TINT, emi: 0x9fffc8, emiK: 0.10 }), days);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    for (let i = 0; i < days; i++) {
      const p = etParts(start + i * DAY + 12 * 3600e3), dow = WD.indexOf(p.weekday), mon = dow === 1, we = dow === 0 || dow === 6;
      const a = ang(start + i * DAY), L = mon ? 0.95 : 0.5;
      q.setFromAxisAngle(up, -a); m4.compose(at(a, R + 0.4 - L / 2, 0.05), q, new THREE.Vector3(mon ? 0.13 : 0.07, 0.10, L)); ticks.setMatrixAt(i, m4);
      c.set(we ? 0x304a3a : mon ? 0xd6ffe5 : MINT); ticks.setColorAt(i, c);
      if (mon && i > 1) tags.push({ el: ctx.tag('<i>' + esc(H.md(iso(p))) + '</i>', '#7AB991'), p: at(a, R + 1.5, 0.1), hide: true });
    }
    ticks.instanceColor.needsUpdate = true; scene.add(ticks);

    /* now: the hand */
    const now0 = Date.now(), aNow = ang(now0);
    const hs = new THREE.Shape(); hs.moveTo(-0.10, 0.9); hs.lineTo(0.10, 0.9); hs.lineTo(0.05, -(R - 0.5)); hs.lineTo(0, -(R - 0.3)); hs.lineTo(-0.05, -(R - 0.5)); hs.closePath();
    const hg = new THREE.ExtrudeGeometry(hs, { depth: 0.05, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.025, bevelSegments: 2 }); hg.rotateX(Math.PI / 2);
    const hand = new THREE.Mesh(hg, polish({ color: 0xeef8f2, metal: 1, rough: 0.14, tint: TINT, emi: 0xd6ffe5, emiK: 0.06 })); hand.position.y = 0.30; hand.rotation.y = -aNow; scene.add(hand);
    tags.push({ key: true, el: ctx.tag('<b>Now</b>', '#D6FFE5'), p: at(aNow, R + 1.0, 0.2), hide: true });

    /* the seconds: a small bright bead inside the week ring, one turn a minute, real time */
    const secDot = new THREE.Mesh(new THREE.SphereGeometry(0.07, 20, 14), polish({ color: 0xffffff, metal: 0, rough: 0.2, tint: TINT, emi: 0xc8ffdc, emiK: 1.2 })); scene.add(secDot);

    for (let i = 0; i < wk.length && i < 7; i++) {
      const d = wk[i], a = (i + 0.5) / 7 * Math.PI * 2, lab = d.date === today ? 'Today' : d.wd;
      if (d.load > 0 || i === 0) tags.push({ el: ctx.tag('<i>' + esc(lab) + (i === topI && d.load > 0 ? ' · busiest' : '') + '</i>', i === topI ? '#D6FFE5' : '#7AB991'), p: at(a, (WR0 + WR1) / 2, 0.15), hide: true, small: true });
    }

    /* the releases: moons on pillars of light, sized by impact */
    let sel = -1;
    const moons = [], picks = [], nextI = sl.findIndex((s) => s.imp === 'high' && s.ms > now0);
    const POST = new THREE.CylinderGeometry(0.03, 0.03, 1, 16, 1, true), BALL = new THREE.SphereGeometry(1, 64, 48), BALL2 = new THREE.SphereGeometry(1, 32, 24), CAP = new THREE.CylinderGeometry(0.09, 0.12, 0.06, 32);
    sl.forEach((s, i) => {
      const L = LANE[s.imp], nx = i === nextI, past = s.ms <= now0;
      const a = ang(s.imp === 'low' ? etMs(s.date, '12:00') : s.ms), base = at(a, L.r, 0), Hh = nx ? L.h + 0.9 : L.h, sz = nx ? L.s * 1.25 : L.s;
      const pil = new THREE.Mesh(POST, steel); pil.scale.set(s.imp === 'high' ? 1.2 : 0.8, Hh, s.imp === 'high' ? 1.2 : 0.8); pil.position.copy(base).setY(Hh / 2); scene.add(pil);
      const moon = new THREE.Mesh(s.imp === 'low' ? BALL2 : BALL, polish({ color: past ? 0x26302b : nx ? 0xd8ffe8 : s.imp === 'high' ? 0x1f9a5c : s.imp === 'medium' ? 0x13705f : 0x3d5549, metal: 0, rough: 0.12, tint: TINT, emi: nx ? 0xb8ffd4 : L.emi, emiK: nx ? 0.34 : 0.05 }));
      moon.scale.setScalar(sz); moon.position.copy(base).setY(Hh); scene.add(moon);
      if (i < NSH) shB[i].set(moon.position.x, moon.position.y, moon.position.z, sz);
      const cap = new THREE.Mesh(CAP, steel); cap.scale.setScalar(s.imp === 'high' ? 1.3 : 0.8); cap.position.copy(base).setY(0.03); scene.add(cap);
      if (s.imp === 'high' && (i === nextI || tags.length < 14)) {
        const rr = s.rx && s.rx.m5 ? '<i>· NQ ~' + esc(s.rx.m5) + ' pts in 5 min</i>' : '';
        tags.push({ key: nx, el: ctx.tag('<b>' + esc(H.md(s.date)) + '</b> <i>' + esc(short(s.items[0].title).replace(/ Price Index| m\/m| q\/q/g, '').slice(0, 22)) + '</i>' + rr, nx ? '#B0FFCD' : L.tag, Math.sin(a) > 0.2 ? 'r' : ''),
          p: moon.position.clone().add(new THREE.Vector3(0, sz + 0.65, 0)), hide: true });
      }
      moons.push({ pil, moon, cap, Hh, sz, next: nx, past, imp: s.imp, i });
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

    return filmed({
      scene, camera, target: new THREE.Vector3(0, 0.5, 0), tags, picks,
      onPick: (it) => { sel = it ? it.i : -1; },
      update(t) {
        DU.uA.value = H.ease(t / 1.6); DU.uGo.value = H.smooth(1.4, 3.2, t);
        const sa = (((Date.now() / 1000) % 60) / 60) * Math.PI * 2; secDot.position.set(Math.sin(sa) * 0.9, 0.08, -Math.cos(sa) * 0.9);
        for (const m of moons) {                                  // each ball rises out of the dial on its post, once
          const q2 = H.ease((t - 0.6 - Math.min(m.i, 24) * 0.05) / 1.3), y = Math.max(0.02, m.Hh * q2), on = sel === m.i;
          m.pil.scale.y = y; m.pil.position.y = y / 2; m.moon.position.y = y; m.moon.scale.setScalar(m.sz * (on ? 1.18 : 1) * (0.2 + 0.8 * q2)); m.moon.material.uniforms.uEK.value = (m.next ? 0.34 : 0.05) + (on ? 0.4 : 0);
          if (m.i < NSH) { shB[m.i].y = y; shB[m.i].w = m.sz * q2; }
        }
        for (const g of tags) g.hide = t < 2.4;
      },
    }, { redraw: ctx.redraw, dist: 25, hw: R + 0.9, hh: 7.6 });
  },
};
boot(hub);
