/* HOME, VERSION D: DOORS (home-d.html, home-d.css). Owner 2026-12-25, heart 3 of the 20 visuals: "Your dashboards become rooms you look into.
 * Swipe the hall, and the room behind the glass moves with you."
 * home-b.js still owns every word, number, list, the swipe and the address; this file only draws what stands behind them:
 *   Today           the whole ring of seven doors, turning slowly round the light his opening film ends on. Tap a door = walk to it.
 *   an area         its door, close. The room is that area's own picture, alive (home-b.js's one <video>), seen through the glass with depth.
 *   a tap           the camera goes through the glass, the room fills the screen, its page opens on the same picture.
 * The swipe is the phone's own scroll: the camera reads where it is, so the finger moves the hall with no delay.
 * window.HALL = { stage, where(), fly(id) } for the tests (tests/test_hearts.cjs). */
import { stage, clamp } from './hs-gl.js?v=1';
const W = window, D = document, H = D.documentElement, $ = (s, r) => (r || D).querySelector(s);
const IDS = ['trading', 'data', 'jarvis', 'planner', 'money', 'agency', 'personal'], N = 7, STEP = 2 * Math.PI / N, R = 2.95;
const HX = 1.12, HY = 1.46, CY = 1.60;                               // half a door, its centre above the floor
/* what of each picture stands in the door: where the crop starts, in picture widths (the crop is .92 wide, 1.2 high) */
const TOP = { trading: .47, data: 0, jarvis: .02, planner: .42, money: -.04, agency: .26, personal: .06 };
const COL = { trading: [.39, .78, 1], data: [.69, .61, 1], jarvis: [.55, .71, 1], planner: [.81, .88, 1], money: [.76, .65, 1], agency: [1, .54, .47], personal: [.44, .88, .82] };
const CW = .92, CH = 1.2, ease = (k) => { k = clamp(k); return k * k * (3 - 2 * k); };
const hall = $('#hall'), track = $('#wbtrack');
const near = (a, b) => { let d = (a - b) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return b + d; };
const pos = () => track.scrollLeft / (track.clientWidth || 1);
const st = { lag: 0, fly: 0, flyTo: 0, rise: 1, spin: 0, press: -1 };

const scene = {
  A: [.62, .66, 1], B: [1, .42, .74], glow: .30,
  init(G) {
    this.tx = IDS.map(() => { const c = D.createElement('canvas'); c.width = c.height = 2; const g = c.getContext('2d'); g.fillStyle = '#05060a'; g.fillRect(0, 0, 2, 2); return { t: G.tex(c), on: 0 }; });
    this.vid = { t: G.tex(D.createElement('canvas').getContext('2d') ? Object.assign(D.createElement('canvas'), { width: 2, height: 2 }) : null), id: '', k: 0 };
    this.p = G.prog(`#version 300 es
in vec2 q;uniform mat4 VP;uniform vec3 c,rx;uniform vec2 hs;uniform float flip;out vec2 u;out vec3 w;void main(){u=q;w=c+rx*q.x*hs.x+vec3(0,q.y*hs.y,0);if(flip>.5)w.y=-w.y;gl_Position=VP*vec4(w,1);}`, `#version 300 es
precision highp float;` + G.LIB + G.ENV + `in vec2 u;in vec3 w;uniform sampler2D s,m;uniform vec3 uEye,rx,nz,tint;uniform vec2 hs;uniform vec4 mr;uniform float flip,on,lit,live,thru,uT;out vec4 o;
void main(){vec2 p=u*hs;vec2 d=abs(p)-hs+.13;float e=length(max(d,0.))+min(max(d.x,d.y),0.)-.13;float aa=fwidth(e);float a=smoothstep(aa,-aa,e);if(a<.004)discard;
 vec3 rd=normalize(w-uEye);if(flip>.5)rd=normalize(vec3(w.x,-w.y,w.z)-vec3(uEye.x,-uEye.y,uEye.z));
 float fr=dot(rd,nz);bool back=fr>0.;vec3 n0=back?-nz:nz;
 vec3 l=vec3(dot(rd,rx),rd.y,-fr);vec2 par=back?vec2(0):l.xy/max(l.z,.25)*.62*(1.-thru);vec2 t=(p+par)/hs*mix(.40,.46,thru)+.5;t=clamp(t,.002,.998);
 vec3 c=texture(s,t).rgb;if(live>.001){vec2 q=vec2(mr.x+t.x*mr.z,mr.y+t.y*mr.w);c=mix(c,texture(m,q).rgb,live);}c=pow(c,vec3(2.2))*(back?.22:1.75);
 float ed=smoothstep(-.085,0.,e);vec3 n=normalize(n0+(rx*p.x/hs.x+vec3(0,p.y/hs.y,0))*ed*1.5);vec3 r=reflect(rd,n);float f=.035+.965*pow(1.-max(dot(-rd,n),0.),5.);
 float sweep=exp(-pow((p.x*.8+p.y*.45-(on*2.-1.)*1.6)*2.2,2.))*(1.-on)*on*.9;
 c=c*(1.-ed*.55)+env(r)*(f*.75+ed*.09)*(1.-thru);c+=vec3(.7,.8,1.)*sweep*.25;
 float line=smoothstep(.024,.0,abs(e+.013));c+=mix(tint,vec3(1),.45)*line*(.20+.62*on)*(1.-thru);c+=tint*exp(-max(-e,0.)*16.)*.05*(.3+on);
 float fade=flip>.5?.27*exp(-abs(w.y)*1.1):1.;c*=fade*(.42+.58*on)*lit;o=vec4(c*a,a*(flip>.5?fade:1.)*smoothstep(0.,.3,lit));}`);
    this.g = G.geo(this.p, { q: [new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]), 2] }); this.stars = G.stars(320, 60);
    /* the light in the middle: the glowing ball and the two rings the opening film ends on, with its shine on a polished floor */
    this.fl = G.shader(`vec3 ball(vec3 ro,vec3 rd,vec3 c,float k){vec3 q=c-ro;float t=max(dot(q,rd),0.);float d=length(q-rd*t);return (vec3(1.,.93,.97)*exp(-d*d*260.)*3.2+vec3(1.,.36,.72)*exp(-d*9.)*.55+vec3(.36,.5,1.)*exp(-d*3.4)*.12)*k;}
vec3 shade(vec2 uv,vec3 ro,vec3 rd){float k=uP.x;vec3 c0=vec3(0.,uP.y,0.);vec3 c=ball(ro,rd,c0,k);float hz=exp(-abs(rd.y+.02)*7.);c+=vec3(.014,.009,.026)*hz*k;
 if(rd.y<-.001){float d=ro.y/-rd.y;vec3 p=ro+rd*d;float r=length(p.xz);vec3 rr=vec3(rd.x,-rd.y,rd.z);c+=ball(p,rr,c0,k)*.34*smoothstep(2.9,1.6,r);float g=exp(-r*.62);c+=(vec3(.11,.030,.075)*exp(-r*1.5)+vec3(.022,.026,.070)*g)*k;float ri=exp(-pow((r-${(R - .1).toFixed(2)})*7.,2.));c+=vec3(.05,.06,.14)*ri*.5*k;}
 return c;}`);
    const ring = (rx, ry, tilt, yaw) => { const o = []; for (let i = 0; i <= 96; i++) { const a = i / 96 * 6.28319, x = Math.cos(a) * rx, z = Math.sin(a) * ry, y = z * Math.sin(tilt), q = z * Math.cos(tilt); o.push([x * Math.cos(yaw) + q * Math.sin(yaw), y, q * Math.cos(yaw) - x * Math.sin(yaw)]); } return o; };
    this.ringAt = ring; this.rings = G.lines([{ p: ring(.62, .62, .4, 0), c: [1, .32, .66], w: .012 }, { p: ring(.74, .74, -.5, .6), c: [.36, .55, 1], w: .012 }], { dyn: 1 });
  },
  busy: () => st.lag || st.fly > 0 || st.rise < 1,
  camera(G, i, t) {
    const w = ease(clamp(i)), k = Math.max(0, i - 1), sway = Math.sin(t * .33) * .10 * w; st.spin += 0;
    const far = this.far = (this.far || 0), nr = -k * STEP, rot = near(far, nr) * (1 - w) + nr * w;
    const f = ease(st.fly), d = (R + 4.55) * (1 - f) + (R + 1.75) * f, D0 = 10.6, dist = D0 * (1 - w) + d * w, y = 5.9 * (1 - w) + (1.72 * (1 - f) + CY * f) * w, ty = 1.05 * (1 - w) + (1.44 * (1 - f) + CY * f) * w;
    G.cam([sway * (1 - f), y, dist], [0, ty, w * R], 40 + 8 * f); return { rot, w, k, f };
  },
  /* the door stands between the top line and the words, on every phone */
  fit(G) { const h = hall.clientHeight || 1, w = hall.clientWidth || 1; if (this.fh === h && this.fw === w && !st.refit) return; this.fh = h; this.fw = w; st.refit = 0; const low = Math.min(...[...D.querySelectorAll('.wb-low')].map((x) => x.offsetTop).filter((x) => x > 0), h * .64), top = 62, z = clamp((low - top - 16) / (353 * w / 402), .6, 1), mid = (top + low) / 2 + (25 * z - 12) * w / 402; G.shift = 1 - 2 * mid / h; G.zoom = z; },
  draw(G, s, t, dt) {
    this.fit(G);
    if (st.lag) { st.lag *= Math.exp(-dt * 5.2); if (Math.abs(st.lag) < .004) st.lag = 0; }
    const i = Math.max(0, pos() + (st.lag || 0)); if (i < 1 && !G.still) this.far = near((this.far || 0) + dt * .085, 0);
    if (st.fly !== st.flyTo) { const v = dt / (st.flyTo ? .46 : .5); st.fly = st.flyTo > st.fly ? Math.min(1, st.fly + v) : Math.max(0, st.fly - v); if (G.still) st.fly = st.flyTo; if (st.fly === 1 && st.then) { const f = st.then; st.then = null; f(); } }
    if (st.rise < 1) st.rise = G.still ? 1 : Math.min(1, st.rise + dt / 1.9);
    const c = this.camera(G, i, t), lit = (n) => ease((st.rise * 2.1 - n * .13) / .9), L = [];
    this.stars.draw(.55 * (1 - c.f)); this.fl.draw([ease(st.rise * 2.2) * (1 - c.f), 1.72 + .05 * Math.sin(t * .8), 0, 0]);
    this.rings.update([{ p: this.ringAt(.60, .60, .42 + .1 * Math.sin(t * .4), t * .35).map((q) => [q[0], q[1] + 1.72, q[2]]), c: [1, .34, .68], w: .013 }, { p: this.ringAt(.74, .74, -.55, -t * .27).map((q) => [q[0], q[1] + 1.72, q[2]]), c: [.38, .56, 1], w: .013 }]); this.rings.draw(1.1 * ease(st.rise * 2.2) * (1 - c.f));
    this.live(G, i, dt);
    this.hit = [];
    for (let k = 0; k < N; k++) { const a = k * STEP + c.rot, x = Math.sin(a) * R, z = Math.cos(a) * R, dz = Math.hypot(x - G.eye[0], z - G.eye[2]); L.push({ k, a, x, z, dz }); }
    L.sort((a, b) => b.dz - a.dz);
    G.depth(false); G.blend('alpha');
    for (const flip of [1, 0]) for (const q of L) {
      const yaw = near(q.a, 0) * c.w + Math.sin(q.a) * .92 * (1 - c.w), cs = Math.cos(yaw), sn = Math.sin(yaw), id = IDS[q.k], up = lit(((q.k + 4) % 7)), here = Math.max(0, 1 - Math.abs(near(q.a, 0)) / STEP), front = clamp(Math.cos(q.a) * .5 + .62), on = (here * c.w + (.2 + .8 * front) * (1 - c.w)) * (st.press === q.k ? 1.25 : 1);
      if (up <= .001 || (c.f > .02 && flip)) continue;
      const v = this.vid, yy = CY - (1 - up) * .5;
      this.p.use().m('VP', G.VP).f('uEye', ...G.eye).f('uT', t).f('uA', ...G.A).f('uB', ...G.B).f('c', q.x, yy, q.z).f('rx', cs, 0, -sn).f('nz', sn, 0, cs).f('hs', HX, HY).f('tint', ...COL[id]).f('flip', flip).f('on', Math.min(1, on)).f('lit', up * (.25 + .75 * this.tx[q.k].on)).f('thru', q.k === Math.round(c.k) ? c.f : 0).f('live', v.id === id ? v.k : 0).f('mr', ...(v.r || [0, 0, 1, 1])).tex('s', this.tx[q.k].t, 0).tex('m', v.t, 1);
      this.g.draw(G.gl.TRIANGLES);
      if (!flip && cs > .1) { const P = [[-1, -1], [1, 1]].map(([a, b]) => G.proj([q.x + cs * a * HX, yy + b * HY, q.z - sn * a * HX])); this.hit.unshift({ id, k: q.k, x0: Math.min(P[0][0], P[1][0]), x1: Math.max(P[0][0], P[1][0]), y0: P[1][1], y1: P[0][1] }); }
    }
    G.blend();
  },
  /* home-b.js moves its one <video> to the area on screen; its frames become the room behind that door */
  live(G, i, dt) {
    const f = W.WORLDS && W.WORLDS.video(), v = this.vid, at = W.WORLDS ? W.WORLDS.at() : '';
    if (!f || f.paused || f.readyState < 2 || !f.videoWidth || !f.classList.contains('is-on') || IDS.indexOf(at) < 0 || !f.closest('#world-' + at)) { v.k = Math.max(0, v.k - dt * 4); if (!v.k) v.id = ''; return; }
    if (v.id !== at) { v.id = at; v.k = 0; v.up = 0; v.ct = -1; const vh = f.videoHeight / f.videoWidth * (at === 'jarvis' ? .5 : 1), hh = at === 'jarvis' ? .5 : 1; v.r = [(1 - CW) / 2, 1 - (TOP[at] + CH) / vh * hh, CW, CH / vh * hh]; if (at === 'jarvis') v.r[1] = 1 - (TOP[at] + CH) / vh * .5; }
    if (f.currentTime !== v.ct) { v.ct = f.currentTime; try { G.tex(f, { into: v.t }); v.up = 1; } catch (e) { v.k = 0; v.id = ''; return; } }
    if (v.up) v.k = Math.min(1, v.k + dt * 3);
  }
};

let S = null;
/* a room's still: cropped and sized once, then handed to the graphics chip */
function room(k) {
  const id = IDS[k], im = $(`#world-${id} .wb-crop img`); if (!im || !S) return;
  const put = () => { if (!im.naturalWidth || !S) return; const w = 736, h = Math.round(w * CH / CW), c = D.createElement('canvas'), iw = im.naturalWidth; c.width = w; c.height = h; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, w, h); const z = w / (CW * iw); g.drawImage(im, -(1 - CW) / 2 * iw * z, -TOP[id] * iw * z, iw * z, im.naturalHeight * z); S.G.tex(c, { into: scene.tx[k].t, mip: 1 }); scene.tx[k].on = 1; S.poke(); };
  if (im.complete && im.naturalWidth) put(); im.addEventListener('load', put);
  if (!im.getAttribute('src') && !im.dataset.wd) { im.dataset.wd = '1'; }
}

/* walking to a door further away: home-b.js jumps there (no other world flies past the words); the hall still turns the whole way */
function walk(id) { const p = pos(); W.WORLDS.go(id, true); const q = pos(); if (Math.abs(q - p) > .5 && S && !S.still) { st.lag = p - q; } S && S.poke(); }
function through(id, href) {                                          /* through the glass, then the page */
  if (st.flyTo) return; const w = $('#world-' + id); H.classList.add('wd-go'); w.classList.add('wd-in0'); st.flyTo = 1; S.poke();
  let done = false; const go = () => { if (done) return; done = true; w.classList.add('wd-in'); setTimeout(() => { location.href = href; }, 200); }; st.then = go; setTimeout(go, 900);
}
function back() { D.querySelectorAll('.wd-in').forEach((x) => x.classList.remove('wd-in')); H.classList.remove('wd-go'); if (st.flyTo || st.fly) { st.flyTo = 0; st.then = null; if (S) S.poke(); } }

function start() {
  if (!W.WORLDS || !hall) return;
  S = stage(hall, scene, { state: st, dpr: 2, underFilm: false, lost: () => { S = null; H.classList.remove('wd-on'); }, first: () => H.classList.add('wd-on') });
  if (!S) return;
  if (!(W.OlyOnce && W.OlyOnce.seen('hall')) && !S.still) st.rise = 0;
  if (W.OlyOnce) W.OlyOnce.mark('hall');
  IDS.forEach((_, k) => room(k));
  /* the hall needs its rooms early: ask for the pictures one after another, near ones first */
  const src = { trading: 'hs-world-trading', data: 'hs-data-still', jarvis: 'hs-jarvis-still', money: 'hs-money-coin', agency: 'hs-agency-street', personal: 'hs-personal-full' };
  IDS.forEach((id, k) => { const im = $(`#world-${id} .wb-crop img`); if (im && !im.getAttribute('src')) setTimeout(() => { if (!im.getAttribute('src')) im.src = src[id] ? `assets/${src[id]}.webp?v=1` : `assets/hs-planner-${String(Math.round(new Date().getHours() + new Date().getMinutes() / 60)).padStart(2, '0')}.webp?v=1`; }, 120 * k); });
  const poke = () => S && S.poke();
  W.addEventListener('ren:data', () => setTimeout(() => { st.refit = 1; poke(); }, 60));
  track.addEventListener('scroll', poke, { passive: true });
  ['pointerdown', 'pointermove'].forEach((e) => track.addEventListener(e, poke, { passive: true }));
  const sheet = () => { if (S) S.hold(H.classList.contains('wb-up')); }; let up = false;
  new MutationObserver(() => { const u = H.classList.contains('wb-up'), f = H.classList.contains('forge-on'); if (u !== up) { up = u; sheet(); } if (f) st.rise = S && S.still ? 1 : 0; }).observe(H, { attributes: true, attributeFilter: ['class'] });
  /* which door is under the finger; on Today a near miss takes the nearest one, so a gap in the ring is never a dead spot */
  const doorAt = (e, loose) => {
    const b = hall.getBoundingClientRect(), x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height, L = scene.hit || [], in1 = L.find((h) => x > h.x0 && x < h.x1 && y > h.y0 && y < h.y1); if (in1 || !loose || !L.length) return in1;
    const top = Math.min(...L.map((h) => h.y0)) - .03, low = Math.max(...L.map((h) => h.y1)) + .05; if (y < top || y > low) return null;
    return L.map((h) => [h, Math.max(h.x0 - x, x - h.x1, 0) + Math.max(h.y0 - y, y - h.y1, 0)]).sort((p, q) => p[1] - q[1])[0][0];
  };
  track.addEventListener('pointerdown', (e) => { const h = W.WORLDS.at() === 'today' && e.target.closest('.wb-open') ? doorAt(e, true) : null; st.press = h ? h.k : -1; }, { passive: true });
  ['pointerup', 'pointercancel'].forEach((n) => track.addEventListener(n, () => { st.press = -1; }, { passive: true }));
  D.querySelectorAll('.wb-open').forEach((a) => { a.target = '_self'; });      /* names.js follows plain page links by itself, before anyone else; a target tells it to leave these to the hall */
  track.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('.wb-open'); if (!a || !S || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    const at = W.WORLDS.at();
    if (at === 'today') { const h = e.detail ? doorAt(e, true) : null; if (h) { e.preventDefault(); walk(h.id); } return; }
    if (S.still) return; e.preventDefault(); const h = e.detail ? doorAt(e) : null; if (h && h.id !== at) { walk(h.id); return; } through(at, a.href);
  }, true);
  W.addEventListener('pageshow', (e) => { if (e.persisted) back(); }); D.addEventListener('visibilitychange', () => { if (!D.hidden) back(); });
}
start();
W.HALL = { get stage() { return S; }, where: pos, fly: (id) => through(id, $('#world-' + id + ' .wb-open').href), scene, st };
