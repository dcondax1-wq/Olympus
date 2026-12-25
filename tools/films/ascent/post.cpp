// Light on the film: soft particles and light trails (depth-tested), bloom, light shafts, tone curve, 16-bit out.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
using std::vector; using std::min; using std::max;
static inline uint32_t hu(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static const float LOG0=1.f/8192;
// one pixel of light -> screen: normal (out) and HDR (hdr)
static inline void shade(const float c[3],size_t o,int x,int y,int W,float fade,float hk,float grain,uint32_t sd,uint16_t*out,uint16_t*hdr){
    float m=max(max(c[0],c[1]),c[2]); if(m<1e-6f) m=1e-6f; float tm=1-expf(-m*1.15f); // hue-keeping curve with a way to white
    float wh=m<=1.2f?0:min(1.f,(m-1.2f)/9.f); wh=wh*(2-wh)*.85f;
    float hl[3]; float hg=1+hk*(1-expf(-max(0.f,m-.9f)/7.f)); for(int i=0;i<3;i++){ float a=c[i]/m,a0=a; a=a+(1-a)*wh; float hp=a*tm,pc=1-expf(-c[i]*1.25f); float q=hp*.68f+pc*.32f; q=q*(q+.004f)/(q+.050f)*1.045f*min(1.f,fade*6); if(q<0)q=0; { float b=a0+(1-a0)*wh*.55f,hp2=b*tm,w2=hp2*.68f+pc*.32f; w2=w2*(w2+.004f)/(w2+.050f)*1.045f*min(1.f,fade*6); hl[i]=max(0.f,min(q,w2))*hg; }
      float s=q<=.0031308f?12.92f*q:1.055f*powf(q,1/2.4f)-.055f; uint32_t r=hu(sd+(uint32_t)(y*W+x)*3u+(grain>0?0:i)); float n=((r&0xffff)+(r>>16))/65535.f-1; s+=n*(grain*(.35f+.65f*(1-s))*min(1.f,s*14+.12f)+.0006f); 
      out[o+i]=(uint16_t)(min(1.f,max(0.f,s))*65535.f+.5f); }
    if(hdr){ float R=.6274f*hl[0]+.3293f*hl[1]+.0433f*hl[2],G=.0691f*hl[0]+.9195f*hl[1]+.0114f*hl[2],B=.0164f*hl[0]+.0880f*hl[1]+.8956f*hl[2]; const float wn=203.f/1000.f; R*=wn;G*=wn;B*=wn; float Yd=max(1e-6f,.2627f*R+.6780f*G+.0593f*B),k=powf(Yd,-1.f/6.f); float e[3]={R*k,G*k,B*k};
      for(int i=0;i<3;i++){ float E=min(1.f,max(0.f,e[i])),s=E<=1/12.f?sqrtf(3*E):.17883277f*logf(12*E-.28466892f)+.55991073f; uint32_t r=hu(sd+(uint32_t)(y*W+x)*3u); float n=((r&0xffff)+(r>>16))/65535.f-1; s+=n*(grain*.55f*(1-s)*min(1.f,s*14+.10f)+.0005f); hdr[o+i]=(uint16_t)(min(1.f,max(0.f,s))*65535.f+.5f); } }
}
extern "C" {
// n soft dots: x y (px), r (px, 1 sigma-ish), z (camera depth), colour * energy (energy spread over the dot), shape 0 gauss 1 disc; mode 1 = seen in the floor (weighted by its mirror mask)
__attribute__((visibility("default"))) void splat(float*rgb,const float*dep,const float*fm,int W,int H,int n,const float*P,int mode){
  for(int i=0;i<n;i++){ const float*p=P+i*8; float x=p[0],y=p[1],r=max(p[2],.62f),z=p[3],sh=p[7]; float R=sh>.5f?r*1.08f+1:r*2.6f;
    int xa=max(0,(int)floorf(x-R)),xb=min(W-1,(int)ceilf(x+R)),ya=max(0,(int)floorf(y-R)),yb=min(H-1,(int)ceilf(y+R)); if(xa>xb||ya>yb||z<=0) continue;
    float in=1/(r*r*3.14159f);
    for(int Y=ya;Y<=yb;Y++) for(int X=xa;X<=xb;X++){ float dx=X+.5f-x,dy=Y+.5f-y,d2=dx*dx+dy*dy,w; int o=Y*W+X;
      if(sh>.5f){ float d=sqrtf(d2)/r; if(d>1.08f) continue; w=in*(d<.86f?.85f:1.35f)*min(1.f,max(0.f,(1.05f-d)*r*.6f+.0f)); } else { w=in*expf(-d2/(r*r)); }
      if(mode) w*=fm[o]; else { float e=dep[o]-z; if(e<0) w*=max(0.f,1+e*2.5f); }
      if(w<=1e-7f) continue; rgb[3*o]+=p[4]*w; rgb[3*o+1]+=p[5]*w; rgb[3*o+2]+=p[6]*w; } }
}
}
struct Img{int w,h;vector<float>d;Img(int a,int b):w(a),h(b),d((size_t)a*b*3){}};
static Img down(const Img&a){ Img b((a.w+1)/2,(a.h+1)/2); for(int y=0;y<b.h;y++)for(int x=0;x<b.w;x++){ int X=min(2*x+1,a.w-1),Y=min(2*y+1,a.h-1); const float*p=&a.d[3*(2*y*a.w+2*x)],*q=&a.d[3*(2*y*a.w+X)],*r=&a.d[3*(Y*a.w+2*x)],*s=&a.d[3*(Y*a.w+X)]; for(int c=0;c<3;c++)b.d[3*(y*b.w+x)+c]=.25f*(p[c]+q[c]+r[c]+s[c]); } return b; }
static void blur(Img&a){ static const float k[5]={.2042f,.1802f,.1238f,.0663f,.0276f}; Img t(a.w,a.h); int w=a.w,h=a.h;
  for(int y=0;y<h;y++)for(int x=0;x<w;x++)for(int c=0;c<3;c++){ float s=a.d[3*(y*w+x)+c]*k[0]; for(int i=1;i<5;i++) s+=k[i]*(a.d[3*(y*w+max(0,x-i))+c]+a.d[3*(y*w+min(w-1,x+i))+c]); t.d[3*(y*w+x)+c]=s; }
  for(int y=0;y<h;y++){ const float*r[9]; for(int i=-4;i<=4;i++) r[i+4]=&t.d[3*(size_t)(min(h-1,max(0,y+i))*w)]; float*o=&a.d[3*(size_t)(y*w)]; for(int x=0;x<3*w;x++) o[x]=k[0]*r[4][x]+k[1]*(r[3][x]+r[5][x])+k[2]*(r[2][x]+r[6][x])+k[3]*(r[1][x]+r[7][x])+k[4]*(r[0][x]+r[8][x]); } }
static void upadd(Img&dst,const Img&s,float g){ // bilinear
  for(int y=0;y<dst.h;y++){ float fy=(y+.5f)*s.h/dst.h-.5f; int y0=(int)floorf(fy); float ty=fy-y0; int ya=min(s.h-1,max(0,y0)),yb=min(s.h-1,max(0,y0+1));
    for(int x=0;x<dst.w;x++){ float fx=(x+.5f)*s.w/dst.w-.5f; int x0=(int)floorf(fx); float tx=fx-x0; int xa=min(s.w-1,max(0,x0)),xb=min(s.w-1,max(0,x0+1));
      const float*a=&s.d[3*(ya*s.w+xa)],*b=&s.d[3*(ya*s.w+xb)],*c=&s.d[3*(yb*s.w+xa)],*e=&s.d[3*(yb*s.w+xb)]; float*o=&dst.d[3*(y*dst.w+x)];
      for(int i=0;i<3;i++) o[i]+=g*((a[i]*(1-tx)+b[i]*tx)*(1-ty)+(c[i]*(1-tx)+e[i]*tx)*ty); } } }
extern "C" {
// bloom: levels /2../2^n added back; shafts: light streaming from (sx,sy) px; then the tone curve, vignette, grain, fade -> u16
void finish(const float*rgb,int W,int H,float expo,float bloom,float shaft,float sx,float sy,float vig,float grain,float fade,const float*flash,uint32_t seed,const float*title,float tk,uint16_t*out,float streak,float hk,uint16_t*hdr,uint16_t*logp){
  Img full(W,H); size_t N=(size_t)W*H*3; for(size_t i=0;i<N;i++){ float v=rgb[i]; full.d[i]=v>0&&v<1e4f?v:(v>=1e4f?1e4f:0.f); }
  if(title) for(size_t i=0;i<(size_t)W*H;i++){ float a=title[4*i+3]*tk; if(a>0) for(int c=0;c<3;c++) full.d[3*i+c]=full.d[3*i+c]*(1-a)+title[4*i+c]*tk; }
  vector<Img> L; L.push_back(down(full)); int nl=7; for(int i=1;i<nl;i++) L.push_back(down(L.back()));
  if(shaft>0){ Img&q=L[2]; Img r(q.w,q.h); float cx=sx/W*q.w,cy=sy/H*q.h; const int S=48;
    for(int y=0;y<q.h;y++)for(int x=0;x<q.w;x++){ float a[3]={0,0,0},w=1,ws=0; float jit=(hu(y*7919+x*104729+seed)&255)/255.f; for(int s=0;s<S;s++){ float k=(s+jit)/S*.82f; int X=(int)(x+(cx-x)*k),Y=(int)(y+(cy-y)*k); if(X>=0&&Y>=0&&X<q.w&&Y<q.h){ const float*p=&q.d[3*(Y*q.w+X)]; for(int c=0;c<3;c++)a[c]+=min(p[c],6.f)*w; } ws+=w; w*=.965f; } for(int c=0;c<3;c++) r.d[3*(y*q.w+x)+c]=a[c]/ws; }
    blur(r); upadd(full,r,shaft); }
  if(streak>0){ Img&q=L[1]; Img r(q.w,q.h); float dk=expf(-1.f/(q.w*.085f)),nm=(1-dk)*.5f; const float tn[3]={.34f,.42f,1.f}; // the lens: a soft horizontal streak from the brightest points only
    for(int y=0;y<q.h;y++){ float a=0; for(int x=0;x<q.w;x++){ const float*p=&q.d[3*(y*q.w+x)]; float v=min(max(0.f,max(max(p[0],p[1]),p[2])-3.f),30.f); a=a*dk+v*nm; for(int c=0;c<3;c++) r.d[3*(y*q.w+x)+c]=a*tn[c]; } a=0; for(int x=q.w-1;x>=0;x--){ const float*p=&q.d[3*(y*q.w+x)]; float v=min(max(0.f,max(max(p[0],p[1]),p[2])-3.f),30.f); for(int c=0;c<3;c++) r.d[3*(y*q.w+x)+c]+=a*tn[c]; a=a*dk+v*nm; } }
    upadd(full,r,streak); }
  static const float g[7]={.30f,.26f,.22f,.18f,.15f,.13f,.10f};
  for(int i=0;i<nl;i++) blur(L[i]);
  for(int i=nl-1;i>0;i--) upadd(L[i-1],L[i],g[i]/g[i-1]*1.0f);
  upadd(full,L[0],bloom*g[0]);
  uint32_t sd=hu(seed*2654435761u+17); size_t N1=(size_t)W*H;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t o=3*((size_t)y*W+x); float fk=fade*fade; float c[3]={(full.d[o]*expo+flash[0])*fk,(full.d[o+1]*expo+flash[1])*fk,(full.d[o+2]*expo+flash[2])*fk}; /* the light itself goes down: the colours stay */
    float u=(x+.5f)/W*2-1,v=(y+.5f)/H*2-1,vg=1-vig*(.55f*u*u*u*u+.75f*v*v*v*v); for(float&q:c) q*=vg;
    if(logp){ static const int pl[3]={1,2,0}; uint32_t r=hu(sd+(uint32_t)(y*W+x)*7u+3); for(int i=0;i<3;i++){ float l=(log2f(max(0.f,c[pl[i]])+LOG0)+13.f)*(1023.f/20.f)+((r>>(i*10))&1023)/1023.f; logp[N1*i+(size_t)y*W+x]=(uint16_t)min(1023.f,max(0.f,l)); } continue; }
    shade(c,o,x,y,W,fade,hk,grain,sd,out,hdr);
  }
}
// a log master (planes G,B,R, 10 bit) through a 3x3 colour matrix: mixing the lights' colours again is the same as filming with other lights
void grade(const uint16_t*lg,int W,int H,const float*M,float fade,float hk,float grain,uint32_t seed,uint16_t*out,uint16_t*hdr){
  static float T[1024]; static bool ok=false; if(!ok){ for(int i=0;i<1024;i++) T[i]=max(0.f,exp2f(i*(20.f/1023.f)-13.f)-LOG0); ok=true; }
  uint32_t sd=hu(seed*2654435761u+17); size_t N1=(size_t)W*H;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t p=(size_t)y*W+x; float g=T[lg[p]&1023],b=T[lg[N1+p]&1023],r=T[lg[2*N1+p]&1023]; float c[3]; for(int i=0;i<3;i++) c[i]=M[3*i]*r+M[3*i+1]*g+M[3*i+2]*b;
    float lo=min(min(c[0],c[1]),c[2]); if(lo<0){ float Y=max(1e-7f,.2126f*c[0]+.7152f*c[1]+.0722f*c[2]),k=Y/(Y-lo); for(float&q:c) q=max(0.f,Y+(q-Y)*k); }
    shade(c,3*p,x,y,W,fade,hk,grain,sd,out,hdr); }
}
}
