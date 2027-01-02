/* stub of the seam (SEAM.md); the maker itself follows in the next push */
export function createMaker() {
  const on = new Set();
  return { ready: Promise.resolve(), hear: () => null, on(f) { on.add(f); return () => on.delete(f); }, talking() {}, list: () => [], open: async () => null, change: () => null, undo: async () => null, redo: async () => null, files: () => [], save: async () => ({ ok: false, text: '' }), online: async () => ({ sent: false, text: '' }), remove: async () => false, restore: async () => false, resume: async () => null, keep: async () => null, tune: async () => null, stop() {} };
}
