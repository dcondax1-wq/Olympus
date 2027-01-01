"""The one line he pastes (scripts/desk/core.ps1) and the button script (core/win/hands.py): an update that fails leaves him with a running Olympus; both are plain PowerShell without a fault.
   python3 -X utf8 -m tests.test_p0101_pchands_line        (needs pwsh in the PATH or PWSH=/path/pwsh for the parts that run; without it only the text is checked)"""
import os, pathlib, re, shutil, subprocess, tempfile, unittest
from core.win import fresh, hands

F = pathlib.Path(__file__).resolve().parents[1] / "scripts/desk/core.ps1"; S = F.read_text("utf-8"); PWSH = os.environ.get("PWSH") or shutil.which("pwsh")
def ps(code, **env): r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", code], capture_output=True, text=True, timeout=60, env={**os.environ, "POWERSHELL_TELEMETRY_OPTOUT": "1", **env}); return (r.stdout + r.stderr).strip()
TAKE = """$e = $null; $t = $null; $a = [Management.Automation.Language.Parser]::ParseFile($env:F, [ref]$t, [ref]$e); $a.FindAll({ $args[0] -is [Management.Automation.Language.FunctionDefinitionAst] -and $args[0].Name -in $env:N.Split(',') }, $true) | ForEach-Object { . ([scriptblock]::Create($_.Extent.Text)) }
$env:TEMP = $env:B; $Base = $env:B; $Keep = Join-Path $Base 'keep.py'; $Py = 'py_back'; $Did = New-Object Collections.ArrayList; function Say($T) { [void]$Did.Add("say:$T") }; function Stop-Core { [void]$Did.Add('stop') }; function py_back { [void]$Did.Add('back'); $global:LASTEXITCODE = [int]$env:BAD; 'Back to version 1' }
$On = New-Object Collections.Queue; $env:ON.Split(',') | ForEach-Object { $On.Enqueue($_ -eq '1') }; function Test-Core { return $false }; function Start-Core { [void]$Did.Add('start'); return $On.Dequeue() }; $Now = @{ stopped = $env:ST -eq '1' }
Restore-Core; $Did -join '|'"""


class Line(unittest.TestCase):
    def test_the_text(self):
        self.assertIn(fresh.LINE, S); self.assertLess(S.index("Invoke-WebRequest -UseBasicParsing -Uri ($Raw + '/core/mac/fetch.py')"), S.index("Stop-Core; $Now.stopped = $true"))          # first loaded, then stopped
        self.assertRegex(S, r"catch \{.*Restore-Core;"); self.assertNotRegex(S, r"(?i)ninjatrader\.exe|RunAs|Set-ExecutionPolicy|Invoke-Expression|\biex\b(?!\n| *#)(?!.*one pasted)"); self.assertFalse(re.search(r"[^\x00-\x7f]", S))          # plain letters: PowerShell 5.1 reads the file as it likes
        self.assertNotIn("shutdown", S.lower())
    @unittest.skipUnless(PWSH, "no pwsh here")
    def test_no_fault_in_either_script(self):
        with tempfile.TemporaryDirectory() as d:
            b, c = pathlib.Path(d) / "b.ps1", pathlib.Path(d) / "c.ps1"; b.write_text(hands.BUTTON); c.write_text(hands.FIELD)
            for f in (F, b, c): self.assertEqual(ps("$e = $null; $t = $null; [void][Management.Automation.Language.Parser]::ParseFile($env:F, [ref]$t, [ref]$e); $e.Count", F=str(f)), "0", f)
    @unittest.skipUnless(PWSH, "no pwsh here")
    def test_a_failed_update_leaves_him_with_one_that_runs(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "app.old/core/mac"; p.mkdir(parents=True); (p / "fetch.py").write_text("# --back"); E = dict(F=str(F), B=d, N="Restore-Core", BAD="0")
            # Windows' own "\\" in the path: on Linux the file of that name
            shutil.copyfile(p / "fetch.py", pathlib.Path(d) / "app.old\\core\\mac\\fetch.py")
            self.assertEqual(ps(TAKE, **E, ST="0", ON="1"), ""); self.assertEqual(ps(TAKE, **E, ST="1", ON="1"), "stop|start|say:The Olympus you had is on again.")
            r = ps(TAKE, **E, ST="1", ON="0,1"); self.assertRegex(r, r"^stop\|start\|stop\|(?:back\|)?start\|say:The Olympus from before is on again"); E["BAD"] = "1"; self.assertNotIn("before is on", ps(TAKE, **E, ST="1", ON="0,1")); E["BAD"] = "0"
            for f in (p / "fetch.py", pathlib.Path(d) / "app.old\\core\\mac\\fetch.py"): f.write_text("an older one that cannot go back")
            self.assertEqual(ps(TAKE, **E, ST="1", ON="0,1"), "stop|start")          # nobody here knows how to go back: nothing is broken on the way
            q = pathlib.Path(d) / "app/core/mac"; q.mkdir(parents=True); (q / "fetch.py").write_text("# --back"); shutil.copyfile(q / "fetch.py", pathlib.Path(d) / "app\\core\\mac\\fetch.py"); self.assertIn("from before is on again", ps(TAKE, **E, ST="1", ON="0,1"))


if __name__ == "__main__": unittest.main()
