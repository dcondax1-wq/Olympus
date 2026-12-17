/* The dashboard wall behind a scene: the reference edit's grid of dark data cards (mini bar charts up top, typed key / value cards
 * with a cyan header bar in the middle, a banner, dim cards low down). Every value is passed in by the scene from real data; nothing
 * here invents a number. Each card is a canvas texture on a plane at its own depth (parallax as the camera moves), revealed left to
 * right like data arriving, then a slow scan line runs down it.
 *
 *   const wall = panelWall(ctx, camera, cards, { z0 })   cards = [{ x, y, w, h, z, kind: 'bars'|'kv'|'banner', title, tag, head,
 *                                                          rows: [[key, value, tone]], bars: [{ v, c }], delay, op }]
 *   scene.add(wall.group); wall.update(t); wall.layout() on resize; wall.dispose()
 * x, y, w, h are design pixels on a 390 x 844 phone screen (origin = screen centre, y up); tone = 'up' | 'down' | 'acc' | 'gold' | ''. */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const TONE = { up: '#3ee08f', down: '#ff4d6d', acc: '#38e8ff', gold: '#ffc24a', dim: '#6f8389', '': '#e3eef1' };

export function drawCard(o, k) {
  const S = 2 * k, W = Math.max(8, Math.round(o.w)), Hh = Math.max(8, Math.round(o.h));
  const c = document.createElement('canvas'); c.width = Math.round(W * S); c.height = Math.round(Hh * S);
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle';
  if (o.kind === 'banner') {
    g.fillStyle = 'rgba(4,10,13,.82)'; g.fillRect(0, 0, W, Hh);
    g.strokeStyle = 'rgba(56,232,255,.38)'; g.lineWidth = 1; g.strokeRect(.5, .5, W - 1, Hh - 1);
    g.fillStyle = '#38e8ff'; g.fillRect(6, Hh / 2 - 2, 4, 4);
    g.font = `600 8px ${MONO}`; g.fillStyle = '#d9f6fb'; g.fillText(fit(g, String(o.title || '').toUpperCase(), W - 22), 16, Hh / 2 + .5);
    return c;
  }
  g.fillStyle = 'rgba(5,11,14,.9)'; g.fillRect(0, 0, W, Hh);
  g.strokeStyle = 'rgba(120,200,215,.26)'; g.lineWidth = 1; g.strokeRect(.5, .5, W - 1, Hh - 1);
  let y = 9;
  if (o.head) {                                   /* the reference's filled header bar ("lead.json", "deploy.live") */
    g.fillStyle = o.head; g.fillRect(1, 1, W - 2, 13);
    g.font = `700 7.5px ${MONO}`; g.fillStyle = '#031317'; g.fillText(fit(g, o.title || '', W - 40), 5, 7.8);
    if (o.tag) { g.font = `500 6.5px ${MONO}`; g.textAlign = 'right'; g.fillText(o.tag, W - 5, 7.8); g.textAlign = 'left'; }
    y = 22;
  } else {
    g.font = `600 7px ${MONO}`; g.fillStyle = '#8fe6f2'; g.fillText(fit(g, o.title || '', W - 34), 5, y);
    if (o.tag) { g.font = `500 6px ${MONO}`; g.fillStyle = '#5f777e'; g.textAlign = 'right'; g.fillText(o.tag, W - 5, y); g.textAlign = 'left'; }
    g.fillStyle = 'rgba(120,200,215,.16)'; g.fillRect(4, 15, W - 8, 1); y = 22;
  }
  const lh = o.kind === 'kv' ? 10.5 : 9;
  for (const r of o.rows || []) {
    if (y > Hh - (o.bars ? 26 : 5)) break;
    g.font = `500 7px ${MONO}`; g.fillStyle = '#7f949a'; const kt = fit(g, String(r[0]), W * .46); g.fillText(kt, 5, y);
    const kw = g.measureText(kt).width;                 /* the value gets what the key leaves: never overlapping */
    g.font = `600 7.5px ${MONO}`; g.fillStyle = TONE[r[2] || ''] || TONE['']; g.textAlign = 'right';
    g.fillText(fit(g, String(r[1]), W - 10 - kw - 6), W - 5, y); g.textAlign = 'left'; y += lh;
  }
  if (o.bars && o.bars.length) {                  /* the mini bar chart at the card's foot */
    const n = o.bars.length, x0 = 5, x1 = W - 5, base = Hh - 5, top = Math.max(y - 2, Hh - 30), bw = (x1 - x0) / n;
    const mx = Math.max(1e-9, ...o.bars.map((b) => Math.abs(b.v)));
    g.fillStyle = 'rgba(120,200,215,.12)'; g.fillRect(x0, base, x1 - x0, .7);
    o.bars.forEach((b, i) => {
      const hgt = Math.max(1, (Math.abs(b.v) / mx) * (base - top));
      g.fillStyle = b.c || '#38e8ff'; g.fillRect(x0 + i * bw + bw * .14, base - hgt, Math.max(.8, bw * .72), hgt);
    });
  }
  return c;
}
function fit(g, s, maxW) { if (g.measureText(s).width <= maxW) return s; while (s.length > 1 && g.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s + '…'; }

export function panelWall(ctx, camera, cards, opts = {}) {
  const { THREE } = ctx, group = new THREE.Group(), items = [];
  const k = Math.max(.75, Math.min(1.6, Math.min(ctx.w / 390, ctx.h / 844)));
  for (const o of cards) {
    const tex = new THREE.CanvasTexture(drawCard(o, ctx.lite ? Math.min(k, 1) * .8 : k));
    tex.anisotropy = 4; tex.minFilter = THREE.LinearMipmapLinearFilter;
    const mat = new THREE.ShaderMaterial({
      uniforms: { map: { value: tex }, uReveal: { value: 0 }, uOp: { value: 0 }, uScan: { value: -1 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D map; uniform float uReveal, uOp, uScan; varying vec2 vUv;
        void main(){ vec4 c = texture2D(map, vUv); float vis = step(vUv.x, uReveal);
          float edge = smoothstep(uReveal - .08, uReveal, vUv.x) * vis * step(uReveal, .999);
          float sc = exp(-pow((vUv.y - uScan) * 34., 2.));
          vec3 col = c.rgb + vec3(.22, .8, .95) * (edge * .55 + sc * .1);
          gl_FragColor = vec4(col, c.a * vis * uOp); }`,
      transparent: true, depthWrite: false, depthTest: false,
    });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat); mesh.renderOrder = -10 + (o.z || 0);
    group.add(mesh); items.push({ o, mesh, mat, tex });
  }
  const z0 = opts.z0 != null ? opts.z0 : camera.position.z;
  function layout() {
    const kk = Math.max(.75, Math.min(1.6, Math.min(ctx.w / 390, ctx.h / 844)));
    for (const it of items) {
      const z = it.o.z || -2, vh = 2 * (z0 - z) * Math.tan((camera.fov * Math.PI) / 360), ppu = ctx.h / vh;
      it.mesh.position.set((it.o.x * kk) / ppu, (it.o.y * kk) / ppu, z);
      it.mesh.scale.set((it.o.w * kk) / ppu, (it.o.h * kk) / ppu, 1); it.y0 = it.mesh.position.y;
    }
  }
  layout();
  return {
    group, layout,
    update(t) {
      for (let i = 0; i < items.length; i++) {
        const it = items[i], d = it.o.delay || 0, a = Math.max(0, Math.min(1, (t - d) / .5));
        it.mat.uniforms.uReveal.value = 1 - Math.pow(1 - a, 3);
        it.mat.uniforms.uOp.value = (it.o.op != null ? it.o.op : .8) * Math.min(1, a * 2.5);
        const per = 3.4 + (i % 3) * .7, ph = ((t - d - .6 + i * .37) % per) / per;
        it.mat.uniforms.uScan.value = t > d + .6 ? 1.15 - ph * 1.3 : -1;
        it.mesh.position.y = it.y0 + Math.sin(t * .6 + i * 1.7) * .012;
      }
    },
    dispose() { for (const it of items) { it.tex.dispose(); it.mat.dispose(); it.mesh.geometry.dispose(); } },
  };
}
