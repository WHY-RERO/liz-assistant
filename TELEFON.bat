@echo off
chcp 65001 >nul
title LIZ - TELEFONDAN BAGLAN

set "APP=%~dp0"
if exist "%~dp0sistem\main.py" set "APP=%~dp0sistem\"

set "PY=%APP%.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%APP%venv\Scripts\python.exe"

if not exist "%PY%" (
    echo.
    echo Once kurulumu tamamla: BASLAT.bat dosyasina cift tikla.
    echo.
    pause
    exit /b 1
)

"%PY%" "%APP%main.py" --web

echo.
echo LIZ Web durdu.
pause
