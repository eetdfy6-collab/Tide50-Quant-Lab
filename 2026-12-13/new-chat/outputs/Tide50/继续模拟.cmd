@echo off
cd /d "%~dp0"
start "" pythonw.exe -B "%~dp0trial.py" run
