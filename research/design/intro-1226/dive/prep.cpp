// horizon shadows (soft), sky view, tileable cloud noise
#include <cmath>
#include <vector>
#include <cstdint>
#include <algorithm>
#include <thread>
using namespace std;
template<class F> static void par(int n,F f){ vector<thread> t; for(int k=0;k<4;k++) t.emplace_back([=]{for(int j=k;j<n;j+=4) f(j);}); for(auto&x:t) x.join(); }
static float smp(const float*h,int n,float x,float y){ x=min(max(x,0.f),n-1.001f);y=min(max(y,0.f),n-1.001f);int X=x,Y=y;float u=x-X,v=y-Y;const float*q=h+Y*n+X;return (q[0]*(1-u)+q[1]*u)*(1-v)+(q[n]*(1-u)+q[n+1]*u)*v; }
extern "C" {
// h in km, cell in km, light direction (x,y,z), width of the soft edge
void shadow(const float*h,float*o,int n,float cell,float lx,float ly,float lz,float soft){ float l=hypotf(lx,ly),dx=lx/l,dy=ly/l,tl=lz/l; par(n,[=](int j){ for(int i=0;i<n;i++){ float z=h[j*n+i],m=-9; float s=1.5f; for(int k=0;k<220;k++){ float x=i+dx*s,y=j+dy*s; if(x<0||y<0||x>=n-1||y>=n-1) break; m=max(m,(smp(h,n,x,y)-z)/(s*cell)); if(m>tl+soft) break; s*=1.028f; s+=.35f; } float v=(tl+soft-m)/(2*soft); v=min(1.f,max(0.f,v)); o[j*n+i]=v*v*(3-2*v); } }); }
void skyview(const float*h,float*o,int n,float cell){ par(n,[=](int j){ for(int i=0;i<n;i++){ float z=h[j*n+i],a=0; for(int d=0;d<12;d++){ float an=(d+.5f*((i*7+j*3)%2))*.5235988f,dx=cosf(an),dy=sinf(an),m=0,s=1.5f; for(int k=0;k<22;k++){ m=max(m,(smp(h,n,i+dx*s,j+dy*s)-z)/(s*cell)); s*=1.32f; } a+=1-m/sqrtf(1+m*m); } o[j*n+i]=a/12; } }); }
}
static uint32_t hu(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static float hs(int x,int y,int z,int p,uint32_t s){ x=((x%p)+p)%p;y=((y%p)+p)%p;z=((z%p)+p)%p; return hu(x*73856093u^hu(y*19349663u^hu(z*83492791u^s)))/4294967296.f; }
static float wor(float x,float y,float z,int p,uint32_t s){ x*=p;y*=p;z*=p;int X=x,Y=y,Z=z;float m=9;for(int c=-1;c<2;c++)for(int b=-1;b<2;b++)for(int a=-1;a<2;a++){float u=X+a+hs(X+a,Y+b,Z+c,p,s)-x,v=Y+b+hs(X+a,Y+b,Z+c,p,s+7)-y,w=Z+c+hs(X+a,Y+b,Z+c,p,s+13)-z;m=min(m,u*u+v*v+w*w);}return 1-min(1.f,sqrtf(m)); }
static float val(float x,float y,float z,int p,uint32_t s){ x*=p;y*=p;z*=p;int X=x,Y=y,Z=z;float u=x-X,v=y-Y,w=z-Z; auto g=[&](int a,int b,int c){ float t=6.2831853f*hs(X+a,Y+b,Z+c,p,s),q=2*hs(X+a,Y+b,Z+c,p,s+5)-1,r=sqrtf(1-q*q); return r*cosf(t)*(u-a)+r*sinf(t)*(v-b)+q*(w-c); }; auto f=[](float t){return t*t*t*(t*(t*6-15)+10);}; float U=f(u),V=f(v),W=f(w); auto L=[](float a,float b,float t){return a+(b-a)*t;}; return L(L(L(g(0,0,0),g(1,0,0),U),L(g(0,1,0),g(1,1,0),U),V),L(L(g(0,0,1),g(1,0,1),U),L(g(0,1,1),g(1,1,1),U),V),W); }
extern "C" void noise3(float*o,int n){ par(n,[=](int k){ for(int j=0;j<n;j++)for(int i=0;i<n;i++){ float x=i/(float)n,y=j/(float)n,z=k/(float)n; float w=.6f*wor(x,y,z,5,1)+.28f*wor(x,y,z,11,2)+.12f*wor(x,y,z,23,3); float q=val(x,y,z,4,9)+.5f*val(x,y,z,8,10)+.25f*val(x,y,z,16,11); o[(k*n+j)*n+i]=min(1.f,max(0.f,w*1.15f-.12f+.38f*q)); } }); }
