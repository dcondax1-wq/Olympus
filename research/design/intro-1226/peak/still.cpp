// ./still OUT.png W H phone|wide SPP [front] [exposure] [fill]     one picture of the end of the film
#include "peak.h"
#include <string>
using namespace peak; using namespace std;
int main(int c,char**v){ int W=atoi(v[2]),H=atoi(v[3]); bool wide=!strcmp(v[4],"wide"); int spp=atoi(v[5]); f front=c>6?atof(v[6]):-1e5f,ex=c>7?atof(v[7]):.36f; load("matter_near.npy",.5f,"matter_far.npy",2.f);
  Cam q; q.W=W;q.H=H; q.o={0,-450,-5000}; f h9=W*9.f/16; q.fx=wide?h9*1.75f:W*2.45f; f tx=wide?.66f*W:.5f*W,ty=wide?(H-h9)/2+.30f*h9:.27f*H; q.sx=tx; q.sy=ty+q.fx*450/5000; bake(&q,1); double t0=omp_get_wtime(); vector<P> I((size_t)W*H,{0,0,0}); int sq=max(1,(int)lround(sqrt(spp)));
  #pragma omp parallel for schedule(dynamic,4)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){ Rn r{(uint64_t)j*1000003u+i*7919u+5}; r(); P s={0,0,0}; for(int k=0;k<sq*sq;k++){ f a=(i+(k%sq+r())/sq-q.sx)/q.fx,b=-(j+(k/sq+r())/sq-q.sy)/q.fx; P d=nrm({a,b,1}); f t=hit(q.o,d,3e4f); if(t<0){ if(k==sq&&s.x==0) break; continue; } P p=q.o+d*t; s=s+light(p,d,front,1,c>8?atof(v[8]):1); } I[(size_t)j*W+i]=s*(1.f/(sq*sq)); }
  fprintf(stderr,"picture %.1f s\n",omp_get_wtime()-t0); FILE*O=popen(("ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s "+to_string(W)+"x"+to_string(H)+" -i - -frames:v 1 "+v[1]).c_str(),"w"); vector<uint8_t> px((size_t)W*H*3); for(size_t k=0;k<I.size();k++){ f a[3]={I[k].x*ex,I[k].y*ex,I[k].z*ex}; for(int e=0;e<3;e++){ f x=a[e]; x=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f); px[k*3+e]=cl(powf(cl(x),1/2.2f)*255+h1(k*3+e),0,255); } } fwrite(px.data(),1,px.size(),O); pclose(O); }
