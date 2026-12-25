/* Glass chart, part 2: the light. Raw WebGL2. World units are CSS pixels: anything at z = 0 lands on its exact pixel in the flat view. */
(function (G) {
  'use strict';
  const COMMON = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform vec2 uWH,uC; uniform float uD,uT,uFloor; uniform mat3 uR; uniform vec3 uF; uniform vec3 uF2; uniform float uDof,uDpr,uMirror;
vec3 toView(vec3 p){ return uR*(p-uF)+uF2; }                       // y down, z to the viewer, origin = centre of the plot
vec4 proj(vec3 p){ vec3 q=toView(p); float w=(uD-q.z)/uD; vec2 s=q.xy/w+uC; vec2 c=s/uWH*2.-1.; return vec4(c.x*w,-c.y*w,(w-1.)*.4*w,w); }
float coc(vec3 p){ return clamp((abs(toView(p).z-uF2.z)-26.)/240.,0.,1.)*uDof; }
float h1(float n){ return fract(sin(n*127.1)*43758.5453); }
float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float n1(float x){ float i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(h1(i),h1(i+1.),f); }
float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ return n2(p)*.55+n2(p*2.1+7.)*.28+n2(p*4.3+3.)*.17; }
const vec3 ICE=vec3(.10,.48,1.), PALE=vec3(.60,.86,1.), VIO=vec3(.25,.08,.95), LAV=vec3(.50,.34,1.);
// the studio: one very large softbox high on the left, one tall strip on the right, black flags between, nothing else
float box(vec2 d,vec2 c,vec2 s,float e){ vec2 q=smoothstep(s+e,s-e,abs(d-c)); return q.x*q.y; }
float studio(vec3 r){ vec2 d=r.xy/(1.15+r.z*.15);
  float key=box(d,vec2(-.62,-.60),vec2(.40,.36),.10), strip=box(d,vec2(.80,-.05),vec2(.045,.62),.03), low=box(d,vec2(-.1,.92),vec2(.7,.05),.05);
  return key*1.5+strip*1.9+low*.35; }
`;
  const FS_QUAD = `#version 300 es
in vec2 p; out vec2 uv; void main(){ uv=p*.5+.5; gl_Position=vec4(p,0,1);} `;
  const S = {};
  /* ---- candles and volume: solid cut glass */
  S.bar = [COMMON + `
in vec3 v; in vec3 fn; in vec4 a0; in vec4 a1;                     // a0: x, half width, y top, y bottom   a1: dir, strength, kind, fade
uniform float uDepth; out vec3 vP; out vec3 vN; out vec2 vQ; flat out vec2 vH; flat out vec4 vA;
void main(){ float hh=max((a0.w-a0.z)*.5,.5), dep=a1.z==1.?1.5:uDepth; vec3 c=vec3(a0.x,(a0.z+a0.w)*.5,0.);
  vec3 P=c+vec3(v.x*a0.y,v.y*hh,(v.z-1.)*.5*dep*2.*.5);
  if(a1.z==1.) P.z-=.5;
  vQ=vec2(v.x*a0.y,v.y*hh); vH=vec2(a0.y,hh); vN=fn; vA=a1;
  if(uMirror>0.){ P.y=uFloor+(uFloor-P.y)*uMirror; }
  vP=P; gl_Position=proj(P); }`, COMMON + `
in vec3 vP; in vec3 vN; in vec2 vQ; flat in vec2 vH; flat in vec4 vA; out vec4 o; uniform sampler2D uB; uniform int uDebug; uniform float uDepth;
void main(){
  bool up=vA.x>0.; float s=vA.y, kind=vA.z, fade=vA.w; vec2 uv=gl_FragCoord.xy/(uWH*uDpr);
  if(uDebug==1){ o=vec4(vN.z>.5?(kind==2.?vec3(0,0,1):up?vec3(1,0,0):vec3(1,0,1)):vec3(0),0); return; }
  vec3 body=up?ICE:VIO, hot=up?PALE:LAV; float hw=vH.x, hh=vH.y;
  vec3 col=vec3(0); float px=1./uDpr;
  vec3 V=normalize(vec3(0,0,uD)-toView(vP));
  if(kind==1.){                                                    // wick: a drawn rod, one line of light down its middle
    float r=abs(vQ.x)/hw; float n=sqrt(max(0.,1.-r*r*.8)); col=mix(body,hot,.5)*(.16+.40*n)*(up?.95:1.15); 
    o=vec4(col*fade,coc(vP)); return; }
  if(vN.z>.5){
    vec2 e=vec2(hw,hh)-abs(vQ); float b=clamp(hw*.42,1.,5.); float ed=min(e.x,e.y);
    vec2 t=vec2(smoothstep(b,0.,e.x)*sign(vQ.x), smoothstep(b,0.,e.y)*sign(vQ.y)*step(b*.7,hh));
    vec3 n=normalize(vec3(t*1.05,1.)); n=normalize(transpose(transpose(uR))*n);
    vec3 R=reflect(-V,n); float fr=.05+.95*pow(1.-max(dot(n,V),0.),4.);
    vec2 bend=(-t*7.-vQ/max(vec2(hw,hh),1.)*vec2(2.2,.8))/uWH; vec3 back=texture(uB,uv+vec2(bend.x,-bend.y)).rgb;
    float y=vQ.y/hh;                                               // -1 top, 1 bottom
    float toClose=up?.5-.5*y:.5+.5*y;                              // light gathers where the bar closed
    float core=exp(-pow(vQ.x/hw,2.)*1.6);
    if(kind==2.){                                                  // volume: smoked glass standing on the floor
      col=back*.35+body*(.035+.16*s*core)*(up?1.:1.25)*mix(.55,1.35,.5-.5*y);
      col+=hot*(smoothstep(1.6,.2,vQ.y+hh)*.55+smoothstep(1.1,.0,e.x)*.16*(.4+.6*(.5-.5*y)));
    } else {
      float hold=up?.17+1.05*s:.12+.80*s;
      col=back*mix(vec3(.55),body,.35)*(up?.9:.55);
      col+=body*hold*(.35+.65*core)*(.42+.75*toClose*toClose);     // the light it holds
      col+=hot*hold*.55*core*smoothstep(.45,1.,toClose);
      float rim=smoothstep(b*.55,0.,ed);                           // dark-field: the edges carry the drawing
      float lx=vQ.x/hw, ly=vQ.y/hh; float flag=.10+.90*smoothstep(-.35,.95,-ly*.65-lx*.75)+.30*smoothstep(.55,1.,ly*.6+lx*.6);  // black flags: the lit edge is the one facing the softbox
      col+=mix(hot,vec3(1),.3)*rim*flag*(up?1.05:.82);
      float facet=smoothstep(b,b*.55,ed)*(1.-rim); col=mix(col,col*.45+body*.10*(lx<0.?1.:.35),facet*.8);                    // the bevel turns dark before the edge lights
      float st=smoothstep(.13,.04,abs(lx+.36))*step(3.,hw)*smoothstep(1.,.75,abs(ly)); col+=vec3(.75,.90,1.)*st*(up?.26:.20)*(.35+.65*smoothstep(.8,-.8,ly)); // the softbox, long and thin, down the left third
      col+=vec3(.9,.96,1.)*studio(R)*(fr+.05)*(up?1.:.85);
    }
  } else {
    float d=clamp(-vP.z/uDepth,0.,1.), side=abs(vN.x);
    vec3 back=texture(uB,uv).rgb;
    float hold=(kind==2.?.10:.16)+.42*s;
    col=back*.4+body*hold*mix(1.,.18,d)*(side>.5?.8:1.15);
    col+=hot*smoothstep(.10,0.,d)*.35+hot*smoothstep(.92,1.,d)*.16;
    if(vN.y<-.5) col+=PALE*.10*(1.-d);
  }
  o=vec4(col*fade,coc(vP)); }`];
  /* ---- the black studio behind everything */
  S.back = [FS_QUAD, COMMON + `
in vec2 uv; out vec4 o; void main(){ vec2 s=vec2(uv.x,1.-uv.y)*uWH; vec2 q=(s-vec2(uWH.x*.22,uC.y*.55))/max(uWH.x,uWH.y);
  float g=exp(-dot(q,q)*7.); vec3 c=vec3(.0002,.0002,.0005)+vec3(.0008,.0017,.0040)*g; vec2 r=(s-vec2(uWH.x*.95,uC.y*1.25))/max(uWH.x,uWH.y); c+=vec3(.0014,.0006,.0036)*exp(-dot(r,r)*9.);
  o=vec4(c,uDof); }`];
  S.floor = [COMMON + `
in vec2 p; out vec3 vP; void main(){ vP=vec3(p.x*2600.,uFloor,mix(-620.,uD*.55,p.y*.5+.5)); gl_Position=proj(vP); }`, COMMON + `
in vec3 vP; out vec4 o; uniform sampler2D uB,uR1,uR2; void main(){ vec2 uv=gl_FragCoord.xy/(uWH*uDpr); vec3 V=normalize(vec3(0,0,uD)-toView(vP));
  float near=max(vP.z,0.), k=near/70.; vec3 r=mix(texture(uB,uv).rgb,texture(uR1,uv).rgb,clamp(k*1.6+.25,0.,1.)); r=mix(r,texture(uR2,uv).rgb,clamp(k-.35,0.,1.));
  float fr=.42+.58*pow(1.-abs(V.y),3.); vec3 c=vec3(.0002,.0003,.0006)+r*fr*exp(-near/62.)*1.15;
  c+=ICE*exp(-abs(vP.z)*.16)*.022*exp(-abs(vP.x)/700.);
  float sheen=exp(-pow((vP.x+60.)/300.,2.)); c+=vec3(.0020,.0036,.0080)*sheen*exp(-abs(vP.z+60.)/110.);
  float a=smoothstep(-600.,-160.,vP.z); o=vec4(c*a,a); }`];
  /* ---- volume at price: carved satin relief standing behind the glass */
  S.relief = [COMMON + `
in vec2 p; uniform vec4 uBox; uniform float uZ; out vec2 vS; out vec3 vP; void main(){ vS=mix(uBox.xy,uBox.zw,p*.5+.5); float k=(uD+uZ)/uD; vP=vec3(vS*k,-uZ); gl_Position=proj(vP); }`, COMMON + `
in vec2 vS; in vec3 vP; out vec4 o; uniform sampler2D uProf; uniform vec4 uPM; uniform vec4 uBox; uniform float uW,uShow; // uPM: price centre, px per point, first row price, rows
float prof(float y){ float pr=uPM.x-y/uPM.y; float r=(pr-uPM.z)/2.; float a=0.; for(int i=-2;i<=2;i++){ a+=texture(uProf,vec2((r+float(i)*.8+.0)/uPM.w,.5)).r*(i==0?.32:abs(i)==1?.24:.10); } return a; }
void main(){ float w=prof(vS.y)*uW, x=uBox.z-vS.x; float dy=1.5; float g=(prof(vS.y+dy)-prof(vS.y-dy))*uW/(2.*dy);
  float d=(w-x)/sqrt(1.+g*g); float rnd=20.; float k=clamp(d/rnd,0.,1.); float z=sqrt(max(0.,1.-(1.-k)*(1.-k)));   // rounded shoulder
  vec2 gr=normalize(vec2(-1.,g)+1e-5)*(1.-k); vec3 n=normalize(vec3(gr.x,gr.y*.9+g*.10,z+.25));
  float key=max(dot(n,normalize(vec3(-.55,-.75,.45))),0.); float strip=pow(max(dot(n,normalize(vec3(-.9,.1,.35))),0.),10.);
  float m=smoothstep(-.6,.6,d); float dens=clamp(w/max(uW,1.),0.,1.);
  vec3 c=mix(vec3(.010,.012,.040),vec3(.010,.026,.062),dens)*(.12+1.1*key*key)+vec3(.045,.085,.20)*strip*.55*(.35+dens);
  c*=mix(1.,.30,smoothstep(0.,uW*.75,w-x))*smoothstep(-4.,34.,x);
  float a=m*uShow*smoothstep(-4.,34.,x)*smoothstep(uFloor,uFloor-46.,vS.y)*smoothstep(uBox.y+8.,uBox.y+90.,vS.y); o=vec4(c*a,0.); o.a=a; }`];
  /* ---- a level: a sheet of glass; its front edge is the exact price */
  S.sheet = [COMMON + `
in vec2 p; uniform vec4 uL; uniform float uSd; out vec3 vP; out vec2 q; void main(){ q=p*.5+.5; vP=vec3(mix(uL.x,uL.y,q.x),uL.z,-uSd*(1.-q.y)); gl_Position=proj(vP); }`, COMMON + `
in vec3 vP; in vec2 q; out vec4 o; uniform vec4 uL; uniform vec4 uK; uniform vec4 uM; // uK: sweep x, crack 0..1, seconds, spill dir   uM: glow, taken, side, -
void main(){ float d=1.-q.y; vec3 tint=mix(vec3(.42,.60,.95),PALE,uM.x);
  float r=fbm(vec2(vP.x*.006+3.,vP.z*.02+uL.z)); float c=(.018+.075*uM.x)*(1.-d*.75)*(.55+.9*r)+.05*smoothstep(.94,1.,d)*(.3+uM.x);
  float cr=uK.y*exp(-abs(vP.x-uK.x)/170.); c*=1.-.6*uM.y; 
  float facet=abs(fract((vP.x*.021+vP.z*.045*(h1(floor(vP.x/47.))-.5)))-.5); c+=cr*(.02+.10*smoothstep(.05,.0,facet))*mix(.08,1.,uDof);
  float ends=smoothstep(uL.x,uL.x+30.,vP.x); o=vec4(tint*c*ends*uL.w,0.); }`];
  S.edge = [COMMON + `
in vec2 p; uniform vec4 uL; out vec3 vP; void main(){ vP=vec3(mix(uL.x,uL.y,p.x*.5+.5),uL.z+p.y*175.,0.); gl_Position=proj(vP); }`, COMMON + `
in vec3 vP; out vec4 o; uniform vec4 uL; uniform vec4 uK; uniform vec4 uM; uniform int uDebug;
float seg(vec2 p,vec2 a,vec2 b){ vec2 q=p-a,e=b-a; return length(q-e*clamp(dot(q,e)/dot(e,e),0.,1.)); }
void main(){ float dy=vP.y-uL.z, x=vP.x-uK.x; float aa=.5/uDpr;
  if(uDebug==1){ if(abs(dy)>.5) discard; o=vec4(0,1,0,1); return; }
  float ends=smoothstep(uL.x,uL.x+30.,vP.x); vec3 tint=mix(vec3(.50,.68,1.),PALE,uM.x);
  float line=smoothstep(.55+aa,.55-aa,abs(dy)); float glint=.7+.5*pow(n1(vP.x*.013+uL.z),2.);
  float broken=uM.y*smoothstep(.40,.62,n1(vP.x*.11+uL.z*.3)); 
  float a=line*(.26+.95*uM.x)*glint*(1.-.55*uM.y)*(1.-broken*.9);
  a+=exp(-abs(dy)*.55)*.05*uM.x*2.;
  vec3 c=tint*a;
  if(uK.y>0.&&uK.z<8.&&abs(x)<130.){                                  // the glass splits: a fissure, light through it, shards that sink and go out
    float z=uK.z, op=smoothstep(0.,1.1,z)*(1.-smoothstep(2.8,6.8,z)), dn=dy*uK.w; float t=dn>0.?1.-dn/135.:1.+dn/13.;
    float fx=((n1(dy*.075+2.)-.5)*20.+(n1(dy*.29+5.)-.5)*6.)*smoothstep(0.,12.,abs(dy)), wd=op*7.*pow(max(t,0.),.8), df=abs(x-fx)-wd;
    if(t>0.){ c*=mix(1.,smoothstep(-1.,1.5,df),op); float edg=exp(-abs(df)*1.1)*op, in_=smoothstep(.8,-.8,df)*op; c+=mix(PALE,vec3(1),.5)*edg*(.35+.95*t)+mix(ICE,PALE,.45)*in_*(.10+.75*t*t)+ICE*exp(-max(df,0.)/11.)*op*t*.30; }
    for(int i=0;i<11;i++){ float k=float(i), a=h1(k*3.31+.7), b=h1(k*5.17+1.9), e=h1(k*7.73+4.1); float tt=max(z-.25-.5*b,0.); float dr=1.-exp(-tt*.55);
      vec2 p=vec2(x-(a-.5)*(26.+92.*dr), dn-(4.+(40.+105.*e)*dr)); float an=e*6.28+(b-.5)*1.5*tt; p=mat2(cos(an),-sin(an),sin(an),cos(an))*p; float sz=3.2+7.*b*b;
      float sd=max(max(dot(p,vec2(.0,-1.)),dot(p,vec2(.90,.44))),dot(p,vec2(-.66,.75)))-sz*.5; float lv=smoothstep(0.,.35,tt)*(1.-smoothstep(3.,6.6,z)); float fl=.25+.75*abs(sin(an*1.3+k));
      c+=(PALE*exp(-abs(sd)*1.6)*(.25+.95*fl)+ICE*smoothstep(.6,-.6,sd)*.30*fl)*lv; } }
  if(uK.y>0.){ float reach=260.*uK.y, on=smoothstep(reach,reach-60.,abs(x)); float lit=smoothstep(0.,.9,uK.z)*mix(1.,.14,smoothstep(2.4,7.,uK.z));
    float jag=(n1(x*.13+9.)-.5)*4.2+(n1(x*.41)-.5)*1.8; jag*=smoothstep(0.,14.,abs(x)); float dc=abs(dy-jag);
    float fine=1./(1.+dc*dc*3.2); float cell=floor(x/21.); 
    for(int i=-1;i<=1;i++){ float k=cell+float(i), r=h1(k+4.7); float xs=(k+r)*21.; float s=h1(k*3.1)>.42?uK.w:-uK.w; float L=(10.+34.*h1(k*7.7))*exp(-abs(xs)/150.);
      vec2 a0=vec2(xs,(n1(xs*.13+9.)-.5)*4.2), b0=a0+vec2((h1(k*2.3)-.5)*1.5,s)*L*.55, c0=b0+vec2((h1(k*5.9)-.5)*1.9,s)*L*.45;
      float q=min(seg(vec2(x,dy),a0,b0),seg(vec2(x,dy),b0,c0)); fine+=.55/(1.+q*q*9.)*step(6.,L); }
    fine*=on*exp(-abs(x)/190.);
    float down=dy*uK.w; float ray=pow(n1((x-dy*.22)*.085+3.),2.)*.75+pow(n1((x+dy*.12)*.21+8.),3.)*.5+.12;
    float spill=ray*exp(-max(down,0.)/58.)*smoothstep(-5.,3.,down)*exp(-abs(x)/(18.+30.*uK.y+max(down,0.)*.25))*on*smoothstep(172.,90.,down);
    c+=mix(PALE,vec3(1),.3)*fine*(.06+1.35*lit)+mix(ICE,PALE,.35)*spill*lit*1.7; }
  o=vec4(c*ends*uL.w,0.); }`];
  /* ---- the mock-up: volumes of light. five faces of a box, seen from the front */
  S.vol = [COMMON + `
in vec3 v; in vec3 fn; uniform vec4 uBox; uniform float uVd; out vec3 vP; out vec3 vN; void main(){ vN=fn; vec3 u=v*.5+.5; vP=vec3(mix(uBox.x,uBox.z,u.x),mix(uBox.y,uBox.w,u.y),-uVd*(1.-u.z)); gl_Position=proj(vP); }`, COMMON + `
in vec3 vP; in vec3 vN; out vec4 o; uniform vec4 uBox; uniform vec4 uV; uniform float uVd; // uV: kind (0 risk, 1 reward), strength, y of entry, solid
void main(){ vec2 sz=uBox.zw-uBox.xy; vec2 u=(vP.xy-uBox.xy)/sz; float d=-vP.z/uVd; float far=clamp(abs(vP.y-uV.z)/max(abs(sz.y),1.),0.,1.);
  vec2 fu=abs(vN.y)>.5?vec2(u.x,d):abs(vN.x)>.5?vec2(d,u.y):u, fw=fwidth(fu)*1.6+1e-6, fe=smoothstep(vec2(0),fw,min(fu,1.-fu)); float soft=fe.x*fe.y;
  float right=1.-smoothstep(.55,1.,u.x)*.75; vec3 c; float a;
  if(uV.x<.5){ float s=fbm(vec2(vP.x*.017+uT*.05,vP.y*.024-uT*.035+vP.z*.03)); s=smoothstep(.25,.85,s); c=mix(vec3(.12,.04,.40),vec3(.36,.17,.90),s*s); a=(.07+.42*s*s)*(.6+.5*far); }
  else { float s=fbm(vec2(vP.x*.010-uT*.03,vP.y*.006+vP.z*.02)); c=mix(vec3(.02,.13,.40),vec3(.14,.52,1.),far); a=(.035+.16*far*far)*(.55+.9*s); }
  float e=0.; if(vN.z>.5){ vec2 q=min(vP.xy-uBox.xy,uBox.zw-vP.xy); q=abs(q); float t=vP.y<vP.y?0.:min(q.y,q.x+(vP.x>uBox.z-40.?50.:0.)); e=smoothstep(1.1,.2,t)*.42; a*=.42; }
  else if(abs(vN.y)>.5) a*=1.5*(1.-d*.5); else if(abs(vN.x)>.5) a*=.9; else a*=.75;
  vec3 lc=uV.x<.5?LAV:ICE; o=vec4((c*a*(.45+.75*uV.w)+lc*e*(.35+.65*uV.w))*uV.y*right*soft,.4*uV.y*soft); }`];
  /* the case: a thick cut-glass block around the plan. Its inner edge is the exact price; the bevel stands outside it and bends what is behind */
  S.case = [COMMON + `
in vec2 p; uniform vec4 uBox; out vec3 vP; const float BV=9.; void main(){ vec2 u=p*.5+.5; vP=vec3(mix(uBox.x-BV,uBox.z+BV,u.x),mix(uBox.y-BV,uBox.w+BV,u.y),0.); gl_Position=proj(vP); }`, COMMON + `
in vec3 vP; out vec4 o; uniform sampler2D uB; uniform vec4 uBox; uniform vec4 uV; uniform float uWon; const float BV=9.; // uWon: seconds since the goal was hit, <0 none   uV: strength, sweep, y of entry, long 1 / short -1
void main(){ vec2 uv=gl_FragCoord.xy/(uWH*uDpr), sz=uBox.zw-uBox.xy, mid=(uBox.xy+uBox.zw)*.5; vec2 c=max(abs(vP.xy-mid)-sz*.5,0.); float r=length(c), aa=.7/uDpr; vec2 u=(vP.xy-uBox.xy)/sz;
  bool risk=(vP.y-uV.z)*uV.w>0.; vec3 tint=risk?LAV:PALE, deep=risk?VIO:ICE; float right=1.-smoothstep(.45,1.,u.x)*.55;
  float g=(vP.x-uBox.x)+(vP.y-uBox.y)*.32, W=sz.x+sz.y*.32, gc=mix(-90.,W+90.,fract(uV.y)); float sw=exp(-pow((g-gc)/24.,2.))+.55*exp(-pow((g-gc-46.)/5.,2.));   // one slow sweep of the softbox
  float run=0.,wave=0.; if(uWon>=0.){ float yt=uV.w>0.?uBox.y:uBox.w, dt=abs(vP.y-yt), dr=max(uBox.z-vP.x,0.); vec4 e=vec4(dt,dr,abs(vP.x-uBox.x),abs(sz.y-dt)); float m4=min(min(e.x,e.y),min(e.z,e.w));   // the goal: light leaves the point that was hit, runs both ways round the edge and meets on the far side
    float s=m4==e.x?dr:m4==e.y?dt:m4==e.z?sz.x+dt:sz.y+dr, h=clamp(uWon/2.8,0.,1.); h=h*h*(3.-2.*h)*(sz.x+sz.y+30.); float q=h-s, out_=1.-smoothstep(3.6,6.5,uWon);
    run=((q>0.?exp(-q/90.):exp(-q*q/90.))+.22*step(0.,q))*out_; float rr=length(vP.xy-vec2(uBox.z,yt))-uWon*150.; wave=(exp(-pow(rr/16.,2.))+.5*exp(-pow((rr+44.)/10.,2.)))*exp(-uWon*.55)*smoothstep(0.,.3,uWon); }   // and one ring crosses the glass
  if(r<=0.){ float in_=min(min(vP.x-uBox.x,uBox.z-vP.x),min(vP.y-uBox.y,uBox.w-vP.y)); o=vec4((mix(deep,tint,.6)*sw*.050+deep*exp(-in_/7.)*(.10+.9*run)+mix(deep,tint,.5)*wave*.22)*right*uV.x,0.); return; }
  vec2 d=c/r*sign(vP.xy-mid); float k=clamp(r/BV,0.,1.), a=smoothstep(BV,BV-2.*aa-.2,r); vec2 of=-d*(7.+20.*k*k)/uWH; of.y=-of.y;
  vec3 b=vec3(texture(uB,uv+of*.93).r,texture(uB,uv+of).g,texture(uB,uv+of*1.08).b);                  // the bent view, colours a hair apart
  float li=max(dot(d,normalize(vec2(-.55,-.83))),0.), lo=max(dot(d,normalize(vec2(.7,.7))),0.), f=.20+.85*li*li+.42*lo*lo;
  vec3 col=b*mix(vec3(1.),tint,.35)*.95+deep*(.05+.10*f)*(1.-.5*k)+tint*sw*.16;
  col+=tint*f*(smoothstep(1.3+aa,.2,BV-.6-r)*1.05+smoothstep(1.1,.2,abs(r-.7))*.55);                  // two bright cuts: the outer rim and the inner edge
  col+=vec3(.9,.96,1.)*smoothstep(.42,.5,k)*smoothstep(.68,.6,k)*f*.10;
  col+=mix(tint,vec3(1),.4)*run*(.25+1.5*smoothstep(.75,0.,abs(k-.5)*2.));
  float m=a*uV.x*mix(1.,.55,1.-right); o=vec4(col*m,m); }`];
  /* the entry: a thin bright plane */
  S.plane = [COMMON + `
in vec2 p; uniform vec4 uL; uniform float uSd; uniform int uUp; out vec3 vP; out vec2 q; void main(){ q=p*.5+.5; vP=uUp==0?vec3(mix(uL.x,uL.y,q.x),uL.z,-uSd*(1.-q.y)):vec3(mix(uL.x,uL.y,q.x),uL.z+p.y*9.,0.); gl_Position=proj(vP); }`, COMMON + `
in vec3 vP; in vec2 q; out vec4 o; uniform vec4 uL; uniform int uUp; uniform float uSolid; void main(){ float en=smoothstep(uL.y,uL.y-70.,vP.x)*.8+.2, st=smoothstep(uL.x-1.,uL.x+6.,vP.x); float dy=abs(vP.y-uL.z), a;
  if(uUp==0) a=(.10+.26*q.y*q.y)*(.5+.5*uSolid); else { a=smoothstep(1.15,.35,dy)*(1.+.9*uSolid)+exp(-dy*.9)*.22; }
  if(uSolid<.5&&uUp==1) a*=.35+.65*step(.42,fract(vP.x/9.));
  o=vec4(mix(PALE,vec3(1),.35)*a*en*st*uL.w,0.); }`];
  /* paths of light */
  S.path = [COMMON + `
in vec4 a; in vec2 b; uniform float uWd; out vec2 q; out vec3 vP; void main(){ vP=vec3(a.xy+a.zw*b.y*uWd,-1.); q=vec2(b.x,b.y); gl_Position=proj(vP); }`, COMMON + `
in vec2 q; in vec3 vP; out vec4 o; uniform vec4 uP; uniform vec3 uCol; uniform float uWd,uLen,uTk; // uTk: thickness   uP: drawn to 0..1, run light 0..1 (<0 none), strength, dashed
void main(){ float d=abs(q.y)*uWd; float on=smoothstep(uP.x+.004,uP.x-.004,q.x); float core=smoothstep(.55+.7*uTk,max(.35,.8*uTk-.45),d), halo=exp(-d*.42)*.20;
  float dash=uP.w>.5?.25+.75*smoothstep(.38,.46,abs(fract(q.x*uLen/11.)-.5)*1.7):1.; float s=core*.62*dash+halo*(uP.w>.5?.5:1.);
  float tip=exp(-pow((q.x-uP.x)*uLen/9.,2.))*step(uP.x,.995)*step(.005,uP.x); s+=tip*(core*1.6+halo*2.);
  if(uP.y>=0.){ float g=(uP.y-q.x)*uLen; float run=g>0.?exp(-g/46.):exp(-g*g/14.); s+=run*(core*1.5+halo*2.4); }
  o=vec4(mix(uCol,vec3(1),core*.35)*s*on*uP.z,0.); }`];
  S.dot = [COMMON + `
in vec2 p; uniform vec4 uDt; out vec2 q; void main(){ q=p*uDt.z*4.; gl_Position=proj(vec3(uDt.xy+q,0.)); }`, COMMON + `
in vec2 q; out vec4 o; uniform vec4 uDt; uniform vec3 uCol; void main(){ float d=length(q); float r=uDt.z; o=vec4((mix(uCol,vec3(1),.6)*smoothstep(r+.6,r-.6,d)*1.4+uCol*exp(-d/r*.95)*.5)*uDt.w,0.); }`];
  /* ---- finishing */
  S.copy = [FS_QUAD, COMMON + `in vec2 uv; out vec4 o; uniform sampler2D uB; void main(){ o=texture(uB,uv); }`];
  S.down = [FS_QUAD, COMMON + `in vec2 uv; out vec4 o; uniform sampler2D uB; uniform vec2 uPx; uniform float uTh; void main(){ vec3 c=vec3(0); for(int i=0;i<4;i++){ vec2 k=vec2(i&1,i>>1)*2.-1.; vec3 s=min(texture(uB,uv+k*uPx).rgb,vec3(6.)); float l=max(s.r,max(s.g,s.b)); s*=uTh>0.?smoothstep(uTh,uTh*3.,l):1.; c+=s; } o=vec4(c*.25,1.); }`];
  S.up = [FS_QUAD, COMMON + `in vec2 uv; out vec4 o; uniform sampler2D uB; uniform vec2 uPx; uniform float uAmt; void main(){ vec3 c=texture(uB,uv).rgb*4.; for(int i=0;i<4;i++){ vec2 k=vec2(i&1,i>>1)*2.-1.; c+=texture(uB,uv+k*uPx).rgb*2.; vec2 j=i<2?vec2(float(i)*2.-1.,0):vec2(0,float(i)*2.-5.); c+=texture(uB,uv+j*uPx).rgb; } o=vec4(c/16.*uAmt,0.); }`];
  S.dof = [FS_QUAD, COMMON + `in vec2 uv; out vec4 o; uniform sampler2D uB; void main(){ vec4 c=texture(uB,uv);
    if(uDof>.02){ vec3 s=c.rgb; float w=1.; vec2 px=1./(uWH*uDpr); float a=0.; float rad=4.6*uDpr*uDof;
      for(int i=1;i<=24;i++){ float f=float(i); float r=sqrt(f/24.)*rad; float th=f*2.39996+a; vec4 t=texture(uB,uv+vec2(cos(th),sin(th))*r*px); float k=smoothstep(r-1.5,r+1.5,min(t.a,max(c.a,t.a))*4.6*uDpr*(t.a>c.a+.1?.8:1.)); k*=c.a>.02||t.a>.02?1.:0.; s+=t.rgb*k; w+=k; } c.rgb=s/w; }
    o=vec4(c.rgb,c.a); }`];
  S.final = [FS_QUAD, COMMON + `in vec2 uv; out vec4 o; uniform sampler2D uB,uG; uniform int uDebug; void main(){ vec4 c=texture(uB,uv);
    if(uDebug==1){ o=vec4(c.rgb,1); return; }
    vec3 x=c.rgb+texture(uG,uv).rgb*.55; vec2 v=uv-.5; x*=1.-dot(v,v)*.45;
    x=(x*(2.4*x+.10))/(x*(2.15*x+.66)+.13);                       // film curve: deep blacks, soft shoulder
    x=pow(clamp(x,0.,1.),vec3(1./2.2)); x+=(h2(gl_FragCoord.xy+fract(uT)*61.)-.5)*(1.6/255.); o=vec4(x,1.); }`];

  const cube = (() => { const f = [], add = (n, a, b, c, d) => { for (const p of [a, b, c, a, c, d]) f.push(...p, ...n); };
    add([0, 0, 1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]); add([-1, 0, 0], [-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]); add([1, 0, 0], [1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 1]);
    add([0, -1, 0], [-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]); add([0, 1, 0], [-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]); add([0, 0, -1], [1, -1, -1], [-1, -1, -1], [-1, 1, -1], [1, 1, -1]); return new Float32Array(f); })();

  class Renderer {
    constructor(cv) {
      const gl = this.gl = cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!gl) throw new Error('WebGL2 is not available'); this.cv = cv;
      this.hdr = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float'); gl.getExtension('OES_texture_float_linear');
      this.P = {}; const jobs = Object.keys(S).map(k => [k, this._start(S[k][0], S[k][1])]); for (const [k, j] of jobs) this.P[k] = this._finish(k, j);
      this.quad = this._buf(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])); this.cube = this._buf(cube); this.inst = gl.createBuffer(); this.pathB = gl.createBuffer();
      this.vq = {}; for (const k in this.P) { const p = this.P[k]; const va = this.vq[k] = gl.createVertexArray(); gl.bindVertexArray(va);
        const at = (n, b, s, st, of, dv) => { const l = gl.getAttribLocation(p.p, n); if (l < 0) return; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, s, gl.FLOAT, false, st, of); if (dv) gl.vertexAttribDivisor(l, 1); };
        if (k === 'bar' || k === 'vol') { at('v', this.cube, 3, 24, 0); at('fn', this.cube, 3, 24, 12); if (k === 'bar') { at('a0', this.inst, 4, 32, 0, 1); at('a1', this.inst, 4, 32, 16, 1); } }
        else if (k === 'path') { at('a', this.pathB, 4, 24, 0); at('b', this.pathB, 2, 24, 16); } else at('p', this.quad, 2, 0, 0); }
      this.prof = gl.createTexture(); this.T = {}; this.debug = 0;
    }
    _buf(d) { const gl = this.gl, b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); return b; }
    _start(vs, fs) { const gl = this.gl, p = gl.createProgram(), sh = []; [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(([t, s]) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); sh.push(h); }); gl.linkProgram(p); return { p, sh }; }
    _finish(k, { p, sh }) { const gl = this.gl; if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(k + ': ' + sh.map(h => gl.getShaderInfoLog(h)).join('\n') + gl.getProgramInfoLog(p));
      const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = [gl.getUniformLocation(p, a.name), a.type]; } return { p, u }; }
    _tex(w, h, ms, depth) { const gl = this.gl, f = gl.createFramebuffer(), r = { f, w, h }, IF = this.hdr ? gl.RGBA16F : gl.RGBA8; gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      if (ms) { r.r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r.r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, ms, IF, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, r.r); }
      else { r.t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, r.t); gl.texStorage2D(gl.TEXTURE_2D, 1, IF, w, h); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, r.t, 0); }
      if (depth) { r.d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r.d); ms ? gl.renderbufferStorageMultisample(gl.RENDERBUFFER, ms, gl.DEPTH_COMPONENT24, w, h) : gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r.d); }
      return r; }
    size(w, h, dpr) { if (this.w === w && this.h === h && this.dpr === dpr) return; Object.assign(this, { w, h, dpr }); const gl = this.gl; for (const k in this.T) { const r = this.T[k]; gl.deleteFramebuffer(r.f); r.t && gl.deleteTexture(r.t); r.r && gl.deleteRenderbuffer(r.r); r.d && gl.deleteRenderbuffer(r.d); }
      const W = this.cv.width = Math.round(w * dpr), H = this.cv.height = Math.round(h * dpr); this.T = { back: this._tex(W, H), refl: this._tex(W >> 1, H >> 1, 0, true), ms: this._tex(W, H, Math.min(4, gl.getParameter(gl.MAX_SAMPLES)), true), main: this._tex(W, H), sharp: this._tex(W, H), r1: this._tex(W >> 2, H >> 2), r2: this._tex(W >> 3, H >> 3), r3: this._tex(W >> 4, H >> 4) };
      for (let i = 0; i < 5; i++) this.T['b' + i] = this._tex(Math.max(2, W >> (i + 1)), Math.max(2, H >> (i + 1))); }
    use(k, un) { const gl = this.gl, P = this.P[k]; gl.useProgram(P.p); gl.bindVertexArray(this.vq[k]); let unit = 0; const set = (n, v) => { const u = P.u[n]; if (!u || v == null) return; switch (u[1]) {
      case gl.FLOAT: gl.uniform1f(u[0], v); break; case gl.INT: gl.uniform1i(u[0], v); break; case gl.FLOAT_VEC2: gl.uniform2fv(u[0], v); break; case gl.FLOAT_VEC3: gl.uniform3fv(u[0], v); break; case gl.FLOAT_VEC4: gl.uniform4fv(u[0], v); break; case gl.FLOAT_MAT3: gl.uniformMatrix3fv(u[0], false, v); break;
      case gl.SAMPLER_2D: gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, v); gl.uniform1i(u[0], unit++); } }; for (const n in this.U) set(n, this.U[n]); for (const n in un) set(n, un[n]); }
    to(r, clear) { const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, r ? r.f : null); gl.viewport(0, 0, r ? r.w : this.cv.width, r ? r.h : this.cv.height); if (clear) { gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | (r && r.d ? gl.DEPTH_BUFFER_BIT : 0)); } }
    q(k, un) { this.use(k, un); this.gl.drawArrays(this.gl.TRIANGLE_STRIP, 0, 4); }
    setProfile(arr) { const gl = this.gl; let m = 1; for (const v of arr) m = Math.max(m, v); const n = Float32Array.from(arr, v => v / m); gl.bindTexture(gl.TEXTURE_2D, this.prof); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, n.length, 1, 0, gl.RED, gl.FLOAT, n); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); }
    path(P, wd) { const n = P.length, d = new Float32Array(n * 12); let L = 0; const s = [0]; for (let i = 1; i < n; i++) s.push(L += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
      for (let i = 0; i < n; i++) { const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l; for (let k = 0; k < 2; k++) d.set([P[i][0], P[i][1], nx, ny, L ? s[i] / L : 0, k * 2 - 1], (i * 2 + k) * 6); }
      const gl = this.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.pathB); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW); return { n: n * 2, L }; }
    /* f: everything for one frame, in plot-centred pixels */
    draw(f) {
      const gl = this.gl, T = this.T, dbg = this.debug, c = f.cam;
      this.U = { uWH: [this.w, this.h], uC: c.c, uD: c.D, uT: f.time % 1000, uFloor: f.floor, uR: c.R, uF: c.F, uF2: c.F2, uDof: dbg ? 0 : c.dof, uDpr: this.dpr, uMirror: 0, uDebug: dbg ? 1 : 0, uDepth: f.depth, uProf: this.prof };
      const nb = f.bars.length / 8; gl.bindBuffer(gl.ARRAY_BUFFER, this.inst); gl.bufferData(gl.ARRAY_BUFFER, f.bars, gl.DYNAMIC_DRAW);
      const add = () => { gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ZERO, gl.ONE); };
      gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.depthFunc(gl.LEQUAL);
      // 1 the mirror image
      this.to(T.refl, true); gl.enable(gl.DEPTH_TEST); this.use('bar', { uMirror: .42, uB: T.b4.t }); this.U.uMirror = 0; if (nb) gl.drawArraysInstanced(gl.TRIANGLES, 0, 30, nb); gl.disable(gl.DEPTH_TEST);
      { let a = T.refl; for (const k of ['r1', 'r2', 'r3']) { this.to(T[k]); this.q('down', { uB: a.t, uPx: [1 / a.w, 1 / a.h], uTh: 0 }); a = T[k]; } }
      // 2 what stands behind the glass
      this.to(T.back); this.q('back'); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE);
      this.q('floor', { uB: T.r1.t, uR1: T.r2.t, uR2: T.r3.t });
      if (!dbg) this.q('relief', { uBox: f.relief.box, uZ: 130, uPM: f.relief.pm, uW: f.relief.w, uShow: f.relief.show });
      add(); gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ZERO, gl.ONE_MINUS_SRC_ALPHA);
      for (const v of f.vols) { this.use('vol', { uBox: v.box, uV: v.v, uVd: 64 }); gl.drawArrays(gl.TRIANGLES, 0, 36); }
      add(); const half = l => [l.L[0], l.L[1], l.L[2], l.L[3] * .5];
      if (dbg !== 2) for (const l of f.levels) { if (!dbg) this.q('sheet', { uL: l.L, uK: l.K, uM: l.M, uSd: 46 }); this.q('edge', { uL: half(l), uK: l.K, uM: l.M }); }
      for (const p of f.planes) this.q('plane', { uL: p.L, uSd: 64, uUp: 0, uSolid: p.solid });
      // 3 the glass itself
      gl.disable(gl.BLEND); this.to(T.ms, true); this.q('copy', { uB: T.back.t }); gl.enable(gl.DEPTH_TEST); this.use('bar', { uB: T.back.t }); if (nb) gl.drawArraysInstanced(gl.TRIANGLES, 0, 30, nb);
      gl.disable(gl.DEPTH_TEST);
      gl.disable(gl.BLEND); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.ms.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.main.f); gl.blitFramebuffer(0, 0, T.main.w, T.main.h, 0, 0, T.main.w, T.main.h, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
      // 4 the lens, then everything drawn in light stays sharp
      this.to(T.sharp); this.q('dof', { uB: T.main.t }); add(); if (dbg !== 2) for (const l of f.levels) this.q('edge', { uL: half(l), uK: l.K, uM: l.M });
      if (!dbg) { gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); for (const k of f.cases || []) this.q('case', { uB: T.main.t, uBox: k.box, uV: k.v, uWon: k.won }); add(); for (const p of f.planes) this.q('plane', { uL: p.L, uSd: 64, uUp: 1, uSolid: p.solid });
        for (const p of f.paths) { const b = this.path(p.pts, p.w); this.use('path', { uP: p.P, uCol: p.col, uWd: p.w, uLen: b.L, uTk: p.k || 1 }); gl.drawArrays(gl.TRIANGLE_STRIP, 0, b.n); }
        for (const d of f.dots) this.q('dot', { uDt: d.d, uCol: d.col }); }
      gl.disable(gl.BLEND);
      // 5 bloom, then the film
      let s = T.sharp; for (let i = 0; i < 5; i++) { const d = T['b' + i]; this.to(d); this.q('down', { uB: s.t, uPx: [.5 / s.w * 1.0, .5 / s.h * 1.0].map(v => v * 2), uTh: i ? 0 : .32 }); s = d; }
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); for (let i = 4; i > 0; i--) { const d = T['b' + (i - 1)]; this.to(d); this.q('up', { uB: T['b' + i].t, uPx: [1 / T['b' + i].w, 1 / T['b' + i].h], uAmt: .62 }); } gl.disable(gl.BLEND);
      this.to(null); this.q('final', { uB: T.sharp.t, uG: T.b0.t });
    }
  }
  G.Renderer = Renderer;
})(window.Glass = window.Glass || {});
