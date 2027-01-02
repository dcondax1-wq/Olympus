// MAKE: features he builds for himself by voice: "add a panel with the weather", "make a counter for my pushups", "when I say good night, ...", "make it red", "undo that". Rules: ./index.js. All of it: ../make/make.js.
// THE STUDIO stands in front of it (2027-01-02): "build me a website" and everything else that is made whole, and every change to the thing that is open. ../studio/index.js. window.JSTUDIO
import { createMake } from '../make/make.js';
import { createStudio } from '../studio/index.js';
export function create(o) {
  const M = createMake(o), S = createStudio(o), sure = (t) => { try { return S.sure(t) || M.sure(t); } catch (e) { return M.sure(t); } };
  const mine = { ...M, sure }; try { if (typeof window !== 'undefined') { window.JMAKE = mine; window.JSTUDIO = S; } } catch (e) { /* no page */ }
  return { ...mine, get last() { return M.last; }, first: (t, op) => (op && op.images && op.images.length ? null : S.hear(t, op)), hear: async (t, op) => (S.passed === 'make' && /^\W*(?:(?:no|ok|please|jarvis)\W+)*(?:undo|take (?:that|it) back|go back)\b/i.test(t) ? null : await S.hear(t, op)) || M.hear(t, op) };          // his own button or order was the last thing that changed: "undo that" is about it, not about the open page or his list
}
