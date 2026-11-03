# scripts/create_app_shortcuts.ps1
# Creates native Windows Start Menu and Desktop shortcuts for SPIDY

$WshShell = New-Object -ComObject WScript.Shell

$ProjectRoot = "C:\SPIDY"
$TargetExe = "C:\SPIDY\.venv\Scripts\pythonw.exe"
$ScriptArgs = "src\ui_app\launcher.py"
$IconPath = "C:\SPIDY\data\spidy.ico"
$Description = "SPIDY Holographic Desktop AI Assistant"

# 1. Desktop Shortcut
$DesktopFolder = [System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::Desktop)
$DesktopLnkPath = Join-Path -Path $DesktopFolder -ChildPath "SPIDY.lnk"

$Shortcut = $WshShell.CreateShortcut($DesktopLnkPath)
$Shortcut.TargetPath = $TargetExe
$Shortcut.Arguments = $ScriptArgs
$Shortcut.WorkingDirectory = $ProjectRoot
$Shortcut.IconLocation = "$IconPath, 0"
$Shortcut.Description = $Description
$Shortcut.Save()
Write-Host "Created Desktop Shortcut: $DesktopLnkPath"

# 2. Start Menu Programs Shortcut
$StartMenuPrograms = [System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::Programs)
$StartMenuLnkPath = Join-Path -Path $StartMenuPrograms -ChildPath "SPIDY.lnk"

$StartShortcut = $WshShell.CreateShortcut($StartMenuLnkPath)
$StartShortcut.TargetPath = $TargetExe
$StartShortcut.Arguments = $ScriptArgs
$StartShortcut.WorkingDirectory = $ProjectRoot
$StartShortcut.IconLocation = "$IconPath, 0"
$StartShortcut.Description = $Description
$StartShortcut.Save()
Write-Host "Created Start Menu Shortcut: $StartMenuLnkPath"
