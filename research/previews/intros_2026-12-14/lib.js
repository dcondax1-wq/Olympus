// shared helpers for the 5 intro previews: deterministic render(t) per page, frame-captured to video
const NS = 'http://www.w3.org/2000/svg';
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const eo3 = k => 1 - Math.pow(1 - k, 3), eo4 = k => 1 - Math.pow(1 - k, 4), ei3 = k => k * k * k;
const eio3 = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const eoExpo = k => k >= 1 ? 1 : 1 - Math.pow(2, -10 * k);
const $ = s => document.querySelector(s);
const set = (el, o) => { for (const k in o) el.setAttribute(k, o[k]); return el; };
function el(tag, o, parent) { const e = document.createElementNS(NS, tag); set(e, o || {}); if (parent) parent.appendChild(e); return e; }
// the Obsidian Peak mountain (icon coordinates 0..1024, summit 512,232) as SVG markup; ids prefixed
const RIDGE = [[546, 402], [512, 540], [566, 716], [540, 904]];
const P = a => a.map(p => p.join(',')).join(' ');
function mountainDefs(p) {
  return `<linearGradient id="${p}lit" x1="0" y1="0" x2=".3" y2="1"><stop offset="0" stop-color="#3d3947"/><stop offset=".55" stop-color="#1d1b23"/><stop offset="1" stop-color="#0a090c"/></linearGradient>
  <linearGradient id="${p}dark" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#121116"/><stop offset="1" stop-color="#020203"/></linearGradient>
  <linearGradient id="${p}edge" gradientUnits="userSpaceOnUse" x1="0" y1="232" x2="0" y2="904"><stop offset="0" stop-color="#fff6dc"/><stop offset=".35" stop-color="#e9d6a4" stop-opacity=".5"/><stop offset="1" stop-color="#f1c14b" stop-opacity="0"/></linearGradient>
  <linearGradient id="${p}rim" gradientUnits="userSpaceOnUse" x1="0" y1="232" x2="0" y2="760"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <linearGradient id="${p}snow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f0f8"/><stop offset="1" stop-color="#8a8494"/></linearGradient>`;
}
function mountainBody(p, o = {}) {
  const S = [512, 232];
  return `<g class="${p}back"><path d="M-300 1100 L-300 760 L0 720 L150 610 L262 476 L352 566 L420 540 L640 1100 Z" fill="#0d0c10"/>
   <path d="M0 720 L150 610 L262 476 L352 566 L420 540" fill="none" stroke="#fff" stroke-opacity=".07" stroke-width="3"/>
   <path d="M1324 1100 L1324 760 L1024 700 L900 600 L800 498 L700 600 L640 580 L420 1100 Z" fill="#0e0d12"/>
   <path d="M1024 700 L900 600 L800 498 L700 600 L640 580" fill="none" stroke="#fff" stroke-opacity=".07" stroke-width="3"/></g>
  <g class="${p}faces"><polygon points="${P([S, ...RIDGE, [96, 904]])}" fill="url(#${p}dark)"/>
   <polygon points="${P([S, [928, 904], ...RIDGE.slice().reverse()])}" fill="url(#${p}lit)"/>
   <polygon class="${p}snowR" points="512,232 599,372 578,400 563,386 546,402" fill="url(#${p}snow)" opacity=".8"/>
   <polygon class="${p}snowL" points="512,232 546,402 528,396 510,424 488,394 432,362" fill="#6f6a78" opacity=".33"/>
   <path d="M512 232 ${RIDGE.map(q => 'L' + q.join(' ')).join(' ')}" stroke="#fff" stroke-opacity=".06" stroke-width="3" fill="none"/></g>
  ${o.noEdge ? '' : `<path class="${p}edgeR" d="M512 232 L928 904" stroke="url(#${p}edge)" stroke-width="5" fill="none"/>
  <path class="${p}rimL" d="M512 232 L96 904" stroke="url(#${p}rim)" stroke-width="3" fill="none"/>`}`;
}
// phone placement: summit at (195, Y), scale K
const PLACE = (Y = 300, K = .62) => `translate(195 ${Y}) scale(${K}) translate(-512 -232)`;
const toPhone = (x, y, Y = 300, K = .62) => [195 + (x - 512) * K, Y + (y - 232) * K];
// a 4-point star path centred at 0,0 (v = vertical ray, h = horizontal, w = waist)
const starPath = (v, h, w = 7) => `M0 ${-v} Q${w} ${-w} ${h} 0 Q${w} ${w} 0 ${v} Q${-w} ${w} ${-h} 0 Q${-w} ${-w} 0 ${-v} Z`;
const STARDEFS = `<radialGradient id="glow"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".95"/><stop offset=".22" stop-color="#f1c14b" stop-opacity=".45"/><stop offset=".6" stop-color="#f1c14b" stop-opacity=".09"/><stop offset="1" stop-color="#f1c14b" stop-opacity="0"/></radialGradient>
  <radialGradient id="starfill"><stop offset="0" stop-color="#fffdf4"/><stop offset=".45" stop-color="#ffe9a8"/><stop offset="1" stop-color="#f1c14b"/></radialGradient>`;
// the Home underneath + its reveal (k 0..1)
function homeReveal(k, from = .955) {
  const h = $('#home'); h.style.opacity = eo3(k); h.style.transform = `scale(${lerp(from, 1, eo3(k))})`;
}
// live play when opened by hand (?play): loops
window.addEventListener('load', () => { if (!/play/.test(location.search)) return; const t0 = performance.now();
  const loop = () => { const t = ((performance.now() - t0) / 1000) % (window.T + .6); render(Math.min(t, window.T)); requestAnimationFrame(loop); }; loop(); });
