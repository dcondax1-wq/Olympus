// THE LIFE IN THE PICTURE OF THE HOUSE (owner 2027-01-01: "Nothing really moves unless I make it move"). agency-roof.js draws the house; this file
// keeps that finished drawing (the "plate") and adds, about 20 times a second and for very little, what moves by itself: the clouds of the picture drift,
// new ones come over, smoke leaves the chimney, a lamp by the door and one window flicker, windows in the town go dark and light up, treetops sway, the
// light on the roof changes as a cloud passes, now and then a few leaves or a far flock of birds. The house is NOT drawn again for that, and what does not
// change is not painted again: a picture is one small pass for the sky, the strip of sky, the lit front of the house, the leaves. The rest (the slow light
// on the roof and the grass) comes along every fourth time. life(gl, ...) -> {...}. Nothing here holds up the first sight of the house: warm() makes it after.

/** what each point of the plate is, kept in its alpha: 1 the sky, .7 a lit window in the town, .5 trees (they sway), .25 the spires and the hill, 0 the house */
export const WHAT = `uniform vec4 BEL;uniform vec3 TR;
float what(vec3 g,vec2 s,float day){float l=dot(g,vec3(.3,.55,.15)),sp=step(BEL.x-.05,s.x)*step(s.x,BEL.w+.05),
 lo=mix(smoothstep(.27,.40,l),smoothstep(.84,.90,l),day),sl=mix(smoothstep(.55,.66,l),smoothstep(.84,.90,l),day),hi=mix(smoothstep(.34,.46,l),smoothstep(.74,.86,l),day);
 float sky=s.y>.075?(s.y<.17?mix(1.,hi,sp):1.):mix(lo,sl,sp);if(s.y<-.004)sky=0.;
 float warm=(1.-day)*smoothstep(.20,.27,g.r-g.b)*smoothstep(.44,.60,g.r)*step(s.y,TR.y)*max(sp,step(s.y,.016));sky*=1.-warm;float lit=warm,land=s.y<TR.x&&!(sp>.5&&s.y>.018)?.5:.25;return mix(mix(land,.7,lit),1.,sky);}
`;
const HEAD = `#version 300 es
precision highp float;precision highp int;
float h1(vec2 a){a=fract(a*vec2(123.34,456.21));a+=dot(a,a+45.32);return fract(a.x*a.y);}
`;
const VFULL = `#version 300 es
layout(location=0)in vec2 a;void main(){gl_Position=vec4(a,0.,1.);}`;
// the grain everything soft is made of: four kinds of noise that repeat without a seam. Drawn once
const FNOISE = `${HEAD}out vec4 O;uniform float S;
vec2 gr(vec2 i,float p,float s){i=mod(i,p);float a=6.2831853*h1(i*.731+s*3.17+.37);return vec2(cos(a),sin(a));}
float pn(vec2 x,float p,float s){vec2 i=floor(x),f=fract(x),u=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(dot(gr(i,p,s),f),dot(gr(i+vec2(1,0),p,s),f-vec2(1,0)),u.x),mix(dot(gr(i+vec2(0,1),p,s),f-vec2(0,1)),dot(gr(i+1.,p,s),f-1.),u.x),u.y);}
float fb(vec2 u,float p,float s,int n){float a=.5,r=0.;for(int i=0;i<n;i++){r+=a*pn(u*p,p,s+float(i)*7.);p*=2.;a*=.52;}return r;}
float rg(vec2 u,float p,float s){float a=.5,r=0.;for(int i=0;i<5;i++){r+=a*(1.-2.2*abs(pn(u*p,p,s+float(i)*7.)));p*=2.;a*=.5;}return r;}
void main(){vec2 u=gl_FragCoord.xy/S;O=vec4(.5+.95*fb(u,4.,1.,6),.5+.95*fb(u,5.,2.,6),rg(u,4.,3.),.5+1.15*fb(u,2.,4.,3));}`;
// the sky of the picture without the town in front of it: what stands there is filled with the colour around it, so the clouds can move behind the spires
const FCUT = `${HEAD}out vec4 O;uniform sampler2D TK;uniform vec2 R;uniform vec4 WN,TIP;uniform float DAY,TIP5;${WHAT}
float m(vec2 u){vec4 f=abs(u.x-TIP);float n=min(min(min(f.x,f.y),min(f.z,f.w)),abs(u.x-TIP5));return n*R.x<3.&&mix(WN.z,WN.w,u.y)<.19?0.:smoothstep(.97,1.,what(texture(TK,vec2(u.x,1.-u.y)).rgb,mix(WN.xz,WN.yw,u),DAY));}
void main(){vec2 u=gl_FragCoord.xy/R,e=1.5/R;float a=min(m(u),min(min(m(u+vec2(e.x,0.)),m(u-vec2(e.x,0.))),min(m(u+vec2(0.,e.y)),m(u-vec2(0.,e.y)))));O=vec4(texture(TK,vec2(u.x,1.-u.y)).rgb*a,a);}`;
const FFILL = `${HEAD}out vec4 O;uniform sampler2D TK;uniform vec2 R;
void main(){vec2 u=gl_FragCoord.xy/R;vec4 a=textureLod(TK,u,0.);if(a.a<.98){vec4 l=vec4(0.),r=l;float dl=1.,dr=1.;                       // what lies left and right of a spire, run together; where nothing is near, the colour around
 for(int i=1;i<30;i++){float d=float(i)*2.;if(l.a<.5){vec4 z=textureLod(TK,u-vec2(d/R.x,0.),0.);if(z.a>.98){l=z;dl=d;}}if(r.a<.5){vec4 z=textureLod(TK,u+vec2(d/R.x,0.),0.);if(z.a>.98){r=z;dr=d;}}}
 if(l.a+r.a>.5)a=(l*dr+r*dl)/max(l.a*dr+r.a*dl,.001);else{a=vec4(0.);for(int i=0;i<10;i++)a+=(1.-a.a)*textureLod(TK,u,float(i));a/=max(a.a,.01);}}O=vec4(a.rgb,1.);}`;
// the moving sky, as "how much lighter or darker than the plate": the hour, the weather and the calm behind his words stay the plate's
const FAIR = `${HEAD}out vec4 O;uniform sampler2D TC,TN;uniform vec4 SV,WN,SC;uniform float T,DAY,STORM,UP,Y0,IN;
vec2 wrap(vec2 s){vec2 u=1.-abs(1.-abs((s-WN.xz)/(WN.yw-WN.xz)));return u;}
vec3 pic(vec2 s){return texture(TC,wrap(s)).rgb;}
float cl(vec2 q,float t,vec2 w){return texture(TN,q*.085+w*.06+vec2(t*.19,0.)).r*.60+texture(TN,q*.21+w*.05+vec2(t*.50,.4)).g*.27+texture(TN,q*.62+vec2(t*1.52,.7)).r*.13;}
void main(){vec2 px=gl_FragCoord.xy*UP+vec2(0.,Y0),s=vec2(px.x-SV.x,px.y-SV.y)/SV.z;float y=max(s.y,0.);vec3 cur=max(pic(s),.03);
 // the picture's own clouds: two copies slide with the wind and hand over to each other, so it never jumps and never ends
 float v=.011+.042*min(y,.6),P=22.,ph=T/P+.35*texture(TN,vec2(s.x*.10,s.y*.22)).a,a=fract(ph),b=fract(ph+.5);vec3 c=mix(pic(s+vec2(v*P*(a-.5),0.)),pic(s+vec2(v*P*(b-.5)+.0,0.)),abs(2.*a-1.));
 // new ones that come over: flat on the sky, so they are lower, narrower and slower towards the horizon; the sun is under them
 float h=y+.13;vec2 q=vec2(s.x*.62/h+.35/h,1.25/h);float t=T*.030,e=mix(.34,-.30,DAY);vec2 w=texture(TN,q*.045+vec2(t*.10,.31)).ga-.5;float n=cl(q,t,w),n2=cl(q+vec2(.10,e),t,w),th=mix(mix(.475,.52,DAY),.40,STORM),d=smoothstep(th,th+.17,n),lit=clamp(.5+(n-n2)*4.2,0.,1.),low=exp(-y*6.5);
 vec3 eve=mix(mix(vec3(.17,.20,.33),vec3(.50,.33,.38),low),mix(vec3(.42,.47,.64),vec3(1.,.74,.70),low),lit),sun=mix(vec3(.74,.82,.92),vec3(1.),smoothstep(.15,.75,lit)),k=mix(eve,sun,DAY);k=mix(k,mix(vec3(.30,.32,.38),vec3(.60,.64,.70),lit)*mix(1.,1.25,DAY),STORM*.6);
 c=mix(c,k,d*mix(.82,.88,DAY)*smoothstep(-.01,.05,s.y));
 float calm=SC.x*smoothstep(SC.y,SC.z,SC.w>.5?px.x:px.y);vec3 r=mix(c/cur,vec3(1.),calm*mix(.22,.50,DAY));O=vec4(mix(vec3(1.),clamp(r,.0,2.),IN)*.5+(h1(px)-.5)*.0014,1.);}`;
// the plate goes on the screen: the sky moves, the treetops sway, the light on the house and the grass changes as a cloud passes. What is soft and slow
// (the light, the wind) is worked out on a coarse net of points, so a pixel costs no more than two looks at a picture
const VALL = `#version 300 es
precision highp float;layout(location=0)in vec2 a;uniform sampler2D TN;uniform vec4 SV;uniform vec2 R;uniform float T,DAY,STORM,IN;out vec2 s;out float l;out float g;
void main(){vec2 u=a*.5+.5;s=(u*R-SV.xy)/SV.z;g=textureLod(TN,vec2(s.x*.55+T*.045,.2),2.).a-.5;l=1.+clamp((textureLod(TN,vec2(s.x*.34+s.y*.22+T*.019,s.y*.40-.1),2.).a-.5)*2.1,-.5,.5)*mix(.44,.30,DAY)*(1.-.6*STORM)*IN;gl_Position=vec4(a,0.,1.);}`;
const FALL = `${HEAD}in vec2 s;in float l;in float g;out vec4 O;uniform sampler2D TP,TA;uniform vec4 FD,LD,AIR;uniform vec3 TR;uniform vec2 R;uniform float T,U;
void main(){vec2 px=gl_FragCoord.xy,uv=px/R;vec4 p=texture(TP,uv);if(p.a>.35&&s.y<TR.x+.006&&s.y>TR.z){
  float b=(1.-smoothstep(TR.x-.004,TR.x+.006,s.y))*smoothstep(TR.z,TR.z+.030,s.y);vec2 o=vec2(sin(T*1.1+s.x*46.+g*9.)*.55+g*2.6,sin(T*1.7+s.x*31.)*.30)*b*U*.85;vec4 z=texture(TP,uv+o/R);if(z.a>.35)p=z;}
 float sk=smoothstep(.74,1.,p.a)*step(-.004,s.y);vec3 c=p.rgb;if(sk>0.)c*=mix(vec3(1.),texture(TA,px*AIR.xy+AIR.zw).rgb*2.,sk);
 if(p.a<.12)c*=1.+(l-1.)*(1.-smoothstep(FD.x,FD.y,s.y));else if(p.a>.4&&p.a<.62)c*=1.+(l-1.)*.6*(1.-smoothstep(LD.x,LD.y,s.y))*smoothstep(.02,-.03,s.y);O=vec4(c,1.);}`;
const FPLAIN = `${HEAD}out vec4 O;uniform sampler2D TP;void main(){O=vec4(texelFetch(TP,ivec2(gl_FragCoord.xy),0).rgb,1.);}`;
// small squares: where (the middle and half the size, in points), what it is, how it stands
const VSPOT = `#version 300 es
precision highp float;layout(location=0)in vec2 a;layout(location=1)in vec4 i0;layout(location=2)in vec4 i1;uniform vec2 C;out vec2 q;flat out vec4 k;
void main(){float s=sin(i1.x),c=cos(i1.x);vec2 p=i0.xy+vec2(a.x*i0.z*c-a.y*i0.w*s,a.x*i0.z*s+a.y*i0.w*c);q=a;k=i1;gl_Position=vec4(p.x/C.x*2.-1.,1.-p.y/C.y*2.,0.,1.);}`;
// a lit window. k.z 0: one of this house (k.y = how bright, 1 = as in the picture); 1: in the town (k.y 1 = on, 0 = dark, k.w = how dark dark is); 2: a bell tower
const FPANE = `${HEAD}in vec2 q;flat in vec4 k;out vec4 O;uniform sampler2D TP;uniform vec2 R;
void main(){vec4 p=texture(TP,gl_FragCoord.xy/R);vec3 g=vec3(0.);float f=1.,w=smoothstep(.56,.68,p.a)*smoothstep(.86,.76,p.a);if(k.z>.5&&k.z<1.5){if(p.a>.4&&p.a<.85){f=min(1.,mix(k.w,1.,k.y)/max(p.r,.02));g=vec3(.34,.16,.03)*w*k.y;}}
 else f=mix(1.,k.y,k.z>1.?w:smoothstep(.16,.5,p.r*.5+p.g*.35+p.b*.15)*step(p.a,.1));float a=min(f,1.);O=vec4(vec3(f-a)+g,a);}`;
const FBIRD = `${HEAD}in vec2 q;flat in vec4 k;out vec4 O;uniform sampler2D TP;uniform vec2 R;uniform vec3 INK;
void main(){vec2 p=vec2(abs(q.x),q.y)*1.18;float u=.9*sin(k.y)+.22,v=.85*sin(k.y-.95)-.22,y=p.x<.42?p.x*u:.42*u+(p.x-.42)*v,th=.115*pow(max(1.-p.x,0.),.6)+.012;
 float d=max(abs(p.y-y)*.80-th,p.x-1.);d=min(d,(length(vec2(q.x*1.18/.15,(p.y+.02)/.13))-1.)*.13);float f=max(fwidth(q.y)*1.18,.001),a=clamp(.5-d/f,0.,1.);
 a*=k.z*smoothstep(.80,.97,texture(TP,gl_FragCoord.xy/R).a);if(a<.004)discard;O=vec4(INK,a);}`;
const FLEAF = `${HEAD}in vec2 q;flat in vec4 k;out vec4 O;uniform vec3 LC;
void main(){float w=max(abs(k.y),.12);vec2 p=vec2(q.x,q.y/w);float x=p.x*.5+.5,b=.50*pow(max(sin(3.14159*pow(clamp(x,0.,1.),.78)),0.),1.25),d=(abs(p.y)-b)*w,f=max(fwidth(q.y),.001);
 d=min(d,max(abs(p.y)*w-.035,abs(p.x+.9)-.10));float a=clamp(.5-d/f,0.,1.);vec3 c=mix(vec3(.30,.115,.085),vec3(.47,.20,.13),fract(k.w*7.3));c=mix(c,vec3(.24,.20,.13),step(.72,fract(k.w*3.7)));
 c*=(.78+.42*step(0.,p.y*k.y))*(1.-.35*smoothstep(.05,.0,abs(p.y)));O=vec4(c*LC,a*k.z);}`;
// the lamp by the door: first the light on the wall, then the lantern
const FGLOW = `${HEAD}in vec2 q;flat in vec4 k;out vec4 O;uniform sampler2D TP;uniform vec2 R;
void main(){vec4 p=texture(TP,gl_FragCoord.xy/R);float d=length(q*vec2(1.,.86)+vec2(0.,.05)),a=pow(max(1.-d,0.),2.2)*step(p.a,.1);vec3 w=vec3(1.,.60,.44);O=vec4((p.rgb*2.2+.10)*w*a*k.y,0.);}`;
const FLAMP = `${HEAD}in vec2 q;flat in vec4 k;out vec4 O;
float bx(vec2 p,vec2 b){p=abs(p)-b;return max(p.x,p.y);}
void main(){vec2 p=q*vec2(.62,1.);float f=max(fwidth(q.y),.001);float w=.25-.07*(.5-p.y)*.9;float gl=bx(p-vec2(0.,-.08),vec2(w,.42)),fr=min(min(bx(p-vec2(0.,.42),vec2(.37,.065)),bx(p-vec2(0.,-.55),vec2(.25,.055))),min(bx(p-vec2(0.,.62),vec2(.17,.15)),bx(p-vec2(0.,.86),vec2(.045,.12))));
 fr=min(fr,abs(abs(p.x)-w)-.028+step(.48,abs(p.y+.08))*9.);fr=min(fr,max(abs(p.x)-.018,abs(p.y+.08)-.42));float a=clamp(.5-gl/f,0.,1.),b=clamp(.5-fr/f,0.,1.);float hot=exp(-dot((p-vec2(0.,-.12))*vec2(4.4,2.6),(p-vec2(0.,-.12))*vec2(4.4,2.6)));
 vec3 c=mix(vec3(.46,.52,.57),mix(vec3(.96,.60,.47),vec3(1.,.93,.87),hot),k.y);c=mix(c,vec3(.055,.05,.06)+k.z*vec3(.05,.055,.065),b);O=vec4(c,max(a*.96,b)*k.w);}`;
// smoke: it leaves the flue straight up, the wind bends it over and pulls it apart. Measured in the picture's own units (Z = how far it goes, how high)
const FSMOKE = `${HEAD}in vec2 q;flat in vec4 k;out vec4 O;uniform sampler2D TP,TN;uniform vec2 R,Z;uniform vec3 A,B;uniform float T,RISE,AM;
void main(){vec2 p=vec2(Z.x*(.5-.5*q.x)-.9,Z.y*(.5+.5*q.y)-.12);if(p.y<-.02)discard;                                                    // downwind, up
 float s0=length(p),gr=smoothstep(.1,3.4,s0);vec2 w1=texture(TN,p*.050+vec2(-T*.0225,-T*.006)).rg-.5,w2=texture(TN,p*.135+vec2(-T*.060,-T*.017)).gr-.5;
 p+=w1*gr*2.5+w2*(.10+gr*.85);p.y=max(p.y,0.);float Y=p.y/RISE,g=2.*Y/RISE,d=(p.x-Y*Y)/sqrt(1.+g*g),s=length(p),w=.19+.125*s;
 float n=texture(TN,vec2(s*.085-T*.052,d/w*.085+.13)+w2*.05).b,m=texture(TN,vec2(s*.215-T*.118,d/w*.17+.6)+w1*.10).b,f=n*.62+m*.38;
 float e=exp(-d*d/(w*w)*1.25),a=e*smoothstep(mix(.10,.50,smoothstep(.2,5.5,s)),mix(.62,.92,smoothstep(.2,5.5,s)),f+.20*e);
 a*=smoothstep(-.02,.16,p.y)*pow(max(1.-s/(Z.x-1.4),0.),.9)*mix(1.,.72,smoothstep(0.,1.2,s));a*=smoothstep(1.,.86,abs(q.x))*smoothstep(1.,.90,q.y);
 float lt=clamp(.42-d/w*.42+(m-.55)*.9,0.,1.);a*=AM*smoothstep(.10,.9,texture(TP,gl_FragCoord.xy/R).a+step(s,.9));if(a<.003)discard;O=vec4(mix(A,B,lt),a);}`;

const VIEW = {       // where things stand in the two pictures, in the picture's own pixels (low: how far under the horizon the moving strip reaches): windows that go on and off, and the two bell towers that only glimmer
  phone: { w: 930, h: 1004, tips: [294, 347, 399, 441, 493], bel: [-.1409, -.1118, -.0398, -.0108], tr: [.020, .061, -.050], low: .052, on: [[198, 770, 9], [268, 775, 9], [583, 783, 12], [610, 780, 9], [682, 832, 12], [717, 850, 15], [826, 850, 15], [880, 832, 10]], bells: [[294, 661, 13], [347, 634, 13], [399, 661, 11], [441, 630, 14], [493, 663, 11]] },
  wide: { w: 2058, h: 856, tips: [941, 984, 1027, 1063, 1106], bel: [-.3177, -.2943, -.2605, -.2258], tr: [.064, .0774, -.012], low: .060, on: [[50, 551, 9], [133, 560, 9], [168, 556, 10], [232, 560, 9], [292, 553, 10], [483, 562, 11], [578, 557, 9], [691, 564, 12], [741, 561, 9], [769, 556, 10], [784, 553, 9], [865, 551, 9], [966, 554, 8], [1253, 557, 10], [1280, 557, 9], [1343, 557, 9], [1372, 558, 10], [1436, 548, 8], [1484, 556, 10], [1692, 552, 11], [1718, 562, 12], [1787, 562, 10]], bells: [[984, 451, 15], [1063, 441, 20]] },
};
export const viewOf = (wide) => (wide ? VIEW.wide : VIEW.phone);

export function life(gl, { make, names, use, full, lamp, flue, panes }) {
  const plain = make(VFULL, FPLAIN); names(plain); let P = null, stage = 0, noise = null, nf = null, row = 0; const par = gl.getExtension('KHR_parallel_shader_compile');
  const tex = (w, h, f, mip, wrap = gl.CLAMP_TO_EDGE) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, mip ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, f, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return x; };
  const into = (x) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); return f; };
  const bind = (...t) => t.forEach((x, i) => { gl.activeTexture(gl.TEXTURE7 + i); gl.bindTexture(gl.TEXTURE_2D, x); }), fill = () => { gl.bindVertexArray(full); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  const strip = (i, n, w, h) => { const a = Math.floor(h * i / n), b = Math.floor(h * (i + 1) / n); gl.enable(gl.SCISSOR_TEST); gl.scissor(0, a, w, b - a); fill(); gl.disable(gl.SCISSOR_TEST); };      // long work in thin strips, one a beat: the page never waits for it
  const flat = () => { gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.depthMask(false); };
  /** the shaders and the grain, a little at a time, once the house stands on the screen. true: all there; null: this device cannot, the house stays as it is */
  function warm() {
    if (stage === 0) { P = { noise: make(VFULL, FNOISE), cut: make(VFULL, FCUT), fill: make(VFULL, FFILL), air: make(VFULL, FAIR), all: make(VALL, FALL), pane: make(VSPOT, FPANE), bird: make(VSPOT, FBIRD), leaf: make(VSPOT, FLEAF), glow: make(VSPOT, FGLOW), lamp: make(VSPOT, FLAMP), smoke: make(VSPOT, FSMOKE) }; stage = 1; return false; }
    if (stage === 1) { const A = Object.values(P); if (par && !A.every((p) => gl.getProgramParameter(p, par.COMPLETION_STATUS_KHR))) return false; for (const p of A) { if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { stage = 9; return null; } names(p); } stage = 2; return false; }
    if (stage === 2) { const NS = 512; if (!noise) { noise = tex(NS, NS, gl.RGBA8, true, gl.REPEAT); nf = into(noise); } flat(); gl.bindFramebuffer(gl.FRAMEBUFFER, nf); gl.viewport(0, 0, NS, NS); use(P.noise, { S: NS }); strip(row++, 16, NS, NS); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.depthMask(true); if (row < 16) return false; gl.deleteFramebuffer(nf); gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, noise); gl.generateMipmap(gl.TEXTURE_2D); stage = 3; }
    return stage === 9 ? null : true;
  }
  // the net the plate hangs on
  const GX = 20, GY = 26, net = [], nb = gl.createBuffer(), nv = gl.createVertexArray(); for (let y = 0; y < GY; y++) for (let x = 0; x < GX; x++) { const f = (i, j) => [(x + i) / GX * 2 - 1, (y + j) / GY * 2 - 1]; net.push(...f(0, 0), ...f(1, 0), ...f(1, 1), ...f(0, 0), ...f(1, 1), ...f(0, 1)); }
  gl.bindVertexArray(nv); gl.bindBuffer(gl.ARRAY_BUFFER, nb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(net), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null);
  // the small squares
  const N = 64, D = new Float32Array(N * 8), ib = gl.createBuffer(), qb = gl.createBuffer(), va = gl.createVertexArray(); gl.bindVertexArray(va);
  gl.bindBuffer(gl.ARRAY_BUFFER, qb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferData(gl.ARRAY_BUFFER, D.byteLength, gl.DYNAMIC_DRAW); for (const i of [1, 2]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, (i - 1) * 16); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null);
  let m = 0, from = 0; const todo = [], put = (x, y, w, h, a, b, c, d) => { if (m >= N) return; const k = m++ * 8; D[k] = x; D[k + 1] = y; D[k + 2] = w; D[k + 3] = h; D[k + 4] = a; D[k + 5] = b; D[k + 6] = c; D[k + 7] = d; };
  const spots = (p, v, A = gl.SRC_ALPHA, B = gl.ONE_MINUS_SRC_ALPHA) => { if (m > from) todo.push([p, v, A, B, from, m - from]); from = m; };
  const lay = () => { gl.enable(gl.BLEND); gl.bindVertexArray(va); gl.bindBuffer(gl.ARRAY_BUFFER, ib); for (const [p, v, A, B, f, n] of todo) { gl.blendFunc(A, B); use(p, v); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, f * 32); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 32, f * 32 + 16); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); } gl.disable(gl.BLEND); };
  // the sheets it draws on: the plate (smooth edges, then one texture), the sky
  const S = { w: 0, h: 0, k: 0, few: false, all: true, soft: 0, sky: null }, max = Math.min(4, gl.getParameter(gl.MAX_SAMPLES)), ms = gl.createFramebuffer(), rc = gl.createRenderbuffer(), rd = gl.createRenderbuffer();
  function size(w, h, up) {
    if (S.w === w && S.h === h && S.up === up) return true; S.up = up; S.all = true; if (S.plate) { gl.deleteTexture(S.plate); gl.deleteTexture(S.air); gl.deleteFramebuffer(S.pf); gl.deleteFramebuffer(S.af); }
    for (const [b, f, a] of [[rc, gl.RGBA8, gl.COLOR_ATTACHMENT0], [rd, gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]]) { gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, max, f, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, ms); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, a, gl.RENDERBUFFER, b); }
    const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; S.w = w; S.h = h; S.plate = tex(w, h, gl.RGBA8); S.pf = into(S.plate); S.no = null; S.aw = Math.ceil(w / up); S.ah = Math.ceil(h / up); S.air = tex(S.aw, S.ah, gl.RGB10_A2); S.af = into(S.air); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return ok;
  }
  /** the finished drawing becomes the plate */
  function keep() { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, ms); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, S.pf); gl.blitFramebuffer(0, 0, S.w, S.h, 0, 0, S.w, S.h, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]); gl.bindFramebuffer(gl.FRAMEBUFFER, null); S.all = true; }
  /** the plate as it is, on the screen */
  function show() { flat(); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, S.w, S.h); bind(S.plate); use(plain, { TP: 7 }); fill(); gl.bindVertexArray(null); gl.depthMask(true); gl.activeTexture(gl.TEXTURE0); S.all = true; }
  /** the sky of this set of pictures without the town, made once, at half the size: it only says how much lighter or darker. A strip a call; null until it is done */
  function clean(set, back, cam, wide, day) {
    const V = viewOf(wide), w = V.w >> 1, h = V.h >> 1, N = 12; flat(); let c = set.wip; if (!c) { c = set.wip = { i: 0, a: tex(w, h, gl.RGBA8, true), b: tex(w, h, gl.RGBA8) }; const f = into(c.a); gl.viewport(0, 0, w, h); bind(back); use(P.cut, { TK: 7, R: [w, h], WN: cam.back, DAY: day, BEL: V.bel, TR: V.tr, TIP: V.tips.slice(0, 4).map((x) => x / V.w), TIP5: V.tips[4] / V.w }); fill();
      gl.deleteFramebuffer(f); bind(c.a); gl.generateMipmap(gl.TEXTURE_2D); c.f = into(c.b); }
    else { gl.bindFramebuffer(gl.FRAMEBUFFER, c.f); gl.viewport(0, 0, w, h); bind(c.a); use(P.fill, { TK: 7, R: [w, h] }); strip(c.i++, N, w, h); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.depthMask(true); if (c.i < N) return null; gl.deleteFramebuffer(c.f); gl.deleteTexture(c.a); set.wip = null; return c.b;
  }
  // ---------------------------------------------------------------------------------------------- what happens by itself, and when
  const R = Math.random, flock = { at: 7, of: 0, n: 0 }, gust = { at: 4, n: 0 }, town = { at: 2, wide: null, lv: [], to: [] };
  const birds = Array.from({ length: 9 }, () => ({})), leaves = Array.from({ length: 5 }, () => ({ on: 0 }));
  const wob = (t, s) => .5 * Math.sin(t * 5.3 + s) + .3 * Math.sin(t * 8.9 + s * 2.3) + .35 * Math.sin(t * 1.7 + s * 1.3) + .2 * Math.sin(t * 13.7 + s * .7);      // a flame: uneven, never the same twice
  let last = 0;
  /** one frame. v: {t, w, h (points), q (pixels a point), cam, wide, c (the camera of the plate), day, hour, rain, snow, sky (clean), SC, FD, LD, hx, home, win, top (where the free sky begins, for the birds)}; rain() draws the weather in front; few: only the smoke and the lights (a slow device); quick: the house itself moves */
  function frame(v, rain, quick, few) {
    const { t, w, h, q, c, day } = v, dt = Math.min(.1, Math.max(0, t - last)); last = t; const up = S.up, W = S.w, H = S.h, storm = Math.max(v.rain, v.snow * .8), late = Math.min(1, Math.max(0, (v.hour - .58) / .42)) * (1 - day), V = viewOf(v.wide), unit = c.unit, R2 = [W, H], C = [w, h], hy = c.oy, SV = [v.hx * q, H - c.oy * q, c.k * q, 0];
    const see = (p) => { const M = c.VP, a = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15]; return [((M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / a * .5 + .5) * w, (.5 - (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / a * .5) * h]; };
    const at = (x, y) => [v.hx + (v.cam.back[0] + x / V.w * (v.cam.back[1] - v.cam.back[0])) * c.k, c.oy - (v.cam.back[3] - y / V.h * (v.cam.back[3] - v.cam.back[2])) * c.k], px = c.k * (v.cam.back[1] - v.cam.back[0]) / V.w;
    // it comes in softly over three seconds: nothing in the sky may jump when it starts, or when he changes the light
    if (v.sky !== S.sky) { S.sky = v.sky; S.soft = 0; } const soft = S.soft < 1, IN = S.soft * S.soft * (3 - 2 * S.soft); S.soft = Math.min(1, S.soft + dt / 3);
    flat(); if (few !== S.few) { S.few = few; S.all = true; if (few) { flock.n = 0; for (const l of leaves) l.on = 0; } } if (!few || S.all || S.T == null) S.T = t;
    // the sky, small (up: screen pixels for one of its own) and only as far down as it goes; every other time while the house itself is being drawn (quick)
    if (S.no !== S.air || soft || (!few && (!quick || (S.turn = !S.turn)))) { const y0 = S.y0 = Math.max(0, Math.floor((H - c.oy * q - 4) / up)); S.no = S.air; gl.bindFramebuffer(gl.FRAMEBUFFER, S.af); gl.viewport(0, 0, S.aw, S.ah - y0 + 1); bind(v.sky, noise);
      use(P.air, { TC: 7, TN: 8, SV, WN: v.cam.back, SC: v.SC, T: t % 3600 + 40, DAY: day, STORM: storm, UP: up, Y0: y0 * up, IN }); fill(); }
    m = from = 0; todo.length = 0; const spot = [];      // spot: what is painted again this time, in points: left, top, right, bottom
    // windows: far ones go dark or light up now and then, the near ones and the bell towers glimmer
    if (day < .5) {
      if (town.wide !== v.wide) { town.wide = v.wide; town.lv = V.on.map(() => (R() < .28 ? 0 : 1)); town.to = town.lv.slice(); }
      if (t > town.at) { town.at = t + 1.8 + R() * 4.5; const i = Math.floor(R() * V.on.length); town.to[i] = town.to[i] ? 0 : 1; }
      V.on.forEach((o, i) => { const d = town.to[i] - town.lv[i]; if (d) town.lv[i] = Math.abs(d) < .02 ? town.to[i] : town.lv[i] + d * (1 - Math.exp(-dt * 11)); const [x, y] = at(o[0], o[1]), z = o[2] * px * 1.25; put(x, y, z, z * 1.5, 0, 1 + (town.lv[i] - 1) * IN, 1, .17 * (1 - .5 * late)); });
      V.bells.forEach((o, i) => { const [x, y] = at(o[0], o[1]), z = o[2] * px * 1.3; put(x, y, z, z, 0, 1 + (.10 * wob(t, i * 4.1) - .12) * IN, 2, 0); });
      for (let i = 0; i < panes.length; i++) { if (!v.home && i !== v.win) continue; const [x, y, z, pw, ph] = panes[i], a = see([x, y, z]), b = see([x + pw, y + ph, z]); const X = (a[0] + b[0]) / 2, Y = (a[1] + b[1]) / 2, w2 = Math.abs(b[0] - a[0]) / 2 + 1, h2 = Math.abs(b[1] - a[1]) / 2 + 2; put(X, Y, w2, h2, 0, 1 + (.06 + .085 * wob(t, i * 2.9 + 1)) * IN, 0, 0); spot.push([X - w2, Y - h2, X + w2, Y + h2]); }
      spots(P.pane, { C, TP: 7, R: R2 }, gl.DST_COLOR, gl.SRC_ALPHA);
    }
    // the lamp by the door
    { const a = see(lamp), foot = 1 - Math.min(1, Math.max(0, ((c.oy - a[1]) / c.k - v.FD[0]) / (v.FD[1] - v.FD[0]))), f = (1 - day * .9) * (1 + .07 * wob(t, .4));
      if (foot > .02) { if (day < .5) { const g = unit * 1.75, y = a[1] + unit * .1; put(a[0], y, g, unit * 1.9, 0, f * foot * 1.5 * IN, 0, 0); spots(P.glow, { C, TP: 7, R: R2 }, gl.ONE_MINUS_DST_COLOR, gl.ONE); spot.push([a[0] - g, y - unit * 1.9, a[0] + g, y + unit * 1.9]); }
        put(a[0], a[1], unit * .15, unit * -.24, 0, Math.max(0, Math.min(1, f)) * (1 - day), day, foot * IN); spots(P.lamp, { C }); } }
    // a flock, every half minute or so, far away and behind everything that stands
    if (t > flock.at && !flock.n && !few) { flock.n = 5 + Math.floor(R() * 4); flock.t0 = t; flock.of = v.wide ? 17 : 13; flock.y = R(); for (let i = 0; i < flock.n; i++) { const b = birds[i], row = Math.ceil(i / 2), sd = i % 2 ? 1 : -1; b.x = row * (2.3 + R() * .8); b.y = sd * row * (1. + R() * .5) + R() * .7; b.p = R() * 6.3; b.f = 15.5 + R() * 4; b.s = .85 + R() * .3; } }
    if (flock.n) { const k = (t - flock.t0) / flock.of; if (k >= 1 || storm > .5) { flock.n = 0; flock.at = t + 17 + R() * 20; } else {
      // on a computer: over the ridge, past the chimney, and away over the spires, never as far as his words; on a phone: across the strip of sky over the town
      const x0 = v.wide ? w + 60 : w + 70, y0_ = v.wide ? see(flue)[1] + unit * (.3 + .6 * flock.y) : v.top + 20, x1 = v.wide ? v.hx + (V.bel[0] + .03) * c.k : -90, y1 = v.wide ? hy - .170 * c.k : hy - .075 * c.k, z0 = v.wide ? 7.2 : 5, z1 = v.wide ? 2.7 : 3.6, e = 1 - Math.pow(1 - k, v.wide ? 1.35 : 1.08), z = z0 + (z1 - z0) * e, al = Math.min(1, k * 12, (1 - k) * (v.wide ? 4 : 12));
      for (let i = 0; i < flock.n; i++) { const b = birds[i], g = .5 + .5 * Math.sin(t * .9 + b.p * 2); put(x0 + (x1 - x0) * e + b.x * z * 1.9 + Math.sin(t * .8 + b.p) * z * .5, y0_ + (y1 - y0_) * e * e + b.y * z * 1.25 + Math.sin(t * 1.3 + b.p) * z * .35, z * b.s, -z * b.s, -.10, g > .22 ? t * b.f + b.p : .45, al, 0); }
      spots(P.bird, { C, TP: 7, R: R2, INK: day > .5 ? [.20, .25, .34] : [.085 - .05 * late, .06 - .02 * late, .09] }); } }
    // smoke from the chimney, over the sky. The further it gets the thinner it is
    { const a = see(flue), room = a[1] / unit, rise = Math.max(.34, Math.min(.92, .36 * (v.wide ? room : Math.min(room, (a[1] - v.top + 34) / unit)))), zx = 10.5, zy = Math.max(1.4, Math.min(room + .3, v.wide ? 4 : 5)), K = (x, n, g) => x.map((y, i) => (y + (n[i] - y) * late) * (1 - storm) + g[i] * storm);
      const X = a[0] - (zx / 2 - .9) * unit, Y = a[1] - (zy / 2 - .12) * unit, w2 = zx / 2 * unit, h2 = zy / 2 * unit; put(X, Y, w2, -h2, 0, unit, 0, 0); spot.push(few ? [X - w2, Y - h2, X + w2, Y + h2] : [0, 0, w, Math.max(hy + V.low * c.k, Y + h2)]);
      spots(P.smoke, { C, TP: 7, TN: 9, R: R2, Z: [zx, zy], T: t % 3600, RISE: rise, AM: IN * (day > .5 ? .80 : .74) * (1 - .35 * storm), A: day > .5 ? [.62, .67, .75] : K([.37, .32, .38], [.15, .165, .25], [.20, .21, .24]), B: day > .5 ? [.97, .98, 1] : K([.94, .72, .69], [.44, .42, .53], [.50, .50, .55]) }); }
    // leaves: a gust carries a few past the house
    if (t > gust.at && !few) { gust.at = t + 6 + R() * 9; const n = 2 + Math.floor(R() * 3); for (let i = 0, k = 0; i < leaves.length && k < n; i++) { const l = leaves[i]; if (l.on) continue; k++; l.on = 1; l.t = t + R() * 1.6; l.y = v.wide ? h * (.52 + R() * .30) : hy + (h - hy) * (.10 + R() * .55); l.v = (v.wide ? 120 : 62) * (.8 + R() * .5); l.a = R() * 6.3; l.r = 1.6 + R() * 2.4; l.z = (v.wide ? 5.6 : 3.9) * (.8 + R() * .5); l.c = R(); l.up = 12 + R() * 26; } }
    for (const l of leaves) { if (!l.on || t < l.t) continue; const k = t - l.t, x = w + 16 - l.v * (k + .28 * Math.sin(k * 1.7 + l.a)), y = l.y - l.up * Math.sin(k * 1.15 + l.a) - 9 * Math.sin(k * 2.9 + l.a * 2) + 7 * k, end = v.wide ? v.hx + (V.bel[0]) * c.k : -20, al = Math.min(1, (x - end) / 60, (h - 30 - y) / 40); const z = l.z * 1.5 + 2, o = l.o || [x, y]; l.o = [x, y]; spot.push([Math.min(x, o[0]) - z, Math.min(y, o[1]) - z, Math.max(x, o[0]) + z, Math.max(y, o[1]) + z]); if (x < end || y > h - 30) { l.on = 0; l.o = null; continue; } put(x, y, l.z, l.z, l.a + k * l.r + Math.sin(k * 3.1 + l.a) * .8, Math.cos(k * l.r * 1.9 + l.a), Math.max(0, al), l.c); }
    spots(P.leaf, { C, LC: day > .5 ? [1.15 - .35 * storm, 1.25, 1.15] : [(1.25 - .6 * late) * (1 - .45 * storm), 1 - .4 * late, 1.02] });
    // on the screen: the plate with all that in it, where something changed since the last time. Everything, when the house moved, when it rains, and every fourth time
    gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D, 0, m * 8); const all = S.all || quick || rain || soft || (!few && (S.k = (S.k + 1) % 4) === 0), parts = [], hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]; S.all = false;
    if (all) parts.push([0, 0, W, H]); else for (const o of spot) { let n = [Math.max(0, Math.floor(o[0] * q)), Math.max(0, Math.floor(o[1] * q)), Math.min(W, Math.ceil(o[2] * q)), Math.min(H, Math.ceil(o[3] * q))]; if (n[2] <= n[0] || n[3] <= n[1]) continue;
      for (let i = 0; i < parts.length; i++) if (hit(parts[i], n)) { const z = parts.splice(i, 1)[0]; n = [Math.min(n[0], z[0]), Math.min(n[1], z[1]), Math.max(n[2], z[2]), Math.max(n[3], z[3])]; i = -1; } parts.push(n); }      // two that touch become one: nothing is laid on twice
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); bind(S.plate, S.air, noise); if (!all) gl.enable(gl.SCISSOR_TEST);
    use(P.all, { TP: 7, TA: 8, TN: 9, SV, FD: v.FD, LD: v.LD, AIR: [1 / up / S.aw, 1 / up / S.ah, 0, -S.y0 / S.ah], TR: V.tr, R: R2, T: S.T % 3600, DAY: day, U: q, STORM: storm, IN });
    for (const a of parts) { if (!all) gl.scissor(a[0], H - a[3], a[2] - a[0], a[3] - a[1]); const r0 = Math.max(0, Math.floor((H - a[3]) / H * GY)), r1 = Math.min(GY, Math.ceil((H - a[1]) / H * GY)); gl.useProgram(P.all); gl.bindVertexArray(nv); gl.drawArrays(gl.TRIANGLES, r0 * GX * 6, (r1 - r0) * GX * 6); lay(); }
    gl.disable(gl.SCISSOR_TEST); if (rain) rain(); S.px = parts.reduce((n, a) => n + (a[2] - a[0]) * (a[3] - a[1]), 0) / (W * H);
    gl.bindVertexArray(null); gl.disable(gl.BLEND); gl.depthMask(true); gl.activeTexture(gl.TEXTURE0);
  }
  return { size, keep, show, warm, clean, frame, S, get into() { return ms; } };
}
