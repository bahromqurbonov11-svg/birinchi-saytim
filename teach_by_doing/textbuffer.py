"""Yozilgan harflarni bitta "type" hodisasiga yig'ish (platformadan mustaqil, test qilinadi)."""
from __future__ import annotations

import threading
import time
from typing import Callable


class TextBuffer:
    """Harflarni yig'adi va pauza / Enter / oyna almashganda chiqaradi.

    `allowed` — buffer boshida bir marta hisoblanadi (parol maydoni tekshiruvi).
    Agar ruxsat yo'q bo'lsa, matn o'rniga faqat {"redacted": True} hodisasi chiqadi
    (necha harf ekanligi ham yozilmaydi).
    """

    def __init__(self, emit: Callable[[str, bool], None], allowed: Callable[[], bool],
                 flush_seconds: float = 2.0, clock: Callable[[], float] = time.monotonic):
        self._emit = emit
        self._allowed = allowed
        self.flush_seconds = flush_seconds
        self._clock = clock
        self._chars: list[str] = []
        self._ok: bool | None = None
        self._last = 0.0
        self._lock = threading.Lock()

    def add(self, ch: str) -> None:
        with self._lock:
            if self._ok is None:
                self._ok = bool(self._allowed())
            if self._ok:
                self._chars.append(ch)
            else:
                self._chars.append("")  # faqat "nimadir yozildi" belgisi
            self._last = self._clock()

    def backspace(self) -> None:
        with self._lock:
            if self._chars:
                self._chars.pop()

    def flush(self, reason: str = "") -> None:
        with self._lock:
            if self._ok is None:
                return
            ok, text = self._ok, "".join(self._chars)
            had_input = bool(self._chars) or ok is False
            self._chars, self._ok = [], None
        if ok and text:
            self._emit(text, False)
        elif ok is False and had_input:
            self._emit("", True)

    def tick(self) -> None:
        """Vaqti-vaqti bilan chaqiriladi: pauza bo'lsa flush."""
        with self._lock:
            idle = self._ok is not None and (self._clock() - self._last) >= self.flush_seconds
        if idle:
            self.flush("idle")
