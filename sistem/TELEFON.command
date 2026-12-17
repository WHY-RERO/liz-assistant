#!/bin/bash

DIR="$(cd "$(dirname "$0")" && pwd)"

for w in "$DIR/sistem/liz_web" "$DIR/liz_web"; do
    if [ -f "$w/WEB_BASLAT.command" ]; then
        exec bash "$w/WEB_BASLAT.command"
    fi
done

echo ""
echo "❌ Telefon sunucusu dosyaları bulunamadı."
echo "   Önce BASLAT.command'a çift tıklayıp kurulumu tamamla."
echo ""
read -p "Kapatmak için Enter'a bas..."
exit 1
