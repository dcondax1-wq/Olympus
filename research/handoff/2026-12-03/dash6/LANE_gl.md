YOUR LANE: gl = the ONE shared 3D engine (branch dash-gl from origin/dash-frame).
Build nq/x-gl.js (+ x-gl.css): one fixed full-page canvas behind the content, one THREE.WebGLRenderer, and the API every lane uses:
  NQX.gl.ready -> Promise; const v = NQX.gl.view(el, setup) where setup({scene, camera, THREE, el, quality}) returns {update(dt,t), resize(w,h), dispose()}; v.remove().
  Each view renders into el's on-screen rectangle (setScissor/setViewport, transparent), only while visible (IntersectionObserver) and the tab is visible; one rAF loop; DPR <= 2; quality tiers (high/low/off) by a quick GPU/fps probe, low-power mode and prefers-reduced-motion -> 'off' = each view's poster() (2D canvas or CSS) instead.
  NQX.gl.ambient: the page background: a slow deep-space violet nebula + a perspective grid + a faint gold NQ price ribbon (fed from the live price if given), very cheap; pauses when not visible.
  Helpers for lanes: glow material (violet/gold/mint), bloom-ish additive sprites, text sprites (canvas textures), a torus ring gauge, particle burst, ribbon line.
Three.js: the vendored copy (find it: jarvis/three.module.min.js or nq/vendor); load it lazily after first paint.
Publish the API + nq/lab-gl.html (demo of 3 views + ambient) by 11:15 ET, message every 3D lane (brain, ports, accounts, market, perf, system, frame) the API in 10 lines, then harden: context-loss recovery, iOS Safari 16 quirks, memory, 55+ fps at 4x throttle. Test: exactly 1 WebGL context with 5 views mounted; views off screen don't render; poster mode with WebGL disabled.

Start now. First message the lead your plan in 5 lines.