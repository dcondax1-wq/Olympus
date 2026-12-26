/* A warm house in falling snow. */
export default { id: 'snow', name: 'Winter night', loop: 9, still: .2, material: 'Winter',
  frame: { full: [0, -.05, .95], wide: [0, 0, .95], tall: [0, .15, .85], fullTall: [0, -.45, .95] },
  looks: {
    night: { name: 'Blue night', c: ['#0a1526', '#2d4d78', '#ff8f4d', '#eaf3ff'], v: [0, 0, 0, 0] },
    dawn: { name: 'Rose dawn', c: ['#22202f', '#8d6b86', '#ff7d4a', '#fff0ee'], v: [0, 0, 0, 0] },
    grey: { name: 'Grey storm', c: ['#12171c', '#4b5964', '#ff8a4a', '#eef3f6'], v: [0, 0, 0, 0] } },
  glsl: `
float pines(vec2 q, float sc, float sd, float lo){ float s = 1.; float z = q.x * sc; for (int i = -1; i <= 1; i++) { float c = floor(z) + float(i), h = (.55 + .75 * h1(c + sd)) , x = z - c - .5 - (h1(c + sd + 40.) - .5) * .6, y = q.y * sc - lo; float v = y / h; if (v > 1. || v < -1.5) continue; float saw = fract(v * 5.); float w = .34 * h * (1. - v) * (.62 + .38 * (1. - saw)); w += .02 * sin(y * 60. + c); s = min(s, smoothstep(-.05, .05, (abs(x) - w) / .5)); } return s; }
float bx(vec2 p, vec2 b){ vec2 d = abs(p) - b; return length(max(d, 0.)) + min(max(d.x, d.y), 0.); }
vec3 film(vec2 p){
  float px = 2. / min(uR.x, uR.y) / uZ; vec3 sky = mix(uB * .75, uA * .75, smoothstep(-.4, 1.3, p.y)); sky += uB * .35 * exp(-pow((p.y + .1) * 2.2, 2.)); float cl = fb(p * vec2(1.1, 2.6) + 4.); sky *= .82 + .4 * cl; vec3 c = sky;
  float r1 = -.02 + .20 * ns(vec2(p.x * 1.1 + 3., 1.)) + .06 * ns(vec2(p.x * 4., 2.)); c = mix(c, mix(uB * .55, uL * .30, .25 + .3 * fb(p * vec2(6., 14.))) * .9 + uB * .1, smoothstep(px, -px, p.y - r1)); 
  float f1 = pines(p + vec2(0., .22), 7., 100., 0.); c = mix(mix(uA, uB, .42) * .75, c, f1); float g1 = -.24 + .03 * sin(p.x * 1.7 + 1.); vec3 snow1 = mix(uB, uL, .30) * .50; c = mix(c, snow1, smoothstep(px, -px, p.y - g1));
  float f2 = pines(p + vec2(.13, .36), 4.2, 300., 0.); float keep = smoothstep(.62, .86, abs(p.x + .02)); c = mix(c, mix(uA, uB, .18) * .62, (1. - f2) * keep);
  float g2 = -.40 + .05 * sin(p.x * 1.3 + .4) + .015 * sin(p.x * 5.); vec2 h = p - vec2(0., -.42); vec3 glow = uC;
  /* smoke, house */
  { vec2 s = p - vec2(.245, .33); float y = s.y; if (y > -.02) { vec3 pr = vec3(256., 6., 4.); float n = pn(vec3(s.x * 3. + 9., y * 2. - uP * 6., uP * 4.), pr) - .5; s.x -= y * .32 + n * .35 * y; float d = exp(-pow(s.x / (.028 + y * .17), 2.)) * smoothstep(1.2, .1, y) * smoothstep(-.02, .05, y) * (.55 + .8 * pn(vec3(s.x * 8., y * 4. - uP * 12., uP * 4.), vec3(256., 12., 4.))); c = mix(c, mix(uB, uL, .5) * .85, d * .42); } }
  float ch = bx(h - vec2(.245, .60), vec2(.045, .15)); c = mix(c, uA * .9 + uB * .10, smoothstep(px, -px, ch)); c = mix(c, uL * .62, smoothstep(px, -px, bx(h - vec2(.245, .765), vec2(.055, .016)) - .008));
  float bodyd = bx(h - vec2(0., .21), vec2(.40, .23)); float gab = max(h.y - .43 - (.40 - abs(h.x)) * .62, .42 - h.y); float hs = min(bodyd, gab); float bd = fract(h.y * 15.); vec3 wl = mix(uA * 1.1, uB * .42, .45) * (.78 + .22 * smoothstep(0., .14, bd)) + glow * .05; c = mix(c, wl, smoothstep(px, -px, hs));
  { float rf = abs(h.y - .445 - (.42 - abs(h.x)) * .62) - .032; rf = max(rf, abs(h.x) - .47); rf = max(rf, .37 - h.y); vec3 sn = mix(uB, uL, .55) * (.55 + .35 * smoothstep(-.02, .03, h.y - .445 - (.42 - abs(h.x)) * .62)); c = mix(c, sn, smoothstep(px, -px, rf - .006 * sin(h.x * 40.))); }
  float fl = .90 + .07 * pn(vec3(uP * 14., 3., 3.), vec3(14., 64., 64.)) ; 
  for (int i = 0; i < 4; i++) { vec2 o = i == 0 ? vec2(-.22, .235) : i == 1 ? vec2(.225, .235) : i == 2 ? vec2(0., .535) : vec2(.0, .135), b = i == 2 ? vec2(.055, .055) : i == 3 ? vec2(.062, .135) : vec2(.085, .085); vec2 u = h - o; float d = bx(u, b) - .006; float in_ = smoothstep(px, -px, d); vec3 w; if (i == 3) { w = mix(uC * .10, uA, .3); vec2 pw = u - vec2(0., .07); w = mix(w, glow * 1.5 * fl, smoothstep(px, -px, bx(pw, vec2(.034, .034)))); w += uL * .5 * smoothstep(.009, .004, length(u - vec2(.042, -.02))); } else { w = mix(glow, uL, .30 + .25 * smoothstep(.08, -.06, u.y)) * 1.5 * fl; w *= .55 + .45 * smoothstep(.0, .16, length(u - vec2(.0, -.10))); w *= smoothstep(.003, .010, abs(u.x)) * smoothstep(.003, .010, abs(u.y - .005)); }
    c = mix(c, w, in_); c = mix(c, mix(uB, uL, .6) * .8, smoothstep(px, -px, bx(u + vec2(0., b.y + .018), vec2(b.x + .018, .008)) - .006) * (i == 3 ? 0. : 1.)); if (i != 3) c += glow * .11 * fl * exp(-max(d, 0.) * 13.) * (1. - in_); }
  /* near snow, lit by the windows */
  float ng = g2 + .01; vec3 sn2 = mix(uB, uL, .42) * (.42 + .16 * fb(p * vec2(3., 11.))); vec2 lp = p - vec2(0., -.62); float spill = exp(-pow((lp.x + .24) * 3.4, 2.) - pow((lp.y + .02) * 4., 2.)) + exp(-pow((lp.x - .24) * 3.4, 2.) - pow((lp.y + .02) * 4., 2.)) + .6 * exp(-pow(lp.x * 5., 2.) - pow((lp.y - .02) * 5., 2.)); sn2 += glow * spill * .26 * fl; sn2 *= smoothstep(-2.6, -.4, p.y) * .75 + .25; c = mix(c, sn2, smoothstep(px, -px, p.y - ng));
  float f3 = pines(p + vec2(.55, 1.16), 1.9, 700., 0.); c = mix(c, uA * .42, (1. - f3) * smoothstep(.55, .95, abs(p.x)));
  /* the snowfall, six depths */
  for (int L = 0; L < 6; L++) { float k = float(L), sc = mix(15., 2.6, k / 5.); vec2 z = p * sc; float v = L < 2 ? 6. : L < 4 ? 4. : 3.; z.y += uP * v * 2.; z.x += .35 * sin(TAU * uP + p.y * 1.4 + k) + k * 7.3; vec2 i = floor(z), f = fract(z) - .5; i.y = mod(i.y + 600., v * 2.); float id = h3(vec3(i.x + 500., i.y, k + 20.)); if (id > (L < 2 ? .30 : .24)) continue; vec2 o = (vec2(h3(vec3(i.x + 500., i.y, k + 30.)), h3(vec3(i.x + 500., i.y, k + 40.))) - .5) * .6; float r = mix(.07, .13, h3(vec3(i.x + 500., i.y, k + 50.))), bl = L > 3 ? .09 : .04; float d = length(f - o); c += uL * smoothstep(r + bl, r - bl, d) * (L > 3 ? .16 : L < 2 ? .28 : .40); }
  return c; }` };
