/* The car repair kit, from the sample "Plain Answer Auto": turn the key and the lights come on, as they do in every car; one stays.
   data-dash on the hero picks the dash: claret (a European saloon at night) or olive (a pickup at sunset, no passing cars).
   <dash>-w.bin / <dash>-p.bin hold one path traced picture per lamp in the scene (street, dial, six warning lights, passing cars, ten key positions).
   Light adds up, so every state of the dash is a sum of those pictures. The needle is drawn on top. */
(function () {
  'use strict';
  var KIT = document.currentScript.src.replace(/[^/]*$/, '');
  var hero = document.querySelector('.hero'), cv = document.getElementById('dash'); if (!hero || !cv) return;
  var DASH = hero.dataset.dash, calm = matchMedia('(prefers-reduced-motion: reduce)').matches, LAMPS = ['engine', 'oil', 'temp', 'battery', 'brake', 'tyre'];
  var keyBtn = document.getElementById('key'), spots = {}; LAMPS.forEach(function (n) { spots[n] = document.querySelector('[data-lamp="' + n + '"]'); });
  var gl = cv.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: /[?&]shot/.test(location.search) });
  var view, meta, tex = [], none, P, dpr = 1, cover = [1, 1], shift = [0, 0], ready = false, dead = !gl, raf = 0, last = 0, onscreen = true;
  var S = { key: 0, keyV: 0, keyGoal: 0, on: false, dial: 0, needle: 0, needleV: 0, needleGoal: 0, car: -1, carGain: 0, lamp: {}, lampGoal: {} }, held = false, timers = [], next = 3.5;
  LAMPS.forEach(function (n) { S.lamp[n] = 0; S.lampGoal[n] = 0; });

  var VS = 'attribute vec2 a;varying vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0.,1.);}';
  var FS = 'precision highp float;varying vec2 q;uniform vec2 cover,shift;uniform sampler2D amb,street,dial,l0,l1,l2,l3,l4,l5,c0,c1,k0,k1;' +
    'uniform vec3 nC,nK;uniform float gA,gS,gD,gC0,gC1,kf,kin,needle,asp;uniform vec3 gL0,gL1;uniform vec4 box;uniform vec2 dc,dr,dt;' +
    'vec3 lin(vec4 c){return pow(c.rgb,vec3(2.2));}' +
    'vec3 film(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}' +
    'void main(){vec2 u=(vec2(q.x,1.-q.y)-.5)*cover+.5+shift;vec3 A=lin(texture2D(amb,u));' +
    'vec2 b=(u-box.xy)/(box.zw-box.xy);if(b.x>.004&&b.x<.996&&b.y>.004&&b.y<.996){vec2 f=min(b,1.-b);A=mix(A,mix(lin(texture2D(k0,b)),lin(texture2D(k1,b)),kf),smoothstep(.0,.16,f.x)*smoothstep(.0,.12,f.y));}' +
    'vec3 D=lin(texture2D(dial,u));vec3 c=A*gA+lin(texture2D(street,u))*gS+D*gD;' +
    'vec3 W=lin(texture2D(l0,u))*gL0.x+lin(texture2D(l1,u))*gL0.y+lin(texture2D(l2,u))*gL0.z+lin(texture2D(l3,u))*gL1.x+lin(texture2D(l4,u))*gL1.y+lin(texture2D(l5,u))*gL1.z;c+=W;' +
    'vec3 K=lin(texture2D(c0,u))*gC0+lin(texture2D(c1,u))*gC1;c+=K;' +
    // the needle, in the plane of the dial: x to the right, y up, 1 = the rim
    'vec2 e=u-dc;float det=dr.x*dt.y-dr.y*dt.x;vec2 p=vec2(e.x*dt.y-e.y*dt.x,dr.x*e.y-dr.y*e.x)/det;' +
    'float an=radians(222.-needle*2.2);vec2 n=vec2(cos(an),sin(an));vec2 r=vec2(dot(p,n),dot(p,vec2(-n.y,n.x)));' +
    'vec2 ps=p-vec2(.022,-.034);vec2 rs=vec2(dot(ps,n),dot(ps,vec2(-n.y,n.x)));float px=.0045;' +
    'float w=mix(.024,.0085,clamp((r.x+.15)/.98,0.,1.));float m=(1.-smoothstep(w-px,w+px,abs(r.y)))*smoothstep(-.20,-.19,r.x)*(1.-smoothstep(.825,.835,r.x));' +
    'float ws=mix(.03,.014,clamp((rs.x+.15)/.98,0.,1.));float sh=(1.-smoothstep(ws-.012,ws+.02,abs(rs.y)))*smoothstep(-.22,-.18,rs.x)*(1.-smoothstep(.81,.85,rs.x));sh=max(sh,1.-smoothstep(.07,.115,length(ps)));' +
    'm*=1.-smoothstep(.03,.16,max(W.r,W.g));float R=length(p);c-=K*.8*(1.-smoothstep(.96,1.03,R));if(R<1.02){c*=1.-nK.z*sh;' +
    'vec3 red=nC*(nK.x+nK.y*gD)*(.72+.5*smoothstep(-w,w,r.y));c=mix(c,red,m);c+=nC*.05*gD*(1.-step(.2,nK.x))*exp(-abs(r.y)*26.)*smoothstep(-.1,.2,r.x)*(1.-smoothstep(.8,.9,r.x));' +
    'float cap=1.-smoothstep(.078,.078+px*1.6,R);vec3 cc=vec3(.012,.014,.015)+vec3(.05,.07,.075)*smoothstep(-.08,.08,p.y+p.x*-.4)*(.35+gD);cc+=vec3(.20,.24,.25)*smoothstep(.060,.074,R)*(.12+.6*gD)*(.4+.6*smoothstep(-.07,.07,p.y));c=mix(c,cc,cap);}' +
    'c=pow(film(c),vec3(1./2.2));float g=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);gl_FragColor=vec4(c+(g-.5)/120.,1.);}';
  function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; }
  function pick() { return innerWidth / innerHeight < 1 ? 'p' : 'w'; }
  function viaImg(b) { return new Promise(function (ok, no) { var i = new Image(), u = URL.createObjectURL(b); i.onload = function () { URL.revokeObjectURL(u); ok(i); }; i.onerror = no; i.src = u; }); }
  function load() {
    view = pick();
    return fetch(KIT + DASH + '-' + view + '.bin').then(function (r) { if (!r.ok) throw 0; return r.arrayBuffer(); }).then(function (buf) {
      var hl = new DataView(buf).getUint32(0, true); meta = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))); var at = 4 + hl;
      var list = meta.n.map(function (n) { var b = new Blob([new Uint8Array(buf, at, n)], { type: 'image/webp' }); at += n; return b; });
      place(); if (dead) { flat(); return; }
      var p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); gl.useProgram(p); P = {};
      var n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (var i = 0; i < n; i++) { var a = gl.getActiveUniform(p, i); P[a.name] = gl.getUniformLocation(p, a.name); }
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); size();
      none = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, none); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0])); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      var jobs = list.map(function (b, i) { return [b, i]; });
      function run() { var j = jobs.shift(); if (!j) return; return (self.createImageBitmap ? createImageBitmap(j[0]).catch(function () { return viaImg(j[0]); }) : viaImg(j[0])).then(function (im) {
        var x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im);
        [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(function (z) { gl.texParameteri(gl.TEXTURE_2D, z[0], z[1]); });
        tex[j[1]] = x; if (im.close) im.close(); return new Promise(function (ok) { setTimeout(ok, 0); }); }).then(run); }
      return Promise.all([run(), run(), run()]).then(function () { ready = true; hero.classList.add('lit'); draw(); wake(); });
    });
  }
  function size() {
    var w = hero.clientWidth, h = hero.clientHeight; dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(3.4e6 / (w * h))); if (!dead) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
  }
  function place() { // where the picture's points land on this screen
    var w = hero.clientWidth, h = hero.clientHeight, A = w / h, B = meta.w / meta.h; cover = A > B ? [1, B / A] : [A / B, 1]; shift = [0, A > B ? .02 : 0];
    // a short wide window: the dark pad stays under the header and the key stays in view; the plain sides stretch
    if (meta.fit && innerWidth >= innerHeight) { var see = Math.max(Math.min(1, B / A), meta.fit.see); cover = [see * A / B, see]; shift = [0, meta.fit.top - .5 + see / 2]; if (cover[0] < 1 && see < 1 && A < B) { cover = [A / B, 1]; shift = [0, 0]; }
      if (dead) { var im = hero.querySelector('picture img').style; im.position = 'absolute'; im.objectFit = 'fill'; im.width = 100 / cover[0] + '%'; im.height = 100 / cover[1] + '%'; im.left = -(.5 + shift[0] - cover[0] / 2) / cover[0] * 100 + '%'; im.top = -(.5 + shift[1] - cover[1] / 2) / cover[1] * 100 + '%'; } }
    var at = function (p) { return [((p[0] - .5 - shift[0]) / cover[0] + .5) * w, ((p[1] - .5 - shift[1]) / cover[1] + .5) * h]; }, g = meta.geo, R = Math.abs(at(g.r)[0] - at(g.c)[0]);
    LAMPS.forEach(function (n) { var p = at(g.icons[n]), s = Math.max(42, R * (meta.spot || .27)); var e = spots[n]; e.style.left = p[0] - s / 2 + 'px'; e.style.top = p[1] - s / 2 + 'px'; e.style.width = e.style.height = s + 'px'; });
    var k = at(g.key), ks = Math.abs(at(g.keyr)[0] - k[0]) / .4 * (meta.keysize || 1.5); ks = Math.max(110, ks); keyBtn.style.left = k[0] - ks / 2 + 'px'; keyBtn.style.top = k[1] - ks * .62 + 'px'; keyBtn.style.width = keyBtn.style.height = ks + 'px'; keyC = [k[0], k[1] - ks * .1];
    hero.style.setProperty('--ky', k[1] + 'px'); hero.style.setProperty('--kx', k[0] + 'px'); hero.style.setProperty('--ks', ks + 'px');
  }
  var keyC = [0, 0];
  function set(name, unit, t) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(P[name], unit); }
  function draw() {
    var o = meta.order, X = function (n) { var i = o.indexOf(n); return i < 0 ? none : tex[i]; }, M = meta.gain;
    gl.viewport(0, 0, cv.width, cv.height); set('amb', 0, X('amb')); set('street', 1, X('street')); set('dial', 2, X('dial')); LAMPS.forEach(function (n, i) { set('l' + i, 3 + i, X('l_' + n)); });
    var c = Math.max(0, Math.min(6.999, S.car)), ci = Math.floor(c), cf = c - ci; set('c0', 9, X('s' + ci)); set('c1', 10, X('s' + (ci + 1)));
    var kp = [0, 7, 14, 21, 28, 35, 42, 49, 56, 62], a = Math.max(0, Math.min(61.99, S.key)), ki = 0; while (ki < 8 && kp[ki + 1] <= a) ki++; var kf = (a - kp[ki]) / (kp[ki + 1] - kp[ki]); set('k0', 11, tex[o.length + ki]); set('k1', 12, tex[o.length + ki + 1]);
    gl.uniform1f(P.kf, kf); gl.uniform1f(P.gA, M.amb); gl.uniform1f(P.gS, M.street || 0); gl.uniform1f(P.gD, S.dial * M.dial);
    var L = LAMPS.map(function (n) { return S.lamp[n] * M.lamp; }); gl.uniform3f(P.gL0, L[0], L[1], L[2]); gl.uniform3f(P.gL1, L[3], L[4], L[5]);
    var cg = S.carGain * (M.car || 0); gl.uniform1f(P.gC0, cg * (1 - cf)); gl.uniform1f(P.gC1, cg * cf);
    var g = meta.geo; gl.uniform4f(P.box, meta.box[0], meta.box[1], meta.box[2], meta.box[3]); gl.uniform2f(P.dc, g.c[0], g.c[1]); gl.uniform2f(P.dr, g.r[0] - g.c[0], g.r[1] - g.c[1]); gl.uniform2f(P.dt, g.t[0] - g.c[0], g.t[1] - g.c[1]);
    gl.uniform1f(P.needle, S.needle); gl.uniform3fv(P.nC, meta.needle[0]); gl.uniform3f(P.nK, meta.needle[1], meta.needle[2], meta.shade); gl.uniform2f(P.cover, cover[0], cover[1]); gl.uniform2f(P.shift, shift[0], shift[1]); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function loop(now) {
    raf = 0; if (!ready || dead) return; var dt = Math.min(.05, (now - last) / 1000 || .016); last = now;
    if (!held) { S.keyV += ((S.keyGoal - S.key) * 210 - S.keyV * 21) * dt; S.key += S.keyV * dt; }
    S.needleV += ((S.needleGoal - S.needle) * 46 - S.needleV * 11) * dt; S.needle = Math.max(-1, S.needle + S.needleV * dt);
    S.dial += ((S.on ? 1 : 0) - S.dial) * Math.min(1, dt * 4.5); LAMPS.forEach(function (n) { S.lamp[n] += (S.lampGoal[n] - S.lamp[n]) * Math.min(1, dt * 13); });
    if (!calm && meta.gain.car) { if (S.car < 0) { next -= dt; if (next < 0) { S.car = 0; } } else { S.car += dt * 3.1; S.carGain = Math.pow(Math.sin(Math.min(1, S.car / 7) * Math.PI), .8); if (S.car >= 7) { S.car = -1; S.carGain = 0; next = 6.5 + Math.random() * 5; } } }
    draw(); if (onscreen) raf = requestAnimationFrame(calm ? function (t) { if (Math.abs(S.dial - (S.on ? 1 : 0)) > .004 || held || Math.abs(S.keyGoal - S.key) > .05) loop(t); else { raf = 0; } } : loop);
  }
  function wake() { if (!raf && ready && !dead && onscreen) { last = performance.now(); raf = requestAnimationFrame(loop); } }
  function later(ms, f) { timers.push(setTimeout(f, ms)); }
  function lamps(names) { LAMPS.forEach(function (n) { S.lampGoal[n] = names.indexOf(n) >= 0 ? 1 : 0; }); wake(); }
  function ignite() {
    if (S.on) return; S.on = true; S.keyGoal = 62; hero.classList.add('on'); still(true); keyBtn.setAttribute('aria-pressed', 'true'); wake();
    lamps(LAMPS); S.needleGoal = calm ? 0 : 118; later(620, function () { S.needleGoal = 0; wake(); });
    ['tyre', 'battery', 'temp', 'oil', 'brake'].forEach(function (n, i) { later((calm ? 300 : 1750) + i * 170, function () { S.lampGoal[n] = 0; wake(); }); });
    later(calm ? 500 : 2900, function () { hero.classList.add('asked'); show('engine'); });
  }
  // no WebGL: the still picture changes from key off to key on
  function still(on) { if (!dead) return; var i = hero.querySelector('picture img'), s = hero.querySelector('picture source'), n = KIT + DASH + (on ? '-on-' : '-'); i.src = n + 'w.webp'; s.srcset = n + 'p.webp'; }
  function flat() { dead = true; if (meta) place(); hero.classList.add('flat'); LAMPS.forEach(function (n) { spots[n].innerHTML = '<svg aria-hidden="true"><use href="#s-' + n + '"/></svg>'; }); }
  function off() { S.on = false; still(false); S.keyGoal = 0; timers.forEach(clearTimeout); timers = []; lamps([]); S.needleGoal = 0; hero.classList.remove('on', 'asked'); keyBtn.setAttribute('aria-pressed', 'false'); LAMPS.forEach(function (n) { spots[n].setAttribute('aria-expanded', 'false'); }); wake(); }
  function show(n) {
    lamps([n]); var src = document.querySelector('#lights [data-light="' + n + '"]'), box = document.getElementById('answer'); if (!src || !box) return;
    ['h3', '.drive', '.why'].forEach(function (s) { box.querySelector(s).textContent = src.querySelector(s).textContent; }); box.dataset.level = src.dataset.level;
    LAMPS.forEach(function (k) { spots[k].setAttribute('aria-expanded', k === n ? 'true' : 'false'); });
  }
  LAMPS.forEach(function (n) { spots[n].addEventListener('click', function () { if (!S.on) return; timers.forEach(clearTimeout); timers = []; S.needleGoal = 0; hero.classList.add('asked'); show(n); }); });
  // the key: turn it with the finger, or just tap it
  var a0 = 0, k0 = 0, moved = 0; function ang(e) { var r = hero.getBoundingClientRect(); return Math.atan2(e.clientY - r.top - keyC[1], e.clientX - r.left - keyC[0]) * 180 / Math.PI; }
  var x0 = 0, y0 = 0;
  keyBtn.addEventListener('pointerdown', function (e) { held = true; moved = 0; a0 = ang(e); k0 = S.key; x0 = e.clientX; y0 = e.clientY; keyBtn.setPointerCapture(e.pointerId); wake(); });
  keyBtn.addEventListener('pointermove', function (e) {
    if (!held) return; var far = Math.hypot(e.clientX - x0, e.clientY - y0); moved = Math.max(moved, far); if (far < 4) return;
    var d = ang(e) - a0; if (d > 180) d -= 360; if (d < -180) d += 360; var slide = (e.clientX - x0) * .7; d = Math.abs(slide) > Math.abs(d) ? slide : d; var k = Math.max(0, Math.min(62, k0 + d)); S.key = k < 42 ? k * .92 : k; S.keyV = 0; if (k > 48 && !S.on) { held = false; ignite(); }
  });
  function drop() { if (!held) return; held = false; if (moved < 6) { suppress = true; S.on ? off() : ignite(); } else if (S.on && S.key < 26) off(); else S.keyGoal = S.on ? 62 : 0; wake(); }
  var suppress = false; keyBtn.addEventListener('pointerup', drop); keyBtn.addEventListener('pointercancel', function () { held = false; S.keyGoal = S.on ? 62 : 0; });
  keyBtn.addEventListener('click', function (e) { if (e.detail !== 0) return; S.on ? off() : ignite(); }); // keyboard
  document.querySelectorAll('[data-show]').forEach(function (b) { b.addEventListener('click', function () { hero.scrollIntoView({ behavior: calm ? 'auto' : 'smooth' }); if (!S.on) ignite(); timers.forEach(clearTimeout); timers = []; S.needleGoal = 0; hero.classList.add('asked'); show(b.dataset.show); }); });
  new IntersectionObserver(function (es) { onscreen = es[0].isIntersecting; if (onscreen) wake(); }).observe(hero);
  var rt; addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { if (!meta) return; if (pick() !== view) { location.reload(); return; } if (!dead) size(); place(); if (ready && !dead) draw(); wake(); }, 160); });
  if (gl) cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); flat(); hero.classList.remove('lit'); still(S.on); });
  window.Dash = { ready: function () { return ready; }, state: S, set: function (o) { timers.forEach(clearTimeout); timers = []; for (var k in o) if (k !== 'lamps') S[k] = o[k]; if (o.lamps) LAMPS.forEach(function (n) { S.lamp[n] = S.lampGoal[n] = o.lamps.indexOf(n) >= 0 ? 1 : 0; }); cancelAnimationFrame(raf); raf = 0; dead = false; draw(); } };
  window.__dash = function (x) { x > .5 ? ignite() : off(); }; // for the pictures
  load().catch(function (e) { dead = true; if (window.console) console.warn('dash: the still picture stays', e && e.message); });
})();
