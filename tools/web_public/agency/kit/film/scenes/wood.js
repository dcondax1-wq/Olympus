/* Morning sun through leaves, moving slowly over real-looking boards. */
export default { id: 'wood', name: 'Sun on wood', loop: 9, still: .1, material: 'Wood',
  frame: { full: [0, 0, .9], wide: [0, 0, .95], tall: [0, 0, .9], fullTall: [0, 0, 1] },
  looks: {
    oak: { name: 'Oak floor', c: ['#1a100a', '#a8703f', '#5a3118', '#fff0e0'], v: [0, 1, 0, 0] },
    walnut: { name: 'Walnut', c: ['#120b08', '#5e3522', '#29140c', '#ffeadb'], v: [0, .8, 0, 0] },
    ash: { name: 'Pale ash', c: ['#22201e', '#a08d7c', '#6b5747', '#ffffff'], v: [0, .6, 0, 0] },
    cedar: { name: 'Cedar deck', c: ['#190d09', '#a4512e', '#5b2212', '#fff1e6'], v: [1, 1.1, 0, 0] },
    bone: { name: 'Herringbone', c: ['#17100c', '#8f6142', '#4a2a19', '#fff3e6'], v: [2, .9, 0, 0] } },
  glsl: `
vec3 plank(vec2 q, float id, vec2 e, out float hgt){ float s = h1(id + 5.) * 60.; vec2 g = vec2(q.x * .9 + s, q.y * 5. + s * 2.); float w = fb(g * vec2(.7, .5)); 
  vec2 k = vec2(fract(h1(id + 91.) * 7.) * 2.4 - 1.2, (h1(id + 33.) - .5) * .16); float kn = step(.72, h1(id + 12.)); vec2 kd = (q - k) * vec2(1., 2.4); float kr = length(kd); float bend = kn * .55 * exp(-kr * kr * 9.);
  float rings = sin((q.y * 26. + w * 13. + bend * 24. + s) ) * .5 + .5; float fine = ns(vec2(q.x * 3. + s, q.y * 170.)), pore = smoothstep(.62, .9, ns(vec2(q.x * 7. + s, q.y * 230. + 9.)));
  float d = rings * .5 + fine * .3 + w * .35; vec3 c = mix(uC, uB, sat(.18 + d * .85)); c *= .78 + .44 * h1(id * 3. + 1.); c = mix(c, uC * .5, pore * .4); c = mix(c, uC * .28, kn * smoothstep(.13, .03, kr)); c *= 1. - kn * .4 * smoothstep(.02, .0, abs(kr - .12));
  hgt = fine * .3 + rings * .25 - pore * .5; return c; }
float leaves(vec2 q){ float s = 0.; for (int i = 0; i < 3; i++) { float k = float(i); vec2 o = vec2(.10 * wave(1., k * .31) + .04 * wave(2., k * .17), .07 * wave(1., k * .23 + .2)) * (1. + k * .35); vec2 z = (q + o) * (1.7 + k * .55) + k * 13.; z = rot(.5 + k * .8) * z; 
    float n = pn(vec3(z, uP * 2.), vec3(512., 512., 2.)) * .65 + ns(z * 2.1 + 5.) * .35; s = max(s, smoothstep(.54, .68, n)); } return s; }
vec3 film(vec2 p){
  vec3 ro = vec3(0., 2.7, 1.9), ww = normalize(vec3(0., 0., -.1) - ro), uu = vec3(1., 0., 0.), vv = cross(uu, ww), rd = normalize(p.x*uu + p.y*vv + 2.*ww); rd.y = min(rd.y, -.05); vec3 P = ro - rd * ro.y / rd.y; vec2 q = rot(-.42) * P.xz; vec2 raw = P.xz;
  float W = uV.x > .5 && uV.x < 1.5 ? .52 : .4, id, gap, hg, side; vec2 l, bev = vec2(0.);
  if (uV.x < 1.5) { float r = floor(q.y / W), len = 3.4, ox = h1(r) * len; float cx = floor((q.x + ox) / len); id = r * 17. + cx * 3. + 200.; l = vec2(mod(q.x + ox, len) - len*.5, q.y - (r + .5) * W); vec2 dd = vec2(len*.5 - abs(l.x), W*.5 - abs(l.y)); if (uV.x > .5) dd.x = 1.; gap = min(dd.x, dd.y); bev = dd.x < dd.y ? vec2(sign(l.x), 0.) : vec2(0., sign(l.y)); }
  else { float w = .36; vec2 z = rot(PI*.25) * q / w; float n = 4.; vec2 c = floor(z); float s = mod(c.x - c.y, 2.*n); vec2 o; bool hz = s < n; if (hz) { o = vec2(c.x - s, c.y); l = vec2(z.x - o.x - n*.5, z.y - o.y - .5); } else { o = vec2(c.x, c.y - (2.*n - 1. - s)); l = vec2(z.y - o.y - n*.5, z.x - o.x - .5); } id = o.x * 7. + o.y * 31. + (hz ? 0. : 500.) + 900.; l *= w; vec2 dd = vec2(n*w*.5 - abs(l.x), w*.5 - abs(l.y)); gap = min(dd.x, dd.y); }
  vec3 c = plank(l, id, vec2(0.), hg); float gw = uV.x > .5 && uV.x < 1.5 ? .022 : .006; float groove = smoothstep(gw * .4, gw * 1.6, gap), rim = smoothstep(gw * 4., gw * 1.6, gap) * groove;
  vec3 L = normalize(vec3(-.75, .62, -.55)), n = normalize(vec3((h1(id) - .5) * .05, 1., (h1(id + 2.) - .5) * .05)); n.xz += rot(.42) * bev * rim * .35; n = normalize(n);
  /* the window: four panes, soft edges, leaves outside */
  vec2 w = rot(.35) * (raw + vec2(.15 + .10 * wave(1., 0.), -.1)); w.x += w.y * .25; vec2 pn_ = abs(w) ; float pane = smoothstep(1.32, 1.18, pn_.x) * smoothstep(1.6, 1.42, pn_.y) * smoothstep(.035, .10, abs(w.x)) * smoothstep(.035, .1, abs(w.y - .1));
  float sun = pane * mix(1., .12, leaves(w) * uV.y / 1.1);
  vec3 lit = uL * sun * 3.1 * sat(dot(n, L)) * 1.5 + uA * 2.4 + uL * .05; c = mix(c, vec3(dot(c, vec3(.33))) * vec3(1.12, .98, .88), .42); c *= lit * (.55 + .45 * groove) ; c *= mix(.12, 1., groove);
  vec3 rf = reflect(rd, n); float gl = pow(sat(dot(rf, normalize(vec3(-.45, .8, -.62)))), 26.) ; c += uL * gl * (.10 + .55 * sun) * (.6 + .4 * hg) * groove * .7;
  c += uL * .016 * smoothstep(1.6, .2, length(p - vec2(-.5, .7)));
  for (int i = 0; i < 16; i++) { float k = float(i); vec2 m = vec2(h1(k + 300.) * 3.6 - 1.8 + .12 * wave(1., h1(k)), fract(h1(k + 400.) + uP * (k < 8. ? 1. : -0.) + 0.) * 3.2 - 1.6 + .06 * wave(2., h1(k + 9.))); float z = .004 + .007 * h1(k + 70.), d = length(p - m); c += uL * .32 * smoothstep(z * 2., 0., d) * smoothstep(1.6, 1.2, abs(m.y)) * (.35 + .65 * sat(wave(1., h1(k + 20.)))); }
  return c; }` };
