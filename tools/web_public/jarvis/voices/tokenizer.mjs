// Phonemes -> Paradee token ids (the model's tokenizer.json: drop characters outside its set, one id per character, '$' (0) at
// both ends). No transformers.js needed: the tokenizer is a character map. Any length: the v5.9 models have no
// 512-id limit.
let tok = null;
export async function loadTokenizer(src) {   // src: URL of tokenizer.json, or the parsed object
  const j = typeof src === "string" || src instanceof URL ? await (await fetch(src)).json() : src;
  tok = { vocab: j.model.vocab, strip: new RegExp(j.normalizer.pattern.Regex, "gu") };
}
export function tokenize(ps) {
  const s = ps.replace(tok.strip, ""); const ids = [0];
  for (const ch of s) { const v = tok.vocab[ch]; if (v !== undefined) ids.push(v); }
  ids.push(0); return Int32Array.from(ids);
}
