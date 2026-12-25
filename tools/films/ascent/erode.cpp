// A mountain that weather made: ridged noise, then a few million raindrops carrying rock downhill.
#include <cmath>
#include <vector>
#include <cstdint>
#include <algorithm>
using namespace std;
static uint32_t hu(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static float hh(int x,int y,uint32_t s){return hu((uint32_t)x*73856093u^(uint32_t)y*19349663u^s*83492791u)/4294967296.f;}
static float gn(float x,float y,uint32_t s){ int X=(int)floorf(x),Y=(int)floorf(y); float fx=x-X,fy=y-Y; auto g=[&](int a,int b){float t=6.2831853f*hh(X+a,Y+b,s);return cosf(t)*(fx-a)+sinf(t)*(fy-b);}; float u=fx*fx*fx*(fx*(fx*6-15)+10),v=fy*fy*fy*(fy*(fy*6-15)+10);
  float a=g(0,0),b=g(1,0),c=g(0,1),d=g(1,1); return 1.42f*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v); }
extern "C" void mountain(float*h,int n,float ext,float peak,uint32_t seed,int drops){
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){ float x=(i/(float)(n-1)-.5f)*ext,y=(j/(float)(n-1)-.5f)*ext; float wx=x+1.1f*gn(x*.16f,y*.16f,seed+50)+.35f*gn(x*.5f,y*.5f,seed+52),wy=y+1.1f*gn(x*.16f+9,y*.16f-4,seed+51)+.35f*gn(x*.5f+5,y*.5f,seed+53);
    float f=.21f,a=1,s=0,w=1,nrm=0; for(int o=0;o<9;o++){ float r=1-fabsf(gn(wx*f+o*3.1f,wy*f-o*1.7f,seed+o)); r*=r; r*=w; w=min(1.f,max(0.f,r*2.0f)); s+=r*a; nrm+=a; f*=2.03f; a*=.47f; }
    s/=nrm; float d=sqrtf(x*x+y*y),an=atan2f(y,x); float rid=1+.16f*cosf(an*3+.6f)+.10f*cosf(an*5-1.1f); float env=expf(-powf(d/(4.9f*rid),1.25f)); float far=.34f*(1-expf(-d*d/70.f)); h[j*n+i]=peak*(env*(.62f+.62f*s)+far*s*1.15f)-.4f*expf(-d*d/200); }
  // pull the very top into one clean summit
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){ float x=(i/(float)(n-1)-.5f)*ext,y=(j/(float)(n-1)-.5f)*ext,d=sqrtf(x*x+y*y); h[j*n+i]+=peak*.20f*expf(-powf(d/.95f,1.1f)); }
  float cell=ext/(n-1); uint32_t rs=seed*977+5; auto rnd=[&](){rs=hu(rs+0x9e3779b9u);return rs/4294967296.f;}; const int R=2;
  for(int k=0;k<drops;k++){ float px=rnd()*(n-8)+3,py=rnd()*(n-8)+3,dx=0,dy=0,v=1,wat=1,sed=0;
    for(int s=0;s<72;s++){ int X=(int)px,Y=(int)py; if(X<3||Y<3||X>=n-4||Y>=n-4) break; float u=px-X,w=py-Y; float*q=h+Y*n+X; float a=q[0],b=q[1],c=q[n],d=q[n+1]; float gx=((b-a)*(1-w)+(d-c)*w)/cell,gy=((c-a)*(1-u)+(d-b)*u)/cell,ho=a*(1-u)*(1-w)+b*u*(1-w)+c*(1-u)*w+d*u*w;
      dx=dx*.12f-gx*.88f; dy=dy*.12f-gy*.88f; float l=sqrtf(dx*dx+dy*dy); if(l<1e-6f) break; dx/=l;dy/=l; float nx=px+dx,ny=py+dy; int X2=(int)nx,Y2=(int)ny; if(X2<3||Y2<3||X2>=n-4||Y2>=n-4) break; float u2=nx-X2,w2=ny-Y2; float*q2=h+Y2*n+X2; float hn=q2[0]*(1-u2)*(1-w2)+q2[1]*u2*(1-w2)+q2[n]*(1-u2)*w2+q2[n+1]*u2*w2; float dh=hn-ho;
      float cap=max(-dh/cell,.02f)*v*wat*.020f; if(sed>cap||dh>0){ float dep=dh>0?min(dh,sed):(sed-cap)*.18f; sed-=dep; q[0]+=dep*(1-u)*(1-w);q[1]+=dep*u*(1-w);q[n]+=dep*(1-u)*w;q[n+1]+=dep*u*w; }
      else { float er=min((cap-sed)*.32f,-dh*.9f); float sw=0; for(int B=-R;B<=R;B++)for(int A=-R;A<=R;A++) sw+=max(0.f,R+.5f-sqrtf((float)(A*A+B*B))); for(int B=-R;B<=R;B++)for(int A=-R;A<=R;A++){ float m=max(0.f,R+.5f-sqrtf((float)(A*A+B*B)))/sw; h[(Y+B)*n+X+A]-=er*m; } sed+=er; }
      v=sqrtf(max(0.f,v*v-dh*6)); wat*=.985f; px=nx;py=ny; } }
}
extern "C" void noisetex(float*o,int n,uint32_t seed){ // tileable fbm, 0..1
  auto tn=[&](float x,float y,int per,uint32_t s){ int X=(int)floorf(x),Y=(int)floorf(y); float fx=x-X,fy=y-Y; auto g=[&](int a,int b){int A=((X+a)%per+per)%per,B=((Y+b)%per+per)%per;float t=6.2831853f*hh(A,B,s);return cosf(t)*(fx-a)+sinf(t)*(fy-b);}; float u=fx*fx*fx*(fx*(fx*6-15)+10),v=fy*fy*fy*(fy*(fy*6-15)+10); float a=g(0,0),b=g(1,0),c=g(0,1),d=g(1,1); return 1.42f*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v); };
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){ float x=i/(float)n,y=j/(float)n,a=.5f,s=0; int p=6; for(int k=0;k<6;k++){ s+=a*tn(x*p,y*p,p,seed+k); p*=2; a*=.52f; } o[j*n+i]=min(1.f,max(0.f,.5f+.62f*s)); }
}
