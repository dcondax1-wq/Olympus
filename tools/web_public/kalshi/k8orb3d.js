/* KALSHI K8 ORB 3D (night-dash3dA 2026-12-07, owner: "tons of stuff 3D, every dashboard, things spinning"). The K8 hero (#k8fx) as a real
 * 3D centrepiece: a spinning glass market orb, today's K8 legs as 3D probability bars in a ring around it (bar height = the price paid in
 * cents = the market's own odds; no bet yet = a low dim stub, never a made-up price), the colour = the leg's state (mint won, red lost,
 * white in, silver planned, dark grey skipped; obsidian since 2026-12-15, no violet), the open bets as small moons (mint YES / rose NO), and sparks rising from a won leg.
 * Tap a bar: its row in "K8 today" lights up and the bar's label shows its $. Drag / tilt: the ring leans.
 * Data (never invented, never a 2nd read): kalshi.js's K8 legs (window.KALSHI_K8, event 'kalshi:k8') and its open bets (window.__kalshiData,
 * event 'kalshi:data'). olympus/stage3d.js rules: lazy, LITE / 3D Off / no WebGL = kalshi.js's own 2D orb canvas stays, reduced motion =
 * one still frame, low FPS steps down. window.KALSHI_ORB3D = { state(), legs() } (tests). */
(function () {
  'use strict';
  var D = document, W = window, K = W.OLY_STAGE3D, box = D.getElementById('k8fx');
  if (!K || !box || W.KALSHI_ORB3D) return;
  var COL = { w: 0x8cd9ae, l: 0xf0968f, o: 0xe6e9ee, p: 0x8e949e, sk: 0x4f545c };
  var WORD = { w: 'won', l: 'lost', o: 'in', p: 'planned', sk: 'skipped' };
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function legs() { var k = W.KALSHI_K8; return k && Array.isArray(k.legs) ? k.legs.slice(0, 8) : []; }
  function bets() { var d = W.__kalshiData; return d && Array.isArray(d.bets) ? d.bets.slice(0, 12) : []; }

  var H = K.mount(box, {
    name: 'kalshi-orb',
    fallback: function () { /* kalshi.js's 2D orb canvas keeps drawing: nothing to add */ },
    build: function (T, k) {
      var scene = new T.Scene(), cam = new T.PerspectiveCamera(38, 1, 0.1, 50);
      scene.add(new T.AmbientLight(0x5a606a, 0.9));
      var kl = new T.DirectionalLight(0xffffff, 1.0); kl.position.set(2, 3, 4); scene.add(kl);
      var spr = K.glowSprite(T), lb = K.labels(T, box);
      // the orb (never rebuilt): a wire shell, an inner fresnel glow, a gold equator
      var orb = new T.Group(); orb.position.y = 0.55; scene.add(orb);
      orb.add(new T.LineSegments(new T.WireframeGeometry(new T.IcosahedronGeometry(0.62, 1)), new T.LineBasicMaterial({ color: 0xc7cdd6, transparent: true, opacity: 0.7 })));
      var core = new T.Mesh(new T.SphereGeometry(0.5, 40, 40), new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 } },
        vertexShader: 'varying vec3 n;varying vec3 vp;void main(){n=normalize(normalMatrix*normal);vec4 m=modelViewMatrix*vec4(position,1.);vp=-m.xyz;gl_Position=projectionMatrix*m;}',
        fragmentShader: 'varying vec3 n;varying vec3 vp;uniform float t;void main(){float f=pow(1.-abs(dot(n,normalize(vp))),2.2);vec3 c=mix(vec3(.78,.80,.84),vec3(0.30, 0.69, 0.95),.5+.5*sin(t*.7));gl_FragColor=vec4(c*(f*1.3+.08),1.);}' }));
      orb.add(core);
      var eq = new T.Mesh(new T.TorusGeometry(0.78, 0.012, 6, 96), new T.MeshBasicMaterial({ color: 0x4baff1, transparent: true, opacity: 0.8, blending: T.AdditiveBlending })); eq.rotation.x = Math.PI / 2 - 0.25; orb.add(eq);
      var halo = new T.Sprite(new T.SpriteMaterial({ map: spr, color: 0xc7cdd6, transparent: true, opacity: 0.35, blending: T.AdditiveBlending, depthWrite: false })); halo.scale.setScalar(2.4); orb.add(halo);
      var disc = new T.Mesh(new T.RingGeometry(1.15, 2.05, 96), new T.MeshBasicMaterial({ color: 0x1c1f24, transparent: true, opacity: 0.55, side: T.DoubleSide })); disc.rotation.x = -Math.PI / 2; scene.add(disc);
      var ringL = new T.Mesh(new T.RingGeometry(1.6, 1.614, 128), new T.MeshBasicMaterial({ color: 0xc7cdd6, transparent: true, opacity: 0.6, side: T.DoubleSide })); ringL.rotation.x = -Math.PI / 2; ringL.position.y = 0.003; scene.add(ringL);
      var deck = new T.Group(); scene.add(deck);
      var bars = [], moons = [], sparks = null, hl = -1, msg = null;
      var ray = new T.Raycaster(), pv = new T.Vector2();
      function dispose(o) { o.traverse(function (m) { if (m.geometry) m.geometry.dispose(); if (m.material && m.material.map !== spr) m.material.dispose(); }); }
      function setData() {
        bars.forEach(function (b) { deck.remove(b.g); dispose(b.g); }); moons.forEach(function (m) { orb.remove(m.m); dispose(m.m); });
        if (sparks) { deck.remove(sparks); dispose(sparks); sparks = null; }
        bars = []; moons = []; lb.clear(); msg = null;
        var L = legs(), n = L.length, won = [];
        L.forEach(function (lg, i) {
          var a = n === 1 ? 0 : i / n * Math.PI * 2, x = Math.sin(a) * 1.6, z = Math.cos(a) * 1.6, p = num(lg.p);
          var h = p !== null ? 0.1 + 1.3 * Math.max(0, Math.min(100, p)) / 100 : 0.08, c = COL[lg.s] || COL.p, g = new T.Group(); g.position.set(x, 0, z);
          var bar = new T.Mesh(new T.BoxGeometry(0.22, 1, 0.22), new T.MeshStandardMaterial({ color: 0x14161a, emissive: c, emissiveIntensity: p !== null ? 0.8 : 0.3, metalness: 0.4, roughness: 0.35, transparent: true, opacity: p !== null ? 0.95 : 0.5 }));
          bar.scale.y = 0.001; g.add(bar);
          var edge = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(0.24, 1, 0.24)), new T.LineBasicMaterial({ color: c, transparent: true, opacity: 0.9 })); edge.scale.y = 0.001; g.add(edge);
          var cap = new T.Sprite(new T.SpriteMaterial({ map: spr, color: c, transparent: true, blending: T.AdditiveBlending, depthWrite: false })); cap.scale.setScalar(0.55); g.add(cap);
          var hit = new T.Mesh(new T.BoxGeometry(0.6, 1.8, 0.6), new T.MeshBasicMaterial({ visible: false })); hit.position.y = 0.8; hit.userData.i = i; g.add(hit);
          deck.add(g);
          var tag = lb.add('k3d-lb ' + (lg.s || 'p'));
          tag.textContent = String(lg.n || lg.c || 'leg') + (p !== null ? ' · ' + Math.round(p) + '¢' : lg.s === 'w' || lg.s === 'l' ? ' · ' + WORD[lg.s] : '');
          bars.push({ lg: lg, g: g, bar: bar, edge: edge, cap: cap, hit: hit, h: h, tag: tag, base: tag.textContent });
          if (lg.s === 'w') won.push(new T.Vector3(x, 0, z));
        });
        if (!n) { msg = lb.add('k3d-lb k3d-msg'); msg.textContent = 'No K8 bets today'; }
        bets().forEach(function (b, i, all) {   // the open bets as moons: mint YES / UP, rose NO / DOWN
          var m = new T.Mesh(new T.SphereGeometry(0.045, 12, 12), new T.MeshBasicMaterial({ color: /no|down/.test(String(b.side)) ? 0xf0968f : 0x8cd9ae }));
          orb.add(m); moons.push({ m: m, a: i / all.length * Math.PI * 2 });
        });
        if (won.length) {
          var N = 24 * won.length, pos = new Float32Array(N * 3), ph = new Float32Array(N);
          for (var j = 0; j < N; j++) { var o = won[j % won.length]; pos[j * 3] = o.x; pos[j * 3 + 1] = 0; pos[j * 3 + 2] = o.z; ph[j] = (j * 0.618) % 1; }
          var sg = new T.BufferGeometry(); sg.setAttribute('position', new T.BufferAttribute(pos, 3)); sg.setAttribute('ph', new T.BufferAttribute(ph, 1));
          sparks = new T.Points(sg, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, map: { value: spr } },
            vertexShader: 'attribute float ph;uniform float t;varying float a;void main(){float u=fract(ph+t*.25);vec3 p=position+vec3(sin(ph*50.)*.18,u*1.8,cos(ph*70.)*.18);a=1.-u;vec4 m=modelViewMatrix*vec4(p,1.);gl_PointSize=40./-m.z;gl_Position=projectionMatrix*m;}',
            fragmentShader: 'uniform sampler2D map;varying float a;void main(){vec4 c=texture2D(map,gl_PointCoord);gl_FragColor=vec4(vec3(.47,.86,.54)*c.a*a,c.a*a);}' }));
          deck.add(sparks);
        }
        tIn = -1; box.setAttribute('aria-label', n ? 'K8 today in 3D: ' + L.map(function (lg) { return (lg.n || lg.c) + ' ' + (num(lg.p) !== null ? Math.round(lg.p) + ' cents' : WORD[lg.s] || 'planned') + (num(lg.usd) !== null ? ' ' + K.usd(lg.usd, true) : ''); }).join(', ') : 'K8: no bets today');
        k.kick();
      }
      k.tap(function (x, y) {
        pv.set(x / (k.W || 1) * 2 - 1, -(y / (k.H || 1)) * 2 + 1); ray.setFromCamera(pv, cam);
        var hits = ray.intersectObjects(bars.map(function (b) { return b.hit; }));
        bars.forEach(function (b) { b.tag.textContent = b.base; });
        D.querySelectorAll('#k8top-legs li.k3d-hl').forEach(function (li) { li.classList.remove('k3d-hl'); });
        if (!hits.length) { hl = -1; return; }
        hl = hits[0].object.userData.i; var b = bars[hl];
        if (num(b.lg.usd) !== null) b.tag.textContent = b.base + ' · ' + K.usd(b.lg.usd, true);
        var li = D.querySelector('#k8top-legs li[data-leg="' + String(b.lg.c).replace(/["\\]/g, '') + '"]'); if (li) li.classList.add('k3d-hl');
      });
      D.addEventListener('kalshi:k8', setData); D.addEventListener('kalshi:data', setData);
      var tIn = -1;
      setData();
      return {
        scene: scene, camera: cam,
        resize: function (w, h) { cam.aspect = w / h; cam.updateProjectionMatrix(); },
        frame: function (t) {
          if (tIn === -1) tIn = t;
          var tt = t - tIn, Wd = k.W, Ht = k.H, v = new T.Vector3();
          var r = Ht / Wd < 0.45 ? 5 : 5.2;
          cam.position.set(Math.sin(k.tilt.x * 0.4) * r, 1.5 - k.tilt.y * 0.5, Math.cos(k.tilt.x * 0.4) * r); cam.lookAt(0, 0.28, 0);
          orb.rotation.y = k.still ? 0.4 : t * 0.45; orb.rotation.x = k.still ? 0 : Math.sin(t * 0.3) * 0.12;
          core.material.uniforms.t.value = t; halo.material.opacity = 0.42 + (k.still ? 0 : Math.sin(t * 1.6) * 0.1);
          deck.rotation.y = k.still ? 0.3 : t * 0.16;
          moons.forEach(function (m, i) { var a = m.a + (k.still ? 0 : t * 0.9); m.m.position.set(Math.cos(a) * 0.95, Math.sin(a * 1.3 + i) * 0.18, Math.sin(a) * 0.95); });
          bars.forEach(function (b, i) {
            var g = k.still ? 1 : Math.max(0, Math.min(1, (tt - 0.2 - i * 0.15) / 1.1)), e = 1 - Math.pow(1 - g, 3), hh = Math.max(0.001, b.h * e) * (i === hl ? 1.12 : 1);
            b.bar.scale.y = hh; b.bar.position.y = hh / 2; b.edge.scale.y = hh; b.edge.position.y = hh / 2; b.cap.position.y = hh + 0.04;
            b.cap.scale.setScalar(0.45 + (i === hl ? 0.3 : 0) + (k.still ? 0 : Math.sin(t * 2.5 + i) * 0.05));
            lb.place(b.tag, v.set(b.g.position.x, hh + 0.25, b.g.position.z).applyMatrix4(deck.matrixWorld), cam, Wd, Ht, 0, -14);
            var bz = v.set(b.g.position.x, 0, b.g.position.z).applyMatrix4(deck.matrixWorld), behind = bz.z < 0 && Math.abs(bz.x) < 1.05;   // behind the orb: its label would sit on the glass
            if (b.hid !== behind) { b.hid = behind; b.tag.style.opacity = behind ? '0' : ''; }
          });
          if (msg) lb.place(msg, v.set(0, -0.15, 0), cam, Wd, Ht, 0, 0);
          if (sparks) sparks.material.uniforms.t.value = t;
          return true;
        }
      };
    }
  });
  W.KALSHI_ORB3D = { state: function () { return H.state(); }, legs: legs };
})();
