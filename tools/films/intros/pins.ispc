// TRADING: a field of black glass pins. A = top height, B = light in the pin, D = light around it (blurred).
#define W_pins
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
struct Hit { float t; int id; f3 n; f3 l; int face; };
static f3 env(uniform const Par &w,f3 d){ // a studio above the field: one long cold strip, one violet edge
  float a=d.x*.55f-d.z*.83f,b=d.x*.83f+d.z*.55f; float s1=gauss((a-K_swp)/.075f)*sstep(.0f,.35f,d.y),s2=gauss((b+.62f)/.10f)*sstep(.05f,.4f,d.y),top=sstep(.55f,1.f,d.y);
  return (K_ice*(1.35f*s1)+K_vio*(.55f*s2)+mk(.16f,.24f,.42f)*(.20f*top)+mk(.004f,.008f,.018f))*K_env;
}
static bool field(uniform const Par &w,f3 o,f3 d,uniform int steps,Hit &h){
  uniform int nx=w.nx,nz=w.nz; f3 i=mk(safeinv(d.x),safeinv(d.y),safeinv(d.z)); float x0=-.5f*nx,z0=-.5f*nz; uniform float top=K_cell;
  float ax=(x0-o.x)*i.x,bx=(-x0-o.x)*i.x,az=(z0-o.z)*i.z,bz=(-z0-o.z)*i.z,ay=(-.6f-o.y)*i.y,by=(top-o.y)*i.y;
  float tn=max(max(max(min(ax,bx),min(az,bz)),min(ay,by)),0.f),tf=min(min(max(ax,bx),max(az,bz)),max(ay,by)); if(tn>=tf) return false;
  float px=o.x+d.x*(tn+1e-4f)-x0,pz=o.z+d.z*(tn+1e-4f)-z0; int ix=clamp((int)floor(px),0,nx-1),iz=clamp((int)floor(pz),0,nz-1),sx=d.x>0?1:-1,sz=d.z>0?1:-1;
  float dx=abs(i.x),dz=abs(i.z),ex=(ix+(d.x>0?1:0)+x0-o.x)*i.x,ez=(iz+(d.z>0?1:0)+z0-o.z)*i.z,tc=tn;
  for(uniform int s=0;s<steps;s++){
    if(tc>=tf) break; int id=iz*nx+ix; float yh=w.A[id],hw=.468f; float te=min(ex,ez),yin=o.y+d.y*tc,yout=o.y+d.y*te;
    if(min(yin,yout)<yh){
      float cx=x0+ix+.5f,cz=z0+iz+.5f,a1=(cx-hw-o.x)*i.x,b1=(cx+hw-o.x)*i.x,a3=(cz-hw-o.z)*i.z,b3=(cz+hw-o.z)*i.z,a2=(yh-o.y)*i.y,b2=(-9-o.y)*i.y;
      float nx_=min(a1,b1),nz_=min(a3,b3),ny_=min(a2,b2),n0=max(max(nx_,nz_),ny_),f0=min(min(max(a1,b1),max(a3,b3)),max(a2,b2));
      if(n0<f0&&n0>1e-3f){ h.t=n0;h.id=id;f3 p=o+d*n0;h.l=mk(p.x-cx,p.y-yh,p.z-cz); if(ny_>=nx_&&ny_>=nz_){h.n=mk(0,1,0);h.face=0;} else if(nx_>=nz_){h.n=mk(d.x>0?-1:1,0,0);h.face=1;} else {h.n=mk(0,0,d.z>0?-1:1);h.face=2;} return true; }
    }
    if(ex<ez){tc=ex;ex+=dx;ix+=sx;if(ix<0||ix>=nx)break;}else{tc=ez;ez+=dz;iz+=sz;if(iz<0||iz>=nz)break;}
  }
  h.t=tf; return false;
}
static f3 surf(uniform const Par &w,Hit &h,f3 p,f3 rd,float pw,f3 &n){
  float e=w.B[h.id],g=w.D[h.id]; f3 c=mk(0,0,0); n=h.n; float hw=.468f,bv=.075f;
  float ed=min(hw-abs(h.l.x),hw-abs(h.l.z)); if(h.face!=0) ed=min(h.face==1?hw-abs(h.l.z):hw-abs(h.l.x),-h.l.y);
  if(h.face==0){ float ax=sat((abs(h.l.x)-hw+bv)/bv),az=sat((abs(h.l.z)-hw+bv)/bv); n=norm3(mk((h.l.x>0?1:-1)*ax*ax,1,(h.l.z>0?1:-1)*az*az)); }
  else { float ay=sat((h.l.y+bv)/bv); n=norm3(h.n+mk(0,ay*ay,0)); }
  f3 hot=mix3(K_ice,mk(.70f,.90f,1.f),sat(e*.62f-.22f)); float ew=max(.022f,pw*.8f);
  if(h.face==0){ float r2=sq(h.l.x)+sq(h.l.z); c=c+hot*(e*(.55f+.9f*exp(-r2*9))); } else c=c+hot*(e*(.10f+1.3f*exp(h.l.y*1.5f)));  // light held in the glass
  c=c+hot*((e*1.1f+g*.10f)*gauss(ed/ew)*.022f/ew);                                                       // its cut edges
  float dy=max(p.y,0.f); if(h.face!=0) c=c+mix3(K_ice,K_vio,.35f)*((g*.55f+K_floorl)*exp(-dy*1.55f)*.55f);  // light rising from the gaps
  c=c+K_ice*(g*.012f*max(0.f,n.y));
  f3 L=K_head-p; float d2=dot3(L,L); f3 l=L*rsqrt(d2+1e-6f),r=refl3(rd,n); c=c+mix3(K_ice,mk(1,1,1),.4f)*(K_headp/(d2+.5f)*(.035f*max(0.f,dot3(n,l))+1.1f*pow(max(0.f,dot3(r,l)),70)));
  return c;
}
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  Hit h; f3 bg=K_haze; f3 c; if(field(w,q.o,q.d,230,h)){
    f3 p=q.o+q.d*h.t,n; float pw=pix*h.t; c=surf(w,h,p,q.d,pw,n); n=norm3(n+mk((q.r0-.5f)*.02f,0,(q.r1-.5f)*.02f)); f3 r=refl3(q.d,n); if(h.face==0&&r.y<.01f) r=norm3(mk(r.x,.01f,r.z));
    float F=.075f+.925f*p5(1-max(0.f,-dot3(q.d,n))); Hit h2; f3 c2; f3 p2=p+n*3e-3f; if(field(w,p2,r,36,h2)){ f3 n2,pp=p2+r*h2.t; c2=surf(w,h2,pp,r,pix*(h.t+h2.t),n2)+env(w,refl3(r,n2))*.06f; } else c2=env(w,r);
    c=c+cap3(c2,3.f)*F; t=h.t;
  } else { c=mk(0,0,0); t=190; }
  float T=exp(-sq(t*K_dens)); return c*T+bg*(1-T);
}
WORLD_LOOP(render)
