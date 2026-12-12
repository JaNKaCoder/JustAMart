@echo off
cd /d "%~dp0"
rem pyw is the py launcher's windowed mode: same interpreter as "py", no console window.
where pyw >nul 2>nul
if not errorlevel 1 (
    start "" pyw main.py
    exit /b 0
)
where py >nul 2>nul
if not errorlevel 1 (
    start "" py main.py
    exit /b 0
)
echo Python не найден. Установите Python 3.11+ с python.org.
pause
exit /b 1
