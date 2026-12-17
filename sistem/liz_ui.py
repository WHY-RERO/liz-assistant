import asyncio
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
from array import array
from pathlib import Path

from app_config import get_app_config_value
from app_paths import resource_path

ASSISTANT_NAME = "LİZ"
UI_PORT = 8765
BRIEF_INTERVAL = 600

BASE_DIR = Path(__file__).resolve().parent
UI_PROJECT = BASE_DIR / "arayuz" / "Liz"
UI_PUBLISH = BASE_DIR / "arayuz" / "bin"


class _Tee:
    def __init__(self, stream, fh):
        self._stream = stream
        self._fh = fh

    def write(self, text):
        try:
            if self._stream:
                self._stream.write(text)
        except Exception:
            pass
        try:
            self._fh.write(text)
            self._fh.flush()
        except Exception:
            pass
        return len(text)

    def flush(self):
        try:
            if self._stream:
                self._stream.flush()
        except Exception:
            pass

    def isatty(self):
        return False

    def __getattr__(self, name):
        return getattr(self._stream, name)


def enable_file_log() -> Path | None:
    try:
        from app_paths import data_path

        path = data_path("liz.log")
        if path.exists() and path.stat().st_size > 2 * 1024 * 1024:
            path.replace(path.with_suffix(".old.log"))
        fh = open(path, "a", encoding="utf-8", buffering=1)
        fh.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        sys.stdout = _Tee(sys.stdout, fh)
        sys.stderr = _Tee(sys.stderr, fh)
        return path
    except Exception:
        return None


def pcm_level(data: bytes) -> float:
    if not data:
        return 0.0
    samples = array("h")
    samples.frombytes(data[: len(data) - (len(data) % 2)])
    if not samples:
        return 0.0
    total = 0
    count = 0
    for i in range(0, len(samples), 4):
        s = samples[i]
        total += s * s
        count += 1
    rms = math.sqrt(total / max(1, count))
    return max(0.0, min(1.0, math.sqrt(rms / 9000.0)))


def _parse_weather(text: str) -> dict:
    low = (text or "").lower()
    if not text or "alınamadı" in low or "alinamadi" in low:
        return {"city": "Konum", "primary": "--", "details": ["Hava durumu alınamadı."]}
    prefix, _, body = text.partition(":")
    city = prefix.split(" için", 1)[0].split(" icin", 1)[0].strip().title() or "Konum"
    details = [p.strip(" .") for p in body.split(",") if p.strip()]
    primary = details[0].replace(" derece", "°C") if details else "--"
    return {"city": city, "primary": primary, "details": details[1:4] or ["Anlık veri hazır."]}


class LizUI:
    def __init__(self, port: int = UI_PORT):
        self.on_text_command = None
        self.on_pause_toggle = None
        self.on_effects_state_change = None
        self.on_webcam_toggle = None
        self.muted = False
        self.paused = False
        self.webcam_active = False
        self._state = "INITIALISING"
        self._port = port
        self._clients: set = set()
        self._brief: dict = {}
        self._levels = {"mic": 0.0, "out": 0.0}
        self._last_level_emit = 0.0
        self._last_frame_emit = 0.0
        self._closed = threading.Event()
        self._ready = threading.Event()
        self._proc: subprocess.Popen | None = None
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._serve, daemon=True, name="liz-ui-ws").start()
        self._ready.wait(6)
        threading.Thread(target=self._brief_loop, daemon=True, name="liz-brief").start()

    def _serve(self):
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._start_server())
        finally:
            self._ready.set()
        self._loop.run_forever()

    async def _start_server(self):
        from websockets.asyncio.server import serve

        last_error = None
        for port in range(self._port, self._port + 10):
            try:
                self._server = await serve(self._handler, "127.0.0.1", port, max_size=8 * 1024 * 1024)
                self._port = port
                print(f"[{ASSISTANT_NAME}] Arayüz köprüsü: ws://127.0.0.1:{port}")
                return
            except OSError as exc:
                last_error = exc
        raise RuntimeError(f"Arayüz portu açılamadı: {last_error}")

    async def _handler(self, ws):
        self._clients.add(ws)
        try:
            await ws.send(json.dumps(self._hello(), ensure_ascii=False))
            async for raw in ws:
                try:
                    self._on_message(json.loads(raw))
                except Exception as exc:
                    print(f"[{ASSISTANT_NAME}] Arayüz mesajı işlenemedi: {exc}")
        except Exception:
            pass
        finally:
            self._clients.discard(ws)

    def _hello(self) -> dict:
        return {
            "t": "hello",
            "name": ASSISTANT_NAME,
            "state": self._state,
            "muted": self.muted,
            "paused": self.paused,
            "cam": self.webcam_active,
            "brief": self._brief,
        }

    async def _broadcast(self, data: str):
        for ws in list(self._clients):
            try:
                await ws.send(data)
            except Exception:
                self._clients.discard(ws)

    def _emit(self, payload: dict):
        if not self._clients or self._loop.is_closed():
            return
        data = json.dumps(payload, ensure_ascii=False)
        try:
            asyncio.run_coroutine_threadsafe(self._broadcast(data), self._loop)
        except RuntimeError:
            pass

    def _on_message(self, msg: dict):
        kind = msg.get("t")
        if kind == "toggle":
            what = msg.get("what")
            if what == "mute":
                self.toggle_mute()
            elif what == "pause":
                self.toggle_pause()
            elif what == "cam":
                if self.on_webcam_toggle:
                    threading.Thread(target=self.on_webcam_toggle, args=(not self.webcam_active,), daemon=True).start()
            elif what == "sfx":
                if self.on_effects_state_change:
                    self.on_effects_state_change(bool(msg.get("value", True)))
        elif kind == "quit":
            self.shutdown()
        elif kind == "text" and self.on_text_command:
            self.on_text_command(str(msg.get("text", "")))

    def _emit_flags(self):
        self._emit({"t": "flags", "muted": self.muted, "paused": self.paused})

    def toggle_mute(self):
        self.muted = not self.muted
        self._emit_flags()
        self.write_log("SYS: Mikrofon kapatıldı." if self.muted else "SYS: Mikrofon açıldı.")

    def toggle_pause(self):
        self.paused = not self.paused
        if self.on_pause_toggle:
            self.on_pause_toggle(self.paused)
        self._emit_flags()
        self.write_log(f"SYS: {ASSISTANT_NAME} beklemede." if self.paused else f"SYS: {ASSISTANT_NAME} devam ediyor.")

    def set_state(self, state: str):
        if state == self._state:
            return
        self._state = state
        self._emit({"t": "state", "v": state})

    def write_log(self, text: str):
        text = str(text or "").strip()
        if not text:
            return
        for prefix, who in (("Siz:", "user"), (f"{ASSISTANT_NAME}:", "liz")):
            if text.startswith(prefix):
                body = text[len(prefix):].strip()
                print(f"[{'SEN' if who == 'user' else ASSISTANT_NAME}] {body}")
                self._emit({"t": "caption", "who": who, "text": body, "final": True})
                self._emit({"t": "log", "level": "USER" if who == "user" else "AI", "text": body})
                return
        level = "SYS"
        for prefix, lv in (("ERR:", "ERR"), ("SYS:", "SYS"), ("TOOL:", "TOOL"), ("WARN:", "WARN")):
            if text.startswith(prefix):
                level = lv
                text = text[len(prefix):].strip()
                break
        if level in ("ERR", "WARN"):
            print(f"[{level}] {text}")
        self._emit({"t": "log", "level": level, "text": text})

    def write_debug(self, text: str, level: str = "INFO"):
        if level in ("WARN", "ERROR"):
            self._emit({"t": "log", "level": "WARN" if level == "WARN" else "ERR", "text": str(text)})

    def live_caption(self, who: str, text: str):
        self._emit({"t": "caption", "who": who, "text": text, "final": False})

    def set_level(self, kind: str, value: float):
        self._levels[kind] = value
        now = time.monotonic()
        if now - self._last_level_emit >= 0.033:
            self._last_level_emit = now
            self._emit({"t": "level", "mic": round(self._levels["mic"], 3), "out": round(self._levels["out"], 3)})

    def feed_audio(self, kind: str, data: bytes):
        self.set_level(kind, pcm_level(data))

    def mark_user_activity(self, active: bool = True):
        if active:
            self._emit({"t": "activity"})

    def focus_panel(self, section: str, duration_ms: int = 4200):
        self._emit({"t": "focus", "panel": section, "ms": duration_ms})

    def yield_focus(self):
        self._emit({"t": "yield"})

    def expand_interface(self):
        self._emit({"t": "expand"})

    def bring_to_front(self, hwnd: int):
        self._emit({"t": "front", "hwnd": int(hwnd)})

    def play_success_sfx(self):
        self._emit({"t": "sfx", "name": "done"})

    def play_error_sfx(self):
        self._emit({"t": "sfx", "name": "error"})

    def set_webcam_active(self, active: bool):
        self.webcam_active = bool(active)
        self._emit({"t": "cam", "active": self.webcam_active})

    def update_webcam_preview(self, jpeg_bytes: bytes):
        now = time.monotonic()
        if not jpeg_bytes or now - self._last_frame_emit < 1 / 15:
            return
        self._last_frame_emit = now
        self._emit({"t": "frame", "jpg": base64.b64encode(jpeg_bytes).decode("ascii")})

    def tool_activity(self, name: str, detail: str = ""):
        self._emit({"t": "log", "level": "TOOL", "text": f"{name} {detail}".strip()})

    def wait_for_api_key(self, key_name: str = "gemini_api_key"):
        warned = False
        while not self._closed.is_set():
            if str(get_app_config_value(key_name, "") or "").strip():
                return
            if not warned:
                warned = True
                self.set_state("NO_KEY")
                self.write_log(f"ERR: API anahtarı bulunamadı. config/api_keys.json içindeki '{key_name}' alanını doldur.")
            time.sleep(2)

    def _brief_loop(self):
        while not self._closed.is_set():
            brief: dict = {}
            try:
                from actions.weather import get_weather_summary

                brief["weather"] = _parse_weather(get_weather_summary())
            except Exception as exc:
                brief["weather"] = {"city": "Konum", "primary": "--", "details": [f"Hava durumu alınamadı: {exc}"]}
            try:
                from actions.calendar import get_calendar_events

                brief["agenda"] = str(get_calendar_events("today", 4) or "")
            except Exception:
                brief["agenda"] = ""
            self._brief = brief
            self._emit({"t": "brief", **brief})
            self._closed.wait(BRIEF_INTERVAL)

    def _find_exe(self) -> Path | None:
        candidates = [
            UI_PUBLISH / "Liz.exe",
            resource_path("arayuz", "bin", "Liz.exe"),
            UI_PROJECT / "bin" / "Release" / "net10.0-windows" / "Liz.exe",
            UI_PROJECT / "bin" / "Debug" / "net10.0-windows" / "Liz.exe",
        ]
        for c in candidates:
            if c.exists():
                return c
        return None

    def _build_ui(self) -> Path | None:
        dotnet = shutil.which("dotnet")
        if not dotnet or not (UI_PROJECT / "Liz.csproj").exists():
            return None
        print(f"[{ASSISTANT_NAME}] Arayüz ilk kez derleniyor...")
        r = subprocess.run(
            [dotnet, "publish", str(UI_PROJECT), "-c", "Release", "-o", str(UI_PUBLISH), "--nologo", "-v", "q"],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            print(r.stdout[-2000:], r.stderr[-2000:])
            return None
        return self._find_exe()

    def launch(self) -> bool:
        exe = self._find_exe() or self._build_ui()
        if not exe:
            print(f"[{ASSISTANT_NAME}] Arayüz bulunamadı. .NET SDK kurulu olmalı: winget install Microsoft.DotNet.SDK.10")
            return False
        args = [str(exe), "--port", str(self._port), "--parent", str(os.getpid()), "--sfx", str(resource_path("SFX"))]
        self._proc = subprocess.Popen(args, cwd=str(exe.parent))
        threading.Thread(target=self._watch_ui, daemon=True, name="liz-ui-watch").start()
        return True

    def _watch_ui(self):
        if self._proc:
            self._proc.wait()
        self.shutdown()

    def shutdown(self):
        self._closed.set()

    def run_forever(self):
        if not self.launch():
            self._closed.wait(3)
            os._exit(1)
        try:
            while not self._closed.wait(0.5):
                pass
        except KeyboardInterrupt:
            pass
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass
        print(f"[{ASSISTANT_NAME}] Kapatılıyor.")
        sys.stdout.flush()
        os._exit(0)
