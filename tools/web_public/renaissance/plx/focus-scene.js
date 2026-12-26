/* FOCUS ring (w26 p-focus): loose dust gathers into a ring of light, evenly, as the session's real seconds pass. A break lets it go again.
 * Driven only by set({ f, secs, phase, paused }); WebGL points + one glow pass, a plain 2D arc where WebGL is not allowed.
 * Nothing is drawn inside the ring, where the clock stands. Reduced motion (OlyPerf 'off'): a still picture, redrawn as time passes. */
import { grains } from './focus-core.js?v=1';
const VS = `attribute vec4 a;uniform vec2 u_s;uniform float u_f,u_secs,u_t,u_R,u_d,u_e,u_b;varying float v_a;varying vec3 v_c;
void main(){float age=(u_f-a.x)*u_secs;float k=smoothstep(-1.8,0.,age);k=k*k*(3.-2.*k);
float w=a.w*6.2832;float th=a.x*6.2832;
float lt=th+.55*sin(u_t*(.05+.07*a.w)+w)+.2*sin(u_t*.11+w*3.);float lr=u_R*(1.075+.36*a.z*a.z+.035*sin(u_t*.23+w*2.));
float sr=u_R*(1.+.034*a.y*(1.+.12*sin(u_t*.5+w)))+u_R*.03*u_e*sin(w+u_t);
float ang=mix(lt,th,k)-1.5708,r=mix(lr,sr,k);
vec2 p=vec2(cos(ang),sin(ang))*r;gl_Position=vec4(p.x/u_s.x*2.,-p.y/u_s.y*2.,0.,1.);
float hot=k*exp(-max(age,0.)/(u_secs*.018+3.))*(1.-u_b);
gl_PointSize=u_d*mix(1.4+2.2*a.w*a.w*a.w,1.5+1.7*a.w*a.w+2.4*hot,k);
v_c=mix(vec3(.36,.55,.78),mix(vec3(.45,.74,1.),vec3(.95,.985,1.),clamp(hot+u_e*.55+a.w*a.w*.35,0.,1.)),k);
v_a=mix(.52*(1.-.6*a.z)+.16*sin(u_t*.6+w),.62+.38*hot,k);}`;
const FS = `precision mediump float;varying float v_a;varying vec3 v_c;void main(){float d=length(gl_PointCoord-.5)*2.;float m=smoothstep(1.,.25,d);gl_FragColor=vec4(v_c*v_a*m,v_a*m);}`;
const GV = `attribute vec2 a;varying vec2 v;void main(){v=a;gl_Position=vec4(a,0.,1.);}`;
const GF = `precision highp float;varying vec2 v;uniform vec2 u_s;uniform float u_R,u_f,u_e,u_b,u_p;
void main(){vec2 p=v*u_s*.5;p.y=-p.y;float r=length(p),d=(r-u_R)/u_R;float th=atan(p.x,-p.y)/6.2832;th=th<0.?th+1.:th;
vec2 h=vec2(sin(u_f*6.2832),-cos(u_f*6.2832))*u_R;float hd=length(p-h)/u_R;float sd=length(p-vec2(0.,-u_R))/u_R;
float e=(th<=u_f||u_f>=.9995)?abs(d):min(hd,sd);float lit=step(.0005,u_f);
float outer=exp(-e*e*(d>0.?55.:420.))*lit;float line=exp(-e*e*2600.)*lit;float track=exp(-d*d*2600.);float head=exp(-hd*hd*160.)*(1.-u_b)*step(.0005,u_f)*step(u_f,.9995)*(1.-.6*u_p)*smoothstep(-.12,.0,d);
vec3 c=vec3(.10,.30,.56)*outer*(.55+.9*u_e)+vec3(.34,.62,.92)*line*(.34+.4*u_e)+vec3(.42,.68,1.)*head*.75+vec3(.09,.15,.23)*track*.5;
float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)/255.;gl_FragColor=vec4(c+n*step(.004,c.b),1.);}`;

export function scene(cv) {
  const P = window.OlyPerf, S = { f: 0, secs: 1500, phase: 'work', paused: false }, still = () => (P ? P.tier === 'off' : matchMedia('(prefers-reduced-motion: reduce)').matches);
  let gl = null, c2 = null, pr = null, pg = null, bufA = null, bufQ = null, n = 0, W = 0, H = 0, D = 1, R = 0, f = null, e = 0, bloom = 0, t = 12, stop = null, dead = false, slowAt = performance.now();
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || 'shader'); return s; };
  const prog = (v, fr) => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, v)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fr)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link'); const u = {}; for (let i = 0, k = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < k; i++) { const x = gl.getActiveUniform(p, i).name; u[x] = gl.getUniformLocation(p, x); } return { p, u, a: gl.getAttribLocation(p, 'a') }; };
  function fill() {
    const per = Math.max(1, Math.ceil(3400 / S.secs)); n = Math.min(6000, Math.round(S.secs * per));
    if (gl) { gl.bindBuffer(gl.ARRAY_BUFFER, bufA); gl.bufferData(gl.ARRAY_BUFFER, grains(n, 7), gl.STATIC_DRAW); }
  }
  function init() {
    pr = prog(VS, FS); pg = prog(GV, GF); bufA = gl.createBuffer(); bufQ = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, bufQ); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); fill();
  }
  try { const at = { alpha: false, antialias: false, powerPreference: 'low-power' }; gl = P && P.gl ? P.gl(cv, at) : cv.getContext('webgl', at); if (gl) init(); } catch (x) { console.warn('Focus ring: plain drawing', x); gl = null; }
  if (!gl) { c2 = cv.getContext('2d'); if (!c2) { const k = cv.cloneNode(); cv.replaceWith(k); cv = k; c2 = cv.getContext('2d'); } }
  cv.addEventListener('webglcontextlost', (ev) => ev.preventDefault());
  cv.addEventListener('webglcontextrestored', () => { if (dead) return; try { init(); draw(); } catch (x) { /* the clock still stands */ } });
  function size() {
    const b = cv.getBoundingClientRect(); if (!b.width) return; D = Math.min(P ? P.dpr() : 2, window.devicePixelRatio || 1) || 1;
    W = Math.round(b.width * D); H = Math.round(b.height * D); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; } R = Math.min(W, H) * .5 / 1.5;
  }
  const smooth = (x) => x * x * (3 - 2 * x);
  function draw() {
    if (dead || !W) return; const F = f == null ? S.f : f, B = Math.sin(Math.PI * smooth(Math.min(1, bloom)));
    if (!gl) {
      c2.fillStyle = '#000'; c2.fillRect(0, 0, W, H); c2.lineWidth = R * .05; c2.strokeStyle = '#1A2735'; c2.beginPath(); c2.arc(W / 2, H / 2, R, 0, 7); c2.stroke();
      c2.strokeStyle = '#8EC1EC'; c2.beginPath(); c2.arc(W / 2, H / 2, R, -Math.PI / 2, -Math.PI / 2 + F * 2 * Math.PI); c2.stroke(); return;
    }
    gl.viewport(0, 0, W, H); gl.disable(gl.BLEND);
    gl.useProgram(pg.p); gl.bindBuffer(gl.ARRAY_BUFFER, bufQ); gl.enableVertexAttribArray(pg.a); gl.vertexAttribPointer(pg.a, 2, gl.FLOAT, false, 0, 0);
    const b = S.phase === 'break' ? 1 : 0; gl.uniform2f(pg.u.u_s, W, H); gl.uniform1f(pg.u.u_R, R); gl.uniform1f(pg.u.u_f, F); gl.uniform1f(pg.u.u_e, B); gl.uniform1f(pg.u.u_b, b); gl.uniform1f(pg.u.u_p, S.paused ? 1 : 0); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    gl.useProgram(pr.p); gl.bindBuffer(gl.ARRAY_BUFFER, bufA); gl.enableVertexAttribArray(pr.a); gl.vertexAttribPointer(pr.a, 4, gl.FLOAT, false, 0, 0);
    gl.uniform2f(pr.u.u_s, W, H); gl.uniform1f(pr.u.u_f, F >= 1 ? 1.01 : F); gl.uniform1f(pr.u.u_secs, S.secs); gl.uniform1f(pr.u.u_t, t); gl.uniform1f(pr.u.u_R, R); gl.uniform1f(pr.u.u_d, D); gl.uniform1f(pr.u.u_e, B); gl.uniform1f(pr.u.u_b, b); gl.drawArrays(gl.POINTS, 0, n);
  }
  let skip = 0;
  function frame(now, dt) {
    if (dead) return false; const s = Math.min(.1, (dt || 16) / 1000);
    if (now - slowAt > 30000 && (skip = 1 - skip)) return true;   // nobody touched it for 30 s: half the frames, half the battery
    t += s * (S.paused ? .25 : 1) * (now - slowAt > 30000 ? 2 : 1);
    if (f == null) f = S.f; const go = S.f - f; f = Math.abs(go) < 1e-5 ? S.f : f + go * Math.min(1, s * (Math.abs(go) > .02 ? 2.2 : 5));
    if (e && bloom < 1) bloom = Math.min(1, bloom + s / 2.2); draw(); return true;
  }
  function run() {
    if (stop) { stop(); stop = null; }
    if (still()) { f = S.f; draw(); return; }
    if (P && P.raf) { const s = P.raf(frame, { el: cv }); stop = typeof s === 'function' ? s : null; } else { let id = 0, l = 0; const g = (x) => { if (frame(x, l ? x - l : 16) !== false) { l = x; id = requestAnimationFrame(g); } }; id = requestAnimationFrame(g); stop = () => cancelAnimationFrame(id); }
  }
  const ro = new ResizeObserver(() => { size(); draw(); }); ro.observe(cv); size(); run();
  const off = P && P.on ? P.on(run) : null;
  return {
    set(o) { const was = S.secs, ph = S.phase; Object.assign(S, o); if (S.secs !== was) fill(); if (S.phase !== ph) { e = 0; bloom = 0; } if (still()) { f = S.f; draw(); } },
    touch() { slowAt = performance.now(); },
    finish() { if (!e) { e = 1; bloom = still() ? 1 : 0; } },
    jump() { f = S.f; draw(); },
    end() { dead = true; ro.disconnect(); if (stop) stop(); if (typeof off === 'function') off(); if (gl) { const x = gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); } },
  };
}
