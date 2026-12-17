@echo off
chcp 65001 >nul
title LIZ - TELEFONDAN BAGLAN

if not exist "%~dp0LIZ.exe" (
    echo.
    echo LIZ.exe bulunamadi. Bu dosya LIZ.exe ile ayni klasorde olmali.
    echo.
    pause
    exit /b 1
)

"%~dp0LIZ.exe" --web

echo.
echo LIZ Web durdu.
pause
