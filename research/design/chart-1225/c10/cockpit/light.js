/* The cockpit, part 2: the room. Raw WebGL2. The sharp picture (part 3 and 4) is also the lamp: a small copy of it is blurred and lights the
   frame, the dashboard and the bezels, and glows behind itself. World units are CSS pixels. */
(function (G) {
  'use strict';
  const VS = `#version 300 es
  in vec2 a; out vec2 uv; void main(){ uv=a*.5+.5; gl_Position=vec4(a,0.,1.); }`;
  const BL = `#version 300 es
  precision mediump float; in vec2 uv; out vec4 o; uniform sampler2D s; uniform vec2 d;
  void main(){ vec3 c=texture(s,uv).rgb*.227; c+=(texture(s,uv+d*1.3846).rgb+texture(s,uv-d*1.3846).rgb)*.316; c+=(texture(s,uv+d*3.2308).rgb+texture(s,uv-d*3.2308).rgb)*.0703; o=vec4(c,1.); }`;
  const FS = `#version 300 es
  precision highp float; in vec2 uv; out vec4 o;
  uniform vec2 R; uniform vec4 S; uniform float bow, crest, dim; uniform sampler2D b1, b2; uniform vec4 I[8]; uniform vec2 J[8]; uniform float dpr; uniform vec2 N[4];
  float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
  float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
  float box(vec2 p, vec2 b, float r){ vec2 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }
  // the windshield: S = x0,y0,x1,y1; both long edges bow up in the middle
  float shield(vec2 p){ vec2 c=(S.xy+S.zw)*.5, h=(S.zw-S.xy)*.5; float u=(p.x-c.x)/h.x; p.y+=bow*(1.-u*u); h.x-=2.+max(0.,p.y-c.y)*.035; return box(p-c,h,min(46.,h.y*.2)); }
  float inst(vec2 p, out float al){ float d=1e4; al=1.; for(int i=0;i<8;i++){ if(J[i].y<.01) continue; float q=box(p-I[i].xy,I[i].zw,J[i].x); if(q<d){ d=q; al=J[i].y; } } return d; }
  vec3 L1(vec2 p){ return texture(b1,vec2(p.x/R.x,1.-p.y/R.y)).rgb; }
  vec3 L2(vec2 p){ return texture(b2,vec2(p.x/R.x,1.-p.y/R.y)).rgb; }
  void main(){
    vec2 p=vec2(uv.x,1.-uv.y)*R; float e=.7, al, al2; float dS=shield(p), dI=inst(p,al);
    vec2 gS=vec2(shield(p+vec2(e,0))-dS, shield(p+vec2(0,e))-dS)/e, gI=vec2(inst(p+vec2(e,0),al2)-dI, inst(p+vec2(0,e),al2)-dI)/e;
    float aa=1./dpr; vec3 g1=L1(p), g2=L2(p), c;
    float u=(p.x-R.x*.5)/(R.x*.5);
    // outside glass
    float v=clamp((p.y-S.y)/(S.w-S.y),0.,1.);
    vec3 glass=mix(vec3(.004,.007,.013),vec3(.010,.019,.032),smoothstep(.1,1.,v));
    glass+=vec3(.010,.018,.028)*exp(-pow((dS+3.)/9.,2.))                         // light caught in the thickness of the pane
          +vec3(.008,.013,.02)*smoothstep(.35,0.,abs(fract((p.x*.72+p.y)/R.x*.62-.28)-.5)-.16)*(1.-v)*.7;
    glass+=g1*.42+g2*.55;
    glass+=L2(vec2(p.x,S.w+(S.w-p.y)*.55+20.))*.10*v;                             // the dashboard's own light on the pane
    // frame and dashboard: one body, lit by the picture
    float yc=crest-bow*(1.-u*u);                                                   // where the dashboard rolls over
    float dash=p.y-yc;
    float fw=clamp(dS/11.,0.,1.); float prof=sin(fw*3.14159);
    float grain=vn(p*2.2)*.6+vn(p*5.1)*.4;
    vec3 n=normalize(vec3(gS*(1.-2.*fw)*1.35+(grain-.5)*.10,1.));
    vec3 toL=L2(p-gS*(14.+dS*1.2));
    vec3 body=vec3(.12,.138,.165)*(.55+.45*grain);
    vec3 fr=body*(.35+.65*clamp(dot(n,normalize(vec3(-.25,-.75,.55))),0.,1.));
    fr+=toL*(.55*max(0.,dot(n.xy,-gS))+.12)*exp(-dS*.09);
    fr+=vec3(.30,.38,.47)*pow(clamp(1.-abs(dS-2.2)/1.4,0.,1.),2.)*(.24+.25*max(0.,-gS.y)+length(toL)*.6);     // the inner lip
    if(dash>0.){
      float roll=exp(-dash*.055), rows=vn(p*1.6)*.5+vn(p*3.7)*.5;                  // soft padded top, then a flat matte panel
      vec3 lit=L2(vec2(p.x,yc-14.-dash*1.4));
      vec3 mat=vec3(.088,.101,.122)*(.72+.34*rows);
      float pan=smoothstep(33.,36.,dash);
      fr=mat*(.40+.55*roll+.34*(1.-smoothstep(0.,(R.y-crest)*.9,dash))*pan);
      float st=smoothstep(1.1,.3,abs(dash-7.5))*smoothstep(.62,.5,abs(fract(p.x/9.)-.5)*2.); fr+=(vec3(.10,.12,.15)+lit*.5)*st*.55; fr*=1.-.45*smoothstep(2.2,.8,abs(dash-8.8))*(1.-st);
      fr+=lit*roll*(.42+.25*rows)*1.25;
      fr+=(vec3(.38,.46,.56)*.30+lit*.8)*exp(-pow((dash-1.4)/1.1,2.));
      float ao=smoothstep(0.,20.,dI-6.); fr*=mix(1.,.55+.45*ao,al);
      // bezels: a rounded metal ring around every instrument
      float bw=6.5, t=dI/bw;
      if(dI>-1.&&t<1.){ float s=clamp(t,0.,1.); float a=(s-.5)*2.; vec3 nb=normalize(vec3(gI*a*1.35,1.));
        float k=clamp(dot(nb,normalize(vec3(-.35,-.8,.5))),0.,1.);
        vec3 m=vec3(.17,.195,.23)*(.16+1.05*k*k)+vec3(.7,.8,.9)*pow(k,18.)*.55;
        m+=L2(p-gI*16.)*.55*max(0.,dot(nb.xy,-gI))+L2(p-vec2(0.,46.))*.35*max(0.,-nb.y);
        m*=smoothstep(0.,.14,t)*smoothstep(1.,.86,t); fr=mix(fr,m,al*smoothstep(-aa,aa,dI)); }
    }
    // inside an instrument: black glass, its own glow, one soft reflection at the top
    vec3 dial=vec3(.006,.009,.014)+vec3(.012,.017,.024)*exp(dI*.05)+g1*.40+g2*.26;
    dial+=vec3(.020,.028,.038)*smoothstep(0.,-3.,dI)*exp(dI*.11)*max(0.,-gI.y);
    for(int i=0;i<4;i++){ vec2 q=p-N[i]; float r=length(q); if(r<5.5&&dash>0.){ float k=.5-.5*q.y/4.; vec3 s=vec3(.15,.17,.20)*(.35+k)*smoothstep(4.2,3.6,r); s*=1.-.8*smoothstep(1.,.4,abs(dot(q,vec2(.6,.8)*(i==1||i==2?vec2(-1.,1.):vec2(1.)))))*smoothstep(3.4,3.,r); fr=mix(fr*.4,s,smoothstep(4.4,3.8,r)); } }
    c=mix(glass,fr,smoothstep(-aa,aa,dS));
    c=mix(c,dial,smoothstep(aa,-aa,dI)*al*step(0.,dash));
    c+=(h21(p*dpr)-.5)*.008; o=vec4(max(c,0.)*dim,1.);
  }`;
  class Light {
    constructor(cv) {
      this.cv = cv; const gl = this.gl = cv.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' }); if (!gl) return; this.ok = true;
      const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(x)); return x; };
      const pr = f => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, f)); gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const q = gl.getActiveUniform(p, i).name; u[q.replace('[0]', '')] = gl.getUniformLocation(p, q); } return { p, u }; };
      this.blur = pr(BL); this.main = pr(FS); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      this.small = document.createElement('canvas'); this.sx = this.small.getContext('2d', { alpha: false }); this.src = this._tex(); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      cv.addEventListener('webglcontextlost', e => { e.preventDefault(); this.ok = false; });
    }
    _tex(w, h) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); if (w) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; } return t; }
    size(w, h, dpr) {
      this.W = w; this.H = h; this.dpr = dpr; if (!this.ok) return; const gl = this.gl; this.cv.width = Math.round(w * dpr); this.cv.height = Math.round(h * dpr);
      const a = this.small.width = Math.round(w / 2), b = this.small.height = Math.round(h / 2), c = Math.round(w / 8), d = Math.round(h / 8);
      if (this.B) for (const q of this.B) { gl.deleteTexture(q.t); gl.deleteFramebuffer(q.f); } this.B = [this._tex(a, b), this._tex(a, b), this._tex(c, d), this._tex(c, d)];
    }
    draw(pic, geo) {
      if (!this.ok) return; const gl = this.gl, B = this.B, sx = this.sx; sx.fillStyle = '#000'; sx.fillRect(0, 0, this.small.width, this.small.height); sx.drawImage(pic, 0, 0, this.small.width, this.small.height);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.src); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.small); gl.useProgram(this.blur.p); gl.uniform1i(this.blur.u.s, 0);
      const pass = (s, t, x, y) => { gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.w, t.h); gl.bindTexture(gl.TEXTURE_2D, s); gl.uniform2f(this.blur.u.d, x / t.w, y / t.h); gl.drawArrays(gl.TRIANGLES, 0, 3); };
      pass(this.src, B[0], 1, 0); pass(B[0].t, B[1], 0, 1); pass(B[1].t, B[0], 1.6, 0); pass(B[0].t, B[1], 0, 1.6);
      pass(B[1].t, B[2], 1, 0); pass(B[2].t, B[3], 0, 1); pass(B[3].t, B[2], 2, 0); pass(B[2].t, B[3], 0, 2);
      const m = this.main; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, this.cv.width, this.cv.height); gl.useProgram(m.p);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, B[3].t); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, B[1].t); gl.uniform1i(m.u.b1, 0); gl.uniform1i(m.u.b2, 1);
      gl.uniform2f(m.u.R, this.W, this.H); gl.uniform4f(m.u.S, geo.S[0], geo.S[1], geo.S[2], geo.S[3]); gl.uniform1f(m.u.bow, geo.bow); gl.uniform1f(m.u.crest, geo.crest); gl.uniform1f(m.u.dim, 1); gl.uniform1f(m.u.dpr, this.dpr); gl.uniform2fv(m.u.N, geo.nuts);
      const I = new Float32Array(32), J = new Float32Array(16); geo.inst.forEach((q, i) => { I.set([q.x + q.w / 2, q.y + q.h / 2, q.w / 2, q.h / 2], i * 4); J.set([q.r, q.ga ?? q.a], i * 2); }); gl.uniform4fv(m.u.I, I); gl.uniform2fv(m.u.J, J);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
  }
  G.Light = Light;
})(window.CP = window.CP || {});
