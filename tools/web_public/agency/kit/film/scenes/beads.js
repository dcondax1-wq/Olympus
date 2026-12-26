/* Water beading on fresh paint while a strip of light travels along the panel. */
export default { id: 'beads', name: 'Beading water', loop: 7, tint: [1, 2], still: .03, material: 'Paint',
  frame: { full: [0, 0, .9], wide: [0, 0, .95], tall: [0, 0, .9], fullTall: [0, 0, .95] },
  looks: {
    red: { name: 'Red paint', c: ['#120304', '#b30a12', '#ff5a4a', '#ffffff'], v: [1, 0, 0, 0] },
    black: { name: 'Black paint', c: ['#040506', '#0e1116', '#6e87a5', '#f5f9ff'], v: [1, 0, 0, 0] },
    blue: { name: 'Blue paint', c: ['#030a18', '#0b3fa8', '#4ea0ff', '#ffffff'], v: [1, 0, 0, 0] },
    green: { name: 'Racing green', c: ['#030f0b', '#0a5a3a', '#4fc48c', '#f6fff9'], v: [1, 0, 0, 0] },
    slate: { name: 'Slate stone', c: ['#0b0f13', '#39434d', '#8c9dab', '#f1f7ff'], v: [1, 1, 0, 0] } },
  glsl: `
vec3 env(vec2 p, vec2 n){ float x = p.x * .55 - p.y * .32 + n.x * 1.5 - n.y * .9; float s = mod(x - uP * 4.2 + 2.1, 4.2) - 2.1; float a = smoothstep(.30, .10, abs(s)) + .55 * smoothstep(.09, .03, abs(s - .55)) + .35 * smoothstep(.09, .03, abs(s + .6)); float y = p.y * .3 + n.y; float sky = smoothstep(-.2, 1.1, y); return uL * (a * 1.15 + sky * .24); }
vec3 paint(vec2 p){ vec3 c = uB * (.30 + .55 * smoothstep(-1.2, 1.2, p.y + p.x * .25)); if (uV.y > .5) { float f = fb(p * vec2(2., 7.)); c *= .55 + .9 * f; return c + env(p, vec2((f - .5) * .12)) * .12; } vec2 k = floor(p * 330.); float fl = h2(k + 4000.); vec3 e = env(p, vec2(0.)); c += uC * pow(fl, 14.) * (.10 + 1.1 * e.g); return c + e * (.10 + uB * .8) ; }
float drops(vec2 p, float sc, float seed, float keep, out vec2 d, out float R, out vec2 ctr){ vec2 g = p * sc, i = floor(g); float best = 1e3; R = 0.; d = vec2(0.); ctr = p;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 c = i + vec2(x, y); float r0 = h2(c + seed + 2000.); if (r0 > keep) continue; vec2 o = c + .5 + (vec2(h2(c + seed + 2100.), h2(c + seed + 2200.)) - .5) * .6; float r = mix(.14, .46, pow(h2(c + seed + 2300.), 1.8)); vec2 v = g - o; v += r * .07 * sin(v.yx * 3. / r + r0 * 40.); float l = length(v) - r; if (l < best) { best = l; d = v / r; R = r / sc; ctr = o / sc; } } return best / sc; }
vec3 bead(vec3 c, vec2 p, vec2 d, float R, float sd, float px){ vec2 ls = vec2(-.35, .8); float shd = smoothstep(R * .55, -R * .3, sd); c *= 1. - .45 * smoothstep(R * .5, 0., abs(sd)) * sat(.5 - dot(normalize(d + 1e-4), ls)); float in_ = smoothstep(px, -px, sd); if (in_ <= 0.) return c; float l = min(length(d), 1.), z = sqrt(max(0., 1. - l*l)); vec2 n = d * (.35 + .65 * l);
  vec3 b = uB * (.25 + 1.2 * smoothstep(.8, -1., dot(d, ls))) + uC * .35 * pow(sat(-dot(d, ls)), 2.) * l; b += env(p - d * R * 2., -n * 1.1) * .30 * uB * 3.; b += env(p, n * 1.25) * (.10 + .75 * pow(l, 4.)); b *= .70 + .30 * z; vec2 hp = d - ls * .48; b += uL * (1.5 * smoothstep(.17, .05, length(hp * vec2(1., 1.4))) + .25 * smoothstep(.10, .03, length(d + ls * .55))); b *= 1. - .55 * smoothstep(.82, 1., l) * sat(dot(d, ls) + .5); return mix(c, b, in_); }
vec3 film(vec2 p){
  p = rot(-.12) * p; float px = 2.2 / min(uR.x, uR.y) / uZ; vec2 d, ct; float R; vec3 c; vec2 t2 = vec2(0.); float trail = 0.; 
  /* two running drops wipe a path */
  vec2 rd[2]; float rr[2]; for (int i = 0; i < 2; i++) { float a = fract(uP + (i == 0 ? .0 : .47)); float e = a * a * (3. - 2. * a); float y = 1.9 + float(i) * .2 - e * 4.6; rd[i] = vec2((i == 0 ? .34 : -.62) + .05 * sin(y * 3. + float(i) * 2.), y); rr[i] = i == 0 ? .105 : .08; float xw = (i == 0 ? .34 : -.62) + .05 * sin(p.y * 3. + float(i) * 2.); trail = max(trail, smoothstep(rr[i] * 1.05, rr[i] * .8, abs(p.x - xw)) * smoothstep(y - .02, y + .1, p.y) * smoothstep(1., .72, a)); }
  c = paint(p); float s1 = drops(p, 17., 50., .62, d, R, ct); if (trail < .9) c = bead(c, p, d / (1. - trail * .9), R, s1 + trail * R * 1.1, px); s1 = drops(p + 3.1, 6.2, 400., .60, d, R, ct); if (trail < .9) c = bead(c, p, d / (1. - trail * .9), R, s1 + trail * R * 1.1, px);
  s1 = drops(p + 9.7, 3.1, 900., .34, d, R, ct); if (trail < .9) c = bead(c, p, d / (1. - trail * .9), R, s1 + trail * R * 1.1, px);
  for (int i = 0; i < 2; i++) { vec2 v = p - rd[i]; v.y *= v.y > 0. ? .62 : 1.; c = bead(c, p, v / rr[i], rr[i], length(v) - rr[i], px); }
  return c; }` };
