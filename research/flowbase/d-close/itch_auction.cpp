// Streams a decompressed ITCH 5.0 day from stdin, keeps only the auctions and a per-second view of a few names.
//   curl -s URL | gunzip -c | ./itch_auction OUTPREFIX SYM1 SYM2 ...
// OUT.noii.csv : every I message          t_ns,stock,paired,imb,dir,far,near,ref,cross
// OUT.cross.csv: every Q message          t_ns,stock,shares,price,cross
// OUT.sec.csv  : names given, each second 09:00-16:05: state at the END of that second
//                sec,stock,bid,ask,bidsz,asksz,last,buyvol,sellvol,hidden   (buyvol = aggressive buys; hidden = type P)
// OUT.vol.csv  : names given: visible+hidden volume of the day up to 16:05 without crosses
// Stops at 16:06 ET, so the tail is never downloaded.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <string>
#include <vector>
#include <map>
#include <unordered_map>
using namespace std;
typedef const unsigned char* P;
static inline uint64_t be(P p,int n){uint64_t v=0;while(n--)v=v<<8|*p++;return v;}
struct Ord{uint32_t px,sh;int8_t sym;bool buy;};
struct Sym{string n;map<uint32_t,int64_t> b,a;uint32_t last=0;uint64_t bv=0,sv=0,hid=0,tot=0;};
int main(int c,char**v){
  string pre=v[1];vector<Sym> S(c-2);unordered_map<string,int> ix;
  for(int i=2;i<c;i++){S[i-2].n=v[i];ix[v[i]]=i-2;}
  FILE*fi=fopen((pre+".noii.csv").c_str(),"w"),*fq=fopen((pre+".cross.csv").c_str(),"w"),*fs=fopen((pre+".sec.csv").c_str(),"w");
  fputs("t,stock,paired,imb,dir,far,near,ref,cross\n",fi);fputs("t,stock,shares,price,cross\n",fq);
  fputs("sec,stock,bid,ask,bidsz,asksz,last,buyvol,sellvol,hidden\n",fs);
  vector<int8_t> loc(65536,-1);unordered_map<uint64_t,Ord> O;O.reserve(1<<22);
  const int64_t FROM=9*3600,TO=16*3600+300;int64_t cur=FROM;uint64_t nm=0;
  setvbuf(stdin,0,_IOFBF,1<<22);unsigned char m[65536],h[2];bool done=false;
  auto nm8=[](P p){string s((const char*)p,8);while(!s.empty()&&s.back()==' ')s.pop_back();return s;};
  auto lvl=[&](const Ord&o,int64_t d){auto&M=o.buy?S[o.sym].b:S[o.sym].a;auto it=M.emplace(o.px,0).first;it->second+=d;if(it->second<=0)M.erase(it);};
  auto cut=[&](uint64_t id,uint32_t q){auto it=O.find(id);if(it==O.end())return;Ord&o=it->second;if(q>o.sh)q=o.sh;lvl(o,-(int64_t)q);o.sh-=q;if(!o.sh)O.erase(it);};
  auto dump=[&](int64_t s){for(auto&y:S){if(y.b.empty()&&y.a.empty()&&!y.last)continue;
      uint32_t bp=0,ap=0;int64_t bz=0,az=0;if(!y.b.empty()){bp=y.b.rbegin()->first;bz=y.b.rbegin()->second;}if(!y.a.empty()){ap=y.a.begin()->first;az=y.a.begin()->second;}
      fprintf(fs,"%ld,%s,%u,%u,%ld,%ld,%u,%lu,%lu,%lu\n",(long)s,y.n.c_str(),bp,ap,(long)bz,(long)az,y.last,(unsigned long)y.bv,(unsigned long)y.sv,(unsigned long)y.hid);}
      for(auto&y:S)y.bv=y.sv=y.hid=0;};
  while(fread(h,1,2,stdin)==2){
    int L=h[0]<<8|h[1];if((int)fread(m,1,L,stdin)!=L){fprintf(stderr,"TRUNCATED message\n");break;}
    if(L<11)continue;nm++;char T=m[0];int l=be(m+1,2);uint64_t t=be(m+5,6);int64_t s=t/1000000000ULL;
    if(s>=cur&&T!='R'){if(s>TO+59){while(cur<=TO)dump(cur++);done=true;break;}while(cur<s&&cur<=TO)dump(cur++);}
    int y=loc[l];
    switch(T){
     case 'R':{auto n=nm8(m+11);auto it=ix.find(n);if(it!=ix.end())loc[l]=it->second;break;}
     case 'I':fprintf(fi,"%lu,%s,%lu,%lu,%c,%lu,%lu,%lu,%c\n",(unsigned long)t,nm8(m+28).c_str(),(unsigned long)be(m+11,8),(unsigned long)be(m+19,8),m[27],(unsigned long)be(m+36,4),(unsigned long)be(m+40,4),(unsigned long)be(m+44,4),m[48]);break;
     case 'Q':fprintf(fq,"%lu,%s,%lu,%lu,%c\n",(unsigned long)t,nm8(m+19).c_str(),(unsigned long)be(m+11,8),(unsigned long)be(m+27,4),m[39]);break;
     case 'A':case 'F':if(y>=0){Ord o{(uint32_t)be(m+32,4),(uint32_t)be(m+20,4),(int8_t)y,m[19]=='B'};O[be(m+11,8)]=o;lvl(o,o.sh);}break;
     case 'E':case 'C':if(y>=0){auto id=be(m+11,8);uint32_t q=be(m+19,4);auto it=O.find(id);if(it!=O.end()){
         uint32_t px=T=='C'?be(m+32,4):it->second.px;bool pr=T=='E'||m[31]=='Y';if(pr){S[y].last=px;S[y].tot+=q;(it->second.buy?S[y].sv:S[y].bv)+=q;}}cut(id,q);}break;
     case 'X':if(y>=0)cut(be(m+11,8),be(m+19,4));break;
     case 'D':if(y>=0)cut(be(m+11,8),0xffffffffu);break;
     case 'U':if(y>=0){auto id=be(m+11,8);auto it=O.find(id);if(it!=O.end()){Ord o=it->second;cut(id,0xffffffffu);o.px=be(m+31,4);o.sh=be(m+27,4);O[be(m+19,8)]=o;lvl(o,o.sh);}}break;
     case 'P':if(y>=0){uint32_t q=be(m+20,4);S[y].last=be(m+32,4);S[y].hid+=q;S[y].tot+=q;}break;
    }}
  if(!done)while(cur<=TO)dump(cur++);
  FILE*fv=fopen((pre+".vol.csv").c_str(),"w");fputs("stock,shares\n",fv);for(auto&y:S)fprintf(fv,"%s,%lu\n",y.n.c_str(),(unsigned long)y.tot);
  fclose(fv);fclose(fi);fclose(fq);fclose(fs);fprintf(stderr,"%s msgs=%lu %s\n",pre.c_str(),(unsigned long)nm,done?"OK reached 16:06":"END OF FILE");
}
