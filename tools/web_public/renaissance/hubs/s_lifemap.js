/* LIFE MAP (wave 12-26, d-life): his own four weeks as a night chart with four islands. Every light is one thing he did, at its true place:
 *   Time    a 24 hour dial (midnight at the back, noon in front), four rings = four weeks, the newest outside. Lamp = finished task, beam = focus, taller = longer
 *   Habits  one row a habit, 28 lamps = 28 days, today on the right
 *   Money   two columns a month: in and out, as shares of the biggest month (never an amount), and one ring a savings goal, filled as far as it is saved
 *   Goals   one mountain a goal, ten contour rings, each 10%, lit up to how far it is. A road from Time = finished work tied to that goal in four weeks, more = brighter
 * The ring in the middle is today: what is done of what was planned. Data: lifecore.js, this phone only. */
import { boot, THREE, H, tag, scrub } from './hubs.js?v=10';
import * as L from './lifecore.js?v=1';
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
    out.push(h('h2', { text: 'How to read it' }), h('p', { text: 'Each lamp is one thing you did in the last 28 days, on its own island. The ring in the middle is today. Each ring on a mountain is 10%, lit up to where you are. A road from Time to a mountain means finished work tied to that goal.' }),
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
  const { lite } = ctx, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.5, 120), target = new THREE.Vector3(0, 0.1, 0.25), tags = [], instant = seen();
  const C2 = KEYS.map((k) => new THREE.Vector2(AREA[k].x, AREA[k].z)), PK = Array.from({ length: 7 }, (_, i) => { if (!PEAKS[i]) return new THREE.Vector4(0, 0, 0, 0); const [x, z] = peakAt(i, PEAKS.length); return new THREE.Vector4(AREA.goals.x + x, AREA.goals.z + z, PEAKS[i].pct == null ? 0 : PEAKS[i].pct / 100, 1); });
  const PS = PEAKS.length > 4 ? 0.44 : 0.56, PH = 1.75;
  const U = { uC: { value: C2 }, uK: { value: KEYS.map((k) => v3(AREA[k].c)) }, uL: { value: new THREE.Vector4(...KEYS.map((k) => (full[k] ? 1 : 0.42))) }, uP: { value: PK }, uS: { value: PS }, uT: { value: 0 }, uG: { value: instant ? 1 : 0 }, uF: { value: new THREE.Vector4(1, 1, 1, 1) } };
  /* sea and land are one sheet: the coast is noise, the mountains are his goals */
  const g = new THREE.PlaneGeometry(34, 34, lite ? 170 : 260, lite ? 170 : 260); g.rotateX(-Math.PI / 2);
  const land = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U, extensions: { derivatives: true },
    vertexShader: `uniform vec2 uC[4];uniform vec4 uP[7];uniform float uS,uG;varying vec2 vP;varying float vH;${NOISE}
      void main(){vec3 p=position;vP=p.xz;float d=99.;for(int i=0;i<4;i++)d=min(d,coast(vP,uC[i]));float h=${TOP}*smoothstep(.12,-.62,d);
      for(int i=0;i<7;i++){vec2 q=vP-uP[i].xy;h+=uP[i].w*${PH.toFixed(2)}*exp(-dot(q,q)/(uS*uS*1.5))*uG;}
      vH=h;p.y=h;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
    fragmentShader: `uniform vec2 uC[4];uniform vec3 uK[4];uniform vec4 uP[7],uL,uF;uniform float uS,uT,uG;varying vec2 vP;varying float vH;${NOISE}
      float ln(float v,float w){float f=abs(fract(v-.5)-.5)/max(fwidth(v),1e-4);return 1.-smoothstep(w,w+1.,f);}
      void main(){float bd=99.,b2=99.,vD=99.;vec3 k=vec3(0.);float lit=0.,foc=1.;for(int i=0;i<4;i++){float d=length(vP-uC[i]);if(d<bd){b2=bd;bd=d;vD=coast(vP,uC[i]);k=uK[i];lit=i==0?uL.x:i==1?uL.y:i==2?uL.z:uL.w;foc=i==0?uF.x:i==1?uF.y:i==2?uF.z:uF.w;}else b2=min(b2,d);}float seam=smoothstep(.06,.4,b2-bd);
        float land=smoothstep(.02,-.02,vD),far=1.-smoothstep(7.5,15.,length(vP));vec3 c=vec3(0.);
        /* the sea: a chart's grid and depth lines that fade away from the coast */
        float sea=1.-land;vec2 gd=abs(fract(vP/1.5-.5)-.5)/fwidth(vP/1.5);float grid=1.-min(min(gd.x,gd.y),1.);
        c+=sea*far*(vec3(.05,.09,.13)*grid*.55+vec3(.006,.012,.02));
        float dl=ln(vD/.42-uT*.035,.15)*smoothstep(2.3,.0,vD)*step(.06,vD);c+=sea*k*dl*(.2+.16*lit)*foc*seam;
        c+=sea*k*exp(-max(vD,0.)*3.2)*.13*lit*foc*seam;
        /* the coast */
        float sh=1.-smoothstep(.8,2.2,abs(vD)/fwidth(vD));c+=k*sh*(.35+.75*lit)*foc*seam;
        /* land: contour lines; a mountain's lines burn up to how far the goal is */
        float ph=0.,pp=0.;for(int i=0;i<7;i++){if(uP[i].w<.5)continue;vec2 q=vP-uP[i].xy;float e=exp(-dot(q,q)/(uS*uS*1.5));if(e>ph){ph=e;pp=uP[i].z;}}
        float inside=smoothstep(.05,.09,ph),cl=ln(vH/.125+.5,.25)*(1.-smoothstep(.0,.03,ph)),mr=ln(ph*10.,.3);
        float ok=step(ph,pp)*step(.004,pp);vec3 on=mix(k,vec3(1.),.28)*1.15,off=k*.17;
        vec3 mt=mix(off,on,ok);float edge=(1.-smoothstep(.0,2.4,abs(ph-pp)/fwidth(ph)))*step(.004,pp)*step(pp,.995);
        c+=land*foc*(k*(.022+.03*lit)*(1.+ns(vP*3.))+mix(k*cl*.13*(.5+lit),mt*mr,inside)+inside*(mt*.09*ph+vec3(1.,.96,1.)*edge*.9));
        gl_FragColor=vec4(c*mix(.25,1.,uG),1.);}` }));
  scene.add(land);

  /* lamps: one glowing point each */
  const P = [], A = (k, x, z) => [AREA[k].x + x, AREA[k].z + z], white = '#FFFFFF', beams = [], hit = [];
  const lamp = (x, y, z, c, size, b, t, g) => P.push({ x, y, z, c, size, b, t: t || 0, g: g ?? 99 });
  const beam = (x, y, z, w, hh, c, b, t, g) => beams.push({ x, y, z, w, h: hh, c, b, t: t || 0, g: g ?? 99 });
  const dial = (hour, r) => { const a = (hour / 24) * Math.PI * 2; return [Math.sin(a) * r, -Math.cos(a) * r]; };
  /* Time */
  const ringR = (ago) => 2.12 - Math.min(3, Math.floor(ago / 7)) * 0.44;
  for (const x of M.time.items) { const r = ringR(x.ago) + ((x.ago % 7) - 3) * 0.038, [dx, dz] = dial(x.h, r), [px, pz] = A('time', dx, dz), when = `${L.C.dayShort(x.day)}, ${L.C.fmtTime(L.C.toHm(Math.round(x.h * 60) % 1440))}`, t = 0.3 + (27 - x.ago) * 0.045;
    if (x.kind === 'focus') { const hh = Math.min(1.5, 0.2 + x.min / 110); beam(px, TOP, pz, 0.055, hh, AREA.time.c, 0.95, t, x.ago); lamp(px, TOP + 0.05, pz, AREA.time.c, 0.3, 0.7, t, x.ago); } else lamp(px, TOP + 0.08, pz, x.ago < 7 ? '#DFF6FF' : AREA.time.c, 0.34, x.ago < 7 ? 1 : 0.8, t, x.ago);
    hit.push({ a: 'time', p: new THREE.Vector3(px, TOP + 0.1, pz), say: `${short(x.text, 60)}. ${when}${x.min ? ', ' + hrs(x.min) : ''}.` }); }
  /* Habits */
  const gap = Math.min(0.88, 4.2 / Math.max(1, ROWS.length)), z0 = -((ROWS.length - 1) * gap) / 2;
  ROWS.forEach((x, i) => { const z = z0 + i * gap; x.lamps.forEach((d, j) => { if (d.before) return; const [px, pz] = A('habits', -2.16 + j * 0.16, z); lamp(px, TOP + 0.07, pz, d.on ? (j === 27 ? white : AREA.habits.c) : '#5A6A70', d.on ? 0.36 : 0.13, d.on ? 1 : 0.45, 0.3 + j * 0.045, 27 - j); });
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
  ring(0, 0, 0.72, 0.13, tN ? tOn / tN : 0, '#5FE6D8', Math.min(40, tN), 0.05).userData.a = 'today'; if (tN && tOn === tN) lamp(0, 0.1, 0, white, 0.9, 0.9, 1);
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

  const frame = { w: 7.5, h: 6.9 }, to = { x: 0, y: 0.1, z: 0.25, w: 7.5, h: 6.9 }, foc = [1, 1, 1, 1];
  const fly = (a) => { const q = AREA[a]; Object.assign(to, q ? { x: q.x, y: 0.55, z: q.z + 0.1, w: 3.15, h: a === 'goals' ? 2.7 : 2.5 } : { x: 0, y: 0.1, z: 0.25, w: 7.5, h: 6.9 }); KEYS.forEach((k, i) => { foc[i] = !q || k === a ? 1 : 0.22; }); for (const t of tags) t.hide = t.a !== a; if (ctx.still) { step(1); ctx.redraw(); } };
  const step = (k) => { target.x += (to.x - target.x) * k; target.y += (to.y - target.y) * k; target.z += (to.z - target.z) * k; frame.w += (to.w - frame.w) * k; frame.h += (to.h - frame.h) * k; const f = U.uF.value, a = [f.x, f.y, f.z, f.w].map((x, i) => x + (foc[i] - x) * k); f.set(...a); dm.opacity = (full.time ? 0.3 : 0.16) * a[0]; for (const m of arcs) m.material.uniforms.uF.value = m.userData.a === 'money' ? a[2] : Math.max(0.3, Math.min(...a)); for (const r of roads) r.m.material.uniforms.uF.value = 0.35 + 0.65 * Math.min(a[0], 1) * (area === 'habits' || area === 'money' ? 0.2 : 1); };
  for (const t of tags) t.hide = t.a !== 'all';
  let hh = 800;
  return { scene, camera, target, frame, tags, hit, fly, day: (ago) => { LU.uD.value = ago; ctx.redraw(); }, resize(w, hgt, dpr) { LU.uH.value = hgt * dpr; hh = hgt; },
    update(t, dt) { U.uT.value = t; if (dt) step(1 - Math.exp(-dt * 4.2)); if (!instant) { const k = H.ease((t - 0.1) / 2); U.uG.value = k; LU.uT.value = t; for (const m of arcs) m.material.uniforms.uG.value = k; } } };
}

const mod = { id: 'lifemap', still: 9, clear: 0x000000, bloom: { strength: 0.62, radius: 0.55, threshold: 0.22 }, orbit: { yaw: 0, pitch: 1.0, dist: 22, minPitch: 0.35, maxPitch: 1.45, drift: 0.07 }, async data() { return M; }, build(c) { const b = build(c); S.fly = b.fly; return b; } };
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
