// The black-liquid world: glass candles (real NQ bars) floating over a dark mirror, a spark, a liquid chrome core.
#include "lib.isph"
#include "params.isph"
struct Hit { float t; int k; f3 n; f3 loc; f3 hs; int c; float ls; };   // k: 0 sky, 1 floor, 2 candle, 3 wick, 4 core, 5 shard

static inline void slab(f3 o,f3 i,f3 h,float &tn,float &tf){
  f3 a=(-1.f*h-o)*i,b=(h-o)*i;
  tn=max(max(min(a.x,b.x),min(a.y,b.y)),min(a.z,b.z)); tf=min(min(max(a.x,b.x),max(a.y,b.y)),max(a.z,b.z));
}
static inline f3 boxn(f3 l,f3 h){ // face normal by the largest relative coordinate
  f3 q=mk(abs(l.x)/h.x,abs(l.y)/h.y,abs(l.z)/h.z);
  if(q.x>=q.y&&q.x>=q.z) return mk(l.x>0?1:-1,0,0); else if(q.y>=q.z) return mk(0,l.y>0?1:-1,0); else return mk(0,0,l.z>0?1:-1);
}
static f3 hazeCol(uniform const World &w,f3 ro,f3 rd){
  float up=abs(rd.y); f3 c=mk3(w.haze)*(0.10f+0.90f*exp(-up*w.hedge));
  if(w.oon!=0){ f3 d=norm3(mk3(w.oc)-ro); float a=max(0.f,1-dot3(d,rd)); c=c+mk3(w.ocol)*(w.hglow*(0.0022f/(a+0.010f)+0.006f*exp(-a*5))); }
  return c;
}
static f3 studio(uniform const World &w,f3 d){ // soft boxes only a reflection can see: they give the glass and the chrome their shape
  f3 c=mk(0,0,0);
  float s1=sstep(.18f,.05f,abs(d.x*.8f+d.z*.35f-.72f))*sstep(-.25f,.1f,d.y)*sstep(.98f,.6f,d.y);
  float s2=sstep(.12f,.03f,abs(d.x*.85f-d.z*.3f+.70f))*sstep(-.2f,.1f,d.y)*sstep(.95f,.55f,d.y);
  float s3=sstep(.80f,.97f,d.y);
  c=c+mk3(w.vio)*(.95f*s1)+mk3(w.ice)*(1.7f*s2)+mk(.62f,.74f,1.f)*(.62f*s3);
  return c*w.studio;
}
static void grid(uniform const World &w,f3 ro,f3 rd,float pix,uniform bool glow,Hit &h,f3 &air){
  f3 ir=mk(safeinv(rd.x),safeinv(rd.y),safeinv(rd.z));
  float ax=(w.x0-ro.x)*ir.x,bx=(w.x0+w.nx*w.cx-ro.x)*ir.x,ay=(-3-ro.y)*ir.y,by=(w.ymax-ro.y)*ir.y,az=(w.z0-ro.z)*ir.z,bz=(w.z0+w.nz*w.cz-ro.z)*ir.z;
  float tn=max(max(min(ax,bx),min(ay,by)),max(min(az,bz),0.f)),tf=min(min(max(ax,bx),max(ay,by)),min(max(az,bz),h.t));
  if(tn>=tf) return;
  float px=ro.x+rd.x*(tn+1e-4f)-w.x0,pz=ro.z+rd.z*(tn+1e-4f)-w.z0;
  int ix=clamp((int)floor(px/w.cx),0,w.nx-1),iz=clamp((int)floor(pz/w.cz),0,w.nz-1);
  int sx=rd.x>0?1:-1,sz=rd.z>0?1:-1;
  float dx=abs(w.cx*ir.x),dz=abs(w.cz*ir.z);
  float ex=((ix+(rd.x>0?1:0))*w.cx+w.x0-ro.x)*ir.x,ez=((iz+(rd.z>0?1:0))*w.cz+w.z0-ro.z)*ir.z,tc=tn;
  for(uniform int it=0;it<110;it++){
    if(tc>=tf||tc>=h.t) break;
    int id=iz*w.nx+ix; float yl=w.ylo[id];
    if(yl<90){
      float yh=w.yhi[id],wl=w.wlo[id],wh=w.whi[id],hw=w.hw[id];
      float ccx=w.x0+(ix+.5f)*w.cx,ccz=w.z0+(iz+.5f)*w.cz;
      f3 o=mk(ro.x-ccx,ro.y-(yl+yh)*.5f,ro.z-ccz),hs=mk(hw,(yh-yl)*.5f,hw); float a,b;
      slab(o,ir,hs,a,b);
      if(a<b&&a>1e-3f&&a<h.t){h.t=a;h.k=2;h.loc=o+rd*a;h.hs=hs;h.n=boxn(h.loc,hs);h.c=id;h.ls=1;}
      float ww0=.026f,ww=max(ww0,pix*tc*.75f);
      f3 o2=mk(ro.x-ccx,ro.y-(wl+wh)*.5f,ro.z-ccz),h2=mk(ww,max(.01f,(wh-wl)*.5f),ww);
      slab(o2,ir,h2,a,b);
      if(a<b&&a>1e-3f&&a<h.t){h.t=a;h.k=3;h.loc=o2+rd*a;h.hs=h2;h.n=mk(0,1,0);h.c=id;h.ls=ww0/ww;}
      if(glow){ // light of a lit candle hanging in the haze around it
        float l=w.lum[id];
        if(l>.05f){
          float q=max(rd.x*rd.x+rd.z*rd.z,1e-5f),tm=clamp(-(o.x*rd.x+o.z*rd.z)/q,0.f,h.t);
          float d2=sq(o.x+rd.x*tm)+sq(o.z+rd.z*tm),y=ro.y+rd.y*tm;
          float rr=min(w.cx,w.cz)*.5f,win=sq(sat(1-d2/(rr*rr)));
          float yy=sstep(wl-.5f,wl+.3f,y)*sstep(wh+.5f,wh-.3f,y);
          air=air+mix3(mk3(w.vio),mk3(w.ice),w.hue[id])*(l*.035f*win*yy/(d2+.10f)*exp(-tm*w.dens));
        }
      }
    }
    if(ex<ez){tc=ex;ex+=dx;ix+=sx;if(ix<0||ix>=w.nx)break;}else{tc=ez;ez+=dz;iz+=sz;if(iz<0||iz>=w.nz)break;}
  }
}
static float octa(uniform const World &w,uniform const float * uniform T,f3 u){ // octahedral map of the spike field (0 valley .. 1 tip)
  float m=1/(abs(u.x)+abs(u.y)+abs(u.z)); float a=u.x*m,b=u.z*m; if(u.y<0){ float A=(1-abs(b))*(a>=0?1.f:-1.f),B=(1-abs(a))*(b>=0?1.f:-1.f); a=A;b=B; }
  uniform int N=w.spn; float x=(a*.5f+.5f)*(N-1),y=(b*.5f+.5f)*(N-1); int xi=clamp((int)x,0,N-2),yi=clamp((int)y,0,N-2); x-=xi;y-=yi; int o=yi*N+xi;
  return mixf(mixf(T[o],T[o+1],x),mixf(T[o+N],T[o+N+1],x),y);
}
static inline float spikeTex(uniform const World &w,f3 u){ return octa(w,w.sp,u); }
static float odisp(uniform const World &w,f3 q){ // liquid metal: slow swells, and ferrofluid spikes where the field is strong
  float t=w.time*1.3f; f3 p=q*w.ofreq;
  float lo=sin(p.x*1.9f+t+.8f*sin(p.y*1.6f-t*.7f))*sin(p.y*1.7f-t*.8f+.7f*sin(p.z*1.8f+t*.5f))+.5f*sin(p.z*2.6f+t*1.1f)*sin(p.x*2.2f-t*.4f);
  float f=sat(.55f+.55f*lo); f=f*f*(3-2*f); return w.odisp*lo*.35f+w.ospike*spikeTex(w,q)*(.22f+.78f*f);
}
static void core(uniform const World &w,f3 ro,f3 rd,Hit &h){
  f3 o=ro-mk3(w.oc); float R=w.orad*(1+w.odisp*.6f+w.ospike),b=dot3(o,rd),c=dot3(o,o)-R*R,D=b*b-c;
  if(D<=0) return; D=sqrt(D); float t=max(-b-D,0.f),te=min(-b+D,h.t);
  bool hit=false;
  for(uniform int i=0;i<64;i++){
    if(t>=te) break; f3 p=o+rd*t; float r=length_(p),d=r-w.orad*(1+odisp(w,p*(1/max(r,1e-4f))));
    if(d<.004f*w.orad){hit=true;break;} t+=d*.50f;
  }
  if(hit&&t<h.t&&t>1e-3f){
    f3 p=o+rd*t; float e=.007f; f3 u=norm3(p);
    // gradient of r - R(1+disp(dir))
    float d0=odisp(w,u); f3 ta=norm3(cross3(u,abs(u.y)<.9f?mk(0,1,0):mk(1,0,0))),tb=cross3(u,ta);
    float ga=(odisp(w,norm3(u+ta*e))-d0)/e,gb=(odisp(w,norm3(u+tb*e))-d0)/e;
    h.t=t;h.k=4;h.loc=u;h.n=norm3(u-ta*ga-tb*gb);h.ls=d0;h.c=0;
  }
}
static void shards(uniform const World &w,f3 ro,f3 rd,Hit &h){
  f3 o=ro-mk3(w.oc); float b=dot3(o,rd),c=dot3(o,o)-w.shR*w.shR,D=b*b-c;
  if(D<=0||-b+sqrt(max(D,0.f))<0) return;
  for(uniform int i=0;i<w.nsh;i++){ // 16 floats: centre 3, half 3, axis x 3, axis y 3, lum, hue, radius
    uniform const float * uniform s=w.sh+i*16; f3 q=ro-mk(s[0],s[1],s[2]);
    float bb=dot3(q,rd); if(dot3(q,q)-bb*bb>s[14]*s[14]) continue;
    f3 X=mk(s[6],s[7],s[8]),Y=mk(s[9],s[10],s[11]),Z=cross3(X,Y);
    f3 lo=mk(dot3(q,X),dot3(q,Y),dot3(q,Z)),ld=mk(dot3(rd,X),dot3(rd,Y),dot3(rd,Z)),hs=mk(s[3],s[4],s[5]); float a,e;
    slab(lo,mk(safeinv(ld.x),safeinv(ld.y),safeinv(ld.z)),hs,a,e);
    if(a<e&&a>1e-3f&&a<h.t){h.t=a;h.k=5;h.loc=lo+ld*a;h.hs=hs;h.n=boxn(h.loc,hs);h.c=i;h.ls=1;}
  }
}
static f3 rings(uniform const World &w,f3 ro,f3 rd,float t,float pix){
  f3 c=mk(0,0,0); f3 oc=mk3(w.oc);
  for(uniform int i=0;i<w.nring;i++){ // 16 floats: a 3, b 3 (plane axes), radius, width, colour 3, bright, phase, tail
    uniform const float * uniform s=w.ring+i*16; f3 a=mk(s[0],s[1],s[2]),b=mk(s[3],s[4],s[5]),n=cross3(a,b);
    float dn=dot3(rd,n),tt=dot3(oc-ro,n)*safeinv(dn);
    if(tt>0&&tt<t){
      f3 q=ro+rd*tt-oc; float x=dot3(q,a),y=dot3(q,b),r=sqrt(x*x+y*y),wd=max(s[7],pix*tt*1.2f/max(abs(dn),.05f)),e=(r-s[6])/wd;
      if(abs(e)<60){
        float k=fr1((s[12]-atan2(y,x))*(.5f/PI)),tail=pow(max(1-k,1e-4f),s[13])*(s[13]>0?sstep(0.f,.006f,k):1.f)+.10f; float nr=sstep(3.f,9.f,tt);
        float g=gauss(e)*2.2f+.045f*sq(1-sq(e*(1.f/60)))/(1+e*e*.18f)/max(tail,.02f);
        c=c+mk(s[8],s[9],s[10])*(s[11]*nr*tail*g*s[7]/wd)*exp(-tt*w.dens)+mk(1,1,1)*(s[11]*nr*.6f*pow(max(1-k,1e-4f),s[13]*5)*gauss(e*1.4f)*s[7]/wd);
      }
    }
  }
  return c;
}
static inline f3 bevel(f3 n,f3 l,f3 h,float b){
  f3 e=mk((abs(l.x)-(h.x-b))/b,(abs(l.y)-(h.y-b))/b,(abs(l.z)-(h.z-b))/b);
  f3 m=n; if(abs(n.x)<.5f&&e.x>0) m.x+=(l.x>0?1:-1)*e.x*e.x*.9f; if(abs(n.y)<.5f&&e.y>0) m.y+=(l.y>0?1:-1)*e.y*e.y*.9f; if(abs(n.z)<.5f&&e.z>0) m.z+=(l.z>0?1:-1)*e.z*e.z*.9f;
  return norm3(m);
}
static inline float edged(f3 n,f3 l,f3 h){ // distance to the nearest edge of the face we are on
  float x=abs(n.x)>.5f?1e3f:h.x-abs(l.x),y=abs(n.y)>.5f?1e3f:h.y-abs(l.y),z=abs(n.z)>.5f?1e3f:h.z-abs(l.z); return min(min(x,y),z);
}
// light inside a block of dark glass: a filament on the axis seen through the refracting faces, one inner bounce, lit back edges
static f3 glassIn(f3 l,f3 n,f3 rd,f3 hs,f3 col,float lum,float pw){
  float ci=max(.05f,-dot3(rd,n)),eta=.66f,k=1-eta*eta*(1-ci*ci); f3 r=norm3(rd*eta+n*(eta*ci-sqrt(max(k,0.f))));
  f3 c=mk(0,0,0); float at=1; f3 p=l;
  for(uniform int b=0;b<3;b++){
    f3 i=mk(safeinv(r.x),safeinv(r.y),safeinv(r.z));
    float tx=((r.x>0?hs.x:-hs.x)-p.x)*i.x,ty=((r.y>0?hs.y:-hs.y)-p.y)*i.y,tz=((r.z>0?hs.z:-hs.z)-p.z)*i.z,te=max(min(min(tx,ty),tz),0.f);
    float q=max(r.x*r.x+r.z*r.z,1e-4f),tm=clamp(-(p.x*r.x+p.z*r.z)/q,0.f,te),d2=sq(p.x+r.x*tm)+sq(p.z+r.z*tm);
    float s=hs.x*hs.x,y=(p.y+r.y*tm)/hs.y,ends=sstep(1.02f,.90f,abs(y));
    float core=gauss(sqrt(d2)/(hs.x*.07f)),halo=.05f*s/(d2+.035f*s);
    c=c+(col*(halo*(.35f+.65f*ends))+mix3(col,mk(1,.96f,1),.65f)*(core*3.0f*ends))*(at*lum);
    f3 e=p+r*te; f3 en=boxn(e,hs); float ed=edged(en,e,hs),ew=max(.03f*hs.x,pw);
    c=c+col*(at*lum*.55f*gauss(ed/ew)*(.03f*hs.x/ew));
    at*=.42f; r=refl3(r,en); p=e-en*1e-3f;
  }
  return c;
}
static f3 lights(uniform const World &w,f3 p,f3 n,f3 rd,f3 s,float alb,float spec,float gl){ // the spark and the core as lamps
  f3 c=mk(0,0,0); f3 L=s-p; float d2=dot3(L,L); f3 l=L*rsqrt(max(d2,1e-6f)); f3 r=refl3(rd,n);
  float pw=w.spow/(d2+.05f); c=c+mk3(w.scol)*(pw*(alb*max(0.f,dot3(n,l))+spec*pow(max(0.f,dot3(r,l)),gl)));
  if(w.oon!=0){ L=mk3(w.oc)-p; d2=dot3(L,L); l=L*rsqrt(d2); pw=w.opow/(d2+4.f)*w.orad*w.orad; c=c+mk3(w.ocol)*(pw*(alb*max(0.f,dot3(n,l)*.8f+.2f)+spec*.5f*pow(max(0.f,dot3(r,l)),gl*.3f))); }
  return c;
}
static f3 candle(uniform const World &w,Hit &h,f3 p,f3 rd,f3 s,float pw,f3 &n){
  float l=w.lum[h.c]; f3 col=mix3(mk3(w.vio),mk3(w.ice),w.hue[h.c]);
  if(h.k==3) return mix3(col,mk(1,.95f,1),.35f)*((l*3.2f+.10f)*h.ls);
  n=bevel(h.n,h.loc,h.hs,min(.07f,h.hs.x*.2f));
  f3 c=glassIn(h.loc,h.n,rd,h.hs,col,l,pw);
  float ed=edged(h.n,h.loc,h.hs),ew=max(.014f,pw); c=c+mix3(col,mk(1,1,1),.25f)*((l*.9f+.030f)*gauss(ed/ew)*.014f/ew*1.3f);
  return c+lights(w,p,n,rd,s,.05f,.5f,180);
}
static f3 shard(uniform const World &w,Hit &h,f3 p,f3 rd,f3 s,float pw,f3 &n){
  uniform const float * uniform S=w.sh; int b=h.c*16; f3 X=mk(S[b+6],S[b+7],S[b+8]),Y=mk(S[b+9],S[b+10],S[b+11]),Z=cross3(X,Y);
  float l=S[b+12]; f3 col=mix3(mk3(w.vio),mk3(w.ice),S[b+13]); f3 ln=bevel(h.n,h.loc,h.hs,min(.06f,h.hs.x*.3f)),ld=mk(dot3(rd,X),dot3(rd,Y),dot3(rd,Z));
  n=norm3(X*ln.x+Y*ln.y+Z*ln.z); f3 c=glassIn(h.loc,h.n,ld,h.hs,col,l,pw);
  float ed=edged(h.n,h.loc,h.hs),ew=max(.012f,pw); c=c+mix3(col,mk(1,1,1),.3f)*((l*.8f+.05f)*gauss(ed/ew)*.012f/ew*1.3f);
  return c+lights(w,p,n,rd,s,.06f,.8f,120);
}
static f3 iri(uniform const World &w,float c){ // thin film: the tint slides from ice to violet to magenta toward the edge
  float x=1-c; return mix3(mix3(mk(.62f,.78f,1.f),mk(.40f,.46f,1.f),sat(x*1.4f)),mk(.86f,.40f,1.f),sat(x*2.4f-1.3f));
}
static f3 veins(uniform const World &w,f3 u,float d){ // light held between the spikes
  float k=octa(w,w.seam,u); float g=k*k; float n=vnoise(u*2.3f+mk(w.time*.5f,-w.time*.35f,0)); n=sat(n*1.9f-.45f);
  return (mix3(mk3(w.vio),mk(1,.90f,1),g*g*.6f)*(g*g*3.6f+k*.09f))*(w.ovein*(.12f+.88f*n));
}
static inline f3 soft(f3 c,float m){ float l=max(c.x,max(c.y,c.z)); return l>m?c*(m*(1+.25f*log(l/m))/l):c; } // no sparkle: a mirror sample never outshines this much
static f3 second(uniform const World &w,f3 ro,f3 rd,f3 s,float pix,float t0,float box){ // what a reflection sees
  Hit h; h.t=160; h.k=0; f3 air=mk(0,0,0);
  if(rd.y<-1e-4f){ float tf=-ro.y/rd.y; if(tf>0&&tf<h.t){h.t=tf;h.k=1;} }
  grid(w,ro,rd,pix,false,h,air);
  if(w.oon!=0){ core(w,ro,rd,h); if(w.nsh>0) shards(w,ro,rd,h); }
  f3 c,hz=hazeCol(w,ro,rd),n=mk(0,1,0); f3 p=ro+rd*h.t; float pw=pix*(t0+h.t);
  if(h.k==2||h.k==3) c=candle(w,h,p,rd,s,pw,n);
  else if(h.k==5) c=shard(w,h,p,rd,s,pw,n);
  else if(h.k==4){ f3 r=refl3(rd,h.n); c=(hazeCol(w,p,r)+studio(w,r))*iri(w,max(0.f,-dot3(rd,h.n)))+veins(w,h.loc,h.ls)+lights(w,p,h.n,rd,s,.02f,1.5f,60); }
  else if(h.k==1){ f3 r=mk(rd.x,-rd.y,rd.z); float F=.05f+.95f*p5(1-abs(rd.y)); c=hazeCol(w,p,r)*F+lights(w,p,n,rd,s,.012f,.5f,90); }
  else c=hz;
  float T=exp(-h.t*w.dens); c=c*T+hz*(1-T);
  if(h.k==0) c=c+studio(w,rd)*box;
  if(w.nring>0) c=c+rings(w,ro,rd,h.t,pix);
  return c;
}
static void wave(float &gx,float &gz,float x,float z,float r,float tau,float c,float k,float wd,float A){ // gradient of an expanding ring of ripples
  float u=r-c*tau,E=exp(-u*u/(2*wd*wd)),ph=k*u,g=A*E*(-k*sin(ph)-u/(wd*wd)*cos(ph)); float i=1/max(r,.02f); gx+=g*x*i; gz+=g*z*i;
}
static f3 floorn(uniform const World &w,f3 p,float pw,float &rgh){
  float gx=0,gz=0;
  if(w.ramp2>0&&w.rt2>0){ float X=p.x-w.rx2,Z=p.z-w.rz2,r=sqrt(X*X+Z*Z),a=w.ramp2*exp(-w.rt2*.9f)/(1+.05f*r),at=1/(1+sq(pw*2.2f)); wave(gx,gz,X,Z,r,w.rt2,15.f,2.2f,1.1f+1.2f*w.rt2,a*at); }
  if(w.ramp>0&&w.rt>0){
    float r=sqrt(p.x*p.x+p.z*p.z),a=w.ramp*exp(-w.rt*.42f)/(1+.9f*r); float k1=17/(1+.42f*w.rt),at=1/(1+sq(pw*k1*.9f));
    wave(gx,gz,p.x,p.z,r,w.rt,1.35f,k1,.16f+.24f*w.rt,a*at); wave(gx,gz,p.x,p.z,r,w.rt,.72f,k1*1.5f,.10f+.16f*w.rt,a*.55f*at);
    float t2=w.rt-.42f; if(t2>0) wave(gx,gz,p.x,p.z,r,t2,1.20f,k1*1.1f,.10f+.2f*t2,a*.6f*at);
  }
  // rings around each candle as it leaves the liquid
  int ix=(int)floor((p.x-w.x0)/w.cx),iz=(int)floor((p.z-w.z0)/w.cz);
  if(ix>=0&&iz>=0&&ix<w.nx&&iz<w.nz){
    for(uniform int a=-1;a<=1;a++) for(uniform int b=-1;b<=1;b++){
      int jx=ix+a,jz=iz+b; if(jx<0||jz<0||jx>=w.nx||jz>=w.nz) continue; int id=jz*w.nx+jx; float am=w.ripa[id];
      if(am>1e-4f){ float x=p.x-(w.x0+(jx+.5f)*w.cx),z=p.z-(w.z0+(jz+.5f)*w.cz),r=sqrt(x*x+z*z),rr=min(w.cx,w.cz)*1.45f; float tau=w.ript[id];
        wave(gx,gz,x,z,r,tau,.95f,13.f/(1+.3f*tau),.22f+.2f*tau,am*sq(sat(1-sq(r/rr)))/(1+(sq(pw*12)))); }
    }
  }
  uniform float t=w.time; uniform float A=w.micro; // the slow swell of the liquid
  uniform static const float D[7][4]={{.9f,.43f,1.1f,.8f},{-.6f,.8f,1.9f,1.1f},{.2f,-.98f,3.1f,1.5f},{-.95f,-.3f,5.2f,2.1f},{.5f,.86f,8.3f,2.9f},{-.3f,.95f,13.1f,3.9f},{.8f,-.6f,21.f,5.2f}};
  for(uniform int i=0;i<7;i++){ uniform float k=D[i][2]; float at=1/(1+sq(pw*k*1.6f)),g=A*at*(i<3?1.f:.7f)*cos((p.x*D[i][0]+p.z*D[i][1])*k+t*D[i][3]+1.7f*i+1.3f*sin(p.x*.31f*i+p.z*.23f)); gx+=g*D[i][0]; gz+=g*D[i][1]; }
  rgh=w.rough+min(.03f,pw*.05f);
  return norm3(mk(-gx,1,-gz));
}
export void render_world(uniform const World * uniform wp,uniform int W,uniform int H,uniform int x0,uniform int x1,uniform int y0,uniform int y1,uniform int spp,uniform unsigned int seed,
                         uniform float rgb[],uniform float dep[],uniform float fm[]){
  uniform const World &w=*wp; uniform float pix=2*w.tany/H;
  foreach_tiled(y=y0...y1,x=x0...x1){
    f3 acc=mk(0,0,0); float ad=0,af=0,wf=0; unsigned int ps=hu((unsigned int)(y*W+x)^(seed*0x9e3779b9u));
    float j0=hf(ps+1),j1=hf(ps+2),j2=hf(ps+3),j3=hf(ps+4),j4=hf(ps+5),j5=hf(ps+6),j6=hf(ps+7);
    for(uniform int s=0;s<spp;s++){
      uniform float k=s; float a0=fr1(j0+k*.7548776662f),a1=fr1(j1+k*.5698402910f),u=fr1(j2+(k+.5f)/spp),b0=fr1(j3+k*.6180339887f),b1=fr1(j4+k*.4142135624f),c0=fr1(j5+k*.8191725134f),c1=fr1(j6+k*.6710436067f);
      float sx=((x+a0)/W*2-1)*w.tanx,sy=(1-(y+a1)/H*2)*w.tany;
      f3 P=mix3(mk3(w.p0),mk3(w.p1),u),R=mix3(mk3(w.r0),mk3(w.r1),u),U=mix3(mk3(w.u0),mk3(w.u1),u),F=mix3(mk3(w.f0),mk3(w.f1),u),sp=mix3(mk3(w.s0),mk3(w.s1),u);
      f3 rd=F+R*sx+U*sy; if(w.apert>0){ float r=w.apert*sqrt(b0),an=2*PI*b1; f3 of=R*(r*cos(an))+U*(r*sin(an)); P=P+of; rd=rd-of*(1/w.focus); }
      rd=norm3(rd);
      Hit h; h.t=190; h.k=0; f3 air=mk(0,0,0),c,n=mk(0,1,0);
      if(rd.y<-1e-4f){ float tf=-P.y/rd.y; if(tf>0&&tf<h.t){h.t=tf;h.k=1;} }
      grid(w,P,rd,pix,true,h,air);
      if(w.oon!=0){ core(w,P,rd,h); if(w.nsh>0) shards(w,P,rd,h); }
      f3 p=P+rd*h.t,hz=hazeCol(w,P,rd); float pw=pix*h.t,fl=0;
      if(h.k==1){
        float rg; n=floorn(w,p,pw,rg); n=norm3(mk(n.x+(c0-.5f)*rg,n.y,n.z+(c1-.5f)*rg)); float ci=max(.02f,-dot3(rd,n)),Fr=.045f+.955f*p5(1-ci);
        f3 r=refl3(rd,n); if(r.y<.004f) r=norm3(mk(r.x,.004f,r.z));
        c=second(w,mk(p.x,1e-3f,p.z),r,sp,pix,h.t,w.fbox)*Fr+lights(w,p,n,rd,sp,.010f,.9f*Fr+.05f,260); fl=Fr;
        // light of the lit candles sinking into the liquid under them
        int ix=(int)floor((p.x-w.x0)/w.cx),iz=(int)floor((p.z-w.z0)/w.cz);
        for(uniform int a=-1;a<=1;a++) for(uniform int b=-1;b<=1;b++){ int jx=ix+a,jz=iz+b; if(jx<0||jz<0||jx>=w.nx||jz>=w.nz) continue; int id=jz*w.nx+jx; float l=w.lum[id],yl=w.wlo[id];
          if(l>.02f&&yl<90){ float X=p.x-(w.x0+(jx+.5f)*w.cx),Z=p.z-(w.z0+(jz+.5f)*w.cz),d2=X*X+Z*Z,rr=min(w.cx,w.cz)*1.5f; yl=max(yl,.05f); c=c+mix3(mk3(w.vio),mk3(w.ice),w.hue[id])*(l*.020f*sq(sat(1-d2/(rr*rr)))/(d2+yl*yl*.6f+.12f)); } }
      } else if(h.k==2||h.k==3||h.k==5){
        c=h.k==5?shard(w,h,p,rd,sp,pw,n):candle(w,h,p,rd,sp,pw,n);
        if(h.k!=3){ float ci=max(.02f,-dot3(rd,n)),Fr=.05f+.95f*p5(1-ci); f3 r=refl3(rd,n); c=c+soft(second(w,p+n*2e-3f,r,sp,pix,h.t,1.f),4.f)*Fr; }
      } else if(h.k==4){
        n=h.n; float ci=max(0.f,-dot3(rd,n)); f3 r=refl3(rd,n); c=soft(second(w,p+n*(.01f*w.orad),r,sp,pix,h.t,1.f),1.5f)*iri(w,ci)*(.92f*(.25f+.75f*sat(.35f+1.1f*spikeTex(w,h.loc)))) /* the valleys sit in their own shade */+veins(w,h.loc,h.ls)+lights(w,p,n,rd,sp,.0f,2.0f,90);
      } else c=hz;
      float T=exp(-h.t*w.dens); c=c*T+hz*(1-T)+air;
      if(w.nring>0) c=c+rings(w,P,rd,h.t,pix);
      // the spark and the core light the haze itself
      { f3 L=sp-P; float tc=dot3(L,rd),d=sqrt(max(dot3(L,L)-tc*tc,0.f)+.0016f); c=c+mk3(w.scol)*(w.sair*w.spow*(atan((h.t-tc)/d)+atan(tc/d))/d*exp(-max(tc,0.f)*w.dens)); }
      if(w.oon!=0&&w.corona>0){ f3 L=mk3(w.oc)-P; float tc=dot3(L,rd),b=sqrt(max(dot3(L,L)-tc*tc,0.f))/w.orad-1; if(tc>0&&h.t>tc) c=c+mix3(mk3(w.ocol),mk(1,.95f,1),.35f*exp(-abs(b)*14))*(w.corona*(b>0?exp(-b*9)*1.6f+exp(-b*1.7f)*.05f:0.f)*exp(-tc*w.dens*.6f)); }
      if(w.oon!=0&&w.oair>0){ f3 L=mk3(w.oc)-P; float tc=dot3(L,rd),d=sqrt(max(dot3(L,L)-tc*tc,0.f)+w.orad*w.orad*.7f); c=c+mk3(w.ocol)*(w.oair*(atan((h.t-tc)/d)+atan(tc/d))/d); }
      float m=max(max(c.x,c.y),c.z); if(m>60) c=c*(60/m); // no fireflies
      acc=acc+c; ad+=min(h.t,190.f); af+=fl;
    }
    uniform float iv=1.f/spp; int o=y*W+x;
    #pragma ignore warning(perf)
    rgb[3*o]=acc.x*iv;
    #pragma ignore warning(perf)
    rgb[3*o+1]=acc.y*iv;
    #pragma ignore warning(perf)
    rgb[3*o+2]=acc.z*iv;
    #pragma ignore warning(perf)
    dep[o]=ad*iv;
    #pragma ignore warning(perf)
    fm[o]=af*iv;
  }
}
