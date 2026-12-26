/* Halden's hero: a cut through the skin, drawn by a small shader (no photo, no library). The depth scale is squeezed: the thin top layer gets room.
 * Depths are typical textbook figures: epidermis about 0.1 mm, dermis to about 2 mm, fat below it, small face muscles from about 4 mm. */
(function () {
  'use strict';
  var $ = function (i) { return document.getElementById(i); }, host = $('skin'), calm = window.site.calm;
  /* id, name, y in the picture 0..1, depth, text, feel, after, price */
  var T = [
    ['Hydrating facial', .17, 'the surface', 'Water and light acids on the outermost cells. It cleans and plumps the top; nothing underneath changes.', 'A cool, wet brush', 'Go back to work', 120],
    ['Light peel', .245, '0.06 mm', 'Loosens the oldest cells of the top layer so they come off over a few days. Helps with dullness and uneven tone.', 'Warm, then prickly, for minutes', 'Flaking for 3 to 5 days', 150],
    ['Microneedling', .47, '0.5 to 1.5 mm', 'Very fine needles make tiny channels into the dermis. The skin repairs them and builds collagen over the next weeks.', 'Sandpaper, with numbing cream on', 'Red for 1 to 2 days', 290],
    ['Laser hair removal', .585, '1 to 4 mm', 'Light is taken up by the dark color in the hair and heats the root. Works best on dark hair, and it takes several visits.', 'A rubber band snap', 'No sun for 2 weeks', 110],
    ['Filler', .68, '1 to 4 mm', 'A gel placed under a fold or into a lip to hold it up. The usual kind can be dissolved again if you do not like it.', 'A pinch, then pressure', 'Swelling for 2 to 7 days', 640],
    ['Wrinkle relaxer', .9, '3 to 6 mm', 'A tiny dose tells a small muscle to rest, so the line above it folds less. It wears off after about three to four months.', 'A few quick pinches', 'No gym today', 260]
  ];
  var sel = 2, y = T[2][1], amt = 1, mode = 2, clock = 0, on = true, run = false, last = 0, kick = function () { }, ln = $('ln'), chips = $('chips');
  function place() { var h = host.clientHeight; ln.style.setProperty('--y', T[sel][1] * h + 'px'); ln.classList.toggle('up', T[sel][1] < .3); [].forEach.call(host.querySelectorAll('.lay'), function (e) { e.style.top = (e.dataset.y / 100 * h + (e.dataset.y < 10 ? h * .15 : 0)) + 'px'; }); }
  function show(i, quiet) {
    sel = i; var t = T[i]; [].forEach.call(chips.children, function (b, k) { b.setAttribute('aria-pressed', k === i); });
    $('mm').textContent = t[2]; $('nm').textContent = t[0]; $('ds').textContent = t[3]; $('dp').textContent = t[2]; $('fl').textContent = t[4]; $('af').textContent = t[5]; $('pr').textContent = '$' + t[6]; $('bk').setAttribute('data-book', t[0] + ', consultation first'); place();
    if (!quiet) { mode = i; amt = calm ? 1 : 0; } kick();
  }
  T.forEach(function (t, i) { var b = document.createElement('button'); b.type = 'button'; b.textContent = t[0]; b.addEventListener('click', function () { show(i); }); chips.append(b); });
  show(2, true); new ResizeObserver(function () { place(); }).observe(host);

  var cv = document.createElement('canvas'), gl = cv.getContext('webgl', { alpha: false, antialias: false, preserveDrawingBuffer: true }); if (!gl) { window.site.still(host); return; }
  var FS = `precision highp float; uniform vec2 R; uniform float M, A; uniform vec3 bg;
float h(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n(vec2 x){ vec2 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1,0)), f.x), mix(h(i + vec2(0,1)), h(i + vec2(1,1)), f.x), f.y); }
float fb(vec2 p){ return n(p) * .55 + n(p * 2.1 + 7.) * .28 + n(p * 4.4 + 3.) * .17; }
vec3 vor(vec2 p){ vec2 i = floor(p), f = fract(p); float a = 9., b = 9., id = 0.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = vec2(float(x), float(y)); float k = h(i + g); vec2 o = g + .5 + .36 * sin(vec2(k, h(i + g + 9.)) * 6.28) - f; float d = length(o); if (d < a) { b = a; a = d; id = k; } else if (d < b) b = d; } return vec3(a, b - a, id); }
float seg(vec2 p, vec2 a, vec2 b){ vec2 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0., 1.)); }
void main(){ vec2 uv = gl_FragCoord.xy / R; float asp = R.x / R.y; vec2 p = vec2(uv.x * asp, 1. - uv.y); float px = 1. / R.y; vec3 c;
  float X = p.x - asp * .5; /* centre-based so the same story sits in the middle at any width */
  float dimple = 0.; if (M < 5.5 && M > 4.5) dimple = .012 * exp(-X * X * 30.) * (1. - A); float plump = (M > 3.5 && M < 4.5) ? .022 * A * exp(-X * X * 9.) : 0.;
  float top = .172 + .010 * sin(X * 7.) + .006 * sin(X * 19. + 1.) + .004 * n(vec2(X * 40., 1.)) + dimple - plump;
  float hor = top + .018 + .006 * n(vec2(X * 16., 4.)), ret = top + .105 + .020 * sin(X * 34. + 2.5 * n(vec2(X * 5., 8.))) + .012 * n(vec2(X * 24., 2.)), fat = .655 + .024 * sin(X * 6. + 1.) + .03 * n(vec2(X * 7., 3.)) - plump * .5, mus = .845 + .014 * sin(X * 5.) + .012 * n(vec2(X * 9., 6.));
  vec3 air = mix(bg, mix(bg, vec3(.62, .84, .82), .28), smoothstep(0., .17, p.y));
  if (p.y < top) { c = air; }
  else if (p.y < ret) { float k = (p.y - top) / (ret - top); vec2 q = vec2(X * 42., (p.y - top) * mix(330., 74., smoothstep(.0, .55, k))); q.x += floor(q.y) * .5; vec3 v = vor(q * vec2(1., .62)); vec3 a = mix(vec3(.965, .80, .72), vec3(.80, .47, .43), k);
    c = a * (.94 + .1 * v.z); c = mix(c, a * .80, smoothstep(.12, .02, v.y) * .55); float nu = smoothstep(.22, .15, v.x) * smoothstep(.22, .5, k); c = mix(c, vec3(.56, .27, .34), nu * .6);
    if (p.y < hor) { float fl = sin((p.y - top) * 900. + n(vec2(X * 20., p.y * 100.)) * 7.); c = mix(vec3(.985, .91, .85), vec3(.93, .77, .69), smoothstep(-.3, .9, fl) * .6); } }
  else if (p.y < fat) { float k = (p.y - ret) / (fat - ret); vec2 w = vec2(fb(p * 5. + 3.), fb(p * 5. + 11.)); vec2 q = vec2(X * 3. + w.x * 1.5, p.y * 17. + w.y * 5.); float f1 = abs(sin(q.y * 2.2 + sin(q.x * 3.) * 1.4 + w.x * 6.)); float f2 = abs(sin((q.x * 1.8 + q.y * 1.1) * 2.1 + w.y * 7.));
    c = mix(vec3(.93, .69, .64), vec3(.90, .60, .56), k); c = mix(c, vec3(.985, .84, .79), smoothstep(.55, 1., f1) * .5); c = mix(c, vec3(.80, .47, .46), smoothstep(.86, 1., f2) * .28); c *= .97 + .06 * n(p * 90.); }
  else if (p.y < mus) { vec3 v = vor(vec2(X * 13., p.y * 13.) + .25 * n(p * 9.)); float r = 1. - v.x; c = mix(vec3(.95, .82, .68), vec3(.995, .925, .82), smoothstep(.25, .95, r)); c = mix(c, vec3(.88, .64, .55), smoothstep(.11, .02, v.y)); c += .10 * smoothstep(.2, 0., length(v.xy - vec2(.18, .3))); }
  else { float f = sin(p.y * 250. + 9. * fb(vec2(X * 1.6, p.y * 9.))); c = mix(vec3(.70, .30, .30), vec3(.84, .45, .42), f * .5 + .5); c *= .92 + .1 * sin(X * 260. + f * 2.) * .5 + .05; }
  /* small vessels in the dermis */
  if (p.y > ret && p.y < mus) { for (int i = 0; i < 3; i++) { float I = float(i), yy = .56 + .05 * I + .03 * sin(X * (4. + I) + I * 2.) + .012 * sin(X * 17. + I); float d = abs(p.y - yy); vec3 vc = i == 1 ? vec3(.44, .47, .66) : vec3(.80, .22, .24); c = mix(c, vc, smoothstep(.0075, .0045, d) * .8); c += .12 * smoothstep(.003, .0, abs(p.y - yy + .002)) * step(p.y, mus); }
    float cell = floor(X * 9. + .5), lx = X - cell / 9., hh = h(vec2(cell, 4.)); float d = abs(lx - .006 * sin(p.y * 50. + hh * 6.)); if (p.y < .575 && p.y > ret - .015 + .02 * hh) c = mix(c, vec3(.83, .27, .28), smoothstep(.0042, .002, d) * .7); }
  /* hairs: a shaft that comes out, and its root */
  for (int i = -4; i <= 4; i++) { float fx = float(i) * .52 + .23; vec2 a = vec2(fx + .11, .02), b = vec2(fx, .60); float d = seg(vec2(X, p.y), a, b); float sh = .013, live = 1.; bool laser = M > 2.5 && M < 3.5; float zap = laser ? A : 0.; if (p.y > top) { c = mix(c, vec3(.88, .60, .53), smoothstep(sh + px, sh, d) * .95); c = mix(c, vec3(.70, .38, .36), smoothstep(px * 2., 0., abs(d - sh)) * .6); }
    float bd = length((vec2(X, p.y) - b - vec2(0., .012)) * vec2(1., .72)); c = mix(c, vec3(.78, .42, .40), smoothstep(.030, .026, bd)); c = mix(c, vec3(.52, .24, .26), smoothstep(.016, .012, bd)); float cutY = laser ? mix(.0, top - .002, smoothstep(0., .4, A)) : 0.; if (p.y > cutY) c = mix(c, mix(p.y < top && bg.x < .4 ? vec3(.62, .5, .45) : vec3(.23, .15, .14), vec3(.66, .5, .46), zap * .85), smoothstep(.0052, .0035, d));
    if (laser) { float g = exp(-bd * bd * 700.) * sin(min(A, 1.) * 3.1416) + exp(-bd * bd * 900.) * .35 * A; c = mix(c, vec3(1., .96, .9), clamp(g, 0., 1.)); } }
  /* the light of the laser, coming down */
  if (M > 2.5 && M < 3.5) { float bm = smoothstep(.46, .40, abs(X)) * smoothstep(.62, .1, p.y) * sin(min(A, 1.) * 3.1416); c = mix(c, vec3(.60, 1., .93), bm * .55); }
  if (M < .5) { float lvl = top - .034 * smoothstep(0., .5, A) * smoothstep(1.2, .55, abs(X)); if (p.y < top && p.y > lvl) { c = mix(vec3(.62, .88, .89), vec3(.80, .96, .95), smoothstep(lvl + .012, lvl, p.y)); c += .25 * smoothstep(.004, 0., abs(p.y - lvl - .004)); } if (p.y >= top && p.y < ret) c = mix(c, c * vec3(.86, 1.02, 1.05) + .03, A * smoothstep(ret, top, p.y) * smoothstep(1.2, .5, abs(X)) * .9); for (int i = 0; i < 9; i++) { float I = float(i), dx = (h(vec2(I, 1.)) - .5) * 1.4, dy = top - .05 - .10 * h(vec2(I, 5.)) * (1. - .0 * A); float d = length(vec2(X - dx, p.y - dy)) - .007 - .006 * h(vec2(I, 3.)); c = mix(c, vec3(.60, .87, .88), smoothstep(px * 2., 0., d) * A); c = mix(c, vec3(1.), smoothstep(.004, .002, length(vec2(X - dx + .003, p.y - dy + .003))) * A); } }
  if (M > .5 && M < 1.5) { float lim = top + .085 * A + .008 * n(vec2(X * 30., 2.)); float w = smoothstep(1.15, .9, abs(X)); if (p.y > top && p.y < lim) c = mix(c, mix(vec3(1., .985, .95), vec3(.78, .95, .90), (p.y - top) / .09), .72 * w); for (int i = 0; i < 12; i++) { float I = float(i), dx = (h(vec2(I, 21.)) - .5) * 1.9, dy = top - .015 - .09 * h(vec2(I, 25.)) * A; vec2 q = vec2(X - dx, p.y - dy); float an = h(vec2(I, 2.)) * 3.; q = mat2(cos(an), -sin(an), sin(an), cos(an)) * q; float d = max(abs(q.x) - .017, abs(q.y - q.x * q.x * 14.) - .0035); c = mix(c, vec3(.93, .75, .67), smoothstep(px * 2., 0., d) * smoothstep(.1, .4, A)); } }
  if (M > 1.5 && M < 2.5) { float gx = X / .075, id = floor(gx + .5), lx = (gx - id) * .075; if (abs(id) < 6.5) { float dn = top + (.30 + .015 * h(vec2(id, 9.))) * smoothstep(0., 1., A * 1.25 - .02 * abs(id)); float hw = .0105 * (1. - .75 * clamp((p.y - top) / .32, 0., 1.)); if (p.y > top - .001 && p.y < dn) { float d = abs(lx) - hw; c = mix(c, vec3(1., .955, .91), smoothstep(px * 1.5, 0., d)); c = mix(c, vec3(.79, .33, .33), smoothstep(.004, 0., abs(d)) * .55); } float glw = exp(-pow(length(vec2(lx, (p.y - dn) * .8)) / .030, 2.)); if (p.y > top) c = mix(c, vec3(1., .90, .80), glw * .75 * A); } }
  if (M > 3.5 && M < 4.5) { vec2 q = vec2(X, p.y - .665); float r = length(q * vec2(.42, 1.25)) - .085 * sqrt(A) - .010 * sin(atan(q.y, q.x) * 5.) - .014 * (n(q * 14.) - .5); float in_ = smoothstep(px * 2., 0., r); vec3 gel = mix(vec3(.66, .90, .89), vec3(.90, .985, .975), smoothstep(-.09, .0, r) * .6 + smoothstep(.02, -.07, q.y) * .4); c = mix(c, gel, in_ * .9 * step(.02, A)); c += in_ * .35 * exp(-pow(length((q - vec2(-.07, -.038)) * vec2(1., 2.4)) / .035, 2.)); c = mix(c, vec3(.35, .66, .66), smoothstep(px * 3., 0., abs(r)) * .5 * step(.02, A)); }
  if (M > 4.5) { if (p.y > mus) { float g = exp(-X * X * 7.) * A; float f = sin(p.y * 250. + 9. * fb(vec2(X * 1.6, p.y * 9.))); c = mix(c, mix(vec3(.80, .66, .72), vec3(.93, .82, .83), f * .5 + .5), g * .85); } for (int i = -1; i <= 1; i++) { float nx = float(i) * .2; vec2 e = vec2(nx, .905); vec2 s = e + vec2(.05, -.93); float d = seg(vec2(X, p.y), e + (s - e) * (1. - smoothstep(0., .45, A)) , s); float vis = smoothstep(1., .75, A); c = mix(c, vec3(.55, .62, .64), smoothstep(.0042, .0028, d) * vis); float dr = length(vec2(X, p.y) - e) - .02 * smoothstep(.4, 1., A); c = mix(c, vec3(.88, .98, .97), smoothstep(px * 2., 0., dr) * .85 * step(.4, A)); } }
  float sh2 = smoothstep(.02, .0, p.y - top) * step(top, p.y); c += .05 * sh2; c = mix(c, c * vec3(.90, .86, .87), smoothstep(.45, 1.05, abs(uv.x - .5) * 2.) * step(top, p.y) * .5);
  if (p.y > top) c = mix(c, vec3(.95, .86, .82), .13); gl_FragColor = vec4(c, 1.); }`;
  function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(o)); return null; } return o; }
  var p = gl.createProgram(), a = sh(gl.VERTEX_SHADER, 'attribute vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }'), b = sh(gl.FRAGMENT_SHADER, FS); if (!a || !b) { window.site.still(host); return; }
  gl.attachShader(p, a); gl.attachShader(p, b); gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); var L = gl.getAttribLocation(p, 'p'); gl.enableVertexAttribArray(L); gl.vertexAttribPointer(L, 2, gl.FLOAT, false, 0, 0);
  var U = {}; ['R', 'M', 'A', 'bg'].forEach(function (n) { U[n] = gl.getUniformLocation(p, n); }); cv.setAttribute('aria-hidden', 'true'); host.prepend(cv); host.prepend(host.querySelector('img'));
  function tick(t) { run = false; if (!on || document.hidden || !host.clientWidth) { last = 0; return; } var dt = Math.min(.05, last ? (t - last) / 1000 : .016); last = t; amt = Math.min(1, amt + dt / 1.15); var k = Math.min(devicePixelRatio || 1, 2), W = Math.round(host.clientWidth * k), H = Math.round(host.clientHeight * k); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    gl.viewport(0, 0, W, H); gl.uniform2f(U.R, W, H); gl.uniform1f(U.M, mode); var c = getComputedStyle(document.body).backgroundColor.match(/\d+/g); gl.uniform3f(U.bg, c[0] / 255, c[1] / 255, c[2] / 255); gl.uniform1f(U.A, 1 - Math.pow(1 - amt, 2.2)); gl.drawArrays(gl.TRIANGLES, 0, 3); host.classList.add('on'); if (amt < 1) kick(); else last = 0; }
  kick = function () { if (!run) { run = true; requestAnimationFrame(tick); } };
  cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); on = false; window.site.still(host); });
  new ResizeObserver(kick).observe(host); new IntersectionObserver(function (e) { on = e[e.length - 1].isIntersecting; if (on) kick(); }).observe(host); document.addEventListener('visibilitychange', kick); window.addEventListener('site:theme', function () { setTimeout(kick, 30); });
  if (!calm && !/[?&]still/.test(location.search)) amt = 0; kick();
})();
