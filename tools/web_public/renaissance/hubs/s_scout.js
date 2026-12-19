/* Hub 08 · Scout (day-1219-hubs, owner 12-19: the "web crawler" look: "goes through pages of important information, and it's like an
 * animation on the screen and finds and learns constantly"). Floating pages, one per source the system reads (the free data feeds:
 * CBOE, SqueezeMetrics, CFTC, FRED, Treasury; the economic calendar; the news reactions; the liquidity and twin-day maps; the research
 * memory; this week's big releases). A scout of light hops page to page, a scan line reads each one, the page lights up, a link is drawn
 * from where it came from (and every few pages, into the research memory: it learns). At the end: "Found today: N new things", then the
 * round starts again in a new order. Visual only: it reads the site's own JSON (never an outside site from the phone), never an account. */
import { boot, maybe, put, H, THREE } from './hubs.js';

const ACC = 0xb18cff, CW = 2.3, CH = 1.45;
const clean = (s) => String(s || '').replace(/\(?\$\s?[\d,.]+[^)]*\)?/g, '').replace(/\s+/g, ' ').trim();
const day = (s) => (/^(\d{4}-\d{2}-\d{2})/.exec(s || '') || [])[1] || '';
const addDays = (d, k) => { const t = Date.parse(d + 'T12:00:00Z'); return isFinite(t) ? new Date(t + k * 864e5).toISOString().slice(0, 10) : ''; };

const hub = {
  id: 'scout', still: 40, clear: 0x020205,
  bloom: { strength: 0.85, radius: 0.5, threshold: 0.55 },
  orbit: { yaw: 0.0, pitch: 0.12, dist: 15, minPitch: -0.6, maxPitch: 0.9, drift: 0.16 },
  async data() {
    const [md, gm, tw, lq, nw, wk, kg, ix] = await Promise.all(['../../nq/markets_daily.json', '../../nq/hubs/gamma.json', '../../nq/hubs/twin_days.json',
      '../../nq/hubs/liquidity.json', '../../nq/hubs/news.json', '../../nq/news_week.json', '../kgraph.json', '../../nq/hubs/intermarket.json'].map(maybe));
    const cards = [];
    const last = (k) => (md && md[k] && md[k].rows && md[k].rows.length ? md[k].rows[md[k].rows.length - 1] : null);
    const nq = last('nq'), vx = last('vxn'), vi = last('vix'), v3 = last('vix3m');
    if (nq) cards.push({ src: 'CME futures', title: 'NQ1! daily bars', lines: ['Close ' + H.pts(nq[nq.length - 1]), 'High ' + H.pts(nq[2]) + ' · low ' + H.pts(nq[3]), 'Session ' + H.md(nq[0])], d: nq[0] });
    if (vx) cards.push({ src: 'CBOE', title: 'Volatility index', lines: ['VXN ' + H.pts(vx[1]) + (vi ? ' · VIX ' + H.pts(vi[1]) : ''), v3 ? 'VIX 3-month ' + H.pts(v3[1]) : 'Daily closes', 'Close ' + H.md(vx[0])], d: vx[0] });
    if (gm && gm.last) cards.push({ src: 'SqueezeMetrics', title: 'Dealer gamma · DIX', lines: ['GEX ' + (gm.last.gex >= 0 ? '+' : '') + H.pts(gm.last.gex, 1) + ' bn', 'DIX ' + H.pts(gm.last.dix * 100, 1) + '%', gm.days + ' days kept'], d: gm.asof });
    cards.push({ src: 'CFTC', title: 'Commitments of Traders', lines: ['Nasdaq futures positions', 'Asset managers vs funds', 'Weekly, every Friday'], d: '' });
    cards.push({ src: 'FRED', title: 'Rates and liquidity', lines: ['Yields, dollar, Fed balance', 'Free St. Louis Fed series', 'Daily'], d: '' });
    cards.push({ src: 'US Treasury', title: 'Yield curve', lines: ['2-year to 30-year yields', 'Auctions calendar', 'Daily'], d: '' });
    if (ix && ix.today) { const r = (ix.today.find((x) => /regime/i.test(x.k)) || {}).v, e = (ix.today.find((x) => /range/i.test(x.k)) || {}).v; cards.push({ src: 'Intermarket', title: 'Next session read', lines: [r ? 'Regime ' + clean(r) : 'Regime read', e ? 'Range ' + clean(e).slice(0, 26) : 'Expected range', 'Built ' + H.md(day(ix.asof))], d: day(ix.asof) }); }
    if (lq && lq.levels) cards.push({ src: 'Liquidity map', title: 'Stop pools', lines: [lq.levels.length + ' levels mapped', 'Day range ~' + H.int(lq.adr) + ' pts', 'For ' + H.md(lq.for_session)], d: day(lq.asof) });
    if (tw && tw.twins) cards.push({ src: 'Twin days', title: 'Look-alike sessions', lines: [tw.twins.length + ' twins of ' + H.md(tw.asof), 'Closest ' + H.md(tw.twins[0].d) + ' ' + tw.twins[0].d.slice(0, 4), clean(tw.verdict && tw.verdict.say)], d: tw.asof });
    if (nw && nw.next && nw.next.length) { const x = nw.next[0]; cards.push({ src: 'News reactions', title: 'Next big release', lines: [String(x.kind || '').toUpperCase() + ' · ' + H.md(x.date) + ' ' + (x.time || ''), Object.keys(nw.kinds || {}).length + ' kinds studied', 'Built ' + H.md(day(nw.asof))], d: day(nw.asof) }); }
    const ev = (wk && wk.events) || [];
    if (wk) cards.push({ src: 'Economic calendar', title: 'High-impact week', lines: [ev.length + ' big US releases', ev[0] ? 'Next ' + H.md(ev[0].date) + ' ' + ev[0].time : 'None this week', 'Built ' + H.md(wk.built)], d: wk.built });
    ev.slice(0, 3).forEach((e) => cards.push({ src: 'Headline', title: clean(e.title).slice(0, 28), lines: [H.md(e.date) + ' · ' + e.time + ' ET', 'Impact ' + (e.impact || 'high'), 'United States'], d: wk.built, head: true }));
    let notes = 0, links = 0, fresh = 0, research = 0;
    if (kg && kg.n) {
      const keys = (kg.g || []).map((g) => g[0]), skip = keys.indexOf('account');
      const since = addDays(day(kg.asof), -1);
      for (const r of kg.n) { if (r[2] === skip) continue; notes++; if (keys[r[2]] === 'research') research++; if (since && (r[7] || '') >= since) fresh++; }
      links = Math.floor((kg.e || []).length / 2);
      cards.push({ src: 'Research memory', title: 'Notes and links', lines: [H.int(notes) + ' notes · ' + H.int(links) + ' links', H.int(research) + ' research write-ups', 'Updated ' + H.md(kg.asof)], d: day(kg.asof), mem: true, fresh });
    }
    if (cards.length < 4) throw new Error('the scout has too few pages to read yet');
    /* new today: every dated page from the newest day on the site, the release cards of the coming week, the notes added since yesterday */
    const top = cards.map((c) => c.d).filter(Boolean).sort().pop() || '';
    let found = 0; for (const c of cards) { if (c.mem) found += c.fresh || 0; else if (c.head) found += 1; else if (c.d && c.d >= addDays(top, -1)) found += 1; }
    return { cards, found, notes, top };
  },
  text({ cards, found, notes, top }) {
    put('span', H.md(top));
    put('big', H.int(found)); put('bigK', 'new things today');
    put('pages', String(cards.length)); put('links', '—'); put('notes', H.int(notes));
  },
  build(ctx, { cards, found }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 300);
    const rnd = H.rng(1912), N = cards.length;
    const glow = ctx.glowTexture(64);
    const tags = [];

    scene.add(new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float k = 1.0 - abs(vD.y); vec3 c = mix(vec3(0.012,0.012,0.02), vec3(0.04,0.04,0.06), k * k); gl_FragColor = vec4(c,1.0); }',
    })));
    /* dust: the web of everything not read yet */
    { const nd = ctx.lite ? 300 : 700, p = new Float32Array(nd * 3); for (let i = 0; i < nd; i++) { p[3 * i] = (rnd() - 0.5) * 22; p[3 * i + 1] = (rnd() - 0.5) * 26; p[3 * i + 2] = (rnd() - 0.5) * 16 - 3; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
      var dust = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.05, map: glow, color: 0x8f86b8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); scene.add(dust); }

    /* the pages: a canvas texture each, placed in a tall loose cloud (the phone is portrait) */
    const page = (c) => {
      const cv = document.createElement('canvas'); cv.width = 512; cv.height = 324;
      const g = cv.getContext('2d');
      g.fillStyle = 'rgba(12,12,20,0.94)'; g.fillRect(0, 0, 512, 324);
      g.strokeStyle = 'rgba(177,140,255,0.55)'; g.lineWidth = 3; g.strokeRect(1.5, 1.5, 509, 321);
      g.fillStyle = '#B18CFF'; g.font = '600 22px ui-monospace, "SF Mono", Menlo, monospace'; g.fillText(c.src.toUpperCase(), 28, 46);
      g.fillStyle = '#FFFFFF'; g.font = '600 36px Inter, system-ui, -apple-system, "Segoe UI", sans-serif'; g.fillText(c.title, 28, 98);
      g.fillStyle = '#C9CDD6'; g.font = '500 24px ui-monospace, "SF Mono", Menlo, monospace';
      c.lines.slice(0, 3).forEach((l, i) => g.fillText(String(l).slice(0, 30), 28, 150 + i * 38));
      g.fillStyle = 'rgba(255,255,255,0.10)'; for (let i = 0; i < 3; i++) g.fillRect(28, 268 + i * 14, 120 + ((i * 97 + c.title.length * 13) % 300), 6);
      const t = new THREE.CanvasTexture(cv); t.anisotropy = 2; t.needsUpdate = true; return t;
    };
    const pos = [];
    for (let i = 0; i < N; i++) {
      let p, tries = 0;
      do { const k = i / Math.max(1, N - 1); p = new THREE.Vector3((rnd() - 0.5) * 5.2, H.lerp(4.3, -5.4, k) + (rnd() - 0.5) * 0.9, (rnd() - 0.5) * 5); tries++; }
      while (tries < 40 && pos.some((q) => Math.abs(q.x - p.x) < CW * 0.9 && Math.abs(q.y - p.y) < CH * 1.05 && Math.abs(q.z - p.z) < 1.6));
      pos.push(p);
    }
    const P = cards.map((c, i) => {
      const m = new THREE.MeshBasicMaterial({ map: page(c), transparent: true, opacity: 0, color: 0x5a5a66, depthWrite: false });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(CW, CH), m); mesh.position.copy(pos[i]); scene.add(mesh);
      const edge = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.PlaneGeometry(CW * 1.03, CH * 1.04)), new THREE.LineBasicMaterial({ color: ACC, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      mesh.add(edge); edge.position.z = 0.002;
      const scan = new THREE.Mesh(new THREE.PlaneGeometry(CW * 1.02, 0.05), new THREE.MeshBasicMaterial({ color: 0xd7c6ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      mesh.add(scan); scan.position.z = 0.004;
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: ACC, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.scale.set(CW * 1.9, CH * 2.0, 1); halo.position.z = -0.05; mesh.add(halo);
      return { mesh, m, edge, scan, halo, lit: 0 };
    });

    /* the round: visit order (memory last), hop + read timing */
    const HOP = 0.75, READ = 0.7, STEP = HOP + READ, FOUND = 5.5, FADE = 1.2;
    const memI = cards.findIndex((c) => c.mem);
    const order = (seed) => { const r = H.rng(seed), o = [...Array(N).keys()].filter((i) => i !== memI); for (let i = o.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } if (memI >= 0) o.push(memI); return o; };
    const CYC = N * STEP + FOUND + FADE, START = 1.2;

    /* links: one segment per hop, plus a line into the memory every third page (learning) */
    const MAXL = N * 2 + 4, lp = new Float32Array(MAXL * 6), lc = new Float32Array(MAXL * 6);
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); lg.setAttribute('color', new THREE.BufferAttribute(lc, 3)); lg.setDrawRange(0, 0);
    const lm = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.LineSegments(lg, lm));
    const cA = new THREE.Color(ACC), cM = new THREE.Color(0x6cf2d2);
    const linksFor = (o) => { const L = []; for (let k = 1; k < o.length; k++) { L.push([o[k - 1], o[k], cA, k]); if (memI >= 0 && k % 3 === 0 && o[k] !== memI) L.push([o[k], memI, cM, k]); } return L; };

    /* the scout: a bright point with a trail */
    const scout = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xf2ecff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    scout.scale.setScalar(0.9); scene.add(scout);
    const NT = 36, tp = new Float32Array(NT * 3), tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(tp, 3));
    const tm = new THREE.PointsMaterial({ size: 0.16, map: glow, color: ACC, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Points(tg, tm));
    const trail = []; let trailInit = false;

    const foundTag = { el: ctx.tag('<b>Found today: ' + H.int(found) + ' new things</b>', '#d7c6ff', ''), p: new THREE.Vector3(0, 0, 3), hide: true };
    tags.push(foundTag);
    const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _m = new THREE.Vector3(), _q = new THREE.Vector3();
    let cycSeen = -1, cur = null, links = null, nLinksShown = -1;

    return {
      scene, camera, target: new THREE.Vector3(0, -0.7, 0), tags,
      fit: (a) => (a < 0.7 ? 1.6 : a < 1.1 ? 1.15 : 0.9),
      shift: (a) => (a < 0.8 ? 0.16 : 0),
      update(t, dt, cam) {
        if (dust) { dust.material.opacity = H.smooth(0, 1.5, t) * 0.8; dust.rotation.y = t * 0.01; }
        for (const p of P) p.mesh.quaternion.copy(cam.quaternion);                    // every page faces you
        let tt = ctx.still ? START + N * STEP + 1.5 : t;                               // a still frame shows the finished round
        const cyc = tt < START ? 0 : Math.floor((tt - START) / CYC), lt = tt < START ? -1 : (tt - START) % CYC;
        if (cyc !== cycSeen) { cycSeen = cyc; cur = order(77 + cyc * 13); links = linksFor(cur); nLinksShown = -1; }
        const hop = lt < 0 ? -1 : Math.min(N - 1, Math.floor(lt / STEP)), inHop = lt < 0 ? 0 : lt - hop * STEP;
        const reading = lt >= 0 && lt < N * STEP, foundPh = lt >= N * STEP && lt < N * STEP + FOUND, fade = lt >= N * STEP + FOUND;
        const fk = fade ? 1 - H.smooth(0, FADE, lt - N * STEP - FOUND) : 1;
        /* pages: appear, then lit once read */
        P.forEach((p, i) => {
          const k = cur.indexOf(i), readAt = k * STEP + HOP + READ * 0.5;
          const lit = lt < 0 ? 0 : (lt >= readAt || foundPh || fade) ? 1 : 0;
          p.lit += (lit - p.lit) * Math.min(1, (dt || 0.016) * (lit ? 6 : 2));
          const on = H.smooth(0.1 + i * 0.05, 0.9 + i * 0.05, t);
          const b = (0.32 + 0.68 * p.lit) * (fade ? H.lerp(0.32, 1, fk) : 1);
          p.m.color.setScalar(b); p.m.opacity = on;
          const pulse = foundPh ? 0.5 + 0.5 * Math.sin(t * 3 + i) : 0;
          p.edge.material.opacity = on * (0.15 + 0.75 * p.lit * (fade ? fk : 1) + 0.2 * pulse);
          p.halo.material.opacity = on * p.lit * (fade ? fk : 1) * (0.1 + 0.12 * pulse);
          const isReading = reading && cur[hop] === i && inHop > HOP;
          const sk = isReading ? (inHop - HOP) / READ : -1;
          p.scan.material.opacity = sk >= 0 ? Math.sin(sk * Math.PI) : 0;
          p.scan.position.y = CH / 2 - Math.max(0, sk) * CH;
        });
        /* the scout's position: from the last page to the next along a lifted arc, then a small drift while reading */
        if (lt >= 0 && cur) {
          const to = P[cur[hop]].mesh.position, from = hop > 0 ? P[cur[hop - 1]].mesh.position : _q.set(0, 8, 2);
          if (reading) {
            if (inHop < HOP) {
              const k = H.ease(inHop / HOP); _m.copy(from).add(to).multiplyScalar(0.5); _m.z += 2.2; _m.y += 0.6;
              _a.copy(from).lerp(_m, k); _b.copy(_m).lerp(to, k); scout.position.copy(_a.lerp(_b, k));
            } else { const sk = (inHop - HOP) / READ; scout.position.set(to.x + Math.sin(sk * 6.28) * CW * 0.35, to.y + CH / 2 - sk * CH, to.z + 0.25); }
          } else { scout.position.lerp(_q.set(0, 0, 3), Math.min(1, (dt || 0.016) * 2)); }
          scout.material.opacity = H.smooth(START, START + 0.4, tt) * (foundPh ? 1 : fade ? fk : 1);
          scout.scale.setScalar(foundPh ? 1.2 + 0.3 * Math.sin(t * 4) : 0.9);
        }
        /* trail */
        if (!trailInit) { for (let i = 0; i < NT; i++) trail.push(scout.position.clone()); trailInit = true; }
        trail.pop(); trail.unshift(scout.position.clone());
        for (let i = 0; i < NT; i++) { tp[3 * i] = trail[i].x; tp[3 * i + 1] = trail[i].y; tp[3 * i + 2] = trail[i].z; }
        tg.attributes.position.needsUpdate = true; tm.opacity = scout.material.opacity * 0.55;
        /* links drawn so far */
        if (links) {
          const doneK = lt < 0 ? -1 : (foundPh || fade) ? N : hop - (inHop < HOP ? 1 : 0);
          const L = links.filter((l) => l[3] <= doneK);
          if (L.length !== nLinksShown) {
            nLinksShown = L.length;
            L.forEach((l, j) => { const a = P[l[0]].mesh.position, b = P[l[1]].mesh.position; lp.set([a.x, a.y, a.z, b.x, b.y, b.z], j * 6); lc.set([l[2].r, l[2].g, l[2].b, l[2].r, l[2].g, l[2].b], j * 6); });
            lg.attributes.position.needsUpdate = true; lg.attributes.color.needsUpdate = true; lg.setDrawRange(0, L.length * 2);
            put('links', String(L.length)); put('linksK', L.length === 1 ? 'Link found' : 'Links found');
          }
          lm.opacity = 0.8 * (fade ? fk : 1) * (foundPh ? 0.75 + 0.25 * Math.sin(t * 3) : 1);
        }
        foundTag.hide = !(foundPh || (fade && fk > 0.5));
        foundTag.p.copy(scout.position).add(_q.set(0, 0.7, 0));
      },
    };
  },
};
boot(hub);
