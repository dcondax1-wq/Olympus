// The same hands on his Windows PC: his sentences, the fixed PowerShell texts, a pretend PC. With PowerShell on this machine (PWSH=/path/to/pwsh) every text also goes
// through PowerShell's own parser and the harmless ones really run.   node tests/test_p0101_apphands_win.mjs
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawnSync } from 'node:child_process';
import { computer, CALLS, check, done, memory, neighbour } from './test_p0101_apphands_kit.mjs';
import { createHands } from '../tools/jarvis_deep/hands/index.js';
import { PS } from '../tools/jarvis_deep/hands/win.js';
import { b64 } from '../tools/jarvis_deep/hands/run.js';
const L = neighbour('tools/web_public/jarvis/hands.js'), mk = L ? (await import(L)).createHands : null, now = () => new Date(2027, 0, 1, 13, 15).getTime();
async function pc(o = {}) { const c = computer({ kind: 'win', PS, ...o }); const H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui, storage: o.storage || memory(), calls: CALLS || {}, pause: 0, stats: false, now, every: 1e6, hands: mk ? mk() : null }); await H.started; return { ...c, H, hear: (t) => H.hear(t) }; }
let p = await pc(), r;
r = await p.hear('open spotify'); check('open an app by its id', p.log.opened.at(-1) === 'Spotify!App', [r, p.log.opened]);
r = await p.hear('open my videos folder'); check('a folder', p.log.opened.at(-1) === 'C:\\Users\\nova\\Videos', p.log.opened);
r = await p.hear('open reddit'); check('a page', p.log.links.at(-1) === 'https://www.reddit.com/', r);
r = await p.hear('open ninja trader'); check('NinjaTrader stays shut', !r.ok && p.log.opened.length === 2, r); r = await p.hear('open powershell'); check('PowerShell stays shut', !r || !r.ok && p.log.opened.length === 2, r);
r = await p.hear('play Drake'); check('play an artist', /Passionfruit by Drake/.test(r.text), [r, p.log.keys]); r = await p.hear('pause the music'); check('pause', p.state.player.state === 'paused', r);
r = await p.hear('volume 30%'); check('volume', p.state.volume === 30, r);
r = await p.hear('look at my screen'); check('screen', r.images && r.images[0].size === 5000 && !Object.keys(p.log.files).length, r);
p.state.files = ['C:\\Users\\nova\\Documents\\rent.pdf', 'C:\\Users\\nova\\Documents\\NinjaTrader 8\\rent.txt', 'C:\\Users\\nova\\AppData\\rent.db']; r = await p.hear('find the file rent'); check('find, the bot folder left out', /rent\.pdf/.test(r.text) && !/NinjaTrader|AppData/.test(r.text), r);
r = await p.hear('open it'); check('open it', p.log.opened.at(-1) === 'C:\\Users\\nova\\Documents\\rent.pdf', r);
r = await p.hear('note: milk'); check('note in a text file', /milk/.test(p.log.files['C:\\Users\\nova\\Documents\\JARVIS notes.txt']), p.log.files);
r = await p.hear('remind me in 20 minutes to check the oven'); check('a reminder he keeps himself', p.H.later.list()[0].text === 'Check the oven' && /leave me running/.test(r.text), r);
r = await p.hear('put gym, legs on my calendar tomorrow at 7am'); check('a calendar file, open for him to save', /SUMMARY:Gym\\, legs/.test(p.log.files['C:\\Temp\\jarvis-event.ics']) && /press save/.test(r.text), [r, Object.keys(p.log.files)]);
r = await p.hear('lock my pc'); check('lock', p.log.keys.at(-1)[1] === 'rundll32.exe user32.dll,LockWorkStation', r);
if (CALLS) { r = await p.hear('facetime mom'); check('FaceTime is not on a PC, nothing opens', r.text && !p.log.links.some((l) => /facetime/.test(l)), r); }
if (CALLS) { const x = await pc({ yes: [true], state: { discord: () => ({ ok: true, state: 'rings', title: 'K1 TRX9' }) } }); await x.hear('K1 TRX9 is k1trx9 on Discord'); r = await x.hear('call K1 TRX9'); check('a Discord call by name', x.log.discord[0].find === 'k1trx9' && x.log.discord[0].keys.call === "ctrl+'" && /Ringing/.test(r.text), [r, x.log.discord]);
  await x.hear("Mom's number is 555 010 0199"); r = await x.hear("text mom I'm late"); check('Messages is not on a PC: one line, the words are on the clipboard', !r.ok && /iPhone/.test(r.text) && x.log.copied === "I'm late" && !x.log.links.length, [r, x.log.links]); r = await x.hear('call mom'); check('the phone line of Phone Link', x.log.links.at(-1) === 'tel:+15550100199' && /Dial/.test(r.text), r); }
{ const x = await pc({ yes: [true], state: { behind: 'notepad' } }); r = await x.hear('type: see you'); check('paste into the window behind', x.log.typed[0][0] === 'notepad' && x.log.typed[0][1] === 'see you', [r, x.log.typed]); }
for (const w of ['WindowsTerminal', 'powershell', 'cmd', 'NinjaTrader']) { const x = await pc({ yes: [true], state: { behind: w } }); r = await x.hear('type: see you'); check('never into ' + w, !x.log.typed.length && !r.ok, r); }
{ const x = await pc({ state: { jump: 'notepad' } }); r = await x.hear('play Drake'); check('another window jumps in front: no key goes down', !x.log.keys.length, x.log.keys); }
check('the keys', p.H.keys === 'Alt + Shift + J', p.H.keys); check('only PowerShell and the lock', p.log.ran.every((x) => /^(?:powershell|rundll32)\.exe$/.test(x.file)));
check('no script holds a double quote, a template hole or a download', Object.values(PS).every((s) => !/"|\$\{|Invoke-Expression|\biex\b|DownloadString|Invoke-WebRequest|-EncodedCommand/i.test(s)));
/* PowerShell's own word */
const PW = process.env.PWSH || ['/opt/pwsh/pwsh', '/usr/bin/pwsh'].find((f) => fs.existsSync(f));
if (!PW) console.log('note: no PowerShell here, its parser was not asked'); else {
  const env = { ...process.env, DOTNET_SYSTEM_GLOBALIZATION_INVARIANT: '1' }, dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hands-')), run = (s) => spawnSync(PW, ['-NoLogo', '-NoProfile', '-NonInteractive', '-Command', s], { env: { ...env, HOME: dir }, encoding: 'utf8', timeout: 40000 });
  for (const [k, s] of Object.entries(PS)) fs.writeFileSync(path.join(dir, k + '.txt'), `$b='${b64({ q: 'x' })}'\n${s}`); fs.writeFileSync(path.join(dir, 'calls.txt'), `$b='${b64({ job: 'open' })}'\n$env:OLY_G=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b))\n${CALLS ? CALLS.steps.discord.win.script : ''}`);
  const a = run(`Get-ChildItem '${dir}' -Filter *.txt|ForEach-Object{$e=$null;$t=$null;[void][Management.Automation.Language.Parser]::ParseFile($_.FullName,[ref]$t,[ref]$e);$x=@($t|Where-Object{$_.Kind -in 'AndAnd','OrOr','QuestionQuestion','QuestionMark','QuestionDot'});'{0} {1} {2}' -f $_.BaseName,$e.Count,$x.Count}`).stdout.trim().split('\n');
  check('every PowerShell text parses, nothing newer than 5.1', a.length === Object.keys(PS).length + 1 && a.every((l) => / 0 0$/.test(l)), a);
  fs.mkdirSync(path.join(dir, 'Documents')); fs.writeFileSync(path.join(dir, 'Documents', "l'été rent.pdf"), 'x'); const f = run(`$b='${b64({ q: 'rent' })}'\n${PS.find}`); let F = []; try { F = [].concat(JSON.parse(f.stdout)); } catch (e) { F = [f.stdout, f.stderr]; }
  check('the file search really runs, accents and quotes come back whole', F.length === 1 && F[0].endsWith("l'été rent.pdf"), F); fs.rmSync(dir, { recursive: true, force: true });
}
done('apphands win');
