/* Data hub "World clock" (wave 12-26, lane d-world). The Earth lit by the real sun of that minute; the stock markets that are open glow and send
 * lines to Chicago, where NQ trades. The ring around it is one NQ day laid out by where the sun stands: at each of the 276 five-minute steps
 * its height IS NQ's usual size there (nq/hubs/worldclock.json). Every market opens on its own clock (IANA zones), never on a fixed offset.
 * Land: worldland.json (Natural Earth, public domain). No live price is read or shown. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=12';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=6';
import { cmeClosed, addDays } from './strip.js?v=4';

const N = 276, R = 10, RING = 12.3, BASE = -6.2, HP = 1.2, TAU = Math.PI * 2, RAD = Math.PI / 180, ET = 'America/New_York';
const PART = ['Asia', 'Europe', 'New York', 'Last hour'], COL = ['#8C9BFF', '#4FD9CF', '#7FD4FF', '#7C8794'], CV = ['--dw-a', '--dw-e', '--dw-n', '--dw-d'];
const ease1 = (a, b, dt, k) => a + (b - a) * (1 - Math.exp(-dt * k));

/* ---- clocks ---- */
const fmtOf = {};
function wall(ms, zone) {
  const f = fmtOf[zone] || (fmtOf[zone] = new Intl.DateTimeFormat('en-US', { timeZone: zone, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })), o = {};
  for (const p of f.formatToParts(new Date(ms))) o[p.type] = +p.value;
  return { iso: o.year + '-' + String(o.month).padStart(2, '0') + '-' + String(o.day).padStart(2, '0'), min: (o.hour % 24) * 60 + o.minute, utc: Date.UTC(o.year, o.month - 1, o.day, o.hour % 24, o.minute) };
}
/** minutes east of UTC in a zone at an instant */
export const offset = (ms, zone) => Math.round((wall(ms, zone).utc - Math.floor(ms / 60000) * 60000) / 60000);
const dayMs = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10));
/** the instant a local wall clock shows `min` on day iso */
export function atLocal(iso, min, zone) { const g = dayMs(iso) + min * 60000; let t = g - offset(g, zone) * 60000; t = g - offset(t, zone) * 60000; return t; }
/** the instant slot s (5 minutes, 0 = 6 PM New York the evening before) of session day iso begins */
export const slotMs = (iso, s) => atLocal(addDays(iso, -1), 1080, ET) + s * 300000;
const wd = (iso) => new Date(dayMs(iso)).getUTCDay();
const dead = (iso) => wd(iso) === 0 || wd(iso) === 6 || cmeClosed(iso);
/** which session day and slot it is now; when NQ rests: the next session day at this clock time and the instant it opens */
export function nowSlot(ms) {
  const w = wall(ms, ET); let d = w.min >= 1080 ? addDays(w.iso, 1) : w.iso, s = Math.floor(((w.min + 360) % 1440) / 5), rest = null;
  if (dead(d) || s >= N) { if (s >= N || w.min >= 1080) d = w.min >= 1080 ? d : addDays(w.iso, 1); while (dead(d)) d = addDays(d, 1); rest = slotMs(d, 0); s = Math.min(N - 1, s); }
  return { day: d, s, opens: rest };
}
/** a market's open and close in slots of session day iso (may run past the ends) */
export function hours(c, iso) {
  const z = slotMs(iso, 0), e = slotMs(iso, N);
  for (const L of [addDays(iso, -1), iso, addDays(iso, 1)]) { const a = atLocal(L, c.open, c.zone), b = atLocal(L, c.close, c.zone); if (b > z && a < e && wd(L) > 0 && wd(L) < 6 && a >= z) {
    const at = (m) => (atLocal(L, m, c.zone) - z) / 300000, early = (c.half || {})[L], r = { a: at(c.open), b: at(early || c.close), day: L, early: early || 0, shut: (c.shut || []).includes(L), known: (c.years || []).includes(+L.slice(0, 4)) };
    if (c.lunch && c.lunch[0] < (early || c.close)) r.lunch = [at(c.lunch[0]), at(c.lunch[1])];
    return r;
  } }
  return null;
}
/** 'open' | 'lunch' | 'holiday' | 'closed': what a market does in slot s of the day its hours h were worked out for (null = weekend there) */
export const state = (h, s) => (!h || s < h.a || s >= h.b ? 'closed' : h.shut ? 'holiday' : h.lunch && s >= h.lunch[0] && s < h.lunch[1] ? 'lunch' : 'open');
const SAYS = { open: 'Open at this time', lunch: 'Lunch break at this time', holiday: 'Closed: a holiday', closed: 'Closed at this time' };
const clock = (m) => { const t = ((Math.round(m) % 1440) + 1440) % 1440, h = Math.floor(t / 60); return ((h + 11) % 12 + 1) + ':' + String(t % 60).padStart(2, '0') + (t < 720 ? ' AM' : ' PM'); };
const short = (m) => clock(m).replace(':00', '');
const sClock = (s) => clock(s * 5 + 1080);
/** where the sun stands straight overhead: { lon, lat } in degrees */
export function sun(ms) {
  const d = new Date(ms), n = (ms - Date.UTC(d.getUTCFullYear(), 0, 1)) / 86400000, g = TAU / 365.24 * (n - 0.5);
  const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const ut = d.getUTCHours() * 60 + d.getUTCMinutes() + d.getUTCSeconds() / 60;
  let lon = 180 - (ut + eq) / 4; lon = ((lon + 540) % 360) - 180;
  return { lon, lat: dec / RAD };
}
const vec = (lon, lat, r = 1) => new THREE.Vector3(Math.cos(lat * RAD) * Math.sin(lon * RAD), Math.sin(lat * RAD), Math.cos(lat * RAD) * Math.cos(lon * RAD)).multiplyScalar(r);
const list = (a) => (a.length < 2 ? a[0] || '' : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]);
const span = (ms) => { const m = Math.max(1, Math.round(ms / 60000)), h = Math.floor(m / 60); return h >= 48 ? Math.round(h / 24) + ' days' : h ? h + ' h' + (m % 60 && h < 10 ? ' ' + m % 60 + ' min' : '') : m + ' min'; };

const S = { sel: 0, day: '', subs: [] };
/** what the page is about, worked out once for the chosen session day */
function plan(D) {
  const now = nowSlot(Date.now()), day = now.day, dst = offset(slotMs(day, 186), ET) === -240;
  const C = D.cities.map((c) => ({ ...c, h: hours(c, day) })), eu = C.find((c) => c.id === 'lon').h.a;
  const partOf = (s) => (s < eu ? 0 : s < 186 ? 1 : s < 264 ? 2 : 3);
  return { now, day, C, partOf, pace: D.pace[dst ? 'summer' : 'winter'], dst, open: (s) => C.filter((c) => state(c.h, s) === 'open'), is: (w, s) => C.filter((c) => state(c.h, s) === w) };
}

function sheet(D, P) {
  const pts = (s) => D.pts[s], f0 = (x) => H.int(x);
  const wd = (k) => new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', weekday: 'long' }).format(new Date(dayMs(P.day) + k * 864e5)), wkd = wd(0), eve = wd(-1);      // the day starts at 6 PM the evening before
  let sc = null;
  const g = document.getElementById('gantt'), rows = P.C.filter((c) => c.h).sort((a, b) => a.h.a - b.h.a).map((c) => {
    const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dw-tr"><i></i><u></u></span><span></span>'; d.children[0].textContent = c.name;
    const i = d.querySelector('i'), a = Math.max(0, c.h.a), b = Math.min(N, c.h.b); i.style.left = a / N * 100 + '%'; i.style.width = (b - a) / N * 100 + '%'; i.style.setProperty('--c', 'var(' + CV[P.partOf(a)] + ')');
    d.children[2].textContent = c.h.shut ? 'holiday' : short(c.h.a * 5 + 1080) + ' to ' + short(c.h.b * 5 + 1080); if (c.h.shut) i.style.width = 0;
    if (c.h.lunch && !c.h.shut) { const e = document.createElement('em'); e.style.left = c.h.lunch[0] / N * 100 + '%'; e.style.width = (c.h.lunch[1] - c.h.lunch[0]) / N * 100 + '%'; i.after(e); }
    g.appendChild(d); return { c, d };
  });
  put('ganttDay', wkd + ', ' + H.md(P.day) + '. The line is the time you picked. New York and Europe change their clocks in different weeks: these hours are right for this day.' + (P.C.some((c) => c.h && c.h.lunch && !c.h.shut) ? ' The gap in a bar is the lunch break.' : '') + (P.C.some((c) => c.h && c.h.early && !c.h.shut) ? ' Closing early that day: ' + list(P.C.filter((c) => c.h && c.h.early && !c.h.shut).map((c) => c.name)) + '.' : ''));
  const chips = [['Now', null], ...['tyo', 'lon', 'nyc'].map((i) => { const c = P.C.find((x) => x.id === i); return [c.name, c.h ? c.h.a : 0]; })], box = document.getElementById('jump'), bs = [];
  if (P.now.opens) chips[0][0] = 'This hour';
  for (const [t, s] of chips) { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; const at = () => (s === null ? P.now.s : s); b.addEventListener('click', () => set(at())); box.appendChild(b); bs.push([b, at]); }
  const show = () => {
    const s = S.sel, k = P.pace[s], on = P.open(s).map((c) => c.name), rest = P.now.opens;
    put('big', f0(pts(s)) + ' pts'); put('asof', 'usual 5 minutes at ' + sClock(s));
    const nx = P.C.filter((c) => c.h && !c.h.shut && c.h.a > s + 0.5).sort((a, b) => a.h.a - b.h.a)[0];
    put('usd', '$' + H.int(pts(s) * 2)); put('rel', k.toFixed(1) + 'x'); put('next', nx ? nx.name : 'None left'); put('nextK', nx ? 'opens next, ' + span((nx.h.a - s) * 300000) + ' later' : 'until 6 PM');
    const hol = P.is('holiday', s).map((c) => c.name), eat = P.is('lunch', s).map((c) => c.name), why = (hol.length ? ' ' + list(hol) + (hol.length > 1 ? ' have' : ' has') + ' a holiday.' : '') + (eat.length ? ' ' + list(eat) + (eat.length > 1 ? ' are' : ' is') + ' at lunch.' : '');
    const who = on.length ? list(on) + (on.length > 1 ? ' are' : ' is') + ' open.' : 'No big stock market is open.', pace = k >= 1.25 ? 'NQ runs ' + k.toFixed(1) + 'x its usual pace here.' : k <= 0.8 ? 'NQ is slow here: ' + k.toFixed(1) + 'x its usual pace.' : 'NQ runs at about its usual pace.';
    oneLine(rest ? 'NQ is closed and opens in ' + span(P.now.opens - Date.now()) + '. ' + (s < 72 ? eve : wkd) + ' ' + sClock(s) + ': ' + (on.length ? list(on) + ' open' : 'no big market open') + ', NQ at ' + k.toFixed(1) + 'x its usual pace.' + why : who + why + ' ' + pace);
    for (const r of rows) { r.d.classList.toggle('is-open', state(r.c.h, s) === 'open'); r.d.querySelector('u').style.left = (s + 0.5) / N * 100 + '%'; }
    for (const [b, x] of bs) b.setAttribute('aria-pressed', String(Math.abs(x() - s) < 1));
    for (const f of S.subs) f(s);
  };
  const set = (s, jump) => { s = H.clamp(Math.round(s), 0, N - 1); S.sel = s; if (sc) sc.value(s); show(); };
  S.set = set; S.sel = P.now.opens ? 186 : P.now.s;                 // at rest the page opens on the 9:30 bell, not on an empty hour
  sc = scrub({ label: 'Time in New York', n: N, value: S.sel, walk: true, fmt: sClock, on: (i) => { S.sel = i; show(); } });
  show();
  if (!P.now.opens) setInterval(() => { const q = nowSlot(Date.now()); if (q.day !== P.day || q.opens || q.s === P.now.s) return; const on = S.sel === P.now.s; P.now.s = q.s; if (on) set(q.s); }, 20000);      // 'Now' keeps up with the clock
}

function words(D) {
  { const y = +D.P.day.slice(0, 4), no = D.cities.filter((c) => !(c.years || []).includes(y)).map((c) => c.name);
    put('calLine', 'Holidays, early closes and lunch breaks are from each exchange\'s own calendar, read ' + H.md(D.cal_read) + ', ' + D.cal_read.slice(0, 4) + '.' + (no.length ? ' Not known for ' + y + ': ' + list(no) + '. Their holidays are missing here.' : ' Known until the end of ' + Math.min(...D.cities.map((c) => Math.max(...c.years))) + ' for all ' + D.cities.length + ' markets.') + ' NQ\'s own short days around U.S. holidays are not shown.'); }
  const bar = (id, k, w, v, o = {}) => { const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dw-tr"><i></i></span><span></span>'; d.children[0].textContent = k; const i = d.querySelector('i'); i.style.width = w + '%'; if (o.c) i.style.setProperty('--c', 'var(' + o.c + ')'); if (o.u != null) { const u = document.createElement('u'); u.style.left = o.u + '%'; d.children[1].appendChild(u); } d.children[2].textContent = v; document.getElementById(id).appendChild(d); };
  put('span', H.int(D.n) + ' days to ' + H.md(D.to) + ', ' + D.to.slice(0, 4));
  const w = D.watch;
  put('whoLine', 'New York. Its ' + (6.5) + ' hours are ' + Math.round(w[2].time) + '% of the day but ' + Math.round(w[2].travel) + '% of all the ground NQ covers, and they hold the biggest one-way move on ' + Math.round(w[2].biggest) + ' of 100 days.');
  w.forEach((r, k) => bar('who', r.name, r.travel * 2, Math.round(r.travel) + '% of travel', { c: CV[k], u: r.time * 2 }));
  put('whoN', 'The line on each bar is its share of the hours: a bar past the line is busier than the clock alone. Asia runs until London opens, Europe until 9:30, New York until 4 PM. ' + H.int(D.watch_n) + ' days.');
  const by = (i) => D.cities.find((c) => c.id === i), T = by('tyo'), L = by('lon'), y = by('nyc'), x1 = (v) => v.toFixed(2) + 'x';
  put('testLine', 'Clocks change on different dates, so for part of the year a market opens at another New York hour. Tokyo passes the test: ' + x1(T.jump) + ' when it opens at 8 PM, ' + x1(T.off) + ' at 8 PM when it does not. London does not clearly: 3 AM is busy ' + (L.off_ci[1] > L.ci[0] ? 'even when London is not opening' : 'mainly when London opens') + ', ' + x1(L.jump) + ' against ' + x1(L.off) + '.');
  const tb = document.getElementById('test'), row = (a, b, c, h) => { const d = document.createElement('div'); if (h) d.className = 'dw-h'; for (const t of [a, b, c]) { const s = document.createElement('span'); s.textContent = t; d.appendChild(s); } tb.appendChild(d); };
  row('', 'When it opens', 'Same time, no open', true);
  for (const i of ['nyc', 'lon', 'tyo', 'hkg', 'bom']) { const c = by(i); if (c && c.jump) row(c.name, x1(c.jump) + ' (' + c.n + ' days)', c.off ? x1(c.off) + ' (' + c.n_off + ')' : 'always 9:30 AM'); }
  put('testN', 'NQ\'s size in the first 15 minutes after the open against the 15 minutes before it: 1.00x is no change. Range for London: ' + L.ci.map(x1).join(' to ') + ' against ' + L.off_ci.map(x1).join(' to ') + '. Frankfurt opens at the same moment as London, so its numbers are the same.');
  const r = D.relay[1], lo = Math.min(...D.relay.map((q) => q.same)), hi = Math.max(...D.relay.map((q) => q.same));
  put('relayLine', 'No. New York went the same way as Asia ' + r.same + ' times in 100. A coin would give about ' + Math.round(r.base) + '. A big Asian night does not help: ' + r.big_same + '.');
  for (const q of D.relay) bar('relay', q.a + ' to ' + (q.b === 'New York' ? 'N.Y.' : q.b), q.same, q.same + '% same', { u: q.base });
  put('relayN', 'All three hand-offs sit between ' + lo + '% and ' + hi + '%, ' + H.int(D.relay[1].n) + ' days. The 95% range on Asia to New York is ' + r.ci.join(' to ') + '%, the line is the plain base rate. This is luck, not a signal.');
  put('src', 'Source: ' + D.source + ', ' + D.from + ' to ' + D.to + '. Points = the middle one of the last ' + D.pts_n + ' days at that time; the x figures use all the years. ' + D.notes.join(' ') + ' Land outline: Natural Earth.');
}

const HUB = {
  id: 'worldclock', still: 6, bloom: { strength: 0.5, radius: 0.65, threshold: 0.45 },
  orbit: { yaw: 0, pitch: 0.3, dist: 62, minPitch: -0.1, maxPitch: 1.35, minDist: 34, maxDist: 100, drift: 0.05 },
  async data() {
    try { const [D, L] = await Promise.all([json('../../nq/hubs/worldclock.json'), json('worldland.json').catch(() => null)]); D.land = L; return D; } catch (e) { document.body.classList.add('dw-nodata'); throw new Error('the nightly file has not reached this phone yet'); }
  },
  text(D) { D.P = plan(D); words(D); sheet(D, D.P); },

  build(ctx, D) {
    const { lite, tag } = ctx, P = D.P, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(26, 1, 1, 400), root = new THREE.Group(); scene.add(root);
    const sunW = { value: new THREE.Vector3(0, 0, 1) }, trash = [];

    /* ---- the land: outlines drawn once into a picture (one channel), plus a tiny blurred copy for the light on the coast ---- */
    const TW = lite ? 2048 : 4096, cv = document.createElement('canvas'); cv.width = TW; cv.height = TW / 2;
    { const c = cv.getContext('2d'); c.fillStyle = '#000'; c.fillRect(0, 0, TW, TW / 2); c.fillStyle = '#fff';
      if (D.land) { const k = TW / 360 / D.land.scale, full = 360 * D.land.scale;
        for (const off of [-TW, 0, TW]) { c.beginPath();                                       // a country across the date line is drawn whole, three times side by side
          for (const r of D.land.rings) { let x = 0, y = 0, w = 0; const X = () => (x + w) * k + TW / 2 + off, Y = () => TW / 4 - y * k;
            for (let i = 0; i < r.length; i += 2) { x += r[i]; y += r[i + 1]; if (i && r[i] > full / 2) w -= full; else if (i && r[i] < -full / 2) w += full; if (i) c.lineTo(X(), Y()); else c.moveTo(X(), Y()); }
            if (Math.abs(x + w - r[0]) > full / 2) { c.lineTo(X(), TW / 2 + 4); c.lineTo(r[0] * k + TW / 2 + off, TW / 2 + 4); }      // Antarctica runs round the pole
            c.closePath(); } c.fill('evenodd'); } } }
    const sm = document.createElement('canvas'); { const a = document.createElement('canvas'); a.width = 512; a.height = 256; const q = a.getContext('2d'); q.imageSmoothingQuality = 'high'; q.drawImage(cv, 0, 0, 512, 256); sm.width = 180; sm.height = 90; const z = sm.getContext('2d'); z.imageSmoothingQuality = 'high'; z.drawImage(a, 0, 0, 180, 90); }
    const tex = (c, mip) => { const t = new THREE.CanvasTexture(c); t.format = THREE.RedFormat; t.wrapS = THREE.RepeatWrapping; t.generateMipmaps = mip; t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = 8; t.needsUpdate = true; trash.push(t); return t; };
    const tL = tex(cv, true), tS = tex(sm, false);

    const earth = new THREE.Mesh(new THREE.SphereGeometry(R, lite ? 64 : 128, lite ? 40 : 80), new THREE.ShaderMaterial({ uniforms: { uL: { value: tL }, uS: { value: tS }, uSun: sunW },
      vertexShader: 'varying vec3 vN; varying vec3 vW; varying vec3 vO; varying vec2 vUv; void main(){ vUv = vec2(uv.x + .25, uv.y); vO = normalize(position); vN = normalize(mat3(modelMatrix) * vO); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform sampler2D uL; uniform sampler2D uS; uniform vec3 uSun; varying vec3 vN; varying vec3 vW; varying vec3 vO; varying vec2 vUv;
        const mat3 RO = mat3(.00,.80,.60, -.80,.36,-.48, -.60,-.48,.64);
        float n3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); float a = i.z * 37.13, b = a + 37.13; return mix(mix(mix(h21(i.xy + a), h21(i.xy + a + vec2(1,0)), f.x), mix(h21(i.xy + a + vec2(0,1)), h21(i.xy + a + vec2(1,1)), f.x), f.y), mix(mix(h21(i.xy + b), h21(i.xy + b + vec2(1,0)), f.x), mix(h21(i.xy + b + vec2(0,1)), h21(i.xy + b + vec2(1,1)), f.x), f.y), f.z); }
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float raw = textureLod(uL, vUv, max(0., log2(max(length(vec2(dFdx(vUv.y), dFdy(vUv.y))) * ${(TW / 2).toFixed(1)}, .001)))).r, w = max(fwidth(raw), .06), land = smoothstep(.5 - w, .5 + w, raw), soft = texture2D(uS, vUv).r;
          float hgt = n3(RO * vO * 11.) * .42 + n3(RO * RO * vO * 27. + 5.) * .30 + n3(vO * 66. + 9.) * .18 + n3(RO * vO * 150.) * .10, e = dot(n, uSun), day = smoothstep(-.10, .22, e), lit = max(e, 0.);
          float line = (1. - smoothstep(0., .5, abs(raw - .5))) * smoothstep(.02, .2, raw);
          vec3 seaD = mix(vec3(.006,.026,.052), vec3(.02,.095,.15), smoothstep(.02, .55, soft)), landD = mix(vec3(.045,.075,.10), vec3(.125,.18,.215), smoothstep(.34, .62, hgt));
          landD = mix(landD, vec3(.34,.42,.48), smoothstep(.88, .95, abs(vO.y)));
          vec3 cD = mix(seaD, landD, land) * (.16 + 1.05 * lit);
          float sp = pow(max(dot(reflect(-uSun, n), V), 0.), 14.); cD += vec3(.30,.60,.85) * sp * (1. - land) * .07 * lit;
          vec3 cN = mix(vec3(.0016,.004,.009), vec3(.012,.020,.032) * (.6 + hgt), land) + vec3(.05,.12,.19) * line * .55;
          vec3 c = mix(cN, cD + vec3(.10,.2,.28) * line * .25, day);
          c += vec3(.16,.22,.55) * exp(-pow((e - .015) / .055, 2.)) * .16;                                   /* the edge of night */
          float f = pow(1. - max(dot(n, V), 0.), 3.); c += vec3(.14,.42,.76) * f * (.05 + .55 * smoothstep(-.25, .5, e));
          gl_FragColor = vec4(film(c), 1.); }` }));
    root.add(earth);
    const air = new THREE.Mesh(new THREE.SphereGeometry(R * 1.045, 64, 40), new THREE.ShaderMaterial({ uniforms: { uSun: sunW }, side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(position); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform vec3 uSun; varying vec3 vN; varying vec3 vW; void main(){ vec3 V = normalize(cameraPosition - vW); float k = max(-dot(normalize(vN), V), 0.), a = pow(k / .3, 2.) * step(k, .3) + step(.3, k); gl_FragColor = vec4(vec3(.20,.52,.95) * a * .55 * (.05 + smoothstep(-.3, .6, dot(normalize(vN), uSun))), 1.); }' }));
    scene.add(air);

    /* ---- the ring: 276 bars, each where the sun stands at that minute ---- */
    const lonAt = new Float32Array(N + 1); for (let s = 0; s <= N; s++) lonAt[s] = sun(slotMs(P.day, s)).lon;
    const bg = new THREE.InstancedBufferGeometry(), box = new THREE.BoxGeometry(1, 1, 1); bg.index = box.index; bg.setAttribute('position', box.attributes.position); bg.setAttribute('normal', box.attributes.normal);
    const iA = new Float32Array(N * 3), iC = new Float32Array(N * 3), col = COL.map((c) => new THREE.Color(c));
    for (let s = 0; s < N; s++) { iA.set([(sun(slotMs(P.day, s + 0.5)).lon) * RAD, P.pace[s] * HP, s], s * 3); const c = col[P.partOf(s)]; iC.set([Math.pow(c.r, 2.2), Math.pow(c.g, 2.2), Math.pow(c.b, 2.2)], s * 3); }
    bg.setAttribute('iA', new THREE.InstancedBufferAttribute(iA, 3)); bg.setAttribute('iC', new THREE.InstancedBufferAttribute(iC, 3)); bg.instanceCount = N;
    const selU = { value: S.sel };
    const crown = new THREE.Mesh(bg, new THREE.ShaderMaterial({ uniforms: { uSel: selU },
      vertexShader: `attribute vec3 iA; attribute vec3 iC; uniform float uSel; varying vec3 vC; varying float vY; varying float vS; varying vec3 vN; varying vec3 vW;
        void main(){ float a = iA.x; vec3 o = vec3(sin(a), 0., cos(a)), t = vec3(cos(a), 0., -sin(a)); float d = abs(iA.z - uSel); vS = 1. - smoothstep(.5, 1.2, d);
          float y = position.y + .5; vec3 p = o * (${RING.toFixed(2)} + position.z * .30) + t * position.x * .195 + vec3(0., ${BASE.toFixed(2)} + y * iA.y, 0.);
          vC = iC; vY = y * iA.y / ${(HP * 4).toFixed(2)}; vN = normalize(mat3(modelMatrix) * (o * normal.z + t * normal.x + vec3(0., normal.y, 0.))); vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + `varying vec3 vC; varying float vY; varying float vS; varying vec3 vN; varying vec3 vW;
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float top = smoothstep(.9, 1., n.y);
          vec3 c = vC * (.05 + .55 * pow(vY, 1.1)) * (.55 + .45 * abs(dot(n, V))) + studio(reflect(-V, n), vC, .35) * .06 + vC * top * (.45 + vY * 1.2);
          c = mix(c, vec3(1.25), vS * .9); gl_FragColor = vec4(film(c), 1.); }` }));
    crown.frustumCulled = false; root.add(crown);
    /* the floor of the ring, and the hours */
    const fl = [], fc = []; for (let s = 0; s < N; s += 2) { const a = lonAt[s] * RAD, b = lonAt[Math.min(N, s + 2)] * RAD, r = RING + 0.42, c = col[P.partOf(s)]; fl.push(Math.sin(a) * r, BASE, Math.cos(a) * r, Math.sin(b) * r, BASE, Math.cos(b) * r); fc.push(c.r, c.g, c.b, c.r, c.g, c.b); }
    const floor = lines(new Float32Array(fl), new Float32Array(fc), 1.6, { a: 0.9, solid: true }); root.add(floor.mesh);
    const tk = []; for (let s = 0; s <= 264; s += 12) { const a = lonAt[s] * RAD, r = RING + 0.42, q = r + (s % 72 === 0 ? 0.55 : 0.28); tk.push(Math.sin(a) * r, BASE, Math.cos(a) * r, Math.sin(a) * q, BASE, Math.cos(a) * q); }
    const ticks = lines(new Float32Array(tk), new THREE.Color(0x7d8b9c), 1.2, { a: 0.7 }); root.add(ticks.mesh);

    /* ---- the markets and their lines to Chicago ---- */
    const CH = vec(-88.24, 41.8), SEG = lite ? 32 : 56, NP = 7, dot = new THREE.SphereGeometry(1, 12, 8);
    const arcPt = (A, w, h, u, out) => { const s = Math.sin(w) || 1; return out.copy(A).multiplyScalar(Math.sin((1 - u) * w) / s).addScaledVector(CH, Math.sin(u * w) / s).normalize().multiplyScalar(R * (1.004 + h * Math.sin(Math.PI * u))); };
    const halo = ctx.glowTexture(128, 0.12), tmp = new THREE.Vector3(), M = new THREE.Matrix4(), tags = [];
    const cities = P.C.map((c) => {
      const n = vec(c.lon, c.lat), w = n.angleTo(CH), h = 0.04 + 0.22 * w / Math.PI, p = [], colr = col[c.h ? P.partOf(c.h.a) : 0];
      for (let i = 0; i <= SEG; i++) { arcPt(n, w, h, i / SEG, tmp); p.push(tmp.x, tmp.y, tmp.z); }
      const line = lines(segs(p), colr, 1.8, { a: 0 }); root.add(line.mesh);
      const pul = new THREE.InstancedMesh(dot, new THREE.MeshBasicMaterial({ color: 0xffffff }), NP); pul.frustumCulled = false; root.add(pul);
      const post = c.jump ? Math.max(0.3, (c.jump - 0.8) * 1.0) : 0.3, stem = lines(new Float32Array([...n.clone().multiplyScalar(R), ...n.clone().multiplyScalar(R + post)]), colr, 3, { a: 0.3, solid: true }); root.add(stem.mesh);
      const g = new THREE.Sprite(new THREE.SpriteMaterial({ map: halo, color: colr, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false })); g.position.copy(n).multiplyScalar(R * 1.012); root.add(g);
      const pin = new THREE.Mesh(dot, new THREE.MeshBasicMaterial({ color: 0x55616f })); pin.position.copy(n).multiplyScalar(R * 1.004); root.add(pin);
      const t = { el: tag('<b></b>', '#' + colr.getHexString()), p: new THREE.Vector3(), key: true, n, r: R + post }; t.el.querySelector('b').textContent = c.name; tags.push(t);
      return { c, n, w, h, line, pul, stem, g, pin, t, on: 0, want: 0, ph: 0 };
    });
    const chi = new THREE.Mesh(dot, new THREE.MeshBasicMaterial({ color: 0xffffff })); chi.scale.setScalar(0.14); chi.position.copy(CH).multiplyScalar(R * 1.006); root.add(chi);

    /* the sun: a beam from the ring to the spot it stands over */
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 8), new THREE.MeshBasicMaterial({ color: 0xffffff })); root.add(beam);
    const orb = new THREE.Sprite(new THREE.SpriteMaterial({ map: halo, color: 0xe6f6ff, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, depthTest: false })); orb.scale.setScalar(2); root.add(orb);
    const sTag = { el: tag('<b></b> <i></i>', '#FFFFFF'), p: new THREE.Vector3(), key: true, ring: new THREE.Vector3() }; tags.push(sTag);
    const mark = (txt, s) => { const a = lonAt[s] * RAD, g = { el: tag(txt, '#9FB4C8'), p: new THREE.Vector3(), ring: new THREE.Vector3(Math.sin(a) * (RING + 1), BASE - 0.2, Math.cos(a) * (RING + 1)) }; tags.push(g); };
    mark('6 PM', 0); mark('Midnight', 72); mark('Noon', 216); mark('4 PM', 264);

    /* where the globe looks: toward the open markets, pulled a little to the sun */
    const look = (s) => { const v = new THREE.Vector3(), so = lonAt[s] * RAD; v.set(Math.sin(so) * 0.75, 0, Math.cos(so) * 0.75); const on = P.open(s); for (const c of on) { const q = vec(c.lon, 0); v.addScaledVector(q, 1 / on.length); } v.addScaledVector(vec(-60, 0), 0.15); return Math.atan2(v.x, v.z); };
    const st = { s: S.sel, y: look(S.sel), to: look(S.sel), pace: P.pace[S.sel] };
    S.subs.push((s) => { st.to = look(s); for (const c of cities) c.want = state(c.c.h, s) === 'open' ? 1 : 0; const dc = document.querySelector('.hub-detail:not([hidden])'), who = dc && cities.find((c) => c.c.name === dc.querySelector('h2').textContent); if (who) dc.querySelector('.hub-detail-k').textContent = SAYS[state(who.c.h, s)];      // an open card follows the slider
      sTag.el.querySelector('b').textContent = sClock(s); sTag.el.querySelector('i').textContent = H.int(D.pts[s]) + ' pts'; sTag.w = null; if (ctx.still) ctx.redraw(); });
    for (const f of S.subs) f(S.sel);
    for (const c of cities) c.on = c.want;
    const q0 = new THREE.Quaternion(), yUp = new THREE.Vector3(0, 1, 0), a0 = new THREE.Vector3(), b0 = new THREE.Vector3(), cd = new THREE.Vector3(), nw = new THREE.Vector3();

    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, innerWidth < 900 ? -3 : 0, 0), tags,      // a phone: a little higher, so the ring clears the round button
     
      picks: () => cities.filter((c) => !c.t.back).map((c) => ({ p: c.t.p, title: c.c.name, kick: SAYS[state(c.c.h, S.sel)], color: '#' + col[P.partOf(c.c.h ? c.c.h.a : 0)].getHexString(),
        rows: [['Own hours', short(c.c.open) + ' to ' + short(c.c.close) + (c.c.lunch ? ', lunch ' + short(c.c.lunch[0]) + ' to ' + short(c.c.lunch[1]) : '')], ['In New York', c.c.h && !c.c.h.shut ? short(c.c.h.a * 5 + 1080) + ' to ' + short(c.c.h.b * 5 + 1080) : 'closed that day'], ['NQ at its open', c.c.jump ? c.c.jump.toFixed(2) + 'x the 15 minutes before' : 'NQ itself starts then']], note: c.c.off ? 'Same New York time on days it did not open: ' + c.c.off.toFixed(2) + 'x.' : '' })),
      update(t, dt) {
        st.s = dt ? ease1(st.s, S.sel, dt, 9) : S.sel; if (Math.abs(st.s - S.sel) < 0.02) st.s = S.sel;
        let d = st.to - st.y; d = Math.atan2(Math.sin(d), Math.cos(d)); st.y += dt ? d * (1 - Math.exp(-dt * 3)) : d;
        root.rotation.y = -st.y; root.updateMatrixWorld();
        selU.value = st.s; st.pace = ease1(st.pace, P.pace[S.sel], dt || 9, 5);
        const i = Math.floor(st.s), so = sun(slotMs(P.day, 0) + st.s * 300000), v = vec(so.lon, so.lat);
        sunW.value.copy(v).applyQuaternion(root.quaternion);
        const an = so.lon * RAD, top = BASE + P.pace[H.clamp(i, 0, N - 1)] * HP;
        a0.set(Math.sin(an) * RING, top, Math.cos(an) * RING); b0.copy(v).multiplyScalar(R * 1.002);
        beam.position.copy(a0).add(b0).multiplyScalar(0.5); cd.copy(a0).sub(b0); beam.scale.set(1, cd.length(), 1); beam.quaternion.copy(q0.setFromUnitVectors(yUp, cd.normalize())); orb.position.copy(b0).multiplyScalar(1.02);
        sTag.ring.copy(a0).setY(top + 0.5);
        for (const c of cities) {
          c.on = dt ? ease1(c.on, c.want, dt, 5) : c.want; if (Math.abs(c.on - c.want) < 0.004) c.on = c.want;
          c.line.opacity = c.on * 0.75; c.pul.visible = c.on > 0.02; c.stem.opacity = 0.25 + 0.75 * c.on; c.g.scale.setScalar(0.6 + 1.7 * c.on); c.g.material.opacity = 0.15 + 0.75 * c.on; c.pin.scale.setScalar(0.09 + 0.07 * c.on); c.pin.material.color.setScalar(0.4 + 0.6 * c.on);
          c.ph += (dt || 0) * (0.05 + 0.10 * st.pace) / Math.max(0.25, c.w / 1.6);
          if (c.pul.visible) { for (let j = 0; j < NP; j++) { const u = (j / NP + c.ph) % 1, z = 0.075 * c.on * Math.min(1, Math.min(u, 1 - u) * 9); arcPt(c.n, c.w, c.h, u, tmp); M.makeScale(z, z, z).setPosition(tmp); c.pul.setMatrixAt(j, M); } c.pul.instanceMatrix.needsUpdate = true; }
        }
        for (const g of tags) {
          if (g.n) { nw.copy(g.n).applyQuaternion(root.quaternion); g.p.copy(nw).multiplyScalar(g.r); g.back = nw.dot(cd.copy(cam.position).normalize()) < 0.2; const c = cities.find((x) => x.t === g); g.hide = g.back || !c.want; }
          else { g.p.copy(g.ring).applyQuaternion(root.quaternion); g.hide = g.p.dot(cd.copy(cam.position).setY(0).normalize()) < -2; }
        }
      },
      dispose() { for (const t of trash) t.dispose(); halo.dispose(); },
    };
    return filmed(B, { hw: 13.1, hh: 10.6, dist: 62, redraw: ctx.redraw });
  },
};

if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
export default HUB;
