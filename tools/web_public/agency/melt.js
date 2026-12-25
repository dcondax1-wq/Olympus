/* Before and after (melt.html, heart 18 of the 20 visuals, owner 2026-12-25): what a shop has now melts into the new site under the finger.
 * The pictures: meltart.js. The 3D: ../renaissance/hs-gl.js; without WebGL2 the same two pictures, flat. The link can carry a shop:
 * melt.html#n=Name&t=trade&w=Town&b=none|old|own (agency.html's "Show them"). The name, the choices and the picture of their site stay on this
 * phone (the picture only while the page is open); nothing is sent. window.MELT = { stage, st, shop } for tests/test_hearts.cjs. */
import { stage, clamp } from '../renaissance/hs-gl.js?v=1';
import { TRADES, tradeOf, before, after, W, H } from './meltart.js?v=1';
const D = document, $ = (id) => D.getElementById(id), root = $('melt'), pic = $('pic'), KEY = 'agency.melt.v1';
const KINDS = [['none', 'No website'], ['old', 'Old site'], ['photo', 'Their site']], shop = { name: '', town: '', trade: TRADES[0], kind: 'none' }, st = { x: .5, to: .5, show: false, play: 0 };
let S = null, photo = null, art = {}, A = null, B = null;
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };

/* ------------------------------------------------------------------ the picture */
const HW = .80, HH = 1.634;                                            // the phone in the scene: 760 x 1552 with a thin black edge
const scene = {
  A: [1, .50, .44], B: [.4, .6, 1], glow: .085,
  init(G) {
    this.a = G.tex(A, { mip: 1 }); this.b = G.tex(B, { mip: 1 }); this.z = 0; this.sway = 0;
    this.s = G.shader(`uniform sampler2D a,b;const vec2 DV=vec2(${HW.toFixed(3)},${HH.toFixed(3)}),SC=vec2(${(HW - .03).toFixed(3)},${(HH - .03).toFixed(3)});
float ed(vec2 p,float R){vec2 d=abs(p)-DV+R;return length(max(d,0.))+min(max(d.x,d.y),0.)-R;}
vec3 site(vec2 p){vec2 u=p/SC*.5+.5;float n=fbm(vec2(u.x*2.6,u.y*3.6+uT*.10))+.35*fbm(vec2(u.x*8.,u.y*10.-uT*.22));float amp=.42*smoothstep(0.,.10,uP.x)*smoothstep(1.,.90,uP.x);float k=uP.x*1.16-.08-u.x-(n-.62)*amp;
 float w=smoothstep(0.,.004,k);float near=exp(-abs(k)*26.)*step(.002,amp);vec2 g=vec2(dFdx(k),dFdy(k));g=normalize(g+1e-6);vec2 o=g*near*.030;float drip=smoothstep(-.20,0.,k)*(1.-w)*step(.002,amp);vec2 ua=u+o+vec2(0.,drip*drip*.075*(.4+n));vec3 A=pow(textureLod(a,ua,0.).rgb,vec3(2.2))*.56,B=pow(textureLod(b,u-o,0.).rgb,vec3(2.2))*.86;vec3 c=mix(A,B,w);
 float lip=exp(-pow(k*70.,2.))*step(.002,amp),sp=pow(max(0.,dot(normalize(vec3(g*near*1.4,1.)),normalize(vec3(-.5,.6,.8)))),40.);c=mix(c,c*.55,exp(-abs(k)*60.)*.5*step(.002,amp));c+=vec3(1.,.50,.42)*lip*3.2+vec3(1.)*sp*near*.55;return c;}
vec3 shade(vec2 uv,vec3 ro,vec3 rd){vec3 c=vec3(.0015,.0015,.0025);float t=-ro.z/rd.z;vec3 p=ro+rd*t;float d=ed(p.xy,.19);float aa=max(fwidth(d),1e-5);c+=uA*.014*exp(-max(d,0.)*3.6)*(1.-.75*uP.y);
 vec3 dev=vec3(0);float al=smoothstep(aa,-aa,d);if(d<.02){float si=d+.030;dev=vec3(.012);vec3 n=normalize(vec3(p.xy*smoothstep(-.033,.0,d)*2.,1.));dev+=env(reflect(rd,n))*.25*smoothstep(-.032,-.004,d);if(si<0.){vec3 s=site(p.xy);dev=mix(dev,s,smoothstep(0.,-aa,si));vec3 r=reflect(rd,vec3(0,0,1));dev+=env(r)*.010;}}
 float fl=-(DV.y+.10),ft=(ro.y-fl)/-rd.y;if(rd.y<0.&&d>0.){vec3 f=ro+rd*ft;vec3 r=vec3(rd.x,-rd.y,rd.z);float t2=-f.z/r.z;if(t2>0.){vec3 p2=f+r*t2;float d2=ed(p2.xy,.19);if(d2<0.)c+=site(p2.xy)*.13*exp(-(p2.y+DV.y)*2.8)*uP.y;}}
 return mix(c,dev,al);}`);
  },
  busy: () => st.play || Math.abs(st.to - st.x) > .002,
  look() { this.dirty = 1; },
  draw(G, s, t, dt) {
    if (this.dirty) { this.dirty = 0; G.tex(A, { into: this.a, mip: 1 }); G.tex(B, { into: this.b, mip: 1 }); }
    if (st.play) { st.play += dt; st.to = clamp((st.play - .9) / 3.4); st.to = st.to * st.to * (3 - 2 * st.to); if (st.play > 4.4) st.play = 0; knob(); }
    st.x += (st.to - st.x) * (G.still ? 1 : 1 - Math.exp(-dt * 14)); this.z += ((st.show ? 1 : 0) - this.z) * (G.still ? 1 : 1 - Math.exp(-dt * 6)); const z = this.z * this.z * (3 - 2 * this.z);
    const h = pic.clientHeight || 1, w = pic.clientWidth || 1, top = 54 + sat(), low = panel(), f = (px) => px / (h / 2) * 6.4 / (3.8667 * Math.min(w / h, .62));   // px -> the zoom that makes 1 unit that tall
    const free = h - low - top - 18, zA = f(Math.min(free, (w - 72) * HH / HW)) / (2 * HH), zB = f(Math.min(h - 96 - sat(), (w - 26) * HH / HW)) / (2 * HH); G.zoom = zA + (zB - zA) * z; const mid = (top + free / 2) * (1 - z) + (h / 2 + sat() / 2) * z; G.shift = 1 - 2 * mid / h;
    const a = G.still ? 0 : (.085 * Math.sin(t * .31) - .05) * (1 - .35 * z) + (st.lean || 0); st.lean = (st.lean || 0) * Math.exp(-dt * 3); G.cam([Math.sin(a) * 6.4, G.still ? 0 : .10, Math.cos(a) * 6.4], [0, 0, 0], 29);
    const l = G.proj([-HW, 0, 0]), r = G.proj([HW, 0, 0]); st.l = l[0]; st.r = r[0]; this.s.draw([st.x, z, 0, 0], [0, 0, 0, 0], (p) => { p.tex('a', this.a, 0); p.tex('b', this.b, 1); });
  }
};
const sat = () => { const v = parseFloat(getComputedStyle(root).getPropertyValue('--sat')); return v || 0; };
let ph = 0; const panel = () => ph || (ph = $('panel').offsetHeight || 330);

/* ------------------------------------------------------------------ the shop */
const load = (src) => art[src] || (art[src] = new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; }));
let turn = 0;
async function draw() {
  const my = ++turn, i = shop.trade.art ? await load(shop.trade.art) : null; if (my !== turn) return; A = before(shop.kind, shop, photo); B = after(shop, i);
  [['cA', A], ['cB', B]].forEach(([id, c]) => { const e = $(id); e.width = W; e.height = H; e.getContext('2d').drawImage(c, 0, 0); });
  if (!S) { S = stage(pic, scene, { state: st, first: () => root.classList.add('gl'), lost: () => { S = null; root.classList.remove('gl'); } }); window.MELT = { get stage() { return S; }, st, shop }; } else { scene.look(); S.poke(); }
}
function knob() { const v = Math.round(st.to * 100); $('rng').value = v; $('rng').setAttribute('aria-valuetext', v < 4 ? 'Before' : v > 96 ? 'After' : v + '% new'); root.style.setProperty('--x', v + '%'); }
function go(x, now) { st.play = 0; st.to = clamp(x); if (now) st.x = st.to; knob(); if (S) S.poke(); }
function keep() { try { localStorage.setItem(KEY, JSON.stringify({ n: shop.name, w: shop.town, t: shop.trade.id, b: shop.kind === 'photo' ? 'old' : shop.kind })); } catch (e) { /* not kept */ } }
function marks() { D.querySelectorAll('#trades button').forEach((b) => b.setAttribute('aria-pressed', b.value === shop.trade.id)); D.querySelectorAll('#kinds button').forEach((b) => b.setAttribute('aria-pressed', b.value === shop.kind)); }
function set(o) { Object.assign(shop, o); marks(); keep(); draw(); }
const btn = (v, t) => { const b = D.createElement('button'); b.type = 'button'; b.value = v; b.textContent = t; return b; };
$('trades').append(...TRADES.map((t) => btn(t.id, t.t))); $('kinds').append(...KINDS.map(([v, t]) => btn(v, t)));
$('trades').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; set({ trade: tradeOf(b.value) }); b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: calm() ? 'auto' : 'smooth' }); });
$('kinds').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; if (b.value === 'photo') { $('file').click(); return; } $('note').textContent = ''; set({ kind: b.value }); });
$('file').addEventListener('change', (e) => {
  const f = e.target.files && e.target.files[0]; e.target.value = ''; if (!f) return; const u = URL.createObjectURL(f), i = new Image();
  i.onload = () => { photo = i; $('note').textContent = ''; set({ kind: 'photo' }); go(.12); setTimeout(() => URL.revokeObjectURL(u), 4000); }; i.onerror = () => { $('note').textContent = 'That picture did not open. Try a screenshot of their site.'; URL.revokeObjectURL(u); }; i.src = u;
});
let wait = 0; $('nm').addEventListener('input', (e) => { shop.name = e.target.value.slice(0, 40); if (!shop.name) shop.town = ''; clearTimeout(wait); wait = setTimeout(() => { keep(); draw(); }, 160); });
$('rng').addEventListener('input', (e) => go(e.target.value / 100));

/* ------------------------------------------------------------------ the finger, and "Show them" */
let down = null;
const at = (e) => { const b = pic.getBoundingClientRect(), l = st.l == null ? .15 : st.l, r = st.r == null ? .85 : st.r; let x = (e.clientX - b.left) / b.width; if (!S) { const f = $('flat').getBoundingClientRect(); return (e.clientX - f.left) / f.width; } return ((x - l) / (r - l) + .08) / 1.16; };
pic.addEventListener('pointerdown', (e) => { if (D.activeElement && D.activeElement.blur) D.activeElement.blur(); down = { x: e.clientX, v: st.to, u: at(e), n: 0 }; st.play = 0; try { pic.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } });
pic.addEventListener('pointermove', (e) => { if (!down) return; const d = Math.abs(e.clientX - down.x); if (d > 4) down.n = 1; if (!down.n) return; const u = at(e), g = clamp((d - 4) / 60); go(down.v + (u - down.u) + (u - (down.v + (u - down.u))) * g); st.lean = clamp((e.movementX || 0) * .0016, -.05, .05); });
['pointerup', 'pointercancel'].forEach((n) => pic.addEventListener(n, () => { down = null; if (st.to < .06) go(0); else if (st.to > .94) go(1); }));
function show(on) { st.show = on; root.classList.toggle('show', on); $('x').hidden = !on; if (on) { go(0, true); if (calm()) go(1); else st.play = .001; $('x').focus({ preventScroll: true }); } else { st.play = 0; $('go').focus({ preventScroll: true }); } if (S) S.poke(); }
$('panel').addEventListener('submit', (e) => { e.preventDefault(); if (D.activeElement === $('nm')) { $('nm').blur(); return; } show(true); });
$('x').addEventListener('click', () => show(false)); addEventListener('keydown', (e) => { if (e.key === 'Escape' && st.show) show(false); });
addEventListener('resize', () => { ph = 0; });

/* ------------------------------------------------------------------ start: the link's shop, else the last one */
(function () {
  let o = {}; const h = new URLSearchParams(location.hash.slice(1)); if (h.get('n')) o = { n: h.get('n'), w: h.get('w'), t: h.get('t'), b: h.get('b') }; else { try { o = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { o = {}; } }
  shop.name = String(o.n || '').slice(0, 40); shop.town = String(o.w || '').slice(0, 40); if (o.t) shop.trade = tradeOf(o.t); if (o.b === 'old' || o.b === 'own') shop.kind = 'old'; if (o.b === 'own') $('note').textContent = 'This old site is a sample. Tap Their site and pick a screenshot of the real one.'; $('nm').value = shop.name; root.style.setProperty('--ph', panel() + 'px');
  marks(); knob(); draw(); if (D.fonts && D.fonts.load) Promise.all(['700 40px Inter', '500 30px Inter'].map((f) => D.fonts.load(f))).then(draw).catch(() => {});
})();
