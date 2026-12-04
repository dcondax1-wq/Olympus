' Runs a command with NO window at all (owner 2026-12-03: no black console flashes).
' Usage: wscript.exe //B //Nologo hidden.vbs <program> [args...]   (args with spaces are re-quoted)
Option Explicit
Dim sh, cmd, a
Set sh = CreateObject("WScript.Shell")
cmd = ""
For Each a In WScript.Arguments
    If InStr(a, " ") > 0 Then a = Chr(34) & a & Chr(34)
    cmd = cmd & " " & a
Next
If Len(Trim(cmd)) > 0 Then sh.Run Trim(cmd), 0, False
