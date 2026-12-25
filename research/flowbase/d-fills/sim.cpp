// Order cost simulator on a full order-by-order day. g++ -O2 -o sim sim.cpp ; ./sim in.bin session_start_ns hours outprefix
// Rules: PREREG.md. Output goes to the scratch folder only (license: never commit these tables).
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <vector>
#include <map>
#include <string>
#include <unordered_map>
#include <algorithm>
using namespace std;
#pragma pack(push,1)
struct Rec{uint64_t ts,oid;int32_t px,sz;char act,side;uint8_t fl;uint8_t pad[5];};
#pragma pack(pop)
static_assert(sizeof(Rec)==32,"rec");
const int NP=1<<18; const int NS=7; const int SZ[NS]={1,2,4,5,10,20,40}; const uint64_t S=1000000000ull;
struct Ord{int32_t px,sz;uint64_t st;int8_t s;int32_t fl;}; // fl = filled but the C / M that says so has not come yet
struct Virt{int kind,off,minute;int8_t s;int32_t px;uint64_t st,t0,expire;float mid;long ahead,ahead0;long got;uint64_t touch,thru,tf[NS];bool dead;};
struct Stop{int kind,minute;int8_t s;int32_t px;uint64_t t0,trig;};
struct Pend{uint64_t due;int di;int stop;};
static long lvl[2][NP]; static int best[2]={-1,NP};           // 0 bid, 1 ask
unordered_map<uint64_t,Ord> ob; vector<Virt> V; static vector<int> vb[2][NP]; int vmax=-1,vmin=NP; // extreme virtual prices
vector<Stop> ST; multimap<int,int> sb,ss; uint64_t stampc=1; long fifo_ok=0,fifo_bad=0;
FILE *fs;
void add(int s,int p,int z){lvl[s][p]+=z; if(s==0){if(p>best[0])best[0]=p;}else if(p<best[1])best[1]=p;}
void rem(int s,int p,int z){lvl[s][p]-=z; if(lvl[s][p]<=0){lvl[s][p]=0;
  if(s==0&&p==best[0]){while(best[0]>=0&&lvl[0][best[0]]==0)best[0]--;} if(s==1&&p==best[1]){while(best[1]<NP&&lvl[1][best[1]]==0)best[1]++;}}}
// average price for a taker: side 0 = buy (walks asks), 1 = sell
double walk(int side,int n){double c=0;int left=n; if(side==0){for(int p=best[1];p<NP&&p<best[1]+400&&left>0;p++){long q=min<long>(lvl[1][p],left);c+=q*(double)p;left-=q;}}
  else {for(int p=best[0];p>=0&&p>best[0]-400&&left>0;p--){long q=min<long>(lvl[0][p],left);c+=q*(double)p;left-=q;}}
  return left?NAN:c/n;}
bool ok(){return best[0]>=0&&best[1]<NP&&best[0]<best[1];}
void vgive(Virt&v,int z,uint64_t t){long g=v.got;v.got+=z;for(int i=0;i<NS;i++)if(g<SZ[i]&&v.got>=SZ[i])v.tf[i]=t; if(v.got>=SZ[NS-1])v.dead=true;}
// a real order leaves (or loses) z at side s price p with stamp st: virtual orders behind it move up
void vahead(int s,int p,uint64_t st,int z){for(int i:vb[s][p]){Virt&v=V[i];if(!v.dead&&st<v.st)v.ahead=max(0l,v.ahead-z);}}
// z contracts traded (or would trade) against resting side s down/up to price p; st = stamp of the real order hit (0 = none, a crossing order)
void vtrade(int s,int p,uint64_t st,int z,uint64_t t,bool fill){
  int a,b; if(s==0){a=p;b=vmax;}else{a=vmin;b=p;} if(a<0)a=0; if(b>=NP)b=NP-1;
  for(int q=a;q<=b;q++){auto&L=vb[s][q]; if(L.empty())continue; size_t w=0;
    for(size_t k=0;k<L.size();k++){Virt&v=V[L[k]]; if(!v.dead&&t>v.expire)v.dead=true; if(v.dead)continue;
      if(fill&&!v.touch)v.touch=t; if(fill&&q!=p&&!v.thru)v.thru=t;
      if(q!=p)vgive(v,z,t); else if(!fill){if(v.ahead<=0)vgive(v,z,t);} else if(st>v.st){ if(v.ahead>0)fifo_bad+=z; else fifo_ok+=z; vgive(v,z,t);} else {fifo_ok+=z;v.ahead=max(0l,v.ahead-z);}
      if(!v.dead)L[w++]=L[k];}
    L.resize(w);}}
void place(int kind,int off,int m,int s,int p,uint64_t t,uint64_t life,float mid){ if(p<1||p>=NP-1)return; Virt v; v.kind=kind;v.off=off;v.minute=m;v.s=s;v.px=p;v.st=stampc++;v.t0=t;v.expire=t+life;v.mid=mid;
  v.ahead=v.ahead0=lvl[s][p];v.got=0;v.touch=v.thru=0;fill(v.tf,v.tf+NS,0);v.dead=false;V.push_back(v);vb[s][p].push_back(V.size()-1); if(s==0)vmax=max(vmax,p);else vmin=min(vmin,p);}
int main(int c,char**a){
  FILE*f=fopen(a[1],"rb"); uint64_t T0=strtoull(a[2],0,10); double hrs=atof(a[3]); string out=a[4]; uint64_t TE=T0+(uint64_t)(hrs*3600)*S;
  int nmin=(int)(hrs*60); FILE*fg=fopen((out+".grid").c_str(),"wb"); fs=fopen((out+".stops").c_str(),"wb"); FILE*fd=fopen((out+".open").c_str(),"wb");
  vector<int> mo(nmin+1,0),hi(nmin+1,0),lo(nmin+1,NP); vector<long> vol(nmin+1,0); ob.reserve(1<<21);
  uint64_t gn=0, step=S/4; long ngrid=(long)(hrs*3600*4); const uint64_t DL[4]={0,5000000ull,50000000ull,250000000ull}; vector<Pend> P; int lastT=0; long nT=0,nTb=0,nTc=0,nIn=0,nE=0,nE1=0,nPurge=0; uint64_t lastEv=0; bool done=true,okEv=false;
  static Rec buf[1<<16]; size_t n; uint64_t curB=0,curA=0; (void)curB;(void)curA; int preB=-1,preA=NP; uint64_t evts=0;
  auto stopfill=[&](const Pend&p){Stop&x=ST[p.stop]; float r[8+2*NS]; r[0]=x.kind;r[1]=x.minute;r[2]=x.s;r[3]=x.px;r[4]=(x.trig-T0)/1e9;r[5]=(x.t0-T0)/1e9;r[6]=p.di;r[7]=0;
     for(int i=0;i<NS;i++){double w=walk(x.s,SZ[i]);r[8+i]=x.s==0?w-x.px:x.px-w;r[8+NS+i]=0;} fwrite(r,4,8+NS,fs);};
  while((n=fread(buf,32,1<<16,f))>0)for(size_t i=0;i<n;i++){Rec&r=buf[i];
    if(done){ // book complete: sample everything due before this event
      while((long)gn<ngrid&&T0+gn*step+0<r.ts){uint64_t t=T0+gn*step; float g[4+2*NS]; bool k=ok(); g[0]=k?best[0]:NAN;g[1]=k?best[1]:NAN;g[2]=lastT;g[3]=k?lvl[0][best[0]]+lvl[1][best[1]]:NAN; double mid=(best[0]+best[1])/2.0;
        for(int j=0;j<NS;j++){g[4+j]=k?walk(0,SZ[j])-mid:NAN;g[4+NS+j]=k?mid-walk(1,SZ[j]):NAN;} fwrite(g,4,4+2*NS,fg);
        if(gn%240==1&&k){int m=gn/240; for(int o:{0,1,2,4,8,20}){place(0,o,m,0,best[0]-o,t,900*S,mid);place(0,o,m,1,best[1]+o,t,900*S,mid);}
          for(int o:{80,160}){place(1,o,m,0,best[0]-o,t,(uint64_t)30*3600*S,mid);place(1,o,m,1,best[1]+o,t,(uint64_t)30*3600*S,mid);}
          for(int d:{32,80,160}){ST.push_back({d,m,0,(int)ceil(mid)+d,t,0});sb.emplace(ST.back().px,ST.size()-1);ST.push_back({d,m,1,(int)floor(mid)-d,t,0});ss.emplace(ST.back().px,ST.size()-1);}
          if(m>=30){int H=0,L=NP;for(int q=m-30;q<=m;q++){H=max(H,hi[q]);L=min(L,lo[q]);} if(H+1-mid>=32){ST.push_back({1,m,0,H+1,t,0});sb.emplace(H+1,ST.size()-1);} if(mid-(L-1)>=32){ST.push_back({1,m,1,L-1,t,0});ss.emplace(L-1,ST.size()-1);}}
        } gn++;}
      if(!P.empty()){size_t w=0;for(size_t k=0;k<P.size();k++){if(P[k].due<r.ts&&ok())stopfill(P[k]);else P[w++]=P[k];}P.resize(w);}
      preB=best[0];preA=best[1];evts=r.ts; okEv=ok(); }
    done=r.fl&128; int s=r.side=='B'?0:1; bool live=r.ts>=T0&&r.ts<TE;
    if(r.act=='R'){ob.clear();for(int x=0;x<2;x++)fill(lvl[x],lvl[x]+NP,0);best[0]=-1;best[1]=NP;}
    else if(r.act=='A'||r.act=='M'){ if(r.px<=0||r.px>=NP||r.sz<0)continue; auto it=ob.find(r.oid); bool cross=true;
      if(it!=ob.end()){Ord&o=it->second; if(o.s==s&&o.px==r.px&&r.sz<=o.sz&&(o.fl==0||r.sz==o.sz-o.fl)){int d=o.sz-r.sz; if(d){rem(s,o.px,d);if(d>o.fl)vahead(s,o.px,o.st,d-o.fl);o.sz=r.sz;} o.fl=0; cross=false;}
        else if(o.s==s&&o.px==r.px&&o.fl){vahead(s,o.px,o.st,o.sz-min(o.sz,o.fl));rem(s,o.px,o.sz);o={r.px,r.sz,stampc++,(int8_t)s,0};add(s,r.px,r.sz);cross=false;} // iceberg refill: back of the queue
        else{rem(o.s,o.px,o.sz);vahead(o.s,o.px,o.st,o.sz-min(o.sz,o.fl));o={r.px,r.sz,stampc++,(int8_t)s,0};add(s,r.px,r.sz);}}
      else{ob[r.oid]={r.px,r.sz,stampc++,(int8_t)s,0};add(s,r.px,r.sz);}
      if(cross&&live&&okEv)vtrade(1-s,r.px,0,r.sz,r.ts,false); }
    else if(r.act=='C'){auto it=ob.find(r.oid); if(it!=ob.end()){Ord o=it->second;int d=min(o.sz,r.sz);rem(o.s,o.px,d);if(d>o.fl)vahead(o.s,o.px,o.st,d-o.fl);it->second.fl=max(0,o.fl-d); if(d>=o.sz)ob.erase(it);else it->second.sz-=d;}}
    else if(r.act=='F'&&live){auto it=ob.find(r.oid); vtrade(s,r.px,it==ob.end()?0:it->second.st,r.sz,r.ts,true);if(it!=ob.end())it->second.fl+=r.sz;}
    else if(r.act=='T'&&live&&r.px>0){
      if(!okEv&&r.ts!=lastEv){ // trades print while our book is crossed: an order whose cancel never reached the file is stuck in it. Take it out.
        for(auto it=ob.begin();it!=ob.end();){Ord&o=it->second; if((o.s==0&&o.px>r.px)||(o.s==1&&o.px<r.px)){rem(o.s,o.px,o.sz);vahead(o.s,o.px,o.st,o.sz-min(o.sz,o.fl)); nPurge++; if(getenv("SHOW"))fprintf(stderr,"purge %.0f s oid %lu side %d sz %d fl %d\n",(r.ts-T0)/1e9,(unsigned long)it->first,o.s,o.sz,o.fl); it=ob.erase(it);}else ++it;}}int m=(r.ts-T0)/(60*S); if(!mo[m])mo[m]=r.px; hi[m]=max(hi[m],r.px);lo[m]=min(lo[m],r.px);vol[m]+=r.sz;lastT=r.px; nT++; if(r.px==preB||r.px==preA)nTb++; if(r.px==best[0]||r.px==best[1])nTc++; else if(r.px>best[0]&&r.px<best[1])nIn++; if(r.ts!=lastEv){nE++;if(r.px==preB||r.px==preA)nE1++;lastEv=r.ts;}
      while(!sb.empty()&&sb.begin()->first<=r.px){int k=sb.begin()->second;ST[k].trig=r.ts;for(int d=0;d<4;d++)P.push_back({r.ts+DL[d],d,k});sb.erase(sb.begin());}
      while(!ss.empty()&&prev(ss.end())->first>=r.px){auto q=prev(ss.end());int k=q->second;ST[k].trig=r.ts;for(int d=0;d<4;d++)P.push_back({r.ts+DL[d],d,k});ss.erase(q);} }
  }
  FILE*fv=fopen((out+".limits").c_str(),"wb"); for(auto&v:V){float r[10+NS]; r[0]=v.kind;r[1]=v.off;r[2]=v.minute;r[3]=v.s;r[4]=v.px;r[5]=v.mid;r[6]=(v.t0-T0)/1e9;r[7]=v.ahead0;
    r[8]=v.touch?(v.touch-v.t0)/1e9:-1;r[9]=v.thru?(v.thru-v.t0)/1e9:-1;for(int j=0;j<NS;j++)r[10+j]=v.tf[j]?(v.tf[j]-v.t0)/1e9:-1;fwrite(r,4,10+NS,fv);}
  for(int m=0;m<nmin;m++){float r[4]={(float)mo[m],(float)hi[m],(float)(lo[m]==NP?0:lo[m]),(float)vol[m]};fwrite(r,4,4,fd);}
  printf("trades %ld, at the rebuilt best price before the event %.4f, at that row %.4f, inside the spread %.4f; first trade of an event at the best %.4f; fifo ok %.4f; stuck orders removed %ld; grid %ld; limits %zu; stops %zu (untriggered %zu)\n",nT,nTb/(double)max(1l,nT),nTc/(double)max(1l,nT),nIn/(double)max(1l,nT),nE1/(double)max(1l,nE),fifo_ok/(double)max(1l,fifo_ok+fifo_bad),nPurge,(long)gn,V.size(),ST.size(),sb.size()+ss.size());
  (void)evts; fclose(fv);fclose(fd);fclose(fg);fclose(fs);
}
