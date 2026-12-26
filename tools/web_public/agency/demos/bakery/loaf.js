/* Third Rise's hero: one loaf, drawn by maths (a small ray marcher), baked by the slider. It only draws when the slider or the loaf moves. */
(function () {
  'use strict';
  var $ = function (i) { return document.getElementById(i); }, inp = $('bake'), host = $('loaf'), calm = window.site.calm, want = +inp.value, now = want, yaw = -.42, goal = -.42, dirty = true, run = false, last = 0;
  var SAY = [[0, 'Shaped, floured, cut once with a blade.'], [5, 'Steam on. The cut starts to open.'], [12, 'Oven spring: it will not get taller than this.'], [20, 'Steam off. The crust sets.'], [28, 'Color. Now it smells like the street outside.'], [36, 'Knock on the bottom: hollow means done.'], [44, 'Some people ask for it this dark. We save them one.']];
  function words() { var m = +inp.value, s = SAY.filter(function (x) { return m >= x[0]; }).pop(); $('min').textContent = Math.round(m) + ' min'; if ($('say').textContent !== s[1]) $('say').textContent = s[1]; inp.setAttribute('aria-valuetext', Math.round(m) + ' minutes. ' + s[1]); }
  inp.addEventListener('input', function () { want = +inp.value; words(); kick(); }); words();
  var cv = document.createElement('canvas'), gl = cv.getContext('webgl', { alpha: false, antialias: false, preserveDrawingBuffer: true }), kick = function () { };
  if (!gl) { window.site.still(host); return; }
  var FS = `precision highp float; uniform vec2 R; uniform float B, Y; uniform vec3 bg;
float h(vec3 p){ p = fract(p * .3183 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float n(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fb(vec3 p){ return n(p) * .5 + n(p * 2.1) * .27 + n(p * 4.3) * .14 + n(p * 8.7) * .07; }
mat2 r2(float a){ float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float rise, open_, bake;
/* the cut runs along the loaf in a slow curve; x = across it, y = along */
vec2 cut(vec3 p){ return vec2(p.z - .3 + .12 * sin(p.x * 1.35 + .5) + .016 * n(vec3(p.x * 8., 0., 2.)), p.x); }
float wide(float x){ return mix(.012, .19, open_) * smoothstep(1.02, .3, abs(x)) + .004; }
float loaf(vec3 p){ vec3 q = p; float ht = mix(.5, .72, rise); vec3 e = vec3(mix(1.2, 1.24, rise), ht, mix(.98, .9, rise)); q.y -= ht * .5; q.y = q.y < 0. ? q.y * 1.55 : q.y;
  float d = (length(q / e) - 1.) * min(length(q / e) * ht + .12, 1.) * .8; vec2 c = cut(p); float al = smoothstep(1.02, .55, abs(c.y)), up = smoothstep(.15, .42, p.y), W = wide(c.y), a = c.x / W;
  d += al * up * mix(.03, .085, open_) * smoothstep(1.3, .5, abs(a));
  d -= al * up * open_ * .075 * smoothstep(-2.6, -1.25, a) * smoothstep(-.75, -1.25, a);
  d -= al * up * open_ * .035 * exp(-pow((c.x - W * 1.7) / .13, 2.));
  d += (fb(p * 3.) - .5) * .035 * mix(.5, 1., bake) + (n(p * 26.) - .5) * .006 * bake; return d; }
float map(vec3 p){ float b = length(p - vec3(0., .3, 0.)) - 1.35; if (b > .25) return min(b, p.y + .02); return min(loaf(p), p.y + .02); }
vec3 nrm(vec3 p){ vec2 e = vec2(.004, 0.); return normalize(vec3(map(p + e.xyy) - map(p - e.xyy), map(p + e.yxy) - map(p - e.yxy), map(p + e.yyx) - map(p - e.yyx))); }
float sha(vec3 o, vec3 d){ float t = .04, r = 1.; for (int i = 0; i < 22; i++) { float x = map(o + d * t); r = min(r, 9. * x / t); t += clamp(x, .03, .2); if (r < .01 || t > 3.) break; } return clamp(r, 0., 1.); }
void main(){ float b = B / 50.; rise = smoothstep(.02, .3, b); open_ = smoothstep(.04, .34, b); bake = smoothstep(.22, .95, b);
  vec2 u = (gl_FragCoord.xy * 2. - R) / min(R.x * .86, R.y); vec3 ro = vec3(0., 2.35, 3.2), ta = vec3(0., .3, 0.), f = normalize(ta - ro), s = normalize(cross(f, vec3(0,1,0))), v = cross(s, f), rd = normalize(f * 2.95 + s * u.x + v * u.y);
  ro.xz *= r2(Y); rd.xz *= r2(Y); float t = 2., x; bool hit = false; for (int i = 0; i < 90; i++) { x = map(ro + rd * t); if (x < .0015 * t) { hit = true; break; } t += x * .75; if (t > 9.) break; }
  vec3 col = bg; float glow = smoothstep(0., .2, b);
  if (hit) { vec3 p = ro + rd * t, N = nrm(p); vec3 L = vec3(-.55, .95, .35), L2 = vec3(.9, .28, -.55); L.xz *= r2(Y); L2.xz *= r2(Y); L = normalize(L); L2 = normalize(L2);
    float ao = clamp(map(p + N * .14) / .14, 0., 1.) * .5 + clamp(map(p + N * .4) / .4, 0., 1.) * .5, sh = sha(p + N * .01, L);
    if (p.y < .0) { float r = length(p.xz); vec3 st = vec3(.105, .115, .125) * (.7 + .5 * fb(vec3(p.xz * 7., 1.))); col = st * (max(dot(N, L), 0.) * sh * 1.7 + .32 * ao) + vec3(.6, .2, .08) * .09 * glow * ao; col += vec3(.75) * smoothstep(.62, .8, n(vec3(p.xz * 34., 4.))) * smoothstep(1.75, 1.05, r) * .09; col = mix(col, bg, smoothstep(1.25, 2.9, r)); }
    else { vec2 c = cut(p); float W = wide(c.y), al = smoothstep(1.02, .7, abs(c.y)) * smoothstep(.15, .4, p.y), aa = c.x / W, in_ = al * smoothstep(1.05, .8, abs(aa)), ear = al * open_ * smoothstep(-2.1, -1.35, aa) * smoothstep(-.8, -1.1, aa), f1 = fb(p * 4.5);
      vec3 raw = vec3(.78, .7, .57), tan_ = vec3(.32, .155, .058), brn = vec3(.125, .048, .019), blk = vec3(.04, .015, .009); float k = bake * 1.18 + (f1 - .5) * .4 * bake + ear * .45 * bake - in_ * .5 * bake;
      vec3 cr = mix(raw, tan_, smoothstep(.02, .45, k)); cr = mix(cr, brn, smoothstep(.45, .95, k)); cr = mix(cr, blk, smoothstep(1.02, 1.5, k)); cr = mix(cr, vec3(.66, .44, .22), in_ * open_ * .62 * (1. - smoothstep(.75, 1.1, bake)));
      cr *= 1. - smoothstep(.62, .74, n(p * 19.)) * bake * (1. - in_) * .2;
      vec2 o = p.xz * vec2(.74, 1.); float rr = length(o), ring = smoothstep(.45, .95, sin(rr * 62. + n(p * 4.) * 1.2)), fl = ring * smoothstep(.3, .7, fb(p * 9. + 3.)) * smoothstep(.1, .35, p.y) * smoothstep(.3, .6, rr) * (1. - in_) * (1. - ear) * smoothstep(1.2, 2.2, abs(aa));
      fl = max(fl,   .24 * smoothstep(.42, .72, fb(p * 14.)) * (1. - in_) * (1. - ear)); cr = mix(cr, vec3(.82, .78, .72), fl * mix(.7, .5, bake)); cr *= mix(1., .7 + .5 * n(vec3(p.x * 7., p.y * 34., p.z * 34.)), in_ * open_);
      float df = max(dot(N, L), 0.) * sh, wr = max(dot(N, L) * .5 + .5, 0.), e2 = max(dot(N, L2), 0.); vec3 H = normalize(L - rd);
      col = cr * (vec3(1.0, .95, .88) * 2.6 * df + vec3(.3, .34, .4) * ao * (N.y * .4 + .6) + vec3(1., .42, .14) * (.4 * e2 + .1 * (1. - N.y)) * glow * ao + vec3(.5, .25, .1) * wr * .18);
      col += vec3(1., .9, .75) * pow(max(dot(N, H), 0.), 38.) * .16 * bake * sh * (1. - fl); }
    col = col * (2.51 * col + .03) / (col * (2.43 * col + .59) + .14); col = pow(col, vec3(1. / 2.2)); if (p.y < 0.) col = mix(col, bg, smoothstep(1.4, 2.7, length(p.xz))); }
  gl_FragColor = vec4(col, 1.); }`;
  function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(o)); return null; } return o; }
  var p = gl.createProgram(), a = sh(gl.VERTEX_SHADER, 'attribute vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }'), b = sh(gl.FRAGMENT_SHADER, FS); if (!a || !b) { window.site.still(host); return; }
  gl.attachShader(p, a); gl.attachShader(p, b); gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(p, 0, 'p'); gl.vertexAttribPointer(gl.getAttribLocation(p, 'p'), 2, gl.FLOAT, false, 0, 0);
  var U = function (n) { return gl.getUniformLocation(p, n); }, uR = U('R'), uB = U('B'), uY = U('Y'), ub = U('bg'), on = true, w = 0, hgt = 0;
  cv.setAttribute('aria-hidden', 'true'); host.append(cv);
  function size(q) { var k = 2 * q, W = Math.round(w * k), H = Math.round(hgt * k); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; } }
  var q = .5; /* half resolution while it moves (less on a slow phone), full resolution for the last frame */
  function tick(t) { run = false; if (!on || document.hidden || !w) { last = 0; return; } var gap = last ? t - last : 0, dt = Math.min(.05, last ? gap / 1000 : .016); last = t; var k = calm ? 1 : Math.min(1, dt * 6); now += (want - now) * k; yaw += (goal - yaw) * Math.min(1, dt * 9); var go = Math.abs(want - now) > .05 || Math.abs(goal - yaw) > .002; if (!go) { now = want; }
    if (go && gap > 45 && q > .26) q -= .04; size(go ? q : 1); gl.viewport(0, 0, cv.width, cv.height); gl.uniform2f(uR, cv.width, cv.height); gl.uniform1f(uB, now); gl.uniform1f(uY, yaw); var c = getComputedStyle(host.parentNode).backgroundColor.match(/\d+/g); gl.uniform3f(ub, c[0] / 255, c[1] / 255, c[2] / 255); gl.drawArrays(gl.TRIANGLES, 0, 3); host.classList.add('on'); if (go) kick(); else last = 0; }
  kick = function () { if (!run) { run = true; requestAnimationFrame(tick); } };
  var G = null; cv.addEventListener('pointerdown', function (e) { G = [e.pointerId, e.clientX]; cv.setPointerCapture(e.pointerId); }); cv.addEventListener('pointermove', function (e) { if (G && G[0] === e.pointerId) { goal += (e.clientX - G[1]) * -.009; G[1] = e.clientX; kick(); } }); ['pointerup', 'pointercancel'].forEach(function (x) { cv.addEventListener(x, function () { G = null; }); });
  cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); on = false; window.site.still(host); });
  new ResizeObserver(function () { w = host.clientWidth; hgt = host.clientHeight; kick(); }).observe(host); new IntersectionObserver(function (e) { on = e[e.length - 1].isIntersecting; if (on) kick(); }).observe(host); document.addEventListener('visibilitychange', kick); window.addEventListener('site:theme', function () { setTimeout(kick, 30); });
  /* once: it bakes itself, then it is yours */
  if (!calm && !/[?&]still/.test(location.search)) { now = 0; var m = 0; want = 0; setTimeout(function () { if (!want) { want = +inp.value; kick(); } }, 600); }
})();
