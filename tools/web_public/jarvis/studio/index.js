// THE STUDIO (2027-01-02, owner: "if I say build me a website, it needs to be way more descriptive and find stuff to add to it"). One sentence makes a whole thing at once; what he did not say is decided and told in one
// line; then he changes it by talking. Assume, make, then ask: never a question instead of a thing.
//   createStudio({ storage, ask, writer, kinds, OS, W, now, open }) -> { hear(text, op) -> reply | null, sure(text), open(id), current(), list(), undo(), file(id), close() }      = window.JSTUDIO (../extra/make.js)
//     hear   null = not mine: the usual way answers. While a thing is open its editor hears first; a plain question or a command that is not about it is null too
//     reply  { text, say, intent: 'studio', src: 'make', links: [], follow: [..], thing: id }
// A THING    { id, kind, title, v, spec, plan: { look, parts: [{ id, label, why? }], extras: [{ what, why }], blanks: [{ id, label }] }, css, sections: [{ id, label, html }], credits: [], at }
//     html   one whole section: <section id="ID" data-sec="ID"> ... </section>. A picture of the shelf is <img src="pic:NAME" alt="..">, or url(pic:NAME) in css; NAME = a file of studio/shelf.js or a key of thing.pics { NAME: 'data:..' }
// A KIND     (studio/kinds/index.js: export const KINDS = [..]; each studio/kinds/<name>.js the same)      { id, hears(text) -> spec | null, plan(spec), build(spec) -> { css, sections, title?, js? }, change(spec, text) -> spec | null, brief, files }
//     hears  the whole sentence as he said it. spec = plain data (under 20 KB: this is what is kept). spec.assumed = one line of what was decided for him, spec.ask = { q, pick } the one open question, spec.said after change() = what changed
//     js     runs once inside the closed frame (make/frame.js): no net, no storage, no window of ours. KEEP('text') / KEPT keep up to 4000 signs of his ticks and numbers
// A WRITER   (studio/ai/index.js, STUDIOAI): used when ready(); the key-free build stands first and stays when it fails
// On the screen: ./stage.js. What is kept: ./store.js. Websites: ./site/index.js. Test: node tests/test_n0102_studio.mjs
const flat = (s) => String(s == null ? '' : s).replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim();
export function createStudio(o = {}) {
  let kinds = o.kinds || null; const load = async () => (kinds = kinds || (await import('./kinds/index.js').then((m) => m.KINDS || [], () => [])));
  if (!o.kinds && typeof document !== 'undefined') load();
  const S = { hear: async () => null, sure: () => false, open: async () => null, current: () => null, list: () => [], undo: () => null, file: async () => null, close: () => {} };
  void flat; return S;
}
