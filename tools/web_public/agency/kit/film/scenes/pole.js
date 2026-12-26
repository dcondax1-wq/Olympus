/* The barber pole: glass, chrome and a stripe that never stops. */
export default { id: 'pole', name: 'Barber pole', loop: 4, tint: [1, -1], still: 0, material: 'Glass',
  frame: { full: [0, 0, .82], wide: [0, 0, .86], tall: [0, .05, .72], fullTall: [0, 0, 1.0] },
  looks: {
    classic: { name: 'Classic', c: ['#0b0e13', '#c2161d', '#1a4fa3', '#f6faff'], v: [1, 0, 0, 0] },
    ink: { name: 'Black and white', c: ['#0b0b0c', '#101113', '#3b3f47', '#ffffff'], v: [1, 0, 0, 0] },
    green: { name: 'Bottle green', c: ['#07110e', '#0d5a41', '#7c1722', '#f4fff9'], v: [1, 0, 0, 0] } },
  glsl: `
vec3 chrome(vec3 n){ float y = n.y + n.x * .15; vec3 c = mix(uA * .6, uL * .75, smoothstep(-.1, .75, y)); c = mix(c, uA * .3, smoothstep(.06, -.02, y) * smoothstep(-.45, -.1, y)); c += uL * .28 * smoothstep(-.35, -.9, y); c += uL * 1.3 * smoothstep(.10, .03, abs(n.x + .48)) + uL * .5 * smoothstep(.06, .01, abs(n.x - .62)); return c * vec3(.94, .97, 1.); }
vec3 film(vec2 p){
  float px = 2. / min(uR.x, uR.y) / uZ; vec3 c = uA * (.7 + 1.1 * exp(-dot(p - vec2(-.5, .4), p - vec2(-.5, .4)) * .9)); c *= .92 + .10 * ns(p * vec2(60., 60.)); 
  c *= 1. - .55 * exp(-pow((p.x - .20) * 1.9, 2.)) * smoothstep(1.35, .9, abs(p.y + .06));
  float hw = .34, hh = .74, x = p.x / hw; 
  if (abs(x) < 1. && abs(p.y) < hh) { float z = sqrt(1. - x*x), a = asin(x); vec3 n = vec3(x, 0., z); float ri = x / .93; vec3 g; if (abs(ri) < 1.) { float ai = asin(ri), zi = sqrt(1. - ri*ri); float u = p.y * 1.32 + ai / PI * .82 - uP; float f = fract(u) ; float w = fwidth(u) * 1.2 + .003; vec3 wh = vec3(.86, .88, .90); float s1 = smoothstep(0., w, f) * smoothstep(.30 + w, .30, f), s2 = smoothstep(.5, .5 + w, f) * smoothstep(.72 + w, .72, f); g = mix(mix(wh, uB, s1), uC, s2); float df = .22 + .95 * pow(sat(dot(vec3(ri, 0., zi), normalize(vec3(-.45, 0., .85)))), 1.5); g *= df * uL * 1.02; g += g * .25; } else g = uA;
    g *= 1. - .55 * smoothstep(hh - .16, hh, abs(p.y)); float fr = pow(1. - z, 2.6); g = mix(g, chrome(n), fr * .75); g += uL * (.95 * smoothstep(.055, .03, abs(x + .52)) + .28 * smoothstep(.03, .012, abs(x + .38)) + .34 * smoothstep(.035, .015, abs(x - .70))) * smoothstep(hh, hh - .05, abs(p.y)); c = mix(c, g, smoothstep(px, -px, abs(p.x) - hw)); }
  for (int s = -1; s <= 1; s += 2) { float sg = float(s); vec2 q = vec2(p.x, p.y * sg - hh); 
    float w = .40, d; vec3 n; 
    if (q.y > -.02 && q.y < .30) { float yy = q.y; float R = yy < .07 ? .40 + .02 * sqrt(max(0., 1. - pow((yy - .025) / .045, 2.))) : yy < .10 ? .355 : yy < .25 ? .385 : .40 + .015 * sqrt(max(0., 1. - pow((yy - .275) / .025, 2.))); float cx = p.x / R; if (abs(cx) < 1.) { float t = yy < .07 ? (yy - .025) / .045 : yy > .25 ? (yy - .275) / .025 : yy < .10 ? 0. : 0.; float z = sqrt(max(0., 1. - cx*cx)); n = normalize(vec3(cx, sg * t * .9, z * sqrt(max(.05, 1. - t*t * .8)))); vec3 m = chrome(vec3(n.x, n.y + .28 * z - .05, n.z)); m *= yy > .07 && yy < .10 ? .35 : 1.; c = mix(c, m, smoothstep(px, -px, abs(p.x) - R)); } }
    vec2 b = vec2(p.x, q.y - .30) / vec2(.33, .25); float l = length(b); if (l < 1. && b.y > 0.) { float z = sqrt(1. - l*l); c = mix(c, chrome(vec3(b.x, b.y * sg, z)), 1.); }
    vec2 k = (vec2(p.x, q.y - .60)) / .085; l = length(k); if (l < 1.) c = mix(c, chrome(vec3(k.x, k.y * sg, sqrt(1. - l*l))), smoothstep(1., .94, l)); }
  return c; }` };
