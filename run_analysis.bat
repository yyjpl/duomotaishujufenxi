@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

set PYTHONIOENCODING=utf-8

python analyze_faults_interactive.py %*

pause
