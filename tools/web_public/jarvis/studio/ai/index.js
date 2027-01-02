// THE WRITER (STUDIOAI, 2027-01-02). With his own free Google or Groq key one sentence becomes a planned, fully written, checked and repaired thing: a website first, then every kind PAPERS defines.
//   import { createWriter, lean, full } from './ai/index.js';
//   const w = createWriter({ key });          key = nothing (his keys in 'jarvis.smart' on this device) | 'AIza..' | { gemini, groq, openrouter } | () => one of these. The paid kind is never used.
//   w.ready()                                 true = a key is there, he is online and not every model is resting
//   w.write({ kind, spec, plan, brief, onPlan, onSection, onStep, signal }) -> Promise<thing>          fails with an Error whose .plain is one plain sentence for him: the key-free build stands
//   w.change({ thing, text, onSection, signal }) -> Promise<thing>                                     a new thing (v + 1, same id); the old one is untouched, so undo is keeping it. thing.said = one line: what changed
// What the callbacks get, in this order:
//   onStep(text)                 what is really happening, in plain words ("Writing the services")
//   onPlan(plan)                 { look: { name, colours, fonts, why }, parts: [{ id, label, why? }], extras: [{ what, why }], blanks: [{ id, label }], title, names: [3], assumed, ask: { q, pick } }; once more when the writer added something
//   onSection(section, info)     { id, label, html }, info = { at, of, css, again }: one finished, checked section. THE SAME id CAN COME AGAIN (a photo arrived, a repair landed): replace it, do not add. info.css = the whole css so far
// A section is complete in itself (its own small <script> when it needs one). It runs only in the closed frame of make/frame.js.
// Pictures and letters stand inside as data:. lean(thing) takes them out for storage (a few KB), await full(lean) puts them back from this device.
export function createWriter() { return { ready: () => false, write: async () => { const e = new Error('not built yet'); e.plain = 'The writer is still being built.'; throw e; }, change: async ({ thing }) => thing }; }
export const lean = (t) => t, full = async (t) => t;
