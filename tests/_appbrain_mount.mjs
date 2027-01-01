// mounts tools/jarvis_deep as <web root>/deep in a temp folder, the way the page is built, so node can load the mind (used by tests/test_p0101_appbrain_*.mjs)
import { mkdtempSync, cpSync, writeFileSync, mkdirSync, existsSync, readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process'; import { tmpdir } from 'node:os'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
export const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
export function mount() {
  const T = mkdtempSync(path.join(tmpdir(), 'jmind-')); writeFileSync(path.join(T, 'package.json'), '{"type":"module"}'); cpSync(path.join(ROOT, 'tools/jarvis_deep'), path.join(T, 'deep'), { recursive: true });
  const seen = new Set(), take = (f) => { if (seen.has(f)) return; seen.add(f); const s = path.join(ROOT, 'tools/web_public', f); if (!existsSync(s)) return; mkdirSync(path.dirname(path.join(T, f)), { recursive: true }); cpSync(s, path.join(T, f)); for (const m of readFileSync(s, 'utf8').matchAll(/(?:from\s*|import\s*\(?\s*)['"](\.[^'"?]+)/g)) take(path.posix.normalize(path.posix.join(path.posix.dirname(f), m[1]))); };
  for (const f of ['jarvis/now.js', 'jarvis/plain.js', 'jarvis/deep-brain.js', 'renaissance/ren-live.js']) take(f);
  /* like the real build: the copy of the data layer never asks the network by itself */
  const rl = path.join(T, 'renaissance/ren-live.js'), src = readFileSync(rl, 'utf8'); writeFileSync(rl, src.replace(/^ {2}run\(\); setInterval.*\n.*visibilitychange.*\n/m, ''));
  /* his hands come from team BRAIN: the file in the tree, or JHANDS_FILE, or their branch when it was fetched */
  const H = [path.join(ROOT, 'tools/web_public/jarvis/hands.js'), process.env.JHANDS_FILE].find((x) => x && existsSync(x)); let h = H ? readFileSync(H, 'utf8') : '';
  if (!h) try { h = execFileSync('git', ['show', 'origin/day-0101p-brain:tools/web_public/jarvis/hands.js'], { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }); } catch (e) {}
  if (h) writeFileSync(path.join(T, 'jarvis/hands.js'), h);
  return (f) => import(pathToFileURL(path.join(T, 'deep', f)).href);
}
