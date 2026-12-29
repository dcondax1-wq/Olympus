// THE ROOF ON THE AGENCY TAB (night 12-28, second round): a real house in three dimensions, no library, no picture files. Every call he logs
// lays one shingle: 15 make a course (a day), 14 courses reach the ridge (the plan's calls for a first client). mount(cv, box) draws it into the
// canvas; the box says where the house stands. It draws on demand and then stops; only rain or snow keeps it going, 30 a second. On a phone
// that cannot keep up it uses fewer pixels. Without WebGL2 it returns null and the still picture in agency-one.css stays.
export const COURSE = 15, COURSES = 14, FULL = COURSE * COURSES;
const PW = .76, EX = .66, W = COURSE * PW, L = COURSES * EX, A = 50 * Math.PI / 180, SA = Math.sin(A), CA = Math.cos(A), T = .075, LEN = EX * 1.85;   // a shingle, the slope, its lean, how thick
const RY = L * SA, RZ = -L * CA, BASE = -3.1;                                                                // the ridge, the lawn (0 = the eave)
const on = (u, v, h) => [u, v * SA + h * CA, -v * CA + h * SA];                                              // a point on the roof: along, up the slope, above the wood
const rnd = (a, b) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };

// ---------------------------------------------------------------------------------------------- the shaders
const LIB = `precision highp float;precision highp sampler2DShadow;
float h1(vec2 a){a=fract(a*vec2(123.34,456.21));a+=dot(a,a+45.32);return fract(a.x*a.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
`;
const GEO = `layout(location=0)in vec3 aP;layout(location=1)in vec3 aN;layout(location=2)in vec3 aT;layout(location=3)in vec4 aI;layout(location=4)in vec2 aJ;
uniform mat4 FM;uniform float FLY,SET;
const float SA=${SA.toFixed(6)},CA=${CA.toFixed(6)},EX=${EX},LEN=${LEN.toFixed(4)},TH=${T};
vec3 onr(vec3 r){return vec3(r.x,r.y*SA+r.z*CA,-r.y*CA+r.z*SA);}
void place(out vec3 w,out vec3 n,out vec3 q){
 if(aT.z>.5){w=aP;n=aN;q=vec3(aT.xy,0.);return;}
 float t=TH*(1.+.65*step(.52,fract(aJ.x*7.3))),lip=.05*fract(aJ.x*3.1)-.01;                              // some are double thick, none line up perfectly
 q=vec3(mix(aI.x+.012,aI.y-.012,aP.x),aP.y*LEN,aP.z);
 float air=clamp((aI.w-SET)/26.,0.,1.);
 vec3 r=vec3(q.x,aI.z*EX-lip+q.y,TH*1.85*(1.-aP.y)+aP.z*mix(t,TH*.8,aP.y)+air*air*7.);
 w=onr(r);vec3 m=aN;m.y-=0.;m=normalize(vec3(m.x,m.y,m.z)+vec3(0.,-.14,0.)*step(.5,aN.z));n=onr(m);
 if(FLY>.5){w=(FM*vec4(w,1.)).xyz;n=mat3(FM)*n;}
}`;
const VS = `#version 300 es
${LIB}${GEO}uniform mat4 VP;out vec3 vW,vN,vQ;flat out vec4 vI;flat out vec3 vJ;void main(){vec3 w,n,q;place(w,n,q);vW=w;vN=n;vQ=q;vI=aI;vJ=vec3(aJ,aT.z);gl_Position=VP*vec4(w,1.);}`;
const VD = `#version 300 es
${LIB}${GEO}uniform mat4 LVP;void main(){vec3 w,n,q;place(w,n,q);gl_Position=LVP*vec4(w,1.);}`;
const FD = `#version 300 es
precision mediump float;void main(){}`;
const FS = `#version 300 es
${LIB}in vec3 vW,vN,vQ;flat in vec4 vI;flat in vec3 vJ;out vec4 O;
uniform sampler2DShadow SM;uniform mat4 LVP;uniform vec3 EYE,KD,KC,SK,GR,HZ,LP,LC,BG;uniform float N,N0,DAY,RAIN,SNOW,LIT,SWR,SWX,SWI,ALL,HIT,FEL,FLY;
const float EX=${EX},PW=${PW},WD=${W.toFixed(3)},LS=${L.toFixed(3)};
const vec3 NR=vec3(0.,${CA.toFixed(5)},${SA.toFixed(5)}),UP=vec3(0.,${SA.toFixed(5)},${(-CA).toFixed(5)});
float shadow(vec3 w,vec3 n){vec4 q=LVP*vec4(w+n*.018,1.);vec3 p=q.xyz*.5+.5;if(p.x<0.||p.y<0.||p.x>1.||p.y>1.)return 1.;p.z-=.0009;float s=0.;vec2 o=1.1/vec2(textureSize(SM,0));
 for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)s+=texture(SM,vec3(p.xy+vec2(i,j)*o,p.z));return s/9.;}
vec3 tone(vec3 c){c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);return pow(clamp(c,0.,1.),vec3(1./2.2));}
void main(){
 vec3 n=normalize(vN),V=normalize(EYE-vW),alb=vec3(.5),em=vec3(0.);float gl=.0,sp=20.,ao=1.,m=vJ.z,fw=length(fwidth(vQ.xy))*.7;vec2 q=vQ.xy;
 float fine=smoothstep(.030,.008,fw);
 if(m<.5){                                                                                              // a shingle: stone grains on felt
  float s=vJ.x,a=fract(s*17.3),b=fract(s*5.7),g=h1(floor(q*vec2(92.,92.)+s*50.)),g2=h1(floor(q*46.+s*9.)),v=q.y/EX;
  alb=mix(vec3(.098,.108,.130),vec3(.178,.190,.215),a);alb=mix(alb,vec3(.215,.196,.200),step(.84,b)*.7);alb=mix(alb,vec3(.068,.084,.118),step(b,.2)*.75);
  vec3 td=mix(vec3(.300,.072,.045),vec3(.400,.112,.072),a);float now=step(N0-.5,vI.w);alb=mix(alb,td,now*.86);
  float blot=vn(q*vec2(9.,14.)+s*30.);alb*=.80+.42*blot;
  alb*=1.+((g-.5)*.85+(g2-.5)*.5)*fine;alb+=step(.965,g)*.10*fine;
  float head=step(1.,v);alb=mix(alb,alb*.55+vec3(.012),head*.8);
  if(head>.5&&aIlow()){}
  float nail=0.;for(int k=0;k<2;k++){vec2 d=vec2(q.x-mix(vI.x,vI.y,.22+.56*float(k)),q.y-EX*1.16);nail=max(nail,smoothstep(.038+fw,.030,length(d)));}
  alb=mix(alb,vec3(.55,.58,.62),nail);gl=.05+.5*nail;sp=mix(14.,40.,nail);
  float nx=step(vI.w+15.5,N)*(1.-FLY);ao*=1.-.62*smoothstep(.72,1.02,v)*nx;                             // the next course rests on this one
  float ed=min(q.x-vI.x,vI.y-q.x);ao*=.55+.45*smoothstep(.0,.05,ed);
  n=normalize(n+(vec3(g,g2,h1(floor(q*92.)+3.))-.5)*.62*fine);
  if(vJ.y>.5){float gw=smoothstep(.0,.26,ed)*smoothstep(.0,.30,min(v,1.-v)+.06);em+=mix(vec3(.85,.16,.075),vec3(1.05,.44,.30),gw)*(.55+.55*gw)*(.86+.28*g*fine)*(1.-head)*mix(1.,.80,DAY);}           // they want to see it: this one is lit
  float sw=exp(-pow((q.x-SWX)*1.15,2.))*step(abs(vI.z-SWR),.4)*SWI+exp(-pow((vI.z-ALL)*.60,2.))*step(-3.,ALL)*.42;em+=(alb*1.5+vec3(.075,.040,.038))*sw*vec3(1.,.62,.58)*2.0*(1.-head)*(1.-FLY);
 }else if(m<1.5){                                                                                        // the bare wood: boards across, a joint here and there, nails, grain
  float bh=.62,r=floor(q.y/bh),f=fract(q.y/bh),jx=(q.x+h1(vec2(r,4.))*5.)/4.6,ji=floor(jx),jf=fract(jx),id=h1(vec2(r,ji));
  float gr=vn(vec2(q.x*1.7+id*30.,q.y*30.))*.55+vn(vec2(q.x*5.+id*9.,q.y*82.))*.45*smoothstep(.022,.006,fw)+.22*smoothstep(.022,.006,fw)*0.;
  alb=mix(vec3(.300,.176,.128),vec3(.470,.300,.222),id);alb*=.66+.62*gr;
  float kn=length((vec2(fract(q.x*.31+id),f)-vec2(.5,.35+.3*id))*vec2(3.2*3.2,bh*3.4));alb*=1.-.45*smoothstep(.42,.16,kn)*step(.55,id);
  float gap=min(f,1.-f)*bh,jg=min(jf,1.-jf)*4.6;float ln=max(smoothstep(.022+fw*.6,.006,gap),smoothstep(.018+fw*.6,.004,jg));alb*=1.-.86*ln;ao*=1.-.30*smoothstep(.12,.0,gap);
  vec2 nd=vec2(abs(fract(q.x/1.52)-.5)*1.52,abs(f-.5)*bh-.17);alb*=1.-.6*smoothstep(.034+fw,.018,length(nd))*smoothstep(.05,.02,fw);
  float fe=step(q.y,FEL);if(fe>.5){float c=vn(q*vec2(.8,3.))*.6+vn(q*vec2(3.,9.))*.4;alb=mix(vec3(.060,.064,.074),vec3(.092,.096,.106),c)*mix(1.,1.5,DAY);alb*=1.+(h1(floor(q*60.))-.5)*.35*fine;gl=.06;}
  else ao*=1.-.45*smoothstep(.14,.0,q.y-FEL);
  n=normalize(n+vec3(0.,gr-.5,0.)*.25);
 }else if(m<2.5){alb=vec3(.54,.55,.575);alb*=.95+.08*vn(q*4.);gl=.03;                                    // painted trim
 }else if(m<3.5){float f=fract(q.y/.27);alb=mix(vec3(.150,.200,.262),vec3(.175,.228,.295),h1(vec2(floor(q.y/.27),floor(q.x/3.1))));alb*=.96+.10*vn(vec2(q.x*2.,q.y*30.));ao*=mix(.42,1.,smoothstep(.0,.22,f));alb*=mix(1.12,.92,f);   // clapboards
  vec2 w=abs(vec2(min(min(abs(q.x+3.55),abs(q.x+1.05)),min(abs(q.x-1.4),abs(q.x-3.75))),q.y-1.62));em+=vec3(1.,.36,.22)*LIT*exp(-dot(w,w)*.9)*mix(.075,.02,DAY);
 }else if(m<4.5){float k=floor(q.x/10.);vec2 u=vec2(q.x-k*10.,q.y),g=abs(fract(u*vec2(2.,2.))-.5);float bar=max(step(.455,g.x),step(.462,g.y));                                          // a window: dark until a client signs
  float lt=smoothstep(k*.13,k*.13+.10,LIT);vec3 rf=mix(vec3(.030,.040,.062),vec3(.34,.40,.50),DAY)*(.6+.9*smoothstep(.2,1.,u.y+.35*u.x))+HZ*.20*smoothstep(.5,1.,u.y);
  float cur=smoothstep(.30,.24,min(u.x,1.-u.x)+.10*u.y);vec3 inside=mix(vec3(1.,.335,.265),vec3(.80,.185,.135),smoothstep(.85,.0,u.y))*(.55+.60*smoothstep(.75,.05,length(u-vec2(.5,.66))))*mix(1.,.55,cur);
  alb=bar>.5?vec3(.54,.55,.575):vec3(.01);em=bar>.5?vec3(0.):mix(rf*.55,inside*mix(1.05,.8,DAY),lt);gl=bar>.5?.02:.35;sp=80.;
 }else if(m<5.5){vec2 b=vec2(q.x/.30,q.y/.115);b.x+=.5*mod(floor(b.y),2.);vec2 f=fract(b);float mo=max(step(f.x,.07),step(f.y,.16)),id=h1(floor(b));alb=mix(mix(vec3(.170,.070,.058),vec3(.250,.112,.088),id),vec3(.21,.19,.19),mo*.7);   // brick
 }else if(m<6.5){alb=vec3(.40,.42,.45);gl=.55;sp=46.;                                                     // the ladder, the gutter
 }else if(m<7.5){float g=vn(vW.xz*3.)*.5+vn(vW.xz*14.)*.5;alb=mix(vec3(.045,.066,.044),vec3(.075,.102,.062),g);
 }else if(m<8.5){alb=vW.x>.8&&vW.x<2.&&vN.z>.5?vec3(.185,.060,.048):vec3(.042,.052,.076);vec2 u=abs(fract(q*vec2(2.,3.))-.5);ao*=1.-.35*step(.36,max(u.x,u.y))*step(max(u.x,u.y),.42);gl=.10;
 }else if(m<9.5){float f=fract(q.x/.62);alb=mix(vec3(.085,.094,.115),vec3(.150,.160,.185),h1(vec2(floor(q.x/.62),5.)));alb*=1.+(h1(floor(q*80.))-.5)*.6*fine;ao*=.45+.55*smoothstep(.0,.16,f);
 }else{alb=vec3(.30,.31,.33);ao*=.5;}
 // snow lies on it, rain wets it
 float wet=max(RAIN,SNOW*.35);if(m<1.5||m>8.5){alb*=1.-.34*wet;gl+=.20*wet;sp=mix(sp,34.,wet);}
 float sn=SNOW*smoothstep(.40,.56,normalize(vN).y*.72+.42*(vn(vec2(vW.x*.9,vW.y*1.5)+7.)*.7+vn(vec2(vW.x*3.1,vW.y*4.6))*.3-.5)+(m<.5?.26*(q.y/EX-.62):0.)+.10*(h1(floor(vW.xy*34.))-.5)*fine);alb=mix(alb,mix(vec3(.62,.70,.80),vec3(.90,.92,.95),DAY),sn*.94);em*=1.-sn*.6;ao=mix(ao,1.,sn*.6);
 // light: the low sun across the roof, the sky above, the glow behind the house, the work lamp by the next shingle
 float far=mix(mix(1.18,.52,smoothstep(-6.5,6.5,vW.x)),1.,DAY*.75);float sd=max(dot(n,KD),0.)*far,sh=sd>0.?shadow(vW,normalize(vN)):0.;
 vec3 c=alb*(KC*sd*sh+mix(GR,SK,.5+.5*n.y)*ao+HZ*max(dot(n,vec3(-.2,.25,-.94)),0.));
 vec3 lv=LP-vW;float ld=length(lv);lv/=ld;float at=1./(1.+ld*ld*.42);at*=smoothstep(9.,2.,ld);
 c+=alb*LC*max(dot(n,lv)*.8+.2,0.)*at*ao;
 vec3 H=normalize(KD+V),H2=normalize(lv+V);c+=gl*(KC*pow(max(dot(n,H),0.),sp)*sh+LC*at*pow(max(dot(n,H2),0.),sp)+SK*.35*pow(1.-max(dot(n,V),0.),4.));
 c+=em;
 c=tone(c);
 if(m>6.5&&m<7.5||m>1.5&&m<5.5&&vW.y<${BASE}+.9||m>7.5&&m<8.5){}
 c=mix(c,BG,smoothstep(${(BASE + 1.5).toFixed(2)},${(BASE + .15).toFixed(2)},vW.y));                       // the foot of the house goes into the page
 c+=(h1(gl_FragCoord.xy*.71)-.5)*.010;O=vec4(c,1.);}`.replace('if(head>.5&&aIlow()){}\n', '').replace(/ if\(m>6\.5&&m<7\.5.*?\{\}\n/, '');
// the drawing on the wood: every shingle still to come, today's in chalk, the next one brightest
const VL = `#version 300 es
${LIB}layout(location=0)in vec3 aP;layout(location=3)in vec4 aI;uniform mat4 VP;out vec2 q;out vec2 u;flat out vec4 vI;
void main(){vec2 r=vec2(mix(aI.x,aI.y,aP.x),(aI.z+aP.y)*${EX});q=r;u=aP.xy;vI=aI;float h=.045;gl_Position=VP*vec4(r.x,r.y*${SA.toFixed(6)}+h*${CA.toFixed(6)},-r.y*${CA.toFixed(6)}+h*${SA.toFixed(6)},1.);}`;
const FL = `#version 300 es
${LIB}in vec2 q,u;flat in vec4 vI;out vec4 O;uniform float N,NG,DAY,CH,RDY,FEL;
void main(){float w=vI.y-vI.x,d=min(min(u.x,1.-u.x)*w,min(u.y,1.-u.y)*${EX}),fw=length(fwidth(q))*.7;if(vI.w<N-.5)discard;
 float today=step(vI.w,NG-.5),nxt=step(abs(vI.w-N),.1),dust=.45+.75*vn(q*vec2(34.,34.));
 vec3 ink=mix(mix(vec3(1.,.93,.92),vec3(1.),DAY),mix(vec3(1.,.60,.50),vec3(1.,.95,.93),DAY),today);
 float a=smoothstep(.014+fw*1.2,.004,d)*mix(.40,.55,DAY);a=mix(a,smoothstep(.030+fw*1.1,.012,d)*clamp(dust,0.,1.)*.95*smoothstep(0.,1.,CH*18.-(vI.w-NG+15.)),today);
 float gs=(.13+.27*h1(vI.wz+3.))*(1.-today)*(1.-.5*u.y);ink=mix(vec3(.035,.045,.075),ink,clamp(a*1.6,0.,1.));a=max(a,gs);a=max(a,nxt*RDY*(.20+smoothstep(.055+fw,.020,d)));
 O=vec4(ink,clamp(a,0.,1.));}`;
// sky, hills, Frederick on the skyline
const VQ = `#version 300 es
layout(location=0)in vec2 a;void main(){gl_Position=vec4(a,.99999,1.);}`;
const FQ = `#version 300 es
${LIB}out vec4 O;uniform vec2 R;uniform vec4 SV;uniform float DAY,HR,RAIN,SNOW,T,SPX,LITS,BIRD,LAND;uniform vec3 BG;                     // SV: horizon x, horizon y, pixels a unit, hero height above the horizon
float spire(vec2 q,float x,float w,float h,float t,float e){q.x-=x;float b=smoothstep(w+e,w-e,abs(q.x))*step(q.y,h*t),c=smoothstep(w*1.35+e,w*1.35-e,abs(q.x))*step(abs(q.y-h*t),.05),k=w*1.12*(1.-(q.y-h*t)/(h*(1.-t)));
 float s=smoothstep(max(k,.012)+e,max(k,.012)-e,abs(q.x))*step(h*t,q.y)*step(q.y,h*1.03);return max(max(b,c),s);}
float win(vec2 q,float x,float y,float w,float h){q-=vec2(x,y);return step(abs(q.x),w)*step(-h,q.y)*step(q.y,h+sqrt(max(w*w-q.x*q.x,0.)));}
void main(){vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y);float g=clamp((SV.y-px.y)/SV.w,0.,1.);vec2 u=vec2(px.x-SV.x,SV.y-px.y)/SV.z;float e=1.1/SV.z;
 float side=clamp(px.x/R.x,0.,1.),lo=smoothstep(.62,1.,HR);                                            // the glow stands on the left, where the sun went
 vec3 nt=mix(vec3(.985,.500,.370),vec3(.72,.300,.250),smoothstep(0.,.12,g));nt=mix(nt,vec3(.330,.170,.215),smoothstep(.08,.26,g));nt=mix(nt,vec3(.100,.108,.175),smoothstep(.20,.48,g));nt=mix(nt,vec3(.020,.032,.060),smoothstep(.42,.95,g));
 nt=mix(nt,nt*vec3(.62,.60,.78),side*.62*smoothstep(.7,.0,g));nt=mix(nt,nt*vec3(.34,.40,.62),lo*.72);
 vec3 dy=mix(vec3(.975,.955,.955),vec3(.775,.850,.945),smoothstep(0.,.40,g));dy=mix(dy,vec3(.560,.700,.890),smoothstep(.35,1.,g));
 float am=smoothstep(.22,.0,HR),pm=smoothstep(.72,1.,HR);dy=mix(dy,dy*vec3(1.02,.93,.92)+vec3(.02,0.,0.),(am+pm)*.8*smoothstep(.7,0.,g));
 float cl=vn(vec2(u.x*.20+T*.004,u.y*1.1))*.55+vn(vec2(u.x*.55-T*.006,u.y*2.7)+9.)*.30+vn(vec2(u.x*1.5,u.y*6.)+3.)*.15;cl=smoothstep(.46,.80,cl)*smoothstep(.03,.16,g)*(1.-smoothstep(.36,.80,g));
 nt=mix(nt,mix(vec3(.80,.36,.30),vec3(.20,.16,.24),smoothstep(.1,.45,g))*(1.-.6*lo),cl*.55);dy=mix(dy,vec3(1.),cl*.85);
 float st=max(RAIN,SNOW*.8);vec3 gn=mix(vec3(.225,.235,.270),vec3(.028,.034,.050),smoothstep(0.,.70,g))+cl*.035,gd=mix(vec3(.840,.858,.885),vec3(.660,.700,.755),smoothstep(0.,.85,g))+cl*.05;
 vec3 c=mix(mix(nt,gn,st*.90),mix(dy,gd,st*.92),DAY);
 {float cs=R.x/max(18.,R.x/54.);vec2 ce=floor(px/cs);vec2 h=vec2(fract(sin(dot(ce,vec2(127.1,311.7)))*43758.5),fract(sin(dot(ce,vec2(269.5,183.3)))*24634.6));float br=fract(sin(dot(ce,vec2(419.2,371.9)))*31415.9);c+=step(.62,br)*smoothstep(.055,.0,length(px/cs-ce-.1-.8*h))*(br-.5)*1.7*lo*(1.-DAY)*(1.-st)*smoothstep(.30,.62,g);}
 // hills in two folds, the town, the trees in front of it
 float h2=.95+.55*vn(vec2(u.x*.16+2.,1.))+.10*vn(vec2(u.x*1.1,3.)),h3=.52+.42*vn(vec2(u.x*.30+12.,1.))+.08*vn(vec2(u.x*2.1,3.));
 vec3 f2=mix(mix(vec3(.340,.150,.160),vec3(.110,.118,.140),max(st,lo)),mix(vec3(.700,.770,.870),vec3(.73,.76,.81),st),DAY),f3=mix(mix(vec3(.165,.090,.115),vec3(.066,.074,.094),max(st,lo)),mix(vec3(.560,.645,.740),vec3(.63,.67,.73),st),DAY);
 c=mix(c,f2,smoothstep(e,-e,u.y-h2));c=mix(c,f3,smoothstep(e,-e,u.y-h3));
 vec2 q=u;q.x-=SPX;vec3 tw=mix(vec3(.052,.040,.056),vec3(.395,.455,.545),DAY);
 float s=max(max(spire(q,-2.15,.20,2.75,.50,e),spire(q,-.95,.27,3.75,.46,e)),max(max(spire(q,.35,.19,2.60,.52,e),spire(q,1.42,.28,4.05,.45,e)),spire(q,2.55,.18,2.35,.55,e)));
 float ro=0.;for(int k=0;k<7;k++){float f=float(k),x=-3.6+f*1.18+.3*h1(vec2(f,2.)),w=.42+.25*h1(vec2(f,8.)),h=.72+.30*h1(vec2(f,5.));vec2 d=q-vec2(x,0.);ro=max(ro,smoothstep(e,-e,max(abs(d.x)-w,d.y-h-max(0.,.34*(1.-abs(d.x)/w)))));}
 c=mix(c,tw,max(s,ro));
 float wn=max(max(win(q,-2.15,.98,.05,.10),win(q,-.95,1.30,.07,.14)),max(max(win(q,.35,.98,.05,.10),win(q,1.42,1.38,.07,.15)),win(q,2.55,.94,.045,.09)));
 for(int k=0;k<7;k++){float f=float(k);wn=max(wn,win(q,-3.6+f*1.18+.3*h1(vec2(f,2.))-.12,.62,.035,.05)*step(.3,h1(vec2(f,31.))));}
 c=mix(c,mix(vec3(1.,.60,.48),vec3(.27,.33,.42),DAY),wn*mix(.72,1.,LITS));c+=vec3(.9,.42,.32)*LITS*(1.-DAY)*.30*exp(-dot(q-vec2(.2,1.6),q-vec2(.2,1.6))*.12);
 float tr=.30+.34*vn(vec2(u.x*1.5,7.))+.22*vn(vec2(u.x*4.4,2.))+.07*vn(vec2(u.x*13.,4.));c=mix(c,mix(vec3(.026,.028,.040),mix(vec3(.260,.345,.350),vec3(.33,.38,.40),st),DAY),smoothstep(e,-e,u.y-tr));
 if(BIRD>0.&&BIRD<1.)for(int k=0;k<9;k++){float f=float(k),r1=h1(vec2(f,1.)),r2=h1(vec2(f,2.));vec2 b=vec2(SPX-1.+BIRD*(9.+3.*r1)-r2*2.2,2.6+BIRD*(2.6+1.6*r2)+r1*1.3),d=(u-b)/(.13+.05*r1);float fl=.35+.55*sin(BIRD*46.+f*2.);
  float wg=smoothstep(.16,.05,abs(d.y-abs(d.x)*fl+.2*d.x*d.x))*step(abs(d.x),1.);c=mix(c,mix(vec3(.03,.03,.045),vec3(.24,.29,.37),DAY),wg*smoothstep(0.,.08,BIRD)*smoothstep(1.,.8,BIRD));}
 {float fy=-u.y,fl=vn(vec2(u.x*.13+3.,fy*2.6/(1.+fy*.22)))*.6+vn(vec2(u.x*.45,fy*8./(1.+fy*.30)))*.4;vec3 fc=mix(mix(vec3(.040,.042,.058),vec3(.016,.017,.024),clamp(fy/5.,0.,1.)),mix(vec3(.520,.610,.560),vec3(.74,.79,.77),clamp(fy/4.,0.,1.)),DAY)*(.80+.40*fl);c=mix(c,fc,smoothstep(0.,.5,fy-.12*fl)*step(5.,LAND));}
 c=mix(c,BG,smoothstep(0.,-LAND,u.y));c+=(h1(px*.7)-.5)*.010;O=vec4(c,1.);}`;
// dust and chalk: points that fly up and fall
const VP_ = `#version 300 es
${LIB}layout(location=5)in vec4 aS;uniform mat4 VP;uniform vec4 AT;uniform float AGE,PX,FOR,WIDE;out float a;out float k;
void main(){float t=AGE*(.75+.5*aS.w);vec3 r=vec3(AT.x+(aS.x-.5)*AT.w,AT.y+(aS.y-.5)*mix(.10,.62,FOR)-.02,AT.z);vec2 dir=vec2(aS.x-.5,aS.y-.5);
 r.xy+=dir*vec2(1.5,1.7)*(1.-exp(-t*5.))*mix(.9,.3,WIDE);r.y-=.55*t*t;r.z+=(.35+1.15*aS.z)*t*(1.-t*.62);
 gl_Position=VP*vec4(r.x,r.y*${SA.toFixed(6)}+r.z*${CA.toFixed(6)},-r.y*${CA.toFixed(6)}+r.z*${SA.toFixed(6)},1.);gl_PointSize=PX*(.05+.09*aS.w)*(1.+1.6*t);a=smoothstep(1.,.15,t)*step(0.,t);k=aS.z;}`;
const FP = `#version 300 es
precision mediump float;in float a;in float k;out vec4 O;uniform vec3 C;void main(){float d=length(gl_PointCoord-.5);O=vec4(C*(.8+.4*k),a*smoothstep(.5,.08,d)*.62);}`;
// rain or snow in front of it all
const FW = `#version 300 es
${LIB}out vec4 O;uniform vec2 R;uniform float T,DAY,RAIN,SNOW,U,BOT;
float fall(vec2 u,float sp,float ln,float th,float seed){u.x+=u.y*.10;vec2 g=vec2(u.x,u.y*ln-T*sp),i=floor(g);g.y+=h1(vec2(i.x,seed))*7.;i=floor(g);vec2 f=fract(g);float a=h1(i+seed);return step(.80,a)*smoothstep(th,0.,abs(f.x-.2-.6*h1(i.yx+seed)))*smoothstep(0.,.25,f.y)*smoothstep(1.,.45,f.y);}
float flake(vec2 u,float sp,float seed){u.y-=T*sp;u.x+=.35*sin(u.y*.8+seed);vec2 i=floor(u),f=fract(u)-.5-.6*(vec2(h1(i+seed),h1(i.yx+seed*2.))-.5);return step(.62,h1(i+seed*3.))*smoothstep(.115,.03,length(f));}
void main(){vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y),w=px/U;float fd=smoothstep(BOT,BOT-90.*U,px.y),r=(fall(w/13.,9.,.09,.075,3.)+.6*fall(w/8.,13.,.07,.09,11.))*RAIN,s=clamp(flake(w/24.,1.5,2.)+.7*flake(w/15.,1.9,5.)+.45*flake(w/10.,2.2,9.),0.,1.)*SNOW;
 float sa=s*fd*mix(.62,.95,DAY),ra=r*fd*.24;O=sa>ra?vec4(mix(vec3(.84,.88,.95),vec3(1.),DAY),sa):vec4(mix(vec3(.80,.86,.95),vec3(.30,.36,.45),DAY),ra);}`;

// ---------------------------------------------------------------------------------------------- small mathematics
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
const look = (eye, at, up = [0, 1, 0]) => { const z = unit(sub(eye, at)), x = unit(cross(up, z)), y = cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]); };
const rot = (ax, t) => { const [x, y, z] = ax, c = Math.cos(t), s = Math.sin(t), k = 1 - c; return new Float32Array([c + x * x * k, y * x * k + z * s, z * x * k - y * s, 0, x * y * k - z * s, c + y * y * k, z * y * k + x * s, 0, x * z * k + y * s, y * z * k - x * s, c + z * z * k, 0, 0, 0, 0, 1]); };
const move = (v) => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, v[0], v[1], v[2], 1]);
const mix = (a, b, t) => a + (b - a) * t, mix3 = (a, b, t) => a.map((x, i) => mix(x, b[i], t)), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = (k) => k * k * (3 - 2 * k), out = (k) => 1 - Math.pow(1 - k, 3);

// ---------------------------------------------------------------------------------------------- the house, once
function house() {
  const P = [], quad = (a, b, c, d, m, ua = [0, 0], ub = [1, 0], uc = [1, 1], ud = [0, 1]) => { const n = unit(cross(sub(b, a), sub(d, a))); for (const [p, u] of [[a, ua], [b, ub], [c, uc], [a, ua], [c, uc], [d, ud]]) P.push(...p, ...n, u[0], u[1], m); };
  const box = (o, x, y, z, m) => { const p = (i, j, k) => [0, 1, 2].map((q) => o[q] + x[q] * i + y[q] * j + z[q] * k), lx = Math.hypot(...x), ly = Math.hypot(...y), lz = Math.hypot(...z), uv = (a, b) => [[0, 0], [a, 0], [a, b], [0, b]];
    quad(p(0, 0, 1), p(1, 0, 1), p(1, 1, 1), p(0, 1, 1), m, ...uv(lx, ly)); quad(p(1, 0, 0), p(0, 0, 0), p(0, 1, 0), p(1, 1, 0), m, ...uv(lx, ly)); quad(p(1, 0, 1), p(1, 0, 0), p(1, 1, 0), p(1, 1, 1), m, ...uv(lz, ly)); quad(p(0, 0, 0), p(0, 0, 1), p(0, 1, 1), p(0, 1, 0), m, ...uv(lz, ly)); quad(p(0, 1, 1), p(1, 1, 1), p(1, 1, 0), p(0, 1, 0), m, ...uv(lx, lz)); quad(p(0, 0, 0), p(1, 0, 0), p(1, 0, 1), p(0, 0, 1), m, ...uv(lx, lz)); };
  const H = W / 2, E = H + .10, back = (u, v, h) => { const p = on(u, v, h); return [p[0], p[1], 2 * RZ - p[2]]; };
  // the slope he works on: bare boards; the far slope; the trim on both gables
  quad(on(-E, -.02, 0), on(E, -.02, 0), on(E, L, 0), on(-E, L, 0), 1, [-E, 0], [E, 0], [E, L], [-E, L]);
  quad(back(E, 0, 0), back(-E, 0, 0), back(-E, L, 0), back(E, L, 0), 9, [-E, 0], [E, 0], [E, L], [-E, L]);
  for (const s of [-1, 1]) for (const f of [on, back]) { const a = f(s > 0 ? E : -E - .13, -.06, -.40), x = [.13, 0, 0], y = sub(f(0, L + .10, 0), f(0, 0, 0)), z = sub(f(0, 0, .44), f(0, 0, 0)); if (f === on) box(a, x, y, z, 2); else box(f(s > 0 ? E : -E - .13, L + .04, -.40), x, sub(f(0, 0, 0), f(0, L + .10, 0)), z, 2); }
  quad(on(-E, 0, -.05), on(-E, -.02, -.34), on(E, -.02, -.34), on(E, 0, -.05), 2);
  // the gutter: a lip, its floor, its dark inside
  const gy = -.02, gz = .06; box([-E - .1, gy - .30, gz], [2 * E + .2, 0, 0], [0, .30, 0], [0, 0, .05], 2); box([-E - .1, gy - .34, gz], [2 * E + .2, 0, 0], [0, .05, 0], [0, 0, .34], 2); box([-E - .1, gy - .30, gz + .30], [2 * E + .2, 0, 0], [0, .32, 0], [0, 0, .05], 2);
  box([-E - .05, -.50, -.62], [2 * E + .1, 0, 0], [0, .06, 0], [0, 0, .66], 10);
  // walls, windows, door
  const wx = H - .42, wz = -.60, bz = 2 * RZ + .60;
  quad([-wx, BASE, wz], [wx, BASE, wz], [wx, -.44, wz], [-wx, -.44, wz], 3, [-wx, 0], [wx, 0], [wx, -.44 - BASE], [-wx, -.44 - BASE]);
  for (const s of [1, -1]) { const x = s * wx, top = RY - .42, y1 = -.30, q = (a, b, c, d) => (s > 0 ? quad(a, b, c, d, 3, ...[a, b, c, d].map((p) => [-p[2], p[1] - BASE])) : quad(b, a, d, c, 3, ...[b, a, d, c].map((p) => [p[2], p[1] - BASE])));
    q([x, BASE, wz], [x, BASE, bz], [x, y1, bz], [x, y1, wz]); q([x, y1, wz], [x, y1, bz], [x, top, RZ - .02], [x, top, RZ + .02]); }
  const pane = (x, y, w, h, k) => { box([x - w / 2 - .11, y - .11, wz], [w + .22, 0, 0], [0, h + .22, 0], [0, 0, .07], 2); quad([x - w / 2, y, wz + .075], [x + w / 2, y, wz + .075], [x + w / 2, y + h, wz + .075], [x - w / 2, y + h, wz + .075], 4, [k * 10 + .001, 0], [k * 10 + .999, 0], [k * 10 + .999, 1], [k * 10 + .001, 1]);
    for (const s of [-1, 1]) box([x + s * (w / 2 + .32) - .19, y - .04, wz], [.38, 0, 0], [0, h + .08, 0], [0, 0, .05], 8); };
  pane(-3.55, -2.12, 1.10, 1.46, 0); pane(-1.05, -2.12, 1.10, 1.46, 1); pane(3.75, -2.12, 1.10, 1.46, 3);
  box([.72, BASE, wz], [1.36, 0, 0], [0, 2.62, 0], [0, 0, .08], 2); box([.86, BASE, wz], [1.08, 0, 0], [0, 2.16, 0], [0, 0, .11], 8); quad([.86, BASE + 2.22, wz + .115], [1.94, BASE + 2.22, wz + .115], [1.94, BASE + 2.52, wz + .115], [.86, BASE + 2.52, wz + .115], 4, [20.001, .3], [20.999, .3], [20.999, .45], [20.001, .45]);
  for (const s of [1, -1]) { const gx = s * wx, X = s * .075, cz = RZ, g = (y, w, h, k) => { const a = [gx + X, y, cz + s * w / 2], b = [gx + X, y, cz - s * w / 2]; box([gx - (s > 0 ? 0 : .06), y - .12, cz - w / 2 - .12], [.06, 0, 0], [0, h + .24, 0], [0, 0, w + .24], 2); quad(a, b, [b[0], y + h, b[2]], [a[0], y + h, a[2]], 4, [k * 10 + .001, 0], [k * 10 + .999, 0], [k * 10 + .999, 1], [k * 10 + .001, 1]); }; g(2.55, 1.15, 1.70, 4); g(-2.0, 1.15, 1.5, 5); }
  // the chimney behind the ridge, the ladder at the eave
  box([2.30, RY - 2, RZ - 1.35], [1.25, 0, 0], [0, 3.55, 0], [0, 0, 1.05], 5); box([2.20, RY + 1.50, RZ - 1.45], [1.45, 0, 0], [0, .17, 0], [0, 0, 1.25], 10); box([2.62, RY + 1.62, RZ - 1.05], [.55, 0, 0], [0, .42, 0], [0, 0, .5], 5);
  const lx = -2.32, l0 = [lx, BASE, 2.35], l1 = [lx, .62, .30], d = sub(l1, l0), nn = unit(cross([1, 0, 0], d)); for (const s of [-.34, .28]) box([l0[0] + s, l0[1], l0[2]], [.06, 0, 0], d, nn.map((x) => x * .10), 6); for (let i = 1; i < 12; i++) { const k = i / 12; box([lx - .30, l0[1] + d[1] * k, l0[2] + d[2] * k + .02], [.60, 0, 0], [0, .05, 0], [0, 0, .05], 6); }
  const n = P.length / 9; box([-H - .16, RY - .10, RZ - .30], [2 * H + .32, 0, 0], [0, .20, 0], [0, 0, .60], 9); const cap = P.length / 9 - n;                        // the ridge caps come last: only a finished roof has them
  return { data: new Float32Array(P), n, cap };
}
/** the 210 shingles: where each starts and ends, its course, its number, its luck */
function pieces() {
  const I = new Float32Array(FULL * 6);
  for (let r = 0; r < COURSES; r++) { const cut = (i) => (i <= 0 ? 0 : i >= COURSE ? W : i * PW + ((r % 2 ? .26 : -.24) + (rnd(i, r) - .5) * .22) * PW) - W / 2; for (let i = 0; i < COURSE; i++) { const k = (r * COURSE + i) * 6; I[k] = cut(i); I[k + 1] = cut(i + 1); I[k + 2] = r; I[k + 3] = r * COURSE + i; I[k + 4] = rnd(i + 3.3, r + 7.7); } }
  return I;
}
const SLAB = (() => { const P = [], f = (a, b, c, d, n) => { for (const p of [a, b, c, a, c, d]) P.push(...p, ...n, 0, 0, 0); }; f([0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1], [0, 0, 1]); f([0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1], [0, -1, 0]); f([1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1], [1, 0, 0]); f([0, 1, 0], [0, 0, 0], [0, 0, 1], [0, 1, 1], [-1, 0, 0]); f([1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, -1]); return new Float32Array(P); })();

/** cv: the canvas; box: the element the house stands in. -> {set, to, lay, finish, nudge, lean, size, get, alive} or null */
export function mount(cv, box, o = {}) {
  const calm = !!o.calm, held = o.held || (() => document.hidden);
  let gl = null; try { gl = cv.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!o.keep }); } catch (_) { /* no WebGL2 */ }
  if (!gl) return null;
  const make = (vs, fs) => { const pr = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const q = gl.createShader(k); gl.shaderSource(q, s); gl.compileShader(q); gl.attachShader(pr, q); if (o.log && !gl.getShaderParameter(q, gl.COMPILE_STATUS)) o.log(gl.getShaderInfoLog(q)); } gl.linkProgram(pr); return pr; };
  const G = { main: make(VS, FS), deep: make(VD, FD), line: make(VL, FL), sky: make(VQ, FQ), dust: make(VP_, FP) }; let wx = null;
  const U = new Map(); for (const p of Object.values(G)) { if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return null; }
  const names = (p) => { const m = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i); m[a.name] = [gl.getUniformLocation(p, a.name), a.type]; } U.set(p, m); }; Object.values(G).forEach(names);
  const use = (p, v) => { gl.useProgram(p); const m = U.get(p); for (const k in v) { const q = m[k]; if (!q) continue; const x = v[k]; if (q[1] === gl.FLOAT_MAT4) gl.uniformMatrix4fv(q[0], false, x); else if (q[1] === gl.FLOAT_VEC3) gl.uniform3fv(q[0], x); else if (q[1] === gl.FLOAT_VEC2) gl.uniform2fv(q[0], x); else if (q[1] === gl.FLOAT_VEC4) gl.uniform4fv(q[0], x); else if (q[1] === gl.FLOAT) gl.uniform1f(q[0], x); else gl.uniform1i(q[0], x); } };
  // buffers
  const buf = (d, how = gl.STATIC_DRAW) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, how); return b; };
  const hs = house(), I = pieces(), B = { house: buf(hs.data), slab: buf(SLAB), inst: buf(I, gl.DYNAMIC_DRAW), full: buf(new Float32Array([-1, -1, 3, -1, -1, 3])), cell: buf(new Float32Array([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0])), seed: buf(new Float32Array(Array.from({ length: 200 * 4 }, (_, i) => rnd(i, 9.1)))) };
  const att = (b, i, n, st, of, div = 0) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, st, of); gl.vertexAttribDivisor(i, div); };
  const vao = (f) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); f(); gl.bindVertexArray(null); return v; };
  const mesh = (b) => { att(b, 0, 3, 36, 0); att(b, 1, 3, 36, 12); att(b, 2, 3, 36, 24); }, inst = (k = 0) => { att(B.inst, 3, 4, 24, k * 24, 1); att(B.inst, 4, 2, 24, k * 24 + 16, 1); };
  const VA = { house: vao(() => { mesh(B.house); }), slab: vao(() => { mesh(B.slab); inst(); }), one: vao(() => { mesh(B.slab); inst(); }), line: vao(() => { att(B.cell, 0, 3, 12, 0); inst(); }), full: vao(() => att(B.full, 0, 2, 0, 0)), dust: vao(() => att(B.seed, 5, 4, 0, 0)) };
  // the shadow
  const SZ = 2048, sm = gl.createTexture(), fb = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, sm); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SZ, SZ);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, sm, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null);

  // value now, value wanted, speed (how much of the gap closes in a second; 99 = at once)
  const V = { n: [0, 0, 99], n0: [0, 0, 99], goal: [COURSE, COURSE, 99], chalk: [1, 1, 3], day: [0, 0, 99], hour: [.3, .3, 2], snow: [0, 0, 1.5], rain: [0, 0, 1.5], zoom: [0, 0, 7], yaw: [0, 0, 5], tip: [0, 0, 5], ready: [1, 1, 6], lit: [0, 0, 1.1], town: [0, 0, 1.4], felt: [EX * 2, EX * 2, 4], glow: [1, 1, 5], sx: [0, 0, 8], sy: [0, 0, 8] };
  const F = { fly: 0, hit: 9, wide: 0, swr: -9, swx: 0, swi: 0, all: -9, bird: 0, set: 1e6, shake: 0, at: [0, 0, 0, 1], nail: 0 };       // what only the moment moves
  let dpr = clamp(window.devicePixelRatio || 1, 1.5, o.dpr || 2.5), cw = 0, ch = 0, bx = null, raf = 0, last = 0, t = o.t || 40, seen = true, slow = 0, dead = false, shown = false, job = null, pan = 0, sc = 0, cam = { yaw: .40, el: .20, dist: 23, tx: 0, ty: .46 };
  const slot = (i) => { const k = clamp(Math.floor(i), 0, FULL - 1) * 6; return { u: (I[k] + I[k + 1]) / 2, w: I[k + 1] - I[k], r: I[k + 2], v: (I[k + 2] + .5) * EX }; };
  const felt = (n) => (n >= FULL ? L + 1 : Math.min(L + 1, (Math.floor(n / COURSE) + 2) * EX + .30));
  function size() {
    const a = cv.getBoundingClientRect(), b = box.getBoundingClientRect(); if (!a.width) return; cw = a.width; ch = a.height; bx = { x: b.left - a.left, y: b.top - a.top, w: b.width, h: b.height };
    cam = bx.w > cw * .8 ? { yaw: .34, el: .16, dist: 24, ax: .5, top: .24, sp: .40, land: 3.6 } : { yaw: .44, el: -.055, dist: 23, ax: .5, top: .16, sp: .425, land: 9 }; if (o.cam) Object.assign(cam, o.cam);
    const k = Math.min(dpr, 2800 / cw), w = Math.round(cw * k), h = Math.round(ch * k); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } draw();
  }
  /** the camera: it stands to the right, a little above the ridge; the house is fitted into the box, whatever its shape */
  function camera() {
    const z = V.zoom[0], yaw = cam.yaw + V.yaw[0], el = cam.el + V.tip[0], D = cam.dist * (1 - .10 * z), aim = [0, RY * .46, RZ * .5], eye = [aim[0] + D * Math.sin(yaw), aim[1] + D * Math.sin(el), aim[2] + D * Math.cos(yaw)], Vw = look(eye, [aim[0], eye[1], aim[2]]);
    const see = (p) => { const q = [0, 1, 2].map((r) => Vw[r] * p[0] + Vw[4 + r] * p[1] + Vw[8 + r] * p[2] + Vw[12 + r]); return [q[0] / -q[2], q[1] / -q[2]]; };
    const E = W / 2 + .3, pts = [on(-E, -.1, 0), on(E, -.1, 0), on(E, L + .3, 0), on(-E, L + .3, 0), [E - .3, -2.35, -.6], [-E, -2.35, -.6]].map(see), xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const top = bx.h * cam.top, room = bx.h - top; let k = Math.min(bx.w / (x1 - x0), room / (y1 - y0)), ox = bx.x + bx.w * cam.ax - k * (x0 + x1) / 2, oy = bx.y + bx.h + k * y0;
    const s = slot(V.sx[0]), p = see(on(V.sx[0], V.sy[0], 0)), k2 = k * (1 + .30 * z), px = ox + k * p[0], py = oy - k * p[1]; ox = mix(px, bx.x + bx.w * .5, .40 * z) - k2 * p[0]; oy = mix(py, bx.y + bx.h * .62, .40 * z) + k2 * p[1]; k = k2; oy += F.shake;
    const n = 4, f = 90, P = new Float32Array([2 * k / cw, 0, 0, 0, 0, 2 * k / ch, 0, 0, 1 - 2 * ox / cw, -(1 - 2 * oy / ch), -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0]);
    return { VP: mul(P, Vw), eye, k, ox, oy, el, yaw, unit: k / D, s };
  }
  const flying = (n) => { const s = slot(n), c = on(s.u, s.v, 0), l = 1 - F.fly, up = F.fly < 0 ? 0 : 0; return { s, c, l, up }; };
  function draw() {
    if (dead || !cw) return; const v = (k) => V[k][0], c = camera(), q = cv.width / cw, n = Math.min(FULL, Math.floor(v('n') + 1e-3)), day = v('day'), hr = v('hour'), st = Math.max(v('rain'), v('snow') * .8), done = n >= FULL && F.set > FULL;
    // the light: by day the sun crosses, in the evening it stands low on the left and rakes the slope
    const az = mix(-1.05, .95, hr), high = .55 + .55 * Math.sin(Math.PI * clamp(hr, .08, .92)), KD = unit(mix3([-1, .50, .62], [Math.sin(az), high, Math.cos(az) * .75], day)), late = clamp((hr - .62) / .38);
    const KC = mix3(mix3([1.62, .80, .60], [.24, .32, .52], late * .72), [1.42, 1.33, 1.26], day).map((x) => x * mix(1, day > .5 ? .34 : .22, st)), SK = mix3(mix3([.150, .200, .345], [.085, .130, .255], late * .7), [.40, .48, .62], day).map((x) => x * mix(1, 1.12, st)), GR = mix3([.075, .055, .070], [.24, .23, .22], day), HZ = mix3([.60, .22, .16], [.12, .13, .15], day).map((x) => x * (1 - .7 * Math.max(st, late * (1 - day))));
    const s = slot(Math.min(n, FULL - 1)), LP = on(s.u - .5, s.v + .25, 1.55), g = v('glow') * (done ? 0 : 1) * (1 + 1.6 * Math.max(0, 1 - F.hit * 3)), LC = mix3([2.3, .92, .66], [.16, .10, .08], day).map((x) => x * g), BG = day > .5 ? [1, 1, 1] : [0, 0, 0];
    const ctr = on(0, L * .48, 0), Lv = look(ctr.map((x, i) => x + KD[i] * 24), ctr, [0, 1, .01]), hw = 9.6, LV = mul(new Float32Array([1 / hw, 0, 0, 0, 0, 1 / hw, 0, 0, 0, 0, -1 / 24, 0, 0, 0, -1, 1]), Lv);
    // the shingle in his hand
    const lift = F.fly, hand = n < FULL && F.set > FULL && v('ready') > .01, h0 = on(s.u, s.v, 0), sp = (1 - v('ready')); let FM = null;
    if (hand) { const a = o.pose || F.pose || HOLD, w = mix3([a[0], a[1], a[2]], [3, -1.6, 7], ease(sp)), up = on(w[0], w[1], 0), e = unit(sub(c.eye, h0)), wo = up.map((x, i) => x + e[i] * w[2]); FM = mul(mul(move([h0[0] + wo[0], h0[1] + wo[1], h0[2] + wo[2]]), mul(mul(rot([1, 0, 0], a[3] + sp * .9), rot([0, SA, -CA], a[4] + sp * 1.4)), rot([0, CA, SA], a[5]))), move(h0.map((x) => -x))); gl.bindVertexArray(VA.one); inst(n); gl.bindVertexArray(null); }
    const FEL = v('felt'), set = F.set, count = Math.min(FULL, set < FULL ? Math.ceil(set + 26) : n), base = { FM: FM || move([0, 0, 0]), SET: set, LVP: LV, VP: c.VP };
    const shapes = (p) => { use(p, { ...base, FLY: 0 }); gl.bindVertexArray(VA.house); gl.vertexAttrib4f(3, 0, 0, 0, 0); gl.vertexAttrib2f(4, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, hs.n + (done ? hs.cap : 0)); if (count > 0) { gl.bindVertexArray(VA.slab); gl.drawArraysInstanced(gl.TRIANGLES, 0, 30, count); } if (FM) { use(p, { FLY: 1 }); gl.bindVertexArray(VA.one); gl.drawArraysInstanced(gl.TRIANGLES, 0, 30, 1); } };
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.depthMask(true);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, SZ, SZ); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.2, 2); shapes(G.deep); gl.disable(gl.POLYGON_OFFSET_FILL); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, cv.width, cv.height); gl.clear(gl.DEPTH_BUFFER_BIT); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, sm);
    use(G.main, { SM: 0, EYE: c.eye, KD, KC, SK, GR, HZ, LP, LC, BG, N: n, N0: Math.min(v('n0'), n), DAY: day, RAIN: v('rain'), SNOW: v('snow'), LIT: v('lit'), SWR: F.swr, SWX: F.swx, SWI: F.swi, ALL: F.all, HIT: F.hit, FEL }); shapes(G.main);
    // the sky behind it: the horizon is where this camera has it
    const hx = c.ox + c.k * Math.tan(c.yaw - cam.yaw) * .9, hy = c.oy, un = clamp(bx.h * .056, 16, 40);
    use(G.sky, { R: [cv.width, cv.height], SV: [hx * q, (hy + un * .9) * q, un * q, Math.max(80, hy) * q], DAY: day, HR: hr, RAIN: v('rain'), SNOW: v('snow'), T: t % 600, SPX: (cw * cam.sp - hx) / un, LITS: v('town'), BIRD: F.bird, LAND: cam.land, BG }); gl.bindVertexArray(VA.full); gl.depthFunc(gl.LEQUAL); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    if (n < FULL && set > FULL) { use(G.line, { VP: c.VP, N: n, NG: Math.min(FULL, Math.max(v('n0') + v('goal'), n + 1)), DAY: day, CH: v('chalk'), RDY: v('ready'), FEL }); gl.bindVertexArray(VA.line); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, FULL); }
    if (F.hit < 1.1) { use(G.dust, { VP: c.VP, AT: F.at, AGE: F.hit, PX: c.unit * q, FOR: F.wide ? 1 : 0, WIDE: F.wide, C: mix3([1, .80, .77], F.wide ? [1, .97, .96] : [.62, .52, .48], day) }); gl.bindVertexArray(VA.dust); gl.drawArrays(gl.POINTS, 0, F.wide ? 200 : 54); }
    if (v('rain') + v('snow') > .01) { if (!wx) { wx = make(VQ, FW); names(wx); } gl.disable(gl.DEPTH_TEST); use(wx, { R: [cv.width, cv.height], T: t % 600, DAY: day, RAIN: v('rain'), SNOW: v('snow'), U: q, BOT: cv.height }); gl.bindVertexArray(VA.full); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.bindVertexArray(null); gl.depthMask(true); if (!shown) { shown = true; cv.classList.add('on'); }
  }
  const falling = () => !calm && V.snow[0] + V.rain[0] + V.snow[1] + V.rain[1] > .02;
  function step(now) {
    raf = 0; if (held() || !seen) { last = 0; return; }
    const gap = last ? now - last : 16, dt = Math.min(.05, gap / 1000); let moving = false;
    if (job) { if (job.at == null) job.at = now; if (job.run(now - job.at)) moving = true; else { const d = job.done; job = null; d(); moving = true; } }
    for (const x of Object.values(V)) { const d = x[1] - x[0]; if (!d) continue; if (calm || x[2] >= 99 || Math.abs(d) < .0006) x[0] = x[1]; else { x[0] += d * (1 - Math.exp(-dt * x[2])); moving = true; } }
    if (!moving && gap < 30) { raf = requestAnimationFrame(step); return; }          // only the weather moves: 30 a second is plenty
    last = now; t += dt; draw();
    if (gap > 45 && gap < 500) { if (++slow > 14 && dpr > .9) { dpr *= .78; slow = 0; size(); } } else slow = Math.max(0, slow - 1);   // too much for this phone: fewer pixels, same picture
    if (moving || falling()) raf = requestAnimationFrame(step); else last = 0;
  }
  const go = () => { if (!raf && !dead) raf = requestAnimationFrame(step); };
  const rest = () => { Object.assign(F, { fly: 0, hit: 9, wide: 0, swr: -9, swi: 0, all: -9, bird: 0, set: 1e6, shake: 0, pose: null }); V.zoom[1] = 0; V.ready[0] = V.ready[1] = 1; };
  const put = (n) => { V.n[0] = V.n[1] = n; V.felt[1] = felt(n); const s = slot(n); V.sx[1] = s.u; V.sy[1] = s.v; if (n >= FULL && F.home) V.lit[1] = V.town[1] = 1; else { V.lit[0] = V.lit[1] = 0; V.town[0] = V.town[1] = 0; } };
  const HOLD = [.34, .04, 1.0, .30, -.20, .10], now_ = (...k) => { for (const x of k) V[x][0] = V[x][1]; };
  cv.addEventListener('webglcontextlost', (e) => { if (dead) return; e.preventDefault(); dead = true; cv.classList.remove('on'); if (o.lost) o.lost(); });      // a phone may take the drawing away in the background: the still stands in
  cv.addEventListener('webglcontextrestored', () => { if (o.back) { const f = o.back; o.back = null; f(); } });
  try { const ob = new ResizeObserver(size); ob.observe(cv); ob.observe(box); } catch (_) { addEventListener('resize', size); }
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) go(); }).observe(cv); } catch (_) { /* it simply keeps drawing */ }
  document.addEventListener('visibilitychange', go);
  const pour = (x, how) => { for (const k in x) if (V[k] && Number.isFinite(x[k])) { V[k][1] = x[k]; if (how) V[k][0] = x[k]; } if (x.kinds) { for (let i = 0; i < FULL; i++) I[i * 6 + 5] = x.kinds[i] ? 1 : 0; gl.bindBuffer(gl.ARRAY_BUFFER, B.inst); gl.bufferSubData(gl.ARRAY_BUFFER, 0, I); } if ('home' in x) F.home = !!x.home; if ('n' in x) { job = null; rest(); put(x.n); if (how) now_('felt', 'sx', 'sy', 'lit', 'town', 'zoom'); } };
  return { size, draw, go, F, V,
    /** set({rain: 1}) glides there; to({...}) is there at once */
    set(x) { pour(x); go(); },
    to(x) { pour(x, true); if (cw) draw(); go(); },
    /** he turned to another roofer, or scrolls: the camera leans a little */
    nudge(d) { if (calm || dead) return; V.yaw[0] += d * .035; go(); },
    lean(k, x = 0) { if (calm || dead) return; V.yaw[1] = -.20 * k + .05 * x; V.tip[1] = .12 * k; go(); },
    /** one more shingle: it lifts, it drops with its weight, two nails, dust, light along the course. n = how many lie there then.
        big = this one closes the day; mark = 50, 100 or 150 lie there. knock() is called when it lands. Under 1.2 seconds */
    lay(n, knock = () => {}, { big = false, mark = 0 } = {}) {
      if (calm || dead) { rest(); put(n); go(); knock(); return; }
      rest(); put(Math.max(0, n - 1)); const s = slot(n - 1), H = HOLD; V.sx[0] = V.sx[1] = s.u; V.sy[0] = V.sy[1] = s.v; V.zoom[1] = 1; let landed = false, n1 = false, n2 = false; const end = mark ? 1900 : big ? 1500 : 1150;
      job = { run(ms) {
        if (!landed) { const a = clamp(ms / 170), b = clamp((ms - 170) / 190), up = Math.sin(a * Math.PI / 2) * 1.3, h = mix(H[2] + up, 0, b * b * b); F.pose = [mix(H[0] + .30 * a, 0, b), mix(H[1] - .30 * a, 0, b), Math.max(0, h), mix(H[3] + .55 * a, 0, ease(b)), mix(H[4] - .45 * a, 0, ease(b)), mix(H[5] + .3 * a, 0, ease(b))]; V.ready[0] = V.ready[1] = 1;
          if (b >= 1) { landed = true; V.n[0] = V.n[1] = n; F.pose = null; V.ready[0] = 0; V.ready[1] = 0; F.hit = 0; F.at = big ? [0, s.v, .10, W] : [s.u, s.v - EX * .45, .12, s.w * 1.25]; F.wide = big ? 1 : 0; F.t0 = ms; F.swr = s.r; F.swx = s.u; V.felt[1] = felt(n); knock(); } return true; }
        const q = ms - F.t0, k = clamp(q / (end - F.t0)); F.hit = q / 1000 * .95; F.shake = Math.exp(-q / 55) * 3.2 * Math.cos(q / 13);
        if (!n1 && q > 110) { n1 = true; F.shake = 1; knock(1); } if (!n2 && q > 210) { n2 = true; knock(2); }
        F.swi = Math.sin(clamp((q - 180) / 520) * Math.PI) * (big ? 1.5 : 1); F.swx = mix(-W / 2 - 1, big ? W / 2 + 1 : s.u + s.w, out(clamp((q - 180) / 520)));
        if (q > 330) V.zoom[1] = 0; if (q > 380 && n < FULL) { V.ready[1] = 1; const z = slot(n); V.sx[1] = z.u; V.sy[1] = z.v; }
        if (mark) { F.all = mix(-2, COURSES + 2, clamp((q - 260) / 1000)); F.bird = clamp((q - 200) / 1500); if (q > 300) V.town[1] = 1; }
        return k < 1; },
      done() { const h = F.hit; rest(); F.hit = h; put(n); V.ready[0] = Math.min(1, V.ready[0]); if (mark) V.town[1] = 0; } }; go(); },
    /** the whole roof, course by course, then the lights in the house: a client signed */
    finish(ms = 1900, done = () => {}, home = true) { F.home = home; if (calm || dead) { rest(); V.n0[0] = V.n0[1] = FULL; put(FULL); now_('lit', 'town', 'felt'); go(); done(); return; }
      rest(); const a = V.n[0], b = V.n0[0]; V.goal[0] = V.goal[1] = 0; V.ready[0] = V.ready[1] = 0; V.lit[0] = V.lit[1] = 0; V.felt[1] = L + 1;
      job = { run: (q) => { const k = Math.min(1, q / ms); F.set = Math.min(FULL + .01, mix(a - 26, FULL + .5, k * k * (3 - 2 * k))); V.n[0] = V.n[1] = Math.min(FULL, Math.max(a, Math.floor(F.set))); V.n0[0] = V.n0[1] = Math.max(b, F.set - 30); return k < 1; }, done: () => { rest(); put(FULL); V.lit[0] = 0; F.all = -9; job = { run: (q) => { F.all = mix(-2, COURSES + 2, clamp(q / 900)); V.n0[0] = V.n0[1] = Math.max(V.n0[0], mix(FULL - 32, FULL, clamp((q - 200) / 700))); F.bird = clamp(q / 1500); return q < 1500; }, done: () => { rest(); done(); } }; } }; go(); },
    get: (k) => V[k][0], get alive() { return !dead; } };
}
