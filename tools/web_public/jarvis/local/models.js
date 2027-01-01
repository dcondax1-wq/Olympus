// THE SIZES of the brain he can keep on a device (docs/os/brief/JARVIS_0101P.md, LOCAL). Pure: no network, no page. Everything a machine can or cannot do is decided here, before one byte is fetched.
// Qwen3 by Alibaba's Qwen team, Apache-2.0 (the licence tag of Qwen/Qwen3-0.6B, -1.7B and -4B on huggingface.co, read 2027-01-01), made ready for WebGPU by the MLC team (mlc-ai on huggingface.co).
// The address names one exact version (a commit), so the files can never change under him. mb = what comes over the line, ram = what it holds while he answers (the library's own number).
const HF = 'https://huggingface.co/mlc-ai/', LIB = 'https://raw.githubusercontent.com/mlc-ai/binary-mlc-llm-libs/main/web-llm-models/v0_2_87/base/';
/** the only places the worker may fetch from, and only after his tap (worker.js) */
export const PLACES = [HF, LIB];
const rec = (id, sha, ctx) => ({ model: `${HF}${id}/resolve/${sha}/`, model_id: id, model_lib: `${LIB}${id.replace(/-MLC$/, '')}_cs1k-webgpu.wasm`, required_features: ['shader-f16'], overrides: { context_window_size: ctx } });
export const MODELS = [
  { id: 'small', name: 'Quick', what: 'Fast. Good for talking, ideas and short texts. Weak on facts.', mb: 352, ram: 1400, grade: 1, by: 'Qwen3 0.6B', ctx: 2048, rec: rec('Qwen3-0.6B-q4f16_1-MLC', '8c14ce481d4c692769976ad52afea453a102df19', 2048) },
  { id: 'mid', name: 'Smart', what: 'The best balance for a computer.', mb: 984, ram: 2040, grade: 2, by: 'Qwen3 1.7B', ctx: 4096, rec: rec('Qwen3-1.7B-q4f16_1-MLC', '80b3abcec6c3b3f5355dc0cc99cc4fb578f192bc', 4096) },
  { id: 'big', name: 'Best', what: 'The cleverest. For a computer with 16 GB of memory.', mb: 2279, ram: 3440, grade: 3, by: 'Qwen3 4B', ctx: 4096, rec: rec('Qwen3-4B-q4f16_1-MLC', 'a5c9fab855e3ccbdfed2e7e69683d75f30332161', 4096) },
];
export const byId = (id) => MODELS.find((m) => m.id === id) || null;
export const size = (mb) => (mb >= 1000 ? `${(mb / 1000).toFixed(1)} GB` : `${Math.round(mb)} MB`);

/** which machine this is: 'iphone' | 'ipad' | 'android' | 'mac' | 'windows' | 'other' */
export function machine(nav) {
  const n = nav || {}, ua = String(n.userAgent || ''), p = String((n.userAgentData && n.userAgentData.platform) || n.platform || ''), touch = (n.maxTouchPoints || 0) > 1;
  if (/iPhone|iPod/.test(ua) || /iPhone/.test(p)) return 'iphone';
  if (/iPad/.test(ua) || (/Mac/i.test(p) && touch)) return 'ipad';          // an iPad calls itself a Mac
  if (/Android/i.test(ua)) return 'android';
  return /mac/i.test(p || ua) ? 'mac' : /win/i.test(p || ua) ? 'windows' : 'other';
}
/** what this machine may be offered -> [{ ...model, best, note }]. An iPhone closes a page that takes too much: only the small one there */
export function offers(nav) {
  const k = machine(nav), gb = Number((nav || {}).deviceMemory) || 0, hand = /^(iphone|ipad|android)$/.test(k);          // deviceMemory: Chrome only, and 8 can mean "8 or more"
  const may = hand ? ['small'] : gb && gb < 8 ? ['small'] : ['small', 'mid', 'big'], best = hand || (gb && gb < 8) || (k === 'windows' && gb <= 8) ? 'small' : gb > 8 ? 'big' : 'mid';
  return MODELS.filter((m) => may.includes(m.id)).map((m) => ({ ...m, best: m.id === best, note: m.id === 'big' && gb <= 8 ? 'Only with 16 GB of memory.' : m.id === 'mid' && k === 'windows' && gb <= 8 ? 'Tight with 8 GB: close other programs first.' : '' }));
}
/** can this graphics chip run one at all -> '' (yes) | the reason in plain words. Asked before the download, never after it */
export async function chip(nav) {
  const g = nav && nav.gpu; if (!g) return machine(nav) === 'iphone' || machine(nav) === 'ipad' ? 'This needs iOS 26 or newer.' : 'This browser cannot run an AI by itself. Chrome, Edge or the newest Safari can.';
  let a = null; try { a = await g.requestAdapter({ powerPreference: 'high-performance' }); } catch (e) { a = null; }
  if (!a) return 'This browser does not let a page use the graphics chip.';
  if (a.isFallbackAdapter || (a.info && a.info.isFallbackAdapter)) return 'There is no graphics chip here that a page can use, so it would be far too slow.';
  const L = a.limits || {}, low = (k, n) => typeof L[k] === 'number' && L[k] < n;
  if (!(a.features && a.features.has('shader-f16'))) return 'This graphics chip is too old for it.';
  if (low('maxBufferSize', 1 << 28) || low('maxStorageBufferBindingSize', 1 << 27) || low('maxComputeWorkgroupStorageSize', 32768) || low('maxStorageBuffersPerShaderStage', 10)) return 'This graphics chip is too small for it.';
  return '';
}
