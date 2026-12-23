@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  echo Drop one fictional PDF, JPG or PNG file onto check-scan.cmd.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Set up Python in .venv first. See docs\operations.md.
  pause
  exit /b 1
)
if exist "%ProgramFiles%\Tesseract-OCR\tesseract.exe" set "PATH=%ProgramFiles%\Tesseract-OCR;%PATH%"
".venv\Scripts\python.exe" -m approval check-scan -- "%~f1"
pause
