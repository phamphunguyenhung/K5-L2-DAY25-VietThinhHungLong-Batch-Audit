@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"

set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"

echo Running Day 25 post-QC finalization...
"%PY%" -X utf8 scripts\finalize_submission.py %*
set "EC=%ERRORLEVEL%"

echo.
if not "%EC%"=="0" (
    echo [ERROR] finalize_submission.py exited with code %EC%.
) else (
    echo [DONE] Review the summary and Git commands above before tagging or pushing.
)

popd
pause
exit /b %EC%
