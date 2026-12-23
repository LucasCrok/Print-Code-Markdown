@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 (
    python "Print_code.py" --interactive "%~1"
) else (
    py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.9 or newer from https://www.python.org/downloads/ and try again.
        popd
        pause
        exit /b 1
    )
    py -3 "Print_code.py" --interactive "%~1"
)
set "result=%errorlevel%"
popd
pause
exit /b %result%
