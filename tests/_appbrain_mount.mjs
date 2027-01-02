// mounts tools/jarvis_deep as <web root>/deep in a temp folder, the way the page is built, so node can load the mind (used by tests/test_p0101_appbrain_*.mjs)
import { mkdtempSync, cpSync, writeFileSync, mkdirSync, existsSync, readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process'; import { tmpdir } from 'node:os'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
export const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
export function mount() {
  const T = mkdtempSync(path.join(tmpdir(), 'jmind-')); writeFileSync(path.join(T, 'package.json'), '{"type":"module"}'); cpSync(path.join(ROOT, 'tools/jarvis_deep'), path.join(T, 'deep'), { recursive: true });
  /* a file of the site: the one in the tree, else team BRAIN's (or the join's) newest, when that was fetched */
  const show = (f) => { for (const b of ['origin/day-0101p-brain', 'origin/day-0101p-join']) try { return execFileSync('git', ['show', `${b}:tools/web_public/${f}`], { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }); } catch (e) { /* next */ } return null; };
  /* what a fetched file imports comes from the same place, so the two fit */
  const here = (f) => { const s = path.join(ROOT, 'tools/web_public', f); return existsSync(s) ? readFileSync(s, 'utf8') : null; };
  const seen = new Set(), take = (f, far) => { if (seen.has(f)) return; seen.add(f); const a = here(f), t = far ? show(f) ?? a : a ?? show(f); if (t == null) return; far = far || a == null; mkdirSync(path.dirname(path.join(T, f)), { recursive: true }); writeFileSync(path.join(T, f), t); for (const m of t.matchAll(/(?:from\s*|import\s*\(?\s*)['"](\.[^'"?]+)/g)) take(path.posix.normalize(path.posix.join(path.posix.dirname(f), m[1])), far); };
  for (const f of ['jarvis/now.js', 'jarvis/plain.js', 'jarvis/deep-brain.js', 'renaissance/ren-live.js', 'jarvis/hands.js']) take(f);
  /* like the real build: the copy of the data layer never asks the network by itself */
  const rl = path.join(T, 'renaissance/ren-live.js'), src = readFileSync(rl, 'utf8'); writeFileSync(rl, src.replace(/^ {2}run\(\); setInterval.*\n.*visibilitychange.*\n/m, ''));
  const load = (f) => import(pathToFileURL(path.join(T, 'deep', f)).href); load.dir = path.join(T, 'deep'); return load;      // dir: a test may put a pretend part there before it loads
}
