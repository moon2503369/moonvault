@echo off
cd /d "%~dp0"
taskkill /IM MoonVault.exe /F >nul 2>&1
py -m pip install --upgrade pyinstaller pywebview pystray pillow || goto :fail
py -m PyInstaller --noconfirm --onefile --noconsole --hidden-import pystray._win32 --add-data "app.html;." --add-data "bg.jpg;." --add-data "logo.jpg;." --add-data "apple-touch-icon.png;." --icon moonvault.ico --name MoonVault server.py || goto :fail
copy /y dist\MoonVault.exe dist\MoonVault-Portable.exe >nul
set "ISCC="
for /d %%D in ("%ProgramFiles(x86)%\Inno Setup*" "%ProgramFiles%\Inno Setup*" "%LocalAppData%\Programs\Inno Setup*") do if exist "%%~D\ISCC.exe" set "ISCC=%%~D\ISCC.exe"
if not defined ISCC (
  echo Portable fertig: dist\MoonVault-Portable.exe
  echo Fuer den Installer zusaetzlich Inno Setup von jrsoftware.org installieren und erneut starten.
  goto :end
)
"%ISCC%" installer.iss || goto :fail
echo Fertig: dist\MoonVault-Portable.exe und dist\MoonVault-Setup.exe
:end
if not defined CI pause
exit /b 0
:fail
echo Fehler. Ist Python installiert?
if not defined CI pause
exit /b 1
