// Own order book, written without copying the lanes' code. ./book in.bin start_ns hours outprefix
// grid: every second bid, ask, mid cost to buy and sell 1/5/10. stops: one per side per minute 8/20/40 pts away and past the 30-min extreme.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <map>
#include <unordered_map>
#include <vector>
#include <cmath>
#include <string>
using namespace std; typedef uint64_t U; struct R{U ts,id;int32_t px,sz;uint8_t a,s,f,z[5];};
struct O{int px,sz;bool buy;}; map<int,long> B[2]; unordered_map<U,O> M; // B[1] bids, B[0] asks
void ch(bool b,int p,long d){auto&m=B[b];long&q=m[p];q+=d;if(q<=0)m.erase(p);}
bool ok(){return B[0].size()&&B[1].size()&&B[1].rbegin()->first<B[0].begin()->first;}
double buy(int n){double c=0;int l=n;for(auto&k:B[0]){long q=min<long>(l,k.second);c+=q*k.first;l-=q;if(!l)break;}return l?NAN:c/n;}
double sell(int n){double c=0;int l=n;for(auto k=B[1].rbegin();k!=B[1].rend();++k){long q=min<long>(l,k->second);c+=q*k->first;l-=q;if(!l)break;}return l?NAN:c/n;}
struct S{int kind,min;bool buy;int px;U trig;}; 
int main(int c,char**v){FILE*f=fopen(v[1],"rb");U T0=strtoull(v[2],0,10);long N=atof(v[3])*3600;string o=v[4];FILE*g=fopen((o+".grid").c_str(),"wb"),*h=fopen((o+".stops").c_str(),"wb");
 vector<S> st;multimap<int,int> up,dn;vector<pair<U,int>> due;vector<int> hi(N/60+2,0),lo(N/60+2,1<<30);long sec=0,bad=0,tr=0,at=0,purge=0;bool end=true,first=true;int pb=0,pa=1<<30;static R b[1<<16];size_t n;const int Z[3]={1,5,10};
 auto out=[&](U lim){size_t w=0;for(auto&d:due){if(d.first<lim&&ok()){S&s=st[d.second];float x[9]={(float)s.kind,(float)s.min,(float)s.buy,(float)s.px,(float)((s.trig-T0)/1e9),(float)((d.first-s.trig)/1e6)};for(int i=0;i<3;i++)x[6+i]=s.buy?buy(Z[i])-s.px:s.px-sell(Z[i]);fwrite(x,4,9,h);}else due[w++]=d;}due.resize(w);};
 while((n=fread(b,sizeof(R),1<<16,f)))for(size_t i=0;i<n;i++){R&r=b[i];if(end){
   while(sec<N&&T0+sec*1000000000ull<r.ts){float x[8];bool k=ok();double m=k?(B[0].begin()->first+B[1].rbegin()->first)/2.:NAN;x[0]=k?B[1].rbegin()->first:NAN;x[1]=k?B[0].begin()->first:NAN;for(int j=0;j<3;j++){x[2+j]=k?buy(Z[j])-m:NAN;x[5+j]=k?m-sell(Z[j]):NAN;}fwrite(x,4,8,g);bad+=!k;
     if(sec%60==0&&k){int q=sec/60;auto A=[&](int kd,bool bu,int p){st.push_back({kd,q,bu,p,0});(bu?up:dn).emplace(p,st.size()-1);};for(int d:{32,80,160}){A(d,1,ceil(m)+d);A(d,0,floor(m)-d);}
       if(q>=30){int H=0,L=1<<30;for(int y=q-30;y<q;y++){H=max(H,hi[y]);L=min(L,lo[y]);}if(H+1-m>=32)A(1,1,H+1);if(m-L+1>=32)A(1,0,L-1);}}
     sec++;}
   out(r.ts);if(ok()){pb=B[1].rbegin()->first;pa=B[0].begin()->first;}else{pb=0;pa=1<<30;}first=true;}
  end=r.f&128;bool bu=r.s=='B';
  if(r.a=='R'){B[0].clear();B[1].clear();M.clear();}
  else if(r.a=='A'||r.a=='M'){if(r.px<=0)continue;auto k=M.find(r.id);if(k!=M.end())ch(k->second.buy,k->second.px,-k->second.sz);M[r.id]={r.px,r.sz,bu};ch(bu,r.px,r.sz);}
  else if(r.a=='C'){auto k=M.find(r.id);if(k!=M.end()){int d=min(r.sz,k->second.sz);ch(k->second.buy,k->second.px,-d);if((k->second.sz-=d)<=0)M.erase(k);}}
  else if(r.a=='T'&&r.px>0&&r.ts>=T0&&sec<=N){if(first&&(r.s=='A'||r.s=='B')&&pb){tr++;at+=r.px==pb||r.px==pa;}first=false;
   if(!pb&&!ok()){for(auto k=M.begin();k!=M.end();){O&q=k->second;if(q.buy?q.px>r.px:q.px<r.px){ch(q.buy,q.px,-q.sz);k=M.erase(k);purge++;}else ++k;}}
   size_t q=(r.ts-T0)/60000000000ull;if(q<hi.size()){hi[q]=max(hi[q],r.px);lo[q]=min(lo[q],r.px);}
   auto T=[&](int j){st[j].trig=r.ts;due.push_back({r.ts,j});due.push_back({r.ts+5000000,j});due.push_back({r.ts+250000000,j});};
   while(up.size()&&up.begin()->first<=r.px){T(up.begin()->second);up.erase(up.begin());}while(dn.size()&&prev(dn.end())->first>=r.px){auto k=prev(dn.end());T(k->second);dn.erase(k);}}
 }
 printf("seconds %ld without a book %ld; first trade of an event at my best price %.4f of %ld; stuck orders removed %ld; stops %zu\n",sec,bad,at/(double)tr,tr,purge,st.size());fclose(g);fclose(h);}
