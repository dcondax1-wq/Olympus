// The second brain's light (owner 2026-12-30, his recording: "I want this exact model, same quality, same effects"). Plain WebGL2, no library.
// Everything is additive light into a half-float picture, then a wide soft bloom, then one film curve. What is drawn: the model (brain, spine, body: brain/shape.js),
// the notes (their places live in a small texture that every shader reads), the links with sparks running along them, dust round the big notes, light trails while
// notes fly, the burst of a picked note, far stars, and the lines of a shape (rings and beams of the galaxy, block edges, the time line).
const V = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n', TW = 1024;
const NOTE = `uniform sampler2D uN;uniform mat4 uVP;uniform vec3 uEye;uniform float uPx,uT;
vec4 at(int i,int r){return texelFetch(uN,ivec2(i%${TW},(i/${TW})*4+r),0);}
float hash(float x){return fract(sin(x*12.9898)*43758.5453);}
vec3 dirOf(float a,float b){float z=b*2.-1.,s=sqrt(max(0.,1.-z*z)),t=a*6.28318;return vec3(cos(t)*s,z,sin(t)*s);}
`;
// a link's way from a to b: straight, or (galaxy) round the star like an orbit
const WAY = `uniform float uCurve,uBend;
float own(int a,int b){return fract(sin(float(a)*12.9898+float(b)*4.1414)*4375.85453);}
vec3 way(vec3 a,vec3 b,float t,float h){float cu=uCurve*mix(.04,.92,h*h);vec3 s=mix(a,b,t),mm=(a+b)*.5;s+=(vec3(mm.x*.55,-.05+mm.y*.4,mm.z*.45)-mm)*uBend*4.*t*(1.-t)*smoothstep(.1,.9,length(b-a));if(uCurve<.001)return s;float ra=length(a.xz),rb=length(b.xz),ta=atan(a.z,a.x+1e-5),d=atan(b.z,b.x+1e-5)-ta;d=d>3.14159?d-6.28318:d<-3.14159?d+6.28318:d;
float r=mix(ra,rb,t)*(1.+.05*sin(3.14159*t)),q=ta+d*t,w=sin(3.14159*t);s.xz+=vec2(-(b.z-a.z),b.x-a.x)*(fract(h*7.7)-.5)*.42*w*uCurve;return mix(s,vec3(cos(q)*r,s.y+.03*w*abs(d)*(fract(h*3.3)-.3),sin(q)*r),cu);}
vec3 road(int a,int b,float t){if(a>b){int k=a;a=b;b=k;t=1.-t;}return way(at(a,0).xyz,at(b,0).xyz,t,own(a,b));}
`;

// how far a place has come while the figure builds (from the tip up), and how far it has gone while the notes leave for another shape
const COME = `uniform float uBuild,uGone,uT;uniform vec3 uCol[32];uniform float uLit[32];
float h1(float x){return fract(sin(x*78.233)*43758.5453);}
float come(float rise,float r){float s=clamp((uBuild*1.5-rise*.95-r*.22)/.33,0.,1.);float g=clamp(uGone*1.35-r*.35,0.,1.);return s*s*(1.-g)*(1.-g);}
`;
const SRC = {
  // the brain: glass with every fold. Light on the edges and the ridges, dark in the furrows; the little brain gets its fine leaves here
  glass: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aL;layout(location=3) in vec4 aW;layout(location=4) in vec4 aX;uniform mat4 uVP;uniform float uBig;out vec3 vN,vP,vL,vC;out float vS;
void main(){vP=aP;vN=aN;vL=aL;vC=aW.x*uCol[0]*uLit[0]+aW.y*uCol[1]*uLit[1]+aW.z*uCol[2]*uLit[2]+aW.w*uCol[3]*uLit[3]+aX.x*uCol[4]*uLit[4]+aX.y*uCol[5]*uLit[5]+aX.z*uCol[6]*uLit[6];
float n=.5+.5*sin(aP.x*9.+sin(aP.y*7.)*2.)*sin(aP.z*8.+aP.y*5.);vS=come(clamp((aP.y+5.9)/6.57,0.,1.),n);gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(aP+aN*(1.-vS)*.10,1.);}`,
  V + `in vec3 vN,vP,vL,vC;in float vS;uniform vec3 uEye,uKey,uRim;uniform float uT,uBack,uGlass,uInk,uNear;uniform vec3 uBlood;out vec4 o;
float hx(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float nx(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(hx(i),hx(i+vec3(1,0,0)),f.x),mix(hx(i+vec3(0,1,0)),hx(i+vec3(1,1,0)),f.x),f.y),mix(mix(hx(i+vec3(0,0,1)),hx(i+vec3(1,0,1)),f.x),mix(hx(i+vec3(0,1,1)),hx(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec3 grain(vec3 p,float k){vec2 e=vec2(.35,0.);float a=nx(p*k);return vec3(nx(p*k+e.xyy)-a,nx(p*k+e.yxy)-a,nx(p*k+e.yyx)-a);}
void main(){vec3 N=normalize(vN),v=normalize(uEye-vP);float fine=0.,web=0.;if(uNear>.01&&uBack<.5){float px=length(fwidth(vP));fine=uNear*smoothstep(.55,.12,px*44.);if(fine>.01){vec3 b=grain(vP,44.)*.55+grain(vP+3.1,118.)*.34*smoothstep(.6,.15,px*118.);b-=N*dot(b,N);N=normalize(N-b*fine*.42);vec3 q=vP*23.+vec3(nx(vP*31.),nx(vP*31.+7.),nx(vP*31.+15.))*1.5;float a1=abs(nx(q)-.5),a2=abs(nx(q*2.3+4.)-.5),w1=max(.016,px*30.),w2=max(.020,px*62.);web=fine*(exp(-a1*a1/(w1*w1))*.75*min(1.,.016/w1+.25)+exp(-a2*a2/(w2*w2))*.45*min(1.,.020/w2));}}float lat=vP.y-.20*vP.z*vP.z+.10*(vP.x-.6),leaf=sin(lat*118.);N=normalize(N+vec3(.15,1.,0.)*vL.z*.42*cos(lat*118.));float c=dot(N,v);if(uBack>.5)c=-c;
float w=fwidth(c),a=smoothstep(.0,.14+w*1.6,c),f=1.-clamp(c,0.,1.),rim=f*f*f/(1.+w*2.),open=vL.x*vL.x*(1.-.35*vL.z*(.5-.5*leaf)),top=vL.y,d=max(dot(N,uKey),0.),e=max(dot(N,uRim),0.),s=pow(max(dot(N,normalize(v+uKey)),0.),42.);
rim=mix(rim,rim*f*(1.25+.9*f),uInk);if(uBack>.5){o=vec4(vC*rim*open*(.30-.18*uInk)*uGlass*vS,1.);return;}
float flow=.5+.5*sin(vP.x*5.-uT*.55+sin(vP.y*6.+uT*.3)*1.6+vP.z*4.);
float g=(vL.x*.62+vL.y*.38)*11.,gw=max(fwidth(g),1e-4),cut=(1.-smoothstep(.35,1.25,abs(fract(g)-.5)/gw))*(1.-smoothstep(.16,.42,gw))*(1.-vL.z*.7);
float k=1.-uInk;vec3 l=vC*(.007*k+(.30-.265*uInk)*d*d*d*open*open*(.10+.90*top*top)+(.17-.06*uInk)*e*e*e*open*open+(1.45*rim+.55*f*f*top*top*open*(k+uInk*.62*f*f))*(.10+.90*open)*(.80+.40*flow)+cut*(.055+.17*f+.12*d)*(.25+.75*open)*(1.-.45*uInk)+uInk*smoothstep(.62,.18,vL.x)*(.05+.30*f*f)*top)+mix(vC,vec3(dot(vC,vec3(.4))),.45)*(s*.50*open*top+rim*rim*.85*open);
l+=(uBlood*.8+vC*.35)*web*(.10+.34*d+.28*f*f)*(.25+.75*open)*(1.-vL.z*.6);o=vec4(l*a*vS*uGlass,1.);}`],
  // blood vessels: thin glass tubes over the folds, a pulse of light runs from the trunk to the ends
  vein: [V + COME + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec3 aN;layout(location=3) in vec4 aD;layout(location=4) in vec3 aE;uniform mat4 uVP;uniform vec2 uRes;uniform vec3 uEye,uTint;uniform float uPx,uMin,uA;out vec3 vC,vQ;out float vS,vK;
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(aA,1.),B=uVP*vec4(aB,1.);vec3 q=t<.5?aA:aB,e=uEye-q;float d=length(e),c=dot(aN,e/d),w=mix(aD.x,aD.y,t)*uPx/d,l=uLit[int(aE.x+.5)];vC=vQ=vec3(0.);vS=vK=0.;
float s=come(clamp((q.y+5.9)/6.57,0.,1.),aE.y)*smoothstep(.08,.36,c)*uA*l;if(A.w<.02||B.w<.02||s<.004){gl_Position=vec4(2.,2.,2.,1.);return;}
vec2 g=(B.xy/B.w-A.xy/A.w)*uRes;float gl=length(g);g=gl>1e-3?g/gl:vec2(1.,0.);float p=max(w,uMin);vec4 z=t<.5?A:B;float e2=t<.5?-1.:1.,lp=gl*.5/p;z.xy+=(vec2(-g.y,g.x)*side+g*e2)*p*2./uRes*z.w;vQ=vec3(side,t<.5?-1.:lp+1.,lp);vS=mix(aD.z,aD.w,t);vK=smoothstep(uMin*1.2,uMin*4.,w);vC=uTint*s*min(1.,.30+w/uMin*.5);gl_Position=z;}`,
  V + `in vec3 vC,vQ;in float vS,vK;uniform float uT;out vec4 o;void main(){float x=length(vec2(vQ.x,vQ.y<0.?vQ.y:max(vQ.y-vQ.z,0.)));if(x>=1.)discard;float r=sqrt(max(0.,1.-x*x)),f=fract(vS*.72-uT*.17),g=exp(-(1.-f)*13.)+exp(-f*60.),thin=(1.-x)*(1.-x)*(1.2+x),tube=(.42*r+.58*exp(-(vQ.x+.30)*(vQ.x+.30)*7.))*smoothstep(1.,.72,x);
o=vec4(vC*mix(thin,tube,vK)*(1.+1.6*g)+(vC*.4+vec3(dot(vC,vec3(.30))))*g*thin*1.5,1.);}`],
  // the parts deep inside: glass of their own, only edges and slow bands of light
  core: [V + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in float aK;uniform mat4 uVP;uniform vec3 uCol[32];uniform float uLit[32];out vec3 vN,vP,vC;void main(){int k=int(aK+.5);vP=aP;vN=aN;vC=uCol[k]*uLit[k];gl_Position=uVP*vec4(aP,1.);}`,
  V + `in vec3 vN,vP,vC;uniform vec3 uEye,uKey;uniform float uA,uT;out vec4 o;void main(){vec3 N=normalize(vN),v=normalize(uEye-vP);float c=dot(N,v),b=step(c,0.),f=1.-min(abs(c),1.),w=fwidth(f),q=.5+.5*sin(vP.x*9.-uT*.7+vP.y*7.+sin(vP.z*11.+uT*.4)),s=pow(max(dot(N,normalize(v+uKey)),0.),50.)*(1.-b);
float y=(vP.y+vP.x*.35)*46.,yw=max(fwidth(y),1e-4),line=(1.-smoothstep(.3,1.3,abs(fract(y)-.5)/yw))*(1.-smoothstep(.12,.34,yw));o=vec4((vC*(.030+.95*f*f*f/(1.+w*3.)*(.7+.5*q)+.10*q*f+line*.10*(.3+f))+mix(vC,vec3(1.),.5)*(s*.42+pow(f,9.)*.40/(1.+w*4.)))*mix(1.,.34,b)*uA,1.);}`],
  // the bones of the spine
  bone: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aL;layout(location=3) in vec4 aI;layout(location=4) in vec4 aJ;layout(location=5) in vec4 aM;uniform mat4 uVP;out vec3 vN,vP;out vec2 vL;out float vS;flat out vec4 vM;
void main(){vM=aM;float q=aJ.z,cq=cos(q),sq=sin(q);vec3 p=aP,n=aN;p.x=p.x>.35?.35+(p.x-.35)*.55:p.x;p.xz=mat2(cq,sq,-sq,cq)*p.xz;n.xz=mat2(cq,sq,-sq,cq)*n.xz;vec2 t=aJ.xy;vec3 w=vec3(p.x*t.y+p.y*t.x,-p.x*t.x+p.y*t.y,p.z);vN=vec3(n.x*t.y+n.y*t.x,-n.x*t.x+n.y*t.y,n.z);
vS=come(aJ.w,h1(q));vL=aL.xy;vP=aI.xyz+w*aI.w*(.4+.6*vS);gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(vP,1.);}`,
  V + `in vec3 vN,vP;in vec2 vL;in float vS;flat in vec4 vM;uniform vec3 uEye,uKey,uRim,uBone;uniform float uGlass;out vec4 o;
void main(){vec3 bone=mix(uBone,vM.rgb,min(vM.a,1.)),N=normalize(vN),v=normalize(uEye-vP);float c=dot(N,v),w=fwidth(c),a=smoothstep(0.,.16+w*1.8,c),f=(1.-clamp(c,0.,1.))/(1.+w*.8),d=max(dot(N,uKey),0.),e=max(dot(N,uRim),0.),s=pow(max(dot(N,normalize(v+uKey)),0.),36.);
o=vec4((bone*(.075+.34*d*d*vL.x+.22*e*e*e+1.10*f*f*f+min(vM.a,1.)*(.05+.16*d*vL.x))+mix(vec3(1.),bone,min(vM.a,1.)*.6)*(s*.34*vL.x+f*f*f*f*f*.50))*(1.+max(vM.a-1.,0.))*a*vS*uGlass,1.);}`],
  // the skin of the body: only where we look along it, so its edge draws itself as one clean line of light
  skin: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;uniform mat4 uVP;out vec3 vN,vP;out float vS;void main(){vP=aP;vN=aN;vS=come((aP.y+5.9)/6.57,.5+.5*sin(aP.y*3.+aP.z*4.));gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(aP,1.);}`,
  V + `in vec3 vN,vP;in float vS;uniform vec3 uEye,uBone,uRim;uniform float uGlass,uT;out vec4 o;void main(){vec3 N=normalize(vN);float c=min(abs(dot(N,normalize(uEye-vP))),1.),f=1.-c,e=max(dot(N,uRim),0.);float top=smoothstep(-2.0,-2.9,vP.y),y=vP.y,w=.75+.25*sin(y*2.3+uT*.35+sin(vP.x*2.+vP.z*1.5)*1.4),tip=smoothstep(-3.6,-5.6,y);
o=vec4((uBone*(.004+.012*f*f+.20*pow(f,6.)*w+(.62-.20*tip)*pow(f,16.))+vec3(1.)*pow(f,24.)*.50)*(.10+.90*top)*smoothstep(0.,.035+fwidth(c)*2.2,c)*(1.+.5*e)*vS*uGlass,1.);}`],
  // nerve fibres, the cord, the ribs of light, the threads of the skin; light runs along them
  strand: [V + COME + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec3 aN;layout(location=3) in vec4 aD;layout(location=4) in vec3 aE;uniform mat4 uVP;uniform vec2 uRes;uniform vec3 uEye;uniform float uWide,uFrom;out vec3 vC;out float vS,vT,vH;
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(aA,1.),B=uVP*vec4(aB,1.);if(A.w<.05||B.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec3 q=t<.5?aA:aB;float s=come(clamp((q.y+5.9)/6.57,0.,1.),fract(aE.z)),L=1.;
if(dot(aN,aN)>.2){float c=dot(aN,normalize(uEye-q));L=(.10+1.1*pow(max(1.-abs(c),0.),2.2))*(c<0.?.5:1.);}
int a=int(aD.x+.5),b=int(aD.y+.5);float k=t<.5?aE.x:aE.y;vC=mix(uCol[a]*uLit[a],uCol[b]*uLit[b],smoothstep(.2,.8,k))*mix(aD.z,aD.w,t)*L*s;vT=k;vH=aE.z;
if(max(vC.r,max(vC.g,vC.b))<.0012){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;d/=max(length(d),1e-4);vec4 p=t<.5?A:B;p.xy+=vec2(-d.y,d.x)*side*uWide*2./uRes*p.w;vS=side;gl_Position=p;}`,
  V + `in vec3 vC;in float vS,vT,vH;uniform float uT,uFlow,uGlass;out vec4 o;void main(){float a=clamp(1.-abs(vS),0.,1.),f=fract(vT*.8-uT*(.10+.09*fract(vH*7.3))*uFlow+vH*13.),g=vH>1.?0.:exp(-(1.-f)*22.)+exp(-f*90.);vec3 c=vC*(1.+2.2*g)+vec3(dot(vC,vec3(.45)))*g*3.2;o=vec4(c*a*a*(3.-2.*a)*uGlass,1.);}`],
  model: [V + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 aD;
uniform mat4 uVP;uniform vec3 uEye;uniform float uPx,uT,uBuild,uGone,uSize,uGain,uMin;uniform vec3 uCol[32];uniform float uLit[32];out vec3 vC;
float h(float x){return fract(sin(x*78.233)*43758.5453);}
void main(){int k=int(aD.x+.5);float r1=h(aD.w+.11),r2=h(aD.w+.37),r3=h(aD.w+.73);vec3 rd=normalize(vec3(r1,r2,r3)-.5+1e-4);
float s=clamp((uBuild*1.5-aD.z*.95-aD.w*.22)/.33,0.,1.);s=1.-pow(max(1.-s,0.),3.);
vec3 far=vec3(0.,-5.7+aD.z*5.2,0.)*(.35+.65*aD.z)+vec3(0.,-2.6*(1.-aD.z),0.)+rd*(1.1+2.2*r2);far.y-=1.2;
vec3 q=mix(far,aP,s);float g=clamp(uGone*1.35-r1*.35,0.,1.);g=g*g*(3.-2.*g);q+=(aN*.5+rd*.9)*g*(.6+1.3*r3)+vec3(0.,g*g*(.8*r2-.2),0.);
vec3 e=uEye-q;float d=length(e),nl=dot(aN,aN),c=dot(aN,e/d),f=max(1.-abs(c),0.);float L=nl<.25?1.:(.16+.84*pow(f,2.2))*(c<0.?.5:1.);
float px=uPx*uSize/d,b=min(1.,px/uMin);gl_PointSize=clamp(px,uMin,7.);b*=px>7.?px*px/49.:1.;
float a=aD.y*L*mix(.10+.5*s,1.,s*s)*step(.001,s)*(1.-g)*(1.-g)*uGain*uLit[k]*b;vC=uCol[k]*a;gl_Position=a<.0015?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);o=vec4(vC*smoothstep(1.,.25,d),1.);}`],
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
vC=mix(ca,cb,smoothstep(.1,.9,t))*aE.z*(.55+.45*abs(t*2.-1.))*(.30+1.25*h*h*h)*clamp(at(a,3).w,0.,1.)*clamp(at(b,3).w,0.,1.);p.xy+=n*side*uWide*2./uRes*p.w;gl_Position=p;}`,
  V + `in vec3 vC;in float vS,vT,vH;uniform float uT;out vec4 o;void main(){float a=clamp(1.-abs(vS),0.,1.),f=fract(vT*.7-uT*(.06+.07*fract(vH*5.1))+vH*9.),g=exp(-(1.-f)*16.);o=vec4(vC*(smoothstep(.38,1.,a)*1.55+a*a*.40)*(1.+1.5*g),1.);}`],
  // the sparks that run along the lit links
  spark: [V + NOTE + WAY + `layout(location=0) in vec4 aS;uniform float uAll;out vec3 vC;
void main(){int a=int(aS.x),b=int(aS.y);float t=fract(uT*(.16+.2*aS.w)+aS.w*7.3);vec3 q=road(a,b,t);float d=length(uEye-q);
float i=aS.z*sin(3.14159*t)*uAll;vC=mix(at(a,2).rgb,vec3(1.),.55)*i;gl_PointSize=clamp(uPx*.030/d,2.5,16.);gl_Position=i<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);if(d>1.)discard;o=vec4(vC*(exp(-d*d*7.)+.18*(1.-d)),1.);}`],
  // the dust round the big notes, and the burst of the one he picks
  dust: [V + NOTE + `layout(location=0) in vec2 aO;uniform float uDust;uniform vec4 uBurst;out vec3 vC;
void main(){int i=int(aO.x);vec4 p=at(i,0),s=at(i,1);float a=hash(aO.y+.13),b=hash(aO.y+.41),c=hash(aO.y+.77),r=s.x*(1.6+7.5*pow(c,1.7));vec3 u=dirOf(a+uT*.012*(b-.5),b);float l=s.y*uDust*(1.-.75*c);
if(int(uBurst.x)==i&&uBurst.y>0.){float k=uBurst.y,z=1.-pow(max(1.-k,0.),3.);r+=z*(.10+.42*c)*uBurst.z;l+=(1.-k)*(1.-k)*2.6*step(.001,k);}
vec3 q=p.xyz+u*r;float d=length(uEye-q);vC=mix(at(i,2).rgb,vec3(1.),.35)*l;gl_PointSize=clamp(uPx*.0085/d,1.6,9.);gl_Position=l<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;o=vec4(vC*smoothstep(1.,.1,dot(p,p)),1.);}`],
  // the light behind a note that flies
  trail: [V + NOTE + `uniform vec2 uRes;uniform float uWide;out vec3 vC;out vec2 vS;
void main(){int i=gl_InstanceID;vec4 p=at(i,0),v=at(i,3),s=at(i,1);float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.,sp=length(v.xyz);if(sp<.02||s.y<.34){gl_Position=vec4(2.,2.,2.,1.);return;}
vec4 A=uVP*vec4(p.xyz,1.),B=uVP*vec4(p.xyz-v.xyz,1.);if(A.w<.05||B.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;float l=length(d);d/=max(l,1e-3);vec4 q=t<.5?A:B;
q.xy+=vec2(-d.y,d.x)*side*uWide*(1.-.6*t)*2./uRes*q.w;vS=vec2(side,t);vC=at(i,2).rgb*s.y*min(1.,sp*3.)*smoothstep(2.,14.,l)*.55;gl_Position=q;}`,
  V + `in vec3 vC;in vec2 vS;out vec4 o;void main(){float a=clamp(1.-abs(vS.x),0.,1.),t=clamp(1.-vS.y,0.,1.);o=vec4(vC*a*t*t,1.);}`],
  star: [V + `layout(location=0) in vec4 aS;uniform mat4 uVP;uniform vec3 uEye;uniform float uDpr,uA;uniform vec3 uTint;out vec3 vC;out float vB;
void main(){vec3 q=uEye+aS.xyz*30.;float b=aS.w;vB=b;gl_PointSize=uDpr*(b>.93?9.:1.1+1.7*b);vC=mix(vec3(.8,.92,.95),uTint,.35*step(.8,b))*(b>.93?.75:.10+.42*b*b)*uA;gl_Position=uVP*vec4(q,1.);}`,
  V + `in vec3 vC;in float vB;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=length(p);if(d>1.)discard;o=vec4(vB>.93?vC*(exp(-d*d*42.)*1.5+exp(-d*5.)*.22*(1.-d)):vC*(1.-d*d),1.);}`],
  // rings, beams, edges: a line with a bright head (aM: how bright, turns per second, 0 plain / 1 fades from B to A, colour number)
  line: [V + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec4 aM;layout(location=3) in vec2 aF;uniform mat4 uVP;uniform vec2 uRes;uniform float uT,uWide,uA;uniform vec3 uCol[32];out vec3 vC;out float vS;
vec3 sp(vec3 p,float w){float a=w*uT,c=cos(a),s=sin(a);return vec3(p.x*c-p.z*s,p.y,p.x*s+p.z*c);}
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(sp(aA,aM.y),1.),B=uVP*vec4(sp(aB,aM.y),1.);float n=.05;if(A.w<n&&B.w<n){gl_Position=vec4(2.,2.,2.,1.);return;}
if(A.w<n)A=mix(B,A,(B.w-n)/(B.w-A.w));if(B.w<n)B=mix(A,B,(A.w-n)/(A.w-B.w));vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;d/=max(length(d),1e-4);vec4 q=t<.5?A:B;q.xy+=vec2(-d.y,d.x)*side*uWide*2./uRes*q.w;vS=side;vC=uCol[int(aM.w+.5)]*aM.x*uA*mix(aF.x,aF.y,t);gl_Position=q;}`,
  V + `in vec3 vC;in float vS;out vec4 o;void main(){float a=clamp(1.-abs(vS),0.,1.);o=vec4(vC*(smoothstep(.30,1.,a)*1.15+a*a*.45),1.);}`],
  // a glass sphere: the exact ball behind every point of the picture, with fine lines of latitude, a lit edge, a highlight and the light it gathers below
  orb: [V + `layout(location=0) in vec4 aO;layout(location=1) in float aC;uniform mat4 uVP;uniform vec3 uEye;uniform vec3 uCol[32];out vec3 vW,vC;flat out vec4 vO;
void main(){vec2 c=vec2(float(gl_VertexID%2),float(gl_VertexID/2))*2.-1.;vec3 e=uEye-aO.xyz;float d=length(e);vec3 f=e/d,r=normalize(cross(vec3(0.,1.,.001),f)),u=cross(f,r);float k=aO.w*d/sqrt(max(d*d-aO.w*aO.w,1e-3))*1.05;vO=aO;vC=uCol[int(aC+.5)];vW=aO.xyz+(r*c.x+u*c.y)*k;gl_Position=d<aO.w*1.1?vec4(2.,2.,2.,1.):uVP*vec4(vW,1.);}`,
  V + `in vec3 vW,vC;flat in vec4 vO;uniform vec3 uEye,uKey,uRim;uniform float uA,uT;out vec4 o;
float net(vec3 n){float s=uT*.05,x=atan(n.z,n.x+1e-5)*.15915*36.+s*6.,y=asin(clamp(n.y,-1.,1.))*.31831*18.,q=sqrt(max(0.,1.-n.y*n.y)),wx=min(fwidth(x),fwidth(fract(x*.5)*2.)),wy=fwidth(y);return (1.-smoothstep(0.,1.4,abs(fract(x)-.5)/max(wx,1e-4)))*smoothstep(.15,.5,q)*(1.-smoothstep(.10,.38,wx))+(1.-smoothstep(0.,1.4,abs(fract(y)-.5)/max(wy,1e-4)))*(1.-smoothstep(.10,.38,wy));}
void main(){vec3 D=normalize(vW-uEye),oc=uEye-vO.xyz;float b=dot(oc,D),q=sqrt(max(dot(oc,oc)-b*b,0.)),w=max(fwidth(q),1e-5),a=clamp((vO.w-q)/w,0.,1.);float h=sqrt(max(vO.w*vO.w-q*q,0.));vec3 n=(oc+D*(-b-h))/vO.w,m=(oc+D*(-b+h))/vO.w;float c=clamp(dot(n,-D),0.,1.),f=1.-c;
float near=net(n),far=net(m),s=pow(max(dot(n,normalize(uKey-D)),0.),420.),win=smoothstep(.80,.92,dot(n,uKey))*smoothstep(.02,.10,abs(fract(dot(n,cross(uKey,vec3(0.,1.,0.)))*3.)-.5)),low=pow(max(dot(m,-uKey),0.),5.),line=exp(-(vO.w-q)/w*.55);
o=vec4((vC*(.012+.05*f+.50*f*f*f*f+line*.75+low*.16+near*.12*(.35+.65*f)+far*.055+win*.05)+vec3(1.)*(s*.55+line*.12*max(dot(n,uRim),0.)+pow(f,6.)*.10))*a*uA,1.);}`],
  // a glass block: bright edges, a second frame inside, the cells its notes sit in, a slanting sheen
  block: [V + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 aO;layout(location=3) in vec2 aC;uniform mat4 uVP;uniform vec3 uCol[32];out vec3 vW,vN,vC;out vec2 vU;flat out vec2 vH;
void main(){vW=aO.xyz+aP*aO.w;vN=aN;vC=uCol[int(aC.x+.5)];vU=(abs(aN.x)>.5?aP.zy:abs(aN.y)>.5?aP.xz:aP.xy)*aO.w;vH=vec2(aO.w,aC.y);gl_Position=uVP*vec4(vW,1.);}`,
  V + `in vec3 vW,vN,vC;in vec2 vU;flat in vec2 vH;uniform vec3 uEye,uKey;uniform float uA,uT;out vec4 o;
void main(){vec3 v=normalize(uEye-vW);float c=dot(vN,v),front=step(0.,c);vec2 u=abs(vU);float w=max(fwidth(vU.x)+fwidth(vU.y),1e-5)*.6,e=vH.x-max(u.x,u.y),i=abs(e-.022);vec2 g=abs(fract((vU+vH.x-.035)/.072)-.5)*.072;float cell=.072/w,grid=(1.-smoothstep(0.,1.2,min(g.x,g.y)/w))*step(.03,e)*smoothstep(5.,12.,cell);
float edge=exp(-e/w*.55),frame=(1.-smoothstep(0.,1.2,i/w))*step(.021,max(vH.x-min(u.x,u.y),0.))*smoothstep(.10,.16,vH.x),f=1.-abs(c),sheen=smoothstep(.10,.0,abs(fract((vU.x+vU.y*.8)/vH.x*.32+.18+uT*.012)-.5)-.05),glow=exp(-e*26.);
o=vec4((vC*(edge*.85+frame*.20+grid*.075+glow*.10+.010+.10*f*f*f+sheen*.022*front)+vec3(1.)*(edge*.14+pow(max(dot(reflect(-v,vN),uKey),0.),24.)*.25*front))*mix(.45,1.,front)*uA,1.);}`],
  sun: [V + `uniform mat4 uVP;uniform vec2 uRes;uniform float uPx,uA;uniform vec3 uEye;out vec2 vP;void main(){vec2 c=vec2(float(gl_VertexID%2),float(gl_VertexID/2))*2.-1.;vP=c;vec4 p=uVP*vec4(0.,0.,0.,1.);p.xy+=c*uPx*.62/length(uEye)*2./uRes*p.w;gl_Position=uA<.01?vec4(2.,2.,2.,1.):p;}`,
  V + `in vec2 vP;uniform float uA;uniform vec3 uTint;out vec4 o;void main(){float d=length(vP);if(d>1.)discard;float an=atan(vP.y,vP.x+1e-5),sp=pow(.5+.5*sin(an*9.+sin(an*4.)*2.2),7.)+.7*pow(.5+.5*sin(an*17.-sin(an*3.)*3.),9.);float s=exp(-d*d*420.)*7.+exp(-d*18.)*1.1+exp(-d*4.5)*.16*(1.-d)+sp*exp(-d*7.5)*.38*(1.-d);float ray=(exp(-abs(vP.x)*90.)+exp(-abs(vP.y)*90.))*pow(max(1.-d,0.),5.)*.5;o=vec4((mix(uTint,vec3(1.),.75)*s+vec3(1.)*ray)*uA,1.);}`],
};
const QUAD = V + 'out vec2 u;void main(){u=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(u*2.-1.,0.,1.);}';
const DOWN = V + `in vec2 u;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;vec3 f(vec2 d){vec3 c=min(texture(s,u+d*px).rgb,40.);return first>.5?c/(1.+max(c.r,max(c.g,c.b))*.16):c;}
void main(){vec3 c=f(vec2(0.))*.125+(f(vec2(-2.,-2.))+f(vec2(2.,-2.))+f(vec2(-2.,2.))+f(vec2(2.,2.)))*.03125+(f(vec2(0.,-2.))+f(vec2(-2.,0.))+f(vec2(2.,0.))+f(vec2(0.,2.)))*.0625+(f(vec2(-1.,-1.))+f(vec2(1.,-1.))+f(vec2(-1.,1.))+f(vec2(1.,1.)))*.125;o=vec4(c,1.);}`;
const UP = V + `in vec2 u;uniform sampler2D s;uniform vec2 px;uniform float k;out vec4 o;void main(){vec3 c=texture(s,u).rgb*4.;c+=(texture(s,u+vec2(-1.,0.)*px).rgb+texture(s,u+vec2(1.,0.)*px).rgb+texture(s,u+vec2(0.,-1.)*px).rgb+texture(s,u+vec2(0.,1.)*px).rgb)*2.;
c+=texture(s,u+vec2(-1.,-1.)*px).rgb+texture(s,u+vec2(1.,-1.)*px).rgb+texture(s,u+vec2(-1.,1.)*px).rgb+texture(s,u+vec2(1.,1.)*px).rgb;o=vec4(c/16.*k,1.);}`;
// soft shafts of light, away from the brain
const RAY = V + `in vec2 u;uniform sampler2D s;uniform vec2 uC;out vec4 o;void main(){vec2 d=(u-uC)*.045;vec3 c=vec3(0.);float w=1.,t=0.,n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));vec2 p=u-d*n;for(int i=0;i<20;i++){c+=texture(s,p).rgb*w;t+=w;w*=.90;p-=d;}o=vec4(c/t,1.);}`;
const LAST = V + `in vec2 u;uniform sampler2D s,b,r;uniform vec2 uRes,uC;uniform vec3 uBg,uMid,uGlow;uniform float uBloom,uExp,uT,uRay,uFog;out vec4 o;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}
void main(){vec2 q=(u-uC)*vec2(uRes.x/uRes.y,1.);float d=length(q),v=smoothstep(1.30,.18,length((u-.5)*vec2(1.05,1.)));vec2 p=q*2.6+vec2(uT*.012,-uT*.009);float f=n2(p+n2(p*1.7+3.)*1.3)*.62+n2(p*2.3+7.)*.38;f=mix(1.,.45+1.15*f*f*1.6,uFog);
vec3 bg=mix(uBg,uMid,exp(-d*d*3.2)*f)*(.08+.92*v)+uGlow*(exp(-d*d*7.)*.55+exp(-d*2.4)*.45)*mix(1.,f,.5);
vec3 c=texture(s,u).rgb+texture(b,u).rgb*uBloom+texture(r,u).rgb*uRay;float m=max(c.r,max(c.g,c.b)),k=1.-exp(-m*uExp);c=mix(c/max(m,1e-4),vec3(1.),smoothstep(0.,1.,1.-exp(-max(0.,m-.85)*.36)))*k;c=bg+c*(1.-bg*.6);float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));o=vec4(c+(n-.5)/255.,1.);}`;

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
  const TH = Math.ceil(N / TW) * 4, notes = new Float32Array(TW * TH * 4), tex = g.createTexture(); g.bindTexture(g.TEXTURE_2D, tex); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA32F, TW, TH, 0, g.RGBA, g.FLOAT, null); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.NEAREST);
  const links = new Float32Array(CAP * 3), bLink = buf(links, g.DYNAMIC_DRAW), vLink = vao([[0, bLink, 3, 0, 0, 1]]);   // from, to, how bright: only the ones that shine
  const NS = 220, sparks = new Float32Array(NS * 4), bSpark = buf(sparks, g.DYNAMIC_DRAW), vSpark = vao([[0, bSpark, 4]]);
  const DU = 34, dust = new Float32Array(seeds.length * DU * 2); seeds.forEach((s, i) => { for (let j = 0; j < DU; j++) { dust[(i * DU + j) * 2] = s; dust[(i * DU + j) * 2 + 1] = i * 7.31 + j * 1.77; } }); const vDust = vao([[0, buf(dust), 2]]);
  const BU = 170, burst = new Float32Array(BU * 2), bBurst = buf(burst, g.DYNAMIC_DRAW), vBurst = vao([[0, bBurst, 2]]);
  const NST = 900, st = new Float32Array(NST * 4); { let s = 99; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let i = 0; i < NST; i++) { const z = r() * 2 - 1, a = r() * 6.2832, q = Math.sqrt(1 - z * z); st.set([Math.cos(a) * q, z, Math.sin(a) * q, r()], i * 4); } } const vStar = vao([[0, buf(st), 4]]);
  const CUBE = new Float32Array(216); { let k = 0; for (let a = 0; a < 3; a++) for (const s of [-1, 1]) for (const [u, v] of [[-1, -1], [1, -1], [-1, 1], [1, -1], [1, 1], [-1, 1]]) { const p = [0, 0, 0], n = [0, 0, 0]; p[a] = n[a] = s; p[(a + 1) % 3] = u; p[(a + 2) % 3] = v; CUBE.set([...p, ...n], k); k += 6; } }
  let ex = null;                                                // the lines and the extra dust of the shape that is shown
  const kept = new Map(); function extras(x) { ex = null; if (!x || !(x.lines || x.dust || x.orbs || x.blocks)) return; if (kept.has(x)) { ex = kept.get(x); return; } const L = x.lines || [], n = L.length / 12, b = buf(new Float32Array(L)); ex = { n, b: [b], v: vao([[0, b, 3, 12, 0, 1], [1, b, 3, 12, 3, 1], [2, b, 4, 12, 6, 1], [3, b, 2, 12, 10, 1]]), dust: x.dust ? cloud(x.dust) : null, orbs: null, blocks: null }; if (x.orbs) { const o = buf(new Float32Array(x.orbs)); ex.b.push(o); ex.orbs = { n: x.orbs.length / 5, v: vao([[0, o, 4, 5, 0, 1], [1, o, 1, 5, 4, 1]]) }; } if (x.blocks) { const o = buf(new Float32Array(x.blocks)), c = buf(CUBE); ex.b.push(o, c); ex.blocks = { n: x.blocks.length / 6, v: vao([[0, c, 3, 6, 0], [1, c, 3, 6, 3], [2, o, 4, 6, 0, 1], [3, o, 2, 6, 4, 1]]) }; } kept.set(x, ex); }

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
  const use = (k, S) => { const { p, U } = P[k]; g.useProgram(p); if (U.uVP) g.uniformMatrix4fv(U.uVP, false, S.vp); if (U.uEye) g.uniform3fv(U.uEye, S.eye); if (U.uPx) g.uniform1f(U.uPx, S.px); if (U.uT) g.uniform1f(U.uT, S.t); if (U.uRes) g.uniform2f(U.uRes, W, H); if (U.uN) g.uniform1i(U.uN, 0); if (U.uCurve) g.uniform1f(U.uCurve, S.curve); if (U.uBend) g.uniform1f(U.uBend, S.bend || 0); if (U.uKey) g.uniform3fv(U.uKey, S.key); if (U.uRim) g.uniform3fv(U.uRim, S.rim); if (U.uGlass) g.uniform1f(U.uGlass, S.glass); if (U.uInk) g.uniform1f(U.uInk, S.ink || 0); if (U.uNear) g.uniform1f(U.uNear, S.near || 0); if (U.uBlood) g.uniform3fv(U.uBlood, S.blood); if (U.uBuild) g.uniform1f(U.uBuild, S.build); if (U.uGone) g.uniform1f(U.uGone, S.gone); if (U.uCol) g.uniform3fv(U.uCol, S.cols); if (U.uLit) g.uniform1fv(U.uLit, S.lits); if (U.uBone) g.uniform3f(U.uBone, ...[21, 22, 23].map((i) => S.cols[i] * S.lits[7])); return U; };
  const read = (u, t) => { g.activeTexture(g.TEXTURE0 + u); g.bindTexture(g.TEXTURE_2D, t); };
  return {
    notes, links, sparks, CAP, NS, extras, size, get w() { return W; }, get h() { return H; }, half, lost: () => g.isContextLost(),
    remodel(m) { body = cloud(m); }, anatomy, finer, flesh, bones, get has() { return an ? { fine: !!an.fine, vein: an.vein ? an.vein.n : 0, core: an.core ? an.core.n : 0 } : null; },
    // for the tests: broken points in the light picture (they would spread as black blocks) and its brightest value
    check() { const px = new Float32Array(W * H * 4); g.bindFramebuffer(g.FRAMEBUFFER, scene.f); g.readPixels(0, 0, W, H, g.RGBA, g.FLOAT, px); g.bindFramebuffer(g.FRAMEBUFFER, null); let bad = 0, top = 0; for (const v of px) { if (!(v < 6e4) || v < 0) bad++; else if (v > top) top = v; } return { bad, top }; }, get smooth() { return many; },
    burst(i) { for (let j = 0; j < BU; j++) { burst[j * 2] = i; burst[j * 2 + 1] = 900 + j * 2.39; } g.bindBuffer(g.ARRAY_BUFFER, bBurst); g.bufferSubData(g.ARRAY_BUFFER, 0, burst); },
    upload(places, count) { if (places) { g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, tex); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, TW, TH, g.RGBA, g.FLOAT, notes); } if (count != null) { g.bindBuffer(g.ARRAY_BUFFER, bLink); if (count) g.bufferSubData(g.ARRAY_BUFFER, 0, links, 0, count * 3); g.bindBuffer(g.ARRAY_BUFFER, bSpark); g.bufferSubData(g.ARRAY_BUFFER, 0, sparks); } },
    draw(S) {
      g.bindFramebuffer(g.FRAMEBUFFER, soft ? soft.f : scene.f); g.viewport(0, 0, W, H); g.disable(g.DEPTH_TEST); g.depthMask(true); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); read(0, tex); let U;
      U = use('star', S); g.uniform1f(U.uDpr, S.dpr); g.uniform1f(U.uA, S.stars); g.uniform3fv(U.uTint, S.tint); g.bindVertexArray(vStar); g.drawArrays(g.POINTS, 0, NST);
      if (an && S.model > .004) {
        const strands = (k, wide, flow) => { const U = use('strand', S); g.uniform1f(U.uWide, wide * S.dpr); g.uniform1f(U.uFlow, flow); g.bindVertexArray(an[k].v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, an[k].n); };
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
      if (ex && S.extra > .004 && ex.orbs) { U = use('orb', S); g.uniform1f(U.uA, S.extra); g.uniform3fv(U.uCol, S.cols); g.bindVertexArray(ex.orbs.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, ex.orbs.n); }
      if (ex && S.extra > .004 && ex.blocks) { U = use('block', S); g.uniform1f(U.uA, S.extra); g.uniform3fv(U.uCol, S.cols); g.bindVertexArray(ex.blocks.v); g.drawArraysInstanced(g.TRIANGLES, 0, 36, ex.blocks.n); }
      if (ex && S.extra > .004) { if (ex.n) { U = use('line', S); g.uniform1f(U.uWide, 1.25 * S.dpr); g.uniform1f(U.uA, S.extra); g.uniform3fv(U.uCol, S.cols); g.bindVertexArray(ex.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, ex.n); }
        if (ex.dust) { U = use('model', S); g.uniform1f(U.uBuild, 9); g.uniform1f(U.uGone, 1 - S.extra); g.uniform1f(U.uSize, .0062 * S.point); g.uniform1f(U.uMin, 1.15); g.uniform1f(U.uGain, S.extra); g.uniform3fv(U.uCol, S.cols); g.uniform1fv(U.uLit, S.ones); g.bindVertexArray(ex.dust.v); g.drawArrays(g.POINTS, 0, ex.dust.n); } }
      if (S.links) { U = use('link', S); const seg = S.curve > .001 ? 22 : S.bend > .001 ? 14 : 1; g.uniform1f(U.uSeg, seg); g.uniform1f(U.uWide, (1.5 + .55 * S.curve) * S.dpr); g.bindVertexArray(vLink); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, seg * 2 + 2, S.links); U = use('spark', S); g.uniform1f(U.uAll, 1); g.bindVertexArray(vSpark); g.drawArrays(g.POINTS, 0, NS); }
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
      g.bindFramebuffer(g.FRAMEBUFFER, null); g.viewport(0, 0, W, H); const L = P.last; g.useProgram(L.p); read(0, scene.t); read(1, chain.length ? chain[0].t : scene.t); read(2, rays.t); g.uniform1i(L.U.r, 2); g.uniform1f(L.U.uT, S.t); g.uniform1f(L.U.uRay, S.rays == null ? .2 : S.rays); g.uniform1f(L.U.uFog, S.fog == null ? 1 : S.fog); g.uniform1i(L.U.s, 0); g.uniform1i(L.U.b, 1); g.uniform2f(L.U.uRes, W, H); g.uniform2f(L.U.uC, S.centre[0], S.centre[1]);
      g.uniform3fv(L.U.uBg, S.bg); g.uniform3fv(L.U.uMid, S.mid); g.uniform3fv(L.U.uGlow, S.wash); g.uniform1f(L.U.uBloom, S.bloom); g.uniform1f(L.U.uExp, S.exposure); g.drawArrays(g.TRIANGLES, 0, 3); g.activeTexture(g.TEXTURE0);
    },
  };
}
