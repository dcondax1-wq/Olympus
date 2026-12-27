(function(){var d=document,r=d.documentElement,t=d.getElementById('theme');
function lab(){var k=r.dataset.theme==='dark';t.textContent=k?'Light':'Dark';t.setAttribute('aria-label','Switch to '+(k?'light':'dark')+' mode');d.querySelector('meta[name=theme-color]').content=k?'#000000':'#ffffff'}lab();
t.onclick=function(){r.dataset.theme=r.dataset.theme==='dark'?'light':'dark';try{localStorage.setItem('ren.theme',r.dataset.theme)}catch(e){}lab()};
[].forEach.call(d.querySelectorAll('.pick'),function(b){b.onclick=function(){var s='Agency name: '+b.dataset.n+' ('+b.dataset.d+')',m=b.parentNode.querySelector('.msg');function no(){m.textContent='Send Claude this: '+s}
try{navigator.clipboard.writeText(s).then(function(){m.textContent='Copied. Paste it to Claude.'},no)}catch(e){no()}}});
var L={};[].forEach.call(d.querySelectorAll('.dock a'),function(a){L[a.dataset.to]=a});
if('IntersectionObserver' in window){var o=new IntersectionObserver(function(es){es.forEach(function(x){var a=L[x.target.id];if(x.isIntersecting)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})},{rootMargin:'-49% 0px -50% 0px'});[].forEach.call(d.querySelectorAll('.brand'),function(s){o.observe(s)})}})();
