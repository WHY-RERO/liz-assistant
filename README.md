<div align="center">

# 🎙️ LİZ

### Real-Time Voice Assistant

A personal assistant that speaks Turkish in real time using the Google **Gemini Live API** and controls your computer by voice.
Runs on Windows and macOS from a single codebase and can also be used from a phone browser.

![Python](https://img.shields.io/badge/Python_3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_Live-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![.NET](https://img.shields.io/badge/WPF_+_WebView2-512BD4?style=for-the-badge&logo=dotnet&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=three.js&logoColor=white)

![Windows](https://img.shields.io/badge/Windows-0078D4?style=flat-square&logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

</div>

---

## ✨ Features

| | |
|---|---|
| 🗣️ **Voice conversation** | Continuous, interruptible conversation with Gemini Live |
| 📅 **Calendar & reminders** | Add, read and delete events (Outlook or built-in calendar) |
| 💬 **WhatsApp** | Compose and send messages by contact name or number |
| 👁️ **Screen & camera** | Share the active window or webcam feed with the model |
| 🎵 **Media** | Play music on Spotify or YouTube |
| 🚀 **App launcher** | Launch applications by scanning the Start menu |
| 💻 **Shell** | Safety-filtered PowerShell / bash commands |
| 🧠 **Persistent memory** | Weather, system info and long-term user memory |
| 📱 **Phone control** | Use your own computer from a phone browser (QR pairing) |
| 🌌 **Interface** | Animated Three.js desktop UI (WPF + WebView2) |

## 🚀 Installation

### Windows

Double-click `BASLAT.bat`. On first run it installs Python 3.12 (via winget), creates a virtual environment, installs dependencies, adds a desktop shortcut and starts the assistant.

### macOS

```bash
./sistem/BASLAT.command
```

### Manual setup

```bash
cd sistem
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
python main.py
```

On macOS, activate the environment with `source .venv/bin/activate`.

> [!TIP]
> A **Gemini API key** is requested on first launch. You can get a free key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey).

## ⚙️ Configuration

Copy `sistem/config/api_keys.example.json` to `api_keys.json`:

| Key | Description |
|---|---|
| `gemini_api_key` | Required |
| `voice` | Gemini voice (Charon, Puck, Aoede, Kore, Fenrir, Leda, Orus, Zephyr) |
| `calendar_backend` | `auto` (default) / `outlook` / `local` |
| `web_remote_access` | If `false`, phone access is limited to the local network |

Personal files (`api_keys.json`, `memory.json`, `phone_book.json`, calendar files) stay on the local machine and are excluded from the repository via `.gitignore`. Templates are provided as `*.example.json`.

## 📱 Phone Control

`TELEFON.bat` starts the server, the desktop agent and an optional Cloudflare tunnel, then prints the address and a QR code.

> [!WARNING]
> The address is protected by a token. **Treat it like a password and never share it.**

## 📦 Building the EXE

```powershell
cd sistem
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

| Option | Effect |
|---|---|
| `-Console` | Build with a console window (debugging) |
| `-OneFile` | Single-file .exe |
| `-Clean` | Clean build |

Diagnostics: `LIZ.exe --selftest`

## 📁 Project Structure

```
├── BASLAT.bat / BASLAT.ps1   Windows installer and launcher
├── TELEFON.bat               phone access launcher
└── sistem/
    ├── main.py               Gemini Live core, audio loop, tool dispatch
    ├── liz_ui.py             desktop UI bridge
    ├── tool_defs.py          Gemini function-calling tool definitions
    ├── prompt_loader.py      adapts the system prompt per platform
    ├── actions/              calendar, WhatsApp, media, screen, shell, weather
    ├── arayuz/Liz/           WPF + WebView2 UI (Three.js scene)
    ├── liz_web/              phone server (FastAPI) and desktop agent
    ├── helpers/              macOS calendar and screen helpers (Swift)
    ├── memory/               persistent memory manager
    └── core/prompt.txt       assistant instructions
```

## ⚠️ Known Limitations

- The free Cloudflare tunnel address changes on every start.
- Writing to Outlook requires a configured Outlook profile.
- Spotify / WhatsApp automation uses simulated keystrokes; avoid clicking other windows while it runs.

## 📄 License

Distributed under the [MIT](LICENSE) License.

Third-party components: `cloudflared` Apache-2.0 ([sistem/CLOUDFLARED_LICENSE.txt](sistem/CLOUDFLARED_LICENSE.txt)), Three.js MIT ([sistem/arayuz/Liz/web/vendor/three/LICENSE](sistem/arayuz/Liz/web/vendor/three/LICENSE)).

---

<div align="center">

**RERO** · Diyarbakır, Türkiye

[![GitHub](https://img.shields.io/badge/GitHub-WHY--RERO-181717?style=flat-square&logo=github)](https://github.com/WHY-RERO)
[![Web](https://img.shields.io/badge/Web-why--reronuzzz.com-0A66C2?style=flat-square&logo=googlechrome&logoColor=white)](https://why-reronuzzz.com)

</div>
