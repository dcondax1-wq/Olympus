/* The heat wall, part 2: the wall itself. Raw WebGL2, one picture, one shader. Every brick is read straight from the numbers in model.js:
   texture A = one bar per line, one 2-point price per pixel: [this bar, this bar bought minus sold, the day so far, the day so far bought minus sold].
   texture B = the same day-so-far, softened over price, only for the glow around a shelf. */
(function (G) {
  'use strict';
  const VS = `#version 300 es
  void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0,1); }`;
  const FS = `#version 300 es
  precision highp float; precision highp int; precision highp sampler2D;
  uniform sampler2D A,B; uniform vec2 px; uniform vec4 view;   /* first bar, bars per px, bottom row, rows per px */
  uniform vec4 box;                                             /* left, top, right, bottom of the wall in css px */
  uniform float dpr, now, ref, cref, flash, val0, val1, ray, lean, peak, sides; uniform ivec2 size; uniform float dim;
  out vec4 o;
  vec4 T(int c,int r){ if(r<0||r>=size.x||c<0) return vec4(0); return texelFetch(A,ivec2(r,min(c,size.y-1)),0); }
  vec3 ramp(float h,float s){
    h=clamp(h,0.,1.25);
    vec3 a=mix(vec3(.004,.007,.018),vec3(.016,.045,.145),smoothstep(0.,.18,h)); a=mix(a,vec3(.035,.17,.46),smoothstep(.12,.42,h)); a=mix(a,vec3(.16,.50,.90),smoothstep(.38,.74,h)); a=mix(a,vec3(.72,.93,1.),smoothstep(.72,1.12,h));
    vec3 b=mix(vec3(.006,.005,.018),vec3(.055,.022,.15),smoothstep(0.,.18,h)); b=mix(b,vec3(.20,.09,.50),smoothstep(.12,.42,h)); b=mix(b,vec3(.50,.32,.95),smoothstep(.38,.74,h)); b=mix(b,vec3(.90,.84,1.),smoothstep(.72,1.12,h));
    return mix(a,b,smoothstep(-.25,.75,-s)); }
  void main(){
    vec2 q=vec2(gl_FragCoord.x,px.y-gl_FragCoord.y)/dpr;
    float u=view.x+(q.x)*view.y, v=view.z+(box.w-q.y)*view.w;
    float cw=1./view.y, rh=1./view.w; int c=int(floor(u)), r=int(floor(v)); float fu=fract(u), fv=fract(v);
    bool fut=u>=now; int nc=int(floor(now-1e-4)); float fresh=0., side=0., tot=0., cell=0., cd=0.; vec4 g=vec4(0);
    /* over price: a soft box as tall as one css px, so no line is lost when rows get thin */
    float hw=max(.5*view.w,.02); for(int k=-1;k<=1;k++){ int rr=int(floor(v+float(k)*hw*.66)); vec4 b=T(fut?nc:c,rr), a=fut?b:T(c-1,rr); float w=fut||c==nc?1.:fu; tot+=mix(a.z,b.z,w)/3.; side+=mix(a.w,b.w,w)/3.; if(!fut){ cell+=b.x/3.; cd+=b.y/3.; } }
    vec4 bl=texture(B,vec2((v)/float(size.x),(float(fut?nc:c)+(fut?.5:fu))/float(size.y)));
    float h=pow(tot/ref,.82), s=clamp(side/max(tot,1.)*7.,-1.,1.);
    float near=smoothstep(52.,92.,cw);                       /* leaning in: the bar's own bricks take over */
    float air=fut?0.:exp(-(now-1.-float(c))/7.);
    vec3 col=ramp(h*mix(1.,.34,near)*(fut?.66:1.),s);
    col+=ramp(min(bl.x/ref*.9,1.),clamp(bl.y/max(bl.x,1.)*7.,-1.,1.))*.22*(1.-near);
    if(!fut){
      float ch=cell/cref, cs=clamp(cd/max(cell,1.)*4.,-1.,1.);
      col+=ramp(clamp(ch*.62,0.,.8),cs)*(.16+.75*air)*(1.-near);              /* fresh trades are hottest, then cool into the shelf */
      col+=vec3(.75,.9,1.)*air*air*min(ch,1.)*.10*(1.-near);
      if(near>0.){ float x=fu*cw, spine=15., mid=(cw+spine)*.5; float gap=smoothstep(0.,1.,x-spine)*smoothstep(0.,1.,cw-3.-x)*smoothstep(.0,1.,abs(x-mid)-1.);
        float bo=(cell+cd)*.5, so=(cell-cd)*.5; bool R=x>mid; float amt=sides>.5?(R?bo:so)*2.:cell; float hh=clamp(amt/cref,0.,1.4);
        float lead=R?bo/max(so,1.):so/max(bo,1.);
        vec3 k=ramp(.09+hh*.31,sides>.5?(R?1.:-1.):0.)*step(.5,cell); if(sides>.5&&lead>=3.&&amt>cref*.12) k+=(R?vec3(.03,.12,.16):vec3(.11,.06,.18));
        col=mix(col,col*.7+k*gap,near); }
    } else {
      /* the shelves shine on into the empty side: as long as the volume at that price */
      float x=(u-now)*cw, len=ray*min(tot/peak,1.); float m=smoothstep(len,len-22.,x); bool in_=v>=val0&&v<val1;
      col=col*(.07+.93*m*(in_?1.:.6)); col+=ramp(.8,s)*exp(-abs(x-len)*1.3)*step(2.,len)*(in_?.5:.25);
    }
    /* bricks: a dark joint between two prices once there is room for it, a little light on the upper edge */
    float j=smoothstep(3.2,7.,rh); if(j>0.){ float d=min(fv,1.-fv)*rh; col*=mix(1.,.42+.58*smoothstep(.1,1.1,d),j); col+=col*.30*j*smoothstep(1.6,.4,(1.-fv)*rh)*(1.-near*.6); }
    float jc=smoothstep(7.,16.,cw); if(jc>0.&&!fut){ float d=min(fu,1.-fu)*cw; col*=mix(1.,.72+.28*smoothstep(0.,.9,d),jc); }
    /* the front of the wall: where new trades land */
    float e=(u-now)*cw; col+=vec3(.55,.80,1.)*exp(-abs(e)*.10)*min(bl.x/ref,1.)*.10;
    col*=1.+flash*exp(-abs(e)*.03)*.5;
    float top=smoothstep(box.y-46.,box.y+26.,q.y), bot=1.-smoothstep(box.w-10.,box.w+3.,q.y), rgt=1.-.86*smoothstep(box.z-26.,box.z+6.,q.x); col*=top*bot*rgt*dim*step(box.x-1.,q.x);
    float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453); o=vec4(col+(n-.5)/255.,1.); }`;
  class Wall {
    constructor(cv) {
      this.cv = cv; this.a = this.b = null; const g = this.g = cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: /still|dbg/.test(location.search) }); if (!g) return;
      const sh = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x)); return x; };
      const p = this.p = g.createProgram(); g.attachShader(p, sh(g.VERTEX_SHADER, VS)); g.attachShader(p, sh(g.FRAGMENT_SHADER, FS)); g.linkProgram(p); g.useProgram(p); this.u = new Proxy({}, { get: (o, k) => k in o ? o[k] : o[k] = g.getUniformLocation(p, k) }); g.bindVertexArray(g.createVertexArray());
    }
    load(D) {
      const g = this.g, N = D.rows, C = D.cols; this.D = D; this.N = N; this.C = C; if (!g) return; for (const t of [this.a, this.b]) if (t) g.deleteTexture(t);
      const all = this.all = new Float32Array(N * C * 4); for (let i = 0; i < N * C; i++) { all[i * 4] = D.cT[i]; all[i * 4 + 1] = D.cD[i]; all[i * 4 + 2] = D.uT[i]; all[i * 4 + 3] = D.uD[i]; }
      const bl = this.bl = new Float32Array(N * C * 2); for (let c = 0; c < C; c++) this._soft(D.uT.subarray(c * N, c * N + N), D.uD.subarray(c * N, c * N + N), bl.subarray(c * N * 2, c * N * 2 + N * 2));
      const tex = (u, i, f, d, l) => { const t = g.createTexture(); g.activeTexture(g.TEXTURE0 + u); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, i, N, C, 0, f, g.FLOAT, d); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, l ? g.LINEAR : g.NEAREST); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); return t; };
      g.pixelStorei(g.UNPACK_ALIGNMENT, 1); this.a = tex(0, g.RGBA32F, g.RGBA, all, false); this.b = tex(1, g.RG16F, g.RG, bl, true); g.uniform1i(this.u.A, 0); g.uniform1i(this.u.B, 1); this.dirty = -1; this.line = new Float32Array(N * 4); this.soft = new Float32Array(N * 2);
    }
    _soft(t, d, out) { const N = t.length, R = 9; let a = 0, b = 0; const x = new Float32Array(N), y = new Float32Array(N); for (let k = 0; k < R; k++) { a += t[k] || 0; b += d[k] || 0; } for (let r = 0; r < N; r++) { x[r] = a / (2 * R - 1); y[r] = b / (2 * R - 1); a += (t[r + R] || 0) - (t[r - R + 1] || 0); b += (d[r + R] || 0) - (d[r - R + 1] || 0); }
      a = b = 0; for (let k = 0; k < R; k++) { a += x[k] || 0; b += y[k] || 0; } for (let r = 0; r < N; r++) { out[r * 2] = a / (2 * R - 1); out[r * 2 + 1] = b / (2 * R - 1); a += (x[r + R] || 0) - (x[r - R + 1] || 0); b += (y[r + R] || 0) - (y[r - R + 1] || 0); } }
    _put(c, a, b) { const g = this.g, N = this.N; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, this.a); g.texSubImage2D(g.TEXTURE_2D, 0, 0, c, N, 1, g.RGBA, g.FLOAT, a); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, this.b); g.texSubImage2D(g.TEXTURE_2D, 0, 0, c, N, 1, g.RG, g.FLOAT, b); }
    /* the bar that is forming is written over its own line; when it closes the recorded line comes back */
    form(S) {
      if (!this.g) return; const N = this.N, D = this.D, c = S.form ? S.n : -1; if (this.dirty >= 0 && this.dirty !== c) { const k = this.dirty; this._put(k, this.all.subarray(k * N * 4, (k + 1) * N * 4), this.bl.subarray(k * N * 2, (k + 1) * N * 2)); } this.dirty = c; if (c < 0) return;
      const L = this.line, t = new Float32Array(N), d = new Float32Array(N); for (let r = 0; r < N; r++) { const k = (c - 1) * N + r; t[r] = (c ? D.uT[k] : 0) + D._form[r]; d[r] = c ? D.uD[k] : 0; L[r * 4] = D._form[r]; L[r * 4 + 1] = 0; L[r * 4 + 2] = t[r]; L[r * 4 + 3] = d[r]; } this._soft(t, d, this.soft); this._put(c, L, this.soft);
    }
    draw(q) {
      const g = this.g, u = this.u, cv = this.cv; if (!g) return; g.viewport(0, 0, cv.width, cv.height); g.uniform2f(u.px, cv.width, cv.height); g.uniform1f(u.dpr, q.dpr); g.uniform4f(u.view, ...q.view); g.uniform4f(u.box, ...q.box); g.uniform2i(u.size, this.N, this.C);
      for (const k of ['now', 'ref', 'cref', 'flash', 'val0', 'val1', 'ray', 'lean', 'peak', 'sides', 'dim']) g.uniform1f(u[k], q[k]); g.drawArrays(g.TRIANGLES, 0, 3);
    }
  }
  G.Wall = Wall;
})(window.HEAT = window.HEAT || {});
