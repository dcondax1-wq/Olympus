// MAKE: features he builds for himself by voice: "add a panel with the weather", "make a counter for my pushups", "when I say good night, ...", "make it red", "undo that". Rules: ./index.js. All of it: ../make/make.js.
import { createMake } from '../make/make.js';
export function create(o) { const M = createMake(o); try { if (typeof window !== 'undefined') window.JMAKE = M; } catch (e) { /* no page */ } return M; }
