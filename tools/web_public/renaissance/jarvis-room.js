/* THE COMMAND ROOM, the engine (owner's pick 2026-12-25: research/design/jarvis-1225/room/). You stand in a dark round room: a machine of light rings
 * around a glass core floats in the middle, curved glass monitors hang around it, the floor mirrors them. The one you ask about flies to you and unfolds.
 * Raw WebGL2, no library, no network except the one still picture for phones without WebGL. Plain script or import(): both give window.ROOM.
 *
 *   ROOM.mount(canvas, opts) -> room
 *     opts.still            one still picture per change, no loop (reduced motion does this by itself)
 *     opts.mini             only the machine (no room, no monitors), for a small canvas
 *     opts.slice            a wide, short canvas (about 402x270): the machine in the middle, monitors at its sides, no floor
 *     opts.onTap(id|null)   a monitor was tapped (null = beside the front one). Without it a tap brings the monitor by itself
 *     opts.onReady()        the first picture is on the glass          opts.wake: false = skip the opening (it plays once per app open anyway)
 *   room.set('idle'|'listen'|'think'|'answer'|'speak'|'alert')        eased, any order, any time
 *   room.level(0..1)        the microphone or his voice. Listening without a level stays calm: it never pretends to hear
 *   room.screens([{ id, name, draw(ctx, w, h, t, data), data, float?(kit, w, h, t, data), reads? }])
 *     the monitors, the most important first (9 at most: six in view, three when he looks around). t runs 0..1 while the front one draws itself.
 *     INK: red = pale ice, in front; green = a dim ice grid behind the glass; blue = violet. Draw 'lighter' on black. window.ROOM.ink has the helpers
 *   room.focus(id|null, visual?)   that monitor flies to him and unfolds; `visual` = jarvis/visuals.js shape, drawn by ROOM.paint (jarvis-screens.js).
 *     kind 'path' becomes the climb: glass steps from the start to the goal with the light on where he is
 *     Without `visual` a monitor may bring its own (screens[].visual); null = its plain picture
 *   room.read(id|text|null) the monitor being read lights up; the room also hears window 'jarvis:step' { text, page }
 *   room.space({ top, bottom })    CSS px of the canvas kept free for the page's own words and field
 *   room.rect() -> { x, y, w, h }  where the front monitor is (or will be), in viewport px
 *   room.stop() room.start() room.lost room.state room.front room.stats      events on the canvas: 'room:lost', 'room:back'
 * Black, ice, violet only. No flashing, no shaking. 30 frames a second at rest, stops when hidden or off screen, resolution follows the phone's speed.
 * Test: tests/test_jarvis_room.cjs */
(() => {
'use strict';
const HERE = (() => { try { return new URL('.', document.currentScript ? document.currentScript.src : document.baseURI).href; } catch (_) { return ''; } })();
const STATES = ['idle', 'listen', 'think', 'answer', 'speak', 'alert'];
const lerp = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), ss = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const FONT = '-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display",Inter,system-ui,sans-serif';
// ---------------------------------------------------------------- shaders (the picked look; monitors fold in thirds and turn whiter in front)
const H=`#version 300 es
precision highp float;precision highp sampler2D;
uniform mat4 uPV;uniform vec3 uCam;uniform float uT,uMir,uFl,uK,uRf,uF,uD;uniform vec2 uRes;
const vec3 ICE=vec3(.22,.60,1.),PALE=vec3(.62,.86,1.),VIO=vec3(.30,.13,1.);
`;
const VC=`vec4 PR(vec3 w){if(uMir>.5)w.y=2.*uFl-w.y;return uPV*vec4(w,1.);}
`,FC=`out vec4 o;vec3 CL(){return uMir>.5?vec3(uCam.x,2.*uFl-uCam.y,uCam.z):uCam;}
float RF(vec3 w){return uMir>.5?uRf*exp(-max(w.y-uFl,0.)*.55):1.;}
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 HU(float h){return h<0.?mix(ICE,vec3(.82,.95,1.),-h):h<1.?mix(ICE,VIO,h):mix(VIO,PALE,h-1.);}
// two soft boxes and a strip, the only lamps in the room
float lamps(vec3 r){float a=smoothstep(.80,.97,dot(r,normalize(vec3(-.62,.62,.48)))),b=smoothstep(.88,.985,dot(r,normalize(vec3(.86,.22,.46)))),c=smoothstep(.93,.99,dot(r,normalize(vec3(.1,-.7,.7))));return a+.6*b+.35*c;}
`;
const QV=`#version 300 es
precision highp float;out vec2 u;void main(){u=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(u*2.-1.,0.,1.);}`;
// room air + wall
const BG_F=H+FC+`in vec2 u;uniform vec2 uBc;uniform vec4 uGl;// glow: core, room, x, y
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
void main(){vec2 q=(u-uBc)*vec2(uRes.x/uRes.y,1.);float d=length(q);vec3 c=vec3(.0002,.0003,.0007);
 float m=vn(q*3.+vec2(uT*.018,-uT*.012))*.6+vn(q*7.-vec2(uT*.02,uT*.01))*.4;
 c+=vec3(.0055,.0085,.030)*exp(-d*6.2)*uGl.x*(.45+1.1*m);c+=vec3(.0004,.0007,.0028)*exp(-d*2.3)*uGl.y*(.2+1.5*m);
 o=vec4(c*uK,1.);}`;
// glass panels on the curved wall
const PN_V=H+VC+`layout(location=0)in vec2 g;uniform vec4 uA,uB;uniform vec2 uFo;uniform vec3 uF0,uF1,uF2;out vec2 l;out vec3 w,N,T,U;
void main(){vec2 h=uA.zw,m=vec2(.34);l=g*(h+m);float ct=cos(uB.y),st=sin(uB.y),a=uA.x+l.x/uB.x,r=uB.x-l.y*st;
 vec3 p=vec3(sin(a)*r,uA.y+l.y*ct,-cos(a)*r),n=vec3(-sin(a)*ct,-st,cos(a)*ct),t=vec3(cos(a),0.,sin(a));
 float f=uB.z,th=h.x/3.,dx=max(abs(l.x)-th,0.),sg=sign(l.x),cf=cos(uFo.x),sf=sin(uFo.x);vec3 fn=normalize(cross(uF1,uF2)),fx=normalize(uF1);vec3 q=uF0+uF1*(sg*(min(abs(l.x),th)+dx*cf))+uF2*l.y-fn*dx*sf*length(uF1);if(dx>0.)fn=normalize(fn*cf+fx*sg*sf);p=mix(p,q,f);p.z+=sin(f*3.14159)*.55;N=normalize(mix(n,fn,f));T=normalize(mix(t,normalize(uF1),f));U=cross(N,T);w=p;gl_Position=PR(p);}`;
const PN_F=H+FC+`in vec2 l;in vec3 w,N,T,U;uniform vec4 uA,uB,uL;uniform vec2 uFo;uniform sampler2D uX;// uL: gain, read(0..1), scan x, blur
float sd(vec2 p,vec2 h,float r){vec2 q=abs(p)-h+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
vec4 tx(vec2 p){vec2 h=uA.zw,c=p/(2.*h)+.5;vec2 e=smoothstep(vec2(0.),vec2(.01),c)*smoothstep(vec2(1.),vec2(.99),c);vec4 q;if(uL.w>.35){vec2 k=vec2(.0016)*exp2(uL.w)*vec2(1.,h.x/h.y);q=(texture(uX,c+k,uL.w)+texture(uX,c-k,uL.w)+texture(uX,c+vec2(k.x,-k.y),uL.w)+texture(uX,c-vec2(k.x,-k.y),uL.w))*.17+texture(uX,c,uL.w)*.32;}else q=texture(uX,c,uL.w);return q*e.x*e.y;}
void main(){vec2 h=uA.zw;vec3 v=normalize(CL()-w),n=normalize(N),t=normalize(T),b=normalize(U);vec3 vt=vec3(dot(v,t),dot(v,b),dot(v,n));float nv=max(abs(vt.z),.05);
 vec2 sh=vt.xy/max(nv,.3);float px=length(fwidth(l))*.72*(1.+uL.w*1.6);float s=sd(l,h,.075),s2=sd(l-sh*-.045,h,.075);
 float in_=1.-smoothstep(-px,px,s);float rd=uL.y,gn=uL.x;
 float e=1.-smoothstep(.1*px,.0022+1.05*px,abs(s));float e2=(1.-smoothstep(.1*px,.0015+1.05*px,abs(s2)))*in_;e/=1.+uL.w*2.2;e2/=1.+uL.w*2.2;
 float ang=atan(l.y/h.y,l.x/h.x);float run=.5+.5*cos(ang-2.2-uT*.10-uA.x*2.);run*=run*run;
 sh*=1.-.75*uB.z;vec4 L0=tx(l-sh*.02),L1=tx(l+sh*.13),L2=tx(l-sh*.07);
 float R=L0.r,G=L1.g,B=L2.b;
 float sc=exp(-pow((l.x-uL.z)*5.5,2.))*rd;
 vec3 c=vec3(0.);float k=gn*(1.+1.5*rd+2.6*sc)*uFo.y,fr0=uB.z;
 c+=mix(ICE,PALE,.40+.4*max(rd,fr0))*R*k*(.74+.10*fr0)+vec3(.55,.60,.62)*R*R*k*fr0;c+=ICE*G*k*.16;c+=mix(VIO,vec3(.45,.30,1.),.4)*B*k*1.15;
 float fr=pow(1.-nv,3.);vec3 r=reflect(-v,n);float sheen=smoothstep(-.9,1.1,l.x/h.x*.7+l.y/h.y)*.55+.45*smoothstep(.02,.0,abs(l.x/h.x*.55+l.y/h.y-.62)-.16);
 c+=(vec3(.006,.013,.034)*sheen*(1.+2.*rd)+ICE*fr*.05+vec3(.05,.12,.26)*lamps(r)*.35+ICE*sc*.035)*in_*(.35+.65*gn);
 c+=mix(ICE,PALE,.25+.6*max(run,rd))*e*(.085+.60*run)*(.40+.50*gn+1.5*rd);c+=ICE*e2*(.03+.16*run)*(.4+.6*gn+rd);
 float gl=exp(-max(s,0.)*7.5)*smoothstep(.34,.10,s)*(1.-in_);c+=mix(VIO,ICE,.62)*gl*(.003+.009*gn+.060*rd);
 float edge=exp(-abs(min(s,0.))*9.)*in_;c+=ICE*edge*(.006+.040*rd)*gn;
 float a=in_*mix(.72,.94,uB.z)*uB.w;float f=RF(w)*uK*uB.w;o=vec4(c*f,a*(uMir>.5?0.:1.)*min(uK*2.,1.));}`;
// the machine: every ring is a machined band
const BD_V=H+VC+`layout(location=0)in vec4 a0;layout(location=1)in vec4 a1;layout(location=2)in vec4 a2;layout(location=3)in vec4 a3;
uniform mat3 uG[5];uniform vec3 uC,uC2;uniform float uS,uOp,uSp,uAr;uniform float uVw[8];uniform vec4 uGa;out float x,v,rr;out vec3 w,N;flat out vec4 p1,p2;flat out float fl,sg,dw;out vec2 lp;
void main(){int i=gl_VertexID;float t=float(i>>1)/160.;v=float(i&1);{float wd=length(vec2(a0.z-a0.x,a0.w-a0.y));float m=2.2*uD*(uPV*vec4(uC,1.)).w/uF/((int(a3.x+.5)>2?1.:uS)*max(wd,1e-4));v=a1.x>6.5&&a1.x<7.5||a1.x>8.5?v:mix(-m,1.+m,v);}int g=int(a3.x+.5);bool day=g==4;if(day)t*=uAr;
 x=a3.y+t*a3.z;float an=x*6.2831853+a2.z*uSp;float r=mix(a0.x,a0.z,v),z=mix(a0.y,a0.w,v);float vw=uVw[int(clamp(r*5.2,0.,7.))];
 if(!day&&g!=3){z+=a2.w*uOp*(.92+.30*vw);r*=1.+.045*vw*uOp;}
 vec3 q=vec3(cos(an)*r,sin(an)*r,z);lp=q.xy;rr=r;vec2 d=vec2(a0.z-a0.x,a0.w-a0.y);dw=length(d);d/=max(dw,1e-5);vec3 n=vec3(cos(an)*d.y,sin(an)*d.y,-d.x);
 w=(day||g==3?uC2:uC)+uG[g]*q*(day||g==3?1.:uS);N=uG[g]*n;p1=a1;p2=a2;fl=a3.w;sg=float(g);p2.x*=day?uGa.y:g==3?uGa.z:uGa.x;gl_Position=PR(w);}`;
const BD_F=H+FC+`in float x,v,rr;in vec3 w,N;flat in vec4 p1,p2;flat in float fl,sg,dw;in vec2 lp;uniform sampler2D uX,uY;uniform float uHalf,uVo,uOp,uTh,uDet,uIr;uniform vec3 uC;uniform float uVw[8];
float ln(float d,float px){return 1.-smoothstep(.15,1.45,abs(d)/px);}
void main(){vec3 cm=CL();float zz=dot(w-uC,normalize(uC-cm));if(zz*uHalf<0.)discard;
 float pat=p1.x,cnt=p1.y,mj=p1.z,sd=p1.w;float du=max(fwidth(x),1e-6),dv=max(fwidth(v),1e-6);float c=0.,hot=0.;float iv=smoothstep(-dv*.6,dv*.6,v)*smoothstep(-dv*.6,dv*.6,1.-v);
 float el=max(ln(v,dv*1.15),ln(1.-v,dv*1.15));float thin=min(1.,1.6/ (dv*3.));
 float dens=1.-smoothstep(.22,.55,du*cnt);
 if(pat<.5){c=el*.8;}
 else if(pat<1.5){float f=(fract(x*cnt+.5)-.5)/cnt,id=floor(x*cnt+.5);float M=step(.5,1.-step(.5,mod(id,mj)));float hh=mix(.34,.92,M);float t=ln(f,du*mix(.85,1.2,M))*step(1.-hh,v);c=mix(.16*step(.6,v),t*mix(.55,1.35,M),mix(uDet,1.,0.)*max(dens,M*.7));c+=el*.35*step(.5,v)+el*.10;}
 else if(pat<2.5){float id=floor(x*cnt),f=fract(x*cnt);float g=smoothstep(.10,.10+du*cnt*1.4,f)*smoothstep(.90,.90-du*cnt*1.4,f)*smoothstep(.16,.16+dv*1.4,v)*smoothstep(.84,.84-dv*1.4,v);
  float h=h11(id+sd*7.1),tw=.5+.5*sin(uT*(.35+.5*h)+h*40.);float on=smoothstep(.52,.9,h*.62+tw*.40+.22*uTh);c=g*(.10+.85*on)*dens+(1.-dens)*.22+el*.55;hot=g*on*.18;}
 else if(pat<3.5){float id=floor(x*cnt),f=fract(x*cnt);float a=abs(fract(x*2.+.25)-.5)*2.;float k=a*7.;int i=int(k);float lv=mix(uVw[i],uVw[min(i+1,7)],smoothstep(0.,1.,fract(k)));
  float hgt=.10+.10*sin(id*.61+uT*.5)*sin(id*.23)+uVo*lv*(.55+.35*sin(id*1.7+uT*1.3)*sin(id*.37-uT*.9));float g=1.-smoothstep(.22,.22+du*cnt*1.2,abs(f-.5));c=g*smoothstep(hgt+dv*1.5,hgt,v)*mix(1.,.4,1.-dens)*(.75+.9*uVo*lv);c+=ln(v,dv*1.1)*.45;}
 else if(pat<4.5){c=texture(uX,vec2(-x*cnt,v)).r*uDet*1.15;}
 else if(pat<5.5){float f=fract(x*cnt);c=el*smoothstep(0.,du*cnt*1.5,f-mj)*smoothstep(1.,1.-du*cnt*1.5,f);}
 else if(pat<6.5){ // iris: nine glass blades
  vec2 p=lp;float a=mix(.50,.655,uIr),R=.80;float ac=0.,f=0.;float ps=length(fwidth(p))*.75;for(int i=0;i<9;i++){float q=(float(i)+uIr*1.3)*.6981317;vec2 n=vec2(cos(q),sin(q)),t=vec2(-n.y,n.x);float d=dot(p,n)-a,e=dot(p,t);
   if(e>-a*.364){ac+=ln(d,ps*1.05)*smoothstep(R,.5,length(p));f+=step(0.,d)*exp(-d*9.)*.5;}}
  c=ac*.75+f*.10;c*=smoothstep(R,R-.04,length(p));}
 else if(pat>8.5){o=vec4(0.,0.,0.,uMir>.5?0.:.80*smoothstep(1.40,1.05,rr)*uK);return;}
 else if(pat<7.5){float s=.6+.4*sin(x*6.2831853*31.+1.);c=(1.-v)*(1.-v)*s;c=mix(c,1.,ln(v,dv*2.)*.6);}
 else {vec4 t=texture(uY,vec2(x,v));c=t.r*1.1+el*.75;hot=t.b;c+=t.g*.25;}
 vec3 vv=normalize(cm-w),n=normalize(N);float nv=abs(dot(n,vv));if(dot(n,vv)<0.)n=-n;float fr=pow(1.-nv,3.);float lm=lamps(reflect(-vv,n));
 c*=mix(1.,thin,step(pat,.5)*0.+.0);vec3 col=mix(ICE,VIO,p2.y);vec3 cc=mix(col,PALE,.35*(1.-p2.y));
 vec3 e=cc*c*p2.x+PALE*hot*p2.x*1.4;float back=smoothstep(.25,-.9,-zz)*1.;e*=mix(1.,.42,back);if(pat>.5&&pat<6.5||pat>7.5)e*=max(iv,el);
 e+=(col*(.05+.55*fr)*.30+vec3(.35,.55,1.)*lm*.30)*fl*min(p2.x*1.4,1.)*iv;
 if(pat>6.5&&pat<7.5)e=col*c*p2.x*(.35+1.3*fr);
 float f=RF(w)*uK;float a=fl*.62*iv*(uMir>.5?0.:1.);if(sg>2.5&&sg<3.5)a=0.;o=vec4(e*f,a*min(uK*2.,1.)*min(p2.x*2.,1.));}`;
// glass heart: a lens with etched shells inside, traced per pixel
const SP_V=H+VC+`uniform vec3 uC;uniform float uS;uniform vec3 uRx,uRy;out vec3 w;out vec2 q;void main(){q=vec2(gl_VertexID&1,(gl_VertexID>>1)&1)*2.-1.;w=uC+(uRx*q.x+uRy*q.y)*uS*1.75;gl_Position=PR(w);}`;
const SP_F=H+FC+`in vec3 w;in vec2 q;uniform vec3 uC;uniform float uS,uVo,uOp,uTh,uPw,uDet,uGn;uniform mat3 uSh[3];
float ln(float d,float a){return 1.-smoothstep(.35,1.2,abs(d)/a);}
float shell(vec3 n,int i,float aa){n=uSh[i]*n;float la=asin(clamp(n.y,-1.,1.)),lo=atan(n.z,n.x);float cl=max(cos(la),.05);float r=0.;
 float st=i==0?.3491:i==1?.4488:.6283;float id=floor(la/st+.5),d=la-id*st;float seg=i==0?13.:i==1?10.:7.;float cell=floor(lo/6.2831853*seg+id*3.7);float h=h21(vec2(cell,id+float(i)*17.));
 r+=ln(d,aa)*(.07+.93*step(.58,h));                                   // etched parallels, broken
 float ms=6.2831853/(i==0?36.:i==1?24.:14.);float mi=floor(lo/ms+.5),md=(lo-mi*ms)*cl;float row=floor(la/st);float h2=h21(vec2(mi,row+float(i)*31.));
 r+=ln(md,aa)*step(.83,h2)*step(abs(la),1.25)*.9;                      // meridian links
 float nd=length(vec2(md,d));float h3=h21(vec2(mi+3.,id+float(i)*11.));r+=(1.-smoothstep(aa*1.2,aa*2.6,nd))*step(.72,h3)*(.8+1.2*pow(.5+.5*sin(uT*(.5+h3)+h3*60.),4.));
 r+=ln(abs(la)-.055,aa*1.1)*.8;return r;}
void main(){vec3 cm=CL(),rd=normalize(w-cm),oc=(cm-uC)/uS;float b=dot(oc,rd),c2=max(dot(oc,oc)-b*b,0.),d=sqrt(c2);float R=.46;vec3 c=vec3(0.);float a=0.;float en=.72+.28*uVo+.22*uTh;
 // light in the air around it
 c+=mix(VIO,ICE,.45)*exp(-d*3.4)*.055*en*smoothstep(1.75,.9,d);c+=ICE*exp(-max(d-R,0.)*16.)*.055*en*step(R,d);
 float px=uPw/uS;
 float cov=1.-smoothstep(R-px,R+px*.5,d);
 if(d<R){float h=sqrt(R*R-c2);vec3 p=oc+rd*(-b-h),n=p/R;float nv=clamp(dot(n,-rd),0.,1.);vec3 rr=refract(rd,n,.86);vec3 s=vec3(0.);
  for(int i=0;i<3;i++){float r=i==0?.385:i==1?.285:.175;float b2=dot(p,rr),c3=dot(p,p)-b2*b2;if(c3<r*r){float k=sqrt(r*r-c3);float aa=px/r*1.05;float gz=1./max(k/r,.22);
    float f=shell((p+rr*(-b2-k))/r,i,aa*min(gz,2.)),g=shell((p+rr*(-b2+k))/r,i,aa*min(gz,2.));vec3 hc=i==0?mix(VIO,ICE,.45):i==1?ICE:mix(ICE,PALE,.30);s+=hc*(f*.70+g*.10)*(i==0?.42:i==1?.50:.46)*uDet*(.8+.5*uVo+.5*uTh);s+=hc*pow(1.-k/r,3.4)*(i==2?.05:.13);}}
  float bb=dot(p,rr),cc=dot(p,p)-bb*bb;float nu=exp(-cc*700.)*3.4+exp(-cc*110.)*.42;s+=mix(PALE,vec3(1.),exp(-cc*300.))*nu*en;s+=mix(VIO,ICE,.25)*exp(-cc*14.)*.13*en;
  c=s*1.0;float fr=pow(1.-nv,3.2);vec3 re=reflect(rd,n);c+=mix(ICE,PALE,.3)*fr*.55;c+=PALE*(1.-smoothstep(.2*px,1.9*px,abs(R-1.6*px-d)))*.55;c+=vec3(.7,.85,1.)*lamps(re)*(.16+.6*fr);
  float up=smoothstep(.2,1.,re.y);c+=VIO*fr*up*.4;a=.86*cov;}
 float f=RF(w)*uK*uGn;o=vec4(c*f,uMir>.5?0.:a*min(uK*2.,1.));}`;
// glass treads of the climb
const FN_V=H+VC+`layout(location=0)in vec4 e;uniform vec3 uF0,uF1,uF2,uP0,uP1;uniform vec4 uM;uniform vec2 uHs;// uM: fold, lit, fade, tread height
out vec3 w,N;out vec2 fu;out vec2 sz,tu;flat out float s0,mm,fc;
void main(){int id=gl_InstanceID;float n=27.,i=float(26-id),s=(i+.5)/n;float m=clamp(uM.x*1.75-s*.75,0.,1.);m=m*m*(3.-2.*m);
 vec3 c=e.xyz;int f=int(e.w+.5);vec3 dir=normalize(vec3(uP1.x-uP0.x,0.,uP1.z-uP0.z)),nn=vec3(-dir.z,0.,dir.x)*-1.;nn=vec3(-dir.z,0.,dir.x);if(nn.z<0.)nn=-nn;
 float L=length(uP1.xz-uP0.xz)/n;vec3 a=uF0+uF1*((i+c.x)/n*2.-1.)*uHs.x+uF2*(c.y*2.-1.)*uHs.y+normalize(cross(uF1,uF2))*(c.z-1.)*.02;
 vec3 b=mix(uP0,uP1,s)+dir*(c.x-.5)*L*.86+vec3(0.,(c.y-1.)*uM.w,0.)+nn*(c.z-.5)*.46;w=mix(a,b,m);w.z+=sin(m*3.14159)*.25;
 vec3 lx=dir,ly=vec3(0,1,0),lz=nn;N=f==0?lz:f==1?-lz:f==2?-lx:f==3?lx:f==4?ly:-ly;N=normalize(mix(vec3(0,0,1),N,smoothstep(.2,1.,m)));
 fu=f<2?c.xy:f<4?c.zy:c.xz;sz=f<2?vec2(L*.86,uM.w):f<4?vec2(.46,uM.w):vec2(L*.86,.46);tu=vec2((i+c.x)/n,c.y);s0=i;mm=m;fc=float(f);gl_Position=PR(w);}`;
const FN_F=H+FC+`in vec3 w,N;in vec2 fu;in vec2 sz,tu;flat in float s0,mm,fc;uniform sampler2D uX;uniform vec4 uM;
void main(){vec3 v=normalize(CL()-w),n=normalize(N);float nv=dot(n,v);if(nv<0.&&mm>.6)n=-n;nv=abs(nv);vec2 fw=max(fwidth(fu),1e-5);vec2 d=min(fu,1.-fu)/fw;float e=1.-smoothstep(.3,1.35,min(d.x,d.y));
 float litp=uM.y*27.;float L=clamp(litp-s0,0.,1.);float side=fu.x;float lp=fc<1.5||fc>3.5?smoothstep(L+.02,L-.02,fu.x)*step(.001,L):step(.5,L);
 vec3 c=vec3(0.);float fr=pow(1.-nv,3.);float top=fc>3.5&&fc<4.5?1.:0.;
 c+=mix(vec3(.14,.14,.62),vec3(.15,.26,.8),fu.y)*e*.24;c+=mix(VIO,ICE,.3)*(.008+.08*fr)+vec3(.4,.6,1.)*lamps(reflect(-v,n))*.07;c+=ICE*pow(fu.y,3.)*.035*(1.-top);
 float gy=fc<3.5?fu.y:1.;c+=lp*(mix(ICE,PALE,.35)*e*.55+ICE*(.015+.15*gy*gy*gy)*(1.-top)+top*mix(ICE,PALE,.4)*.20);
 if(fc<.5||fc>5.5){}vec4 t=texture(uX,tu);vec3 tc=mix(ICE,PALE,.45)*t.r*1.6+ICE*t.g*.4+vec3(.36,.2,1.)*t.b*1.6+vec3(.002,.0045,.012);
 c=mix(fc<.5?tc:vec3(0.),c,smoothstep(.05,.75,mm));float a=mix(fc<.5?.6:0.,.40,mm);
 float f=RF(w)*uK*uM.z;o=vec4(c*f,uMir>.5?0.:a*uM.z);}`;
// hairlines of light
const LN_V=H+VC+`layout(location=0)in vec3 A;layout(location=1)in vec3 B;layout(location=2)in vec4 a;layout(location=3)in float bl;out float X;out vec3 C;
void main(){vec4 p=PR(A),q=PR(B);bool e=(gl_VertexID&1)==1;float s=(gl_VertexID&2)==2?1.:-1.;vec4 c=e?q:p;X=s;vec2 d=(q.xy/q.w-p.xy/p.w)*uRes;float L=length(d);d=L>1e-4?d/L:vec2(1,0);
 float co=a.w*uF/c.w,hw=max(co,.95*uD)+bl*uD*(1.+uMir*1.5)+uMir*.8*uD;vec2 o2=vec2(-d.y,d.x)*s*hw+d*(e?1.:-1.)*min(hw*.3,1.)*step(bl*uD,.02);c.xy+=o2/uRes*2.*c.w;gl_Position=c;
 float k=(e?a.z:a.y)*min(1.,(co+.75*uD)/hw);float h=a.x;C=(h<0.?mix(ICE,vec3(.82,.95,1.),-h):h<1.?mix(ICE,VIO,h):mix(VIO,vec3(.9,.97,1.),h-1.))*k*uK*(uMir>.5?uRf*exp(-max((e?B:A).y-uFl,0.)*.55):1.);}`;
const LN_F=H+`out vec4 o;in float X;in vec3 C;void main(){float g=1.-X*X;o=vec4(C*g*g*1.35,0.);}`;
const PT_V=H+VC+`layout(location=0)in vec4 A;layout(location=1)in vec4 a;out vec3 C;flat out float kd;// size, hue, k, kind
void main(){vec4 c=PR(A.xyz);gl_Position=c;float s=A.w*uF/c.w;gl_PointSize=clamp(s,2.,480.);kd=a.w;float h=a.y;C=(h<0.?mix(ICE,vec3(.82,.95,1.),-h):h<1.?mix(ICE,VIO,h):mix(VIO,vec3(.9,.97,1.),h-1.))*a.z*uK*(uMir>.5?uRf*exp(-max(A.y-uFl,0.)*.55):1.);}`;
const PT_F=H+`out vec4 o;in vec3 C;flat in float kd;void main(){float r=length(gl_PointCoord-.5)*2.;float g=kd<.5?smoothstep(1.,.15,r)*1.1:exp(-r*r*70.)*2.6+exp(-r*r*14.)*.30+pow(max(1.-r,0.),3.)*.10;o=vec4(C*g*smoothstep(1.,.9,r),0.);}`;
// polished floor: inlaid circles, the pool of light
const FL_V=H+`out vec3 w;void main(){vec2 q=vec2(gl_VertexID&1,(gl_VertexID>>1)&1)*2.-1.;w=vec3(q.x*7.6,uFl,q.y*7.2+.4);gl_Position=uPV*vec4(w,1.);}`;
const FL_F=H+FC+`in vec3 w;uniform vec3 uC;uniform vec2 uGl;float ln(float d,float p){return 1.-smoothstep(.3,1.3,abs(d)/p);}
void main(){vec2 p=w.xz;float r=length(p),a=atan(p.y,p.x);float pr=max(fwidth(r),1e-4);vec3 c=vec3(0.);float f=exp(-r*.22);
 c+=ICE*ln(r-1.72,pr)*.10+ICE*ln(r-1.80,pr)*.03+ICE*ln(r-3.55,pr)*.05+VIO*ln(r-5.7,pr)*.05;
 float n=72.;float t=(fract(a/6.2831853*n+.5)-.5)/n*6.2831853*r;float pt=max(length(fwidth(p))*.7,1e-4);c+=ICE*ln(t,pt)*(step(1.80,r)*step(r,1.90)*.12+step(3.45,r)*step(r,3.55)*.06);
 n=12.;t=(fract(a/6.2831853*n+.5)-.5)/n*6.2831853*r;c+=ICE*ln(t,pt)*step(1.9,r)*step(r,3.45)*.02;
 float rc=length(p-uC.xz);c+=mix(VIO,ICE,.35)*exp(-rc*1.5)*.020*uGl.x;c+=ICE*exp(-rc*rc*9.)*.040*uGl.x;c+=vec3(.0008,.0014,.0045)*exp(-r*.35)*uGl.y;
 o=vec4(c*f*uK,0.);}`;
const DN_F=`#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D t;uniform vec2 h;uniform float th;void main(){vec3 c=texture(t,u).rgb*4.;c+=texture(t,u-h).rgb+texture(t,u+h).rgb+texture(t,u+vec2(h.x,-h.y)).rgb+texture(t,u-vec2(h.x,-h.y)).rgb;c/=8.;if(th>0.){c=min(c,vec3(6.));float l=max(c.r,max(c.g,c.b));c*=smoothstep(th*.35,th*1.7,l);}o=vec4(c,1.);}`;
const UP_F=`#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D t;uniform vec2 h;uniform float k;void main(){vec3 c=texture(t,u+vec2(-h.x*2.,0.)).rgb+texture(t,u+vec2(-h.x,h.y)).rgb*2.+texture(t,u+vec2(0.,h.y*2.)).rgb+texture(t,u+vec2(h.x,h.y)).rgb*2.+texture(t,u+vec2(h.x*2.,0.)).rgb+texture(t,u+vec2(h.x,-h.y)).rgb*2.+texture(t,u+vec2(0.,-h.y*2.)).rgb+texture(t,u+vec2(-h.x,-h.y)).rgb*2.;o=vec4(c/12.*k,1.);}`;
const FI_F=`#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D t,b;uniform float uT;
vec3 tm(vec3 x){x*=1.12;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec3 c=texture(t,u).rgb+texture(b,u).rgb*.24;vec2 q=u-.5;c*=1.-dot(q,q)*.5;c=tm(c)*vec3(.87,.955,1.);c=pow(c,vec3(1./2.2));float n=fract(52.9829189*fract(dot(gl_FragCoord.xy+floor(fract(uT)*61.),vec2(.06711056,.00583715))));c+=(n-.5)/200.;o=vec4(c,1.);}`;
const TX_V = `#version 300 es
precision highp float;uniform vec4 uR;out vec2 u;void main(){u=vec2(gl_VertexID&1,(gl_VertexID>>1)&1);gl_Position=vec4(uR.x+u.x*uR.z,uR.y-u.y*uR.w,0.,1.);}`;
const TX_F = `#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D t;uniform float a;void main(){o=texture(t,u)*a;}`;
// ---------------------------------------------------------------- the machine: every ring is a machined band
const BN=[];const bd=(r0,z0,r1,z1,o={})=>BN[o.pat===9?'unshift':'push']([r0,z0,r1,z1,o.pat||0,o.cnt||1,o.maj||1,BN.length,o.k??.5,o.hue||0,o.rot||0,o.zo||0,o.g||0,o.a0||0,o.al||1,o.f||0]);
// back plate and long arcs
for(const[a,l]of[[.03,.20],[.38,.12],[.62,.25]])bd(1.417,-.34,1.425,-.34,{k:.20,hue:.55,rot:-.05,zo:-.1,a0:a,al:l});
bd(.0,-.5,1.40,-.5,{pat:9,k:0,f:1});
bd(1.47,-.34,1.475,-.34,{k:.10,hue:.3,zo:-.1});
bd(.30,-.42,.80,-.42,{pat:6,k:.55,hue:.42,rot:.02,zo:-.25,f:.10});
// black-glass barrel with a real cross section
bd(1.00,-.13,1.12,-.13,{k:.22,hue:.2,zo:.42});bd(1.00,.13,1.00,-.13,{pat:5,cnt:36,maj:.35,k:.42,hue:.25,rot:.06,zo:.42,f:.5});bd(1.12,-.13,1.12,.13,{pat:1,cnt:144,maj:12,k:.55,rot:.06,zo:.42,f:.9});bd(1.00,.13,1.12,.13,{pat:2,cnt:84,k:.62,rot:.06,zo:.42,f:.8});
// voice ring
bd(.86,.03,.985,.03,{pat:3,cnt:132,k:.78,hue:.05,rot:-.03,zo:.26});
// gimbals
for(const[g,r,q,z]of[[1,.80,.835,.05],[2,.665,.70,.045]]){bd(r,-z,q,-z,{k:.3,g});bd(r,z,r,-z,{k:.42,g,f:.6});bd(q,-z,q,z,{pat:1,cnt:96,maj:8,k:.55,g,rot:.10,f:1,zo:.12});bd(r,z,q,z,{k:.72,g,f:.8,zo:.12})}
// lens collar and the front optics
bd(.545,-.10,.545,.16,{pat:5,cnt:3,maj:.05,k:.55,hue:.1,rot:-.12,zo:.12,f:.9});bd(.545,.16,.60,.16,{pat:1,cnt:72,maj:6,k:.72,rot:-.12,zo:.12,f:.7});
bd(.36,.46,.385,.46,{pat:5,cnt:3,maj:.22,k:.62,rot:.22,zo:.28,f:.2});bd(.42,.52,.424,.52,{k:.22,hue:.2,zo:.30});
// outer scale, numerals, frontmost hairline: these open towards you
bd(1.215,.20,1.285,.20,{pat:1,cnt:180,maj:15,k:.62,rot:.035,zo:.78,f:.10});bd(1.305,.20,1.36,.20,{pat:4,cnt:2,k:.42,rot:.035,zo:.78});
bd(1.172,.27,1.177,.27,{pat:5,cnt:2,maj:.30,k:.50,hue:.05,rot:-.09,zo:1.0});
// light cone from the floor (vertical axis), then the time ring for the day
const FLY=-3.50;
bd(.24,0,.86,1,{pat:7,k:.05,hue:.25,g:3});
const CONE = BN.length - 1;
// ---------------------------------------------------------------- ink: what a monitor is drawn with
const col = (h, a) => (h === 'r' ? `rgba(255,0,0,${a})` : h === 'g' ? `rgba(0,255,0,${a})` : `rgba(0,0,255,${a})`);
function ink(g) {
  const I = {
    font: (z, w = 500) => { g.font = `${w} ${z}px ${FONT}`; },
    /* one line of words; never wider than max: it gets shorter with an ellipsis, never squeezed */
    text(s, x, y, z, h = 'r', a = 1, w = 500, al = 'left', max = 0) {
      s = String(s == null ? '' : s); I.font(z, w); if (max && g.measureText(s).width > max) { while (s.length > 1 && g.measureText(s + '…').width > max) s = s.slice(0, -1); s = s.replace(/[\s,.:;]+$/, '') + '…'; }
      g.textAlign = al; g.textBaseline = 'alphabetic'; g.fillStyle = col(h, a); g.fillText(s, x, y); return g.measureText(s).width; },
    width: (s, z, w = 500) => { I.font(z, w); return g.measureText(String(s)).width; },
    /* words over several lines: returns the lines */
    wrap(s, max, z, w = 500, n = 2) { I.font(z, w); const out = []; let l = ''; for (const k of String(s).split(' ')) { const q = l ? l + ' ' + k : k; if (g.measureText(q).width <= max || !l) l = q; else { out.push(l); l = k; } } if (l) out.push(l); if (out.length > n) { out[n - 1] = out.slice(n - 1).join(' '); out.length = n; } return out; },
    line(p, h, a, w) { if (p.length < 4) return; g.strokeStyle = col(h, a); g.lineWidth = w; g.beginPath(); for (let i = 0; i < p.length; i += 2) if (i) g.lineTo(p[i], p[i + 1]); else g.moveTo(p[i], p[i + 1]); g.stroke(); },
    box(x, y, w, q, h, a) { g.fillStyle = col(h, a); g.fillRect(x, y, w, q); },
    round(x, y, w, q, r, h, a, lw) { if (w <= 0 || q <= 0) return; r = Math.min(r, w / 2, q / 2); g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + q, r); g.arcTo(x + w, y + q, x, y + q, r); g.arcTo(x, y + q, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); if (lw) { g.strokeStyle = col(h, a); g.lineWidth = lw; g.stroke(); } else { g.fillStyle = col(h, a); g.fill(); } },
    dot(x, y, r, h, a) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = col(h, a); g.fill(); },
    ring(x, y, r, a0, a1, h, a, w) { g.beginPath(); g.arc(x, y, r, a0, a1); g.strokeStyle = col(h, a); g.lineWidth = w; g.stroke(); },
  };
  return I;
}
/* red / green / blue ink -> the colours the glass gives them (still pictures without WebGL) */
function tint(c) { const g = c.getContext('2d'), im = g.getImageData(0, 0, c.width, c.height), d = im.data; for (let i = 0; i < d.length; i += 4) { const r = d[i] / 255, k = d[i + 1] / 255, b = d[i + 2] / 255; d[i] = 200 * r + 18 * k + 122 * b; d[i + 1] = 234 * r + 52 * k + 92 * b; d[i + 2] = 255 * r + 92 * k + 255 * b; d[i + 3] = 255; } g.putImageData(im, 0, 0); return c; }

/* where the monitors hang: th = angle, y = height, hw / hh = half size, tl = tilt. The first six are the picked look; the last three wait round the sides */
const SLOTS = [[-.30, 2.44, 1.60, 1.02, .16], [.525, 2.14, .93, 1.00, .16], [-.665, -.24, .72, 1.16, .02], [.645, -.40, .70, 1.10, .02], [-.36, -2.58, 1.16, .70, -.20], [.33, -2.58, 1.02, .70, -.20], [1.13, 1.30, .86, 1.00, .10], [-1.20, 1.10, .86, 1.00, .10], [1.14, -1.55, .86, .92, -.08]];
const RW = 3.5, TOP = 5.1;
const mul = (a, b, o) => { for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) o[j * 4 + i] = a[i] * b[j * 4] + a[4 + i] * b[j * 4 + 1] + a[8 + i] * b[j * 4 + 2] + a[12 + i] * b[j * 4 + 3]; return o; };
const m3 = (a, b) => { const o = new Float32Array(9); for (let c = 0; c < 3; c++) for (let r = 0; r < 3; r++) o[c * 3 + r] = a[r] * b[c * 3] + a[3 + r] * b[c * 3 + 1] + a[6 + r] * b[c * 3 + 2]; return o; };
const rX = (a) => { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([1, 0, 0, 0, c, s, 0, -s, c]); }, rY = (a) => { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([c, 0, -s, 0, 1, 0, s, 0, c]); }, rZ = (a) => { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([c, s, 0, -s, c, 0, 0, 0, 1]); };
const DUST = []; { let s = 9; const r = () => (s = s * 48271 % 2147483647) / 2147483647; for (let i = 0; i < 330; i++) DUST.push([(r() - .5) * 7.4, r() * 8 - 3.4, r() * 10 - 4.2, r(), r(), r()]); }
const money = (v, unit) => { const a = Math.abs(v), s = a.toLocaleString('en-US', Number.isInteger(a) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 }); return (v < 0 && a ? '-' : '') + (unit === '$' ? '$' : '') + s + (unit === '%' ? '%' : ''); };

function mount(cv, opts = {}) {
  const SLICE = !!opts.slice, MINI = !!opts.mini, RM = matchMedia('(prefers-reduced-motion:reduce)').matches, STILL = !!opts.still || RM;
  let W = 0, HH = 0, cw = 402, ch = 874, maxD = Math.min(SLICE ? 1.5 : 2, window.devicePixelRatio || 1), DPR = maxD, F = 693, PPX = .5, PPY = .33;
  let gl = null, P = {}, TX = {}, VA = {}, BF = {}, tex = null, mips = [], HF = null, lost = false, flat = false;
  let list = [], PAN = [], front = null, visual = null, reading = null, pad = null, safeB = 0, safeT = 0, dead = false;
  const eye = [0, 0, 0], PV = new Float32Array(16), VM = new Float32Array(16), PM = new Float32Array(16); let RX = [1, 0, 0], RY = [0, 1, 0], RZ = [0, 0, 1], NOM = null;
  const LC = 7000, LS = 11, LN = new Float32Array(LC * LS), PC = 900, PTA = new Float32Array(PC * 8); let ln = 0, lA = 0, lB = 0, pn = 0;
  const S = { s: 'idle', age: 0, t: 0, boot: 0, k: 0, open: 0, think: 0, ans: 0, stage: 0, fold: 0, lit: 0, lab: 0, wall: 1, yaw: 0, dist: 7.4, ey: .4, ap: .02, foc: 9, vo: 0, spin: 0, sh: 0, drag: 0, dv: 0, dragging: false, held: 0, cx: 0, cy: 0, cz: 0, cs: .9, ax: -.42, ay: .16, py: 295, al: 0, v: {} };
  const spr = (k, to, w, dt) => { const v = S.v[k] || 0, x = S[k] - to, e = Math.exp(-w * dt), j = v + w * x; S[k] = to + (x + j * dt) * e; S.v[k] = (v - w * j * dt) * e; };
  const sprO = (o, k, to, w, dt) => { const n = '_' + k, v = o[n] || 0, x = (o[k] || 0) - to, e = Math.exp(-w * dt), j = v + w * x; o[k] = to + (x + j * dt) * e; o[n] = (v - w * j * dt) * e; };
  const A = [0, 0, 0], B = [0, 0, 0], D = [0, 0, 0], VW = new Float32Array(8), core = { c: [0, 0, 0], s: 1, det: 1 };
  const P0 = [-1.36, -1.98, .75], P1 = [1.20, 1.72, -1.15], TH = .52, cp = (s, q) => { for (let i = 0; i < 3; i++) q[i] = lerp(P0[i], P1[i], s); return q; };

  // ---------------------------------------------------------------- the voice: only what was really heard moves the ring while he talks
  let lvl = 0, lvT = -9, lv = 0; const HI = new Float32Array(64); let hp = 0, hc = 0;
  function voice(dt) {
    let to = S.t - lvT < .5 ? lvl : 0; const t = S.t;
    if (S.s === 'speak' && S.t - lvT >= .5) to = cl(.42 + .26 * Math.sin(t * 2.05) * Math.sin(t * 5.1 + 1) + .16 * Math.sin(t * 3.3 + 1.1) + .10 * Math.sin(t * 7.7 + 2));   // his own voice without a level: a soft reading rhythm
    lv += (to - lv) * (1 - Math.exp(-(to > lv ? 16 : 7) * dt)); hc += dt; while (hc > 1 / 60) { hc -= 1 / 60; hp = (hp + 1) & 63; HI[hp] = lv; }
    for (let i = 0; i < 8; i++) { const h = HI[(hp - i * 3) & 63]; VW[i] = (.09 + .05 * Math.sin(t * .9 - i * .5) + h * (.92 - i * .03)) * S.vo; }
  }

  // ---------------------------------------------------------------- where things go on this canvas
  const space = () => { const k = Math.min(1, ch / 874); return { top: pad && pad.top != null ? pad.top : safeT + 62 * k, bottom: pad && pad.bottom != null ? pad.bottom : safeB + 300 * k }; };
  function place() {                                            // the front monitor: as wide as the phone, above the words
    const p = space(), top = p.top, bot = Math.max(top + 120, ch - p.bottom), av = bot - top, w = Math.min(cw - 28, 460), h = Math.min(w * .76, Math.max(116, av * (av > 430 ? .58 : av > 300 ? .72 : .9)));
    return { x: (cw - w) / 2, y: bot - h, w, h, top, bot, av };
  }
  const isPath = () => !!(visual && visual.kind === 'path' && visual.data);
  const unproj = (C, px, py, d) => { const fp = F / DPR, X = (px - C.x * cw) / fp * d, Y = (C.y * ch - py) / fp * d; return [0, 1, 2].map((i) => C.e[i] + C.X[i] * X + C.Y[i] * Y - C.Z[i] * d); };
  function basis(y, ey, dist, py) { const p = Math.atan2(ey - .4, dist) * .96, cy = Math.cos(y), sy = Math.sin(y), cq = Math.cos(p), sq = Math.sin(p); return { e: [dist * sy * cq, .4 + dist * sq, dist * cy * cq], Z: [sy * cq, sq, cy * cq], X: [cy, 0, -sy], Y: [-sq * sy, cq, -sq * cy], x: .5, y: py }; }
  const pyOf = (py) => (py + Math.min(safeT * .42, 28)) / 874;
  function camera() {
    const n = .3, r = 40, asp = W / HH; let fpx = 693 * Math.min(cw / 402, ch / (cw > ch ? 720 : 874)), py = pyOf(S.py); if (MINI) { fpx = .47 * Math.min(cw, ch) * S.dist / 1.38; py = .5 - .4 * fpx / (S.dist * ch); } if (SLICE) { fpx = 693 * .92 * ch / 300; py = .5 - .4 * fpx / (S.dist * ch); }
    F = fpx * DPR; const f = fpx / (ch / 2), C = basis(S.yaw + S.drag, S.ey, S.dist, py); PPX = .5; PPY = py; eye[0] = C.e[0]; eye[1] = C.e[1]; eye[2] = C.e[2]; RX = C.X; RY = C.Y; RZ = C.Z; NOM = basis(-.05, 1.75, 7.35, pyOf(316));
    const T = (a) => -(a[0] * eye[0] + a[1] * eye[1] + a[2] * eye[2]);
    VM.set([RX[0], RY[0], RZ[0], 0, RX[1], RY[1], RZ[1], 0, RX[2], RY[2], RZ[2], 0, T(RX), T(RY), T(RZ), 1]);
    PM.set([f / asp, 0, 0, 0, 0, f, 0, 0, 1 - 2 * PPX, -(1 - 2 * PPY), (r + n) / (n - r), -1, 0, 0, 2 * r * n / (n - r), 0]); mul(PM, VM, PV);
    const L = place(); if (S.stage > .001 || isPath()) { const a = unproj(NOM, cw * .5 - Math.min(cw * .335, 170), L.bot - 74, 6.55), b = unproj(NOM, cw * .5 + Math.min(cw * .255, 130), L.top + 104, 8.55); for (let i = 0; i < 3; i++) { P0[i] = a[i]; P1[i] = b[i]; } }
    return L;
  }
  const project = (x, y, z) => { const c = PV[0] * x + PV[4] * y + PV[8] * z + PV[12], d = PV[1] * x + PV[5] * y + PV[9] * z + PV[13], w = PV[3] * x + PV[7] * y + PV[11] * z + PV[15]; return [(c / w * .5 + .5) * cw, (.5 - d / w * .5) * ch, w]; };
  const depth = (x, y, z) => -((x - eye[0]) * RZ[0] + (y - eye[1]) * RZ[1] + (z - eye[2]) * RZ[2]);
  /* the front pose: on the climb the monitor stands in the room; otherwise it is square to him, one texture pixel to one screen pixel */
  function pose(p, L) {
    const e = ss(0, 1, p.fly);
    if (p.way === 'path') { const s = 1.42 * Math.min(1, .93 / p.w0); p.f = { o: [0, .05, 1.1], x: [s, 0, 0], y: [0, s, 0] }; p.hw = p.w0; p.hh = p.h0; return; }
    const d = 4.6, u = d / (F / DPR), o = [0, 1, 2].map((i) => eye[i] + RX[i] * (L.x + L.w / 2 - PPX * cw) * u + RY[i] * (PPY * ch - L.y - L.h / 2) * u - RZ[i] * d); p.f = { o, x: RX.slice(), y: RY.slice() }; p.hw = lerp(p.w0, L.w / 2 * u, e); p.hh = lerp(p.h0, L.h / 2 * u, e);
  }
  const pp = (p, u, v, out, q) => { const lx = u * p.hw, ly = v * p.hh, a = p.th + lx / RW, ct = Math.cos(p.tl), st = Math.sin(p.tl), r = RW - ly * st - out * ct, sa = Math.sin(a), ca = Math.cos(a); let x = sa * r, y = p.y + ly * ct - out * st, z = -ca * r; if (p.fly > 0) { const f = p.f; x = lerp(x, f.o[0] + f.x[0] * lx + f.y[0] * ly + RZ[0] * out, p.fly); y = lerp(y, f.o[1] + f.x[1] * lx + f.y[1] * ly + RZ[1] * out, p.fly); z = lerp(z, f.o[2] + f.x[2] * lx + f.y[2] * ly + RZ[2] * out, p.fly) + Math.sin(p.fly * Math.PI) * .55; } q[0] = x; q[1] = y; q[2] = z; return q; };

  // ---------------------------------------------------------------- lights, rebuilt every frame
  const blurAt = (d) => Math.max(0, S.ap * Math.abs(1 / d - 1 / S.foc) * F / DPR - .35);
  const line = (ax, ay, az, bx, by, bz, h, ia, ib, w) => { if (ln >= LC || (ia < .0015 && ib < .0015)) return; const d = depth(ax, ay, az), e = depth(bx, by, bz); if (d < .4 || e < .4) return; const o = ln++ * LS; LN[o] = ax; LN[o + 1] = ay; LN[o + 2] = az; LN[o + 3] = bx; LN[o + 4] = by; LN[o + 5] = bz; LN[o + 6] = h; LN[o + 7] = ia; LN[o + 8] = ib; LN[o + 9] = w; LN[o + 10] = blurAt((d + e) / 2); };
  const pt = (x, y, z, s, h, k, kd) => { if (pn >= PC || k < .002) return; const o = pn++ * 8; PTA[o] = x; PTA[o + 1] = y; PTA[o + 2] = z; PTA[o + 3] = s; PTA[o + 4] = 0; PTA[o + 5] = h; PTA[o + 6] = k; PTA[o + 7] = kd; };
  let kp = null, kk = 0; const kit = { line(x0, y0, z0, x1, y1, z1, h, a, b, w = .005) { const W0 = kp.w0 * 100, H0 = kp.h0 * 100; pp(kp, x0 / W0 - 1, 1 - y0 / H0, z0, A); pp(kp, x1 / W0 - 1, 1 - y1 / H0, z1, B); line(A[0], A[1], A[2], B[0], B[1], B[2], h, a * kk, b * kk, w); }, dot(x, y, z, s, h, k) { pp(kp, x / (kp.w0 * 100) - 1, 1 - y / (kp.h0 * 100), z, A); pt(A[0], A[1], A[2], s, h, k * kk, 1); } };
  const pathOf = () => { const d = S.path; return d && d.goal !== d.start ? cl((d.now - d.start) / (d.goal - d.start)) : 0; };
  function lights() {
    ln = 0; pn = 0; const t = S.t, w = S.wall; if (MINI) { lA = lB = 0; return; }
    const R = 6.4, rk = (.35 + .65 * w) * ss(.1, 1.1, S.boot);
    for (let i = 0; i < 96; i++) {                               // the round room: mullions, cove light at the floor, the ring overhead
      const a = i / 96 * Math.PI * 2, b = (i + 1) / 96 * Math.PI * 2, x = Math.sin(a) * R, z = -Math.cos(a) * R, X = Math.sin(b) * R, Z = -Math.cos(b) * R, g = .6 + .4 * Math.sin(a * 2 + t * .07);
      line(x, FLY + .02, z, X, FLY + .02, Z, .12, .20 * g * rk, .20 * g * rk, .008); line(x, TOP, z, X, TOP, Z, .05, .07 * rk * g, .07 * rk * g, .010); line(x * .86, TOP + .3, z * .86, X * .86, TOP + .3, Z * .86, .7, .05 * rk, .05 * rk, .010); line(x, FLY + 1, z, X, FLY + 1, Z, .4, .012 * rk, .012 * rk, .006);
      if (i % 4 === 0) { const q = .5 + .5 * Math.sin(i * 1.7); line(x, FLY, z, x, 1, z, .3, .05 * rk, .012 * rk, .006); line(x, 1, z, x, TOP, z, .3, .012 * rk, .03 * rk * (.6 + .4 * q), .006); }
    }
    for (const p of PAN) { if (p.fly > .02) continue; const up = p.y > .8, k = .05 * rk * p.on; for (const u of [-.72, .72]) { pp(p, u, up ? 1 : -1, 0, A); line(A[0], A[1], A[2], A[0], up ? TOP : FLY, A[2], .2, k, k * .15, .005); } }   // thin rods hold every monitor to floor or ceiling
    lA = ln;
    const df = 1 / (1 + Math.max(0, S.ap - .02) * 16);
    for (const p of PAN) { const fl = p.scr.float; if (!fl || p.fly > .3) continue; kp = p; kk = p.on * (1 - ss(0, .3, p.fly)) * df * (.30 * (1 - S.ans) + (.70 + .3 * S.ans) * w) * (1 + 1.4 * p.rd); try { fl(kit, p.w0 * 200, p.h0 * 200, t, p.scr.data); } catch (_) { p.scr.float = null; } }   // light that floats off the glass
    lB = ln;
    const c = core.c;
    PAN.forEach((p, i) => {                                      // reading: thin beams out to that monitor, light runs home
      const r = p.rd * (1 - S.ans); if (r < .02) return; const act = ss(.3, 1, r), fx = cl(p.sx / p.hw, -1, 1), N = 18; pp(p, fx, 0, .06, A); pt(A[0], A[1], A[2], .9, -.8, .42 * act, 1);
      for (const [u, v, q0, wd] of [[-1, -1, .16, .003], [1, -1, .16, .003], [1, 1, .16, .003], [-1, 1, .16, .003], [fx, 0, .80, .006], [fx, .24, .20, .0035], [fx, -.24, .20, .0035], [fx, .48, .20, .0035], [fx, -.48, .20, .0035], [fx, .72, .20, .0035], [fx, -.72, .20, .0035], [fx, .96, .26, .0035], [fx, -.96, .26, .0035]]) {
        pp(p, u, v, .05, B); const dx = B[0] - c[0], dy = B[1] - c[1], s0 = 1.02 * core.s / Math.hypot(dx, dy), sx = c[0] + dx * s0 * .98, sy = c[1] + dy * s0 * .98, sz = c[2] + .10, mx = (sx + B[0]) / 2 + dx * .06, my = (sy + B[1]) / 2 + dy * .06, mz = lerp(sz, B[2], .30); let X = sx, Y = sy, Z = sz, I = 0;
        for (let n = 0; n <= N; n++) { const q = n / N, a = (1 - q) * (1 - q), b = 2 * q * (1 - q), e = q * q, x = a * sx + b * mx + e * B[0], y = a * sy + b * my + e * B[1], z = a * sz + b * mz + e * B[2]; let k = q0 * (q0 > .5 ? .55 : 1); for (let h = 0; h < 2; h++) { const f = ((t * .85 + h * .5 + i * .13) % 1), d = (1 - q) - f; k += q0 * 2.2 * Math.exp(-d * d * 130); } k *= (act * 1.25 + r * .08) * (.45 + .55 * q); if (n) line(X, Y, Z, x, y, z, q0 > .5 ? -.75 : q0 > .18 ? -.35 : -.05, I, k, wd); X = x; Y = y; Z = z; I = k; }
      }
      pp(p, fx, 1, .05, A); pp(p, fx, -1, .05, B); line(A[0], A[1], A[2], B[0], B[1], B[2], -.7, .55 * act, .55 * act, .005);
    });
    const fp = PAN.find((p) => p.fly > .5 && p.way === 'flat');
    if (fp) { const k = ss(.6, 1, fp.unf) * S.ans, go = 1 - ss(.7, 1.1, S.draw); for (const u of [-.98, -.6, -.2, .2, .6, .98]) { pp(fp, u, 1, .01, B); let X = c[0] + u * .5 * core.s, Y = c[1] - .7 * core.s, Z = c[2], I = 0; const x0 = X, y0 = Y, z0 = Z; for (let i = 1; i <= 14; i++) { const q = i / 14, x = lerp(x0, B[0], q), y = lerp(y0, B[1], q * q * .4 + q * .6), z = lerp(z0, B[2], q), h = ((t * .9 + u * .3) % 1 + 1) % 1, k2 = (.045 + go * .5 * Math.exp(-((q - h) ** 2) * 50)) * k * q; line(X, Y, Z, x, y, z, -.3, I, k2, .004); X = x; Y = y; Z = z; I = k2; } } pp(fp, -.97, 1, .012, A); pp(fp, .97, 1, .012, B); line(A[0], A[1], A[2], B[0], B[1], B[2], -.6, .34 * k, .34 * k, .005); }
    if (S.fold > .03) {                                          // the climb: start to goal, the light on where he is
      const f = ss(.35, 1, S.fold), lt = S.lit, n = 54, dx = P1[0] - P0[0], dz = P1[2] - P0[2], dl = Math.hypot(dx, dz) || 1, nn = [-dz / dl, 0, dx / dl], dd = [dx / dl, 0, dz / dl];
      for (let i = 1; i <= n; i++) { const s0 = (i - 1) / n, s1 = i / n; cp(s0, A); cp(s1, B); const sh = ss(s0 * .7, s0 * .7 + .3, S.fold), up = .05; line(A[0], A[1] + up, A[2], B[0], B[1] + up, B[2], .55, .20 * sh, .20 * sh, .005); if (lt > s0) { const e = Math.min(1, (lt - s0) * n); for (let m = 0; m < 3; m++) B[m] = lerp(A[m], B[m], e); line(A[0], A[1] + up, A[2], B[0], B[1] + up, B[2], -.95, 1.15 * sh, 1.15 * sh, .012); } }
      for (let i = 0; i <= 27; i++) { const s = i / 27; cp(s, A); const on = s <= lt + .001 && lt > 0, sh = ss(s * .7, s * .7 + .3, S.fold), k = (on ? .34 : i % 3 === 0 ? .10 : .035) * sh; line(A[0], A[1] - TH - .02, A[2], A[0], FLY, A[2], on ? .1 : .6, k, k * .16, .004); }
      cp(0, A); cp(1, B); line(A[0], FLY + .005, A[2], B[0], FLY + .005, B[2], .3, .30 * f, .12 * f, .006);
      cp(lt, A); const k = ss(.12, .45, S.fold) * S.lab; pt(A[0], A[1] + .06, A[2], 1.2, -.85, .70 * k, 1); pt(A[0], A[1] + .06, A[2], .38, -1, .9 * k, 1); if (under()) line(A[0], A[1] - TH, A[2], A[0], A[1] - TH - .30 * S.lab, A[2], -.8, .62 * k, .05 * k, .005); else line(A[0], A[1] + .06, A[2], A[0], A[1] + .06 + .92 * S.lab, A[2], -.8, .62 * k, .05 * k, .005);
      { let X = c[0], Y = c[1] - .55 * core.s, Z = c[2] + .1, I = 0; for (let i = 1; i <= 20; i++) { const q = i / 20, x = lerp(c[0], A[0], q * q * .5 + q * .5), y = lerp(c[1] - .55 * core.s, A[1] + .1, q), z = lerp(c[2] + .1, A[2], q), p = (t * .42) % 1, k2 = (.09 + .30 * Math.exp(-((q - p) ** 2) * 60)) * S.lab; line(X, Y, Z, x, y, z, .2, I, k2, .004); X = x; Y = y; Z = z; I = k2; } }   // JARVIS holds the light on it
      cp(1, A); const g = ss(.75, 1, S.fold), gy = A[1] + .05;
      for (const [r, q, h, seg] of [[.40, .85, 1.45, 64], [.455, .22, .7, 64], [.30, .12, .3, 64]]) for (let i = 0; i < seg * g; i++) { const a = i / seg * 6.2832 + 1.57, b = (i + 1) / seg * 6.2832 + 1.57, at = (an, o) => { const x = Math.cos(an) * r; o[0] = A[0] + nn[0] * x; o[1] = gy + Math.sin(an) * r; o[2] = A[2] + nn[2] * x; return o; }; at(a, B); at(b, D); const e = q * (.8 + .2 * Math.sin(t * .8 + a)); line(B[0], B[1], B[2], D[0], D[1], D[2], h, e, e, .007); }
      pt(A[0], gy, A[2], .5, 1.4, .28 * g, 1); void dd;
    }
    const dk = (.4 + .6 * w) * ss(.3, 1.3, S.boot);
    for (const d of DUST) { const y = ((d[1] + 3.4 + t * .022 * (.4 + d[3])) % 8) - 3.4, x = d[0] + Math.sin(t * .09 + d[4] * 30) * .16, z = d[2] + Math.cos(t * .07 + d[5] * 20) * .14, q = depth(x, y, z); if (q < 1) continue; const co = .055 * Math.abs(1 / q - 1 / 7) * F / DPR, sz = (1 + co * 2) * q / (F / DPR), near = Math.hypot(x - c[0], y - c[1], z - c[2]), br = (.20 + 1.1 * Math.exp(-near)) * (.4 + .6 * d[3]) / (1 + co * co * .30); pt(x, y, z, sz, .05 + .45 * d[5], br * (co > 1.2 ? .26 : .62) * dk, 0); }
  }

  // ---------------------------------------------------------------- pictures on the glass
  const reg = (id) => PAN.find((p) => p.id === id) || null;
  const sheet = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(2, Math.round(w)); c.height = Math.max(2, Math.round(h)); return c; };
  function paper(c, k) { const g = c.getContext('2d', { alpha: false }); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.setTransform(k, 0, 0, k, 0, 0); g.globalCompositeOperation = 'lighter'; g.lineJoin = g.lineCap = 'round'; return g; }
  function paintSlot(p) { const w = p.w0 * 200, h = p.h0 * 200, k = (p.i === 0 ? 1100 : 820) / Math.max(w, h), c = p.cv || (p.cv = sheet(w * k, h * k)), g = paper(c, k); try { p.scr.draw(g, w, h, 1, p.scr.data); } catch (_) { ink(g).text(p.scr.name, 16, 30, 19, 'r', 1, 600); } return c; }
  let fc = null, fkey = '';
  function paintFront(t) {                                       // the front monitor at the phone's own pixels, so every number is sharp
    const p = front && reg(front); if (!p) return null; const L = place(), k = maxD, w = Math.round(L.w * k), h = Math.round(L.h * k); if (!fc || fc.width !== w || fc.height !== h) fc = sheet(w, h);
    const g = paper(fc, k), V = window.ROOM && window.ROOM.paint; let ok = false; if (visual && V) { try { ok = V(g, L.w, L.h, t, visual) !== false; } catch (_) { ok = false; } if (!ok) paper(fc, k); }
    if (!ok) { try { p.scr.draw(g, L.w, L.h, t, p.scr.data, true); } catch (_) { ink(g).text(p.scr.name, 18, 34, 20, 'r', 1, 600); } } return fc;
  }
  const texOf = (c, o = {}) => { const t = o.t || gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, !o.top); if (o.pm) gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); if (!o.one) gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, o.one ? gl.LINEAR : gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, o.wrap ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); const x = o.one ? null : gl.getExtension('EXT_texture_filter_anisotropic'); if (x) gl.texParameterf(gl.TEXTURE_2D, x.TEXTURE_MAX_ANISOTROPY_EXT, 4); return t; };
  function strip() { const c = sheet(4096, 56), g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 4096, 56); g.fillStyle = '#f00'; g.font = `600 34px ${FONT}`; g.textAlign = 'center'; for (let i = 0; i < 18; i++) g.fillText(String(i * 10).padStart(3, '0'), i * 227.5 + 114, 40); for (let i = 0; i < 18; i++) for (let j = 0; j < 4; j++) g.fillRect(i * 227.5 + 176 + j * 14, j === 1 ? 14 : 22, 3, j === 1 ? 28 : 12); return c; }

  // ---------------------------------------------------------------- what the world does
  function step(dt) {
    S.t += dt; S.age += dt; S.boot += dt; const s = S.s, fr = front ? 1 : 0, path = fr && isPath(), quiet = s === 'idle' || s === 'answer' || s === 'speak' || s === 'alert';
    spr('k', 1, 3.4, dt); spr('open', s === 'listen' ? (fr ? .35 : 1) : s === 'speak' ? .22 : 0, 3, dt); spr('think', s === 'think' ? 1 : 0, 3.2, dt); spr('al', s === 'alert' ? 1 : 0, 2, dt); spr('ans', fr, 3, dt);
    spr('wall', fr ? .13 : s === 'listen' ? .50 : s === 'think' ? .34 : s === 'speak' ? .62 : s === 'alert' ? .30 : s === 'answer' ? .8 : 1, 2.8, dt);
    spr('ap', fr ? .085 : s === 'listen' ? .105 : s === 'alert' ? .07 : .016, 2.4, dt); spr('foc', fr ? 6.9 : s === 'listen' || s === 'alert' ? 6.3 : 8.6, 2.4, dt);
    spr('dist', MINI ? 7.4 - .35 * (s === 'listen' ? 1 : 0) : fr ? 7.35 : s === 'listen' ? 6.55 : s === 'think' ? 7.65 : s === 'speak' ? 7.1 : 7.4, 1.9, dt); spr('ey', fr ? 1.75 : s === 'think' ? .5 : .45, 2, dt); spr('py', fr ? 316 : s === 'think' ? 302 : 295, 2, dt);
    const rp = PAN.find((p) => p.id === reading), lead = rp && s === 'think' && !fr ? cl(rp.th, -.7, .7) * .12 : 0;
    spr('yaw', Math.sin(S.t * .21) * .062 + Math.sin(S.t * .083 + 1) * .022 + lead + (fr ? -.05 : 0), 1.4, dt);
    if (!S.dragging) { S.held += dt; S.dv *= Math.exp(-2.4 * dt); S.drag = cl(S.drag + S.dv * dt, -1.02, 1.02); if (fr || !quiet || S.held > 5) S.drag *= Math.exp(-(fr ? 3 : 1.1) * dt); }
    // the machine: in the middle; beside the climb; behind the top of the front monitor
    let tx = 0, ty = 0, tz = 0, ts = .90; if (s === 'listen' && !fr) { ts = MINI ? .70 : SLICE ? .78 : .94; tz = MINI || SLICE ? 0 : .28; }
    if (fr && !MINI && NOM) { const L = place(); if (path) { const q = unproj(NOM, cw * .5 - Math.min(cw * .155, 90), L.top + Math.min(140, L.av * .27), 8.35); tx = q[0]; ty = q[1]; tz = q[2]; ts = .52 * Math.min(1, L.av / 430); } else { const r = cl((L.y - L.top) * .5, 34, 104), q = unproj(NOM, cw * .5, L.y - r * .86, 8.2); tx = q[0]; ty = q[1]; tz = q[2]; ts = r / (F / DPR / 8.2) / 1.34; } }
    if (!S.set) { S.set = 1; S.cx = tx; S.cy = ty; S.cz = tz; S.cs = ts; }
    spr('cx', tx, 2.9, dt); spr('cy', ty, 2.9, dt); spr('cz', tz, 2.9, dt); spr('cs', ts, 2.9, dt);
    const sq = 1 - .9 * S.al; spr('ax', ((s === 'listen' ? -.26 : path ? .55 : fr ? -.10 : -.50) + Math.sin(S.t * .17) * .10) * sq, 2.2, dt); spr('ay', ((s === 'listen' ? .08 : path ? -.10 : fr ? .30 : .22) + Math.sin(S.t * .13 + 2) * .05) * sq, 2.2, dt);
    spr('vo', s === 'listen' ? 1 : s === 'speak' ? .85 : 0, 3.4, dt); voice(dt);
    S.spin += dt * (1 + 3.2 * S.think + .6 * S.open - .7 * S.al); S.sh += dt * (.16 + .55 * S.think + .2 * S.vo);
    for (const p of PAN) {                                       // each monitor: waking, being read, flying
      p.on = p.born < 0 ? 1 : ss(0, .5, S.boot - p.born); const my = front === p.id, to = my && (path || S.fold < .25) ? 1 : 0; if (my && p.fv < .05) p.way = path ? 'path' : 'flat';
      sprO(p, 'fv', to && p.way === 'path' && !path ? 0 : to || (S.fold > .05 && S.fp === p.id ? 1 : 0), my ? 4.6 : 6.5, dt); if (my && !path && p.way === 'path' && p.fv < .3) p.way = 'flat'; if (my && path && p.way === 'flat' && p.fv < .3) p.way = 'path'; if (my && path && p.way === 'flat') sprO(p, 'fv', 0, 5, dt);
      p.fly = ss(0, 1, cl(p.fv)); sprO(p, 'unf', my && p.way === 'flat' && p.fv > .72 ? 1 : 0, my ? 5.2 : 9, dt);
      const rd = s === 'think' && reading === p.id ? 1 : s === 'think' && p.was ? .30 : 0; if (rd === 1) p.ra += dt; if (s !== 'think') p.was = false; p.sx = lerp(-p.hw * 1.1, p.hw * 1.1, .5 - .5 * Math.cos(p.ra * 2.5)); sprO(p, 'rd', rd, rd > p.rd ? 6.5 : 3.2, dt);
    }
    const f = front && reg(front), up = path && f && f.way === 'path' && f.fv > .90; if (up) S.fp = f.id; spr('fold', up ? 1 : 0, up ? 2.3 : 9.5, dt); if (path) S.path = visual.data; spr('lit', up && S.fold > .55 ? pathOf() : 0, up ? 2.2 : 7, dt); spr('lab', up && S.fold > .8 && Math.abs(S.lit - pathOf()) < .06 ? 1 : 0, 4, dt); spr('stage', path ? 1 : 0, 4, dt);
    if (f && f.way === 'flat' && f.unf > .35) S.draw = Math.min(1.2, S.draw + dt / 1.05); else if (!f) S.draw = 0;
  }

  // ---------------------------------------------------------------- draw
  const prog = (v, f) => { const p = gl.createProgram(), sh = []; for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); sh.push(h); } gl.linkProgram(p); const c = {}; p.u = (n) => (n in c ? c[n] : (c[n] = gl.getUniformLocation(p, n))); p.ok = () => { if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(sh.map((h) => gl.getShaderInfoLog(h)).join(' ') + gl.getProgramInfoLog(p)); return p; }; return p; };
  const mk = (w, h) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, HF[0], w, h, 0, HF[1], HF[2], null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
  const kill = (o) => { gl.deleteTexture(o.t); gl.deleteFramebuffer(o.f); };
  function size() {
    cw = cv.clientWidth; ch = cv.clientHeight; const w = Math.round(cw * DPR), h = Math.round(ch * DPR); if (!w || !h || (w === W && h === HH)) return; W = w; HH = h; cv.width = w; cv.height = h; if (tex) kill(tex); mips.forEach(kill); tex = mk(w, h);
    if (HF[0] !== gl.RGBA && gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) { HF = [gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE]; kill(tex); tex = mk(w, h); }
    mips = []; let a = w, b = h; for (let i = 0; i < 6; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); mips.push(mk(a, b)); }
  }
  let MIR = 0;
  const use = (p) => { gl.useProgram(p); gl.uniformMatrix4fv(p.u('uPV'), false, PV); gl.uniform3fv(p.u('uCam'), eye); gl.uniform1f(p.u('uT'), S.t); gl.uniform1f(p.u('uMir'), MIR); gl.uniform1f(p.u('uFl'), FLY); gl.uniform1f(p.u('uK'), S.k); gl.uniform1f(p.u('uRf'), .40); gl.uniform1f(p.u('uF'), F); gl.uniform1f(p.u('uD'), DPR); gl.uniform2f(p.u('uRes'), W, HH); return p; };
  const bindT = (p, n, t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(p.u(n), i); };
  function panels(pass) {
    const o = PAN.filter((p) => (p.fly > .25) === !!pass).sort((a, b) => a.fly - b.fly || b.i - a.i); if (!o.length) return; const p = use(P.pn); gl.bindVertexArray(VA.pn);
    for (const q of o) {
      let vis = q.on; if (q.way === 'path' && S.fp === q.id) vis *= 1 - ss(.02, .09, S.fold); if (vis < .01 || !q.tex) continue; pp(q, 0, 0, 0, A); const d = depth(A[0], A[1], A[2]); if (d < .5) continue; const fl = q.way === 'flat', own = front === q.id && fl && q.fly > .5 && TX.front, bl = Math.log2(1 + blurAt(d) * 1.5) * (1 - q.fly) + (MIR ? 1.6 : 0), g = lerp(S.wall * .80 + .08 + .35 * q.rd, 1, q.fly) * lerp(1.7, 1, ss(.1, 1, q.on));
      gl.uniform4f(p.u('uA'), q.th, q.y, q.hw, q.hh); gl.uniform4f(p.u('uB'), RW, q.tl, q.fly, vis); gl.uniform3fv(p.u('uF0'), q.f.o); gl.uniform3fv(p.u('uF1'), q.f.x); gl.uniform3fv(p.u('uF2'), q.f.y);
      gl.uniform2f(p.u('uFo'), fl ? 2.95 * ss(.02, .45, q.fly) * (1 - ss(0, 1, q.unf)) : 0, (fl ? (own ? ss(.35, .95, q.unf) : 1 - ss(.02, .22, q.fly)) : 1) * ss(.25, 1, q.on)); gl.uniform4f(p.u('uL'), g, q.rd * (1 - S.ans), q.sx, bl); bindT(p, 'uX', own ? TX.front : q.tex, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 130);
    }
  }
  const off = (i) => { gl.bindBuffer(gl.ARRAY_BUFFER, BF.bd); for (let l = 0; l < 4; l++) gl.vertexAttribPointer(l, 4, gl.FLOAT, false, 64, i * 64 + l * 16); };
  const G = new Float32Array(45), G2 = new Float32Array(45), SH = new Float32Array(27);
  function machine() {
    const T = S.t, M0 = m3(rY(S.yaw + S.drag + S.ax), rX(S.ay)), o = (1 - S.open * .82) * (1 - .92 * S.al), c = core.c, sc = core.s, gain = 1 + .28 * S.al + .22 * S.vo * lv;
    G.set(M0, 0); G.set(m3(M0, m3(rX((.95 + .40 * Math.sin(T * .23)) * o), rY(.25 * Math.sin(T * .11) * o))), 9); G.set(m3(M0, m3(rY((-1.05 + .42 * Math.sin(T * .19 + 1)) * o), rX(.3 * Math.sin(T * .13) * o))), 18); G.set([1, 0, 0, 0, 0, -1, 0, 1, 0], 27);
    const pass = (h) => {
      const p = use(P.bd); gl.uniformMatrix3fv(p.u('uG'), false, G); gl.uniform3fv(p.u('uC'), c); gl.uniform1f(p.u('uS'), sc); gl.uniform1f(p.u('uOp'), S.open); gl.uniform1f(p.u('uSp'), S.spin); gl.uniform1f(p.u('uAr'), 0); gl.uniform1fv(p.u('uVw'), VW); gl.uniform1f(p.u('uVo'), S.vo); gl.uniform1f(p.u('uTh'), S.think); gl.uniform1f(p.u('uDet'), core.det); gl.uniform1f(p.u('uIr'), cl(S.open * .8 + S.vo * .25 * VW[0] + .12 * Math.sin(T * .3) + .12)); gl.uniform1f(p.u('uHalf'), h);
      gl.uniform4f(p.u('uGa'), lerp(1, isPath() || S.stage > .5 ? .62 : .80, S.ans) * gain, 0, 1 - S.ans, 0); bindT(p, 'uX', TX.strip, 0); bindT(p, 'uY', TX.strip, 1); gl.bindVertexArray(VA.bd); gl.uniform3f(p.u('uC2'), c[0], c[1] - .10, c[2]); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 322, CONE);
      if (h > 0 && S.ans < .98 && !MINI) { off(CONE); gl.uniform3f(p.u('uC2'), c[0], FLY, c[2]); G2.set(G); G2[33] = 0; G2[34] = c[1] - FLY - .5; G2[35] = 0; gl.uniformMatrix3fv(p.u('uG'), false, G2); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 322, 1); off(0); }   // the cone of light from the floor
    };
    pass(1);
    { const q = use(P.sp); gl.uniform3fv(q.u('uC'), c); gl.uniform1f(q.u('uS'), sc); gl.uniform3fv(q.u('uRx'), RX); gl.uniform3fv(q.u('uRy'), MIR ? [-RY[0], RY[1], -RY[2]] : RY); gl.uniform1f(q.u('uVo'), Math.max(VW[0], .5 * S.al)); gl.uniform1f(q.u('uOp'), S.open); gl.uniform1f(q.u('uTh'), S.think); const d = Math.hypot(eye[0] - c[0], eye[1] - c[1], eye[2] - c[2]); gl.uniform1f(q.u('uPw'), d / F * .80 * Math.max(1, DPR * .55)); gl.uniform1f(q.u('uDet'), core.det); gl.uniform1f(q.u('uGn'), lerp(1, .8, S.ans) * (1 + .15 * S.al));
      SH.set(m3(rX(.42), rY(S.sh)), 0); SH.set(m3(rZ(.75), rY(-S.sh * 1.45)), 9); SH.set(m3(rX(-.6), rY(S.sh * 2.1)), 18); gl.uniformMatrix3fv(q.u('uSh'), false, SH); gl.bindVertexArray(VA.em); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    pass(-1);
  }
  function fins() {
    const q = S.fp && reg(S.fp); if (S.fold < .02 || !q || !q.f) return; if (!P.fn) P.fn = prog(FN_V, FN_F).ok(); const p = use(P.fn); gl.uniform3fv(p.u('uF0'), q.f.o); gl.uniform3fv(p.u('uF1'), q.f.x); gl.uniform3fv(p.u('uF2'), q.f.y); gl.uniform3fv(p.u('uP0'), P0); gl.uniform3fv(p.u('uP1'), P1); gl.uniform2f(p.u('uHs'), q.hw, q.hh); gl.uniform4f(p.u('uM'), cl((S.fold - .09) / .91), S.lit, ss(.02, .09, S.fold), TH); bindT(p, 'uX', q.tex, 0); gl.bindVertexArray(VA.fn); gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, 27);
  }
  function seg(a, b) { if (b <= a) return; use(P.ln); gl.bindVertexArray(VA.ln); gl.bindBuffer(gl.ARRAY_BUFFER, BF.ln); for (const [l, n, o] of [[0, 3, 0], [1, 3, 12], [2, 4, 24], [3, 1, 40]]) gl.vertexAttribPointer(l, n, gl.FLOAT, false, 44, a * 44 + o); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, b - a); }
  function strokes() { seg(lB, ln); if (!pn) return; use(P.pt); gl.bindVertexArray(VA.pt); gl.drawArrays(gl.POINTS, 0, pn); }

  // words on the climb: small sheets of text laid on the finished picture, sharp and never bent
  const words = new Map();
  function word(a, b, al) { const key = `${a}|${b}|${al}`; let x = words.get(key); if (x) return x; const z = 19, y2 = 15, c = sheet(8, 8), g0 = c.getContext('2d'); g0.font = `600 ${z}px ${FONT}`; let w = g0.measureText(a).width; g0.font = `500 ${y2}px ${FONT}`; w = Math.ceil(Math.max(w, b ? g0.measureText(b).width : 0)) + 24; const h = b ? 54 : 34; c.width = w * maxD; c.height = h * maxD; const g = c.getContext('2d'); g.scale(maxD, maxD); g.textAlign = al; g.textBaseline = 'alphabetic'; const X = al === 'left' ? 12 : al === 'right' ? w - 12 : w / 2; g.shadowColor = '#000'; g.shadowBlur = 10 * maxD; for (let i = 0; i < 2; i++) { g.fillStyle = '#fff'; g.font = `600 ${z}px ${FONT}`; g.fillText(a, X, 23); if (b) { g.fillStyle = '#c3cae6'; g.font = `500 ${y2}px ${FONT}`; g.fillText(b, X, 43); } } if (words.size > 24) { for (const v of words.values()) if (v.t) gl.deleteTexture(v.t); words.clear(); } x = { w, h, c, t: gl ? texOf(c, { one: true, top: true, pm: true }) : null }; words.set(key, x); return x; }
  const under = () => pathOf() > .08;   // past the first steps his number hangs below them: above, it would lie on the machine or on the goal
  function labels(put) {
    if (S.fold < .05 || !S.path) return; const d = S.path, u = (visual && visual.unit) || S.unit || '$', f = S.ans * ss(.5, 1, S.fold); S.unit = u;
    cp(1, A); let q = project(A[0], A[1] + .52, A[2]); const why = visual && /payout/i.test(visual.title || '') ? 'first payout' : 'to pass'; let x = word(money(d.goal, u), why, 'right'); put(x, Math.min(cw - 4 - x.w, q[0] + 52 - x.w), q[1] - x.h - 4, ss(.8, 1, S.fold) * f);
    cp(S.lit, A); q = project(A[0], A[1] + .98, A[2]); if (under()) { x = word(`${money(d.now, u)} now`, '', 'left'); cp(0, A); const a = project(A[0], A[1] - TH, A[2]); cp(1, A); const b = project(A[0], A[1] - TH, A[2]); cp(S.lit, A); q = project(A[0], A[1] - TH, A[2]); const X = Math.min(q[0] - 2, cw - x.w - 4); put(x, X, q[1] + 4 + (q[0] - 2 - X) * Math.max(0, (a[1] - b[1]) / Math.max(1, b[0] - a[0])), S.lab * f); }
    else { x = word(`${money(d.now, u)} now`, '', 'center'); put(x, cl(q[0] - x.w / 2, 4, cw - x.w - 4), q[1] - x.h + 2, S.lab * f); }
    cp(0, A); q = project(A[0], A[1] - TH, A[2]); x = word(d.now < d.start ? `start ${money(d.start, u)}` : money(d.start, u), d.floor != null ? `floor ${money(d.floor, u)}` : '', 'left'); put(x, cl(q[0] - 26, 4, cw - x.w), q[1] + 2, ss(.4, .8, S.fold) * f * .95);
  }
  function drawWords() { const p = P.tx; let on = false; labels((x, X, Y, a) => { if (a < .01) return; if (!on) { on = true; gl.useProgram(p); gl.bindVertexArray(VA.em); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); } X = Math.round(X * DPR) / DPR; Y = Math.round(Y * DPR) / DPR; gl.uniform4f(p.u('uR'), X / cw * 2 - 1, 1 - Y / ch * 2, x.w / cw * 2, x.h / ch * 2); gl.uniform1f(p.u('a'), a); bindT(p, 't', x.t, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }); if (on) gl.disable(gl.BLEND); }

  function fresh() {                                             // new pictures, at most one monitor a frame, so nothing stutters
    const p = PAN.find((q) => q.dirty); if (p) { p.dirty = false; p.tex = texOf(paintSlot(p), { t: p.tex }); if (STILL || S.boot < .3) fresh(); }
    const f = front && reg(front); if (!f || f.way !== 'flat' || f.fly < .3) return; const L = place(), t = STILL ? 1 : cl(S.draw), key = `${front}|${vkey}|${L.w | 0}x${L.h | 0}|${t.toFixed(3)}|${f.ver}`; if (key === fkey) return; fkey = key; const c = paintFront(1 - (1 - t) ** 2); if (c) TX.front = texOf(c, { t: TX.front, one: true });
  }
  function draw() {
    if (flat) { paper2(); return; } if (!gl || lost) return; size(); if (!W) return; const L = camera(); core.c = [S.cx, S.cy, S.cz]; core.s = S.cs * lerp(.86, 1, ss(0, .9, S.boot)); core.det = MINI && cw < 90 ? .3 : 1; for (const p of PAN) pose(p, L); fresh();
    lights(); gl.bindBuffer(gl.ARRAY_BUFFER, BF.ln); gl.bufferSubData(gl.ARRAY_BUFFER, 0, LN, 0, ln * LS); gl.bindBuffer(gl.ARRAY_BUFFER, BF.pt); gl.bufferSubData(gl.ARRAY_BUFFER, 0, PTA, 0, pn * 8);
    gl.bindFramebuffer(gl.FRAMEBUFFER, tex.f); gl.viewport(0, 0, W, HH); gl.disable(gl.BLEND); MIR = 0; let p = use(P.bg); const bc = project(...core.c); gl.uniform2f(p.u('uBc'), bc[0] / cw, 1 - bc[1] / ch); gl.uniform4f(p.u('uGl'), (1 + .5 * S.think + .4 * VW[0] + .4 * S.al) * lerp(1, .55, S.ans), MINI ? 0 : .35 + .65 * S.wall, 0, 0); gl.bindVertexArray(VA.em); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (!MINI && !SLICE) { MIR = 1; seg(0, lA); panels(0); seg(lA, lB); machine(); panels(1); fins(); strokes(); MIR = 0; p = use(P.fl); gl.uniform3fv(p.u('uC'), core.c); gl.uniform2f(p.u('uGl'), (1 - S.ans) * (1 + .5 * S.think), 1); gl.bindVertexArray(VA.em); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    seg(0, lA); panels(0); seg(lA, lB); machine(); if (PAN.some((q) => q.fly > .25 && q.way === 'flat')) { strokes(); panels(1); fins(); } else { panels(1); fins(); strokes(); }
    gl.disable(gl.BLEND); gl.activeTexture(gl.TEXTURE0); let src = tex; gl.bindVertexArray(VA.em); gl.useProgram(P.dn);    // bloom and the film curve
    mips.forEach((m, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, m.f); gl.viewport(0, 0, m.w, m.h); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform2f(P.dn.u('h'), .5 / m.w, .5 / m.h); gl.uniform1f(P.dn.u('th'), i ? 0 : .62); gl.drawArrays(gl.TRIANGLES, 0, 3); src = m; });
    gl.useProgram(P.up); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); for (let i = mips.length - 1; i > 0; i--) { const m = mips[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, m.f); gl.viewport(0, 0, m.w, m.h); gl.bindTexture(gl.TEXTURE_2D, mips[i].t); gl.uniform2f(P.up.u('h'), .5 / mips[i].w, .5 / mips[i].h); gl.uniform1f(P.up.u('k'), .80); gl.drawArrays(gl.TRIANGLES, 0, 3); } gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, HH); gl.useProgram(P.fi); gl.uniform1f(P.fi.u('uT'), S.t); bindT(P.fi, 't', tex.t, 0); bindT(P.fi, 'b', mips[0].t, 1); gl.drawArrays(gl.TRIANGLES, 0, 3); drawWords(); ready();
  }

  // ---------------------------------------------------------------- the still room: no WebGL, or the phone took it away. Same places, same screens, same numbers
  let over = null, pic = null, wait = 0;
  function paper2() {
    if (!over) { over = document.createElement('canvas'); over.setAttribute('aria-hidden', 'true'); const s = getComputedStyle(cv); over.style.cssText = `position:${s.position === 'static' ? 'absolute' : s.position};inset:0;width:100%;height:100%;pointer-events:none;z-index:${s.zIndex}`; cv.after(over); }
    if (!pic) { pic = new Image(); pic.onload = () => later(); pic.src = HERE + 'jarvis-machine.webp'; }
    const b = cv.getBoundingClientRect(); cw = cv.clientWidth || b.width; ch = cv.clientHeight || b.height; if (!cw || !ch) return; DPR = maxD; W = cw * DPR; HH = ch * DPR; if (over.width !== Math.round(W)) over.width = Math.round(W); if (over.height !== Math.round(HH)) over.height = Math.round(HH); if (getComputedStyle(over).position === 'absolute') { over.style.inset = 'auto'; over.style.left = cv.offsetLeft + 'px'; over.style.top = cv.offsetTop + 'px'; over.style.width = cw + 'px'; over.style.height = ch + 'px'; }
    const L = camera(), g = over.getContext('2d'); core.c = [S.cx, S.cy, S.cz]; core.s = S.cs; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.fillStyle = '#000'; g.fillRect(0, 0, W, HH); const q = project(...core.c), r = 1.62 * core.s * F / DPR / q[2]; g.setTransform(DPR, 0, 0, DPR, 0, 0);
    const gr = g.createRadialGradient(q[0], q[1], 0, q[0], q[1], r * 2.6); gr.addColorStop(0, 'rgba(30,44,120,.34)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, cw, ch);
    const pane = (p, c, dim) => { const a = project(...pp(p, -1, 1, 0, [0, 0, 0])), d = project(...pp(p, 1, 1, 0, [0, 0, 0])), e = project(...pp(p, -1, -1, 0, [0, 0, 0])), z = project(...pp(p, 1, -1, 0, [0, 0, 0])); g.save(); g.globalAlpha = dim; g.setTransform(DPR * (d[0] - a[0]) / c.width, DPR * (d[1] - a[1]) / c.width, DPR * (e[0] - a[0]) / c.height, DPR * (e[1] - a[1]) / c.height, a[0] * DPR, a[1] * DPR); g.drawImage(c, 0, 0); g.restore(); g.globalAlpha = dim; g.strokeStyle = 'rgba(143,211,255,.55)'; g.lineWidth = 1; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(d[0], d[1]); g.lineTo(z[0], z[1]); g.lineTo(e[0], e[1]); g.closePath(); g.stroke(); g.globalAlpha = 1; };
    for (const p of PAN) { p.hw = p.w0; p.hh = p.h0; const y = p.fly; p.fly = 0; if (p.dirty || !p.flat) { p.dirty = false; p.flat = tint(paintSlot(p)); p.cv = null; } if (front !== p.id) pane(p, p.flat, front ? .16 : 1); p.fly = y; }
    if (pic.complete && pic.naturalWidth) { g.globalCompositeOperation = 'lighter'; g.globalAlpha = front ? .7 : 1; g.drawImage(pic, q[0] - r, q[1] - r, r * 2, r * 2); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; }
    if (front && reg(front)) { const c = paintFront(1); tint(c); fc = null; g.fillStyle = '#000'; g.fillRect(L.x, L.y, L.w, L.h); g.drawImage(c, L.x, L.y, L.w, L.h); g.strokeStyle = 'rgba(143,211,255,.7)'; g.lineWidth = 1; g.strokeRect(L.x + .5, L.y + .5, L.w - 1, L.h - 1); } ready();
  }
  const later = () => { cancelAnimationFrame(wait); wait = requestAnimationFrame(() => { if (dead) return; if (flat || STILL || !raf) settle(); }); };
  const settle = () => { S.boot = Math.max(S.boot, 9); size0(); for (let i = 0; i < 420; i++) step(1 / 60); for (const p of PAN) p.on = 1; draw(); };
  const size0 = () => { cw = cv.clientWidth || cw; ch = cv.clientHeight || ch; if (!NOM) NOM = basis(-.05, 1.75, 7.35, pyOf(316)); F = 693 * Math.min(cw / 402, ch / (cw > ch ? 720 : 874)) * DPR; };
  let told = false; const ready = () => { if (told) return; told = true; setTimeout(() => { if (opts.onReady) opts.onReady(); }, 0); };

  // ---------------------------------------------------------------- run
  let raf = 0, last = 0, on = false, seen = true, em = 16, nf = 0, acc = 0, frames = 0;
  const busy = () => S.s !== 'idle' || front || S.dragging || S.boot < 3 || S.age < 2.5 || S.ans > .01 || Math.abs(S.drag) > .02 || PAN.some((p) => p.dirty);
  const loop = (n) => {
    if (!on) return; raf = requestAnimationFrame(loop); const ms = n - last; if (ms < 12 || (!busy() && ms < 30)) return; last = n; const dt = cl(ms / 1000, 0, .05), t0 = busy(); step(dt); draw(); frames += 1;
    if (t0 && ms < 200) { em += (ms - em) * .05; if (++nf > 70 && em > 21 && DPR > 1) { DPR = Math.max(1, DPR * .86); nf = 0; em = 16; } }
  };
  const go = () => { if (on || dead || STILL || flat || lost || !gl || !want || document.hidden || !seen) return; on = true; last = performance.now(); raf = requestAnimationFrame(loop); }, halt = () => { on = false; cancelAnimationFrame(raf); raf = 0; }; let want = true;
  function boot() {
    HF = [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT]; if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) HF = [gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE];
    P = { bg: prog(QV, BG_F), pn: prog(PN_V, PN_F), bd: prog(BD_V, BD_F), sp: prog(SP_V, SP_F), ln: prog(LN_V, LN_F), pt: prog(PT_V, PT_F), fl: prog(FL_V, FL_F), dn: prog(QV, DN_F), up: prog(QV, UP_F), fi: prog(QV, FI_F), tx: prog(TX_V, TX_F) }; for (const k in P) P[k].ok();
    TX = { strip: texOf(strip(), { wrap: true }) }; words.clear(); fkey = ''; tex = null; mips = []; W = HH = 0; for (const p of PAN) { p.tex = null; p.dirty = true; }
    const buf = (d, u) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, u || gl.STATIC_DRAW); return b; }, vao = (b, st, at) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); at.forEach(([l, n, o, d]) => { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, st, o); if (d) gl.vertexAttribDivisor(l, 1); }); return v; };
    const g = []; for (let i = 0; i <= 64; i++) g.push(i / 32 - 1, -1, i / 32 - 1, 1); BF.pn = buf(new Float32Array(g)); VA.pn = vao(BF.pn, 8, [[0, 2, 0]]); BF.bd = buf(new Float32Array(BN.flat())); VA.bd = vao(BF.bd, 64, [[0, 4, 0, 1], [1, 4, 16, 1], [2, 4, 32, 1], [3, 4, 48, 1]]);
    const bx = [], fc6 = [[[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]], [[1, 0, 0], [1, 0, 1], [1, 1, 1], [1, 1, 0]], [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1]], [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]]]; for (const f of [1, 5, 3, 2, 4, 0]) for (const i of [0, 1, 2, 0, 2, 3]) bx.push(...fc6[f][i], f); BF.fn = buf(new Float32Array(bx)); VA.fn = vao(BF.fn, 16, [[0, 4, 0]]);
    BF.ln = buf(LN, gl.DYNAMIC_DRAW); VA.ln = vao(BF.ln, LS * 4, [[0, 3, 0, 1], [1, 3, 12, 1], [2, 4, 24, 1], [3, 1, 40, 1]]); BF.pt = buf(PTA, gl.DYNAMIC_DRAW); VA.pt = vao(BF.pt, 32, [[0, 4, 0], [1, 4, 16]]); VA.em = gl.createVertexArray();
    if (!MINI) setTimeout(() => { if (gl && !lost && !dead && !P.fn) try { P.fn = prog(FN_V, FN_F); } catch (_) { /* the climb asks again */ } }, 700);      // the steps' own program, before he needs it
  }
  const plain = () => { flat = true; lost = true; halt(); later(); };

  const probe = document.createElement('div'); probe.style.cssText = 'position:fixed;visibility:hidden;pointer-events:none;padding-bottom:env(safe-area-inset-bottom,0px);padding-top:env(safe-area-inset-top,0px)'; document.body.append(probe);
  const fit = () => { const c = getComputedStyle(probe); safeB = parseFloat(c.paddingBottom) || 0; safeT = parseFloat(c.paddingTop) || 0; if (STILL || flat) later(); };
  fit(); addEventListener('resize', fit); const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(() => { if (STILL || flat) later(); }) : null; if (ro) ro.observe(cv);
  const vis = () => (document.hidden ? halt() : go()); document.addEventListener('visibilitychange', vis);
  const io = typeof IntersectionObserver === 'function' ? new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) go(); else halt(); }) : null; if (io) io.observe(cv);
  const onStep = (e) => { const d = e.detail || {}; if (d.text || d.page) room.read(`${d.page || ''} ${d.text || ''}`); }; addEventListener('jarvis:step', onStep);

  // ---------------------------------------------------------------- his finger: look around, tap a monitor
  let dn = null;
  const inside = (q, x, y) => { let c = false; for (let i = 0, j = q.length - 1; i < q.length; j = i++) if ((q[i][1] > y) !== (q[j][1] > y) && x < (q[j][0] - q[i][0]) * (y - q[i][1]) / (q[j][1] - q[i][1]) + q[i][0]) c = !c; return c; };
  function hit(x, y) { if (front) { const L = place(); if (isPath() ? y > L.top && y < L.bot : x > L.x && x < L.x + L.w && y > L.y && y < L.y + L.h) return front; return null; } const o = PAN.filter((p) => p.on > .3).sort((a, b) => a.i - b.i); for (const p of o) if (inside([[-1, -1], [0, -1], [1, -1], [1, 1], [0, 1], [-1, 1]].map(([u, v]) => project(...pp(p, u, v, 0, [0, 0, 0]))), x, y)) return p.id; return undefined; }
  const at = (e) => { const b = cv.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  const L0 = { pointerdown(e) { dn = { x: e.clientX, y: e.clientY, px: e.clientX, t: e.timeStamp, pt: e.timeStamp, far: false }; }, pointermove(e) { if (!dn) return; if (Math.hypot(e.clientX - dn.x, e.clientY - dn.y) > 9) dn.far = true; if (!dn.far || front) return; if (!S.dragging) { S.dragging = true; S.held = 0; S.dv = 0; try { cv.setPointerCapture(e.pointerId); } catch (_) { /* fine */ } } const d = -(e.clientX - dn.px) * .0032, q = Math.max(8, e.timeStamp - dn.pt) / 1000; dn.px = e.clientX; dn.pt = e.timeStamp; S.drag = cl(S.drag + d, -1.02, 1.02); S.dv = lerp(S.dv, cl(d / q, -1.4, 1.4), .3); },
    pointerup(e) { const d = dn; dn = null; S.dragging = false; S.held = 0; if (!d || d.far || e.timeStamp - d.t > 700) return; const id = hit(...at(e)); if (id === undefined) return; if (opts.onTap) opts.onTap(id); else room.focus(id === front ? null : id); }, pointercancel() { dn = null; S.dragging = false; S.held = 0; } };
  if (!MINI) { if (!cv.style.touchAction) cv.style.touchAction = 'pan-y'; for (const k in L0) cv.addEventListener(k, L0[k]); }

  // ---------------------------------------------------------------- the page's handle
  let vkey = '';
  const room = {
    set(s) { if (!STATES.includes(s) || s === S.s) return; S.s = s; S.age = 0; if (s !== 'think') reading = null; if (STILL || flat) later(); },
    level(v) { lvl = cl(+v || 0); lvT = S.t; },
    screens(l) {
      if (MINI) return; list = (Array.isArray(l) ? l : []).filter((x) => x && x.id && typeof x.draw === 'function').slice(0, SLOTS.length); const old = PAN; let n = 0;
      PAN = list.map((scr, i) => { const [th, y, hw, hh, tl] = SLOTS[i], sig = (() => { try { return JSON.stringify(scr.data); } catch (_) { return Math.random(); } })(), was = old.find((p) => p.id === scr.id); if (was && was.i === i) { if (was.sig !== sig || was.scr.draw !== scr.draw) { was.dirty = true; was.ver += 1; } was.sig = sig; was.scr = { ...scr }; return was; } return { id: scr.id, scr: { ...scr }, i, th, y, w0: hw, h0: hh, hw, hh, tl, fly: was ? was.fly : 0, fv: was ? was.fv : 0, unf: was ? was.unf : 0, way: 'flat', f: { o: [0, 0, 0], x: [1, 0, 0], y: [0, 1, 0] }, rd: 0, ra: 0, sx: -9, on: 0, born: woke ? S.boot - .02 : Math.max(S.boot, .28) + .10 * n++, dirty: true, ver: 0, sig, tex: null }; });
      if (gl && !lost) for (const p of old) if (!PAN.includes(p) && p.tex) gl.deleteTexture(p.tex); if (front && !reg(front)) room.focus(null); if (STILL || flat) later();
    },
    focus(id, v) { const p = id ? reg(id) : null, nv = p && v && v.kind ? v : p && v === undefined && p.scr.visual ? p.scr.visual : null, k = nv ? JSON.stringify(nv) : ''; if ((p ? p.id : null) === front && k === vkey) return; if (front !== (p ? p.id : null) || k !== vkey) S.draw = 0; front = p ? p.id : null; visual = nv; vkey = k; if (p) reading = null; if (STILL || flat) later(); },
    read(x) { if (!x) { reading = null; return; } const s = String(x), p = reg(s) || PAN.find((q) => q.scr.reads instanceof RegExp && q.scr.reads.test(s)) || PAN.find((q) => s.toLowerCase().includes(q.scr.name.toLowerCase())); if (!p || p.id === reading) return; const w = reg(reading); if (w) w.was = true; reading = p.id; p.ra = 0; },
    space(p) { pad = { ...(pad || {}), ...(p || {}) }; if (STILL || flat) later(); },
    rect() { const b = cv.getBoundingClientRect(); cw = cv.clientWidth || cw; ch = cv.clientHeight || ch; const L = place(); return isPath() && !flat ? { x: b.left + 14, y: b.top + L.top, w: cw - 28, h: L.av } : { x: b.left + L.x, y: b.top + L.y, w: L.w, h: L.h }; },
    stop() { want = false; halt(); }, start() { want = true; if (STILL || flat) later(); else go(); },
    destroy() { dead = true; halt(); removeEventListener('resize', fit); removeEventListener('jarvis:step', onStep); document.removeEventListener('visibilitychange', vis); if (io) io.disconnect(); if (ro) ro.disconnect(); for (const k in L0) cv.removeEventListener(k, L0[k]); probe.remove(); if (over) over.remove(); const x = gl && gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); },
    /* tests and stills: run the room forward by so many seconds at 60 steps a second and draw once */
    run(sec) { halt(); size0(); for (let i = 0, n = Math.round(sec * 60); i < n; i++) step(1 / 60); draw(); for (let i = 0; i < 10 && PAN.some((p) => p.dirty); i++) draw(); draw(); },
    get slice() { return SLICE; }, get frames() { return frames; }, get lost() { return lost; }, get state() { return S.s; }, get front() { return front; }, get visual() { return visual; }, get reading() { return reading; }, get stats() { return { ms: Math.round(em * 10) / 10, dpr: DPR, frames, running: on, flat, lines: ln, at: PAN.map((p) => ({ id: p.id, on: p.on, fly: p.fly, rd: p.rd })) }; },
    where(id) { const p = reg(id); if (!p) return null; const b = cv.getBoundingClientRect(), q = project(...pp(p, 0, 0, 0, [0, 0, 0])); return { x: b.left + q[0], y: b.top + q[1] }; },
  };
  let woke = opts.wake === false || MINI; try { if (sessionStorage.getItem('room.woke')) woke = true; else if (!MINI && opts.wake !== false) sessionStorage.setItem('room.woke', '1'); } catch (_) { /* private mode: it wakes every time */ } if (woke) { S.boot = 1.2; S.k = .6; }
  S.draw = 0;
  if (!opts.flat) try { gl = cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' }); if (gl) boot(); } catch (e) { console.warn('room:', e && e.message); gl = null; }
  if (!gl) plain(); else {
    cv.addEventListener('webglcontextlost', (e) => { if (dead) return; e.preventDefault(); plain(); cv.dispatchEvent(new Event('room:lost')); });
    cv.addEventListener('webglcontextrestored', () => { if (dead) return; lost = flat = false; for (const p of PAN) p.flat = null; try { boot(); } catch (_) { plain(); return; } if (over) { over.remove(); over = null; } if (STILL) later(); else go(); cv.dispatchEvent(new Event('room:back')); });
    if (STILL) later(); else go();
  }
  return room;
}
window.ROOM = Object.assign(window.ROOM || {}, { mount, ink, STATES, SLOTS: SLOTS.length });
})();
