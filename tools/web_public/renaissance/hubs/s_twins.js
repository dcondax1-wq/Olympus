/* Hub 07 · Twin days (day-1219-hubs). The last NQ session's shape (30-min closes from the open, in day-ranges) drawn as a line of
 * light; its five closest past sessions are ghost lines lying almost on top of it, and at the session's end each ghost peels off into
 * what that day's NEXT session did, fanning out in depth: up in cyan, down in pink. Data: nq/hubs/twin_days.json (built nightly by
 * tools/hubs/twin_days_build.py from data/NQ_15m.csv), with its honest walk-forward score. Context, never a signal. Market data only,
 * never an account or a bot. Focal point: the split where the ghosts peel off. */
import { boot, json, put, H, THREE } from './hubs.js?v=4';

const X0 = -6, X1 = 0, X2 = 6;          // the last session runs X0 -> X1, the next one X1 -> X2
const YS = 3.4;                               // one day-range = 3.4 units
const C_TODAY = 0xcdd3da, C_GHOST = 0xcfd8ff, C_UP = 0x6fe8ff, C_DN = 0xff6fae;
const yr = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ''); return m ? H.MON[+m[2] - 1] + ' ' + (+m[3]) + " '" + m[1].slice(2) : d; };

const hub = {
  id: 'twins', still: 9, clear: 0x030302,
  bloom: { strength: 0.95, radius: 0.5, threshold: 0.3 },
  orbit: { yaw: -0.22, pitch: 0.16, dist: 19, minPitch: -0.3, maxPitch: 1.1, drift: 0.12 },
  scout: { match: /^NQ WEEK/, prefer: /2% up day/i },
  one(d) {                                                  // day-1219-hubplus: today in one line
    const v = d.verdict || {}, n = v.n || d.twins.length, up = v.up || 0, med = v.median_pts || 0, s = d.score || {};
    const hit = s.tries ? Math.round((100 * s.hits) / s.tries) : null;
    return (up * 2 > n ? up + ' of ' + n + ' twins went up next' : up * 2 < n ? (n - up) + ' of ' + n + ' twins went down next' : 'The twins split evenly')
      + ', median ' + (med > 0 ? '+' : med < 0 ? '−' : '') + H.int(Math.abs(med)) + ' pts. ' + (hit != null ? 'Their calls are right ' + hit + '% of the time: a coin, so context only.' : 'Context only.');
  },
  async data() {
    const d = await json('../../nq/hubs/twin_days.json');
    if (!d.today || !d.today.path || !(d.twins || []).length) throw new Error('nq/hubs/twin_days.json has no twins yet');
    return d;
  },
  text(d) {
    const v = d.verdict || {}, atr = d.today.atr || 0, up = v.up || 0, n = v.n || d.twins.length;
    put('span', 'after ' + H.md(d.today.d));
    put('big', up + ' of ' + n);
    put('bigK', 'twins went up next');
    put('cap', 'The light is the last session. The ghosts are the ' + n + ' past sessions most like it; past the split they show what came next. '
      + 'Context only: twins call the next day about as well as a coin.');
    const med = v.median_pts; put('med', (med > 0 ? '+' : med < 0 ? '−' : '') + H.int(Math.abs(med || 0)) + ' pts'); put('medK', 'Median next session');
    const b = d.twins[0]; put('best', yr(b.d)); put('bestK', 'Closest twin · ' + b.sim + '%');
    const s = d.score || {};
    if (s.tries) { put('score', Math.round(100 * s.hits / s.tries) + '%'); put('scoreK', 'Right since ' + (s.since || '').slice(0, 4) + ' · coin 50%'); }
    void atr;
  },
  build(ctx, d) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const T = d.today.path, n0 = T.length, end = T[n0 - 1], atr = d.today.atr || 0;
    const xa = (i, n, a, b) => a + (b - a) * (n === 1 ? 1 : i / (n - 1));
    const tags = [], seg = [];

    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.035,0.03,0.018), vec3(0.004,0.004,0.006), smoothstep(-0.2,0.5,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* a line of light along points; drawn in over time with setDrawRange (TubeGeometry indices run along the curve) */
    const line = (pts, rad, col, op, segs) => {
      const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
      const g = new THREE.TubeGeometry(curve, segs, rad, 6, false);
      const m = new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      const mesh = new THREE.Mesh(g, m); scene.add(mesh);
      const total = g.index ? g.index.count : g.attributes.position.count;
      g.setDrawRange(0, 0);
      return { mesh, g, m, total, curve, op };
    };

    /* the last session: a bright tube + a soft wide glow tube under it */
    const tp = T.map((v, i) => new THREE.Vector3(xa(i, n0, X0, X1), v * YS, 0));
    const today = line(tp, 0.07, C_TODAY, 1, 180), todayGlow = line(tp, 0.2, 0x49515b, 0.35, 120);
    seg.push({ L: today, t0: 0.3, t1: 2.6 }, { L: todayGlow, t0: 0.3, t1: 2.6 });

    /* the twins: their own day as a ghost (almost on top of the light), then their next session peeling off in depth */
    const heads = [], nT = d.twins.length, picks = [];
    let picked = -1;
    d.twins.forEach((tw, k) => {
      const zf = (k - (nT - 1) / 2) * 1.25;
      const gp = tw.path.map((v, i) => new THREE.Vector3(xa(i, tw.path.length, X0, X1), v * YS, -0.12 * (k + 1)));
      const gL = line(gp, 0.025, C_GHOST, 0.45, 120); seg.push({ L: gL, t0: 1.6 + k * 0.12, t1: 3.0 + k * 0.12 });
      const nx = tw.next, nn = nx.length, col = tw.next_move >= 0 ? C_UP : C_DN;
      const np = [new THREE.Vector3(X1, end * YS, -0.12 * (k + 1))];
      nx.forEach((v, i) => { const f = (i + 1) / nn, e = f * f * (3 - 2 * f); np.push(new THREE.Vector3(xa(i + 1, nn + 1, X1, X2), (end + v) * YS, H.lerp(-0.12 * (k + 1), zf, e))); });
      const nL = line(np, 0.045, col, 0.95, 160), nG = line(np, 0.16, col, 0.22, 100);
      const t0 = 3.2 + k * 0.35; seg.push({ L: nL, t0, t1: t0 + 2.2 }, { L: nG, t0, t1: t0 + 2.2 });
      const last = np[np.length - 1];
      const hd = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      hd.scale.setScalar(0.7); scene.add(hd); heads.push({ hd, curve: nL.curve, t0, t1: t0 + 2.2, nL, nG, gL, op: [nL.op, nG.op, gL.op] });
      const sg = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.int(Math.abs(x * atr));
      picks.push({ p: last, kick: 'Twin ' + (k + 1) + ' of ' + nT + ' · ' + tw.sim + '% alike', title: yr(tw.d), color: '#' + new THREE.Color(col).getHexString(), k,
        rows: [['Next session', H.md(tw.next_d)], ['Close vs open', sg(tw.next_move) + ' pts'], ['Best high', sg(tw.next_hi) + ' pts'], ['Worst low', sg(tw.next_lo) + ' pts']],
        note: 'Its path past the split is what that day did next; the others dim while it is picked.' });
      picks.push({ ...picks[picks.length - 1], p: np[Math.floor(np.length / 2)] });
      const pts = Math.round(tw.next_move * atr);
      tags.push({ el: ctx.tag('<b>' + yr(tw.d) + '</b> <i>next ' + (pts > 0 ? '+' : pts < 0 ? '−' : '') + H.int(Math.abs(pts)) + ' pts</i>', '#' + new THREE.Color(col).getHexString(), ''), p: last.clone().add(new THREE.Vector3(0.15, 0, 0)), hide: true, at: t0 + 2.0 });
    });

    /* the split: a tall glass pane where the last session ends */
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(7.5, 9), new THREE.ShaderMaterial({
      uniforms: { uA: { value: 0 }, uT: { value: 0 } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uA; uniform float uT; varying vec2 vU; void main(){ float e = smoothstep(0.0, 0.25, vU.y) * smoothstep(1.0, 0.75, vU.y) * smoothstep(0.0, 0.2, vU.x) * smoothstep(1.0, 0.8, vU.x); float s = smoothstep(0.985, 1.0, sin((vU.y - uT * 0.05) * 60.0) * 0.5 + 0.5); gl_FragColor = vec4(vec3(0.65, 0.69, 0.75) * (0.04 + 0.08 * s) * e * uA, 1.0); }',
    }));
    pane.rotation.y = Math.PI / 2; pane.position.set(X1, end * YS * 0.5, 0); scene.add(pane);
    const split = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xdfe3e8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    split.position.set(X1, end * YS, 0); split.scale.setScalar(1.4); scene.add(split);

    /* floor: the zero line (the open) and +-1 day-range, faint */
    const fl = [], fc = [];
    for (const y of [-1, -0.5, 0, 0.5, 1]) { const k = y === 0 ? 0.35 : 0.12; fl.push(X0, y * YS, 0, X2, y * YS, 0); fc.push(k, k * 0.9, k * 0.6, k, k * 0.9, k * 0.6); }
    const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.Float32BufferAttribute(fl, 3)); fg.setAttribute('color', new THREE.Float32BufferAttribute(fc, 3));
    const fm = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.LineSegments(fg, fm));

    const mv = Math.round(end * atr);
    tags.push({ el: ctx.tag('<b>Last session</b> <i>' + H.md(d.today.d) + ' · ' + (mv >= 0 ? '+' : '−') + H.int(Math.abs(mv)) + ' pts</i>', '#cdd3da', 'r'), p: new THREE.Vector3(X1 - 0.2, end * YS + 0.55, 0), hide: true, at: 2.4 });
    tags.push({ el: ctx.tag('<i>Open · 6 PM ET</i>', '#cdd3da', ''), p: new THREE.Vector3(X0, 0.35, 0), hide: true, at: 2.4 });
    tags.push({ el: ctx.tag('<i>What came next →</i>', '#dfe3e8', ''), p: new THREE.Vector3(X1 + 0.3, end * YS + 2.6, 0), hide: true, at: 3.2 });

    const midY = H.clamp(end * YS * 0.5, -3, 3);
    return {
      scene, camera, target: new THREE.Vector3(0.3, midY - 0.4, 0), tags, picks,
      onPick: (it) => { picked = it ? it.k : -1; },
      fit: (a) => (a < 0.7 ? 2.15 : a < 1.1 ? 1.2 : 0.85),
      shift: (a) => (a < 0.8 ? 0.15 : 0),
      update(t) {
        for (const s of seg) {
          const k = H.ease(H.clamp((t - s.t0) / (s.t1 - s.t0), 0, 1));
          s.L.g.setDrawRange(0, Math.floor(s.L.total * k / 6) * 6);
          s.L.m.opacity = s.L.op * Math.min(1, k * 4);
        }
        if (picked >= 0) heads.forEach((h, i) => { const dim = i === picked ? 1.25 : 0.18; h.nL.m.opacity = Math.min(1, h.op[0] * dim); h.nG.m.opacity = h.op[1] * dim; h.gL.m.opacity = h.op[2] * dim; });
        for (const h of heads) {
          const k = H.clamp((t - h.t0) / (h.t1 - h.t0), 0, 1);
          const loop = t > h.t1 + 1.5 ? ((t - h.t1 - 1.5) * 0.18) % 1 : null;           // after the reveal, a spark keeps running each path
          const f = loop == null ? H.ease(k) : loop;
          h.hd.position.copy(h.curve.getPointAt(Math.min(0.999, f)));
          h.hd.material.opacity = (loop == null ? (k > 0 && k < 1 ? 1 : k >= 1 ? 0.8 : 0) : 0.55 + 0.45 * Math.sin(f * Math.PI)) * (picked >= 0 && heads.indexOf(h) !== picked ? 0.2 : 1);
        }
        pane.material.uniforms.uA.value = H.smooth(2.2, 3.2, t); pane.material.uniforms.uT.value = t;
        split.material.opacity = H.smooth(2.3, 3.0, t) * (0.75 + 0.25 * Math.sin(t * 2.2));
        fm.opacity = H.smooth(0.2, 1.4, t);
        for (const g of tags) g.hide = t < g.at;
      },
    };
  },
};
boot(hub);
