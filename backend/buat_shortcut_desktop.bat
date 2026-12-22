@echo off
setlocal
set "BACKEND_DIR=%~dp0"
if "%BACKEND_DIR:~-1%"=="\" set "BACKEND_DIR=%BACKEND_DIR:~0,-1%"
set "ICON_PATH=%BACKEND_DIR%\kala.ico"
set "SCRIPT_PATH=%BACKEND_DIR%\desktop.py"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$pyw = (Get-Command pyw -ErrorAction SilentlyContinue).Source;" ^
  "if (-not $pyw) { $pyw = (Get-Command pythonw -ErrorAction SilentlyContinue).Source };" ^
  "if (-not $pyw) { $pyw = 'py' };" ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$desktop = [Environment]::GetFolderPath('Desktop');" ^
  "$sc = $ws.CreateShortcut((Join-Path $desktop 'Kala.lnk'));" ^
  "$sc.TargetPath = $pyw;" ^
  "$sc.Arguments = '\"%SCRIPT_PATH%\"';" ^
  "$sc.WorkingDirectory = '%BACKEND_DIR%';" ^
  "$sc.IconLocation = '%ICON_PATH%';" ^
  "$sc.Description = 'Kala — Daily Schedule Dashboard';" ^
  "$sc.Save();" ^
  "Write-Host 'Shortcut Kala berhasil dibuat di Desktop!' -ForegroundColor Cyan"

pause
