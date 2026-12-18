@echo off
setlocal
cd /d "%~dp0"

set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
    echo Inno Setup 6 est requis : https://jrsoftware.org/isdl.php
    pause
    exit /b 1
)

set "VERSION="
for /f "tokens=3" %%v in ('findstr /b "__version__" mixer\__init__.py') do set "VERSION=%%~v"
if "%VERSION%"=="" (
    echo Version introuvable dans mixer\__init__.py.
    pause
    exit /b 1
)

if not exist "dist\OpenWinMixer.exe" (
    echo dist\OpenWinMixer.exe est absent. Construisez d'abord l'executable avec PyInstaller.
    pause
    exit /b 1
)

"%ISCC%" /DMyAppVersion="%VERSION%" installer.iss
if errorlevel 1 (
    echo.
    echo La creation de l'installateur a echoue.
    pause
    exit /b 1
)

echo.
echo Installateur cree : dist\OpenWinMixer-Setup-%VERSION%.exe
pause
exit /b 0
