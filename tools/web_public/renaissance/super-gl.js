/* THE MACHINE HALL (owner 2026-12-25 "a very distinct look like a super computer I can talk to"): the 3D behind renaissance/super.html.
 * Two walls of server racks run to the end of the hall; between them hangs the core, a cube of 2,744 lights that is JARVIS' mind:
 *   idle       the cube turns slowly, the racks blink
 *   listening  it closes into a sphere and breathes with his words
 *   thinking   its layers turn against each other and packets of light run from the racks along the floor into it
 *   speaking   rings of light run through it with every word
 * window.HALL = { set(state), word(), kick(), boot(t 0..1), fps() }. WebGL2, no library, own bloom. No WebGL: the page keeps its still colours.
 * The picture gets smaller by itself when the computer is slow, and stops when the tab is hidden. */
(function () {
  'use strict';
  var cv = document.getElementById('hall'), gl = cv && cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' });
  var H = window.HALL = { ok: !!gl, set: function (s) { want = s; }, word: function () { beat = Math.min(1.4, beat + .55); }, kick: function () { flash = 1; }, lift: function (v) { liftTo = v; }, boot: function (v) { bootTo = v; if (v === 0) boot = 0; }, fps: function () { return Math.round(1000 / (ms || 16)); }, scale: function () { return q; }, rest: function (f) { cap = f || 0; } };
  var cap = 0, base = 0; H.flow = function (v) { base = v || 0; };   // rest(24) = the wall runs all day: 24 pictures a second are enough
  var want = 'idle', lift = 0, liftTo = 0, beat = 0, flash = 0, boot = 0, bootTo = 1, ms = 16, q = 1;
  if (!gl) { document.documentElement.classList.add('no-hall'); return; }
  var calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* no word */ }
  var hdr = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
  function prog(v, f) {
    var p = gl.createProgram(); [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(function (x) { var s = gl.createShader(x[0]); gl.shaderSource(s, '#version 300 es\nprecision highp float;precision highp int;\n' + x[1]); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + x[1].slice(0, 80)); gl.attachShader(p, s); });
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    var u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (var i = 0; i < n; i++) { var a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p: p, u: u };
  }
  var HASH = 'float h1(float n){return fract(sin(n)*43758.5453);}float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}\nconst vec3 ICE=vec3(.42,.80,1.);const vec3 VIO=vec3(.52,.30,1.);\n';
  /* ---- the racks: one cube, many times */
  var RACK_V = HASH + 'layout(location=0) in vec3 a;layout(location=1) in vec3 n;uniform mat4 vp;uniform float mir;out vec3 w;out vec3 l;out vec3 nn;flat out float id;\n'
    + 'void main(){int i=gl_InstanceID;int side=i%2;int k=i/2;int row=k%18;int tier=k/18;id=float(i);float x=(side==0?-1.:1.)*(3.55+float(tier)*2.3);float z=3.2-float(row)*2.05;vec3 s=vec3(.78,2.35+float(tier)*.55,.92);vec3 p=a*s;p+=vec3(x,s.y,z);l=a;w=p;nn=n;p.y*=mir;gl_Position=vp*vec4(p,1.);}';
  var RACK_F = HASH + 'in vec3 w;in vec3 l;in vec3 nn;flat in float id;uniform vec3 eye;uniform float t,en,boot,mir,flash;out vec4 o;\n'
    + 'void main(){float d=length(w-eye);float on=smoothstep(0.,1.,(boot*1.35-(3.2-w.z)/34.)*9.);vec3 c=vec3(.0022,.0034,.0066);\n'
    + ' bool aisle=abs(nn.x)>.5;bool front=nn.z>.5;vec2 uv=aisle?vec2(l.z,l.y):vec2(l.x,l.y);uv=uv*.5+.5;\n'
    + ' if(aisle||front){float rows=34.;float cols=aisle?14.:12.;float r=floor(uv.y*rows);vec2 f=vec2(fract(uv.x*cols),fract(uv.y*rows));float cx=floor(uv.x*cols);\n'
    + '  float aa=fwidth(uv.y*rows);float gap=smoothstep(.10,.16,f.y)*smoothstep(.98,.92,f.y);c+=vec3(.0045,.0070,.0125)*gap*(.6+.4*h2(vec2(r,id)));\n'
    + '  float kind=h2(vec2(r*1.7,id*3.1));float led=0.;vec3 lc=ICE;\n'
    + '  if(kind>.42){float hs=h2(vec2(cx+r*17.,id));float sp=1.2+5.*hs+en*9.;float bl=step(.45,fract(hs*7.+t*sp*.22+h1(r+id)*3.));float dot_=smoothstep(.34+aa,.22,length((f-.5)*vec2(1.05,1.)));led=dot_*bl*step(.38,hs);lc=mix(ICE,VIO,step(.80,h2(vec2(cx,r+id*2.))));lc=mix(lc,vec3(1.),step(.93,hs)*.8);}\n'
    + '  else if(kind>.30){float bar=smoothstep(.30,.36,f.y)*smoothstep(.70,.64,f.y);float fill=.25+.6*(.5+.5*sin(t*(.6+kind*3.)+id+r));led=bar*step(uv.x,fill)*step(.05,uv.x)*.55;lc=mix(ICE,VIO,uv.x);}\n'
    + '  float far=exp(-max(0.,fwidth(uv.y*rows)-.55)*3.);led=mix(.07*step(.42,kind),led,far);led*=mix(.16,1.,smoothstep(3.2,9.5,d));\n'
    + '  float wave=exp(-pow(fract(-w.z*.045-t*.55)-.5,2.)*60.)*en;c+=lc*led*(1.05+wave*4.2+flash*1.3)*on;\n'
    + '  float edge=smoothstep(.965,.985,abs(uv.x*2.-1.));c+=mix(ICE,VIO,.35)*edge*(.05+.50*wave)*on*smoothstep(2.5,8.,d);}\n'
    + ' vec3 core=vec3(0.,2.9,-11.);vec3 L=core-w;float at=1./(1.+dot(L,L)*.10);c+=mix(ICE,VIO,.4)*max(0.,dot(normalize(L),nn))*at*.16*(1.+en*1.6+flash*2.)*on;\n'
    + ' c=mix(vec3(.004,.007,.016)+vec3(.010,.022,.045)*on*smoothstep(10.,34.,d),c,exp(-d*.045));if(mir<0.)c*=exp(-w.y*.55)*.62;o=vec4(c,1.);}';
  /* ---- the floor: black glass, light channels running to the core */
  var FL_V = 'layout(location=0) in vec2 a;uniform mat4 vp;uniform float y;out vec3 w;void main(){w=vec3(a.x*9.,y,a.y*22.-16.);gl_Position=vp*vec4(w,1.);}';
  var FL_F = HASH + 'in vec3 w;uniform vec3 eye;uniform float t,en,boot,flash;out vec4 o;\n'
    + 'float ln(float x,float k){float f=fwidth(x);return smoothstep(k+f,k,abs(x))*min(1.,k/f*1.4+.12);}\n'
    + 'void main(){float d=length(w-eye);float on=smoothstep(0.,1.,(boot*1.35-(3.2-w.z)/34.)*9.);vec3 c=vec3(0.);float z=w.z;\n'
    + ' for(int i=0;i<5;i++){float x=float(i)-2.;float g=ln(w.x-x*.62,.010);float pk=0.;for(int j=0;j<2;j++){float h=h1(float(i)*7.3+float(j)*3.1);float p=fract(h+t*(.05+.05*h+en*.22));float pz=6.-p*17.;pk+=exp(-pow((z-pz)*(z>pz?1.1:4.),2.))*step(-11.,z);}c+=mix(ICE,VIO,float(i%2)*.7)*g*(.10+pk*(1.6+en*5.)+flash*.8);}\n'
    + ' float jz=ln(fract(z*.4878-.05)-.5,.006);c+=ICE*jz*.05*step(abs(w.x),2.75);float rail=ln(abs(w.x)-2.72,.016);c+=mix(ICE,VIO,.3)*rail*(.45+en*.7);\n'
    + ' vec2 q=vec2(w.x,w.z+11.);float r=length(q);c+=mix(ICE,VIO,.45)*exp(-r*r*.10)*(.10+.16*en+.3*flash);c+=ICE*(ln(r-2.1,.014)+.6*ln(r-2.45,.008))*(.6+en);\n'
    + ' c*=on*exp(-d*.052);float fr=.60+.30*exp(-d*.08);o=vec4(c,fr);}';
  /* ---- the ceiling lights */
  var CE_V = 'layout(location=0) in vec2 a;uniform mat4 vp;uniform float mir;flat out float id;out vec2 u;out vec3 w;void main(){id=float(gl_InstanceID);u=a;float z=2.6-id*2.05;vec3 p=vec3(a.x*1.35,5.55,z+a.y*.05);w=p;p.y*=mir;gl_Position=vp*vec4(p,1.);}';
  var CE_F = HASH + 'flat in float id;in vec2 u;in vec3 w;uniform vec3 eye;uniform float t,en,boot,mir;out vec4 o;void main(){float on=smoothstep(0.,1.,(boot*1.35-(3.2-w.z)/34.)*9.);float run=exp(-pow(fract(id*.055+t*.35)-.5,2.)*50.)*en;vec3 c=mix(vec3(.75,.9,1.),VIO,.25)*(.34+run*2.4)*smoothstep(1.,.86,abs(u.x))*on*exp(-length(w-eye)*.05);o=vec4(c*(mir<0.?.35:1.),1.);}';
  /* ---- the core: 14 x 14 x 14 lights, cube <-> sphere <-> turning layers */
  var CO_V = HASH + 'uniform mat4 vp;uniform vec3 eye;uniform float t,sph,tw,sp,bt,boot,px,en,flash,mir;out float br;out float mixv;\n'
    + 'mat2 R(float a){float s=sin(a),c=cos(a);return mat2(c,-s,s,c);}\n'
    + 'void main(){int i=gl_VertexID;vec3 g=vec3(float(i%14),float((i/14)%14),float(i/196))/13.*2.-1.;float shell=max(abs(g.x),max(abs(g.y),abs(g.z)));vec3 s=normalize(g+vec3(1e-4))*shell*1.18;vec3 p=mix(g,s,sph);\n'
    + ' float la=floor((g.y*.5+.5)*13.+.5);float k=mod(la,2.)*2.-1.;p.xz=R(tw*k*(.6+la*.09)+t*.22)*p.xz;float lb=floor((g.x*.5+.5)*6.+.5);p.yz=R(tw*.35*sin(lb*2.1+t*.7))*p.yz;p.xy=R(.42)*p.xy;p.yz=R(.36+sin(t*.17)*.08)*p.yz;\n'
    + ' float rr=length(g);float wav=sin(rr*9.-t*(5.+en*6.));p*=1.+.05*sin(t*1.1)+bt*.10*wav+sp*.05*wav;float born=smoothstep(0.,1.,(boot*2.6-1.45-h1(float(i))*.5)*2.6);p*=mix(3.2,1.,born);\n'
    + ' vec3 w=vec3(0.,2.95+sin(t*.6)*.05,-11.)+p*1.95;float d=length(w-eye);w.y*=mir;gl_Position=vp*vec4(w,1.);float tk=h1(float(i)*1.7);float edge=step(.95,shell);float twk=.5+.5*sin(t*(1.+tk*4.)+tk*40.);\n'
    + ' float ring=exp(-pow(rr-fract(t*.55)*2.1,2.)*60.)*(sp*1.8+bt*1.2+en*1.2);float e2=step(1.9,step(.99,abs(g.x))+step(.99,abs(g.y))+step(.99,abs(g.z)));\n'
    + ' br=(.55+.75*edge*twk+2.6*e2*(1.-sph*.7)+ring*.55+flash*.25+bt*.18)*mix(1.,.62,sph)*born*(mir<0.?.30:1.);mixv=clamp(.5+.5*sin(rr*3.+t*.4+tk),0.,1.);gl_PointSize=clamp(px*(.040+.030*e2+.014*ring)/d,1.4,30.);if(i==2744){vec3 c0=vec3(0.,2.95,-11.);c0.y*=mir;gl_Position=vp*vec4(c0,1.);br=(.115+.10*en+.05*sp+.06*bt+.10*flash)*smoothstep(.5,1.,boot)*(mir<0.?.25:1.);mixv=.35;gl_PointSize=min(px*4.6/length(c0-eye),1000.);}}';
  var CO_F = HASH + 'in float br;in float mixv;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float r=dot(p,p);if(r>1.)discard;float k=exp(-r*3.2);vec3 c=mix(ICE,VIO,mixv*.75);c=mix(c,vec3(1.),smoothstep(.70,1.,k)*.30);o=vec4(c*k*br*1.5,1.);}';
  /* ---- packets: from the racks to the core while it thinks */
  var PK_V = HASH + 'uniform mat4 vp;uniform vec3 eye;uniform float t,en,px,flash;out float br;out float mixv;void main(){float i=float(gl_VertexID);float a=h1(i),b=h1(i*1.31+2.),c=h1(i*2.17+5.);float sd=a<.5?-1.:1.;vec3 s=vec3(sd*2.75,.4+b*4.,2.-c*24.);float p=fract(b*7.+t*(.16+.24*a)*(1.+en));vec3 m=vec3(sd*1.6,.12+b*.5,s.z*.45-5.);vec3 e=vec3(0.,2.95,-11.)+(vec3(h1(i+9.),h1(i+3.),h1(i+7.))-.5)*1.8;float q=p*p*(3.-2.*p);vec3 w=mix(mix(s,m,q),mix(m,e,q),q);float d=length(w-eye);gl_Position=vp*vec4(w,1.);br=en*(.25+1.6*smoothstep(0.,.15,p)*smoothstep(1.,.8,p))+flash*.3;mixv=c;gl_PointSize=clamp(px*.020/d,1.,14.);}';
  /* ---- light: bloom, tone, a breath of grain so the black never bands */
  var FS_V = 'layout(location=0) in vec2 a;out vec2 u;void main(){u=a*.5+.5;gl_Position=vec4(a,0.,1.);}';
  var DN_F = 'in vec2 u;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;void main(){vec3 c=vec3(0.);c+=texture(s,u).rgb*4.;c+=texture(s,u+px*vec2(-1.,-1.)).rgb;c+=texture(s,u+px*vec2(1.,-1.)).rgb;c+=texture(s,u+px*vec2(-1.,1.)).rgb;c+=texture(s,u+px*vec2(1.,1.)).rgb;c/=8.;if(first>.5){float l=max(c.r,max(c.g,c.b));c*=smoothstep(.28,1.1,l);}o=vec4(min(c,vec3(12.)),1.);}';
  var UP_F = 'in vec2 u;uniform sampler2D s;uniform vec2 px;out vec4 o;void main(){vec3 c=texture(s,u+px*vec2(-2.,0.)).rgb+texture(s,u+px*vec2(2.,0.)).rgb+texture(s,u+px*vec2(0.,2.)).rgb+texture(s,u+px*vec2(0.,-2.)).rgb;c+=2.*(texture(s,u+px*vec2(-1.,1.)).rgb+texture(s,u+px*vec2(1.,1.)).rgb+texture(s,u+px*vec2(-1.,-1.)).rgb+texture(s,u+px*vec2(1.,-1.)).rgb);o=vec4(c/12.,1.);}';
  var FI_F = 'in vec2 u;uniform sampler2D s,b;uniform float t,asp;out vec4 o;float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}void main(){vec3 c=texture(s,u).rgb+texture(b,u).rgb*.42;c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);vec2 v=(u-vec2(.5,.56))*vec2(min(asp,1.6),1.15);c*=1.-smoothstep(.36,1.02,length(v))*.86;c=pow(max(c,0.),vec3(1./2.1));c+=(h(gl_FragCoord.xy+fract(t)*61.)-.5)/160.;o=vec4(c,1.);}';
  var P; try { P = { rack: prog(RACK_V, RACK_F), fl: prog(FL_V, FL_F), ce: prog(CE_V, CE_F), co: prog(CO_V, CO_F), pk: prog(PK_V, CO_F), dn: prog(FS_V, DN_F), up: prog(FS_V, UP_F), fi: prog(FS_V, FI_F) }; } catch (e) { H.ok = false; H.error = String(e && e.message); document.documentElement.classList.add('no-hall'); return; }
  function vao(data, parts) { var v = gl.createVertexArray(); gl.bindVertexArray(v); var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW); var st = parts.reduce(function (x, y) { return x + y; }, 0) * 4, o = 0; parts.forEach(function (n, i) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, st, o); o += n * 4; }); gl.bindVertexArray(null); return v; }
  var cube = []; [[0, 1, 2], [1, 2, 0], [2, 0, 1]].forEach(function (ax) { [-1, 1].forEach(function (s) { [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]].forEach(function (q2) { var p = [0, 0, 0], n = [0, 0, 0]; p[ax[0]] = s; p[ax[1]] = q2[0]; p[ax[2]] = q2[1]; n[ax[0]] = s; cube.push.apply(cube, p.concat(n)); }); }); });
  var vCube = vao(cube, [3, 3]), vQuad = vao([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], [2]), vNone = gl.createVertexArray();
  /* targets */
  var W = 0, HH = 0, T = null, msaa = null;
  function tex(w, h) { var x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); if (hdr) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k[0], k[1]); }); var f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); return { x: x, f: f, w: w, h: h }; }
  function size() {
    var r = cv.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2) * q, w = Math.max(2, Math.round(r.width * dpr)), h = Math.max(2, Math.round(r.height * dpr)); if (w * h > 5.2e6) { var k = Math.sqrt(5.2e6 / (w * h)); w = Math.round(w * k); h = Math.round(h * k); } if (w === W && h === HH) return; W = cv.width = w; HH = cv.height = h;
    if (T) T.forEach(function (x) { gl.deleteTexture(x.x); gl.deleteFramebuffer(x.f); }); if (msaa) { gl.deleteFramebuffer(msaa.f); gl.deleteRenderbuffer(msaa.c); gl.deleteRenderbuffer(msaa.d); }
    T = [tex(w, h)]; var a = w, b = h; for (var i = 0; i < 6; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); T.push(tex(a, b)); }
    var n = Math.min(4, gl.getParameter(gl.MAX_SAMPLES)); msaa = { f: gl.createFramebuffer(), c: gl.createRenderbuffer(), d: gl.createRenderbuffer() }; gl.bindFramebuffer(gl.FRAMEBUFFER, msaa.f); gl.bindRenderbuffer(gl.RENDERBUFFER, msaa.c); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, n, hdr ? gl.RGBA16F : gl.RGBA8, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, msaa.c); gl.bindRenderbuffer(gl.RENDERBUFFER, msaa.d); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, n, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, msaa.d);
  }
  function mul(a, b) { var o = new Float32Array(16); for (var i = 0; i < 4; i++) for (var j = 0; j < 4; j++) { var s = 0; for (var k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; o[i * 4 + j] = s; } return o; }
  function look(e, c) { var z = [e[0] - c[0], e[1] - c[1], e[2] - c[2]], l = Math.hypot(z[0], z[1], z[2]); z = z.map(function (v) { return v / l; }); var x = [z[2], 0, -z[0]], lx = Math.hypot(x[0], x[2]); x = x.map(function (v) { return v / lx; }); var y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]; return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -(x[0] * e[0] + x[1] * e[1] + x[2] * e[2]), -(y[0] * e[0] + y[1] * e[1] + y[2] * e[2]), -(z[0] * e[0] + z[1] * e[1] + z[2] * e[2]), 1]); }
  function persp(f, a, n, r) { var t = 1 / Math.tan(f / 2); return new Float32Array([t / a, 0, 0, 0, 0, t, 0, 0, 0, 0, (r + n) / (n - r), -1, 0, 0, 2 * r * n / (n - r), 0]); }
  function use(x, o) { gl.useProgram(x.p); for (var k in o) if (x.u[k]) { var v = o[k]; if (v.length === 16) gl.uniformMatrix4fv(x.u[k], false, v); else if (v.length === 3) gl.uniform3fv(x.u[k], v); else if (v.length === 2) gl.uniform2fv(x.u[k], v); else gl.uniform1f(x.u[k], v); } }
  /* time and moods */
  var t = 0, last = 0, sph = 0, tw = 0, twv = 0, sp = 0, en = 0, mx = 0, my = 0, px = 0, py = 0, slow = 0, n = 0, on = true;
  addEventListener('pointermove', function (e) { mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1; }, { passive: true });
  document.addEventListener('visibilitychange', function () { on = !document.hidden; if (on) { last = 0; requestAnimationFrame(frame); } });
  function frame(now) {
    if (!on) return; requestAnimationFrame(frame); if (cap && last && now - last < 1000 / cap - 4) return; var dt = last ? Math.min(.05, (now - last) / 1000) : .016, raw = last ? now - last : 16; last = now; ms += (raw - ms) * .05;
    if (++n > 40 && !document.hidden && !cap) { slow = raw > 24 ? slow + 1 : Math.max(0, slow - .5); if (slow > 24 && q > .5) { q = Math.max(.5, q - .15); slow = 0; } }
    var sd = calm ? .35 : 1; t += dt * sd; var ease = function (a, b, k) { return a + (b - a) * (1 - Math.exp(-dt * k)); };
    var th = want === 'thinking', li = want === 'listening', sk = want === 'speaking';
    sph = ease(sph, li ? 1 : sk ? .35 : 0, 4); sp = ease(sp, sk ? 1 : 0, 5); en = ease(en, th ? 1 : sk ? .35 : li ? .22 : .04 + base, 3.5); twv = ease(twv, th ? 2.1 : 0, 2.5); tw += twv * dt * sd; if (!th) { var ro = Math.round(tw / 6.2832) * 6.2832; tw = ease(tw, ro, 2.2); } beat = ease(beat, li ? .30 + .25 * Math.sin(t * 5) : 0, 5); flash = ease(flash, 0, 3); boot = boot < bootTo ? Math.min(bootTo, boot + Math.min(.4, raw / 1000) / 2.6) : bootTo;
    px = ease(px, mx, 2); py = ease(py, my, 2); size(); var asp = W / HH, port = asp < .8;
    var eye = [px * .5 * sd + Math.sin(t * .13) * .12, 2.15 - py * .18 + (port ? .35 : 0), port ? 7.6 : 4.6], at = port ? [0, 1.35 - lift * .55, -11] : [0, 2.18 - lift * 1.15, -11]; lift = ease(lift, liftTo, 2.4); eye[2] += (1 - boot) * 3.5;
    var vp = mul(persp(port ? 1.02 : .86, asp, .1, 90), look(eye, at)), U = { vp: vp, eye: eye, t: t, en: en, boot: boot, flash: flash, sph: sph, tw: tw, sp: sp, bt: beat, px: HH / (port ? 1.12 : .92), mir: 1, y: 0 }, M = Object.assign({}, U, { mir: -1 });
    gl.bindFramebuffer(gl.FRAMEBUFFER, msaa.f); gl.viewport(0, 0, W, HH); gl.clearColor(.004, .007, .016, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.depthMask(true);
    gl.bindVertexArray(vCube); use(P.rack, M); gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, 72); gl.bindVertexArray(vQuad); use(P.ce, M); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, 17);
    gl.enable(gl.BLEND); gl.depthMask(false); gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(vNone); use(P.co, M); gl.drawArrays(gl.POINTS, 0, 2745);
    gl.depthMask(true); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(vQuad); use(P.fl, U); gl.drawArrays(gl.TRIANGLES, 0, 6);
    gl.disable(gl.BLEND); gl.bindVertexArray(vCube); use(P.rack, U); gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, 72); gl.bindVertexArray(vQuad); use(P.ce, U); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, 17);
    gl.enable(gl.BLEND); gl.depthMask(false); gl.blendFunc(gl.ONE, gl.ONE); gl.bindVertexArray(vNone); use(P.co, U); gl.drawArrays(gl.POINTS, 0, 2745); if (en > .06 || flash > .05) { use(P.pk, U); gl.drawArrays(gl.POINTS, 0, 700); }
    gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, msaa.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T[0].f); gl.blitFramebuffer(0, 0, W, HH, 0, 0, W, HH, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    gl.bindVertexArray(vQuad); gl.activeTexture(gl.TEXTURE0); for (var i = 1; i < T.length; i++) { gl.bindFramebuffer(gl.FRAMEBUFFER, T[i].f); gl.viewport(0, 0, T[i].w, T[i].h); gl.bindTexture(gl.TEXTURE_2D, T[i - 1].x); use(P.dn, { px: [1 / T[i - 1].w, 1 / T[i - 1].h], first: i === 1 ? 1 : 0 }); gl.drawArrays(gl.TRIANGLES, 0, 6); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); for (i = T.length - 1; i > 1; i--) { gl.bindFramebuffer(gl.FRAMEBUFFER, T[i - 1].f); gl.viewport(0, 0, T[i - 1].w, T[i - 1].h); gl.bindTexture(gl.TEXTURE_2D, T[i].x); use(P.up, { px: [1 / T[i].w, 1 / T[i].h] }); gl.drawArrays(gl.TRIANGLES, 0, 6); } gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, HH); use(P.fi, { t: t, asp: asp }); gl.uniform1i(P.fi.u.s, 0); gl.uniform1i(P.fi.u.b, 1); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, T[1].x); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T[0].x); gl.drawArrays(gl.TRIANGLES, 0, 6); H.frames = n;
  }
  cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); on = false; document.documentElement.classList.add('no-hall'); }); requestAnimationFrame(frame);
})();
