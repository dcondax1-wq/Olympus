// Inside the core: a throat of light fibres and candle dashes rushing past.
#include "lib.isph"
#include "params.isph"
static inline void centre(uniform const Tun &w,float z,float &cx,float &cy){ cx=w.bend[0]*(sin(z*.045f+w.bend[2])-sin(w.bend[2])); cy=w.bend[1]*(sin(z*.037f+w.bend[2]*1.3f+1)-sin(w.bend[2]*1.3f+1)); }
export void render_tunnel(uniform const Tun * uniform wp,uniform int W,uniform int H,uniform int spp,uniform unsigned int seed,uniform float rgb[],uniform float dep[]){
  uniform const Tun &w=*wp; uniform float pix=2*w.tany/H;
  foreach_tiled(y=0...H,x=0...W){
    f3 acc=mk(0,0,0); unsigned int ps=hu((unsigned int)(y*W+x)^(seed*0x9e3779b9u)); float j0=hf(ps+1),j1=hf(ps+2),j2=hf(ps+3);
    for(uniform int s=0;s<spp;s++){
      uniform float k=s; float a0=fr1(j0+k*.7548776662f),a1=fr1(j1+k*.5698402910f),u=fr1(j2+(k+.5f)/spp);
      f3 rd=norm3(mk3(w.f0)+mk3(w.r0)*(((x+a0)/W*2-1)*w.tanx)+mk3(w.u0)*((1-(y+a1)/H*2)*w.tany)); float zc=w.z+w.dz*(u-.5f); f3 c=mk(0,0,0);
      float q=sqrt(rd.x*rd.x+rd.y*rd.y)+1e-5f;
      for(uniform int L=0;L<7;L++){
        uniform float R=1.25f+.70f*L; float t=R/q; for(uniform int i=0;i<4;i++){ float cx,cy; centre(w,min(t*rd.z,150.f),cx,cy); float X=rd.x*t-cx,Y=rd.y*t-cy,r=sqrt(X*X+Y*Y); t+=(R-r)/q*.85f; t=max(t,.05f); }
        if(t>150) continue; float cx,cy; centre(w,t*rd.z,cx,cy); float X=rd.x*t-cx,Y=rd.y*t-cy,Z=zc+t*rd.z; float an=atan2(Y,X)*(.5f/PI)+.5f+w.twist*(Z-w.z)*.004f+Z*.0011f*(L%2==0?1:-1);
        uniform float N=L==1?46.f:(L==3?64.f:54.f+17.f*L); float af=an*N,ci=floor(af),f=af-ci-.5f; int id=((int)ci)*7+L*1311; float h1=hf(id*3+1),h2=hf(id*3+2),h3=hf(id*3+3);
        float wpx=pix*t/(R*2*PI/N)*.8f,fog=exp(-t*.030f)*sstep(150.f,90.f,t); f3 col=mix3(mk3(w.vio),mk3(w.ice),h1<.34f?1.f:0.f);
        if(L==1||L==3){ // the walls carry candles: body and wick
          uniform float P=L==1?5.2f:7.5f; float zz=Z/P+h2*9,cz=floor(zz),g=zz-cz-.5f; int id2=id*131+(int)cz*17; float b1=hf(id2+1),b2=hf(id2+2),b3=hf(id2+3); float bl=.10f+.30f*b1,wl=bl+.02f+.12f*b2;
          float e=max(.012f,pix*t/(P*max(.05f,rd.z))*.5f+w.dz/P*.0f),bd=sstep(bl+e,bl-e,abs(g))*sstep(.30f+wpx,.30f-wpx,abs(f)),wk=sstep(wl+e,wl-e,abs(g))*gauss(f/max(.045f,wpx))*(.045f/max(.045f,wpx));
          float ed=bd*(exp(-abs(abs(f)-.29f)/.035f)+.10f); f3 cc=mix3(mk3(w.vio),mk3(w.ice),b3<.42f?1.f:0.f); float lit=b1*b2>.30f?1.f:.07f; c=c+(cc*(ed*1.5f+bd*.10f)+mix3(cc,mk(1,1,1),.5f)*wk*1.6f)*(lit*fog*w.bright*(L==1?1.5f:1.0f));
        } else {
          float wd=.012f+.030f*h2*h2,ww=max(wd,wpx),sp=fr1(Z*(.010f+.022f*h3)+h1*7+w.time*(.15f+.5f*h2)),str=sp*sp*sp*sp*3.4f+.025f; c=c+mix3(col,mk(1,.96f,1),sp*sp*sp*sp*sp*sp*.55f)*(gauss(f/ww)*wd/ww*str*(h3>.70f?1.f:.006f)*fog*w.bright*2.6f);
        }
      }
      { float cx,cy; centre(w,110.f,cx,cy); f3 d=norm3(mk(cx,cy,110)); float a=1-dot3(d,rd); c=c+mix3(mk3(w.vio),mk(1,.93f,1),.45f)*(w.core*(.0016f/(a+.0011f)+.02f*exp(-a*22)+.004f*exp(-a*5))); }
      float m=max(max(c.x,c.y),c.z); if(m>40) c=c*(40/m); acc=acc+c;
    }
    int o=y*W+x; uniform float iv=1.f/spp; rgb[3*o]=acc.x*iv; rgb[3*o+1]=acc.y*iv; rgb[3*o+2]=acc.z*iv; dep[o]=200;
  }
}
