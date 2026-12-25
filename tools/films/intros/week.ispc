// PERSONAL: seven glass columns on black water; light stands in them like a drink of the day.
#define W_week
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
static uniform const float WALL=.66f,FOOT=.15f,HEAD=.10f; // cavity radius (share), solid glass foot and lid
struct Hit { float t; int i; f3 n; int cap; };
static inline float hit1(f3 o,f3 d,uniform float cx,uniform float cz,uniform float R,uniform float y0,uniform float y1,int &cap){ // a standing cylinder, seen from outside
  float ox=o.x-cx,oz=o.z-cz,a=max(d.x*d.x+d.z*d.z,1e-8f),b=ox*d.x+oz*d.z,c=ox*ox+oz*oz-R*R,q=b*b-a*c; cap=0; if(q<=0) return 1e9f; q=sqrt(q);
  float ta=(-b-q)/a,tb=(-b+q)/a,iy=safeinv(d.y),ya=(y0-o.y)*iy,yb=(y1-o.y)*iy,yn=min(ya,yb),yf=max(ya,yb),n0=max(ta,yn),f0=min(tb,yf); if(n0>=f0||n0<1e-3f) return 1e9f; if(yn>ta) cap=d.y<0?1:-1; return n0;
}
static bool cols(uniform const Par &w,f3 o,f3 d,int skip,Hit &h){ h.t=1e9f;h.i=-1;h.cap=0; for(uniform int k=0;k<7;k++){ int cp; float t=hit1(o,d,K_px[k],K_pz[k],K_rad,.0f,K_hc,cp); if(k!=skip&&t<h.t){h.t=t;h.i=k;h.cap=cp;} } return h.i>=0; }
static f3 env(uniform const Par &w,f3 d){ // the room: ONE tall key window on the right, a thin one beside it, a breath of light far left
  float a=atan2(d.x,-d.z)*(1/PI); // 0 = behind the camera
  float up=sstep(-.35f,.05f,d.y)*sstep(.97f,.55f,d.y);
  float s1=sstep(.060f,.036f,abs(a-K_swp-.30f)),s2=sstep(.014f,.007f,abs(a-K_swp-.405f)),s3=gauss((a-K_swp+.44f)/.030f),s4=gauss((a-.76f)/.055f),s5=gauss((a+.84f)/.045f),top=sstep(.45f,.95f,d.y);
  return (mk(.80f,.98f,1.f)*(3.4f*s1+1.5f*s2)+mk(.16f,.62f,.66f)*(.75f*s3)+mk(.30f,.86f,.86f)*(1.5f*s4+.45f*s5)+mk(.10f,.26f,.28f)*(.35f*top))*(up*K_env);
}
static f3 back(uniform const Par &w,f3 d){ float h=d.y; return (mk(.004f,.040f,.045f)*(.75f*exp(-abs(h)*6.5f))+mk(.05f,.34f,.35f)*(.30f*exp(-abs(h)*95.f))*(.35f+.65f*exp(-sq((d.x-.10f)*2.1f))))*K_haze+mk(.0008f,.0022f,.0028f); }
static inline float lvl(uniform const Par &w,int i){ return i==0?K_lev[0]:i==1?K_lev[1]:i==2?K_lev[2]:i==3?K_lev[3]:i==4?K_lev[4]:i==5?K_lev[5]:K_lev[6]; }
static inline float ampl(uniform const Par &w,int i){ return i==0?K_amp[0]:i==1?K_amp[1]:i==2?K_amp[2]:i==3?K_amp[3]:i==4?K_amp[4]:i==5?K_amp[5]:K_amp[6]; }
static inline float pxx(uniform const Par &w,int i){ return i==0?K_px[0]:i==1?K_px[1]:i==2?K_px[2]:i==3?K_px[3]:i==4?K_px[4]:i==5?K_px[5]:K_px[6]; }
static inline float pzz(uniform const Par &w,int i){ return i==0?K_pz[0]:i==1?K_pz[1]:i==2?K_pz[2]:i==3?K_pz[3]:i==4?K_pz[4]:i==5?K_pz[5]:K_pz[6]; }
static inline float y0c(){ return FOOT; }
static inline float ytop(uniform const Par &w,int i){ return FOOT+(K_hc-FOOT-HEAD)*lvl(w,i); }
static inline f3 ramp(float v){ return mix3(mk(.008f,.34f,.36f),mk(.030f,.86f,.70f),sstep(0.f,.70f,v)); } // deep teal at the foot, lighter above
static float fil(f3 q,float ph){ float n1=vnoise(mk(q.x*7.f,q.y*1.5f-ph,q.z*7.f)),n2=vnoise(mk(q.x*15.f+n1*3,q.y*3.1f-ph*1.7f,q.z*15.f)); float f=1-abs(2*n2-1); f=f*f; return f*f*f*(.35f+1.5f*n1); }
static f3 emit(uniform const Par &w,int i,f3 q){ // light at a point in the cavity; q = local
  float top=ytop(w,i),r=sqrt(q.x*q.x+q.z*q.z)/(K_rad*WALL),v=(q.y-FOOT)/(K_hc-FOOT-HEAD); float ins=sstep(top+.008f,top-.008f,q.y); f3 th=mk(0,0,0); if(i==0&&K_only>0){ float ph=q.y*2.1f+K_ph[0]*.35f,ph2=q.y*2.1f+K_ph[1]*.35f; float wx=mixf(sin(ph),sin(ph2),K_phk)*.012f,wz=mixf(cos(ph*1.3f),cos(ph2*1.3f),K_phk)*.012f; float r2=sq(q.x-wx)+sq(q.z-wz); th=mk(.45f,1.f,.90f)*(K_only*(9.f*exp(-r2*9000)+.35f*exp(-r2*420))*sstep(1.f,.55f,v)*sstep(-.02f,.03f,v)); } if(ins<=0||lvl(w,i)<.002f) return th;
  float dp=top-q.y; f3 k=q+mk(i*3.7f,i*5.1f,0); float f=mixf(fil(k,K_ph[0]),fil(k,K_ph[1]),K_phk);
  float core=exp(-r*r*3.4f),sf=exp(-dp*dp*900.f); f3 c=ramp(v)*(.24f+.42f*core)+mix3(ramp(v),mk(.80f,1.f,.97f),.45f)*(3.4f*f*(.25f+core))+mk(.70f,1.f,.95f)*(.16f*core*core+2.2f*sf);
  return c*(ampl(w,i)*ins*(.50f+.28f*sat(v)))+th;
}
static f3 flat(uniform const Par &w,int i,f3 p){ float top=ytop(w,i),v=(p.y-FOOT)/(K_hc-FOOT-HEAD); if(lvl(w,i)<.002f) return mk(0,0,0); return (ramp(v)*1.0f+mk(.4f,.7f,.66f)*.35f)*(ampl(w,i)*sstep(top+.03f,top-.03f,p.y)*sstep(FOOT-.02f,FOOT+.02f,p.y)); }
static f3 pools(uniform const Par &w,f3 p){ // light the columns lay on the water
  f3 c=mk(0,0,0); for(uniform int k=0;k<7;k++){ float dx=p.x-K_px[k],dz=p.z-K_pz[k],d2=dx*dx+dz*dz,L=K_lev[k]*(K_hc-FOOT-HEAD)+.05f; c=c+mk(.04f,.56f,.52f)*(K_amp[k]*sat(K_lev[k]*20)*L/((d2+.05f)*sqrt(d2+L*L+.05f))*.020f); } return c; }
static f3 far1(uniform const Par &w,f3 o,f3 d,int skip){ // what stands behind the glass, plainly
  Hit h; f3 c=back(w,d); bool hh=cols(w,o,d,skip,h); float tf=d.y<-1e-4f?-o.y/d.y:1e9f;
  if(hh&&h.t<tf){ f3 p=o+d*h.t; return c*.5f+flat(w,h.i,p); }
  if(tf<1e8f){ f3 p=o+d*tf; f3 r=mk(d.x,-d.y,d.z); Hit h2; f3 e=back(w,r); if(cols(w,p,r,skip,h2)) e=e*.5f+flat(w,h2.i,p+r*h2.t); f3 g=e*.45f+pools(w,p); float T=exp(-sq(tf*.075f)); return g*T+back(w,mk(d.x,0,d.z))*(1-T); }
  return c;
}
static inline bool refr(f3 d,f3 n,float eta,f3 &o){ float c=-dot3(d,n),k=1-eta*eta*(1-c*c); if(k<0){ o=refl3(d,n); return false; } o=norm3(d*eta+n*(eta*c-sqrt(k))); return true; }
static inline float exitc(f3 q,f3 d,float R){ float a=max(d.x*d.x+d.z*d.z,1e-8f),b=q.x*d.x+q.z*d.z,c=q.x*q.x+q.z*q.z-R*R; return (-b+sqrt(max(0.f,b*b-a*c)))/a; }
static inline float entc(f3 q,f3 d,float R){ float a=max(d.x*d.x+d.z*d.z,1e-8f),b=q.x*d.x+q.z*d.z,c=q.x*q.x+q.z*q.z-R*R,k=b*b-a*c; if(k<=0) return -1; return (-b-sqrt(k))/a; }
static inline float edge(uniform const Par &w,float y,float ew){ return gauss((y-K_hc+.010f)/ew)+gauss((y-.010f)/ew)*.9f+(gauss((y-K_hc+HEAD)/(ew*.7f))+gauss((y-FOOT)/(ew*.7f)))*.30f; } // the four cut rings
static f3 glass(uniform const Par &w,Hit &h,f3 p,f3 d,float pw,float j,uniform int N,bool deep){
  int i=h.i; f3 ce=mk(pxx(w,i),0,pzz(w,i)),q=p-ce; uniform float R=K_rad,ri=K_rad*WALL; f3 n=h.cap!=0?mk(0,h.cap,0):norm3(mk(q.x,0,q.z)); float bev=.034f;
  if(h.cap==0){ float e1=sat((q.y-K_hc+bev)/bev),e0=sat((bev-q.y)/bev); n=norm3(n+mk(0,e1*e1-e0*e0,0)); } else { float r=sqrt(q.x*q.x+q.z*q.z),e=sat((r-R+bev)/bev); n=norm3(n+mk(q.x,0,q.z)*(e*e/max(r,1e-3f))); }
  float ci=max(0.f,-dot3(d,n)),F=.045f+.955f*p5(1-ci); f3 r=refl3(d,n),e=env(w,r); if(deep){ Hit h2; if(cols(w,p+n*2e-3f,r,i,h2)) e=e*.35f+flat(w,h2.i,p+r*h2.t); }
  f3 c=cap3(e,5.f)*(min(1.f,F*2.0f)*K_gls); float ew=max(.0065f,pw*.75f); f3 key=norm3(mk(.80f,0,-.60f)); float side=.16f+.84f*sq(sat(.5f+.5f*dot3(n,key)));
  // the way through: up to four surfaces of thick glass, the cavity in the middle bends it once more
  f3 d1; refr(d,n,1/1.5f,d1); f3 em=mk(0,0,0),q2=q,out=d1; float thr=1,ring=0,len=0;
  for(uniform int b=0;b<4;b++){
    float ti=entc(q2,d1,ri); if(ti>1e-4f){ f3 a=q2+d1*ti; if(a.y>FOOT&&a.y<K_hc-HEAD){ f3 ni=norm3(mk(a.x,0,a.z)),d2; if(refr(d1,ni,1.5f/1.08f,d2)){ float L=exitc(a,d2,ri),iy=safeinv(d2.y),ly=max((FOOT-a.y)*iy,(K_hc-HEAD-a.y)*iy); L=max(0.f,min(L,ly));
        float ds=L/N; f3 g=mk(0,0,0); for(uniform int s=0;s<N;s++) g=g+emit(w,i,a+d2*((s+j)*ds)); em=em+g*(thr*ds/ri*.62f); ring+=thr*.35f*(gauss((a.y-FOOT)/(ew*1.2f))+gauss((a.y-K_hc+HEAD)/(ew*1.2f))); f3 bb=a+d2*L,nb=norm3(mk(-bb.x,0,-bb.z)),d3; if(!refr(d2,nb,1.08f/1.5f,d3)) d3=d2; q2=bb; d1=d3; } else { d1=d2; q2=a; thr*=.92f; } } }
    float ts=exitc(q2,d1,R),iy=safeinv(d1.y),tc=max(-q2.y*iy,(K_hc-q2.y)*iy); bool side_=ts<tc; float t3=max(0.f,min(ts,tc)); f3 x=q2+d1*t3,nx=side_?norm3(mk(-x.x,0,-x.z)):mk(0,x.y>K_hc*.5f?-1.f:1.f,0); len+=t3; ring+=side_?thr*.55f*edge(w,x.y,ew*1.3f):0.f; f3 o2; q2=x; if(refr(d1,nx,1.5f,o2)){ out=o2; break; } d1=o2; out=o2; thr*=.80f; }
  float tint=exp(-len*1.1f); f3 through=deep?far1(w,q2+ce+out*2e-3f,out,i):back(w,out); through=through+cap3(env(w,out),2.2f)*(.42f*K_gls); c=c+through*(mk(.62f,.90f,.88f)*(thr*tint*.92f))+em;
  // cut edges catch the key light; a lit day gives its own colour to them
  float top=ytop(w,i),on=sat(lvl(w,i)*20)*ampl(w,i),lit=on*lvl(w,i),wallg=sstep(top+.10f,top-.02f,q.y)*on; f3 rc=ramp(sat((q.y-FOOT)/K_hc));
  if(h.cap==0){ float rim=1-ci,r4=rim*rim*rim*rim; c=c+mk(.14f,.52f,.52f)*(K_gls*.60f*r4*side)+rc*(wallg*(.07f+.60f*rim*rim*rim)); float ed=edge(w,q.y,ew); c=c+(mk(.34f,.92f,.90f)*(.85f*K_gls*side)+rc*(lit*.6f))*((ed+ring)*min(1.f,.0085f/ew)); }
  else { float rr=sqrt(q.x*q.x+q.z*q.z); c=c+(mk(.34f,.92f,.90f)*(.8f*K_gls)+rc*(lit*.6f))*((gauss((rr-R+.008f)/ew)+ring)*min(1.f,.0085f/ew)); }
  return c;
}
static f3 caust(uniform const Par &w,f3 p){ // the key light bent by each column into a cusp on the water, toward us and to the left
  f3 c=mk(0,0,0); uniform float lx=-.42f,lz=-.907f; for(uniform int k=0;k<7;k++){ float dx=p.x-K_px[k],dz=p.z-K_pz[k],u=(dx*lx+dz*lz)/K_rad,v=(dx*-lz+dz*lx)/K_rad; if(u<.2f||u>9.f) continue; float f=3.1f,a=.80f*pow(max(0.f,1-u/f),1.5f),in_=sstep(.9f,1.25f,sqrt(u*u+v*v));
    float wd=.035f+.030f*u; float l=(gauss((v-a)/wd)+gauss((v+a)/wd))*(.50f/(1+.25f*u))+gauss((v)/(wd*.8f))*.9f*sstep(f*.72f,f*1.02f,u)*exp(-(u-f)*.42f)+.10f*sstep(1.05f,.6f,abs(v)/max(.15f,1-u*.10f))*exp(-u*.5f); float rp=.72f+.56f*vnoise(mk(p.x*16,1.5f,p.z*11));
    c=c+(mk(.20f,.62f,.58f)*(.34f*K_gls)+mk(.05f,.62f,.52f)*(.55f*K_amp[k]*K_lev[k]))*(l*rp*in_*exp(-u*.30f)*sstep(8.5f,4.f,u)*1.25f); } return c; }
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  Hit h; bool hh=cols(w,q.o,q.d,-1,h); float tf=q.d.y<-1e-5f?-q.o.y/q.d.y:1e9f; f3 c;
  if(hh&&h.t<tf){ t=h.t; c=glass(w,h,q.o+q.d*h.t,q.d,pix*h.t,q.r0,20,true); }
  else if(tf<1e8f){ t=tf; f3 p=q.o+q.d*tf; float fo=1/(1+tf*tf*.012f); float a1=vnoise(mk(p.x*5.5f,w.time*.0f+3,p.z*2.4f))-.5f,a2=vnoise(mk(p.x*13.f,7,p.z*5.f))-.5f; f3 n=norm3(mk((a1*.030f+a2*.012f)*K_rip*fo+(q.r0-.5f)*.007f,1,(a2*.030f+a1*.03f)*K_rip*fo+(q.r1-.5f)*.016f)); f3 r=refl3(q.d,n); r.y=max(r.y,.002f); r=norm3(r);
    float F=.10f+.90f*p5(1-max(0.f,-dot3(q.d,n))); F=.22f+.62f*F; Hit h2; f3 e; float fall=1; if(cols(w,p,r,-1,h2)){ f3 p2=p+r*h2.t; fall=.10f+.90f*exp(-p2.y*1.15f); e=glass(w,h2,p2,r,pix*(tf+h2.t)*2,q.r1,8,false); } else e=back(w,r); 
    c=cap3(e,1.0f)*(F*fall)+pools(w,p)+caust(w,p); float T=exp(-sq(tf*.030f)); c=c*T+back(w,q.d)*(1-T); }
  else { t=1e3f; c=back(w,q.d); }
  return c;
}
WORLD_LOOP(render)
