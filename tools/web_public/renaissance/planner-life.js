/* THE LIFE IN THE PLANNER'S SKY (owner 2027-01-01: "Nothing really moves unless I make it move ... have like moving parts").
 * wcdawn.js owns the picture and the hours; this file only adds what moves by itself, drawn UNDER the hour marks on the same canvas:
 *   the stars     the picture's own stars twinkle (STARS: where they stand in it), fine ones of ours travel slowly over the planet
 *   the air       a faint veil of light and thin long clouds sliding along the edge, one clear light that runs along it
 *   the sun       three crowns of fine rays turning against each other, cut off by the planet
 *   the ground    the picture's own ground slides with the turning earth (two copies of it melting into each other, so it never ends), the towns glint, clouds drift over
 *   now and then  a shooting star when it is dark, a satellite
 * The big soft things (air, rays, ground, clouds) are pictures drawn once, each an element of its own that the browser slides, turns and fades without the page's
 * script (element.animate: transform and opacity only). The small ones (stars, town lights, the light on the edge, a shooting star) share one
 * canvas under the hours, drawn 25 times a second. Nothing here is information and nothing takes a tap. With his word "still" (renaissance/motion.js) wcdawn.js never loads it. */
const AB = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
/* x, height over the foot (4096ths of the picture) and brightness of its clearest stars, found in hs-planner-*.webp / hs-planner-wide-*.webp; new pictures = new lists */
const STARS = {
  phone: 'BB4b7OBsF6Watx6Ow8J6YFue5Pn0d4eC2m34m9q31i6R3WSib3mAon3-jdB3E5wF3CwYG3JZoY3Xtpl3WTms3cLZ33az0a3FUrB2M3-W2U5tc2vhvz2Nh9o2Ws232wPn72oQll2Q10C2PC2m2fvj-2MNwg2g1pk2Wgyq1TnVm1jxhF1N2tE1Ufrn1g2cn1-PjH1byv41ZKta1Ym3s1NaqW19b6P078cV03roW0gUXc0YkYV09l2L0ngd_0o6Zm0zhg00F9zD0gVsn0oo6U01JaP09ccF0jE-Z00jzUzcJYXzZRlCzygXazb_k-zqBxhzlCyRzmagYzg5uZzhcvwzQSlZzCxd3zcU4dzsvugzyplpzTY8bz8QUezXw5JzhWkvzXXx5yWTzuy67_zyD5wcyXQoXy8sefyQWStyzeehyzST6yluWzygxtey73gcxnLqRxBRoWxxetXx-Rp8x1AxPxpDi9x5OacxVO2TxjUTAxOvmAx9tfMxQWx_w0zbMweMZgw20Vsw3OScweC-WwLXRiwVKpBwxpTVwVKzCwRebuvXOsZviVgfvZ_6Pv-SrSvPQbYv2hv2vdzbLv_UaNvhR8Gvu4gIvxnwFvi85lvSPeAuW0Q5un-2IuVa9RugSxluUIUNuQjvxuowYBucCsFuiqRTuh0mpucLXcuqbpYtIOpWtdKk9tq1qXtbP2Qt0D84ttc0DtM-1ItcsdltBvYmtuhxjtshRRtcVRKtBtegsSfk_sUdYIs_Fbtspw5KsqMRzsOzRKs2b1NsXc0Fs0TUssdrPvsFbW7sJgehsp2sssyquysdArtr_FuGrBR8CrDNfzrzEkmrXDuvrcil_r',
  wide: 'cKvo7-j537ng8A75P0M6794W6Bu7S5cMy75g349520pv58s9H5gVtm48RnE49u-p49d3z4Ylvj4CxvD4o7yW4UdvH41Kzw4zTl14ygth4_Uzr3Toph300123PQ2Q3lvsN3zf9M3eNyJ3Rf3A20Unj2_G2_2dz1023Pim2QXjL1Cy7u1SP8C1LYgl1UJmd1xqki1ct7H1BvwJ0EN1z0OD_U0qA6U0jUjz0owu30hz_W0iqgE0APtdzqMhKzshgAzRksSzM3zCz6miAzEMnuy2Kiny1Tl2ycMtmyaEzvyFcscyXPqWyW1fLy_qvdyBu9Jx7ujExcWfxxHxvexcVjrxXkyTxeQlMxW38Bx3z05xq0rHxO0fwxhx9awJg9Kw1PjvwObdbwKL6UwsEihwFxxAw2q_QvXXcqvft-ivqMm7vczcMvWJzIvHMa_ux8vDu70ZsuCYY2utHdTt5ZcGtQbZGtdscot6TxstR3datRVaxskT0YsIOyIsJbc3sWDvBr5OZFrk0lsrO-02rN-Yarci08rlc0cqZRfNqZDuOqEqZppjwavp25YWpt5Zpp1Ctep8fubpfHtjpIvXDpTUekpSBXupHec3o9FkToq7YQoUaaPoAe07oKz3LnJ4zGnvk7CmGs3KmAirGm1IhHmPpq6lgOqWlzYsSlwrzHlwH5QlyU9FkIZ9YkeUXrkPktljLKXIjcqaNj2ef5jHEY7jdyrCj9H5qj2aZiiMulzi15dbh5rilhjoY7gHzWUgUBZEgQ0l2g0NmOgu7szg593JfN9fJe30Zke3xkWeF7c2eHHlFeKiYOdh0sZdt8rmdfwrgdl8vid3gxDcT67Ac4wxjcxxXHcPr_LcCdgdb4qV9bEWxHbDo0WalMjQaC3WiaItZsav2riZT72RYVWYQYsa1tYjvhsYLv0WYKTxsYKF4gYFBeFYSb0_YbmmQX',
};
const TAU = Math.PI * 2, RAD = Math.PI / 180;
const mix = (a, b, k) => a + (b - a) * k, cut = (x) => Math.max(0, Math.min(1, x)), soft = (a, b, x) => { const k = cut((x - a) / (b - a)); return k * k * (3 - 2 * k); };
const rnd = (s) => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const sheet = (w, h, d) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w * d)); c.height = Math.max(1, Math.round(h * d)); const x = c.getContext('2d'); x.scale(d, d); return [c, x]; };
/** how high the sun stands over the edge at minute m, in degrees: dawnday.py high() */
const C0 = Math.cos((19 + 1 / 3 - 13) / 24 * TAU);
export const sunUp = (m) => { const x = (Math.cos((m / 60 - 13) / 24 * TAU) - C0) / (1 - C0); return x > 0 ? 3.55 * x : -13 * (1 - Math.exp(1.25 * x)); };
/* soft random numbers on a grid (the veil, the clouds) */
const G = new Float32Array(65536); { const r = rnd(41); for (let i = 0; i < 65536; i++) G[i] = r(); }
const grid = (p, q) => G[((q & 255) << 8) | (p & 255)];
const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b); return mix(mix(grid(i, j), grid(i + 1, j), u), mix(grid(i, j + 1), grid(i + 1, j + 1), u), v); };

/** K = wcdawn.js: view = .hs-view, over = the canvas of the hours, edge(m, w, hh, up), footOf(w), minuteAt(x, w), mark(i, w, hh), bead(w, hh), wide(), state() -> S,
 *  words() -> the boxes of the words, in the hero. Returns { words() }: call it when the words or his blocks changed */
export function life(K) {
  let Z = null, W = 0, H = 0, D = 1, t = 0, on = 0, work = null, wait = 0, boxes = [], marks = [], stale = true, seen = true, going = true, raf = 0, rest = 0, last = 0, since = 0, up = -9, day = 0, moving = false, src = null, sx = 0, sy = 0;
  const pad = document.createElement('canvas'), c = pad.getContext('2d'); pad.setAttribute('aria-hidden', 'true'); K.view.insertBefore(pad, K.over);
  let sunM = -1, ground = null, held = 0, was = -1, meteor = null, nextMeteor = 7 + Math.random() * 9, sat = null, nextSat = 5 + Math.random() * 8, run = null, nextRun = .6;

  /* ---------------------------------------------------------------- the pictures, drawn once per width (a few ms per frame until they are all there) */
  function* build(w, d) {
    const u = w / 402, [cx, top] = K.edge(690, w, 0), [x1, y1] = K.edge(1500, w, 0), dx = x1 - cx, dy = y1 - top, R = (dx * dx + dy * dy) / (2 * dy), d2 = Math.min(2, d), r = rnd(7);
    const z = { w, d, u, cx, R, foot: K.footOf(w), hours: K.hours(w), r0: .0317 * w, veil: [], haze: [], ray: [], cloud: [], own: [], fine: [] };
    /* a star, a star with a fine cross, a town's light */
    const dot = (size, stops) => { const [c, x] = sheet(size, size, 3), g = x.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2); for (const [o, a] of stops) g.addColorStop(o, `rgba(232,240,255,${a})`); x.fillStyle = g; x.fillRect(0, 0, size, size); return [c, x]; };
    z.star = dot(8, [[0, 1], [.14, .95], [.26, .34], [.5, .08], [1, 0]])[0];
    { const [c, x] = dot(22, [[0, 1], [.06, .9], [.12, .25], [.3, .05], [1, 0]]); for (const q of [0, 1]) { const g = q ? x.createLinearGradient(0, 0, 0, 22) : x.createLinearGradient(0, 0, 22, 0); g.addColorStop(0, 'rgba(226,236,255,0)'); g.addColorStop(.5, 'rgba(240,245,255,.9)'); g.addColorStop(1, 'rgba(226,236,255,0)'); x.fillStyle = g; if (q) x.fillRect(10.7, 0, .6, 22); else x.fillRect(0, 10.7, 22, .6); } z.flare = c; }
    { const [c, x] = sheet(20, 8, 3); x.scale(1, .4); const g = x.createRadialGradient(10, 10, 0, 10, 10, 10); for (const [o, a] of [[0, 1], [.16, .8], [.34, .2], [1, 0]]) g.addColorStop(o, `rgba(226,236,255,${a})`); x.fillStyle = g; x.fillRect(0, 0, 20, 20); z.town = c; }
    /* a long thin thread, pointed at both ends: white and deep blue (the high clouds seen from the side) */
    const thread = (rgb) => { const [c, x] = sheet(256, 8, 1); for (let i = 0; i < 256; i++) { const k = Math.sin(Math.PI * (i + .5) / 256), hh = 4 * Math.pow(k, .7), g = x.createLinearGradient(0, 4 - hh, 0, 4 + hh); g.addColorStop(0, `rgba(${rgb},0)`); g.addColorStop(.5, `rgba(${rgb},${k * k})`); g.addColorStop(1, `rgba(${rgb},0)`); x.fillStyle = g; x.fillRect(i, 4 - hh, 1, hh * 2); } return c; };
    const white = thread('236,243,255'), deep = thread('38,74,178'); yield;
    /* a picture bent along the edge: half = how far it reaches to both sides, up / down = over and under the edge; turning it round the planet's middle slides it along */
    const bent = (half, up, down, dd) => { const sag = half * half / (2 * R) + 2, [c, x] = sheet(half * 2, up + sag + down, dd); x.translate(half, up + R); return { c, x, half, up, tall: up + sag + down, put(s, h, img, iw, ih) { x.save(); x.rotate(s / R); x.drawImage(img, -iw / 2, -R - h - ih / 2, iw, ih); x.restore(); } }; };
    const v = Math.min(u, 2.3); z.slide = 46 * v; const far = w / 2 + z.slide + 20;
    /* the veil: many fine upright lines of light, as the air glows when you look along it from above */
    const col = (() => { const [c, x] = sheet(2, 128, 1), g = x.createLinearGradient(0, 128, 0, 0); for (const [o, a] of [[0, 0], [.05, .75], [.16, 1], [.45, .42], [1, 0]]) g.addColorStop(o, `rgba(${o < .2 ? '206,224,255' : '132,176,255'},${a})`); x.fillStyle = g; x.fillRect(0, 0, 2, 128); return c; })();
    for (let k = 0; k < 2; k++) {
      const b = bent(far, 128 * v, 4, Math.min(d2, 1.5)), st = 1.5 * Math.sqrt(u); let n = 0;
      for (let s = -far; s < far; s += st) {
        const q = s / u + k * 977 + 3000, env = soft(.36, .78, noise(q / 74, 3 + k) * .7 + noise(q / 27, 9 + k) * .3), fine = Math.pow(noise(q / 2.6, 17 + k), 2) * .7 + noise(q / 9, 23 + k) * .3, tall = v * (34 + 90 * noise(q / 31, 31 + k));
        if (env > .02) { b.x.globalAlpha = env * (.2 + .8 * fine); b.put(s, tall / 2, col, st + .6, tall); } if (!(++n % 90)) yield;
      }
      z.veil.push(b); yield;
    }
    /* the thin clouds over the edge */
    for (let k = 0; k < 2; k++) {
      const b = bent(far, 44 * v, 6, d2), many = Math.round(far / v / 7);
      for (let i = 0; i < many; i++) {   // one wisp = a handful of short threads lying loosely side by side
        const at = mix(-far, far, r()), h = v * (1.5 + 32 * Math.pow(r(), 1.8)), reach = v * mix(14, 62, r()), dark = r() < .5, a = dark ? mix(.1, .26, r()) : mix(.14, .36, r()), lean = mix(-.035, .035, r());
        for (let j = 0, n = 4 + Math.floor(r() * 9); j < n; j++) { const s = mix(-1, 1, r()) * reach; b.x.globalAlpha = a * mix(.3, 1, r()); b.put(at + s, Math.max(1, h + s * lean + v * mix(-1.8, 1.8, r())), dark ? deep : white, v * mix(12, 74, r()), mix(1, 3.4, r()) * Math.sqrt(v)); }
        if (!(i % 8)) yield;
      }
      z.haze.push(b); yield;
    }
    /* the rays: needles of very different length, three crowns */
    for (const [n, a, b, wd, al] of [[150, 1.5, 7.6, .7, .5], [120, 1.4, 5.8, .55, .56], [13, 4.4, 8.2, 8, .1]]) {
      const big = Math.min(z.r0 * 8.2, 420), [c, x] = sheet(big * 2, big * 2, w > 1500 ? 1 : d2), g = x.createRadialGradient(0, 0, z.r0 * .9, 0, 0, big); x.setTransform(c.width / 2 / big, 0, 0, c.width / 2 / big, c.width / 2, c.width / 2);
      g.addColorStop(0, 'rgba(236,243,255,0)'); g.addColorStop(.06, 'rgba(236,243,255,.5)'); g.addColorStop(.2, 'rgba(226,236,255,.58)');   // out of the disc softly, no rim of its own
      g.addColorStop(.5, 'rgba(196,216,255,.2)'); g.addColorStop(1, 'rgba(160,192,255,0)'); x.fillStyle = g;
      for (let i = 0; i < n; i++) {
        const an = (i + r() * .95) / n * TAU, tuft = soft(.25, .75, noise(i / n * 17 + n, n)), len = Math.min(big, z.r0 * mix(a, b, Math.pow(r(), 2.1) * (.3 + .7 * tuft))), hw = wd * mix(.45, 1.25, r()) * Math.sqrt(u), al2 = al * mix(.2, 1, r()) * (.35 + .65 * tuft); x.save(); x.rotate(an);
        for (const [f, q] of [[2.6, .22], [1, 1]]) { x.globalAlpha = al2 * q; x.beginPath(); x.moveTo(z.r0 * .7, -hw * f); x.lineTo(len, 0); x.lineTo(z.r0 * .7, hw * f); x.closePath(); x.fill(); } x.restore(); if (!(i % 24)) yield;
      }
      z.ray.push({ c, big }); yield;
    }
    /* the light that runs along the edge: a bright head, a long thin tail, its shine on the air over it and on the ground under it */
    {
      const L = 150 * Math.min(u, 2.4), sg = Math.min(u, 1.9), b = bent(L, 30 * Math.min(u, 2), 26 * Math.min(u, 2), d2), x = b.x;
      for (let i = 0; i < 90; i++) { const k = i / 89; x.globalAlpha = Math.pow(k, 2.2) * .95; b.put(mix(-L * .96, L * .5, k), .2, white, 30 * u, 2.6 * sg); }
      const shine = (s, h, rx, ry, a, rgb) => { x.save(); x.globalAlpha = 1; x.rotate(s / R); x.translate(0, -R - h); x.scale(1, ry / rx); const g = x.createRadialGradient(0, 0, 0, 0, 0, rx); g.addColorStop(0, `rgba(${rgb},${a})`); g.addColorStop(.35, `rgba(${rgb},${a * .36})`); g.addColorStop(1, `rgba(${rgb},0)`); x.fillStyle = g; x.fillRect(-rx, -rx, rx * 2, rx * 2); x.restore(); };
      shine(L * .34, 3, L * .6, 20 * sg, .34, '190,214,255'); shine(L * .5, 0, 34 * sg, 7 * sg, .7, '232,241,255'); shine(L * .5, 0, 9 * sg, 2.6 * sg, 1, '255,255,255'); z.light = { ...b, head: L * .5 }; yield;
    }
    /* clouds over the ground, in the perspective of a planet seen along its edge: small and dense far away, wide and open near him */
    {
      const ww = w + 2 * z.slide * 1.4, tall = z.foot, q = Math.min(1, 1500 / ww), zz0 = Math.min(1.25, u < 1 ? 1 : 1 + u / 20), pw = Math.round(ww * q), ph = Math.round(tall * q);
      for (let k = 0; k < 2; k++) {
        const c = document.createElement('canvas'); c.width = pw; c.height = ph; const x = c.getContext('2d'), I = x.createImageData(pw, ph), P = I.data;
        for (let j = 0; j < ph; j++) {
          const dd = j / q / v, q1 = 1 / (dd + 9), zz = 260 * q1, row = (j / q - z.hours) / (13 * zz0), fade = soft(2, 15, dd) * (1 - .9 * soft(38, 82, dd)) * (1 - .72 * Math.exp(-row * row));   // thin where the names of the hours stand
          for (let i = 0; i < pw; i++) {
            const X = (i / q - ww / 2) / v * q1 * 2.3 + 120 + k * 90, warp = noise(X * .7, zz * .7 + 7) * 1.5; let a = 0, am = .5, f = 1; let p = X + warp, q2 = zz * 1.5; for (let o = 0; o < 5; o++) { a += am * noise(p * f + o * 7, q2 * f + o * 13); am *= .5; f *= 2.07; const e = p * .8 - q2 * .6; q2 = p * .6 + q2 * .8; p = e; }
            const on = soft(.5, .74, a) * fade, n = (j * pw + i) * 4; P[n] = 196; P[n + 1] = 214; P[n + 2] = 250; P[n + 3] = on * 190;
          }
          if (!(j % 4)) yield;
        }
        x.putImageData(I, 0, 0); z.cloud.push({ c, ww, tall }); yield;
      }
    }
    /* a shooting star: a thin line out of nothing into a point */
    { const [c, x] = sheet(120, 6, 3), g = x.createLinearGradient(0, 0, 118, 0); g.addColorStop(0, 'rgba(170,200,255,0)'); g.addColorStop(.7, 'rgba(206,224,255,.34)'); g.addColorStop(1, 'rgba(255,255,255,1)'); x.fillStyle = g; x.beginPath(); x.moveTo(0, 3); x.lineTo(117, 2.1); x.arc(117, 3, .9, -Math.PI / 2, Math.PI / 2); x.closePath(); x.fill(); z.line = c; }
    /* the picture's stars, and our own fine ones that travel */
    const s = STARS[K.wide() ? 'wide' : 'phone'], tallPic = w * (K.wide() ? 300 : 660) / 402, low = K.wide() ? 132 - w * .188955 : 0, n = (i) => AB.indexOf(s[i]);
    for (let i = 0; i + 4 < s.length; i += 5) z.own.push({ x: (n(i) * 64 + n(i + 1)) / 4095 * w, up: (n(i + 2) * 64 + n(i + 3)) / 4095 * tallPic + low, b: n(i + 4) / 63, f: mix(.9, 3.4, r()), g: mix(.25, .8, r()), p: r() * TAU, q: r() * TAU, k: 1, x4: n(i + 4) > 48 && r() < .16 });
    for (let i = 0; i < 110; i++) z.fine.push({ s: mix(-.58, .58, r()) * w, v: r(), b: mix(.22, .7, Math.pow(r(), 2)), f: mix(.5, 2.2, r()), p: r() * TAU, sp: mix(.9, 1.9, r()) });
    return z;
  }

  /* ---------------------------------------------------------------- the ground: one copy of what the picture shows now, pulled along like a turning planet */
  const shown = (S) => (S.ready && S.vid && S.vid.style.opacity === '1' ? { el: S.vid, m: Math.floor(S.vid.currentTime * 30) * 7.5, ok: !S.vid.seeking && S.vid.readyState > 1, k: 'v' } : { el: S.still, m: (Number(S.still && S.still.dataset.n) || 0) * 60, ok: !!(S.still && S.still.complete && S.still.naturalWidth), k: 's' });
  function take(src, w, hh, d) {
    const top = hh - Z.foot, tall = Math.ceil(Z.foot), from = src.el, [c, x] = sheet(w, tall, d), ew = from.offsetWidth, eh = from.offsetHeight; if (!ew || !eh) return null;
    const pic = (q) => q.drawImage(from, from.offsetLeft, from.offsetTop - top, ew, eh), R = Z.R, side = Z.slide + 6;
    /* its towns: the brightest small points. And a look whether the phone really gave us the frame of a paused film */
    const s = document.createElement('canvas'); s.width = Math.round(w); s.height = tall; const y = s.getContext('2d', { willReadFrequently: true }); let P; try { pic(x); pic(y); P = y.getImageData(0, 0, s.width, tall).data; } catch (e) { return null; }
    const sw = s.width, spots = []; let most = 0;
    for (let j = 9; j < tall - 3; j += 3) for (let i = 4; i < sw - 4; i += 3) {
      let b = 0, bx = 0, by = 0, sum = 0; for (let q = 0; q < 3; q++) for (let p = 0; p < 3; p++) { const n = ((j + q) * sw + i + p) * 4, l = P[n + 3] ? P[n] * .3 + P[n + 1] * .5 + P[n + 2] * .2 : 0; sum += l; if (l > b) { b = l; bx = i + p; by = j + q; } }
      if (b > most) most = b; if (b > 62 && b > sum / 9 * 1.45) spots.push([b, bx, by]);
    }
    if (most < 26) return null;
    const keep = spots.sort((a, b) => b[0] - a[0]).slice(0, 150), many = Math.min(74, keep.length), T = []; for (let i = 0; i < many; i++) { const [b, bx, by] = keep[Math.floor(i * keep.length / many)]; T.push({ x: bx, y: by, b: cut(b / 170), f: mix(.7, 2.9, Math.random()), p: Math.random() * TAU }); }
    /* only what lies under the edge, and melting into the picture itself at both sides */
    x.globalCompositeOperation = 'destination-out'; x.beginPath(); x.moveTo(-2, -4); x.lineTo(w + 2, -4); for (let i = 24; i >= 0; i--) { const X = w * i / 24 + (i === 24 ? 2 : i ? 0 : -2), q = X - Z.cx; x.lineTo(X, R - Math.sqrt(R * R - q * q) + 2.2); } x.closePath(); x.fill();
    for (const [a, b] of [[0, side], [w, w - side]]) { const g = x.createLinearGradient(a, 0, b, 0); g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(Math.min(a, b), 0, side, tall); }
    return { c, tall, towns: T };
  }

  /* ---------------------------------------------------------------- the elements: under the canvas, hung on the planet's edge, so a taller hero moves nothing */
  const el = (t, css, ...kids) => { const e = document.createElement(t); e.style.cssText = 'position:absolute;' + css; e.append(...kids); return e; };
  const SIN = [0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4].map((i) => [i / 4, Math.pow(Math.sin(Math.PI * i / 4), 2)]);
  let box = null, moves = [], tint = [];
  /** slides from one side to the other while it comes and goes; a twin half a turn behind it fills the gap, so it never ends. a(day) = how strong */
  function slide(e, turn, from, to, T, off, a, edge) {
    const set = (day) => SIN.map(([o, k]) => ({ offset: o, transform: `${turn}(${(from + (to - from) * o).toFixed(4)}deg)`, opacity: edge ? Math.min(1, k * 7) * a(day) : k * a(day) }));
    const A = e.animate(set(1), { duration: T * 1000, iterations: Infinity }); A.currentTime = off * T * 1000; moves.push(A); tint.push((day) => A.effect.setKeyframes(set(day))); return A;
  }
  /** a drawn canvas as a still image, n times: the browser slides an image almost for free, a canvas it asks again on every frame */
  async function still(c, n) {
    try { const b = await new Promise((k) => c.toBlob(k)), url = URL.createObjectURL(b), L = []; for (let i = 0; i < n; i++) { const m = new Image(); m.alt = ''; m.decoding = 'async'; m.src = url; L.push(m); } await Promise.all(L.map((m) => m.decode())); URL.revokeObjectURL(url); return L; }
    catch (e) { return Array.from({ length: n }, () => { const k = document.createElement('canvas'); k.width = c.width; k.height = c.height; k.getContext('2d').drawImage(c, 0, 0); return k; }); }
  }
  async function dress(z) { for (const [L, n] of [[z.ray, 1], [z.veil, 2], [z.haze, 2], [z.cloud, 1]]) for (const q of L) q.img = await still(q.c, n); if (z === Z) hang(W); for (const q of [...z.ray, ...z.veil, ...z.haze, ...z.cloud]) q.c = q.img = null; }
  /* a device that measures slow frames (OlyPerf 'fps') gets half of the air, and all of it back when it runs smoothly again */
  let few = false; const thin = () => { if (Z && Z.more) for (const e of Z.more) e.style.display = few ? 'none' : ''; };
  try { window.OlyPerf.on((tier, why) => { few = tier !== 'full' && why === 'fps'; thin(); }, true); } catch (e) { /* all of it */ }
  setTimeout(() => { try { if (window.OlyPerf.stats().median > 40) { few = true; thin(); } } catch (e) { /* all of it */ } }, 12000);   // a small computer is 'lite' from the start and never says 'fps': asked once
  function hang(w) {
    if (box) box.remove(); moves = []; tint = []; was = -1; Z.day = null; const { R, cx, veil, haze, ray, cloud, slide: far } = Z, turn = far / R / RAD;
    const size = (c, x, y, a, b) => { c.style.cssText = `position:absolute;max-width:none;left:${x}px;top:${y}px;width:${a}px;height:${b}px;`; return c; };
    const air = (b, copy, T, off, a, dir) => { const c = size(b.img[copy], cx - b.half, -b.up, b.half * 2, b.tall); c.style.transformOrigin = `${b.half}px ${b.up + R}px`; slide(c, 'rotate', -turn * dir, turn * dir, T, off, a); return c; };
    const pair = (L, copy, T, off, a, dir) => [air(L[0], copy, T, off, a, dir), air(L[1], copy, T, (off + .5) % 1, a, dir)];
    /* the rays stand in a window cut along the edge: the planet hides what is under it */
    Z.sun = el('div', 'left:0;top:0;width:0;height:0;', ...ray.map((q, i) => { const c = size(q.img[0], -q.big, -q.big, q.big * 2, q.big * 2), dir = i === 1 ? -1 : 1; moves.push(c.animate([{ transform: 'rotate(0deg)' }, { transform: `rotate(${360 * dir}deg)` }], { duration: [240, 340, 720][i] * 1000, iterations: Infinity }), c.animate([{ opacity: 1 }, { opacity: .5 }], { duration: [11, 17, 25][i] * 1000, iterations: Infinity, direction: 'alternate', easing: 'ease-in-out' })); return c; }));
    const hole = []; for (let i = 24; i >= 0; i--) { const X = w * i / 24, q = X - cx; hole.push(`${X.toFixed(1)}px ${(1000 + R - Math.sqrt(R * R - q * q)).toFixed(2)}px`); }
    Z.window = el('div', `left:0;top:-1000px;width:${w}px;height:1060px;clip-path:polygon(0 0,${w}px 0,${hole.join(',')});`, el('div', 'left:0;top:1000px;width:0;height:0;', Z.sun));
    Z.land = el('div', 'left:0;top:0;opacity:0;transition:opacity 1.3s linear;'); const sky = (L, T, off) => { const c = size(L.img[0], -(L.ww - w) / 2, 0, L.ww, L.tall), k = Math.atan(far * 1.4 / Z.foot) / RAD; c.style.transformOrigin = '0 0'; slide(c, 'skewX', -k, k, T, off, (day) => mix(.13, .34, day)); return c; };
    Z.more = [...pair(veil, 1, 53, .35, (d) => mix(.42, .17, d), -1), ...pair(haze, 1, 41, .6, (d) => mix(.4, .7, d), 1)]; thin();
    box = el('div', `left:0;top:100%;width:${w}px;height:0;margin-top:${-Z.foot}px;`, ...pair(veil, 0, 37, .1, (d) => mix(.5, .25, d), 1), ...Z.more.slice(0, 2), Z.window, ...pair(haze, 0, 26, .2, (d) => mix(.55, .9, d), 1), ...Z.more.slice(2), Z.land, sky(cloud[0], 24, 0), sky(cloud[1], 24, .5), Z.shade = el('div', 'left:0;top:0;'));
    const all = el('div', 'inset:0;overflow:hidden;pointer-events:none;opacity:0;transition:opacity 1.6s linear;', box); all.setAttribute('aria-hidden', 'true'); all.className = 'pl-life'; box = all; K.view.insertBefore(all, pad); stale = true; all.offsetWidth; all.style.opacity = '1'; going = true; hold();
  }
  /** off screen, in the background, under a film: everything waits */
  function hold() { const go = seen && !(window.HS && window.HS.held()); if (go !== going) { going = go; for (const m of moves) if (go) m.play(); else m.pause(); } if (go) next(); }
  /** the small canvas: 25 pictures a second, like a film, are enough for slow things; in between the page sleeps. A falling star gets every frame. While he drags the hours
   *  only the rays go with the sun on every frame (follow()), nothing else may cost the thumb anything */
  const dragged = () => { const S = K.state(); return S.scrub != null || Math.abs(S.goal - S.sun) > 1; };
  function next() { if (raf || rest || !going) return; if (meteor || dragged()) raf = requestAnimationFrame(step); else rest = setTimeout(() => { rest = 0; step(performance.now()); }, 38); }
  function step(n) {
    raf = 0; if (!going) return; const dt = Math.min(.06, (n - last) / 1000 || 0); last = n; since += dt;
    if (W && Z) follow(dt); if (W && (meteor || since > .036)) { c.clearRect(0, 0, W, H); paint(W, H, Math.min(.06, since)); since = 0; } next();
  }
  function size() {
    const q = K.view.getBoundingClientRect(), d = Math.min(2, window.devicePixelRatio || 1); if (!q.width || (q.width === W && q.height === H && d === D)) return;
    if (q.width !== W || d !== D) { if (box) box.remove(); box = null; for (const m of moves) m.cancel(); moves = []; tint = []; Z = null; work = null; ground = null; on = 0; wait = .12; }
    W = q.width; H = q.height; D = d; stale = true; pad.width = Math.round(W * d); pad.height = Math.round(H * d); c.setTransform(d, 0, 0, d, 0, 0);
  }
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; hold(); }).observe(K.view); new MutationObserver(hold).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] }); new ResizeObserver(size).observe(K.view); } catch (e) { /* it just goes on */ }
  document.addEventListener('visibilitychange', hold); window.addEventListener('pageshow', hold);

  /** the ground he sees now, twice, leaning to and fro like a plane that turns under him */
  function lay(src, w, hh, d, key) {
    const G = take(src, w, hh, d); if (!G) return { k: key, bad: true };
    for (const m of Z.soil || []) { m.cancel(); moves.splice(moves.indexOf(m), 1); } tint = tint.filter((f) => !f.soil);
    const two = document.createElement('canvas'); two.width = G.c.width; two.height = G.c.height; two.getContext('2d').drawImage(G.c, 0, 0); const k = Math.atan(Z.slide / Z.foot) / RAD, n = moves.length, m = tint.length;
    Z.land.replaceChildren(...[G.c, two].map((c, i) => { c.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${G.tall}px;transform-origin:0 0;`; const A = slide(c, 'skewX', -k, k, 30, i ? .75 : .25, () => 1, !i); if (!i) G.clock = A; return c; }));
    Z.soil = moves.slice(n); for (const f of tint.slice(m)) { f.soil = true; f(1); } if (!going) for (const a of Z.soil) a.pause(); return Object.assign(G, { k: key, a: 0 });
  }

  /* ---------------------------------------------------------------- where the words are: no star of ours there */
  const inBox = (x, y, pad) => boxes.some((b) => x > b.x - pad && x < b.x + b.w + pad && y > b.y - pad && y < b.y + b.h + pad);
  const clear = (x0, y0, x1, y1) => { for (let i = 0; i <= 12; i++) if (inBox(mix(x0, x1, i / 12), mix(y0, y1, i / 12), 16)) return false; return true; };
  function quiet(hh) { stale = false; boxes = K.words().filter((b) => b.w > 4 && b.h > 4); for (const s of Z.own) s.k = inBox(s.x, hh - s.up, 5) ? 0 : 1; marks = []; for (let i = 0; i < 24; i++) marks.push(K.mark(i, W, hh));
    /* the day before and the day after stand on the ground: a soft shade goes with them, so no town ever shines through a word */
    if (box) Z.shade.replaceChildren(...boxes.filter((b) => b.low).map((b) => el('div', `left:${b.x - 34}px;top:${b.y - 26 - hh + Z.foot}px;width:${b.w + 68}px;height:${b.h + 52}px;background:radial-gradient(closest-side,rgba(0,0,6,.5),rgba(0,0,6,.42) 50%,transparent);`))); }

  /** the sun of the picture stands where the film is, not where the thumb is: the rays go with what he sees */
  function follow(dt) {
    const S = K.state(); src = shown(S); moving = S.scrub != null || Math.abs(S.goal - S.sun) > 4; if (sunM < 0) sunM = src.m;
    const gap = src.m - sunM, hh = H; sunM = Math.abs(gap) < .2 ? src.m : sunM + gap * (1 - Math.exp(-dt * 16)); up = sunUp(sunM); day = soft(-1.6, 1.4, up); [sx, sy] = K.edge(sunM, W, hh, up); if (!box) return;
    if (was !== sunM + hh * 1e4) { was = sunM + hh * 1e4; const a = soft(-2.2, .1, up); Z.window.style.display = a > .01 ? '' : 'none'; Z.sun.style.transform = `translate(${sx.toFixed(2)}px,${(sy - hh + Z.foot).toFixed(2)}px)`; Z.sun.style.opacity = a.toFixed(3); }
    if (!moving && (Z.day == null || Math.abs(Z.day - day) > .04)) { Z.day = day; for (const f of tint) if (!f.soil) f(day); }
  }
  /** one frame of the small things */
  function paint(w, hh, dt) {
    if (!Z) {
      if ((wait -= dt) > 0) return; if (!work) work = build(w, D);
      const until = performance.now() + 5; do { const q = work.next(); if (q.done) { Z = q.value; work = null; stale = true; dress(Z); follow(0); break; } } while (performance.now() < until); return;
    }
    if (stale) quiet(hh);
    t += dt; on = Math.min(1, on + dt / 1.6);
    const { u, cx, R } = Z, y0 = hh - Z.foot, cy = y0 + R, dark = 1 - soft(-3.4, -.2, up);

    /* stars: faint where the air is bright and round the sun */
    const size = Math.min(1.35, .8 + w / 3600), v = Math.min(u, 1.7), h0 = mix(10, 60, day) * v, h1 = mix(90, 180, day) * v;
    const star = (x, y, a, big) => { a *= soft(h0, h1, y0 - y); if (up > -1) a *= soft(64 * v, 210 * v, Math.hypot(x - sx, y - sy)); if (a > .02) { c.globalAlpha = a; c.drawImage(Z.star, x - big / 2, y - big / 2, big, big); } return a; };
    for (const s of Z.own) {
      if (!s.k) continue; const y = hh - s.up; if (y < 0) continue; const k = .5 + .5 * Math.sin(t * s.f + s.p + 1.7 * Math.sin(t * s.g + s.q)), a = star(s.x, y, on * (.25 + .75 * s.b) * k * k * k, mix(4.4, 7.4, s.b) * size);
      if (s.x4 && a > .3) { c.globalAlpha = (a - .3) * .7; c.drawImage(Z.flare, s.x - 7 * size, y - 7 * size, 14 * size, 14 * size); }
    }
    for (const s of Z.fine) {
      s.s += s.sp * u * dt * .9; if (s.s > .6 * w) { s.s = -.6 * w; s.v = Math.random(); } const h = mix(30 * u, y0 + 10, s.v), an = s.s / R, x = cx + (R + h) * Math.sin(an), y = cy - (R + h) * Math.cos(an); if (x < 0 || x > w || y < 2 || inBox(x, y, 6)) continue;
      star(x, y, on * s.b * (.55 + .45 * Math.sin(t * s.f + s.p)), 3.7 * size);
    }
    /* now and then */
    if (!meteor && dark > .7 && (nextMeteor -= dt) < 0) {
      for (let i = 0; i < 12 && !meteor; i++) {
        const a = mix(14, 30, Math.random()) * RAD, l = mix(130, 220, Math.random()) * Math.min(u, 2.3), dir = Math.random() < .7 ? -1 : 1, x0 = mix(.12, .95, Math.random()) * w, e = mix(24, y0 - 70 * u, Math.random()), x1 = x0 + dir * l * Math.cos(a), yy = e + l * Math.sin(a);
        if (x1 > 6 && x1 < w - 6 && yy < y0 - 46 * u && clear(x0, e, x1, yy)) meteor = { x0, y0: e, x1, y1: yy, a: Math.atan2(yy - e, x1 - x0), p: 0, len: mix(64, 110, Math.random()) * Math.min(u, 2) };
      }
      nextMeteor = meteor ? 12 + Math.random() * 13 : 1.5;
    }
    if (meteor) { meteor.p += dt / 1.05; const p = meteor.p, e = 1 - Math.pow(1 - Math.min(1, p), 1.6), l = meteor.len * soft(0, .35, p); if (p < 1) { c.save(); c.globalAlpha = soft(0, .18, p) * (1 - soft(.55, 1, p)); c.translate(mix(meteor.x0, meteor.x1, e), mix(meteor.y0, meteor.y1, e)); c.rotate(meteor.a); c.drawImage(Z.line, -l * 117 / 120, -2 * size, l, 4 * size); c.restore(); } else meteor = null; }
    if (!sat && (nextSat -= dt) < 0) { const dir = Math.random() < .5 ? 1 : -1; sat = { dir, x: dir > 0 ? -6 : w + 6, y: mix(.1, .62, Math.random()) * y0, s: mix(-.16, .05, Math.random()), v: mix(9, 14, Math.random()) * Math.sqrt(u) * 1.2, k: 1, g: mix(.25, .75, Math.random()) * w }; }
    if (sat) {
      sat.x += sat.dir * sat.v * dt; sat.y += sat.s * sat.v * dt; sat.k += ((inBox(sat.x, sat.y, 12) ? 0 : 1) - sat.k) * (1 - Math.exp(-dt * 3)); const fl = Math.exp(-Math.pow((sat.x - sat.g) / (16 * u), 2));
      if (sat.x < -8 || sat.x > w + 8) { sat = null; nextSat = 14 + Math.random() * 22; } else { const a = star(sat.x, sat.y, on * sat.k * (.55 + .45 * fl), (4.6 + 2 * fl) * size); if (fl > .1 && a > .1) { c.globalAlpha = a * fl * .7; c.drawImage(Z.flare, sat.x - 11 * size, sat.y - 11 * size, 22 * size, 22 * size); } }
    }

    /* the ground. While he drags the hours the picture itself moves: ours steps aside at once and comes back when it rests */
    const key = src.k + src.m + '|' + w + '|' + hh, same = !!ground && ground.k === key; held = moving || !src.ok ? 0 : held + dt;
    if (box && !same && held > .4 && !(ground && ground.a > 0)) ground = lay(src, w, hh, Math.min(3, window.devicePixelRatio || 1), key);
    if (ground && !ground.bad) {
      const rest = ground.k === key && !moving; ground.a = rest ? Math.min(1, ground.a + dt / 1.3) : Math.max(0, ground.a - dt / .2);
      if (ground.rest !== rest) { ground.rest = rest; Z.land.style.transition = `opacity ${rest ? 1.3 : .14}s linear`; Z.land.style.opacity = rest ? '1' : '0'; }
      const A = Z.slide / Z.foot, at = (ground.clock.currentTime || 0) / 30000, gs = Math.min(1.5, .75 + w / 2600);
      for (let i = 0; i < 2; i++) { const p = (at + i / 2) % 1, q = Math.pow(Math.sin(Math.PI * p), 2) * ground.a; if (q > .04) for (const g of ground.towns) { const k = .5 + .5 * Math.sin(t * g.f + g.p), a = q * g.b * k * k * k; if (a < .05) continue; const sz = mix(.45, 1, cut(g.y / Z.foot)) * gs; c.globalAlpha = a; c.drawImage(Z.town, g.x + (p * 2 - 1) * A * g.y - 8 * sz, y0 + g.y - 3.2 * sz, 16 * sz, 6.4 * sz); } }
    }

    /* the light on the edge. The marks it passes catch it */
    const L = Z.light;
    if (!run && (nextRun -= dt) < 0) run = { x: -w / 2 - L.half * .6, v: mix(.055, .075, Math.random()) * w + 4 };
    if (run) {
      run.x += run.v * dt; const head = cx + R * Math.sin((run.x + L.head) / R), by = w / 24; if (run.x - L.half > w / 2) { run = null; nextRun = 1.5 + Math.random() * 3; }
      else {
        c.globalAlpha = on * mix(.8, 1, day); c.save(); c.translate(cx, cy); c.rotate(run.x / R); c.drawImage(L.c, -L.half, -R - L.up, L.half * 2, L.tall); c.restore(); c.lineCap = 'round';
        for (const m of marks) { const k = (1 - Math.abs(m.x - head) / by) * on; if (k > 0) for (const [f, a] of [[3, .3 * k], [1, k]]) { c.globalAlpha = a; c.strokeStyle = '#EAF1FF'; c.lineWidth = m.lw * f; c.beginPath(); c.moveTo(m.x, m.y - m.len); c.lineTo(m.x, m.y - 1); c.stroke(); } }
      }
    }
    /* the time now: a light goes slowly round the rim of its bead (one turn in 9 s; the bead itself never changes its size) */
    const b = moving ? null : K.bead(w, hh); if (b) { const a = t * .7; c.strokeStyle = '#fff'; c.lineWidth = 1.2 * b.z; c.lineCap = 'butt'; for (let i = 0; i < 20; i++) { c.globalAlpha = on * (.1 + .75 * Math.pow(Math.sin(Math.PI * (i + .5) / 20), 3)); c.beginPath(); c.arc(b.x, b.y, b.r + .3, a + i * Math.PI / 10, a + (i + 1) * Math.PI / 10); c.stroke(); } }
    c.globalAlpha = 1;
  }
  size(); hold();
  return { words() { stale = true; } };
}
