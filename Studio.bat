@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "pyexe=.venv\Scripts\python.exe"
if exist "%pyexe%" goto check
echo Preparing Print Code Markdown for the first time...
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.10 or newer from https://www.python.org/downloads/ and try again.
        goto failed
    )
    py -3 -m venv .venv
) else (
    python -m venv .venv
)
if errorlevel 1 goto failed
:check
"%pyexe%" -c "import app.gui" >nul 2>&1
if not errorlevel 1 goto launch
echo Installing the desktop dependencies in .venv ...
"%pyexe%" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
"%pyexe%" -c "import app.gui" || goto failed
:launch
start "" ".venv\Scripts\pythonw.exe" -m app.gui "%~1"
if errorlevel 1 goto failed
popd
exit /b 0
:failed
echo Setup failed. Check your Python installation and network connection.
popd
pause
exit /b 1
