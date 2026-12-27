// THE OBSERVATORY (hub 70, Fri 2026-12-25): the whole system as one living sky. Olympus is the eclipse in the middle; JARVIS, trading,
// research, business, money, planner, goals and knowledge are worlds lit by it; every hub is a light on its world's orbit.
// Truth rules: nothing here is typed in. Hubs and their state = intel/registry.json, dates = intel/sources.json, history = intel/events.json
// (all three from tools/intel_build.py). A thread between two worlds exists only when hubs of both read the same file; light only travels on
// it when that file is fresh. A hub that waits for a connection is a hollow ring, never a light. Dust and stars are scenery, and say so.
// Raw WebGL2 (no library): low-res nebula -> HDR scene -> bloom -> film composite. Hidden page, list view or reduced motion = no frames.
// Test hook: window.OBS.

// ------------------------------------------------------------------------------------------------------------------ the model (pure)
export const DAY = 86400e3;
const lin = (hex) => [1, 3, 5].map((i) => Math.pow(parseInt(hex.slice(i, i + 2), 16) / 255, 1.9));
const W = (id, name, css, r, p, wide, line) => ({ id, name, css, c: lin(css), r, p, wide, line });
export const AREAS = [   // p = the place on a phone, wide = on a wide screen; colours are the Data page's own (registry.json categories)
  W('olympus', 'Olympus', '#A78BFF', 1.0, [0, 0, 0], [0, 0, 0], 'The whole app: its health, its history, and what connects the parts.'),
  W('jarvis', 'JARVIS', '#8DB6FF', 0.45, [1.02, 4.5, -0.7], [-6.6, 0.95, -0.7], 'The assistant: what it does, knows and learns.'),
  W('business', 'Agency', '#FF8A78', 0.46, [-1.62, 3.5, 0.6], [-5.0, -1.75, 0.7], 'The marketing company: clients, pipeline, delivery.'),
  W('trading', 'Trading', '#63C7FF', 0.52, [1.92, 2.32, 1.0], [-3.7, 1.95, 1.1], 'The bots, the accounts, the proof and the risk.'),
  W('planner', 'Planner', '#6FE0D2', 0.40, [-2.12, 1.32, -1.4], [-2.3, -2.05, -1.5], 'Time, tasks and the shape of the day.'),
  W('market', 'The market', '#57E389', 0.46, [2.2, -0.22, -1.2], [2.35, 2.05, -1.1], 'NQ and everything around it: rates, gamma, earnings, news.'),
  W('money', 'Money', '#45DD9B', 0.44, [-2.0, -1.42, 0.9], [3.4, -1.95, 1.0], 'Cash, income, costs and where capital sits.'),
  W('research', 'Research', '#B4BFFF', 0.46, [1.82, -2.45, 0.4], [4.75, 1.75, 0.4], 'Experiments, discoveries and open questions.'),
  W('goals', 'Goals', '#FFB0C4', 0.38, [-1.52, -3.38, -0.9], [6.75, 0.35, 0.7], 'Where it is all going, and the decisions on the way.'),
  W('knowledge', 'Knowledge', '#F28BD6', 0.41, [0.62, -4.5, 0.5], [5.75, -1.65, -0.6], 'Everything written down, and how it links.'),
];
const AIX = Object.fromEntries(AREAS.map((a, i) => [a.id, i]));
export const STATES = { live: 'Live', partial: 'Partly live', needs: 'Waiting', planned: 'Planned' };

// any stamp -> epoch ms. A bare date carries no hour: it becomes noon in New York plus 1 ms, and that odd millisecond marks "day only"
export function ms(v) {
  if (v == null || v === '') return null;
  if (typeof v === 'number') return Math.floor((v > 1e11 ? v : v * 1000) / 1000) * 1000;
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return Date.parse(v + 'T17:00:00Z') + 1;
  const t = Date.parse(v); return Number.isFinite(t) ? Math.floor(t / 1000) * 1000 : null;
}
const dayOnly = (t) => t % 1000 === 1;
const list = (j, ...keys) => { if (Array.isArray(j)) return j; for (const k of keys) { const v = j && j[k]; if (Array.isArray(v)) return v; if (v && typeof v === 'object') return Object.entries(v).map(([id, o]) => (o && typeof o === 'object' ? { id, ...o } : { id, at: o })); } return []; };
const path = (s) => String(s || '').replace(/[?#].*$/, '').replace(/^(\.\.?\/)+/, '').replace(/^\/+/, '').replace(/^tools\/web_public\//, '');

// which world a hub lives in: its category in the registry, with research and goals (their own worlds in the brief) taken out of it
export function areaOf(id, cat) {
  const s = String(id || '').toLowerCase(), c = String(cat || '').toLowerCase();
  if (/^(quant-research|market-discoveries|research-hq|discoveries|unknown)$/.test(s) || c === 'research') return 'research';
  if (/^(goals|decisions|development|habits|financial-goals)$/.test(s) || c === 'goals') return 'goals';
  if (/^(nq-market|market-regime|economy)$/.test(s)) return 'market';
  if (/^(agency|business|marketing)$/.test(c)) return 'business';
  return AIX[c] != null ? c : 'olympus';                                      // olympus, data, cross
}
// which world an event belongs to: its own area word; market news and goal records by where they come from
function eventArea(area, from, href) {
  if (/^(goals|decisions)$/i.test(from)) return 'goals';
  if (area === 'trading' && (/^(scout|us calendar|sec filings|nq futures)/i.test(from) || /renaissance\/hubs\//.test(href))) return 'market';
  return areaOf('', area);
}
const NY = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }), dayMemo = new Map();
const nyDay = (t) => { const k = Math.floor(t / 36e5); let d = dayMemo.get(k); if (!d) { d = NY.format(k * 36e5); if (dayMemo.size > 6000) dayMemo.clear(); dayMemo.set(k, d); } return d; };
// what every hub reads: the files behind its numbers (the registry's metric ids -> the shared definitions in core.js), and his own private
// stores on this phone (only whether they are there and their date; nothing private is drawn or sent)
export async function reads(reg, core) {
  const out = {}, own = new Map();
  for (const x of list(reg, 'hubs')) {
    const s = new Set(); for (const id of (x.metrics || [])) { const d = core.def(id); if (!d || !d.source) continue; if (d.private) { const k = 'phone:' + d.source.name; s.add(k); if (!own.has(k)) own.set(k, { id: k, name: d.source.name.replace(/, this phone$/, ''), private: true, ids: [] }); own.get(k).ids.push(id); } else if (d.source.path) s.add(d.source.path); }
    out[x.id] = [...s];
  }
  for (const o of own.values()) { const ms_ = await Promise.all([...new Set(o.ids)].map((i) => core.metric(i).catch(() => null))); const on = ms_.filter((q) => q && q.value != null); o.used = !!on.length; o.at = on.map((q) => q.at).filter(Boolean).sort().pop() || null; }
  return { hubs: out, own: [...own.values()] };
}

// opened tonight (owner 12-25). Used only until registry.json has its own row for it
const GIANT = { id: 'giant', cat: 'market', name: 'The giant', line: 'What we know about order flow, as a person of light', state: 'live', needs: '', metrics: [], links: ['brain', 'dataroom'], href: 'renaissance/hubs/giant.html' };

export function build(reg, src, ev, nowMs, rd) {
  const now = nowMs || Date.now(), files = new Map();
  const file = (f, o) => { files.set(f, { file: f, label: f, at: null, maxH: 48, by: '', private: false, used: true, hubs: [], ...o }); };
  for (const s of list(src, 'sources')) { const f = path(s.path || s.id); if (f) file(f, { label: String(s.name || f), at: ms(s.at ?? s.asof), maxH: +s.maxH || 48, by: s.by || '' }); }
  for (const [f, j, n] of [['renaissance/intel/events.json', ev, 'Event history'], ['renaissance/intel/sources.json', src, 'Dates of every file']]) if (!files.has(f) && j && j.built) file(f, { label: n, at: ms(j.built), maxH: 48 });
  for (const o of (rd && rd.own) || []) file(o.id, { label: o.name, at: ms(o.at), maxH: 72, private: true, used: o.used });
  const cats = new Map(list(reg, 'categories').map((c) => [c.id, c]));
  const all = list(reg, 'hubs').filter((x) => x && x.id); if (all.some((x) => x.cat === 'market') && !all.some((x) => x.id === 'giant')) all.push(GIANT);
  const hubs = all.filter((x) => x.id !== 'observatory').map((x) => ({
    id: String(x.id), name: String(x.name || x.id), line: String(x.line || ''), needs: String(x.needs || ''), state: STATES[x.state] ? x.state : 'planned', area: areaOf(x.id, x.cat), href: x.href || '', goes: x.links || [], files: [], last: null,
  }));
  const hub = new Map(hubs.map((x) => [x.id, x]));
  for (const x of all) { const q = hub.get(String(x.id)); if (q) for (const k of [].concat((rd && rd.hubs[x.id]) || [], x.sources || [])) { const f = files.get(path(k)) || files.get(k); if (f && !q.files.includes(f)) { q.files.push(f); f.hubs.push(q); } } }
  for (const x of hubs) x.last = x.files.reduce((m, f) => (f.used && f.at && (m == null || f.at > m) ? f.at : m), null);
  // the event list holds the headlines; `days` holds the full count of every day. A day with work in an area but no headline still counts
  const from = arr(ev && ev.src), events = arr(ev && ev.events).map((e) => (Array.isArray(e) ? { t: e[1], kind: e[2], area: e[3], title: e[5], from: from[e[6]] || '', href: e[7] || '' } : { t: e.t ?? e.at, kind: e.kind, area: e.area, title: e.title, from: e.source || '', href: e.href || '' }))
    .map((e) => { const at = ms(e.t); return { at, raw: e.t, title: String(e.title || e.kind || ''), kind: String(e.kind || ''), area: eventArea(e.area, e.from, e.href), from: e.from }; }).filter((e) => e.at && (e.at <= now + 6e4 || dayOnly(e.at)) && !(typeof e.raw === 'string' && e.raw.slice(0, 10) > nyDay(now)) && e.kind !== 'upcoming').sort((a, b) => a.at - b.at);
  const by = new Map(), dayRow = (d) => { if (!by.has(d)) by.set(d, { day: d, n: 0, a: AREAS.map(() => 0) }); return by.get(d); };
  for (const e of events) { e.day = typeof e.raw === 'string' && e.raw.length === 10 ? e.raw : nyDay(e.at); dayRow(e.day).a[AIX[e.area]]++; }
  for (const r of by.values()) r.n = r.a.reduce((x, y) => x + y, 0);
  for (const [d, n, k] of arr(ev && ev.days)) { const r = dayRow(d), a = AREAS.map(() => 0); for (const [w, c] of Object.entries(k || {})) a[AIX[areaOf('', w)]] += c; for (let i = 0; i < a.length; i++) if (!a[i] && r.a[i]) { a[i] = r.a[i]; const o = AREAS[i].id === 'market' ? AIX.trading : AIX.olympus; a[o] = Math.max(0, a[o] - r.a[i]); } r.a = a; r.n = n; }
  const days = [...by.values()].sort((x, y) => (x.day < y.day ? -1 : 1));
  const ev2 = AREAS.map((a) => events.filter((e) => e.area === a.id));
  for (const r of days) r.a.forEach((c, i) => { if (c && !ev2[i].some((e) => e.day === r.day)) ev2[i].push({ at: Date.parse(r.day + 'T17:00:00Z') + 1, title: `${c} ${c === 1 ? 'change' : 'changes'} logged`, area: AREAS[i].id, day: r.day }); });
  ev2.forEach((l) => l.sort((a, b) => a.at - b.at));
  // a thread = the files two worlds both read
  const links = new Map(), add_ = (a, b, f) => { const k = [a, b].sort().join('|'); let l = links.get(k); if (!l) { l = { a: k.split('|')[0], b: k.split('|')[1], files: [] }; links.set(k, l); } if (!l.files.includes(f)) l.files.push(f); };
  for (const f of files.values()) { const as = [...new Set(f.hubs.map((x) => x.area))]; for (let i = 0; i < as.length; i++) for (let j = i + 1; j < as.length; j++) add_(as[i], as[j], f); }
  const L = [...links.values()].map((l) => ({ ...l, at: l.files.reduce((m, f) => Math.max(m, (f.used && f.at) || 0), 0), light: Math.max(0, ...l.files.map((f) => fileLight(f, now))) })).sort((x, y) => y.files.length - x.files.length || y.light - x.light);
  const areas = AREAS.map((a, i) => { const hs = hubs.filter((x) => x.area === a.id), c = cats.get(a.id === 'business' ? 'agency' : a.id), css = (c && /^#[0-9a-f]{6}$/i.test(c.c) && c.c) || a.css; return { ...a, css, c: lin(css), i, hubs: hs, live: hs.filter((x) => x.state === 'live').length, partial: hs.filter((x) => x.state === 'partial').length, last: Math.max(0, ...hs.map((x) => x.last || 0)), ev: ev2[i] }; });
  const st = (k) => all.filter((x) => x.state === k).length;
  const start = Date.parse((ev && /^\d{4}-\d{2}-\d{2}$/.test(ev.from) ? ev.from : days.length ? days[0].day : nyDay(now)) + 'T05:00:00Z');   // the record is complete from here on
  return { now, start, areas, hubs, hub, files: [...files.values()], links: L, events, days, n: { all: all.length, live: st('live'), partial: st('partial') }, demo: !!((reg && reg.demo) || (src && src.demo) || (ev && ev.demo)) };
}
const arr = (x) => (Array.isArray(x) ? x : []);
// a file is judged by its own rhythm (sources.json maxH): on time = full light, overdue = half, long overdue = a glimmer
export function fileLight(f, t) { if (!f.used) return 0.08; if (!f.at) return 0.3; const h = (t - f.at) / 36e5 - (dayOnly(f.at) ? 28 : 0); return h <= f.maxH ? 1 : h <= f.maxH * 3 ? 0.5 : 0.22; }
const endOf = (t) => Date.parse(nyDay(t) + 'T05:00:00Z') + DAY - 1;
export function upto(ev, t) { let a = 0, b = ev.length; while (a < b) { const m = (a + b) >> 1; if (ev[m].at <= t) a = m + 1; else b = m; } return a; }
export function light(age) { return age == null ? 0.12 : age < DAY * 1.01 ? 1 : age < DAY * 3 ? 0.78 : age < DAY * 10 ? 0.48 : age < DAY * 45 ? 0.26 : 0.16; }
// the light of a world at a moment: now = its newest file or event; then = its newest event before that moment (nothing yet = dark)
export function areaLight(m, a, t) {
  const live = t >= m.now - 6e4, n = upto(a.ev, live ? Infinity : endOf(t)), e = n ? a.ev[n - 1] : null;
  const last = live ? Math.max(a.last || 0, e ? e.at : 0) : e ? e.at : 0;
  if (live) { const on = a.hubs.filter((x) => x.state === 'live' || x.state === 'partial'); if (on.length) return { last: last || null, e, v: Math.max(0.06, on.reduce((s, x) => s + hubLight(m, x, t), 0) / on.length) }; }
  return { last: last || null, e, v: last ? light(Math.max(0, t - last)) : 0.03 };
}
export function hubLight(m, h, t) {
  if (h.state !== 'live' && h.state !== 'partial') return 0;
  if (t < m.now - 6e4) return Math.max(0.05, areaLight(m, m.areas[AIX[h.area]], t).v * 0.8);   // looking back: the record is kept per area, so its hubs share that light
  return h.files.length ? h.files.reduce((s, f) => s + fileLight(f, t), 0) / h.files.length : 0.3;
}
const gapDays = (t, at) => Math.round((Date.parse(nyDay(t)) - Date.parse(nyDay(at))) / DAY);
export function ago(t, at) {   // how long ago, never finer than what the stamp knows
  if (!at) return 'no date'; const m = (t - at) / 6e4, g = gapDays(t, at);
  if (dayOnly(at) || m >= 36 * 60) return g <= 0 ? 'today' : g === 1 ? 'yesterday' : g + ' days ago';
  return m < 1.5 ? 'just now' : m < 60 ? Math.round(m) + ' min ago' : Math.round(m / 60) + ' h ago';
}
export const before = (t, at) => { const g = gapDays(t, at); return g <= 0 ? 'that day' : g === 1 ? 'the day before' : g + ' days before'; };

// ------------------------------------------------------------------------------------------------------------------ shaders
const HEAD = '#version 300 es\nprecision highp float;precision highp int;\n';
const NOISE = `float h1(vec3 p){p=fract(p*.3183099+vec3(.71,.113,.419));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h1(i),h1(i+vec3(1,0,0)),f.x),mix(h1(i+vec3(0,1,0)),h1(i+vec3(1,1,0)),f.x),f.y),mix(mix(h1(i+vec3(0,0,1)),h1(i+vec3(1,0,1)),f.x),mix(h1(i+vec3(0,1,1)),h1(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*ns(p);p=p*2.03+vec3(1.7,9.2,3.1);a*=.5;}return s;}
`;
const VTRI = HEAD + 'out vec2 uv;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}';
const F_BG = HEAD + NOISE + `in vec2 uv;out vec4 o;uniform vec3 R,U,F;uniform vec2 tanv;uniform float off,ox,T;
void main(){vec2 q=uv*2.-1.;q-=vec2(ox,off);vec3 d=normalize(F+R*q.x*tanv.x+U*q.y*tanv.y);
float a=fbm(d*2.1+vec3(0.,T*.004,3.)),b=fbm(d*4.3+a*1.6+7.);float band=exp(-pow(dot(d,normalize(vec3(.62,.78,.12)))*2.3,2.));
float m=smoothstep(.42,.86,a*.62+b*.5)*(.25+band);vec3 c=vec3(.0062,.0026,.0125)*m+vec3(.0016,.0036,.0085)*smoothstep(.5,.9,b)*band;
c+=vec3(.0004,.0003,.0009);o=vec4(c,1.);}`;
const F_COPY = HEAD + 'in vec2 uv;out vec4 o;uniform sampler2D A;void main(){o=texture(A,uv);}';
// stars (far) and dust (a thin disc turning round the middle)
const V_PT = HEAD + `layout(location=0) in vec4 a;layout(location=1) in vec4 b;uniform mat4 VP;uniform float T,px,mode,off;uniform vec3 eye;out vec4 c;out float soft;
void main(){vec3 p;float s;if(mode<.5){p=eye+a.xyz*60.;s=b.x;float tw=.75+.25*sin(T*b.y+b.z*6.28);c=vec4(mix(vec3(.72,.66,1.),vec3(1.),b.w)*a.w*tw,1.);soft=0.;}
else{float w=.16/pow(a.x,1.35),an=a.y+T*w;vec3 q=vec3(cos(an)*a.x,a.z,sin(an)*a.x);float ct=cos(.92),st=sin(.92);q=vec3(q.x*ct-q.y*st,q.x*st+q.y*ct,q.z);
p=q;s=b.x;c=vec4(mix(vec3(.50,.26,1.),vec3(.86,.78,1.),b.w)*a.w,1.);soft=1.;}
vec4 g=VP*vec4(p,1.);gl_Position=g;float d=mode<.5?1.:g.w;if(mode>.5){s=s*14./max(d,.6);float n=clamp((s-2.2)*.5,0.,1.);c.rgb*=mix(1.,.10,n);c.rgb*=smoothstep(.4,2.4,d);}
gl_PointSize=clamp(s*px,1.,46.*px);}`;
const F_PT = HEAD + 'in vec4 c;in float soft;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);if(r>1.)discard;float k=exp(-r*3.2)*(1.-r);o=vec4(c.rgb*k,0.);}';
// threads and orbits: strips along a quadratic curve, a few px wide
const V_RB = HEAD + `layout(location=0) in vec4 p0;layout(location=1) in vec4 p1;layout(location=2) in vec4 p2;layout(location=3) in vec4 ca;layout(location=4) in vec4 cb;
uniform mat4 VP;uniform vec2 res;uniform float T,px;uniform vec4 LK[64];uniform float seg;out vec3 col;out float v,t0,sd,fl,cut;
vec3 cur(float t,out float env){vec3 a=mix(p0.xyz,p1.xyz,t),b=mix(p1.xyz,p2.xyz,t),c=mix(a,b,t),d=normalize(b-a+1e-5);vec3 n=normalize(cross(d,vec3(.31,.2,.93))),m=cross(d,n);env=pow(sin(3.14159*t),.8);
float an=p1.w*6.28+t*4.4*(mod(p1.w*7.,2.)<1.?1.:-1.)+T*.10;float w=p2.w*env*(.75+.25*sin(T*.23+p1.w*40.+t*5.));return c+(n*cos(an)+m*sin(an))*w;}
void main(){int s=gl_VertexID>>1;float side=float(gl_VertexID&1)*2.-1.;float t=float(s)/seg,e;vec4 k=LK[int(p0.w)];vec3 a=cur(t,e),b=cur(t+.012,e);vec4 A=VP*vec4(a,1.),B=VP*vec4(b,1.);
vec2 d=(B.xy/B.w-A.xy/A.w)*res;d=length(d)>1e-6?normalize(d):vec2(1,0);float w=ca.w*px*clamp(10./A.w,.6,1.7);w=max(w,1.15);A.xy+=vec2(-d.y,d.x)*side*w/res*A.w*2.;if(A.w<.3)A=vec4(2,2,2,1);
gl_Position=A;v=side;t0=t;sd=p1.w;fl=k.y;float mid=smoothstep(0.,.34,t)*smoothstep(1.,.66,t);col=mix(mix(ca.rgb,cb.rgb,step(.5,t)),vec3(.60,.50,1.),.30+.62*mid)*k.x;cut=smoothstep(.3,2.2,A.w);}`;
const F_RB = HEAD + `in vec3 col;in float v,t0,sd,fl,cut;out vec4 o;uniform float T;void main(){float g=exp(-v*v*3.4);float ends=smoothstep(0.,.10,t0)*smoothstep(1.,.90,t0);
float x=fract(t0*.62-T*(.040+.026*fract(sd*13.))-sd*3.7);float head=smoothstep(.972,.997,x)*smoothstep(1.,.998,x);float tail=pow(x,20.)*.62;float p=(head*1.5+tail)*fl*step(.42,fract(sd*17.));
o=vec4(col*g*cut*ends*(.22*(.25+.95*pow(fract(sd*29.),2.))+p*1.7)+vec3(.9,.85,1.)*head*p*g*ends*cut*length(col)*.42,0.);}`;
// orbits
const V_RG = HEAD + `layout(location=0) in vec4 a;layout(location=1) in vec4 b;layout(location=2) in vec4 c;layout(location=3) in vec4 col;uniform mat4 VP;uniform vec2 res;uniform float px,seg;uniform vec4 LK[64];out vec4 k;out float v;
void main(){int s=gl_VertexID>>1;float side=float(gl_VertexID&1)*2.-1.,t=float(s)/seg*6.28319;vec3 p=a.xyz+b.xyz*cos(t)+c.xyz*sin(t),q=a.xyz+b.xyz*cos(t+.03)+c.xyz*sin(t+.03);vec4 A=VP*vec4(p,1.),B=VP*vec4(q,1.);
vec2 d=(B.xy/B.w-A.xy/A.w)*res;d=length(d)>1e-6?normalize(d):vec2(1,0);float w=max(.75*px,1.3);A.xy+=vec2(-d.y,d.x)*side*w/res*A.w*2.;v=side;float f=LK[int(a.w)].w;k=vec4(mix(col.rgb,vec3(.60,.52,1.),.5)*f*(.45+.55*pow(.5+.5*cos(t-1.1),2.))*smoothstep(.4,2.,A.w),0.);if(A.w<.3)A=vec4(2,2,2,1);gl_Position=A;}`;
const F_RG = HEAD + 'in vec4 k;in float v;out vec4 o;void main(){o=vec4(k.rgb*exp(-v*v*3.),0.);}';
// worlds: a dark polished sphere lit by the middle
const V_BD = HEAD + `layout(location=0) in vec4 a;layout(location=1) in vec4 b;layout(location=2) in vec4 c;uniform mat4 VP;uniform vec3 R,U;out vec2 q;flat out vec3 C;flat out vec4 I,A;void main(){q=vec2(float(gl_VertexID&1),float(gl_VertexID>>1))*2.-1.;q*=2.;C=a.xyz;A=b;I=c;gl_Position=VP*vec4(a.xyz+(R*q.x+U*q.y)*a.w,1.);}`;
const F_BD = HEAD + NOISE + `in vec2 q;flat in vec3 C;flat in vec4 I,A;out vec4 o;uniform vec3 R,U,eye;uniform float T;
void main(){float r=length(q),aa=fwidth(r)*1.2;vec3 V=normalize(eye-C),L=normalize(-C);vec3 ac=A.rgb;float st=I.x,seed=A.w;ac=mix(ac,vec3(.58,.48,.98)*(.35+.9*dot(ac,vec3(.3,.5,.2))),.42);
float sideL=dot(normalize(R*q.x+U*q.y+V*.25),L)*.5+.5;float glow=(exp(-(max(r,1.)-1.)*7.5)*.34+exp(-(max(r,1.)-1.)*2.6)*.06)*(.10+st)*(.12+pow(sideL,1.6)*1.25)*smoothstep(2.,1.3,r);
vec3 outc=ac*glow;float in_=1.-smoothstep(1.-aa,1.+aa*.2,r);vec3 col=vec3(0.);if(in_>0.){float z=sqrt(max(0.,1.-r*r));vec3 n=normalize(R*q.x+U*q.y+V*z);
float s=T*.035+seed;vec3 m=vec3(n.x*cos(s)-n.z*sin(s),n.y,n.x*sin(s)+n.z*cos(s));float w=fbm(m*vec3(2.2,4.2,2.2)+seed*7.);float f=fbm(m*vec3(3.,9.,3.)+w*2.4+seed);float g2=ns(m*34.+seed);float fine=fbm(m*vec3(13.,24.,13.)+w*3.);f=f+(fine-.47)*.34;
vec3 nn=normalize(n+(vec3(f,w,fine)-.5)*.36);float d=dot(nn,L),lit=smoothstep(-.16,1.,d);lit=pow(lit,1.55);vec3 key=mix(vec3(.80,.72,1.),ac,.42);
vec3 alb=mix(vec3(.030,.026,.042),mix(vec3(.34),ac,.60)*.62,smoothstep(.30,.78,f))*(.80+.36*g2);col=alb*key*lit*2.7*(.35+.65*st);
vec3 H=normalize(L+V);float sp=max(dot(nn,H),0.);col+=key*(pow(sp,90.)*1.5+pow(sp,14.)*.13)*(.3+.7*st)*smoothstep(-.1,.3,d);
float fr=pow(1.-z,3.2);col+=ac*fr*(.05+st*1.15)*(.10+1.35*pow(smoothstep(-.55,.9,dot(n,L)),1.5));
float dark=smoothstep(.12,-.30,dot(n,L));vec3 cp=m*15.;vec3 ci=floor(cp);float hh=h1(ci+seed);vec3 cf=fract(cp)-.5-(vec3(h1(ci+3.1),h1(ci+5.7),h1(ci+9.2))-.5)*.5;
float pt=exp(-dot(cf,cf)*34.)*step(1.-I.y*.46,hh)*smoothstep(.36,.62,w+.10*hh);col+=mix(ac,vec3(1.),.45)*pt*dark*z*2.4*(.15+st)*(.75+.25*sin(T*.7+hh*50.));
col+=ac*I.z*(.22+fr*1.4);}
o=vec4(mix(outc*(1.+I.z*1.6),col,in_),in_);}`;
// Olympus: the eclipse. The strength of the corona is the whole system's light
const V_CO = HEAD + 'uniform mat4 VP;uniform vec3 R,U;uniform float S;out vec2 q;void main(){q=(vec2(float(gl_VertexID&1),float(gl_VertexID>>1))*2.-1.)*S;gl_Position=VP*vec4(R*q.x+U*q.y,1.);}';
const F_CO = HEAD + NOISE + `in vec2 q;out vec4 o;uniform float T,st,yaw,fl,S;uniform vec3 lk;void main(){float r=length(q);float aa=fwidth(r)*1.1;float a=atan(q.y,q.x);vec2 u=q/max(r,1e-4);float x=max(r-1.,0.);
float in_=1.-smoothstep(1.-aa,1.+aa*.3,r);vec3 c=vec3(0.);
if(x<S-1.){float w=fbm(vec3(u*1.9,T*.018)+vec3(yaw*.3,0.,x*.22));float tw=w*1.1+x*.10;vec2 e=vec2(u.x*cos(tw)-u.y*sin(tw),u.x*sin(tw)+u.y*cos(tw));
float s1=fbm(vec3(e*5.,x*.30-T*.022+yaw*.2)),s2=ns(vec3(e*21.,x*.55-T*.05)),s3=ns(vec3(e*58.,x*.9+4.));
float pet=.30+1.05*pow(smoothstep(.22,.80,fbm(vec3(e*1.55+3.,T*.012+2.))),1.4);float ray=pow(smoothstep(.22,.92,s1),1.7)*(.40+.95*s2*(.55+.75*s3));
float fall=exp(-x*1.9/pet)*.92+.30*pet/(1.+x*x*7.);float edge=smoothstep(S-1.,(S-1.)*.35,x);
c+=mix(vec3(.88,.80,1.),mix(vec3(.56,.26,1.),vec3(.26,.16,.95),smoothstep(.4,1.8,x)),smoothstep(0.,.42,x))*ray*fall*1.85*edge;
c+=vec3(.30,.10,.90)*exp(-x*2.1)*.055*edge;c+=vec3(.92,.80,1.)*exp(-x*46.)*(.55+1.1*w);
float pr=pow(smoothstep(.56,.80,fbm(vec3(u*3.6,T*.02+4.))),1.4)*(.4+.9*ns(vec3(u*30.,x*9.-T*.12)));c+=vec3(.98,.34,.92)*pr*exp(-x*13.)*1.9;}
c*=(.16+.90*st)*(1.+fl*.6);float da=dot(u,normalize(vec2(.62,.78)));float dia=exp(-(1.-da)*420.);c+=vec3(1.,.95,1.)*dia*exp(-x*17.)*6.*(.15+st);
vec3 b=vec3(.0004,.0003,.0008);float z=sqrt(max(0.,1.-r*r));b+=vec3(.36,.18,.95)*pow(1.-z,6.)*.16*(.3+st);b+=vec3(.95,.86,1.)*exp(-abs(r-1.)*70.)*.35*(.2+st);
o=vec4(mix(c,b,in_),in_);}`;
// hubs: a light when it has data, a hollow ring when it waits
const V_HB = HEAD + `layout(location=0) in vec4 a;layout(location=1) in vec4 b;layout(location=2) in vec4 k;uniform mat4 VP;uniform float px;out vec4 c;out vec3 K;void main(){vec4 g=VP*vec4(a.xyz,1.);gl_Position=g;float s=k.x*clamp(15./max(g.w,.5),.9,2.3);gl_PointSize=clamp(s*px*17.,9.*px,230.*px);c=b;K=vec3(k.y,k.z,0.);c.rgb*=smoothstep(.5,1.6,g.w);}`;
const F_HB = HEAD + `in vec4 c;in vec3 K;out vec4 o;float sg(vec2 p,vec2 a,vec2 b){vec2 e=b-a;return length(p-a-e*clamp(dot(p-a,e)/dot(e,e),0.,1.));}void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q);if(r>1.)discard;float w=fwidth(r);vec3 col;float al=0.;
if(K.x<.5){float core=1.-smoothstep(.13-w,.13+w,r);col=mix(c.rgb,vec3(1.),.55)*core*(.55+1.6*c.a)+c.rgb*(exp(-r*r*20.)*.70+exp(-r*5.5)*.16*(1.-r))*c.a*1.25;al=core*.9;}
else if(K.x>1.5){vec2 p=vec2(abs(q.x),-q.y);float d=length((p-vec2(0.,.60))*vec2(1.18,1.))-.070;d=min(d,sg(p,vec2(0.,.52),vec2(0.,.44))-.030);
float ty=clamp((p.y+.02)/.44,0.,1.);d=min(d,max(p.x-mix(.078,.150,ty*ty),max(p.y-.43+p.x*.32,-p.y-.03)));
d=min(d,sg(p,vec2(.135,.36),vec2(.215,.14))-.032);d=min(d,sg(p,vec2(.215,.14),vec2(.315,.20))-.022);d=min(d,sg(p,vec2(.050,.0),vec2(.098,-.30))-mix(.052,.036,clamp(-p.y/.3,0.,1.)));d=min(d,sg(p,vec2(.098,-.30),vec2(.125,-.62))-.027);
float fill=smoothstep(w,-w,d),k=max(w*1.1,.007);float nv=exp(-p.x/k)*step(-.02,p.y)*step(p.y,.6);nv+=.75*exp(-min(sg(p,vec2(0.,.38),vec2(.135,.36)),min(sg(p,vec2(.135,.36),vec2(.215,.14)),sg(p,vec2(.215,.14),vec2(.315,.20))))/k);nv+=.75*exp(-min(sg(p,vec2(0.,.0),vec2(.098,-.30)),sg(p,vec2(.098,-.30),vec2(.125,-.62)))/k);
float rb=abs(fract((p.y+p.x*.5)*20.)-.5)/20.;nv+=.38*exp(-(.025-rb)/k)*step(.16,p.y)*step(p.y,.36)*step(p.x,.115)*smoothstep(.02,.008,w);
col=vec3(.030,.014,.085)*fill+vec3(.52,.34,1.)*fill*exp(d*26.)*.34+vec3(.84,.78,1.)*(exp(-abs(d)/k)*.55+min(nv,1.)*fill*.62)+vec3(.40,.20,1.)*exp(-max(d,0.)*13.)*.13*(1.-r)*(1.-fill);col+=vec3(1.,.96,1.)*(exp(-dot(p-vec2(0.,.33),p-vec2(0.,.33))*900.)+.6*exp(-dot(p-vec2(0.,.62),p-vec2(0.,.62))*700.))*1.2;col*=.55+c.a;al=fill*.85;}
else{float ring=smoothstep(w*2.2,0.,abs(r-.20));col=mix(c.rgb,vec3(.62,.60,.72),.55)*ring*(.40+c.a*.4);al=(1.-smoothstep(.20,.20+w,r))*.6;}
float sel=smoothstep(w*2.4,0.,abs(r-.40-.02*K.y))*K.y;col+=vec3(.95,.9,1.)*sel*.9;o=vec4(col,al);}`;
const F_DN = HEAD + 'in vec2 uv;out vec4 o;uniform sampler2D A;uniform vec2 tx;uniform float first;vec3 g(vec2 d){return texture(A,uv+d*tx).rgb;}void main(){vec3 c=g(vec2(0))*.125+(g(vec2(-1,-1))+g(vec2(1,-1))+g(vec2(-1,1))+g(vec2(1,1)))*.125+(g(vec2(-2,-2))+g(vec2(2,-2))+g(vec2(-2,2))+g(vec2(2,2)))*.03125+(g(vec2(0,-2))+g(vec2(0,2))+g(vec2(2,0))+g(vec2(-2,0)))*.0625;if(first>.5){float m=max(c.r,max(c.g,c.b));c*=smoothstep(.10,1.15,m);c=min(c,vec3(5.));}o=vec4(c,1.);}';
const F_UP = HEAD + 'in vec2 uv;out vec4 o;uniform sampler2D A;uniform vec2 tx;uniform float k;void main(){vec3 c=texture(A,uv).rgb*4.;c+=(texture(A,uv+vec2(tx.x,0)).rgb+texture(A,uv-vec2(tx.x,0)).rgb+texture(A,uv+vec2(0,tx.y)).rgb+texture(A,uv-vec2(0,tx.y)).rgb)*2.;c+=texture(A,uv+tx).rgb+texture(A,uv-tx).rgb+texture(A,uv+vec2(tx.x,-tx.y)).rgb+texture(A,uv+vec2(-tx.x,tx.y)).rgb;o=vec4(c/16.*k,1.);}';
const F_FX = HEAD + `in vec2 uv;out vec4 o;uniform sampler2D A,B;uniform float T,past;uniform vec2 res;float hs(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec2 q=uv-.5;vec2 ab=q*dot(q,q)*.0035;vec3 c=vec3(texture(A,uv+ab).r,texture(A,uv).g,texture(A,uv-ab).b);c+=texture(B,uv).rgb*.40;c*=1.-smoothstep(.32,.95,length(q*vec2(.86,1.)))*.55;
float l=dot(c,vec3(.3,.5,.2));c=mix(c,vec3(l)*vec3(.80,.86,1.10),past*.42);c=max(c-.0012,0.);c=1.-exp(-c*1.22);c=pow(c,vec3(.4545));c=mix(c,c*c*(3.-2.*c),.50);
float n=hs(gl_FragCoord.xy+fract(T)*61.)+hs(gl_FragCoord.xy+17.+fract(T)*47.)-1.;c+=n*.0055;o=vec4(c,1.);}`;

// ------------------------------------------------------------------------------------------------------------------ small maths
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const nrm = (a) => mul(a, 1 / (len(a) || 1));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
function rng(s) { return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const TANF = Math.tan(21 * Math.PI / 180);

// ------------------------------------------------------------------------------------------------------------------ the sky (WebGL2)
class Sky {
  constructor(cv, lite) {
    const at = { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false };
    const P = window.OlyPerf; const gl = this.gl = P && P.gl ? P.gl(cv, at, 'webgl2') : cv.getContext('webgl2', at);
    if (!gl) throw new Error('no WebGL2');
    this.cv = cv; this.lite = lite;
    this.hdr = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float')); gl.getExtension('OES_texture_float_linear');
    const pr = (v, f) => this.prog(v, f);
    this.P = { bg: pr(VTRI, F_BG), copy: pr(VTRI, F_COPY), pt: pr(V_PT, F_PT), rb: pr(V_RB, F_RB), rg: pr(V_RG, F_RG), bd: pr(V_BD, F_BD), co: pr(V_CO, F_CO), hb: pr(V_HB, F_HB), dn: pr(VTRI, F_DN), up: pr(VTRI, F_UP), fx: pr(VTRI, F_FX) };
    this.none = gl.createVertexArray(); this.LK = new Float32Array(256);
    const R = rng(7), N = lite ? 420 : 900, st = [];
    for (let i = 0; i < N; i++) { const z = R() * 2 - 1, a = R() * 6.2832, s = Math.sqrt(1 - z * z), m = Math.pow(R(), 5); st.push(s * Math.cos(a), z, s * Math.sin(a), 0.10 + m * 0.9, 1.1 + m * 1.9, 0.3 + R() * 1.4, R(), R()); }
    this.stars = this.vao([[st, [4, 4], 0]], N);
    const D = lite ? 2600 : 8200, du = [];
    for (let i = 0; i < D; i++) { const u = R(), r = 1.5 + Math.pow(u, 1.5) * 6.4, arm = Math.floor(R() * 2) * Math.PI, sp = R() < 0.62 ? arm + Math.log(r) * 2.6 + (R() + R() - 1) * 0.75 : R() * 6.2832; const b = Math.pow(R(), 7); du.push(r, sp, (R() + R() - 1) * (0.02 + r * 0.030), (0.030 + b * 0.55) * Math.exp(-(r - 1.5) * 0.16), 0.9 + R() * 0.7 + b * 1.6, 0, 0, R()); }
    this.dust = this.vao([[du, [4, 4], 0]], D);
  }
  prog(v, f) {
    const gl = this.gl, p = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(h) + '\n' + s.slice(0, 90)); gl.attachShader(p, h); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0; i < n; i++) { const k = gl.getActiveUniform(p, i).name; u[k.replace('[0]', '')] = gl.getUniformLocation(p, k); }
    return { p, u };
  }
  vao(bufs, count) {   // [[data, sizes, divisor]] -> a vertex array; locations count up across the buffers
    const gl = this.gl, o = { a: gl.createVertexArray(), b: [], n: count }; gl.bindVertexArray(o.a); let loc = 0;
    for (const [d, sizes, div] of bufs) { const b = gl.createBuffer(); o.b.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); const st = sizes.reduce((x, y) => x + y, 0) * 4; let of = 0; for (const s of sizes) { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, s, gl.FLOAT, false, st, of); if (div) gl.vertexAttribDivisor(loc, div); of += s * 4; loc++; } }
    gl.bindVertexArray(null); return o;
  }
  put(o, d, n) { const gl = this.gl; gl.bindBuffer(gl.ARRAY_BUFFER, o.b[0]); gl.bufferData(gl.ARRAY_BUFFER, d instanceof Float32Array ? d : new Float32Array(d), gl.DYNAMIC_DRAW); o.n = n; }
  target(w, h, depth) {
    const gl = this.gl, t = { w, h, t: gl.createTexture(), f: gl.createFramebuffer() }; gl.bindTexture(gl.TEXTURE_2D, t.t);
    if (this.hdr) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t.t, 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE && this.hdr) { this.hdr = false; this.free(t); return this.target(w, h, depth); }
    return t;
  }
  free(t) { if (!t) return; this.gl.deleteTexture(t.t); this.gl.deleteFramebuffer(t.f); }
  size(w, h, dpr) {
    const W = Math.max(2, Math.round(w * dpr)), H = Math.max(2, Math.round(h * dpr)); this.px = dpr; if (this.W === W && this.H === H) return;
    this.W = W; this.H = H; this.cv.width = W; this.cv.height = H; this.free(this.sc); this.free(this.nb); (this.bl || []).forEach((t) => this.free(t));
    this.sc = this.target(W, H); this.nb = this.target(Math.ceil(W / 6), Math.ceil(H / 6)); this.bl = []; let a = W / 2, b = H / 2; for (let i = 0; i < 6 && Math.min(a, b) > 6; i++, a /= 2, b /= 2) this.bl.push(this.target(Math.ceil(a), Math.ceil(b)));
  }
  tri(p, t) { const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, t ? t.f : null); gl.viewport(0, 0, t ? t.w : this.W, t ? t.h : this.H); gl.useProgram(p.p); gl.bindVertexArray(this.none); }
  tex(u, t, i) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.uniform1i(u, i); }
  // s = {VP,R,U,F,eye,off,tan,T,past,core,flash,yaw}
  draw(s, m) {
    const gl = this.gl, P = this.P, px = this.px; if (gl.isContextLost()) return; gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
    let p = P.bg; this.tri(p, this.nb); gl.uniform3fv(p.u.R, s.R); gl.uniform3fv(p.u.U, s.U); gl.uniform3fv(p.u.F, s.F); gl.uniform2fv(p.u.tanv, s.tan); gl.uniform1f(p.u.off, s.off); gl.uniform1f(p.u.ox, s.ox); gl.uniform1f(p.u.T, s.T); gl.drawArrays(gl.TRIANGLES, 0, 3);
    p = P.copy; this.tri(p, this.sc); this.tex(p.u.A, this.nb, 0); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const use = (q) => { p = q; gl.useProgram(p.p); const u = p.u; gl.uniformMatrix4fv(u.VP, false, s.VP); if (u.px) gl.uniform1f(u.px, px); if (u.T) gl.uniform1f(u.T, s.T); if (u.R) gl.uniform3fv(u.R, s.R); if (u.U) gl.uniform3fv(u.U, s.U); if (u.eye) gl.uniform3fv(u.eye, s.eye); if (u.res) gl.uniform2f(u.res, this.W, this.H); if (u.LK) gl.uniform4fv(u.LK, this.LK); };
    const pts = (o, mode) => { use(P.pt); gl.uniform1f(p.u.mode, mode); gl.bindVertexArray(o.a); gl.drawArrays(gl.POINTS, 0, o.n); };
    pts(this.stars, 0); pts(this.dust, 1);
    const ribbons = (q, o, seg) => { if (!o || !o.n) return; use(q); gl.uniform1f(p.u.seg, seg); gl.bindVertexArray(o.a); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, (seg + 1) * 2, o.n); };
    ribbons(P.rb, m.linksV, 44);
    ribbons(P.rg, m.rings, 96);
    // worlds, hub lights and the eclipse from far to near
    for (const it of m.order) {
      if (it.k === 'core') { use(P.co); gl.uniform1f(p.u.st, s.core); gl.uniform1f(p.u.yaw, s.yaw); gl.uniform1f(p.u.fl, s.flash); gl.uniform1f(p.u.S, 3.5); gl.bindVertexArray(this.none); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
      else if (it.k === 'body') { use(P.bd); gl.bindVertexArray(m.one.a); this.put(m.one, it.d, 1); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, 1); }
      else if (it.n) { use(P.hb); gl.bindVertexArray(m.hv.a); gl.drawArrays(gl.POINTS, it.o, it.n); }
    }
    ribbons(P.rb, m.nearV, 44);
    gl.disable(gl.BLEND); const B = this.bl; p = P.dn;
    for (let i = 0; i < B.length; i++) { const src = i ? B[i - 1] : this.sc; this.tri(p, B[i]); this.tex(p.u.A, src, 0); gl.uniform2f(p.u.tx, 1 / src.w, 1 / src.h); gl.uniform1f(p.u.first, i ? 0 : 1); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); p = P.up;
    for (let i = B.length - 1; i > 0; i--) { this.tri(p, B[i - 1]); this.tex(p.u.A, B[i], 0); gl.uniform2f(p.u.tx, 1 / B[i].w, 1 / B[i].h); gl.uniform1f(p.u.k, 0.66); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.disable(gl.BLEND); p = P.fx; this.tri(p, null); this.tex(p.u.A, this.sc, 0); this.tex(p.u.B, B[0], 1); gl.uniform1f(p.u.T, s.T); gl.uniform1f(p.u.past, s.past); gl.uniform2f(p.u.res, this.W, this.H); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}

// ------------------------------------------------------------------------------------------------------------------ the page
if (typeof document !== 'undefined' && document.getElementById('ob')) start();

function start() {
  const $ = (id) => document.getElementById(id), root = $('ob'), Q = new URLSearchParams(location.search);
  const RM = matchMedia('(prefers-reduced-motion: reduce)'), OP = window.OlyPerf;
  const lite = () => !!(OP && OP.tier === 'lite'), still = () => RM.matches || (OP && OP.tier === 'off');
  const h = (tag, at, ...kids) => { const el = document.createElement(tag); for (const [k, v] of Object.entries(at || {})) { if (v == null || v === false) continue; if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v; else if (k === 'on') el.addEventListener('click', v); else el.setAttribute(k, v === true ? '' : v); } for (const k of kids.flat()) if (k) el.append(k); return el; };
  const hubHref = (x) => (x.href && '../' + x.href) || 'hub.html?id=' + encodeURIComponent(x.id);
  let M = null, sky = null, G = null, view = 'map', focus = null, pick = null, T = Infinity, playing = false, W = 0, H = 0, wide = false, clock = 0, dirty = true, past = 0, flash = 0;
  const cam = { yaw: -0.16, pitch: 0.06, d: 40, t: [0, 0, 0], off: 0, ox: 0 }, goal = { yaw: -0.16, pitch: 0.06, d: 17, t: [0, 0, 0], off: 0, ox: 0 }, vel = { yaw: 0, pitch: 0 };
  let res = 0, slow = 0, lastTouch = performance.now(), free = { x: 0, w: 1, h: 1 }, glow = AREAS.map(() => 0), spark = AREAS.map(() => 0);
  const S = window.OBS = { ready: false, err: '', get model() { return M; }, get focus() { return focus && focus.id; }, get view() { return view; }, get time() { return T; }, frames: 0, enter: (id) => go(id), at: (t) => setTime(t), freeze: false, draw: (t) => { if (t != null) clock = t; settle(); frame(0); }, cam, goal, settle };
  const now = () => (T === Infinity ? M.now : T);   // a moment in the past means that whole day

  async function get(f) { const r = await fetch('intel/' + f, { cache: 'no-cache' }); if (!r.ok) throw new Error(f + ' ' + r.status); return r.json(); }
  (async () => {
    const [a, b, c] = await Promise.allSettled([get('registry.json'), get('sources.json'), get('events.json')]);
    if (a.status !== 'fulfilled') { S.err = String(a.reason); document.body.classList.add('is-empty'); $('obEmpty').hidden = false; $('obSum').textContent = 'No map yet'; root.dataset.view = 'empty'; S.ready = true; return; }
    let rd = null; if (!a.value.demo) try { rd = await reads(a.value, (await import('./core.js?v=2')).default); } catch (e) { S.err = 'core: ' + String(e && e.message || e); }
    M = build(a.value, b.status === 'fulfilled' ? b.value : {}, c.status === 'fulfilled' ? c.value : {}, 0, rd);
    $('obDemo').hidden = !M.demo;
    listView(); strip(); labels();
    try { if (Q.get('gl') === '0') throw new Error('WebGL off'); sky = new Sky($('obGl'), lite()); } catch (e) { S.err = String(e && e.message || e); document.body.classList.add('no-gl'); }
    resize(); if (sky) scene();
    setView(!sky || (still() && Q.get('view') !== 'map') || Q.get('view') === 'list' ? 'list' : 'map');
    const hash = decodeURIComponent(location.hash.slice(1)); if (hash) go(hash, true);
    panel(); S.ready = true; document.body.classList.add('is-ready'); if (still() && sky) { settle(); }
    kick();
  })().catch((e) => { S.err = String(e && e.stack || e); console.error(e); });

  // ---------------------------------------------------------------------------------------------------- placing things
  const spot = (a) => (wide ? a.wide : a.p);
  function scene() {
    const N = M.areas; G = { rings: null, one: sky.vao([[new Array(12).fill(0), [4, 4, 4], 1]], 1), hv: sky.vao([[new Array(12).fill(0), [4, 4, 4], 0]], 0), order: [] };
    const rg = [], hs = []; G.pos = N.map(spot);
    N.forEach((a, i) => {
      const R = rng(100 + i * 17), core = i === 0, full = !core && a.hubs.length > 14, per = core ? 8 : full ? 9 : 5, more = core ? 0 : full ? 3 : 1;   // a world with many hubs: fuller rings, closer together, so it stays inside its own sky
      let n = 0; for (let left = a.hubs.length; left > 0 || !n; n++) left -= per + more * n; let k = 0; a.reach = a.r;
      for (let q = 0; q < n; q++) {
        const cnt = Math.min(per + more * q, a.hubs.length - k) || 0; if (cnt <= 0 && q) break;
        const rad = core ? 1.62 + q * 0.42 : a.r * (1.62 + q * (full ? 0.3 : 0.62)), az = (q % 2 ? -1 : 1) * (0.42 + R() * 0.25) + (core ? 0.25 : 0), tl = 0.50 + q * 0.18 + R() * 0.2;
        // an orbit seen at an angle: u runs along its long side, w towards the eye
        const u = nrm([Math.cos(az), Math.sin(az), 0.12]), up = nrm(cross([0, 0, 1], u)), w = nrm(add(mul(up, Math.sin(tl)), [0, 0, 1], Math.cos(tl)));
        const A = mul(u, rad), B = mul(w, rad); rg.push(...G.pos[i], i, ...A, 0, ...B, 0, ...a.c, 1); a.reach = Math.max(a.reach, rad);
        const last = k + cnt >= a.hubs.length - 0 || q === n - 1; const c2 = last ? a.hubs.length - k : cnt;
        for (let j = 0; j < c2; j++, k++) hs.push({ h: a.hubs[k], i, A, B, an: (j / c2) * 6.2832 + q * 1.1 + R() * 0.35, sp: (core ? 0.010 : 0.022) / (1 + q * 0.5) * (q % 2 ? -1 : 1) });
      }
    });
    G.rings = sky.vao([[rg, [4, 4, 4, 4], 1]], rg.length / 16); G.hubs = hs;
    const lk = []; const LR = rng(5);
    M.links.slice(0, 60).forEach((l, li) => {
      const i = AIX[l.a], j = AIX[l.b], P0 = G.pos[i], P2 = G.pos[j]; l.i = i; l.j = j; const dir = nrm(add(P2, P0, -1)), a0 = add(P0, dir, N[i].r * 0.96), a2 = add(P2, dir, -N[j].r * 0.96);
      let mid = mul(add(a0, a2), 0.5); const d = len(add(P2, P0, -1)); if (i && j) { const o = len(mid) < 0.3 ? nrm(cross(dir, [0, 0, 1])) : nrm(mid); mid = add(mid, o, clamp(2.7 - len(mid), 0.25, 2.0)); } else mid = add(mid, nrm(cross(dir, [0.2, 0.1, 1])), d * 0.16);
      l.mid = mid; const n = clamp(8 + l.files.length * 2, 10, sky.lite ? 10 : 18);
      for (let s = 0; s < n; s++) lk.push(...a0, li, ...mid, LR(), ...a2, (0.05 + 0.21 * Math.sqrt(LR())) * Math.min(1, d / 3.4), ...N[i].c, s % 6 === 0 ? 0.85 : 0.42, ...N[j].c, 0);
    });
    G.linksV = sky.vao([[lk, [4, 4, 4, 4, 4], 1]], lk.length / 20); G.nearV = sky.vao([[new Array(20).fill(0), [4, 4, 4, 4, 4], 1]], 0);
  }
  const hubPos = (x) => { const a = x.an + clock * x.sp, c = Math.cos(a), s = Math.sin(a), o = G.pos[x.i]; return [o[0] + x.A[0] * c + x.B[0] * s, o[1] + x.A[1] * c + x.B[1] * s, o[2] + x.A[2] * c + x.B[2] * s]; };

  // ---------------------------------------------------------------------------------------------------- the camera
  const homeD = () => Math.max((wide ? 3.45 : 5.62) / (free.h / H) / TANF, (wide ? 7.75 : 2.9) / (TANF * W / H));
  function fit() {   // where the eye wants to be, given the free part of the screen
    const top = free.top = $('obTop').offsetHeight, dock = free.dock = $('obDock').offsetHeight, side = wide && focus ? 400 : 0; goal.ox = -side / W; free.h = Math.max(120, H - top - dock); free.w = W - side;
    goal.off = ((dock - top) / H);
    if (goal.free) return;
    if (!focus) { goal.t = [0, wide ? -0.12 : -0.24, 0]; goal.d = homeD(); }
    else { const a = M.areas[focus.i]; goal.t = G ? G.pos[focus.i].slice() : a.p; const r = a.reach * (focus.i ? 1.16 : 1.12); goal.d = Math.max(r * 1.02 / (free.h / H) / TANF, (r + (focus.i ? 0.12 : 0.2)) / (TANF * free.w / H)); const q = pick && G && G.hubs.find((x) => x.h === pick); if (q) { goal.t = add(goal.t, add(hubPos(q), goal.t, -1), 0.5); goal.d *= 0.74; } }
  }
  function settle() { fit(); for (const k of ['yaw', 'pitch', 'd', 'off', 'ox']) cam[k] = goal[k]; cam.t = goal.t.slice(); vel.yaw = vel.pitch = 0; if (M) M.areas.forEach((a, i) => { glow[i] = areaLight(M, a, now()).v; }); past = T === Infinity ? 0 : 1; dirty = true; }
  function resize() {
    W = innerWidth; H = innerHeight; const w2 = W > H * 1.05; const re = w2 !== wide; wide = w2; root.dataset.wide = wide ? '1' : '0';
    if (sky) { const real = devicePixelRatio || 1, cap = Q.get('dpr') ? +Q.get('dpr') : Math.min(real, lite() ? 1.5 : W * H > 9e5 ? 1.5 : 2.25); res = res && !Q.get('dpr') ? Math.min(res, cap) : cap; sky.size(W, H, res); if (re && G) scene(); }
    if (M) { fit(); drawStrip(); } dirty = true; kick();
  }
  addEventListener('resize', resize); RM.addEventListener && RM.addEventListener('change', () => kick());

  // ---------------------------------------------------------------------------------------------------- one frame
  let raf = 0, prev = 0; const gaps = [];
  const running = () => sky && G && view === 'map' && !document.hidden && !S.freeze;
  function kick() { if (!raf && running()) { prev = 0; raf = requestAnimationFrame(loop); } }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else kick(); });
  function loop(t) {
    raf = 0; if (!running()) return; const idle = t - lastTouch > 25e3 && !playing, gap = prev ? t - prev : 16.7;
    if (still() && !dirty && !moving()) return;                              // reduced motion: a still picture, redrawn only when something changed
    raf = requestAnimationFrame(loop); if ((idle || lite()) && prev && gap < 30) return;   // resting: 30 a second is enough
    prev = t; if (gap < 400 && !idle) { gaps.push(gap); if (gaps.length > 70) { const a = gaps.slice().sort((x, y) => x - y)[35]; gaps.length = 0; if (a > 23 && res > 1.05 && !Q.get('dpr') && ++slow >= 2) { slow = 0; res = Math.max(1, res * 0.84); sky.size(W, H, res); } else if (a <= 23) slow = 0; } }
    frame(Math.min(0.05, gap / 1000));
  }
  const moving = () => still() ? playing || Math.abs(cam.d - goal.d) > 0.01 || Math.abs(cam.yaw - goal.yaw) > 0.001 || len(add(cam.t, goal.t, -1)) > 0.005 : true;
  function frame(dt) {
    if (!sky || !G || !M) return; S.frames++; dirty = false; const rm = still(); if (!rm) clock += dt;
    if (playing) step(dt);
    if (!drag.n && !rm) { goal.yaw += vel.yaw * dt; goal.pitch = clamp(goal.pitch + vel.pitch * dt, -1.1, 1.1); const f = Math.exp(-dt * 2.6); vel.yaw *= f; vel.pitch *= f; }
    const sway = rm ? 0 : Math.sin(clock * 0.11) * 0.085, k = rm ? 1 : 1 - Math.exp(-dt * (drag.n ? 18 : 3.4));
    for (const q of ['yaw', 'pitch', 'd', 'off', 'ox']) cam[q] += (goal[q] - cam[q]) * (q === 'yaw' || q === 'pitch' ? (rm ? 1 : 1 - Math.exp(-dt * 14)) : k); cam.t = add(cam.t, add(goal.t, cam.t, -1), k);
    const yaw = cam.yaw + sway, pit = cam.pitch + (rm ? 0 : Math.sin(clock * 0.083 + 1) * 0.03), cp = Math.cos(pit), bk = [Math.sin(yaw) * cp, Math.sin(pit), Math.cos(yaw) * cp];
    const F = mul(bk, -1), R = nrm(cross(F, [0, 1, 0])), U = cross(R, F), eye = add(cam.t, bk, cam.d), asp = W / H, fy = 1 / TANF, fx = fy / asp, n = 0.1, f = 200;
    const e = [-dot(R, eye), -dot(U, eye), -dot(F, eye)], A = (f + n) / (f - n), B = -2 * f * n / (f - n), o = cam.off, ox = cam.ox;
    const VP = new Float32Array([fx * R[0] + ox * F[0], fy * U[0] + o * F[0], A * F[0], F[0], fx * R[1] + ox * F[1], fy * U[1] + o * F[1], A * F[1], F[1], fx * R[2] + ox * F[2], fy * U[2] + o * F[2], A * F[2], F[2], fx * e[0] + ox * e[2], fy * e[1] + o * e[2], A * e[2] + B, e[2]]);
    const proj = (p) => { const w = dot(F, p) + e[2]; return [(((fx * (dot(R, p) + e[0])) / w + ox) * 0.5 + 0.5) * W, (0.5 - ((fy * (dot(U, p) + e[1])) / w + o) * 0.5) * H, w]; };
    G.proj = proj; const t = now(), live = T === Infinity, ez = rm ? 1 : 1 - Math.exp(-dt * 5);
    past += ((live ? 0 : 1) - past) * ez; flash *= Math.exp(-dt * 3); let sum = 0;
    M.areas.forEach((a, i) => { const L = areaLight(M, a, t); a.L = L; glow[i] += (L.v - glow[i]) * ez; spark[i] *= Math.exp(-dt * 2.2); sum += glow[i]; });
    // threads: how bright (shared files), whether light travels (the freshest shared file, or that day's events when looking back)
    sky.LK.fill(0); M.links.forEach((l, i) => {
      if (i > 59) return; const on = !focus || l.i === focus.i || l.j === focus.i, sel = focus && on, both = Math.sqrt(glow[l.i] * glow[l.j]);
      const fl = live ? l.light : Math.max(spark[l.i], spark[l.j]) + (both > 0.9 ? 0.5 : 0);
      sky.LK[i * 4] = (on ? 0.62 : 0.10) * (0.30 + 0.80 * both) * (sel ? 0.85 : 1) * (0.7 + Math.min(1, l.files.length / 6) * 0.6); sky.LK[i * 4 + 1] = fl > 0.45 ? fl * (on ? 0.8 : 0.2) : 0; sky.LK[i * 4 + 2] = 0;
    });
    M.areas.forEach((a, i) => { const foc = focus && focus.i === i; sky.LK[i * 4 + 3] = (foc ? 0.42 : focus ? 0.05 : 0.17) * (0.35 + glow[i] * 0.65); });
    // hub lights, split per world into the half behind it and the half in front
    const ord = [], hv = []; let off = 0; const per = M.areas.map(() => [[], []]);
    for (const x of G.hubs) { const p = hubPos(x); x.p = p; const w = dot(F, p) + e[2]; x.w = w; const c = dot(F, G.pos[x.i]) + e[2]; per[x.i][w > c ? 0 : 1].push(x); }
    M.areas.forEach((a, i) => {
      const w = dot(F, G.pos[i]) + e[2], foc = focus && focus.i === i;
      [0, 1].forEach((side) => { const q = per[i][side]; q.sort((x, y) => y.w - x.w); for (const x of q) { const v = hubLight(M, x.h, t), ring = v <= 0; hv.push(...x.p, 1, ...a.c, ring ? 0.35 : v * (focus && !foc ? 0.4 : 1), (foc ? 1.05 : i ? 0.80 : 0.95) * (x.h.id === 'giant' ? (pick === x.h ? 4.2 : 2.4) : 1), ring ? 1 : x.h.id === 'giant' ? 2 : 0, pick && pick.id === x.h.id && x.h.id !== 'giant' ? 1 : 0, 0); } ord.push({ k: 'h', w: w + (side ? -0.5 : 0.5) * a.reach, o: off, n: q.length }); off += q.length; });
      if (!i) ord.push({ k: 'core', w }); else if (w > 0.3) ord.push({ k: 'body', w, d: [...G.pos[i], a.r, ...a.c, i * 1.37, glow[i] * (focus && !foc ? 0.45 : 1), a.hubs.length ? (a.live + a.partial * 0.5) / a.hubs.length : 0, Math.min(1, spark[i]) * 0.5, 0] });
    });
    ord.sort((x, y) => y.w - x.w); G.order = ord; sky.put(G.hv, hv, off);
    sky.draw({ VP, R, U, F, eye, off: o, ox, tan: [TANF * asp, TANF], T: clock, past, core: clamp(sum / M.areas.length * 1.15, 0.05, 1.05), flash, yaw }, G);
    place(proj);
  }

  // ---------------------------------------------------------------------------------------------------- names on the sky
  const tags = [], hubTags = new Map();
  function labels() {
    const box = $('obLabels');
    M.areas.forEach((a, i) => { const sub = h('small', {}), b = h('button', { type: 'button', class: 'ob-tag', 'data-area': a.id, style: `--c:${a.css}`, on: () => go(a.id) }, h('b', { text: a.name }), sub); box.append(b); tags[i] = { b, sub, txt: '' }; });
    for (const x of M.hubs) { const a = M.areas[AIX[x.area]], b = h('button', { type: 'button', class: 'ob-hub st-' + x.state, style: `--c:${a.css}`, tabindex: '-1', text: x.name, on: () => choose(x) }); b.hidden = true; box.append(b); hubTags.set(x.id, { b, on: false, w: 0 }); }
  }
  function sub(a) {
    if (!a.hubs.length) return 'no hubs yet';
    const L = a.L || areaLight(M, a, now()), n = a.live + a.partial;
    if (T !== Infinity) return L.last ? before(now(), L.last) : 'not recorded yet';
    return `${n} of ${a.hubs.length} on` + (L.last && a.i ? ' · ' + ago(M.now, L.last) : '');
  }
  function place(proj) {
    const used = [], hit = (r) => used.some((u) => r[0] < u[2] && r[2] > u[0] && r[1] < u[3] && r[3] > u[1]), topY = free.top - 6, botY = H - free.dock;
    const at = M.areas.map((a, i) => { const p = proj(G.pos[i]); return { a, i, p, R: a.r * H / (2 * TANF * p[2]) }; });
    for (const q of at.slice().sort((x, y) => (y.i === 0) - (x.i === 0) || x.p[2] - y.p[2])) {   // the middle first, then near before far
      const { a, i, p, R } = q, g = tags[i], foc = focus && focus.i === i, s = sub(a); if (g.txt !== s) { g.txt = s; g.sub.textContent = s; g.wd = 0; } if (!g.wd) g.wd = g.b.offsetWidth;
      if (foc) { const k = R * (i ? 0.86 : 0.8); used.push([p[0] - k, p[1] - k, p[0] + k, p[1] + k]); }
      const wd = g.wd / 2, x = clamp(p[0], wd + 6, W - wd - 6), hid = at.some((o) => o.p[2] < p[2] - 0.2 && o.p[2] > 0.3 && Math.hypot(o.p[0] - p[0], o.p[1] - p[1]) < o.R * 0.92);   // behind another world: no name
      let y = null; if (p[2] > 0.5 && !foc && !hid && (!focus || (i && focus.i)) && p[0] > -10 && p[0] < W + 10) for (const Y of i ? [p[1] + R + 5, p[1] - R - 45] : [p[1] - 21]) { const b = [x - wd + 6, Y + 3, x + wd - 6, Y + 37]; if (Y > topY - 4 && Y + 38 < botY + 4 && !hit(b)) { y = Y; used.push(b); break; } }
      const o = y == null ? 0 : clamp(1.35 - (p[2] - cam.d) * 0.09, 0.5, 1) * (focus ? 0.6 : 1); if (y != null) { g.y = y - p[1]; } else y = p[1] + (g.y || R + 5);
      g.b.style.opacity = o; g.b.style.pointerEvents = o ? '' : 'none'; g.b.tabIndex = o ? 0 : -1; g.b.style.transform = `translate3d(${(x - wd).toFixed(1)}px,${y.toFixed(1)}px,0)`;
    }
    const near = G.hubs.filter((x) => focus && x.i === focus.i).sort((a, b) => (b.h === pick) - (a.h === pick) || rank(b.h) - rank(a.h) || a.w - b.w), keep = new Set();
    for (const x of near) {
      const g = hubTags.get(x.h.id), p = proj(x.p); if (!g.w) { g.b.hidden = false; g.w = g.b.offsetWidth; g.h = g.b.offsetHeight; }
      // try under, over, then beside the light; the first free place wins
      const ft = x.h.id === 'giant' ? clamp(15 / Math.max(p[2], 0.5), 0.9, 2.3) * 17 * 1.05 * (pick === x.h ? 4.2 : 2.4) * 0.33 - 8 : 5;
      let done = null; for (const [dx, dy] of [[-g.w / 2, ft], [-g.w / 2, -g.h - ft], [9, -g.h / 2], [-g.w - 9, -g.h / 2]]) { const X = clamp(p[0] + dx, 6, W - g.w - 6), Y = p[1] + dy, r = [X + 3, Y + 12, X + g.w - 3, Y + g.h - 12]; if (Y < topY - 8 || Y + g.h > botY + 10 || hit(r)) continue; done = [X, Y, r]; break; }
      if (!done || p[2] < 0.3) continue; used.push(done[2], ft > 5 ? [p[0] - ft * 0.55, p[1] - ft - 6, p[0] + ft * 0.55, p[1] + ft + 6] : [p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5]); keep.add(x.h.id); if (!g.on) { g.on = true; g.b.hidden = false; g.b.tabIndex = 0; } g.b.style.opacity = 1; g.b.style.pointerEvents = ''; g.b.classList.toggle('is-pick', x.h === pick); g.b.style.transform = `translate3d(${done[0].toFixed(1)}px,${done[1].toFixed(1)}px,0)`;
    }
    for (const [id, g] of hubTags) if (g.on && !keep.has(id)) { g.on = false; g.b.style.opacity = 0; g.b.style.pointerEvents = 'none'; g.b.tabIndex = -1; }
  }
  const rank = (x) => ({ live: 3, partial: 2, needs: 1, planned: 0 })[x.state];

  // ---------------------------------------------------------------------------------------------------- moving about
  function go(id, quiet) {
    if (!M) return; const x = M.hub.get(id), k = x ? AIX[x.area] : AIX[id]; goal.free = false; lastTouch = performance.now();
    if (id == null || k == null) { focus = null; pick = null; } else { focus = { id: AREAS[k].id, i: k }; pick = x || null; if (!wide) goal.pitch = 0.10; goal.yaw = Math.round((goal.yaw) / 6.2832) * 6.2832 - 0.1; }
    try { history.replaceState(null, '', focus ? '#' + (pick ? pick.id : focus.id) : location.pathname + location.search); } catch (e) { /* file: */ }
    panel(); if (view === 'list' && !quiet && focus) { const el = document.getElementById('la-' + focus.id); if (el) el.scrollIntoView({ behavior: still() ? 'auto' : 'smooth' }); }
    dirty = true; kick();
  }
  function choose(x) { pick = x; go(x.id); }
  const drag = { n: 0, p: new Map(), moved: 0 }, gl = $('obGl');
  const two = () => { const [a, b] = [...drag.p.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
  function pan(dx, dy) { const s = 2 * TANF * cam.d / H, y = cam.yaw, R = [Math.cos(y), 0, -Math.sin(y)]; goal.t = add(add(goal.t, R, -dx * s), [0, 1, 0], dy * s); goal.t = goal.t.map((v, i) => clamp(v, -(wide ? 9 : 6), wide ? 9 : 6)); }
  function zoom(k, x, y) { const d0 = goal.d; goal.free = true; goal.d = clamp(goal.d * k, 2.6, 42); const s = 2 * TANF * (d0 - goal.d) / H; const yw = cam.yaw, R = [Math.cos(yw), 0, -Math.sin(yw)]; goal.t = add(add(goal.t, R, (x - W / 2 - cam.ox * W / 2) * s), [0, 1, 0], -(y - H / 2 + cam.off * H / 2) * s); arrive(); }
  let arriveT = 0;
  function arrive() {   // flown close enough: the nearest world opens by itself; far enough out: the whole sky again
    clearTimeout(arriveT); arriveT = setTimeout(() => {
      if (!G) return; const y = cam.yaw, flat = (p) => { const q = add(p, goal.t, -1); return Math.hypot(q[0] * Math.cos(y) - q[2] * Math.sin(y), q[1]); }, home = homeD();
      if (goal.d > home * 1.04) { go(null); return; }
      if (goal.d < home * 0.62) { let b = null; M.areas.forEach((a, i) => { const q = flat(G.pos[i]) - (i ? 0 : 0.5); if (!b || q < b.q) b = { i, q }; }); if (b.q < 1.7 && (!focus || focus.i !== b.i)) { focus = { id: AREAS[b.i].id, i: b.i }; pick = null; panel(); } }
      else if (focus && goal.d > home * 0.8) { focus = null; pick = null; panel(); }
      dirty = true; kick();
    }, 160);
  }
  gl.addEventListener('pointerdown', (e) => { try { gl.setPointerCapture(e.pointerId); } catch (x) { /* synthetic */ } drag.p.set(e.pointerId, { x: e.clientX, y: e.clientY }); drag.n = drag.p.size; if (drag.n === 1) drag.moved = 0; else drag.two = two(); vel.yaw = vel.pitch = 0; lastTouch = performance.now(); document.body.classList.add('touched'); kick(); });
  gl.addEventListener('pointermove', (e) => {
    const q = drag.p.get(e.pointerId); if (!q) return; const dx = e.clientX - q.x, dy = e.clientY - q.y; q.x = e.clientX; q.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy); lastTouch = performance.now(); dirty = true;
    if (drag.n === 1) { if (drag.moved < 5) return; const k = 3.3 / Math.min(W, 700); goal.yaw -= dx * k; goal.pitch = clamp(goal.pitch + dy * k * 0.8, -1.1, 1.1); const el = Math.max(8, e.timeStamp - (drag.t || 0)); drag.t = e.timeStamp; vel.yaw = vel.yaw * 0.6 - dx * k / el * 400; vel.pitch = vel.pitch * 0.6 + dy * k * 0.8 / el * 400; }
    else if (drag.n === 2) { const t = two(), o = drag.two; if (o && o.d > 5) { goal.free = true; zoom(o.d / t.d, t.x, t.y); pan(t.x - o.x, t.y - o.y); } drag.two = t; }
    kick();
  });
  const up = (e) => { const had = drag.p.delete(e.pointerId); drag.n = drag.p.size; if (e.timeStamp - (drag.t || 0) > 90) vel.yaw = vel.pitch = 0; if (had && !drag.n && drag.moved < 8 && e.type === 'pointerup') tap(e.clientX, e.clientY); };
  gl.addEventListener('pointerup', up); gl.addEventListener('pointercancel', up);
  gl.addEventListener('wheel', (e) => { e.preventDefault(); lastTouch = performance.now(); zoom(Math.exp(clamp(e.deltaY, -120, 120) * 0.0016), e.clientX, e.clientY); dirty = true; kick(); }, { passive: false });
  function tap(x, y) {
    if (!G || !G.proj) return; let b = null;
    if (focus) for (const q of G.hubs) if (q.i === focus.i) { const p = G.proj(q.p), d = Math.hypot(p[0] - x, p[1] - y); if (d < 26 && (!b || d < b.d)) b = { d, h: q.h }; }
    if (b) return choose(b.h);
    M.areas.forEach((a, i) => { if (focus && focus.i === i) return; const p = G.proj(G.pos[i]), R = Math.max(30, a.r * H / (2 * TANF * p[2]) * 1.25), d = Math.hypot(p[0] - x, p[1] - y); if (p[2] > 0.5 && d < R && (!b || p[2] < b.w)) b = { w: p[2], a }; });
    if (b) go(b.a.id); else if (pick) { pick = null; go(focus.id); }
  }
  addEventListener('keydown', (e) => {
    if (view !== 'map' || /INPUT|TEXTAREA/.test(e.target.tagName)) return; const k = e.key; lastTouch = performance.now();
    if (k === 'Escape') go(pick ? focus.id : null); else if (e.target.id === 'obStrip') return; else if (k === 'ArrowLeft') goal.yaw -= 0.18; else if (k === 'ArrowRight') goal.yaw += 0.18; else if (k === '+' || k === '=') zoom(0.85, W / 2, H / 2); else if (k === '-') zoom(1.18, W / 2, H / 2); else return;
    dirty = true; kick();
  });

  // ---------------------------------------------------------------------------------------------------- the card under the sky
  const chip = (x) => h('button', { type: 'button', class: 'ob-chip st-' + x.state + (pick === x ? ' is-on' : ''), on: () => choose(x) }, h('i', { 'aria-hidden': 'true' }), x.name);
  const shares = (l, id) => { const o = l.a === id ? l.b : l.a, a = M.areas[AIX[o]]; return h('button', { type: 'button', class: 'ob-flow', style: `--c:${a.css}`, on: () => go(o) }, h('b', { text: a.name }), h('span', { text: `${l.files.length} shared ${l.files.length === 1 ? 'file' : 'files'}, ${l.at ? 'newest ' + ago(M.now, l.at) : 'no date'}` })); };
  function panel() {
    const el = $('obCard'), w = wide; el.replaceChildren(); el.hidden = !focus; root.dataset.focus = focus ? focus.id : ''; if (!M) return;
    $('obSum').textContent = `${M.n.live} live · ${M.n.partial} partly · ${M.n.all - M.n.live - M.n.partial} waiting`;
    if (focus) {
      const a = M.areas[focus.i]; el.style.setProperty('--c', a.css);
      const back = h('button', { type: 'button', class: 'ob-x', 'aria-label': pick ? 'Back to ' + a.name : 'Back to the whole system', on: () => go(pick ? a.id : null) }); back.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg>';
      if (pick) {
        const x = pick; el.append(h('div', { class: 'ob-head' }, h('div', {}, h('p', { class: 'ob-kick', text: a.name }), h('h2', { text: x.name })), h('span', { class: 'ob-state st-' + x.state, text: STATES[x.state] }), back));
        if (x.line) el.append(h('p', { class: 'ob-line', text: x.line }));
        if (x.needs && x.state !== 'live') el.append(h('p', { class: 'ob-needs', text: (/^needs/i.test(x.needs) ? '' : 'Still needs: ') + x.needs }));
        el.append(h('a', { class: 'ob-go', href: hubHref(x), text: x.state === 'live' || x.state === 'partial' ? 'Open ' + x.name.replace(/^The /, 'the ') : 'See what it will show' }));
        if (x.files.length) el.append(h('ul', { class: 'ob-src' }, x.files.slice(0, 4).map((f) => { const o = [...new Set(f.hubs.filter((q) => q !== x).map((q) => q.name))]; return h('li', {}, h('span', { text: f.label }), h('em', { class: fileLight(f, M.now) < 0.9 ? 'is-old' : '', text: f.private ? (f.used ? 'on this phone' : 'not used here yet') : f.at ? ago(M.now, f.at) + (fileLight(f, M.now) < 0.9 ? ', overdue' : '') : 'no date' }), o.length ? h('small', { text: 'also feeds ' + o.slice(0, 3).join(', ') + (o.length > 3 ? ` and ${o.length - 3} more` : '') }) : null); })));
        const goes = x.goes.map((id) => M.hub.get(id)).filter(Boolean); if (goes.length) el.append(h('p', { class: 'ob-last', text: 'Goes with' }), h('div', { class: 'ob-chips' }, goes.map((g) => { const c = chip(g); c.style.setProperty('--c', M.areas[AIX[g.area]].css); return c; })));
      } else {
        const L = areaLight(M, a, now()); el.append(h('div', { class: 'ob-head' }, h('div', {}, h('h2', { text: a.name }), h('p', { class: 'ob-line', text: a.line })), back));
        el.append(h('p', { class: 'ob-last' }, h('b', { text: `${a.live} live · ${a.partial} partly · ${a.hubs.length - a.live - a.partial} waiting` }), L.e ? h('span', { text: `${L.e.title} · ${T === Infinity ? ago(M.now, L.e.at) : before(now(), L.e.at)}` }) : h('span', { text: 'No recorded event yet' })));
        el.append(h('div', { class: 'ob-chips' }, a.hubs.slice().sort((x, y) => rank(y) - rank(x)).map(chip)));
        const ls = M.links.filter((l) => l.a === a.id || l.b === a.id); if (ls.length) el.append(h('div', { class: 'ob-flows' }, ls.slice(0, w ? 8 : 4).map((l) => shares(l, a.id))));
      }
    }
    if (G) fit(); dirty = true; kick();
  }

  // ---------------------------------------------------------------------------------------------------- time
  let t0 = 0;
  function strip() {
    const el = $('obStrip'); if (!M.events.length) { $('obTime').hidden = true; $('obWhen').textContent = 'No recorded history yet'; return; }
    t0 = M.start;
    el.setAttribute('aria-valuemin', '0'); el.setAttribute('aria-valuemax', '1000');
    const to = (x) => { const r = el.getBoundingClientRect(), k = clamp((x - r.left) / r.width, 0, 1); playing = false; setTime(k > 0.985 ? Infinity : t0 + (M.now - t0) * k); };
    let on = false; el.addEventListener('pointerdown', (e) => { on = true; try { el.setPointerCapture(e.pointerId); } catch (x) { /* synthetic */ } to(e.clientX); }); el.addEventListener('pointermove', (e) => { if (on) to(e.clientX); }); const end = () => { on = false; }; el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
    el.addEventListener('keydown', (e) => { const s = (M.now - t0) / 60, k = { ArrowLeft: -s, ArrowRight: s, PageDown: -s * 6, PageUp: s * 6 }[e.key]; if (k) { e.preventDefault(); playing = false; const t = now() + k; setTime(t >= M.now ? Infinity : Math.max(t0, t)); } else if (e.key === 'End') setTime(Infinity); else if (e.key === 'Home') setTime(t0); });
    $('obPlay').addEventListener('click', () => { lastTouch = performance.now(); if (playing) { playing = false; setTime(T); } else { if (T === Infinity || now() > M.now - (M.now - t0) * 0.02) setTime(t0); playing = true; $('obPlay').classList.add('is-on'); $('obPlay').setAttribute('aria-label', 'Pause the replay'); if (view === 'list') playList(); kick(); } });
    $('obNow').addEventListener('click', () => { playing = false; setTime(Infinity); });
    drawStrip(); when();
  }
  function playList() { let p = performance.now(); const id = setInterval(() => { const q = performance.now(); if (!playing || view !== 'list') return clearInterval(id); step(Math.min(0.2, (q - p) / 1000)); p = q; }, 60); }
  function step(dt) { const t = now() + (M.now - t0) * dt / 40; if (t >= M.now) { playing = false; setTime(Infinity); } else setTime(t); }
  function setTime(t) {
    if (!M) return; const a = now(); T = t === Infinity || t >= M.now ? Infinity : Math.max(t0 || 0, t); const b = now();
    if (b > a && b - a < (M.now - t0) * 0.2) { let n = 0; for (let i = upto(M.events, a), e = upto(M.events, b); i < e && n < 400; i++, n++) { const k = AIX[M.events[i].area]; spark[k] = Math.min(1.2, spark[k] + 0.30); flash = Math.min(1, flash + 0.03); } }
    if (!playing) { $('obPlay').classList.remove('is-on'); $('obPlay').setAttribute('aria-label', 'Replay the history'); }
    when(); drawHead(); if (focus && !playing) panel(); dirty = true; kick();
  }
  const fD = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' });
  function when() {
    const live = T === Infinity, t = now(), n = upto(M.events, live ? Infinity : endOf(t)), e = n ? M.events[n - 1] : null, dd = nyDay(t), row = M.days.find((r) => r.day === dd), day = row ? row.n : 0;
    $('obWhen').textContent = live ? 'Now' : fD.format(t); $('obNow').hidden = live; root.dataset.past = live ? '0' : '1';
    $('obWhat').textContent = e ? (live ? 'Last: ' : day ? day + (day === 1 ? ' event: ' : ' events: ') : 'Quiet. Before: ') + e.title : 'Nothing recorded yet'; $('obWhat').style.setProperty('--c', e ? M.areas[AIX[e.area]].css : '#888');
    const s = $('obStrip'); s.setAttribute('aria-valuenow', String(Math.round((t - t0) / (M.now - t0) * 1000))); s.setAttribute('aria-valuetext', live ? 'Now' : fD.format(t));
  }
  function drawStrip() {
    const cv = $('obBars'); if (!M || !M.events.length || !cv.clientWidth) return; const w = cv.clientWidth, H0 = cv.clientHeight, r = Math.min(3, devicePixelRatio || 1); cv.width = w * r; cv.height = H0 * r; const c = cv.getContext('2d'); c.scale(r, r);
    const D0 = Date.parse(nyDay(t0) + 'T05:00:00Z'), nd = Math.max(1, (M.now - t0) / DAY), bw = w / nd, mx = Math.sqrt(Math.max(...M.days.map((r) => r.n), 1)), g = bw > 3 ? 1 : 0;
    c.fillStyle = 'rgba(150,140,175,.34)'; c.fillRect(0, H0 - 1, w, 1);
    for (const r of M.days) { if (r.day < nyDay(t0)) continue; const x = (Date.parse(r.day + 'T05:00:00Z') - D0) / DAY * bw, hh = Math.max(2, Math.sqrt(r.n) / mx * (H0 - 3)), tot = r.a.reduce((p, q) => p + q, 0) || 1; let y = H0 - 1; r.a.forEach((n, k) => { if (!n) return; const q = hh * n / tot; c.fillStyle = M.areas[k].css; c.fillRect(x, y - q, Math.max(1.5, Math.min(bw - g, w - x)), q + 0.3); y -= q; }); }
    drawHead();
  }
  function drawHead() { const k = M.events.length ? (now() - t0) / (M.now - t0) : 1; $('obHead').style.left = (k * 100).toFixed(2) + '%'; $('obBars').style.setProperty('--k', (k * 100).toFixed(2) + '%'); }

  // ---------------------------------------------------------------------------------------------------- the list: the same facts, to read
  function listView() {
    const el = $('obList'); el.replaceChildren();
    const key = [['on', 'Bright: the files behind it came in on time'], ['dim', 'Dim: files are overdue, the longer the dimmer'], ['ring', 'Hollow ring: waiting for a connection, no data'], ['line', 'A thread: two areas read the same file. Light moves on it while a shared file is on time']];
    el.append(h('details', { class: 'ol-key' }, h('summary', { text: 'How to read the light' }), h('ul', {}, key.map(([k, t]) => h('li', { class: 'k-' + k }, h('i', { 'aria-hidden': 'true' }), t)), h('li', { class: 'k-no' }, h('i', { 'aria-hidden': 'true' }), 'Stars and dust are scenery and mean nothing'))));
    for (const a of M.areas) {
      const L = areaLight(M, a, M.now), ls = M.links.filter((l) => l.a === a.id || l.b === a.id);
      el.append(h('section', { class: 'ol-area', id: 'la-' + a.id, style: `--c:${a.css}` }, h('header', {}, h('h2', { text: a.name }), h('p', { text: `${a.live} live, ${a.partial} partly, ${a.hubs.length - a.live - a.partial} waiting${L.last ? ' · newest ' + ago(M.now, L.last) : ''}` })),
        h('ul', { class: 'ol-hubs' }, a.hubs.slice().sort((x, y) => rank(y) - rank(x)).map((x) => h('li', {}, h('a', { href: hubHref(x), class: 'st-' + x.state }, h('i', { 'aria-hidden': 'true', style: `--l:${hubLight(M, x, M.now)}` }), h('span', {}, h('b', { text: x.name }), h('small', { text: x.state !== 'live' && x.needs ? (/^needs/i.test(x.needs) ? '' : 'Needs ') + x.needs : x.line })), h('em', { text: x.state === 'live' || x.state === 'partial' ? (x.last ? ago(M.now, x.last) : STATES[x.state]) : STATES[x.state] }))))),
        ls.length ? h('p', { class: 'ol-flow', text: 'Shares files with ' + ls.map((l) => `${AREAS[AIX[l.a === a.id ? l.b : l.a]].name} (${l.files.length})`).join(', ') }) : null));
    }
  }
  function setView(v) {
    view = v; root.dataset.view = v; const b = $('obView'); b.textContent = v === 'map' ? 'List' : 'Map'; b.setAttribute('aria-label', v === 'map' ? 'Show as a list' : 'Show the map'); b.hidden = !sky; $('obList').hidden = v !== 'list'; document.documentElement.classList.toggle('ob-dark', v === 'map');
    if (v === 'map') { resize(); if (still()) settle(); } dirty = true; kick();
  }
  $('obView').addEventListener('click', () => { playing = false; setView(view === 'map' ? 'list' : 'map'); });
  gl.addEventListener('webglcontextlost', (e) => { e.preventDefault(); cancelAnimationFrame(raf); raf = 0; });
  gl.addEventListener('webglcontextrestored', () => { try { sky = new Sky(gl, lite()); sky.W = 0; resize(); scene(); dirty = true; kick(); } catch (e) { S.err = String(e); sky = null; setView('list'); } });
}
