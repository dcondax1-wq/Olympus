// "Sixteen million": one grain of light splits 24 times (16,777,216 grains, every one drawn) and becomes the summit.
// ./intro PEAKDIR OUTDIR W H FPS FIRST LAST STEP [LEVELS=24]     pictures OUTDIR/%04d.png (16 bit), existing ones are skipped; PEAK_CACHE=file keeps the light of the mountain
#include "../peak/peak.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <array>
#include <string>
#include <omp.h>
#include <zlib.h>
#include <sys/stat.h>
#include <immintrin.h>
using namespace std; typedef uint32_t u32; typedef vector<float> VF;
struct V{float x,y,z;}; static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V nrm(V a){return a*(1/sqrtf(dot(a,a)+1e-20f));}
static inline u32 hu(u32 x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static inline float h1(u32 x){return (hu(x)>>8)*(1/16777216.f);}
static inline float cl(float x,float a=0,float b=1){return x<a?a:x>b?b:x;} static inline float mix(float a,float b,float t){return a+(b-a)*t;}
static inline float S(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);} static inline float SS(float x){x=cl(x);return x*x*x*(x*(x*6-15)+10);}
static int W,H,LV=24; static float FPS,HS,OFF; // HS, OFF: height and top of the part everybody sees (16:9 of a wide picture)
// ---------------------------------------------------------------- the clock of the doublings
static float st[25],du[25]; static void clockinit(){ float t=1.0f,a=.50f; for(int k=1;k<=24;k++){ st[k]=t; du[k]=max(.42f,a*1.75f); t+=a; a*=.845f; } }
static inline float ek(int k,float t){ return SS((t-st[k])/du[k]); }
static inline float ES(int k){ return k<13?.62f:k<19?.76f:.437f; }
static inline float prog(float t){ float s=0; for(int k=1;k<=24;k++) s+=ek(k,t); return s; }
// ---------------------------------------------------------------- tree: place (x,y,z) and log brightness of every node, from the root down
static void tree(int K,float t,VF&A,VF&B){ // result in A, 4 floats a node
  A.resize((size_t)4<<LV); B.resize((size_t)4<<LV); A[0]=A[1]=A[2]=A[3]=0;
  static const float sg[25]={0,.22f,.27f,.34f,.40f,.46f,.48f,.46f,.42f,.36f,.30f,.22f,.16f,.11f,.07f};
  for(int k=1;k<=K;k++){ float e=ek(k,t); long n=1L<<(k-1); u32 sd=k*0x9e3779b9u; float lb=k<6?.0f:k<15?.27f:.38f; float len=k>=15?1.05f*powf(.5f,k-15):0,cr=k>=15?.007f*powf(.8f,k-15):0;
    #pragma omp parallel for simd schedule(static)
    for(long i=0;i<n;i++){ u32 h=hu((u32)i*2654435761u+sd); u32 h2=h*0x846ca68bu; h2^=h2>>15; float a=(h&2047)*(1/1023.5f)-1,b=((h>>11)&2047)*(1/1023.5f)-1,c=(h2&2047)*(1/1023.5f)-1,d=(h2>>11&2047)*(1/1023.5f)-1;
      float ox,oy,oz; if(k<15){ float il=1/sqrtf(a*a+b*b+c*c+.02f)*sg[k]; ox=a*il*.85f; oy=b*il*1.35f; oz=c*il*1.35f; } else { float v=len*(1+.12f*d); ox=v*.30f+a*cr; oy=v*.62f+b*cr; oz=v*.72f+c*cr; }
      ox*=e;oy*=e;oz*=e; float ow=lb*(d>0?1.f:-1.f)*e; float*s=&A[4*i],*q=&B[8*i]; q[0]=s[0]+ox;q[1]=s[1]+oy;q[2]=s[2]+oz;q[3]=s[3]+ow; q[4]=s[0]-ox;q[5]=s[1]-oy;q[6]=s[2]-oz;q[7]=s[3]-ow; }
    A.swap(B); } }
// ---------------------------------------------------------------- the mountain: the measured one (peak.h). 1 unit = 200 m, its tip at (0,SUM,ZM)
static const float EXT=33,ZM=25,SUM=9.33f,CY=SUM-2.25f,MU=200; static VF Hc; static const int CN=2048;
static inline float bil(const VF&h,int n,float x,float z){ float u=cl((x/EXT+.5f)*(n-1),0,n-1.01f),v=cl(((z-ZM)/EXT+.5f)*(n-1),0,n-1.01f); int i=u,j=v; u-=i;v-=j; const float*q=&h[(size_t)j*n+i]; return (q[0]*(1-u)+q[1]*u)*(1-v)+(q[n]*(1-u)+q[n+1]*u)*v; }
static float n3(float x,float y,float z){ return peak::vn(x,y,z); }
// ---------------------------------------------------------------- the camera
struct Cam{ float x,y,z,f,sx,sy,zf,ap; }; static float FX,FY,FL;
static Cam cam(float t){ Cam c; float e=1-powf(1-cl((t-4.2f)/5.2f),3); c.z=-3.2f*(1-e); c.x=1.5f*(1-e); c.y=CY+.55f*(1-e); c.f=FL; float d=ZM-c.z; c.sx=W*FX-c.f*(0-c.x)/d; c.sy=H*FY+c.f*(SUM-c.y)/d; return c; }
// place on the screen (parts of the width / height) and distance -> world, for the swarm's middle
static V unproj(const Cam&c,float u,float v,float d){ return {c.x+(u*W-c.sx)*d/c.f,c.y-(v*H-c.sy)*d/c.f,c.z+d}; }
static float SD(float t){ return mix(1.32f,3.7f,SS((t-.7f)/3.4f)); } // the swarm's distance from the eye

static peak::Cam pcam(const Cam&c){ peak::Cam q; q.o={c.x*MU,(c.y-SUM)*MU,(c.z-ZM)*MU}; q.fx=c.f;q.sx=c.sx;q.sy=c.sy;q.W=W;q.H=H; return q; }
static float EXPO=.47f,TOP=.985f,FILL=.46f,NIGHT=2.9f;
static inline float mine(float x){ x*=EXPO; x=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f); float d=TOP*powf(cl(x),1/2.2f); float v=powf(d,2.1f),y=.5f*(v+sqrtf(v*v+.048f*v)); return -logf(1-min(y,.995f))/1.05f; } // the photograph's film curve, seen through this film's own curve
struct Look{ V a,b; float h,ft; }; // in sky light, in the sun (both on the way to the film curve), ragged height (units over the foot), how early it sinks into the dark
static inline V vv(peak::P p){ return {p.x,p.y,p.z}; }
static inline float ragged(peak::P p){ return p.y+95*n3(p.x*.0045f,p.y*.0045f,p.z*.0045f)+38*n3(p.x*.017f,p.y*.017f,p.z*.017f); }
static inline float lumi(V c){ return .25f*c.x+.6f*c.y+.15f*c.z; }
static inline float footo(V b,peak::P p){ float l=mine(lumi(b)); float q=p.x/(p.z+5000); return .50f*S(.10f,.37f,-q)+.34f*S(.09f,.36f,q)+.13f*(.50f-cl(l*.9f))+.035f*n3(p.x*.003f,p.y*.003f,p.z*.003f); }
struct Grains{ VF x,y,z,h,ft; vector<V> a,b; float area; vector<u32> ridge,face; }; static Grains T;
static void mountain(const char*dir,const Cam*cs,int nc){ string d=dir; peak::load((d+"/matter_near.npy").c_str(),.5f,(d+"/matter_far.npy").c_str(),2.f); vector<peak::Cam> pc; for(int i=0;i<nc;i++) pc.push_back(pcam(cs[i])); peak::bake(pc.data(),nc);
  Hc.assign((size_t)CN*CN,0);
  #pragma omp parallel for
  for(int j=0;j<CN;j++)for(int i=0;i<CN;i++){ peak::P m=peak::map({(i/(CN-1.f)-.5f)*EXT*MU,0,(j/(CN-1.f)-.5f)*EXT*MU}); float u=m.x/peak::G[0].C+peak::G[0].ox,v=m.z/peak::G[0].C+peak::G[0].oz; int w=!peak::in0(u,v); auto&g=peak::G[w]; if(w){u=m.x/g.C+g.ox;v=m.z/g.C+g.oz;} Hc[(size_t)j*CN+i]=SUM+g.at(g.h2,u,v)*g.C/MU; }
  // one landing place for every grain: evenly over the last picture (a little wider), along a Z curve so that neighbours in the tree land next to each other
  peak::Cam q=pc.back(); const float mg=.10f; float w0=W*(1+2*mg),h0=H*(1+mg); size_t N=(size_t)1<<LV; auto at=[&](float a,float b){ return peak::nrm({(a-q.sx)/q.fx,-(b-q.sy)/q.fx,1}); }; long hit=0,all=0;
  #pragma omp parallel for reduction(+:hit,all)
  for(int j=0;j<300;j++)for(int i=0;i<300;i++){ all++; if(peak::hit(q.o,at((i+.5f)/300*w0-W*mg,(j+.5f)/300*h0),3e4f)>0) hit++; }
  double cell=sqrt(w0*(double)h0*hit/all/(N*1.03)); int gw=w0/cell,gh=h0/cell; T.area=cell*cell*1.03f; int bits=1; while((1<<bits)<max(gw,gh)) bits++; vector<u32> ord; ord.reserve((size_t)gw*gh); for(uint64_t m=0;m<(1ull<<(2*bits));m++){ u32 i=_pext_u64(m,0x5555555555555555ull),j=_pext_u64(m,0xaaaaaaaaaaaaaaaaull); if(i<(u32)gw&&j<(u32)gh) ord.push_back(j<<16|i); }
  vector<float> dt(ord.size());
  #pragma omp parallel for schedule(dynamic,4096)
  for(size_t k=0;k<ord.size();k++){ u32 i=ord[k]&65535,j=ord[k]>>16; dt[k]=peak::hit(q.o,at((i+h1(k*3+1))*cell-W*mg,(j+h1(k*3+2))*cell),3e4f); }
  vector<u32> ok; ok.reserve(N*1.1); for(size_t k=0;k<ord.size();k++) if(dt[k]>0) ok.push_back(k); T.area*=ok.size()/(double)N/1.03; for(auto*v:{&T.x,&T.y,&T.z,&T.h,&T.ft}) v->resize(N); T.a.resize(N);T.b.resize(N); vector<uint8_t> rd(N,0); fprintf(stderr,"%zu places for %zu grains, %.3f pixels each\n",ok.size(),N,T.area);
  #pragma omp parallel for schedule(dynamic,4096)
  for(size_t g=0;g<N;g++){ size_t k=ok[(size_t)(g*(double)ok.size()/N)]; u32 i=ord[k]&65535,j=ord[k]>>16; float a=(i+h1(k*3+1))*cell-W*mg,b=(j+h1(k*3+2))*cell; peak::P dd=at(a,b),p=q.o+dd*dt[k]; T.x[g]=p.x/MU;T.y[g]=SUM+p.y/MU;T.z[g]=ZM+p.z/MU; T.a[g]=vv(peak::light(p,dd,1e5f,1,FILL)); T.b[g]=vv(peak::light(p,dd,-1e5f,1,FILL)); T.h[g]=ragged(p); T.ft[g]=footo(T.b[g],p);
    float y=p.y/MU; if(y>-4.5f&&p.z<600){ float e=H/2622.f*5; float wt=S(-4.5f,-.1f,y); if(peak::hit(q.o,at(a-e,b-e),3e4f)<0&&h1(g*5+9)<.10f+.9f*wt*wt*wt) rd[g]=1; else if(y<-.8f&&lumi(T.b[g])>1.2f&&h1(g*5+9)<.02f) rd[g]=2; } }
  for(size_t g=0;g<N;g++) if(rd[g]) (rd[g]==1?T.ridge:T.face).push_back(g); fprintf(stderr,"%zu ridge and %zu face places for the wind\n",T.ridge.size(),T.face.size()); }
static const float T0=4.93f,TD=1.22f; static inline float yn(float y){ return cl(1+(y-SUM)/8.5f); } static inline float tstart(float y,float h){ return T0+.98f*powf(yn(y),1.3f)+.26f*h; }
static inline float tland(float y){ return tstart(y,.6f)+TD*.93f; }
static inline float front(float t){ float q=(t-T0-.13f-TD*.80f)/.98f; return q<=0?-1e9f:SUM+8.5f*(powf(cl(q),1/1.3f)-1)+(q>1?9:0); } // how high the mountain already stands
struct Light{ float t,fr,fa,fb,fk; bool wide; // the light on the rock at one moment
  Light(float t,bool w):t(t),wide(w){ fr=mix(160,-2900,SS((t-7.45f)/1.9f)); fa=w?.45f:.345f; fb=w?.86f:.575f; fk=mix(.62f,1,S(6.6f,8.7f,t)); }
  float sun(float h,float y)const{ float m=S(fr-60,fr+70,h); return m+(1-m)*.50f*expf(-max(0.f,t-tland(y))*2.6f); }
  V operator()(const V&a,const V&b,float h,float ft,float y,float v)const{ float m=S(fr-60,fr+70,h),age=t-tland(y),heat=.50f*expf(-max(0.f,age)*2.6f); float k=m+(1-m)*heat; V c=a*mix(NIGHT,1,m)+(b-a)*k; float u=S(fa,fb,v+ft)*fk; float g=powf(1-u,1.3f); { float e=1-.86f*u; c.x*=e*(1-.22f*u); c.y*=e*(1-.08f*u); c.z*=e; } auto o=[&](float x){ return -logf(1-min(.995f,g*(1-expf(-1.05f*mine(x)))))/1.05f; }; return {o(c.x),o(c.y),o(c.z)}; } };
struct Surf{ V o; float y,d,c; }; // one pixel of the ray marched mountain
// every ray gets its light and its film curve before the rays of a pixel are averaged: smooth edges of bright snow against black
static void surface(const Cam&c,vector<Surf>&I,int sq,const Light&li){ peak::Cam q=pcam(c); I.resize((size_t)W*H);
  #pragma omp parallel for schedule(dynamic,4)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){ Surf s{}; float n=sq*sq,ft=0,v=(j+.5f-OFF)/HS; int nf=0; s.d=1e9f; for(int k=0;k<sq*sq;k++){ u32 h=j*1000003u+i*7919u+k*104729u; peak::P d=peak::nrm({(i+(k%sq+h1(h))/sq-q.sx)/q.fx,-(j+(k/sq+h1(h+1))/sq-q.sy)/q.fx,1}); float t=peak::hit(q.o,d,3e4f); if(t<0){ if(k==sq&&s.c==0) break; continue; }
      peak::P p=q.o+d*t; float y=SUM+p.y/MU,hh=ragged(p),kk=li.sun(hh,y); s.d=min(s.d,ZM+p.z/MU-c.z); s.y+=y; s.c++; bool f=nf<2; V b{0,0,0},a{0,0,0}; if(f||kk>.004f) b=vv(peak::light(p,d,-1e5f,1,FILL)); if(f){ ft=(ft*nf+footo(b,p))/(nf+1); nf++; } if(kk<.996f) a=vv(peak::light(p,d,1e5f,1,FILL)); else a=b; if(!f&&kk<=.004f) b=a; V L=li(a,b,hh,ft,y,v); s.o=s.o+V{1-expf(-1.05f*L.x),1-expf(-1.05f*L.y),1-expf(-1.05f*L.z)}; }
    if(s.c>0){ s.y/=s.c; auto g=[&](float x){ return -logf(1-min(x/n,.995f))/1.05f; }; s.o={g(s.o.x),g(s.o.y),g(s.o.z)}; s.c/=n; } I[(size_t)j*W+i]=s; } }
// ---------------------------------------------------------------- crystal: a small piece of ice, a light inside
static V PN[4][16]; static float PD[4][16];
static void crystals(){ for(int v=0;v<4;v++)for(int j=0;j<16;j++){ float z=1-2*(j+.5f)/16,a=j*2.399963f+v; float r=sqrtf(1-z*z); V n=nrm({r*cosf(a)+.55f*(h1(j*31+v*7)-.5f),r*sinf(a)+.55f*(h1(j*37+v*11)-.5f),z+.55f*(h1(j*41+v*13)-.5f)}); PN[v][j]=n; PD[v][j]=.70f+.24f*h1(j*43+v*17); } }
struct NB{V c;float r,s;}; static vector<NB> NBS; // the other crystals near this one: they stand in its light and show their own
static inline V env(V d,float t,V at={0,0,0}){ V o={.003f,.004f,.006f}; float sh=1; V gl={0,0,0}; for(auto&b:NBS){ V q=b.c-at; float k=dot(q,d); if(k<=0) continue; float e=(dot(q,q)-k*k)/(b.r*b.r); if(e>1) continue; float c=b.s*S(1,.80f,e); sh*=1-.86f*c; gl=gl+V{.62f,.84f,1.f}*(c*(.035f+1.5f*expf(-e/.012f)+.10f*expf(-e/.12f))); } auto box=[&](V n,V u,float du,float dv,float cu,V col){ float k=dot(d,n); if(k<.05f) return; V p=d*(1/k); V v={n.y*u.z-n.z*u.y,n.z*u.x-n.x*u.z,n.x*u.y-n.y*u.x}; float a=dot(p,u)-cu,b=dot(p,v); float m=S(du,du*.8f,fabsf(a))*S(dv,dv*.93f,fabsf(b)); o=o+col*(m*(.55f+.45f*cosf(b*2.2f/dv))); };
  float s=.35f*sinf(t*.55f); box(nrm({-1,.25f,-.35f}),nrm({.3f,.0f,-1}),.20f,2.4f,s,{7,8.2f,9.4f}); box(nrm({.9f,.3f,.55f}),nrm({-.5f,0,.8f}),.11f,2.6f,-s,{3.0f,5.2f,8.5f}); box({0,1,0},{1,0,0},.10f,1.6f,.4f,{6,7,8}); box(nrm({.2f,-1,.3f}),{1,0,0},.5f,.9f,0,{.10f,.22f,.42f}); return o*sh+gl; }
static V ice(V o,V d,const V*n,const float*D,float t,float core,float&al,float det=0){ al=0; float t0=-1e9f,t1=1e9f,t0b=-1e9f; int a=-1,ab=-1; for(int j=0;j<16;j++){ float k=dot(d,n[j]),q=D[j]-dot(o,n[j]); if(k<0){ float s=q/k; if(s>t0){t0b=t0;ab=a;t0=s;a=j;} else if(s>t0b){t0b=s;ab=j;} } else if(k>0) t1=min(t1,q/k); else if(q<0) return {0,0,0}; }
  if(t0>=t1||a<0) return {0,0,0}; al=1; V N=n[a]; if(ab>=0&&t0-t0b<.045f) N=nrm(n[a]*(.5f+.5f*(t0-t0b)/.045f)+n[ab]*(.5f-.5f*(t0-t0b)/.045f)); V p=o+d*t0;
  float sc=sinf(p.x*61+7*sinf(p.y*9))*sinf(p.y*47+p.z*71); N=nrm(N+V{sinf(p.y*133+p.z*40)*sc,sinf(p.x*151+p.y*30)*sc,sinf(p.z*127+p.x*20)*sc}*.0005f);
  float ci=max(.02f,-dot(d,N)),F=.045f+.955f*powf(1-ci,5); V c=env(d+N*(2*ci),t,p)*F; float fr=0; const V KL=nrm({-1,.25f,-.35f}); if(det>0){ float dif=.10f+.55f*max(0.f,dot(n[a],KL)); // worn: frost along the edges, hair scratches, dust
    V w=p; { V g=n[0],h=nrm(V{n[1].x,n[1].y,n[1].z}-n[0]*dot(n[1],n[0])),k={g.y*h.z-g.z*h.y,g.z*h.x-g.x*h.z,g.x*h.y-g.y*h.x}; w={dot(p,g),dot(p,h),dot(p,k)}; } // fixed to the crystal, turns with it
    float nz=.5f*n3(w.x*9,w.y*9,w.z*9)+.3f*n3(w.x*27,w.y*27,w.z*27)+.2f*n3(w.x*80,w.y*80,w.z*80); fr=S(.16f,0,t0-t0b)*S(-.05f,.45f,nz+.18f)*.75f+.10f*S(.15f,.6f,nz); fr*=det; float sp=.55f+.9f*max(0.f,n3(w.x*150,w.y*150,w.z*150));
    V U=nrm(fabsf(n[a].x)<.8f?V{0,n[a].z,-n[a].y}:V{-n[a].z,0,n[a].x}); { V g=n[(a+1)%16]; U=nrm(g-n[a]*dot(g,n[a])); } V Q={n[a].y*U.z-n[a].z*U.y,n[a].z*U.x-n[a].x*U.z,n[a].x*U.y-n[a].y*U.x}; float x=dot(p,U),y=dot(p,Q),scr=0; for(int k=0;k<9;k++){ u32 hs=a*131+k*17; float an=6.283f*h1(hs),of=.9f*(h1(hs+1)-.5f),ca=cosf(an),sa=sinf(an),dd=fabsf(x*ca+y*sa-of+.03f*sinf(3*(y*ca-x*sa)+k)),al2=y*ca-x*sa,l0=h1(hs+2)-.5f; scr+=S(.0038f,.0008f,dd)*S(.28f,.12f,fabsf(al2-l0))*(.15f+.85f*h1(hs+3)); }
    V cc=w*13; int X=floorf(cc.x),Y=floorf(cc.y),Z=floorf(cc.z); u32 hc=(u32)X*73856093u^(u32)Y*19349663u^(u32)Z*83492791u; float du=0; if(h1(hc)<.07f){ V o2={X+.3f+.4f*h1(hc+1),Y+.3f+.4f*h1(hc+2),Z+.3f+.4f*h1(hc+3)}; V e=cc-o2; du=S(.10f+.10f*h1(hc+4),.03f,sqrtf(dot(e,e))); }
    c=c+V{.72f,.88f,1.f}*(dif*(fr*sp*.55f+det*scr*.55f+det*du*1.1f)); fr=cl(fr+.5f*det*du+.3f*det*scr); } float eta=1/1.46f,k=1-eta*eta*(1-ci*ci); V r=nrm(d*eta+N*(eta*ci-sqrtf(k))); float th=(1-F)*(1-.8f*fr); V tint={.90f,.965f,1};
  for(int b=0;b<7&&th>.015f;b++){ float m=1e9f,m2=1e9f; int q=-1,q2=-1; for(int j=0;j<16;j++){ float kk=dot(r,n[j]); if(kk>1e-5f){ float s=max(0.f,(D[j]-dot(p,n[j]))/kk); if(s<m){m2=m;q2=q;m=s;q=j;} else if(s<m2){m2=s;q2=j;} } } if(q<0) break;
    float s0=cl(-dot(p,r),0,m); V cp=p+r*s0; float d2=dot(cp,cp); c=c+V{.70f,.90f,1.f}*(th*core*(3.4f*expf(-d2/.0022f)+.13f*expf(-d2/.035f)+.007f*expf(-d2/.30f))); float fl=sinf(cp.x*9+cp.y*13+cp.z*5)*sinf(cp.y*17-cp.z*11); c=c+V{.5f,.8f,1}*(th*.006f*max(0.f,fl)*m);
    if(det>0) for(int k=0;k<18;k++){ V bc=n[k%16]*(.62f*cbrtf(h1(k*7+1)))+n[(k*5+3)%16]*(.35f*(h1(k*7+2)-.3f)); float br=.005f+.016f*powf(h1(k*7+3),3); V e=bc-p; float s1=dot(e,r); if(s1<0||s1>m) continue; float q2_=max(0.f,dot(e,e)-s1*s1)/(br*br)+1e-6f; if(q2_<1){ c=c+V{.75f,.9f,1.f}*(det*th*(.015f+.16f*powf(q2_,2.5f)+.9f*S(.12f,.02f,dot(e+nrm(V{1,-.6f,.3f})*(br*.45f)-r*s1,e+nrm(V{1,-.6f,.3f})*(br*.45f)-r*s1)/(br*br)))); th*=1-.35f*det; } }
    p=p+r*m; V nn=n[q]; if(q2>=0&&m2-m<.03f) nn=nrm(n[q]+n[q2]*(.6f*(1-(m2-m)/.03f))); float co=dot(r,nn),k2=1-1.46f*1.46f*(1-co*co); th*=.95f; if(k2>0&&co>0){ float c2=sqrtf(k2),f0=powf(1-c2,5)*.955f+.045f; V ou=nrm(r*1.46f-nn*(1.46f*co-c2)); V E=env(ou,t,p); c=c+V{E.x*tint.x,E.y*tint.y,E.z}*(th*(1-f0)); th*=f0; } r=nrm(r-n[q]*(2*dot(r,n[q]))); }
  return c; }
// ---------------------------------------------------------------- picture levels (0 = full, each next half the size)
static const int NL=7; struct Pic{ int w[NL],h[NL]; VF b[NL]; void init(){ for(int l=0;l<NL;l++){ w[l]=(W>>l)+8; h[l]=(H>>l)+8; b[l].assign((size_t)w[l]*h[l]*4,0); } } void zero(){ for(auto&v:b) memset(v.data(),0,v.size()*4); } };
static inline void dab1(Pic&P,float x,float y,float r,__m128 c,bool fine){ // soft point or disc, light conserved
  if(r<=0){ float X=x+3.5f,Y=y+3.5f; int i=(int)X,j=(int)Y; if(!(X>1&&Y>1)||i>=P.w[0]-2||j>=P.h[0]-2) return; float u=X-i-.5f,v=Y-j-.5f; float wx[3]={.5f*(.5f-u)*(.5f-u),.75f-u*u,.5f*(.5f+u)*(.5f+u)},wy[3]={.5f*(.5f-v)*(.5f-v),.75f-v*v,.5f*(.5f+v)*(.5f+v)};
    for(int b=0;b<3;b++){ float*q=&P.b[0][((size_t)(j+b-1)*P.w[0]+i-1)*4]; __m128 cy=_mm_mul_ps(c,_mm_set1_ps(wy[b])); for(int a=0;a<3;a++) _mm_storeu_ps(q+4*a,_mm_fmadd_ps(cy,_mm_set1_ps(wx[a]),_mm_loadu_ps(q+4*a))); } return; }
  int l=0; float R=r,lim=fine?70.f:6.f; while(R>lim&&l<NL-1){R*=.5f;l++;} float k=1.f/(1<<l),X=x*k+4-.5f*0,Y=y*k+4; int w=P.w[l],h=P.h[l]; int x0=max(0,(int)floorf(X-R-1)),x1=min(w-1,(int)ceilf(X+R+1)),y0=max(0,(int)floorf(Y-R-1)),y1=min(h-1,(int)ceilf(Y+R+1)); if(x0>x1||y0>y1) return;
  float in=1/(3.14159f*(R*R+.0833f)); // energy per pixel of this level; the levels are brought back up with the same scale
  c=_mm_mul_ps(c,_mm_set1_ps(in*k*k)); for(int j=y0;j<=y1;j++){ float dy=j+.5f-Y; float*q=&P.b[l][((size_t)j*w+x0)*4]; for(int i=x0;i<=x1;i++,q+=4){ float dx=i+.5f-X,d=sqrtf(dx*dx+dy*dy),e=R+.5f-d; if(e<=0) continue; e=min(e,1.f)*(.82f+.36f*(d/R)*(d/R)); _mm_storeu_ps(q,_mm_fmadd_ps(c,_mm_set1_ps(e),_mm_loadu_ps(q))); } } }
static inline void dab(Pic&P,float x,float y,float r,__m128 c,bool fine){ if(r<=.9f) dab1(P,x,y,0,c,fine); else if(r>=1.9f) dab1(P,x,y,r,c,fine); else { float k=S(.9f,1.9f,r); dab1(P,x,y,0,c*_mm_set1_ps(1-k),fine); dab1(P,x,y,r,c*_mm_set1_ps(k),fine); } } // the finest point grows into a disc without a step
static void up(const VF&s,int sw,int sh,VF&o,int ow,int oh,float g){ // adds the half size picture s (margins of 4) with a smooth kernel
  #pragma omp parallel for
  for(int j=0;j<oh;j++){ float v=(j+.5f-4)*.5f+4-.5f; int J=(int)floorf(v); v-=J; if(J<1||J>=sh-2) continue; float wy[4]={(1-v)*(1-v)*(1-v)/6,(3*v*v*v-6*v*v+4)/6,(-3*v*v*v+3*v*v+3*v+1)/6,v*v*v/6}; for(int i=0;i<ow;i++){ float u=(i+.5f-4)*.5f+4-.5f; int I=(int)floorf(u); u-=I; if(I<1||I>=sw-2) continue; float wx[4]={(1-u)*(1-u)*(1-u)/6,(3*u*u*u-6*u*u+4)/6,(-3*u*u*u+3*u*u+3*u+1)/6,u*u*u/6};
      __m128 a=_mm_setzero_ps(); for(int b=0;b<4;b++){ const float*q=&s[((size_t)(J+b-1)*sw+I-1)*4]; __m128 r=_mm_mul_ps(_mm_loadu_ps(q),_mm_set1_ps(wx[0])); for(int k=1;k<4;k++) r=_mm_fmadd_ps(_mm_loadu_ps(q+4*k),_mm_set1_ps(wx[k]),r); a=_mm_fmadd_ps(r,_mm_set1_ps(wy[b]),a); } float*q=&o[((size_t)j*ow+i)*4]; _mm_storeu_ps(q,_mm_fmadd_ps(a,_mm_set1_ps(g),_mm_loadu_ps(q))); } } }
static void down(const VF&s,int sw,int sh,VF&o,int ow,int oh){ // half size (margins of 4 on both)
  static const float k[4]={.125f,.375f,.375f,.125f};
  #pragma omp parallel for
  for(int j=0;j<oh;j++)for(int i=0;i<ow;i++){ int I=(i-4)*2+4,J=(j-4)*2+4; __m128 a=_mm_setzero_ps(); for(int b=0;b<4;b++)for(int c=0;c<4;c++){ int x=I+c-1,y=J+b-1; if(x<0||y<0||x>=sw||y>=sh) continue; a=_mm_fmadd_ps(_mm_loadu_ps(&s[((size_t)y*sw+x)*4]),_mm_set1_ps(k[b]*k[c]),a); } _mm_storeu_ps(&o[((size_t)j*ow+i)*4],a); } }
// ---------------------------------------------------------------- where a grain is
struct Now{ float t; V o; float ca,sa,wa,wt; }; 
static Now now(float t,const Cam&c){ Now n; n.t=t; float d=SD(t); n.o=unproj(c,FX+(.5f-FX)*.7f-.19f*S(3.6f,5.0f,t)*(W>H?.3f:1.f),(OFF+HS*mix(.47f,.45f,S(1,4,t)))/H,d); float a=.10f*t+.55f*max(0.f,t-1.6f)*S(1.6f,4.2f,t); n.ca=cosf(a); n.sa=sinf(a); n.wa=S(2.55f,4.55f,t); n.wt=t; return n; }
static inline void swarm(const Now&n,float&x,float&y,float&z){ float a=x*n.ca-z*n.sa,b=x*n.sa+z*n.ca; x=a;z=b; float A=n.wa,t=n.wt; { float u=x*.301f+y*.622f+z*.723f,v=x*.900f-y*.436f,w=x*.315f+y*.651f-z*.691f; u*=1+.35f*A; v*=1-.95f*A; w*=1-.50f*A; x=u*.301f+v*.900f+w*.315f; y=u*.622f-v*.436f+w*.651f; z=u*.723f-w*.691f; } // shears one after the other: folds and eddies, nothing is squeezed
  y+=A*.75f*sinf(.80f*z+.9f*t+.4f); x+=A*.60f*sinf(1.15f*y-1.1f*t+1.9f); z+=A*.62f*sinf(1.35f*x+.8f*t); y+=A*.30f*sinf(2.4f*x+1.7f*z-1.3f*t); x+=A*.21f*sinf(3.3f*y-1.6f*z+1.5f*t+.7f); z+=A*.17f*sinf(4.6f*y+2.1f*x-1.9f*t);
  y+=A*.075f*sinf(7.3f*x-3.7f*z+2.3f*t); x+=A*.062f*sinf(9.1f*y+4.3f*z-2.6f*t); x+=n.o.x;y+=n.o.y;z+=n.o.z; }
int main(int c,char**v){ W=atoi(v[3]);H=atoi(v[4]);FPS=atof(v[5]); int f0=atoi(v[6]),f1=atoi(v[7]),fs=atoi(v[8]); if(c>9) LV=atoi(v[9]); mkdir(v[2],0755); clockinit(); crystals(); bool wide=W>H; HS=wide?min((float)H,W*9/16.f):H; OFF=(H-HS)/2; FX=wide?.66f:.5f; FY=wide?(OFF+.30f*HS)/H:.27f; FL=wide?HS*1.75f:W*2.45f; { Cam cs[4]={cam(5.6f),cam(6.4f),cam(7.4f),cam(10)}; mountain(v[1],cs,4); }
  int nt=omp_get_max_threads(); vector<Pic> P(nt); for(auto&p:P) p.init(); Pic B; B.init(); VF A0,A1,TT; int have=-1; float px=HS*(wide?1.5f:1.f)/2622.f; vector<Surf> sf; float sfz=1e9f; const float SH=.5f/min(FPS,60.f)*(FPS<30?.5f:1);
  vector<int> todo; if(getenv("LIST")){ FILE*q=fopen(getenv("LIST"),"r"); int a; while(fscanf(q,"%d",&a)==1) todo.push_back(a); fclose(q); } else for(int a=f0;a<=f1;a+=fs) todo.push_back(a);
  for(int fr:todo){ string fn=string(v[2])+"/"; char b[32]; sprintf(b,"%04d.png",fr); fn+=b; if(FILE*q=fopen(fn.c_str(),"rb")){fclose(q);continue;} double w0=omp_get_wtime(); float t=fr/FPS,t2=t+SH; int K=0; while(K<LV&&st[K+1]<t2) K++; bool full=t>=st[24]+du[24];
    if(full&&have==1){} else { tree(K,t,A0,TT); if(!full) tree(K,t2,A1,TT); have=full; } const VF&Q0=A0,&Q1=full?A0:A1; Cam C=cam(t),D=cam(t2); Now n0=now(t,C),n1=now(t2,D); long N=1L<<K; float pr=prog(t);  
    #pragma omp parallel for
    for(int i=0;i<nt;i++) P[i].zero();
    float sd=SD(t),zf=t<4.9f?mix(sd*.60f,sd,SS((t-.15f)/1.15f)):mix(SD(5),ZM-C.z,S(5.1f,6.5f,t)); zf=mix(zf,sd*.93f,S(1.5f,3.5f,t)*(1-S(4.8f,5.2f,t))); float ap=mix(mix(.030f,.011f,S(3.2f,4.6f,t)),.0045f,S(5.1f,5.7f,t));
    // light of one grain: every doubling shares it out, but the whole grows
    float E=1; for(int k=1;k<=K;k++) E*=mix(.5f,ES(k),ek(k,t)); if(LV<24&&K==LV) for(int k=LV+1;k<=24;k++) E*=2*mix(.5f,ES(k),ek(k,t));
    float r0=.188f*powf(.70f,pr)*mix(1,1.5f,S(1,6,pr)); // radius of a crystal
    // ------------------------ crystals while they are large enough to be seen as such
    float rs=r0*C.f/sd; float cw=S(1.1f,2.6f,rs/px)*(1-S(7.6f,10.8f,pr));
    if(cw>0&&K<=17){ struct G{V p;float r;int i;}; vector<G> g(N); for(long i=0;i<N;i++){ float x=Q0[4*i],y=Q0[4*i+1],z=Q0[4*i+2]; swarm(n0,x,y,z); g[i]={{x,y,z},r0*(1+.25f*(h1(i*5+K)-.5f)*S(4,7,pr)),(int)i}; } sort(g.begin(),g.end(),[](const G&a,const G&b){return a.p.z>b.p.z||(a.p.z==b.p.z&&a.i>b.i);}); float occ=1-S(4.5f,6.f,pr); float fade=S(.0f,.9f,t); { float q=1; for(int k=1;k<=K;k++) q*=mix(.5f,1,ek(k,t)); fade*=powf(q,1-occ); } float ci=mix(1.f,5.f,S(3.5f,9.5f,pr));
      auto one=[&](const G&q,Pic&O,bool par){ float d=q.p.z-C.z; if(d<.12f) return; float X=C.sx+C.f*(q.p.x-C.x)/d,Y=C.sy-C.f*(q.p.y-C.y)/d,R=q.r*C.f/d,co=ap*C.f*fabsf(1/d-1/zf); if(co>R*3&&N>256) { dab(O,X,Y,co,_mm_setr_ps(.3f,.42f,.5f,0)*_mm_set1_ps(R*R*3.1f*cw*ci*fade),true); return; } float ex=R*1.12f+co+2; if(X+ex<0||Y+ex<0||X-ex>W||Y-ex>H) return;
        float a[3]={.4f+.35f*t,.7f+.5f*t,.2f*t}; for(int k=1;k<=K;k++){ int nd=q.i>>(K-k); float e=ek(k,t),s=(nd&1)?1:-1; u32 hs=(nd>>1)*97+k*1013; for(int m=0;m<3;m++) a[m]+=e*s*2.2f*(h1(hs+m*7)-.5f); } float cx=cosf(a[0]),sx=sinf(a[0]),cy=cosf(a[1]),sy=sinf(a[1]),cz=cosf(a[2]),sz=sinf(a[2]);
        V n[16]; int vr=0; for(int j=0;j<16;j++){ V m=PN[vr][j]; m={m.x,m.y*cx-m.z*sx,m.y*sx+m.z*cx}; m={m.x*cy+m.z*sy,m.y,-m.x*sy+m.z*cy}; n[j]={m.x*cz-m.y*sz,m.x*sz+m.y*cz,m.z}; }
        float det=S(28*px,90*px,R); if(par){ NBS.clear(); for(auto&w:g) if(w.i!=q.i){ V e=(w.p-q.p)*(1/q.r); float l=sqrtf(dot(e,e))/(w.r/q.r); if(l<9) NBS.push_back({e,.88f*w.r/q.r,S(.35f,1.5f,l)*occ}); } } float sc=co>7?co/7:1; float cr=co/sc,Rs=R/sc; int m=(int)ceilf(Rs*1.12f+cr+2),w=2*m+1; vector<float> im(w*w*4,0.f),bl; int ss=Rs>40?3:Rs>6?3:4; float fx=X/sc,fy=Y/sc; int ix=(int)floorf(fx),iy=(int)floorf(fy); int mr=(int)ceilf(Rs*1.12f+1);
        #pragma omp parallel for if(par) schedule(dynamic,8)
        for(int j=m-mr;j<=m+mr;j++)for(int i=m-mr;i<=m+mr;i++){ V s={0,0,0}; float al=0; for(int u=0;u<ss*ss;u++){ float gx=(ix+i-m+(u%ss+.5f)/ss-fx)/Rs,gy=-(iy+j-m+(u/ss+.5f)/ss-fy)/Rs; if(gx*gx+gy*gy>1.25f) continue; float l; V e=ice({gx,gy,-3},{0,0,1},n,PD[vr],t,2.4f,l,det); float lm=max(e.x,max(e.y,e.z)); if(lm>14) e=e*(14/lm); s=s+e; al+=l; } float k=1.f/(ss*ss); float*o=&im[(j*w+i)*4]; o[0]=s.x*k;o[1]=s.y*k;o[2]=s.z*k;o[3]=al*k; }
        if(cr>.4f){ bl.assign(w*w*4,0.f); vector<array<float,3>> ker; float sum=0; int kr=(int)ceilf(cr+.5f); for(int y=-kr;y<=kr;y++)for(int x=-kr;x<=kr;x++){ float dd=sqrtf(x*x+y*y),e=cl(cr+.5f-dd)*(.80f+.4f*dd*dd/(cr*cr+.3f)); if(e>0){ker.push_back({(float)x,(float)y,e});sum+=e;} }
          #pragma omp parallel for if(par) schedule(dynamic,8)
          for(int j=kr;j<w-kr;j++)for(int i=kr;i<w-kr;i++){ __m128 a=_mm_setzero_ps(); for(auto&k:ker) a=_mm_fmadd_ps(_mm_loadu_ps(&im[((j+(int)k[1])*w+i+(int)k[0])*4]),_mm_set1_ps(k[2]/sum),a); _mm_storeu_ps(&bl[(j*w+i)*4],a); } im.swap(bl); }
        float bg=cw*fade*mix(1.f,(.6f+.8f*h1(q.i*11+3))*ci,S(3,8,pr)); int x0=max(0,(int)(X-ex)),x1=min(W-1,(int)(X+ex)),y0=max(0,(int)(Y-ex)),y1=min(H-1,(int)(Y+ex));
        #pragma omp parallel for if(par)
        for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){ float u=(i+.5f)/sc-.5f-ix+m,vv=(j+.5f)/sc-.5f-iy+m; int I=(int)floorf(u),J=(int)floorf(vv); if(I<0||J<0||I>=w-1||J>=w-1) continue; u-=I;vv-=J; const float*q0=&im[(J*w+I)*4]; __m128 a=_mm_loadu_ps(q0)*_mm_set1_ps((1-u)*(1-vv))+_mm_loadu_ps(q0+4)*_mm_set1_ps(u*(1-vv))+_mm_loadu_ps(q0+4*w)*_mm_set1_ps((1-u)*vv)+_mm_loadu_ps(q0+4*w+4)*_mm_set1_ps(u*vv); float al=((float*)&a)[3]*occ*.93f; float*o=&O.b[0][((size_t)(j+4)*O.w[0]+i+4)*4]; _mm_storeu_ps(o,_mm_loadu_ps(o)*_mm_set1_ps(1-al)+a*_mm_set1_ps(bg)); } };
      if(N<=64) for(auto&q:g) one(q,P[0],true); else { NBS.clear();
        #pragma omp parallel for schedule(dynamic,16)
        for(long i=0;i<N;i++) one(g[i],P[omp_get_thread_num()],false); } }
    // ------------------------ all grains as points
    float pw=1-cw; bool fly=t2>T0; float fr_=front(t); Light li(t,wide); bool sur=t>T0+.6f; if(sur&&sfz!=C.z){ surface(C,sf,getenv("SPP")?atoi(getenv("SPP")):4,li); sfz=C.z; } E*=mix(2.5f,1,S(10.5f,16.5f,pr))*(1-.42f*S(3.95f,4.25f,t)*(1-S(4.4f,4.9f,t))); float base=E*px*px*7000.f; bool fine=N<=65536; 
    float thr=1+.80f*S(3.3f,4.5f,t); float gA=T.area*powf((ZM-cam(10).z)/(ZM-C.z),2);
    if(pw>0){
    #pragma omp parallel for schedule(dynamic,1)
    for(long bk=0;bk<(N+4095)/4096;bk++){ const int BN=4096; Pic&O=P[omp_get_thread_num()]; long i0=bk*4096; int m=min((long)BN,N-i0); alignas(64) float X[2][BN],Y[2][BN],Z[2][BN],L[BN],SE[2][BN]; const float*q0=&Q0[4*i0],*q1=&Q1[4*i0];
      for(int s=0;s<2;s++){ const float*q=s?q1:q0; const Now nn=s?n1:n0; float*x=X[s],*y=Y[s],*z=Z[s];
        #pragma omp simd
        for(int i=0;i<m;i++){ float a=q[4*i],b=q[4*i+1],cc=q[4*i+2]; swarm(nn,a,b,cc); x[i]=a;y[i]=b;z[i]=cc; } }
      #pragma omp simd
      for(int i=0;i<m;i++) L[i]=expf(q0[4*i+3]*thr-1.05f*(thr*thr-1));
      if(fly) for(int s=0;s<2;s++){ float tt=s?t2:t; const Now&nn=s?n1:n0; float*x=X[s],*y=Y[s],*z=Z[s]; for(int i=0;i<m;i++){ long g=i0+i; float h=h1(g*3+5),u=(tt-tstart(T.y[g],h))/TD; SE[s][i]=u; if(u<=0) continue; float qx=T.x[g],qy=T.y[g],qz=T.z[g]; if(u>=1){x[i]=qx;y[i]=qy;z[i]=qz;continue;}
          // the wind carries them: down from the left, all the same way, small slow eddies; far from the mountain the river bends into it
          float s1=mix(SS(u),1-(1-u)*(1-u),.35f); float w0=(1-s1)*(1-s1)*(1-s1),w1=3*s1*(1-s1)*(1-s1),w2=3*s1*s1*(1-s1),w3=s1*s1*s1; float dx=qx,dy=qy-SUM; float ed=.16f*(1-s1)*s1*4; float ex=ed*sinf(1.3f*qy+.9f*qz+2.1f*tt),ey=ed*.7f*sinf(1.1f*qx+1.7f*tt+.6f*qz);
          float bx=-2.3f+.55f*dx,by=SUM+1.9f+.42f*dy,bz=qz-5.5f, ax=-1.3f+.30f*dx,ay=SUM+1.2f+.22f*dy,az=nn.o.z+5.5f+.18f*(qz-ZM); x[i]=w0*x[i]+w1*ax+w2*bx+w3*qx+ex; y[i]=w0*y[i]+w1*ay+w2*by+w3*qy+ey; z[i]=w0*z[i]+w1*az+w2*bz+w3*qz; } }
      for(int i=0;i<m;i++){ long g=i0+i; float cr=.86f,cg=.95f,cb=1.f,I=base*L[i]*pw; float hc=h1(g*7+2); { float d=hc*hc; cr=mix(.82f,.10f,d);cg=mix(.95f,.42f,d); } float al=1; bool wind=false,rim=false;
        if(fly&&SE[0][i]>0){ float u=SE[0][i],y=T.y[g],tl=tland(y),ho=S(tl+.12f,tl+.72f,t);
          if(ho>=1||(u>=1&&(hu(g*11+3)%36)==0&&t>7.0f)){ float hs=h1(g*41+9); if((hu(g*11+3)%36)==0){ // spindrift: from the summit and the left ridge, blown to the right; a little of it along the lit face
              bool fc=h1(g*43+1)<.16f; auto&src=fc?T.face:T.ridge; if(src.empty()||t<7.0f) continue; float life=2.6f+3.4f*h1(g*13+1),ph=(t+30)/life+h1(g*17+2); int cy=(int)ph; float a=(ph-cy)*life; u32 q=src[hu(g*19+cy*101)%src.size()]; float px_=T.x[q],py=T.y[q],pz=T.z[q],hz=h1(g*29+cy),hv=h1(g*31+cy); float te0=t-a; float gw_=.5f+.5f*sinf(te0*1.9f+1.6f*sinf(te0*.8f+px_)+py*1.6f); gw_=.10f+1.5f*gw_*gw_*gw_;
              for(int s=0;s<2;s++){ float b=a+(s?t2-t:0),tt=s?t2:t,sp=fc?.20f:.42f+.22f*hv,qd=b*sp; float xx=px_+qd; float tu=fc?.25f:1; X[s][i]=xx+tu*.035f*b*sinf(4.1f*py+2.f*tt+7*hz); Y[s][i]=py+.01f+(fc?-.035f*b:.055f*b*(hz-.25f)-.012f*b*b)+tu*(.060f*b*sinf(2.3f*xx-1.7f*tt+1.3f*pz)+.030f*b*sinf(5.7f*xx-3.1f*tt+2*py)+.014f*b*sinf(12.7f*xx-5.3f*tt+9*hz)); Z[s][i]=pz-.06f+.10f*b*(hz-.5f); }
              float A=S(.05f,1.7f,a)*powf(1-a/life,1.4f)*S(7.0f,8.5f,t); float sun=S(li.fr-60,li.fr+70,T.h[q]); I=px*px*A*gw_*(fc?.05f:.075f)*(.05f+sun)*(.35f+1.6f*hs*hs*hs+(hs>.997f?9.f:0.f)); cr=.80f;cg=.92f;cb=1; al=1; wind=true; rim=!fc; }
            else if(hs>.9994f&&lumi(T.b[g])>1.4f){ V cc=li(T.a[g],T.b[g],T.h[g],T.ft[g],y,(C.sy-C.f*(y-C.y)/(T.z[g]-C.z)-OFF)/HS); float tw=.5f+.5f*sinf(t*(.8f+1.7f*h1(g*47))+6.283f*h1(g*53)); I=px*px*2.2f*tw*tw*S(li.fr-60,li.fr+70,T.h[g]); cr=cc.x;cg=cc.y;cb=cc.z; } else continue; }
          else { float k=S(.50f,.95f,u),v_=(C.sy-C.f*(y-C.y)/(T.z[g]-C.z)-OFF)/HS; V cc=li(T.a[g],T.b[g],T.h[g],T.ft[g],y,v_)*(gA*(1-ho)); float air=S(.04f,.30f,u); float br_=hc<.05f?3.0f:.05f; float I0=I*mix(1,br_,air); float land=mix(hc<.05f?1.6f:.10f,1,S(.86f,1.f,u)); cc=cc*land; { float w=mix(1,0,S(.8f,1,u)); cc.x*=1-.30f*w; cc.y*=1-.09f*w; } cr=mix(cr*I0,cc.x,k);cg=mix(cg*I0,cc.y,k);cb=mix(cb*I0,cc.z,k); I=1; } }
        float d0=Z[0][i]-C.z,d1=Z[1][i]-D.z; if(d0<.16f||d1<.16f) continue; if(wide&&fly&&t>5.67f&&d0<6){ al*=1-S(5.67f,5.92f,t)*(1-S(4.f,6.f,d0)); if(al<=0) continue; } /* no stray grain right in front of the lens during the pour */ float i0_=1/d0,i1_=1/d1; float x0=C.sx+C.f*(X[0][i]-C.x)*i0_,y0=C.sy-C.f*(Y[0][i]-C.y)*i0_,x1=D.sx+D.f*(X[1][i]-D.x)*i1_,y1=D.sy-D.f*(Y[1][i]-D.y)*i1_; if(max(x0,x1)<-150||min(x0,x1)>W+150||max(y0,y1)<-150||min(y0,y1)>H+150) continue;
        if(sur&&d0>8&&SE[0][i]<1){ int a=x0,b=y0; if(a>=0&&b>=0&&a<W&&b<H){ const Surf&q=sf[(size_t)b*W+a]; if(q.c>0&&q.y<fr_) al*=1-S(.05f,.35f,d0-q.d); } if(al<=0) continue; } else if(wind){ int a=x0,b=y0; if(a>=0&&b>=0&&a<W&&b<H){ const Surf&q=sf[(size_t)b*W+a]; if(q.c>0) al*=(1-S(.05f,.35f,d0-q.d))*(rim?.10f:1)*S(.03f,.20f,lumi(q.o)); } if(al<=0) continue; }
        float far_=fly&&SE[0][i]>0?S(.20f,.80f,SE[0][i]):0; float ps=mix(min(12.f,powf(sd*i0_,1.6f)),1,far_); __m128 col=_mm_setr_ps(cr*I,cg*I,cb*I,0)*_mm_set1_ps(ps*al*S(.16f,.5f,d0)); float r=min(260.f*px,ap*C.f*fabsf(i0_-1/zf)); r=sqrtf(r*r+powf(r0*.8f*C.f*i0_,2)*(1-far_)); float dx=x1-x0,dy=y1-y0,len=sqrtf(dx*dx+dy*dy); int M=min(56,1+(int)(len/max(1.15f,r*.45f))); if(M==1){ dab(O,x0+dx*.5f,y0+dy*.5f,r,col,fine); continue; } col=col*_mm_set1_ps(1.f/M); float j=h1(g*31); for(int k=0;k<M;k++){ float s=(k+j)/M; dab(O,x0+dx*s,y0+dy*s,r,col,fine); } } } }
    if(sur){ // the rock itself takes over from the grains that have landed
      #pragma omp parallel for schedule(dynamic,8)
      for(int j=0;j<H;j++)for(int i=0;i<W;i++){ const Surf&q=sf[(size_t)j*W+i]; if(q.c<=0) continue; float tl=tland(q.y),ho=S(tl+.12f,tl+.72f,t); if(ho<=0) continue; const V&cc=q.o; float*o=&P[0].b[0][((size_t)(j+4)*P[0].w[0]+i+4)*4]; o[0]+=cc.x*ho;o[1]+=cc.y*ho;o[2]+=cc.z*ho; } }
    // ------------------------ together, glow, film curve
    for(int l=0;l<NL;l++){ size_t n=P[0].b[l].size();
      #pragma omp parallel for simd
      for(size_t i=0;i<n;i++){ float s=0; for(int k=0;k<nt;k++) s+=P[k].b[l][i]; P[0].b[l][i]=s; } }
    for(int l=NL-1;l>0;l--) up(P[0].b[l],P[0].w[l],P[0].h[l],P[0].b[l-1],P[0].w[l-1],P[0].h[l-1],1);
    B.b[0]=P[0].b[0]; for(int l=1;l<NL;l++) down(B.b[l-1],B.w[l-1],B.h[l-1],B.b[l],B.w[l],B.h[l]); float gq=mix(1,.20f,S(5.6f,6.8f,t)),gw[NL]={0,.022f*gq,.018f*gq,.014f*gq,.011f*gq,.009f*gq,.008f*gq};
    for(int l=1;l<NL;l++) for(auto&x:B.b[l]) x*=1; for(int l=NL-1;l>0;l--){ VF&T=l>1?B.b[l-1]:P[0].b[0]; if(l>1){ for(auto&x:T) x*=gw[l-1]; } if(l==NL-1) for(auto&x:B.b[l]) x*=gw[l]; up(B.b[l],B.w[l],B.h[l],T,B.w[l-1],B.h[l-1],1); }
    vector<uint8_t> raw((size_t)(W*6+1)*H); const VF&I=P[0].b[0]; float ex=getenv("EX")?atof(getenv("EX")):1.f;
    #pragma omp parallel for
    for(int j=0;j<H;j++){ uint8_t*o=&raw[(size_t)j*(W*6+1)]; *o++=0; for(int i=0;i<W;i++){ const float*q=&I[((size_t)(j+4)*P[0].w[0]+i+4)*4]; float u=(i+.5f)/W-.5f,w=(j+.5f)/H-.5f; float vg=1-S(.36f,.52f,fabsf(u))*mix(.75f,.35f,S(5.6f,7,t)); vg*=1-S(.38f,.51f,fabsf(w))*.8f; float r=q[0]*ex*vg,g=q[1]*ex*vg,bb=q[2]*ex*vg; auto T=[](float x){ x=1-expf(-x*1.05f); x=x*x*(1.f)/(x+.012f); return powf(x,1/2.1f); }; float a[3]={T(r),T(g),T(bb)}; for(int k=0;k<3;k++){ float n=h1(i*7919u+j*104729u+fr*15485863u+k*31u)+h1(i*6133u+j*7907u+fr*32452843u+k*37u)-1; u32 q16=(u32)cl(a[k]*65535+.5f+n*32*(a[k]>.002f),0,65535); *o++=q16>>8; *o++=q16&255; } } }
    // png without packing
    static u32 ct[256]; if(!ct[1]) for(u32 i=0;i<256;i++){u32 q=i;for(int k=0;k<8;k++)q=q&1?0xedb88320u^(q>>1):q>>1;ct[i]=q;} FILE*fo=fopen((fn+".tmp").c_str(),"wb"); auto chunk=[&](const char*ty,const vector<uint8_t>&d){ u32 n=d.size(); uint8_t l[4]={(uint8_t)(n>>24),(uint8_t)(n>>16),(uint8_t)(n>>8),(uint8_t)n}; fwrite(l,1,4,fo); u32 q=~0u; for(int i=0;i<4;i++)q=ct[(q^ty[i])&255]^(q>>8); for(uint8_t x:d)q=ct[(q^x)&255]^(q>>8); q=~q; fwrite(ty,1,4,fo); fwrite(d.data(),1,n,fo); uint8_t e[4]={(uint8_t)(q>>24),(uint8_t)(q>>16),(uint8_t)(q>>8),(uint8_t)q}; fwrite(e,1,4,fo); };
    fwrite("\x89PNG\r\n\x1a\n",1,8,fo); vector<uint8_t> hd={(uint8_t)(W>>24),(uint8_t)(W>>16),(uint8_t)(W>>8),(uint8_t)W,(uint8_t)(H>>24),(uint8_t)(H>>16),(uint8_t)(H>>8),(uint8_t)H,16,2,0,0,0}; chunk("IHDR",hd); vector<uint8_t> z={0x78,1}; { const int NP=16; vector<vector<uint8_t>> pz(NP); vector<uLong> pa(NP); vector<size_t> pn(NP); size_t rw=W*6+1;
      #pragma omp parallel for schedule(dynamic,1)
      for(int k=0;k<NP;k++){ size_t a=(size_t)H*k/NP*rw,b=(size_t)H*(k+1)/NP*rw; pn[k]=b-a; pa[k]=adler32(1,&raw[a],b-a); z_stream q{}; deflateInit2(&q,1,Z_DEFLATED,-15,9,Z_DEFAULT_STRATEGY); pz[k].resize(deflateBound(&q,b-a)+64); q.next_in=&raw[a]; q.avail_in=b-a; q.next_out=pz[k].data(); q.avail_out=pz[k].size(); deflate(&q,k==NP-1?Z_FINISH:Z_FULL_FLUSH); pz[k].resize(pz[k].size()-q.avail_out); deflateEnd(&q); }
      uLong ad=pa[0]; for(int k=1;k<NP;k++) ad=adler32_combine(ad,pa[k],pn[k]); for(auto&p:pz) z.insert(z.end(),p.begin(),p.end()); for(int s=24;s>=0;s-=8) z.push_back(ad>>s); } chunk("IDAT",z); chunk("IEND",{}); fclose(fo); rename((fn+".tmp").c_str(),fn.c_str());
    fprintf(stderr,"%d t=%.2f K=%d pr=%.1f cw=%.2f %.1fs\n",fr,t,K,pr,cw,omp_get_wtime()-w0); } }
