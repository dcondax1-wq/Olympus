/* Timers and reminders JARVIS keeps himself while his window or its menu bar item is alive (APPHANDS). A PC has no Reminders program; a Mac timer does not need one.
 * Kept on this computer. What came due while he was closed is said once, when he is back. */
const KEY = 'jarvis.hands.later.v1';
export function createLater({ storage, ring, now = Date.now, every = 5000 }) {
  let L = []; try { const x = JSON.parse(storage.getItem(KEY) || '[]'); if (Array.isArray(x)) L = x.filter((r) => r && Number.isFinite(r.at) && typeof r.text === 'string'); } catch (e) { /* fresh */ }
  const save = () => { try { storage.setItem(KEY, JSON.stringify(L.slice(-60))); } catch (e) { /* this visit only */ } };
  function look() {
    const t = now(), due = L.filter((r) => r.at <= t); if (!due.length) return 0; L = L.filter((r) => r.at > t); save();
    for (const r of due) ring({ ...r, late: t - r.at > 120000 }); return due.length;
  }
  const h = setInterval(look, every); if (h.unref) h.unref();
  return {
    add(text, at, kind) { const r = { id: now().toString(36) + Math.random().toString(36).slice(2, 6), text: String(text).slice(0, 300), at, kind: kind || 'reminder' }; L.push(r); save(); return r; },
    list: () => L.slice().sort((a, b) => a.at - b.at), look, stop: () => clearInterval(h),
    drop(words) { const w = String(words || '').toLowerCase(), n = L.length; L = L.filter((r) => !(!w || r.kind === w || r.text.toLowerCase().includes(w))); save(); return n - L.length; },
  };
}
