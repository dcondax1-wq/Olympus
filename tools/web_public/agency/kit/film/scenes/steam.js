/* A fresh cup (or bowl) with steam climbing through the light. */
export default { id: 'steam', name: 'Rising steam', loop: 8, tint: [1, -1], still: .3, material: 'Steam',
  frame: { full: [0, -.38, .95], wide: [0, -.42, .95], tall: [0, -.1, .82], fullTall: [0, -.75, 1.05] },
  looks: {
    white: { name: 'White cup', c: ['#141012', '#efe9e4', '#4a2413', '#ffe9d6'], v: [0, 1, 0, 0] },
    black: { name: 'Black cup', c: ['#0d0f12', '#3a3f47', '#5b2f19', '#eaf3ff'], v: [0, 1, 0, 0] },
    clay: { name: 'Clay bowl', c: ['#171110', '#a5553a', '#c8451d', '#ffe6d8'], v: [1, 1.25, 0, 0] },
    green: { name: 'Green tea', c: ['#0b1512', '#dfe7e2', '#5f8a3a', '#f0fff6'], v: [0, .8, 1, 0] },
    blue: { name: 'Blue morning', c: ['#0c1624', '#3d6f9c', '#4a2413', '#dcecff'], v: [0, 1.1, 0, 0] } },
  glsl: `
float cyl(vec3 p, float r, float h, float k){ vec2 d = vec2(length(p.xz) - r, abs(p.y) - h) + k; return min(max(d.x, d.y), 0.) + length(max(d, 0.)) - k; }
vec2 M(vec3 p){ float b = uV.x, hh = mix(.44, .32, b), top = sat(p.y / (2.*hh)), rr = mix(mix(.42, .6, pow(top, .6)), mix(.36, .86, pow(top, .55)), b);
  vec3 q = p - vec3(0., hh, 0.); float o = cyl(q, rr, hh, .035) * .8, inn = cyl(q - vec3(0., .09, 0.), rr - .045, hh, .03) * .8, d = max(o, -inn);
  if (b < .5) { vec3 k = p - vec3(.61, vec2(.47, 0.)); k.y *= .86; float t = length(vec2(length(k.xy) - .215, k.z * .8)) - .05; d = min(d, max(t, -(length(p.xz) - .5))); }
  vec2 m = vec2(d, 1.); float s = max(cyl(p - vec3(0., -.015, 0.), .98 + b*.2, .022, .02), -9.) ; if (s < m.x) m = vec2(s, 1.2);
  float lq = max(length(p.xz) - rr + .03, abs(p.y - (2.*hh - .15)) - .01); if (lq < m.x) m = vec2(lq, 2.); if (p.y + .05 < m.x) m = vec2(p.y + .05, 3.); return m; }
vec3 nn(vec3 p){ vec2 e = vec2(.002, -.002); return normalize(e.xyy*M(p+e.xyy).x + e.yyx*M(p+e.yyx).x + e.yxy*M(p+e.yxy).x + e.xxx*M(p+e.xxx).x); }
float sh(vec3 p, vec3 l){ float r = 1., t = .03; for (int i = 0; i < 22; i++) { float d = M(p + l*t).x; r = min(r, 9.*d/t); t += clamp(d, .03, .2); if (r < .01 || t > 3.) break; } return sat(r); }
float smoke(vec2 q){ float y = q.y; if (abs(q.x) > 1.6 || y < -.1 || y > 2.05) return 0.; vec3 pr = vec3(256., 6., 4.); float z = uP * 4.;
  vec2 w = vec2(pn(vec3(q.x*1.5 + 40., y*1.2 - uP*6., z), pr), pn(vec3(q.x*1.5 + 80., y*1.2 - uP*6. + 2., z), pr)) - .5;
  q.x += w.x * (.25 + y * .62); q.y += w.y * .5; vec3 p2 = vec3(256., 12., 4.);
  float a = pn(vec3(q.x*4.2 + 20., q.y*1.5 - uP*6., z), vec3(256., 6., 4.)), b = pn(vec3(q.x*9. + 60., q.y*3.2 - uP*12., z), p2);
  float rd = 1. - abs(a*2. - 1.); float d = pow(rd, 3.) * .8 + a * b * .55; float wd = .34 + y * .17 + .1*uV.x; d *= exp(-q.x * q.x / (wd * wd * .34)) * smoothstep(1.25, .5, abs(q.x)); return d * smoothstep(-.05, .3, y) * smoothstep(2.0, .3, y); }
vec3 film(vec2 p){
  vec3 ro = vec3(0., 1.95, 3.45), ta = vec3(0., .42, 0.), ww = normalize(ta - ro), uu = normalize(cross(ww, vec3(0., 1., 0.))), vv = cross(uu, ww), rd = normalize(p.x*uu + p.y*vv + 2.9*ww);
  vec3 L = normalize(vec3(.75, .85, -.65)), c; float t = 9., tg = rd.y < -.001 ? (-.05 - ro.y) / rd.y : 1e3, ax = -dot(ro.xz, rd.xz) / dot(rd.xz, rd.xz); vec2 m; bool hit = false;
  if (length(ro.xz + rd.xz * ax) < 1.25 && (rd.y < 0. || ro.y < 1.)) { t = max(ax - 1.4, (.97 - ro.y) / min(rd.y, -1e-3)); for (int i = 0; i < 64; i++) { m = M(ro + rd*t); if (m.x < .0015) { hit = true; break; } t += m.x; if (t > min(tg + .1, ax + 1.5)) break; } }   /* only rays that pass the cup are walked */
  if (!hit && tg < 9.) { t = tg; m = vec2(0., 3.); hit = true; }
  vec3 back = uA * (.5 + 1.5 * exp(-dot(p - vec2(.7, 1.1), p - vec2(.7, 1.1)) * .7)) + uL * .05 * exp(-dot(p - vec2(.8, 1.2), p - vec2(.8, 1.2)) * 1.1);
  if (hit) { vec3 q = ro + rd*t, n = m.y > 2.5 ? vec3(0., 1., 0.) : nn(q), alb = uB; float gl = .5, k = dot(q.xz, q.xz);
    if (m.y > 2.5) { alb = uA * (1.1 + .5 * fb(q.xz * vec2(1.5, 14.))); gl = .16; }
    else if (m.y > 1.9) { n = normalize(vec3(.02 * wave(1., q.x*1.2), 1., .02 * wave(2., q.z))); alb = uC * .55; gl = .8; vec2 z = q.xz * 2.4; float r = length(z);
      if (uV.x < .5 && uV.z < .5) { float ht = 9.; for (int i = 0; i < 4; i++) { vec2 h = z * (1.25 + float(i)*.42) + vec2(0., -.12 + float(i) * .16); h.y = -h.y; h.x = abs(h.x); float d = h.x + h.y > 1. ? length(h - vec2(.25, .75)) - .354 : min(length(h - vec2(0., 1.)), length(h - .5*max(h.x + h.y, 0.))) * sign(h.x - h.y); ht = i == 0 ? d : max(ht, i % 2 == 1 ? -d : -1e3); if (i % 2 == 0 && i > 0) ht = min(ht, d); }
        alb = mix(alb, vec3(.86, .66, .47), smoothstep(.04, -.04, ht) * .92); alb = mix(alb, vec3(.42, .2, .09), smoothstep(1.02, 1.28, r)); }
      else if (uV.x > .5) { float f = fb(q.xz * 7.); alb = mix(uC * .5, uC * 1.3, f); alb = mix(alb, vec3(.05, .22, .04), smoothstep(.63, .67, ns(q.xz * 17. + 40.) * .6 + ns(q.xz * 37. + 9.) * .4) * .9); } }
    float df = sat(dot(n, L)) * (length(q.xz + vec2(.6, -.5)) > 2.4 ? 1. : sh(q + n*.004, L)), am = .5 + .5*n.y, bk = sat(dot(n, normalize(vec3(-.6, .3, .6)))); vec3 rf = reflect(rd, n); float fr = .04 + .96*pow(1. - sat(dot(n, -rd)), 5.);
    float ao = sat(.35 + M(q + n*.16).x / .16 * .65); c = alb * (uL * df * 1.8 + (uA*1.6 + .07) * am * ao + uL * .42 * bk * ao); c += room(rf) * fr * gl * ao + uL * pow(sat(dot(rf, L)), 90.) * gl * 1.6 * df;
    if (m.y > 2.5) c = mix(c, back, smoothstep(1.3, 3.6, length(q.xz - vec2(0., .4)))); } else c = back;
  float rim = mix(.62, .5, uV.x); vec2 s = vec2(p.x, p.y - rim + .28); float d = smoke(s) + .45 * smoke(vec2(-s.x*1.15 + .1, s.y*.9)); d *= uV.y; float in_ = smoothstep(rim - .3, rim - .02, p.y);
  float lit = .35 + .9 * smoothstep(-.6, .7, p.x + p.y*.3); return c + uL * d * in_ * lit * .62; }` };
