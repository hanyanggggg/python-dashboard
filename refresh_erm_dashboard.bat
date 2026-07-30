@echo off
setlocal

set PYTHON_EXE=C:\Users\hanyang.khoo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
set PROJECT_DIR=C:\Users\hanyang.khoo\Desktop\risk automation
set DASHBOARD=C:\Users\hanyang.khoo\Desktop\risk automation\outputs\python_risk_automation\ERM_Risk_Dashboard.html

echo Refreshing ERM risk dashboard...
echo.

"%PYTHON_EXE%" "%PROJECT_DIR%\risk_register_automation.py"
if errorlevel 1 (
    echo.
    echo Failed while refreshing risk register data.
    pause
    exit /b 1
)

"%PYTHON_EXE%" "%PROJECT_DIR%\erm_html_dashboard.py"
if errorlevel 1 (
    echo.
    echo Failed while rebuilding HTML dashboard.
    pause
    exit /b 1
)

echo.
echo Dashboard refreshed successfully.
echo Opening dashboard...
start "" "%DASHBOARD%"

pause
