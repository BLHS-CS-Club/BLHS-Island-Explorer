@echo off
rem Gets the folder for your first island from GitHub, and opens it in VS Code and in the game.
rem Open this file again whenever you want to go on, because your island stays the way you left it.
setlocal
title The lighthouse
set "to=%USERPROFILE%\CS-Club\First-Island"
set "from=https://github.com/BLHS-CS-Club/First-Island/releases/download/download/first-island.zip"
set "zip=%TEMP%\first-island.zip"
rem the ones that come with Windows, because Git brings a tar that doesn't know what a zip is
set "sys=%SystemRoot%\System32"

rem this one comes last, so when it's there, everything is there
if exist "%to%\download.json" goto play

echo.
echo   Getting everything for your first island. It takes about a minute.
echo.
if not exist "%to%" mkdir "%to%"
rem a school filter often can't say if a certificate is still good, and an old curl doesn't know that word
"%sys%\curl.exe" -fL --retry 2 --ssl-revoke-best-effort --progress-bar -o "%zip%" "%from%" || "%sys%\curl.exe" -fL --retry 2 --progress-bar -o "%zip%" "%from%"
if errorlevel 1 goto offline
"%sys%\tar.exe" -xf "%zip%" -C "%to%"
if errorlevel 1 goto broken
del "%zip%"

:play
"%to%\python\python.exe" "%to%\play.py" --code
if not errorlevel 1 exit /b
goto wait

:offline
echo.
echo   GitHub doesn't answer. Check that this computer is online, and then open this file again.
goto wait

:broken
echo.
echo   Something went wrong with the download. Open this file again, and if it happens twice, show it to one of us.

:wait
echo.
pause
