"""The steps for a Discord call: jarvis/calls/steps.json holds the two scripts word for word, and each script is run here against a pretend Discord.
    python3 tests/test_p0101_calls_steps.py            test            --write      put the scripts into steps.json again after a change
The Mac script runs in node, the Windows script in pwsh (PWSH=/path, skipped and said so when there is none). What a real Discord does, only his own computers can show."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent; C = ROOT / "tools/web_public/jarvis/calls"; J = C / "steps.json"
SRC = {"mac": C / "discord.mac.js", "win": C / "discord.win.ps1"}
ID = "100200300400500600"; URL = f"discord://-/channels/@me/{ID}"


def write():
    d = json.loads(J.read_text("utf-8"))
    for k, f in SRC.items(): d["discord"][k]["script"] = f.read_text("utf-8")
    J.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", "utf-8"); print("steps.json has the scripts")


# (name, what is asked, the pretend Discord, what has to come back, the keys that may go down)
CASES = [
    ("rings with the key", {}, {}, {"ok": True, "state": "rings", "title": "Nova_7"}, ["CALL"]),
    ("a title with a counter and another order", {}, {"title": "(3) Discord | @Nova_7"}, {"ok": True, "state": "rings"}, ["CALL"]),
    ("another chat is open: no key", {}, {"title": "@K1 TRX9 - Discord"}, {"ok": False, "why": "who", "title": "K1 TRX9"}, []),
    ("a name that only starts the same: no key", {}, {"title": "@Nova_77 - Discord"}, {"ok": False, "why": "who", "title": "Nova_77"}, []),
    ("a title that says nothing: no key", {}, {"title": "Discord"}, {"ok": False, "why": "who", "title": ""}, []),
    ("he looked and said it is right", {"anyway": True}, {"title": "Discord"}, {"ok": True, "state": "rings"}, ["CALL"]),
    ("anyway never counts for a search", {"url": "", "find": "nova_7", "anyway": True}, {"title": "@K1 TRX9 - Discord"}, {"ok": False, "why": "who"}, ["SWITCH", "@nova_7", "ENTER"]),
    ("the search finds him", {"url": "", "find": "nova_7"}, {}, {"ok": True, "state": "rings"}, ["SWITCH", "@nova_7", "ENTER", "CALL"]),
    ("he said yes to an unnamed chat, but another name is there now", {"anyway": True}, {"title": "@K1 TRX9 - Discord"}, {"ok": False, "why": "who", "title": "K1 TRX9"}, []),
    ("the search does not open: nothing is typed into the chat", {"url": "", "find": "nova_7"}, {"noswitch": True}, {"ok": False, "why": "search"}, ["SWITCH"]),
    ("the search closes while the name goes in: no Enter", {"url": "", "find": "nova_7"}, {"shuts": True}, {"ok": False, "why": "search"}, ["SWITCH", "@nova_7"]),
    ("Discord goes away after the key: never 'nobody was rung'", {}, {"dies": True, "deaf": True}, {"ok": True, "state": "pressed", "title": "Nova_7"}, ["CALL"]),
    ("answer", {"job": "answer", "url": ""}, {}, {"ok": True, "state": "pressed"}, ["ANSWER"]),
    ("answer, with a half written message in the chat: no key", {"job": "answer", "url": ""}, {"draft": True}, {"ok": False, "why": "draft"}, []),
    ("Discord is not in front: no key", {}, {"front": False}, {"ok": False, "why": "front"}, []),
    ("something jumps in front after the search opens", {"url": "", "find": "nova_7"}, {"steal": 1}, {"ok": False, "why": "front"}, ["SWITCH"]),
    ("no Discord here", {}, {"app": False, "door": False}, {"ok": False, "why": "app"}, []),
    ("already in a call", {}, {"talking": True}, {"ok": False, "why": "busy"}, []),
    ("the key does nothing, the phone button does", {}, {"deaf": True, "button": True}, {"ok": True, "state": "rings"}, ["CALL", "PUSH call"]),
    ("the key does nothing and there is no button", {}, {"deaf": True}, {"ok": True, "state": "pressed"}, ["CALL"]),
    ("only the chat", {"job": "open", "expect": []}, {}, {"ok": True, "state": "open", "title": "Nova_7"}, []),
    ("hang up", {"job": "hangup", "url": ""}, {"talking": True}, {"ok": True, "state": "over"}, ["PUSH hangup"]),
    ("hang up without a call", {"job": "hangup", "url": ""}, {}, {"ok": False, "why": "nobutton"}, []),
    ("mute", {"job": "mute", "url": ""}, {}, {"ok": True, "state": "pressed"}, ["MUTE"]),
    ("video is the button, never the voice key", {"job": "video"}, {"button": True}, {"ok": True, "state": "rings"}, ["PUSH video"]),
    *[(f"not an address: {u[:34]!r}", {"url": u}, {}, {"ok": False, "why": "address"}, []) for u in ("https://evil.example/x", URL + "&x", URL + "\n", "discord://-/channels/1/2", "file:///etc/passwd", "calc.exe")],
    ("keys hidden in a name", {"url": "", "find": "nova{ENTER}"}, {}, {"ok": False, "why": "address"}, []),
    ("nobody named", {"url": ""}, {}, {"ok": False, "why": "address"}, []),
]
FAST = {"start": 500, "chat": 400, "still": 100, "rings": 250, "look": 200}

MAC = r"""
const src = require('fs').readFileSync(process.argv[2], 'utf8'), D = JSON.parse(process.argv[3]), keys = D.keys, out = [];
for (const c of D.cases) {
  const w = Object.assign({ title: '@Nova_7 - Discord', front: true, app: true, door: true, talking: false, deaf: false, button: false, steal: 0, noswitch: false, shuts: false, dies: false, draft: false }, c.world), log = []; let gone = false, searching = false, T = 0, call = w.talking, n = 0, front = w.front;
  const same = (k, u) => { const x = [...u.map((s) => s.replace(' down', '').replace('command', 'cmd').replace('control', 'ctrl').replace('option', 'alt')), k].join('+'); return x === 'cmd+k' ? 'SWITCH' : x === keys.call ? 'CALL' : x === keys.mute ? 'MUTE' : x === keys.answer ? 'ANSWER' : x; };
  const btn = (name, label, go) => ({ role: () => 'AXButton', description: () => name, title: () => '', name: () => '', actions: { byName: () => ({ perform: () => { log.push('PUSH ' + label); go(); } }) } });
  const all = () => [...(call ? [btn('Disconnect', 'hangup', () => { call = false; })] : []), ...(w.button && !call ? [btn('Start Voice Call', 'call', () => { call = true; }), btn('Start Video Call', 'video', () => { call = true; })] : []), ...Array.from({ length: 6 }, (_, k) => btn('Other ' + k, 'other', () => {}))], ui = (L) => Object.assign({ role: () => L.map((x) => x.role()), description: () => L.map((x) => x.description()), title: () => L.map((x) => x.title()) }, L);
  const group = { role: () => 'AXGroup', description: () => 'group', title: () => '', get uiElements() { return ui(all()); } }, win = { name: () => { if (gone) throw new Error('Error: Invalid index.'); return w.title; }, get uiElements() { return ui([group]); } };
  const field = { role: () => (searching ? 'AXComboBox' : 'AXTextArea'), value: () => (w.draft && !searching ? 'half a message' : '') };
  const proc = { windows: () => [win], unixId: () => 42, attributes: { byName: (x) => (x === 'AXFocusedUIElement' ? { value: () => field } : {}) }, frontmost: () => front }; Object.defineProperty(proc, 'frontmost', { get: () => () => front, set: () => {} });
  const S = { applicationProcesses: { whose: () => () => (w.app ? [proc] : []) }, keystroke: (k, o) => { log.push(o ? same(k, o.using) : k); n++; if (w.steal && n >= w.steal) front = false; if (o && same(k, o.using) === 'SWITCH') searching = !w.noswitch; if (!o && w.shuts) searching = false; if (o && same(k, o.using) === 'CALL' && w.dies) gone = true; if (o && same(k, o.using) === 'CALL' && !w.deaf) call = true; }, keyCode: (k, o) => { log.push(k === 36 && !(o && o.using.length) ? 'ENTER' : k === 36 ? same('enter', o.using) : 'code ' + k); } };
  const App = (x) => S; App.currentApplication = () => ({ doShellScript: (s) => (/pgrep/.test(s) ? '41 42' : call ? '  pid 9(coreaudiod): x\n    Created for PID: 42.\n' : '') });
  const dollar = { NSWorkspace: { sharedWorkspace: { URLForApplicationWithBundleIdentifier: () => ({ isNil: () => !w.door }), openURL: (u) => { log.push('OPEN'); } } }, NSURL: { URLWithString: (s) => s } };          // the way through AXUIElement is missing here on purpose: the script has to live without it
  const now = Date.now; let r; try { Date.now = () => T; r = new Function('Application', 'ObjC', '$', 'delay', src + ';return run;')(App, { import() {} }, dollar, (s) => { T += s * 1000; })([JSON.stringify(c.ask)]); } finally { Date.now = now; }
  out.push({ r: JSON.parse(r), log: log.filter((x) => x !== 'OPEN') });
}
console.log(JSON.stringify(out));
"""
WIN = r"""
$env:OLY_TEST_CALLS = '1'; . ([scriptblock]::Create((Get-Content -Raw -LiteralPath $env:T_SRC))); $D = Get-Content -Raw -LiteralPath $env:T_IN | ConvertFrom-Json; $all = @()
function Initialize-Hands { }
function Test-Search([int]$Ms) { return $script:searching }
function Test-Draft { return $script:w.draft }
function Get-App { if ($script:gone) { throw 'The process has gone.' }; if ($script:w.app) { return [pscustomobject]@{ MainWindowTitle = $script:w.title; Id = 1 } } }
function Test-Door { return $script:w.door }
function Open-Door([string]$U) { if ($U -cnotmatch '^discord://-/channels/@me(/\d+)?$') { throw 'bad door' } }
function Test-Front($P) { return $script:front }
function Set-Front($P) { }
function Send-Keys([string]$K) { $script:n++; $x = $K; if ($K -ceq '^k') { $x = 'SWITCH'; $script:searching = -not $script:w.noswitch } elseif ($K -ceq '{ENTER}') { $x = 'ENTER' } elseif ($K -ceq (Get-Keys $D.keys.call)) { $x = 'CALL'; $script:gone = $script:w.dies; if (-not $script:w.deaf) { $script:call = $true } } elseif ($K -ceq (Get-Keys $D.keys.mute)) { $x = 'MUTE' } elseif ($K -ceq (Get-Keys $D.keys.answer)) { $x = 'ANSWER' } elseif ($script:w.shuts) { $script:searching = $false }; $script:log += $x; if ($script:w.steal -and $script:n -ge $script:w.steal) { $script:front = $false } }
function Get-Button($P, $Names) { foreach ($x in $Names) { if ($x -eq 'Disconnect' -and $script:call) { return 'hangup' }; if ($script:w.button -and -not $script:call) { if ($x -eq 'Start Voice Call') { return 'call' }; if ($x -eq 'Start Video Call') { return 'video' } } }; return $null }
function Push-Button($B) { $script:log += "PUSH $B"; $script:call = ($B -ne 'hangup') }
foreach ($c in $D.cases) {
    $script:w = [pscustomobject]@{ title = '@Nova_7 - Discord'; front = $true; app = $true; door = $true; talking = $false; deaf = $false; button = $false; steal = 0; noswitch = $false; shuts = $false; dies = $false; draft = $false }; foreach ($x in $c.world.PSObject.Properties) { $script:w.($x.Name) = $x.Value }
    $script:log = @(); $script:n = 0; $script:gone = $false; $script:searching = $false; $script:front = $script:w.front; $script:call = $script:w.talking
    $r = Invoke-Discord $c.ask; $all += @{ r = $r; log = @($script:log) }
}
ConvertTo-Json @($all) -Depth 5 -Compress
"""


def check(where, out, cases):
    bad = 0
    for (name, _, _, want, keys), got in zip(cases, out, strict=True):
        r = got["r"]; miss = {k: (v, r.get(k)) for k, v in want.items() if (r.get(k) if r.get(k) is not None else "") != v}
        if miss or got["log"] != keys: bad += 1; print(f"  [FAIL] {where}: {name}: {miss} keys {got['log']} wanted {keys} {r.get('note', '')}")
    print(f"  {where}: {len(cases) - bad} of {len(cases)}"); return bad


def main():
    d = json.loads(J.read_text("utf-8")); bad = 0
    for k, f in SRC.items():
        if d["discord"][k]["script"] != f.read_text("utf-8"): bad += 1; print(f"  [FAIL] steps.json has an old copy of {f.name}: run me with --write")
        if not f.read_text("utf-8").isascii() and k == "win": bad += 1; print("  [FAIL] the Windows script has to be plain ASCII (PowerShell 5.1 reads it in the system's own code page)")
    for s in (f.read_text("utf-8") for f in SRC.values()):
        if re.search(r"password|token|cookie|Invoke-Expression|\biex\b", re.sub(r"(?m)^\s*(?://|#).*$", "", s), re.I): bad += 1; print("  [FAIL] a word that has no place in these scripts")
    for where in ("mac", "win"):
        D = d["discord"][where]; ask = lambda a: {"job": "call", "url": URL, "find": "", "expect": ["Nova_7"], "keys": D["keys"], "buttons": D["buttons"], "wait": FAST, **a}
        data = {"keys": D["keys"], "cases": [{"ask": ask(c[1]), "world": c[2]} for c in CASES]}
        if where == "mac":
            with tempfile.TemporaryDirectory() as t:
                h = pathlib.Path(t) / "h.cjs"; h.write_text(MAC); r = subprocess.run(["node", str(h), str(SRC["mac"]), json.dumps(data)], capture_output=True, text=True, timeout=60)
        else:
            sh = os.environ.get("PWSH") or shutil.which("pwsh")
            if not sh: print("  win: SKIPPED, no pwsh here"); continue
            with tempfile.TemporaryDirectory() as t:
                h, i = pathlib.Path(t) / "h.ps1", pathlib.Path(t) / "in.json"; h.write_text(WIN); i.write_text(json.dumps(data))
                r = subprocess.run([sh, "-NoProfile", "-File", str(h)], capture_output=True, text=True, timeout=110, env={**os.environ, "T_SRC": str(SRC["win"]), "T_IN": str(i), "DOTNET_SYSTEM_GLOBALIZATION_INVARIANT": "1"})
        if r.returncode or not r.stdout.strip(): bad += 1; print(f"  [FAIL] {where}: {(r.stderr or r.stdout)[-900:]}"); continue
        bad += check(where, json.loads(r.stdout.strip().splitlines()[-1]), CASES)
    print("calls steps:", "RED" if bad else "green"); return bad


if __name__ == "__main__": write() if "--write" in sys.argv else sys.exit(1 if main() else 0)
