/* Hard rain on a sound roof: every shingle sheds it. */
export default { id: 'rain', name: 'Rain on the roof', loop: 5, still: .3, material: 'Roof',
  frame: { full: [0, 0, .85], wide: [0, 0, .9], tall: [0, 0, .85], fullTall: [0, 0, .9] },
  looks: {
    slate: { name: 'Slate', c: ['#0a0f15', '#46545f', '#7b8c99', '#e4f0ff'], v: [0, 1, 0, 0] },
    char: { name: 'Charcoal', c: ['#08090b', '#2b2d31', '#5d626b', '#edf3ff'], v: [0, 1, 0, 0] },
    clay: { name: 'Clay tile', c: ['#170b08', '#8f3b22', '#c76a48', '#ffeee4'], v: [1, 1, 0, 0] },
    green: { name: 'Moss green', c: ['#07120f', '#2f5145', '#6d9886', '#eafff6'], v: [0, 1, 0, 0] } },
  glsl: `
vec3 tile(vec2 q, out vec2 l, out float lift, out float id){ float W = uV.x > .5 ? .50 : .62, Hh = .46; float r = floor(q.y / Hh); float x = q.x + mod(r, 2.) * W * .5 + (h1(r + 600.) - .5) * .06; float cx = floor(x / W); id = cx * 13. + r * 101. + 9000.; float fy = q.y - r * Hh; float cut = (h1(id) - .5) * .045; l = vec2(x - (cx + .5) * W, fy - cut); lift = fy / Hh; return vec3(W, Hh, 0.); }
float rings(vec2 q, float sc, float sd, out vec2 g){ g = vec2(0.); float s = 0.; vec2 z = q * sc, i = floor(z); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 c = i + vec2(x, y); float k = 2. + floor(h2(c + sd) * 3.), a = fract(uP * k + h2(c + sd + 50.)); float cyc = floor(uP * k + h2(c + sd + 50.)); cyc = mod(cyc, k); vec2 o = c + .5 + (vec2(h3(vec3(c + sd, cyc + 3.)), h3(vec3(c + sd, cyc + 40.))) - .5) * .7; vec2 v = z - o; float l = length(v), R = a * .62, f = l - R; float e = exp(-f*f*700.) * (1. - a) * (1. - a) * smoothstep(0., .05, a); g += v / max(l, .01) * e * sin(f * 60.); s += e * .5 + smoothstep(.06, .0, l) * smoothstep(.10, .0, a) * 3.; } return s; }
vec3 film(vec2 p){
  vec3 ro = vec3(0., 1.9, 2.3), ww = normalize(vec3(0., .0, -.62) - ro), uu = vec3(1., 0., 0.), vv = cross(uu, ww), rd = normalize(p.x*uu + p.y*vv + 2.1*ww); rd.y = min(rd.y, -.06); vec3 P = ro - rd * ro.y / rd.y; vec3 sk = uA * 1.3 + uL * (.05 + .16 * fb(p * vec2(.9, 1.8) + vec2(3. , 0.)) * smoothstep(-.2, 1.2, p.y)); vec2 q = vec2(P.x, -P.z) ; q = rot(.10) * q; vec2 l; float lift, id; vec3 S = tile(q, l, lift, id);
  float W = S.x, H = S.y; float sx = W * .5 - abs(l.x), low = l.y; vec3 n = vec3((h1(id + 5.) - .5) * .10, 1., .16 + (h1(id + 8.) - .5) * .10); float tex = fb(q * vec2(9., 22.) + id * 3.), t2 = fb(q * vec2(9., 22.) + id * 3. + vec2(.12, 0.)), t3 = fb(q * vec2(9., 22.) + id * 3. + vec2(0., .2)); 
  if (uV.x > .5) { float u = l.x / (W * .5); n.x += u * 1.15; n = normalize(n); } n.x += (tex - t2) * 1.5; n.z -= (tex - t3) * 1.5;
  float gap = smoothstep(.004, .016, sx), edge = smoothstep(.0, .014, low); float shadow = smoothstep(.0, .12, H - (low + .0)) ; vec3 al = mix(uB * .55, uC, tex * .75) * (.62 + .7 * h1(id + 2.)); 
  vec2 g1, g2; float s1 = rings(q, 5., 20., g1), s2 = rings(q + 7.3, 8.5, 70., g2); n.xz += (g1 + g2 * .7) * .75;
  /* water running down each shingle */
  float rv = 0.; { float k = floor(q.x * 9.), xo = (h1(k + 777.) - .5) * .06 + .02 * sin(q.y * 7. + k); float xx = fract(q.x * 9.) - .5 + xo * 4.; float yy = q.y * 1.0 + uP * (4. + 2. * floor(h1(k + 70.) * 2.)); float pk = pn(vec3(k * 3., yy * 1., 5.), vec3(4096., 2., 64.)); float d = exp(-xx*xx * 60.) * smoothstep(.45, .8, pk); rv = d * step(.35, h1(k + 40.)); n.x += -xx * d * 9.; }
  n = normalize(n); vec3 L = normalize(vec3(-.45, .62, -.75)), rf = reflect(rd, n); float df = sat(dot(n, L)); vec3 c = al * (uL * df * .75 + uA * 2.6); float fr = .04 + .96 * pow(1. - sat(dot(n, -rd)), 5.); float sky = smoothstep(-.1, .9, rf.y) * (.35 + .65 * smoothstep(.2, -1., rf.z)); c += uL * sky * (fr * 1.1 + .035); c += uL * pow(sat(dot(rf, L)), 30.) * .38; c += uL * (s1 * .30 + s2 * .18 + rv * .10);
  c *= mix(.15, 1., gap) * mix(.10, 1., edge) * mix(.42, 1., shadow); c += uL * .30 * uC * smoothstep(.030, .014, low) * edge * gap;
  { float rg = 2.42, a = abs(q.y - rg); float cap = smoothstep(.17, .15, a); float cl = fract(q.x / .5 + .2); vec3 cc = uB * .8 * (uL * (.25 + .7 * smoothstep(.16, -.14, q.y - rg)) + uA * 2.) * mix(.25, 1., smoothstep(.02, .05, cl) * smoothstep(1., .97, cl)); cc += uL * .28 * smoothstep(.05, .0, abs(q.y - rg + .05)); c = mix(c, cc, cap); c = mix(c, sk, smoothstep(rg + .155, rg + .17, q.y)); }
  /* the falling rain itself, two depths */
  for (int i = 0; i < 3; i++) { float k = float(i); vec2 z = rot(.10) * p * (1.6 + k * 1.1); z.x *= 9.; float cx = floor(z.x), v = 3. + floor(h1(cx + k * 90. + 800.) * 2.); float yy = z.y * .42 + uP * v + h1(cx + k * 50. + 900.); float f = fract(yy), xx = fract(z.x) - .5; float on = step(.55, h3(vec3(cx, mod(floor(yy), v), k + 5.))); on = step(.62, h1(cx + k * 31. + 950.)); c += uL * smoothstep(.10, .0, abs(xx)) * smoothstep(.0, .10, f) * smoothstep(.16, .11, f) * on * (.20 - k * .045); }
  return c; }` };
