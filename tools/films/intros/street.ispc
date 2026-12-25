// AGENCY: a street of small shops climbing a hill at night. A = shops (18 floats each, the last six = its windows upstairs), B = lamps (4), D = lights (10).
#define W_street
#include "lib.isph"
#include "params.isph"
#include "cam.isph"
static inline float step_(float a,float x){ return x>=a?1.f:0.f; }
struct Hit { float t; int id; int part; f3 l; f3 n; };       // l, n in the shop's own frame (x across, y up, z out to the street)
static inline float mid(uniform const Par &w,float z){ return K_bend*z*z+K_bend2*z*z*z; }
static inline float box(f3 o,f3 i,float ax,float bx,float ay,float by,float az,float bz,f3 &n,f3 d){
  float x0=(ax-o.x)*i.x,x1=(bx-o.x)*i.x,y0=(ay-o.y)*i.y,y1=(by-o.y)*i.y,z0=(az-o.z)*i.z,z1=(bz-o.z)*i.z;
  float a=min(x0,x1),b=min(y0,y1),c=min(z0,z1),tn=max(max(a,b),c),tf=min(min(max(x0,x1),max(y0,y1)),max(z0,z1));
  if(tn>=tf||tn<1e-3f) return 1e9f; if(tn==a) n=mk(d.x>0?-1:1,0,0); else if(tn==b) n=mk(0,d.y>0?-1:1,0); else n=mk(0,0,d.z>0?-1:1); return tn; }
static void shops(uniform const Par &w,f3 o,f3 d,Hit &h){
  for(uniform int k=0;k<w.nx;k++){ uniform const float * uniform a=w.A+k*18; uniform float cs=a[3],sn=a[4],hw=a[5],H=a[6],hd=a[7]; uniform float gb=a[10];
    float px=o.x-a[0],pz=o.z-a[2]; f3 O=mk(px*cs+pz*sn,o.y-a[1],-px*sn+pz*cs),D=mk(d.x*cs+d.z*sn,d.y,-d.x*sn+d.z*cs),I=mk(safeinv(D.x),safeinv(D.y),safeinv(D.z)),n=mk(0,0,0);
    f3 n2=mk(0,0,0); uniform float top=gb>0?H+hw*gb:H+.2f; float tb=box(O,I,-hw-.2f,hw+.2f,-6,top,-hd,hd+1.5f,n2,D); bool ins=abs(O.x)<hw+.2f&&O.z<hd+1.5f&&O.z>-hd&&O.y<top;
    cif(ins||tb<h.t){
      float t=box(O,I,-hw,hw,-6,top,-hd,hd,n,D); int part=1;
      if(gb>0){ // a pointed roof: the same box cut by two planes
        float tn=t<1e8f?t:-1e9f; if(t<1e8f){ f3 p=O+D*t; float ex=p.y-H-(hw-abs(p.x))*gb; if(ex>0){ t=1e9f; for(uniform int s=-1;s<=1;s+=2){ // plane y + s*x*gb = H + hw*gb
              float dn=D.y+s*gb*D.x,tt=(H+hw*gb-O.y-s*gb*O.x)/(abs(dn)<1e-6f?1e-6f:dn); f3 q=O+D*tt; if(dn<0&&tt>tn&&tt<t&&s*q.x>=0&&s*q.x<=hw+.01f&&abs(q.z)<=hd&&q.y>=H-.01f){ t=tt;n=norm3(mk(s*gb,1,0));part=3; } } } } }
      else { f3 m=mk(0,0,0); float c=box(O,I,-hw-.10f,hw+.10f,H-.32f,H+.14f,-hd,hd+.26f,m,D); if(c<t){t=c;n=m;part=4;} }
      { f3 m=mk(0,0,0); float c=box(O,I,-hw+.12f,hw-.12f,3.42f,3.52f,-hd,hd+.16f,m,D); if(c<t){t=c;n=m;part=6;} }     // the ledge over the shop
      if(a[11]>0){ // awning: a thin sloped slab
        float oy=O.y+.52f*(O.z-hd)-3.28f,dy=D.y+.52f*D.z; f3 O2=mk(O.x,oy,O.z),D2=mk(D.x,dy,D.z),I2=mk(I.x,safeinv(dy),I.z),m=mk(0,0,0); float c=box(O2,I2,-hw+.3f,hw-.3f,-.035f,.035f,hd,hd+1.25f,m,D2); if(c<t){t=c;n=m.y!=0?norm3(mk(0,m.y,.52f*m.y)):m;part=5;} }
      if(t<h.t){h.t=t;h.id=k;h.part=part;h.l=O+D*t;h.n=n;} } }
}
static float posts(uniform const Par &w,f3 o,f3 d,float tm,f3 &n,int &g){ // lamp posts and their globes
  float best=tm; g=0; for(uniform int k=0;k<w.nz;k++){ uniform const float * uniform b=w.B+k*4; float ox=o.x-b[0],oz=o.z-b[2]; float A=d.x*d.x+d.z*d.z,B=ox*d.x+oz*d.z; float dm=ox*ox+oz*oz-B*B/A; if(dm<.09f){
      f3 L=mk(ox,o.y-b[1],oz); float bb=dot3(L,d),c=dot3(L,L)-.17f*.17f,q=bb*bb-c; if(q>0){ float t=-bb-sqrt(q); if(t>1e-3f&&t<best){best=t;g=2;n=norm3(L+d*t);} }
      float q2=B*B-A*(ox*ox+oz*oz-.055f*.055f); if(q2>0){ float t=(-B-sqrt(q2))/A,y=o.y+d.y*t; if(t>1e-3f&&t<best&&y<b[1]-.15f){best=t;g=1;n=norm3(mk(ox+d.x*t,0,oz+d.z*t));} } } }
  return best;
}
static f3 light(uniform const Par &w,f3 p,f3 n,f3 rd,float gloss){ // every lit window and lamp on a point
  f3 c=mk(0,0,0); uniform int N=(uniform int)K_nl; for(uniform int k=0;k<N;k++){ uniform const float * uniform a=w.D+k*10; f3 L=mk(a[0]-p.x,a[1]-p.y,a[2]-p.z); float d2=dot3(L,L); f3 l=L*rsqrt(d2+1e-5f);
    uniform bool win=(a[3]*a[3]+a[4]*a[4])>.1f; float e=win?max(0.f,-(l.x*a[3]+l.z*a[4])+.08f):.05f+.95f*sstep(-.05f,.85f,l.y); float nl=max(0.f,dot3(n,l)); float s=nl; if(gloss>0) s+=gloss*pow(max(0.f,dot3(refl3(rd,n),l)),24);
    c=c+mk(a[6],a[7],a[8])*(a[5]*e*s/(d2+(win?2.2f:.6f))); } return c;
}
static f3 sky(uniform const Par &w,f3 d){ float y=max(d.y,0.f); f3 c=K_haze*(exp(-y*5.2f)*1.15f)+K_ice*(.010f*exp(-y*1.7f)); 
  f3 q=d*210; f3 f=mk(floor(q.x),floor(q.y),floor(q.z)); float r=h3((int)f.x,(int)f.y,(int)f.z); if(r>.9982f){ f3 g=mk(q.x-f.x-.5f,q.y-f.y-.5f,q.z-f.z-.5f); c=c+mk(.6f,.75f,1.f)*(exp(-dot3(g,g)*26)*(r-.998f)*900*sstep(.10f,.4f,y)*.5f); } return c; }
static f3 room(uniform const Par &w,f3 p,f3 d,float hw,float hd,float seed,float lit,f3 tint){ // what stands behind the glass
  float x0=-hw+.15f,x1=hw-.15f,y0=.05f,y1=3.25f,z0=hd-4.6f; f3 i=mk(safeinv(d.x),safeinv(d.y),safeinv(d.z)); float tx=max((x0-p.x)*i.x,(x1-p.x)*i.x),ty=max((y0-p.y)*i.y,(y1-p.y)*i.y),tz=d.z<0?(z0-p.z)*i.z:1e9f; float t=min(min(tx,ty),tz); f3 q=p+d*t; f3 c;
  int si=(int)(seed*977); f3 wall=mix3(tint,mk(1.f,.50f,.55f),.30f); 
  if(t==tz){ // the back wall: boards with goods on them
    float sh=(q.y-.35f)/.58f,row=floor(sh),fy=sh-row,u=(q.x+hw)*(2.6f+1.2f*h3(si,(int)row,3)),col=floor(u),fx=u-col; float r=h3((int)col+si,(int)row,7),r2=h3((int)col,(int)row+si,11); float it=(fy>.06f&&fy<.18f+.66f*r&&fx>.10f&&fx<.90f&&r2>.16f)?1:0; float bd=sstep(.06f,.03f,fy);
    f3 good=mix3(mix3(tint,mk(.55f,.42f,.95f),r2*.55f),mk(1.f,.86f,.84f),r*.5f); c=row<0||row>3.5f?wall*.55f:wall*.50f*(1-it)*(1-.7f*bd)+good*(it*(.30f+.75f*r)); c=c*(.55f+.65f*gauss((q.y-2.1f)/1.3f)); }
  else if(t==ty&&d.y>0){ float a=abs(fr1((q.z-hd)*.55f)-.5f); c=wall*(.42f+1.6f*sstep(.10f,.05f,a)*(abs(q.x)<hw-.7f?1.f:0.f)); }
  else if(t==ty){ float e=fr1(q.x*2.1f+floor(q.z*.4f)*.37f); c=mix3(wall,mk(.50f,.26f,.32f),.4f)*(.15f*(e>.05f?1.f:.6f)); } else { float s=fr1((q.y-.3f)/.6f); c=wall*(.30f*(s>.08f?1.f:.4f)); }
  { float lx=(fr1(q.x/(hw*.52f)+.5f)-.5f)*hw*.52f; c=c*(.20f+1.25f*exp(-(lx*lx*1.1f+sq(q.z-hd+1.35f)*.30f))); }                                   // pools under the lamps
  float th=(.86f-p.y)*i.y; if(d.y<0&&th>0&&th<t){ f3 g=p+d*th; float u=(g.x+hw)/1.5f,v=(hd-1.05f-g.z)/1.45f; float fu=abs(fr1(u)-.5f),fv=fr1(v); if(fu<.36f&&v>0&&v<2.f&&fv<.55f){ // tables with goods
      float gu=(g.x+hw)*5.2f,gv=g.z*5.2f,r=h3((int)floor(gu),(int)floor(gv),si); float ro=sq(fr1(gu)-.5f)+sq(fr1(gv)-.5f); f3 gd=mix3(tint,mk(.72f,.62f,1.f),r*.7f); t=th; c=ro<.13f&&r>.2f?gd*(.45f+.8f*r):wall*.40f; } }
  // the window display: dark shapes against the light, close to the glass
  float td=(hd-.55f-p.z)*i.z; if(d.z<0&&td>0&&td<t){ f3 g=p+d*td; float u=(g.x+hw)*1.15f,k=floor(u),x=(u-k-.5f)/1.15f+.12f*(h3((int)k,si,6)-.5f),y=g.y-.78f,r=h3((int)k+si*3,5,1); float s=1; int kd=(int)(r*4);
    if(kd==0){ float bw=.13f+.05f*cos((y-.30f)*8); s=min(max(abs(x)-bw,y-.92f),sqrt(sq(x*1.15f)+sq(y-1.10f))-.095f); s=min(s,max(abs(x)-.035f,y-1.05f)); }                 // a dress form
    else if(kd==1){ s=min(max(abs(x)-.10f-.10f*y,y-.24f),sqrt(sq(x)+sq(y-.52f))-.22f-.030f*sin(atan2(y-.52f,x)*13)*sin(atan2(y-.52f,x)*5)); }                                                   // a plant
    else if(kd==2){ s=min(max(abs(x)-.24f,abs(y-.30f)-.02f),max(abs(x)-.02f,y-.3f)); s=min(s,max(abs(x)-.16f,abs(y-.38f)-.07f)); }                                      // a cake stand
    else { s=min(max(abs(x+.10f)-.045f,y-.34f),max(abs(x-.06f)-.065f,y-.22f)); s=min(s,max(abs(x+.10f)-.018f,y-.46f)); }                                                // bottles
    if(y<0||s<0) c=mix3(tint,wall,.3f)*(y<0?.05f+.10f*sstep(-.06f,0.f,y):.045f+.10f*sstep(-.05f,0.f,s)); }
  // hanging lamps
  uniform int NL=3; for(uniform int k=0;k<NL;k++){ f3 L=mk((k-1)*hw*.52f,2.42f,hd-1.35f)-p; float b=dot3(L,d); f3 e=L-d*b; float r2=dot3(e,e); if(b>0&&b<t+.3f) c=c+mk(1.f,.76f,.78f)*(5.5f*exp(-r2*150))+wall*(.20f*exp(-r2*7)); if(abs(L.x-d.x*b)<.012f&&(p.y+d.y*b)>2.42f&&b<t) c=c*.4f; }
  return c*(lit*K_glass);
}
static f3 front(uniform const Par &w,Hit &h,f3 p,f3 rd,float pw,f3 &N,float &gls){
  int o=h.id*18; float cs=w.A[o+3],sn=w.A[o+4],hw=w.A[o+5],H=w.A[o+6],hd=w.A[o+7],lit=w.A[o+8],seed=w.A[o+9],ge=w.A[o+10]; int si=(int)(seed*977); f3 l=h.l; f3 D=mk(rd.x*cs+rd.z*sn,rd.y,-rd.x*sn+rd.z*cs); f3 n=h.n; gls=0;
  f3 tint=mix3(K_warm,mix3(mk(1.f,.20f,.36f),mk(1.f,.30f,.27f),h3(si,2,2)),.6f); f3 em=mk(0,0,0); f3 alb=mix3(mk(.085f,.10f,.14f),mk(.15f,.12f,.14f),h3(si,1,1))*(.75f+.6f*h3(si,4,4)); float aa=max(pw*1.2f,.012f);
  if(h.part==1&&n.z>.5f){
    float ax=abs(l.x); 
    if(l.y<3.35f){ // the shop
      alb=mix3(mk(.05f,.055f,.075f),mk(.09f,.06f,.075f),h3(si,8,1)); float dx=l.x-(h3(si,3,9)>.5f?1.f:-1.f)*(hw-.95f); bool door=abs(dx)<.50f&&l.y>.08f&&l.y<2.75f; bool win=ax<hw-.30f&&l.y>.62f&&l.y<2.95f&&abs(dx)>.66f; float mu=abs(fr1((l.x+hw)/1.45f)-.5f)*1.45f; bool mul=mu<.030f+aa*.3f||abs(l.y-2.35f)<.024f+aa*.3f;
      bool dg=door&&abs(dx)<.37f&&l.y>.45f&&l.y<2.6f; if((win&&!mul)||dg){ em=room(w,l,D,hw,hd,seed,lit,tint); gls=1; alb=mk(.004f,.006f,.010f); }
      else if(win||door) alb=mk(.12f,.145f,.19f);
      else { float wx=max(max(ax-(hw-.30f),.66f-abs(dx)),max(.62f-l.y,l.y-2.95f)),dw=max(abs(dx)-.50f,l.y-2.75f); if((wx>0&&wx<.07f&&dx*(h3(si,3,9)>.5f?1.f:-1.f)<0)||(dw>0&&dw<.06f&&l.y>.08f)) alb=mk(.21f,.25f,.33f); }   // the frames catch the nearest lamp: a dark shop still reads as a shop

    } else if(l.y<4.15f&&l.y>3.6f&&ax<hw-.35f){ // the sign board: a line of light
      alb=mk(.05f,.06f,.085f); float sw=hw*(.34f+.3f*h3(si,6,6)),g=abs(l.y-3.87f); if(ax<sw){ em=em+mix3(tint,mk(1,.9f,.88f),.35f)*(lit*1.7f*gauss(g/max(.045f,aa*.8f))*min(1.f,.045f/(aa*.8f))); } em=em+tint*(lit*.10f*exp(-g*6)*sstep(sw+.8f,sw,ax)); }
    else { // homes above: tall windows, a few people still up
      float fl=(l.y-4.55f)/2.75f,fi=floor(fl),fy=(fl-fi)*2.75f; float nw=hw>2.7f?3.f:2.f,u=(l.x/hw*.5f+.5f)*nw,ui=floor(u),fx=(u-ui-.5f)*2*hw/nw; bool fits=l.y>4.55f&&4.55f+fi*2.75f+1.95f<H+(ge>0?.9f:-.35f); 
      if(fits&&abs(fx)<.62f&&fy>.10f&&fy<1.85f){ bool g=abs(fx)<.50f&&fy>.24f&&fy<1.74f&&abs(fx)>.025f&&abs(fy-1.05f)>.03f; alb=mk(.10f,.115f,.15f); if(g){ gls=1; alb=mk(.005f,.007f,.012f); float up=h3((int)ui+si,(int)fi,21); int wi=(int)(fi*3+ui); float mine=(wi>=0&&wi<6)?w.A[o+12+clamp(wi,0,5)]:0.f; if(mine>.001f) em=mix3(tint,mk(1.f,.50f,.54f),.40f)*(mine*(.55f+.9f*fy/1.7f)*(.55f+.55f*sstep(.0f,.45f,abs(fx)))*.95f); else if(up>K_up){ float cu=sstep(.0f,.5f,abs(fx)); em=mix3(mk(.30f,.42f,.75f),mk(.80f,.36f,.44f),step_(.93f,up))*(.20f*(.4f+.6f*fy/1.7f)*(.6f+.5f*cu)); } } }
      else { float cr=fr1(l.y*8.5f),br=fr1(l.x*3.1f+(fr1(floor(l.y*8.5f)*.5f)>.2f?.5f:0.f)); float bk=sstep(.045f,.012f,pw); alb=alb*(1-.26f*bk*(cr<.14f||br<.06f?1.f:0.f))*(.86f+.28f*vnoise(mk(l.x*7,l.y*7,seed*50))); } }
  } else if(h.part==5){ float st=fr1(l.x*1.25f); alb=mix3(mk(.05f,.055f,.08f),mk(.24f,.25f,.30f),(st>.5f?1.f:0.f)); if(l.z>hd+1.17f) alb=alb*2.2f; if(D.y>0||n.y<0) em=em+tint*(lit*.16f*(st>.5f?1.f:.35f)); else em=em+tint*(lit*.045f*(st>.5f?1.f:.3f)); }
  else if(h.part==3) alb=mk(.055f,.065f,.09f)*(.7f+.5f*(fr1(l.y*3.2f)>.15f?1.f:0.f)); else if(h.part==4||h.part==6) alb=alb*1.35f;
  N=mk(n.x*cs-n.z*sn,n.y,n.x*sn+n.z*cs); return em+alb*(K_ice*(K_amb*(.35f+.65f*sat(N.y*.5f+.5f))+K_moon*max(0.f,dot3(N,mk(-.45f,.62f,-.64f))))+light(w,p,N,rd,0)*(gls>0?0.f:1.f));
}
static float road(uniform const Par &w,f3 o,f3 d){ uniform float a=K_hill; float A=a*d.z*d.z,B=2*a*o.z*d.z-d.y,C=a*o.z*o.z-o.y; if(C>-1e-4f) { float t=A>1e-7f?-B/A:-1; return t>.05f?t:1e9f; } float q=B*B-4*A*C; if(q<0) return 1e9f; q=sqrt(q); float t=B+q>1e-7f?-2*C/(B+q):1e9f; return t>1e-3f?t:1e9f; }
static f3 air(uniform const Par &w,f3 o,f3 d,float t){ // light hanging in the mist round every lamp and lit window
  f3 c=mk(0,0,0); uniform int N=(uniform int)K_nl; for(uniform int k=0;k<N;k++){ uniform const float * uniform a=w.D+k*10; f3 L=mk(a[0]-o.x,a[1]-o.y,a[2]-o.z); float b=dot3(L,d),h=sqrt(max(dot3(L,L)-b*b,.02f)); uniform bool win=(a[3]*a[3]+a[4]*a[4])>.1f; if(b>0||t>0){ float g=(atan((t-b)/h)+atan(b/h))/h; float cn=1.f; if(!win){ float y=o.y+d.y*b-a[1]; cn=.30f+K_cone*sstep(.45f,.95f,-y/h)*exp(-h*.16f); } c=c+mk(a[6],a[7],a[8])*(a[5]*g*a[9]*cn); } } return c*K_mist; }
static f3 seen(uniform const Par &w,f3 o,f3 d,float tr,uniform float pix,float base,float &t,int &what,Hit &h,f3 &n){
  h.t=tr; h.id=-1; h.part=0; shops(w,o,d,h); f3 m; int g; float tp=posts(w,o,d,h.t,m,g); if(g>0){ t=tp; what=3; n=m; return g==2?mix3(K_ice,mk(1,1,1),.55f)*K_lamp:mk(.012f,.022f,.050f)*K_amb*20+light(w,o+d*tp,m,d,.4f)*.02f; }
  t=h.t; if(h.id>=0){ what=1; float gl; f3 c=front(w,h,o+d*t,d,pix*(base+t),n,gl); if(gl>0){ f3 r=refl3(d,n); float F=.035f+.965f*p5(1-max(0.f,-dot3(d,n))); c=c+(sky(w,mk(r.x,abs(r.y),r.z))*.8f+K_ice*.010f)*F; } return c; }
  what=tr<1e8f?2:0; return mk(0,0,0);
}
static f3 fog(uniform const Par &w,f3 c,f3 d,float t){ float T=exp(-sq(t*K_dens)); return c*T+K_haze*(.55f*(1-T)); }
static f3 shade(uniform const Par &w,Ray &q,uniform float pix,float &t){
  Hit h; f3 n; int what; float tr=road(w,q.o,q.d); f3 c=seen(w,q.o,q.d,tr,pix,0,t,what,h,n);
  if(what==0){ t=400; return sky(w,q.d)+air(w,q.o,q.d,160.f); }
  if(what==2){ f3 p=q.o+q.d*t; float pw=pix*t; f3 N=norm3(mk(0,1,-2*K_hill*p.z)); float x=p.x-mid(w,p.z),ax=abs(x); bool walk=ax>K_half; float cu=abs(ax-K_half);
    float wet=sstep(.34f,.62f,vnoise(mk(p.x*.55f,3,p.z*.28f))*.65f+vnoise(mk(p.x*1.9f,7,p.z*.9f))*.35f); if(walk) wet*=.55f; f3 alb=walk?mk(.075f,.085f,.11f):mk(.028f,.033f,.045f); if(walk){ float s=min(abs(fr1(p.z*.6f)-.5f),abs(fr1(ax*.6f)-.5f)); alb=alb*(s<.012f&&pw<.03f?.6f:1.f); } else if(cu<.35f) alb=alb*.6f; if(cu<.09f) alb=mk(.15f,.17f,.22f);
    // the painted middle line, worn
    if(ax<.07f&&fr1(p.z*.25f)<.5f) alb=alb+mk(.10f,.12f,.16f)*(.4f+.6f*vnoise(mk(p.x*9,1,p.z*5)));
    float gr=vnoise(mk(p.x*34,2,p.z*34))-.5f; float rp=0,rq=0; { float ph=2*PI*K_phase; float a=vnoise(mk(p.x*3.1f+.35f*cos(ph),.35f*sin(ph)+5,p.z*2.1f)),b=vnoise(mk(p.x*3.1f+9,.35f*cos(ph)+2,p.z*2.1f+.35f*sin(ph))); rp=a-.5f; rq=b-.5f; }
    float ro=mixf(.050f,.010f,wet); f3 Nr=norm3(N+mk((q.r0-.5f)*ro*.55f+rp*.020f+gr*ro*.35f,0,(q.r1-.5f)*ro*K_streak*.6f+rq*.060f)); f3 r=refl3(q.d,Nr); if(dot3(r,N)<.01f) r=norm3(r+N*(.02f-dot3(r,N)));
    float F=.03f+.97f*p5(1-max(0.f,-dot3(q.d,Nr))); F=F*mixf(.30f,1.f,wet)+K_wet*(.12f+.88f*wet); Hit h2; f3 n2; int w2; float t2; f3 o2=p+N*.004f; f3 e=seen(w,o2,r,1e9f,pix,t,t2,w2,h2,n2); if(w2==0) e=sky(w,r); if(w2==3) e=e*min(1.f,.10f/(1e-3f+dot3(e,mk(.33f,.33f,.33f)))); e=cap3(e,K_cap);
    { f3 Nw=norm3(N+mk(rp*.030f+gr*.004f,0,rq*.060f)),rw=refl3(q.d,Nw); f3 sd=norm3(cross3(rw,N)),up=cross3(sd,rw); uniform float s1=K_streak*.0016f,s2=K_streak*.014f;   // the lamps themselves: long streaks, worked out, so they stay clean
      for(uniform int k=0;k<w.nz;k++){ uniform const float * uniform b=w.B+k*4; f3 L=mk(b[0]-p.x,b[1]-p.y,b[2]-p.z); float dl=sqrt(dot3(L,L)); f3 l=L*(1/dl); if(dot3(l,rw)>.5f){ float u=dot3(l,sd),v=dot3(l,up),a=.17f/dl,wu=sqrt(s1*s1+a*a); e=e+mix3(K_ice,mk(1,1,1),.45f)*(K_lamp*.95f*(a/wu)*gauss(u/wu)*gauss(v/s2)*(.15f+.85f*wet)); } } }
    c=alb*(K_ice*(K_amb*.8f+K_moon*.35f)+light(w,p,N,q.d,.0f))+e*F; }
  c=fog(w,c,q.d,t)+air(w,q.o,q.d,t); return c;
}
WORLD_LOOP(render)
