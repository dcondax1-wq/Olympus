/* EMAIL + TEXT CAMPAIGNS: the pictures. One poster per trade, drawn in code as flat SVG (no stock photos, nothing downloaded).
   art(trade, {accent, flow}) -> an <svg> string, 1200 x 900. Its background is the email's header colour, so headline and picture
   read as one poster. `flow` moves the camera, and the four seasons add snow, petals, sun or leaves. On export the page turns it
   into a JPG (mail apps do not show SVG). */

const P = (d, f, x = '') => `<path d="${d}" fill="${f}"${x ? ' ' + x : ''}/>`;
const C = (x, y, r, f, e = '') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}"${e ? ' ' + e : ''}/>`;
const R = (x, y, w, h, r, f, e = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}"${e ? ' ' + e : ''}/>`;
const L = (d, s, w, e = '') => `<path d="${d}" fill="none" stroke="${s}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"${e ? ' ' + e : ''}/>`;
const G = (t, s) => `<g transform="${t}">${s}</g>`;
const pol = (cx, cy, r, a) => [cx + r * Math.cos(a), cy + r * Math.sin(a)];
const n1 = (v) => Math.round(v * 10) / 10;
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

/* header colour, ink on it, accent (buttons), and how the email is laid out: see mailcore.js render() */
export const LOOKS = {
  dentist:     { name: 'Dentist',        band: '#BFE8DF', on: '#0B3B3A', accent: '#0B6B66', soft: '#E9F6F2', layout: 'top',   caps: 0, align: 'left',   list: 'num',   btn: 'pill',   radius: 22 },
  hvac:        { name: 'Heating + air',  band: '#10264A', on: '#FFFFFF', accent: '#C5371A', soft: '#EEF3FA', layout: 'under', caps: 0, align: 'left',   list: 'rows',  btn: 'round',  radius: 10 },
  barber:      { name: 'Barber',         band: '#BF2A22', on: '#FFFFFF', accent: '#16294F', soft: '#F4F2EF', layout: 'top',   caps: 1, align: 'left',   list: 'rows',  btn: 'square', radius: 0 },
  auto:        { name: 'Auto repair',    band: '#1A1C20', on: '#FFFFFF', accent: '#D93A12', soft: '#F1F1F2', layout: 'top',   caps: 1, align: 'left',   list: 'check', btn: 'square', radius: 2 },
  landscaping: { name: 'Landscaping',    band: '#BFE3F2', on: '#12361F', accent: '#1F6B38', soft: '#EDF6EC', layout: 'top',   caps: 0, align: 'center', list: 'cards', btn: 'pill',   radius: 18 },
  cafe:        { name: 'Cafe',           band: '#A8432A', on: '#FFF6F0', accent: '#4A2015', soft: '#F8EEE9', layout: 'under', caps: 0, align: 'center', list: 'rows',  btn: 'pill',   radius: 26 },
  gym:         { name: 'Gym',            band: '#0E100F', on: '#D6FF3F', accent: '#0E100F', soft: '#F0F2EE', layout: 'top',   caps: 1, align: 'left',   list: 'num',   btn: 'full',   radius: 0 },
  law:         { name: 'Law office',     band: '#DDE4EE', on: '#14213D', accent: '#1C3FA8', soft: '#F1F4F9', layout: 'under', caps: 0, align: 'left',   list: 'rows',  btn: 'square', radius: 3 },
  contractor:  { name: 'Contractor',     band: '#1D47B8', on: '#FFFFFF', accent: '#C6451A', soft: '#EEF2FB', layout: 'top',   caps: 0, align: 'left',   list: 'check', btn: 'round',  radius: 6 },
  grooming:    { name: 'Pet groomer',    band: '#FFC2D1', on: '#3A1424', accent: '#A81E53', soft: '#FFF0F4', layout: 'under', caps: 0, align: 'center', list: 'cards', btn: 'pill',   radius: 28 },
  medspa:      { name: 'Med spa',        band: '#E6D6CF', on: '#3B2420', accent: '#8A4636', soft: '#F8F2EF', layout: 'under', caps: 0, align: 'center', list: 'rows',  btn: 'line',   radius: 2 },
  bakery:      { name: 'Bakery',         band: '#F7DCD9', on: '#4A1C22', accent: '#B4234F', soft: '#FDF3F1', layout: 'top',   caps: 0, align: 'center', list: 'cards', btn: 'pill',   radius: 20 },
};
export const TRADES = Object.keys(LOOKS);

/* ---------- the twelve posters ---------- */
const DRAW = {
  dentist(b, a) {                                            // one huge smile, and the brush arriving
    let up = '', lo = '';
    const cx = 600, cy = 60;
    for (let i = -5; i <= 5; i++) {
      const w = i === 0 ? 0 : 1, an = Math.PI / 2 - i * 0.158, k = Math.abs(i), W = [128, 122, 112, 104, 98, 92][k], H = [214, 206, 204, 190, 176, 160][k];
      const [x, y] = pol(cx, cy, 520 - k * 4 * w, an);
      up += `<g transform="translate(${n1(x)} ${n1(y)}) rotate(${n1((an * 180) / Math.PI - 90)})">${R(-W / 2, -H / 2 + 10, W - 6, H, 30, '#FFFFFF')}${R(-W / 2, -H / 2 + 10, 22, H, 11, '#E3F1EE')}</g>`;
    }
    const mouth = 'M96 300C230 262 380 330 600 330S970 262 1104 300C1080 620 880 850 600 850S120 620 96 300Z';
    return `<defs><clipPath id="m"><path d="${mouth}"/></clipPath></defs>`
      + P('M40 286C200 210 400 262 600 292 800 262,1000 210 1160 286 1150 660 920 900 600 900S50 660 40 286Z', '#EE5F62')
      + P(mouth, '#6B1530')
      + `<g clip-path="url(#m)">${P('M250 900C300 730 450 690 600 720 750 690 900 730 950 900Z', '#EE5F62')}${P('M590 730C596 790 598 840 598 900L604 900C606 840 608 790 612 730Z', '#C8404B')}${G('translate(0 -168)', up)}${P('M60 250H1140V330C900 300 760 372 600 372S300 300 60 330Z', '#D94B52', 'opacity="0"')}</g>`
      + G('translate(905 250) rotate(-28)', R(-60, 62, 620, 44, 22, a) + R(-96, 56, 190, 56, 26, a) + [0, 1, 2, 3, 4, 5].map((i) => R(-86 + i * 30, 4, 22, 58, 7, i % 2 ? '#FFFFFF' : '#8FD8CB')).join('')
        + P('M-104 6C-90-34-40-30-30-12-10-44 50-40 58-8 84-26 112-6 100 14Z', '#FFFFFF'));
  },
  hvac(b, a) {                                               // warm air and cool air, one house
    const rib = (y, amp, w, c, o) => L(`M-60 ${y}C160 ${y - amp} 300 ${y + amp} 520 ${y}S900 ${y - amp} 1260 ${y}`, c, w, `opacity="${o}"`);
    let warm = '', cool = '';
    ['#FFD0C0', '#FF9C7D', '#FF6C48', '#E2482A'].forEach((c, i) => { warm += rib(250 + i * 74, 150, 74, c, 1); });
    ['#1F6FD0', '#3C9BEA', '#7CC6F7', '#C9EAFD'].forEach((c, i) => { cool += rib(546 + i * 74, 150, 74, c, 1); });
    const house = 'M600 176 940 430V812H260V430Z';
    return `<defs><clipPath id="h"><path d="${house}"/></clipPath></defs>`
      + `<g opacity=".16">${warm}${cool}</g>`
      + P('M600 104 1010 412 978 452 600 168 222 452 190 412Z', '#FFFFFF') + P('M806 176H880V330L806 274Z', '#FFFFFF')
      + `<g clip-path="url(#h)">${P(house, '#0A1A36')}${warm}${cool}</g>`
      + R(500, 560, 200, 252, 0, '#10264A', 'opacity="0"')
      + G('translate(600 520)', C(8, 12, 118, '#07132A', 'opacity=".35"') + C(0, 0, 118, '#FFFFFF') + C(0, 0, 92, '#10264A')
        + Array.from({ length: 31 }, (_, i) => { const t = Math.PI * (0.75 + (i / 30) * 1.5), [x1, y1] = pol(0, 0, 80, t), [x2, y2] = pol(0, 0, 68, t); return L(`M${n1(x1)} ${n1(y1)}L${n1(x2)} ${n1(y2)}`, i < 13 ? '#7CC6F7' : i > 19 ? '#FF8A69' : '#FFFFFF', 5); }).join('')
        + C(0, 0, 12, '#FFFFFF') + L('M0 0 34-42', '#FFFFFF', 10))
      + R(120, 812, 960, 14, 7, '#FFFFFF');
  },
  barber(b, a) {                                             // the pole, huge, and the open razor
    let st = '';
    for (let i = -4; i < 14; i++) st += P(`M330 ${i * 150}L870 ${i * 150 - 300}V${i * 150 - 236}L330 ${i * 150 + 64}Z`, i % 2 ? '#16294F' : '#BF2A22');
    return `<defs><clipPath id="p"><rect x="372" y="96" width="330" height="840"/></clipPath></defs>`
      + R(420, 150, 330, 900, 0, '#8E1912', 'opacity=".55"')
      + G('translate(0 104)', R(372, 96, 330, 840, 0, '#FFFFFF') + `<g clip-path="url(#p)">${G('translate(-60 0)', st)}${R(372, 96, 74, 840, 0, '#FFFFFF', 'opacity=".34"')}${R(628, 96, 74, 840, 0, '#0A1430', 'opacity=".26"')}</g>`
      + R(336, 40, 402, 78, 12, '#16294F') + R(336, 40, 402, 26, 12, '#2B4478') + P('M398 40C398-60 676-60 676 40Z', '#FFFFFF') + P('M560-32C640-20 676 0 676 40H590Z', '#D9DEE8'))
      + G('translate(764 330) rotate(24)', P('M26 40H168V470C168 500 26 500 26 470Z', '#8E1912', 'opacity=".5" transform="translate(-34 26)"')
        + P('M0 0H146C158 160 158 300 146 452H22C6 300 0 150 0 0Z', '#EDF1F6') + P('M0 0H40C46 150 50 300 58 452H22C6 300 0 150 0 0Z', '#FFFFFF') + P('M128 0H146C158 160 158 300 146 452H132C142 300 142 150 128 0Z', '#AEB9CA')
        + P('M52-6H150V40H52Z', '#AEB9CA') + C(100, -20, 40, '#16294F') + G('translate(100 -20) rotate(-62)', R(-34, -30, 330, 68, 34, '#16294F') + R(-14, -16, 280, 14, 7, '#2B4478')) + C(100, -20, 13, '#EDF1F6'))
      + G('translate(70 300) rotate(-10)', R(14, 18, 150, 480, 14, '#8E1912', 'opacity=".5"') + R(0, 0, 60, 480, 12, '#FFFFFF') + Array.from({ length: 22 }, (_, i) => R(54, 12 + i * 21, 96, 11, 5, '#FFFFFF')).join(''));
  },
  auto(b, a) {                                               // the car up on the lift, seen from the side
    const wheel = (x, y) => C(x, y, 92, '#0A0B0D') + C(x, y, 92, 'none', 'stroke="#33373F" stroke-width="10"') + C(x, y, 56, '#D9DDE3') + Array.from({ length: 5 }, (_, i) => { const [p, q] = pol(x, y, 34, (i * 2 * Math.PI) / 5 - 1.57); return C(n1(p), n1(q), 13, '#1A1C20'); }).join('') + C(x, y, 12, a);
    return P('M0 0H1200V900H0Z', b)
      + `<defs><linearGradient id="l" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A505B"/><stop offset=".8" stop-color="#202329"/></linearGradient></defs>`
      + P('M440 78H760L980 900H220Z', 'url(#l)') + R(420, 62, 360, 16, 8, '#FFFFFF') + R(480, 0, 6, 62, 0, '#3A3F48') + R(714, 0, 6, 62, 0, '#3A3F48') + R(0, 792, 1200, 108, 0, '#101114') + R(0, 792, 1200, 6, 0, '#3A3F48')
      + R(332, 600, 54, 200, 4, '#3A3F48') + R(812, 600, 54, 200, 4, '#3A3F48') + R(332, 600, 16, 200, 4, '#565D69') + R(812, 600, 16, 200, 4, '#565D69')
      + R(250, 578, 700, 34, 6, a) + R(250, 578, 700, 10, 5, '#FF8A66') + R(290, 780, 138, 22, 4, a) + R(770, 780, 138, 22, 4, a)
      + P('M132 470C128 392 176 352 262 340L382 226C402 206 430 196 462 196H712C752 196 782 208 808 234L914 334C1010 344 1072 372 1078 436L1084 500C1084 520 1072 530 1052 530H158C140 530 132 512 132 470Z', a)
      + P('M132 470H1082L1084 500C1084 520 1072 530 1052 530H158C140 530 132 512 132 470Z', '#8F230A')
      + P('M262 340C400 330 780 326 914 334,1010 344 1052 360 1068 392 900 372 320 372 160 396 182 362 216 346 262 340Z', '#FF7A52')
      + P('M414 246C426 234 444 228 464 228H566V330H330Z', '#BFE6F5') + P('M596 228H708C742 228 764 236 784 256L856 330H596Z', '#BFE6F5')
      + P('M414 246C426 234 444 228 464 228H500L400 330H330Z', '#FFFFFF', 'opacity=".7"') + P('M650 228H690L620 330H596V306Z', '#FFFFFF', 'opacity=".7"')
      + R(604, 404, 74, 14, 7, '#5E1605') + R(360, 404, 74, 14, 7, '#5E1605') + L('M582 340V524', '#8F230A', 5) + L('M330 344C326 400 330 470 344 524', '#8F230A', 5)
      + P('M1030 398C1062 402 1076 414 1078 440L1036 436C1024 424 1022 408 1030 398Z', '#FFFFFF') + P('M150 414 190 408 186 444 134 448C136 432 140 420 150 414Z', '#FFC2B0')
      + C(300, 520, 112, '#101114') + C(906, 520, 112, '#101114') + wheel(300, 528) + wheel(906, 528);
  },
  landscaping(b, a) {                                        // a mown lawn running to the horizon
    let s = '';
    const V = [780, 392], cs = ['#2C7C41', '#4FA257'];
    for (let i = -9; i < 13; i++) s += P(`M${V[0]} ${V[1]}L${i * 170} 960L${(i + 1) * 170} 960Z`, cs[(i + 20) % 2]);
    const tree = (x, y, r, c, d, e) => R(x - r * 0.08, y, r * 0.16, r * 1.5, 0, '#5B3527') + C(x, y, r, c) + P(`M${x} ${y - r}A${r} ${r} 0 0 1 ${x} ${y + r}A${r * 1.25} ${r * 1.25} 0 0 0 ${x} ${y - r}Z`, d) + (e || '');
    const cone = (x, y, w, h) => P(`M${x} ${y - h}L${x + w} ${y}H${x - w}Z`, '#1C5E36') + P(`M${x} ${y - h}L${x + w} ${y}H${x}Z`, '#134628');
    return C(930, 210, 120, '#FFFFFF') + C(930, 210, 92, '#FF8D6B')
      + P('M0 330C150 250 300 250 430 320 560 250 720 260 860 330 980 280,1090 290 1200 330V460H0Z', '#9CCFBE')
      + P('M0 392C260 340 520 360 780 392 940 372,1080 372 1200 384V900H0Z', '#2C7C41') + `<defs><clipPath id="g"><path d="M0 392C260 340 520 360 780 392 940 372,1080 372 1200 384V900H0Z"/></clipPath></defs><g clip-path="url(#g)">${s}</g>`
      + cone(1010, 400, 34, 150) + cone(1072, 404, 40, 190) + cone(1140, 408, 36, 160)
      + tree(560, 318, 46, '#3F9350', '#2C7C41') + tree(478, 316, 60, '#5DB063', '#3F9350')
      + P('M0 640C40 470 190 430 280 520 360 480 440 560 430 660 380 760 120 800 0 780Z', '#134628') + P('M0 600C60 480 190 462 260 548 330 520 392 580 384 650 300 720 100 740 0 720Z', '#1F6B38')
      + [[60, 590], [130, 540], [210, 580], [290, 600], [160, 640], [60, 680], [250, 670], [340, 640]].map(([x, y], i) => [0, 1, 2, 3, 4].map((k) => { const [p, q] = pol(x, y, 17, k * 1.257); return C(n1(p), n1(q), 13, i % 3 ? '#FFFFFF' : '#FFB3C4'); }).join('') + C(x, y, 9, '#FF6B4A')).join('')
      + G('translate(1010 640) scale(1.15)', P('M-150 62C-100 90 110 92 170 62L150 40H-140Z', '#134628', 'opacity=".45"') + L('M-60 0-250-190M-250-190-292-186', '#24282E', 13) + P('M-96-16H92C122-16 138 6 138 34H-118C-118 6-112-16-96-16Z', '#E2482A') + P('M-96-16H92C108-16 120-8 128 4H-112C-108-10-104-16-96-16Z', '#FF7A5C') + R(-40, -52, 104, 40, 10, '#24282E') + C(-84, 44, 34, '#24282E') + C(-84, 44, 13, '#FFFFFF') + C(104, 44, 34, '#24282E') + C(104, 44, 13, '#FFFFFF'));
  },
  cafe(b, a) {                                               // from above: cup, saucer, one slow rosetta
    let leaf = '';
    for (let i = 0; i < 6; i++) { const y = 150 - i * 50, w = 158 - i * 20; leaf += L(`M0 ${y + 30}C${-w * 0.5} ${y + 24} ${-w} ${y - 14} ${-w * 0.92} ${y - 64}M0 ${y + 30}C${w * 0.5} ${y + 24} ${w} ${y - 14} ${w * 0.92} ${y - 64}`, '#FFF3EA', 23 - i * 1.6); }
    return C(600, 960, 760, '#B9502F', 'opacity=".55"')
      + G('translate(590 460)', C(56, 70, 372, '#5E1F10', 'opacity=".42"') + C(0, 0, 372, '#FFF6F0') + C(0, 0, 332, '#F0DCD2') + C(0, 0, 318, '#FFF6F0')
        + G('rotate(-38)', R(250, -44, 200, 88, 44, '#FFFFFF') + R(292, -20, 128, 40, 20, '#EAD0C4')) + C(18, 24, 262, '#D9B9AB', 'opacity=".7"') + C(0, 0, 256, '#FFFFFF') + C(0, 0, 226, '#4A2015') + C(0, 0, 214, '#8A4A30') + C(-10, -12, 196, '#A35C3E')
        + G('rotate(-24) translate(0 10)', leaf + P('M0-196C-46-236-74-176 0-128 74-176 46-236 0-196Z', '#FFF3EA') + L('M0-140V190', '#A35C3E', 6)))
      + G('translate(1010 640) rotate(38)', R(14, 16, 34, 330, 17, '#5E1F10', 'opacity=".4"') + R(0, 0, 30, 330, 15, '#E7ECF2') + `<ellipse cx="15" cy="-34" rx="46" ry="66" fill="#E7ECF2"/><ellipse cx="11" cy="-36" rx="32" ry="50" fill="#C6D0DC"/>`)
      + [[150, 190, 20], [230, 250, 80], [118, 300, -30], [1070, 150, 30], [150, 760, 60], [230, 806, -20]].map(([x, y, r]) => G(`translate(${x} ${y}) rotate(${r})`, `<ellipse cx="7" cy="9" rx="38" ry="27" fill="#5E1F10" opacity=".4"/><ellipse rx="38" ry="27" fill="#4A2015"/>` + L('M-34 0C-12-14 12 14 34 0', '#A8432A', 6))).join('');
  },
  gym(b, a) {                                                // plates, close up, hard light
    const Y = '#D6FF3F', plate = (x, y, r, c, d, h) => C(x + 26, y + 26, r, '#000000', 'opacity=".5"') + C(x, y, r, c) + C(x, y, r * 0.86, 'none', `stroke="${d}" stroke-width="${n1(r * 0.05)}"`) + C(x, y, r * 0.5, 'none', `stroke="${d}" stroke-width="${n1(r * 0.04)}"`)
      + Array.from({ length: 5 }, (_, i) => { const t = (i * 2 * Math.PI) / 5 - 1.2, q = [t - 0.26, t + 0.26].map((z) => pol(x, y, r * 0.68, z)); return L(`M${n1(q[0][0])} ${n1(q[0][1])}A${n1(r * 0.68)} ${n1(r * 0.68)} 0 0 1 ${n1(q[1][0])} ${n1(q[1][1])}`, h, r * 0.13); }).join('');
    return `<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="900" gradientUnits="userSpaceOnUse"><stop offset=".05" stop-color="#0E100F"/><stop offset=".6" stop-color="#1D201E"/></linearGradient></defs>` + P('M0 900 520 0H900L380 900Z', 'url(#s)') + P('M620 900 1140 0H1200V500L970 900Z', 'url(#s)')
      + plate(470, 480, 392, Y, '#A9D01A', '#0E100F') + plate(826, 556, 270, '#F3F5F0', '#C3C9BD', '#0E100F') + plate(1060, 640, 176, '#FF5A36', '#C93A1A', '#0E100F')
      + G('translate(470 480)', C(0, 0, 92, '#2A2E2B') + C(0, 0, 66, '#C9CFC6') + C(-8, -8, 50, '#EDF0EA') + Array.from({ length: 6 }, (_, i) => { const t = i * 1.047; return L(`M${n1(pol(0, 0, 18, t)[0])} ${n1(pol(0, 0, 18, t)[1])}L${n1(pol(0, 0, 44, t)[0])} ${n1(pol(0, 0, 44, t)[1])}`, '#9EA69A', 5); }).join('') + C(0, 0, 14, '#2A2E2B'))
      + C(826, 556, 34, '#0E100F') + C(1060, 640, 24, '#0E100F');
  },
  law(b, a) {                                                // the page, the pen and the signature
    const line = (y, w) => R(0, y, w, 13, 6, '#C5CFDE');
    return P('M0 620 1200 380V900H0Z', '#CBD5E4')
      + G('translate(420 60) rotate(9)', P('M40 60H640V900H40Z', '#8FA0BC', 'opacity=".45" transform="translate(40 34)"') + R(26, 30, 600, 900, 6, '#F1F4F9') + R(0, 0, 600, 900, 6, '#FFFFFF')
        + G('translate(70 90)', R(0, 0, 230, 26, 6, '#14213D') + R(0, 48, 130, 13, 6, a) + [112, 144, 176, 208, 262, 294, 326, 358, 412, 444, 476].map((y, i) => line(y, [460, 440, 455, 300, 460, 430, 450, 210, 460, 446, 260][i])).join('')
          + R(-14, 254, 6, 124, 3, a) + R(0, 640, 300, 5, 2, '#14213D') + L('M10 616C40 540 78 520 70 580 62 640 44 640 60 600 80 556 104 566 100 600 98 624 118 610 132 588 146 566 158 590 154 608 176 600 180 570 200 578 216 588 200 616 226 610 250 604 262 588 288 592', a, 8)))
      + G('translate(708 620) rotate(-34)', P('M40 44H600V96H40Z', '#6F82A3', 'opacity=".5" transform="translate(-6 34)"') + P('M0 26 96-10H150V62H96Z', '#C3CEDD') + P('M0 26 60 4V48Z', '#14213D') + L('M4 26H70', '#FFFFFF', 4) + R(146, -16, 440, 84, 30, '#14213D') + R(146, -16, 440, 28, 14, '#2C3F6B') + R(146, -16, 30, 84, 0, '#C3CEDD') + R(330, -16, 14, 84, 0, '#C3CEDD') + R(344, -28, 210, 14, 7, '#C3CEDD'))
      + G('translate(150 610)', C(16, 22, 116, '#8FA0BC', 'opacity=".5"') + C(0, 0, 116, '#FFFFFF') + C(0, 0, 96, '#4A2A1E') + P('M-96 0A96 96 0 0 1 60-75 110 110 0 0 0-96 0Z', '#7A4A38') + L('M112-20C176-30 176 50 104 44', '#FFFFFF', 22));
  },
  contractor(b, a) {                                         // the drawing turning into the house
    let gr = '';
    for (let i = 0; i <= 24; i++) gr += L(`M${i * 50} 0V900M0 ${i * 50}H1200`, '#FFFFFF', i % 4 ? 1.5 : 3, `opacity="${i % 4 ? 0.12 : 0.2}"`);
    const st = (x1, y1, x2, y2, w = 26) => { const an = Math.atan2(y2 - y1, x2 - x1), px = (Math.sin(an) * w) / 2, py = (-Math.cos(an) * w) / 2; return P(`M${n1(x1 + px)} ${n1(y1 + py)}L${n1(x2 + px)} ${n1(y2 + py)}L${n1(x2 - px)} ${n1(y2 - py)}L${n1(x1 - px)} ${n1(y1 - py)}Z`, '#F0B48E') + L(`M${n1(x1 + px)} ${n1(y1 + py)}L${n1(x2 + px)} ${n1(y2 + py)}`, '#FFDCC5', 5); };
    let fr = '';
    for (let x = 640; x <= 1010; x += 74) { const top = 430 - 0; fr += st(x, top, x, 770, 24); }
    return `<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${b}"/><stop offset="1" stop-color="${b}" stop-opacity="0"/></linearGradient></defs>` + gr + R(0, 0, 1200, 260, 0, 'url(#f)')
      + `<g stroke-dasharray="16 14">${L('M600 150 180 430V770H600', '#FFFFFF', 7)}${L('M270 770V560H400V770M456 540H560V640H456Z', '#FFFFFF', 6)}</g>`
      + L('M180 830H600M180 812V848M600 812V848', '#FFFFFF', 5) + L('M130 430V770M112 430H148M112 770H148', '#FFFFFF', 5)
      + P('M600 150V770H1020V430Z', '#163789', 'opacity=".55"')
      + st(600, 770, 1034, 770, 30) + st(600, 436, 1034, 436, 30) + fr + st(612, 164, 612, 770, 30) + st(596, 146, 1076, 470, 32) + st(720, 250, 720, 436, 20) + st(810, 310, 810, 436, 20) + st(900, 370, 900, 436, 20) + st(640, 756, 780, 450, 18)
      + G('translate(890 560) rotate(16)', P('M20 26H64V330H20Z', '#0E2766', 'opacity=".5"') + R(0, 30, 44, 300, 14, a) + R(0, 30, 14, 300, 7, '#FF8A5E') + P('M-70-40H60C92-40 112-20 126 10L92 6C80-4 70 6 62 34H-70Z', '#E9EDF5') + P('M-70-40H60C92-40 112-20 126 10 100-14 70-20 40-20H-70Z', '#FFFFFF') + R(-104, -46, 40, 86, 8, '#B9C4D8'))
      + R(0, 800, 0, 0, 0, a);
  },
  grooming(b, a) {                                           // the good customer, mid-bath
    const bub = (x, y, r) => C(x, y, r, '#FFFFFF', 'opacity=".55"') + C(x, y, r, 'none', 'stroke="#FFFFFF" stroke-width="5"') + P(`M${x - r * 0.55} ${y - r * 0.1}A${n1(r * 0.6)} ${n1(r * 0.6)} 0 0 1 ${x - r * 0.05} ${y - r * 0.56}`, 'none', 'stroke="#FFFFFF" stroke-width="8" stroke-linecap="round"');
    const foam = [[430, 214, 74], [520, 156, 92], [628, 140, 100], [736, 172, 86], [800, 236, 62], [590, 218, 90], [690, 226, 80], [492, 236, 70]].map(([x, y, r]) => C(x, y, r, '#FFFFFF')).join('');
    return C(610, 480, 400, '#FF9DB6')
      + P('M350 330C250 330 216 470 252 600 268 660 340 660 372 600L430 380Z', '#8A4A35') + P('M868 330C968 330 1004 470 968 600 952 660 880 660 848 600L790 380Z', '#8A4A35')
      + P('M610 200C780 200 868 320 862 480 858 640 760 740 610 740S362 640 358 480C352 320 440 200 610 200Z', '#C77E5C')
      + P('M610 210C660 210 676 300 690 400 706 510 770 520 770 610 770 700 700 740 610 740S450 700 450 610C450 520 514 510 530 400 544 300 560 210 610 210Z', '#FFF1EA')
      + C(488, 430, 34, '#2A1218') + C(732, 430, 34, '#2A1218') + C(499, 418, 11, '#FFFFFF') + C(743, 418, 11, '#FFFFFF')
      + P('M548 540C548 508 672 508 672 540 672 584 630 602 610 602S548 584 548 540Z', '#2A1218') + P('M572 532C584 522 616 520 634 526 620 538 588 542 572 532Z', '#6B4550')
      + L('M610 602V640C596 676 540 676 524 642M610 640C624 676 680 676 696 642', '#2A1218', 11) + P('M576 664C592 676 628 676 644 664 650 740 636 762 610 762S570 740 576 664Z', '#EE5B76') + L('M610 676V724', '#C93E5B', 6)
      + foam + P('M560 96C560 60 606 44 628 74 652 54 684 76 672 108Z', '#FFFFFF') + P('M470 292C560 330 700 330 800 286 780 306 700 336 620 336S500 320 470 292Z', '#F3D3CB', 'opacity=".8"')
      + P('M40 742H1160C1160 830 1120 900 1080 900H120C80 900 40 830 40 742Z', a) + R(20, 716, 1160, 52, 26, '#FFFFFF')
      + [[180, 712, 60], [262, 700, 76], [352, 716, 58], [862, 716, 62], [952, 696, 80], [1046, 712, 58]].map(([x, y, r]) => C(x, y, r, '#FFFFFF')).join('') + R(20, 730, 1160, 38, 19, '#FBE4EA')
      + bub(180, 300, 62) + bub(96, 470, 34) + bub(1040, 250, 74) + bub(1120, 440, 38) + bub(286, 150, 36) + bub(938, 110, 30);
  },
  medspa(b, a) {                                             // one drop, still water
    let rip = '';
    [[560, 150], [440, 116], [320, 83], [200, 51]].forEach(([rx, ry], i) => { rip += `<ellipse cx="600" cy="690" rx="${rx}" ry="${ry}" fill="${['#DEC9C0', '#D3B6AA', '#C69F90', '#B58473'][i]}"/><ellipse cx="600" cy="${684}" rx="${rx - 9}" ry="${ry - 6}" fill="${['#E6D6CF', '#DEC9C0', '#D3B6AA', '#C69F90'][i]}"/>`; });
    return C(600, 400, 330, '#F3E9E4') + rip
      + G('translate(600 392) scale(1.12)', P('M0-270C60-150 142-66 142 44 142 128 78 190 0 190S-142 128-142 44C-142-66-60-150 0-270Z', '#A85A46') + P('M0-270C60-150 142-66 142 44 142 128 78 190 0 190 70 150 100 90 92 10 84-80 30-170 0-270Z', '#7B3A2B') + P('M-94 30C-90-20-60-66-36-100-44-50-60-10-60 40-60 80-40 110-20 130-66 120-98 84-94 30Z', '#E9BFB0') + C(-70, 122, 0, '#fff'))
      + G('translate(196 560) rotate(-18)', P('M0 0C40-150 150-220 260-210 250-90 150 20 0 0Z', '#5E7A68') + P('M0 0C80-60 170-140 260-210 250-90 150 20 0 0Z', '#47614F') + L('M0 0C80-70 160-140 236-192', '#8FAA97', 5))
      + G('translate(150 610) rotate(24)', P('M0 0C30-110 110-160 190-150 184-62 110 16 0 0Z', '#7E9A87') + P('M0 0C60-46 126-104 190-150 184-62 110 16 0 0Z', '#5E7A68'))
      + G('translate(980 690)', `<ellipse cx="14" cy="50" rx="190" ry="38" fill="#C9AFA4"/><ellipse cx="0" cy="8" rx="176" ry="58" fill="#6E5A56"/><ellipse cx="-14" cy="-4" rx="150" ry="40" fill="#857069"/><ellipse cx="6" cy="-74" rx="128" ry="46" fill="#A99790"/><ellipse cx="-4" cy="-84" rx="106" ry="31" fill="#BFB0AA"/><ellipse cx="-4" cy="-140" rx="82" ry="34" fill="#F6F0ED"/><ellipse cx="-10" cy="-147" rx="66" ry="22" fill="#FFFFFF"/>`);
  },
  bakery(b, a) {                                             // the tray, from above
    const cols = [['#B4234F', '#E0567F'], ['#4A1C22', '#7B3A3A'], ['#FFFFFF', '#FFFFFF'], ['#8DBF84', '#B2D8AB'], ['#F08FA9', '#F9BCCB']];
    const donut = (x, y, k, seed) => {
      const r = rng(seed), [c, hi] = cols[k]; let blob = '', pts = [];
      for (let i = 0; i < 12; i++) { const t = (i * Math.PI) / 6, q = pol(0, 0, 126 + (i % 2 ? 9 : -7) + r() * 8, t); pts.push(q); }
      pts.forEach((q, i) => { const m = pts[(i + 1) % 12], mid = [(q[0] + m[0]) / 2, (q[1] + m[1]) / 2]; blob += i ? `Q${n1(q[0])} ${n1(q[1])} ${n1(mid[0])} ${n1(mid[1])}` : `M${n1(mid[0])} ${n1(mid[1])}`; if (i === 11) blob += `Q${n1(pts[0][0])} ${n1(pts[0][1])} ${n1((pts[0][0] + pts[1][0]) / 2)} ${n1((pts[0][1] + pts[1][1]) / 2)}Z`; });
      let sp = '';
      if (k !== 3) for (let i = 0; i < 20; i++) { const t = i * 0.314 * 1 + r() * 0.2, [p, q] = pol(0, 0, 66 + r() * 42, t); sp += G(`translate(${n1(p)} ${n1(q)}) rotate(${Math.round(r() * 180)})`, R(-11, -4, 22, 8, 4, (k === 2 ? ['#B4234F', '#5DB7C9', '#8DBF84'] : k === 1 ? ['#F9BCCB', '#FFFFFF', '#E0567F'] : ['#FFFFFF', '#FBE3E8', '#8FD3DF'])[i % 3])); }
      else sp = [-70, -35, 0, 35, 70].map((d) => L(`M${d - 40}-120 ${d + 40} 120`, '#FFFFFF', 9, 'opacity=".9"')).join('');
      return G(`translate(${x} ${y})`, C(16, 22, 146, '#C98F8A', 'opacity=".55"') + C(0, 0, 146, '#D98F62') + C(0, 0, 146, 'none', 'stroke="#B96E45" stroke-width="6"')
        + `<defs><clipPath id="d${seed}"><path d="${blob}"/></clipPath></defs>` + P(blob, c) + `<g clip-path="url(#d${seed})">${L('M-92-40A100 100 0 0 1-10-98', hi, 16, 'opacity=".75"')}${sp}</g>` + C(0, 0, 47, '#B96E45') + C(4, 7, 40, '#F7DCD9') + P('M-38-6A40 40 0 0 1 42-4 44 44 0 0 0-38-6Z', '#C98F8A'));
    };
    let s = '';
    const K = [[0, 2, 1, 4], [3, 0, 2, 1], [4, 1, 0, 3]];
    for (let j = 0; j < 3; j++) for (let i = 0; i < 4; i++) s += donut(120 + i * 326 + (j % 2 ? -10 : 0), 150 + j * 318, K[j][i], j * 10 + i + 3);
    return s;
  },
};

/* the seasons: a light layer in front, thin in the middle so it never sits on the subject */
function season(id, trade) {
  const r = rng(id.length * 7919 + 11); let s = '';
  const spot = () => { let x, y; do { x = r() * 1200; y = r() * 900; } while (Math.hypot(x - 600, (y - 460) * 1.2) < 330); return [n1(x), n1(y)]; };
  if (id === 'winter') { for (let i = 0; i < 46; i++) { const [x, y] = spot(), q = 6 + r() * 15; s += C(x, y, n1(q), '#FFFFFF', `opacity="${n1(0.6 + r() * 0.4)}"`); } }
  if (id === 'spring') { for (let i = 0; i < 20; i++) { const [x, y] = spot(); s += G(`translate(${x} ${y}) rotate(${Math.round(r() * 360)}) scale(${n1(0.7 + r() * 0.8)})`, P('M0-26C20-22 22 6 0 24-22 6-20-22 0-26Z', i % 3 ? '#FFD3DF' : '#FFFFFF') + P('M0-26C20-22 22 6 0 24 8 6 8-10 0-26Z', '#F7A8BE')); } }
  if (id === 'summer' && trade !== 'landscaping') { s += G('translate(1150 40) scale(.86)', Array.from({ length: 12 }, (_, i) => G(`rotate(${i * 30})`, P('M-15-150H15L6-250H-6Z', '#FF7F50'))).join('') + C(0, 0, 128, '#FF7F50') + C(0, 0, 100, '#FF9E79')); }
  if (id === 'fall') { for (let i = 0; i < 18; i++) { const [x, y] = spot(), c = [['#D9481C', '#A93210'], ['#8F2A1C', '#6B1B11'], ['#E9763F', '#C2531F']][i % 3]; s += G(`translate(${x} ${y}) rotate(${Math.round(r() * 360)}) scale(${n1(0.8 + r() * 0.8)})`, P('M0-44C30-24 34 12 0 40-34 12-30-24 0-44Z', c[0]) + P('M0-44C30-24 34 12 0 40Z', c[1]) + L('M0-30V58', c[1], 4)); } }
  return s;
}
/* the camera: each flow frames the same drawing its own way, so a customer never gets the same picture twice in a row */
const CAM = { welcome: '0 0 1200 900', quote: '170 0 1000 750', winback: '30 0 940 705', reminder: '240 0 960 720', thanks: '100 0 1040 780' };   // always from the top edge: the email's header sits right on it

export function art(trade, o = {}) {
  const k = DRAW[trade] ? trade : 'barber', look = LOOKS[k], a = o.accent || look.accent, vb = CAM[o.flow] || CAM.welcome;
  const uid = o.uid || (k + (o.flow || '') + (o.n || ''));
  const body = R(-60, -60, 1320, 1020, 0, look.band) + DRAW[k](look.band, k === 'gym' ? look.on : (k === 'auto' && !o.accent ? '#F04A1C' : a)) + season(o.flow || '', k);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb}" width="1200" height="900" preserveAspectRatio="xMidYMid slice" role="img" aria-label="${look.name}">${body.replace(/id="([a-z]\d*)"/g, `id="$1-${uid}"`).replace(/url\(#([a-z]\d*)\)/g, `url(#$1-${uid})`)}</svg>`;
}
