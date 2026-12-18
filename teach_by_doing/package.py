"""«AI uchun tayyorlash»: sessiyani bitta ZIP faylga yig'ish.

ZIP ichida: report.md (hisobot, skrinshot havolalari bilan), screens/ (faqat hisobotdagi rasmlar)
va events.jsonl (to'liq xom yozuv). Ovoz fayllari qo'shilmaydi (hozircha ovoz ishlatilmaydi,
qolaversa ular katta). Faylni AI suhbatiga shunchaki tashlab qo'yish kifoya.
"""
from __future__ import annotations

import os
import subprocess
import sys
import zipfile
from pathlib import Path

from .report import write_report

AI_DIR_NAME = "AI uchun"


def ai_dir(sessions_dir: Path) -> Path:
    return Path(sessions_dir) / AI_DIR_NAME


def make_ai_package(session_dir: Path, out_dir: Path) -> Path:
    """-> yaratilgan ZIP yo'li. Hisobot har doim qayta yoziladi (eng yangi filtrlar bilan)."""
    session_dir = Path(session_dir)
    report = write_report(session_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"teach-by-doing_{session_dir.name}.zip"
    tmp = zip_path.with_suffix(".zip.tmp")
    text = report.read_text(encoding="utf-8")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(report, "report.md")
        events = session_dir / "events.jsonl"
        if events.exists():
            z.write(events, "events.jsonl")
        for png in sorted((session_dir / "screens").glob("*.png")):
            if f"screens/{png.name}" in text:
                z.write(png, f"screens/{png.name}")
    os.replace(tmp, zip_path)  # yarim yozilgan fayl hech qachon ko'rinmaydi
    return zip_path


def reveal(path: Path) -> None:
    """Papkani ochib, faylni belgilab ko'rsatish (Windows Explorer)."""
    path = Path(path)
    if sys.platform == "win32":
        if path.is_file():
            subprocess.Popen(["explorer", "/select,", str(path)])  # noqa: S603,S607
        else:
            os.startfile(str(path))  # noqa: S606
    else:  # pragma: no cover
        subprocess.Popen(["xdg-open", str(path.parent if path.is_file() else path)])  # noqa: S603,S607
