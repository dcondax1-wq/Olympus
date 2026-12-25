/* stdin: one Binance monthly aggTrades .zip (one deflated CSV). stdout: one binary row of 20 float32 per minute.
   Taker orders are rebuilt: consecutive prints with the same millisecond and side = one order.
   build: gcc -O3 -o agg agg.c -lz      run: curl -s URL | ./agg 2020-01 > BTC-2020-01.f32 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <zlib.h>
#define NC 20
/* cols 0-3 buy usd by order size (<5k,5-50k,50-500k,>500k), 4-7 sell usd same, 8/9 orders buy/sell, 10/11 swept price
   levels beyond the first buy/sell, 12/13 last-10-s buy/sell usd, 14/15 largest order buy/sell usd,
   16 first price at >=1 s, 17 first price at >=5 s, 18 vwap 1st 10 s, 19 usd 1st 10 s */
static float *R; static long long T0; static int NM; static unsigned long long bad=0,rows=0;
static long long pt=-1; static int ps=-1; static double pu=0,pp=0; static int pl=0;
static void flush_order(void){ if(pt<0)return; long long m=(pt-T0)/60000; if(m>=0&&m<NM){float*r=R+m*NC; int k=pu<5e3?0:pu<5e4?1:pu<5e5?2:3;
  r[k+4*ps]+=pu; r[8+ps]+=1; r[10+ps]+=pl; if((pt-T0)%60000>=50000)r[12+ps]+=pu; if(pu>r[14+ps])r[14+ps]=pu;} else bad++; }
static double num(const char**p){ double v=0; const char*s=*p; while(*s>='0'&&*s<='9')v=v*10+(*s++-'0'); if(*s=='.'){double f=.1;s++;while(*s>='0'&&*s<='9'){v+=(*s++-'0')*f;f*=.1;}} *p=s; return v; }
static void line(const char*s){ if(*s<'0'||*s>'9')return; while(*s!=',')s++; s++; double p=num(&s); s++; double q=num(&s); s++;
  while(*s!=',')s++; s++; while(*s!=',')s++; s++; long long t=0; while(*s>='0'&&*s<='9')t=t*10+(*s++-'0'); if(t>100000000000000LL)t/=1000; s++;
  int side=(*s=='t'||*s=='T')?1:0; double u=p*q; rows++;
  if(t==pt&&side==ps){pu+=u; if(p!=pp){pl++;pp=p;}} else {flush_order(); pt=t;ps=side;pu=u;pp=p;pl=0;}
  long long d=t-T0,m=d/60000; if(d>=0&&m<NM){float*r=R+m*NC; int ms=d%60000; if(ms>=1000&&r[16]==0)r[16]=p; if(ms>=5000&&r[17]==0)r[17]=p; if(ms<10000){r[18]+=u*p;r[19]+=u;}} }
int main(int c,char**v){ int y=atoi(v[1]),mo=atoi(v[1]+5); struct tm a={0}; a.tm_year=y-1900;a.tm_mon=mo-1;a.tm_mday=1; long long t0=timegm(&a);
  struct tm b={0}; b.tm_year=y-1900+(mo==12);b.tm_mon=mo%12;b.tm_mday=1; long long t1=timegm(&b); T0=t0*1000; NM=(t1-t0)/60; R=calloc((size_t)NM*NC,4);
  unsigned char h[30]; if(fread(h,1,30,stdin)!=30||memcmp(h,"PK\3\4",4))return 2; int skip=h[26]+256*h[27]+h[28]+256*h[29]; while(skip--)getchar();
  static unsigned char in[1<<20]; static char out[(1<<22)+4096]; size_t keep=0; z_stream z={0}; inflateInit2(&z,-15); int rc=Z_OK;
  while(rc!=Z_STREAM_END){ if(!z.avail_in){z.next_in=in;z.avail_in=fread(in,1,sizeof in,stdin); if(!z.avail_in)return 3;}
    z.next_out=(unsigned char*)out+keep; z.avail_out=(1<<22); rc=inflate(&z,Z_NO_FLUSH); if(rc!=Z_OK&&rc!=Z_STREAM_END)return 4;
    size_t n=keep+(1<<22)-z.avail_out; char*s=out,*e=out+n,*q; while((q=memchr(s,'\n',e-s))){*q=0; line(s); s=q+1;} keep=e-s; memmove(out,s,keep); }
  flush_order(); while(fread(in,1,sizeof in,stdin)>0); for(int i=0;i<NM;i++)if(R[i*NC+19]>0)R[i*NC+18]/=R[i*NC+19];
  fwrite(R,4,(size_t)NM*NC,stdout); fprintf(stderr,"%s rows %llu outside %llu\n",v[1],rows,bad); return rows?0:5; }
