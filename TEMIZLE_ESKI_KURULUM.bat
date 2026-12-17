@echo off
chcp 65001 >nul
title LIZ — Eski JARVIS kurulumlarini ve engelleri temizle


net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Yonetici izni isteniyor...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo.
echo ============================================================
echo   LIZ — Eski JARVIS kalintilarini temizleme
echo ============================================================
echo.

echo [1/3] Calisan JARVIS surecleri kapatiliyor...
taskkill /IM JARVIS.exe /T /F >nul 2>&1
taskkill /IM jarvis.exe /T /F >nul 2>&1
taskkill /IM cloudflared.exe /T /F >nul 2>&1
echo       tamam
echo.

echo [2/3] Eski guvenlik duvari kurallari siliniyor...
for %%N in ("jarvis" "JARVIS" "JARVIS.exe" "jarvis.exe" "JARVIS Telefon" "LIZ Telefon") do (
    netsh advfirewall firewall delete rule name=%%N >nul 2>&1
)
echo       tamam
echo.

echo [3/3] Yeni izin ekleniyor (8765-8766)...
netsh advfirewall firewall add rule name="LIZ Telefon" dir=in action=allow protocol=TCP localport=8765-8766 profile=any >nul 2>&1

if %errorlevel% equ 0 (
    echo       tamam
) else (
    echo       EKLENEMEDI - elle izin vermen gerekebilir
)

echo.
echo ============================================================
echo   BITTI
echo ============================================================
echo.
echo   SIMDI SIRASIYLA:
echo     1. Eski JARVIS klasorlerini/dosyalarini SIL
echo        (ozellikle masaustundeki tek basina jarvis.exe)
echo     2. Yeni "JARVIS V3.2" zip'ini C:\JARVIS gibi
echo        BASIT bir klasore cikar (OneDrive icine DEGIL)
echo     3. Oradaki JARVIS.exe'yi calistir
echo     4. TELEFON panelinde surumun v3.2 yazdigini dogrula
echo.
pause
