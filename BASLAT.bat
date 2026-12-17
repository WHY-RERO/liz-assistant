@echo off
chcp 65001 >nul
title LIZ
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0BASLAT.ps1"
if errorlevel 1 (
    echo.
    echo LIZ beklenmedik sekilde kapandi.
    pause
)
