#!/bin/bash

PLIST_DST="$HOME/Library/LaunchAgents/com.alp.liz.plist"

echo ""
echo "╔══════════════════════════════════════╗"
echo "║  LİZ  Otomatik Başlatma     ║"
echo "║         Kaldırılıyor...              ║"
echo "╚══════════════════════════════════════╝"
echo ""

if [ ! -f "$PLIST_DST" ]; then
    echo "ℹ️  Kurulu değil, yapacak bir şey yok."
    exit 0
fi

launchctl unload "$PLIST_DST" 2>/dev/null && echo "✅ LaunchAgent durduruldu"
rm -f "$PLIST_DST" && echo "✅ Plist silindi"

echo ""
echo "✔️  LİZ artık otomatik açılmayacak."
echo ""
