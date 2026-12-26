/* A glazed doughnut turning slowly, sprinkles and all. */
export default { id: 'donut', name: 'Glazed ring', loop: 10, tint: [1, -1], still: .06, material: 'Pastry',
  frame: { full: [0, -.02, .92], wide: [-.04, 0, .92], tall: [0, .02, .88], fullTall: [0, 0, .98] },
  looks: {
    pink: { name: 'Strawberry', c: ['#2a1016', '#ee6f93', '#ffffff', '#fff4ee'], v: [1, 0, 0, 0] },
    choc: { name: 'Chocolate', c: ['#1a0f0b', '#4d2212', '#ff8a5c', '#fff1e6'], v: [1, 0, 0, 0] },
    white: { name: 'Vanilla', c: ['#141d2b', '#f1ebe4', '#5aa9e6', '#ffffff'], v: [1, 0, 0, 0] },
    plain: { name: 'Plain glaze', c: ['#1d120d', '#efd3c2', '#ffffff', '#fff3ea'], v: [0, 1, 0, 0] } },
  glsl: `
float smx(float a, float b, float k){ float h = sat(.5 + .5 * (a - b) / k); return mix(b, a, h) + k * h * (1. - h); }
vec3 M(vec3 p){ /* distance, part, sprinkle id */
  float a = atan(p.z, p.x), rr = length(p.xz) - .66; vec2 t = vec2(rr, p.y * 1.10); float bump = .012 * sin(a * 3. + 1.) + .008 * sin(a * 7.); float d = length(t) - .345 - bump; float gl = length(t) - .372 - bump;
  float side = rr > 0. ? 1. : 0.; float edge = -.02 + .055 * sin(a * 6. + side * 2.) + .035 * sin(a * 11. + 1. + side) + .02 * sin(a * 17.); gl = smx(gl, (edge - p.y) * .7, .05) ; vec3 m = vec3(d, 1., 0.); if (gl < m.x) m = vec3(gl, 2., 0.);
  if (uV.x > .5 && p.y > .04 && abs(length(t) - .38) < .12) { float ta = atan(t.y, t.x); const float N = 34.; float ring = floor(ta / (PI / 8.)); float A = a / TAU * N + mod(ring, 2.) * .5; for (int j = 0; j < 2; j++) { float ca = floor(A) + float(j) * (fract(A) > .5 ? 1. : -1.); float id = mod(ca, N) + ring * 57. + 300.; if (h1(id) > .60) continue; float ac = (ca + .5 - mod(ring, 2.) * .5 + (h1(id + 9.) - .5) * .5) / N * TAU, tc = (ring + .5 + (h1(id + 19.) - .5) * .5) * PI / 8.; float da = a - ac; da -= TAU * floor(da / TAU + .5);
      vec2 u = vec2(da * (.66 + rr), (ta - tc) * .38); u = rot(h1(id + 29.) * PI) * u; float s = length(vec3(max(abs(u.x) - .034, 0.), u.y, length(t) - .372 - bump - .010)) - .0145; if (s < m.x) m = vec3(s, 3., id); } }
  return m; }
vec3 film(vec2 p){
  vec3 ro = vec3(0., 0., 5.), rd = normalize(vec3(p, -3.55)); vec2 g = p - vec2(-.5, .7); vec3 bg = mix(uA * .55, uB, .10 + .16 * exp(-dot(g, g) * .8)) * .8 + uA * .35; vec3 c = bg; float bob = .025 * wave(1., 0.); 
  mat2 T = rot(.92 + .05 * wave(1., .3)), S = rot(.16), Y = rot(uP * TAU); float b = 5. - 1.15, t = b; vec3 m; bool hit = false; if (length(p * 5. / 3.55 - vec2(0., bob)) < 1.22) for (int i = 0; i < 88; i++) { vec3 q = ro + rd*t; q.y -= bob; q.yz = T * q.yz; q.xy = S * q.xy; q.xz = Y * q.xz; m = M(q); if (m.x < .0012) { hit = true; break; } t += m.x * .72; if (t > b + 2.6) break; }
  if (!hit) return c;
  vec3 q = ro + rd*t; q.y -= bob; q.yz = T * q.yz; q.xy = S * q.xy; q.xz = Y * q.xz; vec2 e = vec2(.0016, -.0016); vec3 n = normalize(e.xyy*M(q+e.xyy).x + e.yyx*M(q+e.yyx).x + e.yxy*M(q+e.yxy).x + e.xxx*M(q+e.xxx).x);
  float ao = sat(.3 + .7 * M(q + n * .12).x / .12); vec3 w = n; w.xz = w.xz * Y; w.xy = w.xy * S; w.yz = w.yz * T; vec3 L = normalize(vec3(-.55, .75, .65)); float df = sat(dot(w, L)), wrap = sat(dot(w, L) * .6 + .4), fr = .04 + .96 * pow(1. - sat(dot(w, -rd)), 5.); vec3 rf = reflect(rd, w);
  if (m.y < 1.5) { float eq = exp(-pow(q.y * 9. + .1, 2.)); float cr = fb(vec2(atan(q.z, q.x) * 6., q.y * 26.) + 30.) ; float po = ns(q.xz * 46. + q.y * 33.); vec3 al = mix(vec3(.50, .20, .065), vec3(.80, .50, .27), eq * .8); al *= .78 + .35 * cr; al *= 1. - .25 * smoothstep(.65, .9, po); c = al * uL * (wrap * wrap * 1.15 + .14) * ao; c += al * pow(1. - sat(dot(w, -rd)), 3.) * .35; c += uL * .05 * pow(sat(dot(rf, L)), 12.); }
  else { vec3 al = uB; if (m.y > 2.5) { float k = h1(m.z + 40.); al = k < .3 ? uC : k < .52 ? vec3(.95) : k < .72 ? vec3(.10, .52, .85) : k < .86 ? vec3(.95, .30, .16) : vec3(.20, .68, .42); } else if (uV.y > .5) al = mix(uB, vec3(.6, .28, .1), .22 + .2 * ns(q.xz * 9.));
    c = al * uL * (wrap * wrap * 1.0 + .16) * mix(ao, 1., .3); c += al * uB * .16 * (1. - sat(dot(w, -rd))); float sp = sat(dot(rf, L)); vec3 r = uL * (smoothstep(.93, .965, sp) * .85 + pow(sp, 22.) * .22) + uL * .35 * smoothstep(.86, .93, dot(rf, normalize(vec3(.85, .1, .5)))); c += r * (m.y > 2.5 ? .45 : 1.) + (uL * .55 * smoothstep(.1, .9, rf.y) + uA) * fr * .9; }
  return c; }` };
