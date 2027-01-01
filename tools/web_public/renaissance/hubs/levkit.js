/* Wave 12-26, lane d-leverage: small helpers the two hubs share (month names, the 'what followed' bars). No data is read here. */
import { H } from './hubs.js?v=13';
export const $ = (id) => document.getElementById(id);
export const mon = (s) => H.MON[+s.slice(5, 7) - 1] + ' ' + s.slice(0, 4);
export const sg = (x, d = 0) => (x < 0 ? '−' : '+') + Math.abs(x).toFixed(d);
export const addM = (s, k) => { const n = +s.slice(0, 4) * 12 + +s.slice(5, 7) - 1 + k; return Math.floor(n / 12) + '-' + String(n % 12 + 1).padStart(2, '0'); };
export const noFile = () => { document.body.classList.add('lv-nodata'); throw new Error('the data file has not reached this phone yet'); };
/** the average next year by bucket; the upright line = any month at all, the notch at 0 is where the bar starts */
export function bars(box, F, names, now) {
  const lo = Math.min(0, ...F.rows.map((r) => r.mean), F.all.mean), hi = Math.max(...F.rows.map((r) => r.mean), F.all.mean), at = (v) => 100 * (v - lo) / (hi - lo);
  F.rows.forEach((r, i) => {
    const d = document.createElement('div'); if (i === now) d.className = 'is-now';
    d.innerHTML = '<em></em><b></b><span class="lv-tr"><i></i><u></u></span>';
    d.firstChild.textContent = names[i] + (i === now ? ' (now)' : ''); d.children[1].textContent = sg(r.mean) + '% · up ' + r.up + ' of 100';
    const b = d.querySelector('i'); b.style.left = at(Math.min(0, r.mean)) + '%'; b.style.width = Math.max(0.8, Math.abs(at(r.mean) - at(0))) + '%'; if (r.mean < 0) b.className = 'dn';
    d.querySelector('u').style.left = at(F.all.mean) + '%'; box.appendChild(d);
  });
}
