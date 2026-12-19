/* OLYMPUS AMBIENT 3D (night-fx3d 2026-12-07): the "nebula" ambient layer a page switches on with one attribute:
 *     <body data-fx-ambient="nebula">          (olympus/btn3d.js loads this file on idle; "field" loads atmos3d.js instead)
 * One fixed WebGL canvas behind the content: a slowly turning violet / gold nebula (domain-warped noise) with twinkling stars and a
 * light parallax on scroll / pointer. Raw WebGL 1, no three.js, one draw call (a full-screen triangle).
 * Cost: rendered at 0.22-0.45 of the CSS pixels (the nebula is soft, the CSS upscale hides it), 30 fps (20 on low), paused while the
 * tab is hidden or OLYMPUS.covered(); it judges its own frames and drops resolution, then to the still gradient if still slow.
 * Still (CSS gradient, no WebGL): reduced motion, 3D Off, Save-Data, no WebGL, a lost context.
 * API window.OLYMPUS_AMBIENT = { state(), pause(on), stop() } (tests/test_btn3d.py). */
(function () {
  'use strict';
  var W = window, d = document;
  if (W.OLYMPUS_AMBIENT || !d.body) return;
  var B = function () { return W.OLYMPUS_BTN3D; };
  function tier() { try { return B() ? B().tier() : 'high'; } catch (e) { return 'high'; } }
  function saveData() { try { var c = navigator.connection || {}; return !!c.saveData; } catch (e) { return false; } }
  function hidden() { try { if (W.OLYMPUS && W.OLYMPUS.hidden) return W.OLYMPUS.hidden(); } catch (e) { /* no kit */ } return d.hidden; }

  var cv = d.createElement('canvas'); cv.className = 'b3d-amb'; cv.setAttribute('aria-hidden', 'true');
  d.body.insertBefore(cv, d.body.firstChild);
  var st = { mode: 'still', frames: 0, scale: 0, fps: 0, drops: 0, why: '' }, gl = null, prog = null, U = {}, raf = 0, paused = false, last = 0, t0 = 0, win = [];
  var ptr = { x: 0.5, y: 0.4 }, sy = 0;

  function still(why) {
    st.mode = 'still'; st.why = why || st.why;
    if (raf) cancelAnimationFrame(raf); raf = 0;
    cv.width = 1; cv.height = 1; cv.classList.add('b3d-amb-still');   // the CSS gradient shows through a 1 px clear canvas
    if (gl) { try { var ext = gl.getExtension('WEBGL_lose_context'); if (ext) ext.loseContext(); } catch (e) { /* fine */ } gl = null; }
  }

  var VS = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
  var FS = [
    'precision mediump float;uniform vec2 uR;uniform float uT;uniform vec2 uP;uniform float uS;uniform float uO;',
    'float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}',
    'float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}',
    'float fbm(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);for(int i=0;i<5;i++){if(float(i)>=uO)break;v+=a*n(p);p=m*p;a*=.5;}return v;}',
    'void main(){vec2 uv=(gl_FragCoord.xy-.5*uR)/uR.y;',
    ' uv+=(uP-.5)*.06+vec2(0.,uS*.00012);',
    ' float a=uT*.018;mat2 r=mat2(cos(a),-sin(a),sin(a),cos(a));vec2 q=r*uv*1.6;',   // the whole nebula turns slowly
    ' vec2 w=vec2(fbm(q+uT*.03),fbm(q+vec2(5.2,1.3)-uT*.025));float f=fbm(q+2.2*w);',
    ' vec3 c=vec3(0.);',
    ' c+=vec3(.616,.349,.933)*smoothstep(.35,.95,f)*.55;',                            // violet #7a7d80
    ' c+=vec3(.16,.06,.31)*smoothstep(.15,.7,f)*.9;',                                // deep violet
    ' c+=vec3(0.29, 0.69, 0.95)*pow(smoothstep(.62,1.,f*w.x+.15),3.)*.45;',              // gold #4baff1, a few bright folds
    ' c*=1.-.55*length(uv*.8);',
    ' vec2 g=floor(gl_FragCoord.xy/3.);float s=h(g);',                                // stars: sparse, twinkling
    ' c+=vec3(.86,.8,.94)*step(.996,s)*(.5+.5*sin(uT*2.+s*80.));',
    ' gl_FragColor=vec4(c,1.);}'
  ].join('\n');

  function sh(t, s) { var o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return gl.getShaderParameter(o, gl.COMPILE_STATUS) ? o : null; }
  function init() {
    try { gl = cv.getContext('webgl', { alpha: false, antialias: false, depth: false, stencil: false, premultipliedAlpha: false, powerPreference: 'low-power', preserveDrawingBuffer: false }); } catch (e) { gl = null; }
    if (!gl) return false;
    var v = sh(gl.VERTEX_SHADER, VS), f = sh(gl.FRAGMENT_SHADER, FS);
    if (!v || !f) return false;
    prog = gl.createProgram(); gl.attachShader(prog, v); gl.attachShader(prog, f); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return false;
    gl.useProgram(prog);
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    ['uR', 'uT', 'uP', 'uS', 'uO'].forEach(function (k) { U[k] = gl.getUniformLocation(prog, k); });
    cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); still('context lost'); });
    return true;
  }
  function size() {
    var w = Math.max(1, Math.round(innerWidth * st.scale)), h = Math.max(1, Math.round(innerHeight * st.scale));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; gl.viewport(0, 0, w, h); }
  }
  function frame(now) {
    raf = 0;
    if (st.mode !== 'run') return;
    if (paused || hidden()) {                                        // asleep: one cheap check every 0.4 s, no frame drawn
      last = 0; st.asleep = true;
      setTimeout(function () { if (st.mode === 'run' && !raf) raf = requestAnimationFrame(frame); }, 400);
      return;
    }
    st.asleep = false;
    var t = tier(); if (t === 'still') { still('tier still'); return; }
    var gap = t === 'low' ? 50 : 33;
    if (last && now - last < gap - 2) { raf = requestAnimationFrame(frame); return; }
    if (last) {
      win.push(now - last);
      if (win.length >= 45) {
        var m = 0; for (var i = 0; i < win.length; i++) m += win[i]; m /= win.length; win = [];
        st.fps = Math.round(1000 / m);
        if (m > gap * 1.6) {                                         // slow: less resolution, then the still gradient
          st.drops++; st.scale = Math.round(st.scale * 0.72 * 100) / 100;
          if (st.scale < 0.14 || st.drops > 3) { still('slow ' + Math.round(m) + ' ms'); return; }
        }
      }
    }
    last = now; if (!t0) t0 = now;
    size();
    gl.uniform2f(U.uR, cv.width, cv.height); gl.uniform1f(U.uT, (now - t0) / 1000 + 40.0);
    gl.uniform2f(U.uP, ptr.x, ptr.y); gl.uniform1f(U.uS, sy * st.scale); gl.uniform1f(U.uO, t === 'low' ? 3 : t === 'high' ? 4 : 5);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    st.frames++;
    raf = requestAnimationFrame(frame);
  }
  function go() {
    var t = tier();
    if (t === 'still' || saveData()) { still(t === 'still' ? 'tier still' : 'save-data'); return; }
    if (!init()) { still('no webgl'); return; }
    st.mode = 'run'; st.scale = t === 'ultra' ? 0.45 : t === 'high' ? 0.34 : 0.22;
    W.addEventListener('scroll', function () { sy = W.scrollY || 0; }, { passive: true });
    W.addEventListener('pointermove', function (e) { ptr.x = e.clientX / (innerWidth || 1); ptr.y = e.clientY / (innerHeight || 1); }, { passive: true });
    raf = requestAnimationFrame(frame);
  }
  W.OLYMPUS_AMBIENT = {
    state: function () { return JSON.parse(JSON.stringify(st)); },
    pause: function (p) { paused = !!p; },
    stop: function () { still('stopped'); if (cv.parentNode) cv.parentNode.removeChild(cv); W.OLYMPUS_AMBIENT = null; }
  };
  go();
})();
