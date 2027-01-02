/* THE BUILD SCENE (2027-01-02): what JARVIS makes is built out of light in front of him. Glass plates with the real names of the real parts fly out of the core,
 * lock into a turning model, then the model turns square-on and lies down exactly where the finished thing stands.
 *   mountBuild(el, { gl, sound, from, stage, still, caption, manual }) -> B        one file, no imports: the Claude-app page bundles it as it is
 *     el       the box the scene fills (it must be positioned). The scene lays its own layer over it and never takes a tap
 *     gl       false = the drawn version without WebGL            sound(name, pan)   'work' | 'part' | 'done' | 'fold', pan -1..1
 *     from     () => ({ x, y, d }) in px inside el: where the core is; the parts come out of it. None = the middle of the lower edge
 *     stage    () => ({ x, y, w, h }) in px inside el: where the model stands. None = the middle        caption false = no words of its own
 *     onEnd    called when nothing of it is on the screen any more (its GL context is given back at once)
 *   B.start({ title, kind, parts: [{ id, label }], page: [w, h] })   what is PLANNED: thin named outlines stand there. kind: site | app | doc | plan ... a page; deck | trip | quiz ... cards; mission ... a tower of floors
 *   B.part(id, { label, box })    this part is REALLY finished: it flies out and locks in. An unknown id is added. box = [x, y, w, h] in px of `page`
 *   B.step(text)                  one real step, in words
 *   B.done(rect | el, { on }) -> Promise<true | false>   square-on, down into that rectangle (client px), uncovered from top to bottom; an element is hidden until then. on(k) = how far, 0..1. No place = it fades where it stands
 *   B.stop() -> Promise           it folds back into the core. B.hurry(), B.on, B.rect(), B.state, B.stats, B.destroy()
 * Never a timer, never an invented step: nothing is solid unless somebody called part(). Light and glass only, no ground: black stays black, no white frame ever.
 * Cost: one WebGL2 context that lives only while something is built, two draw calls of glass, points only while a part flies, a slow machine gets fewer pixels. Test: tests/test_jarvis_build.cjs */
const TAU = Math.PI * 2, cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k, sm = (a, b, x) => { const u = cl((x - a) / (b - a)); return u * u * (3 - 2 * u); }, out = (k, n = 3) => 1 - (1 - cl(k)) ** n;
const FLY = .82, TURN = .78, OPEN = .62, FOLD = .5, MAX = 32, PTS = 150, DIST = 1350, FONT = '"Rajdhani",-apple-system,BlinkMacSystemFont,"SF Pro Display",system-ui,sans-serif';

/* ------------------------------------------------------------------ what a part looks like: its own small drawing, from its own name */
const LOOKS = [['nav', /\b(nav|menu bar|header|top bar|head)\b/i], ['foot', /\b(foot|footer|credits|legal)\b/i], ['hero', /\b(hero|opening|cover|intro|title|welcome|headline|summary|overview|first screen)\b/i], ['map', /\b(map|area|where|route|neighbou?rhoods?|location|places?|served)\b/i],
  ['form', /\b(contact|form|book|booking|order|quote|sign|get in touch|hours|address)\b/i], ['chart', /\b(numbers?|sales|forecast|growth|break.?even|market|chart|revenue|results?|score)\b/i], ['table', /\b(prices?|pricing|costs?|budget|calculator|table|menu|schedule|plans?|packages?|totals?|invoice)\b/i],
  ['tiles', /\b(gallery|photos?|pictures?|work|portfolio|before|after|showcase|looks?)\b/i], ['steps', /\b(how|steps?|process|works|timeline|next|days?|week|roadmap|launch)\b/i], ['rows', /\b(questions?|faq|answers?|tips|list|checklist|rules|notes|risks?|extras?)\b/i], ['cards', /\b(services?|features?|offers?|products?|team|levels?|classes|why|reasons?|benefits|promises?|storm)\b/i]];
const AS = [['tiles', /^(?:logo|posts)$/i], ['hero', /^(?:game|print|flyer|poster|card)$/i], ['table', /^(?:sheet|table|budget|invoice|habits)$/i], ['chart', /^chart$/i], ['rows', /^(?:quiz|checklist)$/i]];      // a name that says nothing: what the whole thing is
export const lookOf = (p) => { if (p.look && /^[a-z]+$/.test(p.look)) return p.look; const as = AS.find(([, r]) => r.test(p.kind || '')); if (as && as[0] === 'tiles') return 'tiles'; return (LOOKS.find(([, r]) => r.test(`${p.id || ''} ${p.label || ''}`.replace(/[_-]+/g, ' '))) || as || ['text'])[0]; };
const WEIGHT = { nav: .62, foot: .72, hero: 2.5, cards: 1.5, steps: 1.05, text: 1.1, tiles: 1.55, map: 1.35, table: 1.35, rows: 1.25, form: 1.4, chart: 1.5 };
const REAL = { nav: 70, foot: 190, hero: 640, cards: 620, steps: 480, text: 440, tiles: 620, map: 480, table: 560, rows: 600, form: 620, chart: 520 };      // its height on a page 390 wide when nobody gives the real box
const FORM = (k) => (/\b(?:decks?|slides?|presentation|quiz|cards|flash ?cards?|posts)\b/i.test(k || '') ? 'cards' : /mission|job|task|tower|research/i.test(k || '') ? 'tower' : 'page');
/** where every part stands in a model w x h: { x, y, z, w, h, ry, rx } from the middle. Pure. f = the part in front (cards) */
export function layout(form, parts, w, h, f = 0) {
  const n = parts.length || 1;
  if (form === 'cards') { const cw = Math.min(w * .84, h * .70 * 16 / 9), c9 = cw * 9 / 16; return parts.map((_, i) => { const d = i - f, a = cl(d, -5, 5), s = Math.sign(a), m = Math.abs(a); return { x: s * (1 - .62 ** m) * cw * .6, y: h / 2 - c9 * .5 - h * .10 + m * 2, z: 56 - m * 96, w: cw, h: c9, ry: -s * Math.min(.62, m * .34), rx: 0, dim: Math.max(0, m - 3.2) }; }); }
  if (form === 'tower') { const gap = Math.min(h * .86 / n, 92), fw = Math.min(w * .84, 520), fd = Math.min(fw * .62, gap * 3.6); return parts.map((_, i) => ({ x: 0, y: (i - (n - 1) / 2) * gap, z: 0, w: fw, h: fd, ry: 0, rx: 1.02, dim: 0 })); }
  const gap = Math.min(7, h / n * .12), all = parts.reduce((a, p) => a + WEIGHT[p.look], 0), free = h - gap * (n - 1), least = Math.min(free / n, 30); let hs = parts.map((p) => Math.max(least, free * WEIGHT[p.look] / all)); const k = free / hs.reduce((a, b) => a + b, 0); hs = hs.map((v) => v * k); let y = -h / 2;
  return parts.map((p, i) => { const q = { x: 0, y: y + hs[i] / 2, z: (p.look === 'hero' ? 44 : p.look === 'nav' ? 66 : p.look === 'foot' ? -6 : [10, 34, -6][i % 3]) * (n > 9 ? .8 : 1), w, h: hs[i], ry: 0, rx: 0, dim: 0 }; y += hs[i] + gap; return q; });
}
/** the drawing of one part in three inks: A = its fine lines, B = what stands out of the glass (buttons, pictures), C = its name. w x h px, u = px for one px of the screen */
function paint(g, w, h, p, u, ink, form) {
  const [A, B, C] = ink, band = h < 62 * u && form === 'page', pad = (band ? 11 : 13) * u, z = cl(band ? h * .46 : h * .13, 15 * u, (form === 'page' ? 19 : 22) * u), name = String(p.label || ''); g.lineJoin = g.lineCap = 'round'; g.lineWidth = 1.15 * u;
  g.font = `600 ${z}px ${FONT}`; g.textBaseline = 'middle'; const room = band ? w * .56 : w - 2 * pad; let s = name; if (g.measureText(s).width > room) { while (s.length > 2 && g.measureText(s + '…').width > room) s = s.slice(0, -1); s = s.replace(/[\s,.:;]+$/, '') + '…'; }
  g.fillStyle = C; g.fillText(s, pad, band ? h / 2 + u : pad + z * .5); const tw = g.measureText(s).width;
  const X = band ? Math.max(w * .5, pad + tw + 14 * u) : pad, Y = band ? h * .2 : pad + z + 11 * u, W = w - pad - X, H = (band ? h * .8 : h - pad) - Y; if (W < 20 * u || H < 6 * u) return;
  const line = (x, y, l, a = .6) => { g.globalAlpha = a; g.strokeStyle = A; g.beginPath(); g.moveTo(x, y); g.lineTo(x + l, y); g.stroke(); g.globalAlpha = 1; }, rr = (x, y, a, b, r) => { r = Math.min(r, a / 2, b / 2); g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + a, y, x + a, y + b, r); g.arcTo(x + a, y + b, x, y + b, r); g.arcTo(x, y + b, x, y, r); g.arcTo(x, y, x + a, y, r); g.closePath(); };
  const box = (x, y, a, b, r = 3 * u, fill = .16, c = B) => { if (a <= 2 || b <= 2) return; rr(x, y, a, b, r); g.globalAlpha = fill; g.fillStyle = c; g.fill(); g.globalAlpha = .85; g.strokeStyle = c; g.stroke(); g.globalAlpha = 1; }, solid = (x, y, a, b) => { rr(x, y, a, b, b / 2); g.fillStyle = B; g.globalAlpha = .9; g.fill(); g.globalAlpha = 1; }, ring = (x, y, r, a = .9) => { g.globalAlpha = a; g.strokeStyle = B; g.beginPath(); g.arc(x, y, r, 0, TAU); g.stroke(); g.globalAlpha = 1; };
  const pic = (x, y, a, b) => { box(x, y, a, b, 3 * u, .1); g.save(); rr(x, y, a, b, 3 * u); g.clip(); g.globalAlpha = .3; g.strokeStyle = B; g.lineWidth = .9 * u; g.beginPath(); for (let i = -b; i < a; i += 7 * u) { g.moveTo(x + i, y + b); g.lineTo(x + i + b, y); } g.stroke(); g.restore(); g.lineWidth = 1.15 * u; }, text = (x, y, a, n, dy, seed = 3) => { for (let i = 0; i < n; i++) line(x, y + i * dy, a * (i === n - 1 ? .55 : .86 + .14 * Math.sin(seed + i * 2.3)), .5); };
  const fit = (gap) => Math.max(1, Math.floor(H / gap)), k = p.look, cols = (n, f) => { const q = (W - (n - 1) * 8 * u) / n; for (let i = 0; i < n; i++) f(X + i * (q + 8 * u), q, i); };
  if (k === 'nav') { const y = Y + H / 2; for (let i = 0; i < 3; i++) line(X + W * (.02 + i * .2), y, W * .13, .7); solid(X + W * .72, y - Math.min(H, 12 * u) / 2, W * .28, Math.min(H, 12 * u)); }
  else if (k === 'hero') { const a = W * .5, b = Math.min(13 * u, H * .13); for (let i = 0; i < 2; i++) { rr(X, Y + H * .06 + i * b * 1.65, a * (i ? .66 : .94), b, 2 * u); g.globalAlpha = .55; g.fillStyle = A; g.fill(); g.globalAlpha = 1; } text(X, Y + H * .06 + b * 3.9, a * .9, 2, 8 * u); if (H > 60 * u) { solid(X, Y + H - 18 * u, a * .5, 15 * u); box(X + a * .56, Y + H - 18 * u, a * .36, 15 * u, 8 * u, .06, A); } pic(X + W * .56, Y, W * .44, H); }
  else if (k === 'cards') cols(W > 190 * u ? 4 : 3, (x, q, i) => { box(x, Y, q, H, 4 * u, .09); if (H > 26 * u) { ring(x + q * .5, Y + H * .3, Math.min(q, H) * .15); text(x + q * .16, Y + H * .62, q * .68, Math.max(1, fit(9 * u) >> 2), 7 * u, i); } });
  else if (k === 'steps') { const n = W > 170 * u ? 5 : 4, y = Y + H * (H > 30 * u ? .36 : .5), r = Math.min(H * .3, 9 * u); for (let i = 0; i < n; i++) { const x = X + r + (W - 2 * r) * i / (n - 1); if (i < n - 1) line(x + r + 2 * u, y, (W - 2 * r) / (n - 1) - 2 * r - 4 * u, .6); ring(x, y, r); g.fillStyle = B; g.beginPath(); g.arc(x, y, r * .32, 0, TAU); g.fill(); if (H > 34 * u) text(x - r, y + r + 8 * u, r * 2, 2, 6 * u, i); } }
  else if (k === 'tiles') { const n = W > 170 * u ? 4 : 3, rows = H > 62 * u ? 2 : 1, q = (W - (n - 1) * 5 * u) / n, e = (H - (rows - 1) * 5 * u) / rows; for (let j = 0; j < rows; j++) for (let i = 0; i < n; i++) { if (rows > 1 && j === 0 && i === 1) continue; pic(X + i * (q + 5 * u), Y + j * (e + 5 * u), rows > 1 && j === 0 && !i ? q * 2 + 5 * u : q, e); } }
  else if (k === 'map') { box(X, Y, W, H, 4 * u, .05, A); g.save(); rr(X, Y, W, H, 4 * u); g.clip(); g.strokeStyle = A; for (let j = 0; j < 5; j++) { g.globalAlpha = .36; g.beginPath(); for (let i = 0; i <= 30; i++) { const x = X + W * i / 30, y = Y + H * (.1 + j * .22) + Math.sin(i * .36 + j * 1.3) * H * .1; if (i) g.lineTo(x, y); else g.moveTo(x, y); } g.stroke(); } g.globalAlpha = .28; g.beginPath(); for (let i = 1; i < 6; i++) { g.moveTo(X + W * i / 6 - H * .2, Y); g.lineTo(X + W * i / 6 + H * .2, Y + H); } g.stroke(); g.restore(); const x = X + W * .62, y = Y + H * .5; ring(x, y, Math.min(H * .36, 15 * u), .55); g.fillStyle = B; g.beginPath(); g.arc(x, y, Math.min(3.4 * u, H * .12), 0, TAU); g.fill(); }
  else if (k === 'table' || k === 'rows') { const n = Math.min(6, fit(11 * u)), dy = H / n; for (let i = 0; i < n; i++) { const y = Y + dy * (i + .5); line(X, y, W * (.44 + .12 * Math.sin(i * 2.1 + 1)), .62); if (k === 'table') { line(X + W * .68, y, W * .12, .5); solid(X + W * .86, y - 1.9 * u, W * .14, 3.8 * u); } else { g.strokeStyle = B; g.beginPath(); g.moveTo(X + W - 9 * u, y - 2 * u); g.lineTo(X + W - 5.500 * u, y + 2 * u); g.lineTo(X + W - 2 * u, y - 2 * u); g.stroke(); } if (i < n - 1 && dy > 9 * u) line(X, y + dy / 2, W, .16); } }
  else if (k === 'form') { const two = H > 40 * u, e = two ? (H - 16 * u) / 2 : H; cols(2, (x, q) => box(x, Y, q, two ? Math.min(e, 24 * u) : H, 3 * u, .05, A)); if (two) { box(X, Y + Math.min(e, 24 * u) + 7 * u, W * .62, Math.min(e, 24 * u), 3 * u, .05, A); solid(X + W * .68, Y + Math.min(e, 24 * u) + 7 * u, W * .32, Math.min(e, 22 * u)); } }
  else if (k === 'chart') { const n = Math.min(14, Math.floor(W / (11 * u))), q = W / n; line(X, Y + H, W, .6); g.beginPath(); for (let i = 0; i < n; i++) { const v = H * (.22 + .7 * (i / n) ** 1.3 + .08 * Math.sin(i * 1.9)); rr(X + i * q + q * .18, Y + H - v, q * .64, v, 1.5 * u); g.globalAlpha = .18 + .5 * i / n; g.fillStyle = B; g.fill(); } g.globalAlpha = 1; }
  else if (k === 'foot') { cols(3, (x, q, i) => text(x, Y + 3 * u, q * .8, Math.min(3, fit(8 * u)), 8 * u, i)); }
  else { const two = W > 150 * u && H > 24 * u; text(X, Y + 3 * u, two ? W * .56 : W, Math.min(7, fit(9 * u)), 9 * u); if (two) pic(X + W * .64, Y, W * .36, H); }
}

/* ------------------------------------------------------------------ the light */
const HEAD = '#version 300 es\nprecision highp float;precision highp int;\n', SEE = 'uniform vec4 uV;const float DIST=1350.;vec4 see(vec3 p){float w=(DIST-p.z)/DIST;vec2 q=uV.zw*w+(p.xy-uV.zw);return vec4(q.x/uV.x*2.-w,w-q.y/uV.y*2.,0.,max(w,.02));}\n';
/* a plate: a slab of glass with round corners. iA = middle + half width, iB = its right + half height, iC = its down + thickness, iD = there 0..1, light of locking, only an outline 0..1, seed; iE = its drawing; iF = how far the light ran round, glow, heat, dim */
const PV = HEAD + SEE + `in vec4 aV;in vec2 aZ;in vec4 iA,iB,iC,iD,iE,iF;out vec3 vP,vN,vX,vY;out vec2 vL,vU;flat out vec2 vH;flat out vec4 vD,vE,vF;flat out float vR;out float vZ;
void main(){float r=min(7.,min(iA.w,iB.w)*.5);vec2 h=vec2(iA.w,iB.w),q=aV.xy*(h-r)+aV.zw*r;vec3 X=iB.xyz,Y=iC.xyz,Z=cross(X,Y);float t=iC.w;vec3 p=iA.xyz+X*q.x+Y*q.y+Z*aZ.x*t;gl_Position=see(p);vP=p;vL=q;vH=h;vR=r;vU=q/h*.5+.5;vX=X;vY=Y;vN=aZ.y<.5?Z*sign(aZ.x):normalize(X*aV.z+Y*aV.w+Z*aZ.x*.2);vD=iD;vE=iE;vF=iF;vZ=aZ.y;}`;
const PF = HEAD + `in vec3 vP,vN,vX,vY;in vec2 vL,vU;flat in vec2 vH;flat in vec4 vD,vE,vF;flat in float vR;in float vZ;uniform vec4 uV,uClip,uScan;uniform vec3 uCore;uniform sampler2D uT;uniform float uTm,uPx;out vec4 o;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 room(vec3 d){float a=atan(d.x,d.z);float b1=smoothstep(.46,.26,abs(a-.62))*smoothstep(-.25,.2,-d.y)*smoothstep(.98,.6,abs(d.y)),b2=smoothstep(.16,.07,abs(a+.9))*smoothstep(.9,.4,abs(d.y)),b3=smoothstep(.07,.0,abs(d.y-.16));return vec3(.80,.74,1.)*b1*.85+vec3(.62,.80,1.)*b2*.95+vec3(.66,.34,.98)*b3*.5+vec3(.05,.03,.10);}
float run(vec2 p,vec2 h){vec2 q=p/h;float a;if(abs(q.x)>abs(q.y))a=q.x>0.?1.+(q.y+1.)*.5:3.+(1.-q.y)*.5;else a=q.y>0.?2.+(1.-q.x)*.5:(q.x+1.)*.5;return fract(a*.25);}
void main(){
  vec3 eye=vec3(uV.z,uV.w,1350.),V=normalize(eye-vP),N=normalize(vN);float there=vD.x,lock=vD.y,plan=vD.z,px=uPx;if(dot(N,V)<0.)N=-N;
  vec2 d2=abs(vL)-vH+vR;float sd=length(max(d2,0.))+min(max(d2.x,d2.y),0.)-vR,e=max(-sd,0.),along=run(vL,vH);
  float mask=1.;{vec2 s=gl_FragCoord.xy*px;s.y=uV.y-s.y;vec2 c=abs(s-uClip.xy)-uClip.zw;float inn=1.-smoothstep(-1.,18.,max(c.x,c.y));mask=mix(1.,inn,uScan.x);mask*=mix(1.,smoothstep(-2.,26.,s.y-uScan.z),uScan.y);}
  float back=1.-vF.w;vec3 VI=vec3(.60,.40,1.),LI=vec3(.80,.68,1.),IC=vec3(.68,.82,1.),RO=vec3(.95,.45,.92);
  float head=vF.x,lit=0.;if(head>.001&&head<1.6){float q=head-along;if(q<0.)q+=1.;lit=head>1.?exp(-(head-1.)*7.):0.;lit=max(lit,step(along,head)*exp(-max(head-along,0.)*5.)*(1.-smoothstep(1.,1.6,head)));}
  if(vZ>.5){                                                              // the cut side: glass carries its light to the edge
    float f=.20+1.2*lit+.9*lock+.10*vF.y;vec3 c=mix(VI,LI,.25+.6*max(-N.y,0.))*f*(.7+.8*max(-N.y,0.))+IC*.22*max(N.x,0.)+room(reflect(-V,N))*.22;float a=.9*there*(1.-plan);o=vec4(c*a,a*.8)*mask*back;return;}
  float fw=max(length(vec2(dFdx(vL.x),dFdy(vL.x))),length(vec2(dFdx(vL.y),dFdy(vL.y)))),edge=1.-smoothstep(.9*fw,2.2*fw,e);
  if(plan>.5){float dash=smoothstep(.42,.5,abs(fract((vL.x+vL.y)*.055)-.5)*2.);vec3 T=texture(uT,mix(vE.xy,vE.zw,vU)).rgb;float near=step(0.,dot(vN,V))*step(-.5,vZ);vec3 c=VI*edge*(.10+.42*dash)+LI*T.b*.42*near*vD.w+VI*(T.r+T.g)*.07*near;c+=VI*.012;o=vec4(c*there,.02*there)*mask*back;return;}
  if(dot(vN,V)<0.){o=vec4(VI*(edge*.22+.10*exp(-e*.3))*there,0.)*mask*back;return;}
  float front=step(-.5,vZ);vec3 vv=vec3(dot(V,vX),dot(V,vY),max(dot(V,N),.25));vec2 g=vec2(1.,vF.z),uv=vU*g,up=(vU-vv.xy/vv.z*8./(vH*2.))*g,sh=(vU+vv.xy/vv.z*4./(vH*2.)+vec2(.0,2.5)/(vH*2.))*g;float inn=step(uv.y,1.);
  vec3 T=texture(uT,mix(vE.xy,vE.zw,clamp(uv,0.,1.))).rgb*inn;T*=vD.w;float raise=vD.w*texture(uT,mix(vE.xy,vE.zw,clamp(up,0.,1.))).g*step(0.,up.x)*step(up.x,1.)*step(0.,up.y)*step(up.y,1.),low=texture(uT,mix(vE.xy,vE.zw,clamp(sh,0.,1.))).g;
  vec3 B=normalize(N+(vX*vL.x/vH.x*.16+vY*vL.y/vH.y*.10));float F=.045+.955*pow(1.-max(dot(B,V),0.),5.);vec3 R=room(reflect(-V,B));
  float film=.5+.5*cos(6.283*(dot(N,V)*1.35+vL.x*.0016+.15));vec3 tint=mix(vec3(.085,.055,.19),mix(vec3(.05,.085,.22),vec3(.16,.05,.18),film),.45);
  vec3 L=uCore-vP;float dl=length(L);L/=dl;float glow=pow(max(dot(reflect(-L,B),V),0.),22.)*1.1+.20*max(dot(N,L),0.);glow*=smoothstep(1100.,120.,dl);
  float grid=max(1.-smoothstep(0.,1.1*fw,abs(fract(vL.x/14.+.5)-.5)*14.),1.-smoothstep(0.,1.1*fw,abs(fract(vL.y/14.+.5)-.5)*14.));
  float a=mix(mix(.58,.74,F)+.08*exp(-e*.12),.95,uScan.w);vec3 c=tint*(.42+.34*(1.-vU.y))+vec3(.010,.006,.022);c+=R*(F*1.25+.050)+VI*glow*.34+VI*grid*.022;
  c-=vec3(.05,.04,.06)*low*front*vD.w;c=max(c,0.);
  c+=VI*(.10*exp(-e*.11)+.22*exp(-e*.6))*(.6+.4*vF.y)+mix(VI,LI,.55)*edge*(.40+.28*max(-dot(normalize(vL/vH+1e-4),vec2(.3,.95)),0.)+.5*F);
  float on=front*(.72+.28*smoothstep(0.,1.,vF.y));c+=(mix(VI,LI,.3)*.62*T.r+LI*raise*.62)*on+vec3(.95,.93,1.)*T.b*.94*front;
  c+=mix(LI,vec3(1.),.35)*lit*(edge*2.3+exp(-e*.34)*.55)+LI*lock*(.045+.55*edge+.16*exp(-e*.14));
  c*=mix(1.,.90+.10*sin(vP.y*1.6),.35);a=min(a+.5*T.b*front+.3*raise*front,.97);o=vec4(c,a)*there*mask*back;}`;
/* the points a part is made of: they leave the core behind its plate and settle on its edges */
const DV = HEAD + SEE + `in vec4 aP;in vec2 aQ;uniform vec4 uA,uB,uC2,uK;uniform vec3 uCore;uniform float uD,uTm;out vec4 vC;
void main(){float s=aP.z,u=clamp(uK.x*1.30-.30*s-.02,0.,1.),e=1.-pow(1.-u,2.6);vec3 to=uA.xyz+uB.xyz*aP.x*uA.w+uC2.xyz*aP.y*uB.w;float a=aP.w*6.283+uK.y,r=uK.z*(.25+.5*aQ.x);vec3 from=vec3(uCore.xy+vec2(cos(a),sin(a))*r,uCore.z+(aQ.y-.5)*r);
  vec3 c=mix(from,to,.45)+vec3(cos(a*3.),sin(a*2.),.9+aQ.y)*(14.+64.*s);vec3 p=mix(mix(from,c,e),mix(c,to,e),e);gl_Position=see(p);float near=1./gl_Position.w,l=smoothstep(.0,.12,u)*(1.-smoothstep(.9,1.35,uK.x+.2*aQ.x));gl_PointSize=(1.3+2.6*aQ.y*aQ.y*aQ.y)*near*uD;vC=vec4(mix(vec3(.62,.36,1.),vec3(.92,.84,1.),aQ.x)*l*uK.w*(.5+.9*aQ.y),1.);}`;
const DF = HEAD + 'in vec4 vC;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;o=vec4(vC.rgb*(exp(-d*3.2)-.04)*1.5,0.);}';
/* flat light in the room: corners in the world; uM 0 = a beam, 1 = the disc under the model, 2 = the line that uncovers, 3 = a thin rail */
const LV = HEAD + SEE + 'in vec2 aV;uniform vec3 uP[4];out vec2 v;void main(){vec3 p=mix(mix(uP[0],uP[1],aV.x),mix(uP[3],uP[2],aV.x),aV.y);gl_Position=see(p);v=aV;}';
const LF = HEAD + `in vec2 v;uniform int uM;uniform vec4 uI;uniform float uTm;out vec4 o;
float ln(float d,float w){float f=fwidth(d);return 1.-smoothstep(w*.5,w*.5+f*1.4,abs(d));}
void main(){vec3 c=vec3(.62,.40,1.);float a=0.;
  if(uM==0){float e=smoothstep(0.,.10,v.x)*smoothstep(1.,.90,v.x);e*=smoothstep(0.,.22,v.y);a=(1.-v.y)*(1.-v.y)*.9*e+ln(v.x-.004,.004)*(1.-v.y)+ln(v.x-.996,.004)*(1.-v.y);}
  else if(uM==1){vec2 q=v*2.-1.;float r=length(q),an=atan(q.y,q.x);if(r>1.)discard;float t=abs(fract(an/6.2832*72.)-.5)*2.,T=abs(fract(an/6.2832*12.)-.5)*2.;
    a=ln(r-.985,.004)*.5+ln(r-.80,.005)*.9+ln(r-.52,.003)*.45+smoothstep(.86,.93,t)*step(.80,r)*step(r,.835)*.8+smoothstep(.95,.98,T)*step(.80,r)*step(r,.90)*1.2;
    float sw=fract(an/6.2832-uTm*.05);a+=ln(r-.90,.012)*smoothstep(.72,1.,sw)*1.3;float done=step(fract(an/6.2832+.25),uI.y);a+=ln(r-.66,.020)*mix(.12,1.15,done);a+=exp(-r*r*5.)*.16*uI.z;c=mix(c,vec3(.86,.78,1.),.35);}
  else if(uM==2){float y=abs(v.y-.5)*2.;a=exp(-y*y*60.)*1.9+exp(-y*5.)*.32;a*=smoothstep(0.,.03,v.x)*smoothstep(1.,.97,v.x);c=vec3(.86,.78,1.);}
  else{float y=abs(v.y-.5)*2.;a=exp(-y*y*3.)*.8;}
  o=vec4(c*a*uI.x,0.);}`;
const FV = HEAD + 'out vec2 v;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);v=p;gl_Position=vec4(p*2.-1.,0,1);}';
const DN = HEAD + 'in vec2 v;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;void main(){vec3 c=texture(s,v).rgb*4.;for(int i=0;i<4;i++){vec2 d=vec2(i<2?-1.:1.,(i&1)==0?-1.:1.);c+=texture(s,v+d*px).rgb*2.;}c/=12.;if(first>.5){float l=max(c.r,max(c.g,c.b));c*=smoothstep(.45,1.3,l);c=min(c,vec3(8));}o=vec4(c,1);}';
const UP = HEAD + 'in vec2 v;uniform sampler2D s;uniform vec2 px;uniform float k;out vec4 o;void main(){vec3 c=texture(s,v).rgb*4.;for(int i=0;i<4;i++){vec2 d=vec2(i<2?-1.:1.,(i&1)==0?-1.:1.);c+=texture(s,v+d*px).rgb;vec2 e=i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1);c+=texture(s,v+e*px).rgb*2.;}o=vec4(c/16.*k,1);}';
const FN = HEAD + 'in vec2 v;uniform sampler2D s,b;uniform float glow,t;out vec4 o;float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}void main(){vec4 c=texture(s,v);vec3 g=c.rgb+texture(b,v).rgb*glow;g=g*(1.+g*.16)/(1.+g*.62)*1.18;float n=h(gl_FragCoord.xy+fract(t)*61.)-.5;g+=n*.010*min(1.,c.a*2.+dot(g,vec3(1.)));o=vec4(max(g,0.),min(c.a,1.));}';

/** the WebGL2 painter, or null */
function light(cv) {
  const g = cv.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' }); if (!g) return null;
  const half = g.getExtension('EXT_color_buffer_float') || g.getExtension('EXT_color_buffer_half_float'), IF = half ? g.RGBA16F : g.RGBA8, an = g.getExtension('EXT_texture_filter_anisotropic');
  const prog = (vs, fs) => { const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS) && !g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); g.attachShader(p, h); g.deleteShader(h); } g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS) && !g.isContextLost()) throw new Error(g.getProgramInfoLog(p)); const u = {}; return { p, u: (n) => (n in u ? u[n] : (u[n] = g.getUniformLocation(p, n))) }; };
  const A = prog(PV, PF), P = prog(DV, DF), L = prog(LV, LF), Dn = prog(FV, DN), Up = prog(FV, UP), Fn = prog(FV, FN);
  /* the slab */
  const N = 5, rim = []; for (const [sx, sy, a] of [[1, 1, 0], [-1, 1, 1], [-1, -1, 2], [1, -1, 3]]) for (let i = 0; i <= N; i++) { const b = (a + i / N) * Math.PI / 2; rim.push([sx, sy, Math.cos(b), Math.sin(b)]); } const M = rim.length, vs = [], ix = []; const cap = (z) => { const o = vs.length / 6; for (const r of rim) vs.push(...r, z, 0); for (let i = 1; i < M - 1; i++) ix.push(o, o + i, o + i + 1); };
  cap(-1); for (let i = 5; i < vs.length; i += 6) vs[i] = -1; { const o = vs.length / 6; for (const r of rim) { vs.push(...r, -1, 1); vs.push(...r, 1, 1); } for (let i = 0; i < M; i++) { const a = o + i * 2, b = o + ((i + 1) % M) * 2; ix.push(a, a + 1, b, a + 1, b + 1, b); } } cap(1);
  const bufs = [], buf = (t, d, u) => { const b = g.createBuffer(); bufs.push(b); g.bindBuffer(t, b); g.bufferData(t, d, u); return b; }, at = (p, n, k, st, of, inst) => { const l = g.getAttribLocation(p.p, n); if (l < 0) return; g.enableVertexAttribArray(l); g.vertexAttribPointer(l, k, g.FLOAT, false, st * 4, of * 4); if (inst) g.vertexAttribDivisor(l, 1); };
  const va = g.createVertexArray(); g.bindVertexArray(va); buf(g.ARRAY_BUFFER, new Float32Array(vs), g.STATIC_DRAW); at(A, 'aV', 4, 6, 0); at(A, 'aZ', 2, 6, 4); buf(g.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), g.STATIC_DRAW); const data = new Float32Array(MAX * 2 * 24), ib = buf(g.ARRAY_BUFFER, data, g.DYNAMIC_DRAW); ['iA', 'iB', 'iC', 'iD', 'iE', 'iF'].forEach((n, i) => at(A, n, 4, 24, i * 4, true));
  let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, pt = []; for (let i = 0; i < PTS; i++) { let x = rnd() * 2 - 1, y = rnd() * 2 - 1; if (i % 5 < 3) { if (rnd() < .7) y = Math.sign(y); else x = Math.sign(x); } pt.push(x, y, rnd(), rnd(), rnd(), rnd()); }
  const vp = g.createVertexArray(); g.bindVertexArray(vp); buf(g.ARRAY_BUFFER, new Float32Array(pt), g.STATIC_DRAW); at(P, 'aP', 4, 6, 0); at(P, 'aQ', 2, 6, 4);
  const vl = g.createVertexArray(); g.bindVertexArray(vl); buf(g.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), g.STATIC_DRAW); at(L, 'aV', 2, 2, 0); const v0 = g.createVertexArray(); g.bindVertexArray(null);
  const tx = g.createTexture(); let W = 0, H = 0, sc = null, ms = null, msF = null, lv = [], S = 0;
  const mk = (w, h) => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, IF, w, h); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.LINEAR); const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); return { t, f, w, h }; }, kill = (x) => { if (x) { g.deleteTexture(x.t); g.deleteFramebuffer(x.f); } };
  function size(w, h) {
    if (w === W && h === H && sc) return; W = cv.width = w; H = cv.height = h; kill(sc); lv.forEach(kill); if (ms) { g.deleteRenderbuffer(ms); g.deleteFramebuffer(msF); } sc = mk(w, h); lv = []; let a = w, b = h; for (let i = 0; i < 5; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); lv.push(mk(a, b)); }
    S = Math.min(4, g.getParameter(g.MAX_SAMPLES)); msF = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, msF); ms = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, ms); g.renderbufferStorageMultisample(g.RENDERBUFFER, S, IF, w, h); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.RENDERBUFFER, ms); if (g.checkFramebufferStatus(g.FRAMEBUFFER) !== g.FRAMEBUFFER_COMPLETE) S = 0;
  }
  const tri = () => { g.bindVertexArray(v0); g.drawArrays(g.TRIANGLES, 0, 3); }, tex = (p, n, t, u) => { g.activeTexture(g.TEXTURE0 + u); g.bindTexture(g.TEXTURE_2D, t); g.uniform1i(p.u(n), u); };
  return {
    gl: g, size, data,
    atlas(c) { g.bindTexture(g.TEXTURE_2D, tx); g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, 0); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, c); g.generateMipmap(g.TEXTURE_2D); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); if (an) g.texParameterf(g.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, 4); },
    frame(F) {
      const { w, h, vx, vy, t, core, n, flights, lights, clip, scan, flat, open, fade } = F, dpr = W / w, use = (p) => { g.useProgram(p.p); g.uniform4f(p.u('uV'), w, h, vx, vy); g.uniform1f(p.u('uTm'), t); g.uniform1f(p.u('uD'), dpr); };
      g.bindFramebuffer(g.FRAMEBUFFER, S ? msF : sc.f); g.viewport(0, 0, W, H); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.enable(g.BLEND); g.disable(g.DEPTH_TEST);
      const beam = (l) => { use(L); g.blendFunc(g.ONE, g.ONE); g.uniform1i(L.u('uM'), l.m); g.uniform4f(L.u('uI'), l.a * fade, l.b || 0, l.c || 0, 0); g.uniform3fv(L.u('uP[0]'), l.p); g.bindVertexArray(vl); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); };
      for (const l of lights) if (!l.top) beam(l);
      if (n) { use(A); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.uniform4f(A.u('uClip'), clip.x + clip.w / 2, clip.y + clip.h / 2, clip.w / 2, clip.h / 2); g.uniform4f(A.u('uScan'), flat, open > 0 ? 1 : 0, scan, F.dense || 0); g.uniform3f(A.u('uCore'), core.x, core.y, core.z || 0); g.uniform1f(A.u('uPx'), 1 / dpr); tex(A, 'uT', tx, 0); g.bindVertexArray(va); g.bindBuffer(g.ARRAY_BUFFER, ib); g.bufferSubData(g.ARRAY_BUFFER, 0, data, 0, n * 24); g.drawElementsInstanced(g.TRIANGLES, ix.length, g.UNSIGNED_SHORT, 0, n); }
      if (flights.length) { use(P); g.blendFunc(g.ONE, g.ONE); g.uniform3f(P.u('uCore'), core.x, core.y, core.z || 0); g.bindVertexArray(vp); for (const q of flights) { g.uniform4fv(P.u('uA'), data.subarray(q.i * 24, q.i * 24 + 4)); g.uniform4fv(P.u('uB'), data.subarray(q.i * 24 + 4, q.i * 24 + 8)); g.uniform4fv(P.u('uC2'), data.subarray(q.i * 24 + 8, q.i * 24 + 12)); g.uniform4f(P.u('uK'), q.u, q.seed * 6.28, core.d * .5, fade); g.drawArrays(g.POINTS, 0, F.few ? PTS >> 1 : PTS); } }
      for (const l of lights) if (l.top) beam(l);
      g.disable(g.BLEND); if (S) { g.bindFramebuffer(g.READ_FRAMEBUFFER, msF); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, sc.f); g.blitFramebuffer(0, 0, W, H, 0, 0, W, H, g.COLOR_BUFFER_BIT, g.NEAREST); g.invalidateFramebuffer(g.READ_FRAMEBUFFER, [g.COLOR_ATTACHMENT0]); }
      let src = sc; g.useProgram(Dn.p); lv.forEach((l, i) => { g.bindFramebuffer(g.FRAMEBUFFER, l.f); g.viewport(0, 0, l.w, l.h); tex(Dn, 's', src.t, 0); g.uniform2f(Dn.u('px'), 1 / src.w, 1 / src.h); g.uniform1f(Dn.u('first'), i ? 0 : 1); tri(); src = l; });
      g.useProgram(Up.p); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); for (let i = lv.length - 1; i > 0; i--) { g.bindFramebuffer(g.FRAMEBUFFER, lv[i - 1].f); g.viewport(0, 0, lv[i - 1].w, lv[i - 1].h); tex(Up, 's', lv[i].t, 0); g.uniform2f(Up.u('px'), 1 / lv[i].w, 1 / lv[i].h); g.uniform1f(Up.u('k'), .86); tri(); } g.disable(g.BLEND);
      g.bindFramebuffer(g.FRAMEBUFFER, null); g.viewport(0, 0, W, H); g.useProgram(Fn.p); tex(Fn, 's', sc.t, 0); tex(Fn, 'b', lv[0].t, 1); g.uniform1f(Fn.u('glow'), .30); g.uniform1f(Fn.u('t'), t); tri();
    },
    free() { const x = g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); },
  };
}
/** the same scene drawn flat: no WebGL here */
function drawn(cv) {
  const g = cv.getContext('2d'), data = new Float32Array(MAX * 2 * 24); let img = null, K = 1; if (!g) return null;
  return {
    size(w, h) { if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } }, data, atlas(c) { img = c; }, flat: true,
    frame(F) {
      const { w, h, vx, vy, n, clip, scan, flat, open, fade, lights } = F; K = cv.width / w; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.setTransform(K, 0, 0, K, 0, 0); g.globalAlpha = fade; const see = (p) => { const k = DIST / Math.max(40, DIST - p[2]); return [vx + (p[0] - vx) * k, vy + (p[1] - vy) * k]; };
      for (const l of lights) if (l.m === 1) { const a = [0, 1, 2, 3].map((i) => see([l.p[i * 3], l.p[i * 3 + 1], l.p[i * 3 + 2]])), cx = a.reduce((s, p) => s + p[0], 0) / 4, cy = a.reduce((s, p) => s + p[1], 0) / 4, rx = Math.abs(a[1][0] - a[0][0]) / 2, ry = Math.abs(a[2][1] - a[0][1]) / 2; for (const r of [.985, .8, .52]) { g.strokeStyle = `rgba(169,110,255,${.34 * l.a})`; g.lineWidth = 1; g.beginPath(); g.ellipse(cx, cy, rx * r, ry * r, 0, 0, TAU); g.stroke(); } }
      g.save(); if (flat > .5) { g.beginPath(); const top = open > 0 ? Math.max(clip.y, scan) : clip.y; g.rect(clip.x, top, clip.w, Math.max(0, clip.y + clip.h - top)); g.clip(); }
      for (let i = 0; i < n; i++) {
        const d = data.subarray(i * 24, i * 24 + 24), C = (x, y) => see([d[0] + d[4] * x * d[3] + d[8] * y * d[7], d[1] + d[5] * x * d[3] + d[9] * y * d[7], d[2] + d[6] * x * d[3] + d[10] * y * d[7]]), a = C(-1, -1), b = C(1, -1), c = C(1, 1), e = C(-1, 1), plan = d[14] > .5, al = d[12] * (1 - d[23]); if (al < .01) continue;
        g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.lineTo(...c); g.lineTo(...e); g.closePath(); g.globalAlpha = fade * al; if (!plan) { const q = g.createLinearGradient(...a, ...c); q.addColorStop(0, 'rgba(58,34,112,.62)'); q.addColorStop(.5, 'rgba(24,14,52,.62)'); q.addColorStop(1, 'rgba(46,26,92,.62)'); g.fillStyle = q; g.fill(); } g.setLineDash(plan ? [5, 6] : []); g.strokeStyle = plan ? 'rgba(169,110,255,.38)' : `rgba(${d[13] > .1 ? '240,230,255' : '190,150,255'},.95)`; g.lineWidth = plan ? 1 : 1.4 + d[13] * 1.6; g.stroke(); g.setLineDash([]);
        if (img && d[18] > d[16] && d[15] > .01) { const sw = (d[18] - d[16]) * img.width, sh = (d[19] - d[17]) * img.height, lg = sh * (plan ? 1 : d[22]), cut = plan ? sh : sh * Math.min(1, d[22]); g.save(); g.clip(); g.globalAlpha = fade * al * (plan ? .34 : 1) * d[15]; g.transform((b[0] - a[0]) / sw, (b[1] - a[1]) / sw, (e[0] - a[0]) / lg, (e[1] - a[1]) / lg, a[0], a[1]);      /* lg: the lettering keeps its shape on a plate of any height; what does not fit yet is not shown */ g.drawImage(img, d[16] * img.width, d[17] * img.height, sw, cut, 0, 0, sw, cut); g.restore(); }
      }
      g.restore(); if (open > 0 && open < 1) { const q = g.createLinearGradient(0, scan - 14, 0, scan + 14); q.addColorStop(0, 'rgba(154,108,255,0)'); q.addColorStop(.5, 'rgba(232,222,255,.95)'); q.addColorStop(1, 'rgba(154,108,255,0)'); g.globalAlpha = fade; g.fillStyle = q; g.fillRect(clip.x, scan - 14, clip.w, 28); }
    }, free() { /* nothing to give back */ },
  };
}

/* ------------------------------------------------------------------ the scene */
const CSS = `.jb{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:1;contain:strict}.jb canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.jb-cap{position:absolute;left:0;top:0;color:#f1edfb;font:600 17px/1.25 "Rajdhani",-apple-system,system-ui,sans-serif;text-align:center;transition:opacity .25s;text-shadow:0 0 12px #000,0 0 3px #000}.jb-cap[data-on="0"]{opacity:0}.jb-cap b{display:block;font:600 21px/1.2 "Rajdhani",-apple-system,system-ui,sans-serif;letter-spacing:.01em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.jb-cap span{display:block;min-height:1.25em;color:#c9bfe3;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.jb-cap i{display:block;height:2px;margin:8px auto 7px;width:min(100%,260px);background:rgba(169,92,255,.24);border-radius:1px;overflow:hidden}.jb-cap i::after{content:"";display:block;height:100%;background:#cbb0ff;transform-origin:0 50%;transform:scaleX(var(--jb-k,0));transition:transform .35s cubic-bezier(.2,.7,.2,1)}@media(min-width:1021px){.jb-cap b{font-size:24px}}`;
const unit = (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
/** a place and two turns -> its right and its down */
const axes = (ry, rx, rz = 0) => { const cy = Math.cos(ry), sy = Math.sin(ry), cx = Math.cos(rx), sx = Math.sin(rx), cz = Math.cos(rz), sz = Math.sin(rz), R = (p) => { let [x, y, z] = p; [x, y] = [x * cz - y * sz, x * sz + y * cz]; [y, z] = [y * cx - z * sx, y * sx + z * cx]; [x, z] = [x * cy + z * sy, z * cy - x * sy]; return [x, y, z]; }; return R; };

export function mountBuild(el, o = {}) {
  const D = el.ownerDocument || document, root = D.createElement('div'), cap = D.createElement('div'), c1 = D.createElement('b'), c2 = D.createElement('i'), c3 = D.createElement('span'); let cv = null, G = null; root.className = 'jb'; cap.className = 'jb-cap'; cap.dataset.on = '0'; cap.append(c1, c2, c3); cap.setAttribute('role', 'status');
  if (!D.getElementById('jb-css')) { const s = D.createElement('style'); s.id = 'jb-css'; s.textContent = CSS; (D.head || D.documentElement).append(s); }
  const still = !!o.still, hit = (n, pan = 0) => { if (o.sound) { try { o.sound(n, pan); } catch (e) { /* silent */ } } };
  let L = [], form = 'page', title = '', kind = '', page = [390, 844], t = 0, raf = 0, last = 0, on = false, phase = 'off', fast = 1, lastGo = -9, gap = .1, front = 0, wantFront = 0, model = 0, frames = 0, spent = 0, em = 16, slow = 0, q = 1, few = false, dead = false, steps = [], W = 0, H = 0, dirty = false, big = [0, 0];
  let sized = false, end = null, endAt = 0, rect = null, target = null, was = '', wasO = '', seen = null, over = 0, wake = null, yaw0 = -.62;
  const stage = () => { const s = o.stage && o.stage(); if (s && s.w > 0) { if (form !== 'cards') return s; const h = Math.min(s.h, s.w * .84 * 9 / 16 * 1.34); return { x: s.x, y: s.y + (s.h - h) * .46, w: s.w, h }; } const w = W > H ? Math.min(W * .34, 460) : Math.min(W * .76, 420), h = H * .6; return { x: (W - w) / 2, y: (H - h) / 2 - H * .03, w, h }; };
  const ringR = (M) => Math.min(M.w * .72, 270), core = () => { const c = o.from && o.from(); return c && Number.isFinite(c.x) ? { z: -40, d: 120, ...c } : { x: W / 2, y: H * .96, d: 90, z: -40 }; };
  const sizeOf = (S) => (form === 'page' ? { w: Math.min(S.w, S.h * .74), h: S.h } : { w: S.w, h: S.h });

  /* -------- its drawings, all on one sheet */
  const sheet = D.createElement('canvas');
  let sheetOf = 'model'; function draw1(way = sheetOf) {
    sheetOf = way; if (way === 'flat') { flat1(); return; } const S = stage(), M = sizeOf(S), u = Math.min(2, (o.dpr || D.defaultView.devicePixelRatio || 1)) * 1.15, P = layout(form, L, M.w, M.h, 0), box = L.map((p, i) => { let w = P[i].w * u, h = P[i].h * u; const k = Math.min(1, 980 / w); return { w: Math.ceil(w * k), h: Math.ceil(h * k), u: u * k }; });
    pack(box, form); big = [M.w, M.h];
  }
  /** the same parts in the proportions of the finished page, as far down as the place shows it */
  function flat1() {
    const u = Math.min(2, (o.dpr || D.defaultView.devicePixelRatio || 1)), kx = rect.w / page[0]; let ry = 0; const box = L.map((p) => { const B = boxOf(p, ry); ry = p.box ? Math.max(ry, B[1] + B[3]) : ry + (form === 'page' ? B[3] : 0); const w = B[2] * kx, h = Math.min(B[3] * kx, rect.h * 1.05); if (!p.done || B[1] * kx > rect.h || w < 20 || h < 12) return { w: 0, h: 0, u }; const k = Math.min(1, 1000 / (w * u)); return { w: Math.ceil(w * u * k), h: Math.ceil(h * u * k), u: u * k }; }); pack(box, 'flat');
  }
  /** the window the plates are seen through while they lie down: open to the sides, never over his bar below, and at the end exactly the page */
  const edge = (f, S) => { const k = sm(.1, .8, f), x = mix(-60, rect.x, k), y = mix(-60, rect.y, k), low = mix(Math.max(S.y + S.h, rect.y + rect.h) + 20, rect.y + rect.h, k); return { x, y, w: mix(W + 60, rect.x + rect.w, k) - x, h: low - y }; };
  const boxOf = (p, ry) => { if (p.box) return p.box; if (form === 'cards') return [0, 0, page[0], page[1]]; if (form === 'tower') { const h = page[1] / L.length; return [0, L.indexOf(p) * h, page[0], h]; } return [0, ry, page[0], REAL[p.look] * (page[0] > 700 ? (p.look === 'nav' ? 1.1 : p.look === 'hero' ? 1.05 : .9) : 1)]; };
  function pack(box, how) {
    let x = 4, y = 4, row = 0, col = 0; const WW = 2048; box.forEach((b) => { if (x + b.w + 4 > WW) { x = 4; y += row + 8; row = 0; } b.x = x; b.y = y; x += b.w + 8; row = Math.max(row, b.h); col = y + row; }); const HH = Math.min(4096, 2 ** Math.ceil(Math.log2(Math.max(256, col + 8)))); sheet.width = WW; sheet.height = HH; const g = sheet.getContext('2d'), gl = !!G && !G.flat; g.clearRect(0, 0, WW, HH); if (gl) { g.fillStyle = '#000'; g.fillRect(0, 0, WW, HH); }
    L.forEach((p, i) => { const b = box[i]; if (!b.w || b.y + b.h > HH) { p.uv = [0, 0, 0, 0]; return; } g.save(); g.translate(b.x, b.y); g.globalCompositeOperation = gl ? 'lighter' : 'source-over'; paint(g, b.w, b.h, p, b.u, gl ? ['#f00', '#0f0', '#00f'] : ['#9d78ff', '#d9c8ff', '#fbf9ff'], how); g.restore(); p.uv = [b.x / WW, b.y / HH, (b.x + b.w) / WW, (b.y + b.h) / HH]; }); if (G) G.atlas(sheet); dirty = false;
  }
  /** wait for his fonts once: the names are drawn again when they are in */
  const fonts = () => { try { if (D.fonts && D.fonts.load) D.fonts.load(`600 18px "Rajdhani"`).then((f) => { if (f && f.length && on) { dirty = true; kick(); } }).catch(() => 0); } catch (e) { /* the system's letters stay */ } };

  /* -------- one picture */
  function frame(dt) {
    W = el.clientWidth || D.defaultView.innerWidth; H = el.clientHeight || D.defaultView.innerHeight; if (!W || !H || !G) return; const t1 = performance.now(), S = stage(), M = sizeOf(S); if (dirty || sheetOf === 'model' && Math.abs(M.w - big[0]) > big[0] * .2 || sheetOf === 'model' && Math.abs(M.h - big[1]) > big[1] * .2) draw1();
    const k = Math.min(o.dpr || D.defaultView.devicePixelRatio || 1, 2) * q; G.size(Math.max(2, Math.round(W * k)), Math.max(2, Math.round(H * k))); const C = core(), n = L.length, ready = L.filter((p) => p.done), solid = n ? L.filter((p) => p.at != null && t >= p.at + FLY).length / n : 0;
    model += ((ready.length ? 1 : .35) - model) * (1 - Math.exp(-dt * 2)); front += (wantFront - front) * (1 - Math.exp(-dt * 5));
    /* how far it is turned: a slow swing while it grows, square-on at the end */
    const e0 = end === 'done' ? sm(0, TURN, t - endAt) : 0, f = e0, z0 = end === 'stop' ? sm(0, FOLD, t - endAt) : 0, op = end === 'done' && rect ? cl((t - endAt - TURN) / OPEN) : 0, gone = end === 'done' && !rect ? sm(0, .5, t - endAt) : 0, yaw = (form === 'cards' ? .16 * Math.sin(t * .5) : form === 'tower' ? -.5 + t * .12 : yaw0 * Math.cos(t * .42)) * (1 - f), pit = (form === 'tower' ? 0 : form === 'cards' ? .05 : .055 + .02 * Math.sin(t * .31)) * (1 - f), cx = S.x + S.w / 2, cy = S.y + S.h / 2, R = axes(yaw, -pit);
    /* the lettering of the model goes while its plate grows, and comes back painted for the page; it keeps its shape all the way (the ratio in `go`) */
    if (rect && f > .18 && sheetOf !== 'flat') draw1('flat'); const ink = rect && f > 0 ? (sheetOf === 'flat' ? sm(.19, .42, f) : 1 - sm(.02, .17, f)) : 1, P = layout(form, L, M.w, M.h, front), put = G.data, list = [], scan = rect ? mix(rect.y, rect.y + rect.h, op) : 0, kx = rect ? rect.w / page[0] : 1; let ry = 0; const vx = mix(cx, rect ? rect.x + rect.w / 2 : cx, f), vy = mix(cy, rect ? rect.y + rect.h / 2 : cy, f);
    L.forEach((p, i) => {
      const a = P[i]; p.s = p.s && dt ? Object.fromEntries(Object.entries(a).map(([key, v]) => [key, mix(p.s[key], v, 1 - Math.exp(-dt * 9))])) : a; const s = p.s, born = cl((t - p.born) / .5), spread = 1;
      const B = boxOf(p, ry); ry = p.box ? Math.max(ry, B[1] + B[3]) : ry + (form === 'page' ? B[3] : 0);
      const w0 = R([s.x, s.y * spread, s.z * (1 - f)]), at = [cx + w0[0], cy + w0[1], w0[2] - 30 * (1 - f)], rot = axes(yaw + s.ry * (1 - f), -pit - s.rx * (1 - f)); let hw = s.w / 2, hh = s.h / 2;
      const go = (pos, rr, hw1, hh1, there, lock, plan, run, warm) => { const X = unit(rr([1, 0, 0])), Y = unit(rr([0, 1, 0])); list.push({ z: pos[2] + (plan ? -4 : 0), p, d: [pos[0], pos[1], pos[2], hw1, X[0], X[1], X[2], hh1, Y[0], Y[1], Y[2], plan ? .5 : mix(2.3, .8, f), there, lock, plan, (plan ? 1 : ink) * (form === 'cards' ? 1 - sm(.12, .5, Math.abs(i - front)) * (1 - f) : 1), ...(p.uv || [0, 0, 0, 0]), run, warm, sheetOf === 'flat' && rect ? hh1 * B[2] * kx / (Math.max(1, hw1) * Math.min(B[3] * kx, rect.h * 1.05)) : hh1 / Math.max(.01, hw1 * s.h / s.w), cl(s.dim || 0)] }); };
      const u = p.at == null ? 0 : still ? (t >= p.at ? 1 : 0) : cl((t - p.at) / FLY); if (u > 0 && p.u0 === 0) { p.u0 = 1; } if (u >= 1 && !p.locked) { p.locked = t; hit('part', cl((at[0] - W / 2) / (W / 2), -1, 1)); wantFront = i; }
      if (u < .55 && end !== 'stop') go(at, rot, hw, hh, born * (1 - sm(.15, .55, u)) * (1 - f) * (1 - gone), 0, 1, 0, 0);      // what is planned: an outline
      if (u > 0) {
        const e = 1 - (1 - u) ** 2.7, far = 1 - e, sd = i % 2 ? 1 : -1, back = z0, kk = out(back, 2) * (1); let pos = at, rr = rot, there = sm(.02, .34, u) * (1 - gone) * (rect && form === 'cards' && i ? 1 - sm(.1, .6, f) : 1);
        if (rect && f > 0) { const fx = rect.x + (B[0] + B[2] / 2) * kx, fy = rect.y + (B[1] + B[3] / 2) * kx; pos = [mix(at[0], fx, f), mix(at[1], fy, f), at[2] * (1 - f)]; hw = mix(hw, B[2] * kx / 2, f); hh = mix(hh, B[3] * kx / 2 - .6, f); }
        if (far > .0005) { const mid = [mix(C.x, at[0], .5) + sd * (60 + S.w * .35), mix(C.y, at[1], .42) - 50 - 16 * (i % 3), 150 + 40 * (i % 4)], a1 = (x, y, z) => mix(mix(x, y, e), mix(y, z, e), e); pos = [0, 1, 2].map((m) => a1([C.x, C.y, C.z][m], mid[m], at[m])); rr = axes(yaw + s.ry + sd * far * 2.1, -pit - s.rx - far * .9, sd * far * .5); }
        if (kk > 0) { pos = [mix(pos[0], C.x, kk), mix(pos[1], C.y, kk), mix(pos[2], C.z, kk)]; there *= 1 - sm(.55, 1, kk); }
        const sc = mix(.10, 1, e) * mix(1, .06, kk), run = p.locked ? (t - p.locked) / .55 : 0, lock = p.locked ? Math.exp(-(t - p.locked) * 5.5) : 0; go(pos, rr, hw * sc, hh * sc, there, still ? 0 : lock * .8, 0, still ? 0 : cl(run, 0, 1.7), .35 + .65 * lock + .2 * f); const tail = (t - p.at) / FLY; if (!still && tail < 1.5 && !end) list[list.length - 1].u = tail;
      }
    });
    list.sort((a, b) => a.z - b.z); const use = list.slice(-MAX * 2), flights = []; use.forEach((x, i) => { put.set(x.d, i * 24); if (x.u != null) flights.push({ i, u: x.u, seed: L.indexOf(x.p) * .137 % 1 }); });
    /* the light round it: the disc it stands over, the rails it slides on, the beam from the core to what is being built */
    const lights = [], quiet = (1 - sm(0, .26, f)) * (1 - z0) * (1 - gone) * model; if (quiet > .01) {
      const base = cy + S.h / 2 + 16, r = ringR(M), turn = axes(yaw, 0), pt = (x, z) => { const a = turn([x * r, 0, z * r]); return [cx + a[0], base + 0, a[2] - 30]; }; lights.push({ m: 1, a: .62 * quiet, b: solid, c: 1, p: [...pt(-1, -1), ...pt(1, -1), ...pt(1, 1), ...pt(-1, 1)] });
      if (form === 'page' && n) { const hgt = M.h * .5 + 10; for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const a = R([x * (M.w / 2 + 9), 0, z * 30 + 20]), b = 1.1, top = mix(hgt, -hgt, cl(solid + .12)); const A = R([x * (M.w / 2 + 9), hgt + 6, z * 30 + 20]), T = R([x * (M.w / 2 + 9), top, z * 30 + 20]); lights.push({ m: 3, a: .34 * quiet, p: [cx + A[0] - b, cy + A[1], A[2] - 30, cx + T[0] - b, cy + T[1], T[2] - 30, cx + T[0] + b, cy + T[1], T[2] - 30, cx + A[0] + b, cy + A[1], A[2] - 30] }); void a; } }
      if (!still) for (const x of use) if (x.u != null && x.u < 1.05) { const d = x.d, a = Math.sin(cl(x.u) * Math.PI) ** .7, c = (sx, sy) => [d[0] + d[4] * sx * d[3] + d[8] * sy * d[7], d[1] + d[5] * sx * d[3] + d[9] * sy * d[7], d[2] + d[6] * sx * d[3] + d[10] * sy * d[7]], wide = Math.abs(d[0] - C.x) > Math.abs(d[1] - C.y), sd = Math.sign(wide ? C.x - d[0] : C.y - d[1]) || 1, p = wide ? c(0, -1) : c(-1, 0), r1 = wide ? c(0, 1) : c(1, 0), m = C.d * .05; void sd; lights.push({ m: 0, a: .17 * a * quiet, p: [C.x - (wide ? 0 : m), C.y - (wide ? m : 0), C.z, C.x + (wide ? 0 : m), C.y + (wide ? m : 0), C.z, ...r1, ...p] }); }
    }
    if (rect && op > 0 && op < 1) lights.push({ m: 2, top: true, a: 1.1 * Math.min(1, (1 - op) * 8), p: [rect.x, scan - 26, 0, rect.x + rect.w, scan - 26, 0, rect.x + rect.w, scan + 26, 0, rect.x, scan + 26, 0] });
    G.frame({ w: W, h: H, vx, vy, t, core: C, n: use.length, flights, lights, clip: rect ? edge(f, S) : { x: 0, y: 0, w: W, h: H }, scan, flat: rect && f > 0 ? 1 : 0, open: op, fade: 1, few, dense: form === 'cards' ? .9 : f * .55 }); frames += 1; spent += performance.now() - t1;
    if (target) { if (f >= 1 && op > 0) { target.style.opacity = wasO; target.style.clipPath = op >= 1 ? was : `inset(0 0 ${((1 - op) * 100).toFixed(2)}% 0)`; } } if (seen && op > 0) seen(op);
    words(S, M, f, z0 || gone);
  }
  let said = ''; function words(S, M, f, z) {
    if (o.caption === false) return; const n = L.length, d = L.filter((p) => p.locked).length, cw = Math.min(W - 32, Math.max(S.w, 300)), key = [title, steps[steps.length - 1] || '', d, n].join('|'); cap.style.width = `${cw}px`; cap.style.transform = `translate(${(S.x + S.w / 2 - cw / 2).toFixed(1)}px,${(S.y + S.h + 26 + ringR(M) * (S.h / 2 + 16) / DIST).toFixed(1)}px)`; cap.dataset.on = on && !f && !z && phase !== 'off' ? '1' : '0';
    if (key === said) return; said = key; c1.textContent = title; c1.hidden = !title; cap.style.setProperty('--jb-k', n ? (d / n).toFixed(3) : 0); c2.hidden = !n; const now = [...L].reverse().find((p) => p.locked && p.locked === Math.max(...L.map((x) => x.locked || 0))); c3.textContent = steps[steps.length - 1] || (now ? now.label : '');
  }

  /* -------- its clock */
  const busy = () => on; const loop = (now) => { raf = 0; if (!on || dead) return; const ms = last ? now - last : 16; last = now; em += (Math.min(ms, 200) - em) * .06; if (!o.manual) { if (em > 21 && frames > 30) { slow += ms; if (slow > 900 && q > .67) { q = Math.max(.67, q * .82); few = q < .8; slow = 0; } } else slow = Math.max(0, slow - ms); } tick(cl(ms / 1000, 0, still ? .5 : .1)); if (busy()) raf = requestAnimationFrame(loop); };
  const kick = () => { if (!raf && on && !o.manual && !D.hidden) { last = 0; raf = requestAnimationFrame(loop); } };
  const seenAgain = () => { if (!D.hidden) kick(); }; D.addEventListener('visibilitychange', seenAgain);
  function tick(dt) {
    if (!on) return; t += dt * fast; if (end === 'wait' && L.every((p) => !p.done || (p.locked && t > p.locked + .14))) { end = 'done'; endAt = t; rect = place(target || rect); if (rect && !sized) page = form === 'page' ? (rect.w > 640 ? [1280, 800] : [390, 844]) : [rect.w, rect.h]; wantFront = 0; hit('done', 0); if (o.onLand) o.onLand(!!rect); }
    try { frame(dt * fast); } catch (e) { if (D.defaultView.console) console.warn('build scene: ' + e.message); finish(true); return; }
    if (end === 'done' && t > endAt + (rect ? TURN + OPEN + .06 : .55)) finish(true); else if (end === 'stop' && t > endAt + FOLD + .05) finish(false);
  }
  const place = (r) => { if (!r) return null; if (r.nodeType === 1) r = r.getBoundingClientRect(); const b = el.getBoundingClientRect(), x = r.x != null ? r.x : r.left, y = r.y != null ? r.y : r.top, w = r.w != null ? r.w : r.width, h = r.h != null ? r.h : r.height; return w > 4 && h > 4 ? { x: x - b.left, y: y - b.top, w, h } : null; };
  function show() { if (target) { target.style.clipPath = was; target.style.opacity = wasO; target = null; } }
  function finish(ok) {
    clearTimeout(over); on = false; cancelAnimationFrame(raf); raf = 0; phase = 'off'; end = null; show(); rect = null; seen = null; L = []; steps = []; said = ''; cap.dataset.on = '0'; if (G) { G.free(); G = null; } if (cv) { cv.remove(); cv = null; } root.remove(); const w = wake; wake = null; if (w) w(ok); if (o.onEnd) o.onEnd(ok);
  }
  function open() {
    if (G) return true; cv = D.createElement('canvas'); cv.setAttribute('aria-hidden', 'true'); try { G = o.gl === false ? null : light(cv); } catch (e) { G = null; if (D.defaultView.console) console.warn('build scene, drawn flat: ' + e.message); }
    if (!G) { if (cv) cv = D.createElement('canvas'); cv.setAttribute('aria-hidden', 'true'); G = drawn(cv); } if (!G) return false; const mine = cv; cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (on && cv === mine) finish(true); }); root.replaceChildren(cv, cap); el.append(root); return true;      // (mine: the one before this gives its light back a moment later, that is not this one's loss)
  }
  const tidy = (x, n) => String(x == null ? '' : x).replace(/[\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
  function add(x) { const p = { bar: form === 'page' && !L.length && /site|web|app|page|shop|store/i.test(kind), id: String(x.id != null ? x.id : L.length), label: tidy(x.label != null ? x.label : x.id, 44), born: t, at: null, done: false, locked: 0, u0: 0, look: '', box: null, uv: null, s: null }; p.look = p.bar && /^(?:the )?(?:menu|navigation|top)$/i.test(p.label) ? 'nav' : lookOf({ ...x, label: p.label, kind }); const b = x.box && (Array.isArray(x.box) ? x.box : [x.box.x, x.box.y, x.box.w, x.box.h]); if (b && b.length === 4 && b.every(Number.isFinite) && b[2] > 0 && b[3] > 0) p.box = b.slice(); return p; }

  const B = {
    start(d = {}) {
      if (dead) return false; if (on) finish(false); L = []; steps = []; t = 0; lastGo = -9; front = wantFront = 0; model = 0; fast = 1; slow = 0; em = 16; end = null; rect = null; target = null; said = ''; sheetOf = 'model';
      title = tidy(d.title, 60); kind = tidy(d.kind, 20); form = FORM(kind); sized = Array.isArray(d.page) && d.page[0] > 0; page = sized ? [+d.page[0], +d.page[1] || d.page[0] * 2] : [390, 844]; (Array.isArray(d.parts) ? d.parts : []).slice(0, MAX).forEach((x) => { if (x) L.push(add(typeof x === 'string' ? { id: x, label: x } : x)); });
      on = true; phase = 'build'; if (!open()) { on = false; return false; } L.forEach((p, i) => { p.born = i * .035; }); gap = cl(1.25 / Math.max(4, L.length), .05, .2); dirty = true; fonts(); hit('work', 0); kick(); return true;
    },
    part(id, d = {}) {
      if (!on || end) return false; id = String(id); let p = L.find((x) => x.id === id); if (!p) { if (L.length >= MAX) return false; p = add({ id, ...d }); L.push(p); dirty = true; } else if (d && (d.label || d.box || d.look)) { const n = add({ id, label: p.label, look: p.look, ...d }); if (n.label !== p.label || n.look !== p.look) { p.label = n.label; p.look = n.look; dirty = true; } if (n.box) p.box = n.box; }
      if (p.done) return true; p.done = true; p.at = lastGo = Math.max(t, lastGo + gap); kick(); return true;
    },
    step(x) { if (!on) return false; const s = tidy(x, 90); if (s && steps[steps.length - 1] !== s) steps.push(s); kick(); return !!s; },
    done(r, x = {}) {
      if (!on) { return Promise.resolve(false); } if (end && end !== 'wait') return new Promise((ok) => { const w = wake; wake = (v) => { if (w) w(v); ok(v); }; }); target = r && r.nodeType === 1 ? r : null; rect = target ? null : r || null; seen = typeof x.on === 'function' ? x.on : null; if (target) { was = target.style.clipPath || ''; wasO = target.style.opacity || ''; target.style.opacity = '.002'; }      // unseen, not cut away: what is cut away is not painted, and the light would run over black
      if (D.hidden && !o.manual) { finish(true); return Promise.resolve(true); } for (const p of L) if (!p.done) { p.at = null; } end = 'wait'; kick(); clearTimeout(over); if (!o.manual) over = setTimeout(() => { if (on) finish(true); }, 9000); return new Promise((ok) => { const w = wake; wake = (v) => { if (w) w(v); ok(v); }; });      // a hidden tab or a stalled screen never keeps the page from him
    },
    stop() { if (!on) return Promise.resolve(false); if (end === 'stop') return Promise.resolve(false); if (D.hidden || !G) { finish(false); return Promise.resolve(false); } show(); rect = null; end = 'stop'; endAt = t; hit('fold', 0); kick(); return new Promise((ok) => { const w = wake; wake = (v) => { if (w) w(v); ok(v); }; clearTimeout(over); if (!o.manual) over = setTimeout(() => { if (on) finish(false); }, 2500); }); },
    hurry() { fast = 3.2; gap = .03; let a = t; for (const p of L) if (p.at != null && p.at > t) { p.at = a; a += gap; } lastGo = a; },
    rect() { const b = el.getBoundingClientRect(), s = stage(); return { x: b.left + s.x, y: b.top + s.y, w: s.w, h: s.h }; }, tick, get on() { return on; }, get time() { return t; }, root,
    get state() { return { on, phase: end || phase, title, kind, form, steps: steps.slice(), parts: L.map((p) => ({ id: p.id, label: p.label, look: p.look, done: p.done, locked: !!p.locked })) }; }, get stats() { return { frames, js: frames ? spent / frames : 0, ms: em, q, gl: !!G && !G.flat }; },
    destroy() { if (on) finish(false); dead = true; D.removeEventListener('visibilitychange', seenAgain); },
  };
  return B;
}
