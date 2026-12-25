// aggTrades zip -> per-minute m1 + footprint (binary, temp folder only). usage: ingest file.zip table.txt out_prefix
// table.txt lines: session start_unix tau100 lot   (sorted by start; 390 minutes each; tau in 0.01 price units)
#include <zlib.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <vector>
#include <map>
#include <string>
#include <algorithm>
struct S{int64_t t0;int64_t tau;double lot;};
#pragma pack(push,1)
struct M{int64_t t;double o,h,l,c,vol,buy,sell,n,nb,ns,vwap,v1b,v1s,v2b,v2s,ro,rh,rl,rc,rv;};
struct F{int64_t t;int32_t k;float a,b;};
#pragma pack(pop)
std::vector<S> T;size_t si=0;FILE*fm,*ff;int64_t cur=-1;M m;double pv=0;int64_t ph,pl;S cs;
std::vector<double> A,B;int64_t kb=0;             // dense footprint around kb
static inline int64_t K(int64_t p){return (2*p+cs.tau)/(2*cs.tau);}
void flush(){ if(cur<0)return; m.h=K(ph)*.25;m.l=K(pl)*.25;m.rh=ph;m.rl=pl;m.vwap=pv/m.rv/cs.tau*.25;
  fwrite(&m,sizeof m,1,fm); for(size_t i=0;i<A.size();i++) if(A[i]>0||B[i]>0){F f{cur,(int32_t)(kb+(int64_t)i),(float)A[i],(float)B[i]};fwrite(&f,sizeof f,1,ff);} cur=-1;}
void trade(int64_t p,double q,int64_t ms,bool sell){
  int64_t s=ms/1000; while(si<T.size()&&s>=T[si].t0+390*60)si++; if(si>=T.size()||s<T[si].t0){ if(cur>=0)flush(); return;}
  int64_t mi=s/60*60; if(mi<cur)mi=cur;            // tiny time disorder: keep in the current minute
  if(mi!=cur){flush();cs=T[si];cur=mi;memset(&m,0,sizeof m);m.t=mi;m.o=K(p)*.25;m.ro=p;ph=pl=p;pv=0;A.clear();B.clear();kb=K(p);}
  int64_t k=K(p); if(A.empty()){A.assign(1,0);B.assign(1,0);kb=k;}
  if(k<kb){size_t d=kb-k+64;A.insert(A.begin(),d,0.);B.insert(B.begin(),d,0.);kb-=d;}
  if(k-kb>=(int64_t)A.size()){A.resize(k-kb+64,0.);B.resize(k-kb+64,0.);}
  double v=q/cs.lot; ph=std::max(ph,p);pl=std::min(pl,p);m.c=k*.25;m.rc=p;m.rv+=q;m.vol+=v;m.n++;pv+=p*q;
  if(sell){m.sell+=v;m.ns++;B[k-kb]+=v;if(v>=10)m.v1s+=v;if(v>=50)m.v2s+=v;}else{m.buy+=v;m.nb++;A[k-kb]+=v;if(v>=10)m.v1b+=v;if(v>=50)m.v2b+=v;}
}
static double num(const char*&c){double x=0;while(*c>='0'&&*c<='9')x=x*10+(*c++-'0');if(*c=='.'){c++;double f=.1;while(*c>='0'&&*c<='9'){x+=(*c++-'0')*f;f*=.1;}}return x;}
int64_t last=-1;long long ndup=0;   // some source files repeat rows (2022-09-12/13): a trade id already seen is skipped
void line(const char*c){ if(*c<'0'||*c>'9')return; int64_t id=0;while(*c!=',')id=id*10+(*c++-'0');c++; if(id<=last){ndup++;return;}last=id; double p=num(c);c++;double q=num(c);c++;
  while(*c!=',')c++;c++;while(*c!=',')c++;c++; int64_t t=0;while(*c>='0'&&*c<='9')t=t*10+(*c++-'0');c++; if(t>100000000000000LL)t/=1000;
  trade(llround(p*100),q,t,*c=='t'||*c=='T'); }
int main(int ac,char**av){
  FILE*t=fopen(av[2],"r");char nm[16];long long a,b;double l;while(fscanf(t,"%15s %lld %lld %lf",nm,&a,&b,&l)==4)T.push_back({a,b,l});fclose(t);
  std::string o=av[3];fm=fopen((o+".m1").c_str(),"wb");ff=fopen((o+".fp").c_str(),"wb");
  FILE*z=fopen(av[1],"rb");unsigned char h[30];if(!z||fread(h,1,30,z)!=30||memcmp(h,"PK\3\4",4)){fprintf(stderr,"bad zip %s\n",av[1]);return 2;}
  fseek(z,h[26]+h[27]*256+h[28]+h[29]*256,SEEK_CUR);
  z_stream s{};inflateInit2(&s,-15);std::vector<unsigned char> in(1<<20);std::vector<char> out((4<<20)+1);size_t have=0;int r=Z_OK;uLong crc=0;long long N=0;
  while(r!=Z_STREAM_END){ if(!s.avail_in){s.avail_in=fread(in.data(),1,in.size(),z);s.next_in=in.data();if(!s.avail_in){fprintf(stderr,"cut zip\n");return 3;}}
    s.next_out=(Bytef*)out.data()+have;s.avail_out=(4<<20)-have;size_t b0=s.avail_out;r=inflate(&s,Z_NO_FLUSH);if(r!=Z_OK&&r!=Z_STREAM_END){fprintf(stderr,"inflate %d\n",r);return 4;}
    crc=crc32(crc,(Bytef*)out.data()+have,b0-s.avail_out);have+=b0-s.avail_out;char*p=out.data(),*e=p+have,*q;
    while((q=(char*)memchr(p,'\n',e-p))){*q=0;line(p);N++;p=q+1;} have=e-p;memmove(out.data(),p,have);}
  flush();
  // crc from the central directory
  fseek(z,-70000,SEEK_END);std::vector<unsigned char> tl(70000);if(ftell(z)<0)return 5;size_t g=fread(tl.data(),1,70000,z);uint32_t c2=0;bool ok=false;
  for(size_t i=0;i+46<g;i++)if(!memcmp(&tl[i],"PK\1\2",4)){memcpy(&c2,&tl[i+16],4);ok=true;}
  if(!ok||c2!=crc){fprintf(stderr,"crc mismatch\n");return 6;}
  fclose(fm);fclose(ff);printf("%s rows %lld repeated %lld ok\n",av[1],N,ndup);return 0;}
