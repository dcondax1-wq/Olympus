/* Hub 07 · Twin days (day-1219-hubs). The last NQ session's shape (30-min closes from the open, in day-ranges) drawn as a line of
 * light; its five closest past sessions are ghost lines lying almost on top of it, and at the session's end each ghost peels off into
 * what that day's NEXT session did, fanning out in depth: up in cyan, down in pink. Data: nq/hubs/twin_days.json (built nightly by
 * tools/hubs/twin_days_build.py from data/NQ_15m.csv), with its honest walk-forward score. Context, never a signal. Market data only,
 * never an account or a bot. Focal point: the split where the ghosts peel off.
 * day-1220-hubs-twins (owner 12-20 "make each one look better with more information"): the closer a twin, the brighter its glow (3D +
 * chips); a scrub chart in the sheet (touch and drag on the phone, the mouse on a PC) moves a light across every path in 3D and reads
 * the half hour; the verdict bar (up / flat / down next session); each twin's date with that day's releases (data/news/events.csv +
 * the heavyweights' report dates); the hit rate with the last 20 calls (the builder's walk-forward score). Data text goes in as text. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop, mirror, ribbon, drawn } from './film.js?v=1';

const X0 = -6, X1 = 0, X2 = 6;          // the last session runs X0 -> X1, the next one X1 -> X2
const YS = 3.4;                               // one day-range = 3.4 units
const DOC = document;
const ST = { i: -1, pick: -1, scene: null, chips: [], svg: null };
const yr = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ''); return m ? H.MON[+m[2] - 1] + ' ' + (+m[3]) + " '" + m[1].slice(2) : ''; };

/* ------------------------------------------------------------------ the sheet (day-1220-hubs-twins) */
const sg = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.int(Math.abs(x));
const dirOf = (tw) => tw.next_dir || (tw.next_move > 0 ? 'up' : tw.next_move < 0 ? 'down' : 'flat');
function ageDays(iso) {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  const n = (x) => Date.UTC(+x.slice(0, 4), +x.slice(5, 7) - 1, +x.slice(8, 10)) / 864e5;
  return /^\d{4}-\d\d-\d\d/.test(iso || '') ? Math.round(n(p) - n(iso)) : 0;
}
/* brightness per twin: the closest is 1, the least alike of the five 0 (plus its own % so a set of near-equal twins glows evenly) */
function glows(tw) {
  const s = tw.map((t) => +t.sim || 0), mx = Math.max(...s), mn = Math.min(...s);
  return s.map((v) => (mx - mn < 1 ? 0.8 : 0.25 + 0.75 * (v - mn) / (mx - mn)));
}
/* half hour i of the 92 (46 last session + 46 next) -> its ET clock time (a session runs 6 PM -> 5 PM ET) */
function clock(i) {
  const m = (18 * 60 + 30 * ((i % 46) + 1)) % (24 * 60), h = Math.floor(m / 60), mm = m % 60;
  return (h % 12 || 12) + ':' + String(mm).padStart(2, '0') + (h < 12 ? ' AM' : ' PM');
}
function el(tag, cls, text) { const e = DOC.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

function sheet(d, atr) {
  const T = d.today.path, tw = d.twins, G = glows(tw), end = T[T.length - 1];
  /* the chart: x 0..400 = 92 half hours, y from the lowest to the highest value on screen */
  const svg = DOC.getElementById('twSvg'); if (!svg) return;
  const NS = svg.namespaceURI, mk = (t, a) => { const e = DOC.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); svg.appendChild(e); return e; };
  const ser = [{ v: T.slice(), cls: 'now', k: -1 }];
  tw.forEach((t, k) => { ser.push({ v: t.path.slice(), cls: 'gh', k }); ser.push({ v: t.next.map((x) => end + x), cls: dirOf(t), k, nx: true }); });
  let lo = 0, hi = 0; for (const s of ser) for (const x of s.v) { lo = Math.min(lo, x); hi = Math.max(hi, x); }
  const pad = (hi - lo) * 0.08 || 0.1; lo -= pad; hi += pad;
  const X = (i) => (i / 91) * 400, Y = (v) => 92 - ((v - lo) / (hi - lo)) * 92;
  const dOf = (v, off) => v.map((x, i) => (i ? 'L' : 'M') + X(i + off).toFixed(1) + ' ' + Y(x).toFixed(1)).join('');
  mk('path', { class: 'zero', d: 'M0 ' + Y(0).toFixed(1) + 'L400 ' + Y(0).toFixed(1) });
  for (const s of ser) {
    const off = s.nx ? 45 : 0, v = s.nx ? [end].concat(s.v) : s.v;
    if (s.k < 0) { mk('path', { class: 'now-g', d: dOf(v, off) }); s.p = mk('path', { class: 'now', d: dOf(v, off) }); continue; }
    const g = G[s.k];
    if (s.nx) mk('path', { class: s.cls + ' tw-t', 'data-k': s.k, d: dOf(v, off), 'stroke-width': (3 + 6 * g).toFixed(1), 'stroke-opacity': (0.06 + 0.16 * g).toFixed(2) });
    s.p = mk('path', { class: s.cls + ' tw-t', 'data-k': s.k, d: dOf(v, off), 'stroke-width': s.nx ? (1 + 1.2 * g).toFixed(1) : '1', 'stroke-opacity': (s.nx ? 0.35 + 0.6 * g : 0.12 + 0.3 * g).toFixed(2) });
  }
  const cur = mk('path', { class: 'cur', d: 'M0 0L0 92' });
  const dots = ser.map((s) => mk('circle', { class: s.k < 0 ? 'now' : s.nx ? s.cls : 'now', r: s.k < 0 ? 3 : 2.4 }));
  const read = DOC.getElementById('twRead');
  const show = (i) => {
    ST.i = i;
    svg.classList.toggle('is-scrub', i >= 0);
    if (ST.scene) ST.scene.scrub(i);
    if (i < 0) { read.textContent = 'Touch and drag the paths to read any half hour'; return; }
    cur.setAttribute('d', 'M' + X(i).toFixed(1) + ' 0L' + X(i).toFixed(1) + ' 92');
    ser.forEach((s, k) => {
      const inDay = i <= 45, ok = s.nx ? !inDay || i === 45 : inDay, v = s.nx ? (i === 45 ? end : s.v[i - 46]) : s.v[i];
      const pk = ST.pick >= 0 && s.k >= 0 && s.k !== ST.pick;
      dots[k].style.display = ok && !(s.k >= 0 && !s.nx && !inDay) && !pk ? '' : 'none';
      if (ok) { dots[k].setAttribute('cx', X(i).toFixed(1)); dots[k].setAttribute('cy', Y(v).toFixed(1)); }
    });
    read.textContent = '';
    if (i <= 45) {
      const mv = T[i] * atr, av = tw.reduce((a, t) => a + t.path[i], 0) / tw.length * atr;
      read.append(el('b', null, H.md(d.today.d) + ' ' + clock(i) + ' ET'), ' · last ' + sg(mv) + ' pts · twins ' + sg(av));
    } else {
      const j = i - 46, vs = tw.map((t) => t.next[j] * atr), up = vs.filter((x) => x > 0).length, av = vs.reduce((a, x) => a + x, 0) / vs.length;
      read.append(el('b', null, 'Next session ' + clock(i) + ' ET'), ' · twins avg ' + sg(av) + ' · ' + up + ' of ' + vs.length + ' up');
    }
  };
  const at = (e) => { const r = svg.getBoundingClientRect(); return Math.round(H.clamp((e.clientX - r.left) / Math.max(1, r.width), 0, 1) * 91); };
  let held = false;
  svg.addEventListener('pointerdown', (e) => { held = true; try { svg.setPointerCapture(e.pointerId); } catch (x) { /* */ } show(at(e)); });
  svg.addEventListener('pointermove', (e) => { if (held || e.pointerType === 'mouse') show(at(e)); });
  const up = (e) => { held = false; if (e.pointerType !== 'mouse') setTimeout(() => { if (!held) show(-1); }, 1600); };
  svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up);
  svg.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse' && !held) show(-1); });
  ST.svg = svg; ST.show = show;

  /* the verdict bar: how many twins closed up / flat / down the session after */
  const b = barOf(d) || { up: tw.filter((t) => dirOf(t) === 'up').length, flat: tw.filter((t) => dirOf(t) === 'flat').length, down: tw.filter((t) => dirOf(t) === 'down').length };
  const vb = DOC.getElementById('twVbar');
  if (vb) for (const k of ['up', 'flat', 'down']) if (b[k]) { const i = el('i', k); i.style.flexGrow = String(b[k]); vb.appendChild(i); }
  const vk = DOC.getElementById('twVk'); if (vk) vk.textContent = b.up + ' up · ' + b.flat + ' flat · ' + b.down + ' down';

  /* the hit rate: the last 20 calls, filled = right */
  const sc = d.score || {}, rc = sc.recent || [], dots2 = DOC.getElementById('twDots');
  if (dots2) for (const r of rc) { const i = el('i', r.right ? 'ok' : ''); i.title = H.md(r.d) + ': called ' + r.call + ', went ' + r.real; dots2.appendChild(i); }
  const hk = DOC.getElementById('twHitK');
  if (hk) hk.textContent = rc.length ? rc.filter((r) => r.right).length + ' of ' + rc.length + ' right' : 'No calls graded yet';
  const ag = sc.agree && sc.agree['5-0'];
  if (ag && ag[1]) put('scoreK', 'Right since ' + (sc.since || '').slice(0, 4) + ' · all 5 agree ' + Math.round(100 * ag[0] / ag[1]) + '%');

  /* one chip per twin: brighter = more alike; tap lights its path in the chart and the 3D view */
  const list = DOC.getElementById('twList');
  if (list) {
    tw.forEach((t, k) => {
      const c = el('button', 'tw-chip'); c.type = 'button'; c.setAttribute('aria-pressed', 'false');
      c.style.setProperty('--g', G[k].toFixed(2)); c.style.setProperty('--tw-c', 'var(--tw-' + ({ up: 'up', down: 'dn', flat: 'fl' })[dirOf(t)] + ')');
      const ev = (t.events || []).join(', ');
      c.append(el('b', null, yr(t.d)), el('span', 's', (t.dow ? t.dow + ' · ' : '') + t.sim + '% alike'), el('span', 'e', ev || 'No big release'),
        el('span', 'n', 'Next ' + sg(Math.round(t.next_move * atr)) + ' pts'));
      c.setAttribute('aria-label', yr(t.d) + ', ' + t.sim + ' percent alike, ' + (ev || 'no big release') + ', next session ' + sg(Math.round(t.next_move * atr)) + ' points');
      c.addEventListener('click', () => pick(ST.pick === k ? -1 : k));
      list.appendChild(c); ST.chips.push(c);
    });
  }
}
function pick(k) {
  ST.pick = k;
  ST.chips.forEach((c, i) => c.setAttribute('aria-pressed', String(i === k)));
  if (ST.svg) { ST.svg.classList.toggle('has-pick', k >= 0); ST.svg.querySelectorAll('path.tw-t').forEach((p) => p.classList.toggle('is-pick', +p.getAttribute('data-k') === k)); }
  if (ST.scene) ST.scene.pick(k);
  if (ST.show && ST.i >= 0) ST.show(ST.i);
}

const times = (n) => (n === 0 ? 'never' : n === 1 ? 'once' : n === 2 ? 'twice' : n + ' times');
/* up / flat / down after the look-alikes, one count for the whole page */
const barOf = (d) => (d.verdict && d.verdict.bar) || { up: d.twins.filter((t) => dirOf(t) === 'up').length, flat: d.twins.filter((t) => dirOf(t) === 'flat').length, down: d.twins.filter((t) => dirOf(t) === 'down').length };

const hub = {
  id: 'twins', still: 9, clear: 0x030302,
  bloom: { strength: 0.35, radius: 0.6, threshold: 1.0 },
  orbit: { yaw: -1.32, pitch: 0.42, dist: 19, minPitch: 0.04, maxPitch: 1.3, drift: 0.09 },
  scout: { match: /^NQ WEEK/, prefer: /2% up day/i },
  oneK: 'For NQ',
  one(d) {                                                  // team-1225: one sentence on NQ
    const b = barOf(d), s = d.score || {}, hit = s.tries ? Math.round((100 * s.hits) / s.tries) : null, k = Math.abs(b.up - b.down);
    return (k < 2 ? 'No lean. ' : b.up > b.down ? 'A lean up, but a weak one. ' : 'A lean down, but a weak one. ') + 'After the ' + d.twins.length + ' past days most like this one, NQ rose ' + times(b.up) + (b.flat ? ', fell ' + times(b.down) + ' and was flat ' + times(b.flat) : ' and fell ' + times(b.down))
      + (hit != null ? '; these calls are right ' + hit + '% of the time, a coin flip.' : '.');
  },
  async data() {
    const d = await json('../../nq/hubs/twin_days.json');
    if (!d.today || !d.today.path || !(d.twins || []).length) throw new Error('nq/hubs/twin_days.json has no twins yet');
    return d;
  },
  text(d) {
    const v = d.verdict || {}, atr = d.today.atr || 0, n = v.n || d.twins.length;
    put('span', 'after ' + H.md(d.today.d));
    put('big', barOf(d).up + ' of ' + n);
    put('bigK', 'twins went up next');
    put('cap', 'The white path is the last session. Past the white line, the ' + n + ' coloured paths are what the most similar past sessions did next. '
      + 'Context only: twins call the next day about as well as a coin.');
    const med = v.median_pts; put('med', (med > 0 ? '+' : med < 0 ? '−' : '') + H.int(Math.abs(med || 0)) + ' pts'); put('medK', 'Median next session');
    const b = d.twins[0]; put('best', yr(b.d)); put('bestK', 'Closest twin · ' + b.sim + '%');
    const s = d.score || {};
    if (s.tries) { put('score', Math.round(100 * s.hits / s.tries) + '%'); put('scoreK', 'Right since ' + (s.since || '').slice(0, 4) + ' · coin 50%'); }
    const age = ageDays(d.today.d);
    if (age > 4) put('span', 'after ' + H.md(d.today.d) + ' · ' + age + ' days old');
    sheet(d, atr);
  },
  build(ctx, d) {
    /* team-1225: a road into the distance. The near half is the last session (a white ceramic path), the far half is what each look-alike
       day did next: five polished paths, up in cyan, down in pink, mirrored in a black floor. One effect: the light that lays each path. */
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(36, 1, 0.1, 400);
    const T = d.today.path, n0 = T.length, end = T[n0 - 1], atr = d.today.atr || 0, tw = d.twins, nT = tw.length, G = glows(tw);
    backdrop(scene, 0x010202, 0x020406);
    scene.environment = studio(ctx.renderer, { keyK: 7, rimK: 9, fillK: 0.8, fill: 0x9fb4c8 });
    const sun = new THREE.DirectionalLight(0xffffff, 0.8); sun.position.set(-4, 9, 4); scene.add(sun);
    const xa = (i, n, a, b) => a + (b - a) * (n === 1 ? 1 : i / (n - 1));
    /* a real path is jagged: a light 3-point blend and a spline make it a road, the picks and the reading keep the exact values */
    const road = (pts, m) => {
      const sm = pts.map((q, i) => (i && i < pts.length - 1 ? [q[0], (pts[i - 1][1] + 2 * q[1] + pts[i + 1][1]) / 4, q[2]] : q));
      return new THREE.CatmullRomCurve3(sm.map((q) => new THREE.Vector3(...q)), false, 'centripetal').getSpacedPoints(m).map((v) => [v.x, v.y, v.z]);
    };
    const world = new THREE.Group(); scene.add(world);
    const tpts = T.map((v, i) => [xa(i, n0, X0, X1), v * YS, 0]), segs = ctx.lite ? 90 : 200;
    const mNow = drawn({ color: 0xb9c2cc, roughness: 0.3, metalness: 0.35 });
    const now = new THREE.Mesh(ribbon(road(tpts, segs), 1.15, 0.13), mNow); world.add(now);
    /* the twins: side by side past the split, the most alike in the middle */
    const order = tw.map((t, k) => k).sort((a, b) => tw[a].next_move - tw[b].next_move), seat = []; order.forEach((k, i) => { seat[k] = (i - (nT - 1) / 2) * 1.15; });
    const paths = [], tags = [], picks = [];
    let low = Math.min(0, ...tpts.map((q) => q[1]));
    tw.forEach((t, k) => {
      const dir = dirOf(t), col = dir === 'flat' ? 0x9aa6b4 : dir === 'up' ? 0x0a9fd0 : 0xe01860, css = dir === 'flat' ? '#C4CCD6' : dir === 'up' ? '#6FE8FF' : '#FF8FC0';
      const nn = t.next.length, np = [[X1 + 0.02, end * YS, seat[k] * 0.2]];
      t.next.forEach((v, i) => { const f = (i + 1) / nn, e = H.smooth(0, 0.42, f); np.push([xa(i + 1, nn + 1, X1, X2), (end + v) * YS, H.lerp(seat[k] * 0.2, seat[k], e)]); });
      np.forEach((q) => { low = Math.min(low, q[1]); });
      const m = drawn({ color: col, roughness: 0.3, metalness: 0.45, emissive: col, emissiveIntensity: 0.05 + 0.1 * G[k] });
      const mesh = new THREE.Mesh(ribbon(road(np, segs), 0.66, 0.1), m); world.add(mesh);
      const day = t.path.map((v, i) => new THREE.Vector3(xa(i, t.path.length, X0, X1), v * YS, 0)), next = np.map((q) => new THREE.Vector3(...q)), last = next[next.length - 1];
      paths.push({ day, next, m, mesh, col, css, e0: m.emissiveIntensity, c0: new THREE.Color(col), t0: 1.5 + order.indexOf(k) * 0.16 });
      const sgA = (x) => sg(Math.round(x * atr)), it = { kick: 'Twin ' + (k + 1) + ' of ' + nT + ' · ' + t.sim + '% alike', title: yr(t.d), color: css, k,
        rows: [['That day', (t.events || []).join(', ') || 'No big release'], ['Next session', H.md(t.next_d)], ['Close vs open', sgA(t.next_move) + ' pts'], ['Best high', sgA(t.next_hi) + ' pts'], ['Worst low', sgA(t.next_lo) + ' pts']],
        note: 'Its path past the split is what that day did next; the others dim while it is picked.' };
      for (const f of [0.35, 0.6, 1]) picks.push({ ...it, p: next[Math.round((next.length - 1) * f)] });
      tags.push({ el: ctx.tag('<b>' + sgA(t.next_move) + '</b>', css, ''), p: last.clone().add(new THREE.Vector3(0, 0.35, 0)), hide: true, at: 3.1 + order.indexOf(k) * 0.1, k });
    });
    const mv = Math.round(end * atr);
    tags.push({ el: ctx.tag('<b>' + H.md(d.today.d) + '</b> <i>' + sg(mv) + ' pts</i>', '#F2F5F8', ''), p: new THREE.Vector3((X0 + X1) / 2, T[Math.floor(n0 / 2)] * YS + 0.7, 0), hide: true, at: 1.6 });
    /* the split: a thin gate of light where the last session ends */
    const gate = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.02, 6.4), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0 }));
    const fy = low - 0.55; gate.position.set(X1, end * YS + 0.03, 0); scene.add(gate);
    const mir = mirror(scene, world, { y: fy, keep: 0.84, fade: 13, color: 0x04060a, glow: 0x03070c });

    /* the finger on the chart: a bead on every path at that half hour */
    const ball = new THREE.SphereGeometry(1, 24, 16);
    const bead = (c, r) => { const b = new THREE.Mesh(ball, new THREE.MeshStandardMaterial({ color: c, roughness: 0.15, emissive: c, emissiveIntensity: 0.9 })); b.scale.setScalar(r); b.visible = false; scene.add(b); return b; };
    const bNow = bead(0xffffff, 0.24), bTw = paths.map((q) => bead(q.col, 0.2));
    let scrubI = -1, picked = -1; const up = new THREE.Vector3(0, 0.22, 0), tV = tpts.map((q) => new THREE.Vector3(...q));
    ST.scene = {
      scrub: (i) => {
        scrubI = i; const inDay = i <= 45; bNow.visible = i >= 0 && inDay; if (bNow.visible) bNow.position.copy(tV[Math.min(i, n0 - 1)]).add(up);
        paths.forEach((q, k) => { bTw[k].visible = i > 45 && (picked < 0 || picked === k); if (i > 45) bTw[k].position.copy(q.next[Math.min(i - 45, q.next.length - 1)]).add(up); });
        if (ctx.redraw) ctx.redraw();
      },
      pick: (k) => { picked = k; if (ctx.redraw) ctx.redraw(); },
    };
    const grey = new THREE.Color(0x1c222a), dim = paths.map(() => 0);
    return {
      scene, camera, target: new THREE.Vector3(0.6, end * YS * 0.55 - 0.3, 0), tags, picks, passes: [new Grade({ exposure: 1.0 })],
      frame: { w: 3.8, h: 4.2 },
      onPick: (it) => { pick(it ? it.k : -1); },
      update(t, dt) {
        mNow.k.uCut.value = H.ease(t / 1.5) * 1.02; mNow.k.uGlow.value = 5 * (1 - H.smooth(1.2, 1.7, t));
        gate.material.opacity = 0.75 * H.smooth(1.2, 1.7, t);
        paths.forEach((q, k) => {
          const f = H.clamp((t - q.t0) / 1.6, 0, 1); q.m.k.uCut.value = H.ease(f) * 1.02 - 0.001; q.m.k.uGlow.value = 5 * (1 - H.smooth(0.75, 1, f));
          const to = picked >= 0 && picked !== k ? 1 : 0; dim[k] += (to - dim[k]) * (dt ? 1 - Math.exp(-dt * 10) : 1);
          q.m.color.copy(q.c0).lerp(grey, dim[k] * 0.9); q.m.emissiveIntensity = q.e0 * (1 - dim[k]) + (picked === k ? 0.25 : 0);
        });
        mir.sync();
        for (const g of tags) g.hide = t < g.at || (picked >= 0 && g.k != null && g.k !== picked);
      },
    };
  },
};
boot(hub);
