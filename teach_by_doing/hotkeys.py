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
WM_TIMER = 0x0113
WM_QUIT = 0x0012
KEYEVENTF_KEYUP = 0x0002
DOUBLE_SECONDS = 0.45


class DoubleTap:
    """Ikki marta tez bosishni aniqlash. press() -> True — ikkinchi bosish (amal bajariladi)."""

    def __init__(self, window: float = DOUBLE_SECONDS):
        self.window = window
        self._first: float | None = None

    def press(self, now: float) -> bool:
        if self._first is not None and now - self._first <= self.window:
            self._first = None
            return True
        self._first = now
        return False

    def expired(self, now: float) -> bool:
        """Birinchi bosishdan keyin ikkinchisi kelmadimi? (kelmasa — oddiy tugma sifatida qaytariladi)"""
        if self._first is not None and now - self._first >= self.window * 0.8:  # taymer biroz erta kelishi mumkin
            self._first = None
            return True
        return False


class HotkeyManager:
    def __init__(self, bindings: dict[str, Callable[[], None]], double: set[str] | None = None,
                 double_seconds: float = DOUBLE_SECONDS):
        """bindings: {"alt+`": funksiya, ...}; double: ikki marta bosilganda ishlaydigan birikmalar.

        Ikki martalik birikma bir marta bosilsa — tugma faol dasturga qaytarib yuboriladi
        (masalan ` yoki rus tartibidagi ё odatdagidek yoziladi).
        """
        self.bindings = bindings
        self.double = set(double or ())
        self.double_seconds = double_seconds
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
        import time

        user32.SetTimer.restype = ctypes.c_size_t
        callbacks: dict[int, Callable] = {}
        keys: dict[int, tuple[int, int]] = {}
        taps: dict[int, DoubleTap] = {}
        for i, (spec, (flags, vk, cb)) in enumerate(valid.items(), start=1):
            if user32.RegisterHotKey(None, i, flags | MOD_NOREPEAT, vk):
                callbacks[i] = cb
                keys[i] = (flags, vk)
                if spec in self.double:
                    taps[i] = DoubleTap(self.double_seconds)
            else:
                self.failed.append((spec, "boshqa dastur yoki Windows bu birikmani band qilgan"))
        self._ready.set()

        timers: dict[int, int] = {}  # timer_id -> hotkey id
        rearm: dict[int, int] = {}   # timer_id -> hotkey id (qayta band qilish)

        def passthrough(i):
            """Bitta bosish: tugmani vaqtincha bo'shatib, faol dasturga yuboramiz."""
            flags, vk = keys[i]
            if flags:  # modifikatorli birikmani qaytarmaymiz
                return
            user32.UnregisterHotKey(None, i)
            user32.keybd_event(vk, 0, 0, 0)
            user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
            # Yuborilgan tugma navbatdan o'tib bo'lgach qayta band qilamiz (aks holda o'zimiz ushlab olamiz)
            rearm[user32.SetTimer(None, 0, 80, None)] = i

        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in callbacks:
                i = msg.wParam
                tap = taps.get(i)
                if tap is None:
                    self._fire(callbacks[i])
                elif tap.press(time.monotonic()):
                    for tid, hk in list(timers.items()):
                        if hk == i:
                            user32.KillTimer(None, tid)
                            timers.pop(tid)
                    self._fire(callbacks[i])
                else:
                    timers[user32.SetTimer(None, 0, int(self.double_seconds * 1000) + 30, None)] = i
            elif msg.message == WM_TIMER:
                tid = msg.wParam
                if tid in timers:
                    user32.KillTimer(None, tid)
                    i = timers.pop(tid)
                    if taps[i].expired(time.monotonic()):
                        passthrough(i)
                elif tid in rearm:
                    user32.KillTimer(None, tid)
                    i = rearm.pop(tid)
                    flags, vk = keys[i]
                    user32.RegisterHotKey(None, i, flags | MOD_NOREPEAT, vk)
        for i in callbacks:
            user32.UnregisterHotKey(None, i)

    # ---------- zaxira ----------
    def _start_fallback(self, valid):
        try:
            from pynput import keyboard

            import time

            mapping = {}
            for spec, (_f, _vk, cb) in valid.items():
                if spec in self.double:
                    tap = DoubleTap(self.double_seconds)
                    mapping[hotkey_to_pynput(spec)] = (
                        lambda c=cb, t=tap: self._fire(c) if t.press(time.monotonic()) else None)
                else:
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
