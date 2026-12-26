/* MONEY VAULT 3D (night-dash3dA 2026-12-07, owner: "tons of stuff 3D, every dashboard"). The Money pages' accounts as a 3D vault:
 * a slowly turning vault door behind, one glass tower per account rising to its goal (eval: the way to pass; funded: the payout checks met),
 * a ring at each tower's foot = drawdown room left (mint -> gold -> red), a gold ring on top = payout progress, and gold coins spiralling
 * up when a payout is near. Tap a tower: it lifts and the line under the scene says its numbers. Drag / tilt: the vault leans.
 * Data (never invented, never a 2nd feed read): business/mffu.html -> mffu.js's MFFU_PAGE.last (event 'mffu:load'); business/index.html ->
 * dashkit.js's cockpit model (MONEY_DASH.last, event 'money:accounts'). No accounts = an empty vault and one plain line; a missing number = '-'.
 * olympus/stage3d.js rules: lazy, LITE / 3D Off / no WebGL = 2D bars (same numbers), reduced motion = one still frame, low FPS steps down.
 * window.MONEY_VAULT3D = { state(), model(), fromCenter(r), fromWidget(m) } (tests; the two adapters are pure). */
(function () {
  'use strict';
  var D = document, W = window, K = W.OLY_STAGE3D;
  var host = D.getElementById('vault3d');
  if (!host || W.MONEY_VAULT3D) return;
  var stage = host.querySelector('.mv3d-stage'), cap = host.querySelector('.mv3d-cap');
  var usd = K ? K.usd : function (v) { return typeof v === 'number' ? '$' + Math.round(v) : '-'; };
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function clamp(v) { return Math.max(0, Math.min(1, v)); }

  // ---------------------------------------------------------------- the two pure adapters -> [{ name, bal, funded, frac, roomFrac, payFrac, near, goal }]
  function fromCenter(r) {
    var A = r && Array.isArray(r.accounts) ? r.accounts : [];
    return A.filter(function (a) { return a && a.chip && a.chip.cls !== 'plan'; }).slice(0, 6).map(function (a) {
      var m = a.money || {}, room = num(m.room), mll = num(m.mll), out = { name: String(a.name || 'Account'), bal: num(m.balance), funded: !!a.funded,
        frac: null, roomFrac: room !== null && mll ? clamp(room / mll) : null, payFrac: null, near: false, goal: '' };
      if (a.funded && a.payout && Array.isArray(a.payout.checks) && a.payout.checks.length) {
        var ok = a.payout.checks.filter(function (c) { return c && c.state === 'ok'; }).length, n = a.payout.checks.length;
        out.payFrac = ok / n; out.frac = out.payFrac; out.goal = ok + ' of ' + n + ' payout checks met';
        out.near = ok >= n - 1 || (num(a.payout.request_today) || 0) > 0;
      } else if (a.target && num(a.target.progress) !== null) {
        out.frac = clamp(a.target.progress); out.goal = num(a.target.left) !== null ? usd(a.target.left) + ' to pass' : '';
      }
      return out;
    });
  }
  function fromWidget(m) {
    var A = m && Array.isArray(m.accounts) ? m.accounts : [];
    return A.slice(0, 6).map(function (a) {
      var tg = num(a.to_go), out = { name: String(a.name || 'Account'), bal: num(a.balance), funded: !!a.funded, frac: num(a.progress) !== null ? clamp(a.progress) : null,
        roomFrac: num(a.room_frac) !== null ? clamp(a.room_frac) : null, payFrac: null, near: false, goal: tg !== null ? usd(tg) + ' ' + (a.to_label || '') : '' };
      if (a.funded && tg !== null) out.near = tg <= 250;   // the coach's $ still needed before a payout ask: within $250 = near
      return out;
    });
  }

  var M = { list: [], src: '' }, H = null, FB = null;
  function summary() {
    if (!M.list.length) return 'No account numbers yet: nothing to stack in the vault.';
    return M.list.map(function (a) { return a.name + ' ' + (a.bal !== null ? usd(a.bal) : '-') + (a.goal ? ', ' + a.goal : '') + (a.near ? ', payout near' : ''); }).join('; ');
  }
  function setModel(list, src) {
    M.list = list; M.src = src;
    host.hidden = false;
    stage.setAttribute('aria-label', 'The vault: ' + summary());
    if (!list.length) cap.textContent = 'No account numbers yet: the PC has not posted, nothing is made up.';
    else if (!cap.getAttribute('data-pick')) cap.textContent = 'Left to right: ' + list.map(function (a) { return a.name; }).join(', ') + '. Tap a tower. Height = the way to ' + (list.some(function (a) { return !a.funded; }) ? 'pass' : 'payout') + ', foot ring = drawdown room left, top ring = payout checks.';
    if (H) H.data(list); if (FB) FB(list);
  }
  function capFor(a) {
    cap.setAttribute('data-pick', '1');
    cap.textContent = a.name + ' · ' + (a.bal !== null ? usd(a.bal) : '-') + (a.goal ? ' · ' + a.goal : '') + (a.roomFrac !== null ? ' · drawdown room ' + Math.round(a.roomFrac * 100) + '% left' : '') + (a.near ? ' · payout near' : '');
  }

  // ---------------------------------------------------------------- 2D (LITE / 3D Off / no WebGL): the same numbers as plain bars
  function fallback() {
    var box = D.createElement('div'); box.className = 'mv3d-flat'; stage.appendChild(box);
    FB = function (list) {
      while (box.firstChild) box.removeChild(box.firstChild);
      list.forEach(function (a) {
        var c = D.createElement('button'); c.type = 'button'; c.className = 'mv3d-bar' + (a.funded ? ' f' : '') + (a.near ? ' near' : '');
        var i = D.createElement('i'); i.style.height = Math.round(8 + 82 * (a.frac === null ? 0 : a.frac)) + '%'; c.appendChild(i);
        var b = D.createElement('b'); b.textContent = a.bal !== null ? usd(a.bal) : '-'; c.appendChild(b);
        var s = D.createElement('small'); s.textContent = a.name; c.appendChild(s);
        c.addEventListener('click', function () { capFor(a); });
        box.appendChild(c);
      });
    };
    FB(M.list);
  }

  // ---------------------------------------------------------------- 3D
  function build(T, k) {
    var scene = new T.Scene(), cam = new T.PerspectiveCamera(42, 1, 0.1, 60);
    scene.fog = new T.FogExp2(0x07040c, 0.06);
    scene.add(new T.AmbientLight(0x5a4a7a, 0.8));
    var kl = new T.DirectionalLight(0xffffff, 1.1); kl.position.set(2, 4, 5); scene.add(kl);
    var gl = new T.PointLight(0x4baff1, 2, 12, 1.5); gl.position.set(0, 2.5, 1.5); scene.add(gl);
    var spr = K.glowSprite(T);
    // the vault door (never rebuilt): a gold rim, 8 spokes, a hub; it turns slowly
    var door = new T.Group(); door.position.set(0, 1.35, -2.6); scene.add(door);
    door.add(new T.Mesh(new T.TorusGeometry(1.9, 0.06, 12, 96), new T.MeshStandardMaterial({ color: 0x122a3a, emissive: 0x4baff1, emissiveIntensity: 0.45, metalness: 0.9, roughness: 0.3 })));
    door.add(new T.Mesh(new T.TorusGeometry(1.55, 0.02, 8, 96), new T.MeshBasicMaterial({ color: 0x9d59ee, transparent: true, opacity: 0.55, blending: T.AdditiveBlending })));
    for (var s = 0; s < 8; s++) { var sp = new T.Mesh(new T.BoxGeometry(0.035, 1.5, 0.035), new T.MeshStandardMaterial({ color: 0x2a1648, emissive: 0x9d59ee, emissiveIntensity: 0.4 })); sp.rotation.z = s * Math.PI / 8; door.add(sp); }
    door.add(new T.Mesh(new T.CylinderGeometry(0.32, 0.32, 0.12, 24).rotateX(Math.PI / 2), new T.MeshStandardMaterial({ color: 0x122a3a, emissive: 0x4baff1, emissiveIntensity: 0.5, metalness: 0.9, roughness: 0.25 })));
    var floor = new T.Mesh(new T.CircleGeometry(4.2, 64), new T.MeshBasicMaterial({ color: 0x1a0f2e, transparent: true, opacity: 0.85 })); floor.rotation.x = -Math.PI / 2; scene.add(floor);
    [1.2, 2.2, 3.2].forEach(function (r) { var m = new T.Mesh(new T.RingGeometry(r, r + 0.012, 96), new T.MeshBasicMaterial({ color: 0x9d59ee, transparent: true, opacity: 0.35, side: T.DoubleSide })); m.rotation.x = -Math.PI / 2; m.position.y = 0.002; scene.add(m); });
    var world = new T.Group(); scene.add(world);
    var lb = K.labels(T, stage), towers = [], coins = null, pick = -1, born = 0;
    var ray = new T.Raycaster(), pv = new T.Vector2();
    function roomCol(f) { return f === null ? 0x6b6478 : f < 0.35 ? 0xff5d6c : f < 0.6 ? 0x4baff1 : 0x77db89; }
    function dispose(o) { o.traverse(function (m) { if (m.geometry) m.geometry.dispose(); if (m.material && m.material.map !== spr) m.material.dispose(); }); }
    function setData(list) {
      towers.forEach(function (t) { world.remove(t.g); dispose(t.g); }); towers = []; lb.clear();
      if (coins) { world.remove(coins); dispose(coins); coins = null; }
      var n = list.length, nearAt = [];
      list.forEach(function (a, i) {
        var x = n < 2 ? 0 : -1.5 + 3 * i / (n - 1), z = 0.6 - Math.abs(x) * 0.25, full = 2.1, h = 0.08 + (full - 0.08) * (a.frac === null ? 0 : a.frac);
        var col = a.funded ? 0x77db89 : 0x9d59ee, g = new T.Group(); g.position.set(x, 0, z);
        var glass = new T.Mesh(new T.CylinderGeometry(0.2, 0.2, full, 32, 1, true), new T.MeshBasicMaterial({ color: 0xdacbf0, transparent: true, opacity: 0.07, side: T.DoubleSide, depthWrite: false }));
        glass.position.y = full / 2; g.add(glass);
        var fill = new T.Mesh(new T.CylinderGeometry(0.16, 0.16, 1, 32), new T.MeshStandardMaterial({ color: 0x1a0f2e, emissive: col, emissiveIntensity: 0.75, metalness: 0.3, roughness: 0.4, transparent: true, opacity: 0.92 }));
        fill.scale.y = 0.001; g.add(fill);
        var foot = new T.Mesh(new T.TorusGeometry(0.34, 0.03, 8, 64, Math.PI * 2 * (a.roomFrac === null ? 1 : Math.max(0.02, a.roomFrac))), new T.MeshBasicMaterial({ color: roomCol(a.roomFrac), transparent: true, opacity: a.roomFrac === null ? 0.25 : 0.9, blending: T.AdditiveBlending }));
        foot.rotation.x = -Math.PI / 2; foot.position.y = 0.02; g.add(foot);
        var crown = null;
        if (a.payFrac !== null) {
          var track = new T.Mesh(new T.TorusGeometry(0.28, 0.012, 6, 64), new T.MeshBasicMaterial({ color: 0x4baff1, transparent: true, opacity: 0.2 })); track.rotation.x = -Math.PI / 2; track.position.y = full + 0.05; g.add(track);
          crown = new T.Mesh(new T.TorusGeometry(0.28, 0.035, 8, 64, Math.PI * 2 * Math.max(0.02, a.payFrac)), new T.MeshBasicMaterial({ color: 0x4baff1, transparent: true, opacity: 0.95, blending: T.AdditiveBlending }));
          crown.rotation.x = -Math.PI / 2; crown.position.y = full + 0.05; g.add(crown);
        }
        var glow = new T.Sprite(new T.SpriteMaterial({ map: spr, color: a.near ? 0x4baff1 : col, transparent: true, blending: T.AdditiveBlending, depthWrite: false })); glow.scale.setScalar(0.7); g.add(glow);
        var hit = new T.Mesh(new T.CylinderGeometry(0.4, 0.4, full + 0.4, 8), new T.MeshBasicMaterial({ visible: false })); hit.position.y = full / 2; hit.userData.i = i; g.add(hit);
        world.add(g);
        var nm = lb.add('mv3d-nm'); nm.textContent = a.name.length > 18 ? a.name.slice(0, 17) + '…' : a.name;
        var bl = lb.add('mv3d-bl' + (a.near ? ' near' : '')); bl.textContent = a.bal !== null ? usd(a.bal) : '-';
        towers.push({ a: a, g: g, fill: fill, crown: crown, glow: glow, hit: hit, h: h, full: full, nm: nm, bl: bl, lift: 0 });
        if (a.near) nearAt.push(new T.Vector3(x, 0, z));
      });
      if (nearAt.length) {   // gold coins spiralling up around every tower whose payout is near
        var N = 36 * nearAt.length, pos = new Float32Array(N * 3), ph = new Float32Array(N);
        for (var c = 0; c < N; c++) { var o = nearAt[c % nearAt.length]; pos[c * 3] = o.x; pos[c * 3 + 1] = 0; pos[c * 3 + 2] = o.z; ph[c] = (c * 0.618) % 1; }
        var cg = new T.BufferGeometry(); cg.setAttribute('position', new T.BufferAttribute(pos, 3)); cg.setAttribute('ph', new T.BufferAttribute(ph, 1));
        coins = new T.Points(cg, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, map: { value: spr } },
          vertexShader: 'attribute float ph;uniform float t;varying float a;void main(){float u=fract(ph+t*.18);float an=ph*40.+t*2.;vec3 p=position+vec3(cos(an)*.45,u*2.6,sin(an)*.45);a=sin(u*3.1416);vec4 mv=modelViewMatrix*vec4(p,1.);gl_PointSize=(70./-mv.z);gl_Position=projectionMatrix*mv;}',
          fragmentShader: 'uniform sampler2D map;varying float a;void main(){vec4 c=texture2D(map,gl_PointCoord);gl_FragColor=vec4(vec3(0.30, 0.72, 1.00)*c.a*a,c.a*a);}' }));
        world.add(coins);
      }
      born = -1; pick = -1;
    }
    k.tap(function (x, y) {
      pv.set(x / (k.W || 1) * 2 - 1, -(y / (k.H || 1)) * 2 + 1); ray.setFromCamera(pv, cam);
      var hits = ray.intersectObjects(towers.map(function (t) { return t.hit; }));
      if (hits.length) { pick = hits[0].object.userData.i; capFor(towers[pick].a); } else pick = -1;
    });
    var tBorn = 0;
    return {
      scene: scene, camera: cam,
      data: setData,
      resize: function (w, h) { cam.aspect = w / h; cam.fov = w / h < 1.2 ? 50 : 40; cam.updateProjectionMatrix(); },
      busy: function () { return towers.some(function (t) { return Math.abs(t.lift - (towers.indexOf(t) === pick ? 1 : 0)) > 0.01; }); },
      frame: function (t, dt) {
        if (born === -1) { born = 0; tBorn = t; }
        var tt = t - tBorn;
        cam.position.set(Math.sin(k.tilt.x * 0.5) * 6.2, 2.4 - k.tilt.y * 0.6, Math.cos(k.tilt.x * 0.5) * 6.2); cam.lookAt(0, 1.0, 0);
        world.rotation.y = k.still ? 0 : Math.sin(t * 0.15) * 0.18;
        door.rotation.z = k.still ? 0.2 : t * 0.12;
        var Wd = k.W, Ht = k.H, v = new T.Vector3();
        towers.forEach(function (tw, i) {
          var g = k.still ? 1 : Math.max(0, Math.min(1, (tt - 0.2 - i * 0.12) / 1.3)), e = 1 - Math.pow(1 - g, 3), hh = Math.max(0.001, tw.h * e);
          tw.lift += ((i === pick ? 1 : 0) - tw.lift) * (k.still ? 1 : 0.12);
          tw.g.position.y = tw.lift * 0.25;
          tw.fill.scale.y = hh; tw.fill.position.y = hh / 2; tw.glow.position.y = hh;
          tw.glow.scale.setScalar(0.6 + (k.still ? 0 : Math.sin(t * 3 + i) * 0.06) + tw.lift * 0.3);
          if (tw.crown) tw.crown.rotation.z = k.still ? 0 : t * 0.6;
          var slim = Wd < 520, ti = towers.indexOf(tw);   // a phone: five names do not fit under the towers, the line below lists them; the $ step up and down
          tw.nm.style.display = slim ? 'none' : '';
          lb.place(tw.nm, v.set(tw.g.position.x, -0.05, tw.g.position.z).applyMatrix4(world.matrixWorld), cam, Wd, Ht, 0, 4);
          lb.place(tw.bl, v.set(tw.g.position.x, tw.g.position.y + hh + 0.15, tw.g.position.z).applyMatrix4(world.matrixWorld), cam, Wd, Ht, 0, slim && ti % 2 ? -62 : -22);
        });
        if (coins) coins.material.uniforms.t.value = t;
        return true;
      }
    };
  }

  function boot() {
    if (!K) { fallback(); return; }
    H = K.mount(stage, { name: 'money-vault', build: build, fallback: fallback });
    if (M.list.length || M.src) H.data(M.list);
  }
  W.addEventListener('mffu:load', function () { var P = W.MFFU_PAGE; if (P && P.last) setModel(fromCenter(P.last), 'center'); });
  W.addEventListener('money:accounts', function () { var X = W.MONEY_DASH; if (X && X.last) setModel(fromWidget(X.last), 'widget'); });
  if (W.MFFU_PAGE && W.MFFU_PAGE.last) setModel(fromCenter(W.MFFU_PAGE.last), 'center');
  else if (W.MONEY_DASH && W.MONEY_DASH.last) setModel(fromWidget(W.MONEY_DASH.last), 'widget');
  boot();
  W.MONEY_VAULT3D = { state: function () { return H ? H.state() : { mode: FB ? '2d' : 'none' }; }, model: function () { return M; }, fromCenter: fromCenter, fromWidget: fromWidget };
})();
