/* HOME TEMPLES (night-dash3dA 2026-12-07, owner: "tons of stuff 3D, every dashboard, things spinning"). The 6 arena tiles' icons become
 * floating 3D temple blocks: a faceted violet gem in a gold frame with an orbit ring, slowly turning, leaning with the phone's tilt or the
 * finger, flying in when Home opens, and spinning up when a tile is touched. One WebGL canvas over the grid (pointer-events: none: the tiles
 * stay plain links, homeworld's fly-in still runs). Each block follows its tile's icon on screen every frame.
 * Data (never invented): the colour of each block's glow = the tile's own live line (gate/arenas.js sets #arena-<id> class 'up' / 'down' /
 * 'warn'): mint = up today, red = down / bot off, gold = needs you, else the tile's own accent. No line = the accent, never a fake state.
 * Rules from olympus/stage3d.js: lazy, LITE / 3D Off / ?3d=off / no WebGL = the normal flat tiles (fallback: nothing to draw),
 * reduced motion = one still frame, low FPS steps down. ES5 (the Gate's rule). window.GATE_TEMPLES = { state(), tones() } (tests). */
(function () {
  'use strict';
  var D = document, W = window, K = W.OLY_STAGE3D;
  var grid = D.querySelector('#arenas .g-agrid'), sec = D.getElementById('arenas');
  if (!K || !grid || !sec || W.GATE_TEMPLES) return;
  /* day-art 2026-12-07 (owner: the 3D blocks "look like play-doh"): painted group cards (gate/art.css, <nav data-art>) carry their own picture,
     so no WebGL blocks over them; the API answers 'art' (no canvas, no loop) */
  if (grid.hasAttribute('data-art') && D.documentElement.classList.contains('g-art')) { W.GATE_TEMPLES = { state: function () { return { mode: 'art' }; }, tones: function () { return []; } }; return; }
  var TONE = { up: 0x77db89, down: 0xff5d6c, warn: 0xf1c14b };
  var root = D.documentElement;

  function tiles() { return [].slice.call(grid.querySelectorAll('.g-arena')); }
  function hex(s) { var m = /#([0-9a-f]{6})/i.exec(String(s || '')); return m ? parseInt(m[1], 16) : 0x9d59ee; }
  function toneOf(t) {
    var id = t.getAttribute('data-arena'), ln = D.getElementById('arena-' + id), c = ln ? ln.className : '';
    var k = /\bup\b/.test(c) ? 'up' : /\bdown\b/.test(c) ? 'down' : /\bwarn\b/.test(c) ? 'warn' : '';
    var ic = t.querySelector('.g-aic');
    return { key: k, col: k ? TONE[k] : hex(ic && ic.getAttribute('style')) };
  }

  var box = D.createElement('div'); box.className = 'gt3d'; box.setAttribute('aria-hidden', 'true');
  sec.style.position = sec.style.position || 'relative';
  sec.appendChild(box);
  function fit() {   // the overlay covers the grid (+ a bleed for the tilted islands)
    var s = sec.getBoundingClientRect(), g = grid.getBoundingClientRect();
    box.style.left = (g.left - s.left - 12) + 'px'; box.style.top = (g.top - s.top - 12) + 'px';
    box.style.width = (g.width + 24) + 'px'; box.style.height = (g.height + 24) + 'px';
  }
  fit();
  if (W.ResizeObserver) new ResizeObserver(fit).observe(grid); else W.addEventListener('resize', fit);

  var blocks = [];
  var H = K.mount(box, {
    name: 'gate-temples',
    fallback: function () { root.classList.remove('gt3d-on'); },
    build: function (T, k) {
      var scene = new T.Scene(), cam = new T.OrthographicCamera(0, 1, 0, -1, -500, 500);
      scene.add(new T.AmbientLight(0x6b5a8a, 0.9));
      var key = new T.DirectionalLight(0xffffff, 1.4); key.position.set(-0.4, 0.8, 1); scene.add(key);
      var gold = new T.PointLight(0xf1c14b, 1.2, 0, 0); gold.position.set(0, 0, 200); scene.add(gold);
      var spr = K.glowSprite(T);
      var gemG = new T.OctahedronGeometry(1, 0), edgeG = new T.EdgesGeometry(new T.BoxGeometry(1.5, 1.5, 1.5)), capG = new T.CylinderGeometry(1.05, 1.05, 0.16, 6);
      var ringG = new T.TorusGeometry(1.45, 0.035, 8, 64);
      tiles().forEach(function (t, i) {
        var tn = toneOf(t), g = new T.Group();
        var gem = new T.Mesh(gemG, new T.MeshStandardMaterial({ color: 0x2a1648, emissive: tn.col, emissiveIntensity: 0.35, metalness: 0.6, roughness: 0.25, flatShading: true }));
        var frame = new T.LineSegments(edgeG, new T.LineBasicMaterial({ color: 0xf1c14b, transparent: true, opacity: 0.75 }));
        var top = new T.Mesh(capG, new T.MeshStandardMaterial({ color: 0x3a2a12, emissive: 0xf1c14b, emissiveIntensity: 0.25, metalness: 0.9, roughness: 0.35, flatShading: true }));
        top.position.y = 1.0; var bot = top.clone(); bot.position.y = -1.0;
        var ring = new T.Mesh(ringG, new T.MeshBasicMaterial({ color: tn.col, transparent: true, opacity: 0.8, blending: T.AdditiveBlending, depthWrite: false }));
        ring.rotation.x = 1.2;
        var halo = new T.Sprite(new T.SpriteMaterial({ map: spr, color: tn.col, transparent: true, opacity: 0.55, blending: T.AdditiveBlending, depthWrite: false }));
        halo.scale.setScalar(3.4); halo.position.z = -3;
        g.add(halo); g.add(gem); g.add(frame); g.add(top); g.add(bot); g.add(ring);
        scene.add(g);
        var b = { t: t, g: g, gem: gem, frame: frame, ring: ring, halo: halo, tone: tn.key, i: i, spin: 0, seed: i * 1.7, x: 0, y: 0, s: 0 };
        t.addEventListener('pointerdown', function () { b.spin = 1; k.kick(); }, { passive: true });
        blocks.push(b);
      });
      root.classList.add('gt3d-on');
      // the overlay takes no touches (the tiles stay links): the lean follows the finger / pointer over the grid itself
      grid.addEventListener('pointermove', function (e) {
        var r = grid.getBoundingClientRect(); k.tilt.tx = Math.max(-1, Math.min(1, (e.clientX - r.left) / (r.width || 1) * 2 - 1));
        k.tilt.ty = Math.max(-1, Math.min(1, (e.clientY - r.top) / (r.height || 1) * 2 - 1)); k.kick();
      }, { passive: true });
      grid.addEventListener('pointerleave', function () { k.tilt.tx = 0; k.tilt.ty = 0; k.kick(); }, { passive: true });
      function retint() {
        blocks.forEach(function (b) { var tn = toneOf(b.t); b.tone = tn.key; b.gem.material.emissive.setHex(tn.col); b.ring.material.color.setHex(tn.col); b.halo.material.color.setHex(tn.col); });
        k.kick();
      }
      if (W.MutationObserver) {
        var mo = new MutationObserver(retint);
        tiles().forEach(function (t) { var ln = D.getElementById('arena-' + t.getAttribute('data-arena')); if (ln) mo.observe(ln, { attributes: true, attributeFilter: ['class'] }); });
      }
      function track() {   // each block sits on its tile's icon (homeworld floats and zooms the tiles: read every frame, 7 rects)
        var o = box.getBoundingClientRect();
        blocks.forEach(function (b) {
          var ic = b.t.querySelector('.g-aic'), r = (ic || b.t).getBoundingClientRect();
          b.x = r.left - o.left + r.width / 2; b.y = r.top - o.top + r.height / 2; b.s = r.width * 0.42;
        });
      }
      var t0 = null;
      return {
        scene: scene, camera: cam,
        resize: function (w, h) { cam.left = 0; cam.right = w; cam.top = 0; cam.bottom = -h; cam.updateProjectionMatrix(); },
        busy: function () { return blocks.some(function (b) { return b.spin > 0.01; }); },
        frame: function (t, dt) {
          if (t0 === null) t0 = t;
          var tt = t - t0; track();
          blocks.forEach(function (b) {
            // fly-in: from deep below and tiny, staggered 90 ms; still = in place
            var p = k.still ? 1 : Math.max(0, Math.min(1, (tt - 0.15 - b.i * 0.09) / 0.9)), e = 1 - Math.pow(1 - p, 3);
            var bob = k.still ? 0 : Math.sin(t * 1.1 + b.seed) * b.s * 0.08;
            b.g.position.set(b.x, -(b.y + (1 - e) * 90) + bob, 0);
            b.g.scale.setScalar(Math.max(0.001, b.s * (0.2 + 0.8 * e)));
            b.spin *= Math.pow(0.08, dt || 0.016);
            b.gem.rotation.y = (k.still ? 0.6 : t * 0.5 + b.seed) + b.spin * 6.3 + (1 - e) * 4;
            b.gem.rotation.x = 0.35 + k.tilt.y * 0.5;
            b.frame.rotation.y = -b.gem.rotation.y * 0.5 + k.tilt.x * 0.6; b.frame.rotation.x = 0.4 + k.tilt.y * 0.4;
            b.ring.rotation.z = (k.still ? 0 : t * 0.9) + b.seed; b.ring.rotation.y = k.tilt.x * 0.6;
            b.halo.material.opacity = 0.4 + (k.still ? 0 : Math.sin(t * 2 + b.seed) * 0.12) + b.spin * 0.4;
          });
          return true;
        }
      };
    }
  });
  W.GATE_TEMPLES = { state: function () { return H ? H.state() : null; }, tones: function () { return blocks.map(function (b) { return b.tone; }); } };
})();
