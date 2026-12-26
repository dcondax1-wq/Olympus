/* One stroke of a paint roller up a wall, wet behind it. */
export default { id: 'paint', name: 'Fresh coat', loop: 8, tint: [1, -1], still: .235, material: 'Color',
  frame: { full: [0, 0, .82], wide: [0, 0, .9], tall: [0, .15, .85], fullTall: [0, 0, .92] },
  looks: {
    blue: { name: 'Deep blue', c: ['#1c2027', '#1f5fae', '#d9dcdf', '#ffffff'], v: [0, 0, 0, 0] },
    green: { name: 'Sage', c: ['#1b211d', '#5d8468', '#e3e2dc', '#ffffff'], v: [0, 0, 0, 0] },
    coral: { name: 'Coral', c: ['#261b1b', '#d95a47', '#e8e2df', '#ffffff'], v: [0, 0, 0, 0] },
    night: { name: 'White over navy', c: ['#0b1220', '#eceef0', '#1c3a68', '#ffffff'], v: [0, 0, 0, 0] } },
  glsl: `
float wall(vec2 q){ return fb(q * 34.) * .55 + fb(q * 9. + 7.) * .45; }
vec3 film(vec2 p){
  float st = uP < .5 ? uP * 2. : uP * 2. - 1.; float e = sat(st / .92); e = mix(e, e*e*(3. - 2.*e), .5); float yr = mix(-2.25, 3.4, e); bool one = uP < .5; vec3 nw = one ? uB : uC, od = one ? uC : uB; float hw = .66;
  float h = wall(p), hx = wall(p + vec2(.008, 0.)), hy = wall(p + vec2(0., .008)); float rag = .018 * (fb(vec2(p.y * 7., 3.)) - .5) + .012 * (ns(vec2(p.y * 40., 9.)) - .5); float band = smoothstep(.008, -.008, abs(p.x) - hw - rag); float done = step(p.y, yr); float age = max(0., yr - p.y);
  vec3 base = uC, col = mix(base, mix(od, nw, done), band); float dry = band * (done > .5 ? 1. : 0.);
  float pat = ns(vec2(p.x * 26., p.y * 5.)) * .5 + ns(vec2(p.x * 70., p.y * 9.)) * .5; float miss = smoothstep(.70, .80, h + .10 * pat) * smoothstep(1.4, .0, age) * .35 * dry; col = mix(col, mix(base, od, band), miss);
  vec3 n = normalize(vec3((h - hx) * 3. , (h - hy) * 3., 1.)); float wet = dry * exp(-age * .75); n.x += (pat - .5) * .22 * wet; n = normalize(n);
  vec3 L = normalize(vec3(-.65, .55, .75)); float df = sat(dot(n, L)) / .66; float fall = 1.10 - .28 * length(p - vec2(-.7, .8)); vec3 c = col * uL * df * fall * .92; vec3 H = normalize(L + vec3(0., 0., 1.)); c += uL * pow(sat(dot(n, H)), 34.) * wet * .20; c += uL * wet * .05 * smoothstep(.35, .75, pat); 
  float ridge = smoothstep(.030, .0, abs(abs(p.x) - hw - rag + .012)) * dry; c *= 1. + .16 * ridge * sign(-p.x); 
  /* the roller: soft shadow, frame, sleeve */
  vec2 q = p - vec2(0., yr); float R = .165; vec2 sh = q - vec2(.10, -.13); float sd = length(max(abs(sh) - vec2(hw - .05, .08), 0.)); c *= 1. - .55 * exp(-sd * sd * 60.);
  float fx = hw + .13; vec2 a = abs(q - vec2(0., 0.)); float rod = 9.; { vec2 u = q; float s1 = length(vec2(max(abs(u.x - (hw + .07)) - .07, 0.), u.y)); float s2 = length(vec2(u.x - fx, max(abs(u.y + .22) - .22, 0.))); float s3 = length(vec2(max(abs(u.x - fx * .5) - fx * .5, 0.), u.y + .44)); float s4 = length(vec2(u.x, max(abs(u.y + .58) - .14, 0.))); rod = min(min(s1, s2), min(s3, s4)) - .024; vec2 us = u - vec2(.09, -.11); float t2 = length(vec2(us.x - fx, max(abs(us.y + .22) - .22, 0.))), t3 = length(vec2(max(abs(us.x - fx * .5) - fx * .5, 0.), us.y + .44)); float t4 = length(vec2(us.x, max(abs(us.y + .95) - .5, 0.))) - .06; c *= 1. - .34 * smoothstep(.09, .0, min(min(t2, t3), t4)); }
  float px = 2. / min(uR.x, uR.y) / uZ; { float k = sat(-rod / .024); vec3 m = uL * (.10 + .75 * pow(k, 2.) + .25 * k) * vec3(.92, .96, 1.); c = mix(c, m, smoothstep(px, -px, rod)); }
  { vec2 u = q + vec2(0., 1.12); float w = .078 + .018 * sin(u.y * 7. + .6) - .012 * smoothstep(.2, .42, u.y); vec2 dd = vec2(abs(u.x) - w + .05, abs(u.y) - .46 + .05); float d = length(max(dd, 0.)) + min(max(dd.x, dd.y), 0.) - .05; float x = u.x / w; vec3 g = mix(vec3(.035, .038, .045), vec3(.09, .095, .11), sat(.5 - x)); g += uL * .26 * smoothstep(.16, .02, abs(x + .42)); g += uL * .05 * smoothstep(.1, .0, abs(x - .75)); float gr = smoothstep(.4, .5, abs(fract(u.y * 15.) - .5)) * step(abs(u.y), .30) * step(abs(x), .62); g *= 1. - .4 * gr; c = mix(c, g, smoothstep(px, -px, d)); }
  { float fz = .012 * ns(vec2(p.x * 90., 1. + yr * 20.)); float d = max(abs(q.x) - hw - .004, abs(q.y) - R - fz); if (d < px) { float y = q.y / (R + fz); float z = sqrt(sat(1. - y*y)); float th = asin(clamp(y, -1., 1.)); float tx = ns(vec2(q.x * 80., (th * R - yr) * 80.)) * .6 + ns(vec2(q.x * 36., (th * R - yr) * 36.)) * .4; vec3 m = vec3(0., y, z); m.x += (tx - .5) * .7; m.y += (ns(vec2(q.x * 80. + 5., (th * R - yr) * 80.)) - .5) * .5; m = normalize(m); vec3 rc = nw * uL * (.12 + .95 * sat(dot(m, normalize(vec3(-.45, .65, .7))))) * (.62 + .6 * tx); rc += uL * pow(sat(dot(m, normalize(vec3(-.3, .5, 1.)))), 30.) * .30; rc *= .55 + .45 * smoothstep(0., .05, hw - abs(q.x)); c = mix(c, rc, smoothstep(px, -px, d)); } }
  return c; }` };
