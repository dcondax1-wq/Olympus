// MONEY: one struck coin on a black mirror. A = the face relief (n x n, height), local axis z = the coin's axis.
#define W_coin
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
#define TH .092f
#define NR 132.f
struct Hit { float t; f3 q; int face; f3 X; f3 Z; f3 Y; };
static f3 env(uniform const Par &w,f3 d0,f3 p){ f3 d=norm3(d0+mk(p.x,p.y-1,p.z)*.42f); // the lamps stand close: they cross the metal as bands. studio: big soft box high left, a violet neon tube on the right, a cold travelling strip
  float a=sstep(.42f,.10f,abs(d.x+.45f))*sstep(.30f,.08f,abs(d.y-.62f)),n=gauss((d.x-.80f+.12f*d.y+.10f*p.y)/.040f)*sstep(-.1f,.1f,d.y)*sstep(.95f,.7f,d.y),s=gauss((d.x*.86f+d.y*.50f-K_strip)/.060f)*sstep(-.02f,.10f,d.y);
  float fr=sat(-d.z)*(.035f+.34f*sstep(.55f,2.3f,p.y-.35f*p.x)+2.3f*sstep(.14f,.62f,d.y+.5f*d.x)); 
  float bk=gauss((d.x+.86f)/.05f)*sstep(0.f,.15f,d.y); f3 c=mk(.74f,.82f,1.f)*(a*.75f*K_key)+K_vio*(n*5.f*K_neon)+mk(.82f,.90f,1.f)*(s*2.6f*K_key)+K_ice*(bk*1.6f*K_key);
  c=c+K_vio*(sat(-d.z)*K_neon*1.3f*gauss((d.x-.62f-.35f*d.y)/.07f)); return c+mk(.40f,.46f,.62f)*(fr*.62f*K_key*K_sx)+mk(.030f,.026f,.055f)*(K_key*(.35f+.65f*sstep(-.2f,.9f,d.y)));
}
static bool coin(uniform const Par &w,f3 o,f3 d,float u,Hit &h){
  float a=mixf(K_a0,K_a1,u); f3 Z=mk(sin(a)*cos(K_tilt),sin(K_tilt),cos(a)*cos(K_tilt)),X=norm3(mk(cos(a),0,-sin(a))),Y=cross3(Z,X); f3 O=o-mk(0,K_cy,0); f3 lo=mk(dot3(O,X),dot3(O,Y),dot3(O,Z)),ld=mk(dot3(d,X),dot3(d,Y),dot3(d,Z));
  h.X=X;h.Y=Y;h.Z=Z; float A=max(ld.x*ld.x+ld.y*ld.y,1e-9f),b=lo.x*ld.x+lo.y*ld.y,c=lo.x*lo.x+lo.y*lo.y-1,D=b*b-A*c; if(D<=0) return false; D=sqrt(D); float t0=(-b-D)/A,t1=(-b+D)/A,iz=safeinv(ld.z),z0=(-TH-lo.z)*iz,z1=(TH-lo.z)*iz,za=min(z0,z1); float tn=max(t0,za),tf=min(t1,max(z0,z1)); if(tn>=tf||tn<1e-3f) return false;
  h.t=tn;h.q=lo+ld*tn;h.face=za>t0?(ld.z<0?1:-1):0; return true;
}
static f3 nrm(uniform const Par &w,Hit &h,float pw,float &occ){ // the struck relief / the reeded edge
  f3 n; occ=1; if(h.face!=0){ uniform int N=w.nx; uniform float s=(N-1)*.5f; float x=(1-h.q.x*h.face)*s,y=(1-h.q.y)*s,e=max(1.f,pw*s*.8f); float gx=(bil(w.A,N,x+e,y)-bil(w.A,N,x-e,y))/(2*e),gy=(bil(w.A,N,x,y+e)-bil(w.A,N,x,y-e))/(2*e); uniform float k=K_relief; float r=sqrt(h.q.x*h.q.x+h.q.y*h.q.y);
      n=norm3(mk(gx*k*h.face,gy*k,h.face)); float bv=sat((r-.985f)/.015f); n=norm3(n+mk(h.q.x,h.q.y,0)*(bv*bv*1.2f)); occ=.55f+.45f*sat(bil(w.A,N,x,y)*1.4f+.25f); }
  else { float an=atan2(h.q.y,h.q.x),ph=an*NR,wd=pw*NR; float k=1.15f/(1+sq(wd*.55f)),sl=-sin(ph); float ez=sat((abs(h.q.z)-TH+.016f)/.016f); k*=1-ez; f3 r=mk(cos(an),sin(an),0),t=mk(-r.y,r.x,0); n=norm3(r+t*(sl*k)+mk(0,0,(h.q.z>0?1:-1)*ez*ez*1.3f)); occ=mixf(.75f+.25f*cos(ph),.8f,sat(wd*.5f)); if(ez>0) occ=1; }
  return norm3(h.X*n.x+h.Y*n.y+h.Z*n.z);
}
static f3 metalc(uniform const Par &w,Hit &h,f3 p,f3 rd,float pw,f3 j,uniform bool deep){
  float oc; f3 n=nrm(w,h,pw,oc); n=norm3(n+j*(h.face!=0?K_rough:.02f)); f3 r=refl3(rd,n); float F=p5(1-sat(-dot3(rd,n))); f3 tint=mix3(mk(.70f,.73f,.84f),mk(1,1,1),F),c;
  if(r.y<-1e-3f&&deep){ float tf=-p.y/r.y; f3 q=p+r*tf; f3 r2=mk(r.x,-r.y,r.z); c=env(w,r2,q)*(.05f+.6f*p5(1-abs(r.y)))+K_vio*(.010f*K_neon); } else c=env(w,r,p);
  return cap3(c,7.f)*tint*oc;
}
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  Hit h; f3 c=mk(0,0,0),j=mk(q.r0-.5f,q.r1-.5f,fr1(q.r0+q.r1*1.7f)-.5f); float tf=q.d.y<-1e-4f?-q.o.y/q.d.y:1e9f; t=80;
  if(coin(w,q.o,q.d,q.u,h)&&h.t<tf){ t=h.t; return metalc(w,h,q.o+q.d*t,q.d,pix*t,j,true); }
  if(tf<200){ t=tf; f3 p=q.o+q.d*t; p.y=1e-4f; float wv=.0022f; f3 n=norm3(mk(wv*sin(p.x*3.1f+p.z*1.7f+w.time)+j.x*.018f,1,wv*cos(p.z*2.7f-p.x*1.3f+w.time*.8f)+j.y*.018f)); f3 r=refl3(q.d,n); if(r.y<.002f) r=norm3(mk(r.x,.002f,r.z)); float F=.055f+.945f*p5(1-max(0.f,-dot3(q.d,n)));
    f3 e; if(coin(w,p,r,q.u,h)) e=metalc(w,h,p+r*h.t,r,pix*(t+h.t),j,false); else { { e=mk(0,0,0); }; } c=e*(F*.50f); float sh=length_(mk(p.x,0,p.z)); c=c*exp(-sq(t*.045f))*(1-.6f*exp(-sh*sh*30))+K_vio*(.0045f*K_neon*exp(-sq(p.x-1.6f)*.8f-sq(p.z)*.25f)); }
  return c;
}
WORLD_LOOP(render)
