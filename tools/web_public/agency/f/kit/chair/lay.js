/* the poster is laid exactly where the live picture will be, so nothing jumps */
(function(){var X0=-2.8,X1=1.8,Z0=-.6,Z1=2.8;window.shopView=function(w,h){var a=w/h,H,W,z,x;
if(a<.95){H=Math.min(3.4,1.62/a);H=Math.max(H,2.72);W=H*a;x=-W/2;z=H>3.2?Z0:-.55}else{W=4.6;H=W/a;if(H>3.1){H=3.1;W=H*a}x=W>4.5?X0:Math.max(X0,X1-W-.15);z=Math.max(Z0,.96-H/2)}
return{x:x,z:z,W:W,H:H}};
window.layPoster=function(){var s=document.documentElement.style,e=document.querySelector('.still'),w=e?e.clientWidth:innerWidth,h=e?e.clientHeight:innerHeight,v=shopView(w,h),k=w/v.W;
s.setProperty('--pw',(X1-X0)*k+'px');s.setProperty('--ph',(Z1-Z0)*k+'px');s.setProperty('--px',(X0-v.x)*k+'px');s.setProperty('--py',-(Z1-(v.z+v.H))*k+'px')};layPoster();addEventListener('resize',layPoster)})()