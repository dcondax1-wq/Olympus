/* The grain, GPU: raw WebGL2. Every speck's place is worked out in the vertex shader from the atom's number, the packing and
   the clock, so the whole session can be scrubbed both ways and regrouped without touching a buffer. */
(function () {
  'use strict';
  const VS = `#version 300 es
precision highp float; precision highp int;
layout(location=0) in vec4 aA;              // price step (from p0), bar start s, landing s, side*(1+seed)
layout(location=1) in uvec4 aG;             // g5 c5 n5 g15
layout(location=2) in uvec4 aH;             // c15 n15 g60 c60
layout(location=3) in uvec2 aI;             // n60, free
uniform vec2 uView; uniform float uDpr;
uniform vec4 uCam;                          // t at left, px per s, price (from p0) at the bottom, px per point
uniform vec4 uBox;                          // plot left, top, right, bottom in px
uniform vec4 uLa, uLb;                      // tf index, K, m, max atoms in one step
uniform float uHalo, uMix, uT, uFall, uBucket, uGap, uTf0, uDim, uGrow, uClock;
uniform vec4 uSw;                           // sweep from s, to s, level (from p0), direction
uniform vec2 uFit;                          // px free beside the spine for layout A, B: a heavier step packs tighter, never fewer
uniform vec4 uTurn;                         // turn x, y (px), progress, strength
out vec4 vCol; out float vPx, vSoft; out vec2 vPos; out float vVis;
const float FILL=.94, HEX=.866;
float ease(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
float F(float x,float K){return floor((x+K-1.-floor(K*.5))/K);}
vec4 place(vec4 L,float fit,float t0,float side,float yc,float H,out float n,out float rep){
  float g,c; if(L.x<.5){g=float(aG.x);c=float(aG.y);n=float(aG.z);}else if(L.x<1.5){g=float(aG.w);c=float(aH.x);n=float(aH.y);}else{g=float(aH.z);c=float(aH.w);n=float(aI.x);}
  float w=L.x<.5?300.:L.x<1.5?900.:3600.;
  float K=L.y,m=L.z; rep=abs(mod(g,K)-floor(K*.5))<.25?1.:0.;
  float j=F(g,K)-F(c,K),col=floor(j/m+.0001),r=j-col*m,p=H*FILL/(m+.5);
  float odd=mod(r,2.),rr=(odd>.5?-(r+1.)*.5:r*.5)+(mod(m,2.)>.5?0.:.5);
  float cols=ceil(ceil(n/K)/m),sq=min(1.,fit/max(cols*p*HEX,.001));
  float xc=(floor((t0+uTf0)/w)*w+w*.5-uTf0-uCam.x)*uCam.y+uBox.x;
  return vec4(xc+side*(uGap+(col+.5)*p*HEX*sq),yc+rr*p+(m<1.5?0.:mod(col,2.)>.5?-p*.25:p*.25),p,xc);
}
void main(){
  float side=sign(aA.w),seed=(abs(aA.w)-1.)/.98,H=uBucket*uCam.w,yc=uBox.w-(aA.x+uBucket*.5-uCam.z)*uCam.w;
  float na,nb,ra,rb; vec4 A=place(uLa,uFit.x,aA.y,side,yc,H,na,ra),B=place(uLb,uFit.y,aA.y,side,yc,H,nb,rb);
  float w=ease(uMix*1.6-seed*.6); vec2 pos=mix(A.xy,B.xy,w); float arc=sin(3.14159*w),dx=abs(B.x-A.x);
  pos.y-=arc*min(46.,dx*.22)*(.4+seed);
  float p=mix(A.z,B.z,w),vis=mix(ra,rb,w),n=mix(na/uLa.w,nb/uLb.w,w);
  float age=uT-aA.z,q=clamp(age/max(uFall,.001),0.,1.),lv=pow(clamp(n,0.,1.),.5);
  if(age<0.)vis=0.;
  bool sw=uSw.y>uSw.x&&aA.y>=uSw.x&&aA.y<uSw.y&&(uSw.w>0.?aA.x+uBucket<=uSw.z+1.:aA.x>=uSw.z-1.);
  float heat=0.,big=1.,soft=0.,past=max(age-uFall,0.);
  if(q<1.){
    if(sw){ float yl=uBox.w-(uSw.z-uCam.z)*uCam.w,e=ease(q);        // stopped-out side: out of the level, along it, then down to its price
      pos.x=mix(pos.x-(40.+170.*seed),pos.x,e); pos.y=mix(yl,pos.y,q*q*q); vis*=smoothstep(0.,.2,q); heat=.95-.45*q; big=1.75-.75*q*q;
    } else { float s2=fract(seed*7.31),near=s2*s2*s2*(1.-q); pos.y-=(1.-q*q)*(120.+300.*seed); pos.x+=sin(q*5.+seed*40.)*(1.-q)*(5.+30.*near); soft=min(1.,near*1.6); big=1.5-.5*q+5.*near; vis*=smoothstep(0.,.2,q)*mix(1.,.16,soft); heat=.55-.3*q; }   // falls in and lands with weight
  } else { heat=exp(-past/max(uFall*.7,.001))*(.3+.7*lv); pos+=vec2(sin(past*.05+seed*40.),cos(past*.04+seed*31.))*1.6*exp(-past/max(uFall*.6,.001))*step(.5,uFall); }
  if(sw&&uTurn.z>0.&&uTurn.z<1.){                                     // drawn into the turn, then home again
    float u=uTurn.z*1.7-seed*.7,b=ease(u/.42)*(1.-ease((u-.58)/.42)); vec2 d=uTurn.xy-pos; float a=seed*40.+uTurn.z*9.;
    pos+=d*b+vec2(-d.y,d.x)*.35*sin(3.14159*b)*(seed-.3)+vec2(cos(a),sin(a))*b*(4.+16.*sqrt(seed)); heat+=b; big+=.8*b;
  }
  vec3 dimC=side>0.?vec3(.11,.42,.62):vec3(.32,.18,.70), mid=side>0.?vec3(.22,.78,1.):vec3(.58,.34,1.), hot=side>0.?vec3(.66,.95,1.):vec3(.70,.52,1.);
  vec3 col=lv<.5?mix(dimC,mid,lv/.5):mix(mid,hot,(lv-.5)/.5*.8);
  col=mix(col*uDim,hot,clamp(heat,0.,1.)*.75);
  if(uHalo>.5){ float K2=uLb.y*7.; vis*=smoothstep(.55,1.1,n)*(abs(mod(float(uLb.x<.5?aG.x:uLb.x<1.5?aG.w:aH.z),K2)-floor(uLb.y*.5))<.25?1.:0.)*(q<1.?0.:1.); soft=1.; col=mid; }   // air lit by the heavy prices
  vPos=pos; vVis=vis; vSoft=soft;
  float edge=step(uBox.x-20.,pos.x)*step(pos.x,uBox.z-1.)*smoothstep(uBox.y-6.,uBox.y+34.,pos.y)*step(pos.y,uBox.w);
  vis*=edge; float d=uHalo>.5?p*(9.+9.*seed):p*1.02*uGrow*big; if(uHalo>.5)vis*=.045;
  vCol=vec4(col,vis); vPx=max(d*uDpr,1.5);
  gl_Position=vis<.004?vec4(2.,2.,2.,1.):vec4(pos.x/uView.x*2.-1.,1.-pos.y/uView.y*2.,0.,1.); gl_PointSize=vPx+1.;
}`;
  const FS = `#version 300 es
precision mediump float; in vec4 vCol; in float vPx, vSoft; out vec4 o;
void main(){ vec2 c=(gl_PointCoord*2.-1.)*(vPx+1.)/vPx; float r=length(c),a=1.-smoothstep(1.-2.2/vPx,1.+.3/vPx,r);
  float bead=smoothstep(6.,14.,vPx)*(1.-vSoft); a=mix(a,exp(-r*r*3.2)*(1.-smoothstep(.8,1.,r)),vSoft); vec3 k=vCol.rgb; float z=sqrt(max(0.,1.-r*r)),l=max(0.,dot(vec3(c.x,-c.y,z),normalize(vec3(-.45,.65,.7))));
  k=mix(k,k*(.28+.85*l)+pow(l,18.)*.5,bead); a*=vCol.a; o=vec4(k*a,a); }`;
  /* the mock-up: drawn by light, not by contracts */
  const MV = `#version 300 es
precision highp float;
layout(location=0) in vec4 aR;              // role (0 sketch and the two roads, 1 risk, 2 goal, 3 goal line), u, v, seed
uniform vec2 uView; uniform float uDpr,uDraw,uAlpha,uClock,uRun,uWin,uGone,uZone,uHot,uWonShare,uFrom; uniform vec4 uX;   // sketch left, entry x, zone right, side
uniform vec4 uY; uniform vec2 uE;           // level, extreme, entry, stop ; target, start
uniform vec4 uRunFrom;                      // where the run to the goal starts x, y; zone left; lattice pitch
uniform vec3 uBrain; uniform vec4 uBox;     // mark x, y, size
out vec4 vCol; out float vPx, vSoft; out vec2 vPos; out float vVis;
float ease(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
vec2 path(float u,float lose){ float e=.3;
  if(u<e){ float s=u/e,x=mix(uX.x,uX.y,s),y; if(s<.55)y=mix(uE.y,uY.y,ease(s/.55)); else y=mix(uY.y,uY.z,ease((s-.55)/.45)); return vec2(x,y); }
  float s=(u-e)/(1.-e); float w=s+.10*sin(s*9.4)*(1.-s)*s*2.6; return vec2(mix(uRunFrom.x,uX.z,s),mix(uRunFrom.y,lose>.5?uY.w:uE.x,w)); }
void main(){
  vSoft=0.; float role=aR.x,u=aR.y,v=aR.z,sd=aR.w; vec2 dst; float a=1.,px=1.5,ord; vec3 ice=vec3(.52,.88,1.),vio=vec3(.56,.40,1.),wh=vec3(.90,.98,1.),col=ice;
  if(role<.5){ float uu=max(u,uFrom); dst=path(u,v); ord=u*.5; float s=(u-.3)/.7,dash=step(fract(u<.3?u*30.:s*9.),.56); px=uDpr<1.5?2.8:1.8;                 // dashed: a road that may be taken, as bright as its odds
    if(u<.3){ col=mix(vio,wh,smoothstep(.12,.3,u)); a=u<uFrom?0.:.42*dash; } else { col=v>.5?vec3(.72,.58,1.):vec3(.62,.92,1.); a=dash*1.05*(v>.5?1.-uWonShare:uWonShare); }
    a*=1.-smoothstep(0.,.35,uWin); }
  else if(role<2.5){ float g=role<1.5?0.:1.; float yb=g<.5?uY.w:uE.x; float s=uRunFrom.w,w=uX.z-uRunFrom.z,cn=max(1.,floor(w/s)),rw=floor(u/cn+.0001),cl=u-rw*cn,hh=abs(yb-uY.z),dy=(rw+.5)*s*.866;
    dst=vec2(uRunFrom.z+(cl+.25+.5*mod(rw,2.))*s,uY.z+sign(yb-uY.z)*dy); v=dy/max(hh,1.); sd=fract(cl*.7548777+rw*.5698403+.31); ord=.42+.35*min(v,1.)+.15*sd; if(v>1.)a=0.; float keep=a;
    if(g<.5){ col=vio; a=keep*(.16+.5*v*v)*uZone; px=1.6; }
    else { float on=step(sd,uWonShare); col=mix(vec3(.28,.76,1.),ice,on*v); a=keep*(on>.5?.42+.5*v*v:.12)*uZone; px=on>.5?2.2:1.3; float rr=1.-smoothstep(uRun-.04,uRun+.01,v); a=mix(a,min(1.,a*1.7),rr*step(.001,uRun)); }
    dst.y=mix(dst.y,uE.x,g*ease(uWin*1.5-sd*.5)); a*=g<.5?1.-uWin:1.; }
  else if(role<3.5){ dst=vec2(mix(uRunFrom.z,uX.z,u),uE.x); ord=.85+.1*u; col=wh; px=2.2; a=(.7+.3*uWin)*uZone; }
  float q=role>3.5?1.:clamp((uDraw*1.35-ord)/.35,0.,1.),e=ease(q); vec2 pos=dst;
  if(q<1.){ vec2 h=fract(sin(vec2(u*12.9898+role*7.1+aR.w*3.,u*78.233+aR.w*11.))*43758.5453); vec2 b0=uBrain.xy+(h-.5)*uBrain.z*2.4, st=path(max(.02,uFrom),0.), c1=vec2(b0.x-14.+60.*h.x,mix(b0.y,st.y,.6)),c2=mix(st,dst,.3)+(h.yx-.5)*vec2(20.,44.);
    float k=1.-e; pos=k*k*k*b0+3.*k*k*e*c1+3.*k*e*e*c2+e*e*e*dst; a=mix(role<.5?.3:.13,a,e)*smoothstep(0.,.06,q); }
  if(role<3.5){ float gs=ease(uGone*1.5-sd*.5); pos.y+=gs*(14.+30.*sd); a*=(1.-gs)*uAlpha;
    if(q>=1.)a*=smoothstep(uBox.y-4.,uBox.y+16.,pos.y); a*=step(uBox.x,pos.x)*step(pos.x,uBox.z+1.); if(q>=1.)a*=step(pos.y,uBox.w); }
  vPos=pos; vVis=a; vCol=vec4(col,a); vPx=px*uDpr; gl_Position=a<.004?vec4(2.,2.,2.,1.):vec4(pos.x/uView.x*2.-1.,1.-pos.y/uView.y*2.,0.,1.); gl_PointSize=vPx+1.;
}`;
  /* light that is not volume. Role 0: the sphere beside the words, where plans come from. 1: dust round the newest bar. 2: sparks when a level is taken or the goal is hit */
  const FX = `#version 300 es
precision highp float; uniform vec2 uView; uniform float uDpr,uRole,uClock,uN; uniform vec4 uAt,uEv,uBox; out vec4 vCol; out float vPx,vSoft; out vec2 vPos; out float vVis;
float h1(float n){return fract(sin(n*12.9898+4.1)*43758.5453);} float ease(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
void main(){ float i=float(gl_VertexID),a=1.,px=1.5,s1=h1(i),s2=h1(i+777.),s3=h1(i+3331.); vec2 p; vec3 ice=vec3(.45,.86,1.),vio=vec3(.55,.36,1.),wh=vec3(.88,.97,1.),col; vSoft=0.;
  if(uRole<.5){ float y=1.-2.*(i+.5)/uN,r=sqrt(max(0.,1.-y*y)),th=i*2.3999632+uClock*.55; vec3 q=vec3(cos(th)*r,y,sin(th)*r); float c=cos(.42),s=sin(.42); q=vec3(q.x*c-q.y*s,q.x*s+q.y*c,q.z);
    float f=.5+.5*q.z,wave=sin(q.y*5.+uClock*1.3+q.x*3.),R=uAt.z*(1.+.05*wave+uEv.x*(.10+.5*step(.86,s1)*s2)); p=uAt.xy+q.xy*R; col=mix(mix(vio,ice,smoothstep(-.7,.7,q.x)),wh,.35*f*f+.4*uEv.x); a=(.10+.80*f*f)*uAt.w*(.8+.2*wave+uEv.x*.5); px=.9+1.3*f; }
  else if(uRole<1.5){ float t=uClock*(.10+.16*s1)+s2*6.283; float d=pow(s3,.8); p=uAt.xy+vec2(cos(t*1.3+i)*uAt.z*d*.75,sin(t+i*1.7)*uAt.z*d*1.15-fract(uClock*.03+s1)*22.); float big=step(.86,s2); col=mix(vio,ice,step(.5,s1)); px=big>.5?7.+9.*s3:1.5+1.6*s1; vSoft=big; a=(big>.5?.10:.55)*(1.-d*.7)*(.55+.45*sin(uClock*1.1+i))*uAt.w; }
  else { float e=uEv.x,g=uAt.w,an=(s1-.5)*2.5,sp=.25+.75*s2*s2; vec2 dir=vec2(sin(an),cos(an)*uEv.y); float fly=1.-exp(-e*9.); vec2 burst=uAt.xy+dir*uAt.z*sp*fly+vec2(0.,-uEv.y*0.)+vec2(sin(e*14.+i),cos(e*11.+i))*3.*fly;
    vec2 rest=vec2(uAt.x+(s3-.5)*uAt.z*2.6,uAt.y+(s2-.5)*3.); float b=ease((e-.22-.18*s1)/.42); p=mix(burst,rest,b); float fade=1.-ease((e-.72)/.28),hot=exp(-e*7.); col=mix(g>.5?ice:vio,wh,clamp(hot*1.3+.25*b,0.,1.)); a=(.28+.72*hot)*fade*(1.-.35*b); px=1.3+2.2*s3*(.35+hot); if(s3>.965){vSoft=1.;px=16.+20.*s1;a*=.16;}
    a*=smoothstep(uBox.y-4.,uBox.y+16.,p.y)*step(uBox.x,p.x)*step(p.x,uBox.z)*step(p.y,uBox.w); }
  if(uRole>.5&&uRole<1.5)a*=smoothstep(uBox.y-4.,uBox.y+16.,p.y)*step(p.x,uBox.z)*step(p.y,uBox.w);
  a=max(a,0.); vPos=p; vVis=a; vCol=vec4(col,a); vPx=max(1.5,px*uDpr); gl_Position=a<.004?vec4(2.,2.,2.,1.):vec4(p.x/uView.x*2.-1.,1.-p.y/uView.y*2.,0.,1.); gl_PointSize=vPx+1.; }`;
  const QV = `#version 300 es
out vec2 v; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); v=p; gl_Position=vec4(p*2.-1.,0.,1.); }`;
  const BLUR = `#version 300 es
precision mediump float; in vec2 v; out vec4 o; uniform sampler2D s; uniform vec2 d; uniform float th;
void main(){ vec3 c=vec3(0.); const float w[5]=float[5](.227,.1946,.1216,.054,.0162); for(int i=-4;i<=4;i++){ vec3 k=texture(s,v+d*float(i)*1.35).rgb; if(th>0.){float l=max(k.r,max(k.g,k.b)); k*=smoothstep(th,1.,l);} c+=k*w[abs(i)]; } o=vec4(c,1.); }`;
  const COMP = `#version 300 es
precision mediump float; in vec2 v; out vec4 o; uniform sampler2D s,b,b2; uniform float k;
void main(){ vec3 c=texture(s,v).rgb+(texture(b,v).rgb*.75+texture(b2,v).rgb*1.1)*k; float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453); o=vec4(c+(n-.5)/255.,1.); }`;

  function Renderer(canvas) {
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!gl) return null;
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
    const prog = (v, f, tf) => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, v)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, f)); if (tf) gl.transformFeedbackVaryings(p, tf, gl.INTERLEAVED_ATTRIBS); gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = [gl.getUniformLocation(p, a.name), a.type]; } return { p, u }; };
    const set = (P, o) => { for (const k in o) { const x = P.u[k]; if (!x) continue; const v = o[k]; if (x[1] === gl.FLOAT) gl.uniform1f(x[0], v); else if (x[1] === gl.FLOAT_VEC2) gl.uniform2fv(x[0], v); else if (x[1] === gl.FLOAT_VEC3) gl.uniform3fv(x[0], v); else if (x[1] === gl.FLOAT_VEC4) gl.uniform4fv(x[0], v); else gl.uniform1i(x[0], v); } };
    const G = prog(VS, FS), M = prog(MV, FS), E = prog(FX, FS), Q = prog(QV, BLUR), C = prog(QV, COMP); let probeP = null;
    const vaos = new Map(), empty = gl.createVertexArray(); let W = 0, H = 0, dpr = 1, S = null, B = null, B2 = null, bloom = true;
    const target = (w, h) => { const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
    const free = x => { if (x) { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.f); } };
    function size(w, h, d) { W = w; H = h; dpr = d; canvas.width = Math.round(w * d); canvas.height = Math.round(h * d); [S, B && B[0], B && B[1], B2 && B2[0], B2 && B2[1]].forEach(free);
      const cw = canvas.width, ch = canvas.height, q = n => [target(Math.ceil(cw / n), Math.ceil(ch / n)), target(Math.ceil(cw / n), Math.ceil(ch / n))]; S = target(cw, ch); B = q(3); B2 = q(10); }
    function upload(D) { if (vaos.has(D)) return vaos.get(D); const v = gl.createVertexArray(); gl.bindVertexArray(v);
      const a = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, a); gl.bufferData(gl.ARRAY_BUFFER, D.f32, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 16, 0);
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, D.u16, gl.STATIC_DRAW); [[1, 4, 0], [2, 4, 8], [3, 2, 16]].forEach(([l, n, o]) => { gl.enableVertexAttribArray(l); gl.vertexAttribIPointer(l, n, gl.UNSIGNED_SHORT, 20, o); });
      gl.bindVertexArray(null); vaos.set(D, v); return v; }
    let mv = null, mn = 0;
    function mock(arr) { mv = gl.createVertexArray(); gl.bindVertexArray(mv); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 16, 0); gl.bindVertexArray(null); mn = arr.length / 4; }
    const tri = () => { gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); };
    const tex = (i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); };
    function draw(D, u, range, mocks, fx) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, bloom ? S.f : null); gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(.006, .009, .02, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      const base = { uView: [W, H], uDpr: dpr };
      gl.useProgram(G.p); set(G, base); set(G, u); gl.bindVertexArray(upload(D)); const n = range[1] - range[0];
      if (n > 0) { if (bloom) { set(G, { uHalo: 1 }); gl.blendFunc(gl.ONE, gl.ONE); gl.drawArrays(gl.POINTS, range[0], n); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); } set(G, { uHalo: 0 }); gl.drawArrays(gl.POINTS, range[0], n); }
      gl.useProgram(M.p); set(M, base); gl.bindVertexArray(mv); gl.blendFunc(gl.ONE, gl.ONE);
      for (const m of mocks) { set(M, m); gl.drawArrays(gl.POINTS, 0, mn); }
      gl.useProgram(E.p); set(E, base); gl.bindVertexArray(empty); for (const f of fx || []) { set(E, f); set(E, { uN: f.n }); gl.drawArrays(gl.POINTS, 0, f.n); }
      gl.disable(gl.BLEND); if (!bloom) return;
      gl.useProgram(Q.p); const pass = (src, dst, dx, dy, th) => { gl.bindFramebuffer(gl.FRAMEBUFFER, dst.f); gl.viewport(0, 0, dst.w, dst.h); tex(0, src.t); set(Q, { s: 0, d: [dx / dst.w, dy / dst.h], th }); tri(); };
      pass(S, B[0], 1, 0, .34); pass(B[0], B[1], 0, 1, 0); pass(B[1], B2[0], 1, 0, 0); pass(B2[0], B2[1], 0, 1, 0);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.useProgram(C.p); tex(0, S.t); tex(1, B[1].t); tex(2, B2[1].t); set(C, { s: 0, b: 1, b2: 2, k: 1.15 }); tri();
    }
    /* what the shader really did: places and visibility read back from the GPU (tests only) */
    function probe(D, u, first, count) {
      probeP = probeP || prog(VS, FS, ['vPos', 'vVis']); const b = gl.createBuffer(), t = gl.createTransformFeedback(); gl.useProgram(probeP.p); set(probeP, { uView: [W, H], uDpr: dpr }); set(probeP, u); gl.bindVertexArray(upload(D));
      gl.bindBuffer(gl.ARRAY_BUFFER, null); gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, t); gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER, 0, b); gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER, count * 12, gl.STREAM_READ);
      gl.enable(gl.RASTERIZER_DISCARD); gl.beginTransformFeedback(gl.POINTS); gl.drawArrays(gl.POINTS, first, count); gl.endTransformFeedback(); gl.disable(gl.RASTERIZER_DISCARD); const out = new Float32Array(count * 3); gl.getBufferSubData(gl.TRANSFORM_FEEDBACK_BUFFER, 0, out);
      gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER, 0, null); gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, null); gl.deleteBuffer(b); return out;
    }
    return { gl, size, upload, mock, draw, probe, finish: () => gl.finish(), setBloom: v => bloom = v, get bloom() { return bloom; } };
  }
  window.GRAIN_GL = Renderer;
})();
