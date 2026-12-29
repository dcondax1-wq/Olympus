/* Data hub "Seasons" (wave 12-26, lane d-history). Three dials inside each other like a combination lock: 23 hours outside, 12 months, 5 weekdays
 * inside. A tooth IS the gap between that label and an average one (nq/hubs/seasons.json), measured in units of luck: the glass ring round each
 * dial is the largest gap 95 of 100 shuffled calendars give, the same thickness everywhere. A tooth inside the glass is luck; one that leaves it
 * is lit. The dial you use turns so that your pick stands under the mark at the top. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=12';
import { GLSL, lines, filmed } from './filmkit.js?v=6';

const TAU = Math.PI * 2, LONG = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Jan: 'January', Feb: 'February', Mar: 'March', Apr: 'April', May: 'May', Jun: 'June', Jul: 'July', Aug: 'August', Sep: 'September', Oct: 'October', Nov: 'November', Dec: 'December' };
const RINGS = ['hour', 'month', 'weekday'], GEO = { hour: { r: 25, u: 1.35, lab: 18.7, fs: 1.95 }, month: { r: 14.7, u: 1.2, lab: 11.1, fs: 1.72 }, weekday: { r: 7.3, u: 1.05, lab: 3.9, fs: 1.6 } };
const hr = (h) => ((h + 11) % 12 + 1) + (h < 12 ? ' AM' : ' PM');
export const label = (D, r, i) => (r === 'hour' ? hr(D.rings.hour.k[i]) : D.rings[r].k[i]);
export const name = (D, r, i) => (r === 'hour' ? 'the ' + label(D, r, i) + ' hour' : LONG[label(D, r, i)]);
/** 0 = inside what luck gives, 2 = beyond it and still there in the newer half, 1 = beyond it, but the newer half kept less than a third */
export function state(D, r, q, i) {
  const x = D.rings[r][q], g = x.gap[i]; if (Math.abs(g) <= x.band) return 0;
  const s = Math.sign(g), a = s * x.half[0][i], b = s * x.half[1][i]; return a > 0 && b >= a / 3 ? 2 : a <= 0 && b > 0 ? 2 : 1;
}
/** the length of a tooth in glass thicknesses: true up to 1, squeezed beyond */
export const reach = (x) => { const a = Math.abs(x); return Math.sign(x) * (a <= 1 ? a : 1 + 0.8 * Math.log(a)); };
const sg = (x, d) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(d);

/** month, weekday and hour in New York now; weekends and the 5 PM break stand on the last one that traded */
export function nowPick(D, at = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', weekday: 'short', hour: 'numeric', hourCycle: 'h23' }).formatToParts(at).map((x) => [x.type, x.value]));
  const h = +p.hour, wd = D.rings.weekday.k.indexOf(p.weekday), shut = p.weekday === 'Sat' || (p.weekday === 'Sun' && h < 18) || (p.weekday === 'Fri' && h >= 17);
  const eve = h >= 18 && !shut, w = shut ? 4 : p.weekday === 'Sun' ? 0 : eve ? wd + 1 : wd;                    // from 6 PM it is the next trading day
  return { month: D.rings.month.k.indexOf(p.month), weekday: H.clamp(w, 0, 4), hour: shut || h === 17 ? D.rings.hour.k.indexOf(9) : D.rings.hour.k.indexOf(h), shut };
}

const S = { r: 'hour', q: 'size', at: null, paint: null, set: null };

/** everything in the sheet: it needs the numbers only, so it works on a phone that cannot draw the 3D view */
function sheet(D) {
  const $ = (id) => document.getElementById(id); S.at = nowPick(D);
  const old = (r) => (r === 'hour' ? 'before ' + H.MON[+D.rings.hour.cut.slice(5, 7) - 1] + ' ' + D.rings.hour.cut.slice(0, 4) : 'before 1999'), neu = (r) => (r === 'hour' ? 'since then' : 'since 1999');
  const unit = (r, q, v) => (q === 'size' ? sg(v, r === 'hour' ? 0 : 1) + '%' : r === 'hour' ? sg(v, 0) + '%' : sg(v, 2) + '%');
  S.rows = (r, i) => { const x = D.rings[r][S.q]; return [['Against average', unit(r, S.q, x.gap[i])], [old(r).replace(/^b/, 'B'), unit(r, S.q, x.half[0][i])], [neu(r).replace(/^s/, 'S'), unit(r, S.q, x.half[1][i])], ['Luck gives', '±' + (r === 'hour' ? x.band.toFixed(0) : x.band.toFixed(S.q === 'size' ? 1 : 2)) + '%']]; };
  const say = () => {
    const r = S.r, q = S.q, i = S.at[r], R = D.rings[r], x = R[q], st = state(D, r, q, i), N = name(D, r, i), cap = N[0].toUpperCase() + N.slice(1);
    let t;
    if (q === 'size') {
      const k = x.avg[i] / 100;
      if (r === 'hour') { put('big', '$' + H.int(R.rng[i] * 2)); put('asof', label(D, r, i) + ' hour, high to low, one micro'); t = cap + ' usually covers ' + R.rng[i] + ' points now, ' + (k >= 1.05 ? k.toFixed(1) + ' times an average hour.' : k <= 0.95 ? r0(k * 100) + '% of an average hour.' : 'like an average hour.'); }
      else { put('big', unit(r, q, x.gap[i])); put('asof', (r === 'month' ? 'days in ' + N : N + 's') + ' against average'); t = (r === 'month' ? 'Days in ' + N : N + 's') + ' move ' + (Math.abs(x.gap[i]) < 1 ? 'as much as any other.' : r0(Math.abs(x.gap[i])) + '% ' + (x.gap[i] > 0 ? 'more' : 'less') + ' than an average day.'); }
    } else if (r === 'hour') { put('big', sg(R.pts[i], 1) + ' pts'); put('asof', 'average, open to close, ' + label(D, r, i)); t = cap + ' closed up ' + x.up[i] + ' times in 100.'; }
    else { put('big', sg(x.avg[i], 2) + '%'); put('asof', 'average ' + (r === 'month' ? N : N) + ', ' + H.int(x.n[i]) + (r === 'month' ? ' years' : ' days')); t = cap + (r === 'month' ? ' closed' : 's closed') + ' up ' + x.up[i] + ' times in 100.'; }
    t += st === 0 ? ' Against an average ' + r + ' that is inside the glass: luck.' : st === 2 ? ' Beyond luck, in both halves of the history.' : ' Beyond luck, but mostly in the old years: it has faded.';
    if (r === 'hour' && q === 'way' && R.k[i] === R.es.h && Math.abs(R.es.es.avg) < 1) t += ' ES shows nothing there since ' + H.MON[+R.es.from.slice(5, 7) - 1] + ' ' + R.es.from.slice(0, 4) + '.';
    oneLine(t);
    put('s1', unit(r, q, x.half[0][i])); put('s1K', old(r) + ', against average'); put('s2', unit(r, q, x.half[1][i])); put('s2K', neu(r) + ', against average'); put('s3', '±' + (r === 'hour' ? x.band.toFixed(0) : x.band.toFixed(q === 'size' ? 1 : 2)) + '%'); put('s3K', 'what luck gives');
    flat(); if (S.paint) S.paint();
  };
  const flat = () => {
    const r = S.r, q = S.q, x = D.rings[r][q], n = x.gap.length, W = 340, x0 = 0, bw = (W - x0) / n, T = 12, Bt = 142, all = x.half.flat(), hi = Math.max(x.band * 1.3, ...all), lo = Math.min(-x.band * 1.3, ...all), y = (v) => Bt - (v - lo) / (hi - lo) * (Bt - T), y0 = y(0); let s = '';
    s += '<rect class="lk" x="0" width="' + W + '" y="' + y(x.band).toFixed(1) + '" height="' + (y(-x.band) - y(x.band)).toFixed(1) + '"/><path class="z" d="M0 ' + y0 + 'H' + W + '"/>';
    for (let i = 0; i < n; i++) {
      for (const [h, c] of [[0, 'b'], [1, 'a']]) { const v = x.half[h][i], w = bw * 0.36; s += '<rect class="' + c + '" x="' + (x0 + i * bw + bw * 0.12 + h * (w + bw * 0.04)).toFixed(1) + '" width="' + w.toFixed(1) + '" y="' + Math.min(y0, y(v)).toFixed(1) + '" height="' + Math.max(0.5, Math.abs(y(v) - y0)).toFixed(1) + '" rx="1"/>'; }
      const on = i === S.at[r], every = r === 'hour' ? 4 : 1; if (on || (i % every === 0 && !(r === 'hour' && Math.abs(i - S.at[r]) < 4))) s += '<text' + (on ? ' class="on"' : '') + ' x="' + H.clamp(x0 + (i + 0.5) * bw, r === 'hour' ? 18 : 0, W - (r === 'hour' ? 18 : 0)).toFixed(1) + '" y="162" text-anchor="middle">' + (r === 'month' ? (on ? label(D, r, i) : label(D, r, i)[0]) : label(D, r, i)) + '</text>';
      s += '<rect class="hit" data-i="' + i + '" x="' + (x0 + i * bw).toFixed(1) + '" width="' + bw.toFixed(1) + '" y="0" height="166"/>';
    }
    $('flat').innerHTML = '<svg viewBox="0 0 ' + W + ' 168" role="img" aria-label="Every label of this dial against average, older and newer half">' + s + '</svg>';
    put('chN', 'Grey bars ' + old(r) + ', bright bars ' + neu(r) + '. The shaded strip is luck. ' + (r === 'hour' ? 'In % of ' + (q === 'size' ? 'that day’s average hour.' : 'that day’s average hourly move.') : r === 'month' ? 'Months against their own year.' : 'Days against their own week.'));
    const e = x.test, L = name(D, r, e.i), P = 100 * e.p;
    put('testLine', 'Fair test: the older half picks its strongest, only that one is asked in the newer half. It picked ' + L + ' (' + unit(r, q, e.first) + '). Later it was ' + unit(r, q, e.then) + ', and luck does as well ' + (P < 1 ? 'less than once' : r0(P) + ' times') + ' in 100. ' + (e.p < 0.05 ? 'It held.' : 'It did not hold.'));
  };
  $('flat').addEventListener('click', (e) => { const i = e.target.dataset && e.target.dataset.i; if (i != null) S.set(S.r, +i); });
  let sc = null;
  const slider = () => {
    const o = document.querySelector('.hub-scrub'); if (o) o.remove(); const r = S.r;
    sc = scrub({ label: 'Turn the dial', n: D.rings[r].k.length, value: S.at[r], fmt: (i) => label(D, r, i), on: (i) => { S.at[r] = i; say(); } });
    const el = document.querySelector('.hub-scrub'), box = $('ring'), bt = el && el.querySelector('.hub-scrub-b'); if (bt) bt.remove(); if (el) box.after(el);
  };
  const press = (box, v) => { for (const b of box.children) b.setAttribute('aria-pressed', String(b.dataset.v === v)); };
  S.set = (r, i) => { const ch = r !== S.r; S.r = r; S.at[r] = i; press($('ring'), r); if (ch) slider(); else sc.value(i); say(); };
  $('ask').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { S.q = b.dataset.v; press($('ask'), S.q); say(); } });
  $('ring').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) S.set(b.dataset.v, S.at[b.dataset.v]); });
  slider(); say(); const one = document.querySelector('.hub-card > .hub-one'); if (one) $('ask').before(one);

  const V = { real: 'Held', faded: 'Faded', maybe: 'Not proven', luck: 'Luck' }, rank = { real: 0, faded: 1, maybe: 2, luck: 3 };
  for (const x of [...D.say].sort((a, b) => rank[a.v] - rank[b.v] || a.p - b.p)) {
    const d = document.createElement('div'); d.className = 'is-' + x.v; d.innerHTML = '<p><span></span><b></b></p><span></span>'; d.querySelector('p span').textContent = x.t; d.querySelector('b').textContent = V[x.v];
    d.lastElementChild.textContent = 'Those days ' + sg(x.in, 2) + '%, all others ' + sg(x.rest, 2) + '%. Gap before 1999: ' + sg(x.half[0], 2) + ', since: ' + sg(x.half[1], 2) + '. Luck does as well ' + (x.p < 0.01 ? 'less than once' : r0(100 * x.p) + ' times') + ' in 100, since 1999 alone ' + (x.p2 < 0.01 ? 'less than once.' : r0(100 * x.p2) + '.'); $('say').appendChild(d);
  }
  /* the days ahead: only what beat luck at some point, the one that held in front */
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()), NX = (D.next || []).filter((x) => x.d >= today).slice(0, 6), short = (t) => t.split(':')[0].replace(/ (is|are) (the )?(strong|weak|worst month)$/, '');
  if (!NX.length) $('nextBox').remove();
  for (const x of NX) {
    const S2 = x.s.map((j) => D.say[j]).filter((y) => y.v !== 'luck').sort((a, b) => rank[a.v] - rank[b.v]), held = S2.some((y) => y.v === 'real'), w = new Date(x.d + 'T12:00:00Z');
    const d = document.createElement('div'); d.className = held ? 'is-real' : ''; d.innerHTML = '<p><span></span><b></b></p><span></span>'; d.querySelector('p span').textContent = D.rings.weekday.k[w.getUTCDay() - 1] + ' ' + H.md(x.d); d.querySelector('b').textContent = held ? 'One that held' : S2.length ? 'None that held' : 'Nothing';
    d.lastElementChild.textContent = S2.map((y) => short(y.t) + ' (' + V[y.v].toLowerCase() + ', says ' + (y.want > 0 ? 'up' : 'down') + ')').join(', '); $('next').appendChild(d);
  }
}
const r0 = (x) => Math.round(x);

const HUB = {
  id: 'seasons', still: 6, bloom: { strength: 0.42, radius: 0.55, threshold: 0.62 }, oneK: 'Now',
  orbit: { yaw: -0.34, pitch: 0.2, dist: 120, minPitch: -1.1, maxPitch: 1.1, minDist: 36, maxDist: 220, drift: 0.09 },
  data: () => json('../../nq/hubs/seasons.json').catch(() => { document.body.classList.add('hs-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),

  text(D) {
    const h = D.rings.hour, sz = h.size, top = sz.avg.indexOf(Math.max(...sz.avg)), low = sz.avg.indexOf(Math.min(...sz.avg)), c = (v) => D.say.filter((x) => x.v === v).length, held = D.say.filter((x) => x.v === 'real');
    put('span', 'to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4));
    put('sayLine', c('real') + ' of ' + D.say.length + ' held up, ' + c('faded') + ' worked long ago and faded, ' + (c('maybe') + c('luck')) + ' are luck or not proven.' + (held.length === 1 ? ' The one that held is worth about ' + sg(held[0].half[1], 2) + '% a day since 1999, near $' + H.int(held[0].half[1] / 100 * D.nq_level * 2) + ' on one micro at today’s level, before costs. One normal day swings far more than that.' : ''));
    put('sayN', 'Nasdaq Composite, close to close, since 1971. Luck = the same pattern of days moved to every other place in the calendar. Ten questions at once: the best one has to pass a ten times harder bar.');
    put('means', 'The clock says how far, not which way. ' + (label(D, 'hour', top)) + ' covers ' + (sz.avg[top] / sz.avg[low]).toFixed(1) + ' times what ' + label(D, 'hour', low) + ' does, and that held in both halves. A stop that is wide at midnight is thin at ' + label(D, 'hour', top) + '. Month and weekday barely change the size of a day, and none of the three picks the direction well enough to plan on.');
    put('src', D.source + '. Months and weekdays ' + D.rings.weekday.from + ' to ' + D.rings.weekday.to + ', hours ' + h.from + ' to ' + h.to + ' (' + H.int(h.n) + ' sessions, New York time). Luck: labels shuffled ' + H.int(D.shuffles) + ' times, months inside their year, weekdays inside their week, hours inside their day. Points and dollars per hour: middle of the last 60 sessions, one micro is $2 a point.');
    sheet(D);
  },

  build(ctx, D) {
    const { lite } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 1, 1600), root = new THREE.Group(); scene.add(root);
    const UPC = new THREE.Color(0x4FF0B8), DNC = new THREE.Color(0xFF5C7A), LESS = new THREE.Color(0x3F8CFF), DULL = new THREE.Color(0x8FA0AE), time = { value: 0 };

    /* ---- a tooth: a block bent round the dial, its inner edge on the dial's circle ---- */
    const SEG = lite ? 8 : 14, box = new THREE.BoxGeometry(1, 1, 1, SEG, 1, 1);
    const toothMat = () => new THREE.ShaderMaterial({ uniforms: { uR: { value: 1 }, uW: { value: 0.1 }, uT: { value: 2 } },
      vertexShader: `attribute float aA; attribute float aH; attribute vec3 aC; attribute float aL; uniform float uR; uniform float uW; uniform float uT; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying float vL; varying vec3 vE;
        void main(){ float a = aA - position.x * uW, y = position.y + .5, r = uR + y * aH; vec2 d = vec2(cos(a), sin(a)); vec3 p = vec3(d * r, position.z * uT); float s = aH < 0. ? -1. : 1.;
          vec3 n = normal; vec3 q = vec3(d * n.y * s + vec2(d.y, -d.x) * n.x, n.z); vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * q); vC = aC; vL = aL;
          vE = vec3((.5 - abs(position.x)) * uW * r, min(y, 1. - y) * abs(aH), (.5 - abs(position.z)) * uT); gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + `varying vec3 vW; varying vec3 vN; varying vec3 vC; varying float vL; varying vec3 vE;
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float nv = max(dot(n, V), 0.); vec3 b = vC * vC;
          float a = min(vE.x + step(.9, abs(n.x)) * 9., min(vE.y + 0., 9.)); a = min(a, vE.z + step(.9, abs(n.z)) * 9.); float ed = 1. - smoothstep(.0, .16, a);
          vec3 F = mix(vec3(.05), b, .55) + .7 * pow(1. - nv, 5.); vec3 c = studio(reflect(-V, n), mix(vec3(1.), vC, .35), .24) * F * .46 + b * (.08 + .34 * max(dot(n, vec3(-.55,.72,.42)), 0.) + .22 * max(n.z, 0.));
          c += b * vL * (.55 + .30 * nv) + mix(vC, vec3(1.), .5) * ed * (.05 + .34 * vL); gl_FragColor = vec4(film(c), 1.); }` });
    const dial = {};
    for (const r of RINGS) {
      const G = GEO[r], n = D.rings[r].k.length, g = new THREE.InstancedBufferGeometry(); g.index = box.index; g.setAttribute('position', box.attributes.position); g.setAttribute('normal', box.attributes.normal);
      const A = new Float32Array(n), hh = new Float32Array(n), col = new Float32Array(n * 3), lit = new Float32Array(n); for (let i = 0; i < n; i++) A[i] = -TAU * i / n;
      const at = (nme, arr, s) => { const x = new THREE.InstancedBufferAttribute(arr, s); x.setUsage(THREE.DynamicDrawUsage); g.setAttribute(nme, x); return x; };
      at('aA', A, 1); const aH = at('aH', hh, 1), aC = at('aC', col, 3), aL = at('aL', lit, 1); g.instanceCount = n;
      const m = toothMat(); m.uniforms.uR.value = G.r; m.uniforms.uW.value = TAU / n * (r === 'weekday' ? 0.86 : 0.76); m.uniforms.uT.value = r === 'hour' ? 3 : 2.6;
      const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; const grp = new THREE.Group(); grp.add(mesh); root.add(grp);
      dial[r] = { G, n, A, hh, col, lit, aH, aC, aL, grp, rot: 0, to: 0, labs: [], a: 0 };
    }
    RINGS.forEach((r, i) => { dial[r].grp.position.z = [0, 1.6, 3.2][i]; });

    /* ---- the glass ring = luck, the same thickness on every dial ---- */
    const glass = [];
    for (const r of RINGS) {
      const G = GEO[r], pr = [], K = 40, w = G.u, t = 2.05; for (let i = 0; i <= K; i++) { const a = TAU * i / K, c = Math.cos(a), s = Math.sin(a), e = 0.42; pr.push(new THREE.Vector2(G.r + w * Math.sign(c) * Math.pow(Math.abs(c), e), t * Math.sign(s) * Math.pow(Math.abs(s), e))); }
      const g = new THREE.LatheGeometry(pr, lite ? 90 : 180); g.rotateX(Math.PI / 2);
      const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.FrontSide, uniforms: { uA: { value: 1 }, uT: time },
        vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }',
        fragmentShader: GLSL + `uniform float uA; varying vec3 vW; varying vec3 vN; void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); if (dot(n, V) < 0.) n = -n; float nv = dot(n, V), f = pow(1. - nv, 2.4);
          vec3 c = vec3(.42,.70,.86) * (.10 + .75 * f) + studio(reflect(-V, n), vec3(.8,.93,1.), .08) * (.07 + .42 * f); gl_FragColor = vec4(film(c * uA), (.20 + .5 * f) * uA); }` });
      const mesh = new THREE.Mesh(g, m); mesh.renderOrder = 3; mesh.position.z = dial[r].grp.position.z; root.add(mesh); glass.push(m); dial[r].glass = m;
    }

    /* ---- the plate behind: fine circles and marks, the lock's body ---- */
    const seg = [], ring = (R, z, n = 160) => { for (let i = 0; i < n; i++) { const a = TAU * i / n, b = TAU * (i + 1) / n; seg.push(Math.cos(a) * R, Math.sin(a) * R, z, Math.cos(b) * R, Math.sin(b) * R, z); } };
    for (const R of [31.4, 20.9, 16.5, 13.0, 9.1]) ring(R, -1.8); for (let i = 0; i < 120; i++) { const a = TAU * i / 120, q = i % 10 ? 0.5 : 1.2; seg.push(Math.cos(a) * 31.4, Math.sin(a) * 31.4, -1.8, Math.cos(a) * (31.4 + q), Math.sin(a) * (31.4 + q), -1.8); }
    const pl = lines(new Float32Array(seg), new THREE.Color(0x7F95A6), 1.1, { a: 0.32 }); root.add(pl.mesh);
    const back = new THREE.Mesh(new THREE.CircleGeometry(33, 128), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 vP; varying vec3 vW; void main(){ vP = position.xy; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + 'varying vec2 vP; varying vec3 vW; void main(){ float r = length(vP), a = atan(vP.y, vP.x); vec3 V = normalize(cameraPosition - vW), h = normalize(V + vec3(-.55,.62,.55)); vec2 t = vec2(-sin(a), cos(a)); float an = pow(max(0., 1. - pow(dot(h.xy, t), 2.) * 9.), 3.); float g = .7 + .3 * n2(vec2(r * 9., 3.)); gl_FragColor = vec4(film(vec3(.030,.042,.052) * g + vec3(.10,.15,.18) * an * g * .8), smoothstep(33., 31., r)); }' }));
    back.position.z = -2.6; back.renderOrder = -1; root.add(back);

    /* ---- the names on the dials, always upright ---- */
    const all = []; for (const r of RINGS) for (let i = 0; i < dial[r].n; i++) all.push([r, i]);
    const CW = 256, CH = 96, NC = 8, NR = Math.ceil(all.length / NC), cv = document.createElement('canvas'); cv.width = CW * NC; cv.height = CH * NR; const x2 = cv.getContext('2d'), tex = new THREE.CanvasTexture(cv); tex.anisotropy = 8;
    const ink = () => { x2.clearRect(0, 0, cv.width, cv.height); x2.textAlign = 'center'; x2.textBaseline = 'middle'; x2.fillStyle = '#fff'; all.forEach(([r, i], k) => { const h = r === 'hour' ? D.rings.hour.k[i] : 0, t = r === 'hour' ? (h % 6 === 0 ? (h === 0 ? '12 AM' : h === 12 ? 'Noon' : hr(h)) : String((h + 11) % 12 + 1)) : label(D, r, i); x2.font = '600 ' + (r === 'hour' ? 58 : 66) + 'px Inter, system-ui, sans-serif'; x2.fillText(t, (k % NC + 0.5) * CW, ((k / NC | 0) + 0.52) * CH); }); tex.needsUpdate = true; };
    ink(); if (document.fonts && document.fonts.ready) document.fonts.load('600 66px Inter').then(() => { ink(); ctx.redraw(); }).catch(() => {});
    all.forEach(([r, i], k) => {
      const g = new THREE.PlaneGeometry(5.0, 1.875), u = g.attributes.uv; for (let j = 0; j < 4; j++) u.setXY(j, (k % NC + u.getX(j)) / NC, 1 - ((k / NC | 0) + 1 - u.getY(j)) / NR);
      const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: { t: { value: tex }, uC: { value: new THREE.Color(0xffffff) }, uA: { value: 0.5 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform sampler2D t; uniform vec3 uC; uniform float uA; varying vec2 vUv; void main(){ gl_FragColor = vec4(uC, texture2D(t, vUv).a * uA); }' });
      const q = new THREE.Mesh(g, m), G = GEO[r], a = dial[r].A[i]; q.position.set(Math.cos(a) * G.lab, Math.sin(a) * G.lab, r === 'hour' ? 1.6 : 1); q.scale.setScalar(G.fs); q.renderOrder = 6; dial[r].grp.add(q); dial[r].labs.push(q);
    });

    /* ---- the mark at the top, and a small bead on 'now' ---- */
    const mk = lines(new Float32Array(12), new THREE.Color(0xF2FFFA), 2.4, { a: 0.95, depthTest: false }); mk.mesh.renderOrder = 7; root.add(mk.mesh);
    const tri = new THREE.Mesh(new THREE.CircleGeometry(1, 3), new THREE.MeshBasicMaterial({ color: 0xF2FFFA })); tri.rotation.z = -Math.PI / 2; root.add(tri);
    const nowAt = nowPick(D), beads = RINGS.map((r) => { const b = new THREE.Mesh(new THREE.SphereGeometry(0.3, 16, 12), new THREE.MeshBasicMaterial({ color: 0xFFFFFF })), a = dial[r].A[nowAt[r]], R = GEO[r].lab + (r === 'weekday' ? 1.7 : 2.0); b.position.set(Math.cos(a) * R, Math.sin(a) * R, 1.6); b.visible = !(nowAt.shut && r !== 'month'); dial[r].grp.add(b); return b; });

    const c = new THREE.Color(), want = {};
    const aim = (r) => { const o = dial[r], x = D.rings[r][S.q]; want[r] = x.gap.map((g, i) => ({ h: reach(g / x.band) * o.G.u, st: state(D, r, S.q, i), up: g > 0 })); let to = Math.PI / 2 - o.A[S.at[r]]; to += TAU * Math.round((o.to - to) / TAU); o.to = to; };
    let busy = true;
    const paint = (k) => {
      let mv = false;
      for (const r of RINGS) {
        const o = dial[r], on = r === S.r; o.a += ((on ? 1 : 0) - o.a) * k; if (Math.abs((on ? 1 : 0) - o.a) > 0.003) mv = true; o.glass.uniforms.uA.value = 0.55 + 0.6 * o.a;
        for (let i = 0; i < o.n; i++) {
          const w = want[r][i], sel = i === S.at[r], base = w.st === 0 ? DULL : w.up ? UPC : S.q === 'size' ? LESS : DNC, l = (w.st === 0 ? 0.03 : w.st === 1 ? 0.14 : 0.36) * (0.5 + 0.5 * o.a) + (sel && on ? 0.24 : 0);
          o.hh[i] += ((Math.abs(w.h) < 0.05 ? 0.05 : w.h) - o.hh[i]) * k; o.lit[i] += (l - o.lit[i]) * k; c.copy(base).multiplyScalar(w.st === 0 ? 0.62 + (sel ? 0.3 : 0) : 1);
          for (let j = 0; j < 3; j++) { const v = j === 0 ? c.r : j === 1 ? c.g : c.b; o.col[3 * i + j] += (v - o.col[3 * i + j]) * k; }
          if (Math.abs(w.h - o.hh[i]) > 0.06 || Math.abs(l - o.lit[i]) > 0.01) mv = true;
          const q = o.labs[i].material.uniforms; q.uA.value += ((sel ? 1 : 0.34 + 0.36 * o.a) - q.uA.value) * k;
        }
        o.aH.needsUpdate = o.aC.needsUpdate = o.aL.needsUpdate = true;
        o.rot += (o.to - o.rot) * k; if (Math.abs(o.to - o.rot) > 0.0005) mv = true; o.grp.rotation.z = o.rot; for (const q of o.labs) q.rotation.z = -o.rot;
      }
      return mv;
    };
    S.paint = () => { for (const r of RINGS) aim(r); busy = true; if (ctx.still) { paint(1); ctx.redraw(); } };
    S.paint(); for (const r of RINGS) { dial[r].rot = dial[r].to - (ctx.still ? 0 : 0.9); } if (ctx.still) paint(1);

    const v = new THREE.Vector3(), B = {
      scene, camera: cam, target: new THREE.Vector3(0, 4, 0), tags: [],
      picks: () => { const out = []; for (const r of RINGS) { const o = dial[r], x = D.rings[r][S.q]; for (let i = 0; i < o.n; i++) { const a = o.A[i] + o.rot, R = o.G.r + o.hh[i] * 0.5; out.push({ p: new THREE.Vector3(Math.cos(a) * R, Math.sin(a) * R, o.grp.position.z + 1.4), at() { const b = o.A[i] + o.rot; return v.set(Math.cos(b) * R, Math.sin(b) * R, o.grp.position.z + 1.4); }, r, i, title: name(D, r, i).replace(/^t/, 'T'), kick: S.q === 'size' ? 'How far it moves' : 'Which way it goes', color: '#7CF0C8', rows: S.rows(r, i), note: ['Inside the glass: a shuffled calendar gives gaps like this.', 'Beyond luck, but mostly in the older half: faded.', 'Beyond luck, and in both halves.'][state(D, r, S.q, i)] }); } } return out; },
      onPick(it) { if (it) S.set(it.r, it.i); },
      update(t, dt) {
        time.value = t; B.target.y = cam.aspect < 1 ? 4 : 0; if (busy) busy = paint(dt ? 1 - Math.exp(-dt * 6) : 1);
        const o = dial[S.r], R0 = o.G.r + Math.max(o.G.u, Math.max(0, o.hh[S.at[S.r]])) + 0.7; tri.position.set(0, R0 + 0.55, o.grp.position.z); tri.scale.setScalar(0.85);
      },
    };
    mk.mesh.visible = false;
    const F = filmed(B, { hw: 32.5, hh: 36, dist: 120, redraw: ctx.redraw });
    const sl = document.querySelector('.hub-scrub'); if (sl) document.getElementById('ring').after(sl);      // the slider stays under its dial's button
    return F;
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
