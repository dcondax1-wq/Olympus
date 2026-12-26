/* A clean gas burner: a ring of steady blue flames around an iron cap. */
export default { id: 'flame', name: 'Clean flame', loop: 4, still: .2, material: 'Heat',
  frame: { full: [0, -.15, .95], wide: [-.06, -.12, .82], tall: [0, .05, .85], fullTall: [0, -.15, 1.05] },
  looks: {
    blue: { name: 'Blue gas', c: ['#070b12', '#1f6bff', '#8fe0ff', '#eaf6ff'], v: [1, 0, 0, 0] },
    low: { name: 'Low flame', c: ['#0a0d12', '#2a78ff', '#a5e8ff', '#eaf6ff'], v: [.62, 0, 0, 0] },
    copper: { name: 'Copper kitchen', c: ['#140b08', '#2f74ff', '#9fe2ff', '#ffe6d6'], v: [1, 0, 0, 0] },
    forge: { name: 'Workshop heat', c: ['#120806', '#ff4a12', '#ffb27a', '#fff0e6'], v: [1.25, 0, 0, 0] } },
  glsl: `
vec3 jets(vec2 p, float front){ vec3 s = vec3(0.); const float N = 26.;
  for (float i = 0.; i < N; i++) { float a = (i + .5) / N * TAU, sn = sin(a); if (sn * front > 0.) continue; float dep = 1. - .16 * sn; vec2 b = vec2(cos(a) * .80, sn * .27 - .02);
    float fl = pn(vec3(i * 3.1, uP * 12., 1.), vec3(512., 12., 8.)), f2 = pn(vec3(i * 5.7 + 9., uP * 20., 2.), vec3(512., 20., 8.)); float H = (.40 + .10 * fl + .05 * f2) * uV.x * dep; vec2 q = p - b; float y = q.y / H; if (y < -.12 || y > 1.35) continue;
    float lean = cos(a) * .16 * y * y * uV.x + (f2 - .5) * .05 * y * y; float x = (q.x - lean) / (.062 * dep); float w = .55 + 1.1 * sat(y * 2.4) * (1. - sat(y)) * 1.5; w *= sqrt(sat(1.06 - y)); float o = sat(1. - abs(x) / max(w, .01));
    float edge = smoothstep(0., .35, o) * (1. - .72 * smoothstep(.3, 1., o)); float base = smoothstep(-.08, .06, y); s += uB * (edge * 1.25 + o * .30) * base * (1.15 - y * .75) * step(y, 1.06);
    float yc = y / .46, wc = .5 * sqrt(sat(1. - yc)); float ic = smoothstep(0., .3, sat(1. - abs(x) / max(wc, .01))) * step(yc, 1.) * smoothstep(-.08, .1, y); s += uC * ic * (.75 + .5 * (1. - yc)); s += uB * uC * .25 * exp(-abs(x) * .55) * sat(1.2 - y) * base; }
  return s; }
vec3 film(vec2 p){
  float gl = .92 + .08 * wave(3., 0.) ; vec3 c = uA * (.7 + .5 * exp(-dot(p, p))); float e = length((p - vec2(0., -.08)) / vec2(1.75, .66));
  vec3 plate = uA * 1.5 + .012; float ref = exp(-pow((length((p - vec2(0., -.12)) / vec2(1., .36)) - .92) * 3.2, 2.)); plate += (uB * .42 + uC * .04) * ref * gl; plate += uL * .05 * smoothstep(.06, .0, abs(e - .97)) * sat(.5 - p.y); plate *= .85 + .3 * ns(vec2(p.x * 3., p.y * 160.));
  c = mix(c, plate, smoothstep(1., .985, e)); c += jets(p, -1.);
  /* burner head: wall with slots, then the cap */
  vec2 q = p - vec2(0., -.02); float top = length((q - vec2(0., .02)) / vec2(.765, .255)), low = length((q + vec2(0., .11)) / vec2(.79, .265)); float wall = max(min(low, max(abs(q.x) / .785, abs(q.y + .045) / .068)), 0.);
  if (wall < 1.) { float a = acos(clamp(q.x / .785, -1., 1.)); float sl = abs(fract(a / TAU * 26.) - .5); vec3 w = uA * 1.8 + uL * .10 * pow(sat(1. - abs(q.x + .35) * 2.2), 2.) + uB * .35 * smoothstep(-.3, .0, q.y); w = mix(w, uB * 1.6 + uC * .5, smoothstep(.10, .05, sl) * smoothstep(-.13, -.08, q.y - .25 * (sqrt(1. - sat(q.x*q.x / .62)) * -1. ) - .13) * .55); c = w; }
  if (top < 1.) { vec3 k = uA * 1.7 + .01; k += uL * .22 * exp(-pow((q.x + .22) * 2.2 + q.y * 3., 2.) * 1.4) * (.7 + .5 * ns(vec2(q.x * 40., q.y * 130.))); k += uB * .45 * smoothstep(.80, 1., top) * gl; k *= 1. - .35 * smoothstep(.05, .0, abs(top - .72)); k += uL * .10 * smoothstep(.03, .0, abs(top - .70)) * sat(.4 - q.y * 2.); c = k; }
  c += jets(p, 1.);
  return c + uB * .06 * exp(-length((p - vec2(0., .15)) * vec2(1., 1.5)) * 1.4) * gl; }` };
