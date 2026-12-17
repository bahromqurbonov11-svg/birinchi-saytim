"""Windows bilan ishlash (aktiv oyna, UI Automation).

Windows bo'lmagan tizimda (masalan testlarda) xavfsiz "bo'sh" qiymatlar qaytaradi.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass

IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:  # pragma: no cover - faqat Windowsda
    import ctypes
    from ctypes import wintypes

    import psutil

    try:
        import uiautomation as auto
    except Exception:  # noqa: BLE001
        auto = None
else:
    auto = None


@dataclass
class WindowInfo:
    hwnd: int
    title: str
    process: str

    def key(self) -> tuple:
        return (self.hwnd, self.title)


def active_window() -> WindowInfo | None:
    if not IS_WINDOWS:
        return None
    user32 = ctypes.windll.user32  # pragma: no cover
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        proc = psutil.Process(pid.value).name()
    except Exception:  # noqa: BLE001
        proc = "?"
    return WindowInfo(hwnd=int(hwnd), title=buf.value, process=proc)


def element_at(x: int, y: int) -> dict | None:
    """Sichqoncha bosilgan joydagi UI elementi (nomi, turi)."""
    if auto is None:
        return None
    try:  # pragma: no cover
        with auto.UIAutomationInitializerInThread():
            el = auto.ControlFromPoint(x, y)
            if el is None:
                return None
            return {
                "name": (el.Name or "")[:200],
                "control": el.ControlTypeName,
                "automation_id": el.AutomationId or "",
                "is_password": bool(getattr(el, "IsPassword", False)),
            }
    except Exception:  # noqa: BLE001
        return None


def focused_is_password() -> bool | None:
    """Fokusdagi element parol maydonimi? Aniqlab bo'lmasa None."""
    if auto is None:
        return None
    try:  # pragma: no cover
        with auto.UIAutomationInitializerInThread():
            el = auto.GetFocusedControl()
            if el is None:
                return None
            return bool(el.IsPassword)
    except Exception:  # noqa: BLE001
        return None
