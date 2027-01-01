// BEFORE THE ENGINE IS AWAKE (team PHONE, 2027-01-01): "open YouTube and search lofi" typed in the first second opens in that key press. act.js is asked first for every sentence, so it asks here.
// Only on JARVIS's own page. Once the engine is there (window.OS) the teams' list asks the same part first (extra/index.js), and this file says nothing any more.
export function createDoors() {
  const W = typeof window !== 'undefined' && window.document && typeof window.document.getElementById === 'function' ? window : null, D = W && W.document;
  const part = W && !W.OS && D.getElementById('ask') && D.getElementById('q') ? import('./extra/phone.js').then((m) => (m.early ? m.early() : null)).catch(() => null) : null;
  return async (text) => {
    if (!part || W.OS) return null;
    try { const P = await Promise.race([part, new Promise((ok) => setTimeout(ok, 2500, null))]); return P && (!W.OLYMPUS_KEY || P.pressed(text)) ? P.hear(String(text || '').slice(0, 400)) : null; } catch (_) { return null; }
  };
}
