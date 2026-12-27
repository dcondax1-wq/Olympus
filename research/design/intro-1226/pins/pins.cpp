// The wall: a path tracer for one thing only, a honeycomb of millions of steel needles that each move for themselves.
// Every needle = polished round tip + ground cone + black shaft, met exactly (no triangles). Rays walk the honeycomb cell by cell;
// each ray has its own moment inside the shutter, so moving needles and the moving camera blur as on film.
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <vector>
#include <atomic>
#include <thread>
using namespace std; typedef double D; typedef float F;
struct V { D x, y, z; };
static inline V operator+(V a, V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V operator-(V a, V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a, D k){return{a.x*k,a.y*k,a.z*k};} static inline V mul(V a, V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline D dot(V a, V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V cross(V a, V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){return a*(1/sqrt(dot(a,a)));}
struct Rng { uint64_t s; D operator()(){ s=s*6364136223846793005ULL+1442695040888963407ULL; uint32_t x=((s>>18)^s)>>27, r=s>>59; x=(x>>r)|(x<<((-r)&31)); return x*2.3283064365386963e-10; } };
static inline uint32_t hsh(uint32_t a){ a^=a>>16; a*=0x7feb352d; a^=a>>15; a*=0x846ca68b; a^=a>>16; return a; }
static inline D h01(uint32_t a){ return hsh(a)*2.3283064365386963e-10; }
static inline D sst(D a, D b, D x){ D k=min(max((x-a)/(b-a),0.),1.); return k*k*(3-2*k); }

extern "C" struct Light { D c[3], u[3], v[3], rgb[3]; D z0, z1, cx, cy, r0, r1; };       // half edges u, v; flags: fades in from z0 to z1, pool r0..r1 around cx, cy
extern "C" struct Cam { D pos[3], right[3], up[3], fwd[3]; D tanv, focus, lens; };
extern "C" struct Needle { D p, r, tip, tana, depth; };                                     // pitch, radius, tip radius, cone slope, how deep light may fall

static const int TS=16;
struct Field {
  int nx, ny, tx, ty; D p, dy, x0, y0, r, s, ta, depth, zt, a0, zc, st, top; const F *h0,*h1,*e0,*e1; vector<F> mx, mn;
  void init(int nx_, int ny_, const Needle&n, const F*a, const F*b, const F*c, const F*d){
    nx=nx_; ny=ny_; p=n.p; dy=p*sqrt(3.)/2; x0=-nx*p/2; y0=-ny*dy/2; r=n.r; s=n.tip; ta=n.tana; depth=n.depth; h0=a; h1=b; e0=c; e1=d;
    D al=atan(ta); zt=s*(1-sin(al)); a0=s*cos(al)/ta-zt; zc=r/ta-a0; tx=nx/TS+1; ty=ny/TS+1; mx.assign(tx*ty,-1e9f); mn.assign(tx*ty,1e9f); top=-1e9;
    for(int J=0;J<ty;J++)for(int I=0;I<tx;I++){ F m=-1e9f,q=1e9f; for(int j=max(0,J*TS-1);j<min(ny,J*TS+TS+1);j++)for(int i=max(0,I*TS-1);i<min(nx,I*TS+TS+1);i++){ size_t k=(size_t)j*nx+i; m=max(m,max(h0[k],h1[k])); q=min(q,min(h0[k],h1[k])); } mx[J*tx+I]=m; mn[J*tx+I]=q; top=max(top,(D)m); }
  }
};
struct Hit { D t; V n; D ze; uint32_t id; int k; D e; };
static bool needle(const Field&f, V o, V d, int i, int j, D ta, D tb, D u, Hit&H, bool any){
  size_t k=(size_t)j*f.nx+i; D h=f.h0[k]+(D)(f.h1[k]-f.h0[k])*u; D za=o.z+d.z*ta, zb=o.z+d.z*tb; if(min(za,zb)>h) return false;
  uint32_t id=hsh((uint32_t)k*2654435761u+17u); D jx=((id&1023)/1023.-.5)*.03*f.p, jy=(((id>>10)&1023)/1023.-.5)*.012*f.p;
  D cx=f.x0+(i+.5+.5*(j&1))*f.p+jx, cy=f.y0+(j+.5)*f.dy+jy; V q={o.x+d.x*ta-cx,o.y+d.y*ta-cy,h-za}; D L=tb-ta; D dzz=-d.z;   // q.z = depth under the tip
  D A=d.x*d.x+d.y*d.y, B=q.x*d.x+q.y*d.y, C=q.x*q.x+q.y*q.y; { D disc=B*B-A*(C-f.r*f.r); if(disc<0) return false; }
  D best=1e30; V n; D ze=0; const D e=1e-7;
  { D disc=B*B-A*(C-f.r*f.r); if(A>1e-14){ D t=(-B-sqrt(disc))/A; D z=q.z+dzz*t; if(t>e&&t<=L&&z>=f.zc){ best=t; n={q.x+d.x*t,q.y+d.y*t,0}; ze=z; } } }
  { D T2=f.ta*f.ta, w=q.z+f.a0, a=A-T2*dzz*dzz, b=B-T2*w*dzz, c=C-T2*w*w, disc=b*b-a*c; if(disc>=0&&fabs(a)>1e-14){ D sq=sqrt(disc); for(int g=0;g<2;g++){ D t=(g?-b+sq:-b-sq)/a; if(t>e&&t<=L&&t<best){ D z=q.z+dzz*t; if(z>=f.zt&&z<f.zc){ V m={q.x+d.x*t,q.y+d.y*t,0}; D R=sqrt(m.x*m.x+m.y*m.y)+1e-12; V nn={m.x/R,m.y/R,f.ta}; if(nn.x*d.x+nn.y*d.y+nn.z*d.z<0){ best=t; n=nn; ze=z; } } } } } }
  { D w=q.z-f.s, b=B+w*dzz, c=C+w*w-f.s*f.s, disc=b*b-c; if(disc>=0){ D t=-b-sqrt(disc); if(t>e&&t<=L&&t<best){ D z=q.z+dzz*t; if(z<f.zt){ best=t; n={q.x+d.x*t,q.y+d.y*t,-(q.z+dzz*t-f.s)}; ze=z; } } } }
  if(best>1e29) return false; if(any) return true;
  n=norm(n); D b=f.r*1.1; if(fabs(ze-f.zc)<b){ D m=(ze-f.zc)/b*.5+.5; V o2=norm(V{n.x,n.y,0}); D up=f.ta*(1-sst(0,1,m)); n=norm(V{o2.x,o2.y,up}); }
  H.t=ta+best; H.n=n; H.ze=ze; H.id=id; H.k=(int)k; H.e=f.e0[k]+(D)(f.e1[k]-f.e0[k])*u; return true;
}
// 0 nothing met, 1 needle, 2 lost in the dark between the shafts
static int trace(const Field&f, V o, V d, D u, D tmax, Hit&H, bool any){
  D X1=f.x0+(f.nx+.5)*f.p, Y1=f.y0+f.ny*f.dy, t0=0, t1=tmax; const D BIG=1e30;
  D ix=fabs(d.x)>1e-12?1/d.x:BIG, iy=fabs(d.y)>1e-12?1/d.y:BIG;
  { D a=(f.x0-o.x)*ix,b=(X1-o.x)*ix; if(fabs(d.x)>1e-12){ if(a>b)swap(a,b); t0=max(t0,a); t1=min(t1,b);} a=(f.y0-o.y)*iy;b=(Y1-o.y)*iy; if(fabs(d.y)>1e-12){ if(a>b)swap(a,b); t0=max(t0,a); t1=min(t1,b);} }
  if(d.z<0&&o.z>f.top) t0=max(t0,(f.top-o.z)/d.z); if(d.z>0) t1=min(t1,(f.top-o.z)/d.z); if(t0>=t1) return 0;
  D WX=TS*f.p, WY=TS*f.dy, t=t0+1e-9; int sx=d.x>0?1:-1, sy=d.y>0?1:-1;
  D px=o.x+d.x*t, py=o.y+d.y*t; int I=(int)floor((px-f.x0)/WX), J=(int)floor((py-f.y0)/WY); D nX=fabs(d.x)>1e-12?(f.x0+(I+(sx>0))*WX-o.x)*ix:BIG, nY=fabs(d.y)>1e-12?(f.y0+(J+(sy>0))*WY-o.y)*iy:BIG, dX=WX*fabs(ix), dY=WY*fabs(iy);
  for(;;){
    if(I<0||J<0||I>=f.tx||J>=f.ty) return 0; D te=min(min(nX,nY),t1); D za=o.z+d.z*t, zb=o.z+d.z*te; const D m=f.mx[J*f.tx+I];
    if(min(za,zb)<=m){
      if(za<f.mn[J*f.tx+I]-f.depth) return 2;
      px=o.x+d.x*t; py=o.y+d.y*t; int j=(int)floor((py-f.y0)/f.dy); D sh=.5*(j&1); int i=(int)floor((px-f.x0)/f.p-sh);
      D nx=fabs(d.x)>1e-12?(f.x0+(i+(sx>0)+sh)*f.p-o.x)*ix:BIG, ny=fabs(d.y)>1e-12?(f.y0+(j+(sy>0))*f.dy-o.y)*iy:BIG, sX=f.p*fabs(ix), sY=f.dy*fabs(iy), a=t;
      while(a<te){ D b=min(nx,ny); if(b<=a) b=a; if(i>=0&&i<f.nx&&j>=0&&j<f.ny&&needle(f,o,d,i,j,a,b,u,H,any)) return (any||H.t<tmax)?1:0;
        if(b>=BIG) break; if(nx<ny){ i+=sx; nx+=sX; } else { j+=sy; ny+=sY; sh=.5*(j&1); i=(int)floor((o.x+d.x*b-f.x0)/f.p-sh); nx=fabs(d.x)>1e-12?(f.x0+(i+(sx>0)+sh)*f.p-o.x)*ix:BIG; } a=b; }
      if(o.z+d.z*te<f.mn[J*f.tx+I]-f.depth) return 2;
    }
    if(te>=t1) return 0; t=te; if(nX<nY){ I+=sx; nX+=dX; } else { J+=sy; nY+=dY; }
  }
}
static inline void basis(V n, V&a, V&b){ a=fabs(n.z)<.9?norm(cross(V{0,0,1},n)):norm(cross(V{1,0,0},n)); b=cross(n,a); }
static inline D Dg(D c, D a){ D a2=a*a, q=c*c*(a2-1)+1; return a2/(M_PI*q*q); } static inline D G1(D c, D a){ return 2*c/(c+sqrt(a*a+(1-a*a)*c*c)); }
static inline D noise1(D x, uint32_t id){ D i=floor(x), f=x-i; f=f*f*(3-2*f); uint32_t k=(uint32_t)(int64_t)i; D a=h01(id^(k*0x9E3779B9u)), b=h01(id^((k+1)*0x9E3779B9u)); return a+(b-a)*f-.5; }

extern "C" void render(int w,int h,int spp,int seed,const Cam*c0,const Cam*c1,int nx,int ny,const Needle*nd,const F*h0,const F*h1,const F*e0,const F*e1,const F*glow,int nl,const Light*Ls,const D*erg,F*out,F*alb,F*nrm,int threads){
  Field f; f.init(nx,ny,*nd,h0,h1,e0,e1); atomic<int> row(0); const D asp=(D)w/h; V erg3={erg[0],erg[1],erg[2]};
  struct LL{V c,u,v,n,rgb; D area;}; vector<LL> L(nl); for(int i=0;i<nl;i++){ auto&q=Ls[i]; LL&l=L[i]; l.c={q.c[0],q.c[1],q.c[2]}; l.u={q.u[0],q.u[1],q.u[2]}; l.v={q.v[0],q.v[1],q.v[2]}; l.rgb={q.rgb[0],q.rgb[1],q.rgb[2]}; V n=cross(l.u,l.v); l.area=4*sqrt(dot(n,n)); l.n=norm(n); }
  auto flag=[&](int i, V p){ const Light&q=Ls[i]; D a=sst(q.z0,q.z1,p.z); D dx=p.x-q.cx, dy=p.y-q.cy; return a*(1-sst(q.r0,q.r1,sqrt(dx*dx+dy*dy))); };
  auto work=[&](){ vector<D> pw(nl); for(int y;(y=row++)<h;) for(int x=0;x<w;x++){
    uint32_t ph=hsh(x+hsh(y*7919+seed*104729)); Rng R{((uint64_t)ph<<32)|(uint32_t)hsh(ph+1)}; R(); D c[6]; for(D&q:c) q=R(); V S={0,0,0}, SA={0,0,0}, SN={0,0,0};
    for(int s=0;s<spp;s++){
      auto q=[&](int k, D a){ D v=c[k]+a*(s+1); return v-floor(v); };                                    // R-sequence per pixel, shifted
      D jx=q(0,.8566748838545029), jy=q(1,.733891856627126), l1=q(2,.6287067210378087), l2=q(3,.5385972572236101), tm=q(4,.4613909803), u=tm;
      // a soft (tent) pixel, so that needles thinner than a pixel do not sparkle
      auto tent=[](D a){ return a<.5?sqrt(2*a)-1:1-sqrt(2-2*a); }; D sxp=((x+.5+tent(jx)*.85)/w*2-1)*asp, syp=1-(y+.5+tent(jy)*.85)/h*2;
      auto mix=[&](const D*a,const D*b){ return V{a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u}; };
      V P=mix(c0->pos,c1->pos), X=mix(c0->right,c1->right), Y=mix(c0->up,c1->up), Z=mix(c0->fwd,c1->fwd); D tv=c0->tanv+(c1->tanv-c0->tanv)*u, fo=c0->focus+(c1->focus-c0->focus)*u, le=c0->lens+(c1->lens-c0->lens)*u;
      V d=Z+X*(sxp*tv)+Y*(syp*tv); V at=P+d*fo; D rr=le*sqrt(l1), ph2=2*M_PI*l2; V o=P+X*(rr*cos(ph2))+Y*(rr*sin(ph2)); d=norm(at-o);
      V T={1,1,1}, C={0,0,0}; D pdf=0; bool first=true; V lp=o; D far0=0;
      for(int b=0;b<5;b++){
        Hit H; int k=trace(f,o,d,u,1e9,H,false);
        if(b>0&&k!=2){ D th=k==1?H.t:1e30; for(int i=0;i<nl;i++){ D dn=dot(d,L[i].n); if(fabs(dn)<1e-6) continue; D t=dot(L[i].c-o,L[i].n)/dn; if(t<=0||t>=th) continue; V m=o+d*t-L[i].c; D a=dot(m,L[i].u)/dot(L[i].u,L[i].u), g=dot(m,L[i].v)/dot(L[i].v,L[i].v); if(fabs(a)>1||fabs(g)>1) continue;
            D sum=0,me=0; for(int j=0;j<nl;j++){ V e=L[j].c-lp; D po=(L[j].rgb.x+L[j].rgb.y+L[j].rgb.z)*L[j].area*flag(j,lp)/dot(e,e); sum+=po; if(j==i) me=po; } D fl=flag(i,lp); if(fl<=0) continue;
            D pl=me/max(sum,1e-30)*t*t/(fabs(dn)*L[i].area); D wt=pdf/(pdf+pl); D edge=sst(1,.8,fabs(a))*sst(1,.8,fabs(g)); C=C+mul(T,L[i].rgb)*(fl*wt*edge); } }
        if(k!=1) break;
        V p=o+d*H.t; D id1=(H.id&0xffff)/65535., id2=(H.id>>16)/65535.; bool cone=H.ze<f.zc; D cr=sst(f.zc+.12*f.r,f.zc-.12*f.r,H.ze);   // 1 on the ground cone, 0 on the black shaft
        D z=H.ze/f.r; V n=H.n; D bump=cone?(noise1(z*34,H.id)*.08+noise1(z*9,H.id^77)*.035):noise1(z*5,H.id)*.05; bump*=sst(0,.7,z); n=norm(V{n.x,n.y,n.z+bump});
        D ang=atan2(H.n.y,H.n.x); if(!cone){ D g=noise1(ang*16+100,H.id^5)*.09; n=norm(V{n.x-n.y*g,n.y+n.x*g,n.z}); }
        V vv=d*-1; if(dot(n,vv)<=.02) n=norm(n+vv*(.03-dot(n,vv)));
        D ro=cr*(.15+.07*id1)+(1-cr)*(.26+.12*id2); if(H.ze<f.zt*1.6) ro=.16; if(id2>.94) ro+=.12; D al=ro*ro;
        D sc=noise1(z*2.2+ang*1.3,H.id^991)+.5; D g=cr*(.52+.12*id1-.10*sc*(id2>.6))+(1-cr)*(.115+.05*id2+.04*sc); V F0={g*.955,g*.985,g*1.02};
        if(first){ first=false; V fa=F0*1.0+V{1,1,1}*min(1.,H.e*.3*(H.ze<f.r)); SA=SA+V{min(fa.x,1.),min(fa.y,1.),min(fa.z,1.)}; SN=SN+n; }
        if(!b) far0=sst(1.2,4.5,H.t); D far=far0;
        if(H.e>0){ D tipg=exp(-pow(H.ze/(f.r*(.30+1.35*far)),2)); D E=H.e*tipg; if(b>0) E=min(E,3.); D core=E/(E+9); V col={erg3.x+(1-erg3.x)*core,erg3.y+(1-erg3.y)*core,1}; C=C+mul(T,col)*E; }
        { D gl=glow[H.k]; if(gl>0){ D fa=exp(-H.ze/(f.r*7)); int q=H.k%f.nx, w2=H.k/f.nx; D gx=0,gy=0; if(q>2&&w2>2&&q<f.nx-3&&w2<f.ny-3){ gx=glow[H.k+2]-glow[H.k-2]; gy=(glow[H.k+2*f.nx]-glow[H.k-2*f.nx])*1.15; } D gm=sqrt(gx*gx+gy*gy)+.04*gl+1e-9, fc=max(0.,(n.x*gx+n.y*gy)/gm); C=C+mul(mul(T,F0),erg3)*(gl*fa*(.16+1.9*fc*fc*fc+.5*max(0.,n.z-.4))); } }
        D nv=max(dot(n,vv),1e-4); V po=p+H.n*(f.r*2e-4);
        { D sum=0; for(int j=0;j<nl;j++){ V e=L[j].c-p; sum+=pw[j]=(L[j].rgb.x+L[j].rgb.y+L[j].rgb.z)*L[j].area*flag(j,p)/dot(e,e); }
          if(sum>1e-9){ D a=R()*sum; int i=0; while(i<nl-1&&a>pw[i]) a-=pw[i++]; D r1=R()*2-1, r2=R()*2-1; V lpnt=L[i].c+L[i].u*r1+L[i].v*r2, e=lpnt-p; D d2=dot(e,e), di=sqrt(d2); V l=e*(1/di); D nl_=dot(n,l), dn=fabs(dot(l,L[i].n));
            if(nl_>0&&dot(l,H.n)>0&&dn>1e-4){ V hh=norm(l+vv); D nh=max(dot(n,hh),0.), vh=max(dot(vv,hh),0.), Dd=Dg(nh,al), gv=G1(nv,al); D br=Dd*gv*G1(nl_,al)/(4*nv); D pb=gv*Dd/(4*nv), pl=pw[i]/sum*d2/(dn*L[i].area); D fr=pow(1-vh,5), edge=sst(1,.8,fabs(r1))*sst(1,.8,fabs(r2)); D ww=br/pl*pl/(pl+pb)*flag(i,p)*edge;
              if(ww>1e-7){ Hit h2; if(trace(f,po,l,u,di,h2,true)==0){ V Fr=F0+(V{1,1,1}-F0)*fr; V add=mul(mul(T,Fr),L[i].rgb)*ww; if(b>0){ D m=max(add.x,max(add.y,add.z)); if(m>6) add=add*(6/m); } C=C+add; } } } } }
        // next direction: visible-normal sampling
        V a,bb; basis(n,a,bb); V ve={dot(vv,a),dot(vv,bb),nv}; V vh=norm(V{al*ve.x,al*ve.y,ve.z}); D ls=vh.x*vh.x+vh.y*vh.y; V t1=ls>0?V{-vh.y,vh.x,0}*(1/sqrt(ls)):V{1,0,0}, t2=cross(vh,t1); D r=sqrt(R()), fi=2*M_PI*R(), p1=r*cos(fi), p2=r*sin(fi), sk=.5*(1+vh.z); p2=(1-sk)*sqrt(max(0.,1-p1*p1))+sk*p2;
        V nh=t1*p1+t2*p2+vh*sqrt(max(0.,1-p1*p1-p2*p2)); V me=norm(V{al*nh.x,al*nh.y,max(0.,nh.z)}); V m=a*me.x+bb*me.y+n*me.z; D vm=dot(vv,m); V l=m*(2*vm)-vv; D nl_=dot(n,l); if(nl_<=1e-4||dot(l,H.n)<=0) break;
        D fr=pow(1-max(vm,0.),5); V Fr=F0+(V{1,1,1}-F0)*fr; T=mul(T,Fr)*G1(nl_,al); pdf=G1(nv,al)*Dg(me.z,al)/(4*nv); lp=p; o=po; d=norm(l);
        D q2=max(T.x,max(T.y,T.z)); if(b>=1){ q2=min(q2*1.6,1.); if(R()>q2) break; T=T*(1/q2); }
      }
      D m=max(C.x,max(C.y,C.z)); if(!(m<1e6)) continue; if(m>60) C=C*(60/m); S=S+C;
    }
    size_t k=((size_t)y*w+x)*3; D iv=1./spp; out[k]=S.x*iv;out[k+1]=S.y*iv;out[k+2]=S.z*iv; alb[k]=SA.x*iv;alb[k+1]=SA.y*iv;alb[k+2]=SA.z*iv; nrm[k]=SN.x*iv;nrm[k+1]=SN.y*iv;nrm[k+2]=SN.z*iv;
  } };
  vector<thread> th; for(int i=0;i<threads;i++) th.emplace_back(work); for(auto&t:th) t.join();
}
