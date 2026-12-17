# LİZ — Sesli Kişisel Asistan

Google **Gemini Live API** ile gerçek zamanlı Türkçe konuşan, bilgisayarı sesle kontrol eden kişisel asistan. Windows ve macOS'ta tek kod tabanıyla çalışır; telefon tarayıcısından da kullanılabilir.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-Live%20API-4285F4?logo=google&logoColor=white)
![.NET](https://img.shields.io/badge/.NET-10%20WPF%20%2B%20WebView2-512BD4?logo=dotnet&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-lightgrey)

## Özellikler

| | |
|---|---|
| **Sesli sohbet** | Gemini Live ile kesintisiz, sözü kesilebilen konuşma |
| **Takvim ve anımsatıcılar** | Etkinlik ekleme, okuma, silme — Outlook veya yerleşik takvim |
| **WhatsApp** | Kişi adı veya numarayla mesaj hazırlama ve gönderme |
| **Ekran ve kamera** | Aktif pencereyi veya webcam görüntüsünü modele aktarma |
| **Medya** | Spotify veya YouTube'da müzik çalma |
| **Uygulama açma** | Başlat menüsünü tarayarak uygulama başlatma |
| **Kabuk** | Güvenlik filtreli PowerShell / bash komutları |
| **Hava durumu, sistem bilgisi, kalıcı hafıza** | |
| **Telefondan kontrol** | Telefon tarayıcısından kendi bilgisayarını kullanma (QR ile bağlantı) |
| **Arayüz** | Three.js tabanlı animasyonlu masaüstü arayüzü (WPF + WebView2) |

## Kurulum

### Windows

`BASLAT.bat` dosyasına çift tıklayın. İlk çalıştırmada Python 3.12'yi (winget) kurar, sanal ortam oluşturur, paketleri yükler, masaüstü kısayolu ekler ve başlatır.

### macOS

```bash
./sistem/BASLAT.command
```

### Elle kurulum

```bash
cd sistem
python -m venv .venv
.venv/Scripts/activate          # macOS: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

İlk açılışta **Gemini API anahtarı** istenir: [aistudio.google.com/apikey](https://aistudio.google.com/apikey)

## Yapılandırma

`sistem/config/api_keys.example.json` dosyasını `api_keys.json` adıyla kopyalayın:

| Anahtar | Açıklama |
|---|---|
| `gemini_api_key` | Zorunlu |
| `voice` | Gemini sesi (Charon, Puck, Aoede, Kore, Fenrir, Leda, Orus, Zephyr) |
| `calendar_backend` | `auto` (varsayılan) / `outlook` / `local` |
| `web_remote_access` | `false` ise telefon erişimi yalnızca yerel ağla sınırlanır |

Kişisel dosyalar (`api_keys.json`, `memory.json`, `phone_book.json`, takvim dosyaları) yalnızca yerel bilgisayarda tutulur ve `.gitignore` ile depodan hariç bırakılır. Örnek şablonlar `*.example.json` dosyalarındadır.

## Telefondan kontrol

`TELEFON.bat` sunucuyu, bilgisayar ajanını ve isteğe bağlı Cloudflare tünelini başlatır; ekrana adres ve QR kod basar. Adres bir token ile korunur — **şifre gibi davranın, paylaşmayın.**

## EXE derleme

```powershell
cd sistem
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

| Seçenek | Etkisi |
|---|---|
| `-Console` | Konsol penceresiyle derler (hata ayıklama) |
| `-OneFile` | Tek dosya .exe |
| `-Clean` | Sıfırdan derler |

Tanılama: `LIZ.exe --selftest`

## Proje yapısı

```
BASLAT.bat / BASLAT.ps1   Windows kurulum ve başlatıcı
TELEFON.bat               telefon erişimi başlatıcı
sistem/
  main.py                 Gemini Live çekirdeği, ses döngüsü, araç dağıtımı
  liz_ui.py               masaüstü arayüz köprüsü
  tool_defs.py            Gemini function-calling araç tanımları
  prompt_loader.py        sistem talimatını platforma uyarlar
  actions/                takvim, WhatsApp, medya, ekran, kabuk, hava durumu ...
  arayuz/Liz/             WPF + WebView2 arayüz (Three.js sahnesi)
  liz_web/                telefon sunucusu (FastAPI) ve bilgisayar ajanı
  helpers/                macOS takvim ve ekran yardımcıları (Swift)
  memory/                 kalıcı hafıza yöneticisi
  core/prompt.txt         asistan talimatları
```

## Bilinen sınırlar

- Ücretsiz Cloudflare tünelinin adresi her başlatmada değişir.
- Outlook'a yazmak yapılandırılmış bir Outlook profili gerektirir.
- Spotify / WhatsApp otomasyonu tuş simülasyonu kullanır; bu sırada başka pencereye tıklanmamalıdır.

## Lisanslar

`cloudflared` Apache-2.0 lisanslıdır (`sistem/CLOUDFLARED_LICENSE.txt`). Three.js MIT lisanslıdır (`sistem/arayuz/Liz/web/vendor/three/LICENSE`).

## Geliştirici

**RERO** · Diyarbakır, Türkiye
GitHub: [@WHY-RERO](https://github.com/WHY-RERO) · Web: [why-reronuzzz.com](https://why-reronuzzz.com)
