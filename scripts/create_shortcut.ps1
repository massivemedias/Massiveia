$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\Massive IA.lnk")
$Shortcut.TargetPath = "C:\Users\Maudite Machine\Documents\Massive IA\massive-ia\scripts\start_all.bat"
$Shortcut.WorkingDirectory = "C:\Users\Maudite Machine\Documents\Massive IA\massive-ia"
$Shortcut.Description = "Lance Massive IA (Ollama + Tunnel + FastAPI)"
$Shortcut.IconLocation = "shell32.dll,21"
$Shortcut.Save()
Write-Host "Raccourci cree sur le Bureau !" -ForegroundColor Green
