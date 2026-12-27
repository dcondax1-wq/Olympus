/* Warm filament bulbs on long cords, the room out of focus behind them. */
export default { id: 'bulbs', name: 'Filament light', loop: 8, still: .15, material: 'Light',
  frame: { full: [0, .02, .9], wide: [.05, 0, .95], tall: [0, .1, .82], fullTall: [0, .15, 1.05] },
  looks: {
    warm: { name: 'Warm room', c: ['#120c0b', '#ff8a4a', '#ff6a2c', '#fff0e2'], v: [1, 0, 0, 0] },
    copper: { name: 'Copper dusk', c: ['#0f1016', '#ff7a45', '#4a6d9c', '#fff2e8'], v: [1, 0, 0, 0] },
    ice: { name: 'Ice white', c: ['#0a1018', '#8cc8ff', '#3d79c4', '#f4faff'], v: [1, 0, 0, 0] },
    red: { name: 'Red lounge', c: ['#14080a', '#ff5a3c', '#b41d2e', '#fff0ea'], v: [1, 0, 0, 0] } },
  glsl: `
float seg(vec2 p, vec2 a, vec2 b){ p -= a; b -= a; return length(p - b * sat(dot(p, b) / dot(b, b))); }
float pear(vec2 p){ float c = length(p) - .36, n = max(abs(p.x) - .115, abs(p.y - .42) - .16); float k = .22, h = sat(.5 + .5 * (n - c) / k); return mix(n, c, h) - k * h * (1. - h); }
vec4 bulb(vec2 p, float bl, float ph){ /* rgb light, a = covers what is behind */
  float px = 2.5 / min(uR.x, uR.y) / uZ + bl; float d = pear(p), in_ = smoothstep(px, -px, d); float br = .92 + .06 * wave(2., ph) + .03 * wave(5., ph * 1.7); vec3 c = vec3(0.); float a = 0.;
  float f = 9.; for (int i = 0; i < 6; i++) { float x = (float(i) - 2.5) * .062, x2 = x + .031; float y0 = -.17 + .012 * sin(float(i) * 2.), y1 = .15; f = min(f, seg(p, vec2(x * 1.25, y0), vec2(x * .8, y1))); if (i < 5) f = min(f, seg(p, vec2(i % 2 == 0 ? x * 1.25 : x * .8, i % 2 == 0 ? y0 : y1), vec2(i % 2 == 0 ? (x + .062) * 1.25 : (x + .062) * .8, i % 2 == 0 ? y0 : y1))); }
  float w = .0035 + bl * .5; vec3 hot = mix(uB, uL, .55); c += hot * br * (smoothstep(w * 2.4, w * .4, f) * 5. / (1. + bl * 26.) + .0075 / (f + .012 + bl) * 1.5 * in_);
  c += uB * br * .13 * exp(-length(p - vec2(0., -.02)) * 2.6); 
  float e = -d; float rim = smoothstep(.10, .0, e) * in_; c += uL * (uB * .8 + .15) * pow(rim, 2.5) * .55; c += uL * in_ * .75 * smoothstep(.022 + bl, .004, abs(length(p - vec2(.02, .02)) - .29)) * smoothstep(.75, .98, dot(normalize(p), normalize(vec2(-.8, .55)))); c += uL * in_ * .30 * smoothstep(.02 + bl, .004, abs(length(p) - .305)) * smoothstep(.86, 1., dot(normalize(p), normalize(vec2(.75, -.62))));
  float st = seg(p, vec2(0., .16), vec2(0., .45)); a = max(a, smoothstep(.016 + px, .010, st) * .4); 
  float cap = max(abs(p.x) - (.125 - .012 * smoothstep(.0, 1., abs(sin((p.y - .55) * 60.)))), abs(p.y - .66) - .13); float cm = smoothstep(px, -px, cap); vec3 mt = (uA * 1.6 + uB * .08 * smoothstep(.8, .5, p.y)) + uL * .55 * pow(sat(1. - abs(p.x + .055) * 16.), 2.) + uB * .35 * pow(sat(1. - abs(p.x - .085) * 18.), 2.); c = mix(c, mt, cm); a = max(a, cm);
  float cord = max(abs(p.x) - .011, .79 - p.y); float co = smoothstep(px, -px, cord); c = mix(c, uA * 1.4 + uL * .03, co); a = max(a, co); a = max(a, in_ * .22); return vec4(c, a); }
vec3 film(vec2 p){
  vec3 c = uA * (.45 + .4 * exp(-dot(p, p) * .5)); c += uC * .025 * exp(-length(p - vec2(.6, -.7)) * 1.2);
  for (int i = 0; i < 34; i++) { float k = float(i); vec2 o = vec2(q1(k + 40.) * 5.2 - 2.6 + .05 * wave(1., q1(k)), q1(k + 80.) * 3.4 - 1.9 + .04 * wave(1., q1(k + 4.))); float r = .07 + .13 * q1(k + 120.), d = length(p - o); vec3 t = mix(uB, k > 12. ? uC : uL, q1(k + 160.) * .55);
    float disc = smoothstep(r, r * .86, d) * (.55 + .6 * smoothstep(r * .55, r, d)); c += t * disc * (.07 + .20 * q1(k + 200.)) * (.8 + .2 * wave(1. + floor(q1(k + 7.) * 2.), q1(k + 2.))); }
  for (int i = 0; i < 4; i++) { float k = float(i); vec2 o = i == 0 ? vec2(1.18, .52) : i == 1 ? vec2(-1.02, .36) : i == 2 ? vec2(-.52, .78) : vec2(.10, -.10); float z = i == 0 ? .62 : i == 1 ? .74 : i == 2 ? .42 : 1.32, bl = i == 3 ? 0. : i == 0 ? .035 : i == 1 ? .02 : .06;
    vec2 q = p - o; float L = 3.2; q.y -= L; q = rot(.018 * wave(1., k * .27)) * q; q.y += L; q /= z; vec4 b = bulb(q, bl, k * .21); c = c * (1. - b.a) + b.rgb * (i == 3 ? 1. : .8); }
  return c; }` };
