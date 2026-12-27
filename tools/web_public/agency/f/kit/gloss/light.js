/* Low Sun: one long light over one black car.
   light-w.bin / light-p.bin hold the car lit by 48 thin strips of light, path traced, one picture per strip.
   Light adds up, so a tube at any position is the sum of the few strips under it: real reflections, no fakes, no frames.
   The swirls are the same 48 strips on scratched paint, drawn as hairlines that only show around the light, as they do on a real car. */
(function () {
  'use strict';
  var KIT=document.currentScript.src.replace(/[^/]*$/,'');
  var hero = document.querySelector('.hero'), cv = document.getElementById('car'), still = document.getElementById('still');
  if (!hero || !cv) return;
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var gl = cv.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: /[?&]shot/.test(location.search) });
  if (!gl) return; // the still picture stays
  var VIEWS = {
    w: { from: 6, to: 40, rest: 20.5, dir: [0.905, -0.232], x0: .93, x1: .10, y: .40, rim: [40, 10, .8, .25], gain: 2.2, focus: [.5, .5] },
    p: { from: 5, to: 40, rest: 26.5, dir: [0.60, -0.62], x0: .94, x1: .06, y: .47, rim: [40, 10, 1.1, .7], gain: 2.9, focus: [.5, .5] }
  };
  var view, V, meta, tex = {}, prog, wipe, fb = [], cur = 0, N = 48, ready = false, dead = false;
  var t = 8, target = 21, vel = 0, lampOn = 0, lampGoal = 0, seen = new Uint8Array(48), done = false, touched = false, px = .5, py = .5, tube = 0, tubeGoal = 0, introT = -1;

  var VS = 'attribute vec2 a;varying vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0.,1.);}';
  // shared: turn the screen point into a picture point (cover) and read strips
  var HEAD = 'precision highp float;varying vec2 q;uniform vec2 cover,shift;uniform sampler2D b0,b1,b2,b3;uniform vec4 w;' +
    'vec2 pic(vec2 p){return (vec2(p.x,1.-p.y)-.5)*cover+.5+shift;}float lin(float v){return pow(v,2.2);}';
  var CAR = HEAD + 'uniform sampler2D a0,a1,a2,a3,lamps,mask,clean,hair,hair2,r0,r1;uniform vec2 rim;uniform vec2 res,tubeA,tubeB;uniform float lamp,ex,tubeOn,sc,dpr;' +
    'float mir(vec2 u){return (lin(texture2D(a0,u).r)*w.x+lin(texture2D(a1,u).r)*w.y+lin(texture2D(a2,u).r)*w.z+lin(texture2D(a3,u).r)*w.w);}' +
    'float haz(vec2 u){return (lin(texture2D(b0,u).r)*w.x+lin(texture2D(b1,u).r)*w.y+lin(texture2D(b2,u).r)*w.z+lin(texture2D(b3,u).r)*w.w);}' +
    'vec3 film(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}' +
    'float seg(vec2 p,vec2 a,vec2 b){vec2 d=b-a,e=p-a;return length(e-d*clamp(dot(e,d)/dot(d,d),0.,1.));}' +
    'void main(){vec2 u=pic(q);float m=mir(u);vec3 k=texture2D(mask,u).rgb;float c=smoothstep(.12,.8,texture2D(clean,q).r);' +
    'float h=haz(u);vec2 e=vec2(.012,.012*res.x/res.y);vec2 g=vec2(haz(u+vec2(e.x,0.))-haz(u-vec2(e.x,0.)),-(haz(u+vec2(0.,e.y))-haz(u-vec2(0.,e.y))));' +
    'g/=max(length(g),1e-5);vec2 s=vec2(-g.y,g.x);' +                                   // scratches light up along circles around the light
    'vec4 al=abs(vec4(s.x,dot(s,vec2(.7071,.7071)),s.y,dot(s,vec2(-.7071,.7071))));vec4 am=abs(vec4(dot(s,vec2(.9239,.3827)),dot(s,vec2(.3827,.9239)),dot(s,vec2(-.3827,.9239)),dot(s,vec2(-.9239,.3827))));al=pow(al,vec4(12.));am=pow(am,vec4(12.));' +
    'vec2 hp=gl_FragCoord.xy/dpr/mix(360.,250.,clamp(dpr-1.,0.,1.));float lines=dot(texture2D(hair,hp),al)+dot(texture2D(hair2,hp),am)+.7*dot(texture2D(hair,hp*1.61+.37),al)+.7*dot(texture2D(hair2,hp*1.61+.37),am);' +
    'float dirty=m*.34+h*(.27+1.75*lines);' +
    'float p=k.r;m=mix(m/(1.+m*5.),m,k.b);float L=mix(m,mix(dirty,m,c),p);' +
    'L+=(lin(texture2D(r0,u).r)*rim.x+lin(texture2D(r1,u).r)*rim.y)*k.b;vec3 col=vec3(L)*vec3(.965,.985,1.02)*ex;' +
    'vec3 la=texture2D(lamps,u).rgb;col+=la*la*vec3(2.2)*lamp;' +
    // the tube in your hand
    'float d=seg(gl_FragCoord.xy,tubeA,tubeB)/dpr;float core=1.-smoothstep(1.6,2.8,d);float glow=.20*exp(-d*.10)+.05*exp(-d*.022);col+=(vec3(core*3.)+vec3(.86,.94,1.)*glow)*tubeOn;' +
    'col=pow(film(col),vec3(1./2.2));float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);gl_FragColor=vec4(col+(n-.5)/110.,1.);}';
  var WIPE = HEAD + 'uniform sampler2D old,tot;uniform float k,all;void main(){vec2 u=pic(q);' +
    'float h=lin(texture2D(b0,u).r)*w.x+lin(texture2D(b1,u).r)*w.y+lin(texture2D(b2,u).r)*w.z+lin(texture2D(b3,u).r)*w.w;' +
    'float T=lin(texture2D(tot,u).r)/.12;float r=h/max(T,.02);float c=texture2D(old,q).r;gl_FragColor=vec4(max(c+k*smoothstep(.035,.11,r),all),0.,0.,1.);}';

  function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
  function make(fs) {
    var p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p);
    var o = { p: p, u: {} }, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (var i = 0; i < n; i++) { var a = gl.getActiveUniform(p, i); o.u[a.name] = gl.getUniformLocation(p, a.name); } return o;
  }
  function tx(src, fmt, repeat) {
    var x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, fmt, fmt, gl.UNSIGNED_BYTE, src); par(repeat); return x;
  }
  function par(repeat) { var w = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, w); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, w); }
  function hairs(half) { // four tiles of fine arcs, one per direction, in the four channels of one picture
    var Z = 512, out = new Uint8Array(Z * Z * 4), seed = 7 + half * 900, R = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (var k = 0; k < 4; k++) {
      var c = document.createElement('canvas'); c.width = c.height = Z; var g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, Z, Z); g.lineCap = 'round';
      for (var i = 0; i < 620; i++) {
        var a = (k + half / 2) * Math.PI / 4 + (R() - .5) * .75, x = R() * Z, y = R() * Z, len = 30 + R() * R() * 150, bend = (R() - .5) * 16, dx = Math.cos(a) * len / 2, dy = -Math.sin(a) * len / 2;
        g.strokeStyle = 'rgba(255,255,255,' + (.10 + Math.pow(R(), 5) * .55).toFixed(2) + ')'; g.lineWidth = .4 + R() * .3;
        for (var ox = -1; ox < 2; ox++) for (var oy = -1; oy < 2; oy++) { var X = x + ox * Z, Y = y + oy * Z; if (X < -95 || X > Z + 95 || Y < -95 || Y > Z + 95) continue; g.beginPath(); g.moveTo(X - dx, Y - dy); g.quadraticCurveTo(X + bend * Math.sin(a), Y + bend * Math.cos(a), X + dx, Y + dy); g.stroke(); }
      }
      var d = g.getImageData(0, 0, Z, Z).data; for (var j = 0; j < Z * Z; j++) out[j * 4 + k] = d[j * 4];
    }
    var x2 = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x2); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, Z, Z, 0, gl.RGBA, gl.UNSIGNED_BYTE, out); par(true); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return x2;
  }
  function pictures(buf, need) { // [u32 head length][head json][pictures one after another]
    var hl = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))), at = 4 + hl, list = head.n.map(function (n) { var b = new Blob([new Uint8Array(buf, at, n)], { type: 'image/webp' }); at += n; return b; });
    return { head: head, list: list };
  }
  function bitmap(b) {
    if (self.createImageBitmap) return createImageBitmap(b).catch(function () { return viaImg(b); }); return viaImg(b);
  }
  function viaImg(b) { return new Promise(function (ok, no) { var i = new Image(), u = URL.createObjectURL(b); i.onload = function () { URL.revokeObjectURL(u); ok(i); }; i.onerror = no; i.src = u; }); }

  function pick() { return innerWidth / innerHeight < 1 ? 'p' : 'w'; }
  function load() {
    view = pick(); V = VIEWS[view]; target = V.rest; t = V.rest;
    return fetch(KIT + 'light-' + view + '.bin').then(function (r) { if (!r.ok) throw 0; return r.arrayBuffer(); }).then(function (buf) {
      var P = pictures(buf); meta = P.head; N = meta.N;
      prog = make(CAR); wipe = make(WIPE); var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      tex.hair = hairs(0); tex.hair2 = hairs(1); tex.zero = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex.zero); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, 1, 1, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, new Uint8Array([0])); par();
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); size();
      tex.a = []; tex.b = [];
      var jobs = P.list.map(function (blob, i) { return { i: i, blob: blob }; });
      jobs.sort(function (x, y) { var f = function (i) { return i < 3 ? -100 + i : Math.abs((i - 3) % N - V.rest); }; return f(x.i) - f(y.i); });
      var run = function () {
        var j = jobs.shift(); if (!j) return Promise.resolve();
        return bitmap(j.blob).then(function (im) {
          var x = tx(im, j.i === 0 || j.i === 1 ? gl.RGB : gl.LUMINANCE); if (im.close) im.close();
          if (j.i === 0) tex.mask = x; else if (j.i === 1) tex.lamps = x; else if (j.i === 2) tex.tot = x; else if (j.i < 3 + N) tex.b[j.i - 3] = x; else tex.a[j.i - 3 - N] = x;
          return new Promise(function (ok) { setTimeout(ok, 0); });
        }).then(run);
      };
      return Promise.all([run(), run(), run()]);
    }).then(function () { ready = true; hero.classList.add('lit'); introT = calm ? -1 : 0; if (calm) { t = target; vel = 0; } dirty = true; loop(); });
  }
  var dpr = 1, cover = [1, 1], shift = [0, 0];
  function size() {
    var r = hero.getBoundingClientRect(), w = Math.max(1, r.width), h = Math.max(1, r.height); dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(3.4e6 / (w * h)));
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); if (!meta) return;
    var A = w / h, B = meta.w / meta.h; cover = A > B ? [1, B / A] : [A / B, 1]; shift = [0, 0];
    if (view === 'w') shift = [0, -.032];
    if (fb[0]) fb.forEach(function (f) { gl.deleteFramebuffer(f.f); gl.deleteTexture(f.t); });
    fb = [0, 1].map(function () { var x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); var W = 320, H = Math.round(320 * h / w); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); par(); var f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); gl.clearColor(done ? 1 : 0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); return { f: f, t: x, w: W, h: H }; });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  function bind(P, name, unit, x) { if (P.u[name] === undefined) return; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, x || tex.zero); gl.uniform1i(P.u[name], unit); }
  function strips(P, both) {
    var i0 = Math.floor(t) - 1, w = [], s = 0; for (var i = 0; i < 4; i++) { var d = Math.abs(i0 + i - t), v = Math.max(0, Math.min(1, 1.5 - d)); w.push(v); s += v; }
    var g = V.gain / s; gl.uniform4f(P.u.w, w[0] * g, w[1] * g, w[2] * g, w[3] * g); gl.uniform2f(P.u.cover, cover[0], cover[1]); gl.uniform2f(P.u.shift, shift[0], shift[1]);
    for (i = 0; i < 4; i++) { bind(P, 'b' + i, i, tex.b[i0 + i]); if (both) bind(P, 'a' + i, 4 + i, tex.a[i0 + i]); }
  }
  var lenK = 1, last = 0, raf = 0, dirty = true, all = 0, onscreen = true;
  function draw(dt) {
    // 1. the paint under the light gets polished
    var A = fb[cur], B = fb[1 - cur]; gl.useProgram(wipe.p); gl.bindFramebuffer(gl.FRAMEBUFFER, B.f); gl.viewport(0, 0, B.w, B.h); strips(wipe, false); bind(wipe, 'old', 4, A.t); bind(wipe, 'tot', 5, tex.tot);
    gl.uniform1f(wipe.u.k, touched ? Math.min(1, dt * 7 + Math.abs(vel) * .05) : 0); gl.uniform1f(wipe.u.all, all); gl.drawArrays(gl.TRIANGLES, 0, 3); cur = 1 - cur;
    // 2. the car
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height); gl.useProgram(prog.p); var u = prog.u; strips(prog, true);
    bind(prog, 'lamps', 8, tex.lamps); bind(prog, 'mask', 9, tex.mask); bind(prog, 'clean', 10, B.t); bind(prog, 'hair', 11, tex.hair); bind(prog, 'hair2', 12, tex.hair2); bind(prog, 'r0', 13, tex.a[V.rim[0]]); bind(prog, 'r1', 14, tex.a[V.rim[1]]); gl.uniform2f(u.rim, V.rim[2], V.rim[3]); // two faint fixed lights: the roof line and the side
    gl.uniform2f(u.res, cv.width, cv.height); gl.uniform1f(u.dpr, dpr); gl.uniform1f(u.ex, view === 'w' ? 2.6 : 2.9); gl.uniform1f(u.lamp, lampOn);
    var L = Math.min(cv.width, cv.height * 1.3) * (view === 'w' ? .30 : .42) * lenK, cx = px * cv.width, cy = (1 - py) * cv.height, dn = Math.hypot(V.dir[0], V.dir[1]), ux = V.dir[0] / dn * L, uy = -V.dir[1] / dn * L;
    gl.uniform2f(u.tubeA, cx - ux, cy - uy); gl.uniform2f(u.tubeB, cx + ux, cy + uy); gl.uniform1f(u.tubeOn, tube); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function loop(now) {
    raf = 0; if (!ready || dead) return; now = now || performance.now(); var dt = Math.min(.05, (now - last) / 1000 || .016); last = now;
    if (introT >= 0 && !touched) { introT += dt; var k = Math.min(1, introT / 4.6), e = Math.pow(Math.sin(Math.PI * (k - Math.sin(2 * Math.PI * k) / (2 * Math.PI) * .6)), 2); t = V.rest + (V.from + 3 - V.rest) * e; if (k >= 1) introT = -1; }
    else { // the tube has weight: it follows the hand a little late and settles without a bounce
      var a = slow ? (target - t) * 5 - vel * 4.6 : (target - t) * 90 - vel * 19; vel += a * dt; t += vel * dt; t = Math.max(1.01, Math.min(N - 3.01, t));
    }
    if (!touched) { tubeGoal = 1; park(); }
    tube += (tubeGoal - tube) * Math.min(1, dt * 9); lampOn += (lampGoal - lampOn) * Math.min(1, dt * (lampGoal ? 5 : 3));
    if (touched) { seen[Math.round(t)] = 1; if (!done) check(); }
    if (done && all < 1) all = Math.min(1, all + dt * .5);
    draw(dt);
    if (onscreen && (introT >= 0 || Math.abs(target - t) > .01 || Math.abs(vel) > .01 || Math.abs(tube - tubeGoal) > .01 || Math.abs(lampOn - lampGoal) > .01 || (done && all < 1) || holding)) raf = requestAnimationFrame(loop);
  }
  function park() { px = V.x0 - (V.x0 - V.x1) * (t - V.from) / (V.to - V.from); py = V.y; } // before the first touch the tube hangs where its light falls
  function wake() { if (!raf && ready && onscreen) { last = performance.now(); raf = requestAnimationFrame(loop); } }
  var holding = false, settle = 0, slow = false;
  function check() {
    var n = 0, span = 0; for (var i = V.from + 2; i <= V.to - 4; i++) { span++; if (seen[i] || seen[i - 1] || seen[i + 1]) n++; }
    hero.style.setProperty('--done', (n / span).toFixed(3));
    if (n / span > .94) finish();
  }
  function finish() { done = true; lampGoal = 1; hero.style.setProperty('--done', 1); var i = document.querySelector('.hint span'); if (i) i.textContent = i.dataset.after; if (!holding) { tubeGoal = 0; calmDown(); } hero.classList.add('done'); var h = document.getElementById('after'); if (h) h.removeAttribute('aria-hidden'); }
  function move(e) {
    var r = cv.getBoundingClientRect(); px = (e.clientX - r.left) / r.width; py = (e.clientY - r.top) / r.height;
    slow = false; if (!touched) { touched = true; vel = 0; hero.classList.add('held'); }
    var k = (V.x0 - px) / (V.x0 - V.x1); target = V.from + Math.max(0, Math.min(1, k)) * (V.to - V.from); clearTimeout(settle); settle = setTimeout(function () { target = Math.floor(target) + .5; wake(); }, 140); wake();
  }
  hero.addEventListener('pointerdown', function (e) { if (e.target.closest('a,button')) return; holding = true; tubeGoal = 1; move(e); });
  hero.addEventListener('pointermove', function (e) { if (e.pointerType === 'mouse' || holding) { tubeGoal = e.target.closest('a,button') ? 0 : 1; move(e); } });
  function calmDown() { if (done) { clearTimeout(settle); settle = setTimeout(function () { slow = true; target = V.rest + 4; wake(); }, 700); } }
  function up(e) { if (!holding) return; holding = false; if (e.pointerType !== 'mouse' && done) { tubeGoal = 0; calmDown(); } wake(); }
  addEventListener('pointerup', up); addEventListener('pointercancel', up); hero.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && done) { tubeGoal = 0; calmDown(); wake(); } });
  hero.addEventListener('keydown', function (e) { if (e.target !== cv) return; var d = e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? 2 : e.key === 'ArrowRight' || e.key === 'ArrowDown' ? -2 : 0; if (!d) return; e.preventDefault(); touched = true; hero.classList.add('held'); target = Math.max(V.from, Math.min(V.to, target + d)); wake(); });
  new IntersectionObserver(function (es) { onscreen = es[0].isIntersecting; if (onscreen) wake(); }).observe(hero);
  var rt; addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { if (!ready) return; if (pick() !== view) { location.reload(); return; } var w = hero.clientWidth; if (Math.round(w * dpr) === cv.width && Math.abs(hero.clientHeight * dpr - cv.height) < 4) return; size(); wake(); }, 160); });
  cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); dead = true; hero.classList.remove('lit'); });
  window.__car = function (x) { if (x > .5) { window.LowSun.set({ clean: 1, lamp: 1, t: V.rest }); hero.classList.add('done'); } };
  window.LowSun = { set: function (o) { if (o.t !== undefined) { target = t = o.t; vel = 0; introT = -1; } if (o.clean !== undefined) { all = o.clean; done = o.clean >= 1; } if (o.lamp !== undefined) lampOn = lampGoal = o.lamp; if (o.tube) { tube = tubeGoal = 1; px = o.tube[0]; py = o.tube[1]; } else if (o.park) { tube = tubeGoal = 1; park(); lenK = o.park; px = (px - .5) * lenK + .5; } else tube = tubeGoal = 0; draw(0); }, ready: function () { return ready; }, rest: function () { return V.rest; }, state: function () { return { t: t, done: done, lamp: lampOn }; } };
  load().catch(function (e) { dead = true; hero.classList.add('flat'); if (window.console) console.warn('light: the still picture stays', e && e.message); });
})();
