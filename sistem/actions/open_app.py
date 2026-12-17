from __future__ import annotations

import difflib
import json
import os
import re
import subprocess

from actions.platform_utils import IS_WIN, quiet_popen_kwargs, run_powershell


APP_ALIASES_MAC = {
    "safari":      "Safari",
    "chrome":      "Google Chrome",
    "firefox":     "Firefox",
    "terminal":    "Terminal",
    "iterm":       "iTerm",
    "iterm2":      "iTerm",
    "finder":      "Finder",
    "spotify":     "Spotify",
    "vscode":      "Visual Studio Code",
    "vs code":     "Visual Studio Code",
    "code":        "Visual Studio Code",
    "xcode":       "Xcode",
    "notion":      "Notion",
    "slack":       "Slack",
    "discord":     "Discord",
    "whatsapp":    "WhatsApp",
    "telegram":    "Telegram",
    "zoom":        "zoom.us",
    "mail":        "Mail",
    "calendar":    "Calendar",
    "takvim":      "Calendar",
    "notes":       "Notes",
    "notlar":      "Notes",
    "music":       "Music",
    "müzik":       "Music",
    "photos":      "Photos",
    "fotoğraflar": "Photos",
    "maps":        "Maps",
    "haritalar":   "Maps",
    "calculator":  "Calculator",
    "hesap makinesi": "Calculator",
    "system preferences": "System Preferences",
    "system settings": "System Settings",
    "ayarlar":     "System Settings",
    "activity monitor": "Activity Monitor",
    "aktivite monitörü": "Activity Monitor",
    "preview":     "Preview",
    "önizleme":    "Preview",
    "textedit":    "TextEdit",
    "numbers":     "Numbers",
    "pages":       "Pages",
    "keynote":     "Keynote",
    "figma":       "Figma",
    "postman":     "Postman",
    "docker":      "Docker",
    "sequel pro":  "Sequel Pro",
    "tableplus":   "TablePlus",
}

APP_ALIASES_WIN = {
    "safari":            "Microsoft Edge",
    "edge":              "Microsoft Edge",
    "chrome":            "Google Chrome",
    "krom":              "Google Chrome",
    "google":            "Google Chrome",
    "fotoşop":           "Photoshop",
    "fotosop":           "Photoshop",
    "photoshop":         "Photoshop",
    "firefox":           "Firefox",
    "opera":             "Opera",
    "brave":             "Brave",
    "terminal":          "Windows Terminal",
    "komut istemi":      "Command Prompt",
    "powershell":        "Windows PowerShell",
    "finder":            "File Explorer",
    "explorer":          "File Explorer",
    "dosya gezgini":     "File Explorer",
    "spotify":           "Spotify",
    "vscode":            "Visual Studio Code",
    "vs code":           "Visual Studio Code",
    "code":              "Visual Studio Code",
    "visual studio":     "Visual Studio",
    "notion":            "Notion",
    "slack":             "Slack",
    "discord":           "Discord",
    "whatsapp":          "WhatsApp",
    "telegram":          "Telegram",
    "zoom":              "Zoom",
    "teams":             "Microsoft Teams",
    "mail":              "Mail",
    "posta":             "Mail",
    "outlook":           "Outlook",
    "calendar":          "Calendar",
    "takvim":            "Calendar",
    "notes":             "Notepad",
    "notlar":            "Notepad",
    "notepad":           "Notepad",
    "not defteri":       "Notepad",
    "sticky notes":      "Sticky Notes",
    "music":             "Media Player",
    "müzik":             "Media Player",
    "photos":            "Photos",
    "fotoğraflar":       "Photos",
    "maps":              "Maps",
    "haritalar":         "Maps",
    "calculator":        "Calculator",
    "hesap makinesi":    "Calculator",
    "settings":          "Settings",
    "ayarlar":           "Settings",
    "system settings":   "Settings",
    "system preferences": "Settings",
    "denetim masası":    "Control Panel",
    "control panel":     "Control Panel",
    "activity monitor":  "Task Manager",
    "aktivite monitörü": "Task Manager",
    "görev yöneticisi":  "Task Manager",
    "task manager":      "Task Manager",
    "preview":           "Photos",
    "önizleme":          "Photos",
    "textedit":          "Notepad",
    "paint":             "Paint",
    "word":              "Word",
    "excel":             "Excel",
    "powerpoint":        "PowerPoint",
    "figma":             "Figma",
    "postman":           "Postman",
    "docker":            "Docker Desktop",
    "steam":             "Steam",
}

DIRECT_TARGETS_WIN = {
    "File Explorer":     "explorer.exe",
    "Notepad":           "notepad.exe",
    "Calculator":        "calc.exe",
    "Paint":             "mspaint.exe",
    "Task Manager":      "taskmgr.exe",
    "Settings":          "ms-settings:",
    "Control Panel":     "control.exe",
    "Command Prompt":    "cmd.exe",
    "Windows PowerShell": "powershell.exe",
    "Maps":              "bingmaps:",
    "Calendar":          "outlookcal:",
    "Mail":              "outlookmail:",
}

_start_apps_cache: list[dict] | None = None


def open_app(app_name: str) -> str:
    if not app_name:
        return "Uygulama adi belirtilmedi."

    if IS_WIN:
        return _open_app_win(app_name)
    return _open_app_mac(app_name)


def _open_app_mac(app_name: str) -> str:
    normalized = app_name.lower().strip()
    resolved = APP_ALIASES_MAC.get(normalized, app_name)

    try:
        result = subprocess.run(
            ["open", "-a", resolved],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return f"{resolved} acildi."
        result2 = subprocess.run(
            ["open", resolved],
            capture_output=True, text=True, timeout=10
        )
        if result2.returncode == 0:
            return f"{app_name} acildi."
        return f"'{app_name}' bulunamadi veya acilamadi."
    except subprocess.TimeoutExpired:
        return f"'{app_name}' acilirken zaman asimi."
    except Exception as e:
        return f"Hata: {e}"


_TR_FOLD = str.maketrans({
    "ı": "i", "İ": "i", "I": "i",
    "ş": "s", "Ş": "s",
    "ğ": "g", "Ğ": "g",
    "ü": "u", "Ü": "u",
    "ö": "o", "Ö": "o",
    "ç": "c", "Ç": "c",
    "â": "a", "î": "i", "û": "u",
})


def _normalize(text: str) -> str:
    lowered = (text or "").strip().casefold().translate(_TR_FOLD)
    return re.sub(r"\s+", " ", lowered).strip()


def _similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio()


_ALIAS_LOOKUP = {_normalize(k): v for k, v in APP_ALIASES_WIN.items()}


def _fuzzy_ratio(needle: str, candidate: str) -> float:
    ratio = _similarity(needle, candidate)
    for word in candidate.split():
        if abs(len(word) - len(needle)) > 2:
            continue
        word_ratio = _similarity(needle, word)
        if word_ratio >= 0.84 and word[:1] == needle[:1]:
            ratio = max(ratio, word_ratio)
    return ratio


def _user_aliases_path():
    from app_paths import data_path

    return data_path("memory", "app_aliases.json")


def load_user_aliases() -> dict[str, str]:
    try:
        path = _user_aliases_path()
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {_normalize(k): str(v) for k, v in data.items() if str(v).strip()}
    except Exception:
        pass
    return {}


def save_app_alias(spoken_name: str, target: str) -> str:
    spoken = (spoken_name or "").strip()
    target = (target or "").strip()
    if not spoken or not target:
        return "Takma ad kaydedilemedi: hem soylenen ad hem hedef uygulama gerekli."
    path = _user_aliases_path()
    data: dict = {}
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8")) or {}
    except Exception:
        data = {}
    data[spoken] = target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"Kaydedildi: '{spoken}' denince '{target}' acilacak."


def _shortcut_dirs() -> list:
    from pathlib import Path

    home = Path.home()
    dirs = []
    try:
        from win32com.shell import shell

        dirs.append(Path(shell.SHGetKnownFolderPath(shell.FOLDERID_Desktop, 0, None)))
    except Exception:
        pass
    dirs += [
        home / "Desktop",
        Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
        Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    ]
    seen, out = set(), []
    for d in dirs:
        key = str(d).lower()
        if key not in seen and d.is_dir():
            seen.add(key)
            out.append(d)
    return out


def _find_shortcut(target_name: str) -> tuple[str, str]:
    needle = _normalize(target_name)
    if not needle:
        return "", ""
    best_score, best = 0.0, None
    for folder in _shortcut_dirs():
        try:
            files = [f for f in folder.rglob("*") if f.suffix.lower() in (".lnk", ".url")]
        except Exception:
            continue
        for f in files[:2000]:
            candidate = _normalize(f.stem)
            if not candidate or "uninstall" in candidate or "kaldir" in candidate:
                continue
            if candidate == needle:
                score = 300.0
            elif candidate.startswith(needle):
                score = 220.0
            elif needle in candidate:
                score = 160.0
            else:
                ratio = _fuzzy_ratio(needle, candidate)
                if ratio < 0.8:
                    continue
                score = 60.0 + ratio * 50.0
            score -= min(40.0, len(candidate) / 4.0)
            if score > best_score:
                best_score, best = score, f
    if best is None:
        return "", ""
    return str(best), best.stem


def _find_app_path(target_name: str) -> str:
    try:
        import winreg
    except ImportError:
        return ""
    needle = _normalize(target_name).replace(" ", "")
    if not needle:
        return ""
    sub = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, sub) as root:
                i = 0
                while True:
                    try:
                        name = winreg.EnumKey(root, i)
                    except OSError:
                        break
                    i += 1
                    stem = _normalize(name.rsplit(".", 1)[0]).replace(" ", "")
                    if stem == needle or (len(needle) >= 4 and stem.startswith(needle)):
                        try:
                            with winreg.OpenKey(root, name) as k:
                                value, _ = winreg.QueryValueEx(k, "")
                                value = str(value).strip().strip('"')
                                if value and os.path.exists(value):
                                    return value
                        except OSError:
                            continue
        except OSError:
            continue
    return ""


def _resolve_alias(app_name: str) -> str:
    needle = _normalize(app_name)
    if not needle:
        return app_name.strip()

    exact = _ALIAS_LOOKUP.get(needle)
    if exact:
        return exact

    best, best_score = None, 0.0
    for alias, target in _ALIAS_LOOKUP.items():
        score = _similarity(needle, alias)
        if alias.startswith(needle) and len(needle) >= 4:
            score = max(score, 0.9)
        if score > best_score:
            best_score, best = score, target
    if best and best_score >= 0.78:
        return best
    return app_name.strip()


def _open_app_win(app_name: str) -> str:
    raw = (app_name or "").strip()
    user_target = load_user_aliases().get(_normalize(raw))
    if user_target:
        raw = user_target
    needle = _normalize(raw)

    resolved = _ALIAS_LOOKUP.get(needle)

    if resolved is None:
        app_id, matched_name = _find_start_app(raw, allow_fuzzy=False)
        if app_id and _start_target(f"shell:AppsFolder\\{app_id}", via_explorer=True):
            return f"{matched_name} acildi."
        resolved = _resolve_alias(raw)

    direct = DIRECT_TARGETS_WIN.get(resolved)
    if direct and _start_target(direct):
        return f"{resolved} acildi."

    for candidate_name in (resolved, raw):
        if not candidate_name:
            continue
        app_id, matched_name = _find_start_app(candidate_name)
        if app_id and _start_target(f"shell:AppsFolder\\{app_id}", via_explorer=True):
            return f"{matched_name} acildi."

    for candidate_name in (raw, resolved):
        path, matched_name = _find_shortcut(candidate_name)
        if path and _start_target(path):
            return f"{matched_name} acildi."

    for candidate_name in (raw, resolved):
        exe = _find_app_path(candidate_name)
        if exe and _start_target(exe):
            return f"{os.path.splitext(os.path.basename(exe))[0]} acildi."

    candidate = resolved if resolved.lower().endswith(".exe") else f"{resolved}.exe"
    if _start_target(candidate.replace(" ", "")):
        return f"{resolved} acildi."

    return (
        f"'{app_name}' bu bilgisayarda bulunamadi. Kurulu degil olabilir ya da farkli bir adla kayitli. "
        "Kullanici bu uygulamanin gercek adini soylerse save_app_alias ile kaydet."
    )


def _target_exists(target: str) -> bool:
    import shutil

    if re.match(r"^[a-zA-Z][\w.+-]+:(?![\\/])", target):
        return True
    if os.path.exists(target):
        return True
    return shutil.which(target) is not None


def _start_target(target: str, via_explorer: bool = False) -> bool:
    try:
        if via_explorer:
            result = subprocess.run(
                ["explorer.exe", target],
                capture_output=True, text=True, timeout=10,
                **quiet_popen_kwargs(),
            )
            return result.returncode in (0, 1)
        if not _target_exists(target):
            return False
        subprocess.Popen(["cmd", "/c", "start", "", target], **quiet_popen_kwargs())
        return True
    except Exception:
        return False


def _load_start_apps(refresh: bool = False) -> list[dict]:
    global _start_apps_cache
    if _start_apps_cache is not None and not refresh:
        return _start_apps_cache

    ok, output = run_powershell(
        "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress",
        timeout=25,
    )
    apps: list[dict] = []
    if ok and output:
        try:
            data = json.loads(output)
            if isinstance(data, dict):
                data = [data]
            for item in data:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("Name", "")).strip()
                app_id = str(item.get("AppID", "")).strip()
                if name and app_id:
                    apps.append({"name": name, "app_id": app_id})
        except (json.JSONDecodeError, TypeError):
            pass

    _start_apps_cache = apps
    return apps


def _find_start_app(target_name: str, allow_fuzzy: bool = True) -> tuple[str, str]:
    needle = _normalize(target_name)
    if not needle:
        return "", ""

    best_score = 0.0
    best: dict | None = None
    for app in _load_start_apps():
        candidate = _normalize(app["name"])
        if not candidate:
            continue

        if candidate == needle:
            score = 300.0
        elif candidate.startswith(needle):
            score = 220.0
        elif needle in candidate:
            score = 160.0
        elif all(part in candidate for part in needle.split()):
            score = 120.0
        elif not allow_fuzzy:
            continue
        else:
            ratio = _fuzzy_ratio(needle, candidate)
            if ratio < 0.8:
                continue
            score = 60.0 + ratio * 50.0

        score -= min(40.0, len(candidate) / 4.0)
        if score > best_score:
            best_score = score
            best = app

    if best:
        return best["app_id"], best["name"]
    return "", ""


_PROTECTED_PROCS = {
    "system", "registry", "idle", "smss.exe", "csrss.exe", "wininit.exe",
    "winlogon.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe",
    "sihost.exe", "fontdrvhost.exe", "ctfmon.exe", "conhost.exe",
    "runtimebroker.exe", "searchhost.exe", "searchapp.exe",
    "startmenuexperiencehost.exe", "shellexperiencehost.exe",
    "textinputhost.exe", "lockapp.exe", "taskhostw.exe", "audiodg.exe",
    "securityhealthsystray.exe", "msmpeng.exe",
}
_WINDOW_ONLY_PROCS = {"explorer.exe", "applicationframehost.exe"}

_WM_CLOSE = 0x0010


def _match_norm(text: str) -> str:
    folded = (text or "").casefold().translate(_TR_FOLD)
    return re.sub(r"[^a-z0-9]+", " ", folded).strip()


def _match_score(needle: str, candidate: str) -> float:
    if not needle or not candidate:
        return 0.0
    if candidate == needle:
        return 300.0
    compact_n, compact_c = needle.replace(" ", ""), candidate.replace(" ", "")
    if compact_c == compact_n:
        return 280.0
    if candidate.startswith(needle):
        return 220.0
    if len(needle) >= 3 and needle in candidate:
        return 160.0
    if len(compact_n) >= 4 and compact_n in compact_c:
        return 150.0
    words = needle.split()
    if len(words) > 1 and all(w in candidate.split() for w in words):
        return 120.0
    ratio = _fuzzy_ratio(needle, candidate)
    if ratio >= 0.82:
        return 60.0 + ratio * 50.0
    return 0.0


def _file_description(exe_path: str) -> str:
    if not exe_path:
        return ""
    try:
        import win32api

        langs = win32api.GetFileVersionInfo(exe_path, "\\VarFileInfo\\Translation")
        parts = []
        for lang, codepage in langs[:1]:
            for key in ("FileDescription", "ProductName"):
                try:
                    value = win32api.GetFileVersionInfo(
                        exe_path, f"\\StringFileInfo\\{lang:04x}{codepage:04x}\\{key}")
                    if value:
                        parts.append(str(value))
                except Exception:
                    pass
        return " | ".join(parts)
    except Exception:
        return ""


def _windows_by_pid() -> dict[int, list[tuple[int, str]]]:
    import win32gui
    import win32process

    out: dict[int, list[tuple[int, str]]] = {}

    def cb(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            if not title.strip():
                return True
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            out.setdefault(pid, []).append((hwnd, title))
        except Exception:
            pass
        return True

    win32gui.EnumWindows(cb, None)
    return out


def close_app(app_name, force: bool = False) -> str:
    if isinstance(app_name, (list, tuple)):
        names = [str(n) for n in app_name]
    else:
        names = re.split(r"[,;\n]+", str(app_name or ""))
    names = [n.strip() for n in names if n.strip()]
    if not names:
        return "Kapatilacak uygulama adi belirtilmedi."

    closer = _close_app_win if IS_WIN else _close_app_mac
    results = []
    for name in dict.fromkeys(names):
        try:
            results.append(closer(name, force))
        except Exception as e:
            results.append(f"'{name}' kapatilirken hata: {e}")
    return results[0] if len(results) == 1 else "\n".join(f"- {r}" for r in results)


def _close_app_mac(app_name: str, force: bool) -> str:
    resolved = APP_ALIASES_MAC.get(app_name.lower().strip(), app_name.strip())
    try:
        if force:
            result = subprocess.run(["pkill", "-x", resolved], capture_output=True, text=True, timeout=10)
        else:
            result = subprocess.run(
                ["osascript", "-e", f'quit app "{resolved}"'],
                capture_output=True, text=True, timeout=15,
            )
        if result.returncode == 0:
            return f"{resolved} kapatildi."
        return f"'{app_name}' acik degil ya da kapatilamadi."
    except Exception as e:
        return f"Hata: {e}"


def _find_close_target(needles: set[str], own_pids: set[int], windows: dict):
    import psutil

    best = (0.0, None, False, [])
    for proc in psutil.process_iter(["pid", "name", "exe"]):
        try:
            pid = proc.info["pid"]
            pname = (proc.info["name"] or "").lower()
            if pid in own_pids or not pname or pname in _PROTECTED_PROCS:
                continue
            wins = windows.get(pid, [])
            window_only = pname in _WINDOW_ONLY_PROCS
            exe_fields = [_match_norm(os.path.splitext(pname)[0])]
            if wins and not window_only:
                exe_fields += [_match_norm(p) for p in _file_description(proc.info["exe"] or "").split("|")]

            for needle in needles:
                if not window_only:
                    score = max(_match_score(needle, f) for f in exe_fields)
                    if score > best[0]:
                        best = (score, proc, True, [h for h, _ in wins])
                matched = [(h, _match_score(needle, _match_norm(t)) * 0.8) for h, t in wins]
                matched = [(h, s) for h, s in matched if s > 0]
                if matched:
                    score = max(s for _, s in matched)
                    if score > best[0]:
                        best = (score, proc, False, [h for h, s in matched if s == score])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return best


def _close_app_win(app_name: str, force: bool) -> str:
    try:
        import psutil
        import win32gui
    except ImportError:
        return "Uygulama kapatmak icin psutil ve pywin32 paketleri gerekli."

    raw = app_name.strip()
    needles = {_match_norm(raw)}
    user_target = load_user_aliases().get(_normalize(raw))
    if user_target:
        needles.add(_match_norm(user_target))
    alias = _ALIAS_LOOKUP.get(_normalize(raw)) or _resolve_alias(raw)
    if alias:
        needles.add(_match_norm(alias))
    needles.discard("")
    if not needles:
        return "Kapatilacak uygulama adi belirtilmedi."

    me = psutil.Process()
    own_pids = {me.pid}
    try:
        own_pids |= {p.pid for p in me.parents()}
        own_pids |= {p.pid for p in me.children(recursive=True)}
    except Exception:
        pass

    windows = _windows_by_pid()
    score, proc, by_exe, matched_hwnds = _find_close_target(needles, own_pids, windows)
    if proc is None or score < 100:
        return f"'{app_name}' adinda acik bir uygulama bulunamadi."

    pname = (proc.info["name"] or "").lower()
    display = os.path.splitext(proc.info["name"] or app_name)[0]

    if pname in _WINDOW_ONLY_PROCS:
        targets = []
        titles = [t for h, t in windows.get(proc.pid, []) if h in matched_hwnds]
        if titles:
            display = titles[0]
    elif by_exe:
        targets = [p for p in psutil.process_iter(["pid", "name"])
                   if (p.info["name"] or "").lower() == pname and p.pid not in own_pids]
    else:
        targets = [proc]

    hwnds = set(matched_hwnds)
    for p in targets:
        hwnds.update(h for h, _ in windows.get(p.pid, []))

    for h in hwnds:
        try:
            win32gui.PostMessage(h, _WM_CLOSE, 0, 0)
        except Exception:
            pass

    if not targets:
        return f"{display} penceresi kapatildi." if hwnds else f"'{app_name}' kapatilamadi."

    if force or not hwnds:
        _, alive = psutil.wait_procs(targets, timeout=1.5 if hwnds else 0)
    else:
        _, alive = psutil.wait_procs(targets, timeout=6)
        if alive:
            return (
                f"{display} kapatma istegine yanit vermedi; kaydedilmemis bir is veya onay penceresi olabilir. "
                "Kullanici isterse force=true ile zorla kapatilabilir."
            )

    for p in alive:
        try:
            for child in p.children(recursive=True):
                child.kill()
            p.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    _, still = psutil.wait_procs(alive, timeout=3)
    if still:
        return f"{display} kapatilamadi (yonetici izni gerekebilir)."
    return f"{display} {'zorla ' if alive else ''}kapatildi."
