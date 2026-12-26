Option Explicit

Function GetEnv(shellObj, varName)
  Dim val
  val = Trim(shellObj.Environment("PROCESS")(varName))
  If val = "" Then val = Trim(shellObj.Environment("USER")(varName))
  If val = "" Then val = Trim(shellObj.Environment("SYSTEM")(varName))
  GetEnv = val
End Function

Function FindFileInAncestors(fsoObj, startDir, relPath)
  Dim cur, candidate, parentDir
  cur = startDir
  Do While cur <> ""
    candidate = fsoObj.BuildPath(cur, relPath)
    If fsoObj.FileExists(candidate) Then
      FindFileInAncestors = candidate
      Exit Function
    End If
    parentDir = fsoObj.GetParentFolderName(cur)
    If parentDir = "" Or StrComp(parentDir, cur, vbTextCompare) = 0 Then Exit Do
    cur = parentDir
  Loop
  FindFileInAncestors = ""
End Function

Dim shell, fso, root, stopFlag, ps1, localAppData, pythonw, launcher, cmd

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)

stopFlag = GetEnv(shell, "KG_STOP_FLASHES_FLAG")
If stopFlag <> "" Then
  If fso.FileExists(stopFlag) Then WScript.Quit 0
ElseIf FindFileInAncestors(fso, root, "STOP-FLASHES.flag") <> "" Then
  WScript.Quit 0
End If

shell.CurrentDirectory = root
ps1 = fso.BuildPath(root, "run-gbp-review-sync.ps1")

pythonw = GetEnv(shell, "KG_PYTHONW")
If pythonw = "" Then
  localAppData = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%")
  If localAppData <> "" And localAppData <> "%LOCALAPPDATA%" Then
    pythonw = fso.BuildPath(localAppData, "Programs\Python\Python312\pythonw.exe")
  End If
End If

launcher = GetEnv(shell, "KG_NOCONSOLE_LAUNCHER")
If launcher = "" Then
  launcher = FindFileInAncestors(fso, root, "Experimental Autonomous AI Monkey Maker\scripts\run-ps-noconsole.py")
End If

If pythonw <> "" And launcher <> "" Then
  If fso.FileExists(pythonw) And fso.FileExists(launcher) Then
    cmd = """" & pythonw & """ """ & launcher & """ """ & ps1 & """"
    WScript.Quit shell.Run(cmd, 0, True)
  End If
End If

cmd = "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & ps1 & """"
WScript.Quit shell.Run(cmd, 0, True)
