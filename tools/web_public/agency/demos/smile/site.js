(function(){
'use strict';
var S=document.querySelector('.still'),W=document.querySelector('.world'),card=document.querySelector('.card'),calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
/* where each thing stands on the table, in metres on the picture plane, and what it usually means */
var F={
 ice:{u:-.0804,v:.0944,w:.085,h:.15,t:'Cold makes it zing.',y:'Usually a worn spot near the gum, or a small cavity that has reached the live part of the tooth.',f:'We find the exact tooth with a puff of air and one X-ray. Often it takes a sealing varnish, sometimes a small filling.',c:'Varnish $45. Filling from $190.'},
 cake:{u:.0739,v:.0656,w:.17,h:.095,t:'Sweet makes it ache.',y:'Sugar only hurts where something is open: a cavity, or an old filling with a gap at the edge.',f:'We clean it out and close it, in the same visit if it is small. You can eat dinner on it.',c:'Filling from $190.'},
 apple:{u:.0872,v:-.0275,w:.11,h:.11,t:'You cut it up instead of biting it.',y:'A front tooth is chipped, loose or cracked, and you have learned to work around it.',f:'A chip is built up again in about an hour, matched to the tooth next to it. A deep crack may need a crown.',c:'Bonding from $280. Crown from $1,150.'},
 tea:{u:-.0933,v:-.0339,w:.14,h:.115,t:'The tea stayed on your teeth.',y:'Tea, coffee and red wine settle into the surface. It is color, not damage.',f:'A proper cleaning takes off more than you expect. If you want to go lighter, we make trays you wear at home for two weeks.',c:'Cleaning $110. Whitening $320.'}};
var U0=-.56,V1=.54,R=.105,view,open=null,seen={};
var cur={x:0,y:0,s:1},to={x:0,y:0,s:1},vel={x:0,y:0,s:0},look={x:0,y:0};
function place(){view=lay();var k=view.k;
 document.querySelectorAll('.food').forEach(function(b){var f=F[b.dataset.k];b.style.cssText='left:'+(f.u-f.w/2-U0)*k+'px;top:'+(V1-f.v-f.h/2)*k+'px;width:'+f.w*k+'px;height:'+f.h*k+'px';b.classList.toggle('done',!!seen[b.dataset.k])});
 document.querySelectorAll('.patch').forEach(function(p){var f=F[p.dataset.k];p.style.left=(f.u-R-U0)*k+'px';p.style.top=(V1-f.v-R)*k+'px';p.style.width=p.style.height=2*R*k+'px'});
 var st=document.querySelector('.steam');st.style.cssText='left:'+(-.0933-.07-U0)*k+'px;top:'+(V1-.215)*k+'px;width:'+.14*k+'px;height:'+.215*k+'px';
 W.classList.add("set");
 aim(open);cur.x=to.x;cur.y=to.y;cur.s=to.s;draw()}
function aim(k){if(!k){to.x=view.x;to.y=view.y;to.s=1;return}var f=F[k],w=S.clientWidth,h=S.clientHeight,phone=getComputedStyle(card).left==='0px';
 var px=(f.u-U0)*view.k,py=(V1-f.v)*view.k,s=phone?Math.min(2.3,w*.86/(R*1.5*view.k)):Math.min(2.6,h*.86/(R*1.75*view.k));
 to.s=s;to.x=w*(phone?.5:.70)-px*s;to.y=h*(phone?.3:.53)-py*s;to.x=Math.min(0,Math.max(w-view.pw*s,to.x));to.y=Math.min(0,Math.max(h-view.ph*s,to.y))}
function draw(){W.style.transform='translate3d('+(cur.x+look.x)+'px,'+(cur.y+look.y)+'px,0) scale('+cur.s+')';W.style.setProperty('--un',1/cur.s)}
/* a heavy spring: the camera arrives, it does not jump */
var raf=0,last=0,want={x:0,y:0};function go(){if(!raf){last=performance.now();raf=requestAnimationFrame(step)}}
function step(t){raf=0;var dt=Math.min(.032,(t-last)/1000);last=t;var move=0;
 ['s','x','y'].forEach(function(a){var K=30,C=10.6,d=to[a]-cur[a],n=a==='s'?900:1;vel[a]+=(d*K-vel[a]*C)*dt;cur[a]+=vel[a]*dt;move+=Math.abs(d)*n+Math.abs(vel[a])*n*.1});
 look.x+=(want.x-look.x)*(1-Math.exp(-dt*4));look.y+=(want.y-look.y)*(1-Math.exp(-dt*4));move+=Math.abs(want.x-look.x)+Math.abs(want.y-look.y);draw();if(move>.25)raf=requestAnimationFrame(step)}
/* look around the table with your finger or the mouse */
function limit(v,lo,hi){return Math.max(lo,Math.min(hi,v))}
S.addEventListener('pointermove',function(e){if(calm)return;var r=S.getBoundingClientRect(),m=e.pointerType==='mouse'?18:34,x=((e.clientX-r.left)/r.width-.5)*-2*m,y=((e.clientY-r.top)/r.height-.5)*-m;
 want.x=limit(x,S.clientWidth-view.pw*to.s-to.x,-to.x);want.y=limit(y,S.clientHeight-view.ph*to.s-to.y,-to.y);go()});
S.addEventListener('pointerleave',function(){want.x=want.y=0;go()});

/* three layers of close-ups: the wide ones under everything while you look, and a tight one for each thing you bit, which stays */
function patch(k,i,tight){var id='p'+k+i+(tight?'t':''),p=document.getElementById(id);if(p)return Promise.resolve(p);p=new Image();p.id=id;p.className='patch '+(tight?'tight '+k:'wide');p.dataset.k=k;p.alt='';p.draggable=false;p.src='img/'+k+i+'.webp';var f=F[k],q=view.k;p.style.left=(f.u-R-U0)*q+'px';p.style.top=(V1-f.v-R)*q+'px';p.style.width=p.style.height=2*R*q+'px';W.insertBefore(p,document.querySelector('.steam'));return(p.decode?p.decode():Promise.resolve()).then(function(){return p},function(){return p})}
function fade(p,ms,a){if(calm)ms=0;p.animate([{opacity:getComputedStyle(p).opacity},{opacity:a}],{duration:ms,fill:'forwards',easing:'ease-out'})}
var from;
function show(k){from=document.activeElement;open=k;S.classList.add('zoomed');want.x=want.y=0;aim(k);if(calm){cur.x=to.x;cur.y=to.y;cur.s=to.s;draw()}else go();
 var f=F[k];card.querySelector('h2').textContent=f.t;card.querySelector('.why').textContent=f.y;card.querySelector('.fix').textContent=f.f;card.querySelector('.cost').textContent=f.c;card.hidden=true;void card.offsetWidth;card.hidden=false;card.focus({preventScroll:true});
 if(!seen[k])patch(k,0).then(function(p){if(open===k)fade(p,420,1)});
 Promise.all([patch(k,1),patch(k,1,true)]).then(function(ps){setTimeout(function(){if(open!==k)return;var bite=k==='apple'||k==='cake',ms=seen[k]?420:bite?90:900;ps.forEach(function(p){fade(p,ms,1)});if(k==='tea')hot=0;if(bite&&!calm&&!seen[k]){vel.x+=(Math.random()<.5?-1:1)*46;vel.y+=88;go()}seen[k]=1;document.querySelector('.food[data-k='+k+']').classList.add('done')},calm||seen[k]?0:1050)})}
function back(){document.querySelectorAll('.patch.wide').forEach(function(p){if(+getComputedStyle(p).opacity>0)fade(p,500,0)});open=null;S.classList.remove('zoomed');card.hidden=true;aim(null);if(calm){cur.x=to.x;cur.y=to.y;cur.s=to.s;draw()}else go();var n=Object.keys(seen).length;if(n===4){document.querySelector('.say h1').textContent='That\u2019s breakfast back.';document.querySelector('.say p').textContent='All four are common, and a dentist sees them every day.'}if(from&&from.focus)from.focus({preventScroll:true})}
document.querySelectorAll('.food').forEach(function(b){b.type='button';b.onclick=function(){show(b.dataset.k)}});
document.querySelector('.back').onclick=back;addEventListener('keydown',function(e){if(e.key==='Escape'&&open)back()});
addEventListener('resize',place);place();
addEventListener('load',function(){setTimeout(function(){var ks=Object.keys(F),i=0;(function n(){if(i<8){var k=ks[i>>1],j=i&1;i++;patch(k,j).then(n)}else ks.forEach(function(k){patch(k,1,true)})})()},600)});

/* steam off the tea, until you drink it */
var hot=1;(function(){var c=document.querySelector('.steam');if(calm)return;var g,u,on=false,id=0;
 function start(){try{g=c.getContext('webgl',{alpha:true,premultipliedAlpha:true,antialias:false});if(!g)return;
 var sh=function(t,s){var x=g.createShader(t);g.shaderSource(x,s);g.compileShader(x);if(!g.getShaderParameter(x,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(x));return x},p=g.createProgram();
 g.attachShader(p,sh(g.VERTEX_SHADER,'attribute vec2 a;varying vec2 v;void main(){v=a*.5+.5;gl_Position=vec4(a,0.,1.);}'));
 g.attachShader(p,sh(g.FRAGMENT_SHADER,'precision highp float;varying vec2 v;uniform float T,H;float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}float b(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.;a*=.5;}return s;}void main(){vec2 d=vec2((v.x-.5)*.66,v.y);float w=.075+.13*d.y;float s=b(vec2(d.x*5.,d.y*2.6-T*.3));float x=d.x+(s-.5)*(.12+d.y*.42);float k=exp(-x*x/(w*w))*smoothstep(.36,.84,b(vec2(d.x*8.+s*1.5,d.y*3.4-T*.42)+4.)+.12)*smoothstep(0.,.2,d.y)*pow(1.-d.y,1.3)*.62*H;gl_FragColor=vec4(vec3(1.,.97,.92)*k,k);}'));
 g.linkProgram(p);g.useProgram(p);g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(0);g.bindAttribLocation(p,0,'a');var l=g.getAttribLocation(p,'a');g.enableVertexAttribArray(l);g.vertexAttribPointer(l,2,g.FLOAT,false,0,0);u={T:g.getUniformLocation(p,'T'),H:g.getUniformLocation(p,'H')}}catch(e){g=null}}
 var heat=1;function fr(t){id=0;if(!on||!g)return;var w=Math.min(420,c.clientWidth*1.3|0),q=Math.min(640,c.clientHeight*1.3|0);if(c.width!==w||c.height!==q){c.width=w;c.height=q;g.viewport(0,0,w,q)}heat+=(hot-heat)*.03;g.uniform1f(u.T,t/1000);g.uniform1f(u.H,heat);g.drawArrays(g.TRIANGLES,0,3);if(heat>.01||hot)id=requestAnimationFrame(fr)}
 addEventListener('load',function(){new IntersectionObserver(function(e){on=e[0].isIntersecting;if(on){if(!g)start();if(!id)id=requestAnimationFrame(fr)}}).observe(c)})})();

var line=document.querySelector('.said');document.querySelectorAll('.when button').forEach(function(b,i,all){b.setAttribute('aria-pressed','false');b.onclick=function(){all.forEach(function(z){z.setAttribute('aria-pressed',z===b)});line.textContent='Say: \u201cI\u2019d like a first visit, '+b.dataset.w+'.\u201d'}});
/* the bar at the thumb is glass over the picture and solid over words */
new IntersectionObserver(function(e){document.querySelector('.thumb').classList.toggle('solid',!e[0].isIntersecting)},{rootMargin:'-90% 0px 0px 0px'}).observe(document.querySelector('.still'));
})();
