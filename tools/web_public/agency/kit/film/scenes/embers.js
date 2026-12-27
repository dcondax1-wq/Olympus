/* A wood fire: tongues of flame, sparks that climb and go out. */
export default { id: 'embers', name: 'Open fire', loop: 6, still: .3, material: 'Fire',
  frame: { full: [0, -.1, .95], wide: [0, 0, .95], tall: [0, .2, .85], fullTall: [0, -.55, .95] },
  looks: {
    grill: { name: 'Grill', c: ['#0d0706', '#ff3d08', '#ff9a4a', '#fff0df'], v: [1, 1, 0, 0] },
    hearth: { name: 'Hearth', c: ['#110a08', '#f0480f', '#ffa55c', '#fff2e6'], v: [.8, .5, 0, 0] },
    oven: { name: 'Oven coals', c: ['#0e0605', '#e02a06', '#ff7a30', '#ffe9d8'], v: [.45, 1.4, 0, 0] } },
  glsl: `
float fire(vec2 q, float s){ float k = 2.; vec3 p1 = vec3(256., 12., 3.); float z = uP * 3.; vec2 w = vec2(pn(vec3(q.x * 1.5 + s, q.y * 1.1 - uP * 12., z), p1) - .5, 0.); q.x += w.x * (.25 + .5 * sat(q.y + 1.)); 
  float a = pn(vec3(q.x * 2.4 + s * 3., q.y * 1.25 - uP * 12., z), p1), b = pn(vec3(q.x * 5.3 + s, q.y * 2.4 - uP * 24., z), vec3(256., 24., 3.)), c = pn(vec3(q.x * 11. + s, q.y * 4.6 - uP * 48., z), vec3(256., 48., 3.)); return a * .55 + b * .3 + c * .15; }
vec3 film(vec2 p){
  vec3 c = uA * (.6 + .5 * exp(-dot(p, p))) + uB * .05 * exp(-length(p + vec2(0., 1.)) * 1.1); float y = p.y + .95; 
  for (int i = 0; i < 2; i++) { float s = float(i) * 37. + 5.; float n = fire(p * (i == 0 ? .8 : 1.15) + vec2(0., i == 0 ? .0 : .1), s); float H = uV.x * (i == 0 ? 1.55 : 1.15) * (1.05 - .30 * p.x * p.x); float f = n * 1.75 - y / max(H, .05) * .95 - .10; f *= smoothstep(-.25, .05, y); float o = smoothstep(.0, .55, f), m = smoothstep(.28, .85, f), h = smoothstep(.62, 1.15, f);
    c += (i == 0 ? .55 : 1.) * (uB * o * 1.1 + uC * m * 1.0 + uL * h * .9); }
  /* logs / coals at the bottom, dark crust over glow */
  float lg = 9., gx = 0.; vec2 lp = vec2(0.); for (int i = 0; i < 4; i++) { float k = float(i); vec2 o = vec2(-.72 + k * .48, -1.0 + .10 * mod(k, 2.)); vec2 q = rot((k - 1.5) * .30 + .25 * (mod(k, 2.) - .5)) * (p - o); vec2 dd = abs(q) - vec2(.52, .10); float d = length(max(dd, 0.)) + min(max(dd.x, dd.y), 0.) - .05; if (d < lg) { lg = d; lp = q + k * 7.; gx = q.y; } }
  float cr = fb(lp * vec2(7., 15.)); vec2 cell = lp * vec2(9., 14.); float ck = abs(ns(cell) - .5) * 2.; float gw = pow(sat(1. - ck * 1.6), 3.) * (.65 + .35 * pn(vec3(lp * 3., uP * 4.), vec3(512., 512., 4.))); vec3 log_ = uA * (.7 + 1.4 * cr) + uB * gw * 1.9 * uV.y + uC * pow(gw, 3.) * 1.2 * uV.y + uB * .55 * smoothstep(.02, .15, gx) * cr; c = mix(c, log_, smoothstep(.012, -.012, lg));
  for (int i = 0; i < 40; i++) { float k = float(i), sp = 1. + floor(q1(k + 60.) * 2.), a = fract(uP * sp + q1(k + 10.)); vec2 o = vec2((q1(k + 20.) - .5) * 2.2, -.95 + a * 2.7); o.x += .16 * sin(a * 9. + k) + .10 * sin(a * 17. + k * 3.); float r = .004 + .007 * q1(k + 30.); vec2 d = p - o; d = rot(.4 * cos(a * 9. + k)) * d; d.y *= .45; float l = length(d); float life = smoothstep(0., .08, a) * smoothstep(1., .35, a) * (.7 + .3 * wave(6., k * .37)); c += (uC * smoothstep(r * 1.6, r * .3, l) * 3.4 + uB * .0016 / (l * l + .0012) * .16) * life; }
  return c; }` };
