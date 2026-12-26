/* A turning steel disc under strip lights: a drilled brake rotor, a saw blade or an iron weight plate. */
export default { id: 'steel', name: 'Turning steel', loop: 7, tint: [2, -1], still: .1, material: 'Steel',
  frame: { full: [0, 0, .82], wide: [-.10, -.04, .80], tall: [0, .02, .86], fullTall: [0, 0, .95] },
  looks: {
    rotor: { name: 'Brake rotor, red', c: ['#0a0c10', '#aab4c0', '#c81e24', '#f2f7ff'], v: [0, 0, 0, 0] },
    rotorBlue: { name: 'Brake rotor, blue', c: ['#071019', '#9fb2c6', '#1767c9', '#eef6ff'], v: [0, 0, 0, 0] },
    saw: { name: 'Saw blade', c: ['#100d0c', '#b4b7bb', '#d4541c', '#fff4ec'], v: [1, 0, 0, 0] },
    sawCool: { name: 'Saw blade, cool', c: ['#0b1116', '#a9b8c4', '#1d6f8f', '#f0f8ff'], v: [1, 0, 0, 0] },
    plate: { name: 'Iron plate', c: ['#0b0b0d', '#3a3d43', '#d8dde4', '#f4f7ff'], v: [2, 0, 0, 0] },
    plateRed: { name: 'Bumper plate', c: ['#100809', '#8e1219', '#c9ced6', '#fff1f0'], v: [2, 0, 1, 0] } },
  glsl: `
float tooth(float a){ float k = 36.; return fract(a / TAU * k); }
float prof(float r){ if (uV.x < 1.5) return 0.; return smoothstep(.98, .93, r) * .1 - smoothstep(.86, .80, r) * .075 + smoothstep(.42, .37, r) * .075 - smoothstep(.13, .11, r) * .06; }
vec3 metal(vec3 q, vec3 n, vec3 rd, float r, float a, float rough, vec3 alb){
  vec3 T = normalize(vec3(-q.y, q.x, 0.)); float s = 0.; vec3 c = vec3(0.);
  for (int i = 0; i < 4; i++) { float k = float(i); vec3 L = normalize(i == 0 ? vec3(.9*wave(1., 0.)*.35 + .5, .9, 1.) : i == 1 ? vec3(-1., -.35, .7) : i == 2 ? vec3(-.5, 1., .35) : vec3(1., -.9, .55));
    vec3 H = normalize(L - rd); float th = dot(T, H), nh = sat(dot(n, H)); float sp = pow(sqrt(max(0., 1. - th*th)), rough) * smoothstep(0., .5, dot(n, L)) * nh; c += uL * sp * (i == 0 ? 1.5 : i == 1 ? .55 : .7); }
  float gr = .72 + .5 * (ns(vec2(r * 260., 1.)) * .6 + ns(vec2(r * 70., 5.)) * .4) ; return alb * (c * gr + uA * 2.2 + .035) + room(reflect(rd, n)) * alb * .22; }
float sm(float a, float b, float k){ float h = sat(.5 + .5 * (a - b) / k); return mix(b, a, h) + k * h * (1. - h); }
float cal(vec3 k){ float kr = length(k.xy), ka = atan(k.y, k.x) - .60; vec3 q = vec3(ka * .86, kr - .88, k.z - .03), a = abs(q) - vec3(.38, .20, .25) + .06; float d = length(max(a, 0.)) + min(max(a.x, max(a.y, a.z)), 0.) - .06;
  vec2 g = vec2(abs(q.x) - .135, q.z - .25); d = sm(d, .035 - length(g), .012); vec2 w = abs(vec2(q.x, q.y)) - vec2(.07, .095); d = sm(d, -max(length(max(w, 0.)) - .015, .215 - q.z), .012); return d; }
vec3 film(vec2 p){
  vec3 rd = normalize(vec3(p, -4.2)), ro = vec3(0., 0., 4.2); mat2 A = rot(-.62), B = rot(.5); ro.yz = A * ro.yz; rd.yz = A * rd.yz; ro.xz = B * ro.xz; rd.xz = B * rd.xz;
  vec3 bg = uA * (.55 + .9 * exp(-dot(p - vec2(-.3, .5), p - vec2(-.3, .5)) * .55)), c = bg; float spin = uP * TAU * (uV.x > .5 && uV.x < 1.5 ? 1./3. : uV.x > 1.5 ? 1./3. : .5);
  float tb = (-.62 - ro.z) / rd.z; vec2 g = (ro + rd*tb).xy; c *= mix(.28, 1., smoothstep(.55, 1.6, length(g))); 
  float th = uV.x < .5 ? .15 : uV.x < 1.5 ? .02 : .2; 
  /* outer wall */
  { float a_ = dot(rd.xy, rd.xy), b_ = dot(ro.xy, rd.xy), c_ = dot(ro.xy, ro.xy) - .985, D = b_*b_ - a_*c_; if (D > 0.) { float t = (-b_ - sqrt(D)) / a_; vec3 q = ro + rd*t; if (q.z < 0. && q.z > -th) { float an = atan(q.y, q.x) - spin; vec3 n = vec3(normalize(q.xy), 0.); vec3 al = uB * (uV.x < .5 ? .55 : .5);
    c = al * (uL * (pow(sat(dot(n, normalize(vec3(.4, .8, .4)))), 3.) * .9 + .05) + uA); if (uV.x < .5) c *= mix(.12, 1., max(smoothstep(.028, .042, abs(q.z + th*.5)), smoothstep(.36, .44, abs(fract(an / TAU * 48.) - .5)))); } } }
  float t = -ro.z / rd.z; vec3 q = ro + rd*t; float r = length(q.xy), a = atan(q.y, q.x), sa = a - spin, px = 2.2 / min(uR.x, uR.y) / uZ; vec3 n = vec3(0., 0., 1.);
  float edge = 1.; if (uV.x > .5 && uV.x < 1.5) { float f = tooth(sa); edge = .91 + .09 * smoothstep(0., .82, f) * (1. - smoothstep(.86, 1., f)); }
  float in_ = smoothstep(px, -px, r - edge);
  if (in_ > 0.) { vec3 f; if (uV.x < .5) {
      f = metal(q, n, rd, r, a, 60., uB); f *= mix(.45, 1., smoothstep(.46, .49, r)); float best = 9.; vec2 dq = vec2(0.);
      for (int k = 0; k < 4; k++) { float rr = .565 + float(k) * .115, st = TAU / 12., aa = mod(sa - float(k) * .13 + st*.5, st) - st*.5; vec2 h = vec2(aa * r, r - rr); float d = length(h) - .026; if (d < best) { best = d; dq = h; } }
      f = mix(f, uL * .5 * uB, smoothstep(.014, .006, abs(best - .006)) * sat(.45 + dq.y * 14.)); f = mix(f, uA * .25, smoothstep(px, -px, best)); 
      f *= 1. - .3 * smoothstep(.012, 0., abs(r - .965)); }
    else if (uV.x < 1.5) { f = metal(q, n, rd, r, a, 90., uB); float fa = tooth(sa); f += uL * .5 * smoothstep(.9, .97, r) * smoothstep(.7, .85, fa);
      float st = TAU / 3., aa = mod(sa + st*.5, st) - st*.5; float w = abs(aa * r + .05*sin(r*9.)) - .008; float sl = max(w, max(.66 - r, r - .93)); sl = min(sl, length(vec2(aa*r + .05*sin(.66*9.), r - .655)) - .026); f = mix(f, uA*.2, smoothstep(px, -px, sl));
      f = mix(f, uC * (.25 + .9 * dot(f, vec3(.33))), smoothstep(.0, .008, r - .3) * smoothstep(.0, .008, .47 - r) * .92); f *= 1. - .6*smoothstep(.006, .0, abs(r - .2)); f = mix(f, uA*.15, smoothstep(px, -px, r - .085)); }
    else { float e = .006, d = (prof(r + e) - prof(r - e)) / (2.*e); n = normalize(vec3(-d * q.xy / max(r, .01), 1.)); f = metal(q, n, rd, r, a, 14., uB * 1.2); vec3 L = normalize(vec3(.5, .9, .7)); f += uB * uL * pow(sat(dot(n, L)), 2.) * .55; f *= .86 + .28 * ns(vec2(r * 55., 9.));
      float w = smoothstep(.02, .0, abs(r - .615) - .055); float seg = fract(sa / TAU * 24.); f = mix(f, uC * (.25 + sat(dot(n, L))) , w * smoothstep(.5, .45, abs(seg - .5) * 1.6) * step(.5, h1(floor(sa / TAU * 24. + 24.) + 3.)) * 0.); 
      float st = TAU / 3., aa = mod(sa + st*.5, st) - st*.5; vec2 hq = vec2(aa * r, r - .615); hq.x = max(abs(hq.x) - .24, 0.); float gd = length(hq) - .07; f = mix(f, uA * .3, smoothstep(px, -px, gd)); f += uL * uB * .9 * smoothstep(.014, .0, abs(gd - .01)) * sat(.2 + q.y * .8);
      f = mix(f, vec3(.55) * uL * (.2 + pow(sat(1. - abs(sin(a*1. + .6))), 3.)), smoothstep(.0, .006, .185 - r)); f = mix(f, uA*.1, smoothstep(px, -px, r - .11)); }
    c = mix(c, f, in_); }
  if (uV.x < .5) { /* the hat, its bolts, then the caliper */
    float hz = .2, R = .44; float t2 = (hz - ro.z) / rd.z; vec3 h = ro + rd*t2; float hr = length(h.xy); float a_ = dot(rd.xy, rd.xy), b_ = dot(ro.xy, rd.xy), D = b_*b_ - a_*(dot(ro.xy, ro.xy) - R*R);
    if (hr < R) { c = metal(h, vec3(0., 0., 1.), rd, hr, a, 26., uB * .62); float ha = atan(h.y, h.x) - spin, st = TAU / 6., aa = mod(ha + st*.5, st) - st*.5; vec2 b = vec2(aa * hr, hr - .285); float bd = max(abs(b.x)*.866 + abs(b.y)*.5, abs(b.y)) - .05;
      c = mix(c, uB * uL * (.35 + .9 * sat(b.y * 9. + .4)), smoothstep(px, -px, bd)); c *= 1. - .75 * smoothstep(.012, .0, abs(bd)); c = mix(c, uA*.3, smoothstep(px, -px, hr - .15)); c += uB * uL * .8 * smoothstep(.012, 0., abs(hr - .158)) * sat(.3 - h.y * 4.); c += uL * uB * .7 * smoothstep(.02, 0., R - hr) * sat(.35 + h.y); }
    else if (D > 0.) { float t3 = (-b_ - sqrt(D)) / a_; vec3 z = ro + rd*t3; if (z.z > 0. && z.z < hz) { vec3 m = vec3(normalize(z.xy), 0.); c = uB * .55 * (uL * pow(sat(dot(m, normalize(vec3(.3, .7, .5)))), 2.) + uA * 2. + room(reflect(rd, m)) * .35) * (.55 + .45 * smoothstep(0., .08, z.z)); } }
    float tc = dot(-ro + vec3(.7, vec2(.5, .05)), rd), tt = tc - .75; bool hit = false; if (length(ro + rd*tc - vec3(.7, vec2(.5, .05))) < .56) for (int i = 0; i < 48; i++) { float d = cal(ro + rd*tt); if (d < .0015) { hit = true; break; } tt += d * .8; if (tt > tc + .8) break; }
    if (hit && (tt < t || r > 1.)) { vec3 k = ro + rd*tt; vec2 e = vec2(.0015, -.0015); vec3 m = normalize(e.xyy*cal(k+e.xyy) + e.yyx*cal(k+e.yyx) + e.yxy*cal(k+e.yxy) + e.xxx*cal(k+e.xxx)); vec3 Ld = normalize(vec3(.25, .85, .75)), rf = reflect(rd, m);
      c = uC * (uL * (.07 + 1.05 * pow(sat(dot(m, Ld)), 1.5) + .16 * sat(dot(m, vec3(.7, -.5, .5)))) + uA * 1.5); c += uL * pow(sat(dot(rf, Ld)), 40.) * .55 + room(rf) * (.04 + .5*pow(1. - sat(dot(m, -rd)), 5.)); } }
  return c; }` };
