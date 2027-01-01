// The second brain's light (owner 2026-12-30, his recording: "I want this exact model, same quality, same effects"). Plain WebGL2, no library.
// Everything is additive light into a half-float picture, then a wide soft bloom, then one film curve. What is drawn: the model (brain, spine, body: brain/shape.js),
// the notes (their places live in a small texture that every shader reads), the links with sparks running along them, dust round the big notes, light trails while
// notes fly, the burst of a picked note, far stars, and the lines of a shape (rings and beams of the galaxy, block edges, the time line).
const V = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n', TW = 1024;
const NOTE = `uniform sampler2D uN;uniform mat4 uVP;uniform vec3 uEye;uniform float uPx,uT,uMo,uMT;
vec4 at(int i,int r){return texelFetch(uN,ivec2(i%${TW},(i/${TW})*4+r),0);}
float hash(float x){return fract(sin(x*12.9898)*43758.5453);}
vec3 dirOf(float a,float b){float z=b*2.-1.,s=sqrt(max(0.,1.-z*z)),t=a*6.28318;return vec3(cos(t)*s,z,sin(t)*s);}
`;
// a link's way from a to b: straight, or (galaxy) round the star like an orbit
const WAY = `uniform float uCurve,uBend;
float own(int a,int b){return fract(sin(float(a)*12.9898+float(b)*4.1414)*4375.85453);}
vec3 way(vec3 a,vec3 b,float t,float h){float cu=uCurve*mix(.04,.92,h*h);vec3 s=mix(a,b,t),mm=(a+b)*.5;s+=(vec3(mm.x*.55,-.05+mm.y*.4,mm.z*.45)-mm)*uBend*4.*t*(1.-t)*smoothstep(.1,.9,length(b-a));if(uCurve<.001)return s;float ra=length(a.xz),rb=length(b.xz),ta=atan(a.z,a.x+1e-5),d=atan(b.z,b.x+1e-5)-ta;d=d>3.14159?d-6.28318:d<-3.14159?d+6.28318:d;
float r=mix(ra,rb,t)*(1.+.05*sin(3.14159*t)),q=ta+d*t,w=sin(3.14159*t);s.xz+=vec2(-(b.z-a.z),b.x-a.x)*(fract(h*7.7)-.5)*.42*w*uCurve;return mix(s,vec3(cos(q)*r,s.y+.03*w*abs(d)*(fract(h*3.3)-.3),sin(q)*r),cu);}
// a link whose two ends stand on opposite sides of the star changes the side it goes round: dark while it does
float flip(vec3 a,vec3 b){if(uCurve<.001||uMo<.001)return 1.;float d=abs(atan(b.z,b.x+1e-5)-atan(a.z,a.x+1e-5));d=d>3.14159?6.28318-d:d;return 1.-smoothstep(2.45,3.02,d)*uCurve;}
vec3 road(int a,int b,float t){if(a>b){int k=a;a=b;b=k;t=1.-t;}return way(at(a,0).xyz,at(b,0).xyz,t,own(a,b));}
`;

// how far a place has come while the figure builds (from the tip up), and how far it has gone while the notes leave for another shape
const COME = `uniform float uBuild,uGone,uT;uniform vec3 uCol[32];uniform float uLit[32];
float h1(float x){return fract(sin(x*78.233)*43758.5453);}
float come(float rise,float r){float s=clamp((uBuild*1.5-rise*.95-r*.22)/.33,0.,1.);float g=clamp(uGone*1.35-r*.35,0.,1.);return s*s*(1.-g)*(1.-g);}
`;
// the same laws of motion as alive.js, for what is not a note. uMo: how much moves (0 = the standing picture), uWT: the shape's own time, uEn: how far its swings have opened, uW: turn, scan, height, tall
const ALIVE = `uniform int uForm,uBand;uniform float uMo,uEn,uWT;uniform vec4 uW;
#define PI 3.14159265
#define TAU 6.2831853
vec4 gr(int g,int r){return texelFetch(uN,ivec2(g,uBand+r),0);}
float k1(float x){return fract(sin(x*78.233+1.3)*43758.5453);}
vec3 turn(vec3 o,vec3 k,float a){float c=cos(a),s=sin(a);return o*c+cross(k,o)*s+k*dot(k,o)*(1.-c);}
vec2 spun(vec2 p,float a){float c=cos(a),s=sin(a);return vec2(p.x*c-p.y*s,p.x*s+p.y*c);}
float beat(float f,float k){f=fract(f);return exp(-(1.-f)*k)+exp(-f*k*5.);}
float sunA(float r){return uW.x+uEn*(.07+.42*exp(-r*3.2))*sin(r*5.2-uWT*.62);}
float galA(float r){return uW.x*(r>1.2?1.9/r:1.)+uEn*(.05+.30*exp(-r*2.2))*sin(uWT*.33+r*6.);}
vec3 burst(float r,float a,float z,float grow){a+=sunA(r);float q=r*(1.+grow*clamp((r-.3)/.7,0.,1.));return vec3(cos(a)*q,sin(a)*q*uW.w,z+uEn*.07*sin(r*4.6-uWT*1.3));}
// a ring round a globe: its plane, and how far its moon has come
vec3 ringAt(float id,float f,out vec3 n){float k=floor(id+.001);n=normalize(vec3(.42*sin(k*2.3+.7),1.,.50+.16*cos(k*1.7)));n=turn(n,vec3(0.,0.,1.),.10*uEn*sin(uWT*.31+k));vec3 u=normalize(cross(n,vec3(0.,0.,1.))),v=cross(n,u);return u*cos(f)+v*sin(f);}
float moonA(float id){float m=step(.006,fract(id+.001));return uWT*(.62-.07*floor(id+.001))*(m>.5?-.72:1.)+floor(id+.001)*1.9+m*2.;}
`;
// a courier does not run on a ruler: it swings out a little on its way
const BOW = `vec3 bow(int a,int b,float t){vec3 A=at(a,0).xyz,B=at(b,0).xyz,d=B-A;float h=fract(float(a)*.618+float(b)*.377);return road(a,b,t)+cross(d,dirOf(h,.5+.4*sin(h*40.)))*(.62*t*(1.-t)*(1.-uCurve)*(1.-.5*step(.001,uBend)));}
`;
// waves of firing over the folds (direction, how far), and the light that falls down the bones
const WAVE = `uniform vec4 uWave[3];uniform vec2 uFall;
float wave(vec3 p){float k=0.;for(int i=0;i<3;i++){float d=uWave[i].w-dot(p,uWave[i].xyz);k+=d>0.?exp(-d*4.2):exp(d*15.);}return k;}
float fall(float y){vec2 d=uFall-y;d=vec2(d.x<0.?exp(d.x*3.2):exp(-d.x*14.),d.y<0.?exp(d.y*3.2):exp(-d.y*14.));return d.x+d.y;}
`;
// the slow breath of the body, widest at its middle
const BREATH = `uniform float uMo,uMT;vec3 breath(vec3 p){float w=uMo*smoothstep(-1.95,-3.1,p.y)*smoothstep(-5.8,-4.6,p.y);float b=w*(.030*sin(uMT*.85+p.y*.8)+.012*sin(uMT*1.9+p.y*3.1+p.z*2.));return vec3((p.x-.1)*(1.+b)+.1,p.y+w*.02*sin(uMT*.85+1.),p.z*(1.+b));}
`;
const SRC = {
  // the brain: glass with every fold. Light on the edges and the ridges, dark in the furrows; the little brain gets its fine leaves here
  glass: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aL;layout(location=3) in vec4 aW;layout(location=4) in vec4 aX;uniform mat4 uVP;uniform float uBig;out vec3 vN,vP,vL,vC;out float vS;
void main(){vP=aP;vN=aN;vL=aL;vC=aW.x*uCol[0]*uLit[0]+aW.y*uCol[1]*uLit[1]+aW.z*uCol[2]*uLit[2]+aW.w*uCol[3]*uLit[3]+aX.x*uCol[4]*uLit[4]+aX.y*uCol[5]*uLit[5]+aX.z*uCol[6]*uLit[6];
float n=.5+.5*sin(aP.x*9.+sin(aP.y*7.)*2.)*sin(aP.z*8.+aP.y*5.);vS=come(clamp((aP.y+5.9)/6.57,0.,1.),n);gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(aP+aN*(1.-vS)*.10,1.);}`,
  V + `in vec3 vN,vP,vL,vC;in float vS;uniform vec3 uEye,uKey,uRim;uniform float uT,uBack,uGlass,uInk,uNear,uMo,uMT;uniform vec3 uBlood;out vec4 o;
` + WAVE + `float hx(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float nx(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(hx(i),hx(i+vec3(1,0,0)),f.x),mix(hx(i+vec3(0,1,0)),hx(i+vec3(1,1,0)),f.x),f.y),mix(mix(hx(i+vec3(0,0,1)),hx(i+vec3(1,0,1)),f.x),mix(hx(i+vec3(0,1,1)),hx(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec3 grain(vec3 p,float k){vec2 e=vec2(.35,0.);float a=nx(p*k);return vec3(nx(p*k+e.xyy)-a,nx(p*k+e.yxy)-a,nx(p*k+e.yyx)-a);}
void main(){vec3 N=normalize(vN),v=normalize(uEye-vP);float fine=0.,web=0.;if(uNear>.01&&uBack<.5){float px=length(fwidth(vP));fine=uNear*smoothstep(.55,.12,px*44.);if(fine>.01){vec3 b=grain(vP,44.)*.55+grain(vP+3.1,118.)*.34*smoothstep(.6,.15,px*118.);b-=N*dot(b,N);N=normalize(N-b*fine*.42);vec3 q=vP*23.+vec3(nx(vP*31.),nx(vP*31.+7.),nx(vP*31.+15.))*1.5;float a1=abs(nx(q)-.5),a2=abs(nx(q*2.3+4.)-.5),w1=max(.016,px*30.),w2=max(.020,px*62.);web=fine*(exp(-a1*a1/(w1*w1))*.75*min(1.,.016/w1+.25)+exp(-a2*a2/(w2*w2))*.45*min(1.,.020/w2));}}float lat=vP.y-.20*vP.z*vP.z+.10*(vP.x-.6),leaf=sin(lat*118.);N=normalize(N+vec3(.15,1.,0.)*vL.z*.42*cos(lat*118.));float c=dot(N,v);if(uBack>.5)c=-c;
float w=fwidth(c),a=smoothstep(.0,.14+w*1.6,c),f=1.-clamp(c,0.,1.),rim=f*f*f/(1.+w*2.),open=vL.x*vL.x*(1.-.35*vL.z*(.5-.5*leaf)),top=vL.y,d=max(dot(N,uKey),0.),e=max(dot(N,uRim),0.),s=pow(max(dot(N,normalize(v+uKey)),0.),42.);
rim=mix(rim,rim*f*(1.25+.9*f),uInk);if(uBack>.5){o=vec4(vC*rim*open*(.30-.18*uInk)*uGlass*vS,1.);return;}
float flow=.5+.5*sin(vP.x*5.-uT*.55+sin(vP.y*6.+uT*.3)*1.6+vP.z*4.);
float g=(vL.x*.62+vL.y*.38)*11.,gw=max(fwidth(g),1e-4),cut=(1.-smoothstep(.35,1.25,abs(fract(g)-.5)/gw))*(1.-smoothstep(.16,.42,gw))*(1.-vL.z*.7);
float k=1.-uInk;vec3 l=vC*(.007*k+(.30-.265*uInk)*d*d*d*open*open*(.10+.90*top*top)+(.17-.06*uInk)*e*e*e*open*open+(1.45*rim+.55*f*f*top*top*open*(k+uInk*.62*f*f))*(.10+.90*open)*(.80+.40*flow)+cut*(.055+.17*f+.12*d)*(.25+.75*open)*(1.-.45*uInk)+uInk*smoothstep(.62,.18,vL.x)*(.05+.30*f*f)*top)+mix(vC,vec3(dot(vC,vec3(.4))),.45)*(s*.50*open*top+rim*rim*.85*open);
l+=(uBlood*.8+vC*.35)*web*(.10+.34*d+.28*f*f)*(.25+.75*open)*(1.-vL.z*.6);if(uMo>.001){float wv=wave(vP+.05*sin(vP.yzx*13.)),net=pow(.5+.5*sin(vP.x*31.+sin(vP.y*27.+uMT*1.4)*1.7+vP.z*23.-uMT*2.3),3.);l+=min(uMo,1.3)*.75*wv*(vC*(.07+.45*f+.9*net*top)+vec3(dot(vC,vec3(.16)))*net*top)*(.15+.85*open)*(.4+.6*uInk+.3*(1.-uInk));}o=vec4(l*a*vS*uGlass,1.);}`],
  // blood vessels: thin glass tubes over the folds, a pulse of light runs from the trunk to the ends
  vein: [V + COME + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec3 aN;layout(location=3) in vec4 aD;layout(location=4) in vec3 aE;uniform mat4 uVP;uniform vec2 uRes;uniform vec3 uEye,uTint;uniform float uPx,uMin,uA;out vec3 vC,vQ;out float vS,vK;
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(aA,1.),B=uVP*vec4(aB,1.);vec3 q=t<.5?aA:aB,e=uEye-q;float d=length(e),c=dot(aN,e/d),w=mix(aD.x,aD.y,t)*uPx/d,l=uLit[int(aE.x+.5)];vC=vQ=vec3(0.);vS=vK=0.;
float s=come(clamp((q.y+5.9)/6.57,0.,1.),aE.y)*smoothstep(.08,.36,c)*uA*l;if(A.w<.02||B.w<.02||s<.004){gl_Position=vec4(2.,2.,2.,1.);return;}
vec2 g=(B.xy/B.w-A.xy/A.w)*uRes;float gl=length(g);g=gl>1e-3?g/gl:vec2(1.,0.);float p=max(w,uMin);vec4 z=t<.5?A:B;float e2=t<.5?-1.:1.,lp=gl*.5/p;z.xy+=(vec2(-g.y,g.x)*side+g*e2)*p*2./uRes*z.w;vQ=vec3(side,t<.5?-1.:lp+1.,lp);vS=mix(aD.z,aD.w,t);vK=smoothstep(uMin*1.2,uMin*4.,w);vC=uTint*s*min(1.,.30+w/uMin*.5);gl_Position=z;}`,
  V + `in vec3 vC,vQ;in float vS,vK;uniform float uT,uMo,uMT;out vec4 o;void main(){float x=length(vec2(vQ.x,vQ.y<0.?vQ.y:max(vQ.y-vQ.z,0.)));if(x>=1.)discard;float r=sqrt(max(0.,1.-x*x)),f=fract(vS*.72-uT*.17-uMT*.16),g=exp(-(1.-f)*13.)+exp(-f*60.),thin=(1.-x)*(1.-x)*(1.2+x),tube=(.42*r+.58*exp(-(vQ.x+.30)*(vQ.x+.30)*7.))*smoothstep(1.,.72,x);
o=vec4(vC*mix(thin,tube,vK)*(1.+1.6*g)+(vC*.4+vec3(dot(vC,vec3(.30))))*g*thin*(1.5+1.3*min(uMo,1.)),1.);}`],
  // the parts deep inside: glass of their own, only edges and slow bands of light
  core: [V + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in float aK;uniform mat4 uVP;uniform vec3 uCol[32];uniform float uLit[32];out vec3 vN,vP,vC;void main(){int k=int(aK+.5);vP=aP;vN=aN;vC=uCol[k]*uLit[k];gl_Position=uVP*vec4(aP,1.);}`,
  V + `in vec3 vN,vP,vC;uniform vec3 uEye,uKey;uniform float uA,uT;out vec4 o;void main(){vec3 N=normalize(vN),v=normalize(uEye-vP);float c=dot(N,v),b=step(c,0.),f=1.-min(abs(c),1.),w=fwidth(f),q=.5+.5*sin(vP.x*9.-uT*.7+vP.y*7.+sin(vP.z*11.+uT*.4)),s=pow(max(dot(N,normalize(v+uKey)),0.),50.)*(1.-b);
float y=(vP.y+vP.x*.35)*46.,yw=max(fwidth(y),1e-4),line=(1.-smoothstep(.3,1.3,abs(fract(y)-.5)/yw))*(1.-smoothstep(.12,.34,yw));o=vec4((vC*(.030+.95*f*f*f/(1.+w*3.)*(.7+.5*q)+.10*q*f+line*.10*(.3+f))+mix(vC,vec3(1.),.5)*(s*.42+pow(f,9.)*.40/(1.+w*4.)))*mix(1.,.34,b)*uA,1.);}`],
  // the bones of the spine
  bone: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aL;layout(location=3) in vec4 aI;layout(location=4) in vec4 aJ;layout(location=5) in vec4 aM;uniform mat4 uVP;out vec3 vN,vP;out vec2 vL;out float vS;flat out vec4 vM;flat out float vF;uniform float uMo;
` + WAVE + `void main(){vM=aM;vF=uMo*fall(aI.y);float q=aJ.z,cq=cos(q),sq=sin(q);vec3 p=aP,n=aN;p.x=p.x>.35?.35+(p.x-.35)*.55:p.x;p.xz=mat2(cq,sq,-sq,cq)*p.xz;n.xz=mat2(cq,sq,-sq,cq)*n.xz;vec2 t=aJ.xy;vec3 w=vec3(p.x*t.y+p.y*t.x,-p.x*t.x+p.y*t.y,p.z);vN=vec3(n.x*t.y+n.y*t.x,-n.x*t.x+n.y*t.y,n.z);
vS=come(aJ.w,h1(q));vL=aL.xy;vP=aI.xyz+w*aI.w*(.4+.6*vS);gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(vP,1.);}`,
  V + `in vec3 vN,vP;in vec2 vL;in float vS;flat in vec4 vM;flat in float vF;uniform vec3 uEye,uKey,uRim,uBone;uniform float uGlass;out vec4 o;
void main(){vec3 bone=mix(uBone,vM.rgb,min(vM.a,1.)),N=normalize(vN),v=normalize(uEye-vP);float c=dot(N,v),w=fwidth(c),a=smoothstep(0.,.16+w*1.8,c),f=(1.-clamp(c,0.,1.))/(1.+w*.8),d=max(dot(N,uKey),0.),e=max(dot(N,uRim),0.),s=pow(max(dot(N,normalize(v+uKey)),0.),36.);
o=vec4((bone*(.075+.34*d*d*vL.x+.22*e*e*e+1.10*f*f*f+min(vM.a,1.)*(.05+.16*d*vL.x))+mix(vec3(1.),bone,min(vM.a,1.)*.6)*(s*.34*vL.x+f*f*f*f*f*.50)+vF*(bone*(.55+1.1*d*vL.x+1.8*f*f)+vec3(1.)*(.10+.30*f+.50*s)))*(1.+max(vM.a-1.,0.))*a*vS*uGlass,1.);}`],
  // the skin of the body: only where we look along it, so its edge draws itself as one clean line of light
  skin: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;uniform mat4 uVP;out vec3 vN,vP;out float vS;
` + BREATH + `void main(){vP=breath(aP);vN=aN;vS=come((aP.y+5.9)/6.57,.5+.5*sin(aP.y*3.+aP.z*4.));gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(vP,1.);}`,
  V + `in vec3 vN,vP;in float vS;uniform vec3 uEye,uBone,uRim;uniform float uGlass,uT;out vec4 o;void main(){vec3 N=normalize(vN);float c=min(abs(dot(N,normalize(uEye-vP))),1.),f=1.-c,e=max(dot(N,uRim),0.);float top=smoothstep(-2.0,-2.9,vP.y),y=vP.y,w=.75+.25*sin(y*2.3+uT*.35+sin(vP.x*2.+vP.z*1.5)*1.4),tip=smoothstep(-3.6,-5.6,y);
o=vec4((uBone*(.004+.012*f*f+.20*pow(f,6.)*w+(.62-.20*tip)*pow(f,16.))+vec3(1.)*pow(f,24.)*.50)*(.10+.90*top)*smoothstep(0.,.035+fwidth(c)*2.2,c)*(1.+.5*e)*vS*uGlass,1.);}`],
  // nerve fibres, the cord, the ribs of light, the threads of the skin; light runs along them
  strand: [V + COME + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec3 aN;layout(location=3) in vec4 aD;layout(location=4) in vec3 aE;uniform mat4 uVP;uniform vec2 uRes;uniform vec3 uEye;uniform float uWide,uFrom;out vec3 vC;out float vS,vT,vH;
` + BREATH + `void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(uMo>.001?breath(aA):aA,1.),B=uVP*vec4(uMo>.001?breath(aB):aB,1.);if(A.w<.05||B.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec3 q=t<.5?aA:aB;float s=come(clamp((q.y+5.9)/6.57,0.,1.),fract(aE.z)),L=1.;
if(dot(aN,aN)>.2){float c=dot(aN,normalize(uEye-q));L=(.10+1.1*pow(max(1.-abs(c),0.),2.2))*(c<0.?.5:1.);}
int a=int(aD.x+.5),b=int(aD.y+.5);float k=t<.5?aE.x:aE.y;vC=mix(uCol[a]*uLit[a],uCol[b]*uLit[b],smoothstep(.2,.8,k))*mix(aD.z,aD.w,t)*L*s;vT=k;vH=aE.z;
if(max(vC.r,max(vC.g,vC.b))<.0012){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;d/=max(length(d),1e-4);vec4 p=t<.5?A:B;p.xy+=vec2(-d.y,d.x)*side*uWide*2./uRes*p.w;vS=side;gl_Position=p;}`,
  V + `in vec3 vC;in float vS,vT,vH;uniform float uT,uFlow,uGlass,uMo,uMT,uDown;out vec4 o;void main(){float m=min(uMo,1.),a=clamp(1.-abs(vS),0.,1.),w=vT*.8-uT*(.10+.09*fract(vH*7.3))*uFlow+vH*13.;if(m>.001)w=(uDown>.5?-1.:1.)*vT*(uDown>.5?2.2:.8)-uMT*(.16+.22*fract(vH*7.3))*abs(uFlow)+vH*13.;float f=fract(w),g=vH>1.?0.:exp(-(1.-f)*mix(22.,13.,m))+exp(-f*90.);
if(vH>1.)g=.45*m*(exp(-(1.-fract(vT*.5-uMT*(.10+.16*fract(vH*91.))+vH*61.))*7.));vec3 c=vC*(1.+(2.2+1.4*m)*g)+vec3(dot(vC,vec3(.45)))*g*(3.2+(vH>1.?-2.:1.6)*m);o=vec4(c*a*a*(3.-2.*a)*uGlass,1.);}`],
  model: [V + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 aD;
uniform mat4 uVP;uniform vec3 uEye;uniform float uPx,uT,uBuild,uGone,uSize,uGain,uMin;uniform vec3 uCol[32];uniform float uLit[32];out vec3 vC;
float h(float x){return fract(sin(x*78.233)*43758.5453);}
` + BREATH + WAVE + `void main(){int k=int(aD.x+.5);float r1=h(aD.w+.11),r2=h(aD.w+.37),r3=h(aD.w+.73);vec3 rd=normalize(vec3(r1,r2,r3)-.5+1e-4);
float s=clamp((uBuild*1.5-aD.z*.95-aD.w*.22)/.33,0.,1.);s=1.-pow(max(1.-s,0.),3.);
vec3 far=vec3(0.,-5.7+aD.z*5.2,0.)*(.35+.65*aD.z)+vec3(0.,-2.6*(1.-aD.z),0.)+rd*(1.1+2.2*r2);far.y-=1.2;
vec3 q=mix(far,aP,s);float g=clamp(uGone*1.35-r1*.35,0.,1.);g=g*g*(3.-2.*g);q+=(aN*.5+rd*.9)*g*(.6+1.3*r3)+vec3(0.,g*g*(.8*r2-.2),0.);
float mk=1.;if(uMo>.001){if(k>=7){float u=fract(uMT*(.035+.05*r2)+r3);q=breath(q);if(r1<.5){q.y-=(u-.5)*.34;mk=min(1.,sin(3.14159*u)*1.7);}mk*=1.+1.3*uMo*exp(-abs(fract(q.y*.30+uMT*.11)-.5)*9.);}else mk=1.+1.4*uMo*wave(aP);}
vec3 e=uEye-q;float d=length(e),nl=dot(aN,aN),c=dot(aN,e/d),f=max(1.-abs(c),0.);float L=nl<.25?1.:(.16+.84*pow(f,2.2))*(c<0.?.5:1.);
float px=uPx*uSize/d,b=min(1.,px/uMin);gl_PointSize=clamp(px,uMin,7.);b*=px>7.?px*px/49.:1.;
float a=aD.y*L*mix(.10+.5*s,1.,s*s)*step(.001,s)*(1.-g)*(1.-g)*uGain*uLit[k]*b*mk;vC=uCol[k]*a;gl_Position=a<.0015?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);o=vec4(vC*smoothstep(1.,.25,d),1.);}`],
  // the fine grains of a shape: they stream, swirl, rise and carry waves of light
  grain: [V + 'uniform sampler2D uN;' + ALIVE + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 aD;uniform mat4 uVP;uniform vec3 uEye,uCol[32];uniform float uPx,uGone,uSize,uGain,uMin;out vec3 vC;out float vG;
float h(float x){return fract(sin(x*78.233)*43758.5453);}
void main(){int k=int(aD.x+.5),g=int(aD.z+.5);float r1=h(aD.w+.11),r2=h(aD.w+.37),r3=h(aD.w+.73),a=aD.y,size=1.;vG=0.;vec3 q=aP,rd=normalize(vec3(r1,r2,r3)-.5+1e-4);
if(uMo<.001){if(aN.x>.5)a=0.;}
else if(uForm==1||uForm==4){vec4 c=gr(g,0),c0=gr(g,1),x=gr(g,2);vec3 o=aP-c0.xyz;
if(aN.x>.5){vec3 n;float m=moonA(aN.y);q=c.xyz+ringAt(aN.y,m,n)*c0.w*aN.z;vG=1.;}
else{float l=length(o)/c0.w;if(uForm==1){if(r1<.42){float u=fract(x.w*(.045+.05*r2)+r3),z=mix(1.5,.30,u);o*=z;l*=z;a*=sin(PI*u)*1.9;}o=turn(o,x.xyz,c.w*(1.9-1.15*min(l,1.3)));}else o=turn(o,x.xyz,c.w*(1.+1.5*(1.-min(l,1.))));
vec3 e1=normalize(cross(x.xyz,vec3(.3,.2,1.))),e2=cross(x.xyz,e1);float f=atan(dot(o,e2),dot(o,e1)+1e-5);
if(uForm==1){float m=.5+.5*cos(2.*f+5.5*log(l+.18)-c.w*2.2);a*=.45+3.2*m*m*m;}else{float y=dot(o,x.xyz)/c0.w,m=.5+.5*sin(f*2.+y*7.+sin(y*5.+x.w*.5)*1.6-x.w*.55);a*=.30+2.5*m*m*m;}q=c.xyz+o;}}
else if(uForm==2){float t=aP.y/uW.z+.5,u=fract(uWT*(.045+.06*r1)+r2),d=(u-.5)*.20,t2=t+d;a*=sin(PI*u)*1.55*smoothstep(-.02,.03,t2)*smoothstep(1.02,.97,t2);q.y+=d*uW.z;float b=d*uW.w*PI+uW.x;q.xz=spun(aP.xz,b);float w=(uW.y-t2)*15.;a*=.85+2.6*(w>0.?exp(-w*.9):exp(w*5.))+1.3*beat(t2*1.5-uWT*.16,9.);}
else if(uForm==5){if(aN.x>1.5){float r=aN.y,f=aN.z-uWT*.16/(r+.14),m=.5+.5*cos(3.*f+7.*log(r+.05)+uWT*1.1);a*=(.35+2.9*m*m)*smoothstep(.56,.34,r);q=vec3(cos(f)*r,sin(f)*r*uW.w,aP.z+.05*sin(r*9.-uWT*1.5));}
else{float r=length(vec2(aP.x,aP.y/uW.w)),f=atan(aP.y/uW.w,aP.x+1e-5),u=fract(uWT*(.10+.16*r1)+r2);if(r3<.45){r=mix(.16,gr(g,1).w*1.10,u*(.75+.25*u));a*=sin(PI*u)*1.7;}q=burst(r,f,.42-.16*r*r+(aP.z-.42+.16*dot(vec2(aP.x,aP.y/uW.w),vec2(aP.x,aP.y/uW.w))),gr(g,0).x);float w=fract(r*.55-uWT*.30+float(g)*.37);a*=.7+1.5*(exp(-(1.-w)*4.)+exp(-w*25.));}}
else if(uForm==6){float r=length(aP.xz),f=atan(aP.z,aP.x+1e-5),in1=clamp(1.15-r,0.,1.15),span=.35+.75*in1,u=fract(uWT*(.012+.42*in1*in1*in1+.05*in1)/span*(.8+.4*r1)+r2);
if(r<1.12){a*=min(1.,sin(PI*u)*1.8)*1.12;f+=span*(u-.5);}f+=galA(r);q=vec3(cos(f)*r,aP.y+(r>1.2?uEn*.05*r*sin(f+r3*TAU):0.),sin(f)*r);float arm=pow(.5+.5*cos(4.*(f-uW.x-2.6*(1.-r))),2.);a*=.78+(.5+1.9*arm)*beat(r*1.25-uWT*.17,4.5)*step(r,1.3);}
float t=clamp(uGone*1.35-r1*.35,0.,1.);t=t*t*(3.-2.*t);q+=rd*.9*t*(.6+1.3*r3)+vec3(0.,t*t*(.8*r2-.2),0.);float d=length(uEye-q),px=uPx*uSize*size/d,b=min(1.,px/uMin);gl_PointSize=clamp(px,uMin,7.);b*=px>7.?px*px/49.:1.;if(vG>.5){gl_PointSize=clamp(uPx*.25/d,9.,110.);b=1.;}
a*=(1.-t)*(1.-t)*uGain*b;vC=uCol[k]*a;gl_Position=a<.0015?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;in float vG;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);if(vG>.5){float r=sqrt(d);if(r>1.)discard;o=vec4(vC*(smoothstep(.17,.11,r)*(.75+.5*clamp(dot(p,vec2(-4.,-4.)),-1.,1.))+exp(-r*7.)*.45*(1.-r)),1.);return;}o=vec4(vC*smoothstep(1.,.25,d),1.);}`],
  // a note: a white-hot point in a halo of its colour
  note: [V + NOTE + `uniform float uSize,uMax,uIn,uRing;out vec3 vC;out float vR;out float vW;flat out vec3 vG;
void main(){vec4 p=at(gl_VertexID,0),s=at(gl_VertexID,1),c=at(gl_VertexID,2);if(uIn>.01&&s.y<1.9){float q=dot(normalize(p.xyz-vec3(.05,-.08,0.)),normalize(uEye-p.xyz));s.y*=mix(1.,mix(.20,1.,smoothstep(-.30,.30,q)),uIn);}float d=length(uEye-p.xyz),r=uPx*s.x*uSize/d,R=clamp(r*5.5,3.,uMax);vG=vec3(c.a*step(.2,s.y),0.,0.);if(vG.x>.1)R=max(R,uRing);vG.y=R*.5;vG.z=min(.80,uRing*.62/vG.y);vR=R/max(r,.55);
float keep=min(1.,r/.55);vC=c.rgb*s.y*keep*keep;vW=clamp(.35+.5*s.y,0.,1.);gl_PointSize=R;gl_Position=s.y<.004?vec4(2.,2.,2.,1.):uVP*vec4(p.xyz,1.);}`,
  V + `in vec3 vC;in float vR;in float vW;flat in vec3 vG;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);if(d>1.)discard;float ring=0.;if(vG.x>.1){float an=atan(gl_PointCoord.y*2.-1.,gl_PointCoord.x*2.-1.+1e-5);ring=(1.-smoothstep(.35,1.25,abs(d-vG.z)*vG.y))*(vG.x>.7?1.:smoothstep(-.1,.1,sin(an*7.)));}float q=d*vR,k=exp(-q*q*1.7),h=(exp(-q*1.5)*.30+exp(-q*.55)*.045)*(1.-d)*(1.-d);vec2 x=abs(gl_PointCoord*2.-1.);float g=vW>.72?(exp(-x.x*vR*3.2-x.y*vR*.42)+exp(-x.y*vR*3.2-x.x*vR*.42))*(vW-.72)*1.5*(1.-d):0.;
o=vec4(mix(vC,vec3(dot(vC,vec3(.34))*1.8),clamp(k*(vW+.15),0.,1.))*(k*1.6+g)+vC*h+(vC*.5+vec3(min(1.,dot(vC,vec3(.5)))))*ring*.62,1.);}`],
  link: [V + NOTE + WAY + `layout(location=0) in vec3 aE;uniform float uSeg;uniform vec2 uRes;uniform float uWide;out vec3 vC;out float vS,vT,vH;
void main(){int a=int(aE.x),b=int(aE.y);float t=float(gl_VertexID/2)/uSeg,side=float(gl_VertexID%2)*2.-1.;
float e=1./uSeg,h=own(min(a,b),max(a,b));vT=t;vH=h;vec4 p=uVP*vec4(road(a,b,t),1.),q=uVP*vec4(road(a,b,t<.999?t+e:t-e),1.);if(p.w<.02||q.w<.02){gl_Position=vec4(2.,2.,2.,1.);return;}
vec2 dir=(q.xy/q.w-p.xy/p.w)*uRes*(t<.999?1.:-1.);dir=dir/max(length(dir),1e-4);vec2 n=vec2(-dir.y,dir.x);vS=side;vec3 ca=at(a,2).rgb,cb=at(b,2).rgb;
vC=mix(ca,cb,smoothstep(.1,.9,t))*aE.z*(.55+.45*abs(t*2.-1.))*(.30+1.25*h*h*h)*clamp(at(a,3).w,0.,1.)*clamp(at(b,3).w,0.,1.)*flip(at(a,0).xyz,at(b,0).xyz);p.xy+=n*side*uWide*2./uRes*p.w;gl_Position=p;}`,
  V + `in vec3 vC;in float vS,vT,vH;uniform float uT,uMo,uMT;out vec4 o;void main(){float a=clamp(1.-abs(vS),0.,1.),f=fract(vT*.7-uT*(.06+.07*fract(vH*5.1))-uMT*(.10+.16*fract(vH*3.7))+vH*9.),g=exp(-(1.-f)*mix(16.,10.,min(uMo,1.)))+min(uMo,1.)*exp(-f*50.);o=vec4(vC*(smoothstep(.38,1.,a)*1.55+a*a*.40)*(1.-.15*min(uMo,1.)+(1.5+2.6*min(uMo,1.))*g),1.);}`],
  // the sparks that run along the lit links
  spark: [V + NOTE + WAY + `layout(location=0) in vec4 aS;uniform float uAll;out vec3 vC;
void main(){int a=int(aS.x),b=int(aS.y);float t=fract(uT*(.16+.2*aS.w)+aS.w*7.3);vec3 q=road(a,b,t);float d=length(uEye-q);
float i=aS.z*sin(3.14159*t)*uAll*flip(at(a,0).xyz,at(b,0).xyz);vC=mix(at(a,2).rgb,vec3(1.),.55)*i;gl_PointSize=clamp(uPx*.030/d,2.5,16.);gl_Position=i<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);if(d>1.)discard;o=vec4(vC*(exp(-d*d*7.)+.18*(1.-d)),1.);}`],
  // the couriers: a light with a long tail on its way along a real link, and its head
  comet: [V + NOTE + WAY + `layout(location=0) in vec4 aS;uniform vec2 uRes;uniform float uWide,uSeg;out vec3 vC;out vec2 vS;
` + BOW + `void main(){int a=int(aS.x+.5),b=int(aS.y+.5);float k=float(gl_VertexID/2)/uSeg,side=float(gl_VertexID%2)*2.-1.,h=min(aS.z,1.),l=max(aS.z-.5,0.),t=mix(h,l,k),e=.02;if(aS.w<.01){gl_Position=vec4(2.,2.,2.,1.);return;}
vec4 p=uVP*vec4(bow(a,b,t),1.),q=uVP*vec4(bow(a,b,t>e?t-e:t+e),1.);if(p.w<.05||q.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(q.xy/q.w-p.xy/p.w)*uRes*(t>e?1.:-1.);d/=max(length(d),1e-4);
float f=clamp((aS.z-t)*2.,0.,1.);vS=vec2(side,f);vC=mix(at(b,2).rgb,vec3(1.),.42*(1.-f)*(1.-f))*aS.w*min(uMo,1.)*1.25*pow(1.-f,2.8)*smoothstep(0.,.10,aS.z)*flip(at(a,0).xyz,at(b,0).xyz)*clamp(at(a,3).w,0.,1.)*clamp(at(b,3).w,0.,1.);p.xy+=vec2(-d.y,d.x)*side*uWide*(1.-.8*f)*2./uRes*p.w;gl_Position=p;}`,
  V + `in vec3 vC;in vec2 vS;out vec4 o;void main(){float a=clamp(1.-abs(vS.x),0.,1.);o=vec4(vC*(a*a*.9+smoothstep(.55,1.,a)*.9),1.);}`],
  head: [V + NOTE + WAY + `layout(location=0) in vec4 aS;out vec3 vC;` + BOW + `void main(){int a=int(aS.x+.5),b=int(aS.y+.5);float t=min(aS.z,1.);vec3 q=bow(a,b,t);float i=aS.w*min(uMo,1.)*smoothstep(0.,.10,aS.z)*(1.-smoothstep(1.,1.16,aS.z))*flip(at(a,0).xyz,at(b,0).xyz)*clamp(at(a,3).w,0.,1.);vC=mix(at(b,2).rgb,vec3(1.),.6)*i;gl_PointSize=clamp(uPx*.095/length(uEye-q),7.,46.);gl_Position=i<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);if(d>1.)discard;o=vec4(vC*(exp(-d*d*38.)*2.2+exp(-d*6.)*.50*(1.-d)),1.);}`],
  // the dust round the big notes, and the burst of the one he picks
  dust: [V + NOTE + `layout(location=0) in vec2 aO;uniform float uDust;uniform vec4 uBurst;out vec3 vC;
void main(){int i=int(aO.x);vec4 p=at(i,0),s=at(i,1);float a=hash(aO.y+.13),b=hash(aO.y+.41),c=hash(aO.y+.77),r=s.x*(1.6+7.5*pow(c,1.7));vec3 u=dirOf(a+uT*.012*(b-.5)+uMT*(.05+.16*(1.-c))*(b<.5?-1.:1.)*.6,b);r*=1.+.10*min(uMo,1.)*sin(uMT*.7+a*40.);float l=s.y*uDust*(1.-.75*c);
if(int(uBurst.x)==i&&uBurst.y>0.){float k=uBurst.y,z=1.-pow(max(1.-k,0.),3.);r+=z*(.10+.42*c)*uBurst.z;l+=(1.-k)*(1.-k)*2.6*step(.001,k);}
vec3 q=p.xyz+u*r;float d=length(uEye-q);vC=mix(at(i,2).rgb,vec3(1.),.35)*l;gl_PointSize=clamp(uPx*.0085/d,1.6,9.);gl_Position=l<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;o=vec4(vC*smoothstep(1.,.1,dot(p,p)),1.);}`],
  // the light behind a note that flies
  trail: [V + NOTE + `uniform vec2 uRes;uniform float uWide;out vec3 vC;out vec2 vS;
void main(){int i=gl_InstanceID;vec4 p=at(i,0),v=at(i,3),s=at(i,1);float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.,sp=length(v.xyz);if(sp<.02||s.y<.34){gl_Position=vec4(2.,2.,2.,1.);return;}
vec4 A=uVP*vec4(p.xyz,1.),B=uVP*vec4(p.xyz-v.xyz,1.);if(A.w<.05||B.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;float l=length(d);d/=max(l,1e-3);vec4 q=t<.5?A:B;
q.xy+=vec2(-d.y,d.x)*side*uWide*(1.-.6*t)*2./uRes*q.w;vS=vec2(side,t);vC=at(i,2).rgb*s.y*min(1.,sp*3.)*smoothstep(2.,14.,l)*.55;gl_Position=q;}`,
  V + `in vec3 vC;in vec2 vS;out vec4 o;void main(){float a=clamp(1.-abs(vS.x),0.,1.),t=clamp(1.-vS.y,0.,1.);o=vec4(vC*a*t*t,1.);}`],
  star: [V + `layout(location=0) in vec4 aS;uniform mat4 uVP;uniform vec3 uEye;uniform float uDpr,uA,uMT,uMo;uniform vec3 uTint;out vec3 vC;out float vB;
void main(){float b=aS.w,w=uMT*(.0045+.010*b);vec3 s=aS.xyz;s.xz=mat2(cos(w),sin(w),-sin(w),cos(w))*s.xz;w*=.45;s.xy=mat2(cos(w),sin(w),-sin(w),cos(w))*s.xy;vec3 q=uEye+s*30.;vB=b;gl_PointSize=uDpr*(b>.93?9.:1.1+1.7*b);vC=mix(vec3(.8,.92,.95),uTint,.35*step(.8,b))*(b>.93?.75:.10+.42*b*b)*uA*(1.+.35*min(uMo,1.)*sin(uMT*(.5+b)+b*91.));gl_Position=uVP*vec4(q,1.);}`,
  V + `in vec3 vC;in float vB;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=length(p);if(d>1.)discard;o=vec4(vB>.93?vC*(exp(-d*d*42.)*1.5+exp(-d*5.)*.22*(1.-d)):vC*(1.-d*d),1.);}`],
  // rings, beams, edges: a line with a bright head (aM: how bright, turns per second, 0 plain / 1 fades from B to A, colour number)
  line: [V + 'uniform sampler2D uN;' + ALIVE + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec4 aM;layout(location=3) in vec2 aF;uniform mat4 uVP;uniform vec2 uRes;uniform float uT,uWide,uA;uniform vec3 uCol[32];out vec3 vC;out float vS;
vec3 sp(vec3 p,float w){float a=w*uT,c=cos(a),s=sin(a);return vec3(p.x*c-p.z*s,p.y,p.x*s+p.z*c);}
// where a point of a line is now, and how bright. kinds: forms.js
vec3 go(vec3 p,out float i){i=1.;int k=int(aM.z+.5),g=int(aM.y+.5);if(uMo<.001){if(k>3)i=0.;return k==0?sp(p,aM.y):p;}
if(k==0){bool beam=aM.y<.0151&&aM.y>.0149;p.xz=spun(p.xz,uWT*(beam?.24:aM.y*1.6+.03));return p;}
if(k<4){float t=p.y/uW.z+.5,w=(uW.y-t)*15.,s=w>0.?exp(-w*.9):exp(w*5.);if(k==1){float c=t*uW.w*PI,a=atan(p.z,p.x+1e-5)-c;a=mod(a+PI*.5,PI)-PI*.5;float r=length(p.xz),b=uWT*.75;vec2 d=spun(vec2(r-.9,a*.9),b);float f=atan(p.z,p.x+1e-5)-a+d.y/.9;r=.9+d.x;p.xz=vec2(cos(f),sin(f))*r;i=.72+2.4*beat(t*1.5-uWT*.16,7.)+1.1*s;}
else if(k==2)i=.55+4.*beat(t*.75-uWT*.13,20.)+3.*s;else i=.5+3.*beat(t-uWT*.21,8.)+2.*beat(-t-uWT*.13,12.);p.xz=spun(p.xz,uW.x);return p;}
if(k==4){float a=p.x*TAU+uWT*.5,t=uW.y-p.z*.016;i=smoothstep(-.03,.07,t)*smoothstep(1.03,.93,t)*(.55+1.3*beat(p.x*2.+p.z*.3,3.))*min(uMo,1.);float r=p.y*(1.+.02*sin(a*3.+uWT));return vec3(cos(a)*r,(t-.5)*uW.z,sin(a)*r);}
if(k==5){vec4 c=gr(g,0),c0=gr(g,1);vec3 n;float f=p.x*TAU;i=(.30+1.9*beat(p.x-moonA(floor(p.z+.001))/TAU,3.6))*uEn;vec3 o=ringAt(p.z,f,n);return c.xyz+o*c0.w*p.y;}
if(k==6){int b=int(p.y+.5);vec4 A=gr(g,0),B=gr(b,0);float ra=gr(g,1).w,rb=gr(b,1).w,t=p.x,cy=uWT*.19+p.z*.618,n=floor(cy),u=fract(cy);vec3 d=normalize(B.xyz-A.xyz),sd=normalize(cross(d,vec3(.2,.3,1.)));float tw=k1(n+p.z)*TAU;vec3 up=turn(sd,d,tw);vec3 a=A.xyz+normalize(d+up*.55)*ra,e=B.xyz+normalize(-d+up*.55)*rb;vec3 q=mix(a,e,t)+up*(ra+rb)*.17*sin(PI*t);float w=sin(PI*t);q+=(up*sin(t*17.+uWT*5.+p.z)+cross(d,up)*sin(t*23.-uWT*6.2+p.z*2.))*min(.0045,.016*length(e-a))*w;
float h=u*3.2;i=smoothstep(h-.02,h-.10,t)*smoothstep(h-1.5,h-.7,t)*smoothstep(1.,.82,u)*(1.+2.*exp(-abs(h-t)*9.))*uEn;return q;}
if(k==7){float cy=uWT*(.085+.02*k1(p.y))+p.y*.618,n=floor(cy),u=fract(cy)*4.2,a=k1(n+p.y*3.)*TAU,b=k1(n*1.7+p.y),e=k1(n*2.3+p.y*5.);vec3 s=vec3(cos(a)*(1.3+b),.35+.9*(e-.5),sin(a)*(1.3+b)),d=normalize(vec3(-sin(a)+.5*(b-.5),-.45*(e-.3),cos(a)));float h=u*2.1-.9;vec3 q=s+d*(h-.62*(1.-p.x));i=p.x*p.x*sin(PI*clamp(u,0.,1.))*uEn*2.;return q;}
if(k==8){float r=p.y,a=p.x+uWT*p.z;i=(1.1+1.6*beat(p.x/TAU*2.-uWT*.1*sign(p.z),3.))*uEn;return vec3(cos(a)*r,sin(a)*r*uW.w,.42-.16*r*r+uEn*.07*sin(r*4.6-uWT*1.3));}
float u=fract(uWT*(.34+.22*k1(p.z*9.))+p.z*7.),F=gr(g,1).w*1.12,r=mix(.12,F,u*(.35+.65*u)),len=.05+.24*u;r=max(.06,r-len*(1.-p.x));i=p.x*p.x*sin(PI*u)*1.8*uEn;return burst(r,p.y,.42-.16*r*r,gr(g,0).x);}
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;float ia,ib;vec4 A=uVP*vec4(go(aA,ia),1.),B=uVP*vec4(go(aB,ib),1.);float n=.05;if(A.w<n&&B.w<n||max(ia,ib)<.004){gl_Position=vec4(2.,2.,2.,1.);return;}
if(A.w<n)A=mix(B,A,(B.w-n)/(B.w-A.w));if(B.w<n)B=mix(A,B,(A.w-n)/(A.w-B.w));vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;d/=max(length(d),1e-4);vec4 q=t<.5?A:B;q.xy+=vec2(-d.y,d.x)*side*uWide*2./uRes*q.w;vS=side;vC=uCol[int(aM.w+.5)]*aM.x*uA*mix(aF.x*ia,aF.y*ib,t);gl_Position=q;}`,
  V + `in vec3 vC;in float vS;out vec4 o;void main(){float a=clamp(1.-abs(vS),0.,1.);o=vec4(vC*(smoothstep(.30,1.,a)*1.15+a*a*.45),1.);}`],
  // a glass sphere: the exact ball behind every point of the picture, with fine lines of latitude, a lit edge, a highlight and the light it gathers below
  orb: [V + 'uniform sampler2D uN;' + ALIVE + `layout(location=0) in vec4 aO;layout(location=1) in vec2 aC;flat out vec4 vX;flat out float vTg;uniform mat4 uVP;uniform vec3 uEye;uniform vec3 uCol[32];out vec3 vW,vC;flat out vec4 vO;
void main(){vec2 c=vec2(float(gl_VertexID%2),float(gl_VertexID/2))*2.-1.;vec4 O=aO;vX=vec4(0.,1.,0.,0.);vTg=0.;if(uMo>.001){int g=int(aC.y+.5);vec4 m=gr(g,0),x=gr(g,2);O.xyz=m.xyz;vX=vec4(x.xyz,m.w);vTg=x.w;}vec3 e=uEye-O.xyz;float d=length(e);vec3 f=e/d,r=normalize(cross(vec3(0.,1.,.001),f)),u=cross(f,r);float k=O.w*d/sqrt(max(d*d-O.w*O.w,1e-3))*1.05;vO=O;vC=uCol[int(aC.x+.5)];vW=O.xyz+(r*c.x+u*c.y)*k;gl_Position=d<O.w*1.1?vec4(2.,2.,2.,1.):uVP*vec4(vW,1.);}`,
  V + `in vec3 vW,vC;flat in vec4 vO,vX;flat in float vTg;uniform vec3 uEye,uKey,uRim;uniform float uA,uT,uMo;
vec3 own(vec3 n){if(uMo<.001)return n;vec3 k=vX.xyz,a=normalize(cross(k,vec3(.3,.2,1.))),b=cross(k,a);float c=cos(vX.w),s=sin(vX.w),x=dot(n,a),z=dot(n,b);return vec3(x*c+z*s,dot(n,k),-x*s+z*c);}
// weather inside the glass: bands that drift at their own pace and curl
float sky(vec3 n){float f=atan(n.z,n.x+1e-5),y=n.y,w=sin(y*9.+sin(f*2.+vTg*.35)*.9+sin(f*3.-vTg*.5+y*6.)*.7),c=.5+.5*sin(f*3.+y*5.+w*1.5-vTg*.6);return max(0.,w)*max(0.,w)*.6+c*c*c*.8;}
out vec4 o;
float net(vec3 n){float s=uMo<.001?uT*.05:0.,x=atan(n.z,n.x+1e-5)*.15915*36.+s*6.,y=asin(clamp(n.y,-1.,1.))*.31831*18.,q=sqrt(max(0.,1.-n.y*n.y)),wx=min(fwidth(x),fwidth(fract(x*.5)*2.)),wy=fwidth(y);return (1.-smoothstep(0.,1.4,abs(fract(x)-.5)/max(wx,1e-4)))*smoothstep(.15,.5,q)*(1.-smoothstep(.10,.38,wx))+(1.-smoothstep(0.,1.4,abs(fract(y)-.5)/max(wy,1e-4)))*(1.-smoothstep(.10,.38,wy));}
void main(){vec3 D=normalize(vW-uEye),oc=uEye-vO.xyz;float b=dot(oc,D),q=sqrt(max(dot(oc,oc)-b*b,0.)),w=max(fwidth(q),1e-5),a=clamp((vO.w-q)/w,0.,1.);float h=sqrt(max(vO.w*vO.w-q*q,0.));vec3 n=(oc+D*(-b-h))/vO.w,m=(oc+D*(-b+h))/vO.w;float c=clamp(dot(n,-D),0.,1.),f=1.-c;
vec3 n1=own(n),m1=own(m);float near=net(n1),far=net(m1),air=min(uMo,1.)*(sky(n1)*(.25+.75*c)*.075+sky(m1)*.045),s=pow(max(dot(n,normalize(uKey-D)),0.),420.),win=smoothstep(.80,.92,dot(n,uKey))*smoothstep(.02,.10,abs(fract(dot(n,cross(uKey,vec3(0.,1.,0.)))*3.)-.5)),low=pow(max(dot(m,-uKey),0.),5.),line=exp(-(vO.w-q)/w*.55);
o=vec4((vC*(.012+.05*f+.50*f*f*f*f+line*.75+low*.16+near*.12*(.35+.65*f)+far*.055+win*.05+air)+vec3(1.)*(s*.55+line*.12*max(dot(n,uRim),0.)+pow(f,6.)*.10))*a*uA,1.);}`],
  // a glass block: bright edges, a second frame inside, the cells its notes sit in, a slanting sheen
  block: [V + 'uniform sampler2D uN;' + ALIVE + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 aO;layout(location=3) in vec2 aC;layout(location=4) in vec3 aL;uniform mat4 uVP;uniform vec3 uCol[32];out vec3 vW,vN,vC;out vec2 vU;flat out vec2 vH;flat out vec4 vL;
// one layer of the block: it fits the ones above and below without a seam, until it turns or slides. vL: a face that only shows when the layers part, own time, which pattern, light of the turning layer
void main(){float s=aC.y,lo=aL.x<.5?-aO.w:(aL.x-s*.5)*.072,hi=aL.x>s-1.5?aO.w:(aL.x+1.-s*.5)*.072;vec3 p=vec3(aP.x*aO.w,aP.y>0.?hi:lo,aP.z*aO.w),n=aN;bool in1=abs(aN.y)>.5&&(aN.y>0.?aL.x<s-1.5:aL.x>.5);vL=vec4(in1?0.:1.,0.,mod(aL.z,3.),0.);
vC=uCol[int(aC.x+.5)];vU=abs(aN.x)>.5?p.zy:abs(aN.y)>.5?p.xz:p.xy;vH=vec2(aO.w,aC.y);vec3 c=aO.xyz;
if(uMo>.001){int g=int(aL.z+.5);vec4 m=gr(int(aL.y+.5),3),x=gr(g,2);p.y+=m.y;p.xz=spun(p.xz,-m.x);n.xz=spun(n.xz,-m.x);p.xy=spun(p.xy,x.z);n.xy=spun(n.xy,x.z);p.yz=spun(p.yz,x.y);n.yz=spun(n.yz,x.y);p.xz=spun(p.xz,-x.x);n.xz=spun(n.xz,-x.x);c=gr(g,0).xyz;vL.y=x.w;vL.w=m.z;if(in1)vL.x=clamp(m.w*.5+m.z*.8,0.,.55);}
vW=c+p;vN=n;gl_Position=vL.x<.01?vec4(2.,2.,2.,1.):uVP*vec4(vW,1.);}`,
  V + `in vec3 vW,vN,vC;in vec2 vU;flat in vec2 vH;flat in vec4 vL;uniform vec3 uEye,uKey;uniform float uA,uT,uMo;out vec4 o;
float beat(float f,float k){f=fract(f);return exp(-(1.-f)*k)+exp(-f*k*5.);}
void main(){vec3 v=normalize(uEye-vW);float c=dot(vN,v),front=step(0.,c);vec2 u=abs(vU);float w=max(fwidth(vU.x)+fwidth(vU.y),1e-5)*.6,e=vH.x-max(u.x,u.y),i=abs(e-.022);vec2 g=abs(fract((vU+vH.x-.035)/.072)-.5)*.072;float cell=.072/w,grid=(1.-smoothstep(0.,1.2,min(g.x,g.y)/w))*step(.03,e)*smoothstep(5.,12.,cell);
float edge=exp(-e/w*.55),frame=(1.-smoothstep(0.,1.2,i/w))*step(.021,max(vH.x-min(u.x,u.y),0.))*smoothstep(.10,.16,vH.x),f=1.-abs(c),sheen=smoothstep(.10,.0,abs(fract((vU.x+vU.y*.8)/vH.x*.32+.18+uT*.012)-.5)-.05),glow=exp(-e*26.),mo=min(uMo,1.),run=0.,cells=0.;
if(mo>.001){float n=vH.y,an=atan(vU.y,vU.x+1e-5)*.15915;run=mo*(beat(an-vL.y*.16+vL.z*.3,7.)+.7*beat(-an-vL.y*.10,10.));vec2 q=(vU+n*.036)/.072,id=clamp(floor(q),0.,n-1.),l=abs(fract(q)-.5);float in2=step(.034,e)*(1.-smoothstep(.34,.47,max(l.x,l.y)));float w1=vL.z<.5?(id.y+.5)/n:vL.z<1.5?(id.x+id.y+1.)/(2.*n):(id.y*n+(mod(id.y,2.)<.5?id.x:n-1.-id.x)+.5)/(n*n);cells=mo*in2*(beat(w1-vL.y*(vL.z>1.5?.13:.30),vL.z>1.5?11.:6.)*.17+vL.w*.07);}
o=vec4((vC*(edge*(.80+1.25*run)+frame*(.20+.35*run)+cells+vL.w*.05*mo+grid*.075+glow*.10+.010+.10*f*f*f+sheen*.022*front)+vec3(1.)*(edge*(.14+.42*run)+pow(max(dot(reflect(-v,vN),uKey),0.),24.)*.25*front))*mix(.45,1.,front)*vL.x*uA,1.);}`],
  sun: [V + `uniform mat4 uVP;uniform vec2 uRes;uniform float uPx,uA;uniform vec3 uEye;out vec2 vP;void main(){vec2 c=vec2(float(gl_VertexID%2),float(gl_VertexID/2))*2.-1.;vP=c;vec4 p=uVP*vec4(0.,0.,0.,1.);p.xy+=c*uPx*.62/length(uEye)*2./uRes*p.w;gl_Position=uA<.01?vec4(2.,2.,2.,1.):p;}`,
  V + `in vec2 vP;uniform float uA,uMT,uMo;uniform vec3 uTint;out vec4 o;void main(){float d=length(vP);if(d>1.)discard;float an=atan(vP.y,vP.x+1e-5)+uMT*.11,sp=pow(.5+.5*sin(an*9.+sin(an*4.)*2.2),7.)+.7*pow(.5+.5*sin(an*17.-sin(an*3.)*3.),9.);float s=exp(-d*d*420.)*7.+exp(-d*18.)*1.1+exp(-d*4.5)*.16*(1.-d)+sp*exp(-d*7.5)*(.38+.16*min(uMo,1.)*sin(an*2.+uMT*.9))*(1.-d);float ray=(exp(-abs(vP.x)*90.)+exp(-abs(vP.y)*90.))*pow(max(1.-d,0.),5.)*.5;o=vec4((mix(uTint,vec3(1.),.75)*s+vec3(1.)*ray)*uA,1.);}`],
};
const QUAD = V + 'out vec2 u;void main(){u=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(u*2.-1.,0.,1.);}';
const DOWN = V + `in vec2 u;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;vec3 f(vec2 d){vec3 c=min(texture(s,u+d*px).rgb,40.);return first>.5?c/(1.+max(c.r,max(c.g,c.b))*.16):c;}
void main(){vec3 c=f(vec2(0.))*.125+(f(vec2(-2.,-2.))+f(vec2(2.,-2.))+f(vec2(-2.,2.))+f(vec2(2.,2.)))*.03125+(f(vec2(0.,-2.))+f(vec2(-2.,0.))+f(vec2(2.,0.))+f(vec2(0.,2.)))*.0625+(f(vec2(-1.,-1.))+f(vec2(1.,-1.))+f(vec2(-1.,1.))+f(vec2(1.,1.)))*.125;o=vec4(c,1.);}`;
const UP = V + `in vec2 u;uniform sampler2D s;uniform vec2 px;uniform float k;out vec4 o;void main(){vec3 c=texture(s,u).rgb*4.;c+=(texture(s,u+vec2(-1.,0.)*px).rgb+texture(s,u+vec2(1.,0.)*px).rgb+texture(s,u+vec2(0.,-1.)*px).rgb+texture(s,u+vec2(0.,1.)*px).rgb)*2.;
c+=texture(s,u+vec2(-1.,-1.)*px).rgb+texture(s,u+vec2(1.,-1.)*px).rgb+texture(s,u+vec2(-1.,1.)*px).rgb+texture(s,u+vec2(1.,1.)*px).rgb;o=vec4(c/16.*k,1.);}`;
// soft shafts of light, away from the brain
const RAY = V + `in vec2 u;uniform sampler2D s;uniform vec2 uC;out vec4 o;void main(){vec2 d=(u-uC)*.045;vec3 c=vec3(0.);float w=1.,t=0.,n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));vec2 p=u-d*n;for(int i=0;i<20;i++){c+=texture(s,p).rgb*w;t+=w;w*=.90;p-=d;}o=vec4(c/t,1.);}`;
const LAST = V + `in vec2 u;uniform sampler2D s,b,r;uniform vec2 uRes,uC;uniform vec3 uBg,uMid,uGlow;uniform float uBloom,uExp,uT,uRay,uFog,uMo,uMT;out vec4 o;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}
void main(){vec2 q=(u-uC)*vec2(uRes.x/uRes.y,1.);float d=length(q),v=smoothstep(1.30,.18,length((u-.5)*vec2(1.05,1.)));float mo=min(uMo,1.);vec2 p=q*2.6+vec2(uT*.012,-uT*.009)+uMT*vec2(.045,-.030);float f=n2(p+n2(p*1.7+3.)*1.3)*.62+n2(p*2.3+7.)*.38;f=mix(1.,.45+1.15*f*f*1.6,uFog);
vec3 bg=mix(uBg,uMid,exp(-d*d*3.2)*f)*(.08+.92*v)+uGlow*(exp(-d*d*7.)*.55+exp(-d*2.4)*.45)*mix(1.,f,.5);
vec2 far=q-vec2(.30*sin(uMT*.23),.38*sin(uMT*.17+1.));bg+=mo*uGlow*exp(-dot(far,far)*9.)*.55*f;vec2 sd=vec2(cos(uMT*.07),sin(uMT*.07));float sw=dot(q,sd)-.62*sin(uMT*.37);float lamp=1.+mo*(.24*exp(-sw*sw*14.)-.06);
vec3 c=texture(s,u).rgb+texture(b,u).rgb*uBloom+texture(r,u).rgb*uRay*(1.-.65*mo);c*=lamp;float m=max(c.r,max(c.g,c.b)),k=1.-exp(-m*uExp);c=mix(c/max(m,1e-4),vec3(1.),smoothstep(0.,1.,1.-exp(-max(0.,m-.85)*.36)))*k;c=bg+c*(1.-bg*.6);float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));o=vec4(c+(n-.5)/255.,1.);}`;

/** canvas, the model (shape.js), how many notes, how many links can shine at once, the big notes (dust) -> { draw(state), notes, links, sparks (arrays to fill), upload(), ... } or null without WebGL2 */
export function light(canvas, M, N, CAP, seeds) {
  const g = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' }); if (!g) return null;
  const half = !!(g.getExtension('EXT_color_buffer_half_float') || g.getExtension('EXT_color_buffer_float')); g.getExtension('OES_texture_float_linear');
  const make = (vs, fs) => { const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS) && !g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); g.attachShader(p, h); }
    g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS) && !g.isContextLost()) throw new Error(g.getProgramInfoLog(p)); const U = {}, n = g.getProgramParameter(p, g.ACTIVE_UNIFORMS) || 0; for (let i = 0; i < n; i++) { const u = g.getActiveUniform(p, i).name; U[u.replace('[0]', '')] = g.getUniformLocation(p, u); } return { p, U }; };
  const buf = (data, use = g.STATIC_DRAW) => { const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, data, use); return b; };
  const vao = (list) => { const v = g.createVertexArray(); g.bindVertexArray(v); for (const [loc, b, size, stride = 0, off = 0, div = 0] of list) { g.bindBuffer(g.ARRAY_BUFFER, b); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, size, g.FLOAT, false, stride * 4, off * 4); g.vertexAttribDivisor(loc, div); } g.bindVertexArray(null); return v; };
  // light is never negative, broken or endless: one bad point would spread as a black block
  const P = {}, safe = (f) => f.replace('void main(){', 'void shade(){') + '\nvoid main(){shade();o=vec4(clamp(o.rgb,0.,40.),1.);}'; for (const k in SRC) P[k] = make(SRC[k][0], safe(SRC[k][1])); P.down = make(QUAD, DOWN); P.up = make(QUAD, UP); P.last = make(QUAD, LAST); P.ray = make(QUAD, RAY); const none = g.createVertexArray();
  const cloud = (m) => { const d = new Float32Array(m.n * 4); let s = 1; for (let i = 0; i < m.n; i++) { s = (s * 16807) % 2147483647; d[i * 4] = m.part[i]; d[i * 4 + 1] = m.amp[i]; d[i * 4 + 2] = m.rise ? m.rise[i] : 0; d[i * 4 + 3] = s / 2147483647; } return { n: m.n, v: vao([[0, buf(m.pos), 3], [1, buf(m.nor), 3], [2, buf(d), 4]]) }; };
  let body = cloud(M);
  // the notes: 4 rows a note: place | size, brightness | colour | speed, there
  const TH = Math.ceil(N / TW) * 4, notes = new Float32Array(TW * TH * 4), /* and under them two strips of 4 rows: the groups of the shape that is shown and of the one that leaves (alive.js) */ tex = g.createTexture(); g.bindTexture(g.TEXTURE_2D, tex); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA32F, TW, TH + 8, 0, g.RGBA, g.FLOAT, null); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.NEAREST);
  const links = new Float32Array(CAP * 3), bLink = buf(links, g.DYNAMIC_DRAW), vLink = vao([[0, bLink, 3, 0, 0, 1]]);   // from, to, how bright: only the ones that shine
  const NS = 220, sparks = new Float32Array(NS * 4), bSpark = buf(sparks, g.DYNAMIC_DRAW), vSpark = vao([[0, bSpark, 4]]);
  const NC = 64, comets = new Float32Array(NC * 4), bComet = buf(comets, g.DYNAMIC_DRAW), vComet = vao([[0, bComet, 4, 0, 0, 1]]), vHead = vao([[0, bComet, 4]]);
  const DU = 34, dust = new Float32Array(seeds.length * DU * 2); seeds.forEach((s, i) => { for (let j = 0; j < DU; j++) { dust[(i * DU + j) * 2] = s; dust[(i * DU + j) * 2 + 1] = i * 7.31 + j * 1.77; } }); const vDust = vao([[0, buf(dust), 2]]);
  const BU = 170, burst = new Float32Array(BU * 2), bBurst = buf(burst, g.DYNAMIC_DRAW), vBurst = vao([[0, bBurst, 2]]);
  const NST = 900, st = new Float32Array(NST * 4); { let s = 99; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let i = 0; i < NST; i++) { const z = r() * 2 - 1, a = r() * 6.2832, q = Math.sqrt(1 - z * z); st.set([Math.cos(a) * q, z, Math.sin(a) * q, r()], i * 4); } } const vStar = vao([[0, buf(st), 4]]);
  const CUBE = new Float32Array(216); { let k = 0; for (let a = 0; a < 3; a++) for (const s of [-1, 1]) for (const [u, v] of [[-1, -1], [1, -1], [-1, 1], [1, -1], [1, 1], [-1, 1]]) { const p = [0, 0, 0], n = [0, 0, 0]; p[a] = n[a] = s; p[(a + 1) % 3] = u; p[(a + 2) % 3] = v; CUBE.set([...p, ...n], k); k += 6; } }
  const kept = new Map(); function extras(x) { if (!x || !(x.lines || x.dust || x.orbs || x.blocks)) return null; let ex = kept.get(x); if (ex) return ex; const L = x.lines || [], n = L.length / 12, b = buf(new Float32Array(L)); ex = { n, b: [b], v: vao([[0, b, 3, 12, 0, 1], [1, b, 3, 12, 3, 1], [2, b, 4, 12, 6, 1], [3, b, 2, 12, 10, 1]]), dust: x.dust ? cloud(x.dust) : null, orbs: null, blocks: null };      // the lines, the grains, the glass of a shape
    if (x.orbs) { const o = buf(new Float32Array(x.orbs)); ex.b.push(o); ex.orbs = { n: x.orbs.length / 6, v: vao([[0, o, 4, 6, 0, 1], [1, o, 2, 6, 4, 1]]) }; } if (x.blocks) { const o = buf(new Float32Array(x.blocks)), c = buf(CUBE); ex.b.push(o, c); ex.blocks = { n: x.blocks.length / 9, v: vao([[0, c, 3, 6, 0], [1, c, 3, 6, 3], [2, o, 4, 9, 0, 1], [3, o, 2, 9, 4, 1], [4, o, 3, 9, 6, 1]]) }; } kept.set(x, ex); return ex; }

  // the real anatomy (anatomy.js): the glass brain, the bones, the skin, the lines
  let an = null; const mesh = (list, idx) => { const v = g.createVertexArray(); g.bindVertexArray(v); for (const [loc, data, size, type = g.FLOAT, norm = false, stride = 0, off = 0, div = 0] of list) { const b = data instanceof WebGLBuffer ? data : buf(data); g.bindBuffer(g.ARRAY_BUFFER, b); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, size, type, norm, stride, off); g.vertexAttribDivisor(loc, div); } if (idx) { const e = g.createBuffer(); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, e); g.bufferData(g.ELEMENT_ARRAY_BUFFER, idx, g.STATIC_DRAW); } g.bindVertexArray(null); return v; };
  function anatomy(a) { const w = buf(a.weights), i = buf(a.bones), s = buf(a.strands), U8 = g.UNSIGNED_BYTE, m = buf(new Float32Array(a.bones.length / 2), g.DYNAMIC_DRAW); an = { a, m, fine: null, vein: null, core: null, brain: mesh([[0, a.brain.pos, 3], [1, a.brain.nor, 3], [2, a.brain.light, 3, U8, true], [3, w, 4, U8, true, 8, 0], [4, w, 4, U8, true, 8, 4]], a.brain.idx), nB: a.brain.idx.length, bone: mesh([[0, a.bone.pos, 3], [1, a.bone.nor, 3], [2, a.bone.light, 3, U8, true], [3, i, 4, g.FLOAT, false, 32, 0, 1], [4, i, 4, g.FLOAT, false, 32, 16, 1], [5, m, 4, g.FLOAT, false, 0, 0, 1]], a.bone.idx), nO: a.bone.idx.length, many: a.bones.length / 8,
    skin: mesh([[0, a.shell.pos, 3], [1, a.shell.nor, 3]], a.shell.idx), nS: a.shell.idx.length, ...Object.fromEntries([['inner', 0, a.first], ['cord', a.first, a.cord - a.first], ['outer', a.cord, a.strands.length / 16 - a.cord]].map(([k, from, n]) => [k, { n, v: mesh([[0, s, 3, g.FLOAT, false, 64, from * 64, 1], [1, s, 3, g.FLOAT, false, 64, from * 64 + 12, 1], [2, s, 3, g.FLOAT, false, 64, from * 64 + 24, 1], [3, s, 4, g.FLOAT, false, 64, from * 64 + 36, 1], [4, s, 3, g.FLOAT, false, 64, from * 64 + 52, 1]]) }])), points: cloud(a.points) }; }
  // what comes a little later: the finer folds (pieces with their area weights), the vessels, the parts inside, the money on the bones
  const U8_ = g.UNSIGNED_BYTE; function finer(list) { if (an) an.fine = list.map((b) => { const w = buf(b.weights); return { n: b.idx.length, v: mesh([[0, b.pos, 3], [1, b.nor, 3], [2, b.light, 3, U8_, true], [3, w, 4, U8_, true, 8, 0], [4, w, 4, U8_, true, 8, 4]], b.idx) }; }); }
  function flesh(v, c) { if (!an) return; if (v) { const s = buf(v.seg), F = g.FLOAT; an.vein = { n: v.n, v: mesh([[0, s, 3, F, false, 64, 0, 1], [1, s, 3, F, false, 64, 12, 1], [2, s, 3, F, false, 64, 24, 1], [3, s, 4, F, false, 64, 36, 1], [4, s, 3, F, false, 64, 52, 1]]) }; } if (c) an.core = { n: c.n, v: mesh([[0, c.pos, 3], [1, c.nor, 3], [2, c.part, 1, U8_]], c.idx) }; }
  const bones = (rows) => { if (!an) return; g.bindBuffer(g.ARRAY_BUFFER, an.m); g.bufferSubData(g.ARRAY_BUFFER, 0, rows); };

  let W = 0, H = 0, chain = [], scene = null, many = 1, soft = null, deep = null, rays = null; const F = half ? [g.RGBA16F, g.HALF_FLOAT] : [g.RGBA8, g.UNSIGNED_BYTE];
  const target = (w, h) => { const t = g.createTexture(), f = g.createFramebuffer(); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, F[0], w, h, 0, g.RGBA, F[1], null); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.LINEAR); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); return { t, f, w, h }; };
  let calm = null; function size(w, h) { w = Math.max(2, w | 0); h = Math.max(2, h | 0); if (w === W && h === H) return; W = canvas.width = w; H = canvas.height = h; for (const x of [scene, rays, ...chain]) if (x) { g.deleteTexture(x.t); g.deleteFramebuffer(x.f); } if (soft) { g.deleteFramebuffer(soft.f); g.deleteRenderbuffer(soft.c); soft = null; } if (deep) g.deleteRenderbuffer(deep); scene = target(w, h); rays = target(Math.max(2, w >> 3), Math.max(2, h >> 3));
    // smooth edges (four samples a point) where the screen has the room for it, and a depth picture so the near folds hide the far ones
    many = 1; if (calm == null) calm = w * h < 2.4e6; if (half && calm) { const n = g.getInternalformatParameter(g.RENDERBUFFER, F[0], g.SAMPLES); if (n && n[0] >= 4) many = 4; } deep = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, deep); g.renderbufferStorageMultisample(g.RENDERBUFFER, many > 1 ? many : 0, g.DEPTH_COMPONENT24, w, h);
    if (many > 1) { const f = g.createFramebuffer(), c = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, c); g.renderbufferStorageMultisample(g.RENDERBUFFER, many, F[0], w, h); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.RENDERBUFFER, c); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, g.RENDERBUFFER, deep); soft = { f, c }; if (g.checkFramebufferStatus(g.FRAMEBUFFER) !== g.FRAMEBUFFER_COMPLETE) { g.deleteFramebuffer(f); g.deleteRenderbuffer(c); g.deleteRenderbuffer(deep); soft = null; many = 1; deep = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, deep); g.renderbufferStorage(g.RENDERBUFFER, g.DEPTH_COMPONENT24, w, h); } }
    if (!soft) { g.bindFramebuffer(g.FRAMEBUFFER, scene.f); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, g.RENDERBUFFER, deep); }
    chain = []; for (let i = 0; i < 7 && Math.min(w, h) > 12; i++) { w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); chain.push(target(w, h)); } }
  let wo = null; const use = (k, S) => { const { p, U } = P[k]; g.useProgram(p); if (U.uVP) g.uniformMatrix4fv(U.uVP, false, S.vp); if (U.uEye) g.uniform3fv(U.uEye, S.eye); if (U.uPx) g.uniform1f(U.uPx, S.px); if (U.uT) g.uniform1f(U.uT, S.t); if (U.uRes) g.uniform2f(U.uRes, W, H); if (U.uN) g.uniform1i(U.uN, 0); if (U.uMo) g.uniform1f(U.uMo, S.mo || 0); if (U.uMT) g.uniform1f(U.uMT, S.mt || 0); if (U.uWave) g.uniform4fv(U.uWave, S.waves); if (U.uFall) g.uniform2fv(U.uFall, S.fall); if (wo) { if (U.uForm) g.uniform1i(U.uForm, wo.id); if (U.uBand) g.uniform1i(U.uBand, TH + wo.slot * 4); if (U.uEn) g.uniform1f(U.uEn, wo.am); if (U.uWT) g.uniform1f(U.uWT, wo.T); if (U.uW) g.uniform4fv(U.uW, wo.u); } if (U.uCurve) g.uniform1f(U.uCurve, S.curve); if (U.uBend) g.uniform1f(U.uBend, S.bend || 0); if (U.uKey) g.uniform3fv(U.uKey, S.key); if (U.uRim) g.uniform3fv(U.uRim, S.rim); if (U.uGlass) g.uniform1f(U.uGlass, S.glass); if (U.uInk) g.uniform1f(U.uInk, S.ink || 0); if (U.uNear) g.uniform1f(U.uNear, S.near || 0); if (U.uBlood) g.uniform3fv(U.uBlood, S.blood); if (U.uBuild) g.uniform1f(U.uBuild, S.build); if (U.uGone) g.uniform1f(U.uGone, S.gone); if (U.uCol) g.uniform3fv(U.uCol, S.cols); if (U.uLit) g.uniform1fv(U.uLit, S.lits); if (U.uBone) g.uniform3f(U.uBone, ...[21, 22, 23].map((i) => S.cols[i] * S.lits[7])); return U; };
  const read = (u, t) => { g.activeTexture(g.TEXTURE0 + u); g.bindTexture(g.TEXTURE_2D, t); };
  return {
    notes, links, sparks, comets, CAP, NS, NC, extras, size, get w() { return W; }, get h() { return H; }, half, lost: () => g.isContextLost(),
    remodel(m) { body = cloud(m); }, anatomy, finer, flesh, bones, get has() { return an ? { fine: !!an.fine, vein: an.vein ? an.vein.n : 0, core: an.core ? an.core.n : 0 } : null; },
    // for the tests: broken points in the light picture (they would spread as black blocks) and its brightest value
    check() { const px = new Float32Array(W * H * 4); g.bindFramebuffer(g.FRAMEBUFFER, scene.f); g.readPixels(0, 0, W, H, g.RGBA, g.FLOAT, px); g.bindFramebuffer(g.FRAMEBUFFER, null); let bad = 0, top = 0; for (const v of px) { if (!(v < 6e4) || v < 0) bad++; else if (v > top) top = v; } return { bad, top }; }, get smooth() { return many; },
    burst(i) { for (let j = 0; j < BU; j++) { burst[j * 2] = i; burst[j * 2 + 1] = 900 + j * 2.39; } g.bindBuffer(g.ARRAY_BUFFER, bBurst); g.bufferSubData(g.ARRAY_BUFFER, 0, burst); },
    upload(places, count) { if (places) { g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, tex); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, TW, TH, g.RGBA, g.FLOAT, notes); } if (count != null) { g.bindBuffer(g.ARRAY_BUFFER, bLink); if (count) g.bufferSubData(g.ARRAY_BUFFER, 0, links, 0, count * 3); g.bindBuffer(g.ARRAY_BUFFER, bSpark); g.bufferSubData(g.ARRAY_BUFFER, 0, sparks); } },
    band(o) { g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, tex); g.texSubImage2D(g.TEXTURE_2D, 0, 0, TH + o.slot * 4, o.w, 4, g.RGBA, g.FLOAT, o.band); },
    fly() { g.bindBuffer(g.ARRAY_BUFFER, bComet); g.bufferSubData(g.ARRAY_BUFFER, 0, comets); },
    draw(S) {
      g.bindFramebuffer(g.FRAMEBUFFER, soft ? soft.f : scene.f); g.viewport(0, 0, W, H); g.disable(g.DEPTH_TEST); g.depthMask(true); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); read(0, tex); let U;
      U = use('star', S); g.uniform1f(U.uDpr, S.dpr); g.uniform1f(U.uA, S.stars); g.uniform3fv(U.uTint, S.tint); g.bindVertexArray(vStar); g.drawArrays(g.POINTS, 0, NST);
      if (an && S.model > .004) {
        const strands = (k, wide, flow) => { const U = use('strand', S); g.uniform1f(U.uWide, wide * S.dpr); g.uniform1f(U.uFlow, flow); g.uniform1f(U.uDown, k === 'cord' ? 1 : 0); g.bindVertexArray(an[k].v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, an[k].n); };
        if (S.lits[7] > .01) { use('skin', S); g.bindVertexArray(an.skin); g.drawElements(g.TRIANGLES, an.nS, g.UNSIGNED_SHORT, 0); strands('outer', .72, 1.5); }
        // first only the depth, then the light of what is in front
        g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL); g.enable(g.CULL_FACE); g.colorMask(false, false, false, false); const bones = () => { if (S.lits[7] < .01) return; use('bone', S); g.bindVertexArray(an.bone); g.drawElementsInstanced(g.TRIANGLES, an.nO, g.UNSIGNED_SHORT, 0, an.many); }, brain = (back) => { const U = use('glass', S); g.uniform1f(U.uBack, back); if (an.fine && S.fine) { for (const b of an.fine) { g.bindVertexArray(b.v); g.drawElements(g.TRIANGLES, b.n, g.UNSIGNED_SHORT, 0); } return; } g.bindVertexArray(an.brain); g.drawElements(g.TRIANGLES, an.nB, g.UNSIGNED_SHORT, 0); };
        bones(); brain(0); g.colorMask(true, true, true, true); g.depthMask(false); bones(); brain(0); g.disable(g.CULL_FACE); if (S.lits[7] > .01) strands('cord', .7, 1.5); g.enable(g.CULL_FACE); g.disable(g.DEPTH_TEST); g.cullFace(g.FRONT); brain(1); g.cullFace(g.BACK); g.disable(g.CULL_FACE);
        if (an.core && S.core > .004) { const U = use('core', S); g.uniform1f(U.uA, S.core); g.bindVertexArray(an.core.v); g.drawElements(g.TRIANGLES, an.core.n, g.UNSIGNED_SHORT, 0); }
        if (an.vein && S.vein > .004) { g.enable(g.DEPTH_TEST); g.blendEquation(g.MAX); const U = use('vein', S); g.uniform1f(U.uA, S.vein); g.uniform1f(U.uMin, .62 * S.dpr); g.uniform3fv(U.uTint, S.blood); g.bindVertexArray(an.vein.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, an.vein.n); g.blendEquation(g.FUNC_ADD); g.disable(g.DEPTH_TEST); }
        const lit = S.fibre; if (lit > .004) { const keep = S.glass; S.glass = lit; strands('inner', .66, 1); S.glass = keep; }
        g.enable(g.DEPTH_TEST); U = use('model', S); g.uniform1f(U.uSize, .0042 * S.point); g.uniform1f(U.uMin, 1.); g.uniform1f(U.uGain, S.model * .85); g.bindVertexArray(an.points.v); g.drawArrays(g.POINTS, 0, an.points.n); g.disable(g.DEPTH_TEST);
      }
      if (S.model > .004) { U = use('model', S); g.uniform1f(U.uBuild, S.build); g.uniform1f(U.uGone, S.gone); g.uniform1f(U.uSize, (an ? .0046 : .0062) * S.point); g.uniform1f(U.uMin, 1.15); g.uniform1f(U.uGain, S.model * (an ? S.skin : 1)); g.uniform3fv(U.uCol, S.cols); g.uniform1fv(U.uLit, S.lits); g.bindVertexArray(body.v); g.drawArrays(g.POINTS, 0, body.n); }
      for (const o of S.worlds) { const A = o ? S.extra * o.a : 0, ex = A > .004 ? extras(o.F) : null; if (!ex) continue; wo = o;
        if (ex.orbs) { U = use('orb', S); g.uniform1f(U.uA, A); g.bindVertexArray(ex.orbs.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, ex.orbs.n); }
        if (ex.blocks) { U = use('block', S); g.uniform1f(U.uA, A); g.bindVertexArray(ex.blocks.v); g.drawArraysInstanced(g.TRIANGLES, 0, 36, ex.blocks.n); }
        if (ex.n) { U = use('line', S); g.uniform1f(U.uWide, 1.25 * S.dpr); g.uniform1f(U.uA, A); g.bindVertexArray(ex.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, ex.n); }
        if (ex.dust) { U = use('grain', S); g.uniform1f(U.uGone, 1 - A); g.uniform1f(U.uSize, .0062 * S.point); g.uniform1f(U.uMin, 1.15); g.uniform1f(U.uGain, A); g.bindVertexArray(ex.dust.v); g.drawArrays(g.POINTS, 0, ex.dust.n); } wo = null; }
      if (S.links) { U = use('link', S); const seg = S.curve > .001 ? 22 : S.bend > .001 ? 14 : 1; g.uniform1f(U.uSeg, seg); g.uniform1f(U.uWide, (1.5 + .55 * S.curve) * S.dpr); g.bindVertexArray(vLink); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, seg * 2 + 2, S.links); U = use('spark', S); g.uniform1f(U.uAll, 1); g.bindVertexArray(vSpark); g.drawArrays(g.POINTS, 0, NS); }
      if (S.comets) { U = use('comet', S); g.uniform1f(U.uSeg, 18); g.uniform1f(U.uWide, 2.1 * S.dpr); g.bindVertexArray(vComet); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 38, NC); use('head', S); g.bindVertexArray(vHead); g.drawArrays(g.POINTS, 0, NC); }
      if (S.fly) { U = use('trail', S); g.uniform1f(U.uWide, 2.2 * S.dpr); g.bindVertexArray(none); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, N); }
      if (S.dots > .004) { U = use('note', S); g.uniform1f(U.uSize, S.point); g.uniform1f(U.uMax, Math.min(220, 74 * S.dpr)); g.uniform1f(U.uRing, 13 * S.dpr); g.uniform1f(U.uIn, S.inside || 0); g.bindVertexArray(none); g.drawArrays(g.POINTS, 0, N); }
      if (S.dust > .004 && dust.length) { U = use('dust', S); g.uniform1f(U.uDust, S.dust); g.uniform4f(U.uBurst, -1, 0, 0, 0); g.bindVertexArray(vDust); g.drawArrays(g.POINTS, 0, dust.length / 2); }
      if (S.burst[1] > 0 && S.burst[1] < 1) { U = use('dust', S); g.uniform1f(U.uDust, 0); g.uniform4f(U.uBurst, S.burst[0], S.burst[1], S.burst[2], 0); g.bindVertexArray(vBurst); g.drawArrays(g.POINTS, 0, BU); }
      if (S.sun > .01) { U = use('sun', S); g.uniform1f(U.uA, S.sun); g.uniform3fv(U.uTint, S.tint); g.bindVertexArray(none); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); }
      g.disable(g.BLEND); g.bindVertexArray(none); if (soft) { g.bindFramebuffer(g.READ_FRAMEBUFFER, soft.f); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, scene.f); g.blitFramebuffer(0, 0, W, H, 0, 0, W, H, g.COLOR_BUFFER_BIT, g.NEAREST); } const D = P.down, B = P.up; g.useProgram(D.p); g.uniform1i(D.U.s, 0); let from = scene;
      chain.forEach((x, i) => { g.bindFramebuffer(g.FRAMEBUFFER, x.f); g.viewport(0, 0, x.w, x.h); read(0, from.t); g.uniform2f(D.U.px, 1 / from.w, 1 / from.h); g.uniform1f(D.U.first, i ? 0 : 1); g.drawArrays(g.TRIANGLES, 0, 3); from = x; });
      g.useProgram(B.p); g.uniform1i(B.U.s, 0); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); const spread = [.9, .95, 1, 1.05, 1.1, 1.1, 1.1];
      for (let i = chain.length - 1; i > 0; i--) { const x = chain[i - 1]; g.bindFramebuffer(g.FRAMEBUFFER, x.f); g.viewport(0, 0, x.w, x.h); read(0, chain[i].t); g.uniform2f(B.U.px, 1 / chain[i].w, 1 / chain[i].h); g.uniform1f(B.U.k, spread[i]); g.drawArrays(g.TRIANGLES, 0, 3); }
      g.disable(g.BLEND); { const R = P.ray, x = chain[Math.min(2, chain.length - 1)] || scene; g.bindFramebuffer(g.FRAMEBUFFER, rays.f); g.viewport(0, 0, rays.w, rays.h); g.useProgram(R.p); read(0, x.t); g.uniform1i(R.U.s, 0); g.uniform2f(R.U.uC, S.centre[0], S.centre[1]); g.drawArrays(g.TRIANGLES, 0, 3); }
      g.bindFramebuffer(g.FRAMEBUFFER, null); g.viewport(0, 0, W, H); const L = P.last; g.useProgram(L.p); read(0, scene.t); read(1, chain.length ? chain[0].t : scene.t); read(2, rays.t); g.uniform1i(L.U.r, 2); g.uniform1f(L.U.uT, S.t); g.uniform1f(L.U.uMo, S.mo || 0); g.uniform1f(L.U.uMT, S.mt || 0); g.uniform1f(L.U.uRay, S.rays == null ? .2 : S.rays); g.uniform1f(L.U.uFog, S.fog == null ? 1 : S.fog); g.uniform1i(L.U.s, 0); g.uniform1i(L.U.b, 1); g.uniform2f(L.U.uRes, W, H); g.uniform2f(L.U.uC, S.centre[0], S.centre[1]);
      g.uniform3fv(L.U.uBg, S.bg); g.uniform3fv(L.U.uMid, S.mid); g.uniform3fv(L.U.uGlow, S.wash); g.uniform1f(L.U.uBloom, S.bloom); g.uniform1f(L.U.uExp, S.exposure); g.drawArrays(g.TRIANGLES, 0, 3); g.activeTexture(g.TEXTURE0);
    },
  };
}
