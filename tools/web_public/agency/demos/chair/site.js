(function(){
'use strict';
var still=document.querySelector('.still'),stage=document.querySelector('.stage'),cv=document.querySelector('.live'),grip=document.querySelector('.turn');
var calm=matchMedia('(prefers-reduced-motion: reduce)').matches,N=60;
var ang=30,vel=0,trav=0,wake=0,drawn=-1,held=false,live=false,seen=true,t0=performance.now();
var lit=document.querySelector('.poster.lit');

/* ---- the picture: two photographs of the same room, one per light, added up like light adds up */
var NOISE='float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.;a*=.5;}return s;}'+
'float plume(vec2 d,float t,float top){float h=d.y;if(h<0.||h>top)return 0.;float w=.028+.17*h;vec2 q=vec2(d.x*4.5,h*2.3-t*.34);float s1=fbm(q*1.1+vec2(0.,3.)),s2=fbm(q*1.7+vec2(5.2,1.)+s1);float x=d.x+(s1-.5)*h*.95;float c=exp(-x*x/(w*w));float wisps=smoothstep(.34,.86,s2+.16*c);return c*wisps*smoothstep(0.,.07,h)*pow(1.-h/top,1.5);}';
var FS='precision highp float;varying vec2 v;uniform sampler2D pl,ch;uniform vec4 V;uniform float wk,T,px,ready;'+NOISE+
'vec3 dec(vec3 c,float s){return pow(c,vec3(2.2))*s;}'+
'vec3 film(vec3 x){float l=dot(x,vec3(.2126,.7152,.0722));x=mix(x,vec3(l),clamp((l-.6)/6.,0.,.7));return pow(clamp((x*(1.506*x+.03))/(x*(1.458*x+.59)+.14),0.,1.),vec3(1./2.2));}'+
'void main(){vec2 p=V.xy+v*V.zw;vec2 a=vec2((p.x+2.8)/4.6,(2.8-p.y)/3.4);'+
'vec3 L=dec(texture2D(pl,vec2(a.x,a.y*.5)).rgb,1.6),W=dec(texture2D(pl,vec2(a.x,.5+a.y*.5)).rgb,3.);'+
'vec2 c=vec2((p.x+1.)/2.,(1.62-p.y)/2.04);if(ready>.5&&c.x>0.&&c.x<1.&&c.y>0.&&c.y<1.){vec2 e=min(c,1.-c);float m=smoothstep(0.,.045,min(e.x,e.y));vec2 cc=vec2(c.x,clamp(c.y,.002,.998));L=mix(L,dec(texture2D(ch,vec2(cc.x,cc.y*.5)).rgb,1.6),m);W=mix(W,dec(texture2D(ch,vec2(cc.x,.5+cc.y*.5)).rgb,3.),m);}'+
'float g=smoothstep(0.,1.,wk*1.75-.75*a.x);g*=g*(1.6-.6*g);vec3 col=L*mix(2.7,.95,wk)+W*g*vec3(1.12,1.,.87);'+
/* light standing in the air under the lamp */
'vec2 d=p-vec2(0.,2.17);if(d.y<0.){float w=.27-d.y*.62;float k=smoothstep(w,w*.15,abs(d.x))*exp(d.y*.95);float f=.55+.9*fbm(vec2(p.x*2.2,p.y*1.6-T*.05)+vec2(T*.03,0.));col+=vec3(1.,.72,.44)*k*f*mix(.024,.007,wk);'+
'vec2 q=p*13.+vec2(sin(T*.11)*1.2,-T*.16);vec2 i=floor(q);float r=h2(i);vec2 o=fract(q)-.5-.32*vec2(sin(T*.3+r*40.),cos(T*.23+r*70.));col+=vec3(1.,.8,.55)*k*step(.72,r)*smoothstep(.055,.0,length(o))*(.5+.5*sin(T*.8+r*30.))*mix(.30,.08,wk);}'+
/* steam off the towel boiler */
'float st=plume(p-vec2(.707,1.235),T,1.25);col+=st*(vec3(1.,.74,.48)*mix(.16,.05,wk)+vec3(.8,.9,1.)*.34*g);'+
'float n=h2(gl_FragCoord.xy+fract(T)*61.)-.5;vec2 q2=v-.5;col*=1.-.5*dot(q2,q2);vec3 o3=film(col)+n*.022;gl_FragColor=vec4(o3,1.);}';
var VS='attribute vec2 a;varying vec2 v;void main(){v=a*.5+.5;gl_Position=vec4(a,0.,1.);}';
function program(gl,fs){function s(t,c){var x=gl.createShader(t);gl.shaderSource(x,c);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x}
 var p=gl.createProgram();gl.attachShader(p,s(gl.VERTEX_SHADER,VS));gl.attachShader(p,s(gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error('link');gl.useProgram(p);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);var l=gl.getAttribLocation(p,'a');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,2,gl.FLOAT,false,0,0);return p}
var gl,P,U={},texP,texC;
function tex(unit){var t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);[[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR]].forEach(function(x){gl.texParameteri(gl.TEXTURE_2D,x[0],x[1])});return t}
function image(src){return new Promise(function(ok,no){var i=new Image();i.decoding='async';i.onload=function(){(i.decode?i.decode():Promise.resolve()).then(function(){ok(i)},function(){ok(i)})};i.onerror=no;i.src=src})}

/* ---- the chair: sixty photographs, one every six degrees */
var frames=new Array(N),order=[5],q=0;
[10,5,2,1].forEach(function(s){for(var i=0;i<N;i+=s)if(order.indexOf(i)<0)order.push(i)});
function pull(){if(q>=order.length)return;var i=order[q++];image('img/c'+(i<10?'0':'')+i+'.webp').then(function(im){frames[i]=im;kick();pull()},pull)}
function nearest(d){var c=((Math.round(d/360*N)%N)+N)%N;for(var k=0;k<=N/2;k++){var a=(c+k)%N,b=(c-k+N)%N;if(frames[a])return a;if(frames[b])return b}return -1}

function size(){layPoster();var w=still.clientWidth,h=still.clientHeight;if(!w)return;var r=Math.min(devicePixelRatio||1,w<700?2:1.5);cv.width=w*r;cv.height=h*r;var v=shopView(w,h);still.style.setProperty('--cx',(0-v.x)/v.W*100+'%');if(gl){gl.viewport(0,0,cv.width,cv.height);gl.uniform4f(U.V,v.x,v.z,v.W,v.H)}kick()}
function setWake(){var s=stage.offsetHeight-innerHeight,byScroll=Math.min(1,Math.max(0,(scrollY-20)/(s*.85)));var to=Math.max(byScroll,Math.min(1,trav/190));return to}
var raf=0,last=0;function kick(){if(!raf&&seen)raf=requestAnimationFrame(tick)}
function tick(now){raf=0;var dt=Math.min(.05,(now-last)/1000||.016);last=now;
 if(!held){ang+=vel*dt;trav+=Math.abs(vel)*dt;vel*=Math.exp(-dt*1.15);
  /* like the real one, it comes to rest facing you */
  if(trav>75&&Math.abs(vel)<110&&!calm){var home=24+360*Math.round((ang-24)/360),d=home-ang;vel+=d*dt*3.2-vel*dt*1.6;if(Math.abs(d)<.6&&Math.abs(vel)<3){vel=0;ang=home;grip.setAttribute('aria-valuenow',24)}}else if(Math.abs(vel)<2)vel=0}
 var to=setWake();wake+=(to-wake)*(1-Math.exp(-dt*2.6));if(Math.abs(to-wake)<.001)wake=to;
 still.style.setProperty('--awake',wake.toFixed(3));still.dataset.awake=wake>.7?1:0;
 if(live){var f=nearest(ang);if(f>=0&&f!==drawn){gl.activeTexture(gl.TEXTURE1);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,frames[f]);if(drawn<0)gl.uniform1f(U.ready,1);drawn=f}
  gl.uniform1f(U.wk,wake);gl.uniform1f(U.T,calm?4:(now-t0)/1000);gl.drawArrays(gl.TRIANGLES,0,3);if(!calm||vel||held||to!==wake)kick()}
 else if(vel||held||to!==wake)kick()}

/* ---- your hand on the chair */
var lx=0,lt=0;
grip.addEventListener('pointerdown',function(e){held=true;vel=0;lx=e.clientX;lt=e.timeStamp;try{grip.setPointerCapture(e.pointerId)}catch(_){}kick()});
grip.addEventListener('pointermove',function(e){if(!held)return;var k=(still.clientWidth<700?400:300)/Math.min(760,still.clientWidth),d=(e.clientX-lx)*k,dt=Math.max(4,e.timeStamp-lt)/1000;ang+=d;trav+=Math.abs(d);vel=vel*.6+Math.max(-620,Math.min(620,d/dt))*.4;lx=e.clientX;lt=e.timeStamp;grip.setAttribute('aria-valuenow',Math.round(((ang%360)+360)%360));kick()});
function drop(e){if(held&&e.timeStamp-lt>90)vel=0;if(calm)vel=0;held=false;kick()}
grip.addEventListener('pointerup',drop);grip.addEventListener('pointercancel',drop);
grip.addEventListener('keydown',function(e){var d={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1}[e.key];if(!d)return;e.preventDefault();if(calm){ang+=d*18;trav+=18}else vel+=d*70;grip.setAttribute('aria-valuenow',Math.round(((ang%360)+360)%360));kick()});
addEventListener('scroll',kick,{passive:true});addEventListener('resize',size);
new IntersectionObserver(function(e){seen=e[0].isIntersecting;if(seen){last=0;kick()}}).observe(still);

function plain(){lit.src=lit.dataset.src;size()}
try{gl=cv.getContext('webgl',{antialias:false,alpha:false,powerPreference:'high-performance'});if(!gl||/[?&]nogl/.test(location.search)){gl=null;throw 0}
 P=program(gl,FS);['pl','ch','V','wk','T','ready'].forEach(function(n){U[n]=gl.getUniformLocation(P,n)});gl.uniform1i(U.pl,0);gl.uniform1i(U.ch,1);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
 cv.addEventListener('webglcontextlost',function(e){e.preventDefault();live=false;cv.classList.remove('on');plain()});
 var big=gl.getParameter(gl.MAX_TEXTURE_SIZE)>=2992;if(!big)throw 0;
 var go=function(){image('img/plate.webp').then(function(im){texP=tex(0);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im);texC=tex(1);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,1,1,0,gl.RGB,gl.UNSIGNED_BYTE,new Uint8Array(3));size();
   return image('img/c05.webp').then(function(c){frames[5]=c;q=1;live=true;kick();requestAnimationFrame(function(){requestAnimationFrame(function(){cv.classList.add('on')})});for(var i=0;i<4;i++)pull();
   if(!calm)setTimeout(function(){if(!trav&&scrollY<10){vel=26;kick()}},1900)})}).catch(plain)};
 if(document.readyState==='complete')go();else addEventListener('load',go)
}catch(e){if(e)console.warn(e);live=false;plain()}
size();

/* ---- steam in the shave picture */
(function(){var c=document.querySelector('.steam');if(!c||calm)return;var g,p,u,on=false,id=0;
 function start(){g=c.getContext('webgl',{alpha:true,premultipliedAlpha:true,antialias:false});if(!g)return;
  try{p=program(g,'precision highp float;varying vec2 v;uniform float T,A;'+NOISE+'void main(){vec2 p=vec2((v.x-.5)*A,v.y);float s=plume((p-vec2(ORX*A,ORY))*vec2(1.25,1.55),T*1.1,1.);float b=plume((p-vec2((ORX+.05)*A,ORY))*vec2(.9,1.45)+vec2(.02,0.),T*.8+20.,1.);float k=clamp(s*.75+b*.4,0.,1.)*.78;gl_FragColor=vec4(vec3(1.,.95,.88)*k,k);}'.replace(/ORX/g,'(.0)').replace(/ORY/g,'.515'))}catch(e){g=null;return}
  u={T:g.getUniformLocation(p,'T'),A:g.getUniformLocation(p,'A')}}
 function fr(t){id=0;if(!on||!g)return;var w=c.clientWidth/2|0,h=c.clientHeight/2|0;if(c.width!==w||c.height!==h){c.width=w;c.height=h;g.viewport(0,0,w,h);g.uniform1f(u.A,w/h)}g.uniform1f(u.T,t/1000);g.drawArrays(g.TRIANGLES,0,3);id=requestAnimationFrame(fr)}
 new IntersectionObserver(function(e){on=e[0].isIntersecting;if(on){if(!g)start();if(!id)id=requestAnimationFrame(fr)}}).observe(c)})();

/* ---- a time: nothing is sent, the call does it */
(function(){var D=document.querySelector('.days'),H=document.querySelector('.times'),line=document.querySelector('.line'),cp=document.querySelector('[data-copy]');
 var names=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],d=new Date(),list=[],day=null,time=null;
 for(var i=1;list.length<5;i++){var x=new Date(d.getFullYear(),d.getMonth(),d.getDate()+i);if(x.getDay()>1)list.push(x)}
 function fmt(m){var h=Math.floor(m/60),k=m%60;return((h+11)%12+1)+':'+(k<10?'0':'')+k}
 function press(box,b){box.querySelectorAll('button').forEach(function(z){z.setAttribute('aria-pressed',z===b)})}
 function msg(){return 'Hi, is '+names[day.getDay()]+' at '+time+' free for a haircut?'}
 function say(){if(!time){line.textContent=names[day.getDay()]+'. What time suits you?';cp.hidden=true;return}line.textContent='\u201c'+msg()+'\u201d';cp.hidden=false;cp.textContent='Copy the message'}
 function times(){H.textContent='';var sat=day.getDay()===6,a=sat?480:540,b=sat?840:1080,n=0;for(var m=a;m<b;m+=sat?60:75){var t=document.createElement('button');t.type='button';t.textContent=fmt(m);t.setAttribute('aria-pressed','false');if((day.getDate()*7+n*5)%4===0)t.disabled=true;n++;t.onclick=function(){time=this.textContent;press(H,this);say()};H.appendChild(t)}}
 list.forEach(function(x){var b=document.createElement('button');b.type='button';b.textContent=names[x.getDay()].slice(0,3)+' '+x.getDate();b.setAttribute('aria-label',names[x.getDay()]+' '+x.getDate());b.setAttribute('aria-pressed','false');b.onclick=function(){day=x;time=null;press(D,b);times();say()};D.appendChild(b)});D.firstChild.click();
 cp.onclick=function(){var ok=function(){cp.textContent='Copied'};if(navigator.clipboard)navigator.clipboard.writeText(msg()).then(ok,function(){});}})();

var lamp=document.querySelector('.lamp');lamp.onclick=function(){var on=lamp.getAttribute('aria-pressed')!=='true';lamp.setAttribute('aria-pressed',on);lamp.querySelector('span').textContent=on?'Last one out gets the light':'Good night. See you at nine.'};
/* the bar at the thumb is glass over the picture and solid over words */
new IntersectionObserver(function(e){document.querySelector('.thumb').classList.toggle('solid',!e[0].isIntersecting)},{rootMargin:'-90% 0px 0px 0px'}).observe(document.querySelector('.stage'));
})();
