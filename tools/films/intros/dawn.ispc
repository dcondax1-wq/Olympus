// PLANNER: first light over the edge of a night planet. Radius 1; A = cloud / land noise (n x n, tiling).
#define W_dawn
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
static float tx(uniform const Par &w,float x,float y){ uniform int N=w.nx; x=(x-floor(x))*N;y=(y-floor(y))*N; int xi=min((int)x,N-1),yi=min((int)y,N-1); x-=xi;y-=yi; int x2=(xi+1)&(N-1),y2=(yi+1)&(N-1); return mixf(mixf(w.A[yi*N+xi],w.A[yi*N+x2],x),mixf(w.A[y2*N+xi],w.A[y2*N+x2],x),y); }
static float tri(uniform const Par &w,f3 p,float s,float o){ f3 a=mk(abs(p.x),abs(p.y),abs(p.z)); a=a*a;a=a*a; float m=1/(a.x+a.y+a.z); return (tx(w,p.y*s+o,p.z*s)*a.x+tx(w,p.x*s+o,p.z*s+.37f)*a.y+tx(w,p.x*s+o,p.y*s+.71f)*a.z)*m; }
static float clouds(uniform const Par &w,f3 p){ float a=tri(w,p,.55f,.13f),wv=tri(w,p,1.3f,.5f); f3 q=p+mk(wv-.5f,.5f-wv,wv-.5f)*.12f; float b=tri(w,q,2.1f,.31f),c=tri(w,q,7.3f,.77f),d=tri(w,q,23.f,.2f); float n=a*.42f+b*.34f+c*.17f+d*.09f; return sstep(.455f,.64f,n); }
static float od(f3 p,f3 s,uniform float H){ // air between p and the sun: closest approach, soft shadow of the planet
  float b=dot3(p,s),r=length_(p); float h=b<0?sqrt(max(r*r-b*b,0.f)):r; float dens=exp(-max(h-1,0.f)/H); float path=b<0?2*sqrt(2*PI*H)*.5f*1.6f:sqrt(2*PI*H)*.5f/(b*2.6f/sqrt(2*H)*.7f+1); float sh=b<0?sstep(1.0015f,.9965f,h):0.f; return dens*path/H*.032f+sh*60; }
static f3 ex3(f3 a){ return mk(exp(-a.x),exp(-a.y),exp(-a.z)); }
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  f3 o=q.o,d=q.d,s=K_sun,c=mk(0,0,0); uniform float H=K_hh; float b=dot3(o,d),oo=dot3(o,o),D=b*b-oo+1; float ra=1+H*7,Da=b*b-oo+ra*ra; t=1e3f; bool hit=D>0&&-b-sqrt(max(D,0.f))>0; if(hit) t=-b-sqrt(D);
  if(hit){
    f3 p=o+d*t,n=p; float cr=cos(K_rot),sr=sin(K_rot); f3 g=mk(p.x*cr-p.z*sr,p.y,p.x*sr+p.z*cr); f3 S=mk(s.x*cr-s.z*sr,s.y,s.x*sr+s.z*cr);
    float cl=clouds(w,g),c2=clouds(w,g+S*.010f); float land=sstep(.50f,.53f,tri(w,g,.33f,.61f)*.75f+tri(w,g,2.6f,.21f)*.25f); float mu=dot3(n,s); f3 T=ex3(K_ext*od(p*1.0005f,s,H));
    f3 sun=T*(K_sunp*sat(mu*2.6f+.012f)); f3 gr=mix3(mk(.004f,.009f,.022f),mk(.030f,.034f,.052f),land); f3 hv=norm3(s-d); float sp=pow(max(0.f,dot3(n,hv)),700)*(1-land)*2.2f;
    c=(gr+mk(1,1,1)*sp*.4f)*sun*(1-cl*.9f)*(1-.6f*c2)+mk(.62f,.68f,.82f)*sun*(cl*(.7f+5.f*sat(.5f+(cl-c2)*2.6f)));
    float nite=sstep(.03f,-.10f,mu),cv=dot3(n,-1.f*d); if(K_city>0){ // towns: clusters of fine points, brightest where the noise peaks, strung along the coasts
      float pop=sstep(.50f,.78f,tri(w,g,1.9f,.44f)*.55f+tri(w,g,6.1f,.09f)*.45f)*land; float f=tri(w,g,57.f,.3f),ff=tri(w,g,171.f,.6f); float web=sstep(.52f,.86f,f)*sstep(.50f,.74f,ff)*3.2f*pop,lw=1-abs(tri(w,g,14.f,.15f)*2-1); lw=sstep(.965f,1.f,lw)*sstep(.45f,.7f,ff);
      c=c+(mk(.62f,.80f,1.f)*(pop*web*2.4f)+mk(.40f,.55f,1.f)*(pop*pop*.035f+land*lw*pop*.9f))*(nite*K_city*(1-cl*.70f)*sstep(0.f,.22f,cv)); }
    c=c+mk(.35f,.45f,.9f)*((cl*(.6f+.8f*sat(.5f+(cl-c2)*3)))*.010f*nite); // starlight on the cloud tops
  } else {
    float a=d.x*330,e=d.y*330; f3 ad=mk(abs(d.x),abs(d.y),abs(d.z)); if(ad.x>ad.y&&ad.x>ad.z){a=d.y/ad.x*330;e=d.z/ad.x*330+77;} else if(ad.y>ad.z){a=d.x/ad.y*330;e=d.z/ad.y*330+991;} else {a=d.x/ad.z*330;e=d.y/ad.z*330+3001;}
    int ia=(int)floor(a),ie=(int)floor(e); unsigned int h=hu((unsigned int)(ia*7919)^(unsigned int)(ie*104729)); if(hf(h+1)>.945f){ float X=a-ia-.25f-.5f*hf(h+2),Y=e-ie-.25f-.5f*hf(h+3),m=hf(h+4); float sg=max(.05f,pix*330*.62f); c=c+mix3(mk(.65f,.78f,1),mk(.80f,.84f,1),hf(h+5))*(K_stars*(.10f+m*m*m*m*m*3.f)*exp(-(X*X+Y*Y)/(2*sg*sg))*.0028f/(sg*sg)); }
    float cs=dot3(d,s),an=1-cs; c=c+mk(.72f,.86f,1.f)*(K_sunp*26*sstep(.0000560f,.0000440f,an))+mk(.36f,.58f,1.f)*(K_sunp*(.000022f/(an+.000022f))*.34f+K_sunp*.10f*exp(-an*900)); // the sun's disc and its glare
  }
  if(Da>0){ float t0=max(-b-sqrt(Da),0.f),t1=min(-b+sqrt(Da),t); if(t1>t0){ uniform const int N=26; float ds=(t1-t0)/N; f3 L=mk(0,0,0); float tau=0; float cs=dot3(d,s),ph=.75f*(1+cs*cs)*.55f,mie=.09f/pow(1.0f+.86f*.86f-2*.86f*min(cs,.9995f),1.5f);
      for(uniform int i=0;i<N;i++){ f3 p=o+d*(t0+(i+q.r1)*ds); float h=length_(p)-1,dn=exp(-max(h,0.f)/H),dm=exp(-max(h,0.f)/(H*.45f)); tau+=dn*ds/H; f3 T=ex3(K_ext*(od(p,s,H)+tau*.045f)); L=L+T*(K_scat*(dn*ph)+mk(.70f,.76f,1.f)*(dm*mie*(hit?.022f:.22f)))*(ds/H); }
      f3 T=ex3(K_ext*(tau*.045f)); c=c*T+L*(K_sunp*(hit?.0070f:.030f)); 
      float gl=0; { float tm=clamp(-b,t0,t1); float h=length_(o+d*tm)-1; gl=gauss((h-H*5.2f)/(H*.55f)); } c=c+mk(.16f,.34f,1.f)*(gl*.0042f); } } // the thin night airglow
  return c;
}
WORLD_LOOP(render)
