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
vec3 way(vec3 a,vec3 b,float t){vec3 s=mix(a,b,t),mm=(a+b)*.5;s+=(vec3(mm.x*.55,-.05+mm.y*.4,mm.z*.45)-mm)*uBend*4.*t*(1.-t)*smoothstep(.1,.9,length(b-a));if(uCurve<.001)return s;float ra=length(a.xz),rb=length(b.xz),ta=atan(a.z,a.x),d=atan(b.z,b.x)-ta;d=d>3.14159?d-6.28318:d<-3.14159?d+6.28318:d;
float r=mix(ra,rb,t)*(1.+.05*sin(3.14159*t)),q=ta+d*t;return mix(s,vec3(cos(q)*r,s.y+.10*sin(3.14159*t)*abs(d)*.3,sin(q)*r),uCurve);}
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
  V + `in vec3 vN,vP,vL,vC;in float vS;uniform vec3 uEye,uKey,uRim;uniform float uT,uBack,uGlass;out vec4 o;
void main(){vec3 N=normalize(vN),v=normalize(uEye-vP);float lat=vP.y-.20*vP.z*vP.z+.10*(vP.x-.6),leaf=sin(lat*118.);N=normalize(N+vec3(.15,1.,0.)*vL.z*.42*cos(lat*118.));float c=dot(N,v);if(uBack>.5)c=-c;
float w=fwidth(c),a=smoothstep(.0,.14+w*1.6,c),f=1.-clamp(c,0.,1.),rim=f*f*f/(1.+w*2.),open=vL.x*vL.x*(1.-.35*vL.z*(.5-.5*leaf)),top=vL.y,d=max(dot(N,uKey),0.),e=max(dot(N,uRim),0.),s=pow(max(dot(N,normalize(v+uKey)),0.),42.);
if(uBack>.5){o=vec4(vC*rim*open*.30*uGlass*vS,1.);return;}
float flow=.5+.5*sin(vP.x*5.-uT*.55+sin(vP.y*6.+uT*.3)*1.6+vP.z*4.);
vec3 l=vC*(.010+.50*d*d*d*open*open*(.10+.90*top*top)+.26*e*e*e*open*open+(1.35*rim+.62*f*f*top*top*open)*(.12+.88*open)*(.80+.40*flow))+mix(vC,vec3(dot(vC,vec3(.4))),.45)*(s*.55*open*top+rim*rim*.75*open);
o=vec4(l*a*vS*uGlass,1.);}`],
  // the bones of the spine
  bone: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aL;layout(location=3) in vec4 aI;layout(location=4) in vec4 aJ;uniform mat4 uVP;out vec3 vN,vP;out vec2 vL;out float vS;
void main(){float q=aJ.z,cq=cos(q),sq=sin(q);vec3 p=aP,n=aN;p.xz=mat2(cq,sq,-sq,cq)*p.xz;n.xz=mat2(cq,sq,-sq,cq)*n.xz;vec2 t=aJ.xy;vec3 w=vec3(p.x*t.y+p.y*t.x,-p.x*t.x+p.y*t.y,p.z);vN=vec3(n.x*t.y+n.y*t.x,-n.x*t.x+n.y*t.y,n.z);
vS=come(aJ.w,h1(q));vL=aL.xy;vP=aI.xyz+w*aI.w*(.4+.6*vS);gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(vP,1.);}`,
  V + `in vec3 vN,vP;in vec2 vL;in float vS;uniform vec3 uEye,uKey,uRim,uBone;uniform float uGlass;out vec4 o;
void main(){vec3 N=normalize(vN),v=normalize(uEye-vP);float c=dot(N,v),w=fwidth(c),a=smoothstep(0.,.16+w*1.8,c),f=(1.-clamp(c,0.,1.))/(1.+w*.8),d=max(dot(N,uKey),0.),e=max(dot(N,uRim),0.),s=pow(max(dot(N,normalize(v+uKey)),0.),36.);
o=vec4((uBone*(.022+.36*d*d*d*vL.x+.22*e*e*e+1.5*f*f*f)+vec3(1.)*(s*.34*vL.x+f*f*f*f*f*.6))*a*vS*uGlass,1.);}`],
  // the skin of the body: only where we look along it, so its edge draws itself as one clean line of light
  skin: [V + COME + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;uniform mat4 uVP;out vec3 vN,vP;out float vS;void main(){vP=aP;vN=aN;vS=come((aP.y+5.9)/6.57,.5+.5*sin(aP.y*3.+aP.z*4.));gl_Position=vS<.004?vec4(2.,2.,2.,1.):uVP*vec4(aP,1.);}`,
  V + `in vec3 vN,vP;in float vS;uniform vec3 uEye,uBone,uRim;uniform float uGlass,uT;out vec4 o;void main(){vec3 N=normalize(vN);float c=abs(dot(N,normalize(uEye-vP))),f=1.-c,e=max(dot(N,uRim),0.);float top=smoothstep(-2.0,-2.9,vP.y),y=vP.y,w=.75+.25*sin(y*2.3+uT*.35+sin(vP.x*2.+vP.z*1.5)*1.4),tip=smoothstep(-3.6,-5.6,y);
o=vec4((uBone*(.010+.030*f*f+.34*pow(f,5.)*w+(.55+.35*tip)*pow(f,14.))+vec3(1.)*pow(f,22.)*.55)*(.10+.90*top)*smoothstep(0.,.035+fwidth(c)*2.2,c)*(1.+.5*e)*vS*uGlass,1.);}`],
  // nerve fibres, the cord, the ribs of light, the threads of the skin; light runs along them
  strand: [V + COME + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec3 aN;layout(location=3) in vec4 aD;layout(location=4) in vec3 aE;uniform mat4 uVP;uniform vec2 uRes;uniform vec3 uEye;uniform float uWide,uFrom;out vec3 vC;out float vS,vT,vH;
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(aA,1.),B=uVP*vec4(aB,1.);if(A.w<.05||B.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec3 q=t<.5?aA:aB;float s=come(clamp((q.y+5.9)/6.57,0.,1.),aE.z),L=1.;
if(dot(aN,aN)>.2){float c=dot(aN,normalize(uEye-q));L=(.10+1.1*pow(1.-abs(c),2.2))*(c<0.?.5:1.);}
int a=int(aD.x+.5),b=int(aD.y+.5);float k=t<.5?aE.x:aE.y;vC=mix(uCol[a]*uLit[a],uCol[b]*uLit[b],smoothstep(.2,.8,k))*mix(aD.z,aD.w,t)*L*s;vT=k;vH=aE.z;
if(max(vC.r,max(vC.g,vC.b))<.0012){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;d/=max(length(d),1e-4);vec4 p=t<.5?A:B;p.xy+=vec2(-d.y,d.x)*side*uWide*2./uRes*p.w;vS=side;gl_Position=p;}`,
  V + `in vec3 vC;in float vS,vT,vH;uniform float uT,uFlow,uGlass;out vec4 o;void main(){float a=1.-abs(vS),f=fract(vT*.8-uT*(.10+.09*fract(vH*7.3))*uFlow+vH*13.),g=exp(-(1.-f)*22.)+exp(-f*90.);vec3 c=vC*(1.+2.2*g)+vec3(dot(vC,vec3(.45)))*g*3.2;o=vec4(c*a*a*(3.-2.*a)*uGlass,1.);}`],
  model: [V + `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 aD;
uniform mat4 uVP;uniform vec3 uEye;uniform float uPx,uT,uBuild,uGone,uSize,uGain,uMin;uniform vec3 uCol[32];uniform float uLit[32];out vec3 vC;
float h(float x){return fract(sin(x*78.233)*43758.5453);}
void main(){int k=int(aD.x+.5);float r1=h(aD.w+.11),r2=h(aD.w+.37),r3=h(aD.w+.73);vec3 rd=normalize(vec3(r1,r2,r3)-.5+1e-4);
float s=clamp((uBuild*1.5-aD.z*.95-aD.w*.22)/.33,0.,1.);s=1.-pow(1.-s,3.);
vec3 far=vec3(0.,-5.7+aD.z*5.2,0.)*(.35+.65*aD.z)+vec3(0.,-2.6*(1.-aD.z),0.)+rd*(1.1+2.2*r2);far.y-=1.2;
vec3 q=mix(far,aP,s);float g=clamp(uGone*1.35-r1*.35,0.,1.);g=g*g*(3.-2.*g);q+=(aN*.5+rd*.9)*g*(.6+1.3*r3)+vec3(0.,g*g*(.8*r2-.2),0.);
vec3 e=uEye-q;float d=length(e),nl=dot(aN,aN),c=dot(aN,e/d),f=1.-abs(c);float L=nl<.25?1.:(.16+.84*pow(f,2.2))*(c<0.?.5:1.);
float px=uPx*uSize/d,b=min(1.,px/uMin);gl_PointSize=clamp(px,uMin,7.);b*=px>7.?px*px/49.:1.;
float a=aD.y*L*mix(.10+.5*s,1.,s*s)*step(.001,s)*(1.-g)*(1.-g)*uGain*uLit[k]*b;vC=uCol[k]*a;gl_Position=a<.0015?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);o=vec4(vC*smoothstep(1.,.25,d),1.);}`],
  // a note: a white-hot point in a halo of its colour
  note: [V + NOTE + `uniform float uSize,uMax,uIn;out vec3 vC;out float vR;out float vW;
void main(){vec4 p=at(gl_VertexID,0),s=at(gl_VertexID,1),c=at(gl_VertexID,2);if(uIn>.01&&s.y<1.9){float q=dot(normalize(p.xyz-vec3(.05,-.08,0.)),normalize(uEye-p.xyz));s.y*=mix(1.,mix(.20,1.,smoothstep(-.30,.30,q)),uIn);}float d=length(uEye-p.xyz),r=uPx*s.x*uSize/d,R=clamp(r*5.5,3.,uMax);vR=R/max(r,.55);
float keep=min(1.,r/.55);vC=c.rgb*s.y*keep*keep;vW=clamp(.35+.5*s.y,0.,1.);gl_PointSize=R;gl_Position=s.y<.004?vec4(2.,2.,2.,1.):uVP*vec4(p.xyz,1.);}`,
  V + `in vec3 vC;in float vR;in float vW;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);if(d>1.)discard;float q=d*vR,k=exp(-q*q*1.7),h=(exp(-q*1.5)*.30+exp(-q*.55)*.045)*(1.-d)*(1.-d);vec2 x=abs(gl_PointCoord*2.-1.);float g=vW>.72?(exp(-x.x*vR*3.2-x.y*vR*.42)+exp(-x.y*vR*3.2-x.x*vR*.42))*(vW-.72)*1.5*(1.-d):0.;
o=vec4(mix(vC,vec3(dot(vC,vec3(.34))*1.8),clamp(k*(vW+.15),0.,1.))*(k*1.6+g)+vC*h,1.);}`],
  link: [V + NOTE + WAY + `layout(location=0) in vec3 aE;uniform float uSeg;uniform vec2 uRes;uniform float uWide;out vec3 vC;out float vS;
void main(){int a=int(aE.x),b=int(aE.y);float t=float(gl_VertexID/2)/uSeg,side=float(gl_VertexID%2)*2.-1.;
vec3 A=at(a,0).xyz,B=at(b,0).xyz;float e=1./uSeg;vec4 p=uVP*vec4(way(A,B,t),1.),q=uVP*vec4(way(A,B,t<.999?t+e:t-e),1.);if(p.w<.02||q.w<.02){gl_Position=vec4(2.,2.,2.,1.);return;}
vec2 dir=(q.xy/q.w-p.xy/p.w)*uRes*(t<.999?1.:-1.);dir=dir/max(length(dir),1e-4);vec2 n=vec2(-dir.y,dir.x);vS=side;vec3 ca=at(a,2).rgb,cb=at(b,2).rgb;
vC=mix(ca,cb,smoothstep(.1,.9,t))*aE.z*(.72+.28*abs(t*2.-1.))*clamp(at(a,3).w,0.,1.)*clamp(at(b,3).w,0.,1.);p.xy+=n*side*uWide*2./uRes*p.w;gl_Position=p;}`,
  V + `in vec3 vC;in float vS;out vec4 o;void main(){float a=1.-abs(vS);o=vec4(vC*a*a*(3.-2.*a)*1.5,1.);}`],
  // the sparks that run along the lit links
  spark: [V + NOTE + WAY + `layout(location=0) in vec4 aS;uniform float uAll;out vec3 vC;
void main(){int a=int(aS.x),b=int(aS.y);float t=fract(uT*(.16+.2*aS.w)+aS.w*7.3);vec3 q=way(at(a,0).xyz,at(b,0).xyz,t);float d=length(uEye-q);
float i=aS.z*sin(3.14159*t)*uAll;vC=mix(at(a,2).rgb,vec3(1.),.55)*i;gl_PointSize=clamp(uPx*.030/d,2.5,16.);gl_Position=i<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){float d=length(gl_PointCoord*2.-1.);if(d>1.)discard;o=vec4(vC*(exp(-d*d*7.)+.18*(1.-d)),1.);}`],
  // the dust round the big notes, and the burst of the one he picks
  dust: [V + NOTE + `layout(location=0) in vec2 aO;uniform float uDust;uniform vec4 uBurst;out vec3 vC;
void main(){int i=int(aO.x);vec4 p=at(i,0),s=at(i,1);float a=hash(aO.y+.13),b=hash(aO.y+.41),c=hash(aO.y+.77),r=s.x*(1.6+7.5*pow(c,1.7));vec3 u=dirOf(a+uT*.012*(b-.5),b);float l=s.y*uDust*(1.-.75*c);
if(int(uBurst.x)==i&&uBurst.y>0.){float k=uBurst.y,z=1.-pow(1.-k,3.);r+=z*(.10+.42*c)*uBurst.z;l+=(1.-k)*(1.-k)*2.6*step(.001,k);}
vec3 q=p.xyz+u*r;float d=length(uEye-q);vC=mix(at(i,2).rgb,vec3(1.),.35)*l;gl_PointSize=clamp(uPx*.0085/d,1.6,9.);gl_Position=l<.01?vec4(2.,2.,2.,1.):uVP*vec4(q,1.);}`,
  V + `in vec3 vC;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;o=vec4(vC*smoothstep(1.,.1,dot(p,p)),1.);}`],
  // the light behind a note that flies
  trail: [V + NOTE + `uniform vec2 uRes;uniform float uWide;out vec3 vC;out vec2 vS;
void main(){int i=gl_InstanceID;vec4 p=at(i,0),v=at(i,3),s=at(i,1);float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.,sp=length(v.xyz);if(sp<.02||s.y<.34){gl_Position=vec4(2.,2.,2.,1.);return;}
vec4 A=uVP*vec4(p.xyz,1.),B=uVP*vec4(p.xyz-v.xyz,1.);if(A.w<.05||B.w<.05){gl_Position=vec4(2.,2.,2.,1.);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;float l=length(d);d/=max(l,1e-3);vec4 q=t<.5?A:B;
q.xy+=vec2(-d.y,d.x)*side*uWide*(1.-.6*t)*2./uRes*q.w;vS=vec2(side,t);vC=at(i,2).rgb*s.y*min(1.,sp*3.)*smoothstep(2.,14.,l)*.55;gl_Position=q;}`,
  V + `in vec3 vC;in vec2 vS;out vec4 o;void main(){float a=1.-abs(vS.x),t=1.-vS.y;o=vec4(vC*a*t*t,1.);}`],
  star: [V + `layout(location=0) in vec4 aS;uniform mat4 uVP;uniform vec3 uEye;uniform float uDpr,uA;uniform vec3 uTint;out vec3 vC;out float vB;
void main(){vec3 q=uEye+aS.xyz*30.;float b=aS.w;vB=b;gl_PointSize=uDpr*(b>.93?9.:1.1+1.7*b);vC=mix(vec3(.8,.92,.95),uTint,.35*step(.8,b))*(b>.93?.75:.10+.42*b*b)*uA;gl_Position=uVP*vec4(q,1.);}`,
  V + `in vec3 vC;in float vB;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float d=length(p);if(d>1.)discard;o=vec4(vB>.93?vC*(exp(-d*d*42.)*1.5+exp(-d*5.)*.22*(1.-d)):vC*(1.-d*d),1.);}`],
  // rings, beams, edges: a line with a bright head (aM: how bright, turns per second, 0 plain / 1 fades from B to A, colour number)
  line: [V + `layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec4 aM;layout(location=3) in vec2 aF;uniform mat4 uVP;uniform vec2 uRes;uniform float uT,uWide,uA;uniform vec3 uCol[32];out vec3 vC;out float vS;
vec3 sp(vec3 p,float w){float a=w*uT,c=cos(a),s=sin(a);return vec3(p.x*c-p.z*s,p.y,p.x*s+p.z*c);}
void main(){float t=float(gl_VertexID/2),side=float(gl_VertexID%2)*2.-1.;vec4 A=uVP*vec4(sp(aA,aM.y),1.),B=uVP*vec4(sp(aB,aM.y),1.);float n=.05;if(A.w<n&&B.w<n){gl_Position=vec4(2.,2.,2.,1.);return;}
if(A.w<n)A=mix(B,A,(B.w-n)/(B.w-A.w));if(B.w<n)B=mix(A,B,(A.w-n)/(A.w-B.w));vec2 d=(B.xy/B.w-A.xy/A.w)*uRes;d/=max(length(d),1e-4);vec4 q=t<.5?A:B;q.xy+=vec2(-d.y,d.x)*side*uWide*2./uRes*q.w;vS=side;vC=uCol[int(aM.w+.5)]*aM.x*uA*mix(aF.x,aF.y,t);gl_Position=q;}`,
  V + `in vec3 vC;in float vS;out vec4 o;void main(){float a=1.-abs(vS);o=vec4(vC*a*1.4,1.);}`],
  sun: [V + `uniform mat4 uVP;uniform vec2 uRes;uniform float uPx,uA;uniform vec3 uEye;out vec2 vP;void main(){vec2 c=vec2(float(gl_VertexID%2),float(gl_VertexID/2))*2.-1.;vP=c;vec4 p=uVP*vec4(0.,0.,0.,1.);p.xy+=c*uPx*.62/length(uEye)*2./uRes*p.w;gl_Position=uA<.01?vec4(2.,2.,2.,1.):p;}`,
  V + `in vec2 vP;uniform float uA;uniform vec3 uTint;out vec4 o;void main(){float d=length(vP);if(d>1.)discard;float s=exp(-d*d*210.)*7.+exp(-d*14.)*1.3+exp(-d*4.5)*.20*(1.-d);float ray=(exp(-abs(vP.x)*90.)+exp(-abs(vP.y)*90.))*pow(1.-d,5.)*.5;o=vec4((mix(uTint,vec3(1.),.75)*s+vec3(1.)*ray)*uA,1.);}`],
};
const QUAD = V + 'out vec2 u;void main(){u=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(u*2.-1.,0.,1.);}';
const DOWN = V + `in vec2 u;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;vec3 f(vec2 d){vec3 c=texture(s,u+d*px).rgb;return first>.5?c/(1.+max(c.r,max(c.g,c.b))*.16):c;}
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
  const P = {}; for (const k in SRC) P[k] = make(...SRC[k]); P.down = make(QUAD, DOWN); P.up = make(QUAD, UP); P.last = make(QUAD, LAST); P.ray = make(QUAD, RAY); const none = g.createVertexArray();
  const cloud = (m) => { const d = new Float32Array(m.n * 4); let s = 1; for (let i = 0; i < m.n; i++) { s = (s * 16807) % 2147483647; d[i * 4] = m.part[i]; d[i * 4 + 1] = m.amp[i]; d[i * 4 + 2] = m.rise ? m.rise[i] : 0; d[i * 4 + 3] = s / 2147483647; } return { n: m.n, v: vao([[0, buf(m.pos), 3], [1, buf(m.nor), 3], [2, buf(d), 4]]) }; };
  let body = cloud(M);
  // the notes: 4 rows a note: place | size, brightness | colour | speed, there
  const TH = Math.ceil(N / TW) * 4, notes = new Float32Array(TW * TH * 4), tex = g.createTexture(); g.bindTexture(g.TEXTURE_2D, tex); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA32F, TW, TH, 0, g.RGBA, g.FLOAT, null); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.NEAREST);
  const links = new Float32Array(CAP * 3), bLink = buf(links, g.DYNAMIC_DRAW), vLink = vao([[0, bLink, 3, 0, 0, 1]]);   // from, to, how bright: only the ones that shine
  const NS = 220, sparks = new Float32Array(NS * 4), bSpark = buf(sparks, g.DYNAMIC_DRAW), vSpark = vao([[0, bSpark, 4]]);
  const DU = 34, dust = new Float32Array(seeds.length * DU * 2); seeds.forEach((s, i) => { for (let j = 0; j < DU; j++) { dust[(i * DU + j) * 2] = s; dust[(i * DU + j) * 2 + 1] = i * 7.31 + j * 1.77; } }); const vDust = vao([[0, buf(dust), 2]]);
  const BU = 170, burst = new Float32Array(BU * 2), bBurst = buf(burst, g.DYNAMIC_DRAW), vBurst = vao([[0, bBurst, 2]]);
  const NST = 900, st = new Float32Array(NST * 4); { let s = 99; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let i = 0; i < NST; i++) { const z = r() * 2 - 1, a = r() * 6.2832, q = Math.sqrt(1 - z * z); st.set([Math.cos(a) * q, z, Math.sin(a) * q, r()], i * 4); } } const vStar = vao([[0, buf(st), 4]]);
  let ex = null;                                                // the lines and the extra dust of the shape that is shown
  function extras(x) { if (ex) { for (const b of ex.b) g.deleteBuffer(b); if (ex.v) g.deleteVertexArray(ex.v); } ex = null; if (!x) return; const n = x.lines.length / 12, b = buf(new Float32Array(x.lines)); ex = { n, b: [b], v: vao([[0, b, 3, 12, 0, 1], [1, b, 3, 12, 3, 1], [2, b, 4, 12, 6, 1], [3, b, 2, 12, 10, 1]]), dust: x.dust ? cloud(x.dust) : null }; }

  // the real anatomy (anatomy.js): the glass brain, the bones, the skin, the lines
  let an = null; const mesh = (list, idx) => { const v = g.createVertexArray(); g.bindVertexArray(v); for (const [loc, data, size, type = g.FLOAT, norm = false, stride = 0, off = 0, div = 0] of list) { const b = data instanceof WebGLBuffer ? data : buf(data); g.bindBuffer(g.ARRAY_BUFFER, b); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, size, type, norm, stride, off); g.vertexAttribDivisor(loc, div); } if (idx) { const e = g.createBuffer(); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, e); g.bufferData(g.ELEMENT_ARRAY_BUFFER, idx, g.STATIC_DRAW); } g.bindVertexArray(null); return v; };
  function anatomy(a) { const w = buf(a.weights), i = buf(a.bones), s = buf(a.strands), U8 = g.UNSIGNED_BYTE; an = { a, brain: mesh([[0, a.brain.pos, 3], [1, a.brain.nor, 3], [2, a.brain.light, 3, U8, true], [3, w, 4, U8, true, 8, 0], [4, w, 4, U8, true, 8, 4]], a.brain.idx), nB: a.brain.idx.length, bone: mesh([[0, a.bone.pos, 3], [1, a.bone.nor, 3], [2, a.bone.light, 3, U8, true], [3, i, 4, g.FLOAT, false, 32, 0, 1], [4, i, 4, g.FLOAT, false, 32, 16, 1]], a.bone.idx), nO: a.bone.idx.length, many: a.bones.length / 8,
    skin: mesh([[0, a.shell.pos, 3], [1, a.shell.nor, 3]], a.shell.idx), nS: a.shell.idx.length, ...Object.fromEntries([['inner', 0, a.first], ['cord', a.first, a.cord - a.first], ['outer', a.cord, a.strands.length / 16 - a.cord]].map(([k, from, n]) => [k, { n, v: mesh([[0, s, 3, g.FLOAT, false, 64, from * 64, 1], [1, s, 3, g.FLOAT, false, 64, from * 64 + 12, 1], [2, s, 3, g.FLOAT, false, 64, from * 64 + 24, 1], [3, s, 4, g.FLOAT, false, 64, from * 64 + 36, 1], [4, s, 3, g.FLOAT, false, 64, from * 64 + 52, 1]]) }])), points: cloud(a.points) }; }

  let W = 0, H = 0, chain = [], scene = null, many = 1, soft = null, deep = null, rays = null; const F = half ? [g.RGBA16F, g.HALF_FLOAT] : [g.RGBA8, g.UNSIGNED_BYTE];
  const target = (w, h) => { const t = g.createTexture(), f = g.createFramebuffer(); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, F[0], w, h, 0, g.RGBA, F[1], null); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.LINEAR); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); return { t, f, w, h }; };
  function size(w, h) { w = Math.max(2, w | 0); h = Math.max(2, h | 0); if (w === W && h === H) return; W = canvas.width = w; H = canvas.height = h; for (const x of [scene, rays, ...chain]) if (x) { g.deleteTexture(x.t); g.deleteFramebuffer(x.f); } if (soft) { g.deleteFramebuffer(soft.f); g.deleteRenderbuffer(soft.c); soft = null; } if (deep) g.deleteRenderbuffer(deep); scene = target(w, h); rays = target(Math.max(2, w >> 3), Math.max(2, h >> 3));
    // smooth edges (four samples a point) where the screen has the room for it, and a depth picture so the near folds hide the far ones
    many = 1; if (half && w * h < 2.4e6) { const n = g.getInternalformatParameter(g.RENDERBUFFER, F[0], g.SAMPLES); if (n && n[0] >= 4) many = 4; } deep = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, deep); g.renderbufferStorageMultisample(g.RENDERBUFFER, many > 1 ? many : 0, g.DEPTH_COMPONENT24, w, h);
    if (many > 1) { const f = g.createFramebuffer(), c = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, c); g.renderbufferStorageMultisample(g.RENDERBUFFER, many, F[0], w, h); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.RENDERBUFFER, c); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, g.RENDERBUFFER, deep); soft = { f, c }; if (g.checkFramebufferStatus(g.FRAMEBUFFER) !== g.FRAMEBUFFER_COMPLETE) { g.deleteFramebuffer(f); g.deleteRenderbuffer(c); g.deleteRenderbuffer(deep); soft = null; many = 1; deep = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, deep); g.renderbufferStorage(g.RENDERBUFFER, g.DEPTH_COMPONENT24, w, h); } }
    if (!soft) { g.bindFramebuffer(g.FRAMEBUFFER, scene.f); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, g.RENDERBUFFER, deep); }
    chain = []; for (let i = 0; i < 7 && Math.min(w, h) > 12; i++) { w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); chain.push(target(w, h)); } }
  const use = (k, S) => { const { p, U } = P[k]; g.useProgram(p); if (U.uVP) g.uniformMatrix4fv(U.uVP, false, S.vp); if (U.uEye) g.uniform3fv(U.uEye, S.eye); if (U.uPx) g.uniform1f(U.uPx, S.px); if (U.uT) g.uniform1f(U.uT, S.t); if (U.uRes) g.uniform2f(U.uRes, W, H); if (U.uN) g.uniform1i(U.uN, 0); if (U.uCurve) g.uniform1f(U.uCurve, S.curve); if (U.uBend) g.uniform1f(U.uBend, S.bend || 0); if (U.uKey) g.uniform3fv(U.uKey, S.key); if (U.uRim) g.uniform3fv(U.uRim, S.rim); if (U.uGlass) g.uniform1f(U.uGlass, S.glass); if (U.uBuild) g.uniform1f(U.uBuild, S.build); if (U.uGone) g.uniform1f(U.uGone, S.gone); if (U.uCol) g.uniform3fv(U.uCol, S.cols); if (U.uLit) g.uniform1fv(U.uLit, S.lits); if (U.uBone) g.uniform3f(U.uBone, ...[21, 22, 23].map((i) => S.cols[i] * S.lits[7])); return U; };
  const read = (u, t) => { g.activeTexture(g.TEXTURE0 + u); g.bindTexture(g.TEXTURE_2D, t); };
  return {
    notes, links, sparks, CAP, NS, extras, size, get w() { return W; }, get h() { return H; }, half, lost: () => g.isContextLost(),
    remodel(m) { body = cloud(m); }, anatomy, get smooth() { return many; },
    burst(i) { for (let j = 0; j < BU; j++) { burst[j * 2] = i; burst[j * 2 + 1] = 900 + j * 2.39; } g.bindBuffer(g.ARRAY_BUFFER, bBurst); g.bufferSubData(g.ARRAY_BUFFER, 0, burst); },
    upload(places, count) { if (places) { g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, tex); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, TW, TH, g.RGBA, g.FLOAT, notes); } if (count != null) { g.bindBuffer(g.ARRAY_BUFFER, bLink); if (count) g.bufferSubData(g.ARRAY_BUFFER, 0, links, 0, count * 3); g.bindBuffer(g.ARRAY_BUFFER, bSpark); g.bufferSubData(g.ARRAY_BUFFER, 0, sparks); } },
    draw(S) {
      g.bindFramebuffer(g.FRAMEBUFFER, soft ? soft.f : scene.f); g.viewport(0, 0, W, H); g.disable(g.DEPTH_TEST); g.depthMask(true); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); read(0, tex); let U;
      U = use('star', S); g.uniform1f(U.uDpr, S.dpr); g.uniform1f(U.uA, S.stars); g.uniform3fv(U.uTint, S.tint); g.bindVertexArray(vStar); g.drawArrays(g.POINTS, 0, NST);
      if (an && S.model > .004) {
        const strands = (k, wide, flow) => { const U = use('strand', S); g.uniform1f(U.uWide, wide * S.dpr); g.uniform1f(U.uFlow, flow); g.bindVertexArray(an[k].v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, an[k].n); };
        if (S.lits[7] > .01) { use('skin', S); g.bindVertexArray(an.skin); g.drawElements(g.TRIANGLES, an.nS, g.UNSIGNED_SHORT, 0); strands('outer', .72, 1.5); }
        // first only the depth, then the light of what is in front
        g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL); g.enable(g.CULL_FACE); g.colorMask(false, false, false, false); const bones = () => { if (S.lits[7] < .01) return; use('bone', S); g.bindVertexArray(an.bone); g.drawElementsInstanced(g.TRIANGLES, an.nO, g.UNSIGNED_SHORT, 0, an.many); }, brain = (back) => { const U = use('glass', S); g.uniform1f(U.uBack, back); g.bindVertexArray(an.brain); g.drawElements(g.TRIANGLES, an.nB, g.UNSIGNED_SHORT, 0); };
        bones(); brain(0); g.colorMask(true, true, true, true); g.depthMask(false); bones(); brain(0); g.disable(g.CULL_FACE); if (S.lits[7] > .01) strands('cord', .7, 1.5); g.enable(g.CULL_FACE); g.disable(g.DEPTH_TEST); g.cullFace(g.FRONT); brain(1); g.cullFace(g.BACK); g.disable(g.CULL_FACE);
        const lit = S.fibre; if (lit > .004) { const keep = S.glass; S.glass = lit; strands('inner', .66, 1); S.glass = keep; }
        g.enable(g.DEPTH_TEST); U = use('model', S); g.uniform1f(U.uSize, .0042 * S.point); g.uniform1f(U.uMin, 1.); g.uniform1f(U.uGain, S.model * .85); g.bindVertexArray(an.points.v); g.drawArrays(g.POINTS, 0, an.points.n); g.disable(g.DEPTH_TEST);
      }
      if (S.model > .004) { U = use('model', S); g.uniform1f(U.uBuild, S.build); g.uniform1f(U.uGone, S.gone); g.uniform1f(U.uSize, (an ? .0046 : .0062) * S.point); g.uniform1f(U.uMin, 1.15); g.uniform1f(U.uGain, S.model * (an ? S.skin : 1)); g.uniform3fv(U.uCol, S.cols); g.uniform1fv(U.uLit, S.lits); g.bindVertexArray(body.v); g.drawArrays(g.POINTS, 0, body.n); }
      if (ex && S.extra > .004) { if (ex.n) { U = use('line', S); g.uniform1f(U.uWide, .95 * S.dpr); g.uniform1f(U.uA, S.extra); g.uniform3fv(U.uCol, S.cols); g.bindVertexArray(ex.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, ex.n); }
        if (ex.dust) { U = use('model', S); g.uniform1f(U.uBuild, 9); g.uniform1f(U.uGone, 1 - S.extra); g.uniform1f(U.uSize, .0062 * S.point); g.uniform1f(U.uMin, 1.15); g.uniform1f(U.uGain, S.extra); g.uniform3fv(U.uCol, S.cols); g.uniform1fv(U.uLit, S.ones); g.bindVertexArray(ex.dust.v); g.drawArrays(g.POINTS, 0, ex.dust.n); } }
      if (S.links) { U = use('link', S); g.uniform1f(U.uSeg, S.curve > .001 || S.bend > .001 ? 14 : 1); g.uniform1f(U.uWide, .95 * S.dpr); g.bindVertexArray(vLink); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, S.curve > .001 || S.bend > .001 ? 30 : 4, S.links); U = use('spark', S); g.uniform1f(U.uAll, 1); g.bindVertexArray(vSpark); g.drawArrays(g.POINTS, 0, NS); }
      if (S.fly) { U = use('trail', S); g.uniform1f(U.uWide, 2.2 * S.dpr); g.bindVertexArray(none); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, N); }
      if (S.dots > .004) { U = use('note', S); g.uniform1f(U.uSize, S.point); g.uniform1f(U.uMax, Math.min(220, 74 * S.dpr)); g.uniform1f(U.uIn, S.inside || 0); g.bindVertexArray(none); g.drawArrays(g.POINTS, 0, N); }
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
