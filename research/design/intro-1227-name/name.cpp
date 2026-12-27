// OLYMPUS, giant letters of ice behind the summit, added to the finished pictures of the film.
// ./name PEAKDIR WORD.sdf W H FIRST COUNT < yuv444p10le pictures > the same with the name      (LIST=stills: PNG-free, see run.sh)
#include "../peak/peak.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <string>
#include <omp.h>
using namespace std; typedef uint32_t u32; typedef vector<float> VF;
struct V{float x,y,z;}; static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V nrm(V a){return a*(1/sqrtf(dot(a,a)+1e-20f));}
static inline u32 hu(u32 x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;} static inline float h1(u32 x){return (hu(x)>>8)*(1/16777216.f);}
static inline float cl(float x,float a=0,float b=1){return x<a?a:x>b?b:x;} static inline float mix(float a,float b,float t){return a+(b-a)*t;} static inline float S(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static float ev(const char*k,float d){ const char*e=getenv(k); return e?atof(e):d; }
static int W,H; static float HS,OFF,FX,FY,FL,FPS=60; static bool wide;
// ---- the film's own camera and mountain clock (intro.cpp)
static const float ZM=25,SUM=9.33f,CY=SUM-2.25f,MU=200;
struct Cam{ float x,y,z,f,sx,sy; };
static Cam cam(float t){ Cam c; float e=1-powf(1-cl((t-4.2f)/5.2f),3); c.z=-3.2f*(1-e); c.x=1.5f*(1-e); c.y=CY+.55f*(1-e); c.f=FL; float d=ZM-c.z; c.sx=W*FX-c.f*(0-c.x)/d; c.sy=H*FY+c.f*(SUM-c.y)/d; return c; }
static peak::Cam pcam(const Cam&c){ peak::Cam q; q.o={c.x*MU,(c.y-SUM)*MU,(c.z-ZM)*MU}; q.fx=c.f;q.sx=c.sx;q.sy=c.sy;q.W=W;q.H=H; return q; }
static const float T0=4.93f,TD=1.22f; static inline float yn(float y){ return cl(1+(y-SUM)/8.5f); } static inline float tland(float y){ return T0+.98f*powf(yn(y),1.3f)+.26f*.6f+TD*.93f; }
// ---- the word: a distance picture, cap height 1
struct Word{ int w,h; float px,x0,y0; VF d; float mid; // mid: middle of the M
  void read(const char*fn){ FILE*q=fopen(fn,"rb"); if(!q) exit(3); fread(&w,4,1,q);fread(&h,4,1,q);fread(&px,4,1,q);fread(&x0,4,1,q);fread(&y0,4,1,q); d.resize((size_t)w*h); fread(d.data(),4,d.size(),q); fclose(q);
    // the letters are the runs of filled columns; the fourth is the M
    vector<pair<int,int>> r; bool in=false; for(int i=0;i<w;i++){ bool a=false; for(int j=0;j<h&&!a;j++) a=d[(size_t)j*w+i]<0; if(a&&!in) r.push_back({i,i}); if(a) r.back().second=i; in=a; } { auto&m=r[r.size()-4]; mid=x0+(m.first+m.second)*.5f/px; } lo=x0+r.front().first/px; hi=x0+r.back().second/px; fprintf(stderr,"letters %zu, middle of the M %.3f, from %.3f to %.3f\n",r.size(),mid,lo,hi); }
  float lo,hi;
  inline float at(float x,float y)const{ float u=(x-x0)*px,v=(y0-y)*px; float ex=0; if(u<0){ex-=u;u=0;} if(v<0){ex-=v;v=0;} if(u>w-1.01f){ex+=u-(w-1.01f);u=w-1.01f;} if(v>h-1.01f){ex+=v-(h-1.01f);v=h-1.01f;} int i=u,j=v; u-=i;v-=j; const float*q=&d[(size_t)j*w+i]; return (q[0]*(1-u)+q[1]*u)*(1-v)+(q[w]*(1-u)+q[w+1]*u)*v+ex/px; }
  inline V g(float x,float y)const{ float e=1.2f/px; return nrm({at(x+e,y)-at(x-e,y),at(x,y+e)-at(x,y-e),0}); } }; static Word O;
static float U,XB,YB,Z0,DP,BV; // units per cap height, middle, foot, front, depth, bevel (in cap heights)
static inline float solid(V p){ float d=O.at(p.x,p.y),a=-p.z,b=p.z-DP; return max(max(d,max(a,b)),(d+a+BV)*.70710678f); } // p in cap heights, z=0 the front
// ---- light
static V SUN=nrm({-.80f,.42f,-.52f});
static float vn(float x,float y,float z){ return peak::vn(x,y,z); }
static inline float up01(float x){ return .5f+.5f*x; }
struct Tm{ float t; float sunline(float x)const{ return mix(1.45f,-.75f,S(7.22f,8.15f,t))+.10f*x*.3f; } }; // height (cap heights over the foot) the sun has reached
static float SUNG=1,NIGH=1;
static float LAM=1,FOOTD=.10f; static float inside(float x,float y,float a){ float dx=-cosf(a),dy=sinf(a),q=0; for(int k=0;k<24;k++){ float d=O.at(x+dx*q,y+dy*q); if(d>=0||q>.9f) break; q+=max(-d*.9f,.004f); } return q; } // how much ice the sun crosses to reach this place
static V shade(V p,V n,V rd,float t){ // p in cap heights
  float f1=vn(p.x*7,p.y*7,p.z*7),f2=vn(p.x*31+3,p.y*31,p.z*31); V m=nrm(n+V{.035f*f1+.02f*f2,.035f*vn(p.x*7+9,p.y*7,p.z*7),0});
  Tm T{t}; float ln=T.sunline(p.x)+.05f*vn(p.x*1.7f,p.y*1.7f,3); float sun=S(ln-.16f,ln+.16f,p.y);
  float face=max(0.f,-n.z),q_=0; (void)q_; V deep={0,0,0}; if(face>.2f){ const int ND=7; float jt=h1((u32)(p.x*9e4f)*31u+(u32)(p.y*9e4f+9e4f)*17u)/ND; for(int k=0;k<ND;k++){ float a=(k+jt)/ND,w=1/(float)ND; float l=inside(p.x,p.y,mix(.30f,1.02f,a))*LAM+.015f*f1; deep=deep+V{expf(-l*8.4f),expf(-l*6.9f),expf(-l*5.9f)}*w; } } float k=max(0.f,dot(m,SUN)); V h=nrm(SUN-rd); float sp=powf(max(0.f,dot(m,h)),60.f);
  float down=mix(FOOTD,1,S(-.12f,.86f,p.y)); float gl=h1((u32)(int)(p.x*260+4000)*7919u+(u32)(int)(p.y*260+4000)*104729u); float tw=.5f+.5f*sinf(t*3.1f+gl*4e4f); float spark=gl>.9965f?tw*tw*2.2f:0;
  V ice=(V{.30f,.40f,.50f}+V{2.15f,2.18f,2.20f}*1.f)*0.f+V{.15f,.19f,.235f}+V{2.35f*deep.x,2.40f*deep.y,2.45f*deep.z}; V s=ice*(face*down)+V{2.3f,2.4f,2.5f}*(k*(1-face)*(.35f+.65f*down))+V{1,1,1}*(sp*.5f*down+spark*face*down);
  V nt=V{.030f,.050f,.085f}*(.6f+.8f*max(0.f,m.y)+.7f*max(0.f,-m.x))+V{.035f,.060f,.100f}*(face*(deep.y));
  return nt*(NIGH*down)+s*(sun*SUNG); }
// ---- a picture of light, with half sizes for the soft shine
struct Pic{ int w,h; VF b; void init(int W_,int H_){ w=W_;h=H_; b.assign((size_t)w*h*3,0); } inline void add(float x,float y,V c){ x-=.5f;y-=.5f; int i=floorf(x),j=floorf(y); if(i<0||j<0||i>=w-1||j>=h-1) return; x-=i;y-=j; float*q=&b[((size_t)j*w+i)*3]; float a=(1-x)*(1-y),e=x*(1-y),g=(1-x)*y,o=x*y; q[0]+=c.x*a;q[1]+=c.y*a;q[2]+=c.z*a;q[3]+=c.x*e;q[4]+=c.y*e;q[5]+=c.z*e; q+=w*3; q[0]+=c.x*g;q[1]+=c.y*g;q[2]+=c.z*g;q[3]+=c.x*o;q[4]+=c.y*o;q[5]+=c.z*o; } };
struct Grain{ float x,y,z,h; V n; };
static vector<Grain> G;
int main(int c,char**v){ W=atoi(v[3]);H=atoi(v[4]); int f0=atoi(v[5]),cnt=atoi(v[6]); wide=W>H; HS=wide?min((float)H,W*9/16.f):H; OFF=(H-HS)/2; FX=wide?.66f:.5f; FY=wide?(OFF+.30f*HS)/H:.27f; FL=wide?HS*1.75f:W*2.45f;
  O.read(v[2]); string d=v[1]; peak::load((d+"/matter_near.npy").c_str(),.5f,(d+"/matter_far.npy").c_str(),2.f);
  SUNG=ev("SUN",1.f); LAM=ev("LAM",1); FOOTD=ev("FOOTD",.10f); NIGH=ev("NIGHT",1.f); Z0=ZM+ev("BACK",2.2f); float wpx=ev("WPX",wide?1860:1096); Cam E=cam(10.2f); float ds=E.f/(Z0-E.z); U=wpx/(O.hi-O.lo)/ds; XB=(W*FX-E.sx)/ds+E.x; DP=ev("DEPTH",.17f); BV=ev("BEVEL",.012f);
  YB=E.y+(E.sy-(H*FY-ev("RISE",-.36f)*U*ds))/ds; // the foot stands RISE cap heights over the summit's tip
  const float FOOT=ev("FOOT",0); (void)FOOT; int N=ev("GRAINS",wide?1500000:800000); G.resize(N);
  #pragma omp parallel for schedule(static)
  for(int i=0;i<N;i++){ u32 s=i*7919u+13; for(int k=0;;k++){ float x=mix(O.lo,O.hi,h1(s+k*3)),y=mix(-.02f,1.02f,h1(s+k*3+1)); float q=O.at(x,y); if(q<-.004f){ float z=max(0.f,q+BV); V n=z>0?nrm(O.g(x,y)*.7f+V{0,0,-.7f}):V{0,0,-1}; if(h1(i*31+7)<.12f){ z=h1(i*37+3)*DP; V g=O.g(x,y); x-=g.x*q;y-=g.y*q; n=g; } G[i]={x,y,z,h1(i*41+5),n}; break; } } }
  int nt=omp_get_max_threads(); vector<Pic> P(nt); size_t fr=(size_t)W*H; vector<uint16_t> in(fr*3); VF occ(fr); VF cov(fr); float px=HS*(wide?1.5f:1.f)/2622.f; const float SH=.5f/FPS; float occz=1e9f; vector<float> hy(fr,-1);
  Pic L; L.init(W,H); for(auto&p:P) p.init(W,H);
  for(int f=f0;f<f0+cnt;f++){ if(fread(in.data(),2,in.size(),stdin)!=in.size()) return 4; float t=f/FPS; double w0=omp_get_wtime(); if(getenv("AT")) t=atof(getenv("AT"));
    const float TA=5.75f,TE=10.04f; static const float gin=ev("GIN",.82f),gout=ev("GOUT",.62f); if(t<=TA||t>=TE){ fwrite(in.data(),2,in.size(),stdout); continue; }
    Cam C=cam(t),D=cam(t+SH); fill(L.b.begin(),L.b.end(),0.f); fill(cov.begin(),cov.end(),0.f);
    #pragma omp parallel for
    for(int k=0;k<nt;k++) fill(P[k].b.begin(),P[k].b.end(),0.f);
    auto pro=[&](const Cam&q,V p,float&x,float&y){ float dz=p.z-q.z; x=q.sx+q.f*(p.x-q.x)/dz; y=q.sy-q.f*(p.y-q.y)/dz; }; auto wld=[&](float x,float y,float z){ return V{XB+(x-O.mid)*U,YB+y*U,Z0+z*U}; };
    float ax,ay,bx,by; pro(C,wld(O.lo-.1f,1.1f,0),ax,ay); pro(C,wld(O.hi+.1f,-.1f,0),bx,by); int x0=max(0,(int)ax),x1=min(W-1,(int)bx+1),y0=max(0,(int)ay),y1=min(H-1,(int)by+1);
    // when a place of the word is ready (the grains have landed) and when the wind takes it
    auto lands=[&](float x,float h){ return 6.62f+.62f*(x-O.lo)/(O.hi-O.lo)+.42f*h-.10f; }; auto leaves=[&](float x,float y){ return 9.20f+.36f*(x-O.lo)/(O.hi-O.lo)-.05f*y+.035f*vn(x*2.6f,y*2.6f,8)+.26f*powf(h1((u32)(int)(x*150+5000)*7919u+(u32)(int)(y*150+5000)*104729u),1.6f)-.06f+.05f*vn(x*13,y*13,2); };
    // the solid letters
    const int sq=ev("SPP",4); peak::Cam pc=pcam(C);
    #pragma omp parallel for schedule(dynamic,4)
    for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){ V s={0,0,0}; float a=0; for(int k=0;k<sq*sq;k++){ u32 hh=j*1000003u+i*7919u+k*104729u; (void)hh; float X=i+(k%sq+(k/sq+.5f)/sq)/sq,Y=j+(k/sq+(k%sq+.5f)/sq)/sq; V rd={(X-C.sx)/C.f,-(Y-C.sy)/C.f,1}; float zf=Z0-C.z; V o={(C.x+rd.x*zf-XB)/U+O.mid,(C.y+rd.y*zf-YB)/U,0}; if(O.at(o.x,o.y)>DP*(fabsf(rd.x)+fabsf(rd.y))+.02f) continue; float q=0; bool hit=false; float ln=sqrtf(rd.x*rd.x+rd.y*rd.y+1); for(int m=0;m<140;m++){ V p=o+rd*q; float e=solid(p); if(e<.0008f){hit=true;break;} q+=max(e,.0006f)/ln; if(q>DP) break; } if(!hit) continue;
        V p=o+rd*q; float dd=O.at(p.x,p.y),za=-p.z,cf=(dd+za+BV)*.70710678f; V n; if(p.z>=DP-.002f) n={0,0,1}; else { V g=O.g(p.x,p.y); float w1=cl((cf-za)/.003f*.5f+.5f),w2=cl((dd-max(cf,za))/.003f*.5f+.5f); V n1=nrm(g*.70710678f+V{0,0,-.70710678f}); n=nrm(V{0,0,-1}*(1-w1)+n1*w1); n=nrm(n*(1-w2)+g*w2); }
        float on=S(lands(p.x,.72f),lands(p.x,1.f)+.16f,t)*(1-S(-.02f,.05f,t-leaves(p.x,p.y))); if(on<=0) continue; V l=shade(p,n,nrm(rd),t); a+=on; auto T=[](float x){return 1-expf(-1.05f*x);}; s=s+V{T(l.x),T(l.y),T(l.z)}*on; }
      if(a>0){ float n=sq*sq; auto g=[&](float x){ return -logf(1-min(x/n,.995f))/1.05f; }; float*o=&L.b[((size_t)j*W+i)*3]; o[0]=g(s.x);o[1]=g(s.y);o[2]=g(s.z); cov[(size_t)j*W+i]=a/n; } }
    // the grains: they come with the wind from the upper left, and leave with it to the right
    float area=(O.hi-O.lo)*.42f*U*U*C.f*C.f/((Z0-C.z)*(Z0-C.z)); float gA=area/N; // pixels one grain stands for
    #pragma omp parallel for schedule(static)
    for(int i=0;i<N;i++){ const Grain&g=G[i]; Pic&Q=P[omp_get_thread_num()]; float tl=lands(g.x,g.h),td=.62f+.30f*h1(i*43+9),u0=(t-(tl-td))/td,te=leaves(g.x,g.y); if(u0<=0) continue; bool out=t>te; if(!out&&t>tl+.40f) continue; float life=.30f+.42f*h1(i*47+1); if(out&&t-te>life) continue; if(out&&h1(i*53+2)>.60f) continue;
      float X[2],Y[2]; for(int s=0;s<2;s++){ float tt=s?t+SH:t; V p; if(!out){ float u=cl((tt-(tl-td))/td),q=1-(1-u)*(1-u)*(1-u*.35f)/(1.f); q=mix(u,q,.55f); float w=1-q; u32 sd=hu((u32)(int)((g.x-O.lo)*8.5f)*613u+hu(i*59+3)%4); float j0=h1(i*61+4)-.5f,j1=h1(i*67+5)-.5f; float a0=h1(sd*131+1)-.5f+.045f*j0*j0*(j0>0?4:-4),a1=h1(sd*137+2)-.5f+.05f*j1,a2=h1(sd*139+3)+.06f*j1;
          V e={g.x,g.y,g.z}; V b={mix(floorf((g.x-O.lo)*8.5f)/8.5f+O.lo,g.x,.25f)-1.7f-1.5f*a2,2.05f+2.1f*a0+.05f*(g.y-.5f),-1.6f+1.6f*a1},a={O.lo-1.0f-1.6f*a2+.10f*(g.x-O.lo),3.9f+2.4f*a0,-3.f+2.f*a1}; V m={g.x-.30f-.35f*a2-.10f*h1(i*89+2),mix(g.y,.6f,.35f)+.42f+.45f*a0+.10f*h1(i*97+3),g.z-.45f*h1(i*101+4)}; float w0=w*w*w,w1=3*q*w*w,w2=3*q*q*w,w3=q*q*q; p=a*w0+b*w1+m*w2+e*w3; float ed=.10f*w*q*4; p.x+=ed*sinf(3.1f*g.y+2.3f*tt+4*a2); p.y+=ed*sinf(2.3f*g.x+2.9f*tt+5*a2); }
        else { float b=tt-te,sp=.7f+4.6f*powf(h1(i*71+6),2.2f),hz=h1(i*73+7)-.5f; float dx=sp*(b*b*1.6f+.12f*b); p={g.x+dx,g.y+.34f*b*(hz+.18f)+.16f*b*sinf(2.7f*g.x+3.4f*dx-2.1f*tt+1.5f*hz)+.05f*b*sinf(8.3f*g.x+6.f*g.y-5*tt+9*hz),g.z-.4f*b*hz}; }
        pro(s?D:C,wld(p.x,p.y,p.z),X[s],Y[s]); }
      V l; float I; float hs=h1(i*79+8); if(!out){ float u=cl(u0); l=V{.54f,.67f,.82f}; I=px*px*mix(hs<.93f?.012f:mix(.45f,4.6f,powf((hs-.93f)/.07f,4)),hs<.93f?.040f:mix(.22f,1.8f,powf((hs-.93f)/.07f,6)),S(.72f,1,u))*S(0,.30f,u)*(1-S(tl+.10f,tl+.40f,t))*gin; }
      else { float b=(t-te)/life; V rd=nrm({(X[0]-C.sx)/C.f,-(Y[0]-C.sy)/C.f,1}); l=shade({g.x,g.y,g.z},g.n,rd,t)*(1/.60f); I=gA*powf(1-b,1.6f)*(hs<.90f?.42f:mix(1.2f,9.f,powf((hs-.90f)*10,4)))*gout; }
      float dx=X[1]-X[0],dy=Y[1]-Y[0],len=sqrtf(dx*dx+dy*dy); int M=min(24,1+(int)(len/1.1f)); V k=l*(I/M); for(int m=0;m<M;m++){ float s=(m+h1(i*83))/M; Q.add(X[0]+dx*s,Y[0]+dy*s,k); } }
    #pragma omp parallel for
    for(int j=0;j<H;j++) for(int i=0;i<W*3;i++){ float s=0; for(int k=0;k<nt;k++) s+=P[k].b[(size_t)j*W*3+i]; L.b[(size_t)j*W*3+i]=(L.b[(size_t)j*W*3+i]+s)*(1-S(9.80f,10.03f,t)); }
    // the mountain stands in front
    int my0=max(0,(int)(H*FY)-(int)(H*.03f)),my1=min(H-1,(int)(H*FY+H*.12f)); const int ms=3;
    if(occz!=C.z){ occz=C.z; fill(occ.begin(),occ.end(),0.f);
      #pragma omp parallel for schedule(dynamic,2)
      for(int j=my0;j<=my1;j++)for(int i=0;i<W;i++){ float s=0,y=0; for(int k=0;k<ms*ms;k++){ u32 h=j*1000003u+i*7919u+k*104729u; peak::P r=peak::nrm({(i+(k%ms+h1(h))/ms-pc.sx)/pc.fx,-(j+(k/ms+h1(h+1))/ms-pc.sy)/pc.fx,1}); float q=peak::hit(pc.o,r,3e4f); if(q<0){ if(k==ms&&s==0) break; continue; } s++; y+=SUM+(pc.o.y+r.y*q)/MU; } if(s>0){ occ[(size_t)j*W+i]=s/(ms*ms); hy[(size_t)j*W+i]=y/s; } } }
    // soft shine of the bright letters (whole picture, small)
    vector<Pic> B(6); { const Pic*s=&L; for(int l=0;l<6;l++){ B[l].init(s->w/2,s->h/2);
        #pragma omp parallel for
        for(int j=0;j<B[l].h;j++)for(int i=0;i<B[l].w;i++)for(int k=0;k<3;k++){ const float*q=&s->b[((size_t)(2*j)*s->w+2*i)*3+k]; B[l].b[((size_t)j*B[l].w+i)*3+k]=.25f*(q[0]+q[3]+q[s->w*3]+q[s->w*3+3]); } s=&B[l]; } }
    static const float gw[6]={0,.010f,.010f,.010f,.009f,.008f}; float GL=ev("GLOW",.35f);
    auto bl=[&](const Pic&p,float x,float y,float*o,float g){ x=x*p.w/W-.5f;y=y*p.h/H-.5f; x=cl(x,0,p.w-1.01f);y=cl(y,0,p.h-1.01f); int i=x,j=y; x-=i;y-=j; const float*q=&p.b[((size_t)j*p.w+i)*3],*r=q+p.w*3; for(int k=0;k<3;k++) o[k]+=g*((q[k]*(1-x)+q[k+3]*x)*(1-y)+(r[k]*(1-x)+r[k+3]*x)*y); };
    #pragma omp parallel for schedule(dynamic,8)
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){ size_t n=(size_t)j*W+i; float a[3]={L.b[n*3],L.b[n*3+1],L.b[n*3+2]}; float oc=occ[n]; if(oc>0){ float tl=tland(hy[n]); oc*=S(tl-.42f,tl-.06f,t); for(float&x:a) x*=1-oc; } for(int l=1;l<6;l++) bl(B[l],i+.5f,j+.5f,a,gw[l]*GL); if(a[0]+a[1]+a[2]<.0006f) continue;
      float u=(i+.5f)/W-.5f,w=(j+.5f)/H-.5f,vg=1-S(.36f,.52f,fabsf(u))*mix(.75f,.35f,S(5.6f,7,t)); vg*=1-S(.38f,.51f,fabsf(w))*.8f;
      // film picture -> light, plus the name, -> film picture (bt.709, limited range, 10 bit)
      float Yv=(in[n]-64)/876.f,Cb=(in[n+fr]-512)/896.f,Cr=(in[n+2*fr]-512)/896.f; float R=Yv+1.5748f*Cr,GG=Yv-.187324f*Cb-.468124f*Cr,BB=Yv+1.8556f*Cb; float p[3]={R,GG,BB};
      for(int k=0;k<3;k++){ float y=powf(cl(p[k]),2.1f),uu=.5f*(y+sqrtf(y*y+.048f*y)); float x=-logf(1-min(uu,.996f))/1.05f; x+=a[k]*vg; uu=1-expf(-1.05f*x); uu=uu*uu/(uu+.012f); p[k]=powf(uu,1/2.1f); }
      Yv=.2126f*p[0]+.7152f*p[1]+.0722f*p[2]; Cb=(p[2]-Yv)/1.8556f; Cr=(p[0]-Yv)/1.5748f; auto q=[&](float x,int k){ return (uint16_t)cl(x+h1(i*7919u+j*104729u+f*15485863u+k),4,1019); }; in[n]=q(64+876*Yv,1); in[n+fr]=q(512+896*Cb,2); in[n+2*fr]=q(512+896*Cr,3); }
    fwrite(in.data(),2,in.size(),stdout); fprintf(stderr,"%d t=%.2f %.2fs\n",f,t,omp_get_wtime()-w0); } }
