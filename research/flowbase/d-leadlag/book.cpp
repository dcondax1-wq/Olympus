// Order-by-order book rebuild (one contract). F rows do not touch the book: a C or M of the same order always follows.
// Emits the best bid / ask after the last record of an exchange event, only when it changed, and every trade print.
#include <cstdint>
#include <cstring>
#include <unordered_map>
#include <vector>
struct Ord{int32_t px;uint32_t sz;char side;};
struct Book{
  std::unordered_map<uint64_t,Ord> o; std::vector<int64_t> q[2]; int32_t bb=-1,ba=1<<30; static const int N=400000;
  int64_t lb=-9,la=-9,lbs=-1,las=-1; uint64_t mono=0,nonmono=0,crossed=0,unk=0,rows=0,ev=0,at=0,tr=0;
  std::vector<int64_t> Q; std::vector<int64_t> T;   // Q: ts_event ts_recv bid ask bidsz asksz ; T: ts_event ts_recv px size side(+1/-1/0) bid ask before
  Book(){o.reserve(1<<21);q[0].assign(N,0);q[1].assign(N,0);}
  void add(char s,int32_t p,uint32_t z){int k=s=='A'; if(p<0||p>=N)return; q[k][p]+=z; if(k){if(p<ba)ba=p;}else if(p>bb)bb=p;}
  void sub(char s,int32_t p,uint32_t z){int k=s=='A'; if(p<0||p>=N)return; q[k][p]-=z;
    if(q[k][p]<=0){ q[k][p]=0; if(k&&p==ba){while(ba<N&&q[1][ba]<=0)ba++; if(ba>=N)ba=1<<30;} if(!k&&p==bb){while(bb>=0&&q[0][bb]<=0)bb--;}}}
};
extern "C"{
Book* bk_new(){return new Book();} void bk_free(Book*b){delete b;}
void bk_feed(Book*b,int64_t n,const uint64_t*te,const uint64_t*tr,const uint8_t*act,const uint8_t*side,const int64_t*px,const uint32_t*sz,const uint64_t*id,const uint8_t*fl){
  for(int64_t i=0;i<n;i++){ b->rows++; uint64_t t=te[i]; if(t<b->mono)b->nonmono++; else b->mono=t; t=b->mono; char a=act[i],s=side[i];
    int32_t p=(px[i]==INT64_MAX)?-1:(int32_t)(px[i]/250000000LL);
    if(a=='R'){b->o.clear();std::fill(b->q[0].begin(),b->q[0].end(),0);std::fill(b->q[1].begin(),b->q[1].end(),0);b->bb=-1;b->ba=1<<30;}
    else if(a=='A'||a=='M'){auto it=b->o.find(id[i]); if(it!=b->o.end()){b->sub(it->second.side,it->second.px,it->second.sz);it->second={p,sz[i],s};}
      else{ if(a=='M')b->unk++; b->o[id[i]]={p,sz[i],s};} b->add(s,p,sz[i]);}
    else if(a=='C'){auto it=b->o.find(id[i]); if(it==b->o.end())b->unk++; else{uint32_t z=sz[i]<it->second.sz?sz[i]:it->second.sz; b->sub(it->second.side,it->second.px,z); it->second.sz-=z; if(!it->second.sz)b->o.erase(it);}}
    else if(a=='T'){ b->tr++; int d=s=='B'?1:s=='A'?-1:0; if(p==b->lb||p==b->la)b->at++; int64_t r[7]={(int64_t)t,(int64_t)tr[i],p,sz[i],d,b->lb,b->la}; b->T.insert(b->T.end(),r,r+7);}
    if(fl[i]&128){ b->ev++; if(b->bb>=0&&b->ba<(1<<30)){ if(b->bb>=b->ba)b->crossed++; else{ int64_t x=b->q[0][b->bb],y=b->q[1][b->ba];
        if(b->bb!=b->lb||b->ba!=b->la||x!=b->lbs||y!=b->las){b->lb=b->bb;b->la=b->ba;b->lbs=x;b->las=y; int64_t r[6]={(int64_t)t,(int64_t)tr[i],b->bb,b->ba,x,y}; b->Q.insert(b->Q.end(),r,r+6);} } } }
  }}
int64_t bk_nq(Book*b){return b->Q.size()/6;} int64_t bk_nt(Book*b){return b->T.size()/7;}
void bk_get(Book*b,int64_t*q,int64_t*t){memcpy(q,b->Q.data(),b->Q.size()*8);memcpy(t,b->T.data(),b->T.size()*8);}
void bk_stat(Book*b,uint64_t*s){uint64_t v[8]={b->rows,b->nonmono,b->crossed,b->unk,b->ev,b->tr,b->at,(uint64_t)b->o.size()};memcpy(s,v,64);}

// Hayashi-Yoshida covariance sum of increments (x at tx, y at ty) with y shifted: pairs whose intervals overlap after y's times get -lag.
// lag > 0 = x now against y later (x leads). Split into nb blocks by x interval end. ends must be sorted.
void hy(const int64_t*tx,const double*x,int64_t nx,const int64_t*ty,const double*y,int64_t ny,const int64_t*lags,int nl,const int32_t*blk,int nb,double*out){
  #pragma omp parallel for schedule(dynamic)
  for(int l=0;l<nl;l++){ int64_t L=lags[l],j=1; double*o=out+(int64_t)l*nb;
    for(int64_t i=1;i<nx;i++){ if(blk[i]<0||blk[i]!=blk[i-1])continue; int64_t a=tx[i-1]+L,c=tx[i]+L; while(j<ny&&ty[j]<=a)j++;
      if(j>=ny)break; int64_t k=j; double dy=0; while(k<ny&&ty[k-1]<c){dy+=y[k]-y[k-1];k++;} o[blk[i]]+=(x[i]-x[i-1])*dy; } } }
}
