// bookTicker zip (stdin = csv) -> per-minute top-of-book features, one snapshot a second. usage: unzip -p f.zip | book table.txt out.bk
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <vector>
#include <algorithm>
struct S{int64_t t0;int64_t tau;double lot;};std::vector<S> T;size_t si=0;
struct Q{double b,bq,a,aq;};struct R{double t,n,imb1,ofi,pa,pb,sa,sb,am,bm;};R r{-1};FILE*fo;Q pq;bool hp=false;
void fl(){if(r.t>=0){r.imb1/=r.n;fwrite(&r,sizeof r,1,fo);}r=R{-1};}
void snap(int64_t s,Q q){ while(si<T.size()&&s>=T[si].t0+390*60)si++; if(si>=T.size()||s<T[si].t0){fl();hp=false;return;}
  double L=T[si].lot;q.bq/=L;q.aq/=L;int64_t m=s/60*60;bool nw=(double)m!=r.t;if(nw){fl();r=R{(double)m};}
  r.n++;r.imb1+=(q.bq-q.aq)/std::max(q.bq+q.aq,1e-12);r.am=std::max(r.am,q.aq);r.bm=std::max(r.bm,q.bq);
  if(hp&&!nw){ r.ofi+=(q.b>=pq.b)*q.bq-(q.b<=pq.b)*pq.bq-(q.a<=pq.a)*q.aq+(q.a>=pq.a)*pq.aq;}
  if(hp&&q.b==pq.b){auto f=[&](double n,double o,double&pl,double&st){double c=n-o;if(fabs(c)>=std::max(20.,.5*o)){if(c<0)pl++;else st++;}};
    f(q.bq,pq.bq,r.pb,r.sb);if(q.a==pq.a)f(q.aq,pq.aq,r.pa,r.sa);}
  pq=q;hp=true;}
int main(int ac,char**av){FILE*t=fopen(av[1],"r");char nm[16];long long a,b;double l;while(fscanf(t,"%15s %lld %lld %lf",nm,&a,&b,&l)==4)T.push_back({a,b,l});
  fo=fopen(av[2],"wb");static char B[(4<<20)+1];size_t have=0,g;int64_t cs=-1;Q q{};
  while((g=fread(B+have,1,(4<<20)-have,stdin))>0){have+=g;char*p=B,*e=B+have,*n;
    while((n=(char*)memchr(p,'\n',e-p))){*n=0;if(*p>='0'&&*p<='9'){const char*c=p;auto nx=[&]{while(*c!=',')c++;c++;};
        auto num=[&]{double x=0;while(*c>='0'&&*c<='9')x=x*10+(*c++-'0');if(*c=='.'){c++;double f=.1;while(*c>='0'&&*c<='9'){x+=(*c++-'0')*f;f*=.1;}}c++;return x;};
        nx();Q w;w.b=round(num()*100);w.bq=num();w.a=round(num()*100);w.aq=num();int64_t s=(int64_t)num()/1000;
        if(s>cs){if(cs>=0)snap(cs,q);cs=s;}q=w;}p=n+1;}
    have=e-p;memmove(B,p,have);}
  if(cs>=0)snap(cs,q);fl();fclose(fo);return 0;}
