// mid price changes only, at the end of each event: ./mid in.bin out ; writes int64 ts, int32 bid, int32 ask
#include <cstdio>
#include <cstdint>
#include <map>
#include <unordered_map>
using namespace std;typedef uint64_t U;struct R{U ts,id;int32_t px,sz;uint8_t a,s,f,z[5];};struct O{int px,sz;bool b;};struct W{int64_t t;int32_t b,a;};
map<int,long>B[2];unordered_map<U,O>M;void ch(bool b,int p,long d){long&q=B[b][p];q+=d;if(q<=0)B[b].erase(p);}
int main(int c,char**v){FILE*f=fopen(v[1],"rb"),*g=fopen(v[2],"wb");static R b[1<<16];size_t n;W w{0,0,0};long k=0;
 while((n=fread(b,sizeof(R),1<<16,f)))for(size_t i=0;i<n;i++){R&r=b[i];bool s=r.s=='B';
  if(r.a=='R'){B[0].clear();B[1].clear();M.clear();}
  else if((r.a=='A'||r.a=='M')&&r.px>0){auto x=M.find(r.id);if(x!=M.end())ch(x->second.b,x->second.px,-x->second.sz);M[r.id]={r.px,r.sz,s};ch(s,r.px,r.sz);}
  else if(r.a=='C'){auto x=M.find(r.id);if(x!=M.end()){int d=min(r.sz,x->second.sz);ch(x->second.b,x->second.px,-d);if((x->second.sz-=d)<=0)M.erase(x);}}
  if((r.f&128)&&B[0].size()&&B[1].size()){int bb=B[1].rbegin()->first,a=B[0].begin()->first;if(bb<a&&(bb!=w.b||a!=w.a)){w={(int64_t)r.ts,bb,a};fwrite(&w,16,1,g);k++;}}}
 printf("changes %ld\n",k);fclose(g);}
