// PERSONAL: seven glass columns on black water; light stands in them like a drink of the day.
#define W_week
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
static uniform const float WALL=.70f,FOOT=.075f,HEAD=.035f; // cavity radius (share), solid glass foot and lid
struct Hit { float t; int i; f3 n; int cap; };
static inline float hit1(f3 o,f3 d,uniform float cx,uniform float cz,uniform float R,uniform float y0,uniform float y1,int &cap){ // a standing cylinder, seen from outside
  float ox=o.x-cx,oz=o.z-cz,a=max(d.x*d.x+d.z*d.z,1e-8f),b=ox*d.x+oz*d.z,c=ox*ox+oz*oz-R*R,q=b*b-a*c; cap=0; if(q<=0) return 1e9f; q=sqrt(q);
  float ta=(-b-q)/a,tb=(-b+q)/a,iy=safeinv(d.y),ya=(y0-o.y)*iy,yb=(y1-o.y)*iy,yn=min(ya,yb),yf=max(ya,yb),n0=max(ta,yn),f0=min(tb,yf); if(n0>=f0||n0<1e-3f) return 1e9f; if(yn>ta) cap=d.y<0?1:-1; return n0;
}
static bool cols(uniform const Par &w,f3 o,f3 d,int skip,Hit &h){ h.t=1e9f;h.i=-1;h.cap=0; for(uniform int k=0;k<7;k++){ int cp; float t=hit1(o,d,K_px[k],K_pz[k],K_rad,.0f,K_hc,cp); if(k!=skip&&t<h.t){h.t=t;h.i=k;h.cap=cp;} } return h.i>=0; }
static f3 env(uniform const Par &w,f3 d){ // the room: two tall cold windows and a deep blue one behind
  float a=atan2(d.x,-d.z)*(1/PI); // 0 = behind the camera
  float up=sstep(-.12f,.10f,d.y)*sstep(.97f,.55f,d.y);
  float s1=sstep(.052f,.040f,abs(a-K_swp-.245f)),s2=sstep(.018f,.011f,abs(a-K_swp-.345f)),s3=gauss((a-K_swp+.36f)/.055f),s4=gauss((abs(a)-.80f)/.06f);
  return (mk(.72f,.93f,1.f)*(2.6f*s1+1.3f*s2)+mk(.10f,.34f,1.f)*(2.4f*s3)+mk(.05f,.45f,.55f)*(.9f*s4))*(up*K_env);
}
static f3 back(uniform const Par &w,f3 d){ float h=d.y; return mk(.008f,.050f,.070f)*(K_haze*.8f*exp(-max(h,0.f)*7.5f))+mk(.0015f,.003f,.006f); }
static inline float lvl(uniform const Par &w,int i){ return i==0?K_lev[0]:i==1?K_lev[1]:i==2?K_lev[2]:i==3?K_lev[3]:i==4?K_lev[4]:i==5?K_lev[5]:K_lev[6]; }
static inline float ampl(uniform const Par &w,int i){ return i==0?K_amp[0]:i==1?K_amp[1]:i==2?K_amp[2]:i==3?K_amp[3]:i==4?K_amp[4]:i==5?K_amp[5]:K_amp[6]; }
static inline float pxx(uniform const Par &w,int i){ return i==0?K_px[0]:i==1?K_px[1]:i==2?K_px[2]:i==3?K_px[3]:i==4?K_px[4]:i==5?K_px[5]:K_px[6]; }
static inline float pzz(uniform const Par &w,int i){ return i==0?K_pz[0]:i==1?K_pz[1]:i==2?K_pz[2]:i==3?K_pz[3]:i==4?K_pz[4]:i==5?K_pz[5]:K_pz[6]; }
static inline float y0c(){ return FOOT; }
static inline float ytop(uniform const Par &w,int i){ return FOOT+(K_hc-FOOT-HEAD)*lvl(w,i); }
static inline f3 ramp(float v){ return mix3(mk(.020f,.13f,.95f),mk(.035f,.90f,.70f),sstep(0.f,.62f,v)); } // deep blue at the foot, sea green above
static float fil(f3 q,float ph){ float n1=vnoise(mk(q.x*7.f,q.y*1.5f-ph,q.z*7.f)),n2=vnoise(mk(q.x*15.f+n1*3,q.y*3.1f-ph*1.7f,q.z*15.f)); float f=1-abs(2*n2-1); f=f*f; return f*f*f*(.35f+1.5f*n1); }
static f3 emit(uniform const Par &w,int i,f3 q){ // light at a point in the cavity; q = local
  float top=ytop(w,i),r=sqrt(q.x*q.x+q.z*q.z)/(K_rad*WALL),v=(q.y-FOOT)/(K_hc-FOOT-HEAD); float ins=sstep(top+.008f,top-.008f,q.y); if(ins<=0) return mk(0,0,0);
  float dp=top-q.y; f3 k=q+mk(i*3.7f,i*5.1f,0); float f=mixf(fil(k,K_ph[0]),fil(k,K_ph[1]),K_phk);
  float core=exp(-r*r*3.4f),sf=exp(-dp*dp*900.f); f3 c=ramp(v)*(.24f+.42f*core)+mix3(ramp(v),mk(.80f,1.f,.97f),.45f)*(3.4f*f*(.25f+core))+mk(.70f,1.f,.95f)*(.16f*core*core+2.2f*sf);
  return c*(ampl(w,i)*ins);
}
static f3 flat(uniform const Par &w,int i,f3 p){ float top=ytop(w,i),v=(p.y-FOOT)/(K_hc-FOOT-HEAD); return (ramp(v)*1.0f+mk(.4f,.7f,.66f)*.35f)*(ampl(w,i)*sstep(top+.03f,top-.03f,p.y)*sstep(FOOT-.02f,FOOT+.02f,p.y)); }
static f3 pools(uniform const Par &w,f3 p){ // light the columns lay on the water
  f3 c=mk(0,0,0); for(uniform int k=0;k<7;k++){ float dx=p.x-K_px[k],dz=p.z-K_pz[k],d2=dx*dx+dz*dz,L=K_lev[k]*(K_hc-FOOT-HEAD)+.05f; c=c+mk(.05f,.52f,.66f)*(K_amp[k]*L/((d2+.05f)*sqrt(d2+L*L+.05f))*.020f); } return c; }
static f3 far1(uniform const Par &w,f3 o,f3 d,int skip){ // what stands behind the glass, plainly
  Hit h; f3 c=back(w,d); bool hh=cols(w,o,d,skip,h); float tf=d.y<-1e-4f?-o.y/d.y:1e9f;
  if(hh&&h.t<tf){ f3 p=o+d*h.t; return c*.5f+flat(w,h.i,p); }
  if(tf<1e8f){ f3 p=o+d*tf; f3 r=mk(d.x,-d.y,d.z); Hit h2; f3 e=back(w,r); if(cols(w,p,r,skip,h2)) e=e*.5f+flat(w,h2.i,p+r*h2.t); f3 g=e*.45f+pools(w,p); float T=exp(-sq(tf*.075f)); return g*T+back(w,mk(d.x,0,d.z))*(1-T); }
  return c;
}
static inline bool refr(f3 d,f3 n,float eta,f3 &o){ float c=-dot3(d,n),k=1-eta*eta*(1-c*c); if(k<0){ o=refl3(d,n); return false; } o=norm3(d*eta+n*(eta*c-sqrt(k))); return true; }
static inline float exitc(f3 q,f3 d,float R){ float a=max(d.x*d.x+d.z*d.z,1e-8f),b=q.x*d.x+q.z*d.z,c=q.x*q.x+q.z*q.z-R*R; return (-b+sqrt(max(0.f,b*b-a*c)))/a; }
static inline float entc(f3 q,f3 d,float R){ float a=max(d.x*d.x+d.z*d.z,1e-8f),b=q.x*d.x+q.z*d.z,c=q.x*q.x+q.z*q.z-R*R,k=b*b-a*c; if(k<=0) return -1; return (-b-sqrt(k))/a; }
static f3 glass(uniform const Par &w,Hit &h,f3 p,f3 d,float pw,float j,uniform int N,bool deep){
  int i=h.i; f3 ce=mk(pxx(w,i),0,pzz(w,i)),q=p-ce; uniform float R=K_rad,ri=K_rad*WALL; f3 n=h.cap!=0?mk(0,h.cap,0):norm3(mk(q.x,0,q.z)); float bev=.030f;
  if(h.cap==0){ float e1=sat((q.y-K_hc+bev)/bev),e0=sat((bev-q.y)/bev); n=norm3(n+mk(0,e1*e1-e0*e0,0)); } else { float r=sqrt(q.x*q.x+q.z*q.z),e=sat((r-R+bev)/bev); n=norm3(n+mk(q.x,0,q.z)*(e*e/max(r,1e-3f))); }
  float ci=max(0.f,-dot3(d,n)),F=.045f+.955f*p5(1-ci); f3 r=refl3(d,n),e=env(w,r); if(deep){ Hit h2; if(cols(w,p+n*2e-3f,r,i,h2)) e=e*.4f+flat(w,h2.i,p+r*h2.t); }
  f3 c=cap3(e,4.f)*(F*1.5f*K_gls);
  // through the glass
  f3 d1; refr(d,n,1/1.5f,d1); f3 at=mk(1,1,1); float len=0; f3 em=mk(0,0,0); float ti=entc(q,d1,ri); f3 out,q2=q; bool cav=false;
  if(ti>0){ f3 a=q+d1*ti; if(a.y>FOOT&&a.y<K_hc-HEAD){ cav=true; f3 ni=norm3(mk(a.x,0,a.z)),d2; refr(d1,ni,1.5f/1.33f,d2); float L=exitc(a,d2,ri),iy=safeinv(d2.y),ly=max((FOOT-a.y)*iy,(K_hc-HEAD-a.y)*iy); L=max(0.f,min(L,ly));
      float ds=L/N; for(uniform int s=0;s<N;s++) em=em+emit(w,i,a+d2*((s+j)*ds)); em=em*(ds/ri*.62f); f3 b=a+d2*L,nb=norm3(mk(-b.x,0,-b.z)),d3; if(!refr(d2,nb,1.33f/1.5f,d3)) d3=d2; len=ti; q2=b; d1=d3; } }
  float t3=exitc(q2,d1,R); f3 x=q2+d1*t3; len+=t3; x.y=clamp(x.y,0.f,K_hc); f3 nx=norm3(mk(-x.x,0,-x.z)); if(!refr(d1,nx,1.5f,out)) out=d1;
  if(deep) c=c+far1(w,x+ce+out*2e-3f,out,i)*(cav?.62f:.42f); else c=c+back(w,out)*.6f;
  c=c+em; // the wall carries some of the light along, the cut edges give it back
  float top=ytop(w,i),lit=ampl(w,i)*lvl(w,i); float wallg=sstep(top+.10f,top-.02f,q.y)*ampl(w,i); float ew=max(.010f,pw*.9f); f3 rc=ramp(sat((q.y-FOOT)/K_hc));
  if(h.cap==0){ float rim=1-ci; c=c+mk(.06f,.30f,.42f)*(K_gls*.34f*rim*rim*rim*rim)*sstep(0.f,.5f,q.y+.2f); c=c+rc*(wallg*(.10f+.80f*rim*rim*rim)); float ed=gauss((q.y-K_hc+.012f)/ew)+gauss((q.y-K_hc+HEAD+.006f)/(ew*.7f))*.45f+gauss((q.y-FOOT)/(ew*.8f))*.8f; c=c+(mk(.20f,.62f,.70f)*(.55f*K_gls*(.35f+ci))+rc*(lit*.55f))*(ed*.010f/ew)*(cav||q.y>K_hc-HEAD||q.y<FOOT+.02f?1.f:.7f);
    c=c+rc*(ampl(w,i)*.55f*exp(-sq((q.y-FOOT)/.07f))*sstep(.02f,.10f,lvl(w,i)+.05f)*sstep(-.02f,.02f,q.y)*.5f); }
  else c=c+rc*(lit*.35f);
  return c;
}
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  Hit h; bool hh=cols(w,q.o,q.d,-1,h); float tf=q.d.y<-1e-5f?-q.o.y/q.d.y:1e9f; f3 c;
  if(hh&&h.t<tf){ t=h.t; c=glass(w,h,q.o+q.d*h.t,q.d,pix*h.t,q.r0,20,true); }
  else if(tf<1e8f){ t=tf; f3 p=q.o+q.d*tf; float fo=1/(1+tf*tf*.012f); float a1=vnoise(mk(p.x*5.5f,w.time*.0f+3,p.z*2.4f))-.5f,a2=vnoise(mk(p.x*13.f,7,p.z*5.f))-.5f; f3 n=norm3(mk((a1*.030f+a2*.012f)*K_rip*fo+(q.r0-.5f)*.016f,1,(a2*.030f+a1*.03f)*K_rip*fo+(q.r1-.5f)*.055f)); f3 r=refl3(q.d,n); r.y=max(r.y,.002f); r=norm3(r);
    float F=.10f+.90f*p5(1-max(0.f,-dot3(q.d,n))); F=.22f+.62f*F; Hit h2; f3 e; float fall=1; if(cols(w,p,r,-1,h2)){ f3 p2=p+r*h2.t; fall=.10f+.90f*exp(-p2.y*1.15f); e=glass(w,h2,p2,r,pix*(tf+h2.t)*2,q.r1,8,false); } else e=back(w,r); 
    c=cap3(e,1.6f)*(F*fall)+pools(w,p); float T=exp(-sq(tf*.030f)); c=c*T+back(w,q.d)*(1-T); }
  else { t=1e3f; c=back(w,q.d); }
  return c;
}
WORLD_LOOP(render)
