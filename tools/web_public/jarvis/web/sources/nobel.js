// NOBEL PRIZES out of the foundation's own list (2027-01-01). Leaves the phone: the year and the field.
// Terms https://www.nobelprize.org/about/terms-of-use-for-api-nobelprize-org-and-data-nobelprize-org/ : free to use, CC0, do not alter the data; no key, no stated limit.
import { at, tidy, list } from './kit.js';
const F = { peace: ['pea', 'Nobel Peace Prize'], physics: ['phy', 'Nobel Prize in Physics'], chemistry: ['che', 'Nobel Prize in Chemistry'], medicine: ['med', 'Nobel Prize in Medicine'], physiology: ['med', 'Nobel Prize in Medicine'], literature: ['lit', 'Nobel Prize in Literature'], economics: ['eco', 'Nobel Prize in Economics'], economy: ['eco', 'Nobel Prize in Economics'] }, K = Object.keys(F).join('|');
const RX = new RegExp(`^(?:who (?:won|got|received|was awarded|has won)|(?:the )?winners? of) (?:the )?(?:(last|latest|most recent|19\\d\\d|20\\d\\d) )?(?:nobel (${K}) prize|(${K}) nobel(?: prize)?|nobel(?: prize)? (?:in|for) (${K}))(?: (?:in |of )?(19\\d\\d|20\\d\\d|last year|this year))?$`);
export function createNobel({ net, now = () => new Date() }) {
  async function run(k, y0) {
    const t = at(now), get = async (y) => { const d = await net.json(`https://api.nobelprize.org/2.1/nobelPrizes?nobelPrizeYear=${y}&nobelPrizeCategory=${F[k][0]}`), p = ((d && d.nobelPrizes) || [])[0]; return p && (p.laureates || []).length ? p : null; }; let p = null, y = y0;
    if (y) p = await get(y); else { y = t.getFullYear() - (t.getMonth() < 9 ? 1 : 0); p = await get(y) || await get(--y); } if (!p) return null;
    const N = p.laureates.map((l) => tidy(((l.knownName || l.orgName || {}).en) || '', 90).replace(/\.$/, '')).filter(Boolean), m = p.laureates.map((l) => (l.motivation || {}).en).filter(Boolean), one = new Set(m).size === 1, w = one ? tidy(m[0], 190).replace(/\.$/, '') : ''; if (!N.length) return null;
    const s = `${list(N)} won the ${y} ${F[k][1]}${w ? `, ${/^for\b/.test(w) ? '' : 'for '}${w}` : ''}.`; return { text: s, say: s, from: `Nobel Prize Outreach, prize of ${y}`, links: [{ href: `https://www.nobelprize.org/prizes/${{ pea: 'peace', phy: 'physics', che: 'chemistry', med: 'medicine', lit: 'literature', eco: 'economic-sciences' }[F[k][0]]}/${y}/summary/`, label: `The ${y} prize` }] };
  }
  return { match(q) { const m = RX.exec(q); if (!m) return null; const k = m[2] || m[3] || m[4], w = m[5] || m[1] || '', T = at(now).getFullYear(), y = /^\d/.test(w) ? +w : w === 'last year' ? T - 1 : w === 'this year' ? T : 0; return y && (y < 1901 || y > T) ? null : { id: 'nobel', subject: `${F[k][1]}${y ? ' ' + y : ''}`, run: () => run(k, y) }; } };
}
