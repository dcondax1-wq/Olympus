/* Wet grass at first light, wind passing through. */
export default { id: 'grass', name: 'Morning lawn', loop: 8, still: .3, material: 'Garden',
  frame: { full: [0, 0, .95], wide: [0, 0, .95], tall: [0, .25, .9], fullTall: [0, -.55, .95] },
  looks: {
    lawn: { name: 'Fresh lawn', c: ['#0b1f16', '#3f9a2c', '#b8e86a', '#f6ffe6'], v: [1, 1, 0, 0] },
    deep: { name: 'Deep green', c: ['#07181a', '#1f7a4c', '#8fdc9c', '#eafff4'], v: [1, .8, 0, 0] },
    dusk: { name: 'Blue dusk', c: ['#0b1626', '#2d6f73', '#9ad4d8', '#e9f4ff'], v: [1, 1.2, 0, 0] },
    autumn: { name: 'Autumn', c: ['#1d100c', '#a34a1c', '#e59058', '#fff0e6'], v: [1, 1.1, 0, 0] } },
  glsl: `
vec3 film(vec2 p){
  vec2 s = vec2(.62, .52); float sd = length(p - s); vec3 c = mix(uA * 1.1, mix(uB, uC, .5) * .42, smoothstep(1.2, -1., p.y)); c += uL * (.75 * exp(-sd * sd * 3.) + .30 * exp(-sd * 1.5)); 
  for (int i = 0; i < 16; i++) { float k = float(i); vec2 o = vec2(q1(k + 5.) * 4.4 - 2.2 + .05 * wave(1., q1(k)), q1(k + 25.) * 1.5 - .55 + .03 * wave(1., q1(k + 3.))); float r = .05 + .12 * q1(k + 45.), d = length(p - o); c += mix(uC, uL, q1(k + 65.)) * smoothstep(r, r * .8, d) * (.6 + .5 * smoothstep(r * .5, r, d)) * .11 * (.75 + .25 * wave(1., q1(k + 6.))); }
  float px = 2. / min(uR.x, uR.y) / uZ;
  for (int L = 0; L < 7; L++) { float z = float(L) / 6.; float cw = mix(.045, .20, z * z), bl = L == 6 ? .016 : L < 2 ? .012 - .004 * float(L) : px, base = mix(-.42, -1.45, z), hh = mix(.42, 1.5, z);
    c = mix(c, uB * .05, smoothstep(base + hh * .12, base - hh * .15, p.y) * .9); for (int j = -4; j <= 4; j++) { float ci = floor(p.x / cw) + float(j), id = ci + float(L) * 311. + 1500.; float r2 = q1(id + 7777.), H = hh * (.55 + .6 * r2); float y = (p.y - base) / H; if (y < -.7 || y > 1.) continue; float y0 = y; y = max(y, 0.); float r1 = q1(id), r3 = q1(id + 3333.), x0 = (ci + r1) * cw; if (abs(p.x - x0) > .52 * H * y * y + .05) continue;
      float gust = sin(TAU * uP - x0 * 1.6 + z) * .6 + sin(TAU * 2. * uP - x0 * 2.7 + r1 * 1.5) * .28 + sin(TAU * 3. * uP + r2 * 6.28) * .12; float bend = ((r3 - .5) * 1.0 + gust * .16 * uV.y + .07) * H * .62; float x = p.x - x0 - bend * y * y; float w = mix(.011, .036, z) * (.7 + .6 * r1) * pow(1. - y, .7) * (1. - .35 * smoothstep(.25, 0., y0)); float m = smoothstep(bl, -bl * .3, abs(x) - w); if (m <= 0.) continue;
      float side = x / max(w, 1e-3); float back = sat(1. - length(vec2(x0 + bend * y * y, p.y) - s) * .62); vec3 g = mix(uB * .10, mix(uB, uC, y * .55 + .12 * r2), smoothstep(-.05, .95, y)); g *= .32 + .34 * r3 + .25 * side * (r1 > .5 ? 1. : -1.); g += uC * uL * back * (.45 + .4 * y) * (.55 + .45 * r2) * y; g *= 1. - .22 * smoothstep(.25, .0, abs(side)); g = mix(g, uA * 1.2 + uC * uL * back * .25, (1. - z) * .42); g *= .25 + .75 * smoothstep(-.3, .35, y0); if (L == 6) g *= .55; c = mix(c, g, m);
      if (L > 2 && L < 6 && r2 > .45) { float yd = .55 + .35 * r1; vec2 d = vec2(p.x - x0 - bend * yd * yd, p.y - base - yd * H); float R = mix(.008, .020, z) * (.8 + .6 * r3), l = length(d); if (l < R * 1.2) { float in_ = smoothstep(R, R * .85, l); vec2 k = d / R; vec3 dr = mix(uB * .25, uL * .95, sat(-k.y * .8 + .15 - k.x * .4)); dr += uL * 3. * smoothstep(.32, .1, length(k - vec2(.3, .42))); c = mix(c, dr, in_ * .9); } c += uL * .10 * exp(-l * 60.) * (.6 + .4 * wave(1., r1)); } } }
  return c + uL * .10 * exp(-sd * sd * 1.6); }` };
