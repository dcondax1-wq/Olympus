// every script of the site can be read at all (2027-01-01: one name used twice in os/today.js, and his tasks never reached "tomorrow"; no other test said why).   node tests/test_n0101_parse.mjs
import { spawnSync } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url';
const me = fileURLToPath(import.meta.url), WEB = path.join(path.dirname(me), '../tools/web_public');
if (!vm.SourceTextModule) { const r = spawnSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', me], { stdio: 'inherit' }); process.exit(r.status); }
const files = []; (function walk(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const f = path.join(d, e.name); if (e.isDirectory()) { if (e.name !== 'node_modules') walk(f); } else if (/\.m?js$/.test(e.name) && fs.statSync(f).size < 3e6) files.push(f); } })(WEB);
const bad = []; for (const f of files) { const t = fs.readFileSync(f, 'utf8'); try { new vm.Script(t); } catch (e) { try { new vm.SourceTextModule(t); } catch (e2) { bad.push(`${path.relative(WEB, f)}: ${e2.message}`); } } }
console.log(`${bad.length ? 'FAIL' : 'PASS'} ${files.length} scripts, ${bad.length} that cannot be read`); bad.forEach((x) => console.log('   ' + x)); process.exit(bad.length ? 1 : 0);
