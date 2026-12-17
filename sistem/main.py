#!/usr/bin/env python3

import asyncio
import datetime
import threading
import traceback
import os
import subprocess
import sys
import time
import re
import math
from array import array
from pathlib import Path

from actions.platform_utils import (
    IS_WIN,
    acquire_single_instance,
    attach_parent_console,
    configure_console_output,
    focus_window,
)

configure_console_output()

import pyaudio
import psutil
from google import genai
from google.genai import types

from app_config import get_app_config_value
from liz_ui import LizUI, ASSISTANT_NAME, enable_file_log
from memory.memory_manager import load_memory, update_memory, delete_memory, format_memory_for_prompt
from actions.open_app import open_app, close_app, save_app_alias
from actions.vocabulary import save_custom_word, words_context
from actions.code_workspace import create_code_file, open_code_project, list_code_projects, install_python_package, run_code_file
from actions.sys_info  import sys_info
from actions.calendar import get_calendar_events, add_calendar_event, delete_calendar_event
from actions.reminders import get_reminders, add_reminder
from actions.browser   import browser_control
from actions.shell     import shell_run
from actions.whatsapp  import send_whatsapp_message, save_whatsapp_contact
from actions.media     import play_media, control_media
from actions.weather   import get_weather_summary
from actions.screen_vision import analyze_screen

from app_paths import resource_path

BASE_DIR        = Path(__file__).resolve().parent
PROMPT_PATH     = resource_path("core", "prompt.txt")


class WebcamStreamer:

    JPEG_QUALITY = 72
    MAX_DIM      = 640
    WARMUP       = 6
    MAX_READ_FAILURES = 30
    OPEN_ATTEMPTS = 3
    CAPTURE_INTERVAL = 0.05

    def __init__(self):
        self._latest: bytes | None = None
        self._lock   = threading.Lock()
        self._active = False
        self._thread: threading.Thread | None = None

    @property
    def is_active(self) -> bool:
        return self._active

    def get_latest_frame(self) -> bytes | None:
        with self._lock:
            return self._latest

    def start(self) -> str:
        with self._lock:
            if self._active:
                return "already_active"

        previous = self._thread
        if previous and previous.is_alive():
            previous.join(timeout=3.0)

        with self._lock:
            self._active = True
            self._latest = None
        t = threading.Thread(target=self._run, daemon=True)
        self._thread = t
        t.start()
        return "ok"

    def stop(self):
        with self._lock:
            self._active = False
            self._latest = None

    def _open_capture(self, cv2):
        backends = []
        if IS_WIN:
            backends.append(("DirectShow", lambda: cv2.VideoCapture(0, cv2.CAP_DSHOW)))
        backends.append(("varsayilan", lambda: cv2.VideoCapture(0)))

        for attempt in range(1, self.OPEN_ATTEMPTS + 1):
            for label, factory in backends:
                try:
                    cap = factory()
                except Exception:
                    continue
                if cap is not None and cap.isOpened():
                    return cap
                try:
                    if cap is not None:
                        cap.release()
                except Exception:
                    pass
            if attempt < self.OPEN_ATTEMPTS:
                time.sleep(0.6)
        return None

    def _run(self):
        try:
            import cv2
        except ImportError:
            print("[Webcam] opencv-python yüklü değil.")
            with self._lock:
                self._active = False
            return

        cap = self._open_capture(cv2)
        if cap is None:
            print("[Webcam] Kamera açılamadı.")
            with self._lock:
                self._active = False
            return

        for _ in range(self.WARMUP):
            cap.read()

        enc_params = [cv2.IMWRITE_JPEG_QUALITY, self.JPEG_QUALITY]
        read_failures = 0

        try:
            while True:
                with self._lock:
                    if not self._active:
                        break

                ret, frame = cap.read()
                if not ret or frame is None:
                    read_failures += 1
                    if read_failures >= self.MAX_READ_FAILURES:
                        print("[Webcam] Kameradan kare alinamiyor, akis durduruldu.")
                        break
                    time.sleep(0.05)
                    continue
                read_failures = 0

                h, w = frame.shape[:2]
                if max(h, w) > self.MAX_DIM:
                    s = self.MAX_DIM / max(h, w)
                    frame = cv2.resize(frame, (int(w * s), int(h * s)))

                frame = cv2.flip(frame, 1)
                ok, buf = cv2.imencode(".jpg", frame, enc_params)
                if ok:
                    with self._lock:
                        self._latest = buf.tobytes()

                time.sleep(self.CAPTURE_INTERVAL)
        finally:
            cap.release()
            with self._lock:
                self._active = False
                self._latest = None
            print("[Webcam] Kamera serbest bırakıldı.")


CONTROL_TOKEN_RE = re.compile(r"<ctrl\d+>", re.IGNORECASE)

DEFAULT_LIVE_MODEL = "models/gemini-2.5-flash-native-audio-latest"


_MODEL_OVERRIDE: str | None = None


def live_model() -> str:
    if _MODEL_OVERRIDE:
        return _MODEL_OVERRIDE
    name = str(get_app_config_value("live_model", "") or "").strip()
    if not name:
        return DEFAULT_LIVE_MODEL
    return name if name.startswith("models/") else f"models/{name}"

WEBCAM_SEND_INTERVAL = 0.5

FORMAT           = pyaudio.paInt16
CHANNELS         = 1
SEND_SAMPLE_RATE = 16000
RECV_SAMPLE_RATE = 24000
CHUNK_SIZE       = 1024
pya              = pyaudio.PyAudio()

from tool_defs import TOOL_DECLARATIONS


def _known_folder(folder_id, fallback: str) -> str:
    try:
        from win32com.shell import shell

        return shell.SHGetKnownFolderPath(folder_id, 0, None)
    except Exception:
        return str(Path.home() / fallback)


def _folders_context() -> str:
    try:
        from win32com.shell import shell

        ids = {
            "Masaüstü": (shell.FOLDERID_Desktop, "Desktop"),
            "Belgeler": (shell.FOLDERID_Documents, "Documents"),
            "İndirilenler": (shell.FOLDERID_Downloads, "Downloads"),
            "Resimler": (shell.FOLDERID_Pictures, "Pictures"),
            "Müzik": (shell.FOLDERID_Music, "Music"),
            "Videolar": (shell.FOLDERID_Videos, "Videos"),
        }
    except Exception:
        ids = {name: (None, fb) for name, fb in (
            ("Masaüstü", "Desktop"), ("Belgeler", "Documents"), ("İndirilenler", "Downloads"),
            ("Resimler", "Pictures"), ("Müzik", "Music"), ("Videolar", "Videos"))}
    lines = [f"- Ev klasörü: {Path.home()}"]
    for name, (fid, fb) in ids.items():
        lines.append(f"- {name}: {_known_folder(fid, fb) if fid else Path.home() / fb}")
    return "[KLASÖRLER]\n" + "\n".join(lines)


def _visible_windows() -> dict:
    try:
        import win32gui
    except ImportError:
        return {}
    found = {}

    def _cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd) or win32gui.GetWindow(hwnd, 4):
            return True
        title = win32gui.GetWindowText(hwnd)
        if title and title not in ("LİZ", "Program Manager"):
            found[hwnd] = title
        return True

    try:
        win32gui.EnumWindows(_cb, None)
    except Exception:
        pass
    return found


def get_api_key() -> str:
    return str(get_app_config_value("gemini_api_key", "") or "")


def load_system_prompt() -> str:
    from prompt_loader import load_system_prompt as _load

    return _load()


class MicConditioner:
    def __init__(self, fixed_gain: float | None = None, rate: int = 16000):
        self.fixed = fixed_gain
        self.alpha = math.exp(-2 * math.pi * 90 / rate)
        self.prev_x = 0.0
        self.prev_y = 0.0
        self.gain = 1.5
        self.noise = 200.0

    def process(self, data: bytes) -> bytes:
        samples = array("h")
        samples.frombytes(data[: len(data) - (len(data) % 2)])
        n = len(samples)
        if not n:
            return data
        a = self.alpha
        px, py = self.prev_x, self.prev_y
        filtered = [0.0] * n
        acc = 0.0
        for i in range(n):
            x = samples[i]
            y = a * (py + x - px)
            px, py = x, y
            filtered[i] = y
            acc += y * y
        self.prev_x, self.prev_y = px, py
        rms = math.sqrt(acc / n)
        if self.fixed is not None:
            target = self.fixed
        else:
            if rms < self.noise * 1.8:
                self.noise = self.noise * 0.95 + rms * 0.05
            speech = rms > max(260.0, self.noise * 2.2)
            target = min(6.0, max(1.0, 3200.0 / max(rms, 1.0))) if speech else min(self.gain, 2.0)
        self.gain += (target - self.gain) * (0.35 if target < self.gain else 0.08)
        g = self.gain
        out = array("h", bytes(n * 2))
        for i in range(n):
            v = filtered[i] * g
            if v > 24000.0:
                v = 24000.0 + (v - 24000.0) / (1.0 + (v - 24000.0) / 8000.0)
            elif v < -24000.0:
                v = -24000.0 + (v + 24000.0) / (1.0 - (v + 24000.0) / 8000.0)
            out[i] = int(max(-32767.0, min(32767.0, v)))
        return out.tobytes()


class LizCore:
    def __init__(self, ui: LizUI):
        self.ui             = ui
        self.session        = None
        self.audio_in_queue = None
        self.out_queue      = None
        self._loop          = None
        self._is_speaking   = False
        self._speaking_lock = threading.Lock()
        self._music_proc    = None
        self._webcam_streamer = WebcamStreamer()
        self._resume_handle: str | None = None

        self.ui.on_text_command  = self._on_text_command
        self.ui.on_pause_toggle  = self._on_pause_toggle
        self.ui.on_effects_state_change = self._on_effects_state_change
        self.ui.on_webcam_toggle = self._on_webcam_toggle_ui
        self._paused             = False

    def _on_pause_toggle(self, paused: bool):
        self._paused = paused
        if paused:
            self._stop_music()

    def _on_effects_state_change(self, enabled: bool):
        if not enabled:
            self._stop_music()

    def _on_webcam_toggle_ui(self, activate: bool):
        if activate:
            status = self._webcam_streamer.start()
            self.ui.set_webcam_active(status == "ok" or status == "already_active")
        else:
            self._webcam_streamer.stop()
            self.ui.set_webcam_active(False)

    def _focus_ui_section_for_tool(self, tool_name: str, args: dict):
        if tool_name == "sys_info":
            query = str(args.get("query", "")).strip().lower()
            if query in {"time", "saat", "zaman", "date", "tarih"}:
                self.ui.focus_panel("time", duration_ms=5200)
            else:
                self.ui.focus_panel("system", duration_ms=5200)
        elif tool_name == "get_weather":
            self.ui.focus_panel("weather", duration_ms=5600)

    def _on_text_command(self, text: str):
        if self._paused:
            return
        self.ui.write_log(f"Siz: {text}")
        if not self._loop or not self.session:
            self.ui.write_log("ERR: LİZ bağlantısı henüz hazır değil.")
            return
        asyncio.run_coroutine_threadsafe(
            self.session.send_realtime_input(text=text),
            self._loop
        )

    async def _interrupt_audio(self):
        try:
            if self.audio_in_queue:
                while not self.audio_in_queue.empty():
                    try:
                        self.audio_in_queue.get_nowait()
                    except Exception:
                        break
            if self.session:
                await self.session.send_realtime_input(audio_stream_end=True)
            self.set_speaking(False)
        except Exception:
            pass

    def _stop_music(self):
        proc = self._music_proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        self._music_proc = None

    def set_speaking(self, value: bool):
        with self._speaking_lock:
            if self._is_speaking == value:
                return
            self._is_speaking = value
        if value:
            self.ui.set_state("SPEAKING")
        else:
            self.ui.set_level("out", 0.0)
            self.ui.set_state("LISTENING")

    def speak_error(self, tool_name: str, error: str):
        short = str(error)[:120]
        self.ui.write_log(f"ERR: {tool_name} — {short}")
        self.ui.write_debug(f"{tool_name}: {short}", level="ERROR")
        self.ui.set_state("ERROR")

    @staticmethod
    def _window_hints(name: str, args: dict) -> list[str]:
        hints = []
        if name == "open_app":
            hints.append(str(args.get("app_name", "")))
        elif name in ("create_code_file", "open_code_project"):
            hints.append("Visual Studio Code")
        elif name in ("browser_control", "play_media"):
            hints += ["Edge", "Chrome", "Firefox", "Opera", "Brave", "YouTube", "Spotify"]
        elif name == "send_whatsapp_message":
            hints.append("WhatsApp")
        return [h for h in hints if h.strip()]

    def _raise_new_window(self, before: dict, hints: list[str]):
        try:
            import win32gui
        except ImportError:
            return

        def area(h):
            try:
                l, tp, r, b = win32gui.GetWindowRect(h)
                return max(0, r - l) * max(0, b - tp)
            except Exception:
                return 0

        def pick(first_seen):
            now = time.time()
            current = _visible_windows()
            stable = [h for h in current if h not in before and now - first_seen.setdefault(h, now) >= 0.8 and area(h) > 40000]
            if stable:
                return max(stable, key=area)
            for h, title in current.items():
                low = title.casefold()
                if any(k.casefold() in low for k in hints) and area(h) > 40000:
                    return h
            return None

        first_seen: dict = {}
        target = None
        raised = 0
        deadline = time.time() + 8.0
        while time.time() < deadline:
            time.sleep(0.3)
            if target is None or not win32gui.IsWindow(target) or not win32gui.IsWindowVisible(target):
                target = pick(first_seen)
                if target is None:
                    continue
            try:
                if win32gui.GetForegroundWindow() != target:
                    self.ui.bring_to_front(target)
                    raised += 1
                elif raised:
                    time.sleep(0.6)
                    if win32gui.GetForegroundWindow() == target:
                        return
            except Exception:
                return
            if raised >= 4:
                return

    FOREGROUND_TOOLS = {
        "open_app",
        "create_code_file",
        "open_code_project",
        "run_code_file",
        "browser_control",
        "play_media",
        "send_whatsapp_message",
    }

    @staticmethod
    def _result_looks_like_error(result) -> bool:
        text = str(result or "").strip().lower()
        if not text:
            return False
        error_markers = (
            "hata",
            "error",
            "alinamadi",
            "alınamadı",
            "bulunamadi",
            "bulunamadı",
            "acilamadi",
            "açılamadı",
            "tamamlanamadi",
            "tamamlanamadı",
            "kapatilamadi",
            "kapatılamadı",
            "yanit vermedi",
            "gecersiz",
            "geçersiz",
            "izin gerekiyor",
            "izin gerekli",
            "baglanti",
            "bağlantı",
            "gerekli.",
        )
        return any(marker in text for marker in error_markers)

    @staticmethod
    def _should_play_success_sfx(tool_name: str, args: dict, result) -> bool:
        action_tools = {
            "open_app",
            "close_app",
            "create_code_file",
            "add_calendar_event",
            "add_reminder",
            "delete_calendar_event",
            "remove_calendar_event",
        }
        if tool_name in action_tools:
            return True

        if tool_name == "send_whatsapp_message":
            text = str(result or "").lower()
            if bool(args.get("send_now", False)):
                return "gönderildi" in text or "gonderildi" in text
            return False

        return False

    @staticmethod
    def _clean_transcript_text(text: str) -> tuple[str, bool]:
        raw = str(text or "")
        had_noise = False
        if CONTROL_TOKEN_RE.search(raw):
            had_noise = True
            raw = CONTROL_TOKEN_RE.sub(" ", raw)
        cleaned = []
        for ch in raw:
            if ch in "\n\r\t" or ord(ch) >= 32:
                cleaned.append(ch)
            else:
                had_noise = True
        normalized = " ".join("".join(cleaned).split())
        return normalized.strip(), had_noise

    def _build_config(self) -> types.LiveConnectConfig:
        import datetime
        memory  = load_memory()
        mem_str = format_memory_for_prompt(memory)
        sys_p   = load_system_prompt()
        now     = datetime.datetime.now()
        time_ctx = f"[ŞU ANKİ ZAMAN]\n{now.strftime('%A, %d %B %Y — %H:%M')}\n\n"

        parts = [time_ctx, _folders_context() + "\n\n"]
        vocab = words_context()
        if vocab:
            parts.append(vocab + "\n\n")
        if mem_str:
            parts.append(mem_str + "\n\n")
        parts.append(sys_p)

        return types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            output_audio_transcription={},
            input_audio_transcription=types.AudioTranscriptionConfig(language_codes=["tr-TR"]),
            system_instruction="\n".join(parts),
            tools=[{"function_declarations": TOOL_DECLARATIONS}],
            session_resumption=types.SessionResumptionConfig(handle=self._resume_handle),
            context_window_compression=types.ContextWindowCompressionConfig(
                sliding_window=types.SlidingWindow(),
            ),
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=types.AutomaticActivityDetection(
                    prefix_padding_ms=300,
                    silence_duration_ms=800,
                )
            ),
            speech_config=types.SpeechConfig(
                language_code="tr-TR",
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=str(get_app_config_value("voice", "Charon") or "Charon")
                    )
                )
            ),
        )

    async def _execute_tool(self, fc) -> types.FunctionResponse:
        name = fc.name
        args = dict(fc.args or {})
        print(f"[LİZ] 🔧 {name} {args}")
        self.ui.set_state("THINKING")
        self.ui.tool_activity(name)
        windows_before = _visible_windows() if name in self.FOREGROUND_TOOLS else {}

        loop   = asyncio.get_event_loop()
        result = "Tamam."
        had_exception = False

        try:
            if name == "save_memory":
                cat = str(args.get("category", "") or "notes").strip() or "notes"
                key = str(args.get("key", "") or "").strip()
                val = str(args.get("value", "") or "").strip()
                if not key or not val:
                    result = (
                        "Hafizaya yazilamadi: key ve value dolu olmali. "
                        "Ornek: category='identity', key='name', value='Deniz'"
                    )
                else:
                    update_memory({cat: {key: {"value": val}}})
                    print(f"[Memory] 💾 {cat}/{key} = {val}")
                    result = f"Hafizaya kaydedildi: {cat}/{key} = {val}"

            elif name == "delete_memory":
                result = delete_memory(
                    args.get("category", ""),
                    args.get("key", ""),
                    args.get("match_text", ""),
                )

            elif name == "close_assistant":
                threading.Timer(4.0, self.ui.shutdown).start()
                result = "LİZ birkaç saniye içinde kapanacak."

            elif name == "show_interface":
                if str(args.get("mode", "full")).lower().startswith("k"):
                    self.ui.yield_focus()
                    result = "Arayuz kucuk moda alindi."
                else:
                    self.ui.expand_interface()
                    result = "Arayuz tam ekrana alindi."

            elif name == "create_code_file":
                r = await loop.run_in_executor(
                    None,
                    lambda: create_code_file(
                        args.get("filename", ""),
                        args.get("content", ""),
                        args.get("project", ""),
                    ),
                )
                result = r

            elif name == "open_code_project":
                r = await loop.run_in_executor(None, lambda: open_code_project(args.get("project", "")))
                result = r

            elif name == "install_python_package":
                self.ui.write_log(f"SYS: Kütüphane kuruluyor: {args.get('package', '')}")
                result = await loop.run_in_executor(None, lambda: install_python_package(args.get("package", "")))

            elif name == "run_code_file":
                result = await loop.run_in_executor(
                    None, lambda: run_code_file(args.get("filename", ""), args.get("project", "")))

            elif name == "list_code_projects":
                result = await loop.run_in_executor(None, list_code_projects)

            elif name == "save_custom_word":
                result = save_custom_word(args.get("correct", ""), args.get("misheard", ""))

            elif name == "save_app_alias":
                result = save_app_alias(args.get("spoken_name", ""), args.get("target", ""))

            elif name == "open_app":
                r = await loop.run_in_executor(
                    None, lambda: open_app(args.get("app_name", "")))
                result = r or f"{args.get('app_name')} açıldı."

            elif name == "close_app":
                result = await loop.run_in_executor(
                    None, lambda: close_app(args.get("app_name", ""), bool(args.get("force", False))))

            elif name == "sys_info":
                self._focus_ui_section_for_tool(name, args)
                r = await loop.run_in_executor(
                    None, lambda: sys_info(args.get("query", "all")))
                result = r or "Bilgi alındı."

            elif name == "get_weather":
                self._focus_ui_section_for_tool(name, args)
                r = await loop.run_in_executor(
                    None, lambda: get_weather_summary(args.get("location") or None))
                result = r or "Hava durumu bilgisi alindi."

            elif name == "get_calendar_events":
                r = await loop.run_in_executor(
                    None,
                    lambda: get_calendar_events(
                        args.get("query", "today"),
                        int(args.get("limit", 6) or 6),
                    ),
                )
                result = r or "Takvim bilgisi alindi."

            elif name == "add_calendar_event":
                r = await loop.run_in_executor(
                    None,
                    lambda: add_calendar_event(
                        args.get("title", ""),
                        args.get("start_iso", ""),
                        args.get("end_iso", ""),
                        args.get("notes", ""),
                        args.get("location", ""),
                        args.get("calendar_name", ""),
                        bool(args.get("all_day", False)),
                    ),
                )
                result = r or "Takvim etkinligi eklendi."

            elif name == "delete_calendar_event":
                r = await loop.run_in_executor(
                    None,
                    lambda: delete_calendar_event(
                        args.get("title", ""),
                        args.get("start_iso", ""),
                        args.get("calendar_name", ""),
                        bool(args.get("delete_all_matches", False)),
                    ),
                )
                result = r or "Takvim etkinligi silindi."

            elif name == "get_reminders":
                r = await loop.run_in_executor(
                    None,
                    lambda: get_reminders(
                        args.get("query", "upcoming"),
                        int(args.get("limit", 8) or 8),
                        args.get("list_name", ""),
                    ),
                )
                result = r or "Animsatici bilgisi alindi."

            elif name == "add_reminder":
                r = await loop.run_in_executor(
                    None,
                    lambda: add_reminder(
                        args.get("title", ""),
                        args.get("due_iso", ""),
                        args.get("notes", ""),
                        args.get("list_name", ""),
                        args.get("priority", ""),
                        bool(args.get("all_day", False)),
                    ),
                )
                result = r or "Animsatici eklendi."

            elif name == "browser_control":
                r = await loop.run_in_executor(
                    None, lambda: browser_control(
                        args.get("action"),
                        args.get("url"),
                        args.get("query")
                    ))
                result = r or "Tamam."

            elif name == "shell_run":
                r = await loop.run_in_executor(
                    None, lambda: shell_run(args.get("command", "")))
                result = r or "Komut çalıştırıldı."

            elif name == "toggle_webcam":
                action = str(args.get("action", "start")).strip().lower()
                if action == "start":
                    status = self._webcam_streamer.start()
                    if status == "ok":
                        self.ui.set_webcam_active(True)
                        result = (
                            "Webcam akışı başlatıldı. "
                            "Artık kameranı görüyorum — dilediğin zaman soru sorabilirsin."
                        )
                    elif status == "already_active":
                        result = "Webcam zaten açık, görüntü alıyorum."
                    else:
                        result = "Webcam başlatılamadı: opencv-python yüklü değil."
                else:
                    self._webcam_streamer.stop()
                    self.ui.set_webcam_active(False)
                    result = "Webcam akışı durduruldu."

            elif name == "play_media":
                r = await loop.run_in_executor(
                    None,
                    lambda: play_media(
                        args.get("query", ""),
                        args.get("provider", "auto"),
                        bool(args.get("autoplay", True)),
                    ),
                )
                result = r or "Medya oynatma başlatıldı."

            elif name == "control_media":
                r = await loop.run_in_executor(
                    None, lambda: control_media(args.get("action", "pause")))
                result = r or "Medya komutu gonderildi."

            elif name == "analyze_screen":
                r = await loop.run_in_executor(
                    None,
                    lambda: analyze_screen(
                        args.get("query", "Ekranda ne var?"),
                        args.get("target", "active_window"),
                    ),
                )
                result = r or "Ekran analizi tamamlandi."

            elif name == "send_whatsapp_message":
                r = await loop.run_in_executor(
                    None,
                    lambda: send_whatsapp_message(
                        args.get("message", ""),
                        args.get("phone_number", ""),
                        args.get("recipient_name", ""),
                        bool(args.get("send_now", False)),
                        args.get("app_target", "auto"),
                    ),
                )
                result = r or "WhatsApp işlemi tamamlandı."

            elif name == "save_whatsapp_contact":
                r = await loop.run_in_executor(
                    None,
                    lambda: save_whatsapp_contact(
                        args.get("display_name", ""),
                        args.get("phone_number", ""),
                        args.get("aliases", ""),
                    ),
                )
                result = r or "WhatsApp kişisi kaydedildi."

            else:
                result = f"Bilinmeyen araç: {name}"

        except Exception as e:
            result = f"Hata: {e}"
            had_exception = True
            traceback.print_exc()
            self.speak_error(name, e)

        tool_failed = self._result_looks_like_error(result)
        if not tool_failed and name in self.FOREGROUND_TOOLS:
            threading.Thread(
                target=self._raise_new_window,
                args=(windows_before, self._window_hints(name, args)),
                daemon=True,
            ).start()
        if tool_failed:
            if not had_exception:
                self.ui.set_state("ERROR")
        elif self._should_play_success_sfx(name, args, result):
            self.ui.play_success_sfx()

        if not tool_failed and not self.ui.muted:
            self.ui.set_state("LISTENING")

        print(f"[LİZ] 📤 {name} → {str(result)[:80]}")
        return types.FunctionResponse(
            id=fc.id, name=name,
            response={"result": result}
        )

    async def _send_realtime(self):
        while True:
            msg = await self.out_queue.get()
            await self.session.send_realtime_input(
                audio=types.Blob(data=msg["data"], mime_type="audio/pcm;rate=16000"))

    async def _stream_webcam_frames(self):
        _last_sent: bytes | None = None
        while True:
            if not self._webcam_streamer.is_active:
                await asyncio.sleep(0.2)
                continue

            jpeg = self._webcam_streamer.get_latest_frame()
            if jpeg is None or jpeg is _last_sent:
                await asyncio.sleep(0.2)
                continue

            _last_sent = jpeg
            try:
                await self.session.send_realtime_input(
                    video=types.Blob(data=jpeg, mime_type="image/jpeg")
                )
            except Exception as e:
                print(f"[Webcam] Frame gönderilemedi: {e}")

            await asyncio.sleep(WEBCAM_SEND_INTERVAL)

    async def _update_ui_webcam_preview(self):
        frame_interval = 1.0 / 24.0
        while True:
            if self._webcam_streamer.is_active:
                jpeg = self._webcam_streamer.get_latest_frame()
                if jpeg:
                    self.ui.update_webcam_preview(jpeg)
            await asyncio.sleep(frame_interval)

    async def _listen_audio(self):
        raw_gain = get_app_config_value("mic_gain", "auto")
        try:
            fixed = None if str(raw_gain).strip().lower() in ("", "auto", "otomatik") else max(0.5, min(6.0, float(raw_gain)))
        except (TypeError, ValueError):
            fixed = None
        conditioner = MicConditioner(fixed)
        print(f"[LİZ] 🎤 Mikrofon başladı (kazanç: {'otomatik' if fixed is None else 'x' + str(fixed)})")
        stream = await asyncio.to_thread(
            pya.open,
            format=FORMAT, channels=CHANNELS,
            rate=SEND_SAMPLE_RATE, input=True,
            frames_per_buffer=CHUNK_SIZE,
        )
        try:
            while True:
                data = await asyncio.to_thread(
                    stream.read, CHUNK_SIZE, exception_on_overflow=False)
                data = conditioner.process(data)
                self.ui.feed_audio("mic", data)
                with self._speaking_lock:
                    liz_speaking = self._is_speaking
                if not liz_speaking and not self.ui.muted and not self._paused:
                    await self.out_queue.put({"data": data, "mime_type": "audio/pcm"})
        except Exception as e:
            print(f"[LİZ] ❌ Mikrofon: {e}")
            raise
        finally:
            stream.close()

    async def _receive_audio(self):
        print("[LİZ] 👂 Alım başladı")
        out_buf, in_buf = [], []
        output_noise = False
        output_noise_samples = []
        try:
            while True:
                async for response in self.session.receive():
                    update = getattr(response, "session_resumption_update", None)
                    if update and update.resumable and update.new_handle:
                        self._resume_handle = update.new_handle
                    if getattr(response, "go_away", None):
                        print(f"[LİZ] Sunucu oturumu yeniliyor, kaldığı yerden devam edilecek ({response.go_away.time_left}).")
                    if response.data:
                        self.audio_in_queue.put_nowait(response.data)

                    if response.server_content:
                        sc = response.server_content

                        if sc.output_transcription and sc.output_transcription.text:
                            raw_txt = sc.output_transcription.text
                            if raw_txt.strip():
                                had_noise = bool(CONTROL_TOKEN_RE.search(raw_txt))
                                if had_noise:
                                    output_noise = True
                                    if len(output_noise_samples) < 4:
                                        output_noise_samples.append(raw_txt)
                                piece = CONTROL_TOKEN_RE.sub(" ", raw_txt)
                                if piece.strip():
                                    out_buf.append(piece)
                                    self.ui.live_caption("liz", self._clean_transcript_text("".join(out_buf))[0])

                        if sc.input_transcription and sc.input_transcription.text:
                            txt = sc.input_transcription.text
                            if txt.strip():
                                in_buf.append(txt)
                                self.ui.mark_user_activity(True)
                                self.ui.live_caption("user", self._clean_transcript_text("".join(in_buf))[0])

                        if sc.turn_complete:
                            self.set_speaking(False)

                            full_in = self._clean_transcript_text("".join(in_buf))[0]
                            if full_in:
                                self.ui.write_log(f"Siz: {full_in}")
                            in_buf = []

                            full_out = self._clean_transcript_text("".join(out_buf))[0]
                            if full_out:
                                self.ui.write_log(f"LİZ: {full_out}")
                                if output_noise_samples:
                                    self.ui.write_debug(
                                        "Kısmen filtrelenen ses transcripti: " + " | ".join(output_noise_samples),
                                        level="WARN",
                                    )
                            elif output_noise:
                                self.ui.write_log("ERR: LİZ sesli yanıtını çözümlerken bir hata oluştu.")
                                if output_noise_samples:
                                    self.ui.write_debug(
                                        "Filtrelenen ham transcript: " + " | ".join(output_noise_samples),
                                        level="WARN",
                                    )
                                self.ui.set_state("ERROR")
                            out_buf = []
                            output_noise = False
                            output_noise_samples = []

                    if response.tool_call:
                        fn_responses = []
                        for fc in response.tool_call.function_calls:
                            print(f"[LİZ] 📞 {fc.name}")
                            fr = await self._execute_tool(fc)
                            fn_responses.append(fr)
                        await self.session.send_tool_response(
                            function_responses=fn_responses)

        except Exception as e:
            print(f"[LİZ] ❌ Alım: {e}")
            traceback.print_exc()
            raise

    async def _play_audio(self):
        print("[LİZ] 🔊 Ses çalma başladı")
        stream = await asyncio.to_thread(
            pya.open,
            format=FORMAT, channels=CHANNELS,
            rate=RECV_SAMPLE_RATE, output=True,
        )
        try:
            while True:
                chunk = await self.audio_in_queue.get()
                self.set_speaking(True)
                self.ui.feed_audio("out", chunk)
                await asyncio.to_thread(stream.write, chunk)
                if self.audio_in_queue.empty():
                    await asyncio.sleep(0.25)
                    if self.audio_in_queue.empty():
                        self.set_speaking(False)
        except Exception as e:
            print(f"[LİZ] ❌ Ses: {e}")
            raise
        finally:
            self.set_speaking(False)
            stream.close()

    async def run(self):
        connect_attempts = 0
        while True:
            if self._paused:
                await asyncio.sleep(1)
                continue

            try:
                client = genai.Client(
                    api_key=get_api_key(),
                    http_options={"api_version": "v1alpha"}
                )
                print(f"[LİZ] 🔌 Bağlanıyor... ({live_model()})")
                self.ui.set_state("THINKING")
                config = self._build_config()

                async with (
                    client.aio.live.connect(model=live_model(), config=config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    self.session        = session
                    self._loop          = asyncio.get_event_loop()
                    self.audio_in_queue = asyncio.Queue()
                    self.out_queue      = asyncio.Queue(maxsize=10)

                    print("[LİZ] ✅ Bağlandı.")
                    connect_attempts = 0
                    self.ui.set_state("LISTENING")
                    self.ui.write_log("SYS: LİZ hazır. Dinliyorum...")

                    tg.create_task(self._send_realtime())
                    tg.create_task(self._listen_audio())
                    tg.create_task(self._receive_audio())
                    tg.create_task(self._play_audio())
                    tg.create_task(self._stream_webcam_frames())
                    tg.create_task(self._update_ui_webcam_preview())

            except Exception as e:
                print(f"[LİZ] ⚠️ {e}")
                traceback.print_exc()
                self.set_speaking(False)
                if self._webcam_streamer.is_active:
                    self._webcam_streamer.stop()
                    self.ui.set_webcam_active(False)

                connect_attempts += 1
                global _MODEL_OVERRIDE
                if "quota" in str(e).lower() and live_model() != DEFAULT_LIVE_MODEL:
                    print(f"[LİZ] {live_model()} kotası doldu, {DEFAULT_LIVE_MODEL} modeline geçiliyor.")
                    self.ui.write_log("WARN: Yeni ses modelinin kotası doldu, yedek modele geçildi.")
                    _MODEL_OVERRIDE = DEFAULT_LIVE_MODEL
                    self._resume_handle = None
                    connect_attempts = 0
                    await asyncio.sleep(1)
                    continue
                if connect_attempts >= 2 and self._resume_handle:
                    print("[LİZ] Önceki oturum devam ettirilemedi, yeni oturum açılıyor.")
                    self._resume_handle = None
                if connect_attempts <= 3:
                    self.ui.set_state("INITIALISING")
                    print(f"[LİZ] 🔄 Bağlanmayı tekrar deniyor ({connect_attempts}/3)...")
                    await asyncio.sleep(2)
                else:
                    self.ui.write_log(
                        f"ERR: LİZ baglanamiyor — API anahtarini ve internet "
                        f"baglantisini kontrol et. ({e})"
                    )
                    self.ui.set_state("ERROR")
                    print("[LİZ] 🔄 5 saniyede yeniden bağlanıyor...")
                    await asyncio.sleep(5)


def run_selftest() -> int:
    import app_paths

    lines: list[str] = []

    def out(text=""):
        lines.append(str(text))
        print(text)

    out("LİZ — kurulum tanisi\n")
    out(app_paths.describe())

    ok = bad = 0

    def check(label, fn):
        nonlocal ok, bad
        try:
            detail = fn()
            out(f"  [OK]   {label}" + (f" — {detail}" if detail else ""))
            ok += 1
        except Exception as exc:
            out(f"  [HATA] {label} — {type(exc).__name__}: {exc}")
            bad += 1

    out("\nKritik moduller:")
    for mod in ("win32com.client", "pythoncom", "win32gui", "cv2",
                "pyaudio", "mss", "psutil", "PIL.Image", "google.genai"):
        check(mod, lambda m=mod: __import__(m) and "")

    out("\nGomulu kaynaklar:")
    for rel in (("core", "prompt.txt"), ("Fonts", "Grift-Regular.ttf"), ("SFX", "HUD.mp3")):
        check("/".join(rel), lambda r=rel: "bulundu" if app_paths.resource_path(*r).exists()
              else (_ for _ in ()).throw(FileNotFoundError(app_paths.resource_path(*r))))

    out("\nYazma izni:")

    def _write_probe():
        p = app_paths.data_path("config", ".probe")
        p.write_text("ok", encoding="utf-8")
        p.unlink()
        return str(p.parent)

    check("veri klasorune yazilabiliyor", _write_probe)

    out("\nAyarlar:")
    check("API anahtari girilmis mi",
          lambda: "evet" if get_app_config_value("gemini_api_key", "") else "HAYIR (uygulamadan gir)")

    out("\nAraclar:")
    check("sys_info", lambda: sys_info("battery"))
    check("takvim", lambda: get_calendar_events("today"))
    check("PowerShell", lambda: shell_run("Write-Output tamam"))
    check("COM (kisayol/Outlook icin)", lambda: _com_probe())

    out(f"\nSONUC: {ok} basarili, {bad} hatali")

    try:
        log = app_paths.data_path("liz_tani.log")
        log.write_text("\n".join(lines), encoding="utf-8")
        print(f"\nRapor kaydedildi: {log}")
    except Exception:
        pass

    return 1 if bad else 0


def _com_probe() -> str:
    from actions.platform_utils import com_context

    with com_context():
        import win32com.client

        shell = win32com.client.Dispatch("WScript.Shell")
        return "WScript.Shell olusturuldu"


def _dispatch_web_modes():
    argv = sys.argv[1:]

    if "--web" in argv:
        attach_parent_console()
        from liz_web.launcher import run_orchestrator

        raise SystemExit(run_orchestrator())

    if "--web-server" in argv:
        sys.argv = [sys.argv[0]] + [a for a in argv if a != "--web-server"]
        from liz_web.server import main as server_main

        raise SystemExit(server_main() or 0)

    if "--web-agent" in argv:
        sys.argv = [sys.argv[0]] + [a for a in argv if a != "--web-agent"]
        from liz_web.agent import main as agent_main

        try:
            asyncio.run(agent_main())
        except KeyboardInterrupt:
            pass
        raise SystemExit(0)


def main():
    enable_file_log()
    if "--selftest" in sys.argv:
        raise SystemExit(run_selftest())

    _dispatch_web_modes()

    if os.environ.get("TERM_PROGRAM") == "vscode":
        print("[LİZ] VS Code icinden baslatildi.")

    if not acquire_single_instance():
        print("[LİZ] Zaten calisiyor — mevcut pencere one getiriliyor.")
        focus_window(ASSISTANT_NAME)
        return

    ui = LizUI()

    def runner():
        ui.wait_for_api_key()
        core = LizCore(ui)
        try:
            asyncio.run(core.run())
        except KeyboardInterrupt:
            print("\n🔴 Kapatılıyor...")

    threading.Thread(target=runner, daemon=True).start()
    ui.run_forever()


if __name__ == "__main__":
    main()
