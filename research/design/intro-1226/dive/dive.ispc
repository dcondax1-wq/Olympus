// One world from orbit to the ridge. Units: km. Origin = sea level under the summit, z = height, camera flies along -X.
#define R 6371.0f
struct Cam { float px; float py; float pz; float fx; float fy; float fz; float rx; float ry; float rz; float ux; float uy; float uz; float foc; float sx; float sy; float t; int W; int H; float mx; float my; float mz; float moon; float amb; float city; float twi; float sunx; float suny; float sunz; float edge; float lit; float slit; float plume; float sea; float seed; int nf; };
struct Maps { const uniform float* uniform h; const uniform float* uniform sh; const uniform float* uniform sl; const uniform float* uniform ao; const uniform float* uniform cv; const uniform float* uniform pd; const uniform float* uniform pe; const uniform float* uniform ps; const uniform float* uniform n3; const uniform float* uniform cov; const uniform float* uniform lights; const uniform float* uniform land; const uniform float* uniform fine; const uniform float* uniform alb; int n; float cell; float cx; float cy; int mn; };
static const uniform float SX=.451f,SY=-.752f,SZ=.481f;
static inline float fr1(float x){return x-floor(x);}
static inline float mix3(float t,float a,float b){return a+(b-a)*t;}
static inline float sat(float x){return clamp(x,0.f,1.f);}
static inline float ss(float a,float b,float x){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
static inline float N3(const uniform float* uniform q,float x,float y,float z){ x*=128;y*=128;z*=128; float X=floor(x); float Y=floor(y); float Z=floor(z); float u=x-X; float v=y-Y; float w=z-Z; int a=(int)X&127; int b=(int)Y&127; int c=(int)Z&127; int a1=(a+1)&127; int b1=((b+1)&127)<<7; int c1=((c+1)&127)<<14; b<<=7;c<<=14;
  #pragma ignore warning(perf)
  float p0=q[c+b+a]; float p1=q[c+b+a1]; float p2=q[c+b1+a]; float p3=q[c+b1+a1];
  #pragma ignore warning(perf)
  float p4=q[c1+b+a]; float p5=q[c1+b+a1]; float p6=q[c1+b1+a]; float p7=q[c1+b1+a1];
  float l0=p0+(p1-p0)*u; float l1=p2+(p3-p2)*u; float l2=p4+(p5-p4)*u; float l3=p6+(p7-p6)*u; l0+=(l1-l0)*v; l2+=(l3-l2)*v; return l0+(l2-l0)*w; }
static inline float T2(const uniform float* uniform q,uniform int n,float x,float y){ x=clamp(x,0.f,n-1.01f);y=clamp(y,0.f,n-1.01f); int X=(int)x; int Y=(int)y; float u=x-X; float v=y-Y; int i=Y*n+X;
  #pragma ignore warning(perf)
  float a=q[i]; float b=q[i+1]; float c=q[i+n]; float d=q[i+n+1]; a+=(b-a)*u; c+=(d-c)*u; return a+(c-a)*v; }
static inline float T2c(const uniform float* uniform q,uniform int n,float x,float y){ // smoother (quadratic) lookup
  float X=floor(x); float Y=floor(y); float u=x-X; float v=y-Y; u=u*u*(3-2*u); v=v*v*(3-2*v); return T2(q,n,X+u,Y+v); }
// place on the maps (26..54 N, 4..42 E); the flight looks along compass 232
static inline void geo(float x,float y,float z,float &mx,float &my,uniform int mn){ float il=rsqrt(x*x+y*y+(z+R)*(z+R)); float X=x*il; float Y=y*il; float U=(z+R)*il; float E=.788f*X-.6157f*Y; float Nn=.6157f*X+.788f*Y; float s=.76506f*Nn+.64396f*U; float la=57.29578f*asin(s); float lo=22.3583f+57.29578f*atan2(E,.76506f*U-.64396f*Nn); mx=(lo-4)/38*mn; my=(54-la)/28*mn; }
static inline float alt(float x,float y,float z){ float r2=x*x+y*y; return z+r2/(sqrt(r2+(z+R)*(z+R))+z+R); }
// cloud: returns density 0..1 (times km^-1 later), gap = safe empty distance
static float cloud(const uniform Maps &m,float x,float y,float z,float foot,uniform float t,uniform float sea,float &gap,float &sig,float &deep){
  float h=alt(x,y,z); gap=1e9; sig=1; deep=0; if(h>14.6f){gap=h-14.4f;return 0;} if(h<.6f){gap=.3f;return 0;}
  float r=sqrt(x*x+y*y); float best=-1e9;
  float w1=sat(1.5f-foot*3.2f); float w2=sat(1.6f-foot*24); float w3=sat(1.6f-foot*38); float w4=sat(2-foot*8/.27f);
  float xa=.866f*x-.5f*y; float ya=.5f*x+.866f*y; float xb=.629f*x+.777f*y; float yb=-.777f*x+.629f*y; float big=N3(m.n3,xa/97.f,ya/83.f,.37f)-.45f; float mid=N3(m.n3,xb/31.f,yb/37.f,.71f+h/60)-.45f;
  float rr0=r+70*big+34*mid; float nr=1-ss(34.f,96.f,rr0); 
  { float mx; float my; geo(x,y,z,mx,my,m.mn); mx-=m.mn*(3.66f/38); my+=m.mn*(2.58f/28); float ed=ss(14.f,46.f,rr0)*sea; float c=T2c(m.cov,m.mn,mx+2.2f*mid,my+2.2f*big)*ed; if(c>.015f){ float top=1.4f+5.6f*c*sqrt(c); float g=top+1.4f-h; if(g>0){ float d=.62f*(top-h); float a=(.20f+.16f*c)*(1+1.6f*big); d+=a*3.2f*mid; if(w1>0) d+=a*2.1f*w1*(N3(m.n3,xa/19.3f+.9f*mid+big,ya/19.3f-.7f*mid,h/14)-.45f); if(w2>0) d+=a*1.1f*w2*(N3(m.n3,xb/5.9f+mid,yb/5.9f,h/4.1f)-.45f); if(w3>0) d+=a*.32f*w3*(N3(m.n3,xa/1.7f,ya/1.7f,h/1.3f)-.45f); d=min(d,(h-.9f)*1.2f); best=d; float fi=T2c(m.fine,m.mn,mx,my)*ed; sig=.02f+2.6f*fi*fi*fi; gap=.25f; deep=max(0.f,top-h); } else gap=min(gap,-g*.9f+.2f); } else gap=min(gap,max(.5f,(h-3.f)*.5f)); }
  if(r<150){
    static const uniform float TW[9][4]={{13.4f,.8f,6.4f,13.4f},{23.f,-8.f,6.6f,12.1f},{29.f,3.f,7.6f,12.9f},{-78.f,-25.f,11.5f,11.2f},{36.f,-13.f,7.f,11.2f},{21.f,12.5f,6.4f,11.8f},{-190.f,120.f,9.f,6.2f},{31.f,21.f,6.f,10.4f},{47.f,-19.f,6.f,9.6f}};
    float s=-1e9; for(uniform int k=0;k<9;k++){ float dx=x-TW[k][0]; float dy=y-TW[k][1]; float q=sqrt(dx*dx+dy*dy); float tp=TW[k][3]; float a=TW[k][2]*(1-.30f*ss(2.f,tp*.72f,h)+.70f*ss(tp*.74f,tp*.95f,h))-q; float b=(tp-h)*1.1f+.9f*exp(-q*q*.12f); float hh=sat(.5f+.5f*(b-a)/1.6f); float d=a*hh+b*(1-hh)-1.6f*hh*(1-hh); hh=sat(.5f+.5f*(s-d)/2.2f); s=s<-1e8?d:(d+(s-d)*hh+2.2f*hh*(1-hh)); }
    float d=s; if(d>-3.6f){ d+=3.8f*mid+3.6f*w1*(N3(m.n3,xa/15.7f,ya/15.7f,h/12)-.45f); if(w2>0) d+=1.35f*w2*(N3(m.n3,xb/4.3f+.3f,yb/4.3f,h/3.7f-t*.01f)-.45f); if(w3>0&&abs(d)<.9f) d+=.42f*w3*(N3(m.n3,xa/1.13f,ya/1.13f+.2f,h/.97f)-.45f); if(w4>0&&abs(d)<.3f) d+=.13f*w4*(N3(m.n3,xb/.31f,yb/.31f,h/.27f)-.45f); if(d>best){best=d;deep=max(0.f,s); sig=mix3(sat(deep*.45f),4.2f,3.0f)*mix3(sat(deep*.45f),1.f,mix3(ss(.015f,.045f,foot),.03f+2.3f*sat(N3(m.n3,xb/6.1f,yb/6.1f,h/5.f)*2.6f-.80f),1.f));} gap=min(gap,max(.04f,-d*.5f)); } else gap=min(gap,-d-2.8f);
    if(nr>0){ // the cloud sea
    float top=3.10f-2.0f*(1-nr)+.16f*ss(4.f,30.f,r)+.5f*mid*ss(6.f,20.f,r); float g=h-top; if(g<.8f){ float e=-g; e+=1.05f*w1*(N3(m.n3,xa/9.5f+t*.0011f,ya/9.5f,h/7.f)-.47f); if(w2>0) e+=.78f*w2*(N3(m.n3,xb/3.3f+t*.004f,yb/3.3f+.4f,h/2.4f)-.45f); if(w3>0&&e<.40f) e+=.27f*w3*(N3(m.n3,xa/.91f+t*.012f,ya/.91f,h/.7f-t*.01f)-.45f); if(w4>0&&e<.14f) e+=.09f*w4*(N3(m.n3,xb/.25f+t*.03f,yb/.25f,h/.2f)-.45f); if(e>best){best=e;sig=7.f;deep=max(0.f,-g+.25f);} gap=min(gap,max(.012f,-e*.55f)); } else gap=min(gap,g-.6f); } }
  if(best<=0) return 0; gap=0; return sat(best/(.07f+foot*2)); }
// how white the real storm is at this place, seen from above
static inline float albedo(const uniform Maps &m,float x,float y,float z){ float mx; float my; geo(x,y,z,mx,my,m.mn); float a=T2c(m.alb,m.mn,mx-m.mn*(3.66f/38),my+m.mn*(2.58f/28)); return .05f+1.25f*a*a*(1-.25f*a); }
static inline float moonvis(const uniform Cam &c,const uniform Maps &m,float x,float y,float z){ // a cloud's shadow that leaves the summit at 7.8 s and stays on the slopes below
  float r=sqrt(x*x+y*y); float n=.9f*(N3(m.n3,x/6.f+.1f,y/6.f+c.t*.004f,.3f)-.45f); float ew=.55f+1.7f*(1-ss(3.1f,3.7f,z)); float v=ss(c.edge-ew,c.edge+ew,y+.9f*(z-3.6f)+n); float low=(ss(3.05f,3.95f,z+.5f*n)*.95f+.05f)*(1-.96f*ss(.2f,1.7f,x)); low=max(low,.15f*ss(1.5f,9.f,-x)); float k=1-ss(16.f,48.f,r); float cl=1-ss(5.0f,6.0f,z); k*=cl*c.seed; return mix3(k,1.f-.68f*c.seed,(.022f+.978f*v*low)*1.f); }
static float ter(const uniform Maps &m,float x,float y){ return T2(m.h,m.n,x/m.cell+m.cx,y/m.cell+m.cy); }
static inline float hash(int a,int b,uniform int s){ unsigned int x=(unsigned int)a*73856093u^(unsigned int)b*19349663u^(unsigned int)s*83492791u; x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16; return (x>>8)*(1.f/16777216.f); }
export void row(const uniform Cam &c,const uniform Maps &m,const uniform float fl[],uniform int j,uniform int s,uniform float out[]){
 foreach(i=0...c.W){ float u=(i+hash(i,j,s*4+1)-.5f*c.W)/c.foc-c.sx; float v=(.5f*c.H-j-hash(i,j,s*4+2))/c.foc-c.sy; float dx=c.fx+u*c.rx+v*c.ux; float dy=c.fy+u*c.ry+v*c.uy; float dz=c.fz+u*c.rz+v*c.uz; float il=rsqrt(dx*dx+dy*dy+dz*dz); dx*=il;dy*=il;dz*=il; float jit=fr1(hash(i,j,77)+s*.61803399f); float pxa=1.f/c.foc;
  double ox=c.px; double oy=c.py; double oz=c.pz; double b=ox*dx+oy*dy+(oz+R)*dz; double cc=ox*ox+oy*oy+oz*oz+2*oz*(double)R; // |q|^2-R^2
  float tg=1e9; { double D=b*b-cc; if(D>0&&b<0){ tg=(float)(-b-sqrt(D)); } }
  float r=0; float g=0; float bl=0; float T=1; float tend=tg; bool hit=false;
  // rock and snow
  if(c.pz<60){ float t0=0; float t1=min(tg,80.f); float A=dx*dx+dy*dy; float B=c.px*dx+c.py*dy; float C=c.px*c.px+c.py*c.py-16.f; float D=B*B-A*C; if(D>0){ D=sqrt(D); t0=max(t0,(-B-D)/A); t1=min(t1,(-B+D)/A); if(dz<0&&c.pz>4.8f) t0=max(t0,(4.8f-c.pz)/dz); if(dz>=0) t1=min(t1,max(0.f,(4.8f-c.pz)/max(dz,1e-4f))); float t=t0; float pt=t0; for(uniform int k=0;k<420;k++){ if(t>=t1) break; float z=c.pz+dz*t-ter(m,c.px+dx*t,c.py+dy*t); if(z<0){hit=true;break;} pt=t; t+=max(z*.33f,.0010f+.0003f*t); if(c.pz+dz*t<2.2f) break; }
     if(hit){ for(uniform int k=0;k<9;k++){ float q=.5f*(pt+t); if(c.pz+dz*q<ter(m,c.px+dx*q,c.py+dy*q)) t=q; else pt=q; } tend=t; } } }
  float sr=0; float sg=0; float sb=0;
  if(hit){ float x=c.px+dx*tend; float y=c.py+dy*tend; float z=c.pz+dz*tend; float e=m.cell*1.1f; float nx=ter(m,x-e,y)-ter(m,x+e,y); float ny=ter(m,x,y-e)-ter(m,x,y+e); float nz=2*e; float nl=rsqrt(nx*nx+ny*ny+nz*nz); float sl=nz*nl; float n1=N3(m.n3,x/.33f,y/.33f,z/.33f); float n2=N3(m.n3,x/.071f,y/.071f,z/.071f); float q3=N3(m.n3,x/1.4f,y/1.4f,z/1.4f);
     float MXX=x/m.cell+m.cx; float MYY=y/m.cell+m.cy; float cv=T2(m.cv,m.n,MXX,MYY); float ao=T2(m.ao,m.n,MXX,MYY); float snow=ss(.36f,.60f,sl+.34f*cv+.17f*(n1-.43f)+.17f*(n2-.43f)+.14f*(q3-.43f));
     float bs=(1-snow)*.55f+.10f; float ee=.0035f; nx=nx*nl+bs*(N3(m.n3,(x-ee)/.071f,y/.071f,z/.071f)-n2)*1.6f; ny=ny*nl+bs*(N3(m.n3,x/.071f,(y-ee)/.071f,z/.071f)-n2)*1.6f; nz=nz*nl+bs*(N3(m.n3,x/.071f,y/.071f,(z-ee)/.071f)-n2)*1.6f; nl=rsqrt(nx*nx+ny*ny+nz*nz); nx*=nl;ny*=nl;nz*=nl;
     float strata=.80f+.45f*N3(m.n3,x/1.3f+.4f*q3,y/1.3f,z/.21f+.5f*n1); float ar=mix3(snow,.060f*strata*(.6f+.9f*n1),.70f); float ag=mix3(snow,.064f*strata*(.6f+.9f*n1),.76f); float ab=mix3(snow,.072f*strata*(.6f+.9f*n1),.84f);
     float ld=max(0.f,nx*c.mx+ny*c.my+nz*c.mz); float wr=max(0.f,(nx*c.mx+ny*c.my+nz*c.mz+.25f)/1.25f); ld=mix3(snow,ld,.75f*ld+.25f*wr); float hx=c.mx-dx; float hy=c.my-dy; float hz=c.mz-dz; float hl=rsqrt(hx*hx+hy*hy+hz*hz); float sp=pow(max(0.f,(nx*hx+ny*hy+nz*hz)*hl),28.f)*.35f*snow;
     float mv=moonvis(c,m,x,y,z)*T2(m.sh,m.n,MXX,MYY)*c.moon; float am=ao*ao*(.55f+.45f*nz)*c.amb; float fk=max(0.f,nx*SX+ny*SY+nz*SZ)*T2(m.sl,m.n,MXX,MYY)*c.slit*c.lit;
     // one thin line of moon that the cloud's shadow does not reach: light from behind the ridge
     float rim=pow(sat(1+nx*dx+ny*dy+nz*dz),3.f)*sat(ny*.8f+nz*.4f)*T2(m.sh,m.n,MXX,MYY)*c.moon*.10f;
     float kk=mv*(ld+sp)+rim; sr=ar*(kk*.86f+fk*.80f+am*.30f); sg=ag*(kk*.94f+fk*.91f+am*.55f); sb=ab*(kk*1.f+fk*1.f+am*1.f); }
  else if(tg<1e8){ float x=c.px+dx*tg; float y=c.py+dy*tg; float z=c.pz+dz*tg; float mx; float my; geo(x,y,z,mx,my,m.mn); bool ins=mx>1&&my>1&&mx<m.mn-2&&my<m.mn-2; float fo=tg*pxa; float L=ins?T2c(m.lights,m.mn,mx,my):0;float la=ins?T2c(m.land,m.mn,mx,my):.3f; float L2=L*L*1.5f+L*.05f; float k=sat(1.6f-fo/.30f); if(k>0){ float cx=mx*3.1f; float cy=my*3.1f; int X=(int)floor(cx); int Y=(int)floor(cy); float sp=0; for(uniform int a=0;a<4;a++){ int XX=X+(a&1); int YY=Y+(a>>1); float qx=cx-XX-(hash(XX,YY,5)-.5f)*.7f; float qy=cy-YY-(hash(XX,YY,6)-.5f)*.7f; float br=hash(XX,YY,7); sp+=br*br*br*exp(-(qx*qx+qy*qy)*14); } L2=mix3(k,L2,L2*(.25f+5.f*sp)); }
     float E=L2*c.city; float w=sat(L*1.3f); sr=E*mix3(w,.55f,.84f)+(.0025f+.010f*la)*c.moon*.5f; sg=E*mix3(w,.77f,.94f)+(.0045f+.012f*la)*c.moon*.5f; sb=E+(.0095f+.017f*la)*c.moon*.5f; }
  // clouds
  { float ta=0; float tb=min(tend,2600.f); double oo=14.6; double D=b*b-(cc-2*oo*R-oo*oo); if(D<=0) tb=0; else { D=sqrt(D); ta=max(0.f,(float)(-b-D)); tb=min(tb,(float)(-b+D)); } float t=ta; float mu=dx*c.mx+dy*c.my+dz*c.mz; float ph=.55f*(1-.36f)/pow(1+.36f-1.2f*mu,1.5f)+.45f*(1-.09f)/pow(1+.09f+.6f*mu,1.5f); float adz=0; bool first=true;
    for(uniform int k=0;k<340;k++){ if(t>=tb||T<.012f) break; float x=c.px+dx*t; float y=c.py+dy*t; float z=c.pz+dz*t; float up=abs((x*dx+y*dy+(z+R)*dz)/(R+z)); float dt=min((c.pz>5.5f?.05f:.014f)+.0065f*t,.38f/max(up,.03f)); if(first){ t+=dt*jit; x+=dx*dt*jit;y+=dy*dt*jit;z+=dz*dt*jit; first=false; } float gap; float sig; float deep; float foot=t*pxa; float d=cloud(m,x,y,z,foot,c.t,c.sea,gap,sig,deep);
      if(d>.002f){ float st=max(.05f,foot*2); float tau=0; float g2; float s2; float dp; float q=0; for(uniform int l=0;l<5;l++){ q+=st*.5f; float dd=cloud(m,x+c.mx*q,y+c.my*q,z+c.mz*q,max(foot,q*.12f),c.t,c.sea,g2,s2,dp); tau+=dd*s2*st; q+=st*.5f; st*=2.05f; }
        float mv=moonvis(c,m,x,y,z)*c.moon; float lt=mv*(.62f*exp(-tau)*ph+.24f*exp(-tau*.30f)+.035f*exp(-tau*.09f)); float am=c.amb*(.05f+.95f*exp(-deep*.9f))*.62f; float fr=0; for(uniform int f=0;f<c.nf;f++){ float ax=x-fl[f*5]; float ay=y-fl[f*5+1]; float az=z-fl[f*5+2]; float rr=fl[f*5+4]; float qd=sqrt(ax*ax+ay*ay+az*az)/rr; fr+=fl[f*5+3]*exp(-qd*1.2f)/(qd*qd+.34f); }
        float vr=.12f+1.9f*sat(1.55f-2.3f*N3(m.n3,x/2.3f,y/2.3f,z/2.3f)); vr=mix3(ss(.015f,.045f,foot),vr,.75f); fr*=vr; if(z>4.4f){ vr=mix3(sat(deep*.7f),1.f,vr*.36f); lt*=vr; } if(c.seed<1){ float al=mix3(c.seed,albedo(m,x,y,z),1.f); lt*=al; am*=al; } float ext=d*sig; float a=1-exp(-ext*dt); float w=T*a; r+=w*(lt*.62f+am*.24f+fr*.55f); g+=w*(lt*.82f+am*.48f+fr*.76f); bl+=w*(lt*1.f+am*1.f+fr*1.f); adz+=w*t; T*=1-a; t+=dt; } else t+=max(dt,gap); }
    T=max(0.f,(T-.012f)/.988f);
    r+=T*sr;g+=T*sg;bl+=T*sb;
    if(T<.5f) tend=min(tend,adz/max(1e-4f,1-T)); }
  float Tc=c.pz>6.f?T:1.f; if(c.pz<=6.f&&tend<2.f) Tc=T;
  // snow torn off the ridge
  if(c.plume>0&&c.pz<20){ float A=dx*dx+dy*dy; float B=c.px*dx+c.py*dy; float C=c.px*c.px+c.py*c.py-1.7f; float D=B*B-A*C; if(D>0){ D=sqrt(D); float t=max(0.f,(-B-D)/A); float tb=min(tend,(-B+D)/A); float dt=.011f; float Tp=1; float pr=0; float pg=0; float pb=0; t+=dt*jit; for(uniform int k=0;k<250;k++){ if(t>=tb) break; float x=c.px+dx*t; float y=c.py+dy*t; float z=c.pz+dz*t; if(z>4.0f&&z<5.25f){ float X=x/m.cell+m.cx; float Y=y/m.cell+m.cy; float de=T2(m.pd,m.n,X,Y); if(de>.01f){ float ee=T2(m.pe,m.n,X,Y); float sd=T2(m.ps,m.n,X,Y); float a=(z-ee-.10f*sd)/(.012f+.16f*sd); float al=y*.968f+x*.25f; float ac=x*.968f-y*.25f; { float wq=N3(m.n3,(al-c.t*.06f)/1.1f,ac/.8f,z/.7f)-.45f; ac+=.07f*wq; z+=.055f*wq; } float tt=c.t; float nn=N3(m.n3,(al-tt*.075f)/.80f,ac/.21f,(z-.10f*sd)/.17f); float n2=N3(m.n3,(al-tt*.10f)/.17f,ac/.07f,z/.06f+tt*.05f); float q=de*(1-ss(.75f,1.28f,sqrt(x*x+y*y)))*exp(-a*a)*sat((nn-.30f)*2.4f)*sat((n2-.12f)*1.7f)*c.plume*11.f; float ab=1-exp(-q*dt); float mu=dx*c.mx+dy*c.my+dz*c.mz; float li=moonvis(c,m,x,y,z)*c.moon*(1.0f+.6f*max(mu,0.f))+c.lit*c.slit*.45f+.05f*c.moon; pr+=Tp*ab*(li*.72f+.2f*c.amb);pg+=Tp*ab*(li*.87f+.35f*c.amb);pb+=Tp*ab*(li+.6f*c.amb); Tp*=1-ab; } } t+=dt; } r=r*Tp+pr*Tc;g=g*Tp+pg*Tc;bl=bl*Tp+pb*Tc;T*=Tp; } }
  // air: moonlit, and the sun's last blue behind the edge of the planet
  { float ta=0; float tb=tend; double oo=100; double D=b*b-(cc-2*oo*R-oo*oo); if(D>0){ D=sqrt(D); ta=max(0.f,(float)(-b-D)); tb=min(tb,(float)(-b+D)); float dt=(tb-ta)/36; float tr=0; float tg2=0; float tb2=0; float ar=0; float ag=0; float ab=0; if(tb>ta) for(uniform int k=0;k<36;k++){ float t=ta+(k+jit)*dt; float x=c.px+dx*t; float y=c.py+dy*t; float z=c.pz+dz*t; float h=alt(x,y,z); float de=exp(-h/8.f)*dt; float hz=exp(-h/1.4f)*dt*.018f; tr+=de*.0105f+hz;tg2+=de*.0120f+hz;tb2+=de*.0135f+hz; float q=x*c.sunx+y*c.suny+(z+R)*c.sunz; float Q2=x*x+y*y+(z+R)*(z+R); float pd=q>0?1e4f:sqrt(max(0.f,Q2-q*q))-R; float su=ss(6.f,46.f,pd)*c.twi; float mo=.010f*c.moon; float eR=exp(-tr); float eG=exp(-tg2); float eB=exp(-tb2); float hi=exp(-h/11.f)*dt; ar+=eR*(de*.0056f*mo+hi*.0024f*su+hz*mo*.8f);ag+=eG*(de*.0125f*mo+hi*.0085f*su+hz*mo*.9f);ab+=eB*(de*.030f*mo+hi*.0230f*su+hz*mo);
        float gl=(h-88)/3.2f; float ai=exp(-gl*gl)*dt*2.2e-6f*c.city; ar+=ai*.5f;ag+=ai*.8f;ab+=ai; }
      r=r*exp(-tr)+ar;g=g*exp(-tg2)+ag;bl=bl*exp(-tb2)+ab; if(hit||tg<1e8) T=0; T*=exp(-tg2); } else if(hit||tg<1e8) T=0; }
  r=min(r,30.f);g=min(g,30.f);bl=min(bl,30.f);
  #pragma ignore warning(perf)
  out[i*4]+=r; 
  #pragma ignore warning(perf)
  out[i*4+1]+=g; 
  #pragma ignore warning(perf)
  out[i*4+2]+=bl; 
  #pragma ignore warning(perf)
  out[i*4+3]+=T; }
}
