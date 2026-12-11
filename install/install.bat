@echo off
rem Double-click to install FieldLab. The work is done by install.ps1 in the same folder.
if not exist "%~dp0install.ps1" (
    echo Prvo raspakuj ceo zip: desni klik na fajl, pa "Extract All...".
    echo Onda otvori raspakovani folder i ponovo pokreni install.bat.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
set FIELDLAB_RESULT=%ERRORLEVEL%
if not defined FIELDLAB_NO_PAUSE pause
exit /b %FIELDLAB_RESULT%
