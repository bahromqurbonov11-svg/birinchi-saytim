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
    pid: int = 0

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
    return WindowInfo(hwnd=int(hwnd), title=buf.value, process=proc, pid=int(pid.value))


ITEM_CONTROLS = ("ListItemControl", "DataItemControl", "TreeItemControl")


def element_at(x: int, y: int) -> dict | None:
    """Sichqoncha bosilgan joydagi UI elementi (nomi, turi)."""
    if auto is None:
        return None
    try:  # pragma: no cover
        with auto.UIAutomationInitializerInThread():
            el = auto.ControlFromPoint(x, y)
            if el is None:
                return None
            name, control = el.Name or "", el.ControlTypeName
            # Explorer jadvalida "Имя" (ustun) o'rniga fayl nomini olamiz
            if control in ("EditControl", "TextControl", "ImageControl"):
                try:
                    parent = el.GetParentControl()
                    if parent is not None and parent.ControlTypeName in ITEM_CONTROLS and parent.Name:
                        name, control = parent.Name, parent.ControlTypeName
                except Exception:  # noqa: BLE001
                    pass
            return {
                "name": name[:200],
                "control": control,
                "automation_id": el.AutomationId or "",
                "is_password": bool(getattr(el, "IsPassword", False)),
                "pid": int(getattr(el, "ProcessId", 0) or 0),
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


def set_dpi_aware() -> None:
    """Yuqori DPI ekranlarda skrinshot va sichqoncha koordinatalari mos kelishi uchun."""
    if not IS_WINDOWS:
        return
    try:  # pragma: no cover
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:  # noqa: BLE001
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001
            pass


_mutex = None


def activate_window(title: str) -> bool:
    """Shu sarlavhali oynani topib, oldinga chiqarish (yig'ilgan bo'lsa — ochish)."""
    if not IS_WINDOWS:
        return False
    try:  # pragma: no cover
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, title)
        if not hwnd:
            return False
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:  # noqa: BLE001
        return False


def single_instance(name: str = "teach-by-doing-single-instance") -> bool:
    """Dastur ikkinchi marta ishga tushmasligi uchun. True = biz birinchimiz."""
    global _mutex
    if not IS_WINDOWS:
        return True
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, name)  # pragma: no cover
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS
