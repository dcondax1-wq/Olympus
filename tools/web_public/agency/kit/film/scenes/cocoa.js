/* A thick, glossy pour: chocolate, sauce, cream or berry turning in the bowl. */
export default { id: 'cocoa', name: 'Slow pour', loop: 6, still: .4, material: 'Food',
  frame: { full: [0, -.15, 1], wide: [0, -.12, 1.05], tall: [0, .1, .95], fullTall: [0, -.25, 1.1] },
  looks: {
    dark: { name: 'Dark chocolate', c: ['#140a07', '#4a1e10', '#8a4526', '#fff0e4'], v: [1, 0, 0, 0] },
    milk: { name: 'Milk chocolate', c: ['#1b0f0a', '#7a3d20', '#c07a4d', '#fff3ea'], v: [1, 0, 0, 0] },
    tomato: { name: 'Tomato sauce', c: ['#160605', '#a81c0c', '#e8502a', '#fff1ea'], v: [1.1, 1, 0, 0] },
    cream: { name: 'Vanilla cream', c: ['#2a2320', '#eadccd', '#fff8ef', '#ffffff'], v: [.8, 0, 0, 0] },
    berry: { name: 'Berry', c: ['#1a0610', '#8c1239', '#e04a78', '#fff0f5'], v: [1, .5, 0, 0] } },
  glsl: `
float H(vec2 x){ float r = length(x) + 1e-4, a = atan(x.y, x.x); float w = pn(vec3(x * 1.3 + 30., uP * 3.), vec3(512., 512., 3.)) - .5; float sp = 2. * a + 7.5 * pow(r, .62) * 1.4 - TAU * uP * 2. + w * 1.6;
  float s = sin(sp); s = 1. - pow(abs(s * .5 - .5), 1.7) * 1.6; float h = s * .085 * smoothstep(.12, .75, r) * exp(-r * .22); h += w * .10 * smoothstep(.2, 1., r); h += .20 * exp(-r * r * 26.) + .05 * exp(-pow(r - .2 - .03 * wave(3., 0.), 2.) * 160.); 
  if (uV.y > .1) h += uV.y * .016 * fb(x * 5.) ; return h * uV.x; }
vec3 film(vec2 p){
  vec3 ro = vec3(0., 2.7, 3.1), ww = normalize(vec3(0., .05, 0.) - ro), uu = normalize(cross(ww, vec3(0., 1., 0.))), vv = cross(uu, ww), rd = normalize(p.x*uu + p.y*vv + 2.35*ww); rd.y = min(rd.y, -.05);
  float t = (.2 - ro.y) / rd.y; vec3 q; for (int i = 0; i < 14; i++) { q = ro + rd*t; t += (q.y - H(q.xz)) * .62 / -rd.y * .9; } q = ro + rd*t; vec2 e = vec2(.012, 0.); float h = H(q.xz); vec3 n = normalize(vec3(h - H(q.xz + e.xy), e.x, h - H(q.xz + e.yx))); float cav = sat(.62 + h * 4.2), str = 0.;
  /* the stream */
  float wob = .012; vec2 c0 = vec2(wob * wave(2., 0.), wob * wave(1., .2)); vec2 o = ro.xz - c0; float A = dot(rd.xz, rd.xz), B = dot(o, rd.xz); float tm = -B / A, yy = ro.y + rd.y * tm; float R = .075 + .10 * exp(-max(yy, 0.) * 6.) + .006 * sin(yy * 9. + TAU * uP * 3.); float D = B*B - A * (dot(o, o) - R*R);
  if (D > 0.) { float ts = (-B - sqrt(D)) / A; vec3 z = ro + rd*ts; if (ts < t && z.y > .08) { q = z; n = normalize(vec3(z.xz - c0, .02).xzy); str = 1.; cav = 1.; } }
  vec3 L = normalize(vec3(-.5, .75, -.45)), rf = reflect(rd, n); float df = sat(dot(n, L) * .6 + .4), fr = .04 + .96 * pow(1. - sat(dot(n, -rd)), 5.);
  vec3 c = str * uB * .25 * uL + mix(uB * .55, uC, sat(h * 3.2 + .12) * .55) * (uL * df * df * 1.15 + uA * 1.5) * cav; c += uB * uC * .35 * (1. - sat(dot(n, -rd)));
  c += room(rf) * (fr * .85 + .035) * (uV.y > .5 ? .8 : 1.) ; float sp = sat(dot(rf, normalize(vec3(-.35, .8, -.6)))); c += uL * (pow(sp, 260.) * 2.4 + pow(sp, 26.) * .12);
  float sp2 = sat(dot(rf, normalize(vec3(.75, .55, -.4)))); c += uL * pow(sp2, 90.) * .5;
  if (uV.y > .8) { vec2 g = floor(q.xz * 5.), f = fract(q.xz * 5.) - .5; float b = h2(g + 70.); vec2 j = (vec2(h2(g + 3.), h2(g + 9.)) - .5) * .5; vec2 k = rot(b * 6.) * (f - j); if (b > .8 && str < .5 && length(q.xz) > .7) c = mix(c, vec3(.05, .16, .03) * (df * 2.), smoothstep(.02, -.01, abs(k.y) - .12 * (1. - pow(abs(k.x) / .3, 2.)))); }
  return mix(c, uA * .7, smoothstep(2.2, 5.5, length(q.xz)) * .85); }` };
