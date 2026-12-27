// peak.h: the measured Matterhorn (heights: swissALTI3D, open data, source: Federal Office of Topography swisstopo), lit like a photograph.
// World: metres, y up, summit tip at (0,0,0). The film looks along +z: x to the right, z away from the camera (camera at z = -5000).
//   peak::load("matter_near.npy",.5f,"matter_far.npy",2.f);          about 10 s, 3 GB
//   peak::bake(cams,ncams);                                          once, 2 to 5 minutes: sun, sky and snow light of every cell the cameras can see (PEAK_CACHE=file keeps it)
//   float t=peak::hit(o,d,tmax);  P p=o+d*t;                         < 0 = sky
//   P c=peak::light(p,d,front,key,fill);                             linear RGB; front = height in metres (0 = tip, -1500 = foot) down to which the first light has come
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <omp.h>
namespace peak { typedef float f; using std::vector; using std::min; using std::max;
struct P{f x,y,z;}; static inline P operator+(P a,P b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline P operator-(P a,P b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline P operator*(P a,f s){return{a.x*s,a.y*s,a.z*s};} static inline P operator*(P a,P b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline f dot(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline P nrm(P a){return a*(1/sqrtf(dot(a,a)+1e-30f));} static inline P cross(P a,P b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline f cl(f x,f a=0,f b=1){return x<a?a:x>b?b:x;} static inline f S(f a,f b,f x){x=cl((x-a)/(b-a));return x*x*(3-2*x);} static inline f mix(f a,f b,f t){return a+(b-a)*t;}
struct Rn{uint64_t s; f operator()(){ s=s*6364136223846793005ull+1442695040888963407ull; uint32_t x=((s>>18)^s)>>27; int r=s>>59; x=(x>>r)|(x<<((-r)&31)); return (x>>8)*(1/16777216.f);} };
static inline uint32_t hu(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;} static inline f h1(uint32_t x){return (hu(x)>>8)*(1/16777216.f);}
static f vn(f x,f y,f z){ int X=floorf(x),Y=floorf(y),Z=floorf(z); x-=X;y-=Y;z-=Z; f u=x*x*(3-2*x),v=y*y*(3-2*y),w=z*z*(3-2*z); auto g=[&](int a,int b,int c){return h1((uint32_t)(X+a)*73856093u^(uint32_t)(Y+b)*19349663u^(uint32_t)(Z+c)*83492791u);}; return 2*mix(mix(mix(g(0,0,0),g(1,0,0),u),mix(g(0,1,0),g(1,1,0),u),v),mix(mix(g(0,0,1),g(1,0,1),u),mix(g(0,1,1),g(1,1,1),u),v),w)-1; }
// ---- the look: change here
static f VIEW=72,SUNA=-88,SUNE=22,SNOW=.605f; static P KEY={2.75f,2.93f,3.10f},SKY={.066f,.112f,.185f}; static f RIM=.10f,WALL=1;
static P sun,rt,bk; // in map directions (x east, z south)
struct Cell{ uint16_t d,s,b; uint8_t g,w; }; // sun, sky, bounce, rock grey, snow
struct Grid{ int n=0; f C=1; f ox=0,oz=0,top=0; vector<f> h,h2,h3; vector<vector<f>> M; vector<int> mn; f HB=0; vector<Cell> L; vector<uint8_t> see; // ox, oz: the summit in cells
  inline f at(const vector<f>&g,f x,f z)const{ f u=cl(x,0,n-1.01f),v=cl(z,0,n-1.01f); int i=u,j=v; u-=i;v-=j; const f*q=&g[(size_t)j*n+i]; return (q[0]*(1-u)+q[1]*u)*(1-v)+(q[n]*(1-u)+q[n+1]*u)*v; }
  void blur(const vector<f>&a,int r,vector<f>&o){ vector<f> b(a.size()); o.resize(a.size()); for(int pass=0;pass<2;pass++){ const vector<f>&s=pass?o:a;
      #pragma omp parallel for
      for(int j=0;j<n;j++){ double q=0; const f*A=&s[(size_t)j*n]; f*B=&b[(size_t)j*n]; for(int i=-r;i<=r;i++) q+=A[min(max(i,0),n-1)]; for(int i=0;i<n;i++){ B[i]=q/(2*r+1); q+=A[min(i+r+1,n-1)]-A[max(i-r,0)]; } }
      #pragma omp parallel for
      for(int b0=0;b0<n;b0+=64){ int bw=min(64,n-b0); vector<double> q(bw,0); for(int j=-r;j<=r;j++) for(int i=0;i<bw;i++) q[i]+=b[(size_t)min(max(j,0),n-1)*n+b0+i]; for(int j=0;j<n;j++) for(int i=0;i<bw;i++){ o[(size_t)j*n+b0+i]=q[i]/(2*r+1); q[i]+=b[(size_t)min(j+r+1,n-1)*n+b0+i]-b[(size_t)max(j-r,0)*n+b0+i]; } } } }
  void read(const char*fn,f c){ C=c; FILE*F=fopen(fn,"rb"); if(!F){perror(fn);exit(2);} char hd[129]={0}; if(fread(hd,1,128,F)!=128) exit(2); sscanf(strstr(hd+10,"(")+1,"%d",&n); h.resize((size_t)n*n); if(fread(h.data(),4,h.size(),F)!=h.size()) exit(2); fclose(F); 
    size_t k=0; f b=-1e9; for(int j=n/2-(int)(400/C);j<n/2+(int)(400/C);j++)for(int i=n/2-(int)(400/C);i<n/2+(int)(400/C);i++) if(h[(size_t)j*n+i]>b){b=h[(size_t)j*n+i];k=(size_t)j*n+i;} ox=k%n;oz=k/n;top=b; for(f&x:h) x=(x-top)/C; }
  void build(){ blur(h,max(1,(int)(3/C+.5f)),h2); blur(h,max(2,(int)(14/C+.5f)),h3); mn.push_back(n); M.push_back(vector<f>(h.size())); 
    #pragma omp parallel for
    for(int j=0;j<n-1;j++)for(int i=0;i<n-1;i++){const f*q=&h[(size_t)j*n+i];M[0][(size_t)j*n+i]=max(max(q[0],q[1]),max(q[n],q[n+1]));} while(mn.back()>2){ int a=mn.back(),b=(a+1)/2; vector<f> m((size_t)b*b,-1e9f); for(int j=0;j<a;j++)for(int i=0;i<a;i++){f&q=m[(size_t)(j/2)*b+i/2];q=max(q,M.back()[(size_t)j*a+i]);} M.push_back(std::move(m)); mn.push_back(b); } HB=*max_element(h.begin(),h.end())+1; }
  f hit(P o,P d,f tmax)const{ f t=0; P id={fabsf(d.x)<1e-9f?1e9f:1/d.x,0,fabsf(d.z)<1e-9f?1e9f:1/d.z}; auto lim=[&](f a,f i){ f a0=(0.001f-a)*i,a1=(n-1.002f-a)*i; if(a0>a1)std::swap(a0,a1); t=max(t,a0); tmax=min(tmax,a1); }; lim(o.x,id.x); lim(o.z,id.z); if(d.y>0) tmax=min(tmax,(HB-o.y)/d.y); else if(o.y>HB) t=max(t,(HB-o.y)/min(d.y,-1e-9f)); if(t>=tmax) return -1;
    int tp=M.size()-1,L=min(4,tp); for(int k=0;k<20000;k++){ f te=t+1e-4f+t*2e-7f; if(te>=tmax) return -1; f x=o.x+d.x*te,z=o.z+d.z*te; int i=(int)x>>L,j=(int)z>>L; f s=1<<L; f tx=((d.x>0?i+1:i)*s-o.x)*id.x,tz=((d.z>0?j+1:j)*s-o.z)*id.z; f t1=min(min(tx,tz),tmax); if(t1<=t) t1=te; f y0=o.y+d.y*t,y1=o.y+d.y*t1;
      if(min(y0,y1)>M[L][(size_t)j*mn[L]+i]){ t=t1; if(L<tp) L++; continue; } if(L){L--;continue;}
      const f*q=&h[(size_t)j*n+i]; f a=q[0],b=q[1]-a,c=q[n]-a,e=q[n+1]-q[1]-q[n]+a; f u0=o.x+d.x*t-i,v0=o.z+d.z*t-j,A=-e*d.x*d.z,B=d.y-b*d.x-c*d.z-e*(u0*d.z+v0*d.x),G=y0-a-b*u0-c*v0-e*u0*v0; f T=t1-t,r=-1; if(G<=0) r=0; else if(fabsf(A)<1e-12f){ if(B<0) r=-G/B; } else { f D=B*B-4*A*G; if(D>=0){ D=sqrtf(D); f qq=-.5f*(B+(B>0?D:-D)); f r0=qq/A,r1=qq?G/qq:-1; if(r0>r1)std::swap(r0,r1); r=r0>=0?r0:r1; } }
      if(r>=0&&r<=T*1.0001f) return t+r; t=t1; } return -1; }
  P grad(const vector<f>&g,f x,f z,f r)const{ return nrm({at(g,x-r,z)-at(g,x+r,z),2*r,at(g,x,z-r)-at(g,x,z+r)}); }
  void mat(f x,f z,P&N,f&g,f&s)const{ N=grad(h,x,z,max(.75f,.75f/C*.5f)); P n2=grad(h2,x,z,max(1.f,3/C)),n3=grad(h3,x,z,10/C); f y=at(h,x,z),X=(x-ox)*C,Y=y*C,Z=(z-oz)*C; f w=.5f*vn(X*.021f,Y*.021f,Z*.021f)+.3f*vn(X*.09f,Y*.09f,Z*.09f)+.2f*vn(X*.4f,Y*.4f,Z*.4f); f hollow=(at(h3,x,z)-y)*C; // metres below the smooth shape: snow lies in gullies, ribs are blown free
    f ny=.38f*N.y+.36f*n2.y+.26f*n3.y; s=S(SNOW-.05f,SNOW+.05f,ny+.012f*cl(hollow,-9,9)+.045f*w); f band=.5f+.5f*vn(X*.004f,Y*.075f+.9f*vn(X*.006f,Y*.01f,Z*.006f),Z*.004f); g=.075f+.055f*band+.03f*vn(X*.7f,Y*.7f,Z*.7f); if(s>.02f) N=nrm(N*(1-.45f*s)+n2*(.45f*s)); }
};
static Grid G[2]; // near (.5 m), far (2 m)
static inline bool in0(f x,f z){ return x>3&&z>3&&x<G[0].n-4&&z<G[0].n-4; }
static inline P map(P d){ return {rt.x*d.x-bk.x*d.z,d.y,rt.z*d.x-bk.z*d.z}; } // film direction -> map direction
static f mhit(P o,P d,f tmax,int&w){ // map space, metres from the summit
  f a=G[0].hit(P{o.x/G[0].C+G[0].ox,o.y/G[0].C,o.z/G[0].C+G[0].oz},d,tmax/G[0].C); if(a>=0){ a*=G[0].C; if(in0(o.x/G[0].C+G[0].ox,o.z/G[0].C+G[0].oz)){w=0;return a;} } P q={o.x/G[1].C+G[1].ox,o.y/G[1].C,o.z/G[1].C+G[1].oz}; f b=G[1].hit(q,d,(a>=0?a:tmax)/G[1].C); if(b>=0) b*=G[1].C; if(b>=0&&(a<0||b<a)){w=1;return b;} w=0; return a; }
static f hit(P o,P d,f tmax){ int w; return mhit(map(o),map(d),tmax,w); }
static P sky(P d){ f u=max(0.f,d.y); f g=.35f+.65f*powf(max(0.f,dot(d,sun))*.5f+.5f,2); P gl=nrm(rt*.62f-bk*.78f+P{0,.10f,0}); f r=RIM*powf(max(0.f,dot(d,gl)),5); return SKY*((.55f+.75f*u)*g)+P{.62f,.80f,1}*r; }
static void load(const char*nf,f nc,const char*ff,f fc){ G[0].read(nf,nc); G[1].read(ff,fc); f d=(G[1].top-G[0].top)/fc; for(f&x:G[1].h) x+=d; /* same zero */ Grid&A=G[0],&B=G[1]; f az=VIEW*(f)M_PI/180; bk={sinf(az),0,-cosf(az)}; rt=cross(bk*-1,{0,1,0}); f a=SUNA*(f)M_PI/180,e=SUNE*(f)M_PI/180; sun=nrm(rt*(sinf(a)*cosf(e))+bk*(cosf(a)*cosf(e))+P{0,sinf(e),0});
  A.build(); B.build(); // the far map steps down where the near one lies
  for(int j=0;j<B.n;j++)for(int i=0;i<B.n;i++){ f x=(i-B.ox)*B.C/A.C+A.ox,z=(j-B.oz)*B.C/A.C+A.oz; if(x>8&&z>8&&x<A.n-9&&z<A.n-9) B.h[(size_t)j*B.n+i]-=60/B.C; }
  { vector<f> k2=B.h2,k3=B.h3; B.M.clear();B.mn.clear(); vector<f> t2,t3; B.build(); B.h2.swap(k2);B.h3.swap(k3); } fprintf(stderr,"peak: %.1f m, maps %d and %d cells\n",A.top,A.n,B.n); }
struct Cam{ P o; f fx,sx,sy; int W,H; }; // film space: pixel (i,j) looks along ((i-sx)/fx, -(j-sy)/fx, 1)
static void bake(const Cam*c,int nc){ double t0=omp_get_wtime(); for(auto&g:G){ g.L.assign(g.h.size(),Cell{0,0,0,0,0}); g.see.assign(g.h.size(),0); }
  const char*cf=getenv("PEAK_CACHE"); if(cf) if(FILE*F=fopen(cf,"rb")){ bool ok=true; for(auto&g:G){ long n=0; ok&=fread(&n,8,1,F)==1; vector<uint32_t> k(n); vector<Cell> v(n); ok&=fread(k.data(),4,n,F)==(size_t)n&&fread(v.data(),8,n,F)==(size_t)n; for(long i=0;i<n&&ok;i++) g.L[k[i]]=v[i]; } fclose(F); if(ok){ fprintf(stderr,"light read from %s\n",cf); return; } }
  for(int k=0;k<nc;k++){ const Cam&q=c[k]; P o=map(q.o); f st=.5f;
    #pragma omp parallel for schedule(dynamic,8)
    for(int j=0;j<(int)(q.H/st);j++)for(int i=0;i<(int)(q.W/st);i++){ P d=nrm(map({((i+.5f)*st-q.sx)/q.fx,-((j+.5f)*st-q.sy)/q.fx,1})); int w; f t=mhit(o,d,3e4f,w); if(t<0) continue; Grid&g=G[w]; int x=(o.x+d.x*t)/g.C+g.ox,z=(o.z+d.z*t)/g.C+g.oz; for(int b=-2;b<=3;b++)for(int a=-2;a<=3;a++){ int X=x+a,Z=z+b; if(X>=0&&Z>=0&&X<g.n&&Z<g.n) g.see[(size_t)Z*g.n+X]=1; } } }
  P sa=nrm(cross(sun,{.3f,1,.2f})),sb=cross(sun,sa); int NS=getenv("PEAK_SUN")?atoi(getenv("PEAK_SUN")):12,NB=getenv("PEAK_SKY")?atoi(getenv("PEAK_SKY")):48;
  for(int w=0;w<2;w++){ Grid&g=G[w]; long cnt=0;
    #pragma omp parallel for schedule(dynamic,4) reduction(+:cnt)
    for(int j=0;j<g.n;j++)for(int i=0;i<g.n;i++){ size_t k=(size_t)j*g.n+i; if(!g.see[k]) continue; cnt++; Rn r{k*7919u+77}; r(); P N; f gr,s; g.mat(i,j,N,gr,s); P p={(i-g.ox)*g.C,g.h[k]*g.C,(j-g.oz)*g.C},gn=g.grad(g.h,i,j,1); p=p+gn*(.3f*g.C); f nl=dot(N,sun),sh=0; if(nl>0){ int q=0; for(;q<NS;q++){ if(q==3&&(sh==0||sh==3)) break; f u=6.2831853f*(q*.61803399f+r()*.2f),e=.010f*sqrtf(q<3?.9f:r()); int z; if(mhit(p,nrm(sun+sa*(e*cosf(u))+sb*(e*sinf(u))),1e4f,z)<0) sh++; } sh/=q; }
      bool soft=!w&&((i|j)&1); f sk=0,bo=0; if(!soft){ P ta=nrm(cross(fabsf(N.y)<.9f?P{0,1,0}:P{1,0,0},N)),tb=cross(N,ta); for(int q=0;q<NB;q++){ f u=6.2831853f*((q*.61803399f+r()/NB)-floorf(q*.61803399f)),v=(q+r())/NB,x=sqrtf(v); P d=nrm(ta*(x*cosf(u))+tb*(x*sinf(u))+N*sqrtf(1-v)); int z; f t=mhit(p,d,8e3f,z); if(t<0){ if(d.y>-.15f){ P c=sky(d); sk+=c.z; } continue; }
        Grid&e=G[z]; P m=p+d*t; f mx=m.x/e.C+e.ox,mz=m.z/e.C+e.oz; P n2=e.grad(e.h2,mx,mz,max(1.f,2/e.C)); f a=mix(.10f,.86f,S(SNOW-.07f,SNOW+.07f,n2.y)); f l=dot(n2,sun); if(l>0){ int y; if(mhit(m+n2*.8f,sun,1e4f,y)<0) bo+=a*l; } sk+=a*SKY.z*.35f*(.4f+.6f*n2.y); } }
      Cell&c=g.L[k]; c.d=cl(max(0.f,nl)*sh)*65535; c.s=cl(sk/NB)*65535; c.b=cl(bo/NB)*65535; c.g=cl(gr*2)*255; c.w=s*255; }
    fprintf(stderr,"baked %.1f million cells of map %d, %.0f s\n",cnt/1e6,w,omp_get_wtime()-t0);
    vector<uint16_t> a(g.h.size()),b(g.h.size()); // the soft light is a little noisy: smooth it over neighbours of the same height
    #pragma omp parallel for
    for(int j=2;j<g.n-2;j++)for(int i=2;i<g.n-2;i++){ size_t k=(size_t)j*g.n+i; if(!g.see[k]) continue; f q=0,x=0,y=0; for(int v=-2;v<=2;v++)for(int u=-2;u<=2;u++){ size_t e=k+(long)v*g.n+u; if(!g.see[e]||(!w&&(((i+u)|(j+v))&1))) continue; f m=1/(1+fabsf(g.h[e]-g.h[k])*.8f)*(1.f/(1+u*u+v*v)); q+=m;x+=m*g.L[e].s;y+=m*g.L[e].b; } a[k]=q>0?x/q:0;b[k]=q>0?y/q:0; }
    #pragma omp parallel for
    for(size_t k=0;k<g.h.size();k++) if(g.see[k]){g.L[k].s=a[k];g.L[k].b=b[k];} }
  if(cf) if(FILE*F=fopen(cf,"wb")){ for(auto&g:G){ vector<uint32_t> k; vector<Cell> v; for(size_t i=0;i<g.see.size();i++) if(g.see[i]){k.push_back(i);v.push_back(g.L[i]);} long n=k.size(); fwrite(&n,8,1,F); fwrite(k.data(),4,n,F); fwrite(v.data(),8,n,F); } fclose(F); } }
// front: down to which height the first light has come (metres, 0 = tip); fill: strength of sky light; before the light arrives the rock stands in sky light only
static P light(P pf,P df,f front=-1e5f,f key=1,f fill=1){ P p=map(pf),d=map(df); f x=p.x/G[0].C+G[0].ox,z=p.z/G[0].C+G[0].oz; int w=!in0(x,z); Grid&g=G[w]; if(w){ x=p.x/g.C+g.ox;z=p.z/g.C+g.oz; } x=cl(x,0,g.n-1.01f);z=cl(z,0,g.n-1.01f); int i=x,j=z; x-=i;z-=j; const Cell*q=&g.L[(size_t)j*g.n+i],*e=q+g.n; f a=(1-x)*(1-z),b=x*(1-z),c=(1-x)*z,h=x*z; auto L=[&](auto m){ return a*m(q[0])+b*m(q[1])+c*m(e[0])+h*m(e[1]); };
  f D=L([](const Cell&c){return (f)c.d;})/65535,K=L([](const Cell&c){return (f)c.s;})/65535,B=L([](const Cell&c){return (f)c.b;})/65535,gr=L([](const Cell&c){return (f)c.g;})/510,s=L([](const Cell&c){return (f)c.w;})/255;
  // walls: a map looks straight down, so near-vertical rock has almost no cells of its own and smears into vertical streaks. There the light of a few metres around is
  // used and the rock gets ledges, cracks and blocks from solid noise in metres (3 to 40 m), so it has detail from top to bottom like the real wall
  { P n2=g.grad(g.h2,i+x,j+z,max(1.f,2/g.C)); f wl=(1-S(.22f,.47f,n2.y))*WALL; if(wl>.01f){ auto at=[&](int u,int v,f&d0,f&k0,f&b0,f&s0,f&g0){ int I=min(max(i+u,0),g.n-1),J=min(max(j+v,0),g.n-1); const Cell&q0=g.L[(size_t)J*g.n+I]; if(!(q0.d|q0.s|q0.b)) return 0; d0+=q0.d;k0+=q0.s;b0+=q0.b;s0+=q0.w;g0+=q0.g; return 1; };
      f d0=0,k0=0,b0=0,s0=0,g0=0; int c0=0; const int R=w?1:3; for(int v=-2;v<=2;v++)for(int u=-2;u<=2;u++) c0+=at(u*R,v*R,d0,k0,b0,s0,g0); if(c0){ f o=1.f/c0; D=mix(D,d0*o/65535,wl*.8f);K=mix(K,k0*o/65535,wl*.8f);B=mix(B,b0*o/65535,wl*.8f);s=mix(s,s0*o/255,wl*.8f);gr=mix(gr,g0*o/510,wl*.8f); }
      auto F=[&](P q){ f wy=q.y+.30f*q.x-.12f*q.z+15*vn(q.x*.011f,q.y*.011f,q.z*.011f)+5*vn(q.x*.04f,q.y*.04f,q.z*.04f); f led=vn(q.x*.020f,wy*.060f,q.z*.020f),rib=vn(q.x*.050f,q.y*.012f,q.z*.050f),blk=vn(q.x*.075f+2*led,wy*.095f,q.z*.075f),a1=.8f*q.y+.6f*q.x,a2=.8f*q.x-.6f*q.y,cr=vn(a1*.045f,a2*.16f,q.z*.09f),fi=vn(a2*.10f+5,a1*.30f,q.z*.2f); f l2=vn(q.x*.016f+9,wy*.115f,q.z*.016f),l3=vn(q.x*.05f+3,wy*.27f,q.z*.05f); return 3.4f*led+4.4f*rib+2.2f*blk+1.5f*cr+.8f*fi+2.3f*l2+.95f*l3; };
      f e=1.2f,f0=F(p); P gd={(F(p+P{e,0,0})-f0)/e,(F(p+P{0,e,0})-f0)/e,(F(p+P{0,0,e})-f0)/e}; P nn=n2; gd=gd-nn*dot(gd,nn); P nw=nrm(nn-gd*(.95f*wl)); f l0=max(.16f,dot(nn,sun)),l1=max(0.f,dot(nw,sun)); f cre=S(-4.5f,3.5f,f0); D=D*mix(1,cl(l1/l0,0,2.2f)*(.55f+.45f*cre),wl); f sk=(.55f+.45f*nw.y)/(.55f+.45f*nn.y); K*=mix(1,cl(sk,.3f,1.9f)*(.45f+.75f*cre),wl); B*=mix(1,.55f+.6f*cre,wl);
      f sn=S(.66f,.88f,nw.y+.10f*cre)*.62f*S(-.25f,.45f,vn(p.x*.009f+7,p.y*.013f,p.z*.009f)); s=mix(s,max(s*.35f,sn),wl); gr*=mix(1,.78f+.44f*cre,wl); } }
  P al=P{gr*.97f,gr,gr*1.05f}*(1-s)+P{.90f,.93f,.96f}*s; f m=S(front-35,front+45,pf.y),m2=S(front-260,front+160,pf.y); f fw=1+.35f*s*powf(max(0.f,dot(d,sun)),6); return al*(KEY*(D*key*m*fw)+P{SKY.x/SKY.z,SKY.y/SKY.z,1}*(K*fill)+KEY*(B*key*m2)); }
}
