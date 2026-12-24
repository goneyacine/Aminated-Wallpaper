@echo off
if not exist "%~dp0live\RainyDesk.exe" goto unpack
start "" "%~dp0live\RainyDesk.exe" --install
exit /b 0
:unpack
echo.
echo   Please unpack the whole zip file first:
echo   right-click it, choose "Extract All...", then start this file again from the new folder.
echo.
pause
exit /b 1
