const { chromium } = require('playwright');
const FS = `precision highp float; uniform vec2 r; uniform float t;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int k=0;k<5;k++){v+=a*n(p);p*=2.;a*=.5;}return v;}
void main(){vec2 uv=gl_FragCoord.xy/r;float v=fbm(uv*4.+t*.2)+fbm(uv*8.-t*.1);gl_FragColor=vec4(v*.6,v*.4,v,1.);}`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  await p.setContent('<body style=margin:0></body>');
  for (const dpr of [1, 2, 3]) {
    const fps = await p.evaluate(async ([dpr, FS]) => {
      document.body.innerHTML = ''; const c = document.createElement('canvas'); c.width = 390 * dpr; c.height = 844 * dpr; c.style.width = '390px'; c.style.height = '844px'; document.body.appendChild(c);
      const gl = c.getContext('webgl'); const sh = (ty, s) => { const o = gl.createShader(ty); gl.shaderSource(o, s); gl.compileShader(o); return o; };
      const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}')); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr); gl.useProgram(pr);
      const bf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      const ur = gl.getUniformLocation(pr, 'r'), ut = gl.getUniformLocation(pr, 't'); gl.uniform2f(ur, c.width, c.height); gl.viewport(0, 0, c.width, c.height);
      let n = 0; const t0 = performance.now();
      await new Promise(res => { function f(t) { n++; gl.uniform1f(ut, t / 1000); gl.drawArrays(gl.TRIANGLES, 0, 3); if (t - t0 < 3000) requestAnimationFrame(f); else res(); } requestAnimationFrame(f); });
      return +(n / ((performance.now() - t0) / 1000)).toFixed(1);
    }, [dpr, FS]);
    console.log('fbm full-screen shader 390x844 @ dpr', dpr, '(' + 390 * dpr + 'x' + 844 * dpr + '):', fps, 'fps');
  }
  await b.close();
})();
