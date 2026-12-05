' Runs a program with NO window at all (night-noflash 2026-12-05, scripts\no_flash.ps1 / tools\bat\NO_FLASH.bat).
' Usage: wscript.exe //B //Nologo hidden_run.vbs <program> [args...]   (args with spaces are re-quoted)
' wscript never opens a console; window style 0 starts the program hidden from its first moment. Does not wait.
Option Explicit
Dim sh, cmd, a
Set sh = CreateObject("WScript.Shell")
cmd = ""
For Each a In WScript.Arguments
    If InStr(a, " ") > 0 Or Len(a) = 0 Then a = Chr(34) & a & Chr(34)
    cmd = cmd & " " & a
Next
If Len(Trim(cmd)) > 0 Then sh.Run Trim(cmd), 0, False
