@echo off
cd /d "%~dp0"
taskkill /IM MoonVault.exe /F >nul 2>&1
py -m pip install --upgrade pyinstaller || goto :fail
py -m pip install --upgrade pywebview || echo Ohne pywebview: das Fenster nutzt Edge im App-Modus.
py -m PyInstaller --onefile --noconsole --add-data "app.html;." --add-data "bg.jpg;." --add-data "logo.jpg;." --add-data "apple-touch-icon.png;." --icon moonvault.ico --name MoonVault server.py || goto :fail
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Moon Vault.lnk')); $s.TargetPath=(Join-Path (Get-Location) 'dist\MoonVault.exe'); $s.Save()"
echo Fertig: dist\MoonVault.exe und Verknuepfung "Moon Vault" auf dem Desktop
pause
exit /b 0
:fail
echo Fehler. Ist Python installiert?
pause
exit /b 1
