@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (.venv\Scripts\python.exe sinov_oyna.py) else (python sinov_oyna.py)
pause
