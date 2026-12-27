(function(){var U0=-.56,U1=.42,V0=-.30,V1=.54;window.tableView=function(w,h){var a=w/h,W,H,u,v;
if(a<.95){H=Math.min(.82,.415/a);W=H*a;if(W>.6){W=.6;H=W/a}u=-.003-W/2;v=Math.max(V0,.085-H*.5);if(v+H>V1)v=V1-H}
else{W=Math.min(.94,.60*a);H=W/a;if(H>.8){H=.8;W=H*a}u=Math.max(U0,U1-W-.015);v=Math.max(V0,.052-H/2)}
return{u:u,v:v,W:W,H:H,k:w/W,x:(U0-u)*w/W,y:-(V1-(v+H))*w/W,pw:(U1-U0)*w/W,ph:(V1-V0)*w/W}};
window.lay=function(){var s=document.documentElement.style,e=document.querySelector('.still'),v=tableView(e?e.clientWidth:innerWidth,e?e.clientHeight:innerHeight);
s.setProperty('--pw',v.pw+'px');s.setProperty('--ph',v.ph+'px');s.setProperty('--px',v.x+'px');s.setProperty('--py',v.y+'px');return v};lay()})()