"""O'zini o'zi tekshirish: `teach-by-doing.exe --selftest natija.json`.

Yig'ilgan .exe ichida barcha kutubxonalar (DLL lar bilan) haqiqatan yuklanishini va
Windows imkoniyatlari ishlashini tekshiradi. Konsolsiz .exe da chiqish yo'q, shuning uchun
natija JSON faylga yoziladi. "critical" tekshiruvlardan biri yiqilsa — chiqish kodi 1.
"""
from __future__ import annotations

import json
import sys
import threading
import traceback
from pathlib import Path
from typing import Callable

CHECKS: list[tuple[str, bool, Callable[[], str]]] = []


def check(name: str, critical: bool = True):
    def deco(fn):
        CHECKS.append((name, critical, fn))
        return fn
    return deco


@check("teach_by_doing modullari")
def _modules():
    import importlib

    names = ["apps", "capture", "cli", "config", "events", "hotkeys", "keys", "overlay",
             "privacy", "recorder", "report", "textbuffer", "transcribe", "tray", "winapi"]
    for n in names:
        importlib.import_module(f"teach_by_doing.{n}")
    return f"{len(names)} ta modul"


@check("pynput (klaviatura/sichqoncha)")
def _pynput():
    from pynput import keyboard, mouse

    return f"{keyboard.Listener.__module__}, {mouse.Listener.__module__}"


@check("pystray (paneldagi belgi)")
def _pystray():
    import pystray

    from .tray import make_icon

    make_icon("recording")
    return pystray.Icon.__module__


@check("Pillow + tkinter (hudud tanlash)")
def _tk():
    import tkinter

    from PIL import Image, ImageTk

    root = tkinter.Tk()
    root.withdraw()
    ImageTk.PhotoImage(Image.new("RGB", (10, 10)))
    root.destroy()
    return f"Tk {tkinter.TkVersion}"


@check("mss (skrinshot)", critical=False)
def _mss():
    from .capture import grab_screen

    img, origin = grab_screen()
    return f"{img.size[0]}x{img.size[1]} @ {origin}"


@check("sounddevice + soundfile (ovoz kutubxonalari)")
def _audio_libs():
    import sounddevice
    import soundfile

    return f"PortAudio {sounddevice.get_portaudio_version()[1]}, libsndfile {soundfile.__libsndfile_version__}"


@check("mikrofon", critical=False)
def _mic():
    import sounddevice

    dev = sounddevice.query_devices(kind="input")
    return dev["name"]


@check("uiautomation (element nomlari, parol aniqlash)")
def _uia():
    import uiautomation as auto

    with auto.UIAutomationInitializerInThread():
        root = auto.GetRootControl()
        return f"root: {root.ControlTypeName}"


@check("pywin32 COM (Word/InDesign)")
def _com():
    import pythoncom
    import win32com.client  # noqa: F401

    pythoncom.CoInitialize()
    pythoncom.CoUninitialize()
    return "ok"


@check("aktiv oyna", critical=False)
def _window():
    from . import winapi

    w = winapi.active_window()
    return f"{w.process}: {w.title!r}" if w else "oyna yo'q"


@check("hotkeylar (RegisterHotKey)", critical=False)
def _hotkeys():
    """Standart birikmalarni haqiqatan band qilib ko'radi — qaysi biri boshqa dasturda bandligini aytadi."""
    from .config import Hotkeys
    from .hotkeys import HotkeyManager

    specs = {spec: name for name, spec in Hotkeys().specs()}
    mgr = HotkeyManager({spec: (lambda: None) for spec in specs})
    failed = mgr.start()
    mgr.stop()
    bad = dict(failed)
    parts = [f"{spec}: {bad.get(spec, 'ok')}" for spec in specs]
    if bad:
        raise RuntimeError("; ".join(parts))
    return "; ".join(parts)


@check("muqobil birikmalar (ma'lumot uchun)", critical=False)
def _probe():
    """Kelajakda tanlash uchun: qaysi birikmalarni Windows band qilmagan."""
    from .hotkeys import HotkeyManager

    candidates = ["printscreen", "ctrl+alt+`", "ctrl+shift+`", "alt+shift+`", "win+`", "win+f9", "ctrl+alt+f9", "alt+f12"]
    mgr = HotkeyManager({c: (lambda: None) for c in candidates})
    bad = dict(mgr.start())
    mgr.stop()
    return "; ".join(f"{c}: {'BAND' if c in bad else 'ok'}" for c in candidates)


@check("hisobot yaratish")
def _report():
    import tempfile

    from .events import Session
    from .report import write_report

    with tempfile.TemporaryDirectory() as d:
        s = Session(Path(d), "t")
        s.log("window", app="test.exe", window="Test")
        s.log("type", text="salom")
        s.close()
        text = write_report(s.dir).read_text(encoding="utf-8")
    assert "salom" in text
    return f"{len(text)} belgi"


def run(out_path: Path | None = None, timeout: float = 20.0) -> int:
    results = {}
    for name, critical, fn in CHECKS:
        box: dict = {}

        def target(fn=fn, box=box):
            try:
                box["detail"] = fn()
                box["ok"] = True
            except BaseException as e:  # noqa: BLE001
                box["ok"] = False
                box["detail"] = f"{type(e).__name__}: {e}"
                box["trace"] = traceback.format_exc(limit=5)

        t = threading.Thread(target=target, daemon=True)
        t.start()
        t.join(timeout)
        if t.is_alive():
            box = {"ok": False, "detail": f"{timeout:.0f} s ichida javob bermadi"}
        results[name] = {"critical": critical, **box}

    summary = {
        "version": __import__("teach_by_doing").__version__,
        "frozen": bool(getattr(sys, "frozen", False)),
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "ok": all(r["ok"] for r in results.values() if r["critical"]),
        "checks": results,
    }
    text = json.dumps(summary, ensure_ascii=False, indent=2)
    if out_path:
        Path(out_path).write_text(text, encoding="utf-8")
    if sys.stdout is not None:
        try:
            print(text)
        except Exception:  # noqa: BLE001
            pass
    return 0 if summary["ok"] else 1
