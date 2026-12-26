/* A sheet of fine cloth breathing in slow air. */
export default { id: 'silk', name: 'Flowing silk', loop: 10, tint: [1, 2], still: .2, material: 'Cloth',
  frame: { full: [0, 0, .8], wide: [0, 0, .85], tall: [0, 0, .8], fullTall: [0, 0, .9] },
  looks: {
    pearl: { name: 'Pearl', c: ['#332a2b', '#e6d8d2', '#ffffff', '#ffffff'], v: [1, 0, 0, 0] },
    rose: { name: 'Rose', c: ['#2a1218', '#c98088', '#ffe3e0', '#fff6f4'], v: [1, 0, 0, 0] },
    navy: { name: 'Navy', c: ['#060c18', '#1b3a72', '#86aee6', '#eef5ff'], v: [1.1, 0, 0, 0] },
    aqua: { name: 'Aqua', c: ['#062326', '#4fb3b5', '#e2fffb', '#ffffff'], v: [.9, 0, 0, 0] },
    ink: { name: 'Black', c: ['#050506', '#1a1b1f', '#9aa3b2', '#f5f8ff'], v: [1.2, 0, 0, 0] },
    wine: { name: 'Wine', c: ['#14060a', '#6d1428', '#e07a88', '#fff0f0'], v: [1.1, 0, 0, 0] } },
  glsl: `
float H(vec2 q){ float t = TAU * uP; q = rot(-.55) * q; float w = 0.; vec2 z = q; z.y += .30 * sin(z.x * 1.3 + t) + .16 * sin(z.x * 2.9 - t + 1.7); z.y += .34 * (pn(vec3(q * .9 + 20., uP * 3.), vec3(512., 512., 3.)) - .5) * 2.;
  float a = z.y * 2.3 + .7 * sin(z.y * 1.1 + q.x * .7 - t); w = .5 + .5 * sin(a * 1.9); w = pow(w, 1.35) * .62; w += .15 * sin(a * 3.7 + q.x * .8 + t + 1.); w += .03 * sin(a * 7.3 - q.x * 1.1 + 2. * t); return w * uV.x; }
vec3 film(vec2 p){
  vec2 e = vec2(.008, 0.); float h = H(p), hx = H(p + e.xy), hy = H(p + e.yx), lx = H(p - e.xy), ly = H(p - e.yx); vec3 n = normalize(vec3((lx - hx) / (2.*e.x), (ly - hy) / (2.*e.x), 1.35)); float cv = (hx + lx + hy + ly - 4.*h) / (e.x*e.x);
  vec3 V = vec3(0., 0., 1.), T = normalize(vec3(rot(.55) * vec2(1., 0.), 0.)); T = normalize(T - n * dot(T, n)); vec3 c = uA * .5; 
  for (int i = 0; i < 3; i++) { vec3 L = normalize(i == 0 ? vec3(-.55, .75, .75) : i == 1 ? vec3(.9, .1, .45) : vec3(-.2, -.9, .5)), Hh = normalize(L + V); float k = i == 0 ? 1. : i == 1 ? .42 : .22; float df = sat(dot(n, L) * .8 + .2), th = dot(T, Hh); float sh = pow(sat(sqrt(max(0., 1. - th*th))), 40.) * pow(sat(dot(n, Hh)), 9.); c += (uB * df * df * .95 + uC * sh * .85) * uL * k; }
  float fr = pow(1. - n.z, 2.2); c += uC * fr * .22; c *= sat(.72 + h * .75) * sat(1. - cv * .006); vec2 q = rot(-.55) * p;  return c; }` };
