@echo off
setlocal
cd /d "%~dp0"

set "PY=py -3"
where py >nul 2>nul
if errorlevel 1 (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 est requis : https://www.python.org/downloads/windows/
        pause
        exit /b 1
    )
    set "PY=python"
)

if not exist ".venv\Scripts\python.exe" (
    %PY% -m venv .venv
    if errorlevel 1 goto :error
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo Installation terminee. Lancez OpenWinMixer.cmd.
pause
exit /b 0

:error
echo.
echo L'installation a echoue.
pause
exit /b 1
