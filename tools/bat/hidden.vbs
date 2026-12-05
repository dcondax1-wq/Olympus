' Runs a command with NO window at all (owner 2026-12-03: no black console flashes).
' Usage: wscript.exe //B //Nologo hidden.vbs <program> [args...]   (args with spaces are re-quoted)
' The Scheduled Tasks that would start powershell.exe / a .bat / w32tm in your session run through this (engine/task_hide.py):
' wscript itself never opens a console, and window style 0 starts the program hidden from its first moment.
' It waits for the program and returns its exit code, so the task's "running", time limit and restart-on-failure stay the same.
' No program given: does nothing (the OlympusWakeDaily wake task only needs the PC awake).
Option Explicit
Dim sh, cmd, a
Set sh = CreateObject("WScript.Shell")
cmd = ""
For Each a In WScript.Arguments
    If InStr(a, " ") > 0 Or Len(a) = 0 Then a = Chr(34) & a & Chr(34)
    cmd = cmd & " " & a
Next
If Len(Trim(cmd)) > 0 Then WScript.Quit sh.Run(Trim(cmd), 0, True)
WScript.Quit 0
