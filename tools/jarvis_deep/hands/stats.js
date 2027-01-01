/* The SYSTEM CORE panel with the numbers of his own computer (APPHANDS): processor, memory, disk, battery, read with the system's own small programs, nothing stored.
 * Same shape as the site (renaissance/reactor-stats.js): { on, asked, name, cpu, ram, disk, battery, up }, each 0..100 or null, never a guess. The page takes them from window.JSTATS. */
const pct = (v) => (typeof v === 'number' && isFinite(v) && v >= 0 && v <= 100 ? Math.round(v) : null), num = (re, t) => { const m = re.exec(t || ''); return m ? Number(m[1]) : NaN; };
/** what top, vm_stat, df and pmset print -> the numbers */
export function macStats({ top, vm, df, batt, total }) {
  const idle = Number((String(top || '').match(/([\d.]+)% idle/g) || []).pop()?.split('%')[0] ?? NaN), page = num(/page size of (\d+) bytes/, vm), free = num(/Pages free:\s+(\d+)/, vm) + num(/Pages inactive:\s+(\d+)/, vm), D = (String(df || '').trim().split('\n').pop() || '').trim().split(/\s+/), used = Number(D[2]), left = Number(D[3]);
  return { cpu: pct(100 - idle), ram: pct(100 - (100 * free * page) / total), disk: pct((100 * used) / (used + left)), battery: pct(num(/(\d{1,3})%/, batt)) };
}
export const winStats = (j) => ({ cpu: pct(j && j.cpu), ram: pct(j && j.ram), disk: pct(j && j.disk), battery: pct(j && j.battery) });
export const words = (s, word) => [[s.battery, `battery ${s.battery}%`], [s.cpu, `processor ${s.cpu}%`], [s.ram, `memory ${s.ram}% in use`], [s.disk, `disk ${s.disk}% full`]].filter((x) => x[0] !== null).map((x) => x[1]).join(', ').replace(/^./, (c) => c.toUpperCase()) + (word ? ` on this ${word}.` : '.');
/** asks again and again, only while he can see it and only after his Allow; two misses in a row = the panel says "--" and it rests longer */
export function createStats({ read, allowed, doc, every, put }) {
  let t = 0, miss = 0, busy = false, dead = false; const next = (ms) => { clearTimeout(t); if (!dead) { t = setTimeout(go, ms); if (t.unref) t.unref(); } };
  async function go() {
    if (busy || dead) return; if (doc.visibilityState === 'hidden' || !await allowed()) return next(every); busy = true;
    try { const s = await read(); miss = 0; put({ on: true, asked: true, name: '', up: null, ...s }); } catch (e) { if (++miss === 2) put({ on: false, asked: true }); } busy = false; next(every * Math.min(10, 1 + miss * 2));
  }
  return { go, stop() { dead = true; clearTimeout(t); } };
}
