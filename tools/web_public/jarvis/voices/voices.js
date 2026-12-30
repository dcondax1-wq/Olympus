// The voices JARVIS can have and the files they are made of. Every address is pinned to one version and every file is checked against its fingerprint
// before it is used. Stock voices from a licensed catalogue (Gradium, Apache-2.0), made by their owners for this use: nobody's voice is copied here.
//   small = quick, about 7 MB, speaks a few seconds after the first visit and covers slow phones     big = the best sound, about 70 MB, once
const GR = 'https://huggingface.co/gradium/', PV = GR + 'phonon-voices/resolve/6eb682034a8b7ddf8b0cc14664975b93f1bcb403/voices/', PM = GR + 'phonon-31m-en/resolve/a924866d9e6e2ad91fc3c797d3ef28587f021026/';
const MESM = 'https://huggingface.co/mesmertech/mesm-tts/resolve/ddaed5ab13f595e2913afa1915325c9ee3c14ed0/web/voices/', JS = 'https://cdn.jsdelivr.net/npm/phonon-tts@0.10.2/wasm/';
const f = (url, bytes, sha) => ({ url, bytes, sha }), who = (id, sha) => f(PV + id + '.safetensors', 256136, sha);
const edwin = f(new URL('./edwin.pdn', import.meta.url).href, 6914412, '504402db4acb29f69e73247a8782b13d9ef22a881de94f53c2f6802c51f5d38c');
export const DEFAULT = 'edwin';
export const VOICES = {
  edwin: { name: 'Edwin', about: 'British man. Calm and exact.', small: edwin, big: who('zUCxzrOrugTSis03', 'ff1d0735b8b45710462b1d1f846da040f970c6eb62c7c2f36dbfb8e5bde74f1e') },
  reuben: { name: 'Reuben', about: 'British man. Deeper and slower.', small: edwin, depth: 0.86, big: who('CF0NgaMwHMMrHZn0', 'dc537478eaadc1a5257fcda2e3501ab81e14c111a5d95a5838f350db2afd0f1a') },
  hugh: { name: 'Hugh', about: 'British man. Softer, closer.', small: f(MESM + 'hugh.pdn', 5753308, '4d6e7ec992c973ef097fbc08b838367160708f6f1a1ce0ddc31eef086f94e328'), big: who('YyKcxPG7iIgS3jsK', '3169d74b47a54d1eb15e4c243f56393abe9fe90c7e1c308ecf96ee67618b152a') },
  bryony: { name: 'Bryony', about: 'British woman. Warm.', small: f(MESM + 'bryony.pdn', 5753308, '78e91f5027a260912d360632f7e72f5e1121b69f3a371a3b520a48c893e25c32'), big: who('gfP44RlHwr2kEwk7', 'bcc207a73b7885e45b49ab633d3377a10158292e3a7cef9cd6764ad107f1cb9b') },
};
// People who are not JARVIS: the shop owners of the practice calls (bizpack/room.js). American stock voices of the same catalogue, 0.25 MB each once the big voice is here.
const bryony = VOICES.bryony.small, man = (id, sha, depth) => ({ small: edwin, depth, big: who(id, sha) }), woman = (id, sha, depth) => ({ small: bryony, depth, big: who(id, sha) });
const CAST = {
  ray: man('0zLApsZfVLLNaEGl', 'dc1341c8937af5534e6bbcc5c0fc5e7c10312229b59061228074f93683fe2261', 0.94), marco: man('LMDIYE0Oa377Qh6Z', '45c582673cb20edb04ddcca2b5a8865ddfb0a82599efadb269021e87d20fbdd4', 1.05),
  walt: man('qIxlZ7Ei8KvWlyQH', '6e04b84d3ae8751b22bca0a4f63936f9cb648f4f2182b2d0788071ea1c0b68a1', 0.86), frank: man('d9XCyhjo4JhkHF1d', 'eab20e4f159b48cfbc01b1885804e24f681f80e7a64f909182763a4e3361bee8', 0.9),
  lou: man('_6Aslh2DxfmnRLmP', 'beae9e4030efce0a935fcb0f807dc0784d598bcaa87ad4aacb047436b1eaa411', 0.97), gus: man('40QrMVgAxFiUnP9f', '0de1098d1051686a138d068e83ff09deb5053328bc74ec9541a1fdb90bfc24da', 0.92),
  denise: woman('bXwrkHhURL1VFJdG', 'a879938aa9a2df0a8220bdadef88137929f71e887bd91e7db205bd5fa11661d2', 1), priya: woman('4SZHfMpw-p46Ywgs', '6b3da6e2d796a20c51af892c482bd6509fb88267a221aff83c870843dee2a123', 1.06), tina: woman('nGzMHMPAWGaJFHOo', 'a0c3dcb91b2247eca56536be9ae8e8becc1c807b1136c5fe101552d6a155b24a', 0.93),
};
export const voiceOf = (id) => VOICES[id] || CAST[id] || VOICES[DEFAULT];
export const BIG = {
  model: f(PM + 'model.q8.gguf', 64512352, 'a7d9aad2cd6dc66473f24a08bc6d2939030ef4d751ef82349361fbef3272dbae'),
  words: f(PM + 'tokenizer.json', 277967, '691a00068fa7b989f2f3e5ae5daa2d1a5bb319f2d5360deafcfb19a8bb6e7936'),
  config: f(PM + 'config.json', 4634, 'b5d0f88353638370d94035b7d73d7d6577c0554d78f8d7ecfd40490aae39ae85'),
  safari: f(JS + 'phonon_tts_simd_bg.wasm', 5442878, 'aa9643e4980e3fa1315966caa3defaee90b02c1e1f2c235c10f44a393f1efd90'),
  chrome: f(JS + 'phonon_tts_bg.wasm', 5459837, 'dc707e6d8cb749a4361dbc5c793735c4e0d59aa5285bb779744dc0c22e241b48'),
};
export const CACHE = 'olympus-voice-v2', PART = 4 << 20;
const hex = (b) => Array.from(new Uint8Array(b), (x) => x.toString(16).padStart(2, '0')).join('');

/** one file, in parts of 4 MB kept on this device: closed half way, it goes on where it stopped. on(bytes so far) */
export async function get(file, on) {
  const store = await caches.open(CACHE).catch(() => null), n = Math.ceil(file.bytes / PART), out = new Uint8Array(file.bytes), key = (i) => `https://olympus.local/voice/${file.sha}/${i}`;
  for (let i = 0; i < n; i++) {
    const a = i * PART, b = Math.min(file.bytes, a + PART); let buf = null;
    const kept = store && await store.match(key(i)); if (kept) buf = await kept.arrayBuffer();
    for (let tries = 0; !buf || buf.byteLength !== b - a; tries++) {
      if (tries) { if (tries > 5) throw new Error('download'); await new Promise((ok) => setTimeout(ok, 1500 * 2 ** tries)); }
      try {
        const r = await fetch(file.url, n > 1 ? { headers: { Range: `bytes=${a}-${b - 1}` } } : {}); if (!r.ok) continue;
        buf = await r.arrayBuffer(); if (buf.byteLength === file.bytes && n > 1) buf = buf.slice(a, b);          // a server that sends the whole file each time
        if (store && buf.byteLength === b - a) await store.put(key(i), new Response(buf)).catch(() => null);
      } catch (e) { buf = null; }
    }
    out.set(new Uint8Array(buf), a); if (on) on(b);
  }
  if (hex(await crypto.subtle.digest('SHA-256', out)) !== file.sha) { for (let i = 0; store && i < n; i++) await store.delete(key(i)); throw new Error('fingerprint'); }
  return out;
}
/** is all of it on this device already? */
export async function has(file) { const c = await caches.open(CACHE).catch(() => null); if (!c) return false; for (let i = 0; i < Math.ceil(file.bytes / PART); i++) if (!(await c.match(`https://olympus.local/voice/${file.sha}/${i}`))) return false; return true; }
