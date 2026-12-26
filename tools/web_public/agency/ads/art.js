/* ADS SERVICE · the pictures, drawn in code as SVG (the same function makes the preview, the PNG and the pack files). No stock photo, no
   people, nothing pretending to be the client's work: a poster in the client's colours. With the client's own photo it becomes a photo ad. */
import {esc, clean} from './adscore.js?v=1';
import {trade} from './trades.js?v=1';
import {SIZES} from './copy.js?v=1';

/* one big mark per trade in a 400 x 400 box: a = hot colour, b = ink, c = quiet tone */
const M = {
  plumber: (a, b, c) => `<path d="M0 70h190a80 80 0 0 1 80 80v40h-92v-26a14 14 0 0 0-14-14H0z" fill="${b}"/><path d="M160 190h128v34H160z" fill="${c}"/><path d="M224 250c34 48 52 74 52 98a52 52 0 0 1-104 0c0-24 18-50 52-98z" fill="${a}"/><path d="M60 40h26v30H60zM34 18h78v26H34z" fill="${b}"/>`,
  hvac: (a, b, c) => `<circle cx="200" cy="200" r="184" fill="${c}"/><g fill="${b}">${[0, 60, 120, 180, 240, 300].map(d => `<path transform="rotate(${d} 200 200)" d="M190 200V52l-24 24-14-14 48-46 48 46-14 14-24-24v148z"/>`).join('')}</g><path d="M200 116c52 52 70 84 70 116a70 70 0 0 1-140 0c0-20 8-38 22-52 4 18 12 28 24 32-4-38 4-68 24-96z" fill="${a}"/>`,
  electrician: (a, b, c) => `<rect x="40" y="16" width="320" height="368" rx="44" fill="${c}"/><path d="M236 40 96 226h84l-26 134 150-196h-88z" fill="${a}"/><circle cx="76" cy="52" r="10" fill="${b}"/><circle cx="324" cy="348" r="10" fill="${b}"/>`,
  roofer: (a, b, c) => `<path d="M200 36 0 196v44l200-158 200 158v-44z" fill="${a}"/><path d="M52 236 200 118l148 118v148H52z" fill="${c}"/><g fill="${b}"><path d="M94 250h62v40H94zM168 250h62v40h-62zM242 250h62v40h-62zM132 298h62v40h-62zM206 298h62v40h-62z"/></g><path d="M290 40h44v96l-44-34z" fill="${b}"/>`,
  painter: (a, b, c) => `<path d="M0 40h300v104H0z" fill="${a}"/><path d="M0 144h34v150a14 14 0 0 1-28 0zM60 144h30v84a15 15 0 0 1-30 0zM116 144h22v36a11 11 0 0 1-22 0z" fill="${a}"/><rect x="236" y="26" width="84" height="132" rx="16" fill="${b}"/><path d="M320 84h52v96H266v44" fill="none" stroke="${b}" stroke-width="16"/><rect x="244" y="224" width="44" height="160" rx="18" fill="${b}"/>`,
  landscaper: (a, b, c) => `<path d="M0 300c90-46 310-46 400 0v100H0z" fill="${c}"/><path d="M196 330c0-110 24-190 160-262 18 128-44 214-150 218z" fill="${a}"/><path d="M190 330C186 250 150 178 40 150c-8 96 44 150 144 152z" fill="${b}"/><path d="M186 226h18v132h-18z" fill="${b}"/>`,
  contractor: (a, b, c) => `<path d="M20 350h360v34H20z" fill="${b}"/><path d="M60 160 200 56l140 104v190h-34V178L200 98 94 178v172H60z" fill="${c}"/><path d="M130 350V214h140v136h-30V244h-80v106z" fill="${b}"/><path d="M8 176 200 30l192 146-20 26L200 72 28 202z" fill="${a}"/>`,
  cleaning: (a, b, c) => `<circle cx="230" cy="220" r="150" fill="${c}"/><circle cx="110" cy="110" r="74" fill="${a}"/><circle cx="318" cy="76" r="44" fill="${b}"/><circle cx="86" cy="300" r="34" fill="${b}"/><path d="M230 104a116 116 0 0 1 108 74" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round"/><path d="M78 76a44 44 0 0 1 34-14" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round"/>`,
  auto: (a, b, c) => `<circle cx="200" cy="200" r="190" fill="${c}"/><circle cx="200" cy="200" r="136" fill="${b}"/><g fill="${c}">${[0, 72, 144, 216, 288].map(d => `<path transform="rotate(${d} 200 200)" d="M176 86a116 116 0 0 1 48 0l-14 76h-20z"/>`).join('')}</g><circle cx="200" cy="200" r="42" fill="${a}"/><path d="M336 84a180 180 0 0 1 44 116h-54a126 126 0 0 0-30-80z" fill="${a}"/>`,
  dentist: (a, b, c) => `<path d="M200 74C164 34 60 24 44 122c-12 76 34 96 46 166 8 48 14 92 42 92 40 0 24-116 68-116s28 116 68 116c28 0 34-44 42-92 12-70 58-90 46-166C340 24 236 34 200 74z" fill="${a}"/><path d="M92 118c6-26 22-38 46-40" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round"/><path d="M334 20l10 28 28 10-28 10-10 28-10-28-28-10 28-10z" fill="${b}"/>`,
  gym: (a, b, c) => `<path d="M0 184h400v32H0z" fill="${b}"/><rect x="52" y="60" width="52" height="280" rx="14" fill="${a}"/><rect x="296" y="60" width="52" height="280" rx="14" fill="${a}"/><rect x="112" y="104" width="36" height="192" rx="12" fill="${c}"/><rect x="252" y="104" width="36" height="192" rx="12" fill="${c}"/><rect x="18" y="130" width="26" height="140" rx="10" fill="${b}"/><rect x="356" y="130" width="26" height="140" rx="10" fill="${b}"/>`,
  barber: (a, b, c) => `<rect x="118" y="60" width="164" height="280" fill="#fff"/><svg x="118" y="60" width="164" height="280" viewBox="0 0 164 280"><g fill="${a}"><path d="M0 40 164-60v52L0 92zM0 180 164 80v52L0 232zM0 320 164 220v52L0 372z"/></g><g fill="${c}"><path d="M0 110 164 10v34L0 144zM0 250l164-100v34L0 284z"/></g></svg><rect x="98" y="22" width="204" height="44" rx="16" fill="${b}"/><rect x="98" y="334" width="204" height="44" rx="16" fill="${b}"/><path d="M168 0h64v24h-64z" fill="${b}"/>`,
  groomer: (a, b, c) => `<ellipse cx="200" cy="270" rx="116" ry="98" fill="${a}"/><ellipse cx="70" cy="168" rx="44" ry="60" transform="rotate(-24 70 168)" fill="${b}"/><ellipse cx="152" cy="88" rx="44" ry="64" transform="rotate(-8 152 88)" fill="${b}"/><ellipse cx="252" cy="88" rx="44" ry="64" transform="rotate(8 252 88)" fill="${b}"/><ellipse cx="332" cy="168" rx="44" ry="60" transform="rotate(24 332 168)" fill="${b}"/>`,
  law: (a, b, c) => `<path d="M60 20h210l80 80v284H60z" fill="${b}"/><path d="M270 20v80h80z" fill="${c}"/><path d="M104 140h200v18H104zM104 184h200v18H104zM104 228h140v18H104z" fill="${c}"/><path d="M108 330c30-52 46-52 44-16s18 26 40-6 30-8 40 6 34 6 66-10" fill="none" stroke="${a}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>`,
  medspa: (a, b, c) => `<circle cx="200" cy="200" r="190" fill="${c}"/>${[0, 60, 120, 180, 240, 300].map(d => `<path transform="rotate(${d} 200 200)" d="M200 184c-46-44-46-104 0-150 46 46 46 106 0 150z" fill="${d % 120 ? b : a}"/>`).join('')}<circle cx="200" cy="200" r="20" fill="#fff"/>`,
  cafe: (a, b, c) => `<path d="M40 150h250v110a110 110 0 0 1-110 110h-30A110 110 0 0 1 40 260z" fill="${b}"/><path d="M290 180h22a46 46 0 0 1 0 92h-28" fill="none" stroke="${b}" stroke-width="24"/><path d="M56 150h218v28H56z" fill="${a}"/><path d="M110 112c-26-34 26-50 0-90M168 112c-26-34 26-50 0-90M226 112c-26-34 26-50 0-90" fill="none" stroke="${c}" stroke-width="16" stroke-linecap="round"/><path d="M10 376h330v14H10z" fill="${a}"/>`,
  salon: (a, b, c) => `<circle cx="200" cy="200" r="190" fill="${c}"/><g fill="none" stroke="${b}" stroke-width="26"><circle cx="122" cy="300" r="42"/><circle cx="278" cy="300" r="42"/></g><path d="M146 268 276 60c14 24 14 50 0 74L170 286zM254 268 124 60c-14 24-14 50 0 74l106 152z" fill="${b}"/><circle cx="200" cy="186" r="14" fill="${a}"/><path d="M300 40c30 40 40 60 40 78a40 40 0 0 1-80 0c0-18 10-38 40-78z" fill="${a}"/>`,
  restaurant: (a, b, c) => `<circle cx="200" cy="200" r="150" fill="${b}"/><circle cx="200" cy="200" r="98" fill="${a}"/><path d="M4 60h14v84h12V60h14v84h12V60h14v96a34 34 0 0 1-22 32v170a13 13 0 0 1-26 0V188a34 34 0 0 1-18-32z" fill="${c}"/><path d="M356 60c26 20 38 70 38 122h-22v176a13 13 0 0 1-26 0V60z" fill="${c}"/>`,
  detailer: (a, b, c) => `<path d="M20 262c0-40 18-54 60-60l52-66c12-14 24-20 44-20h84c22 0 34 8 46 24l42 58c26 6 36 22 36 48v40H20z" fill="${b}"/><path d="M118 202l36-46c6-8 12-10 22-10h26v56zM222 146h36c12 0 18 4 24 12l32 44h-92z" fill="${c}"/><circle cx="104" cy="288" r="44" fill="${c}"/><circle cx="296" cy="288" r="44" fill="${c}"/><circle cx="104" cy="288" r="18" fill="${a}"/><circle cx="296" cy="288" r="18" fill="${a}"/><path d="M330 14l12 34 34 12-34 12-12 34-12-34-34-12 34-12zM66 60l8 22 22 8-22 8-8 22-8-22-22-8 22-8z" fill="${a}"/>`,
  other: (a, b, c) => `<path d="M40 160h320v216H40z" fill="${c}"/><path d="M74 206h112v112H74zM222 206h104v170H222z" fill="${b}"/><path d="M26 60h348l22 90H4z" fill="${b}"/><path d="M26 60h50L62 150H4zM124 60h50l-4 90h-56zM224 60h50l12 90h-56zM324 60h50l22 90h-56z" fill="${a}"/><circle cx="306" cy="294" r="9" fill="${a}"/>`,
};
export const mark = (id, a, b, c) => (M[id] || M.other)(a, b, c);
export const onHot = hex => { const [r, g, b] = [1, 3, 5].map(k => { const v = parseInt(hex.slice(k, k + 2), 16) / 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }), l = .2126 * r + .7152 * g + .0722 * b; return 1.05 / (l + .05) > (l + .05) / .05 ? '#FFFFFF' : '#0A0E14'; };

/* rough widths are enough: the face is one, and every line keeps a safety margin */
const wide = (s, size, k = .53) => [...s].reduce((w, ch) => w + (/[ilIj.,'!|:;]/.test(ch) ? .3 : /[mwMW@]/.test(ch) ? .86 : /[A-Z]/.test(ch) ? .68 : ch === ' ' ? .24 : k), 0) * size;
export function wrap(s, size, max) { const out = []; let l = ''; for (const w of String(s).split(' ').filter(Boolean)) { const n = l ? l + ' ' + w : w; if (l && wide(n, size) > max) { out.push(l); l = w; } else l = n; } if (l) out.push(l); return out; }
export function fit(s, max, lines, from, to) { for (let z = from; z >= to; z -= 4) { const w = wrap(s, z, max); if (w.length <= lines && w.every(l => wide(l, z) <= max)) return {z, w}; } return {z: to, w: wrap(s, to, max).slice(0, lines)}; }
const lines = (w, x, y, z, lh, fill, wt, ls = -.03) => w.map((l, k) => `<text x="${x}" y="${(y + k * z * lh).toFixed(1)}" font-size="${z}" font-weight="${wt}" letter-spacing="${(z * ls).toFixed(2)}" fill="${fill}">${esc(l)}</text>`).join('');

/* ad = a row of socialAds(); opt = {size, photo: data URL, face: '@font-face...' css, id} */
export function poster(raw, ad, opt = {}) {
  const i = clean(raw), t = trade(i.trade), [W, H] = SIZES[opt.size] || SIZES.square, p = t.pal, story = H > 1500, tall = H > 1100, P = 72, top = story ? 270 : P, foot = story ? 360 : P;
  const kind = ad.id.split('-').pop(), biz = i.business || 'Your business', photo = /^data:image\/(png|jpe?g|webp);base64,[a-z0-9+/=]+$/i.test(opt.photo || '') ? opt.photo : '', hot = onHot(p.hot);
  let g = '', bg = p.bg, ink = p.ink;
  const pill = (x, y, s, fill, tx) => { const w = Math.ceil(wide(s, 38, .56) + 72); return `<rect x="${x}" y="${y}" width="${w}" height="88" rx="16" fill="${fill}"/><text x="${x + 36}" y="${y + 57}" font-size="38" font-weight="650" fill="${tx}">${esc(s)}</text>`; };
  const cta = i.phone && ad.button === 'Call now' ? `Call ${i.phone}` : ad.button;
  const sign = (y, fill) => { const f = fit(biz, W - P * 2 - 420, 2, 40, 28); return lines(f.w, P, y + 40 - (f.w.length - 1) * f.z * .55, f.z, 1.1, fill, 650, -.01); };
  if (photo) {
    if (kind !== 'problem' && kind !== 'answer') { bg = p.hot; ink = hot; }                                    // the third one keeps the sign colour
    const cut = Math.round(H * (story ? .56 : tall ? .58 : .54)), f = fit(ad.big, W - P * 2, tall ? 3 : 2, story ? 132 : 112, 52), on = bg === p.hot;
    g += `<image href="${photo}" x="0" y="0" width="${W}" height="${cut}" preserveAspectRatio="xMidYMid slice"/><rect x="0" y="${cut}" width="${W}" height="14" fill="${on ? p.bg : p.hot}"/>`;
    g += lines(f.w, P, cut + 56 + f.z, f.z, 1.04, ink, 700); const y = H - foot - 88; g += sign(y, ink) + pill(W - P - Math.ceil(wide(cta, 38, .56) + 72), y, cta, on ? p.bg : p.hot, on ? p.ink : hot);
  } else if (kind === 'problem') {
    /* the words fill the sheet, the mark is cut off by the bottom right corner */
    const f = fit(ad.big, W - P * 2, tall ? 5 : 4, story ? 176 : tall ? 172 : 150, 76), ms = story ? 860 : tall ? 700 : 520;
    g += `<g transform="translate(${W - ms * .78} ${H - (story ? 210 : 0) - ms * .86}) scale(${ms / 400})">${mark(t.id, p.hot, p.ink, p.soft)}</g>`;
    g += lines(f.w, P, top + f.z * .84, f.z, .98, ink, 750, -.03); const room = W - ms * .78 - P - 28, s = fit(ad.small, room, 3, 44, 30);
    const y = H - foot - 88; g += lines(s.w, P, y - 34 - (s.w.length - 1) * s.z * 1.15 - (tall ? 40 : 0), s.z, 1.15, ink, 550, -.01); const bf = fit(biz, room - 64, 2, 38, 24), bh = Math.max(88, bf.w.length * bf.z * 1.1 + 40), bw = Math.max(...bf.w.map(l => wide(l, bf.z, .56)));
    g += `<rect x="${P}" y="${y}" width="${Math.ceil(bw + 64)}" height="${bh}" rx="16" fill="${p.hot}"/>` + lines(bf.w, P + 32, y + bh / 2 + bf.z * .36 - (bf.w.length - 1) * bf.z * .55, bf.z, 1.1, hot, 700, -.01);
  } else if (kind === 'answer') {
    /* the mark is the picture, the service name is the label under it */
    const f = fit(ad.big, W - P * 2, 2, tall ? 128 : 112, 68), d = fit(ad.small, W - P * 2, 3, 42, 34), block = Math.min(Math.round(H * (story ? .54 : .52)), H - foot - 60 - 48 - Math.round(f.w.length * f.z + 58 + d.w.length * d.z * 1.25 + 40)), ms = Math.min(block - (story ? 210 : 0) - 90, 760);
    g += `<rect width="${W}" height="${block}" fill="${p.soft}"/><g transform="translate(${(W - ms) / 2} ${(block - ms) / 2 + (story ? 90 : 0)}) scale(${ms / 400})">${mark(t.id, p.hot, p.ink, p.bg)}</g>`;
    g += lines(f.w, P, block + 48 + f.z * .84, f.z, 1, ink, 750, -.03) + lines(d.w, P, block + 48 + f.w.length * f.z + 58, d.z, 1.25, ink, 450, 0);
    const y = H - foot - 60; g += sign(y, ink) + pill(W - P - Math.ceil(wide(cta, 38, .56) + 72), y - 14, cta, p.hot, hot);
  } else {
    /* a street sign in the hot colour: the town or the offer */
    bg = p.hot; ink = hot; const f = fit(ad.big, W - P * 2, tall ? 4 : 3, story ? 184 : 164, 80), ms = story ? 620 : tall ? 520 : 380, dark = onHot(p.bg) === '#FFFFFF';
    g += lines(f.w, P, top + f.z * .84, f.z, .98, ink, 750, -.03); const s = fit(ad.small, W - P * 2, 2, 48, 34); g += lines(s.w, P, top + f.w.length * f.z * .98 + 70, s.z, 1.2, ink, 550, -.01);
    g += `<g transform="translate(${W - P - ms} ${H - foot - ms}) scale(${ms / 400})">${mark(t.id, dark ? '#FFFFFF' : p.bg, dark ? p.bg : p.ink, p.soft)}</g>`;
    const bf = fit(biz, W - P * 2 - ms - 30, 3, 52, 28), y = H - foot - (bf.w.length - 1) * bf.z * 1.08 - 8; g += lines(bf.w, P, y, bf.z, 1.08, ink, 700, -.02);
  }
  const smp = i.sample || i.draft ? `<g><rect x="${W - 190}" y="${story ? 180 : 24}" width="166" height="48" rx="8" fill="#0A0E14"/><text x="${W - 107}" y="${(story ? 180 : 24) + 33}" text-anchor="middle" font-size="26" font-weight="600" fill="#fff">${i.sample ? 'SAMPLE' : 'DRAFT'}</text></g>` : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(ad.big + '. ' + ad.small)}" font-family="Bricolage, 'Bricolage Grotesque', 'Segoe UI', Helvetica, Arial, sans-serif">${opt.face ? `<style>${opt.face}</style>` : ''}<rect width="${W}" height="${H}" fill="${bg}"/>${g}${smp}</svg>`;
}
