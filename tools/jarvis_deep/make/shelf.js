/* The shelf of made things (APPMAKE, 2027-01-02). Every thing in full, on every device of his: data/users/<uid>/_made/t/<id> is the card (title, kind, which version), its pages lie in .../v/<n>-<part>
 * as text of at most 84,000 letters (a document holds 256 KiB). First the pages are written, then the card: a cut line never leaves a card without its pages. 20 versions back. Without a database: this
 * screen only, and it says so (`kept` is false). One write at a time. */
const PIECE = 84000, KEEP = 20, copy = (x) => JSON.parse(JSON.stringify(x));
const LATE = (p, ms) => { let t; return Promise.race([p, new Promise((a, b) => { t = setTimeout(() => b(new Error('late')), ms); })]).finally(() => clearTimeout(t)); };
export function createShelf(env = {}) {
  /* env is read when it is needed: on the page the database and his id come a moment later */
  const T = env.now || Date.now, heads = new Map(), full = new Map(), srcs = new Map(), base = () => (env.db && env.uid ? `data/users/${env.uid}/_made/t` : ''), late = !!(Object.getOwnPropertyDescriptor(env, 'db') || {}).get; let line = Promise.resolve(), ok = true, ready = null;
  /* photos are kept once beside the versions, never inside them */
  const bare = (t) => (t.pics ? { ...t, pics: Object.fromEntries(Object.entries(t.pics).map(([k, { src, ...m }]) => [k, m])) } : t);
  const photos = async (B, h, t) => { for (const [k, p] of Object.entries(t.pics || {})) { if (!p.src || (h.px || {})[k]) continue; const n = Math.ceil(p.src.length / PIECE); for (let i = 0; i < n; i++) await write(`${B}/${h.id}/v/pic-${k}-${i}`, { s: p.src.slice(i * PIECE, (i + 1) * PIECE) }); h.px = { ...(h.px || {}), [k]: n }; } };
  const queue = (f) => { const p = line.then(f, f); line = p.catch(() => {}); return p; }, strip = (h) => { const { loose, ...x } = h; return x; };
  const write = (path, d) => LATE(Promise.resolve(env.db.doc(path).set(d)), 20000);
  const load = () => ready || (ready = (async () => { for (let i = 0; late && i < 60 && !base(); i++) await new Promise((a) => setTimeout(a, 250)); if (!base()) { ready = late ? null : ready; return; } try { const s = await LATE(Promise.resolve(env.db.collection(base()).get()), 12000); for (const d of s.docs || []) { const h = d.data && d.data(); if (h && h.id && h.kind && !heads.has(h.id)) heads.set(h.id, copy(h)); } ok = true; for (const h of heads.values()) if (h.loose) await pages(h); } catch (e) { ok = false; ready = null; } })());
  const key = (id, v) => `${id}@${v}`, entry = (h, v) => (h.vs || []).find((x) => x.v === v);
  /** keeps it as a new version (over = the version on the table is written over: drafts, numbers he moved) -> the thing with its v */
  async function save(t, note, over) {
    const was = heads.get(t.id), at = T(), v = over && was ? was.v : was ? Math.max(...was.vs.map((x) => x.v)) + 1 : 1, thing = { ...copy(t), v, at }, text = JSON.stringify(bare(thing)), L = []; for (const [k, p] of Object.entries(thing.pics || {})) if (p.src) srcs.set(`${t.id}/${k}`, p.src); for (let i = 0; i < text.length; i += PIECE) L.push(text.slice(i, i + PIECE));
    const vs = (was ? was.vs : []).filter((x) => x.v !== v).concat({ v, n: L.length, note: String(note || (over && was && entry(was, v) || {}).note || '').slice(0, 120), at, from: over && was && entry(was, v) ? entry(was, v).from : was ? was.v : 0 }).sort((a, b) => a.v - b.v), old = vs.slice(0, Math.max(0, vs.length - KEEP)), before = was && entry(was, v);
    const h = { id: t.id, kind: t.kind, sub: (t.spec && t.spec.sub) || '', title: t.title, topic: (t.spec && t.spec.topic) || '', v, at, made: was ? was.made : at, state: t.state || '', vs: vs.slice(-KEEP), ...(was && was.px ? { px: was.px } : {}), fwd: over && was ? was.fwd || [] : [], gone: false }; heads.set(t.id, h); full.set(key(t.id, v), thing);
    h.loose = !base(); if (base()) await queue(async () => { const B = base(); try { await photos(B, h, thing); for (let i = 0; i < L.length; i++) await write(`${B}/${t.id}/v/${v}-${i}`, { s: L[i] }); await write(`${B}/${t.id}`, strip(h)); ok = true; h.loose = false; const gone = []; for (const o of old) for (let i = 0; i < o.n; i++) gone.push(`${o.v}-${i}`); if (before && before.n > L.length) for (let i = L.length; i < before.n; i++) gone.push(`${v}-${i}`); for (const k of gone) await LATE(Promise.resolve(env.db.doc(`${B}/${t.id}/v/${k}`).delete()), 12000).catch(() => {}); } catch (e) { ok = false; h.loose = true; } });
    for (const o of old) full.delete(key(t.id, o.v)); return thing;
  }
  /* what was made before the database was there goes in now: every version that is still in hand */
  const pages = (h) => queue(async () => { const B = base(); try { for (const e of h.vs) { const t = full.get(key(h.id, e.v)); if (!t) continue; await photos(B, h, t); const text = JSON.stringify(bare(t)); for (let i = 0; i < e.n; i++) await write(`${B}/${h.id}/v/${e.v}-${i}`, { s: text.slice(i * PIECE, (i + 1) * PIECE) }); } await write(`${B}/${h.id}`, strip(h)); h.loose = false; } catch (e) { ok = false; } });
  const card = (h) => queue(async () => { if (!base()) return; try { await write(`${base()}/${h.id}`, strip(h)); ok = true; } catch (e) { ok = false; } });
  async function open(id, v) {
    await load(); const h = heads.get(id); if (!h) return null; v = v || h.v; const have = full.get(key(id, v)); if (have) return copy(have); const e = entry(h, v); if (!e || !base()) return null;
    try { const L = await Promise.all(Array.from({ length: e.n }, (_, i) => LATE(Promise.resolve(env.db.doc(`${base()}/${id}/v/${v}-${i}`).get()), 15000))); if (L.some((s) => !s.exists)) return null; const t = JSON.parse(L.map((s) => s.data().s).join('')); for (const [k, p] of Object.entries(t.pics || {})) { const at = `${id}/${k}`; if (!srcs.has(at)) { const n = (h.px || {})[k] || 0, Q = await Promise.all(Array.from({ length: n }, (_, i) => LATE(Promise.resolve(env.db.doc(`${base()}/${id}/v/pic-${k}-${i}`).get()), 15000))); if (n && Q.every((s) => s.exists)) srcs.set(at, Q.map((s) => s.data().s).join('')); } if (srcs.has(at)) p.src = srcs.get(at); } full.set(key(id, v), t); return copy(t); } catch (x) { return null; }
  }
  return {
    load, save, open, taken: (id) => [...Object.keys((heads.get(id) || {}).px || {}), ...[...srcs.keys()].filter((k) => k.startsWith(id + '/')).map((k) => k.slice(id.length + 1))], card: (id) => heads.get(id) || null, get kept() { return ok && !!base(); }, idle: () => line,
    list: () => [...heads.values()].filter((h) => !h.gone).sort((a, b) => b.at - a.at).map((h) => ({ id: h.id, kind: h.kind, sub: h.sub, title: h.title, topic: h.topic, v: h.v, at: h.at, state: h.state })),
    versions: (id) => { const h = heads.get(id); return h ? h.vs.slice().reverse().map(({ v, at, note }) => ({ v, at, note })) : []; },
    /** one step back / forward: only the card moves, nothing is lost */
    async step(id, back) { await load(); const h = heads.get(id); if (!h) return null; const e = entry(h, h.v), to = back ? e && entry(h, e.from) && e.from : (h.fwd || [])[(h.fwd || []).length - 1]; if (!to || !entry(h, to)) return null; const t = await open(id, to); if (!t) return null; h.fwd = back ? [...(h.fwd || []), h.v] : h.fwd.slice(0, -1); h.v = to; h.title = t.title; h.at = T(); h.state = t.state || ''; await card(h); return t; },
    async hide(id, gone) { await load(); const h = heads.get(id); if (!h) return false; h.gone = !!gone; h.at = gone ? h.at : T(); await card(h); return true; }, now: (id) => { const h = heads.get(id); return (h && full.get(key(id, h.v))) || null; },
  };
}
