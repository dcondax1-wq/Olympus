const { chromium } = require('playwright');
const variants = [
  ['default', []],
  ['unsafe-swiftshader', ['--enable-unsafe-swiftshader']],
  ['angle-swiftshader', ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']],
  ['enable-gpu-ignore-blocklist', ['--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']],
];
(async () => {
  for (const [name, args] of variants) {
    const b = await chromium.launch({ args });
    const p = await b.newPage();
    await p.setContent('<html><body style="margin:0;background:#000"><canvas id=c width=300 height=150></canvas></body></html>');
    const r = await p.evaluate(async () => {
      const out = { ua: navigator.userAgent.replace(/\s+/g,' '), hc: navigator.hardwareConcurrency, dm: navigator.deviceMemory };
      for (const kind of ['webgl2', 'webgl']) {
        const c = document.createElement('canvas');
        const gl = c.getContext(kind);
        if (!gl) { out[kind] = null; continue; }
        const ext = gl.getExtension('WEBGL_debug_renderer_info');
        out[kind] = { renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER), vendor: ext ? gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR), maxTex: gl.getParameter(gl.MAX_TEXTURE_SIZE) };
      }
      // rAF fps over 3 s on a blank page
      const t0 = performance.now(); let n = 0;
      await new Promise(res => { function f(t) { n++; if (t - t0 < 3000) requestAnimationFrame(f); else res(); } requestAnimationFrame(f); });
      out.blankFps = +(n / ((performance.now() - t0) / 1000)).toFixed(1);
      // rAF fps while drawing a simple webgl clear+triangle full-screen 1170x2532 (iPhone 14 native res)
      const c = document.createElement('canvas'); c.width = 1170; c.height = 2532; document.body.appendChild(c);
      const gl = c.getContext('webgl');
      if (gl) {
        let m = 0; const s0 = performance.now();
        await new Promise(res => { function f(t) { m++; gl.clearColor(Math.random(), 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); if (t - s0 < 3000) requestAnimationFrame(f); else res(); } requestAnimationFrame(f); });
        out.glClearFps_1170x2532 = +(m / ((performance.now() - s0) / 1000)).toFixed(1);
      }
      return out;
    });
    console.log(name, JSON.stringify(r));
    await b.close();
  }
})();
