/* The river, light (raw WebGL2): land = volume at price, water = the bars. R = new RiverGL(canvas); R.data(...); R.draw(view, scene) */
(function (root) {
  'use strict';
  var C = root.RiverCore, Q = 24;       // price steps inside a bar: each thread carries the same share of its contracts
  var VIEW = `
uniform vec4 uS;            // W, H (css px), dpr, seconds
uniform vec4 uX;            // ax, kx, tRef, lean angle
uniform vec4 uY;            // yRef, ky, pRef, -
vec4 proj(vec2 q,float z){ float a=uX.w, D=uS.y*1.25; vec2 c=vec2(uS.x*.5,uS.y*.55), r=q-c; float w=1.-r.y*sin(a)/D;
  vec2 s=c*w+vec2(r.x,(r.y*cos(a)-z*sin(a))); return vec4(s.x/uS.x*2.-w,w-s.y/uS.y*2.,0.,w); }   // a true perspective divide: exact when lean = 0
vec2 unproj(vec2 s){ float a=uX.w, D=uS.y*1.25; vec2 c=vec2(uS.x*.5,uS.y*.55), r=s-c; float Y=r.y/(cos(a)+r.y*sin(a)/D), w=1.-Y*sin(a)/D; return c+vec2(r.x*w,Y); }
float X(float t){ return uX.x+(t-uX.z)*uX.y; } float Y(float p){ return uY.x-(p-uY.z)*uY.y; }
float TT(float x){ return uX.z+(x-uX.x)/uX.y; } float PP(float y){ return uY.z+(uY.x-y)/uY.y; }`;
  var BARS = `
uniform highp sampler2D uB; // row 0: lo hi open close, row 1: volume pressure recorded -, row 2+: thread price, thread pressure
uniform vec4 uN;            // bars, seconds a bar, head time, first bar time
void at(float t,out int i,out int j,out float f){ float x=(t-uN.w)/uN.y-.5; float n=uN.x-1.; float k=clamp(floor(x),0.,n); i=int(k); j=int(min(n,k+1.)); f=clamp(x-k,0.,1.); f=f*f*(3.-2.*f); }
float tipk(float t){ float k=clamp((t-uN.z)/(uN.y*.5),0.,1.); return k*k*(3.-2.*k); }
vec4 row(float t,int r){ int i,j; float f; at(t,i,j,f); return mix(texelFetch(uB,ivec2(i,r),0),texelFetch(uB,ivec2(j,r),0),f); }`;
  var NOISE = `
float h1(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x); }
float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y); }`;
  var PAL = `
const vec3 ICE=vec3(.27,.76,1.), VIO=vec3(.58,.29,1.), MOON=vec3(.60,.70,.82);
vec3 tint(float p,float k){ return mix(MOON, p>0.?mix(MOON,ICE,smoothstep(0.,.55,p)):mix(MOON,VIO,smoothstep(0.,.55,-p)), k); }`;
  var H = '#version 300 es\nprecision highp float;precision highp int;\n';
  var FS_V = H + 'out vec2 v;void main(){ v=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(v*2.-1.,0.,1.); }';

  /* ---- threads of water */
  var THREAD_V = H + VIEW + BARS + NOISE + `
uniform vec4 uT;            // threads, segments, half width px, t from
uniform float uTo;
out float vE; out vec4 vC; out float vS;
float seedf(float i){ return fract(i*.61803399); }
float ty(float t,float q,float id){ float r=clamp(q*${Q}.-.5,0.,${Q - 1}.); int k=int(r); float g=r-float(k); float a=0.,w=0.;
  for(int s=-2;s<=2;s++){ float u=t+float(s)*uN.y*.42; float e=exp(-float(s*s)*.55); u=min(u,uN.z); a+=e*mix(row(u,2+k).x,row(u,2+min(k+1,${Q - 1})).x,g); w+=e; }
  a/=w; vec4 b=row(min(t,uN.z),0); float m=(b.y-b.x)*.03; float hk=tipk(t); return mix(clamp(a,b.x+m,b.y-m),b.w,hk); }
void main(){ float id=float(gl_InstanceID), q=(id+.5)/uT.x; q=clamp(q+(seedf(id)-.5)/uT.x,.004,.996);
  int seg=gl_VertexID/2; float side=float(gl_VertexID&1)*2.-1.; float t=mix(uT.w,uTo,float(seg)/uT.y);
  float bend=(n2(vec2(t/uN.y*.55-uS.w*.05,id*.37))-.5)*.10+(n2(vec2(t/uN.y*.21+uS.w*.03,id*.09+7.))-.5)*.12;
  float qq=clamp(q+bend*q*(1.-q)*4.,.002,.998);
  float dt=.35/uX.y*2.; vec2 P=vec2(X(t),Y(ty(t,qq,id))), P2=vec2(X(t+dt),Y(ty(t+dt,qq,id))); vec2 d=normalize(P2-P), n=vec2(-d.y,d.x);
  float w=uT.z*(.7+.8*seedf(id+3.)); vec2 e=P+n*side*(w+.7/uS.z);
  gl_Position=proj(e,2.); vE=side*(w+.7/uS.z); vS=w;
  int k=2+int(clamp(qq*${Q}.,0.,${Q - 1}.)); vec4 b1=row(min(t,uN.z),1); float pr=mix(b1.y,row(min(t,uN.z),k).y,.45);
  float edge=smoothstep(uN.w-uN.y*.2,uN.w+uN.y*.8,t)*(1.-smoothstep(uN.z+uN.y*.3,uN.z+uN.y*.5,t));
  vec4 b0=row(min(t,uN.z),0); float rng=max(4.,(b0.y-b0.x)*uY.y);
  float tm=min(t,uN.z); vec4 bL=row(tm-uN.y*.3,0), bR=row(tm+uN.y*.3,0); float sl=((bR.x+bR.y)-(bL.x+bL.y))*.5*uY.y/(uN.y*.6*uX.y); rng/=sqrt(1.+sl*sl);
  float dens=clamp(rng/uT.x*3.,.10,1.7);                                   // same light a pixel whether the river is narrow, steep or wide
  vC=vec4(pr,b1.z,edge*dens,b1.x); vS=w; }`;
  var THREAD_F = H + VIEW + NOISE + PAL + `
in float vE; in vec4 vC; in float vS; uniform float uG; uniform vec4 uN; out vec4 o; flat in float vI; in float vT;
void main(){ float a=1.-smoothstep(vS-.35/uS.z,vS+.65/uS.z,abs(vE));
  float sp=.22+.85*vC.w, c=uS.w*.26, f1=fract(c), f2=fract(c+.5);           // the glints run at the speed of trading: two phases, no tearing
  float x=vT/uN.y*1.15; float g1=n2(vec2(x-f1*sp*4.,vI*1.7)), g2=n2(vec2(x-f2*sp*4.+5.3,vI*1.7+9.)); float g=mix(g1,g2,abs(f1*2.-1.));
  float gl=smoothstep(.50,.88,g);
  float L=(.13+1.15*pow(vC.w,1.1))*(.20+2.3*gl); vec3 col=tint(vC.x,vC.y); col=mix(col,vec3(.92,.97,1.),gl*gl*.34*vC.w);
  o=vec4(col*L*a*vC.z*uG*mix(.46,1.12,vC.y),0.); }`;
  THREAD_V = THREAD_V.replace('out float vS;', 'out float vS; flat out float vI; out float vT;').replace('vS=w; }', 'vS=w; vI=id; vT=t; }');

  /* ---- the water itself: exact high and low */
  var BODY_V = H + VIEW + 'uniform vec4 uR; out vec2 q; void main(){ vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1); q=mix(uR.xy,uR.zw,c); gl_Position=proj(q,1.); }';
  var BODY_F = H + VIEW + BARS + NOISE + PAL + `
in vec2 q; uniform float uG; out vec4 o;
void main(){ float t=TT(q.x); if(t<uN.w||t>uN.z+uN.y*.5){ discard; } float tt=min(t,uN.z); vec4 b=row(tt,0), v=row(tt,1); float tk=tipk(t), yc=Y(b.w), yh=mix(Y(b.y),yc-.8,tk), yl=mix(Y(b.x),yc+.8,tk);
  float d=uN.y*.02; float sh=(Y(row(tt+d,0).y)-Y(row(tt-d,0).y))/(2.*d*uX.y), sl=(Y(row(tt+d,0).x)-Y(row(tt-d,0).x))/(2.*d*uX.y);
  float a=1./uS.z, eh=(q.y-yh)/sqrt(1.+sh*sh), el=(yl-q.y)/sqrt(1.+sl*sl); float in_=smoothstep(-a,a,eh)*smoothstep(-a,a,el);
  float rim=(1.-smoothstep(.25,.25+1.6*a,abs(eh)))*step(-2.,el)+(1.-smoothstep(.25,.25+1.6*a,abs(el)))*step(-2.,eh);
  float dep=min(eh,el), soft=exp(-max(0.,dep)/7.);
  float head=smoothstep(uN.w,uN.w+uN.y,t)*(1.-smoothstep(uN.z+uN.y*.35,uN.z+uN.y*.5,t));
  vec3 c=tint(v.y,v.z); vec3 body=c*(.050+.17*v.x)*(1.+soft*1.1);
  float ym=mix(Y(row(tt,14).x),yc,tk), hw=max(3.,(yl-yh)*.22); float core=exp(-pow((q.y-ym)/hw,2.)); float cc=uS.w*.26, q1=fract(cc), q2=fract(cc+.5), xx=t/uN.y*.42, sv=.12+.42*v.x; float fl=mix(n2(vec2(xx-q1*sv*4.,3.)),n2(vec2(xx-q2*sv*4.+7.7,3.)),abs(q1*2.-1.)); body+=mix(c,vec3(.85,.94,1.),.22)*core*(.06+.42*v.x)*(.30+1.9*smoothstep(.40,.85,fl));
  o=vec4((body*in_*mix(.55,1.1,v.z)+c*rim*(.30+.55*v.x))*head*uG, in_*head*.50); }`;

  /* ---- the land, lit by the water */
  var LAND_F = H + VIEW + NOISE + PAL + `
in vec2 v; out vec4 o; uniform sampler2D uL, uW1, uW2; uniform vec4 uD; uniform vec4 uM; uniform vec4 uPl; uniform vec4 uPt; uniform vec2 uC; uniform float uNow; uniform vec2 uRk;
// uD: land t0, 1/seconds, p0, 1/points   uPl: entry stop target amount   uPt: from, to, side, progress  uC: chart top, bottom
float hh(vec2 tp){ return texture(uL,vec2((tp.x-uD.x)*uD.y,(tp.y-uD.z)*uD.w)).r; }
float caus(vec2 g){ vec2 p=vec2(g.x*.032,g.y*.060); float t=uS.w*.38; p+=.9*vec2(sin(p.y*1.3+t),cos(p.x*1.1-t*.8)); p+=.5*vec2(sin(p.y*2.1-t*1.2),cos(p.x*1.9+t)); float v=sin(p.x)+sin(p.y); return exp(-abs(v)*5.5); }
float rock(vec2 p){ float a=.5,s=0.; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<5;i++){ float n=n2(p); n=1.-abs(n*2.-1.); s+=a*n*n; p=m*p; a*=.5; } return s; }
void main(){ vec2 s=vec2(v.x,1.-v.y)*uS.xy; vec2 g=unproj(s), gp=g; float ta=tan(uX.w); float Z=46.; 
  if(ta>0.) for(int i=0;i<5;i++){ float h0=hh(vec2(TT(g.x),PP(g.y))); g=unproj(s); g.y+=h0*Z*ta; }
  vec2 tp=vec2(TT(g.x),PP(g.y)); float h=hh(tp);
  vec2 e=vec2(2.2,0.); float hx=hh(vec2(TT(g.x+e.x),tp.y))-hh(vec2(TT(g.x-e.x),tp.y)), hy=hh(vec2(tp.x,PP(g.y+e.x)))-hh(vec2(tp.x,PP(g.y-e.x)));
  vec2 rp=tp*uRk; float am=.20+.62*h; float r0=rock(rp), rx=rock(rp+vec2(.045,0.)), ry=rock(rp+vec2(0.,.045));
  vec3 n=normalize(vec3(-hx*Z*.42-(rx-r0)*am*7., -hy*Z*.42+(ry-r0)*am*7., 1.));
  vec3 moon=normalize(vec3(-.45,-.75,.62)); float dif=max(0.,dot(n,moon)), ao=mix(.55,1.,smoothstep(0.,.5,h));
  vec3 base=mix(vec3(.019,.026,.046),vec3(.030,.062,.135),smoothstep(.02,.95,h)); vec3 col=base*(.22+1.25*dif*dif)*ao*(.75+.5*r0);
  float c=(h+(r0-.5)*.085*smoothstep(.0,.3,h))*8., w=fwidth(c)+1e-4, ln=(1.-smoothstep(0.,1.3,abs(fract(c-.5)-.5)/w))*smoothstep(.02,.1,h)*(1.-smoothstep(.28,.6,w)); col+=vec3(.16,.27,.44)*ln*(.06+.30*h)*(1.-.75*step(.01,uX.w));
  vec2 uv=v; vec3 L1=texture(uW1,uv).rgb, L2=texture(uW2,uv).rgb; vec2 px=9./uS.xy; float l=dot(L2,vec3(.4));
  vec2 gd=vec2(dot(texture(uW2,uv+vec2(px.x,0.)).rgb-texture(uW2,uv-vec2(px.x,0.)).rgb,vec3(.4)), -dot(texture(uW2,uv+vec2(0.,px.y)).rgb-texture(uW2,uv-vec2(0.,px.y)).rgb,vec3(.4)));
  vec2 ld=gd/(length(gd)+.02); float fac=max(0.,.42+dot(n.xy,ld)*1.55);
  vec3 G=L2/(1.+l*.55); col+=G*vec3(.50,.78,1.30)*fac*(.16+.60*h+.18*r0)*.36+L1/(1.+dot(L1,vec3(.4)))*vec3(.6,.85,1.2)*.08;
  // the plan: water above the entry, a bank down to the stop
  g=gp; if(uPl.w>0.001){ float yE=Y(uPl.x), yS=Y(uPl.y), yT=Y(uPl.z), x0=X(uPt.x), x1=X(uPt.y); float ix=smoothstep(x0-2.,x0+34.,g.x);
    float win=(g.y-yE)/(yT-yE), los=(g.y-yE)/(yS-yE);
    if(win>0.&&win<1.){ float ca=caus(g);
      float fill=1.-smoothstep(uPt.w-.02,uPt.w+.02,win); vec3 wc=ICE*(.075+.17*win*win+.17*fill*(.4+.6*win)+ca*(.07+.16*fill)); col=mix(col,col*.60+wc,ix*uPl.w); }
    if(los>0.&&los<1.){ float hat=smoothstep(.62,.9,abs(fract((g.x+g.y)*.085)*2.-1.)); vec3 bc=VIO*(.09+.15*los*los+hat*.06); col=mix(col,col*.45+bc,ix*uPl.w); }
    float aw=1.1; col+=ICE*ix*uPl.w*.62*(1.-smoothstep(.4,.4+aw,abs(g.y-yT)))+VIO*ix*uPl.w*.75*(1.-smoothstep(.4,.4+aw,abs(g.y-yS)))+vec3(.7,.8,.95)*ix*uPl.w*.22*(1.-smoothstep(.3,.3+aw,abs(g.y-yE))); }
  float nx=X(uNow); col*=1.-.16*smoothstep(nx,nx+70.,g.x);
  float far=smoothstep(.0,.26,s.y/uS.y); col*=mix(1.,far,step(.001,uX.w));
  float top=smoothstep(uC.x-74.,uC.x+4.,s.y), bot=1.-smoothstep(uC.y-8.,uC.y+46.,s.y); col*=.05+.95*top*bot;
  col+=(h1(gl_FragCoord.xy)-.5)/255.; o=vec4(col,1.); }`;

  var BLUR_F = H + 'in vec2 v; out vec4 o; uniform sampler2D uI; uniform vec2 uDir; void main(){ vec3 c=texture(uI,v).rgb*.227; c+=(texture(uI,v+uDir*1.385).rgb+texture(uI,v-uDir*1.385).rgb)*.316; c+=(texture(uI,v+uDir*3.231).rgb+texture(uI,v-uDir*3.231).rgb)*.0703; o=vec4(c,1.); }';
  var COPY_F = H + 'in vec2 v; out vec4 o; uniform sampler2D uI, uW1; void main(){ o=vec4(texture(uI,v).rgb,1.); }';

  var HDR_F = H + 'in vec2 v; out vec4 o; uniform sampler2D uI, uW1, uH; void main(){ vec4 r=texture(uW1,v); vec3 c=r.rgb; float L=max(c.r,max(c.g,c.b))+1e-5, m=1.-exp(-L*1.15); vec3 k=c/L*m; k=mix(k,vec3(m),smoothstep(1.1,4.5,L)*.55); vec3 b=texture(uI,v).rgb*(1.-min(1.,r.a))+texture(uH,v).rgb*.20/(1.+max(texture(uH,v).r,texture(uH,v).b)*.5); o=vec4(b+k*(1.-b*.6),1.); }';

  /* ---- shorelines: the level, and the one wave when it is swept */
  var SHORE_V = H + VIEW + 'uniform vec4 uA; out vec2 q; void main(){ vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1); float y=Y(uA.x); q=vec2(mix(X(uA.y)-260.,X(uA.z)+260.,c.x),y+mix(-130.,130.,c.y)); gl_Position=proj(q,3.); }';
  var SHORE_F = H + VIEW + NOISE + PAL + `
in vec2 q; out vec4 o; uniform vec4 uA; uniform vec4 uK; // uA: price, from, to, dir(+1 = water is above the line)  uK: strength, taken time or -1, wave age s, watched
void main(){ float y0=Y(uA.x), d=q.y-y0, px=1./uS.z; float tk=uK.y>=0.?X(uK.y):1e6; float aft=smoothstep(tk-2.,tk+2.,q.x);
  float x0=X(uA.y), x1=X(uA.z), en=smoothstep(x0,x0+26.,q.x)*(1.-smoothstep(x1-18.,x1,q.x));
  float ln=1.-smoothstep(.3,.3+1.3*px,abs(d)); float dash=mix(1.,step(.5,fract(q.x/9.)),aft);
  float s=-d*uA.w; // >0 on the water side
  float f=n2(vec2(q.x*.055-uS.w*.18,uA.x))*.6+n2(vec2(q.x*.15+uS.w*.23,uA.x+3.))*.4; float foam=smoothstep(1.2,0.,abs(s-2.5-f*7.))*.5*(1.-aft)*step(0.,s);
  float wash=exp(-max(0.,s)/15.)*step(0.,s)*.20*(1.-aft);
  vec3 c=mix(vec3(.50,.70,.92),ICE*1.15,uK.w); float gap=0.; if(uK.z>=0.){ float a0=clamp(uK.z/2.6,0.,1.); gap=(1.-smoothstep(18.,46.,abs(q.x-tk)))*smoothstep(0.,.12,a0)*(1.-smoothstep(.55,1.,a0)); } ln*=1.-gap; vec3 col=c*(ln*dash*mix(.62,.26,aft)+foam*.5+wash)*en*(uK.x*(.55+.9*uK.w));
  if(uK.z>=0.){ float a=uK.z/2.6; float up=sin(3.14159*clamp(a,0.,1.)); up=pow(up,.8); float wx=34.+150.*a; float g=exp(-pow((q.x-tk)/wx,2.)); float reach=(38.+10.*f)*up*g; float b=-s; // b>0 beyond the line
    float inw=step(0.,b)*(1.-smoothstep(reach-1.,reach+1.,b)); float fr=exp(-abs(b-reach)/1.8)*step(0.,b); float lace=smoothstep(.35,.95,n2(vec2(q.x*.05+b*.03,b*.13-uS.w*.8))*.6+n2(vec2(q.x*.11-b*.05,b*.2-uS.w*1.1))*.4);
    float fade=(1.-smoothstep(.75,1.,a))*smoothstep(0.,.05,a); col+=(ICE*inw*(.13+.30*lace*b/max(reach,1.))+vec3(.85,.96,1.)*fr*.9*g)*fade; col+=vec3(.8,.95,1.)*ln*g*fade*.8;
    vec2 r=vec2(q.x-tk,b+16.); float R=length(r), an=atan(r.x,max(r.y,.01)); an+=(n2(vec2(R*.030,uA.x))-.5)*.55*smoothstep(10.,90.,R); // water let through the gap: strands that bend, split and thin out
    float J=118.*(1.-pow(1.-clamp(a*1.6,0.,1.),2.2))+1., len=J*(.35+.65*n2(vec2(an*6.+uA.x,1.7))); float st=n2(vec2(an*11.,R*.010))*.55+n2(vec2(an*29.,R*.022-uS.w*2.2))*.45; float body=smoothstep(.40,.86,st);
    float env=exp(-pow(an/.62,2.))*smoothstep(0.,5.,b)*(1.-smoothstep(len*.45,len,R))*(1.-smoothstep(.30,.80,a)); float drop=smoothstep(.80,.93,n2(vec2(an*34.,R*.16-uS.w*5.)))*exp(-pow(an/.7,2.))*smoothstep(len*.5,len*.8,R)*(1.-smoothstep(len*.95,len*1.25,R))*(1.-smoothstep(.25,.85,a))*step(0.,b);
    col+=ICE*body*env*.95+vec3(.8,.95,1.)*pow(body,3.)*env*.55+vec3(.75,.93,1.)*drop*.8; }
  o=vec4(col,0.); }`;

  /* ---- branching futures: ribbons, width counted from history */
  var PATH_V = H + VIEW + 'layout(location=0) in vec4 a; layout(location=1) in vec2 b; out vec4 v; out float w; void main(){ gl_Position=proj(a.xy,3.); v=vec4(a.zw,b.x,0.); w=b.y; }';
  var PATH_F = H + VIEW + NOISE + PAL + `
in vec4 v; in float w; out vec4 o; uniform vec4 uK; // brightness, 0 reward .. 1 risk, solid, - ; v: across -1..1, along px, along 0..1
void main(){ float u=v.x, e=1.-abs(u), wp=max(w,.6); float id=u*wp*.62; float ln=0.; for(int i=0;i<2;i++){ float k=float(i); float q=id*(1.+k*.7)+sin(v.y*.018+k*2.)*.5+n2(vec2(v.y*.02-uS.w*.35,k*5.))*1.3; ln+=smoothstep(.62,1.,abs(fract(q)*2.-1.))*(.7-.25*k); }
  float run=n2(vec2(v.y*.035-uS.w*(1.1+.5*uK.x),floor(id)*3.1)); float pulse=smoothstep(.5,.95,run);
  float rim=smoothstep(2.4/wp,0.,e); vec3 c=mix(ICE,VIO,uK.y); float body=.16+.10*uK.z;
  float L=(body+ln*(.22+.95*pulse)+rim*.62)*smoothstep(0.,.10,e+.06); float ds=abs(fract((v.y-uS.w*9.)/12.)-.5)*2.; L*=mix(.20,1.,smoothstep(.18,.62,ds)); L*=smoothstep(0.,.05,v.z)*(1.-.75*smoothstep(.9,1.,v.z));
  o=vec4(mix(c,vec3(.9,.97,1.),pulse*.35*(1.-uK.y))*L*uK.x,0.); }`;

  /* ---- candles: every bar exact */
  var CAN_V = H + VIEW + BARS + `
uniform vec4 uC; out vec2 q; flat out vec4 vB; flat out float vU; // half body px, alpha, first index
void main(){ int i=gl_InstanceID+int(uC.z); vec4 b=texelFetch(uB,ivec2(i,0),0); float x=X(uN.w+(float(i)+.5)*uN.y); vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.; float yh=Y(b.y), yl=Y(b.x);
  q=vec2(c.x*(uC.x+1.5), mix(yh-1.5,yl+1.5,c.y*.5+.5)); vB=vec4(yh,Y(max(b.z,b.w)),Y(min(b.z,b.w)),yl); vU=b.w>=b.z?1.:0.; gl_Position=proj(vec2(x+q.x,q.y),2.); }`;
  var CAN_F = H + VIEW + PAL + `
in vec2 q; flat in vec4 vB; flat in float vU; uniform vec4 uC; out vec4 o;
void main(){ float px=1./uS.z; vec2 bc=vec2(0.,(vB.y+vB.z)*.5), hs=vec2(uC.x,max(.5,(vB.z-vB.y)*.5)); vec2 d=abs(q-bc)-hs; float sd=max(d.x,d.y); float inb=1.-smoothstep(-px*.5,px*.5,sd);
  float wick=(1.-smoothstep(.5,.5+px,abs(q.x)))*step(vB.x-.5,q.y)*step(q.y,vB.w+.5)*(1.-inb); float edge=inb*smoothstep(-1.15-px*.5,-1.15+px*.5,sd);
  vec3 up=vec3(.80,.95,1.), dn=vec3(.56,.36,.98); float a; vec3 c;
  if(vU>.5){ c=mix(vec3(.05,.13,.20),up,edge); a=inb*mix(.62,1.,edge); } else { c=mix(dn*.62,dn*1.1,edge); a=inb; } c=mix(c,vU>.5?up:dn*1.15,wick); a=max(a,wick*.95); o=vec4(c*a,a)*uC.y; }`;

  function RiverGL(cv) {
    var g = this.g = cv.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
    if (!g) throw new Error('This device has no WebGL2');
    this.cv = cv; this.hf = !!g.getExtension('EXT_color_buffer_float') || !!g.getExtension('EXT_color_buffer_half_float'); this.q = 1;
    var self = this; this.P = {};
    [['thread', THREAD_V, THREAD_F], ['body', BODY_V, BODY_F], ['land', FS_V, LAND_F], ['blur', FS_V, BLUR_F], ['copy', FS_V, COPY_F], ['hdr', FS_V, HDR_F], ['shore', SHORE_V, SHORE_F], ['path', PATH_V, PATH_F], ['can', CAN_V, CAN_F]].forEach(function (d) { self.P[d[0]] = self.prog(d[1], d[2], d[0]); });
    this.vao = g.createVertexArray(); this.pv = g.createVertexArray(); this.pb = g.createBuffer();
    g.bindVertexArray(this.pv); g.bindBuffer(g.ARRAY_BUFFER, this.pb); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 4, g.FLOAT, false, 24, 0); g.enableVertexAttribArray(1); g.vertexAttribPointer(1, 2, g.FLOAT, false, 24, 16);
    this.tB = g.createTexture(); this.tL = g.createTexture(); this.F = {}; this.n = 0;
  }
  var RP = RiverGL.prototype;
  RP.prog = function (vs, fs, name) {
    var g = this.g, p = g.createProgram();
    [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]].forEach(function (s) { var o = g.createShader(s[0]); g.shaderSource(o, s[1]); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS)) throw new Error(name + ': ' + g.getShaderInfoLog(o)); g.attachShader(p, o); });
    g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(name + ': ' + g.getProgramInfoLog(p));
    var u = {}, n = g.getProgramParameter(p, g.ACTIVE_UNIFORMS); for (var i = 0; i < n; i++) { var a = g.getActiveUniform(p, i); u[a.name] = g.getUniformLocation(p, a.name); }
    return { p: p, u: u };
  };
  RP.fbo = function (k, w, h) {
    var g = this.g, f = this.F[k]; if (f && f.w === w && f.h === h) return f; if (f) { g.deleteTexture(f.t); g.deleteFramebuffer(f.f); }
    f = { t: g.createTexture(), f: g.createFramebuffer(), w: w, h: h }; g.bindTexture(g.TEXTURE_2D, f.t);
    if (this.hf) g.texImage2D(g.TEXTURE_2D, 0, g.RGBA16F, w, h, 0, g.RGBA, g.HALF_FLOAT, null); else g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, w, h, 0, g.RGBA, g.UNSIGNED_BYTE, null);
    [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]].forEach(function (q) { g.texParameteri(g.TEXTURE_2D, q[0], q[1]); });
    g.bindFramebuffer(g.FRAMEBUFFER, f.f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, f.t, 0); this.F[k] = f; return f;
  };
  /** bars (known now) -> textures. t0 / p0 = the origin the shader counts from. `flow` 0..1 = how much of the newest closed bar's bought / sold has arrived */
  RP.data = function (bars, tfs, t0, p0, vmax, flowIn) {
    var g = this.g, n = bars.length, H = 2 + Q, a = new Float32Array(n * H * 4), i, k;
    this.cache = this.cache || new WeakMap();
    for (i = 0; i < n; i++) {
      var b = bars[i], pr = C.pressure(b), o = i * 4, r1 = (n + i) * 4, fl = i >= n - 2 && !b.forming ? (bars[n - 1].forming ? (i === n - 2 ? flowIn : 1) : 1) : 1, dir = b.h > b.l ? C.clamp((b.c - b.o) / (b.h - b.l), -1, 1) : 0, rec = b.d == null ? 0.42 : 0.42 + 0.58 * fl; if (b.d == null) pr = dir;   // sides not recorded: a muted up / down tint, never full colour
      a[o] = b.l - p0; a[o + 1] = b.h - p0; a[o + 2] = b.o - p0; a[o + 3] = b.c - p0;
      a[r1] = Math.pow(Math.min(1, b.v / vmax), 0.8); a[r1 + 1] = pr; a[r1 + 2] = rec;
      var T = this.cache.get(b);
      if (!T) { T = threads(b); if (!b.forming) this.cache.set(b, T); }
      for (k = 0; k < Q; k++) { var z = ((2 + k) * n + i) * 4; a[z] = C.clamp(T[k][0], b.l, b.h) - p0; a[z + 1] = b.d == null ? dir : T[k][1]; }
    }
    g.bindTexture(g.TEXTURE_2D, this.tB); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA32F, n, H, 0, g.RGBA, g.FLOAT, a);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.NEAREST); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.NEAREST); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
    this.n = n; this.tfs = tfs; this.first = bars[0].t - t0;
  };
  function threads(b) {                 // price below which q of the bar's contracts traded, and who led there
    var S = C.split(b), out = [], k, q, sum = 0, acc = 0, j = 0;
    if (!S) { for (k = 0; k < Q; k++) out.push([b.l + (b.h - b.l) * (k + 0.5) / Q, 0]); return out; }
    S.forEach(function (s) { sum += s[1]; });
    for (k = 0; k < Q; k++) {
      q = (k + 0.5) / Q * sum; while (j < S.length - 1 && acc + S[j][1] < q) { acc += S[j][1]; j++; }
      var f = S[j][1] ? (q - acc) / S[j][1] : 0.5, w = 0, d = 0; for (var m = Math.max(0, j - 2); m <= Math.min(S.length - 1, j + 2); m++) { w += S[m][1]; d += S[m][2] || 0; }
      out.push([S[j][0] - 1 + f * 2, w && S[j][2] != null ? C.clamp(d / w / 0.22, -1, 1) : 0]);
    }
    return out;
  }
  /** volume at price, adding up bar by bar: the land at a time holds only what had traded by then */
  RP.land = function (bars, tfs, t0, p0) {
    var g = this.g, lo = 1e9, hi = -1e9, bin = 4; bars.forEach(function (b) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); });
    lo = Math.floor((lo - 60) / bin) * bin; var m = Math.ceil((hi + 60 - lo) / bin), n = bars.length, acc = new Float32Array(m), a = new Float32Array(n * m), K = [0.06, 0.24, 0.4, 0.24, 0.06], i, j, mx = 1;
    for (i = 0; i < n; i++) {
      var S = C.split(bars[i]); if (S) S.forEach(function (s) { var k = Math.floor((s[0] - lo) / bin); if (k >= 0 && k < m) acc[k] += s[1]; });
      else { var ka = Math.floor((bars[i].l - lo) / bin), kb = Math.floor((bars[i].h - lo) / bin); for (j = ka; j <= kb; j++) acc[j] += bars[i].v / (kb - ka + 1); }
      for (j = 0; j < m; j++) { var s2 = 0; for (var q = -2; q <= 2; q++) s2 += K[q + 2] * (acc[C.clamp(j + q, 0, m - 1)]); a[j * n + i] = s2; if (i === n - 1) mx = Math.max(mx, s2); }
    }
    for (i = 0; i < a.length; i++) a[i] = Math.pow(a[i] / mx, 0.72);
    g.bindTexture(g.TEXTURE_2D, this.tL); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage2D(g.TEXTURE_2D, 0, g.R16F, n, m, 0, g.RED, g.FLOAT, a);
    [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]].forEach(function (z) { g.texParameteri(g.TEXTURE_2D, z[0], z[1]); });
    this.uD = [bars[0].t - t0, 1 / (n * tfs), lo - p0, 1 / (m * bin)];
  };
  RP.size = function (W, H, dpr) { this.W = W; this.H = H; this.d = dpr; var w = Math.round(W * dpr), h = Math.round(H * dpr); if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; } };
  RP.use = function (k, V) {
    var g = this.g, P = this.P[k], u = P.u; g.useProgram(P.p); g.bindVertexArray(this.vao);
    if (u.uS) g.uniform4f(u.uS, this.W, this.H, this.d * (this.half || 1), this.time); if (u.uX) g.uniform4f(u.uX, V.ax, V.kx, V.tRef - this.t0, V.lean * C.LEAN); if (u.uY) g.uniform4f(u.uY, V.yRef, V.ky, V.pRef - this.p0, 0);
    if (u.uN) g.uniform4f(u.uN, this.n, this.tfs, this.headT, this.first);
    if (u.uB) { g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, this.tB); g.uniform1i(u.uB, 0); }
    return u;
  };
  RP.river = function (V, gain, wide) {
    var g = this.g, tA = Math.max(this.first, V.t(-this.W * 0.35) - this.t0), tB = Math.min(this.headT + this.tfs * 0.5, V.t(this.W * 1.35) - this.t0); if (tB <= tA) return;
    var px = (tB - tA) * V.kx, segs = Math.min(1400, Math.max(48, Math.ceil(px / (wide ? 3.5 : 2)))), N = Math.round((this.W > 700 ? 150 : 110) * (wide ? 0.4 : this.q)), u;
    g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
    u = this.use('body', V); g.uniform4f(u.uR, V.x(tA + this.t0), -400, V.x(tB + this.t0), this.H + 400); g.uniform1f(u.uG, gain); g.drawArrays(g.TRIANGLE_STRIP, 0, 4);
    g.blendFunc(g.ONE, g.ONE);
    u = this.use('thread', V); g.uniform4f(u.uT, N, segs, wide ? 0.9 : 0.42, tA); g.uniform1f(u.uTo, tB); g.uniform1f(u.uG, gain * (wide ? 2 : 1) * 110 / Math.max(60, N) * (wide ? 0.45 : 1)); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, (segs + 1) * 2, N);
  };
  function ribbon(pts, out) {           // pts: [x, y, half width] in px -> strip vertices
    var i, n = pts.length, L = 0, tot = 0; for (i = 1; i < n; i++) tot += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    for (i = 0; i < n; i++) { var a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, w = pts[i][2]; if (i) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      out.push(pts[i][0] - dy / l * w, pts[i][1] + dx / l * w, 1, L, L / tot, w, pts[i][0] + dy / l * w, pts[i][1] - dx / l * w, -1, L, L / tot, w); }
  }
  /** scene: {time, now, head, top, bottom, levels, plan: {entry, stop, target, a, from, to, prog}, paths: [{pts, k, risk, solid}], candles} */
  RP.draw = function (V, S) {
    var g = this.g, w = this.cv.width, h = this.cv.height, self = this, u, i; this.time = S.time % 3600; this.headT = S.head - this.t0;
    // 1. the water as light, small
    var s = this.fbo('s', Math.ceil(w / 4), Math.ceil(h / 4)), s2 = this.fbo('s2', s.w, s.h), m = this.fbo('m', Math.ceil(w / 12), Math.ceil(h / 12)), m2 = this.fbo('m2', m.w, m.h);
    g.disable(g.BLEND); g.bindFramebuffer(g.FRAMEBUFFER, s.f); g.viewport(0, 0, s.w, s.h); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT); this.half = 0.25; this.river(V, 1.25, true); this.paths(V, S.paths, 0.8); this.half = 1; g.disable(g.BLEND);
    function blur(a, b, k) { u = self.use('blur', V); g.activeTexture(g.TEXTURE1); g.uniform1i(u.uI, 1); [[a, b, k / a.w, 0], [b, a, 0, k / a.h]].forEach(function (q) { g.bindFramebuffer(g.FRAMEBUFFER, q[1].f); g.viewport(0, 0, q[1].w, q[1].h); g.bindTexture(g.TEXTURE_2D, q[0].t); g.uniform2f(u.uDir, q[2], q[3]); g.drawArrays(g.TRIANGLES, 0, 3); }); }
    blur(s, s2, 1.2); u = this.use('copy', V); g.bindFramebuffer(g.FRAMEBUFFER, m.f); g.viewport(0, 0, m.w, m.h); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, s.t); g.uniform1i(u.uI, 1); g.drawArrays(g.TRIANGLES, 0, 3); blur(m, m2, 1); blur(m, m2, 1.8); blur(m, m2, 2.6);
    // 2. the land, half size
    var L = this.fbo('L', Math.ceil(w * 0.6), Math.ceil(h * 0.6)); g.bindFramebuffer(g.FRAMEBUFFER, L.f); g.viewport(0, 0, L.w, L.h); u = this.use('land', V);
    g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, s.t); g.uniform1i(u.uW1, 1); g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, m.t); g.uniform1i(u.uW2, 2); g.activeTexture(g.TEXTURE3); g.bindTexture(g.TEXTURE_2D, this.tL); g.uniform1i(u.uL, 3);
    g.uniform4fv(u.uD, this.uD); g.uniform2f(u.uC, S.top, S.bottom); g.uniform1f(u.uNow, S.now - this.t0); g.uniform2f(u.uRk, this.W > 700 ? 0.00075 : 0.00046, this.W > 700 ? 0.021 : 0.024);
    var p = S.plan; if (p) { g.uniform4f(u.uPl, p.entry - this.p0, p.stop - this.p0, p.target - this.p0, p.a); g.uniform4f(u.uPt, p.from - this.t0, p.to - this.t0, 0, p.prog); } else g.uniform4f(u.uPl, 0, 1, 2, 0);
    g.drawArrays(g.TRIANGLES, 0, 3);
    // 3. on screen
    var R = this.fbo('R', w, h); g.bindFramebuffer(g.FRAMEBUFFER, R.f); g.viewport(0, 0, w, h); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT);
    g.enable(g.BLEND); g.enable(g.SCISSOR_TEST); g.scissor(0, Math.round((this.H - S.bottom - 6) * this.d), w, Math.round((S.bottom - S.top + 12) * this.d));
    g.blendFunc(g.ONE, g.ONE); S.levels.forEach(function (l) { u = self.use('shore', V); g.uniform4f(u.uA, l.px - self.p0, l.from - self.t0, l.to - self.t0, l.dir); g.uniform4f(u.uK, l.k, l.taken == null ? -1 : l.taken - self.t0, l.wave == null ? -1 : l.wave, l.on || 0); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); });
    this.river(V, 1 - 0.45 * S.candles, false); g.blendFunc(g.ONE, g.ONE); this.paths(V, S.paths, 1);
    g.disable(g.BLEND); g.disable(g.SCISSOR_TEST); g.bindFramebuffer(g.FRAMEBUFFER, null); u = this.use('hdr', V); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, L.t); g.uniform1i(u.uI, 1); g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, R.t); g.uniform1i(u.uW1, 2); g.activeTexture(g.TEXTURE3); g.bindTexture(g.TEXTURE_2D, s.t); g.uniform1i(u.uH, 3); g.drawArrays(g.TRIANGLES, 0, 3); g.enable(g.BLEND); g.enable(g.SCISSOR_TEST);
    if (S.candles > 0.01) { var i0 = Math.max(0, Math.floor((V.t(-60) - this.t0 - this.first) / this.tfs)), i1 = Math.min(this.n, Math.ceil((V.t(this.W * 1.2) - this.t0 - this.first) / this.tfs)); if (i1 > i0) { g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); u = this.use('can', V); g.uniform4f(u.uC, Math.max(1, V.kx * this.tfs * 0.29), S.candles, i0, 0); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, i1 - i0); } }
    g.disable(g.SCISSOR_TEST); g.disable(g.BLEND);
  };
  /** test: draw one part alone and read a pixel column back: [[y css px, light], ...] at css x */
  RP.column = function (V, part, x, lv) {
    var g = this.g, w = this.cv.width, h = this.cv.height, R = this.fbo('R', w, h), u; g.bindFramebuffer(g.FRAMEBUFFER, R.f); g.viewport(0, 0, w, h); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.disable(g.BLEND);
    if (part === 'body') { u = this.use('body', V); g.uniform4f(u.uR, -20, -400, this.W + 20, this.H + 400); g.uniform1f(u.uG, 1); } else { u = this.use('shore', V); g.uniform4f(u.uA, lv.px - this.p0, V.t(-60) - this.t0, V.t(this.W + 60) - this.t0, 1); g.uniform4f(u.uK, 1, -1, -1, 1); }
    g.drawArrays(g.TRIANGLE_STRIP, 0, 4); var a = new Float32Array(h * 4); g.readPixels(Math.floor(x * this.d), 0, 1, h, g.RGBA, g.FLOAT, a); var o = []; for (var i = 0; i < h; i++) o.push([(h - i - 0.5) / this.d, part === 'body' ? a[i * 4 + 3] : a[i * 4] + a[i * 4 + 2]]); return o.reverse();
  };
  RP.paths = function (V, list, gain) {
    if (!list || !list.length) return; var g = this.g, v = [], R = []; list.forEach(function (p) { var s = v.length / 6; ribbon(p.pts, v); R.push([s, v.length / 6 - s, p]); });
    g.bindVertexArray(this.pv); g.bindBuffer(g.ARRAY_BUFFER, this.pb); g.bufferData(g.ARRAY_BUFFER, new Float32Array(v), g.DYNAMIC_DRAW); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE);
    var u = this.use('path', V); g.bindVertexArray(this.pv); R.forEach(function (r) { g.uniform4f(u.uK, r[2].k * gain, r[2].risk, r[2].solid || 0, 0); g.drawArrays(g.TRIANGLE_STRIP, r[0], r[1]); });
  };
  root.RiverGL = RiverGL;
})(window);
