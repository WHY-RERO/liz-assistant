@echo off
chcp 65001 >nul
title LIZ — Telefon icin guvenlik duvari izni


net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Yonetici izni isteniyor...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo.
echo ============================================================
echo   LIZ — Telefon baglantisi icin guvenlik duvari izni
echo ============================================================
echo.

netsh advfirewall firewall delete rule name="LIZ Telefon" >nul 2>&1
netsh advfirewall firewall add rule name="LIZ Telefon" dir=in action=allow protocol=TCP localport=8765-8766 profile=any

if %errorlevel% equ 0 (
    echo.
    echo   [TAMAM] Izin verildi.
    echo   Simdi LIZ'te TELEFON panelini yeniden baslat ve QR'i okut.
) else (
    echo.
    echo   [HATA] Kural eklenemedi.
    echo   Windows Guvenlik Duvari ayarlarindan LIZ'e elle izin ver.
)

echo.
echo   Izni geri almak icin:
echo     netsh advfirewall firewall delete rule name="LIZ Telefon"
echo.
pause
