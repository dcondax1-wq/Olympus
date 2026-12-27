// The crew room, path traced once (real light), saved as a float PPM. gcc -O3 -march=native -fopenmp -ffast-math room.c -lm
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
typedef struct{float x,y,z;}V;
static inline V v(float x,float y,float z){V r={x,y,z};return r;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);} static inline V had(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V norm(V a){return mul(a,1/sqrtf(dot(a,a)));}
typedef struct{uint64_t s;}R; static inline float rnd(R*r){r->s^=r->s<<13;r->s^=r->s>>7;r->s^=r->s<<17;return (r->s>>40)*(1.0f/16777216.0f);}
typedef struct{V a,b;float dif,spec,rough;V em;}B;
static B bx[64];int nb=0,L[16],nl=0;
static void box(float x0,float y0,float z0,float x1,float y1,float z1,float d,float s,float r,V e){B b={v(x0,y0,z0),v(x1,y1,z1),d,s,r,e};if(e.x+e.y+e.z>0)L[nl++]=nb;bx[nb++]=b;}
static inline float hitb(V o,V d,V a,V b,V*n){float tx1=(a.x-o.x)/d.x,tx2=(b.x-o.x)/d.x,ty1=(a.y-o.y)/d.y,ty2=(b.y-o.y)/d.y,tz1=(a.z-o.z)/d.z,tz2=(b.z-o.z)/d.z;
 float nx=fminf(tx1,tx2),fx=fmaxf(tx1,tx2),ny=fminf(ty1,ty2),fy=fmaxf(ty1,ty2),nz=fminf(tz1,tz2),fz=fmaxf(tz1,tz2);
 float tn=fmaxf(nx,fmaxf(ny,nz)),tf=fminf(fx,fminf(fy,fz));if(tn>tf||tn<1e-4f)return 1e9f;
 if(tn==nx)*n=v(d.x>0?-1:1,0,0);else if(tn==ny)*n=v(0,d.y>0?-1:1,0);else *n=v(0,0,d.z>0?-1:1);return tn;}
#define WZ 3.6f
#define RD .10f
#define RP .105f
#define RW .058f
typedef struct{float t;V n;int id;float dif,spec,rough;V em;}H;
static H scene(V o,V d){H h;h.t=1e9f;h.id=-1;h.em=v(0,0,0);V n;
 for(int i=0;i<nb;i++){float t=hitb(o,d,bx[i].a,bx[i].b,&n);if(t<h.t){h.t=t;h.n=n;h.id=i;h.dif=bx[i].dif;h.spec=bx[i].spec;h.rough=bx[i].rough;h.em=bx[i].em;}}
 if(d.y<0){float t=-o.y/d.y;if(t>1e-4f&&t<h.t){V p=add(o,mul(d,t));if(p.z<WZ){h.t=t;h.n=v(0,1,0);h.id=100;h.dif=.035f;h.spec=1;h.rough=.0075f;h.em=v(0,0,0);
   float gx=fabsf(p.x/1.575f-floorf(p.x/1.575f+.5f))*1.575f,gz=fabsf(p.z/1.575f-floorf(p.z/1.575f+.5f))*1.575f;if(gx<.004f||gz<.006f){h.spec=.05f;h.dif=.01f;}}}}
 if(d.y>0){float t=(5.2f-o.y)/d.y;if(t>1e-4f&&t<h.t){h.t=t;h.n=v(0,-1,0);h.id=101;h.dif=.05f;h.spec=0;h.em=v(0,0,0);}}
 if(d.z>0){float t0=(WZ-RD-o.z)/d.z,t1=(WZ-o.z)/d.z;if(t0<1e-4f)t0=1e-4f;if(t0<h.t&&t1>0){float x0=o.x+d.x*t0,x1=o.x+d.x*t1;int i0=(int)floorf(x0/RP),i1=(int)floorf(x1/RP),s=i1>=i0?1:-1;
   for(int i=i0,k=0;k<40;k++,i+=s){V a=v(i*RP,-1,WZ-RD),b=v(i*RP+RW,6,WZ+.1f);float t=hitb(o,d,a,b,&n);if(t<h.t){h.t=t;h.n=n;h.id=102;h.dif=.16f;h.spec=.35f;h.rough=.25f;h.em=v(0,0,0);break;}if(i==i1)break;}
   if(t1<h.t){h.t=t1;h.n=v(0,0,-1);h.id=103;h.dif=.05f;h.spec=0;h.em=v(0,0,0);}}}
 return h;}
static V onb(V n,V l){V t=fabsf(n.x)>.5f?v(0,1,0):v(1,0,0);V b=norm(v(n.y*t.z-n.z*t.y,n.z*t.x-n.x*t.z,n.x*t.y-n.y*t.x));V c=v(n.y*b.z-n.z*b.y,n.z*b.x-n.x*b.z,n.x*b.y-n.y*b.x);return add(add(mul(b,l.x),mul(c,l.y)),mul(n,l.z));}
static V trace(V o,V d,R*r){V T=v(1,1,1),C=v(0,0,0);int sp=1;
 for(int k=0;k<6;k++){H h=scene(o,d);if(h.id<0)break;if(h.em.x+h.em.y+h.em.z>0){if(sp)C=add(C,had(T,h.em));break;}
  V p=add(add(o,mul(d,h.t)),mul(h.n,2e-4f));float c=fabsf(dot(d,h.n));float F=h.spec*(.045f+.955f*powf(1-c,5));float ps=F>0?fminf(.9f,fmaxf(.3f,F*2)):0;
  if(rnd(r)<ps){T=mul(T,F/ps);V q=sub(d,mul(h.n,2*dot(d,h.n)));float a=h.rough,u=rnd(r),w=6.2831853f*rnd(r);float rr=a*sqrtf(-logf(1-u*.98f));V m=onb(q,v(rr*cosf(w),rr*sinf(w),1));d=norm(m);if(dot(d,h.n)<=0)break;o=p;sp=1;}
  else{T=mul(T,h.dif/(1-ps));
   for(int j=0;j<nl;j++){B*b=&bx[L[j]];V q=v(b->a.x+(b->b.x-b->a.x)*rnd(r),b->a.y+(b->b.y-b->a.y)*rnd(r),b->a.z+(b->b.z-b->a.z)*rnd(r));V l=sub(q,p);float d2=dot(l,l);V ld=mul(l,1/sqrtf(d2));float cs=dot(ld,h.n);if(cs<=0)continue;H s=scene(p,ld);if(s.id!=L[j])continue;
     V e=v(b->b.x-b->a.x,b->b.y-b->a.y,b->b.z-b->a.z);float A=fabsf(ld.x)*e.y*e.z+fabsf(ld.y)*e.x*e.z+fabsf(ld.z)*e.x*e.y;float g=cs*A/d2/3.14159f;if(g>4)g=4;C=add(C,mul(had(T,b->em),g));}
   float u=rnd(r),w=6.2831853f*rnd(r),q=sqrtf(u);d=onb(h.n,v(q*cosf(w),q*sinf(w),sqrtf(1-u)));o=p;sp=0;}
  if(k>2){float m=fmaxf(T.x,fmaxf(T.y,T.z));if(rnd(r)>m*4+.05f)break;T=mul(T,1/fminf(1,m*4+.05f));}}
 return C;}
int main(int c,char**a){int W=atoi(a[1]),HH=atoi(a[2]),N=atoi(a[3]);V z0=v(0,0,0);
 V col[3]={v(.16f,.52f,1),v(.74f,.88f,1),v(.46f,.34f,1)};
 for(int i=0;i<3;i++){float x=(i-1)*3.15f;V e=col[i];
  box(x-1.42f,.92f,0,x+1.42f,.95f,1.1f,.03f,1,.05f,z0);              // top
  box(x-1.42f,0,.02f,x-1.395f,.92f,1.08f,.03f,1,.06f,z0);box(x+1.395f,0,.02f,x+1.42f,.92f,1.08f,.03f,1,.06f,z0); // sides
  box(x-1.36f,.905f,.03f,x+1.36f,.911f,.038f,0,0,0,mul(e,4.2f));         // light under the front edge
  box(x-1.36f,1.21f,.55f,x+1.36f,2.98f,.565f,0,0,0,mul(e,.05f));     // the glass itself, faint
  box(x-1.36f,1.198f,.548f,x+1.36f,1.203f,.553f,0,0,0,mul(e,2.6f));}
 box(-9,.02f,WZ-.32f,9,.032f,WZ-.30f,0,0,0,v(5.f,7.f,10.f));        // wall washed from the floor
 box(-9,5.1f,WZ-.75f,9,5.112f,WZ-.73f,0,0,0,v(9.f,12.f,17.f));
 box(-9,0,WZ-.40f,9,.075f,WZ-.385f,.02f,1,.1f,z0);box(-9,5.0f,WZ-.80f,9,5.2f,WZ-.785f,.02f,0,.1f,z0);
 V o=v(0,1.75f,-7.4f);float D=7.95f,hw=4.92f;float *f=calloc(W*HH*3,4);
 #pragma omp parallel for schedule(dynamic,4)
 for(int y=0;y<HH;y++){R r={0x9E3779B97F4A7C15ull*(y+7)^0xD1B54A32D192ED03ull};for(int x=0;x<W;x++){V s=v(0,0,0);for(int k=0;k<N;k++){float px=((x+rnd(&r))/W*2-1)*hw,py=(.5f-(y+rnd(&r))/HH)*2*hw*HH/W;
   V d=norm(v(px,py-.30f,D));V q=trace(o,d,&r);float m=fmaxf(q.x,fmaxf(q.y,q.z));if(m>6)q=mul(q,6/m);s=add(s,q);}int i=(y*W+x)*3;f[i]=s.x/N;f[i+1]=s.y/N;f[i+2]=s.z/N;}}
 fwrite(f,4,W*HH*3,stdout);return 0;}
