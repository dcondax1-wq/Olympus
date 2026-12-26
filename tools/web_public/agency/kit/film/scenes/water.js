/* A drop falls into clear water over tiles. Rings, light on the floor, the small column that jumps back up. */
export default { id: 'water', name: 'Falling drop', loop: 7, tint: [1, 2], still: .085, material: 'Water',
  frame: { full: [0, -.1, 1], wide: [0, -.05, 1.05], tall: [0, .12, 1.05], fullTall: [0, -.2, 1.35] },
  looks: {
    blue: { name: 'Clear blue', c: ['#062437', '#3f9fc4', '#d9f3fb', '#ffffff'], v: [1, 1, 0, 0] },
    pool: { name: 'Pool', c: ['#033a4a', '#28c1cf', '#f1ffff', '#ffffff'], v: [.7, 1.25, 0, 0] },
    mint: { name: 'Fresh mint', c: ['#073a35', '#6fd0bd', '#f2fffb', '#ffffff'], v: [1.5, .8, 0, 0] },
    slate: { name: 'Dark slate', c: ['#0d161d', '#5b7a8e', '#c3d8e4', '#e8f4ff'], v: [.55, .8, 0, 0] },
    rose: { name: 'Quiet rose', c: ['#2b1720', '#b98391', '#ffeef0', '#fff6f4'], v: [0, .6, 0, 0] } },
  glsl: `
float ring(float r, float a){ float t = a * uT * .5, f = r - 1.05 * t; return sin(10. * f) * exp(-f*f*2.6) * exp(-t * .75) * smoothstep(0., .2, t) * (1. - a) / (.55 + r); }
float H(vec2 x){ float h = .055 * ring(length(x), fract(uP * 2.));
  h += .026 * ring(length(x - vec2(1.7, -1.3)), fract(uP * 2. + .62)); h += .022 * ring(length(x - vec2(-1.9, -.5)), fract(uP + .34)); h += .02 * ring(length(x - vec2(.9, 1.6)), fract(uP + .81));
  h += .006 * (sin(x.x*2.1 + x.y*1.3 + TAU*uP) + sin(x.y*2.7 - x.x*.9 + TAU*uP*2.)) ; return h * uV.y; }
vec3 N(vec2 x){ vec2 e = vec2(.012, 0.); float h = H(x); return normalize(vec3(h - H(x + e.xy), e.x, h - H(x + e.yx))); }
float caus(vec2 x){ vec2 p = mod(x * 2.1, TAU) - 250., i = p; float c = 1., t = uP * TAU;
  for (int n = 0; n < 4; n++) { float s = n == 0 ? -1. : n == 1 ? 1. : n == 2 ? -2. : 1.; float w = t * s; i = p + vec2(cos(w - i.x) + sin(w + i.y), sin(w - i.y) + cos(w + i.x));
    c += 1. / length(vec2(p.x / (sin(i.x + w) / .005), p.y / (cos(i.y + w) / .005))); }
  c = 1.17 - pow(c / 4., 1.4); return pow(abs(c), 8.); }
vec3 bed(vec2 x){ vec3 c = uB; if (uV.x > .01) { vec2 q = x * uV.x * 1.6, g = abs(fract(q) - .5), id = floor(q); float l = smoothstep(.5, .465, max(g.x, g.y));
    c = mix(uB * .42, uB * (.82 + .36 * h2(id)), l); }
  vec2 e = vec2(.05, 0.); float lap = (H(x+e.xy) + H(x-e.xy) + H(x+e.yx) + H(x-e.yx) - 4.*H(x)) / (e.x*e.x);
  return c * (.5 + 1.1 * min(caus(x), 1.6) + clamp(-lap * .55, -.45, 1.6) * uC); }
float body(vec3 q, float a){ float t = a * uT * .5, up = .78 * sin(PI * sat((t - .22) / .85)) * step(.22, t), y = q.y - H(q.xz), r = length(q.xz);
  float col = r - .034 - .20 * exp(-max(y, 0.) * 7.) * sat(up * 3.); col = max(col * .8, q.y - up); { float bl = length(q - vec3(0., up, 0.)) - .075 * smoothstep(.0, .5, up), hh = sat(.5 + .5 * (bl - col) / .09); col = mix(bl, col, hh) - .09 * hh * (1. - hh); } float d = up > .01 ? -log(exp(-14.*y) + exp(-14.*col)) / 14. : y;
  float b = t < .5 ? 9. : 1.5 * sin(PI * sat((t - .5) / 1.05)); if (b > .02 && b < 5.) d = min(d, length(q - vec3(0., b * .78, 0.)) - .085);
  float fall = (1. - a) * uT * .5; if (fall < .75) { float yy = .02 + 1.1 * fall + 4.2 * fall * fall; d = min(d, length((q - vec3(0., yy, 0.)) * vec3(1., .92, 1.)) - .125); } return d; }
vec3 film(vec2 p){
  vec3 ro = vec3(0., 1.95, 3.7), ww = normalize(vec3(0., .1, 0.) - ro), uu = normalize(cross(ww, vec3(0., 1., 0.))), vv = cross(uu, ww), rd = normalize(p.x*uu + p.y*vv + 2.5*ww);
  rd.y = min(rd.y, -.04); float a = fract(uP * 2.), t = -ro.y / rd.y; vec3 q = ro + rd * t, n = N(q.xz); bool solid = false;
  vec2 dv = rd.xz, w = ro.xz; float tc = -dot(w, dv) / dot(dv, dv), miss = length(w + dv * tc);
  if (miss < .55) { float s = max(0., tc - 1.1); for (int i = 0; i < 56; i++) { vec3 z = ro + rd * s; float d = body(z, a); if (d < .002) { t = s; solid = z.y > .035 + H(z.xz); break; } s += d * .7; if (s > tc + 3.) break; }
    if (solid) { q = ro + rd * t; vec2 e = vec2(.004, 0.); float b = body(q, a); n = normalize(vec3(body(q + e.xyy, a) - b, body(q + e.yxy, a) - b, body(q + e.yyx, a) - b)); } }
  float fr = .02 + .98 * pow(1. - sat(dot(n, -rd)), 5.); vec3 rf = reflect(rd, n), re = refract(rd, n, .75);
  float dep = solid ? .75 + q.y : .7; vec2 fl = q.xz + re.xz / max(.25, -re.y) * dep; vec3 c = bed(fl) * mix(uC, uB, .35) * exp(-dep * (1. - uB) * .35);
  c = mix(c, room(rf), fr * .8); vec3 l = normalize(vec3(-.45, .8, -.55)); float sp = sat(dot(rf, l)); c += uL * (pow(sp, 420.) * 7. + pow(sp, 60.) * .25);
  if (solid) c = c * .85 + uL * pow(1. - sat(dot(n, -rd)), 3.) * .35;
  return mix(c, uA, smoothstep(3.2, 8.5, length(q.xz))); }` };
