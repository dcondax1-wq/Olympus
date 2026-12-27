// "Sixteen million": one grain of light splits 24 times (16,777,216 grains, every one drawn) and becomes the summit.
// ./double MOUNTAIN.npy OUTDIR W H FPS FIRST LAST STEP [LEVELS=24]     pictures OUTDIR/%04d.png (uncompressed), existing ones are skipped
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
// ---------------------------------------------------------------- the mountain
static const int MN=4096; static const float EXT=33,YS=1.22f,ZM=25,CY=5.6f; static float SUM; static VF Hm,Hc; static const int CN=1024;
static inline float bil(const VF&h,int n,float x,float z){ float u=cl((x/EXT+.5f)*(n-1),0,n-1.01f),v=cl(((z-ZM)/EXT+.5f)*(n-1),0,n-1.01f); int i=u,j=v; u-=i;v-=j; const float*q=&h[(size_t)j*n+i]; return (q[0]*(1-u)+q[1]*u)*(1-v)+(q[n]*(1-u)+q[n+1]*u)*v; }
static vector<float> TX,TY,TZ,TA,TK,TS; // targets: place, sky light, key light, snow
static V LK=nrm({-.84f,.42f,-.02f});
struct Slope{ int nc,nz; float x0,dx,z0,dz; VF m; // running highest slope along every view column
  void make(float cx,float cz,float cy,float half,int NC,int NZ,float top){ nc=NC;nz=NZ;x0=-half;dx=2*half/(nc-1);z0=6;dz=(ZM+EXT/2-z0)/(nz-1); m.resize((size_t)nc*nz);
    #pragma omp parallel for
    for(int c=0;c<nc;c++){ float s=-1e9f,k=x0+dx*c; for(int j=0;j<nz;j++){ float z=z0+dz*j,d=z-cz; if(d>.5f&&fabsf(cx+k*d)<EXT/2&&z>ZM-EXT/2){ float h=min(nz>2000?bil(Hm,MN,cx+k*d,z):bil(Hc,CN,cx+k*d,z),top); s=max(s,(h-cy)/d);} m[(size_t)c*nz+j]=s; } } }
  inline float at(float k,float z)const{ int c=(int)((k-x0)/dx+.5f),j=(int)((z-z0)/dz); if(c<0||c>=nc||j<0) return -1e9f; return m[(size_t)c*nz+min(j,nz-1)]; } };
static float n3(float x,float y,float z){ int X=(int)floorf(x),Y=(int)floorf(y),Z=(int)floorf(z); x-=X;y-=Y;z-=Z; float u=x*x*(3-2*x),v=y*y*(3-2*y),w=z*z*(3-2*z); auto g=[&](int a,int b,int c){return h1((u32)(X+a)*73856093u^(u32)(Y+b)*19349663u^(u32)(Z+c)*83492791u);}; return 2*mix(mix(mix(g(0,0,0),g(1,0,0),u),mix(g(0,1,0),g(1,1,0),u),v),mix(mix(g(0,0,1),g(1,0,1),u),mix(g(0,1,1),g(1,1,1),u),v),w)-1; }
static void mountain(const char*f,float rot,float spanx,float cxs){ // spanx: half width seen at the summit's distance, cxs: middle of it
  VF h((size_t)MN*MN); FILE*p=fopen(f,"rb"); fseek(p,128,0); if(fread(h.data(),4,h.size(),p)!=h.size()) exit(3); fclose(p); size_t im=max_element(h.begin(),h.end())-h.begin(); float px=im%MN,py=im/MN,c=cosf(rot),s=sinf(rot); Hm.assign(h.size(),0);
  #pragma omp parallel for
  for(int j=0;j<MN;j++)for(int i=0;i<MN;i++){ float a=i-MN/2,b=j-MN/2,u=cl(px+a*c-b*s,1,MN-3.01f),v=cl(py+a*s+b*c,1,MN-3.01f); int I=u,J=v; u-=I;v-=J; auto cr=[](float a,float b,float c,float d,float t){return b+.5f*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));}; float r[4]; for(int k=0;k<4;k++){const float*q=&h[(size_t)(J+k-1)*MN+I-1]; r[k]=cr(q[0],q[1],q[2],q[3],u);} float o=YS*cr(r[0],r[1],r[2],r[3],v);
    Hm[(size_t)j*MN+i]=o; }
  const float SUM0=Hm[(size_t)(MN/2)*MN+MN/2];
  { VF b=Hm; for(int it=0;it<4;it++){ if(it==2){ // crags: broken rock, its beds tilted, stronger where it is steep
  #pragma omp parallel for schedule(dynamic,32)
  for(int j=4;j<MN-4;j++)for(int i=4;i<MN-4;i++){ size_t k=(size_t)j*MN+i; float ce=EXT/(MN-1),x=i*ce,z=j*ce,y=Hm[k],sx=(Hm[k+4]-Hm[k-4])/(8*ce),sz=(Hm[k+4*MN]-Hm[k-4*MN])/(8*ce),sl=min(3.2f,sqrtf(sx*sx+sz*sz)); if(y<1.5f){b[k]=y;continue;} float f=1.3f,a=1,o=0; for(int q=0;q<6;q++){ float n=n3(x*f+q*7,(y+.35f*x)*f*1.25f,z*f); o+=a*(q&1?1-2.4f*fabsf(n):n); f*=2.07f;a*=.56f; } b[k]=y+o*.060f*sl*(1-.75f*S(SUM0-.7f,SUM0,y)); } Hm.swap(b); continue; }
  #pragma omp parallel for
  for(int j=1;j<MN-1;j++)for(int i=1;i<MN-1;i++){ const float*q=&Hm[(size_t)j*MN+i]; b[(size_t)j*MN+i]=.25f*q[0]+.125f*(q[1]+q[-1]+q[MN]+q[-MN])+.0625f*(q[MN+1]+q[MN-1]+q[-MN+1]+q[-MN-1]); } Hm.swap(b);} }
  Hc.assign(CN*CN,0);
  #pragma omp parallel for
  for(int j=0;j<CN;j++)for(int i=0;i<CN;i++){ float x=(i/(CN-1.f)-.5f)*EXT,z=(j/(CN-1.f)-.5f)*EXT+ZM,o=0; for(int b=-1;b<2;b++)for(int a=-1;a<2;a++) o+=bil(Hm,MN,x+a*.0107f,z+b*.0107f); Hc[j*CN+i]=o/9; }
  SUM=Hm[(size_t)(MN/2)*MN+MN/2];
  Slope sl; sl.make(0,0,CY,.95f,4800,4096,1e9f); float ce=EXT/(MN-1); VF w((size_t)MN*MN);
  #pragma omp parallel for schedule(dynamic,16)
  for(int j=2;j<MN-2;j++)for(int i=2;i<MN-2;i++){ size_t k=(size_t)j*MN+i; float x=i*ce-EXT/2,z=j*ce-EXT/2+ZM,y=Hm[k]; V n=nrm({(Hm[k-1]-Hm[k+1]),2*ce,(Hm[k-MN]-Hm[k+MN])}); V e={-x,CY-y,-z}; float d=sqrtf(dot(e,e)); e=e*(1/d); float ff=max(0.f,dot(n,e));
    float vis=S(-.012f,-.002f,(y-CY)/z-sl.at(x/z,z-.03f)); float sx=x/z*ZM; float fx=1-S(spanx,spanx*1.12f,fabsf(sx-cxs)); float lo=mix(.10f,1,S(-6.5f,-1.5f,(y-CY)/z*ZM-(SUM-CY))); w[k]=(ff*vis*lo+.004f)*fx/(z*z); }
  // cells along a Z curve, then even steps through the running sum: neighbours in the tree land next to each other
  size_t N=(size_t)1<<LV; TX.resize(N);TY.resize(N);TZ.resize(N);TA.resize(N);TK.resize(N);TS.resize(N); double tot=0; for(float v:w) tot+=v; double step=tot/N,acc=0,nx=step*.5; size_t o=0; vector<u32> cell(N);
  for(u32 m=0;m<(u32)MN*MN&&o<N;m++){ u32 i=_pext_u32(m,0x55555555),j=_pext_u32(m,0xaaaaaaaa); acc+=w[(size_t)j*MN+i]; while(o<N&&nx<acc){cell[o++]=j*MN+i;nx+=step;} } while(o<N){cell[o]=cell[o-1];o++;}
  #pragma omp parallel for schedule(dynamic,4096)
  for(size_t q=0;q<N;q++){ u32 k=cell[q]; int i=k%MN,j=k/MN; float x=(i+h1(q*3+1)-.5f)*ce-EXT/2,z=(j+h1(q*3+2)-.5f)*ce-EXT/2+ZM,y=bil(Hm,MN,x,z); auto g=[&](float r){ return nrm(V{bil(Hm,MN,x-r,z)-bil(Hm,MN,x+r,z),2*r,bil(Hm,MN,x,z-r)-bil(Hm,MN,x,z+r)});};
    V n=nrm(g(ce*1.2f)*.7f+g(ce*4)*.4f+g(ce*14)*.25f),n2=g(ce*9); float sh=1; float t=ce*1.5f; for(int s=0;s<110;s++){ float yy=y+LK.y*t+.004f,hh=bil(t<1.f?Hm:Hc,t<1.f?MN:CN,x+LK.x*t,z+LK.z*t); sh=min(sh,.5f+(yy-hh)/(t*.045f+.006f)); if(sh<=0||yy>SUM) break; t+=ce*.8f+t*.045f; } sh=cl(sh);
    float ao=0; for(int a=0;a<8;a++){ float an=a*.7853982f+h1(q)*.78f,m=0; for(float r=.02f;r<2.2f;r*=1.75f) m=max(m,(bil(r<.3f?Hm:Hc,r<.3f?MN:CN,x+cosf(an)*r,z+sinf(an)*r)-y)/r); ao+=1-m/sqrtf(1+m*m); } ao/=8;
    float snow=S(.26f,.66f,n2.y+.16f*(h1(q*7)-.5f)+.22f*(n.y-n2.y)); float alb=mix(.24f,.92f,snow); V e=nrm({-x,CY-y,-z}); V rl=nrm({.62f,.35f,.70f}); float rim=powf(max(0.f,dot(n,rl)),1.4f);
    TX[q]=x;TY[q]=y;TZ[q]=z;TS[q]=snow; TK[q]=alb*powf(max(0.f,dot(n,LK)),.9f)*sh; TA[q]=alb*ao*ao*(.45f*max(0.f,n.y)+.12f+.9f*rim+.22f*powf(1-max(0.f,dot(n,e)),3)); } }
// ---------------------------------------------------------------- the camera
struct Cam{ float x,y,z,f,sx,sy,zf,ap; }; static float FX,FY,FL;
static Cam cam(float t){ Cam c; float e=1-powf(1-cl((t-4.2f)/6.6f),3); c.z=-3.2f*(1-e); c.x=1.5f*(1-e)+.05f*sinf(t*.7f)*S(7,9,t); c.y=CY+.55f*(1-e); c.f=FL; float d=ZM-c.z; c.sx=W*FX-c.f*(0-c.x)/d; c.sy=H*FY+c.f*(SUM-c.y)/d; return c; }
// place on the screen (parts of the width / height) and distance -> world, for the swarm's middle
static V unproj(const Cam&c,float u,float v,float d){ return {c.x+(u*W-c.sx)*d/c.f,c.y-(v*H-c.sy)*d/c.f,c.z+d}; }
static float SD(float t){ return mix(1.32f,3.7f,SS((t-.7f)/3.4f)); } // the swarm's distance from the eye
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
static const float T0=4.98f,TD=1.28f; static inline float tstart(float y,float h){ return T0+1.12f*powf(cl(y/SUM),1.4f)+.30f*h*h; }
static inline float front(float t){ return SUM*powf(cl((t-T0-TD*.80f)/1.25f),.7f); } // how high the mountain already stands
int main(int c,char**v){ W=atoi(v[3]);H=atoi(v[4]);FPS=atof(v[5]); int f0=atoi(v[6]),f1=atoi(v[7]),fs=atoi(v[8]); if(c>9) LV=atoi(v[9]); mkdir(v[2],0755); clockinit(); crystals(); bool wide=W>H; HS=wide?min((float)H,W*9/16.f):H; OFF=(H-HS)/2; FX=wide?.66f:.5f; FY=wide?(OFF+.30f*HS)/H:.27f; FL=wide?HS*1.75f:W*2.45f; float rot=getenv("ROT")?atof(getenv("ROT")):5.2f; float half=W*.5f/FL*ZM; mountain(v[1],rot,half*1.10f,(.5f-FX)*W/FL*ZM); fprintf(stderr,"mountain ready, summit %.2f\n",SUM);
  int nt=omp_get_max_threads(); vector<Pic> P(nt); for(auto&p:P) p.init(); Pic B; B.init(); VF A0,A1,TT; int have=-1; float px=HS*(wide?1.5f:1.f)/2622.f; Slope oc; const float SH=.5f/min(FPS,60.f)*(FPS<30?.5f:1);
  vector<int> todo; if(getenv("LIST")){ FILE*q=fopen(getenv("LIST"),"r"); int a; while(fscanf(q,"%d",&a)==1) todo.push_back(a); fclose(q); } else for(int a=f0;a<=f1;a+=fs) todo.push_back(a);
  for(int fr:todo){ string fn=string(v[2])+"/"; char b[32]; sprintf(b,"%04d.png",fr); fn+=b; if(FILE*q=fopen(fn.c_str(),"rb")){fclose(q);continue;} double w0=omp_get_wtime(); float t=fr/FPS,t2=t+SH; int K=0; while(K<LV&&st[K+1]<t2) K++; bool full=t>=st[24]+du[24];
    if(full&&have==1){} else { tree(K,t,A0,TT); if(!full) tree(K,t2,A1,TT); have=full; } const VF&Q0=A0,&Q1=full?A0:A1; Cam C=cam(t),D=cam(t2); Now n0=now(t,C),n1=now(t2,D); long N=1L<<K; float pr=prog(t);  
    #pragma omp parallel for
    for(int i=0;i<nt;i++) P[i].zero();
    float sd=SD(t),zf=t<4.9f?mix(sd*.60f,sd,SS((t-.15f)/1.15f)):mix(SD(5),ZM-C.z,S(5.1f,6.5f,t)); zf=mix(zf,sd*.93f,S(1.5f,3.5f,t)*(1-S(4.8f,5.2f,t))); float ap=mix(.030f,.011f,S(3.2f,4.6f,t));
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
    float pw=1-cw; bool fly=t2>T0; float fr_=front(t); if(fly) oc.make(C.x,C.z,C.y,1.05f*max(FX,1-FX)*W/C.f+.06f,W/2,1024,fr_); E*=mix(2.5f,1,S(10.5f,16.5f,pr))*(1-.42f*S(3.95f,4.25f,t)*(1-S(4.4f,4.9f,t))); float base=E*px*px*7000.f; bool fine=N<=65536; float sunl=mix(SUM+1.2f,SUM-7.5f,SS((t-7.45f)/1.75f)); float br=1+.012f*sinf(t*2.1f);
    float thr=1+.80f*S(3.3f,4.5f,t); float g1=S(5.3f,7.4f,t),amb=mix(1.f,.62f,S(7.6f,8.8f,t)); const float GL=getenv("GL")?atof(getenv("GL")):8.5f; float mE=px*px*powf(2.f,24-LV)*(wide?2.1f:1.f);
    if(pw>0){
    #pragma omp parallel for schedule(dynamic,1)
    for(long bk=0;bk<(N+4095)/4096;bk++){ const int BN=4096; Pic&O=P[omp_get_thread_num()]; long i0=bk*4096; int m=min((long)BN,N-i0); alignas(64) float X[2][BN],Y[2][BN],Z[2][BN],L[BN],SE[2][BN]; const float*q0=&Q0[4*i0],*q1=&Q1[4*i0];
      for(int s=0;s<2;s++){ const float*q=s?q1:q0; const Now nn=s?n1:n0; float*x=X[s],*y=Y[s],*z=Z[s];
        #pragma omp simd
        for(int i=0;i<m;i++){ float a=q[4*i],b=q[4*i+1],cc=q[4*i+2]; swarm(nn,a,b,cc); x[i]=a;y[i]=b;z[i]=cc; } }
      #pragma omp simd
      for(int i=0;i<m;i++) L[i]=expf(q0[4*i+3]*thr-1.05f*(thr*thr-1));
      if(fly) for(int s=0;s<2;s++){ float tt=s?t2:t; float*x=X[s],*y=Y[s],*z=Z[s]; for(int i=0;i<m;i++){ long g=i0+i; float h=h1(g*3+5),u=(tt-tstart(TY[g],h))/TD; SE[s][i]=u; if(u<=0) continue; if(u>=1){x[i]=TX[g];y[i]=TY[g];z[i]=TZ[g];continue;}
          float e=1-(1-u)*(1-u)*(1-u); e=mix(SS(u),e,u); float r=1-e,s1=SS(u*1.28f); float dx=TX[g],dz=TZ[g]-ZM,l=sqrtf(dx*dx+dz*dz)+.3f,an=r*r*(1.5f+.10f*h),ca=cosf(an),sa=sinf(an),k=1+r*(1.4f+2.6f/l); float qx=(dx*ca-dz*sa)*k,qz=(dx*sa+dz*ca)*k+ZM; float hy=bil(Hc,CN,qx,qz)+(TY[g]-bil(Hc,CN,TX[g],TZ[g]))+r*(.9f+.35f*h);
          float w0=(1-s1)*(1-s1),w1=2*s1*(1-s1),w2=s1*s1; const Now&nn=s?n1:n0; float rx=x[i]-nn.o.x,ry=y[i]-nn.o.y,an2=2.2f*s1+.5f*tt,c2=cosf(an2),s2=sinf(an2); float jx=.9f*sinf(1.7f*tt+.8f)+.42f*(rx*c2-ry*s2),jy=SUM-7.0f+.34f*(rx*s2+ry*c2)+.15f*h,jz=13.5f+1.1f*(z[i]-nn.o.z); x[i]=w0*x[i]+w1*jx+w2*qx;y[i]=max(w0*y[i]+w1*jy+w2*hy,mix(-9.f,bil(Hc,CN,x[i],z[i])+.02f,S(9,12,z[i])));z[i]=w0*z[i]+w1*jz+w2*qz; } }
      for(int i=0;i<m;i++){ long g=i0+i; float cr=.86f,cg=.95f,cb=1.f,I=base*L[i]*pw; float hc=h1(g*7+2); { float d=hc*hc; cr=mix(.82f,.10f,d);cg=mix(.95f,.42f,d); } bool land=false; float al=1;
        if(fly&&SE[0][i]>0){ float u=SE[0][i],k=S(.28f,.80f,u); float y=TY[g]; float age=max(0.f,t-tstart(y,h1(g*3+5))-TD*.9f),heat=expf(-age*3.4f); float sun=S(-.9f,.5f,y-sunl+.25f*(hc-.5f)); float lo=S(-7.2f,-1.6f,y-SUM); lo*=mix(.45f,1,S(-4.6f,-1.2f,y-SUM)); float hs=h1(g*41+9),h6=hs*hs*hs; h6*=h6; float gl=GL*(.24f+3.9f*h6*hs*hs+(hs>.9965f?18.f:0.f)); 
          float kk=TK[g]*sun*.27f,aa=TA[g]*.15f*amb*(.4f+.6f*g1),hh=heat*(TA[g]*.20f+TK[g]*.72f); float M=mE*gl*br*lo; float sr=M*(kk*.60f+aa*.30f+hh*.46f),sg=M*(kk*.86f+aa*.58f+hh*.78f),sb=M*(kk+aa+hh); float air=S(.04f,.30f,u)*(1-S(.72f,.97f,u)); float I0=I*mix(1,hc<.035f?7.f:.045f,air); k=S(.45f,.92f,u); M=mix(hc<.035f?5.f:.06f,1,S(.70f,.99f,u)); sr*=M;sg*=M;sb*=M; cr=mix(cr*I0,sr,k);cg=mix(cg*I0,sg,k);cb=mix(cb*I0,sb,k); I=1; land=u>=1;
          // spindrift: some grains near the top leave again with the wind
          if(land&&(hu(g*11+3)&3)!=0&&y>SUM-2.6f){ float life=1.5f+1.6f*h1(g*13+1),t0=T0+2.1f+life*h1(g*17+2); if(t>t0){ float ph=(t-t0)/life; int cy=(int)ph; float hz=h1(g*19+cy*101); float sx=TX[g],rg=powf(S(-2.6f,-.0f,y-SUM),1.5f)*S(.02f,.25f,TA[g]+TK[g]); if(hz<.75f*rg){ float te0=t0+cy*life; for(int s=0;s<2;s++){ float a=((s?t2:t)-t0)-cy*life; float w=1.25f+.8f*h1(g*23+cy),q=a*w; float xx=sx+q+.10f*q*q;  float te=t-a; float gu=sinf(te*2.6f+TZ[g]*2)+.6f*sinf(te*5.3f+y*3); X[s][i]=xx+.10f*a*sinf(3*xx+4*te+6*hz); Y[s][i]=y+.03f+.34f*a*powf(max(0.f,.5f+.5f*sinf(te0*4.3f+TZ[g]*1.7f+1.9f*xx)),2)*(1+.6f*hz)+a*(.12f+.13f*gu*.6f+.10f*(hz-.4f))-.03f*a*a+.10f*a*sinf(3.1f*xx-3.6f*t+TZ[g]*2)+.045f*a*sinf(8.3f*xx-7.f*t+y*5); Z[s][i]=TZ[g]+.35f*a*(h1(g*29+cy)-.5f)+.08f*a*sinf(5*xx+t); if(!s){ float A=S(0,.12f,a)*powf(1-a/life,1.6f); float gw_=.5f+.5f*sinf(te0*3.1f+1.5f*sinf(te0*1.3f)+TZ[g]*3+y*2.2f); float q3=mE*(.5f+3*h6+(hs>.995f?14.f:0.f))*1.9f*(.08f+1.5f*gw_*gw_*gw_)*(.03f+.26f*sun); cr=mix(cr,q3*.66f,S(0,.2f,a))*mix(1,A,S(0,.1f,a)); cg=mix(cg,q3*.88f,S(0,.2f,a))*mix(1,A,S(0,.1f,a)); cb=mix(cb,q3,S(0,.2f,a))*mix(1,A,S(0,.1f,a)); } } } } }
        }
        float d0=Z[0][i]-C.z,d1=Z[1][i]-D.z; if(d0<.16f||d1<.16f) continue; float i0_=1/d0,i1_=1/d1; float x0=C.sx+C.f*(X[0][i]-C.x)*i0_,y0=C.sy-C.f*(Y[0][i]-C.y)*i0_,x1=D.sx+D.f*(X[1][i]-D.x)*i1_,y1=D.sy-D.f*(Y[1][i]-D.y)*i1_; if(max(x0,x1)<-150||min(x0,x1)>W+150||max(y0,y1)<-150||min(y0,y1)>H+150) continue;
        if(fly&&d0>8){ float k=(X[0][i]-C.x)*i0_,s=(Y[0][i]-C.y)*i0_; float o=oc.at(k,Z[0][i]-.10f); al=S(-.006f,-.0005f,s-o); if(al<=0) continue; }
        float far_=fly&&SE[0][i]>0?S(.35f,.95f,SE[0][i]):0; float dk=fly?mix(1,mix(.03f,1,powf(1-S(wide?.50f:.37f,wide?.98f:.74f,(y0-OFF)/HS),1.3f)),S(6.6f,8.4f,t)*far_):1; float ps=dk*mix(min(12.f,powf(sd*i0_,1.6f)),1,far_); __m128 col=_mm_setr_ps(cr*I,cg*I,cb*I,0)*_mm_set1_ps(ps*al*S(.16f,.5f,d0)); float r=min(260.f*px,ap*C.f*fabsf(i0_-1/zf)); r=sqrtf(r*r+powf(r0*.8f*C.f*i0_,2)*(1-far_)); float dx=x1-x0,dy=y1-y0,len=sqrtf(dx*dx+dy*dy); int M=min(56,1+(int)(len/max(1.15f,r*.45f))); if(M==1){ dab(O,x0+dx*.5f,y0+dy*.5f,r,col,fine); continue; } col=col*_mm_set1_ps(1.f/M); float j=h1(g*31); for(int k=0;k<M;k++){ float s=(k+j)/M; dab(O,x0+dx*s,y0+dy*s,r,col,fine); } } } }
    // ------------------------ together, glow, film curve
    for(int l=0;l<NL;l++){ size_t n=P[0].b[l].size();
      #pragma omp parallel for simd
      for(size_t i=0;i<n;i++){ float s=0; for(int k=0;k<nt;k++) s+=P[k].b[l][i]; P[0].b[l][i]=s; } }
    for(int l=NL-1;l>0;l--) up(P[0].b[l],P[0].w[l],P[0].h[l],P[0].b[l-1],P[0].w[l-1],P[0].h[l-1],1);
    B.b[0]=P[0].b[0]; for(int l=1;l<NL;l++) down(B.b[l-1],B.w[l-1],B.h[l-1],B.b[l],B.w[l],B.h[l]); static const float gw[NL]={0,.022f,.018f,.014f,.011f,.009f,.008f};
    for(int l=1;l<NL;l++) for(auto&x:B.b[l]) x*=1; for(int l=NL-1;l>0;l--){ VF&T=l>1?B.b[l-1]:P[0].b[0]; if(l>1){ for(auto&x:T) x*=gw[l-1]; } if(l==NL-1) for(auto&x:B.b[l]) x*=gw[l]; up(B.b[l],B.w[l],B.h[l],T,B.w[l-1],B.h[l-1],1); }
    vector<uint8_t> raw((size_t)(W*6+1)*H); const VF&I=P[0].b[0]; float ex=getenv("EX")?atof(getenv("EX")):1.f;
    #pragma omp parallel for
    for(int j=0;j<H;j++){ uint8_t*o=&raw[(size_t)j*(W*6+1)]; *o++=0; for(int i=0;i<W;i++){ const float*q=&I[((size_t)(j+4)*P[0].w[0]+i+4)*4]; float u=(i+.5f)/W-.5f,w=(j+.5f)/H-.5f; float vg=1-S(.36f,.52f,fabsf(u))*.75f; vg*=1-S(.38f,.51f,fabsf(w))*.8f; float r=q[0]*ex*vg,g=q[1]*ex*vg,bb=q[2]*ex*vg; auto T=[](float x){ x=1-expf(-x*1.05f); x=x*x*(1.f)/(x+.012f); return powf(x,1/2.1f); }; float a[3]={T(r),T(g),T(bb)}; for(int k=0;k<3;k++){ float n=h1(i*7919u+j*104729u+fr*15485863u+k*31u)+h1(i*6133u+j*7907u+fr*32452843u+k*37u)-1; u32 q16=(u32)cl(a[k]*65535+.5f+n*32*(a[k]>.002f),0,65535); *o++=q16>>8; *o++=q16&255; } } }
    // png without packing
    static u32 ct[256]; if(!ct[1]) for(u32 i=0;i<256;i++){u32 q=i;for(int k=0;k<8;k++)q=q&1?0xedb88320u^(q>>1):q>>1;ct[i]=q;} FILE*fo=fopen((fn+".tmp").c_str(),"wb"); auto chunk=[&](const char*ty,const vector<uint8_t>&d){ u32 n=d.size(); uint8_t l[4]={(uint8_t)(n>>24),(uint8_t)(n>>16),(uint8_t)(n>>8),(uint8_t)n}; fwrite(l,1,4,fo); u32 q=~0u; for(int i=0;i<4;i++)q=ct[(q^ty[i])&255]^(q>>8); for(uint8_t x:d)q=ct[(q^x)&255]^(q>>8); q=~q; fwrite(ty,1,4,fo); fwrite(d.data(),1,n,fo); uint8_t e[4]={(uint8_t)(q>>24),(uint8_t)(q>>16),(uint8_t)(q>>8),(uint8_t)q}; fwrite(e,1,4,fo); };
    fwrite("\x89PNG\r\n\x1a\n",1,8,fo); vector<uint8_t> hd={(uint8_t)(W>>24),(uint8_t)(W>>16),(uint8_t)(W>>8),(uint8_t)W,(uint8_t)(H>>24),(uint8_t)(H>>16),(uint8_t)(H>>8),(uint8_t)H,16,2,0,0,0}; chunk("IHDR",hd); vector<uint8_t> z={0x78,1}; { const int NP=16; vector<vector<uint8_t>> pz(NP); vector<uLong> pa(NP); vector<size_t> pn(NP); size_t rw=W*6+1;
      #pragma omp parallel for schedule(dynamic,1)
      for(int k=0;k<NP;k++){ size_t a=(size_t)H*k/NP*rw,b=(size_t)H*(k+1)/NP*rw; pn[k]=b-a; pa[k]=adler32(1,&raw[a],b-a); z_stream q{}; deflateInit2(&q,1,Z_DEFLATED,-15,9,Z_DEFAULT_STRATEGY); pz[k].resize(deflateBound(&q,b-a)+64); q.next_in=&raw[a]; q.avail_in=b-a; q.next_out=pz[k].data(); q.avail_out=pz[k].size(); deflate(&q,k==NP-1?Z_FINISH:Z_FULL_FLUSH); pz[k].resize(pz[k].size()-q.avail_out); deflateEnd(&q); }
      uLong ad=pa[0]; for(int k=1;k<NP;k++) ad=adler32_combine(ad,pa[k],pn[k]); for(auto&p:pz) z.insert(z.end(),p.begin(),p.end()); for(int s=24;s>=0;s-=8) z.push_back(ad>>s); } chunk("IDAT",z); chunk("IEND",{}); fclose(fo); rename((fn+".tmp").c_str(),fn.c_str());
    fprintf(stderr,"%d t=%.2f K=%d pr=%.1f cw=%.2f %.1fs\n",fr,t,K,pr,cw,omp_get_wtime()-w0); } }
