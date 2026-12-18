"""Global hotkeylar.

Windowsda RegisterHotKey ishlatiladi:
- birikma faqat bizga keladi, faol dasturga yetib bormaydi (ustma-ust tushmaydi);
- agar boshqa dastur uni allaqachon band qilgan bo'lsa, buni aniq bilamiz va foydalanuvchiga aytamiz.
Boshqa tizimlarda (ishlab chiqish uchun) pynput.GlobalHotKeys zaxira sifatida.
"""
from __future__ import annotations

import sys
import threading
from typing import Callable

from .keys import MOD_FLAGS, hotkey_to_pynput, parse_hotkey

MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012


class HotkeyManager:
    def __init__(self, bindings: dict[str, Callable[[], None]]):
        """bindings: {"alt+`": funksiya, ...}"""
        self.bindings = bindings
        self.failed: list[tuple[str, str]] = []  # (spec, sabab)
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._tid = 0
        self._fallback = None

    @staticmethod
    def _fire(cb: Callable[[], None]) -> None:
        threading.Thread(target=cb, daemon=True).start()

    def start(self) -> list[tuple[str, str]]:
        """Ishga tushiradi va band qilib bo'lmagan birikmalar ro'yxatini qaytaradi."""
        valid: dict[str, tuple[int, int, Callable]] = {}
        for spec, cb in self.bindings.items():
            try:
                mods, vk = parse_hotkey(spec)
            except ValueError as e:
                self.failed.append((spec, str(e)))
                continue
            flags = 0
            for m in mods:
                flags |= MOD_FLAGS[m]
            valid[spec] = (flags, vk, cb)

        if sys.platform == "win32":
            self._thread = threading.Thread(target=self._win_loop, args=(valid,), daemon=True)
            self._thread.start()
            self._ready.wait(5)
        else:
            self._start_fallback(valid)
        return self.failed

    # ---------- Windows ----------
    def _win_loop(self, valid):  # pragma: no cover - faqat Windowsda
        import ctypes
        from ctypes import wintypes

        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        self._tid = kernel32.GetCurrentThreadId()
        callbacks: dict[int, Callable] = {}
        for i, (spec, (flags, vk, cb)) in enumerate(valid.items(), start=1):
            if user32.RegisterHotKey(None, i, flags | MOD_NOREPEAT, vk):
                callbacks[i] = cb
            else:
                self.failed.append((spec, "boshqa dastur yoki Windows bu birikmani band qilgan"))
        self._ready.set()

        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in callbacks:
                self._fire(callbacks[msg.wParam])
        for i in callbacks:
            user32.UnregisterHotKey(None, i)

    # ---------- zaxira ----------
    def _start_fallback(self, valid):
        try:
            from pynput import keyboard

            mapping = {}
            for spec, (_f, _vk, cb) in valid.items():
                mapping[hotkey_to_pynput(spec)] = (lambda c=cb: self._fire(c))
            self._fallback = keyboard.GlobalHotKeys(mapping)
            self._fallback.start()
        except Exception as e:  # noqa: BLE001
            self.failed.extend((spec, f"hotkey ishlamadi: {e}") for spec in valid)
        self._ready.set()

    def stop(self) -> None:
        if self._fallback is not None:
            self._fallback.stop()
        if sys.platform == "win32" and self._tid:  # pragma: no cover
            import ctypes

            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
            if self._thread is not None:
                self._thread.join(2)  # birikmalar to'liq bo'shatilsin
