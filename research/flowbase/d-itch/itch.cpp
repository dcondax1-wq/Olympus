// ITCH 5.0 stream -> per-second order flow and book tables for a few symbols.
// usage: gunzip -c day.gz | itch OUTDIR   (big-endian, 2-byte length + message)
// Writes OUTDIR/sec.bin (struct Row per symbol per second, 09:00:00-16:05:00 ET), mid100.bin (float mid per
// symbol per 100 ms, same span), noii.csv (I messages), cross.csv (Q), meta.json.
// A row for second s holds what happened in [s, s+1) and the book as it stood just before s+1. No look-ahead.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <string>
#include <vector>
#include <unordered_map>
#include <algorithm>
using namespace std;
typedef uint64_t u64; typedef uint32_t u32;
static const char* SYM[]={"QQQ","NVDA","AAPL","MSFT","AVGO","AMZN","GOOGL","GOOG","TSLA","META","PLTR","NFLX","AMD","COST","CSCO","MU"};
const int NS=16; const u64 SEC=1000000000ull; const int T0=9*3600, T1=16*3600+300, NT=T1-T0; const int PMAX=500000;
static inline u32 b2(const uint8_t*p){return p[0]<<8|p[1];}
static inline u32 b4(const uint8_t*p){return (u32)p[0]<<24|p[1]<<16|p[2]<<8|p[3];}
static inline u64 b6(const uint8_t*p){return (u64)b2(p)<<32|b4(p+2);}
static inline u64 b8(const uint8_t*p){return (u64)b4(p)<<32|b4(p+4);}
#pragma pack(push,1)
struct Row{ float bid,ask,bsz,asz,bd5,ad5; // best prices, best sizes, shares in the 5 best cents each side
  float ofi;        // Cont-Kukanov-Stoikov best-level order flow imbalance, shares
  float ofi10;      // net limit shares added minus cancelled within 10 bps of mid (bid side minus ask side), trades excluded
  float buy,sell;   // visible executions, shares, by aggressor side
  float hbuy,hsell; // hidden (P) executions signed by the mid
  float nbuy,nsell; // aggressor events (one per timestamp and side)
  float swbuy,swsell; // shares of aggressor events that traded at 2+ prices
  float nadd,ncxl;  // messages
  float twimb;      // time-weighted best-size imbalance (b-a)/(b+a) over the second
};
#pragma pack(pop)
struct Ord{u32 px,sh; uint8_t side;};
struct Book{
  vector<u32> q[2]; int bb=0, ba=PMAX; unordered_map<u64,Ord> o; Row r; 
  int emitted=0, em100=0; u64 lastImbT=0; double imbAcc=0; u64 agT=0; int agS=-1; float agSh=0; u32 agP0=0; bool agMulti=false;
  bool state=false; string st="?";
  Book(){q[0].assign(PMAX+1,0);q[1].assign(PMAX+1,0);o.reserve(1<<20);memset(&r,0,sizeof r);}
  void addq(int s,u32 p,u32 n){ if(p>=(u32)PMAX||p==0)return; q[s][p]+=n; if(s==0){if((int)p>bb)bb=p;}else if((int)p<ba)ba=p; }
  void subq(int s,u32 p,u32 n){ if(p>=(u32)PMAX||p==0)return; q[s][p]= q[s][p]>n?q[s][p]-n:0;
    if(s==0){while(bb>0&&!q[0][bb])bb--;}else{while(ba<PMAX&&!q[1][ba])ba++;} }
  double mid()const{return (bb>0&&ba<PMAX)?(bb+ba)/200.0:NAN;}
  double imb()const{ if(bb<=0||ba>=PMAX)return 0; double b=q[0][bb],a=q[1][ba]; return (b-a)/(b+a);}
};
static Book* B[NS]; static int8_t loc[65536]; static FILE*fs,*fm;
static vector<Row> rows; static vector<float> m100;
static void flushAg(Book&b){ if(b.agS<0)return; if(b.agS==0){b.r.nbuy++; if(b.agMulti)b.r.swbuy+=b.agSh;}else{b.r.nsell++; if(b.agMulti)b.r.swsell+=b.agSh;} b.agS=-1; }
static void advance(int k,u64 t){ // close every 100 ms / 1 s slot that ended at or before t
  Book&b=*B[k];
  while(b.em100<NT*10 && (u64)T0*SEC+(u64)(b.em100+1)*(SEC/10)<=t){ m100[(size_t)b.em100*NS+k]=b.mid(); b.em100++; }
  while(b.emitted<NT){ u64 end=(u64)(T0+b.emitted+1)*SEC; if(end>t)break; u64 beg=end-SEC;
    if(b.agT<end) flushAg(b);
    u64 from=max(b.lastImbT,beg); b.imbAcc+=b.imb()*(double)(end-from); b.lastImbT=end; b.r.twimb=b.imbAcc/1e9; b.imbAcc=0;
    Row&r=b.r; bool ok=b.bb>0&&b.ba<PMAX; r.bid=ok?b.bb/100.0:NAN; r.ask=ok?b.ba/100.0:NAN; r.bsz=ok?b.q[0][b.bb]:0; r.asz=ok?b.q[1][b.ba]:0; r.bd5=r.ad5=0;
    if(ok)for(int i=0;i<5;i++){ if(b.bb-i>0)r.bd5+=b.q[0][b.bb-i]; if(b.ba+i<PMAX)r.ad5+=b.q[1][b.ba+i]; }
    rows[(size_t)b.emitted*NS+k]=r; memset(&r,0,sizeof r); b.emitted++; }
  if(t>=(u64)T0*SEC){ u64 from=max(b.lastImbT,(u64)T0*SEC); if(t>from)b.imbAcc+=b.imb()*(double)(t-from); b.lastImbT=t; }
}
static void trade(Book&b,u64 t,int agg,u32 sh,u32 px){ // agg 0 buy, 1 sell
  if(t<(u64)T0*SEC)return;
  if(b.agS>=0&&(b.agT!=t||b.agS!=agg))flushAg(b);
  if(b.agS<0){b.agS=agg;b.agT=t;b.agSh=0;b.agP0=px;b.agMulti=false;}
  b.agSh+=sh; if(px!=b.agP0)b.agMulti=true; if(agg==0)b.r.buy+=sh;else b.r.sell+=sh; }
int main(int c,char**v){
  if(c<2)return 2; string d=v[1]; memset(loc,-1,sizeof loc);
  for(int i=0;i<NS;i++)B[i]=new Book(); rows.resize((size_t)NT*NS); memset(rows.data(),0,rows.size()*sizeof(Row)); m100.assign((size_t)NT*10*NS,NAN);
  FILE*fi=fopen((d+"/noii.csv").c_str(),"w"),*fq=fopen((d+"/cross.csv").c_str(),"w"),*fh=fopen((d+"/halts.csv").c_str(),"w");
  fprintf(fi,"ns,sym,paired,imb,dir,far,near,ref,type,var\n"); fprintf(fq,"ns,sym,shares,price,type\n"); fprintf(fh,"ns,sym,state\n");
  static char ibuf[1<<22]; setvbuf(stdin,ibuf,_IOFBF,sizeof ibuf);
  uint8_t m[65536]; u64 n=0,bytes=0,miss=0,crossed=0,kept=0; u64 lastT=0; bool endmsg=false; string locked;
  while(true){ int h=getchar_unlocked(); if(h==EOF)break; int l=getchar_unlocked(); if(l==EOF)break; int L=h<<8|l; if(!L)continue;
    if(fread_unlocked(m,1,L,stdin)!=(size_t)L)break; n++; bytes+=L+2; char ty=m[0];
    if(ty=='S'){ lastT=b6(m+5); if(m[11]=='C')endmsg=true; continue; }
    if(ty=='R'){ char s[9]={0}; memcpy(s,m+11,8); for(int i=7;i>=0&&s[i]==' ';i--)s[i]=0; for(int i=0;i<NS;i++)if(!strcmp(s,SYM[i]))loc[b2(m+1)]=i; continue; }
    int k=loc[b2(m+1)]; if(k<0)continue; Book&b=*B[k]; u64 t=b6(m+5); lastT=t; kept++; advance(k,t);
    if(ty=='I'){ fprintf(fi,"%llu,%s,%llu,%llu,%c,%.4f,%.4f,%.4f,%c,%c\n",(unsigned long long)t,SYM[k],(unsigned long long)b8(m+11),(unsigned long long)b8(m+19),m[27],b4(m+36)/1e4,b4(m+40)/1e4,b4(m+44)/1e4,m[48],m[49]); continue; }
    if(ty=='Q'){ fprintf(fq,"%llu,%s,%llu,%.4f,%c\n",(unsigned long long)t,SYM[k],(unsigned long long)b8(m+11),b4(m+27)/1e4,m[39]); continue; }
    if(ty=='H'){ fprintf(fh,"%llu,%s,%c\n",(unsigned long long)t,SYM[k],m[19]); continue; }
    int pb=b.bb,pa=b.ba; u32 pbq=pb>0?b.q[0][pb]:0, paq=pa<PMAX?b.q[1][pa]:0; double mid=b.mid(); double band=isnan(mid)?0:mid*0.1; // cents for 10 bps
    bool in=t>=(u64)T0*SEC; bool book=true;
    auto near10=[&](u32 p){return fabs((double)p-mid*100)<=band;};
    if(ty=='A'||ty=='F'){ u64 r=b8(m+11); int s=m[19]=='B'?0:1; u32 sh=b4(m+20),p=b4(m+32)/100; b.o[r]={p,sh,(uint8_t)s}; b.addq(s,p,sh); if(in){b.r.nadd++; if(near10(p))b.r.ofi10+=s?-(float)sh:(float)sh;} }
    else if(ty=='E'||ty=='C'||ty=='X'){ u64 r=b8(m+11); u32 sh=b4(m+19); auto it=b.o.find(r); if(it==b.o.end()){miss++;continue;} Ord&o=it->second; sh=min(sh,o.sh); int s=o.side; u32 p=o.px;
      b.subq(s,p,sh); o.sh-=sh; 
      if(ty=='X'){ if(in){b.r.ncxl++; if(near10(p))b.r.ofi10+=s?(float)sh:-(float)sh;} }
      else { u32 tp=ty=='C'?b4(m+32)/100:p; if(ty=='E'||m[31]=='Y')trade(b,t,s==0?1:0,sh,tp); }
      if(!o.sh)b.o.erase(it); }
    else if(ty=='D'){ auto it=b.o.find(b8(m+11)); if(it==b.o.end()){miss++;continue;} Ord o=it->second; b.subq(o.side,o.px,o.sh); b.o.erase(it); if(in){b.r.ncxl++; if(near10(o.px))b.r.ofi10+=o.side?(float)o.sh:-(float)o.sh;} }
    else if(ty=='U'){ auto it=b.o.find(b8(m+11)); if(it==b.o.end()){miss++;continue;} Ord o=it->second; b.o.erase(it); u32 sh=b4(m+27),p=b4(m+31)/100; 
      b.q[o.side][min(o.px,(u32)PMAX)]-= min(b.q[o.side][min(o.px,(u32)PMAX)],o.sh); b.addq(o.side,p,sh); b.subq(o.side,o.px,0); b.o[b8(m+19)]={p,sh,o.side};
      if(in){b.r.nadd++;b.r.ncxl++; float g=o.side?-1:1; if(near10(o.px))b.r.ofi10-=g*o.sh; if(near10(p))b.r.ofi10+=g*sh;} }
    else if(ty=='P'){ book=false; if(in&&!isnan(mid)){ u32 sh=b4(m+20); double p=b4(m+32)/1e4; if(p>mid+1e-6)b.r.hbuy+=sh; else if(p<mid-1e-6)b.r.hsell+=sh; } }
    else book=false;
    if(book){ int nb=b.bb,na=b.ba; 
      if(in&&nb>0&&na<PMAX&&pb>0&&pa<PMAX){ float e=0; u32 nbq=b.q[0][nb],naq=b.q[1][na]; if(nb>=pb)e+=nbq; if(nb<=pb)e-=pbq; if(na<=pa)e-=naq; if(na>=pa)e+=paq; b.r.ofi+=e; if(nb>=na)crossed++; } }
  }
  for(int k=0;k<NS;k++)advance(k,(u64)T1*SEC);
  fs=fopen((d+"/sec.bin").c_str(),"wb"); fwrite(rows.data(),sizeof(Row),rows.size(),fs); fclose(fs);
  fm=fopen((d+"/mid100.bin").c_str(),"wb"); fwrite(m100.data(),4,m100.size(),fm); fclose(fm); fclose(fi); fclose(fq); fclose(fh);
  int found=0; for(int i=0;i<65536;i++)found+=loc[i]>=0; 
  FILE*f=fopen((d+"/meta.json").c_str(),"w"); fprintf(f,"{\"messages\":%llu,\"bytes\":%llu,\"kept\":%llu,\"miss\":%llu,\"crossed\":%llu,\"symbols\":%d,\"last_sec\":%.3f,\"end_message\":%s}\n",(unsigned long long)n,(unsigned long long)bytes,(unsigned long long)kept,(unsigned long long)miss,(unsigned long long)crossed,found,lastT/1e9,endmsg?"true":"false"); fclose(f);
  return 0; }
