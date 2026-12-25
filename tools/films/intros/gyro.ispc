// JARVIS: six machined rings on their own axes, and a glass core with a slow storm of light inside.
#define W_gyro
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
static inline f3 rot(uniform const Par &w,uniform int i,float u,f3 p){ // world -> ring, between the shutter's two ends
  uniform const float * uniform a=K_ma; uniform const float * uniform b=K_mb; uniform int o=i*9; float m[9]; for(uniform int j=0;j<9;j++) m[j]=mixf(a[o+j],b[o+j],u);
  return mk(m[0]*p.x+m[1]*p.y+m[2]*p.z,m[3]*p.x+m[4]*p.y+m[5]*p.z,m[6]*p.x+m[7]*p.y+m[8]*p.z);
}
static inline f3 rotT(uniform const Par &w,uniform int i,float u,f3 p){ uniform const float * uniform a=K_ma; uniform const float * uniform b=K_mb; uniform int o=i*9; float m[9]; for(uniform int j=0;j<9;j++) m[j]=mixf(a[o+j],b[o+j],u);
  return norm3(mk(m[0]*p.x+m[3]*p.y+m[6]*p.z,m[1]*p.x+m[4]*p.y+m[7]*p.z,m[2]*p.x+m[5]*p.y+m[8]*p.z)); }
static uniform const float HR[6]={.055f,.10f,.050f,.125f,.045f,.085f};
static uniform const float HZ[6]={.13f,.065f,.17f,.085f,.10f,.20f}; // radial and axial half size
static inline float prof(uniform const Par &w,uniform int i,f3 q){ // the ring's section: a rounded bar with a milled channel
  float r=sqrt(q.x*q.x+q.y*q.y)-K_rr[i],z=abs(q.z); float a=abs(r)-HR[i]+.018f,b=z-HZ[i]+.018f; float d=sqrt(sq(max(a,0.f))+sq(max(b,0.f)))+min(max(a,b),0.f)-.018f;
  float g=max(abs(r)-HR[i]*.28f,HZ[i]-.022f-z),g2=max(z-HZ[i]*.20f,HR[i]-.018f-r); return max(d,-min(g,g2)*1.f); // channel on both flats and on the rim
}
struct Hit { float t; int k; f3 q; f3 n; };
static bool march(uniform const Par &w,f3 o,f3 d,float u,uniform int N,float tmax,Hit &h){
  // each ring lives in a thin spherical shell and a slab: walk it alone, keep the nearest
  h.t=tmax; h.k=-1;
  for(uniform int i=0;i<6;i++){
    f3 O=rot(w,i,u,o),D=rot(w,i,u,d); uniform float R=K_rr[i]+HR[i]+.01f,zz=HZ[i]+.01f; 
    float b=O.x*D.x+O.y*D.y,a=max(D.x*D.x+D.y*D.y,1e-6f),c=O.x*O.x+O.y*O.y-R*R,q=b*b-a*c; if(q<=0) continue; q=sqrt(q); float t0=(-b-q)/a,t1=(-b+q)/a; float iz=safeinv(D.z),z0=(-zz-O.z)*iz,z1=(zz-O.z)*iz; t0=max(max(t0,min(z0,z1)),1e-3f); t1=min(min(t1,max(z0,z1)),h.t); if(t0>=t1) continue;
    float t=t0; bool hit=false; for(uniform int s=0;s<N;s++){ float dd=prof(w,i,O+D*t); if(dd<.0007f){hit=true;break;} t+=max(dd*.92f,.0009f); if(t>t1) break; }
    if(hit&&t<h.t){ h.t=t;h.k=i;h.q=O+D*t; }
  }
  return h.k>=0;
}
static f3 env(uniform const Par &w,f3 d){ // two tall soft boxes, a thin top light, turning slowly
  float c=cos(K_envr),s=sin(K_envr); f3 e=mk(d.x*c-d.z*s,d.y,d.x*s+d.z*c);
  float a=gauss((e.x-.62f)/.11f)*sstep(-.55f,-.1f,e.y)*sstep(.98f,.5f,e.y),b=gauss((e.x+.70f)/.07f)*sstep(-.8f,-.2f,e.y)*sstep(.9f,.4f,e.y),t=gauss((e.y-.80f)/.10f);
  return (mk(.62f,.80f,1.f)*(2.6f*a)+K_vio*(2.2f*b)+mk(.35f,.55f,1.f)*(1.0f*t)+mk(.004f,.007f,.016f)*(1+e.y))*K_env;
}
static f3 plasma(uniform const Par &w,f3 o,f3 d,float len,float j){ // light folding inside the core
  f3 c=mk(0,0,0); uniform const int N=22; uniform float R=K_orad; float ds=len/N; uniform float tm=w.time,tau=K_loop>0?2*PI*tm/K_loop:0.f,cr=K_loop*.0875f; uniform float o1=K_loop>0?cr*sin(tau):tm*.55f,z1=K_loop>0?cr*cos(tau):0.f,o2=K_loop>0?cr*1.27f*cos(tau+1):tm*.7f,z2=K_loop>0?cr*1.27f*sin(tau+1):0.f,tw0=K_loop>0?tau:tm*.9f; /* loop > 0: the storm comes back to its first picture after that many seconds */ for(uniform int i=0;i<N;i++){ f3 p=(o+d*((i+j)*ds))*(1/R); float r=length_(p),tw=r*2.2f-tw0,cs=cos(tw),sn=sin(tw); f3 q=mk(p.x*cs-p.z*sn,p.y,p.x*sn+p.z*cs);
    f3 v=q*2.6f; float n1=vnoise(v+mk(0,o1,3+z1)),n2=vnoise(v*2.1f+mk(n1*2.2f,-o2,n1+z2)); if(K_loop>0){ f3 u=v*1.75f+mk(n1*2.2f,-o2,n1+z2),g1=mk(.36f*u.x+.48f*u.y-.80f*u.z,-.80f*u.x+.60f*u.y,.48f*u.x+.64f*u.y+.60f*u.z),g2=mk(.60f*u.y+.80f*u.z,-.28f*u.x+.768f*u.y-.576f*u.z,-.96f*u.x-.224f*u.y+.168f*u.z)*1.7f; n2=.62f*vnoise(g1)+.38f*vnoise(g2+mk(7.3f,1.9f,4.1f)); } /* two turned grids: no square cells in the glass */ float f=1-abs(2*n2-1); f=f*f;f=f*f*f; float fall=sstep(1.f,.35f,r); c=c+(mix3(K_vio,K_ice,sat(n1*2.6f-.80f))*(f*9.f*fall*(.10f+.90f*sstep(.25f,.75f,n1))+.55f*fall*n2*n2)+mk(.30f,.62f,1.f)*(f*f*9.f*fall*n1)+mix3(K_ice,mk(1,1,1),.45f)*(.34f/(r*r*70+.10f)))*(ds/R); }
  return c*K_corep;
}
static f3 metal(uniform const Par &w,Hit &h,float u,f3 p,f3 rd,float pw,f3 &n,float &ref){
  uniform const int dummy=0; f3 c=mk(0,0,0); ref=1; f3 nl=mk(0,0,1); float r=sqrt(h.q.x*h.q.x+h.q.y*h.q.y),an=atan2(h.q.y,h.q.x);
  foreach_unique(i in h.k){ uniform int k=i; float e=.0012f; f3 q=h.q; float d0=prof(w,k,q); nl=norm3(mk(prof(w,k,q+mk(e,0,0))-d0,prof(w,k,q+mk(0,e,0))-d0,prof(w,k,q+mk(0,0,e))-d0));
    float rr=r-K_rr[k],z=abs(q.z); bool flat=abs(nl.z)>.7f; float chan=flat?gauss(rr/(HR[k]*.20f)):gauss(z/(HZ[k]*.14f)); bool inch=flat?(z<HZ[k]-.010f):(rr>0&&rr<HR[k]-.008f);
    uniform float nt=k==0?90.f:k==1?72.f:k==2?120.f:k==3?144.f:k==4?180.f:120.f; float tf=an*nt/(2*PI),tk=abs(fr1(tf)-.5f)*2,tw=max(.10f,pw*nt/(PI*r)*1.2f);  // graduations cut across the flats
    float cut=sstep(1-tw*2.2f,1-tw*.6f,tk)*min(1.f,.10f/tw); if(flat&&abs(rr)>HR[k]*.42f&&rr>0) ref*=1-.85f*cut; 
    float sw=fr1((an-K_sweep*(k%2==0?1.f:-1.f))/(2*PI)+k*.17f),run=.10f+.90f*pow(1-sw,3.f)+3.2f*exp(-sw*26); // light runs round the channel
    if(inch){ c=c+mix3(k==3?K_vio:K_ice,mk(.85f,.95f,1.f),.25f+.3f*exp(-sw*26))*(chan*K_lit[k]*3.4f*run); ref*=.25f; }
    float br=vnoise(mk(r*95.f,z*95.f,k*7.f)); nl=norm3(nl+mk(q.x,q.y,0)*((br-.5f)*.05f/r)); n=rotT(w,k,u,nl); }
  f3 L=-1.f*p; float d2=dot3(L,L); f3 l=L*rsqrt(d2),rf=refl3(rd,n); float nlg=max(0.f,dot3(n,l)); c=c+mix3(K_ice,K_vio,.30f)*(K_corep*(.30f*nlg+2.6f*pow(max(0.f,dot3(rf,l)),24))/(d2*1.2f+.2f)*.42f*ref);
  return c;
}
static f3 ball(uniform const Par &w,f3 o,f3 d,float t,float j,bool full,float u){
  f3 p=o+d*t,n=p*(1/K_orad); float ci=max(0.f,-dot3(d,n)),F=.04f+.96f*p5(1-ci),eta=.70f; f3 r=norm3(d*eta+n*(eta*ci-sqrt(max(0.f,1-eta*eta*(1-ci*ci))))); float len=max(0.f,-2*dot3(p,r));
  f3 c=plasma(w,p,r,len,j); f3 rf=refl3(d,n); f3 e=env(w,rf); if(full){ Hit h2; if(march(w,p+n*.004f,rf,u,40,6.f,h2)){ f3 n2; float rr; e=metal(w,h2,u,p+rf*h2.t,rf,.004f,n2,rr)+env(w,refl3(rf,n2))*(.5f*rr); } }
  return c+cap3(e,3.f)*F+K_ice*(p5(1-ci)*.35f*K_corep);
}
static float sph(f3 o,f3 d,float R){ float b=dot3(o,d),c=dot3(o,o)-R*R,q=b*b-c; if(q<=0) return 1e9f; q=-b-sqrt(q); return q>1e-3f?q:1e9f; }
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  Hit h; f3 c=mk(0,0,0); float ts=sph(q.o,q.d,K_orad); bool m=march(w,q.o,q.d,q.u,110,min(ts,60.f),h); t=60;
  if(m){ f3 p=q.o+q.d*h.t,n; float ref; t=h.t; c=metal(w,h,q.u,p,q.d,pix*h.t,n,ref); n=norm3(n+mk(q.r0-.5f,q.r1-.5f,fr1(q.r0+q.r1)-.5f)*.045f); f3 r=refl3(q.d,n); float F=.42f+.58f*p5(1-max(0.f,-dot3(q.d,n)));
    f3 e; Hit h2; f3 o2=p+n*.006f; float t2=sph(o2,r,K_orad); if(march(w,o2,r,q.u,44,min(t2,7.f),h2)){ f3 n2; float r2; e=metal(w,h2,q.u,o2+r*h2.t,r,pix*(h.t+h2.t),n2,r2)+env(w,refl3(r,n2))*(.45f*r2); } else if(t2<1e8f) e=ball(w,o2,r,t2,q.r1,false,q.u); else e=env(w,r);
    c=c+cap3(e,4.f)*mk(.62f,.70f,.86f)*(F*ref); }
  else if(ts<1e8f){ t=ts; c=ball(w,q.o,q.d,ts,q.r0,true,q.u); }
  float tc=-dot3(q.o,q.d),b2=max(0.f,dot3(q.o,q.o)-tc*tc); if(t>tc) c=c+mix3(K_ice,K_vio,.4f)*(K_corep*(.0045f/(b2+.10f))); return c; // the glow it leaves in the air
}
WORLD_LOOP(render)
