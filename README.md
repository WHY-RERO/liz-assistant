<div align="center">

# 🎙️ LİZ

### Sesli Kişisel Asistan

Google **Gemini Live API** ile gerçek zamanlı Türkçe konuşan, bilgisayarı sesle kontrol eden kişisel asistan.
Windows ve macOS'ta tek kod tabanıyla çalışır; telefon tarayıcısından da kullanılabilir.

![Python](https://img.shields.io/badge/Python_3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_Live-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![.NET](https://img.shields.io/badge/WPF_+_WebView2-512BD4?style=for-the-badge&logo=dotnet&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=three.js&logoColor=white)

![Windows](https://img.shields.io/badge/Windows-0078D4?style=flat-square&logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white)
![License](https://img.shields.io/badge/lisans-MIT-green?style=flat-square)

</div>

---

## ✨ Özellikler

| | |
|---|---|
| 🗣️ **Sesli sohbet** | Gemini Live ile kesintisiz, sözü kesilebilen konuşma |
| 📅 **Takvim ve anımsatıcılar** | Etkinlik ekleme, okuma, silme (Outlook veya yerleşik takvim) |
| 💬 **WhatsApp** | Kişi adı veya numarayla mesaj hazırlama ve gönderme |
| 👁️ **Ekran ve kamera** | Aktif pencereyi veya webcam görüntüsünü modele aktarma |
| 🎵 **Medya** | Spotify veya YouTube'da müzik çalma |
| 🚀 **Uygulama açma** | Başlat menüsünü tarayarak uygulama başlatma |
| 💻 **Kabuk** | Güvenlik filtreli PowerShell / bash komutları |
| 🧠 **Kalıcı hafıza** | Hava durumu, sistem bilgisi ve kullanıcıya dair hatırlananlar |
| 📱 **Telefondan kontrol** | Telefon tarayıcısından kendi bilgisayarını kullanma (QR ile bağlantı) |
| 🌌 **Arayüz** | Three.js tabanlı animasyonlu masaüstü arayüzü (WPF + WebView2) |

## 🚀 Kurulum

### Windows

`BASLAT.bat` dosyasına çift tıklayın. İlk çalıştırmada Python 3.12'yi (winget) kurar, sanal ortam oluşturur, paketleri yükler, masaüstü kısayolu ekler ve asistanı başlatır.

### macOS

```bash
./sistem/BASLAT.command
```

### Elle kurulum

```bash
cd sistem
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
python main.py
```

macOS'ta etkinleştirme komutu `source .venv/bin/activate` şeklindedir.

> [!TIP]
> İlk açılışta **Gemini API anahtarı** istenir. Ücretsiz anahtarı [aistudio.google.com/apikey](https://aistudio.google.com/apikey) adresinden alabilirsiniz.

## ⚙️ Yapılandırma

`sistem/config/api_keys.example.json` dosyasını `api_keys.json` adıyla kopyalayın:

| Anahtar | Açıklama |
|---|---|
| `gemini_api_key` | Zorunlu |
| `voice` | Gemini sesi (Charon, Puck, Aoede, Kore, Fenrir, Leda, Orus, Zephyr) |
| `calendar_backend` | `auto` (varsayılan) / `outlook` / `local` |
| `web_remote_access` | `false` ise telefon erişimi yalnızca yerel ağla sınırlanır |

Kişisel dosyalar (`api_keys.json`, `memory.json`, `phone_book.json`, takvim dosyaları) yalnızca yerel bilgisayarda tutulur ve `.gitignore` ile depodan hariç bırakılır. Örnek şablonlar `*.example.json` dosyalarındadır.

## 📱 Telefondan Kontrol

`TELEFON.bat` sunucuyu, bilgisayar ajanını ve isteğe bağlı Cloudflare tünelini başlatır; ekrana adres ve QR kod basar.

> [!WARNING]
> Adres bir token ile korunur. **Şifre gibi davranın, kimseyle paylaşmayın.**

## 📦 EXE Derleme

```powershell
cd sistem
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

| Seçenek | Etkisi |
|---|---|
| `-Console` | Konsol penceresiyle derler (hata ayıklama) |
| `-OneFile` | Tek dosya .exe |
| `-Clean` | Sıfırdan derler |

Tanılama için: `LIZ.exe --selftest`

## 📁 Proje Yapısı

```
├── BASLAT.bat / BASLAT.ps1   Windows kurulum ve başlatıcı
├── TELEFON.bat               telefon erişimi başlatıcı
└── sistem/
    ├── main.py               Gemini Live çekirdeği, ses döngüsü, araç dağıtımı
    ├── liz_ui.py             masaüstü arayüz köprüsü
    ├── tool_defs.py          Gemini function-calling araç tanımları
    ├── prompt_loader.py      sistem talimatını platforma uyarlar
    ├── actions/              takvim, WhatsApp, medya, ekran, kabuk, hava durumu
    ├── arayuz/Liz/           WPF + WebView2 arayüz (Three.js sahnesi)
    ├── liz_web/              telefon sunucusu (FastAPI) ve bilgisayar ajanı
    ├── helpers/              macOS takvim ve ekran yardımcıları (Swift)
    ├── memory/               kalıcı hafıza yöneticisi
    └── core/prompt.txt       asistan talimatları
```

## ⚠️ Bilinen Sınırlar

- Ücretsiz Cloudflare tünelinin adresi her başlatmada değişir.
- Outlook'a yazmak yapılandırılmış bir Outlook profili gerektirir.
- Spotify / WhatsApp otomasyonu tuş simülasyonu kullanır; bu sırada başka pencereye tıklanmamalıdır.

## 📄 Lisans

[MIT](LICENSE) lisansı ile dağıtılmaktadır.

Üçüncü taraf bileşenler: `cloudflared` Apache-2.0 ([sistem/CLOUDFLARED_LICENSE.txt](sistem/CLOUDFLARED_LICENSE.txt)), Three.js MIT ([sistem/arayuz/Liz/web/vendor/three/LICENSE](sistem/arayuz/Liz/web/vendor/three/LICENSE)).

---

<div align="center">

**RERO** · Diyarbakır, Türkiye

[![GitHub](https://img.shields.io/badge/GitHub-WHY--RERO-181717?style=flat-square&logo=github)](https://github.com/WHY-RERO)
[![Web](https://img.shields.io/badge/Web-why--reronuzzz.com-0A66C2?style=flat-square&logo=googlechrome&logoColor=white)](https://why-reronuzzz.com)

</div>
