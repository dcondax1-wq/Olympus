// The summit: eroded rock and snow, a sea of cloud, aurora, two orbits round the light on the peak.
#include "lib.isph"
#include "params.isph"
static float hmap(uniform const Mt &w,float x,float z){ uniform float k=(w.hn-1)/w.hext; float X=clamp((x+w.hext*.5f)*k,0.f,w.hn-1.01f),Z=clamp((z+w.hext*.5f)*k,0.f,w.hn-1.01f); int xi=(int)X,zi=(int)Z; X-=xi;Z-=zi; int o=zi*w.hn+xi; return mixf(mixf(w.hm[o],w.hm[o+1],X),mixf(w.hm[o+w.hn],w.hm[o+w.hn+1],X),Z); }
static float ntex(uniform const Mt &w,float x,float y){ x=(x-floor(x))*w.ntn;y=(y-floor(y))*w.ntn; int xi=min((int)x,w.ntn-1),yi=min((int)y,w.ntn-1); x-=xi;y-=yi; int x2=(xi+1)&(w.ntn-1),y2=(yi+1)&(w.ntn-1); return mixf(mixf(w.nt[yi*w.ntn+xi],w.nt[yi*w.ntn+x2],x),mixf(w.nt[y2*w.ntn+xi],w.nt[y2*w.ntn+x2],x),y); }
#define LT 8.0f
#define OS(ph) (sin(w.time*(2*PI/LT)+(ph))*(LT/(2*PI)))
static f3 aurora(uniform const Mt &w,f3 rd,float j){ // three folded ribbons of light: a bright lower hem, fine rays standing on it, violet tops
  f3 c=mk(0,0,0); if(rd.y<.02f||w.aur<=0) return c; uniform float t=w.time; float az=atan2(rd.x,rd.z),el=rd.y/sqrt(max(1e-4f,1-rd.y*rd.y));
  for(uniform int b=0;b<3;b++){ uniform float fb=b; float u=az*(.42f+.10f*fb)+fb*.37f;
    float w1=ntex(w,u*.55f+OS(0.0f)*.0040f,.13f+fb*.21f)-.5f,w2=ntex(w,u*1.7f-OS(1.7f)*.0065f,.47f+fb*.17f)-.5f;
    float hem=.215f+.085f*fb+w1*.42f+w2*.13f,h=(el-hem)/(.20f+.06f*fb); if(h<-.12f) continue;
    float v=u*9.f+w2*3.2f+h*.10f,ray=ntex(w,v*.62f+OS(3.4f)*.010f,.07f+fb*.31f+h*.010f)*.55f+ntex(w,v*2.3f-OS(5.1f)*.016f,.59f+fb*.11f+h*.006f)*.45f; ray=sq(sq(ray*1.22f));
    float env=sstep(.28f,.74f,ntex(w,u*.80f-OS(6.8f)*.0030f,.83f+fb*.09f)),foot=sstep(-.12f,.03f,h),body=foot*exp(-max(h,0.f)*(1.75f-.9f*min(1.f,ray)));
    float hemg=foot*exp(-max(h,0.f)*13.f); f3 col=h<.30f?mix3(mk3(w.teal),mk3(w.ice),sat(h/.30f)):mix3(mk3(w.ice),mk3(w.vio)*1.35f,sat((h-.30f)/.45f));
    c=c+(col*(body*(.16f+1.5f*ray))+mk3(w.teal)*(hemg*(.25f+.9f*ray)))*(env*(1-.22f*fb)); }
  return c*(w.aur*.25f*sstep(.02f,.22f,rd.y));
}
static f3 sky(uniform const Mt &w,f3 rd,float j,uniform bool st){
  f3 c=mk(.0010f,.0010f,.0032f)+mk3(w.vio)*(.010f*exp(-max(rd.y,0.f)*7)); c=c+aurora(w,rd,j);
  if(st&&rd.y>0){ float a=atan2(rd.x,rd.z)*120,b=rd.y*150; int ia=(int)floor(a),ib=(int)floor(b); unsigned int h=hu((unsigned int)(ia*7919)^(unsigned int)(ib*104729)); float p=hf(h+1); if(p>.86f){ float dx=a-ia-.2f-.6f*hf(h+2),dy=b-ib-.2f-.6f*hf(h+3),m=hf(h+4); c=c+mix3(mk(.7f,.8f,1),mk(1,.9f,1),hf(h+5))*(w.star*(.15f+m*m*m*m*2.2f)*(.75f+.25f*sin(w.time*(2*PI/LT)*floor(2.6f+3.8f*m)+m*40))*exp(-(dx*dx+dy*dy)*(260.f-140*m*m))); } }
  return c;
}
static f3 rings(uniform const Mt &w,f3 ro,f3 rd,float t,float pix){
  f3 c=mk(0,0,0); f3 oc=mk3(w.core);
  for(uniform int i=0;i<w.nring;i++){ uniform const float * uniform s=w.ring+i*16; f3 a=mk(s[0],s[1],s[2]),b=mk(s[3],s[4],s[5]),n=cross3(a,b); float dn=dot3(rd,n),tt=dot3(oc-ro,n)*safeinv(dn);
    if(tt>0&&tt<t){ f3 q=ro+rd*tt-oc; float x=dot3(q,a),y=dot3(q,b),r=sqrt(x*x+y*y),wd=max(s[7],pix*tt*1.3f/max(abs(dn),.05f)),e=(r-s[6])/wd; if(abs(e)<60){ float k=fr1((s[12]-atan2(y,x))*(.5f/PI)),tail=pow(max(1-k,1e-4f),s[13])*(s[13]>0?sstep(0.f,.006f,k):1.f)+.10f,g=gauss(e)*2.2f+.045f*sq(1-sq(e*(1.f/60)))/(1+e*e*.18f)/max(tail,.02f); c=c+mk(s[8],s[9],s[10])*(s[11]*tail*g*s[7]/wd)+mk(1,1,1)*(s[11]*.7f*pow(max(1-k,1e-4f),s[13]*5)*gauss(e*1.4f)*s[7]/wd); } } }
  return c;
}
static float shadow(uniform const Mt &w,f3 p,f3 L,float D){ float r=1,t=.05f; for(uniform int i=0;i<26;i++){ if(t>=D||r<.02f) break; f3 q=p+L*t; float d=q.y-hmap(w,q.x,q.z); r=min(r,sat(.5f+9*d/t)); t+=clamp(d*.6f,.05f,.5f); } return sat(r); }
export void render_mount(uniform const Mt * uniform wp,uniform int W,uniform int H,uniform int spp,uniform unsigned int seed,uniform float rgb[],uniform float dep[]){
  uniform const Mt &w=*wp; uniform float pix=2*w.tany/H;
  foreach_tiled(y=0...(H*3/4),x=0...W){
    f3 acc=mk(0,0,0); float ad=0; unsigned int ps=hu((unsigned int)(y*W+x)^(seed*0x9e3779b9u)); float j0=hf(ps+1),j1=hf(ps+2),j2=hf(ps+3),j3=hf(ps+4);
    for(uniform int s=0;s<spp;s++){
      uniform float k=s; float a0=fr1(j0+k*.7548776662f),a1=fr1(j1+k*.5698402910f),u=fr1(j2+(k+.5f)/spp),jj=fr1(j3+k*.6180339887f);
      f3 P=mix3(mk3(w.p0),mk3(w.p1),u); f3 rd=norm3(mix3(mk3(w.f0),mk3(w.f1),u)+mix3(mk3(w.r0),mk3(w.r1),u)*(((x+a0)/W*2-1)*w.tanx)+mix3(mk3(w.u0),mk3(w.u1),u)*((1-(y+a1)/H*2)*w.tany));
      float t=.05f,tm=60; if(P.y>w.hmax){ if(rd.y<0) t=max(t,(w.hmax-P.y)/rd.y); else t=1e9f; } bool hit=false; float pt=t;
      if(t<tm) for(uniform int i=0;i<150;i++){ f3 q=P+rd*t; if(t>tm||(q.y>w.hmax&&rd.y>0)) break; float d=q.y-hmap(w,q.x,q.z); if(d<.0012f*t+.0008f){hit=true;break;} pt=t; t+=max(d*.42f,.0025f*t+.002f); }
      if(hit){ float a=pt,b=t; for(uniform int i=0;i<6;i++){ float m=.5f*(a+b); f3 q=P+rd*m; if(q.y-hmap(w,q.x,q.z)<.0004f*t) b=m; else a=m; } t=b; }
      f3 c; float te=hit?t:tm;
      if(hit){
        f3 p=P+rd*t; float e=max(w.hext/w.hn*1.1f,pix*t*1.2f); f3 n=norm3(mk(hmap(w,p.x-e,p.z)-hmap(w,p.x+e,p.z),2*e,hmap(w,p.x,p.z-e)-hmap(w,p.x,p.z+e))); float e2=e*5; f3 nb=norm3(mk(hmap(w,p.x-e2,p.z)-hmap(w,p.x+e2,p.z),2*e2,hmap(w,p.x,p.z-e2)-hmap(w,p.x,p.z+e2)));
        float r1=ntex(w,p.x*.9f+p.y*.6f,p.z*.9f-p.y*.5f),r2=ntex(w,p.x*3.7f,p.z*3.7f+p.y*2.9f); n=norm3(n+mk(r1-.5f,0,r2-.5f)*.34f);
        float sn=sstep(.50f,.72f,n.y*.55f+nb.y*.45f+(r1-.5f)*.35f+.030f*(p.y-4)); f3 alb=mix3(mk(.030f,.028f,.040f)*(.6f+.9f*r2),mk(.50f,.56f,.72f),sn);
        float ao=sat(.45f+(p.y-.25f*(hmap(w,p.x+.35f,p.z)+hmap(w,p.x-.35f,p.z)+hmap(w,p.x,p.z+.35f)+hmap(w,p.x,p.z-.35f)))*1.6f+.35f);
        c=alb*((mk3(w.teal)*.030f+mk3(w.vio)*.050f+mk(.010f,.012f,.026f))*(ao*(n.y*.6f+.4f)*(.35f+w.aur))); // the aurora's light
        c=c+alb*mk3(w.moon)*((max(0.f,dot3(n,norm3(mk(-.80f,.34f,.50f))))*1.5f+max(0.f,dot3(n,norm3(mk(-.85f,.30f,-.42f))))*.42f)*w.moonp*ao); // a cold light from behind the left shoulder
        f3 L=mk3(w.core)-p; float d2=dot3(L,L),d=sqrt(d2); L=L*(1/d); float nl=max(0.f,dot3(n,L)*.85f+.15f); if(w.cpow>0){ float sh=shadow(w,p+n*.02f,L,d); f3 hv=norm3(L-rd); c=c+mk3(w.ccol)*(w.cpow/(d2+.12f)*sh*nl)*(alb+mk(1,1,1)*(.10f*sn*pow(max(0.f,dot3(n,hv)),40))); }
        if(w.scanb>0){ float hy=p.y*7.f,fw=max(pix*t*7.f*1.5f/max(.08f,sqrt(max(0.f,1-nb.y*nb.y))),.02f),l=abs(fr1(hy)-.5f)*2; l=sstep(1-fw*2.2f,1-fw*.4f,l)*min(1.f,.10f/fw); float g=gauss((p.y-w.scan)/w.scanw); c=c+mix3(mk3(w.vio),mk3(w.ice),sat((p.y-w.scan)/w.scanw*.5f+.5f))*(l*g*w.scanb+gauss((p.y-w.scan)/.05f)*w.scanb*.35f)*exp(-OS(8.5f)*.02f); }
      } else c=sky(w,rd,jj,true);
      // the cloud sea
      { float y1=w.fogy+1.5f,y0=-1.f,ta=0,tb=te; if(abs(rd.y)>1e-4f){ float a=(y1-P.y)/rd.y,b=(y0-P.y)/rd.y; ta=max(ta,min(a,b)); tb=min(tb,max(a,b)); } else if(P.y>y1) tb=0; tb=min(tb,ta+34);
        if(tb>ta){ uniform const int N=20; float T=1,ds=(tb-ta)/N; f3 f=mk(0,0,0); for(uniform int i=0;i<N;i++){ float q=ta+(i+jj)*ds; f3 p=P+rd*q; float n=ntex(w,p.x*.050f+OS(10.2f)*.0045f,p.z*.050f+OS(11.9f)*.002f)*.72f+ntex(w,p.x*.17f-OS(13.6f)*.006f,p.z*.17f+p.y*.05f)*.34f; float top=w.fogy+(n-.55f)*3.4f,dn=w.fogd*sat((top-p.y)*1.8f); if(dn>0){ float a=exp(-dn*ds); f3 L=mk3(w.core)-p; float d2=dot3(L,L); float n2=ntex(w,(p.x-.8f)*.050f+OS(10.2f)*.0045f,(p.z+.5f)*.050f+OS(11.9f)*.002f)*.72f+ntex(w,(p.x-.35f)*.17f-OS(13.6f)*.006f,(p.z+.2f)*.17f+p.y*.05f)*.34f; float lit=exp(-max(0.f,top-p.y)*1.5f)*sat(.42f+(n-n2)*7.f); f3 cc=mk3(w.fogc)*(.05f+1.5f*lit)+mk3(w.ccol)*(w.cpow*.075f*lit/(d2*.45f+2.f)); f=f+cc*(T*(1-a)); T*=a; } } c=c*T+f; } }
      float hz=1-exp(-min(te,60.f)*.0085f); if(hit) c=c*(1-hz)+(mk3(w.vio)*.010f+mk(.001f,.001f,.004f))*hz;
      { f3 L=mk3(w.core)-P; float tc=dot3(L,rd),d=sqrt(max(dot3(L,L)-tc*tc,0.f)+.02f); c=c+mk3(w.ccol)*(w.air*w.cpow*(atan((te-tc)/d)+atan(tc/d))/d); }
      if(w.nring>0) c=c+rings(w,P,rd,te,pix);
      float m=max(max(c.x,c.y),c.z); if(m>40) c=c*(40/m); acc=acc+c; ad+=min(te,60.f);
    }
    int o=y*W+x; uniform float iv=1.f/spp; rgb[3*o]=acc.x*iv; rgb[3*o+1]=acc.y*iv; rgb[3*o+2]=acc.z*iv; dep[o]=ad*iv;
  }
}
