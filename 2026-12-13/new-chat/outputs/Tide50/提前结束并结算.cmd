@echo off
cd /d "%~dp0"
choice /c YN /n /m "End this 15-day paper trial permanently and settle now? [Y/N] "
if errorlevel 2 exit /b
if not "%errorlevel%"=="1" exit /b
python.exe -B "%~dp0trial.py" stop
