/* LIFE MAP (wave 12-26, d-life): his own four weeks as a night chart with four islands. Every light is one thing he did, at its true place:
 *   Time    a 24 hour dial (midnight at the back, noon in front), four rings = four weeks, the newest outside. Lamp = finished task, beam = focus, taller = longer
 *   Habits  one row a habit, 28 lamps = 28 days, today on the right
 *   Money   two columns a month: in and out, as shares of the biggest month (never an amount), and one ring a savings goal, filled as far as it is saved
 *   Goals   one mountain a goal, ten contour rings, each 10%, lit up to how far it is. A road from Time = finished work tied to that goal in four weeks, more = brighter
 * The ring round the lighthouse is today: what is done of what was planned. Land, sea and moonlight rebuilt night-1228 (looks-a): dark lanterns,
 * stones and mountains already stand where his first ones will be. Data: lifecore.js, this phone only. */
import { boot, THREE, H, tag, scrub } from './hubs.js?v=13';
import * as L from './lifecore.js?v=1';
import { GLSL, polish, noiseTile, NOISE as NT } from './filmkit.js?v=7';
import { poster } from './look_kit.js?v=2';
import { $, h, esc, short, EX, data, exampleOn, exampleBar, mineLink, seen } from './lifeui.js?v=1';

const M = L.lifeMap(data(), Date.now());
const AREA = {
  time: { name: 'Time', c: '#5FD6FF', l: '#0B6A94', x: -3.75, z: -3.5 }, goals: { name: 'Goals', c: '#B48CFF', l: '#6B3FD1', x: 3.75, z: -3.5 },
  habits: { name: 'Habits', c: '#5FE6B8', l: '#0B7355', x: -3.75, z: 3.5 }, money: { name: 'Money', c: '#7FA0FF', l: '#2F52C9', x: 3.75, z: 3.5 },
};
const KEYS = ['time', 'habits', 'money', 'goals'], TOP = 0.5, light = () => document.documentElement.dataset.theme === 'light', col = (k) => (light() ? AREA[k].l : AREA[k].c);
const full = { time: M.time.items.length > 0, habits: M.habits.length > 0, money: !M.money.empty, goals: M.goals.length > 0 };
const PEAKS = M.goals.slice(0, 7), ROWS = M.habits.slice(0, 8), pct = (x) => Math.round(x * 100) + '%';
let area = 'all', S = null, picked = null, amounts = false;

/* ------------------------------------------------------------------ the sheet */
const LINK = { time: ['../planner.html#tasks', 'Open the planner'], habits: ['streaks.html', 'See them as crystals'], money: ['../money.html', 'Open Money'], goals: ['../planner.html#goals', 'Open goals'] };
const NONE = {
  time: 'No finished task or focus session in 4 weeks. Tick a task off in the planner and its lamp comes on at that hour.', habits: 'No habit yet. Plant one and its row of lamps starts today.',
  money: 'Nothing written on the Money page of this phone yet. Add a month or a savings goal there and it rises here.', goals: 'No goal yet. Add one in the planner and its mountain stands here.',
};
const START = { time: ['../planner.html#tasks', 'Open the planner'], habits: ['streaks.html#plant', 'Plant a habit'], money: ['../money.html', 'Open Money'], goals: ['../planner.html#goals', 'Add a goal'] };
const usd = (n) => '$' + Math.round(n).toLocaleString('en-US');
const FIG = {
  time: () => [M.time.done + M.time.items.filter((x) => x.kind === 'focus').length, 'in 4 weeks'],
  habits: () => { const on = M.habits.reduce((a, x) => a + x.on, 0); return [on, on === 1 ? 'tick' : 'ticks']; },
  money: () => { const n = M.money.months.filter((m) => m.entered).length; return n ? [n, n === 1 ? 'month' : 'months'] : [M.money.saving.length, 'saving']; },
  goals: () => { const o = M.goals.filter((g) => !g.done); return o.length ? [o.filter((g) => g.work).length + ' of ' + o.length, 'moved'] : [M.goals.length, 'done']; },
};
function sheet() {
  $('lfTitle').textContent = area === 'all' ? 'Life map' : AREA[area].name;
  const f = area !== 'all' && full[area] ? FIG[area]() : area === 'all' && !M.empty ? [M.time.doneToday, 'done today'] : ['', '']; $('lfBig').textContent = f[0]; $('lfBigK').textContent = f[1];
  const say = area === 'all' ? M.say[0] : full[area] ? M.say.find((s) => s.area === area) || { text: 'Quiet for 4 weeks.' } : { text: NONE[area] };
  $('lfOne').textContent = picked || say.text;
  for (const b of $('lfTabs').children) b.setAttribute('aria-pressed', String(b.dataset.a === area));
  const rp = document.querySelector('.lf-scrub'); if (rp) rp.hidden = area === 'money' || area === 'goals';
  const act = []; if (EX) act.push(exampleBar(), mineLink());
  else if (M.empty && area === 'all') act.push(h('a', { class: 'lf-btn is-main', href: 'streaks.html#plant', text: 'Light the first lamp' }), h('button', { type: 'button', class: 'lf-btn', onclick: exampleOn, text: 'See an example' }));
  else if (area !== 'all' && !full[area]) act.push(h('a', { class: 'lf-btn is-main', href: START[area][0], text: START[area][1] }));
  $('lfAct').replaceChildren(...act); $('lfPanel').replaceChildren(...(PANEL[area]() || []));
}
const row = (name, val, small, c, ...more) => h('div', { class: 'lf-row', css: { '--c': c } }, h('span', { text: name }), h('b', { text: val }), ...more, small ? h('small', { text: small }) : null);
const bar = (p) => h('span', { class: 'lf-bar' }, h('i', { css: { transform: `scaleX(${p})` } }));
const list = (rows) => h('ul', {}, ...rows.map((r) => h('li', {}, r)));
const link = (a) => (EX ? null : h('a', { class: 'lf-link', href: LINK[a][0], text: LINK[a][1] }));
const hrs = (m) => (m < 60 ? m + ' min' : (Math.round(m / 6) / 10) + ' h');
const PANEL = {
  all() {
    const rest = M.say.slice(1), out = [];
    if (rest.length) out.push(h('h2', { text: 'Also true' }), list(rest.map((s) => h('button', { type: 'button', class: 'lf-row', css: { '--c': col(s.area) }, onclick: () => go(s.area) }, h('span', { text: s.text }), h('b', { text: AREA[s.area].name })))));
    out.push(h('h2', { text: 'How to read it' }), h('p', { text: 'Each lamp is one thing you did in the last 28 days, on its own island. The ring round the lighthouse is today. Each ring on a mountain is 10%, lit up to where you are. A road from Time to a mountain means finished work tied to that goal.' }),
      h('p', { text: 'It reads your planner and your Money entries on this phone. It does not read the Personal page, and it sends nothing anywhere.' }));
    return out;
  },
  time() {
    if (!full.time) return null; const T = M.time, n = T.items.filter((x) => x.kind === 'focus').length;
    return [list([row('Tasks finished', String(T.done), `${T.donePrev} in the 4 weeks before`), row('Focus', hrs(T.focusMin), `${L.plural(n, 'session')}, ${hrs(T.focusPrev)} in the 4 weeks before`),
      T.best ? row('Best two hours', `${L.hourWord(T.best.from)} to ${L.hourWord(T.best.from + 2)}`, `${T.best.k} of ${T.best.n} things. Two hours picked blind would hold about ${Math.round(T.best.n / 12)}.`) : row('Best two hours', 'Not yet', `Shows at ${L.WIN_MIN} finished things. You have ${T.items.length}.`)]),
    h('p', { text: 'The dial is a day: midnight at the back, noon in front. The outer ring is this week. A lamp sits at the hour you ticked it off, which can be later than when you did it.' }), link('time')];
  },
  habits() {
    if (!full.habits) return null;
    return [list(M.habits.map((x) => row(x.name, x.rate == null ? `${x.on}` : `${x.on} of ${x.can}`, x.label + (x.per === 'week' ? `, ${x.target} a week` : ''), col('habits'), h('span', { class: 'lf-dots', 'aria-hidden': 'true' }, ...x.lamps.map((d) => h('i', { class: d.on ? 'on' : d.before ? 'no' : '' })))))),
      M.habits.length > ROWS.length ? h('p', { text: `The island shows the first ${ROWS.length}.` }) : null, link('habits')].filter(Boolean);
  },
  money() {
    if (!full.money) return null; const E = M.money.months.filter((m) => m.entered), hid = '•••';
    const out = [h('button', { type: 'button', class: 'lf-btn', 'aria-pressed': String(amounts), onclick: () => { amounts = !amounts; sheet(); }, text: amounts ? 'Hide amounts' : 'Show amounts' })];
    if (E.length) out.push(h('h2', { text: 'In minus out, by month' }), list(E.slice().reverse().map((m) => row(m.label + (m.ym === M.today.slice(0, 7) ? ', so far' : ''), amounts ? (m.net < 0 ? '−' : '') + usd(Math.abs(m.net)) : hid, amounts ? `${usd(m.in)} in, ${usd(m.out)} out` : m.net > 0 ? 'More came in than went out' : m.net < 0 ? 'More went out than came in' : 'In and out are equal'))));
    if (M.money.saving.length) out.push(h('h2', { text: 'Savings goals' }), list(M.money.saving.map((g) => row(g.name, pct(g.p), amounts ? `${usd(g.saved)} of ${usd(g.target)}` : '', col('money'), bar(g.p)))));
    out.push(h('p', { text: 'Only what you typed on the Money page of this phone. The bright column is money in, the pale one money out, next to your biggest month.' }), link('money')); return out.filter(Boolean);
  },
  goals() {
    if (!full.goals) return null;
    const when = (g) => (g.done ? 'Done' : g.late ? 'Deadline passed' : g.left != null ? (g.left ? L.plural(g.left, 'day') + ' left' : 'Due today') : 'No deadline');
    return [list(M.goals.map((g) => row(g.name, g.pct == null ? 'No measure' : g.pct + '%', [when(g), g.work ? L.plural(g.work, 'finished thing') + ' in 4 weeks' : g.done ? '' : 'nothing finished in 4 weeks', g.next && !g.done ? 'next: ' + g.next : ''].filter(Boolean).join(' · '), col('goals'), g.pct == null ? null : bar(g.pct / 100)))),
      M.goals.length > PEAKS.length ? h('p', { text: `The island shows ${PEAKS.length} mountains, the nearest deadlines first.` }) : null, link('goals')].filter(Boolean);
  },
};
function go(a) { area = area === a ? 'all' : a; picked = null; sheet(); if (S && S.fly) S.fly(area); }
$('lfTabs').append(...['all', ...KEYS].map((k) => h('button', { type: 'button', 'data-a': k, 'aria-pressed': 'false', css: { '--c': k === 'all' ? 'var(--hub-ink)' : col(k) }, onclick: () => { if (k !== area) go(k); } }, k === 'all' ? 'All' : AREA[k].name, h('i', { 'aria-hidden': 'true' }))));
sheet(); addEventListener('thm:change', sheet); new MutationObserver(() => { for (const b of $('lfTabs').children) if (AREA[b.dataset.a]) b.style.setProperty('--c', col(b.dataset.a)); sheet(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

/* ------------------------------------------------------------------ the chart */
const peakAt = (i, n) => { if (n === 1) return [0, 0]; if (n <= 4) { const a = -2.3 + (i / n) * 6.283; return [Math.cos(a) * 1.25, Math.sin(a) * 1.2]; } if (n === 7 && i === 6) return [0, 0]; const m = Math.min(n, 6), a = -1.57 + (n === 6 ? 0.52 : 0) + (i / m) * 6.283; return [Math.cos(a) * (n === 5 ? 1.5 : 1.7), Math.sin(a) * (n === 5 ? 1.42 : 1.62)]; };
const NOISE = `float hh(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y);}
float coast(vec2 p,vec2 c){vec2 q=p-c;float a=atan(q.y,q.x),f=c.x*1.7+c.y*.9;return length(q*vec2(1.,1.05))-3.-.2*sin(2.*a+f)-.17*sin(3.*a+f*2.3)-.1*sin(5.*a-f)-.05*sin(8.*a+f*3.)-.03*sin(13.*a-f*1.3);}`;
const v3 = (c) => new THREE.Vector3(...new THREE.Color(c).toArray());

function build(ctx) {
  const { lite } = ctx, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.5, 120), target = new THREE.Vector3(0, 0.1, 0.1 + poster(1.9)), tags = [], instant = seen();
  const GHOST = [[-0.5, -0.55, 0.9], [1.05, 0.15, 0.66], [-0.75, 1.0, 0.5]];
  const C2 = KEYS.map((k) => new THREE.Vector2(AREA[k].x, AREA[k].z)), PK = Array.from({ length: 7 }, (_, i) => { if (!PEAKS.length && GHOST[i]) return new THREE.Vector4(AREA.goals.x + GHOST[i][0], AREA.goals.z + GHOST[i][1], 0, GHOST[i][2]); if (!PEAKS[i]) return new THREE.Vector4(0, 0, 0, 0); const [x, z] = peakAt(i, PEAKS.length); return new THREE.Vector4(AREA.goals.x + x, AREA.goals.z + z, PEAKS[i].pct == null ? 0 : PEAKS[i].pct / 100, 1); });
  const PS = PEAKS.length > 4 ? 0.44 : PEAKS.length ? 0.56 : 0.7, PH = 1.75;
  const U = { uC: { value: C2 }, uK: { value: KEYS.map((k) => v3(AREA[k].c)) }, uL: { value: new THREE.Vector4(...KEYS.map((k) => (full[k] ? 1 : 0.1))) }, uP: { value: PK }, uS: { value: PS }, uT: { value: 0 }, uG: { value: instant ? 1 : 0 }, uF: { value: new THREE.Vector4(1, 1, 1, 1) } };
  /* sea and land are one sheet. The shape is worked out once into two pictures (height, coast, slope; then moon shadow and hollows) and only read
     after that: the coast and the rock are noise, the mountains are his goals. No goal yet: three dark ones stand where they will be. */
  const HALF = 8.5, BK = lite ? 640 : 1024, rock = `${NOISE}
    float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
    float rg(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*(1.-abs(2.*ns(p)-1.));p=mat2(1.6,1.2,-1.2,1.6)*p+7.7;a*=.5;}return s;}
    uniform vec2 uC[4];uniform vec4 uP[7];uniform float uS;
    float dist(vec2 p){float d=99.;for(int i=0;i<4;i++)d=min(d,coast(p,uC[i]));float r=length(p)-.44-.10*sin(3.*atan(p.y,p.x)+1.)-.05*sin(7.*atan(p.y,p.x));return min(d,r);}
    float high(vec2 p,out float d){d=dist(p);float cen=step(length(p),1.4),e=d+(ns(p*4.6)-.5)*.16+(ns(p*13.)-.5)*.05;float h=${TOP}*(smoothstep(.10,-.10,e)*.16+smoothstep(-.06,-.40,e)*.84);h*=mix(1.,.42,cen);
      float rim=smoothstep(.0,-.18,e)*smoothstep(-.75,-.24,e);h+=rim*(rg(p*2.3)-.42)*.42*(1.-cen*.7);h+=smoothstep(-.1,-.6,e)*(fb(p*3.)-.5)*.035;
      for(int i=0;i<7;i++){if(uP[i].w<=0.)continue;vec2 q=p-uP[i].xy;float g=exp(-dot(q,q)/(uS*uS*1.5));if(g<.004)continue;h+=uP[i].w*${PH.toFixed(2)}*(g+(rg(p*3.1+float(i))-.55)*.42*g*(1.-g*.55));}
      return max(h,-.05);}`;
  const bakeT = (frag, uni) => { const rt = new THREE.WebGLRenderTarget(BK, BK, { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }), m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms: uni, vertexShader: 'varying vec2 vP;void main(){vP=position.xy*' + HALF.toFixed(1) + ';gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'varying vec2 vP;' + frag });
    const sc = new THREE.Scene(), pg0 = new THREE.PlaneGeometry(2, 2), q = new THREE.Mesh(pg0, m), was = ctx.renderer.getRenderTarget(); q.frustumCulled = false; sc.add(q); ctx.renderer.setRenderTarget(rt); ctx.renderer.render(sc, new THREE.Camera()); ctx.renderer.setRenderTarget(was); m.dispose(); pg0.dispose(); return rt; };
  const rtA = bakeT(rock + 'void main(){float d,x,e=.012,h=high(vP,d);float hx=high(vP+vec2(e,0.),x),hz=high(vP+vec2(0.,e),x);gl_FragColor=vec4(h,d,(hx-h)/e,(hz-h)/e);}', { uC: U.uC, uP: U.uP, uS: U.uS });
  const MOON = new THREE.Vector3(-0.30, 0.56, -0.78).normalize();
  const rtB = bakeT(`uniform sampler2D tA;uniform vec3 uM;float H(vec2 p){return texture2D(tA,p/${(2 * HALF).toFixed(1)}+.5).r;}
    void main(){float h=H(vP),sh=1.;vec2 st=normalize(uM.xz);float up=uM.y/length(uM.xz);for(int i=1;i<40;i++){float s=float(i)*.05;sh=min(sh,clamp(1.+(h+.015+s*up-H(vP+st*s))*(9./(1.+s*2.)),0.,1.));}
      float ao=0.;for(int i=0;i<12;i++){float a=float(i)*2.4,r=.05+.035*float(i);ao+=clamp((H(vP+vec2(cos(a),sin(a))*r)-h)/r,0.,1.);}gl_FragColor=vec4(sh,1.-ao/12.,0.,1.);}`, { tA: { value: rtA.texture }, uM: { value: MOON } });
  Object.assign(U, { tA: { value: rtA.texture }, tB: { value: rtB.texture }, uM: { value: MOON }, uBeam: { value: new THREE.Vector2(1, 0) }, uNt: { value: noiseTile(ctx.renderer) } });
  const landM = new THREE.ShaderMaterial({ uniforms: U,
    vertexShader: `uniform sampler2D tA;uniform float uG;varying vec2 vP;varying vec3 vW;void main(){vec3 p=position;vP=p.xz;vec2 u=vP/${(2 * HALF).toFixed(1)}+.5;float in_=step(max(abs(vP.x),abs(vP.y)),${(HALF - 0.05).toFixed(2)});p.y+=in_*texture2D(tA,u).r*uG;vW=p;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
    fragmentShader: GLSL + NT + `uniform sampler2D tA,tB;uniform vec2 uC[4],uBeam;uniform vec3 uK[4],uM;uniform vec4 uP[7],uL,uF;uniform float uS,uT,uG;varying vec2 vP;varying vec3 vW;
      float ln(float v,float w){float f=abs(fract(v-.5)-.5)/max(fwidth(v),1e-4);return 1.-smoothstep(w,w+1.,f);}
      vec2 wave(vec2 p){vec2 a=nt(p*1.3+vec2(uT*.16,uT*.10)).gb+nt(mat2(.8,.6,-.6,.8)*p*2.9-vec2(uT*.20,-uT*.13)).gb*.7+nt(mat2(.28,-.96,.96,.28)*p*6.3+vec2(-uT*.22,uT*.3)).gb*.34;return a;}
      void main(){vec2 u=vP/${(2 * HALF).toFixed(1)}+.5;bool far=max(abs(vP.x),abs(vP.y))>${(HALF - 0.05).toFixed(2)};vec4 A=far?vec4(0.,9.,0.,0.):texture2D(tA,u);vec2 B=far?vec2(1.):texture2D(tB,u).rg;float vD=A.g;
        float bd=99.,lit=0.,foc=1.;vec3 k=vec3(0.);for(int i=0;i<4;i++){float d=length(vP-uC[i]);if(d<bd){bd=d;k=uK[i];lit=i==0?uL.x:i==1?uL.y:i==2?uL.z:uL.w;foc=i==0?uF.x:i==1?uF.y:i==2?uF.z:uF.w;}}
        if(length(vP)<1.3){k=vec3(.37,.90,.85);lit=.7;foc=1.;}k*=k;
        vec3 V=normalize(cameraPosition-vW),c;float rr=length(vP);
        /* the lighthouse beam: a soft wedge that goes round; it is all the light an empty map needs */
        vec2 bq=vP/max(rr,.001);float bm=pow(max(dot(bq,uBeam),0.),160.)*smoothstep(.5,1.2,rr)/(1.+rr*rr*.045);
        vec3 moon=vec3(.46,.66,1.);float edge=smoothstep(.022,-.022,vD-.02);
        /* the sea */
        vec2 w=wave(vP)*(.075+.09*nt(vP*.55+uT*.03).r);vec3 n=normalize(vec3(w.x,1.,w.y));float fr=.03+.97*pow(1.-max(dot(n,V),0.),5.);vec3 R=reflect(-V,n);
        float gl=pow(max(dot(R,uM),0.),420.)*8.+pow(max(dot(R,uM),0.),30.)*.16;vec3 sea=vec3(.0012,.0045,.0085)+fr*vec3(.05,.09,.15)+moon*gl*(.35+.65*B.r);
        float near=exp(-max(vD,0.)*2.1);sea+=k*near*(.014+.055*lit)*foc*(.55+.45*nt(vP*5.+uT*.25).r);sea+=vec3(.004,.020,.024)*exp(-max(vD,0.)*3.4);
        float fw=vD*7.-uT*.42+nt(vP*2.2).r*2.4,fo=smoothstep(.80,1.,sin(fw)*.5+.5)*exp(-max(vD,0.)*3.6)*smoothstep(.42,.72,nt(vP*4.+uT*.1).r)+smoothstep(.05,.0,vD)*.55*nt(vP*9.+uT*.4).r;sea+=vec3(.26,.34,.40)*fo*(.20+.5*B.r);sea+=vec3(.75,.9,1.)*bm*(.05+.5*pow(max(dot(R,normalize(vec3(uBeam.x,.35,uBeam.y))),0.),8.));
        /* the land: wet sand, bare rock on the slopes, dark ground on top */
        vec3 N=normalize(vec3(-A.b*uG,1.,-A.a*uG));vec4 q9=nt(vP*7.),q3=nt(vP*24.);float gr=q9.r,g2=q3.r;N=normalize(N-vec3(q9.g+q3.g*.8,0.,q9.b+q3.b*.8)*.16);float st=1.-N.y;
        vec3 al=mix(vec3(.009,.014,.016)*(.3+1.8*nt(vP*1.3+4.).r),vec3(.17,.185,.20)*(.45+1.1*gr),smoothstep(.12,.42,st));al=mix(al,vec3(.24,.25,.25),smoothstep(-.20,-.04,vD)*(1.-smoothstep(.3,.6,st)));al*=(.72+.5*g2)*1.45;al*=mix(1.,.35,smoothstep(-.03,.02,vD));
        float df=max(dot(N,uM),0.);c=al*(moon*df*B.r*5.2+vec3(.030,.045,.070)*(.5+.5*N.y)*B.g*2.9);c+=moon*pow(1.-max(dot(N,V),0.),4.)*B.r*df*.10;
        float cen=exp(-bd*bd*.17);c+=(al*2.6+.004)*k*(.14+.95*lit)*cen*B.g*foc*.62;c+=al*vec3(.8,.92,1.)*bm*(1.2+max(dot(N,normalize(vec3(-bq.x,.5,-bq.y))),0.)*5.)*2.4;
        /* the shoreline keeps the island's own colour, quiet: brighter once something is on it */
        c+=k*exp(-abs(vD+.03)*30.)*(.13+.20*lit)*foc;
        /* a mountain's ten rings burn up to how far the goal is */
        float ph=0.,pp=0.;for(int i=0;i<7;i++){if(uP[i].w<.95)continue;vec2 q=vP-uP[i].xy;float e=exp(-dot(q,q)/(uS*uS*1.5));if(e>ph){ph=e;pp=uP[i].z;}}
        float inside=smoothstep(.05,.09,ph),mr=ln(ph*10.,.35),ok=step(ph,pp)*step(.004,pp);float ed=(1.-smoothstep(0.,2.4,abs(ph-pp)/max(fwidth(ph),1e-5)))*step(.004,pp)*step(pp,.995);
        c+=foc*inside*(mix(k*.05,k*1.05,ok)*mr+k*ok*.16*ph+vec3(1.)*ed*1.1);
        c=mix(sea,c,edge);c*=mix(.2,1.,uG)*(1.-smoothstep(5.2,11.5,rr+max(-vP.y,0.)*.25)*.96);gl_FragColor=vec4(film(c*1.25),1.);}` });
  const g = new THREE.PlaneGeometry(2 * HALF, 2 * HALF, lite ? 160 : 240, lite ? 160 : 240); g.rotateX(-Math.PI / 2); const land = new THREE.Mesh(g, landM); land.frustumCulled = false; scene.add(land);
  { const og = new THREE.PlaneGeometry(70, 70); og.rotateX(-Math.PI / 2); og.translate(0, -0.012, 0); const out = new THREE.Mesh(og, landM); out.frustumCulled = false; out.renderOrder = 1; scene.add(out); }

  /* what waits for its light: a lantern at every hour, a stone for every day of a habit, a plinth for every month, all dark */
  const O3 = new THREE.Object3D(), many = (geo, m, L3) => { const x = new THREE.InstancedMesh(geo, m, Math.max(1, L3.length)); L3.forEach((q, i) => { O3.position.set(q[0], q[1], q[2]); O3.scale.set(q[3], q[4], q[5] ?? q[3]); O3.rotation.set(0, q[6] || 0, 0); O3.updateMatrix(); x.setMatrixAt(i, O3.matrix); }); x.count = L3.length; x.frustumCulled = false; scene.add(x); props.push(x); return x; };
  const props = [], iron = polish({ color: 0x39434d, metal: 0.9, rough: 0.35, tint: 0x9fc4e6 }), stone = polish({ color: 0x2a3036, metal: 0, rough: 0.6, tint: 0x9fc4e6 }), glassy = polish({ color: 0x7f97a8, metal: 0.6, rough: 0.15, tint: 0xbfe0ff, emi: 0x2c4a60, emiK: 0.5 });
  { const cy = new THREE.CylinderGeometry(0.5, 0.62, 1, 8); cy.translate(0, 0.5, 0); const posts = [], tops = [], st = [], pl = [];
    for (let q = 0; q < 24; q++) { const a = (q / 24) * Math.PI * 2, R1 = 2.38, x = AREA.time.x + Math.sin(a) * R1, z = AREA.time.z - Math.cos(a) * R1, bigH = q % 6 === 0 ? 0.46 : 0.26; posts.push([x, TOP - 0.05, z, 0.05, bigH]); tops.push([x, TOP - 0.05 + bigH, z, 0.12, 0.13]); }
    const rows0 = ROWS.length || 4, gp0 = Math.min(0.88, 4.2 / rows0); for (let i = 0; i < rows0; i++) for (let j = 0; j < 28; j++) st.push([AREA.habits.x - 2.16 + j * 0.16, TOP - 0.03, AREA.habits.z - ((rows0 - 1) * gp0) / 2 + i * gp0, 0.105, 0.07]);
    if (full.money ? M.money.any : true) for (let i = 0; i < 6; i++) for (const sx of [-0.12, 0.12]) pl.push([AREA.money.x - 1.75 + i * 0.7 + sx, TOP - 0.04, AREA.money.z - 0.35, 0.21, full.money ? 0.09 : 0.1 + 0.05 * i, 0.21]);
    many(cy, iron, posts); many(cy, glassy, tops); many(cy, stone, st); many(cy, iron, pl); }
  /* today: a lighthouse on its own rock, inside the ring that counts the day */
  const turnG = (pts) => new THREE.LatheGeometry(pts.map((q) => new THREE.Vector2(q[0], q[1])), 28), TW = new THREE.Group(), put3 = (geo, m) => { const x = new THREE.Mesh(geo, m); TW.add(x); return x; }; TW.position.y = 0.05; TW.scale.setScalar(1.85); scene.add(TW);
  put3(turnG([[0.21, 0.1], [0.2, 0.24], [0.165, 0.27], [0.105, 1.02], [0.165, 1.05], [0.165, 1.09], [0.08, 1.09]]), polish({ color: 0xb9c4cc, metal: 0, rough: 0.45, tint: 0x9fc4e6 }));
  put3(turnG([[0.09, 1.3], [0.125, 1.3], [0.1, 1.36], [0.02, 1.45], [0, 1.52]]), iron); const lens = put3(turnG([[0.075, 1.09], [0.085, 1.2], [0.075, 1.3], [0, 1.3]]), new THREE.MeshBasicMaterial({ color: 0xeaf8ff }));
  const beamU = { uK: { value: 1 } }, bG = new THREE.CylinderGeometry(0.62, 0.045, 7.2, 24, 1, true); bG.rotateZ(-Math.PI / 2); bG.translate(3.6, 0, 0); const bmM = new THREE.Mesh(bG, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: beamU,
    vertexShader: 'varying float vX;varying vec3 vN,vV;void main(){vX=position.x/7.2;vec4 m=modelViewMatrix*vec4(position,1.);vN=normalize(normalMatrix*normal);vV=normalize(-m.xyz);gl_Position=projectionMatrix*m;}', fragmentShader: 'uniform float uK;varying float vX;varying vec3 vN,vV;void main(){float f=pow(abs(dot(normalize(vN),normalize(vV))),2.2);gl_FragColor=vec4(vec3(.62,.86,1.)*f*pow(1.-vX,2.2)*.34*uK,1.);}' })); bmM.position.y = 1.2;  bmM.rotation.order = 'YXZ'; TW.add(bmM);

  /* lamps: one glowing point each */
  const P = [], A = (k, x, z) => [AREA[k].x + x, AREA[k].z + z], white = '#FFFFFF', beams = [], hit = [];
  const lamp = (x, y, z, c, size, b, t, g) => P.push({ x, y, z, c, size, b, t: t || 0, g: g ?? 99 });
  const beam = (x, y, z, w, hh, c, b, t, g) => beams.push({ x, y, z, w, h: hh, c, b, t: t || 0, g: g ?? 99 });
  const dial = (hour, r) => { const a = (hour / 24) * Math.PI * 2; return [Math.sin(a) * r, -Math.cos(a) * r]; };
  /* Time */
  const ringR = (ago) => 2.12 - Math.min(3, Math.floor(ago / 7)) * 0.44;
  for (const x of M.time.items) { const r = ringR(x.ago) + ((x.ago % 7) - 3) * 0.038, [dx, dz] = dial(x.h, r), [px, pz] = A('time', dx, dz), when = `${L.C.dayShort(x.day)}, ${L.C.fmtTime(L.C.toHm(Math.round(x.h * 60) % 1440))}`, t = 0.3 + (27 - x.ago) * 0.025;
    if (x.kind === 'focus') { const hh = Math.min(1.5, 0.2 + x.min / 110); beam(px, TOP, pz, 0.055, hh, AREA.time.c, 0.95, t, x.ago); lamp(px, TOP + 0.05, pz, AREA.time.c, 0.3, 0.7, t, x.ago); } else lamp(px, TOP + 0.08, pz, x.ago < 7 ? '#DFF6FF' : AREA.time.c, 0.34, x.ago < 7 ? 1 : 0.8, t, x.ago);
    hit.push({ a: 'time', p: new THREE.Vector3(px, TOP + 0.1, pz), say: `${short(x.text, 60)}. ${when}${x.min ? ', ' + hrs(x.min) : ''}.` }); }
  /* Habits */
  const gap = Math.min(0.88, 4.2 / Math.max(1, ROWS.length)), z0 = -((ROWS.length - 1) * gap) / 2;
  ROWS.forEach((x, i) => { const z = z0 + i * gap; x.lamps.forEach((d, j) => { if (d.before) return; const [px, pz] = A('habits', -2.16 + j * 0.16, z); lamp(px, TOP + 0.07, pz, d.on ? (j === 27 ? white : AREA.habits.c) : '#5A6A70', d.on ? 0.36 : 0.13, d.on ? 1 : 0.45, 0.3 + j * 0.025, 27 - j); });
    const [hx, hz] = A('habits', 0, z); for (let q = -1; q <= 1; q++) hit.push({ a: 'habits', p: new THREE.Vector3(hx + q * 1.5, TOP, hz), say: `${short(x.name, 60)}: ${x.rate == null ? L.plural(x.on, 'tick') : x.on + ' of ' + x.can} in 4 weeks. ${x.label}.` }); });
  /* Money */
  if (M.money.any) M.money.months.forEach((m, i) => { const [px, pz] = A('money', -1.75 + i * 0.7, -0.35); if (m.a > 0) beam(px - 0.12, TOP, pz, 0.17, 0.08 + 1.7 * m.a, AREA.money.c, 1.05, 0.5 + i * 0.16); if (m.b > 0) beam(px + 0.12, TOP, pz, 0.17, 0.08 + 1.7 * m.b, '#C9D2E6', 0.42, 0.58 + i * 0.16); if (!m.entered) lamp(px, TOP + 0.05, pz, '#5A6A70', 0.12, 0.4, 0.5);
    hit.push({ a: 'money', p: new THREE.Vector3(px, TOP + 0.5, pz), say: m.entered ? `${m.label}: ${m.net > 0 ? 'more came in than went out' : m.net < 0 ? 'more went out than came in' : 'in and out are equal'}.` : `${m.label}: nothing written down.` }); });
  const arcs = [], ring = (x, z, r, w, p, c, n, t) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(r * 2.6, r * 2.6), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uP: { value: p }, uC: { value: v3(c) }, uN: { value: n || 0 }, uW: { value: w / r }, uG: { value: instant ? 1 : 0 }, uF: { value: 1 } },
    vertexShader: 'varying vec2 v;void main(){v=(uv-.5)*2.6;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform float uP,uN,uW,uG,uF;uniform vec3 uC;varying vec2 v;void main(){float r=length(v),a=atan(v.x,v.y)/6.28318;a=a<0.?a+1.:a;float b=1.-smoothstep(uW*.5,uW*.5+.025,abs(r-1.));if(uN>1.5){float f=abs(fract(a*uN)-.5)*2.;b*=1.-smoothstep(.9,.96,f);a=(floor(a*uN)+.5)/uN;}float on=step(a,uP*uG);float gl=exp(-abs(r-1.)*9.)*on*.28;gl_FragColor=vec4(uC*(b*mix(.16,1.,on)+gl)*uF,1.);}` }));
    m.rotation.x = -Math.PI / 2; m.position.set(x, t, z); scene.add(m); arcs.push(m); return m; };
  M.money.saving.slice(0, 4).forEach((q, i, a) => { const [px, pz] = A('money', (i - (a.length - 1) / 2) * 1.05, M.money.any ? 1.2 : 0); ring(px, pz, 0.38, 0.1, q.p, AREA.money.c, 0, TOP + 0.07).userData.a = 'money'; hit.push({ a: 'money', p: new THREE.Vector3(px, TOP, pz), say: `${short(q.name, 50)}: ${pct(q.p)} saved.` }); });
  /* Goals: the summit lamp, and the road that work built */
  const roads = [], mid = (a, b, up) => new THREE.QuadraticBezierCurve3(a, new THREE.Vector3((a.x + b.x) / 2, up, (a.z + b.z) / 2), b);
  PEAKS.forEach((q, i) => { const p = PK[i], top = TOP + PH; if (q.done) { lamp(p.x, top + 0.05, p.y, white, 0.9, 1, 1.6); beam(p.x, top, p.y, 0.05, 1.5, AREA.goals.c, 0.9, 1.7); } else lamp(p.x, top + 0.03, p.y, AREA.goals.c, 0.22, 0.6, 1.6);
    hit.push({ a: 'goals', p: new THREE.Vector3(p.x, TOP + 0.9, p.y), say: `${short(q.name, 60)}: ${q.pct == null ? 'no measure yet' : q.pct + '%'}. ${q.done ? 'Done.' : q.work ? L.plural(q.work, 'finished thing') + ' tied to it in 4 weeks.' : 'Nothing finished for it in 4 weeks.'}` });
    if (q.work) roads.push({ c: mid(new THREE.Vector3(AREA.time.x + 2.3, TOP + 0.02, AREA.time.z + 0.2), new THREE.Vector3(p.x - 0.1, TOP + 0.75, p.y + 0.25), 1.9 + i * 0.12), w: Math.min(1, 0.4 + q.work / 14), n: Math.min(6, q.work), a: AREA.time.c, b: AREA.goals.c, k: 'goals' });
    if (q.money && full.money) roads.push({ c: mid(new THREE.Vector3(AREA.money.x, TOP, AREA.money.z - 2.2), new THREE.Vector3(p.x, TOP + 0.6, p.y + 0.3), 1.8), w: 0.6, n: 1, a: AREA.money.c, b: AREA.goals.c, k: 'goals' }); });
  for (const r of roads) { r.m = new THREE.Mesh(new THREE.TubeGeometry(r.c, 60, 0.014 + 0.02 * r.w, 6), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: U.uT, uG: U.uG, uA: { value: v3(r.a) }, uB: { value: v3(r.b) }, uW: { value: r.w }, uN: { value: r.n }, uF: { value: 1 } },
    vertexShader: 'varying float u;void main(){u=uv.x;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform float uT,uG,uW,uN,uF;uniform vec3 uA,uB;varying float u;void main(){float p=fract(u*uN-uT*.22);float d=pow(p,14.);gl_FragColor=vec4(mix(uA,uB,u)*(.32+.3*uW+d*1.1)*step(u,uG*1.02)*uF,1.);}' })); scene.add(r.m); }
  /* Today: one step of the ring for each thing planned or done today */
  const due = M.habits.filter((x) => x.per === 'day' || x.today), tN = M.time.doneToday + M.time.openToday + due.length, tOn = M.time.doneToday + due.filter((x) => x.today).length;
  ring(0, 0, 0.72, 0.13, tN ? tOn / tN : 0, '#5FE6D8', Math.min(40, tN), 0.05).userData.a = 'today'; if (tN && tOn === tN) lamp(0, 1.8, 0, white, 0.9, 0.9, 1);
  hit.push({ a: 'all', p: new THREE.Vector3(0, 0.05, 0), say: tN ? `Today: ${tOn} of ${tN} done.` : 'Today: nothing planned yet.' });

  const pg = new THREE.BufferGeometry(), n = P.length, arr = (k, s, f) => { const a = new Float32Array(Math.max(1, n) * s); P.forEach((q, i) => f(q, a, i * s)); pg.setAttribute(k, new THREE.BufferAttribute(a, s)); }, cc = new THREE.Color(), near = (x, z) => KEYS.reduce((b, k, i) => { const d = (x - AREA[k].x) ** 2 + (z - AREA[k].z) ** 2; return d < b[0] ? [d, i] : b; }, [1e9, 0])[1];
  arr('position', 3, (q, a, o) => a.set([q.x, q.y, q.z], o)); arr('aC', 3, (q, a, o) => { cc.set(q.c); a.set([cc.r, cc.g, cc.b], o); }); arr('aS', 4, (q, a, o) => a.set([q.size, q.b, q.t, near(q.x, q.z)], o)); arr('aG', 1, (q, a, o) => { a[o] = q.g; });
  const FOC = 'float foc(float i,vec4 f){return i<.5?f.x:i<1.5?f.y:i<2.5?f.z:f.w;}';
  const LU = { uT: { value: instant ? 99 : 0 }, uH: { value: 800 }, uD: { value: 0 }, uF: U.uF };
  const pts = new THREE.Points(pg, new THREE.ShaderMaterial({ uniforms: LU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 aC;attribute vec4 aS;attribute float aG;uniform float uT,uH,uD;uniform vec4 uF;varying vec3 vC;${FOC}void main(){float k=smoothstep(aS.z,aS.z+.7,uT)*step(uD-.5,aG);vC=aC*aS.y*k*foc(aS.w,uF);vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=max(2.,aS.x*(1.+.8*(1.-k))*uH*projectionMatrix[1][1]*.5/-m.z);}`,
    fragmentShader: 'varying vec3 vC;void main(){float d=length(gl_PointCoord-.5)*2.,g=max(0.,1.-d);gl_FragColor=vec4(vC*(smoothstep(.3,.2,d)*.85+g*g*g*.34),1.);}' })); pts.frustumCulled = false; if (n) scene.add(pts);
  if (beams.length) { const bg = new THREE.InstancedBufferGeometry(), bx = new THREE.CylinderGeometry(0.5, 0.5, 1, 6, 1, true); bx.translate(0, 0.5, 0); bg.index = bx.index; bg.attributes.position = bx.attributes.position; bg.attributes.normal = bx.attributes.normal; bg.instanceCount = beams.length;
    const ia = (k, s, f) => { const a = new Float32Array(beams.length * s); beams.forEach((q, i) => a.set(f(q), i * s)); bg.setAttribute(k, new THREE.InstancedBufferAttribute(a, s)); };
    ia('aP', 4, (q) => [q.x, q.y, q.z, near(q.x, q.z)]); ia('aD', 4, (q) => [q.w, q.h, q.b, q.t]); ia('aG', 1, (q) => [q.g]); ia('aC', 3, (q) => { cc.set(q.c); return [cc.r, cc.g, cc.b]; });
    const bm = new THREE.Mesh(bg, new THREE.ShaderMaterial({ uniforms: LU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: `attribute vec4 aP,aD;attribute vec3 aC;attribute float aG;uniform float uT,uD;uniform vec4 uF;varying vec3 vC;varying float vY,vE;${FOC}void main(){float k=(1.-pow(1.-clamp((uT-aD.w)/1.1,0.,1.),3.))*step(uD-.5,aG);vec3 p=vec3(position.x*aD.x,position.y*aD.y*k,position.z*aD.x)+aP.xyz;vY=position.y;vec4 m=modelViewMatrix*vec4(p,1.);vE=abs(dot(normalize(normalMatrix*normal),normalize(-m.xyz)));vC=aC*aD.z*foc(aP.w,uF)*step(.001,k);gl_Position=projectionMatrix*m;}`,
      fragmentShader: 'varying vec3 vC;varying float vY,vE;void main(){float e=.3+.5*vE;gl_FragColor=vec4(vC*(e*(.28+.55*vY)+smoothstep(.965,1.,vY)*.55+smoothstep(.06,0.,vY)*.3),1.);}' })); bm.frustumCulled = false; scene.add(bm); }
  /* the dial's own rings and hours, only faint, so a lamp's place can be read */
  const dg = []; for (let w = 0; w < 4; w++) for (let i = 0; i < 96; i++) { const [a, b] = dial(i / 4, 2.12 - w * 0.44), [c, d] = dial((i + 1) / 4, 2.12 - w * 0.44); dg.push(AREA.time.x + a, TOP + 0.09, AREA.time.z + b, AREA.time.x + c, TOP + 0.09, AREA.time.z + d); }
  for (let q = 0; q < 24; q++) { const [a, b] = dial(q, 2.3), [c, d] = dial(q, q % 6 ? 2.38 : 2.52); dg.push(AREA.time.x + a, TOP + 0.09, AREA.time.z + b, AREA.time.x + c, TOP + 0.09, AREA.time.z + d); }
  const dm = new THREE.LineBasicMaterial({ color: AREA.time.c, transparent: true, opacity: full.time ? 0.3 : 0.16, blending: THREE.AdditiveBlending, depthWrite: false }), dl = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(dg, 3)), dm); scene.add(dl);

  /* names */
  const T = (html, c, p, a, side) => { const q = { el: tag(html, c, side), p, a, hide: false }; tags.push(q); return q; };
  for (const k of KEYS) T(`${AREA[k].name}`, AREA[k].c, new THREE.Vector3(AREA[k].x - 0.5, TOP + 0.1, AREA[k].z + 3.05), 'all');
  for (const [w, hh] of [['midnight', 0], ['6 AM', 6], ['noon', 12], ['6 PM', 18]]) { const [a, b] = dial(hh, 2.62); T(w, AREA.time.c, new THREE.Vector3(AREA.time.x + a, TOP, AREA.time.z + b), 'time', hh === 18 ? 'r' : ''); }
  ROWS.forEach((x, i) => T(esc(short(x.name, 18)), AREA.habits.c, new THREE.Vector3(AREA.habits.x - 2.35, TOP + 0.1, AREA.habits.z + z0 + i * gap - (ROWS.length < 6 ? 0.36 : 0.2)), 'habits'));
  M.money.months.forEach((m, i) => { if (M.money.any && (i === 0 || i === 5)) T(m.label, AREA.money.c, new THREE.Vector3(AREA.money.x - 1.95 + i * 0.7, TOP, AREA.money.z + 0.1), 'money'); });
  M.money.saving.slice(0, 4).forEach((q, i, a) => T(esc(short(q.name, 12)), AREA.money.c, new THREE.Vector3(AREA.money.x + (i - (a.length - 1) / 2) * 1.05 - 0.3, TOP, AREA.money.z + (M.money.any ? 1.85 : 0.6)), 'money'));
  PEAKS.forEach((q, i) => T(esc(short(q.name, 18)) + (q.pct == null ? '' : ' ' + q.pct + '%'), AREA.goals.c, new THREE.Vector3(PK[i].x - 0.62, TOP + 0.02, PK[i].y + 0.72), 'goals'));

  const frame = { w: 7.75, h: 7.3 }, to = { x: 0, y: 0.1, z: 0.1 + poster(1.9), w: 7.75, h: 7.3 }, foc = [1, 1, 1, 1];
  const fly = (a) => { const q = AREA[a]; Object.assign(to, q ? { x: q.x, y: 0.55, z: q.z + 0.1, w: 3.15, h: a === 'goals' ? 2.7 : 2.5 } : { x: 0, y: 0.1, z: 0.1 + poster(1.9), w: 7.75, h: 7.3 }); KEYS.forEach((k, i) => { foc[i] = !q || k === a ? 1 : 0.22; }); for (const t of tags) t.hide = t.a !== a; if (ctx.still) { step(1); ctx.redraw(); } };
  const step = (k) => { target.x += (to.x - target.x) * k; target.y += (to.y - target.y) * k; target.z += (to.z - target.z) * k; frame.w += (to.w - frame.w) * k; frame.h += (to.h - frame.h) * k; const f = U.uF.value, a = [f.x, f.y, f.z, f.w].map((x, i) => x + (foc[i] - x) * k); f.set(...a); dm.opacity = (full.time ? 0.3 : 0.16) * a[0]; for (const m of arcs) m.material.uniforms.uF.value = m.userData.a === 'money' ? a[2] : Math.max(0.3, Math.min(...a)); for (const r of roads) r.m.material.uniforms.uF.value = 0.35 + 0.65 * Math.min(a[0], 1) * (area === 'habits' || area === 'money' ? 0.2 : 1); };
  for (const t of tags) t.hide = t.a !== 'all';
  let hh = 800; const still3 = ctx.still || matchMedia('(prefers-reduced-motion: reduce)').matches;
  return { scene, camera, target, frame, tags, hit, fly, day: (ago) => { LU.uD.value = ago; ctx.redraw(); }, dispose() { rtA.dispose(); rtB.dispose(); }, resize(w, hgt, dpr) { LU.uH.value = hgt * dpr; hh = hgt; },
    update(t, dt) { U.uT.value = t; if (dt) step(1 - Math.exp(-dt * 4.2)); { const a = still3 ? 2.2 : 2.2 + t * 0.32; U.uBeam.value.set(Math.cos(a), -Math.sin(a)); bmM.rotation.set(0, a, -0.10); const fm = foc.some((x) => x < 1) ? 0.35 : 1; beamU.uK.value = fm; }
      if (!instant) { const k = H.ease((t - 0.05) / 1.1); U.uG.value = k; for (const m of props) m.position.y = (k - 1) * 0.6; LU.uT.value = t; for (const m of arcs) m.material.uniforms.uG.value = k; } } };
}

const mod = { id: 'lifemap', still: 9, clear: 0x000000, bloom: { strength: 0.5, radius: 0.55, threshold: 0.5 }, orbit: { yaw: 0, pitch: 0.9, dist: 22, minPitch: 0.35, maxPitch: 1.45, drift: 0.07 }, async data() { return M; }, build(c) { const b = build(c); S.fly = b.fly; return b; } };
S = boot(mod);
/* the four weeks again, day by day: Play runs them in six seconds, or drag to any day */
if (M.time.items.length || M.habits.some((x) => x.on)) {
  const dayAt = (i) => L.C.addDays(M.from, i), did = Array.from({ length: L.DAYS }, (_, i) => [M.time.items.filter((x) => x.ago === 27 - i).length, M.habits.filter((x) => x.lamps[i].on).length]);
  scrub({ label: 'Replay', n: L.DAYS, walk: true, fmt: (i) => (i === 27 ? 'Today' : L.C.dayShort(dayAt(i)).slice(4)), on(i, moving) {
    if (S.built) S.built.day(27 - i); picked = i === 27 && !moving ? null : `${L.C.dayWord(dayAt(i), M.today)}: ${L.plural(did[i][0], 'thing')} finished, ${L.plural(did[i][1], 'habit')} ticked.`; $('lfOne').textContent = picked || M.say[0].text; } });
  const b = document.querySelector('.hub-scrub'); if (b) { b.classList.add('lf-scrub'); $('lfTabs').after(b); }
}
const v = new THREE.Vector3();
S.onTap = (x, y) => {
  const B = S.built; if (!B) return; let best = null, bd = 34 * 34; const at = (p) => { v.copy(p).project(B.camera); return v.z >= 1 ? 1e9 : ((v.x * 0.5 + 0.5) * S.w - x) ** 2 + ((-v.y * 0.5 + 0.5) * S.h - y) ** 2; };
  if (area !== 'all') { for (const q of B.hit) if (q.a === area) { const d = at(q.p); if (d < bd) { bd = d; best = q; } } if (best) { picked = best.say; $('lfOne').textContent = picked; return; } }
  const c = B.hit.find((q) => q.a === 'all'); if (area === 'all' && at(c.p) < 40 * 40) { picked = c.say; $('lfOne').textContent = picked; return; }
  let k = null, kd = 1e9; for (const a of KEYS) { const d = at(new THREE.Vector3(AREA[a].x, TOP, AREA[a].z)); if (d < kd) { kd = d; k = a; } }
  if (area === 'all') { if (kd < (S.w * 0.24) ** 2) go(k); } else go(area);
};
window.LIFE = { M, go, get area() { return area; } };
const a0 = new URLSearchParams(location.search).get('area'); if (AREA[a0]) { const t = setInterval(() => { if (S.built) { clearInterval(t); go(a0); } }, 60); }
