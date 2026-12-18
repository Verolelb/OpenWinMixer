@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--nopause" set "NOPAUSE=1"

set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=py -3"

set "VERSION="
for /f "tokens=3" %%v in ('findstr /b "__version__" mixer\__init__.py') do set "VERSION=%%~v"
if "%VERSION%"=="" (
    echo Version introuvable dans mixer\__init__.py.
    if not defined NOPAUSE pause
    exit /b 1
)

echo Version : %VERSION%

"%PY%" update_readme_links.py
if errorlevel 1 (
    if not defined NOPAUSE pause
    exit /b 1
)

"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name OpenWinMixer --icon assets/logo.ico --add-data "assets;assets" openwinmixer.py
if errorlevel 1 (
    echo.
    echo La creation de l'executable a echoue.
    if not defined NOPAUSE pause
    exit /b 1
)

copy /Y "dist\OpenWinMixer.exe" "dist\OpenWinMixer-Portable-%VERSION%.exe" >nul
if errorlevel 1 (
    echo.
    echo Copie de l'executable portable impossible.
    if not defined NOPAUSE pause
    exit /b 1
)

set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
    echo Inno Setup 6 est requis : https://jrsoftware.org/isdl.php
    if not defined NOPAUSE pause
    exit /b 1
)

"%ISCC%" /DMyAppVersion="%VERSION%" installer.iss
if errorlevel 1 (
    echo.
    echo La creation de l'installateur a echoue.
    if not defined NOPAUSE pause
    exit /b 1
)

echo.
echo Portable : dist\OpenWinMixer-Portable-%VERSION%.exe
echo Setup    : dist\OpenWinMixer-Setup-%VERSION%.exe
echo README   : liens mis a jour pour la version %VERSION%
if not defined NOPAUSE pause
exit /b 0
