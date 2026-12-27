/* The move detective, part 3: light. One WebGL2 layer between the heat wall and the candles: a dark stage, the glass candle, a rib of light for every 2-point price (sold to the left,
   bought to the right, brightness = contracts), the walls that soaked a push up. One draw call, one buffer written in place. Nothing here knows about words. */
(function (root) {
  'use strict';
  const VS = `#version 300 es
  layout(location=0) in vec4 r; layout(location=1) in vec4 c; layout(location=2) in vec4 p; uniform vec2 R; uniform float dpr; out vec2 v; flat out vec4 C,P; flat out vec2 H;
  void main(){ vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.; float g=p.x<.5?0.:p.x<1.5?20.:p.x<2.5?34.:p.x<3.5?0.:16.; H=r.zw; v=q*(r.zw+g); C=c; P=p; vec2 s=(r.xy+v)*dpr; gl_Position=vec4(s.x/R.x*2.-1.,1.-s.y/R.y*2.,0,1); }`;
  const FS = `#version 300 es
  precision highp float; in vec2 v; flat in vec4 C,P; flat in vec2 H; uniform float dpr; out vec4 o;
  float box(vec2 p,vec2 b,float r){ vec2 d=abs(p)-b+r; return length(max(d,0.))+min(max(d.x,d.y),0.)-r; }
  void main(){ int k=int(P.x+.5); vec3 col=C.rgb; float a=C.a;
   if(k==0){ float f=P.y>0.?smoothstep(0.,P.y,v.x+H.x):1., t=P.z>0.?smoothstep(0.,P.z,v.y+H.y):1.; a*=f*t; o=vec4(col*a,a); return; }           // the stage: covers what is behind it
   if(k==1){ float d=box(v,H,min(1.5,min(H.x,H.y))), m=clamp(.5-d*dpr,0.,1.), t=clamp((v.x*P.y+H.x)/max(2.*H.x,1.),0.,1.), e=max(d,0.), h=P.z;                                  // a rib: P = side, heat, hot
    float tip=exp(-(1.-t)*2.*H.x/3.), y=v.y/max(H.y,.5), bone=.55+.45*sqrt(max(0.,1.-y*y));
    vec3 body=col*(.40+.80*h)*(.50+.50*t)+vec3(.95,.98,1.)*(tip*(.12+.40*h)+h*h*h*.42+P.w*.34);
    float g=(exp(-e/1.9)*.34+exp(-e/6.)*.20)*(.16+1.10*h*h+P.w*.45)*smoothstep(20.,12.,e); o=vec4((body*bone*m+col*g*(1.-m))*a,m*.8*a); return; }
   if(k==2){ float d=box(v,H,min(P.y,min(H.x,H.y))), i=max(-d,0.), e=max(d,0.), m=clamp(.5-d*dpr,0.,1.), side=v.x/max(H.x,1.), up=.5-.5*v.y/max(H.y,1.); if(P.z<.5) up=1.-up;                     // the glass
    float edge=exp(-abs(d)*1.7), rim=exp(-i/7.)*.20+exp(-i/22.)*.08, halo=(exp(-e/3.)*.24+exp(-e/12.)*.17)*(1.-m)*smoothstep(34.,18.,e);
    vec3 q=col*(edge*(.62+.5*up)+rim*m*(.55+.7*up)+halo+.022*m)+vec3(.9,.97,1.)*(edge*.30*up+exp(-pow((side+.945)/.014,2.))*.10*up*m); o=vec4(q*a,0.); return; }
   if(k==3){ vec2 q=v/H; float g=exp(-dot(q,q)*3.6)-.027; o=vec4(col*a*max(g,0.),0.); return; }                                                                                                   // a soft light
   if(k==5){ float d=box(v,H,min(P.y,min(H.x,H.y))), m=clamp(.5-d*dpr,0.,1.); o=vec4(col*a*m,a*m); return; }                                                                                     // the candle's own body, before it turns to glass
   float d=box(v,H,min(H.x,H.y)), m=clamp(.5-d*dpr,0.,1.), e=max(d,0.); float s=P.z>0.?step(.5,fract(((H.x>H.y?v.x:v.y)+P.w)/P.z)):1.; o=vec4(col*a*(m*s+(exp(-e/2.)*.3+exp(-e/6.)*.16)*P.y*(1.-m)*smoothstep(16.,9.,e)),m*.5*a*s); }`;
  root.DetectLight = function (S, geo, sm, ease) {
    let gl, pr, uR, uD, va, vb, n = 0; const F = 12, MAX = 900, buf = new Float32Array(MAX * F), BUY = [.27, .74, 1], SELL = [1, .36, .27], WHITE = [.93, .97, 1];
    const add = (k, x, y, w, h, c, a, p1, p2, p3) => { if (n >= MAX || a <= .002) return; const i = n++ * F; buf[i] = x; buf[i + 1] = y; buf[i + 2] = w; buf[i + 3] = h; buf[i + 4] = c[0]; buf[i + 5] = c[1]; buf[i + 6] = c[2]; buf[i + 7] = a; buf[i + 8] = k; buf[i + 9] = p1 || 0; buf[i + 10] = p2 || 0; buf[i + 11] = p3 || 0; };
    const cover = (x0, y0, x1, y1, a, fx, fy) => add(0, (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, [0, .004, .012], a, fx, fy), line = (x0, y0, x1, y1, w, c, a, glow, dash) => add(4, (x0 + x1) / 2, (y0 + y1) / 2, Math.max(Math.abs(x1 - x0) / 2, w / 2), Math.max(Math.abs(y1 - y0) / 2, w / 2), c, a, glow || 0, dash || 0);
    const heatOf = (c) => { if (c._h) return c._h; const N = c.rows.length, mx = c.top.n, side = Math.max(...c.rows.map((r) => Math.max(r.b, r.s))), it = c.rows.indexOf(c.top), so = new Map(c.shown.map((s) => [s.k, s])); return (c._h = { side, R: c.rows.map((r, i) => ({ k: r.k, b: r.b, s: r.s, h: Math.pow(r.n / mx, .8), late: Math.abs(i - it) / N, so: so.get(r.k) || null })) }); };
    return {
      init(g) {
        gl = g; const sh = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x)); return x; }; pr = g.createProgram(); g.attachShader(pr, sh(g.VERTEX_SHADER, VS)); g.attachShader(pr, sh(g.FRAGMENT_SHADER, FS)); g.linkProgram(pr); if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(pr)); uR = g.getUniformLocation(pr, 'R'); uD = g.getUniformLocation(pr, 'dpr');
        va = g.createVertexArray(); vb = g.createBuffer(); g.bindVertexArray(va); g.bindBuffer(g.ARRAY_BUFFER, vb); g.bufferData(g.ARRAY_BUFFER, buf.byteLength, g.DYNAMIC_DRAW); for (let i = 0; i < 3; i++) { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, 4, g.FLOAT, false, F * 4, i * 16); g.vertexAttribDivisor(i, 1); } g.bindVertexArray(null);
      },
      dispose(g) { g.deleteProgram(pr); g.deleteBuffer(vb); g.deleteVertexArray(va); },
      draw(g, ch) {
        const c = S.c; if (!c || S.k <= 0) return; n = 0; const q = geo(), P = q.P, k = S.k, a = sm(0, .16, k), id = S.focus ? S.focus.id : '', fd = S.fd || 0, off = id === 'soak' || id === 'minute' || !id ? 1 : 1 - .82 * fd, xa = ch.x(c.t), xb = ch.x(c.end), cx = (xa + xb) / 2, wide = (xb - xa) / q.W, gw = Math.max(ch.bodyW() / 2, q.gw * Math.max(0, wide * 1.12 - .12)), up = c.dir >= 0, col = up ? BUY : SELL, yh = ch.y(c.h), yl = ch.y(c.l), y1 = ch.y(Math.max(c.o, c.c)), y2 = Math.max(y1 + 2, ch.y(Math.min(c.o, c.c))), ppt = P.h / (ch.view.p1 - ch.view.p0), foc = S.focus && S.focus.mark, B = Math.max(1, P.y + P.h);
        const fe = q.big ? 90 : 30; cover(xa - fe, P.y, P.x + P.w, B, .98 * sm(0, .3, k), fe); add(3, cx, (y1 + y2) / 2, q.W * .62, Math.max(90, (yl - yh) * .72), col, .075 * a);
        const solid = 1 - sm(0, .17, k), bw0 = ch.bodyW() / 2; if (solid > .01) { const q1 = up ? [.725, .92, 1] : [1, .525, .455]; add(0, cx, (yh + yl) / 2, .8, (yl - yh) / 2, q1, solid); add(5, cx, (y1 + y2) / 2, gw, (y2 - y1) / 2, q1, solid * .96, (q.big ? 12 : 9) * sm(bw0, bw0 * 5, gw)); }
        // the heat at each price inside
        if (c.rows) {
          const H = heatOf(c), max = q.gw - (q.big ? 8 : 6), hh = Math.max(.55, ppt - Math.min(.45 * ppt, .55)), rows = foc && foc.rows, grow = sm(.34, .98, k);
          for (const r of H.R) { const y = ch.y(r.k + 1), e = ease(Math.max(0, Math.min(1, grow * 1.75 - r.late * 1.1))), dim = (rows && !rows.includes(r.k)) || (S.row != null && S.row !== r.k) ? .3 : off; if (y < P.y - 4 || y > B + 4 || e <= 0) continue; const hot = r.k === c.top.k ? 1 : 0;
            if (r.h > .5 && !rows) add(3, cx + (r.b - r.s) / H.side * max * .4, y, max * (.7 + r.h * .5), Math.max(9, hh * 3.4), r.b >= r.s ? BUY : SELL, .30 * r.h * r.h * e * dim);
            if (r.b) { const w = Math.max(.8, max * r.b / H.side * e); add(1, cx + 1.4 + w / 2, y, w / 2, hh, BUY, a * dim, 1, r.h, r.so && r.so.who > 0 ? .8 : hot * .5); } if (r.s) { const w = Math.max(.8, max * r.s / H.side * e); add(1, cx - 1.4 - w / 2, y, w / 2, hh, SELL, a * dim, -1, r.h, r.so && r.so.who < 0 ? .8 : hot * .5); }
            if (r.so) { const w = max * (r.so.who > 0 ? r.b : r.s) / H.side * e, x = cx + r.so.who * (w + 4.2), wc = r.so.who > 0 ? SELL : BUY, t = sm(.8, 1, k); const th = Math.max(6.5, Math.min(hh * 2.6, hh + 2)); line(x, y - th, x, y + th, 2.6, wc, t * dim, 1.6); } }
          line(cx, yh, cx, yl, 1, WHITE, .55 * a * off, .4); if (S.row == null) { const y = ch.y(c.top.k + 1), t = sm(.7, 1, k); line(cx - gw, y, cx + gw, y, 1, WHITE, .28 * t * off, .5, 5); }
        } else { // not recorded by price: its own five minutes, at their real prices
          const m = c.mins, s = gw * 1.7 / 5, x0 = cx - gw * .85, t = sm(.35, .9, k); 
          for (const b of m) { const i = (b.t - c.t) / 60, x = x0 + s * (i + .5), u = b.c >= b.o, ya = ch.y(Math.max(b.o, b.c)), yb = Math.max(ya + 1.5, ch.y(Math.min(b.o, b.c))), bc = u ? BUY : SELL, on = foc && foc.minute ? (foc.minute === b.t ? 1 : .3) : 1; line(x, ch.y(b.h), x, ch.y(b.l), 1.2, bc, .8 * t * on, .5); add(1, x, (ya + yb) / 2, s * .3, (yb - ya) / 2, bc, t * on, 1, .62, .15); }
        }
        // the glass itself: open to close
        add(2, cx, (y1 + y2) / 2, gw, (y2 - y1) / 2, col, a * (foc && foc.rows ? .6 : 1), q.big ? 12 : 9, up ? 1 : 0); const yc = ch.y(c.c); line(cx - gw, yc, cx + gw, yc, 1.6, WHITE, .5 * a, 1.4);
        // every level it met runs through the glass: bright where the body went through, dashed where only the wick did or price came close. Its clue lights them one after the other
        const L = c._L || (c._L = c.cross.map((w) => [w, 0]).concat(c.poke.map((w) => [w, 1]), c.near.map((w) => [w, 2])).sort((p, r) => (p[0].px - r[0].px) * (up ? 1 : -1))), lv = foc && foc.levels; let was = -99;
        for (let i = 0; i < L.length; i++) { const w = L[i][0], kind = L[i][1], y = ch.y(w.px), hot = lv ? sm(i / (L.length + 1), (i + 1.6) / (L.length + 1), S.fk) : 0, on = lv ? .35 + .65 * hot : id ? 1 - .75 * fd : 1, end = cx - gw + 2 * gw * sm(.2, .8, k), dup = Math.abs(y - was) < 4; was = y;
          line(cx - gw, y, end, y, 1 + .9 * hot, WHITE, (.30 + .65 * hot) * a * on * (dup ? .5 : 1), .3 + .55 * hot, kind ? 7 : 0); if (dup || kind) continue; add(3, cx - gw + 7, y, 13, 9, WHITE, .62 * a * on); line(cx - gw - 4, y, cx - gw + 5, y, 2.6, WHITE, a * on, .8); add(3, cx + gw - 6, y, 11, 7, WHITE, .4 * a * on); line(cx + gw - 4, y, cx + gw + 4, y, 2, WHITE, .85 * a * on, .7); }
        // where ATLAS got in and out by its rules
        for (const t of c.atlas) for (const p of [t.in ? t.entry : null, t.out ? t.px : null]) if (p != null) { const y = ch.y(p), w = sm(.6, 1, k); line(cx - gw, y, cx - gw + 2 * gw * w, y, 1.8, WHITE, .95 * w, 1.5, 12); add(3, cx + gw, y, 13, 9, WHITE, .75 * w); }
        // the ghost of a usual candle, and the part of the move that was given back
        if (foc && foc.size && c.med) { const h = c.med * ppt / 2, m = (yh + yl) / 2, w = gw * .74, t = sm(0, .6, S.fk); for (const y of [m - h, m + h]) line(cx - w, y, cx + w, y, 2, WHITE, .95 * t, 1.4, 7); for (const x of [cx - w, cx + w]) line(x, m - h, x, m + h, 2, WHITE, .95 * t, 1.4, 7); }
        if (foc && foc.close) { const ye = up ? yh : yl, x = cx + gw * .62, t = sm(0, .5, S.fk), y0 = Math.min(yc, ye), y1 = Math.max(yc, ye); line(x, y0, x, y0 + (y1 - y0) * t, 2.4, WHITE, .95, 1.6); for (const y of [y0, y1]) line(x - 8, y, x + 8, y, 2.4, WHITE, .95 * t, 1.6); }
        if (foc && foc.past && foc.levels) { const y = ch.y(foc.levels[0]), ye = foc.past > 0 ? yh : yl, x = cx + gw * .62, t = sm(0, .5, S.fk); line(x, Math.min(y, ye), x, Math.max(y, ye), 2.4, WHITE, .95 * t, 1.6); for (const v of [y, ye]) line(x - 8, v, x + 8, v, 2.4, WHITE, .95 * t, 1.6); }
        g.useProgram(pr); g.bindVertexArray(va); g.bindBuffer(g.ARRAY_BUFFER, vb); g.bufferSubData(g.ARRAY_BUFFER, 0, buf, 0, n * F); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.enable(g.SCISSOR_TEST); const d = ch.gdpr; g.scissor(Math.round(P.x * d), Math.round(g.canvas.height - (P.y + P.h) * d), Math.round(P.w * d), Math.round(P.h * d)); g.uniform2f(uR, g.canvas.width, g.canvas.height); g.uniform1f(uD, d); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, n);
      }
    };
  };
})(window);
