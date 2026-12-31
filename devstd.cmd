@echo off
setlocal
set "SCRIPT=%~dp0scripts\devstd.py"
python "%SCRIPT%" %*
exit /b %ERRORLEVEL%