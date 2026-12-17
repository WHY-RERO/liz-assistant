from __future__ import annotations

import os
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent

IS_FROZEN = bool(getattr(sys, "frozen", False))

APP_NAME = "LIZ"

_data_dir_cache: Path | None = None


def resource_dir() -> Path:
    if IS_FROZEN:
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return PROJECT_DIR


def _is_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".liz_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return True
    except Exception:
        return False


def data_dir() -> Path:
    global _data_dir_cache
    if _data_dir_cache is not None:
        return _data_dir_cache

    if not IS_FROZEN:
        _data_dir_cache = PROJECT_DIR
        return _data_dir_cache

    exe_dir = Path(sys.executable).resolve().parent
    if _is_writable(exe_dir):
        _data_dir_cache = exe_dir
    else:
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        fallback = Path(base) / APP_NAME
        fallback.mkdir(parents=True, exist_ok=True)
        _data_dir_cache = fallback

    return _data_dir_cache


def resource_path(*parts: str) -> Path:
    return resource_dir().joinpath(*parts)


def data_path(*parts: str) -> Path:
    target = data_dir().joinpath(*parts)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return target


def describe() -> str:
    return f"calisma bicimi={run_mode()}\n  kaynak: {resource_dir()}\n  veri  : {data_dir()}"


def run_mode() -> str:
    if not IS_FROZEN:
        return "kaynak"
    meipass = getattr(sys, "_MEIPASS", None)
    if not meipass:
        return "exe (klasor)"
    exe_dir = Path(sys.executable).resolve().parent
    try:
        if Path(meipass).resolve().parent == exe_dir:
            return "exe (klasor)"
    except Exception:
        pass
    return "exe (tek dosya)"
