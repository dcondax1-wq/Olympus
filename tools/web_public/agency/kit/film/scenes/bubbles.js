/* Soap bubbles drifting up, thin-film colours, a window in every one. */
export default { id: 'bubbles', name: 'Soap bubbles', loop: 9, tint: [1, 2], still: .55, material: 'Soap',
  frame: { full: [0, 0, .9], wide: [0, 0, .95], tall: [0, 0, .8], fullTall: [0, 0, .95] },
  looks: {
    sky: { name: 'Sky', c: ['#0c4a72', '#4fb7e6', '#c9f1ff', '#ffffff'], v: [1, 0, 0, 0] },
    aqua: { name: 'Aqua', c: ['#064a4c', '#38c0b4', '#c8fff2', '#ffffff'], v: [1, 0, 0, 0] },
    night: { name: 'Night', c: ['#060b16', '#1d3a68', '#8fb8f0', '#f4f9ff'], v: [1, 0, 0, 0] },
    peach: { name: 'Peach', c: ['#5a2430', '#e8848a', '#ffe0d8', '#ffffff'], v: [1, 0, 0, 0] } },
  glsl: `
vec3 thin(float t){ return .5 + .5 * cos(TAU * (t * vec3(1., 1.28, 1.62) + vec3(.02, .10, .28))); }
vec3 film(vec2 p){
  vec3 c = mix(uA * .75, uB * .62, smoothstep(-1.4, 1.5, p.y + p.x * .35)); vec2 s = p - vec2(.9, 1.1); c += uL * .22 * exp(-dot(s, s) * .7); for (int i = 0; i < 12; i++) { float k = float(i); float a = fract(uP + q1(k + 500.)); vec2 o = vec2(q1(k + 5.) * 4. - 2. + .06 * wave(1., q1(k)), -2. + a * 4.); float r = .05 + .10 * q1(k + 45.), d = length(p - o); c += uC * smoothstep(r, r * .7, d) * .10 * smoothstep(r * .3, r, d); }
  float px = 2.2 / min(uR.x, uR.y) / uZ;
  for (int i = 0; i < 22; i++) { float k = float(i), z = k / 21.; float sp = i > 11 ? 1. : 1. ; float a = fract(uP * sp + q1(k + 71.) * .3 + k * .2360); float R = mix(.07, .40, pow(z, 1.9)) * (.85 + .3 * q1(k + 31.)); vec2 o = vec2((fract(k * .7548 + .37 * q1(k + 11.)) * 2. - 1.) * 1.7 + .09 * wave(1., k * .23) + .04 * wave(2., k * .41), mix(-2.1 - R, 2.1 + R, a)); vec2 d = p - o; float wb = 1. + .018 * wave(3., k * .3); d *= vec2(wb, 2. - wb); float l = length(d) / R; if (l > 1.03) continue; l = min(l, 1.); float in_ = smoothstep(1., 1. - px / R * 2., l); float zz = sqrt(max(0., 1. - l*l)); vec2 n = d / R; float fr = .035 + .85 * pow(1. - zz, 2.8);
    float th = .9 + .55 * n.y + .30 * (pn(vec3(n * 2.2 + k * 9., uP * 3.), vec3(512., 512., 3.)) - .5) * 2. + .9 * (1. - zz) + k * .13; vec3 ir = thin(th); vec3 b = c * (1. - .10 * in_) ; b += mix(uC, ir * 1.25, .72) * fr * 1.0; b += ir * uL * .055;
    /* the window and its copy on the far wall */
    vec2 w = n * (1. + .55 * l * l) - vec2(-.42, .50); w = rot(.35) * w; w.y += w.x * w.x * .8; vec2 aw = abs(w); float win = smoothstep(.20, .17, aw.x) * smoothstep(.26, .23, aw.y) * smoothstep(.012, .03, aw.x) * smoothstep(.012, .03, aw.y); b += uL * win * 1.05; w = -n * (1. + .4 * l * l) - vec2(-.44, .52); w = rot(.35) * w; aw = abs(w); win = smoothstep(.13, .10, aw.x) * smoothstep(.17, .14, aw.y) * smoothstep(.008, .02, aw.x) * smoothstep(.008, .02, aw.y); b += uL * ir * win * .45; b += uL * .5 * smoothstep(.93, .985, l) * smoothstep(1., .985, l) * (.4 + .6 * sat(n.y)); c = mix(c, b, in_); }
  return c; }` };
