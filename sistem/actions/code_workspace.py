from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from actions.platform_utils import quiet_popen_kwargs

WORKSPACE_NAME = "LIZ Projeler"


def workspace_dir() -> Path:
    try:
        from win32com.shell import shell

        docs = Path(shell.SHGetKnownFolderPath(shell.FOLDERID_Documents, 0, None))
    except Exception:
        docs = Path.home() / "Documents"
    path = docs / WORKSPACE_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_name(name: str, fallback: str) -> str:
    name = os.path.basename((name or "").strip().replace("\\", "/"))
    name = re.sub(r"[^\w.\- ğüşıöçĞÜŞİÖÇ]", "_", name).strip(" .")
    return name or fallback


def _vscode_cli() -> str | None:
    found = shutil.which("code")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "bin" / "code.cmd",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code" / "bin" / "code.cmd",
    ]
    for cand in candidates:
        if cand.exists():
            return str(cand)
    return None


def _open_in_vscode(folder: Path, file: Path | None = None) -> bool:
    cli = _vscode_cli()
    if not cli:
        return False
    args = [cli, "-r", str(folder)]
    if file is not None:
        args += ["-g", str(file)]
    try:
        subprocess.Popen(args, **quiet_popen_kwargs())
        return True
    except Exception:
        return False


def create_code_file(filename: str, content: str, project: str = "") -> str:
    if not (content or "").strip():
        return "Dosya olusturulamadi: kod icerigi bos."
    root = workspace_dir()
    folder = root / _safe_name(project, "") if (project or "").strip() else root
    folder.mkdir(parents=True, exist_ok=True)
    name = _safe_name(filename, "kod.py")
    if "." not in name:
        name += ".py"
    target = folder / name
    stem, suffix = target.stem, target.suffix
    n = 2
    while target.exists():
        target = folder / f"{stem}_{n}{suffix}"
        n += 1
    target.write_text(content.replace("\r\n", "\n"), encoding="utf-8")
    opened = _open_in_vscode(folder, target)
    where = f"{target}"
    if opened:
        return f"Kod yazildi ve VS Code'da acildi: {where}"
    return f"Kod yazildi: {where}. VS Code bulunamadigi icin otomatik acilamadi."


def open_code_project(project: str = "") -> str:
    root = workspace_dir()
    folder = root
    if (project or "").strip():
        wanted = _safe_name(project, "").casefold()
        matches = [p for p in root.iterdir() if p.is_dir() and wanted in p.name.casefold()]
        if not matches:
            names = ", ".join(p.name for p in root.iterdir() if p.is_dir()) or "henuz proje yok"
            return f"'{project}' adinda proje bulunamadi. Mevcut projeler: {names}"
        folder = matches[0]
    if _open_in_vscode(folder):
        return f"VS Code'da acildi: {folder}"
    return "VS Code bulunamadi."


def list_code_projects() -> str:
    root = workspace_dir()
    items = []
    for p in sorted(root.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)[:15]:
        items.append(f"{p.name}/" if p.is_dir() else p.name)
    if not items:
        return f"Calisma klasoru bos: {root}"
    return f"Calisma klasoru ({root}): " + ", ".join(items)


_PKG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,59}(\[[A-Za-z0-9,._\-]{1,40}\])?((==|>=)[A-Za-z0-9.]{1,20})?$")


def _user_python() -> list[str] | None:
    exe = shutil.which("python")
    if exe and "WindowsApps" not in exe and ".venv" not in exe.lower():
        return [exe]
    py = shutil.which("py")
    if py:
        return [py, "-3"]
    return None


def install_python_package(package: str) -> str:
    names = [n.strip() for n in re.split(r"[,\s]+", package or "") if n.strip()]
    if not names:
        return "Kurulacak paket adi belirtilmedi."
    bad = [n for n in names if not _PKG_RE.match(n)]
    if bad or len(names) > 5:
        return f"Gecersiz paket adi: {', '.join(bad) or 'en fazla 5 paket'}. Sadece PyPI paket adlari kabul edilir."
    python = _user_python()
    if not python:
        return "Bilgisayarda Python bulunamadi."
    try:
        r = subprocess.run(
            python + ["-m", "pip", "install", "--disable-pip-version-check", *names],
            capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace",
            **quiet_popen_kwargs(),
        )
    except subprocess.TimeoutExpired:
        return "Kurulum 10 dakikada bitmedi, yarida kesildi."
    out = (r.stdout or "") + (r.stderr or "")
    tail = " ".join(line.strip() for line in out.strip().splitlines()[-3:])
    if r.returncode == 0:
        return f"Kuruldu: {', '.join(names)}. {tail}"[:600]
    return f"Kurulum basarisiz ({', '.join(names)}): {tail}"[:600]


def run_code_file(filename: str = "", project: str = "") -> str:
    root = workspace_dir()
    files = [f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in (".py", ".html", ".htm")]
    if project.strip():
        files = [f for f in files if project.strip().casefold() in str(f.relative_to(root)).casefold()]
    if filename.strip():
        wanted = os.path.basename(filename.strip()).casefold()
        exact = [f for f in files if f.name.casefold() == wanted]
        files = exact or [f for f in files if wanted.rsplit(".", 1)[0] in f.name.casefold()]
    if not files:
        return "Calistirilacak dosya LIZ Projeler klasorunde bulunamadi."
    target = max(files, key=lambda f: f.stat().st_mtime)
    if target.suffix.lower() in (".html", ".htm"):
        subprocess.Popen(["cmd", "/c", "start", "", str(target)], **quiet_popen_kwargs())
        return f"Tarayicida acildi: {target.name}"
    python = _user_python()
    if not python:
        return "Bilgisayarda Python bulunamadi."
    cmdline = subprocess.list2cmdline(python + [str(target)])
    subprocess.Popen(["cmd", "/c", "start", f"LIZ - {target.name}", "cmd", "/k", cmdline], cwd=str(target.parent))
    return f"Yeni bir terminal penceresinde calistirildi: {target.name}. Eksik kutuphane hatasi gorursen install_python_package ile kurabilirim."
