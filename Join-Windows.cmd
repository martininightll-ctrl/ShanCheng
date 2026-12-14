@echo off
setlocal
cd /d "%~dp0"
set "name=ShanCheng-Hongyadong-Win64-v0.1.0.zip"
if exist "%name%" goto exists
if not exist "%name%.001" goto missing
if not exist "%name%.002" goto missing
echo Joining both parts. Please keep this window open...
copy /b "%name%.001"+"%name%.002" "%name%" >nul
if errorlevel 1 goto fail
echo Verifying SHA-256...
certutil -hashfile "%name%" SHA256 | findstr /i /c:"ae650427ee320be7291cacd295783a6f0a3e8543f952146c543d0ebd2e885d1e" >nul
if errorlevel 1 goto fail
echo Verified. Extract all files from %name% before starting the game.
pause
exit /b 0
:missing
echo Keep this script and both parts .001 and .002 in the same folder.
pause
exit /b 2
:exists
echo A ZIP file already exists. It has not been overwritten.
pause
exit /b 3
:fail
echo Verification failed. Do not open the ZIP. Check free space and both download sizes.
pause
exit /b 4
