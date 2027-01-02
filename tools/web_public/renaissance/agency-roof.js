// THE ROOF ON THE AGENCY TAB (night 12-28, second round): a real house in three dimensions, no library, no picture files. Every call he logs
// lays one shingle: 15 make a course (a day), 14 courses reach the ridge (the plan's calls for a first client). mount(cv, box) draws it into the
// canvas; the box says where the house stands. The house itself is drawn only when something on it changes. That finished drawing is kept, and
// agency-life.js adds what moves by itself (clouds, smoke, lights, birds, leaves, rain, snow) about 20 times a second without drawing the house again.
// Nothing moves with his "hold still", off the screen, in another tab or behind a sheet. A phone that cannot keep up gets fewer pixels, then fewer
// pictures a second. Without WebGL2 it returns null and the still picture in agency-one.css stays.
import { life, viewOf, WHAT } from './agency-life.js?v=1';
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
const float SA=${SA.toFixed(6)},CA=${CA.toFixed(6)},EX=${EX},LEN=${LEN.toFixed(4)},TH=${T},LS=${L.toFixed(3)};
vec3 onr(vec3 r){return vec3(r.x,r.y*SA+r.z*CA,-r.y*CA+r.z*SA);}
void place(out vec3 w,out vec3 n,out vec3 q,out vec3 home){
 if(aT.z>.5){w=home=aP;n=aN;q=vec3(aT.xy,0.);return;}
 float t=TH*(1.+.65*step(.52,fract(aJ.x*7.3))),lip=.05*fract(aJ.x*3.1)-.01;                              // some are double thick, none line up perfectly
 q=vec3(mix(aI.x+.012,aI.y-.012,aP.x),min(aP.y*LEN,LS-aI.z*EX+lip-.02),aP.z);
 float air=clamp((aI.w-SET)/26.,0.,1.);
 vec3 r=vec3(q.x,aI.z*EX-lip+q.y,TH*1.85*(1.-aP.y)+aP.z*mix(t,TH*.8,aP.y));home=onr(r);r.z+=air*air*7.;
 w=onr(r);vec3 m=aN;m.y-=0.;m=normalize(vec3(m.x,m.y,m.z)+vec3(0.,-.14,0.)*step(.5,aN.z));n=onr(m);
 if(FLY>.5){w=(FM*vec4(w,1.)).xyz;n=mat3(FM)*n;}
}`;
const VS = `#version 300 es
${LIB}${GEO}uniform mat4 VP;out vec3 vW,vN,vQ,vR;flat out vec4 vI;flat out vec3 vJ;void main(){vec3 w,n,q;place(w,n,q,vR);vW=w;vN=n;vQ=q;vI=aI;vJ=vec3(aJ,aT.z);gl_Position=VP*vec4(w,1.);}`;
const VD = `#version 300 es
${LIB}${GEO}uniform mat4 LVP;void main(){vec3 w,n,q,r;place(w,n,q,r);gl_Position=LVP*vec4(w,1.);}`;
const FD = `#version 300 es
precision mediump float;void main(){}`;
// the hour and the weather, over a picture that was taken at sunset or on a clear morning
const GRADE = `vec3 grade(vec3 c,float sky){float late=smoothstep(.58,1.,HR)*(1.-DAY),st=max(RAIN,SNOW*.8),l=dot(c,vec3(.3,.55,.15));
 c=mix(c,c*vec3(.30,.36,.58)+vec3(.0,.001,.004)*sky,late*.80);
 c=mix(c,mix(vec3(l)*vec3(.62,.70,.92),vec3(l)*vec3(.90,.96,1.04),DAY)*mix(mix(.62,.50,sky),mix(.80,.74,sky),DAY),st*.86);
 float edge=(smoothstep(.20,0.,HR)+smoothstep(.75,1.,HR))*DAY*(1.-st);return c*mix(vec3(1.),vec3(1.04,.955,.90),edge*.7);}`;
const FS = `#version 300 es
${LIB}in vec3 vW,vN,vQ,vR;flat in vec4 vI;flat in vec3 vJ;out vec4 O;
uniform sampler2DShadow SM;uniform sampler2D TB,TF,TS,TL;uniform mat4 LVP,RV;uniform vec4 RW,FD;uniform vec3 EYE,KD,KC,SK,LP,LC,BG;uniform float N,N0,DAY,HR,RAIN,SNOW,LIT,WIN,SWR,SWX,SWI,ALL,FEL,FLY,SET;
const float EX=${EX},PW=${PW};
const vec3 NR=vec3(0.,${CA.toFixed(5)},${SA.toFixed(5)}),UP=vec3(0.,${SA.toFixed(5)},${(-CA).toFixed(5)});
float shadow(vec3 w,vec3 n){vec4 q=LVP*vec4(w+n*.018,1.);vec3 p=q.xyz*.5+.5;if(p.x<0.||p.y<0.||p.x>1.||p.y>1.)return 1.;p.z-=.0009;float s=0.;vec2 o=1.1/vec2(textureSize(SM,0));
 for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)s+=texture(SM,vec3(p.xy+vec2(i,j)*o,p.z));return s/9.;}
vec2 at(vec3 w){vec4 p=RV*vec4(w,1.);vec2 s=(p.xy/-p.z-RW.xz)/(RW.yw-RW.xz);return vec2(s.x,1.-s.y);}                 // where the film camera saw this point
vec3 pic(sampler2D t,vec3 w){return pow(texture(t,at(w)).rgb,vec3(2.2));}
${GRADE}
void main(){
 vec3 n=normalize(vN),V=normalize(EYE-vW),em=vec3(0.),c;float mine=0.,m=vJ.z,fw=length(fwidth(vQ.xy))*.7,sh=1.,snowy=0.;vec2 q=vQ.xy;float fine=smoothstep(.030,.008,fw);
 float lt=smoothstep(0.,1.,LIT*2.6-distance(vR,vec3(1.4,-1.6,-.6))*.12);
 if(m<.5){                                                                                              // a shingle: its own picture; what the next course will hide mirrors what shows
  float s=vJ.x,v=q.y/EX,nx=step(vI.w+15.5,N)*(1.-FLY),vv=nx>.5||v<.86?v:.86-(v-.86)*.86,g=h1(floor(q*vec2(92.,92.)+s*50.)),ed=min(q.x-vI.x,vI.y-q.x),head=smoothstep(.96,1.02,v);
  vec3 w=vR+UP*(vv-v)*EX;c=mix(pic(TS,w),pic(TL,w),lt);float L=dot(c,vec3(.3,.5,.2));
  float now=step(N0-.5,vI.w);mine=now;L=mix(L,mix(.040,.20,DAY),.45);c=mix(c,(vec3(1.,.205,.120)*mix(4.5,1.75,DAY)*L+vec3(.030,.006,.004))*(.86+.30*fract(s*17.3)),now*.92);
  c*=(1.+((g-.5)*.46+(h1(floor(q*46.+s*9.))-.5)*.30)*fine)*(1.-.42*head*(1.-nx));float nail=0.;for(int k=0;k<2;k++){vec2 d=vec2(q.x-mix(vI.x,vI.y,.22+.56*float(k)),q.y-EX*1.16);nail=max(nail,smoothstep(.034+fw,.024,length(d)));}
  c=mix(c,mix(vec3(.42,.36,.37),vec3(.62,.64,.68),DAY),nail*(1.-nx));
  c*=mix(1.,(.42+max(dot(n,KD),0.))/(.42+max(dot(NR,KD),0.)),max(FLY,step(.5,vI.w-SET)));c*=1.+FLY*mix(.75,.30,DAY);
  if(vJ.y>.5){float gw=smoothstep(.0,.26,ed)*smoothstep(.0,.30,min(v,1.-v)+.06);em+=mix(vec3(.46,.050,.022),vec3(.95,.26,.15),gw)*(.50+.55*gw)*(.86+.28*g*fine)*(1.-head)*mix(1.,.86,DAY);c*=.4;}           // they want to see it: this one is lit
  float sw=exp(-pow((q.x-SWX)*1.15,2.))*step(abs(vI.z-SWR),.4)*SWI+exp(-pow((vI.z-ALL)*.60,2.))*step(-3.,ALL)*.42;em+=(c*3.2+vec3(.055,.020,.018))*sw*vec3(1.,.62,.56)*(1.-head)*(1.-FLY);
  sh=FLY>.5||vI.w>SET-1.?1.:shadow(vW,n);snowy=.26*(v-.62);
 }else if(m<1.5){                                                                                        // the boards, and the felt that is rolled out ahead of him
  float fe=step(q.y,FEL);c=fe>.5?pic(TF,vR):pic(TB,vR)*(1.-.50*smoothstep(.12,.0,q.y-FEL));c*=1.+((vn(vec2(q.x*2.3+floor(q.y/.44)*7.,q.y*58.))*.6+vn(vec2(q.x*6.,q.y*130.))*.4)-.5)*.62*fine*(1.-fe);sh=shadow(vW,n);
 }else if(m>5.5&&m<6.5){c=vec3(.40,.42,.45)*(KC*max(dot(n,KD),0.)*.8+SK*(.5+.5*n.y)*1.4)+KC*.35*pow(max(dot(n,normalize(KD+V)),0.),36.);      // the ladder
 }else{c=m>8.5&&m<9.5&&vN.y>.5&&vW.y>${(RY - .3).toFixed(2)}?pic(TS,vR):pic(TB,vR);c=mix(c,pic(TL,vR),m>1.5&&m<4.5&&abs(vR.x+1.05)<.68&&vR.y>-2.26&&vR.y<-.52&&vR.z>-.62?max(lt,WIN):lt);}
 c*=mix(mix(vec3(.36,.38,.50),vec3(.34,.38,.48),DAY),vec3(1.),sh);
 vec3 lv=LP-vW;float ld=length(lv);lv/=ld;float a=1./(1.+ld*ld*.42)*smoothstep(9.,2.,ld);c+=(c*2.2+.008)*LC*max(dot(n,lv)*.8+.2,0.)*a;                              // the work lamp by the next shingle
 float wet=max(RAIN,SNOW*.35);if(m<1.5||m>8.5){c*=1.-.30*wet;c+=(m<.5?.035:.02)*wet*pow(1.-max(dot(n,V),0.),3.)*mix(vec3(.7,.6,.75),vec3(1.6),DAY);}
 float sn=SNOW*smoothstep(.455,.525,normalize(vN).y*.72+.42*(vn(vec2(vW.x*.9,vW.y*1.5)+7.)*.62+vn(vec2(vW.x*3.1,vW.y*4.6))*.26+vn(vec2(vW.x*11.,vW.y*15.))*.12-.5)+snowy+.10*(h1(floor(vW.xy*34.))-.5)*fine);c=mix(c,mix(vec3(.22,.24,.36),vec3(.78,.82,.88),DAY)*mix(.62,1.,sh)*(.9+.2*vn(vW.xy*3.)),sn*.94);em*=1.-sn*.6;
 c=mix(grade(c,0.),c*.72,mine*.75*max(RAIN,SNOW*.8))+em;c=pow(clamp(c,0.,1.),vec3(1./2.2));
 float sy=(FD.z-gl_FragCoord.y)/FD.w;c=mix(c,BG,smoothstep(FD.x,FD.y,-sy));                              // the foot of the picture goes into the page
 c+=(h1(gl_FragCoord.xy*.71)-.5)*.008;O=vec4(c,0.);}`;                                              // alpha: what this point is (agency-life.js WHAT), 0 = the house
// the drawing on the wood: every shingle still to come, today's in chalk, the next one brightest
const VL = `#version 300 es
${LIB}layout(location=0)in vec3 aP;layout(location=3)in vec4 aI;uniform mat4 VP;out vec2 q;out vec2 u;flat out vec4 vI;
void main(){vec2 r=vec2(mix(aI.x,aI.y,aP.x),(aI.z+aP.y)*${EX});q=r;u=aP.xy;vI=aI;float h=.045;gl_Position=VP*vec4(r.x,r.y*${SA.toFixed(6)}+h*${CA.toFixed(6)},-r.y*${CA.toFixed(6)}+h*${SA.toFixed(6)},1.);}`;
const FL = `#version 300 es
${LIB}in vec2 q,u;flat in vec4 vI;out vec4 O;uniform float N,NG,DAY,CH,RDY,FEL;
void main(){float w=vI.y-vI.x,d=min(min(u.x,1.-u.x)*w,min(u.y,1.-u.y)*${EX}),fw=length(fwidth(q))*.7;if(vI.w<N-.5)discard;
 float today=step(vI.w,NG-.5),nxt=step(abs(vI.w-N),.1),dust=.45+.75*vn(q*vec2(34.,34.));
 vec3 ink=mix(mix(vec3(1.,.93,.92),vec3(1.),DAY),mix(vec3(1.,.60,.50),vec3(1.,.95,.93),DAY),today);
 float a=smoothstep(.013+fw*1.2,.004,d)*mix(.26,.46,DAY);a=mix(a,smoothstep(.030+fw*1.1,.012,d)*clamp(dust,0.,1.)*.95*smoothstep(0.,1.,CH*18.-(vI.w-NG+15.)),today);
 float gs=(.02+.16*h1(vI.wz+3.))*(1.-today)*(1.-.5*u.y);ink=mix(vec3(.035,.045,.075),ink,clamp(a*1.6,0.,1.));a=max(a,gs);a=max(a,nxt*RDY*(.20+smoothstep(.055+fw,.020,d)));
 O=vec4(ink,clamp(a,0.,1.));}`;
// sky, hills, Frederick on the skyline
const VQ = `#version 300 es
layout(location=0)in vec2 a;void main(){gl_Position=vec4(a,.99999,1.);}`;
const FQ = `#version 300 es
${LIB}out vec4 O;uniform sampler2D TK;uniform vec2 R;uniform vec4 SV,WN,FD,SC;uniform float DAY,HR,RAIN,SNOW,T,SPX,LITS,BIRD,U;uniform vec3 BG;${WHAT}                     // SV: where the horizon is on the screen, how many pixels a unit has; WN: the window the picture shows
${GRADE}
void main(){vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y),s=vec2(px.x-SV.x,SV.y-px.y)/SV.z,u=1.-abs(1.-abs((s-WN.xz)/(WN.yw-WN.xz)));vec3 raw=texture(TK,vec2(u.x,1.-u.y)).rgb,c=pow(raw,vec3(2.2));
 c+=c*LITS*(1.-DAY)*1.6*smoothstep(.10,.30,c.r)*step(s.y,.016);c*=mix(vec3(1.),vec3(.50,.52,.80),(1.-DAY)*smoothstep(-.02,-.07,s.y));c=grade(c,step(.012,s.y));
 float lo=smoothstep(.62,1.,HR),st=max(RAIN,SNOW*.8);
 {float cs=R.x/max(18.,R.x/(54.*U));vec2 ce=floor(px/cs);vec2 h=vec2(fract(sin(dot(ce,vec2(127.1,311.7)))*43758.5),fract(sin(dot(ce,vec2(269.5,183.3)))*24634.6));float br=fract(sin(dot(ce,vec2(419.2,371.9)))*31415.9);c+=step(.62,br)*smoothstep(.055,.0,length(px/cs-ce-.1-.8*h))*(br-.5)*1.1*lo*(1.-DAY)*(1.-st)*smoothstep(.14,.34,s.y);}
 // his words stand on this side of the sky: it is calmer there
 float k=SC.x*smoothstep(SC.y,SC.z,SC.w>.5?px.x:px.y);c=mix(c,mix(c*vec3(.26,.27,.34),mix(c,vec3(.80,.88,.98),.35),DAY),k);
 if(BIRD>0.&&BIRD<1.)for(int k=0;k<9;k++){float f=float(k),r1=h1(vec2(f,1.)),r2=h1(vec2(f,2.));vec2 b=vec2(SPX+(-1.+BIRD*(9.+3.*r1)-r2*2.2)*.035,(2.6+BIRD*(2.6+1.6*r2)+r1*1.3)*.035),d=(s-b)/((.13+.05*r1)*.035);float fl=.35+.55*sin(BIRD*46.+f*2.);
  float wg=smoothstep(.16,.05,abs(d.y-abs(d.x)*fl+.2*d.x*d.x))*step(abs(d.x),1.);c=mix(c,mix(vec3(.004),vec3(.05,.07,.11),DAY),wg*smoothstep(0.,.08,BIRD)*smoothstep(1.,.8,BIRD));}
 c=pow(clamp(c,0.,1.),vec3(1./2.2));float sy=(FD.z-gl_FragCoord.y)/FD.w;c=mix(c,BG,smoothstep(FD.x,FD.y,-sy));c+=(h1(px*.7)-.5)*.008;O=vec4(c,what(raw,mix(WN.xz,WN.yw,u),DAY));}`;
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

/** where the film camera stood: on a ladder for a phone, across the lawn for a computer. house / back: the window of each picture (left, right, bottom, top, in the camera's flat units); foot: where the picture goes into the page; sp: Frederick's spires */
const FILM = { phone: { yaw: .34, el: .16, dist: 24, top: .24, house: [-.325, .325, -.525, .125], back: [-.50, .50, -.36, .72], foot: [-.405, -.472], lawn: [-.17, -.335], sp: -.075 }, wide: { yaw: .44, el: -.055, dist: 23, top: .16, house: [-.32, .345, -.275, .345], back: [-1.10, .56, -.27, .42], foot: [-.165, -.243], lawn: [-.12, -.235], sp: -.274 } };
const stand = (f) => { const aim = [0, RY * .46, RZ * .5], eye = [aim[0] + f.dist * Math.sin(f.yaw), aim[1] + f.dist * Math.sin(f.el), aim[2] + f.dist * Math.cos(f.yaw)]; return look(eye, [aim[0], eye[1], aim[2]]); };

/** cv: the canvas; box: the element the house stands in. -> {set, to, lay, finish, nudge, lean, size, get, alive} or null */
export function mount(cv, box, o = {}) {
  const calm = !!o.calm, held = o.held || (() => document.hidden), quiet = o.quiet || (() => false);          // quiet: something lies over the picture, so nothing moves by itself
  let gl = null; try { gl = cv.getContext('webgl2', { antialias: calm, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !calm || !!o.keep }); } catch (_) { /* no WebGL2 */ }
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
  const living = calm ? null : life(gl, { make, names, use, full: VA.full, lamp: [2.38, BASE + 1.72, -.48], flue: [2.895, RY + 2.04, RZ - .80], panes: [[-4.10, -2.12, -.525, 1.10, 1.46], [-1.60, -2.12, -.525, 1.10, 1.46], [3.20, -2.12, -.525, 1.10, 1.46], [.86, BASE + 2.22, -.485, 1.08, .30]] }), Z = { win: 1 };      // Z: what the last drawing of the house looked like

  // value now, value wanted, speed (how much of the gap closes in a second; 99 = at once)
  const V = { n: [0, 0, 99], n0: [0, 0, 99], goal: [COURSE, COURSE, 99], chalk: [1, 1, 3], day: [0, 0, 99], hour: [.3, .3, 2], snow: [0, 0, 1.5], rain: [0, 0, 1.5], zoom: [0, 0, 7], yaw: [0, 0, 5], tip: [0, 0, 5], ready: [1, 1, 6], lit: [0, 0, 1.1], win: [0, 0, 99], town: [0, 0, 1.4], felt: [EX * 2, EX * 2, 4], glow: [1, 1, 5], sx: [0, 0, 8], sy: [0, 0, 8] };
  const F = { fly: 0, hit: 9, wide: 0, swr: -9, swx: 0, swi: 0, all: -9, bird: 0, set: 1e6, shake: 0, at: [0, 0, 0, 1], nail: 0 };       // what only the moment moves
  let beat = 0, dpr = clamp(window.devicePixelRatio || 1, 1.5, o.dpr || (innerWidth < 700 ? 2.5 : 2)), level = 1, warmed = false, tap = false, tapAt = -1e9, cw = 0, ch = 0, bx = null, raf = 0, last = 0, t = o.t || 40, seen = true, slow = 0, dead = false, shown = false, job = null, pan = 0, sc = 0, cam = FILM.phone;
  // the pictures: town, boards, felt, shingles, shingles with the lights on. Only the set for this screen and this light is fetched
  const from = o.from || new URL('./roof/', import.meta.url).href, sets = {}, aniso = gl.getExtension('EXT_texture_filter_anisotropic');
  const paint = (img) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.generateMipmap(gl.TEXTURE_2D); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4); return x; };
  const fetchPic = (name) => new Promise((ok, no) => { const i = new Image(); i.decoding = 'async'; i.crossOrigin = 'anonymous'; i.onload = () => (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => ok(i)); i.onerror = no; i.src = from + name + '.webp'; });
  /** the set of pictures for this screen; null while it is on its way */
  function film() {
    const key = (cam === FILM.wide ? 'wide' : 'phone') + (V.day[1] > .5 ? '-day' : '-eve'), st = sets[key] || (sets[key] = { on: 0 });
    const get_ = (k) => { if (st[k] !== undefined) return; st[k] = null; fetchPic(key + '-' + k).then((i) => new Promise((r) => requestAnimationFrame(() => r(i)))).then((i) => { if (dead) return; st[k] = paint(i); if (cw) draw(); go(); }, () => { if (!dead && k !== 'lit') { dead = true; cv.classList.remove('on'); if (o.lost) o.lost(); } }); };
    ['back', 'bare', 'felt', 'full'].forEach(get_); if (F.home || V.lit[1] > 0 || (F.eve && V.day[1] < .5)) get_('lit'); return st.back && st.bare && st.felt && st.full ? st : null;
  }
  const slot = (i) => { const k = clamp(Math.floor(i), 0, FULL - 1) * 6; return { u: (I[k] + I[k + 1]) / 2, w: I[k + 1] - I[k], r: I[k + 2], v: (I[k + 2] + .5) * EX }; };
  const felt = (n) => (n >= FULL ? L + 1 : Math.min(L + 1, (Math.floor(n / COURSE) + 2) * EX + .30));
  function size() {
    const a = cv.getBoundingClientRect(), b = box.getBoundingClientRect(); if (!a.width) return; cw = a.width; ch = a.height; bx = { x: b.left - a.left, y: b.top - a.top, w: b.width, h: b.height };
    cam = bx.w > cw * .8 ? FILM.phone : FILM.wide;
    const k = Math.min(level > 1 ? Math.max(.9, dpr * .66) : dpr, 2560 / cw), w = Math.round(cw * k), h = Math.round(ch * k); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } draw();
  }
  /** the camera: it stands to the right, a little above the ridge; the house is fitted into the box, whatever its shape */
  function camera() {
    const z = V.zoom[0], yaw = cam.yaw + V.yaw[0], el = cam.el + V.tip[0], D = cam.dist * (1 - .10 * z), aim = [0, RY * .46, RZ * .5], eye = [aim[0] + D * Math.sin(yaw), aim[1] + D * Math.sin(el), aim[2] + D * Math.cos(yaw)], Vw = look(eye, [aim[0], eye[1], aim[2]]);
    const see = (p) => { const q = [0, 1, 2].map((r) => Vw[r] * p[0] + Vw[4 + r] * p[1] + Vw[8 + r] * p[2] + Vw[12 + r]); return [q[0] / -q[2], q[1] / -q[2]]; };
    const E = W / 2 + .3, pts = [on(-E, -.1, 0), on(E, -.1, 0), on(E, L + .3, 0), on(-E, L + .3, 0), [E - .3, -2.35, -.6], [-E, -2.35, -.6]].map(see), xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const top = bx.h * cam.top, room = bx.h - top; let k = Math.min(bx.w / (x1 - x0), room / (y1 - y0)), ox = bx.x + bx.w * .5 - k * (x0 + x1) / 2, oy = bx.y + bx.h + k * y0;
    const s = slot(V.sx[0]), p = see(on(V.sx[0], V.sy[0], 0)), k2 = k * (1 + .30 * z), px = ox + k * p[0], py = oy - k * p[1]; ox = mix(px, bx.x + bx.w * .5, .40 * z) - k2 * p[0]; oy = mix(py, bx.y + bx.h * .62, .40 * z) + k2 * p[1]; k = k2; oy += F.shake;
    const n = 4, f = 90, P = new Float32Array([2 * k / cw, 0, 0, 0, 0, 2 * k / ch, 0, 0, 1 - 2 * ox / cw, -(1 - 2 * oy / ch), -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0]);
    const y9 = see([0, -2.35, -.6])[1]; if (cam.y9 == null && !V.yaw[0] && !V.tip[0]) cam.y9 = y9;
    return { VP: mul(P, Vw), dip: cam.y9 == null ? 0 : y9 - cam.y9, eye, k, ox, oy, el, yaw, unit: k / D, s };
  }
  const flying = (n) => { const s = slot(n), c = on(s.u, s.v, 0), l = 1 - F.fly, up = F.fly < 0 ? 0 : 0; return { s, c, l, up }; };
  function draw() {
    if (dead || !cw) return; const pics = film(); if (!pics) { if (shown) { shown = false; cv.classList.remove('on'); } return; } V.win[1] = living && pics.lit && V.day[1] < .5 ? 1 : 0; const out = living && living.size(cv.width, cv.height, Math.max(2, cv.width / cw * 1.6)) ? living.into : null, v = (k) => V[k][0], c = camera(), q = cv.width / cw, n = Math.min(FULL, Math.floor(v('n') + 1e-3)), day = v('day'), hr = v('hour'), st = Math.max(v('rain'), v('snow') * .8), done = n >= FULL && F.set > FULL;
    // the light: by day the sun crosses, in the evening it stands low on the left and rakes the slope
    const az = mix(-1.05, .95, hr), high = .55 + .55 * Math.sin(Math.PI * clamp(hr, .08, .92)), KD = unit(mix3([-1, .50, .62], [Math.sin(az), high, Math.cos(az) * .75], day)), late = clamp((hr - .62) / .38);
    const KC = mix3([1.5, .62, .44], [1.42, 1.33, 1.26], day), SK = mix3([.075, .080, .150], [.40, .48, .62], day);
    const s = slot(Math.min(n, FULL - 1)), LP = on(s.u - .5, s.v + .25, 1.55), g = v('glow') * (done ? 0 : 1) * (1 + 1.6 * Math.max(0, 1 - F.hit * 3)), LC = mix3([1.9, .72, .52], [.10, .06, .05], day).map((x) => x * g), BG = day > .5 ? [1, 1, 1] : [0, 0, 0];
    const ctr = on(0, L * .48, 0), Lv = look(ctr.map((x, i) => x + KD[i] * 24), ctr, [0, 1, .01]), hw = 9.6, LV = mul(new Float32Array([1 / hw, 0, 0, 0, 0, 1 / hw, 0, 0, 0, 0, -1 / 24, 0, 0, 0, -1, 1]), Lv);
    // the shingle in his hand
    const lift = F.fly, hand = n < FULL && F.set > FULL && v('ready') > .01, h0 = on(s.u, s.v, 0), sp = (1 - v('ready')); let FM = null;
    if (hand) { const a = o.pose || F.pose || HOLD, w = mix3([a[0], a[1], a[2]], [3, -1.6, 7], ease(sp)), up = on(w[0], w[1], 0), e = unit(sub(c.eye, h0)), wo = up.map((x, i) => x + e[i] * w[2]); FM = mul(mul(move([h0[0] + wo[0], h0[1] + wo[1], h0[2] + wo[2]]), mul(mul(rot([1, 0, 0], a[3] + sp * .9), rot([0, SA, -CA], a[4] + sp * 1.4)), rot([0, CA, SA], a[5]))), move(h0.map((x) => -x))); gl.bindVertexArray(VA.one); inst(n); gl.bindVertexArray(null); }
    const FEL = v('felt'), set = F.set, count = Math.min(FULL, set < FULL ? Math.ceil(set + 26) : n), base = { FM: FM || move([0, 0, 0]), SET: set, LVP: LV, VP: c.VP };
    const shapes = (p, all) => { use(p, { ...base, FLY: 0 }); if (all) { gl.bindVertexArray(VA.house); gl.vertexAttrib4f(3, 0, 0, 0, 0); gl.vertexAttrib2f(4, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, hs.n + (done ? hs.cap : 0)); } if (count > 0) { gl.bindVertexArray(VA.slab); gl.drawArraysInstanced(gl.TRIANGLES, 0, 30, count); } if (FM) { use(p, { FLY: 1 }); gl.bindVertexArray(VA.one); gl.drawArraysInstanced(gl.TRIANGLES, 0, 30, 1); } };
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.depthMask(true);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, SZ, SZ); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.2, 2); shapes(G.deep, false); gl.disable(gl.POLYGON_OFFSET_FILL); gl.bindFramebuffer(gl.FRAMEBUFFER, out);
    gl.viewport(0, 0, cv.width, cv.height); gl.clear(gl.DEPTH_BUFFER_BIT); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, sm);
    [pics.bare, pics.felt, pics.full, pics.lit || pics.full, pics.back].forEach((x, i) => { gl.activeTexture(gl.TEXTURE1 + i); gl.bindTexture(gl.TEXTURE_2D, x); });
    const hx = c.ox + c.k * Math.tan(c.yaw - cam.yaw) * .9, FD = [cam.foot[0] + c.dip, cam.foot[1] + c.dip, cv.height - c.oy * q, c.k * q];
    use(G.main, { SM: 0, TB: 1, TF: 2, TS: 3, TL: 4, RV: cam.view || (cam.view = stand(cam)), RW: cam.house, FD, EYE: c.eye, KD, KC, SK, LP, LC, BG, N: n, N0: Math.min(v('n0'), n), DAY: day, HR: hr, RAIN: v('rain'), SNOW: v('snow'), LIT: pics.lit ? v('lit') : 0, WIN: pics.lit ? v('win') : 0, SWR: F.swr, SWX: F.swx, SWI: F.swi, ALL: F.all, FEL }); shapes(G.main, true);
    // behind it the town and the sky: the same picture at any crop, calmer where his words stand
    const tall = cam === FILM.phone, soft = mix(tall ? .80 : .86, tall ? .55 : .62, day), LD = [cam.lawn[0] + c.dip * .6, cam.lawn[1] + c.dip * .6, FD[2], FD[3]], SC = tall ? [soft, (bx.y + bx.h * .20) * q, (bx.y - bx.h * .10) * q, 0] : [soft, (bx.x + bx.w * .16) * q, (bx.x - bx.w * .22) * q, 1], VW = viewOf(!tall);
    use(G.sky, { TK: 5, R: [cv.width, cv.height], SV: [hx * q, c.oy * q, c.k * q, 0], WN: cam.back, FD: LD, SC, BEL: VW.bel, TR: VW.tr, DAY: day, HR: hr, RAIN: v('rain'), SNOW: v('snow'), T: t % 600, U: 1, SPX: cam.sp, LITS: v('town'), BIRD: F.bird, BG }); gl.bindVertexArray(VA.full); gl.depthFunc(gl.LEQUAL); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.activeTexture(gl.TEXTURE0);
    gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); gl.depthMask(false);
    if (n < FULL && set > FULL) { use(G.line, { VP: c.VP, N: n, NG: Math.min(FULL, Math.max(v('n0') + v('goal'), n + 1)), DAY: day, CH: v('chalk'), RDY: v('ready'), FEL }); gl.bindVertexArray(VA.line); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, FULL); }
    if (F.hit < 1.1) { use(G.dust, { VP: c.VP, AT: F.at, AGE: F.hit, PX: c.unit * q, FOR: F.wide ? 1 : 0, WIDE: F.wide, C: mix3([1, .80, .77], F.wide ? [1, .97, .96] : [.62, .52, .48], day) }); gl.bindVertexArray(VA.dust); gl.drawArrays(gl.POINTS, 0, F.wide ? 200 : 54); }
    if (out) { const st_ = sets[(tall ? 'phone' : 'wide') + (V.day[1] > .5 ? '-day' : '-eve')]; living.keep();
      Object.assign(Z, { w: cw, h: ch, q, cam, wide: !tall, c, day, hour: hr, rain: v('rain'), snow: v('snow'), set: st_, back: pics.back, SC: tall ? [SC[0], cv.height - SC[1], cv.height - SC[2], 0] : SC, FD, LD, hx, home: n >= FULL && !!F.home, top: tall ? bx.y : 0 }); show(true); }
    else { weather(v('rain'), v('snow'), day, q); gl.bindVertexArray(null); gl.depthMask(true); } if (!shown) { shown = true; cv.classList.add('on'); if (living) setTimeout(() => (window.requestIdleCallback || ((f) => setTimeout(f, 200)))(() => { F.eve = true; if (dead || !cw) return; if (V.day[1] < .5) film(); go(); }, { timeout: 4000 }), 1400); if (o.drawn) o.drawn(); }
  }
  /** rain or snow in front of it all */
  const weather = (r, s, day, q) => { if (r + s <= .01) return; if (!wx) { wx = make(VQ, FW); names(wx); } gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.disable(gl.DEPTH_TEST); use(wx, { R: [cv.width, cv.height], T: t % 600, DAY: day, RAIN: r, SNOW: s, U: q, BOT: cv.height }); gl.bindVertexArray(VA.full); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  /** the kept drawing on the screen, with what moves by itself in it */
  const show = (quick) => { Z.t = t; if (warmed && !Z.set.sky) Z.set.sky = living.clean(Z.set, Z.back, Z.cam, Z.wide, Z.day > .5 ? 1 : 0); if (!warmed || !Z.set.sky) { if (quick) living.show(); return; } Z.sky = Z.set.sky; living.frame(Z, Z.rain + Z.snow > .01 ? () => weather(Z.rain, Z.snow, Z.day, Z.q) : null, quick, level > 2); };
  /** can this device keep up? Measured, not guessed: the gaps between the beats of its own screen, and how long a picture holds the page up (the message comes when the page is free again).
      When a third of the time is late, or more than a fifth goes into the pictures, there is less of it: 1 fewer pictures, 2 fewer pixels too, 3 only the smoke and the lights. It starts at 1 and
      goes up when there is room; each time that was too much it waits longer before it tries again */
  const PACE = [41, 82, 82, 120], W8 = { sum: 0, late: 0, busy: 0, fast: 99, good: 0, wait: 0, t0: 0 }, wire = living ? new MessageChannel() : null; if (wire) wire.port1.onmessage = () => { W8.busy += performance.now() - W8.t0; };
  let sent = null; const arrived = () => { if (!sent) return true; const q = gl.getSyncParameter(sent, gl.SYNC_STATUS); if (q === gl.UNSIGNALED) return false; gl.deleteSync(sent); sent = null; return true; };      // never a second living picture while the last one is still being drawn: nothing queues up in front of his tap
  const afresh = () => { W8.sum = W8.late = W8.busy = 0; };
  function pulse(one) {
    if (one <= 0 || one > 1500) return; W8.fast = Math.min(W8.fast + .05, one); W8.sum += one; if (one > 50 || (one > 26 && one > W8.fast * 1.7)) W8.late += one; if (W8.sum < 1500) return;
    const part = W8.late / W8.sum, busy = W8.busy / W8.sum, was = level; afresh(); if (part > .34 || busy > .18) { W8.good = 0; level = Math.min(3, level + (part > .6 || busy > .4 ? 2 : 1)); } else if (part < .08 && busy < .07) { if (level && ++W8.good > W8.wait) { level--; W8.good = 0; W8.wait = Math.max(12, W8.wait * 3); } } else W8.good = 0;
    if (was !== level) { W8.fast = 99; if ((was > 1) !== (level > 1)) size(); }
  }
  const falling = () => !calm && V.snow[0] + V.rain[0] + V.snow[1] + V.rain[1] > .02;
  function step(now) {
    raf = 0; if (held() || !seen) { last = beat = 0; return; }
    const gap = last ? now - last : 16, dt = Math.min(.05, gap / 1000); let moving = false;
    if (job) { if (job.at == null) job.at = now; if (job.run(now - job.at)) moving = true; else { const d = job.done; job = null; d(); moving = true; } }
    for (const x of Object.values(V)) { const d = x[1] - x[0]; if (!d) continue; if (calm || x[2] >= 99 || Math.abs(d) < .0006) { x[0] = x[1]; if (living) moving = true; } else { x[0] += d * (1 - Math.exp(-dt * x[2])); moving = true; } }
    if (living && !F.eve && !moving) { last = beat = 0; raf = requestAnimationFrame(step); return; }      // the pictures are on their way, or the page is not at rest yet: it only keeps the beat, nothing is drawn
    const alive = living && shown && F.eve && warmed !== null && !quiet(), one = beat ? now - beat : 0; beat = now; if (alive && !warmed) { const was = warmed; warmed = living.warm(); if (!moving && was === warmed) { last = 0; raf = requestAnimationFrame(step); return; } }
    if (tap) { tap = false; tapAt = now; } if (alive && !moving && now - tapAt < 700) { afresh(); last = now; raf = requestAnimationFrame(step); return; }      // he tapped: for a moment nothing else may cost anything, his tap comes first
    if (alive && warmed && !moving) pulse(one); else afresh();
    if (alive && !moving && last && gap < PACE[level] - 1) { raf = requestAnimationFrame(step); return; }          // only the clouds, the smoke, the weather move: 20 pictures a second are plenty
    if (alive && !moving && !arrived()) { raf = requestAnimationFrame(step); return; }
    last = now; t += Math.min(.2, gap / 1000); if (moving || !alive) draw(); else { W8.t0 = performance.now(); show(); sent = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); wire.port2.postMessage(0); }
    if (moving) { if (gap > 45 && gap < 500) { if (++slow > 14 && dpr > .9) { dpr *= .78; slow = 0; size(); } } else slow = Math.max(0, slow - 1); }      // the house itself moves and this phone is too slow for it: fewer pixels, same picture
    if (moving || alive || (!living && falling())) raf = requestAnimationFrame(step); else last = beat = 0;
  }
  const go = () => { if (!raf && !dead) raf = requestAnimationFrame(step); };
  const rest = () => { Object.assign(F, { fly: 0, hit: 9, wide: 0, swr: -9, swi: 0, all: -9, bird: 0, set: 1e6, shake: 0, pose: null }); V.zoom[1] = 0; V.ready[0] = V.ready[1] = 1; };
  const put = (n) => { V.n[0] = V.n[1] = n; V.felt[1] = felt(n); const s = slot(n); V.sx[1] = s.u; V.sy[1] = s.v; if (n >= FULL && F.home) V.lit[1] = V.town[1] = 1; else { V.lit[0] = V.lit[1] = 0; V.town[0] = V.town[1] = 0; } };
  const HOLD = [.34, .04, 1.0, .30, -.20, .10], now_ = (...k) => { for (const x of k) V[x][0] = V[x][1]; };
  cv.addEventListener('webglcontextlost', (e) => { if (dead) return; e.preventDefault(); dead = true; cv.classList.remove('on'); if (o.lost) o.lost(); });      // a phone may take the drawing away in the background: the still stands in
  cv.addEventListener('webglcontextrestored', () => { if (o.back) { const f = o.back; o.back = null; f(); } });
  try { const ob = new ResizeObserver(size); ob.observe(cv); ob.observe(box); } catch (_) { addEventListener('resize', size); }
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) go(); }).observe(cv); } catch (_) { /* it simply keeps drawing */ }
  document.addEventListener('visibilitychange', go); if (living) for (const k of ['pointerdown', 'click', 'keydown']) addEventListener(k, () => { tap = true; }, { capture: true, passive: true });
  const pour = (x, how) => { for (const k in x) if (V[k] && Number.isFinite(x[k])) { V[k][1] = x[k]; if (how) V[k][0] = x[k]; } if (x.kinds) { for (let i = 0; i < FULL; i++) I[i * 6 + 5] = x.kinds[i] ? 1 : 0; gl.bindBuffer(gl.ARRAY_BUFFER, B.inst); gl.bufferSubData(gl.ARRAY_BUFFER, 0, I); } if ('home' in x) F.home = !!x.home; if ('n' in x) { job = null; rest(); put(x.n); if (how) now_('felt', 'sx', 'sy', 'lit', 'town', 'zoom'); } };
  return { size, draw, go, F, V, get level() { return level; }, get life() { return living && living.S; },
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
