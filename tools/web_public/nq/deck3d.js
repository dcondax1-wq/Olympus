/* NQ DECK 3D (night-dash3dA 2026-12-07, owner: "tons of stuff 3D, every dashboard, things spinning, moving"). A 3D strip under the cinema,
 * right above "The last 10 trades": each account a spinning gold / violet coin (its rim lights up to its goal: the way to pass or to payout,
 * its face glows mint / red with today's $), and the last trades as glass bars on a lit floor (height = the trade's $, wins rise in mint,
 * losses sink in red, the newest on the right). Tap a coin or a bar: it lifts and the line under the strip says its numbers; a bar also
 * lights its row in the trade list. Drag / tilt: the strip leans.
 * Data (never invented, never a 2nd feed read): the accounts = window.NQ_DECK.hero.accts (nq.js, event 'nq:deck', the cinema's own model);
 * the trades = the rows nq.js already drew in #trades (their own $ text; MutationObserver). No rows = no bars and a plain line.
 * A new file only (the cinema, todaycore and the page are other lanes): it adds its own section before #tradesCard, after the page load.
 * olympus/stage3d.js rules: lazy, LITE / 3D Off / no WebGL = 2D bars with the same numbers, reduced motion = one still frame,
 * low FPS steps down. window.NQ_DECK3D = { state(), model(), parseTrades(ol) } (tests). */
(function () {
  'use strict';
  var D = document, W = window, K = W.OLY_STAGE3D, before = D.getElementById('tradesCard');
  if (!K || !before || W.NQ_DECK3D) return;
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function el(t, c, txt) { var e = D.createElement(t); if (c) e.className = c; if (txt != null) e.textContent = txt; return e; }

  var sec = el('section', 'ag-card card nqd3'); sec.id = 'deck3d'; sec.setAttribute('aria-labelledby', 'deck3dH');
  var hd = el('div', 'row'); hd.appendChild(el('h2', null, 'Accounts and trades in 3D')); hd.firstChild.id = 'deck3dH'; sec.appendChild(hd);
  var stage = el('div', 'nqd3-stage'); stage.setAttribute('role', 'img'); stage.setAttribute('aria-label', 'Loading the accounts and trades'); sec.appendChild(stage);
  var cap = el('p', 'note nqd3-cap', 'Loading...'); cap.setAttribute('aria-live', 'polite'); sec.appendChild(cap);
  before.parentNode.insertBefore(sec, before);

  // ---------------------------------------------------------------- the model (pure parts)
  function parseTrades(ol) {
    if (!ol) return [];
    return [].slice.call(ol.querySelectorAll('li.trade')).slice(0, 10).map(function (li) {
      var b = li.querySelector('.tr b'), txt = b ? b.textContent : '', m = /(-?)\+?\$\s?(-?)([\d,]+(?:\.\d+)?)/.exec(txt);
      var neg = !!(m && (m[1] || m[2])) || !!(b && /\bneg\b/.test(b.className));
      var v = m ? parseFloat(m[3].replace(/,/g, '')) * (neg ? -1 : 1) : null;
      var nm = li.querySelector('.tl b'), nt = li.querySelector('.tl .note');
      return { key: li.getAttribute('data-key') || '', usd: v, text: txt, name: nm ? nm.textContent : '', when: nt ? nt.textContent : '' };
    }).reverse();   // the list is newest first: the strip runs oldest -> newest, left -> right
  }
  function accounts() {
    var H = W.NQ_DECK && W.NQ_DECK.hero, A = H && Array.isArray(H.accts) ? H.accts : [];
    return A.filter(function (a) { return a && a.dot !== 'plan'; }).slice(0, 5).map(function (a) {
      return { key: a.key, name: String(a.name || 'Account'), frac: num(a.frac), day: num(a.dayUsd), bal: a.has ? (a.balText || '-') : '-', goal: a.goalText || '',
        funded: a.goalKind === 'payout' || /funded/i.test(String(a.stage || '')) };
    });
  }
  var M = { accts: [], trades: [] }, H = null, FB = null;
  function sig() { return JSON.stringify([M.accts, M.trades.map(function (t) { return [t.key, t.usd]; })]); }
  var lastSig = '';
  function refresh() {
    M.accts = accounts(); M.trades = parseTrades(D.getElementById('trades'));
    var s = sig(); if (s === lastSig) return; lastSig = s;
    stage.setAttribute('aria-label', (M.accts.length ? M.accts.map(function (a) { return a.name + ' ' + a.bal + (a.goal ? ', ' + a.goal : ''); }).join('; ') : 'No accounts yet')
      + '. ' + (M.trades.length ? M.trades.length + ' trades: ' + M.trades.map(function (t) { return t.text; }).join(', ') : 'No trades in the last report.'));
    if (!cap.getAttribute('data-pick')) cap.textContent = !M.accts.length && !M.trades.length ? 'No accounts or trades from the PC yet: nothing is made up.'
      : 'Tap a coin (an account) or a bar (a trade). Coin rim = the way to its goal; bar = the trade\'s $.';
    if (H) H.data(M); if (FB) FB(M);
  }
  function capAcct(a) { cap.setAttribute('data-pick', '1'); cap.textContent = a.name + ' · ' + a.bal + (a.goal ? ' · ' + a.goal : '') + (a.day !== null ? ' · today ' + K.usd(a.day, true) : ''); }
  function capTrade(t) {
    cap.setAttribute('data-pick', '1'); cap.textContent = (t.name || 'Trade') + (t.when ? ' · ' + t.when : '') + ' · ' + (t.text || '-');
    [].forEach.call(D.querySelectorAll('#trades li.d3-hl'), function (li) { li.classList.remove('d3-hl'); });
    var li = t.key ? D.querySelector('#trades li[data-key="' + t.key.replace(/["\\]/g, '') + '"]') : null; if (li) li.classList.add('d3-hl');
  }

  // ---------------------------------------------------------------- 2D (LITE / 3D Off / no WebGL)
  function fallback() {
    var box = el('div', 'nqd3-flat'); stage.appendChild(box);
    FB = function () {
      while (box.firstChild) box.removeChild(box.firstChild);
      var mx = Math.max.apply(null, [1].concat(M.trades.map(function (t) { return Math.abs(t.usd || 0); })));
      M.trades.forEach(function (t) {
        var b = el('span', 'nqd3-bar' + ((t.usd || 0) < 0 ? ' neg' : ''));   /* the stage's label reads every trade; a bar is a picture, tap = the line below */
        var top = el('span'), bot = el('span'), i = el('i'); i.style.height = Math.round(10 + 85 * Math.abs(t.usd || 0) / mx) + '%';
        ((t.usd || 0) < 0 ? bot : top).appendChild(i); b.appendChild(top); b.appendChild(bot);
        b.setAttribute('aria-hidden', 'true'); b.addEventListener('click', function () { capTrade(t); }); box.appendChild(b);
      });
    };
    FB();
  }

  // ---------------------------------------------------------------- 3D
  function build(T, k) {
    var scene = new T.Scene(), cam = new T.PerspectiveCamera(40, 1, 0.1, 50);
    scene.fog = new T.FogExp2(0x050608, 0.07);
    scene.add(new T.AmbientLight(0x505357, 0.9));
    var kl = new T.DirectionalLight(0xffffff, 1.2); kl.position.set(-2, 4, 5); scene.add(kl);
    var gp = new T.PointLight(0x4baff1, 1.5, 10, 1.5); gp.position.set(0, 2.2, 2); scene.add(gp);
    var spr = K.glowSprite(T);
    var floorM = new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: 0 } },
      vertexShader: 'varying vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
      fragmentShader: 'varying vec3 w;uniform float t;float g(vec2 p,float s){vec2 q=abs(fract(p/s-.5)-.5)/fwidth(p/s);return 1.-min(min(q.x,q.y),1.);}void main(){float f=exp(-length(w.xz)*.18);float a=g(w.xz+vec2(t*.05,0.),.4)*.5;gl_FragColor=vec4(vec3(0.48,0.49,0.51)*a,a*f);}' });
    var floor = new T.Mesh(new T.PlaneGeometry(16, 10), floorM); floor.rotation.x = -Math.PI / 2; scene.add(floor);
    var world = new T.Group(); scene.add(world);
    var coins = [], bars = [], hit = [], pick = null, tIn = -1, lb = K.labels(T, stage), v3 = new T.Vector3();
    var ray = new T.Raycaster(), pv = new T.Vector2();
    function dispose(o) { o.traverse(function (m) { if (m.geometry) m.geometry.dispose(); if (m.material && m.material.map !== spr) m.material.dispose(); }); }
    function setData(m) {
      coins.concat(bars).forEach(function (o) { world.remove(o.g); dispose(o.g); }); coins = []; bars = []; hit = []; pick = null; lb.clear();
      var nA = m.accts.length;
      m.accts.forEach(function (a, i) {
        var x = nA < 2 ? 0 : -2.2 + 4.4 * i / (nA - 1), g = new T.Group(); g.position.set(x, 1.55, -1.2);
        var face = a.day === null ? 0x7a7d81 : a.day > 0.5 ? 0x77db89 : a.day < -0.5 ? 0xff5d6c : 0x7a7d81;
        var coin = new T.Mesh(new T.CylinderGeometry(0.42, 0.42, 0.08, 48).rotateX(Math.PI / 2), new T.MeshStandardMaterial({ color: 0x2a2d31, emissive: a.funded ? 0x4baff1 : 0x7a7d81, emissiveIntensity: 0.35, metalness: 0.95, roughness: 0.25 }));
        var inner = new T.Mesh(new T.CircleGeometry(0.3, 40), new T.MeshBasicMaterial({ color: face, transparent: true, opacity: 0.55, side: T.DoubleSide, blending: T.AdditiveBlending }));
        inner.position.z = 0.045; coin.add(inner); var back = inner.clone(); back.position.z = -0.045; coin.add(back);
        g.add(coin);
        g.add(new T.Mesh(new T.TorusGeometry(0.52, 0.01, 6, 64), new T.MeshBasicMaterial({ color: 0x4baff1, transparent: true, opacity: 0.2 })));
        if (a.frac !== null) g.add(new T.Mesh(new T.TorusGeometry(0.52, 0.03, 8, 64, Math.PI * 2 * Math.max(0.02, Math.min(1, a.frac))), new T.MeshBasicMaterial({ color: 0x4baff1, transparent: true, opacity: 0.95, blending: T.AdditiveBlending })));
        var glow = new T.Sprite(new T.SpriteMaterial({ map: spr, color: face, transparent: true, opacity: 0.45, blending: T.AdditiveBlending, depthWrite: false })); glow.scale.setScalar(1.5); glow.position.z = -0.2; g.add(glow);
        var hb = new T.Mesh(new T.SphereGeometry(0.6, 8, 8), new T.MeshBasicMaterial({ visible: false })); hb.userData.o = { kind: 'a', i: i }; g.add(hb); hit.push(hb);
        world.add(g); var tg = lb.add('nqd3-lb'); tg.textContent = (a.name.length > 14 ? a.name.slice(0, 13) + '…' : a.name) + ' · ' + a.bal;
        coins.push({ a: a, g: g, coin: coin, y0: 1.55, lift: 0, tg: tg });
      });
      var nT = m.trades.length, mx = Math.max.apply(null, [1].concat(m.trades.map(function (t) { return Math.abs(t.usd || 0); })));
      m.trades.forEach(function (t, i) {
        var x = nT < 2 ? 0 : -2.7 + 5.4 * i / (nT - 1), v = t.usd || 0, h = 0.06 + 1.1 * Math.abs(v) / mx, up = v >= 0, c = v > 0.5 ? 0x77db89 : v < -0.5 ? 0xff5d6c : 0x7a7d81;
        var g = new T.Group(); g.position.set(x, 0, 0.6);
        var b = new T.Mesh(new T.BoxGeometry(0.3, 1, 0.3), new T.MeshStandardMaterial({ color: 0x0f1012, emissive: c, emissiveIntensity: 0.8, transparent: true, opacity: 0.9, metalness: 0.3, roughness: 0.4 }));
        b.scale.y = 0.001; g.add(b);
        var tip = new T.Sprite(new T.SpriteMaterial({ map: spr, color: c, transparent: true, blending: T.AdditiveBlending, depthWrite: false })); tip.scale.setScalar(0.5); g.add(tip);
        var hb = new T.Mesh(new T.BoxGeometry(0.5, 2.4, 0.6), new T.MeshBasicMaterial({ visible: false })); hb.userData.o = { kind: 't', i: i }; g.add(hb); hit.push(hb);
        world.add(g); bars.push({ t: t, g: g, b: b, tip: tip, h: h, up: up, lift: 0 });
      });
      tIn = -1; k.kick();
    }
    k.tap(function (x, y) {
      pv.set(x / (k.W || 1) * 2 - 1, -(y / (k.H || 1)) * 2 + 1); ray.setFromCamera(pv, cam);
      var hs = ray.intersectObjects(hit); pick = hs.length ? hs[0].object.userData.o : null;
      if (pick && pick.kind === 'a') capAcct(coins[pick.i].a); else if (pick) capTrade(bars[pick.i].t);
    });
    return {
      scene: scene, camera: cam, data: setData,
      resize: function (w, h) { cam.aspect = w / h; cam.fov = w / h < 1.3 ? 52 : 40; cam.updateProjectionMatrix(); },
      frame: function (t) {
        if (tIn === -1) tIn = t;
        var tt = t - tIn;
        cam.position.set(Math.sin(k.tilt.x * 0.45) * 6.4, 2.2 - k.tilt.y * 0.7, Math.cos(k.tilt.x * 0.45) * 6.4); cam.lookAt(0, 0.7, 0);
        floorM.uniforms.t.value = t; world.rotation.y = k.still ? 0 : Math.sin(t * 0.2) * 0.1;
        coins.forEach(function (c, i) {
          var on = pick && pick.kind === 'a' && pick.i === i; c.lift += ((on ? 1 : 0) - c.lift) * (k.still ? 1 : 0.12);
          c.coin.rotation.y = k.still ? 0.5 : t * 0.9 + i * 0.7 + c.lift * 2;
          c.g.position.y = c.y0 + (k.still ? 0 : Math.sin(t * 1.3 + i) * 0.06) + c.lift * 0.2;
          c.g.scale.setScalar(1 + c.lift * 0.15);
          lb.place(c.tg, v3.set(c.g.position.x, c.g.position.y - 0.62, c.g.position.z).applyMatrix4(world.matrixWorld), cam, k.W, k.H, 0, 0);
        });
        bars.forEach(function (b, i) {
          var g = k.still ? 1 : Math.max(0, Math.min(1, (tt - 0.15 - i * 0.07) / 0.9)), e = 1 - Math.pow(1 - g, 3), hh = Math.max(0.001, b.h * e);
          var on = pick && pick.kind === 't' && pick.i === i; b.lift += ((on ? 1 : 0) - b.lift) * (k.still ? 1 : 0.12);
          b.b.scale.y = hh; b.b.position.y = b.up ? hh / 2 : -hh / 2; b.tip.position.y = b.up ? hh + 0.05 : -hh - 0.05;
          b.g.position.y = b.lift * 0.15; b.tip.scale.setScalar(0.4 + b.lift * 0.35 + (k.still ? 0 : Math.sin(t * 3 + i) * 0.04));
        });
        return true;
      }
    };
  }

  W.addEventListener('nq:deck', refresh);
  var ol = D.getElementById('trades');
  if (ol && W.MutationObserver) new MutationObserver(refresh).observe(ol, { childList: true });
  H = K.mount(stage, { name: 'nq-deck', build: build, fallback: fallback });
  refresh();
  W.NQ_DECK3D = { state: function () { return H.state(); }, model: function () { return M; }, parseTrades: parseTrades };
})();
