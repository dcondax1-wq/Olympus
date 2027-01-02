// What the second brain is made of: his own private vault with the key on this device (os/notes.js vaultMap(): .olympus/map.json, tools/vault_map.py), else the public
// trading map (kgraph.json). Both become the same thing. Nothing here writes, and nothing private is ever in this site.
export const AREAS = ['Trading', 'Videos', 'Research', 'Money', 'Claude', 'Talks', 'Core'];
const OLD = { hub: ['Core', 6], strategy: ['Strategies', 0], account: ['Accounts', 0], lesson: ['Lessons and rules', 0], rule: ['Lessons and rules', 0], decide: ['Decisions', 3], family: ['Research', 2], research: ['Research', 2], news: ['News and markets', 0], markets: ['News and markets', 0], finding: ['Findings', 2], business: ['Business', 3], month: ['Weeks and months', 0], week: ['Weeks and months', 0], day: ['Days', 0], trade: ['Trades', 0], app: ['Dashboards', 6] };
export const hasKey = () => { try { const c = JSON.parse(localStorage.getItem('jarvis.vault') || 'null'); return !!(c && c.token && c.repo); } catch (e) { return false; } };
/** without his key this page shows no dollars at all: only the part of a line that has them is left out */
export const noMoney = (t) => String(t || '').split(' · ').map((x) => x.split('. ').map((y) => y.split('; ').filter((z) => !/\$/.test(z)).join('; ')).filter(Boolean).join('. ')).filter((x) => /[a-z]{2}/i.test(x)).join(' · ');
async function open_() {
  const r = await fetch('kgraph.json', { cache: 'no-cache' }); if (!r.ok) throw new Error('The notes did not load.'); const d = await r.json(), F = [], at = new Map(), of = d.g.map((g) => { const [n, a] = OLD[g[0]] || [g[1], 6], k = n; if (!at.has(k)) { at.set(k, F.length); F.push([n, a]); } return at.get(k); });
  return { a: AREAS, g: F, n: d.n.map((x) => [x[1] || x[0], of[x[2]], x[3], x[7] || '', noMoney(x[6]), '']), e: d.e };
}
/** -> { mine, why, areas, folders: [name, area], N, title[], folder[], area[], links[], date[], line[], path[], E: Uint32Array [a,b,...], when: Float32Array, days: sorted dates, near(i) } */
export async function load() {
  let d = null, why = ''; if (hasKey()) { try { d = await (await import('../os/notes.js?v=6')).vaultMap(); } catch (e) { why = e.said || 'Your notes did not open. Check the connection.'; } } const mine = !!d; if (!d) d = await open_();
  const N = d.n.length, E = Uint32Array.from(d.e), col = (k) => d.n.map((x) => x[k]), folder = col(1), date = col(3), o = { mine, why, areas: d.a, folders: d.g, N, title: col(0), folder, area: folder.map((f) => d.g[f][1]), links: col(2), date, line: col(4), path: col(5), E }; return weave(o);
}
/** notes that are newer than the map ([{ title, folder, date, line, path, to: [the notes it links to] }]), put behind the others */
export function add(D, L) { const E = Array.from(D.E); for (const x of L) { const i = D.N++; D.title.push(x.title); D.folder.push(x.folder); D.area.push(D.folders[x.folder][1]); D.links.push(0); D.date.push(x.date || ''); D.line.push(x.line || ''); D.path.push(x.path || ''); for (const j of new Set(x.to || [])) if (j !== i && j >= 0 && j < i) { E.push(j, i); D.links[j]++; D.links[i]++; } } D.E = Uint32Array.from(E); return weave(D); }
/** who is linked to whom, and every note's place in time: worked out once */
function weave(o) {
  const { N, E, date } = o;
  const at = new Uint32Array(N + 1); for (const x of E) at[x + 1]++; for (let i = 0; i < N; i++) at[i + 1] += at[i]; const fill = at.slice(), to = new Uint32Array(E.length), by = new Uint32Array(E.length); for (let k = 0; k < E.length; k += 2) { const a = E[k], b = E[k + 1]; to[fill[a]] = b; by[fill[a]++] = k / 2; to[fill[b]] = a; by[fill[b]++] = k / 2; }
  o.near = (i) => Array.from(to.subarray(at[i], at[i + 1])); o.deg = (i) => at[i + 1] - at[i]; o.other = (i, k) => to[at[i] + k]; o.wires = (i) => Array.from(by.subarray(at[i], at[i + 1]));
  // its place in time; a note without a date, or about a day still to come, stands where the notes it links to stand
  const now = new Date(), today = new Date(now - now.getTimezoneOffset() * 6e4).toISOString().slice(0, 10), T = [...Array(N).keys()].filter((i) => date[i] && date[i] <= today).sort((a, b) => (date[a] < date[b] ? -1 : date[a] > date[b] ? 1 : a - b)), when = new Float32Array(N).fill(-1); T.forEach((i, k) => { when[i] = k / Math.max(1, T.length - 1); }); for (let i = 0; i < N; i++) if (when[i] < 0) { const L = o.near(i).filter((j) => date[j] && date[j] <= today); when[i] = L.length ? L.reduce((s, j) => s + when[j], 0) / L.length : .5; } o.when = when; o.days = T.map((i) => date[i]); return o;
}
