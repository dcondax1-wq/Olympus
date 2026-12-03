// NQ JOURNAL v7 "TIME TUNNEL" (DASH v7 OLYMPUS 3000, lane journal, 2026-12-03). The trades as glowing gates along a curved tunnel you fly
// through: the newest at the mouth, older deeper in. A gate's colour = the result (mint win, red loss, gold breakeven) and its size = the
// trade's $; months are gold markers on the walls; a day no source covers is a grey hatched ring ("no record"). Drag (or the timeline slider)
// flies the camera; the HUD names the gate ahead; tap a gate (or the HUD) -> the holo card -> the 3D replay the journal already has.
// 3D ONLY through the page's ONE engine (NQX.gl.view; never our own WebGL context). No engine / 3D off / reduced motion = a drawn 2D
// tunnel poster (still tappable through the HUD + slider), never blank. Loaded lazily by x-journal.js after first paint. Text through
// textContent only. Every number is the trade's own (from the journal's rows); nothing decorative looks like data.
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const SPACE = 1.9;                     // world units between two gates
const STAND = 5.4;                     // the camera stands this far in front of the gate it shows (the whole ring + its label in view)
const pathX = (z) => Math.sin(z * 0.075) * 0.9, pathY = (z) => Math.cos(z * 0.055) * 0.45 - 0.1;

/**
 * mount(host, o) -> {set(trades, gap), focus(i), open(i), state(), remove()}
 * o = { fmt: {money, rtxt, day, time, rule, dur}, onReplay(id), onOpen(id) }
 */
export function mountTunnel(host, o) {
  const F = o.fmt;
  const wrap = h('section', 'xjt'); wrap.setAttribute('aria-label', 'Time tunnel: your trades as gates, newest first');
  const stage = h('div', 'xjt-stage'); const view = h('div', 'xjt-view'); stage.appendChild(view);
  const poster = h('canvas', 'xjt-poster'); poster.setAttribute('aria-hidden', 'true'); stage.appendChild(poster);
  // HUD: the gate ahead (tap = its holo card); corner brackets; the depth meter
  const hud = h('button', 'xjt-hud'); hud.type = 'button';
  const hudK = h('small', 'xjt-k', 'GATE'); const hudV = h('b', 'xjt-v', '—'); const hudS = h('span', 'xjt-s', '');
  hud.appendChild(hudK); hud.appendChild(hudV); hud.appendChild(hudS); stage.appendChild(hud);
  for (const c of ['tl', 'tr', 'bl', 'br']) stage.appendChild(h('i', `xjt-br ${c}`));
  const tag = h('span', 'xjt-tag', 'TIME TUNNEL'); stage.appendChild(tag);
  const card = h('div', 'xjt-card'); card.hidden = true; card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', 'Trade');
  stage.appendChild(card);
  wrap.appendChild(stage);
  try { const D = window.NQX && window.NQX.design; if (D && D.holo) D.holo(stage, { z: 2 }); } catch (_) { /* v6 look */ }
  const ctl = h('div', 'xjt-ctl');
  const older = h('button', 'xjt-btn', 'Newer'); older.type = 'button';
  const slider = h('input', 'xjt-slider'); slider.type = 'range'; slider.min = '0'; slider.max = '0'; slider.step = '0.01'; slider.value = '0'; slider.setAttribute('aria-label', 'Fly through time: newest to oldest');
  const newer = h('button', 'xjt-btn', 'Older'); newer.type = 'button';
  ctl.appendChild(older); ctl.appendChild(slider); ctl.appendChild(newer); wrap.appendChild(ctl);
  host.appendChild(wrap);

  const S = { T: [], gap: null, z: 0, goal: 0, focus: -1, v: null, live: false, rebuild: null, frames: 0, card: -1 };
  const zOf = (i) => -(i + 1) * SPACE;                 // gate i (0 = newest) sits at z = -(i+1) * SPACE; the camera flies toward -z
  const camAt = (i) => zOf(i) + STAND;
  const nearest = () => { if (!S.T.length) return -1; return Math.max(0, Math.min(S.T.length - 1, Math.round((STAND - S.z) / SPACE - 1))); };
  const maxP = () => Math.max(0, S.T.length - 1);

  // ------------------------------------------------------------------ the HUD + the holo card
  function drawHud() {
    const i = nearest(), t = S.T[i];
    if (!t) { hudV.textContent = '—'; hudS.textContent = 'no trades'; hudV.className = 'xjt-v'; return; }
    if (i === S.focus) return; S.focus = i;
    hudK.textContent = `GATE ${i + 1}/${S.T.length} · ${F.day(t)}`;
    const hv = t.open ? 'OPEN' : F.money(t.usd); hudV.className = `xjt-v x-num ${F.tone(t.usd)}`;
    const D = window.NQX && window.NQX.design; if (D && D.decode) { try { D.decode(hudV, hv); } catch (_) { hudV.textContent = hv; } } else hudV.textContent = hv;
    hudS.textContent = `${t.open ? '' : F.rtxt(t.r) + ' · '}${t.acct} · ${t.bot}`;
    hud.setAttribute('aria-label', `Gate ${i + 1} of ${S.T.length}: ${F.day(t)}, ${t.acct}, ${t.open ? 'open' : F.money(t.usd)}. Open the card.`);
    if (!S.dragging) { const p = String(i); if (slider.value !== p && Math.abs(+slider.value - i) > 0.5) slider.value = p; }
  }
  function openCard(i) {
    const t = S.T[i]; if (!t) return;
    while (card.firstChild) card.removeChild(card.firstChild);
    card.className = `xjt-card ${t.res || ''}`;
    const top = h('div', 'xjt-ctop'); top.appendChild(h('small', 'xjt-k', `${F.day(t)} · ${F.time(t)} ET`));
    const x = h('button', 'xjt-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close the card'); x.addEventListener('click', (e) => { e.stopPropagation(); closeCard(); }); top.appendChild(x);
    card.appendChild(top);
    const big = h('div', 'xjt-big'); big.appendChild(h('b', `xjt-usd ${F.tone(t.usd)}`, t.open ? 'OPEN' : F.money(t.usd))); if (!t.open) big.appendChild(h('span', 'xjt-r', F.rtxt(t.r))); card.appendChild(big);
    card.appendChild(h('p', 'xjt-who', `${t.acct} · ${t.bot === 'ATLAS' ? `ATLAS${t.member ? ' ' + t.member : ''}` : 'LIT'} · ${t.side}`));
    const g = h('dl', 'xjt-grid');
    const kv = (k, v) => { const d = h('div'); d.appendChild(h('dt', '', k)); d.appendChild(h('dd', '', v)); g.appendChild(d); };
    kv('RULE', t.open ? '—' : F.rule(t)); kv('IN TRADE', t.open ? '—' : F.dur(t));
    card.appendChild(g);
    // what the bot saw at the fill (model state, sweep, VIX band, R): real fields only, — when missing, the source's age under it
    if (F.saw) { const sw = h('dl', 'xjt-saw'); sw.setAttribute('aria-label', 'What the bot saw');
      F.saw(t).forEach((r, k) => { const d = h('div', r.tone || ''); d.style.setProperty('--i', String(k)); d.appendChild(h('dt', '', r.k)); d.appendChild(h('dd', '', r.v + (r.est ? '  ≈' : ''))); sw.appendChild(d); });
      card.appendChild(sw); if (F.age) card.appendChild(h('small', 'xjt-age', F.age(t))); }
    else kv('WHY', F.why(t));
    const go = h('button', 'xjt-go', '3D replay'); go.type = 'button'; go.addEventListener('click', (e) => { e.stopPropagation(); closeCard(); o.onReplay(t.id); });
    card.appendChild(go);
    card.hidden = false; S.card = i; x.focus();
    if (o.onOpen) o.onOpen(t.id);
  }
  function closeCard() { card.hidden = true; S.card = -1; }
  hud.addEventListener('click', () => { const i = nearest(); if (i >= 0) openCard(i); });

  // ------------------------------------------------------------------ flying: drag, slider, buttons, keys
  const fly = (p) => { S.goal = camAt(Math.max(0, Math.min(maxP(), p))); kick(); };
  slider.addEventListener('input', () => { S.dragging = true; fly(+slider.value); S.dragging = false; });
  older.addEventListener('click', () => fly(nearest() - 1));
  newer.addEventListener('click', () => fly(nearest() + 1));
  let drag = null;
  stage.addEventListener('pointerdown', (e) => { if (e.target.closest('.xjt-card, .xjt-hud')) return; drag = { x: e.clientX, y: e.clientY, z: S.goal, moved: false }; });
  stage.addEventListener('pointermove', (e) => {
    if (!drag) return; const d = (e.clientY - drag.y) + (drag.x - e.clientX) * 0.6;   // drag up or left = deeper (older)
    if (Math.abs(d) > 6) drag.moved = true;
    S.goal = Math.min(camAt(0), Math.max(camAt(maxP()), drag.z + d * 0.02)); kick();
  });
  const up = (e) => { if (!drag) return; const was = drag; drag = null; if (!was.moved && e && e.type === 'pointerup') tapAt(e); };
  stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', () => { drag = null; }); stage.addEventListener('pointerleave', () => { drag = null; });
  stage.addEventListener('wheel', (e) => { if (!S.T.length) return; e.preventDefault(); S.goal = Math.min(camAt(0), Math.max(camAt(maxP()), S.goal - e.deltaY * 0.004)); kick(); }, { passive: false });
  wrap.addEventListener('keydown', (e) => { if (e.key === 'Escape' && S.card >= 0) closeCard(); });
  /** a tap on the stage: the gate under the finger (3D: raycast; poster: the HUD gate) */
  function tapAt(e) {
    if (S.pick) { const i = S.pick(e); if (i >= 0) { openCard(i); return; } }
    if (!S.live) { const i = nearest(); if (i >= 0) openCard(i); }
  }
  // the camera glides to the goal (3D: in the engine's frame; poster: one rAF loop that stops when there)
  let raf = 0;
  // the camera glides in OUR loop (the HUD + slider never wait on the engine); the engine only draws the frame while it moves
  function kick() { if (S.live && S.v && S.v.invalidate) S.v.invalidate(700); if (!raf) raf = requestAnimationFrame(posterLoop); }
  function step(dt) { const d = S.goal - S.z; S.z = Math.abs(d) < 0.002 || REDUCE ? S.goal : S.z + d * Math.min(1, (dt || 0.016) * 7); drawHud(); }
  let lastT = 0;
  function posterLoop(now) { raf = 0; const dt = lastT ? Math.min(0.05, ((now || 0) - lastT) / 1000) : 0.016; lastT = now || 0; step(dt || 0.016);
    if (S.live) { if (S.v && S.v.invalidate) S.v.invalidate(200); } else drawPoster();
    if (Math.abs(S.goal - S.z) > 0.002) raf = requestAnimationFrame(posterLoop); else lastT = 0; }

  // ------------------------------------------------------------------ the 2D poster (3D off): a perspective tunnel of the same gates
  function drawPoster() {
    const dpr = Math.min(2, window.devicePixelRatio || 1), W = Math.max(200, poster.clientWidth || 360), H = Math.max(200, poster.clientHeight || 420);
    if (poster.width !== Math.round(W * dpr)) { poster.width = Math.round(W * dpr); poster.height = Math.round(H * dpr); }
    const g = poster.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const bg = g.createRadialGradient(W / 2, H * 0.45, 10, W / 2, H * 0.45, W); bg.addColorStop(0, '#1a0f2e'); bg.addColorStop(1, '#000'); g.fillStyle = bg; g.fillRect(0, 0, W, H);
    const f = W * 0.9, cx = W / 2, cy = H * 0.46;
    const proj = (x, y, z) => { const dz = S.z - z; if (dz <= 0.15) return null; return { x: cx + (x - pathX(S.z)) * f / dz, y: cy - (y - pathY(S.z)) * f / dz, s: f / dz }; };
    // the tunnel walls: faint violet rings every half unit
    g.lineWidth = 1;
    for (let z = Math.floor(S.z * 2) / 2 - 0.5; z > S.z - 30; z -= 0.75) { const p = proj(pathX(z), pathY(z), z); if (!p) continue; const a = Math.max(0, 0.22 - (S.z - z) * 0.007); g.strokeStyle = `rgba(157,89,238,${a})`; g.beginPath(); g.arc(p.x, p.y, 2.3 * p.s, 0, Math.PI * 2); g.stroke(); }
    // the gates, far to near
    const mx = Math.max(1, ...S.T.map((t) => Math.abs(t.usd || 0)));
    for (let i = S.T.length - 1; i >= 0; i--) {
      const t = S.T[i], z = zOf(i), p = proj(pathX(z), pathY(z), z); if (!p) continue;
      const r = (0.35 + 0.95 * Math.sqrt(Math.abs(t.usd || 0) / mx)) * p.s, fade = Math.max(0.12, 1 - (S.z - z) / 26);
      const col = t.res === 'win' ? '119,219,137' : t.res === 'loss' ? '255,90,110' : '241,193,75';
      g.save(); g.shadowColor = `rgba(${col},${fade})`; g.shadowBlur = 18; g.strokeStyle = `rgba(${col},${fade})`; g.lineWidth = Math.max(1.2, 0.05 * p.s); g.beginPath(); g.arc(p.x, p.y, r, 0, Math.PI * 2); g.stroke(); g.restore();
    }
    S.frames++;
  }

  // ------------------------------------------------------------------ the 3D tunnel (x-gl)
  function mount3d() {
    const G = window.NQX && window.NQX.gl;
    if (!G || typeof G.view !== 'function' || REDUCE) { S.live = false; stage.classList.add('is-poster'); drawPoster(); return; }
    try {
      S.v = G.view(view, (c) => {
        const T = c.THREE, Cc = c.C, root = new T.Group(); c.scene.add(root);
        let gates = new T.Group(); root.add(gates);
        // the walls: rings of light + streaks that rush past (ambient decoration, not data)
        const wallGeo = new T.TorusGeometry(2.3, 0.006, 6, 72), wallMat = new T.MeshBasicMaterial({ color: Cc.violet, transparent: true, opacity: 0.35, blending: T.AdditiveBlending, depthWrite: false });
        const walls = new T.InstancedMesh(wallGeo, wallMat, 60); walls.frustumCulled = false; root.add(walls);
        const streakN = 260, sp = new Float32Array(streakN * 3), seed = (k) => { const a = Math.random() * Math.PI * 2, r = 2.0 + Math.random() * 0.4; sp[k * 3] = Math.cos(a) * r; sp[k * 3 + 1] = Math.sin(a) * r; sp[k * 3 + 2] = -Math.random() * 40; };
        for (let k = 0; k < streakN; k++) seed(k);
        // v8: light trails: each streak is a line whose tail stretches with the flying speed (short sparks at rest, warp lines in flight)
        const lp = new Float32Array(streakN * 6), sg = new T.BufferGeometry(); sg.setAttribute('position', new T.BufferAttribute(lp, 3));
        const smat = new T.LineBasicMaterial({ color: Cc.lav || Cc.violet, transparent: true, opacity: 0.55, blending: T.AdditiveBlending, depthWrite: false });
        const streaks = new T.LineSegments(sg, smat); streaks.frustumCulled = false; root.add(streaks);
        let vel = 0, lastZ = S.z, arrived = -1, pulse = null;
        let shell = null;   // v7: a holographic glass cylinder (fresnel rim, iridescence, scan lines) around the flight
        if (c.h.holoMesh) { try { shell = c.h.holoMesh(new T.CylinderGeometry(2.45, 2.45, 46, 40, 1, true), { color: Cc.violet, opacity: 0.32 }); shell.rotation.x = Math.PI / 2; shell.frustumCulled = false; root.add(shell); wallMat.opacity = 0.18; } catch (_) { shell = null; } }
        const m4 = new T.Matrix4(), q = new T.Quaternion(), one = new T.Vector3(1, 1, 1);
        const placeWalls = () => { const z0 = Math.ceil(S.z / 0.75) * 0.75; for (let k = 0; k < 60; k++) { const z = z0 - k * 0.75; m4.compose(new T.Vector3(pathX(z), pathY(z), z), q, one); walls.setMatrixAt(k, m4); } walls.instanceMatrix.needsUpdate = true; };
        // the gates (data): one torus per trade, size = $, colour = result; a label sprite with the $ and the day; month markers
        const pickables = [], labels = [], want = [], made = new Set(); S.labs = labels;
        const makeLabels = (w) => {
          const lab = c.h.textSprite(`${w.t.open ? 'OPEN' : F.money(w.t.usd)}`, { height: 0.16, color: w.col }); lab.position.set(w.x, w.y + w.r + 0.36, w.z); gates.add(lab); labels.push({ s: lab, z: w.z, a: 1 });
          const sub = c.h.textSprite(`${F.day(w.t)} · ${w.t.acct}`, { height: 0.09, color: 'white' }); sub.position.set(w.x, w.y + w.r + 0.17, w.z); gates.add(sub); labels.push({ s: sub, z: w.z, a: 0.75 });
          lab.frustumCulled = false; sub.frustumCulled = false;
        };   // one gate's label at a time (the shown one): no ghosted or stacked text
        S.rebuild = () => {
          root.remove(gates); gates.traverse((x) => { if (x.geometry) x.geometry.dispose(); if (x.material) { if (x.material.map) x.material.map.dispose(); x.material.dispose(); } });
          gates = new T.Group(); root.add(gates); pickables.length = 0; labels.length = 0; made.clear();
          const mx = Math.max(1, ...S.T.map((t) => Math.abs(t.usd || 0)));
          let lastM = ''; want.length = 0;
          S.T.forEach((t, i) => {
            const z = zOf(i), x = pathX(z), y = pathY(z), r = 0.35 + 0.95 * Math.sqrt(Math.abs(t.usd || 0) / mx);
            const col = t.res === 'win' ? Cc.mint : t.res === 'loss' ? Cc.red : Cc.gold;
            let ring = null;
            if (c.h.energyRing) { try { ring = c.h.energyRing({ radius: r, tube: 0.009 + 0.006 * (r / 1.3), color: col, value: 1, dashes: 24, speed: 0.4 }); } catch (_) { ring = null; } }   // v7: a full energy ring (value 1 = a whole gate, not a %)
            if (!ring) ring = new T.Mesh(new T.TorusGeometry(r, 0.035 + 0.03 * (r / 1.3), 10, 64), c.h.glowMat ? c.h.glowMat(col, { intensity: 1.6 }) : new T.MeshBasicMaterial({ color: col }));
            ring.position.set(x, y, z); ring.userData.i = i; ring.traverse((o) => { o.userData.i = i; o.frustumCulled = false; }); gates.add(ring); pickables.push(ring);
            const core = c.h.glowSprite(col, r * 0.9); core.position.set(x, y, z - 0.02); core.material.opacity = 0.35; gates.add(core);
            want.push({ i, x, y, z, r, col, t });   // its labels are made lazily, near the camera, 2 a frame (no long task)
            const m = (t.month || '');
            if (m !== lastM) { lastM = m; const mk = c.h.textSprite(F.month(t), { height: 0.2, color: 'gold' }); mk.position.set(x + 1.65, y + 1.25, z + 0.9); gates.add(mk); }
          });
          if (S.gap) {   // a day no source covers: a grey hatched ring between its neighbours (said, never hidden)
            const k = S.T.findIndex((t) => t.etDay < S.gap.from); const i = k < 0 ? S.T.length : k, z = zOf(i) + SPACE / 2;
            const gr = new T.Mesh(new T.TorusGeometry(1.1, 0.02, 6, 48), new T.MeshBasicMaterial({ color: 0x9a95a8, transparent: true, opacity: 0.5 })); gr.position.set(pathX(z), pathY(z), z); gates.add(gr);
            const gl = c.h.textSprite(S.gap.text, { height: 0.11, color: 'white' }); gl.position.set(pathX(z), pathY(z) - 1.3, z); gl.material.opacity = 0.7; gates.add(gl);
          }
          for (const x of gates.children) x.frustumCulled = false;
          c.invalidate(800);
        };
        S.rebuild();
        // a tap: raycast the gates under the finger
        const ray = new T.Raycaster(), ndc = new T.Vector2();
        S.pick = (e) => { const b = view.getBoundingClientRect(); ndc.set(((e.clientX - b.left) / b.width) * 2 - 1, -((e.clientY - b.top) / b.height) * 2 + 1); ray.setFromCamera(ndc, c.camera);
          const hit = ray.intersectObjects(pickables, true)[0]; return hit && hit.object.userData.i != null ? hit.object.userData.i : -1; };
        let t0 = 0;
        return {
          update(dt) {
            t0 += dt || 0.016;
            const look = S.z - 3;
            c.camera.position.set(pathX(S.z), pathY(S.z), S.z); c.camera.lookAt(pathX(look), pathY(look), look);
            placeWalls();
            if (shell) shell.position.set(pathX(S.z - 18), pathY(S.z - 18), S.z - 18);
            const ddt = Math.max(0.008, dt || 0.016); vel += (Math.min(40, Math.abs(S.z - lastZ) / ddt) - vel) * Math.min(1, ddt * 10); lastZ = S.z;
            const len = 0.12 + vel * 0.09;
            for (let k = 0; k < streakN; k++) { sp[k * 3 + 2] += ddt * (6 + vel); if (sp[k * 3 + 2] > S.z + 1 || sp[k * 3 + 2] < S.z - 40) { seed(k); sp[k * 3 + 2] = S.z - 20 - Math.random() * 20; }
              lp[k * 6] = lp[k * 6 + 3] = sp[k * 3]; lp[k * 6 + 1] = lp[k * 6 + 4] = sp[k * 3 + 1]; lp[k * 6 + 2] = sp[k * 3 + 2]; lp[k * 6 + 5] = sp[k * 3 + 2] - len; }
            sg.attributes.position.needsUpdate = true; streaks.position.set(pathX(S.z), pathY(S.z), 0); smat.opacity = Math.min(0.9, 0.45 + vel * 0.05);
            if (vel > 0.05) c.invalidate(120);   // let the trails settle after a flight
            // v8: arriving at a gate: a burst of its colour + a springy ring pulse (meaning: you are AT this trade now)
            const at = nearest();
            if (Math.abs(S.goal - S.z) < 0.01 && at >= 0 && at !== arrived) { arrived = at; const g = pickables[at];
              if (g && !REDUCE) { const w = want[at]; if (w) c.h.burst(gates, { at: [w.x, w.y + w.r, w.z], color: w.col, count: 36, speed: 1.1, size: 0.08 }); pulse = { g, t: 0 }; c.invalidate(950); } }
            if (Math.abs(S.goal - S.z) > 0.3) arrived = -1;
            if (pulse) { pulse.t += ddt; const k = pulse.t; const sc = 1 + 0.16 * Math.exp(-k * 5) * Math.sin(k * 18); pulse.g.scale.setScalar(sc); if (k > 0.9) { pulse.g.scale.setScalar(1); pulse = null; } }
            for (const g of pickables) g.rotation.z = t0 * 0.25 + g.userData.i;
            let mk = 0; const f0 = nearest();
            for (const w of want) { if (mk >= 2) break; if (!made.has(w.i) && Math.abs(w.i - f0) <= 3) { made.add(w.i); makeLabels(w); mk++; } }
            if (mk) c.invalidate(120);                                     // more labels to make next frame
            if (Math.abs(S.goal - S.z) > 0.002 || drag) c.invalidate(250);   // a STILL view: it draws only while flying (scrolling the page costs nothing)
            for (const L of labels) { const d = S.z - L.z; const v = Math.max(0, Math.min(1, 1.6 - Math.abs(d - STAND) / (SPACE * 0.42))); L.s.material.opacity = L.a * v; L.s.visible = v > 0.02; }   // one label: the gate shown; its neighbours cross-fade only mid-flight
            S.frames++;
          },
          dispose() {},
          still: true,
        };
      }, { host: stage, still: true, poster: () => { S.live = false; stage.classList.add('is-poster'); drawPoster(); return () => { S.live = true; stage.classList.remove('is-poster'); }; } });   // undo = the 3D took over
      S.live = true;
      // our own watchdog: no 3D frame after 4.5 s -> the drawn tunnel (never a blank or frozen stage)
      setTimeout(() => { if (S.live && S.v && !((S.v.frames > 0 || view.classList.contains('nqgl-drawn')))) { S.live = false; stage.classList.add('is-poster'); drawPoster(); } }, 4500);
      // ... and back to 3D the moment the engine's first frame lands (its warm-up can take longer on a slow phone)
      let tries = 0; const back = setInterval(() => { tries++; if (!S.v || tries > 40) { clearInterval(back); return; }
        if (!S.live && (S.v.frames > 0 || view.classList.contains('nqgl-drawn')) && S.v.quality !== 'off') { S.live = true; stage.classList.remove('is-poster'); if (S.v.invalidate) S.v.invalidate(600); clearInterval(back); }
        else if (S.live && (S.v.frames > 0 || view.classList.contains('nqgl-drawn'))) clearInterval(back);
        else if (S.v.invalidate) S.v.invalidate(400); }, 500);   // a still view: keep asking for its first frame through the engine's warm-up
    } catch (_) { S.live = false; stage.classList.add('is-poster'); drawPoster(); }
  }

  function set(trades, gap) {
    S.T = (trades || []).slice(); S.gap = gap || null; S.focus = -1;
    slider.max = String(maxP()); slider.value = '0'; S.z = S.goal = camAt(0);
    slider.disabled = S.T.length < 2;
    if (S.rebuild) S.rebuild(); else if (!S.live) drawPoster();
    drawHud(); if (S.v && S.v.invalidate) S.v.invalidate(800);
  }
  mount3d();
  try { new ResizeObserver(() => { if (!S.live) drawPoster(); }).observe(stage); } catch (_) { /* old browser */ }
  return {
    set, focus: (i) => fly(i), open: openCard, close: closeCard,
    state: () => ({ z: S.z, goal: S.goal, focus: nearest(), n: S.T.length, live: S.live, frames: S.frames, card: S.card, labels: (S.labs || []).filter((L) => L.s.visible && L.s.material.opacity > 0.5).length, view: S.v ? { frames: S.v.frames, quality: S.v.quality } : null }),
    remove() { try { if (S.v) S.v.remove(); } catch (_) { /* gone */ } cancelAnimationFrame(raf); if (wrap.parentNode) wrap.parentNode.removeChild(wrap); },
  };
}
